"""Picture department. A film in, a shot list out: where the cuts are, how much moves inside each shot, and the frames a describer needs.
  python3 -m director.film shots VIDEO OUT_DIR      -> shots.json, frames/shot-NNN-{a,b}.jpg, sheet-*.jpg
Nothing here guesses what a shot means. It only measures."""
import sys, os, json, subprocess, numpy as np
W, H, FPS = 96, 54, 12
def frames(video):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', video, '-vf', f'fps={FPS},scale={W}:{H}', '-pix_fmt', 'gray', '-f', 'rawvideo', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, H, W).astype(np.float32)
def shots(video, out, min_len=1.0):
    os.makedirs(os.path.join(out, 'frames'), exist_ok=True); F = frames(video); n = len(F); dur = n / FPS
    d = np.abs(np.diff(F, axis=0)).mean((1, 2)); d = np.concatenate([[0], d])                        # how much the picture changed from the frame before
    hist = np.stack([np.histogram(f, bins=16, range=(0, 255))[0] / (W * H) for f in F]); hd = np.concatenate([[0], np.abs(np.diff(hist, axis=0)).sum(1)])
    med = np.array([np.median(d[max(0, i - 12): i + 12]) for i in range(n)]); cut = (d > 4 * med + 6) & (hd > .35)   # a cut: far above the motion around it, and the tones change too
    cuts = [0.0]
    for i in np.where(cut)[0]:
        if i / FPS - cuts[-1] >= min_len: cuts.append(i / FPS)
    S = []
    for k, (a, b) in enumerate(zip(cuts, cuts[1:] + [dur])):
        i0, i1 = int(a * FPS) + 1, max(int(a * FPS) + 2, int(b * FPS)); m = d[i0:i1]; lum = F[i0:i1].mean()
        sm = np.convolve(m, np.ones(3) / 3, 'same'); pk = []
        for i in np.argsort(sm)[::-1]:                                                                   # the moments inside the shot where the most happens
            t = a + (i + 1) / FPS
            if sm[i] > max(2.5 * np.median(sm), 3.0) and all(abs(t - p) > 1.5 for p in pk) and a + .4 < t < b - .4: pk.append(round(float(t), 2))
            if len(pk) >= 2: break
        S.append({'n': k, 'start': round(a, 3), 'end': round(b, 3), 'motion': round(float(m.mean()), 2), 'light': round(float(lum / 255), 2), 'peaks': sorted(pk)})
    for s in S:
        for tag, t in (('a', s['start'] + min(.5, (s['end'] - s['start']) * .25)), ('b', s['start'] + (s['end'] - s['start']) * .7)):
            subprocess.run(['ffmpeg', '-y', '-v', 'error', '-ss', f'{t:.3f}', '-i', video, '-frames:v', '1', '-vf', 'scale=640:-2', os.path.join(out, 'frames', f"shot-{s['n']:03d}-{tag}.jpg")], check=True)
    json.dump({'duration': round(dur, 3), 'shots': S, 'motion': [round(float(x), 2) for x in d[::3]], 'motion_hop': 3 / FPS}, open(os.path.join(out, 'shots.json'), 'w'))
    return S
if __name__ == '__main__':
    S = shots(sys.argv[2], sys.argv[3]); print(len(S), 'shots'); print(' '.join(f"{s['n']}:{s['start']:.1f}-{s['end']:.1f}(m{s['motion']:.0f}{'*' * len(s['peaks'])})" for s in S))
