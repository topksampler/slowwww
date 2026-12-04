Anime.js v4 + rough.js + Proton, in our notebook look, rendered by Playwright (same as studio/render.js).
- Easy: one state object eased by one Anime.js timeline (createTimeline({autoplay:false}) + tl.seek(ms)), so every frame is a pure function of time; outBack / inOutCubic / spring easings for free; typing, flights along arcs, the arrow that re-attaches mid-flight were ~180 lines.
- Proton: works only if Math.random is seeded, Proton.USE_CLOCK=false and update() is stepped at a fixed 1/60 s while frames render in order; it cannot seek backwards. Fine for one accent, not a system.
- rough.js arrow is regenerated per frame with a fixed seed: lines do not boil.
- Render: 999 frames in ~110 s (screenshot per frame).
- Licences: Anime.js MIT, Proton MIT, rough.js MIT.
