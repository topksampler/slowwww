"""Orchestra department, the composer. The director's reading in, a written score out: who plays which note, when, how loud, and why.

  compose(arc, reading, timeline, probe) -> score {grid, parts, cues}
timeline = {'duration', 'beats': [{'id', 'start', 'end', 'words': [[t0, t1, word], ...]}]}   (the voice as it was really said)

How a feeling becomes notes (one table, readable, changeable):
  valence  -> mode: bright major, in-between dorian, dark aeolian, darkest phrygian
  arousal  -> tempo, and how much the inner parts move
  tension  -> a pedal under changing chords, suspended and clouded harmony, cadences that do not close
  texture  -> which desks play at all (silence and solo are real choices)
  turning points -> the bar line is bent to land on the word: drop (floor falls away), sting, lift, land, hush
  themes   -> each idea has its own melody and solo instrument; it is stated in the breaths between phrases, so it answers the voice"""
import json, math, random, re
import numpy as np
from .read import EMOTIONS
MODES = {'major': [0, 2, 4, 5, 7, 9, 11], 'lydian': [0, 2, 4, 6, 7, 9, 11], 'dorian': [0, 2, 3, 5, 7, 9, 10], 'aeolian': [0, 2, 3, 5, 7, 8, 10], 'phrygian': [0, 1, 3, 5, 7, 8, 10]}
PROG = {'stable': [(0, ''), (3, ''), (0, ''), (4, '')], 'open': [(0, 'sus2'), (3, 'add9'), (5, ''), (4, 'sus4')], 'clouded': [(0, ''), (5, ''), (3, ''), (0, 'sus2')],
        'suspended': [(4, 'sus4'), (3, 'add9')], 'resolving': [(3, ''), (4, ''), (0, ''), (0, 'add9')], 'bright': [(0, ''), (4, ''), (5, ''), (3, 'add9')]}
PEDAL = {'clouded': 0, 'suspended': 4}           # the bass stays on this degree while the chords move above it
KEYSHIFT = {'home': 0, 'bright': 2, 'dark': -2, 'far': 3, 'return': 0}
DYN = {'pp': 34, 'p': 48, 'mp': 62, 'mf': 76, 'f': 92, 'ff': 108}
PADS = {'silence': [], 'solo': [], 'chamber': ['violas', 'cellos', 'basses'], 'strings': ['violins1', 'violins2', 'violas', 'cellos', 'basses'],
        'winds': ['flute', 'oboe', 'clarinet', 'bassoon'], 'full': ['violins1', 'violins2', 'violas', 'cellos', 'basses', 'flute', 'oboe', 'clarinet', 'bassoon', 'horns']}
HOME = {'violins1': 76, 'violins2': 69, 'violas': 62, 'cellos': 50, 'basses': 38, 'flute': 81, 'oboe': 72, 'clarinet': 65, 'bassoon': 45, 'horns': 57, 'trombones': 50, 'trumpets': 67}
BASS = ('basses', 'bassoon')
# a theme's shape, in scale steps from the key note, and its rhythm in beats. Written in steps so it darkens or brightens with the mode.
CONTOUR = {'circling': ([0, 1, 0, -1, 0, 2, 1, 0], [.5, .5, .5, .5, .5, .5, .5, 1.5]), 'falling': ([4, 2, 1, 0], [2, 1, 1, 3]), 'rising': ([0, 2, 4, 7, 4, 7, 8], [.5, .5, .5, .5, .5, .5, 2]),
           'arch': ([0, 1, 4, 3, 1], [1, 1, 2, 1, 3]), 'valley': ([4, 2, 0, 2, 4], [1, 1, 2, 1, 2])}
SOLO = [('cello', 'solo_cello', 50), ('piano', 'piano', 50), ('violin', 'solo_violin', 74), ('horn', 'horn', 57), ('flute', 'flute', 74), ('oboe', 'oboe', 69), ('clarinet', 'clarinet', 62), ('harp', 'harp', 62)]
HINT = {'solo_cello': 'clarinet', 'piano': 'harp', 'solo_violin': 'flute', 'horn': 'oboe', 'flute': 'harp', 'oboe': 'clarinet', 'clarinet': 'harp', 'harp': 'piano'}

def mode_of(o):
    v, t = o['valence'], o['tension']
    if v >= .25: return 'lydian' if o['emotion'] in ('wonder', 'delight') and o['music'].get('harmony') == 'bright' else 'major'
    if v >= -.2: return 'dorian'
    return 'phrygian' if v < -.5 and t >= .7 else 'aeolian'
def pitch(deg, tonic, mode): return tonic + 12 * (deg // 7) + MODES[mode][deg % 7]
def chord(d, q, tonic, mode):
    """Pitch classes of a chord built on scale step d, from the notes of the mode itself."""
    steps = {'': [0, 2, 4], 'sus4': [0, 3, 4], 'sus2': [0, 1, 4], 'add9': [0, 2, 4, 8], '7': [0, 2, 4, 6]}[q]
    return [pitch(d + k, tonic, mode) % 12 for k in steps]
def near(pcs, target, lo, hi, avoid=()):
    c = [p for p in range(lo, hi + 1) if p % 12 in pcs and p not in avoid] or [p for p in range(lo, hi + 1) if p % 12 in pcs]
    return min(c, key=lambda p: abs(p - target))

class Grid:
    """Musical time laid over real time. Between two anchors the tempo is steady; at every anchor a bar begins."""
    def __init__(self): self.t = []; self.bar = []; self.pos = []; self.beat = []
    def span(self, a, b, bpm, bid):
        q = 60.0 / bpm; n = max(2, int(round((b - a) / q)))
        for i in range(n):
            self.t.append(a + (b - a) * i / n); self.pos.append(i % 4); self.beat.append(bid)
            self.bar.append((self.bar[-1] + 1 if self.bar else 0) if i % 4 == 0 else self.bar[-1])
    def close(self, end): self.t.append(end)
    def at(self, x):
        """Time of grid position x (may be fractional)."""
        x = max(0.0, min(len(self.t) - 1.0001, x)); i = int(x); return self.t[i] + (self.t[i + 1] - self.t[i]) * (x - i)
    def index(self, t): return int(np.clip(np.searchsorted(self.t, t + 1e-6) - 1, 0, len(self.t) - 2))
    def next(self, t): return int(np.clip(np.searchsorted(self.t, t - .12), 0, len(self.t) - 2))

def compose(arc, reading, tl, probe=None, home=50, seed=7):
    rng = random.Random(seed); R = [dict(reading[b['id']], **b) for b in tl['beats']]; cues = []; G = Grid()
    chap = {c['id']: c for c in arc.get('chapters', [])}; themes = {t['id']: t for t in arc['themes']}
    # ---- 1. time: bend the bars so they land on the turning points ----
    for o in R:
        o['hits'] = [h for h in o['hits'] if h.get('t') is None or h['t'] < tl['duration'] - 1.5]      # an accent in the last moment of a scene has no room to sound
        W = o['words']; o['bpm'] = 56 + 60 * o['arousal']; o['mode'] = mode_of(o); o['tonic'] = home + KEYSHIFT.get(chap.get(o['chapter'], {}).get('key_relation'), 0)
        for h in o['hits']:
            if 't' not in h: h['t'] = W[min(h['word'], len(W) - 1)][0]          # the hit lands as its last word begins (a film hit already carries its measured time)
        hs = sorted([h for h in o['hits']], key=lambda h: h['t']); anchors = [o['start']]
        for h in hs:
            if h['t'] - anchors[-1] > 1.6 and o['end'] - h['t'] > 0.8: anchors.append(h['t']); h['on_bar'] = True
        anchors.append(o['end'])
        for a, b in zip(anchors, anchors[1:]): G.span(a, b, o['bpm'], o['id'])
    G.close(tl['duration']); N = len(G.t) - 1; by = {o['id']: o for o in R}
    # ---- 2. harmony: one chord a bar ----
    bars = []; k = 0; last = None
    for i in range(N):
        if G.pos[i] == 0:
            o = by[G.beat[i]]; lab = o['music'].get('harmony') if o['music'].get('harmony') in PROG else 'stable'
            k = 0 if lab != last else k + 1; last = lab; d, q = PROG[lab][k % len(PROG[lab])]
            bars.append({'i': i, 'beat': o['id'], 'deg': d, 'q': q, 'label': lab})
    for b, nb in zip(bars, bars[1:] + [{'i': N}]): b['j'] = nb['i']; b['t0'] = G.t[b['i']]; b['t1'] = G.t[b['j']]
    for o in R:
        for h in o['hits']:
            if not h.get('on_bar'): continue
            b = min(bars, key=lambda b: abs(b['t0'] - h['t']))
            if h['kind'] == 'land': b['deg'], b['q'] = 0, ''; b['why'] = 'lands on the key note at "%s"' % h['quote']
            if h['kind'] == 'lift': b['deg'], b['q'] = (0, 'add9') if o['valence'] > 0 else (5, ''); b['why'] = 'opens up at "%s"' % h['quote']
    # ---- 3. where the music must be silent ----
    quiet = []
    for o in R:
        for h in o['hits']:
            if h['kind'] == 'drop': quiet.append([h['t'], o['end'] - .05, 'drop', h]); cues.append({'t': h['t'], 'what': 'drop', 'why': f'everything stops on "{h["quote"]}": {h.get("why", "")}'})
            if h['kind'] == 'hush': quiet.append([h['t'] - .25, min(o['end'], h['t'] + 4 * 60 / o['bpm']), 'hush', h]); cues.append({'t': h['t'], 'what': 'hush', 'why': f'the orchestra holds its breath for "{h["quote"]}"'})
    parts = {}
    def part(desk, name=None): return parts.setdefault(name or desk, {'desk': desk, 'notes': [], 'expr': [], 'why': []})
    def note(desk, t, d, p, v, name=None, hum=.012):
        part(desk, name)['notes'].append([max(0.0, t + rng.gauss(0, hum)), max(.08, d), int(p), int(np.clip(v + rng.gauss(0, 4), 8, 127))])
    # ---- 4. the pads: who holds the harmony ----
    prev = {}
    for b in bars:
        o = by[b['beat']]; m = o['music']; desks = list(PADS.get(m['texture'], [])); v = DYN[m['dynamic']]; pcs = chord(b['deg'], b['q'], o['tonic'], o['mode'])
        root = pitch(b['deg'], o['tonic'], o['mode']) % 12; ped = PEDAL.get(b['label']); bassp = pitch(ped, o['tonic'], o['mode']) % 12 if ped is not None and o['tension'] >= .4 else root
        if m['texture'] == 'solo' and o['tension'] >= .5: desks = ['basses']                       # one held note under a solo: the floor that makes it uneasy
        if m['texture'] == 'full' and m['dynamic'] in ('f', 'ff'): desks += ['trombones', 'trumpets']
        used = []
        for dk in desks:
            if dk in BASS: p = near([bassp], prev.get(dk, HOME[dk]), HOME[dk] - 7, HOME[dk] + 7)
            elif dk == 'cellos': p = near([root, pcs[-1 if len(pcs) < 4 else 2]], prev.get(dk, HOME[dk]), HOME[dk] - 7, HOME[dk] + 9)
            else: p = near(pcs, prev.get(dk, HOME[dk]), HOME[dk] - 8, HOME[dk] + 8, used)
            used.append(p); prev[dk] = p; note(dk, b['t0'], b['t1'] - b['t0'] + .12, p, v - (10 if dk in BASS else 0), hum=.02)
        mo = m.get('motion', 'still'); bt = [G.t[i] for i in range(b['i'], b['j'])]; q = (b['t1'] - b['t0']) / max(1, len(bt))
        if m['texture'] in ('silence',): continue
        lowroot = near([bassp], 38, 31, 43)
        if mo == 'pulse':                                                       # a heartbeat in the low strings
            for n_, t in enumerate(bt):
                if n_ % 2 == 0: note('basses_pizz', t, q, lowroot, v - 6)
                elif m['texture'] != 'solo': note('cellos_pizz', t, q, near([pcs[2 % len(pcs)]], 50, 43, 57), v - 14)
        if mo == 'flowing':                                                     # the harp keeps it moving
            tones = sorted(near([pc], 62 + 5 * n_, 50, 86) for n_, pc in enumerate(pcs + pcs[:2])); pat = tones + tones[-2:0:-1]
            for n_ in range(len(bt) * 2): note('harp', b['t0'] + n_ * q / 2, q * 1.5, pat[n_ % len(pat)], v - 16 + (6 if n_ % 4 == 0 else 0), hum=.008)
        if mo == 'driving':
            tones = [near([pc], 64, 57, 72) for pc in pcs[:3]]
            for n_ in range(len(bt) * 2):
                note('violas_pizz', b['t0'] + n_ * q / 2, q / 2, tones[n_ % 3], v - 10 + (10 if n_ % 2 == 0 else 0), hum=.006)
                if n_ % 2 == 0: note('violins2_pizz', b['t0'] + n_ * q / 2, q / 2, tones[(n_ // 2 + 1) % 3] + 12, v - 14, hum=.006)
            for n_, t in enumerate(bt): note('basses_pizz', t, q, lowroot, v - 2 + (8 if n_ == 0 else 0))
            if m['dynamic'] in ('f', 'ff'): note('timpani', b['t0'], 1.0, near([bassp], 42, 36, 48) - 12, v - 10, hum=.004)
    # ---- 5. the themes: stated in the breaths, so the melody answers the voice ----
    stated = set()
    for o in R:
        m = o['music']; th = themes.get(m.get('theme')); use = m.get('use', 'state')
        if not th or use == 'absent' or m['texture'] == 'silence': continue
        desk, base = next(((d, b) for key, d, b in SOLO if key in th['instrument'].lower()), ('clarinet', 62))
        degs, rh = CONTOUR.get(th['contour'], CONTOUR['arch']); degs = list(degs); rh = list(rh)
        if use == 'hint' and th['id'] in stated: desk = HINT.get(desk, desk); degs, rh = degs[:max(3, len(degs) // 2)], rh[:max(3, len(degs) // 2)]; rh[-1] = 2
        if use == 'twist': degs = [-d for d in degs]
        count = {'hint': 1, 'state': 2, 'develop': 3, 'twist': 2}.get(use, 2) + (1 if m['texture'] == 'solo' else 0)
        W = o['words']; ends = [(W[i][1], W[i + 1][0] - W[i][1]) for i in range(len(W) - 1) if W[i + 1][0] - W[i][1] >= .4]
        slots = [(o['start'], 9.0)] + ends + ([(W[-1][1], o['end'] - W[-1][1])] if W and o['end'] - W[-1][1] > 1.0 else [])
        if not W: slots += [(b['t0'], 1.0 - .01 * n_) for n_, b in enumerate(bars) if b['beat'] == o['id'] and b['t0'] > o['start'] + 1][::2]     # nobody speaks: the melody may go on, every second bar
        q = 60 / o['bpm']; length = sum(rh) * q; chosen = []
        for t, gap in sorted(slots, key=lambda s: -s[1]):
            gi = G.next(t); t0 = G.t[gi]
            if any(abs(t0 - c) < length + q for c in chosen) or any(a - length * .6 < t0 < z for a, z, _, _ in quiet) or t0 + length * .5 > o['end']: continue
            chosen.append(t0)
            if len(chosen) >= count: break
        v = DYN[m['dynamic']] + 8
        for n_, t0 in enumerate(sorted(chosen)):
            gi = G.next(t0); x = 0.0; shift = 2 * n_ if use == 'develop' else 0
            for d, r in zip(degs, rh):
                p = pitch(d + shift, base + (o['tonic'] - home), o['mode']); ts = G.at(gi + x); te = G.at(gi + x + r)
                note(desk, ts, (te - ts) * (1.02 if r >= 1 else .92), p - (12 if desk == 'flute' else 0), v + (6 if x == 0 else 0), name='theme_' + desk, hum=.015); x += r
            cues.append({'t': t0, 'what': f"theme '{th['id']}' on {desk.replace('_', ' ')}", 'why': f"{use}: {th['stands_for']} ({o['emotion']})"})
        stated.add(th['id'])
    # ---- 6. the turning points ----
    for o in R:
        for h in o['hits']:
            t = h['t']; s = float(h.get('strength', .6)); root = pitch(0, o['tonic'], o['mode']) % 12; low = near([root], 38, 31, 43); dark = o['valence'] < 0
            b = min(bars, key=lambda b: abs(b['t0'] - t)) if h.get('on_bar') else None; croot = pitch(b['deg'], o['tonic'], o['mode']) % 12 if b else root
            if h['kind'] == 'drop':
                note('bass_drum', t, 1.5, 48, 70 + 45 * s, hum=.003); note('timpani', t, 1.5, near([root], 40, 36, 48) - 12, 60 + 50 * s, hum=.003)
                note('basses_pizz', t, 1.2, low, 80 + 40 * s, hum=.004); note('piano', t, 1.4, near([root], 31, 28, 39), 60 + 40 * s, hum=.004)
            elif h['kind'] == 'sting':
                tones = [0, 1, 6] if dark else [0, 7, 14]
                for dk, off, reg in (('basses_pizz', 0, 38), ('cellos_pizz', 0, 48), ('violas_pizz', tones[1], 60), ('violins2_pizz', tones[2], 67), ('violins1_pizz', tones[1] + 12, 76)):
                    note(dk, t, .6, near([(croot + off) % 12], reg, reg - 6, reg + 6), 66 + 30 * s, hum=.005)
                note('piano', t, 1.2, near([croot], 36, 30, 41), 54 + 32 * s, hum=.004)
                if s >= .7: note('timpani', t, 1.0, near([croot], 42, 36, 48) - 12, 50 + 34 * s, hum=.003)
                cues.append({'t': t, 'what': 'sting', 'why': f'{"a sour" if dark else "an open"} plucked chord on "{h["quote"]}": {h.get("why", "")}'})
            elif h['kind'] == 'lift':
                if s >= .6: note('timpani', t - 1.42, 1.5, near([croot], 43, 36, 48) + 60, 50 + 50 * s, name='timpani_roll', hum=.002)
                sc = [pitch(d, o['tonic'] + 12, o['mode']) for d in range(0, 15)]; g = sc[-10:] if s >= .5 else sc[-6:]; step = min(.07, .55 / len(g))
                for n_, p in enumerate(g): note('harp', t - step * (len(g) - n_), .5, p, 44 + 3 * n_, hum=.004)
                note('harp', t, 2.0, near([croot], 74, 67, 86), 92, hum=.004); note('harp', t, 2.0, near([croot], 62, 55, 67), 84, hum=.004); note('harp', t, 2.0, near([(croot + 7) % 12], 67, 62, 74), 80, hum=.004)
                note('piano', t, 2.5, near([croot], 43, 38, 50), 68 + 20 * s, hum=.004)
                cues.append({'t': t, 'what': 'lift', 'why': f'swell and harp run into "{h["quote"]}": {h.get("why", "")}'})
            elif h['kind'] == 'land':
                note('piano', t, 3.0, near([root], 38, 33, 45), 56 + 26 * s, hum=.004); note('piano', t, 3.0, near([root], 50, 45, 57), 50 + 20 * s, hum=.004)
                note('basses_pizz', t, 1.5, low, 66 + 30 * s, hum=.004); note('harp', t, 2.0, near([(root + 7) % 12], 57, 50, 64), 60, hum=.004)
                cues.append({'t': t, 'what': 'land', 'why': f'the bass arrives on the key note at "{h["quote"]}": {h.get("why", "")}'})
    # ---- 7. silence is cut in last, so nothing written above can break it ----
    perc = ('bass_drum', 'timpani', 'basses_pizz', 'piano')
    for name, p in parts.items():
        keep = []
        for n in p['notes']:
            s0, d, pt, v = n; dead = False
            for a, z, kind, h in quiet:
                if kind == 'drop' and abs(s0 - a) < .06 and p['desk'] in perc: continue        # the drop's own thud
                if a <= s0 < z: dead = True
                elif s0 < a < s0 + d: d = a - s0 - .02
            if not dead and d > .05: keep.append([s0, d, pt, v])
        p['notes'] = sorted(keep)
    # ---- 8. the swell: every desk breathes with the feeling ----
    pts = [[0.0, .5]]
    for o in R:
        a0 = .55 + .4 * o['arousal']; a1 = .55 + .4 * (.5 * o['arousal'] + .5 * EMOTIONS[o['toward']][1]) if o['toward'] != o['emotion'] else a0
        pts += [[o['start'] + .3, a0], [o['end'] - .3, a1]]
        for h in o['hits']:
            if h['kind'] == 'lift': pts += [[h['t'] - 1.8, a0 * .8], [h['t'] - .05, 1.0], [h['t'] + 2.5, a1]]
            if h['kind'] == 'hush': pts += [[h['t'] - 1.8, a0], [h['t'] - .3, .12]]
    pts = sorted([p for p in pts if p[0] >= 0]); grid = np.arange(0, tl['duration'], .1); curve = np.clip(np.interp(grid, [p[0] for p in pts], [p[1] for p in pts]), .1, 1)
    for name, p in parts.items():
        if (probe or {}).get(p['desk'], {}).get('sustains'): p['expr'] = [[round(float(t), 2), round(float(v), 3)] for t, v in zip(grid, curve)]
    for o in R:
        m = o['music']; cues.append({'t': o['start'], 'what': f"{o['id']}: {o['emotion']}" + (f" to {o['toward']}" if o['toward'] != o['emotion'] else ''),
            'why': f"{o['mode']} at {o['bpm']:.0f} bpm, {m['texture']} {m['dynamic']}, {m.get('motion')}, harmony {m.get('harmony')}. {o.get('feel', '')}"})
    parts = {k: v for k, v in parts.items() if v['notes']}
    return {'grid': {'t': [round(x, 3) for x in G.t], 'pos': G.pos, 'beat': G.beat}, 'bars': bars, 'parts': parts, 'cues': sorted(cues, key=lambda c: c['t']), 'quiet': [[a, z, k] for a, z, k, _ in quiet],
            'beats': [{'id': o['id'], 'start': o['start'], 'end': o['end'], 'mode': o['mode'], 'tonic': o['tonic'], 'bpm': round(o['bpm'], 1), 'hits': [{'t': h['t'], 'kind': h['kind'], 'quote': h['quote'], 'on_bar': bool(h.get('on_bar'))} for h in o['hits']]} for o in R]}
