// node export.js STUDIO_DIR SESSION_DIR  -> SESSION_DIR/picture.json   (reads SESSION_DIR/picture-src)
// The picture describes itself to the rest of the session: every drawn element with its time, kind, text,
// and where it sits on screen when it appears. Sound agents place and pan from this, never from guesses.
const { chromium } = require('playwright'); const fs = require('fs'); const path = require('path');
(async () => {
  const studio = path.resolve(process.argv[2]), out = path.resolve(process.argv[3]), dir = path.join(out, 'picture-src');
  const rd = f => fs.existsSync(path.join(dir, f)) ? JSON.parse(fs.readFileSync(path.join(dir, f))) : undefined;
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  await p.goto('file://' + path.join(studio, 'page.html') + '?scene=' + encodeURIComponent('file://' + path.join(dir, 'scene.js')));
  await p.evaluate(async () => { for (const f of ['40px Kalam', '700 40px Kalam', '800 40px Inter', '40px PermanentMarker', '40px CaveatBrush', '40px Shrikhand', '40px Bungee', '40px RubikMonoOne', 'italic 40px NewsreaderI', '40px PatrickHand']) await document.fonts.load(f); });
  const total = await p.evaluate(([t, pl]) => K.build(t, pl), [rd('timing.json'), { camera: rd('camera.json'), look: rd('look.json') }]);
  await p.evaluate(w => { if (!w) return; const f = t => { const x = w.x, y = w.y; if (t <= x[0]) return t; let lo = 0, hi = x.length - 1; if (t >= x[hi]) return t; while (hi - lo > 1) { const m = (lo + hi) >> 1; if (x[m] <= t) lo = m; else hi = m; } return y[lo] + (y[hi] - y[lo]) * (t - x[lo]) / (x[hi] - x[lo]); };
    for (const e of K.els) { e.t0 = f(e.t0); if (e.kfade) e.kfade.forEach(k => k.t = f(k.t)); if (e.anim) e.anim.keys.forEach(k => k.t = f(k.t)); } K.camKeys.forEach(k => k.t = f(k.t)); K.spots.forEach(s => s.t = f(s.t)); }, rd('warp.json'));
  const res = await p.evaluate(() => {
    const els = K.els.map((e, i) => ({ i, e })).sort((a, c) => a.e.t0 - c.e.t0), res = [];
    for (const { i, e } of els) {
      K.setTime(e.t0 + e.d + 0.01); const r = e.node.getBoundingClientRect(); const wb = e.node.getBBox(); const gone = (e.kfade || []).find(k => k.o < 0.35);
      res.push({ id: i, t: +e.t0.toFixed(3), d: +e.d.toFixed(3), kind: e.kind, tag: e.sfx || null, beat: K.beats[e.beat] ? K.beats[e.beat].id : e.beat, region: e.region || null,
        text: e.kind === 'text' ? e.node.textContent.slice(0, 60) : null, arrow: !!e.arrow,
        x: +((r.left + r.right) / 2 / 1920).toFixed(3), y: +((r.top + r.bottom) / 2 / 1080).toFixed(3), w: +((r.right - r.left) / 1920).toFixed(3), h: +((r.bottom - r.top) / 1080).toFixed(3),
        on: r.right > 0 && r.left < 1920 && r.bottom > 0 && r.top < 1080, moves: !!e.anim, fades: !!e.kfade,
        world: [+wb.x.toFixed(1), +wb.y.toFixed(1), +wb.width.toFixed(1), +wb.height.toFixed(1)], gone: gone ? +gone.t.toFixed(3) : null, size: e.kind === 'text' ? +(e.node.getAttribute('font-size') || 0) : null });
    }
    return { els: res, cam: K.camKeys.map(k => ({ t: +k.t.toFixed(3), move: k.move, x: k.x, y: k.y, z: k.z })), spots: K.spots.map(s => ({ t: +s.t.toFixed(3), d: s.d, focus: s.focus || [] })),
      beats: K.beats.map(x => ({ id: x.id, start: +x.start.toFixed(3), dur: x.dur })) };
  });
  res.total = total; res.misses = await p.evaluate(() => window.MISSES || []); fs.writeFileSync(path.join(out, 'picture.json'), JSON.stringify(res));
  console.log(JSON.stringify({ total, els: res.els.length, cam: res.cam.length, on: res.els.filter(e => e.on).length, misses: res.misses }));
  await b.close();
})();
