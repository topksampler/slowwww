"""Footfalls, seen. First principle: a foot is down while it does not move against the ground it stands on.
Needs an outline of the animal per frame (feel.modal_see). No film-specific numbers: every size is a fraction of the animal's own height.
  tip      = a lowest point of the outline's under-edge (legs end in tips, even when legs touch higher up)
  foot v   = optical flow of outline pixels just above the tip
  ground v = optical flow of non-animal pixels in a ring round the tip (local, so camera moves and near grass do not matter)
  planted  = |foot v - ground v| under a third of the body's own speed over the ground (a swinging foot outruns the body, a planted one is left behind); a stance is a planted tip carried from frame to frame by the ground's own motion
  footfall = the first frame of a stance
  python3 -m feel.feet MASKS.npz FRAMES_DIR OUT.json [FPS]"""
import sys, json, os, numpy as np, cv2
from scipy import ndimage
from scipy.signal import find_peaks
def tips(m):
    ys, xs = np.where(m)
    if len(xs) < 200: return [], 0
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max(); H = y1 - y0 + 1
    cols = m[:, x0:x1 + 1]; has = cols.any(0); bot = np.where(has, m.shape[0] - 1 - np.argmax(cols[::-1], 0), y0).astype(float)      # under-edge: lowest outline row per column
    bot = ndimage.uniform_filter1d(bot, 3); pad = np.concatenate([[y0], bot, [y0]])
    pk, pr = find_peaks(pad, prominence=0.05 * H, distance=max(2, int(0.03 * H)))
    out = []; W = x1 - x0 + 1
    for p in pk:
        x = int(x0 + p - 1); y = pad[p]
        if not (y > y0 + 0.55 * H and 3 < x < m.shape[1] - 4 and y < m.shape[0] - 4): continue          # an outline cut by the picture's edge ends in an edge, not a foot
        lim = max(0.3 * W, 0.3 * H); leg = False                                                          # a foot has a leg above it: a narrow limb, not a body resting on the ground
        for up in (0.08, 0.12, 0.16, 0.2):
            row = m[int(max(y0, y - up * H))]; lo = max(0, x - int(.06 * H)); near = np.where(row[lo:x + int(.06 * H) + 1])[0]
            if not len(near): continue
            xa = xb = lo + int(near[np.argmin(np.abs(near + lo - x))])
            while xa > 0 and row[xa - 1]: xa -= 1
            while xb < m.shape[1] - 1 and row[xb + 1]: xb += 1
            if xb - xa + 1 < lim: leg = True; break
        if leg: out.append((float(x), float(y)))
    return out, H
def run(maskf, frames, out, fps=24.0):
    M = np.load(maskf); ks = sorted(M.files); idx = [int(k[1:6]) for k in ks]
    dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); obs = []; Hs = []; prev = None
    for n, k in enumerate(ks):
        m = M[k]; g = cv2.imread(os.path.join(frames, k), cv2.IMREAD_GRAYSCALE); T, H = tips(m); Hs.append(H); row = []
        if prev is not None and idx[n] == idx[n - 1] + 1 and H:
            back = dis.calc(g, prev, None); vel = -back                                    # motion of each pixel of this frame, px per frame
            fat = ndimage.binary_dilation(m, iterations=max(2, int(0.02 * H))); yy, xx = np.mgrid[0:m.shape[0], 0:m.shape[1]]
            up = m & (yy < np.where(m)[0].min() + 0.6 * H); far = (~fat) & (yy > m.shape[0] // 2)
            vb = float(np.hypot(*(np.median(vel[up], 0) - np.median(vel[far], 0)))) / H if up.sum() > 50 and far.sum() > 500 else 0.0
            for (x, y) in T:
                d = np.hypot(xx - x, yy - (y - 0.03 * H)); foot = m & (d < 0.04 * H); ring = (~fat) & (d < 0.16 * H) & (yy > y - 0.08 * H)
                if foot.sum() < 6 or ring.sum() < 30: continue
                vf = np.median(vel[foot], 0); vg = np.median(vel[ring], 0); row.append({'x': x, 'y': y, 'r': float(np.hypot(*(vf - vg)) / H), 'vg': [float(vg[0]), float(vg[1])], 'vb': vb})
        obs.append(row); prev = g
    H = float(np.median([h for h in Hs if h])); r = np.array([o['r'] for row in obs for o in row])
    if not any(obs):                                                                       # nothing with legs was seen: say so, do not fall over
        json.dump({'fps': fps, 'body_height_px': 0, 'planted_below': 0, 'body_speed': [0.0] * len(obs), 'footfalls': [], 'already_down': [], 'obs': {k: [] for k in ks}}, open(out, 'w')); return [], obs, 0.0
    vbs = np.array([np.median([o['vb'] for o in row]) if row else np.nan for row in obs]); ok = ~np.isnan(vbs); vbs = np.interp(np.arange(len(obs)), np.where(ok)[0], vbs[ok])
    vbs = ndimage.median_filter(vbs, 13, mode='nearest'); enter = np.maximum(0.3 * vbs, 0.004); thr = float(np.median(enter))        # 0.004 = about one pixel, the flow's own noise
    stances = []; live = []; first = min(n for n, row in enumerate(obs) if row)
    for n, row in enumerate(obs):
        used = set(); nxt = []
        for s in live:
            px = s['x'] + s['vg'][0]; py = s['y'] + s['vg'][1]; best = None                # where the ground carried that spot
            for j, o in enumerate(row):
                d = np.hypot(o['x'] - px, o['y'] - py)
                if j not in used and d < 0.05 * H and (best is None or d < best[0]): best = (d, j)
            if best and row[best[1]]['r'] < 2 * enter[n]:
                o = row[best[1]]; used.add(best[1]); s.update(x=o['x'], y=o['y'], vg=o['vg'], end=n, miss=0); s['n'] += 1; nxt.append(s)
            elif s['miss'] < 3:                                                             # hidden or smeared for a frame or two (a leg passing in front): the ground keeps carrying the spot
                if best: used.add(best[1])
                s.update(x=px, y=py, miss=s['miss'] + 1); nxt.append(s)
        for j, o in enumerate(row):
            landed = any(q['r'] > 2.5 * enter[n] and np.hypot(q['x'] - o['x'], q['y'] - o['y']) < 0.12 * H * b for b in (1, 2, 3) if n - b >= 0 for q in obs[n - b])   # it was swinging just before, close by
            if j not in used and o['r'] < enter[n] and (landed or n <= first + 1): s = {'start': n, 'end': n, 'x0': o['x'], 'y0': o['y'], 'x': o['x'], 'y': o['y'], 'vg': o['vg'], 'n': 1, 'miss': 0}; stances.append(s); nxt.append(s)
        live = nxt
    first = min(n for n, row in enumerate(obs) if row)
    for s in stances:                                                                      # the foot touched down when it ARRIVED at its resting spot, which can be a frame or two before its speed read as zero
        x, y, n = s['x0'], s['y0'], s['start']; s['landed'] = n
        for b in range(1, 5):
            if n - b < 0 or not obs[n - b + 1]: break
            vg = min(obs[n - b + 1], key=lambda o: np.hypot(o['x'] - x, o['y'] - y))['vg']; x -= vg[0]; y -= vg[1]
            if any(np.hypot(o['x'] - x, o['y'] - y) < 0.025 * H for o in obs[n - b]): s['landed'] = n - b
            else: break
    falls = [{'frame': idx[s['landed']], 't': round(idx[s['landed']] / fps, 3), 'x': round(s['x0'], 1), 'y': round(s['y0'], 1), 'held_frames': s['end'] - s['landed'] + 1, 'whole': s['start'] > first + 1}
             for s in stances if s['n'] >= 3]                                              # 'whole' false: the stance was already on when seeing began, so no landing was seen
    falls.sort(key=lambda d: d['frame'])
    json.dump({'fps': fps, 'body_height_px': H, 'planted_below': float(thr), 'body_speed': [round(float(v), 4) for v in vbs], 'footfalls': [f for f in falls if f['whole']], 'already_down': [f for f in falls if not f['whole']],
               'obs': {ks[n]: [[round(o['x'], 1), round(o['y'], 1), round(o['r'], 4)] for o in row] for n, row in enumerate(obs)}}, open(out, 'w'))
    return [f for f in falls if f['whole']], obs, thr
if __name__ == '__main__':
    f, obs, thr = run(sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4]) if len(sys.argv) > 4 else 24.0)
    print(len(f), 'footfalls, planted below %.4f body heights per frame' % thr); print(' '.join(f"{d['frame']}" for d in f)); print('held', [d['held_frames'] for d in f]); print('tips per frame', np.bincount([len(t) for t in obs]))
