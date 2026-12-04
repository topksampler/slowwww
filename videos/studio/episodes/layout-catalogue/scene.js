// Layout catalogue: every layout in layouts.js drawn once with Gated DeltaNet sample content.
// Map: 19 frames in a 4-column grid of 2400 x 1400 cells (row-major, layout i at col i%4, row i/4), each frame centred in its cell.
//   Frame size varies with the shot the layout wants (close 1280x720, page 1600x900, wide 1760x990, dense 2000x1125);
//   text comes from s.type, which is scaled by the frame so it reads the same size on screen.
// Colour roles (one meaning each, same as the pilot): key = k (blue), value = v / new values (green), beta = beta (ochre),
//   error = errors, erased (red), gate = alpha (violet), ink = S and structure, quiet = pencil notes, edge = axes,
//   mark = the teacher's pen (circles, pointers, margin notes); hlYellow / hlPink / hlMint = highlighter stripes behind key terms.
window.SCENE = () => {
  const NS = 'http://www.w3.org/2000/svg', CAM = document.getElementById('cam');
  const RC = rough.svg(document.getElementById('s'));
  const HAND = 'Kalam, "WenQuanYi Zen Hei"';

  // ---------- fades (from the pilot) ----------
  if (!K._artfx) { K._artfx = 1; const d0 = K.dimAt;
    K.dimAt = (e, t) => { let o = d0(e, t); if (e.fades) { let m = 1; for (const k of e.fades) { if (t < k.t) break; const p = Math.min(1, (t - k.t) / k.d); m = m + (k.o - m) * p; } o *= m; } return o; }; }
  const fx = (sh, o) => { if (!o || !o.fade) return sh; return () => { const e = sh(); e.fades = o.fade.map(([b, f, op, d]) => ({ t: K.time(b, f), o: op, d: d || 0.6 })).sort((a, c) => a.t - c.t); return e; }; };

  // ---------- drawing helpers (pilot set) ----------
  const measure = (s, size, font) => { const t = document.createElementNS(NS, 'text'); t.setAttribute('font-size', size); t.setAttribute('font-family', font || HAND); t.textContent = s; CAM.appendChild(t); const w = t.getComputedTextLength(); CAM.removeChild(t); return w; };
  const fontOf = o => o.font === 'title' ? K.look.titleFont : null;
  const T = (b, f, x, y, s, o = {}) => { let size = Math.max(26, o.size || 32); if (o.maxW) { const w0 = measure(s, size, fontOf(o)); if (w0 > o.maxW) size = Math.max(26, Math.floor(size * o.maxW / w0)); }
    o = { ...o, size }; const d = o.d || Math.min(0.9, Math.max(0.3, s.length * 0.04));
    let sh = txt(x, y, s, o); if (o.rot) { const s0 = sh; sh = () => { const e = s0(); e.node.setAttribute('transform', `rotate(${o.rot} ${x} ${y})`); return e; }; }
    at(b, f, d, fx(sh, o), o.sfx === undefined ? 'write' : o.sfx);
    const w = measure(s, size, fontOf(o)); const x0 = o.a === 'middle' ? x - w / 2 : o.a === 'end' ? x - w : x;
    return { x: x0, right: x0 + w, w, y, cx: x0 + w / 2, size }; };
  const D = (b, f, d, shape, o = {}) => at(b, f, d, fx(shape, o), o.sfx === undefined ? 'sketch' : o.sfx);
  const raw = fn => () => ({ node: fn(), kind: 'path' });
  const opt = o => Object.assign({ roughness: 1.0, bowing: 1, strokeWidth: 2.2 }, o);
  const rotG = (sh, deg, cx, cy) => () => { const e = sh(); if (deg) e.node.setAttribute('transform', `rotate(${deg} ${cx} ${cy})`); return e; };
  const hatch = (x, y, w, h, role, gap = 7, angle = -41, wt = 1.2) => raw(() => RC.rectangle(x, y, w, h, { stroke: 'none', fill: C(role), fillStyle: 'hachure', hachureGap: gap, hachureAngle: angle, fillWeight: wt, roughness: 0.7 }));
  const blob = (cx, cy, w, h, role, style = 'solid') => raw(() => RC.ellipse(cx, cy, w, h, { stroke: 'none', fill: C(role), fillStyle: style, hachureGap: 6, fillWeight: 1.4, roughness: 1.4 }));
  const dot = (cx, cy, d, role) => raw(() => RC.circle(cx, cy, d, { stroke: C(role), strokeWidth: 1.5, fill: C(role), fillStyle: 'solid', roughness: 0.5 }));
  const ring = (cx, cy, d, role, sw = 2.2, dash) => raw(() => RC.circle(cx, cy, d, opt({ stroke: C(role), strokeWidth: sw, roughness: 0.6, ...(dash ? { strokeLineDash: [6, 6] } : {}) })));
  const dline = (x1, y1, x2, y2, role = 'quiet', sw = 1.8) => raw(() => RC.line(x1, y1, x2, y2, opt({ stroke: C(role), strokeWidth: sw, roughness: 0.6, strokeLineDash: [8, 8] })));
  const dpath = (d, role = 'quiet', sw = 2) => raw(() => RC.path(d, opt({ stroke: C(role), strokeWidth: sw, roughness: 0.6, strokeLineDash: [10, 10] })));
  const paper = (x, y, w, h, role = 'ink', sw = 2, fill) => raw(() => RC.rectangle(x, y, w, h, opt({ stroke: C(role), strokeWidth: sw, fill: fill ? C(fill) : K.look.background, fillStyle: 'solid', roughness: 0.8 })));
  const fmt = v => typeof v === 'string' ? v : '' + (Math.round(v * 100) / 100);
  const tick = (x, y, s = 1, role = 'value') => path(`M ${x - 14 * s} ${y} L ${x - 4 * s} ${y + 12 * s} L ${x + 16 * s} ${y - 14 * s}`, role, 3);
  const cross = (x, y, s = 1, role = 'error') => () => { const g = document.createElementNS(NS, 'g'); g.appendChild(RC.line(x - 13 * s, y - 13 * s, x + 13 * s, y + 13 * s, opt({ stroke: C(role), strokeWidth: 3 }))); g.appendChild(RC.line(x + 13 * s, y - 13 * s, x - 13 * s, y + 13 * s, opt({ stroke: C(role), strokeWidth: 3 }))); return { node: g, kind: 'path' }; };
  const arrowHead = (x1, y1, x2, y2, role, sw = 2.6) => () => { const g = document.createElementNS(NS, 'g'); g.appendChild(RC.line(x1, y1, x2, y2, opt({ stroke: C(role), strokeWidth: sw }))); const a = Math.atan2(y2 - y1, x2 - x1), L_ = 12 + sw * 2; for (const s of [-1, 1]) g.appendChild(RC.line(x2, y2, x2 - L_ * Math.cos(a + s * 0.5), y2 - L_ * Math.sin(a + s * 0.5), opt({ stroke: C(role), strokeWidth: sw, roughness: 0.6 }))); return { node: g, kind: 'path' }; };
  const toy = (b, f, x, y, k = 1) => { D(b, f, 0.3, rect(x, y, 80 * k, 38 * k, 'quiet', 1.6), { sfx: null }); T(b, f + 0.01, x + 40 * k, y + 28 * k, 'TOY', { c: 'quiet', size: 28 * k, a: 'middle', sfx: null }); };
  const HL = (b, f, x, y, w, h, role = 'hlYellow', d = 0.45, o = {}) => D(b, f, d, raw(() => { const g = document.createElementNS(NS, 'g');
      const p = RC.line(x, y + h / 2, x + w, y + h / 2 + (o.tilt || 0), { stroke: C(role), strokeWidth: h, roughness: 0.35, bowing: 0.4, disableMultiStroke: true });
      p.querySelectorAll('path').forEach(q => q.setAttribute('stroke-linecap', 'butt')); g.appendChild(p); return g; }), { sfx: null, fade: o.fade });
  // highlighted word: stripe first, then the word on it
  const HW = (b, f, x, y, s, o = {}, role = 'hlYellow') => { const sz = Math.max(26, o.size || 32), w = measure(s, sz, fontOf(o)), x0 = o.a === 'middle' ? x - w / 2 : o.a === 'end' ? x - w : x;
    HL(b, f, x0 - sz * 0.25, y - sz * 0.62, w + sz * 0.5, sz * 0.72, role, 0.4, { tilt: o.tilt || 0 }); return T(b, f + 0.015, x, y, s, o); };
  const UNDER = (b, f, x1, x2, y, role = 'mark', d = 0.45) => D(b, f, d, path(`M ${x1} ${y} Q ${(x1 + x2) / 2} ${y + 7} ${x2} ${y - 3}`, role, 3.4));
  const CIRC = (b, f, cx, cy, w, h, role = 'mark', d = 0.5, o = {}) => D(b, f, d, ell(cx, cy, w, h, role, 3.2), { sfx: o.sfx === undefined ? 'sketch' : o.sfx });
  const POINT = (b, f, x1, y1, x2, y2, bend = 60, role = 'mark', d = 0.5) => D(b, f, d, () => { const g = document.createElementNS(NS, 'g');
      const mx = (x1 + x2) / 2, my = (y1 + y2) / 2, Ln = Math.hypot(x2 - x1, y2 - y1), nx = -(y2 - y1) / Ln, ny = (x2 - x1) / Ln, cx = mx + nx * bend, cy = my + ny * bend;
      g.appendChild(RC.path(`M ${x1} ${y1} Q ${cx} ${cy} ${x2} ${y2}`, opt({ stroke: C(role), strokeWidth: 3, roughness: 0.7 })));
      const a = Math.atan2(y2 - cy, x2 - cx); for (const s of [-1, 1]) g.appendChild(RC.line(x2, y2, x2 - 20 * Math.cos(a + s * 0.5), y2 - 20 * Math.sin(a + s * 0.5), opt({ stroke: C(role), strokeWidth: 3, roughness: 0.5 })));
      return { node: g, kind: 'path' }; });

  // equation writer: runs = [text, role, 'sub'|'sup'|null, id, {sup, supc, font}]
  const EQ = (b, f, span, { x, y, size = 52, a = 'start', runs, dry }) => {
    const items = runs.map(r => { const [s0, c, k, id, ex] = r; const lead = s0.match(/^ */)[0].length, trail = s0.match(/ *$/)[0].length, s = s0.trim(); const fs = k ? size * 0.62 : size; const e = ex || {};
      const font = e.font === 'title' ? K.look.titleFont : null; const w = s ? measure(s, fs, font) : 0, ws = e.sup ? measure(e.sup, size * 0.62) : 0; return { s, c, k, id, e, lead, trail, fs, wm: w, w: k === 'sub' ? Math.max(w, ws) : w + (ws ? ws + 3 : 0) }; });
    let total = 0; items.forEach(it => { total += it.lead * size * 0.22 + (it.k === 'sub' ? size * 0.05 : 0) + it.w + (it.k ? 3 : 0) + it.trail * size * 0.22 + size * 0.06; });
    let cx = a === 'middle' ? x - total / 2 : a === 'end' ? x - total : x; const x0 = cx, ids = {};
    items.forEach((it, i) => { cx += it.lead * size * 0.22 + (it.k === 'sub' ? size * 0.05 : 0); const yy = it.k === 'sub' ? y + size * 0.24 : it.k === 'sup' ? y - size * 0.4 : y;
      const ff = f + span * i / items.length; const o = { c: it.c || 'ink', size: it.fs, font: it.e.font };
      if (it.s && !dry) at(b, ff, Math.max(0.18, Math.min(0.5, it.s.length * 0.1)), txt(cx, yy, it.s, o), i % 3 ? null : 'write');
      if (it.e.sup && !dry) at(b, ff + 0.005, 0.2, txt(cx + (it.k === 'sub' ? 0 : it.wm + 3), y - size * 0.4, it.e.sup, { c: it.e.supc || 'ink', size: size * 0.62 }), null);
      if (it.id) ids[it.id] = { x: cx, y: y - size * 0.75, w: it.w, h: size, cx: cx + it.w / 2, right: cx + it.w, bottom: y + size * 0.3 };
      cx += it.w + (it.k ? 3 : 0) + it.trail * size * 0.22 + size * 0.06; });
    return { ids, x: x0, right: cx, y, w: cx - x0, cx: (x0 + cx) / 2, top: y - size * 0.85, bottom: y + size * 0.35, size }; };
  const eqFit = (runs, maxW, maxSize) => Math.min(maxSize, Math.floor(100 * maxW / EQ(0, 0, 0, { x: 0, y: 0, size: 100, runs, dry: true }).w));
  const sub = (s, role = 'ink', id, sup) => [s, role, 'sub', id, sup ? { sup, supc: role } : undefined];
  const kT = (role = 'key') => [' k', role, null, null, { sup: 'T', supc: role }];

  // 2-D matrix in graph-paper cells
  const MAT = (b, f, span, { x, y, M, cell = 80, role = 'ink', size, hatchFn, numRole, label, labelSize = 44, sw = 2.4 }) => {
    const n = M.length, m = M[0].length, fs = size || Math.round(cell * 0.45);
    D(b, f, 0.5, rect(x, y, m * cell, n * cell, role, sw));
    for (let i = 1; i < n; i++) D(b, f + span * 0.04, 0.3, line(x, y + i * cell, x + m * cell, y + i * cell, 'quiet', 1.3), { sfx: null });
    for (let j = 1; j < m; j++) D(b, f + span * 0.04, 0.3, line(x + j * cell, y, x + j * cell, y + n * cell, 'quiet', 1.3), { sfx: null });
    const g = { x, y, w: m * cell, h: n * cell, right: x + m * cell, bottom: y + n * cell, cx: x + m * cell / 2, cy: y + n * cell / 2, cellX: j => x + j * cell + cell / 2, cellY: i => y + i * cell + cell / 2 };
    if (label) T(b, f, x - 18, g.cy + labelSize * 0.35, label, { size: labelSize, a: 'end' });
    M.forEach((r, i) => r.forEach((v, j) => { if (v == null) return; const ff = f + span * (0.12 + 0.8 * (i * m + j) / (n * m));
      const hs = hatchFn ? hatchFn(i, j, v) : null; if (hs) hs.forEach((hr, k) => D(b, ff, 0.3, hatch(x + j * cell + 6, y + i * cell + 6, cell - 12, cell - 12, hr, Math.max(6, cell * 0.14), k ? 41 : -41, 0.9), { sfx: null }));
      T(b, ff + 0.005, g.cellX(j), g.cellY(i) + fs * 0.36, fmt(v), { size: fs, a: 'middle', halo: true, c: numRole ? numRole(i, j, v) : 'ink', sfx: null, d: 0.25 }); }));
    return g; };
  // gated delta rule, toy 2x2: S' = a (S - b (S k) k^T) + b v k^T
  const gdn = (S, k, v, a, bb) => { const Sk = S.map(r => r[0] * k[0] + r[1] * k[1]); return S.map((r, i) => r.map((x, j) => Math.round((a * (x - bb * Sk[i] * k[j]) + bb * v[i] * k[j]) * 100) / 100)); };

  // ---------- the catalogue grid ----------
  const SIZE = { close: [1280, 720], page: [1600, 900], wide: [1760, 990], dense: [2000, 1125] };
  const SHOT = ['close', 'dense', 'page', 'page', 'wide', 'page', 'page', 'page', 'dense', 'wide', 'page', 'close', 'page', 'dense', 'page', 'page', 'close', 'wide', 'close'];
  const place = i => { const [w, h] = SIZE[SHOT[i]]; return [{ x: (i % 4) * 2400 + (2400 - w) / 2, y: Math.floor(i / 4) * 1400 + (1400 - h) / 2 }, { w, h }]; };
  const B = K.beats.map(x => x.id);
  const seq = (n, a = 0.22, z = 0.76) => { z = Math.min(z, 0.76); return i => a + (z - a) * i / Math.max(1, n - 1); };

  // =====================================================================
  // 1 hero symbol: alpha, the gate
  { const b = B[0], s = L.region('L01', L.heroSymbol(...place(0))), t = s.type, F = seq(5);
    const g = s.glyph;
    D(b, F(0) - 0.04, 0.6, blob(g.x + g.w * 0.5, g.cy + 10, g.w * 0.9, g.h * 0.8, 'hlPink', 'hachure'), { sfx: null });
    T(b, F(0), g.x + g.w * 0.16, g.baseline, 'α', { c: 'gate', size: g.size, d: 0.9 });
    HW(b, F(1), s.tag.x, L.textY(s.tag, t.heading.size * 1.5), 'the gate', { size: t.heading.size * 1.5, bold: true }, 'hlMint');
    T(b, F(2), s.sub.x, L.textY(s.sub, t.body.size), 'one number per token, 0 to 1', { size: t.body.size, maxW: s.sub.w });
    T(b, F(3), s.scribble.x, L.textY(s.scribble, t.scribble.size), 'how much to keep', { c: 'mark', size: t.scribble.size, bold: true, rot: s.scribble.rot });
    POINT(b, F(4), s.pointer.from.x, s.pointer.from.y, s.pointer.to.x, s.pointer.to.y, -50); }

  // 2 equation banner
  { const b = B[1], s = L.region('L02', L.equationBanner(...place(1))), t = s.type, k = s.k;
    const runs = [['S', 'ink', null, 'St'], sub('t'), [' = ', 'ink'], ['S', 'ink'], sub('t-1'), ['(', 'ink'], ['α', 'gate', null, 'a'], sub('t', 'gate'), ['(', 'ink', null, 'p0'], ['I', 'ink', null, null, { font: 'title' }], [' − ', 'ink'],
      ['β', 'beta'], sub('t', 'beta'), [' k', 'key'], sub('t', 'key'), [' k', 'key'], sub('t', 'key', null, 'T'), [')', 'ink', null, 'p1'], [')', 'ink'], [' + ', 'ink'],
      ['β', 'beta', null, 'b2'], sub('t', 'beta'), [' v', 'value'], sub('t', 'value'), [' k', 'key'], sub('t', 'key', 'k3', 'T')];
    const ES = eqFit(runs, s.banner.w, 90 * k), EY = s.banner.y + s.banner.h * 0.66;
    const geo = EQ(0, 0, 0, { x: s.banner.x, y: EY, size: ES, runs, dry: true }).ids;
    T(b, 0.18, s.source.x, L.textY(s.source, t.note.size), 'the gated delta rule', { c: 'quiet', size: t.note.size, sfx: null });
    HL(b, 0.2, geo.p0.x - 6, EY - ES * 0.28, geo.p1.right - geo.p0.x + 12, ES * 0.48, 'hlPink', 0.4);
    HL(b, 0.2, geo.b2.x - 6, EY - ES * 0.28, geo.k3.right - geo.b2.x + 12, ES * 0.48, 'hlMint', 0.4);
    const E = EQ(b, 0.22, 0.2, { x: s.banner.x, y: EY, size: ES, runs });
    const LY = L.textY(s.under, t.body.size);
    T(b, 0.44, geo.a.cx, LY, 'decay', { c: 'gate', size: t.body.size, a: 'middle', bold: true });
    T(b, 0.47, (geo.p0.x + geo.p1.right) / 2, LY, 'erase', { c: 'error', size: t.body.size, a: 'middle', bold: true });
    T(b, 0.5, (geo.b2.x + geo.k3.right) / 2, LY, 'write', { c: 'value', size: t.body.size, a: 'middle', bold: true });
    // worked example below left
    const W = s.worked, cell = 92 * k, nsz = Math.round(cell * 0.45), S0 = [[3, 1], [1, 4]], S1 = gdn(S0, [1, 0], [0, 2], 0.9, 1);
    toy(b, 0.52, W.x, W.y, k);
    const par = EQ(b, 0.53, 0.06, { x: W.x + 110 * k, y: W.y + 30 * k, size: t.body.size, runs: [['α = 0.9', 'gate'], ['   β = 1', 'beta'], ['   k = [1, 0]', 'key'], ['   v = [0, 2]', 'value']] });
    const my = W.y + 90 * k;
    const l1 = EQ(b, 0.58, 0.04, { x: W.x, y: my + cell + 16 * k, size: t.eq.size * 0.8, runs: [['S', 'ink'], sub('t-1'), [' =', 'ink']] });
    const m1 = MAT(b, 0.6, 0.1, { x: l1.right + 14 * k, y: my, M: S0, cell, size: nsz, hatchFn: () => ['quiet'] });
    D(b, 0.7, 0.4, arrowHead(m1.right + 30 * k, m1.cy, m1.right + 150 * k, m1.cy, 'arrow', 3));
    const l2 = EQ(b, 0.72, 0.04, { x: m1.right + 180 * k, y: my + cell + 16 * k, size: t.eq.size * 0.8, runs: [['S', 'ink'], sub('t'), [' =', 'ink']] });
    const m2 = MAT(b, 0.74, 0.1, { x: l2.right + 14 * k, y: my, M: S1, cell, size: nsz, numRole: (i, j) => j === 0 ? 'value' : 'gate' });
    // margin notes
    const N = s.notes, ms = t.scribble.size * 0.9;
    T(b, 0.62, N[0].x, L.textY(N[0], ms), 'α shrinks all', { c: 'gate', size: ms, bold: true, rot: -3 });
    T(b, 0.66, N[0].x, L.textY(N[0], ms) + ms * 1.2, 'of it a little', { c: 'mark', size: ms * 0.85, rot: -3 });
    T(b, 0.7, N[1].x, L.textY(N[1], ms) + 40 * k, 'β wipes one key', { c: 'beta', size: ms, bold: true, rot: 2, maxW: N[1].w });
    T(b, 0.72, N[2].x, L.textY(N[2], ms) + 40 * k, 'column 1: new!', { c: 'value', size: ms, bold: true, rot: -2, maxW: N[2].w });
    POINT(b, 0.76, N[2].x - 10 * k, L.textY(N[2], ms) + 20 * k, m2.cellX(0) + 30 * k, m2.y - 14 * k, 50);
    CIRC(b, 0.74, m2.cellX(0), m2.cy, cell * 0.9, cell * 2.3, 'mark', 0.4); }

  // 3 two columns
  { const b = B[2], s = L.region('L03', L.twoColumn(...place(2), { split: 0.48 })), t = s.type, F = seq(10, 0.2, 0.86);
    D(b, F(0), 0.5, dline(s.divider.x, s.divider.y1, s.divider.x, s.divider.y2, 'quiet', 2));
    HW(b, F(0), s.headL.x, L.textY(s.headL, t.heading.size), 'delta rule', { size: t.heading.size, bold: true, tilt: -2 }, 'hlPink');
    HW(b, F(1), s.headR.x, L.textY(s.headR, t.heading.size), 'gating', { size: t.heading.size, bold: true, tilt: 2 }, 'hlYellow');
    const rowY = (c, i) => c.y + 60 + i * 120, ic = 34;
    const lrows = [['edits one key', 'key', 1], ['keeps the rest', 'ink', 1], ['slow to forget', 'error', 0]];
    const rrows = [['fades everything', 'gate', 1], ['fast reset', 'ink', 1], ['blurs details', 'error', 0]];
    lrows.forEach(([w, c, ok], i) => { D(b, F(2 + i), 0.3, ok ? tick(s.colL.x + 16, rowY(s.colL, i) - 12) : cross(s.colL.x + 16, rowY(s.colL, i) - 12, 0.9)); T(b, F(2 + i) + 0.01, s.colL.x + 60, rowY(s.colL, i), w, { c, size: t.body.size }); });
    rrows.forEach(([w, c, ok], i) => { D(b, F(5 + i), 0.3, ok ? tick(s.colR.x + 16, rowY(s.colR, i) - 12) : cross(s.colR.x + 16, rowY(s.colR, i) - 12, 0.9)); T(b, F(5 + i) + 0.01, s.colR.x + 60, rowY(s.colR, i), w, { c, size: t.body.size }); });
    // tiny pictures: one column touched vs the whole page faded
    const px = s.colL.x + s.colL.w - 170, py = s.colL.bottom - 150;
    D(b, F(4), 0.3, rect(px, py, 140, 140, 'ink', 2)); D(b, F(4), 0.3, hatch(px + 8, py + 8, 56, 124, 'key', 8), { sfx: null });
    const qx = s.colR.x + s.colR.w - 170;
    D(b, F(7), 0.3, rect(qx, py, 140, 140, 'ink', 2)); D(b, F(7), 0.3, hatch(qx + 8, py + 8, 124, 124, 'gate', 14), { sfx: null });
    HW(b, F(9), s.verdict.cx, L.textY(s.verdict, t.heading.size), 'Gated DeltaNet: both', { size: t.heading.size, bold: true, a: 'middle', c: 'ink' }, 'hlMint'); }

  // 4 before / arrow / after
  { const b = B[3], s = L.region('L04', L.beforeAfter(...place(3))), t = s.type, F = seq(7, 0.2, 0.84);
    const S0 = [[3, 1], [1, 4]], S1 = [[0, 1], [2, 4]];
    T(b, F(0), s.headBefore.x, L.textY(s.headBefore, t.body.size), 'before', { c: 'quiet', size: t.body.size, bold: true });
    const c0 = 120, m0 = MAT(b, F(0), 0.1, { x: s.before.cx - c0, y: s.before.cy - c0, M: S0, cell: c0, hatchFn: () => ['quiet'] });
    T(b, F(1), s.arrowLabel.cx, L.textY(s.arrowLabel, t.note.size + 4), 'erase k1, write v', { c: 'mark', size: t.note.size + 4, a: 'middle', maxW: s.arrowLabel.w + 40 });
    D(b, F(2), 0.5, arrow(s.arrow.x1, s.arrow.y1, s.arrow.x2, s.arrow.y2, 'arrow', 4));
    T(b, F(3), s.headAfter.x, L.textY(s.headAfter, t.heading.size), 'after', { size: t.heading.size, bold: true });
    const c1 = 160, ax = s.after.cx - c1, ay = s.after.cy - c1 + 10;
    HL(b, F(3), ax - 12, ay - 12, c1 + 24, 2 * c1 + 24, 'hlMint', 0.4);
    MAT(b, F(3) + 0.02, 0.12, { x: ax, y: ay, M: S1, cell: c1, numRole: (i, j) => j === 0 ? 'value' : 'ink' });
    T(b, F(5), s.caption.x, L.textY(s.caption, t.note.size), 'one token later', { c: 'quiet', size: t.note.size });
    T(b, F(6), ax + 2 * c1 + 30, ay + 2 * c1 + 60, 'only column 1 moved!', { c: 'mark', size: t.scribble.size * 0.85, bold: true, a: 'end', rot: -3 }); }

  // 5 timeline: alpha along a sentence
  { const b = B[4], s = L.region('L05', L.timeline(...place(4), { n: 6 })), t = s.type, F = seq(14, 0.2, 0.86);
    T(b, F(0), s.title.x, L.textY(s.title, t.title.size), 'α along a sentence', { font: 'title', size: t.title.size });
    D(b, F(0), 0.6, arrowHead(s.axis.x1, s.axis.y, s.axis.x2, s.axis.y, 'edge', 2.4), { sfx: null });
    const toks = ['the', 'cat', 'sat', '.', 'A', 'dog'], al = [0.95, 0.93, 0.94, 0.08, 0.9, 0.92];
    s.stops.forEach((st, i) => { const f = F(1 + i * 2), A = st.above, Bw = st.below;
      D(b, f, 0.3, paper(A.x + 10, A.y + 10, A.w - 20, A.h - 20, i === 3 ? 'mark' : 'ink', 2));
      T(b, f + 0.01, A.cx, A.cy + (i === 3 ? t.heading.size * 0.2 : t.heading.size * 0.35), toks[i], { size: i === 3 ? t.heading.size * 2 : t.heading.size, a: 'middle', bold: i === 3, c: i === 3 ? 'mark' : 'ink' });
      D(b, f, 0.2, dot(st.x, st.y, 14, 'ink'), { sfx: null });
      const bh = al[i] * (Bw.h - 20), bw = 46;
      D(b, f + 0.02, 0.3, rect(Bw.cx - bw / 2, Bw.y, bw, bh, 'gate', 2, null)); D(b, f + 0.025, 0.3, hatch(Bw.cx - bw / 2 + 4, Bw.y + 4, bw - 8, bh - 8, 'gate', 6), { sfx: null });
      T(b, f + 0.03, Bw.cx + bw / 2 + 12, Bw.y + 34, fmt(al[i]), { c: 'gate', size: t.note.size, sfx: null }); });
    const st = s.stops[3]; CIRC(b, F(12), st.x + 30, st.below.y + 24, 190, 110, 'mark', 0.4);
    T(b, F(13), s.note.x, L.textY(s.note, t.scribble.size), 'new sentence: forget!', { c: 'mark', size: t.scribble.size, bold: true, rot: -3 });
    T(b, F(1), s.stops[0].below.x - 10, s.stops[0].below.bottom + 30, 'α', { c: 'gate', size: t.body.size, a: 'end', sfx: null }); }

  // 6 cascade: derivation down the page
  { const b = B[5], s = L.region('L06', L.cascade(...place(5), { n: 4 })), t = s.type, F = seq(8, 0.2, 0.84);
    const lines = [
      [['S', 'ink'], sub('t'), [' = ', 'ink'], ['S', 'ink'], sub('t-1'), [' + ', 'ink'], ['β', 'beta'], [' (', 'ink'], ['v', 'value', null, 'e0'], [' − ', 'ink'], ['S', 'ink'], sub('t-1'), [' k', 'key'], [')', 'ink', null, 'e1'], kT()],
      [[' = ', 'ink'], ['S', 'ink'], sub('t-1'), [' − ', 'ink'], ['β', 'beta'], [' S', 'ink'], sub('t-1'), [' k', 'key'], kT(), [' + ', 'ink'], ['β', 'beta'], [' v', 'value'], kT()],
      [[' = ', 'ink'], ['S', 'ink'], sub('t-1'), ['(', 'ink'], ['I', 'ink', null, null, { font: 'title' }], [' − ', 'ink'], ['β', 'beta'], [' k', 'key'], kT(), [')', 'ink'], [' + ', 'ink'], ['β', 'beta'], [' v', 'value'], kT()],
      [['S', 'ink'], sub('t'), [' = ', 'ink'], ['S', 'ink'], sub('t-1'), [' α', 'gate', null, 'a'], ['(', 'ink'], ['I', 'ink', null, null, { font: 'title' }], [' − ', 'ink'], ['β', 'beta'], [' k', 'key'], kT(), [')', 'ink'], [' + ', 'ink'], ['β', 'beta'], [' v', 'value'], kT()]];
    const sz = Math.min(...lines.map((r, i) => eqFit(r, s.steps[i].w - 40, t.eq.size)));
    const notes = [['guess, then fix', 'mark'], ['open the bracket', 'quiet'], ['pull out S', 'quiet'], ['add the gate', 'gate']];
    lines.forEach((r, i) => { const st = s.steps[i], y = st.cy + sz * 0.3, f = F(i * 2);
      if (i === 0) { const g = EQ(0, 0, 0, { x: st.x, y, size: sz, runs: r, dry: true }).ids; HL(b, f, g.e0.x - 10, y - sz * 0.3, g.e1.right - g.e0.x + 20, sz * 0.5, 'hlYellow'); }
      if (i === 3) D(b, f, 0.5, rect(st.x - 20, st.y - 6, st.w + 10, st.h + 12, 'ink', 3));
      const e = EQ(b, f + 0.01, 0.1, { x: st.x, y, size: sz, runs: r });
      if (i === 3) CIRC(b, f + 0.1, e.ids.a.cx, y - sz * 0.25, sz * 1.1, sz * 1.1, 'mark', 0.4);
      const nt = s.notes[i]; T(b, f + 0.08, nt.x, nt.cy + t.body.size * 0.35, notes[i][0], { c: notes[i][1], size: t.body.size, bold: i === 0 || i === 3, maxW: nt.w });
      if (i < 3) D(b, f + 0.1, 0.3, arrowHead(st.x + 20, st.bottom + 2, s.steps[i + 1].x + 20, s.steps[i + 1].y + 4, 'quiet', 2), { sfx: null }); }); }

  // 7 detail inset
  { const b = B[6], o = place(6), cellD = 110, mx = o[0].x + 0.05 * o[1].w + 70, my = o[0].y + 0.14 * o[1].h + 50;
    const s = L.region('L07', L.detailInset(o[0], o[1], { focus: [(mx + cellD - o[0].x - 8) / o[1].w, (my - o[0].y - 8) / o[1].h, (cellD + 16) / o[1].w, (4 * cellD + 16) / o[1].h] })), t = s.type, F = seq(8, 0.2, 0.86);
    const M = [[3, 0.5, 1, 2], [1, 4, 0, 1], [2, 1, 3, 0.5], [0, 2, 1, 4]];
    T(b, F(0), s.title.x, L.textY(s.title, t.title.size), 'the page S', { font: 'title', size: t.title.size });
    MAT(b, F(0), 0.15, { x: mx, y: my, M, cell: cellD, size: 40, hatchFn: (i, j) => j === 1 ? ['key'] : ['quiet'], numRole: (i, j) => j === 1 ? 'key' : 'ink' });
    T(b, F(1), mx + 1.5 * cellD, my - 18, 'k1', { c: 'key', size: t.body.size, a: 'middle', bold: true });
    D(b, F(2), 0.4, rect(s.focus.x, s.focus.y, s.focus.w, s.focus.h, 'mark', 3.4));
    s.leaders.forEach(([p, q], i) => D(b, F(3) + i * 0.02, 0.4, dline(p.x, p.y, q.x, q.y, 'mark', 2), { sfx: null }));
    const I = s.inset; D(b, F(3), 0.4, paper(I.x, I.y, I.w, I.h, 'mark', 3));
    const olds = M.map(r => r[1]), news = [0, 0, 0, 0];
    olds.forEach((v, i) => { const y = I.y + 80 + i * (I.h - 100) / 4, f = F(4) + i * 0.04;
      const a = T(b, f, I.x + 60, y, fmt(v), { c: 'key', size: t.heading.size, bold: true, sfx: null });
      D(b, f + 0.02, 0.3, line(a.x - 6, y - 16, a.right + 6, y - 22, 'error', 3), { sfx: null });
      D(b, f + 0.03, 0.3, arrowHead(a.right + 30, y - 16, a.right + 120, y - 16, 'quiet', 2.4), { sfx: null });
      T(b, f + 0.04, a.right + 150, y, fmt(news[i]), { c: 'error', size: t.heading.size, sfx: null }); });
    T(b, F(6), I.x + I.w - 30, I.y + 64, 'zoom', { c: 'quiet', size: t.note.size, a: 'end' });
    T(b, F(7), s.caption.x, L.textY(s.caption, t.scribble.size), 'erase hits one column', { c: 'mark', size: t.scribble.size, bold: true, maxW: s.caption.w }); }

  // 8 ring around S
  { const b = B[7], s = L.region('L08', L.radial(...place(7), { n: 6 })), t = s.type, F = seq(8, 0.2, 0.86);
    const c = s.center; D(b, F(0) - 0.02, 0.4, blob(c.cx, c.cy, c.w * 1.1, c.w * 1.1, 'hlYellow'), { sfx: null });
    D(b, F(0), 0.5, ring(c.cx, c.cy, c.w * 1.1, 'ink', 3));
    T(b, F(0) + 0.01, c.cx, c.cy + t.display.size * 0.18, 'S', { font: 'title', size: t.display.size * 0.5, a: 'middle', d: 0.6 });
    const sats = [['k', 'key', 'key'], ['v', 'value', 'value'], ['β', 'strength', 'beta'], ['α', 'gate', 'gate'], ['q', 'query', 'ink'], ['e', 'error', 'error']];
    s.sats.forEach((sb, i) => { const [sym, word, role] = sats[i], f = F(1 + i);
      D(b, f, 0.4, line(sb.hub.x, sb.hub.y, sb.rim.x, sb.rim.y, role, 2.6), { sfx: null });
      D(b, f, 0.3, dot(sb.rim.x, sb.rim.y, 14, role), { sfx: null });
      const sz = t.heading.size, wsz = t.body.size, wS = measure(sym, sz), wW = measure(word, wsz), x0 = sb.cx - (wS + 14 + wW) / 2;
      T(b, f + 0.02, x0, sb.cy + sz * 0.35, sym, { c: role, size: sz, bold: true });
      T(b, f + 0.03, x0 + wS + 14, sb.cy + sz * 0.35, word, { c: role, size: wsz }); });
    T(b, F(7), s.note.x, L.textY(s.note, t.scribble.size), 'all six', { c: 'mark', size: t.scribble.size, bold: true, rot: -4 });
    T(b, F(7) + 0.02, s.note.x, L.textY(s.note, t.scribble.size) + t.scribble.size * 1.2, 'touch S', { c: 'mark', size: t.scribble.size, bold: true, rot: -4 }); }

  // 9 small multiples: S after each token
  { const b = B[8], s = L.region('L09', L.smallMultiples(...place(8), { rows: 2, cols: 3 })), t = s.type, F = seq(8, 0.2, 0.86);
    const steps = [[[1, 0], [3, 1], 1, 1], [[0, 1], [1, 4], 1, 1], [[1, 0], [0, 2], 1, 1], [[0, 1], [1, 1], 0.9, 0.5], [[1, 0], [1, 0], 0.1, 1], [[0, 1], [2, 2], 0.9, 0.5]];
    let S = [[0, 0], [0, 0]]; const all = steps.map(([k, v, a, bb]) => { const prev = S; S = gdn(S, k, v, a, bb); return { S, prev, a, bb }; });
    T(b, F(0), s.title.x, L.textY(s.title, t.title.size), 'S after each token', { font: 'title', size: t.title.size });
    toy(b, F(0), s.title.x + measure('S after each token', t.title.size, K.look.titleFont) + 40, s.title.y + 20, s.k);
    s.cells.forEach((cb, i) => { const { S, prev, a, bb } = all[i], f = F(1 + i), cell = Math.min(cb.w, cb.h) * 0.40;
      const x = cb.cx - cell, y = cb.cy - cell, wipe = a < 0.5;
      if (wipe) HL(b, f, x - 16, y - 16, 2 * cell + 32, 2 * cell + 32, 'hlPink', 0.3);
      MAT(b, f, 0.06, { x, y, M: S, cell, size: Math.round(cell * 0.36), numRole: (r, c) => S[r][c] !== prev[r][c] ? (wipe ? 'error' : 'value') : 'ink', sw: 2 });
      const cp = s.captions[i]; EQ(b, f + 0.03, 0.03, { x: cp.cx, y: cp.y + t.note.size * 1.05, size: t.note.size, a: 'middle', runs: [['t = ' + (i + 1), 'ink'], ['   α ' + fmt(a), 'gate'], ['   β ' + fmt(bb), 'beta']] }); });
    T(b, F(7), s.takeaway.x + s.takeaway.w, L.textY(s.takeaway, t.scribble.size), 't = 5: α = 0.1 wipes the page', { c: 'mark', size: t.scribble.size, bold: true, a: 'end', rot: -2 }); }

  // 10 annotated diagram with callouts
  { const b = B[9], s = L.region('L10', L.calloutDiagram(...place(9))), t = s.type, F = seq(8, 0.2, 0.86);
    T(b, F(0), s.title.cx, L.textY(s.title, t.title.size), 'the memory S', { font: 'title', size: t.title.size, a: 'middle' });
    const O = s.object, cell = Math.min(O.w, O.h) / 3.2, mx = O.cx - 1.5 * cell, my = O.cy - 1.5 * cell + 10;
    MAT(b, F(0), 0.1, { x: mx, y: my, M: [[3, 1, 0], [1, 4, 2], [0, 2, 5]], cell, hatchFn: (i, j) => [i === j ? 'beta' : 'quiet'], sw: 3 });
    const txts = [['rows: value dims', 'value'], ['columns: key dims', 'key'], ['fixed size d × d', 'ink'], ['read it: S q', 'ink'], ['updated every token', 'quiet'], ['never grows', 'mark']];
    const pins = [[mx + 0.2 * cell, my + 0.5 * cell], [mx + 2.5 * cell, my], [mx, my + 1.6 * cell], [mx + 3 * cell, my + 1.5 * cell], [mx + 0.8 * cell, my + 3 * cell], [mx + 3 * cell, my + 2.8 * cell]];
    s.callouts.forEach((cb, i) => { const f = F(1 + i), [w, c] = txts[i], [px, py] = pins[i];
      if (i === 5) HL(b, f - 0.01, cb.x - 10, cb.cy - t.body.size * 0.3, measure(w, t.body.size, null) * 1.08 + 20, t.body.size * 0.6, 'hlYellow', 0.3);
      T(b, f, cb.tx, cb.cy + t.body.size * 0.35, w, { c, size: t.body.size, a: cb.anchor, bold: i === 5, maxW: cb.w + 40 });
      D(b, f + 0.02, 0.3, line(cb.lead.x, cb.lead.y, px, py, 'mark', 2.2), { sfx: null }); D(b, f + 0.03, 0.2, dot(px, py, 12, 'mark'), { sfx: null }); });
  }

  // 11 sticky notes
  { const b = B[10], s = L.region('L11', L.stickyNotes(...place(10))), t = s.type, F = seq(5, 0.2, 0.8);
    const notes = [['S', 'the page', 'ink', 'hlYellow'], ['k', 'where', 'key', 'hlPink'], ['v', 'what', 'value', 'hlMint'], ['β', 'how hard', 'beta', 'hlMint'], ['α', 'how fast it fades', 'gate', 'hlYellow']];
    s.notes.forEach((n, i) => { const [sym, word, role, fill] = notes[i], f = F(i), r = n.rot;
      D(b, f, 0.3, rotG(hatch(n.x + 10, n.y + 12, n.w, n.h, 'edge', 9, 41, 1), r, n.cx, n.cy), { sfx: null });
      D(b, f, 0.35, rotG(paper(n.x, n.y, n.w, n.h, 'quiet', 1.4, fill), r, n.cx, n.cy));
      D(b, f + 0.01, 0.2, rotG(rect(n.cx - 45, n.y - 14, 90, 30, 'quiet', 1, 'edge'), r * 2, n.cx, n.y), { sfx: null });
      T(b, f + 0.02, n.cx, n.cy + 4, sym, { c: role, size: t.display.size * 0.36, a: 'middle', bold: true, rot: r });
      T(b, f + 0.04, n.cx, n.bottom - 36, word, { c: 'ink', size: t.body.size, a: 'middle', rot: r, maxW: n.w - 30 }); });
    T(b, 0.76, s.corner.right, L.textY(s.corner, t.note.size), 'loose ideas, sort later', { c: 'quiet', size: t.note.size, a: 'end' }); }

  // 12 question card with blank space
  { const b = B[11], s = L.region('L12', L.questionCard(...place(11))), t = s.type, c = s.card, F = seq(6, 0.2, 0.84);
    D(b, F(0), 0.3, rotG(hatch(c.x + 14, c.y + 16, c.w, c.h, 'edge', 8, 41, 1), c.rot, c.cx, c.cy), { sfx: null });
    D(b, F(0), 0.4, rotG(paper(c.x, c.y, c.w, c.h, 'ink', 2.4), c.rot, c.cx, c.cy));
    T(b, F(1), c.x + 34, c.y + 70, 'your turn', { c: 'mark', size: t.scribble.size, bold: true, rot: c.rot });
    HW(b, F(2), c.x + 34, c.y + 160, 'α = 0', { c: 'gate', size: t.heading.size * 1.1, bold: true, tilt: -2 }, 'hlYellow');
    T(b, F(3), c.x + 34, c.y + 235, 'for one token.', { size: t.body.size, rot: c.rot });
    T(b, F(3) + 0.04, c.x + 34, c.y + 300, "What's left on the page?", { size: t.body.size, bold: true, rot: c.rot, maxW: c.w - 60 });
    const q = s.blank; D(b, F(4), 0.6, rect(q.x, q.y, q.w, q.h, 'quiet', 1.6));
    T(b, F(4) + 0.03, q.cx, q.cy + 70, '?', { c: 'edge', size: 220, a: 'middle', sfx: null });
    T(b, F(5), s.hint.cx, L.textY(s.hint, t.note.size), 'your answer here', { c: 'quiet', size: t.note.size, a: 'middle' });
    T(b, F(5), s.prompt.x + 4, L.textY(s.prompt, t.note.size), 'pause, then guess', { c: 'quiet', size: t.note.size }); }

  // 13 split screen: picture vs numbers
  { const b = B[12], s = L.region('L13', L.splitScreen(...place(12), { n: 5 })), t = s.type, F = seq(9, 0.2, 0.86);
    D(b, F(0), 0.5, line(s.divider.x, s.divider.y1, s.divider.x, s.divider.y2, 'edge', 2));
    T(b, F(0), s.headPic.x, L.textY(s.headPic, t.heading.size), 'the step', { size: t.heading.size, bold: true });
    T(b, F(0), s.headNum.x, L.textY(s.headNum, t.heading.size), 'the numbers', { size: t.heading.size, bold: true });
    const P = s.pic, O = { x: P.x + 60, y: P.bottom - 50 }, U = Math.min((P.w - 120) / 3.4, (P.h - 100) / 2.4), pt = (a, c) => [O.x + a * U, O.y - c * U];
    D(b, F(1), 0.4, arrowHead(O.x - 30, O.y, O.x + 3.4 * U, O.y, 'edge', 1.8), { sfx: null }); D(b, F(1), 0.4, arrowHead(O.x, O.y + 20, O.x, O.y - 2.4 * U, 'edge', 1.8), { sfx: null });
    const g = pt(3, 1), w = pt(0, 2), m = pt(1.5, 1.5);
    D(b, F(2), 0.3, ring(...g, 30, 'value', 2.6, true)); T(b, F(2), g[0] - 10, g[1] + 56, 'guess', { c: 'value', size: t.note.size });
    D(b, F(3), 0.3, dot(...w, 26, 'value')); T(b, F(3), w[0] + 30, w[1] - 26, 'wanted', { c: 'value', size: t.note.size });
    D(b, F(4), 0.6, arrowHead(g[0] - 14, g[1] - 4, w[0] + 16, w[1] + 5, 'error', 3.4));
    D(b, F(6), 0.4, dot(...m, 30, 'beta')); T(b, F(6), m[0] + 10, m[1] + 66, 'β = 0.5: halfway', { c: 'beta', size: t.note.size, bold: true });
    const rows = [['guess', '[3, 1]', 'value'], ['wanted', '[0, 2]', 'value'], ['error', '[-3, 1]', 'error'], ['β', '0.5', 'beta'], ['new', '[1.5, 1.5]', 'beta']];
    s.rows.forEach((r, i) => { const [a, v, c] = rows[i], f = F(2 + i * 1.2 > 8 ? 8 : 2 + i * 1.2), y = r.cy + t.body.size * 0.35;
      if (i === 4) HL(b, f, r.x - 10, y - t.body.size * 0.62, r.w + 20, t.body.size * 0.75, 'hlYellow');
      T(b, f + 0.01, r.x, y, a, { size: t.body.size }); T(b, f + 0.02, r.right, y, v, { c, size: t.body.size, bold: true, a: 'end' }); }); }

  // 14 map of the whole lesson
  { const b = B[13], s = L.region('L14', L.overviewMap(...place(13))), t = s.type, F = seq(8, 0.2, 0.86);
    T(b, F(0), s.title.x, L.textY(s.title, t.title.size), 'the whole page', { font: 'title', size: t.title.size });
    const names = [['1', 'memory page', 'hlYellow'], ['2', 'write and read', 'hlMint'], ['3', 'the leak', 'hlPink'], ['4', 'erase, then write', 'hlMint'], ['5', 'the gate', 'hlYellow']];
    s.zones.forEach((z, i) => { if (i) { const p = s.zones[i - 1]; D(b, F(i), 0.5, dpath(`M ${p.right - 10} ${p.cy} Q ${(p.right + z.x) / 2} ${(p.cy + z.cy) / 2 + (i % 2 ? 140 : -140)} ${z.x + 10} ${z.cy}`, 'quiet', 2.4), { sfx: null }); } });
    s.zones.forEach((z, i) => { const [n, nm, fill] = names[i], f = F(i) + 0.03;
      D(b, f, 0.4, blob(z.cx, z.cy, z.w, z.h, fill), { sfx: null }); D(b, f, 0.4, ell(z.cx, z.cy, z.w, z.h, 'edge', 2));
      T(b, f + 0.01, z.cx, z.cy + 6, n, { font: 'title', size: t.title.size * 1.1, a: 'middle', c: i === 3 ? 'mark' : 'ink' });
      T(b, f + 0.02, z.cx, z.cy + t.body.size * 1.5, nm, { size: t.body.size * 0.9, a: 'middle', maxW: z.w - 20 }); });
    const z4 = s.zones[3]; D(b, F(6), 0.3, ring(z4.pin.x, z4.pin.y - 30, 34, 'mark', 3.4)); D(b, F(6), 0.3, line(z4.pin.x, z4.pin.y - 13, z4.pin.x, z4.pin.y + 30, 'mark', 3.4), { sfx: null });
    T(b, F(7), z4.pin.x + 34, z4.pin.y - 20, 'you are here', { c: 'mark', size: t.scribble.size, bold: true, rot: -3 });
    T(b, F(7), s.legend.x, L.textY(s.legend, t.note.size), 'one island per chapter', { c: 'quiet', size: t.note.size }); }

  // 15 diagonal flow
  { const b = B[14], s = L.region('L15', L.diagonal(...place(14), { n: 4 })), t = s.type, F = seq(8, 0.2, 0.86);
    const steps = [[['token x', 'ink']], [['k', 'key'], [', ', 'ink'], ['v', 'value'], [', ', 'ink'], ['α', 'gate'], [', ', 'ink'], ['β', 'beta']], [['update ', 'ink'], ['S', 'ink']], [['read ', 'ink'], ['S q', 'value']]];
    const strip = ['quiet', 'key', 'gate', 'value'];
    s.steps.forEach((st, i) => { const f = F(i * 2);
      if (i === 3) HL(b, f, st.x - 14, st.y - 14, st.w + 28, st.h + 28, 'hlMint', 0.4);
      D(b, f, 0.35, paper(st.x, st.y, st.w, st.h, 'ink', 2.2)); D(b, f + 0.01, 0.3, hatch(st.x + 6, st.y + 6, 22, st.h - 12, strip[i], 5), { sfx: null });
      EQ(b, f + 0.02, 0.06, { x: st.cx + 12, y: st.cy + t.heading.size * 0.35, size: t.heading.size, a: 'middle', runs: steps[i] });
      if (i) { const a = s.arrows[i - 1]; D(b, f - 0.04, 0.4, arrow(a.x1, a.y1, a.x2, a.y2, 'arrow', 3.4)); } });
    T(b, F(7), s.aside.x, L.textY(s.aside, t.scribble.size), 'one token, one pass', { c: 'mark', size: t.scribble.size, bold: true, rot: -3 }); }

  // 16 L shape
  { const b = B[15], s = L.region('L16', L.lShape(...place(15), { n: 5, m: 3 })), t = s.type, F = seq(10, 0.2, 0.86);
    HW(b, F(0), s.colHead.x, L.textY(s.colHead, t.heading.size), 'per token', { size: t.heading.size, bold: true }, 'hlYellow');
    D(b, F(0), 0.5, line(s.column.right + 10, s.column.y, s.column.right + 10, s.column.bottom, 'edge', 2), { sfx: null });
    D(b, F(0), 0.5, line(s.column.right + 30, s.base.y - 30, s.base.right, s.base.y - 30, 'edge', 2), { sfx: null });
    const items = [['predict', 'S k', 'ink'], ['error', 'v − S k', 'error'], ['erase', 'along k', 'key'], ['write', 'β v kᵀ', 'value'], ['fade', '× α', 'gate']];
    s.items.forEach((it, i) => { const [w, e, c] = items[i], f = F(1 + i), y = it.cy + t.body.size * 0.35;
      D(b, f, 0.3, ring(it.x + 22, it.cy, 44, 'mark', 2.4), { sfx: null }); T(b, f, it.x + 22, it.cy + 10, '' + (i + 1), { c: 'mark', size: 28, a: 'middle', bold: true, sfx: null });
      T(b, f + 0.01, it.x + 62, y, w, { size: t.body.size, bold: true }); T(b, f + 0.02, it.right, y, e, { c, size: t.body.size, a: 'end' }); });
    let S = [[3, 1], [1, 4]]; const seqS = [S, S = gdn(S, [1, 0], [0, 2], 1, 1), S = gdn(S, [0, 1], [1, 1], 0.9, 0.5)];
    s.cells.forEach((cb, j) => { const f = F(6 + j), cell = Math.min(cb.w * 0.36, cb.h * 0.34), x = cb.cx - cell, y = cb.y + 20;
      MAT(b, f, 0.06, { x, y, M: seqS[j], cell, size: Math.round(cell * 0.4), numRole: (r, c) => j && seqS[j][r][c] !== seqS[j - 1][r][c] ? 'value' : 'ink', sw: 2 });
      T(b, f + 0.02, cb.cx, y + 2 * cell + 44, 't = ' + (j + 1), { c: 'quiet', size: t.note.size, a: 'middle' });
      if (j) D(b, f - 0.02, 0.3, arrowHead(cb.x - 40, y + cell, cb.x + 10, y + cell, 'arrow', 2.6), { sfx: null }); });
    T(b, F(9), s.note.x + 60, L.textY(s.note, t.scribble.size), 'five moves, every token', { c: 'mark', size: t.scribble.size, bold: true, rot: -3 }); }

  // 17 rule of thirds: the gate dial on a power point
  { const b = B[16], s = L.region('L17', L.thirds(...place(16))), t = s.type, F = seq(6, 0.2, 0.84);
    const cx = s.subject.focus.x, cy = s.subject.focus.y + 70, r = s.subject.w * 0.42;
    D(b, F(0), 0.5, raw(() => RC.arc(cx, cy, 2 * r, 2 * r, Math.PI, 2 * Math.PI, true, { stroke: C('gate'), strokeWidth: 3, fill: C('hlPink'), fillStyle: 'solid', roughness: 0.8 })), { sfx: 'sketch' });
    D(b, F(0) + 0.02, 0.3, line(cx - r - 10, cy, cx + r + 10, cy, 'gate', 2.4), { sfx: null });
    [[0, '0'], [1, '1']].forEach(([v, lab]) => { const a = Math.PI * (1.08 + 0.84 * v); T(b, F(1), cx + (r + 30) * Math.cos(a), cy + (r + 30) * Math.sin(a) + 26, lab, { c: 'gate', size: t.body.size, a: 'middle', sfx: null }); });
    const a = Math.PI * (1.08 + 0.84 * 0.9); D(b, F(1), 0.4, line(cx, cy, cx + (r - 16) * Math.cos(a), cy + (r - 16) * Math.sin(a), 'ink', 4.4));
    D(b, F(1), 0.2, dot(cx, cy, 16, 'ink'), { sfx: null });
    T(b, F(2), s.label.cx, cy + t.heading.size * 1.2, 'α = 0.9', { c: 'gate', size: t.heading.size, bold: true, a: 'middle' });
    HW(b, F(3), s.support.x, s.support.y + 50, 'near 1: remember', { c: 'value', size: t.body.size, bold: true }, 'hlMint');
    HW(b, F(4), s.support.x, s.support.y + 130, 'near 0: forget', { c: 'error', size: t.body.size, bold: true }, 'hlPink');
    T(b, F(5), s.support.x, s.support.y + 200, 'one dial per token', { c: 'quiet', size: t.note.size }); }

  // 18 margin conversation
  { const b = B[17], s = L.region('L18', L.marginConversation(...place(17), { n: 3 })), t = s.type, P = s.page, F = seq(9, 0.2, 0.86);
    D(b, F(0), 0.6, line(s.rule.x, s.rule.y1, s.rule.x, s.rule.y2, 'hlPink', 4), { sfx: null });
    T(b, F(0), P.x, P.y + t.title.size * 0.8, 'the update, rewritten', { font: 'title', size: t.title.size });
    const r1 = [['S', 'ink'], sub('t'), [' = ', 'ink'], ['S', 'ink'], sub('t-1'), [' − ', 'ink', null, 'minus'], ['β', 'beta'], [' (', 'ink'], ['S', 'ink', null, 'e0'], sub('t-1'), [' k', 'key'], [' − ', 'ink'], ['v', 'value'], [')', 'ink', null, 'e1'], kT()];
    const sz = eqFit(r1, P.w, t.eq.size * 1.1), y1 = P.y + P.h * 0.32;
    const g = EQ(0, 0, 0, { x: P.x, y: y1, size: sz, runs: r1, dry: true }).ids;
    HL(b, F(1), g.e0.x - 10, y1 - sz * 0.3, g.e1.right - g.e0.x + 20, sz * 0.5, 'hlYellow');
    const E1 = EQ(b, F(1) + 0.01, 0.12, { x: P.x, y: y1, size: sz, runs: r1 });
    const y2 = P.y + P.h * 0.56; EQ(b, F(3), 0.08, { x: P.x, y: y2, size: sz * 0.8, runs: [['S', 'ink'], sub('t-1'), [' k', 'key'], [' − ', 'ink'], ['v', 'value'], ['  =  guess − wanted', 'quiet']] });
    const y3 = P.y + P.h * 0.78; EQ(b, F(5), 0.06, { x: P.x, y: y3, size: sz * 0.8, runs: [['0 < ', 'ink'], ['β', 'beta'], [' ≤ 1', 'ink']] });
    const notes = [['wait, why minus?', g.minus.cx, y1 - sz * 0.9], ['it is the error!', g.e1.x - 40, y1 + sz * 0.45], ['small β = gentle', P.x + sz * 2.3, y3 - sz * 1.0]];
    s.notes.forEach((n, i) => { const [w, tx, ty] = notes[i], f = F(2 + i * 2), y = n.y + 40;
      T(b, f, n.x, y, w, { c: 'mark', size: t.scribble.size, bold: true, rot: -3 + i * 2, maxW: n.w + 20 });
      POINT(b, f + 0.04, n.x - 12, y - 8, tx, ty, i === 1 ? 50 : -50); }); }

  // 19 negative space
  { const b = B[18], s = L.region('L19', L.negativeSpace(...place(18))), t = s.type, F = seq(4, 0.25, 0.8), o = s.object;
    T(b, F(0), s.whisper.x, L.textY(s.whisper, t.note.size), 'everything else stays put', { c: 'quiet', size: t.note.size });
    D(b, F(1), 0.4, () => { const g = document.createElementNS(NS, 'g'), w = o.w * 0.8, h = w * 0.62, x = o.cx - w / 2, y = o.cy - h / 2;
      g.appendChild(RC.rectangle(x, y, w, h, opt({ stroke: C('ink'), strokeWidth: 1.8, fill: K.look.background, fillStyle: 'solid', roughness: 0.8 })));
      g.appendChild(RC.line(x + 12, y + h * 0.35, x + w - 12, y + h * 0.35, opt({ stroke: C('key'), strokeWidth: 5, roughness: 0.6 })));
      g.appendChild(RC.line(x + 12, y + h * 0.68, x + w - 24, y + h * 0.68, opt({ stroke: C('value'), strokeWidth: 5, roughness: 0.6 }))); return { node: g, kind: 'path' }; });
    CIRC(b, F(2), o.cx, o.cy, o.w * 1.25, o.h * 1.1, 'mark', 0.5, { sfx: 'reveal' });
    T(b, F(3), s.label.cx, L.textY(s.label, t.note.size), 'one slot changes', { c: 'mark', size: t.note.size, a: 'middle' }); }
};
