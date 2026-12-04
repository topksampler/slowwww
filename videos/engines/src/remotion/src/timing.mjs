// Shared by the composition (via webpack) and gen-events.mjs (via node).
// Every event is anchored on a narration word in words.json; never hand-typed seconds.
export const FPS = 30;

// [id, anchor word, approx time used only to pick the right occurrence]
export const ANCHORS = [
  ["ctx", null, 0],
  ["line", "next", 1.6],
  ["b_appears", "B,", 3.4],
  ["move_hl", "standard", 5.1],
  ["steal", "move", 7.9],
  ["term_b", "B's", 9.9],
  ["same_addr", "same", 12.5],
  ["a_zero", "size", 16.1],
  ["theft", "theft.", 19.1],
  ["replay", "takes", 20.8],
  ["valid", "empty", 24.2],
  ["no_copy", "No", 26.2],
  ["handle", "few", 28.6],
  ["note24", "24", 30.9],
  ["end", "time.", 32.2],
];

export const findWord = (words, w, near) => {
  let best = null;
  for (const x of words) {
    if (x.w !== w) continue;
    if (!best || Math.abs(x.t - near) < Math.abs(best.t - near)) best = x;
  }
  if (!best) throw new Error("word not found: " + w);
  return best;
};

// frame on which each event starts moving: first frame at/after the word onset
export const buildFrames = (data) => {
  const out = {};
  for (const [id, w, near] of ANCHORS) {
    if (id === "ctx") { out[id] = 0; continue; }
    if (id === "end") { out[id] = Math.round(33.0 * FPS); continue; }
    const t = findWord(data.words, w, near).t;
    out[id] = Math.ceil(t * FPS - 1e-6);
  }
  return out;
};
// word helper: frame of any word (for secondary beats inside an event)
export const wordFrame = (data, w, near) => Math.ceil(findWord(data.words, w, near).t * FPS - 1e-6);
