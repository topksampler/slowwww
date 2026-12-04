"""The bet. A reader that has seen only the director's past reactions says where a new try will land on his scale, and why. It is not told who made the try,
is not shown the try's own bet, and for a backtest is not shown the reaction it is asked to predict."""
import json, os
from director.llm import ask
from . import ledger as G
SYS = """You are the inner critic of a system that makes sound and music for film. One person, the director, judges its work by ear. You have the record of what was tried before and exactly what he said.
Your job: for a NEW try he has not heard, bet where it will land for him on this scale: garbage, weak, fine, good, genius.
Rules. Reason only from his recorded reactions and the measured facts given. He has punished: music that leads everything, sound not tied to what is seen, variety without a point of view, vague feeling labels, coarse or synthetic sound. He has rewarded: restraint, sound owed to what is visibly happening, one idea held with conviction, precision that comes from the system seeing. A pass on a meter is not a reason to expect praise. Be willing to say garbage, and willing to say genius; a critic that always says "fine" is useless. Say what he will most likely say FIRST, in his plain style.
Answer in JSON: {"bet": one word from the scale, "confidence": 0 to 1, "reason": one or two sentences, "he_will_say": a short sentence in his voice, "what_would_change_my_mind": one sentence}"""
def record(L, hide=None):
    rows = []
    gone = {hide} if hide else set()                                                      # a hidden try hides everything that descends from it too: those were made knowing his answer
    grew = True
    while grew:
        grew = False
        for e in L['entries']:
            if e.get('parent') in gone and e['id'] not in gone: gone.add(e['id']); grew = True
    for e in G.answered(L):
        if e['id'] in gone: continue
        rows.append({'tried': e['tried'], 'his_verdict': e['his'], 'his_words': e.get('words', ''), 'why_as_understood': e.get('why', '')})
    return rows
def bet(L, tried, facts=None, parent=None, hide=None, log=None):
    par = G.get(L, parent) if parent else None
    user = json.dumps({'record': record(L, hide), 'new_try': {'tried': tried, 'measured_facts': facts or 'none given', 'descends_from': ({'tried': par['tried'], 'his_verdict': par.get('his') if par['id'] != hide else None} if par else None)}}, ensure_ascii=False)
    r = ask(SYS, user, temperature=0.2, log=log, what='taste-critic'); assert r.get('bet') in G.SCALE, r; return r
def backtest(L, log=None):
    """leave one out: hide each reaction he gave, bet on it from the rest, compare. Tiny sample; it shows only whether the critic is better than a coin."""
    rows = []
    for e in G.answered(L):
        r = bet(L, e['tried'], parent=e.get('parent'), hide=e['id'], log=log); d = abs(G.SCALE.index(r['bet']) - G.SCALE.index(e['his'])); rows.append({'id': e['id'], 'his': e['his'], 'bet': r['bet'], 'steps_off': d, 'reason': r['reason']})
    n = len(rows); return {'n': n, 'right': sum(r['steps_off'] == 0 for r in rows), 'within_one': sum(r['steps_off'] <= 1 for r in rows), 'chance_right': round(n / 5, 1), 'chance_within_one': round(n * 13 / 25, 1), 'rows': rows}
