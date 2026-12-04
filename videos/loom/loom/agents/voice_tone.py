from scipy import signal
from ..core import Agent
from ._util import *
class VoiceTone(Agent):
    name = 'voice_tone'; owns = ['buses/dialogue/hp', 'buses/dialogue/eq']
    about = 'Looks at the long-term spectrum of the voice and trims only bands that stick out of its own smooth shape (boxiness, a ringing band). It never re-voices.'
    def run(self, s, f):
        xs = [raw(s, c) for _, c in list(s.clips('vo-'))[:12]]
        if not xs: return
        fr, p = signal.welch(np.concatenate(xs), SR, nperseg=8192); cs = 160 * 2 ** (np.arange(0, 16) / 3.0)  # third octaves 160 Hz .. 5 kHz (the edges of a voice are left alone)
        lv = np.array([10 * np.log10(p[(fr >= c / 1.122) & (fr < c * 1.122)].mean() + 1e-20) for c in cs]); lx = np.log2(cs)
        res = lv - np.polyval(np.polyfit(lx, lv, 2), lx); eq = []
        for i in np.argsort(-res)[:2]:
            if res[i] > 3.0 and 0 < i < len(cs) - 1: eq.append({'f': float(round(cs[i])), 'gain_db': -float(round(clamp(res[i] - 1.5, 1, 4), 1)), 'q': 1.4, 'type': 'peak', 'why': f'{res[i]:.1f} dB above the voice\'s own curve'})
        self.say(s, 'buses/dialogue/hp', 80, 'nothing useful in a voice below 80 Hz')
        self.say(s, 'buses/dialogue/eq', eq, 'bands sticking out of the long-term spectrum: ' + (', '.join(f"{b['f']:.0f} Hz {b['gain_db']} dB" for b in eq) or 'none'))
