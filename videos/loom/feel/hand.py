"""Do the sound and the feet go hand in hand? Measured from the finished sound, never from the plan.
  steps: onsets heard in the feet stem inside the seen stretches, against the footfalls the eye measured
  tune:  note starts heard in the flute stem inside those stretches, against the beats of the feet
Self-proof: the same sound slid 150 ms late must score clearly worse, or the check proves nothing.
  python3 -m feel.hand WALK_OUT_DIR"""
import sys, json, os, numpy as np, soundfile as sf
from scipy import signal
def onsets(x, sr, a, b, rel=.15, gap=.07):
    e = np.abs(x[int(a * sr):int(b * sr)]).max(1); e = signal.sosfiltfilt(signal.butter(2, 60, fs=sr, output='sos'), e); d = np.maximum(0, np.diff(e, prepend=e[0]))
    if d.max() <= 0: return np.array([])
    pk, _ = signal.find_peaks(d, height=d.max() * rel, distance=int(gap * sr)); pk = pk[pk > .05 * sr]; return a + pk / sr
def score(heard, seen, tol):
    if not len(heard) or not len(seen): return 0, 0, []
    err = [min(seen, key=lambda s: abs(s - h)) - h for h in heard]; hit = sum(abs(e) <= tol for e in err)
    found = sum(any(abs(h - s) <= tol for h in heard) for s in seen); return hit / len(heard), found / len(seen), err
def main(out):
    d = json.load(open(os.path.join(out, 'walk.json'))); feet, sr = sf.read(os.path.join(out, 'stems', 'feet.wav'), dtype='float32'); mus, _ = sf.read(os.path.join(out, 'stems', 'flute.wav'), dtype='float32')
    lines = []; ok = True
    for name, x, tol, seen_all, rel, gap in (('STEPS', feet, .042, d['footfalls'], .2, .05), ('TUNE', mus, .06, d['footfalls'], .4, .25)):
        res = {}
        for shift in (0, .15):
            H = []; S = []
            for s in d['spans']:
                h = onsets(x, sr, s['from'], s['to'], rel, gap) + shift; H += list(h); S += [t for t in seen_all if s['from'] <= t <= s['to']]
            res[shift] = score(H, S, tol) + (len(H), len(S))
        on, found, err, nh, ns = res[0]; on2 = res[.15][0]
        good = on >= (.85 if name == 'STEPS' else .7) and on - on2 >= .3 and (name == 'TUNE' or found >= .9); ok &= good
        lines.append(f"{name}: {nh} heard in the seen stretches, {on * 100:.0f}% within {tol * 1000:.0f} ms of a seen footfall (slid 150 ms late: {on2 * 100:.0f}%)" + (f"; {found * 100:.0f}% of {ns} seen footfalls have a step" if name == 'STEPS' else '') + (f"; median miss {np.median(np.abs(err)) * 1000:.0f} ms" if len(err) else '') + ('  -> PASS' if good else '  -> FAIL'))
    txt = 'HAND IN HAND\n  ' + '\n  '.join(lines) + '\n  ' + ('PASS' if ok else 'FAIL'); open(os.path.join(out, 'hand.txt'), 'w').write(txt + '\n'); print(txt)
if __name__ == '__main__': main(sys.argv[1])
