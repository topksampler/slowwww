# Haiku 5.5 issues: cost model and evals

What this folder is for: make slowwww issues with Claude Haiku 5.5 (`claude-haiku-5-5`), know
exactly what each one costs, and know whether it is good enough to print.

```
  transcript ──> chapter calls (Haiku) ──> "Where we left off" call ──> issue PDF
                    |                           |
                    +──── ledger.jsonl <────────+     every call: tokens, $, seconds, stop reason
                    |
                    +──> checks.json   free rule checks per chapter (no API)
                    +──> judge.json    Haiku grades each chapter against its transcript slice
                                  └──> REPORT.md   one row per run
```

Files:

- `haiku.py`  the generator, the checks, the judge and the report (one file, `-h` for help)
- `ledger.jsonl`  one line per API call, appended, never edited
- `runs/<run>/`  each trial as a normal book folder (book.yaml, manuscript/), plus checks.json and judge.json
- `REPORT.md`  written by `haiku.py report`

## 1. Price card (checked 2026-10-16)

| | per million tokens |
|---|---|
| input, prompt up to 100K tokens | $0.10 |
| output (thinking counts as output) | $0.50 |
| input, prompt over 100K tokens | $0.50 (output $2.50) |
| cache read | 0.1x input = $0.01 |
| cache write (5 min) | 1.25x input = $0.125 |
| Batch API | 50% off everything |

Haiku 5.5 thinks by default; `effort` (low, medium, high) sets how much. Medium is the default.
Its tokenizer counts about 30% more tokens than older Haikus for the same text.

## 2. Cost model for one issue (estimate, to be replaced by measured numbers)

One issue = one 30 minute sitting = about 4,500 words of prose at Lalith's 150 wpm, which is
3 to 4 chapter calls on a lecture source.

| call | input (uncached) | input (cache read) | output (text + thinking) | cost |
|---|---|---|---|---|
| chapter x4 | 4 x 5K | 4 x 7.7K (instructions + companion files) | 4 x (2K text + 3K thinking) | $0.0024 + $0.0003 + $0.0100 |
| first cache write | | 7.7K x 1.25 | | $0.0010 |
| Where we left off | 15K | | 1.5K | $0.0023 |
| **writing total** | | | | **about $0.016** |
| judge x4 (optional, Haiku) | 4 x 6K | | 4 x 1.5K | $0.0054 |
| **with judging** | | | | **about $0.02** |

What this means:

- **Output is about two thirds of the bill**, and most of the output is thinking. Effort is the
  lever that matters; input size barely does.
- $10 buys roughly 500 to 600 issues with judging, or 1,200 with batch pricing. One reader, one
  issue a day: about $0.50 a month.
- A long source (a 3 hour transcript sent in one call) would cross 100K tokens and switch to the
  5x rate card. The chapter loop keeps every prompt under 15K, so it never does.
- The issue is built the evening before, so nothing needs a fast answer: the Batch API halves the
  cost for free once the prompt is settled.

Measured numbers: RESULTS.md (2026-10-16). Low effort wrote a 37 minute issue for $0.0095.

## 3. Metrics

### Cost and control (from ledger.jsonl, every call)

| metric | why | watch for |
|---|---|---|
| $ per issue, $ per reading hour | the unit the business pays for | drift up between runs of the same source |
| output tokens per reading minute | thinking plus text per minute of reading; the main cost driver | thinking share rising at the same effort |
| cache hit share (cache read / all input) | instructions and companion files should be read from cache after chapter 1 | 0 means something in the prefix changes per call |
| prompt size max | must stay under 100K or the price is 5x | any call over 100K |
| stop reasons | `max_tokens` means a cut chapter, `refusal` means a missing one | anything but `end_turn` |
| seconds per issue | the evening job has to finish | slow outliers |
| budget guard | worst case of the next call is checked before it is made | the script stops itself at `--cap` |

### Quality, free (checks.json, every chapter, no API)

Each check is a rule from `pipeline/prompts/chapter.md` or the product.

| check | rule | kind |
|---|---|---|
| one `#` title | chapter format | hard |
| at most 3 figures, code fences closed | chapter format | hard |
| no em dashes, no emojis | house style | hard |
| no "in this chapter we learned" | no recap lines | hard |
| "as you can see", "click", "uh" | works on paper | soft, count |
| paragraphs of 3 to 6 sentences (share) | rhythm on the page | soft |
| words out per transcript word | compression; too low means lost content, too high means padding | soft, compare runs |
| numbers in the chapter that are not in the source | cheapest invention detector; each one is checked by hand | soft, list |
| reading minutes | the issue lands in 20 to 40 minutes | hard at issue level |

Proposal for the live pipeline: a chapter that fails a hard check gets one rewrite before it can print. The trial only records the failures.

### Quality, judged (judge.json, Haiku as judge, about $0.0015 a chapter)

Each chapter is scored 1 to 5 against its own transcript slice, with a strict rubric and JSON output:

- **faithful**: nothing invented; every unsupported claim is quoted back
- **complete**: the important ideas, examples and code are there
- **paper**: reads well away from a screen
- **voice**: the speaker's voice and order, without filler
- **density**: right for a careful reader with a pen

Print gate (proposal): faithful 4 or more, every other score 3 or more, no hard check failed.

### Quality, human (the back-page card)

The card Lalith circles on each issue (length, density, format, next) is the ground truth.
Once a few cards are in, compare them with the judge's density and paper scores; if they disagree,
the judge prompt changes, not the card.

## 4. Eval design

**Eval set.** Start with what exists: the GPT tokenizer lecture (24 transcript sections, 12
chapter slices) has a full edition written earlier with a stronger model in `books/gpt-tokenizer/`.
That edition is the reference. Add an article source and a second lecture as they come in, so the
set covers the three source kinds (lecture, article, playlist). 10 to 20 slices is enough to
compare settings; the same slices are used for every run.

**Experiments, in order, each one cheap:**

| # | question | runs | est. cost |
|---|---|---|---|
| E1 | which effort (low, medium, high) gives the best quality per dollar? | 3 issues | $0.06 |
| E2 | how much does the same setting vary run to run? | medium x3 | $0.06 |
| E3 | does the judge agree with a stronger judge? | Opus 5.5 grades the E1 chapters once | about $0.30 |
| E4 | is Haiku close enough to the reference edition? | blind side by side of 3 chapters, read by Lalith | $0 |
| E5 | does a whole one-shot edition hold up? | the full book once at the winning effort | $0.10 |

Total for E1 to E5: well under $1 of the $10. The script's cap is $2 for all of this work.

**Decision rule.** Pick the lowest effort whose chapters pass the print gate on every slice in
E1 and E2. If none pass, the gap is reported per criterion (usually faithful or complete), and the
fix goes into the prompt before raising effort.

**Regression.** After any change to the prompt, the effort or the model, rerun E1 on the same
slices and compare the REPORT.md rows. The change ships only if quality holds and $ per issue
does not rise.

## 5. Running it

```
cd slow
pip install anthropic pyyaml markdown weasyprint
export SLOW_API_KEY=...                 # set in the cloud environment already

# E1
python3 evals/haiku.py issue --run e1-low  --effort low    --pdf
python3 evals/haiku.py issue --run e1-med  --effort medium --pdf
python3 evals/haiku.py issue --run e1-high --effort high   --pdf
for r in e1-low e1-med e1-high; do python3 evals/haiku.py judge --run $r; done
python3 evals/haiku.py report

# E3 (stronger judge, only on the E1 runs)
python3 evals/haiku.py judge --run e1-med --model claude-opus-5-5
```

`--pdf` builds the issue with the real pipeline (issue.py plan + next on a scratch copy of the reader in runs/<run>/reader/): Typeset fonts, issue.css, the cover with the "Last time" line written by Haiku, the back-page card, the A4 print imposition, and the book's own images from assets/. The PDFs land in runs/<run>/reader/issues/.

`--start 4` (the default) starts at the BPE walkthrough so the issue is a later one and gets a
real "Where we left off" page. `--dry` runs everything without the API, to check the plumbing.
