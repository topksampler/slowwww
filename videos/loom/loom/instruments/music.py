"""Music engine: soft, warm background music synthesized in numpy, driven by a style genome.

Seven style families (FAMILIES), each a small band of instrument layers playing patterns over a chord
progression in a key and mode. Sections follow the script's chapters (genome['music']['sections'], written by
variety.py), each changing one thing. surprise.json adds drops (thin out, silence on the reveal line, return
with a new layer), a payoff lift (step up / full arrangement / strip back) and tiny one-bar rests.

Rules kept from 06-sound.md: nothing below ~85 Hz except the bass layer (high-passed at 60 Hz), everything
low-passed (no air above ~5 kHz), soft attacks, a room reverb, and the level matched to the approved bed.

  import music; x = music.render(genome, total, sections, events)      # numpy mono, SR = 44100
  python3 music.py demo OUT.wav [SECONDS_PER_FAMILY]                   # every family back to back
"""
import sys, wave, numpy as np
from . import softaudio as sa
SR = sa.SR
mf = sa.mf

# ---------------- theory ----------------
MODES = {'major': [0, 2, 4, 5, 7, 9, 11], 'minor': [0, 2, 3, 5, 7, 8, 10],
         'dorian': [0, 2, 3, 5, 7, 9, 10], 'lydian': [0, 2, 4, 6, 7, 9, 11]}
SAFE = {'major': [0, 2, 4, 7, 9], 'lydian': [0, 2, 4, 7, 9], 'minor': [0, 3, 5, 7, 10], 'dorian': [0, 2, 3, 7, 9]}  # pentatonic: never clashes
KEYS = ['C', 'Db', 'D', 'Eb', 'E', 'F', 'F#', 'G', 'Ab', 'A', 'Bb', 'B']
PROGRESSIONS = {  # scale degrees from 0; checked per mode so no diminished chord ever plays
    'I-vi-IV-V': [0, 5, 3, 4], 'I-IV-vi-V': [0, 3, 5, 4], 'I-V-vi-IV': [0, 4, 5, 3], 'vi-IV-I-V': [5, 3, 0, 4],
    'I-iii-IV-IV': [0, 2, 3, 3], 'I-ii-IV-I': [0, 1, 3, 0], 'I-IV-I-V': [0, 3, 0, 4],
    'I-II-I-V': [0, 1, 0, 4], 'I-II-vi-V': [0, 1, 5, 4],                       # lydian colour
    'i-VI-III-VII': [0, 5, 2, 6], 'i-iv-VI-VII': [0, 3, 5, 6], 'i-VII-VI-VII': [0, 6, 5, 6], 'i-iv-i-VI': [0, 3, 0, 5],
    'i-IV-i-IV': [0, 3, 0, 3], 'i-ii-IV-i': [0, 1, 3, 0], 'i-VII-IV-i': [0, 6, 3, 0],  # dorian colour
}
MODE_PROGS = {'major': ['I-vi-IV-V', 'I-IV-vi-V', 'I-V-vi-IV', 'vi-IV-I-V', 'I-iii-IV-IV', 'I-ii-IV-I', 'I-IV-I-V'],
              'lydian': ['I-II-I-V', 'I-II-vi-V', 'I-V-vi-IV', 'I-iii-IV-IV'],
              'minor': ['i-VI-III-VII', 'i-iv-VI-VII', 'i-VII-VI-VII', 'i-iv-i-VI'],
              'dorian': ['i-IV-i-IV', 'i-ii-IV-i', 'i-VII-IV-i', 'i-iv-VI-VII']}

def chord(mode, deg, sev=False):
    sc = MODES[mode]; ks = (0, 2, 4, 6) if sev else (0, 2, 4)
    return [sc[(deg + k) % 7] + 12 * ((deg + k) // 7) for k in ks]

def diminished(mode, deg):
    c = chord(mode, deg); return (c[1] - c[0], c[2] - c[1]) == (3, 3)

def valid_progressions(mode):
    return [p for p in MODE_PROGS[mode] if not any(diminished(mode, d) for d in PROGRESSIONS[p])]

def place(tones, key, lo):
    """Absolute midi for chord tones (semitones above the key root), root in [lo, lo+12)."""
    r = key + tones[0]; r += 12 * int(np.ceil((lo - r) / 12)); return [r + t - tones[0] for t in tones]

def scale_midi(mode, key, deg, lo):
    sc = MODES[mode]; m = key + sc[deg % 7] + 12 * (deg // 7)
    while m < lo: m += 12
    while m >= lo + 12: m -= 12
    return m

# ---------------- instruments ----------------
_rng = np.random.default_rng(3)
def _env(n, a, rel_at, rel):
    e = np.ones(n); na = max(1, min(n, int(a * SR))); e[:na] = np.sin(np.linspace(0, np.pi / 2, na)) ** 2
    rs = int(rel_at * SR); nr = max(1, int(rel * SR))
    if rs < n:
        k = min(n - rs, nr); e[rs:rs + k] *= np.cos(np.linspace(0, np.pi / 2, k)) ** 2; e[rs + k:] = 0
    return e

def additive(f, dur, parts, a=0.008, rel=0.25, maxf=5500, trem=0.0, vib=0.0):
    n = int((dur + rel) * SR); t = np.arange(n) / SR; x = np.zeros(n)
    ph = 2 * np.pi * t * (1 + vib * np.sin(2 * np.pi * 5.1 * t) * 0.002) if vib else 2 * np.pi * t
    for r, amp, dec in parts:
        if f * r > maxf: continue
        x += amp * np.sin(ph * f * r + _rng.uniform(0, 6.28)) * np.exp(-t / dec)
    if trem: x *= 1 + trem * np.sin(2 * np.pi * 4.5 * t)
    return x * _env(n, a, dur, rel)

def _k(f, p=0.4): return (262 / f) ** p  # higher notes ring shorter

def felt(f, d):    k = _k(f); return additive(f, d, [(1, 1, 2.2 * k), (1.0016, .35, 1.8 * k), (2, .26, .9 * k), (3, .07, .45 * k), (4, .025, .3 * k)], a=.012, rel=.35, maxf=3500)
def marimba(f, d): k = _k(f, .5); return additive(f, min(d, .7), [(1, 1, .55 * k), (3.93, .16, .07 * k), (2, .05, .2 * k)], a=.007, rel=.15)
def pluck(f, d):   k = _k(f); return additive(f, min(d, .8), [(h, 1 / h ** 1.6, .55 * k / h ** .6) for h in range(1, 7)], a=.007, rel=.12, maxf=4000)
def pad(f, d):     return additive(f, d, [(1, 1, 99), (1.0035, .7, 99), (.9965, .7, 99), (2, .16, 99), (3, .04, 99)], a=min(.9, d * .4), rel=1.4, maxf=3000, trem=.06)
def epiano(f, d):  k = _k(f); return additive(f, d, [(1, 1, 1.9 * k), (2, .15, 1.0 * k), (1.001, .3, 1.5 * k)], a=.01, rel=.4, trem=.12)
def pizz(f, d):    k = _k(f, .5); return additive(f, min(d, .45), [(h, 1 / h ** 1.2, .3 * k / h ** .5) for h in range(1, 9)], a=.007, rel=.1, maxf=4000)
def celesta(f, d): k = _k(f); return additive(f, d, [(1, 1, 1.1 * k), (4, .2, .12 * k), (2, .08, .5 * k)], a=.007, rel=.3)
def synth(f, d):   return additive(f, min(d, .55), [(1, 1, .6), (3, .16, .25), (5, .05, .12), (2, .1, .3)], a=.01, rel=.18, maxf=4500)
def kalimba(f, d): k = _k(f); return additive(f, d, [(1, 1, .9 * k), (5.95, .08, .045), (2, .06, .3 * k)], a=.006, rel=.25)
def bass(f, d):    return additive(f, d, [(1, 1, 1.6), (2, .22, .8), (3, .05, .4)], a=.03, rel=.25)

def _noise_hit(lo, hi, a, dec, n=0.12):
    m = int(n * SR); return sa.fft_filter(_rng.standard_normal(m), lo=lo, hi=hi) * sa.pluck_env(m, a, dec)
_SHAKE = [_noise_hit(3000, 5500, .012, .035) for _ in range(4)]
_BRUSH = [_noise_hit(2200, 5000, .015, .06, .2) for _ in range(4)]
def shaker(f, d): return _SHAKE[_rng.integers(4)]
def brush(f, d):  return _BRUSH[_rng.integers(4)]

INSTR = dict(felt=felt, marimba=marimba, pluck=pluck, pad=pad, epiano=epiano, pizz=pizz, celesta=celesta,
             synth=synth, kalimba=kalimba, bass=bass, shaker=shaker, brush=brush)
NOISY = {'shaker', 'brush'}

# ---------------- patterns (one 4/4 bar; idx = chord tone, 'all', 'roll', or None for noise) ----------------
PAT = {
    'block':    [(0, 'all', 4, .8)],
    'block2':   [(0, 'all', 2, .8), (2, 'all', 2, .62)],
    'roll':     [(0, 'roll', 3.8, .8)],
    'root':     [(0, 0, 3.6, .85)],
    'root2':    [(0, 0, 1.8, .85), (2, 2, 1.8, .7)],
    'walk':     [(0, 0, .9, .85), (1, 1, .9, .6), (2, 2, .9, .75), (3, 'approach', .9, .6)],
    'synco':    [(0, 0, 1.4, .85), (1.5, 0, .4, .55), (2.5, 2, 1.2, .7)],
    'broken8':  [(i * .5, [0, 1, 2, 3, 2, 1, 2, 1][i], .9, .75 if i % 2 == 0 else .55) for i in range(8)],
    'broken16': [(i * .25, [0, 1, 2, 3, 4, 3, 2, 1, 0, 2, 1, 3, 4, 2, 3, 1][i], .3, .7 if i % 4 == 0 else .42) for i in range(16)],
    'quarters': [(i, [0, 1, 2, 1][i], 1.2, .62) for i in range(4)],
    'offbeat':  [(.5, 'all', .4, .6), (1.5, 'all', .4, .48), (2.5, 'all', .4, .6), (3.5, 'all', .4, .48)],
    'offbeat2': [(1, 'all', .5, .6), (3, 'all', .5, .55)],
    'ostinato': [(0, 0, .5, .8), (.75, 2, .4, .5), (1.5, 1, .5, .7), (2.25, 3, .4, .5), (3, 2, .5, .7), (3.5, 4, .4, .45)],
    'shaker':   [(i * .5, None, .1, .5 if i % 2 else .3) for i in range(8)],
    'brush3':   [(2, None, .1, .6)],
    'melody':   None,  # generated motif, see _motif
}

# ---------------- families ----------------
# layer: (instrument, pattern, register low midi, weight). base = on from the start; extras join in this order.
FAMILIES = {
    'felt_piano':   dict(label='felt piano', bpm=(60, 86), swing=(0, .06), sev=True, lp=3400, wet=.34,
                         layers={'comp': ('felt', 'roll', 50, 1.0), 'mel': ('felt', 'melody', 67, .55), 'bass': ('bass', 'root', 38, .55),
                                 'pad': ('pad', 'block', 55, .4), 'arp': ('felt', 'quarters', 62, .4)},
                         base=['comp', 'mel'], extras=['bass', 'pad', 'arp']),
    'marimba_pluck': dict(label='marimba and pluck', bpm=(74, 98), swing=(.04, .14), sev=False, lp=4200, wet=.26,
                         layers={'arp': ('marimba', 'broken8', 62, 1.0), 'stab': ('pluck', 'offbeat2', 55, .55), 'bass': ('bass', 'root2', 38, .6),
                                 'perc': ('shaker', 'shaker', 0, .22), 'mel': ('celesta', 'melody', 74, .4)},
                         base=['arp', 'bass'], extras=['stab', 'perc', 'mel']),
    'warm_pads':    dict(label='warm pads', bpm=(58, 76), swing=(0, 0), sev=True, lp=2800, wet=.4,
                         layers={'pad': ('pad', 'block', 52, 1.0), 'bell': ('celesta', 'melody', 74, .4), 'bass': ('bass', 'root', 38, .5),
                                 'arp': ('pluck', 'quarters', 62, .4), 'hi': ('pad', 'block', 67, .35)},
                         base=['pad', 'bell'], extras=['bass', 'arp', 'hi']),
    'lofi_ep':      dict(label='lo-fi electric piano', bpm=(66, 84), swing=(.08, .16), sev=True, lp=3200, wet=.3,
                         layers={'comp': ('epiano', 'block2', 55, 1.0), 'arp': ('epiano', 'broken8', 67, .45), 'bass': ('bass', 'root', 40, .6),
                                 'perc': ('brush', 'brush3', 0, .2), 'mel': ('celesta', 'melody', 72, .35)},
                         base=['comp', 'arp'], extras=['bass', 'perc', 'mel']),
    'pizz_celesta': dict(label='pizzicato and celesta', bpm=(72, 96), swing=(0, .08), sev=False, lp=3800, wet=.32,
                         layers={'walk': ('pizz', 'walk', 43, 1.0), 'cel': ('celesta', 'melody', 74, .55), 'stab': ('pizz', 'offbeat', 57, .45),
                                 'pad': ('pad', 'block', 55, .35), 'arp': ('celesta', 'quarters', 67, .35)},
                         base=['walk', 'cel'], extras=['stab', 'pad', 'arp']),
    'synth_arp':    dict(label='soft synth arpeggio', bpm=(78, 100), swing=(0, .05), sev=True, lp=3600, wet=.3,
                         layers={'arp': ('synth', 'broken16', 60, 1.0), 'pad': ('pad', 'block', 52, .55), 'bass': ('bass', 'root', 38, .6),
                                 'mel': ('pluck', 'melody', 69, .4), 'perc': ('shaker', 'shaker', 0, .18)},
                         base=['arp', 'pad'], extras=['bass', 'mel', 'perc']),
    'kalimba_bass': dict(label='kalimba and bass', bpm=(70, 94), swing=(.05, .15), sev=False, lp=4000, wet=.28,
                         layers={'kal': ('kalimba', 'ostinato', 62, 1.0), 'bass': ('bass', 'synco', 38, .7), 'pad': ('pad', 'block', 55, .35),
                                 'perc': ('shaker', 'shaker', 0, .2), 'mel': ('kalimba', 'melody', 74, .45)},
                         base=['kal', 'bass'], extras=['pad', 'perc', 'mel']),
}

# ---------------- note generation ----------------
def _motif(seed, lo):
    r = np.random.default_rng(seed); k = int(r.integers(3, 6))
    pos = sorted(r.choice([0, 1, 1.5, 2, 3, 4, 4.5, 5, 6, 6.5], k, replace=False))
    deg = [int(r.choice([0, 2, 4]))]
    for _ in range(k - 1): deg.append(int(np.clip(deg[-1] + r.choice([-2, -1, 1, 2]), -1, 7)))
    durs = [min(1.6, (pos[i + 1] - pos[i]) if i + 1 < k else 2.0) for i in range(k)]
    return [(p, d, du, .55 + .25 * (i == 0)) for i, (p, d, du) in enumerate(zip(pos, deg, durs))]

def _swing(pos, sw):
    fr = pos % 1
    if abs(fr - .5) < 1e-6: return pos + sw * .5
    if abs(fr - .25) < 1e-6 or abs(fr - .75) < 1e-6: return pos + sw * .25
    return pos

def bar_notes(fam, st, layer, cdeg, ndeg, bar_idx, t0, beat, mode, key, rng, hum):
    inst, pat, lo, w = fam['layers'][layer]; lo += st['register'].get(layer, 0); out = []
    tr = st.get('transpose', 0); key = key + tr
    sev = fam['sev'] and inst in ('pad', 'epiano', 'felt')
    tones = place(chord(mode, cdeg, sev), key, lo)
    def push(pos, m, dur, vel):
        t = t0 + _swing(pos, st['swing']) * beat + rng.normal(0, .010 * hum)
        out.append((max(0, t), m, dur * beat, vel * (1 + rng.normal(0, .07 * hum)), inst, layer))
    if pat == 'melody':
        mot = st['motifs'].get(layer) or _motif(7, lo); half = bar_idx % 2; rep = (bar_idx // 2) % 4
        for p, d, du, v in mot:
            if (p >= 4) != bool(half): continue
            if rep == 3 and (p, d) == mot[-1][:2]: d += 2  # every 4th time round the motif bends: tiny prediction error
            out_m = scale_midi(mode, key, cdeg + d, lo)
            push(p - 4 * half, out_m, du, v)
        return out
    for pos, idx, dur, vel in PAT[pat]:
        if idx is None: push(pos, 0, dur, vel)
        elif idx == 'all': [push(pos, m, dur, vel * .8) for m in tones]
        elif idx == 'roll': [push(pos + .06 * i, m, dur - .06 * i, vel * (.85 if i else 1)) for i, m in enumerate(tones)]
        elif idx == 'approach': push(pos, place(chord(mode, ndeg), key, lo)[0] - 1, dur, vel)
        else:
            n = len(tones); push(pos, tones[idx % n] + 12 * (idx // n), dur, vel)
    return out

# ---------------- render ----------------
def _ramp(pts, n, cr=200):
    """Piecewise-linear gain from [(t, g), ...] at control rate, upsampled."""
    tt = np.arange(0, n / SR, 1 / cr); pts = sorted(pts); g = np.interp(tt, [p[0] for p in pts], [p[1] for p in pts])
    return np.interp(np.arange(n) / SR, tt, g)

def _state_at(sections, t):
    s = sections[0]
    for x in sections:
        if x['t'] <= t + 1e-6: s = x
    return s

def render(genome, total, sections=None, events=(), seed=None, fade_in=1.0, fade_out=2.0, level_db=-29.0):
    """genome['music'] -> numpy mono track of length total + 3 s. sections: [{t, layers, bpm, register, relative}],
    events: resolved surprise events with absolute times (kind drop / lift / rest)."""
    G = genome['music']; fam = FAMILIES[G['family']]; mode = G['mode']; key = KEYS.index(G['key'])
    prog = PROGRESSIONS[G['progression']]; hum = G.get('humanise', .6)
    rng = np.random.default_rng(seed if seed is not None else genome.get('seed', 1))
    if not sections: sections = [{'t': 0, 'layers': list(fam['base']), 'bpm': G['bpm'], 'register': {}, 'relative': False}]
    sections = sorted(sections, key=lambda s: s['t'])
    for i, s in enumerate(sections):
        s.setdefault('register', {}); s.setdefault('relative', False); s.setdefault('bpm', G['bpm'])
        s['swing'] = G.get('swing', 0); s['motifs'] = {L: _motif(genome.get('seed', 1) * 31 + i * 7 + j, fam['layers'][L][2] + s['register'].get(L, 0))
                                                         for j, L in enumerate(fam['layers']) if fam['layers'][L][1] == 'melody'}
    drops = sorted([e for e in events if e['kind'] == 'drop'], key=lambda e: e['t'])
    lift = next((e for e in events if e['kind'] == 'lift'), None)
    rests = [e for e in events if e['kind'] == 'rest']
    n = int((total + 3) * SR)
    cuts = sorted({0.0, *[d['return_at'] for d in drops], *([lift['t']] if lift else [])} - {None})
    cuts = [c for c in cuts if c < total] + [total + 1.0]

    def state(t):
        st = dict(_state_at(sections, t)); st['layers'] = list(st['layers']); st['register'] = dict(st['register'])
        for d in drops:
            if t >= d['return_at'] and d.get('new_layer') and d['new_layer'] not in st['layers']: st['layers'].append(d['new_layer'])
            if d['silence_at'] - 0.02 <= t < d['return_at']: st['layers'] = []
        if lift and t >= lift['t']:
            sh = lift.get('shape', 'step-up')
            if sh == 'step-up': st['transpose'] = lift.get('transpose', 2); st['layers'] = list(dict.fromkeys(st['layers'] + fam['extras'][:1]))
            elif sh == 'full': st['layers'] = list(fam['layers'])
            elif sh == 'strip': st['layers'] = [fam['base'][0]]
        for r in rests:
            if r['t'] <= t < r['t'] + r.get('dur', 2.5) and r['layer'] in st['layers'] and len(st['layers']) > 1: st['layers'].remove(r['layer'])
        return st

    notes = []
    for a, b in zip(cuts, cuts[1:]):
        t, bi = a, 0
        while t < b - 0.05:
            st = state(t + 0.01); beat = 60 / st['bpm']; rel = 5 if mode in ('major', 'lydian') else 2
            cd = prog[bi % len(prog)]; nd = prog[(bi + 1) % len(prog)]
            if st['relative']:
                c2, n2 = (cd + rel) % 7, (nd + rel) % 7
                cd = cd if diminished(mode, c2) else c2; nd = nd if diminished(mode, n2) else n2
            for L in st['layers']:
                for nt in bar_notes(fam, st, L, cd, nd, bi, t, beat, mode, key, rng, hum):
                    if nt[0] < b - 0.02: notes.append(nt)
            t += 4 * beat; bi += 1

    layers = {}; cache = {}
    for t0, m, dur, vel, inst, L in notes:
        kq = (inst, m, round(dur * 20) / 20)
        if inst in NOISY: w = INSTR[inst](0, dur)
        else:
            if kq not in cache: cache[kq] = INSTR[inst](mf(m), kq[2])
            w = cache[kq]
        buf = layers.setdefault(L, np.zeros(n)); i = int(t0 * SR); k = min(len(w), n - i)
        if k > 0: buf[i:i + k] += w[:k] * vel

    # drop automation per layer (thin out over the run-up, one layer stays until the silence)
    gains = {L: [(0, 1), (total + 3, 1)] for L in layers}
    for d in drops:
        keep = d.get('keep')
        for L in layers:
            g0 = d['thin_from']; g1 = d['silence_at'] - (0.05 if L == keep else 0.4)
            gains[L] += [(g0, 1), (max(g0 + .1, g1), 0), (d['return_at'] - .01, 0), (d['return_at'], 1)]
    mix = np.zeros(n)
    for L, buf in layers.items():
        p = _win_power(buf, 4410); act = p[p > 1e-7]
        rms = np.sqrt(act.mean()) if len(act) else 1.0
        buf = buf / (rms + 1e-9) * fam['layers'][L][3] * 0.1
        buf = sa.fft_filter(buf, lo=60 if fam['layers'][L][0] == 'bass' else 85)
        mix += buf * _ramp(gains[L], n)
    mix = sa.fft_filter(mix, hi=fam['lp'])
    mix = _reverb(mix, fam['wet'], 2.2, rng)
    # master: fade in/out, true silence on each drop line, gentle return
    pts = [(0, 0), (fade_in, 1), (total - fade_out, 1), (total, 0), (total + 3, 0)]
    for d in drops:
        pts += [(d['silence_at'] - 0.3, 1), (d['silence_at'] + 0.05, 0), (d['return_at'] - 0.05, 0), (d['return_at'] + 0.8, 1)]
    mix *= _ramp(pts, n)
    # soft peak control: a slow envelope limiter 9 dB over the body of the track (no bell pokes out of the bed)
    env = np.sqrt(sa.smooth_env(mix ** 2, 0.02, 0.25)) + 1e-9
    thr = np.percentile(env[env > 1e-5], 90) * 10 ** (9 / 20); mix *= np.minimum(1.0, thr / env)
    # loudness: match the approved bed (90th percentile of 100 ms RMS)
    p = 10 * np.log10(_win_power(mix, 4410) + 1e-12)
    mix *= 10 ** ((level_db - np.percentile(p[p > -80], 90)) / 20)
    return mix

def _win_power(x, w):
    m = len(x) // w; return (x[:m * w] ** 2).reshape(m, w).mean(1)

def _reverb(x, wet, length, rng):
    n = int(length * SR); ir = rng.standard_normal(n) * np.exp(-np.arange(n) / SR / 0.5); ir = sa.fft_filter(ir, hi=3000); ir /= np.sqrt((ir ** 2).sum())
    L = sa.fast_len(len(x) + n); y = np.fft.irfft(np.fft.rfft(x, L) * np.fft.rfft(ir, L), L)[:len(x)]
    return x * (1 - wet) + y * wet * 0.6

# ---------------- demo: every family back to back ----------------
DEMO = [('felt_piano', 'F', 'major', 70, 'I-vi-IV-V'), ('marimba_pluck', 'G', 'lydian', 88, 'I-II-vi-V'),
        ('warm_pads', 'Eb', 'major', 64, 'I-iii-IV-IV'), ('lofi_ep', 'D', 'major', 76, 'I-IV-vi-V'),
        ('pizz_celesta', 'A', 'dorian', 84, 'i-VII-IV-i'), ('synth_arp', 'E', 'minor', 92, 'i-VI-III-VII'),
        ('kalimba_bass', 'C', 'dorian', 82, 'i-IV-i-IV')]

def demo(out, secs=15.0):
    parts = []
    for i, (f, k, m, b, p) in enumerate(DEMO):
        fam = FAMILIES[f]; g = {'seed': 40 + i, 'music': {'family': f, 'key': k, 'mode': m, 'bpm': b, 'progression': p, 'swing': np.mean(fam['swing'])}}
        secs_ = [{'t': 0, 'layers': list(fam['base']), 'bpm': b}, {'t': secs * .45, 'layers': list(fam['base']) + fam['extras'][:1], 'bpm': b},
                 {'t': secs * .72, 'layers': list(fam['base']) + fam['extras'][:2], 'bpm': b}]
        x = render(g, secs, secs_, seed=i, fade_in=.6, fade_out=1.5)[:int(secs * SR)]
        parts += [x, np.zeros(SR)]; print(f, k, m, b, p, file=sys.stderr)
    sa.save(out, np.concatenate(parts), len(np.concatenate(parts)) / SR)

if __name__ == '__main__':
    if sys.argv[1] == 'demo': demo(sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 15.0)
