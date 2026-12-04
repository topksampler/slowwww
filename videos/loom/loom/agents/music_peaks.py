from ..core import Agent
from ._util import *
class MusicPeaks(Agent):
    name = 'music_peaks'; owns = ['lanes/music.peaks']; needs = 'mix'
    about = 'The composer lands accents on spoken words on purpose. This agent lets each accent speak but never over the word: where the music rises too close to the voice while it talks, it dips the music for that moment only, by exactly what is needed.'
    def run(self, s, f):
        t, lm = f.loud('music'); v = f.speech_level(); limit = v - (T(s, 'music_under_voice') - 3) - 1.0; sp = f.speaking(t)
        (tb, vb), (_, ob) = f.band('dialogue', 1500, 4500), f.band('music', 1500, 4500); n = min(len(t), len(tb))
        need = np.where(sp, np.maximum(lm - limit, 0), 0.0)[:n]
        need = np.maximum(need, np.where(sp[:n] & (vb[:n] > -60) & (ob[:n] > v - 34), np.maximum(19.0 - (vb[:n] - ob[:n]), 0), 0.0) * 0.7)     # and the consonant band, where a pluck can hide a word
        cur = np.interp(t[:n], [p[0] for p in s.get('lanes/music.peaks') or [[0, 0]]], [p[1] for p in s.get('lanes/music.peaks') or [[0, 0]]])
        need = np.where(need >= 1.5, need, 0.0)                   # the gate allows 1 LU of slack here; chasing less only makes the agents fidget
        need = np.where(cur > -13.5, need, 0.0)                    # already at the most it will give there: leave it
        if need.max() <= 0: return
        dl = np.minimum(need, 8.0); k = 3; dl = np.array([dl[max(0, i - k):i + k + 1].max() for i in range(n)]); dl = np.convolve(np.pad(dl, 2, 'edge'), np.ones(5) / 5, 'valid')   # only the new dip is widened and smoothed
        g = np.clip(cur - dl, -14, 0)
        if np.abs(g - cur).max() < 0.5: return                # at its limit: it will not go further, and says nothing
        pts = [[round(float(a), 2), round(float(b) * 2) / 2] for a, b in zip(t[:n], g)]; out = [[0.0, 0.0]]
        for i, p in enumerate(pts):
            if p[1] != out[-1][1] or (i + 1 < len(pts) and pts[i + 1][1] != p[1]): out.append(p)
        self.say(s, 'lanes/music.peaks', out, f'{int((need > 0.5).sum())} moments where the music came within {T(s, "music_under_voice") - 3:.0f} LU of the voice on a word; dipped by up to {need.max():.1f} dB there')
