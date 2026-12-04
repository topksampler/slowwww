import sys, json, os, argparse
from . import ledger as G
LOG = os.path.join(os.path.dirname(__file__), 'costs.jsonl')
def main():
    a = argparse.ArgumentParser(); a.add_argument('cmd'); a.add_argument('args', nargs='*'); a.add_argument('--parent'); a.add_argument('--facts'); a.add_argument('--n', type=int, default=4); a.add_argument('--mad', type=int, default=1); o = a.parse_args(); L = G.load()
    if o.cmd == 'score': print(json.dumps(G.score(L), indent=1))
    elif o.cmd == 'tree': print(G.tree(L))
    elif o.cmd == 'backtest':
        from . import critic; r = critic.backtest(L, LOG); json.dump(r, open(os.path.join(os.path.dirname(G.PATH), 'backtest.json'), 'w'), indent=1)
        for x in r['rows']: print(f"  {x['id']:20s} he said {x['his']:8s} critic bet {x['bet']:8s} ({x['steps_off']} off)  {x['reason'][:110]}")
        print(f"right {r['right']}/{r['n']} (chance {r['chance_right']}), within one step {r['within_one']}/{r['n']} (chance {r['chance_within_one']})")
    elif o.cmd == 'try':
        from . import critic; facts = open(o.facts).read()[:4000] if o.facts else None; b = critic.bet(L, o.args[1], facts, o.parent, log=LOG)
        G.add(L, {'id': o.args[0], 'tried': o.args[1], 'parent': o.parent, 'bet': b['bet'], 'bet_confidence': b.get('confidence'), 'bet_reason': b['reason'], 'he_will_say': b.get('he_will_say')}); G.save(L); print(json.dumps(b, indent=1))
    elif o.cmd == 'react': G.react(L, o.args[0], o.args[1], o.args[2] if len(o.args) > 2 else ''); G.save(L); print(json.dumps(G.score(L), indent=1))
    elif o.cmd == 'next':
        from . import wild; out = wild.propose(L, o.args[0], o.n, o.mad, LOG); G.save(L)
        for e in out: print(f"\n{e['id']}  (from {e['parent']}{', MAD' if e['mad'] else ''})  bet: {e['bet']}\n  {e['tried']}\n  critic: {e['bet_reason']}")
    else: print(__doc__ or 'score | tree | backtest | try | react | next')
if __name__ == '__main__': main()
