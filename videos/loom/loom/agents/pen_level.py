from ..core import Agent
from ._util import *
class PenLevel(Agent):
    name = 'pen_level'; owns = ['clips/pn-*/gain_db', 'clips/pn-*/mute']
    about = 'Keeps the pen far under the voice, a touch louder for big shapes than for small writing, and thins it out when many strokes pile up so it never turns into a wash of noise.'
    MAX_AT_ONCE = 2
    def run(self, s, f):
        E = el_index(f); live = []
        for cid, c in sorted(s.clips('pn-'), key=lambda kv: kv[1]['at']):
            e = E.get(c['el'], {'w': .1, 'h': .1}); size = (e['w'] * e['h']) ** 0.5
            g = -20.0 - T(s, 'pen_under_voice') + 20 + clamp(8 * (size - 0.15), -2, 2) + (0 if c.get('kind') == 'sketch' else -1.5)   # source is unit RMS (0 dB); voice sits near -20
            self.say(s, f'clips/{cid}/gain_db', g, f'pen sits {T(s, "pen_under_voice"):.0f} LU under the voice; stroke size {size:.2f}')
            live = [(t1, k) for t1, k in live if t1 > c['at'] + 0.05]
            crowded = len(live) >= self.MAX_AT_ONCE
            self.say(s, f'clips/{cid}/mute', crowded, f'{len(live)} strokes already sounding' if crowded else 'room for it')
            if not crowded: live.append((c['at'] + c['src']['dur'], cid))
