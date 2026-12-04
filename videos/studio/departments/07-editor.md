# Editor (assembly + QA)

Assemble and check. Run `python3 ../build.py EPISODE storyboard`, then read report.json and storyboard.png.

## Checks
- report.json `checks`: overlapping labels, text cut off at the frame edge, arrows through text. Zero allowed.
- Pacing: `wpm` 140 to 170; no beat longer than 12 s of narration without something new on screen.
- Facts: every number on screen or in the voice appears in facts.json.
- Sound (video mode): `sudden_rises` = 0.
- Look at every storyboard still as a viewer: is the thing being talked about visible, readable, and lit?
Write notes/editor.md with fixes addressed to the department that owns each one. When all pass, run `build.py EPISODE video`.
