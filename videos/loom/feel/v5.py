"""v5: v4's events, names, intent and music, sounded with model-made units from the sound library (feel/library.py) where a class has vetted clips,
synthesis where it has none. The air beds (wind, crickets) are rebuilt from library beds on v1's spans and levels; the space bed stays synthesis.
  python3 -m feel.v5  -> raw_v5/..., intent_v5.json (must equal intent_v4.json), session_v5.json, v5_origin.json, v5work/v5_sources.json"""
import os, json, numpy as np, soundfile as sf
os.environ['V4_RAW'] = 'raw_v5'; os.environ['V4_TAG'] = 'v5'
from . import fx as F
from . import v4
from .library import Library
from .paths import p
SR = F.SR
# v1's air beds (feel/fx.py build): span, kind; levels are RMS dB pre-mix (the console sets each moment's air level)
AIR = [(1.9, 75.0, 'wind'), (76.9, 87.4, 'wind'), (88.4, 92.2, 'space'), (92.2, 102.2, 'crickets'), (102.3, 118.75, 'wind_morning')]
def bed2(L, bc, t0, t1, db, tag):
    """a stereo bed: two independent library streams, faded 0.8 s, at RMS db; None when the library has no such bed."""
    if not L.has_bed(bc): return None, None
    with F.own_rng(tag):
        a, oa = L.bed(bc, t1 - t0, F.rng); b, ob = L.bed(bc, t1 - t0, F.rng)
    n = min(len(a), len(b)); t = np.arange(n) / SR; fade = np.minimum(1, np.minimum(t / .8, (t1 - t0 - t) / .8))
    y = np.stack([F.filt(a[:n], 'hp', 60, 4) * fade, F.filt(b[:n], 'hp', 60, 4) * fade], 1)
    return (y / (np.sqrt((y ** 2).mean()) + 1e-9) * 10 ** (db / 20)).astype(np.float32), [oa, ob]
def air(L):
    bus = F.Bus(); rows = []
    for t0, t1, kind in AIR:
        if kind in ('wind', 'wind_morning'):
            y, o = bed2(L, 'wind', t0, t1, -30, f'v5:air:{t0}')
            if y is None: y = F.wind(t0, t1, -30, 700 if kind == 'wind' else 1000); o = None
        elif kind == 'crickets':
            c, oc = bed2(L, 'crickets', t0, t1, -36, f'v5:air:{t0}:c'); w, ow = bed2(L, 'wind', t0, t1, -42, f'v5:air:{t0}:w')
            c = c if c is not None else F.crickets(t0, t1, -36); w = w if w is not None else F.wind(t0, t1, -42, 400)
            n = min(len(c), len(w)); y = c[:n] + w[:n]; o = (oc or []) + (ow or []) or None
        else: y = F.space(t0, t1, -42); o = None
        bus.put(y, t0); rows.append({'class': kind, 't0': t0, 't1': t1, 'source': 'model' if o else 'synth', 'unit': o, 'energy': float((y.astype(np.float64) ** 2).sum())})
    return bus.x, rows
def main():
    L = Library(); F.LIBRARY = L
    v4.main()
    x, rows = air(L); sf.write(p('raw_v5', 'air.wav'), x, SR, subtype='FLOAT')
    I4, I5 = json.load(open(p('intent_v4.json'))), json.load(open(p('intent_v5.json'))); assert I4 == I5, 'intent changed'
    S = json.load(open(p('session_v5.json'))); C = S['clips']; tot = sum(c['energy'] for c in C)
    by = {}
    for c in C:
        d = by.setdefault(c['class'], {'sounds': 0, 'model': 0, 'energy': 0.0, 'model_energy': 0.0}); d['sounds'] += 1; d['energy'] += c['energy']
        if c.get('source') == 'model': d['model'] += 1; d['model_energy'] += c['energy']
    share = {'effects_sounds': len(C), 'model_sounds': sum(c.get('source') == 'model' for c in C), 'model_sound_share': round(sum(c.get('source') == 'model' for c in C) / len(C), 3),
             'model_energy_share': round(sum(c['energy'] for c in C if c.get('source') == 'model') / tot, 3),
             'air_model_energy_share': round(sum(r['energy'] for r in rows if r['source'] == 'model') / sum(r['energy'] for r in rows), 3)}
    S['effects_source'] = 'v5: model-made units (cvssp/audioldm2-large, vetted, feel/library.py) through fx.generic where the class has units; synthesis otherwise; hand clips synthesis'
    S['air'] = rows; S['model_share'] = share; S['by_class'] = by; json.dump(S, open(p('session_v5.json'), 'w'), indent=1)
    json.dump({'share': share, 'by_class': by, 'air': rows}, open(p('v5work', 'v5_sources.json'), 'w'), indent=1)
    print(json.dumps(share)); [print(f"  {k:14s} {d['sounds']:4d} sounds, model {d['model']:4d}") for k, d in by.items()]
if __name__ == '__main__': main()
