// node render.js STUDIO_DIR SESSION_DIR FRAMES_DIR SHARD NSHARDS [fps]
// Renders one shard of the picture. A frame is drawn only when the picture actually changed: the page reports a
// signature of everything on screen, and an unchanged signature reuses the previous frame (a hard link, no work).
// Extra marks the session asks for (picture/points: an underline under a word the voice is saying) are added
// on top of the scene, in the scene's own pen.
const { chromium } = require('playwright'); const fs = require('fs'); const path = require('path');
(async () => {
  const [studio, dir, fd, shard, nsh] = [path.resolve(process.argv[2]), path.resolve(process.argv[3]), path.resolve(process.argv[4]), +process.argv[5], +process.argv[6]]; const fps = +(process.argv[7] || 30);
  const rd = f => fs.existsSync(path.join(dir, f)) ? JSON.parse(fs.readFileSync(path.join(dir, f))) : undefined;
  const ses = rd('session.json'); const src = path.join(dir, 'picture-src');
  const rs = f => fs.existsSync(path.join(src, f)) ? JSON.parse(fs.readFileSync(path.join(src, f))) : undefined;
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  await p.goto('file://' + path.join(studio, 'page.html') + '?scene=' + encodeURIComponent('file://' + path.join(src, 'scene.js')));
  await p.evaluate(async () => { for (const f of ['40px Kalam', '700 40px Kalam', '800 40px Inter', '40px PermanentMarker', '40px CaveatBrush', '40px Shrikhand', '40px Bungee', '40px RubikMonoOne', 'italic 40px NewsreaderI', '40px PatrickHand']) await document.fonts.load(f); });
  const total = await p.evaluate(([t, pl, pts]) => {
    const orig = window.SCENE; let acc = 0; const B = t.map(x => { const o = { start: acc, dur: x.dur }; acc += x.dur; return o; });
    const bf = tt => { let i = 0; for (let j = 0; j < B.length; j++) if (B[j].start <= tt) i = j; return [i, (tt - B[i].start) / B[i].dur]; };
    window.SCENE = () => { orig(); for (const q of pts) { const [bi, fr] = bf(q.t), [b2, f2] = bf(q.t + q.hold);
      K.scene.push({ b: bi, f: fr, d: q.d, fn: line(q.x1, q.y, q.x2, q.y, q.role || 'accent', q.sw || 4), region: q.region, kfade: [[b2, f2, 0, 0.5]] }); } };
    return K.build(t, pl); }, [rs('timing.json'), { camera: rs('camera.json'), look: rs('look.json') }, (ses.picture && ses.picture.points) || []]);
  await p.evaluate(w => { if (!w) return; const f = t => { const x = w.x, y = w.y; if (t <= x[0]) return t; let lo = 0, hi = x.length - 1; if (t >= x[hi]) return t; while (hi - lo > 1) { const m = (lo + hi) >> 1; if (x[m] <= t) lo = m; else hi = m; } return y[lo] + (y[hi] - y[lo]) * (t - x[lo]) / (x[hi] - x[lo]); };
    for (const e of K.els) { e.t0 = f(e.t0); if (e.kfade) e.kfade.forEach(k => k.t = f(k.t)); if (e.anim) e.anim.keys.forEach(k => k.t = f(k.t)); } K.camKeys.forEach(k => k.t = f(k.t)); K.spots.forEach(s => s.t = f(s.t)); }, rs('warp.json'));
  await p.evaluate(rt => { for (const [id, t] of Object.entries(rt)) K.els[+id].t0 = t; }, (ses.picture && ses.picture.retime) || {});
  await p.evaluate(() => { window.SIG = () => { let s = document.getElementById('cam').getAttribute('transform'); for (const e of K.els) { s += '|' + (e.node.style.opacity || 1) + (e.node.getAttribute('transform') || '');
      if (e.paths && e.paths.length) s += e.paths[0][0].style.strokeDashoffset; if (e.fills && e.fills.length) s += e.fills[0].style.opacity; if (e.clip) s += e.clip.getAttribute('width'); }
      let h = 0; for (let i = 0; i < s.length; i++) h = (Math.imul(h, 31) + s.charCodeAt(i)) | 0; return h + ':' + s.length; }; });
  const n = Math.ceil(total * fps), a = Math.floor(n * shard / nsh), z = Math.floor(n * (shard + 1) / nsh); fs.mkdirSync(fd, { recursive: true });
  let prev = null, prevFile = null, drawn = 0;
  for (let i = a; i < z; i++) { const f = path.join(fd, `f${String(i).padStart(6, '0')}.jpg`);
    const sig = await p.evaluate(t => { K.setTime(t); return SIG(); }, i / fps);
    if (sig === prev) fs.linkSync(prevFile, f); else { await p.screenshot({ path: f, type: 'jpeg', quality: 92 }); prev = sig; prevFile = f; drawn++; } }
  console.log(JSON.stringify({ shard, frames: z - a, drawn, total })); await b.close();
})();
