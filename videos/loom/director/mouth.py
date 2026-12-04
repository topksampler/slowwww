"""Voice department, writer's desk. The script was written for the eye: short full stops, one after another. Spoken, that is what
makes every line land with the same fall. This pass says the same thing the way a person talks to one friend.

  python3 -m director.mouth READING_DIR [chapter ...]     -> adds voice.spoken to each beat in reading.json
The facts are held by a check, not by trust: every number, every long word and every turning-point quote must survive, or the original is kept."""
import sys, os, json, re
from .llm import ask
from .read import norm
GUIDE = """You are a dialogue editor. The text below was written to be read on a page. A teacher will now SAY it to one friend at a whiteboard, with no script in hand.
Rewrite each beat so it sounds like talk, not like reading.
What talk does that the page does not:
- thoughts run on: clipped sentences join with and, so, but, which, because. Three or four full stops in a row never happens in speech.
- it turns to the listener: a real question now and then, "watch", "look", "right?", "so what happens?"
- it has one short sentence left for the moment that must land. Only one per beat. Everything else flows toward it.
- contractions, and small words at the start (So, Now, And, Okay).
- a pause that matters is written as "..." inside the sentence.
Hard rules:
- Keep every fact, number, name and technical term exactly. Keep the order of ideas. Do not add claims, jokes, opinions or examples.
- The phrases listed under KEEP must appear word for word.
- No symbols, code tokens, brackets, dashes or stage directions. Letters used as names (p, q) stay as they are.
- Length within 15 percent of the original.
Answer with JSON only: {"beats": [{"id": "...", "spoken": "the beat as one paragraph"}]}"""
def mouth(d, only=None):
    f = os.path.join(d, 'reading.json'); R = json.load(open(f)); log = os.path.join(d, 'costs.jsonl'); chs = []
    for o in R.values():
        if o['chapter'] not in chs: chs.append(o['chapter'])
    for ch in chs:
        if only and ch not in only: continue
        bs = [o for o in R.values() if o['chapter'] == ch and 'spoken' not in o['voice']]
        if not bs: continue
        txt = '\n\n'.join(f"[{o['id']}]\n{o['text']}\nKEEP: {json.dumps([h['quote'] for h in o['hits']])}" for o in bs)
        r = ask(GUIDE, txt, temperature=0.7, log=log, what=f'mouth {ch}')
        got = {b['id']: b['spoken'] for b in r.get('beats', [])}
        for o in bs:
            s = got.get(o['id'], ''); o['voice']['spoken'], o['voice']['spoken_why'] = keep(o, s)
        json.dump(R, open(f, 'w'), indent=1); print('mouth', ch, sum(1 for o in bs if not o['voice']['spoken_why']), 'of', len(bs), 'reworded', flush=True)
    return R
def keep(o, s):
    a = norm(o['text']); b = norm(s)
    if not b: return o['text'], 'no answer'
    if re.search(r'[—–`*_<>{}\[\]()=;]', s): return o['text'], 'symbols'
    if not .8 <= len(b) / len(a) <= 1.25: return o['text'], f'length {len(b)}/{len(a)}'
    must = [w for w in set(a) if len(w) > 5 or w.isdigit() or len(w) == 1 and w not in 'ai']   # long words, numbers, and letters used as names
    lost = [w for w in must if w not in b and w.rstrip('s') not in b and w + 's' not in b]
    if lost: return o['text'], 'lost ' + ' '.join(sorted(lost))
    for h in o['hits']:
        if ' '.join(norm(h['quote'])) not in ' '.join(b): return o['text'], 'lost hit ' + h['quote']
    return s.strip(), ''
if __name__ == '__main__':
    R = mouth(sys.argv[1], sys.argv[2:] or None)
    for o in R.values():
        if 'spoken' in o['voice'] and (not sys.argv[2:] or o['chapter'] in sys.argv[2:]): print(f"\n[{o['id']}] {o['voice']['spoken_why'] or 'ok'}\n  was: {o['text']}\n  now: {o['voice']['spoken']}")
