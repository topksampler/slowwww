# Gated DeltaNet: a memory you edit

**Question:** A transformer keeps a growing pile of notes. Can a model with one page that never grows keep up?

**Payoff:** By editing them. Erase what a key used to mean, write the new fact, and let the gate fade the rest. All in one update.

*About 1176 words, roughly 8.6 minutes at 150 wpm with pauses.*

## 1. Why attention slows down

*Goal: Explain why attention's work grows with the square of the length and its memory grows without bound, and what a fixed-size state would avoid.*

A transformer keeps one note for every word it reads. Could a model keep up with a whole book using one page that never grows?

*On screen: Blank graph-paper page. Left: index cards drop one by one onto a growing stack (each card a blue key strip over a green value strip), the stack visibly getting taller. Right: one small empty box of 2x2 grid cells, ink outline, a pencil question mark beside it. No labels yet.*

Quick reminder: the newest word's query is compared with every earlier key, and takes a weighted blend of their values.

*On screen: Camera on a row of six token boxes. The last token sends an ink query arrow; pencil lines fan out to the blue key of every earlier token, line thickness = softmax weight. The green values slide down along those lines and merge into one green blended arrow under the last token. Shown, not labelled beyond q, k, v letters.*

To do that, the model keeps every key and value. One more pair of cards for every word.

*On screen: Back to the stack: each new token drops one blue key card and one green value card on top. After it is shown, a small hand label appears beside the stack: 'KV cache'.*

Each new word flips through the whole stack. Stack those comparisons up and we get a triangle: a thousand words, about half a million.

*On screen: Graph paper does the counting: a staircase of shaded pencil cells grows row by row, row t has t cells (row 1: one cell, row 2: two ...), a pencil tick counting along row 10. The staircase completes into a triangle of side 1000 (drawn small, hatched). Hand label at the hypotenuse: '1000 tokens: 500,500 scores'.*

Now double the text to two thousand words. The triangle doesn't double. It roughly quadruples.

*On screen: The triangle's side stretches to 2000; the new area fills in with lighter hatch, the old 1000 triangle stays visible as one of four similar pieces. Label '2000 tokens: 2,001,000 scores'. Ochre circle around a hand-written 'x4'. Small footnote: 'counts query-key scores only'.*

Memory grows too. In a hypothetical 24-layer model, the card stack is 768 megabytes at 4K tokens, and twenty-four gigabytes at 128K.

*On screen: The card stack becomes a bar on a hand-drawn axis 'context length'. Two ticks: 4K with '768 MiB', 128K with '24,576 MiB (24 GiB)' (the bar runs off the top of the page). Corner tag: 'hypothetical 24-layer model, fp16'.*

Now picture a box that never grows. Same hypothetical model: 36 megabytes, whether we've read four thousand tokens or a million.

*On screen: Beside the tall bar, the small fixed grid box from the hook gets a stamp '36 MiB'. The context axis scrolls 4K, 128K, 1M; the stack bar keeps growing, the box stays exactly the same size, stamp unchanged.*

One page we keep rewriting, instead of a pile we keep adding to. So what goes on it, and how?

*On screen: Camera pushes into the empty 2x2 box until it fills the screen as a page of graph paper. Chapter title in Newsreader italic in the top margin: 'A matrix as a memory'.*

## 2. A matrix as a memory

*Goal: Write a key-value pair into a matrix by adding v k^T, read it back with S q, and see that linear attention is exactly this, with the whole card stack folded into one grid.*

Here's the building block. A green value column times a blue key row gives a grid. That grid is one memory: this value, filed under this key.

*On screen: TOY tag. Green column v1 = [3, 1] on the left, blue row k1 = [1, 0] on top. The 2x2 grid fills cell by cell, each cell = v_i x k_j, striped green and blue so both parents show: [[3, 0], [1, 0]]. Once filled, the label appears under it in colour: green v, blue k, ink T: 'v kᵀ (outer product)', pencil bracket tying grid to label.*

Our page, S, is a grid like that. To memorise a word, we lay its grid on top and add.

*On screen: The fixed page S (empty 2x2, ink) sits in the centre. The v1 k1ᵀ grid is drawn on tracing paper, slides on top, and the numbers drop through: S = [[3, 0], [1, 0]]. Label 'S' in ink.*

A second word adds its own layer. The page fills in, but stays two by two.

*On screen: Second tracing sheet: green column v2 = [1, 4], blue row k2 = [0, 1] (pointing straight up), grid [[0, 1], [0, 4]]. It lays on top and S becomes [[3, 1], [1, 4]]. The page outline does not grow.*

To read, we multiply the page by a query. Ask with the first key, and the page hands back three-one.

*On screen: Ink query arrow labelled q = k1 = [1, 0] (blue) enters from the right. Each row of S dots with it in turn (pencil highlight on row 1, then row 2). Result [3, 1] appears in green and gets circled.*

Exactly what we stored under that key.

*On screen: Green [3, 1] read-out next to the original green v1 = [3, 1] from the first tracing sheet, joined by a small pencil '='. Margin summary appears, colour-linked: 'write: S += v kᵀ', 'read: S q'.*

Now back to attention. Erase the softmax, and each value just gets weighted by how much its key matches the query.

*On screen: Camera pans back to chapter 1's attention sketch. The attention sum is written: o_t = Σ_j [softmax weight] v_j. A pencil eraser rubs out the exp-fraction, leaving o_t = Σ_i v_i (k_iᵀ q_t), with v green, k blue, q ink.*

Then slide the parentheses. The query comes out of the sum, and what's left inside is a sum of outer products.

*On screen: The parentheses physically slide: Σ_i v_i (k_iᵀ q_t) becomes (Σ_i v_i k_iᵀ) q_t. The q_t drifts out to the right. Pencil underline under Σ_i v_i k_iᵀ.*

That sum is our page. The whole stack of cards folds into one fixed grid.

*On screen: Under the underline, '= S_t'. Then the big move: the tall card stack from chapter 1 collapses, card by card, into the 2x2 S grid; the stack bar shrinks to the fixed box. Small margin note: 'memory O(Ld) → O(d²)'.*

This is linear attention: add each word's outer product, read with the query.

*On screen: The paper's equations are built term by term in the margin: 'S_t =' then 'S_{t-1}' (ink) then '+ v_t k_tᵀ' (green, blue), then on a second line 'o_t = S_t q_t'. Footnote in quiet pencil: 'simplified: no normalisation or feature map (paper §2.1)'.*

## 3. Memories collide

*Goal: Explain why overlapping keys leak each other's values into a read, and why d dimensions can hold only d clean memories.*

Why so clean? Our two keys are perpendicular, so neither casts a shadow on the other.

*On screen: Graph paper with a pencil unit circle; small label 'keys normalised to length 1'. Blue k1 along the x-axis, blue k2 straight up. A light pencil drops k2's shadow onto k1: a single dot of length 0. Margin: 'k1 · k2 = 0'.*

Now tilt the second key so they overlap by zero point six. Read with the first key: we wanted three-one, we get three point six, three point four.

*On screen: k2 rotates from straight up to [0.6, 0.8], still on the unit circle; its shadow on k1 is a hatched segment of length 0.6, labelled 'k1 · k2 = 0.6'. S is recomputed in place, cells rewritten: [[3.6, 0.8], [3.4, 3.2]]. Read-out S k1 = [3.6, 3.4] in green, next to pencil 'want [3, 1]'.*

The extra is exactly zero point six times the other value. The overlapping key dragged its memory into our read.

*On screen: Red arrow labelled [0.6, 2.4] from [3, 1] to [3.6, 3.4]. Beside it, '= 0.6 x' and the green v2 = [1, 4], shrunk to 0.6 of its size. Red circle around the 0.6.*

In general, every read returns the right value, plus every other value, weighted by how much its key overlaps ours.

*On screen: Formula built from the picture, term by term: 'S k_j =' then green 'v_j' (the wanted value), then '+' and the red term 'Σ_{i≠j} (k_iᵀ k_j) v_i', with a red underbrace 'retrieval error'. The 0.6 from the toy is pencilled above k_iᵀ k_j.*

So just keep the keys perpendicular? In two dimensions, we only get two. Try squeezing in a third.

*On screen: TOY tag. Fresh 2-D square of graph paper. Three blue unit arrows at 0, 60 and 120 degrees, angles marked in pencil arcs. No pair is at 90 degrees.*

Every read now comes back as a mixture. The middle key returns its own value, plus half of each neighbour's.

*On screen: Each key gets its own one-hot green value. Under each arrow a tiny 3-bar chart of its read; the middle key's bars read [0.5, 1, 0.5], wanted [0, 1, 0]; the outer two show 0.5 and -0.5 leaks. The leaked bars are outlined red.*

With d dimensions, we get at most d clean memories. Real keys have a few hundred, and a long document has far more words.

*On screen: Margin note: 'd dimensions → at most d perpendicular keys'. A pencil arrow from a small 'd = 128 or 256' to a long scroll of text labelled 'tokens'.*

Songlin Yang's blog sums it up with a line from David Eagleman: the enemy of memory is not time; it's other memories.

*On screen: The page now crowded with overlapping blue arrows, each read smudged. Small margin credit only: 'D. Eagleman, Livewired, via Songlin Yang, DeltaNet Explained'. The quote itself is not written on screen.*

## 4. Erase, then write

*Goal: Explain the delta rule as predict, compare, correct: erase the old value along the key, write the new one with strength beta, and see it as one gradient step on the memory itself.*

So what happens when a key's meaning changes? The first key holds three-one, and a new fact arrives: zero-two.

*On screen: TOY tag. Clean page: S holds only k1 → v1 = [3, 1] (S = [[3, 0], [1, 0]]). A new card slides in: blue k1 with green 'new value [0, 2]'.*

Plain adding piles the new value on the old. Read it back and we get three-three: neither fact.

*On screen: Left column headed 'just add': [3, 1] + [0, 2] = [3, 3], the result drawn smudged in pencil with a small red question mark.*

Better: before writing in pen, check what the page already says. Read it with the key we're about to write.

*On screen: Right column headed 'correct'. S k1 is read: green [3, 1] appears, circled, with a hand label 'v_old: the page's own guess'.*

Then compare. The arrow from what it says to what it should say is the error.

*On screen: Small graph-paper plot: dashed green point at [3, 1], solid green point at [0, 2]. A red pencil arrow from [3, 1] to [0, 2], labelled [-3, 1].*

Then correct, by stepping along that arrow. A dial called beta sets how far: zero changes nothing, one lands exactly, one half stops halfway.

*On screen: An ochre dial in the margin labelled β, with a small ochre marker at the base of the red arrow. Dial to 0: marker stays at [3, 1]. Dial to 1: marker slides to [0, 2]. Dial to 0.5: marker stops at the midpoint [1.5, 1.5], labelled. Each setting leaves a faint ochre tick on the arrow.*

Side by side, with beta at one: adding gave us a blur. Predict, compare, correct gives us zero-two, exactly.

*On screen: Both columns together: left 'just add' [3, 3] smudged; right 'correct' [0, 2] crisp in green ink and circled. The red error arrow sits between them.*

In the paper's notation: first the old page, with whatever was filed under this key wiped away, by the amount beta.

*On screen: Equation built term by term in the top margin: 'S_t =' then ink 'S_{t-1}', then the bracket '(I − ' with ochre 'β_t' and blue 'k_t k_tᵀ' ')'. A little pencil eraser icon hovers over the bracket; label under it 'erase'.*

Then add the new value under the same key, with the same strength. Erase, then write. This is the delta rule.

*On screen: The second term appears: '+ β_t v_t k_tᵀ' with ochre β, green v, blue k. Label under it 'write'. The whole line is boxed in ink and titled 'delta rule (paper §2.2)'.*

And the erase touches only one direction. It flattens the paper along the key, and leaves the perpendicular direction alone.

*On screen: Grid deformation: a square of graph paper with a blue key arrow k = [0.6, 0.8] and a pinned ink arrow perpendicular to it. Applying (I − k kᵀ) squashes the grid flat along k onto the perpendicular line; the perpendicular arrow does not move. Margin: 'along k: x0, across k: x1'.*

So with perpendicular keys, rewriting key one leaves key two's value, one-four, completely untouched.

*On screen: TOY tag. Two-memory page S = [[3, 1], [1, 4]] (keys [1,0] and [0,1]). After the delta-rule edit for k1 with [0, 2]: S = [[0, 1], [2, 4]]. Read S k1 = [0, 2] (green, circled); read S k2 = [1, 4] with a small pencil pin icon.*

Here's the twist. Read that same equation again, and it's exactly one step of gradient descent.

*On screen: The boxed delta-rule equation stays; beside it, a small downhill curve with a ball taking one step. No new symbols yet.*

The loss is how wrong the page's own read is. Its slope is the red error times the key. And beta is the learning rate.

*On screen: Written term by term under the curve: 'L = ½‖S k − v‖²' (S k ink, v green, the difference red). Then 'slope = (S k − v) kᵀ' with red error and blue k. Then an ochre arrow from β on the dial to 'learning rate'.*

So the page learns as it reads, one step per word, while the model's own weights stay frozen.

*On screen: Two boxes side by side: 'S: changes every token' with the 2x2 grid flickering through new numbers; 'model weights: frozen' with a padlock, perfectly still.*

## 5. Learning to forget

*Goal: Explain why the delta rule cannot clear fast, why Mamba2's gate fades everything equally, and how Eq. 10 combines both into one update with two dials.*

But the delta rule fixes one key per word. When the topic switches, clearing a full page of stale notes takes many steps.

*On screen: The S page crowded with many faint, overlapping blue key arrows and grey smudges. A thick pencil divider slides across the token timeline, labelled 'new topic'. A pencil tally of single edits, one per token, barely dents the crowd.*

Mamba2 does it differently. Each word, it fades the whole page by a number alpha, between zero and one, chosen from the input.

*On screen: A violet α appears and multiplies the entire grid; every pencil mark lightens together. A violet dial α_t under a row of tokens settles at a different spot for each token. Then the margin equation is built term by term: 'S_t =' violet 'α_t' ink 'S_{t-1}' '+ v_t k_tᵀ' (green, blue). Footnote: 'Mamba2, simplified (paper §2.1)'.*

At point nine, a stored three fades to about one in ten steps. At one half, it halves every step.

*On screen: Graph-paper plot, steps 0 to 10 on x. Violet dots for α = 0.9: 3.0, 2.7, 2.43 ... down to 1.05 at step 10 (label '0.9¹⁰ ≈ 0.35'). Lighter violet dots for α = 0.5: 3.0, 1.5, 0.75 ... almost 0.*

But alpha is one number for the whole page. At one half, both memories shrink by half: the one we need, and the stale one.

*On screen: TOY tag. Two-memory page: reads [3, 1] and [1, 4]. One violet α = 0.5 step: both become [1.5, 0.5] and [0.5, 2], both drawn equally faded. One is tagged 'still needed', the other 'stale'.*

It's a dimmer for the whole room, not a switch for one lamp.

*On screen: Quick doodle in the margin: a room with three lamps and one violet dimmer knob on the wall; all three lamps dim together.*

So the delta rule can rewrite one line, but can't clear fast. The gate clears fast, but can't pick a line.

*On screen: Two small boxed equations side by side: the delta rule (ochre, blue, green) and the Mamba2 form (violet). Under each, a pencil tick for what it does well and a red cross for what it can't.*

So put them together. Take the delta rule, and slip the violet dial in front of the erase.

*On screen: The delta-rule line slides to the centre: S_t = S_{t-1}(I − β_t k_t k_tᵀ) + β_t v_t k_tᵀ. A violet 'α_t(' slides in just before 'I', and a closing bracket after kᵀ: S_t = S_{t-1}(α_t(I − β_t k_t k_tᵀ)) + β_t v_t k_tᵀ. Tag 'paper Eq. 10'.*

Same toy page, new fact for key one. Alpha at one is the pure delta rule: key one becomes zero-two, key two keeps one-four.

*On screen: TOY tag. Three small copies of the page S = [[3, 1], [1, 4]] in a row, violet dial above each. First copy, α = 1, β = 1: S = [[0, 1], [2, 4]]; reads [0, 2] (circled) and [1, 4].*

At one half, key one is still rewritten exactly, and key two fades to half.

*On screen: Second copy, α = 0.5: S = [[0, 0.5], [2, 2]]; reads [0, 2] (circled) and [0.5, 2] drawn half-faded.*

At zero, the page is wiped clean, then key one is written. A fresh start, for a new topic.

*On screen: Third copy, α = 0: S = [[0, 0], [2, 0]]; reads [0, 2] (circled) and [0, 0]. The 'new topic' divider from earlier reappears beside it.*

One update, two dials. Alpha decides how much of the page to fade. Beta and the key decide which line to rewrite.

*On screen: Eq. 10 alone, large. Violet underline under α_t with 'how much to fade'; ochre β and blue k bracketed with 'which line to rewrite'. The two dials sit at the ends of the line.*

## 6. Does it work?

*Goal: Say honestly where Gated DeltaNet wins (both needle tests, commonsense average), where it still trails attention (real-world recall), and what hybrids do.*

Does pairing them help? The paper hides one fact in a long text, then asks the model for it.

*On screen: A haystack doodle made of pencil text lines, one small ink needle hidden inside. Tag: '1.3B-parameter models'.*

On the first test, at 8K tokens, DeltaNet nails it, and Mamba2's fading loses the needle.

*On screen: Small bar chart 'S-NIAH-1, 8K': DeltaNet 98.8 (ochre-blue hatch), Mamba2 30.4 (violet hatch). Numbers written above the bars with a light halo.*

On a second test, at four thousand tokens, it flips. Mamba2 beats DeltaNet, and the paper credits the gate's filtering.

*On screen: Second bar chart 'S-NIAH-2, 4K': DeltaNet 18.6, Mamba2 56.2, same hatches.*

Gated DeltaNet keeps the needle in both: about ninety-two percent each time.

*On screen: A third bar appears on both charts: Gated DeltaNet 91.8 on S-NIAH-1 and 92.2 on S-NIAH-2, inked in both violet and ochre stripes. Pencil ticks above both.*

Now the honest part. At 1.3 billion parameters, on commonsense tests it has the best average of the pure recurrent models, but only just ahead of Mamba2.

*On screen: Corner tag written large: '1.3B params, 100B tokens, same data'. Bar chart 'commonsense avg (Table 3)': Gated DeltaNet 55.32, Mamba2 54.89, DeltaNet 52.14, Transformer++ 52.25. A pencil bracket marks the small gap between 55.32 and 54.89.*

And on real-world recall, one fixed page still trails attention, which keeps every card.

*On screen: Bar chart 'real-world recall avg (Table 4)': Transformer++ 37.0 above Gated DeltaNet 30.6 and Mamba2 29.8. The tiny card-stack icon from chapter 1 sits on the Transformer++ bar.*

The fix is a hybrid: mix in attention layers that only see the last two thousand tokens, and the hybrids beat the Transformer on recall.

*On screen: Layer stack doodle: Gated DeltaNet layers (fixed grid icon) interleaved with attention layers whose card stack is capped at 2K ('sliding window, 2K'). On the recall chart, H1 39.0 and H2 40.1 rise above Transformer++ 37.0.*

Zoom out. A pile of cards became one page. Adding blurred it, erase-then-write cleaned it, and the gate learned to forget.

*On screen: Camera pulls back over the whole notebook map, sweeping left to right: card stack, 2x2 grid, colliding arrows, red error arrow with ochre dial, violet fading, ending on boxed Eq. 10.*

Gated DeltaNet is by Songlin Yang, Jan Kautz and Ali Hatamizadeh. For more, read Songlin Yang's DeltaNet Explained blog.

*On screen: Credit card in the corner: 'Gated Delta Networks: Improving Mamba2 with Delta Rule', Songlin Yang, Jan Kautz, Ali Hatamizadeh, ICLR 2025, arXiv 2412.06464; 'DeltaNet Explained' blog series, Songlin Yang. Margin note in quiet pencil: 'delta rule: Widrow et al. 1960; DeltaNet: Schlag et al. 2021; Yang et al. 2024'.*

So, can one page that never grows keep up with a whole book? Not by piling on notes.

*On screen: Back to the opening image: the card stack on the left, the fixed 2x2 page on the right, now filled with ink numbers. The question mark from the hook is erased.*

By editing them. Erase what a key used to mean, write the new fact, and let the gate fade the rest. All in one update.

*On screen: Eq. 10 written once more under the page, colour-linked: violet α_t, ochre β_t, blue k_t, green v_t. The page pulses once: one line rewritten, the rest faded. End.*

## Open questions

- Units: E06 is in MiB; the voice says 'megabytes' and 'twenty-four gigabytes' (24,576 MiB = 24 GiB). Screen shows MiB/GiB. OK, or should the voice say 'mebibytes'?
- c1-memory/c1-box use E06's hypothetical 24-layer fp16 model; at fp32 the state would be 72 MiB. Screen tag must say 'hypothetical'.
- c3-bound says real keys have 'a few hundred dimensions' (F33 FLA default head dim 256, F42 ablation 128); the paper's 1.3B head dim is NOT VERIFIED, so the screen shows 'd = 128 or 256' as examples. Fine?
- c6-niah describes S-NIAH as 'hide one fact in a long text, then ask for it'. facts.json has no task description of S-NIAH-1 vs S-NIAH-2; a fact for what distinguishes the two tests would let c6-test2 say why the gate wins instead of only 'the paper credits the gate's filtering'.
- c6-commonsense: 'best average of the pure recurrent models' relies on F36's safe headline; F35 notes Table 3 scale is NOT VERIFIED (treated as 1.3B).
