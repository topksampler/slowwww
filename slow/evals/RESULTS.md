# Haiku 5.5 issue trial: results (2026-10-16)

Model `claude-haiku-5-5`, public API, key from `SLOW_API_KEY`. Source: the GPT tokenizer lecture,
transcript sections 4 onward (the BPE walkthrough), so each issue is a later issue with a real
"Last time" line. Every number below comes from `ledger.jsonl` (100 calls, API usage fields).

## Spend

| | $ |
|---|---|
| Haiku: 5 issues written + 10 judge passes | 0.118 |
| Opus 5.5 as a check on the judge (4 passes over 15 chapters) | 0.663 |
| **Total of the $10** | **0.781** |

$9.22 is left. Opus judging was 85% of the spend: it is a spot check, not a per-issue step.

## Measured cost per issue

Each issue is 5 chapters, 37 to 43 reading minutes, plus the "Last time" call.

| effort | issues | write $ per issue | $ per 30 reading min | out tokens | thinking share of out | seconds |
|---|---|---|---|---|---|---|
| low | 1 | **0.0095** | 0.0077 | 10,941 | 20% | 54 |
| medium | 3 | 0.0113 (0.0105 to 0.0121) | 0.0083 | 15,738 avg | 39% | 73 |
| high | 1 | 0.0155 | 0.0115 | 24,825 | 62% | 111 |

Add-ons per issue:

| step | $ per issue |
|---|---|
| Haiku judge, 5 chapters | 0.006 to 0.007 |
| Opus 5.5 judge, 5 chapters | 0.16 to 0.19 (25x the issue itself) |
| "Last time" line (inside the write cost) | 0.0008 to 0.0019 |

What drives the bill:

```
  low effort, one issue, $0.0095
  output (text + thinking)  ##############            58%
  uncached input            ######                    28%
  cache write + reads       ###                       14%
```

- Output is the cost, and effort sets it: going from low to high is 2.3x the output tokens and
  1.6x the dollars, almost all of it extra thinking.
- Prompt caching works: the instructions and companion files (8.7K tokens) are written once and read
  from cache by every later chapter. Cache read share of input is 50 to 62%.
- Largest prompt was 16K tokens, far under the 100K line where Haiku's price goes up 5x.
- Every call stopped on `end_turn`: no cut chapters, no refusals.

What $10 buys at low effort with the Haiku judge (about $0.016 per issue): roughly 600 issues.
One issue a day is about $0.50 a month. The Batch API would halve that, since issues are built the
evening before.

## Quality

### Free checks (every chapter, no API)

No em dashes, no emojis, no "as you can see" or clicking talk, no recap lines, fences closed, no
broken figures, in all 25 chapters. One hard failure: medium run 1, chapter 5 has three `#`
titles. Paragraph rhythm (3 to 6 sentences) holds for 74 to 100% of paragraphs. Compression is
0.39 to 0.79 chapter words per transcript word.

Fixed during the trial: the title check counted `#` comments inside Python code blocks as titles,
which flagged 7 chapters falsely. It now ignores code.

### Judges (1 to 5, average over 5 chapters)

| run | judge | faithful | complete | paper | voice | density | print gate passes |
|---|---|---|---|---|---|---|---|
| low | Opus | 4.0 | 4.4 | 4.4 | 4.0 | 4.2 | 5 of 5 |
| medium | Opus | 3.8 | 4.4 | 4.4 | 4.0 | 4.2 | 4 of 5 |
| high | Opus | 4.0 | 4.4 | 4.4 | 4.0 | 4.2 | 5 of 5 |
| low | Haiku | 3.4 | 3.6 | 4.0 | 3.0 | 4.0 | |
| medium x3 | Haiku | 3.0 to 3.6 | 3.6 to 3.8 | 3.8 | 2.6 to 3.2 | 4.0 | |
| high | Haiku | 3.2 | 3.4 | 4.0 | 3.2 | 3.8 | |

Print gate: faithful 4 or more and everything else 3 or more.

What this says:

1. **Low effort is as good as high.** The stronger judge scores all three efforts the same. Low is
   39% cheaper than high. Recommendation: run issues at low.
2. **The Haiku judge cannot rank settings.** It scores about a point under Opus, and three identical
   medium runs spread 0.6 on faithful and voice, which is wider than any gap between efforts. Use it
   as a cheap tripwire (flag a chapter scoring 2 anywhere), and run Opus on one issue in ten.
3. **The judge must see what the writer saw.** The first judge pass had no companion files, so code
   rebuilt from the lecture's notes read as invented. Giving it the same files raised faithful by
   0.2 to 0.6 (old scores kept as `judge-v1-no-companion.json`).

### Real defects the judges found (the next prompt changes)

- Chapter 3 drops the "deleting tokenization" opening (raw-bytes paper, attention cost) in all three
  effort runs. Complete scores 3 there, everywhere else 4 or 5.
- Code rebuilt from the spoken description is printed as if it were the lecture's own code. It is
  correct, but it should be labelled, for example "a version of the code".
- Small added glosses that are wrong: "shrink this text by about a quarter" for 24,000 to 19,000
  tokens (21%).
- Medium run 1, chapter 7: the "before" and "after" code of a bug fix are identical, so the fix
  makes no sense on paper. Another chapter says "a diagram helps here" and gives none.
- The "Last time" line runs about 100 words; the prompt asks for 35 to 60.

## Files

- Issue PDFs, real pipeline styling (Typeset fonts, cover, back-page card, A4 print imposition):
  `runs/e1-low/`, `runs/e1-medium/`, `runs/e1-high/` under `reader/issues/`
- Per-call log: `ledger.jsonl`. Table per run: `REPORT.md`. Chapters: `runs/<run>/manuscript/`.
- Rerun: `cd slow && sh evals/run_trial.sh` (cap $2, stops itself before passing it).
