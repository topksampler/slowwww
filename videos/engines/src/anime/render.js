// node render.js [outdir] [--stills t1,t2,...]   renders page.html frame by frame (seeked, deterministic)
const { chromium } = require('playwright'); const { spawn } = require('child_process'); const fs = require('fs'); const path = require('path');
(async () => {
  const out = path.resolve(process.argv[2] || '..'); const si = process.argv.indexOf('--stills');
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  const errs = []; p.on('pageerror', e => errs.push(String(e))); p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
  await p.goto('file://' + path.join(__dirname, 'page.html')); await p.evaluate(() => SCN.ready());
  if (errs.length) { console.error(errs); process.exit(1); }
  fs.writeFileSync(path.join(out, 'events.json'), JSON.stringify(await p.evaluate(() => SCN.events), null, 1));
  const fps = 30, dur = await p.evaluate(() => SCN.duration), n = Math.round(dur * fps);
  const stills = si > 0 ? process.argv[si + 1].split(',').map(Number) : null;
  if (stills) { fs.mkdirSync(path.join(out, 'stills'), { recursive: true }); let k = 0; for (let i = 0; i < n && k < stills.length; i++) { await p.evaluate(t => SCN.setTime(t), i / fps); if (i / fps >= stills[k] - 1e-6) { await p.screenshot({ path: path.join(out, 'stills', `t${stills[k].toFixed(2)}.png`) }); k++; } } await b.close(); return; }
  const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', '30', '-c:v', 'png', '-i', '-', '-c:v', 'libx264', '-crf', '17', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-r', '30', '-an', path.join(out, 'picture.mp4')], { stdio: ['pipe', 'inherit', 'inherit'] });
  const t0 = Date.now();
  for (let i = 0; i < n; i++) { await p.evaluate(t => SCN.setTime(t), i / fps); const buf = await p.screenshot({ type: 'png' }); if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r)); }
  ff.stdin.end(); await new Promise(r => ff.on('close', r)); await b.close();
  console.log(JSON.stringify({ frames: n, seconds: (Date.now() - t0) / 1000, errors: errs }));
})();
