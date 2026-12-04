"""Measure the picture for v2: the mouth and head during the eating (eat_motion.json) and, for the whole film, the llama's feet and head
motion (part_motion.json), so that sounds of different body parts can be layered and tied to their own motion.
  python3 -m feel.parts  -> eat_motion.json, part_motion.json, eat_crop_wide.jpg, eat_crop_close.jpg"""
import json, subprocess, numpy as np
from scipy import signal
from .paths import DUR, FPS, CLIP, FILM, p
import os
W, H = 320, 180
# regions as fractions of the frame (x0, x1, y0, y1); checked against frames 13.0 (wide), 15.0, 16.5, 17.95 (close up)
MOUTH = (0.38, 0.64, 0.48, 0.72)       # close up 14.5-18.4: muzzle, lips and jaw; eye and ears left out so blinks do not count
HEAD = (0.42, 0.55, 0.58, 0.82)        # wide 12.3-14.35: the lowered head at the tuft
# stretches where two parts were seen moving at once and the llama stays put, so fixed boxes (checked on frames 13.0 and 43.0) hold the part
LOCAL = [{'t0': 12.1, 't1': 14.4, 'what': 'grazing: head tugs at the tuft, feet shuffle and brace', 'mouth': (0.42, 0.55, 0.58, 0.82), 'feet': (0.30, 0.42, 0.72, 0.86)},
         {'t0': 42.5, 't1': 45.0, 'what': 'standing at the fence: weight shifts, head bobs', 'mouth': (0.45, 0.60, 0.18, 0.45), 'feet': (0.30, 0.52, 0.68, 0.88)}]
CLOSEUPS = [(14.5, 18.417), (28.0, 33.75), (36.75, 39.667), (53.667, 58.583)]   # feet out of frame
def frames():
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', CLIP, '-t', str(DUR), '-vf', f'scale={W}:{H}', '-pix_fmt', 'rgb24', '-f', 'rawvideo', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)
def crop_curve(F, box, t0, t1):
    x0, x1, y0, y1 = int(box[0] * W), int(box[1] * W), int(box[2] * H), int(box[3] * H)
    i0, i1 = int(round(t0 * FPS)), int(round(t1 * FPS)); g = F[i0 - 1:i1 + 1, y0:y1, x0:x1].astype(np.float32).mean(3)
    d = np.abs(np.diff(g, axis=0)).mean((1, 2))                        # d[k]: change from frame i0-1+k to i0+k, stamped at frame i0+k
    t = (np.arange(len(d)) + i0) / FPS; return t, d
def peaks(t, d, a, b, min_gap, prom_frac):
    """peaks of the 3-tap smoothed curve between a and b (the cut, the head lift and the head whip are outside), prominence relative to that span."""
    s = np.convolve(d, [.25, .5, .25], 'same'); m = (t >= a) & (t <= b); tt, ss = t[m], s[m]; pr = prom_frac * (np.percentile(ss, 90) - np.percentile(ss, 10))
    k, _ = signal.find_peaks(ss, distance=max(1, int(round(min_gap * FPS))), prominence=pr); return [round(float(tt[i]), 3) for i in k], s
def save_crop(F, box, t, f):
    i = int(round(t * FPS)); x0, x1, y0, y1 = int(box[0] * 1280), int(box[1] * 1280), int(box[2] * 720), int(box[3] * 720)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{t:.3f}', '-i', CLIP, '-frames:v', '1', '-vf', f'crop={x1 - x0}:{y1 - y0}:{x0}:{y0}', f], check=True)
def part_curves(F):
    """per frame: moving warm pixels (the llama, orange or charred brown; sand and sky do not move), their robust bounding box over +-3 frames,
    and the moving fraction in the box's top third (head) and bottom third (feet)."""
    n = len(F); head = np.zeros(n); feet = np.zeros(n); mid = np.zeros(n); box = np.zeros((n, 4)); cnt = np.zeros(n)
    masks = []
    for i in range(n):
        if i == 0: masks.append(np.zeros((H, W), bool)); continue
        a = F[i - 1].astype(np.int16); b = F[i].astype(np.int16)
        mv = np.abs(b - a).sum(2) > 36; warm = ((b[..., 0] - b[..., 2]) > 25) | ((a[..., 0] - a[..., 2]) > 25)
        masks.append(mv & warm)
    for i in range(n):
        u = np.zeros((H, W), bool)
        for j in range(max(0, i - 3), min(n, i + 4)): u |= masks[j]
        ys, xs = np.nonzero(u); cnt[i] = masks[i].sum()
        if len(ys) < 30: continue
        y0, y1 = np.percentile(ys, [3, 97]); x0, x1 = np.percentile(xs, [3, 97]); box[i] = [x0 / W, x1 / W, y0 / H, y1 / H]
        hgt = max(6, y1 - y0); m = masks[i]; area = max(1, (x1 - x0 + 1) * hgt / 3)
        r0, r1 = int(y0), int(y0 + hgt / 3); head[i] = m[r0:r1, int(x0):int(x1) + 1].sum() / area
        r0, r1 = int(y1 - hgt / 3), int(y1) + 1; feet[i] = m[r0:r1, int(x0):int(x1) + 1].sum() / area
        r0, r1 = int(y0 + hgt / 3), int(y1 - hgt / 3); mid[i] = m[r0:r1, int(x0):int(x1) + 1].sum() / area
    # local motion: a part counts only for what it does beyond the torso (walking moves the whole box; a chew or a step does not)
    return np.maximum(0, head - mid), np.maximum(0, feet - mid), box, cnt, head, feet, mid
def active_spans(t, v, thr, min_dur=.4):
    on = np.convolve(v, np.ones(5) / 5, 'same') > thr; out = []; i = 0
    while i < len(on):
        if on[i]:
            j = i
            while j < len(on) and on[j]: j += 1
            if (j - i) / FPS > min_dur: out.append([round(float(t[i]), 3), round(float(t[j - 1]), 3)])
            i = j
        else: i += 1
    return out
def co_active(t, h, f, th, tf, min_dur=.25):
    on = (np.convolve(h, np.ones(5) / 5, 'same') > th) & (np.convolve(f, np.ones(5) / 5, 'same') > tf); out = []; i = 0
    while i < len(on):
        if on[i]:
            j = i
            while j < len(on) and on[j]: j += 1
            if (j - i) / FPS >= min_dur: out.append([round(float(t[i]), 3), round(float(t[j - 1]), 3)])
            i = j
        else: i += 1
    return out
def main():
    F = frames(); print('frames', F.shape)
    tm, dm = crop_curve(F, MOUTH, 14.5, 18.4); jaw, sm = peaks(tm, dm, 14.6, 17.85, .24, .1)
    th, dh = crop_curve(F, HEAD, 12.3, 14.35); tug, sh = peaks(th, dh, 12.3, 14.2, .2, .05)
    lift_t, lift_d = crop_curve(F, HEAD, 14.2, 14.45)
    mo_t, mo_d = crop_curve(F, MOUTH, 17.7, 18.2); base = np.median(mo_d[:4]); mo_i = int(np.argmax(mo_d > 3 * base))   # first frame the mouth region jumps
    E = {'fps': FPS, 'mouth_box_frac': MOUTH, 'head_box_frac': HEAD,
         'close_mouth': {'t': [round(float(x), 4) for x in tm], 'motion': [round(float(x), 3) for x in dm], 'jaw_cycles': jaw,
                         'rate_per_s': round(len(jaw) / (18.4 - 14.5), 2)},
         'wide_head': {'t': [round(float(x), 4) for x in th], 'motion': [round(float(x), 3) for x in dh], 'tugs': tug},
         'head_lift_peak': round(float(lift_t[np.argmax(lift_d)]), 3),
         'mouth_open': round(float(mo_t[mo_i]), 3),
         'head_whip_peaks': [round(float(x), 3) for x in tm[(tm >= 17.95) & (tm <= 18.3)][signal.find_peaks(dm[(tm >= 17.95) & (tm <= 18.3)])[0]]],
         'note': 'motion = mean absolute luma change per frame inside the box (0-255 scale), 320x180; cycles = peaks of the 3-tap smoothed curve'}
    json.dump(E, open(p('eat_motion.json'), 'w'), indent=1)
    save_crop(F, HEAD, 13.0, p('eat_crop_wide.jpg')); save_crop(F, MOUTH, 16.0, p('eat_crop_close.jpg'))
    print('jaw cycles', len(jaw), jaw); print('tugs', tug); print('lift', E['head_lift_peak'], 'mouth open', E['mouth_open'], 'whip', E['head_whip_peaks'])
    head_loc, feet_loc, box, cnt, head, feet, mid = part_curves(F); t = np.arange(len(F)) / FPS
    for a, b in CLOSEUPS: feet[(t >= a) & (t < b)] = 0
    sh_ = json.load(open(os.path.join(FILM, 'shots.json')))['shots']
    for s in sh_:                                                     # cuts are not motion
        i = int(round(s['start'] * FPS)); feet[max(0, i - 1):i + 2] = 0; head[max(0, i - 1):i + 2] = 0
    live = cnt > 30; thr_h = float(np.percentile(head[live], 60)) if live.any() else 0; thr_f = float(np.percentile(feet[live], 60)) if live.any() else 0
    loc = []
    for L in LOCAL:
        r = {'t0': L['t0'], 't1': L['t1'], 'what': L['what'], 'parts': {}}
        for part in ('mouth', 'feet'):
            tt, dd = crop_curve(F, L[part], L['t0'], L['t1']); r['parts'][part] = {'box_frac': L[part], 't': [round(float(x), 4) for x in tt], 'motion': [round(float(x), 3) for x in dd]}
        sm = {k: np.convolve(r['parts'][k]['motion'], np.ones(3) / 3, 'same') for k in r['parts']}
        r['active_frac'] = {k: round(float((v > 2 * np.percentile(v, 20) + 1.0).mean()), 2) for k, v in sm.items()}
        loc.append(r)
    P = {'fps': FPS, 't0': 0, 'head': [round(float(x), 4) for x in head], 'feet': [round(float(x), 4) for x in feet], 'box': [[round(float(y), 3) for y in b] for b in box],
         'moving_px': [int(x) for x in cnt], 'mid_abs': [round(float(x), 4) for x in mid],
         'head_local': [round(float(x), 4) for x in head_loc], 'feet_local': [round(float(x), 4) for x in feet_loc],
         'co_active_box_thirds': co_active(t, head, feet, thr_h, thr_f), 'local_stretches': loc, 'closeups_feet_out': CLOSEUPS, 'thr_head': thr_h, 'thr_feet': thr_f,
         'active_head': active_spans(t, head, thr_h), 'active_feet': active_spans(t, feet, thr_f),
         'note': 'moving warm pixels (frame diff > 36 summed over RGB, R-B > 25), robust bbox (3-97 pct) over +-3 frames; head = top third, feet = bottom third; '
                 'head/feet = moving fraction of that third (the candidate detector; body travel moves all thirds); *_local = minus the middle third; local_stretches: fixed part boxes, mean abs luma change; active = 5-frame mean over the 60th percentile of frames with a llama, for more than 0.4 s'}
    json.dump(P, open(p('part_motion.json'), 'w'))
    print('thr head', round(thr_h, 4), 'feet', round(thr_f, 4))
if __name__ == '__main__': main()
