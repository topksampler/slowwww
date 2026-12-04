"""Do the instruments belong together? Two measurements on every version of a phrase.
  harmony (from the score): share of sixteenth-note slices where two sounding notes clash (a semitone or a tritone apart)
  togetherness (from the recorded stems): at every downbeat several instruments share, when does each one actually speak, and how far apart are they
  python3 -m feel.together OUTDIR   (the folder written by feel.versions render)"""
import json, os, sys, itertools, numpy as np, soundfile as sf
from .versions import build, FEELINGS, COUNTS, PRE
SR = 48000
def clashes(v):
    beat = 60 / v['bpm']; step = beat / 4; n = int(16 * beat / step); bad = semis = tri = 0
    for i in range(n):
        t = (i + .5) * step; pcs = {int(p) % 12 for part in v['parts'].values() if part['desk'] not in ('bass_drum',) for s, d, p, _ in part['notes'] if s <= t < s + d}
        iv = {min((a - b) % 12, (b - a) % 12) for a, b in itertools.combinations(pcs, 2)}
        semis += 1 in iv; tri += 6 in iv; bad += bool(iv & {1, 6})
    return {'slices': n, 'semitone': semis, 'tritone': tri, 'clash_share': round(bad / n, 3)}
def speak_time(x, t):
    """when the stem actually speaks for a note written at t: first moment its 5 ms level reaches 30% of the peak it gets to in the next 0.35 s"""
    a, b = int(max(0, t - .12) * SR), int((t + .35) * SR); seg = x[a:b]
    if len(seg) < SR // 10: return None
    h = SR // 200; env = np.sqrt(np.convolve(seg ** 2, np.ones(h) / h, 'same')); pk = env[int(.12 * SR):].max()
    if pk < 1e-4: return None
    pre = env[:int(.10 * SR)].max()
    if pre > .5 * pk: return None                                   # already sounding (a tied or legato note): no attack to time
    i = np.argmax(env >= .3 * pk); return a / SR + i / SR - t
def together(v, stemdir):
    beat = 60 / v['bpm']; downs = [k * 4 * beat for k in range(4)] + [k * 4 * beat + 2 * beat for k in range(4)]; lat = {}; spreads = []
    X = {name: sf.read(os.path.join(stemdir, name + '.wav'), dtype='float32')[0] for name in v['parts'] if os.path.exists(os.path.join(stemdir, name + '.wav'))}
    for t in downs:
        here = {}
        for name, part in v['parts'].items():
            if name in X and any(abs(s - t) < 1e-3 for s, *_ in part['notes']) and not any(s < t - 1e-3 and s + d > t - .2 for s, d, *_ in part['notes']):   # a true attack: nothing of its own sounding in the 0.2 s before
                L = speak_time(X[name], t + PRE)
                if L is not None: here[name] = L; lat.setdefault(part['desk'], []).append(L)
        if len(here) >= 2: spreads.append(max(here.values()) - min(here.values()))
    return {'desk_ms': {d: round(1000 * float(np.median(l))) for d, l in lat.items()}, 'spread_ms_median': round(1000 * float(np.median(spreads))) if spreads else None,
            'spread_ms_worst': round(1000 * float(max(spreads))) if spreads else None, 'shared_downbeats': len(spreads)}
def main(out):
    R = {}
    for f in FEELINGS:
        for n in COUNTS:
            v = build(f, n); stems = os.path.join(out, f'{f}-{n}', 'stems'); R[f'{f}-{n}'] = {'harmony': clashes(v), 'together': together(v, stems)}
            h, t = R[f'{f}-{n}']['harmony'], R[f'{f}-{n}']['together']
            print(f"{f:6s} {n}  clash {h['clash_share']:.3f} (semitone {h['semitone']:2d}, tritone {h['tritone']:2d} of {h['slices']})   spread median {t['spread_ms_median']} worst {t['spread_ms_worst']} ms   {t['desk_ms']}")
    json.dump(R, open(os.path.join(out, 'together.json'), 'w'), indent=1)
    lat = {}
    for r in R.values():
        pass
    for k, r in R.items():
        for d, ms in r['together']['desk_ms'].items(): lat.setdefault(k.split('-')[0] + ':' + d, []).append(ms)
    json.dump({d: float(np.median(v)) for d, v in lat.items()}, open(os.path.join(out, 'measured_ms.json'), 'w'), indent=1)
if __name__ == '__main__': main(sys.argv[1])
