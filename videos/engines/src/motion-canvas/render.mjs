// Headless render driver for the Motion Canvas editor.
//   node render.mjs            (from this directory)
// 1. starts `vite` (the Motion Canvas editor) unless one already answers on :9000
// 2. opens the editor in headless Chromium (Playwright), waits for the fonts
// 3. checks the Rendering settings (1920x1080, 30 fps, scale 1, image sequence/png)
// 4. clicks RENDER, waits until every frame is written, collects MCEVENT logs
// 5. encodes ../picture.mp4 with ffmpeg and writes ../events.json
import {spawn, execFileSync} from 'node:child_process';
import {createRequire} from 'node:module';
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

const require = createRequire(import.meta.url);
const {chromium} = require('playwright');
const here = path.dirname(fileURLToPath(import.meta.url));
const outDir = path.resolve(here, '..');
const framesDir = path.join(outDir, 'frames', 'project');
const URL = 'http://localhost:9000/';
const DURATION = JSON.parse(fs.readFileSync(path.join(here, 'words.json'), 'utf8')).duration;
const EVENT_IDS = ['ctx', 'line', 'b_appears', 'move_hl', 'steal', 'term_b', 'same_addr',
  'a_zero', 'theft', 'replay', 'valid', 'no_copy', 'handle', 'end'];
const log = (...a) => console.log(`[render ${((Date.now() - t0) / 1000).toFixed(1)}s]`, ...a);
const t0 = Date.now();

async function up() {
  try { return (await fetch(URL)).ok; } catch { return false; }
}

let vite = null;
if (!(await up())) {
  log('starting vite');
  vite = spawn('npx', ['vite'], {cwd: here, stdio: ['ignore', 'pipe', 'pipe'], detached: true});
  vite.stderr.on('data', d => process.stderr.write(d));
  for (let i = 0; i < 120 && !(await up()); i++) await new Promise(r => setTimeout(r, 500));
  if (!(await up())) throw new Error('vite did not start');
}
const stopVite = () => { if (vite) try { process.kill(-vite.pid); } catch {} };
process.on('exit', stopVite);

fs.rmSync(path.join(outDir, 'frames'), {recursive: true, force: true});

const browser = await chromium.launch();
const page = await browser.newPage({viewport: {width: 1600, height: 1000}});
let rendering = false;
const events = {};
const errors = [];
page.on('console', m => {
  const t = m.text();
  const ev = t.match(/^MCEVENT (\S+) ([\d.]+)/);
  if (ev && rendering && !(ev[1] in events)) events[ev[1]] = +ev[2];
  else if (m.type() === 'error' && !/ERR_CERT|Failed to load resource/.test(t)) errors.push(t);
});
page.on('pageerror', e => { if (!/Failed to fetch/.test(e.message)) errors.push(e.message); });

try {
  await page.goto(URL);
  // fonts: project.ts awaits loadFonts() before the project exists, this just verifies it
  await page.waitForFunction(() => window.__fontsReady, null, {timeout: 60000});
  const fonts = await page.evaluate(() => window.__fontsReady);
  log('fonts', fonts.join(', '));
  if (fonts.some(f => !f.endsWith('loaded'))) throw new Error('font failed to load');
  // the "Video Settings" pane is open by default; its tab button toggles it, so only
  // click it when the Render button is not there
  const renderBtn = page.locator('button#render');
  await page.locator('button[title="Video Settings"]').waitFor({timeout: 60000});
  if (!(await renderBtn.isVisible().catch(() => false)))
    await page.locator('button[title="Video Settings"]').click();
  await renderBtn.waitFor({timeout: 30000});
  // force the rendering options (project.meta holds the same values); the last row with a
  // given label belongs to the Rendering section (Preview has its own frame rate/scale)
  const row = label => page.locator(`label:text-is("${label}")`).last().locator('xpath=..');
  const setSel = async (label, nth, value) =>
    row(label).locator('select').nth(nth).selectOption({label: value});
  await setSel('frame rate', 0, '30 FPS');
  await setSel('scale', 0, '1.0x (Full)');
  await setSel('exporter', 0, 'Image sequence');
  await setSel('file type', 0, 'png');
  const settings = await page.evaluate(() => {
    const out = {};
    document.querySelectorAll('label').forEach(l => {
      const row = l.parentElement;
      const v = row.querySelector('select')?.selectedOptions?.[0]?.textContent
        ?? [...row.querySelectorAll('input')].map(i => i.value).join('x');
      out[l.textContent.trim()] = (out[l.textContent.trim()] ? out[l.textContent.trim()] + ' | ' : '') + v;
    });
    return out;
  });
  log('settings', JSON.stringify(settings));
  if (!/30/.test(settings['frame rate'] ?? '') || !/1920x1080/.test(settings['resolution'] ?? ''))
    throw new Error('unexpected render settings: ' + JSON.stringify(settings));

  rendering = true;
  const tr = Date.now();
  await renderBtn.click();
  log('render clicked');
  // while rendering, the #render button's label changes (to "Abort"); wait for it to
  // change and then to read "Render" again
  const label = () => renderBtn.textContent().then(t => t.trim()).catch(() => '');
  for (let i = 0; i < 100 && (await label()) === 'Render'; i++) await new Promise(r => setTimeout(r, 100));
  log(`button now reads "${await label()}"`);
  let last = -1;
  while ((await label()) !== 'Render') {
    const n = fs.existsSync(framesDir) ? fs.readdirSync(framesDir).length : 0;
    if (Math.floor(n / 100) !== Math.floor(last / 100)) log(`frames written: ${n}`);
    last = n;
    await new Promise(r => setTimeout(r, 1000));
  }
  rendering = false;
  // the exporter writes asynchronously through the vite server: let the last files land
  let n = 0;
  for (let i = 0; i < 30; i++) {
    const m = fs.readdirSync(framesDir).length;
    if (m === n && m > 0) break;
    n = m; await new Promise(r => setTimeout(r, 500));
  }
  log(`render finished: ${n} frames in ${((Date.now() - tr) / 1000).toFixed(1)}s`);
  if (errors.length) log('page errors:', errors.join('\n'));
} finally {
  await browser.close();
  stopVite();
}

// events.json (taken from ev() calls in scenes/cast.tsx during the render pass)
const missing = EVENT_IDS.filter(id => !(id in events));
if (missing.length) throw new Error('missing events: ' + missing.join(','));
fs.writeFileSync(path.join(outDir, 'events.json'),
  JSON.stringify(EVENT_IDS.map(id => ({id, t: +events[id].toFixed(3)})), null, 2) + '\n');
log('events', JSON.stringify(events));

// encode: hold the last frame, cut at exactly DURATION
const frames = fs.readdirSync(framesDir).filter(f => f.endsWith('.png')).sort();
const pattern = path.join(framesDir, `%0${path.parse(frames[0]).name.length}d.png`);
execFileSync('ffmpeg', ['-y', '-v', 'error', '-framerate', '30', '-i', pattern,
  '-vf', 'tpad=stop_mode=clone:stop_duration=2', '-t', String(DURATION), '-an',
  '-c:v', 'libx264', '-preset', 'slow', '-crf', '16', '-pix_fmt', 'yuv420p', '-r', '30',
  '-movflags', '+faststart', path.join(outDir, 'picture.mp4')], {stdio: 'inherit'});
log('wrote', path.join(outDir, 'picture.mp4'), `total ${((Date.now() - t0) / 1000).toFixed(1)}s`);
process.exit(0);
