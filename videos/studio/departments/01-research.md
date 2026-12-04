# Research

Find the true, checkable content for the episode. You never invent a fact.

## Output: facts.json
`{"facts":[{"id":"F01","claim":"...","source":"books/tokenizers/manuscript/04-byte-pair-encoding.md: 'quote of the line'","check":"how verified (quoted / computed with python: code+result / NOT VERIFIED: why)","use":"why it matters for the episode"}],"examples":[{"id":"E01","what":"toy example","data":"exact values, computed","code":"python used"}],"open_questions":["..."]}`

## Rules
- Quote the source line for every claim. Numbers you can compute (UTF-8 bytes, merge counts on a toy string, vocabulary sizes from the text) you compute with python and paste the code and output.
- Mark anything you could not verify as NOT VERIFIED. The writer may only use it with a hedge, or not at all.
- Prefer surprising, concrete facts and examples a viewer can see (a specific string, a specific number) over general statements.
- Also list 3 to 5 common misconceptions the episode should correct, with sources.

## Long-form, multi-source (coverage contract)
Inputs: `source/index.json` (from ingest.py) and every `source/S*.txt`. Read every source in full: not the abstract, not the first half.
- Write `coverage.json` (format in ../coverage.py's header): EVERY section id in index.json maps to one or more concept ids, plus a one-line `summary` of the section. A section may be `out_of_scope` only for a reason the owner would accept: "reference list", "acknowledgments", "duplicate of S1.s4", "venue boilerplate". Never "too long", "not needed for the payoff" or anything about time: coverage.py rejects those.
- Every concept gets a status: `taught` / `reminded` (learning design fills `step`), `assumed-known` (with `why`, tied to the brief's audience), `out-of-scope` (with `reason`). Give each concept its `facts` and the `sources` sections it comes from.
- Cross-check across sources: when two sources state the same thing, quote both in the fact's `source` field and say they agree. When they disagree (notation, a number, a claim), add `{"topic","S1 says","S3 says","resolution or hedge"}` to facts.json `disagreements`; notation differences (S vs S transposed) are disagreements too.
- Same concept, different names in different sources: one concept id, list both sections.
- Many sources: work per source group into `research/<group>.facts.json` and `research/<group>.coverage.json` with ids prefixed by source (`F3-07`, `E3-02`), then `make.py EP merge-research`.
- Gate: `python3 ../coverage.py EP --stage research` passes.
