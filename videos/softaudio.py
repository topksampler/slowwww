"""Soft, synthesized sound design: SFX from an event list plus a calm music bed.
Every sound has a real attack (no clicks), is low-passed, and goes through a small reverb."""
import wave, numpy as np
SR = 44100
rng = np.random.default_rng(11)

def fft_filter(x, lo=None, hi=None):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); g = np.ones_like(f)
    if hi: g *= 1 / (1 + (f / hi) ** 4)
    if lo: g *= 1 / (1 + (lo / np.maximum(f, 1)) ** 4)
    return np.fft.irfft(X * g, len(x))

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
    L = len(x) + n; y = np.fft.irfft(np.fft.rfft(x, L) * np.fft.rfft(ir, L), L)[:len(x)]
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
    out = fft_filter(out, hi=3200); out = reverb(out, 0.3, 2.2)
    end = int(total * SR); fo = int(2.0 * SR); env = np.ones(n); env[:int(1.0 * SR)] = np.linspace(0, 1, int(1.0 * SR))
    env[end - fo:end] = np.linspace(1, 0, fo); env[end:] = 0
    return out * env

def save(name, x, total):
    x = x[:int(total * SR)]; pk = np.abs(x).max()
    if pk > 0.95: x = x / pk * 0.95
    with wave.open(name, 'wb') as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR); f.writeframes((x * 32767).astype(np.int16).tobytes())

MIX = ("[0:a]aformat=sample_rates=44100:channel_layouts=mono,asplit=2[v][vk];"
       "[2:a]volume={mv}[m];[m][vk]sidechaincompress=threshold=0.02:ratio=4:attack=80:release=600[md];"
       "[1:a]volume={sv}[s];[v][s][md]amix=inputs=3:normalize=0:duration=first,alimiter=limit=0.9[out]")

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
