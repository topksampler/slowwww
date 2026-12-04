import os
import sys
import tempfile
import types

# Stub feel.music before importing feel.design (mix.py imports it at module top).
if 'feel.music' not in sys.modules:
    _m = types.ModuleType('feel.music')
    _m.music_under = lambda moment: False
    sys.modules['feel.music'] = _m

# taste.ledger reads TASTE_LEDGER at import time.
_LEDGER_DIR = tempfile.mkdtemp(prefix='taste-ledger-')
os.environ['TASTE_LEDGER'] = os.path.join(_LEDGER_DIR, 'ledger.json')

import numpy as np
import soundfile as sf
from scipy import signal

from feel.feet import tips, run as feet_run
from feel.hand import onsets, score as hand_score
from feel.design import air_top, tilt, put, Lib, SR, N
import feel.taste.ledger as G


SR_ = 48000


def _band_energy(sig, lo, hi, fs=SR_):
    m = sig.mean(1)
    b = signal.sosfilt(signal.butter(4, [lo, hi], 'bp', fs=fs, output='sos'), m)
    return float(np.sqrt((b ** 2).mean() + 1e-16))


def _band_db(sig, lo, hi, fs=SR_):
    return 20.0 * np.log10(_band_energy(sig, lo, hi, fs))


# --------------------------------------------------------------------------
# feet.tips
# --------------------------------------------------------------------------
def test_tips_empty_mask_returns_no_tips_without_raising():
    m = np.zeros((300, 400), bool)
    out, H = tips(m)
    assert out == []
    assert H == 0


def test_tips_four_legs_returns_four_tips_near_leg_ends():
    m = np.zeros((300, 400), bool)
    m[60:180, 150:250] = True                     # body
    leg_xs = (155, 175, 225, 245)
    for x in leg_xs:
        m[180:260, x:x + 4] = True                # upper leg
        m[260:285, x:x + 3] = True                # lower leg (ends at y=284)
    out, H = tips(m)
    xs = sorted(round(o[0]) for o in out)
    ys = [round(o[1]) for o in out]
    assert len(out) == 4
    assert H == 225
    for x in xs:
        assert any(abs(x - lx) <= 2 for lx in leg_xs)
    assert all(y == 284 for y in ys)


# --------------------------------------------------------------------------
# feet.run -- FINDING 1 (breaks output): crashes on empty / no-tip input
# --------------------------------------------------------------------------
def test_run_empty_mask_does_not_crash():
    """Finding 1: run() must not raise when no frame yields a tip.
    Currently raises ValueError (np.interp on empty sample points) at feel/feet.py:49."""
    import cv2
    d = tempfile.mkdtemp(prefix='feet-run-')
    maskf = os.path.join(d, 'm.npz')
    np.savez(maskf, f00001=np.zeros((120, 160), bool))
    cv2.imwrite(os.path.join(d, 'f00001.png'), np.zeros((120, 160), np.uint8))
    out = os.path.join(d, 'out.json')
    # would pass after the fix; fails today
    result = feet_run(maskf, d, out, fps=24.0)
    assert result is not None
    assert os.path.exists(out)


# --------------------------------------------------------------------------
# hand.onsets / hand.score
# --------------------------------------------------------------------------
def test_onsets_finds_clicks_within_5ms():
    n = int(SR_ * 2.0)
    x = np.zeros((n, 2), np.float32)
    targets = (0.5, 0.9, 1.3)
    for t in targets:
        i = int(t * SR_)
        click = 0.9 * np.exp(-np.arange(50) / 5.0).astype(np.float32)
        x[i:i + 50, 0] += click
        x[i:i + 50, 1] += click
    h = onsets(x, SR_, 0.0, 2.0, rel=0.2, gap=0.05)
    assert len(h) == 3
    for hi, t in zip(h, targets):
        assert abs(hi - t) < 0.005


def test_score_one_when_equal_and_drops_when_shifted():
    seen = [0.5, 0.9, 1.3]
    on, found, err = hand_score(list(seen), seen, 0.042)
    assert on == 1.0
    assert found == 1.0
    on2, found2, _ = hand_score([s + 0.15 for s in seen], seen, 0.042)
    assert on2 < 0.5
    assert found2 < 0.5


# --------------------------------------------------------------------------
# design.air_top / design.tilt / design.put
# --------------------------------------------------------------------------
def test_air_top_adds_energy_above_7k_and_makes_lr_differ():
    rng = np.random.default_rng(0)
    x = rng.standard_normal((SR_ // 2, 2)).astype(np.float32)
    y = air_top(x, seed=0, rel_db=-9.0)
    before = _band_energy(x, 7000, 16000)
    after = _band_energy(y, 7000, 16000)
    assert after > before
    assert np.abs(y[:, 0] - y[:, 1]).mean() > 0.0


def test_tilt_never_lowers_2_to_6k_band():
    rng = np.random.default_rng(0)
    n = SR_ // 2
    t = np.arange(n) / SR_
    low = np.stack([np.sin(2 * np.pi * 300 * t), 0.5 * np.sin(2 * np.pi * 700 * t)], 1)
    x = (low + 0.02 * rng.standard_normal((n, 2))).astype(np.float32)
    before = _band_energy(x, 2000, 6000)
    y = tilt(x, -5.0)
    after = _band_energy(y, 2000, 6000)
    assert after >= before - 1e-9


def test_put_does_not_raise_for_negative_or_past_end_times():
    rng = np.random.default_rng(0)
    bus = np.zeros((N, 2), np.float32)
    y = rng.standard_normal((4800, 2)).astype(np.float32)
    put(bus, y, -0.01, 1.0, 0.0)      # negative time
    put(bus, y, 200.0, 1.0, 0.0)      # past the end
    assert np.isfinite(bus).all()


# --------------------------------------------------------------------------
# design.Lib.takes -- FINDING 2 (wrong number): tilt applied 3x over-boosts
# --------------------------------------------------------------------------
def test_takes_tilt_lift_is_bounded_to_one_shelf():
    """Finding 2: the 2-6 kHz lift must stay near the documented 'at most 14 dB'
    single shelf, not the ~20-40 dB produced by applying tilt three times."""
    d = tempfile.mkdtemp(prefix='lib-')
    fs_in = 44100
    n = fs_in // 2
    t = np.arange(n) / fs_in
    low = np.stack([np.sin(2 * np.pi * 400 * t), np.sin(2 * np.pi * 400 * t)], 1)
    high = 0.01 * np.stack([np.sin(2 * np.pi * 4000 * t), np.sin(2 * np.pi * 4000 * t)], 1)
    x = (low + high).astype(np.float32)
    # stored at 44.1 kHz because Lib.takes resamples 160/147 (44.1k -> 48k)
    sf.write(os.path.join(d, 'step-0.flac'), x, fs_in, subtype='PCM_16')
    with open(os.path.join(d, 'meta.json'), 'w') as f:
        import json
        json.dump({'takes': {'step': [{'clap': 0.9, 'speech': 0.0, 'music': 0.0, 'i': 0}]}}, f)

    before = _band_db(x, 2000, 6000, fs=fs_in)
    y = Lib(d).takes('step')[0][0]
    after = _band_db(y, 2000, 6000, fs=SR_)
    lift = after - before
    assert lift <= 15.0, f"tilt applied 3x: lift {lift:.1f} dB exceeds one shelf"


# --------------------------------------------------------------------------
# taste.ledger
# --------------------------------------------------------------------------
def _fresh_ledger():
    return {'entries': []}


def test_ledger_add_react_score():
    L = _fresh_ledger()
    G.add(L, {'id': 'e1', 'tried': 'a', 'bet': 'good'})
    G.add(L, {'id': 'e2', 'tried': 'b', 'bet': 'fine'})
    G.add(L, {'id': 'e3', 'tried': 'c', 'bet': 'garbage'})
    G.add(L, {'id': 'e4', 'tried': 'd', 'bet': 'weak'})          # open (never answered)
    G.add(L, {'id': 'e5', 'tried': 'e'})                          # no bet
    G.react(L, 'e1', 'good', 'nice')
    G.react(L, 'e2', 'good', 'ok')
    G.react(L, 'e3', 'genius', 'no')
    G.react(L, 'e5', 'fine', 'meh')
    s = G.score(L)
    assert s['bets_answered'] == 3
    assert s['bets_right'] == 1          # e1 only
    assert s['within_one_step'] == 2     # e1 (0), e2 (1)
    assert s['mean_steps_off'] == round((0 + 1 + 4) / 3, 2)
    assert s['chance_right'] == round(3 / 5, 1)
    assert s['chance_within_one'] == round(3 * 13 / 25, 1)
    assert s['open_bets'] == 1           # e4
    G.save(L)                            # writes via TASTE_LEDGER (temp file)
    L2 = G.load()
    assert G.score(L2)['bets_right'] == 1


def test_ledger_line_tree_best():
    L = _fresh_ledger()
    G.add(L, {'id': 'a', 'tried': 'root'})
    G.add(L, {'id': 'b', 'tried': 'child', 'parent': 'a'})
    G.add(L, {'id': 'c', 'tried': 'sibling', 'parent': 'a'})
    G.add(L, {'id': 'd', 'tried': 'grandchild', 'parent': 'b'})
    G.react(L, 'a', 'good', '')
    G.react(L, 'b', 'weak', '')
    G.react(L, 'c', 'genius', '')
    G.react(L, 'd', 'fine', '')

    assert [e['id'] for e in G.line(L, 'd')] == ['a', 'b', 'd']
    assert [e['id'] for e in G.line(L, 'a')] == ['a']

    tree = G.tree(L)
    assert tree.index('a  [') < tree.index('+- b')
    assert tree.index('+- b') < tree.index('+- d')
    assert tree.index('+- d') < tree.index('+- c')  # d is b's child, c is a's second child
    assert '    +- d' in tree

    assert [e['id'] for e in G.best(L)] == ['c', 'a', 'd', 'b']
