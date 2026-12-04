// Studio layout system: named ways to place information inside one 16:9 frame of the big page.
// Loaded by page.html after kit.js. See LAYOUTS.md for when to use each one, and the end of KIT.md for the API.
//
//   const s = L.equationBanner({x: 4000, y: 0}, {w: 1600, h: 900}, {flip: false});
//   L.region('eqpage', s);                       // registers a camera region = the frame
//   eq(beat, f, d, {x: s.banner.x, y: L.textY(s.banner, s.type.eq.size), runs});
//
// Every layout returns named slots. A slot is a box {x, y, w, h, anchor, cx, cy, right, bottom, tx}
// (tx = the x to hand to txt() for that anchor) or a point {x, y}. Lists of slots are arrays.
// Every result also has: _name, _frame {x,y,w,h}, k (frame width / 1600) and type (the type scale scaled by k).
// Common opts: flip (mirror left/right), flipV (mirror top/bottom). Fractions below are of the frame.
(function () {
  const L = window.L = {};
  const BASE_W = 1600;

  // ---------- type scale (world units for a 1600 x 900 frame seen at zoom 0.8) ----------
  // screen height in px at 1080p = size * zoom * 1.5. Keep every label >= 26 world units at the zoom it is seen.
  L.TYPE = {
    display:  { size: 380, font: 'title', c: 'ink',   note: 'one hero glyph per shot' },
    title:    { size: 76,  font: 'title', c: 'ink',   note: 'chapter or shot title, NewsreaderI italic' },
    heading:  { size: 54,  bold: true,    c: 'ink',   note: 'Kalam 700, usually on a highlighter stripe' },
    eq:       { size: 60,                 c: 'ink',   note: 'Kalam 400, symbols carry their role colour' },
    body:     { size: 38,                 c: 'ink',   note: 'Kalam 400, 1 to 4 word labels' },
    note:     { size: 30,                 c: 'quiet', note: 'Kalam 400, secondary labels and sources' },
    scribble: { size: 38, bold: true,     c: 'mark',  rot: -3, note: "teacher's pen, rotated -2 to -5 degrees" },
    cell:     { ratio: 0.45,              c: 'ink',   note: 'number in a matrix cell = 0.45 x cell, with halo' },
    tag:      { size: 28,                 c: 'quiet', note: 'TOY / source tags, the smallest legal text' }
  };
  L.type = (w = BASE_W) => { const k = w / BASE_W, out = {};
    for (const [n, t] of Object.entries(L.TYPE)) out[n] = t.size ? { ...t, size: Math.round(t.size * k) } : { ...t };
    return out; };
  // baseline for text of a given size inside a slot: where = 'top' | 'middle' | 'bottom'
  L.textY = (slot, size, where = 'top') => where === 'middle' ? slot.cy + size * 0.35 : where === 'bottom' ? slot.bottom - size * 0.22 : slot.y + size * 0.8;

  // ---------- frame maths ----------
  function frame(o, sz, opts = {}) {
    const fx = v => opts.flip ? 1 - v : v, fy = v => opts.flipV ? 1 - v : v;
    const X = v => o.x + fx(v) * sz.w, Y = v => o.y + fy(v) * sz.h;
    const swap = a => !opts.flip ? a : a === 'start' ? 'end' : a === 'end' ? 'start' : a;
    const box = (x0, y0, w0, h0, anchor = 'start', extra = {}) => {
      const x = opts.flip ? o.x + (1 - x0 - w0) * sz.w : o.x + x0 * sz.w, y = opts.flipV ? o.y + (1 - y0 - h0) * sz.h : o.y + y0 * sz.h;
      const w = w0 * sz.w, h = h0 * sz.h, a = swap(anchor);
      const b = { x, y, w, h, anchor: a, cx: x + w / 2, cy: y + h / 2, right: x + w, bottom: y + h, tx: a === 'middle' ? x + w / 2 : a === 'end' ? x + w : x, ...extra };
      if (b.rot != null && opts.flip) b.rot = -b.rot;
      return b; };
    const pt = (x, y, extra = {}) => ({ x: X(x), y: Y(y), ...extra });
    return { X, Y, box, pt, swap, k: sz.w / BASE_W };
  }
  const wrap = (name, o, sz, F, slots) => Object.assign({ _name: name, _frame: { x: o.x, y: o.y, w: sz.w, h: sz.h }, k: F.k, type: L.type(sz.w) }, slots);
  const def = (name, fn) => { L[name] = (o, sz = { w: BASE_W, h: 900 }, opts = {}) => { const F = frame(o, sz, opts); return wrap(name, o, sz, F, fn(F, opts, sz)); }; };

  // 1 hero symbol: one giant glyph on the left third, tag and scribble on the right
  def('heroSymbol', (F, o, sz) => ({
    glyph: F.box(0.05, 0.06, 0.40, 0.88, 'start', { size: Math.round(sz.h * 0.84), baseline: F.Y(0.06) + sz.h * 0.74 }),
    tag: F.box(0.52, 0.22, 0.42, 0.13),
    sub: F.box(0.52, 0.40, 0.42, 0.10),
    scribble: F.box(0.56, 0.62, 0.38, 0.13, 'start', { rot: -4 }),
    pointer: { from: F.pt(0.55, 0.72), to: F.pt(0.41, 0.60) } }));

  // 2 equation banner: equation across the top, labels under it, worked example below left, margin notes right
  def('equationBanner', (F, o) => ({
    source: F.box(0.05, 0.04, 0.40, 0.06),
    banner: F.box(0.05, 0.11, 0.68, 0.17),
    under: F.box(0.05, 0.30, 0.68, 0.08),
    worked: F.box(0.05, 0.44, 0.62, 0.50),
    margin: F.box(0.77, 0.08, 0.20, 0.86),
    notes: [0, 1, 2].map(i => F.box(0.77, 0.10 + i * 0.28, 0.20, 0.20)) }));

  // 3 two-column compare (opts.split moves the divider; 0.5 default, 0.42 gives the right side more room)
  def('twoColumn', (F, o) => { const sp = o.split != null ? o.split : 0.5;
    return { headL: F.box(0.06, 0.07, sp - 0.10, 0.12), colL: F.box(0.06, 0.24, sp - 0.10, 0.56),
      headR: F.box(sp + 0.04, 0.07, 0.90 - sp, 0.12), colR: F.box(sp + 0.04, 0.24, 0.90 - sp, 0.56),
      divider: { x: F.X(sp), y1: F.Y(0.07), y2: F.Y(0.82) }, verdict: F.box(0.20, 0.85, 0.60, 0.10, 'middle') }; });

  // 4 before / arrow / after (the after side is bigger and sits higher: it is the payoff)
  def('beforeAfter', F => ({
    headBefore: F.box(0.05, 0.10, 0.32, 0.08), before: F.box(0.05, 0.22, 0.32, 0.52),
    headAfter: F.box(0.58, 0.04, 0.37, 0.08), after: F.box(0.58, 0.16, 0.37, 0.62),
    arrow: { x1: F.X(0.40), y1: F.Y(0.48), x2: F.X(0.55), y2: F.Y(0.46) }, arrowLabel: F.box(0.37, 0.30, 0.21, 0.10, 'middle'),
    caption: F.box(0.05, 0.84, 0.60, 0.08) }));

  // 5 timeline / strip left to right. opts.n stops.
  def('timeline', (F, o) => { const n = o.n || 5, x0 = 0.07, span = 0.86, step = span / n;
    return { title: F.box(0.05, 0.06, 0.55, 0.10), axis: { x1: F.X(0.04), x2: F.X(0.96), y: F.Y(0.56) },
      stops: [...Array(n)].map((_, i) => { const c = x0 + (i + 0.5) * step;
        return { x: F.X(c), y: F.Y(0.56), above: F.box(c - step * 0.4, 0.30, step * 0.8, 0.20, 'middle'), below: F.box(c - step * 0.4, 0.62, step * 0.8, 0.20, 'middle') }; }),
      note: F.box(0.55, 0.86, 0.40, 0.09) }; });

  // 6 vertical cascade: a derivation stepping down and slightly right, one note per step on the right
  def('cascade', (F, o) => { const n = o.n || 4, rowH = 0.84 / n;
    return { steps: [...Array(n)].map((_, i) => F.box(0.05 + i * 0.045, 0.06 + i * rowH, 0.58, rowH * 0.74)),
      notes: [...Array(n)].map((_, i) => F.box(0.72, 0.06 + i * rowH, 0.25, rowH * 0.74)) }; });

  // 7 zoomed detail inset with leader lines: focus is a small box inside main, inset is its enlargement
  def('detailInset', (F, o) => { const fb = o.focus || [0.20, 0.34, 0.10, 0.30];
    const main = F.box(0.05, 0.14, 0.50, 0.72), focus = F.box(...fb), inset = F.box(0.63, 0.08, 0.33, 0.62);
    return { title: F.box(0.05, 0.04, 0.45, 0.08), main, focus, inset, caption: F.box(0.63, 0.76, 0.33, 0.16),
      leaders: [[{ x: focus.right, y: focus.y }, { x: inset.x, y: inset.y }], [{ x: focus.right, y: focus.bottom }, { x: inset.x, y: inset.bottom }]].map(([a, b]) => o.flip ? [{ x: a.x - focus.w, y: a.y }, { x: b.x + inset.w, y: b.y }] : [a, b]) }; });

  // 8 ring / radial: a central object (pushed left of centre) with n satellites on an ellipse
  def('radial', (F, o, sz) => { const n = o.n || 6, cx = 0.40, cy = 0.53, rx = 0.29, ry = 0.36, a0 = (o.start != null ? o.start : -90) * Math.PI / 180;
    return { center: F.box(cx - 0.10, cy - 0.14, 0.20, 0.28, 'middle'),
      sats: [...Array(n)].map((_, i) => { const a = a0 + i * 2 * Math.PI / n, px = cx + rx * Math.cos(a), py = cy + ry * Math.sin(a);
        return F.box(px - 0.09, py - 0.05, 0.18, 0.10, 'middle', { angle: a, hub: F.pt(cx + 0.12 * Math.cos(a), cy + 0.16 * Math.sin(a)), rim: F.pt(cx + (rx - 0.07) * Math.cos(a), cy + (ry - 0.07) * Math.sin(a)) }); }),
      note: F.box(0.79, 0.08, 0.18, 0.22) }; });

  // 9 grid of small multiples. opts.rows, opts.cols
  def('smallMultiples', (F, o) => { const R = o.rows || 2, Cn = o.cols || 3, ax = 0.05, ay = 0.17, aw = 0.90, ah = 0.68, gx = 0.03, gy = 0.04, cap = 0.07;
    const cw = (aw - gx * (Cn - 1)) / Cn, ch = (ah - gy * (R - 1)) / R - cap;
    const cells = [], captions = [];
    for (let r = 0; r < R; r++) for (let c = 0; c < Cn; c++) { const x = ax + c * (cw + gx), y = ay + r * (ch + cap + gy);
      cells.push(F.box(x, y, cw, ch, 'middle')); captions.push(F.box(x, y + ch, cw, cap, 'middle')); }
    return { title: F.box(0.05, 0.04, 0.60, 0.10), cells, captions, takeaway: F.box(0.05, 0.88, 0.90, 0.09) }; });

  // 10 annotated diagram with callouts all around; each callout has a pin on the object and a lead point on its box
  def('calloutDiagram', F => { const spec = [[0.03, 0.10, 'end', 0.36, 0.30], [0.72, 0.08, 'start', 0.64, 0.28], [0.02, 0.45, 'end', 0.32, 0.50], [0.74, 0.47, 'start', 0.68, 0.52], [0.05, 0.80, 'end', 0.38, 0.72], [0.71, 0.82, 'start', 0.62, 0.73]];
    return { title: F.box(0.34, 0.04, 0.32, 0.09, 'middle'), object: F.box(0.32, 0.24, 0.36, 0.50, 'middle'),
      callouts: spec.map(([x, y, a, px, py]) => { const b = F.box(x, y, 0.24, 0.10, a); b.pin = F.pt(px, py); b.lead = { x: b.anchor === 'end' ? b.right + 14 : b.x - 14, y: b.cy }; return b; }) }; });

  // 11 scattered sticky notes (non-uniform sizes and angles)
  def('stickyNotes', F => { const spec = [[0.05, 0.09, 0.27, 0.32, -4], [0.37, 0.05, 0.24, 0.28, 3], [0.67, 0.12, 0.28, 0.32, -2], [0.12, 0.55, 0.28, 0.33, 2.5], [0.48, 0.47, 0.31, 0.38, -3]];
    return { notes: spec.map(([x, y, w, h, r]) => F.box(x, y, w, h, 'middle', { rot: r })), corner: F.box(0.82, 0.86, 0.15, 0.08, 'end') }; });

  // 12 question card with blank space for the viewer's answer
  def('questionCard', F => ({
    card: F.box(0.07, 0.12, 0.48, 0.50, 'start', { rot: -2 }), prompt: F.box(0.09, 0.70, 0.42, 0.08),
    blank: F.box(0.62, 0.26, 0.32, 0.50, 'middle'), hint: F.box(0.62, 0.82, 0.32, 0.08, 'middle') }));

  // 13 split screen: picture left (bigger), numbers right
  def('splitScreen', (F, o) => { const n = o.n || 5;
    return { headPic: F.box(0.05, 0.06, 0.45, 0.08), pic: F.box(0.05, 0.17, 0.50, 0.75), divider: { x: F.X(0.59), y1: F.Y(0.06), y2: F.Y(0.94) },
      headNum: F.box(0.63, 0.06, 0.33, 0.08), rows: [...Array(n)].map((_, i) => F.box(0.63, 0.20 + i * 0.14, 0.33, 0.10)) }; });

  // 14 map / overview of the whole page: chapter islands along a winding path
  def('overviewMap', F => { const c = [[0.15, 0.32], [0.33, 0.68], [0.53, 0.33], [0.71, 0.70], [0.86, 0.34]];
    return { title: F.box(0.04, 0.04, 0.45, 0.09), legend: F.box(0.04, 0.88, 0.50, 0.08),
      zones: c.map(([x, y]) => F.box(x - 0.10, y - 0.12, 0.20, 0.24, 'middle', { pin: F.pt(x, y - 0.17) })), path: c.map(([x, y]) => F.pt(x, y)) }; });

  // 15 diagonal flow: top left to bottom right, two empty triangles for air
  def('diagonal', (F, o) => { const n = o.n || 4;
    const steps = [...Array(n)].map((_, i) => F.box(0.04 + i * 0.19, 0.06 + i * 0.19, 0.25, 0.14));
    return { steps, arrows: steps.slice(1).map((s, i) => { const p = steps[i]; return { x1: p.cx + p.w * 0.1 * (o.flip ? -1 : 1), y1: p.bottom + 6, x2: s.x + s.w * (o.flip ? 0.75 : 0.25), y2: s.y - 6 }; }),
      aside: F.box(0.66, 0.08, 0.30, 0.16), corner: F.box(0.05, 0.74, 0.30, 0.16) }; });

  // 16 L-shape: a tall column on the left, a row along the bottom, an open corner top right
  def('lShape', (F, o) => { const n = o.n || 5, m = o.m || 3;
    return { colHead: F.box(0.05, 0.05, 0.30, 0.08), column: F.box(0.05, 0.15, 0.30, 0.78),
      items: [...Array(n)].map((_, i) => F.box(0.06, 0.16 + i * 0.78 / n, 0.28, 0.78 / n * 0.8)),
      base: F.box(0.39, 0.62, 0.57, 0.32), cells: [...Array(m)].map((_, j) => F.box(0.39 + j * 0.57 / m, 0.62, 0.57 / m * 0.9, 0.32, 'middle')),
      note: F.box(0.58, 0.10, 0.38, 0.16) }; });

  // 17 rule of thirds: subject on the top-right power point (flip / flipV move it), support on the opposite third
  def('thirds', F => ({ subject: F.box(0.51, 0.08, 0.32, 0.50, 'middle', { focus: F.pt(2 / 3, 1 / 3) }),
    label: F.box(0.51, 0.62, 0.32, 0.08, 'middle'), support: F.box(0.06, 0.60, 0.38, 0.32),
    guides: { x: [F.X(1 / 3), F.X(2 / 3)], y: [F.Y(1 / 3), F.Y(2 / 3)] } }));

  // 18 margin conversation: the lesson on the page, the teacher talking back in a ruled margin
  def('marginConversation', (F, o) => { const n = o.n || 3;
    return { page: F.box(0.05, 0.07, 0.60, 0.86), rule: { x: F.X(0.69), y1: F.Y(0.02), y2: F.Y(0.98) },
      notes: [...Array(n)].map((_, i) => F.box(0.72, 0.08 + i * 0.30, 0.25, 0.22, 'start', { target: F.pt(0.62, 0.17 + i * 0.30) })) }; });

  // 19 negative-space reveal: one small thing, a lot of nothing (the reveal box fills later, or never)
  def('negativeSpace', F => ({ object: F.box(0.72, 0.60, 0.16, 0.22, 'middle'), whisper: F.box(0.06, 0.08, 0.40, 0.08),
    label: F.box(0.62, 0.85, 0.34, 0.08, 'middle'), reveal: F.box(0.06, 0.24, 0.56, 0.58) }));

  L.names = ['heroSymbol', 'equationBanner', 'twoColumn', 'beforeAfter', 'timeline', 'cascade', 'detailInset', 'radial', 'smallMultiples',
    'calloutDiagram', 'stickyNotes', 'questionCard', 'splitScreen', 'overviewMap', 'diagonal', 'lShape', 'thirds', 'marginConversation', 'negativeSpace'];

  // ---------- helpers ----------
  // register the frame (grown by pad world units) as a kit camera region, return the slots
  L.region = (name, slots, pad = 0) => { const f = slots._frame; window.region(name, { x: f.x - pad, y: f.y - pad, w: f.w + 2 * pad, h: f.h + 2 * pad }); return slots; };
  // camera key that frames the layout edge to edge (fill < 1 pulls back a little)
  L.cam = (slots, fill = 1) => { const f = slots._frame; return { x: f.x + f.w / 2, y: f.y + f.h / 2, z: +(Math.min(1280 / f.w, 720 / f.h) * fill).toFixed(4) }; };
  // every box slot in a result, flattened: [[name, box], ...]
  L.boxes = slots => { const out = []; const walk = (n, v) => { if (!v || typeof v !== 'object' || n.startsWith('_') || n === 'type') return;
      if (Array.isArray(v)) v.forEach((x, i) => walk(n + i, x)); else if (v.w != null && v.h != null) out.push([n, v]); };
    for (const [n, v] of Object.entries(slots)) walk(n, v); return out; };
  // draw every slot as a dashed pencil box with its name (layout debugging only, never in a final)
  L.debug = (beat, f, slots) => { for (const [n, b] of L.boxes(slots)) { at(beat, f, 0.3, window.rect(b.x, b.y, b.w, b.h, 'quiet', 1), null);
      at(beat, f, 0.3, window.txt(b.x + 6, b.y + 24, n, { c: 'quiet', size: 22 }), null); } };
})();

// =====================================================================
// Part 2: hatke layouts (time and surprise). See LAYOUTS.md part 2.
// These return slots like part 1, plus motion: anim objects to pass to at(..., {anim}) (kit.js motion, opt-in),
// kfade lists for at(..., {kfade}), and camera keys (pushed with camAt, which kit merges with camera.json).
// Anim states are offsets from where a thing was drawn: {x, y, s, sx, sy, r} about the origin (ox, oy).
// =====================================================================
(function () {
  const L = window.L, BASE_W = 1600;
  const mk = (o, sz, opts = {}) => { const fx = v => opts.flip ? 1 - v : v;
    const X = v => o.x + fx(v) * sz.w, Y = v => o.y + v * sz.h;
    const box = (x0, y0, w0, h0, anchor = 'middle', extra = {}) => { const x = opts.flip ? o.x + (1 - x0 - w0) * sz.w : o.x + x0 * sz.w, y = o.y + y0 * sz.h, w = w0 * sz.w, h = h0 * sz.h;
      return { x, y, w, h, anchor, cx: x + w / 2, cy: y + h / 2, right: x + w, bottom: y + h, tx: anchor === 'middle' ? x + w / 2 : anchor === 'end' ? x + w : x, ...extra }; };
    const cbox = (cx, cy, w0, h0, a, e) => box(cx - w0 / 2, cy - h0 / 2, w0, h0, a, e);
    return { X, Y, box, cbox, pt: (x, y, e = {}) => ({ x: X(x), y: Y(y), ...e }), k: sz.w / BASE_W }; };
  const res = (name, o, sz, F, slots) => Object.assign({ _name: name, _frame: { x: o.x, y: o.y, w: sz.w, h: sz.h }, k: F.k, type: L.type(sz.w) }, slots);
  const def = (name, fn) => { L[name] = (o, sz = { w: BASE_W, h: 900 }, opts = {}) => { const F = mk(o, sz, opts); return res(name, o, sz, F, fn(F, opts, sz, o)); }; };
  // deterministic jitter so a 'random' collage is the same every render
  const rnd = seed => () => { seed = (seed * 16807) % 2147483647; return (seed - 1) / 2147483646; };

  // ---------- motion primitives (return anim objects) ----------
  L.anim = (start, keys, ox = 0, oy = 0) => ({ start, keys, ox, oy });
  L.grow = (b, f, d, ox, oy, s0 = 0.05) => L.anim({ s: s0 }, [{ b, f, d, s: 1 }], ox, oy);                 // appears tiny, grows in place
  L.flyFrom = (b, f, d, from, to, s0 = 1) => L.anim({ x: from.x - to.x, y: from.y - to.y, s: s0 }, [{ b, f, d, x: 0, y: 0, s: 1 }], to.x, to.y); // drawn at `to`, waits at `from`
  L.flyTo = (b, f, d, from, to, s1 = 1) => L.anim({}, [{ b, f, d, x: to.x - from.x, y: to.y - from.y, s: s1 }], from.x, from.y); // leaves later
  L.slide = (b, f, d, dx, dy) => L.anim({}, [{ b, f, d, x: dx, y: dy }]);
  L.spin = (b, f, d, deg, ox, oy, extra = {}) => L.anim({}, [{ b, f, d, r: deg, ...extra }], ox, oy);
  L.unfold = (b, f, d, axis, ox, oy) => L.anim(axis === 'x' ? { sx: 0.02 } : { sy: 0.02 }, [{ b, f, d, sx: 1, sy: 1 }], ox, oy);
  L.then = (a, ...more) => ({ ...a, keys: a.keys.concat(...more.map(m => m.keys || m)) });   // append keys (same origin)
  L.fadeAt = (b, f, o = 0, d = 0.6) => [[b, f, o, d]];
  // camera: frame a box (fill < 1 leaves margin) at a moment
  L.camBox = (box, fill = 1) => ({ x: box.x + box.w / 2, y: box.y + box.h / 2, z: Math.min(1280 / box.w, 720 / box.h) * fill });
  L.shot = (b, f, box, fill = 1, move = 1.3) => { const c = L.camBox(box._frame || box, fill); window.camAt(b, f, c.x, c.y, c.z, move); return c; };
  // x positions that centre a row of widths inside a box
  L.rowLayout = (box, widths, gap = 16) => { const tot = widths.reduce((a, w) => a + w, 0) + gap * (widths.length - 1); let x = box.cx - tot / 2; return widths.map(w => { const p = x; x += w + gap; return p; }); };

  // H1 bloom: a seed term sprouts buds on a curling fan; each bud opens into its piece; the pieces gather into one line
  def('bloom', (F, o) => { const P = o.petals || [[0.42, 0.17], [0.64, 0.30], [0.72, 0.56], [0.52, 0.78]];
    return { seed: F.cbox(0.20, 0.50, 0.16, 0.22), petals: P.map(([x, y]) => F.cbox(x, y, 0.24, 0.13, 'middle', { stem: F.pt(x - 0.10, y) })), row: F.box(0.05, 0.44, 0.90, 0.14), caption: F.box(0.05, 0.84, 0.50, 0.08, 'start') }; });

  // H2 fill then collapse: a dense jittered page; everything flies into one point and one symbol grows there
  def('collapse', (F, o) => { const R = rnd(o.seed || 7), cols = o.cols || 6, rows = o.rows || 4, items = [];
    for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) { const w = 0.11 + R() * 0.05, h = 0.13 + R() * 0.06;
      items.push(F.cbox(0.09 + c * (0.82 / (cols - 1)) + (R() - 0.5) * 0.03, 0.13 + r * (0.72 / (rows - 1)) + (R() - 0.5) * 0.04, w, h, 'middle', { rot: (R() - 0.5) * 10 })); }
    const core = F.pt(0.66, 0.46);
    return { items, core, symbol: F.cbox(0.66, 0.46, 0.30, 0.50), caption: F.box(0.06, 0.84, 0.44, 0.08, 'start'),
      suck: (i, b, f, d) => { const it = items[i]; return L.anim({}, [{ b, f, d, x: core.x - it.cx, y: core.y - it.cy, s: 0.04 }], it.cx, it.cy); } }; });

  // H3 spiral inward: items on an inward spiral, each smaller; the camera winds in with them; the answer is the centre
  def('spiral', (F, o, sz) => { const n = o.n || 7, turns = o.turns || 1.25, c = F.pt(0.60, 0.52), R0 = sz.h * 0.44, items = [];
    for (let i = 0; i < n; i++) { const u = i / n, a = -Math.PI * 0.95 + u * turns * 2 * Math.PI, r = R0 * Math.pow(1 - u, 1.15) + sz.h * 0.05;
      const sc = (r / R0) * 0.8 + 0.2; items.push({ x: c.x + r * Math.cos(a) * 1.35, y: c.y + r * Math.sin(a), r, scale: sc, angle: a }); }
    return { center: c, items, R0, cam: i => { const it = items[i], z = Math.min(4, 720 / (it.r * 2.6 + 120)); return { x: (it.x + c.x) / 2, y: (it.y + c.y) / 2, z }; } }; });

  // H4 zoom-through: the camera dives into one cell; a whole page (drawn at full size elsewhere) lives inside it, scaled down.
  // inner = {x, y, w, h} of the full-size inner page; cell = box. Use: group('zt', z.anim); inGroup('zt'); ...draw inner page...; inGroup(null)
  L.zoomThrough = (cell, inner, fill = 0.92) => { const s = Math.min(cell.w / inner.w, cell.h / inner.h) * fill, cx = cell.x + cell.w / 2, cy = cell.y + cell.h / 2;
    const tx = cx - (inner.x + inner.w / 2), ty = cy - (inner.y + inner.h / 2);
    return { s, anim: L.anim({ x: tx, y: ty, s }, [], inner.x + inner.w / 2, inner.y + inner.h / 2), box: { x: cx - inner.w * s / 2, y: cy - inner.h * s / 2, w: inner.w * s, h: inner.h * s },
      dive: (b, f, outerCam, t1 = 1.0, t2 = 1.6) => { const mid = { x: cx, y: cy, z: Math.sqrt(outerCam.z * 1280 / (inner.w * s)) };
        window.camAt(b, f, mid.x, mid.y, mid.z, t1); const fin = L.camBox({ x: cx - inner.w * s / 2, y: cy - inner.h * s / 2, w: inner.w * s, h: inner.h * s });
        window.camAt(b, f + 0.001 + t1 / K.beats[K.beatIdx[b]].dur, fin.x, fin.y, fin.z, t2); return fin; } }; };

  // H5 conveyor: tokens queue on a belt, step into a fixed machine one by one; outputs pop out the other side
  def('conveyor', (F, o, sz) => { const n = o.n || 5, mach = F.box(0.40, 0.22, 0.22, 0.50), belt = F.Y(0.66), sp = sz.w * 0.068;
    const qx = k => mach.x - sp * (k + 0.75), ox = k => mach.right + sp * (k + 0.75);
    return { machine: mach, belt: { x1: F.X(0.02), x2: F.X(0.98), y: belt }, title: F.box(0.05, 0.05, 0.5, 0.09, 'start'),
      queue: [...Array(n)].map((_, i) => ({ x: qx(i), y: belt - sp * 0.45 })), out: [...Array(n)].map((_, i) => ({ x: ox(i), y: belt - sp * 0.45 })), cardW: sp * 0.8,
      // token i (drawn at queue[i]) shifts one slot right at each step; at step i it goes into the machine and vanishes
      tokenAnim: (i, b, steps, d = 0.6) => L.anim({}, steps.slice(0, i + 1).map((f, j) => j < i ? { b, f, d, x: (qx(i - j - 1) - qx(i)) } : { b, f, d, x: mach.cx - qx(i), s: 0.3 }), qx(i), belt - sp * 0.45),
      tokenFade: (i, b, steps, d = 0.6) => [[b, steps[i] + 0.02, 0, d * 0.8]],
      // output j (drawn at out[0]) is born at step j and moves one slot right at each later step
      outAnim: (j, b, steps, d = 0.6) => L.anim({ s: 0.3, x: mach.cx - ox(0) }, [{ b, f: steps[j] + 0.03, d, x: 0, s: 1 }].concat(steps.slice(j + 1).map((f, m) => ({ b, f, d, x: ox(m + 1) - ox(0) }))), ox(0), belt - sp * 0.45) }; });

  // H6 fold-out: a closed card unfolds into four panels (right, then down, then the last corner)
  def('foldOut', F => { const g = 0.02, P = [F.box(0.06, 0.08, 0.43, 0.40, 'start'), F.box(0.51, 0.08, 0.43, 0.40, 'start'), F.box(0.06, 0.50, 0.43, 0.40, 'start'), F.box(0.51, 0.50, 0.43, 0.40, 'start')];
    return { panels: P, hinge: [null, { axis: 'x', x: P[1].x, y: P[1].cy }, { axis: 'y', x: P[2].cx, y: P[2].y }, { axis: 'y', x: P[3].cx, y: P[3].y }],
      open: (i, b, f, d = 0.7) => { const h = [null, { axis: 'x', x: P[1].x, y: P[1].cy }, { axis: 'y', x: P[2].cx, y: P[2].y }, { axis: 'y', x: P[3].cx, y: P[3].y }][i]; return L.unfold(b, f, d, h.axis, h.x, h.y); } }; });

  // H7 wall of everything, then a spotlight cut-out: a dense collage; all but one fade, the one grows into the clear
  def('wallSpotlight', (F, o) => { const R = rnd(o.seed || 11), cols = o.cols || 7, rows = o.rows || 4, items = [];
    for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) { const w = 0.10 + R() * 0.06, h = 0.14 + R() * 0.08;
      items.push(F.cbox(0.08 + c * (0.84 / (cols - 1)) + (R() - 0.5) * 0.035, 0.12 + r * (0.76 / (rows - 1)) + (R() - 0.5) * 0.05, w, h, 'middle', { rot: (R() - 0.5) * 12 })); }
    const stage = F.pt(0.62, 0.46);
    return { items, stage, caption: F.box(0.06, 0.86, 0.40, 0.08, 'start'),
      spotlight: (focus, b, f, d = 1.0, scale = 2.4) => items.map((it, i) => i === focus ? { anim: L.anim({}, [{ b, f: f + 0.02, d, x: stage.x - it.cx, y: stage.y - it.cy, s: scale, r: 0 }], it.cx, it.cy) } : { kfade: [[b, f, 0.1, d * 0.8]] }) }; });

  // H8 breaking frame: a tidy strip of panels; in the last one the drawing escapes the box and lands outside the grid
  def('breakFrame', (F, o) => { const n = o.n || 3, w = 0.88 / n;
    const panels = [...Array(n)].map((_, i) => F.box(0.06 + i * w + 0.01, 0.10, w - 0.02, 0.48, 'middle'));
    const last = panels[n - 1];
    return { panels, captions: panels.map(p => ({ ...p, y: p.bottom + 14, h: 50, cy: p.bottom + 40 })),
      escape: { from: F.pt(0.06 + (n - 0.55) * w, 0.30), c1: F.pt(0.98, -0.12), c2: F.pt(0.40, 1.02), to: F.pt(0.16, 0.80) }, landing: F.box(0.05, 0.72, 0.36, 0.20, 'start'), last }; });

  // H9 scale jump: something tiny next to something huge. Start close on the tiny thing, pull back until the huge one fits.
  def('scaleJump', (F, o, sz) => { const tiny = F.cbox(0.22, 0.80, 0.05, 0.09), tw = sz.w * 0.20, n = o.n || 60, th = o.towerH || sz.h * 4.5, base = F.Y(0.92);
    return { tiny, tinyLabel: F.box(0.10, 0.88, 0.30, 0.07, 'middle'), tower: { x: F.X(0.62) - tw / 2, w: tw, base, top: base - th, n, cardH: th / n }, ground: { x1: F.X(0.02), x2: F.X(0.98), y: base },
      cams: () => [L.camBox({ x: tiny.x - tiny.w * 2.5, y: tiny.y - tiny.h * 2.2, w: tiny.w * 6, h: tiny.h * 6 * 0.5625 * sz.w / sz.h * (tiny.w / tiny.h) }), L.camBox({ x: o.x || F.X(0), y: F.Y(0), w: sz.w, h: sz.h }), L.camBox({ x: F.X(0) - sz.w * 1.5, y: base - th - sz.h * 0.25, w: sz.w * 4, h: th + sz.h * 0.4 })] }; });

  // H10 split reveal: a cover picture splits down the middle; the halves slide apart and show what was underneath
  def('splitReveal', (F, o, sz) => { const cover = F.box(0.06, 0.08, 0.88, 0.84), half = cover.w / 2, shift = o.shift || sz.w * 0.25;
    return { cover, left: { ...cover, w: half, right: cover.x + half }, right: { ...cover, x: cover.x + half, w: half }, under: F.box(0.27, 0.18, 0.46, 0.64), shift,
      open: (b, f, d = 1.2) => [L.slide(b, f, d, -shift, 0), L.slide(b, f, d, shift, 0)] }; });

  // H11 constellation: labelled stars appear scattered, then lines join them one by one into a shape (default: a delta)
  def('constellation', (F, o) => { const S = o.stars || [[0.40, 0.12], [0.30, 0.38], [0.19, 0.66], [0.10, 0.88], [0.40, 0.88], [0.70, 0.88], [0.58, 0.58], [0.40, 0.12]];
    return { stars: S.map(([x, y], i) => F.pt(x, y, { label: F.box(x + (x < 0.4 ? -0.20 : 0.025), y > 0.8 ? y + 0.01 : y - 0.05, 0.18, 0.07, x < 0.4 ? 'end' : 'start') })), name: F.box(0.62, 0.16, 0.34, 0.20, 'start'), note: F.box(0.62, 0.40, 0.34, 0.10, 'start') }; });

  // H12 layer cake: slabs stacked in perspective; the top ones peel up and tilt away, one per phrase
  def('layerCake', (F, o, sz) => { const n = o.n || 5, w = sz.w * 0.40, dep = sz.h * 0.07, gap = sz.h * 0.075, x0 = F.X(0.10), yb = F.Y(0.86);
    const slabs = [...Array(n)].map((_, i) => { const y = yb - i * gap, pts = [[x0, y], [x0 + w, y], [x0 + w + dep * 1.6, y - dep], [x0 + dep * 1.6, y - dep]];
      return { pts, y, x: x0, w, cx: x0 + w / 2 + dep * 0.8, cy: y - dep / 2, label: { x: x0 + w + dep * 2.2, y: y - dep * 0.2 } }; });
    return { slabs, title: F.box(0.05, 0.05, 0.5, 0.09, 'start'),
      peel: (i, b, f, d = 0.9) => { const k = n - 1 - i; return L.anim({}, [{ b, f, d, x: sz.w * (0.06 + 0.03 * k), y: -sz.h * (0.20 + 0.055 * k), r: -7 }], x0, slabs[i].y); } }; });

  // H13 race: two lanes grow side by side as time passes; one runs away, one stays put
  def('race', (F, o) => { const n = o.n || 8;
    return { title: F.box(0.05, 0.05, 0.6, 0.09, 'start'), laneA: F.box(0.20, 0.24, 0.74, 0.18, 'start'), laneB: F.box(0.20, 0.56, 0.74, 0.18, 'start'),
      labelA: F.box(0.03, 0.24, 0.16, 0.18, 'start'), labelB: F.box(0.03, 0.56, 0.16, 0.18, 'start'), clock: F.box(0.62, 0.82, 0.32, 0.10, 'end'), n,
      segA: i => F.box(0.20 + i * 0.74 / n, 0.26, 0.74 / n - 0.006, 0.14, 'middle') }; });

  // H14 rotate reveal: a plain list of values turns 90 degrees and turns out to be a bar chart over time
  def('rotateReveal', (F, o, sz) => { const n = o.n || 6, step = 0.62 / n, rows = [...Array(n)].map((_, i) => F.box(0.08, 0.16 + i * step, 0.30, step * 0.8, 'start'));
    const pivot = { x: F.X(0.17), y: F.Y(0.16 + n * step) }, listH = n * step * sz.h, tx = F.X(0.55) - pivot.x + listH / 2, ty = F.Y(0.80) - pivot.y;
    return { rows, barX: F.X(0.17), barMax: sz.w * 0.22, pivot, title: F.box(0.05, 0.04, 0.5, 0.09, 'start'), after: F.box(0.40, 0.10, 0.56, 0.74), note: F.box(0.06, 0.86, 0.36, 0.08, 'start'),
      turn: (b, f, d = 1.4) => L.anim({}, [{ b, f, d, r: -90, x: tx, y: ty }], pivot.x, pivot.y),
      axis: { x1: F.X(0.55) - listH / 2 + tx * 0 - 20, x2: F.X(0.55) + listH / 2 + 30, y: F.Y(0.80) } }; });

  // H15 words as the diagram: the typography itself shows the idea (a word that fades letter by letter; a word erased and rewritten)
  def('typeDiagram', F => ({ line1: F.box(0.05, 0.10, 0.90, 0.30, 'start'), line2: F.box(0.05, 0.48, 0.60, 0.26, 'start'), note: F.box(0.68, 0.56, 0.28, 0.20, 'start'), caption: F.box(0.05, 0.84, 0.60, 0.08, 'start') }));
  // letters of `word` with sizes size0 * alpha^i on one baseline: [{ch, x, size}]
  L.decayLetters = (word, x, size0, alpha, measure) => { let cx = x; return [...word].map((ch, i) => { const s = size0 * Math.pow(alpha, i), w = measure(ch, s); const o = { ch, x: cx, size: s, w }; cx += w * 1.08 + size0 * 0.03; return o; }); };

  L.hatke = ['bloom', 'collapse', 'spiral', 'zoomThrough', 'conveyor', 'foldOut', 'wallSpotlight', 'breakFrame', 'scaleJump', 'splitReveal', 'constellation', 'layerCake', 'race', 'rotateReveal', 'typeDiagram'];
})();
