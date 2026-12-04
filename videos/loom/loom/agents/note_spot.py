from ..core import Agent
from ..instruments import music as mu
from ._util import *
class NoteSpot(Agent):
    name = 'note_spot'; owns = ['clips/nt-*']
    about = 'Turns each spotted moment (an answer landing, a recap) into a short pitched figure built from the chord the music is playing at that second, so it can never sound like a wrong note.'
    def run(self, s, f):
        M = s.doc['music']; key = mu.KEYS.index(M['key']); mode = M['mode']; bars = M['bars']; W = s.doc['words']
        for k, sp in enumerate(s.doc.get('spots', [])):
            cid = 'nt-%02d' % k
            if cid in s.doc['clips']: continue
            NUM = {'zero': '0', 'one': '1', 'two': '2', 'three': '3', 'four': '4', 'five': '5', 'six': '6', 'seven': '7', 'eight': '8', 'nine': '9', 'ten': '10'}; nrm = lambda w: NUM.get(''.join(ch for ch in w.lower() if ch.isalnum()), ''.join(ch for ch in w.lower() if ch.isalnum()))
            cand = [i for i, w in enumerate(W) if w[3] == sp['beat'] and nrm(w[2]) == nrm(sp['word'])]
            if not cand: continue
            wi = cand[min(sp.get('occ', 0), len(cand) - 1)]; t = W[wi][1]
            deg = [b for b in bars if b['t'] <= t][-1]['deg']; tone = lambda d: mu.scale_midi(mode, key, deg + d, 70)
            def up(ms):  # make the figure rise: each note above the one before
                out = [ms[0]]
                for m in ms[1:]:
                    while m <= out[-1]: m += 12
                    out.append(m)
                return out
            if sp['kind'] == 'recap': ms = up([tone(0), tone(2), tone(4)]); notes = [{'midi': m, 'at': 0.13 * i, 'vel': .8 + .1 * i} for i, m in enumerate(ms)]
            else: r = tone(0); fifth = tone(4); fifth -= 12 * ((fifth - r) // 12 + 1); notes = [{'midi': fifth, 'at': 0.0, 'vel': .8}, {'midi': r, 'at': 0.14, 'vel': 1.0}]
            self.say(s, f'clips/{cid}', {'bus': 'fx', 'src': {'synth': 'phrase', 'timbre': M.get('timbre', 'felt'), 'notes': notes, 'dur': 1.6, 'attack': 0.03}, 'at': round(t, 3), 'word': wi, 'kind': sp['kind'],
                                         'tension': sp.get('tension', .5), 'reason': f"{sp['kind']}: {sp['why']} (after the word '{W[wi][2]}')"}, 'spotted moment, voiced with the current chord')
