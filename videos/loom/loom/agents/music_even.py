from ..core import Agent
from ._util import *
class MusicEven(Agent):
    name = 'music_even'; owns = ['lanes/music.even']
    about = 'An orchestra goes from one cello to forty players. Under a speaking voice that range is too wide: the quiet parts vanish and the full parts bury the words. This agent narrows the slow swing of the whole orchestra to about a third, the way a conductor holds a band down for a singer. Accents and swells inside a phrase are left alone.'
    RATIO = 3.0; LIMIT = 10.0
    def run(self, s, f):
        desks = [(cid, c) for cid, c in s.clips('mx-', live=True) if c.get('desk')]
        if not desks: return
        key = tuple((cid, round(c.get('gain_db', 0.0), 1)) for cid, c in desks)
        if getattr(self, '_key', None) != key:
            n = int(s.doc['duration'] * SR); x = np.zeros(n, np.float32)
            for cid, c in desks:
                r = raw(s, c)[:n]; x[:len(r)] += r * np.float32(dsp.db(c.get('gain_db', 0.0)))
            t, l = dsp.momentary(dsp.stereo(x), win=3.0, hop=0.5); self._key = key; self._tl = (t, l)
        t, l = self._tl; on = l > -60
        if on.sum() < 4: return
        ratio = s.doc['targets'].get('music_even_ratio', self.RATIO)     # a film with no narrator keeps more of the orchestra's range
        ref = float(np.percentile(l[on], 60)); g = np.where(on, -(l - ref) * (1 - 1 / ratio), 0.0); g = np.clip(g, -self.LIMIT, self.LIMIT)
        for i in range(1, len(g)):                       # entering silence: hold the last move instead of jumping
            if not on[i]: g[i] = g[i - 1]
        k = np.ones(3) / 3; g = np.convolve(np.pad(g, 1, 'edge'), k, 'valid')
        pts = [[round(float(a), 2), round(float(b) * 2) / 2] for a, b in zip(t, g)]; out = [pts[0]]
        for p in pts[1:]:
            if p[1] != out[-1][1]: out.append(p)
        self.say(s, 'lanes/music.even', out, f'slow level of the orchestra swings {np.ptp(l[on]):.0f} LU; narrowed by {ratio:.1f} to 1 around {ref:.0f} LUFS')
