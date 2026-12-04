from ..core import Agent
from ._util import *
class MusicForm(Agent):
    name = 'music_form'; owns = ['lanes/music.form']
    about = 'Shapes the music over the episode: full where the story moves, pulled back under code reading, out where a line needs silence. Fades in and out at the ends.'
    LEVEL = {'full': 0.0, 'pad': -5.0, 'out': -40.0}
    def run(self, s, f):
        B = s.doc['beats']; D = s.doc['duration']; pts = [[0.0, -40.0], [1.2, self.LEVEL[B[0].get('music') or 'full']]]; cur = pts[-1][1]
        for b in B[1:]:
            v = self.LEVEL.get(b.get('music') or 'full', 0.0)
            if v != cur:
                ramp = 2.5 if v < cur else 1.5; pts += [[round(b['start'] - ramp * 0.6, 3), cur], [round(b['start'] + ramp * 0.4, 3), v]]; cur = v
        pts += [[round(D - 4.0, 3), cur], [round(D - 0.3, 3), -40.0]]
        self.say(s, 'lanes/music.form', pts, 'music level follows each beat\'s role (full / pad / out)')
