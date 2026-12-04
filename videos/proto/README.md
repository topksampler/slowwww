# Whiteboard explainer prototype

Hand-drawn-diagrams-on-black explainer, fully generated in the sandbox.

1. beats.json: one narration sentence per beat (Claude writes these).
2. TTS per beat: `python3 tts.py "<text>" b0.mp3 b0.srt` (edge-tts, free; patches certifi to the proxy CA). Durations go in durs.json (audio length + 0.45s).
3. scene.html: diagram as code (rough.js shapes, Kalam/Inter fonts). Each element is `at(beat, fraction, drawSeconds, shape)`; paths draw on via stroke-dashoffset, text writes on via a growing clip.
4. `node render.js 24` -> frames/ (Playwright screenshots); `node render.js 24 30` renders one still at t=30s.
5. ffmpeg: pad and concat beat audio, then mux with frames (see thread for the exact commands).
