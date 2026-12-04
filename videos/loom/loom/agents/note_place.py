from ..core import Agent
from ._util import *
class NotePlace(Agent):
    name = 'note_place'; owns = ['clips/nt-*/pan', 'clips/nt-*/send_db']
    about = 'Leans each note toward the side of the screen where the picture is active at that moment, and gives it the most room of anything in the mix.'
    def run(self, s, f):
        for cid, c in s.clips('nt-'):
            t = c['at'] + c.get('nudge', 0); near = [e for e in f.picture['els'] if e['on'] and -2.0 <= e['t'] - t <= 0.5]
            x = float(np.mean([e['x'] for e in near])) if near else 0.5
            self.say(s, f'clips/{cid}/pan', round(clamp((x - 0.5) * 2 * 0.45, -0.45, 0.45), 2), f'picture activity centred at {x * 100:.0f}% across' if near else 'nothing being drawn; centre')
            self.say(s, f'clips/{cid}/send_db', -8.0, 'notes ring into the room')
