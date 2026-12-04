"""The eye's reference: watched events, snapped to the nearest picture onset at 24 fps.
  python3 -m feel.events  -> motion24.json, events.json"""
import json, subprocess, numpy as np
from .paths import CLIP, DUR, FPS, p
# (t0, t1, source, sound, weight, kind)
WATCHED = [
 (1.9, 75.0, 'plain', 'light wind on an open dry plain', 1, 'air'),
 (77.0, 87.4, 'plain', 'light wind on an open dry plain', 1, 'air'),
 (88.4, 92.2, 'space', 'outer space, near silence, tiny far crackle', 1, 'air'),
 (92.2, 102.0, 'night', 'night crickets', 1, 'air'),
 (102.5, 118.75, 'morning', 'morning wind', 1, 'air'),
 (6.0, 12.0, 'llama', 'small hoof steps on sand', 1, 'run'),
 (12.0, 14.4, 'llama', 'sniffs and grazes the ground', 1, 'run'),
 (14.5, 18.4, 'llama', 'chewing close up', 1, 'run'),
 (18.5, 21.5, 'llama', 'hoof steps along the wire fence', 1, 'run'),
 (22.0, 22.0, 'llama', 'small hop', 1, 'hit'),
 (22.4, 22.4, 'llama', 'hop landing', 1, 'hit'),
 (26.0, 26.0, 'llama', 'head shake, ears flap', 1, 'hit'),
 (37.0, 38.5, 'llama', 'lip smack', 1, 'run'),
 (41.0, 42.4, 'fence box', 'electric hum and ticking', 2, 'run'),
 (45.0, 45.0, 'llama', 'head shake and stamp', 1, 'hit'),
 (46.0, 47.3, 'llama', 'gallops off right', 2, 'run'),
 (47.6, 49.8, 'llama', 'gallops in toward the fence', 2, 'run'),
 (50.0, 50.0, 'fence', 'FIRST SHOCK, big blue flash', 3, 'hit'),
 (50.4, 50.4, 'llama', 'lands sitting in dust', 2, 'hit'),
 (54.5, 54.5, 'fence', 'spark snaps on nose', 2, 'hit'),
 (55.0, 58.0, 'llama', 'annoyed grumble', 1, 'run'),
 (61.4, 62.0, 'llama', 'runs in fast from left', 2, 'run'),
 (62.0, 62.0, 'fence', 'SECOND SHOCK, lightning arc', 3, 'hit'),
 (62.6, 62.6, 'llama', 'thrown onto its back, thud', 2, 'hit'),
 (64.5, 65.2, 'fence', 'THIRD SHOCK, arc lifts it', 3, 'hit'),
 (65.5, 65.5, 'llama', 'drops, dust', 2, 'hit'),
 (77.0, 85.9, 'llama', 'body dragging on sand, crawling under fence', 2, 'run'),
 (87.4, 88.4, 'fence', 'ENORMOUS SHOCK, x-ray flash, white-out', 3, 'hit'),
 (92.2, 95.5, 'fence', 'continuous huge arcing', 3, 'run'),
 (95.5, 95.5, 'llama', 'LAUNCH blast puff', 3, 'hit'),
 (95.8, 97.4, 'llama', 'smoke trail rising and receding', 3, 'run'),
 (97.5, 97.5, 'sky', 'star twinkle ting', 1, 'hit'),
 (101.5, 101.5, 'llama', 'CRASH into dirt, dust cloud', 3, 'hit'),
 (103.5, 103.5, 'llama', 'charred head lifts', 1, 'hit'),
 (106.0, 107.4, 'llama', 'scrambles to its feet', 1, 'run'),
 (107.5, 110.0, 'llama', 'wobbles to the bush', 1, 'run'),
 (110.5, 110.5, 'bush', 'BUSH BURSTS INTO FLAME', 3, 'hit'),
 (111.0, 112.5, 'bush', 'burnt bush crumbles, ash', 1, 'run'),
 (116.0, 116.0, 'fence box', 'small spark', 1, 'hit'),
]
def curves():
    w, h = 160, 90
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', CLIP, '-t', str(DUR), '-vf', f'fps={FPS},scale={w}:{h},format=gray', '-f', 'rawvideo', '-'], capture_output=True, check=True).stdout
    f = np.frombuffer(raw, np.uint8).reshape(-1, h, w).astype(np.float32)
    mot = np.concatenate([[0], np.abs(np.diff(f, axis=0)).mean((1, 2))]); bri = f.mean((1, 2)); flash = np.concatenate([[0], np.maximum(0, np.diff(bri))])
    t = np.arange(len(f)) / FPS
    return t, mot, bri, flash
def snap(t, mot, flash, tw, win=0.3):
    """Nearest onset: frame where motion or brightness jumps most relative to the frame before, inside +-win, closest to tw among strong ones."""
    m = mot / (np.percentile(mot, 95) + 1e-6); fl = flash / (np.percentile(flash[flash > 0], 99) + 1e-6) if (flash > 0).any() else flash
    on = np.maximum(0, np.concatenate([[0], np.diff(m)])) + fl
    idx = np.where(np.abs(t - tw) <= win + 1e-6)[0]
    if not len(idx) or on[idx].max() <= 0: return tw, 0.0
    s = on[idx]; strong = idx[s >= 0.5 * s.max()]; i = strong[np.argmin(np.abs(t[strong] - tw))]
    return float(round(t[i], 4)), float(round(on[i], 3))
def main():
    t, mot, bri, flash = curves()
    json.dump({'fps': FPS, 'size': [160, 90], 'motion': [round(float(v), 3) for v in mot], 'brightness': [round(float(v), 2) for v in bri], 'flash': [round(float(v), 3) for v in flash]}, open(p('motion24.json'), 'w'))
    ev = []
    for i, (t0, t1, src, snd, wgt, kind) in enumerate(WATCHED):
        e = {'id': f'e{i:02d}', 't0': t0, 't1': t1, 'source': src, 'sound': snd, 'weight': wgt, 'kind': kind}
        if kind == 'hit':
            s, strength = snap(t, mot, flash, t0)
            if strength < 0.05: s = t0; e['snap_note'] = 'no clear picture onset within 0.3 s, kept watched time'
            e['watched'] = t0; e['snapped'] = s; e['onset_strength'] = strength; e['t0'] = s; e['t1'] = round(s + (t1 - t0), 4)
        ev.append(e)
    json.dump(ev, open(p('events.json'), 'w'), indent=1)
    for e in ev:
        if e['kind'] == 'hit': print(f"{e['id']} {e['sound'][:34]:34s} watched {e['watched']:7.2f} snapped {e['snapped']:7.3f} ({e['snapped']-e['watched']:+.3f}) str {e['onset_strength']}")
    print(len(t), 'frames')
if __name__ == '__main__': main()
