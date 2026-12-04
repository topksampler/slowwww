"""Failing tests for real defects found in feel/where.py (and one residual in
feel/taste/wild.py). Each test is marked with the file:line it indicts and is
expected to FAIL against the current code. See TESTS.md."""

import json
import os
import tempfile

import numpy as np

from feel.where import Where, SR
from feel.taste import ledger as G, wild


def _write_where(frames, shots=None):
    d = tempfile.mkdtemp(prefix='where-defect-')
    path = os.path.join(d, 'where.json')
    with open(path, 'w') as f:
        json.dump({'frames': frames}, f)
    return Where(path, shots=shots)


# --------------------------------------------------------------------------
# DEFECT 1 -- feel/where.py:54  `m = y.mean(1)` collapses a stereo stem to mono
# by AVERAGING the ears, so a stem that is already panned loses level (and a
# side-only stem is nulled to silence). The docstring promises "Level ... are
# untouched". Trigger: a mono source hard-panned left the way put() does it
# (L = s*sqrt(2), R = 0). Expected: <= ~1 dB change. Actual: -3 dB.
# --------------------------------------------------------------------------
def test_follow_preserves_level_of_already_panned_stem():
    frames = {f'{i:06d}': {'thing': [[0.1, 0.4, 0.3, 0.5], 0.9]} for i in range(1, 49)}
    w = _write_where(frames)
    rng = np.random.default_rng(0)
    s = rng.standard_normal(int(1.0 * SR)).astype(np.float32)
    stem = np.stack([s * np.sqrt(2), np.zeros_like(s)], 1)  # hard left, constant power
    out = w.follow(stem, 'thing')
    in_db = 10 * np.log10((stem ** 2).sum() + 1e-12)
    out_db = 10 * np.log10((out ** 2).sum() + 1e-12)
    assert out_db - in_db > -1.0, \
        f'follow changed level by {out_db - in_db:.1f} dB on a panned stem'


# --------------------------------------------------------------------------
# DEFECT 2 -- feel/where.py:52  `nb = int(np.ceil(n / (block*SR)))` is 0 for an
# empty input, so `P` becomes a 1-D empty array and `P[:, 0]` raises IndexError.
# Trigger: follow on a zero-length stem. Expected: an empty (0, 2) array, no raise.
# --------------------------------------------------------------------------
def test_follow_zero_length_does_not_raise():
    frames = {f'{i:06d}': {'thing': [[0.1, 0.4, 0.3, 0.5], 0.9]} for i in range(1, 49)}
    w = _write_where(frames)
    out = w.follow(np.zeros((0, 2), np.float32), 'thing')
    assert out.shape == (0, 2)


# --------------------------------------------------------------------------
# DEFECT 3 -- feel/taste/wild.py:17  the malformed-proposal guard dereferences
# `t.get(k)`, which raises AttributeError when a `tries` element is not a dict
# (e.g. a string), aborting the whole propose loop instead of skipping it.
# Trigger: an LLM reply whose "tries" contains a non-dict element. Expected: [].
# --------------------------------------------------------------------------
def test_propose_tolerates_non_dict_tries_element(monkeypatch):
    L = {'entries': []}
    G.add(L, {'id': 'base', 'tried': 'BASE'})
    G.react(L, 'base', 'good', '')

    monkeypatch.setattr(wild, 'ask', lambda *a, **k: {'tries': ['not-a-dict']})
    out = wild.propose(L, 'scene')
    assert out == []
