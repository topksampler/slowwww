"""Layered procedural foley effects.

Every public generator takes a numpy Generator first and returns a
float32 stereo array shaped (n, 2) with a peak no greater than 1.0.
"""

import os

import numpy as np
import soundfile as sf
from scipy import signal

SR = 48000


# ---------------------------------------------------------------------------
# low level helpers
# ---------------------------------------------------------------------------

def _ns(dur):
    return max(1, int(round(float(dur) * SR)))


def _empty(dur):
    return np.zeros((_ns(dur), 2), dtype=np.float64)


def _pan_gains(pan):
    pan = float(np.clip(pan, -1.0, 1.0))
    a = (pan + 1.0) * np.pi / 4.0
    return np.cos(a), np.sin(a)


def _add(buf, x, t0=0.0, pan=0.0, gain=1.0):
    """Add a mono signal into a stereo buffer at time t0 with equal-power pan."""
    x = np.asarray(x, dtype=np.float64)
    if x.size == 0:
        return
    i = int(round(float(t0) * SR))
    j0 = max(0, -i)
    i = max(0, i)
    n = min(len(x) - j0, buf.shape[0] - i)
    if n <= 0:
        return
    gl, gr = _pan_gains(pan)
    buf[i:i + n, 0] += gain * gl * x[j0:j0 + n]
    buf[i:i + n, 1] += gain * gr * x[j0:j0 + n]


def _add_lr(buf, left, right, t0=0.0, gain=1.0):
    """Add already-stereo (or decorrelated) signals into a stereo buffer."""
    left = np.asarray(left, dtype=np.float64)
    right = np.asarray(right, dtype=np.float64)
    i = int(round(float(t0) * SR))
    if i >= buf.shape[0]:
        return
    n = min(len(left), len(right), buf.shape[0] - i)
    if n <= 0:
        return
    buf[i:i + n, 0] += gain * left[:n]
    buf[i:i + n, 1] += gain * right[:n]


def _sos(lo, hi, order=2):
    nyq = SR / 2.0
    hi = None if hi is None else min(float(hi), nyq * 0.94)
    if lo is not None and hi is not None:
        return signal.butter(order, [lo / nyq, hi / nyq],
                             btype="bandpass", output="sos")
    if lo is not None:
        return signal.butter(order, lo / nyq, btype="highpass", output="sos")
    return signal.butter(order, hi / nyq, btype="lowpass", output="sos")


def _filt(x, lo=None, hi=None, order=2):
    x = np.asarray(x, dtype=np.float64)
    if x.size == 0 or (lo is None and hi is None):
        return x.copy()
    return signal.sosfilt(_sos(lo, hi, order), x)


def _norm_peak(x, peak=1.0):
    x = np.asarray(x, dtype=np.float64)
    p = float(np.max(np.abs(x))) if x.size else 0.0
    if p > 1e-12:
        x = x * (peak / p)
    return x


def _rms(x):
    x = np.asarray(x, dtype=np.float64)
    return float(np.sqrt(np.mean(x * x))) if x.size else 0.0


def _smooth_random(rng, n, window_s):
    w = max(1, int(window_s * SR))
    x = rng.standard_normal(n)
    y = np.convolve(x, np.ones(w) / w, mode="same")
    lo = float(np.min(y))
    hi = float(np.max(y))
    if hi > lo:
        y = (y - lo) / (hi - lo)
    else:
        y = np.full(n, 0.5)
    return y


def _finalize(buf, peak=0.9):
    buf = np.nan_to_num(buf, nan=0.0, posinf=0.0, neginf=0.0)
    return _norm_peak(buf, peak).astype(np.float32)


def _click(rng, dur=0.003, lo=1800.0, hi=16000.0):
    n = _ns(dur)
    x = rng.standard_normal(n)
    x = _filt(x, lo, hi, order=2)
    t = np.arange(n) / SR
    env = np.minimum(1.0, t / 0.00022) * np.exp(-t / max(dur * 0.36, 1e-4))
    return _norm_peak(x * env)


def _grain(rng, dur, lo, hi):
    n = _ns(dur)
    x = rng.standard_normal(n)
    x = _filt(x, lo, hi, order=2)
    env = np.hanning(n + 2)[1:-1]
    return _norm_peak(x * env)


def _mode(rng, dur, freq, decay, attack=0.001, phase=None):
    n = _ns(dur)
    t = np.arange(n) / SR
    if phase is None:
        phase = rng.uniform(0.0, 2.0 * np.pi)
    env = np.minimum(1.0, t / max(attack, 1e-6)) * np.exp(-t / max(decay, 1e-5))
    return np.sin(2.0 * np.pi * freq * t + phase) * env


# ---------------------------------------------------------------------------
# hoof step
# ---------------------------------------------------------------------------

def step(rng, weight=0.5, surface="gravel"):
    weight = float(np.clip(weight, 0.0, 1.0))
    if surface not in ("gravel", "sand", "grass"):
        surface = "gravel"
    buf = _empty(0.35)
    centre = rng.uniform(-0.07, 0.07)

    if surface != "grass":
        # Contact: a very short bright click.  Sand is softer and duller.
        if surface == "gravel":
            click = _click(rng, rng.uniform(0.0014, 0.0032), 2100.0, 18500.0)
            click_gain = 0.95
        else:
            click = _click(rng, rng.uniform(0.0020, 0.0040), 850.0, 7200.0)
            click_gain = 0.42
        _add(buf, click, 0.0, centre, click_gain)

    # Body: low mass thump, lower/louder with weight.
    f0 = rng.uniform(56.0, 96.0) - 18.0 * weight
    thump_gain = 0.22 + 0.95 * weight
    if surface == "sand":
        thump_gain *= 0.72
    elif surface == "grass":
        thump_gain *= 0.55
    m1 = _mode(rng, 0.30, f0, rng.uniform(0.040, 0.062))
    m2 = _mode(rng, 0.30, f0 * rng.uniform(1.65, 2.10),
               rng.uniform(0.018, 0.032))
    bn = _filt(rng.standard_normal(_ns(0.30)), 32.0, 210.0, order=2)
    bt = np.arange(len(bn)) / SR
    bn = (_norm_peak(bn) * np.minimum(1.0, bt / 0.0015) *
          np.exp(-bt / 0.050))
    body = m1 + 0.38 * m2 + 1.10 * bn
    _add(buf, body, rng.uniform(0.0008, 0.0035), centre, thump_gain)

    if surface == "gravel":
        # Sharp crunch: many tiny grains scattered through the contact.
        count = int(rng.integers(15, 41))
        for _ in range(count):
            t0 = rng.uniform(0.020, 0.180)
            lo = rng.uniform(1400.0, 3800.0)
            hi = min(19500.0, lo * rng.uniform(2.5, 5.0))
            g = _grain(rng, rng.uniform(0.0010, 0.0060), lo, hi)
            pan = rng.uniform(-0.92, 0.92)
            lvl = rng.uniform(0.06, 0.40) * (0.55 + 0.45 * weight)
            _add(buf, g, t0, pan, lvl)

        # Bright scattering debris that fills the short air tail.
        n = _ns(0.34)
        t = np.arange(n) / SR
        env = np.minimum(1.0, t / 0.025) * np.exp(-t / 0.130)
        for ch in range(2):
            d = _filt(rng.standard_normal(n), 3000.0, 16500.0, order=2)
            d = _norm_peak(d) * env
            if ch == 0:
                left = d * (0.85 + 0.15 * weight)
            else:
                right = d * (0.85 + 0.15 * weight)
        _add_lr(buf, left, right, 0.012, 0.38)

    elif surface == "sand":
        # Softer, duller grains and a longer hiss bed.
        count = int(rng.integers(8, 21))
        for _ in range(count):
            t0 = rng.uniform(0.015, 0.125)
            lo = rng.uniform(550.0, 1900.0)
            hi = min(7000.0, lo * rng.uniform(1.8, 3.2))
            g = _grain(rng, rng.uniform(0.0015, 0.0060), lo, hi)
            _add(buf, g, t0, rng.uniform(-0.75, 0.75),
                 rng.uniform(0.03, 0.18) * (0.5 + 0.5 * weight))

        n = _ns(0.32)
        t = np.arange(n) / SR
        env = np.minimum(1.0, t / 0.025) * np.exp(-t / 0.135)
        for ch in range(2):
            h = _filt(rng.standard_normal(n), 700.0, 8000.0, order=2)
            h = _norm_peak(h) * env
            if ch == 0:
                left = h
            else:
                right = h
        _add_lr(buf, left, right, 0.006, 0.14)

    else:  # grass
        # No click: a broad swish with a soft low body underneath.
        n = _ns(0.33)
        t = np.arange(n) / SR
        env = (np.minimum(1.0, t / 0.045) *
               np.exp(-np.maximum(t - 0.045, 0.0) / 0.105))
        flutter = 0.82 + 0.18 * _smooth_random(rng, n, 0.018)
        env = env * flutter
        for ch in range(2):
            s = _filt(rng.standard_normal(n), 750.0, 5200.0, order=2)
            s = _norm_peak(s) * env
            # Slightly different spectral weight per side; still centred at onset.
            if ch == 0:
                left = s * (0.9 + 0.1 * weight)
            else:
                right = s * (0.9 + 0.1 * weight)
        _add_lr(buf, left, right, 0.005, 0.42)

    return _finalize(buf, 0.9)


# ---------------------------------------------------------------------------
# body thud
# ---------------------------------------------------------------------------

def thud(rng, weight=0.7):
    weight = float(np.clip(weight, 0.0, 1.0))
    buf = _empty(1.2)
    centre = rng.uniform(-0.05, 0.05)

    # Low resonant mass: two or three damped modes between 45 and 140 Hz.
    nm = int(rng.integers(2, 4))
    base = rng.uniform(46.0, 62.0)
    modes = np.zeros(_ns(0.55))
    for k in range(nm):
        f = np.clip(base * rng.uniform(1.0, 2.35), 45.0, 140.0)
        decay = rng.uniform(0.13, 0.30) * (0.8 + 0.4 * weight)
        amp = rng.uniform(0.55, 1.0) / (1.0 + 0.35 * k)
        m = _mode(rng, 0.55, f, decay, attack=0.0015)
        modes[:len(m)] += amp * m
    _add(buf, modes, 0.0, centre, 0.45 + 0.75 * weight)

    # Slap: a bright broadband contact layer.
    slap = _click(rng, rng.uniform(0.008, 0.020), 260.0, 19000.0)
    _add(buf, slap, rng.uniform(0.0, 0.002), centre, 0.42 + 0.30 * weight)

    # Fine dust tail: hundreds of tiny grains, thinning out over the clip.
    count = int(rng.integers(190, 331))
    for _ in range(count):
        u = rng.random()
        t0 = 0.035 + 1.13 * (u ** 1.55)
        amp_env = np.exp(-t0 / 0.40)
        lo = rng.uniform(900.0, 3500.0)
        hi = min(19000.0, lo * rng.uniform(2.0, 4.5))
        g = _grain(rng, rng.uniform(0.0010, 0.0055), lo, hi)
        _add(buf, g, t0, rng.uniform(-0.95, 0.95),
             rng.uniform(0.035, 0.19) * amp_env * (0.55 + 0.45 * weight))

    # A decorrelated dust/air bed guarantees the late tail and some high air.
    n = _ns(1.16)
    t = np.arange(n) / SR
    env = np.minimum(1.0, t / 0.045) * np.exp(-t / 0.46)
    for ch in range(2):
        d = _filt(rng.standard_normal(n), 3000.0, 16000.0, order=2)
        d = _norm_peak(d) * env
        if ch == 0:
            left = d
        else:
            right = d
    _add_lr(buf, left, right, 0.035, 0.44)

    return _finalize(buf, 0.9)


# ---------------------------------------------------------------------------
# electric zap
# ---------------------------------------------------------------------------

def zap(rng, dur=0.6, weight=0.8):
    dur = max(float(dur), 0.12)
    weight = float(np.clip(weight, 0.0, 1.0))
    buf = _empty(dur)

    # Instant broadband crack with a sub-millisecond rise.
    n = _ns(rng.uniform(0.006, 0.012))
    t = np.arange(n) / SR
    crack = _filt(rng.standard_normal(n), 150.0, 20000.0, order=2)
    crack = crack * np.minimum(1.0, t / 0.00035) * np.exp(-t / 0.0026)
    _add(buf, _norm_peak(crack), 0.0, 0.0, 1.0)

    # Electric buzz: one of two mains frequencies, many harmonics, jittery level.
    f0 = float(rng.choice([50.0, 100.0]))
    nh = int(min(300, max(12, 15500.0 / f0)))
    t = np.arange(_ns(dur)) / SR
    buzz_amp = 0.16 + 0.10 * weight
    for ch in range(2):
        phases = rng.uniform(0.0, 2.0 * np.pi, nh)
        amps = 1.0 / (np.arange(1, nh + 1) ** 0.62)
        b = np.zeros_like(t)
        for k in range(1, nh + 1):
            b += amps[k - 1] * np.sin(2.0 * np.pi * k * f0 * t + phases[k - 1])
        b = _norm_peak(b)
        jitter = 0.55 + 0.45 * _smooth_random(rng, len(t),
                                             rng.uniform(0.010, 0.040))
        # Buzz fades in just after the crack so the first few ms stay coherent.
        onset = np.minimum(1.0, np.maximum(t - 0.003, 0.0) / 0.002)
        buzz = b * jitter * onset * buzz_amp
        if ch == 0:
            buf[:, 0] += buzz
        else:
            buf[:, 1] += buzz

    # High ringing tail above 4 kHz, starting just after the contact crack.
    rn = _ns(rng.uniform(0.10, 0.18))
    rt = np.arange(rn) / SR
    renv = np.minimum(1.0, rt / 0.0015) * np.exp(-rt / rng.uniform(0.035, 0.075))
    off = int(round(0.006 * SR))
    rn2 = min(rn, buf.shape[0] - off)
    for ch in range(2):
        r = _filt(rng.standard_normal(rn), 4200.0, 18000.0, order=2)
        r = _norm_peak(r) * renv * (0.22 + 0.12 * weight)
        if ch == 0:
            buf[off:off + rn2, 0] += r[:rn2]
        else:
            buf[off:off + rn2, 1] += r[:rn2]

    # Crackle grains riding on the buzz.
    count = int(rng.integers(int(30 * dur), int(62 * dur) + 2))
    for _ in range(count):
        t0 = rng.uniform(0.006, dur * 0.985)
        lo = rng.uniform(1400.0, 4200.0)
        hi = min(19000.0, lo * rng.uniform(2.0, 4.0))
        g = _grain(rng, rng.uniform(0.0010, 0.0045), lo, hi)
        _add(buf, g, t0, rng.uniform(-0.95, 0.95),
             rng.uniform(0.04, 0.24) * (0.5 + 0.5 * weight))

    return _finalize(buf, 0.9)


# ---------------------------------------------------------------------------
# launch whoosh
# ---------------------------------------------------------------------------

def whoosh(rng, dur=1.5):
    dur = max(float(dur), 0.2)
    n = _ns(dur)
    t = np.arange(n) / SR
    t_peak = 0.35 * dur

    # Centre frequency rises 300 Hz -> 4 kHz by 35 %, then continues away.
    logc = np.empty(n)
    up = t <= t_peak
    logc[up] = (np.log(300.0) +
                (np.log(4000.0) - np.log(300.0)) * (t[up] / t_peak))
    down = ~up
    if np.any(down):
        frac = (t[down] - t_peak) / max(dur - t_peak, 1e-6)
        logc[down] = np.log(4000.0) + (np.log(8500.0) - np.log(4000.0)) * frac
    centre = np.exp(logc)

    # Swell to a peak at 35 %, then recede.
    env = np.where(
        t < t_peak,
        np.maximum(t / t_peak, 0.0) ** 1.7,
        np.exp(-3.0 * (t - t_peak) / max(dur - t_peak, 1e-6)),
    )

    # Equal-power pan travelling left -> right.
    pan = -0.95 + 1.90 * (t / dur)
    gl = np.cos((pan + 1.0) * np.pi / 4.0)
    gr = np.sin((pan + 1.0) * np.pi / 4.0)

    bands = np.array([170.0, 270.0, 420.0, 650.0, 1000.0,
                      1550.0, 2400.0, 3700.0, 5700.0, 8800.0, 12500.0])
    logs = np.log(bands)
    sigma = 0.58
    weights = np.exp(-0.5 * ((logs[:, None] - logc[None, :]) / sigma) ** 2)
    weights /= np.maximum(np.sum(weights, axis=0, keepdims=True), 1e-9)

    left = np.zeros(n)
    right = np.zeros(n)
    for ch in range(2):
        noise = rng.standard_normal(n)
        acc = np.zeros(n)
        for j, fc in enumerate(bands):
            lo = max(30.0, fc / 1.55)
            hi = min(20000.0, fc * 1.55)
            b = _filt(noise, lo, hi, order=2)
            acc += weights[j] * b
        acc /= max(_rms(acc), 1e-9)
        if ch == 0:
            left = acc * env * gl
        else:
            right = acc * env * gr

    buf = _empty(dur)
    _add_lr(buf, left, right, 0.0, 1.0)
    return _finalize(buf, 0.9)


# ---------------------------------------------------------------------------
# fire ignition / flame
# ---------------------------------------------------------------------------

def fire(rng, dur=3.0):
    dur = max(float(dur), 0.5)
    buf = _empty(dur)

    # Ignition whoomp: low swell in the first 0.3 s.
    wn = _ns(min(0.32, dur))
    wt = np.arange(wn) / SR
    wenv = (np.minimum(1.0, wt / 0.045) *
            np.exp(-np.maximum(wt - 0.045, 0.0) / 0.095))
    whoomp = _filt(rng.standard_normal(wn), 38.0, 260.0, order=2)
    whoomp = _norm_peak(whoomp) * wenv
    whoomp += 0.45 * _mode(rng, min(0.32, dur),
                           rng.uniform(52.0, 82.0), 0.12, attack=0.004)
    _add(buf, whoomp, 0.0, 0.0, 0.75)

    # Steady flame roar: decorrelated low-passed noise with slow flutter.
    n = _ns(dur)
    t = np.arange(n) / SR
    onset = np.minimum(1.0, t / min(0.22, dur * 0.2))
    release = np.minimum(1.0, np.maximum(dur - t, 0.0) / 0.15)
    for ch in range(2):
        roar = _filt(rng.standard_normal(n), 85.0, 2300.0, order=2)
        flutter = 0.58 + 0.42 * _smooth_random(rng, n, 0.14)
        roar = _norm_peak(roar) * onset * release * flutter
        hiss = _filt(rng.standard_normal(n), 3200.0, 9500.0, order=2)
        hiss = _norm_peak(hiss) * onset * release * (flutter ** 1.4)
        sig = 0.58 * roar + 0.075 * hiss
        if ch == 0:
            buf[:, 0] += sig
        else:
            buf[:, 1] += sig

    # Crackle grains at random times, panned across the stereo field.
    count = int(rng.integers(int(34 * dur), int(52 * dur) + 2))
    for _ in range(count):
        t0 = rng.uniform(0.02, max(dur - 0.01, 0.03))
        lo = rng.uniform(1600.0, 4200.0)
        hi = min(19500.0, lo * rng.uniform(2.0, 4.2))
        g = _grain(rng, rng.uniform(0.0010, 0.0050), lo, hi)
        lvl = rng.uniform(0.05, 0.30) * np.exp(-t0 / (dur * 0.7))
        _add(buf, g, t0, rng.uniform(-0.95, 0.95), lvl)

    return _finalize(buf, 0.9)


# ---------------------------------------------------------------------------
# outdoor wind bed
# ---------------------------------------------------------------------------

def wind(rng, dur=10.0):
    dur = max(float(dur), 1.5)
    n = _ns(dur)
    t = np.arange(n) / SR

    def gust_env():
        e = np.zeros(n)
        events = max(4, int(dur / 2.0))
        for _ in range(events):
            c = rng.uniform(-0.5, dur + 0.5)
            w = rng.uniform(0.75, 1.9)
            a = rng.uniform(0.30, 1.0)
            e += a * np.exp(-0.5 * ((t - c) / w) ** 2)
        e += 0.10
        e -= e.min()
        e /= max(e.max(), 1e-9)
        return 0.12 + 0.88 * e

    env_l = gust_env()
    env_r = gust_env()

    left = np.zeros(n)
    right = np.zeros(n)
    for ch in range(2):
        env = env_l if ch == 0 else env_r
        low = _filt(rng.standard_normal(n), 150.0, 1500.0, order=2)
        low /= max(_rms(low), 1e-9)
        rumble = _filt(rng.standard_normal(n), 80.0, 300.0, order=2)
        rumble /= max(_rms(rumble), 1e-9)
        hiss = _filt(rng.standard_normal(n), 3000.0, 9000.0, order=2)
        hiss /= max(_rms(hiss), 1e-9)
        sig = (low + 0.38 * rumble) * env
        sig += 0.085 * hiss * (env ** 1.6)
        sig *= np.minimum(1.0, t / 0.05)
        sig *= np.minimum(1.0, np.maximum(dur - t, 0.0) / 0.05)
        if ch == 0:
            left = sig
        else:
            right = sig

    buf = _empty(dur)
    _add_lr(buf, left, right, 0.0, 1.0)
    return _finalize(buf, 0.45)


# ---------------------------------------------------------------------------
# demo renderer
# ---------------------------------------------------------------------------

_SOUNDS = {
    "step": step,
    "thud": thud,
    "zap": zap,
    "whoosh": whoosh,
    "fire": fire,
    "wind": wind,
}


def save_demo(outdir):
    os.makedirs(outdir, exist_ok=True)
    for name, fn in _SOUNDS.items():
        for seed in (1, 2, 3):
            rng = np.random.default_rng(seed)
            audio = fn(rng)
            path = os.path.join(outdir, f"{name}-{seed}.wav")
            sf.write(path, audio, SR, subtype="PCM_24")
    return outdir
