// Pilot: Gated DeltaNet c4 'Erase, then write'. Art department scene (rebuild after Lalith's notes).
// Map (world units), read top to bottom:
//   recap   (0..1200, 0..675)     page S, write/read memo, leak doodle; then the puzzle and the blur
//   pcc     (0..1300, 760..1490)  'predict / compare / correct' as big highlighted words down the left, plot + beta dial right
//   bigbeta (1500..2140, 850..1210) one huge beta, the check question
//   eqpage  (0..2000, 1700..2825) equation across the top third, worked numbers below-left, margin notes right
// Colour roles (one meaning each): key = k (blue), value = v and read-outs (green), beta = beta (ochre), error = errors / erased (red),
//   ink = S and structure, quiet = pencil notes, edge = axes, mark = the teacher's pen (circles, underlines, pointers, margin notes),
//   hlYellow / hlPink / hlMint = highlighter stripes behind key terms (yellow predict/read, pink compare/erase, mint correct/write).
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
  const EQ = (b, f, span, { x, y, size = 52, a = 'start', runs, fade, slide, dry }) => {
    const items = runs.map(r => { const [s0, c, k, id, ex] = r; const lead = s0.match(/^ */)[0].length, trail = s0.match(/ *$/)[0].length, s = s0.trim(); const fs = k ? size * 0.62 : size; const e = ex || {};
      const font = e.font === 'title' ? K.look.titleFont : null; const w = s ? measure(s, fs, font) : 0, ws = e.sup ? measure(e.sup, size * 0.62) : 0; return { s, c, k, id, e, lead, trail, fs, font, wm: w, w: k === 'sub' ? Math.max(w, ws) : w + (ws ? ws + 3 : 0), ws }; });
    let total = 0; items.forEach(it => { total += it.lead * size * 0.22 + (it.k === 'sub' ? size * 0.05 : 0) + it.w + (it.k ? 3 : 0) + it.trail * size * 0.22 + size * 0.06; });
    let cx = a === 'middle' ? x - total / 2 : a === 'end' ? x - total : x; const x0 = cx, ids = {};
    items.forEach((it, i) => { cx += it.lead * size * 0.22 + (it.k === 'sub' ? size * 0.05 : 0); const yy = it.k === 'sub' ? y + size * 0.24 : it.k === 'sup' ? y - size * 0.4 : y;
      const fb = it.e.b || b, ff = it.e.f != null ? it.e.f : f + span * i / items.length; const o = { c: it.c || 'ink', size: it.fs, fade: it.e.fade || fade, slide: it.e.slide || slide, font: it.e.font };
      if (it.s && !dry) at(fb, ff, Math.max(0.18, Math.min(0.6, it.s.length * 0.12)), fx(txt(cx, yy, it.s, o), o), i % 3 ? null : 'write');
      if (it.e.sup && !dry) { const o2 = { c: it.e.supc || 'ink', size: size * 0.62, fade: o.fade, slide: o.slide }; at(fb, ff + 0.005, 0.2, fx(txt(cx + (it.k === 'sub' ? 0 : it.wm + 3), y - size * 0.4, it.e.sup, o2), o2), null); }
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


  // ---------- pilot additions: the teacher's hand and highlighters ----------
  const W2 = (b, word, from = 0, fb = null, off = 0) => { try { return W(b, word, from, off); } catch (e) { if (fb == null) throw e; return fb; } };
  const clamp = f => Math.max(0, Math.min(0.97, f));
  // highlighter: a wide marker stroke that sweeps left to right (drawn BEFORE the text it sits behind)
  const HL = (b, f, x, y, w, h, role = 'hlYellow', d = 0.45, o = {}) => D(b, f, d, raw(() => { const g = document.createElementNS(NS, 'g');
      const p = RC.line(x, y + h / 2, x + w, y + h / 2 + (o.tilt || 0), { stroke: C(role), strokeWidth: h, roughness: 0.35, bowing: 0.4, disableMultiStroke: true });
      p.querySelectorAll('path').forEach(q => q.setAttribute('stroke-linecap', 'butt')); g.appendChild(p); return g; }), { sfx: null, fade: o.fade });
  // teacher's pen: underline, circle, pointer (all in 'mark')
  const UNDER = (b, f, x1, x2, y, role = 'mark', d = 0.45, o = {}) => D(b, f, d, path(`M ${x1} ${y} Q ${(x1 + x2) / 2} ${y + 7} ${x2} ${y - 3}`, role, 3.4), { fade: o.fade });
  const CIRC = (b, f, cx, cy, w, h, role = 'mark', d = 0.5, o = {}) => D(b, f, d, ell(cx, cy, w, h, role, 3.2), { fade: o.fade, sfx: o.sfx === undefined ? 'sketch' : o.sfx });
  const POINT = (b, f, x1, y1, x2, y2, bend = 60, role = 'mark', d = 0.5, o = {}) => D(b, f, d, () => { const g = document.createElementNS(NS, 'g');
      const mx = (x1 + x2) / 2, my = (y1 + y2) / 2, L = Math.hypot(x2 - x1, y2 - y1), nx = -(y2 - y1) / L, ny = (x2 - x1) / L, cx = mx + nx * bend, cy = my + ny * bend;
      g.appendChild(RC.path(`M ${x1} ${y1} Q ${cx} ${cy} ${x2} ${y2}`, opt({ stroke: C(role), strokeWidth: 3, roughness: 0.7 })));
      const a = Math.atan2(y2 - cy, x2 - cx); for (const s of [-1, 1]) g.appendChild(RC.line(x2, y2, x2 - 20 * Math.cos(a + s * 0.5), y2 - 20 * Math.sin(a + s * 0.5), opt({ stroke: C(role), strokeWidth: 3, roughness: 0.5 })));
      return { node: g, kind: 'path' }; }, { fade: o.fade });
  // rotated hand text (no slide)
  const TR = (b, f, x, y, s, deg, o = {}) => { const sz = Math.max(26, o.size || 32); const d = o.d || Math.min(1.6, Math.max(0.35, s.length * 0.05));
    at(b, f, d, fx(() => { const e = txt(x, y, s, { ...o, size: sz })(); e.node.setAttribute('transform', `rotate(${deg} ${x} ${y})`); return e; }, o), o.sfx === undefined ? 'write' : o.sfx);
    const w = measure(s, sz); return { x, y, w, right: x + w }; };
  const tw = (s, size) => measure(s, size);
  const bandFor = (g, size) => ({ y: g.y + size * 0.42, h: size * 0.55 });   // lower-half highlighter band under an eq piece

  // =====================================================================
  // 1. RECAP (upper left): the page S, write and read, the leak
  // =====================================================================
  region('recap', { x: 0, y: 0, w: 1200, h: 675 });
  const RS = { x: 150, y: 170, c: 110 };
  { const b = 'p-recap', fp = W2(b, 'page', 0, 0.2);
    MAT(b, fp, 0.1, { x: RS.x, y: RS.y, M: [[3, 1], [1, 4]], cell: RS.c, size: 46, label: 'S', labelSize: 60, hatchFn: (i, j, v) => v ? ['value', 'key'] : null });
    T(b, fp + 0.03, RS.x + RS.c / 2, RS.y - 22, 'k1', { c: 'key', size: 34, a: 'middle', sfx: null });
    T(b, fp + 0.04, RS.x + 1.5 * RS.c, RS.y - 22, 'k2', { c: 'key', size: 34, a: 'middle', sfx: null });
    const fw = W2(b, 'write', 0, 0.35), fr = W2(b, 'read', 0, 0.6), fo = W2(b, 'overlapping', 0, 0.8), fl = W2(b, 'leak', fo, 0.9);
    HL(b, fw, 528, 202, tw('write', 42) + 24, 36, 'hlYellow');
    T(b, fw + 0.01, 540, 232, 'write', { size: 42, bold: true });
    EQ(b, fw + 0.04, 0.12, { x: 690, y: 232, size: 46, runs: [['S', 'ink'], [' += ', 'ink'], ['v', 'value'], [' k', 'key', null, null, { sup: 'T', supc: 'key' }]] });
    HL(b, fr, 528, 300, tw('read', 42) + 24, 36, 'hlYellow');
    T(b, fr + 0.01, 540, 330, 'read', { size: 42, bold: true });
    EQ(b, fr + 0.04, 0.08, { x: 690, y: 330, size: 46, runs: [['S', 'ink'], [' q', 'ink']] });
    const O = [700, 610];
    D(b, fo, 0.4, arrowHead(O[0], O[1], O[0] + 250, O[1], 'key', 3));
    D(b, fo + 0.03, 0.4, arrowHead(O[0], O[1], O[0] + 150, O[1] - 200, 'key', 3), { sfx: null });
    D(b, fl - 0.04, 0.4, poly([[O[0] + 40, O[1] - 8], [O[0] + 150, O[1] - 8], [O[0] + 95, O[1] - 110]], 'error', { gap: 6 }), { sfx: null });
    T(b, fl, O[0] + 205, O[1] - 90, 'leak', { c: 'error', size: 40, bold: true }); }

  // the puzzle: key one's column, a new card, a pink question mark
  { const b = 'p-puzzle', fk = W2(b, 'key', 0, 0.2), fc = W2(b, 'changes', 0, 0.45), fu = W2(b, 'update', 0, 0.85);
    CIRC(b, fk, RS.x + RS.c / 2, RS.y + RS.c, 96, 2 * RS.c + 24);
    const sl = [520, 0, b, fc, 0.9];
    D(b, fc, 0.3, paper(800, 40, 330, 130, 'ink', 2), { slide: sl, sfx: 'sketch' });
    T(b, fc + 0.01, 825, 92, 'k1', { c: 'key', size: 36, bold: true, slide: sl, d: 0.2, sfx: null });
    T(b, fc + 0.01, 825, 145, 'new: [0, 2]', { c: 'value', size: 36, slide: sl, d: 0.3, sfx: null });
    TR(b, fu, 1080, 300, '?', 10, { c: 'mark', size: 120, bold: true }); }

  // the blur
  { const b = 'p-blur', fa = W2(b, 'add', 0, 0.15), fr = W2(b, 'three', 0, 0.4), fb = W2(b, 'blur', 0, 0.9);
    TR(b, fa, 70, 478, 'just add', -3, { size: 40, bold: true });
    const e = EQ(b, fa + 0.05, 0.12, { x: 70, y: 560, size: 44, runs: [['[3, 1]', 'value'], [' + ', 'ink'], ['[0, 2]', 'value']] });
    const r = EQ(b, fr, 0.06, { x: e.right + 4, y: 560, size: 44, runs: [[' = ', 'ink'], ['[3, 3]', 'quiet', null, 'r']] });
    const R = r.ids.r; D(b, fr + 0.05, 0.5, hatch(R.x - 6, R.y + 4, R.w + 12, R.h - 4, 'quiet', 5, 25, 1.4), { sfx: null });
    D(b, Math.max(fr + 0.1, fb - 0.12), 0.4, cross(R.right + 40, 545, 1.2));
    TR(b, fb, R.right + 80, 560, 'a blur', -4, { c: 'mark', size: 40 }); }

  // =====================================================================
  // 2. PREDICT, COMPARE, CORRECT (left column of big words, plot right)
  // =====================================================================
  region('pcc', { x: 0, y: 760, w: 1300, h: 731 });
  const O4 = { x: 640, y: 1430 }, U = 105, P = (a, c) => [O4.x + a * U, O4.y - c * U];
  const pOld = P(3, 1), pNew = P(0, 2), pMid = P(1.5, 1.5);
  const DB = { cx: 1160, cy: 1130, r: 78 };
  { const b = 'p-predict', fa = W2(b, 'ask', 0, 0.45), fr = W2(b, 'read', 0, 0.75);
    HL(b, fa, 50, 868, tw('predict', 64) + 28, 46, 'hlYellow', 0.5, { tilt: -4 });
    TR(b, fa + 0.01, 62, 905, 'predict', -1.5, { size: 64, bold: true });
    const e = EQ(b, fr, 0.1, { x: 400, y: 905, size: 50, runs: [['S', 'ink'], [' k', 'key'], sub('1', 'key'), [' = ', 'ink'], ['[3, 1]', 'value', null, 'v']] });
    const v = e.ids.v; CIRC(b, Math.min(0.93, fr + 0.12), v.cx, v.y + 30, v.w + 34, 74);
    T(b, Math.min(0.95, fr + 0.17), v.right + 40, 905, "the page's guess", { c: 'mark', size: 32 }); }
  { const b = 'p-compare', fs = W2(b, 'says', 0, 0.08), fw = W2(b, 'wanted', 0, 0.3), fe = W2(b, 'error', 0, 0.75);
    HL(b, 0.02, 90, 1050, tw('compare', 64) + 28, 46, 'hlPink', 0.5, { tilt: 3 });
    TR(b, 0.03, 102, 1088, 'compare', 1, { size: 64, bold: true });
    D(b, Math.max(0.01, fs - 0.03), 0.4, line(O4.x - 30, O4.y, O4.x + 380, O4.y, 'edge', 1.6), { sfx: null });
    D(b, Math.max(0.02, fs - 0.02), 0.4, line(O4.x, O4.y + 20, O4.x, O4.y - 270, 'edge', 1.6), { sfx: null });
    D(b, fs, 0.3, ring(...pOld, 26, 'value', 2.4, true));
    T(b, fs + 0.02, pOld[0] + 24, pOld[1] + 42, 'guess [3, 1]', { c: 'value', size: 30 });
    D(b, fw, 0.3, dot(...pNew, 22, 'value'));
    T(b, fw + 0.02, pNew[0] + 24, pNew[1] - 24, 'wanted [0, 2]', { c: 'value', size: 30 });
    D(b, fe - 0.12, 0.6, arrowHead(pOld[0] - 12, pOld[1] - 4, pNew[0] + 14, pNew[1] + 5, 'error', 3.4));
    T(b, fe, 850, 1238, 'error [-3, 1]', { c: 'error', size: 32, bold: true }); }
  { const b = 'p-correct', fs = W2(b, 'step', 0, 0.3), fd = W2(b, 'dial', 0, 0.8);
    HL(b, 0.02, 130, 1232, tw('correct', 64) + 28, 46, 'hlMint', 0.5, { tilt: -2 });
    TR(b, 0.03, 142, 1270, 'correct', -1, { size: 64, bold: true });
    D(b, fs, 0.4, dot(...pOld, 22, 'beta'), { fade: [['p-answer', 0.02, 0, 0.3]] });
    DIAL(b, fd, { cx: DB.cx, cy: DB.cy, r: DB.r, role: 'beta', label: 'β', labelSize: 48 }); }

  // =====================================================================
  // 3. ONE HUGE SYMBOL: beta
  // =====================================================================
  region('bigbeta', { x: 1500, y: 850, w: 640, h: 360 });
  { const b = 'p-beta-big', fz = W2(b, 'zero', 0, 0.25), fp = W2(b, 'pencil', 0, 0.8), hard = W2(b, 'hard', 0, 0.65);
    const gone = [['p-question', 0.0, 0.12, 0.5]];
    T(b, 0.0, 1525, 1120, 'β', { c: 'beta', size: 300, d: 0.9 });
    HL(b, fz, 1790, 935, tw('0 to 1', 56) + 26, 40, 'hlMint', 0.4, { fade: gone });
    T(b, fz + 0.01, 1802, 968, '0 to 1', { size: 56, bold: true, fade: gone });
    // pencil doodle pressing on the page
    D(b, fp - 0.08, 0.5, poly([[1830, 1050], [2040, 1000], [2048, 1022], [1838, 1072]], 'beta', { stroke: 'ink', gap: 5 }), { fade: gone });
    D(b, fp - 0.05, 0.3, poly([[1830, 1050], [1838, 1072], [1806, 1072]], 'ink', { stroke: 'ink', gap: 3 }), { fade: gone, sfx: null });
    D(b, fp, 0.5, path('M 1790 1078 Q 1850 1086 1920 1080', 'ink', 6), { fade: gone, sfx: null });
    T(b, hard, 1795, 1140, 'how hard you press', { c: 'mark', size: 32, fade: gone }); }
  { const b = 'p-question', fz = W2(b, 'zero', 0, 0.75);
    T(b, Math.max(0.12, fz - 0.05), 1775, 1110, '= 0 ?', { c: 'mark', size: 130, bold: true, d: 0.8 }); }

  // back on the plot: the dial answers
  { const b = 'p-answer', n0 = W2(b, 'nothing', 0, 0.03), n1 = W2(b, 'one', 0.2, 0.42), nh = W2(b, 'half', n1 + 0.05, 0.7);
    const nd = [['p-answer', n0, 0, 'p-answer', n1], ['p-answer', n1, 1, 'p-answer', nh], ['p-answer', nh, 0.5]];
    nd.forEach(([nb, nf, v, gb, gf]) => { const a = Math.PI * (1.12 + 0.76 * v); D(nb, nf, 0.4, line(DB.cx, DB.cy, DB.cx + (DB.r - 14) * Math.cos(a), DB.cy + (DB.r - 14) * Math.sin(a), 'beta', 3.6), { fade: gf != null ? [[gb, gf, 0.18, 0.4]] : undefined }); });
    D(b, n0 + 0.01, 0.4, dot(...pOld, 22, 'beta'), { fade: [[b, n1, 0.25, 0.4]] });
    D(b, n1 + 0.02, 0.5, dot(...pNew, 30, 'beta'), { fade: [[b, nh, 0.3, 0.4]] });
    D(b, nh + 0.02, 0.5, dot(...pMid, 24, 'beta'));
    T(b, nh + 0.06, pMid[0] - 10, pMid[1] + 58, '[1.5, 1.5]', { c: 'beta', size: 32, a: 'middle', bold: true }); }

  // =====================================================================
  // 4. THE EQUATION PAGE: equation across the top, worked numbers below left, margin notes right
  // =====================================================================
  region('eqpage', { x: 0, y: 1700, w: 2000, h: 1125 });
  const EY = 1850;
  const kTs = (role, id, ex = {}) => ['t', role, 'sub', id, { sup: 'T', supc: role, ...ex }];
  const runsAt = tm => [
    ['S', 'ink', null, 'St', tm.St], ['t', 'ink', 'sub', null, tm.St], [' = ', 'ink', null, null, tm.St],
    ['S', 'ink', null, 'S1', tm.S1], ['t-1', 'ink', 'sub', 'S1s', tm.S1],
    ['(', 'ink', null, 'p0', tm.kk], ['I', 'ink', null, 'I', { ...tm.I, font: 'title' }], [' − ', 'ink', null, null, tm.I],
    ['β', 'beta', null, 'b1', tm.b1], ['t', 'beta', 'sub', 'b1s', tm.b1],
    [' k', 'key', null, 'k1', tm.kk], ['t', 'key', 'sub', null, tm.kk], [' k', 'key', null, 'k2', tm.kk], kTs('key', 'k2s', tm.kk), [')', 'ink', null, 'p1', tm.close],
    [' + ', 'ink', null, 'plus', tm.plus], ['β', 'beta', null, 'b2', tm.b2], ['t', 'beta', 'sub', null, tm.b2],
    [' v', 'value', null, 'v', tm.v], ['t', 'value', 'sub', null, tm.v], [' k', 'key', null, 'k3', tm.k3], kTs('key', 'k3s', tm.k3)];
  const probe = EQ(0, 0, 0, { x: 0, y: 0, size: 100, runs: runsAt({}), dry: true });
  const ES = Math.round(100 * 1240 / probe.w);
  const tm = {};
  { const b = 'p-eq-old'; tm.St = { b: 'p-eq-intro', f: W2('p-eq-intro', 'writes', 0, 0.85) }; tm.S1 = { b, f: W2(b, 'old', 0, 0.55) }; }
  { const b = 'p-eq-kk', f = W2(b, 'times', 0, 0.3); tm.kk = { b, f }; }
  { const b = 'p-eq-erase'; tm.b1 = { b, f: W2(b, 'beta', 0, 0.06) }; tm.I = { b, f: W2(b, 'identity', 0, 0.3) }; tm.close = { b, f: W2(b, 'eraser', 0, 0.65) - 0.03 }; }
  { const b = 'p-eq-write'; tm.plus = { b, f: W2(b, 'add', 0, 0.12) }; tm.b2 = { b, f: W2(b, 'beta', 0, 0.18) }; tm.v = { b, f: W2(b, 'v', tm.b2.f, 0.24) }; tm.k3 = { b, f: W2(b, 'transpose', tm.v.f, 0.3) - 0.03 }; }
  // stagger the pieces that share one moment so they write on in order
  const geo = EQ(0, 0, 0, { x: 70, y: EY, size: ES, runs: runsAt(tm), dry: true }).ids;
  const bracketX1 = geo.p0.x, bracketX2 = geo.p1.right, writeX1 = geo.b2.x, writeX2 = geo.k3s.right + 6;
  // highlighter bands go in first so they sit behind the glyphs
  const eraseLbl = W2('p-eq-erase', 'eraser', 0, 0.65);
  HL('p-eq-erase', eraseLbl, bracketX1 - 8, EY - ES * 0.3, bracketX2 - bracketX1 + 16, ES * 0.5, 'hlPink', 0.6);
  HL('p-eq-write', W2('p-eq-write', 'write', 0, 0.45), writeX1 - 8, EY - ES * 0.3, writeX2 - writeX1 + 16, ES * 0.5, 'hlMint', 0.6);

  const runs = runsAt(tm).map((r, i, arr) => { const ex = r[4]; if (!ex) return r; const same = arr.slice(0, i).filter(q => q[4] && q[4].b === ex.b && q[4].f === ex.f).length; return [r[0], r[1], r[2], r[3], { ...ex, f: ex.f + same * 0.012 }]; });
  const E = EQ(0, 0, 0, { x: 70, y: EY, size: ES, runs });
  const G = E.ids, LB = EY + 100;
  T('p-eq-intro', W2('p-eq-intro', 'paper', 0, 0.75), 70, 1735, 'delta rule, paper §2.2', { c: 'quiet', size: 30, sfx: null });
  // p-eq-old: underline the new page, label the old page
  { const b = 'p-eq-old', fn = W2(b, 'new', 0, 0.08), fo = W2(b, 'old', 0, 0.55);
    UNDER(b, fn, G.St.x - 4, G.St.right + 30, EY + 36);
    T(b, fo + 0.05, G.S1.x + 10, LB, 'old page', { size: 38 }); }
  // p-eq-kk: circle k k^T, point at it
  const kkX1 = G.k1.x + ES * 0.15, kkX2 = G.k2s.right + 4, kkC = (kkX1 + kkX2) / 2;
  { const b = 'p-eq-kk', fk = W2(b, 'times', 0, 0.3), fd = W2(b, 'direction', 0, 0.8);
    const gone = [['p-eq-erase', 0.02, 0, 0.5]];
    CIRC(b, fk + 0.08, kkC, EY - ES * 0.22, kkX2 - kkX1 + 50, ES * 1.25, 'mark', 0.5, { fade: gone });
    POINT(b, fk + 0.12, kkC + 260, 1745, kkC + 60, EY - ES * 0.95, -50, 'mark', 0.5, { fade: gone });
    T(b, fk + 0.14, kkC + 275, 1757, 'this one!', { c: 'mark', size: 36, fade: gone });
    T(b, fd, kkC, LB, "the key's direction", { c: 'key', size: 36, a: 'middle', fade: [['p-eq-erase', W2('p-eq-erase', 'eraser', 0, 0.65) - 0.08, 0, 0.4]] }); }
  // p-eq-erase: the bracket is an eraser
  { const b = 'p-eq-erase', fe = W2(b, 'eraser', 0, 0.65), fo = W2(b, 'only', fe, 0.85);
    T(b, fe + 0.03, (bracketX1 + bracketX2) / 2, LB, 'eraser', { c: 'mark', size: 42, a: 'middle', bold: true });
    T(b, fo, (bracketX1 + bracketX2) / 2, LB + 50, 'wipes along k', { c: 'key', size: 34, a: 'middle' }); }
  // p-eq-write
  { const b = 'p-eq-write', fw = W2(b, 'write', 0, 0.45), fn = W2(b, 'new', fw, 0.6);
    T(b, fn, (writeX1 + writeX2) / 2, LB, 'write', { c: 'mark', size: 42, a: 'middle', bold: true });
    T(b, Math.min(0.92, fn + 0.08), (writeX1 + writeX2) / 2, LB + 50, 'new value under k', { c: 'value', size: 34, a: 'middle' }); }
  // p-eq-name: box the line, big margin words
  { const b = 'p-eq-name', fe = W2(b, 'erase', 0, 0.05), fd = W2(b, 'delta', 0, 0.6);
    D(b, fe, 0.7, rect(E.x - 34, EY - ES * 0.98, E.w + 60, ES * 1.42, 'ink', 3));
    TR(b, fe + 0.05, 1500, 1865, 'erase, then write', -4, { c: 'mark', size: 54, bold: true, d: 1.0 });
    T(b, fd, 1500, 1935, 'the delta rule', { size: 40 }); }

  // ---------- worked numbers, below left ----------
  const CELL = 92, R1 = 2100, R2 = 2365, R3 = 2630, NS_ = 46;
  const lab = (b, f, x, rowTop, runs, span = 0.08) => EQ(b, f, span, { x, y: rowTop + CELL + 16, size: NS_, runs });
  const labW = runs => EQ(0, 0, 0, { x: 0, y: 0, size: NS_, runs, dry: true }).w;
  const kkR = () => [[' k', 'key'], [' k', 'key', null, null, { sup: 'T', supc: 'key' }]];
  let A1, B1, C1, A2, B2, A3;
  { const b = 'p-num-kk', fr = W2(b, 'numbers', 0, 0.12), fk = W2(b, 'key', 0, 0.3), fs = W2(b, 'single', 0, 0.75);
    toy(b, fr, 70, 1995);
    const la = [['S', 'ink'], ['t-1', 'ink', 'sub'], [' =', 'ink']];
    lab(b, fr, 70, R1, la); A1 = 70 + labW(la) + 14;
    MAT(b, fr + 0.02, 0.1, { x: A1, y: R1, M: [[3, 1], [1, 4]], cell: CELL, size: NS_, numRole: (i, j) => 'ink' });
    const lb = [...kkR(), [' =', 'ink']]; const xb = A1 + 2 * CELL + 70;
    lab(b, fk, xb, R1, lb); B1 = xb + labW(lb) + 14;
    MAT(b, fk + 0.08, 0.12, { x: B1, y: R1, M: [[1, 0], [0, 0]], cell: CELL, size: NS_, role: 'key', numRole: (i, j, v) => v ? 'key' : 'quiet' });
    CIRC(b, fs, B1 + CELL / 2, R1 + CELL / 2, 76, 76, 'mark', 0.5);
    POINT(b, fs + 0.04, B1 + 2 * CELL + 30, R1 + 20, G.k2.x + 30, EY + ES * 0.45, 70, 'mark', 0.6); }
  { const b = 'p-num-eraser', fb = W2(b, 'beta', 0, 0.05), fk = W2(b, 'keeps', 0, 0.3), fq = W2(b, 'survives', 0, 0.85);
    const lc = [['I', 'ink', null, null, { font: 'title' }], [' − ', 'ink'], ['β', 'beta'], ...kkR(), [' =', 'ink']]; const xc = B1 + 2 * CELL + 70;
    lab(b, fb, xc, R1, lc); C1 = xc + labW(lc) + 14;
    T(b, fb + 0.04, xc + 120, R1 + 20, 'β = 1', { c: 'beta', size: 38, bold: true });
    HL(b, fk, C1 - 10, R1 - 10, 2 * CELL + 20, 2 * CELL + 20, 'hlPink', 0.5);
    MAT(b, fk, 0.12, { x: C1, y: R1, M: [[0, 0], [0, 1]], cell: CELL, size: NS_, numRole: (i, j, v) => v ? 'ink' : 'quiet' });
    TR(b, fq, A1 + CELL - 14, R1 - 18, '?', 8, { c: 'mark', size: 76, bold: true }); }
  { const b = 'p-num-erased', fm = W2(b, 'multiply', 0, 0.08), fg = W2(b, 'gone', 0, 0.45), fu = W2(b, 'untouched', 0, 0.9);
    const la = [['S', 'ink'], ['t-1', 'ink', 'sub'], ['(', 'ink'], ['I', 'ink', null, null, { font: 'title' }], [' − ', 'ink'], ['β', 'beta'], ...kkR(), [')', 'ink'], [' =', 'ink']];
    lab(b, fm, 70, R2, la, 0.12); A2 = 70 + labW(la) + 14;
    HL(b, Math.max(fm + 0.15, fu - 0.06), A2 + CELL - 6, R2 - 10, CELL + 12, 2 * CELL + 20, 'hlMint', 0.5);
    MAT(b, fm + 0.14, 0.12, { x: A2, y: R2, M: [[0, 1], [0, 4]], cell: CELL, size: NS_, numRole: (i, j) => j === 0 ? 'error' : 'ink', cellFx: { '0,0': { b, f: fg }, '1,0': { b, f: fg + 0.02 } } });
    D(b, fg + 0.03, 0.4, cross(A2 + CELL / 2, R2 + CELL, 2.6, 'error'));
    T(b, fg + 0.06, A2 + CELL / 2, R2 + 2 * CELL + 44, 'gone', { c: 'error', size: 34, a: 'middle' });
    T(b, fu, 1490, 2450, 'untouched!', { c: 'mark', size: 44, bold: true });
    POINT(b, fu + 0.02, 1480, 2418, A2 + 1.5 * CELL + 24, R2 - 14, 40, 'mark', 0.6); }
  { const b = 'p-num-write', fw = W2(b, 'write', 0, 0.1), fd = W2(b, 'drops', 0, 0.6);
    const lb = [[' + ', 'ink'], ['β', 'beta'], [' v', 'value'], [' k', 'key', null, null, { sup: 'T', supc: 'key' }], [' =', 'ink']]; const xb = A2 + 2 * CELL + 50;
    lab(b, fw, xb, R2, lb); B2 = xb + labW(lb) + 14;
    MAT(b, fw + 0.12, 0.12, { x: B2, y: R2, M: [[0, 0], [2, 0]], cell: CELL, size: NS_, numRole: (i, j, v) => v ? 'value' : 'quiet' });
    const l3 = [['S', 'ink'], ['t', 'ink', 'sub'], [' =', 'ink']];
    lab(b, fd, 70, R3, l3); A3 = 70 + labW(l3) + 14;
    MAT(b, fd + 0.03, 0.15, { x: A3, y: R3, M: [[0, 1], [2, 4]], cell: CELL, size: NS_, numRole: (i, j) => j === 0 ? 'value' : 'ink' });
  }
  { const b = 'p-num-read', fr = W2(b, 'read', 0, 0.05), fx_ = W2(b, 'exactly', 0, 0.4), f2 = W2(b, 'two', fx_ + 0.05, 0.75);
    const xr = A3 + 2 * CELL + 70;
    const r1 = EQ(b, fr, 0.0, { x: xr, y: R3 + 62, size: NS_, dry: true, runs: [['S', 'ink'], ['t', 'ink', 'sub'], [' k', 'key'], ['1', 'key', 'sub'], [' = ', 'ink'], ['[0, 2]', 'value', null, 'v']] });
    HL(b, fx_, r1.ids.v.x - 10, R3 + 30, r1.ids.v.w + 20, 46, 'hlYellow', 0.4);
    const rr = EQ(b, fr, 0.1, { x: xr, y: R3 + 62, size: NS_, runs: [['S', 'ink'], ['t', 'ink', 'sub'], [' k', 'key'], ['1', 'key', 'sub'], [' = ', 'ink'], ['[0, 2]', 'value', null, 'v']] });
    CIRC(b, fx_ + 0.02, rr.ids.v.cx + 6, R3 + 46, rr.ids.v.w + 26, 76, 'value', 0.5, { sfx: 'reveal' });
    EQ(b, f2, 0.08, { x: xr, y: R3 + 160, size: NS_, runs: [['S', 'ink'], ['t', 'ink', 'sub'], [' k', 'key'], ['2', 'key', 'sub'], [' = ', 'ink'], ['[1, 4]', 'ink']] });
    // pin: the other memory is held in place
    D(b, f2 + 0.08, 0.3, ring(xr - 34, R3 + 140, 18, 'mark', 2.6), { sfx: null });
    D(b, f2 + 0.09, 0.3, line(xr - 34, R3 + 149, xr - 34, R3 + 172, 'mark', 2.6), { sfx: null });
    // margin: the blur we avoided
    T(b, fx_ + 0.05, 1490, 2700, 'just add: [3, 3]', { c: 'quiet', size: 36 });
    D(b, fx_ + 0.1, 0.4, line(1484, 2690, 1490 + tw('just add: [3, 3]', 36) + 6, 2680, 'error', 3), { sfx: null }); }
  // one-sentence recap: underline the two halves as they are said
  { const b = 'p-recap-eq', fw = W2(b, 'wipe', 0, 0.3), fr = W2(b, 'write', fw, 0.65);
    UNDER(b, fw, bracketX1, bracketX2, EY + ES * 0.42, 'mark', 0.8);
    UNDER(b, fr, writeX1, writeX2, EY + ES * 0.42, 'mark', 0.7); }
  // the twist: gradient descent, in the right margin
  { const b = 'p-twist', fg = W2(b, 'gradient', 0, 0.6), fl = W2(b, 'learning', fg, 0.85), fs = W2(b, 'step', 0, 0.45);
    D(b, Math.max(0.05, fs - 0.12), 0.7, path('M 1490 2040 Q 1560 2230 1700 2236 Q 1840 2230 1930 2060', 'ink', 2.6));
    D(b, fs - 0.04, 0.3, dot(1545, 2150, 26, 'beta'), { fade: [[b, fs + 0.06, 0.25, 0.4]] });
    D(b, fs + 0.02, 0.4, arrowHead(1556, 2168, 1612, 2212, 'mark', 3), { sfx: null });
    D(b, fs + 0.06, 0.3, dot(1628, 2220, 26, 'beta'), { sfx: null });
    HL(b, fg, 1480, 2278, tw('one gradient step', 40) + 24, 38, 'hlYellow', 0.5);
    T(b, fg + 0.01, 1492, 2308, 'one gradient step', { size: 40, bold: true });
    T(b, fl, 1492, 2372, 'β = learning rate', { c: 'beta', size: 40, bold: true }); }
  // payoff
  { const b = 'p-payoff', fl = W2(b, 'learning', 0, 0.2), ft = W2(b, 'trick', 0, 0.85);
    TR(b, fl, 1490, 2790, 'learns as it reads!', -3, { c: 'mark', size: 46, bold: true });
    // the pen ties the three big words to the equation
    POINT(b, Math.min(0.9, ft - 0.1), 470, 1290, 330, EY - ES * 0.9, 80, 'mark', 0.8); }
};
