"""The sound designer: same placements, new hands. Timing stays what the eye and the earlier mix proved; every sound is re-voiced from a library of
full-band recordings-like takes (feel.modal_tango), with distance and space taken from the picture.
  1. source     each placed sound gets a take from the library by class; runs (steps, chews) are cut into single events and never repeat back to back
  2. timing     one-shots are aligned by their own first attack to the placed time; steps go on seen footfalls where the eye saw them
  3. level      each new sound is set to the level its stand-in had in the approved mix, so the balance he liked is kept
  4. distance   the shot's scale (close or wide, from the eye) sets brightness, level and how much of the place is heard
  5. place      one outdoor space for all effects (early reflections, different in each ear); a real wind bed with highs replaces the low rumble
  python3 -m feel.design LIB_DIR OLD_STEMS_DIR MUSIC.wav OUT_DIR [WALK.json]"""
import sys, os, json, zlib, numpy as np, soundfile as sf
from scipy import signal
from loom.dsp import lufs, true_peak_db
from .mix import peak_limit
from .paths import DUR, p
from .where import Where
SR = 48000; N = int(DUR * SR)
# class in the session -> (library sound, how). how: 'shot' one aligned take, 'slice' one cut event per onset, 'bed' texture shaped by the stand-in's own envelope
MAP = {'hoof_steps': ('step', 'steps'), 'wobble_steps': ('step', 'steps'), 'scramble': ('scrabble', 'steps'), 'gallop': ('gallop', 'steps'), 'foot_shuffle': ('step', 'slice1'), 'scrabble': ('scrabble', 'slice1'), 'stamp': ('step', 'slice1'),
       'graze': ('chew', 'slice'), 'chew_close': ('chew', 'slice'), 'tear': ('tear', 'shot'), 'chomp': ('chew', 'slice1'), 'lip_smack': ('chew', 'slice1'),
       'shock': ('zap', 'shot'), 'spark': ('zap', 'shot'), 'arcing': ('arc', 'bed'), 'fence_hum': ('hum', 'bed'),
       'body_thud': ('thud', 'shot'), 'land_thud': ('thud', 'shot'), 'sit_thump': ('thud', 'shot'), 'crash': ('crash', 'shot'), 'dust': ('dust', 'bed'), 'crumble_ash': ('dust', 'bed'),
       'drag_scrape': ('drag', 'bed'), 'launch': ('whoosh', 'shot'), 'flame_burst': ('flame', 'shot'), 'head_shake': ('shake', 'shot'), 'head_whip': ('shake', 'shot'), 'snort': ('snort', 'shot')}
PROC = {'zap': ('zap', {'dur': .6}), 'thud': ('thud', {}), 'whoosh': ('whoosh', {'dur': 1.8}), 'flame': ('fire', {'dur': 5.0}), 'wind': ('wind', {'dur': 30.0})}
TAIL = {'zap': .1, 'thud': .5, 'crash': 1.3, 'whoosh': .7, 'flame': 2.6, 'shake': .25, 'snort': .3, 'tear': .25}
def env(x, ms=8):
    m = np.abs(x).max(1) if x.ndim == 2 else np.abs(x); return signal.sosfiltfilt(signal.butter(2, 1000 / ms / 2, fs=SR, output='sos'), m)
def fade(x, a=.004, b=.04):
    n = len(x); g = np.ones(n, np.float32); i = min(n, int(a * SR)); j = min(n, int(b * SR)); g[:i] = np.linspace(0, 1, i); g[n - j:] *= np.linspace(1, 0, j); return x * g[:, None]
def air_top(x, seed=0, rel_db=-9.0):
    """The model's sounds stop near 8 kHz and both ears are identical (measured). Give each its missing top: noise from 7 to 16 kHz, different in each ear,
    that moves exactly as the sound's own upper band (2.5 to 6.5 kHz) moves, so the brightness belongs to the same event and is not a hiss laid over it."""
    rng = np.random.default_rng(seed); m = x.mean(1); hi = signal.sosfilt(signal.butter(4, [2500, 6500], 'bandpass', fs=SR, output='sos'), m)
    e = signal.sosfiltfilt(signal.butter(2, 400, fs=SR, output='sos'), np.abs(hi)).clip(0, None); nz = signal.sosfilt(signal.butter(4, [7000, 16000], 'bandpass', fs=SR, output='sos'), rng.standard_normal((len(x), 2)), axis=0) * e[:, None]
    g = 10 ** (rel_db / 20) * np.sqrt((hi ** 2).mean() + 1e-12) / np.sqrt((nz ** 2).mean() + 1e-12)
    side = signal.sosfilt(signal.butter(2, [900, 6000], 'bandpass', fs=SR, output='sos'), m); d = int(.0007 * SR); wide = np.stack([side, -side], 1) * .18; wide[d:, 1] = wide[:-d, 1]      # a little width in the mids
    return (x + g * nz + wide).astype(np.float32)
TILT = {'step': -5, 'gallop': -6, 'scrabble': -5, 'chew': -6, 'tear': -5, 'dust': -4, 'drag': -6, 'shake': -7, 'snort': -8, 'zap': -8, 'arc': -6, 'crash': -9, 'flame': -9, 'wind': -12}
def tilt(x, target_db):
    """The model's takes are darker than the things they depict. Lift the top with one shelf until the 2 to 6 kHz band sits target_db under the 200 Hz to 2 kHz band
    (what a close recording of that kind of source has). The lift is searched, applied once, and is never more than 14 dB."""
    m = x.mean(1); b = lambda z, lo, hi: np.sqrt((signal.sosfilt(signal.butter(4, [lo, hi], 'bandpass', fs=SR, output='sos'), z) ** 2).mean() + 1e-12)
    hi = signal.sosfilt(signal.butter(1, 1800, 'hp', fs=SR, output='sos'), x, axis=0); mh = hi.mean(1); gap = lambda k: 20 * np.log10(b(m + k * mh, 2000, 6000) / b(m + k * mh, 200, 2000))
    if gap(0) >= target_db - .5: return x
    lo_k, hi_k = 0.0, 10 ** (14 / 20) - 1
    for _ in range(12):
        k = (lo_k + hi_k) / 2
        if gap(k) < target_db: lo_k = k
        else: hi_k = k
    return (x + hi_k * hi).astype(np.float32)
def attack(x):
    """the sample 2 ms before the sound's first real rise (a tenth of its peak, on a 1 ms envelope)"""
    m = np.abs(x).max(1); w = max(1, SR // 1000); e = np.convolve(m, np.ones(w) / w, 'same'); return max(0, int(np.argmax(e > .1 * e.max())) - int(.002 * SR))
def single(c, hold=.05, tau=.06):
    """one event only: after the first 50 ms the cut dies away, so a second crunch inside the slice cannot read as a second step"""
    c = c[attack(c):]; t = np.arange(len(c)) / SR; g = np.where(t < hold, 1.0, np.exp(-(t - hold) / tau)).astype(np.float32); c = c * g[:, None]; return c[:int(.3 * SR)]
class Lib:
    def __init__(s, dirs, proc=False):
        s.meta = {}; s.cache = {}; s.used = {}; s.proc = proc
        for d in dirs.split(','):
            for k, v in json.load(open(os.path.join(d, 'meta.json')))['takes'].items(): s.meta.setdefault(k, []).extend(dict(r, dir=d) for r in v)
    def takes(s, name):
        """the takes of a sound, best first, as the listener model scored them: like its description, unlike music and speech"""
        if name not in s.cache:
            out = []
            if s.proc and name in PROC:                                                    # the other hands: sounds built in layers by rule (feel.foley2), no model
                from . import foley2
                s.cache[name] = [((lambda y: y / (np.abs(y).max() + 1e-9))(getattr(foley2, PROC[name][0])(np.random.default_rng(40 + k), **PROC[name][1]).astype(np.float32)), {'proc': True}) for k in range(3)]
                return s.cache[name]
            ok = [r for r in s.meta.get(name, []) if r['clap'] >= .15 and r['speech'] < .12 and r['music'] < .15]   # the listener model must agree it is that sound, and not speech or music
            for r in sorted(ok, key=lambda r: -(r['clap'] - .5 * max(r['music'], r['speech']))):
                x, sr = sf.read(os.path.join(r['dir'], f"{name}-{r['i']}.flac"), dtype='float32', always_2d=True); x = (x if sr == SR else signal.resample_poly(x, SR // np.gcd(SR, sr), sr // np.gcd(SR, sr), axis=0)).astype(np.float32)
                x = x if x.shape[1] == 2 else np.repeat(x, 2, 1); 
                x = tilt(x, TILT[name]) if name in TILT else x
                x = air_top(x, zlib.crc32(f"{name}{r['i']}".encode()), -6.0); out.append((x / (np.abs(x).max() + 1e-9), r))
            s.cache[name] = out
        return s.cache[name]
    def shot(s, name, k=0):
        """one take, trimmed so its first real attack is 5 ms in"""
        T = s.takes(name); x = T[k % max(1, min(2, len(T)))][0]; return x[attack(x):]
    def slices(s, name):
        """single events cut out of the two best takes: from just before each attack to just before the next"""
        key = name + '/slices'
        if key not in s.cache and s.proc and name == 'step':
            from . import foley2
            s.cache[key] = [(lambda y: fade(single(y / (np.abs(y).max() + 1e-9), .06, .09), .0005, .03))(foley2.step(np.random.default_rng(70 + k), weight=.08 + .04 * (k % 6), surface='gravel' if k % 3 else 'sand').astype(np.float32)) for k in range(14)]
        if key not in s.cache:
            out = []
            for x, r in s.takes(name)[:2]:
                e = env(x, 5); d = np.maximum(0, np.diff(e, prepend=e[0])); pk, _ = signal.find_peaks(d, height=d.max() * .12, distance=int(.14 * SR))
                for a, b in zip(pk, list(pk[1:]) + [len(x)]):
                    i = max(0, a - int(.008 * SR)); j = min(b - int(.01 * SR), i + int(.4 * SR)); c = x[i:j]
                    if len(c) > .06 * SR and np.abs(c).max() > .2: c = single(c); out.append(fade(c / np.abs(c).max(), .0005, .03))
            s.cache[key] = out
        return s.cache[key]
    def pick(s, name, rng):
        S = s.slices(name)
        if not S: return None
        k = int(rng.integers(len(S)))
        if len(S) > 1 and k == s.used.get(name): k = (k + 1 + int(rng.integers(len(S) - 1))) % len(S)     # never the same event twice in a row
        s.used[name] = k; c = S[k]; r = float(rng.uniform(.94, 1.06)); return signal.resample(c, int(len(c) / r), axis=0).astype(np.float32)   # and never at quite the same pitch
def put(bus, y, t, gain=1.0, pan=0.0):
    i = int(round(t * SR)); j = min(N, i + len(y))
    if j <= max(i, 0): return
    a = (np.clip(pan, -1, 1) + 1) * np.pi / 4; g = np.array([np.cos(a), np.sin(a)], np.float32) * np.sqrt(2) * gain; bus[max(i, 0):j] += (y * g)[max(0, -i):j - i]
def space(x, seed=5):
    """one outdoor place: no hall, a few early returns from the ground and the fence, each ear different"""
    rng = np.random.default_rng(seed); wet = np.zeros_like(x); lp = signal.butter(1, 3500, fs=SR, output='sos')
    for k, ms in enumerate((11, 17, 23, 31, 41, 53)):
        d = int(ms * SR / 1000); g = 10 ** ((-13 - 2.2 * k) / 20); ch = k % 2; wet[d:, ch] += g * x[:-d, 1 - ch if k % 3 == 0 else ch]
    return signal.sosfilt(lp, wet, axis=0).astype(np.float32)
SRC = {'shock': 'electric fence', 'arcing': 'electric fence', 'spark': 'electric fence', 'fence_hum': 'electric fence'}
def main(libd, stems, musicf, out, walkf=None, hands='model', wheref=None):
    os.makedirs(os.path.join(out, 'stems', 'parts'), exist_ok=True); L = Lib(libd, hands == 'rule'); ses = json.load(open(p('session.json'))); eye = json.load(open(p('eye.json')))
    old = {k: sf.read(os.path.join(stems, 'parts', k + '.wav'), dtype='float32')[0][:N] for k in ('feet', 'mouth', 'body', 'object')}; new = {k: np.zeros((N, 2), np.float32) for k in old}; keep = {k: np.ones(N, np.float32) for k in old}
    walk = json.load(open(walkf)) if walkf else {'spans': [], 'footfalls': []}; report = []
    def old_peak(part, a, b): return float(np.abs(old[part][int(a * SR):int(min(DUR, b) * SR)]).max()) if b > a else 0.0
    def bal(part, a, b):
        s = old[part][int(a * SR):int(b * SR)]; l, r = np.sqrt((s[:, 0] ** 2).mean() + 1e-12), np.sqrt((s[:, 1] ** 2).mean() + 1e-12); return float(np.clip((r - l) / (r + l) * 2, -1, 1))
    keepbed = {k: np.ones(N, np.float32) for k in old}
    def mute(part, a, b, bed=False):
        K = keepbed if bed else keep
        i, j = max(0, int((a - .02) * SR)), min(N, int(b * SR)); w = int(.02 * SR); K[part][i:j] = 0; K[part][max(0, i - w):i] = np.minimum(K[part][max(0, i - w):i], np.linspace(1, 0, min(w, i)))
        K[part][j:j + w] = np.minimum(K[part][j:j + w], np.linspace(0, 1, w)[:max(0, min(w, N - j))])
    HITS = sorted(c['t0'] for c in ses['clips'] if c.get('part') and c.get('peak_db', -99) > -24 and (c['class'] not in MAP or MAP[c['class']][1] == 'shot'))
    WH = Where(wheref, eye['shots']) if wheref else None; SEND = np.zeros((N, 2), np.float32); placed = {'seen': 0, 'unseen': 0}
    def sput(part, cls, y, t, gain, pan):
        """a sound goes where its source is on screen at that moment (the eye's track); only if the eye has no place for it does it fall back to the old guess"""
        if WH is None: return put(new[part], y, t, gain, pan)
        for lab in (SRC.get(cls, 'llama'), 'llama'):
            d, sd, ok = WH.place(y * gain, max(0, t), lab)
            if ok: break
        if not ok: placed['unseen'] += 1; return put(new[part], y, t, gain, pan)
        placed['seen'] += 1; i = int(round(max(0, t) * SR)); j = min(N, i + len(d)); new[part][i:j] += d[:j - i]; SEND[i:j] += sd[:j - i]
    def make_room(t):
        """a hit gets room: whatever is already sounding steps back 30 ms before it and returns after it has spoken"""
        i = int((t - .03) * SR); a, h, r = int(.03 * SR), int(.5 * SR), int(.3 * SR); g = np.concatenate([np.linspace(1, .35, a), np.full(h, .35), np.linspace(.35, 1, r)]).astype(np.float32)
        if i < 0: return
        for k in new: j = min(N, i + len(g)); new[k][i:j] *= g[:j - i, None]
    for c in sorted(ses['clips'], key=lambda c: c['t0']):
        cls = c['class']; part = c.get('part')
        if part is not None and ('peak_db' in c) and (cls not in MAP or MAP[cls][1] == 'shot') and c['peak_db'] > -24: make_room(c['t0'])
        if part is None or cls not in MAP: continue
        name, how = MAP[cls]; t0, t1 = c['t0'], c['t1']; rng = np.random.default_rng(zlib.crc32(f"{c['event']}-{cls}-{t0}".encode()))
        if not L.takes(name): report.append({'event': c['event'], 'class': cls, 'kept': 'stand-in (no take in the library)'}); continue
        if how == 'steps':
            e = env(old[part][int(t0 * SR):int(t1 * SR)], 4); d = np.maximum(0, np.diff(e, prepend=e[0]))
            if d.max() <= 0: continue
            pk, _ = signal.find_peaks(d, height=d.max() * .1, distance=int(.06 * SR)); on = t0 + pk / SR; insp = lambda t: any(sp_['from'] <= t <= sp_['to'] for sp_ in walk['spans'])
            on = np.array(sorted([t for t in on if not insp(t)] + [f for f in walk['footfalls'] if t0 - .3 <= f <= t1 + .3 and insp(f)]))    # where the eye saw the feet, its footfalls are the times; elsewhere the earlier placements
            lv = np.array([old_peak(part, t - .01, t + .08) for t in on]); lv = np.maximum(lv, np.median(lv) * .6); n0 = len(new[part].nonzero()[0])
            for t, g in zip(on, lv):
                y = L.pick(name, rng)
                if y is not None: sput(part, cls, y, t - .002, g * 1.15, bal(part, t, t + .08))
            mute(part, t0, t1 + .1); report.append({'event': c['event'], 'class': cls, 'voiced': name, 'events': int(len(on)), 'seen': sum(any(abs(t - f) < .03 for f in walk['footfalls']) for t in on)})
        elif how in ('slice', 'slice1'):
            on = c.get('onsets') or [t0]
            for t in on:
                y = L.pick(name, rng)
                if y is None: continue
                if how == 'slice1': y = fade(y[:int(max(.12, t1 - t0 + .08) * SR)], .002, .05)
                g = old_peak(part, t - .03, t + .25); sput(part, cls, y, t - .002, g * 1.1, bal(part, max(0, t - .03), t + .25))
            mute(part, t0, t1 + .08); report.append({'event': c['event'], 'class': cls, 'voiced': name, 'events': len(on)})
        elif how == 'shot':
            y = L.shot(name, int(rng.integers(2))); dur = t1 - t0 + TAIL.get(name, .4); nx = [h for h in HITS if h > t0 + .1]; dur = max(.15, min(dur, (nx[0] - t0 - .03) if nx else dur));   # a tail ends before the next hit arrives
            y = fade(y[:int(dur * SR)], .001, min(.5, dur / 3)); g = old_peak(part, t0 - .02, t1)
            if cls == 'spark': y = signal.sosfilt(signal.butter(2, 1500, 'hp', fs=SR, output='sos'), fade(y[:int(.3 * SR)], .001, .12), axis=0).astype(np.float32)
            sput(part, cls, y, t0 - .002, g * .45, bal(part, t0, t1) * .6); report.append({'event': c['event'], 'class': cls, 'voiced': name, 'peak': round(g, 3)})   # a hit keeps its stand-in whole (the attack proven on the frame) and gains the model's body and tail under it
        elif how == 'bed':
            x = L.takes(name)[0][0]; n = int((t1 - t0 + .3) * SR); reps = -(-n // len(x)); y = np.concatenate([x] * reps)[:n] if reps > 1 else x[:n]
            i = int(t0 * SR); e = env(old[part][i:i + n], 30); e = e / (e.max() + 1e-9); y = y[:len(e)] * e[:, None]; g = old_peak(part, t0, t1 + .3) / (np.abs(y).max() + 1e-9)
            sput(part, cls, y.astype(np.float32), t0, g * .6, 0.0); mute(part, t0, t1 + .3, bed=True); report.append({'event': c['event'], 'class': cls, 'voiced': name})
    for c in ses['clips']:                                                               # a stand-in that was not re-voiced is never silenced by a neighbour's tail
        if c.get('part') and (c['class'] not in MAP or MAP[c['class']][1] == 'shot'): keepbed[c['part']][max(0, int((c['t0'] - .02) * SR)):int((c['t1'] + .1) * SR)] = 1   # a bed never silences a hit's stand-in; a re-voiced run still does
    for k in old: kept = old[k] * (keep[k] * keepbed[k])[:, None]; new[k] += WH.follow(kept, ('electric fence', 'llama') if k == 'object' else 'llama') if WH is not None else kept                                     # what was not re-voiced stays as it was
    fx = sum(new.values())
    # distance: per shot, from the eye. wide = further: duller, a little lower, more of the place. close = dry and bright.
    far = signal.sosfilt(signal.butter(1, 9000, fs=SR, output='sos'), fx, axis=0).astype(np.float32) * 10 ** (-2.5 / 20); sp = space(fx); w = np.zeros(N, np.float32)
    for s in eye['shots']:
        if s.get('scale') == 'wide': w[int(s['t0'] * SR):int(s['t1'] * SR)] = 1
    w = signal.sosfiltfilt(signal.butter(1, 15, fs=SR, output='sos'), w).clip(0, 1)[:, None]
    fx2 = (1 - w) * (fx + .2 * sp) + w * (far + .55 * sp); fx2 = fx2.astype(np.float32)
    if WH is not None: fx2 = (fx + 1.5 * space(SEND) + .12 * sp).astype(np.float32)        # each sound already carries its own distance; the place hears what each one sends it
    # a breath before each hit: everything dips for 60 ms and is back, full, 4 ms before the hit lands, so the hit is heard as an arrival even inside another sound's tail
    dip = np.ones(N, np.float32); a, b = int(.06 * SR), int(.004 * SR); shape = np.concatenate([np.linspace(1, .25, a // 2), np.full(a - a // 2 - b, .25)]).astype(np.float32)
    for c in ses['clips']:
        if c.get('part') and 'peak_db' in c and c['peak_db'] > -24 and (c['class'] not in MAP or MAP[c['class']][1] == 'shot'):
            i = int(c['t0'] * SR) - a
            if i > 0: dip[i:i + len(shape)] = np.minimum(dip[i:i + len(shape)], shape)
    fx2 *= dip[:, None]
    # the place: a wind bed with highs, gated by the old air's own shape so its planned silences stay silent
    air_old, _ = sf.read(os.path.join(stems, 'air.wav'), dtype='float32'); air_old = air_old[:N]; W = L.takes('wind')
    if W:
        x = W[0][0]; xf = int(2 * SR); bed = np.zeros((N + len(x), 2), np.float32); i = 0; ramp = np.linspace(0, 1, xf, dtype=np.float32)[:, None]
        while i < N:
            y = x.copy(); y[:xf] *= ramp; y[-xf:] *= ramp[::-1]; bed[i:i + len(y)] += y; i += len(x) - xf
        bed = bed[:N]; g = np.zeros(N, np.float32)
        for c in ses['clips']:
            if c['event'] == 'air' and c['class'].startswith('wind'): g[int(c['t0'] * SR):int(c['t1'] * SR)] = 1
        e = env(air_old, 400); e = np.clip(e / (np.median(e[g > 0]) + 1e-9), 0, 1.4); g = signal.sosfiltfilt(signal.butter(1, 2, fs=SR, output='sos'), g * e).clip(0, 2)
        bed *= g[:, None]; ref = lufs(air_old[g > .5]); bed *= 10 ** ((ref - 3.0 - lufs(bed[g > .5])) / 20); air = (bed + air_old * 10 ** (-5 / 20)).astype(np.float32)
    else: air = air_old
    music, _ = sf.read(musicf, dtype='float32'); music = music[:N]; mix = fx2 + air + music; mix *= 10 ** ((-18.0 - lufs(mix)) / 20); g = float(10 ** ((-18.0 - lufs(fx2 + air + music)) / 20))
    master, _ = peak_limit(mix)
    for _ in range(2): k2 = 10 ** ((-18.0 - lufs(master)) / 20); mix = mix * k2; g *= float(k2); master, lim = peak_limit(mix)   # the limiter takes a little back: ask again
    for name, x in (('master', master), ('stems/effects', fx2 * g * lim[:, None]), ('stems/air', air * g * lim[:, None]), ('stems/music', music * g * lim[:, None])): sf.write(os.path.join(out, name + '.wav'), x, SR, subtype='PCM_24')
    for kpart in new: sf.write(os.path.join(out, 'stems', 'parts', kpart + '.wav'), new[kpart] * g * lim[:, None], SR, subtype='PCM_24')
    f, P = signal.welch(fx2.mean(1), SR, nperseg=8192); act = np.abs(fx2).max(1) > 1e-4
    stats = {'effects_share_above_8k_pct': round(float(100 * P[f > 8000].sum() / P.sum()), 1), 'effects_lr_corr': round(float(np.corrcoef(fx2[act, 0], fx2[act, 1])[0, 1]), 2), 'lufs': round(float(lufs(master)), 2), 'true_peak': round(float(true_peak_db(master)), 2),
             'placed_by_eye': placed, 'revoiced': sum('voiced' in r for r in report), 'no_take_passed': sorted({r['class'] for r in report if 'kept' in r}), 'kept_stand_in': sorted({c['class'] for c in ses['clips'] if c.get('part') and c['class'] not in MAP})}
    json.dump({'stats': stats, 'clips': report}, open(os.path.join(out, 'design.json'), 'w'), indent=1); print(stats)
if __name__ == '__main__': main(*sys.argv[1:8])
