from ..core import Agent
from ._util import *
class MusicLevel(Agent):
    name = 'music_level'; owns = ['buses/music/gain_db', 'buses/music/hp', 'buses/music/lp']; needs = 'mix'
    about = 'Sets how loud the music is when nobody is talking: present in the pauses, a fixed distance under the voice.'
    def run(self, s, f):
        self.say(s, 'buses/music/hp', 45, 'no sub-bass (it read as a woofer thump before)'); self.say(s, 'buses/music/lp', 9000, 'music has no business above 9 kHz here')
        g = f.gap_level('music'); v = f.speech_level()
        if g is None: return
        want = v - T(s, 'music_in_gaps'); cur = s.get('buses/music/gain_db', 0.0)
        self.say(s, 'buses/music/gain_db', clamp(cur + (want - g), -40, 20), f'music in pauses at {g:.1f}, voice at {v:.1f}; wanted {T(s, "music_in_gaps"):.0f} LU under')
