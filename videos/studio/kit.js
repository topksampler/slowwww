// Explainer studio kit: hand-drawn canvas, camera, spotlight, timing, checks.
// A scene file calls these globals; build.py supplies timing, camera, look and sound plans.
(function () {
  const NS = 'http://www.w3.org/2000/svg';
  const svg = document.getElementById('s'), cam = document.getElementById('cam');
  const rc = rough.svg(svg);
  const K = window.K = { scene: [], regions: {}, camKeys: [], spots: [], els: [], beats: [], beatIdx: {} };

  // ---------- look (colour roles) ----------
  const DEFAULT_LOOK = { background: '#000', roles: { ink: '#f4f4f0', quiet: '#8a8a8a', accent: '#e65ad8', good: '#7be08a', warn: '#f47c7c', note: '#8f8cf2', arrow: '#f2d64b', edge: '#6d6d6d' }, dim: 0.28, titleFont: 'CaveatBrush' };
  K.look = DEFAULT_LOOK;
  const C = window.C = role => (K.look.roles[role] || role);
  const HAND = 'Kalam, "WenQuanYi Zen Hei"';
  const R = o => Object.assign({ roughness: 1.2, bowing: 1.1, strokeWidth: 2.4 }, o);

  // ---------- primitives (return builders) ----------
  const txt = window.txt = (x, y, s, o = {}) => () => { const t = document.createElementNS(NS, 'text');
    t.setAttribute('x', x); t.setAttribute('y', y); t.textContent = s;
    t.setAttribute('fill', C(o.c || 'ink')); t.setAttribute('font-family', o.font === 'title' ? K.look.titleFont : HAND);
    t.setAttribute('font-weight', o.font === 'title' ? (K.look.titleFont === 'Inter' ? 800 : 400) : (o.bold ? 700 : 400)); t.setAttribute('font-size', o.size || 32);
    t.setAttribute('text-anchor', o.a || 'start'); if (o.halo) { t.setAttribute('stroke', K.look.background); t.setAttribute('stroke-width', 5); t.setAttribute('paint-order', 'stroke'); t.setAttribute('stroke-linejoin', 'round'); } return { node: t, kind: 'text' }; };
  const rect = window.rect = (x, y, w, h, c = 'ink', sw = 2.4, fill) => () => ({ node: rc.rectangle(x, y, w, h, R({ stroke: C(c), strokeWidth: sw, ...(fill ? { fill: C(fill), fillStyle: 'solid' } : {}) })), kind: 'path' });
  const ell = window.ell = (cx, cy, w, h, c = 'warn', sw = 3) => () => ({ node: rc.ellipse(cx, cy, w, h, R({ stroke: C(c), strokeWidth: sw, roughness: 1.5 })), kind: 'path' });
  const circ = window.circ = (cx, cy, d, c = 'ink', sw = 2.4) => () => ({ node: rc.circle(cx, cy, d, R({ stroke: C(c), strokeWidth: sw, roughness: 0.9 })), kind: 'path' });
  const line = window.line = (x1, y1, x2, y2, c = 'edge', sw = 2) => () => ({ node: rc.line(x1, y1, x2, y2, R({ stroke: C(c), strokeWidth: sw, roughness: 0.8 })), kind: 'path' });
  const path = window.path = (d, c = 'ink', sw = 2.6) => () => ({ node: rc.path(d, R({ stroke: C(c), strokeWidth: sw, roughness: 0.9 })), kind: 'path' });
  function head(g, x2, y2, a, c, sw, L) { for (const s of [-1, 1]) g.appendChild(rc.line(x2, y2, x2 - L * Math.cos(a + s * 0.5), y2 - L * Math.sin(a + s * 0.5), R({ stroke: C(c), strokeWidth: sw, roughness: 0.7 }))); }
  const arrow = window.arrow = (x1, y1, x2, y2, c = 'arrow', sw = 2.6) => () => { const g = document.createElementNS(NS, 'g');
    g.appendChild(rc.line(x1, y1, x2, y2, R({ stroke: C(c), strokeWidth: sw, roughness: 1 })));
    head(g, x2, y2, Math.atan2(y2 - y1, x2 - x1), c, sw, 14 + sw * 2); return { node: g, kind: 'path', arrow: true }; };
  const loopArrow = window.loopArrow = (cx, cy, r, c = 'arrow') => () => { const g = document.createElementNS(NS, 'g'); const a0 = -2.6, a1 = 2.0;
    g.appendChild(rc.arc(cx, cy, 2 * r, 2 * r, a0, a1, false, R({ stroke: C(c), strokeWidth: 3, roughness: 0.9 })));
    head(g, cx + r * Math.cos(a1), cy + r * Math.sin(a1), a1 + Math.PI / 2, c, 3, 18); return { node: g, kind: 'path' }; };
  const doc = (x, y, w, h, lines) => () => { const g = document.createElementNS(NS, 'g');
    g.appendChild(rc.rectangle(x, y, w, h, R({ stroke: C('ink'), strokeWidth: 2.2, fill: K.look.background, fillStyle: 'solid' })));
    for (let i = 0; i < lines; i++) g.appendChild(rc.line(x + 20, y + 40 + i * 30, x + w - 20 - (i % 3) * 30, y + 40 + i * 30, R({ stroke: C('quiet'), strokeWidth: 2, roughness: 0.6 })));
    return { node: g, kind: 'path' }; };

  // ---------- timing ----------
  // at(beat, frac, dur, shape, {sfx, region}) ; beat = id string or index
  window.at = (b, f, d, fn, o) => { if (typeof o === 'string') o = { sfx: o }; o = o || {}; K.scene.push({ b, f, d, fn, ...o, region: o.region || K.cur, group: o.group || K.curGroup }); };
  // motion (opt-in, added for layouts part 2): group(name, anim) gives every element drawn while inGroup(name) is set the same anim
  K.groups = {}; window.group = (name, anim) => { K.groups[name] = anim; return name; }; window.inGroup = name => { K.curGroup = name || null; };
  window.region = (name, box) => { K.regions[name] = box; K.cur = name; return box; };
  window.inRegion = name => { K.cur = name; };

  // ---------- components ----------
  // each takes (beat, frac, span, spec) and spreads its pieces over [frac, frac+span] of the beat
  window.docStack = (b, f, span, { x, y, n = 5, w = 210, h = 250, lines = 6 }) => {
    for (let i = 0; i < n; i++) at(b, f + span * i / n, 0.5, doc(x + i * 18, y + i * 14, w, h, i === n - 1 ? lines : 0), 'sketch');
    return { x, y, w: w + n * 18, h: h + n * 14, cx: x + (w + n * 18) / 2, cy: y + (h + n * 14) / 2 }; };
  window.boxRow = (b, f, span, { x, y, items, w = 56, h = 60, gap = 6, c = 'ink', tc, size = 32, bold = false, sw = 1.8 }) => {
    const step = w + gap, n = items.length;
    items.forEach((s, k) => { const ff = f + span * k / Math.max(1, n);
      at(b, ff, 0.3, rect(x + k * step, y, w, h, c, sw), 'sketch');
      at(b, ff + 0.01, 0.25, txt(x + k * step + w / 2, y + h / 2 + size * 0.35, s, { c: tc || c, size, bold, a: 'middle' }), 'write'); });
    return { x, y, w: n * step - gap, h, cx: k => x + k * step + w / 2, left: k => x + k * step, right: x + n * step - gap, bottom: y + h }; };
  window.table = (b, f, span, { x, y, w, rows, rowH = 70, title, col2 = 180, size = 30 }) => {
    if (title) at(b, f, 0.6, txt(x + w / 2, y - 22, title, { font: 'title', size: 40, a: 'middle' }), 'write');
    at(b, f + 0.02, 0.6, rect(x, y, w, rowH * rows.length + 30, 'ink'), 'sketch');
    rows.forEach((r, i) => { if (!r) return; const [a, bb, c, when] = r; const bf = when != null ? when : f + span * (i + 1) / (rows.length + 1);
      const yy = y + 58 + i * rowH; const [rb, rf] = Array.isArray(bf) ? bf : [b, bf]; at(rb, rf, 0.4, txt(x + 30, yy, a, { size }), 'write');
      if (bb) at(rb, rf + 0.03, 0.5, txt(x + col2, yy, bb, { c: c || 'quiet', size, bold: !!c }), 'write'); });
    return { x, y, w, h: rowH * rows.length + 30, rowY: i => y + 58 + i * rowH }; };
  window.net = (b, f, span, { x, y, layers = [3, 5, 5, 3], dx = 200, dy = 88, inC = 'warn' }) => {
    const nodes = layers.map((n, l) => [...Array(n)].map((_, i) => [x + l * dx, y + (i - (n - 1) / 2) * dy]));
    let e = 0; for (let l = 0; l < layers.length - 1; l++) for (const p of nodes[l]) for (const q of nodes[l + 1]) { at(b, f + span * (0.1 + l * 0.25) + (e % 25) * 0.002, 0.35, line(p[0], p[1], q[0], q[1], 'edge', 1.4), e % 6 ? null : 'sketch'); e++; }
    nodes.forEach((L, l) => L.forEach(([cx, cy], i) => at(b, f + span * l * 0.25 + i * 0.01, 0.3, circ(cx, cy, 34, l === 0 ? inC : 'ink', 2.6), i ? null : 'sketch')));
    const maxN = Math.max(...layers); return { x: x - 20, y: y - (maxN - 1) / 2 * dy - 20, w: (layers.length - 1) * dx + 40, h: (maxN - 1) * dy + 40, left: x - 20, right: x + (layers.length - 1) * dx + 20, cy: y }; };
  window.bracket = (b, f, span, { x1, x2, y, c = 'accent', sw = 6, depth = 50 }) => {
    at(b, f, span * 0.7, path(`M ${x1} ${y - depth} L ${x1} ${y} L ${x2} ${y} L ${x2} ${y - depth}`, c, sw), 'sketch');
    at(b, f + span * 0.6, span * 0.3, line((x1 + x2) / 2, y, (x1 + x2) / 2, y + depth, c, sw), 'sketch'); };


  // ---------- maths components ----------
  // measure text width in world units (fonts are loaded before SCENE runs)
  const measure = (s, size, font) => { const t = document.createElementNS(NS, 'text'); t.setAttribute('font-size', size); t.setAttribute('font-family', font || HAND); t.textContent = s; cam.appendChild(t); const w = t.getComputedTextLength(); cam.removeChild(t); return w; };
  // eq(b,f,span,{x,y,size,a,runs:[[text, role, 'sub'|'sup'|null, id], ...]}) -> {ids:{id:{x,y,w,h,cx}}, x, right, y}
  // Each run is written on in turn across span. Spaces at the ends of a run become gaps.
  window.eq = (b, f, span, { x, y, size = 56, a = 'start', runs }) => {
    const items = runs.map(([s0, c, k, id]) => { const lead = s0.match(/^ */)[0].length, trail = s0.match(/ *$/)[0].length, s = s0.trim(); const fs = k ? size * 0.6 : size;
      return { s, c, k, id, lead, trail, fs, w: s ? measure(s, fs) : 0 }; });
    let total = 0; items.forEach(it => { total += it.lead * size * 0.22 + it.w + (it.k ? 2 : 0) + it.trail * size * 0.22; });
    let cx = a === 'middle' ? x - total / 2 : a === 'end' ? x - total : x; const ids = {}; const x0 = cx;
    items.forEach((it, i) => { cx += it.lead * size * 0.22; const yy = it.k === 'sub' ? y + size * 0.22 : it.k === 'sup' ? y - size * 0.42 : y;
      if (it.s) at(b, f + span * i / items.length, Math.max(0.15, 0.5 * span / items.length * (K.beats.length ? 1 : 1)), txt(cx, yy, it.s, { c: it.c || 'ink', size: it.fs }), i % 3 ? null : 'write');
      if (it.id) ids[it.id] = { x: cx, y: y - size * 0.72, w: it.w, h: size * 0.9, cx: cx + it.w / 2, bottom: y + size * 0.25 };
      cx += it.w + (it.k ? 2 : 0) + it.trail * size * 0.22; });
    return { ids, x: x0, right: cx, y }; };
  const fmtNum = v => { if (typeof v === 'string') return v; const r = Math.round(v * 100) / 100; let s = ('' + r); if (Math.abs(r) < 1 && r !== 0) s = s.replace(/^(-?)0\./, '$1.'); return s; };
  // matrix(b,f,span,{x,y,M,cell,label,role,hi:{col|row, role}, changed:[[i,j],..], changedRole, shade:true}) -> geometry
  window.matrix = (b, f, span, { x, y, M, cell = 52, label, role = 'ink', hi, changed = [], changedRole = 'value', shade = true, size }) => {
    const n = M.length, m = M[0].length, fs = size || cell * 0.42, isCh = (i, j) => changed.some(([a, bb]) => a === i && bb === j);
    if (label) at(b, f, 0.4, txt(x + m * cell / 2, y - 16, label, { c: 'quiet', size: Math.max(20, cell * 0.42), a: 'middle' }), 'write');
    at(b, f + span * 0.05, 0.5, rect(x, y, m * cell, n * cell, role, 2.2), 'sketch');
    M.forEach((r, i) => r.forEach((v, j) => { const ff = f + span * (0.1 + 0.8 * (i * m + j) / (n * m)); const val = typeof v === 'number' ? Math.abs(v) : 0;
      if (shade && val > 0.005) at(b, ff, 0.25, () => ({ node: rc.rectangle(x + j * cell + 5, y + i * cell + 5, cell - 10, cell - 10, { stroke: 'none', fill: C(isCh(i, j) ? changedRole : 'quiet'), fillStyle: 'hachure', hachureGap: Math.max(4, 11 - Math.min(1, val) * 7), fillWeight: 1.1, roughness: 0.7 }), kind: 'path' }), null);
      at(b, ff + 0.01, 0.2, txt(x + j * cell + cell / 2, y + i * cell + cell / 2 + fs * 0.36, fmtNum(v), { size: fs, a: 'middle', halo: true, c: isCh(i, j) ? changedRole : 'ink' }), null); }));
    if (hi) { if (hi.col != null) at(b, f + span * 0.95, 0.4, rect(x + hi.col * cell - 4, y - 6, cell + 8, n * cell + 12, hi.role || 'key', 2.8), 'sketch');
      if (hi.row != null) at(b, f + span * 0.95, 0.4, rect(x - 6, y + hi.row * cell - 4, m * cell + 12, cell + 8, hi.role || 'value', 2.8), 'sketch'); }
    return { x, y, w: m * cell, h: n * cell, right: x + m * cell, bottom: y + n * cell, cx: x + m * cell / 2, cy: y + n * cell / 2, cellX: j => x + j * cell + cell / 2, cellY: i => y + i * cell + cell / 2 }; };
  // vec(b,f,span,{x,y,vals,role,orient:'col'|'row',cell,label}) bracketed numbers
  window.vec = (b, f, span, { x, y, vals, role = 'ink', orient = 'col', cell = 48, label, size }) => {
    const n = vals.length, fs = size || cell * 0.5, W = orient === 'col' ? cell : n * cell, H = orient === 'col' ? n * cell : cell;
    const br = (d) => () => ({ node: rc.path(d, R({ stroke: C(role), strokeWidth: 2.4, roughness: 0.7 })), kind: 'path' });
    if (orient === 'col') { at(b, f, 0.3, br(`M ${x + 10} ${y} L ${x} ${y} L ${x} ${y + H} L ${x + 10} ${y + H}`), 'sketch'); at(b, f + span * 0.9, 0.3, br(`M ${x + W - 10} ${y} L ${x + W} ${y} L ${x + W} ${y + H} L ${x + W - 10} ${y + H}`), null); }
    else { at(b, f, 0.3, br(`M ${x} ${y + 10} L ${x} ${y} L ${x + W} ${y} L ${x + W} ${y + 10}`), 'sketch'); at(b, f + span * 0.9, 0.3, br(`M ${x} ${y + H - 10} L ${x} ${y + H} L ${x + W} ${y + H} L ${x + W} ${y + H - 10}`), null); }
    vals.forEach((v, i) => { const cx = orient === 'col' ? x + W / 2 : x + i * cell + cell / 2, cy = orient === 'col' ? y + i * cell + cell / 2 : y + H / 2;
      at(b, f + span * (0.1 + 0.8 * i / n), 0.2, txt(cx, cy + fs * 0.36, fmtNum(v), { c: role, size: fs, a: 'middle', bold: true }), i ? null : 'write'); });
    if (label) at(b, f + span, 0.4, txt(x + W / 2, orient === 'col' ? y + H + 34 : y - 14, label, { c: role, size: 26, a: 'middle' }), 'write');
    return { x, y, w: W, h: H, right: x + W, bottom: y + H, cx: x + W / 2, cy: y + H / 2 }; };
  // bars(b,f,span,{x,y,vals,role,label,h,w,max}) a small hand bar plot, baseline at y+h
  window.bars = (b, f, span, { x, y, vals, role = 'ink', label, h = 120, w = 28, max }) => {
    const mx = max || Math.max(...vals.map(Math.abs), 1e-9);
    at(b, f, 0.3, line(x - 6, y + h, x + vals.length * w + 6, y + h, 'quiet', 1.6), 'sketch');
    vals.forEach((v, i) => { const bh = Math.abs(v) / mx * h; if (bh < 1) return; const yy = v >= 0 ? y + h - bh : y + h;
      at(b, f + span * (0.15 + 0.7 * i / vals.length), 0.3, () => ({ node: rc.rectangle(x + i * w + 4, yy, w - 8, bh, { stroke: C(role), strokeWidth: 1.6, fill: C(role), fillStyle: 'hachure', hachureGap: 4, roughness: 0.7 }), kind: 'path' }), i ? null : 'sketch'); });
    if (label) at(b, f + span, 0.4, txt(x + vals.length * w / 2, y + h + 34, label, { c: role, size: 24, a: 'middle' }), 'write');
    return { x, y, w: vals.length * w, h, right: x + vals.length * w, bottom: y + h + 40 }; };
  // card(b,f,dur,{x,y,w,h,keyRole,valRole,rot}) an index card: blue key strip over green value strip
  window.card = (b, f, d, { x, y, w = 120, h = 76 }) => {
    at(b, f, d, () => { const g = document.createElementNS(NS, 'g');
      g.appendChild(rc.rectangle(x, y, w, h, R({ stroke: C('ink'), strokeWidth: 1.8, fill: K.look.background, fillStyle: 'solid', roughness: 0.8 })));
      g.appendChild(rc.line(x + 12, y + h * 0.35, x + w - 12, y + h * 0.35, R({ stroke: C('key'), strokeWidth: 5, roughness: 0.6 })));
      g.appendChild(rc.line(x + 12, y + h * 0.68, x + w - 24, y + h * 0.68, R({ stroke: C('value'), strokeWidth: 5, roughness: 0.6 }))); return { node: g, kind: 'path' }; }, 'sketch');
    return { x, y, w, h }; };

  // ---------- engine ----------
  const ease = p => p < .5 ? 4 * p * p * p : 1 - Math.pow(-2 * p + 2, 3) / 2;
  K.time = (b, f) => { const i = typeof b === 'number' ? b : K.beatIdx[b]; if (i == null) throw new Error('unknown beat ' + b); return K.beats[i].start + f * K.beats[i].dur; };
  K.build = function (timing, plans = {}) {
    if (plans.look) K.look = Object.assign({}, DEFAULT_LOOK, plans.look, { roles: Object.assign({}, DEFAULT_LOOK.roles, plans.look.roles || {}) });
    document.body.style.background = K.look.background; svg.style.background = K.look.background;
    if (K.look.grid) { const g = K.look.grid, gl = document.createElementNS(NS, 'g'), ext = g.extent || [-2000, -2000, 8000, 6000];
      for (let x = ext[0]; x <= ext[2]; x += g.size || 24) { const l = document.createElementNS(NS, 'line'); l.setAttribute('x1', x); l.setAttribute('x2', x); l.setAttribute('y1', ext[1]); l.setAttribute('y2', ext[3]); l.setAttribute('stroke', g.color || '#ddd6c6'); l.setAttribute('stroke-width', 0.6); gl.appendChild(l); }
      for (let y = ext[1]; y <= ext[3]; y += g.size || 24) { const l = document.createElementNS(NS, 'line'); l.setAttribute('y1', y); l.setAttribute('y2', y); l.setAttribute('x1', ext[0]); l.setAttribute('x2', ext[2]); l.setAttribute('stroke', g.color || '#ddd6c6'); l.setAttribute('stroke-width', 0.6); gl.appendChild(l); }
      cam.appendChild(gl); }
    let acc = 0; K.beats = timing.map((t, i) => { const o = { ...t, start: acc }; acc += t.dur; K.beatIdx[t.id || i] = i; return o; });
    window.SCENE();
    for (const it of K.scene) { const e = it.fn(); cam.appendChild(e.node); e.t0 = K.time(it.b, it.f); e.d = it.d; e.sfx = it.sfx; e.region = it.region; e.beat = typeof it.b === 'number' ? it.b : K.beatIdx[it.b];
      const an = it.anim || (it.group && K.groups[it.group]); if (an) e.anim = K.prepAnim(an);
      if (it.kfade) e.kfade = it.kfade.map(([b, f, o, d]) => ({ t: K.time(b, f), o, d: d == null ? 0.6 : d })).sort((a, c) => a.t - c.t);
      if (e.kind === 'path') { e.paths = []; e.node.querySelectorAll('path').forEach(p => { const fill = p.getAttribute('fill'); if (fill && fill !== 'none') { p.style.opacity = 0; (e.fills = e.fills || []).push(p); } else { const L = p.getTotalLength(); p.style.strokeDasharray = L + ' ' + L; p.style.strokeDashoffset = L; e.paths.push([p, L]); } }); }
      else { const bb = e.node.getBBox(); const id = 'c' + K.els.length; const cp = document.createElementNS(NS, 'clipPath'); cp.id = id; const r = document.createElementNS(NS, 'rect');
        r.setAttribute('x', bb.x - 6); r.setAttribute('y', bb.y - 20); r.setAttribute('height', bb.height + 40); r.setAttribute('width', 0);
        cp.appendChild(r); cam.appendChild(cp); e.node.setAttribute('clip-path', `url(#${id})`); e.clip = r; e.w = bb.width + 12; }
      K.els.push(e); }
    // camera: plan from camera.json, else the scene's own camAt calls
    let keys = (plans.camera && plans.camera.keys) ? plans.camera.keys.concat(K.camKeys) : K.camKeys;  // scene camAt keys add to camera.json
    if (!keys.length) { const rs = Object.values(K.regions), x0 = Math.min(...rs.map(r => r.x)), y0 = Math.min(...rs.map(r => r.y)), bb = { x: x0, y: y0, width: Math.max(...rs.map(r => r.x + r.w)) - x0, height: Math.max(...rs.map(r => r.y + r.h)) - y0 }, m = 1.02; keys = [{ beat: 0, frac: 0, move: 0, x: bb.x + bb.width / 2, y: bb.y + bb.height / 2, z: Math.min(1280 / (bb.width * m), 720 / (bb.height * m)) }]; }  // no plan: show everything
    K.camKeys = keys.map(k => { let { x, y, z } = k; if (k.region) { const r = K.regions[k.region]; if (!r) throw new Error('camera: unknown region ' + k.region);
        const m = { wide: 0.18, medium: 0.1, close: 0.04 }[k.shot || 'medium']; z = Math.min(1280 / (r.w * (1 + 2 * m)), 720 / (r.h * (1 + 2 * m))); if (k.maxZoom) z = Math.min(z, k.maxZoom); x = r.x + r.w / 2; y = r.y + r.h / 2; }
      return { ...k, x, y, z, t: K.time(k.beat, k.frac || 0), move: k.move == null ? 1.3 : k.move }; }).sort((a, b) => a.t - b.t);
    K.spots = ((plans.look && plans.look.spotlight) || []).map(s => ({ ...s, t: K.time(s.beat, s.frac || 0), d: s.fade || 0.6 }));
    return acc; };
  window.camAt = (beat, frac, x, y, z, move = 1.3) => K.camKeys.push({ beat, frac, x, y, z, move });
  K.camAtTime = t => { const ks = K.camKeys; let i = 0; for (let j = 0; j < ks.length; j++) if (ks[j].t <= t) i = j;
    const k = ks[i], p0 = i > 0 ? ks[i - 1] : k; let p = k.move ? Math.min(1, (t - k.t) / k.move) : 1; p = ease(Math.max(0, p));
    const lz = Math.log(p0.z) + (Math.log(k.z) - Math.log(p0.z)) * p; return [p0.x + (k.x - p0.x) * p, p0.y + (k.y - p0.y) * p, Math.exp(lz)]; };
  // anim = {start:{x,y,s,sx,sy,r}, ox, oy, keys:[{b,f,d, x,y,s,sx,sy,r}]}: each key eases from the previous state to its (absolute) state.
  // x,y = offset from where the element was drawn; s/sx/sy scale and r (degrees) rotate about (ox, oy).
  const ID = { x: 0, y: 0, s: 1, sx: 1, sy: 1, r: 0 };
  K.prepAnim = a => ({ ox: a.ox || 0, oy: a.oy || 0, start: { ...ID, ...(a.start || {}) }, keys: (a.keys || []).map(k => ({ ...k, t: K.time(k.b, k.f || 0), d: k.d == null ? 1 : k.d })).sort((p, q) => p.t - q.t) });
  K.animAt = (a, t) => { let st = { ...a.start }; for (const k of a.keys) { if (t < k.t) break; const p = k.d > 0 ? ease(Math.min(1, (t - k.t) / k.d)) : 1, nx = {};
      for (const n of Object.keys(ID)) nx[n] = st[n] + ((k[n] != null ? k[n] : st[n]) - st[n]) * p; st = nx; } return st; };
  K.applyAnim = (e, t) => { const s = K.animAt(e.anim, t), { ox, oy } = e.anim;
    e.node.setAttribute('transform', `translate(${(s.x + ox).toFixed(2)},${(s.y + oy).toFixed(2)}) rotate(${s.r.toFixed(3)}) scale(${(s.s * s.sx).toFixed(5)},${(s.s * s.sy).toFixed(5)}) translate(${-ox},${-oy})`); };
  K.dimAt = (e, t) => { let o = 1; for (const s of K.spots) { if (t < s.t) continue; const p = Math.min(1, (t - s.t) / s.d);
      const target = !s.focus || s.focus.length === 0 || s.focus.includes(e.region) ? 1 : (s.dim != null ? s.dim : K.look.dim); o = o + (target - o) * p; }
    if (e.kfade) { let m = 1; for (const k of e.kfade) { if (t < k.t) break; const p = k.d > 0 ? Math.min(1, (t - k.t) / k.d) : 1; m = m + (k.o - m) * p; } o *= m; } return o; };
  K.setTime = function (t) { const [x, y, z] = K.camAtTime(t); K.view = { x, y, z };
    cam.setAttribute('transform', `translate(${640 - x * z},${360 - y * z}) scale(${z})`);
    for (const e of K.els) { const p = Math.max(0, Math.min(1, (t - e.t0) / e.d)), q = p < 1 ? 1 - Math.pow(1 - p, 2) : 1;
      if (e.paths) for (const [pa, L] of e.paths) pa.style.strokeDashoffset = L * (1 - q);
      if (e.fills) e.fills.forEach(f => f.style.opacity = p > 0 ? 1 : 0);
      if (e.clip) e.clip.setAttribute('width', e.w * q);
      if (e.anim) K.applyAnim(e, t);
      e.node.style.opacity = K.dimAt(e, t); } };
  K.events = () => K.els.filter(e => e.sfx).map(e => ({ t: e.t0, d: e.d, k: e.sfx, beat: e.beat }))
    .concat(K.camKeys.filter(k => k.move && k.t > 0).map(k => ({ t: k.t, d: k.move, k: 'cam' })));

  // ---------- checks (run at the end of each beat) ----------
  K.check = function (bi) { const t = K.beats[bi].start + K.beats[bi].dur - 0.05; K.setTime(t); const out = [];
    const vis = K.els.filter(e => t >= e.t0 + e.d && K.dimAt(e, t) > 0.5);
    const boxes = vis.filter(e => e.kind === 'text').map(e => { const r = e.node.getBoundingClientRect(), hh = r.bottom - r.top; return { e, r: { l: r.left, t: r.top + hh * 0.28, r: r.right, b: r.bottom - hh * 0.22 } }; })
      .filter(o => o.r.r > 0 && o.r.l < 1920 && o.r.b > 0 && o.r.t < 1080);
    const W = window.innerWidth, H = window.innerHeight, label = e => e.node.textContent.slice(0, 30);
    for (const o of boxes) { const h = o.r.b - o.r.t; if (h < 9) continue;
      if (o.e.beat === bi && (o.r.l < 4 || o.r.r > W - 4 || o.r.t < 4 || o.r.b > H - 4)) out.push({ beat: bi, kind: 'cut-off', text: label(o.e) }); }
    for (let i = 0; i < boxes.length; i++) for (let j = i + 1; j < boxes.length; j++) { const a = boxes[i].r, b = boxes[j].r;
      const ix = Math.min(a.r, b.r) - Math.max(a.l, b.l), iy = Math.min(a.b, b.b) - Math.max(a.t, b.t);
      if (ix > 2 && iy > 2) { const area = ix * iy, small = Math.min((a.r - a.l) * (a.b - a.t), (b.r - b.l) * (b.b - b.t));
        if (area > 0.12 * small && (boxes[i].e.beat === bi || boxes[j].e.beat === bi)) out.push({ beat: bi, kind: 'text-overlap', text: label(boxes[i].e) + ' | ' + label(boxes[j].e) }); } }
    const m = cam.getScreenCTM();
    for (const e of vis.filter(e => e.arrow && e.beat === bi)) { const p = e.paths[0][0], L = e.paths[0][1];
      for (let s = 0.08; s < 0.92; s += 0.04) { const pt = p.getPointAtLength(L * s), sx = pt.x * m.a + m.e, sy = pt.y * m.d + m.f;
        const hit = boxes.find(o => sx > o.r.l + 3 && sx < o.r.r - 3 && sy > o.r.t + 6 && sy < o.r.b - 4); if (hit) { out.push({ beat: bi, kind: 'arrow-through-text', text: label(hit.e) }); break; } } }
    return out; };
})();
