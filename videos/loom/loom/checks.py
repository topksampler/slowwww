"""The gate. Nothing is shared until this passes. Every detector first proves itself on a planted fault:
a check that cannot catch the fault it exists for is reported as broken, not as passed.

  python3 -m loom.checks SESSION_DIR [--video FILE] [--listen]
"""
import sys, os, json, subprocess
import numpy as np, soundfile as sf
from scipy import signal
from .core import Session
from .field import Field
from . import dsp
SR = dsp.SR

# ---------------- detectors (each returns a number; smaller is better unless said) ----------------
def clicks(x):
    """Count of clicks: single-sample jumps far above what the surrounding 20 ms is doing."""
    m = dsp.mono(x).astype(np.float64); d2 = np.abs(np.diff(m, 2)); w = 960; n = len(d2) // w
    loc = d2[:n * w].reshape(n, w); med = np.median(loc, 1) + 1e-5; pk = loc.max(1); k = 0
    for h in np.where((pk > 25 * med) & (pk > 0.02))[0]:   # a click stands alone; a consonant is a burst of many such samples
        i = h * w + int(loc[h].argmax()); nb = np.concatenate([d2[max(0, i - 40):max(0, i - 3)], d2[i + 4:i + 41]])
        if len(nb) and pk[h] > 5 * nb.max(): k += 1
    return k
def low_share_db(x, f=60):
    """Energy below f Hz relative to the whole signal, dB."""
    fr, p = signal.welch(dsp.mono(x), SR, nperseg=16384); return float(10 * np.log10(p[fr < f].sum() / (p.sum() + 1e-30) + 1e-30))
def hiss_db(x, mask_t, mask, q=25):
    """Level of the 6-14 kHz band in the quiet windows (dBFS). Hiss is steady, so with instruments playing in the pauses the floor (a low percentile) is the hiss and the top is the music."""
    t, l = dsp.band_level(x, 6000, 14000); m = np.interp(t, mask_t, mask.astype(float)) > 0.5
    return float(np.percentile(l[m], q)) if m.sum() > 5 else -120.0
def side_db(x): return float(10 * np.log10((((x[:, 0] - x[:, 1]) ** 2).mean() + 1e-30) / (((x[:, 0] + x[:, 1]) ** 2).mean() + 1e-20)))
def dead_air(x, floor=-65.0):
    t, l = dsp.momentary(x); q = l < floor; best = cur = 0.0
    for v in q:
        cur = cur + 0.1 if v else 0.0; best = max(best, cur)
    return best

def unworded_voice(dialogue, words, level):
    """Seconds where the voice is clearly talking but no word is timed there. Near zero when timings match the audio."""
    t, l = dsp.momentary(dialogue, 0.2, 0.05); W = np.array([(w[0], w[1]) for w in words]); i = np.clip(np.searchsorted(W[:, 0], t, 'right') - 1, 0, len(W) - 1)
    bad = (l > level - 12) & ~((t >= W[i, 0] - 0.3) & (t <= W[i, 1] + 0.3)); tot = run = 0   # only sustained stretches (>= 0.2 s) count, not single frames at a word's edge
    for v in np.append(bad, False):
        if v: run += 1
        else: tot += run if run >= 4 else 0; run = 0
    return tot * 0.05

def self_test():
    """Plant each fault in a clean signal and make sure its detector fires."""
    r = np.random.default_rng(0); n = SR * 6; t = np.arange(n) / SR
    clean = dsp.stereo((0.1 * np.sin(2 * np.pi * 220 * t) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.7 * t))).astype(np.float32)); res = {}
    x = clean.copy(); x[SR * 3] += 0.3; res['clicks'] = clicks(clean) == 0 and clicks(x) >= 1
    x = clean + dsp.stereo((0.1 * np.sin(2 * np.pi * 40 * t)).astype(np.float32)); res['woofer'] = low_share_db(clean) < -40 and low_share_db(x) > -10
    h = signal.sosfilt(signal.butter(2, [6000, 14000], 'bp', fs=SR, output='sos'), r.standard_normal(n)) * 0.01; mt = np.arange(0, 6, 0.1); mk = np.ones(len(mt), bool)
    res['hiss'] = hiss_db(clean, mt, mk) < -80 and hiss_db(clean + dsp.stereo(h.astype(np.float32)), mt, mk) > -55
    res['loudness'] = abs(dsp.lufs(dsp.stereo((0.1 * np.sin(2 * np.pi * 1000 * t)).astype(np.float32))) + 20.0) < 0.1
    res['true_peak'] = abs(dsp.true_peak_db(dsp.stereo(np.sin(2 * np.pi * (SR / 4) * t + np.pi / 4).astype(np.float32) * 0.7071)) + 3.0) < 0.3   # the samples read -6 dB, the wave between them peaks at -3
    x = clean.copy(); x[SR * 2:SR * 5] = 0; res['dead_air'] = dead_air(clean) == 0 and dead_air(x) > 2.5
    x = clean.copy(); x[:, 1] *= -1; res['stereo'] = side_db(clean) < -60 and side_db(x) > 20
    return res

# ---------------- picture ----------------
def still_windows(pic, min_len=12.0):
    """Stretches where nothing on screen changes (no stroke, no camera move)."""
    busy = sorted([(e['t'], e['t'] + e['d']) for e in pic['els'] if e['on']] + [(c['t'], c['t'] + (c['move'] or 0)) for c in pic['cam']] + [(p['t'], p['t'] + p['d']) for p in pic.get('extra', [])])
    out, end = [], 0.0
    for a, b in busy:
        if a - end >= min_len: out.append([round(end, 2), round(a, 2)])
        end = max(end, b)
    if pic['total'] - end >= min_len: out.append([round(end, 2), round(pic['total'], 2)])
    return out

def video_probe(video, master, pic, n=24):
    """From the delivered file itself: length, audio offset against the master, and whether the picture really
    changes on the frames the timeline says it does."""
    out = {}; dur = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', video])); out['duration'] = dur
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', video, '-ac', '1', '-ar', '8000', '-f', 'f32le', '-'], capture_output=True).stdout; a = np.frombuffer(raw, np.float32)
    m = signal.resample_poly(dsp.mono(master), 1, 6); k = min(len(a), len(m), 8000 * 120); c = signal.correlate(a[:k], m[:k], 'full', 'fft'); out['audio_offset_ms'] = float((np.argmax(c) - (k - 1)) / 8.0)
    # picture: sample strokes that start after a quiet half second, look at the frames around each one
    els = sorted(pic['els'], key=lambda e: e['t']); pick = []; busy_end = 0.0
    for e in els:
        if e['t'] - busy_end > 0.6 and e['t'] > 1 and e['on'] and e['w'] * e['h'] > 0.002 and not e.get('moves') and not e.get('fades'): pick.append(e)
        busy_end = max(busy_end, e['t'] + e['d'])
    cam = [(c['t'], c['t'] + (c['move'] or 0)) for c in pic['cam']]; pick = [e for e in pick if not any(a - 0.7 < e['t'] < b + 0.2 for a, b in cam)]
    pick = pick[::max(1, len(pick) // n)][:n]; errs = []
    for e in pick:
        t0 = max(0, e['t'] - 0.5); raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{t0:.3f}', '-i', video, '-t', '1.2', '-vf', 'scale=320:180,format=gray', '-f', 'rawvideo', '-'], capture_output=True).stdout
        fr = np.frombuffer(raw, np.uint8).reshape(-1, 180, 320).astype(np.int16)
        if len(fr) < 10: continue
        d = np.abs(np.diff(fr, axis=0)).reshape(len(fr) - 1, -1).mean(1); base = np.median(d[:10]) + 0.002; thr = max(3 * base, 0.25 * d.max()); hit = np.where((d[:-1] > thr) & (d[1:] > 0.3 * thr))[0]   # a stroke keeps changing for several frames; a one-frame blip is the encoder refreshing
        if len(hit): errs.append((t0 + (hit[0] + 1) / 30.0) - e['t'])
    out['picture_events_checked'] = len(errs); out['picture_offset_ms_median'] = float(np.median(errs) * 1000) if errs else None; out['picture_offset_ms_worst'] = float(np.max(np.abs(errs)) * 1000) if errs else None
    # black or frozen stretches, from one frame a second
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', video, '-vf', 'fps=1,scale=160:90,format=gray', '-f', 'rawvideo', '-'], capture_output=True).stdout
    fr = np.frombuffer(raw, np.uint8).reshape(-1, 90, 160).astype(np.int16); blank = fr.reshape(len(fr), -1).std(1) < 2.0; out['blank_seconds'] = [int(i) for i in np.where(blank)[0]]; run = best = 0
    for v in blank: run = run + 1 if v else 0; best = max(best, run)
    out['longest_blank_s'] = int(best)
    same = np.abs(np.diff(fr, axis=0)).reshape(len(fr) - 1, -1).max(1) < 3; run = best = 0
    for v in same: run = run + 1 if v else 0; best = max(best, run)
    out['longest_frozen_s'] = int(best)
    return out

def ear(s, stems, n=3, span=45.0):
    """A second opinion that does not use our own meters: a speech recogniser listens to the finished mix and to the
    voice alone, on the stretches where the music sits closest to the voice. The mix must not cost words."""
    import difflib, re, os
    os.environ.setdefault('SSL_CERT_FILE', '/root/.ccr/ca-bundle.crt')
    from faster_whisper import WhisperModel
    f = Field(s, stems, {}); t, v = f.loud('dialogue'); _, m = f.loud('music'); d = np.where(f.speaking(t), v - m, 99); hop = int(span / 0.1)
    score = sorted((float(np.percentile(d[i:i + hop], 20)), float(t[i])) for i in range(0, len(d) - hop, hop))[:n]
    M = WhisperModel('small.en', device='cpu', compute_type='int8'); tok = lambda x: re.findall(r"[a-z0-9']+", x.lower()); out = []
    for _, t0 in score:
        a, b = int(t0 * SR), int((t0 + span) * SR); ref = tok(' '.join(w[2] for w in s.doc['words'] if t0 + 0.5 <= w[0] <= t0 + span - 0.5)); r = {}
        for k in ('dialogue', 'master'):
            x = signal.resample_poly(stems[k][a:b].mean(1), 1, 3).astype(np.float32); segs, _ = M.transcribe(x, vad_filter=False, condition_on_previous_text=False)
            hyp = tok(' '.join(sg.text for sg in segs)); mt = sum(blk.size for blk in difflib.SequenceMatcher(None, ref, hyp, autojunk=False).get_matching_blocks()); r[k] = mt / max(1, len(ref))
        out.append({'from': round(t0, 1), 'voice_alone': round(r['dialogue'], 3), 'in_the_mix': round(r['master'], 3)})
    return out

# ---------------- the gate ----------------
def gate(s, stems, video=None, listen=False):
    if s.doc.get('no_voice'): return gate_music_only(s, stems)
    d = s.doc; T = d['targets']; f = Field(s, stems, {}); R = []; W = d['words']
    def add(name, ok, got, want, kind='sound', warn=False): R.append({'check': name, 'ok': bool(ok), 'got': got, 'want': want, 'kind': kind, 'warn': warn})
    st = self_test()
    for k, v in st.items(): add('detector proves itself: ' + k, v, 'caught the planted fault' if v else 'MISSED the planted fault', 'caught', 'self-test')
    M = stems['master']; v = f.speech_level()
    L = dsp.lufs(M); add('loudness', abs(L - T['master_lufs']) <= 0.5, round(L, 2), f"{T['master_lufs']} +-0.5 LUFS")
    tp = dsp.true_peak_db(M); add('true peak', tp <= T['true_peak_db'], round(tp, 2), f"<= {T['true_peak_db']} dBTP")
    t, l = f.loud('dialogue'); per = []
    for b in d['beats']:
        m = (t >= b['start']) & (t < b['start'] + b['dur']) & f.speaking(t) & (l > -45)
        if m.sum() > 5: per.append(float(np.median(l[m])))
    add('voice level even across beats', np.ptp(per) <= 4.0 and np.std(per) <= 1.2, f'spread {np.ptp(per):.1f} LU, sd {np.std(per):.2f}', 'spread <= 4 LU, sd <= 1.2', warn=bool(d.get('film')))     # actors whisper and shout; a narrator should not
    uv = unworded_voice(stems['dialogue'], W, v); shifted = unworded_voice(stems['dialogue'], [[a - 1.5, b - 1.5] for a, b, *_ in W], v)
    add('detector proves itself: word timing', shifted > 5 * max(uv, 1.0), f'{shifted:.0f} s flagged when the words are slid 1.5 s', 'far more than on the real timings', 'self-test')
    add('word timings match the audio', uv <= 0.01 * d['duration'], f'{uv:.1f} s of voice with no word timed', f"<= {0.01 * d['duration']:.1f} s", 'sync', warn=bool(d.get('film')))     # film voices breathe, gasp and laugh between the words
    m10 = f.under('music', 97); add('voice clear of music', m10 >= T['music_under_voice'] - 3, round(m10, 1), f">= {T['music_under_voice'] - 3} LU under the voice level, 97% of speaking time")
    b10 = f.margin('others', 10, band=(1500, 4500)); add('consonant band clear', b10 >= 18, round(b10, 1), '>= 18 dB at the worst tenth')
    g = f.gap_level('music'); add('music present in pauses', g is not None and 7 <= v - g <= 16, None if g is None else round(v - g, 1), '7 to 16 LU under the voice')
    fxmax = float(f.loud('fx')[1].max()); add('no effect near the voice level', fxmax <= v - 8, round(v - fxmax, 1), '>= 8 LU under the voice')
    bt, bl = f.loud('bed'); bp = float(np.percentile(bl[bl > -75], 99)) if (bl > -75).any() else -99; add('pen stays far under the voice', bp <= v - 22, round(v - bp, 1), '>= 22 LU under, even at its loudest')
    bad = []
    for cid, c in s.clips('nt-', live=True):
        t0 = c['at'] + c.get('nudge', 0)
        if c.get('in_gap') and f.word_at(t0 + 0.02): bad.append(cid)
    add('notes land in breaths, not on words', not bad, bad or 'all', 'none on a word')
    for k in ('dialogue', 'music', 'fx', 'bed', 'master'): n = clicks(stems[k]); add(f'no clicks: {k}', n == 0, n, 0)
    add('no woofer: master', low_share_db(M, 60) <= -22, round(low_share_db(M, 60), 1), '<= -22 dB of energy below 60 Hz')
    fb = stems['fx'] + stems['bed']; add('no bass in effects', low_share_db(fb, 180) <= -30, round(low_share_db(fb, 180), 1), '<= -30 dB below 180 Hz')
    mt = np.arange(0, d['duration'], 0.1); quiet = ~f.speaking(mt, pad=0.4, gap=0.9); hz = hiss_db(M, mt, quiet); add('no hiss in pauses', hz <= -64, round(hz, 1), '<= -64 dBFS floor in 6-14 kHz'); hz2 = hiss_db(M, mt, quiet, 95); add('pauses not harsh', hz2 <= -52, round(hz2, 1), '<= -52 dBFS at the brightest moments, 6-14 kHz', warn=True)
    add('voice dead centre', side_db(stems['dialogue']) <= -50, round(side_db(stems['dialogue']), 1), '<= -50 dB side')
    fold = dsp.lufs(dsp.stereo(M.mean(1))) - L; add('survives mono (phone speaker)', fold >= -1.5, round(fold, 2), '>= -1.5 LU change')
    da = dead_air(M[:int((d['duration'] - 1.5) * SR)]); add('no dead air', da <= 3.0, round(da, 1), '<= 3 s of digital silence')
    if listen:
        E_ = ear(s, stems); worst = min(e['in_the_mix'] - e['voice_alone'] for e in E_)
        add('a speech recogniser loses no words to the mix', worst >= -0.03 and min(e['in_the_mix'] for e in E_) >= 0.9, '; '.join(f"{e['from']:.0f}s: {e['voice_alone']:.2f} alone, {e['in_the_mix']:.2f} mixed" for e in E_), 'mixed within 0.03 of voice alone, and >= 0.90')
    # ---- sync, by construction and by measurement ----
    E = {e['id']: e for e in f.picture['els']}; off = [abs(c['at'] + c.get('nudge', 0) - E[c['el']]['t']) for _, c in s.clips('pn-') if c['el'] in E]
    add('every pen sound starts on its stroke', (max(off) if off else 0) <= 0.017, f'worst {max(off) * 1000 if off else 0:.0f} ms over {len(off)} strokes', '<= half a frame', 'sync')
    # ---- provenance ----
    noreason = [cid for cid, c in s.clips(live=True) if not c.get('reason')]; add('every sound has a reason', not noreason, noreason or 'all', 'none without', 'trace')
    J = {j['path'] for j in d['journal']}; orphan = [f'buses/{b}/{k}' for b, v_ in d['buses'].items() for k in v_ if f'buses/{b}/{k}' not in J]; add('every bus setting is in the journal', not orphan, orphan or 'all', 'none untraced', 'trace')
    broken = [p for p, v_ in d['pins'].items() if s.get(p) != v_['value']]; add('pins respected', not broken, broken or f"{len(d['pins'])} pins intact", 'all', 'trace')
    add('agents settled', d.get('settle', {}).get('settled', False), f"{len(d.get('settle', {}).get('rounds', []))} rounds", 'last round changed nothing', 'trace')
    add('no agent left its lane', not s.doc.get('refused'), len(s.doc.get('refused', [])), 0, 'trace')
    # ---- picture ----
    if f.picture['els']: sw = still_windows(f.picture); add('picture never still over 12 s', not sw, sw or 'none', 'none', 'picture', warn=True)
    if video:
        p = video_probe(video, M, f.picture)
        add('file length matches', abs(p['duration'] - d['duration']) <= 0.1, round(p['duration'], 2), f"{d['duration']} +-0.1 s", 'file')
        add('audio in the file lines up with the master', abs(p['audio_offset_ms']) <= 25, round(p['audio_offset_ms'], 1), '+-25 ms', 'sync')
        add('picture changes on the frame the timeline says', p['picture_events_checked'] >= 8 and abs(p['picture_offset_ms_median']) <= 50 and p['picture_offset_ms_worst'] <= 100, f"median {p['picture_offset_ms_median']:.0f} ms, worst {p['picture_offset_ms_worst']:.0f} ms over {p['picture_events_checked']} strokes" if p['picture_events_checked'] else 'none measured', 'median within 50 ms, worst within 100 ms', 'sync')
        add('no blank stretch (a failed render)', p['longest_blank_s'] <= 4, f"longest {p['longest_blank_s']} s", '<= 4 s', 'picture')
        add('board never empty while the voice talks', not p['blank_seconds'], f"empty at seconds {p['blank_seconds']}" if p['blank_seconds'] else 'never', 'never', 'picture', warn=True)
        add('picture never frozen over 12 s (measured)', p['longest_frozen_s'] <= 12, p['longest_frozen_s'], '<= 12 s', 'picture', warn=True)
    return R

def gate_music_only(s, stems):
    """A scene with no voice at all: the checks that need words are left out, the rest are the same."""
    d = s.doc; T = d['targets']; R = []; M = stems['master']
    def add(name, ok, got, want, kind='sound', warn=False): R.append({'check': name, 'ok': bool(ok), 'got': got, 'want': want, 'kind': kind, 'warn': warn})
    for k, v in self_test().items(): add('detector proves itself: ' + k, v, 'caught the planted fault' if v else 'MISSED the planted fault', 'caught', 'self-test')
    L = dsp.lufs(M); add('loudness', abs(L - T['master_lufs']) <= 0.5, round(L, 2), f"{T['master_lufs']} +-0.5 LUFS")
    tp = dsp.true_peak_db(M); add('true peak', tp <= T['true_peak_db'], round(tp, 2), f"<= {T['true_peak_db']} dBTP")
    for k in ('music', 'master'): n = clicks(stems[k]); add(f'no clicks: {k}', n == 0, n, 0)
    add('no woofer: master', low_share_db(M, 60) <= -22, round(low_share_db(M, 60), 1), '<= -22 dB of energy below 60 Hz')
    fold = dsp.lufs(dsp.stereo(M.mean(1))) - L; add('survives mono (phone speaker)', fold >= -1.5, round(fold, 2), '>= -1.5 LU change')
    t, l = dsp.momentary(M); rng = float(np.percentile(l[l > -60], 95) - np.percentile(l[l > -60], 10)); add('the score has range', 6 <= rng <= 30, round(rng, 1), '6 to 30 LU between its quiet and loud passages')
    noreason = [cid for cid, c in s.clips(live=True) if not c.get('reason')]; add('every sound has a reason', not noreason, noreason or 'all', 'none without', 'trace')
    J = {j['path'] for j in d['journal']}; orphan = [f'buses/{b}/{k}' for b, v_ in d['buses'].items() for k in v_ if f'buses/{b}/{k}' not in J]; add('every bus setting is in the journal', not orphan, orphan or 'all', 'none untraced', 'trace')
    add('agents settled', d.get('settle', {}).get('settled', False), f"{len(d.get('settle', {}).get('rounds', []))} rounds", 'last round changed nothing', 'trace')
    add('no agent left its lane', not s.doc.get('refused'), len(s.doc.get('refused', [])), 0, 'trace')
    return R

def report(R):
    fails = [r for r in R if not r['ok'] and not r['warn']]; warns = [r for r in R if not r['ok'] and r['warn']]
    lines = [f"{'PASS' if r['ok'] else ('WARN' if r['warn'] else 'FAIL')}  {r['check']:<48} {r['got']}   (want {r['want']})" for r in R]
    return '\n'.join(lines) + f"\n\n{len(R) - len(fails) - len(warns)} passed, {len(warns)} warnings, {len(fails)} failed", not fails

if __name__ == '__main__':
    from .kernel import write
    a = sys.argv; s = Session.load(os.path.join(a[1], 'session.json')); stems, _ = write(s)
    R = gate(s, stems, a[a.index('--video') + 1] if '--video' in a else None, '--listen' in a); txt, ok = report(R); print(txt)
    json.dump({'ok': ok, 'checks': R}, open(os.path.join(a[1], 'checks.json'), 'w'), indent=1, default=str); sys.exit(0 if ok else 1)
