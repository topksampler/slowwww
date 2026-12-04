import json, os, time
HERE = os.path.dirname(__file__); PATH = os.environ.get('TASTE_LEDGER', os.path.join(HERE, 'ledger.json')); SCALE = ['garbage', 'weak', 'fine', 'good', 'genius']
def load(): return json.load(open(PATH))
def save(L): L['score'] = score(L); json.dump(L, open(PATH, 'w'), indent=1, ensure_ascii=False)
def get(L, i): return next((e for e in L['entries'] if e['id'] == i), None)
def answered(L): return [e for e in L['entries'] if e.get('his')]
def add(L, e):
    assert not get(L, e['id']), 'id already in the ledger: ' + e['id']; assert e.get('parent') is None or get(L, e['parent']), 'parent not in the ledger'
    e.setdefault('date', time.strftime('%Y-%m-%d')); e.setdefault('his', None); L['entries'].append(e); return e
def react(L, i, verdict, words):
    e = get(L, i); assert e, 'no such try'; assert verdict in SCALE, 'verdict must be one of ' + ' | '.join(SCALE); e['his'] = verdict; e['words'] = words; e['answered'] = time.strftime('%Y-%m-%d'); return e
def score(L):
    """how good the bets are, counted only on tries that had a bet BEFORE he answered. chance = picking a verdict at random."""
    b = [e for e in L['entries'] if e.get('bet') and e.get('his')]; d = [abs(SCALE.index(e['bet']) - SCALE.index(e['his'])) for e in b]
    return {'bets_answered': len(b), 'bets_right': sum(x == 0 for x in d), 'within_one_step': sum(x <= 1 for x in d), 'mean_steps_off': round(sum(d) / len(d), 2) if d else None,
            'chance_right': round(len(b) / 5, 1), 'chance_within_one': round(len(b) * 13 / 25, 1), 'open_bets': sum(1 for e in L['entries'] if e.get('bet') and not e.get('his'))}
def line(L, i):
    """a try's ancestry, oldest first"""
    out = []; e = get(L, i)
    while e: out.append(e); e = get(L, e.get('parent')) if e.get('parent') else None
    return out[::-1]
def tree(L):
    kids = {}
    for e in L['entries']: kids.setdefault(e.get('parent'), []).append(e)
    rows = []
    def walk(p, depth):
        for e in kids.get(p, []):
            v = e.get('his') or ('bet ' + e['bet'] if e.get('bet') else 'no bet'); rows.append('  ' * depth + ('+- ' if depth else '') + f"{e['id']}  [{v}{'' if e.get('his') else ', unheard'}{', mad' if e.get('mad') else ''}]"); walk(e['id'], depth + 1)
    walk(None, 0); return '\n'.join(rows)
def best(L):
    """what to build on: answered tries, best verdict first, newest first among equals"""
    return sorted(answered(L), key=lambda e: (-SCALE.index(e['his']), -L['entries'].index(e)))
