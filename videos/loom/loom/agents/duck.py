from ..core import Agent
from ._util import *
class Duck(Agent):
    name = 'duck'; owns = ['lanes/music.duck', 'buses/music/duck_db']; needs = 'mix'
    about = 'Moves the music out of the way of the voice. It knows every word in advance, so it starts down before the first word and comes back only in real pauses. No pumping.'
    def run(self, s, f):
        d = s.get('buses/music/duck_db', -8.0); m = f.under('music', 85)
        d = clamp(d + 1.0 * (m - T(s, 'music_under_voice')), -18, 0); self.say(s, 'buses/music/duck_db', d, f'music was {m:.1f} LU under the voice while it spoke; target {T(s, "music_under_voice"):.0f}')
        d = s.get('buses/music/duck_db', d); pts = [[0.0, 0.0]]
        for a, b in f.phrases(0.9):
            pts += [[round(a - 0.30, 3), 0.0], [round(a - 0.08, 3), d], [round(b + 0.15, 3), d], [round(b + 0.85, 3), 0.0]]
        out = []
        for p in pts:  # overlapping ramps: keep the lower of the two
            if out and p[0] <= out[-1][0]: out[-1] = [out[-1][0], min(out[-1][1], p[1])]
            else: out.append(p)
        self.say(s, 'lanes/music.duck', out, f'{len(f.phrases(0.9))} phrases, {d:.1f} dB down under each, back up in pauses over 0.9 s')
