from ..core import Agent
from ._util import *
class VoiceLevel(Agent):
    name = 'voice_level'; owns = ['clips/vo-*/gain_db']
    about = 'Brings every narration take to the same loudness, so no beat is louder or quieter than its neighbours.'
    def run(self, s, f):
        for cid, c in s.clips('vo-'):
            L = dsp.lufs(dsp.stereo(raw(s, c)))
            self.say(s, f'clips/{cid}/gain_db', clamp(-20.0 - L, -9, 9), f'take measured {L:.1f} LUFS, brought to -20')
