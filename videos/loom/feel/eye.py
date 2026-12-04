"""The eye, with no hand list. Input: the film only (and its cut list, shots.json, which a cut detector wrote).
  python3 -m feel.eye  -> eye.json (+ eye_curves.npz)
Per shot: the subject is the moving pixels after the camera's own shift is taken out (phase correlation), weighted to pixels whose colour differs
from the shot's border colours; its box is tracked per frame. Scale: close when the subject box is taller than 35% of the frame and is cut by the
frame edge, else wide. Parts: wide = head (top third of the box), body (middle), feet (bottom quarter); close = the face (the box rows at least
60% as wide as the widest row), mouth = lower-middle of the face, head = upper face, body = the rest (neck). Each part gets a 24 fps motion curve
(mean aligned luma change in the region, minus what the body does, so a part counts for what it does beyond the torso), then activity spans
(at least 0.4 s over a per-shot threshold), cycles (peaks inside spans: rate, regularity) and sharp onsets. Global: flashes (brightness jumps)
and large whole-frame events (impacts, bursts). Every threshold is a per-shot or per-film statistic; there are no times in this file."""
import json, os, subprocess, numpy as np
from scipy import signal, ndimage
from .paths import CLIP, DUR, FPS, FILM, p
W, H = 320, 180
CLOSE_H = 0.35; MIN_SPAN = 0.4
SUBJ_MIN_S = 0.5; SUBJ_CONN = 0.5; SUBJ_RING = 1.5; SUBJ_PRE = 0.3; SUBJ_BRIDGE_S = 0.5; STEADY_F = 95; CYC_GAP = 0.24; CYC_PROM = 0.1     # v4 (see head_box and main)
OUT = os.environ.get('EYE_OUT', 'eye.json')
NAMED_SCALE = json.load(open(p('shot_scale.json'))) if os.path.exists(p('shot_scale.json')) else {}
def frames():
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', CLIP, '-t', str(DUR), '-vf', f'fps={FPS},scale={W}:{H}', '-pix_fmt', 'rgb24', '-f', 'rawvideo', '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)
def shift_of(a, b):
    """integer translation that maps frame a onto frame b (phase correlation on a Hann-windowed grey frame)."""
    win = np.outer(np.hanning(a.shape[0]), np.hanning(a.shape[1]))
    A = np.fft.fft2(a * win); B = np.fft.fft2(b * win); R = B * np.conj(A); R /= np.abs(R) + 1e-9
    r = np.fft.ifft2(R).real; i, j = np.unravel_index(np.argmax(r), r.shape)
    if i > a.shape[0] // 2: i -= a.shape[0]
    if j > a.shape[1] // 2: j -= a.shape[1]
    return int(i), int(j), float(r.max())
def roll_valid(x, dy, dx):
    y = np.roll(np.roll(x, dy, 0), dx, 1); v = np.ones(x.shape[:2], bool)
    if dy > 0: v[:dy] = False
    elif dy < 0: v[dy:] = False
    if dx > 0: v[:, :dx] = False
    elif dx < 0: v[:, dx:] = False
    return y, v
def region(D, box, fx0, fx1, fy0, fy1):
    x0, x1, y0, y1 = box; bw, bh = x1 - x0, y1 - y0
    a, b = int(x0 + fx0 * bw), int(np.ceil(x0 + fx1 * bw)); c, d = int(y0 + fy0 * bh), int(np.ceil(y0 + fy1 * bh))
    a, c = max(0, a), max(0, c); b, d = min(W, max(b, a + 2)), min(H, max(d, c + 2))
    return float(D[c:d, a:b].mean())
def runs(on, min_len):
    out = []; i = 0; n = len(on)
    while i < n:
        if on[i]:
            j = i
            while j < n and on[j]: j += 1
            if j - i >= min_len: out.append((i, j))
            i = j
        else: i += 1
    return out
def hyst(sm, hi, lo, min_len, gap):
    """runs that start over hi, continue while over lo; runs closer than gap frames are joined."""
    on = np.zeros(len(sm), bool); i = 0
    while i < len(sm):
        if sm[i] > hi:
            a = i
            while a > 0 and sm[a - 1] > lo: a -= 1
            j = i
            while j < len(sm) and sm[j] > lo: j += 1
            on[a:j] = True; i = j
        else: i += 1
    r = runs(on, 1); out = []
    for a, b in r:
        if out and a - out[-1][1] <= gap: out[-1] = (out[-1][0], b)
        else: out.append((a, b))
    return [(a, b) for a, b in out if b - a >= min_len]
def head_box(colk, box):
    """v4, wide shots: where the head is when it is lowered. The animal's silhouette is the subject mask (moving and colour-differs-from-border)
    gathered over +-6 frames inside the box (grown by 20%), largest piece. The torso is its middle band; legs are what hangs straight below the torso. The head is the far end of the neck: the mean of
    the silhouette points farthest from the torso's centre (top 3% of distance), after an opening that takes off the thin legs. Returns a square region (side 0.4 x box
    height) on it when that point lies below the box's top third, else None (the top third already holds the head)."""
    x0, x1, y0, y1 = box; bw, bh = x1 - x0, y1 - y0
    if bh < 8 or bw < 8: return None
    X0, X1, Y0, Y1 = int(max(0, x0 - .2 * bw)), int(min(W, x1 + .2 * bw)), int(max(0, y0 - .2 * bh)), int(min(H, y1 + .2 * bh))
    m = colk[Y0:Y1, X0:X1]
    if m.sum() < 40: return None
    lab, nl = ndimage.label(ndimage.binary_dilation(m, iterations=1))
    if nl > 1: sz = ndimage.sum(m, lab, range(1, nl + 1)); m = m & (lab == 1 + int(np.argmax(sz)))
    rr = max(1, int(round(.06 * bh)))                                   # legs are thin: an opening this wide takes them off and leaves torso, neck and head
    st = np.hypot(*np.mgrid[-rr:rr + 1, -rr:rr + 1]) <= rr; mo = ndimage.binary_opening(m, structure=st)
    if mo.sum() >= 20: m = mo
    ys, xs = np.nonzero(m); ys = ys + Y0; xs = xs + X0
    tb = (ys >= y0 + .34 * bh) & (ys < y0 + .75 * bh)
    if tb.sum() < 20: return None
    cx, cy = xs[tb].mean(), ys[tb].mean(); tx0, tx1 = np.percentile(xs[tb], 10), np.percentile(xs[tb], 90)
    d = np.hypot(xs - cx, ys - cy); far = d >= np.percentile(d, 97); hx, hy = xs[far].mean(), ys[far].mean()
    if hy <= y0 + .34 * bh or tx0 <= hx <= tx1: return None             # lowered = below the top third and out in front of the torso
    r = .2 * bh; return [int(max(0, hx - r)), int(min(W, hx + r + 1)), int(max(0, hy - r)), int(min(H, hy + r + 1))]
def main():
    F = frames(); n = len(F); t = np.arange(n) / FPS; print('frames', F.shape)
    G = F.astype(np.float32).mean(3); Fc = F.astype(np.float32)
    shots = json.load(open(os.path.join(FILM, 'shots.json')))['shots']
    starts = sorted({int(round(s['start'] * FPS)) for s in shots} | {0}) + [n]
    shot_of = np.zeros(n, int)
    for k, (a, b) in enumerate(zip(starts, starts[1:])): shot_of[a:b] = k
    is_cut = np.zeros(n, bool); is_cut[[s for s in starts[1:-1]]] = True
    # 1. camera shift and aligned change per frame
    small = G[:, ::2, ::2]; D = np.zeros((n, H, W), np.float32); cam = np.zeros((n, 2)); bri = G.mean((1, 2)); gmot = np.zeros(n)
    for k in range(1, n):
        if is_cut[k]: continue
        dy, dx, _ = shift_of(small[k - 1], small[k]); dy, dx = 2 * dy, 2 * dx; cam[k] = (dy, dx)
        prev, v = roll_valid(Fc[k - 1], dy, dx); d = np.abs(Fc[k] - prev).mean(2); d[~v] = 0; D[k] = d
        gmot[k] = float(np.abs(G[k] - G[k - 1]).mean())
    # 2. per shot: subject mask (moving x colour-differs-from-border), box, scale, parts
    curves = {k: np.zeros(n) for k in ('mouth', 'head', 'feet', 'body', 'upper')}; boxes = np.zeros((n, 4)); scale_of = {}; shot_info = []
    has = np.zeros(n, bool); headpt = np.full((n, 2), np.nan); mouthbox = np.full((n, 4), np.nan); subj_tracks = []
    for si, (a, b) in enumerate(zip(starts, starts[1:])):
        if b - a < 3: continue
        Ds = D[a + 1:b]; thr = max(float(np.percentile(Ds, 97)), 3.0 * float(np.median(Ds)) + 1e-3)        # per-shot: the top 3% of change, at least 3x the shot's median
        ring = np.concatenate([Fc[a:b, :8].reshape(-1, 3), Fc[a:b, -8:].reshape(-1, 3), Fc[a:b, :, :8].reshape(-1, 3), Fc[a:b, :, -8:].reshape(-1, 3)])[::7]
        cents = ring[np.random.default_rng(0).choice(len(ring), min(64, len(ring)), replace=False)]
        mv = Ds > thr
        acc = np.zeros((b - a, H, W), bool)
        for k in range(a + 1, b):
            lo, hi = max(a + 1, k - 4), min(b, k + 5); acc[k - a] = mv[lo - a - 1:hi - a - 1].any(0)
        # colour against the border: distance to the nearest border colour, threshold = the shot's 80th percentile of that distance
        cd = np.zeros((b - a, H // 4, W // 4), np.float32)
        for k in range(a, b):
            px = Fc[k, ::4, ::4].reshape(-1, 3); dd = np.sqrt(((px[:, None, :] - cents[None]) ** 2).sum(2)).min(1); cd[k - a] = dd.reshape(H // 4, W // 4)
        cthr = float(np.percentile(cd, 80)); col = ndimage.zoom(cd > cthr, (1, 4, 4), order=0)[:, :H, :W]
        subj = acc & (col | (acc.sum((1, 2), keepdims=True) < 0.02 * H * W))
        cnt = subj.sum((1, 2)); minpx = max(30, 0.002 * H * W)
        bx = np.full((b - a, 4), np.nan); conn = np.zeros(b - a)
        for k in range(b - a):
            if cnt[k] < minpx: continue
            # the subject is the largest connected blob (moving grass and straws are small, scattered blobs)
            lab, nl = ndimage.label(ndimage.binary_dilation(subj[k], iterations=3)); tot_px = float(subj[k].sum())
            if nl > 1:
                sz = ndimage.sum(subj[k], lab, range(1, nl + 1)); subj[k] &= lab == (1 + int(np.argmax(sz)))
            conn[k] = subj[k].sum() / max(1.0, tot_px)
            if subj[k].sum() < minpx: continue
            ys, xs = np.nonzero(subj[k]); bx[k] = [np.percentile(xs, 3), np.percentile(xs, 97) + 1, np.percentile(ys, 3), np.percentile(ys, 97) + 1]
        # v4: a subject must persist and move as one connected thing. Frames are linked into tracks while the box overlaps the last one (IoU >= 0.2,
        # gaps up to 2 frames); a track counts only if it lasts SUBJ_MIN_S, its largest blob holds most of the moving pixels (title letters and
        # parallax edges of scenery are many scattered blobs), and the change inside its box stands out from the ring around it (a static thing
        # seen through a camera move changes about as much as what surrounds it).
        has_s = np.zeros(b - a, bool); trk = []; cur = []; last = None
        def iou(p_, q_):
            ix = max(0.0, min(p_[1], q_[1]) - max(p_[0], q_[0])); iy = max(0.0, min(p_[3], q_[3]) - max(p_[2], q_[2])); i_ = ix * iy
            return i_ / ((p_[1] - p_[0]) * (p_[3] - p_[2]) + (q_[1] - q_[0]) * (q_[3] - q_[2]) - i_ + 1e-9)
        vk = np.nonzero(~np.isnan(bx[:, 0]))[0]; sb = bx.copy()             # link on boxes smoothed over the valid frames (9-frame median): the raw box jitters
        if len(vk): sb[vk] = np.stack([ndimage.median_filter(bx[vk, j], size=9, mode='nearest') for j in range(4)], 1)
        for k in range(b - a):
            if np.isnan(bx[k, 0]): continue
            cd_ = np.hypot((sb[k, 0] + sb[k, 1] - sb[last, 0] - sb[last, 1]) / 2, (sb[k, 2] + sb[k, 3] - sb[last, 2] - sb[last, 3]) / 2) if cur else 1e9
            if cur and k - last <= 3 and (iou(sb[k], sb[last]) >= .1 or cd_ <= .5 * max(sb[last, 1] - sb[last, 0], sb[last, 3] - sb[last, 2])): cur.append(k)
            else:
                if cur: trk.append(cur)
                cur = [k]
            last = k
        if cur: trk.append(cur)
        if os.environ.get('EYE_DEBUG'): print('shot', si, 'valid', int((~np.isnan(bx[:, 0])).sum()), 'of', b - a, 'tracks', [(round((a + q[0]) / FPS, 2), len(q)) for q in trk if len(q) > 3])
        for tr in trk:
            if (tr[-1] - tr[0] + 1) < min(SUBJ_MIN_S, .6 * (b - a) / FPS) * FPS: continue
            # it was there before it moved: the silhouette (colour differs from the border) already filled the track's first box half a second
            # earlier, or the track starts at the cut or at the frame edge. A title or an overlay appears out of the background mid-frame.
            k0 = tr[0]; kb = max(0, k0 - 12); r0 = [int(v) for v in bx[k0]]; km = tr[len(tr) // 2]
            fr_b = float(col[kb, r0[2]:r0[3], r0[0]:r0[1]].mean()) if r0[3] > r0[2] and r0[1] > r0[0] else 0.0
            fr_m = float(col[km, r0[2]:r0[3], r0[0]:r0[1]].mean()) if r0[3] > r0[2] and r0[1] > r0[0] else 0.0
            edge = r0[0] <= 2 or r0[1] >= W - 2 or r0[2] <= 2 or r0[3] >= H - 2
            pre_ok = k0 <= 6 or edge or fr_b >= SUBJ_PRE * max(fr_m, 1e-3)
            rat = []
            for k in tr[::2]:
                x0, x1, y0, y1 = bx[k]; w_, h_ = x1 - x0, y1 - y0; Dk = D[a + k]
                X0, X1, Y0, Y1 = int(max(0, x0 - .5 * w_)), int(min(W, x1 + .5 * w_)), int(max(0, y0 - .5 * h_)), int(min(H, y1 + .5 * h_))
                inner = Dk[int(y0):int(np.ceil(y1)), int(x0):int(np.ceil(x1))]; outer = Dk[Y0:Y1, X0:X1]
                ring_n = outer.size - inner.size
                if ring_n < 20 or inner.size < 4: continue
                rat.append(inner.mean() / ((outer.sum() - inner.sum()) / ring_n + 1e-3))
            c_ok = float(np.median(conn[tr])) >= SUBJ_CONN and pre_ok; r_ok = bool(rat) and float(np.median(rat)) >= SUBJ_RING
            subj_tracks.append({'shot': si, 't0': round((a + tr[0]) / FPS, 3), 't1': round((a + tr[-1] + 1) / FPS, 3), 'connected': round(float(np.median(conn[tr])), 2),
                                'inside_over_ring': round(float(np.median(rat)), 2) if rat else None,
                                'there_before': round(fr_b / max(fr_m, 1e-3), 2), 'edge_or_cut': bool(edge or k0 <= 6), 'kept': bool(c_ok and r_ok)})
            if c_ok and r_ok: has_s[tr[0]:tr[-1] + 1] = True
        kk = np.nonzero(has_s)[0]                                       # the subject persists across a short break between two kept tracks
        for u, v_ in zip(kk, kk[1:]):
            if 1 < v_ - u <= SUBJ_BRIDGE_S * FPS: has_s[u:v_] = True
        bx[~has_s] = np.nan; ok = ~np.isnan(bx[:, 0])
        if ok.sum() == 0: shot_info.append({'shot': si, 't0': round(a / FPS, 3), 't1': round(b / FPS, 3), 'subject': False}); continue
        has[a:b] = has_s
        med = np.nanmedian(bx, 0)
        for j in range(4):
            col_ = np.where(ok, bx[:, j], med[j]); bx[:, j] = ndimage.median_filter(col_, size=13, mode='nearest')
        boxes[a:b] = bx
        hfrac = float(np.median((bx[:, 3] - bx[:, 2]) / H)); cut_edge = float(np.mean((bx[:, 3] >= H - 3) | (bx[:, 2] <= 2)))
        scale = 'close' if hfrac > CLOSE_H else 'wide'; how = 'box'
        # the box rule cannot tell a close up from a near wide shot on this kind of film (the box holds only what moves), so when the naming model
        # has answered whether the animal's legs are visible (shot_scale.json), that answer sets the scale; a 'close' with a small box stays wide
        nm = NAMED_SCALE.get(str(si), {}).get('scale')
        if nm in ('close', 'wide'):
            scale, how = nm, 'namer'
            if nm == 'close' and hfrac < .25: scale, how = 'wide', 'namer said close, box too small: wide'
        scale_of[si] = scale
        # face rows for a close up: rows of the shot's accumulated subject mask at least 60% as wide as the widest row
        face = None
        if scale == 'close':
            m = subj.mean(0); x0, x1, y0, y1 = [int(v) for v in med]; m = m[y0:y1, x0:x1] > .05
            wid = np.array([(int(np.ptp(np.nonzero(r)[0])) + 1) if r.any() else 0 for r in m]); wid = ndimage.median_filter(wid, 5)
            rows = np.nonzero(wid >= .6 * wid.max())[0]; f0, f1 = (rows.min(), rows.max() + 1) if len(rows) else (0, len(wid))
            face = ((f0) / max(1, y1 - y0), (f1) / max(1, y1 - y0))
        # v4: in a close up the face regions sit on a steady box (4 s running median): the moving-pixel box jumps from frame to frame with every
        # blink and ear flick, and a region that jumps with it adds its own peaks to the jaw's curve
        if scale == 'close':
            steady = np.stack([ndimage.median_filter(bx[:, j], size=STEADY_F, mode='nearest') for j in range(4)], 1); boxes[a:b] = steady
        if scale != 'close':                                            # the head is taken as lowered only when it stays so for at least half a second
            hbs = [head_box(subj[max(0, k - a - 6):k - a + 7].any(0), bx[k - a]) if has[k] else None for k in range(a, b)]
            low = ndimage.median_filter(np.array([h is not None for h in hbs], np.uint8), size=13, mode='nearest').astype(bool)
            for i_, h in enumerate(hbs):
                if h is None and low[i_]:                                # a frame inside a lowered stretch with no point found: the neighbours' region
                    nb = [hbs[q] for q in range(max(0, i_ - 6), min(len(hbs), i_ + 7)) if hbs[q] is not None]
                    hbs[i_] = [int(np.median([q[j] for q in nb])) for j in range(4)] if nb else None
                if not low[i_]: hbs[i_] = None
        for k in range(a + 1, b):
            if not has[k]: continue
            box = bx[k - a]; Dk = D[k]
            if scale == 'close':
                box = steady[k - a]; f0, f1 = face; fh = f1 - f0; bh_ = box[3] - box[2]; mouthbox[k] = [box[0], box[1], box[2] + (f0 + .5 * fh) * bh_, box[2] + f1 * bh_]
                curves['mouth'][k] = region(Dk, box, 0, 1, f0 + .5 * fh, f1)
                curves['upper'][k] = region(Dk, box, .15, .85, f0, f0 + .45 * fh)
                curves['head'][k] = curves['upper'][k]
                curves['body'][k] = region(Dk, box, .15, .85, f1, 1.0) if f1 < .95 else 0.0
                curves['feet'][k] = 0.0
            else:
                hb = hbs[k - a]
                if hb is not None:                                     # head lowered below the top third: the mouth region follows the head
                    headpt[k] = [(hb[0] + hb[1]) / 2, (hb[2] + hb[3]) / 2]; mouthbox[k] = hb
                    curves['head'][k] = float(Dk[hb[2]:hb[3], hb[0]:hb[1]].mean())
                else:
                    curves['head'][k] = region(Dk, box, 0, 1, 0, .34); x0, x1, y0, y1 = box; mouthbox[k] = [x0, x1, y0, y0 + .34 * (y1 - y0)]
                curves['mouth'][k] = curves['head'][k]
                curves['body'][k] = region(Dk, box, 0, 1, .34, .75); curves['feet'][k] = region(Dk, box, 0, 1, .75, 1.0)
        shot_info.append({'shot': si, 't0': round(a / FPS, 3), 't1': round(b / FPS, 3), 'subject': True, 'scale': scale, 'scale_from': how, 'box_h': round(hfrac, 3), 'edge_cut': round(cut_edge, 2),
                          'face_rows': [round(float(x), 2) for x in face] if face else None, 'box_median': [round(float(v), 1) for v in med]})
    # local motion: what a part does beyond the torso (and, in a close up, the mouth beyond the upper face: blinks and whole-head moves cancel)
    loc = {}
    loc['feet'] = np.maximum(0, curves['feet'] - curves['body'])
    loc['mouth'] = np.zeros(n); loc['body'] = curves['body'].copy()
    for si, sc in scale_of.items():
        a, b = starts[si], starts[si + 1]
        if sc == 'close': loc['mouth'][a:b] = np.maximum(0, curves['mouth'][a:b] - .5 * curves['upper'][a:b])
        else: loc['mouth'][a:b] = np.maximum(0, curves['head'][a:b] - curves['body'][a:b])
    for k in loc: loc[k][is_cut] = 0
    # 3. spans, cycles, onsets
    spans = []; sid = 0
    film_floor = {k: float(np.percentile(v[v > 0], 25)) if (v > 0).any() else 0 for k, v in loc.items()}
    for si, sc in scale_of.items():
        a, b = starts[si], starts[si + 1]
        for part in ('mouth', 'feet', 'body'):
            if part == 'feet' and sc == 'close': continue
            v = loc[part][a:b]; sm = np.convolve(v, np.ones(5) / 5, 'same')
            # per shot: active when the 5-frame mean is over 2x the shot's 20th percentile plus the film's floor for that part (a still shot stays quiet)
            thr = 2 * float(np.percentile(sm, 20)) + film_floor[part]
            if part == 'body': thr = max(thr, 2 * film_floor[part] + float(np.percentile(sm, 50)))   # the torso moves with every walk: only its large moves count
            jaw = part == 'mouth' and sc == 'close'                          # v4: a close-up jaw pauses between bites; pauses under 0.6 s do not end the span
            for i, j in hyst(sm, thr, .6 * thr, int(round(MIN_SPAN * FPS)), int(round((.6 if jaw else .35) * FPS))):
                tt = t[a + i:a + j]; vv = np.convolve(v[i:j], [.25, .5, .25], 'same')
                # v4 cycle picker: in a close up the jaw's cycles are the peaks of the mouth region's own change (on the steady box; subtracting the
                # upper face, as the span finder does, puts blink peaks into the jaw); peaks at least 0.24 s apart, prominence 10% of the span's range
                if jaw:
                    pa, pb = max(a + 1, a + i - 3), min(b, a + j + 3)         # a peak on the span's first or last frame is still a peak: search 3 frames past each end
                    cv = np.convolve(curves['mouth'][pa:pb], [.25, .5, .25], 'same'); ct = t[pa:pb]
                else: cv, ct = vv, tt
                pk, pr = signal.find_peaks(cv, distance=max(1, int(round(CYC_GAP * FPS))), prominence=CYC_PROM * (np.percentile(cv, 90) - np.percentile(cv, 10) + 1e-9))
                cyc = [round(float(ct[q]), 3) for q in pk if tt[0] - .1 <= ct[q] <= tt[-1] + .1]; iv = np.diff(cyc)
                rate = round(len(cyc) / max(1e-3, (j - i) / FPS), 2); reg = round(float(1 - iv.std() / iv.mean()), 2) if len(iv) >= 2 else 0.0
                dv = np.diff(np.concatenate([[vv[0]], vv])); on = [round(float(tt[q]), 3) for q in np.nonzero(dv > 3 * np.median(np.abs(dv)) + .5 * vv.std())[0]
                                                                  if q == 0 or dv[q - 1] <= 3 * np.median(np.abs(dv)) + .5 * vv.std()]
                strength = round(float(np.mean(v[i:j]) / (film_floor[part] + 1e-6)), 2)
                spans.append({'id': f's{sid:03d}', 'shot': si, 'part': part, 't0': round(float(t[a + i]), 3), 't1': round(float(t[a + j - 1] + 1 / FPS), 3), 'scale': sc,
                              'cycles': cyc, 'rate_hz': rate, 'regularity': reg, 'cyclic': bool(len(cyc) >= 3 and reg > .4), 'onsets': on, 'strength': strength}); sid += 1
    # 4. global hits: flashes (brightness jumps), impacts (whole-frame change spikes), bursts (change spikes that keep going)
    am = np.array([D[k].mean() for k in range(n)]); am[is_cut] = 0
    near = np.zeros(n, bool)
    for c in starts[1:-1]: near[max(0, c - 2):c + 3] = True                       # a cut is not an event: two frames either side are left out
    db = np.abs(np.diff(bri)); mad = float(np.median(db[db > 0])); hits = []
    # flash: brightness over the next 4 frames against the median of the 0.5 s before, rising fast, and falling back (or the shot ends) within 1.25 s
    sc = np.zeros(n); after_cut = np.zeros(n, bool)
    for c in starts[1:-1]: after_cut[c:c + 3] = True                             # a flash may land on the last frames before a cut, not on the cut itself
    for k in range(1, n - 1):
        if after_cut[k]: continue
        s0 = starts[shot_of[k]]; s1 = starts[shot_of[k] + 1]; a = max(s0, k - 12)
        if k - a < 3: continue
        pre = float(np.median(bri[a:k])); pk = float(bri[k:min(k + 4, s1)].max()); rise = pk - pre
        if rise <= 0 or bri[k] - bri[k - 1] < .25 * rise: continue
        after = bri[k + 6:min(k + 30, s1)]
        if len(after) >= 3 and np.median(after) >= pre + .6 * rise: continue
        sc[k] = rise
    for k in signal.find_peaks(sc, height=50 * mad, distance=6)[0]:
        hits.append({'t': round(float(t[k]), 3), 'kind': 'flash', 'strength': round(float(sc[k] / (50 * mad)), 2), 'shot': int(shot_of[k])})
    # impact / burst: whole-frame aligned change at least 4x the median of the second before (in the shot), and above the film's median change
    med_am = float(np.median(am[am > 0])); ratio = np.zeros(n)
    for k in range(1, n):
        if near[k]: continue
        s0 = starts[shot_of[k]]; a = max(s0, k - FPS)
        if k - a < 4: continue
        base = float(np.median(am[a:k])); ratio[k] = am[k] / (base + .1 * med_am) if am[k] > med_am else 0
    for k in signal.find_peaks(ratio, height=4, distance=7)[0]:
        if any(abs(h['t'] - t[k]) < .15 for h in hits): continue
        s1 = starts[shot_of[k] + 1]; after = am[k:min(k + int(.6 * FPS), s1)]; sustained = float((after > .5 * am[k]).mean())
        kind = 'burst' if sustained > .6 else 'impact'
        hits.append({'t': round(float(t[k]), 3), 'kind': kind, 'strength': round(float(ratio[k] / 4), 2), 'shot': int(shot_of[k])})
    for h in hits: h['strong'] = bool(h['kind'] == 'flash' or h['strength'] >= 2)
    hits.sort(key=lambda h: h['t'])
    E = {'film': os.path.basename(CLIP), 'fps': FPS, 'size': [W, H], 'duration': DUR, 'shots': shot_info, 'spans': spans, 'hits': hits,
         'method': __doc__.strip().split('\n', 2)[2] if __doc__ else ''}
    E['subject_tracks'] = subj_tracks
    E['method'] += ('\nv4: a subject must persist (a box track of at least 1 s), be one connected blob (largest blob >= half the moving pixels) and change more'
                    ' inside its box than in the ring around it (>= 1.5x); in a close up the face regions sit on a 4 s running-median box and jaw cycles are'
                    ' the peaks of the mouth region\'s own change (0.24 s apart, prominence 10%); in a wide shot, when the head is lowered below the top'
                    ' third of the box, the mouth region follows the head (the far end of the neck on the silhouette).')
    json.dump(E, open(p(OUT), 'w'), indent=1)
    np.savez_compressed(p(OUT.replace('.json', '_curves.npz').replace('eye_curves', 'eye_curves')), t=t, boxes=boxes, has=has, headpt=headpt, mouthbox=mouthbox, cam=cam, bri=bri, am=am, **{f'raw_{k}': v for k, v in curves.items()}, **{f'loc_{k}': v for k, v in loc.items()})
    print(len(spans), 'spans,', len(hits), 'hits')
    for s in shot_info: print(s)
if __name__ == '__main__': main()
