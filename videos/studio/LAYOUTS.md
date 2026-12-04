# Layouts: the studio's page design system

How we place things on the page. Nineteen named layouts, one type scale, and the rules for how information enters, stays and leaves. Every layout exists as code in `layouts.js` (API at the end of KIT.md) and is drawn once, with real Gated DeltaNet content, in `episodes/layout-catalogue/` (contact sheet: `layouts-catalogue.png`).

A layout is a plan for one camera frame of the big page. The page is still one map: you place several layouts next to each other on it, and the camera travels between them. Sketches below are a 16:9 frame; fractions are of the frame.

## 0. Frames and shots

| Shot | Frame (world units) | Zoom | Use |
|---|---|---|---|
| close | 1280 x 720 | 1.0 | one idea, one symbol, one question |
| page | 1600 x 900 | 0.8 | the default teaching frame |
| wide | 1760 x 990 | 0.73 | a strip or a diagram with many labels |
| dense | 2000 x 1125 | 0.64 | full worked page, a grid, the map |

Call a layout with the frame size of the shot you want. Each result carries `type`, the type scale already scaled to that frame, so text reads the same size on screen at any shot.

Margins: every layout keeps about 5% of the width and 6% of the height empty at the edges. Do not fill them; the camera eases into a frame and needs the air.

## 1. Type scale

Sizes are world units for a page frame (1600 x 900 seen at zoom 0.8). On screen at 1080p a size becomes `size x zoom x 1.5` pixels. Use `s.type.<name>.size` from a layout result and these scale for you (x0.8 close, x1.1 wide, x1.25 dense).

| Style | Size | Font | Weight | Colour | Notes |
|---|---|---|---|---|---|
| display (hero glyph) | 380, up to 0.84 x frame height | Kalam or title font | 400 | the symbol's role | one per shot, never two |
| title | 76 | NewsreaderI italic (look.titleFont) | 400 | ink | names a shot or chapter; top left by default |
| heading | 54 | Kalam | 700 | ink, on a highlighter stripe | big words: predict, compare, correct |
| equation | 60 (fit to slot width, max 90 at dense) | Kalam | 400 | each symbol its role colour | subscripts 0.62 x size |
| body label | 38 | Kalam | 400 (700 for the one key word) | ink or the role | 1 to 4 words |
| small note | 30 | Kalam | 400 | quiet | secondary labels, captions, sources |
| margin scribble | 38 | Kalam | 700 | mark | rotated -2 to -5 degrees, the teacher's voice |
| number in cell | 0.45 x cell | Kalam | 400, halo | ink, or value for changed cells | cell 80 to 160 |
| tag (TOY, source) | 28 | Kalam | 400 | quiet, boxed | smallest legal text |

Hard floors: no text below 26 world units at the zoom it is seen (about 31 px). Leave 40+ units between labels. Line spacing 1.25 x size for stacked labels.

Colour roles (from look.json; one meaning for the whole video): key blue, value green, beta ochre, error red, gate violet, ink for S and structure, quiet for pencil notes, edge for axes, mark (raspberry) for the teacher's pen. Highlighters hlYellow, hlPink, hlMint are filled stripes behind a key term, drawn before the term so they sit underneath.

## 2. Information-flow rules

1. **One focal point per shot.** The thing being said is the biggest, most saturated or most recently drawn item in the frame. If two things compete, shrink or fade one.
2. **Reading order is designed, not left to chance.** Default: top left to bottom right, big to small, symbol to label. Each layout below names its order; draw in that order.
3. **New info enters next to the old thing it explains**, on the side the eye is already heading (right of it or below it). Never draw the new piece where it forces the eye to jump back across the frame.
4. **Nothing appears before the voice says it.** One new element per spoken phrase; a matrix or equation writes on as it is read.
5. **How much stays:** the current idea plus at most one earlier anchor (the equation, the page S). Older material stays on the map but is out of frame or faded to 0.3.
6. **When to clear:** at a chapter boundary, when a frame passes the density limit, or before a reveal. Clear by moving the camera to fresh paper, not by erasing; erase (fade to 0) only for a "wrong answer" moment.
7. **Density per shot:** close shot 1 to 3 elements; page shot up to 7 labelled elements; dense shot up to 12, and only for a recap or worked page the viewer has seen built. Text: at most about 25 words visible in any frame.
8. **Colour budget per frame:** ink plus up to three role colours, plus the mark pen, plus one or two highlighter stripes. A frame that needs every role (the ring, the full equation) is the exception and must use each colour on exactly one thing.
9. **Asymmetry by default.** Centre only the hero of a close shot or the object of a callout diagram. Everything else lives on thirds, in columns of unequal width, or on a diagonal. Use `flip` to alternate sides between consecutive shots.
10. **Vary scale between neighbouring shots.** Do not cut page, page, page: follow a dense page with a close hero, a strip with a question card.
11. **The teacher's hand marks the focus, once per beat:** one circle or underline or pointer, at the word that names it.
12. **Leave a hole for what comes next.** If a reveal is coming, its slot is empty paper in the current frame, not an unrelated drawing.

## 3. The layouts

Each entry: sketch, when to use it, eye path, text vs drawing, camera, what to avoid, and the code call. All take `(origin {x,y}, size {w,h}, opts)`; every one accepts `flip` (mirror left/right) and `flipV` (mirror top/bottom).

### 1. Hero symbol `L.heroSymbol`
```
+----------------------------------------+
|  .-----.          [the gate]           |
| /       \          one number, 0 to 1  |
||   GIANT  |                            |
||   GLYPH  |  <~~~~ how much to keep    |
| \       /                              |
|  '-----'                               |
+----------------------------------------+
```
- **When:** introducing a symbol that will carry the lesson (alpha, beta, S). Hook, definition, or the "meet the character" moment.
- **Eye:** glyph, then tag, then sub line, then the scribble, which points back to the glyph.
- **Text vs drawing:** glyph and its soft hatched halo on the left 45%; all words on the right.
- **Camera:** close (1280 x 720, zoom 1.0) or tighter. Hold still; let the glyph draw for about 1 s.
- **Avoid:** centring the glyph; more than one glyph; long sentences beside it.
- **Slots:** `glyph` (with `size`, `baseline`), `tag`, `sub`, `scribble` (rot), `pointer {from,to}`.

### 2. Equation banner `L.equationBanner`
```
+----------------------------------------+
| source tag                    | note 1 |
| S_t = S_t-1 ( a (I - b k k) ) | note 2 |
|   decay      erase    write   |        |
| [TOY] params                  | note 3 |
| [S]  --->  [S_t]              |        |
+----------------------------------------+
```
- **When:** the central equation of a chapter and its worked example. Derivation result, worked example, recap of a rule.
- **Eye:** equation left to right, labels under it, then down to the worked numbers, then right to the margin notes.
- **Text vs drawing:** equation across the top two thirds of the width; numbers and matrices below left; the margin column (right 20%) is only for the pen.
- **Camera:** dense (2000 x 1125) for the full page; push in to a page shot on the equation while it is written, pull back for the worked part.
- **Avoid:** an equation wider than the banner (fit its size to `banner.w`); labels that do not sit directly under their symbol; margin notes that repeat the voice.
- **Slots:** `source`, `banner`, `under`, `worked`, `margin`, `notes[3]`.

### 3. Two-column compare `L.twoColumn`
```
+----------------------------------------+
| [delta rule]       :  [gating]         |
|  v edits one key   :   v fades all     |
|  v keeps the rest  :   v fast reset    |
|  x slow to forget  :   x blurs details |
|           [pic]    :            [pic]  |
|        [Gated DeltaNet: both]          |
+----------------------------------------+
```
- **When:** comparing two methods or two cases. Comparison, "which is better", trade-offs.
- **Eye:** left head, right head, then row by row across (left then right), then down to the verdict.
- **Text vs drawing:** matched rows, ticks and crosses; one small picture per column in the same place.
- **Camera:** page shot, still. For a long compare, push into one column at a time.
- **Avoid:** unequal row counts; colour meaning different things on each side; an exact 50/50 split every time (use `split: 0.42` to give the winner more room).
- **Slots:** `headL`, `colL`, `headR`, `colR`, `divider {x,y1,y2}`, `verdict`.

### 4. Before / arrow / after `L.beforeAfter`
```
+----------------------------------------+
|                        after           |
| before               +---------+       |
| +-----+   erase k1   |  NEW    |       |
| | old | ---------->  |  STATE  |       |
| +-----+              +---------+       |
| one token later        only col 1!     |
+----------------------------------------+
```
- **When:** one operation changes one thing. Worked example step, the effect of an update, a reveal of the result.
- **Eye:** before, arrow label, arrow, after (bigger and higher), then the scribble on what changed.
- **Text vs drawing:** the after state is about 30% larger than the before and sits higher: it is the payoff. Changed parts in value colour on a mint stripe.
- **Camera:** page shot; start on the before (close), widen as the arrow draws.
- **Avoid:** before and after the same size and height (reads as a list); more than one change at a time.
- **Slots:** `headBefore`, `before`, `headAfter`, `after`, `arrow {x1,y1,x2,y2}`, `arrowLabel`, `caption`.

### 5. Timeline strip `L.timeline`
```
+----------------------------------------+
| alpha along a sentence                 |
|  [the] [cat] [sat] [ . ] [A] [dog]     |
| ---o-----o-----o-----o-----o-----o---> |
|    |     |     |    (_)    |     |     |
|                      new sentence!     |
+----------------------------------------+
```
- **When:** a sequence over time or tokens; anything with "then, then, then". Process, history, token-by-token behaviour.
- **Eye:** title, then the strip left to right, then the marked stop, then its note.
- **Text vs drawing:** words above the axis, measurements below it; one stop is marked in the pen colour.
- **Camera:** wide (1760 x 990). Optionally truck along the strip at medium zoom, one stop per phrase.
- **Avoid:** more than 7 stops per frame; every stop equally loud (the point is the one that differs).
- **Slots:** `title`, `axis {x1,x2,y}`, `stops[n]` (each `{x,y,above,below}`), `note`. opts `n`.

### 6. Cascade (vertical derivation) `L.cascade`
```
+----------------------------------------+
| S_t = S + b(v - S k) kT      guess,fix |
|  \ = S - b S k kT + b v kT   open      |
|     \ = S(I - b k kT) + ...  pull out  |
|       [ S_t = S a (I - ...) ] add gate |
+----------------------------------------+
```
- **When:** a derivation of 3 to 5 lines. Derivation, proof sketch, "where does this come from".
- **Eye:** down the staircase; each line's note sits to its right and is read after the line.
- **Text vs drawing:** each step indents a little more (the eye falls down and right); the last line is boxed; notes in a right column.
- **Camera:** page shot, or follow each line at medium zoom and pull back on the boxed result.
- **Avoid:** more than 5 steps in a frame; changing two things in one step; notes longer than 4 words.
- **Slots:** `steps[n]`, `notes[n]`. opts `n`.

### 7. Detail inset with leader lines `L.detailInset`
```
+----------------------------------------+
| the page S            +------------+   |
| +--+--+--+--+  .-----'| 0.5 -> 0   |   |
| |  |##|  |  |-'       | 4   -> 0   |   |
| |  |##|  |  |-.       | 1   -> 0   |   |
| +--+--+--+--+  '-----.| 2   -> 0   |   |
|                       +------------+   |
|                    erase hits one col  |
+----------------------------------------+
```
- **When:** the whole object matters for context, but the story is in one part of it. Detail, worked example zoom, "look closer".
- **Eye:** whole object, the boxed focus, along the leaders, into the inset, then the caption.
- **Text vs drawing:** the inset carries the numbers and words; the main object stays mostly unlabeled.
- **Camera:** page shot. The inset is a substitute for a camera zoom when you need both scales at once.
- **Avoid:** leaders crossing labels; an inset that is smaller than 1.5x the focus; two insets.
- **Slots:** `title`, `main`, `focus`, `inset`, `caption`, `leaders[2]`. opts `focus: [fx,fy,fw,fh]`.

### 8. Ring / radial `L.radial`
```
+----------------------------------------+
|              k key          all six    |
|     e error       v value   touch S    |
|            (  S  )                     |
|     q query       b strength           |
|              a gate                    |
+----------------------------------------+
```
- **When:** one central object and the things that act on it. Overview of a concept, recap of ingredients, cast of characters.
- **Eye:** centre first, then clockwise from the top, then the margin note.
- **Text vs drawing:** the centre is a filled shape with one glyph; satellites are symbol + one word in their role colour; spokes in the same colour.
- **Camera:** page shot, still; a slow push into the centre at the end works well.
- **Avoid:** more than 8 satellites; satellites with sentences; the ring centred in the frame (it sits at 40% so the note column has room).
- **Slots:** `center`, `sats[n]` (each with `angle`, `hub`, `rim`), `note`. opts `n`, `start` (degrees).

### 9. Grid of small multiples `L.smallMultiples`
```
+----------------------------------------+
| S after each token [TOY]               |
|   [..]        [..]        [..]         |
|   t=1         t=2         t=3          |
|   [..]        [##]        [..]         |
|   t=4         t=5         t=6          |
|               t=5: alpha wipes it      |
+----------------------------------------+
```
- **When:** the same picture under changing conditions. Worked example over steps, parameter sweeps, "spot the difference".
- **Eye:** title, then the grid in reading order, then the odd one out (highlighted), then the takeaway.
- **Text vs drawing:** identical drawings at identical scale; captions under each; changed numbers in value colour, the outlier on a pink stripe.
- **Camera:** dense shot. Push into the outlier after it is named.
- **Avoid:** different scales between cells; more than 8 cells; captions above some and below others.
- **Slots:** `title`, `cells[r*c]`, `captions[r*c]`, `takeaway`. opts `rows`, `cols`.

### 10. Annotated diagram, callouts all around `L.calloutDiagram`
```
+----------------------------------------+
| rows: value  \  the memory S  / cols   |
|               +-----------+            |
| fixed d x d --|  diagram  |-- read Sq  |
|               +-----------+            |
| updated     /               \ never    |
+----------------------------------------+
```
- **When:** naming the parts of one object. Definition, anatomy, "what is each bit".
- **Eye:** the object, then callouts clockwise from top left; the last callout is the punchline (highlighted).
- **Text vs drawing:** object centred (the one centred layout); every callout is 1 to 4 words with a leader line and a dot on its pin.
- **Camera:** wide shot; for a long explanation cut close to each callout as it is said.
- **Avoid:** leader lines crossing each other or the object's labels; more than 6 callouts; callouts that all have the same weight.
- **Slots:** `title`, `object`, `callouts[6]` (each with `pin` and `lead`).

### 11. Scattered sticky notes `L.stickyNotes`
```
+----------------------------------------+
|  /S    /   /k  /     / v    /          |
| /page /   /where/   /what  /           |
|    /b     /     /a        /            |
|   /how   /     /fades    /  sort later |
+----------------------------------------+
```
- **When:** loose ideas before they are organised. Brainstorm, intuition dump, "here are the pieces", hook.
- **Eye:** no fixed order: the voice picks each note up; drawing order is the reading order.
- **Text vs drawing:** each note holds one big symbol and one short phrase, on a highlighter-colour fill with a tape strip and a soft shadow.
- **Camera:** page shot, or drift slowly across. Good to return to later and "sort" them into another layout.
- **Avoid:** equal angles or sizes (it should look tossed down); more than 6 notes; full sentences.
- **Slots:** `notes[5]` (each with `rot`), `corner`.

### 12. Question card with blank space `L.questionCard`
```
+----------------------------------------+
|  +-----------------+                   |
|  | your turn       |    +---------+    |
|  | [a = 0]         |    |    ?    |    |
|  | what's left?    |    |         |    |
|  +-----------------+    +---------+    |
|  pause, then guess    your answer here |
+----------------------------------------+
```
- **When:** a direct question to the viewer. Check for understanding, prediction before a reveal (at least one per chapter).
- **Eye:** card, highlighted condition, the question, then the empty box.
- **Text vs drawing:** the card is tilted paper with a shadow; the blank is a light pencil box with a pale question mark. The blank must stay blank for the pause.
- **Camera:** close shot, still for the whole pause; the answer is drawn into `blank` in the next beat.
- **Avoid:** answering in the same frame; filling the empty space with decoration; a question longer than two lines.
- **Slots:** `card` (rot), `prompt`, `blank`, `hint`.

### 13. Split screen: picture vs numbers `L.splitScreen`
```
+----------------------------------------+
| the step              : the numbers    |
|  |  wanted            :  guess  [3, 1] |
|  |*--.                :  wanted [0, 2] |
|  |    '--o guess      :  error [-3, 1] |
|  |___________         :  b        0.5  |
|                       : [new [1.5,1.5]]|
+----------------------------------------+
```
- **When:** the same fact as a picture and as numbers. Worked example, mapping geometry to arithmetic.
- **Eye:** draw both sides in step: each number appears with its mark in the picture, so the eye ping-pongs on purpose.
- **Text vs drawing:** picture left (55%), numbers right in a ruled list, labels left aligned, values right aligned in their role colour.
- **Camera:** page shot, still.
- **Avoid:** a number with no matching mark; the two sides drawn one after the other (it breaks the link).
- **Slots:** `headPic`, `pic`, `divider`, `headNum`, `rows[n]`. opts `n`.

### 14. Map / overview of the whole page `L.overviewMap`
```
+----------------------------------------+
| the whole page                         |
|  (1)            (3)            (5)     |
|      \        /    \  o here  /        |
|       (2)----'      '--(4)---'         |
| one island per chapter                 |
+----------------------------------------+
```
- **When:** orienting the viewer. Opening "where we are going", chapter recap, the final pull-back.
- **Eye:** follow the dashed path from island 1; stop at the pin.
- **Text vs drawing:** each island is a highlighter blob with a number (title font) and a 1 to 3 word name; the pin is in the pen colour.
- **Camera:** dense or wider. In a real episode this layout can be the real page itself seen at zoom 0.25.
- **Avoid:** detail inside the islands; a straight line of islands (wind the path); more than 7 islands.
- **Slots:** `title`, `zones[5]` (each with `pin`), `path[5]`, `legend`.

### 15. Diagonal flow `L.diagonal`
```
+----------------------------------------+
| [token x]                one token,    |
|     \                    one pass      |
|      [k, v, a, b]                      |
|            \                           |
|            [update S]                  |
|                  \                     |
|                  [[read S q]]          |
+----------------------------------------+
```
- **When:** a pipeline or causal chain of 3 to 5 steps. Process overview, "what happens to one token".
- **Eye:** top left to bottom right along the arrows; the last box is highlighted.
- **Text vs drawing:** cards with a coloured strip on the left edge; the two empty triangles stay empty (one may hold a scribble).
- **Camera:** page shot; or start close on the first card and drift down the diagonal.
- **Avoid:** more than 5 steps; filling both empty triangles; arrows that run through labels.
- **Slots:** `steps[n]`, `arrows[n-1]`, `aside`, `corner`. opts `n`.

### 16. L-shape `L.lShape`
```
+----------------------------------------+
| [per token]        five moves,         |
| 1 predict   S k    every token         |
| 2 error   v - Sk                       |
| 3 erase  along k  _____________________|
| 4 write  b v kT   [S1] -> [S2] -> [S3] |
| 5 fade      x a                        |
+----------------------------------------+
```
- **When:** a list that drives a sequence of results. Algorithm steps plus their effect, recap with evidence.
- **Eye:** down the column, then along the base row, then up into the open corner note.
- **Text vs drawing:** the column is text (numbered, word plus symbol); the base row is drawings; the top right corner is air.
- **Camera:** page shot.
- **Avoid:** filling the corner; a base row with more than 4 items.
- **Slots:** `colHead`, `column`, `items[n]`, `base`, `cells[m]`, `note`. opts `n`, `m`.

### 17. Rule of thirds `L.thirds`
```
+------------+-------------+-------------+
|            |             |   ____      |
|            |             |  /  \ \     |
+------------+-------------*--a = 0.9----+
| [near 1: remember]       |             |
| [near 0: forget]         |             |
| one dial per token       |             |
+------------+-------------+-------------+
```
- **When:** one subject that needs a short explanation beside it. Definition, intuition, a calm moment after a dense one.
- **Eye:** the subject on its power point, then diagonally down to the support on the opposite third.
- **Text vs drawing:** a single drawing (dial, curve, object) at a power point; two or three labels opposite. Guides (`s.guides`) are for planning only, never drawn.
- **Camera:** close shot, still. Use `flip`/`flipV` to put the subject on any of the four power points.
- **Avoid:** putting anything in the centre; a second subject.
- **Slots:** `subject` (with `focus` point), `label`, `support`, `guides {x[2], y[2]}`.

### 18. Margin conversation `L.marginConversation`
```
+-------------------------------+--------+
| the update, rewritten         | wait,  |
| S_t = S - b (S k - v) kT  <---| minus? |
|                           <---| it's   |
| S k - v = guess - wanted      | error! |
| 0 < b <= 1  <-----------------| gentle |
+-------------------------------+--------+
```
- **When:** the hard line, where the teacher reacts. Derivation, "this confused me", common mistakes, asides.
- **Eye:** the page line first, then the margin note, then follow its pointer back into the line.
- **Text vs drawing:** the lesson in the left 60% in ink and roles; the right margin, behind a pink ruled line, belongs to the mark pen only.
- **Camera:** wide shot; cut close to a margin note for a joke or a warning.
- **Avoid:** margin notes that are longer than the lines they comment on; pointers that cross each other.
- **Slots:** `page`, `rule {x,y1,y2}`, `notes[n]` (each with `target`). opts `n`.

### 19. Negative-space reveal `L.negativeSpace`
```
+----------------------------------------+
| everything else stays put              |
|                                        |
|                                        |
|                             ( [==] )  |
|                          one slot     |
+----------------------------------------+
```
- **When:** "only this changes", silence before a reveal, the final quiet beat. Reveal, emphasis, payoff.
- **Eye:** straight to the small object, then the whisper line.
- **Text vs drawing:** one small object low right, one quiet line top left, nothing else. `reveal` is the empty area to fill in the next beat, if at all.
- **Camera:** close shot, held still. Pair it with a pause in the voice.
- **Avoid:** making the object big (the emptiness is the point); adding decoration "to fill it".
- **Slots:** `object`, `whisper`, `label`, `reveal`.

## 4. Choosing a layout by lesson moment

| Moment | First choice | Also good |
|---|---|---|
| Hook | Hero symbol | Sticky notes, Question card |
| Definition | Annotated callouts | Hero symbol, Rule of thirds, Ring |
| Derivation | Cascade | Margin conversation, Equation banner |
| Worked example | Equation banner | Before / after, Split screen, Small multiples |
| Comparison | Two columns | Small multiples, Before / after |
| Process | Diagonal flow | Timeline, L-shape |
| Question to viewer | Question card | Negative space |
| Reveal | Negative space | Before / after, Detail inset |
| Recap | Overview map | Ring, L-shape |

A chapter of 60 to 90 s usually uses 3 or 4 of these, at different scales, joined on the one page by short camera moves.

# Part 2: hatke layouts

Part 1 is about where things sit. Part 2 is about **what happens to them**: things that grow, collapse, unfold, escape, turn over, or turn out to be something else. Each one is a short piece of choreography over one beat (8 to 11 s) or several. The surprise is the teaching: the moment the picture changes is the moment the idea lands.

Rendered once each, as a video: `episodes/layout-catalogue-2/` (`video.mp4`), keyframes in `layouts-catalogue-2.png`. Code: `layouts.js` part 2, plus the motion features in kit.js (`anim`, `kfade`, `group`, scene `camAt` keys merged with camera.json; see KIT.md).

## How to read an entry

- **Keyframes:** 2 to 4 ASCII frames, left to right in time.
- **Density curve:** how full the frame is over the beat, as a sparkline from 0 (empty) to 4 (packed): for example `1 . 2 . 4 . 1`.
- **Timing:** fractions of the beat. Default rhythm: set up by 0.2, change at 0.4 to 0.7, settle and hold from 0.75 (the still and the checks are taken at the end of the beat, so everything must have arrived by about 0.85).
- **Camera:** the move, in shots from part 1 (close, page, wide, dense) or explicit zooms.

## Rules for motion

1. **One surprise per beat.** A bloom and a collapse in the same beat cancel each other.
2. **Set up, then break.** The viewer needs 1.5 to 2 s of the "normal" state before it changes, or the change is not a surprise.
3. **Move on the key word.** Schedule the change at the word that names it (use the word-timing helper `W(beat, word)` from the pilot scene).
4. **Things travel, they do not teleport.** If a piece ends up somewhere else, fly it (`L.flyFrom`, `L.flyTo`) so the eye can follow. Eased, 0.8 to 1.4 s.
5. **Density is a tool.** Go dense on purpose (a wall, a full page) only to make the next sparse frame hit harder. Never hold a dense frame for more than about 2 s unless it was built piece by piece.
6. **End clean.** The last 20% of the beat is a readable composition that passes the checks: nothing mid-flight, nothing faded to half.
7. **Camera and motion take turns.** While pieces fly, hold the camera; while the camera moves, the page is still. Exceptions: the spiral and the zoom-through, where the camera is the motion.
8. **Colour still means one thing.** Motion does not license new colours.

---

### H1. Bloom `L.bloom`
```
 t=0.1          t=0.35              t=0.55                t=0.85
+-----------+  +-----------+      +-----------+         +-----------+
|           |  |      o old|      |    S      |         |           |
|  (D)      |  | (D)--o fade      |(D)  a     |         | new S = S a (I-bkk) + bvk |
|           |  |     \o erase     |   (I-bkk) |         |           |
|           |  |      o write     |   +bvk    |         |D the rule |
+-----------+  +-----------+      +-----------+         +-----------+
```
- **Density:** `1 . 2 . 3 . 2`
- **Timing:** seed 0.1; buds 0.2 to 0.41 (one per named part); buds open into their pieces 0.5; pieces fly into one line 0.66; seed shrinks into the caption.
- **Camera:** page shot, still.
- **When:** an equation that is really a few ideas glued together. Derivation, or introducing a rule term by term. Use it once per episode for the main rule.
- **Code:** `s.seed`, `s.petals[i]` (with `stem`), `s.row`, `L.rowLayout(row, widths)`; pieces drawn at their row position with `anim: L.flyFrom(b, f, d, petalCentre, rowCentre)`.

### H2. Fill, then collapse `L.collapse`
```
 t=0.2          t=0.5               t=0.65             t=0.85
+-----------+  +-----------+      +-----------+      +-----------+
| [k]  [v]  |  |[k][v][b][a]|     |   ..>  <..|      |           |
|   [b]     |  |[err][q][S]|      |  ..> * <..|      |     (S)   |
|           |  |[0.9][leak]|      |   ..>  <..|      |  it all   |
+-----------+  +-----------+      +-----------+      +-----------+
```
- **Density:** `1 . 3 . 4 . 0 . 1` (packed, then a single symbol)
- **Timing:** cards land 0.08 to 0.5 (fast, too fast to read on purpose); collapse 0.58 to 0.7, farthest cards last; symbol grows 0.74.
- **Camera:** page shot, still; optionally a slow push-in on the symbol at the end.
- **When:** "all of this is really one thing". Recap, or the reveal that a pile of machinery is one object (the state S, one gradient step).
- **Code:** `s.items[i]` (jittered, with `rot`), `s.suck(i, b, f, d)` anim, then `kfade` to 0; `L.grow` for the symbol.

### H3. Spiral inward `L.spiral`
```
 t=0.15          t=0.45               t=0.72           t=0.9
+-----------+  +-----------+        +-----------+    +-----------+
| o token   |  |       read|        |   (cam    |    |  .-read-. |
|           |  |  .--o  o cmp       |    close  |    | o  newS  o|
|           |  |      cam follows   |  [new S]) |    |  '-write' |
+-----------+  +-----------+        +-----------+    +-----------+
```
- **Density:** `1 . 1 . 1 . 2` (one item per moment; the whole spiral only in the pull-back)
- **Timing:** items every about 0.8 s along the spiral, each smaller; the answer at the centre at about 0.72; pull back at the end.
- **Camera:** the camera *is* the layout: `s.cam(i)` gives a key per item that zooms in as the radius shrinks (to about 3x); final key returns to the page shot so the viewer sees the path they wound.
- **When:** an iterative process that converges or repeats (per-token loop, gradient steps, refinement). The final pull-back shows "we went round and round and ended here".
- **Code:** `s.items[i]` ({x, y, r, scale}), `s.center`, `s.cam(i)`. Keep camera keys at least one move-duration apart.

### H4. Zoom-through `L.zoomThrough`
```
 t=0.1           t=0.3              t=0.45             t=0.85
+-----------+  +-----------+      +-----------+      +-----------+
| page S    |  |  +--+--+  |      | (diving)  |      |inside the 3|
|  +--+--+  |  |  |3 |1 |  |      |   [ .  ]  |      | 3 = v1.k1  |
|  |3 |1 |  |  |  ( )   dive      |           |      | [3]x[1 0]  |
|  +--+--+  |  |  +--+--+  |      |           |      | a page in a number |
+-----------+  +-----------+      +-----------+      +-----------+
```
- **Density:** `2 . 2 . 0 . 3` (the dive is an empty moment)
- **Timing:** outer page by 0.25; dive 0.3 (two camera keys: centre at a middle zoom, then all the way in); inner page writes from about 0.6.
- **Camera:** from z 0.8 to about z 6, log-eased. The inner page is drawn at full size elsewhere and shrunk into the cell by a `group` anim, so its lines keep the same hand-drawn weight when you arrive.
- **When:** "what is inside this number / box / layer". Detail, provenance of a value, going one level down in a hierarchy. Pairs well with a later pull-back out of the cell.
- **Code:** `const z = L.zoomThrough(cellBox, innerFrame); group('inner', z.anim); inGroup('inner'); ...draw...; inGroup(null); z.dive(beat, f, {z: 0.8})`. Fade the outer cell's number before arriving (`kfade`).

### H5. Conveyor `L.conveyor`
```
 t=0.15                  t=0.45                  t=0.8
+--------------------+  +--------------------+  +--------------------+
|[c][b][a]>|S|       |  |   [c][b]>|S|[o1]  |  |      |S|[o3][o2][o1]|
|==o====o==|_|==o====|  |==o====o==|_|==o===|  |==o===|_|==o====o====|
+--------------------+  +--------------------+  +--------------------+
```
- **Density:** `2 . 2 . 2 . 2` (constant; the motion carries it)
- **Timing:** one step every 0.11 of the beat (about 1 s); at each step the queue shifts one slot, the front token enters, the machine's numbers rewrite, an output pops out and pushes the older ones along.
- **Camera:** page shot, locked. A locked camera is what makes the machine feel fixed.
- **When:** streaming or recurrent computation: per-token updates, a fixed-size state processing any length. Also good for "the same function applied to every input".
- **Code:** `s.queue[i]`, `s.out[0]`, `s.machine`, `s.tokenAnim(i, b, steps)`, `s.tokenFade(i, b, steps)`, `s.outAnim(j, b, steps)` (draw every output at `s.out[0]`).

### H6. Fold-out `L.foldOut`
```
 t=0.1          t=0.32            t=0.47            t=0.75
+-----------+  +-----------+    +-----------+     +-----------+
|  (close)  |  |[ D ][pred]|    |[ D ][pred]|     |[ D ][pred]|
|  [ D ]    |  |           |    |[cmp]      |     |[cmp][corr]|
+-----------+  +-----------+    +-----------+     +-----------+
```
- **Density:** `1 . 2 . 3 . 4`
- **Timing:** closed card 0.1; panels unfold at 0.32, 0.47, 0.62 (right, down, last corner), each 0.7 s, then their contents write on.
- **Camera:** starts close on the card (z about 1.2), pulls back to the page shot as the first panel opens.
- **When:** one name that hides several steps ("the delta rule is three moves"). Definitions with parts, the steps of an algorithm, a summary card that expands.
- **Code:** `s.panels[4]`, `s.open(i, b, f, d)` anim (unfold about the hinge with `sx` or `sy`).

### H7. Wall of everything, then a spotlight cut-out `L.wallSpotlight`
```
 t=0.3                   t=0.55                  t=0.85
+-------------------+   +-------------------+   +-------------------+
|[k][v][a][S][q][err]|  |[k][v][a][S][q][err]|  | . . . . . . . .   |
|[wr][kk][leak][rd] |   |[wr][kk][ B ][rd]  |   | .   ( [ B ] )  .  |
|[pred][cor][B][0.9]|   |[pred][cor][ ][0.9]|   | only B matters    |
+-------------------+   +-------------------+   +-------------------+
```
- **Density:** `2 . 4 . 4 . 1` (packed wall, then one card)
- **Timing:** wall 0.06 to 0.48 (cards slam down); spotlight 0.56: every other card fades to 0.1 while the chosen one flies to the stage and grows 2.6x; dashed cut-out ring 0.7.
- **Camera:** page shot, still.
- **When:** "of all of this, only one thing matters right now". Focusing after an overview, picking one hyperparameter, the hook "this whole paper comes down to one number".
- **Code:** `s.items`, `s.stage`, `s.spotlight(focusIndex, b, f)` returns `{anim}` or `{kfade}` per item; spread it into each element's options.

### H8. Breaking frame `L.breakFrame`
```
 t=0.2                  t=0.45                 t=0.85
+-----------------+    +-----------------+    +-----------------+
|[####][    ][   ]|    |[####][ ## ][ # ]|    |[####][ ## ][ #/]|
| a=.9            |    | a=.9  a=.5  a=.1|    |   ____/   ____/ |
|                 |    |                 |    | <forget!        |
+-----------------+    +-----------------+    +-----------------+
```
- **Density:** `1 . 2 . 3 . 3`
- **Timing:** three tidy panels 0.08 to 0.36 (set up a pattern); at 0.56 a thick pen line starts inside the last panel, crosses its border and the whole strip, and lands outside the grid on a big word.
- **Camera:** page shot, still; for extra punch cut wide at the break.
- **When:** the moment a pattern stops being gradual: a limit, a failure, a phase change (alpha near 0 means forget everything). Also any "this does not fit the box" idea.
- **Code:** `s.panels`, `s.escape {from, c1, c2, to}` (a cubic path), `s.landing`.

### H9. Scale jump `L.scaleJump`
```
 t=0.1               t=0.4                    t=0.85
+-------------+     +-------------+          +-------------------+
|   +--+--+   |     |  [.]      ||           |            ||| 100,000|
|   |0 |1 |   |     |           ||           |            |||        |
|   +--+--+   |     |  tiny     || attention |  ( [.] )   |||        |
| whole memory|     |___________||__         |__vs four_ __|||________|
+-------------+     +-------------+          +-------------------+
```
- **Density:** `1 . 1 . 2 . 2` (sparse at two very different scales)
- **Timing:** close on the tiny thing 0 to 0.35; pull to the page as the tower starts 0.36; tower builds 0.4 to 0.7; huge pull-back 0.62 until the top fits; ring round the tiny thing and a giant label at the end.
- **Camera:** z 2.6, then 0.8, then about 0.15. The size difference is shown by the camera, not by a ruler.
- **When:** comparing sizes that differ by orders of magnitude: state size vs KV cache, parameters vs tokens, one step vs a whole training run.
- **Code:** `s.tiny`, `s.tower {x, w, base, top, n, cardH}`, `s.ground`. Give the layout its own column on the page, because the wide shot sees a lot of world.

### H10. Split reveal `L.splitReveal`
```
 t=0.2                t=0.42                t=0.85
+---------------+    +---------------+     +---------------+
|[ \   ball  / ]|    |[ \  |    |  / ]|    |\  |one gradient|  /|
|[  \_______/  ]|    |[  \_|    |_/  ]|    |_| | S<-S-b.dL  |  |_|
+---------------+    +---------------+     +---------------+
```
- **Density:** `2 . 2 . 3`
- **Timing:** cover picture 0.04 to 0.3 (the viewer must believe it is the whole story); seam drawn 0.3; halves slide apart 0.42 over 1.3 s; the rule underneath is fully written by then (it was drawn under the cover).
- **Camera:** page shot, still.
- **When:** "underneath the picture is the maths" or "this was secretly that": intuition to formula, analogy to mechanism, a familiar method revealed inside a new one.
- **Code:** `s.cover`, `s.left`, `s.right`, `s.under`, `s.open(b, f, d)` returns `[leftAnim, rightAnim]`. Push the under content into the scene *before* the cover so the cover sits on top in drawing order; keep text on each half away from its outer edge (the halves slide partly out of frame).

### H11. Constellation `L.constellation`
```
 t=0.3             t=0.55              t=0.85
+-------------+   +-------------+     +-------------+
|   * token   |   |    *        |     |    /\   D the|
| * key       |   |  */ \       |     |   /##\  delta|
|*  guess   * |   | *    *      |     |  /####\ rule |
|*wanted *err*|   |*--*---*     |     | *--*---*     |
+-------------+   +-------------+     +-------------+
```
- **Density:** `1 . 2 . 2 . 3`
- **Timing:** stars appear in a scrambled order 0.08 to 0.38 (no shape yet); lines join them in teaching order 0.42 to 0.7; the shape fills and is named 0.74.
- **Camera:** page shot, still (the kit has no camera rotation).
- **When:** separate ideas that turn out to form one structure: steps of an algorithm forming a loop, terms forming a symbol, data points forming a curve.
- **Code:** `s.stars[i]` (each with `label`), `s.name`, `s.note`; pass your own `stars` fractions for other shapes.

### H12. Layer cake `L.layerCake`
```
 t=0.3              t=0.5               t=0.85
+-------------+    +-------------+     +--------------+
|             |    |      /out/  |     |   /output/   |
|  /output/   |    |             |     |  /gate a/    |
|  /gate  /   |    |  /gate  /   |     | /delta/      |
|  /delta /   |    |  /delta /   |     |              |
|  /qkv   /   |    |  /qkv   /   |     |  /qkv/       |
|  /tokens/   |    |  /tokens/   |     |  /tokens/    |
+-------------+    +-------------+     +--------------+
```
- **Density:** `2 . 2 . 3`
- **Timing:** stack builds bottom up 0.06 to 0.26; top layers peel up and tilt away one per phrase (0.36, 0.5, 0.64).
- **Camera:** page shot, still.
- **When:** architectures and stacks: a model block, a software stack, a proof that rests on lemmas. Peeling from the top answers "what is under this?".
- **Code:** `s.slabs[i]` ({pts, label}), `s.peel(i, b, f)` (or your own anim with fanned offsets so peeled labels never meet).

### H13. Race `L.race`
```
 t=0.2                 t=0.5                   t=0.85
+-----------------+   +-----------------+     +-----------------+
|attn  [#]        |   |attn [#][#][#][#]|     |attn [#][#][#][#][#][#][#][#]|
|GDN   [ ]        |   |GDN  [ ]         |     |GDN  [ ] same size, forever  |
|        tokens 10k|  |       tokens 40k|     |              tokens 80k     |
+-----------------+   +-----------------+     +-----------------+
```
- **Density:** `1 . 2 . 3` on one lane, `1 . 1 . 1` on the other: the contrast is the lesson.
- **Timing:** a tick every 0.07 of the beat; one lane grows a block per tick, the other only pulses; the counter rewrites in place.
- **Camera:** page shot, locked.
- **When:** scaling and complexity: linear vs constant memory, quadratic vs linear time, two learning curves.
- **Code:** `s.laneA`, `s.laneB`, `s.segA(i)`, `s.clock`, `s.n`.

### H14. Rotate reveal `L.rotateReveal`
```
 t=0.3              t=0.5 (turning)        t=0.85
+-------------+    +-------------+       +-----------------+
| the  ====   |    |    \\\\     |       |   |  |  |     |  | |
| cat  ====   |    |     \\\\    |       |   |  |  |  .  |  | |
| sat  ====   |    |      \\\\   |       |  -+--+--+--+--+--+--> time|
| .    =      |    |             |       |  the cat sat . a dog |
| a    ===    |    |             |       | it was a graph all along |
+-------------+    +-------------+       +-----------------+
```
- **Density:** `2 . 2 . 3`
- **Timing:** a plain list with bars 0.1 to 0.36; the whole group turns -90 degrees and slides into place 0.46 over 1.4 s; axis and the scribble 0.66 to 0.74.
- **Camera:** page shot, still.
- **When:** a table that is secretly a function of time or position: per-token values, a schedule, a sequence of losses. The turn says "read this the other way".
- **Code:** `group('turn', s.turn(b, f)); inGroup('turn'); ...rows...; inGroup(null)`, then draw `s.axis` upright. Token labels end up vertical under the axis.

### H15. Words as the diagram `L.typeDiagram`
```
 t=0.3                    t=0.6                  t=0.85
+--------------------+   +--------------------+  +--------------------+
| REMEmber  x a/letter|  | REMEmber           |  | REMEmber           |
|                    |   | e r a s e          |  | wr ite   erase,    |
|                    |   | [pink eraser>>>]   |  |          then write|
+--------------------+   +--------------------+  +--------------------+
```
- **Density:** `1 . 2 . 2`
- **Timing:** letters write on with size and ink decaying by alpha per letter 0.08 to 0.4; "erase" writes 0.46, a pink eraser stripe sweeps 0.6 and the letters fade behind it; "write" is written over the same spot 0.72.
- **Camera:** close or page shot, still.
- **When:** when the word *is* the idea: decay, erase, overwrite, grow, split. Hooks and titles; a one-word recap.
- **Code:** `s.line1`, `s.line2`, `L.decayLetters(word, x, size0, alpha, measure)` returns per-letter `{ch, x, size, w}`.

## Choosing a hatke layout

| You want to say | Use |
|---|---|
| "these parts make one rule" | Bloom, Constellation |
| "all of this is one thing" | Fill then collapse |
| "round and round until it settles" | Spiral |
| "what is inside this?" | Zoom-through, Layer cake |
| "one fixed thing processes a stream" | Conveyor |
| "one name, several steps" | Fold-out |
| "only this one matters" | Wall then spotlight |
| "past this point it breaks" | Breaking frame |
| "these sizes are not comparable" | Scale jump, Race |
| "the picture is really this formula" | Split reveal |
| "this list is really a curve" | Rotate reveal |
| "the word is the idea" | Words as the diagram |

Mixing: a chapter can use one hatke beat for its key moment, surrounded by part 1 layouts. Two hatke beats in a row is a show; three is noise.
