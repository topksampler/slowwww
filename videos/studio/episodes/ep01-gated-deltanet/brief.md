# Episode 1 brief: Gated DeltaNet

- Audience: people who know roughly what a transformer and attention are (have seen a 3Blue1Brown or Karpathy video), comfortable with vectors and matrices, not researchers. Smart second-year engineering student test.
- Sources: source/ (paper, Songlin Yang's DeltaNet blog series, reference code). Credit the authors on screen and in the description.
- Length: 6 to 9 minutes, 5 or 6 chapters.
- Candidate question (writer may sharpen it): "Attention remembers everything and gets slower with every word. Can a model with a fixed-size memory keep up?"
- Payoff: Gated DeltaNet's memory is a matrix that is edited, not just added to: the delta rule overwrites what a key used to mean, and the gate decides how much to forget. Erase-then-write, plus forgetting, in one update.
- Must cover: why softmax attention costs grow with length; linear attention as a matrix memory S (write = add v k^T, read = S q); why pure adding blurs memories (collisions); the delta rule (predict, compare, correct = one step of online regression); the gate alpha (Mamba2-style decay) and why both together beat either alone; one honest note on results (from the paper) and on hybrids.
- Every equation shown must match the paper's notation or be explicitly simplified; every number on screen computed or quoted.
- Style: C, Notebook (Lalith picked 2026-11-04): ink and pencil on graph paper, slowwww colours, Newsreader italic titles, Kalam hand. Colour-linked notation from look.json. Keep numbers in hatched cells readable (halo or lighter hatch).
