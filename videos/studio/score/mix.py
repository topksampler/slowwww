"""Effects renderer, mixer and critic.

  sfx(cues, genome, foley, total)          -> (effects stem, bed stem)
  mix(voice, music, fx, bed, timing, analysis, levels) -> final mix + stems after automation
  critic(...)                               -> report dict + list of fixes the conductor can apply
Levels are dB offsets the conductor may change between rounds: music, fx, bed, duck."""
import os, sys, json, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
import softaudio as sa
SR = sa.SR

def db(x): return 10 ** (x / 20)
def hp(x, f): return sa.fft_filter(x, lo=f)

def tonal(sound, G, rng, timbre=None):
    """Sound words in the episode's key and timbre. Index into the genome's note scale (5 notes per octave, tonic at 0, 5, 10).
    timbre overrides the genome's (the glitch hunter swaps a timbre that reads as an error)."""
    tim = timbre or G['sfx'].get('timbre_override', {}).get(sound) or G['sfx']['note_timbre']; sc = G['sfx']['note_scale']
    def notes(idx, gap, g, up=0, att=0.04):
        n = int((2.4 + gap * len(idx)) * SR); out = np.zeros(n)
        for j, k in enumerate(idx):
            s = sa.note2(tim, sc[k] + up, g * (0.8 if j == 0 and len(idx) > 1 else 1.0), cents=rng.normal(0, 4), attack=att)
            a = int((j * gap + abs(rng.normal(0, 0.008))) * SR); m = min(len(s), n - a); out[a:a + m] += s[:m]
        return out
    if sound == 'ask':   return notes([2, 4], 0.16, 1.0)            # rising, left open
    if sound == 'land':  return notes([3, 5], 0.12, 1.0)            # steps home to the tonic
    if sound == 'wrong': return notes([4, 1], 0.24, 0.8, up=-12, att=0.07)  # falls, lower and softer
    if sound == 'recap': return notes([0, 2, 3, 5], 0.11, 0.9)      # the chord, rising
    return None

def load_foley(path):
    import soundfile as sf, scipy.signal as ss
    a, sr = sf.read(path); a = a if a.ndim == 1 else a.mean(1)
    if sr != SR: a = ss.resample_poly(a, SR, sr)
    idx = np.where(np.abs(a) > 0.02 * np.abs(a).max())[0]
    a = a[max(0, idx[0] - 200): idx[-1] + 2000] if len(idx) else a
    a = hp(a, 150); f = int(0.03 * SR); a[-f:] *= np.linspace(1, 0, f)
    return a / (np.abs(a).max() + 1e-9)

FX_PEAK = {'ask': -22, 'land': -21, 'wrong': -24, 'recap': -22, 'run': -27, 'place': -26, 'turn': -26, 'fault': -19}

def sfx(cues, G, foley, total, events, lv):
    rng = np.random.default_rng(G.get('seed', 1) + 7); fx = sa.Bus(total)
    for c in cues:
        s = tonal(c['sound'], G, rng)
        if s is None:
            p = foley.get(c['sound'])
            if not p: continue
            s = load_foley(p)
        s = s / (np.abs(s).max() + 1e-9) * db(FX_PEAK[c['sound']] + c.get('gain_db', 0))
        fx.add(c['t'], s)
    x = hp(sa.reverb(fx.x, 0.22), 150) * db(lv.get('fx', 0))
    bed = sa.drawing_bed2(events, total, G['sfx']['texture'], gain=0.014, seed=G.get('seed', 1))
    bed = hp(np.pad(bed, (0, max(0, len(x) - len(bed))))[:len(x)], 200) * db(lv.get('bed', 0))
    return x, bed

def speech_mask(timing, n, pad=0.08):
    m = np.zeros(n); t0 = 0.0
    for b in timing:
        for w in b['words']:
            a, e = int((t0 + w[1] - pad) * SR), int((t0 + w[1] + w[2] + pad) * SR); m[max(0, a):max(0, e)] = 1
        t0 += b['dur']
    return m

def follow(x, attack, release, cr=1000):
    step = SR // cr; c = x[::step]; out = np.zeros_like(c); v = 0.0; ka, kr = np.exp(-1 / (attack * cr)), np.exp(-1 / (release * cr))
    for i, u in enumerate(c):
        k = ka if u > v else kr; v = k * v + (1 - k) * u; out[i] = v
    return np.repeat(out, step)[:len(x)] if len(out) * step >= len(x) else np.pad(np.repeat(out, step), (0, len(x) - len(out) * step), mode='edge')

def music_states(timing, analysis, n):
    """full = 1, pad = -9 dB, out = silence; ramps of 1.2 s so the change itself is never heard as an event."""
    st = {b['id']: b.get('music', 'full') for b in analysis.get('beats', [])}; g = np.ones(n); t0 = 0.0
    for b in timing:
        a, e = int(t0 * SR), int((t0 + b['dur']) * SR); g[a:e] = {'full': 1.0, 'pad': db(-9), 'out': 0.0}.get(st.get(b['id'], 'full'), 1.0); t0 += b['dur']
    k = int(1.2 * SR); return smooth(g, k)

def smooth(x, k):
    """Centred moving average in O(n) (np.convolve with a long kernel on audio is O(n*k) and stalls)."""
    c = np.concatenate([[0.0], np.cumsum(x)]); h = k // 2; i = np.arange(len(x))
    lo, hi = np.clip(i - h, 0, len(x)), np.clip(i - h + k, 0, len(x))
    return (c[hi] - c[lo]) / k

def loud(x):
    import pyloudnorm as pyln
    return pyln.Meter(SR).integrated_loudness(x)

def mix(voice, music, fx, bed, timing, analysis, lv):
    n = len(voice); P = lambda a: np.pad(a, (0, max(0, n - len(a))))[:n]
    music, fx, bed = P(music), P(fx), P(bed)
    vl = loud(voice); voice = voice * db(-18 - vl)                    # voice to -18 LUFS before anything else
    ml = loud(music) if np.any(music) else -70
    music = hp(music, 60) * db(-18 - 16 + lv.get('music', 0) - ml)   # music 16 dB under the voice when nobody speaks
    env = follow(speech_mask(timing, n), 0.08, 0.6)
    band = sa.fft_filter(music, lo=1000, hi=4000)
    music = (music - 0.5 * band * env) * (1 - (1 - db(-8 + lv.get('duck', 0))) * env) * music_states(timing, analysis, n)
    out = voice + music + fx + bed
    out = out * db(-16 - loud(out))                                   # final loudness -16 LUFS
    pk = np.abs(out).max()
    if pk > db(-1): out = _limit(out, db(-1))
    return out, {'voice': voice, 'music': music, 'fx': fx, 'bed': bed, 'env': env}

def _limit(x, ceil, look=0.005, rel=0.08):
    """Look-ahead peak limiter: gain is the running minimum of ceil/|x| over a short window, released smoothly."""
    from scipy.ndimage import minimum_filter1d
    need = np.minimum(1.0, ceil / (np.abs(x) + 1e-12)); g = minimum_filter1d(need, size=2 * int(look * SR) + 1)
    g = np.minimum(g, 1 - follow(1 - g, 0.0005, rel))
    return x * g

def critic(out, st, timing, cues, lv):
    n = len(out); m = speech_mask(timing, n, pad=0) > 0
    def rms(a, msk): return np.sqrt(np.mean(a[msk] ** 2) + 1e-12)
    vm = 20 * np.log10(rms(st['voice'], m) / rms(st['music'], m)) if np.any(st['music']) else 99
    X = np.abs(np.fft.rfft(st['fx'] + st['bed'])) ** 2; fq = np.fft.rfftfreq(n, 1 / SR); low = 100 * X[fq < 120].sum() / (X.sum() + 1e-12)
    words = []; t0 = 0.0
    for b in timing:
        words += [(t0 + w[1], t0 + w[1] + w[2]) for w in b['words']]; t0 += b['dur']
    inside = [c for c in cues if c['sound'] in ('ask', 'run', 'place', 'recap', 'turn') and any(a + 0.06 < c['t'] < e - 0.04 for a, e in words)]
    per_min = max([sum(1 for k in cues if 0 <= k['t'] - c['t'] < 60) for c in cues] or [0])
    r = {'lufs': round(loud(out), 2), 'peak_db': round(20 * np.log10(np.abs(out).max() + 1e-12), 2), 'voice_over_music_db': round(float(vm), 1),
         'fx_low_pct': round(float(low), 2), 'cues': len(cues), 'max_cues_per_min': per_min, 'cues_inside_words': len(inside)}
    fixes = []
    if vm < 15: fixes.append({'level': 'music', 'by': -(15 - vm) - 1, 'why': f'voice only {vm:.1f} dB over music while speaking'})
    if per_min > 8: fixes.append({'thin': True, 'why': f'{per_min} cues in one minute'})
    if inside: fixes.append({'move_out_of_words': [c['t'] for c in inside], 'why': f'{len(inside)} cues start inside a word'})
    if low > 2: fixes.append({'level': 'fx', 'by': -2, 'why': f'{low:.1f}% of effects energy under 120 Hz'})
    return r, fixes

def move_out(cues, timing):
    """Shift cues that start inside a word to the gap just before that word."""
    words = []; t0 = 0.0
    for b in timing:
        words += [(t0 + w[1], t0 + w[1] + w[2]) for w in b['words']]; t0 += b['dur']
    for c in cues:
        for a, e in words:
            if a + 0.06 < c['t'] < e - 0.04 and c['sound'] in ('ask', 'run', 'place', 'recap', 'turn'):
                c['t'] = round((e + 0.05) if c['sound'] == 'ask' else max(0.0, a - 0.05), 3); break
    return cues
