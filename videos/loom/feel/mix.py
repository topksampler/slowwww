"""The console. 48 kHz stereo, three buses (effects, air, music); the moment's lead sets the levels.
  python3 -m feel.mix [--raw raw --out out --name caminandes-feel-v1 --gain DB]
  -> <out>/master.wav, <out>/stems/{effects,air,music}.wav (post-fader, they sum to the master), <out>/stems/parts/<part>.wav (effects by body part,
     same fader, they sum to the effects stem) when <raw>/parts exists, <out>/<name>.mp4, <out>/mix_state.json
  --gain: start from this master gain in dB (v1's, from its mix_state) and keep it if the result is within the loudness target, so that a change in one
  place does not move every other sample of the film"""
import argparse, glob, json, os, subprocess, numpy as np, soundfile as sf
from loom.dsp import lufs, true_peak_db, momentary, follow
from scipy import signal
from scipy.ndimage import minimum_filter1d
from .paths import DUR, CLIP, p
from .music import music_under
SR = 48000; N = int(DUR * SR); TARGET = -18.0; SIL_LUFS = -50.0; AIR_LUFS = -36.0
def st_lufs(x, a, b):
    """median short-term loudness of x between a and b (3 s windows, or the whole span if shorter)."""
    if b - a < .45: c = (a + b) / 2; a, b = max(0, c - .23), min(DUR, c + .23)
    seg = x[int(a * SR):int(b * SR)]
    if b - a <= 3: return lufs(seg, gate=False)
    t, v = momentary(seg, win=3.0, hop=.5); return float(np.median(v))
def ramp(points, n=N):
    """[[t, gain_lin], ...] -> per-sample gain, linear between points."""
    pts = sorted(points); t = np.arange(n) / SR
    return np.interp(t, [a for a, _ in pts], [b for _, b in pts]).astype(np.float32)
def peak_limit(x, ceiling_db=-1.3, release=.12):
    """Look-ahead peak limiter on 4x oversampled peaks; it only touches the moments that exceed the ceiling (the big hits), so the dynamics stay."""
    c = 10 ** (ceiling_db / 20); n = len(x); up = np.abs(signal.resample_poly(x, 4, 1, axis=0)).max(1)
    pk = np.maximum.reduceat(up, np.arange(0, len(up), 4))[:n]; r = np.minimum(1, c / np.maximum(pk, 1e-9))
    h = SR // 1000; nb = -(-n // h); rp = np.pad(r, (0, nb * h - n), constant_values=1).reshape(nb, h).min(1)
    g = minimum_filter1d(rp, 5, mode='nearest')                       # 2 ms either side: the gain is down before the peak arrives
    g = 1 - follow(1 - g, 0.0005, release)                             # instant down, smooth recovery
    g = np.minimum(g, minimum_filter1d(rp, 3, mode='nearest'))
    gs = np.interp(np.arange(n), (np.arange(nb) + .5) * h, g).astype(np.float32)
    return x * gs[:, None], gs
def floor_bed():
    rng = np.random.default_rng(3); X = np.fft.rfft(rng.standard_normal((N, 2)), axis=0); f = np.arange(X.shape[0])[:, None] + 1.0
    X /= np.sqrt(f); X[(np.arange(X.shape[0]) * SR / N) > 350] *= 0.02; X[(np.arange(X.shape[0]) * SR / N) < 45] = 0
    y = np.fft.irfft(X, N, axis=0).astype(np.float32); return y / (np.sqrt((y ** 2).mean()) + 1e-9) * 10 ** (-40 / 20)
def steps_curve(I, vals, F=.25, rise_before=True):
    """piecewise-constant value per moment; a fall starts at the boundary (so tails fade). A rise completes AT the boundary when rise_before
    (effects: a hit there is whole), otherwise it starts there (air: a silence moment stays quiet to its end)."""
    pts = []
    for i, (m, v) in enumerate(zip(I, vals)):
        a, b = m['t0'], m['t1']; e = min(F, (b - a) / 3)
        prev = vals[i - 1] if i else v; nxt = vals[i + 1] if i + 1 < len(vals) else v
        pts += [[a + (e if (prev > v or (not rise_before and prev < v)) else 0), v], [b - (e if (nxt > v and rise_before) else 0) - 1e-4, v]]
    return ramp(pts)
def gains(I, hits, air_raw, fx_raw, mus_raw, floor, g_master):
    """per-sample gain curves for each bus from the intent. g_master: the final normalisation gain in dB (iterated)."""
    va, vf, vfl, mus_pts = [], [], [], []
    for m in I:
        a, b, L = m['t0'], m['t1'], m['lead']
        if L == 'silence':
            seg = air_raw[int(a * SR):int(b * SR)]; use_floor = (np.abs(seg).max(1) < 1e-6).mean() > .05 if len(seg) else True   # any digital silence: use the floor bed
            src_l = st_lufs(air_raw, a, b)
            lvl = lufs(floor, gate=False) if use_floor else src_l; g = 10 ** ((SIL_LUFS - g_master - lvl) / 20)
            va.append(0 if use_floor else g); vfl.append(g if use_floor else 0); vf.append(0); mus_pts += [[a, 0], [b, 0]]
        else:
            al_raw = st_lufs(air_raw, a, b); ga_m = 10 ** ((AIR_LUFS - g_master - al_raw) / 20) if al_raw > -70 else 0
            va.append(ga_m); vfl.append(0); vf.append(1)
            if L == 'music':
                al = AIR_LUFS - g_master; ml = st_lufs(mus_raw, a, b); g = 10 ** ((al + 4.5 - ml) / 20) if ml > -90 else 0   # music 4.5 dB over air (rule: at most 6)
                mus_pts += [[a, 0], [a + .05, g], [b - .7, g], [b - .2, 0]]
            elif music_under(m):
                fl = st_lufs(fx_raw, a, b); ml = st_lufs(mus_raw, a, b); g = 10 ** ((fl - 14 - ml) / 20) if ml > -90 else 0
                mus_pts += [[a, 0], [a + .3, g], [b - .3, g], [b, 0]]
            else: mus_pts += [[a, 0], [b, 0]]
    ga, gf, gfl, gm = steps_curve(I, va, rise_before=False), steps_curve(I, vf), steps_curve(I, vfl, rise_before=False), ramp(mus_pts)
    # music ducks 9 dB under every hit of weight 2 or 3, and is out from 0.6 s before to 1.5 s after a weight 3 hit
    duck = np.zeros(N, np.float32)
    for h in hits:
        if h['weight'] >= 2:
            pts = [[h['t'] - .03, 0], [h['t'], -9], [h['t'] + .8, -9], [h['t'] + 1.1, 0]]
            duck = np.minimum(duck, ramp([[0, 0]] + pts + [[DUR, 0]]))
    gm = gm * 10 ** (duck / 20)
    for h in hits:
        if h['weight'] == 3:
            a, b = int((h['t'] - .65) * SR), int((h['t'] + 1.55) * SR); gm[max(0, a):b] = 0
    return ga, gf, gm, gfl
def main():
    a = argparse.ArgumentParser(); a.add_argument('--raw', default='raw'); a.add_argument('--out', default='out'); a.add_argument('--name', default='caminandes-feel-v1')
    a.add_argument('--gain', type=float, default=None); a.add_argument('--intent', default='intent.json')
    # v3: --small: a second effects stem (small sounds of what moves) that keeps playing, SMALL_DB down, in silence-led moments where the main effects
    # stem is muted; --music-intent/--music-hits/--music-fx: take the music's fader curve from these (v2's) so the music stays as it was
    a.add_argument('--small', default=None); a.add_argument('--small-db', type=float, default=-8.0)
    a.add_argument('--music-intent', default=None); a.add_argument('--music-hits', default=None); a.add_argument('--music-fx', default=None); a.add_argument('--hits', default=None)
    A = a.parse_args()
    I = json.load(open(p(A.intent)))['moments']; hits = json.load(open(p(A.hits or os.path.join(A.raw, 'hits.json'))))
    rd = lambda f: sf.read(p(f), dtype='float32')[0][:N]
    air_raw, fx_raw, mus_raw = rd(f'{A.raw}/air.wav'), rd(f'{A.raw}/fx.wav'), rd(f'{A.raw}/music.wav'); floor = floor_bed()
    sm_raw = rd(A.small) if A.small else None
    if A.small:                                                       # fx.wav holds big + small; the big stem is what the moment's lead governs
        fx_big = rd(os.path.join(os.path.dirname(A.small), 'fx_big.wav'))
    I_m = json.load(open(p(A.music_intent)))['moments'] if A.music_intent else I; hits_m = json.load(open(p(A.music_hits))) if A.music_hits else hits
    fx_m = rd(A.music_fx) if A.music_fx else fx_raw
    sm_curve = steps_curve(I, [10 ** (A.small_db / 20) if m['lead'] == 'silence' else 1.0 for m in I], rise_before=False) if A.small else None
    g_master = 0.0 if A.gain is None else A.gain; fixed = A.gain is not None
    for it in range(6):                                                # gains are set for the final level, so iterate: mix, normalise, limit, re-measure
        ga, gf, gm, gfl = gains(I, hits, air_raw, fx_raw, mus_raw, floor, g_master)
        if A.music_intent: gm = gains(I_m, hits_m, air_raw, fx_m, mus_raw, floor, g_master)[2]
        g = 10 ** (g_master / 20); air = (air_raw * ga[:, None] + floor * gfl[:, None]) * g; mus = mus_raw * gm[:, None] * g
        fx = (fx_big * gf[:, None] + sm_raw * np.maximum(gf, sm_curve)[:, None]) * g if A.small else fx_raw * gf[:, None] * g
        master, gs = peak_limit(air + fx + mus); L = lufs(master); tp = true_peak_db(master)
        print(f'  pass {it}: gain {g_master:+.2f} dB -> {L:.2f} LUFS, TP {tp:.2f}, peak limiter max reduction {20 * np.log10(gs.min()):.1f} dB')
        if abs(L - TARGET) < .05 and tp < -1.0: break
        if fixed and abs(L - TARGET) < .5 and tp < -1.0: print('  gain held at the given value (within 0.5 LU of target)'); break
        g_master += TARGET - L
    fx = fx * gs[:, None]; air = air * gs[:, None]; mus = mus * gs[:, None]; master = air + fx + mus
    O = lambda *x: p(A.out, *x); os.makedirs(O('stems'), exist_ok=True)
    sf.write(O('master.wav'), master, SR, subtype='PCM_24')
    for k, v in (('effects', fx), ('air', air), ('music', mus)): sf.write(O(f'stems/{k}.wav'), v, SR, subtype='FLOAT')
    pf = sorted(glob.glob(p(A.raw, 'parts', '*.wav')))
    if pf and not A.small:
        os.makedirs(O('stems/parts'), exist_ok=True); fg = gf * g * gs
        for f in pf: sf.write(O('stems/parts', os.path.basename(f)), rd(os.path.relpath(f, p())) * fg[:, None], SR, subtype='FLOAT')
    if A.small:                                                        # v3: per-class and per-part stems, each through the fader its sounds went through
        from .fx import SMALL
        for sub in ('classes', 'parts'):
            fs = sorted(glob.glob(p(A.raw, sub, '*.wav')))
            if not fs: continue
            os.makedirs(O('stems', sub), exist_ok=True)
            acc = {}
            for f in fs:                                               # parts: <part>.wav holds its big sounds, <part>__small.wav its small ones
                k = os.path.splitext(os.path.basename(f))[0]; x = rd(os.path.relpath(f, p())); small_ = k.endswith('__small') or (sub == 'classes' and k in SMALL)
                gg = (np.maximum(gf, sm_curve) if small_ else gf) * g * gs; k = k.replace('__small', '')
                acc[k] = acc.get(k, 0) + x * gg[:, None]
            for k, x in acc.items(): sf.write(O('stems', sub, f'{k}.wav'), x, SR, subtype='FLOAT')
    json.dump({'g_master_db': g_master, 'lufs': lufs(master), 'tp': true_peak_db(master), 'raw': A.raw, 'intent': A.intent}, open(O('mix_state.json'), 'w'), indent=1)
    print('master', round(lufs(master), 2), 'LUFS, TP', round(true_peak_db(master), 2), 'gain', g_master)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', CLIP, '-i', O('master.wav'), '-t', str(DUR), '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k',
                    '-shortest', O(f'{A.name}.mp4')], check=True)
    print('wrote', O(f'{A.name}.mp4'))
if __name__ == '__main__': main()
