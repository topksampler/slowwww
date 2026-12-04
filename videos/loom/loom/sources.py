"""Where sound comes from. A clip's `src` is either a file or a small synth recipe. Sources are dry and mono:
all level, tone, position and space are decided later, on the console."""
import os, hashlib, json
import numpy as np
from scipy import signal
from . import dsp
SR = dsp.SR
_cache = {}

def _file(path):
    from pedalboard.io import AudioFile
    with AudioFile(path) as f:
        x = f.read(f.frames); sr = f.samplerate
    x = x.mean(0)
    if sr != SR: x = signal.resample_poly(x, SR, int(sr)) if int(sr) in (44100, 22050, 24000, 16000, 32000) else signal.resample(x, int(len(x) * SR / sr))
    return x.astype(np.float32)

TIMBRES = {  # (ratio, amp, decay s)
    'glass':   [(1, 1, 1.6), (1.0011, .5, 1.6), (2.0, .12, .8), (3.0, .04, .4)],
    'wood':    [(1, 1, .45), (3.93, .14, .07), (2.0, .06, .2)],
    'bell':    [(1, 1, 1.5), (2.76, .2, .5), (5.4, .05, .18), (2.0, .08, .9)],
    'kalimba': [(1, 1, .9), (5.95, .07, .05), (2.0, .06, .3)],
    'felt':    [(1, 1, 1.0), (2, .28, .5), (3, .07, .3), (1.002, .3, 1.0)],
}
TEXTURES = {'pencil': (1100, 3800, 9.0, .65), 'chalk': (700, 3300, 6.0, .75), 'marker': (500, 2600, 3.5, .45), 'brush': (350, 2000, 1.8, .35)}
mf = lambda m: 440 * 2 ** ((m - 69) / 12)

def _note(timbre, midi, cents=0.0, attack=0.04, dur=1.8):
    """One pitched note. Pure decaying partials, soft attack, nothing above 6 kHz: it cannot hiss or click."""
    n = int(dur * SR); t = np.arange(n) / SR; f = mf(midi) * 2 ** (cents / 1200); x = np.zeros(n)
    for ratio, amp, dec in TIMBRES[timbre]:
        if f * ratio > 6000: continue
        x += amp * np.sin(2 * np.pi * f * ratio * t) * np.exp(-t / dec)
    na = int(attack * SR); x[:na] *= np.sin(np.linspace(0, np.pi / 2, na)) ** 2
    nr = int(0.08 * SR); x[-nr:] *= np.cos(np.linspace(0, np.pi / 2, nr)) ** 2
    return (x / (np.abs(x).max() + 1e-9)).astype(np.float32)

def _phrase(src):
    """A few notes as one gesture: [{'midi', 'at', 'vel'}]."""
    notes = src['notes']; dur = max(n.get('at', 0) for n in notes) + src.get('dur', 1.8); out = np.zeros(int(dur * SR), np.float32)
    for n in notes:
        w = _note(src.get('timbre', 'felt'), n['midi'], n.get('cents', 0), src.get('attack', 0.04), src.get('dur', 1.8)) * n.get('vel', 1.0); i = int(n.get('at', 0) * SR)
        out[i:i + len(w)] += w[:len(out) - i]
    return out / (np.abs(out).max() + 1e-9)

_tex = {}
def _texture(name, seed):
    """20 s of the drawing material (band-limited noise with an irregular hand wobble). Strokes are cut from it."""
    k = (name, seed % 4)
    if k not in _tex:
        lo, hi, rate, depth = TEXTURES[name]; r = np.random.default_rng(1000 + seed % 4); n = 20 * SR
        x = signal.sosfiltfilt(signal.butter(2, [lo, hi], 'bp', fs=SR, output='sos'), r.standard_normal(n))
        wob = signal.sosfiltfilt(signal.butter(2, rate, 'lp', fs=SR, output='sos'), r.standard_normal(n)); wob /= wob.std() + 1e-9
        x *= (1 - depth) + depth * (.5 + .5 * np.tanh(1.3 * wob)); _tex[k] = (x / np.sqrt((x ** 2).mean())).astype(np.float32)
    return _tex[k]

def _stroke(src):
    """One pen stroke: slow swell in, slow fade out (90 ms / 250 ms), so strokes knit into a hand, not into bursts."""
    d = max(0.25, src.get('dur', 0.4)); a, rel = 0.09, 0.25; n = int((d + rel) * SR); tex = _texture(src.get('texture', 'pencil'), src.get('seed', 0))
    o = (src.get('seed', 0) * 7919) % (len(tex) - n - 1); x = tex[o:o + n].copy()
    na = int(a * SR); nr = int(rel * SR); x[:na] *= np.sin(np.linspace(0, np.pi / 2, na)) ** 2; x[-nr:] *= np.cos(np.linspace(0, np.pi / 2, nr)) ** 2
    if d > 0.6: x[na:-nr] *= (.6 + .4 * np.sin(np.pi * np.linspace(0, 1, n - na - nr)) ** .8)
    return x

def load(src, base='.'):
    key = json.dumps(src, sort_keys=True) if isinstance(src, dict) else os.path.join(base, src)
    if key not in _cache:
        if isinstance(src, str): _cache[key] = _file(os.path.join(base, src))
        elif src['synth'] == 'note': _cache[key] = _note(src.get('timbre', 'felt'), src['midi'], src.get('cents', 0), src.get('attack', 0.04), src.get('dur', 1.8))
        elif src['synth'] == 'phrase': _cache[key] = _phrase(src)
        elif src['synth'] == 'stroke': _cache[key] = _stroke(src)
        else: raise ValueError('unknown source ' + str(src))
    return _cache[key]

def music_layers(genome, total, sections, studio_dir=None):
    """The episode's music as separate dry layers (arp, bass, stab, ...), so the console can place each one.
    Same notes as the studio's music.render; the mixing that used to be baked in is left to the console."""
    from .instruments import music as mu, softaudio as sa
    G = genome['music']; fam = mu.FAMILIES[G['family']]; mode = G['mode']; key = mu.KEYS.index(G['key']); prog = mu.PROGRESSIONS[G['progression']]; hum = G.get('humanise', .6)
    rng = np.random.default_rng(genome.get('seed', 1)); sections = sorted([dict(s) for s in sections], key=lambda s: s['t'])
    for i, s in enumerate(sections):
        s.setdefault('register', {}); s.setdefault('relative', False); s.setdefault('bpm', G['bpm']); s['swing'] = G.get('swing', 0)
        s['motifs'] = {L: mu._motif(genome.get('seed', 1) * 31 + i * 7 + j, fam['layers'][L][2] + s['register'].get(L, 0)) for j, L in enumerate(fam['layers']) if fam['layers'][L][1] == 'melody'}
    n = int((total + 3) * mu.SR); notes = []; t, bi = 0.0, 0; bars = []
    while t < total:
        st = dict(mu._state_at(sections, t + 0.01)); beat = 60 / st['bpm']; rel = 5 if mode in ('major', 'lydian') else 2
        cd = prog[bi % len(prog)]; nd = prog[(bi + 1) % len(prog)]
        if st['relative']:
            c2, n2 = (cd + rel) % 7, (nd + rel) % 7; cd = cd if mu.diminished(mode, c2) else c2; nd = nd if mu.diminished(mode, n2) else n2
        bars.append({'t': round(t, 3), 'deg': int(cd), 'bpm': st['bpm']})
        for L in st['layers']: notes += mu.bar_notes(fam, st, L, cd, nd, bi, t, beat, mode, key, rng, hum)
        t += 4 * beat; bi += 1
    layers, cache = {}, {}
    for t0, m, dur, vel, inst, L in notes:
        kq = (inst, m, round(dur * 20) / 20)
        if inst in mu.NOISY: w = mu.INSTR[inst](0, dur)
        else:
            if kq not in cache: cache[kq] = mu.INSTR[inst](mu.mf(m), kq[2])
            w = cache[kq]
        buf = layers.setdefault(L, np.zeros(n)); i = int(t0 * mu.SR); k = min(len(w), n - i)
        if k > 0: buf[i:i + k] += w[:k] * vel
    out = {}
    for L, buf in layers.items():
        buf = sa.fft_filter(buf, lo=60 if fam['layers'][L][0] == 'bass' else 85, hi=fam['lp'])
        x = signal.resample_poly(buf, 160, 147).astype(np.float32)
        out[L] = {'audio': x / (np.abs(x).max() + 1e-9) * 0.5, 'instrument': fam['layers'][L][0], 'weight': fam['layers'][L][3]}
    return out, bars
