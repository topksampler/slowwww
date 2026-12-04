# Art (diagrams)

Turn script.json into scene.js: one big hand-drawn canvas, built piece by piece as the narration speaks. Read KIT.md for the API.

## Rules
- Plan the canvas first: one region per chapter or idea (`region('name', {x,y,w,h})`), laid out so the story reads left to right, top to bottom, and the final zoom-out shows the whole argument as one map.
- Each element appears when its words are spoken (`at(beatId, frac, seconds, shape, sfx)`). Nothing appears before the narration mentions it.
- Use colour roles, never hex: ink, quiet, accent, good, warn, note, arrow, edge (Look decides the actual colours). One role = one meaning for the whole episode; write the mapping at the top of scene.js as a comment.
- Labels are short (1 to 4 words). Text at least 24 world units at the zoom it is seen. Leave 40+ units between labels.
- Mark the big reveals with sfx 'reveal' (Sound turns these into soft notes). Strokes use 'sketch', words 'write'.
- Real data: if a beat shows numbers, they come from facts.json examples, computed.

## Composition and colour (added after Episode 1 draft)
- Use the whole page. Avoid putting every diagram in the centre of the frame. Use asymmetric layouts: a big diagram on the left third with notes running down the right, a tall stack on one side, an equation across the top and a worked example below it, margin notes, things drawn at a slight angle.
- Vary the scale: some shots are a single huge symbol, some are a dense full page.
- More colour: role colours for notation, plus warm highlighter marks (yellow, pink, mint) behind key terms, coloured margin notes, and filled shapes rather than only outlines.
- The teacher's hand shows (see 00b-persona.md): circle, underline and point at the symbol being talked about, at the moment it is said.
