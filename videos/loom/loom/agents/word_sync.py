import re
from ..core import Agent
from ._util import *
NUM = {'zero': '0', 'one': '1', 'two': '2', 'three': '3', 'four': '4', 'five': '5', 'six': '6', 'seven': '7', 'eight': '8', 'nine': '9', 'ten': '10'}
def toks(x): return [NUM.get(w, w) for w in re.findall(r"[a-z0-9]+", x.lower().replace('_', ' '))]

class WordSync(Agent):
    name = 'word_sync'; owns = ['picture/retime']
    about = 'Reads what is written on screen and what is spoken. When a written phrase clearly matches a spoken phrase but appears more than a second away from it, it moves that drawing (and what was drawn with it) onto the words.'
    TOL = 1.0; MAX_MOVE = 4.0
    def match(self, text, words):
        """Best place where the element's words are spoken, in order, inside 2 s. Returns (time, score) or None."""
        tk = toks(text)
        if len(tk) < 2 or len(tk) > 5: return None
        sp = [(a, toks(w)) for a, b, w, _ in words]; sp = [(a, t[0]) for a, t in sp if t]; hits = []
        for i, (a, w) in enumerate(sp):
            if w != tk[0]: continue
            j, k, last = i, 0, a
            while j < len(sp) and k < len(tk) and sp[j][0] - a < 2.0:
                if sp[j][1] == tk[k]: k += 1; last = sp[j][0]
                j += 1
            if k == len(tk): hits.append((a, last))
        return hits
    def run(self, s, f):
        W = s.doc['words']; by = {}; out = {}; notes = []
        for w in W: by.setdefault(w[3], []).append(w)
        els = sorted([dict(e, t=e.get('t_scene', e['t'])) for e in f.picture['els']], key=lambda e: e['t']); good = set()   # always judged on the scene's own times
        hitmap = {}
        for e in els:
            if e['kind'] != 'text' or not e['text']: continue
            h = self.match(e['text'], by.get(e['beat'], []))
            if h: hitmap[e['id']] = h
            if h and any(a - self.TOL <= e['t'] <= b + self.TOL for a, b in h): good.add(e['id'])
        for n, e in enumerate(els):
            h = hitmap.get(e['id'])
            if not h or e['id'] in good or len(h) != 1: continue      # only a single, unambiguous spoken match may move a drawing
            late = e['t'] - h[0][1]
            if not (0 < late <= self.MAX_MOVE):                       # early drawings are a layout choice, far-off ones are not safely movable: report, do not move
                notes.append({'el': e['id'], 'text': e['text'], 'was': e['t'], 'spoken': [round(h[0][0], 2), round(h[0][1], 2)], 'beat': e['beat'], 'moved': False}); continue
            delta = h[0][0] - 0.05 - e['t']; out[str(e['id'])] = round(e['t'] + delta, 3); moved = []; placed = [(e, delta)]
            near = [o for o in els if o is not e and o['beat'] == e['beat'] and -0.3 <= o['t'] - e['t'] <= 0.3 and o['id'] not in good and o['id'] not in hitmap]
            for o in near:                                            # text drawn off the same wrong cue: goes to its own spoken word, if it has exactly one
                if o['kind'] != 'text' or not o['text']: continue
                ws = [w for w in by.get(e['beat'], []) if any(len(t) >= 4 and t in toks(o['text']) for t in toks(w[2]))]
                if len(ws) == 1 and o['t'] > ws[0][0]: d2 = ws[0][0] - 0.05 - o['t']; out[str(o['id'])] = round(o['t'] + d2, 3); placed.append((o, d2)); moved.append(o['text'])
            for o in near:                                            # a shape rides with the moved text it sits next to on screen
                if o['kind'] == 'text': continue
                c = min(placed, key=lambda pd: abs(pd[0]['x'] - o['x']) + abs(pd[0]['y'] - o['y']))
                if abs(c[0]['x'] - o['x']) + abs(c[0]['y'] - o['y']) < 0.25: out[str(o['id'])] = round(o['t'] + c[1], 3); moved.append('shape')
            notes.append({'el': e['id'], 'text': e['text'], 'was': e['t'], 'spoken': [round(h[0][0], 2), round(h[0][1], 2)], 'moved_with': moved, 'beat': e['beat'], 'moved': True})
        self.say(s, 'picture/retime', out, f"{sum(n['moved'] for n in notes)} drawings were late against their spoken words and were moved onto them; {sum(not n['moved'] for n in notes)} more are off but only reported"); s.doc['picture']['retime_notes'] = notes
