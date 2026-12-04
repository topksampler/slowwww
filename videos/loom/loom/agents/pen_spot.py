from ..core import Agent
from ._util import *
class PenSpot(Agent):
    name = 'pen_spot'; owns = ['clips/pn-*']
    about = 'Gives each stroke the picture draws its own quiet pen sound, exactly as long as the stroke. One clip per stroke, so any single one can be changed or removed.'
    def run(self, s, f):
        tex = s.doc['music'].get('texture', 'pencil')
        for e in f.picture['els']:
            if e['tag'] not in ('sketch', 'write') or not e['on']: continue
            cid = 'pn-%04d' % e['id']
            if cid in s.doc['clips']: continue
            what = f"writes '{e['text']}'" if e['text'] else 'draws a shape'
            self.say(s, f'clips/{cid}', {'bus': 'bed', 'src': {'synth': 'stroke', 'texture': tex, 'dur': round(e['d'], 3), 'seed': e['id']}, 'at': e['t'], 'el': e['id'], 'kind': e['tag'],
                                         'lp': 3200 if e['tag'] == 'write' else None, 'reason': f"pen: the picture {what} here ({e['beat']})"}, 'one stroke on screen, one stroke heard')
