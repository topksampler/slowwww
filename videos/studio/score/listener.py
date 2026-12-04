"""Score v2: the Listener, the shared field, the attention auction, evolution, and the glitch hunter.

The FIELD is one canvas of time frames x 24 critical bands. Every stem writes its energy into it (voice, music, bed, each cue).
Agents never message each other: the mixer and the Listener read the field, and every proposal is judged by what it does there.

  F = Field(voice, music, bed, timing, events, templates)      # band energies, computed once (stems are linear, so mixes are sums)
  L = Listener(F, lexicon)                                     # a simulated viewer
  score, detail = L.hear(genome, candidates)                   # judge one whole mix: clarity, load, meaning, surprise, presence
  best = evolve(L, candidates, ...)                            # a population of mixes; the Listener picks the survivors
"""
import numpy as np, json, os, math
SR = 44100; HOP = 882; NFFT = 2048                         # 20 ms frames
EDGES = [20, 100, 200, 300, 400, 510, 630, 770, 920, 1080, 1270, 1480, 1720, 2000, 2320, 2700, 3150, 3700, 4400, 5300, 6400, 7700, 9500, 12000, 15500]  # Bark bands
IMP = np.array([0, .01, .03, .04, .05, .055, .06, .065, .07, .07, .07, .07, .065, .06, .06, .055, .05, .045, .04, .03, .02, .01, .005, 0.]); IMP = IMP / IMP.sum()  # band importance (after ANSI S3.5 SII)
VALUE = {'fault': 1.0, 'land': .9, 'ask': .8, 'wrong': .8, 'recap': .7, 'turn': .5, 'run': .5, 'place': .35}

def bands(x):
    """|STFT|^2 summed into the 24 critical bands: (24, frames)."""
    n = len(x) // HOP + 1; out = np.zeros((24, n)); win = np.hanning(NFFT); f = np.fft.rfftfreq(NFFT, 1 / SR)
    idx = [(f >= EDGES[i]) & (f < EDGES[i + 1]) for i in range(24)]
    xp = np.pad(x, (NFFT // 2, NFFT))
    for s in range(0, n, 2048):  # blocks of frames, vectorised
        e = min(n, s + 2048); fr = np.lib.stride_tricks.sliding_window_view(xp, NFFT)[s * HOP:e * HOP:HOP] * win
        P = np.abs(np.fft.rfft(fr, axis=1)) ** 2
        for i in range(24): out[i, s:e] = P[:, idx[i]].sum(1)
    return out + 1e-12

def word_frames(timing):
    W, t0 = [], 0.0
    for b in timing:
        for w in b['words']: W.append((b['id'], w[0], int((t0 + w[1]) * SR / HOP), max(int((t0 + w[1]) * SR / HOP) + 1, int((t0 + w[1] + w[2]) * SR / HOP))))
        t0 += b['dur']
    return W

class Field:
    def __init__(self, voice, music, bed, timing, events, templates, total):
        self.nf = int(total * SR / HOP) + 2; P = lambda a: np.pad(a, (0, max(0, len(voice) - len(a))))[:len(voice)]
        self.V, self.M, self.B = [bands(P(a))[:, :self.nf] for a in (voice, music, bed)]
        self.nf = min(self.nf, self.V.shape[1], self.M.shape[1], self.B.shape[1]); self.V, self.M, self.B = self.V[:, :self.nf], self.M[:, :self.nf], self.B[:, :self.nf]
        self.T = {k: bands(v) for k, v in templates.items()}       # each cue sound's band profile
        self.words = word_frames(timing); self.timing = timing
        sp = np.zeros(self.nf)
        self.words = [w for w in self.words if w[2] < self.nf]
        for _, _, a, e in self.words: sp[a:e] = 1
        self.speech = sp
        vb = self.V / (self.V.sum(0, keepdims=True) + 1e-12)       # where in frequency the voice lives, frame by frame
        self.claim = np.clip(10 * np.log10(self.V / np.median(self.V, axis=1, keepdims=True)) / 20, 0, 1) * (sp > 0)  # the voice's claim on each band
        # load: speech rate (syllables per second over 2 s) + drawing activity
        syl = np.zeros(self.nf)
        for _, w, a, e in self.words: syl[a] += max(1, len([c for c in w.lower() if c in 'aeiouy']) * 0.8)
        k = int(2 * SR / HOP); rate = np.convolve(syl, np.ones(k), 'same') / 2.0
        act = np.zeros(self.nf)
        for ev in events:
            if ev['k'] in ('sketch', 'write', 'cam'): a = int(ev['t'] * SR / HOP); act[a:a + int(ev.get('d', .3) * SR / HOP)] += 1
        act = np.convolve(act, np.ones(k), 'same') / k
        self.load = np.clip(rate / 5.0, 0, 1.2) * 0.7 + np.clip(act, 0, 1) * 0.3

class Listener:
    """A simulated viewer. Hears a whole mix through the field and reports what a person would experience."""
    def __init__(self, F, lexicon=None):
        self.F = F; self.lex = lexicon or {'counts': {}, 'pairs': {}}

    def place(self, g, cands):
        """The attention auction. Each cue bids its value; the price at t is the viewer's load there plus the echo of cues already playing."""
        F = self.F; lam = 1.0; taken = []  # the price belongs to the viewer, so it is not a gene
        echo = np.zeros(F.nf); k = np.arange(-int(8 * SR / HOP), int(8 * SR / HOP))
        bump = np.exp(-np.abs(k) * HOP / SR / 2.5)
        order = sorted(cands, key=lambda c: -(VALUE[c['sound']] * (0.6 + c.get('tension', 0.5)) + g['bias'].get(c['key'], 0)))
        for c in order:
            fr = int(c['t'] * SR / HOP)
            if fr >= F.nf: continue
            value = VALUE[c['sound']] * (0.6 + c.get('tension', 0.5)) + g['bias'].get(c['key'], 0)
            price = lam * (F.load[fr] + echo[fr])
            if value <= price or any(abs(c['t'] - t['t']) < getattr(self, 'min_gap', 1.2) for t in taken): continue
            taken.append(dict(c, value=round(value, 3), price=round(float(price), 3)))
            a, e = max(0, fr + k[0]), min(F.nf, fr + k[-1] + 1); echo[a:e] += bump[a - fr - k[0]: e - fr - k[0]]
        return sorted(taken, key=lambda c: c['t'])

    def other(self, g, cues):
        """Energy of everything that is not the voice, after the mixer's band carve (music yields the bands the voice claims)."""
        F = self.F; d = lambda x: 10 ** (x / 10)
        duck = 1 - (1 - d(g['duck'])) * np.convolve(F.speech, np.ones(30) / 30, 'same')
        carve = 1 - (1 - d(g['carve'])) * F.claim
        bduck = 1 - (1 - d(g.get('bedduck', -6))) * np.convolve(F.speech, np.ones(30) / 30, 'same')
        O = F.M * d(g['music']) * duck * carve + F.B * d(g['bed']) * bduck * carve
        for c in cues:
            T = F.T[c['sound']]; a = int(c['t'] * SR / HOP); e = min(F.nf, a + T.shape[1])
            if a < F.nf: O[:, a:e] += T[:, :e - a] * d(g['fx'] + FXDB.get(c['sound'], -24) + 18)  # templates peak at -18 dBFS
        return O

    def hear(self, g, cands):
        F = self.F; cues = self.place(g, cands); O = self.other(g, cues)
        # 1. clarity: a per-word Speech Intelligibility Index. Each band's audibility is (SNR + 15) / 30, clipped to 0..1,
        #    weighted by how much that band matters for understanding speech (peaks around 1 to 4 kHz), not by where the energy is.
        sii = []
        for _, w, a, e in F.words:
            v, o = F.V[:, a:e].sum(1), O[:, a:e].sum(1)
            aud = np.clip((10 * np.log10(v / o) + 15) / 30, 0, 1); sii.append(float((IMP * aud).sum()))
        sii = np.array(sii); clarity = float(sii.mean())
        masked = [F.words[i][1] for i in np.where(sii < 0.75)[0]]; smr = sii
        # 2. presence: music should be felt in the gaps (about 12 dB under the voice) and only just under speech (about 24 dB under)
        vl = 10 * np.log10(F.V.sum(0)[F.speech > 0].mean()); ml = 10 * np.log10(O.sum(0) + 1e-12)
        gap = ml[F.speech == 0].mean() - vl if np.any(F.speech == 0) else -20; und = ml[F.speech > 0].mean() - vl
        presence = math.exp(-((gap + 12) / 5) ** 2) * 0.5 + math.exp(-((und + 28) / 5) ** 2) * 0.5
        # 3. meaning and surprise: the viewer's model of the sound language, learned across the series (a Markov chain over sound words)
        cnt, pr = dict(self.lex['counts']), {k: dict(v) for k, v in self.lex['pairs'].items()}; prev = None; wundt = []; novel = 0
        for c in cues:
            s = c['sound']; row = pr.get(prev or '^', {}); p = (row.get(s, 0) + 0.5) / (sum(row.values()) + 0.5 * len(VALUE))
            bits = -math.log2(p); wundt.append(math.exp(-((bits - 2.2) / 1.4) ** 2))  # pleasant surprise peaks in the middle
            if cnt.get(s, 0) == 0: novel += 1
            cnt[s] = cnt.get(s, 0) + 1; pr.setdefault(prev or '^', {}); pr[prev or '^'][s] = pr[prev or '^'].get(s, 0) + 1; prev = s
        # 4. reward of the auction: value minus price of everything that played, against the attention it cost
        surplus = sum(c['value'] - c['price'] for c in cues) / max(1, len(F.timing))
        lone = sum(1 for i, c in enumerate(cues) if c['sound'] == 'ask' and not any(k['sound'] in ('land', 'wrong') and 0 < k['t'] - c['t'] < 40 for k in cues[i + 1:]))
        J = 6.0 * clarity - 4.0 * len(masked) / max(1, len(F.words)) + 1.5 * presence + 1.0 * (np.mean(wundt) if wundt else 0) + 2.0 * surplus - 0.15 * lone - 0.05 * max(0, novel - 4)
        return J, {'cues': cues, 'clarity': round(clarity, 4), 'masked_words': masked[:20], 'n_masked': len(masked), 'music_in_gaps_db': round(float(gap), 1),
                   'music_under_speech_db': round(float(und), 1), 'presence': round(presence, 3), 'wundt': round(float(np.mean(wundt)) if wundt else 0, 3),
                   'surplus': round(surplus, 3), 'unanswered_asks': lone, 'score': round(float(J), 4)}

FXDB = {'ask': -22, 'land': -21, 'wrong': -24, 'recap': -22, 'run': -27, 'place': -26, 'turn': -26, 'fault': -19}  # relative to voice

def evolve(L, cands, pop=20, gens=8, seed=3, log=None):
    """A population of whole mixes. Genes: auction price (lam), stem levels, duck and carve depth, a per-cue bias, small time nudges.
    The Listener scores every mix; the top quarter survives and breeds."""
    r = np.random.default_rng(seed)
    def rand():
        return {'lam': float(r.uniform(.6, 1.6)), 'music': float(r.uniform(-12, 4)), 'fx': float(r.uniform(-4, 3)), 'bed': float(r.uniform(-8, 2)),
                'duck': float(r.uniform(-12, -4)), 'carve': float(r.uniform(-12, -2)), 'bedduck': float(r.uniform(-12, -2)), 'bias': {}, 'nudge': {}}
    def mutate(g):
        h = json.loads(json.dumps(g))
        for k, s in (('lam', .15), ('music', 1.5), ('fx', 1.0), ('bed', 1.5), ('duck', 1.0), ('carve', 1.0), ('bedduck', 1.0)):
            if r.random() < .5: h[k] = float(h[k] + r.normal(0, s))
        for c in r.choice(cands, size=min(4, len(cands)), replace=False):
            h['bias'][c['key']] = float(np.clip(h['bias'].get(c['key'], 0) + r.normal(0, .25), -1, 1))
        h['lam'] = float(np.clip(h['lam'], .3, 3)); h['duck'] = float(np.clip(h['duck'], -15, -2)); h['carve'] = float(np.clip(h['carve'], -15, 0)); h['bedduck'] = float(np.clip(h['bedduck'], -15, 0))
        return h
    def cross(a, b):
        h = {k: (a if r.random() < .5 else b)[k] for k in ('lam', 'music', 'fx', 'bed', 'duck', 'carve', 'bedduck')}
        h['bias'] = {**a['bias'], **{k: v for k, v in b['bias'].items() if r.random() < .5}}; h['nudge'] = {}; return h
    P = [rand() for _ in range(pop)]; best = None; hist = []
    for gen in range(gens):
        scored = sorted(((L.hear(g, cands)[0], i, g) for i, g in enumerate(P)), key=lambda x: -x[0])
        if best is None or scored[0][0] > best[0]: best = (scored[0][0], scored[0][2])
        hist.append({'gen': gen, 'best': round(scored[0][0], 4), 'median': round(scored[len(scored) // 2][0], 4)})
        if log: log(hist[-1])
        elite = [g for _, _, g in scored[:max(2, pop // 4)]]
        P = elite + [mutate(cross(elite[r.integers(len(elite))], elite[r.integers(len(elite))])) for _ in range(pop - len(elite))]
    return best[1], hist

def glitch_hunt(templates, meanings, bg=None):
    """Antibodies: CLAP hears each sound (over a slice of the real background) and compares 'what it means' with 'what a glitch sounds like'."""
    import torch, scipy.signal as ss
    from transformers import ClapModel, ClapProcessor
    m = ClapModel.from_pretrained("laion/larger_clap_general").eval(); p = ClapProcessor.from_pretrained("laion/larger_clap_general")
    glitch = ['an error beep from a computer', 'digital glitch noise', 'static noise burst', 'a system alert sound']
    out = {}
    for k, a in templates.items():
        x = a.copy()
        if bg is not None: x = x + bg[:len(x)] * 0.5
        x48 = ss.resample_poly(x, 160, 147).astype(np.float32)
        inp = p(text=[meanings[k]] + glitch, audio=[x48], sampling_rate=48000, return_tensors='pt', padding=True)
        with torch.no_grad():
            o = m(**inp); sims = torch.nn.functional.cosine_similarity(o.audio_embeds, o.text_embeds).tolist()
        out[k] = {'meaning': round(sims[0], 3), 'glitch': round(max(sims[1:]), 3), 'flag': max(sims[1:]) > sims[0]}
    return out
