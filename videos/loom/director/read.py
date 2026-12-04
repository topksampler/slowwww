"""The director's reading. Script in, emotional score out. No sound is made here.

  python3 -m director.read EPISODE_DIR OUT_DIR [chapter ...]
Two passes: the whole episode (arc, themes), then each chapter beat by beat (emotion, turning points, how to say it, what the orchestra does).
Labels come from fixed palettes so the departments can turn them into numbers without guessing."""
import sys, os, json, re
from .llm import ask
EMOTIONS = {  # name: (valence -1..1, arousal 0..1). The model may bend these per beat; this is the default.
 'curiosity': (.3, .5), 'playfulness': (.6, .6), 'unease': (-.4, .5), 'dread': (-.7, .7), 'shock': (-.5, .95), 'tension': (-.3, .75),
 'focus': (.1, .35), 'wonder': (.7, .6), 'relief': (.6, .3), 'delight': (.9, .8), 'triumph': (.9, .95), 'warmth': (.6, .25),
 'resolve': (.5, .6), 'mischief': (.4, .65), 'calm': (.3, .1), 'anticipation': (.3, .7)}
FUNCTIONS = ['hook', 'setup', 'question', 'build', 'turn', 'reveal', 'release', 'reflect', 'payoff', 'tease']
HITS = ['drop', 'sting', 'lift', 'land', 'hush']   # floor falls away, sharp accent, rise into, arrive and settle, everything goes quiet
TEXTURES = ['silence', 'solo', 'chamber', 'strings', 'winds', 'full']
ARC = f"""You are the music director of a spoken teaching film: one teacher, a whiteboard, and a full orchestra that plays what the listener should feel.
Read the whole script and decide the emotional shape of the film before anyone plays a note.
Answer with JSON only:
{{"logline": "one sentence: what the listener goes through emotionally, start to end",
 "themes": [{{"id": "short_snake_case", "stands_for": "the idea or force this melody belongs to", "character": "how it should feel in a few words",
   "contour": "rising|falling|arch|valley|circling", "instrument": "the solo instrument that owns it", "first_beat": "beat id where it is first heard"}}],
 "chapters": [{{"id": "...", "feeling": "the one feeling this chapter leaves", "energy": 0.0-1.0, "key_relation": "home|bright|dark|far|return"}}],
 "peak_beat": "the beat id of the single biggest moment", "quietest_beat": "the beat id that should be nearly bare"}}
Rules: 2 to 4 themes, each tied to an idea that returns (a danger, an owner, a question). The peak is earned once. Energy must rise and fall across chapters, not sit flat."""
BEATS = f"""You are the music director of a spoken teaching film: one teacher at a whiteboard, with an orchestra, effects and a room around the voice.
You get the arc you already decided, and one chapter's beats. For EACH beat, in order, decide what the listener should feel and tell each department what to do.
Answer with JSON only: {{"beats": [ ... one object per beat, same order ... ]}}. Each object:
{{"id": "the beat id",
 "emotion": one of {list(EMOTIONS)},
 "toward": one of the same list (where the feeling is heading by the end of the beat; same as emotion if it holds),
 "valence": -1.0..1.0, "arousal": 0.0..1.0, "tension": 0.0..1.0,
 "function": one of {FUNCTIONS},
 "feel": "one plain sentence: what the listener feels and why, from what is said",
 "hits": [{{"quote": "2 to 5 consecutive words copied exactly from the beat text", "kind": one of {HITS}, "strength": 0.0..1.0, "why": "few words"}}],
 "voice": {{"note": "an actor's note for the whole beat: attitude, who they are talking to, what they want from the listener. No adjectives without a reason.",
   "pace": "slow|easy|brisk", "energy": 0.0..1.0,
   "lines": [{{"say": "the words, rewritten only for the mouth", "how": "few words: e.g. offhand, leaning in, almost a whisper, smiling, flat and final"}}]}},
 "music": {{"theme": "a theme id from the arc, or none", "use": "state|hint|develop|twist|absent", "texture": one of {TEXTURES},
   "dynamic": "pp|p|mp|mf|f|ff", "motion": "still|pulse|flowing|driving", "harmony": "stable|open|clouded|suspended|resolving|bright", "note": "one sentence for the composer"}},
 "effects": [{{"quote": "2 to 5 words copied exactly from the beat text", "sound": "a real, physical sound in a few words", "why": "few words"}}],
 "air": "the room or background under this beat in a few words, or none"}}
Rules for hits: at most 2 per beat, many beats have none. A hit is a word where the feeling turns, never decoration.
Rules for voice lines: keep every fact, every number and every technical term exactly as spoken. Keep the wording of the original unless it sounds read aloud. You may join two clipped sentences, turn a statement into a question, add a small spoken word (so, now, look, right, and), or use a contraction. Never add a new claim, a joke, a symbol, a code token, a dash, or stage directions. Between 2 and 6 lines per beat; each line is one breath. Vary line length. Do not start more than two lines in a beat with the same word.
Rules for music: silence and solo are real choices; full is rare. Music follows the feeling, not the topic. If the voice needs the room, give it the room.
Rules for effects: at most 1 per beat, most beats none, and only sounds a physical object could make."""
def read(ep, out, only=None):
    os.makedirs(out, exist_ok=True); log = os.path.join(out, 'costs.jsonl')
    sc = json.load(open(os.path.join(ep, 'script.json'))); beats = sc['beats']
    clean = lambda t: re.sub(r'\s*\[pause [0-9.]+\]\s*', ' ... ', t).strip()
    arcf = os.path.join(out, 'arc.json')
    if os.path.exists(arcf): arc = json.load(open(arcf))
    else:
        txt = '\n'.join(f"[{b['id']}] (chapter {b['chapter']}) {clean(b['spoken'])}" for b in beats)
        arc = ask(ARC, f"TITLE: {sc['title']}\nQUESTION: {sc['question']}\nPAYOFF: {sc['payoff']}\nCHAPTERS: {json.dumps(sc['chapters'])}\n\nSCRIPT\n{txt}", log=log, what='director arc')
        json.dump(arc, open(arcf, 'w'), indent=1)
    scoref = os.path.join(out, 'reading.json'); done = json.load(open(scoref)) if os.path.exists(scoref) else {}
    for ch in sc['chapters']:
        if only and ch['id'] not in only: continue
        bs = [b for b in beats if b['chapter'] == ch['id']]
        if all(b['id'] in done for b in bs): continue
        txt = '\n'.join(f"[{b['id']}] {clean(b['spoken'])}" for b in bs)
        r = ask(BEATS, f"ARC\n{json.dumps(arc)}\n\nCHAPTER {ch['id']}: {ch['title']}\n{txt}", log=log, what=f'director beats {ch["id"]}')
        for b, o in zip(bs, r['beats']):
            o['id'] = b['id']; o['chapter'] = ch['id']; o['text'] = clean(b['spoken']); done[b['id']] = check(o, arc)
        json.dump(done, open(scoref, 'w'), indent=1); print('read', ch['id'], len(bs), 'beats', flush=True)
    return arc, done
def norm(t): return re.sub(r"[^a-z0-9' ]", ' ', t.lower()).split()
def check(o, arc):
    """Hold the reading to the palettes and to the text. Anything the model invented is dropped and listed, not silently kept."""
    dropped = []
    if o.get('emotion') not in EMOTIONS: dropped.append(('emotion', o.get('emotion'))); o['emotion'] = 'focus'
    if o.get('toward') not in EMOTIONS: o['toward'] = o['emotion']
    for k, d in (('valence', EMOTIONS[o['emotion']][0]), ('arousal', EMOTIONS[o['emotion']][1]), ('tension', .3)):
        try: o[k] = max(-1 if k == 'valence' else 0, min(1, float(o.get(k))))
        except Exception: o[k] = d
    words = norm(o['text'])
    def find(q):
        q = norm(q)
        for i in range(len(words) - len(q) + 1):
            if words[i:i + len(q)] == q: return i
    for key in ('hits', 'effects'):
        keep = []
        for h in o.get(key) or []:
            i = find(h.get('quote', '')) if h.get('quote') else None
            if i is None: dropped.append((key, h.get('quote'))); continue
            h['word'] = i + len(norm(h['quote'])) - 1 if key == 'hits' else i   # a hit lands on the last word of its quote; an effect starts with its first
            keep.append(h)
        o[key] = keep[:2 if key == 'hits' else 1]
    o['hits'] = [h for h in o['hits'] if h.get('kind') in HITS]
    m = o.setdefault('music', {}); ids = [t['id'] for t in arc['themes']]
    if m.get('theme') not in ids: m['theme'] = None
    if m.get('texture') not in TEXTURES: m['texture'] = 'chamber'
    if m.get('dynamic') not in ['pp', 'p', 'mp', 'mf', 'f', 'ff']: m['dynamic'] = 'mp'
    # the mouth version must keep the facts: every number and long word of the original has to survive
    said = set(norm(' '.join(l.get('say', '') for l in o.get('voice', {}).get('lines', []))))
    lost = [w for w in set(words) if (len(w) > 5 or w.isdigit()) and w not in said]
    o['voice']['lost_words'] = sorted(lost)
    if len(lost) > max(2, len(set(words)) * .12) or re.search(r'[—–`*_<>{}\[\]]', ' '.join(l.get('say', '') for l in o['voice'].get('lines', []))):
        dropped.append(('voice lines', 'drifted from the script; original kept')); o['voice']['lines'] = [{'say': s.strip(), 'how': ''} for s in re.findall(r'[^.!?]+[.!?]+', o['text'])]
    if dropped: o['dropped'] = dropped
    return o
if __name__ == '__main__':
    arc, done = read(sys.argv[1], sys.argv[2], sys.argv[3:] or None)
    print(json.dumps(arc, indent=1))
