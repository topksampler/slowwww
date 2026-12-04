"""v3, built by the system: every effects sound comes from what the eye found (eye.json) and the naming model called it (names.json), sounded through
the generic path in feel/fx.py (fx.generic: class -> generator, driven by times, cycles, onsets, scale, strength). A hand event (v2 events.json) is kept,
with its v2 clips, only where no eye sound covers it. Every clip carries origin 'eye', 'eye-rule' (named by rule because the model said unknown) or 'hand'.
  python3 -m feel.v3  -> raw_v3/{fx_big,fx_small,air,music}.wav, raw_v3/classes/*.wav, raw_v3/parts/*.wav, intent_v3.json, session_v3.json, v3_origin.json
Silence-led, new meaning: no music and no large effects; the small sounds of what is visibly moving still play, quietly (the console plays fx_small
in silence-led moments 8 dB down and mutes fx_big there). A strong eye hit of a big class inside a silence-led moment gets its own short effects
moment, as feel/intent.py already did for hand hits."""
import json, os, pickle, shutil, numpy as np, soundfile as sf
from . import fx as F
from .paths import DUR, p
SR = F.SR; N = F.N
SNAP = p('v3work', 'v2snap')
def v2_puts():
    f = p('v3work', 'v2rerun', 'puts.pkl')
    if not os.path.exists(f):
        os.makedirs(p('v3work', 'v2rerun'), exist_ok=True); F.REC = {'cur': None, 'puts': []}; F.RAW = 'v3work/v2rerun'; F.SESSION = 'v3work/v2rerun/session.json'
        F.build(); pickle.dump(F.REC['puts'], open(f, 'wb')); F.REC = None
    return pickle.load(open(f, 'rb'))
def union_len(iv, a, b):
    m = np.zeros(int((b - a) * 100) + 1, bool)
    for x, y in iv:
        lo, hi = max(a, x), min(b, y)
        if hi > lo: m[int((lo - a) * 100):int((hi - a) * 100)] = True
    return m.sum() / 100
def main():
    E = json.load(open(p('eye.json'))); NM = json.load(open(p('names.json')))['items']
    HE = json.load(open(os.path.join(SNAP, 'events.json'))); I2 = json.load(open(os.path.join(SNAP, 'intent.json')))
    big, small = np.zeros((N, 2), np.float32), np.zeros((N, 2), np.float32); classes, parts = {}, {}; clips = []
    def put(bus, y, t, pn):
        i = int(round(t * SR)); y2 = F.pan2(y, pn) if y.ndim == 1 else y; j = min(N, i + len(y2))
        if i < N and j > max(i, 0): bus[max(i, 0):j] += y2[max(0, -i):j - i]
        return y2
    def add(y2, t, kind, cls, part):
        for d, k in ((classes, cls), (parts, part if kind == 'big' else part + '__small')):
            b = d.setdefault(k, np.zeros((N, 2), np.float32)); i = int(round(t * SR)); j = min(N, i + len(y2))
            if i < N and j > max(i, 0): b[max(i, 0):j] += y2[max(0, -i):j - i]
    # 1. the eye's sounds
    eye_times = []; eye_iv = []; used = []; pend = []
    items = [dict(s, item='span', key=s['id']) for s in E['spans']] + [dict(h, item='hit', key=f'h{i:02d}', t0=h['t'], t1=h['t']) for i, h in enumerate(E['hits'])]
    for it in items:
        c = NM.get(it['key'], {}).get('class', 'unknown'); origin = 'eye'
        if c == 'unknown':
            # the model gave no class: name by rule (flash = shock, cyclic mouth 1.5-4 Hz = chew, cyclic feet = steps), else leave it unsounded
            if it['item'] == 'hit' and it['kind'] == 'flash': c = 'shock'
            elif it['item'] == 'span' and it['part'] == 'mouth' and it['cyclic'] and 1.5 <= it['rate_hz'] <= 4: c = 'chew'
            elif it['item'] == 'span' and it['part'] == 'feet' and it['cyclic']: c = 'steps'
            else: c = None
            origin = 'eye-rule'
        if c in (None, 'none'): continue
        ev = {k: it[k] for k in ('t0', 't1', 'cycles', 'onsets', 'scale', 'strength') if k in it}
        if it['item'] == 'hit': ev = {'t': it['t'], 'strength': it['strength'], 'scale': 'wide'}
        out = F.generic(c, ev, f"v3:{it['key']}:{c}")
        part = it.get('part', 'object')
        for t, y, pn, kind in out:
            meta = {'origin': origin, 'eye': it['key'], 'class': c, 'kind': kind, 'part': part, 'scale': ev.get('scale'), 'stand_in': True}; eye_times.append(t)
            pend.append((t, F.pan2(y, pn), meta))
        if out: used.append(it['key']); eye_iv.append((it['t0'] - .05, max(it['t1'], it['t0'] + .3)))
    eye_times = np.array(sorted(eye_times)); eye_hit_t = np.array(sorted(it['t'] for it in items if it['item'] == 'hit' and it['key'] in used))
    # 2. hand events the eye did not cover: keep their v2 clips
    puts = v2_puts(); kept = []; covered = []
    for e in HE:
        if e['kind'] == 'air': continue
        if e['kind'] == 'hit': cov = bool(len(eye_hit_t)) and float(np.min(np.abs(eye_hit_t - e['t0']))) <= .15   # a hand hit is replaced only by an eye hit
        else: cov = union_len(eye_iv, e['t0'], e['t1']) >= .5 * max(.01, e['t1'] - e['t0'])
        (covered if cov else kept).append(e['id'])
    W = {e['id']: e for e in HE}
    for eid, i, y in puts:
        if eid not in kept: continue
        kind = 'big' if W[eid]['weight'] >= 2 else 'small'
        pend.append((i / SR, y, {'origin': 'hand', 'event': eid, 'class': 'hand', 'sound': W[eid]['sound'], 'kind': kind, 'part': W[eid].get('part', 'object'), 'stand_in': True}))
    # choke: a big sound still ringing when the next big sound starts drops 9 dB over 20 ms, so every big hit lands on its own front
    pend.sort(key=lambda x: x[0]); bt = [t for t, _, m in pend if m['kind'] == 'big']
    for t, y2, m in pend:
        if m['kind'] == 'big':
            nxt = [u for u in bt if t + .03 < u < t + len(y2) / SR]
            if nxt:
                y2 = y2.copy(); j = int((nxt[0] - t) * SR); r = int(.02 * SR); g = np.ones(len(y2), np.float32)
                g[j:j + r] = np.linspace(1, 10 ** (-9 / 20), len(g[j:j + r])); g[j + r:] = 10 ** (-9 / 20); y2 = y2 * g[:, None]
        put(big if m['kind'] == 'big' else small, y2, t, 0.0); add(y2, t, m['kind'], m['class'], m['part'])
        clips.append({**m, 't0': round(t, 3), 't1': round(t + len(y2) / SR, 3), 'energy': float((y2.astype(np.float64) ** 2).sum())})
    # 3. intent: v2's moments (the music's moments stay as they are), silence-led with its new meaning, owed = what the eye found and the hand kept
    M = [dict(m) for m in I2['moments']]; fixes = []
    strong_big = [(h['t'], f'h{i:02d}') for i, h in enumerate(E['hits']) if h['strong'] and NM.get(f'h{i:02d}', {}).get('class') in F.BIG]
    for t, hid in strong_big:
        m = next((m for m in M if m['t0'] <= t < m['t1']), None)
        if m and m['lead'] == 'silence':
            a, b = max(m['t0'], t - .05), min(m['t1'], t + .6); new = []
            for x in M:
                if x['t1'] <= a or x['t0'] >= b: new.append(x); continue
                if x['t0'] < a: new.append({**x, 't1': a})
                if x['t1'] > b: new.append({**x, 't0': b})
            new.append({'t0': round(a, 3), 't1': round(b, 3), 'feel': f'eye hit {hid}', 'lead': 'effects', 'under': '', 'leave': 'music', 'turn': False, 'owed': []})
            M = sorted(new, key=lambda x: x['t0']); fixes.append(f'strong {NM[hid]["class"]} hit {hid} at {t:.2f} sat in silence-led {m["t0"]}-{m["t1"]}: own effects moment {a:.2f}-{b:.2f}')
    for m in M:
        m['owed'] = [k for k in used if m['t0'] <= next(it['t0'] for it in items if it['key'] == k) < m['t1']] + [k for k in kept if m['t0'] <= W[k]['t0'] < m['t1']]
        if m['lead'] == 'silence':
            m['under'] = 'small sounds of what visibly moves, quiet'; m['leave'] = 'music and large effects'
    I3 = {'moments': M, 'meaning': {'silence': 'no music and no large effects; the small sounds of what is visibly moving still play, quietly (8 dB down)'},
          'fixes': fixes, 'from': 'v2 intent moments; music moments unchanged'}
    json.dump(I3, open(p('intent_v3.json'), 'w'), indent=1)
    # 4. write
    R = p('raw_v3'); os.makedirs(os.path.join(R, 'classes'), exist_ok=True); os.makedirs(os.path.join(R, 'parts'), exist_ok=True)
    sf.write(os.path.join(R, 'fx_big.wav'), big, SR, subtype='FLOAT'); sf.write(os.path.join(R, 'fx_small.wav'), small, SR, subtype='FLOAT')
    sf.write(os.path.join(R, 'fx.wav'), big + small, SR, subtype='FLOAT')
    for k, b in classes.items(): sf.write(os.path.join(R, 'classes', f'{k}.wav'), b, SR, subtype='FLOAT')
    for k, b in parts.items(): sf.write(os.path.join(R, 'parts', f'{k}.wav'), b, SR, subtype='FLOAT')
    for f in ('air.wav', 'music.wav', 'hits.json'): shutil.copy(os.path.join(SNAP, 'raw', f), os.path.join(R, f))       # air and music: v2's, unchanged
    tot = sum(c['energy'] for c in clips); by = {}
    for c in clips:
        o = 'hand' if c['origin'] == 'hand' else 'eye'; d = by.setdefault(o, {'clips': 0, 'energy': 0.0}); d['clips'] += 1; d['energy'] += c['energy']
    share = {o: {'clips': d['clips'], 'clip_share': round(d['clips'] / len(clips), 3), 'energy_share': round(d['energy'] / tot, 3)} for o, d in by.items()}
    rule_named = sum(1 for c in clips if c['origin'] == 'eye-rule')
    json.dump({'film': 'caminandes gran dillama', 'sr': SR, 'duration': DUR, 'effects_source': 'STAND-IN synthesis; v3: eye + naming model through fx.generic, hand clips only where the eye missed',
               'share': share, 'eye_rule_named_clips': rule_named, 'hand_kept_events': kept, 'hand_covered_by_eye': covered, 'clips': clips}, open(p('session_v3.json'), 'w'), indent=1)
    json.dump({'share': share, 'hand_kept': {k: W[k]['sound'] for k in kept}, 'hand_covered': {k: W[k]['sound'] for k in covered}, 'eye_items_sounded': len(used)},
              open(p('v3_origin.json'), 'w'), indent=1)
    print('clips', len(clips), share, 'rule-named', rule_named); print('hand kept', [(k, W[k]['sound'][:30]) for k in kept]); print('fixes', fixes)
if __name__ == '__main__': main()
