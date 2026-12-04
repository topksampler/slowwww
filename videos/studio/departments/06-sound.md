# Sound

Write sound.json. The pencil bed (follows drawing), camera air and reveal notes are automatic; you set the music, the levels and a few extra cues.

`{"music":{"on":true,"bpm":76},"levels":{"music":1.0,"pencil":1.0,"notes":1.0,"camera":1.0},"cues":[{"beat":"c3-payoff","frac":0.1,"cue":"chime","gain":1.0}]}`
Cues: note (idx 0-8, D major pentatonic), chime, boom (soft low hit), swoosh, paper.

## Rules
- Sound guides attention, it never pokes. At most one cue every 2 seconds; extra cues only for chapter turns and the payoff.
- Music sits well under the voice (the mix ducks it automatically). Slower bpm for dense chapters.
- The editor's report flags sudden rises in the effects track; there should be none.

## Voice delivery (round 3)
The voice department reads each beat's `tone` and `delivery` and maps them to the engine: for Chatterbox, exaggeration and cfg_weight per sentence; for Higgs, a scene description per beat and per-sentence style hints. Pauses come from punctuation plus the script's [pause x] marks, varied, never uniform. Before the mix, listen for: a monotone run of more than three sentences, an emphasis on the wrong word, a gap with no reason.

## Variety engine (round 4)
Every episode now gets its own sound: run `python3 variety.py WORKDIR` after the storyboard, then `python3 build.py WORKDIR remix` (about a minute: audio only, remuxed onto the existing video). See 08-variety.md, Implementation, for the fields.
- **Music** (`music.py`): 7 families, all synthesized, soft and warm: felt piano, marimba and pluck, warm pads, lo-fi electric piano, pizzicato and celesta, soft synth arpeggio, kalimba and bass. Everything high-passed at 85 Hz except the bass layer (60 Hz), low-passed at 2.8-4.2 kHz, room reverb, a slow peak limiter, and the level matched to the approved bed (90th percentile of 100 ms RMS = -29 dBFS), so `levels.music` keeps its meaning. Listen to every family: `python3 music.py demo OUT.wav 15` (or videos/variety-demo-music-only.mp3).
- **Drawing bed** (`softaudio.drawing_bed2`): pencil, chalk, marker, brush. Follows the strokes: shapes are brighter than writing, long strokes swell, irregular stroke wobble instead of a steady hiss (the old bed read as static), sparse soft grains for paper tooth / chalk dust. Same loudness as the old pencil bed, nothing above ~5 kHz.
- **Reveal notes** (`softaudio.note2`): glass, wood, bell, kalimba, felt; 40 ms attacks (70 ms on the first note of the payoff flourish), partials above 6 kHz dropped, pitch from the genome's pentatonic, humanised (+-5 cents, +-12-20 ms, +-1.5 dB).
- sound.json still sets levels (`levels.reveal` scales the genome notes; `levels.notes` stays the old automatic taps), `music.on`, and extra cues (paper, swoosh, boom still play; note and chime cues become the slots that surprise.json schedules).
- The editor's report now also has `sfx_high_pct` (energy above 8 kHz) and `genome`. Keep `sfx_low_pct` and `sudden_rises` at 0. All SFX still pass the 220 Hz high-pass.
