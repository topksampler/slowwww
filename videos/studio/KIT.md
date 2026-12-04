# Studio kit API (for scene.js)

`window.SCENE = () => { ... }` holds the scene. World units: the camera at zoom 1 shows 1280 x 720.

- `region(name, {x,y,w,h})` names an area; later elements belong to it (camera targets and spotlight use it).
- `at(beat, frac, seconds, shape, sfx)`: draw `shape` starting at `frac` (0..1) of `beat`, taking `seconds`. sfx: 'sketch' | 'write' | 'reveal' | null.
- Shapes: `txt(x,y,s,{c,size,a:'middle',bold,font:'title'})`, `rect(x,y,w,h,c,sw)`, `ell(cx,cy,w,h,c,sw)`, `circ(cx,cy,d,c)`, `line(x1,y1,x2,y2,c,sw)`, `path(svgD,c,sw)`, `arrow(x1,y1,x2,y2,c,sw)`, `loopArrow(cx,cy,r,c)`.
- Components (spread over `span` of the beat, return geometry): `docStack(b,f,span,{x,y,n})`, `boxRow(b,f,span,{x,y,items,w,h,gap,c,size,bold})` -> {cx(k), left(k), right, bottom}, `table(b,f,span,{x,y,w,rows:[[left,right,colorRole,when]],title,col2})` (when = frac or [beat,frac]), `net(b,f,span,{x,y,layers,dx,dy})` -> {left,right,cy}, `bracket(b,f,span,{x1,x2,y})`.
- Colour roles: ink, quiet, accent, good, warn, note, arrow, edge.
- Fonts: hand = Kalam (all labels), title = look.titleFont (CaveatBrush default; also PermanentMarker, Shrikhand, Bungee, RubikMonoOne, Inter).
- Example: episodes/v2/scene.js (the 54 s tokenizer explainer, about 70 lines).

## Maths components (added for Episode 1)

All take `(beat, frac, span, opts)` like the other components and write on in sequence. Roles are look roles (key, value, beta, error, gate, ink, quiet ...).

- `eq(b, f, span, {x, y, size=56, runs})` writes an equation. `runs` is a list of `[text, role, 'sub'|'sup'|null, id]`. Leading and trailing spaces in a run become gaps. Returns `{ids, x, right, y}`, where `ids[id] = {x, y, w, h, cx, bottom}` so you can hang labels, braces and boxes off any symbol.
- `matrix(b, f, span, {x, y, M, cell=52, label, role, hi:{col|row, role}, changed:[[i,j]], changedRole='value', shade=true, size})` draws a grid of numbers, shaded by magnitude, with an optional highlighted row or column and changed cells in a second colour.
- `vec(b, f, span, {x, y, vals, role, orient:'col'|'row', cell=48, label, size})` draws a bracketed vector.
- `bars(b, f, span, {x, y, vals, role, label, h=120, w=28, max})` draws a small bar plot (negative values hang below the axis).
- `card(b, f, d, {x, y, w=120, h=76})` draws an index card with a key strip and a value strip (the memory-slot metaphor).
- `measure(s, size, font)` returns a text width.

Camera: with no camera.json and no `camAt` calls, the camera frames the union of all regions.

## Layouts (layouts.js, loaded by page.html after kit.js)

Design guide: LAYOUTS.md. Catalogue: episodes/layout-catalogue/ and layouts-catalogue.png.

- `L.<name>(origin {x,y}, size {w,h} = {w:1600,h:900}, opts)` returns named slots for one frame. Names: heroSymbol, equationBanner, twoColumn, beforeAfter, timeline, cascade, detailInset, radial, smallMultiples, calloutDiagram, stickyNotes, questionCard, splitScreen, overviewMap, diagonal, lShape, thirds, marginConversation, negativeSpace (also `L.names`).
- A box slot is `{x, y, w, h, anchor, cx, cy, right, bottom, tx}` (`tx` is the x to pass to `txt` for that anchor); some carry extras (`rot`, `pin`, `lead`, `target`, `hub`, `rim`, `focus`, `size`, `baseline`). Points are `{x, y}`; repeated slots are arrays (`stops`, `steps`, `cells`, `notes`, `sats`, `zones` ...).
- Every result also has `_name`, `_frame`, `k` (frame width / 1600) and `type`: the type scale scaled to the frame (`type.title`, `heading`, `eq`, `body`, `note`, `scribble`, `tag`, `display`, `cell.ratio`), so `txt(x, y, s, {size: s.type.body.size})` reads the same size at any shot.
- opts for all: `flip` (mirror left/right; anchors swap), `flipV` (mirror top/bottom). Per layout: timeline `n`; cascade `n`; diagonal `n`; radial `n`, `start`; smallMultiples `rows`, `cols`; splitScreen `n`; lShape `n`, `m`; marginConversation `n`; twoColumn `split`; detailInset `focus: [fx,fy,fw,fh]`.
- `L.region(name, slots, pad=0)` registers the frame as a kit `region` (so later elements belong to it) and returns the slots.
- `L.cam(slots, fill=1)` -> `{x, y, z}` that frames the layout edge to edge (copy into camera.json; frame 1600x900 gives z 0.8).
- `L.textY(slot, size, 'top'|'middle'|'bottom')` -> a text baseline inside a slot. `L.TYPE` is the unscaled type scale, `L.type(w)` scales it.
- `L.boxes(slots)` lists every box; `L.debug(beat, frac, slots)` draws them as labelled pencil boxes (planning only).

```js
const s = L.region('eqpage', L.equationBanner({x: 4000, y: 0}, {w: 2000, h: 1125}));
eq('b-eq', 0.2, 0.3, {x: s.banner.x, y: L.textY(s.banner, s.type.eq.size, 'middle'), size: s.type.eq.size, runs});
at('b-eq', 0.6, 0.5, txt(s.notes[0].x, L.textY(s.notes[0], s.type.scribble.size), 'this one!', {c: 'mark', size: s.type.scribble.size, bold: true}), 'write');
```

## Motion (kit.js, added for layouts part 2; opt-in, existing scenes are unchanged)

- `at(beat, frac, dur, shape, {sfx, anim, kfade, group})`. The string form `at(..., 'sketch')` still works.
- `anim = {start: {x, y, s, sx, sy, r}, ox, oy, keys: [{b, f, d, x, y, s, sx, sy, r}]}`: after it is drawn, an element is moved (x, y offset from where it was drawn), scaled (s, sx, sy) and rotated (r, degrees) about (ox, oy). `start` holds before the first key; each key eases from the previous state to its own values over `d` seconds.
- `kfade = [[beat, frac, opacity, seconds]]`: opacity keyframes (multiplies with the spotlight). Checks ignore anything below 0.5.
- `group(name, anim)` plus `inGroup(name)` / `inGroup(null)`: every element drawn while the group is set gets the same anim (use it to rotate or shrink a whole drawing).
- `camAt(beat, frac, x, y, z, move)` keys from the scene are now merged with camera.json keys (before, camera.json replaced them). Keep consecutive keys at least one `move` apart.
- Rotated text or shapes that also get an anim: put the rotation on an inner node (the `rotG` helper in episodes/layout-catalogue-2/scene.js does this), because the anim owns the element's `transform`.

## Layouts part 2 (layouts.js)

Motion primitives (return anim objects): `L.anim(start, keys, ox, oy)`, `L.grow(b, f, d, ox, oy, s0)`, `L.flyFrom(b, f, d, fromPt, toPt, s0)` (drawn at `to`, waits at `from`), `L.flyTo(b, f, d, fromPt, toPt, s1)`, `L.slide(b, f, d, dx, dy)`, `L.spin(b, f, d, deg, ox, oy)`, `L.unfold(b, f, d, 'x'|'y', ox, oy)`, `L.then(a, ...more)`, `L.fadeAt(b, f, o, d)` (a kfade). Camera: `L.camBox(box, fill)`, `L.shot(b, f, box, fill, move)`. Rows: `L.rowLayout(box, widths, gap)`.

Hatke layouts (`L.hatke` lists them; each takes `(origin, size, opts)` and returns slots plus schedulers):
- `L.bloom` -> seed, petals[] (stem), row, caption
- `L.collapse` -> items[] (rot), core, symbol, suck(i, b, f, d)
- `L.spiral({n, turns})` -> items[] {x, y, r, scale}, center, cam(i)
- `L.zoomThrough(cellBox, innerFrame, fill)` -> {s, anim (for `group`), box, dive(b, f, outerCam)}
- `L.conveyor({n})` -> machine, belt, queue[], out[], cardW, tokenAnim(i, b, steps), tokenFade(i, b, steps), outAnim(j, b, steps)
- `L.foldOut` -> panels[4], open(i, b, f, d)
- `L.wallSpotlight` -> items[], stage, spotlight(focus, b, f) -> per item {anim} or {kfade}
- `L.breakFrame({n})` -> panels[], escape {from, c1, c2, to}, landing
- `L.scaleJump({n, towerH})` -> tiny, tower {x, w, base, top, n, cardH}, ground
- `L.splitReveal` -> cover, left, right, under, open(b, f, d) -> [leftAnim, rightAnim]
- `L.constellation({stars})` -> stars[] (label), name, note
- `L.layerCake({n})` -> slabs[] {pts, label}, peel(i, b, f, d)
- `L.race({n})` -> laneA, laneB, segA(i), clock
- `L.rotateReveal({n})` -> rows[], barX, barMax, turn(b, f, d), axis
- `L.typeDiagram` -> line1, line2, note, caption; `L.decayLetters(word, x, size0, alpha, measure)`

Worked examples of every one: episodes/layout-catalogue-2/scene.js.
