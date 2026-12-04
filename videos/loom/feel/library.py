"""v5: the sound library. Turns the vetted model clips (v5work/gen, v5work/vet.json) into playable units for fx.generic.
  one-shots: individual events cut at the clip's measured clear onsets, trimmed at the tail (40 dB under the unit's peak), faded, level-matched by peak
             (fx.generic sets the final loudness of every sound with at_lufs, as it does for synthesis).
  beds and runs: the clip's body, played as a slice when the clip is long enough, else stretched by granular overlap-add (random-position grains,
             sine window at 50% overlap, constant power); grains are copied, never resampled, so the pitch does not change.
The model writes 16 kHz; units are converted to 48 kHz with a polyphase filter (a sample-rate conversion, the pitch stays).
A unit is never the same as the one before it in its class (pick() avoids the last one); a one-shot class with a single unit keeps its synthesis.
  python3 -m feel.library  -> v5work/library.json (units per class, with clip and onset), prints counts"""
import json, os, numpy as np, soundfile as sf
from scipy import signal
from .paths import p
SR = 48000
# one-shot unit class -> (clip classes it is cut from, longest unit in s)
ONE = {'chew': (('chew',), .22), 'lick': (('lick',), .25), 'sniff': (('sniff',), .45), 'graze': (('graze',), .45), 'steps': (('steps',), .25),
       'gallop': (('gallop', 'steps'), .22), 'breath': (('breath',), .7), 'head_shake': (('head_shake',), .5), 'shock': (('shock',), 1.2),
       'thud': (('thud',), .9), 'dust': (('dust',), 1.3), 'launch': (('launch',), 2.6), 'whoosh': (('whoosh',), .5), 'flame': (('flame',), 2.0),
       'scrape': (('drag',), .25), 'grumble': (('grumble',), .5)}
# bed class -> clip classes; 'flame_body' is the flame clips after their first onset (the burning, for the distant burn)
BED = {'drag': ('drag',), 'grumble': ('grumble',), 'arcing': ('arcing',), 'hum': ('hum',), 'wind': ('wind',), 'crickets': ('crickets',), 'flame_body': ('flame',)}
def to48(y): return signal.resample_poly(y.astype(np.float64), 3, 1).astype(np.float32)
def hp40(y): return signal.sosfilt(signal.butter(4, 40, 'hp', fs=SR, output='sos'), y).astype(np.float32)
def fade(y, a=.002, b=.02):
    n = len(y); g = np.ones(n, np.float32); na = min(n // 4, int(a * SR)); nb = min(n // 3, int(b * SR))
    if na: g[:na] = np.linspace(0, 1, na)
    if nb: g[-nb:] = np.linspace(1, 0, nb) ** 2
    return y * g
def env_db(y, ms=5):
    h = max(1, int(ms / 1000 * SR)); return 20 * np.log10(np.sqrt(np.convolve(y ** 2, np.ones(h) / h, 'same')) + 1e-9)
def cut(y48, onsets, i, maxlen):
    a = max(0, int((onsets[i] - .005) * SR)); b = int((onsets[i + 1] - .005) * SR) if i + 1 < len(onsets) else len(y48); b = min(b, a + int(maxlen * SR), len(y48))
    u = y48[a:b]
    if len(u) < int(.04 * SR): return None
    # v5 fix: a unit starts at its own attack (the first point within 12 dB of its peak, less 5 ms), so the sound lands on the event time, not
    # up to 150 ms after it (units cut at a loosely backtracked onset carried a quiet lead-in; the judge's eating rule caught it)
    e2 = env_db(u, 2); s0 = max(0, int(np.argmax(e2 >= e2.max() - 12)) - int(.005 * SR)); u = u[s0:]
    if len(u) < int(.04 * SR): return None
    cut.attack = (a + s0) / SR
    e = env_db(u); above = np.where(e > e.max() - 40)[0]; u = u[:max(int(.04 * SR), above[-1] + 1)]
    return fade(u, .002, min(.03, .2 * len(u) / SR))
class Library:
    def __init__(self, vetf=None, gen=None):
        vetf = vetf or p('v5work', 'vet.json'); gen = gen or p('v5work', 'gen'); rows = [r for r in json.load(open(vetf)) if r['ok']]
        self.units, self.beds, self.last, self.single = {}, {}, {}, {}
        clips = {}
        for r in rows:
            y, sr = sf.read(os.path.join(gen, r['clip'] + '.flac'), dtype='float32'); assert sr == 16000
            clips[r['clip']] = (r, hp40(to48(y)))
        for uc, (srcs, mx) in ONE.items():
            L = []
            for k, (r, y) in clips.items():
                if r['cls'] not in srcs or not r['onsets']: continue
                pk = np.abs(y).max()
                for i in range(len(r['onsets'])):
                    u = cut(y, r['onsets'], i, mx)
                    if u is None or np.abs(u).max() < pk * 10 ** (-15 / 20): continue        # weak events in the clip are not units
                    if any(x['clip'] == k and abs(x['onset'] - cut.attack) < .03 for x in L): continue   # the same event cut twice
                    L.append({'y': (u / np.abs(u).max() * .5).astype(np.float32), 'clip': k, 'onset': round(cut.attack, 3)})
            if len(L) >= 2: self.units[uc] = L[:30]                       # one unit cannot vary: the class keeps its synthesis
            elif L: self.single[uc] = L
        for bc, srcs in BED.items():
            L = []
            for k, (r, y) in clips.items():
                if r['cls'] not in srcs: continue
                a = int((r['onsets'][0] + .5) * SR) if bc == 'flame_body' and r['onsets'] else int(.2 * SR); b = len(y) - int(.2 * SR)
                if b - a < int(.8 * SR): continue
                body = y[a:b]; L.append({'y': (body / (np.sqrt((body ** 2).mean()) + 1e-9) * .1).astype(np.float32), 'clip': k, 'onset': a / SR})
            if L: self.beds[bc] = L
    def has(self, uc): return uc in self.units
    def has_bed(self, bc): return bc in self.beds
    def _pick(self, key, L, rng):
        i = int(rng.integers(len(L)))
        if len(L) > 1 and i == self.last.get(key): i = (i + 1 + int(rng.integers(len(L) - 1))) % len(L)
        self.last[key] = i; return L[i], i
    def one(self, uc, rng, maxlen=None):
        """-> (mono unit, origin string). maxlen trims the unit (with a fade) to that length."""
        u, i = self._pick(uc, self.units[uc], rng); y = u['y']
        if maxlen and len(y) > maxlen * SR: y = fade(y[:int(maxlen * SR)], .002, min(.03, maxlen / 4))
        return y.copy(), f"{u['clip']}@{u['onset']:.3f}"
    def bed(self, bc, dur, rng):
        """-> (mono bed of dur s, origin). A slice when the clip is long enough, else granular overlap-add of the clip (no pitch change)."""
        u, i = self._pick('bed:' + bc, self.beds[bc], rng); src = u['y']; n = int(dur * SR)
        if len(src) >= n:
            a = int(rng.integers(0, len(src) - n + 1)); y = src[a:a + n].copy(); how = 'slice'
        else:
            g = int(.25 * SR); h = g // 2; w = np.sin(np.pi * (np.arange(g) + .5) / g).astype(np.float32); y = np.zeros(n + g, np.float32)
            for s in range(0, n, h):
                a = int(rng.integers(0, len(src) - g)); y[s:s + g] += src[a:a + g] * w
            y = y[:n]; how = 'granular'
        return y, f"{u['clip']} {how}"
def summary(L):
    return {'units': {k: [{'clip': u['clip'], 'onset': u['onset'], 'len_s': round(len(u['y']) / SR, 3)} for u in v] for k, v in L.units.items()},
            'beds': {k: [{'clip': u['clip'], 'len_s': round(len(u['y']) / SR, 2)} for u in v] for k, v in L.beds.items()}}
if __name__ == '__main__':
    L = Library(); s = summary(L); json.dump(s, open(p('v5work', 'library.json'), 'w'), indent=1)
    s['single_unit_kept_synth'] = sorted(L.single); json.dump(s, open(p('v5work', 'library.json'), 'w'), indent=1); print('single unit, synth kept:', sorted(L.single))
    print('one-shot units:', {k: len(v) for k, v in L.units.items()}); print('beds:', {k: len(v) for k, v in L.beds.items()})
