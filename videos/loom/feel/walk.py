"""Sound follows what was seen. Takes the footfalls the eye measured (feel.feet) and
  1. replaces the guessed step sounds with one step on each seen footfall, panned to where the foot landed
  2. gives the tune its timing from the feet: beats are footfalls, the tune's unit is one beat, so the llama's own legs play it.
     Where the llama is not walking the tune keeps the pace of its walk (the median beat), nothing invented.
  python3 -m feel.walk SF2 STEMS_DIR OUT_DIR FEET.json [FEET.json ...]"""
import sys, os, json, zlib, numpy as np, soundfile as sf
from scipy import signal
from . import tune as T
SR = 48000
def step(rng, peak, heavy=False):
    n = int(.09 * SR); t = np.arange(n) / SR; bp = lambda x, f: signal.sosfilt(signal.butter(2, f, 'bandpass', fs=SR, output='sos'), x)
    y = 0.7 * bp(rng.standard_normal(n), [1200, 5000]) * np.exp(-t / .006) + 0.4 * np.sin(2 * np.pi * 180 * t) * np.exp(-t / .02) + 0.5 * bp(rng.standard_normal(n), [400, 2500]) * np.exp(-t / .03)
    return (y / np.abs(y).max() * peak).astype(np.float32)
def beats(falls, together=0.2):
    """feet that land within a breath of each other are one beat"""
    out = []
    for t in sorted(falls):
        if out and t - out[-1][-1] < together: out[-1].append(t)
        else: out.append([t])
    return [b[0] for b in out]
def main(sf2, stems, out, feet_files):
    os.makedirs(out, exist_ok=True); feet, _ = sf.read(os.path.join(stems, 'parts', 'feet.wav'), dtype='float32'); new = feet.copy(); spans = []; allf = []; W = 960.0
    for f in feet_files:
        d = json.load(open(f)); ks = sorted(d['obs']); a = int(ks[0][1:6]) / d['fps']; b = (int(ks[-1][1:6]) + 1) / d['fps']; fl = d['footfalls']
        at = {int(k[1:6]): v for k, v in zip(ks, d['body_speed'])}; fl = [q for q in fl if at.get(q['frame'], 0) > 0.008]   # walking means the body travels (twice the flow's noise); feet shifting on the spot stay with the motion-built shuffles
        if len(fl) < 2: continue                                                           # the eye saw no walking here: leave the old sound alone and say so
        i, j = int(a * SR), int(b * SR); seg = np.abs(feet[i:j]).max(1); pk, _ = signal.find_peaks(seg, height=seg.max() * .2, distance=int(.1 * SR)) if seg.max() > 0 else ([], None)
        level = float(np.quantile(seg[pk], .9)) if len(pk) else 0.05                       # as loud as the steps it replaces
        # the eye overrules the old guess only where it SAW walking: runs of 3 or more footfalls less than a second apart. Elsewhere the old guess stays and is listed as unseen.
        runs = [[fl[0]]]
        for q in fl[1:]:
            if q['t'] - runs[-1][-1]['t'] < 1.0: runs[-1].append(q)
            else: runs.append([q])
        runs = [r for r in runs if len(r) >= 3]; seen = []
        for r in runs:
            ra, rb = max(a, r[0]['t'] - .25), min(b, r[-1]['t'] + .3); i, j = int(ra * SR), int(rb * SR); seen.append([round(ra, 2), round(rb, 2)])
            g = np.ones(len(new), np.float32); w = int(.03 * SR); g[i:j] = 0; g[max(0, i - w):i] = np.linspace(1, 0, min(w, i)); g[j:j + w] = np.linspace(0, 1, w)[:len(g) - j]; new *= g[:, None]
            for k, q in enumerate(r):
                rng = np.random.default_rng(zlib.crc32(('%s-%.3f-%d' % (os.path.basename(f), q['t'], k)).encode())); pn = float(np.clip((q['x'] / W * 2 - 1) * .6, -1, 1)); y = step(rng, level * rng.uniform(.8, 1.0)); ang = (pn + 1) * np.pi / 4
                s = int(round(q['t'] * SR)); e = min(len(new), s + len(y)); new[s:e] += np.stack([y * np.cos(ang), y * np.sin(ang)], 1)[:e - s]; allf.append(q['t'])
        spans.extend({'from': x, 'to': y, 'footfalls': [q['t'] for r in runs for q in r if x <= q['t'] <= y], 'file': os.path.basename(f)} for x, y in seen)
    B = beats(allf); gaps = [b - a for a, b in zip(B, B[1:]) if b - a < 1.0]; unit = float(np.median(gaps)) if gaps else 0.3
    # the tune, re-timed. A statement near seen beats rides them: its notes sit on beats 0 1 2 4 6. Otherwise it keeps the walk's pace.
    UNITS = [0, 1, 2, 4, 6]; plan = []; busy = -1.0
    for (t0, mask, gain, why) in T.STATEMENTS:
        late = t0 > T.FLAME - 3                                                                    # the last one must be cut by the fire: it counts back from the flame
        if late: cand = [k for k in range(len(B)) if k + 4 < len(B) and B[k + 4] < T.FLAME - .25 and B[k] > t0 - 4]; k0 = cand[-1] if cand else None
        else: cand = [k for k in range(len(B)) if abs(B[k] - t0) < 1.5 and B[k] > busy]; k0 = min(cand, key=lambda k: abs(B[k] - t0)) if cand else None
        on = []
        if k0 is not None:                                                                 # keep the tune's own rhythm at the local pace of the legs, and let every note that has a footfall near it land ON that footfall
            near = [B[k] for k in range(len(B)) if B[k0] - 1.0 <= B[k] <= B[k0] + 5.0]; gl = [b - a for a, b in zip(near, near[1:]) if b - a < 2.2 * unit]; u = float(np.median(gl)) if gl else unit
            base = B[k0]; prev = 0
            for i, U in enumerate(UNITS):
                t = base + (U - prev) * u; c = min(B, key=lambda b: abs(b - t))
                if abs(c - t) < 0.4 * u: t = c
                on.append(t); base = t; prev = U
            carried = sum(mask[i] == '1' and any(abs(on[i] - b) < 1e-6 for b in B) for i in range(5)); want = mask.count('1')
            if carried < max(min(2, want), want - 1): on = []                                         # the feet do not carry it (all its notes but one must have a footfall)
        if on: plan.append((mask, gain, why, on, 'on the feet')); busy = max(on) + unit
        elif t0 > busy: plan.append((mask, gain, why, [t0 + u * unit for u in UNITS], 'at the pace of its walk')); busy = t0 + 7 * unit
        else: plan.append(None)                                                            # the tune is still sounding from the feet: it is not said twice
    plan = [p for p in plan if p]
    if os.environ.get('STEP_TUNE'):                                                         # experiment step-tune-v3: the tune exists only while the llama walks. Every seen beat sounds the next note of the tune; when the feet stop, it stops mid-phrase
        runs_b = [[B[0]]] if B else []
        for x in B[1:]:
            if x - runs_b[-1][-1] < 1.0: runs_b[-1].append(x)
            else: runs_b.append([x])
        plan = []
        for r in runs_b:
            if len(r) < 3: continue
            broken = r[0] > 100                                                             # after the crash: every other note is gone
            for k in range(0, len(r), 5):
                g5 = r[k:k + 5]; mask = ''.join('1' if i < len(g5) and not (broken and i % 2) else '0' for i in range(5)); ons = g5 + [g5[-1] + unit * (i + 1) for i in range(5 - len(g5))]
                if '1' in mask: plan.append((mask, .8 if not broken else .6, 'one note per seen footfall', ons, 'on the feet'))
    lengths = [unit * .9, unit * .9, unit * 1.7, unit * 1.7, max(1.25, unit * 2.5)]
    T.STATEMENTS = [(ons[0], mask, gain, why) for mask, gain, why, ons, how in plan]; rel = [[o - ons[0] for o in ons] for mask, gain, why, ons, how in plan]
    # tune.flute reads ONSET per statement: feed it each statement's own measured onsets, and no extra lean or jitter on notes the feet placed
    T._REL = rel; T.LENGTH = lengths
    fl, played = flute_locked(sf2, rel, [p[4] for p in plan])
    # the instrument is slow to speak. Measure how slow (asked -> half of the note's level), then ask that much early, so what is HEARD lands on the foot.
    lag = {}
    for rnd in range(2):                                                                   # each note has its own delay (low and soft notes speak later), so each is measured and asked early by its own amount; twice, to settle
        env = np.abs(fl).max(1)
        for q in played:
            i = int(q['asked'] * SR); w = signal.sosfiltfilt(signal.butter(2, 80, fs=SR, output='sos'), env[i:i + int(.4 * SR)]); d = np.maximum(0, np.diff(w)); lag[(q['statement'], q['note'])] = float(np.argmax(d)) / SR
        fl, played = flute_locked(sf2, rel, [p[4] for p in plan], dict(lag))
    early = float(np.median(list(lag.values())))
    import pyloudnorm as pyln
    meter = pyln.Meter(SR); a, b = int((plan[0][3][0] - .2) * SR), int((plan[0][3][4] + 1.5) * SR); fl *= 10 ** ((-26.0 - meter.integrated_loudness(fl[a:b].astype(np.float64))) / 20); fl = T.room(fl)
    fe = T.fence(); seg = fe[int(41.0 * SR):int(42.4 * SR)]; fe *= 10 ** ((-38.0 - meter.integrated_loudness(np.tile(seg, (4, 1)).astype(np.float64))) / 20); fe = T.room(fe, .6, -22.0, 5); music = (fl + fe).astype(np.float32)
    parts = sum(sf.read(os.path.join(stems, 'parts', k + '.wav'), dtype='float32')[0] for k in ('body', 'mouth', 'object')); air, _ = sf.read(os.path.join(stems, 'air.wav'), dtype='float32')
    n = min(len(parts), len(air), len(music)); fx = parts[:n] + new[:n]; mix = fx + air[:n] + music[:n]; pk = np.abs(mix).max(); mix = mix * min(1.0, 10 ** (-1.2 / 20) / pk)
    os.makedirs(os.path.join(out, 'stems'), exist_ok=True)
    for name, x in (('master', mix), ('stems/flute', fl[:n]), ('stems/effects', fx), ('stems/feet', new[:n]), ('stems/music', music[:n]), ('stems/air', air[:n])): sf.write(os.path.join(out, name + '.wav'), x, SR, subtype='PCM_24')
    json.dump({'beat_s': round(unit, 3), 'flute_speaks_after_s': round(early, 3), 'beats': [round(b, 3) for b in B], 'footfalls': sorted(round(t, 3) for t in allf), 'spans': spans, 'statements': [{'notes': m, 'why': w, 'how': h, 'onsets': [round(o, 3) for o in ons]} for m, g, w, ons, h in plan], 'played': played,
               'lufs': round(float(meter.integrated_loudness(mix.astype(np.float64))), 2), 'peak_db': round(float(20 * np.log10(np.abs(mix).max())), 2)}, open(os.path.join(out, 'walk.json'), 'w'), indent=1)
    print('flute speaks after', round(early, 3)); print('beat', round(unit, 3), 'statements', [(round(p[3][0], 2), p[0], p[4]) for p in plan]); print('steps placed', len(allf), 'in', len(spans), 'stretches')
def flute_locked(sf2, rel, how, early=0.0):
    """tune.flute with each statement's own onsets; notes the feet placed get no lean and no jitter"""
    import mido, subprocess, tempfile
    E = (lambda k, i: early.get((k, i), 0.0)) if isinstance(early, dict) else (lambda k, i: early)
    rng = np.random.default_rng(11); mid = mido.MidiFile(ticks_per_beat=480); tr = mido.MidiTrack(); mid.tracks.append(tr); tk = lambda s: int(round(s * 960)); played = []
    ev = [(0, 0, mido.Message('program_change', program=75)), (0, 1, mido.Message('control_change', control=7, value=110)), (0, 1, mido.Message('control_change', control=91, value=0)), (0, 1, mido.Message('control_change', control=93, value=0))]
    for k, (t0, mask, gain, why) in enumerate(T.STATEMENTS):
        free = how[k] != 'on the feet'; lean = [0, -.012, .0, .010, .034] if free else [0] * 5; jit = rng.normal(0, .007, 5) if free else np.zeros(5); wj = rng.normal(0, 3.0, 5); live = [i for i in range(5) if mask[i] == '1']
        for i in live:
            s = t0 + rel[k][i] + lean[i] + jit[i] - E(k, i); nxt = [rel[k][j] for j in live if j > i]; d = T.LENGTH[i] * (1 + rng.normal(0, .04))
            if nxt: d = min(d, t0 + nxt[0] - s - .12)
            v = int(np.clip(T.WEIGHT[i] * (0.55 + 0.45 * gain) + wj[i], 20, 120))
            if s + d > T.FLAME - .02 and t0 > 100: d = T.FLAME - .02 - s
            if d <= .03: continue
            ev.append((tk(s), 3, mido.Message('note_on', note=T.PITCH[i], velocity=v))); ev.append((tk(s + d), 2, mido.Message('note_off', note=T.PITCH[i], velocity=0)))
            for f, e in ((0, .78), (.25, 1.0), (.7, .9), (1.0, .62)): ev.append((tk(s + f * d) - (1 if f == 0 else 0), 1, mido.Message('control_change', control=11, value=int(127 * e * (0.7 + 0.3 * gain)))))
            played.append({'statement': k, 'note': i, 'asked': round(float(s), 3), 't': round(float(s + E(k, i)), 3), 'dur': round(float(d), 3), 'vel': v, 'how': how[k]})
    ev.append((tk(T.DUR), 9, mido.Message('note_on', note=1, velocity=1))); ev.sort(key=lambda e: (max(0, e[0]), e[1])); last = 0; tr.append(mido.MetaMessage('set_tempo', tempo=500000, time=0))
    for t, _, m in ev: t = max(0, t); tr.append(m.copy(time=t - last)); last = t
    with tempfile.TemporaryDirectory() as d:
        mid.save(d + '/a.mid'); subprocess.run(['fluidsynth', '-ni', '-q', '-g', '0.7', '-r', str(SR), '-o', 'synth.reverb.active=0', '-o', 'synth.chorus.active=0', '-F', d + '/a.wav', sf2, d + '/a.mid'], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        x, _ = sf.read(d + '/a.wav', dtype='float32')
    n = int(T.DUR * SR); return np.pad(x, ((0, max(0, n - len(x))), (0, 0)))[:n], played
if __name__ == '__main__': main(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:])
