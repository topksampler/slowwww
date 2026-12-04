// "a move is a theft" in the notebook look: rough.js for the hand-drawn shapes,
// Anime.js v4 timeline for every motion (seeked frame by frame), Proton for one dust puff.
(() => {
  // deterministic randomness for rough.js and Proton
  let seed = 7; Math.random = () => { seed |= 0; seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  const C = { bg: '#F4F1EA', grid: '#ddd6c6', ink: '#1C1B19', quiet: '#857f73', key: '#2F4C9C', value: '#2E7D4F', beta: '#B5832A', error: '#C2412D', gate: '#7A4FA0', mark: '#A8326E', hlY: '#F6E27A', hlP: '#F4B6C2', hlM: '#BFE8D0', term: '#23221F', termText: '#EDE8DC', termGood: '#8FD19E', termDim: '#9C968A', mint: '#cdebd9', pink: '#f6cbd3' };
  const NS = 'http://www.w3.org/2000/svg', svg = document.getElementById('s'), rc = rough.svg(svg);
  const el = (tag, a = {}, p = svg) => { const e = document.createElementNS(NS, tag); for (const k in a) e.setAttribute(k, a[k]); p.appendChild(e); return e; };
  const g = (p = svg) => el('g', {}, p);
  const T = (x, y, s, o = {}, p = svg) => { const e = el('text', { x, y, 'font-size': o.size || 30, fill: o.c || C.ink, 'text-anchor': o.a || 'start', 'font-weight': o.w || 400 }, p); if (o.mono) e.setAttribute('class', 'mono'); if (o.font) e.setAttribute('font-family', o.font); if (o.italic) e.setAttribute('font-style', 'italic'); e.textContent = s; return e; };
  const R = (node, p = svg) => { p.appendChild(node); return node; };
  const op = (e, v) => e.setAttribute('opacity', Math.max(0, Math.min(1, v)));
  const lerp = (a, b, t) => a + (b - a) * t;
  const q = (p0, c, p1, t) => ({ x: (1 - t) * (1 - t) * p0.x + 2 * (1 - t) * t * c.x + t * t * p1.x, y: (1 - t) * (1 - t) * p0.y + 2 * (1 - t) * t * c.y + t * t * p1.y });
  const poly = (pts) => 'M' + pts.map(p => p.x.toFixed(1) + ',' + p.y.toFixed(1)).join('L');
  let CW = 18; // JetBrains Mono advance at 30px

  // ---------- paper ----------
  el('rect', { x: 0, y: 0, width: 1920, height: 1080, fill: C.bg });
  const grid = g(); for (let x = 0; x <= 1920; x += 24) el('line', { x1: x, y1: 0, x2: x, y2: 1080, stroke: C.grid, 'stroke-width': 1 }, grid); for (let y = 0; y <= 1080; y += 24) el('line', { x1: 0, y1: y, x2: 1920, y2: y, stroke: C.grid, 'stroke-width': 1 }, grid); op(grid, 0.55);

  // ---------- zones ----------
  R(rc.rectangle(955, 110, 380, 900, { fill: C.mint, fillStyle: 'solid', stroke: 'none', roughness: 1.6, seed: 2 }));
  T(975, 150, 'stack', { size: 30, c: C.quiet, w: 700 });
  R(rc.rectangle(1395, 300, 460, 430, { fill: C.pink, fillStyle: 'solid', stroke: 'none', roughness: 1.6, seed: 3 }));
  T(1415, 340, 'heap', { size: 30, c: C.quiet, w: 700 });

  // ---------- code panel ----------
  R(rc.rectangle(90, 100, 780, 250, { stroke: C.ink, strokeWidth: 2, roughness: 0.6, seed: 4, fill: '#FBF9F4', fillStyle: 'solid' }));
  R(rc.line(90, 140, 870, 140, { stroke: C.quiet, roughness: 0.5, seed: 5 }));
  T(108, 130, 'cast.cpp', { size: 26, c: C.quiet, mono: 1 });
  const hlMove = el('rect', { x: 120 + 16 * CW - 4, y: 286, width: 12 * CW + 8, height: 38, fill: C.hlY, rx: 4 });
  T(120, 200, "std::string a(100, 'x');", { size: 30, mono: 1 });
  T(120, 250, 'std::string&& r = std::move(a);', { size: 30, mono: 1, c: C.quiet });
  const L3 = 'std::string b = std::move(a);';
  const l3 = T(120, 314, '', { size: 30, mono: 1, c: C.gate, w: 700 });
  const cur = el('rect', { x: 120, y: 290, width: 3, height: 32, fill: C.gate });

  // ---------- terminal ----------
  el('rect', { x: 90, y: 410, width: 780, height: 190, rx: 10, fill: C.term });
  [['#e06c5a', 0], ['#e0b04f', 1], ['#7cc28a', 2]].forEach(([c, i]) => el('circle', { cx: 116 + i * 22, cy: 434, r: 7, fill: c }));
  T(190, 444, './cast', { size: 26, c: C.termDim, mono: 1 });
  const TB = 'b.data() = 0x555e20ed12b0', TA = 'a.size() = 0';
  const tbox = el('rect', { x: 120 + 22 * CW - 4, y: 476, width: 3 * CW + 8, height: 38, rx: 5, fill: 'none', stroke: C.termGood, 'stroke-width': 3 });
  const tb = T(120, 504, '', { size: 30, mono: 1, c: C.termText });
  const ta = T(120, 556, '', { size: 30, mono: 1, c: C.termGood });

  // ---------- string objects ----------
  const SX = 1000, SW = 100, SG = 110, SH = 84, AY = 230, BY = 650;
  const slotC = (i, y) => ({ x: SX + i * SG + SW / 2, y: y + SH / 2 });
    function obj(name, y, seedBase) {
    const G = g();
    T(SX, y - 14, name, { size: 44, c: C.gate, w: 700 }, G);
    for (let i = 0; i < 3; i++) R(rc.rectangle(SX + i * SG, y, SW, SH, { stroke: C.gate, strokeWidth: 3, roughness: 0.9, seed: seedBase + i, fill: '#fbf7ff', fillStyle: 'solid' }), G);
    ['ptr', 'size', 'cap'].forEach((s, i) => T(SX + i * SG + SW / 2, y + SH + 34, s, { size: 28, c: C.quiet, a: 'middle' }, G));
    return G;
  }
  obj('a', AY, 20);
  const gB = obj('b', BY, 30);
  const hlSlots = [0, 1, 2].map(i => el('rect', { x: SX + i * SG - 4, y: BY - 4, width: SW + 8, height: SH + 8, rx: 6, fill: C.hlY, style: 'mix-blend-mode:multiply' }));
  const val = (i, y, s, c) => T(slotC(i, y).x, slotC(i, y).y + 11, s, { size: 30, mono: 1, c, a: 'middle', w: 700 });
  const bNull = [val(0, BY, 'null', C.quiet), val(1, BY, '0', C.quiet), val(2, BY, '0', C.quiet)];
  const aNull = [val(0, AY, 'null', C.quiet), val(1, AY, '0', C.quiet), val(2, AY, '0', C.quiet)];
  const ghost = g(); el('rect', { x: SX - 4, y: AY - 4, width: SW + 8, height: SH + 8, rx: 6, fill: 'none', stroke: C.mark, 'stroke-width': 3, 'stroke-dasharray': '10 8' }, ghost);
  T(slotC(0, AY).x, slotC(0, AY).y + 11, '…2b0', { size: 30, mono: 1, c: C.mark, a: 'middle', w: 700 }, ghost);
  T(SX + 60, AY - 34, "a's old address", { size: 32, c: C.mark, w: 700 }, ghost);
  // travelling values (start in a)
  const tok = [val(0, AY, '…2b0', C.gate), val(1, AY, '100', C.gate), val(2, AY, '100', C.gate)];
  const tag = g(); R(rc.rectangle(SX + 70, AY - 78, 236, 58, { fill: C.hlP, fillStyle: 'solid', stroke: C.mark, strokeWidth: 2, roughness: 1, seed: 40 }), tag);
  T(SX + 188, AY - 38, 'rvalue: take me', { size: 30, c: C.mark, a: 'middle', w: 700 }, tag);

  // ---------- heap buffer ----------
  const buf = g();
  R(rc.rectangle(1440, 470, 380, 80, { fill: C.beta, fillStyle: 'hachure', hachureGap: 9, fillWeight: 1.5, stroke: C.beta, strokeWidth: 3, roughness: 1, seed: 50 }), buf);
  T(1630, 522, 'x x x x x … x', { size: 34, c: C.ink, a: 'middle', w: 700 }, buf);
  T(1630, 600, '100 chars', { size: 30, c: C.quiet, a: 'middle' });
  const counter = T(1630, 680, 'chars copied: 0', { size: 36, c: C.value, a: 'middle', w: 700 });

  // ---------- arrow (redrawn each frame) and links ----------
  const arrowG = g(); const head = el('path', { d: 'M1418,498 L1440,510 L1418,522', fill: 'none', stroke: C.gate, 'stroke-width': 4, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' });
  const link = el('path', { fill: 'none', stroke: C.termGood, 'stroke-width': 3, 'stroke-dasharray': '12 9' });
  const replay = el('path', { fill: 'none', stroke: C.mark, 'stroke-width': 6, 'stroke-linecap': 'round' });
  const replayDot = el('circle', { r: 12, fill: C.mark });

  // ---------- words on the left ----------
  const theftHl = el('rect', { x: 100, y: 712, width: 10, height: 66, fill: C.hlP, rx: 6 });
  const theft = T(112, 762, 'a move is a theft', { size: 78, font: 'NewsreaderI', italic: 1 });
  const valid = g(); T(SX, AY + SH + 82, 'empty, but valid', { size: 34, c: C.value, w: 700 }, valid);
  R(rc.linearPath([[SX + 262, AY + SH + 66], [SX + 276, AY + SH + 80], [SX + 304, AY + SH + 48]], { stroke: C.value, strokeWidth: 4, roughness: 0.6, seed: 60 }), valid);
  const note1 = T(SX, BY + SH + 100, 'only the handle moves', { size: 32, c: C.mark, w: 700 });
  const note2 = T(SX, BY + SH + 148, "like vector's 24-byte handle", { size: 30, c: C.quiet });

  // ---------- particles ----------
  Proton.USE_CLOCK = false;
  const proton = new Proton(), em = new Proton.Emitter();
  em.rate = new Proton.Rate(new Proton.Span(46, 54), 0.1);
  em.addInitialize(new Proton.Mass(1)); em.addInitialize(new Proton.Radius(4, 9)); em.addInitialize(new Proton.Life(0.5, 1.0));
  em.addInitialize(new Proton.Velocity(new Proton.Span(2, 4.5), new Proton.Span(0, 360), 'polar'));
  em.addBehaviour(new Proton.Alpha(0.9, 0)); em.addBehaviour(new Proton.Scale(1, 0.2)); em.addBehaviour(new Proton.Color([C.gate, C.beta, C.mark]));
  em.p.x = slotC(0, BY).x; em.p.y = slotC(0, BY).y; proton.addEmitter(em);
  proton.addRenderer(new Proton.CanvasRenderer(document.getElementById('fx')));
  let pClock = 0, burstAt = 8.72, burst = false;

  // ---------- the timeline: one state object, eased by Anime.js ----------
  const S = { l3: 0, cur: 0, bIn: 0, hl: 0, tag: 0, p0: 0, p1: 0, p2: 0, aNull: 0, bNullOut: 0, tb: 0, tbox: 0, link: 0, ghost: 0, ta: 0, pulse: 0, theft: 0, theftHl: 0, replay: 0, replayOut: 0, valid: 0, buf: 0, counter: 0, h0: 0, h1: 0, h2: 0, n1: 0, n2: 0 };
  const tl = anime.createTimeline({ autoplay: false, defaults: { ease: 'outCubic' } });
  const ev = [];
  const at = (t, props, dur, ease, id) => { tl.add(S, Object.assign({ duration: dur * 1000 }, ease ? { ease } : {}, props), t * 1000); if (id) ev.push({ id, t }); };
  ev.push({ id: 'ctx', t: 0 });
  at(1.62, { cur: [0, 1] }, 0.05, 'linear');
  at(1.62, { l3: [0, L3.length] }, 0.95, 'linear', 'line');
  at(2.9, { cur: [1, 0] }, 0.2, 'linear');
  at(3.42, { bIn: [0, 1] }, 0.6, 'outBack(1.6)', 'b_appears');
  at(5.14, { hl: [0, 1] }, 0.45, 'outQuad', 'move_hl');
  at(5.36, { tag: [0, 1] }, 0.45, 'outBack(2)');
  at(7.82, { tag: [1, 0] }, 0.25, 'linear');
  at(7.90, { p0: [0, 1] }, 0.85, 'inOutCubic', 'steal');
  at(8.02, { p1: [0, 1] }, 0.8, 'inOutCubic');
  at(8.14, { p2: [0, 1] }, 0.8, 'inOutCubic');
  at(8.55, { bNullOut: [0, 1] }, 0.2, 'linear');
  at(8.75, { aNull: [0, 1] }, 0.45, 'linear');
  at(9.86, { tb: [0, TB.length] }, 0.75, 'linear', 'term_b');
  at(11.02, { tbox: [0, 1] }, 0.3, 'outBack(2)');
  at(11.10, { link: [0, 1] }, 0.6, 'inOutQuad');
  at(12.52, { ghost: [0, 1] }, 0.45, 'outQuad', 'same_addr');
  at(15.0, { ghost: [1, 0], link: [1, 0] }, 0.5, 'linear');
  at(15.98, { ta: [0, TA.length] }, 0.36, 'linear', 'a_zero');
  at(16.38, { pulse: [0, 1] }, 0.6, 'linear');
  at(19.14, { theft: [0, 1] }, 0.55, 'outBack(1.4)', 'theft');
  at(19.25, { theftHl: [0, 1] }, 0.5, 'inOutQuad');
  at(20.80, { replay: [0, 1] }, 0.9, 'inOutCubic', 'replay');
  at(22.3, { replayOut: [0, 1] }, 0.5, 'linear');
  at(24.20, { valid: [0, 1] }, 0.5, 'outBack(1.6)', 'valid');
  at(26.18, { buf: [0, 1] }, 0.7, 'linear', 'no_copy');
  at(26.35, { counter: [0, 1] }, 0.45, 'outBack(1.8)');
  at(28.56, { h0: [0, 1] }, 0.3, 'outQuad', 'handle');
  at(28.90, { h1: [0, 1] }, 0.3, 'outQuad');
  at(29.24, { h2: [0, 1] }, 0.3, 'outQuad');
  at(29.38, { n1: [0, 1] }, 0.45, 'outQuad');
  at(30.92, { n2: [0, 1] }, 0.45, 'outQuad');
  ev.push({ id: 'end', t: 33.0 });
  at(33.312, { cur: 0 }, 0.001, 'linear');

  // flight paths for the three travelling values (bulge left between the objects)
  const fly = i => { const a = slotC(i, AY), b = slotC(i, BY); return [a, { x: a.x - 190, y: (a.y + b.y) / 2 }, b]; };
  const linkPts = (() => { const p0 = { x: 120 + 23.5 * 18.1, y: 514 }, c = { x: 760, y: 760 }, p1 = { x: SX - 6, y: slotC(0, BY).y }; return Array.from({ length: 41 }, (_, k) => q(p0, c, p1, k / 40)); })();

  function render() {
    // code line 3 typing
    l3.textContent = L3.slice(0, Math.round(S.l3)); cur.setAttribute('x', 120 + Math.round(S.l3) * CW + 2); op(cur, S.cur);
    hlMove.setAttribute('width', hlW * S.hl); op(hlMove, S.hl ? 0.9 : 0);
    // b appears
    const s = 0.6 + 0.4 * S.bIn, ox = SX + 160, oy = BY + 42; gB.setAttribute('transform', `translate(${ox},${oy}) scale(${s}) translate(${-ox},${-oy})`); op(gB, S.bIn);
    bNull.forEach(e => op(e, S.bIn * (1 - S.bNullOut)));
    op(tag, S.tag); tag.setAttribute('transform', `translate(0,${(1 - S.tag) * 14})`);
    // the steal
    const P = [S.p0, S.p1, S.p2], pos = P.map((p, i) => q(...fly(i).slice(0, 2), fly(i)[2], p));
    tok.forEach((e, i) => { e.setAttribute('x', pos[i].x); e.setAttribute('y', pos[i].y + 11); const lift = Math.sin(Math.PI * P[i]); e.setAttribute('font-size', 30 + 10 * lift); });
    aNull.forEach((e, i) => op(e, S.aNull * (i ? 1 : 1 - S.ghost)));
    // arrow follows the ptr value
    const tail = { x: pos[0].x, y: pos[0].y + lerp(SH / 2, -SH / 2, S.p0) }, dy = lerp(150, -110, S.p0);
    arrowG.replaceChildren(rc.path(`M${tail.x},${tail.y} C${tail.x},${tail.y + dy} 1300,510 1436,510`, { stroke: C.gate, strokeWidth: 4, roughness: 0.7, seed: 9 }));
    arrowG.appendChild(el('circle', { cx: tail.x, cy: tail.y, r: 7, fill: C.gate }, arrowG));
    // terminal
    tb.textContent = TB.slice(0, Math.round(S.tb)); ta.textContent = TA.slice(0, Math.round(S.ta));
    op(tbox, S.tbox);
    const n = Math.round(S.link * (linkPts.length - 1)); link.setAttribute('d', n > 0 ? poly(linkPts.slice(0, n + 1)) : ''); op(link, S.link > 0 ? 1 : 0);
    op(ghost, S.ghost * 0.9);
    // size 0 pulse on a.size
    const pk = Math.sin(Math.PI * S.pulse); aNull[1].setAttribute('font-size', 30 + 16 * pk); aNull[1].setAttribute('fill', pk > 0.05 ? C.error : C.quiet);
    // theft title
    op(theft, S.theft); theft.setAttribute('transform', `translate(0,${(1 - S.theft) * 40})`);
    theftHl.setAttribute('width', 24 + (theftW + 4) * S.theftHl); op(theftHl, S.theftHl ? 1 : 0);
    // replay of the path
    const fp = fly(0), m = Math.round(S.replay * 40), rp = Array.from({ length: m + 1 }, (_, k) => q(fp[0], fp[1], fp[2], k / 40));
    replay.setAttribute('d', m > 0 ? poly(rp) : ''); op(replay, (S.replay > 0 ? 0.85 : 0) * (1 - S.replayOut));
    const hd = rp[rp.length - 1] || fp[0]; replayDot.setAttribute('cx', hd.x); replayDot.setAttribute('cy', hd.y); op(replayDot, (S.replay > 0 && S.replay < 1 ? 1 : 0));
    op(valid, S.valid); valid.setAttribute('transform', `translate(0,${(1 - S.valid) * 16})`);
    const bp = 1 + 0.07 * Math.sin(Math.PI * S.buf); buf.setAttribute('transform', `translate(1630,510) scale(${bp}) translate(-1630,-510)`);
    op(counter, S.counter); counter.setAttribute('transform', `translate(0,${(1 - S.counter) * -20})`);
    [S.h0, S.h1, S.h2].forEach((h, i) => { op(hlSlots[i], h * 0.85); });
    op(note1, S.n1); op(note2, S.n2);
  }
  let theftW = 600, hlW = 12 * 18 + 8;
  window.SCN = {
    events: ev, duration: 33.312,
    ready: async () => { await document.fonts.load('40px Kalam'); await document.fonts.load('700 40px Kalam'); await document.fonts.load('italic 40px NewsreaderI'); await document.fonts.ready; theftW = theft.getComputedTextLength(); const m = T(0, -50, 'xxxxxxxxxx', { size: 30, mono: 1 }); CW = m.getComputedTextLength() / 10; m.remove(); tbox.setAttribute('x', 120 + 22 * CW - 4); tbox.setAttribute('width', 3 * CW + 8); hlMove.setAttribute('x', 120 + 16 * CW - 4); hlW = 12 * CW + 8; return CW; },
    setTime: (t) => {
      tl.seek(t * 1000); render();
      // particles step forward only (render is sequential)
      while (pClock + 1 / 60 <= t) { pClock += 1 / 60; if (!burst && pClock >= burstAt) { burst = true; em.emit('once'); } proton.update(); }
    }
  };
})();
