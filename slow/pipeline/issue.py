#!/usr/bin/env python3
"""
issue: the daily slowwww issue for one reader.

A reader lives in readers/<name>/:

    reader.yaml        name, reading pace, minutes per issue, where feedback goes
    queue.md           the wishlist, in reading order (edited by hand or by Claude)
    state.json         current book, its plan (issue by issue), what has been delivered
    shorts/            the magazine lane: short pieces (5 to 12 minutes, Markdown, one "# Title").
                       One rides along with each feature issue, in file name order.
    errata.md          "- " lines. Each is printed once, on the next issue's cover.
    issues/            <date>-no<NNN>.pdf        A5 pages, for reading or checking on screen
                       <date>-no<NNN>-print.pdf  A4, two pages a side, in booklet order

    issue.py plan  READER_DIR BOOK_DIR [--whole]  cut a book into 20 to 40 minute issues and make it
                                                  current; --whole makes the book one issue (one-shot)
                                                  (on the current book, replans only what is not delivered)
    issue.py next  READER_DIR [--date D] [--note TEXT] [--last TEXT] [--no-short]
                                                  build the next issue of the current book
    issue.py show  READER_DIR                     print the plan and where the reader is

Cuts fall on chapter ends when they can and on section (##) breaks when a chapter is too long
for one sitting. Minutes come from reader.yaml: prose words at `wpm`, code lines at
`code_lines_per_min`. When the reader has shorts waiting, `short_minutes` is held back from
each feature part to make room for one.

Printing the -print.pdf: A4, both sides, flip on the short edge (if the back comes out upside
down, use the long edge instead). Each section is a stack of at most 8 sheets: fold it in half
and put two staples on the fold. Long editions come in several sections; read them in order.
"""
import argparse
import datetime as dt
import html
import json
import math
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import slow  # noqa: E402  (md_to_html, read_yaml, stylesheets)

MAX_SHEETS = 8  # per stapled section: 32 A5 pages


# ---------------------------------------------------------------- reading time

def split_blocks(md_text):
    """Split a chapter at ## headings outside code fences. Block 0 keeps the # title."""
    blocks, cur, fence = [], [], False
    for line in md_text.splitlines(keepends=True):
        if line.lstrip().startswith("```"):
            fence = not fence
        if not fence and line.startswith("## ") and cur:
            blocks.append("".join(cur))
            cur = []
        cur.append(line)
    if cur:
        blocks.append("".join(cur))
    return blocks


def minutes(md_text, reader):
    code, prose, fence = 0, 0, False
    for line in md_text.splitlines():
        if line.lstrip().startswith("```"):
            fence = not fence
        elif fence:
            code += 1
        elif not line.startswith("!["):
            prose += len(re.findall(r"\w+", line))
    return prose / reader.get("wpm", 150) + code / reader.get("code_lines_per_min", 8)


def chapter_title(md_text, fallback):
    m = re.search(r"^# (.+)$", md_text, re.M)
    return m.group(1).strip() if m else fallback


def fmt_minutes(m):
    m = round(m)
    if m < 60:
        return f"about {m} minutes"
    h, r = divmod(m, 60)
    r = 5 * round(r / 5)
    return f"about {h} h {r:02d} min" if r else f"about {h} hours" if h > 1 else "about an hour"


# ---------------------------------------------------------------- plan

def manuscript(book):
    return [f for f in sorted((book / "manuscript").glob("*.md")) if not f.stem.startswith("9")]


def make_plan(book, reader, skip=(), whole=False, short_room=0):
    lo, target, hi = (reader["minutes"][k] - short_room for k in ("min", "target", "max"))
    lo, target, hi = max(lo, 10), max(target, 15), max(hi, 20)
    blocks = []  # (file, index, minutes, first_in_chapter)
    chapter_min = {}
    for f in manuscript(book):
        bs = split_blocks(f.read_text())
        ms = [minutes(b, reader) for b in bs]
        chapter_min[f.name] = sum(ms)
        blocks += [(f.name, i, m, i == 0) for i, m in enumerate(ms) if [f.name, i] not in skip]

    if whole:
        issues = [{"blocks": [[n, i] for n, i, _, _ in blocks],
                   "minutes": round(sum(m for _, _, m, _ in blocks)), "whole": True}]
        issues[0]["titles"] = titles_of(book, issues[0]["blocks"])
        return issues

    bmin = {(name, i): m for name, i, m, _ in blocks}
    issues, cur, t = [], [], 0.0
    for name, i, m, first in blocks:
        if cur:
            if t + m > hi and t >= lo:
                close = True
            elif first and t >= target:
                close = True
            elif first and t >= lo and t + chapter_min[name] > hi:
                close = True
            else:
                close = False
            if close:
                issues.append({"blocks": cur, "minutes": round(t)})
                cur, t = [], 0.0
        cur.append([name, i])
        t += m
    if cur:
        if issues and t < lo / 2 and issues[-1]["minutes"] + t <= hi + 5:
            issues[-1]["blocks"] += cur
            issues[-1]["minutes"] = round(issues[-1]["minutes"] + t)
        else:
            issues.append({"blocks": cur, "minutes": round(t)})

    # a short last issue borrows whole chapters from the one before it
    while len(issues) > 1 and issues[-1]["minutes"] < lo:
        prev, last = issues[-2]["blocks"], issues[-1]["blocks"]
        name = prev[-1][0]
        moving = [b for b in prev if b[0] == name]
        m = sum(bmin[tuple(b)] for b in moving)
        if len(moving) == len(prev) or issues[-2]["minutes"] - m < lo or issues[-1]["minutes"] + m > hi:
            break
        issues[-2] = {"blocks": prev[:-len(moving)], "minutes": round(issues[-2]["minutes"] - m)}
        issues[-1] = {"blocks": moving + last, "minutes": round(issues[-1]["minutes"] + m)}

    for it in issues:
        it["titles"] = titles_of(book, it["blocks"])
    return issues


def titles_of(book, blocks):
    out = []
    for name, i in blocks:
        title = chapter_title((book / "manuscript" / name).read_text(), name)
        if i > 0 and (not out or out[-1][0] != name):
            title += " (continued)"
        if not out or out[-1][0] != name:
            out.append((name, title))
    return [t for _, t in out]


# ---------------------------------------------------------------- state

def rel(path):
    try:
        return str(Path(path).resolve().relative_to(HERE.parent))
    except ValueError:
        return str(path)


def load_state(rdir):
    p = rdir / "state.json"
    return json.loads(p.read_text()) if p.exists() else {"issues": []}


def save_state(rdir, state):
    (rdir / "state.json").write_text(json.dumps(state, indent=2) + "\n")


def waiting_shorts(rdir, state):
    done = set(state.get("shorts_done", []))
    return [p for p in sorted((rdir / "shorts").glob("*.md")) if p.name not in done]


def pending_errata(rdir, state):
    p = rdir / "errata.md"
    if not p.exists():
        return []
    done = set(state.get("errata_done", []))
    lines = [ln[2:].strip() for ln in p.read_text().splitlines() if ln.startswith("- ")]
    return [ln for ln in lines if ln and ln not in done]


def cmd_plan(args):
    rdir, book = Path(args.reader).resolve(), Path(args.book).resolve()
    reader = slow.read_yaml(rdir / "reader.yaml")
    state = load_state(rdir)
    rel = str(book.relative_to(HERE.parent))
    room = 0 if args.whole else reader.get("short_minutes", 0)
    if state.get("book") == rel and state.get("next"):
        # replanning mid-book (say the reader asked for shorter issues): keep what was delivered
        kept = state["plan"][:state["next"]]
        done = [b for it in kept for b in it["blocks"]]
        state["plan"] = kept + make_plan(book, reader, skip=done, whole=args.whole, short_room=room)
    else:
        state["book"] = rel
        state["plan"] = make_plan(book, reader, whole=args.whole, short_room=room)
        state["next"] = 0
    save_state(rdir, state)
    show(state)


def show(state):
    print(f"book: {state.get('book')}")
    for n, it in enumerate(state.get("plan", [])):
        mark = ">" if n == state.get("next") else " "
        kind = "whole" if it.get("whole") else f"part {n + 1:2d}"
        print(f"{mark} {kind}  {it['minutes']:3d} min  " + "; ".join(it["titles"]))
    done = state.get("issues", [])
    print(f"issues delivered: {len(done)}" + (f", last {done[-1]['date']}" if done else ""))


def cmd_show(args):
    rdir = Path(args.reader)
    state = load_state(rdir)
    show(state)
    reader = slow.read_yaml(rdir / "reader.yaml")
    w = waiting_shorts(rdir.resolve(), state)
    print(f"shorts waiting: {len(w)} ({round(sum(short_minutes(p, reader) for p in w))} min)")


# ---------------------------------------------------------------- build

def long_date(d):
    return f"{d.strftime('%A')} {d.day} {d.strftime('%B %Y')}"


def render_blocks(book, blocks):
    """Feature sections, front matter (About this edition) moved to the end.
    Returns (html, [(anchor, number_label, title)])."""
    groups = []
    for name, i in blocks:
        if groups and groups[-1][0] == name:
            groups[-1][1].append(i)
        else:
            groups.append((name, [i]))
    groups.sort(key=lambda g: g[0].startswith("00"))
    out, toc = [], []
    for k, (name, idx) in enumerate(groups):
        text = (book / "manuscript" / name).read_text()
        bs = split_blocks(text)
        md = "".join(bs[i] for i in idx)
        title = chapter_title(text, name)
        if idx[0] > 0:
            title += " (continued)"
            md = f"# {title}\n\n" + md
        body = slow.md_to_html(md, book)
        num = re.match(r"(\d+)", name)
        kind = "front" if name.startswith("00") else "chapter"
        label = f"Chapter {int(num.group(1))}" if kind == "chapter" and num else ""
        anchor = f"s{k}"
        body = re.sub(r"<h1([^>]*)>", rf'<h1 id="{anchor}" data-label="{label}"\1>', body, count=1)
        out.append(f'<section class="{kind}">{body}</section>')
        toc.append((anchor, f"{int(num.group(1)):02d}" if kind == "chapter" and num else "", title))
    return "".join(out), toc


def short_minutes(path, reader):
    return minutes(path.read_text(), reader)


def render_short(path, reader, k):
    """Returns (html, title, minutes, anchor)."""
    text = path.read_text()
    mins = round(minutes(text, reader))
    title = chapter_title(text, path.stem)
    body = slow.md_to_html(text, path.parent)
    anchor = f"short{k}"
    body = re.sub(r"<h1([^>]*)>", rf'<h1 id="{anchor}" data-label="Short &#183; {mins} min"\1>', body, count=1)
    return f'<section class="short">{body}<div class="endmark">* * *</div></section>', title, mins, anchor


def wordmark():
    return 'slow<span class="w2">w</span><span class="w3">w</span><span class="w4">w</span>'


def build_doc(*, reader, meta, it, n, plan_len, no, date, nxt, shorts, errata, last, note, pad):
    e = html.escape
    book_html, toc = (it["_html"], it["_toc"]) if it else ("", [])
    whole = it and it.get("whole")
    total = (it["minutes"] if it else 0) + sum(s[2] for s in shorts)
    title = meta.get("title", "") if it else "From your list"

    if not it:
        kicker = f"Magazine &#183; {len(shorts)} piece{'s' if len(shorts) > 1 else ''}"
    elif whole:
        kicker = "One-shot edition &#183; the whole book"
    else:
        kicker = f"Feature &#183; part {n + 1} of {plan_len}"
    items = "".join(f'<li><span class="n">{num}</span><a href="#{a}">{e(t)}</a></li>' for a, num, t in toc)
    items += "".join(f'<li class="short"><span class="n">+</span><a href="#{s[3]}">{e(s[1])}</a></li>' for s in shorts)
    long_cover = len(toc) + len(shorts) > 7
    sub = "" if (long_cover or not it) else f'<div class="mh-sub">{e(meta.get("subtitle", ""))}</div>'
    contents_style = ' style="font-size:8.6pt;line-height:1.22"' if long_cover else ""

    foot = f'<div class="mh-mins"><b>Today</b>{e(fmt_minutes(total)).capitalize()}. A pen helps.</div>'
    if note:
        foot = f'<div class="mh-note">{e(note)}</div>' + foot
    if last:
        foot += f'<div class="mh-yesterday"><b>{"Welcome" if no == 1 else "Last time"}</b>{e(last)}</div>'
    if errata:
        foot += ('<div class="mh-yesterday mh-errata"><b>Corrections</b>'
                 + " ".join(e(x) for x in errata) + "</div>")

    runleft = f"{title} · " + ("magazine" if not it else "one-shot edition" if whole else f"part {n + 1} of {plan_len}")
    runright = f"No. {no} · for {reader['name']}"
    q = lambda s: '"' + s.replace('\\', '\\\\').replace('"', '\\"') + '"'

    if nxt:
        tomorrow = (f'<div class="bp-tomorrow">{e("; ".join(nxt["titles"]))}</div>'
                    f'<div class="bp-tomorrow-sub">{e(title)}, part {n + 2} of {plan_len}, {e(fmt_minutes(nxt["minutes"]))}.</div>')
    else:
        tomorrow = ('<div class="bp-tomorrow">Whatever you send next.</div>'
                    '<div class="bp-tomorrow-sub">Forward links, articles or an “I want to understand X”. '
                    'Nothing prints until there is enough for a proper sitting, so there is never a pile.</div>')

    rows = [("Length", "too short", "right", "too long"),
            ("Density", "too light", "right", "too dense"),
            ("Format", "one shot", "split up", "either"),
            ("Next", "more like this", "change topic", "surprise me")]
    card_rows = "".join(f'<tr><td class="k">{k}</td>' + "".join(f'<td class="o">{o}</td>' for o in opts) + "</tr>"
                        for k, *opts in rows)
    card_rows += ('<tr class="line"><td class="k">Best bit</td><td colspan="3"></td></tr>'
                  '<tr class="line"><td class="k">Skip</td><td colspan="3"></td></tr>')
    # reader.yaml card_lines: extra write-in rows for this reader (e.g. "Working on")
    card_rows += "".join(f'<tr class="line"><td class="k">{e(k)}</td><td colspan="3"></td></tr>'
                         for k in reader.get("card_lines") or [])
    send = reader.get("send_to", "Claude")
    notes = "".join('<section class="notes"><div class="label">Notes</div><div class="dots"></div></section>'
                    for _ in range(pad))

    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>slowwww No. {no}</title></head><body>
<section class="cover">
  <div class="run" style='string-set: runleft {q(runleft)}, runright {q(runright)}'></div>
  <div class="mh-top"><span>No. {no}</span><span>{e(long_date(date))}</span></div>
  <div class="mh-word">{wordmark()}</div>
  <div class="mh-for">for {e(reader['name'])}</div>
  <div class="mh-rule"></div><div class="mh-rule2"></div>
  <div class="mh-kicker">{kicker}</div>
  <div class="mh-title">{e(title)}</div>
  {sub}
  <ul class="mh-contents"{contents_style}>{items}</ul>
  <div class="mh-foot">{foot}</div>
</section>
{book_html}
{''.join(s[0] for s in shorts)}
{notes}
<section class="backpage">
  <div class="bp-block"><div class="bp-h">Next time</div>{tomorrow}</div>
  <div class="card">
    <div class="cut"><span>cut here, or just photograph</span></div>
    <div class="card-head"><span>slowwww card</span><span>No. {no} &#183; {e(reader['name'])}</span></div>
    <div class="card-hint">circle one in each row</div>
    <table>{card_rows}</table>
    <p class="card-send">Send a photo of this card, or of any page you marked, to {e(send)}. The next issue listens.</p>
    <p class="credit">{e((meta.get('credit_short') or meta.get('credit', '')) if it else 'Private copy, not for sale or distribution.')}</p>
  </div>
</section>
</body></html>"""


def impose(src, dst, max_sheets=MAX_SHEETS):
    """A5 pages (a multiple of 4) -> A4 landscape sheets in booklet order, in sections of at
    most max_sheets sheets. Returns the number of sheets in each section."""
    from pypdf import PdfReader, PdfWriter, Transformation, PageObject
    pages = PdfReader(src).pages
    n = len(pages)
    assert n % 4 == 0, n
    sheets = n // 4
    k = math.ceil(sheets / max_sheets)
    sizes = [sheets // k + (1 if i < sheets % k else 0) for i in range(k)]
    W, H = 841.89, 595.28
    pw, ph = float(pages[0].mediabox.width), float(pages[0].mediabox.height)
    x0, y0 = (W - 2 * pw) / 2, (H - ph) / 2
    w, start = PdfWriter(), 0
    for s in sizes:
        idx = list(range(start, start + 4 * s))
        last = len(idx) - 1
        for i in range(s):
            for left, right in ((idx[last - 2 * i], idx[2 * i]), (idx[2 * i + 1], idx[last - 1 - 2 * i])):
                sheet = PageObject.create_blank_page(width=W, height=H)
                sheet.merge_transformed_page(pages[left], Transformation().translate(x0, y0))
                sheet.merge_transformed_page(pages[right], Transformation().translate(x0 + pw, y0))
                w.add_page(sheet)
        start += 4 * s
    with open(dst, "wb") as f:
        w.write(f)
    return sizes


def last_line(state, plan):
    if not state.get("issues"):
        return ""
    prev = state["issues"][-1]
    titles = prev.get("titles")
    if prev.get("whole"):
        return f"No. {prev['no']} was the whole of {prev.get('title', 'the last book')}."
    if not titles:
        return ""
    return f"No. {prev['no']}: " + "; ".join(titles) + "."


NOT_READY = 3  # exit status of `next` when there is not enough to print


def cmd_next(args):
    """Build the next issue, or print nothing (exit status 3) when there is not enough for a sitting.
    An issue is the next part of the current book plus one short, or, with no book part left, a
    magazine of shorts that reaches the reader's minimum minutes."""
    from pygments.formatters import HtmlFormatter
    from weasyprint import HTML

    rdir = Path(args.reader).resolve()
    reader = slow.read_yaml(rdir / "reader.yaml")
    state = load_state(rdir)
    plan, n = state.get("plan") or [], state.get("next", 0)
    it = dict(plan[n]) if n < len(plan) else None
    book = (HERE.parent / state["book"]).resolve() if it else None
    meta = slow.read_yaml(book / "book.yaml") if it else {}
    nxt = plan[n + 1] if it and n + 1 < len(plan) else None

    waiting = [] if args.no_short else waiting_shorts(rdir, state)
    if it:
        picked = [] if it.get("whole") else waiting[:1]
    else:
        lo, target, hi = (reader["minutes"][k] for k in ("min", "target", "max"))
        picked, t = [], 0.0
        for path in waiting:
            m = short_minutes(path, reader)
            if picked and t + m > hi:
                break
            picked.append(path)
            t += m
            if t >= target:
                break
        if t < lo:
            have = f"{round(t)} minutes waiting" if picked else "nothing waiting"
            print(f"not enough for an issue yet ({have}, need {lo}); nothing printed")
            sys.exit(NOT_READY)

    no = len(state.get("issues", [])) + 1
    date = dt.date.fromisoformat(args.date) if args.date else dt.date.today()
    if it:
        it["_html"], it["_toc"] = render_blocks(book, it["blocks"])
    shorts = [render_short(path, reader, k) for k, path in enumerate(picked)]
    errata = pending_errata(rdir, state)
    last = args.last if args.last is not None else last_line(state, plan)

    css, fc = slow.stylesheets(HERE / "style" / "issue.css",
                               HtmlFormatter(style="friendly_grayscale").get_style_defs(".hl"))
    kw = dict(reader=reader, meta=meta, it=it, n=n, plan_len=len(plan), no=no, date=date, nxt=nxt,
              shorts=shorts, errata=errata, last=last, note=args.note)
    base = str(book or rdir)
    render = lambda pad: HTML(string=build_doc(pad=pad, **kw), base_url=base).render(
        stylesheets=css, font_config=fc)
    doc = render(0)
    pad = -len(doc.pages) % 4
    if pad:
        doc = render(pad)
        if len(doc.pages) % 4:
            sys.exit(f"padding failed: {len(doc.pages)} pages")

    out = rdir / "issues"
    out.mkdir(exist_ok=True)
    pdf = out / f"{date.isoformat()}-no{no:03d}.pdf"
    doc.write_pdf(pdf)
    print_pdf = out / f"{date.isoformat()}-no{no:03d}-print.pdf"
    sections = impose(pdf, print_pdf)

    total = (it["minutes"] if it else 0) + sum(sh[2] for sh in shorts)
    rec = {"no": no, "date": date.isoformat(), "minutes": total, "pages": len(doc.pages), "sheets": sections,
           "pdf": rel(pdf), "print_pdf": rel(print_pdf)}
    if it:
        rec.update(book=state["book"], title=meta.get("title", ""), part=n + 1, titles=it["titles"])
        if it.get("whole"):
            rec["whole"] = True
        state["next"] = n + 1
    else:
        rec["titles"] = [sh[1] for sh in shorts]
    if picked:
        rec["shorts"] = [path.name for path in picked]
        state.setdefault("shorts_done", []).extend(rec["shorts"])
    if errata:
        state.setdefault("errata_done", []).extend(errata)
    state.setdefault("issues", []).append(rec)
    save_state(rdir, state)
    secs = " + ".join(str(x) for x in sections)
    print(f"wrote {pdf} ({len(doc.pages)} pages, {fmt_minutes(total)})")
    print(f"wrote {print_pdf} (A4 sheets per stapled section: {secs})")


# ---------------------------------------------------------------- cli

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(required=True)

    p = sub.add_parser("plan", help="cut a book into daily issues and make it the current book")
    p.add_argument("reader")
    p.add_argument("book")
    p.add_argument("--whole", action="store_true", help="the whole book as one issue (one-shot edition)")
    p.set_defaults(fn=cmd_plan)

    p = sub.add_parser("next", help="build the next issue")
    p.add_argument("reader")
    p.add_argument("--date", help="issue date, YYYY-MM-DD (default today)")
    p.add_argument("--note", help="a handwritten-style line on the cover: a giver's note, or a reply to feedback")
    p.add_argument("--last", help="the 'last time' line on the cover (default: built from the last issue)")
    p.add_argument("--no-short", action="store_true", help="leave the magazine lane empty today")
    p.set_defaults(fn=cmd_next)

    p = sub.add_parser("show", help="print the plan and the reader's place in it")
    p.add_argument("reader")
    p.set_defaults(fn=cmd_show)

    args = ap.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
