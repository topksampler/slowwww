"""The heart: one DeepSeek call turns story + events into one INTENT per moment. Then the rules are enforced in code.
  python3 -m feel.intent  -> intent.json (+ intent_raw.json, intent_fixes.txt)"""
import json, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from director.llm import ask
from .paths import DUR, p, FILM
STORY = ("A llama wanders a dry Patagonian plain, sees a tasty bush behind an electric fence, gets shocked again and again, finally gets launched "
         "into the night sky, crashes down charred on the bush side, bites the bush and it bursts into flame. 0 to 1.9 s and 74.9 to 76.9 s are black. "
         "28 to 33.7 close up staring, eyes narrow near 30. 33.75 to 36.7 the bush shown as desirable (a feeling moment). 51 to 52.4 sits dazed. "
         "66 to 74.9 lies defeated, blinks, eyes widen near 72 (idea forming). 84 pushes up, 85.5 panting grin. 85.9 to 87.3 close up: tail fur rises toward the wire (tension). "
         "88.4 to 92.2 seen from space, the Earth, a glare. 97.6 to 99.3 dark sky. 99.3 to 101.4 night fence, calm. 102 to 102.5 night turns to day. 111 to 114.6 llama sits dejected. 116.5 flinches.")
SYSTEM = """You are the sound director of a short animated comedy. You decide, moment by moment, ONE intent that every department (effects, air, music) obeys.
Return JSON {"moments": [...], "waived": [{"id": event id, "reason": text}]}.
Each moment: {"t0": s, "t1": s, "feel": a few plain words (plain or silence are valid feels, choose them deliberately), "lead": "effects"|"music"|"air"|"silence",
"under": what may sit quietly under the lead in a few words, or "" for nothing, "owed": [event ids this moment must pay], "leave": what must be left out, "turn": true|false}.
Rules: moments cover 0 to %.2f with no gaps and no overlaps, in order; exactly one lead each; every event id is either owed in exactly one moment (the one containing its time) or waived with a written reason;
at most 3 moments in the whole film may have lead "music"; exactly one or two moments are marked turn (the story's turning point). Effects come from what is seen and lead whenever something is hit or shocked.
Music is small and under; it never plays over a big shock, launch, crash or flame (out, or one held note at most). Silence is a tool: near silence before a big hit makes it land. Comedy timing matters.""" % DUR
def brief(events):
    ev = [{k: e[k] for k in ('id', 't0', 't1', 'source', 'sound', 'weight', 'kind')} for e in events]
    return "STORY: " + STORY + "\nEVENTS (seconds, snapped to picture):\n" + json.dumps(ev) + "\nWrite the moments. Aim for 15 to 30 moments."
# The plan's expectations, used to check and, when the model disagrees badly, to override.
def expectations(events):
    E = {e['id']: e for e in events}; h = lambda i: E[i]['t0']
    X = [((h('e17') - .1, h('e18') + .2), 'effects', 'first shock'), ((h('e22') - .1, h('e23') + .3), 'effects', 'second shock'), ((h('e24') - .1, h('e25') + .2), 'effects', 'third shock'),
         ((85.9, h('e27') - .05), 'silence', 'tail fur rises, held breath'), ((h('e27') - .05, 88.4), 'effects', 'enormous shock, white-out'), ((88.4, 92.2), 'silence', 'space: the joke is the silence'),
         ((92.2, h('e29') - .1), 'effects', 'continuous huge arcing'), ((h('e29') - .1, 97.6), 'effects', 'launch'), ((97.6, h('e32') - .1), 'silence', 'dark sky, wait for it'),
         ((h('e32') - .1, 102.0), 'effects', 'crash'), ((h('e36') - .1, 111.0), 'effects', 'bush bursts into flame')]
    # music-led moments the plan expects (arrival, desire, defeat); applied only if the model left one out
    MUS = [((1.9, 12.0), 'arrival, light and bouncy', 'hoof steps, light wind'), ((33.75, 39.6), 'desire for the bush, warm and slow', 'light wind'), ((66.0, 74.9), 'defeat, one solo instrument, falling', 'light wind')]
    return X, MUS
MUSIC_OK = [(1.9, 12.5), (33.0, 40.0), (65.6, 75.0)]
def at(M, t): return next((m for m in M if m['t0'] <= t < m['t1']), M[-1])
def carve(M, a, b, m_new):
    new = []
    for m in M:
        if m['t1'] <= a or m['t0'] >= b: new.append(m); continue
        if m['t0'] < a: new.append({**m, 't1': a, 'turn': False})
        if m['t1'] > b: new.append({**m, 't0': b, 'turn': False})
    new.append({**m_new, 't0': a, 't1': b, 'locked': True}); return sorted(new, key=lambda m: m['t0'])
def enforce(M, waived, events):
    fix = []
    M = sorted([dict(m) for m in M], key=lambda m: float(m['t0']))
    for m in M:
        m['t0'] = float(m['t0']); m['t1'] = float(m['t1']); m.setdefault('under', ''); m.setdefault('leave', ''); m['owed'] = list(m.get('owed') or []); m['turn'] = bool(m.get('turn'))
        if m['lead'] not in ('effects', 'music', 'air', 'silence'): fix.append(f"bad lead {m['lead']} at {m['t0']} -> air"); m['lead'] = 'air'
    if M[0]['t0'] != 0: fix.append(f"first moment started at {M[0]['t0']}, set 0"); M[0]['t0'] = 0.0
    for a, b in zip(M, M[1:]):
        if abs(a['t1'] - b['t0']) > 1e-6: fix.append(f"gap/overlap {a['t1']}..{b['t0']}, joined"); a['t1'] = b['t0']
    if M[-1]['t1'] != DUR: fix.append(f"last moment ended at {M[-1]['t1']}, set {DUR}"); M[-1]['t1'] = DUR
    M = [m for m in M if m['t1'] - m['t0'] > 1e-6]
    X, MUS = expectations(events)
    for (a, b), lead, feel in X:
        mids = [m for m in M if m['t0'] < b - 0.15 and m['t1'] > a + 0.15]
        if mids and all(m['lead'] == lead for m in mids): continue
        bad = [f"{m['t0']:.2f}-{m['t1']:.2f} {m['lead']}" for m in mids if m['lead'] != lead]
        turn = any(m['turn'] for m in mids if m['t0'] >= a - .2 and m['t1'] <= b + .2) or any(m['turn'] and m['t0'] <= a < m['t1'] for m in mids)
        M = carve(M, a, b, {'feel': feel, 'lead': lead, 'under': '', 'owed': [], 'leave': 'music' if lead != 'silence' else 'music and effects', 'turn': turn})
        fix.append(f"override {a:.2f}-{b:.2f} -> {lead}: model had {', '.join(bad)}")
    nm = sum(m['lead'] == 'music' for m in M)
    for (a, b), feel, under in MUS:
        if any(m['lead'] == 'music' and m['t0'] < b and m['t1'] > a for m in M): continue
        if nm >= 3: break
        had = [f"{m['t0']:.2f}-{m['t1']:.2f} {m['lead']}" for m in M if m['t0'] < b - .15 and m['t1'] > a + .15]
        M = carve(M, a, b, {'feel': feel, 'lead': 'music', 'under': under, 'owed': [], 'leave': 'big effects', 'turn': False}); nm += 1
        fix.append(f"music-led moment expected by the plan at {a}-{b} was missing (model had {', '.join(had)}); set music")
    # a hit owed inside a silence-led moment gets its own short effects moment, so the silence can be kept around it
    for e in events:
        if e['kind'] != 'hit': continue
        m = at(M, e['t0'])
        if m['lead'] == 'silence' and not m.get('locked'):
            a, b = max(m['t0'], e['t0'] - .05), min(m['t1'], e['t0'] + .6)
            M = carve(M, a, b, {'feel': e['sound'], 'lead': 'effects', 'under': '', 'owed': [], 'leave': 'music', 'turn': False}); fix.append(f"hit {e['id']} at {e['t0']} sat in silence moment {m['t0']}-{m['t1']}; gave it its own effects moment {a:.2f}-{b:.2f}")
    # merge slivers under 0.3 s (0.5 s for silence) that are not locked
    changed = True
    while changed:
        changed = False
        for i, m in enumerate(M):
            if m['t1'] - m['t0'] < (0.5 if m['lead'] == 'silence' else 0.3) and not m.get('locked') and len(M) > 1:
                nb = [j for j in (i - 1, i + 1) if 0 <= j < len(M)]; same = [j for j in nb if M[j]['lead'] == m['lead']]
                j = (same or [j for j in nb if M[j]['lead'] != 'silence'] or nb)[0]
                M[j]['t0'] = min(M[j]['t0'], m['t0']); M[j]['t1'] = max(M[j]['t1'], m['t1']); fix.append(f"sliver {m['t0']:.2f}-{m['t1']:.2f} {m['lead']} merged into {M[j]['lead']}")
                del M[i]; changed = True; break
    for m in M:
        if m['lead'] == 'music' and not any(m['t0'] >= lo - 0.5 and m['t1'] <= hi + 0.5 for lo, hi in MUSIC_OK):
            fix.append(f"music lead at {m['t0']}-{m['t1']} outside allowed windows -> air"); m['lead'] = 'air'
    mus = [m for m in M if m['lead'] == 'music']
    if len(mus) > 3:
        for m in sorted(mus, key=lambda m: m['t1'] - m['t0'])[:len(mus) - 3]: fix.append(f"too many music leads, {m['t0']} -> air"); m['lead'] = 'air'
    waived_ids = {w['id'] for w in waived}
    for m in M: m['owed'] = []; m.pop('locked', None)
    for e in events:
        if e['id'] not in waived_ids: at(M, e['t0'])['owed'].append(e['id'])
    T = [m for m in M if m['turn']]
    if not T: m = at(M, 87.5); m['turn'] = True; fix.append(f"no turn marked; set turn at {m['t0']:.2f}")
    elif len(T) > 2:
        for m in T[2:]: m['turn'] = False
        fix.append(f"{len(T)} turns marked; kept first two")
    for m in M:
        m['t0'] = round(m['t0'], 3); m['t1'] = round(m['t1'], 3)
        if m['lead'] == 'silence': m['under'] = ''
    return M, fix
def main():
    events = json.load(open(p('events.json')))
    if os.path.exists(p('intent_raw.json')) and '--again' not in sys.argv: raw = json.load(open(p('intent_raw.json')))   # one call; re-enforce from the saved answer
    else:
        raw = ask(SYSTEM, brief(events), temperature=0.4, log=os.path.join(FILM, 'costs.jsonl'), what='feel intent')
        json.dump(raw, open(p('intent_raw.json'), 'w'), indent=1)
    waived = raw.get('waived') or []
    ids = {e['id'] for e in events}; owed_raw = {i for m in raw['moments'] for i in m.get('owed') or []}; wv = {w['id'] for w in waived}
    missing = sorted(ids - owed_raw - wv)
    M, fix = enforce(raw['moments'], waived, events)
    if missing: fix.append('model neither owed nor waived: ' + ', '.join(missing) + ' (now owed by time)')
    json.dump({'moments': M, 'waived': waived, 'fixes': fix}, open(p('intent.json'), 'w'), indent=1)
    open(p('intent_fixes.txt'), 'w').write('\n'.join(fix) + '\n')
    for m in M: print(f"{m['t0']:7.2f} {m['t1']:7.2f} {m['lead']:8s} {'TURN ' if m['turn'] else ''}{m['feel'][:40]:40s} under: {m['under'][:30]}")
    print('waived:', waived); print('fixes:'); [print(' ', f) for f in fix]
if __name__ == '__main__': main()
