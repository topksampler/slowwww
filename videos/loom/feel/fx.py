"""STAND-IN effects and air, synthesised (numpy/scipy only), one function per sound class, placed at the snapped event times.
These are placeholders for the MMAudio foley (feel/modal_foley.py), which has not been run. Every clip is marked stand_in: true.
  python3 -m feel.fx  -> raw/fx.wav, raw/air.wav, raw/parts/<part>.wav, raw/hits.json, session.json
v2: the eating (graze, tear, chew, swallow, head whip, bite) is rebuilt on measured motion (eat_motion.json), and second layers by body part are added
(feel/layers.py). Every new sound draws from its own generator seeded per clip; v1's eating sounds are still drawn from the shared generator and
discarded, so every other clip keeps v1's random stream and stays sample-identical."""
import json, os, zlib, numpy as np, soundfile as sf
from contextlib import contextmanager
from scipy import signal
from .paths import DUR, FPS, p
SR = 48000; N = int(DUR * SR); rng = np.random.default_rng(7)
# v3: REC, when set to {'cur': None, 'puts': []}, records every clip put on the effects bus with the event it belongs to (feel/v3.py uses it to keep
# hand clips the eye missed); RAW and SESSION let a run write somewhere other than raw/ and session.json. Neither changes a sample of the output.
REC = None; RAW = 'raw'; SESSION = 'session.json'
def rec_event(eid):
    if REC is not None: REC['cur'] = eid
def sos(kind, f, order=2): return signal.butter(order, f, kind, fs=SR, output='sos')
def filt(x, kind, f, order=2): return signal.sosfilt(sos(kind, f, order), x).astype(np.float32)
def clean(x): return filt(x, 'hp', 40, 4)                      # no sub-bass below 40 Hz
def noise(n): return rng.standard_normal(n).astype(np.float32)
def pink(n):
    X = np.fft.rfft(rng.standard_normal(n)); f = np.arange(len(X)); f[0] = 1; y = np.fft.irfft(X / np.sqrt(f), n); return (y / (y.std() + 1e-9)).astype(np.float32)
def adsr(n, a, d):
    t = np.arange(n) / SR; e = np.minimum(1, t / max(a, 1e-4)) * np.exp(-np.maximum(0, t - a) / max(d, 1e-4)); return e.astype(np.float32)
def norm(x, peak_db): return (x / (np.abs(x).max() + 1e-9) * 10 ** (peak_db / 20)).astype(np.float32)
def loud(y):
    k = signal.sosfilt(np.array([[1.53512485958697, -2.69169618940638, 1.19839281085285, 1.0, -1.69065929318241, 0.73248077421585], [1.0, -2.0, 1.0, 1.0, -1.99004745483398, 0.99007225036621]]), y.astype(np.float64))
    e = k ** 2; w = min(len(e), int(.4 * SR)); c = np.concatenate([[0], np.cumsum(e)]); m = ((c[w:] - c[:-w]) / w).max() if len(e) > w else e.mean()
    return -0.691 + 10 * np.log10(2 * m + 1e-14)                     # loudest 400 ms, as a centred stereo clip would measure
def at_lufs(y, target): return (y * 10 ** ((target - loud(y)) / 20)).astype(np.float32)
# loudness of each class at its loudest 400 ms, in LUFS, as it should sit in the final mix (stand-in levels)
LOUD = {('shock', 3): -10, ('shock', 2): -15, ('spark', 2): -15, ('spark', 1): -26, ('arcing', 3): -12, ('body_thud', 2): -13, ('body_thud', 1): -26, ('land_thud', 1): -27,
        ('crash', 3): -10, ('dust', 2): -22, ('dust', 3): -15, ('launch', 3): -10, ('ting', 1): -27, ('flame_burst', 3): -10, ('crumble_ash', 1): -26, ('lip_smack', 1): -29,
        ('bite', 3): -26, ('fence_hum', 2): -24, ('head_shake', 1): -26, ('stamp', 1): -24, ('hop', 1): -32, ('sniff_graze', 1): -31, ('chew', 1): -29, ('grumble', 1): -27,
        ('drag_scrape', 2): -25, ('head_lift', 1): -28}
LOUD.update({('graze', 1): None, ('tear', 1): -29.6, ('chew_close', 1): None, ('swallow', 1): -32.6, ('head_whip', 1): -35.6, ('ear_flutter', 1): -38.6,
             ('chomp', 3): -25.6, ('foot_shuffle', 1): -39, ('snort', 1): -32, ('scrabble', 1): -33, ('breath', 1): -33, ('wobble', 1): -30,
             ('eager_mouth', 1): -26, ('sit_thump', 1): -32, ('sigh', 1): -34})
# v2 levels are pre-mix like the rest; the mix adds v1's master gain (+5.58 dB), so final = raw + 5.6. None: the level is set on the whole run instead
GAIN_V1 = 5.58
@contextmanager
def own_rng(tag):
    """a generator for one clip only, seeded from its tag, so adding or changing this clip moves no other clip's noise."""
    global rng; keep = rng; rng = np.random.default_rng(zlib.crc32(tag.encode())); 
    try: yield
    finally: rng = keep
def pan2(x, pn):
    a = (np.clip(pn, -1, 1) + 1) * np.pi / 4; return np.stack([x * np.cos(a), x * np.sin(a)], 1)
class Bus:
    def __init__(self): self.x = np.zeros((N, 2), np.float32)
    def put(self, y, t, pn=0.0):
        i = int(round(t * SR)); y = pan2(y, pn) if y.ndim == 1 else y; j = min(N, i + len(y))
        if REC is not None and REC.get('bus') is self: REC['puts'].append((REC['cur'], i, y.copy()))
        if i < N and j > max(i, 0): self.x[max(i, 0):j] += y[max(0, -i):j - i]
# ---------- motion curve (24 fps), for step rate and drag level ----------
M = json.load(open(p('motion24.json'))); MOT = np.array(M['motion']); MT = np.arange(len(MOT)) / FPS
MN = np.clip(MOT / (np.percentile(MOT[MOT > 0], 90) + 1e-6), 0, 1.5)
def motion_at(t): return float(np.interp(t, MT, signal.medfilt(MN, 5)))
# ---------- sound classes ----------
def crackle(dur, density, bright=1500.0):
    n = int(dur * SR); y = np.zeros(n, np.float32); k = rng.poisson(density * dur)
    pos = rng.integers(0, max(1, n - 200), k); amp = (rng.uniform(.3, 1, k) * (1 + np.minimum(rng.pareto(3, k), 3))).astype(np.float32)
    y[pos] = amp * rng.choice([-1, 1], k); grain = noise(96) * np.exp(-np.arange(96) / 18).astype(np.float32)
    return filt(np.convolve(y, grain)[:n], 'hp', bright, 2)
def buzz(dur, f0):
    t = np.arange(int(dur * SR)) / SR; ph = 2 * np.pi * f0 * t + 0.3 * np.sin(2 * np.pi * 7 * t)
    saw = sum(np.sin(k * ph) / k for k in range(1, 30)).astype(np.float32); flick = (rng.random(len(t) // 480 + 1) > 0.25).repeat(480)[:len(t)].astype(np.float32)
    flick = filt(flick, 'lp', 200); return filt(saw * (0.5 + flick), 'bp', [50, 3000])
def shock(weight, until=None):
    """until: the contact breaks (the llama is thrown off) this many seconds after the crack, and the current stops with it."""
    d = {1: .18, 2: .45, 3: 1.1}[weight] if until is None else until; n = int(d * SR)
    c = crackle(d, 900 * weight); b = buzz(d, [0, 120, 100, 60][weight]); e = adsr(n, .002, d * .45)
    snap = np.zeros(n, np.float32); snap[:240] = noise(240) * np.exp(-np.arange(240) / 40)      # the instant crack
    y = (0.9 * c + 0.6 * b) * e + 2.0 * filt(snap, 'hp', 800); y = np.tanh(2.5 * y / (np.abs(y).max() + 1e-9))
    if until is not None: y = y * np.minimum(1, (d - np.arange(n) / SR) / .02).clip(0, 1)
    return clean(norm(y, {1: -14, 2: -6, 3: -1}[weight]))
def arcing(dur, weight=3):
    n = int(dur * SR); t = np.arange(n) / SR; c = crackle(dur, 2500, 1200); b = buzz(dur, 100)
    surge = 0.6 + 0.4 * np.abs(filt(noise(n), 'lp', 3)) / 0.05; surge = np.clip(surge / surge.max(), .4, 1)
    e = np.minimum(1, t / .01) * np.minimum(1, (dur - t) / .15)
    y = (0.8 * c + 0.7 * b) * surge * e; y = np.tanh(2.5 * y / (np.abs(y).max() + 1e-9)) * e
    return clean(norm(y, -4))
def thud(weight, body=1.0):
    d = .25 + .25 * weight; n = int(d * SR); t = np.arange(n) / SR
    f = 50 + 110 * np.exp(-t / .04); s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / (.07 + .04 * weight))
    hit = filt(noise(n), 'lp', 900) * np.exp(-t / .03); y = s + 0.6 * hit
    return clean(norm(y, {1: -16, 2: -6, 3: -2}[weight] + 20 * np.log10(body)))
def dust(dur, level_db):
    n = int(dur * SR); t = np.arange(n) / SR; y = filt(pink(n), 'bp', [200, 2500]) * np.exp(-t / (dur / 3)) * np.minimum(1, t / .02)
    return clean(norm(y, level_db))
def step(level_db, heavy=False):
    n = int(.09 * SR); t = np.arange(n) / SR
    click = filt(noise(n), 'bp', [1200, 5000]) * np.exp(-t / .006); tap = np.sin(2 * np.pi * (110 if heavy else 180) * t) * np.exp(-t / .02)
    grit = filt(noise(n), 'bp', [400, 2500]) * np.exp(-t / .03)
    return at_lufs(clean(0.7 * click + (0.9 if heavy else 0.4) * tap + 0.5 * grit), level_db)
def steps(bus, t0, t1, base_db, rate=(1.6, 4.2), heavy=False, gallop=False, pn=0.0):
    t = t0; k = 0
    while t < t1:
        m = motion_at(t); r = rate[0] + (rate[1] - rate[0]) * min(1, m)
        lv = base_db - 8 + 8 * min(1, m) + rng.uniform(-2, 2)
        if gallop:
            for off in (0, .07, .14): bus.put(step(lv - (0 if off == 0 else 3), True), t + off, pn)
            t += 1 / r
        else:
            bus.put(step(lv, heavy), t, pn + (0.05 if k % 2 else -0.05)); t += (1 / r) * rng.uniform(.9, 1.1)
        k += 1
def drag(dur, level_db, t0):
    n = int(dur * SR); tt = t0 + np.arange(n) / SR; lv = np.interp(tt, MT, signal.medfilt(MN, 9)).astype(np.float32)
    y = filt(pink(n), 'bp', [300, 3000]) * (0.15 + lv) * np.minimum(1, (tt - t0) / .1) * np.minimum(1, (t0 + dur - tt) / .2)
    y += 0.3 * crackle(dur, 30, 2500) * lv                                          # grit and pebbles
    return clean(norm(y, level_db))
def launch(dur):
    n = int(dur * SR); t = np.arange(n) / SR
    boom = np.sin(2 * np.pi * np.cumsum(45 + 80 * np.exp(-t / .06)) / SR) * np.exp(-t / .25)
    puff = filt(noise(n), 'lp', 2500) * np.exp(-t / .12)
    fc = 200 * (15 ** (t / dur)); y = np.zeros(n, np.float32); w = noise(n); blk = 2400
    for i in range(0, n, blk):                                                        # noise sweep rising
        f = fc[i]; y[i:i + blk] = signal.sosfilt(sos('bp', [f * .7, min(f * 1.6, 20000)]), w[max(0, i - 4800):i + blk])[-len(y[i:i + blk]):]
    rise = np.minimum(1, t / .15) * np.exp(-t / (dur * .45))
    return clean(norm(1.2 * boom + 1.0 * puff + 0.7 * y * rise, -1))
def ting():
    n = int(1.2 * SR); t = np.arange(n) / SR; y = (np.sin(2 * np.pi * 2637 * t) + .4 * np.sin(2 * np.pi * 5274 * t) + .2 * np.sin(2 * np.pi * 3951 * t)) * np.exp(-t / .22) * np.minimum(1, t / .002)
    return norm(y, -18).astype(np.float32)
def flame(dur=1.4):
    n = int(dur * SR); t = np.arange(n) / SR; wh = filt(noise(n), 'lp', 3000) * np.minimum(1, t / .004) * np.exp(-t / .35)
    roar = filt(pink(n), 'bp', [80, 900]) * np.exp(-t / .6); c = crackle(dur, 400, 1500) * np.exp(-t / .5)
    return clean(norm(1.0 * wh + 0.8 * roar + 0.6 * c, -1.5))
def crumble(dur, level_db):
    n = int(dur * SR); t = np.arange(n) / SR; y = crackle(dur, 120, 1800) * (0.3 + 0.7 * np.exp(-t / dur)) + 0.3 * filt(pink(n), 'bp', [300, 2000]) * np.exp(-t / .8)
    return clean(norm(y, level_db))
def smack(level_db):
    n = int(.12 * SR); t = np.arange(n) / SR; y = filt(noise(n), 'bp', [700, 4000]) * np.exp(-t / .008) + 0.5 * filt(noise(n), 'bp', [300, 1200]) * np.exp(-np.abs(t - .05) / .006)
    return clean(norm(y, level_db))
def chew(dur, level_db, rate=2.6):
    n = int(dur * SR); y = np.zeros(n, np.float32); t = 0.1
    while t < dur - .1:
        g = filt(noise(int(.06 * SR)), 'bp', [500, 2500]) * np.exp(-np.arange(int(.06 * SR)) / SR / .012); i = int(t * SR); y[i:i + len(g)] += g[:n - i] * rng.uniform(.5, 1); t += 1 / rate * rng.uniform(.85, 1.15)
    return clean(norm(y, level_db))
def sniff(dur, level_db):
    n = int(dur * SR); t = np.arange(n) / SR; am = np.clip(np.sin(2 * np.pi * 3 * t), 0, 1) ** 2
    return clean(norm(filt(noise(n), 'bp', [1500, 6000]) * am * np.minimum(1, (dur - t) / .2), level_db))
def flutter(level_db, dur=.35):
    n = int(dur * SR); t = np.arange(n) / SR; am = (0.5 + 0.5 * np.sin(2 * np.pi * 18 * t)) * np.exp(-t / .12) * np.minimum(1, t / .002)
    return clean(norm(filt(noise(n), 'bp', [400, 3000]) * am, level_db))
def grumble(dur, level_db):
    n = int(dur * SR); t = np.arange(n) / SR; f = 110 + 15 * np.sin(2 * np.pi * .7 * t); ph = 2 * np.pi * np.cumsum(f) / SR
    v = sum(np.sin(k * ph) / k for k in range(1, 12)) * (0.5 + 0.5 * np.clip(np.sin(2 * np.pi * .6 * t), 0, 1))
    y = filt(v.astype(np.float32), 'bp', [90, 1500]) * np.minimum(1, t / .2) * np.minimum(1, (dur - t) / .3)
    return clean(norm(y, level_db))
def hum(dur, level_db):
    n = int(dur * SR); t = np.arange(n) / SR; h = buzz(dur, 100) * 0.4; y = h * np.minimum(1, t / .05) * np.minimum(1, (dur - t) / .1)
    for tk in np.arange(.15, dur, .5):                                                # ticking relay
        i = int(tk * SR); g = filt(noise(480), 'hp', 2000) * np.exp(-np.arange(480) / 60); y[i:i + 480] += 3 * g[:n - i]
    return clean(norm(y, level_db))
# ---------- v2: eating and layers (each called inside own_rng) ----------
def grain(n_ms, lo, hi, tau_ms):
    n = int(n_ms * SR / 1000); return (filt(noise(n), 'bp', [lo, hi]) * np.exp(-np.arange(n) / SR / (tau_ms / 1000))).astype(np.float32)
def crunch(full=False, side=0):
    """one chew: a cluster of 4-8 tiny grains in 1-5 kHz over 60-90 ms (no two alike) plus a soft low jaw knock (150-300 Hz, 30 ms).
    side alternates the weight a little, like the jaw going left then right; full is a slower, fuller chew."""
    d = rng.uniform(.075, .09) if full else rng.uniform(.06, .08); n = int((d + .03) * SR); y = np.zeros(n, np.float32)
    k = int(rng.integers(6, 9) if full else rng.integers(4, 8)); pos = np.sort(rng.beta(1.3, 2.2, k) * d)
    for t in pos:
        f = rng.uniform(1000, 4200); g = grain(rng.uniform(4, 9), f, min(f * rng.uniform(1.3, 1.8), 5000), rng.uniform(1.2, 3.0)) * rng.uniform(.4, 1)
        i = int(t * SR); y[i:i + len(g)] += g[:n - i] * rng.choice([-1, 1])
    m = int(.03 * SR); tt = np.arange(m) / SR; f0 = (175 if side == 0 else 235) * rng.uniform(.9, 1.1)
    knock = np.sin(2 * np.pi * f0 * tt) * np.minimum(1, tt / .002) * np.exp(-tt / .009)
    y[:m] += (0.55 if full else 0.4) * knock * np.abs(y).max() / (np.abs(knock).max() + 1e-9)
    return clean(y * (1.0 if side == 0 else 0.82))
def rustle(dur, strength=1.0):
    """dry grass rustle burst on a tug: crackle of dry blades plus a little band noise, sharp start."""
    n = int(dur * SR); t = np.arange(n) / SR; e = np.minimum(1, t / .004) * np.exp(-t / (dur / 2.2)) * np.minimum(1, (dur - t) / .03)
    c = crackle(dur, 380, 2200); b = filt(pink(n), 'bp', [900, 4500]); snap = np.zeros(n, np.float32)
    for tp in np.sort(rng.uniform(0, .012, 4)):                        # the blades give at once: a crisp front
        f = rng.uniform(1800, 5000); g = grain(rng.uniform(3, 6), f, min(f * 1.6, 8000), rng.uniform(1, 2.2)) * rng.uniform(.6, 1); i = int(tp * SR); snap[i:i + len(g)] += g
    y = c / (np.abs(c).max() + 1e-9) + .35 * b / (np.abs(b).max() + 1e-9); y = y * e + 1.4 * snap / (np.abs(snap).max() + 1e-9)
    return clean(y * strength)
def short_sniff():
    n = int(.2 * SR); y = np.zeros(n, np.float32)
    for k, t in enumerate((0.0, .095)):
        m = int(.055 * SR); w = np.sin(np.pi * np.arange(m) / m) ** 2; g = filt(noise(m), 'bp', [1600, 5200]) * w * (1 if k == 0 else .75); i = int(t * SR); y[i:i + m] += g
    return clean(y)
def rip(dur=.2):
    """a dry fibrous rip: a run of fibre snaps that thickens then stops dead, over a torn band."""
    n = int(dur * SR); t = np.arange(n) / SR; y = np.zeros(n, np.float32); k = 70; pos = np.sort(rng.beta(2.2, 1.2, k) * dur * .92)
    for tp in pos:
        f = rng.uniform(800, 4500); g = grain(rng.uniform(2, 5), f, min(f * 1.6, 7000), rng.uniform(.6, 1.6)) * rng.uniform(.3, 1); i = int(tp * SR); y[i:i + len(g)] += g[:n - i]
    tear = filt(noise(n), 'bp', [700, 3500]) * (np.abs(filt(noise(n), 'lp', 60)) * 8).clip(0, 1) * (t / dur) ** 1.5
    e = np.minimum(1, (dur - t) / .006); return clean((y + .4 * tear) * e)
def gulp():
    n = int(.16 * SR); t = np.arange(n) / SR; f = 320 * (140 / 320) ** np.minimum(1, t / .07)
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.minimum(1, t / .006) * np.exp(-t / .035)
    click = np.zeros(n, np.float32); m = int(.006 * SR); click[:m] = filt(noise(m), 'bp', [900, 2800]) * np.hanning(m)
    i = int(.07 * SR); m2 = int(.06 * SR); bl = np.sin(2 * np.pi * 190 * np.arange(m2) / SR) * np.hanning(m2) * .35; body[i:i + m2] += bl
    return clean(body + .5 * click)
def whoosh(dur=.24):
    n = int(dur * SR); t = np.arange(n) / SR; w = noise(n); y = np.zeros(n, np.float32); blk = 960; env = np.sin(np.pi * t / dur) ** 1.5
    for i in range(0, n, blk):
        fc = 500 + 1500 * np.sin(np.pi * i / n); seg = signal.sosfilt(sos('bp', [fc * .6, fc * 1.6]), w[max(0, i - 2400):i + blk])[-len(y[i:i + blk]):]; y[i:i + blk] = seg
    return clean(y * env)
def chomp():
    """a wet eager chomp, 80 ms: jaw clap, then a leaf crunch, a little wet smack on top."""
    n = int(.08 * SR); t = np.arange(n) / SR; y = np.zeros(n, np.float32)
    clap = filt(noise(n), 'bp', [400, 1800]) * np.exp(-t / .006) + .8 * np.sin(2 * np.pi * 220 * t) * np.exp(-t / .012)
    for tp in np.sort(rng.uniform(.01, .055, 7)):
        f = rng.uniform(1500, 5000); g = grain(rng.uniform(4, 8), f, min(f * 1.5, 7500), rng.uniform(1.5, 3)) * rng.uniform(.5, 1); i = int(tp * SR); y[i:i + len(g)] += g[:n - i]
    wet = filt(noise(n), 'bp', [2000, 4500]) * np.exp(-np.abs(t - .03) / .004)
    out = clap / (np.abs(clap).max() + 1e-9) + .8 * y / (np.abs(y).max() + 1e-9) + .35 * wet / (np.abs(wet).max() + 1e-9)
    return clean(out * np.minimum(1, (t[-1] - t) / .004 + 1e-3))
def breaths(dur, rate0, rate1, lo=400, hi=2200, strain=0.0):
    """breaths out at a rate rising from rate0 to rate1 (panting at the end); strain adds a voiced edge."""
    n = int(dur * SR); y = np.zeros(n, np.float32); t = .05
    while t < dur - .15:
        r = rate0 + (rate1 - rate0) * t / dur; m = int(min(.6 / r, .35) * SR); w = np.sin(np.pi * np.arange(m) / m) ** 2 * np.exp(-np.arange(m) / m)
        g = filt(noise(m), 'bp', [lo, hi]) * w
        if strain: g += strain * np.sin(2 * np.pi * 140 * np.arange(m) / SR) * w * .3
        i = int(t * SR); y[i:i + m] += g[:n - i] * rng.uniform(.7, 1); t += 1 / r * rng.uniform(.9, 1.1)
    return clean(y)
def inhale(dur):
    n = int(dur * SR); t = np.arange(n) / SR; e = (t / dur) ** 1.6 * np.minimum(1, (dur - t) / .03)
    return clean(filt(noise(n), 'bp', [700, 3000]) * e + .25 * filt(noise(n), 'bp', [2500, 5000]) * e)
def sigh(dur):
    n = int(dur * SR); t = np.arange(n) / SR; e = np.minimum(1, t / .08) * np.exp(-t / (dur / 2.5)) * np.minimum(1, (dur - t) / .1)
    f = 130 * (1 - .2 * t / dur); v = np.sin(2 * np.pi * np.cumsum(f) / SR) * .15
    return clean(filt(noise(n), 'bp', [300, 1800]) * e + v * e)
def snort():
    n = int(.22 * SR); t = np.arange(n) / SR; e = np.minimum(1, t / .003) * np.exp(-t / .05)
    flap = 0.6 + 0.4 * np.sin(2 * np.pi * 32 * t); return clean(filt(noise(n), 'bp', [350, 2600]) * e * flap)
def scrape(level_db):
    n = int(.12 * SR); t = np.arange(n) / SR; y = filt(pink(n), 'bp', [500, 3500]) * np.minimum(1, t / .005) * np.exp(-t / .04) + .6 * crackle(.12, 200, 2500) * np.exp(-t / .05)
    return at_lufs(clean(y), level_db)
def peaks_of(t, v, gap, prom):
    v = np.convolve(v, [.25, .5, .25], 'same'); k, _ = signal.find_peaks(v, distance=max(1, int(gap * FPS)), prominence=prom * (v.max() - np.median(v) + 1e-9)); return [float(t[i]) for i in k]
# ---------- air ----------
def wind(t0, t1, level_db, bright=700):
    n = int((t1 - t0) * SR); t = np.arange(n) / SR
    g = 0.7 + 0.3 * np.sin(2 * np.pi * .07 * t + 1) + 0.15 * np.sin(2 * np.pi * .23 * t)
    L = filt(filt(pink(n), 'lp', bright), 'hp', 60, 4) * g; R = filt(filt(pink(n), 'lp', bright), 'hp', 60, 4) * g
    fade = np.minimum(1, np.minimum(t / .8, (t1 - t0 - t) / .8)); y = np.stack([L * fade, R * fade], 1)
    return (y / (np.sqrt((y ** 2).mean()) + 1e-9) * 10 ** (level_db / 20)).astype(np.float32)
def crickets(t0, t1, level_db):
    n = int((t1 - t0) * SR); y = np.zeros((n, 2), np.float32)
    for k, (f, rate, pn) in enumerate([(4300, 1.9, -.6), (4700, 2.3, .5), (3900, 1.4, .1)]):
        c = np.zeros(n, np.float32); tt = rng.uniform(0, .5)
        while tt < (t1 - t0) - .2:
            for j in range(3):
                i = int((tt + j * .045) * SR); m = int(.025 * SR); s = np.sin(2 * np.pi * f * np.arange(m) / SR) * np.hanning(m); c[i:i + m] += s[:n - i]
            tt += 1 / rate * rng.uniform(.9, 1.1)
        y += pan2(c, pn) * (0.7 ** k)
    t = np.arange(n) / SR; fade = np.minimum(1, np.minimum(t / .8, (t1 - t0 - t) / .8))[:, None]
    y = y * fade; return (y / (np.sqrt((y ** 2).mean()) + 1e-9) * 10 ** (level_db / 20)).astype(np.float32)
def space(t0, t1, level_db):
    n = int((t1 - t0) * SR); t = np.arange(n) / SR; y = filt(filt(pink(n), 'lp', 250), 'hp', 45, 4)
    c = crackle(t1 - t0, 6, 2000) * 0.08; z = np.stack([y + c, y * .9 + c], 1); fade = np.minimum(1, np.minimum(t / .3, (t1 - t0 - t) / .3))[:, None]
    return (z * fade / (np.sqrt((y ** 2).mean()) + 1e-9) * 10 ** (level_db / 20)).astype(np.float32)
# ---------- v2 placement: the eating ----------
EM = json.load(open(p('eat_motion.json'))) if os.path.exists(p('eat_motion.json')) else None
BITE_T = 110.45; GRAZE_FINAL = -27.0; CHEW_FINAL = -19.0             # chew: -19 on the 3 s span reads about -20 short-term after the mix
def lufs_span(y, a, b):
    from loom.dsp import lufs
    return lufs(pan2(y[int(a * SR):int(b * SR)], 0.0), gate=False)          # as it sits on the bus, panned centre (a mono array reads 3 dB hot)
def eat_wide_and_close(fx, clip, clips):
    """graze 12.3-14.3 (wide, far: about -27 final), tear at the measured head lift, chew per measured jaw cycle (close mic, about -20 final),
    swallow snapped to the mouth opening, head whip at the measured whip peak."""
    wh = EM['wide_head']; tug = EM['wide_head']['tugs']; ht = np.array(wh['t']); hv = np.array(wh['motion'])
    g = np.zeros(N, np.float32)                                         # the graze run is levelled as a whole
    for k, t in enumerate(tug):
        s = float(np.interp(t, ht, hv)); s = 0.55 + 0.45 * min(1, s / 25)
        with own_rng(f'e06:rustle:{k}'): y = rustle(.32, s)
        i = int(t * SR); g[i:i + len(y)] += y
    for k, t in enumerate((12.58, 12.99, 13.42)):                      # short sniffs between tugs, soft enough that the next tug still stands out
        with own_rng(f'e06:sniff:{k}'): y = short_sniff() * .3
        i = int(t * SR); g[i:i + len(y)] += y
    g *= 10 ** ((GRAZE_FINAL - GAIN_V1 - lufs_span(g, 12.3, 14.3)) / 20)
    rec_event('e06'); fx.put(g, 0.0, .05); build_parts_put('mouth', g, .05)
    clips.append({'event': 'e06', 'class': 'graze', 'part': 'mouth', 't0': round(tug[0], 3), 't1': 14.3, 'onsets': tug, 'sniffs': [12.58, 12.99, 13.42], 'stand_in': True})
    with own_rng('e06:tear'): y = rip(.2)
    clip(fx, y, EM['head_lift_peak'], 'e06', 'tear', part='mouth')
    # chew: one crunch per measured jaw cycle; the first two are the slow full ones after the eyes-closed moment
    jaw = EM['close_mouth']['jaw_cycles']; c = np.zeros(N, np.float32); cr = np.zeros(N, np.float32)
    for k, t in enumerate(jaw):
        full = k < 2 or (k + 1 < len(jaw) and jaw[k + 1] - t > .5)
        with own_rng(f'e07:chew:{k}'): y = crunch(full, k % 2)
        i = int(t * SR); c[i:i + len(y)] += y * (1.0 if full else .85)
    c *= 10 ** ((CHEW_FINAL - GAIN_V1 - lufs_span(c, 14.9, 17.9)) / 20)
    rec_event('e07'); fx.put(c, 0.0, 0.0); build_parts_put('mouth', c, 0.0)
    clips.append({'event': 'e07', 'class': 'chew_close', 'part': 'mouth', 't0': round(jaw[0], 3), 't1': round(jaw[-1] + .12, 3), 'onsets': jaw, 'stand_in': True})
    with own_rng('e07:swallow'): y = gulp()
    clip(fx, y, EM['mouth_open'] - .17, 'e07', 'swallow', part='mouth')
    with own_rng('e07:whip'): y = whoosh(.24)
    clip(fx, y, EM['head_whip_peaks'][0] - .08, 'e07', 'head_whip', pn=.3, part='body')
    with own_rng('e07:ears'): y = flutter(-30, .2)
    clip(fx, y, EM['head_whip_peaks'][0] + .02, 'e07', 'ear_flutter', pn=.35, part='body')
_PARTS = {}
def build_parts_put(part, y, pn): _PARTS[part].put(y, 0.0, pn)
def added_layers(fx, clip, clips):
    """second layers by part (feel/layers.py), each 6-10 dB under the part in view that leads, or at the run level where it is the only sound."""
    P = json.load(open(p('part_motion.json'))); pt = np.arange(len(P['feet'])) / FPS; fe = np.array(P['feet'])
    loc = P['local_stretches'][0]['parts']['feet']; lt = np.array(loc['t']); lv = np.array(loc['motion'])
    for k, t in enumerate([x for x in peaks_of(lt, lv, .12, .25) if 12.1 <= x <= 14.4]):
        with own_rng(f'e39:{k}'): y = step(-39 + (2 if k == 0 else 0))
        clip(fx, y, t - .02, 'e39', 'foot_shuffle', pn=-.05)
    with own_rng('e40'): build.multi(fx, steps, 'e40', 'hoof_steps', 22.75, 25.25, -30, pn=.15)
    with own_rng('e41'): y = snort()
    clip(fx, y, 45.12, 'e41', 'snort')
    with own_rng('e42'): build.multi(fx, steps, 'e42', 'hoof_steps', 52.3, 53.6, -30, pn=-.2)
    m = (pt >= 81.6) & (pt <= 85.55)
    for k, t in enumerate(peaks_of(pt[m], fe[m], .18, .2)):
        with own_rng(f'e43:{k}'): y = scrape(-33 + float(np.random.default_rng(k).uniform(-1.5, 1.5)))
        clip(fx, y, t, 'e43', 'scrabble', pn=-.25)
    with own_rng('e44'): y = breaths(85.85 - 83.8, 1.6, 4.0, strain=.8) * np.minimum(1, (85.85 - 83.8 - np.arange(int((85.85 - 83.8) * SR)) / SR) / .05).clip(0, 1)
    clip(fx, y, 83.8, 'e44', 'breath', pn=-.2)
    with own_rng('e46'): y = flutter(-30, .5)
    clip(fx, y, 104.78, 'e46', 'wobble')
    with own_rng('e47'): y = inhale(110.35 - 109.4)
    clip(fx, y, 109.4, 'e47', 'eager_mouth', pn=.1)
    with own_rng('e48'): y = thud(1)
    clip(fx, y, 111.12, 'e48', 'sit_thump')
    with own_rng('e49'): y = sigh(.75)
    clip(fx, y, 111.95, 'e49', 'sigh')
# ---------- placement ----------
def build():
    ev = {e['id']: e for e in json.load(open(p('events.json')))}; fx = Bus(); air = Bus(); clips = []; hits = []
    if REC is not None: REC['bus'] = fx
    parts = {k: Bus() for k in ('feet', 'mouth', 'body', 'object')}; _PARTS.clear(); _PARTS.update(parts)
    class Tee:                                                         # the effects bus, and the same samples on the clip's part bus
        def __init__(self, part): self.part = part
        def put(self, y, t, pn=0.0): fx.put(y, t, pn); parts[self.part].put(y, t, pn)
    def clip(bus, y, t, eid, cls, pn=0.0, part=None):
        rec_event(eid)
        key = (cls, ev[eid]['weight'])
        if key not in LOUD: print('no loudness for', key)
        elif LOUD[key] is not None: y = at_lufs(y, LOUD[key])
        part = part or ev[eid].get('part', 'object'); (Tee(part) if bus is fx else bus).put(y, t, pn)
        clips.append({'event': eid, 'class': cls, 'part': part, 't0': round(t, 3), 't1': round(t + len(y) / SR, 3), 'peak_db': round(float(20 * np.log10(np.abs(y).max() + 1e-9)), 1), 'stand_in': True})
    def multi(bus, fn, eid, cls, *a, part=None, **k):
        rec_event(eid)
        part = part or ev[eid].get('part', 'object'); fn(Tee(part) if bus is fx else bus, *a, **k); clips.append({'event': eid, 'class': cls, 'part': part, 't0': a[0], 't1': a[1], 'stand_in': True})
    build.multi = multi
    T = lambda i: ev[i]['t0']
    # air beds (levels are pre-mix; the console sets the final level)
    for t0, t1, kind in [(1.9, 75.0, 'wind'), (76.9, 87.4, 'wind'), (88.4, 92.2, 'space'), (92.2, 102.2, 'crickets'), (102.3, 118.75, 'wind_morning')]:
        y = {'wind': lambda: wind(t0, t1, -30), 'wind_morning': lambda: wind(t0, t1, -30, 1000), 'space': lambda: space(t0, t1, -42), 'crickets': lambda: crickets(t0, t1, -36) + wind(t0, t1, -42, 400)}[kind]()
        air.put(y, t0); clips.append({'event': 'air', 'class': kind, 't0': t0, 't1': t1, 'stand_in': True})
    # runs
    multi(fx, steps, 'e05', 'hoof_steps', 6.0, 12.0, -30, pn=-.3)
    sniff(2.4, -30); chew(3.9, -28)                                   # v1's eating: drawn to keep the shared random stream, not placed
    eat_wide_and_close(fx, clip, clips)
    multi(fx, steps, 'e08', 'hoof_steps', 18.5, 21.5, -30, pn=.2)
    clip(fx, flutter(-34, .2), T('e09'), 'e09', 'hop'); clip(fx, thud(1), T('e10'), 'e10', 'land_thud')
    clip(fx, flutter(-20), T('e11'), 'e11', 'head_shake')
    for k, tt in enumerate([37.1, 37.6, 38.1]): clip(fx, smack(-26 + 2 * (k == 1)), tt, 'e12', 'lip_smack')
    clip(fx, hum(1.4, -20), 41.0, 'e13', 'fence_hum')
    clip(fx, flutter(-22), T('e14'), 'e14', 'head_shake'); clip(fx, step(-24, True), T('e14') + .25, 'e14', 'stamp', part='feet')
    multi(fx, steps, 'e15', 'gallop', 46.0, 47.3, -24, rate=(2.6, 3.2), gallop=True, pn=.4)
    multi(fx, steps, 'e16', 'gallop', 47.6, 49.8, -23, rate=(2.6, 3.2), gallop=True, pn=-.1)
    clip(fx, shock(3, T('e18') - T('e17') - .06), T('e17'), 'e17', 'shock'); clip(fx, thud(2), T('e18'), 'e18', 'body_thud'); clip(fx, dust(1.2, -16), T('e18') + .01, 'e18', 'dust')
    clip(fx, shock(2), T('e19'), 'e19', 'spark'); clip(fx, grumble(3.0, -24), 55.0, 'e20', 'grumble')
    multi(fx, steps, 'e21', 'gallop', 61.4, 62.0, -22, rate=(3.0, 3.6), gallop=True, pn=-.3)
    clip(fx, shock(3, T('e23') - T('e22') - .1), T('e22'), 'e22', 'shock'); clip(fx, thud(2), T('e23'), 'e23', 'body_thud')
    clip(fx, shock(3), T('e24'), 'e24', 'shock'); clip(fx, arcing(.7), T('e24') + .3, 'e24', 'arcing')
    clip(fx, thud(2), T('e25'), 'e25', 'body_thud'); clip(fx, dust(1.0, -18), T('e25') + .01, 'e25', 'dust')
    clip(fx, drag(8.9, -22, 77.0), 77.0, 'e26', 'drag_scrape')
    clip(fx, shock(3), T('e27'), 'e27', 'shock'); clip(fx, arcing(1.0 - (T('e27') - 87.4)), T('e27') + .05, 'e27', 'arcing')
    clip(fx, arcing(95.5 - 92.2 + .05), 92.2, 'e28', 'arcing')
    clip(fx, launch(97.4 - T('e29')), T('e29'), 'e29', 'launch'); clips.append({'event': 'e30', 'class': 'launch_trail', 't0': 95.8, 't1': 97.4, 'stand_in': True, 'note': 'inside the launch sweep'})
    clip(fx, ting(), T('e31'), 'e31', 'ting')
    clip(fx, thud(3, 1.0), T('e32'), 'e32', 'crash'); clip(fx, dust(1.5, -8), T('e32') + .005, 'e32', 'dust')
    clip(fx, flutter(-24, .25), T('e33'), 'e33', 'head_lift')
    multi(fx, steps, 'e34', 'scramble', 106.0, 107.4, -29, rate=(4, 6))
    multi(fx, steps, 'e35', 'wobble_steps', 107.5, 110.0, -31, rate=(1.4, 2.0))
    smack(-24)                                                         # v1's bite: drawn, not placed
    with own_rng('e36:chomp'): y = chomp()
    clip(fx, y, BITE_T, 'e36', 'chomp', part='mouth')
    clip(fx, flame(), T('e36'), 'e36', 'flame_burst'); clip(fx, crumble(1.5, -22), 111.0, 'e37', 'crumble_ash')
    clip(fx, shock(1), T('e38'), 'e38', 'spark')
    added_layers(fx, clip, clips)
    for e in ev.values():
        if e['kind'] == 'hit': hits.append({'id': e['id'], 't': e['t0'], 'weight': e['weight'], 'sound': e['sound']})
    os.makedirs(p(RAW, 'parts'), exist_ok=True)
    sf.write(p(RAW, 'fx.wav'), fx.x, SR, subtype='FLOAT'); sf.write(p(RAW, 'air.wav'), air.x, SR, subtype='FLOAT')
    for k, b in parts.items(): sf.write(p(RAW, 'parts', f'{k}.wav'), b.x, SR, subtype='FLOAT')
    json.dump(hits, open(p(RAW, 'hits.json'), 'w'), indent=1)
    json.dump({'film': 'caminandes gran dillama', 'sr': SR, 'duration': DUR, 'effects_source': 'STAND-IN synthesis (feel/fx.py); real foley pending MMAudio run (feel/modal_foley.py)',
               'clips': clips}, open(p(SESSION), 'w'), indent=1)
    print(len(clips), 'stand-in clips; fx peak', round(float(20 * np.log10(np.abs(fx.x).max())), 1), 'dB; air rms', round(float(20 * np.log10(np.sqrt((air.x ** 2).mean()))), 1))
if __name__ == '__main__': build()
# ---------- v3: the generic path. class -> generator, driven only by an event's times, cycles, onsets, scale and strength (no times in this code) ----------
SMALL = ('chew', 'lick', 'sniff', 'graze', 'steps', 'gallop', 'drag', 'breath', 'grumble', 'head_shake')
BIG = ('shock', 'arcing', 'thud', 'launch', 'flame', 'hum')
# loudness (LUFS, loudest 400 ms, pre-mix like LOUD above) of one sound of the class at wide scale; close adds CLOSE_DB; big classes scale with strength
GLOUD = {'chew': -36, 'lick': -35, 'sniff': -37, 'graze': -36, 'steps': -35, 'gallop': -29, 'drag': -31, 'breath': -36, 'grumble': -32, 'head_shake': -32,
         'shock': -14, 'arcing': -16, 'thud': -16, 'launch': -11, 'flame': -11, 'hum': -26}
CLOSE_DB = 8.0
def _beats(ev, fallback_rate=2.5):
    """the times a cyclic sound lands on: the event's cycles, else its onsets, else a steady rate over the span."""
    if 't' in ev: return [ev['t']]                                     # a hit: one sound at the hit
    b = sorted(set(ev.get('cycles') or []) | set(ev.get('onsets') or []))
    b = [t for i, t in enumerate(b) if i == 0 or t - b[i - 1] >= .12]   # an onset within 0.12 s of a cycle is the same movement
    if not b: b = list(np.arange(ev['t0'] + .05, ev['t1'] - .05, 1 / fallback_rate))
    # the part is active between its peaks too: where peaks are more than 0.6 s apart (or the span runs on past them), fill at the span's own rate
    r = max(1.6, len(b) / max(.4, ev['t1'] - ev['t0'])); edges = [ev['t0'] - 1 / r + .05] + b + [ev['t1'] + 1 / r - .05]; out = list(b)
    for x, y in zip(edges, edges[1:]):
        if y - x > .6: out += list(np.arange(x + 1 / r, y - .5 / r, 1 / r))
    return sorted(t for t in out if ev['t0'] - .05 <= t <= ev['t1'] + .05)
def _lv(cls, ev):
    l = GLOUD[cls] + (CLOSE_DB if ev.get('scale') == 'close' else 0.0)
    if cls in BIG: l += 4.0 * float(np.clip(np.log2(max(ev.get('strength', 1.0), .25)), -2, 2)) - 4.0   # strength 2 -> as listed, 1 -> -4 dB, 4 -> +4 dB
    return l
# v5: LIBRARY (feel/library.Library), when set, gives the generic path model-made units: a class that has units takes them, a class that has none keeps
# its synthesis. Without a library every sample is as before (the synthesis is called exactly as in v4). LAST_INFO: after generic(), one
# (source, unit) per returned sound, source 'model' or 'synth'.
LIBRARY = None; LAST_INFO = []; _SRC = [None]
def _u(uc, synth, maxlen=None, post=None):
    """a one-shot of unit class uc from the library, else synth()."""
    if LIBRARY is not None and LIBRARY.has(uc):
        y, o = LIBRARY.one(uc, rng, maxlen); _SRC[0] = ('model', o); return post(y) if post else y
    _SRC[0] = ('synth', uc); return synth()
def _b(bc, dur, synth, env=None):
    """a bed of bed class bc stretched or sliced to dur s (faded 10 ms / 150 ms), else synth(). env: a gain curve over the bed (len n)."""
    if LIBRARY is not None and LIBRARY.has_bed(bc):
        y, o = LIBRARY.bed(bc, dur, rng); n = len(y); t = np.arange(n) / SR
        y = y * np.minimum(1, t / .01) * np.minimum(1, (dur - t) / .15).clip(0, 1)
        if env is not None: y = y * env[:n]
        _SRC[0] = ('model', o); return clean(y.astype(np.float32))
    _SRC[0] = ('synth', bc); return synth()
def generic(cls, ev, tag):
    """-> list of (t, mono clip, pan, kind 'small'|'big'). ev: {'t0','t1'} for spans, {'t'} for hits; cycles, onsets, scale, strength when known.
    v5: each sound's source (model unit or synthesis) is in LAST_INFO, in the same order."""
    out = []; t0 = ev.get('t0', ev.get('t')); t1 = ev.get('t1', t0); dur = max(.25, t1 - t0); lv = _lv(cls, ev); kind = 'small' if cls in SMALL else 'big'
    LAST_INFO.clear()
    def one(k, y, t, pn=0.0): out.append((t, at_lufs(y, lv + k), pn, kind)); LAST_INFO.append(_SRC[0] or ('synth', cls)); _SRC[0] = None
    flare = lambda y: (y * np.exp(-np.arange(len(y)) / SR / .12)).astype(np.float32)
    with own_rng(tag):
        if cls == 'chew':
            for k, t in enumerate(_beats(ev)): one(0, _u('chew', lambda: crunch(k % 3 == 0, k % 2)), t)
        elif cls == 'lick':
            for k, t in enumerate(_beats(ev)): one(0, _u('lick', lambda: smack(-20)), t)
        elif cls == 'sniff':
            for k, t in enumerate(_beats(ev)): one(0, _u('sniff', short_sniff), t)
        elif cls == 'graze':
            for k, t in enumerate(_beats(ev)): one(0, _u('graze', lambda: rustle(.3, 1.0)), t)
        elif cls == 'steps':
            for k, t in enumerate(_beats(ev, 2.2)): one(rng.uniform(-1.5, 1.5), _u('steps', lambda: step(-30)), t, .05 if k % 2 else -.05)
        elif cls == 'gallop':
            for t in _beats(ev, 2.8):
                for off in (0, .07, .14): one(0 if off == 0 else -3, _u('gallop', lambda: step(-24, True)), t + off)
        elif cls == 'drag':
            n = int(dur * SR); tt = t0 + np.arange(n) / SR; lvm = np.interp(tt, MT, signal.medfilt(MN, 9)).astype(np.float32)
            one(0, _b('drag', dur, lambda: drag(dur, -20, t0), env=(0.15 + lvm)), t0)
            for t in _beats(ev): one(-2, _u('scrape', lambda: scrape(-30)), t)
        elif cls == 'breath':                                          # one breath out per motion cycle
            b = _beats(ev, 1.5)
            for i, t in enumerate(b): d = min(.4, .7 * ((b[i + 1] - t) if i + 1 < len(b) else .5)); one(0, _u('breath', lambda: breaths(max(.2, d), 1 / max(.2, d), 1 / max(.2, d)), max(.2, d)), t - .03)
        elif cls == 'grumble':                                         # a low bed, and a grumble syllable on each motion cycle
            one(-8, _b('grumble', dur, lambda: grumble(dur, -20)), t0)
            for t in _beats(ev, 1.5): one(0, _u('grumble', lambda: grumble(.3, -20), .3), t)
        elif cls == 'head_shake':
            for t in (_beats(ev) or [t0]): one(0, _u('head_shake', lambda: flutter(-20, .3), .3), t)
        elif cls == 'shock':
            w = 3 if ev.get('strength', 1) >= 3 else 2 if ev.get('strength', 1) >= 1.5 else 1
            if 't' in ev: one(0, _u('shock', lambda: shock(w), {1: .18, 2: .45, 3: 1.1}[w]), t0)
            else:
                one(-6, _b('arcing', dur, lambda: arcing(dur)), t0)
                for t in _beats(ev): one(0, _u('shock', lambda: shock(1), .18), t)
        elif cls == 'arcing':
            one(0 if 't' in ev else -6, _b('arcing', max(.5, dur), lambda: arcing(max(.5, dur))), t0)
            if 't' not in ev:
                for t in _beats(ev): one(0, _u('shock', lambda: shock(1), .18), t)
        elif cls == 'thud':
            if 't' in ev: one(0, _u('thud', lambda: thud(2 if ev.get('strength', 1) < 3 else 3)), t0); one(-10, _u('dust', lambda: dust(1.0, -16), 1.0), t0 + .01)
            else:
                for t in _beats(ev)[-1:] or [t1]: one(-6, _u('thud', lambda: thud(1), .5), t)
        elif cls == 'launch':
            if 't' in ev: one(0, _u('launch', lambda: launch(1.8), 1.8), t0)
            else:                                                      # a span named launch: a jump per cycle, whoosh up and a light landing
                for t in _beats(ev): one(-8, _u('whoosh', lambda: whoosh(.24), .24), t - .05); one(-10, _u('thud', lambda: thud(1), .5), t + .2)
        elif cls == 'flame':
            one(0, _u('flame', flame, 1.4), t0)
            if 't' not in ev:                                          # v4: a burning span flares on each of its motion peaks after the first
                for t in _beats(ev):
                    if t > t0 + .12: one(-8, _u('flame', lambda: crackle(.35, 300, 1500) * np.exp(-np.arange(int(.35 * SR)) / SR / .12).astype(np.float32), .35, flare), t)
        elif cls == 'hum': one(0, _b('hum', max(.5, dur), lambda: hum(max(.5, dur), -20)), t0)
    return out
