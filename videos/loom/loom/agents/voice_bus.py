from ..core import Agent
from ._util import *
class VoiceBus(Agent):
    name = 'voice_bus'; owns = ['buses/dialogue/gain_db']; needs = 'mix'
    about = 'After tone and dynamics, sets the one voice fader so the voice sits at its target loudness. Everything else is balanced against this.'
    def run(self, s, f):
        L = dsp.lufs(f.stems['dialogue']); g = s.get('buses/dialogue/gain_db', 0.0)
        self.say(s, 'buses/dialogue/gain_db', clamp(g + T(s, 'voice_lufs') - L, -12, 18), f'voice measured {L:.1f} LUFS, target {T(s, "voice_lufs")}')
