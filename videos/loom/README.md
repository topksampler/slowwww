# Loom

One timeline for sound and picture. Many small agents, each with one narrow job, weave it.
Replaces the Score engine (studio/score) and the sound half of studio/build.py. The drawing kit (kit.js, layouts.js,
scene files) is kept as it is: the picture was the part that worked.

## The idea in one picture

```
                        +-----------------------------------------------+
                        |                 session.json                  |
   voice takes  ------> |  clips    every sound, with its reason        |
   word timings ------> |  buses    voice, music, notes, pen, room,     |
   picture.json ------> |           master                              |
   (the picture         |  lanes    fader moves over time               |
    describing itself)  |  picture  retimes, underlines                 |
                        |  pins     values a person fixed               |
                        |  journal  who changed what, and why           |
                        +-----------------------------------------------+
                             ^  small proposals            | read
                             |  (own lane only)            v
     +--------+ +------+ +-------+ +------+ +-----+ +-------+ +--------+ +--------+
     | voice  | | duck | | carve | | pen  | |note | | space | | master | | word   |  ... 24 agents
     | level  | |      | |       | |place | |time | |       | |        | | sync   |
     +--------+ +------+ +-------+ +------+ +-----+ +-------+ +--------+ +--------+
                             ^                              |
                             | measurements (the field)     v
                        +-----------------------------------------------+
                        |  console: session -> stems -> master          |
                        |  (deterministic: same session, same sound)    |
                        +-----------------------------------------------+
                                             |
                                             v
                        +-----------------------------------------------+
                        |  gate: 30+ checks on the stems and on the     |
                        |  delivered file. Nothing is shared before it  |
                        |  passes.                                      |
                        +-----------------------------------------------+
```

There is no conductor. Agents never call each other and do not know the others exist. Each one reads the session
and the measurements of the last render, and proposes changes to the few parameters it owns. The kernel accepts a
proposal only if it is inside the agent's lane, not pinned by a person, and bigger than a just-noticeable step.
The loop ends when nobody has anything left to change. C++ Ep 1 (13 min) settles in 4 rounds.

They still work together, through the sound itself. Example: `duck` lowers the music under speech until it measures
17 LU under the voice. That makes the whole mix quieter, so `master` trims up. That is two agents cooperating without
either knowing about the other.

## The music director (audio only, added 2026-11-11)

Loom is the console. Above it now sits a director, and under the director, departments. One reading of the scene drives all of them.

```
   script
     |
     v
  +----------------------------------------------------------------------+
  | DIRECTOR  director/read.py                                           |
  | arc: 2 to 4 themes, each tied to an idea, one peak, one quietest beat |
  | per beat: emotion -> toward, valence, arousal, tension, function,    |
  | turning points on exact words (drop, sting, lift, land, hush)        |
  +----------------------------------------------------------------------+
        |                    |                     |               |
        v                    v                     v               v
  +-----------+      +---------------+      +-----------+    +-----------+
  | VOICE     |      | ORCHESTRA     |      | EFFECTS   |    | AIR       |
  | mouth.py  |      | compose.py    |      | spotted,  |    | spotted,  |
  | voice.py  |      | orchestra.py  |      | not yet   |    | not yet   |
  | ear.py    |      | 26 desks,     |      | voiced    |    | voiced    |
  | takes +   |      | real samples  |      |           |    |           |
  | a picker  |      |               |      |           |    |           |
  +-----------+      +---------------+      +-----------+    +-----------+
        \                    |                     /               /
         v                   v                    v               v
  +----------------------------------------------------------------------+
  | LOOM console: seating, hall, duck, carve, even, peaks, master, gate  |
  +----------------------------------------------------------------------+
```

How a feeling becomes notes (director/compose.py, one table at the top of the file):

| the reading says | the orchestra does |
|---|---|
| valence | mode: major, dorian, aeolian, phrygian at the darkest |
| arousal | tempo (56 to 116), how much the inner parts move |
| tension | a held bass note under changing chords, harmony that does not close |
| texture | which desks play at all. Silence and solo are real choices |
| a turning point on a word | the bar line is bent so a downbeat lands on that word. drop: held notes stop, one low thud. sting: plucked chord. lift: harp run and swell into it. land: bass arrives on the key note. hush: everything fades before it |
| a theme | its own melody and solo instrument, written in scale steps so it darkens with the mode, entered in the breaths between phrases so it answers the voice |

Voice: the Ep 1 takes were measured (director/ear.py). 80% of 354 phrases ended on the same fall, half of all pauses were between 0.48 and 0.71 s, and the tone written for each beat (excited, careful...) made no measurable difference: one scene prompt had been used for every beat. Now each beat is played from the director's note, each beat hears the one before it, the script is reworded for the mouth with the facts held by a check (mouth.py), and every line is recorded several times; the picker keeps the take that says the right words with the least sameness and is still the same voice.

Console additions: `orch_seat` (stage position, depth, hall send; never levels a desk), `music_even` (narrows the orchestra's slow swing 3 to 1 for a speaking voice), `music_peaks` (dips an accent only where it crowds its word), a hall that returns into the music bus.

```
python3 -m director.read  EPISODE DIR                    # the reading (DeepSeek, about 3 cents an episode)
python3 -m director.mouth DIR [chapter]                  # reword for the mouth, facts checked
python3 -m director.voice plan DIR CAST chapter          # jobs for each casting; then modal run director/modal_voice.py --which higgs|orpheus
python3 -m director.voice judge DIR CAST                 # words kept + sameness for every take
python3 -m director.orchestra probe SF2 DIR/probe.json   # how each sampled instrument really behaves
python3 -m director.scene DIR CAST directed SCENE SF2    # pick takes, compose, record desks, build the session
python3 -m loom.kernel SCENE settle && python3 -m loom.kernel SCENE render
python3 -m loom.checks SCENE --listen && python3 -m director.checks SCENE
```

Samples: Sonatina Symphonic Orchestra sf2 (CC Sampling Plus), from Hugging Face dataset mileslilly/soundfonts; played by fluidsynth. Found by the probe: the flute preset sounds an octave high, sustained strings take 0.5 to 1.2 s to speak (notes are sent early), timpani keys 24 to 36 are hits one octave below pitch, 96 to 108 are crescendo rolls.

Not done: effects and room air are spotted by the director but nobody plays them yet. The composer is rules, not taste: it cannot know if a tune is good.

## Why this shape

- The earlier engine was clever where it did not need to be (auctions, evolution, a simulated listener) and thin
  where audio needs craft: gain staging, ducking that knows the words, de-essing, placement, one shared room,
  loudness and true-peak control. This one is a mixing console first.
- An agent that owns one fader cannot make a mess of the whole mix. A bad agent is found by reading its lane in the
  journal and fixed or removed by itself.
- A language model cannot hear. So the agents that set levels are measuring agents, not language models. Language
  models are used where words matter: spotting (which moment deserves a sound) and turning a person's note into pins.

## The agents

| agent | owns | job |
|---|---|---|
| voice_level | take gain | every narration take to the same loudness |
| voice_edges | take fades | no take can click at its ends |
| voice_ride | ride lane | rides the voice phrase by phrase, at most 3 dB, moves only in pauses |
| voice_tone | voice high-pass, EQ | trims only bands that stick out of the voice's own spectrum |
| voice_dynamics | compressor, de-esser | gentle 2.2:1, de-ess the sharpest 3% of S sounds |
| voice_bus | voice fader | the voice sits at its target; everything is balanced against it |
| music_balance | layer gain, pan, send, filters | bass centre, moving parts left and right of the voice |
| music_form | form lane | full, pad or out per beat; fades at the ends |
| music_level | music fader | how loud the music is in pauses |
| duck | duck lane | music down before the first word, back only in real pauses |
| carve | carve lane | clears 1.5 to 4.5 kHz in the music while the voice talks |
| pen_spot | pen clips | one quiet pen sound per stroke the picture draws |
| pen_place | pen pan, time | each pen sound where its stroke is on screen, locked to its frame |
| pen_level | pen gain, mute | far under the voice; thins out pile-ups |
| pen_bus | pen fader, filters | holds the pen's loudest moments at the set distance; no low end, no hiss band |
| note_spot | note clips | spotted moments become a figure made from the chord the music is playing |
| note_time | note nudge | slides each note into the breath after its word |
| note_place | note pan, send | leans toward where the picture is active |
| note_level | note gain, mute | by measured loudness; quieter under a word; min 12 s apart |
| fx_bus | effects fader, filters | nothing below 200 Hz or above 7 kHz; hard limit under the voice |
| space | room, voice send | one small room shared by everything, held well under the voice |
| master | trim, ceiling | delivery loudness and true peak; no compression |
| word_sync | picture retime | moves a drawing that appears late against the words it shows |
| point | picture underlines | on a still board, underlines a written word as it is spoken |

## Control over small details

Everything is addressable, and a person's word beats every agent.

```
python3 -m loom.kernel SES why clips/nt-03/gain_db              # who set it, and why
python3 -m loom.kernel SES pin clips/nt-03/gain_db -30 too loud # fix it; agents adapt around it
python3 -m loom.kernel SES pin clips/pn-0412/mute true          # remove one pen stroke
python3 -m loom.kernel SES pin targets/music_under_voice 20     # music further back everywhere
python3 -m loom.note   SES "the pen is too loud in the cold open, music up a touch in the pauses"
python3 -m loom.kernel SES settle                               # everyone re-balances around the pins
```

`mix-sheet.md` in the session folder lists every bus, note, layer and take with the path to pin.

## Running an episode

```
python3 -m loom.align  EPISODE                   # word timings from the audio as it really is
python3 -m loom.ingest EPISODE SES               # takes, words, music layers, spotting. No mix decisions.
node   picture/export.js STUDIO SES              # the picture describes itself -> SES/picture.json
python3 -m loom.kernel SES prepare               # agents that need no sound yet (picture retimes, spotting)
python3 picture/build.py STUDIO SES x --picture-only    # picture: parallel shards, only changed frames are drawn
python3 -m loom.kernel SES settle                # agents weave the mix until quiet
python3 picture/build.py STUDIO SES out.mp4 --from-video SES/picture.mp4   # put the master on the picture
python3 -m loom.checks SES --video out.mp4 --listen     # the gate
python3 -m loom.look SES look.png --from 185 --to 200   # spectrogram + levels + words for any stretch
node   picture/still.js STUDIO SES OUTDIR 13.3 15.2     # frames at exact seconds
```

Work on local disk, not on the project mount (slow, and it drops the working directory mid-run).

## Time: the takes are the truth

In C++ Ep 1 the word timings had been taken before the pauses in each take were retimed. The audio got longer, the
timings did not, so every drawing and cue anchored to a word ran ahead of the voice: 1.2 s at the median by the end
of a beat, 5 s at worst. The old checks compared against the same stale timings, so they passed.

The loom treats the audio as the only clock. `align` re-times every word from the take itself. The scene keeps the
timings it was authored against (so each anchor still finds the word its author meant), and a warp carries the whole
picture timeline onto the true word times: every shared word is a fixed point. The gate now has a check that fails
when the voice is talking where no word is timed.

## The gate

Each detector first proves itself on a planted fault (a click, a 40 Hz tone, hiss, dead air, a phase flip). A
detector that misses its own fault is reported as broken. Then, on the real mix: loudness, true peak, voice even
across beats, voice clear of music, consonant band clear, music present in pauses, no effect near the voice, pen far
under the voice, notes in breaths, no clicks on any stem, no woofer, no bass in effects, no hiss in pauses, voice
dead centre, survives mono, no dead air, pen locked to strokes, every sound has a reason, every bus setting traced,
pins respected, agents settled, no agent left its lane. On the delivered file: length, audio offset against the
master, picture changes on the frame the timeline says, blank frames, frozen stretches.

## What it does not do

- It does not make the voice. A take that sounds fake stays fake; levelling and tone cannot fix a read.
- Spotting still comes from a language model reading the script. The loom voices and places what was spotted.
- The meters are not ears. They catch faults that can be measured. Whether it feels right is Lalith's call, and his
  notes go in as pins.
