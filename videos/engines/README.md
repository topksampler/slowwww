# Engines test: "a move is a theft" (2026-11-14)

One 33 s scene from C++ Ep 1 (beats c4-steal + c4-steal-why), same voice take, same storyboard
(src/BRIEF.md), built five ways. Sound is the voice alone, -16 LUFS, so only the picture differs.

```
 move-theft-0-current.mp4        old kit, static: a red X and a second arrow
 move-theft-1-animejs.mp4        our notebook look (rough.js) + Anime.js timeline + one Proton puff
 move-theft-2-remotion.mp4       React + interpolate/spring
 move-theft-3-motion-canvas.mp4  Code node + signals
 move-theft-4-manim.mp4          Manim CE, Cairo
 move-theft-grid.mp4             1-4 side by side
```

Gate (src/check.py, results in src/gate-*.json), all six files pass:
size, fps, duration, no blank frames, longest freeze, motion onset of each of 12 events
measured per screen cell within -0.15..+0.6 s of its word (detector first proves it catches a
planted 1 s shift), A/V length and start, loudness, true peak, Whisper WER on the mix.
Caught and fixed on the way: Manim's "same address" moment too faint to register, Motion
Canvas printing 0x555e20ed122b0 (an extra 2; found by eye, then OCR on all four).

```
 engine         render    setup pain                          licence            verdict
 -------------  --------  ----------------------------------  -----------------  ----------------
 Anime.js v4    ~110 s    none, drops into our Playwright      MIT                ADOPT into kit.js
 Remotion 4     ~150 s    none (--browser-executable)          free: individual,  backup / rebuild
                                                               <=3-person co.     path
 Motion Canvas  ~70 s     no headless render (drives editor    MIT                no: fragile,
                          UI), npm install hung unpinned       last release       stalled
                                                               Feb 2025
 Manim CE       ~90 s     needed apt pango/cairo, no LaTeX,    MIT                only for equation
                          ligature + font-name quirks                             morphs
```

The other 14 from the post:
- Proton: used for one dust puff. Only deterministic with seeded Math.random and fixed steps, cannot seek. Accent only.
- Motion, Ola, Shifty, TweenJS: tweening, same job as Anime.js. TweenJS last published 2022.
- Two.js, Konva: drawing / interactive canvas. We already draw with SVG + rough.js; interactivity is useless in a video.
- Lottie: plays After Effects exports. Useful only if we bring designer-made animations.
- gifenc: GIF encoder. We ship mp4.
- Three.js, Babylon.js, LUME: 3D. Not needed for 2D explainers today.
- Blender: character rigging. A teacher avatar would be its own project.
- Godot: game engine. No.
- Remotion Skills: agent guidance markdown for Remotion; read it, useful only if we move to Remotion.
