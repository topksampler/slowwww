#!/usr/bin/env python3
"""Gate for one engine's version of the scene.
usage: check.py ENGINE_DIR [--prove]
- muxes /tmp/w/voice.wav (loudnorm -16 LUFS) onto ENGINE_DIR/picture.mp4 -> ENGINE_DIR/final.mp4
- picture: size, fps, duration, no black frames, longest frozen span
- sync: every storyboard event must START moving on its word: measured motion onset in
  [anchor - 0.15, anchor + 0.6] s (frame-difference energy, 1/10 scale), and the engine's own
  claimed time in the same window
- sound: loudness, true peak, A/V duration match, Whisper transcript of final.mp4 vs the script
--prove: first plants a 1.0 s early shift in the motion series and requires the sync check to FAIL.
"""
import json, subprocess, sys, os, re
import numpy as np

W = '/tmp/w'
ANCH = {'line': 1.62, 'b_appears': 3.42, 'move_hl': 5.14, 'steal': 7.90, 'term_b': 9.86, 'same_addr': 12.52,
        'a_zero': 16.10, 'theft': 19.14, 'replay': 20.80, 'valid': 24.20, 'no_copy': 26.18, 'handle': 28.56}
EARLY, LATE = 0.15, 0.6
DUR = 33.312

def sh(cmd, **k): return subprocess.run(cmd, capture_output=True, text=True, **k)

def probe(path):
    r = json.loads(sh(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', path]).stdout)
    return r

def motion(path):
    w, h = 192, 108
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-vf', f'scale={w}:{h},format=gray', '-f', 'rawvideo', '-'], capture_output=True).stdout
    f = np.frombuffer(raw, np.uint8).reshape(-1, h, w).astype(np.float32)
    ad = np.zeros_like(f); ad[1:] = np.abs(np.diff(f, axis=0))
    d = ad.mean(axis=(1, 2))
    cells = ad.reshape(len(f), 9, 12, 16, 12).mean(axis=(2, 4))  # 9 x 16 grid of 12 px cells
    return f, d, cells

def onset(cells, a, fps=30):
    """first frame (from a-0.6 s) where some screen cell that was quiet just before starts changing.
    Local, so motion elsewhere on screen (an earlier event finishing) does not hide or fake an onset."""
    b0, b1 = max(1, int((a - 0.6) * fps)), max(2, int((a - 0.3) * fps))
    base = cells[b0:b1].max(axis=0)
    thr = np.maximum(1.0, 3 * base)
    busy = bool((base > 1.0).any())
    for i in range(max(1, int((a - 0.3) * fps)), min(len(cells) - 1, int((a + 1.2) * fps))):
        if (cells[i] > thr).any():
            return i / fps, busy
    return None, busy

def sync(cells, ev):
    rows = []
    claimed = {e['id']: e['t'] for e in ev}
    for k, a in ANCH.items():
        o, busy = onset(cells, a)
        c = claimed.get(k)
        ok = o is not None and (a - EARLY - 1e-6) <= o <= a + LATE and c is not None and (a - EARLY - 1e-6) <= c <= a + LATE
        rows.append({'id': k, 'anchor': a, 'claimed': c, 'measured': o, 'busy_before': bool(busy), 'ok': bool(ok)})
    return rows

def main():
    d0 = os.path.abspath(sys.argv[1]); name = os.path.basename(d0)
    pic, fin = f'{d0}/picture.mp4', f'{d0}/final.mp4'
    out = {'engine': name, 'checks': []}
    def chk(n, ok, info): out['checks'].append({'check': n, 'ok': bool(ok), 'info': info})
    p = probe(pic); v = [s for s in p['streams'] if s['codec_type'] == 'video'][0]
    dur = float(p['format']['duration'])
    chk('size 1920x1080', (v['width'], v['height']) == (1920, 1080), f"{v['width']}x{v['height']}")
    chk('30 fps', v['r_frame_rate'] == '30/1', v['r_frame_rate'])
    chk('duration 33.312 +-0.05', abs(dur - DUR) <= 0.05, round(dur, 3))
    chk('picture has no audio', not any(s['codec_type'] == 'audio' for s in p['streams']), '')
    frames, d, cells = motion(pic)
    means = frames.mean(axis=(1, 2))
    chk('no black or blank frames', means.min() > 40 and frames.std(axis=(1, 2)).min() > 3, f'min mean {means.min():.0f}')
    still = d < 0.02; best = run = 0
    for s in still: run = run + 1 if s else 0; best = max(best, run)
    chk('longest frozen span <= 6 s (explainer holds are fine, dead air is not)', best / 30 <= 6, f'{best/30:.1f} s')
    ev = json.load(open(f'{d0}/events.json')) if os.path.exists(f'{d0}/events.json') else None
    if ev is None: chk('sync (skipped: reference clip, no event list)', True, 'n/a')
    if ev is not None and '--prove' in sys.argv:
        shifted = np.concatenate([cells[30:], np.zeros_like(cells[:30])])  # picture 1.0 s early
        bad = sum(not r['ok'] for r in sync(shifted, [{'id': e['id'], 't': e['t'] - 1.0} for e in ev]))
        chk('detector proof: a planted 1 s early shift is caught', bad >= len(ANCH) - 1, f'{bad}/{len(ANCH)} flagged')
    rows = sync(cells, ev) if ev is not None else []
    for r in rows:
        chk(f"sync {r['id']}", r['ok'], f"word {r['anchor']:.2f}  claimed {r['claimed']}  measured {r['measured'] if r['measured'] is None else round(r['measured'], 2)}{'  (other motion already running)' if r['busy_before'] else ''}")
    # mux + sound
    sh(['ffmpeg', '-v', 'error', '-y', '-i', pic, '-i', f'{W}/voice.wav', '-filter_complex', '[1:a]loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000[a]', '-map', '0:v', '-map', '[a]', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-t', str(DUR), fin])
    f = probe(fin); a = [s for s in f['streams'] if s['codec_type'] == 'audio'][0]; vv = [s for s in f['streams'] if s['codec_type'] == 'video'][0]
    chk('A/V lengths match (<= 0.05 s)', abs(float(a['duration']) - float(vv['duration'])) <= 0.05, f"a {float(a['duration']):.3f} v {float(vv['duration']):.3f}")
    chk('audio starts with picture', abs(float(a.get('start_time', 0)) - float(vv.get('start_time', 0))) <= 0.03, f"{a.get('start_time')} vs {vv.get('start_time')}")
    ln = sh(['ffmpeg', '-v', 'info', '-i', fin, '-af', 'ebur128=peak=true', '-f', 'null', '-'], ).stderr
    I = float(re.findall(r'I:\s+(-?[\d.]+) LUFS', ln)[-1]); TP = float(re.findall(r'Peak:\s+(-?[\d.]+) dBFS', ln)[-1])
    chk('loudness -16 +-1 LUFS', abs(I + 16) <= 1, I); chk('true peak <= -1 dBTP', TP <= -1.0, TP)
    wr = json.loads(sh(['/tmp/w/wvenv/bin/python', '/tmp/w/whisper_check.py', fin], env=dict(os.environ, SSL_CERT_FILE='/root/.ccr/ca-bundle.crt')).stdout.strip().splitlines()[-1])
    chk('Whisper hears the script in the mix (WER <= 5%)', wr['wer'] <= 0.05, wr['wer'])
    chk('voice sits where the timings say (first/last word within 0.2 s)', abs(wr['first_word_offset']) <= 0.2 and abs(wr['last_word_offset']) <= 0.2, f"{wr['first_word_offset']} / {wr['last_word_offset']}")
    out['whisper'] = wr
    out['sync'] = rows
    json.dump(out, open(f'{d0}/gate.json', 'w'), indent=1)
    for c in out['checks']: print(('PASS ' if c['ok'] else 'FAIL ') + c['check'] + ('  ' + str(c['info']) if c['info'] != '' else ''))
    print('ALL PASS' if all(c['ok'] for c in out['checks']) else 'SOME FAILED')

main()
