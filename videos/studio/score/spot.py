"""Analyst + Spotter + Placer.

Analyst (DeepSeek): every beat gets a role, a tension 0..1 and a music state (full / pad / out), and the script is cut into music sections.
Spotter (DeepSeek): picks sound words from the fixed VOCAB, each anchored to an exact word in the beat, with a reason.
Placer (code): turns anchors into times from the voice's word timing and enforces the rules (spacing, density, priority, no cue inside a word).
Output: score.json {beats: [...], sections: [...], cues: [{t, sound, beat, word, why}], dropped: [...]}"""
import json, re, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import llm

VOCAB = {  # sound word -> (meaning, when allowed). One meaning per sound for the whole series.
    'ask':   ('a question is posed to the viewer and they should predict', 'beats that ask the viewer to guess or predict; anchor on the LAST word of the question'),
    'land':  ('the answer lands', 'on the word that carries the answer of an earlier ask, or the key result of a reveal'),
    'wrong': ('a guess or a belief turns out wrong', 'only when the script says a guess or a common belief was wrong; anchor on the word that says so (No, not, wrong, actually)'),
    'run':   ('real program output appears on screen', 'only when a terminal or program output is shown; anchor on the first word about the run (terminal, compiles, run, prints)'),
    'fault': ('a real crash, compiler error or undefined behaviour shows up', 'only on an actual error, crash, segfault, or failing build; anchor on that word'),
    'place': ('a key object is placed on the board', 'at most once per beat, when one important box, card or arrow appears; anchor on the word naming it'),
    'recap': ('ideas click together', 'recap and payoff beats only; anchor on the word where the pieces join'),
    'turn':  ('a new chapter begins', 'only on the FIRST beat of a new chapter or section; anchor on its first word'),
}
PRIORITY = ['fault', 'land', 'ask', 'wrong', 'recap', 'turn', 'run', 'place']
ROLES = ['hook', 'name', 'promise', 'map', 'explain', 'predict', 'code-read', 'run', 'error', 'reveal', 'recap', 'teaser']

ANALYST = """You are the scene analyst for a teaching video's sound team. You read the whole script once and describe each beat.
For every beat return: id, role (one of %s), tension (0 to 1: how much the viewer is leaning in; predictions and errors are high, calm explanations low),
music: "full" (music plays normally), "pad" (only a soft held pad: use while code is read token by token or an equation is built), or "out" (silence: the one or two biggest reveals or a dramatic pause, rare).
Also cut the script into music sections of roughly 45 to 120 seconds that follow the lesson's chapters. Each section: from (beat id where it starts), mood (4 to 8 words of plain musical description, for example "curious, light, plucked, slowly building"), energy (0 to 1).
The video's arc should rise toward the payoff and settle at the end. JSON: {"beats": [...], "sections": [...]}""" % ROLES

SPOTTER = """You are the spotting editor of a teaching video. Sounds in this series are a language: each sound word has ONE meaning, and a viewer must never wonder whether a sound was a glitch.
Vocabulary (sound: meaning; when allowed):
%s
Rules: use a sound only when its meaning is literally true at that moment. Silence is the default. Aim for about one cue every 15 to 25 seconds overall, more in predict/reveal stretches, none during calm explanation.
An "ask" is normally answered by a "land" later (same or next beats). "fault" only on real errors.
Each cue: beat (id), sound, word (one exact word copied from that beat's text, the anchor), nth (1 if the word is the first occurrence in the beat, 2 for the second, ...), why (short).
JSON: {"cues": [...]}"""

def analyse(script, analysis_path=None):
    if analysis_path and os.path.exists(analysis_path): return json.load(open(analysis_path))
    beats = [{'id': b['id'], 'tone': b.get('tone'), 'text': b['text'], 'show': (b.get('show') or '')[:300]} for b in script['beats']]
    a = llm.chat('analyst', ANALYST, json.dumps({'title': script.get('title'), 'beats': beats}), max_tokens=20000)
    vocab = '\n'.join(f'- {k}: {m}; {w}' for k, (m, w) in VOCAB.items())
    roles = {b['id']: (b.get('role'), b.get('tension')) for b in a.get('beats', [])}
    beats2 = [dict(b, role=roles.get(b['id'], (None,))[0], tension=roles.get(b['id'], (None, None))[1]) for b in beats]
    s = llm.chat('spotter', SPOTTER % vocab, json.dumps({'beats': beats2}), max_tokens=20000)
    out = {'beats': a.get('beats', []), 'sections': a.get('sections', []), 'spots': s.get('cues', [])}
    if analysis_path: json.dump(out, open(analysis_path, 'w'), indent=1)
    return out

def norm(w):
    w = re.sub(r'[^a-z0-9]', '', w.lower())
    if w.isdigit():  # Whisper writes "24" where the script says "twenty four"
        import diction; w = diction.num(w).replace(' ', '')
    return w
PAIRS = {('ask', 'land'), ('wrong', 'land'), ('ask', 'wrong')}  # a question and its answer may sit close together

def place(analysis, timing, voice_words_spoken=None, min_gap=4.0, per_min=8, raw=False):
    """Anchors -> times. Each beat's own timing words (heard words from Whisper) locate the anchor."""
    starts, t = {}, 0.0
    for x in timing: starts[x['id']] = t; t += x['dur']
    total = t; T = {x['id']: x for x in timing}; cands, dropped = [], []
    for c in analysis['spots']:
        b = T.get(c.get('beat')); snd = c.get('sound')
        if not b or snd not in VOCAB: dropped.append(dict(c, reason='unknown beat or sound')); continue
        ws = b['words']; target = norm(c.get('word', '')); hits = [i for i, w in enumerate(ws) if norm(w[0]) == target]
        if not hits and target: hits = [i for i, w in enumerate(ws) if len(norm(w[0])) > len(target) and target in norm(w[0]) and w[0].strip()[:1].isdigit()]
        if not hits:  # the voice may say a variable differently ("ay"): fuzzy match on prefix
            hits = [i for i, w in enumerate(ws) if target and norm(w[0]).startswith(target[:4])]
        if not hits: dropped.append(dict(c, reason='anchor word not heard')); continue
        i = hits[min(len(hits), max(1, int(c.get('nth', 1) or 1))) - 1]; w0, st, du = ws[i]; t0 = starts[b['id']]
        if snd == 'ask': tt = t0 + st + du + 0.12       # in the pause after the question
        elif snd == 'turn': tt = t0 - 0.35              # in the gap before the chapter's first word
        elif snd == 'run': tt = t0 + st - 0.25
        else: tt = t0 + st - 0.04                       # lands with the word's first sound
        nxt = ws[i + 1][1] if i + 1 < len(ws) else None   # keep sustained cues out of the next word where we can
        cands.append({'t': round(max(0.0, tt), 3), 'sound': snd, 'beat': b['id'], 'word': w0, 'why': c.get('why', '')})
    if raw: return cands, dropped, total
    # rules: priority first, then time; min gap; density per rolling minute
    cands.sort(key=lambda c: (PRIORITY.index(c['sound']), c['t'])); kept = []
    for c in cands:
        near = [k for k in kept if abs(k['t'] - c['t']) < (1.5 if tuple(sorted((k['sound'], c['sound']), key=PRIORITY.index)[::-1]) in PAIRS or (k['sound'], c['sound']) in PAIRS or (c['sound'], k['sound']) in PAIRS else min_gap)]
        minute = [k for k in kept if abs(k['t'] - c['t']) < 30]
        if near: dropped.append(dict(c, reason=f"within {min_gap}s of {near[0]['sound']}")); continue
        if len(minute) >= per_min: dropped.append(dict(c, reason='density cap')); continue
        kept.append(c)
    kept.sort(key=lambda c: c['t'])
    return kept, dropped, total

def candidates(analysis, timing):
    """Every anchored proposal, no rules applied: the v2 auction decides. Adds tension from the analyst and a stable key."""
    cands, dropped, total = place(analysis, timing, raw=True)
    ten = {b['id']: b.get('tension', 0.5) for b in analysis.get('beats', [])}
    for c in cands: c['tension'] = float(ten.get(c['beat'], 0.5) or 0.5); c['key'] = f"{c['beat']}|{c['sound']}|{c['word']}"
    seen = {}; out = []
    for c in cands:
        if c['key'] not in seen: seen[c['key']] = 1; out.append(c)
    return out, dropped, total
