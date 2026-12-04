"""Music, small, from intent only. One motif (5 notes) in all three music-led moments; under lines get at most one held note.
  python3 -m feel.music  -> raw/music.wav (+ raw/music/<part>.wav, music_score.json)"""
import json, os, sys, numpy as np, soundfile as sf
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from director.orchestra import render, DESKS
from loom.dsp import pan, reverb
from .paths import DUR, SF2, PROBE, p
SR = 48000
MOTIF = [0, 4, 7, 5, 2]                       # D F# A G E, in semitones from the key note: up, up, step down, step down
MUSIC_WORDS = ('note', 'tone', 'string', 'music', 'drone', 'tremolo', 'chord', 'cello', 'violin', 'pad', 'melody')
def music_under(m): return m['lead'] not in ('silence', 'music') and any(w in (m.get('under') or '').lower() for w in MUSIC_WORDS)
def kind_of(m):
    f = (m['feel'] + ' ' + m.get('under', '')).lower(); c = (m['t0'] + m['t1']) / 2
    if 'defeat' in f or 'solo' in f or 60 < c < 76: return 'defeat'
    if 'bush' in f or 'desire' in f or 30 < c < 41: return 'desire'
    return 'arrival'
def arrival(a, b):
    """light and bouncy: pizzicato violins state the motif, pizz cellos on the beat, the clarinet answers once."""
    beat = .5; t = a + .5; vn, vc, cl = [], [], []; key = 74
    rh = [0, .5, 1.0, 1.75, 2.0]                # in beats: short short short, a skip, land
    for k, tr in enumerate([0, 0, 7, 0]):
        if t + 4 * beat > b - .6: break
        for r, iv in zip(rh, MOTIF): vn.append([t + r * beat, .2, key + tr + iv, 74 if r == 0 else 64])
        for r in (0, 2): vc.append([t + r * beat, .3, 50 + (tr if r == 0 else 7 + tr - 12 if tr else 7) - (0), 72])
        if k == 2:                               # clarinet answers the motif, legato, one octave down
            ct = t + 4 * beat
            for r, iv in zip(rh, MOTIF): cl.append([ct + r * beat, .45, 62 + iv, 58])
        t += 4 * beat if k != 2 else 8 * beat
    return {'arr_vn_pizz': {'desk': 'violins1_pizz', 'notes': vn}, 'arr_vc_pizz': {'desk': 'cellos_pizz', 'notes': vc}, 'arr_clarinet': {'desk': 'clarinet', 'notes': cl}}
def desire(a, b):
    """warm and slow: the motif on solo cello, violas hold one note under it."""
    span = (b - a) - .3; d = [1, 1, 1.4, 1, 2.2]; s = span / sum(d); t = a + .1; vc = []
    for iv, dd in zip(MOTIF, d): vc.append([t, dd * s * 1.05, 62 + iv, 70]); t += dd * s
    return {'des_solo_cello': {'desk': 'solo_cello', 'notes': vc, 'expr': [[a, .55], [a + span * .6, .85], [b, .5]]},
            'des_violas': {'desk': 'violas', 'notes': [[a, b - a, 57, 52]], 'expr': [[a, .3], [a + 1.2, .6], [b, .4]]}}
def defeat(a, b):
    """one solo low woodwind, slower and falling: the motif turned upside down in minor, then a lower fragment."""
    inv = [0, -3, -7, -5, -8]; t = a + .4; bs = []
    for iv in inv: bs.append([t, 1.0, 57 + iv, 66]); t += 0.95
    t += .6
    for iv, dd in zip([-7, -10, -12], [.9, .9, 2.0]): bs.append([t, dd, 57 + iv, 58]); t += dd
    return {'def_bassoon': {'desk': 'bassoon', 'notes': [n for n in bs if n[0] + n[1] < b - .3], 'expr': [[a, .7], [b - 2, .55], [b, .3]]}}
def held(m, i):
    return {f'under_{i}': {'desk': 'violas', 'notes': [[m['t0'] + .2, m['t1'] - m['t0'] - .5, 57, 40]], 'expr': [[m['t0'], .3], [m['t1'], .3]]}}
def main():
    I = json.load(open(p('intent.json')))['moments']; probe = json.load(open(PROBE)); parts = {}; plan = []
    for i, m in enumerate(I):
        if m['lead'] == 'music':
            k = kind_of(m); parts.update({'arrival': arrival, 'desire': desire, 'defeat': defeat}[k](m['t0'], m['t1'])); plan.append([m['t0'], m['t1'], k])
        elif music_under(m): parts.update(held(m, i)); plan.append([m['t0'], m['t1'], 'held note: ' + m['under']])
    # hard rule enforced here too: no note may sound inside the windows around weight 3 hits
    hits = [e for e in json.load(open(p('events.json'))) if e['kind'] == 'hit' and e['weight'] == 3]
    for P in parts.values():
        P['notes'] = [n for n in P['notes'] if not any(n[0] < h['t0'] + 1.5 and n[0] + n[1] > h['t0'] - .6 for h in hits)]
    stems = render(parts, DUR, SF2, p('raw/music'), probe)
    mix = np.zeros((int(DUR * SR), 2), np.float32)
    for name, f in stems.items():
        x, _ = sf.read(f, dtype='float32'); mix += pan(x, DESKS[parts[name]['desk']][4] * .6)
    wet = reverb(mix, room=.35, damping=.6, width=.8); mix = mix + .18 * wet
    sf.write(p('raw/music.wav'), mix, SR, subtype='FLOAT')
    json.dump({'motif_semitones': MOTIF, 'key': 'D', 'plan': plan, 'parts': parts}, open(p('music_score.json'), 'w'), indent=1)
    for x in plan: print(x)
    print({k: (v['desk'], len(v['notes'])) for k, v in parts.items()})
if __name__ == '__main__': main()
