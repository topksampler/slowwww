# TESTS.md

## Status of the 8 REVIEW.md findings

| # | Finding | Verdict | Evidence |
|---|---------|---------|----------|
| 1 | `feel/feet.py` `run()` crashes when no frame yields a tip | **fixed** | `feel/feet.py:49` now guards `if not any(obs): return [], obs, 0.0` before the `np.interp` that used to raise. `test_run_empty_mask_does_not_crash` PASSES. |
| 2 | `tilt` applied three times over-brightens | **fixed** | `feel/design.py:72` calls `tilt` once per take (`x = tilt(x, TILT[name]) if name in TILT else x`), no longer `for _ in range(3)`. `test_takes_tilt_lift_is_bounded_to_one_shelf` PASSES (lift <= 15 dB). |
| 3 | `keep` reset hard-sets `1`, undoing a re-voice's mute | **fixed** | The final pass now writes `keepbed` (`feel/design.py:172`), a separate mask; `keep` (zeroed by `mute` with fades) is never restored. Final product is `keep * keepbed` (`:173`), so a re-voiced run's mute holds. |
| 4 | take sample rate read and ignored | **fixed** | `feel/design.py:70` uses `sr`: `x if sr == SR else signal.resample_poly(x, SR//gcd(SR,sr), sr//gcd(SR,sr), axis=0)`. |
| 5 | written stems do not sum to the master | **fixed** | `feel/design.py:204` writes `fx2*g*lim`, `air*g*lim`, `music*g*lim`; `master = mix*lim` and `mix = (fx2+air+music)*g`, so the stems now sum to the master. |
| 6 | `max(2, want-1)` blocks a one-note statement | **fixed wrongly** | `feel/walk.py:58` is now `carried < max(min(2, want), want - 1)`. For `'00010'` (`want == 1`) this is `max(1, 0) == 1`, still requiring the single note to land on a footfall. The comment's own rule ("all its notes but one must have a footfall") requires 0 for a one-note statement, so it is still not *always* placeable. |
| 7 | `backtest()` does not hide descendants | **fixed** | `feel/taste/critic.py:10-20` `record()` now grows the `gone` set transitively over `parent` links and skips every descendant, not just `hide`. Verified by `test_backtest_hides_hidden_try_and_all_descendants` (PASSES). |
| 8 | `wild.py` LLM keys used without validation | **fixed** (missing keys) / **residual fragility** | `feel/taste/wild.py:17` now validates `id`/`idea`/`changes` (non-empty str) and `cast`/`forbidden` (list) and `continue`s. `test_propose_rejects_missing_keys` PASSES. Residual: a non-dict `tries` element still crashes (`AttributeError` at `t.get`) — see DEFECT 3 below. |

## New tests

`tests/test_where.py` (18 tests) and `tests/test_taste2.py` (2 tests) — **20/20 passing**.
`tests/test_defects.py` (3 tests) — **3 failing** (deliberate, they demonstrate defects).

Full run: **31 passed, 3 failed** (34 collected). `tests/test_review.py` still 11/11 passing.

## New defects found (feel/where.py and its design.py users)

1. **`feel/where.py:54` — `follow` collapses a stereo stem with `y.mean(1)` and loses level.** A stem that is already panned (e.g. a step placed hard-left by `put`: `L = s*sqrt(2), R = 0`) is averaged down to `s/sqrt(2)`, then re-panned, losing exactly 3 dB; a side-only stem (`L = -R`) is averaged to zero and nulled to silence. This contradicts the docstring "Level … are untouched". *Severity:* **wrong number** (silent level error, up to total null). *Test:* `test_follow_preserves_level_of_already_panned_stem` — fails with "-3.0 dB".

2. **`feel/where.py:52-53` — `follow` raises `IndexError` on a zero-length stem.** `nb = int(np.ceil(n / (block*SR)))` is `0` for `n == 0`, so `P` is a 1-D empty array and `P[:, 0]` raises "too many indices". *Severity:* **breaks output** (crash) on empty input; low likelihood (stems are full-length) but the edge-case contract ("none may raise") is violated. *Test:* `test_follow_zero_length_does_not_raise` — fails with `IndexError`.

3. **`feel/design.py:173` — the kept `object` stand-in is panned to `'llama'`.** The line `new[k] += WH.follow(kept, 'llama')` applies the llama's track to *every* part, including `object`, whose source is the electric fence (`SRC` maps `shock`→`electric fence`, used correctly in `sput`, but ignored here). A `shock`/`spark` hit (a `shot`, which is re-voiced without `mute`, so its stand-in is kept) therefore has its old fence attack panned to follow the llama instead of staying at the fence. *Severity:* **wrong number** (silent wrong pan when llama and fence are on opposite sides). Not unit-tested because it requires running `feel.design.main` (which reads `session.json`/`eye.json` from a hard-coded `paths.py` location); concrete trigger is a `session.json` clip `{'class':'shock','part':'object',...}` with `wheref` provided.

## The three things I am most sure of

1. `feel/where.py:54` `follow` uses `y.mean(1)`, so it drops 3 dB from a panned stem and nulls side-only content — measured, not assumed (a hard-left stem goes from 49.8 to 46.8 dB; `L=-R` goes to 0.0).
2. `feel/where.py:52` `follow` raises `IndexError` on a zero-length stem (`nb==0` makes `P` 1-D, then `P[:,0]`).
3. `feel/design.py:173` re-pans the kept `object` (fence) stand-in to the llama's position instead of the fence's, because it hard-codes `'llama'` while `sput` correctly uses `SRC.get(cls,'llama')`.
