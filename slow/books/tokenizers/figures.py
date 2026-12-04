#!/usr/bin/env python3
"""Diagrams for Tokenizers. Every number is computed here, not typed in.

    python3 books/tokenizers/figures.py      # writes books/tokenizers/assets/fig-*.svg

Needs the `regex` module for the split patterns (pip install regex).
"""
import sys
from pathlib import Path

BOOK = Path(__file__).resolve().parent
sys.path.insert(0, str(BOOK.parent.parent / "pipeline"))
from figures import Figure, INK, PENCIL, GREY, RULE, FILL, TINT, W, mono_width, visible  # noqa: E402

OUT = BOOK / "assets"


# ---------------------------------------------------------------- minbpe, as in Chapter 4

def get_stats(ids):
    counts = {}
    for pair in zip(ids, ids[1:]):
        counts[pair] = counts.get(pair, 0) + 1
    return counts


def merge(ids, pair, idx):
    out, i = [], 0
    while i < len(ids):
        if i < len(ids) - 1 and (ids[i], ids[i + 1]) == pair:
            out.append(idx)
            i += 2
        else:
            out.append(ids[i])
            i += 1
    return out


# ---------------------------------------------------------------- Chapter 2: one character, 1 to 4 bytes

def fig_utf8():
    chars = ["h", "é", "안", "\U0001F44B"]
    f = Figure(150)
    lx, x0, bw, gap_in, gap_out = 0, 104, 29, 3, 12
    rows = {"char": 30, "cp": 62, "bytes": 92, "count": 128}
    f.label(lx, rows["char"] - 4, "Character")
    f.label(lx, rows["cp"] - 2, "Code point")
    f.label(lx, rows["bytes"] + 12, "UTF-8 bytes")
    x = x0
    for c in chars:
        bs = list(c.encode("utf-8"))
        width = len(bs) * bw + (len(bs) - 1) * gap_in
        cx = x + width / 2
        if ord(c) > 0xFFFF:  # no colour emoji in print: name it instead
            f.text(cx, rows["char"] - 4, "waving hand", size=10.5, font="hand", fill=PENCIL, anchor="middle")
        else:
            f.text(cx, rows["char"], c, size=24, font="cjk" if ord(c) > 0x2000 else "serif", anchor="middle")
        f.text(cx, rows["cp"] - 4, f"U+{ord(c):04X}", size=8.5, font="mono", anchor="middle")
        f.text(cx, rows["cp"] + 7, f"{ord(c):,}", size=7.5, font="mono", fill=GREY, anchor="middle")
        f.path(f"M{x + 2},{rows['cp'] + 14} L{x + 2},{rows['cp'] + 18} L{x + width - 2},{rows['cp'] + 18} "
               f"L{x + width - 2},{rows['cp'] + 14}", stroke=RULE)
        for k, b in enumerate(bs):
            bx = x + k * (bw + gap_in)
            fill = FILL if len(bs) == 1 else TINT
            f.token(bx, rows["bytes"], str(b), w=bw, h=18, size=8.5, fill=fill)
        n = len(bs)
        f.text(cx, rows["count"], f"{n} byte" + ("s" if n > 1 else ""), size=9, italic=True, fill=GREY, anchor="middle")
        x += width + gap_out
    return f.save(OUT / "fig-utf8.svg")


# ---------------------------------------------------------------- Chapter 4: three merges, by hand

def fig_bpe_merges():
    text = "aaabdaaabac"
    ids = list(text.encode())
    vocab = {i: bytes([i]) for i in range(256)}
    rows = [("Start", None, ids)]
    for k in range(3):
        stats = get_stats(ids)
        pair = max(stats, key=stats.get)
        idx = 256 + k
        vocab[idx] = vocab[pair[0]] + vocab[pair[1]]
        ids = merge(ids, pair, idx)
        rows.append((f"Merge {k + 1}", (pair, idx, stats[pair]), ids))

    name = lambda t: vocab[t].decode()
    lab = lambda t: str(t) if t >= 256 else chr(t)
    f = Figure(28 + len(rows) * 44)
    x0, unit, rh = 132, 22, 20
    f.label(x0 + len(text) * unit + 14, 12, "Tokens", anchor="start")
    for r, (title, info, seq) in enumerate(rows):
        y = 20 + r * 44
        f.label(0, y + 8, title, fill=INK if info else GREY)
        if info:
            (a, b), idx, count = info
            f.text(0, y + 21, f"{lab(a)} + {lab(b)} → {idx}", size=8.5, font="mono", fill=PENCIL)
            f.text(0, y + 32, f"seen {count} times", size=8, italic=True, fill=GREY)
        x = x0
        for t in seq:
            n = len(vocab[t])
            new = info is not None and t == info[1]
            f.token(x, y, name(t), w=n * unit - 3, h=rh, size=9, fill=TINT if new else FILL,
                    stroke=PENCIL if new else INK, sw=0.9 if new else 0.7)
            if t >= 256:
                f.text(x + (n * unit - 3) / 2, y + rh + 9, str(t), size=7, font="mono", fill=GREY, anchor="middle")
            x += n * unit
        f.text(x0 + len(text) * unit + 14, y + 14, str(len(seq)), size=12, font="display", anchor="start")
    return f.save(OUT / "fig-bpe-merges.svg")


# ---------------------------------------------------------------- Chapter 4: what encoding does to a phrase

def fig_encode():
    phrase = "the year 2024"
    pieces = ["the ", "y", "ea", "r ", "20", "24"]       # tokenizer.decode of each id, from the chapter
    ids = [275, 121, 460, 260, 261, 497]
    assert "".join(pieces) == phrase
    bs = list(phrase.encode())
    f = Figure(154)
    x0, unit = 104, 27
    ys = {"text": 14, "bytes": 52, "tokens": 98, "ids": 136}
    f.label(0, ys["text"] + 13, "Text")
    f.label(0, ys["bytes"] + 12, "UTF-8 bytes")
    f.label(0, ys["tokens"] + 13, "Tokens")
    f.label(0, ys["ids"] + 12, "Token ids")
    for k, ch in enumerate(phrase):
        cx = x0 + k * unit + (unit - 3) / 2
        f.text(cx, ys["text"] + 14, visible(ch), size=13, font="mono", anchor="middle",
               fill=GREY if ch == " " else INK)
        f.token(x0 + k * unit, ys["bytes"], str(bs[k]), w=unit - 3, h=17, size=7.5)
    for y1, y2 in ((ys["text"] + 20, ys["bytes"] - 5), (ys["bytes"] + 22, ys["tokens"] - 6), (ys["tokens"] + 25, ys["ids"] - 3)):
        f.arrow(x0 - 14, y1, x0 - 14, y2)
    x = x0
    for p, i in zip(pieces, ids):
        n = len(p.encode())
        w = n * unit - 3
        f.token(x, ys["tokens"], p, w=w, h=20, size=9.5, fill=TINT, stroke=PENCIL, sw=0.9)
        f.text(x + w / 2, ys["ids"] + 12, str(i), size=10, font="mono", fill=PENCIL, anchor="middle")
        x += n * unit
    f.h = 154
    return f.save(OUT / "fig-encode.svg")


# ---------------------------------------------------------------- Chapter 5: the split before merging

GPT2 = r"""'(?:[sdmt]|ll|ve|re)| ?\p{L}+| ?\p{N}+| ?[^\s\p{L}\p{N}]+|\s+(?!\S)|\s+"""
GPT4 = r"""'(?i:[sdmt]|ll|ve|re)|[^\r\n\p{L}\p{N}]?+\p{L}+|\p{N}{1,3}| ?[^\s\p{L}\p{N}]++[\r\n]*|\s*[\r\n]|\s+(?!\S)|\s+"""


def fig_split():
    import regex as re
    s = "HOW'S the year 2024 going?\n\n    print(12345)"
    a, b = re.findall(GPT2, s), re.findall(GPT4, s)
    f = Figure(140)
    x0, size, gap = 50, 8.5, 3.5

    def row(y, name, chunks, other):
        f.label(0, y + 12, name, fill=INK)
        x, line = x0, 0
        for c in chunks:
            w = mono_width(visible(c), size) + 8
            if x + w > W:
                x, line = x0, line + 1
            diff = c not in other
            f.token(x, y + line * 26, c, w=w, h=18, size=size, fill=TINT if diff else FILL,
                    stroke=PENCIL if diff else INK, sw=0.9 if diff else 0.7)
            x += w + gap
        return line

    l2 = row(8, "GPT-2", a, b)
    y4 = 8 + (l2 + 1) * 26 + 14
    l4 = row(y4, "GPT-4", b, a)
    yb = y4 + (l4 + 1) * 26 + 6
    f.line(0, yb, W, yb, stroke=RULE, sw=0.5)
    f.rect(0, yb + 8, 14, 9, fill=TINT, stroke=PENCIL, sw=0.9)
    f.text(20, yb + 16, f"Chunks the two patterns cut differently. BPE merges inside a chunk, never across its edges.",
           size=9.5, italic=True, fill=GREY)
    f.h = yb + 24
    return f.save(OUT / "fig-split.svg")


# ---------------------------------------------------------------- Chapter 8: tiktoken and SentencePiece

def fig_order():
    f = Figure(178)
    bw, bh, gap = 98, 34, 26
    xs = [0, bw + gap, 2 * (bw + gap), 3 * (bw + gap)]
    xs = [x + (W - (4 * bw + 3 * gap)) / 2 for x in xs]

    def lane(y, name, stages, tint):
        f.label(xs[0], y - 7, name, fill=INK)
        for k, (t, sub) in enumerate(stages):
            f.box(xs[k], y, bw, bh, t, sub, fill=TINT if k in tint else FILL, stroke=PENCIL if k in tint else INK)
            if k:
                f.arrow(xs[k - 1] + bw + 3, y + bh / 2, xs[k] - 3, y + bh / 2)

    lane(18, "tiktoken (GPT)", [("text", None), ("UTF-8 bytes", "always 256 to start"),
                                ("BPE on bytes", None), ("tokens", "nothing unknown")], {1, 2})
    y = 96
    lane(y, "SentencePiece (Llama)", [("text", None), ("code points", "the ones seen in training"),
                                       ("BPE on code points", None), ("tokens", None)], {1, 2})
    # rare code points drop to bytes
    fx = xs[1] + bw / 2
    f.path(f"M{fx},{y + bh + 3} L{fx},{y + bh + 22} L{xs[2] - 4},{y + bh + 22}", arrow=True, dash="2.5 2")
    f.rect(xs[2], y + bh + 12, bw * 2 + gap, 20, fill="#ffffff", stroke=INK, sw=0.6, dash="2.5 2")
    f.text(xs[2] + 6, y + bh + 25.5, "byte fallback: <0xEC> <0x95> <0x88>", size=8, font="mono")
    f.text(fx - 4, y + bh + 17, "rare", size=8, italic=True, fill=GREY, anchor="end")
    return f.save(OUT / "fig-order.svg")


# ---------------------------------------------------------------- Chapter 10: where vocabulary size lives

def fig_vocab():
    f = Figure(176)
    top, h = 26, 112
    # token ids
    f.label(0, top - 10, "Token ids")
    for k, t in enumerate([275, 121, 460]):
        f.token(0, top + 14 + k * 24, str(t), w=40, h=18, size=8.5)
    f.arrow(46, top + h / 2, 70, top + h / 2)
    # embedding table: tall, striped by rows
    ex, ew = 76, 70
    f.label(ex, top - 10, "Embedding", fill=PENCIL)
    f.rect(ex, top, ew, h, fill=TINT, stroke=PENCIL, sw=0.9)
    for k in range(1, 14):
        f.line(ex, top + k * h / 14, ex + ew, top + k * h / 14, stroke=PENCIL, sw=0.3)
    f.rect(ex, top + 5 * h / 14, ew, h / 14, fill=PENCIL, stroke=PENCIL, sw=0.3)
    f.text(ex + ew / 2, top + h + 12, "V rows × d", size=8.5, font="mono", fill=PENCIL, anchor="middle")
    f.arrow(ex + ew + 4, top + h / 2, ex + ew + 26, top + h / 2)
    # transformer blocks
    tx, tw = ex + ew + 32, 104
    f.label(tx, top - 10, "Transformer")
    for k in range(3):
        f.box(tx, top + 6 + k * 35, tw, 28, "attention + MLP", fill=FILL)
    f.text(tx + tw / 2, top + h + 12, "same size for any V", size=8.5, italic=True, fill=GREY, anchor="middle")
    f.arrow(tx + tw + 4, top + h / 2, tx + tw + 26, top + h / 2)
    # LM head and the distribution
    hx, hw = tx + tw + 32, 62
    f.label(hx, top - 10, "LM head", fill=PENCIL)
    f.rect(hx, top + 28, hw, 56, fill=TINT, stroke=PENCIL, sw=0.9)
    for k in range(1, 9):
        f.line(hx + k * hw / 9, top + 28, hx + k * hw / 9, top + 84, stroke=PENCIL, sw=0.3)
    f.text(hx + hw / 2, top + h + 12, "d × V", size=8.5, font="mono", fill=PENCIL, anchor="middle")
    f.arrow(hx + hw + 4, top + h / 2, hx + hw + 22, top + h / 2)
    px = hx + hw + 26
    heights = [6, 22, 9, 4, 30, 12, 5, 8, 3, 15, 4, 7]
    for k, ht in enumerate(heights):
        f.rect(px + k * 4.3, top + 84 - ht, 3, ht, fill=INK if ht == 30 else GREY, stroke="none", sw=0, rx=0)
    f.text(px + 26, top + h + 12, "V scores", size=8.5, italic=True, fill=GREY, anchor="middle")
    f.line(0, 160, W, 160, stroke=RULE, sw=0.5)
    f.rect(0, 166, 14, 9, fill=TINT, stroke=PENCIL, sw=0.9)
    f.text(20, 174, "The two places that grow with every token you add to the vocabulary.", size=9.5, italic=True, fill=GREY)
    return f.save(OUT / "fig-vocab.svg")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for fn in (fig_utf8, fig_bpe_merges, fig_encode, fig_split, fig_order, fig_vocab):
        print("wrote", fn())
