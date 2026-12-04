#!/usr/bin/env python3
"""Variety director (departments/08-variety.md): a style genome per episode, plus an expectation curve.

  python3 variety.py WORKDIR [--seed N] [--history PATH] [--no-record]

Reads WORKDIR/script.json, timing.json (needed for times) and sound.json (hand-placed note cues = reveal slots).
Writes WORKDIR/genome.json  (music family, key, mode, bpm, progression, sections = chapter colours, sfx palette,
                             visual + structure suggestions)
       WORKDIR/surprise.json (drops, payoff lift, reveal notes as establish / break, small rests, visual hints)
and records the genome in studio/history.json (re-running for the same WORKDIR replaces its entry). A new genome
differs from the last 3 other episodes in music family, key, tempo band, drawing texture and note timbre.
"""
import sys, os, json, re, hashlib, argparse
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import music as M

TEXTURES = ['pencil', 'chalk', 'marker', 'brush']
TIMBRES = ['glass', 'wood', 'bell', 'kalimba', 'felt']
BANDS = [(56, 65), (66, 73), (74, 81), (82, 89), (90, 100)]
def band_of(bpm): return next(i for i, (a, b) in enumerate(BANDS) if bpm <= b or i == len(BANDS) - 1)
HIGHLIGHTERS = [  # trio for predict / compare / correct style roles, plus the teacher's pen
    {'name': 'classic', 'hl': ['#F6E27A', '#F4B6C2', '#BFE8D0'], 'pen': '#A8326E'},
    {'name': 'dusk', 'hl': ['#F9D29D', '#D9C2F0', '#B9DDF2'], 'pen': '#2E6F73'},
    {'name': 'citrus', 'hl': ['#E8F08A', '#F7B7A3', '#A8E6DF'], 'pen': '#8A3B12'},
    {'name': 'garden', 'hl': ['#FBE7A1', '#EFC1C9', '#CFE3B8'], 'pen': '#5B3E8C'},
    {'name': 'harbour', 'hl': ['#FFD8A8', '#C9D3F5', '#D4EDB2'], 'pen': '#1F4E79'},
]
INTROS = ['cold-open story', 'a wrong answer', 'a challenge', "a number that shouldn't be true"]
LEADS = ['heroSymbol', 'beforeAfter', 'stickyNotes', 'negativeSpace', 'thirds', 'diagonal', 'splitScreen', 'radial', 'cascade', 'marginConversation']
CAMERA = ['calm drifts', 'snappy cuts', 'slow push-ins']
TRANSITIONS = ['paper', 'air', 'none', 'page-turn']
LEGACY = {'music': {'family': 'lofi_ep', 'key': 'D', 'mode': 'major', 'bpm': 72}, 'sfx': {'texture': 'pencil', 'note_timbre': 'sine-tap'}}
EQ = re.compile(r'(_\{|\^T|_t\b|=\s*\[|\bS_|\(I -)')

def load(p, default=None):
    return json.load(open(p)) if os.path.exists(p) else default

def bootstrap_history(studio):
    """No history yet: record the earlier episodes, which all used the one fixed bed (lo-fi EP in D, pencil)."""
    h = []; ep = os.path.join(studio, 'episodes/')
    names = [x for x in os.listdir(ep) if os.path.exists(os.path.join(ep, x, 'sound.json'))]
    for name in sorted(names, key=lambda x: os.path.getmtime(os.path.join(ep, x, 'sound.json'))):
        snd = load(os.path.join(ep, name, 'sound.json'))
        if snd is None or os.path.exists(os.path.join(ep, name, 'genome.json')): continue
        g = json.loads(json.dumps(LEGACY)); g['music']['bpm'] = snd.get('music', {}).get('bpm', 76)
        h.append({'episode': name, 'legacy': True, **g})
    return h

# ---------------- genome ----------------
def pick(rng, options, avoid, weights=None):
    ok = [o for o in options if o not in avoid] or list(options)
    w = None if weights is None else np.array([weights[options.index(o)] for o in ok], float)
    return ok[rng.choice(len(ok), p=None if w is None else w / w.sum())]

def make_genome(rng, seed, recent, last):
    fams = list(M.FAMILIES)
    fam = pick(rng, fams, {h['music']['family'] for h in recent}); F = M.FAMILIES[fam]
    key = pick(rng, M.KEYS, {h['music']['key'] for h in recent})
    mode = pick(rng, ['major', 'dorian', 'lydian', 'minor'], {last['music'].get('mode')} if last else set(), [.35, .25, .2, .2])
    bands = {band_of(h['music']['bpm']) for h in recent}
    lo, hi = F['bpm']; cand = [b for b in range(lo, hi + 1) if band_of(b) not in bands] or list(range(lo, hi + 1))
    bpm = int(rng.choice(cand))
    prog = pick(rng, M.valid_progressions(mode), {last['music'].get('progression')} if last else set())
    tex = pick(rng, TEXTURES, {h['sfx']['texture'] for h in recent})
    tim = pick(rng, TIMBRES, {h['sfx']['note_timbre'] for h in recent})
    k = M.KEYS.index(key); safe = M.SAFE[mode]
    scale = [m for m in range(66, 92) if (m - k) % 12 in safe]
    hl = pick(rng, [h['name'] for h in HIGHLIGHTERS], {h.get('visual', {}).get('palette') for h in recent})
    return {
        'seed': seed,
        'music': {'family': fam, 'label': F['label'], 'key': key, 'mode': mode, 'bpm': bpm, 'tempo_band': list(BANDS[band_of(bpm)]),
                  'progression': prog, 'swing': round(float(rng.uniform(*F['swing'])), 3), 'humanise': round(float(rng.uniform(.5, .8)), 2),
                  'base_layers': F['base'], 'extra_layers': F['extras'],
                  'payoff_shape': pick(rng, ['step-up', 'full', 'strip'], {last.get('music', {}).get('payoff_shape')} if last else set(), [.5, .3, .2])},
        'sfx': {'texture': tex, 'note_timbre': tim, 'note_scale': scale,
                'signature': [int(x) for x in rng.choice([[0, 2], [1, 3], [2, 4], [0, 4], [4, 2]][:5])],
                'transition_family': pick(rng, TRANSITIONS, {last.get('sfx', {}).get('transition_family')} if last else set())},
        'visual': {'palette': hl, **{k2: v for k2, v in next(h for h in HIGHLIGHTERS if h['name'] == hl).items() if k2 != 'name'},
                   'camera_rhythm': pick(rng, CAMERA, {last.get('visual', {}).get('camera_rhythm')} if last else set()), 'note': 'suggestion for the look and camera departments'},
        'structure': {'intro_shape': pick(rng, INTROS, {last.get('structure', {}).get('intro_shape')} if last else set()),
                      'lead_layouts': [str(x) for x in rng.choice(LEADS, 3, replace=False)], 'note': 'suggestion for the writer and art departments'},
    }

# ---------------- the script, read as an expectation curve ----------------
def norm(w): return re.sub(r'[^a-z0-9]', '', w.lower())

def word_time(tm, phrase):
    """Seconds into the beat where the phrase's first word is spoken (None if not found)."""
    ws = [norm(w[0]) for w in tm['words']]; ph = [norm(p) for p in phrase.split() if norm(p)]
    for i in range(len(ws)):
        if ph and ws[i:i + len(ph)] == ph: return tm['words'][i][1], tm['words'][i + len(ph) - 1][1] + tm['words'][i + len(ph) - 1][2]
    return None

def analyse(script, timing):
    beats = script['beats']; tm = {t['id']: t for t in timing}; t0 = 0.0; out = []
    for i, b in enumerate(beats):
        T = tm[b['id']]; prev = beats[i - 1] if i else {}
        kind, score = None, 0.0
        if b.get('surprise'): kind, score = b['surprise'], 3.0
        elif '?' in prev.get('text', '') and prev.get('pause', 0) >= 1.0: kind, score = 'prediction', 2.0
        elif re.match(r'(one more thing|but here|plot twist)', b['text'].lower()) or 'twist' in b['id']: kind, score = 'twist', 2.0
        elif b.get('tone') == 'wow': kind, score = 'reveal', 2.2
        elif re.match(r'(name|payoff)', b.get('new_idea', '').lower()): kind, score = 'reveal', 1.5
        elif re.search(r'\b(hundreds|thousands|millions|billions|forever)\b', b['text'].lower()): kind, score = 'scale', 1.0
        payoff = 'payoff' in b['id'] or b.get('new_idea', '').lower().startswith('payoff')
        building = bool(EQ.search(b.get('show', ''))) and b.get('tone') != 'wow' and kind is None
        guard = building or b.get('tone') == 'careful' or b.get('new_idea', '').lower().startswith('definition')
        at = None
        for ph in b.get('emphasis', []):
            at = word_time(T, ph)
            if at: break
        out.append({'id': b['id'], 'i': i, 't': t0, 'dur': T['dur'], 'chapter': b.get('chapter'), 'kind': kind, 'score': score,
                    'payoff': payoff, 'building': building, 'guard': guard, 'tone': b.get('tone'), 'emph': at})
        t0 += T['dur']
    return out, t0

def sections_of(script, A):
    """Sections follow chapters; with fewer than 3 chapters, the beat-id prefixes (i-, r-, p-, ...) are the rooms."""
    chs = [a['chapter'] for a in A]; use = len(set(chs)) >= 3
    key = (lambda a: a['chapter']) if use else (lambda a: a['id'].split('-')[0])
    secs = []
    for a in A:
        if not secs or key(a) != secs[-1]['key']: secs.append({'key': key(a), 'beat': a['id'], 't': a['t'], 'beats': []})
        secs[-1]['beats'].append(a)
    merged = []
    for s in secs:  # rooms shorter than 12 s join the previous one
        dur = sum(b['dur'] for b in s['beats'])
        if merged and dur < 12: merged[-1]['beats'] += s['beats']
        else: merged.append(s)
    return merged

def chapter_colours(rng, G, secs):
    F = M.FAMILIES[G['music']['family']]; bpm0 = G['music']['bpm']
    st = {'layers': list(F['base']), 'bpm': bpm0, 'register': {}, 'relative': False}; out = []
    mel = [L for L, v in F['layers'].items() if v[1] in ('melody', 'quarters', 'broken8')]
    last_op = None
    for i, s in enumerate(secs):
        dense = sum(b['guard'] for b in s['beats']) > len(s['beats']) / 2
        if i == 0: op = 'start'
        else:
            ops = []
            extra = [L for L in F['extras'] if L not in st['layers']]
            if extra and len(st['layers']) < 3 and not dense: ops.append('add')
            if len(st['layers']) > 2 or (dense and len(st['layers']) > 1): ops.append('remove')
            if any(L in st['layers'] for L in mel): ops.append('register')
            if not (dense and st['bpm'] < bpm0): ops.append('tempo')
            ops.append('relative')
            if dense: ops = [o for o in ops if o in ('remove', 'tempo', 'register')] or ops
            ops = [o for o in ops if o != last_op] or ops
            op = str(rng.choice(ops))
        st = json.loads(json.dumps(st)); what = ''
        if op == 'add': L = [L for L in F['extras'] if L not in st['layers']][0]; st['layers'].append(L); what = f'+{L}'
        elif op == 'remove':
            L = [L for L in st['layers'] if L != F['base'][0]][-1]; st['layers'].remove(L); what = f'-{L}'
        elif op == 'register':
            L = next(L for L in mel if L in st['layers']); cur = st['register'].get(L, 0); st['register'][L] = 0 if cur else int(rng.choice([12, -12]) if F['layers'][L][2] < 70 else -12); what = f'{L} {st["register"][L]:+d}'
        elif op == 'tempo':
            if dense: target = bpm0 - 6  # dense rooms are slower, never faster
            elif st['bpm'] != bpm0: target = bpm0
            else: target = bpm0 + int(rng.choice([6, -6]))
            st['bpm'] = int(np.clip(target, max(54, F['bpm'][0] - 4), F['bpm'][1] + 4)); what = f'{st["bpm"]} bpm'
        elif op == 'relative': st['relative'] = not st['relative']; what = 'relative ' + ('minor' if G['music']['mode'] in ('major', 'lydian') else 'major') + (' on' if st['relative'] else ' off')
        last_op = op
        out.append({'beat': s['beat'], 'room': s['key'], 'change': op, 'what': what, 'dense': dense, **st})
    return out

def schedule(rng, G, A, total, sound, colours):
    F = M.FAMILIES[G['music']['family']]; ev = []; at = lambda a: (a['emph'][0] if a['emph'] else 0.0)
    # payoff lift: the last payoff beat (or the last reveal in the final quarter)
    pay = [a for a in A if a['payoff']] or [a for a in A if a['kind'] and a['t'] > total * .75]
    lift = pay[-1] if pay else None
    if lift:
        ev.append({'kind': 'lift', 'beat': lift['id'], 'offset': -0.25, 't': round(lift['t'] - 0.25, 3), 'shape': G['music']['payoff_shape'],
                   'transpose': 2 if G['music']['payoff_shape'] == 'step-up' else 0, 'why': 'payoff: the biggest change of the episode'})
    # music drops: the strongest unguarded reveals, about one strong break per 60-90 s, never more than 2 drops
    strong_max = max(1, int(round(total / 75))); n_drops = min(2, strong_max - (1 if lift else 0))
    cands = sorted([a for a in A if a['kind'] and not a['guard'] and not a['payoff'] and a['t'] + at(a) > 20
                    and (not lift or abs(lift['t'] - a['t']) > 25)], key=lambda a: (-a['score'], a['t']))
    drops = []
    for a in cands:
        if len(drops) >= n_drops: break
        if all(abs(a['t'] - d['t']) > 50 for d in drops): drops.append(a)
    drops.sort(key=lambda a: a['t']); sil = []
    added = set()
    for a in drops:
        off = max(0.0, at(a) - 0.05); t = a['t'] + off
        end = a['emph'][1] if a['emph'] else min(a['dur'], 2.0); hold = float(np.clip(end - off + 0.6, 1.2, 3.0))
        st = next((c for c in reversed(colours) if c['t'] <= t), colours[0]) if colours and 't' in colours[0] else None
        cur = st['layers'] if st else F['base']
        new = next((L for L in F['extras'] + list(F['layers']) if L not in cur and L not in added), None); added.add(new)
        keep = next((L for L in cur if F['layers'][L][0] in ('pad', 'felt', 'epiano')), cur[0])
        ev.append({'kind': 'drop', 'beat': a['id'], 'offset': round(off, 3), 't': round(t, 3), 'thin': round(float(rng.uniform(2.2, 3.6)), 2), 'hold': round(hold, 2),
                   'keep': keep, 'new_layer': new, 'why': f"{a['kind']} on '{a['id']}': music thins, silence on the line, back with {new}"})
        sil.append(t)
    # reveal notes: hand-placed note cues are the slots; establish, establish, break
    tl = {a['id']: a for a in A}
    slots = [c for c in sound.get('cues', []) if c['cue'] == 'note' and c['beat'] in tl]
    if not slots: slots = [{'beat': a['id'], 'frac': at(a) / a['dur']} for a in A if a['score'] >= 1.5 and not a['payoff']]
    variants = ['late-octave', 'silent-then-high', 'inverted', 'extra-step']; since = 0; last_break = None; last_t = -9
    sig = G['sfx']['signature']
    for c in slots:
        a = tl[c['beat']]; t = a['t'] + c.get('frac', 0) * a['dur']
        if t - last_t < 2.0: continue
        on_drop = next((d for d in ev if d['kind'] == 'drop' and d['beat'] == a['id']), None)
        if on_drop:
            role, var = 'break', 'with-return'; off = on_drop['offset'] + on_drop['hold'] + 0.05
        elif (since >= 2 or (since >= 1 and c is slots[-1] and last_break)) and a['score'] >= 1.5 and not a['guard']:
            role = 'break'; var = next(v for v in variants if v != last_break); off = c.get('frac', 0) * a['dur']
        else:
            role, var = 'establish', 'signature'; off = c.get('frac', 0) * a['dur']
        since = 0 if role == 'break' else since + 1
        if role == 'break': last_break = var
        ev.append({'kind': 'note', 'beat': a['id'], 'offset': round(off, 3), 't': round(a['t'] + off, 3), 'role': role, 'variant': var,
                   'gain': c.get('gain', .55), 'degrees': sig})
        last_t = a['t'] + off
    for c in sound.get('cues', []):
        if c['cue'] == 'chime' and c['beat'] in tl:
            a = tl[c['beat']]; ev.append({'kind': 'flourish', 'beat': a['id'], 'offset': round(c.get('frac', 0) * a['dur'], 3),
                                          't': round(a['t'] + c.get('frac', 0) * a['dur'], 3), 'gain': c.get('gain', .5)})
    # small prediction errors every 20-30 s in the calm stretches: a one-bar rest of the moving layer, or a visual hint
    marks = sorted([e['t'] for e in ev if e['kind'] in ('drop', 'lift') or (e['kind'] == 'note' and e['role'] == 'break')])
    t = 22.0; small = []
    movers = [L for L, v in F['layers'].items() if v[1] in ('broken8', 'broken16', 'ostinato', 'quarters', 'offbeat', 'offbeat2', 'melody', 'walk')]
    while t < total - 15:
        a = next((x for x in A if x['t'] <= t < x['t'] + x['dur']), None)
        if a and not a['guard'] and all(abs(t - m) > 10 for m in marks):
            off = round(t - a['t'], 3)
            if rng.random() < .6 and movers:
                ev.append({'kind': 'rest', 'beat': a['id'], 'offset': off, 't': round(t, 3), 'layer': str(rng.choice(movers)), 'dur': round(float(rng.uniform(1.8, 3.0)), 2),
                           'why': 'small break: the moving part skips a bar'})
            else:
                ev.append({'kind': 'visual', 'beat': a['id'], 'offset': off, 't': round(t, 3),
                           'suggest': str(rng.choice(['reverse the next camera move', 'let the drawing land 0.2 s before the word', 'an unexpected layout for this beat', 'hold the frame still one beat longer'])),
                           'why': 'small break for the camera / art department (sound does nothing here)'})
            small.append(t); marks.append(t); t += float(rng.uniform(20, 30))
        else: t += 3.0
    ev.sort(key=lambda e: e['t'])
    strong = sum(e['kind'] in ('drop', 'lift') for e in ev)
    return ev, {'strong_max': strong_max, 'strong': strong, 'drops': len(drops), 'small_target': int(total // 25), 'small': len(small),
                'note_breaks': sum(e['kind'] == 'note' and e['role'] == 'break' for e in ev)}

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('workdir'); ap.add_argument('--seed', type=int)
    ap.add_argument('--history', default=os.path.join(HERE, 'history.json')); ap.add_argument('--no-record', action='store_true')
    a = ap.parse_args(); d = os.path.abspath(a.workdir); ep = os.path.basename(d.rstrip('/'))
    script = load(os.path.join(d, 'script.json')); timing = load(os.path.join(d, 'timing.json')); sound = load(os.path.join(d, 'sound.json'), {})
    if not timing: raise SystemExit('variety.py needs timing.json (run the storyboard first)')
    seed = a.seed if a.seed is not None else int(hashlib.sha1(ep.encode()).hexdigest()[:6], 16)
    rng = np.random.default_rng(seed)
    hist = load(a.history)
    if hist is None: hist = bootstrap_history(HERE)
    others = [h for h in hist if h['episode'] != ep]; recent = others[-3:]; last = others[-1] if others else None
    G = make_genome(rng, seed, recent, last); G['episode'] = ep
    G['differs_from'] = [h['episode'] for h in recent]
    A, total = analyse(script, timing); secs = sections_of(script, A)
    cols = chapter_colours(rng, G, secs)
    for c, s in zip(cols, secs): c['t'] = round(s['t'], 3)
    G['music']['sections'] = cols
    ev, budget = schedule(rng, G, A, total, sound, cols)
    S = {'episode': ep, 'total': round(total, 3), 'budget': budget, 'events': ev,
         'guarded': [x['id'] for x in A if x['guard']], 'candidates': [{'beat': x['id'], 'kind': x['kind'], 'score': x['score']} for x in A if x['kind']],
         'note': 'times are recomputed by build.py from beat + offset, so a re-voiced episode keeps its breaks on the same words'}
    json.dump(G, open(os.path.join(d, 'genome.json'), 'w'), indent=1); json.dump(S, open(os.path.join(d, 'surprise.json'), 'w'), indent=1)
    if not a.no_record:
        entry = {'episode': ep, 'seed': seed, 'music': {k: G['music'][k] for k in ('family', 'key', 'mode', 'bpm', 'progression', 'payoff_shape')},
                 'sfx': {k: G['sfx'][k] for k in ('texture', 'note_timbre', 'transition_family')}, 'visual': {'palette': G['visual']['palette'], 'camera_rhythm': G['visual']['camera_rhythm']},
                 'structure': {'intro_shape': G['structure']['intro_shape']}}
        hist = others + [entry]; json.dump(hist, open(a.history, 'w'), indent=1)
    m = G['music']; s = G['sfx']
    print(f"{ep}: {m['label']}, {m['key']} {m['mode']}, {m['bpm']} bpm, {m['progression']}, payoff {m['payoff_shape']}; "
          f"{s['texture']} + {s['note_timbre']} notes; differs from {G['differs_from']}")
    for e in ev:
        if e['kind'] != 'visual': print(f"  {e['t']:7.2f}  {e['kind']:8} {e['beat']:12} {e.get('role', '')} {e.get('variant', '')} {e.get('new_layer') or e.get('shape') or e.get('layer') or ''}")
    print('  budget', budget)

if __name__ == '__main__': main()
