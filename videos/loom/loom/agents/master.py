from ..core import Agent
from ._util import *
class Master(Agent):
    name = 'master'; owns = ['buses/master/*']; needs = 'mix'
    about = 'Last in the chain. Trims the whole mix to the delivery loudness and holds true peak under the ceiling. It does not compress: the balance is made upstream.'
    def run(self, s, f):
        self.say(s, 'buses/master/fade_out', 0.8, 'clean end')
        L = dsp.lufs(f.stems['master']); cur = s.get('buses/master/trim_db', 0.0)
        self.say(s, 'buses/master/trim_db', clamp(cur + T(s, 'master_lufs') - L, -20, 20), f'mix measured {L:.2f} LUFS, target {T(s, "master_lufs")}')
        tp = dsp.true_peak_db(f.stems['master']); c = s.get('buses/master/ceiling_db', -1.5)
        if tp > T(s, 'true_peak_db'): self.say(s, 'buses/master/ceiling_db', c - (tp - T(s, 'true_peak_db')) - 0.2, f'true peak {tp:.2f} dBTP over the {T(s, "true_peak_db")} limit')
        else: self.say(s, 'buses/master/ceiling_db', c, 'true peak inside the limit')
