"""COMES FROM WHERE IT IS: the ear's check on placement. It reads only the finished stems and the eye's track, never the designer's plan.
For every attack heard in the llama's stems (feet, mouth, body) while the eye has the llama in view, compare the side the sound sits on
(level in each ear over 80 ms) with the side the llama is on. Self-proof: swap the ears and the agreement must turn against the picture.
  python3 -m feel.place OUT_DIR WHERE.json EYE.json"""
import sys, os, json, numpy as np, soundfile as sf
from scipy import signal
from .where import Where, heard_pan, SR
def onsets(m, rel=.12, gap=.12):
    w = int(.005 * SR); e = np.sqrt(np.convolve(m ** 2, np.ones(w) / w, 'same')); d = np.maximum(0, np.diff(e, prepend=e[0])); d = np.convolve(d, np.ones(w) / w, 'same')
    pk, _ = signal.find_peaks(d, height=d.max() * rel * .1, distance=int(gap * SR)); pk = pk[[e[i:i + int(.03 * SR)].max() > e.max() * 10 ** (-30 / 20) for i in pk]]; return pk / SR   # only attacks within 30 dB of the loudest: a tail's ripple is not an attack
def measure(x, W, lab):
    rows = []
    for t in onsets(x.mean(1)):
        pan, dist, ok = W.at(lab, t)
        if ok: rows.append((t, pan, heard_pan(x, t), dist))
    return np.array(rows) if rows else np.zeros((0, 4))
def main(out, wheref, eyef):
    W = Where(wheref, json.load(open(eyef))['shots']); P = lambda k: sf.read(os.path.join(out, 'stems', 'parts', k + '.wav'), dtype='float32')[0]
    x = P('feet') + P('mouth') + P('body'); R = measure(x, W, 'llama'); lines = []
    def score(R):
        if len(R) < 8: return float('nan'), float('nan'), 0
        off = np.abs(R[:, 1]) > .15; side = float((np.sign(R[off, 1]) == np.sign(R[off, 2])).mean()) if off.sum() else float('nan'); return float(np.corrcoef(R[:, 1], R[:, 2])[0, 1]), side, int(off.sum())
    c, s, n = score(R); Rm = measure(x[:, ::-1], W, 'llama'); cm, sm, _ = score(Rm)
    ok = c > .5 and s > .8 and cm < 0 and sm < .5
    lines.append(f"COMES FROM WHERE IT IS: {'PASS' if ok else 'FAIL'}")
    lines.append(f"  attacks heard while the llama is in view: {len(R)}; of those, llama clearly off centre: {n}")
    lines.append(f"  heard side follows seen side: corr {c:.2f} (need > .5); same side as the llama {100 * s:.0f}% (need > 80%)")
    lines.append(f"  self-proof, ears swapped: corr {cm:.2f}, same side {100 * sm:.0f}% (must turn against the picture)")
    if len(R):
        far = R[:, 3] > np.median(R[:, 3]); b = lambda t: (lambda s_: 10 * np.log10(((signal.sosfilt(signal.butter(2, 5000, 'hp', fs=SR, output='sos'), s_) ** 2).mean() + 1e-12) / ((s_ ** 2).mean() + 1e-12)))(x[int(t * SR):int((t + .12) * SR)].mean(1))
        tn = np.mean([b(t) for t in R[~far, 0]]); tf = np.mean([b(t) for t in R[far, 0]])
        lines.append(f"  far sounds are duller: share above 5 kHz {tn:.1f} dB when near, {tf:.1f} dB when far (not a pass mark: different sounds happen at different distances)")
    lines.append(f"  the eye's coverage: " + ', '.join(f"{k} in {100 * v:.0f}% of frames" for k, v in W.seen.items()))
    txt = '\n'.join(lines); open(os.path.join(out, 'place.txt'), 'w').write(txt + '\n'); print(txt)
if __name__ == '__main__': main(*sys.argv[1:4])
