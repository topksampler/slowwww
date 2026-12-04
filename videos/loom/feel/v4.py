"""v4: the v3 pipeline with a pluggable namer (names.json = any namer joined to the eye in use, feel/names.py join) and the re-run eye (eye_v4.json).
  python3 -m feel.v4  -> raw_v4f/{fx_big,fx_small,fx,air,music}.wav, raw_v4f/classes/*.wav, raw_v4f/parts/*.wav, intent_v4.json, session_v4.json, v4_origin.json
What changed from v3, all generic (no times in this file):
  - a span or hit the namer called none makes no sound (its veto over the eye's box mistakes; listed in vetoed.json); an item no namer saw
    ('unnamed', new spans of the re-run eye) makes no sound either and is listed; 'unknown' (the namer answered, no class) is named by rule as in v3.
  - an item the namer was not confident about keeps its class and plays 4 dB lower.
  - a hit named chew or steps is not a hit: it is folded into the neighbouring span of its class (an extra beat), or, with none within 1 s,
    becomes a one-beat span of its own (a small sound, never a big one).
  - space shots (shots where at least half of the namer's descriptions say space, earth or moon): a flame plays as a very quiet distant burn and
    a thud does not play; the intent there is near silence (the moment is silence-led, so the console mutes any other big sound there).
  - hand clips (v2) only where the eye has no sound within 0.25 s of the hand event.
Silence-led, as v3: no music and no large effects; the small sounds of what visibly moves still play, quietly (8 dB down in the console)."""
import json, os, pickle, shutil, numpy as np, soundfile as sf
from . import fx as F
from .paths import DUR, p
from .v3 import v2_puts, SNAP
SR = F.SR; N = F.N
RAW_DIR = os.environ.get('V4_RAW', 'raw_v4f')   # a fresh folder: stems are never mixed with an earlier run's files
TAG = os.environ.get('V4_TAG', 'v4')             # v5: output names intent_<TAG>.json, session_<TAG>.json, <TAG>_origin.json (v4 by default, as before)
UNSURE_DB = -4.0; DISTANT_BURN_DB = -22.0; HAND_GAP = 0.25; FOLD_S = 1.0; SPACE_WORDS = ('space', 'earth', 'moon')
def space_shots(E, NM, NQ_old):
    """shots where at least half of the namer's descriptions (of its items in that shot, on the eye it was shown) place it in space."""
    out = []
    for sh in E['shots']:
        seen = [v.get('seen') or '' for v in NQ_old if v['shot'] == sh['shot']]
        if seen and sum(any(w in s.lower() for w in SPACE_WORDS) for s in seen) >= .5 * len(seen): out.append(sh)
    return out
def main():
    E = json.load(open(p('eye_v4.json'))); NMF = json.load(open(p('names.json'))); NM = NMF['items']
    HE = json.load(open(os.path.join(SNAP, 'events.json'))); I2 = json.load(open(os.path.join(SNAP, 'intent.json')))
    # the namer's own items, on the eye it was shown, for the space test
    src = json.load(open(p(NMF.get('namer_eye', 'eye_v3.json')))); raw = json.load(open(p(NMF['namer_file'])))['items']
    old = [dict(raw[s['id']], shot=s['shot']) for s in src['spans'] if s['id'] in raw] + [dict(raw[f'h{i:02d}'], shot=h['shot']) for i, h in enumerate(src['hits']) if f'h{i:02d}' in raw]
    SPACE = space_shots(E, NM, old); in_space = lambda t: any(s['t0'] <= t < s['t1'] for s in SPACE)
    shot_scale = {s['shot']: s.get('scale', 'wide') for s in E['shots']}
    big, small = np.zeros((N, 2), np.float32), np.zeros((N, 2), np.float32); classes, parts = {}, {}; clips = []
    def put(bus, y, t):
        i = int(round(t * SR)); j = min(N, i + len(y))
        if i < N and j > max(i, 0): bus[max(i, 0):j] += y[max(0, -i):j - i]
    def add(y2, t, kind, cls, part):
        # class stems: a hit's sounds go to their own layer, hit_<class> (the judge measures a hit's onset there); small sounds carry __small so the
        # console gives the stem the same fader its sounds went through
        for d, k in ((classes, cls + ('' if kind == 'big' else '__small')), (parts, part if kind == 'big' else part + '__small')):
            b = d.setdefault(k, np.zeros((N, 2), np.float32)); put(b, y2, t)
    # 1. items: spans and hits with their names; hits named chew/steps fold into spans
    spans = [dict(s, item='span', key=s['id']) for s in E['spans']]
    hits = [dict(h, item='hit', key=f'h{i:02d}', t0=h['t'], t1=h['t']) for i, h in enumerate(E['hits'])]
    cls_of = lambda k: NM.get(k, {}).get('class', 'unnamed'); conf_of = lambda k: bool(NM.get(k, {}).get('confident', False))
    folds = []; keep_hits = []
    for h in hits:
        c = cls_of(h['key'])
        if c not in ('chew', 'steps'): keep_hits.append(h); continue
        cand = [(max(0.0, s['t0'] - h['t'], h['t'] - s['t1']), s) for s in spans if cls_of(s['key']) == c and s['shot'] == h['shot']]
        cand = [x for x in cand if x[0] <= FOLD_S]
        if cand:
            d, s = min(cand, key=lambda x: x[0]); s['onsets'] = sorted(set(s.get('onsets', [])) | {h['t']})
            s['t0'], s['t1'] = min(s['t0'], h['t'] - .05), max(s['t1'], h['t'] + .05); folds.append(f"{h['key']} {c} at {h['t']:.2f} -> beat in span {s['key']}")
        else:
            spans.append({'item': 'span', 'key': h['key'] + 'f', 'id': h['key'] + 'f', 'shot': h['shot'], 'part': 'mouth' if c == 'chew' else 'feet', 't0': h['t'] - .05, 't1': h['t'] + .25,
                          'cycles': [h['t']], 'onsets': [], 'scale': shot_scale.get(h['shot'], 'wide'), 'strength': h['strength'], 'cyclic': False, 'rate_hz': 0, '_cls': c, '_conf': conf_of(h['key'])})
            folds.append(f"{h['key']} {c} at {h['t']:.2f} -> one-beat {c} span of its own (no {c} span within {FOLD_S} s)")
    items = spans + keep_hits
    pend = []; used = []; eye_iv = []; silent = []
    for it in items:
        k = it['key']; c = it.get('_cls') or cls_of(k); conf = it.get('_conf', conf_of(k)); origin = 'eye'
        if c == 'unknown':
            if it['item'] == 'hit' and it['kind'] == 'flash': c = 'shock'
            elif it['item'] == 'span' and it['part'] == 'mouth' and it['cyclic'] and 1.5 <= it['rate_hz'] <= 4: c = 'chew'
            elif it['item'] == 'span' and it['part'] == 'feet' and it['cyclic']: c = 'steps'
            else: c = None
            origin = 'eye-rule'
        if c in (None, 'none', 'unnamed'): silent.append((k, c)); continue
        ev = {x: it[x] for x in ('t0', 't1', 'cycles', 'onsets', 'scale', 'strength') if x in it}
        if it['item'] == 'hit': ev = {'t': it['t'], 'strength': it['strength'], 'scale': 'wide'}
        tt = it['t0']; space = in_space(tt); note = ''
        if space and c == 'thud': silent.append((k, 'thud (space: no thuds)')); continue
        if space and c == 'flame':
            # a very quiet distant burn: the flame's body, low-passed, far under its usual level, as a small sound
            with F.own_rng(f'v4:{k}:burn'):
                d_ = max(1.0, it['t1'] - it['t0'] + .6); y = F._b('flame_body', d_, lambda: F.flame(d_)); src_ = F._SRC[0]
                y = F.filt(y, 'lp', 1200, 2); y = F.at_lufs(y, F.GLOUD['flame'] + DISTANT_BURN_DB)
            out = [(tt, y, 0.0, 'small')]; c = 'flame_distant'; note = 'space shot: distant burn'; F.LAST_INFO[:] = [src_]
        else:
            out = F.generic(c, ev, f"v4:{k}:{c}")
        g = 1.0 if conf else 10 ** (UNSURE_DB / 20)
        part = it.get('part', 'object')
        info = list(F.LAST_INFO) if len(F.LAST_INFO) == len(out) else [('synth', c)] * len(out)
        for (t, y, pn, kind), (src, unit) in zip(out, info):
            meta = {'origin': origin, 'eye': k, 'class': c, 'confident': conf, 'kind': kind, 'part': part, 'scale': ev.get('scale'), 'stand_in': src == 'synth'}
            if TAG != 'v4': meta['source'] = src; meta['unit'] = unit
            if note: meta['note'] = note
            pend.append((t, F.pan2(y * g, pn), meta))
        if out: used.append(k); eye_iv.append((it['t0'] - .05, max(it['t1'], it['t0'] + .3)))
    eye_t = np.array(sorted(t for t, _, _ in pend))
    # 2. hand events: kept (with their v2 clips) only where the eye has no sound within 0.25 s of the event
    puts = v2_puts(); kept = []; covered = []
    for e in HE:
        if e['kind'] == 'air': continue
        a, b = e['t0'] - HAND_GAP, e['t1'] + HAND_GAP; near = bool(len(eye_t)) and bool(((eye_t >= a) & (eye_t <= b)).any())
        if not near:
            for x, y in eye_iv:
                if x < b and y > a: near = True; break
        (covered if near else kept).append(e['id'])
    W = {e['id']: e for e in HE}
    for eid, i, y in puts:
        if eid not in kept: continue
        kind = 'big' if W[eid]['weight'] >= 2 else 'small'
        pend.append((i / SR, y, {'origin': 'hand', 'event': eid, 'class': 'hand', 'sound': W[eid]['sound'], 'kind': kind, 'part': W[eid].get('part', 'object'), 'stand_in': True, **({'source': 'synth', 'unit': 'v2 hand clip'} if TAG != 'v4' else {})}))
    # choke, as v3: a big sound still ringing when the next big sound starts drops 9 dB over 20 ms
    pend.sort(key=lambda x: x[0]); bt = [t for t, _, m in pend if m['kind'] == 'big']
    for t, y2, m in pend:
        if m['kind'] == 'big':
            nxt = [u for u in bt if t + .03 < u < t + len(y2) / SR]
            if nxt:
                y2 = y2.copy(); j = int((nxt[0] - t) * SR); r = int(.02 * SR); g = np.ones(len(y2), np.float32)
                g[j:j + r] = np.linspace(1, 10 ** (-9 / 20), len(g[j:j + r])); g[j + r:] = 10 ** (-9 / 20); y2 = y2 * g[:, None]
        layer = ('hit_' + ('flame' if m['class'] == 'flame_distant' else m['class'])) if str(m.get('eye', '')).startswith('h') and not str(m.get('eye', '')).endswith('f') else m['class']
        put(big if m['kind'] == 'big' else small, y2, t); add(y2, t, m['kind'], layer, m['part'])
        clips.append({**m, 't0': round(t, 3), 't1': round(t + len(y2) / SR, 3), 'energy': float((y2.astype(np.float64) ** 2).sum())})
    # 3. intent: v2's moments; a confident strong big-class eye hit inside a silence-led moment gets its own short effects moment (not in space)
    M = [dict(m) for m in I2['moments']]; fixes = []
    strong_big = [(h['t'], h['key']) for h in keep_hits if h['strong'] and cls_of(h['key']) in F.BIG and conf_of(h['key']) and not in_space(h['t'])]
    for t, hid in strong_big:
        m = next((m for m in M if m['t0'] <= t < m['t1']), None)
        if m and m['lead'] == 'silence':
            a, b = max(m['t0'], t - .05), min(m['t1'], t + .6); new = []
            for x in M:
                if x['t1'] <= a or x['t0'] >= b: new.append(x); continue
                if x['t0'] < a: new.append({**x, 't1': a})
                if x['t1'] > b: new.append({**x, 't0': b})
            new.append({'t0': round(a, 3), 't1': round(b, 3), 'feel': f'eye hit {hid}', 'lead': 'effects', 'under': '', 'leave': 'music', 'turn': False, 'owed': []})
            M = sorted(new, key=lambda x: x['t0']); fixes.append(f'strong {cls_of(hid)} hit {hid} at {t:.2f} sat in silence-led {m["t0"]}-{m["t1"]}: own effects moment {a:.2f}-{b:.2f}')
    t0_of = {it['key']: it['t0'] for it in items}
    for m in M:
        m['owed'] = [k for k in used if m['t0'] <= t0_of[k] < m['t1']] + [k for k in kept if m['t0'] <= W[k]['t0'] < m['t1']]
        if m['lead'] == 'silence': m['under'] = 'small sounds of what visibly moves, quiet'; m['leave'] = 'music and large effects'
    json.dump({'moments': M, 'meaning': {'silence': 'no music and no large effects; the small sounds of what is visibly moving still play, quietly (8 dB down)'},
               'space_shots': [[s['t0'], s['t1']] for s in SPACE], 'fixes': fixes, 'from': 'v2 intent moments; music moments unchanged'}, open(p(f'intent_{TAG}.json'), 'w'), indent=1)
    # 4. write
    R = p(RAW_DIR); os.makedirs(os.path.join(R, 'classes'), exist_ok=True); os.makedirs(os.path.join(R, 'parts'), exist_ok=True)
    for f, x in (('fx_big', big), ('fx_small', small), ('fx', big + small)): sf.write(os.path.join(R, f + '.wav'), x, SR, subtype='FLOAT')
    for k, b in classes.items(): sf.write(os.path.join(R, 'classes', f'{k}.wav'), b, SR, subtype='FLOAT')
    for k, b in parts.items(): sf.write(os.path.join(R, 'parts', f'{k}.wav'), b, SR, subtype='FLOAT')
    for f in ('air.wav', 'music.wav', 'hits.json'): shutil.copy(os.path.join(SNAP, 'raw', f), os.path.join(R, f))       # air and music: v2's, unchanged
    tot = sum(c['energy'] for c in clips); by = {}
    for c in clips:
        o = 'hand' if c['origin'] == 'hand' else 'eye'; d = by.setdefault(o, {'clips': 0, 'energy': 0.0}); d['clips'] += 1; d['energy'] += c['energy']
    share = {o: {'clips': d['clips'], 'clip_share': round(d['clips'] / len(clips), 3), 'energy_share': round(d['energy'] / tot, 3)} for o, d in by.items()}
    hand_list = {k: {'t0': W[k]['t0'], 't1': W[k]['t1'], 'sound': W[k]['sound']} for k in kept}
    json.dump({'film': 'caminandes gran dillama', 'sr': SR, 'duration': DUR, 'namer': NMF.get('model'), 'eye': 'eye_v4.json',
               'effects_source': 'STAND-IN synthesis; v4: re-run eye + pluggable namer (names.json) through fx.generic; hand clips only where the eye has no sound within 0.25 s',
               'share': share, 'eye_rule_named_clips': sum(1 for c in clips if c['origin'] == 'eye-rule'), 'hand_kept_events': hand_list, 'hand_covered_by_eye': covered,
               'folded_hits': folds, 'silent_items': [{'id': k, 'why': c} for k, c in silent], 'space_shots': [[s['t0'], s['t1']] for s in SPACE], 'clips': clips},
              open(p(f'session_{TAG}.json'), 'w'), indent=1)
    json.dump({'share': share, 'hand_kept': hand_list, 'hand_covered': {k: W[k]['sound'] for k in covered}, 'eye_items_sounded': len(used), 'folded_hits': folds},
              open(p(f'{TAG}_origin.json'), 'w'), indent=1)
    print('clips', len(clips), share); print('hand kept', [(k, W[k]['t0'], W[k]['sound'][:30]) for k in kept]); print('folds', folds); print('fixes', fixes)
    print('space shots', [[s['t0'], s['t1']] for s in SPACE]); print('silent', silent)
if __name__ == '__main__': main()
