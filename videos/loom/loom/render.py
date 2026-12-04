"""The console. Session -> stems -> master. Deterministic: the same session always gives the same sound.

Signal flow:

  voice clips --[clip gain, fades]--> DIALOGUE bus: high-pass, EQ, compressor, de-esser ------------------+
  music layers -[gain, pan, tone]---> MUSIC bus: form lane, duck lane, speech-band carve lane ------------+--> MASTER: trim,
  notes -------[gain, pan, nudge]---> FX bus: high-pass, low-pass ----------------------------------------+    limiter
  pen strokes -[gain, pan]----------> BED bus: high-pass, low-pass, duck lane ----------------------------+
        every clip also feeds the ROOM bus by its own send level: one shared small room, returned wet ----+
  orchestra desks also feed the HALL by their depth on stage; the hall returns into the MUSIC bus, so it ducks and rides with the music
"""
import numpy as np
from . import dsp, sources
SR = dsp.SR

def _place(buf, x, t):
    i = int(round(t * SR))
    if i < 0: x = x[-i:]; i = 0
    k = min(len(x), len(buf) - i)
    if k > 0: buf[i:i + k] += x[:k]

def clip_audio(c, base):
    """A clip as it leaves its channel strip: source, tone, fades, gain, pan. Stereo."""
    x = sources.load(c['src'], base)
    if c.get('trim_in') or c.get('trim_out'): x = x[int(c.get('trim_in', 0) * SR):len(x) - int(c.get('trim_out', 0) * SR)]
    x = x.copy()
    if c.get('hp'): x = dsp.hp(x, c['hp'])
    if c.get('lp'): x = dsp.lp(x, c['lp'])
    fi = int(c.get('fade_in', 0) * SR); fo = int(c.get('fade_out', 0) * SR)
    if fi > 1: x[:fi] *= np.sin(np.linspace(0, np.pi / 2, fi)) ** 2
    if fo > 1: x[-fo:] *= np.cos(np.linspace(0, np.pi / 2, fo)) ** 2
    x = x * np.float32(dsp.db(c.get('gain_db', 0.0)))
    return dsp.pan(x, c.get('pan', 0.0)) * np.float32(np.sqrt(2)) if c.get('bus') == 'dialogue' else dsp.pan(x, c.get('pan', 0.0))

def render(s, t0=0.0, t1=None, keep=('dialogue', 'music', 'fx', 'bed', 'room', 'master')):
    d = s.doc; t1 = t1 or d['duration']; n = int((t1 - t0) * SR); B = d['buses']; base = s.dir
    stems = {k: np.zeros((n, 2), np.float32) for k in ('dialogue', 'music', 'fx', 'bed')}; send = np.zeros((n, 2), np.float32); hall = None; info = {}
    for cid, c in s.clips(live=True):
        at = c['at'] + c.get('nudge', 0.0) - t0
        if at > (t1 - t0) or at + 60 < 0 and c['bus'] != 'music': continue
        x = clip_audio(c, base)
        if at + len(x) / SR < 0: continue
        _place(stems[c['bus']], x, at)
        sd = c.get('send_db')
        if sd is not None and sd > -60: _place(send, x * np.float32(dsp.db(sd)), at)
        hd = c.get('hall_db')
        if hd is not None and hd > -60:
            if hall is None: hall = np.zeros((n, 2), np.float32)
            _place(hall, x * np.float32(dsp.db(hd)), at)
    # ---- dialogue bus ----
    b = B['dialogue']; x = dsp.hp(stems['dialogue'], b.get('hp', 70)); x = dsp.eq(x, b.get('eq'))
    rg = dsp.lane_gain(_win(d['lanes'].get('dialogue.ride'), t0), n)
    if rg is not None: x = x * rg[:, None]
    cp = b.get('comp') or {}
    if cp: x = dsp.compress(x, cp['thr'], cp['ratio'], cp.get('attack_ms', 10), cp.get('release_ms', 150))
    de = b.get('deess') or {}
    if de: x, info['deess_max_db'] = dsp.deess(x, de.get('lo', 5000), de.get('hi', 9000), de['thr_db'], de.get('ratio', 4), de.get('max_db', 8))
    stems['dialogue'] = x * np.float32(dsp.db(b.get('gain_db', 0)))
    # ---- music bus ----
    bh = B.get('hall') or {}
    if hall is not None and bh.get('on', True):
        w = dsp.lp(dsp.reverb(dsp.hp(hall, bh.get('hp', 180)), bh.get('size', 0.8), bh.get('damping', 0.45), bh.get('width', 1.0)), bh.get('lp', 7500)); pd = int(bh.get('predelay_ms', 22) / 1000 * SR)
        if pd: w = np.concatenate([np.zeros((pd, 2), np.float32), w[:-pd]])
        stems['music'] = stems['music'] + w * np.float32(dsp.db(bh.get('gain_db', 0)))
    b = B['music']; x = dsp.lp(dsp.hp(stems['music'], b.get('hp', 60)), b.get('lp')); x = dsp.eq(x, b.get('eq'))
    cv = dsp.lane_gain(_win(d['lanes'].get('music.carve'), t0), n)
    if cv is not None:
        c = b.get('carve', {'lo': 1500, 'hi': 4500}); x = x + dsp.band(x, c['lo'], c['hi']) * (cv - 1)[:, None]
    g = np.full(n, dsp.db(b.get('gain_db', 0)), np.float32)
    for L in ('music.even', 'music.form', 'music.duck', 'music.peaks', 'music.ride'):
        lg = dsp.lane_gain(_win(d['lanes'].get(L), t0), n)
        if lg is not None: g *= lg
    stems['music'] = x * g[:, None]
    # ---- fx and bed ----
    b = B['fx']; stems['fx'] = dsp.lp(dsp.hp(stems['fx'], b.get('hp', 200)), b.get('lp')) * np.float32(dsp.db(b.get('gain_db', 0)))
    b = B['bed']; x = dsp.lp(dsp.hp(stems['bed'], b.get('hp', 300)), b.get('lp')); g = np.full(n, dsp.db(b.get('gain_db', 0)), np.float32)
    lg = dsp.lane_gain(_win(d['lanes'].get('bed.duck'), t0), n)
    if lg is not None: g *= lg
    stems['bed'] = x * g[:, None]
    # ---- one shared room ----
    b = B['room']
    if b.get('on', True) and np.abs(send).max() > 0:
        w = dsp.reverb(dsp.hp(send, b.get('hp', 300)), b.get('size', 0.25), b.get('damping', 0.6), b.get('width', 0.9))
        stems['room'] = dsp.lp(w, b.get('lp', 6000)) * np.float32(dsp.db(b.get('gain_db', 0)))
    else: stems['room'] = np.zeros((n, 2), np.float32)
    # ---- master ----
    b = B['master']; pre = sum(stems[k] for k in ('dialogue', 'music', 'fx', 'bed', 'room')) * np.float32(dsp.db(b.get('trim_db', 0)))
    f = int(b.get('fade_out', 0) * SR)
    if f and t1 >= d['duration'] - 1e-6: pre[-f:] *= (np.cos(np.linspace(0, np.pi / 2, f)) ** 2)[:, None].astype(np.float32)
    stems['premaster'] = pre; stems['master'] = dsp.limit(pre, b.get('ceiling_db', -1.5))
    info['t0'] = t0; info['t1'] = t1
    return stems, info

def _win(points, t0):
    if not points or not t0: return points
    return [[t - t0, v] for t, v in points]
