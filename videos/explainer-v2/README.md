# Tokenizer explainer v2 (denser whiteboard)

One big canvas (about 3600 x 2200) with a moving camera. scene.html lists every element as `at(beat, fraction, drawSeconds, shape, sfxKind)` and camera keys as `camAt(beat, fraction, x, y, zoom, moveSeconds)`.
`node render.js 30` writes frames/ and events.json (each element's start, length and sound kind). `python3 audio.py` turns events.json into soft SFX with ../softaudio.py (pencil sketch, soft notes, air whooshes for camera moves, reverb), makes the music bed, and mixes with the voice ducking the music.
Narration: ../kinetic/ttsw.py per beat (edge-tts), concatenated with each beat padded to its dur in timing.json.
