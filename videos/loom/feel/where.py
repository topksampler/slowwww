"""Where a sound comes from. The eye (feel.modal_where) gives each named thing a box in every frame; this turns it into a place for its sound:
  left to right   the box centre -> which ear is louder AND which ear hears it first (up to 0.6 ms), the two cues a listener uses
  how far         the box height against the thing's own largest size in the film -> level, loss of top end, and how much of the place is heard with it
  movement        a sound that lasts follows its source as it moves, block by block
A thing not seen at a moment keeps its last seen place for a second, then falls back to the middle and says so.
  W = Where(where.json, shots, fps); y2, send = W.place(y, t0, 'llama')"""
import json, numpy as np
from scipy import signal, ndimage
SR = 48000
class Where:
    def __init__(s, path, shots=None, fps=24.0, min_score=.33):
        d = json.load(open(path)); fr = d['frames']; ks = sorted(fr); s.fps = fps; s.n = len(ks); s.tracks = {}; s.seen = {}; labels = sorted({l for k in ks for l in fr[k]})
        cuts = sorted({int(round(x['t0'] * fps)) for x in (shots or [])} | {0, s.n})
        for lab in labels:
            x = np.full(s.n, np.nan); h = np.full(s.n, np.nan); y = np.full(s.n, np.nan)
            for i, k in enumerate(ks):
                b = fr[k].get(lab)
                if b and b[1] >= min_score and (b[0][2] - b[0][0]) * (b[0][3] - b[0][1]) < .85: x[i] = (b[0][0] + b[0][2]) / 2; y[i] = (b[0][1] + b[0][3]) / 2; h[i] = b[0][3] - b[0][1]   # a box that is the whole picture is not a place
            ok = ~np.isnan(x); s.seen[lab] = float(ok.mean())
            for a, b in zip(cuts, cuts[1:]):                                              # within a shot: bridge short gaps, smooth the jitter; never across a cut
                seg = slice(a, b); o = ok[seg]
                if o.sum() < 3: x[seg] = np.nan; h[seg] = np.nan; continue
                idx = np.arange(b - a); gap = ndimage.distance_transform_edt(~o)
                for arr in (x, h, y):
                    v = np.interp(idx, idx[o], arr[seg][o]); v = ndimage.median_filter(v, 5, mode='nearest'); v = ndimage.uniform_filter1d(v, 5, mode='nearest'); v[gap > fps] = np.nan; arr[seg] = v   # held for at most a second
            s.tracks[lab] = (x, y, h, float(np.nanpercentile(h, 95)) if ok.any() else 1.0)
    def at(s, lab, t):
        """(pan -1..1, distance in multiples of its closest, seen?) at time t"""
        tr = s.tracks.get(lab)
        if tr is None: return 0.0, 1.5, False
        i = int(np.clip(round(t * s.fps), 0, s.n - 1)); x, y, h, ref = tr
        if np.isnan(x[i]): return 0.0, 1.5, False
        return float(np.clip((x[i] * 2 - 1) * .9, -1, 1)), float(np.clip(ref / max(h[i], 1e-3), 1.0, 6.0)), True
    def place(s, y, t0, lab, block=.02):
        """y (mono or stereo) starting at t0 -> (direct, send): the sound as heard from where the thing is, and what to send to the shared place"""
        m = y.mean(1) if y.ndim == 2 else y; n = len(m); nb = max(1, int(np.ceil(n / (block * SR)))); tb = t0 + (np.arange(nb) + .5) * block
        P = np.array([s.at(lab, t) for t in tb]); pan, dist, ok = P[:, 0], P[:, 1], P[:, 2]
        up = lambda v: np.interp(np.arange(n), (np.arange(nb) + .5) * block * SR, v).astype(np.float32); pan, dist = up(pan), up(dist)
        # distance: quieter (gently: a film is not a physics lab), duller, more of the place
        g = dist ** -0.35; fc = float(np.clip(16000 / np.median(dist) ** 0.9, 3500, 16000)); m2 = signal.sosfilt(signal.butter(1, fc, fs=SR, output='sos'), m).astype(np.float32) if fc < 15500 else m.astype(np.float32)
        a = (pan + 1) * np.pi / 4; L = m2 * np.cos(a) * g * np.sqrt(2); R = m2 * np.sin(a) * g * np.sqrt(2)
        # the far ear hears it later: one fractional delay per ear, from the block's pan (constant over the sound's median pan, to stay click free)
        itd = float(np.median(pan)) * .0006; dl = int(round(max(0, itd) * SR)); dr = int(round(max(0, -itd) * SR))
        if dl: L = np.concatenate([np.zeros(dl, np.float32), L[:-dl]])
        if dr: R = np.concatenate([np.zeros(dr, np.float32), R[:-dr]])
        out = np.stack([L, R], 1).astype(np.float32)
        if y.ndim == 2: side = (y[:, 0] - y[:, 1]) * .5; w = (1 / np.clip(dist, 1, 6)) * .7; out[:, 0] += side * w * g; out[:, 1] -= side * w * g          # its own width shrinks as it goes away
        send = out * np.clip(.12 * dist, .1, .6)[:, None]
        return out, send.astype(np.float32), bool(ok.mean() > .5)
    def follow(s, y, labs, block=.02):
        """a whole stem of sounds already made (the kept stand-ins): each moment moves to the side its source is on (the first of labs the eye has at that moment). Level, tone and attack are untouched; where none is seen the stem is left as it was"""
        labs = (labs,) if isinstance(labs, str) else labs; n = len(y); nb = int(np.ceil(n / (block * SR)))
        if n == 0: return y.astype(np.float32)
        def first(t):
            for lab in labs:
                r = s.at(lab, t)
                if r[2]: return r
            return 0.0, 1.5, False
        P = np.array([first((i + .5) * block) for i in range(nb)], float); c = (np.arange(nb) + .5) * block * SR
        pan = np.interp(np.arange(n), c, P[:, 0]).astype(np.float32); ok = np.interp(np.arange(n), c, ndimage.uniform_filter1d(P[:, 2], 5)).astype(np.float32)
        m = y.mean(1); w = int(.02 * SR); sm = lambda v: np.sqrt(ndimage.uniform_filter1d(v.astype(np.float64), w) + 1e-14)
        m = m * np.clip(sm((y ** 2).sum(1)) / (sm(2 * m ** 2) + 1e-7), 1, 2).astype(np.float32)          # a stem that was already off centre keeps its level when it moves
        a = (pan + 1) * np.pi / 4; out = np.stack([m * np.cos(a), m * np.sin(a)], 1) * np.sqrt(2); return (out * ok[:, None] + y * (1 - ok[:, None])).astype(np.float32)
def heard_pan(x, t, win=.08):
    """which side a finished stereo sound sits on at time t: -1 left .. 1 right, from the level in each ear"""
    s = x[int(t * SR):int((t + win) * SR)]; l = np.sqrt((s[:, 0] ** 2).mean() + 1e-12); r = np.sqrt((s[:, 1] ** 2).mean() + 1e-12); return float((r - l) / (r + l))
