from ..core import Agent
from ._util import *
class MusicBalance(Agent):
    name = 'music_balance'; owns = ['clips/mx-*/gain_db', 'clips/mx-*/pan', 'clips/mx-*/send_db', 'clips/mx-*/hp', 'clips/mx-*/lp']
    about = 'Balances the music layers against each other and gives each its own place: bass in the middle, the moving parts left and right of the voice.'
    def run(self, s, f):
        side = 1; order = sorted([kv for kv in s.clips('mx-') if not kv[1].get('desk')], key=lambda kv: -kv[1].get('weight', 1))   # orchestra desks are seated by orch_seat
        for cid, c in order:
            x = raw(s, c); L = dsp.lufs(dsp.stereo(x[:SR * 120])); w = c.get('weight', 1.0); bass = c.get('instrument') == 'bass'
            self.say(s, f'clips/{cid}/gain_db', clamp(-24 + 20 * np.log10(w) - L, -30, 20), f'layer at {L:.1f} LUFS, weight {w}')
            p = 0.0 if bass else side * (0.45 if w >= 0.9 else 0.6)
            if not bass: side = -side
            self.say(s, f'clips/{cid}/pan', p, 'bass stays centred' if bass else 'kept off the centre, where the voice lives')
            self.say(s, f'clips/{cid}/send_db', -18.0 if bass else -9.0, 'dry layer, takes its space from the shared room')
            self.say(s, f'clips/{cid}/hp', 45 if bass else 140, 'low end belongs to the bass layer only')
            if bass: self.say(s, f'clips/{cid}/lp', 900, 'bass kept out of the voice range')
