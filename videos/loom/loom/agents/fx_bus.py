from ..core import Agent
from ._util import *
class FxBus(Agent):
    name = 'fx_bus'; owns = ['buses/fx/hp', 'buses/fx/lp', 'buses/fx/gain_db']; needs = 'mix'
    about = 'Guards the effects bus: nothing below 200 Hz (no woofer), nothing above 7 kHz (no hiss), and pulls the whole bus down if any effect ever gets closer to the voice than allowed.'
    def run(self, s, f):
        self.say(s, 'buses/fx/hp', 200, 'no sub or bass in effects'); self.say(s, 'buses/fx/lp', 7000, 'no hiss band in effects')
        t, l = f.loud('fx'); top = float(l.max()); lim = f.speech_level() - T(s, 'note_under_voice') + 2.5; cur = s.get('buses/fx/gain_db', 0.0)
        if top > lim: self.say(s, 'buses/fx/gain_db', cur - (top - lim), f'loudest effect at {top:.1f} LUFS, limit {lim:.1f}')
