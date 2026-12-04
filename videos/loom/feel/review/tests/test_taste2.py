import json

from feel.taste import critic, ledger as G, wild


def _ledger():
    return {'entries': []}


def test_backtest_hides_hidden_try_and_all_descendants(monkeypatch):
    L = _ledger()
    G.add(L, {'id': 'root', 'tried': 'ROOT TRIED'})
    G.add(L, {'id': 'child', 'tried': 'CHILD TRIED', 'parent': 'root'})
    G.add(L, {'id': 'grand', 'tried': 'GRAND TRIED', 'parent': 'child'})
    G.add(L, {'id': 'other', 'tried': 'OTHER TRIED'})
    G.react(L, 'root', 'good', '')
    G.react(L, 'child', 'fine', '')
    G.react(L, 'grand', 'weak', '')
    G.react(L, 'other', 'genius', '')

    prompts = []

    def fake_ask(system, user, **kw):
        prompts.append(json.loads(user))
        return {'bet': 'fine', 'confidence': 0.5, 'reason': 'r',
                'he_will_say': 'x', 'what_would_change_my_mind': 'y'}

    monkeypatch.setattr(critic, 'ask', fake_ask)
    critic.backtest(L)

    p = next(p for p in prompts if p['new_try']['tried'] == 'CHILD TRIED')
    tried_texts = [r['tried'] for r in p['record']]
    assert 'CHILD TRIED' not in tried_texts
    assert 'GRAND TRIED' not in tried_texts       # descendant of the hidden try
    assert 'ROOT TRIED' in tried_texts            # ancestor is still shown
    assert 'OTHER TRIED' in tried_texts


def test_propose_rejects_missing_keys(monkeypatch):
    L = _ledger()
    G.add(L, {'id': 'base', 'tried': 'BASE'})
    G.react(L, 'base', 'good', '')

    def fake_ask(system, user, **kw):
        return {'tries': [
            {'idea': 'no id', 'cast': ['a'], 'forbidden': [], 'changes': 'c',
             'parent': 'base'},                                    # missing 'id'
            {'id': 'bad-cast', 'parent': 'base', 'idea': 'x', 'cast': 'notalist',
             'forbidden': [], 'changes': 'c'},                     # cast not a list
        ]}

    monkeypatch.setattr(wild, 'ask', fake_ask)
    out = wild.propose(L, 'scene')
    assert out == []
