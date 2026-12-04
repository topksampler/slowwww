# One scene, several animation engines

We are testing whether an animation engine makes our explainer videos better than our current hand-drawn SVG kit. Every engine animates THE SAME 33.312 s scene against THE SAME narration (already recorded; you do not touch audio). The comparison is about motion and clarity, so keep the shared palette and content below and play to your engine's strengths in HOW things move.

## Files (all local, never render on /mnt/project-files: it is a slow network mount)
- /tmp/w/words.json : narration words with absolute start `t` and `end` seconds. duration 33.312.
- /tmp/w/voice.wav : the narration (listen-free reference; you may use it only to check timing, don't mux it).
- /tmp/w/fonts/ : Kalam-400/700 (hand labels), Newsreader-Italic (titles), CaveatBrush (accent) as woff2. JetBrains Mono is installed system-wide (code).
- /tmp/w/cur/sheet.png : stills of the current version of this scene (static, nothing moves: it marks the move with a red X and a second arrow).

## Output contract (required)
- `/tmp/w/<engine>/picture.mp4`: 1920x1080, 30 fps, H.264 yuv420p, NO audio, duration 33.312 s (+-0.04). Pad the end by holding the last frame if needed.
- `/tmp/w/<engine>/events.json`: `[{"id": "...", "t": seconds}]` with the time each storyboard event below STARTS visibly moving in your render, taken from your own code (not guessed). Use exactly the ids below.
- `/tmp/w/<engine>/src/`: the full source that produced it, plus `RUN.md` with the exact commands to reproduce, and `NOTES.md` (max 15 lines): what the engine made easy, what fought you, install problems, render time, licence of the engine.
- Every visible thing must be readable at 1080p (code >= 30 px, labels >= 28 px).

## Palette (from the episode look; background is a cream notebook)
background #F4F1EA (a faint grid #ddd6c6 at 24 px is welcome), ink #1C1B19, quiet #857f73, key #2F4C9C (blue), value #2E7D4F (green), beta #B5832A (amber), error #C2412D (red), gate #7A4FA0 (purple, the string objects), mark #A8326E, highlighters hlYellow #F6E27A hlPink #F4B6C2 hlMint #BFE8D0, terminal bg #23221F text #EDE8DC good #8FD19E dim #9C968A. Stack zone tinted mint, heap zone tinted pink.

## Layout (asymmetric, not centred)
Left ~45%: code panel on top (title `cast.cpp`), terminal panel below it (title `./cast`). Right ~55%: a STACK column holding two string objects `a` (top) and `b` (lower), and a HEAP area to their right holding one character buffer drawn as a strip `x x x x ... x` labelled `100 chars`. Each string object is a small handle with three slots: `ptr | size | cap`. Values: a = {ptr: ...2b0, size: 100, cap: 100}. An arrow runs from a.ptr to the heap buffer.

## Storyboard (times are the narration words; land each event ON its word, never early by more than 0.15 s)
| id | anchor word (t) | what happens |
|---|---|---|
| ctx | 0.0 | already on screen at 0: code line 1 `std::string a(100, 'x');` and line 2 `std::string&& r = std::move(a);` (line 2 dimmed), object a with arrow to heap buffer. A quiet settle-in, nothing big. |
| line | "next line" 1.62 | code line 3 `std::string b = std::move(a);` appears (typed or revealed). |
| b_appears | "B," 3.42 | object b appears in the stack, empty: ptr null, size 0, cap 0. |
| move_hl | "standard move" 5.14 | `std::move(a)` in line 3 gets highlighted; a small tag on a: `rvalue: take me`. |
| steal | "move constructor runs" 7.90 (main motion until ~9.0) | THE CLIMAX. The pointer is physically taken: a's ptr value (and the arrow tail) travels from a to b; the arrow now runs from b.ptr to the SAME heap buffer, which does not move. size and cap travel too. a's slots become null / 0 / 0. |
| term_b | "B's data" 9.86 | terminal types `b.data() = 0x555e20ed12b0`; the `2b0` is emphasised (and matched to b.ptr). |
| same_addr | "same address" 12.52 | show that this is the address a had (a ghost/echo of a's old ptr, or a link between them). |
| a_zero | "size 0" 16.10 | terminal types `a.size() = 0`; a's size slot reads 0 (if not already obvious, make it obvious). |
| theft | "theft" 19.14 | title lands: `a move is a theft` (Newsreader italic, pink highlighter). |
| replay | "takes" 20.80 | the steal path is traced again (quick replay or glowing path a -> b). |
| valid | "empty" 24.20 | label on a: `empty, but valid` (calm, not an error colour). |
| no_copy | "no characters copied" 26.20 | heap buffer pulses but stays put; a counter `chars copied: 0`. |
| handle | "few slots" 28.56 | b's three slots light up one by one (ptr, size, cap) = the only things copied; small note `like vector's 24-byte handle` at "24" 30.92. |
| end | 33.0 | hold. |

Teacher persona: confident, a bit excited. Motion should explain, not decorate: one main thing moves at a time, the eye always knows where to look, and the steal is the biggest motion in the scene. Keep camera moves gentle or none.

When done, render, then run `ffprobe` on picture.mp4 to confirm size, fps, duration, and look at 6+ stills at event times yourself (extract with ffmpeg to /tmp/w/<engine>/stills/) and fix anything clipped, overlapping, unreadable or off-time before you finish. Report: path, render time, the NOTES.md content, and any storyboard event you could not do.
