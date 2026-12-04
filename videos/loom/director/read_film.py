"""The director's reading of a film scene. Here there is no narrator to stay out of the way of: the picture and the few lines of dialogue
say what is felt, and the music may lead. In: shots.json (measured), seen.json (what a vision model saw in each shot), words (dialogue as spoken).
Out: arc.json, reading.json, timeline.json in the same shape the composer already reads.

  python3 -m director.read_film FILM_DIR "one line about the film"
A turning point can only sit on something measured: a cut, a moment of peak movement inside a shot, or a spoken word."""
import sys, os, json, re
from .llm import ask
from .read import EMOTIONS, FUNCTIONS, HITS, TEXTURES, norm
ARC = """You are the music director scoring one scene of a film for full orchestra. You get the shot list: what a viewer sees in each beat, how much moves, and any dialogue.
Decide the emotional shape of the whole scene before anyone plays a note.
Answer with JSON only:
{"logline": "one sentence: what the viewer goes through emotionally, start to end",
 "themes": [{"id": "short_snake_case", "stands_for": "the character, bond or force this melody belongs to", "character": "how it should feel in a few words",
   "contour": "rising|falling|arch|valley|circling", "instrument": "one of: solo cello, piano, solo violin, horn, flute, oboe, clarinet, harp", "first_beat": "beat id where it is first heard"}],
 "chapters": [{"id": "c1", "from_beat": "beat id", "feeling": "the one feeling of this stretch", "energy": 0.0-1.0, "key_relation": "home|bright|dark|far|return"}],
 "peak_beat": "the beat id of the single biggest moment", "quietest_beat": "the beat id that should be nearly bare"}
Rules: 2 to 4 themes. 3 to 6 chapters that cover the scene in order. The peak is earned once. Energy must rise and fall."""
BEATS = f"""You are the music director scoring one scene of a film for full orchestra. There is no narrator: where nobody speaks, the music carries the feeling.
You get the arc you decided and a run of beats. Each beat lists what is seen, how much moves (0 still .. 10 frantic), how bright it is, any dialogue, and its ANCHORS: the only moments a turning point may sit on.
For EACH beat, in order, answer with JSON only: {{"beats": [ ... ]}}. Each object:
{{"id": "the beat id",
 "emotion": one of {list(EMOTIONS)},
 "toward": one of the same list (where the feeling is heading by the end of the beat),
 "valence": -1.0..1.0, "arousal": 0.0..1.0, "tension": 0.0..1.0,
 "function": one of {FUNCTIONS},
 "feel": "one plain sentence: what the viewer feels and why, from what is seen and said",
 "hits": [{{"anchor": "an anchor id listed for this beat, copied exactly", "kind": one of {HITS}, "strength": 0.0..1.0, "why": "few words"}}],
 "music": {{"theme": "a theme id from the arc, or none", "use": "state|hint|develop|twist|absent", "texture": one of {TEXTURES},
   "dynamic": "pp|p|mp|mf|f|ff", "motion": "still|pulse|flowing|driving", "harmony": "stable|open|clouded|suspended|resolving|bright", "note": "one sentence for the composer"}}}}
Kinds of turning point: drop = the floor falls away and the music stops; sting = one sharp accent; lift = a swell arriving on that moment; land = the harmony comes home there; hush = the music fades out just before it.
Rules: at most 1 hit per beat and most beats have none; a hit is where the feeling turns, never decoration. Under dialogue keep the texture light (solo or chamber, p or mp). Silence is a real choice, used rarely. full and ff are for the peak only. Feeling follows what is seen: do not make a calm shot dramatic."""
def beats_of(shots, min_len=3.0, max_len=16.0):
    B = []
    for s in shots:
        if B and (s['end'] - s['start'] < min_len or B[-1]['end'] - B[-1]['start'] < min_len) and s['end'] - B[-1]['start'] <= max_len: B[-1]['end'] = s['end']; B[-1]['shots'].append(s)
        else: B.append({'start': s['start'], 'end': s['end'], 'shots': [s]})
    for i, b in enumerate(B): b['id'] = f'b{i:02d}'
    return B
def read(d, about, chunk=14):
    S = json.load(open(os.path.join(d, 'shots.json'))); seen = {int(k): v for k, v in json.load(open(os.path.join(d, 'seen.json'))).items()}; log = os.path.join(d, 'costs.jsonl')
    words = json.load(open(os.path.join(d, 'words.json'))) if os.path.exists(os.path.join(d, 'words.json')) else []     # [[t0, t1, word], ...]
    B = beats_of(S['shots']); mx = max(s['motion'] for s in S['shots']) or 1; lines = {}
    for b in B:
        b['words'] = [w for w in words if b['start'] <= w[0] < b['end']]; b['anchors'] = {'cut': b['start']}
        for s in b['shots'][1:]: b['anchors'][f"cut{len([k for k in b['anchors'] if k.startswith('cut')])}"] = s['start']
        for s in b['shots']:
            for p in s['peaks']: b['anchors'][f"move{len([k for k in b['anchors'] if k.startswith('move')]) + 1}"] = p
        said = ' '.join(w[2] for w in b['words']); b['said'] = said
        for i, w in enumerate(b['words']):
            if re.search(r'[.?!]$', w[2]) or i == len(b['words']) - 1: b['anchors'][f"word:{norm(w[2])[0] if norm(w[2]) else i}"] = w[0]
        see = ' / '.join(re.sub(r'\s+', ' ', seen.get(s['n'], '')).strip() for s in b['shots'])
        mot = round(10 * sum(s['motion'] * (s['end'] - s['start']) for s in b['shots']) / sum(s['end'] - s['start'] for s in b['shots']) / mx)
        lines[b['id']] = (f"[{b['id']}] {b['start']:.1f}-{b['end']:.1f}s, movement {mot}/10, light {b['shots'][0]['light']:.1f}\n  SEEN: {see}\n  SAID: {said or '(nobody speaks)'}\n  ANCHORS: " +
                          ', '.join(f"{k} ({v - b['start']:.1f}s in)" for k, v in b['anchors'].items()))
    arcf = os.path.join(d, 'arc.json')
    if os.path.exists(arcf): arc = json.load(open(arcf))
    else: arc = ask(ARC, f"THE FILM: {about}\n\nSHOT LIST\n" + '\n'.join(lines.values()), log=log, what='film arc'); json.dump(arc, open(arcf, 'w'), indent=1)
    ch = sorted(arc.get('chapters', []), key=lambda c: c.get('from_beat', '')); done = {}
    for i in range(0, len(B), chunk):
        part = B[i:i + chunk]; r = ask(BEATS, f"THE FILM: {about}\nARC\n{json.dumps(arc)}\n\nBEATS\n" + '\n'.join(lines[b['id']] for b in part), log=log, what=f'film beats {i}')
        for b, o in zip(part, r['beats']):
            o['id'] = b['id']; o['text'] = b['said']; o['chapter'] = ([c['id'] for c in ch if c.get('from_beat', '') <= b['id']] or [ch[0]['id'] if ch else 'c1'])[-1]
            if o.get('emotion') not in EMOTIONS: o['dropped'] = [('emotion', o.get('emotion'))]; o['emotion'] = 'focus'
            if o.get('toward') not in EMOTIONS: o['toward'] = o['emotion']
            for k, df in (('valence', 0), ('arousal', .4), ('tension', .3)):
                try: o[k] = max(-1 if k == 'valence' else 0, min(1, float(o.get(k))))
                except Exception: o[k] = df
            keep = []
            for h in o.get('hits') or []:
                if h.get('anchor') in b['anchors'] and h.get('kind') in HITS: h['t'] = b['anchors'][h['anchor']]; h['quote'] = f"{h['anchor']} at {h['t']:.1f}s"; keep.append(h)
                else: o.setdefault('dropped', []).append(('hit', h.get('anchor')))
            o['hits'] = keep[:1]; m = o.setdefault('music', {})
            if m.get('theme') not in [t['id'] for t in arc['themes']]: m['theme'] = None
            if m.get('texture') not in TEXTURES: m['texture'] = 'chamber'
            if m.get('dynamic') not in ['pp', 'p', 'mp', 'mf', 'f', 'ff']: m['dynamic'] = 'mp'
            o['effects'] = []; o['voice'] = {}; o['seen'] = lines[b['id']].split('\n')[1].strip(); done[b['id']] = o
        print('read', i, len(part), flush=True)
    json.dump(done, open(os.path.join(d, 'reading.json'), 'w'), indent=1)
    tl = {'duration': S['duration'], 'beats': [{'id': b['id'], 'start': b['start'], 'end': b['end'], 'words': b['words']} for b in B]}; json.dump(tl, open(os.path.join(d, 'timeline.json'), 'w'), indent=1)
    return arc, done
if __name__ == '__main__':
    arc, R = read(sys.argv[1], sys.argv[2]); print(json.dumps(arc, indent=1)[:1800])
    for k, o in R.items(): print(f"{k} {o['emotion']:12s}>{o['toward']:12s} v{o['valence']:+.1f} a{o['arousal']:.1f} t{o['tension']:.1f} {o['music']['texture']:8s} {o['music']['dynamic']:3s} {str(o['music'].get('motion')):8s} {str(o['music']['theme']):16s} {[(h['anchor'], h['kind']) for h in o['hits']]} {o.get('dropped', '')}")
