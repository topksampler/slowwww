// C++ episode 1: Who owns the bytes. Boards of 1600x900 on a grid (col*1800, row*1050), one board per idea, camera z 0.8.
//   row 0 cold open | map | road   row 1 owner | leak | use after free   row 2 double free | destructor | order
//   row 3 RAII | unique_ptr size | no copy   row 4 unique move | move is a cast | steal   row 5 copy vs move | return | Buffer bug
//   row 6 rules | noexcept | shared_ptr   row 7 replay | next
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
  const norm = s => { s = s.toLowerCase().replace(/[^a-z0-9]/g, ''); return Object.prototype.hasOwnProperty.call(NUMW, s) ? NUMW[s] : s; };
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
      const p = RC.line(x, y + h / 2, x + w, y + h / 2 + (o.tilt || 0), { stroke: C(role), strokeWidth: h, roughness: 0.35, bowing: 0.4, disableMultiStroke: true }); g.setAttribute('style', 'mix-blend-mode: multiply');  // a highlighter never hides the word under it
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
  // ---------- episode 1 helpers ----------
  // a heap box (pink wash), a stack box (mint wash), an owner crown, a delete stamp
  const HEAPZONE = (b, f, x, y, w, h, o = {}) => { D(b, f, 0.4, blob(x + w / 2, y + h / 2, w, h, 'hlPink', 'solid'), { sfx: null, kfade: o.kfade }); T(b, f + 0.01, x + 20, y + 44, 'heap', { size: 30, c: 'quiet', sfx: null, kfade: o.kfade }); };
  const STACKZONE = (b, f, x, y, w, h, o = {}) => { D(b, f, 0.4, blob(x + w / 2, y + h / 2, w, h, 'hlMint', 'solid'), { sfx: null, kfade: o.kfade }); T(b, f + 0.01, x + 20, y + 44, o.label || 'stack', { size: 30, c: 'quiet', sfx: null, kfade: o.kfade }); };
  const CROWN = (b, f, x, y, s = 1) => D(b, f, 0.4, path(`M ${x - 34 * s} ${y} L ${x - 30 * s} ${y - 40 * s} L ${x - 12 * s} ${y - 18 * s} L ${x} ${y - 46 * s} L ${x + 12 * s} ${y - 18 * s} L ${x + 30 * s} ${y - 40 * s} L ${x + 34 * s} ${y} Z`, 'beta', 3.2));
  const STAMP = (b, f, x, y, s, role = 'error', rot = -8) => { D(b, f, 0.3, paper(x - 10, y - 46, MW(s, 40) + 20, 64, role, 3), { rot, rx: x, ry: y - 14, sfx: 'sketch' }); T(b, f + 0.01, x, y, s, { size: 40, c: role, bold: true, rot, sfx: null, font: 'title' }); };
  const ARROW = (b, f, x1, y1, x2, y2, role = 'gate', bend = 0) => bend ? POINT(b, f, x1, y1, x2, y2, bend, role) : D(b, f, 0.4, arrowHead(x1, y1, x2, y2, role, 3));
  const CARD = (b, f, x, y, w, h, title, sub, fill = 'hlYellow', rot = 0) => { D(b, f, 0.4, paper(x, y, w, h, 'ink', 2.4, fill), { rot, rx: x + w / 2, ry: y + h / 2 });
    T(b, f + 0.02, x + w / 2, y + h / 2 - (sub ? 8 : -14), title, { size: 42, font: 'title', a: 'middle', maxW: w - 30 }); if (sub) T(b, f + 0.04, x + w / 2, y + h / 2 + 46, sub, { size: 30, a: 'middle', c: 'quiet', sfx: null, maxW: w - 30 }); return { x, y, w, h, cx: x + w / 2, cy: y + h / 2, right: x + w, bottom: y + h }; };

  // =====================================================================
  // INTRO
  // =====================================================================
  { const B = board('cold', 0, 0); const b1 = 'i-cold-open', b2 = 'i-cold-open-unique'; shot(b1, B, 0, 0);
    const c = CODE(b1, 0.04, 0, { x: B.x + 50, y: B.y + 40, w: 640, title: 'crash.cpp', size: 32, lines: [['int* p = new int(5);', W(b1, 'four', 0, 0.05)], ['int* q = p;', W(b1, 'second', 0.2, 0.35)], ['delete p;', W(b1, 'then', 0.64, 0.55)], ['delete q;', W(b1, 'delete', 0.6, 0.7)]] });
    HEAPZONE(b1, W(b1, 'heap', 0, 0.12), B.x + 900, B.y + 60, 640, 420);
    const H = BOX(b1, W(b1, 'heap', 0, 0.14) + 0.02, { x: B.x + 1150, y: B.y + 200, role: 'beta', val: 5, w: 170, h: 110 });
    T(b1, W(b1, 'holding', 0, 0.2), B.x + 760, B.y + 175, 'p', { size: 44, c: 'gate', bold: true }); ARROW(b1, W(b1, 'holding', 0, 0.2) + 0.01, B.x + 800, B.y + 165, H.x - 8, H.cy - 20, 'gate', -40);
    const fq = W(b1, 'second', 0.2, 0.35); T(b1, fq, B.x + 760, B.y + 395, 'q', { size: 44, c: 'gate', bold: true }); ARROW(b1, fq + 0.01, B.x + 800, B.y + 385, H.x - 8, H.cy + 20, 'gate', 40);
    const fd = W(b1, 'then', 0.64, 0.55); D(b1, fd, 0.3, drect(H.x - 12, H.y - 12, H.w + 24, H.h + 24, 'error', 2.4)); T(b1, fd + 0.01, H.cx, H.bottom + 52, 'given back', { size: 32, c: 'error', a: 'middle' });
    const fx = W(b1, 'dies', 0.7, 0.9); STAMP(b1, W(b1, 'delete', 0.62, 0.72) + 0.02, H.right + 20, H.y + 10, '2nd delete');
    TERM(b1, fx, 0.05, { x: B.x + 50, y: c.bottom + 40, w: 900, title: './crash', size: 30, lines: [['free(): double free detected in tcache 2', fx, 'termErr'], ['Aborted (core dumped)', fx + 0.03, 'termErr']] });
    const c2 = CODE(b2, W(b2, 'unique', 0, 0.1), 0.05, { x: B.x + 1000, y: B.y + 540, w: 560, title: 'owner.cpp', size: 26, lines: ['auto p = std::make_unique<int>(5);', ['std::unique_ptr<int> q = p;', W(b2, 'copy', 0.05, 0.2)]] });
    TERM(b2, W(b2, 'compile', 0.2, 0.4), 0.05, { x: B.x + 1000, y: c2.bottom + 20, w: 560, title: 'g++', size: 22, lines: [["error: use of deleted function", W(b2, 'compile', 0.2, 0.42), 'termWarn'], ["'unique_ptr(const unique_ptr&)'", W(b2, 'compile', 0.2, 0.45), 'termWarn']] });
    HW(b2, W(b2, 'saving', 0.7, 0.9), B.x + 1280, B.y + 870, 'C++ saving you', { size: 40, a: 'middle', bold: true }, 'hlMint'); }

  const MAP = board('map', 1, 0);
  const QS = ['WHERE?', 'HOW MANY?', 'HOW LONG?', 'WHO OWNS?'], QX = k => MAP.x + 70 + k * 375, QY = MAP.y + 300, QW = 340, QH = 260;
  const fourCards = (b, f, lastOn) => QS.forEach((q, k) => { const last = k === 3;
    D(b, f + k * 0.02, 0.4, paper(QX(k), QY, QW, QH, 'ink', 2.4, last ? (lastOn ? 'hlYellow' : K.look.background) : 'hlMint'), { rot: [-2, 1.5, -1, 2][k], rx: QX(k) + QW / 2, ry: QY + QH / 2 });
    T(b, f + k * 0.02 + 0.01, QX(k) + QW / 2, QY + 110, q, { size: 46, font: 'title', a: 'middle', c: last && !lastOn ? 'quiet' : 'ink' });
    T(b, f + k * 0.02 + 0.02, QX(k) + QW / 2, QY + 190, ['an address', 'sizeof', 'a lifetime', 'an owner'][k], { size: 32, a: 'middle', c: 'quiet', sfx: null });
    if (!last) D(b, f + k * 0.02 + 0.03, 0.3, tick(QX(k) + QW - 40, QY + 40, 1.6, 'value'), { sfx: null }); });
  { const b1 = 'i-name-it', b2 = 'i-promise'; shot(b1, MAP);
    T(b1, 0.03, MAP.cx, MAP.y + 150, 'four questions about any bytes', { size: 56, font: 'title', a: 'middle' });
    fourCards(b1, W(b1, 'three', 0, 0.15), false);
    const fo = W(b1, 'owns', 0.6, 0.85); D(b1, fo, 0.5, paper(QX(3) - 20, QY - 20, QW + 40, QH + 40, 'ink', 3, 'hlYellow'), { rot: 2, rx: QX(3) + QW / 2, ry: QY + QH / 2 });
    T(b1, fo + 0.02, QX(3) + QW / 2, QY + 115, 'WHO OWNS?', { size: 54, font: 'title', a: 'middle' }); T(b1, fo + 0.03, QX(3) + QW / 2, QY + 190, 'today', { size: 34, a: 'middle', c: 'mark', bold: true });
    HW(b2, W(b2, 'responsible', 0.1, 0.45), MAP.cx, MAP.y + 720, 'point at the ONE object that gives the bytes back', { size: 40, a: 'middle', bold: true }, 'hlYellow');
    T(b2, W(b2, 'moving', 0.5, 0.75), MAP.cx, MAP.y + 800, 'and why moving is cheap, copying is not', { size: 36, a: 'middle', c: 'mark' }); }

  { const B = board('road', 2, 0); const b = 'i-map'; shot(b, B);
    T(b, 0.02, B.x + 80, B.y + 110, 'the road', { size: 64, font: 'title' });
    D(b, 0.04, 1.5, path(`M ${B.x + 120} ${B.y + 700} C ${B.x + 400} ${B.y + 300}, ${B.x + 700} ${B.y + 850}, ${B.x + 1000} ${B.y + 450} S ${B.x + 1400} ${B.y + 250}, ${B.x + 1500} ${B.y + 320}`, 'quiet', 3), { sfx: 'sketch' });
    const stops = [['new / delete', 'raw', 160, 640, 'hlPink'], ['destructors', 'destructors', 420, 470, 'hlMint'], ['unique_ptr', 'unique', 690, 680, 'hlYellow'], ['move', 'move', 960, 480, 'hlMint'], ['rule of zero', 'zero', 1190, 300, 'hlYellow'], ['vector + noexcept', 'vector', 1080, 660, 'hlPink']];
    stops.forEach(([s, w, x, y, fill], k) => { const f = W(b, w, 0.05 + k * 0.1, 0.1 + k * 0.14); D(b, f, 0.3, dot(B.x + x, B.y + y, 30, 'mark'));
      D(b, f + 0.005, 0.3, paper(B.x + x + 20, B.y + y - 70, MW(s, 34) + 40, 60, 'ink', 2, fill), { rot: k % 2 ? 2 : -2, rx: B.x + x, ry: B.y + y });
      M(b, f + 0.01, B.x + x + 40, B.y + y - 28, s, { size: 34, bold: true, sfx: null }); });
    T(b, W(b, 'interviewers', 0.7, 0.92), B.x + 1100, B.y + 760, 'interviewers love this one', { size: 30, c: 'mark' }); }

  // =====================================================================
  // C1 RAW OWNERSHIP
  // =====================================================================
  { const B = board('owner', 0, 1); const b1 = 'c1-owner', b2 = 'c1-three-bugs'; shot(b1, B);
    T(b1, 0.02, B.x + 60, B.y + 100, 'owning = one delete', { size: 64, font: 'title' });
    M(b1, W(b1, 'write', 0, 0.12), B.x + 60, B.y + 220, 'new int(5)', { size: 48, c: 'beta', bold: true });
    HEAPZONE(b1, W(b1, 'heap', 0, 0.2), B.x + 600, B.y + 150, 900, 300);
    const H = BOX(b1, W(b1, 'appear', 0.05, 0.22), { x: B.x + 900, y: B.y + 230, role: 'beta', val: 5, w: 200, h: 110 });
    T(b1, W(b1, 'four', 0.05, 0.2), H.right + 30, H.cy + 10, '4 bytes', { size: 34, c: 'quiet' });
    TAG(b1, W(b1, 'owner', 0.4, 0.6), B.x + 640, B.y + 520, 'owner?', H.x + 40, H.bottom + 4);
    HW(b1, W(b1, 'once', 0.55, 0.9), B.x + 1200, B.y + 560, 'exactly once', { size: 50, a: 'middle', bold: true, font: 'title' }, 'hlYellow');
    const cw = 470, cy0 = B.y + 650;
    [['0 deletes', 'a leak', 'zero', 'hlPink'], ['2 deletes', 'double free', 'twice', 'hlYellow'], ['use after delete', 'use after free', 'after', 'hlMint']].forEach(([t1, t2, w, fill], k) =>
      CARD(b2, W(b2, w, 0.1 + k * 0.15, 0.2 + k * 0.2), B.x + 60 + k * (cw + 30), cy0, cw, 200, t1, t2, fill, [-2, 1.5, -1][k])); }

  { const B = board('leak', 1, 1); const b1 = 'c1-leak-code', b2 = 'c1-leak-run'; shot(b1, B);
    const c = CODE(b1, 0.03, 0.6, { x: B.x + 40, y: B.y + 40, w: 640, title: 'leak.cpp', size: 28, lines: ['int* make() { return new int(42); }', 'int main() {', '  int* a = make();', '  printf("got %d\\n", *a);', '  a = make();', '  printf("got %d\\n", *a);', '  delete a;', '}'],
      fr: [W(b1, 'returns', 0, 0.1), 0.3, W(b1, 'main', 0.2, 0.35), W(b1, 'print', 0.3, 0.5), W(b1, 'again', 0.5, 0.65), 0.7, 0.72, 0.74] });
    HEAPZONE(b1, W(b1, 'main', 0.2, 0.3), B.x + 760, B.y + 60, 780, 400);
    const H1 = BOX(b1, W(b1, 'main', 0.25, 0.38), { x: B.x + 900, y: B.y + 200, role: 'beta', val: 42, w: 170, h: 100, name: 'int 1' });
    const H2 = BOX(b1, W(b1, 'again', 0.5, 0.65), { x: B.x + 1250, y: B.y + 200, role: 'beta', val: 42, w: 170, h: 100, name: 'int 2' });
    T(b1, W(b1, 'main', 0.25, 0.4), B.x + 1000, B.y + 560, 'a', { size: 48, c: 'gate', bold: true });
    ARROW(b1, W(b1, 'main', 0.25, 0.42), B.x + 990, B.y + 520, H1.cx, H1.bottom + 8, 'gate', 0);
    const fs = W(b1, 'points', 0.6, 0.8); D(b1, fs, 0.3, cross(B.x + 1030, B.y + 400, 1.2, 'error')); ARROW(b1, fs + 0.01, B.x + 1030, B.y + 520, H2.cx, H2.bottom + 8, 'gate', -60);
    TERM(b2, 0.03, 0.1, { x: B.x + 40, y: c.bottom + 30, w: 640, title: './leak', size: 28, lines: [['got 42', W(b2, 'got', 0, 0.06)], ['got 42', W(b2, 'twice', 0, 0.1)], ['[exit 0]', W(b2, 'happily', 0, 0.15), 'termGood']] });
    TERM(b2, W(b2, 'sanitizer', 0.2, 0.35), 0.1, { x: B.x + 760, y: B.y + 600, w: 800, title: 'g++ -fsanitize=address', size: 24, lines: [['ERROR: LeakSanitizer: detected memory leaks', W(b2, 'leaks', 0.3, 0.45), 'termErr'], ['SUMMARY: 4 byte(s) leaked in 1 allocation(s).', W(b2, 'allocation', 0.4, 0.6), 'termErr']] });
    const fo = W(b2, 'anymore', 0.6, 0.8); CIRC(b2, fo, H1.cx, H1.cy, 260, 190, 'error'); T(b2, fo + 0.02, H1.cx, H1.y - 70, 'nothing points here', { size: 34, c: 'error', a: 'middle', bold: true }); }

  { const B = board('uaf', 2, 1); const b1 = 'c1-uaf-code', b2 = 'c1-uaf-run'; shot(b1, B);
    const c = CODE(b1, 0.06, 0, { x: B.x + 40, y: B.y + 40, w: 620, title: 'uaf.cpp', size: 32, lines: [['int* p = new int(7);', W(b1, 'new', 0.05, 0.2)], ['delete p;', W(b1, 'delete', 0.3, 0.45)], ['printf("%d\\n", *p);', W(b1, 'print', 0.4, 0.62)]] });
    HEAPZONE(b1, W(b1, 'new', 0.05, 0.2), B.x + 760, B.y + 60, 760, 360);
    const H = BOX(b1, W(b1, 'new', 0.05, 0.25), { x: B.x + 1080, y: B.y + 180, role: 'beta', val: 7, w: 170, h: 110 });
    T(b1, W(b1, 'new', 0.05, 0.27), B.x + 800, B.y + 250, 'p', { size: 48, c: 'gate', bold: true }); ARROW(b1, W(b1, 'new', 0.05, 0.28) + 0.01, B.x + 840, B.y + 240, H.x - 8, H.cy, 'gate', 0);
    D(b1, W(b1, 'delete', 0.3, 0.45) + 0.01, 0.3, drect(H.x - 12, H.y - 12, H.w + 24, H.h + 24, 'error', 2.4)); T(b1, W(b1, 'delete', 0.3, 0.47) + 0.02, H.cx, H.bottom + 50, 'given back', { size: 32, c: 'error', a: 'middle' });
    HW(b1, W(b1, 'already', 0.7, 0.9), B.x + 1140, B.y + 500, 'reading memory we gave back', { size: 38, a: 'middle', bold: true }, 'hlPink');
    TERM(b2, W(b2, 'random', 0, 0.12), 0.05, { x: B.x + 40, y: c.bottom + 40, w: 620, title: 'g++ / clang++', size: 30, lines: [['g++:     1654302847', W(b2, 'random', 0, 0.14)], ['clang++: 1551434858', W(b2, 'different', 0.1, 0.25)], ['no crash, exit 0', W(b2, 'crashes', 0.2, 0.35), 'termGood']] });
    TERM(b2, W(b2, 'sanitizer', 0.3, 0.45), 0.05, { x: B.x + 40, y: B.y + 620, w: 900, title: 'g++ -fsanitize=address', size: 26, lines: [['ERROR: AddressSanitizer: heap-use-after-free', W(b2, 'use', 0.35, 0.55), 'termErr'], ['    #0 in main uaf.cpp:5', W(b2, 'line', 0.45, 0.62), 'termErr']] });
    STICKY(b2, W(b2, 'remember', 0.55, 0.75), B.x + 1080, B.y + 620, 'the scariest bug runs', { w: 420, h: 140, size: 30 }); }

  { const B = board('twice', 0, 2); const b1 = 'c1-double-free', b2 = 'c1-the-question'; shot(b1, B);
    HEAPZONE(b1, 0.03, B.x + 520, B.y + 60, 560, 360);
    const H = BOX(b1, 0.05, { x: B.x + 720, y: B.y + 170, role: 'beta', val: 5, w: 170, h: 110 });
    T(b1, W(b1, 'pointers', 0, 0.2), B.x + 300, B.y + 180, 'p', { size: 44, c: 'gate', bold: true }); ARROW(b1, W(b1, 'pointers', 0, 0.2) + 0.01, B.x + 340, B.y + 170, H.x - 8, H.cy - 20, 'gate', -30);
    T(b1, W(b1, 'pointers', 0, 0.22) + 0.02, B.x + 300, B.y + 330, 'q', { size: 44, c: 'gate', bold: true }); ARROW(b1, W(b1, 'pointers', 0, 0.22) + 0.03, B.x + 340, B.y + 320, H.x - 8, H.cy + 20, 'gate', 30);
    STAMP(b1, W(b1, 'deletes', 0.2, 0.4), H.right + 40, H.y + 20, 'delete'); STAMP(b1, W(b1, 'deletes', 0.2, 0.42) + 0.04, H.right + 40, H.y + 110, 'delete');
    TERM(b1, W(b1, 'catches', 0.4, 0.6), 0.05, { x: B.x + 1120, y: B.y + 120, w: 440, title: './crash', size: 22, lines: [['free(): double free', W(b1, 'double', 0.5, 0.7), 'termErr'], ['detected in tcache 2', W(b1, 'detected', 0.5, 0.75), 'termErr'], ['Aborted', W(b1, 'aborted', 0.7, 0.9), 'termErr']] });
    const fs = W(b2, 'same', 0.05, 0.2); ['leak', 'double free', 'use after free'].forEach((s, k) => CARD(b2, fs + k * 0.03, B.x + 60 + k * 330, B.y + 520, 300, 120, s, null, ['hlPink', 'hlYellow', 'hlMint'][k], [-2, 1, -1][k]));
    HW(b2, W(b2, 'nobody', 0.1, 0.35), B.x + 520, B.y + 720, 'nobody wrote down who owns the memory', { size: 40, a: 'middle', bold: true }, 'hlYellow');
    M(b2, W(b2, 'number', 0.35, 0.6), B.x + 1120, B.y + 600, '0x5640...2b0', { size: 44, c: 'gate' }); T(b2, W(b2, 'number', 0.35, 0.62) + 0.02, B.x + 1120, B.y + 660, 'a pointer is just a number', { size: 30, c: 'quiet' });
    T(b2, W(b2, 'job', 0.7, 0.9), B.x + 1140, B.y + 800, 'objects whose job is to own', { size: 40, a: 'middle', c: 'mark', bold: true }); }

  // =====================================================================
  // C2 DESTRUCTORS
  // =====================================================================
  { const B = board('dtor', 1, 2); const b1 = 'c2-destructor', b2 = 'c2-widget-code', b3 = 'c2-predict'; shot(b1, B);
    T(b1, W(b1, 'tilde', 0.1, 0.3), B.x + 160, B.y + 260, '~', { size: 260, c: 'mark', font: 'title' });
    M(b1, W(b1, 'name', 0.2, 0.4), B.x + 330, B.y + 200, '~Widget()', { size: 64, c: 'ink', bold: true });
    HW(b1, W(b1, 'automatically', 0.4, 0.65), B.x + 330, B.y + 300, 'C++ calls it when the life ends', { size: 38, bold: true }, 'hlMint');
    T(b1, W(b1, 'never', 0.7, 0.9), B.x + 330, B.y + 370, 'you never call it yourself', { size: 34, c: 'quiet' });
    const c = CODE(b2, 0.02, 0.8, { x: B.x + 960, y: B.y + 40, w: 600, title: 'raii.cpp', size: 23, lines: ['struct Widget {', '  int id;', '  Widget(int i) : id(i) { born }', '  ~Widget()             { dies }', '};', 'int main() {', '  Widget a(1);', '  {', '    Widget b(2);', '    Widget c(3);', '    puts("end of inner block");', '  }', '  puts("end of main");', '}'],
      fr: [0.02, 0.06, W(b2, 'born', 0.1, 0.3), W(b2, 'dies', 0.2, 0.4), 0.42, W(b2, 'main', 0.35, 0.5), W(b2, 'one', 0.4, 0.55), W(b2, 'block', 0.5, 0.62), W(b2, 'two', 0.55, 0.7), W(b2, 'three', 0.6, 0.75), 0.8, 0.82, W(b2, 'end', 0.7, 0.9), 0.93] });
    D(b2, W(b2, 'block', 0.5, 0.65), 0.4, ell(c.x + 140, (c.ly[7] + c.ly[11]) / 2 - 8, 300, c.ly[11] - c.ly[7] + 50, 'mark', 2.6));
    BIGQ(b3, W(b3, 'first', 0.2, 0.5), B.x + 380, B.y + 700, 160); T(b3, W(b3, 'two', 0.4, 0.7), B.x + 520, B.y + 660, 'Widget 2 or Widget 3?', { size: 44, c: 'mark', bold: true }); }

  { const B = board('order', 2, 2); const b1 = 'c2-run', b2 = 'c2-frame'; shot(b1, B);
    const L = [['Widget 1 born', 'one'], ['Widget 2 born', 'two'], ['Widget 3 born', 'three'], ['end of inner block', 'inner'], ['Widget 3 dies', 'three'], ['Widget 2 dies', 'two'], ['end of main', 'main'], ['Widget 1 dies', 'last']];
    let from = 0.05; const lf = L.map(([s, w]) => { const f = W(b1, w, from, from + 0.08); from = f + 0.005; return f; });
    TERM(b1, 0.02, 0.1, { x: B.x + 40, y: B.y + 40, w: 560, title: './raii', size: 30, lines: L.map(([s], i) => [s, lf[i], s.includes('dies') ? 'termErr' : (s.startsWith('end') ? 'termDim' : 'termGood')]) });
    STACKZONE(b1, 0.03, B.x + 700, B.y + 60, 860, 720, { label: "main's frame" });
    const bx = (k) => ({ x: B.x + 900, y: B.y + 560 - k * 150 });
    [1, 2, 3].forEach((n, k) => BOX(b1, lf[k], { ...bx(k), w: 260, h: 110, role: k ? 'key' : 'beta', val: 'Widget ' + n, valSize: 34 }));
    D(b1, lf[1] - 0.005, 0.4, drect(B.x + 870, B.y + 250, 320, 290, 'key', 2.2)); T(b1, lf[1], B.x + 1210, B.y + 290, 'inner block', { size: 28, c: 'key' });
    D(b1, lf[4], 0.3, cross(bx(2).x + 130, bx(2).y + 55, 1.5)); D(b1, lf[5], 0.3, cross(bx(1).x + 130, bx(1).y + 55, 1.5)); D(b1, lf[7], 0.3, cross(bx(0).x + 130, bx(0).y + 55, 1.5));
    HW(b1, W(b1, 'reverse', 0.38, 0.7), B.x + 1360, B.y + 200, 'reverse order', { size: 40, a: 'middle', bold: true }, 'hlYellow');
    T(b1, W(b1, 'last', 0.55, 0.75), B.x + 1360, B.y + 260, 'last in, first out', { size: 32, a: 'middle', c: 'mark' });
    T(b2, W(b2, 'zero', 0, 0.2), B.x + 40, B.y + 560, 'the frame from episode 0', { size: 36, c: 'quiet' });
    HW(b2, W(b2, 'newest', 0.3, 0.6), B.x + 40, B.y + 640, 'every object: destructor, newest first', { size: 34, bold: true }, 'hlMint');
    HW(b2, W(b2, 'guaranteed', 0.5, 0.8), B.x + 40, B.y + 720, 'guaranteed, even through an exception', { size: 34, bold: true }, 'hlPink'); }

  { const B = board('raii', 0, 3); const b = 'c2-raii'; shot(b, B);
    T(b, W(b, 'name', 0, 0.2), B.cx, B.y + 140, 'RAII', { size: 120, font: 'title', a: 'middle', c: 'mark' });
    T(b, W(b, 'acquisition', 0.15, 0.35), B.cx, B.y + 230, 'Resource Acquisition Is Initialization', { size: 40, a: 'middle', c: 'quiet' });
    HW(b, W(b, 'tie', 0.35, 0.6), B.cx, B.y + 320, 'tie every resource to an object', { size: 48, a: 'middle', bold: true }, 'hlYellow');
    STACKZONE(b, W(b, 'object', 0.4, 0.62), B.x + 100, B.y + 400, 520, 420); HEAPZONE(b, W(b, 'object', 0.4, 0.64), B.x + 900, B.y + 400, 600, 420);
    [['memory', 'memory', 'beta'], ['file', 'files', 'key'], ['lock', 'locks', 'gate']].forEach(([s, w, role], k) => { const f = W(b, w, 0.6, 0.75 + k * 0.06), y = B.y + 480 + k * 110;
      BOX(b, f, { x: B.x + 200, y, w: 300, h: 80, role, val: 'object', valSize: 30 }); D(b, f + 0.01, 0.3, rect(B.x + 1050, y, 260, 80, role, 3)); M(b, f + 0.015, B.x + 1180, y + 52, s, { size: 34, a: 'middle', bold: true, sfx: null });
      D(b, f + 0.02, 0.3, path(`M ${B.x + 500} ${y + 40} Q ${B.x + 780} ${y + 80} ${B.x + 1050} ${y + 40}`, role, 2.2), { sfx: null }); });
    T(b, W(b, 'dies', 0.5, 0.7), B.cx, B.y + 870, 'the object dies -> the resource goes back', { size: 34, a: 'middle', c: 'mark', bold: true }); }

  // =====================================================================
  // C3 unique_ptr
  // =====================================================================
  { const B = board('unique', 1, 3); const b1 = 'c3-unique-intro', b2 = 'c3-sizeof-predict', b3 = 'c3-sizeof-run'; shot(b1, B);
    T(b1, 0.02, B.x + 60, B.y + 100, 'unique_ptr = RAII for one heap object', { size: 54, font: 'title' });
    STACKZONE(b1, W(b1, 'holds', 0.1, 0.3), B.x + 60, B.y + 170, 560, 360); HEAPZONE(b1, W(b1, 'holds', 0.1, 0.32), B.x + 900, B.y + 170, 620, 360);
    const U = BOX(b1, W(b1, 'holds', 0.15, 0.35), { x: B.x + 160, y: B.y + 290, w: 300, h: 110, role: 'gate', name: 'unique_ptr', val: '0x...2b0', valSize: 34 });
    const H = BOX(b1, W(b1, 'holds', 0.15, 0.38) + 0.02, { x: B.x + 1100, y: B.y + 290, w: 180, h: 110, role: 'beta', val: 5 });
    ARROW(b1, W(b1, 'pointer', 0.15, 0.4), U.right + 10, U.cy, H.x - 10, H.cy, 'gate', 0);
    HW(b1, W(b1, 'destructor', 0.35, 0.6), B.x + 160, B.y + 480, '~unique_ptr() { delete it; }', { size: 32, bold: true }, 'hlMint');
    T(b1, W(b1, 'automatically', 0.7, 0.9), B.x + 1100, B.y + 480, 'exactly once, automatically', { size: 32, c: 'mark', bold: true });
    BIGQ(b2, W(b2, 'bytes', 0.4, 0.7), U.right + 60, U.y - 20, 110);
    TERM(b3, W(b3, 'run|prints', 0.1, 0.3), 0.1, { x: B.x + 60, y: B.y + 600, w: 900, title: './unique', size: 30, lines: [['sizeof(unique_ptr<int>) = 8', W(b3, 'eight', 0.2, 0.4), 'termGood'], ['sizeof(int*)            = 8', W(b3, 'raw', 0.3, 0.5), 'termGood']] });
    HW(b3, W(b3, 'zero', 0.5, 0.75), B.x + 1260, B.y + 660, 'safety costs zero bytes', { size: 38, a: 'middle', bold: true }, 'hlYellow');
    T(b3, W(b3, 'rule', 0.7, 0.95), B.x + 1260, B.y + 730, 'same pointer + a rule', { size: 32, a: 'middle', c: 'mark' }); }

  { const B = board('nocopy', 2, 3); const b1 = 'c3-no-copy', b2 = 'c3-read-error'; shot(b1, B);
    T(b1, W(b1, 'owner', 0, 0.1), B.x + 60, B.y + 100, 'one owner, so no copies', { size: 56, font: 'title' });
    CODE(b1, W(b1, 'cold', 0.15, 0.3), 0.05, { x: B.x + 60, y: B.y + 150, w: 700, title: 'owner.cpp', size: 30, lines: ['auto p = std::make_unique<int>(5);', ['std::unique_ptr<int> q = p;', W(b1, 'from', 0.2, 0.4)]] });
    const t = TERM(b1, W(b1, 'says', 0.4, 0.5), 0.15, { x: B.x + 60, y: B.y + 380, w: 1480, title: 'g++ -std=c++20 owner.cpp', size: 23, lines: [
      ["owner.cpp:4:30: error: use of deleted function 'unique_ptr(const unique_ptr&)'", W(b1, 'deleted', 0.4, 0.55), 'termWarn'],
      ['    4 |     std::unique_ptr<int> q = p;', W(b1, 'name', 0.5, 0.7), 'termText'],
      ['/usr/include/c++/13/bits/unique_ptr.h:522:7: note: declared here', W(b1, 'purpose', 0.7, 0.85), 'termDim'],
      ['  522 |       unique_ptr(const unique_ptr&) = delete;', W(b1, 'purpose', 0.72, 0.88), 'termWarn']] });
    UNDER(b1, W(b1, 'deleted', 0.4, 0.58), t.x + 22 + MW('owner.cpp:4:30: error: ', 23), t.x + 22 + MW('owner.cpp:4:30: error: use of deleted function', 23), t.ly[0] + 10);
    UNDER(b1, W(b1, 'purpose', 0.75, 0.9), t.x + 22 + MW('  522 |       unique_ptr(const unique_ptr&) ', 23), t.x + 22 + MW('  522 |       unique_ptr(const unique_ptr&) = delete;', 23), t.ly[3] + 10);
    STICKY(b2, W(b2, 'interview', 0.4, 0.6), B.x + 860, B.y + 650, 'deleted copy = move-only type', { w: 560, h: 150, size: 34 });
    T(b2, W(b2, 'slowly', 0.05, 0.25), B.x + 60, B.y + 720, 'read it slowly:', { size: 36, c: 'quiet' });
    T(b2, W(b2, 'copy', 0.2, 0.45), B.x + 60, B.y + 790, 'use of deleted function + a copy constructor', { size: 32, c: 'mark', bold: true }); }

  { const B = board('umove', 0, 4); const b1 = 'c3-move-code', b2 = 'c3-move-run', b3 = 'c3-who-deletes'; shot(b1, B);
    const c = CODE(b1, 0.1, 0.5, { x: B.x + 40, y: B.y + 40, w: 760, title: 'move.cpp', size: 27, lines: ['auto p = std::make_unique<int>(5);', ['auto q = std::move(p);', W(b1, 'initialize', 0.2, 0.45)], 'printf p.get(), q.get()', 'printf p ? "not null" : "null"'] });
    TERM(b2, 0.02, 0.1, { x: B.x + 40, y: c.bottom + 30, w: 760, title: './move', size: 28, lines: [['p holds 0x558fba0542b0, value 5', W(b2, 'holds', 0, 0.1)], ['q holds 0x558fba0542b0, value 5', W(b2, 'then', 0.15, 0.3)], ['p is null', W(b2, 'null', 0.35, 0.5), 'termGood']] });
    STACKZONE(b2, 0.03, B.x + 880, B.y + 60, 360, 600); HEAPZONE(b2, 0.04, B.x + 1280, B.y + 200, 280, 300);
    const H = BOX(b2, 0.05, { x: B.x + 1330, y: B.y + 300, w: 170, h: 100, role: 'beta', val: 5 });
    const P = BOX(b2, 0.05, { x: B.x + 940, y: B.y + 160, w: 220, h: 90, role: 'gate', name: 'p', val: '...2b0', valSize: 30 });
    const Q = BOX(b2, W(b2, 'then', 0.15, 0.3), { x: B.x + 940, y: B.y + 460, w: 220, h: 90, role: 'gate', name: 'q', val: '...2b0', valSize: 30 });
    ARROW(b2, 0.06, P.right + 6, P.cy, H.x - 6, H.cy - 20, 'gate', 0);
    const fh = W(b2, 'handed', 0.5, 0.65); D(b2, W(b2, 'null', 0.35, 0.5), 0.3, cross(P.cx, P.cy, 1.4)); M(b2, W(b2, 'null', 0.35, 0.52) + 0.02, P.cx, P.y - 50 + 160, 'null', { size: 30, c: 'error', a: 'middle', bold: true });
    ARROW(b2, fh, Q.right + 6, Q.cy, H.x - 6, H.cy + 20, 'gate', 30);
    HW(b2, W(b2, 'still', 0.7, 0.85), B.x + 400, B.y + 720, 'handed over, not copied', { size: 38, a: 'middle', bold: true }, 'hlYellow');
    CROWN(b3, W(b3, 'does', 0, 0.2), Q.cx, Q.y - 60, 1.2);
    T(b3, W(b3, 'nothing', 0.3, 0.55), B.x + 400, B.y + 800, "q's destructor deletes; p's does nothing", { size: 32, a: 'middle', c: 'mark' });
    STAMP(b3, W(b3, 'impossible', 0.7, 0.9), B.x + 1100, B.y + 820, 'double free: impossible', 'value', -4); }

  // =====================================================================
  // C4 MOVE
  // =====================================================================
  { const B = board('cast', 1, 4); const b1 = 'c4-what-move', b2 = 'c4-cast-code', b3 = 'c4-cast-run'; shot(b1, B);
    M(b1, W(b1, 'move', 0, 0.3), B.x + 80, B.y + 140, 'std::move', { size: 80, bold: true, c: 'gate' });
    T(b1, W(b1, 'nothing', 0.4, 0.6), B.x + 560, B.y + 140, '= does nothing?!', { size: 60, c: 'mark', font: 'title' });
    const c = CODE(b2, 0.05, 0.75, { x: B.x + 60, y: B.y + 220, w: 760, title: 'cast.cpp', size: 26, lines: [["std::string a(100, 'x');", W(b2, 'string', 0, 0.12)], ['printf a.data()', W(b2, 'print', 0.25, 0.4)], ['std::string&& r = std::move(a);', W(b2, 'set', 0.4, 0.65)], ['printf a.size()', W(b2, 'size', 0.7, 0.9)]] });
    STACKZONE(b2, W(b2, 'heap', 0.1, 0.25), B.x + 900, B.y + 230, 320, 280); HEAPZONE(b2, W(b2, 'heap', 0.1, 0.27), B.x + 1240, B.y + 230, 320, 280);
    const A = BOX(b2, W(b2, 'heap', 0.1, 0.3), { x: B.x + 950, y: B.y + 330, w: 220, h: 90, role: 'gate', name: 'a', val: 'handle', valSize: 30 });
    D(b2, W(b2, 'heap', 0.1, 0.32), 0.4, hatch(B.x + 1290, B.y + 320, 220, 110, 'key', 6)); M(b2, W(b2, 'heap', 0.1, 0.33), B.x + 1400, B.y + 395, 'xxxx...x', { size: 28, a: 'middle', sfx: null });
    ARROW(b2, W(b2, 'heap', 0.1, 0.34), A.right + 4, A.cy, B.x + 1286, B.y + 375, 'gate', 0);
    TERM(b3, 0.03, 0.1, { x: B.x + 60, y: c.bottom + 30, w: 760, title: './cast', size: 28, lines: [['a.data() = 0x555e20ed12b0, size 100', 0.04], ['after std::move: a.size() = 100', W(b3, 'still', 0, 0.15), 'termGood']] });
    const fl = W(b3, 'label', 0.4, 0.6); STAMP(b3, fl, A.x - 10, A.y - 70, "I'm done: take it", 'mark', -6);
    HW(b3, W(b3, 'cast', 0.2, 0.4), B.x + 1240, B.y + 650, 'std::move is a cast', { size: 46, a: 'middle', bold: true, font: 'title' }, 'hlYellow'); }

  { const B = board('steal', 2, 4); const b1 = 'c4-steal', b2 = 'c4-steal-why'; shot(b1, B);
    CODE(b1, 0.04, 0, { x: B.x + 60, y: B.y + 40, w: 760, title: 'cast.cpp (cont.)', size: 28, lines: [['std::string b = std::move(a);', W(b1, 'initialized', 0.05, 0.25)]] });
    TERM(b1, W(b1, 'data', 0.35, 0.5), 0.1, { x: B.x + 60, y: B.y + 240, w: 760, title: './cast', size: 28, lines: [['b.data() = 0x555e20ed12b0, size 100', W(b1, 'data', 0.35, 0.5)], ['a.size() = 0', W(b1, 'zero', 0.75, 0.9), 'termGood']] });
    STACKZONE(b1, 0.03, B.x + 900, B.y + 60, 320, 640); HEAPZONE(b1, 0.04, B.x + 1240, B.y + 200, 320, 300);
    const A = BOX(b1, 0.05, { x: B.x + 950, y: B.y + 160, w: 220, h: 90, role: 'gate', name: 'a', val: 'handle', valSize: 30 });
    const Bb = BOX(b1, W(b1, 'constructor', 0.25, 0.4), { x: B.x + 950, y: B.y + 470, w: 220, h: 90, role: 'gate', name: 'b', val: 'handle', valSize: 30 });
    D(b1, 0.06, 0.4, hatch(B.x + 1290, B.y + 300, 220, 110, 'key', 6)); M(b1, 0.07, B.x + 1400, B.y + 375, 'xxxx...x', { size: 28, a: 'middle', sfx: null });
    ARROW(b1, 0.08, A.right + 4, A.cy, B.x + 1286, B.y + 340, 'gate', 0);
    const fm = W(b1, 'runs', 0.3, 0.45); D(b1, fm, 0.3, cross((A.right + B.x + 1286) / 2, (A.cy + B.y + 340) / 2, 1.2)); ARROW(b1, fm + 0.01, Bb.right + 4, Bb.cy, B.x + 1286, B.y + 390, 'gate', 30);
    M(b1, W(b1, 'zero', 0.75, 0.9), A.cx, A.bottom + 50, 'empty', { size: 30, c: 'error', a: 'middle', bold: true });
    HW(b2, W(b2, 'theft', 0, 0.2), B.x + 440, B.y + 520, 'a move is a theft', { size: 50, a: 'middle', bold: true, font: 'title' }, 'hlPink');
    T(b2, W(b2, 'valid', 0.3, 0.5), B.x + 440, B.y + 600, 'a is left empty, but valid', { size: 34, a: 'middle', c: 'mark' });
    T(b2, W(b2, 'copied', 0.45, 0.65), B.x + 440, B.y + 670, 'no characters copied: only the handle', { size: 34, a: 'middle', c: 'quiet' });
    T(b2, W(b2, '24|twenty', 0.7, 0.9), B.x + 440, B.y + 740, "like vector's 24-byte handle", { size: 34, a: 'middle', c: 'quiet' }); }

  { const B = board('cvm', 0, 5); const b1 = 'c4-copy-vs-move-code', b2 = 'c4-copy-vs-move-run', b3 = 'c4-moved-from'; shot(b1, B);
    CODE(b1, 0.05, 0.75, { x: B.x + 40, y: B.y + 40, w: 760, title: 'vec.cpp', size: 27, lines: [['std::vector<int> a(1000000, 1);', W(b1, 'million', 0.1, 0.3)], ['std::vector<int> c = a;', W(b1, 'copy', 0.3, 0.5)], ['std::vector<int> m = std::move(a);', W(b1, 'move', 0.45, 0.65)], ['// print the three buffers', 0.8]] });
    TERM(b2, 0.02, 0.1, { x: B.x + 40, y: B.y + 330, w: 760, title: './vec', size: 27, lines: [['a buffer 0x7f059742f010', W(b2, 'zero', 0, 0.12)], ['c buffer 0x7f059705e010 (copy)', W(b2, 'brand', 0.1, 0.3), 'termWarn'], ['m buffer 0x7f059742f010 (move)', W(b2, 'exact', 0.4, 0.6), 'termGood'], ['a.size() = 0 after the move', W(b2, 'size', 0.75, 0.9), 'termGood']] });
    HEAPZONE(b2, 0.03, B.x + 860, B.y + 60, 700, 640);
    D(b2, 0.04, 0.4, hatch(B.x + 920, B.y + 140, 560, 90, 'beta', 6)); T(b2, 0.05, B.x + 920, B.y + 125, "a's buffer ...010  (4 MB)", { size: 28, c: 'beta', sfx: null });
    const fc = W(b2, 'brand', 0.1, 0.3); D(b2, fc, 0.6, hatch(B.x + 920, B.y + 400, 560, 90, 'error', 6)); T(b2, fc + 0.02, B.x + 920, B.y + 385, "c's new buffer (4 MB copied)", { size: 28, c: 'error', sfx: null });
    const fm = W(b2, 'exact', 0.4, 0.6); T(b2, fm, B.x + 1500, B.y + 300, 'm', { size: 44, c: 'value', bold: true }); ARROW(b2, fm + 0.01, B.x + 1500, B.y + 270, B.x + 1400, B.y + 235, 'value', -20);
    HW(b2, W(b2, 'zero', 0.5, 0.7), B.x + 1200, B.y + 600, 'move: zero bytes copied', { size: 38, a: 'middle', bold: true }, 'hlMint');
    STICKY(b3, W(b3, 'warning|morning|one', 0, 0.15), B.x + 60, B.y + 700, 'moved-from: valid, unspecified', { w: 540, h: 140, size: 32 });
    T(b3, W(b3, 'assign', 0.2, 0.4), B.x + 680, B.y + 760, 'OK: assign to it, or let it die', { size: 32, c: 'value', bold: true });
    T(b3, W(b3, 'read', 0.4, 0.6), B.x + 680, B.y + 820, 'bug: read it after the move', { size: 32, c: 'error', bold: true }); }

  { const B = board('ret', 1, 5); const b = 'c4-return'; shot(b, B);
    T(b, 0.02, B.x + 60, B.y + 100, 'return by value is cheap', { size: 60, font: 'title' });
    const c = CODE(b, W(b, 'returning', 0, 0.15), 0.25, { x: B.x + 60, y: B.y + 150, w: 760, title: 'ret.cpp', size: 27, lines: ['std::vector<int> make() {', '  std::vector<int> v(1000000, 7);', '  return v;', '}', 'std::vector<int> w = make();'] });
    TERM(b, W(b, 'inside', 0.15, 0.4), 0.15, { x: B.x + 60, y: c.bottom + 30, w: 760, title: './ret', size: 28, lines: [['inside make: 0x7efe3162f010', W(b, 'inside', 0.15, 0.42)], ['in main:     0x7efe3162f010', W(b, 'main', 0.35, 0.55), 'termGood']] });
    STACKZONE(b, 0.05, B.x + 900, B.y + 160, 300, 260, { label: "make's frame" }); STACKZONE(b, 0.06, B.x + 900, B.y + 470, 300, 260, { label: "main's frame" }); HEAPZONE(b, 0.07, B.x + 1240, B.y + 260, 320, 340);
    D(b, 0.08, 0.4, hatch(B.x + 1290, B.y + 380, 220, 100, 'value', 6)); M(b, 0.09, B.x + 1400, B.y + 450, '...010', { size: 28, a: 'middle', sfx: null });
    ARROW(b, W(b, 'inside', 0.15, 0.45), B.x + 1120, B.y + 300, B.x + 1286, B.y + 410, 'gate', 0);
    const fs = W(b, 'same', 0.45, 0.65); D(b, fs, 0.3, cross(B.x + 1200, B.y + 350, 1)); ARROW(b, fs + 0.01, B.x + 1120, B.y + 610, B.x + 1286, B.y + 460, 'gate', 0);
    HW(b, W(b, 'stop', 0.7, 0.9), B.x + 800, B.y + 840, 'stop returning pointers to avoid copies', { size: 38, a: 'middle', bold: true }, 'hlYellow'); }

  // =====================================================================
  // C5 RULE OF THREE / ZERO
  // =====================================================================
  { const B = board('buf', 2, 5); const b1 = 'c5-buffer-code', b2 = 'c5-predict', b3 = 'c5-run'; shot(b1, B);
    const c = CODE(b1, 0.05, 0.75, { x: B.x + 40, y: B.y + 40, w: 820, title: 'buffer.cpp', size: 24, lines: ['struct Buffer {', '  char* data;', '  Buffer(const char* s) { data = new char[...]; copy s }', '  ~Buffer() { delete[] data; }', '  // no copy constructor written', '};', 'Buffer a("hello");', 'Buffer b = a;'],
      fr: [0.04, W(b1, 'raw', 0.1, 0.25), W(b1, 'new', 0.25, 0.4), W(b1, 'delete', 0.35, 0.55), 0.6, 0.62, 0.7, W(b1, 'equal', 0.75, 0.9)] });
    BIGQ(b2, W(b2, 'copy', 0, 0.3), c.right - 60, c.ly[7], 100);
    T(b2, W(b2, 'never', 0.3, 0.6), B.x + 40, c.bottom + 50, 'we never wrote a copy constructor', { size: 32, c: 'mark' });
    TERM(b3, W(b3, 'ends', 0.3, 0.45), 0.15, { x: B.x + 40, y: B.y + 560, w: 820, title: './buffer', size: 26, lines: [['a.data 0x564008db42b0', W(b3, 'ends', 0.3, 0.45)], ['b.data 0x564008db42b0', W(b3, 'ends', 0.4, 0.55)], ['free(): double free detected in tcache 2', W(b3, 'double', 0.75, 0.88), 'termErr'], ['Aborted', W(b3, 'aborted', 0.85, 0.95), 'termErr']] });
    STACKZONE(b3, 0.03, B.x + 940, B.y + 80, 320, 620); HEAPZONE(b3, 0.04, B.x + 1280, B.y + 250, 280, 280);
    const A = BOX(b3, 0.05, { x: B.x + 990, y: B.y + 170, w: 220, h: 90, role: 'gate', name: 'a', val: '...2b0', valSize: 30 });
    const Bb = BOX(b3, W(b3, 'copies', 0.1, 0.3), { x: B.x + 990, y: B.y + 480, w: 220, h: 90, role: 'gate', name: 'b', val: '...2b0', valSize: 30 });
    D(b3, 0.06, 0.4, rect(B.x + 1320, B.y + 340, 200, 90, 'key', 3)); M(b3, 0.07, B.x + 1420, B.y + 400, 'hello', { size: 30, a: 'middle', sfx: null });
    ARROW(b3, 0.08, A.right + 4, A.cy, B.x + 1316, B.y + 370, 'gate', 0); ARROW(b3, W(b3, 'raw', 0.2, 0.4), Bb.right + 4, Bb.cy, B.x + 1316, B.y + 410, 'gate', 0);
    T(b3, W(b3, 'owners', 0.45, 0.65), B.x + 1100, B.y + 760, 'two owners, one buffer', { size: 36, c: 'error', a: 'middle', bold: true });
    STAMP(b3, W(b3, 'destructors', 0.6, 0.8), B.x + 1300, B.y + 220, 'delete x2'); }

  { const B = board('rules', 0, 6); const b1 = 'c5-rule-three', b2 = 'c5-rule-zero', b3 = 'c5-takeaway'; shot(b1, B);
    T(b1, 0.03, B.x + 60, B.y + 90, 'the rule of three (and five)', { size: 50, font: 'title' });
    [['destructor', 'destructor', 'hlPink'], ['copy constructor', 'constructor', 'hlYellow'], ['copy assignment', 'assignment', 'hlYellow'], ['move constructor', 'move', 'hlMint'], ['move assignment', 'five', 'hlMint']].forEach(([s, w, fill], k) =>
      CARD(b1, W(b1, w, 0.05 + k * 0.12, 0.15 + k * 0.17), B.x + 60, B.y + 130 + k * 90, 460, 76, s, null, fill, [-1, 1, -1, 1, -1][k]));
    T(b1, W(b1, 'five', 0.7, 0.9), B.x + 560, B.y + 520, '3 + 2 = rule of five', { size: 34, c: 'mark', bold: true });
    T(b2, W(b2, 'none', 0, 0.2), B.x + 860, B.y + 90, 'the rule of zero', { size: 50, font: 'title', c: 'value' });
    const c = CODE(b2, W(b2, 'string', 0.2, 0.35), 0.1, { x: B.x + 860, y: B.y + 120, w: 680, title: 'buffer2.cpp', size: 26, lines: ['struct Buffer {', '  std::string data;   // owns itself', '};', 'Buffer a{"hello"};  Buffer b = a;'] });
    TERM(b2, W(b2, 'run', 0.6, 0.75), 0.1, { x: B.x + 860, y: c.bottom + 20, w: 680, title: './buffer2', size: 26, lines: [['a.data 0x7fff0109a6b0', W(b2, 'different', 0.65, 0.8)], ['b.data 0x7fff0109a6d0', W(b2, 'different', 0.67, 0.82)], ['clean exit', W(b2, 'clean', 0.85, 0.95), 'termGood']] });
    HW(b3, W(b3, 'never', 0, 0.2), B.cx, B.y + 720, 'never own with a raw pointer', { size: 46, a: 'middle', bold: true, font: 'title' }, 'hlPink');
    ['vector', 'string', 'unique_ptr'].forEach((s, k) => { const f = W(b3, s === 'unique_ptr' ? 'unique' : s, 0.3 + k * 0.08, 0.45 + k * 0.1); STAMP(b3, f, B.x + 300 + k * 400, B.y + 840, s, 'value', [-5, 3, -3][k]); }); }

  // =====================================================================
  // C6 noexcept
  // =====================================================================
  { const B = board('noex', 1, 6); const b1 = 'c6-setup', b2 = 'c6-code', b3 = 'c6-run', b4 = 'c6-why'; shot(b1, B);
    const old = ROW(b1, W(b1, 'doubling', 0, 0.2), 0.1, { x: B.x + 60, y: B.y + 120, n: 2, cell: 90 }), nw = ROW(b1, W(b1, 'bigger', 0.2, 0.4), 0.1, { x: B.x + 400, y: B.y + 120, n: 4, cell: 90 });
    T(b1, W(b1, 'doubling', 0, 0.22), B.x + 60, B.y + 100, 'old (2)', { size: 28, c: 'quiet' }); T(b1, W(b1, 'bigger', 0.2, 0.42), B.x + 400, B.y + 100, 'new (4)', { size: 28, c: 'quiet' });
    ARROW(b1, W(b1, 'along', 0.4, 0.6), old.right + 10, old.mid, nw.x - 10, nw.mid, 'beta', -40);
    T(b1, W(b1, 'copy', 0.6, 0.8), B.x + 280, B.y + 320, 'copy or move?', { size: 44, c: 'mark', a: 'middle', bold: true });
    const c = CODE(b2, 0.03, 0.6, { x: B.x + 800, y: B.y + 40, w: 760, title: 'grow.cpp', size: 23, lines: ['struct Slow { Slow(Slow&&)          {move} };', ['struct Fast { Fast(Fast&&) noexcept {move} };', W(b2, 'noexcept|except', 0.2, 0.45)], '// both also have a copy constructor', 'v.reserve(2); add, add;', ['v.emplace_back();   // grow 2 -> 4', W(b2, 'third', 0.6, 0.85)]] });
    HL(b2, W(b2, 'noexcept|except', 0.2, 0.48), c.x + 22 + MW('struct Fast { Fast(Fast&&) ', 23), c.ly[1] - 22, MW('noexcept', 23), 30, 'hlYellow');
    TERM(b3, 0.02, 0.1, { x: B.x + 800, y: c.bottom + 30, w: 760, title: './grow', size: 28, lines: [['Slow: grow from 2 to 4', W(b3, 'slow', 0, 0.1)], ['  copy', W(b3, 'copy', 0, 0.15), 'termWarn'], ['  copy', W(b3, 'copy', 0.12, 0.2), 'termWarn'], ['Fast: grow from 2 to 4', W(b3, 'fast', 0.2, 0.3)], ['  move', W(b3, 'move', 0.25, 0.35), 'termGood'], ['  move', W(b3, 'move', 0.3, 0.4), 'termGood']] });
    HW(b3, W(b3, 'word', 0.45, 0.8), B.x + 400, B.y + 470, 'one word changed what vector did', { size: 38, a: 'middle', bold: true }, 'hlYellow');
    D(b4, W(b4, 'threw', 0.05, 0.2), 0.4, path(`M ${B.x + 300} ${B.y + 660} L ${B.x + 260} ${B.y + 740} L ${B.x + 310} ${B.y + 740} L ${B.x + 270} ${B.y + 830}`, 'error', 4));
    T(b4, W(b4, 'broken', 0.15, 0.35), B.x + 340, B.y + 730, 'a throw mid-grow = broken elements in both buffers', { size: 30, c: 'error' });
    T(b4, W(b4, 'undone', 0.35, 0.55), B.x + 340, B.y + 790, 'a copy can be undone, so vector plays safe', { size: 30, c: 'quiet' });
    STAMP(b4, W(b4, 'mark', 0.7, 0.9), B.x + 1100, B.y + 805, 'mark moves noexcept', 'value', -3); }

  { const B = board('shared', 2, 6); const b1 = 'c7-shared', b2 = 'c7-run', b3 = 'c7-default'; shot(b1, B);
    T(b1, 0.03, B.x + 60, B.y + 90, 'shared_ptr: count the owners', { size: 52, font: 'title' });
    HEAPZONE(b1, 0.05, B.x + 900, B.y + 120, 640, 420);
    const Wd = BOX(b1, W(b1, 'make', 0.25, 0.4), { x: B.x + 1000, y: B.y + 220, w: 220, h: 100, role: 'beta', val: 'Widget', valSize: 32 });
    const Cn = BOX(b1, W(b1, 'count', 0.3, 0.42), { x: B.x + 1300, y: B.y + 220, w: 160, h: 100, role: 'key', name: 'count', val: 1, valSize: 44 });
    T(b1, W(b1, 'make', 0.25, 0.42), B.x + 620, B.y + 260, 'a', { size: 44, c: 'gate', bold: true }); ARROW(b1, W(b1, 'make', 0.25, 0.44), B.x + 660, B.y + 250, Wd.x - 6, Wd.cy, 'gate', 0);
    const f2 = W(b1, 'two', 0.5, 0.65); T(b1, f2, B.x + 620, B.y + 430, 'b', { size: 44, c: 'gate', bold: true }); ARROW(b1, f2 + 0.01, B.x + 660, B.y + 420, Wd.x - 6, Wd.bottom - 10, 'gate', 30); CHANGE(b1, f2 + 0.02, Cn, '2', 'key', 44);
    const f1 = W(b1, 'ends', 0.7, 0.85); D(b1, f1, 0.3, cross(B.x + 760, B.y + 380, 1.2)); M(b1, f1 + 0.02, Cn.right + 16, Cn.y + 100, '1', { size: 44, c: 'key', bold: true });
    TERM(b2, 0.02, 0.1, { x: B.x + 60, y: B.y + 140, w: 760, title: './shared', size: 28, lines: [['count 1', 0.03], ['count 2', 0.05], ['count 1', 0.07], ['sizeof(shared_ptr) = 16', W(b2, 'sixteen', 0.6, 0.75)], ['Widget dies', W(b2, 'dies', 0.15, 0.35), 'termErr'], ['end of main', W(b2, 'main', 0.25, 0.4), 'termDim']] });
    const fz = W(b2, 'zero', 0.05, 0.2); M(b2, fz, Cn.right + 16, Cn.y + 160, '0', { size: 44, c: 'error', bold: true }); D(b2, W(b2, 'dies', 0.15, 0.35), 0.3, cross(Wd.cx, Wd.cy, 1.6));
    T(b2, W(b2, 'lights', 0.4, 0.55), B.x + 1220, B.y + 600, 'the last owner turns off the lights', { size: 32, c: 'mark', a: 'middle', bold: true });
    const fs = W(b2, 'sixteen', 0.6, 0.8); D(b2, fs, 0.3, rect(B.x + 60, B.y + 640, 200, 70, 'gate', 3)); D(b2, fs + 0.01, 0.3, rect(B.x + 260, B.y + 640, 200, 70, 'gate', 3));
    M(b2, fs + 0.02, B.x + 160, B.y + 688, 'object*', { size: 28, a: 'middle', sfx: null }); M(b2, fs + 0.03, B.x + 360, B.y + 688, 'count*', { size: 28, a: 'middle', sfx: null });
    HW(b3, W(b3, 'default', 0, 0.25), B.x + 1000, B.y + 760, 'default: unique_ptr', { size: 44, a: 'middle', bold: true, font: 'title' }, 'hlMint');
    T(b3, W(b3, 'free', 0.6, 0.8), B.x + 1000, B.y + 840, 'shared costs bytes and a count update per copy', { size: 30, a: 'middle', c: 'quiet' }); }

  // =====================================================================
  // PAYOFF
  // =====================================================================
  { const b = 'p-four'; shot(b, MAP, 0);
    const fo = W(b, 'owns', 0, 0.2); D(b, fo, 0.3, tick(QX(3) + QW - 40, QY + 40, 2, 'value'));
    D(b, W(b, 'raw', 0.25, 0.55), 0.4, paper(MAP.x + 180, MAP.y + 650, 1240, 220, 'ink', 2.4, 'hlMint'), { rot: -1, rx: MAP.cx, ry: MAP.y + 760 });
    HW(b, W(b, 'raw', 0.3, 0.6) + 0.02, MAP.cx, MAP.y + 740, 'a raw pointer as the answer = your bug', { size: 40, a: 'middle', bold: true }, 'hlPink');
    T(b, W(b, 'cleanup', 0.6, 0.9), MAP.cx, MAP.y + 820, 'an object as the answer = its destructor cleans up', { size: 34, a: 'middle', c: 'mark' }); }

  { const B = board('replay', 0, 7); const b1 = 'p-replay', b2 = 'p-checklist'; shot(b1, B);
    T(b1, 0.03, B.x + 380, B.y + 80, 'raw pointers', { size: 48, font: 'title', a: 'middle', c: 'error' }); T(b1, W(b1, 'unique', 0.2, 0.4), B.x + 1180, B.y + 80, 'unique_ptr + move', { size: 48, font: 'title', a: 'middle', c: 'value' });
    D(b1, 0.05, 0.4, line(B.x + 780, B.y + 40, B.x + 780, B.y + 480, 'quiet', 2), { sfx: null });
    const H1 = BOX(b1, 0.06, { x: B.x + 420, y: B.y + 200, w: 150, h: 100, role: 'beta', val: 5 });
    ARROW(b1, 0.08, B.x + 160, B.y + 190, H1.x - 6, H1.cy - 15, 'gate', -20); ARROW(b1, 0.1, B.x + 160, B.y + 330, H1.x - 6, H1.cy + 15, 'gate', 20);
    T(b1, 0.08, B.x + 120, B.y + 200, 'p', { size: 40, c: 'gate', bold: true }); T(b1, 0.1, B.x + 120, B.y + 340, 'q', { size: 40, c: 'gate', bold: true });
    STAMP(b1, W(b1, 'deletes', 0.1, 0.3), B.x + 300, B.y + 440, 'crash');
    const H2 = BOX(b1, W(b1, 'unique', 0.2, 0.45), { x: B.x + 1250, y: B.y + 200, w: 150, h: 100, role: 'beta', val: 5 });
    T(b1, W(b1, 'compile', 0.3, 0.5), B.x + 900, B.y + 200, 'copy: does not compile', { size: 30, c: 'error' });
    const fh = W(b1, 'handed', 0.5, 0.7); T(b1, fh, B.x + 900, B.y + 340, 'q', { size: 40, c: 'gate', bold: true }); ARROW(b1, fh + 0.01, B.x + 940, B.y + 330, H2.x - 6, H2.cy, 'gate', 20); CROWN(b1, fh + 0.03, B.x + 912, B.y + 290, 0.9);
    T(b1, W(b1, 'exactly', 0.65, 0.9), B.x + 1180, B.y + 440, 'one destructor, one delete', { size: 32, c: 'value', a: 'middle', bold: true });
    T(b2, 0.03, B.x + 80, B.y + 560, 'interview checklist', { size: 46, font: 'title', c: 'mark' });
    [['who owns each heap object?', 'owns'], ['anything read after a move?', 'read'], ['destructor => handles copies too?', 'handle'], ['move constructors noexcept?', 'noexcept|except']].forEach(([s, w], k) => { const f = W(b2, w, 0.15 + k * 0.17, 0.25 + k * 0.18);
      D(b2, f, 0.2, rect(B.x + 80 + (k % 2) * 760, B.y + 610 + Math.floor(k / 2) * 110, 40, 40, 'ink', 2.4)); T(b2, f + 0.01, B.x + 140 + (k % 2) * 760, B.y + 642 + Math.floor(k / 2) * 110, s, { size: 34 }); }); }

  { const b = 'p-answer'; shot(b, MAP, 0);
    HW(b, W(b, 'whole', 0.4, 0.7), MAP.cx, MAP.y + 880, 'the whole machine model', { size: 46, a: 'middle', bold: true, font: 'title' }, 'hlMint'); }

  { const B = board('next', 1, 7); const b = 'p-teaser'; shot(b, B);
    T(b, 0.03, B.cx, B.y + 110, 'next time: make it fast', { size: 64, font: 'title', a: 'middle', c: 'mark' });
    const gx = B.x + 300, gy = B.y + 220, cs = 70;
    for (let r = 0; r < 6; r++) for (let q = 0; q < 6; q++) D(b, 0.08 + (r * 6 + q) * 0.003, 0.05, rect(gx + q * cs, gy + r * cs, cs, cs, 'quiet', 1.4), { sfx: null });
    D(b, W(b, 'order', 0.2, 0.4), 0.6, path(`M ${gx + 35} ${gy + 35} H ${gx + 385} M ${gx + 35} ${gy + 105} H ${gx + 385} M ${gx + 35} ${gy + 175} H ${gx + 385}`, 'value', 4));
    D(b, W(b, 'walk', 0.3, 0.5), 0.6, path(`M ${gx + 35} ${gy + 35} V ${gy + 385} M ${gx + 105} ${gy + 35} V ${gy + 385} M ${gx + 175} ${gy + 35} V ${gy + 385}`, 'error', 4));
    T(b, W(b, 'ten', 0.5, 0.7), B.x + 1100, B.y + 400, '10x', { size: 160, font: 'title', a: 'middle', c: 'error' });
    T(b, W(b, 'see', 0.72, 0.95), B.x + 1100, B.y + 560, 'see you there', { size: 44, a: 'middle', c: 'mark' }); }
};
