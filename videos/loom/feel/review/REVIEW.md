# Review: film-sound pipeline

Severities: **breaks output** (crash / invalid result), **wrong number** (silent numeric error),
**fragile** (brittle to a real input, or a silent fallback / a check that can pass while broken), **style** (only when it hides a bug).

## Findings

### 1. `feel/feet.py:49` — `run()` crashes when no frame yields a tip — BREAKS OUTPUT
`vbs` is filled with `np.nan` for every row that has no observations. When *every* frame is
empty (an empty mask, a single frame, or an animal that never covers ≥200 px, so `tips()` returns
`[]`), `ok` is all `False` and
`np.interp(np.arange(len(obs)), np.where(ok)[0], vbs[ok])` is called with an empty `xp`/`fp`,
raising `ValueError: array of sample points is empty`. The `min(...)` at lines 51 and 68 would also
raise on the same input, but line 49 fires first.

Concrete input: `masks.npz` containing one key `f00001` whose array is `np.zeros((h, w), bool)`,
plus a matching `f00001.png` frame.

```python
run(maskf, frames_dir, out_json)   # -> ValueError
```

### 2. `feel/design.py:66` — `tilt` applied three times over-brightens takes — WRONG NUMBER
`Lib.takes` runs `for _ in range(3): x = tilt(x, TILT[name])`. `tilt` is *not* idempotent for dark
material: each call re-measures the 2–6 kHz vs 200–2 kHz gap and adds a shelf of up to 14 dB, so the
three calls can add ~20–40 dB of lift where the docstring promises "one shelf … at most 14 dB".

Concrete input: a library flac for a `TILT` class (e.g. `step`) that is a strong 400 Hz sine with a
4000 Hz sine 40 dB quieter. `Lib(dir).takes('step')` lifts the 2–6 kHz band ~20 dB; a single `tilt`
(plus the same `air_top`) lifts it only ~10 dB.

### 3. `feel/design.py:153-154` — the `keep` reset hard-sets `1`, undoing a re-voice's mute — FRAGILE
The final pass `keep[part][...] = 1` (hard assignment, not a `maximum`) restores the old stand-in
over the whole span of every `shot`/non-`MAP` clip. If such a clip overlaps a re-voiced
`steps`/`slice`/`bed` clip on the same part, the earlier `mute(part, ...)` (which zeroed `keep` with
fades) is overwritten, so the old audio the re-voice was supposed to replace comes back in the
overlap — new and old events play together (and the fades that prevented clicks are lost).

Concrete input: a `session.json` where a `body_thud` (`shot`) overlaps a `scramble` (`steps`) on the
same part.

### 4. `feel/design.py:64` — the take's sample rate is read and ignored — FRAGILE
`x, sr = sf.read(..., always_2d=True)` then unconditionally `resample_poly(x, 160, 147)` (the
44.1→48 kHz ratio). If a library flac is not 44.1 kHz the audio is speed/pitch-shifted with no
warning; `sr` is captured but never used.

### 5. `feel/design.py:184-185` — written stems do not sum to the master — FRAGILE
`master` is `peak_limit(mix)`, but the stems are written as `fx2*g`, `air*g`, `music*g` (the
*unlimited* sum). The per-sample limiter gain is never applied to the stems, so
`stems/effects + stems/air + stems/music != master` (unlike `feel/mix.py:107-110`, which multiplies
the stems by the limiter gain `gs`). Anyone recombining the stems gets a louder, un-clipped bus.

### 6. `feel/walk.py:57-58` — `max(2, want-1)` prevents a one-note statement from ever riding the feet — FRAGILE
The "carried" gate is `if carried < max(2, want - 1): on = []`. For the `'00010'` statement
(`want == 1`) this becomes `carried < 2`, which is always true, so `on` is always emptied and the
statement silently falls back to "at the pace of its walk". The comment's own rule ("all its notes
but one must have a footfall") says a one-note statement needs *zero* notes on footfalls and should
always be placeable.

### 7. `feel/taste/critic.py:11-15, 20-24` — `backtest()` does not hide descendants of the hidden try — FRAGILE
`record(L, hide)` removes only the entry whose `id == hide`, and `descends_from` shows the parent's
verdict. When the hidden entry is the *parent* of other answered tries, those children remain in the
record with their verdicts (and their `tried`/`keeps`/`bends` text was written *after* the parent's
verdict was known). A leave-one-out bet therefore leaks information about the hidden reaction
indirectly; the direct answer is hidden correctly, but the leave-one-out is not clean.

### 8. `feel/taste/wild.py:16-21` — LLM JSON keys are used without validation — FRAGILE
`t['id']`, `t['cast']`, `t['forbidden']`, `t['changes']`, `t['idea']` are indexed directly. A
malformed `tries` element (missing any of these, or a `tries` list without `id`) raises `KeyError`
and aborts the whole propose loop rather than skipping the bad proposal (the loop already skips
missing-parent / duplicate-id cases, but only *after* dereferencing `t['id']` in the `G.get` call).

## Checked and found sound (not defects)

- **`feel/taste/ledger.py:12-16` `score()` chance level.** "Within one step" = `|i-j| <= 1` on a
  5-step scale has 13 of 25 ordered pairs, so `chance_within_one = len(b) * 13/25` is correct; `chance_right = len(b)/5` is correct.
- **`feel/hand.py:20-28` self-proof.** For a systematic offset larger than `tol`, `score()` drops
  both the aligned and the shifted `on`, so `on - on2 >= .3` fails, and `found >= .9` (STEPS) catches
  the missing leading footfall. The 150 ms slide is sound for the expected cadence; the only blind
  spot is a footfall period near the slide+2·tol, which a llama walk does not reach.
