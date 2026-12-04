"""v2: layered events (every event has a part: feet, mouth, body, object; parts may overlap) and the eating, rebuilt on measured motion.
  python3 -m feel.layers  -> events.json and intent.json for v2, rebuilt from the v1 copies in v1keep/ (so it can be rerun), plus layers_report.json
The sounds for the eating and the added layers are in feel/fx.py (eat_* and layer_*), each with its own seeded generator, so that every other
clip keeps v1's random stream and stays sample-identical."""
import json, os
from .paths import p
V1 = p('v1keep')
PART = {'e05': 'feet', 'e06': 'mouth', 'e07': 'mouth', 'e08': 'feet', 'e09': 'body', 'e10': 'body', 'e11': 'body', 'e12': 'mouth', 'e13': 'object', 'e14': 'body',
        'e15': 'feet', 'e16': 'feet', 'e17': 'object', 'e18': 'body', 'e19': 'object', 'e20': 'mouth', 'e21': 'feet', 'e22': 'object', 'e23': 'body', 'e24': 'object',
        'e25': 'body', 'e26': 'body', 'e27': 'object', 'e28': 'object', 'e29': 'body', 'e30': 'object', 'e31': 'object', 'e32': 'body', 'e33': 'body', 'e34': 'feet',
        'e35': 'feet', 'e36': 'object', 'e37': 'object', 'e38': 'object'}
# every event added for v2, with the evidence. part_motion.json: head/feet = box-thirds detector spans; local = fixed part boxes; frames = watched sheets
ADDED = [
    {'id': 'e39', 't0': 12.1, 't1': 14.4, 'part': 'feet', 'sound': 'small foot shuffles: settling at the tuft, bracing on the tear', 'weight': 1, 'kind': 'run',
     'evidence': 'local feet box (x .30-.42, y .72-.86): 11.6 at 12.17, 15.4 at 12.33, 9.5 at 14.17 against ~1 while planted 12.9-14.0; frames 12.0-12.33 last steps, 14.0-14.33 hind legs shift'},
    {'id': 'e40', 't0': 22.75, 't1': 25.25, 'part': 'feet', 'sound': 'steps along the fence after the hop', 'weight': 1, 'kind': 'run',
     'evidence': 'feet active 19.08-25.21 (box thirds, over threshold), e08 ends 21.5 and the hop events are hits at 22.17/22.42; frames 22.75-25.75 stepping'},
    {'id': 'e41', 't0': 45.1, 't1': 45.5, 'part': 'mouth', 'sound': 'determined snort with the head shake', 'weight': 1, 'kind': 'run',
     'evidence': 'head local motion active 44.79-45.58; frames 45.1-45.4 mouth wide open, head down'},
    {'id': 'e42', 't0': 52.3, 't1': 53.6, 'part': 'feet', 'sound': 'gets up from the dust and walks off', 'weight': 1, 'kind': 'run',
     'evidence': 'feet active 52.29-53.46 (box thirds); frames 52.5-53.5 stands and walks; ends 1.07 s before the w2 hit e19'},
    {'id': 'e43', 't0': 81.6, 't1': 85.55, 'part': 'feet', 'sound': 'paws scrabble and push in the sand', 'weight': 1, 'kind': 'run',
     'evidence': 'feet active 81.63-82.08, 82.83-84.42, 84.96-85.54 (box thirds); frames 83.7-84.5 pushes up on its legs'},
    {'id': 'e44', 't0': 83.8, 't1': 85.85, 'part': 'mouth', 'sound': 'strained breath, then panting', 'weight': 1, 'kind': 'run',
     'evidence': 'head active 83.83-85.58 (box thirds, local 84.33-85.88); frames 84.3 head up, 85.5 grin; story: 85.5 panting grin; ends before the 85.9 silence'},
    {'id': 'e46', 't0': 104.75, 't1': 105.3, 'part': 'body', 'sound': 'dazed head wobble, ears flap', 'weight': 1, 'kind': 'run',
     'evidence': 'head 104.79-105.29 and feet 104.75-105.17 active (box thirds); frames 104.6-105.3 head lolls while sitting'},
    {'id': 'e47', 't0': 109.4, 't1': 110.35, 'part': 'mouth', 'sound': 'eager open mouth, quick breath in', 'weight': 1, 'kind': 'run',
     'evidence': 'brief: 109.4-110.3 the charred llama opens its mouth eagerly at the bush; frames 109.33 mouth open'},
    {'id': 'e48', 't0': 111.1, 't1': 111.4, 'part': 'body', 'sound': 'sits down hard, thump', 'weight': 1, 'kind': 'run',
     'evidence': 'feet active 110.46-111.13 (box thirds); frames 110.5-111.0 rears back, 111.13 sitting'},
    {'id': 'e49', 't0': 111.95, 't1': 112.7, 'part': 'mouth', 'sound': 'small sigh as it slumps', 'weight': 1, 'kind': 'run',
     'evidence': 'feet/box active 111.92-112.33 (box thirds), a slump; no visible mouth motion, so kept low (8 dB under the crumble)'},
]
REJECTED = [
    {'t': '18.5-21.5', 'part': 'mouth', 'why': 'still chewing not visible at this scale; head motion 18.58-19.33 is the walking bob (local head motion 0 after 19.0)'},
    {'t': '42.7-43.5', 'part': 'feet', 'why': 'box-thirds detector fired, but the fixed feet box reads 0.2-0.4 (planted) against 15 when stepping: the head bob moved the box'},
    {'t': '58.7-60.0', 'part': 'feet', 'why': 'walks off left, measured, but the intent makes 58.0-61.4 a silence-led moment (the mixer mutes effects there); planner decision'},
    {'t': '66.8-73.4', 'part': 'feet/head', 'why': 'lying defeated, frames still apart from blinks; detector noise on a small figure; music-led moment'},
    {'t': '28.8-30.7, 32.8-33.4', 'part': 'head', 'why': 'close stare in a silence-led moment (eyes only)'},
    {'t': '107.4-109.3', 'part': 'mouth', 'why': 'panting not seen: mouth closed in the frames while it wobbles (the head motion is the walk)'},
    {'t': '77-83', 'part': 'object', 'why': 'grass brushing: the crawl is under low tufts but no separate motion; the drag layer already carries grit'},
    {'t': '115.46-115.88', 'part': 'head', 'why': 'silence-led moment 114.6-116.0'},
]
EAT_FEEL = {12.0: ('grazing, content, nothing wrong yet', 'e06', ['e39']), 14.4: ('savouring the stalk, content, nothing wrong yet', 'e07', [])}
def main():
    ev = json.load(open(os.path.join(V1, 'events.json'))); I = json.load(open(os.path.join(V1, 'intent.json')))
    for e in ev:
        if e['kind'] != 'air': e['part'] = PART[e['id']]
    E = {e['id']: e for e in ev}
    E['e06']['sound'] = 'grazes: grass rustle on each tug, sniffs, a tear as the head lifts with a stalk'
    E['e07']['sound'] = 'chewing close up, one crunch per jaw cycle, swallow, head whips away'
    for a in ADDED: ev.append({k: v for k, v in a.items() if k != 'evidence'})
    ev.sort(key=lambda e: (e['t0'], e['id']))
    M = I['moments']
    for m in M:
        for t0, (feel, eid, more) in EAT_FEEL.items():
            if abs(m['t0'] - t0) < 1e-6: m.update({'feel': feel, 'lead': 'effects', 'under': '', 'leave': 'music'})
    for a in ADDED:
        m = next(m for m in M if m['t0'] <= a['t0'] < m['t1'])
        if m['lead'] == 'silence': raise SystemExit(f"{a['id']} falls in a silence moment {m['t0']}-{m['t1']}")
        if a['id'] not in m['owed']: m['owed'].append(a['id'])
    I['v2'] = 'eating rebuilt on measured motion; events layered by part (feel/layers.py)'
    json.dump(ev, open(p('events.json'), 'w'), indent=1); json.dump(I, open(p('intent.json'), 'w'), indent=1)
    json.dump({'added': ADDED, 'rejected': REJECTED}, open(p('layers_report.json'), 'w'), indent=1)
    print(len(ADDED), 'events added;', len(REJECTED), 'candidates rejected')
if __name__ == '__main__': main()
