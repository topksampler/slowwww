"""Judge against the picture, never against the plan. Reads the sound (effects bus, music bus, master) and the picture's own curves.
  python3 -m feel.judge [--fx F --music F --master F --air F --parts DIR --session F --label NAME --out FILE]   (defaults: this session's out/)
  Check 6 (runs covered) reads the air stem, the per-part effects stems (stems/parts/; if absent, e.g. v1, each part's layer is the effects stem gated
  to that part's clips in --session), eat_motion.json and part_motion.json."""
import argparse, json, os, numpy as np, soundfile as sf
from loom.dsp import lufs, true_peak_db, kweight
from .paths import DUR, FPS, FILM, p
SR = 48000; N = int(DUR * SR)
def load(f):
    x, sr = sf.read(f, dtype='float32', always_2d=True); assert sr == SR, (f, sr)
    x = x[:N]; return np.pad(x, ((0, N - len(x)), (0, 0)))
def frames_db(x, win, hop):
    m = (x.astype(np.float64) ** 2).mean(1); c = np.concatenate([[0], np.cumsum(m)]); w, h = int(win * SR), int(hop * SR)
    idx = np.arange(0, N - w, h); return (idx + w / 2) / SR, 10 * np.log10((c[idx + w] - c[idx]) / w + 1e-14), idx
def onsets(fx):
    """frames (5 ms hop) where the 10 ms energy is 8 dB or more over the mean of the preceding 0.3 s, and above -60 dBFS."""
    m = (fx.astype(np.float64) ** 2).mean(1); c = np.concatenate([[0], np.cumsum(m)]); h, w, back = int(.005 * SR), int(.01 * SR), int(.3 * SR)
    idx = np.arange(back, N - w, h); now = (c[idx + w] - c[idx]) / w; before = (c[idx] - c[idx - back]) / back
    rise = 10 * np.log10(now + 1e-14) - 10 * np.log10(before + 1e-14); lvl = 10 * np.log10(now + 1e-14)
    ok = (rise >= 8) & (lvl > -60); return idx[ok] / SR
def lra(x):
    k = kweight(x.astype(np.float64)); pw = (k ** 2).sum(1); c = np.concatenate([[0], np.cumsum(pw)]); w, h = 3 * SR, SR // 10
    idx = np.arange(0, N - w, h); l = -0.691 + 10 * np.log10((c[idx + w] - c[idx]) / w + 1e-14); l = l[l > -70]
    if not len(l): return 0.0
    rel = -0.691 + 10 * np.log10(np.mean(10 ** ((l + 0.691) / 10))) - 20; l = l[l > rel]
    return float(np.percentile(l, 95) - np.percentile(l, 10))
def picture_curve():
    M = json.load(open(p('motion24.json'))); mot = np.array(M['motion']); fl = np.array(M['flash'])
    shots = json.load(open(os.path.join(FILM, 'shots.json')))['shots']; cut = np.zeros(len(mot), bool)
    for s in shots:
        i = int(round(s['start'] * FPS))
        if 0 < i < len(mot): cut[max(0, i - 1):i + 2] = True                   # cuts are not events: take them out
    v = mot / (np.percentile(mot[~cut], 95) + 1e-9) + fl / (np.percentile(fl[~cut], 99) + 1e-9)
    v[cut] = np.interp(np.where(cut)[0], np.where(~cut)[0], v[~cut]); v = np.minimum(v, np.percentile(v, 99.5))
    return np.convolve(v, np.ones(3) / 3, 'same')
def corr(a, b):
    if np.std(a) < 1e-9 or np.std(b) < 1e-9: return float('nan')
    return float(np.corrcoef(a, b)[0, 1])
def kpow_frames(x, centers, win):
    """K-weighted mean power (both channels summed) in a window of win seconds centred at each time."""
    k = kweight(x.astype(np.float64)); pw = (k ** 2).sum(1); c = np.concatenate([[0], np.cumsum(pw)]); w = int(win * SR)
    a = np.clip((np.asarray(centers) * SR - w / 2).astype(int), 0, N - w); return -0.691 + 10 * np.log10((c[a + w] - c[a]) / w + 1e-14)
def frame_env(x, t):
    """level (dBFS) of x over each 24 fps frame ending at t (the frame the motion is stamped on), 3-tap smoothed, floor -90."""
    m = (x.astype(np.float64) ** 2).mean(1); c = np.concatenate([[0], np.cumsum(m)]); w = int(SR / FPS); i = np.clip((np.asarray(t) * SR).astype(int) - w // 2, 0, N - w)
    e = np.maximum(-90, 10 * np.log10((c[i + w] - c[i]) / w + 1e-14)); return np.convolve(np.pad(e, 1, mode='edge'), np.ones(3) / 3, 'valid')
def part_layers(fx, partsdir, sessf, ev):
    if partsdir and os.path.isdir(partsdir) and os.listdir(partsdir):
        return {os.path.splitext(f)[0]: load(os.path.join(partsdir, f)) for f in sorted(os.listdir(partsdir)) if f.endswith('.wav')}, 'per-part stems'
    E = {e['id']: e for e in ev}; L = {}
    for c in json.load(open(sessf))['clips']:
        if c['event'] not in E or 'part' not in E[c['event']]: continue
        prt = c.get('part') or E[c['event']]['part']; m = L.setdefault(prt, np.zeros(N, bool)); m[int(c['t0'] * SR):int((c['t1'] + .1) * SR)] = True
    return {k: fx * m[:, None] for k, m in L.items()}, 'effects stem gated to each part\'s clips (session)'
def runs_check(fx, air, partsdir, sessf, ev, I, out, res):
    owed = {i for m in I for i in m['owed']}; on = onsets(fx); rows = []; fails_a = []
    for e in ev:
        if e['kind'] != 'run' or e['id'] not in owed: continue
        a, b = e['t0'], e['t1']; win = min(1.0, max(.4, b - a)); cs = np.arange(a + min(win, b - a) / 2, b - min(win, b - a) / 2 + 1e-9, .05)
        if len(cs) == 0: cs = np.array([(a + b) / 2])
        d = kpow_frames(fx, cs, win) - kpow_frames(air, cs, win); frac = float((d >= 6).mean()); ok = frac >= .6
        if not ok: fails_a.append(e['id'])
        rows.append(f"    {e['id']} {a:7.2f}-{b:7.2f} {e.get('part', ''):6s} {e['sound'][:40]:40s} effects-air median {np.median(d):+6.1f} dB, >= 6 dB in {100 * frac:5.1f}% {'ok' if ok else 'FAIL'}")
    res['runs_a'] = not fails_a
    out += [f'6. RUNS COVERED', f'  (a) effects K-weighted level over air, {1.0:.1f} s windows (run length if shorter, min 0.4 s), 50 ms hop: >= 6 dB for >= 60% of the run  -> {"PASS" if not fails_a else "FAIL"} ({len(fails_a)} fail: {", ".join(fails_a)})'] + rows
    EM = json.load(open(p('eat_motion.json'))); rows = []; okb = True
    for eid, name, cyc in (('e06', 'graze: measured head tugs', EM['wide_head']['tugs']), ('e07', 'chew: measured jaw cycles', EM['close_mouth']['jaw_cycles'])):
        hit = [float(np.min(np.abs(on - t))) <= .06 if len(on) else False for t in cyc]; frac = float(np.mean(hit)); ok = frac >= .8; okb &= ok
        dd = [f"{t:.2f}:{'+' if (len(on) and on[np.argmin(np.abs(on - t))] >= t) else '-'}{1000 * float(np.min(np.abs(on - t))):.0f}ms" for t in cyc]
        rows.append(f"    {eid} {name}: {sum(hit)}/{len(cyc)} with an effects onset within 60 ms ({100 * frac:.0f}%) {'ok' if ok else 'FAIL'}   " + ' '.join(dd)); res[f'runs_b_{eid}'] = ok
    res['runs_b'] = okb; out += [f'  (b) runs with a measured motion curve: >= 80% of cycles have an effects onset within 60 ms  -> {"PASS" if okb else "FAIL"}'] + rows
    PM = json.load(open(p('part_motion.json'))); layers, how = part_layers(fx, partsdir, sessf, ev); rows = []; okc = True; nstr = 0
    for st in PM['local_stretches']:
        af = st['active_frac']
        if min(af.values()) < .2: rows.append(f"    {st['t0']:.1f}-{st['t1']:.1f} {st['what']}: not two parts active (active fractions {af}), not judged"); continue
        nstr += 1; ks = list(st['parts']); t = np.array(st['parts'][ks[0]]['t']); mot = {k: np.convolve(st['parts'][k]['motion'], np.ones(3) / 3, 'same') for k in ks}
        for k in ks:
            other = [o for o in ks if o != k][0]; lay = layers.get(k)
            if lay is None or float(np.abs(lay[int(st['t0'] * SR):int(st['t1'] * SR)]).max()) < 1e-3:
                okc = False; rows.append(f"    {st['t0']:.1f}-{st['t1']:.1f} {k:5s} layer ABSENT (under -60 dBFS)  FAIL"); continue
            env = frame_env(lay, t); co, cx = corr(env, mot[k]), corr(env, mot[other]); ok = np.isfinite(co) and co > (cx if np.isfinite(cx) else -1); okc &= bool(ok)
            rows.append(f"    {st['t0']:.1f}-{st['t1']:.1f} {k:5s} layer corr with own motion {co:+.3f}, with {other} motion {cx:+.3f}  {'ok' if ok else 'FAIL'}")
    res['runs_c'] = okc; out += [f'  (c) two parts active at once ({nstr} stretch(es) measured, {how}): each part layer present and tied to its own motion  -> {"PASS" if okc else "FAIL"}'] + rows + ['']
def judge(fxf, musf, masf, label, airf=None, partsdir=None, sessf=None, intentf='intent.json'):
    ev = json.load(open(p('events.json'))); I = json.load(open(p(intentf)))['moments']
    fx, mus, mas = load(fxf), load(musf), load(masf); out = [f'JUDGE  {label}', f'  effects bus: {fxf}', f'  music bus:   {musf}', f'  master:      {masf}', '']; res = {}
    # 1 debts
    owed = {i for m in I for i in m['owed']}; on = onsets(fx); rows = []; paid = 0; nh = 0
    for e in ev:
        if e['kind'] != 'hit' or e['id'] not in owed: continue
        nh += 1; t = e['t0']; d = on - t; near = d[np.abs(d) <= .08]
        if len(near): st = f'paid ({1000 * near[np.argmin(np.abs(near))]:+.0f} ms)'; paid += 1
        else:
            wide = d[np.abs(d) <= 1.0]
            st = (f"{'late' if wide[np.argmin(np.abs(wide))] > 0 else 'early'} by {1000 * abs(wide[np.argmin(np.abs(wide))]):.0f} ms" if len(wide) else 'MISSING')
        rows.append(f"    {e['id']} t={t:7.3f} w{e['weight']} {e['sound'][:38]:38s} {st}")
    res['debts'] = paid == nh; out += [f'1. DEBTS  {paid}/{nh} owed hits paid within 80 ms  -> {"PASS" if res["debts"] else "FAIL"}'] + rows + ['']
    # 2 sync
    pic = picture_curve(); nf = len(pic); hop = 1 / FPS
    def env(shift):
        t = np.arange(nf) / FPS + shift; i = (t * SR).astype(int); w = int(hop * SR); m = (fx.astype(np.float64) ** 2).mean(1); c = np.concatenate([[0], np.cumsum(m)])
        ok = (i >= 0) & (i + w < N); e = np.full(nf, -80.0); e[ok] = np.maximum(-80, 10 * np.log10((c[i[ok] + w] - c[i[ok]]) / w + 1e-14)); return np.convolve(e, np.ones(3) / 3, 'same')
    r = {s: corr(env(s), pic) for s in (0.0, 0.5, 1.0)}   # shift s: the sound s seconds later is compared with the picture now
    res['sync'] = bool(np.isfinite(r[0.0]) and r[0.0] > max(r[0.5], r[1.0]) + 0.05)
    out += [f'2. SYNC  corr(effects envelope, motion+flash) unshifted {r[0.0]:.3f}, audio shifted 0.5 s {r[0.5]:.3f}, 1.0 s {r[1.0]:.3f}  (pass: unshifted highest by 0.05)  -> {"PASS" if res["sync"] else "FAIL"}', '']
    # 3 restraint
    t4, mdb, _ = frames_db(mus, .4, .1); _, fdb, _ = frames_db(fx, .4, .1); aud = mdb > -45; share = float(aud.mean())
    carried = [m for m in I if ((t4 >= m['t0']) & (t4 < m['t1'])).any() and aud[(t4 >= m['t0']) & (t4 < m['t1'])].mean() > .5]
    hw = [e for e in ev if e['kind'] == 'hit' and e['weight'] == 3]; worst = -200.0
    for e in hw:
        a, b = int((e['t0'] - .6) * SR), int((e['t0'] + 1.5) * SR); seg = mus[max(0, a):b]; worst = max(worst, float(10 * np.log10((seg.astype(np.float64) ** 2).mean() + 1e-14)))
    eff_bad = 0; eff_n = 0
    for m in I:
        if m['lead'] != 'effects': continue
        sel = (t4 >= m['t0']) & (t4 < m['t1']); eff_n += sel.sum(); eff_bad += int(((mdb > -45) & (mdb > fdb - 12))[sel].sum())
    nml = sum(m['lead'] == 'music' for m in I)
    res['restraint'] = share < .35 and len(carried) <= 3 and worst < -60 and eff_bad == 0
    out += [f'3. RESTRAINT  -> {"PASS" if res["restraint"] else "FAIL"}', f'    music audible (> -45 dBFS, 0.4 s) {100 * share:.1f}% of the film (pass < 35%)',
            f'    moments carried by music (audible > half the moment): {len(carried)} (pass <= 3): ' + ', '.join(f"{m['t0']:.1f}-{m['t1']:.1f}" for m in carried[:12]) + (' ...' if len(carried) > 12 else ''),
            f'    music-led moments in the intent: {nml}',
            f'    loudest music in the windows -0.6..+1.5 s around the {len(hw)} weight-3 hits: {worst:.1f} dBFS (pass: nil, < -60)',
            f'    effects-led frames where music is audible and not 12 dB under effects: {eff_bad} of {eff_n} (pass 0)', '']
    # 4 silence kept
    tm, sdb, _ = frames_db(mas, .4, .1); rows = []; ok = True
    for m in I:
        if m['lead'] != 'silence': continue
        sel = (tm - .2 >= m['t0'] + .25) & (tm + .2 <= m['t1'])
        if not sel.any(): sel = (tm >= m['t0']) & (tm <= m['t1'])
        if not sel.any(): continue
        mx = float(sdb[sel].max()); lo = float(sdb[sel].min()); seg = mas[int(m['t0'] * SR):int(m['t1'] * SR)]
        sl = lufs(seg, gate=False) if len(seg) > .45 * SR else float('nan'); good = mx < -40; ok &= good
        rows.append(f"    {m['t0']:7.2f}-{m['t1']:7.2f} {m['feel'][:34]:34s} max {mx:6.1f} dBFS, min {lo:6.1f}, {sl:6.1f} LUFS  {'ok' if good else 'TOO LOUD'}{'  DIGITAL ZERO' if lo < -100 else ''}")
    res['silence'] = ok; out += [f'4. SILENCE KEPT (level under -40 dBFS in silence-led moments, first 0.25 s grace for tails)  -> {"PASS" if ok else "FAIL"}'] + rows + ['']
    # 5 loudness
    L = lufs(mas); tp = true_peak_db(mas); lr = lra(mas); clip = int((np.abs(mas) >= .999).sum())
    res['loudness'] = abs(L + 18) <= 1 and tp < -1 and lr > 10 and clip == 0
    out += [f'5. LOUDNESS  integrated {L:.2f} LUFS (target -18 +-1), true peak {tp:.2f} dBTP (< -1), loudness range {lr:.1f} LU (> 10), clipped samples {clip}  -> {"PASS" if res["loudness"] else "FAIL"}', '']
    runs_check(fx, load(airf), partsdir, sessf, ev, I, out, res)
    out += ['VERDICT ' + ', '.join(f"{k} {'PASS' if v else 'FAIL'}" for k, v in res.items())]
    return '\n'.join(out), res, {'paid': paid, 'owed': nh, 'sync': r, 'music_share': share, 'carried': len(carried), 'hitwin_db': worst, 'lufs': L, 'tp': tp, 'lra': lr}
# ---------------- taste: the user's notes as rules, run from eye.json and names.json only ----------------
TASTE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'taste.json')
class KP:
    """K-weighted power of a signal, computed once; level(centers, win) as kpow_frames."""
    def __init__(self, x): k = kweight(x.astype(np.float64)); self.c = np.concatenate([[0], np.cumsum((k ** 2).sum(1))])
    def level(self, centers, win):
        w = int(win * SR); a = np.clip((np.asarray(centers) * SR - w / 2).astype(int), 0, N - w); return -0.691 + 10 * np.log10((self.c[a + w] - self.c[a]) / w + 1e-14)
def band_onsets(x, lo, hi):
    """onsets (judge.onsets) of x band-passed to lo-hi Hz: a sound in another band just before does not raise the 0.3 s reference."""
    from scipy import signal as _s
    sos = _s.butter(4, [lo, min(hi, SR / 2 - 100)], 'bandpass', fs=SR, output='sos'); return onsets(_s.sosfilt(sos, x, axis=0).astype(np.float32))
def taste(fxf, musf, masf, airf, label, eyef=None, namesf=None, window=None):
    """the user's notes as rules (taste.json), from eye.json (what the eye saw) and names.json (what the namer called it). window=(a, b): judge only
    the items that overlap a-b (the stretch a verdict was given about); film-wide when None."""
    T = json.load(open(TASTE)); R = {r['id']: r for r in T['rules']}; terms = T['terms']
    E = json.load(open(eyef or p('eye_v4.json'))); NM = json.load(open(namesf or p('names.json')))['items']
    fx, mus, mas = load(fxf), load(musf), load(masf); air = load(airf) if airf and os.path.exists(airf) else np.zeros_like(fx)
    on = onsets(fx); KF, KA = KP(fx), KP(air); res = {}
    inw = (lambda a, b: True) if window is None else (lambda a, b: b >= window[0] and a <= window[1])
    pdir = os.path.join(os.path.dirname(fxf), 'parts'); cdir = os.path.join(os.path.dirname(fxf), 'classes'); PO = {}; CO = {}
    def part_on(part):
        if part not in PO:
            f = os.path.join(pdir, part + '.wav'); x = load(f) if os.path.exists(f) else None
            PO[part] = (onsets(x), KP(x), 'part stem') if x is not None else (on, KF, 'bus')
        return PO[part]
    def near_p(part, t, tol):
        o = part_on(part)[0]; return bool(len(o)) and float(np.min(np.abs(o - t))) <= tol
    def hit_on(cls):
        """the hit's own layer: its class stem when the mix wrote one, else the effects bus in the class's band."""
        if cls not in CO:
            f = os.path.join(cdir, 'hit_' + cls + '.wav'); f2 = os.path.join(cdir, cls + '.wav')
            if os.path.exists(f): CO[cls] = (onsets(load(f)), 'hit layer stem')
            elif os.path.exists(f2): CO[cls] = (onsets(load(f2)), 'class stem')
            else: b = terms['class band hz'].get(cls, [40, 16000]); CO[cls] = (band_onsets(fx, *b), f'bus {b[0]}-{b[1]} Hz')
        return CO[cls]
    NOS = set(terms['not sounding']); FOLD = set(terms['folded hit classes'])
    item = lambda k: NM.get(k, {}); cls = lambda k: item(k).get('class', 'unnamed'); conf = lambda k: bool(item(k).get('confident', False))
    hits = [dict(h, key=f'h{i:02d}', cls=cls(f'h{i:02d}'), conf=conf(f'h{i:02d}')) for i, h in enumerate(E['hits'])]
    hits = [h for h in hits if h['cls'] not in FOLD]                    # a hit named chew or steps is not a hit (folded into its span)
    spans = [dict(s, cls=cls(s['id']), conf=conf(s['id'])) for s in E['spans']]
    # walking head-bob: a mouth span named steps (or none) is not mouth activity
    act = [s for s in spans if s['cls'] not in NOS and not (s['part'] == 'mouth' and s['cls'] in terms['not mouth activity'])]
    wtxt = '' if window is None else f'  [judged in {window[0]:g}-{window[1]:g} s only]'
    out = [f'TASTE  {label}{wtxt}', f'  effects {fxf}', f'  music   {musf}', f'  eye {eyef or p("eye_v4.json")}  names {namesf or p("names.json")}', '']
    near = lambda t, tol: bool(len(on)) and float(np.min(np.abs(on - t))) <= tol
    # overpowering
    P = R['overpowering']['params']; t4, mdb, _ = frames_db(mus, .4, .1); aud = mdb > P['audible_db']; share = float(aud.mean())
    runs_ = []; i = 0
    while i < len(aud):
        if aud[i]:
            j = i
            while j < len(aud) and aud[j]: j += 1
            if runs_ and t4[i] - runs_[-1][1] < 1.0: runs_[-1][1] = float(t4[j - 1])
            else: runs_.append([float(t4[i]), float(t4[j - 1])])
            i = j
        else: i += 1
    carried = [r for r in runs_ if r[1] - r[0] > P['carried_min_s']]
    big = [h for h in hits if h['strong'] and h['cls'] in terms['big class'] and h['conf'] and inw(h['t'], h['t'])]; worst = -200.0; wt = None
    for h in big:
        a, b = int((h['t'] + P['hit_window'][0]) * SR), int((h['t'] + P['hit_window'][1]) * SR); seg = mus[max(0, a):b]
        v = float(10 * np.log10((seg.astype(np.float64) ** 2).mean() + 1e-14))
        if v > worst: worst, wt = v, h['t']
    ok = share < P['max_share'] and len(carried) <= P['max_carried'] and worst < P['hit_music_max_db']; res['overpowering'] = ok
    bl = ', '.join(f"{h['t']:.2f} {h['cls']}" for h in big)
    out += [f"overpowering  ({R['overpowering']['date']}: \"{R['overpowering']['words']}\")  -> {'PASS' if ok else 'FAIL'}",
            f'    music audible {100 * share:.1f}% of the film (< 35%); carried stretches {len(carried)} (<= 3): ' + ', '.join(f'{a:.1f}-{b:.1f}' for a, b in carried[:8]) + (' ...' if len(carried) > 8 else ''),
            f'    loudest music around the {len(big)} strong, confident big-class eye hits ({bl}): {worst:.1f} dBFS' + (f' (at the hit {wt:.2f})' if wt is not None else '') + ' (< -60)', '']
    # rocket
    P = R['rocket']['params']; sh = [h for h in hits if h['strong'] and h['cls'] not in NOS and inw(h['t'], h['t'])]; rows = []; miss = 0
    for h in sh:
        o, how = hit_on(h['cls']); good = bool(len(o)) and float(np.min(np.abs(o - h['t']))) <= P['tol_s']; miss += not good
        rows.append(f"    {h['t']:7.3f} {h['kind']:6s} {h['cls']:10s} str {h['strength']:5.2f}  {'ok' if good else 'MISSING'} (on {how})")
    res['rocket'] = miss == 0
    out += [f"rocket  (\"{R['rocket']['words']}\")  {len(sh) - miss}/{len(sh)} strong sounding eye hits have an onset within 100 ms on their own layer  -> {'PASS' if not miss else 'FAIL'}"] + rows + ['']
    # eating
    P = R['eating']['params']; eat = [s for s in act if s['part'] == 'mouth' and s['cyclic'] and s['cls'] in terms['eating class'] and inw(s['t0'], s['t1'])]; rows = []; oke = True
    for s in eat:
        h = [near_p('mouth', c, P['tol_s']) for c in s['cycles']]; fr = float(np.mean(h)); good = fr >= P['min_frac']; oke &= good
        rows.append(f"    {s['id']} {s['t0']:7.2f}-{s['t1']:7.2f} {s['scale']:5s} {s['cls']:6s} {sum(h)}/{len(h)} cycles with an onset ({100 * fr:.0f}%, on the {part_on('mouth')[2]}) {'ok' if good else 'FAIL'}")
    lv = {}; KC = {}; how = 'effects bus'
    for s in eat:
        cs = np.arange(s['t0'] + .2, s['t1'] - .2 + 1e-9, .1); cf = os.path.join(cdir, s['cls'] + '.wav')
        if os.path.exists(cf): KC.setdefault(s['cls'], KP(load(cf))); K = KC[s['cls']]; how = 'per-class stems'
        else: K = KF
        if len(cs): lv.setdefault((s['cls'], s['scale']), []).append(float(10 * np.log10(np.mean(10 ** (K.level(cs, .4) / 10)))))
    rows.append(f'    level measured on: {how}')
    for c in sorted({k[0] for k in lv}):
        if (c, 'close') in lv and (c, 'wide') in lv:
            d = np.mean(lv[(c, 'close')]) - np.mean(lv[(c, 'wide')]); good = d >= P['close_over_wide_db']; oke &= bool(good)
            rows.append(f'    {c}: close {np.mean(lv[(c, "close")]):.1f} vs wide {np.mean(lv[(c, "wide")]):.1f} LUFS-ish, {d:+.1f} dB {"ok" if good else "FAIL"} (>= +6)')
        else: rows.append(f'    {c}: only at {"close" if (c, "close") in lv else "wide"} scale, close/wide not judged')
    if not eat: oke = True; rows.append('    no cyclic eating spans here: nothing to judge')
    res['eating'] = oke; out += [f"eating  (\"{R['eating']['words']}\")  {len(eat)} cyclic eating mouth spans (named {'/'.join(terms['eating class'])})  -> {'PASS' if oke else 'FAIL'}"] + rows + ['']
    # multiple actions
    P = R['multiple_actions']['params']; rows = []; okm = True; npair = 0
    for i, a in enumerate(act):
        for b in act[i + 1:]:
            if a['shot'] != b['shot'] or a['part'] == b['part'] or a['cls'] == b['cls']: continue
            lo, hi = max(a['t0'], b['t0']), min(a['t1'], b['t1'])
            if hi - lo < P['min_overlap_s'] or not inw(lo, hi): continue
            npair += 1; line = f'    {lo:7.2f}-{hi:7.2f}'
            for s in (a, b):
                ev = [c for c in s['cycles'] if lo <= c <= hi] or [c for c in s['onsets'] if lo <= c <= hi]
                if not ev: line += f"  {s['part']}/{s['cls']}: no cycles inside, not judged;"; continue
                fr = float(np.mean([near_p(s['part'], c, P['tol_s']) for c in ev])); good = fr >= P['min_frac']; okm &= good
                line += f"  {s['part']}/{s['cls']} {100 * fr:.0f}% of {len(ev)} ({part_on(s['part'])[2]}) {'ok' if good else 'FAIL'};"
            rows.append(line)
    res['multiple_actions'] = okm; out += [f"multiple_actions  (\"{R['multiple_actions']['words']}\")  {npair} overlaps of two parts with different classes  -> {'PASS' if okm else 'FAIL'}"] + rows + ['']
    # nothing dropped
    P = R['nothing_dropped']['params']; cov = np.zeros(int(DUR * 100) + 1, bool); actm = np.zeros_like(cov)
    for s in act:
        a = s['t0']
        while a < s['t1'] - 1e-6:
            b = min(s['t1'], a + P['win_s']); c = (a + b) / 2; w = max(.2, b - a)
            if inw(a, b) and (window is None or window[0] <= c <= window[1]):
                po, pk, _ = part_on(s['part'])
                hit = bool(len(po)) and bool(((po >= a - .08) & (po <= b + .08)).any())
                lvl = float(pk.level([c], w)[0] - KA.level([c], w)[0]) >= P['over_air_db']
                i0, i1 = int(a * 100), int(b * 100); actm[i0:i1] = True
                if hit or lvl: cov[i0:i1] = True
            a = b
    tot = actm.sum() / 100; unc = (actm & ~cov).sum() / 100; fr = unc / max(tot, 1e-9); okn = fr < P['max_uncovered_frac']
    u = actm & ~cov; i = 0; st = []
    while i < len(u):
        if u[i]:
            j = i
            while j < len(u) and u[j]: j += 1
            st.append((i / 100, j / 100)); i = j
        else: i += 1
    res['nothing_dropped'] = bool(okn)
    out += [f"nothing_dropped  (\"{R['nothing_dropped']['words']}\")  uncovered {unc:.1f} s of {tot:.1f} s of sounding eye activity = {100 * fr:.1f}% (< 5%)  -> {'PASS' if okn else 'FAIL'}",
            '    uncovered: ' + ', '.join(f'{a:.1f}-{b:.1f}' for a, b in st if b - a >= .2), '']
    out += ['VERDICT ' + ', '.join(f"{k} {'PASS' if v else 'FAIL'}" for k, v in res.items())]
    return '\n'.join(out), res, {'uncovered_s': unc, 'activity_s': tot, 'uncovered_stretches': st}
VERSIONS = {'old': ('session/out', 'fx.wav', 'music.wav', 'master.wav', 'bed.wav'), 'v1': ('feel/v1keep/out', 'stems/effects.wav', 'stems/music.wav', 'master.wav', 'stems/air.wav'),
            'v2': ('feel/out_v2', 'stems/effects.wav', 'stems/music.wav', 'master.wav', 'stems/air.wav'), 'v3': ('feel/out_v3', 'stems/effects.wav', 'stems/music.wav', 'master.wav', 'stems/air.wav'),
            'v4': ('feel/out_v4f', 'stems/effects.wav', 'stems/music.wav', 'master.wav', 'stems/air.wav')}
def table(outdir, eyef=None, namesf=None):
    """the rule x version table, with the user's verdicts (taste.json 'verdicts') beside the cells they speak about. A verdict given about a stretch
    of the film is compared with the rule judged on that stretch; the film-wide result is shown too."""
    T = json.load(open(TASTE)); V = T['verdicts']; rules = [r['id'] for r in T['rules']]; os.makedirs(outdir, exist_ok=True); full = {}; win = {}
    for v, (d, fx_, mu, ma, ai) in VERSIONS.items():
        D = os.path.join(FILM, d); txt, res, _ = taste(os.path.join(D, fx_), os.path.join(D, mu), os.path.join(D, ma), os.path.join(D, ai), v, eyef, namesf)
        open(os.path.join(outdir, f'taste-{v}.txt'), 'w').write(txt + '\n'); full[v] = res
        for x in V:
            if x['version'] == v and x.get('window'):
                key = (v, x['rule'], tuple(x['window']))
                if key not in win:
                    t2, r2, _ = taste(os.path.join(D, fx_), os.path.join(D, mu), os.path.join(D, ma), os.path.join(D, ai), v, eyef, namesf, tuple(x['window']))
                    open(os.path.join(outdir, f'taste-{v}-{x["window"][0]:g}-{x["window"][1]:g}.txt'), 'w').write(t2 + '\n'); win[key] = r2[x['rule']]
    W_ = lambda b: 'PASS' if b else 'FAIL'
    lines = ['TASTE JUDGE, rule x version (feel/judge.py --table; reads eye_v4.json + names.json, never the hand events.json; same thresholds for every version)',
             'cell: film-wide result; [his verdict -> result on the stretch he spoke about, = match / X mismatch]', '']
    lines.append(f"{'rule':17s}" + ''.join(f'{v:30s}' for v in VERSIONS)); nm = 0; nv = 0
    for r in rules:
        row = f'{r:17s}'
        for v in VERSIONS:
            cell = W_(full[v][r]); vs = [x for x in V if x['version'] == v and x['rule'] == r]
            for x in vs:
                got = win[(v, r, tuple(x['window']))] if x.get('window') else full[v][r]; m = W_(got) == x['verdict']; nm += m; nv += 1
                cell += f" [{x['verdict']}{' ' + str(x['window'][0]) + '-' + str(x['window'][1]) if x.get('window') else ''}->{W_(got)} {'=' if m else 'X'}]"
            row += f'{cell:30s}'
        lines.append(row)
    lines += ['', f'verdicts reproduced: {nm} of {nv}'] + [f"  {x['version']} {x['rule']} {x['verdict']}{' (' + str(x['window'][0]) + '-' + str(x['window'][1]) + ' s)' if x.get('window') else ''}: \"{x['words']}\"" for x in V]
    lines += ['v4 film-wide: ' + ', '.join(f'{r} {W_(full["v4"][r])}' for r in rules), 'per-version detail: taste-<version>.txt, windowed: taste-<version>-<a>-<b>.txt']
    txt = '\n'.join(lines); open(os.path.join(outdir, 'judge_table.txt'), 'w').write(txt + '\n'); print(txt); return full, win, nm, nv
if __name__ == '__main__':
    a = argparse.ArgumentParser(); a.add_argument('--fx', default=p('out/stems/effects.wav')); a.add_argument('--music', default=p('out/stems/music.wav'))
    a.add_argument('--master', default=p('out/master.wav')); a.add_argument('--label', default='feel v1 (stand-in effects)'); a.add_argument('--out', default=p('out/judge.txt'))
    a.add_argument('--air', default=None); a.add_argument('--parts', default=None); a.add_argument('--session', default=p('session.json'))
    a.add_argument('--taste', action='store_true'); a.add_argument('--eye', default=None); a.add_argument('--names', default=None)
    a.add_argument('--window', default=None); a.add_argument('--intent', default='intent.json'); a.add_argument('--table', default=None)
    g = a.parse_args()
    if g.table: table(g.table, g.eye, g.names); raise SystemExit
    if g.taste:
        txt, res, num = taste(g.fx, g.music, g.master, g.air, g.label, g.eye, g.names, tuple(float(x) for x in g.window.split('-')) if g.window else None); open(g.out, 'w').write(txt + '\n'); print(txt); raise SystemExit
    air = g.air or os.path.join(os.path.dirname(g.fx), 'air.wav'); parts = g.parts if g.parts is not None else os.path.join(os.path.dirname(g.fx), 'parts')
    txt, res, num = judge(g.fx, g.music, g.master, g.label, air, parts, g.session, g.intent); open(g.out, 'w').write(txt + '\n'); print(txt)
