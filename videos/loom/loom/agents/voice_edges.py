from ..core import Agent
from ._util import *
class VoiceEdges(Agent):
    name = 'voice_edges'; owns = ['clips/vo-*/fade_in', 'clips/vo-*/fade_out']
    about = 'Gives every take a short fade at both ends, longer when the file starts or ends on a live sample, so no take can click.'
    def run(self, s, f):
        for cid, c in s.clips('vo-'):
            x = raw(s, c); head = float(np.abs(x[:48]).max()); tail = float(np.abs(x[-48:]).max())
            self.say(s, f'clips/{cid}/fade_in', 0.012 if head > 0.003 else 0.004, f'first samples at {dsp.todb(head):.0f} dB')
            self.say(s, f'clips/{cid}/fade_out', 0.04 if tail > 0.003 else 0.015, f'last samples at {dsp.todb(tail):.0f} dB')
