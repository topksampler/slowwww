"""The field: what the last render measured. Agents read it; nobody writes it. It is the only way agents
'hear' each other's work, so an agent never needs to know that another agent exists."""
import json, os
import numpy as np
from . import dsp
SR = dsp.SR

def phrases(words, gap):
    out = []
    for a, b, *_ in words:
        if out and a - out[-1][1] < gap: out[-1][1] = max(out[-1][1], b)
        else: out.append([a, b])
    return out

class Field:
    def __init__(self, s, stems=None, info=None):
        self.s = s; d = s.doc; self.words = d.get('words', []); self.stems = stems; self.info = info or {}
        pj = os.path.join(s.dir, d['picture'].get('file', 'picture.json'))
        self.picture = json.load(open(pj)) if os.path.exists(pj) else {'els': [], 'cam': [], 'beats': []}
        rt = d['picture'].get('retime') or {}
        for e in self.picture['els']:
            e['t_scene'] = e['t']
            if str(e['id']) in rt: e['t'] = rt[str(e['id'])]
        self.picture['extra'] = d['picture'].get('points') or []
        self.t0 = self.info.get('t0', 0.0); self.t1 = self.info.get('t1', d['duration'])
        self._m = {}; self._b = {}
    # ---- from the document alone ----
    def phrases(self, gap=0.35): return phrases(self.words, gap)
    def gaps(self, min_len=0.18):
        w = self.words; return [(w[i][1], w[i + 1][0]) for i in range(len(w) - 1) if w[i + 1][0] - w[i][1] >= min_len]
    def speaking(self, t, pad=0.0, gap=0.35):
        """Boolean array: is the voice talking at each time in t?"""
        ph = np.array(self.phrases(gap)); t = np.asarray(t, float)
        if not len(ph): return np.zeros(len(t), bool)
        i = np.clip(np.searchsorted(ph[:, 0] - pad, t, 'right') - 1, 0, len(ph) - 1)
        return (t >= ph[i, 0] - pad) & (t <= ph[i, 1] + pad)
    def word_at(self, t):
        for a, b, w, *_ in self.words:
            if a <= t <= b: return w
        return None
    # ---- from the render ----
    def loud(self, stem):
        """Momentary loudness of a stem: (times, LUFS) every 100 ms, session time."""
        if stem not in self._m:
            x = self.others() if stem == 'others' else self.stems[stem]; t, l = dsp.momentary(x); self._m[stem] = (t + self.t0, l)
        return self._m[stem]
    def others(self): return self.stems['music'] + self.stems['fx'] + self.stems['bed']
    def band(self, stem, lo=1500, hi=4500):
        k = (stem, lo, hi)
        if k not in self._b:
            x = self.others() if stem == 'others' else self.stems[stem]; t, l = dsp.band_level(x, lo, hi); self._b[k] = (t + self.t0, l)
        return self._b[k]
    def speech_level(self):
        """Loudness of the voice while it is talking (median of momentary values)."""
        t, l = self.loud('dialogue'); m = self.speaking(t) & (l > -45)
        return float(np.median(l[m])) if m.any() else -99.0
    def margin(self, stem='music', q=50, band=None):
        """How far a stem sits under the voice while the voice talks (LU, larger = further back)."""
        if band: (t, v), (_, o) = self.band('dialogue', *band), self.band(stem, *band)
        else: (t, v), (_, o) = self.loud('dialogue'), self.loud(stem)
        m = self.speaking(t) & (v > -45)
        return float(np.percentile((v - o)[m], q)) if m.any() else 99.0
    def under(self, stem='music', q=85):
        """How far under the voice's own level a stem stays while the voice talks (LU). q=85: true for 85% of the time."""
        t, l = self.loud(stem); m = self.speaking(t)
        return float(self.speech_level() - np.percentile(l[m], q)) if m.any() else 99.0
    def gap_level(self, stem='music', min_gap=1.2):
        """Loudness of a stem inside the pauses between phrases (median)."""
        t, l = self.loud(stem); ph = self.phrases(0.9); keep = np.zeros(len(t), bool)
        for (a0, a1), (b0, b1) in zip(ph, ph[1:]):
            if b0 - a1 >= min_gap: keep |= (t > a1 + 0.5) & (t < b0 - 0.3)
        keep &= l > -70
        return float(np.median(l[keep])) if keep.sum() > 3 else None
