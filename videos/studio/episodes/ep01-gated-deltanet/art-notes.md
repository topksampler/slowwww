# Art notes: Episode 1, Gated DeltaNet

scene.js draws all 60 beats on one notebook page. Build checks: 0 issues (run with the draft per-beat camera.json).

## Map (world units, zoom 1 = 1280 x 720)
- Row 1 (y -1600..300): c1 (x -1800..1060), c2 page (x 1150..2650), c3 (x 2850..5450).
- Row 2 (y 700..2900): c4 (x -1800..1800), c5 (x 2000..5100), c6 (x 5300..7950).
- c2's derivation (erase softmax, regroup, fold, name) sits under the c1 attention sketch, at x -260..1060.
- The c1 hook (card stack + fixed 2x2 page) comes back at the end: c2-fold-stack, c6-payoff-q and c6-payoff all use it.
- The 128K and 1M bars go up to y -1990, past the top of c1-memory. That is deliberate ("runs off the page").

## Regions (one per beat, named after the beat, plus four extras)
Extras: `c2-page` (the whole c2 page), `c2-fold-stack` (the hook area for the second half of c2-fold), `c5-runs` (all three alpha runs), `c6-recap` (the whole map).

Use a **close** shot for: c1-question (push into the 2x2 page; the title "A matrix as a memory" is in its top margin), c2-outer, c3-formula, c4-eq-erase, c4-eq-write, c5-payoff, c6-payoff.
Use **medium** for most beats.
Use **wide** for: c1-memory and c1-box (the bars must visibly leave the frame at the top), c2-fold-stack, c4-reveal, c5-eq10 (the delta line slides down from the c5-two-halves box into the centre; keep both in frame), c6-child, c6-hybrid, c6-recap.

Specific beats:
- c2-fold: frame `c2-fold` at frac 0 for "= S_t". At about frac 0.4, cut or move to `c2-fold-stack`: the cards ghost one by one (frac 0.42 to 0.75), then an arrow goes from the stack to the fixed page.
- c2-erase-softmax: this is the c1 attention sketch. The camera "pans back" to it from the c2 page.
- c5-run-a05 and c5-run-a0: each region frames two neighbouring copies. `c5-runs` frames all three, if you prefer one held shot.
- c6-recap: sweep left to right over row 1, then row 2, or pull back to `c6-recap`. Order: card stack, 2x2 grid, colliding arrows (c3-quote), red error arrow and ochre dial (c4-beta), violet fading (c5-gate), boxed Eq. 10 (c5-eq10).
- c6-payoff-q / c6-payoff: back on the hook. Frame `c6-payoff` (the page plus Eq. 10 underneath it) close.

## Dim / spotlight suggestions
- c2-erase-softmax to c2-name: dim c1-staircase/quadruple so the derivation stands out next to the sketch.
- c5-payoff: spotlight `c5-payoff` only ("Eq. 10 alone").
- c6-payoff: spotlight `c6-payoff`. The ghosted bars stay dim anyway.
- The scene already fades some things itself (eraser ghosts, the stack folding, alpha fading the page). These fades multiply with any spotlight, so they need no extra work.

## For Look
- Roles used: key, value, beta, error, gate, ink, quiet, edge. One meaning each (see the header of scene.js). Lamps, haystack and layer boxes are ink or quiet, so ochre always means beta.
- The striped cells of the outer-product grids use value and key hatching at gap 13, with haloed numbers.
- "I" in the equations uses the title font (Newsreader), because Kalam's I reads like an l.

## Engine note
scene.js adds two small features by wrapping K.dimAt and K.setTime at load: per-element fade keyframes (used for erasing, ghosting and restoring) and slides (cards dropping, tracing sheets, the Eq. 10 line). Faded elements (opacity 0.5 or less) are left out of the overlap checks, like dimmed ones.

## Draft camera
camera.json in this folder is an art-department DRAFT: one medium key per beat on the region of the same name. It exists only to check the layout. The camera department should replace it.

## Small deviations from `show`
- c2-regroup: the parentheses do not physically slide. The regrouped line is written underneath, with a pencil arrow carrying q_t out.
- c3-formula: k stays blue and v stays green inside the error term. The error term's Σ, its brackets and its underbrace are red.
- c3-tilt / c4: "recomputed in place" means the old numbers fade and the new ones are written into the same cells.
- c5-run-a0: the "new topic" divider is redrawn next to the third copy, not moved there from c5-weak.
