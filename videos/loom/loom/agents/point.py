import re
from ..core import Agent
from ._util import *
STOP = set('this that with from have will then they them what when where which there their about into just only does than also here your very much more most some such each every because would could should before after again still while those these being were been make made like know need want gets goes take over same both'.split())
tok = lambda x: [w for w in re.findall(r"[a-z]+", x.lower()) if len(w) >= 4 and w not in STOP]

class Point(Agent):
    name = 'point'; owns = ['picture/points']
    about = 'When the picture has been still for a while and the voice says a word that is written on screen, underlines that word as it is spoken, the way a teacher taps the board. Only in still stretches, never over other text.'
    STILL = 5.0; EVERY = 3.5
    def cam(self, f, t):
        ks = f.picture['cam']; i = max([j for j, k in enumerate(ks) if k['t'] <= t] or [0]); k = ks[i]; p0 = ks[i - 1] if i else k
        p = min(1, (t - k['t']) / k['move']) if k['move'] else 1; p = max(0, p); p = 4 * p ** 3 if p < .5 else 1 - (-2 * p + 2) ** 3 / 2
        z = np.exp(np.log(p0['z']) + (np.log(k['z']) - np.log(p0['z'])) * p); return p0['x'] + (k['x'] - p0['x']) * p, p0['y'] + (k['y'] - p0['y']) * p, z
    def run(self, s, f):
        if not f.picture['cam']: return                      # sound only: no picture to point at
        els = [e for e in f.picture['els'] if e['kind'] == 'text' and e.get('world') and e['text']]; busy = sorted((e['t'], e['t'] + e['d']) for e in f.picture['els'] if e['on'])
        busy += [(c['t'], c['t'] + (c['move'] or 0)) for c in f.picture['cam']]; busy.sort(); pts = []; last = -99; used = {}
        import bisect; starts = [b[0] for b in busy]; ends = np.maximum.accumulate([b[1] for b in busy])
        for a, b, w, beat in s.doc['words']:
            i = bisect.bisect_right(starts, a) - 1; quiet_since = ends[i] if i >= 0 else 0.0; nxt = starts[i + 1] if i + 1 < len(starts) else 1e9
            if a - quiet_since < self.STILL or nxt - a < 0.6 or a - last < self.EVERY: continue
            k = tok(w)
            if not k: continue
            cx, cy, z = self.cam(f, a); vw, vh = 1280 / z, 720 / z; best = None
            for e in els:
                x, y, ww, hh = e['world']
                if e['t'] + e['d'] > a - 1.0 or (e.get('gone') and e['gone'] < a + 3) or used.get(e['id'], -99) > a - 25: continue
                if not (cx - vw / 2 + 20 < x and x + ww < cx + vw / 2 - 20 and cy - vh / 2 + 20 < y and y + hh + 14 < cy + vh / 2 - 10): continue
                tk = re.findall(r"[a-z]+", e['text'].lower())
                if k[0] not in tk: continue
                # underline only the word itself, by its share of the line (hand lettering is close to even)
                txt = e['text'].lower(); pos = txt.find(k[0]); x1 = x + ww * pos / max(1, len(txt)); x2 = x + ww * (pos + len(k[0])) / max(1, len(txt)); yy = y + hh * 0.86 + 5
                clash = any(o is not e and o['t'] < a + 3 and not (o.get('gone') and o['gone'] < a) and o['world'][0] < x2 + 4 and o['world'][0] + o['world'][2] > x1 - 4 and o['world'][1] + o['world'][3] * 0.25 < yy + 6 and o['world'][1] + o['world'][3] * 0.8 > yy - 4 for o in els)
                if clash: continue
                if best is None or e['size'] > best[0]['size']: best = (e, x1, x2, yy)
            if best:
                e, x1, x2, yy = best; used[e['id']] = a; last = a
                pts.append({'t': round(a, 3), 'd': round(max(0.25, min(0.5, b - a)), 3), 'hold': 2.5, 'x1': round(x1 - 3, 1), 'x2': round(x2 + 3, 1), 'y': round(yy, 1), 'sw': round(max(3, e['size'] / 11), 1), 'role': 'accent', 'region': e.get('region'),
                            'word': w, 'el': e['id'], 'reason': f"the voice says '{w}' while '{e['text'][:40]}' has been on a still board for {a - quiet_since:.0f} s"})
        self.say(s, 'picture/points', pts, f'{len(pts)} spoken words underlined on still boards')
