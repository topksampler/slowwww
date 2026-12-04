// C++ episode 0: The machine model. Boards of 1600x900 on a grid (col*1800, row*1050); the camera visits one board per idea (z 0.8).
//   row 0: cold open | where-do-these-bytes-live + byte row | MAP (four questions; returns for the recap, payoff, teaser)
//   row 1: the street (addresses) | sizes (char/int/double) | copies     row 2: references | pointers | r = r + 1
//   row 3: struct S padding | struct T vs T2 | alignment ruler           row 4: arrays + pointer arithmetic | char,char,int | stack and heap
//   row 5: dangling reference (g++ vs clang) | vector handle + heap | push_back doubling      row 6: cold open replayed
window.SCENE = () => {
  const NS = 'http://www.w3.org/2000/svg', CAM = document.getElementById('cam');
  const RC = rough.svg(document.getElementById('s'));
  const HAND = 'Kalam, "WenQuanYi Zen Hei"';
  window.MISSES = [];

  // ---------- timing by spoken word (Whisper words from timing.json) ----------
  const NUMW = { zero: '0', one: '1', two: '2', three: '3', four: '4', five: '5', six: '6', seven: '7', eight: '8', nine: '9', ten: '10', twelve: '12', sixteen: '16', twenty: '20', thirty: '30', forty: '40' };
  const norm = s => { s = s.toLowerCase().replace(/[^a-z0-9]/g, ''); return NUMW[s] || s; };
  const clamp = f => Math.max(0, Math.min(0.97, f));
  const W = (b, word, from = 0, fb = 0.5, off = 0) => { const B = K.beats[K.beatIdx[b]]; const tgts = word.split('|').map(norm);
    for (const w of B.words) { const fr = w[1] / B.dur; if (fr + 1e-6 < from) continue; if (tgts.some(tg => norm(w[0]).startsWith(tg))) return clamp(fr + off); }
    window.MISSES.push(b + ':' + word); return fb; };
  const SEC = (b, s) => s / K.beats[K.beatIdx[b]].dur;

  // ---------- drawing helpers (pilot + catalogue-2 set, with motion) ----------
  const measure = (s, size, font) => { const t = document.createElementNS(NS, 'text'); t.setAttribute('font-size', size); t.setAttribute('font-family', font || HAND); t.textContent = s; CAM.appendChild(t); const w = t.getComputedTextLength(); CAM.removeChild(t); return w; };
  const fontOf = o => o.font === 'title' ? K.look.titleFont : null;
  const rotG = (sh, deg, cx, cy) => () => { const e = sh(); if (!deg) return e; const g = document.createElementNS(NS, 'g'); e.node.setAttribute('transform', `rotate(${deg} ${cx} ${cy})`); g.appendChild(e.node); return { ...e, node: g }; };
  const T = (b, f, x, y, s, o = {}) => { let size = Math.max(26, o.size || 32); if (o.maxW) { const w0 = measure(s, size, fontOf(o)); if (w0 > o.maxW) size = Math.max(26, Math.floor(size * o.maxW / w0)); }
    o = { ...o, size }; const d = o.d || Math.min(0.9, Math.max(0.3, s.length * 0.04));
    let sh = txt(x, y, s, o); if (o.rot) sh = rotG(sh, o.rot, x, y);
    at(b, f, d, sh, { sfx: o.sfx === undefined ? 'write' : o.sfx, anim: o.anim, kfade: o.kfade });
    const w = measure(s, size, fontOf(o)); const x0 = o.a === 'middle' ? x - w / 2 : o.a === 'end' ? x - w : x;
    return { x: x0, right: x0 + w, w, y, cx: x0 + w / 2, size }; };
  const D = (b, f, d, shape, o = {}) => at(b, f, d, o.rot ? rotG(shape, o.rot, o.rx, o.ry) : shape, { sfx: o.sfx === undefined ? 'sketch' : o.sfx, anim: o.anim, kfade: o.kfade });
  const raw = fn => () => ({ node: fn(), kind: 'path' });
  const opt = o => Object.assign({ roughness: 1.0, bowing: 1, strokeWidth: 2.2 }, o);
  const hatch = (x, y, w, h, role, gap = 7, angle = -41, wt = 1.2) => raw(() => RC.rectangle(x, y, w, h, { stroke: 'none', fill: C(role), fillStyle: 'hachure', hachureGap: gap, hachureAngle: angle, fillWeight: wt, roughness: 0.7 }));
  const blob = (cx, cy, w, h, role, style = 'solid') => raw(() => RC.ellipse(cx, cy, w, h, { stroke: 'none', fill: C(role), fillStyle: style, hachureGap: 6, fillWeight: 1.4, roughness: 1.4 }));
  const dot = (cx, cy, d, role) => raw(() => RC.circle(cx, cy, d, { stroke: C(role), strokeWidth: 1.5, fill: C(role), fillStyle: 'solid', roughness: 0.5 }));
  const ring = (cx, cy, d, role, sw = 2.2, dash) => raw(() => RC.circle(cx, cy, d, opt({ stroke: C(role), strokeWidth: sw, roughness: 0.6, ...(dash ? { strokeLineDash: [6, 6] } : {}) })));
  const dline = (x1, y1, x2, y2, role = 'quiet', sw = 1.8) => raw(() => RC.line(x1, y1, x2, y2, opt({ stroke: C(role), strokeWidth: sw, roughness: 0.6, strokeLineDash: [8, 8] })));
  const dpath = (d, role = 'quiet', sw = 2) => raw(() => RC.path(d, opt({ stroke: C(role), strokeWidth: sw, roughness: 0.6, strokeLineDash: [10, 10] })));
  const drect = (x, y, w, h, role = 'quiet', sw = 2) => raw(() => RC.rectangle(x, y, w, h, opt({ stroke: C(role), strokeWidth: sw, roughness: 0.7, strokeLineDash: [9, 9] })));
  const paper = (x, y, w, h, role = 'ink', sw = 2, fill) => raw(() => RC.rectangle(x, y, w, h, opt({ stroke: C(role), strokeWidth: sw, fill: fill ? C(fill) : K.look.background, fillStyle: 'solid', roughness: 0.8 })));
  const fmt = v => typeof v === 'string' ? v : '' + (Math.round(v * 100) / 100);
  const tick = (x, y, s = 1, role = 'value') => path(`M ${x - 14 * s} ${y} L ${x - 4 * s} ${y + 12 * s} L ${x + 16 * s} ${y - 14 * s}`, role, 3.4);
  const cross = (x, y, s = 1, role = 'error') => () => { const g = document.createElementNS(NS, 'g'); g.appendChild(RC.line(x - 13 * s, y - 13 * s, x + 13 * s, y + 13 * s, opt({ stroke: C(role), strokeWidth: 3 }))); g.appendChild(RC.line(x + 13 * s, y - 13 * s, x - 13 * s, y + 13 * s, opt({ stroke: C(role), strokeWidth: 3 }))); return { node: g, kind: 'path' }; };
  const arrowHead = (x1, y1, x2, y2, role, sw = 2.6) => () => { const g = document.createElementNS(NS, 'g'); g.appendChild(RC.line(x1, y1, x2, y2, opt({ stroke: C(role), strokeWidth: sw }))); const a = Math.atan2(y2 - y1, x2 - x1), L_ = 12 + sw * 2; for (const s of [-1, 1]) g.appendChild(RC.line(x2, y2, x2 - L_ * Math.cos(a + s * 0.5), y2 - L_ * Math.sin(a + s * 0.5), opt({ stroke: C(role), strokeWidth: sw, roughness: 0.6 }))); return { node: g, kind: 'path' }; };
  const toy = (b, f, x, y, k = 1) => { D(b, f, 0.3, rect(x, y, 80 * k, 38 * k, 'quiet', 1.6), { sfx: null }); T(b, f + 0.01, x + 40 * k, y + 28 * k, 'TOY', { c: 'quiet', size: 28 * k, a: 'middle', sfx: null }); };
  const HL = (b, f, x, y, w, h, role = 'hlYellow', d = 0.45, o = {}) => D(b, f, d, raw(() => { const g = document.createElementNS(NS, 'g');
      const p = RC.line(x, y + h / 2, x + w, y + h / 2 + (o.tilt || 0), { stroke: C(role), strokeWidth: h, roughness: 0.35, bowing: 0.4, disableMultiStroke: true });
      p.querySelectorAll('path').forEach(q => q.setAttribute('stroke-linecap', 'butt')); g.appendChild(p); return g; }), { sfx: null, anim: o.anim, kfade: o.kfade });
  const HW = (b, f, x, y, s, o = {}, role = 'hlYellow') => { const sz = Math.max(26, o.size || 32), w = measure(s, sz, fontOf(o)), x0 = o.a === 'middle' ? x - w / 2 : o.a === 'end' ? x - w : x;
    HL(b, f, x0 - sz * 0.25, y - sz * 0.62, w + sz * 0.5, sz * 0.72, role, 0.4, { tilt: o.tilt || 0, kfade: o.kfade }); return T(b, f + 0.015, x, y, s, o); };
  const UNDER = (b, f, x1, x2, y, role = 'mark', d = 0.45, o = {}) => D(b, f, d, path(`M ${x1} ${y} Q ${(x1 + x2) / 2} ${y + 7} ${x2} ${y - 3}`, role, 3.4), o);
  const CIRC = (b, f, cx, cy, w, h, role = 'mark', d = 0.5, o = {}) => D(b, f, d, ell(cx, cy, w, h, role, 3.2), { sfx: o.sfx === undefined ? 'sketch' : o.sfx, kfade: o.kfade, anim: o.anim });
  const POINT = (b, f, x1, y1, x2, y2, bend = 60, role = 'mark', d = 0.5, o = {}) => D(b, f, d, () => { const g = document.createElementNS(NS, 'g');
      const mx = (x1 + x2) / 2, my = (y1 + y2) / 2, Ln = Math.hypot(x2 - x1, y2 - y1), nx = -(y2 - y1) / Ln, ny = (x2 - x1) / Ln, cx = mx + nx * bend, cy = my + ny * bend;
      g.appendChild(RC.path(`M ${x1} ${y1} Q ${cx} ${cy} ${x2} ${y2}`, opt({ stroke: C(role), strokeWidth: 3, roughness: 0.7 })));
      const a = Math.atan2(y2 - cy, x2 - cx); for (const s of [-1, 1]) g.appendChild(RC.line(x2, y2, x2 - 20 * Math.cos(a + s * 0.5), y2 - 20 * Math.sin(a + s * 0.5), opt({ stroke: C(role), strokeWidth: 3, roughness: 0.5 })));
      return { node: g, kind: 'path' }; }, o);
  const pin = (b, f, x, y, o = {}) => { D(b, f, 0.3, dot(x, y, 26, 'mark'), { sfx: 'sketch', kfade: o.kfade }); D(b, f + 0.01, 0.3, line(x, y + 12, x, y + 52, 'mark', 3.4), { sfx: null, kfade: o.kfade }); };

  // equation writer: runs = [text, role, 'sub'|null, id, {sup, supc, font, b, f}]; opts anim / kfade apply to every glyph
  const EQ = (b, f, span, { x, y, size = 52, a = 'start', runs, dry, anim, kfade }) => {
    const items = runs.map(r => { const [s0, c, k, id, ex] = r; const lead = s0.match(/^ */)[0].length, trail = s0.match(/ *$/)[0].length, s = s0.trim(); const fs = k ? size * 0.62 : size; const e = ex || {};
      const font = e.font === 'title' ? K.look.titleFont : null; const w = s ? measure(s, fs, font) : 0, ws = e.sup ? measure(e.sup, size * 0.62) : 0; return { s, c, k, id, e, lead, trail, fs, wm: w, w: k === 'sub' ? Math.max(w, ws) : w + (ws ? ws + 3 : 0) }; });
    let total = 0; items.forEach(it => { total += it.lead * size * 0.22 + (it.k === 'sub' ? size * 0.05 : 0) + it.w + (it.k ? 3 : 0) + it.trail * size * 0.22 + size * 0.06; });
    let cx = a === 'middle' ? x - total / 2 : a === 'end' ? x - total : x; const x0 = cx, ids = {};
    items.forEach((it, i) => { cx += it.lead * size * 0.22 + (it.k === 'sub' ? size * 0.05 : 0); const yy = it.k === 'sub' ? y + size * 0.24 : y;
      const fb = it.e.b || b, ff = it.e.f != null ? it.e.f : f + span * i / items.length; const o = { c: it.c || 'ink', size: it.fs, font: it.e.font };
      if (it.s && !dry) at(fb, ff, Math.max(0.18, Math.min(0.5, it.s.length * 0.1)), txt(cx, yy, it.s, o), { sfx: i % 3 ? null : 'write', anim, kfade: it.e.kfade || kfade });
      if (it.e.sup && !dry) at(fb, ff + 0.005, 0.2, txt(cx + (it.k === 'sub' ? 0 : it.wm + 3), y - size * 0.4, it.e.sup, { c: it.e.supc || it.c || 'ink', size: size * 0.62 }), { sfx: null, anim, kfade });
      if (it.id) ids[it.id] = { x: cx, y: y - size * 0.75, w: it.w, h: size, cx: cx + it.w / 2, right: cx + it.w, bottom: y + size * 0.3 };
      cx += it.w + (it.k ? 3 : 0) + it.trail * size * 0.22 + size * 0.06; });
    return { ids, x: x0, right: cx, y, w: cx - x0, cx: (x0 + cx) / 2, top: y - size * 0.85, bottom: y + size * 0.35, size }; };
  const eqW = (runs, size) => EQ(0, 0, 0, { x: 0, y: 0, size, runs, dry: true }).w;
  const eqFit = (runs, maxW, maxSize) => Math.min(maxSize, Math.floor(100 * maxW / eqW(runs, 100)));
  const sub = (s, role = 'ink', id, ex) => [s, role, 'sub', id, ex];
  const kT = (role = 'key', ex = {}) => ['t', role, 'sub', null, { sup: 'T', supc: role, ...ex }];

  // 2-D matrix in graph-paper cells; cellFx['i,j'] = {b, f, c}
  const MAT = (b, f, span, { x, y, M, cell = 80, role = 'ink', size, hatchFn, numRole, label, labelSize = 44, sw = 2.4, cellFx = {}, kfade }) => {
    const n = M.length, m = M[0].length, fs = size || Math.round(cell * 0.45);
    D(b, f, 0.5, rect(x, y, m * cell, n * cell, role, sw), { kfade });
    for (let i = 1; i < n; i++) D(b, f + span * 0.04, 0.3, line(x, y + i * cell, x + m * cell, y + i * cell, 'quiet', 1.3), { sfx: null, kfade });
    for (let j = 1; j < m; j++) D(b, f + span * 0.04, 0.3, line(x + j * cell, y, x + j * cell, y + n * cell, 'quiet', 1.3), { sfx: null, kfade });
    const g = { x, y, w: m * cell, h: n * cell, right: x + m * cell, bottom: y + n * cell, cx: x + m * cell / 2, cy: y + n * cell / 2, cellX: j => x + j * cell + cell / 2, cellY: i => y + i * cell + cell / 2 };
    if (label) T(b, f, x - 18, g.cy + labelSize * 0.35, label, { size: labelSize, a: 'end', kfade });
    M.forEach((r, i) => r.forEach((v, j) => { if (v == null) return; const cf = cellFx[i + ',' + j] || {}; const cb = cf.b || b, ff = cf.f != null ? cf.f : f + span * (0.12 + 0.8 * (i * m + j) / (n * m));
      const hs = hatchFn ? hatchFn(i, j, v) : null; if (hs) hs.forEach((hr, k) => D(cb, ff, 0.3, hatch(x + j * cell + 6, y + i * cell + 6, cell - 12, cell - 12, hr, Math.max(6, cell * 0.12), k ? 41 : -41, 0.9), { sfx: null, kfade }));
      T(cb, ff + 0.005, g.cellX(j), g.cellY(i) + fs * 0.36, fmt(v), { size: fs, a: 'middle', halo: true, c: cf.c || (numRole ? numRole(i, j, v) : 'ink'), sfx: null, d: 0.25, kfade }); }));
    return g; };
  // half-circle dial 0..1
  const DIAL = (b, f, { cx, cy, r = 70, role = 'beta', label, labelSize = 44 }) => {
    D(b, f, 0.6, raw(() => RC.arc(cx, cy, 2 * r, 2 * r, Math.PI, 2 * Math.PI, false, opt({ stroke: C(role), strokeWidth: 2.6 }))));
    D(b, f + 0.01, 0.4, line(cx - r - 8, cy, cx + r + 8, cy, role, 2), { sfx: null });
    [[0, '0'], [1, '1']].forEach(([v, s]) => { const a = Math.PI * (1.12 + 0.76 * v); D(b, f + 0.02, 0.2, line(cx + (r - 10) * Math.cos(a), cy + (r - 10) * Math.sin(a), cx + (r + 6) * Math.cos(a), cy + (r + 6) * Math.sin(a), role, 2), { sfx: null });
      T(b, f + 0.03, cx + (r + 28) * Math.cos(a), cy + (r + 28) * Math.sin(a) + 10, s, { c: role, size: 28, a: 'middle', sfx: null }); });
    const a = Math.PI * 1.6; D(b, f + 0.04, 0.4, line(cx, cy, cx + (r - 14) * Math.cos(a), cy + (r - 14) * Math.sin(a), role, 3.4), { sfx: null });
    if (label) T(b, f + 0.02, cx, cy + labelSize + 6, label, { c: role, size: labelSize, a: 'middle', bold: true }); };
  // a hand-drawn digit 5 (a path, so a smudge of 3 and 5 is not two overlapping labels)
  const five = (x0, y0, s, role) => path(`M ${x0 + 60 * s} ${y0} L ${x0 + 12 * s} ${y0} L ${x0 + 6 * s} ${y0 + 46 * s} Q ${x0 + 72 * s} ${y0 + 28 * s} ${x0 + 66 * s} ${y0 + 72 * s} Q ${x0 + 56 * s} ${y0 + 106 * s} ${x0} ${y0 + 92 * s}`, role, 5 * s);
  const fills4 = ['hlYellow', null, 'hlPink', 'hlMint', null];

  // ---------- C++ board helpers (episode 0) ----------
  // roles: char = key (blue), int = beta (ochre), double = value (green), pointer = gate (violet), padding = quiet hatch,
  //        stack = hlMint wash, heap = hlPink wash, mark = the teacher's pen, term* = terminal card
  const MONO = '"JetBrains Mono", "DejaVu Sans Mono", monospace';
  const mono = (x, y, s, o = {}) => () => { const e = txt(x, y, s, o)(); e.node.setAttribute('font-family', MONO); e.node.setAttribute('xml:space', 'preserve'); e.node.style.whiteSpace = 'pre'; e.node.setAttribute('font-weight', o.bold ? 700 : 400); return e; };
  const MW = (s, size) => s.length * size * 0.6;
  const M = (b, f, x, y, s, o = {}) => { const size = o.size || 30; at(b, f, o.d || Math.min(0.9, Math.max(0.25, s.length * 0.035)), mono(x, y, s, { ...o, size }), { sfx: o.sfx === undefined ? 'write' : o.sfx, anim: o.anim, kfade: o.kfade });
    const w = MW(s, size), x0 = o.a === 'middle' ? x - w / 2 : o.a === 'end' ? x - w : x; return { x: x0, right: x0 + w, w, y, cx: x0 + w / 2 }; };
  // code card: lines = [string | [string, frac]] written in order across span; returns per-line geometry and a column helper
  const CODE = (b, f, span, { x, y, w, lines, size = 30, title = 'main.cpp', lh, kfade, fr = [] }) => {
    lh = lh || size * 1.45; const h = 64 + lines.length * lh + 14;
    D(b, f, 0.45, paper(x, y, w, h, 'ink', 2.2), { kfade });
    D(b, f + 0.005, 0.3, line(x, y + 46, x + w, y + 46, 'quiet', 1.4), { sfx: null, kfade });
    at(b, f + 0.01, 0.3, mono(x + 18, y + 33, title, { c: 'quiet', size: 26 }), { sfx: null, kfade });
    const out = { x, y, w, h, bottom: y + h, right: x + w, ly: [], col: (i, c) => x + 24 + c * size * 0.6 };
    lines.forEach((ln, i) => { const s = Array.isArray(ln) ? ln[0] : ln; const ff = Array.isArray(ln) && ln[1] != null ? ln[1] : (fr[i] != null ? fr[i] : f + 0.03 + span * i / Math.max(1, lines.length));
      const yy = y + 46 + 16 + (i + 0.72) * lh; out.ly.push(yy);
      if (s) M(Array.isArray(ln) && ln[2] ? ln[2] : b, ff, x + 24, yy, s, { size, c: s.trim().startsWith('//') ? 'quiet' : 'ink', sfx: i % 2 ? null : 'write', kfade }); });
    return out; };
  // terminal card: dark, lines = [string | [string, frac, role, beat]]
  const TERM = (b, f, span, { x, y, w, lines, size = 27, title = 'terminal', lh, kfade }) => {
    lh = lh || size * 1.5; const h = 52 + lines.length * lh + 12;
    D(b, f, 0.4, paper(x, y, w, h, 'term', 2, 'term'), { sfx: 'sketch', kfade });
    [0, 1, 2].forEach(k => D(b, f + 0.005, 0.2, dot(x + 22 + k * 22, y + 24, 12, ['error', 'beta', 'value'][k]), { sfx: null, kfade }));
    at(b, f + 0.01, 0.3, mono(x + 100, y + 32, title, { c: 'termDim', size: 24 }), { sfx: null, kfade });
    const out = { x, y, w, h, bottom: y + h, right: x + w, ly: [] };
    lines.forEach((ln, i) => { const [s, ff0, role, bb] = Array.isArray(ln) ? ln : [ln]; const ff = ff0 != null ? ff0 : f + 0.04 + span * i / Math.max(1, lines.length);
      const yy = y + 52 + (i + 0.75) * lh; out.ly.push(yy);
      if (s) M(bb || b, ff, x + 22, yy, s, { size, c: role || 'termText', sfx: null, d: 0.25, kfade }); });
    return out; };
  // byte row: n cells; addr(i) -> label under the cell (or null)
  const ROW = (b, f, span, { x, y, n, cell = 64, h, addr, addrSize = 26, vals, role = 'ink', kfade }) => {
    h = h || cell; D(b, f, 0.5, rect(x, y, n * cell, h, role, 2.2), { kfade });
    for (let i = 1; i < n; i++) D(b, f + span * i / n, 0.15, line(x + i * cell, y, x + i * cell, y + h, 'quiet', 1.4), { sfx: null, kfade });
    if (addr) for (let i = 0; i < n; i++) { const s = addr(i); if (s) at(b, f + span * i / n, 0.2, mono(x + i * cell + cell / 2, y + h + addrSize + 8, s, { c: 'quiet', size: addrSize, a: 'middle' }), { sfx: null, kfade }); }
    if (vals) vals.forEach((v, i) => { if (v != null) at(b, f + span * (i + 0.5) / n, 0.2, mono(x + i * cell + cell / 2, y + h / 2 + 10, '' + v, { c: 'quiet', size: 26, a: 'middle' }), { sfx: null, kfade }); });
    return { x, y, n, cell, h, bottom: y + h, right: x + n * cell, cx: i => x + i * cell + cell / 2, at: i => x + i * cell, mid: y + h / 2 }; };
  // colour a run of cells as one box; label tag above; hatch for padding
  const FILL = (b, f, d, R, i0, n, role, o = {}) => { const x = R.at(i0) + 3, w = n * R.cell - 6, y = R.y + 3, hh = R.h - 6;
    D(b, f, d, hatch(x, y, w, hh, role, o.pad ? 7 : 5, o.pad ? 41 : -41, o.pad ? 1.1 : 1.6), { sfx: 'sketch', kfade: o.kfade });
    if (!o.pad) D(b, f + 0.005, d, rect(R.at(i0), R.y, n * R.cell, R.h, role, 3.4), { sfx: null, kfade: o.kfade });
    if (o.label) T(b, f + 0.01, x + w / 2, R.y - 18, o.label, { c: o.labelRole || role, size: o.size || 34, a: 'middle', bold: true, kfade: o.kfade });
    if (o.val != null) at(b, f + 0.02, 0.3, mono(x + w / 2, R.mid + 12, '' + o.val, { c: 'ink', size: o.valSize || 34, a: 'middle', bold: true, halo: true }), { sfx: null, kfade: o.kfade });
    return { x: R.at(i0), right: R.at(i0) + n * R.cell, cx: R.at(i0) + n * R.cell / 2, y: R.y, bottom: R.bottom }; };
  // a labelled box (a variable drawn big): name above, value inside
  const BOX = (b, f, { x, y, w = 150, h = 100, role = 'beta', name, val, nameRole, valSize = 54, kfade, anim }) => {
    D(b, f, 0.4, hatch(x + 4, y + 4, w - 8, h - 8, role, 9, -41, 1.0), { sfx: null, kfade, anim });
    D(b, f, 0.45, rect(x, y, w, h, role, 3.2), { kfade, anim });
    if (name) T(b, f + 0.02, x + w / 2, y - 16, name, { c: nameRole || role, size: 40, a: 'middle', bold: true, kfade, anim });
    const v = val != null ? M(b, f + 0.04, x + w / 2, y + h / 2 + valSize * 0.36, '' + val, { size: valSize, a: 'middle', bold: true, kfade, anim, sfx: null }) : null;
    return { x, y, w, h, cx: x + w / 2, cy: y + h / 2, right: x + w, bottom: y + h }; };
  // change a value: cross the old, write the new above-right
  const CHANGE = (b, f, Bx, s, role = 'mark', size = 54) => { D(b, f, 0.3, cross(Bx.cx, Bx.cy, 1.3, 'error'), { sfx: 'sketch' }); return M(b, f + 0.03, Bx.right + 16, Bx.y + 40, s, { size, c: role, bold: true }); };
  // the viewer's sticky note (what Lalith predicted)
  const STICKY = (b, f, x, y, s, { w = 330, h = 130, rot = -4, size = 32 } = {}) => {
    D(b, f, 0.35, paper(x, y, w, h, 'quiet', 1.6, 'hlYellow'), { rot, rx: x + w / 2, ry: y + h / 2 });
    T(b, f + 0.02, x + 20, y + 42, 'you said:', { c: 'quiet', size: 26, rot, sfx: null });
    T(b, f + 0.03, x + w / 2, y + 96, s, { c: 'mark', size, a: 'middle', bold: true, rot, maxW: w - 30 });
    return { x, y, w, h, cx: x + w / 2, cy: y + h / 2 }; };
  // a name tag on a string, tied to a box
  const TAG = (b, f, x, y, s, toX, toY, role = 'mark') => { D(b, f, 0.3, paper(x - 6, y - 40, MW(s, 36) + 28, 54, role, 2), { sfx: 'sketch' });
    M(b, f + 0.01, x + 8, y, s, { size: 36, c: role, bold: true, sfx: null }); D(b, f + 0.02, 0.35, path(`M ${x + 10} ${y + 14} Q ${(x + toX) / 2} ${Math.max(y, toY) + 40} ${toX} ${toY}`, role, 2.2), { sfx: null }); };
  const BIGQ = (b, f, x, y, size = 160) => T(b, f, x, y, '?', { c: 'mark', size, a: 'middle', bold: true, font: 'title' });
  const hex = (base, i) => (base + i).toString(16);
  const board = (name, col, row, w = 1600, h = 900) => { const o = { x: col * 1800, y: row * 1050, w, h }; region(name, o); return { ...o, cx: o.x + w / 2, cy: o.y + h / 2, right: o.x + w, bottom: o.y + h }; };
  const shot = (beat, B, frac = 0, move = 1.3, z = 0.8) => camAt(beat, frac, B.cx, B.cy, z, move);

  // =====================================================================
  // INTRO
  // =====================================================================
  // B1 cold open: Python and C++ side by side, opposite answers
  { const B = board('cold', 0, 0); const b1 = 'i-cold-open-python', b2 = 'i-cold-open-cpp'; shot(b1, B, 0, 0);
    T(b1, 0.02, B.x + 60, B.y + 80, 'Python', { size: 52, font: 'title', c: 'key' });
    const py = CODE(b1, 0.06, 0.4, { x: B.x + 60, y: B.y + 110, w: 600, title: 'demo.py', lines: ['a = [1, 2]', 'b = a', 'b.append(3)', 'print(a)'], size: 34 });
    const pt = TERM(b1, W(b1, 'what', 0.4, 0.6), 0.1, { x: B.x + 60, y: py.bottom + 30, w: 600, lines: [['[1, 2, 3]', W(b1, 'three', 0.55, 0.7), 'termGood']] , size: 36 });
    HW(b1, W(b1, 'changed', 0.6, 0.85), B.x + 60, pt.bottom + 70, 'changing b changed a', { size: 36, c: 'mark' }, 'hlPink');
    T(b2, 0.02, B.x + 800, B.y + 80, 'C++', { size: 52, font: 'title', c: 'beta' });
    const cp = CODE(b2, 0.06, 0.45, { x: B.x + 800, y: B.y + 110, w: 740, title: 'demo.cpp', size: 30, lines: ['std::vector<int> a = {1, 2};', 'std::vector<int> b = a;', 'b.push_back(3);', '// print the sizes'] });
    TERM(b2, W(b2, 'still', 0.4, 0.6), 0.1, { x: B.x + 800, y: cp.bottom + 30, w: 740, size: 30, lines: [['a has 2 elements, b has 3', W(b2, 'two', 0.55, 0.7), 'termGood']] });
    HW(b2, W(b2, 'opposite', 0.6, 0.85), B.x + 1170, pt.bottom + 70, 'same look, opposite answer', { size: 36, c: 'mark', a: 'middle' }, 'hlYellow');
    BIGQ(b2, W(b2, 'answer', 0.7, 0.92), B.x + 730, B.y + 520, 150); }

  // B2 name it + promise: one long row of numbered bytes
  { const B = board('row', 1, 0); const b1 = 'i-name-it', b2 = 'i-promise'; shot(b1, B);
    T(b1, W(b1, 'where', 0, 0.45), B.cx, B.y + 200, 'Where do these bytes live?', { size: 84, font: 'title', a: 'middle', c: 'ink' });
    UNDER(b1, W(b1, 'whole', 0.5, 0.8), B.x + 330, B.x + 1270, B.y + 225, 'mark');
    const R = ROW(b2, W(b2, 'row', 0, 0.3), 0.3, { x: B.x + 80, y: B.y + 420, n: 20, cell: 72, addr: i => hex(0x340, i), vals: [12, 0, 255, 7, 64, 3, 200, 41, 9, 0, 88, 17, 1, 130, 5, 72, 0, 250, 33, 6] });
    T(b2, W(b2, 'numbered', 0, 0.45), B.x + 80, B.y + 320, 'one long row of numbered bytes', { size: 40, c: 'quiet' });
    const fb = W(b2, 'boxes', 0.6, 0.85);
    FILL(b2, fb, 0.3, R, 2, 1, 'key', { label: 'char' }); FILL(b2, fb + 0.03, 0.3, R, 4, 4, 'beta', { label: 'int' }); FILL(b2, fb + 0.06, 0.3, R, 10, 8, 'value', { label: 'double' });
    T(b2, fb + 0.08, B.cx, B.y + 700, 'every line of C++ = boxes on this row', { size: 44, a: 'middle', c: 'mark', bold: true }); }

  // B3 the map: four questions (returns for the recap, the payoff and the teaser)
  const MAP = board('map', 2, 0);
  const QS = ['WHERE?', 'HOW MANY?', 'HOW LONG?', 'WHO OWNS?'], QX = k => MAP.x + 70 + k * 375, QY = MAP.y + 300, QW = 340, QH = 260;
  { const b = 'i-map'; shot(b, MAP);
    T(b, 0.03, MAP.cx, MAP.y + 150, 'four questions about any bytes', { size: 56, font: 'title', a: 'middle' });
    const words = ['where', 'many', 'long', 'owns'];
    QS.forEach((q, k) => { const ff = W(b, words[k], 0.1, 0.25 + k * 0.12); const last = k === 3;
      D(b, ff - 0.02, 0.4, last ? drect(QX(k), QY, QW, QH, 'quiet', 2.4) : paper(QX(k), QY, QW, QH, 'ink', 2.4, ['hlYellow', 'hlMint', 'hlPink'][k]), { rot: [-2, 1.5, -1, 2][k], rx: QX(k) + QW / 2, ry: QY + QH / 2 });
      T(b, ff, QX(k) + QW / 2, QY + 110, q, { size: 46, font: 'title', a: 'middle', c: last ? 'quiet' : 'ink' });
      T(b, ff + 0.02, QX(k) + QW / 2, QY + 190, ['an address', 'sizeof', 'a lifetime', 'an owner'][k], { size: 32, a: 'middle', c: 'quiet', sfx: null }); });
    T(b, W(b, 'episode', 0.6, 0.8), QX(3) + QW / 2, QY + QH + 60, 'episode 1', { size: 36, a: 'middle', c: 'mark', bold: true });
    T(b, W(b, 'today', 0.4, 0.7), QX(1) + QW / 2 + 180, QY + QH + 60, 'today: the first three', { size: 36, a: 'middle', c: 'mark' }); }

  // =====================================================================
  // C1 BOXES ON THE ROW
  // =====================================================================
  // B4 the street: addresses, the tail, a variable is a box
  { const B = board('street', 0, 1); const b1 = 'c1-the-row', b2 = 'c1-reading-addresses', b3 = 'c1-variable-is-a-box'; shot(b1, B);
    const R = ROW(b1, 0.05, 0.4, { x: B.x + 160, y: B.y + 330, n: 16, cell: 80, addr: i => hex(0x350, i) });
    T(b1, W(b1, 'address', 0, 0.3), B.x + 160, B.y + 290, 'each byte has an address, like houses on a street', { size: 38, c: 'quiet' });
    const fz = W(b1, 'zero', 0.4, 0.6); [37, 0, 255, 9].forEach((v, k) => at(b1, fz + k * 0.03, 0.2, mono(R.cx(k + 3), R.mid + 10, '' + v, { size: 30, a: 'middle' }), { sfx: null }));
    T(b1, fz + 0.04, R.cx(5), R.bottom + 110, 'each holds 0..255', { size: 36, c: 'mark', a: 'middle', bold: true });
    HW(b1, W(b1, 'machine', 0.7, 0.92), B.x + 1300, B.y + 220, "that's the machine", { size: 44, a: 'middle', bold: true }, 'hlYellow');
    const fA = W(b2, 'zero', 0, 0.25); const ax = B.x + 280, ay = B.y + 640;
    M(b2, fA, ax, ay, '0x7ffd0307', { size: 60, c: 'quiet' }); const tl = M(b2, fA + 0.05, ax + MW('0x7ffd0307', 60), ay, '035b', { size: 60, c: 'quiet' });
    const fT = W(b2, 'last', 0.3, 0.6); M(b2, fT, tl.x + MW('0', 60), ay, '35b', { size: 60, c: 'mark', bold: true, sfx: null });
    CIRC(b2, fT + 0.02, tl.x + MW('0', 60) + MW('35b', 60) / 2, ay - 20, 190, 100);
    T(b2, fT + 0.06, tl.right + 140, ay - 10, "I'll only say the tail", { size: 36, c: 'mark' });
    const fb = W(b3, 'box', 0, 0.3); FILL(b3, fb, 0.4, R, 11, 1, 'key', { label: 'c', size: 48, val: 'A', valSize: 34 });
    POINT(b3, W(b3, 'address', fb, 0.6), R.cx(11) + 60, R.bottom + 160, R.cx(11) + 8, R.bottom + 40, -60);
    T(b3, W(b3, 'address', fb, 0.62) + 0.02, R.cx(11) + 70, R.bottom + 190, 'box + address + name', { size: 36, c: 'mark', bold: true }); }

  // B5 sizes: char, int, double, side by side
  { const B = board('sizes', 1, 1); const b1 = 'c1-sizeof-predict', b2 = 'c1-sizeof-show', b3 = 'c1-neighbours'; shot(b1, B);
    const c = CODE(b1, 0.05, 0.45, { x: B.x + 60, y: B.y + 50, w: 560, title: 'boxes.cpp', size: 32, lines: ["char   c = 'A';", 'int    i = 42;', 'double d = 3.5;'] });
    const fq = W(b1, 'many', 0.4, 0.7); ['?', '?', '?'].forEach((q, k) => T(b1, fq + k * 0.03, c.right + 40, c.ly[k], 'bytes?', { size: 34, c: 'mark', bold: true, sfx: k ? null : 'write' }));
    TERM(b2, 0.03, 0.5, { x: B.x + 820, y: B.y + 50, w: 730, size: 26, title: './boxes', lines: [['char   c: 1 byte  at ...35b', W(b2, 'one', 0, 0.2)], ['int    i: 4 bytes at ...35c', W(b2, 'four', 0.2, 0.45)], ['double d: 8 bytes at ...360', W(b2, 'eight', 0.4, 0.7)]] });
    const R = ROW(b3, 0.02, 0.25, { x: B.x + 80, y: B.y + 470, n: 16, cell: 90, addr: i => hex(0x35a, i) });
    FILL(b3, W(b3, 'char', 0, 0.3), 0.3, R, 1, 1, 'key', { label: 'c' }); FILL(b3, W(b3, 'int', 0, 0.4), 0.35, R, 2, 4, 'beta', { label: 'i (4)' });
    FILL(b3, W(b3, 'three', 0.4, 0.6), 0.45, R, 6, 8, 'value', { label: 'd (8)' });
    HW(b3, W(b3, 'touching', 0, 0.5), B.cx, R.bottom + 150, 'touching: side by side on the row', { size: 40, a: 'middle', bold: true }, 'hlYellow'); }

  // B6 copies: y = x makes a second box
  { const B = board('copy', 2, 1); const b1 = 'c1-copy-code', b2 = 'c1-copy-run'; shot(b1, B);
    const c = CODE(b1, 0.03, 0.4, { x: B.x + 60, y: B.y + 60, w: 520, title: 'copy.cpp', size: 36, lines: ['int x = 5;', 'int y = x;', 'y = 7;'] });
    const X = BOX(b1, W(b1, 'five', 0, 0.2), { x: B.x + 800, y: B.y + 200, role: 'beta', name: 'x', val: 5 });
    const fy = W(b1, 'second', 0.4, 0.7); const Y = BOX(b1, fy, { x: B.x + 1200, y: B.y + 200, role: 'beta', name: 'y', val: 5 });
    D(b1, fy + 0.02, 0.4, arrowHead(X.right + 10, X.cy, Y.x - 10, Y.cy, 'mark'), { sfx: 'sketch' }); T(b1, fy + 0.04, (X.right + Y.x) / 2, X.y - 10, 'copy', { size: 32, c: 'mark', a: 'middle' });
    CHANGE(b2, W(b2, 'seven', 0, 0.2), Y, '7');
    TERM(b2, W(b2, 'terminal', 0.2, 0.4), 0.1, { x: B.x + 60, y: c.bottom + 50, w: 620, title: './copy', size: 30, lines: [['copy:  x=5 y=7', W(b2, 'five', 0.3, 0.5), 'termGood']] });
    D(b2, W(b2, 'nothing', 0.5, 0.8), 0.3, tick(X.cx, X.bottom + 50, 1.4, 'value'));
    T(b2, W(b2, 'nothing', 0.5, 0.82), X.cx + 30, X.bottom + 60, 'untouched', { size: 34, c: 'value' });
    HW(b2, W(b2, 'two', 0.55, 0.7), B.x + 1000, B.y + 620, 'two boxes, two addresses', { size: 40, a: 'middle', bold: true }, 'hlMint'); }

  // B7 references: a second name for the same box
  { const B = board('ref', 0, 2); const b1 = 'c1-reference-predict', b2 = 'c1-reference-code', b3 = 'c1-reference-run', b4 = 'c1-reference-summary'; shot(b1, B);
    const c = CODE(b1, 0.05, 0.4, { x: B.x + 60, y: B.y + 60, w: 560, title: 'ref.cpp', size: 38, lines: ['int x = 5;', 'int& r = x;', 'r = 7;'] });
    const st = STICKY(b1, W(b1, 'said', 0.3, 0.6), B.x + 700, B.y + 80, "doesn't compile");
    const fa = W(b2, 'ampersand', 0, 0.25); CIRC(b2, fa, c.col(1, 3) + 11, c.ly[1] - 12, 44, 56);
    T(b2, fa + 0.02, c.x + 24, c.bottom + 50, '& in a declaration = reference', { size: 32, c: 'mark' });
    const X = BOX(b2, W(b2, 'another', 0.3, 0.5), { x: B.x + 1150, y: B.y + 380, role: 'beta', val: 5, w: 180, h: 120 });
    TAG(b2, W(b2, 'another', 0.3, 0.55) + 0.02, B.x + 1020, B.y + 330, 'x', X.x + 30, X.y);
    TAG(b2, W(b2, 'another', 0.6, 0.8), B.x + 1390, B.y + 330, 'r', X.right - 30, X.y);
    const fc = W(b3, 'compiles', 0, 0.12); D(b3, fc, 0.3, cross(st.cx, st.cy, 2.2, 'error'));
    T(b3, fc + 0.02, st.cx, st.y + st.h + 50, 'it compiles', { size: 40, c: 'value', a: 'middle', bold: true });
    CHANGE(b3, W(b3, 'seven', 0, 0.3), X, '7');
    TERM(b3, W(b3, 'print', 0.2, 0.4), 0.2, { x: B.x + 60, y: c.bottom + 150, w: 820, title: './ref', size: 28, lines: [['reference: x=7 r=7', W(b3, 'seven', 0.4, 0.65), 'termGood'], ['same address? yes', W(b3, 'yes', 0.6, 0.9), 'termGood']] });
    HW(b4, W(b4, 'two', 0, 0.3), B.x + 1240, B.y + 640, 'two names, one box', { size: 46, a: 'middle', bold: true }, 'hlYellow');
    T(b4, W(b4, 'either', 0.4, 0.7), B.x + 1240, B.y + 720, 'write through either, both see it', { size: 32, a: 'middle', c: 'quiet' }); }

  // B8 pointers: a box holding an address
  { const B = board('ptr', 1, 2); const b1 = 'c1-pointer-predict', b2 = 'c1-pointer-code', b3 = 'c1-pointer-run', b4 = 'c1-pointer-write'; shot(b1, B);
    const c = CODE(b1, 0.04, 0.35, { x: B.x + 60, y: B.y + 50, w: 560, title: 'ptr.cpp', size: 38, lines: ['int x = 5;', 'int* p = &x;', '*p = 9;'] });
    const R = ROW(b1, 0.3, 0.3, { x: B.x + 140, y: B.y + 560, n: 14, cell: 96, addr: i => hex(0x65a, i) });
    const Xf = FILL(b1, W(b1, 'address', 0.2, 0.45), 0.3, R, 2, 4, 'beta', { label: 'x', val: 5 });
    T(b1, W(b1, 'bytes', 0.5, 0.75), R.cx(10), R.y - 70, 'p: how many bytes?', { size: 36, c: 'mark', a: 'middle', bold: true });
    const fs = W(b2, 'star', 0, 0.2); CIRC(b2, fs, c.col(1, 3) + 11, c.ly[1] - 12, 44, 56);
    T(b2, fs + 0.02, c.right + 30, c.ly[1] - 30, '*  in the type: pointer to int', { size: 32, c: 'gate' });
    const fm = W(b2, 'ampersand', 0.4, 0.6); CIRC(b2, fm, c.col(1, 9) + 11, c.ly[1] - 12, 44, 56, 'key');
    T(b2, fm + 0.02, c.right + 30, c.ly[1] + 20, '&x  here: the address of x', { size: 32, c: 'key' });
    TERM(b3, 0.02, 0.6, { x: B.x + 720, y: B.y + 280, w: 820, title: './ptr', size: 27, lines: [['x lives at   ...65c', W(b3, 'lives', 0, 0.15)], ['p holds      ...65c', W(b3, 'holds', 0.15, 0.35)], ['p itself is  8 bytes, at ...660', W(b3, 'itself', 0.4, 0.6)]] });
    const fp = W(b3, 'eight', 0.5, 0.75); const Pf = FILL(b3, fp, 0.4, R, 6, 8, 'gate', { label: 'p (8 bytes)' });
    at(b3, fp + 0.04, 0.3, mono(Pf.cx, R.mid + 12, '...65c', { size: 34, c: 'ink', a: 'middle', bold: true, halo: true }), { sfx: null });
    POINT(b4, W(b4, 'address', 0, 0.3), Pf.cx, R.bottom + 30, Xf.cx, R.bottom + 30, -110, 'gate');
    const fw = W(b4, 'nine', 0.5, 0.8); CIRC(b4, fw - 0.04, c.col(2, 0) + 30, c.ly[2] - 12, 70, 56);
    D(b4, fw, 0.3, cross(Xf.cx, R.mid, 1.1, 'error')); M(b4, fw + 0.02, Xf.cx, R.y - 80, '9', { size: 60, c: 'mark', bold: true, a: 'middle' });
    T(b4, fw + 0.05, B.x + 1100, B.y + 120, 'go to that address, write an int', { size: 34, c: 'mark', a: 'middle' }); }

  // B9 one more: r = r + 1
  { const B = board('onemore', 2, 2); const b = 'c1-one-more-predict'; shot(b, B);
    const c = CODE(b, 0.03, 0.35, { x: B.x + 100, y: B.y + 120, w: 600, title: 'quick.cpp', size: 40, lines: ['int x = 5;', 'int& r = x;', 'r = r + 1;'] });
    BIGQ(b, W(b, 'what', 0.4, 0.6), B.x + 1000, B.y + 330, 140);
    const X = BOX(b, W(b, 'six', 0.6, 0.75) - 0.02, { x: B.x + 1000, y: B.y + 520, role: 'beta', name: 'x  (also r)', val: 5, w: 200, h: 120 });
    CHANGE(b, W(b, 'six', 0.6, 0.78), X, '6');
    TERM(b, W(b, 'six', 0.6, 0.78) + 0.02, 0.05, { x: B.x + 100, y: c.bottom + 60, w: 600, title: './quick', size: 32, lines: ['x = 6'] }); }

  // recap: back to the map, two questions answered
  { const b = 'c1-recap-questions'; shot(b, MAP, 0);
    const fr = W(b, 'where', 0.3, 0.6); [0, 1].forEach(k => D(b, fr + k * 0.08, 0.3, tick(QX(k) + QW - 40, QY + 40, 2, 'value')));
    T(b, W(b, 'values', 0, 0.3), MAP.cx, MAP.y + 760, 'value boxes, reference names, pointer numbers', { size: 40, a: 'middle', c: 'mark', kfade: [['p-four-questions', 0, 0, 0.4]] }); }

  // =====================================================================
  // C2 LAYOUT
  // =====================================================================
  // B10 struct S: 8, not 5
  { const B = board('structS', 0, 3); const b1 = 'c2-struct-predict', b2 = 'c2-padding-draw', b3 = 'c2-struct-code', b4 = 'c2-struct-run'; shot(b1, B);
    const c = CODE(b1, 0.03, 0.3, { x: B.x + 60, y: B.y + 50, w: 600, title: 'layout.cpp', size: 36, lines: ['struct S {', '  char c;  // 1', '  int  i;  // 4', '};'] });
    const st = STICKY(b1, W(b1, 'five', 0.2, 0.4), B.x + 760, B.y + 60, '5 bytes');
    const f8 = W(b1, 'eight', 0.5, 0.7); D(b1, f8, 0.3, cross(st.cx, st.cy, 2.2, 'error'));
    T(b1, f8 + 0.02, st.x + st.w + 120, st.cy + 20, '8 !', { size: 90, c: 'mark', font: 'title', a: 'middle' });
    const R = ROW(b2, 0.02, 0.2, { x: B.x + 200, y: B.y + 480, n: 8, cell: 150, h: 110, addr: i => 'offset ' + i, addrSize: 26 });
    FILL(b2, W(b2, 'char', 0, 0.3), 0.3, R, 0, 1, 'key', { label: 'c', size: 44 });
    const fi = W(b2, 'four', 0.4, 0.6); FILL(b2, fi, 0.4, R, 4, 4, 'beta', { label: 'i', size: 44 });
    const fp = W(b2, 'padding', 0.6, 0.85); FILL(b2, fp - 0.05, 0.5, R, 1, 3, 'quiet', { pad: true });
    T(b2, fp, R.cx(2), R.y - 18, 'padding', { size: 40, c: 'quiet', a: 'middle', bold: true });
    POINT(b2, W(b2, 'one', 0.2, 0.45), R.cx(1), R.y - 120, R.cx(1), R.y - 10, 40, 'error');
    T(b2, W(b2, 'one', 0.2, 0.47), R.cx(1) + 20, R.y - 130, "an int can't start at 1", { size: 32, c: 'error' });
    const fo = W(b3, 'offset', 0.3, 0.6); M(b3, fo - 0.05, c.x + 24, c.bottom + 60, 'sizeof(S), offsetof(S, i)', { size: 34 });
    UNDER(b3, fo, c.x + 24 + MW('sizeof(S), ', 34), c.x + 24 + MW('sizeof(S), offsetof(S, i)', 34), c.bottom + 75);
    T(b3, fo + 0.02, c.right + 60, c.bottom + 60, 'which byte does i start at?', { size: 32, c: 'mark' });
    TERM(b4, 0.03, 0.2, { x: B.x + 760, y: B.y + 230, w: 780, title: './layout', size: 30, lines: [['S : 8 bytes, i at offset 4', W(b4, 'eight', 0, 0.2), 'termGood']] });
    HW(b4, W(b4, 'information', 0.5, 0.75), B.cx, R.bottom + 150, '1 + 3 padding + 4 = 8: padding keeps the int legal', { size: 38, a: 'middle', bold: true }, 'hlYellow'); }

  // B11 struct T vs T2: reorder, a third smaller
  { const B = board('structT', 1, 3); const b1 = 'c2-T-predict', b2 = 'c2-T-run', b3 = 'c2-reorder-setup', b4 = 'c2-reorder-run', b5 = 'c2-reorder-code'; shot(b1, B);
    const c1 = CODE(b1, 0.03, 0.3, { x: B.x + 60, y: B.y + 40, w: 480, title: 'T', size: 30, lines: ['struct T {', '  char   a;', '  double d;', '  char   b;', '};'] });
    T(b1, W(b1, 'ten', 0.4, 0.6), c1.right + 40, c1.y + 70, '10 bytes of data...', { size: 36, c: 'quiet' });
    BIGQ(b1, W(b1, 'think', 0.6, 0.85), c1.right + 230, c1.y + 140, 90);
    const R1 = ROW(b2, 0.02, 0.15, { x: B.x + 60, y: B.y + 470, n: 24, cell: 61, h: 80 });
    const f24 = W(b2, 'twenty', 0, 0.1); T(b2, f24, R1.x, R1.y - 60, '24 bytes', { size: 46, c: 'mark', bold: true, font: 'title' });
    FILL(b2, W(b2, 'one', 0.05, 0.2), 0.2, R1, 0, 1, 'key', { label: 'a', size: 30 }); FILL(b2, W(b2, 'seven', 0.1, 0.3), 0.35, R1, 1, 7, 'quiet', { pad: true });
    FILL(b2, W(b2, 'double', 0.3, 0.5), 0.35, R1, 8, 8, 'value', { label: 'd', size: 30 }); FILL(b2, W(b2, 'one', 0.5, 0.6), 0.2, R1, 16, 1, 'key', { label: 'b', size: 30 });
    FILL(b2, W(b2, 'seven', 0.55, 0.7), 0.35, R1, 17, 7, 'quiet', { pad: true });
    T(b2, W(b2, 'array', 0.6, 0.85), R1.cx(20), R1.bottom + 46, 'so an array of T stays aligned', { size: 28, c: 'quiet', a: 'middle' });
    const c2 = CODE(b3, W(b3, 'double', 0, 0.3), 0.3, { x: B.x + 1000, y: B.y + 40, w: 480, title: 'T2', size: 30, lines: ['struct T2 {', '  double d;', '  char   a;', '  char   b;', '};'] });
    T(b3, W(b3, 'promise', 0.5, 0.8), c2.x, c2.bottom + 40, 'same fields, new order', { size: 30, c: 'mark' });
    const R2 = ROW(b4, 0.02, 0.12, { x: B.x + 60, y: B.y + 690, n: 16, cell: 61, h: 80 });
    FILL(b4, 0.08, 0.3, R2, 0, 8, 'value', { label: 'd', size: 30 }); FILL(b4, 0.18, 0.2, R2, 8, 1, 'key', { label: 'a', size: 30 }); FILL(b4, 0.22, 0.2, R2, 9, 1, 'key', { label: 'b', size: 30 });
    FILL(b4, 0.28, 0.3, R2, 10, 6, 'quiet', { pad: true });
    const f16 = W(b4, 'sixteen', 0, 0.05); T(b4, f16 + 0.02, R2.right + 20, R2.y + 60, '16 bytes', { size: 46, c: 'mark', bold: true, font: 'title' });
    const fs = W(b4, 'third', 0, 0.2); T(b4, fs, R2.right + 20, R2.y + 115, 'a third smaller', { size: 34, c: 'error', bold: true });
    HW(b4, W(b4, 'big', 0.6, 0.85), B.cx, B.y + 865, 'order fields big to small', { size: 38, a: 'middle', bold: true }, 'hlMint');
    TERM(b5, W(b5, 'terminal', 0.4, 0.5), 0.25, { x: B.x + 560, y: B.y + 200, w: 400, title: './layout', size: 24, lines: [['T : 24 bytes'], ['T2: 16 bytes', W(b5, 'sixteen', 0.5, 0.75), 'termGood']] }); }

  // B12 the alignment rule: a ruler with legal ticks
  { const B = board('align', 2, 3); const b = 'c2-alignment-rule'; shot(b, B);
    T(b, 0.03, B.cx, B.y + 120, 'every field starts at a multiple of its alignment', { size: 48, font: 'title', a: 'middle' });
    const R = ROW(b, 0.08, 0.15, { x: B.x + 100, y: B.y + 380, n: 24, cell: 58, h: 70, addr: i => (i % 4 === 0 ? '' + i : null) });
    for (let k = 0; k <= 24; k += 4) D(b, 0.12, 0.2, line(R.at(k), R.y - 20, R.at(k), R.bottom + 4, k % 8 ? 'beta' : 'value', k % 8 ? 2.4 : 3.4), { sfx: null });
    const fc = W(b, 'char', 0.2, 0.35); FILL(b, fc, 0.2, R, 3, 1, 'key', { label: 'char', size: 28 }); FILL(b, fc + 0.02, 0.2, R, 13, 1, 'key', { label: 'char', size: 28 });
    T(b, fc + 0.03, B.x + 100, R.bottom + 130, 'char: anywhere', { size: 36, c: 'key', bold: true });
    const fi = W(b, 'int', fc, 0.45); FILL(b, fi, 0.25, R, 4, 4, 'beta', { label: 'int', size: 28 }); FILL(b, fi + 0.03, 0.25, R, 20, 4, 'beta', { label: 'int', size: 28 });
    T(b, fi + 0.03, B.x + 560, R.bottom + 130, 'int: 0, 4, 8, 12 ...', { size: 36, c: 'beta', bold: true });
    const fd = W(b, 'double', fi, 0.6); FILL(b, fd, 0.3, R, 8, 8, 'value', { label: 'double', size: 28 });
    T(b, fd + 0.03, B.x + 1060, R.bottom + 130, 'double: 0, 8, 16 ...', { size: 36, c: 'value', bold: true });
    HW(b, W(b, 'paying', 0.7, 0.85), B.cx, B.y + 760, 'padding = the compiler keeping that promise', { size: 40, a: 'middle', bold: true }, 'hlYellow'); }

  // B13 arrays and pointer arithmetic
  { const B = board('array', 0, 4); const b1 = 'c2-array', b2 = 'c2-array-code', b3 = 'c2-array-run', b4 = 'c2-pointer-arith', b5 = 'c2-sizeof-array'; shot(b1, B);
    const R = ROW(b1, 0.1, 0.4, { x: B.x + 120, y: B.y + 520, n: 16, cell: 84, h: 90, addr: i => (i % 4 === 0 ? '...' + hex(0xf40, i) : null) });
    [10, 20, 30, 40].forEach((v, k) => FILL(b1, W(b1, ['ten', 'twenty', 'thirty', 'forty'][k], 0.2, 0.4 + k * 0.08), 0.3, R, 4 * k, 4, 'beta', { label: `a[${k}]`, val: v, size: 34 }));
    T(b1, W(b1, 'contiguous', 0.6, 0.85), R.cx(8), R.bottom + 110, '16 bytes, contiguous', { size: 38, c: 'mark', a: 'middle', bold: true });
    const c = CODE(b2, 0.03, 0.5, { x: B.x + 60, y: B.y + 30, w: 760, title: 'array.cpp', size: 30, lines: ['int a[4] = {10, 20, 30, 40};', 'int* p = a;   // a\'s address', 'for (int k = 0; k < 4; ++k)', '  print(*(p + k), p + k);'] });
    UNDER(b2, W(b2, 'plus', 0.5, 0.8), c.col(3, 8), c.col(3, 15), c.ly[3] + 10);
    TERM(b3, 0.02, 0.6, { x: B.x + 900, y: B.y + 30, w: 640, title: './array', size: 27, lines: [['a[0] = 10 at ...f40', W(b3, 'zero', 0, 0.15)], ['a[1] = 20 at ...f44', W(b3, 'four', 0.15, 0.3)], ['a[2] = 30 at ...f48', W(b3, 'eight', 0.3, 0.45)], ['a[3] = 40 at ...f4c', W(b3, 'c', 0.4, 0.6)]] });
    const fg = W(b3, 'gaps', 0.5, 0.75); [0, 1, 2].forEach(k => T(b3, fg + k * 0.03, R.at(4 * k + 4), R.y - 60, '+4', { size: 34, c: 'mark', a: 'middle', bold: true, sfx: k ? null : 'write' }));
    const fp = W(b4, 'zero', 0, 0.2); POINT(b4, fp, R.cx(1) - 40, R.bottom + 200, R.cx(1) - 30, R.bottom + 60, 30, 'gate'); T(b4, fp + 0.02, R.cx(1) - 60, R.bottom + 235, 'p', { size: 40, c: 'gate', bold: true });
    const f1 = W(b4, 'next', 0.2, 0.4); POINT(b4, f1, R.cx(5) - 40, R.bottom + 200, R.cx(5) - 30, R.bottom + 60, 30, 'gate'); T(b4, f1 + 0.02, R.cx(5) - 80, R.bottom + 235, 'p + 1', { size: 40, c: 'gate', bold: true });
    const fb = W(b4, 'byte', 0.4, 0.6); D(b4, fb, 0.3, arrowHead(R.cx(1) + 60, R.bottom + 150, R.cx(1) + 30, R.bottom + 70, 'quiet')); D(b4, fb + 0.02, 0.3, cross(R.cx(1) + 50, R.bottom + 115, 1, 'error'));
    HW(b4, W(b4, 'elements', 0.6, 0.85), B.x + 1150, R.bottom + 220, 'moves in elements, not bytes', { size: 38, a: 'middle', bold: true }, 'hlMint');
    const fs = W(b5, 'sixteen', 0, 0.35); D(b5, fs, 0.5, path(`M ${R.x} ${R.y - 110} Q ${R.x} ${R.y - 140} ${R.x + 30} ${R.y - 140} L ${R.right - 30} ${R.y - 140} Q ${R.right} ${R.y - 140} ${R.right} ${R.y - 110}`, 'mark', 3));
    M(b5, fs + 0.02, R.cx(8), R.y - 155, 'sizeof a = 16', { size: 36, c: 'mark', bold: true, a: 'middle' }); }

  // B14 char, char, int
  { const B = board('structU', 1, 4); const b = 'c2-two-chars'; shot(b, B);
    const c = CODE(b, 0.03, 0.15, { x: B.x + 60, y: B.y + 60, w: 520, title: 'U', size: 34, lines: ['struct U {', '  char a;', '  char b;', '  int  i;', '};'] });
    BIGQ(b, W(b, 'guess', 0.15, 0.3), B.x + 800, B.y + 250, 110);
    const R = ROW(b, W(b, 'one', 0.25, 0.4) - 0.03, 0.1, { x: B.x + 200, y: B.y + 560, n: 8, cell: 150, h: 100, addr: i => '' + i });
    FILL(b, W(b, 'one', 0.25, 0.4), 0.2, R, 0, 1, 'key', { label: 'a', size: 40 }); FILL(b, W(b, 'one', 0.3, 0.45), 0.2, R, 1, 1, 'key', { label: 'b', size: 40 });
    FILL(b, W(b, 'two', 0.35, 0.5), 0.3, R, 2, 2, 'quiet', { pad: true }); FILL(b, W(b, 'four', 0.45, 0.6), 0.3, R, 4, 4, 'beta', { label: 'i', size: 40 });
    TERM(b, W(b, 'eight', 0.5, 0.7), 0.05, { x: B.x + 960, y: B.y + 120, w: 500, title: './layout', size: 30, lines: [['U: 8 bytes', null, 'termGood']] });
    HW(b, W(b, 'share', 0.7, 0.85), B.cx, R.bottom + 150, 'the two chars share the first 4-byte slot', { size: 38, a: 'middle', bold: true }, 'hlYellow'); }

  // =====================================================================
  // C3 HOW LONG
  // =====================================================================
  // B15 two neighbourhoods, a frame appears and vanishes
  { const B = board('regions', 2, 4); const b1 = 'c3-two-regions', b2 = 'c3-frame', b3 = 'c3-frame-vanish'; shot(b1, B);
    const f0 = W(b1, 'neighbourhoods|neighborhoods', 0, 0.4);
    D(b1, f0, 0.5, hatch(B.x + 60, B.y + 60, 700, 160, 'hlMint', 10, -41, 3)); D(b1, f0 + 0.03, 0.5, hatch(B.x + 840, B.y + 60, 700, 160, 'hlPink', 10, -41, 3));
    D(b1, f0, 0.5, rect(B.x + 60, B.y + 60, 1480, 160, 'ink', 2.4)); D(b1, f0 + 0.02, 0.3, line(B.x + 800, B.y + 50, B.x + 800, B.y + 230, 'ink', 3));
    T(b1, f0 + 0.04, B.x + 410, B.y + 160, 'STACK', { size: 64, font: 'title', a: 'middle', c: 'value' }); T(b1, f0 + 0.07, B.x + 1190, B.y + 160, 'HEAP', { size: 64, font: 'title', a: 'middle', c: 'error' });
    const fm = W(b2, 'main', 0, 0.4), ff = W(b2, 'f', fm, 0.65);
    D(b2, fm, 0.4, paper(B.x + 200, B.y + 640, 560, 170, 'ink', 2.4)); T(b2, fm + 0.02, B.x + 220, B.y + 690, "main's frame", { size: 36, c: 'quiet' });
    const kf = [[b3, W(b3, 'gone', 0, 0.2), 0.12, 0.6]];
    D(b2, ff, 0.4, paper(B.x + 200, B.y + 440, 560, 180, 'value', 3), { kfade: kf }); T(b2, ff + 0.02, B.x + 220, B.y + 490, "f's frame", { size: 36, c: 'value', kfade: kf });
    BOX(b2, ff + 0.05, { x: B.x + 520, y: B.y + 470, w: 140, h: 110, role: 'beta', name: null, val: 1, kfade: kf }); T(b2, ff + 0.06, B.x + 500, B.y + 540, 'a', { size: 40, c: 'beta', a: 'end', bold: true, kfade: kf });
    D(b2, ff + 0.02, 0.4, arrowHead(B.x + 900, B.y + 720, B.x + 900, B.y + 470, 'quiet'), { kfade: kf }); T(b2, ff + 0.03, B.x + 930, B.y + 600, 'call: a frame lands on top', { size: 32, c: 'quiet', kfade: kf });
    const fv = W(b3, 'gone', 0, 0.2); D(b3, fv + 0.03, 0.4, drect(B.x + 200, B.y + 440, 560, 180, 'error', 2.6));
    T(b3, W(b3, 'zeroed', fv, 0.45), B.x + 900, B.y + 500, 'not zeroed, not wiped', { size: 38, c: 'error', bold: true });
    HW(b3, W(b3, 'reuse', 0.5, 0.75), B.x + 900, B.y + 570, 'just reusable', { size: 40, bold: true }, 'hlPink'); }

  // B16 the dangling reference: g++ crashes, clang "works"
  { const B = board('bad', 0, 5); const b1 = 'c3-bad-predict', b2 = 'c3-bad-code', b3 = 'c3-gcc', b4 = 'c3-clang', b5 = 'c3-scariest', b6 = 'c3-read-warning'; shot(b1, B);
    const c = CODE(b1, 0.03, 0.35, { x: B.x + 60, y: B.y + 30, w: 560, title: 'bad.cpp', size: 32, lines: ['int& bad() {', '  int a = 1;', '  return a;', '}', 'int& r = bad();'] });
    const st = STICKY(b1, W(b1, 'copy', 0.3, 0.6), B.x + 670, B.y + 50, 'gives a copy');
    const fn = W(b1, 'no', 0.6, 0.75); D(b1, fn, 0.3, cross(st.cx, st.cy, 2.2, 'error'));
    const fx = B.x + 1080, kf = [[b1, W(b1, 'reused', fn, 0.85), 0.35, 0.5]];
    D(b1, 0.4, 0.4, paper(fx, B.y + 40, 460, 150, 'value', 3), { kfade: kf }); T(b1, 0.41, fx + 20, B.y + 85, "bad()'s frame", { size: 30, c: 'value', kfade: kf });
    const A = BOX(b1, 0.43, { x: fx + 280, y: B.y + 65, w: 120, h: 100, role: 'beta', val: 1, valSize: 46 }); T(b1, 0.44, fx + 265, B.y + 130, 'a', { size: 36, c: 'beta', a: 'end', bold: true });
    D(b1, 0.45, 0.4, paper(fx, B.y + 210, 460, 150, 'ink', 2.4)); T(b1, 0.46, fx + 20, B.y + 255, "main's frame", { size: 30, c: 'quiet' });
    D(b1, W(b1, 'reused', fn, 0.85), 0.4, drect(fx, B.y + 40, 460, 150, 'error', 2.6));
    const fr = W(b2, 'handing', 0.4, 0.7); TAG(b2, fr, fx + 40, B.y + 330, 'r', A.cx, A.bottom + 4, 'mark');
    UNDER(b2, W(b2, 'reference', 0, 0.2), c.col(0, 0), c.col(0, 4), c.ly[0] + 10); T(b2, W(b2, 'dead', 0.6, 0.85), fx + 230, B.y + 400, 'a name for a dead box', { size: 32, c: 'error', a: 'middle', bold: true });
    const fg = W(b3, 'warning', 0, 0.35);
    const g = TERM(b3, 0.03, 0.2, { x: B.x + 60, y: B.y + 420, w: 720, title: 'g++', size: 25, lines: [['$ g++ bad.cpp'], ["warning: reference to local", fg, 'termWarn'], ["  variable 'a' returned", fg + 0.03, 'termWarn'], ['$ ./a.out', W(b3, 'run', fg, 0.7)], ['Segmentation fault', W(b3, 'segmentation', fg, 0.85), 'termErr']] });
    const fw = W(b4, 'warning', 0, 0.3);
    const k = TERM(b4, 0.02, 0.2, { x: B.x + 820, y: B.y + 420, w: 720, title: 'clang++', size: 25, lines: [['$ clang++ bad.cpp'], ['warning: reference to stack memory', fw, 'termWarn'], ["  associated with local variable 'a'", fw + 0.03, 'termWarn'], ['$ ./a.out', W(b4, 'runs', fw, 0.7)], ['r = 1', W(b4, 'one', 0.75, 0.9), 'termGood']] });
    const fs = W(b5, 'works', 0, 0.1); CIRC(b5, fs, k.x + 80, k.ly[4] - 9, 140, 54, 'value');
    T(b5, W(b5, 'scariest', 0.2, 0.4), B.cx, B.y + 830, 'the scariest bug prints the right answer', { size: 52, font: 'title', a: 'middle', c: 'mark' });
    const fh = W(b6, 'warning', 0, 0.3); HL(b6, fh, g.x + 14, g.ly[1] - 24, 690, 66, 'hlYellow', 0.5); HL(b6, fh + 0.05, k.x + 14, k.ly[1] - 24, 690, 66, 'hlYellow', 0.5);
    M(b6, fh + 0.01, g.x + 22, g.ly[1], 'warning: reference to local', { size: 25, c: 'ink', bold: true, sfx: null }); M(b6, fh + 0.06, k.x + 22, k.ly[1], 'warning: reference to stack memory', { size: 25, c: 'ink', bold: true, sfx: null });
    HW(b6, W(b6, 'read', 0.3, 0.6), B.cx, B.y + 760, 'read the warning', { size: 42, a: 'middle', bold: true }, 'hlMint'); }

  // B17 heap, the vector handle, and where the 1000 ints are
  { const B = board('vector', 1, 5); const b1 = 'c3-heap', b2 = 'c3-vector-predict', b3 = 'c3-vector-code', b4 = 'c3-vector-run', b5 = 'c3-vector-handle'; shot(b1, B);
    const SZ = { x: B.x + 60, y: B.y + 330, w: 640, h: 520 }, HZ = { x: B.x + 940, y: B.y + 330, w: 600, h: 520 };
    D(b1, 0.03, 0.4, hatch(SZ.x, SZ.y, SZ.w, SZ.h, 'hlMint', 12, -41, 3)); D(b1, 0.03, 0.4, rect(SZ.x, SZ.y, SZ.w, SZ.h, 'value', 2)); T(b1, 0.04, SZ.x + 20, SZ.y + 50, 'STACK', { size: 44, font: 'title', c: 'value' });
    const fh = W(b1, 'heap', 0, 0.12); D(b1, fh, 0.5, hatch(HZ.x, HZ.y, HZ.w, HZ.h, 'hlPink', 12, -41, 3)); D(b1, fh, 0.5, rect(HZ.x, HZ.y, HZ.w, HZ.h, 'error', 2)); T(b1, fh + 0.02, HZ.x + 20, HZ.y + 50, 'HEAP', { size: 44, font: 'title', c: 'error' });
    T(b1, W(b1, 'far', 0.2, 0.4), B.x + 820, B.y + 590, '...far...', { size: 32, c: 'quiet', a: 'middle' });
    T(b1, W(b1, 'stay', 0.4, 0.7), HZ.x + HZ.w / 2, HZ.y + HZ.h + 40, 'stays until handed back', { size: 30, c: 'error', a: 'middle' });
    const c = CODE(b2, 0.03, 0.3, { x: B.x + 60, y: B.y + 30, w: 760, title: 'vec.cpp', size: 30, lines: ['int local = 0;', 'std::vector<int> v(1000);', ['// print sizeof v, &v, &local, v.data()', null, b3]] });
    const V = { x: SZ.x + 60, y: SZ.y + 120, w: 3 * 150, h: 100 };
    D(b2, W(b2, 'itself', 0.3, 0.6), 0.4, rect(V.x, V.y, V.w, V.h, 'gate', 3.2)); T(b2, W(b2, 'itself', 0.3, 0.62), V.x, V.y - 16, 'v', { size: 40, c: 'gate', bold: true });
    T(b2, W(b2, 'guess', 0.6, 0.85), V.x + V.w / 2, V.y + 80, '?', { c: 'mark', size: 80, a: 'middle', bold: true, font: 'title', kfade: [['c3-vector-run', 0, 0, 0.3]] });
    TERM(b4, 0.02, 0.6, { x: B.x + 850, y: B.y + 30, w: 690, title: './vec', size: 26, lines: [['sizeof(v)  = 24 bytes', W(b4, 'twenty', 0, 0.12)], ['v (handle) at ...ec0', W(b4, 'v', 0.25, 0.35)], ['local      at ...eb4', W(b4, 'local', 0.4, 0.55)], ['v.data()   at ...2b0', null, 'termGood', b5]] });
    const f24 = W(b4, 'twenty', 0, 0.12); T(b4, f24 + 0.03, V.x + V.w + 16, V.y + 66, '24 B', { size: 34, c: 'gate', bold: true });
    const fl = W(b4, 'local', 0.4, 0.55); BOX(b4, fl, { x: V.x, y: V.y + 230, w: 150, h: 90, role: 'beta', name: 'local', val: 0, valSize: 40 });
    M(b4, fl + 0.02, V.x + 170, V.y + 290, '...eb4', { size: 28, c: 'quiet' }); M(b4, fl + 0.03, V.x + V.w - 100, V.y - 18, '...ec0', { size: 28, c: 'quiet' });
    HW(b4, W(b4, 'neighbours|neighbors', 0.6, 0.85), SZ.x + SZ.w / 2, SZ.y + SZ.h - 40, '12 bytes apart: neighbours', { size: 32, a: 'middle', bold: true }, 'hlYellow');
    const fs = W(b5, 'three', 0, 0.12); ['begin', 'end', 'room ends'].forEach((s, i) => { if (i) D(b5, fs + i * 0.03, 0.2, line(V.x + i * 150, V.y, V.x + i * 150, V.y + V.h, 'gate', 2), { sfx: null }); T(b5, fs + i * 0.03 + 0.02, V.x + i * 150 + 75, V.y + 62, s, { size: 28, c: 'gate', a: 'middle', sfx: null }); });
    const fd = W(b5, 'data', 0.3, 0.55), gx = HZ.x + 40, gy = HZ.y + 110;
    for (let r = 0; r < 6; r++) D(b5, fd + r * 0.02, 0.25, rect(gx, gy + r * 44, 520, 36, 'beta', 1.8), { sfx: r ? null : 'sketch' });
    for (let r = 0; r < 6; r++) for (let q = 1; q < 13; q++) D(b5, fd + 0.02 + r * 0.02, 0.1, line(gx + q * 40, gy + r * 44, gx + q * 40, gy + r * 44 + 36, 'quiet', 1), { sfx: null });
    T(b5, fd + 0.08, gx, gy + 6 * 44 + 40, '1000 ints = 4000 bytes  ...2b0', { size: 30, c: 'ink', bold: true });
    POINT(b5, fd + 0.03, V.x + 75, V.y + V.h + 10, gx, gy + 18, -140, 'gate');
    HW(b5, W(b5, 'neighbourhood|neighborhood', 0.7, 0.85), HZ.x + HZ.w / 2, HZ.y - 30, 'the ints live here', { size: 34, a: 'middle', bold: true }, 'hlPink'); }

  // B18 push_back: the buffer doubles and moves, the handle stays 24 bytes
  { const B = board('grow', 2, 5); const b1 = 'c3-pushback', b2 = 'c3-capacity-run', b3 = 'c3-capacity-why'; shot(b1, B);
    const V = { x: B.x + 60, y: B.y + 120, w: 450, h: 100 };
    D(b1, 0.03, 0.4, rect(V.x, V.y, V.w, V.h, 'gate', 3.2)); [1, 2].forEach(i => D(b1, 0.05, 0.2, line(V.x + i * 150, V.y, V.x + i * 150, V.y + V.h, 'gate', 2), { sfx: null }));
    T(b1, 0.04, V.x, V.y - 16, 'v: the handle', { size: 36, c: 'gate', bold: true });
    const fn = W(b1, 'no', 0.2, 0.4); T(b1, fn, V.x, V.y + V.h + 60, 'sizeof(v) = 24, always', { size: 34, c: 'gate', bold: true });
    T(b1, W(b1, 'buffer', 0.5, 0.7), V.x, V.y + V.h + 120, 'the buffer grows...', { size: 32, c: 'quiet' });
    T(b1, W(b1, 'moves', 0.7, 0.9), V.x, V.y + V.h + 170, '...and moves', { size: 32, c: 'error', bold: true });
    const caps = [1, 2, 4, 8, 16, 32], addrs = ['2b0', '2e0', '2b0', '300', '330', '380'], words = ['one', 'two', 'four', 'eight', 'sixteen', 'thirty'];
    const lineF = []; let from = 0.15; words.forEach(w => { const f = W(b2, w, from, from + 0.08); lineF.push(f); from = f + 0.01; });
    TERM(b2, 0.02, 0.1, { x: B.x + 560, y: B.y + 20, w: 990, title: './grow', size: 24, lines: caps.map((cp, i) => [`size ${String([1, 2, 3, 5, 9, 17][i]).padStart(2)}  capacity ${String(cp).padStart(2)}  buffer at ...${addrs[i]}  sizeof(v) 24`, lineF[i]]) });
    const gx = B.x + 600, gy = B.y + 340, cw = 28, rh = 74;
    caps.forEach((cp, i) => { const y = gy + i * rh, f = lineF[i];
      D(b2, f, 0.35, rect(gx, y, cp * cw, 44, 'beta', 2.2)); for (let q = 1; q < cp; q++) D(b2, f + 0.005, 0.1, line(gx + q * cw, y, gx + q * cw, y + 44, 'quiet', 1), { sfx: null });
      M(b2, f + 0.01, gx - 16, y + 32, '' + cp, { size: 28, c: 'beta', a: 'end', bold: true, sfx: null });
      if (i > 0) D(b2, f + 0.01, 0.3, line(gx - 6, gy + (i - 1) * rh + 22, gx + caps[i - 1] * cw + 6, gy + (i - 1) * rh + 22, 'error', 2.6), { sfx: null }); });
    HW(b2, W(b2, 'doubles', 0.3, 0.6), B.x + 280, B.y + 560, 'it doubles', { size: 46, a: 'middle', bold: true }, 'hlYellow');
    T(b2, W(b2, 'six', 0.6, 0.8), B.x + 280, B.y + 630, '20 pushes, 6 moves', { size: 36, c: 'mark', a: 'middle', bold: true });
    POINT(b2, lineF[5] + 0.02, V.x + V.w - 40, V.y + V.h + 4, gx - 30, gy + 5 * rh + 22, -60, 'gate');
    const fp = W(b3, 'pointer', 0, 0.3), py = gy + 4 * rh;
    POINT(b3, fp, gx + 60, py - 50, gx + 14, py + 4, 30, 'error'); T(b3, fp + 0.02, gx + 70, py - 50, 'p', { size: 40, c: 'error', bold: true });
    CIRC(b3, W(b3, 'old', fp, 0.7), gx + 14, py + 22, 70, 70, 'error');
    T(b3, W(b3, 'abandoned', fp, 0.8), B.x + 280, B.y + 760, 'p still aims at the old buffer', { size: 34, c: 'error', a: 'middle', bold: true }); }

  // =====================================================================
  // PAYOFF
  // =====================================================================
  { const b = 'p-four-questions'; shot(b, MAP, 0);
    D(b, W(b, 'long', 0, 0.3), 0.3, tick(QX(2) + QW - 40, QY + 40, 2, 'value'));
    HW(b, W(b, 'bugs', 0.6, 0.85), MAP.cx, MAP.y + 780, 'most bugs = a wrong answer to one of these', { size: 40, a: 'middle', bold: true }, 'hlPink'); }

  { const B = board('replay', 0, 6); const b1 = 'p-replay-setup', b2 = 'p-replay-python', b3 = 'p-replay-cpp', b4 = 'p-answer'; shot(b1, B);
    T(b1, 0.03, B.x + 400, B.y + 80, 'Python', { size: 52, font: 'title', a: 'middle', c: 'key' }); T(b1, 0.06, B.x + 1200, B.y + 80, 'C++', { size: 52, font: 'title', a: 'middle', c: 'beta' });
    D(b1, 0.08, 0.4, line(B.x + 800, B.y + 40, B.x + 800, B.y + 700, 'quiet', 2), { sfx: null });
    const fl = W(b2, 'list', 0, 0.3), L1 = ROW(b2, fl, 0.1, { x: B.x + 220, y: B.y + 420, n: 3, cell: 110, vals: [1, 2, 3] });
    TAG(b2, W(b2, 'second', 0, 0.2), B.x + 160, B.y + 260, 'a', L1.cx(0), L1.y - 4); TAG(b2, W(b2, 'second', 0, 0.25) + 0.03, B.x + 500, B.y + 260, 'b', L1.cx(2), L1.y - 4);
    HW(b2, W(b2, 'one', 0.55, 0.8), B.x + 400, B.y + 620, 'one list, two names', { size: 38, a: 'middle', bold: true }, 'hlYellow');
    const fh = W(b3, 'handle', 0, 0.25), HA = { x: B.x + 880, y: B.y + 220 }, HB = { x: B.x + 880, y: B.y + 430 };
    [HA, HB].forEach((h, i) => { D(b3, fh + i * 0.05, 0.3, rect(h.x, h.y, 240, 70, 'gate', 3)); T(b3, fh + i * 0.05 + 0.01, h.x - 14, h.y + 48, i ? 'b' : 'a', { size: 40, c: 'gate', a: 'end', bold: true }); });
    const fb = W(b3, 'buffer', fh, 0.45);
    const BA = ROW(b3, fb, 0.05, { x: B.x + 1230, y: B.y + 210, n: 2, cell: 90, vals: [1, 2] }), BB = ROW(b3, fb + 0.06, 0.05, { x: B.x + 1230, y: B.y + 420, n: 2, cell: 90, vals: [1, 2] });
    POINT(b3, fb + 0.02, HA.x + 200, HA.y + 35, BA.x - 6, BA.mid, -30, 'gate'); POINT(b3, fb + 0.08, HB.x + 200, HB.y + 35, BB.x - 6, BB.mid, 30, 'gate');
    M(b3, W(b3, 'addresses', fb, 0.65), BA.x, BA.bottom + 40, '...2b0', { size: 28, c: 'quiet' }); M(b3, W(b3, 'addresses', fb, 0.65) + 0.02, BB.x, BB.bottom + 40, '...2f0', { size: 28, c: 'quiet' });
    const fp = W(b3, 'push', 0.7, 0.85); D(b3, fp, 0.3, rect(BB.right, BB.y, 90, BB.h, 'beta', 3)); M(b3, fp + 0.01, BB.right + 45, BB.mid + 10, '3', { size: 30, c: 'beta', a: 'middle', bold: true });
    HW(b3, fp + 0.05, B.x + 1200, B.y + 620, 'two handles, two buffers', { size: 38, a: 'middle', bold: true }, 'hlMint');
    T(b4, W(b4, 'syntax', 0, 0.3), B.cx, B.y + 790, 'never syntax: where, how many, how long', { size: 50, font: 'title', a: 'middle', c: 'mark' }); }

  { const b = 'p-teaser'; shot(b, MAP, 0);
    const fo = W(b, 'owns', 0, 0.3);
    D(b, fo, 0.5, paper(QX(3), QY, QW, QH, 'ink', 2.6, 'hlYellow'), { rot: 2, rx: QX(3) + QW / 2, ry: QY + QH / 2 });
    T(b, fo + 0.02, QX(3) + QW / 2, QY + 110, 'WHO OWNS?', { size: 46, font: 'title', a: 'middle' });
    T(b, fo + 0.04, QX(3) + QW / 2, QY + 190, 'an owner', { size: 32, a: 'middle', c: 'quiet', sfx: null });
    HW(b, W(b, 'episode', 0.6, 0.85), MAP.cx, MAP.y + 860, 'episode 1: ownership and move', { size: 46, a: 'middle', bold: true, font: 'title' }, 'hlMint'); }
};
