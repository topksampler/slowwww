# Reproduce (Motion Canvas 3.17.2)

```bash
cd /tmp/w/motion-canvas/src
# pinned + --legacy-peer-deps: an unpinned `npm i @motion-canvas/*` made npm 10.9 loop
# forever in the peer-dep resolver (38k "placeDep REPLACE" lines, 100% CPU, never finished)
npm i -D --legacy-peer-deps @motion-canvas/core@3.17.2 @motion-canvas/2d@3.17.2 \
  @motion-canvas/ui@3.17.2 @motion-canvas/vite-plugin@3.17.2 @motion-canvas/ffmpeg@3.17.2 \
  vite@4 typescript@5 @lezer/cpp @lezer/highlight @codemirror/language
# (or just `npm ci --legacy-peer-deps` with the committed package-lock.json)

node render.mjs      # = npm run render
```

`render.mjs` starts `vite` (the editor) on :9000 if nothing is there, opens it in headless
Chromium via Playwright (`require('playwright')`), checks fonts + Rendering settings
(1920x1080, 30 fps, scale 1, Image sequence/png; same values are in `project.meta`), clicks
**Render**, waits for the button to go from "Abort" back to "Render", collects the `MCEVENT`
console lines that `scenes/cast.tsx` logs at each storyboard beat (-> `../events.json`), then
encodes `../frames/project/*.png` to `../picture.mp4` with ffmpeg (libx264 crf16 yuv420p,
no audio, last frame held, cut at words.json `duration`).

Interactive editing instead: `npx vite` and open http://localhost:9000/.

Files: `project.ts` (awaits `fonts.ts` before makeProject), `scenes/cast.tsx` (the scene),
`fonts/` (copies of /tmp/w/fonts), `words.json` (copy of /tmp/w/words.json, drives timing).
