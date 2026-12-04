# Variety director: engineered prediction error

Lalith: "not every video should have the same BGM, SFX, same pattern. The most important dopamine release is prediction error, and that can be systematically induced."

The brain rewards the gap between what it predicted and what happened. No gap is boring. A random gap is noise. The reward comes from a gap the viewer can make sense of a moment later: "oh! of course". So the job has two halves:
1. **Build expectations on purpose.** Repetition, rhythm and a consistent grammar teach the viewer what comes next.
2. **Break them at the moments that matter, in a way that resolves.** A break should land on a teaching moment (a reveal, a twist, the payoff) so the surprise is tied to the idea, not just to the edit.

This works at three time scales. Each one has its own tools.

## 1. Across episodes: the style genome (no two videos sound or move the same)
Every episode gets a `genome.json`, generated from a seed, that fixes its sensory identity:
- **Music:** style family (felt piano, marimba and pluck, warm pads, lo-fi electric piano, pizzicato and celesta, soft synth arpeggio, kalimba and bass, ...), key and mode, tempo, chord progression, instrument layers per section, swing.
- **SFX palette:** drawing texture (pencil, chalk, marker, brush), note timbre for reveals (glass, wood, bell, kalimba, felt), the scale those notes come from (matched to the music's key), the transition sound family.
- **Visual accents:** a highlighter trio and pen colour from a palette bank, the title treatment, the camera's default rhythm (calm drifts, or snappy cuts).
- **Structure:** which intro shape (cold-open story, a wrong answer, a challenge, a number that shouldn't be true), which layout families lead.

`studio/history.json` remembers the genomes of past episodes. A new genome must differ from the last 3 episodes in music family, key, tempo band and SFX palette. Viewers of a channel learn its *grammar* (the house look and persona stay constant), but never its *surface*.

## 2. Within an episode: the expectation curve
Plan surprise like a score, from the script's beats:
- **Establish, establish, break.** A pattern (a layout, a sound, a rhythm of reveals) is shown 2 or 3 times, then broken once, at a reveal. Example: three beats each end with a soft note; the fourth reveal gets silence instead, then the note arrives a half-second late, an octave up.
- **The music drop.** Music thins out over the 2 to 4 s before a key reveal, drops to silence on the reveal line, and comes back with a new layer (a new instrument or a key lift). Never more than 2 or 3 drops per episode, or the trick becomes the pattern.
- **Chapter colour.** Each chapter changes one musical thing (instrument, register, tempo by +-6 bpm, or relative minor). The ear notices a new room has started.
- **Payoff lift.** The final payoff gets the biggest change: a modulation up a step, the full arrangement, or, the reverse, everything stripped back to one instrument.
- **Surprise budget.** About one strong prediction error per 60 to 90 s, and one small one (a timing shift, an unexpected layout, a reversed camera move) every 20 to 30 s. Calm stretches between them matter: they rebuild the expectation that the next break will violate.

## 3. Within a beat: micro-surprise
- Vary note timing, pitch and loudness slightly (humanise): no two reveal notes identical.
- Drawing sounds follow the actual stroke: fast strokes are brighter, long strokes swell, writing is softer than shapes.
- Sometimes the visual arrives a fraction before the word, sometimes just after. Never mechanically on the beat.

## Content-level prediction error (the strongest kind)
The writer and learning designer use it directly:
- **Ask for a prediction, then subvert it:** "What do you think the memory says? Three? Five? ... It says a smudge of both." (Pilot v2 does this. It is the model to copy.)
- **The wrong turn:** walk the obvious fix, show it fail, then the real fix.
- **The scale shock:** a number that should not be true ("four numbers, forever").
Mark these beats in script.json with `"surprise": "prediction" | "wrong-turn" | "scale" | "twist"`. The variety director schedules the sound and visual breaks on exactly those beats.

## Guardrails
- Surprise never fights the teaching: no break during a definition or while an equation is being built.
- No loud surprises: every break respects the soft-attack, no-sub-bass rules (see 06-sound.md). Silence is the strongest surprise we have.
- The persona and the house grammar stay constant. Only the surface varies.

## Output
`genome.json` (from `python3 variety.py WORKDIR [--seed N]`) and `surprise.json` (the scheduled breaks). build.py reads both: music and SFX come from the genome, and drops, delays and lifts come from surprise.json.

## Implementation
Files: `variety.py` (genome + expectation curve), `music.py` (music engine), `softaudio.py` (SFX palettes: `drawing_bed2`, `note2`, `flourish`), `build.py` (reads both files), `history.json` (one entry per episode).

**Run it after the storyboard** (it needs `timing.json` for word times):
```
python3 variety.py episodes/EP/ [--seed N] [--history PATH] [--no-record]
python3 build.py episodes/EP/ remix     # audio only: new sound + mix, remuxed onto the existing video.mp4 (video stream copied)
python3 build.py episodes/EP/ video     # a full build uses genome.json / surprise.json too
```
No genome.json / surprise.json in the folder: build.py plays the old fixed bed, so old episodes build as before. Delete both files to go back.

**Genome** (`genome.json`): music family (7: felt_piano, marimba_pluck, warm_pads, lofi_ep, pizz_celesta, synth_arp, kalimba_bass), key, mode (major, dorian, lydian, minor), bpm and tempo band, progression (from a bank, checked so no diminished chord plays), swing, humanise, payoff shape (step-up, full, strip); `sections` = the chapter colours: one section per chapter (or per beat-id prefix when the script has under 3 chapters, rooms under 12 s merge), each changing exactly one thing (+layer, -layer, register +-12, tempo +-6, relative minor/major). Dense rooms (mostly `careful` or equation beats) only thin out or slow down. SFX: drawing texture (pencil, chalk, marker, brush), note timbre (glass, wood, bell, kalimba, felt), the note scale (pentatonic of the key: never clashes), a 2-note signature. Visual and structure fields (highlighter trio + pen, camera rhythm, intro shape, lead layouts) are suggestions for the look, camera and writer departments; nothing reads them automatically yet.

**History**: a new genome differs from the last 3 *other* episodes in family, key, tempo band (56-65, 66-73, 74-81, 82-89, 90-100), texture and note timbre. Re-running variety.py for the same folder replaces its entry; `--no-record` leaves the history alone (use it for experiments). The first run seeded history.json with the earlier episodes (all lo-fi EP in D, pencil).

**Expectation curve** (`surprise.json`), all computed from script.json + timing.json:
- Candidates: a `surprise` field (score 3), a `wow` beat (2.2), the answer after a question with a long pause (prediction, 2), "One more thing" / twist (2), a Name/Payoff idea (1.5), a scale word like hundreds/forever (1).
- Guarded beats get no break: `careful` tone, equation being built (`S_`, `_{`, `^T`, `= [` in `show`), definitions.
- `lift`: the payoff beat, 0.25 s before it starts. `drop`: at most 2 (strong budget = total / 75 s, the lift counts), 50 s apart, not within 25 s of the payoff; the music thins over 2-3.5 s, is silent from the emphasis word, and returns after the phrase with a new layer (on a new downbeat, chord I).
- `note`: the hand-placed `note` cues in sound.json are the slots: establish (the signature) twice, then break (`late-octave`, `inverted`, `extra-step`, `silent-then-high`, or `with-return` when a drop is on that beat: the note comes back with the music, an octave up). `chime` cues become a `flourish` in the palette timbre (in the lifted key after a step-up).
- `rest` (the moving layer skips about a bar) and `visual` hints fill the calm stretches every 20-30 s.
Every event stores `beat` + `offset`; build.py recomputes the time, so a re-voice keeps breaks on their words. Hand-edit surprise.json freely (move, delete, change a variant), then `remix`.
