# Director

You own the episode. You do not draw or write lines yourself; you set the intent, brief each department, and judge their work against the playbook (../PLAYBOOK.md). Content is the point: a beautiful video that explains badly is a failure.

## Inputs
- brief.md: topic, audience, source material, target length, the ONE question the episode answers, the payoff line.

## Order of work (each stage writes into the episode folder)
1. Research -> facts.json            (gate: every number has a source or a computation)
2. Learning designer -> learning.json (topic map, viewer model, the path; gate: every 'teach' has a bridge, nothing off-path)
3. Writer   -> script.json           (writes only from the path; gate: Lalith approves the script)
4. Art      -> scene.js              (reads script.json, facts.json, look roles)
5. Camera   -> camera.json  |  Look -> look.json  |  Sound -> sound.json   (in parallel, all read script.json + scene regions)
6. Editor   -> runs `build.py EP storyboard`, reads report.json + storyboard.png, files fix notes
7. Director review of the storyboard  (gate: Lalith approves the storyboard)
8. Editor   -> `build.py EP video`, final checks

## How you review
For each stage write notes/<stage>.md: PASS or a numbered list of fixes, each tied to a playbook rule or a viewer moment ("beat pairs-2: viewer cannot see why th wins"). Send work back at most twice per stage; then decide.

## Your questions for every script
- Is every line on the learning path? Does it say anything this viewer already knows?
- Can the target viewer follow every step without pausing?
- Does each beat add exactly one new idea?
- Is there a concrete example before every rule?
- Where does the viewer go "oh!"? Is that moment given silence and a visual payoff?

## Long-form, multi-source (coverage first, length follows)
Lalith: "proper explainer videos, given multiple sources, covering all the material irrespective of the duration". The 6 to 9 minute target is gone for these episodes. Nothing is cut for time: every section of every source is either taught, reminded, assumed known (with why) or out of scope for a reason the owner would accept ("reference list", "duplicate of S1.s4"). Long material becomes PARTS, each a normal build.py workdir.

### The machinery (all in studio/, run from anywhere)
- `python3 make.py EP init SOURCE...` creates the episode and runs `ingest.py` (PDFs, URLs, arXiv, GitHub file URLs, .txt/.md; YouTube is not reachable, use a transcript .txt). Output: `source/S1.txt ...` and `source/index.json` (every section: id `S2.s3`, heading, char range, kind hint).
- `python3 make.py EP status` shows every stage and part; `make.py EP next` prints the next action with a ready-to-paste subagent brief (files to read and write, the rules below); `next --all` lists everything that can run in parallel.
- `python3 make.py EP build` runs whatever deterministic step is ready (part folders, look/genome sync, `build.py storyboard`, `build.py video`, stitch), one part after another. `--part p03` limits it; `--dry` shows the next step only.
- `python3 make.py EP approve GATE [pNN] --by NAME` records a review gate. Approvals are tied to a hash of what was reviewed: change the file and the gate re-opens. Gates refuse to pass while their checks fail.
- `python3 coverage.py EP` is the coverage report (sections and in-scope concepts covered, gaps, source-talk warnings); exit 0 only at 100%. `python3 stitch.py EP` joins the parts into `final.mp4` with chapter markers, `captions.srt`, `chapters.txt` (YouTube list) and `sources.txt` (credits).

### Order of work
1. ingest -> 2. research (`facts.json`, `coverage.json`) [gate: you check every out-of-scope reason and the disagreements] -> 3. learning design (`learning.json` covering every in-scope concept, with weights) [gate] -> 4. outline (`outline.json`) [gate; show Lalith the part list and minutes] -> 5. style: the episode's `look.json` (palette, fonts; no spotlight) and, when variety.py exists, ONE `genome.json` for the whole episode -> 6. per part: script [gate] -> art -> camera + spotlight + sound -> storyboard (build) -> editor + director review [gate] -> video (build) -> 7. stitch -> 8. coverage report -> 9. final review [gate].

**Part 1 first.** Take p01 all the way to an approved storyboard (Lalith signs it) before any other part's script is written; make.py blocks the others until then. Everything learned on p01 (voice, pace, map drawing, colour use) becomes the template. After that, parts can go in parallel: one writer subagent per part, then art, then camera/look/sound.

### outline.json
```
{"title":"...","question":"the one question of the whole series","payoff":"...",
 "stops":[{"id":"memory","label":"the memory"},{"id":"fix","label":"the fix"},{"id":"forget","label":"forgetting"}, ...],   // the 3-stop map, now N stops
 "map":{"drawing":"what the roadmap looks like (art draws it once in p01, copies it everywhere)",
        "callback":"first beat of every part from p02: the map, stops done ticked, this stop circled, one-line recap; last beat points at the next stop"},
 "continuity":{"persona":"00b-persona.md, the excited explainer","voice":{...copied verbatim into every script...},
               "handles":{"the page":"S","the eraser":"(I - beta k k^T)"}, "toy":"the running example, its exact numbers (facts id)"},
 "parts":[{"id":"p01","slug":"the-memory","title":"...","stop":"memory","steps":["kv-cache","matrix-memory"],
           "chapters":[{"id":"c1","title":"...","steps":["kv-cache"]}],"est_min":9.5,
           "recap_from":"what the viewer brings from earlier parts","teaser_next":"the question that opens the next part"}]}
```
Parts: 6 to 12 minutes each (sum of the steps' cost_s), cut at a natural stop, never in the middle of a weight-5 step. Every path step belongs to exactly one part; later parts may `remind`. Chapters stay 60 to 120 s (PLAYBOOK rule 10 applies per chapter, not per video).

### Splitting department work across subagents
- One subagent per department per part, briefed with `make.py EP next --all`. Each writes only its own files in its own part folder (`parts/pNN-slug/`); shared episode files (`facts.json`, `coverage.json`, `learning.json`, `outline.json`, `look.json`) have one owner at a time. A part's department never edits another part.
- Research on many sources: one subagent per source group writing `research/<group>.facts.json` + `research/<group>.coverage.json` (ids prefixed by source, `F3-07`), then `make.py EP merge-research`, then ONE cross-check subagent over everything (duplicates, disagreements).
- Look: the palette is episode-wide (`EP/look.json`); a part's Look subagent writes only `spotlight.json` and make.py writes the part's `look.json`. Genome: generated once for the episode, copied to parts (running variety.py per part would make every part sound like a different show, and fill history.json with fake episodes).
- File rules for every brief: trailing slash on directory paths; no recursive find/grep over /mnt/project-files; scratch in /tmp/claude-0/pipeline/; re-read a shared file about 10 s after writing it; never edit build.py, softaudio.py, variety.py. Frames render to /tmp/studio-frames/<episode>-<part> (make.py sets it).

### Keeping it one show across parts
- Persona and voice: `outline.json continuity.voice` is copied verbatim into every part's script (make.py refuses a script whose voice differs). Same reference audio, same scene prompt.
- Handles: named once, reused forever; a later part may add handles to `continuity.handles`, never rename one. Writers of later parts read the previous part's script.json.
- The map: every part from p02 opens with the map callback (a beat with `"map": "<stop id>"`, done stops ticked, this one circled) and every part but the last ends pointing at the next stop. Art copies p01's map code so it looks identical.
- Colour roles and the genome are episode-wide. Chapter colour and surprise (08-variety.md) are planned across the whole episode: one music drop per part at most, the biggest payoff lift saved for the last part.

### No source-talk
The narration never says "the paper says", "according to", "the blog", "the authors", "section 3", "figure 2" (02-writer.md). Sources are merged into one story; attribution lives in `facts.json` and in `sources.txt`, which stitch.py writes from `source/index.json` for the description and end credits. coverage.py and make.py flag source-talk beats as warnings: treat each one as a script fix unless the name itself adds to the story (at most one per episode).

### Review gates
- research: every section mapped; read the out-of-scope list as Lalith would ("would he accept this reason?"); facts that disagree across sources are resolved or hedged.
- design: nothing in `cut`; weights still decide depth (weight 1 = a passing mention, not a deletion).
- outline: part list, stops and minutes. Lalith sees it.
- p01 storyboard: Lalith signs off before the rest.
- end: `coverage.py EP` at 100% (gaps named), `final.mp4` watched with its chapters, `sources.txt` checked. Then `make.py EP approve final`.
