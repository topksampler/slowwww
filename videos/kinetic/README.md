# Kinetic text prototype

Bold condensed text on paper, words appear as they are spoken and key words jump, cut with real screenshots (issue pages rendered from the reader PDFs with pdftoppm) and small custom animations.

1. beats.json: one narration line per beat.
2. `python3 ttsw.py "<line>" b0` -> b0.mp3 + b0.json (word timings from edge-tts WordBoundary). timing.json collects {dur, words} per beat.
3. scene.html: one scene function per beat with update(localTime); word times drive every pop, slam and fly-in.
4. `node render.js 30` -> frames/; `node render.js 30 2.3,9.4` renders stills only.
5. ffmpeg: pad each beat's audio to dur+0.25, concat, mux with frames.

## Sound
`python3 audio.py` synthesizes everything from numpy (no samples, no licences): sfx.wav (pops, whooshes, counter ticks, paper slaps, impact, pen scribbles, chime) placed from the same word timings as scene.html, and bgm.wav (92 bpm lo-fi loop, Fmaj7 Em7 Dm7 Cmaj7). Mix: music ducks under the voice with ffmpeg sidechaincompress, then amix + alimiter. Output: videos/kinetic-text-prototype-sound.mp4.
