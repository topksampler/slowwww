"""Soft, synthesized sound design: SFX from an event list plus a calm music bed.
Every sound has a real attack (no clicks), is low-passed, and goes through a small reverb."""
import wave, numpy as np
SR = 44100
rng = np.random.default_rng(11)

def fast_len(n):
    """Smallest 2^a 3^b 5^c >= n: FFTs of long tracks with a large prime factor are very slow."""
    best = 1 << int(np.ceil(np.log2(max(n, 1))))
    p5 = 1
    while p5 < best:
        p35 = p5
        while p35 < best:
            p = p35
            while p < n: p *= 2
            best = min(best, p); p35 *= 3
        p5 *= 5
    return best

def fft_filter(x, lo=None, hi=None):
    N = fast_len(len(x)); X = np.fft.rfft(x, N); f = np.fft.rfftfreq(N, 1 / SR); g = np.ones_like(f)
    if hi: g *= 1 / (1 + (f / hi) ** 4)
    if lo: g *= 1 / (1 + (lo / np.maximum(f, 1)) ** 4)
    return np.fft.irfft(X * g, N)[:len(x)]

def adsr(n, a, r):
    e = np.ones(n); na = max(1, min(n, int(a * SR))); nr = max(1, min(n - na, int(r * SR)))
    e[:na] = np.sin(np.linspace(0, np.pi / 2, na)) ** 2
    if nr > 0: e[n - nr:] = np.cos(np.linspace(0, np.pi / 2, nr)) ** 2
    return e

def pluck_env(n, a, decay):
    t = np.arange(n) / SR; e = np.exp(-t / decay); na = max(1, int(a * SR))
    e[:na] *= np.sin(np.linspace(0, np.pi / 2, na)) ** 2; return e

def noise(n): return rng.standard_normal(n)

# ---------- sounds ----------
def sketch(d, light=False):
    d = max(0.15, d); n = int(d * SR); t = np.arange(n) / SR
    x = fft_filter(noise(n), lo=1800, hi=5500 if not light else 7000)
    rate = 11 if not light else 17  # stroke rhythm
    am = 0.55 + 0.45 * np.sin(2 * np.pi * rate * t + 1.5 * np.sin(2 * np.pi * 2.3 * t)) ** 2
    slow = fft_filter(noise(n), hi=4); slow /= (np.abs(slow).max() + 1e-9); am *= 0.75 + 0.25 * slow
    return x * am * adsr(n, 0.05, 0.08) * (0.05 if light else 0.08)

PENTA = [62, 64, 66, 69, 71, 74, 76, 78, 81]  # D major pentatonic
mf = lambda m: 440 * 2 ** ((m - 69) / 12)
def tap(idx=0, gain=0.07, dur=0.6):
    n = int(dur * SR); t = np.arange(n) / SR; f = mf(PENTA[idx % len(PENTA)])
    x = np.sin(2 * np.pi * f * t) + 0.25 * np.sin(2 * np.pi * f * 4.0 * t) * np.exp(-t / 0.05) + 0.12 * np.sin(2 * np.pi * f * 2 * t)
    return x * pluck_env(n, 0.025, 0.35) * gain

def swoosh(d=0.6, gain=0.06, lo=250, hi=1600):
    n = int(max(0.3, d) * SR); x = noise(n); out = np.zeros(n); seg = 2048
    for s in range(0, n, seg):
        p = s / n; fc = lo + (hi - lo) * np.sin(np.pi * p)
        y = fft_filter(x[s:s + seg], hi=fc); out[s:s + len(y)] = y
    e = np.sin(np.pi * np.linspace(0, 1, n)) ** 2.2
    return out * e * gain * 3

def paper(gain=0.08):
    n = int(0.22 * SR); return fft_filter(noise(n), lo=300, hi=1800) * pluck_env(n, 0.006, 0.04) * gain

def boom(gain=0.25):
    n = int(1.2 * SR); t = np.arange(n) / SR; f = 70 * np.exp(-t / 0.4) + 42
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * pluck_env(n, 0.018, 0.35)
    air = fft_filter(noise(n), hi=600) * pluck_env(n, 0.01, 0.08) * 0.4
    return (body + air) * gain

def chime(gain=0.06):
    n = int(2.5 * SR); t = np.arange(n) / SR; out = np.zeros(n)
    for i, m in enumerate([74, 78, 81, 86]):
        d = int(i * 0.09 * SR); tt = t[:n - d]; f = mf(m)
        out[d:] += (np.sin(2 * np.pi * f * tt) + 0.1 * np.sin(2 * np.pi * f * 3 * tt)) * pluck_env(n - d, 0.01, 0.7) / (1 + i * 0.4)
    return out * gain

def tick(gain=0.025):
    n = int(0.06 * SR); t = np.arange(n) / SR
    return np.sin(2 * np.pi * 1800 * t) * pluck_env(n, 0.003, 0.012) * gain

def reverb(x, wet=0.22, length=1.6):
    n = int(length * SR); ir = noise(n) * np.exp(-np.arange(n) / SR / 0.45); ir = fft_filter(ir, hi=3500); ir /= np.sqrt((ir ** 2).sum())
    L = fast_len(len(x) + n); y = np.fft.irfft(np.fft.rfft(x, L) * np.fft.rfft(ir, L), L)[:len(x)]
    return x * (1 - wet) + y * wet * 0.5

class Bus:
    def __init__(self, total): self.x = np.zeros(int((total + 3) * SR))
    def add(self, t, s, g=1.0):
        i = int(t * SR)
        if i < 0 or i >= len(self.x): return
        m = min(len(s), len(self.x) - i); self.x[i:i + m] += s[:m] * g

# ---------- music: calm electric piano bed ----------
def music(total, bpm=76):
    beat = 60 / bpm; bar = 4 * beat; n = int((total + 3) * SR); out = np.zeros(n)
    prog = [[50, 62, 66, 69, 73], [47, 62, 66, 69, 71], [43, 62, 66, 71, 74], [45, 61, 64, 69, 71]]  # Dmaj7 Bm7 Gmaj7 A6
    arp = [0, 2, 3, 4, 3, 2, 1, 2]
    for b in range(int(total / bar) + 2):
        ch = prog[b % 4]; s0 = int(b * bar * SR); L = int(bar * 1.6 * SR); t = np.arange(L) / SR
        trem = 1 + 0.12 * np.sin(2 * np.pi * 4.5 * t)
        pad = sum(np.sin(2 * np.pi * mf(m) * t) * (0.6 if k else 0) + 0.15 * np.sin(2 * np.pi * mf(m) * 2 * t) * (1 if k else 0) for k, m in enumerate(ch))
        pad = pad * pluck_env(L, 0.12, 2.2) * trem * 0.028
        bass = np.sin(2 * np.pi * mf(ch[0] - 12 + 12) * t) * pluck_env(L, 0.05, 1.4) * 0.07
        seg = pad + bass; m = min(L, n - s0)
        if m > 0: out[s0:s0 + m] += seg[:m]
        for q in range(8):  # gentle eighth-note arpeggio
            i0 = int((b * bar + q * beat / 2) * SR); note = ch[1 + arp[q] % 4] + 12
            pl = tap(0, 1, 0.9); f = mf(note); tt = np.arange(len(pl)) / SR
            pl = np.sin(2 * np.pi * f * tt) * pluck_env(len(pl), 0.008, 0.28) * (0.018 if q % 2 else 0.026)
            m = min(len(pl), n - i0)
            if m > 0: out[i0:i0 + m] += pl[:m]
        h0 = int((b * bar + 2 * beat) * SR); hn = int(0.12 * SR)  # very soft brush on beat 3
        if h0 + hn < n: out[h0:h0 + hn] += fft_filter(noise(hn), lo=3000, hi=8000) * pluck_env(hn, 0.01, 0.05) * 0.012
    out = fft_filter(out, lo=90, hi=3200); out = reverb(out, 0.3, 2.2)
    end = int(total * SR); fo = int(2.0 * SR); env = np.ones(n); env[:int(1.0 * SR)] = np.linspace(0, 1, int(1.0 * SR))
    env[end - fo:end] = np.linspace(1, 0, fo); env[end:] = 0
    return out * env

def save(name, x, total):
    x = x[:int(total * SR)]; pk = np.abs(x).max()
    if pk > 0.95: x = x / pk * 0.95
    with wave.open(name, 'wb') as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR); f.writeframes((x * 32767).astype(np.int16).tobytes())

MIX = ("[0:a]highpass=f=70,aformat=sample_rates=44100:channel_layouts=mono,asplit=2[v][vk];"
       "[2:a]volume={mv}[m];[m][vk]sidechaincompress=threshold=0.02:ratio=4:attack=80:release=600[md];"
       "[1:a]volume={sv}[s];[v][s][md]amix=inputs=3:normalize=0:duration=first,highpass=f=45,alimiter=limit=0.9[out]")

# ---------- v3: continuous drawing bed instead of one burst per element ----------
def smooth_env(target, attack=0.12, release=0.3):
    """One-pole follower at audio rate (done at 1 kHz control rate, then upsampled)."""
    cr = 1000; step = SR // cr; ctrl = target[::step]; out = np.zeros_like(ctrl); v = 0.0
    ca = np.exp(-1 / (attack * cr)); cr_ = np.exp(-1 / (release * cr))
    for i, x in enumerate(ctrl):
        c = ca if x > v else cr_; v = c * v + (1 - c) * x; out[i] = v
    return np.repeat(out, step)[:len(target)]

def drawing_bed(events, total, gain=0.035):
    """Pencil texture whose level follows how much is being drawn at each moment."""
    n = int((total + 3) * SR); act = np.zeros(n)
    for e in events:
        if e['k'] not in ('sketch', 'write'): continue
        a = int(e['t'] * SR); b = int((e['t'] + max(0.2, e['d'])) * SR)
        act[a:b] += 1.0 if e['k'] == 'sketch' else 0.6
    act = np.sqrt(np.minimum(act, 4) / 4)  # more strokes = a bit louder, never piles up
    env = smooth_env(act)
    t = np.arange(n) / SR; x = fft_filter(noise(n), lo=900, hi=3800)
    grain = 0.7 + 0.3 * np.sin(2 * np.pi * 7 * t + 2 * np.sin(2 * np.pi * 0.9 * t)) ** 2
    return x * grain * env * gain

def air(d=0.6, gain=0.02):
    """Very light high air for camera moves (no low end at all)."""
    n = int(max(0.3, d) * SR); x = fft_filter(noise(n), lo=1500, hi=6000)
    return x * np.sin(np.pi * np.linspace(0, 1, n)) ** 2.5 * gain

def _music_hp(x): return fft_filter(x, lo=90)

# ---------- v4: palettes (variety engine). Every SFX keeps a >= 25 ms attack and stays under ~6 kHz ----------
TEXTURES = {  # band = the noise colour; rate = how fast the stroke wobbles (Hz); depth = how much; grit = tiny grains
    'pencil': dict(band=(1100, 3800), bright=1.25, rate=9.0, depth=.65, grit=.35, rel=.25, peak=None),
    'chalk':  dict(band=(700, 3300), bright=1.2, rate=6.0, depth=.75, grit=.7, rel=.3, peak=None),
    'marker': dict(band=(500, 2600), bright=1.15, rate=3.5, depth=.45, grit=.08, rel=.25, peak=1300),
    'brush':  dict(band=(350, 2000), bright=1.12, rate=1.8, depth=.35, grit=0.0, rel=.5, peak=None),
}

def _unit(x):
    return x / (np.sqrt((x ** 2).mean()) + 1e-12)

def drawing_bed2(events, total, texture='pencil', gain=0.014, seed=5):
    """Drawing bed that follows the actual strokes: shapes (sketch) are brighter than writing, long strokes
    swell, the level never piles up, and the stroke wobble is irregular (reads as a hand, not as static)."""
    P = TEXTURES[texture]; r = np.random.default_rng(seed); n = int((total + 3) * SR)
    sk = np.zeros(n); wr = np.zeros(n)
    for e in events:
        if e['k'] not in ('sketch', 'write'): continue
        d = max(0.2, e['d']); a = int(e['t'] * SR); b = min(n, a + int(d * SR))
        if b <= a: continue
        p = np.linspace(0, 1, b - a); shape = .55 + .45 * np.sin(np.pi * p) ** .8 if d > .6 else 1.0
        (sk if e['k'] == 'sketch' else wr)[a:b] += shape
    esk = smooth_env(np.sqrt(np.minimum(sk, 4) / 4), .09, P['rel']); ewr = smooth_env(.6 * np.sqrt(np.minimum(wr, 4) / 4), .09, P['rel'])
    lo, hi = P['band']
    dark = _unit(fft_filter(r.standard_normal(n), lo=lo, hi=hi * .85))
    bright = _unit(fft_filter(r.standard_normal(n), lo=lo * 1.25, hi=min(hi * P['bright'], 4800)))
    if P['peak']:  # felt-tip: a soft resonance where the nib drags
        N = fast_len(n); X = np.fft.rfft(r.standard_normal(n), N); f = np.fft.rfftfreq(N, 1 / SR); X *= np.exp(-((f - P['peak']) / 220) ** 2)
        res = _unit(np.fft.irfft(X, N)[:n]); dark = _unit(dark + .6 * res); bright = _unit(bright + .4 * res)
    wob = fft_filter(r.standard_normal(n), hi=P['rate']); wob /= wob.std() + 1e-9
    am = (1 - P['depth']) + P['depth'] * (.5 + .5 * np.tanh(1.3 * wob))
    x = (dark * ewr + bright * esk) * am
    if P['grit'] > 0:  # sparse grains (paper tooth / chalk dust), each with a 6 ms soft envelope, far below the bed
        g = np.zeros(n); k = int(28 * P['grit'] * (total + 3)); idx = r.integers(0, n - 600, k); g[idx] = r.uniform(.3, 1, k)
        m = int(.012 * SR); ker = fft_filter(r.standard_normal(m), lo=1500, hi=4500) * np.hanning(m)
        L = fast_len(n + m); gr = np.fft.irfft(np.fft.rfft(g, L) * np.fft.rfft(ker, L), L)[:n]
        x += _unit(gr) * .35 * P['grit'] * (esk + ewr)
    return x * 0.36 * gain

TIMBRES = {  # (ratio, amp, decay s); every timbre gets a 40 ms attack (06-sound: soft attacks >= 25 ms)
    'glass':   [(1, 1, 1.6), (1.0011, .5, 1.6), (2.0, .12, .8), (3.0, .04, .4)],
    'wood':    [(1, 1, .45), (3.93, .14, .07), (2.0, .06, .2)],
    'bell':    [(1, 1, 1.5), (2.76, .2, .5), (5.4, .05, .18), (2.0, .08, .9)],
    'kalimba': [(1, 1, .9), (5.95, .07, .05), (2.0, .06, .3)],
    'felt':    [(1, 1, 1.0), (2, .28, .5), (3, .07, .3), (1.002, .3, 1.0)],
}

def note2(timbre, midi, gain=0.035, cents=0.0, attack=0.04, dur=2.0):
    """One reveal note in a palette timbre. Partials above 6 kHz are dropped (nothing harsh up top)."""
    n = int(dur * SR); t = np.arange(n) / SR; f = mf(midi) * 2 ** (cents / 1200); x = np.zeros(n)
    for ratio, amp, dec in TIMBRES[timbre]:
        if f * ratio > 6000: continue
        x += amp * np.sin(2 * np.pi * f * ratio * t) * np.exp(-t / dec)
    x *= pluck_env(n, attack, 10.0); x[-int(.05 * SR):] *= np.linspace(1, 0, int(.05 * SR))
    return x / (np.abs(x).max() + 1e-9) * gain

def flourish(timbre, midis, gain=0.03, gap=0.11, rng=None):
    """Payoff: chord tones rising one after another (the palette's version of the old chime)."""
    rng = rng or np.random.default_rng(0); n = int((2.2 + gap * len(midis)) * SR); out = np.zeros(n)
    for i, m in enumerate(midis):
        s = note2(timbre, m, gain / (1 + .35 * i), cents=rng.normal(0, 4), attack=.07 if i == 0 else .045); a = int((i * gap + abs(rng.normal(0, .01))) * SR)
        k = min(len(s), n - a); out[a:a + k] += s[:k]
    return out
