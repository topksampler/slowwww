from ..core import Agent
from ._util import *
class NoteTime(Agent):
    name = 'note_time'; owns = ['clips/nt-*/nudge', 'clips/nt-*/in_gap']
    about = 'Slides each note into the breath right after its word, so it answers the voice instead of talking over it.'
    def run(self, s, f):
        W = s.doc['words']
        for cid, c in s.clips('nt-'):
            end = W[c['word']][1]; nxt = W[c['word'] + 1][0] if c['word'] + 1 < len(W) else end + 5; gap = nxt - end
            if gap >= 0.22: n, ok, why = 0.03, True, f'{gap:.2f} s breath after the word; note starts 30 ms in'
            else:
                later = [(a, b) for a, b in f.gaps(0.22) if end <= a <= end + 0.9]
                if later: n, ok, why = later[0][0] + 0.03 - end, True, f'no breath right after the word; next one is {later[0][0] - end:.2f} s later'
                else: n, ok, why = 0.02, False, 'no breath within 0.9 s; plays under the voice, quieter'
            self.say(s, f'clips/{cid}/nudge', round(n + end - c['at'], 3), why); self.say(s, f'clips/{cid}/in_gap', ok, why)
