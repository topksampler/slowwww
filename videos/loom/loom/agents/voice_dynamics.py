from ..core import Agent
from ._util import *
class VoiceDynamics(Agent):
    name = 'voice_dynamics'; owns = ['buses/dialogue/comp', 'buses/dialogue/deess']
    about = 'Sets a gentle compressor from the measured level spread of the voice, and a de-esser that only catches the sharpest few percent of S sounds.'
    def run(self, s, f):
        env, sib = [], []
        for _, c in list(s.clips('vo-'))[::5]:
            x = raw(s, c) * dsp.db(c.get('gain_db', 0)); e = dsp.todb(dsp.follow(dsp.ctrl_rms(x), 0.01, 0.1)); env.append(e[e > -50])
            b = dsp.todb(dsp.follow(dsp.ctrl_rms(dsp.band(x, 5000, 9000)), 0.002, 0.06)); sib.append(b[e > -50])
        env = np.concatenate(env); sib = np.concatenate(sib); thr = float(round(np.percentile(env, 75), 1))
        self.say(s, 'buses/dialogue/comp', {'thr': thr, 'ratio': 2.2, 'attack_ms': 12, 'release_ms': 160}, f'top quarter of the voice sits above {thr} dB; 2.2:1 holds it without flattening the read')
        st = float(round(np.percentile(sib, 97), 1))
        self.say(s, 'buses/dialogue/deess', {'lo': 5000, 'hi': 9000, 'thr_db': st, 'ratio': 3, 'max_db': 6}, f'only the sharpest 3% of sibilants (above {st} dB in 5-9 kHz) are turned down')
