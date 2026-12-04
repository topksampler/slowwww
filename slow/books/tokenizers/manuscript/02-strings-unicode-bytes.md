# Strings, Unicode and bytes

The goal is easy to state. We want to take a string, turn it into a sequence of integers from a fixed vocabulary, look each integer up in an embedding table, and hand the resulting vectors to a Transformer. What makes this awkward is that "a string" can be anything people type: English, Korean, mathematical symbols, emoji. Before we can tokenize text, we need to be precise about what text is.

## What a Python string is

Python's documentation answers in one line: strings are immutable sequences of Unicode code points. A code point is just an integer that the Unicode standard assigns to a character. The standard is maintained by the Unicode Consortium, covers roughly 150,000 characters across 161 scripts, and is still being extended (version 15.1 was released in September 2023).

The built-in `ord` gives you the code point of a single character, and `chr` goes the other way:

```python
print(ord("h"), ord("👋"), ord("안"))
# 104 128075 50504
```

`ord` only accepts one character at a time, but a list comprehension turns a whole string into its code points:

```python
s = "안녕하세요 👋 (hello in Korean!)"
print([ord(x) for x in s])
# [50504, 45397, 54616, 49464, 50836, 32, 128075, 32, 40, 104, 101, 108,
#  108, 111, 32, 105, 110, 32, 75, 111, 114, 101, 97, 110, 33, 41]
```

So text is already a sequence of integers. Why not stop here and use code points as tokens? Two reasons. The vocabulary would be enormous, around 150,000 entries, most of them almost never seen. And worse, it would not be stable: the Unicode standard keeps changing, and a model's vocabulary is something we want to fix once and keep.

## Encodings

To find something better we turn to encodings, the rules for turning code points into bytes. Unicode defines three: UTF-8, UTF-16 and UTF-32.

UTF-8 is by far the most common. It turns each code point into between one and four bytes, so it is a variable-length encoding. UTF-32 uses exactly four bytes for every code point, which makes it fixed-length and simple, but it has other drawbacks. Karpathy does not go through every trade-off; he points readers to a blog post on the subject and to the "UTF-8 Everywhere" manifesto, which argues that UTF-8 is preferable to the others. One decisive advantage is that UTF-8 is backwards compatible with plain ASCII: an ASCII file is already a valid UTF-8 file.

The difference is easy to see on a short English word:

```python
print(list("hello".encode("utf-8")))
print(list("hello".encode("utf-16")))
print(list("hello".encode("utf-32")))
# [104, 101, 108, 108, 111]
# [255, 254, 104, 0, 101, 0, 108, 0, 108, 0, 111, 0]
# [255, 254, 0, 0, 104, 0, 0, 0, 101, 0, 0, 0, 108, 0, 0, 0, ...]
```

(The leading 255, 254 is a byte order mark.) For simple characters UTF-16 inserts a zero after every byte, and UTF-32 inserts three. For our purposes that is pure waste. UTF-8 is the one we want.

Our Korean string, encoded in UTF-8, shows the variable length at work. The 26 code points become 39 bytes, because each Korean syllable takes three bytes and the emoji takes four:

```python
print(list(s.encode("utf-8")))
# [236, 149, 136, 235, 133, 149, 237, 149, 152, 236, 132, 184, 236, 154,
#  148, 32, 240, 159, 145, 139, 32, 40, 104, 101, 108, 108, 111, ...]
```

![One character, one to four bytes. Plain ASCII such as h stays a single byte; é takes two, a Korean syllable three, and the waving hand emoji four. That is why the Korean string above grows from 26 code points to 39 bytes.](assets/fig-utf8.svg)

## Why not just use bytes

If we used these bytes directly as tokens, the vocabulary would be exactly 256. That is tiny, which is pleasant in one way: the embedding table and the output layer would both be small. The problem is the other side of the trade. Every piece of text would be stretched into a very long sequence of bytes, and a Transformer can only attend over a limited context. Long sequences mean the model sees much less text at once when predicting what comes next, and attention over them is expensive.

So we want to keep the UTF-8 bytes as our foundation, because they can represent any text at all, but we want a larger vocabulary whose size we can choose as a hyperparameter. The tool for that is the byte pair encoding algorithm, which compresses byte sequences by a variable amount.

## A daydream: no tokenization at all

Karpathy pauses here to say what he would really like: to feed raw bytes straight into the model and delete tokenization entirely. There is research in that direction. A 2023 paper proposes a hierarchical restructuring of the Transformer so that it can take byte sequences directly without attention becoming unaffordable, and its authors conclude that tokenization-free autoregressive modelling is viable at scale.

His view is that this would be wonderful, but that it has not yet been proven out by enough groups at enough scale. Until it is, we compress, and the way we compress is BPE.
