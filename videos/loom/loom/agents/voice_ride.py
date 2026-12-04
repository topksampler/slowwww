from ..core import Agent
from ..field import phrases
from ._util import *
class VoiceRide(Agent):
    name = 'voice_ride'; owns = ['lanes/dialogue.ride']
    about = 'Rides the voice fader phrase by phrase (at most 3 dB), the way an engineer evens out a read by hand. Moves only in the pauses.'
    def run(self, s, f):
        pts = []; W = s.doc['words']
        for cid, c in s.clips('vo-'):
            x = raw(s, c) * dsp.db(c.get('gain_db', 0)); ws = [w for w in W if w[3] == c['beat']]
            for a, b in phrases(ws, 0.35):
                seg = x[int((a - c['at']) * SR):int((b - c['at']) * SR)]
                if len(seg) < 0.5 * SR: continue
                L = dsp.lufs(dsp.stereo(seg), gate=False); r = round(clamp(0.6 * (-20.0 - L), -3, 3) * 2) / 2
                pts += [[round(a - 0.04, 3), r], [round(b + 0.04, 3), r]]
        pts.sort(); self.say(s, 'lanes/dialogue.ride', pts, f'{len(pts) // 2} phrases ridden toward one level')
