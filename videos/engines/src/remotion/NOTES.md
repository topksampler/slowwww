Remotion 4.0.543 (React + interpolate/spring, @remotion/paths evolvePath/getTangentAtLength, @remotion/fonts loadFont).
Easy: the timing. One timing.mjs maps words.json to frames and drives both the scene and events.json; each beat is plain arithmetic on frame numbers.
Easy: layout and type. The CSS/flex text and `ch` units let the std::move(a) highlighter sit exactly on the code. Fonts load through loadFont (it calls delayRender), so no frame uses a fallback font.
Easy: the steal. The arrow tail is recomputed every frame from the flying ptr chip, and the arrowhead angle comes from getTangentAtLength.
Fought: no CSS transitions/animations allowed. Everything is hand-written per-frame state, so a 20-element scene is one long component.
Fought: the skills-ref guidance names newer APIs (Interactive.*, Easing.spring, perceptual-scale) that I did not rely on. I used the stable interpolate/spring instead.
Fought: 33.312 s is not a whole number of frames at 30 fps. The output is 999 frames = 33.300 s (inside +-0.04).
Install: npm i took 16 s. The headless-shell download was not attempted: passing --browser-executable /opt/pw-browsers/chromium worked first time.
Render: 1000 frames in about 135-156 s wall time (concurrency 4, PNG frames), plus a few seconds for the ffmpeg trim.
Licence: free for individuals, for-profit companies of up to 3 employees, non-profits, and evaluation. A for-profit organisation with more than 3 employees must buy a Company License.
So one individual making explainer videos, even commercial ones, is covered free. Remotion 5.0 will change the terms slightly (remotion-dev/remotion PR 3750).
