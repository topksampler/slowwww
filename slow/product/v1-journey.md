# slowwww V1: the system

2026-10-17. Spec for the V1 rebuild of the iOS app. Clickable prototype: https://claude.ai/artifact/R5hEjuxv8RbAguQaXuY78K
(source: slow/product/v1-prototype.html). Lalith: keep it simple, show little at a time, design it systematically:
abstractions, then base actions, then layers built only from those actions.

Decided (Lalith, 2026-10-17, "go with recos"): the curator is "your editor"; a new reader starts at 30 minutes;
an unanswered pick applies that evening.

## Layer 0: four things

```
  Piece   one thing you meant to read      waiting > planned > in an issue > read  (or set aside)
  Issue   pieces that fill one sitting     filling > ready > made > read
          always opens with Where we left off, ends with the card
  Editor  the one voice                    speaks only as: note | ask (one question + its pick) | done (+ undo)
  Reader  you, or someone you start one    name, sitting length, ways to read (screen, paper)
```

The list = pieces that are waiting. The shelf = issues that are made. No other nouns.

## Layer 1: eight base actions, one gesture each, everywhere

| action | gesture | on |
|---|---|---|
| add | + button, share sheet, WhatsApp forward | piece, reader |
| change | tap, a sheet opens; drag for length | piece, issue, reader |
| move | hold ~0.4 s, it lifts like a slip (tilt, shadow), drop it | piece |
| remove | draw a pencil line through it, right to left; past half it stays crossed out | piece, reader |
| undo | the word "undo" on every done; crossed-out rows read "X set aside. undo" | anything |
| tell | write in the bar, or on the card | editor |
| answer | tap a word, or do nothing and the pick applies tonight | editor |
| make | "Make it now", or "go now" | issue |

Read (open an issue) is the ninth and trivial.

**No system controls** (Lalith hates them): no red delete, no iOS alerts or popovers, no edit mode, no swipe
buttons. Nothing asks "are you sure"; everything has undo. The one irreversible thing (clear the reader file)
is hold-to-confirm: an ink line fills under the words over 1.5 s.

## Layer 2: six parts, built only from the actions

```
  Row     a piece or an issue on a line     change, move, remove
  Ruler   sitting length, 15 to 60 min      change (drag, follows the finger, snaps to the minute)
  Note    the editor's line, in pencil      editor note
  Chip    a word you can tap                answer (editor's pick marked)
  Bar     strip at the bottom               tell, add
  Sheet   one thing, opened up              change, remove, undo
```

## Layer 3: four tabs, one per thing (Lalith, 2026-10-17: "tabs are needed... but it needs to be designed")

```
  Next issue   the issue: ruler + Make it now, editor note, contents, editor bar
  List         the pieces: one question card, rows (hold to move, cross out to set aside), editor bar
  Shelf        made issues and threads
  You          the reader: name, length, ways to read, readers at your door, gift, house, hold to clear
```

The editor is not a tab: it is the note line and the bar on Next issue and List. Tab bar = a printed running
foot: serif label, live mono value under it (16 of 30, 4 waiting, 3 issues, Lalith), heavy ink rule over the
open tab, italic label when open, small drawn glyphs (no system icons). One pencil dot on List when the editor
has a question; the only badge in the app. First minute and an arriving issue are full screens without tabs;
everything else is a sheet over a tab.

## Layer 4: journeys as base actions

```
  first minute        add piece > change name > change length
  share a link        add piece > editor asks > answer, or nothing
  change your mind    change | move | remove > undo
  go now              make issue
  issue arrives       read issue
  feedback            tell editor, on the card
  start one for       add reader > change reader > add piece
  family              several readers, one door
```

## Build order

1 the four tabs and the running-foot tab bar, with Ruler, Rows, Note, Bar; 2 custom Row gestures (strike, lift) and undo; 3 editor note + one
question with pick and evening deadline; 4 share extension writing a slip at once; 5 bar commands
("go now", "make it N minutes", "skip X", "what are you doing?"); 6 the issue screen and card; 7 gifts, household.
