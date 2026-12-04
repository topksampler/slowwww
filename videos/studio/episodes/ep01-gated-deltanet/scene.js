// Episode 1: Gated DeltaNet. Art department scene.
// One notebook world, two rows of chapters, read left to right then top to bottom:
//   row 1 (y -1600..300):  c1 (x -1800..1060)  c2 page (x 1150..2650)  c3 (x 2850..5450)
//   row 2 (y 700..2900):   c4 (x -1800..1800)  c5 (x 2000..5100)       c6 (x 5300..7950)
// c2's derivation (erase softmax, regroup, fold, name) sits under the c1 attention sketch it rewrites.
// c6-payoff-q / c6-payoff return to the c1 hook (card stack + fixed 2x2 page).
//
// Colour roles (one meaning each, whole episode; Look maps them to pencils):
//   key   = keys k (blue)                 value = values v, read-outs (green)
//   beta  = beta, its dial and marker     error = errors, leaks, crosses, retrieval error (red)
//   gate  = alpha, its dials, Mamba2      ink   = S, q, numbers, structure
//   quiet = pencil notes, footnotes, tags, hatching, smudges      edge = axes and guide lines
window.SCENE = () => {
  const NS = 'http://www.w3.org/2000/svg', CAM = document.getElementById('cam');
  const RC = rough.svg(document.getElementById('s'));
  const HAND = 'Kalam, "WenQuanYi Zen Hei"';

  // ---------- small engine additions: fade keyframes and slides ----------
  // fade: [[beat, frac, opacity, seconds]] (an element can be ghosted, erased, or brought back)
  // slide: [dx, dy, beat, frac, seconds] (drawn offset by dx,dy, glides home at that time)
  if (!K._artfx) {
    K._artfx = 1;
    const d0 = K.dimAt;
    K.dimAt = (e, t) => { let o = d0(e, t); if (e.fades) { let m = 1; for (const k of e.fades) { if (t < k.t) break; const p = Math.min(1, (t - k.t) / k.d); m = m + (k.o - m) * p; } o *= m; } return o; };
    const s0 = K.setTime;
    K.setTime = function (t) { s0.call(K, t); for (const e of K.els) if (e.slide) { const s = e.slide; let p = Math.max(0, Math.min(1, (t - s.t) / s.d)); p = p < .5 ? 4 * p * p * p : 1 - Math.pow(-2 * p + 2, 3) / 2; e.node.setAttribute('transform', `translate(${(s.dx * (1 - p)).toFixed(2)},${(s.dy * (1 - p)).toFixed(2)})`); } };
  }
  const fx = (sh, o) => { if (!o || (!o.fade && !o.slide)) return sh; return () => { const e = sh();
    if (o.fade) e.fades = o.fade.map(([b, f, op, d]) => ({ t: K.time(b, f), o: op, d: d || 0.6 })).sort((a, c) => a.t - c.t);
    if (o.slide) { const [dx, dy, b, f, d] = o.slide; e.slide = { dx, dy, t: K.time(b, f), d: d || 1.2 }; e.node.setAttribute('transform', `translate(${dx},${dy})`); }
    return e; }; };

  // ---------- timing by spoken word ----------
  const norm = s => s.toLowerCase().replace(/[^a-z0-9]/g, '');
  const W = (b, word, from = 0, off = 0) => { const B = K.beats[K.beatIdx[b]]; const tgt = norm(word);
    for (const w of B.words) { const fr = w[1] / B.dur; if (fr + 1e-6 < from) continue; if (norm(w[0]).startsWith(tgt)) return Math.max(0, Math.min(0.97, fr + off)); }
    throw new Error(`word "${word}" not in beat ${b}`); };
  const SEC = (b, s) => s / K.beats[K.beatIdx[b]].dur; // seconds -> fraction of beat

  // ---------- drawing helpers ----------
  const measure = (s, size, font) => { const t = document.createElementNS(NS, 'text'); t.setAttribute('font-size', size); t.setAttribute('font-family', font || HAND); t.textContent = s; CAM.appendChild(t); const w = t.getComputedTextLength(); CAM.removeChild(t); return w; };
  const T = (b, f, x, y, s, o = {}) => { if (o.size == null || o.size < 26) o = { ...o, size: Math.max(26, o.size || 32) }; const d = o.d || Math.min(1.6, Math.max(0.35, s.length * 0.05));
    at(b, f, d, fx(txt(x, y, s, o), o), o.sfx === undefined ? 'write' : o.sfx);
    const w = measure(s, o.size || 32, o.font === 'title' ? K.look.titleFont : null); const x0 = o.a === 'middle' ? x - w / 2 : o.a === 'end' ? x - w : x;
    return { x: x0, right: x0 + w, w, y, cx: x0 + w / 2 }; };
  const D = (b, f, d, shape, o = {}) => at(b, f, d, fx(shape, o), o.sfx === undefined ? 'sketch' : o.sfx);
  const raw = (fn) => () => ({ node: fn(), kind: 'path' });
  const opt = o => Object.assign({ roughness: 1.0, bowing: 1, strokeWidth: 2.2 }, o);
  const hatch = (x, y, w, h, role, gap = 7, angle = -41, wt = 1.2) => raw(() => RC.rectangle(x, y, w, h, { stroke: 'none', fill: C(role), fillStyle: 'hachure', hachureGap: gap, hachureAngle: angle, fillWeight: wt, roughness: 0.7 }));
  const poly = (pts, role, o = {}) => raw(() => RC.polygon(pts, opt({ stroke: o.stroke ? C(o.stroke) : 'none', strokeWidth: o.sw || 2, fill: C(role), fillStyle: 'hachure', hachureGap: o.gap || 8, hachureAngle: o.angle || -41, fillWeight: o.wt || 1.2, roughness: 0.8 })));
  const dot = (cx, cy, d, role) => raw(() => RC.circle(cx, cy, d, { stroke: C(role), strokeWidth: 1.5, fill: C(role), fillStyle: 'solid', roughness: 0.5 }));
  const ring = (cx, cy, d, role, sw = 2.2, dash) => raw(() => RC.circle(cx, cy, d, opt({ stroke: C(role), strokeWidth: sw, roughness: 0.6, ...(dash ? { strokeLineDash: [6, 6] } : {}) })));
  const dline = (x1, y1, x2, y2, role = 'quiet', sw = 1.8) => raw(() => RC.line(x1, y1, x2, y2, opt({ stroke: C(role), strokeWidth: sw, roughness: 0.6, strokeLineDash: [8, 8] })));
  const paper = (x, y, w, h, role = 'ink', sw = 2) => raw(() => RC.rectangle(x, y, w, h, opt({ stroke: C(role), strokeWidth: sw, fill: K.look.background, fillStyle: 'solid', roughness: 0.8 })));
  // a sheet of tracing paper: see-through fill
  const tracing = (x, y, w, h) => () => { const n = RC.rectangle(x, y, w, h, opt({ stroke: C('quiet'), strokeWidth: 1.8, fill: K.look.background, fillStyle: 'solid', roughness: 0.8 })); n.querySelectorAll('path').forEach(p => { if (p.getAttribute('fill') && p.getAttribute('fill') !== 'none') p.setAttribute('fill-opacity', '0.75'); }); return { node: n, kind: 'path' }; };
  const fmt = v => typeof v === 'string' ? v : '' + (Math.round(v * 100) / 100);
  const toy = (b, f, x, y) => { D(b, f, 0.3, rect(x, y, 80, 38, 'quiet', 1.6), { sfx: null }); T(b, f + 0.01, x + 40, y + 28, 'TOY', { c: 'quiet', size: 28, a: 'middle', sfx: null }); };
  const tick = (x, y, s = 1, role = 'value') => path(`M ${x - 14 * s} ${y} L ${x - 4 * s} ${y + 12 * s} L ${x + 16 * s} ${y - 14 * s}`, role, 3);
  const cross = (x, y, s = 1, role = 'error') => () => { const g = document.createElementNS(NS, 'g'); g.appendChild(RC.line(x - 13 * s, y - 13 * s, x + 13 * s, y + 13 * s, opt({ stroke: C(role), strokeWidth: 3 }))); g.appendChild(RC.line(x + 13 * s, y - 13 * s, x - 13 * s, y + 13 * s, opt({ stroke: C(role), strokeWidth: 3 }))); return { node: g, kind: 'path' }; };
  const arrowHead = (x1, y1, x2, y2, role, sw = 2.6) => () => { const g = document.createElementNS(NS, 'g'); g.appendChild(RC.line(x1, y1, x2, y2, opt({ stroke: C(role), strokeWidth: sw }))); const a = Math.atan2(y2 - y1, x2 - x1), L = 12 + sw * 2; for (const s of [-1, 1]) g.appendChild(RC.line(x2, y2, x2 - L * Math.cos(a + s * 0.5), y2 - L * Math.sin(a + s * 0.5), opt({ stroke: C(role), strokeWidth: sw, roughness: 0.6 }))); return { node: g, kind: 'path' }; }; // like arrow(), but not tested by the arrow-through-text check (used only for vector arrows inside plots)

  // equation writer: runs = [text, role, 'sub'|'sup'|null, id, {sup, fade, slide, b, f}]
  const EQ = (b, f, span, { x, y, size = 52, a = 'start', runs, fade, slide }) => {
    const items = runs.map(r => { const [s0, c, k, id, ex] = r; const lead = s0.match(/^ */)[0].length, trail = s0.match(/ *$/)[0].length, s = s0.trim(); const fs = k ? size * 0.62 : size; const e = ex || {};
      const font = e.font === 'title' ? K.look.titleFont : null; const w = s ? measure(s, fs, font) : 0, ws = e.sup ? measure(e.sup, size * 0.62) : 0; return { s, c, k, id, e, lead, trail, fs, font, wm: w, w: k === 'sub' ? Math.max(w, ws) : w + (ws ? ws + 3 : 0), ws }; });
    let total = 0; items.forEach(it => { total += it.lead * size * 0.22 + (it.k === 'sub' ? size * 0.05 : 0) + it.w + (it.k ? 3 : 0) + it.trail * size * 0.22 + size * 0.06; });
    let cx = a === 'middle' ? x - total / 2 : a === 'end' ? x - total : x; const x0 = cx, ids = {};
    items.forEach((it, i) => { cx += it.lead * size * 0.22 + (it.k === 'sub' ? size * 0.05 : 0); const yy = it.k === 'sub' ? y + size * 0.24 : it.k === 'sup' ? y - size * 0.4 : y;
      const fb = it.e.b || b, ff = it.e.f != null ? it.e.f : f + span * i / items.length; const o = { c: it.c || 'ink', size: it.fs, fade: it.e.fade || fade, slide: it.e.slide || slide, font: it.e.font };
      if (it.s) at(fb, ff, Math.max(0.18, Math.min(0.6, it.s.length * 0.12)), fx(txt(cx, yy, it.s, o), o), i % 3 ? null : 'write');
      if (it.e.sup) { const o2 = { c: it.e.supc || 'ink', size: size * 0.62, fade: o.fade, slide: o.slide }; at(fb, ff + 0.005, 0.2, fx(txt(cx + (it.k === 'sub' ? 0 : it.wm + 3), y - size * 0.4, it.e.sup, o2), o2), null); }
      if (it.id) ids[it.id] = { x: cx, y: y - size * 0.75, w: it.w, h: size, cx: cx + it.w / 2, right: cx + it.w, bottom: y + size * 0.3 };
      cx += it.w + (it.k ? 3 : 0) + it.trail * size * 0.22 + size * 0.06; });
    return { ids, x: x0, right: cx, y, w: cx - x0, cx: (x0 + cx) / 2, top: y - size * 0.85, bottom: y + size * 0.35 }; };
  // common symbols as runs
  const kT = (sub, id) => ['k', 'key', null, null], kk = (sub, id, sup) => ['k', 'key', null, id];
  const sub = (s, role = 'ink', id, sup) => [s, role, 'sub', id, sup ? { sup } : undefined];

  // 2-D matrix of numbers in graph-paper cells
  // hatch(i,j) -> list of roles to stripe the cell with; num(i,j) -> role of the number; cellFx[i+','+j] = {fade, b, f}
  const MAT = (b, f, span, { x, y, M, cell = 80, role = 'ink', size, hatchFn, numRole, fade, cellFx = {}, label, labelSize = 44, inner = true }) => {
    const n = M.length, m = M[0].length, fs = size || Math.round(cell * 0.42);
    D(b, f, 0.5, rect(x, y, m * cell, n * cell, role, 2.4), { fade });
    if (inner) { for (let i = 1; i < n; i++) D(b, f + span * 0.04, 0.3, line(x, y + i * cell, x + m * cell, y + i * cell, 'quiet', 1.3), { fade, sfx: null });
      for (let j = 1; j < m; j++) D(b, f + span * 0.04, 0.3, line(x + j * cell, y, x + j * cell, y + n * cell, 'quiet', 1.3), { fade, sfx: null }); }
    const g = { x, y, w: m * cell, h: n * cell, right: x + m * cell, bottom: y + n * cell, cx: x + m * cell / 2, cy: y + n * cell / 2, cellX: j => x + j * cell + cell / 2, cellY: i => y + i * cell + cell / 2 };
    if (label) T(b, f, x - 18, g.cy + labelSize * 0.35, label, { size: labelSize, a: 'end', fade });
    M.forEach((r, i) => r.forEach((v, j) => { if (v == null) return; const ff = f + span * (0.12 + 0.8 * (i * m + j) / (n * m)); const cf = cellFx[i + ',' + j] || {}; const fd = cf.fade || fade;
      const cb = cf.b || b, cff = cf.f != null ? cf.f : ff;
      const hs = hatchFn ? hatchFn(i, j, v) : null; if (hs) hs.forEach((hr, k) => D(cb, cff, 0.3, hatch(x + j * cell + 6, y + i * cell + 6, cell - 12, cell - 12, hr, 13, k ? 41 : -41, 0.9), { fade: fd, sfx: null }));
      T(cb, cff + 0.005, g.cellX(j), g.cellY(i) + fs * 0.36, fmt(v), { size: fs, a: 'middle', halo: true, c: cf.c || (numRole ? numRole(i, j, v) : 'ink'), fade: fd, sfx: null, d: 0.3 }); }));
    return g; };
  // bracketed vector aligned to cells
  const VEC = (b, f, span, { x, y, vals, role = 'ink', orient = 'col', cell = 80, size, fade, slide }) => {
    const n = vals.length, fs = size || Math.round(cell * 0.45), W_ = orient === 'col' ? cell * 0.85 : n * cell, H = orient === 'col' ? n * cell : cell * 0.85;
    const o = { fade, slide, sfx: null };
    if (orient === 'col') { D(b, f, 0.3, path(`M ${x + 12} ${y} L ${x} ${y} L ${x} ${y + H} L ${x + 12} ${y + H}`, role, 2.4), { ...o, sfx: 'sketch' }); D(b, f + span * 0.9, 0.3, path(`M ${x + W_ - 12} ${y} L ${x + W_} ${y} L ${x + W_} ${y + H} L ${x + W_ - 12} ${y + H}`, role, 2.4), o); }
    else { D(b, f, 0.3, path(`M ${x} ${y + 12} L ${x} ${y} L ${x + W_} ${y} L ${x + W_} ${y + 12}`, role, 2.4), { ...o, sfx: 'sketch' }); D(b, f + span * 0.9, 0.3, path(`M ${x} ${y + H - 12} L ${x} ${y + H} L ${x + W_} ${y + H} L ${x + W_} ${y + H - 12}`, role, 2.4), o); }
    vals.forEach((v, i) => { const cx = orient === 'col' ? x + W_ / 2 : x + i * cell + cell / 2, cy = orient === 'col' ? y + i * cell + cell / 2 : y + H / 2;
      T(b, f + span * (0.1 + 0.8 * i / n), cx, cy + fs * 0.36, fmt(v), { c: role, size: fs, a: 'middle', bold: true, fade, slide, sfx: null, d: 0.25 }); });
    return { x, y, w: W_, h: H, right: x + W_, bottom: y + H, cx: x + W_ / 2, cy: y + H / 2 }; };
  // index card: strips = roles drawn as strips (key over value by default)
  const CARD = (b, f, d, { x, y, w = 120, h = 76, strips = ['key', 'value'], fade, slide }) => {
    D(b, f, d, () => { const g = document.createElementNS(NS, 'g');
      g.appendChild(RC.rectangle(x, y, w, h, opt({ stroke: C('ink'), strokeWidth: 1.8, fill: K.look.background, fillStyle: 'solid', roughness: 0.8 })));
      strips.forEach((r, k) => { const yy = strips.length === 1 ? y + h * 0.5 : y + h * (k ? 0.68 : 0.35); g.appendChild(RC.line(x + 12, yy, x + w - 12 - (k ? 12 : 0), yy, opt({ stroke: C(r), strokeWidth: 5, roughness: 0.6 }))); });
      return { node: g, kind: 'path' }; }, { fade, slide }); };
  // dial: half circle gauge 0..1, needles [[beat, frac, value, ghostBeat, ghostFrac]]
  const DIAL = (b, f, { cx, cy, r = 70, role = 'beta', label, labelSize = 40, ticks = true, needles = [], fade }) => {
    D(b, f, 0.6, raw(() => RC.arc(cx, cy, 2 * r, 2 * r, Math.PI, 2 * Math.PI, false, opt({ stroke: C(role), strokeWidth: 2.6 }))), { fade });
    D(b, f + 0.01, 0.4, line(cx - r - 8, cy, cx + r + 8, cy, role, 2), { fade, sfx: null });
    if (ticks) { [[0, '0'], [0.5, '½'], [1, '1']].forEach(([v, s]) => { const a = Math.PI * (1.12 + 0.76 * v); D(b, f + 0.02, 0.2, line(cx + (r - 10) * Math.cos(a), cy + (r - 10) * Math.sin(a), cx + (r + 6) * Math.cos(a), cy + (r + 6) * Math.sin(a), role, 2), { fade, sfx: null });
      T(b, f + 0.03, cx + (r + 26) * Math.cos(a), cy + (r + 26) * Math.sin(a) + (v === 0.5 ? 0 : 8), s, { c: role, size: 24, a: 'middle', sfx: null, fade }); }); }
    if (label) T(b, f + 0.02, cx, cy + labelSize + 4, label, { c: role, size: labelSize, a: 'middle', fade });
    needles.forEach(([nb, nf, v, gb, gf]) => { const a = Math.PI * (1.12 + 0.76 * v); const fd = gb ? [[gb, gf, 0.2, 0.4]].concat(fade || []) : fade;
      D(nb, nf, 0.4, line(cx, cy, cx + (r - 14) * Math.cos(a), cy + (r - 14) * Math.sin(a), role, 3.4), { fade: fd }); });
    return { cx, cy, r }; };
  const needleOnly = (b, f, d, { cx, cy, r, role, v, fade }) => { const a = Math.PI * (1.12 + 0.76 * v); D(b, f, d, line(cx, cy, cx + (r - 14) * Math.cos(a), cy + (r - 14) * Math.sin(a), role, 3.4), { fade }); };
  // bar chart with names and halo numbers; bars = [{name, name2, v, roles, b, f}]
  const CHART = (b, f, { x, y0, scale, base = 0, bars, bw = 100, gap = 40, title, titleY, nameSize = 26, numSize = 30, inside }) => {
    const n = bars.length, wTot = n * bw + (n - 1) * gap;
    if (title) T(b, f, x + wTot / 2, titleY, title, { size: 32, a: 'middle', bold: true });
    D(b, f + 0.02, 0.4, line(x - 20, y0, x + wTot + 20, y0, 'edge', 2));
    const geo = [];
    bars.forEach((br, i) => { const bx = x + i * (bw + gap), h = (br.v - base) * scale, top = y0 - h; const bb = br.b || b, bf = br.f != null ? br.f : f + 0.05 + i * 0.06;
      D(bb, bf, 0.4, rect(bx, top, bw, h, br.outline || 'ink', 2), { sfx: 'sketch' });
      (br.roles || ['quiet']).forEach((r, k) => D(bb, bf + 0.01, 0.4, hatch(bx + 5, top + 5, bw - 10, h - 10, r, 10, k ? 41 : -41, 1.6), { sfx: null }));
      T(bb, bf + 0.03, bx + bw / 2, inside ? top + numSize + 8 : top - 12, br.label || fmt(br.v), { size: numSize, a: 'middle', halo: true, bold: true, sfx: null });
      T(bb, bf + 0.02, bx + bw / 2, y0 + nameSize + 10, br.name, { size: nameSize, a: 'middle', c: 'ink', sfx: null });
      if (br.name2) T(bb, bf + 0.025, bx + bw / 2, y0 + 2 * nameSize + 14, br.name2, { size: nameSize, a: 'middle', c: 'ink', sfx: null });
      geo.push({ x: bx, top, cx: bx + bw / 2, right: bx + bw }); });
    return { x, y0, w: wTot, right: x + wTot, bars: geo }; };

  // =====================================================================
  // CHAPTER 1: Why attention slows down
  // =====================================================================
  const STX = -1680, STB = -700, CW = 150, CH = 92, CS = 16;            // card stack: left x, base y, card size
  const BX = -922, BY = -1400, BC = 72;                       // the fixed page: 2x2 cells of 72
  const cardY = i => STB - CH - i * CS, cardX = i => STX + (i % 2) * 5;
  const GHOST = [['c2-fold', 0, 1]];                           // placeholder; replaced per card below
  const cardFade = i => [['c2-fold', 0.42 + 0.03 * (11 - i), 0.25, 0.4], ['c6-payoff-q', 0.08 + 0.01 * i, 1, 0.5]];

  region('c1-hook', { x: -1760, y: -1520, w: 1460, h: 880 });
  for (let i = 0; i < 6; i++) CARD('c1-hook', 0.04 + i * 0.075, 0.35, { x: cardX(i), y: cardY(i), w: CW, h: CH, slide: [0, -70, 'c1-hook', 0.04 + i * 0.075, 0.35], fade: cardFade(i) });
  { const f = W('c1-hook', 'page');
    D('c1-hook', f, 0.6, rect(BX, BY, 2 * BC, 2 * BC, 'ink', 2.6));
    D('c1-hook', f + 0.02, 0.3, line(BX, BY + BC, BX + 2 * BC, BY + BC, 'quiet', 1.4), { sfx: null });
    D('c1-hook', f + 0.03, 0.3, line(BX + BC, BY, BX + BC, BY + 2 * BC), { sfx: null });
    T('c1-hook', W('c1-hook', 'grows'), BX + 2 * BC + 50, BY + 110, '?', { c: 'quiet', size: 96, a: 'middle', fade: [['c6-payoff-q', 0.45, 0, 0.6]] }); }

  // c1-remind: query compared with every earlier key, blend of values
  region('c1-remind', { x: -260, y: -1520, w: 1320, h: 780 });
  const TKX = i => -150 + i * 170, TKY = -1250, TKW = 120, TKH = 64, LAST = TKX(5) + TKW / 2;
  const tok = boxRow('c1-remind', 0.02, 0.18, { x: -150, y: TKY, items: ['', '', '', '', '', ''], w: TKW, h: TKH, gap: 50, c: 'ink' });
  T('c1-remind', W('c1-remind', 'query'), LAST, -1420, 'q', { size: 46, a: 'middle', bold: true });
  const wts = [0.04, 0.08, 0.30, 0.06, 0.17, 0.35];
  { const fk = W('c1-remind', 'key');
    for (let i = 0; i < 6; i++) T('c1-remind', fk - 0.12 + i * 0.02, TKX(i) + TKW / 2, TKY - 18, 'k', { c: 'key', size: 34, a: 'middle', bold: true, sfx: i ? null : 'write' });
    for (let i = 0; i < 6; i++) { const x2 = TKX(i) + TKW / 2; D('c1-remind', fk - 0.04 + i * 0.015, 0.5, path(`M ${LAST} -1400 Q ${(LAST + x2) / 2} ${-1340} ${x2 + (i === 5 ? 0 : 6)} -1302`, 'quiet', 1 + 12 * wts[i]), { sfx: i ? null : 'sketch' }); } }
  { const fv = W('c1-remind', 'values');
    for (let i = 0; i < 6; i++) T('c1-remind', W('c1-remind', 'blend') - 0.14 + i * 0.015, TKX(i) + TKW / 2, TKY + TKH + 40, 'v', { c: 'value', size: 34, a: 'middle', bold: true, sfx: i ? null : 'write' });
    for (let i = 0; i < 5; i++) { const x1 = TKX(i) + TKW / 2; D('c1-remind', fv - 0.05 + i * 0.012, 0.6, path(`M ${x1} ${TKY + TKH + 54} Q ${x1 + 40} ${TKY + TKH + 150} ${LAST - 8} ${TKY + TKH + 168}`, 'value', 1 + 12 * wts[i]), { sfx: i ? null : 'sketch' }); }
    D('c1-remind', fv - 0.02, 0.4, line(LAST, TKY + TKH + 56, LAST, TKY + TKH + 168, 'value', 1 + 12 * wts[5]), { sfx: null });
    D('c1-remind', Math.min(0.9, fv + 0.06), 0.5, arrow(LAST, TKY + TKH + 172, LAST, TKY + TKH + 290, 'value', 6)); }

  // c1-cache: one key card and one value card per new word
  region('c1-cache', { x: -1760, y: -1180, w: 900, h: 540 });
  for (let k = 0; k < 3; k++) { const f0 = W('c1-cache', 'one', 0.3) + k * 0.1;
    CARD('c1-cache', f0, 0.3, { x: cardX(6 + 2 * k), y: cardY(6 + 2 * k), w: CW, h: CH, strips: ['key'], slide: [0, -60, 'c1-cache', f0, 0.3], fade: cardFade(6 + 2 * k) });
    CARD('c1-cache', f0 + 0.04, 0.3, { x: cardX(7 + 2 * k), y: cardY(7 + 2 * k), w: CW, h: CH, strips: ['value'], slide: [0, -60, 'c1-cache', f0 + 0.04, 0.3], fade: cardFade(7 + 2 * k) }); }
  T('c1-cache', 0.86, STX + CW + 18, STB - 130, 'KV cache', { size: 34 });

  // c1-staircase / c1-quadruple: row t has t cells; triangle of side 1000, then 2000
  const X0 = -1650, Y0 = -470, G = 24, S1 = 360, S2 = 720;
  region('c1-staircase', { x: -1760, y: -560, w: 1300, h: 731 });
  { const fT = W('c1-staircase', 'triangle');
    let c = 0; for (let t = 1; t <= 10; t++) for (let j = 0; j < t; j++) { D('c1-staircase', 0.03 + (fT - 0.12) * (t - 1 + j / t) / 10, 0.2, hatch(X0 + j * G + 2, Y0 + (t - 1) * G + 2, G - 4, G - 4, 'ink', 5, -41, 1.1), { sfx: j ? null : 'sketch' }); c++; }
    for (let j = 0; j < 10; j++) D('c1-staircase', fT - 0.12 + j * 0.008, 0.15, line(X0 + j * G + 8, Y0 + 9 * G - 7, X0 + j * G + 16, Y0 + 9 * G + 7, 'ink', 1.6), { sfx: null });
    T('c1-staircase', fT - 0.05, X0 + 10 * G + 14, Y0 + 10 * G - 2, 'row 10: 10 scores', { c: 'quiet', size: 26 });
    D('c1-staircase', fT, 0.8, path(`M ${X0} ${Y0} L ${X0} ${Y0 + S1} L ${X0 + S1} ${Y0 + S1} Z`, 'ink', 2.4));
    D('c1-staircase', fT + 0.04, 0.6, poly([[X0 + 4, Y0 + 10 * G + 4], [X0 + 4, Y0 + S1 - 4], [X0 + S1 - 10, Y0 + S1 - 4], [X0 + 10 * G, Y0 + 10 * G + 4]], 'quiet', { gap: 9 }), { sfx: null });
    T('c1-staircase', W('c1-staircase', 'thousand'), X0 + S1 / 2 + 50, Y0 + S1 / 2 - 60, '1000 tokens: 500,500 scores', { size: 34 }); }
  region('c1-quadruple', { x: -1760, y: -560, w: 1420, h: 900 });
  { const fD = W('c1-quadruple', 'double');
    D('c1-quadruple', fD, 0.9, path(`M ${X0 + S1} ${Y0 + S1} L ${X0 + S2} ${Y0 + S2} L ${X0} ${Y0 + S2} L ${X0} ${Y0 + S1}`, 'ink', 2.4));
    D('c1-quadruple', fD + 0.08, 0.5, path(`M ${X0 + S1} ${Y0 + S1} L ${X0 + S1} ${Y0 + S2} M ${X0} ${Y0 + S1} L ${X0 + S1} ${Y0 + S2}`, 'quiet', 1.8), { sfx: null });
    D('c1-quadruple', fD + 0.1, 0.6, poly([[X0 + 6, Y0 + S1 + 14], [X0 + 6, Y0 + S2 - 6], [X0 + S1 - 14, Y0 + S2 - 6]], 'quiet', { gap: 16 }), { sfx: null });
    D('c1-quadruple', fD + 0.13, 0.6, poly([[X0 + 14, Y0 + S1 + 6], [X0 + S1 - 6, Y0 + S1 + 6], [X0 + S1 - 6, Y0 + S2 - 14]], 'quiet', { gap: 16 }), { sfx: null });
    D('c1-quadruple', fD + 0.16, 0.6, poly([[X0 + S1 + 6, Y0 + S1 + 14], [X0 + S1 + 6, Y0 + S2 - 6], [X0 + S2 - 14, Y0 + S2 - 6]], 'quiet', { gap: 16 }), { sfx: null });
    T('c1-quadruple', W('c1-quadruple', 'two'), X0 + S2 / 2 + 160, Y0 + S2 / 2 + 40, '2000 tokens: 2,001,000 scores', { size: 38 });
    const fq = W('c1-quadruple', 'quadruples');
    T('c1-quadruple', fq, X0 + S2 + 60, Y0 + S2 - 60, 'x4', { c: 'beta', size: 56, bold: true, a: 'middle' });
    D('c1-quadruple', fq + 0.05, 0.6, ell(X0 + S2 + 60, Y0 + S2 - 78, 120, 90, 'beta', 3), { sfx: 'reveal' });
    T('c1-quadruple', fq + 0.1, X0, Y0 + S2 + 50, 'counts query-key scores only', { c: 'quiet', size: 30 }); }

  // c1-memory: the stack becomes a bar on a context axis
  region('c1-memory', { x: -1760, y: -1520, w: 1460, h: 880 });
  const AX = -700, T4 = STX + CW / 2, T128 = -1250, T1M = -415;
  { const fm = 0.05;
    D('c1-memory', fm, 0.8, arrow(-1730, AX, -320, AX, 'edge', 2.2));
    T('c1-memory', fm + 0.06, -330, AX + 92, 'context length', { c: 'quiet', size: 30, a: 'end' });
    D('c1-memory', fm + 0.1, 0.5, rect(STX - 8, STB - CH - 11 * CS - 10, CW + 18, CH + 11 * CS + 10, 'ink', 2), { fade: [['c2-fold', 0.5, 0.3, 0.5]] });
    const f4 = W('c1-memory', '768');
    D('c1-memory', f4 - 0.06, 0.2, line(T4, AX - 6, T4, AX + 12, 'ink', 2), { sfx: null });
    T('c1-memory', f4 - 0.05, T4, AX + 44, '4K', { size: 30, a: 'middle' });
    T('c1-memory', f4, T4, STB - CH - 11 * CS - 26, '768 MiB', { size: 30, a: 'middle', fade: [['c2-fold', 0.5, 0.3, 0.5]] });
    const f128 = W('c1-memory', 'twenty');
    D('c1-memory', f128 - 0.08, 0.2, line(T128, AX - 6, T128, AX + 12, 'ink', 2), { sfx: null });
    T('c1-memory', f128 - 0.07, T128, AX + 44, '128K', { size: 30, a: 'middle' });
    D('c1-memory', f128 - 0.04, 0.9, path(`M ${T128 - 30} ${AX} L ${T128 - 30} -1990 M ${T128 + 30} ${AX} L ${T128 + 30} -1990`, 'ink', 2.2), { fade: [['c2-fold', 0.5, 0.3, 0.5]] });
    D('c1-memory', f128, 0.8, hatch(T128 - 26, -1990, 52, 1286, 'quiet', 10), { sfx: null, fade: [['c2-fold', 0.5, 0.3, 0.5]] });
    T('c1-memory', f128 + 0.04, T128 + 46, -980, '24,576 MiB', { size: 32, fade: [['c2-fold', 0.5, 0.3, 0.5]] });
    T('c1-memory', f128 + 0.08, T128 + 46, -940, '(24 GiB)', { size: 28, c: 'quiet', fade: [['c2-fold', 0.5, 0.3, 0.5]] });
    D('c1-memory', f128 + 0.04, 0.4, arrow(T128 + 70, -1200, T128 + 70, -1400, 'quiet', 2), { fade: [['c2-fold', 0.5, 0.3, 0.5]] });
    T('c1-memory', 0.02, -1740, -1470, 'hypothetical 24-layer model, fp16', { c: 'quiet', size: 30 }); }

  // c1-box: the fixed box, 36 MiB at any length
  region('c1-box', { x: -1760, y: -1520, w: 1460, h: 880 });
  { const fb = W('c1-box', '36');
    D('c1-box', fb, 0.5, rect(BX + 2, BY + 2 * BC + 14, 2 * BC - 4, 46, 'ink', 2.4));
    T('c1-box', fb + 0.02, BX + BC, BY + 2 * BC + 48, '36 MiB', { size: 30, a: 'middle', bold: true });
    const f1m = W('c1-box', 'million');
    D('c1-box', f1m - 0.03, 0.2, line(T1M, AX - 6, T1M, AX + 12, 'ink', 2), { sfx: null });
    T('c1-box', f1m - 0.02, T1M, AX + 44, '1M', { size: 30, a: 'middle' });
    D('c1-box', f1m, 0.9, path(`M ${T1M - 30} ${AX} L ${T1M - 30} -1990 M ${T1M + 30} ${AX} L ${T1M + 30} -1990`, 'ink', 2.2), { fade: [['c2-fold', 0.5, 0.3, 0.5]] });
    D('c1-box', f1m + 0.04, 0.8, hatch(T1M - 26, -1990, 52, 1286, 'quiet', 6), { sfx: null, fade: [['c2-fold', 0.5, 0.3, 0.5]] });
  }

  // c1-question: push into the page; chapter 2 title in its top margin
  region('c1-question', { x: -1120, y: -1520, w: 540, h: 304 });
  T('c1-question', W('c1-question', 'what'), BX + BC, BY - 64, 'A matrix as a memory', { font: 'title', size: 40, a: 'middle', fade: [['c1-question', 0.0, 1]] });

  // =====================================================================
  // CHAPTER 2: A matrix as a memory
  // =====================================================================
  const CL = 80;                                               // cell size on the c2 page
  const G1 = { x: 1330, y: -1450 }, G2 = { x: 1330, y: -1090 }, SP = { x: 1800, y: -1270 };
  const striped = (i, j, v) => (v ? ['value', 'key'] : null);
  region('c2-page', { x: 1150, y: -1610, w: 1500, h: 800 });
  region('c2-outer', { x: 1150, y: -1610, w: 860, h: 484 });
  toy('c2-outer', 0.02, 1165, -1600);
  { const fv = W('c2-outer', 'green'), fk = W('c2-outer', 'blue'), fg = W('c2-outer', 'grid');
    VEC('c2-outer', fv, 0.08, { x: G1.x - 100, y: G1.y, vals: [3, 1], role: 'value', cell: CL });
    T('c2-outer', fv + 0.02, G1.x - 118, G1.y + 92, 'v1', { c: 'value', size: 34, a: 'end' });
    VEC('c2-outer', fk, 0.08, { x: G1.x, y: G1.y - 92, vals: [1, 0], role: 'key', orient: 'row', cell: CL });
    T('c2-outer', fk + 0.02, G1.x - 18, G1.y - 40, 'k1', { c: 'key', size: 34, a: 'end' });
    MAT('c2-outer', fg, 0.25, { x: G1.x, y: G1.y, M: [[3, 0], [1, 0]], cell: CL, hatchFn: striped });
    const fl = W('c2-outer', 'memory');
    D('c2-outer', fl, 0.4, path(`M ${G1.x + 6} ${G1.y + 2 * CL + 8} L ${G1.x + 6} ${G1.y + 2 * CL + 18} L ${G1.x + 2 * CL - 6} ${G1.y + 2 * CL + 18} L ${G1.x + 2 * CL - 6} ${G1.y + 2 * CL + 8}`, 'quiet', 2));
    EQ('c2-outer', fl + 0.02, 0.15, { x: G1.x + CL, y: G1.y + 2 * CL + 58, size: 34, a: 'middle', runs: [['v', 'value'], [' k', 'key', null, null, { sup: 'T' }], ['  (outer product)', 'quiet']] }); }

  region('c2-write1', { x: 1150, y: -1610, w: 1500, h: 800 });
  { const fs = W('c2-write1', 'page'), fl = W('c2-write1', 'lay'), fa = W('c2-write1', 'add');
    MAT('c2-write1', fs, 0.05, { x: SP.x, y: SP.y, M: [[null, null], [null, null]], cell: CL, label: 'S' });
    const sl = [G1.x - SP.x, G1.y - SP.y];
    D('c2-write1', fl, 0.3, tracing(SP.x - 4, SP.y - 4, 2 * CL + 8, 2 * CL + 8), { slide: [...sl, 'c2-write1', fl + 0.03, 1.3], fade: [['c2-write1', fa + 0.06, 0, 0.5]], sfx: null });
    [[3, 0], [1, 0]].forEach((r, i) => r.forEach((v, j) => T('c2-write1', fl + 0.005, SP.x + j * CL + CL / 2, SP.y + i * CL + CL / 2 + 12, '' + v, { size: 34, a: 'middle', c: 'quiet', slide: [...sl, 'c2-write1', fl + 0.03, 1.3], fade: [['c2-write1', fa + 0.06, 0, 0.5]], sfx: null, d: 0.2 })));
    MAT('c2-write1', fa + 0.04, 0.12, { x: SP.x, y: SP.y, M: [[3, 0], [1, 0]], cell: CL, inner: false, cellFx: { '0,1': { fade: [['c2-write2', 0.55, 0, 0.4]] }, '1,1': { fade: [['c2-write2', 0.55, 0, 0.4]] } } }); }

  region('c2-write2', { x: 1150, y: -1610, w: 1500, h: 800 });
  { const fs = W('c2-write2', 'second'), fl = W('c2-write2', 'page');
    VEC('c2-write2', fs, 0.06, { x: G2.x - 100, y: G2.y, vals: [1, 4], role: 'value', cell: CL });
    T('c2-write2', fs + 0.02, G2.x - 118, G2.y + 92, 'v2', { c: 'value', size: 34, a: 'end' });
    VEC('c2-write2', fs + 0.06, 0.06, { x: G2.x, y: G2.y - 92, vals: [0, 1], role: 'key', orient: 'row', cell: CL });
    T('c2-write2', fs + 0.08, G2.x - 18, G2.y - 40, 'k2', { c: 'key', size: 34, a: 'end' });
    MAT('c2-write2', fs + 0.12, 0.16, { x: G2.x, y: G2.y, M: [[0, 1], [0, 4]], cell: CL, hatchFn: striped });
    const sl = [G2.x - SP.x, G2.y - SP.y], f2 = Math.max(fs + 0.3, fl - 0.2);
    D('c2-write2', f2, 0.3, tracing(SP.x - 4, SP.y - 4, 2 * CL + 8, 2 * CL + 8), { slide: [...sl, 'c2-write2', f2 + 0.03, 1.2], fade: [['c2-write2', 0.6, 0, 0.4]], sfx: null });
    [[0, 1], [0, 4]].forEach((r, i) => r.forEach((v, j) => T('c2-write2', f2 + 0.005, SP.x + j * CL + CL / 2, SP.y + i * CL + CL / 2 + 12, '' + v, { size: 34, a: 'middle', c: 'quiet', slide: [...sl, 'c2-write2', f2 + 0.03, 1.2], fade: [['c2-write2', 0.6, 0, 0.4]], sfx: null, d: 0.2 })));
    MAT('c2-write2', 0.62, 0.1, { x: SP.x, y: SP.y, M: [[null, 1], [null, 4]], cell: CL, inner: false });
    T('c2-write2', W('c2-write2', 'stays'), SP.x + CL, SP.y + 2 * CL + 40, 'still 2 x 2', { c: 'quiet', size: 26, a: 'middle', fade: [['c2-read', 0.0, 0, 0.3]] }); }

  region('c2-read', { x: 1150, y: -1610, w: 1500, h: 800 });
  { const fq = W('c2-read', 'query');
    T('c2-read', fq, 2090, -1300, 'q = k1', { c: 'key', size: 34 });
    VEC('c2-read', fq + 0.04, 0.08, { x: 2080, y: -1225, vals: [1, 0], role: 'key', orient: 'row', cell: CL });
    D('c2-read', fq + 0.1, 0.5, arrow(2065, -1190, 1978, -1190, 'ink', 3));
    const fr = W('c2-read', 'first');
    D('c2-read', fr, 0.4, rect(SP.x - 6, SP.y - 5, 2 * CL + 12, CL + 8, 'quiet', 2.6), { fade: [['c2-read', fr + 0.12, 0, 0.3]] });
    D('c2-read', fr + 0.13, 0.4, rect(SP.x - 6, SP.y + CL - 3, 2 * CL + 12, CL + 8, 'quiet', 2.6), { fade: [['c2-read', fr + 0.25, 0, 0.3]] });
    D('c2-read', fr + 0.1, 0.3, arrow(SP.x + CL, SP.y + 2 * CL + 8, SP.x + CL, SP.y + 2 * CL + 56, 'ink', 2.4));
    const fo = W('c2-read', 'three');
    VEC('c2-read', fo - 0.06, 0.1, { x: SP.x + CL - 30, y: SP.y + 2 * CL + 66, vals: [3, 1], role: 'value', cell: 70 });
    D('c2-read', fo + 0.02, 0.5, ell(SP.x + CL, SP.y + 2 * CL + 136, 110, 180, 'value', 2.6)); }

  region('c2-read-aha', { x: 1150, y: -1610, w: 1500, h: 800 });
  { const f = W('c2-read-aha', 'exactly');
    T('c2-read-aha', f, SP.x + CL + 70, SP.y + 2 * CL + 150, '=', { size: 44 });
    T('c2-read-aha', f + 0.04, SP.x + CL + 110, SP.y + 2 * CL + 150, 'v1', { c: 'value', size: 40, bold: true });
    D('c2-read-aha', f + 0.08, 0.5, ell(G1.x - 64, G1.y + CL, 96, 200, 'value', 2.4));
    EQ('c2-read-aha', 0.45, 0.2, { x: 2130, y: -1010, size: 34, runs: [['write: ', 'quiet'], ['S += ', 'ink'], ['v', 'value'], [' k', 'key', null, null, { sup: 'T' }]] });
    EQ('c2-read-aha', 0.68, 0.15, { x: 2130, y: -945, size: 34, runs: [['read: ', 'quiet'], ['S q', 'ink']] }); }

  // c2 derivation, written under the c1 attention sketch
  region('c2-erase-softmax', { x: -260, y: -1300, w: 1320, h: 880 });
  const EQS = 46, L1 = -830, L2 = -700, L3 = -590; let L2E;
  { const f = 0.05, er = W('c2-erase-softmax', 'erase'), gone = [['c2-erase-softmax', er + 0.08, 0.18, 0.8]];
    const a = EQ('c2-erase-softmax', f, 0.12, { x: -200, y: L1, size: EQS, runs: [['o', 'ink'], sub('t', 'ink', null), [' = ', 'ink'], ['Σ', 'ink'], sub('j≤t', 'ink')] });
    const nx = a.right + 16;
    const num = EQ('c2-erase-softmax', f + 0.12, 0.1, { x: nx + 170, y: L1 - 26, size: 38, a: 'middle', fade: gone, runs: [['exp(', 'ink'], ['q', 'ink'], sub('t', 'ink', null, 'T'), [' k', 'key'], sub('j', 'key'), [')', 'ink']] });
    D('c2-erase-softmax', f + 0.2, 0.4, line(nx, L1 - 12, nx + 340, L1 - 12, 'ink', 2.2), { fade: gone });
    EQ('c2-erase-softmax', f + 0.22, 0.12, { x: nx + 170, y: L1 + 36, size: 38, a: 'middle', fade: gone, runs: [['Σ', 'ink'], sub('l', 'ink'), [' exp(', 'ink'], ['q', 'ink'], sub('t', 'ink', null, 'T'), [' k', 'key'], sub('l', 'key'), [')', 'ink']] });
    EQ('c2-erase-softmax', f + 0.34, 0.06, { x: nx + 356, y: L1, size: EQS, runs: [['v', 'value'], sub('j', 'value')] });
    T('c2-erase-softmax', f + 0.36, nx + 170, L1 + 84, 'softmax weight', { c: 'quiet', size: 26, a: 'middle', fade: gone });
    // the eraser rubs out the fraction
    D('c2-erase-softmax', er, 0.9, path(`M ${nx - 4} ${L1 - 40} l 40 50 l 30 -50 l 40 50 l 30 -50 l 40 50 l 30 -50 l 40 50 l 30 -50 l 40 50 l 30 -50 l 40 50`, 'quiet', 5), { fade: [['c2-erase-softmax', er + 0.3, 0.15, 0.6]] });
    D('c2-erase-softmax', er, 0.3, rect(nx + 250, L1 - 120, 90, 40, 'quiet', 2), { slide: [-230, 0, 'c2-erase-softmax', er, 0.9], fade: [['c2-erase-softmax', er + 0.3, 0, 0.4]] });
    const fl = W('c2-erase-softmax', 'weighted');
    L2E = EQ('c2-erase-softmax', fl - 0.06, 0.3, { x: -200, y: L2, size: EQS, runs: [['o', 'ink'], sub('t', 'ink'), [' = ', 'ink'], ['Σ', 'ink'], sub('i', 'ink'), [' v', 'value'], sub('i', 'value'), [' (', 'ink'], ['k', 'key'], sub('i', 'key', null, 'T'), [' q', 'ink', null, 'q'], sub('t', 'ink'), [')', 'ink']] }); }

  region('c2-regroup', { x: -260, y: -900, w: 1320, h: 600 });
  { const f = W('c2-regroup', 'slide');
    const l3 = EQ('c2-regroup', f, 0.4, { x: -200 + 102, y: L3, size: EQS, runs: [['= (', 'ink'], ['Σ', 'ink', null, 'sum'], sub('i', 'ink'), [' v', 'value'], sub('i', 'value'), [' k', 'key'], sub('i', 'key', 'kend', 'T'), [') ', 'ink'], ['q', 'ink', null, 'q'], sub('t', 'ink')] });
    D('c2-regroup', W('c2-regroup', 'query'), 0.7, path(`M ${L2E.ids.q.cx + 6} ${L2 + 18} Q ${(L2E.ids.q.cx + l3.ids.q.cx) / 2 + 40} ${(L2 + L3) / 2 - 10} ${l3.ids.q.cx + 6} ${L3 - 42}`, 'quiet', 2));
    const fu = W('c2-regroup', 'left');
    D('c2-regroup', fu, 0.6, path(`M ${l3.ids.sum.x - 4} ${L3 + 30} L ${l3.ids.kend.right + 20} ${L3 + 30}`, 'ink', 2.6));
    region('c2-fold', { x: -260, y: -900, w: 1320, h: 700 });
    const fs = W('c2-fold', 'page');
    EQ('c2-fold', fs, 0.1, { x: (l3.ids.sum.x + l3.ids.kend.right) / 2 + 8, y: L3 + 88, size: EQS, a: 'middle', runs: [['= S', 'ink'], sub('t', 'ink')] });
    EQ('c2-fold', 0.72, 0.12, { x: 470, y: L3 + 88, size: 32, runs: [['memory  O(Ld) → O(d', 'quiet'], ['2', 'quiet', 'sup'], [')', 'quiet']] }); }
  // the card stack folds into the fixed page (cards ghost via cardFade at c2-fold 0.42..0.75)
  region('c2-fold-stack', { x: -1760, y: -1520, w: 1460, h: 880 });
  D('c2-fold', 0.78, 0.8, path(`M ${STX + CW + 10} ${STB - 200} Q -1180 -1250 ${BX - 14} ${BY + BC}`, 'ink', 2.6), { fade: [['c6-recap', 0, 0.3, 0.5]] });
  D('c2-fold', 0.86, 0.3, arrowHead(BX - 40, BY + BC + 10, BX - 14, BY + BC, 'ink', 2.6), { fade: [['c6-recap', 0, 0.3, 0.5]] });

  region('c2-name', { x: -260, y: -700, w: 1320, h: 560 });
  { const f = W('c2-name', 'add');
    EQ('c2-name', f - 0.08, 0.35, { x: -200, y: -400, size: EQS, runs: [['S', 'ink'], sub('t', 'ink'), [' = ', 'ink'], ['S', 'ink'], sub('t-1', 'ink'), [' + ', 'ink'], ['v', 'value'], sub('t', 'value'), [' k', 'key'], sub('t', 'key', null, 'T')] });
    const fr = W('c2-name', 'read');
    EQ('c2-name', fr, 0.2, { x: -200, y: -320, size: EQS, runs: [['o', 'ink'], sub('t', 'ink'), [' = ', 'ink'], ['S', 'ink'], sub('t', 'ink'), [' q', 'ink'], sub('t', 'ink')] });
    T('c2-name', W('c2-name', 'linear'), 420, -400, 'linear attention', { font: 'title', size: 40 });
    T('c2-name', Math.min(0.62, fr + 0.1), -200, -250, 'simplified: no normalisation or feature map (paper §2.1)', { c: 'quiet', size: 24 }); }

  // =====================================================================
  // CHAPTER 3: Memories collide
  // =====================================================================
  const OC = { x: 3150, y: -1150 }, UR = 200;
  region('c3-orth', { x: 2860, y: -1480, w: 900, h: 560 });
  { const f = 0.04;
    D('c3-orth', f, 0.8, ring(OC.x, OC.y, 2 * UR, 'quiet', 1.8));
    D('c3-orth', f + 0.02, 0.4, line(OC.x - UR - 30, OC.y, OC.x + UR + 30, OC.y, 'edge', 1.4), { sfx: null });
    D('c3-orth', f + 0.03, 0.4, line(OC.x, OC.y + UR + 30, OC.x, OC.y - UR - 30, 'edge', 1.4), { sfx: null });
    T('c3-orth', f + 0.06, OC.x, OC.y - UR - 50, 'keys normalised to length 1', { c: 'quiet', size: 26, a: 'middle' });
    const fk = W('c3-orth', 'keys');
    D('c3-orth', fk, 0.5, arrowHead(OC.x, OC.y, OC.x + UR, OC.y, 'key', 3.4));
    T('c3-orth', fk + 0.02, OC.x + UR - 10, OC.y + 40, 'k1', { c: 'key', size: 32, bold: true });
    const fp = W('c3-orth', 'perpendicular');
    const k2fade = [['c3-tilt', 0.12, 0.2, 0.6]];
    D('c3-orth', fp - 0.04, 0.5, arrowHead(OC.x, OC.y, OC.x, OC.y - UR, 'key', 3.4), { fade: k2fade });
    T('c3-orth', fp - 0.02, OC.x - 16, OC.y - UR + 20, 'k2', { c: 'key', size: 32, bold: true, a: 'end', fade: k2fade });
    const fsh = W('c3-orth', 'shadow');
    D('c3-orth', fsh, 0.3, dot(OC.x, OC.y, 14, 'error'), { fade: k2fade });
    EQ('c3-orth', fsh + 0.05, 0.12, { x: 3420, y: -1310, size: 32, fade: [['c3-tilt', W('c3-tilt', 'zero') - 0.02, 0, 0.3]], runs: [['k1', 'key'], [' · ', 'ink'], ['k2', 'key'], [' = 0', 'ink']] });
    MAT('c3-orth', W('c3-orth', 'clean'), 0.08, { x: 3520, y: -1230, M: [[3, 1], [1, 4]], cell: CL, label: 'S', cellFx: Object.fromEntries(['0,0', '0,1', '1,0', '1,1'].map(k => [k, { fade: [['c3-tilt', W('c3-tilt', 'read') - 0.03, 0, 0.3]] }])) }); }

  region('c3-tilt', { x: 2860, y: -1480, w: 1000, h: 563 });
  { const ft = W('c3-tilt', 'tilt'), k2 = [OC.x + 0.6 * UR, OC.y - 0.8 * UR];
    D('c3-tilt', ft, 0.6, raw(() => RC.arc(OC.x, OC.y, 2 * UR + 40, 2 * UR + 40, -Math.PI / 2, -Math.acos(0.6), false, opt({ stroke: C('quiet'), strokeWidth: 1.8 }))));
    D('c3-tilt', ft + 0.06, 0.5, arrowHead(OC.x, OC.y, k2[0], k2[1], 'key', 3.4));
    T('c3-tilt', ft + 0.08, k2[0] + 16, k2[1] + 4, 'k2', { c: 'key', size: 32, bold: true });
    const fo = W('c3-tilt', 'overlap');
    D('c3-tilt', fo, 0.5, dline(k2[0], k2[1] + 6, k2[0], OC.y - 4, 'quiet', 1.8));
    D('c3-tilt', fo + 0.03, 0.5, hatch(OC.x, OC.y - 9, 0.6 * UR, 18, 'error', 4, -41, 1.4));
    EQ('c3-tilt', W('c3-tilt', 'zero'), 0.12, { x: 3420, y: -1310, size: 32, runs: [['k1', 'key'], [' · ', 'ink'], ['k2', 'key'], [' = 0.6', 'ink']] });
    const fr = W('c3-tilt', 'read');
    MAT('c3-tilt', fr, 0.1, { x: 3520, y: -1230, M: [['3.6', '0.8'], ['3.4', '3.2']], cell: CL, inner: false, size: 30 });
    T('c3-tilt', W('c3-tilt', 'wanted'), 3520, -1000, 'want [3, 1]', { c: 'quiet', size: 30 });
    EQ('c3-tilt', W('c3-tilt', 'get'), 0.12, { x: 3520, y: -950, size: 32, runs: [['S k1 = ', 'ink'], ['[3.6, 3.4]', 'value']] }); }

  region('c3-error', { x: 3420, y: -1480, w: 980, h: 600 });
  { const O = { x: 3900, y: -1010 }, s = 75, P = (a, b) => [O.x + a * s, O.y - b * s];
    const f = 0.03;
    D('c3-error', f, 0.4, line(O.x - 10, O.y, O.x + 300, O.y, 'edge', 1.6));
    D('c3-error', f + 0.01, 0.4, line(O.x, O.y + 10, O.x, O.y - 320, 'edge', 1.6), { sfx: null });
    const w = P(3, 1), g = P(3.6, 3.4);
    D('c3-error', f + 0.04, 0.3, ring(w[0], w[1], 18, 'value', 2.2, true));
    T('c3-error', f + 0.05, w[0] + 16, w[1] + 34, '[3, 1]', { c: 'quiet', size: 24 });
    D('c3-error', f + 0.07, 0.3, dot(g[0], g[1], 16, 'value'));
    T('c3-error', f + 0.08, g[0] - 14, g[1] - 16, '[3.6, 3.4]', { c: 'value', size: 24, a: 'end' });
    D('c3-error', f + 0.1, 0.6, arrowHead(w[0], w[1], g[0] - 2, g[1] + 6, 'error', 3));
    T('c3-error', f + 0.14, w[0] + 34, (w[1] + g[1]) / 2 + 10, '[0.6, 2.4]', { c: 'error', size: 28 });
    const fx6 = W('c3-error', 'six');
    D('c3-error', fx6, 0.5, arrowHead(O.x, O.y, ...P(1, 4), 'value', 1.6), { fade: [['c3-error', fx6, 0.45, 0.1]] });
    D('c3-error', fx6 + 0.06, 0.5, arrowHead(O.x, O.y, ...P(0.6, 2.4), 'value', 3.2));
    T('c3-error', fx6 + 0.02, P(1, 4)[0] + 12, P(1, 4)[1] + 10, 'v2', { c: 'value', size: 26 });
    const e = EQ('c3-error', fx6 + 0.1, 0.2, { x: 3880, y: -930, size: 30, runs: [['[0.6, 2.4]', 'error'], [' = ', 'ink'], ['0.6', 'ink', null, 'c'], [' × ', 'ink'], ['[1, 4]', 'value']] });
    T('c3-error', fx6 + 0.2, e.right + 14, -930, '(v2)', { c: 'value', size: 30 });
    D('c3-error', W('c3-error', 'dragged') - 0.03, 0.5, ell(e.ids.c.cx + 3, e.ids.c.y + 20, 50, 42, 'error', 2.6)); }

  region('c3-formula', { x: 2860, y: -1000, w: 1500, h: 400 });
  { const f = 0.05;
    const e = EQ('c3-formula', f, 0.5, { x: 3000, y: -790, size: 54, runs: [['S', 'ink'], [' k', 'key'], sub('j', 'key'), [' = ', 'ink'], ['v', 'value', null, 'vj'], sub('j', 'value'), [' + ', 'ink'], ['Σ', 'error', null, 's0'], sub('i≠j', 'error'), [' (', 'error'], ['k', 'key', null, 'kk0'], sub('i', 'key', null, 'T'), [' k', 'key'], sub('j', 'key', 'kk1'), [') ', 'error'], ['v', 'value'], sub('i', 'value', 'e1')] });
    const fe = W('c3-formula', 'weighted');
    const x1 = e.ids.s0.x - 4, x2 = e.ids.e1.right + 6, yb = -745;
    D('c3-formula', fe - 0.1, 0.6, path(`M ${x1} ${yb} Q ${x1} ${yb + 18} ${x1 + 20} ${yb + 18} L ${(x1 + x2) / 2 - 14} ${yb + 18} Q ${(x1 + x2) / 2} ${yb + 18} ${(x1 + x2) / 2} ${yb + 34} Q ${(x1 + x2) / 2} ${yb + 18} ${(x1 + x2) / 2 + 14} ${yb + 18} L ${x2 - 20} ${yb + 18} Q ${x2} ${yb + 18} ${x2} ${yb}`, 'error', 2.6));
    T('c3-formula', fe - 0.05, (x1 + x2) / 2, yb + 76, 'retrieval error', { c: 'error', size: 32, a: 'middle' });
    T('c3-formula', Math.min(0.92, fe + 0.08), (e.ids.kk0.x + e.ids.kk1.right) / 2, -856, '0.6 in our toy', { c: 'quiet', size: 24, a: 'middle' }); }

  const O3 = { x: 3150, y: -280 }, U3 = 210;
  const ang = [0, 60, 120].map(a => a * Math.PI / 180), K3 = ang.map(a => [O3.x + U3 * Math.cos(a), O3.y - U3 * Math.sin(a)]);
  region('c3-third', { x: 2860, y: -640, w: 800, h: 450 });
  { toy('c3-third', 0.02, 2880, -625);
    D('c3-third', 0.03, 0.6, rect(2930, -540, 450, 300, 'quiet', 1.6));
    const fk = [0, 0, W('c3-third', 'third')];
    K3.forEach(([x, y], i) => { const f = i < 2 ? Math.min(0.7, 0.32 + 0.12 * i) : fk[2];
      D('c3-third', f, 0.5, arrowHead(O3.x, O3.y, x, y, 'key', 3.2));
      T('c3-third', f + 0.02, x + [14, 12, -14][i], y + [10, -4, -4][i], `k${i + 1}`, { c: 'key', size: 30, bold: true, a: i === 2 ? 'end' : 'start' }); });
    D('c3-third', fk[2] + 0.06, 0.4, raw(() => RC.arc(O3.x, O3.y, 110, 110, -Math.PI / 3, 0, false, opt({ stroke: C('quiet'), strokeWidth: 1.8 }))), { sfx: null });
    D('c3-third', fk[2] + 0.08, 0.4, raw(() => RC.arc(O3.x, O3.y, 150, 150, -2 * Math.PI / 3, -Math.PI / 3, false, opt({ stroke: C('quiet'), strokeWidth: 1.8 }))), { sfx: null });
    T('c3-third', fk[2] + 0.1, O3.x + 66, O3.y - 22, '60°', { c: 'quiet', size: 22 });
    T('c3-third', fk[2] + 0.12, O3.x, O3.y - 96, '60°', { c: 'quiet', size: 22, a: 'middle' }); }

  region('c3-mix', { x: 2860, y: -640, w: 1620, h: 600 });
  const reads = [[1, 0.5, -0.5], [0.5, 1, 0.5], [-0.5, 0.5, 1]];
  const CHX = i => 3500 + i * 320, CB = -300, BH = 130, BW3 = 64;
  { const fm = W('c3-mix', 'mixture');
    reads.forEach((r, i) => { const f = 0.03 + i * 0.08;
      EQ('c3-mix', f, 0.08, { x: CHX(i) + 96, y: -580, size: 30, a: 'middle', runs: [['v' + (i + 1), 'value'], [' = [' + [0, 1, 2].map(j => (j === i ? 1 : 0)).join(', ') + ']', 'value']] });
      const fr = (i === 1 ? W('c3-mix', 'middle') : fm + 0.02 + i * 0.04);
      EQ('c3-mix', fr, 0.05, { x: CHX(i) + 96, y: -530, size: 30, a: 'middle', runs: [['read ', 'ink'], ['k' + (i + 1), 'key']] });
      D('c3-mix', fr + 0.01, 0.3, line(CHX(i) - 8, CB, CHX(i) + 3 * BW3 + 8, CB, 'quiet', 1.6), { sfx: null });
      r.forEach((v, j) => { const h = Math.abs(v) * BH, yy = v >= 0 ? CB - h : CB, bx = CHX(i) + j * BW3 + 5; const ff = fr + 0.02 + j * 0.03;
        D('c3-mix', ff, 0.3, hatch(bx, yy, BW3 - 10, h, 'value', 5, -41, 1.4), { sfx: j ? null : 'sketch' });
        D('c3-mix', ff, 0.3, rect(bx, yy, BW3 - 10, h, j === i ? 'value' : 'error', j === i ? 1.6 : 2.6), { sfx: null });
        T('c3-mix', ff + 0.01, bx + (BW3 - 10) / 2, v >= 0 ? yy - 8 : yy + h + 24, v === 1 ? '1' : (v > 0 ? '0.5' : '-0.5'), { size: 26, a: 'middle', halo: true, sfx: null }); }); });
    T('c3-mix', W('c3-mix', 'half'), CHX(1) + 96, CB + 110, 'want [0, 1, 0]', { c: 'quiet', size: 26, a: 'middle' }); }

  region('c3-bound', { x: 4440, y: -640, w: 1000, h: 563 });
  { const f = W('c3-bound', 'at');
    EQ('c3-bound', 0.04, 0.2, { x: 4470, y: -560, size: 30, runs: [['d', 'ink'], [' dimensions → at most ', 'ink'], ['d', 'ink'], [' perpendicular keys', 'key']] });
    const fr = W('c3-bound', 'real');
    T('c3-bound', fr, 4470, -420, 'd = 128 or 256', { size: 32 });
    D('c3-bound', fr + 0.15, 0.5, arrow(4700, -428, 4790, -360, 'quiet', 2.2));
    const fl = W('c3-bound', 'long');
    D('c3-bound', fl, 0.6, paper(4800, -380, 600, 170, 'quiet', 1.8));
    for (let i = 0; i < 4; i++) for (let j = 0; j < 9; j++) D('c3-bound', fl + 0.03 + (i * 9 + j) * 0.005, 0.15, line(4820 + j * 64, -340 + i * 36, 4820 + j * 64 + 30 + ((i + j) % 3) * 8, -340 + i * 36, 'quiet', 2), { sfx: null });
    T('c3-bound', Math.min(0.9, fl + 0.12), 5100, -170, 'tokens: far more than d', { c: 'quiet', size: 28, a: 'middle' }); }

  region('c3-quote', { x: 2860, y: -640, w: 1560, h: 720 });
  { const extra = [15, 32, 48, 78, 96, 110, 138, 152, 168, 24, 70, 130];
    extra.forEach((a, i) => { const r = a * Math.PI / 180, L = U3 * (0.8 + 0.2 * ((i * 7) % 3) / 2); D('c3-quote', 0.05 + i * 0.03, 0.3, arrowHead(O3.x, O3.y, O3.x + L * Math.cos(r), O3.y - L * Math.sin(r), 'key', 1.6), { sfx: i % 4 ? null : 'sketch' }); });
    reads.forEach((r, i) => D('c3-quote', 0.45 + i * 0.05, 0.5, hatch(CHX(i) - 14, CB - 160, 3 * BW3 + 28, 240, 'quiet', 11, 30, 1.0), { sfx: null }));
    T('c3-quote', W('c3-quote', 'eagleman'), 2900, 20, 'D. Eagleman, Livewired, via Songlin Yang, DeltaNet Explained', { c: 'quiet', size: 26 }); }

  // =====================================================================
  // CHAPTER 4: Erase, then write
  // =====================================================================
  const S4 = { x: -1650, y: 1170 }, C4 = 70;
  region('c4-setup', { x: -1760, y: 1090, w: 1100, h: 619 });
  { toy('c4-setup', 0.02, -1740, 1100);
    MAT('c4-setup', 0.05, 0.12, { x: S4.x, y: S4.y, M: [[3, 0], [1, 0]], cell: C4, label: '', size: 30 });
    T('c4-setup', 0.06, S4.x + C4, S4.y - 14, 'S', { size: 36, a: 'middle', bold: true });
    EQ('c4-setup', W('c4-setup', 'holds'), 0.12, { x: S4.x, y: S4.y + 2 * C4 + 44, size: 30, runs: [['k1', 'key'], [' → ', 'ink'], ['[3, 1]', 'value']] });
    const fn = W('c4-setup', 'new');
    D('c4-setup', fn, 0.4, paper(-1380, 1160, 330, 140, 'ink', 2), { slide: [500, 0, 'c4-setup', fn, 0.9] });
    T('c4-setup', fn + 0.005, -1360, 1210, 'k1', { c: 'key', size: 32, bold: true, slide: [500, 0, 'c4-setup', fn, 0.9], d: 0.2 });
    T('c4-setup', fn + 0.005, -1360, 1270, 'new value [0, 2]', { c: 'value', size: 30, slide: [500, 0, 'c4-setup', fn, 0.9], d: 0.3 }); }

  const COLA = -1700, COLB = -1170, HY = 1440;
  region('c4-blur', { x: -1760, y: 1090, w: 1300, h: 731 });
  { const f = W('c4-blur', 'plain');
    T('c4-blur', f, COLA, HY, 'just add', { size: 34, bold: true });
    D('c4-blur', f + 0.04, 0.3, line(COLA, HY + 10, COLA + 130, HY + 10, 'ink', 2), { sfx: null });
    EQ('c4-blur', W('c4-blur', 'piles'), 0.15, { x: COLA, y: HY + 70, size: 34, runs: [['[3, 1]', 'value'], [' + ', 'ink'], ['[0, 2]', 'value']] });
    const fr = W('c4-blur', 'three');
    T('c4-blur', fr, COLA, HY + 135, '= [3, 3]', { size: 36, c: 'quiet' });
    D('c4-blur', fr + 0.06, 0.5, hatch(COLA + 30, HY + 100, 120, 50, 'quiet', 4, 20, 1.3), { sfx: null });
    T('c4-blur', W('c4-blur', 'neither'), COLA + 180, HY + 138, '?', { c: 'error', size: 44, bold: true }); }

  region('c4-predict', { x: -1760, y: 1090, w: 1300, h: 731 });
  { const f = W('c4-predict', 'better');
    T('c4-predict', f, COLB, HY, 'correct', { size: 34, bold: true });
    D('c4-predict', f + 0.04, 0.3, line(COLB, HY + 10, COLB + 116, HY + 10, 'ink', 2), { sfx: null });
    const fr = W('c4-predict', 'read');
    const e = EQ('c4-predict', fr, 0.12, { x: COLB, y: HY + 70, size: 34, runs: [['S k1 = ', 'ink'], ['[3, 1]', 'value', null, 'v']] });
    D('c4-predict', fr + 0.1, 0.5, ell(e.ids.v.cx + 4, e.ids.v.y + 22, e.ids.v.w + 14, 54, 'value', 2.4));
    EQ('c4-predict', Math.min(0.88, fr + 0.16), 0.1, { x: COLB, y: HY + 125, size: 28, runs: [['v_old', 'value'], [": the page's own guess", 'quiet']] }); }

  const O4 = { x: -1170, y: 1950 }, s4 = 100, P4 = (a, b) => [O4.x + a * s4, O4.y - b * s4];
  const pOld = P4(3, 1), pNew = P4(0, 2), pMid = P4(1.5, 1.5);
  region('c4-error', { x: -1300, y: 1400, w: 900, h: 620 });
  { const f = W('c4-error', 'compare');
    D('c4-error', f, 0.4, line(O4.x - 10, O4.y, O4.x + 340, O4.y, 'edge', 1.6));
    D('c4-error', f + 0.01, 0.4, line(O4.x, O4.y + 10, O4.x, O4.y - 240, 'edge', 1.6), { sfx: null });
    D('c4-error', f + 0.04, 0.3, ring(...pOld, 20, 'value', 2.2, true));
    T('c4-error', f + 0.05, pOld[0] + 18, pOld[1] + 36, 'says [3, 1]', { c: 'quiet', size: 24 });
    const fs = W('c4-error', 'should');
    D('c4-error', fs, 0.3, dot(...pNew, 18, 'value'));
    T('c4-error', fs + 0.02, pNew[0] + 20, pNew[1] - 30, 'should say [0, 2]', { c: 'value', size: 24 });
    const fe = W('c4-error', 'error');
    D('c4-error', fe - 0.1, 0.6, arrowHead(pOld[0] - 8, pOld[1] - 3, pNew[0] + 12, pNew[1] + 4, 'error', 3));
    T('c4-error', fe, (pOld[0] + pNew[0]) / 2 + 30, (pOld[1] + pNew[1]) / 2 + 70, 'error [-3, 1]', { c: 'error', size: 28, a: 'end' }); }

  const DB = { cx: -560, cy: 1610, r: 100 };
  region('c4-beta', { x: -1300, y: 1400, w: 960, h: 620 });
  { const f = W('c4-beta', 'dial');
    const n0 = W('c4-beta', 'zero'), n1 = W('c4-beta', 'one'), nh = W('c4-beta', 'half');
    DIAL('c4-beta', f, { cx: DB.cx, cy: DB.cy, r: DB.r, role: 'beta', label: 'β', needles: [['c4-beta', n0, 0, 'c4-beta', n1], ['c4-beta', n1, 1, 'c4-beta', nh], ['c4-beta', nh, 0.5]] });
    const mk = (fr, p, until) => D('c4-beta', fr, 0.5, dot(p[0], p[1], 20, 'beta'), { fade: until ? [['c4-beta', until, 0, 0.3]] : undefined });
    mk(f + 0.03, pOld, n1);
    D('c4-beta', n0 + 0.02, 0.2, line(pOld[0] - 6, pOld[1] - 14, pOld[0] + 6, pOld[1] + 14, 'beta', 2), { fade: [['c4-beta', n0 + 0.1, 0.4, 0.4]], sfx: null });
    mk(n1 + 0.03, pNew, nh);
    D('c4-beta', n1 + 0.05, 0.2, line(pNew[0] - 6, pNew[1] - 14, pNew[0] + 6, pNew[1] + 14, 'beta', 2), { fade: [['c4-beta', n1 + 0.12, 0.4, 0.4]], sfx: null });
    mk(nh + 0.03, pMid);
    D('c4-beta', nh + 0.03, 0.2, line(pMid[0] - 6, pMid[1] - 14, pMid[0] + 6, pMid[1] + 14, 'beta', 2), { sfx: null });
    T('c4-beta', nh + 0.06, pMid[0] + 20, pMid[1] - 40, '[1.5, 1.5]', { c: 'beta', size: 28, a: 'middle' }); }

  region('c4-reveal', { x: -1760, y: 1380, w: 1460, h: 780 });
  { const f = W('c4-reveal', 'correct');
    const e = EQ('c4-reveal', f, 0.12, { x: COLB, y: 2050, size: 36, runs: [['S k1 = ', 'ink'], ['[0, 2]', 'value', null, 'v']] });
    D('c4-reveal', W('c4-reveal', 'exactly'), 0.5, ell(e.ids.v.cx + 4, e.ids.v.y + 24, e.ids.v.w + 14, 60, 'value', 3), { sfx: 'reveal' });
    T('c4-reveal', W('c4-reveal', 'blur'), COLA, HY + 190, 'a blur', { c: 'quiet', size: 28 });
    T('c4-reveal', f + 0.06, COLB + 270, 2050, 'with β = 1', { c: 'beta', size: 26 }); }

  // the delta rule, top margin of chapter 4
  const EY = 900;
  region('c4-eq-erase', { x: -1760, y: 720, w: 1150, h: 360 });
  let dr;
  { const f = W('c4-eq-erase', 'old');
    dr = EQ('c4-eq-erase', f - 0.05, 0.1, { x: -1700, y: EY, size: 54, runs: [['S', 'ink'], sub('t', 'ink'), [' = ', 'ink'], ['S', 'ink', null, 'S1'], sub('t-1', 'ink')] });
    const fw = W('c4-eq-erase', 'wiped');
    const b2 = EQ('c4-eq-erase', fw - 0.1, 0.25, { x: dr.right + 2, y: EY, size: 54, runs: [['(', 'ink', null, 'p0'], ['I', 'ink', null, null, { font: 'title' }], [' − ', 'ink'], ['β', 'beta'], sub('t', 'beta'), [' k', 'key'], sub('t', 'key'), [' k', 'key'], sub('t', 'key', 'p1', 'T'), [')', 'ink', null, 'p2']] });
    dr.b2 = b2;
    const ex = (b2.ids.p0.x + b2.ids.p2.right) / 2;
    D('c4-eq-erase', fw, 0.4, () => { const g = document.createElementNS(NS, 'g'); g.appendChild(RC.polygon([[ex - 50, EY - 94], [ex + 30, EY - 124], [ex + 46, EY - 96], [ex - 34, EY - 66]], opt({ stroke: C('quiet'), strokeWidth: 2, fill: C('quiet'), fillStyle: 'hachure', hachureGap: 6 }))); g.appendChild(RC.line(ex - 10, EY - 110, ex + 6, EY - 80, opt({ stroke: C('ink'), strokeWidth: 2 }))); return { node: g, kind: 'path' }; });
    T('c4-eq-erase', W('c4-eq-erase', 'beta'), ex, EY + 70, 'erase', { c: 'quiet', size: 30, a: 'middle' }); }
  region('c4-eq-write', { x: -1760, y: 720, w: 1150, h: 360 });
  { const f = W('c4-eq-write', 'add');
    const w2 = EQ('c4-eq-write', f, 0.25, { x: dr.b2.right + 4, y: EY, size: 54, runs: [[' + ', 'ink'], ['β', 'beta'], sub('t', 'beta'), [' v', 'value'], sub('t', 'value'), [' k', 'key'], sub('t', 'key', 'end', 'T')] });
    dr.right2 = w2.right;
    T('c4-eq-write', W('c4-eq-write', 'strength'), (w2.x + w2.right) / 2 + 10, EY + 70, 'write', { c: 'quiet', size: 30, a: 'middle' });
    const fb = W('c4-eq-write', 'delta');
    D('c4-eq-write', fb - 0.04, 0.7, rect(-1724, EY - 70, w2.right + 1724 + 22, 106, 'ink', 2.6));
    T('c4-eq-write', fb, w2.right + 10, EY - 92, 'delta rule (paper §2.2)', { font: 'title', size: 36, a: 'end' }); }

  // grid deformation along k
  const DC = { x: 470, y: 1090 }, HS = 190, kv = [0.6, -0.8], pv = [-0.8, -0.6];
  region('c4-along-k', { x: 60, y: 720, w: 900, h: 760 });
  { const f = 0.03, ff = W('c4-along-k', 'flattens'), squash = [['c4-along-k', ff + 0.06, 0.18, 0.8]];
    D('c4-along-k', f, 0.5, rect(DC.x - HS, DC.y - HS, 2 * HS, 2 * HS, 'ink', 2), { fade: squash });
    for (let i = 1; i < 6; i++) { D('c4-along-k', f + 0.01 * i, 0.3, line(DC.x - HS + i * 2 * HS / 6, DC.y - HS, DC.x - HS + i * 2 * HS / 6, DC.y + HS, 'quiet', 1.3), { fade: squash, sfx: null }); D('c4-along-k', f + 0.01 * i, 0.3, line(DC.x - HS, DC.y - HS + i * 2 * HS / 6, DC.x + HS, DC.y - HS + i * 2 * HS / 6, 'quiet', 1.3), { fade: squash, sfx: null }); }
    const fk = W('c4-along-k', 'key');
    D('c4-along-k', fk - 0.12, 0.5, arrowHead(DC.x, DC.y, DC.x + kv[0] * 170, DC.y + kv[1] * 170, 'key', 3.6));
    T('c4-along-k', fk - 0.1, DC.x + kv[0] * 170 + 14, DC.y + kv[1] * 170 + 6, 'k = [0.6, 0.8]', { c: 'key', size: 28 });
    const fp = W('c4-along-k', 'perpendicular');
    D('c4-along-k', 0.3, 0.5, arrowHead(DC.x, DC.y, DC.x + pv[0] * 150, DC.y + pv[1] * 150, 'ink', 3.4));
    D('c4-along-k', 0.32, 0.3, ring(DC.x + pv[0] * 150, DC.y + pv[1] * 150, 14, 'ink', 2.4), { sfx: null });
    T('c4-along-k', 0.06, DC.x, DC.y - HS - 30, '', { size: 1, sfx: null });
    EQ('c4-along-k', 0.06, 0.12, { x: DC.x, y: DC.y - HS - 26, size: 34, a: 'middle', runs: [['apply (', 'ink'], ['I', 'ink', null, null, { font: 'title' }], [' − ', 'ink'], ['k', 'key'], [' k', 'key', null, null, { sup: 'T' }], [')', 'ink']] });
    // squashed image: the whole square lands on the perpendicular line through the centre
    const L = HS * 1.4;
    D('c4-along-k', ff + 0.04, 0.8, line(DC.x - pv[0] * L, DC.y - pv[1] * L, DC.x + pv[0] * L, DC.y + pv[1] * L, 'quiet', 9));
    D('c4-along-k', ff + 0.1, 0.3, arrowHead(DC.x, DC.y, DC.x + pv[0] * 150, DC.y + pv[1] * 150, 'ink', 3.4), { sfx: null });
    T('c4-along-k', ff + 0.14, DC.x + pv[0] * 150 - 20, DC.y + pv[1] * 150 + 10, 'pinned', { size: 28, a: 'end' });
    [[-1, -1], [1, -1], [1, 1], [-1, 1]].forEach(([sx, sy], i) => { const px = DC.x + sx * HS, py = DC.y + sy * HS; const d = (px - DC.x) * kv[0] + (py - DC.y) * kv[1];
      D('c4-along-k', ff + 0.02 + i * 0.02, 0.6, arrowHead(px, py, px - d * kv[0] * 0.9, py - d * kv[1] * 0.9, 'quiet', 1.8), { sfx: null }); });
    EQ('c4-along-k', Math.min(0.85, fp + 0.04), 0.1, { x: 120, y: 1400, size: 30, runs: [['along ', 'ink'], ['k', 'key'], [': ×0', 'ink']] });
    EQ('c4-along-k', Math.min(0.9, fp + 0.1), 0.1, { x: 120, y: 1446, size: 30, runs: [['across ', 'ink'], ['k', 'key'], [': ×1', 'ink']] }); }

  region('c4-survive', { x: 1000, y: 720, w: 800, h: 760 });
  { toy('c4-survive', 0.02, 1010, 740);
    const f = W('c4-survive', 'perpendicular');
    MAT('c4-survive', f - 0.1, 0.1, { x: 1060, y: 860, M: [[3, 1], [1, 4]], cell: CL, label: 'S', labelSize: 40 });
    T('c4-survive', f, 1140, 1065, 'keys [1, 0], [0, 1]', { c: 'quiet', size: 24, a: 'middle' });
    const fr = W('c4-survive', 'rewriting');
    EQ('c4-survive', fr, 0.1, { x: 1405, y: 810, size: 26, a: 'middle', runs: [['edit ', 'ink'], ['k1', 'key'], [' → ', 'ink'], ['[0, 2]', 'value']] });
    D('c4-survive', fr + 0.03, 0.4, arrow(1250, 940, 1450, 940, 'ink', 2.6));
    MAT('c4-survive', fr + 0.06, 0.1, { x: 1500, y: 860, M: [[0, 1], [2, 4]], cell: CL, numRole: (i, j) => (j === 0 ? 'value' : 'ink') });
    const e = EQ('c4-survive', Math.min(0.8, fr + 0.2), 0.08, { x: 1500, y: 1110, size: 30, runs: [['S k1 = ', 'ink'], ['[0, 2]', 'value', null, 'v']] });
    D('c4-survive', Math.min(0.85, fr + 0.26), 0.4, ell(e.ids.v.cx + 4, e.ids.v.y + 20, e.ids.v.w + 14, 48, 'value', 2.4));
    const fu = W('c4-survive', 'untouched');
    EQ('c4-survive', fu - 0.12, 0.08, { x: 1500, y: 1180, size: 30, runs: [['S k2 = ', 'ink'], ['[1, 4]', 'value']] });
    D('c4-survive', fu - 0.02, 0.4, () => { const g = document.createElementNS(NS, 'g'); g.appendChild(RC.circle(1730, 1158, 18, opt({ stroke: C('ink'), strokeWidth: 2, fill: C('quiet'), fillStyle: 'solid' }))); g.appendChild(RC.line(1730, 1167, 1724, 1196, opt({ stroke: C('ink'), strokeWidth: 2.4 }))); return { node: g, kind: 'path' }; }); }

  // gradient descent view, beside the boxed equation
  region('c4-gd', { x: -1760, y: 700, w: 1700, h: 420 });
  { const f = W('c4-gd', 'gradient');
    D('c4-gd', f - 0.1, 0.8, path('M -560 760 Q -470 1010 -330 1010 Q -200 1010 -120 800', 'ink', 2.4));
    D('c4-gd', f - 0.02, 0.3, ring(-512, 852, 30, 'ink', 2.6));
    D('c4-gd', f + 0.06, 0.4, arrowHead(-496, 875, -446, 935, 'beta', 2.6));
    D('c4-gd', f + 0.1, 0.3, dot(-428, 957, 28, 'ink'));
    T('c4-gd', Math.min(0.9, f + 0.14), -340, 1050, 'one step downhill', { c: 'quiet', size: 24, a: 'middle' }); }

  region('c4-gd-parts', { x: -720, y: 1040, w: 720, h: 660 });
  { const fl = W('c4-gd-parts', 'loss');
    EQ('c4-gd-parts', fl, 0.15, { x: -660, y: 1140, size: 40, runs: [['L = ½ ', 'ink'], ['‖', 'error'], ['S ', 'ink'], ['k', 'key'], [' − ', 'error'], ['v', 'value'], ['‖', 'error'], ['2', 'ink', 'sup']] });
    const fs = W('c4-gd-parts', 'slope');
    EQ('c4-gd-parts', fs, 0.2, { x: -660, y: 1220, size: 40, runs: [['slope = ', 'ink'], ['(', 'error'], ['S ', 'ink'], ['k', 'key'], [' − ', 'error'], ['v', 'value'], [')', 'error'], [' k', 'key', null, null, { sup: 'T' }]] });
    const fb = W('c4-gd-parts', 'learning');
    D('c4-gd-parts', fb - 0.08, 0.6, arrow(DB.cx + 20, DB.cy - DB.r - 44, -470, 1326, 'beta', 2.6));
    EQ('c4-gd-parts', fb - 0.02, 0.1, { x: -660, y: 1300, size: 40, runs: [['β', 'beta'], [' = learning rate', 'beta']] }); }

  region('c4-gd-frozen', { x: 60, y: 1520, w: 1700, h: 600 });
  { const f = W('c4-gd-frozen', 'page');
    D('c4-gd-frozen', f, 0.6, rect(120, 1600, 680, 440, 'ink', 2.2));
    EQ('c4-gd-frozen', f + 0.03, 0.1, { x: 150, y: 1670, size: 40, runs: [['S', 'ink'], [': changes every token', 'ink']] });
    const seq = [[[3, 0], [1, 0]], [[3, 1], [1, 4]], [[0, 1], [2, 4]], [[0, 0.5], [2, 2]]];
    const fstep = W('c4-gd-frozen', 'one');
    D('c4-gd-frozen', f + 0.05, 0.4, rect(380, 1720, 160, 160, 'ink', 2.2));
    D('c4-gd-frozen', f + 0.06, 0.3, line(380, 1800, 540, 1800, 'quiet', 1.3), { sfx: null });
    D('c4-gd-frozen', f + 0.06, 0.3, line(460, 1720, 460, 1880, 'quiet', 1.3), { sfx: null });
    const cyc = i => f + 0.08 + i * 0.1;
    seq.forEach((M, k) => M.forEach((r, i) => r.forEach((v, j) => T('c4-gd-frozen', cyc(k), 420 + j * 80, 1774 + i * 80, fmt(v), { size: 34, a: 'middle', sfx: null, d: 0.15, fade: k < 3 ? [['c4-gd-frozen', cyc(k + 1) - 0.005, 0, 0.12]] : undefined }))));
    T('c4-gd-frozen', cyc(1), 460, 1990, 'token by token', { c: 'quiet', size: 32, a: 'middle' });
    const fm = W('c4-gd-frozen', 'weights');
    D('c4-gd-frozen', fm - 0.04, 0.6, rect(900, 1600, 680, 440, 'ink', 2.2));
    T('c4-gd-frozen', fm, 930, 1670, 'model weights: frozen', { size: 40 });
    D('c4-gd-frozen', fm + 0.02, 0.5, hatch(1080, 1720, 320, 160, 'quiet', 12, -41, 1.2), { sfx: null });
    D('c4-gd-frozen', fm + 0.02, 0.5, rect(1080, 1720, 320, 160, 'ink', 2), { sfx: null });
    const fz = W('c4-gd-frozen', 'frozen');
    D('c4-gd-frozen', fz - 0.04, 0.5, () => { const g = document.createElementNS(NS, 'g'); g.appendChild(RC.rectangle(1205, 1800, 70, 56, opt({ stroke: C('ink'), strokeWidth: 2.4, fill: K.look.background, fillStyle: 'solid' }))); g.appendChild(RC.arc(1240, 1800, 46, 56, Math.PI, 2 * Math.PI, false, opt({ stroke: C('ink'), strokeWidth: 2.6 }))); g.appendChild(RC.circle(1240, 1826, 10, opt({ stroke: C('ink'), fill: C('ink'), fillStyle: 'solid' }))); return { node: g, kind: 'path' }; }); }

  // =====================================================================
  // CHAPTER 5: Learning to forget
  // =====================================================================
  const P5 = { x: 2120, y: 820, s: 360 }, PC = { x: P5.x + P5.s / 2, y: P5.y + P5.s / 2 };
  const stale = [[20, 150], [45, 120], [70, 160], [100, 135], [128, 150], [160, 120], [200, 140], [235, 155], [270, 125], [300, 150], [330, 140], [-10, 130]];
  const pageFade = [['c5-gate', 0.12, 0.45, 1.2]];
  region('c5-weak', { x: 2000, y: 740, w: 1150, h: 647 });
  { const f = 0.03;
    D('c5-weak', f, 0.5, rect(P5.x, P5.y, P5.s, P5.s, 'ink', 2.4), { fade: pageFade });
    T('c5-weak', f + 0.01, P5.x, P5.y - 16, 'S', { size: 36, bold: true });
    stale.forEach(([a, L], i) => { const r = a * Math.PI / 180; D('c5-weak', f + 0.02 + i * 0.012, 0.3, arrowHead(PC.x, PC.y, PC.x + L * Math.cos(r), PC.y - L * Math.sin(r), 'key', 1.6), { sfx: i % 4 ? null : 'sketch', fade: (i === 3 || i === 9 ? [['c5-weak', 0.82, 0.12, 0.5]] : []).concat(pageFade) }); });
    [[2170, 860, 90, 60], [2330, 900, 80, 70], [2200, 1040, 110, 60], [2350, 1060, 70, 60]].forEach(([x, y, w, h], i) => D('c5-weak', f + 0.2 + i * 0.02, 0.3, hatch(x, y, w, h, 'quiet', 5, 25, 1.3), { sfx: null, fade: pageFade }));
    // token timeline with a topic switch
    D('c5-weak', 0.3, 0.6, line(2080, 1260, 3080, 1260, 'edge', 2));
    for (let i = 0; i < 25; i++) D('c5-weak', 0.32 + i * 0.006, 0.1, line(2100 + i * 40, 1250, 2100 + i * 40, 1270, 'edge', 1.6), { sfx: null });
    const ft = W('c5-weak', 'topic');
    D('c5-weak', ft - 0.06, 0.4, line(2580, 1200, 2580, 1330, 'ink', 6), { slide: [-440, 0, 'c5-weak', ft - 0.04, 1.0] });
    T('c5-weak', ft + 0.04, 2600, 1222, 'new topic', { size: 30 });
    for (let i = 0; i < 8; i++) D('c5-weak', ft + 0.1 + i * 0.03, 0.15, line(2620 + i * 40, 1280, 2620 + i * 40, 1305, 'ink', 2.4), { sfx: i ? null : 'sketch' });
    T('c5-weak', 0.85, 2620, 1350, 'one edit per token', { c: 'quiet', size: 26 }); }

  region('c5-gate', { x: 2000, y: 740, w: 1150, h: 647 });
  { const fa = W('c5-gate', 'fades');
    T('c5-gate', fa - 0.05, 2075, PC.y + 22, 'α', { c: 'gate', size: 72, a: 'middle', bold: true });
    T('c5-gate', fa - 0.03, 2075, PC.y + 66, '×', { c: 'gate', size: 36, a: 'middle' });
    const fd = W('c5-gate', 'chosen');
    for (let i = 0; i < 5; i++) { const x = 2610 + i * 96;
      D('c5-gate', fd - 0.15 + i * 0.02, 0.3, rect(x, 800, 70, 48, 'ink', 1.8), { sfx: i ? null : 'sketch' });
      DIAL('c5-gate', fd - 0.12 + i * 0.03, { cx: x + 35, cy: 930, r: 30, role: 'gate', ticks: false, needles: [['c5-gate', fd + i * 0.03, [0.9, 0.95, 0.15, 0.8, 0.55][i]]] }); }
    T('c5-gate', fd - 0.1, 2595, 922, 'α', { c: 'gate', size: 34, a: 'end' });
    T('c5-gate', fd - 0.1, 2597, 935, 't', { c: 'gate', size: 22 });
    const fe = Math.min(0.62, fd + 0.12);
    EQ('c5-gate', fe, 0.25, { x: 2600, y: 1060, size: 40, runs: [['S', 'ink'], sub('t', 'ink'), [' = ', 'ink'], ['α', 'gate'], sub('t', 'gate'), [' S', 'ink'], sub('t-1', 'ink'), [' + ', 'ink'], ['v', 'value'], sub('t', 'value'), [' k', 'key'], sub('t', 'key', null, 'T')] });
    T('c5-gate', Math.min(0.72, fe + 0.2), 2600, 1110, 'Mamba2, simplified (paper §2.1)', { c: 'quiet', size: 24 }); }

  region('c5-decay', { x: 3160, y: 740, w: 640, h: 560 });
  { const O = { x: 3210, y: 1160 }, sx = 50, sy = 110, f = 0.03;
    D('c5-decay', f, 0.4, line(O.x - 10, O.y, O.x + 10 * sx + 20, O.y, 'edge', 1.6));
    D('c5-decay', f + 0.01, 0.4, line(O.x, O.y + 10, O.x, O.y - 3.3 * sy, 'edge', 1.6), { sfx: null });
    T('c5-decay', f + 0.02, O.x - 12, O.y - 3 * sy + 8, '3', { c: 'quiet', size: 24, a: 'end' });
    T('c5-decay', f + 0.02, O.x, O.y + 32, '0', { c: 'quiet', size: 24, a: 'middle' });
    T('c5-decay', f + 0.03, O.x + 10 * sx, O.y + 32, '10 steps', { c: 'quiet', size: 24, a: 'middle' });
    const a9 = [3.0, 2.7, 2.43, 2.187, 1.9683, 1.7715, 1.5943, 1.4349, 1.2914, 1.1623, 1.046];
    const a5 = [3.0, 1.5, 0.75, 0.375, 0.1875, 0.0938, 0.0469, 0.0234, 0.0117, 0.0059, 0.0029];
    const f9 = W('c5-decay', 'nine');
    a9.forEach((v, i) => D('c5-decay', f9 + 0.012 * i, 0.15, dot(O.x + i * sx, O.y - v * sy, 15, 'gate'), { sfx: i ? null : 'sketch' }));
    T('c5-decay', f9 + 0.06, O.x + 4 * sx, O.y - 2.25 * sy - 10, 'α = 0.9', { c: 'gate', size: 28 });
    T('c5-decay', W('c5-decay', 'ten'), O.x + 10 * sx + 8, O.y - 1.05 * sy + 48, '0.9¹⁰ ≈ 0.35', { c: 'gate', size: 28, a: 'end' });
    const f5 = W('c5-decay', 'half');
    a5.forEach((v, i) => D('c5-decay', f5 + 0.012 * i, 0.15, ring(O.x + i * sx, O.y - v * sy, 14, 'gate', 2), { sfx: i ? null : 'sketch' }));
    T('c5-decay', f5 + 0.05, O.x + 3 * sx - 10, O.y - 0.95 * sy, 'α = 0.5', { c: 'gate', size: 28 }); }

  region('c5-uniform', { x: 3800, y: 740, w: 760, h: 560 });
  { toy('c5-uniform', 0.02, 3820, 760);
    const f = W('c5-uniform', 'number');
    EQ('c5-uniform', f, 0.1, { x: 3830, y: 880, size: 30, runs: [['S k1 = ', 'ink'], ['[3, 1]', 'value']] });
    EQ('c5-uniform', f + 0.06, 0.1, { x: 3830, y: 950, size: 30, runs: [['S k2 = ', 'ink'], ['[1, 4]', 'value']] });
    const fh = W('c5-uniform', 'half');
    D('c5-uniform', fh - 0.04, 0.4, arrow(3890, 990, 3890, 1060, 'gate', 2.6));
    T('c5-uniform', fh - 0.03, 3910, 1035, 'α = 0.5', { c: 'gate', size: 28 });
    const fb = W('c5-uniform', 'shrink');
    T('c5-uniform', fb, 3830, 1110, '[1.5, 0.5]', { c: 'value', size: 30, fade: [['c5-uniform', fb + 0.04, 0.55, 0.5]] });
    T('c5-uniform', fb + 0.04, 3830, 1170, '[0.5, 2]', { c: 'value', size: 30, fade: [['c5-uniform', fb + 0.08, 0.55, 0.5]] });
    T('c5-uniform', W('c5-uniform', 'need'), 4020, 1110, 'still needed', { size: 28 });
    T('c5-uniform', W('c5-uniform', 'stale'), 4020, 1170, 'stale', { c: 'quiet', size: 28 }); }

  region('c5-dimmer', { x: 4580, y: 740, w: 500, h: 520 });
  { const f = 0.04, dim = [['c5-dimmer', 0.62, 0.3, 0.8]];
    D('c5-dimmer', f, 0.6, rect(4620, 800, 420, 380, 'ink', 2.2));
    [4700, 4820, 4940].forEach((x, i) => { D('c5-dimmer', f + 0.06 + i * 0.05, 0.3, line(x, 800, x, 880, 'ink', 1.8), { sfx: null });
      D('c5-dimmer', f + 0.08 + i * 0.05, 0.3, ring(x, 905, 46, 'ink', 2.6), { fade: dim });
      [[-1, 0.4], [0, 1], [1, 0.4], [-0.7, 0.8], [0.7, 0.8]].forEach(([dx, dy], k) => D('c5-dimmer', f + 0.1 + i * 0.05, 0.2, line(x + dx * 32, 905 + dy * 32, x + dx * 52, 905 + dy * 52, 'quiet', 2.4), { fade: dim, sfx: null })); });
    const fk = W('c5-dimmer', 'dimmer');
    D('c5-dimmer', fk, 0.4, ring(4990, 1080, 48, 'gate', 3));
    D('c5-dimmer', fk + 0.05, 0.4, line(4990, 1080, 4974, 1060, 'gate', 3), { sfx: null });
    T('c5-dimmer', fk + 0.06, 4900, 1150, 'one knob', { c: 'gate', size: 26, a: 'end' }); }

  // the two halves, side by side
  const RB = 1530;
  region('c5-two-halves', { x: 2040, y: 1380, w: 1760, h: 420 });
  let deltaRuns;
  { const f = 0.03;
    deltaRuns = [['S', 'ink'], sub('t', 'ink'), [' = ', 'ink'], ['S', 'ink'], sub('t-1', 'ink'), ['(', 'ink'], ['I', 'ink', null, null, { font: 'title' }], [' − ', 'ink'], ['β', 'beta'], sub('t', 'beta'), [' k', 'key'], sub('t', 'key'), [' k', 'key'], sub('t', 'key', null, 'T'), [')', 'ink'], [' + ', 'ink'], ['β', 'beta'], sub('t', 'beta'), [' v', 'value'], sub('t', 'value'), [' k', 'key'], sub('t', 'key', null, 'T')];
    const d = EQ('c5-two-halves', f, 0.15, { x: 2120, y: RB, size: 46, runs: deltaRuns });
    D('c5-two-halves', f + 0.02, 0.6, rect(2090, RB - 66, d.right - 2090 + 30, 220, 'ink', 2.2));
    T('c5-two-halves', f + 0.01, 2100, RB - 80, 'delta rule', { c: 'quiet', size: 30 });
    const m = EQ('c5-two-halves', f + 0.15, 0.12, { x: d.right + 110, y: RB, size: 46, runs: [['S', 'ink'], sub('t', 'ink'), [' = ', 'ink'], ['α', 'gate'], sub('t', 'gate'), [' S', 'ink'], sub('t-1', 'ink'), [' + ', 'ink'], ['v', 'value'], sub('t', 'value'), [' k', 'key'], sub('t', 'key', null, 'T')] });
    D('c5-two-halves', f + 0.17, 0.6, rect(d.right + 80, RB - 66, m.right - d.right - 80 + 30, 220, 'ink', 2.2));
    T('c5-two-halves', f + 0.16, d.right + 90, RB - 80, 'Mamba2', { c: 'gate', size: 30 });
    const fr = W('c5-two-halves', 'rewrite'), fc = W('c5-two-halves', 'clear'), fg = W('c5-two-halves', 'clears'), fp = W('c5-two-halves', 'pick');
    D('c5-two-halves', fr, 0.3, tick(2140, RB + 60, 1, 'value')); T('c5-two-halves', fr + 0.01, 2170, RB + 72, 'rewrites one line', { size: 34 });
    D('c5-two-halves', fc, 0.3, cross(2140, RB + 112)); T('c5-two-halves', fc + 0.01, 2170, RB + 124, "can't clear fast", { size: 34 });
    D('c5-two-halves', fg, 0.3, tick(d.right + 130, RB + 60, 1, 'value')); T('c5-two-halves', fg + 0.01, d.right + 160, RB + 72, 'clears fast', { size: 34 });
    D('c5-two-halves', fp, 0.3, cross(d.right + 130, RB + 112)); T('c5-two-halves', fp + 0.01, d.right + 160, RB + 124, "can't pick a line", { size: 34 }); }

  // Eq. 10: the delta line slides to the centre, the violet dial slips in front of the erase
  const RE = 2000, E10S = 52;
  region('c5-eq10', { x: 2040, y: 1380, w: 1760, h: 760 });
  let e10;
  { const fsl = 0.03, fin = W('c5-eq10', 'slip'), dx0 = 2120 - 2300, dy0 = RB - RE;
    // layout of the final Eq. 10, measured first
    const head = [['S', 'ink'], sub('t', 'ink'), [' = ', 'ink'], ['S', 'ink'], sub('t-1', 'ink'), ['(', 'ink']];
    const ins = [['α', 'gate', null, 'a'], sub('t', 'gate'), ['(', 'gate']];
    const mid = [['I', 'ink', null, null, { font: 'title' }], [' − ', 'ink'], ['β', 'beta', null, 'b0'], sub('t', 'beta'), [' k', 'key'], sub('t', 'key'), [' k', 'key'], sub('t', 'key', 'b1', 'T'), [')', 'ink']];
    const close = [[')', 'gate']];
    const tail = [[' + ', 'ink'], ['β', 'beta'], sub('t', 'beta'), [' v', 'value'], sub('t', 'value'), [' k', 'key'], sub('t', 'key', 'end', 'T')];
    const wIns = measure('α', E10S) + measure('t', E10S * 0.62) + 3 + measure('(', E10S), wClose = measure(')', E10S);
    const sl = (dx) => [dx0 - dx, dy0, 'c5-eq10', fsl, 1.6];
    const A = EQ('c5-eq10', fsl, 0.01, { x: 2300, y: RE, size: E10S, runs: head, slide: sl(0) });
    const B = EQ('c5-eq10', fin, 0.08, { x: A.right, y: RE, size: E10S, runs: ins });
    const M2 = EQ('c5-eq10', fsl, 0.01, { x: B.right, y: RE, size: E10S, runs: mid, slide: [dx0 - wIns, dy0, 'c5-eq10', fsl, 1.6] });
    const Cc = EQ('c5-eq10', fin + 0.08, 0.02, { x: M2.right, y: RE, size: E10S, runs: close });
    const Tl = EQ('c5-eq10', fsl, 0.01, { x: Cc.right, y: RE, size: E10S, runs: tail, slide: [dx0 - wIns - wClose, dy0, 'c5-eq10', fsl, 1.6] });
    // the slid line arrives at the old spacing, then opens up for alpha
    e10 = { A, B, M: M2, C: Cc, T: Tl, x: 2300, right: Tl.right };
    T('c5-eq10', Math.min(0.92, fin + 0.18), Tl.right + 30, RE, 'paper Eq. 10', { c: 'quiet', size: 28 }); }

  region('c5-payoff', { x: 2100, y: 1860, w: 1550, h: 400 });
  { const fa = W('c5-payoff', 'alpha'), fb = W('c5-payoff', 'beta');
    const a = e10.B.ids.a;
    D('c5-payoff', fa, 0.4, line(a.x - 4, RE + 26, e10.B.right, RE + 26, 'gate', 3.4));
    T('c5-payoff', fa + 0.04, a.x - 20, RE + 80, 'how much to fade', { c: 'gate', size: 30, a: 'middle' });
    const b0 = e10.M.ids.b0, b1 = e10.M.ids.b1;
    D('c5-payoff', fb, 0.5, path(`M ${b0.x - 4} ${RE + 20} L ${b0.x - 4} ${RE + 34} L ${b1.right + 4} ${RE + 34} L ${b1.right + 4} ${RE + 20}`, 'beta', 2.8));
    T('c5-payoff', fb + 0.04, (b0.x + b1.right) / 2 + 60, RE + 130, 'which line to rewrite', { c: 'beta', size: 30, a: 'middle' });
    D('c5-payoff', fb + 0.03, 0.3, line((b0.x + b1.right) / 2, RE + 36, (b0.x + b1.right) / 2 + 30, RE + 98, 'beta', 1.8), { sfx: null });
    const fd = W('c5-payoff', 'dials');
    DIAL('c5-payoff', fd - 0.04, { cx: 2190, cy: RE + 10, r: 50, role: 'gate', ticks: false, label: 'α', labelSize: 34, needles: [['c5-payoff', fd, 0.7]] });
    DIAL('c5-payoff', fd, { cx: e10.right + 0, cy: RE + 150, r: 50, role: 'beta', ticks: false, label: 'β', labelSize: 34, needles: [['c5-payoff', fd + 0.04, 0.8]] }); }

  // three runs of the gated delta rule on the same toy page
  const RX = [2250, 2900, 3550], RY = 2480, RC5 = 90;
  region('c5-runs', { x: 2040, y: 2260, w: 1960, h: 640 });
  region('c5-run-a1', { x: 2040, y: 2260, w: 1000, h: 620 });
  { toy('c5-run-a1', 0.02, 2060, 2280);
    const f = W('c5-run-a1', 'same');
    EQ('c5-run-a1', f, 0.1, { x: 2160, y: 2312, size: 32, runs: [['new fact: ', 'ink'], ['k1', 'key'], [' → ', 'ink'], ['[0, 2]', 'value'], ['   β = 1', 'beta']] });
    const fRun = [W('c5-run-a1', 'alpha'), null, null];
    RX.forEach((x, k) => { const b = ['c5-run-a1', 'c5-run-a05', 'c5-run-a0'][k];
      const init = [[3, 1], [1, 4]], after = [[[0, 1], [2, 4]], [[0, 0.5], [2, 2]], [[0, 0], [2, 0]]][k];
      const tf = k === 0 ? W('c5-run-a1', 'delta') : 0.1;
      const cellFx = {}; [0, 1].forEach(i => [0, 1].forEach(j => { if (after[i][j] !== init[i][j]) cellFx[i + ',' + j] = { fade: [[b, tf, 0, 0.3]] }; }));
      MAT('c5-run-a1', f + 0.06 + k * 0.03, 0.06, { x, y: RY, M: init, cell: RC5, size: 36, cellFx });
      DIAL('c5-run-a1', f + 0.06 + k * 0.03, { cx: x + RC5, cy: RY - 34, r: 50, role: 'gate', ticks: false });
      const v = [1, 0.5, 0][k];
      needleOnly(b, k === 0 ? fRun[0] : 0.03, 0.4, { cx: x + RC5, cy: RY - 34, r: 50, role: 'gate', v });
      T(b, k === 0 ? fRun[0] + 0.02 : 0.05, x + 2 * RC5 + 20, RY - 40, 'α = ' + ['1', '0.5', '0'][k], { c: 'gate', size: 34 });
      const ch = []; [0, 1].forEach(i => [0, 1].forEach(j => { if (after[i][j] !== init[i][j]) ch.push([i, j]); }));
      ch.forEach(([i, j], q) => T(b, tf + 0.02 + q * 0.02, x + j * RC5 + RC5 / 2, RY + i * RC5 + RC5 / 2 + 13, fmt(after[i][j]), { size: 36, a: 'middle', halo: true, c: j === 0 ? 'value' : 'ink', sfx: q ? null : 'write', d: 0.3 }));
      const r1 = W(b, ['two', 'exactly', 'written'][k]);
      const e = EQ(b, Math.min(0.75, r1), 0.06, { x, y: RY + 2 * RC5 + 52, size: 32, runs: [['S k1 = ', 'ink'], ['[0, 2]', 'value', null, 'v']] });
      D(b, Math.min(0.8, r1 + 0.05), 0.4, ell(e.ids.v.cx + 4, e.ids.v.y + 18, e.ids.v.w + 14, 44, 'value', 2.2));
      const k2read = ['[1, 4]', '[0.5, 2]', '[0, 0]'][k];
      const r2 = W(b, ['keeps', 'fades', 'wiped'][k]);
      EQ(b, Math.min(0.85, r2), 0.06, { x, y: RY + 2 * RC5 + 108, size: 32, fade: k === 1 ? [[b, Math.min(0.9, r2 + 0.06), 0.55, 0.6]] : undefined, runs: [['S k2 = ', 'ink'], [k2read, 'value']] }); });
    region('c5-run-a05', { x: 2040, y: 2260, w: 1350, h: 640 });
    region('c5-run-a0', { x: 2760, y: 2260, w: 1340, h: 640 });
    const ft = W('c5-run-a0', 'topic');
    D('c5-run-a0', ft - 0.06, 0.5, line(3880, 2400, 3880, 2780, 'ink', 6));
    T('c5-run-a0', ft, 3900, 2440, 'new topic', { size: 32 }); }

  // =====================================================================
  // CHAPTER 6: Does it work?
  // =====================================================================
  region('c6-niah', { x: 5300, y: 740, w: 760, h: 560 });
  { const f = W('c6-niah', 'hides');
    D('c6-niah', f - 0.05, 0.8, path('M 5360 1180 Q 5420 860 5620 840 Q 5820 860 5900 1180 Z', 'ink', 2.2));
    for (let i = 0; i < 6; i++) for (let j = 0; j < 4 - Math.abs(i - 2.5) * 0.6; j++) D('c6-niah', f + (i * 4 + j) * 0.006, 0.15, line(5440 + j * 100 - (i > 2 ? 0 : 0) + (i % 2) * 30, 920 + i * 42, 5500 + j * 100 + (i % 2) * 30, 920 + i * 42, 'quiet', 2), { sfx: null });
    const fn = W('c6-niah', 'fact');
    D('c6-niah', fn, 0.4, () => { const g = document.createElementNS(NS, 'g'); g.appendChild(RC.line(5600, 1062, 5660, 1036, opt({ stroke: C('ink'), strokeWidth: 2.6 }))); g.appendChild(RC.ellipse(5662, 1035, 12, 8, opt({ stroke: C('ink'), strokeWidth: 2 }))); return { node: g, kind: 'path' }; });
    T('c6-niah', W('c6-niah', 'asks'), 5630, 1240, '1.3B-parameter models', { c: 'quiet', size: 28, a: 'middle' }); }

  const CY0 = 1180, CSC = 3.0;
  const DN = ['beta', 'key'], MB = ['gate'], GD = ['gate', 'beta'];
  region('c6-test1', { x: 6040, y: 740, w: 700, h: 600 });
  let ch1, ch2;
  { const f = W('c6-test1', 'first');
    ch1 = CHART('c6-test1', f, { x: 6090, y0: CY0, scale: CSC, title: 'S-NIAH-1, 8K', titleY: 800, bw: 110, gap: 50,
      bars: [{ name: 'DeltaNet', v: 98.8, roles: DN, f: W('c6-test1', 'deltanet') }, { name: 'Mamba2', v: 30.4, roles: MB, f: W('c6-test1', 'mamba') }] }); }
  region('c6-test2', { x: 6740, y: 740, w: 700, h: 600 });
  { const f = W('c6-test2', 'second');
    ch2 = CHART('c6-test2', f, { x: 6790, y0: CY0, scale: CSC, title: 'S-NIAH-2, 4K', titleY: 800, bw: 110, gap: 50,
      bars: [{ name: 'DeltaNet', v: 18.6, roles: DN, f: W('c6-test2', 'beats') + 0.04 }, { name: 'Mamba2', v: 56.2, roles: MB, f: W('c6-test2', 'mamba') }] }); }
  region('c6-child', { x: 6040, y: 740, w: 1400, h: 640 });
  { const f = W('c6-child', 'keeps');
    CHART('c6-child', f, { x: 6090 + 2 * 160, y0: CY0, scale: CSC, bw: 110, gap: 50, bars: [{ name: 'Gated', name2: 'DeltaNet', v: 91.8, roles: GD, f }] });
    CHART('c6-child', f + 0.1, { x: 6790 + 2 * 160, y0: CY0, scale: CSC, bw: 110, gap: 50, bars: [{ name: 'Gated', name2: 'DeltaNet', v: 92.2, roles: GD, f: f + 0.1 }] });
    const fb = W('c6-child', 'both');
    D('c6-child', fb, 0.3, tick(6090 + 320 + 55, CY0 - 91.8 * CSC - 66, 1.2, 'value'));
    D('c6-child', fb + 0.05, 0.3, tick(6790 + 320 + 55, CY0 - 92.2 * CSC - 66, 1.2, 'value'));
    T('c6-child', Math.min(0.9, fb + 0.1), 6740, 1320, 'paper Table 2, 1.3B models', { c: 'quiet', size: 24, a: 'middle' }); }

  region('c6-honest', { x: 5300, y: 1400, w: 1000, h: 760 });
  { const f = W('c6-honest', 'billion');
    T('c6-honest', f - 0.08, 5330, 1480, '1.3B params, 100B tokens, same data', { size: 36, bold: true });
    const base = 50, sc = 60, y0 = 2000, x = 5380, bw = 110, gap = 40;
    const fc = W('c6-honest', 'commonsense');
    const ch = CHART('c6-honest', fc, { x, y0, scale: sc, base, title: 'commonsense avg (Table 3)', titleY: 1580, bw, gap, nameSize: 24, numSize: 26,
      inside: true, bars: [{ name: 'Gated', name2: 'DeltaNet', v: 55.32, roles: GD, f: fc + 0.04 }, { name: 'Mamba2', v: 54.89, roles: MB, f: fc + 0.09 }, { name: 'DeltaNet', v: 52.14, roles: DN, f: fc + 0.14 }, { name: 'Transformer++', v: 52.25, roles: ['quiet'], f: fc + 0.19 }] });
    D('c6-honest', fc + 0.02, 0.3, path(`M ${x - 30} ${y0 - 8} l 10 -10 l 10 10 l 10 -10`, 'edge', 2), { sfx: null });
    T('c6-honest', fc + 0.02, x - 34, y0 + 8, '50', { c: 'quiet', size: 24, a: 'end' });
    T('c6-honest', fc + 0.24, x + 4 * (bw + gap) - gap, y0 + 100, 'axis starts at 50', { c: 'quiet', size: 22, a: 'end' });
    const fj = W('c6-honest', 'only');
    const t0 = y0 - (55.32 - base) * sc, t1 = y0 - (54.89 - base) * sc;
    D('c6-honest', fj - 0.06, 0.4, dline(x, t0, x + 2 * bw + gap + 14, t0, 'beta', 1.8));
    D('c6-honest', fj - 0.02, 0.4, path(`M ${x + 2 * bw + gap + 8} ${t0} L ${x + 2 * bw + gap + 20} ${t0} L ${x + 2 * bw + gap + 20} ${t1} L ${x + 2 * bw + gap + 8} ${t1}`, 'beta', 2.4));
    T('c6-honest', fj + 0.02, x + 2 * bw + gap + 30, (t0 + t1) / 2 + 10, '+0.43', { c: 'beta', size: 26 }); }

  region('c6-recall', { x: 6330, y: 1400, w: 1000, h: 760 });
  const RX6 = 6400, RY6 = 2000, RS6 = 8;
  { const f = W('c6-recall', 'recall');
    CHART('c6-recall', f, { x: RX6, y0: RY6, scale: RS6, title: 'real-world recall avg (Table 4)', titleY: 1580, bw: 100, gap: 40, nameSize: 24, numSize: 26,
      bars: [{ name: 'Transformer++', v: 37.0, label: '37.0', roles: ['quiet'], f: W('c6-recall', 'attention') }, { name: 'Gated', name2: 'DeltaNet', v: 30.6, roles: GD, f: W('c6-recall', 'fixed') }, { name: 'Mamba2', v: 29.8, roles: MB, f: W('c6-recall', 'fixed') + 0.05 }] });
    const fk = W('c6-recall', 'keeps');
        for (let i = 0; i < 3; i++) CARD('c6-recall', fk + i * 0.03, 0.3, { x: RX6 + 20 - i * 3, y: RY6 - 37 * RS6 + 70 - i * 10, w: 60, h: 36, strips: ['key', 'value'] }); }

  region('c6-hybrid', { x: 6330, y: 1400, w: 1620, h: 800 });
  { const fh = W('c6-hybrid', 'hybrid');
    const LX = 7660, LY = 1560, LW = 270, LH = 64;
    [0, 1, 2, 3, 4].forEach(i => { const y = LY + i * (LH + 16), gdn = i % 2 === 0, f = fh + i * 0.04;
      D('c6-hybrid', f, 0.4, rect(LX, y, LW, LH, 'ink', 2.2), { sfx: i ? null : 'sketch' });
      if (gdn) { D('c6-hybrid', f + 0.01, 0.3, rect(LX + 12, y + 12, 40, 40, 'ink', 1.8), { sfx: null }); D('c6-hybrid', f + 0.01, 0.3, line(LX + 32, y + 12, LX + 32, y + 52, 'quiet', 1.2), { sfx: null }); D('c6-hybrid', f + 0.01, 0.3, line(LX + 12, y + 32, LX + 52, y + 32, 'quiet', 1.2), { sfx: null });
        T('c6-hybrid', f + 0.02, LX + 66, y + 42, 'Gated DeltaNet', { size: 24, sfx: null }); }
      else { for (let q = 0; q < 3; q++) CARD('c6-hybrid', f + 0.01 + q * 0.01, 0.2, { x: LX + 12 + q * 3, y: y + 28 - q * 7, w: 40, h: 26, strips: ['key'] });
        D('c6-hybrid', f + 0.04, 0.3, line(LX + 8, y + 12, LX + 62, y + 12, 'ink', 3), { sfx: null });
        T('c6-hybrid', f + 0.02, LX + 76, y + 42, 'attention', { size: 24, sfx: null }); } });
    T('c6-hybrid', W('c6-hybrid', 'last'), LX + LW / 2, LY + 5 * (LH + 16) + 24, 'sliding window, 2K', { size: 26, a: 'middle' });
    const fb = W('c6-hybrid', 'beat');
    D('c6-hybrid', fb - 0.04, 0.5, dline(RX6 - 10, RY6 - 37 * RS6, RX6 + 5 * 140, RY6 - 37 * RS6, 'quiet', 1.6));
    CHART('c6-hybrid', fb, { x: RX6 + 3 * 140, y0: RY6, scale: RS6, bw: 100, gap: 40, nameSize: 24, numSize: 26, bars: [{ name: 'H1', v: 39.0, label: '39.0', roles: GD.concat([]), outline: 'ink', f: fb }, { name: 'H2', v: 40.1, roles: GD, f: fb + 0.06 }] }); }

  region('c6-recap', { x: -1800, y: -1640, w: 9760, h: 4580 });

  region('c6-credits', { x: 5300, y: 2240, w: 1620, h: 660 });
  { const f = 0.04;
    D('c6-credits', f, 0.6, paper(5340, 2300, 1500, 420, 'ink', 2.2));
    T('c6-credits', f + 0.03, 5380, 2380, 'Gated Delta Networks: Improving Mamba2 with Delta Rule', { font: 'title', size: 46 });
    T('c6-credits', W('c6-credits', 'songlin'), 5380, 2460, 'Songlin Yang, Jan Kautz, Ali Hatamizadeh', { size: 38 });
    T('c6-credits', W('c6-credits', 'hatamizadeh'), 5380, 2525, 'ICLR 2025, arXiv 2412.06464', { size: 34, c: 'quiet' });
    T('c6-credits', W('c6-credits', 'deltanet', 0.5), 5380, 2640, "'DeltaNet Explained' blog series, Songlin Yang", { size: 36 });
    T('c6-credits', Math.min(0.9, W('c6-credits', 'blog') + 0.02), 5340, 2790, 'delta rule: Widrow et al. 1960; DeltaNet: Schlag et al. 2021; Yang et al. 2024', { c: 'quiet', size: 30 }); }

  // back to the opening image
  region('c6-payoff-q', { x: -1760, y: -1520, w: 1460, h: 880 });
  const fill1 = [[3, 1], [1, 4]], fill2 = [[0, 0.5], [2, 2]];
  { const f = W('c6-payoff-q', 'page');
    fill1.forEach((r, i) => r.forEach((v, j) => T('c6-payoff-q', f + 0.03 * (i * 2 + j), BX + j * BC + BC / 2, BY + i * BC + BC / 2 + 11, '' + v, { size: 32, a: 'middle', halo: true, sfx: (i + j) ? null : 'write', fade: j === 0 ? [['c6-payoff', W('c6-payoff', 'write') - 0.02, 0, 0.3]] : [['c6-payoff', W('c6-payoff', 'fade') - 0.02, 0, 0.3]], d: 0.3 })));
    D('c6-payoff-q', 0.45, 0.6, path(`M ${BX + 2 * BC + 14} ${BY + 30} l 30 30 l 30 -30 l 30 30 l 30 -30 M ${BX + 2 * BC + 14} ${BY + 80} l 30 30 l 30 -30 l 30 30 l 30 -30`, 'quiet', 4), { fade: [['c6-payoff-q', 0.62, 0, 0.5]] }); }
  region('c6-payoff', { x: -1400, y: -1520, w: 1100, h: 620 });
  { const f = 0.04, EY6 = -1110;
    EQ('c6-payoff', f, 0.28, { x: BX + BC, y: EY6, size: 40, a: 'middle', runs: [['S', 'ink'], sub('t', 'ink'), [' = ', 'ink'], ['S', 'ink'], sub('t-1', 'ink'), ['(', 'ink'], ['α', 'gate'], sub('t', 'gate'), ['(', 'gate'], ['I', 'ink', null, null, { font: 'title' }], [' − ', 'ink'], ['β', 'beta'], sub('t', 'beta'), [' k', 'key'], sub('t', 'key'), [' k', 'key'], sub('t', 'key', null, 'T'), [')', 'ink'], [')', 'gate'], [' + ', 'ink'], ['β', 'beta'], sub('t', 'beta'), [' v', 'value'], sub('t', 'value'), [' k', 'key'], sub('t', 'key', null, 'T')] });
    const fw = W('c6-payoff', 'write'), ff = W('c6-payoff', 'fade');
    D('c6-payoff', fw - 0.04, 0.4, rect(BX - 10, BY - 10, 2 * BC + 20, 2 * BC + 20, 'ink', 3), { fade: [['c6-payoff', fw + 0.06, 0, 0.6]], sfx: null });
    fill2.forEach((r, i) => r.forEach((v, j) => { const ft = j === 0 ? fw : ff; T('c6-payoff', ft + 0.02 * i, BX + j * BC + BC / 2, BY + i * BC + BC / 2 + 11, fmt(v), { size: v === 0.5 ? 26 : 32, a: 'middle', halo: true, c: j === 0 ? 'value' : 'ink', fade: j === 1 ? [['c6-payoff', ft + 0.06, 0.6, 0.6]] : undefined, sfx: (i) ? null : 'write', d: 0.3 }); }));
    D('c6-payoff', Math.min(0.9, W('c6-payoff', 'update')), 0.6, ell(BX + BC, BY + BC, 2 * BC + 70, 2 * BC + 70, 'gate', 3), { sfx: 'reveal' }); }
};
