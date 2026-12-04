from ..core import Agent
from ._util import *
class Carve(Agent):
    name = 'carve'; owns = ['lanes/music.carve', 'buses/music/carve', 'buses/music/carve_db']; needs = 'mix'
    about = 'Clears the band where consonants live (1.5 to 4.5 kHz) in the music, only while the voice talks. The music keeps its body; the words get the space.'
    LO, HI = 1500, 4500
    def run(self, s, f):
        d = s.get('buses/music/carve_db', -3.0); m = f.margin('music', 20, band=(self.LO, self.HI))
        d = clamp(d + 1.0 * (m - T(s, 'speech_band_clear')), -9, 0)
        self.say(s, 'buses/music/carve', {'lo': self.LO, 'hi': self.HI}, 'consonant band'); self.say(s, 'buses/music/carve_db', d, f'the music was {m:.1f} dB under the voice in the consonant band; target {T(s, "speech_band_clear"):.0f}')
        d = s.get('buses/music/carve_db', d); pts = [[0.0, 0.0]]
        for a, b in f.phrases(0.5):
            pts += [[round(a - 0.12, 3), 0.0], [round(a - 0.03, 3), d], [round(b + 0.05, 3), d], [round(b + 0.35, 3), 0.0]]
        out = []
        for p in pts:
            if out and p[0] <= out[-1][0]: out[-1] = [out[-1][0], min(out[-1][1], p[1])]
            else: out.append(p)
        self.say(s, 'lanes/music.carve', out, f'{d:.1f} dB out of 1.5-4.5 kHz under each phrase')
