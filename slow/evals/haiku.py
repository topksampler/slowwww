#!/usr/bin/env python3
"""
haiku: make slowwww issues with Claude Haiku 5.5, log what every call costs, and score the result.

    python3 evals/haiku.py issue  --book books/gpt-tokenizer --run med-1 --effort medium
    python3 evals/haiku.py judge  --run med-1
    python3 evals/haiku.py report

Run from slow/. Needs SLOW_API_KEY (or SLOW_ANTHROPIC_KEY, ANTHROPIC_API_KEY) (or an `ant auth login` profile) and
`pip install anthropic pyyaml markdown` (weasyprint too, for the PDF).

issue   writes a 30 minute issue (one reader sitting) from a book's transcript: chapters until the
        reading time reaches the reader's target, then a "Where we left off" page. Output goes to
        evals/runs/<run>/ as a normal book folder (book.yaml, manuscript/), so slow.py build makes
        the PDF. Free checks run on every chapter and land in runs/<run>/checks.json.
judge   scores each chapter of a run against its transcript slice (Haiku as judge, JSON rubric).
report  reads ledger.jsonl and the runs, writes evals/REPORT.md.

Spending: every API call is appended to evals/ledger.jsonl with its tokens and dollars. Before a
call, the worst case for that call (its input plus max_tokens of output) is added to what the
ledger already shows; if that would pass --cap (default $2.00, the share of the $10 this work
may use), the call is not made and the script stops.
"""
import argparse
import json
import re
import sys
import time
from pathlib import Path

EVALS = Path(__file__).resolve().parent
SLOW = EVALS.parent
sys.path.insert(0, str(SLOW / "pipeline"))
import issue as issue_mod  # noqa: E402  (minutes, split_blocks)

MODEL = "claude-haiku-5-5"
LEDGER = EVALS / "ledger.jsonl"
RUNS = EVALS / "runs"

# $ per million tokens. Haiku 5.5 has two rate cards, picked by prompt length (input + cache).
# Cache reads 0.1x input, 5-minute cache writes 1.25x. Thinking is billed as output.
PRICES = {
    "claude-haiku-5-5": {"short": (0.10, 0.50), "long": (0.50, 2.50), "long_above": 100_000},
    "claude-opus-5-5": {"short": (4.00, 20.00), "long": (4.00, 20.00), "long_above": 10**12},
}


def cost(model, u):
    p = PRICES[model]
    prompt = u["input_tokens"] + u["cache_read_input_tokens"] + u["cache_creation_input_tokens"]
    inp, out = p["long"] if prompt > p["long_above"] else p["short"]
    return (u["input_tokens"] * inp + u["cache_read_input_tokens"] * inp * 0.1
            + u["cache_creation_input_tokens"] * inp * 1.25 + u["output_tokens"] * out) / 1e6


def spent():
    if not LEDGER.exists():
        return 0.0
    rows = (json.loads(ln) for ln in LEDGER.read_text().splitlines() if ln.strip())
    return sum(r["usd"] for r in rows if not r.get("dry"))


def est_tokens(text):
    return int(len(text) / 3.0)  # rough, errs high; the newer tokenizer counts ~30% more than older Haikus


# ---------------------------------------------------------------- the one place that calls the API

class Budget(Exception):
    pass


def call(client, *, run, step, system, user, max_tokens, effort, cap, model=MODEL, schema=None, dry=False):
    worst = cost(model, {"input_tokens": est_tokens(system + user), "cache_read_input_tokens": 0,
                         "cache_creation_input_tokens": 0, "output_tokens": max_tokens})
    before = spent()
    if before + worst > cap:
        raise Budget(f"stopping before {run}/{step}: spent ${before:.4f}, this call could cost up to "
                     f"${worst:.4f}, cap ${cap:.2f}")
    params = dict(
        model=model, max_tokens=max_tokens,
        # the system prompt (instructions + companion files) is the same for every chapter: cache it
        system=[{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
        messages=[{"role": "user", "content": user}],
        output_config={"effort": effort} | ({"format": {"type": "json_schema", "schema": schema}} if schema else {}),
    )
    t0 = time.time()
    if dry:
        text = "# Dry run\n\n" + user[-1500:]
        u = {"input_tokens": est_tokens(user), "cache_read_input_tokens": est_tokens(system),
             "cache_creation_input_tokens": 0, "output_tokens": est_tokens(text) * 2}
        stop, thinking_blocks = "end_turn", 1
        u_thinking = u["output_tokens"] // 2
    else:
        with client.messages.stream(**params) as stream:
            msg = stream.get_final_message()
        text = "".join(b.text for b in msg.content if b.type == "text")
        u = {k: getattr(msg.usage, k, 0) or 0 for k in
             ("input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")}
        stop, thinking_blocks = msg.stop_reason, sum(b.type == "thinking" for b in msg.content)
        det = getattr(msg.usage, "output_tokens_details", None)
        u_thinking = getattr(det, "thinking_tokens", 0) or 0
    row = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "run": run, "step": step, "model": model,
           "effort": effort, **u, "thinking_tokens": u_thinking, "text_tokens_est": est_tokens(text), "thinking_blocks": thinking_blocks,
           "stop": stop, "seconds": round(time.time() - t0, 1), "usd": round(cost(model, u), 6),
           "dry": dry}
    with LEDGER.open("a") as f:
        f.write(json.dumps(row) + "\n")
    print(f"  {step}: in {u['input_tokens']} (+{u['cache_read_input_tokens']} cached) out {u['output_tokens']}"
          f"  ${row['usd']:.4f}  {row['seconds']}s  stop={stop}  total ${before + row['usd']:.4f}")
    if stop == "refusal":
        raise RuntimeError(f"{run}/{step} declined by the model")
    return text, row


def client_or_none(dry):
    if dry:
        return None
    import anthropic
    # pin the public API: a cloud session sets ANTHROPIC_BASE_URL for its own use, which the SDK would follow
    import os
    key = os.environ.get("SLOW_API_KEY") or os.environ.get("SLOW_ANTHROPIC_KEY") or os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        sys.exit("no API key: set SLOW_API_KEY")
    return anthropic.Anthropic(api_key=key, base_url="https://api.anthropic.com")


# ---------------------------------------------------------------- free checks (no API)

EM_DASH = re.compile("[\u2014\u2013]")
EMOJI = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF]")
VIDEO = re.compile(r"\b(as you can see|on (the|my) screen|let me (scroll|zoom|go back)|click(ed|ing)? on|"
                   r"in this video|down below|uh+|um+)\b", re.I)
RECAP = re.compile(r"\bin this chapter,? (we|i) (learned|covered|saw)\b", re.I)
NUMBER = re.compile(r"(?<![\w.])\d[\d,]*(?:\.\d+)?(?![\w])")


def numbers(text):
    return {n.replace(",", "") for n in NUMBER.findall(text) if len(n.replace(",", "")) >= 2}


def checks(md, source, reader):
    """Cheap, deterministic signals. Each one maps to a rule in prompts/chapter.md or the product."""
    prose = re.sub(r"```.*?```", "", md, flags=re.S)
    paras = [p for p in re.split(r"\n\s*\n", prose) if p.strip() and not p.lstrip().startswith(("#", "!", "|", "-", ">"))]
    sents = [len(re.findall(r"[.!?](\s|$)", p)) for p in paras]
    new_nums = numbers(md) - numbers(source)
    words_out = len(re.findall(r"\w+", prose))
    words_src = len(re.findall(r"\w+", re.sub(r"\[\d\d:\d\d:\d\d\]", "", source)))
    return {
        "minutes": round(issue_mod.minutes(md, reader), 1),
        "words": words_out,
        "compression": round(words_out / max(words_src, 1), 2),   # chapter words per transcript word
        "h1": len(re.findall(r"^# ", re.sub(r"```.*?```", "", md, flags=re.S), re.M)),  # must be exactly 1 (code comments are not titles)
        "figures": len(re.findall(r"!\[[^\]]*\]\(", md)),          # at most 3
        "broken_figures": len(re.findall(r"!\[[^\]]*\]\(frame:", md)),  # no video here, so must be 0
        "code_blocks": md.count("```") // 2,
        "fences_balanced": md.count("```") % 2 == 0,
        "em_dashes": len(EM_DASH.findall(md)),                    # must be 0
        "emojis": len(EMOJI.findall(md)),                         # must be 0
        "video_talk": len(VIDEO.findall(prose)),                  # should be 0
        "recap_lines": len(RECAP.findall(prose)),                 # must be 0
        "paragraphs_3_to_6": round(sum(3 <= s <= 6 for s in sents) / max(len(sents), 1), 2),
        "new_numbers": sorted(new_nums)[:20],                     # numbers not in the source: check by hand
    }


HARD = {"h1": lambda v: v == 1, "figures": lambda v: v <= 3, "broken_figures": lambda v: v == 0, "fences_balanced": bool,
        "em_dashes": lambda v: v == 0, "emojis": lambda v: v == 0, "recap_lines": lambda v: v == 0}


def passed(c):
    return [k for k, ok in HARD.items() if not ok(c[k])]


# ---------------------------------------------------------------- issue

def sections_of(book):
    import slow
    src = book / "source"
    text = (src / "transcript.md").read_text() if (src / "transcript.md").exists() else (src / "article.md").read_text()
    return slow.split_sections(text) or [text]


def cmd_issue(a):
    import slow
    book = (SLOW / a.book).resolve()
    reader = slow.read_yaml(SLOW / "readers" / a.reader / "reader.yaml")
    target = a.minutes or reader["minutes"]["target"]
    secs = sections_of(book)
    meta = slow.load_meta(book)
    system = (SLOW / "pipeline" / "prompts" / "chapter.md").read_text()
    for f in sorted((book / "source" / "extra").glob("*")) if (book / "source" / "extra").exists() else []:
        system += f"\n<companion file='{f.name}'>\n{f.read_text()}\n</companion>\n"

    out = RUNS / a.run
    (out / "manuscript").mkdir(parents=True, exist_ok=True)
    import shutil
    if (book / "assets").exists():
        shutil.copytree(book / "assets", out / "assets", dirs_exist_ok=True)
    images = sorted(p.name for p in (out / "assets").glob("*") if p.suffix in (".png", ".jpg", ".svg")) \
        if (out / "assets").exists() else []
    figure_note = ("Figures: there is no video file for this book, so do not use frame: figures. "
                   + (f"These images exist and may be used where one fits: {', '.join('assets/' + i for i in images)} "
                      f"as ![caption](assets/NAME). " if images else "")
                   + "Otherwise put the visual into words, a table or a code block.\n")
    client = client_or_none(a.dry)
    ledger_start = len(LEDGER.read_text().splitlines()) if LEDGER.exists() else 0  # this invocation's rows only
    groups = [secs[i:i + a.per_chapter] for i in range(0, len(secs), a.per_chapter)]
    first = a.start // a.per_chapter
    ref = sorted((book / "manuscript").glob("[0-8]*.md"))
    previous = ""
    total, n, results, recap_text = 0.0, 0, [], ""
    if first > 0:
        # the chapter before this issue, as the reader last saw it (the existing edition)
        previous = ref[min(first, len(ref) - 1)].read_text()[-3000:] if ref else ""
    try:
        for gi in range(first, len(groups)):
            n += 1
            group = "".join(groups[gi])
            user = (f"Book: {meta.get('title')} by {meta.get('uploader', '')}\n"
                    f"This is chapter {gi + 1} of {len(groups)}.\n{figure_note}\n"
                    f"<previous_chapter_ending>\n{previous}\n</previous_chapter_ending>\n\n"
                    f"<transcript>\n{group}\n</transcript>")
            text, row = call(client, run=a.run, step=f"chapter-{gi + 1:02d}", system=system, user=user,
                             max_tokens=a.max_tokens, effort=a.effort, cap=a.cap, dry=a.dry)
            text = text.strip() + "\n"
            (out / "manuscript" / f"{gi + 1:02d}.md").write_text(text)
            c = checks(text, group, reader)
            results.append({"chapter": gi + 1, "file": f"{gi + 1:02d}.md", "source_sections": [gi * a.per_chapter + k for k in range(len(groups[gi]))],
                            "usd": row["usd"], "stop": row["stop"], **c, "failed": passed(c)})
            total += c["minutes"]
            previous = text[-3000:]
            if total >= target:
                break
        # the opening page of every issue: where we left off
        so_far = "\n\n".join((out / "manuscript" / r["file"]).read_text() for r in results)
        before = "".join(p.read_text() for p in ref[:first])[-12000:] if first else ""
        recap_system = ("You write the 'Last time' line on the cover of a printed reading issue: where we left off. "
                        "In 35 to 60 words, remind the reader what the earlier issues covered (from <earlier>) "
                        "and how today's pages pick up from there (from <today>). Plain prose, second person, "
                        "one paragraph, no headings, no lists, no emojis, no em dashes. If <earlier> is empty, "
                        "say instead what today's pages cover and why it matters.")
        recap, _ = call(client, run=a.run, step="where-we-left-off", system=recap_system,
                        user=f"<earlier>\n{before}\n</earlier>\n\n<today>\n{so_far[:12000]}\n</today>",
                        max_tokens=3000, effort=a.effort, cap=a.cap, dry=a.dry)
        recap_text = recap.strip()
        (out / "where-we-left-off.txt").write_text(recap_text + "\n")
    except Budget as e:
        print(e)
    (out / "book.yaml").write_text(
        f'title: "{meta.get("title", book.name)}"\nsubtitle: "Haiku 5.5 trial, run {a.run}, effort {a.effort}"\n'
        f'author: "{meta.get("uploader", "")}"\nedition: "Eval run"\ncredit: "Written by claude-haiku-5-5 from the transcript."\n')
    run_rows = [json.loads(ln) for ln in LEDGER.read_text().splitlines()[ledger_start:] if json.loads(ln)["run"] == a.run]
    summary = {"run": a.run, "book": a.book, "effort": a.effort, "start_section": a.start, "target_minutes": target,
               "minutes": round(total, 1), "chapters": results, "usd": round(sum(r["usd"] for r in run_rows), 5),
               "dry": a.dry}
    (out / "checks.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(f"{a.run}: {len(results)} chapters, {total:.0f} min, ${summary['usd']:.4f}")
    if a.pdf:
        build_issue(out, a, recap_text)


def build_issue(out, a, last):
    """The real issue: issue.py plan + next on a scratch copy of the reader, so the PDF gets the
    Typeset look (issue.css, book.css, fonts), the cover, the back-page card and the print imposition."""
    import shutil
    rdir = out / "reader"
    if rdir.exists():
        shutil.rmtree(rdir)
    rdir.mkdir()
    shutil.copy(SLOW / "readers" / a.reader / "reader.yaml", rdir / "reader.yaml")
    issue_mod.cmd_plan(argparse.Namespace(reader=str(rdir), book=str(out), whole=True))
    issue_mod.cmd_next(argparse.Namespace(reader=str(rdir), date=None, note=None, last=last or "", no_short=True))


def cmd_recheck(a):
    import slow
    run = RUNS / a.run
    summary = json.loads((run / "checks.json").read_text())
    secs = sections_of((SLOW / summary["book"]).resolve())
    reader = slow.read_yaml(SLOW / "readers" / "lalith" / "reader.yaml")
    for ch in summary["chapters"]:
        md = (run / "manuscript" / ch["file"]).read_text()
        c = checks(md, "".join(secs[i] for i in ch["source_sections"]), reader)
        ch.update(c, failed=passed(c))
    (run / "checks.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(a.run, [(c["chapter"], c["failed"]) for c in summary["chapters"]])


# ---------------------------------------------------------------- judge

RUBRIC = """You grade one chapter of a printed book that was written from a lecture transcript.
Score each criterion from 1 (bad) to 5 (excellent), and quote evidence.

faithful: every claim, number and piece of code is supported by the transcript or companion text. 5 = nothing invented; 3 = one or two small unsupported details; 1 = invented facts.
complete: the important ideas, examples and code of the transcript slice are all there. 5 = nothing important lost.
paper: reads well away from a screen. No "as you can see", no clicking, visuals replaced with words, code or a figure. Sections end on a complete thought.
voice: keeps the speaker's voice and order without filler or false starts.
density: about right for a careful reader with a pen: not padded, not so compressed it needs the video.

List each unsupported claim you find (quote it). Be strict: a 5 should be rare."""

SCHEMA = {
    "type": "object", "additionalProperties": False,
    "required": ["faithful", "complete", "paper", "voice", "density", "unsupported_claims", "worst_problem"],
    "properties": {
        **{k: {"type": "integer", "enum": [1, 2, 3, 4, 5]} for k in ("faithful", "complete", "paper", "voice", "density")},
        "unsupported_claims": {"type": "array", "items": {"type": "string"}},
        "worst_problem": {"type": "string"},
    },
}


def cmd_judge(a):
    run = RUNS / a.run
    summary = json.loads((run / "checks.json").read_text())
    secs = sections_of((SLOW / summary["book"]).resolve())
    client = client_or_none(a.dry)
    model = a.model
    scores = []
    # the writer saw the companion files (code, notes), so the judge must see them too, or reconstructed code reads as invented
    extra = (SLOW / summary["book"] / "source" / "extra")
    companion = "".join(f"<companion file='{f.name}'>\n{f.read_text()}\n</companion>\n" for f in sorted(extra.glob("*"))) if extra.exists() else ""
    try:
        for ch in summary["chapters"]:
            src = "".join(secs[i] for i in ch["source_sections"])
            md = (run / "manuscript" / ch["file"]).read_text()
            text, row = call(client, run=a.run, step=f"judge-{ch['chapter']:02d}" + ("" if model == MODEL else "-opus"),
                             system=RUBRIC + ("\n\nCompanion files the writer was given (the lecture's code and notes) count as sources too:\n" + companion if companion else ""),
                             user=f"<transcript>\n{src}\n</transcript>\n\n<chapter>\n{md}\n</chapter>",
                             max_tokens=8000, effort=a.effort, cap=a.cap, model=model, schema=SCHEMA, dry=a.dry)
            try:
                s = json.loads(text)
            except json.JSONDecodeError:
                s = {"error": text[:300]}
            scores.append({"chapter": ch["chapter"], "judge": model, "usd": row["usd"], **s})
    except Budget as e:
        print(e)
    name = "judge.json" if model == MODEL else f"judge-{model}.json"
    (run / name).write_text(json.dumps(scores, indent=2) + "\n")
    for s in scores:
        print({k: s.get(k) for k in ("chapter", "faithful", "complete", "paper", "voice", "density")})


# ---------------------------------------------------------------- report

def cmd_report(a):
    rows = [json.loads(ln) for ln in LEDGER.read_text().splitlines() if ln.strip()] if LEDGER.exists() else []
    real = [r for r in rows if not r.get("dry")]
    lines = ["# Haiku 5.5 issue trial: numbers", "",
             f"Total spent (real calls): ${sum(r['usd'] for r in real):.4f} over {len(real)} calls. "
             f"Cap for this work: ${a.cap:.2f} of the $10.", "",
             "| run | effort | chapters | minutes | write $ | judge $ | $ per issue (30 min) | $ per reading hour | in tok | cached tok | out tok | out tok per min | sec | hard-rule fails | faithful | complete | paper | voice | density |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for run in sorted(RUNS.glob("*/checks.json")):
        s = json.loads(run.read_text())
        rr = [r for r in rows if r["run"] == s["run"]]
        w = [r for r in rr if not r["step"].startswith("judge")]
        j = [r for r in rr if r["step"].startswith("judge") and r["model"] == MODEL]
        wu = sum(r["usd"] for r in w)
        mins = s["minutes"] or 1
        jf = run.parent / "judge.json"
        js = json.loads(jf.read_text()) if jf.exists() else []
        avg = lambda k: f"{sum(x.get(k, 0) for x in js) / len(js):.1f}" if js else "-"
        fails = sum(len(c["failed"]) for c in s["chapters"])
        lines.append("| " + " | ".join(str(x) for x in [
            s["run"] + (" (dry)" if s.get("dry") else ""), s["effort"], len(s["chapters"]), s["minutes"],
            f"{wu:.4f}", f"{sum(r['usd'] for r in j):.4f}", f"{wu / mins * 30:.4f}", f"{wu / mins * 60:.4f}",
            sum(r["input_tokens"] + r["cache_creation_input_tokens"] for r in w), sum(r["cache_read_input_tokens"] for r in w),
            sum(r["output_tokens"] for r in w), round(sum(r["output_tokens"] for r in w) / mins),
            round(sum(r["seconds"] for r in w)), fails, avg("faithful"), avg("complete"), avg("paper"), avg("voice"), avg("density"),
        ]) + " |")
    (EVALS / "REPORT.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cap", type=float, default=2.00, help="stop before total spend passes this many dollars")
    ap.add_argument("--dry", action="store_true", help="no API calls; fake usage, marked dry in the ledger")
    sub = ap.add_subparsers(required=True)
    p = sub.add_parser("issue")
    p.add_argument("--book", default="books/gpt-tokenizer")
    p.add_argument("--reader", default="lalith")
    p.add_argument("--run", required=True)
    p.add_argument("--effort", default="medium", choices=["low", "medium", "high", "xhigh", "max"])
    p.add_argument("--start", type=int, default=4, help="first transcript section (0-based); >0 makes it a later issue")
    p.add_argument("--per-chapter", type=int, default=2)
    p.add_argument("--minutes", type=int, default=0, help="reading minutes for the issue (default: reader target)")
    p.add_argument("--max-tokens", type=int, default=32000)
    p.add_argument("--pdf", action="store_true")
    p.set_defaults(fn=cmd_issue)
    p = sub.add_parser("judge")
    p.add_argument("--run", required=True)
    p.add_argument("--model", default=MODEL, choices=list(PRICES))
    p.add_argument("--effort", default="medium")
    p.set_defaults(fn=cmd_judge)
    p = sub.add_parser("recheck", help="rerun the free checks on a run's chapters (no API)")
    p.add_argument("--run", required=True)
    p.set_defaults(fn=cmd_recheck)
    p = sub.add_parser("report")
    p.set_defaults(fn=cmd_report)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
