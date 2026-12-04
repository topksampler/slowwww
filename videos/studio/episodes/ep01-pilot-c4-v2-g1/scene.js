// Pilot v2: Gated DeltaNet c4 'Erase, then write'. Built on the layout system (layouts.js parts 1 and 2).
// Map (world units). One frame per idea; the camera travels between them (camera.json + camAt keys below).
//   cold     negativeSpace  (0,0)        1280x720   close   cold open: the meeting moved from 3 to 5, a smudge
//   title    heroSymbol     (1500,0)     1600x900   page    "Gated DeltaNet" title card + the promise
//   map      overviewMap    (3300,0)     1760x990   wide    three stops: memory, fix, forgetting (returns at the end)
//   recap    beforeAfter    (0,1200)     1600x900   page    the page S -> just add -> smudge [3,3]
//   fold     foldOut   (H)  (1800,1200)  1600x900   close->page  the delta rule = predict / compare / correct
//   beta     heroSymbol     (3600,1200)  1280x720   close   one huge beta (flipped)
//   quiz     questionCard   (3600,2050)  1280x720   close   beta = 0?  the blank fills with the answer
//   bloom    bloom     (H)  (0,2400)     1760x990   wide    the equation grows from the delta seed, piece by piece
//   inner    zoomThrough (H) + equationBanner: a 2000x1125 worked page shrunk into the S_{t-1} glyph of the bloomed rule
//   wall     wallSpotlight (H) (2000,3600) 1600x900 page    hundreds of memories; only the mistake is lit
//   twist    thirds         (3800,3600)  1280x720   close   one gradient step; learns as it reads
// Colour roles (one meaning each): key = k (blue), value = v and read-outs (green), beta = beta (ochre), error = errors / erased (red),
//   ink = S, the delta symbol and structure, quiet = pencil notes, edge = axes, mark = the teacher's pen (circles, pointers, margin notes),
//   hlYellow / hlPink / hlMint = highlighter stripes (yellow predict / read / names, pink compare / erase, mint correct / write).
// Handles (same words as the voice): the page (S), the eraser (I - beta k k^T), the pen (+ beta v k^T), the guess (S k), the smudge ([3,3]).
window.SCENE = () => {
  const NS = 'http://www.w3.org/2000/svg', CAM = document.getElementById('cam');
  const RC = rough.svg(document.getElementById('s'));
  const HAND = 'Kalam, "WenQuanYi Zen Hei"';
  window.MISSES = [];

  // ---------- timing by spoken word (Whisper words from timing.json) ----------
  const norm = s => s.toLowerCase().replace(/[^a-z0-9]/g, '');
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

  // =====================================================================
  // 1. COLD OPEN (negativeSpace, close): two sticky notes, then a smudge
  // =====================================================================
  { const s = L.region('cold', L.negativeSpace({ x: 0, y: 0 }, { w: 1280, h: 720 })), R_ = s.reveal, O = s.object;
    const b = 'i-cold', f3 = W(b, 'three', 0, 0.2), f5 = W(b, 'five', 0, 0.55), fq = W(b, 'meeting', f5, 0.85);
    const n1 = { x: R_.x + 30, y: R_.y + 20, w: 340, h: 150 }, n2 = { x: R_.x + 210, y: R_.y + 175, w: 340, h: 150 };
    D(b, f3 - 0.04, 0.35, paper(n1.x, n1.y, n1.w, n1.h, 'quiet', 1.6, 'hlYellow'), { rot: -4, rx: n1.x + n1.w / 2, ry: n1.y + n1.h / 2 });
    T(b, f3, n1.x + 34, n1.y + 95, 'meeting: 3:00', { size: 50, bold: true, rot: -4 });
    D(b, f5 - 0.03, 0.3, paper(n2.x, n2.y, n2.w, n2.h, 'quiet', 1.6, 'hlPink'), { rot: 3, rx: n2.x + n2.w / 2, ry: n2.y + n2.h / 2, anim: L.anim({ x: 260, y: -40, r: 8 }, [{ b, f: f5 - 0.03, d: 0.45, x: 0, y: 0, r: 0 }], n2.x + n2.w / 2, n2.y + n2.h / 2) });
    T(b, f5 + 0.01, n2.x + 34, n2.y + 95, 'moved: 5:00', { size: 50, bold: true, rot: 3 });
    T(b, fq, R_.right - 40, R_.y + 130, '?', { c: 'mark', size: 150, bold: true, rot: 8 });
    const b2 = 'i-smudge', ff = W(b2, 'friend', 0, 0.1), fs = W(b2, 'simplest', 0, 0.3), fm = W(b2, 'smudge', fs, 0.85);
    T(b2, ff + 0.02, R_.x + 30, R_.bottom + 50, 'a friend: 5:00', { size: 40, bold: true });
    D(b2, ff + 0.08, 0.3, tick(R_.x + 330, R_.bottom + 34, 1.3));
    T(b2, fs, O.cx, s.label.y + 40, 'simple AI memory', { c: 'quiet', size: 32, a: 'middle' });
    D(b2, fs + 0.1, 0.5, blob(O.cx, O.cy, 230, 170, 'quiet', 'hachure'), { sfx: null });
    T(b2, fs + 0.14, O.cx - 50, O.cy + 45, '3', { c: 'ink', size: 130 });
    D(b2, fs + 0.2, 0.5, five(O.cx - 20, O.cy - 52, 1.05, 'ink'), { sfx: null });
    T(b2, fm + 0.02, O.x - 10, O.cy - 30, 'a smudge', { c: 'mark', size: 44, bold: true, a: 'end', rot: -4 }); }

  // =====================================================================
  // 2. TITLE CARD (heroSymbol) and the promise
  // =====================================================================
  { const s = L.region('title', L.heroSymbol({ x: 1500, y: 0 }, { w: 1600, h: 900 })), g = s.glyph, t = s.type;
    const b = 'i-name', fd = W(b, 'deltanet', 0, 0.3), fm = W(b, 'memory', fd, 0.6);
    D(b, 0.02, 0.6, blob(g.cx, g.cy + 40, 560, 560, 'hlYellow'), { sfx: null, anim: L.grow(b, 0.02, 0.7, g.cx, g.cy + 40, 0.2) });
    T(b, 0.04, g.cx, g.baseline - 40, 'Δ', { size: 600, a: 'middle', d: 0.8 });
    T(b, fd - 0.06, s.tag.x, s.tag.bottom - 18, 'Gated DeltaNet', { font: 'title', size: 104, maxW: s.tag.w + 40, d: 0.9 });
    T(b, fd + 0.04, s.tag.x + 4, s.sub.y + 22, 'Yang, Kautz, Hatamizadeh · ICLR 2025', { c: 'quiet', size: 30, sfx: null });
    T(b, fm, s.tag.x + 4, s.sub.bottom + 20, 'a memory that can change its mind', { size: t.body.size });
    const b2 = 'i-promise', fo = W(b2, 'forget', 0, 0.45), fr = W(b2, 'remember', fo, 0.85);
    T(b2, fo, s.scribble.x, s.scribble.y + 70, 'forget on purpose,', { c: 'mark', size: 50, bold: true, rot: -4 });
    T(b2, fr - 0.04, s.scribble.x + 60, s.scribble.y + 150, 'remember better', { c: 'mark', size: 50, bold: true, rot: -4 });
    UNDER(b2, fr + 0.06, s.scribble.x + 60, s.scribble.x + 60 + measure('remember better', 50), s.scribble.y + 160, 'mark', 0.5); }

  // =====================================================================
  // 3. THE MAP (overviewMap, wide): three stops
  // =====================================================================
  const MAP = L.region('map', L.overviewMap({ x: 3300, y: 0 }, { w: 1760, h: 990 }));
  const Z = [MAP.zones[1], MAP.zones[2], MAP.zones[3]];
  { const s = MAP, t = s.type, b = 'i-map';
    const fT = W(b, 'stops', 0, 0.2), fz = [W(b, 'memory', fT, 0.45), W(b, 'fix', fT, 0.65), W(b, 'forgetting', fT, 0.85)];
    T(b, Math.max(0.01, fT - 0.08), s.title.x, s.title.y + 70, 'three stops', { font: 'title', size: t.title.size });
    D(b, fT, 1.4, dpath(`M ${Z[0].cx} ${Z[0].cy} Q ${Z[0].cx + 40} ${Z[1].cy - 40} ${Z[1].cx} ${Z[1].cy} Q ${Z[2].cx - 60} ${Z[1].cy + 60} ${Z[2].cx} ${Z[2].cy}`, 'quiet', 3), { sfx: null });
    const names = ['the memory', 'the fix', 'the forgetting'], hl = ['hlYellow', 'hlPink', 'hlMint'];
    Z.forEach((z, k) => { const f = fz[k] - 0.03;
      D(b, f, 0.4, blob(z.cx, z.cy, 330, 210, hl[k]), { sfx: 'sketch', anim: L.grow(b, f, 0.5, z.cx, z.cy, 0.3) });
      T(b, f + 0.01, z.cx, z.cy + 8, '' + (k + 1), { font: 'title', size: 96, a: 'middle', d: 0.4, sfx: null });
      T(b, f + 0.03, z.cx, z.cy + 72, names[k], { size: 42, bold: true, a: 'middle', d: 0.5 }); });
    const b2 = 'i-here', fh = W(b2, 'two|2', 0, 0.45), gone = L.fadeAt('o-next', 0.25, 0, 0.5);
    pin(b2, fh, Z[1].pin.x, Z[1].pin.y + 6, { kfade: gone });
    T(b2, fh + 0.06, Z[1].pin.x + 40, Z[1].pin.y + 34, 'we are here', { c: 'mark', size: 44, bold: true, rot: -3, kfade: gone });
    // the end: tick stop two, the pin moves on to stop three
    const b3 = 'o-next', ft = W(b3, 'fix', 0, 0.2), fn = W(b3, 'next', 0, 0.4);
    D(b3, ft, 0.4, tick(Z[1].cx + 150, Z[1].cy - 50, 2.2));
    pin(b3, fn, Z[2].pin.x, Z[2].pin.y + 6);
    T(b3, fn + 0.05, Z[2].pin.x + 40, Z[2].pin.y + 34, 'next', { c: 'mark', size: 48, bold: true, rot: -3 }); }

  // =====================================================================
  // 4. RECAP + PROBLEM (beforeAfter): the page, just add, a smudge
  // =====================================================================
  { const s = L.region('recap', L.beforeAfter({ x: 0, y: 1200 }, { w: 1600, h: 900 })), t = s.type;
    const b = 'r-page', fp = W(b, 'page', 0, 0.35), fk1 = W(b, 'key', fp, 0.55), fc = W(b, 'column', fk1, 0.75), fk2 = W(b, 'key', fc, 0.85);
    T(b, 0.03, s.headBefore.x, s.headBefore.y + 50, 'the page S', { font: 'title', size: 64 });
    const cell = 140, mx = s.before.x + 110, my = s.before.y + 70;
    const m = MAT(b, fp, 0.12, { x: mx, y: my, M: [[3, 1], [1, 4]], cell, size: 60, hatchFn: (i, j) => j === 0 ? ['value'] : ['key'] });
    T(b, fk1, m.cellX(0), my - 22, 'k1', { c: 'key', size: 40, bold: true, a: 'middle' });
    CIRC(b, fc, m.cellX(0), m.cy, cell * 0.85, cell * 2.25, 'mark', 0.5);
    T(b, fk2, m.cellX(1), my - 22, 'k2', { c: 'key', size: 40, bold: true, a: 'middle' });
    const b2 = 'p-puzzle', fw = W(b2, 'changes', 0, 0.25), fx = W(b2, 'fix', fw, 0.85);
    const cd = { x: s.arrowLabel.x + 6, y: s.arrowLabel.y - 40, w: 300, h: 120 }, slide = L.anim({ x: 700, r: 10 }, [{ b: b2, f: fw, d: 0.9, x: 0, r: 0 }], cd.x + cd.w / 2, cd.y + cd.h / 2);
    D(b2, fw, 0.3, paper(cd.x, cd.y, cd.w, cd.h, 'ink', 2), { rot: -3, rx: cd.x + cd.w / 2, ry: cd.y + cd.h / 2, anim: slide });
    T(b2, fw + 0.01, cd.x + 24, cd.y + 50, 'k1 now means', { c: 'key', size: 34, bold: true, rot: -3, anim: slide, sfx: null });
    T(b2, fw + 0.01, cd.x + 24, cd.y + 98, '[0, 2]', { c: 'value', size: 44, bold: true, rot: -3, anim: slide, sfx: null });
    T(b2, fx, s.after.cx, s.after.y + 260, '?', { c: 'mark', size: 220, bold: true, rot: 8, a: 'middle', kfade: L.fadeAt('p-blur', 0.03, 0, 0.4) });
    const b3 = 'p-blur', fa = W(b3, 'add', 0, 0.2), fr = W(b3, 'read', fa, 0.4), fs = W(b3, 'smudge', fr, 0.85);
    D(b3, fa, 0.6, arrowHead(s.arrow.x1, s.arrow.y1 + 40, s.arrow.x2, s.arrow.y2 + 40, 'ink', 3));
    T(b3, fa + 0.03, s.arrow.x1 + 10, s.arrow.y1 + 110, 'just add', { size: 42, bold: true, rot: -2 });
    const vx = s.after.x + 30, vy = s.after.y + 290;
    T(b3, fr, vx, vy, '[3, 3]', { c: 'quiet', size: 130, bold: true });
    D(b3, fr + 0.06, 0.6, hatch(vx - 10, vy - 110, measure('[3, 3]', 130) + 20, 120, 'quiet', 6, 25, 1.6), { sfx: null });
    D(b3, Math.min(fs - 0.1, fr + 0.2), 0.4, cross(vx + measure('[3, 3]', 130) + 50, vy - 50, 1.6));
    T(b3, fs, vx + 20, vy + 110, 'a smudge', { c: 'mark', size: 54, bold: true, rot: -4 });
    EQ(b3, fr + 0.04, 0.12, { x: s.caption.x, y: s.caption.y + 50, size: 44, runs: [['[3, 1]', 'value'], [' + ', 'ink'], ['[0, 2]', 'value'], [' = ', 'ink'], ['[3, 3]', 'quiet']] }); }

  // =====================================================================
  // 5. THE FIX (foldOut): the delta rule is three moves
  // =====================================================================
  { const s = L.region('fold', L.foldOut({ x: 1800, y: 1200 }, { w: 1600, h: 900 })), t = s.type, P = s.panels;
    const b = 'f-card', fx = W(b, 'fix', 0, 0.3), fd = W(b, 'delta', fx, 0.55), f3 = W(b, 'three|moves|removes', fd, 0.85);
    const p0 = P[0];
    D(b, fx, 0.5, paper(p0.x, p0.y, p0.w, p0.h, 'ink', 2.6, 'hlYellow'));
    T(b, fx + 0.03, p0.cx, p0.cy + 50, 'Δ', { size: 220, a: 'middle', d: 0.5 });
    T(b, fd, p0.cx, p0.bottom - 34, 'the delta rule', { size: t.body.size + 4, a: 'middle', bold: true });
    T(b, f3 - 0.02, p0.right - 30, p0.y + 70, '3 moves', { c: 'mark', size: 44, bold: true, a: 'end', rot: -5 });
    const heads = [null, 'predict', 'compare', 'correct'], hls = [null, 'hlYellow', 'hlPink', 'hlMint'], beats = [null, 'f-predict', 'f-compare', 'f-correct'];
    const fo = k => W(beats[k], heads[k], 0, 0.05, -0.02);
    for (let k = 1; k < 4; k++) { const p = P[k], bb = beats[k], f = fo(k);
      D(bb, f, 0.5, paper(p.x, p.y, p.w, p.h, 'ink', 2.6), { sfx: 'sketch', anim: s.open(k, bb, f, 0.7) });
      HW(bb, f + SEC(bb, 0.6), p.x + 40, p.y + 80, heads[k], { size: t.heading.size, bold: true }, hls[k]); }
    D('f-predict', fo(1), 0.4, dline(P[1].x, P[1].y + 10, P[1].x, P[1].bottom - 10, 'quiet', 1.6), { sfx: null });
    D('f-compare', fo(2), 0.4, dline(P[2].x + 10, P[2].y, P[2].right - 10, P[2].y, 'quiet', 1.6), { sfx: null });
    D('f-correct', fo(3), 0.4, dline(P[3].x + 10, P[3].y, P[3].right - 10, P[3].y, 'quiet', 1.6), { sfx: null });
    // predict
    { const b = 'f-predict', p = P[1], fr = W(b, 'reads', 0, 0.6), fg = W(b, 'guess', fr, 0.85);
      const e = EQ(b, fr - 0.04, 0.1, { x: p.x + 40, y: p.y + 210, size: 62, runs: [['S', 'ink'], [' k', 'key'], sub('1', 'key'), [' = ', 'ink'], ['[3, 1]', 'value', null, 'v']] });
      T(b, W(b, 'ask', 0, 0.35), p.x + 40, p.y + 300, 'read before you write', { c: 'quiet', size: 32 });
      const v = e.ids.v; CIRC(b, fg - 0.02, v.cx, v.y + 38, v.w + 40, 86);
      T(b, fg + 0.02, v.right + 36, p.y + 200, 'the guess', { c: 'mark', size: 42, bold: true, rot: -4 }); }
    // compare: a tiny plot
    { const b = 'f-compare', p = P[2], fw = W(b, 'wanted', 0, 0.35), fa = W(b, 'arrow', fw, 0.55), fe = W(b, 'error', fa, 0.85);
      const O = { x: p.x + 380, y: p.bottom - 46 }, U = 70, Pp = (a, c) => [O.x + a * U, O.y - c * U], g = Pp(3, 1), w = Pp(0, 2);
      D(b, 0.03, 0.4, line(O.x - 20, O.y, O.x + 260, O.y, 'edge', 1.6), { sfx: null }); D(b, 0.04, 0.4, line(O.x, O.y + 14, O.x, O.y - 190, 'edge', 1.6), { sfx: null });
      D(b, 0.06, 0.3, ring(...g, 24, 'value', 2.4, true)); T(b, 0.07, g[0] + 22, g[1] + 44, 'guess', { c: 'value', size: 30 });
      D(b, fw, 0.3, dot(...w, 22, 'value')); T(b, fw + 0.02, w[0] - 22, w[1] + 10, 'wanted', { c: 'value', size: 30, a: 'end' });
      D(b, fa, 0.7, arrowHead(g[0] - 12, g[1] - 4, w[0] + 14, w[1] + 5, 'error', 3.6));
      T(b, fe, (g[0] + w[0]) / 2 - 10, (g[1] + w[1]) / 2 + 62, 'error [−3, 1]', { c: 'error', size: 32, bold: true, a: 'middle' });
      EQ(b, fw + 0.04, 0.06, { x: p.x + 40, y: p.y + 180, size: 44, runs: [['v', 'value'], [' − ', 'ink'], ['S', 'ink'], [' k', 'key']] }); }
    // correct: step = beta x error, and the dial
    { const b = 'f-correct', p = P[3], fs = W(b, 'step', 0, 0.35), fd = W(b, 'dial', fs, 0.75);
      EQ(b, fs, 0.12, { x: p.x + 40, y: p.y + 210, size: 54, runs: [['step', 'ink'], [' = ', 'ink'], ['β', 'beta'], [' × ', 'ink'], ['error', 'error']] });
      DIAL(b, fd, { cx: p.right - 140, cy: p.bottom - 90, r: 72, role: 'beta', label: 'β', labelSize: 48 }); } }

  // =====================================================================
  // 6. ONE HUGE BETA (heroSymbol, flipped, close)
  // =====================================================================
  { const s = L.region('beta', L.heroSymbol({ x: 3600, y: 1200 }, { w: 1280, h: 720 }, { flip: true })), g = s.glyph, t = s.type;
    const b = 'b-hero', fz = W(b, 'zero|0', 0, 0.2), fh = W(b, 'hard', fz, 0.6), fp = W(b, 'pen', fh, 0.85);
    T(b, 0.0, g.cx, g.baseline - 20, 'β', { c: 'beta', size: 560, a: 'middle', d: 0.9 });
    HW(b, fz, s.tag.right, s.tag.y + 70, '0 to 1', { size: 72, bold: true, a: 'end' }, 'hlMint');
    T(b, fz + 0.1, s.tag.right, s.sub.y + 40, 'the writing strength', { c: 'quiet', size: 34, a: 'end' });
    T(b, fh, s.scribble.right, s.scribble.y + 40, 'how hard you', { c: 'mark', size: 46, bold: true, a: 'end', rot: -3 });
    T(b, fp - 0.05, s.scribble.right, s.scribble.y + 100, 'press the pen', { c: 'mark', size: 46, bold: true, a: 'end', rot: -3 });
    POINT(b, fp + 0.04, s.scribble.right + 20, s.scribble.y + 60, g.x + 30, g.y + g.h * 0.55, -50, 'mark', 0.5); }

  // =====================================================================
  // 7. QUESTION CARD: beta = 0 ?
  // =====================================================================
  { const s = L.region('quiz', L.questionCard({ x: 3600, y: 2050 }, { w: 1280, h: 720 })), c = s.card, bl = s.blank;
    const b = 'b-question', fo = W(b, 'one', 0, 0.15), fb = W(b, 'beta', fo, 0.65), fz = W(b, 'zero|0', fb, 0.8);
    const rot = { rot: -2, rx: c.cx, ry: c.cy };
    D(b, fo - 0.05, 0.4, paper(c.x + 10, c.y + 12, c.w, c.h, 'quiet', 1, 'edge'), { sfx: null, ...rot });
    D(b, fo - 0.04, 0.4, paper(c.x, c.y, c.w, c.h, 'ink', 2.2), rot);
    T(b, fo, c.x + 40, c.y + 66, 'your turn', { c: 'quiet', size: 34, rot: -2 });
    HW(b, fb, c.x + 46, c.y + 210, 'β = 0', { c: 'beta', size: 110, bold: true, rot: -2 }, 'hlMint');
    T(b, fz, c.x + 46, c.y + 310, 'what happens?', { size: 50, bold: true, rot: -2 });
    D(b, fz + 0.02, 0.5, drect(bl.x, bl.y, bl.w, bl.h, 'quiet', 2), { sfx: null });
    T(b, fz + 0.04, bl.cx, bl.cy + 60, '?', { c: 'edge', size: 180, a: 'middle', kfade: L.fadeAt('b-answer', 0.0, 0, 0.3) });
    T(b, fz + 0.06, s.prompt.x, s.prompt.y + 40, 'pause, and guess', { c: 'quiet', size: 34 });
    // the answer fills the blank
    const a = 'b-answer', fn = W(a, 'nothing', 0, 0.03), f1 = W(a, 'one|1', 0.25, 0.45), fh = W(a, 'half', f1 + 0.05, 0.75);
    const O = { x: bl.x + 70, y: bl.bottom - 70 }, U = 92, Pp = (x, y) => [O.x + x * U, O.y - y * U], gs = Pp(3, 1), wn = Pp(0, 2), md = Pp(1.5, 1.5);
    D(a, 0.01, 0.4, line(O.x - 20, O.y, O.x + 300, O.y, 'edge', 1.6), { sfx: null }); D(a, 0.015, 0.4, line(O.x, O.y + 14, O.x, O.y - 230, 'edge', 1.6), { sfx: null });
    D(a, 0.02, 0.5, dline(gs[0], gs[1], wn[0], wn[1], 'error', 2.6), { sfx: null });
    D(a, 0.02, 0.3, ring(...gs, 26, 'value', 2.4, true)); T(a, 0.03, gs[0], gs[1] + 52, 'guess', { c: 'value', size: 30, a: 'middle', sfx: null });
    D(a, 0.025, 0.3, dot(...wn, 22, 'value')); T(a, 0.035, wn[0] + 4, wn[1] - 30, 'wanted', { c: 'value', size: 30, a: 'middle', sfx: null });
    D(a, fn, 0.4, dot(...gs, 22, 'beta')); T(a, fn + 0.02, gs[0] + 28, gs[1] - 16, '0', { c: 'beta', size: 40, bold: true });
    D(a, f1, 0.4, dot(...wn, 30, 'beta')); T(a, f1 + 0.02, wn[0] + 30, wn[1] + 8, '1', { c: 'beta', size: 40, bold: true });
    D(a, fh, 0.4, dot(...md, 24, 'beta')); T(a, fh + 0.02, md[0] + 16, md[1] - 20, '½', { c: 'beta', size: 40, bold: true });
    T(a, fh + 0.05, bl.cx, s.hint.y + 44, '½ lands on [1.5, 1.5]', { c: 'beta', size: 36, bold: true, a: 'middle' }); }

  // =====================================================================
  // 8. THE EQUATION GROWS FROM THE DELTA (bloom, wide): one petal per piece, then they join
  // =====================================================================
  const BL = L.region('bloom', L.bloom({ x: 0, y: 2400 }, { w: 1760, h: 990 }, { petals: [[0.52, 0.22], [0.76, 0.46], [0.54, 0.74]] }));
  const ES = 78, gat = 'e-name', fG = 0.03;
  const piece = [
    [['S', 'ink', null, 'St'], sub('t'), [' = ', 'ink'], ['S', 'ink', null, 'S1'], sub('t-1', 'ink', 'S1s')],
    [['(', 'ink'], ['I', 'ink', null, null, { font: 'title' }], [' − ', 'ink'], ['β', 'beta'], sub('t', 'beta'), [' k', 'key', null, 'kk'], sub('t', 'key'), [' k', 'key'], kT('key'), [')', 'ink', null, 'p1']],
    [['+ ', 'ink'], ['β', 'beta'], sub('t', 'beta'), [' v', 'value'], sub('t', 'value'), [' k', 'key'], kT('key')]];
  const pw = piece.map(r => eqW(r, ES)), rowX = L.rowLayout(BL.row, pw, 18), rowY = BL.row.cy + ES * 0.35;
  const fly = k => L.flyFrom(gat, fG + k * 0.03, 1.1, { x: BL.petals[k].cx, y: BL.petals[k].cy }, { x: rowX[k] + pw[k] / 2, y: BL.row.cy });
  const gone = L.fadeAt(gat, fG, 0, 0.4);
  const G = {};
  { const sd = BL.seed, b = 'e-slow', fp = W(b, 'paper', 0, 0.3);
    D(b, 0.02, 0.5, blob(sd.cx, sd.cy, sd.w * 1.15, sd.w * 1.15, 'hlPink', 'hachure'), { sfx: null, kfade: gone });
    T(b, 0.04, sd.cx, sd.cy + 80, 'Δ', { size: 240, a: 'middle', d: 0.6, anim: L.flyTo(gat, fG + 0.08, 1.1, { x: sd.cx, y: sd.cy }, { x: BL.caption.x + 40, y: BL.caption.cy - 14 }, 0.3) });
    T(b, fp, BL._frame.x + 90, BL._frame.y + 90, 'delta rule, paper §2.2', { c: 'quiet', size: 32, sfx: null });
    T(b, W(b, 'slowly', fp, 0.85), BL._frame.x + 90, BL._frame.y + 150, "let's go slowly", { c: 'mark', size: 40, bold: true, rot: -3, kfade: L.fadeAt('e-old', 0.05, 0, 0.4) }); }
  // a stem and a bud for petal k at (b, f)
  const bud = (k, b, f) => { const sd = BL.seed, p = BL.petals[k];
    D(b, f, 0.6, path(`M ${sd.cx + 90} ${sd.cy + (k - 1) * 40} Q ${(sd.cx + p.stem.x) / 2} ${p.cy + (k === 0 ? 70 : k === 2 ? -70 : 0)} ${p.stem.x - 20} ${p.cy}`, 'value', 2.6), { sfx: 'sketch', kfade: gone });
    D(b, f + 0.02, 0.3, ring(p.stem.x - 20, p.cy, 24, 'value', 2.4), { sfx: null, kfade: gone }); };
  // petal 0: S_t = S_{t-1}
  { const b = 'e-old', fn = W(b, 'new', 0, 0.08), fo = W(b, 'old', fn + 0.1, 0.5), p = BL.petals[0];
    bud(0, b, 0.0);
    const tm = [fn + 0.05, fn + 0.08, fn + 0.11, fo + 0.05, fo + 0.08];
    const covered = L.fadeAt('n-dive', W('n-dive', 'open', 0, 0.12) + 0.06 + SEC('n-dive', 0.5), 0, 0.3);   // hidden under the inner page once we dive into it
    const e = EQ(b, 0, 0, { x: rowX[0], y: rowY, size: ES, runs: piece[0].map((r, i) => [r[0], r[1], r[2], r[3], { ...(r[4] || {}), f: tm[i], kfade: i >= 3 ? covered : undefined }]), anim: fly(0) });
    Object.assign(G, e.ids);
    T(b, fo + 0.08, p.cx, p.cy + 90, 'the old page', { c: 'quiet', size: 38, a: 'middle', kfade: gone });
    UNDER(b, fo + 0.06, p.cx - pw[0] / 2 + (G.S1.x - rowX[0]), p.cx - pw[0] / 2 + pw[0], p.cy + 40, 'mark', 0.5, { kfade: gone }); }
  // petal 1: k k^T, then the eraser around it
  { const p = BL.petals[1], b = 'e-kk', fk = W(b, 'times', 0, 0.12, -0.04), fd = W(b, 'direction', fk, 0.75);
    const b2 = 'e-eraser', fb = W(b2, 'beta', 0, 0.05), fi = W(b2, 'identity', fb, 0.35), fe = W(b2, 'eraser', fi, 0.62), fn = W(b2, 'nowhere', fe, 0.85);
    bud(1, b, 0.0);
    const when = [[b2, fi], [b2, fi + 0.03], [b2, fi + 0.02], [b2, fb], [b2, fb + 0.02], [b, fk], [b, fk + 0.02], [b, fk + 0.05], [b, fk + 0.07], [b2, fi + 0.06]];
    const off = p.cx - (rowX[1] + pw[1] / 2);
    HL(b2, fe - 0.04, rowX[1] - 6, rowY - ES * 0.62, pw[1] + 12, ES * 0.62, 'hlPink', 0.6, { anim: fly(1) });
    const e = EQ(b, 0, 0, { x: rowX[1], y: rowY, size: ES, runs: piece[1].map((r, i) => [r[0], r[1], r[2], r[3], { ...(r[4] || {}), b: when[i][0], f: when[i][1] }]), anim: fly(1) });
    Object.assign(G, e.ids);
    const kx1 = e.ids.kk.x + off, kx2 = e.ids.p1.x + off;
    CIRC(b, fk + 0.1, (kx1 + kx2) / 2, p.cy - 18, kx2 - kx1 + 40, ES * 1.35, 'mark', 0.5, { kfade: L.fadeAt(b2, 0.02, 0, 0.4) });
    T(b, fd, p.cx, p.cy + 90, "the key's direction", { c: 'key', size: 38, a: 'middle', kfade: L.fadeAt(b2, fe - 0.06, 0, 0.3) });
    T(b2, fe, p.cx, p.cy + 92, 'the eraser', { c: 'mark', size: 46, bold: true, a: 'middle', kfade: gone });
    T(b2, fn, p.cx, p.cy + 142, 'wipes along k only', { c: 'key', size: 34, a: 'middle', kfade: gone }); }
  // petal 2: the pen
  { const p = BL.petals[2], b = 'e-pen', fp = W(b, 'pen', 0, 0.12), fv = W(b, 'value', fp, 0.6), fs = W(b, 'same', fv, 0.8);
    bud(2, b, 0.0);
    HL(b, fv - 0.06, rowX[2] - 6, rowY - ES * 0.62, pw[2] + 12, ES * 0.62, 'hlMint', 0.6, { anim: fly(2) });
    EQ(b, fp + 0.06, 0.18, { x: rowX[2], y: rowY, size: ES, runs: piece[2], anim: fly(2) });
    T(b, fp + 0.02, p.cx, p.cy + 92, 'the pen', { c: 'mark', size: 46, bold: true, a: 'middle', kfade: gone });
    T(b, fs, p.cx, p.cy + 142, 'new value, same key', { c: 'value', size: 34, a: 'middle', kfade: gone }); }
  // the pieces join into one line: erase, then write
  { const b = gat, fe = W(b, 'erase', 0, 0.05), fw = W(b, 'write', fe, 0.3), fd = W(b, 'delta', fw, 0.7), land = fG + 0.1 + SEC(b, 1.2);
    const x0 = rowX[0] - 30, x1 = rowX[2] + pw[2] + 30, fb = Math.max(land, fw);
    D(b, fb, 0.7, rect(x0, BL.row.cy - ES * 0.95, x1 - x0, ES * 1.75, 'ink', 3));
    const ly = BL.row.cy + ES * 1.55;
    T(b, fb + 0.04, G.S1.x + 20, ly, 'old page', { c: 'quiet', size: 36, a: 'middle' });
    T(b, fb + 0.07, rowX[1] + pw[1] / 2, ly, 'eraser', { c: 'error', size: 40, bold: true, a: 'middle' });
    T(b, fb + 0.1, rowX[2] + pw[2] / 2, ly, 'pen', { c: 'value', size: 40, bold: true, a: 'middle' });
    T(b, Math.min(0.85, Math.max(land + 0.1, fd - 0.05)), x1 - 10, BL.row.cy - ES * 1.4, 'erase, then write', { c: 'mark', size: 54, bold: true, a: 'end', rot: -3 });
    T(b, Math.min(0.88, Math.max(land + 0.14, fd)), BL.caption.x + 110, BL.caption.y + 52, 'the delta rule', { size: 48, bold: true }); }

  // =====================================================================
  // 9. DIVE INTO THE OLD PAGE (zoomThrough): a worked page lives inside S_{t-1}
  // =====================================================================
  { const b = 'n-dive', fo = W(b, 'open', 0, 0.12), fn = W(b, 'numbers', fo, 0.5), fk = W(b, 'key', fn, 0.7);
    const gx1 = G.S1.x - 8, gx2 = G.S1s.right + 8, cw = gx2 - gx1, ch = cw * 0.5625, ccx = (gx1 + gx2) / 2, ccy = BL.row.cy - 4;
    CIRC(b, fo, ccx, ccy, cw + 50, ES * 1.4, 'mark', 0.4);
    const Q = { x: 7000, y: 0, w: 2000, h: 1125 }, z = L.zoomThrough({ x: ccx - cw / 2, y: ccy - ch / 2, w: cw, h: ch }, Q, 0.97);
    const fD = fo + 0.06, fA = Math.min(0.9, fD + SEC(b, 2.4));
    region('inner', Q);
    group('inner', z.anim); inGroup('inner');
    const IB = L.equationBanner({ x: Q.x, y: Q.y }, { w: Q.w, h: Q.h });
    D(b, fD, 0.2, paper(Q.x, Q.y, Q.w, Q.h, 'quiet', 3), { sfx: null });
    D(b, fD + 0.01, 0.4, raw(() => { const p = document.createElementNS(NS, 'path'); let d = ''; for (let x = Q.x + 30; x < Q.x + Q.w; x += 30) d += `M ${x} ${Q.y} L ${x} ${Q.y + Q.h} `; for (let y = Q.y + 30; y < Q.y + Q.h; y += 30) d += `M ${Q.x} ${y} L ${Q.x + Q.w} ${y} `;
      p.setAttribute('d', d); p.setAttribute('stroke', K.look.grid.color); p.setAttribute('stroke-width', 0.8); p.setAttribute('fill', 'none'); const gg = document.createElementNS(NS, 'g'); gg.appendChild(p); return gg; }), { sfx: null });
    T(b, fD + 0.02, IB.source.x, IB.source.bottom + 6, 'inside the old page', { font: 'title', size: 64 });
    const full = [...piece[0], ...piece[1], ...piece[2]].map(r => [r[0], r[1], r[2], null, r[4] && r[4].font ? { font: r[4].font } : r[4] && r[4].sup ? { sup: 'T', supc: r[1] } : undefined]);
    const FS = eqFit(full, IB.banner.w, 84);
    EQ(b, fD + 0.03, 0.12, { x: IB.banner.x, y: L.textY(IB.banner, FS, 'middle'), size: FS, runs: full });
    const CELL = 80, NSZ = 44, R1 = 500, R2 = 725, R3 = 945, X0 = Q.x + 100;
    const lab = (bb, f, x, top, runs, span = 0.06) => EQ(bb, f, span, { x, y: top + CELL + 15, size: NSZ, runs });
    const lw = runs => eqW(runs, NSZ);
    const kkR = [[' k', 'key'], [' k', 'key', null, null, { sup: 'T', supc: 'key' }]];
    toy(b, fA, X0, IB.under.y + 6, 1.2);
    T(b, Math.max(fA + 0.02, fk), X0 + 140, IB.under.y + 52, 'k₁ = [1, 0]', { c: 'key', size: 46, bold: true });
    T(b, Math.max(fA + 0.04, fk + 0.04), X0 + 470, IB.under.y + 52, 'new value v = [0, 2]', { c: 'value', size: 46 });
    const la = [['S', 'ink'], sub('t-1'), [' =', 'ink']];
    lab(b, fA, X0, R1, la); const A1 = X0 + lw(la) + 14;
    MAT(b, fA + 0.01, 0.1, { x: A1, y: R1, M: [[3, 1], [1, 4]], cell: CELL, size: NSZ });
    let B1, C1;
    // n-kk
    { const bb = 'n-kk', fx = W(bb, 'times', 0, 0.15, -0.05), fs = W(bb, 'single', fx, 0.55), fc = W(bb, 'corner', fs, 0.85);
      const lb = [...kkR, [' =', 'ink']], xb = A1 + 2 * CELL + 70; lab(bb, fx, xb, R1, lb); B1 = xb + lw(lb) + 14;
      MAT(bb, fx + 0.06, 0.12, { x: B1, y: R1, M: [[1, 0], [0, 0]], cell: CELL, size: NSZ, role: 'key', numRole: (i, j, v) => v ? 'key' : 'quiet' });
      CIRC(bb, Math.max(fs, fc - 0.1), B1 + CELL / 2, R1 + CELL / 2, 70, 70, 'mark', 0.5); }
    // n-eraser
    { const bb = 'n-eraser', fb = W(bb, 'beta', 0, 0.1), fk2 = W(bb, 'keeps', fb, 0.55), fr = W(bb, 'bottom', fk2, 0.8);
      const lc = [['I', 'ink', null, null, { font: 'title' }], [' − ', 'ink'], ['β', 'beta'], ...kkR, [' =', 'ink']], xc = B1 + 2 * CELL + 70; lab(bb, fk2 - 0.08, xc, R1, lc); C1 = xc + lw(lc) + 14;
      T(bb, fb, xc + 20, R1 - 6, 'β = 1', { c: 'beta', size: 44, bold: true });
      HL(bb, fk2, C1 - 8, R1 - 8, 2 * CELL + 16, 2 * CELL + 16, 'hlPink', 0.5);
      MAT(bb, fk2 + 0.02, 0.1, { x: C1, y: R1, M: [[0, 0], [0, 1]], cell: CELL, size: NSZ, numRole: (i, j, v) => v ? 'ink' : 'quiet' });
      CIRC(bb, Math.max(fr, fk2 + 0.15), C1 + 1.5 * CELL, R1 + 1.5 * CELL, 70, 70, 'mark', 0.5); }
    // n-question: which column survives?
    { const bb = 'n-question', fs = W(bb, 'survives', 0, 0.8);
      T(bb, 0.12, A1 + CELL - 60, R1 - 14, '?', { c: 'mark', size: 70, bold: true, rot: -8, sfx: null });
      T(bb, Math.max(0.2, fs - 0.1), A1 + CELL + 24, R1 - 14, '?', { c: 'mark', size: 70, bold: true, rot: 8 }); }
    let A2, B2, A3;
    // n-erased
    { const bb = 'n-erased', fm = W(bb, 'multiply', 0, 0.06), fg = W(bb, 'gone', fm, 0.4), fu = W(bb, 'untouched', fg, 0.88);
      const la2 = [['S', 'ink'], sub('t-1'), ['(', 'ink'], ['I', 'ink', null, null, { font: 'title' }], [' − ', 'ink'], ['β', 'beta'], ...kkR, [')', 'ink'], [' =', 'ink']];
      lab(bb, fm, X0, R2, la2, 0.1); A2 = X0 + lw(la2) + 14;
      HL(bb, Math.max(fm + 0.15, fu - 0.12), A2 + CELL - 6, R2 - 8, CELL + 12, 2 * CELL + 16, 'hlMint', 0.5);
      MAT(bb, fm + 0.12, 0.1, { x: A2, y: R2, M: [[0, 1], [0, 4]], cell: CELL, size: NSZ, numRole: (i, j) => j === 0 ? 'error' : 'ink', cellFx: { '0,0': { f: fg }, '1,0': { f: fg + 0.02 } } });
      D(bb, fg + 0.03, 0.4, cross(A2 + CELL / 2, R2 + CELL, 2.2, 'error'));
      T(bb, fg + 0.05, A2 + CELL / 2, R2 + 2 * CELL + 40, 'gone', { c: 'error', size: 36, bold: true, a: 'middle' });
      T(bb, fu - 0.04, A2 + 2 * CELL + 40, R2 - 22, 'untouched!', { c: 'mark', size: 52, bold: true, rot: -4 });
      POINT(bb, fu, A2 + 2 * CELL + 34, R2 - 30, A2 + 1.5 * CELL + 10, R2 + 2, -30, 'mark', 0.5); }
    // n-pen
    { const bb = 'n-pen', fp = W(bb, 'pen', 0, 0.1), fe = W(bb, 'empty', fp, 0.7);
      const lb = [[' + ', 'ink'], ['β', 'beta'], [' v', 'value'], [' k', 'key', null, null, { sup: 'T', supc: 'key' }], [' =', 'ink']], xb = A2 + 2 * CELL + 50;
      lab(bb, fp, xb, R2, lb); B2 = xb + lw(lb) + 14;
      MAT(bb, fp + 0.1, 0.12, { x: B2, y: R2, M: [[0, 0], [2, 0]], cell: CELL, size: NSZ, numRole: (i, j, v) => v ? 'value' : 'quiet' });
      const l3 = [['S', 'ink'], sub('t'), [' =', 'ink']]; lab(bb, fe - 0.04, X0, R3, l3); A3 = X0 + lw(l3) + 14;
      MAT(bb, fe, 0.14, { x: A3, y: R3, M: [[0, 1], [2, 4]], cell: CELL, size: NSZ, numRole: (i, j) => j === 0 ? 'value' : 'ink' }); }
    // n-read
    { const bb = 'n-read', fr = W(bb, 'read', 0, 0.05), fx = W(bb, 'exactly', fr, 0.5), fs = W(bb, 'smudge', fx, 0.85);
      const xr = A3 + 2 * CELL + 80, r1 = [['S', 'ink'], sub('t'), [' k', 'key'], sub('1', 'key'), [' = ', 'ink'], ['[0, 2]', 'value', null, 'v']];
      const e1 = EQ(bb, 0, 0, { x: xr, y: R3 + 58, size: NSZ, runs: r1, dry: true });
      HL(bb, fx - 0.04, e1.ids.v.x - 10, R3 + 22, e1.ids.v.w + 20, 46, 'hlYellow', 0.4);
      EQ(bb, fr, 0.1, { x: xr, y: R3 + 58, size: NSZ, runs: r1 });
      CIRC(bb, fx, e1.ids.v.cx + 4, R3 + 42, e1.ids.v.w + 30, 76, 'value', 0.5, { sfx: 'reveal' });
      EQ(bb, fx + 0.04, 0.08, { x: xr, y: R3 + 140, size: NSZ, runs: [['S', 'ink'], sub('t'), [' k', 'key'], sub('2', 'key'), [' = ', 'ink'], ['[1, 4]', 'ink']] });
      const nt = IB.notes[2];
      T(bb, fx + 0.06, nt.x, nt.y + 150, 'just add: [3, 3]', { c: 'quiet', size: 40 });
      D(bb, fx + 0.1, 0.4, line(nt.x - 6, nt.y + 138, nt.x + measure('just add: [3, 3]', 40) + 6, nt.y + 130, 'error', 3.4), { sfx: null });
      T(bb, fs, nt.x + 10, nt.y + 230, 'no smudge!', { c: 'mark', size: 56, bold: true, rot: -4 }); }
    inGroup(null);
    z.dive(b, fD, { z: 0.727 }, 1.0, 1.4); }

  // =====================================================================
  // 10. A WALL OF MEMORIES, THEN A SPOTLIGHT (wallSpotlight)
  // =====================================================================
  { const s = L.region('wall', L.wallSpotlight({ x: 2000, y: 3600 }, { w: 1600, h: 900 }));
    const b = 'w-wall', fh = W(b, 'hundreds', 0, 0.45);
    const b2 = 'w-spot', fx = W(b2, 'fixes', 0, 0.4), fo = W(b2, 'only', fx, 0.75);
    // the focus: the biggest card in the middle rows (it grows on the stage)
    let focus = 8; s.items.forEach((it, k) => { if (k >= 7 && k < 21 && it.w * it.h > s.items[focus].w * s.items[focus].h) focus = k; });
    const spot = s.spotlight(focus, b2, fx, 1.1, 2.4), F0 = Math.max(0.1, fh - 0.25);
    let n = 2;
    s.items.forEach((it, k) => { const f = F0 + (0.86 - F0) * k / s.items.length, o2 = spot[k], me = k === focus;
      const lb = me ? 'k1' : 'k' + (n++);
      D(b, f, 0.25, rotG(paper(it.x, it.y, it.w, it.h, 'quiet', 1.6, me ? 'hlYellow' : fills4[k % 5]), it.rot, it.cx, it.cy), { sfx: k % 4 ? null : 'sketch', ...o2 });
      T(b, f + 0.004, it.cx, it.cy + (me ? -it.h * 0.12 : 4), lb, { c: 'key', size: 40, a: 'middle', bold: true, rot: it.rot, sfx: null, ...o2 });
      D(b, f + 0.006, 0.25, rotG(line(it.cx - it.w * 0.3, it.cy + it.h * 0.3, it.cx + it.w * 0.25, it.cy + it.h * 0.3, 'value', 4), it.rot, it.cx, it.cy), { sfx: null, ...o2 }); });
    const it = s.items[focus], H = it.h * 2.4, st = s.stage;
    D(b2, fx + 0.16, 0.6, ring(st.x, st.y, Math.max(560, H * 1.5), 'mark', 3.4, true), { sfx: null });
    const vy = st.y + H * 0.2;
    T(b2, fo - 0.12, st.x - 150, vy, '[3, 1]', { c: 'quiet', size: 46, bold: true, a: 'middle' });
    D(b2, fo - 0.08, 0.3, line(st.x - 220, vy - 14, st.x - 80, vy - 22, 'error', 3.4), { sfx: null });
    T(b2, fo - 0.06, st.x, vy, '→', { size: 46, a: 'middle', sfx: null });
    T(b2, fo - 0.04, st.x + 150, vy, '[0, 2]', { c: 'value', size: 52, bold: true, a: 'middle' });
    T(b2, fo + 0.04, s.caption.x, s.caption.y + 50, 'only the mistake', { c: 'mark', size: 58, bold: true, rot: -3 }); }

  // =====================================================================
  // 11. ONE GRADIENT STEP (thirds, close) and the payoff
  // =====================================================================
  { const s = L.region('twist', L.thirds({ x: 3800, y: 3600 }, { w: 1280, h: 720 })), S_ = s.subject, sp = s.support;
    const b = 't-twist', fgs = W(b, 'guess', 0, 0.15), fs = W(b, 'step', fgs, 0.35), fg = W(b, 'gradient', fs, 0.6), fl = W(b, 'learning', fg, 0.85);
    const P0 = [S_.x + 10, S_.y + 40], Cc = [S_.x + 110, S_.bottom + 10], P1 = [S_.cx + 10, S_.bottom - 10], C2 = [S_.right - 70, S_.bottom - 10], P2 = [S_.right, S_.y + 50];
    const q = (a, c, b_, u) => [(1 - u) * (1 - u) * a[0] + 2 * (1 - u) * u * c[0] + u * u * b_[0], (1 - u) * (1 - u) * a[1] + 2 * (1 - u) * u * c[1] + u * u * b_[1]];
    D(b, fgs, 0.8, path(`M ${P0[0]} ${P0[1]} Q ${Cc[0]} ${Cc[1]} ${P1[0]} ${P1[1]} Q ${C2[0]} ${C2[1]} ${P2[0]} ${P2[1]}`, 'ink', 2.8));
    const b1 = q(P0, Cc, P1, 0.35), b2 = q(P0, Cc, P1, 0.7);
    D(b, fgs + 0.04, 0.3, dot(b1[0] + 6, b1[1] - 16, 30, 'beta'), { kfade: L.fadeAt(b, fs + 0.08, 0.3, 0.4) });
    D(b, fs, 0.5, arrowHead(b1[0] + 24, b1[1] - 4, b2[0] - 10, b2[1] - 24, 'mark', 3.2), { sfx: null });
    D(b, fs + 0.06, 0.3, dot(b2[0] + 4, b2[1] - 16, 30, 'beta'), { sfx: null });
    HW(b, fg, s.label.cx, s.label.y + 44, 'one gradient step', { size: 48, bold: true, a: 'middle' }, 'hlYellow');
    T(b, fl, sp.x, sp.y + 140, 'β = learning rate', { c: 'beta', size: 50, bold: true });
    const b3 = 't-payoff', fr = W(b3, 'learning', 0, 0.3), ft = W(b3, 'step', fr, 0.75);
    T(b3, fr, sp.x, sp.y + 225, 'learns as it reads!', { c: 'mark', size: 60, bold: true, rot: -3 }); }
};
