from ..core import Agent
from ._util import *
class PenBus(Agent):
    name = 'pen_bus'; owns = ['buses/bed/gain_db', 'buses/bed/hp', 'buses/bed/lp', 'lanes/bed.duck']; needs = 'mix'
    about = 'Measures the pen as it actually sounds in the mix and holds its loudest moments at the set distance under the voice. Cuts everything outside the band a pen makes.'
    def run(self, s, f):
        self.say(s, 'buses/bed/hp', 350, 'a pen has no low end'); self.say(s, 'buses/bed/lp', 4200, 'no hiss band: Lalith heard static before')
        t, l = f.loud('bed'); a = l[l > -75]
        if len(a) < 10: return
        top = float(np.percentile(a, 90)); want = f.speech_level() - T(s, 'pen_under_voice'); cur = s.get('buses/bed/gain_db', 0.0)
        self.say(s, 'buses/bed/gain_db', clamp(cur + want - top, -30, 12), f'loudest pen moments at {top:.1f} LUFS, wanted {want:.1f}')
