"""Signal processing for the console. Stereo float32 arrays shaped (n, 2) at SR. Mono is (n,)."""
import numpy as np
from scipy import signal
import pedalboard as pb

SR = 48000
def db(x): return 10.0 ** (x / 20.0)
def todb(x): return 20.0 * np.log10(np.maximum(x, 1e-10))
def stereo(x): return x if x.ndim == 2 else np.stack([x, x], 1)
def mono(x): return x if x.ndim == 1 else x.mean(1)

def _run(board, x):
    y = board(np.ascontiguousarray(stereo(x).T.astype(np.float32)), SR, reset=True)
    return y.T if x.ndim == 2 else y.mean(0)

def hp(x, f, order=2):
    if not f: return x
    return signal.sosfilt(signal.butter(order, f, 'hp', fs=SR, output='sos'), x, axis=0).astype(np.float32)
def lp(x, f, order=2):
    if not f or f >= SR / 2 - 100: return x
    return signal.sosfilt(signal.butter(order, f, 'lp', fs=SR, output='sos'), x, axis=0).astype(np.float32)
def band(x, lo, hi, order=2):
    """Zero-phase band: lines up with the input, so it can be added or subtracted from it cleanly."""
    return signal.sosfiltfilt(signal.butter(order, [lo, hi], 'bp', fs=SR, output='sos'), x, axis=0).astype(np.float32)

def eq(x, bands):
    """bands: [{'f':250,'gain_db':-2,'q':1.0,'type':'peak'|'hishelf'|'loshelf'}]"""
    fx = []
    for b in bands or []:
        if abs(b.get('gain_db', 0)) < 0.05: continue
        t = b.get('type', 'peak')
        if t == 'peak': fx.append(pb.PeakFilter(cutoff_frequency_hz=b['f'], gain_db=b['gain_db'], q=b.get('q', 1.0)))
        elif t == 'hishelf': fx.append(pb.HighShelfFilter(cutoff_frequency_hz=b['f'], gain_db=b['gain_db'], q=b.get('q', 0.7)))
        elif t == 'loshelf': fx.append(pb.LowShelfFilter(cutoff_frequency_hz=b['f'], gain_db=b['gain_db'], q=b.get('q', 0.7)))
    return _run(pb.Pedalboard(fx), x) if fx else x

def compress(x, thr, ratio, attack_ms=10, release_ms=150):
    if not ratio or ratio <= 1: return x
    return _run(pb.Pedalboard([pb.Compressor(threshold_db=thr, ratio=ratio, attack_ms=attack_ms, release_ms=release_ms)]), x)

def follow(level, attack, release, cr=1000):
    """One-pole envelope follower on a control-rate signal (cr Hz)."""
    out = np.empty_like(level); v = 0.0; ca = np.exp(-1 / (attack * cr)); crl = np.exp(-1 / (release * cr))
    for i, x in enumerate(level):
        c = ca if x > v else crl; v = c * v + (1 - c) * x; out[i] = v
    return out

def ctrl_rms(x, cr=1000):
    """RMS of a signal per control frame (1 ms)."""
    m = mono(x); h = SR // cr; n = len(m) // h
    return np.sqrt((m[:n * h].astype(np.float64) ** 2).reshape(n, h).mean(1))

def up(ctrl, n, cr=1000):
    """Control-rate curve -> one value per sample (linear)."""
    return np.interp(np.arange(n) / SR, (np.arange(len(ctrl)) + 0.5) / cr, ctrl).astype(np.float32)

def lane_gain(points, n, default=0.0):
    """Automation lane [[t, dB], ...] -> linear gain per sample."""
    if not points: return None if default == 0 else np.full(n, db(default), np.float32)
    p = sorted(points); t = np.arange(0, n / SR + 0.002, 0.002)
    g = np.interp(t, [a for a, _ in p], [b for _, b in p])
    return db(np.interp(np.arange(n) / SR, t, g)).astype(np.float32)

def deess(x, lo=5000, hi=9000, thr_db=-30, ratio=4, max_db=8):
    """Split-band de-esser: only the sibilant band is turned down, and only while it is over the threshold."""
    b = band(x, lo, hi); env = follow(ctrl_rms(b), 0.002, 0.06); over = np.maximum(0, todb(env) - thr_db)
    red = -np.minimum(max_db, over * (1 - 1 / ratio)); g = up(db(red), len(mono(x)))
    return (x + b * ((g - 1)[:, None] if x.ndim == 2 else (g - 1))).astype(np.float32), float(-red.max()) if len(red) else 0.0

def pan(m, p):
    """Constant-power pan of a mono signal. p in [-1, 1]."""
    a = (np.clip(p, -1, 1) + 1) * np.pi / 4
    return np.stack([m * np.cos(a), m * np.sin(a)], 1).astype(np.float32)  # -3 dB per side at centre

def reverb(x, room=0.25, damping=0.6, width=0.9):
    return _run(pb.Pedalboard([pb.Reverb(room_size=room, damping=damping, wet_level=1.0, dry_level=0.0, width=width)]), stereo(x))

def limit(x, ceiling_db=-1.5, release_ms=120):
    return _run(pb.Pedalboard([pb.Gain(-ceiling_db), pb.Limiter(threshold_db=0.0, release_ms=release_ms), pb.Gain(ceiling_db)]), x)

def true_peak_db(x, chunk=SR * 20):
    pk = 0.0
    for i in range(0, len(x), chunk):
        seg = x[max(0, i - 64):i + chunk + 64]
        if not len(seg): break
        pk = max(pk, float(np.abs(signal.resample_poly(seg, 4, 1, axis=0)).max()))
    return float(todb(pk))

# ---- loudness (ITU-R BS.1770 K-weighting) ----
_K = None
def kweight(x):
    global _K
    if _K is None:
        # K-weighting at 48 kHz (BS.1770-4 coefficients): high shelf then high-pass
        _K = (np.array([[1.53512485958697, -2.69169618940638, 1.19839281085285, 1.0, -1.69065929318241, 0.73248077421585],
                        [1.0, -2.0, 1.0, 1.0, -1.99004745483398, 0.99007225036621]]))
    return signal.sosfilt(_K, x, axis=0)

def lufs(x, gate=True):
    """Integrated loudness (gated, 400 ms blocks, 75% overlap)."""
    k = kweight(stereo(x).astype(np.float64)); blk = int(0.4 * SR); hop = blk // 4
    if len(k) < blk: return float(-0.691 + 10 * np.log10((k ** 2).mean(0).sum() + 1e-12))
    c = np.concatenate([[0], np.cumsum((k ** 2).sum(1))]); idx = np.arange(0, len(k) - blk, hop)
    z = (c[idx + blk] - c[idx]) / blk; l = -0.691 + 10 * np.log10(z + 1e-12)
    if not gate: return float(-0.691 + 10 * np.log10(z.mean() + 1e-12))
    a = z[l > -70]
    if not len(a): return -99.0
    rel = -0.691 + 10 * np.log10(a.mean()) - 10; a2 = z[(l > -70) & (l > rel)]
    return float(-0.691 + 10 * np.log10(a2.mean() + 1e-12)) if len(a2) else -99.0

def momentary(x, win=0.4, hop=0.1):
    """Loudness per window (LUFS), one value every `hop` seconds. Returns (times, values)."""
    k = kweight(stereo(x).astype(np.float64)); p = (k ** 2).sum(1); c = np.concatenate([[0], np.cumsum(p)])
    w = int(win * SR); h = int(hop * SR); idx = np.arange(0, max(1, len(p) - w), h)
    return (idx + w / 2) / SR, -0.691 + 10 * np.log10((c[idx + w] - c[idx]) / w + 1e-12)

def band_level(x, lo, hi, win=0.4, hop=0.1):
    b = signal.sosfilt(signal.butter(4, [lo, hi], 'bp', fs=SR, output='sos'), mono(x).astype(np.float64))
    c = np.concatenate([[0], np.cumsum(b ** 2)]); w = int(win * SR); h = int(hop * SR); idx = np.arange(0, max(1, len(b) - w), h)
    return (idx + w / 2) / SR, 10 * np.log10((c[idx + w] - c[idx]) / w + 1e-12)
