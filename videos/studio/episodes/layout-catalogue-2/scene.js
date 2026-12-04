// Layout catalogue part 2 (hatke): every motion layout in layouts.js part 2, one beat each, Gated DeltaNet content.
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
  // rotation lives on an inner node, so a kit anim can still move the outer one
  const rotG = (sh, deg, cx, cy) => () => { const e = sh(); if (!deg) return e; const g = document.createElementNS(NS, 'g'); e.node.setAttribute('transform', `rotate(${deg} ${cx} ${cy})`); g.appendChild(e.node); return { ...e, node: g }; };
  const T = (b, f, x, y, s, o = {}) => { let size = Math.max(26, o.size || 32); if (o.maxW) { const w0 = measure(s, size, fontOf(o)); if (w0 > o.maxW) size = Math.max(26, Math.floor(size * o.maxW / w0)); }
    o = { ...o, size }; const d = o.d || Math.min(0.9, Math.max(0.3, s.length * 0.04));
    let sh = txt(x, y, s, o); if (o.rot) sh = rotG(sh, o.rot, x, y);
    at(b, f, d, fx(sh, o), { sfx: o.sfx === undefined ? 'write' : o.sfx, anim: o.anim, kfade: o.kfade });
    const w = measure(s, size, fontOf(o)); const x0 = o.a === 'middle' ? x - w / 2 : o.a === 'end' ? x - w : x;
    return { x: x0, right: x0 + w, w, y, cx: x0 + w / 2, size }; };
  const D = (b, f, d, shape, o = {}) => at(b, f, d, fx(shape, o), { sfx: o.sfx === undefined ? 'sketch' : o.sfx, anim: o.anim, kfade: o.kfade });
  const raw = fn => () => ({ node: fn(), kind: 'path' });
  const opt = o => Object.assign({ roughness: 1.0, bowing: 1, strokeWidth: 2.2 }, o);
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
      p.querySelectorAll('path').forEach(q => q.setAttribute('stroke-linecap', 'butt')); g.appendChild(p); return g; }), { sfx: null, fade: o.fade, anim: o.anim, kfade: o.kfade });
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


  // ---------- the catalogue-2 grid: 4 columns of 2400 x 1400 cells; the scale jump gets its own tall column at x 10000 ----------
  const B = K.beats.map(x => x.id), SEC = (b, s) => s / K.beats[K.beatIdx[b]].dur;
  const FR = { w: 1600, h: 900 };
  const place = i => i === 8 ? [{ x: 13600, y: 4450 }, FR] : [{ x: (i % 4) * 2400 + 400, y: Math.floor(i / 4) * 1400 + 250 }, FR];
  const seq = (n, a = 0.1, z = 0.76) => i => a + (z - a) * i / Math.max(1, n - 1);
  const frameCam = (i, b, move = 1.3) => { const [o, sz] = place(i); window.camAt(b, 0, o.x + sz.w / 2, o.y + sz.h / 2, 0.8, i ? move : 0); };
  const cardShape = (x, y, w, h, fill, sw = 1.6) => paper(x, y, w, h, 'quiet', sw, fill);

  // =====================================================================
  // H1 bloom: seed -> buds -> pieces -> one line
  { const i = 0, b = B[i], s = L.region('H01', L.bloom(...place(i))), t = s.type; frameCam(i, b);
    const fSeed = 0.1, fBud = [0.2, 0.27, 0.34, 0.41], fOpen = 0.5, fGather = 0.66;
    const sd = s.seed, gone = L.fadeAt(b, fGather - 0.02, 0, 0.4);
    D(b, fSeed - 0.02, 0.5, blob(sd.cx, sd.cy, sd.w * 1.1, sd.w * 1.1, 'hlPink', 'hachure'), { sfx: null, kfade: gone });
    T(b, fSeed, sd.cx, sd.cy + 70, 'Δ', { c: 'mark', size: 220, a: 'middle', d: 0.6, anim: L.flyTo(b, fGather, 1.0, { x: sd.cx, y: sd.cy }, { x: s.caption.x + 40, y: s.caption.cy - 10 }, 0.28) });
    const buds = ['old page', 'fade', 'erase', 'write'], pieces = [['S', 'ink'], ['α', 'gate'], ['(I − β k kᵀ)', 'key'], ['+ β v kᵀ', 'value']];
    const sz = 64, lead = ['new S =', 'ink'];
    const ws = [lead, ...pieces].map(([p]) => measure(p, sz)), xs = L.rowLayout(s.row, ws, 26), ry = s.row.cy + sz * 0.35;
    s.petals.forEach((p, k) => { const f = fBud[k];
      D(b, f, 0.5, path(`M ${sd.cx + 80} ${sd.cy} Q ${(sd.cx + p.stem.x) / 2} ${p.cy + (k < 2 ? 60 : -60)} ${p.stem.x} ${p.cy}`, 'value', 2.6), { sfx: 'sketch', kfade: gone });
      D(b, f + 0.02, 0.3, ring(p.stem.x, p.cy, 22, 'value', 2.4), { sfx: null, kfade: gone });
      T(b, f + 0.03, p.cx, p.cy + t.body.size * 0.35, buds[k], { c: 'quiet', size: t.body.size, a: 'middle', kfade: L.fadeAt(b, fOpen, 0, 0.3) });
      const [txt_, role] = pieces[k], x = xs[k + 1], w = ws[k + 1];
      T(b, fOpen + 0.01 + k * 0.02, x, ry, txt_, { c: role, size: sz, anim: L.flyFrom(b, fGather + k * 0.02, 1.0, { x: p.cx, y: p.cy }, { x: x + w / 2, y: s.row.cy }) }); });
    T(b, fGather + 0.12, xs[0], ry, 'new S =', { size: sz });
    T(b, fGather + 0.16, s.caption.x + 110, L.textY(s.caption, t.body.size), 'the delta rule, grown from a seed', { c: 'mark', size: t.body.size, bold: true }); }

  // H2 fill, then collapse into one symbol
  { const i = 1, b = B[i], s = L.region('H02', L.collapse(...place(i))), t = s.type; frameCam(i, b);
    const terms = [['k', 'key'], ['v', 'value'], ['β', 'beta'], ['α', 'gate'], ['q', 'ink'], ['error', 'error'], ['erase', 'error'], ['write', 'value'], ['fade', 'gate'], ['predict', 'ink'], ['k kᵀ', 'key'], ['v kᵀ', 'value'],
      ['[3, 1]', 'value'], ['[0, 2]', 'value'], ['leak', 'error'], ['0.9', 'gate'], ['blur', 'quiet'], ['gate', 'gate'], ['step', 'beta'], ['read', 'ink'], ['I − βkkᵀ', 'key'], ['correct', 'value'], ['delta', 'mark'], ['S q', 'ink']];
    const fills = ['hlYellow', 'hlPink', 'hlMint', null];
    s.items.forEach((it, k) => { const f = 0.08 + 0.42 * k / s.items.length, fc = 0.58 + 0.12 * (Math.hypot(it.cx - s.core.x, it.cy - s.core.y) / 1400), an = s.suck(k, b, fc, 0.9), kf = L.fadeAt(b, fc + SEC(b, 0.7), 0, 0.3);
      D(b, f, 0.3, rotG(cardShape(it.x, it.y, it.w, it.h, fills[k % 4]), it.rot, it.cx, it.cy), { sfx: k % 3 ? null : 'sketch', anim: an, kfade: kf });
      const [w, c] = terms[k % terms.length]; T(b, f + 0.01, it.cx, it.cy + 14, w, { c, size: 40, a: 'middle', bold: true, rot: it.rot, maxW: it.w - 16, sfx: null, anim: an, kfade: kf }); });
    D(b, 0.74, 0.6, blob(s.core.x, s.core.y, 380, 380, 'hlYellow'), { sfx: null, anim: L.grow(b, 0.74, 0.8, s.core.x, s.core.y, 0.1) });
    T(b, 0.75, s.core.x, s.core.y + 120, 'S', { font: 'title', size: 340, a: 'middle', d: 0.6, sfx: 'reveal', anim: L.grow(b, 0.75, 0.8, s.core.x, s.core.y, 0.1) });
    T(b, 0.8, s.caption.x, L.textY(s.caption, t.scribble.size), 'all of it lives in S', { c: 'mark', size: t.scribble.size, bold: true, rot: -3 }); }

  // H3 spiral inward
  { const i = 2, b = B[i], s = L.region('H03', L.spiral(...place(i), { n: 6, turns: 1.0 })), t = s.type; frameCam(i, b);
    const words = [['a token arrives', 'ink'], ['read S k', 'key'], ['compare', 'error'], ['erase', 'error'], ['write', 'value'], ['fade by α', 'gate']];
    const F = seq(7, 0.14, 0.72);
    let prev = null;
    s.items.forEach((it, k) => { const f = F(k), size = Math.max(28, 62 * it.scale);
      if (prev) D(b, f - 0.02, 0.5, dpath(`M ${prev.x} ${prev.y} Q ${(prev.x + it.x) / 2 + (it.y - prev.y) * 0.35} ${(prev.y + it.y) / 2 - (it.x - prev.x) * 0.35} ${it.x} ${it.y}`, 'mark', 2.4), { sfx: null });
      D(b, f, 0.3, dot(it.x, it.y, 18 * it.scale + 8, words[k][1] === 'quiet' ? 'edge' : words[k][1]), { sfx: 'sketch' });
      const out = it.x >= s.center.x || k === 0 ? 1 : -1;
      T(b, f + 0.01, it.x + out * (18 + 14 * it.scale), it.y - 12 * it.scale + (k === 0 ? 70 : 0), words[k][0], { c: words[k][1], size, bold: true, a: out > 0 ? 'start' : 'end' });
      const c = s.cam(k); if (k) window.camAt(b, f, c.x, c.y, c.z, 0.6); prev = it; });
    const c = s.center, fC = F(6);
    D(b, fC - 0.02, 0.4, dpath(`M ${prev.x} ${prev.y} Q ${(prev.x + c.x) / 2} ${c.y - 40} ${c.x} ${c.y}`, 'mark', 2.4), { sfx: null });
    HL(b, fC, c.x - 64, c.y - 22, 128, 44, 'hlYellow', 0.3);
    T(b, fC + 0.01, c.x, c.y + 12, 'new S', { size: 34, a: 'middle', bold: true, sfx: 'reveal' });
    window.camAt(b, fC, c.x, c.y, 3.2, 0.6);
    const [o, sz] = place(i); window.camAt(b, fC + SEC(b, 1.1), o.x + sz.w / 2, o.y + sz.h / 2, 0.8, 1.2); }

  // H4 zoom-through: a page inside one cell
  { const i = 3, b = B[i], o = place(i)[0]; region('H04', { x: o.x, y: o.y, w: 1600, h: 900 }); frameCam(i, b);
    T(b, 0.06, o.x + 80, o.y + 100, 'the page S', { font: 'title', size: 76 });
    const cell = 230, mx = o.x + 640, my = o.y + 200, M = [[3, 1], [1, 4]];
    const m = MAT(b, 0.08, 0.1, { x: mx, y: my, M: M.map(r => r.map(() => null)), cell, hatchFn: () => null });
    M.forEach((r, a) => r.forEach((v, c) => T(b, 0.12 + 0.02 * (a * 2 + c), m.cellX(c), m.cellY(a) + 36, '' + v, { size: 100, a: 'middle', halo: true, sfx: null, kfade: a + c === 0 ? L.fadeAt(b, 0.36, 0, 0.4) : undefined })));
    CIRC(b, 0.2, m.cellX(0), m.cellY(0), cell * 0.9, cell * 0.9, 'mark', 0.4);
    T(b, 0.22, mx - 40, my + 60, 'dive in', { c: 'mark', size: 40, bold: true, a: 'end', rot: -4 });
    // the inner page, drawn full size far away, then shrunk into cell (0,0)
    const Q = { x: 13000, y: 200, w: 1600, h: 900 }, z = L.zoomThrough({ x: mx, y: my + (cell - cell * 0.5625) / 2, w: cell, h: cell * 0.5625 }, Q, 0.97);
    group('inner', z.anim); inGroup('inner');
    const fIn = 0.33;   // the inner page writes itself while the camera dives, so the viewer falls into a page being made
    D(b, 0.3, 0.2, paper(Q.x, Q.y, Q.w, Q.h, 'quiet', 3), { sfx: null });
    D(b, 0.31, 0.6, raw(() => { const p = document.createElementNS(NS, 'path'); let d = ''; for (let x = Q.x + 24; x < Q.x + Q.w; x += 24) d += `M ${x} ${Q.y} L ${x} ${Q.y + Q.h} `; for (let y = Q.y + 24; y < Q.y + Q.h; y += 24) d += `M ${Q.x} ${y} L ${Q.x + Q.w} ${y} `;
      p.setAttribute('d', d); p.setAttribute('stroke', K.look.grid ? K.look.grid.color : '#ddd'); p.setAttribute('stroke-width', 0.6); p.setAttribute('fill', 'none'); return p; }), { sfx: null });
    T(b, fIn, Q.x + 80, Q.y + 110, 'inside the 3', { font: 'title', size: 76 });
    EQ(b, fIn + 0.04, 0.08, { x: Q.x + 80, y: Q.y + 290, size: 72, runs: [['3', 'ink'], [' = ', 'ink'], ['v', 'value'], ['1', 'value', 'sub'], [' · ', 'ink'], ['k', 'key'], ['1', 'key', 'sub']] });
    T(b, fIn + 0.06, Q.x + 80, Q.y + 420, 'token 1 wrote it', { c: 'value', size: 44, bold: true });
    const v = MAT(b, fIn + 0.08, 0.06, { x: Q.x + 900, y: Q.y + 200, M: [[3], [1]], cell: 110, role: 'value', numRole: () => 'value' });
    T(b, fIn + 0.1, v.right + 30, v.cy + 20, '×', { size: 64 });
    MAT(b, fIn + 0.12, 0.06, { x: v.right + 90, y: v.cy - 55, M: [[1, 0]], cell: 110, role: 'key', numRole: () => 'key' });
    T(b, fIn + 0.2, Q.x + 80, Q.y + 560, 'and α shrinks it a little every step', { c: 'gate', size: 44 });
    T(b, fIn + 0.3, Q.x + 900, Q.y + 700, 'a page inside a number', { c: 'mark', size: 48, bold: true, rot: -3 });
    inGroup(null);
    z.dive(b, 0.3, { z: 0.8 }, 1.0, 1.6); }

  // H5 conveyor
  { const i = 4, b = B[i], s = L.region('H05', L.conveyor(...place(i), { n: 5 })), t = s.type, M = s.machine; frameCam(i, b);
    T(b, 0.05, s.title.x, L.textY(s.title, t.title.size), 'a stream of tokens', { font: 'title', size: t.title.size });
    D(b, 0.06, 0.5, line(s.belt.x1, s.belt.y, s.belt.x2, s.belt.y, 'edge', 3));
    for (let x = s.belt.x1 + 30; x < s.belt.x2; x += 90) D(b, 0.07, 0.2, ring(x, s.belt.y + 18, 26, 'edge', 1.6), { sfx: null });
    D(b, 0.08, 0.4, paper(M.x, M.y, M.w, M.h, 'ink', 3, 'hlYellow'));
    T(b, 0.1, M.cx, M.y + 70, 'S', { font: 'title', size: 76, a: 'middle' });
    const steps = [0.24, 0.35, 0.46, 0.57, 0.68], toks = ['the', 'cat', 'sat', 'on', 'mat'], cw = s.cardW;
    let S = [[0, 0], [0, 0]]; const ks = [[1, 0], [0, 1], [1, 0], [0, 1], [1, 0]], vs = [[3, 1], [1, 4], [0, 2], [2, 2], [1, 1]];
    const shows = [S].concat(ks.map((k, j) => S = gdn(S, k, vs[j], 0.9, 1)));
    shows.forEach((SS, j) => { const f = j ? steps[j - 1] + 0.03 : 0.1, kf = j < shows.length - 1 ? L.fadeAt(b, steps[j] + 0.02, 0, 0.2) : undefined;
      SS.forEach((r, a) => r.forEach((v, c) => T(b, f, M.x + 60 + c * 110, M.y + 170 + a * 80, fmt(v), { c: j ? 'value' : 'quiet', size: 40, a: 'middle', sfx: null, kfade: kf }))); });
    s.queue.forEach((q, k) => { const an = s.tokenAnim(k, b, steps), kf = s.tokenFade(k, b, steps);
      D(b, 0.12 + k * 0.015, 0.3, paper(q.x - cw / 2, q.y - cw * 0.45, cw, cw * 0.9, 'ink', 2), { sfx: null, anim: an, kfade: kf });
      T(b, 0.13 + k * 0.015, q.x, q.y + 12, toks[k], { size: 30, a: 'middle', sfx: null, anim: an, kfade: kf }); });
    s.out.forEach((_, j) => { const an = s.outAnim(j, b, steps), q = s.out[0];
      D(b, steps[j] + 0.03, 0.3, paper(q.x - cw / 2, q.y - cw * 0.45, cw, cw * 0.9, 'value', 2, 'hlMint'), { sfx: null, anim: an });
      T(b, steps[j] + 0.035, q.x, q.y + 12, 'o' + (j + 1), { c: 'value', size: 32, a: 'middle', bold: true, sfx: null, anim: an }); });
    T(b, 0.8, M.cx, M.bottom + 60, 'one machine, any length', { c: 'mark', size: t.scribble.size, a: 'middle', bold: true, rot: -2 }); }

  // H6 fold-out
  { const i = 5, b = B[i], s = L.region('H06', L.foldOut(...place(i))), t = s.type, P = s.panels;
    const p0 = P[0]; window.camAt(b, 0, p0.cx, p0.cy, 1280 / (p0.w * 1.5), 1.3);
    const [o, sz] = place(i); window.camAt(b, 0.3, o.x + sz.w / 2, o.y + sz.h / 2, 0.8, 1.4);
    D(b, 0.08, 0.4, paper(p0.x, p0.y, p0.w, p0.h, 'ink', 2.6, 'hlYellow'));
    T(b, 0.1, p0.cx, p0.cy + 10, 'Δ', { c: 'mark', size: 170, a: 'middle', d: 0.5 });
    T(b, 0.12, p0.cx, p0.bottom - 40, 'the delta rule', { size: t.body.size, a: 'middle', bold: true });
    const fills = [null, 'hlYellow', 'hlPink', 'hlMint'], fo = [0, 0.32, 0.47, 0.62], heads = [null, 'predict', 'compare', 'correct'];
    const bodies = [null, [['S', 'ink'], [' k', 'key'], [' = guess', 'quiet']], [['v', 'value'], [' − ', 'ink'], ['S k', 'key'], [' = error', 'error']], [['S', 'ink'], [' += ', 'ink'], ['β', 'beta'], [' error', 'error'], [' kᵀ', 'key']]];
    for (let k = 1; k < 4; k++) { const p = P[k], f = fo[k];
      D(b, f, 0.5, paper(p.x, p.y, p.w, p.h, 'ink', 2.6), { sfx: 'sketch', anim: s.open(k, b, f, 0.7) });
      HW(b, f + 0.06, p.x + 40, p.y + 90, heads[k], { size: t.heading.size, bold: true }, fills[k]);
      EQ(b, f + 0.08, 0.05, { x: p.x + 40, y: p.y + 210, size: 54, runs: bodies[k] }); }
    D(b, 0.33, 0.4, dline(P[1].x, P[1].y + 10, P[1].x, P[3].bottom - 10, 'quiet', 1.6), { sfx: null });
    D(b, 0.48, 0.4, dline(P[2].x + 10, P[2].y, P[3].right - 10, P[2].y, 'quiet', 1.6), { sfx: null }); }

  // H7 wall of everything, then a spotlight cut-out
  { const i = 6, b = B[i], s = L.region('H07', L.wallSpotlight(...place(i))), t = s.type; frameCam(i, b);
    const terms = ['k', 'v', 'α', 'S', 'q', 'error', 'erase', 'write', 'k kᵀ', 'leak', '[3, 1]', 'gate', 'fade', 'read', 'S q', 'predict', 'correct', 'v kᵀ', 'blur', '0.9', 'β', 'delta', 'step', 'I − βkkᵀ', 'token', 'chunk', 'decay', 'page'];
    const roles = { k: 'key', v: 'value', 'α': 'gate', 'β': 'beta', error: 'error', erase: 'error', write: 'value', 'k kᵀ': 'key', leak: 'error', '[3, 1]': 'value', gate: 'gate', fade: 'gate', 'v kᵀ': 'value', '0.9': 'gate', decay: 'gate', 'I − βkkᵀ': 'key' };
    const focus = terms.indexOf('β'), fs = 0.56, spot = s.spotlight(focus, b, fs, 1.1, 2.6), fills = ['hlYellow', null, 'hlPink', 'hlMint', null];
    s.items.forEach((it, k) => { const f = 0.06 + 0.42 * k / s.items.length, w = terms[k % terms.length], o2 = spot[k];
      D(b, f, 0.25, rotG(cardShape(it.x, it.y, it.w, it.h, k === focus ? 'hlMint' : fills[k % 5]), it.rot, it.cx, it.cy), { sfx: k % 4 ? null : 'sketch', ...o2 });
      T(b, f + 0.005, it.cx, it.cy + 14, w, { c: roles[w] || 'ink', size: k === focus ? 60 : 38, a: 'middle', bold: true, rot: it.rot, maxW: it.w - 14, sfx: null, ...o2 }); });
    D(b, fs + 0.14, 0.6, ring(s.stage.x, s.stage.y, 560, 'mark', 3.4, true), { sfx: 'reveal' });
    T(b, fs + 0.2, s.caption.x, L.textY(s.caption, t.scribble.size), 'only β matters here', { c: 'mark', size: t.scribble.size * 1.1, bold: true, rot: -3 }); }

  // H8 breaking frame
  { const i = 7, b = B[i], s = L.region('H08', L.breakFrame(...place(i))), t = s.type; frameCam(i, b);
    const al = ['α = 0.9', 'α = 0.5', 'α = 0.1'], sc = [0.8, 0.5, 0.22];
    s.panels.forEach((p, k) => { const f = 0.08 + k * 0.14;
      D(b, f, 0.4, rect(p.x, p.y, p.w, p.h, 'ink', 2.6));
      const w = p.h * sc[k], x = p.cx - w / 2, y = p.cy - w / 2;
      D(b, f + 0.03, 0.3, rect(x, y, w, w, 'ink', 2)); D(b, f + 0.04, 0.3, hatch(x + 4, y + 4, w - 8, w - 8, 'gate', 4 + k * 4), { sfx: null });
      T(b, f + 0.05, p.cx, p.bottom + 50, al[k], { c: 'gate', size: t.body.size, a: 'middle', bold: true }); });
    const e = s.escape;
    D(b, 0.56, 1.1, path(`M ${e.from.x} ${e.from.y} C ${e.c1.x} ${e.c1.y} ${e.c2.x} ${e.c2.y} ${e.to.x} ${e.to.y}`, 'mark', 5), { sfx: 'sketch' });
    D(b, 0.66, 0.3, arrowHead(e.to.x + 40, e.to.y - 30, e.to.x, e.to.y, 'mark', 5), { sfx: null });
    T(b, 0.7, e.to.x + 30, e.to.y + 100, 'forget!', { c: 'mark', size: 110, bold: true, rot: -6, sfx: 'reveal' }); }

  // H9 scale jump: four numbers next to a tower of cards
  { const i = 8, b = B[i], s = L.region('H09', L.scaleJump(...place(i), { n: 48 })), t = s.type, tw = s.tower, ti = s.tiny;
    window.camAt(b, 0, ti.cx, ti.cy - 10, 2.6, 1.4);
    const cell = 44; MAT(b, 0.08, 0.1, { x: ti.cx - cell, y: ti.cy - cell, M: [[0, 1], [2, 4]], cell, size: 26 });
    T(b, 0.12, ti.cx, ti.cy + cell + 40, 'the whole memory', { c: 'mark', size: 26, a: 'middle', bold: true });
    const [o, sz] = place(i);
    window.camAt(b, 0.36, o.x + sz.w / 2, o.y + sz.h / 2, 0.8, 1.2);
    D(b, 0.38, 0.4, line(s.ground.x1, s.ground.y, s.ground.x2, s.ground.y, 'edge', 2.4), { sfx: null });
    for (let k = 0; k < tw.n; k++) { const y = tw.base - (k + 1) * tw.cardH, f = 0.4 + 0.3 * k / tw.n;
      D(b, f, 0.25, () => { const g = document.createElementNS(NS, 'g'); g.appendChild(RC.rectangle(tw.x + (k % 3) * 6, y + 4, tw.w, tw.cardH - 8, opt({ stroke: C('ink'), strokeWidth: 2, fill: K.look.background, fillStyle: 'solid', roughness: 0.8 })));
        g.appendChild(RC.line(tw.x + 20, y + tw.cardH * 0.4, tw.x + tw.w - 20, y + tw.cardH * 0.4, opt({ stroke: C('key'), strokeWidth: 5 }))); g.appendChild(RC.line(tw.x + 20, y + tw.cardH * 0.7, tw.x + tw.w - 40, y + tw.cardH * 0.7, opt({ stroke: C('value'), strokeWidth: 5 })));
        return { node: g, kind: 'path' }; }, { sfx: k % 8 ? null : 'sketch' }); }
    T(b, 0.46, tw.x + tw.w + 40, tw.base - 200, 'attention: one card per token', { c: 'ink', size: 44, bold: true });
    const H = tw.base - tw.top + 700, Wd = H * 16 / 9, cx = (o.x + tw.x + tw.w) / 2 + 200;
    window.camAt(b, 0.62, cx, (tw.top + tw.base) / 2 - 60, 720 / H, 1.6);
    T(b, 0.74, tw.x + tw.w + 60, tw.top + 300, '100,000 tokens later...', { c: 'error', size: 200, bold: true });
    CIRC(b, 0.76, ti.cx, ti.cy, 320, 300, 'mark', 0.5);
    T(b, 0.78, ti.cx - 180, ti.cy - 260, 'vs four numbers', { c: 'mark', size: 150, bold: true, rot: -4 }); }

  // H10 split reveal: picture on top, rule underneath
  { const i = 9, b = B[i], s = L.region('H10', L.splitReveal(...place(i))), t = s.type, U = s.under, [lAn, rAn] = s.open(b, 0.42, 1.3); frameCam(i, b);
    const fU = 0.55;   // the rule is written early in DOM order but under the cover
    HW(b, fU + 0.12, U.cx, U.y + 120, 'one gradient step', { size: t.heading.size, bold: true, a: 'middle' }, 'hlYellow');
    EQ(b, fU, 0.1, { x: U.cx, y: U.cy + 40, size: 80, a: 'middle', runs: [['S', 'ink'], [' ← ', 'ink'], ['S', 'ink'], [' − ', 'ink'], ['β', 'beta'], [' ∇', 'error'], ['L', 'error']] });
    EQ(b, fU + 0.18, 0.06, { x: U.cx, y: U.bottom - 40, size: 44, a: 'middle', runs: [['∇L = ', 'error'], ['(', 'ink'], ['S k', 'key'], [' − ', 'ink'], ['v', 'value'], [')', 'ink'], [' kᵀ', 'key']] });
    const Lh = s.left, Rh = s.right, cy = Lh.y + Lh.h * 0.55, seam = Rh.x, bw = Lh.w * 0.75;
    D(b, 0.04, 0.4, paper(Lh.x, Lh.y, Lh.w, Lh.h, 'ink', 2.4), { anim: lAn });
    D(b, 0.04, 0.4, paper(Rh.x, Rh.y, Rh.w, Rh.h, 'ink', 2.4), { anim: rAn });
    D(b, 0.1, 0.5, path(`M ${seam - bw} ${cy - 220} Q ${seam - bw * 0.55} ${cy + 180} ${seam} ${cy + 180}`, 'ink', 3), { anim: lAn });
    D(b, 0.14, 0.5, path(`M ${seam} ${cy + 180} Q ${seam + bw * 0.55} ${cy + 180} ${seam + bw} ${cy - 220}`, 'ink', 3), { sfx: null, anim: rAn });
    D(b, 0.18, 0.3, dot(seam - bw * 0.62, cy - 22, 44, 'beta'), { anim: lAn });
    D(b, 0.2, 0.4, arrowHead(seam - bw * 0.55, cy + 40, seam - bw * 0.3, cy + 130, 'mark', 3), { sfx: null, anim: lAn });
    T(b, 0.22, seam + 40, Lh.y + 110, 'a ball rolls downhill', { size: t.body.size, anim: rAn });
    T(b, 0.26, seam - 40, Lh.y + 110, 'the picture', { c: 'quiet', size: t.note.size, a: 'end', anim: lAn });
    D(b, 0.3, 0.4, dline(seam, Lh.y + 10, seam, Lh.bottom - 10, 'mark', 2), { sfx: null, kfade: L.fadeAt(b, 0.42, 0, 0.2) }); }

  // H11 constellation: dots join into a delta
  { const i = 10, b = B[i], s = L.region('H11', L.constellation(...place(i), { stars: [[0.42, 0.12], [0.355, 0.37], [0.29, 0.62], [0.22, 0.86], [0.48, 0.86], [0.74, 0.86], [0.58, 0.49], [0.42, 0.12]] })), t = s.type; frameCam(i, b);
    const lab = [['a token', 'ink'], ['key k', 'key'], ['guess S k', 'key'], ['wanted v', 'value'], ['error', 'error'], ['β step', 'beta'], ['write', 'value']];
    const order = [3, 0, 5, 2, 6, 1, 4], st = s.stars;
    order.forEach((k, j) => { const p = st[k], f = 0.08 + j * 0.045;
      D(b, f, 0.25, dot(p.x, p.y, 18, 'ink'), { sfx: null }); D(b, f, 0.25, path(`M ${p.x - 18} ${p.y} L ${p.x + 18} ${p.y} M ${p.x} ${p.y - 18} L ${p.x} ${p.y + 18}`, 'beta', 1.6), { sfx: null });
      T(b, f + 0.01, p.label.tx, p.label.cy + 12, lab[k][0], { c: lab[k][1], size: t.body.size, a: p.label.anchor }); });
    for (let k = 0; k < st.length - 1; k++) D(b, 0.42 + k * 0.045, 0.4, line(st[k].x, st[k].y, st[k + 1].x, st[k + 1].y, 'mark', 3), { sfx: k % 2 ? null : 'sketch' });
    D(b, 0.74, 0.5, raw(() => RC.polygon([[st[0].x, st[0].y], [st[3].x, st[3].y], [st[5].x, st[5].y]], { stroke: 'none', fill: C('hlYellow'), fillStyle: 'hachure', hachureGap: 10, fillWeight: 2, roughness: 0.8 })), { sfx: null });
    T(b, 0.76, s.name.x, s.name.y + 150, 'Δ', { c: 'mark', size: 190, sfx: 'reveal' });
    T(b, 0.8, s.name.x + 150, s.name.y + 120, 'the delta rule', { size: t.heading.size, bold: true }); }

  // H12 layer cake
  { const i = 11, b = B[i], s = L.region('H12', L.layerCake(...place(i))), t = s.type; frameCam(i, b);
    const names = [['tokens', 'ink', 'hlYellow'], ['q  k  v  α  β', 'key', 'hlMint'], ['delta update', 'value', 'hlPink'], ['gate α', 'gate', 'hlYellow'], ['output', 'ink', 'hlMint']];
    const fp = { 4: 0.36, 3: 0.5, 2: 0.64 };
    s.slabs.forEach((sl, k) => { const f = 0.06 + k * 0.05, an = fp[k] ? L.anim({}, [{ b, f: fp[k], d: 0.9, x: 1600 * (0.05 + 0.02 * k), y: -900 * (0.04 + 0.085 * k), r: -6 }], sl.x, sl.y) : undefined;
      D(b, f, 0.4, raw(() => RC.polygon(sl.pts, opt({ stroke: C('ink'), strokeWidth: 2.4, fill: C(names[k][2]), fillStyle: 'solid', roughness: 0.7 }))), { anim: an });
      D(b, f + 0.01, 0.3, line(sl.pts[0][0], sl.pts[0][1] + 4, sl.pts[1][0], sl.pts[1][1] + 4, 'ink', 4), { sfx: null, anim: an });
      T(b, f + 0.02, sl.label.x, sl.label.y + 8, names[k][0], { c: names[k][1], size: t.body.size, bold: true, anim: an }); });
    T(b, 0.78, s._frame.x + 1600 * 0.62, s._frame.y + 900 * 0.92, 'one block, peeled', { c: 'mark', size: t.scribble.size, bold: true, rot: -3 }); }

  // H13 race
  { const i = 12, b = B[i], s = L.region('H13', L.race(...place(i), { n: 8 })), t = s.type; frameCam(i, b);
    T(b, 0.05, s.title.x, L.textY(s.title, t.title.size), 'memory as tokens pile up', { font: 'title', size: t.title.size });
    T(b, 0.08, s.labelA.x, s.labelA.cy + 14, 'attention', { c: 'error', size: t.body.size, bold: true });
    T(b, 0.1, s.labelB.x, s.labelB.cy - 10, 'Gated', { c: 'gate', size: t.body.size, bold: true }); T(b, 0.11, s.labelB.x, s.labelB.cy + 34, 'DeltaNet', { c: 'gate', size: t.body.size, bold: true });
    const B0 = s.laneB, box = { x: B0.x, y: B0.y + 10, w: B0.h - 20, h: B0.h - 20 };
    D(b, 0.12, 0.4, rect(box.x, box.y, box.w, box.h, 'gate', 3, 'hlPink'));
    const F = seq(8, 0.18, 0.7);
    for (let k = 0; k < s.n; k++) { const sg = s.segA(k), f = F(k), last = k === s.n - 1;
      D(b, f, 0.3, rect(sg.x, sg.y, sg.w, sg.h, 'error', 2), { sfx: k % 2 ? null : 'sketch' }); D(b, f + 0.005, 0.3, hatch(sg.x + 4, sg.y + 4, sg.w - 8, sg.h - 8, 'error', 7), { sfx: null });
      T(b, f, s.clock.right, L.textY(s.clock, t.heading.size), 'tokens: ' + (k + 1) * 10 + 'k', { size: t.heading.size, bold: true, a: 'end', sfx: null, kfade: last ? undefined : L.fadeAt(b, F(k + 1) - 0.005, 0, 0.15) });
      D(b, f, 0.3, ring(box.x + box.w / 2, box.y + box.h / 2, box.w * 0.5, 'gate', 2), { sfx: null, kfade: L.fadeAt(b, f + SEC(b, 0.5), 0, 0.4) }); }
    T(b, 0.76, box.x + box.w + 40, B0.cy + 14, 'same size, forever', { c: 'mark', size: t.scribble.size, bold: true, rot: -2 }); }

  // H14 rotate reveal: a list that was a chart
  { const i = 13, b = B[i], s = L.region('H14', L.rotateReveal(...place(i), { n: 6 })), t = s.type; frameCam(i, b);
    T(b, 0.05, s.title.x, L.textY(s.title, t.title.size), 'a list of α values', { font: 'title', size: t.title.size });
    const toks = ['the', 'cat', 'sat', '.', 'a', 'dog'], al = [0.95, 0.93, 0.94, 0.08, 0.9, 0.92], fT = 0.46;
    group('turn', s.turn(b, fT, 1.4)); inGroup('turn');
    s.rows.forEach((r, k) => { const f = 0.1 + k * 0.05, bw = al[k] * s.barMax, y = r.cy;
      T(b, f, r.x, y + 12, toks[k], { size: t.body.size, bold: k === 3, c: k === 3 ? 'mark' : 'ink' });
      D(b, f + 0.01, 0.3, rect(s.barX, y - 16, Math.max(8, bw), 32, 'gate', 2), { sfx: null }); D(b, f + 0.015, 0.3, hatch(s.barX + 3, y - 13, Math.max(4, bw - 6), 26, 'gate', 5), { sfx: null });
      T(b, f + 0.02, s.barX + Math.max(8, bw) + 16, y + 12, fmt(al[k]), { c: 'gate', size: t.note.size, sfx: null }); });
    inGroup(null);
    const ax = s.axis; D(b, 0.66, 0.5, arrowHead(ax.x1 - 30, ax.y, ax.x2 + 40, ax.y, 'edge', 2.4));
    T(b, 0.7, ax.x2 + 40, ax.y + 50, 'time', { c: 'quiet', size: t.note.size, a: 'end' });
    T(b, 0.74, s.note.x, L.textY(s.note, t.scribble.size), 'it was a graph all along', { c: 'mark', size: t.scribble.size, bold: true, rot: -3 }); }

  // H15 words as the diagram
  { const i = 14, b = B[i], s = L.region('H15', L.typeDiagram(...place(i))), t = s.type; frameCam(i, b);
    const lt = L.decayLetters('remember', s.line1.x, 170, 0.8, (ch, sz) => measure(ch, sz));
    lt.forEach((l, k) => T(b, 0.08 + k * 0.035, l.x, s.line1.bottom - 30, l.ch, { c: 'gate', size: l.size, bold: true, d: 0.25, sfx: k ? null : 'write', kfade: [[b, 0, Math.max(0.55, Math.pow(0.88, k)), 0]] }));
    T(b, 0.42, lt[lt.length - 1].x + lt[lt.length - 1].w + 40, s.line1.bottom - 30, '× α per letter', { c: 'quiet', size: t.note.size });
    const ex = s.line2.x, ey = s.line2.bottom - 40, es = 150;
    const er = L.decayLetters('erase', ex, es, 1, (ch, sz) => measure(ch, sz));
    er.forEach((l, k) => T(b, 0.46 + k * 0.02, l.x, ey, l.ch, { c: 'error', size: es, bold: true, d: 0.2, sfx: null, kfade: [[b, 0.62 + k * 0.012, 0.1, 0.25]] }));
    HL(b, 0.6, ex - 10, ey - es * 0.7, er[er.length - 1].x + er[er.length - 1].w - ex + 20, es * 0.8, 'hlPink', 0.5, { kfade: L.fadeAt(b, 0.7, 0.35, 0.4) });
    T(b, 0.72, ex + 30, ey + 10, 'write', { c: 'value', size: es, bold: true, rot: -3, sfx: 'reveal' });
    T(b, 0.8, s.note.x, s.note.y + 40, 'erase, then write', { c: 'mark', size: t.scribble.size, bold: true, rot: -3 });
    T(b, 0.82, s.caption.x, L.textY(s.caption, t.note.size), 'the type is the diagram', { c: 'quiet', size: t.note.size }); }

  // outro: the whole map
  window.camAt('outro', 0.1, 8000, 2700, 0.078, 1.8);
};
