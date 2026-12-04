from ..core import Agent
from ._util import *
class PenPlace(Agent):
    name = 'pen_place'; owns = ['clips/pn-*/pan', 'clips/pn-*/send_db', 'clips/pn-*/at']
    about = 'Puts each pen sound where its stroke is on screen (left to right), and keeps it locked to the frame the stroke starts on.'
    def run(self, s, f):
        E = el_index(f)
        for cid, c in s.clips('pn-'):
            e = E.get(c['el'])
            if not e: continue
            self.say(s, f'clips/{cid}/at', e['t'], 'locked to the stroke on screen')
            self.say(s, f'clips/{cid}/pan', round(clamp((e['x'] - 0.5) * 2 * 0.7, -0.7, 0.7), 2), f"stroke is at {e['x'] * 100:.0f}% across the screen")
            self.say(s, f'clips/{cid}/send_db', -16.0, 'a little of the shared room, so the pen is in the same space as the voice')
