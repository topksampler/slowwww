from ..core import Agent
from ._util import *
class Space(Agent):
    name = 'space'; owns = ['buses/room/*', 'clips/vo-*/send_db']; needs = 'mix'
    about = 'Owns the one room every sound shares. A trace of it on the voice glues the takes together; its return is held well under the voice so it reads as air, not as reverb.'
    def run(self, s, f):
        for k, v, why in (('size', 0.22, 'a small dry room, not a hall'), ('damping', 0.7, 'dark tail, no splashy highs'), ('width', 0.9, 'wide return'), ('hp', 350, 'no low-end mud in the room'), ('lp', 5500, 'no bright tail')):
            self.say(s, 'buses/room/' + k, v, why)
        for cid, c in s.clips('vo-'): self.say(s, f'clips/{cid}/send_db', -22.0, 'a trace of room on the voice so takes share one space')
        t, r = f.loud('room'); m = f.speaking(t) & (r > -80)
        if m.sum() < 10: return
        lvl = float(np.percentile(r[m], 80)); want = f.speech_level() - T(s, 'room_under_voice'); cur = s.get('buses/room/gain_db', 0.0)
        self.say(s, 'buses/room/gain_db', clamp(cur + want - lvl, -30, 12), f'room return at {lvl:.1f} LUFS under speech, wanted {want:.1f}')
