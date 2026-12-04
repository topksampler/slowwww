# Byte Pair Encoding

The tokenizer used by GPT-2, GPT-4, Llama and Mistral rests on one small algorithm. This chapter builds it from nothing, in a few dozen lines of Python, following the `BasicTokenizer` in `minbpe`. Every tokenizer does three things: it is **trained** on some text to produce a vocabulary, it **encodes** text into tokens, and it **decodes** tokens back into text. We will write all three.

## Starting from bytes

The algorithm is called *byte level* BPE because it does not start from characters. It starts from the UTF-8 encoding of the string, which turns any text in any language into a sequence of bytes, each an integer from 0 to 255.

```python
text = "안녕"
print([ord(c) for c in text])   # Unicode code points
print(list(text.encode("utf-8")))  # UTF-8 bytes

# [50504, 45397]
# [236, 149, 136, 235, 133, 149]
```

Two Korean characters become six bytes. That is the trade. Working on bytes means the starting vocabulary is tiny (256 symbols) and nothing is ever "unknown", since every possible string is some sequence of bytes. The cost is that the sequences are long, and long sequences are expensive for a Transformer with a fixed context length. BPE exists to win that length back.

## The idea, by hand

The algorithm is easiest to see on a toy string. Take the example from the Wikipedia article on byte pair encoding:

```text
aaabdaaabac
```

Find the pair of adjacent symbols that occurs most often. Here it is `aa`. Replace every occurrence with a brand new symbol, say `Z`, and remember that `Z = aa`. Now repeat: find the most common pair in the new sequence, mint a new symbol for it, record the rule. After three rounds Wikipedia arrives at

```text
XdXac      where  X = ZY,  Y = ab,  Z = aa
```

The sequence went from eleven symbols to five, and the three rules are enough to undo the compression exactly. That is all BPE is: repeatedly merge the most frequent adjacent pair into a new token, and keep the list of merges.

`minbpe` does the same thing on bytes. It always allocates the 256 single bytes as the first 256 tokens, so in our string `a` is 97, `b` is 98, `c` is 99 and `d` is 100 (their ASCII values). The first merge mints token 256, the next 257, and so on. Training with a vocabulary of 256 + 3 performs exactly three merges:

```python
from minbpe import BasicTokenizer
tokenizer = BasicTokenizer()
text = "aaabdaaabac"
tokenizer.train(text, 256 + 3, verbose=True)
print(tokenizer.encode(text))
print(tokenizer.decode([258, 100, 258, 97, 99]))
```

```text
merge 1/3: (97, 97) -> 256 (b'aa') had 4 occurrences
merge 2/3: (256, 97) -> 257 (b'aaa') had 2 occurrences
merge 3/3: (257, 98) -> 258 (b'aaab') had 2 occurrences
[258, 100, 258, 97, 99]
aaabdaaabac
```

The details differ from the hand-worked version, because ties between equally frequent pairs can be broken either way (here the counting is also over overlapping pairs: `aaa` contains `aa` twice). The result has the same shape: five tokens, `X d X a c`, where `X` is 258.

## Counting pairs

Two helper functions do all the real work. The first counts how often each consecutive pair appears:

```python
def get_stats(ids, counts=None):
    """
    Given a list of integers, return a dictionary of counts of consecutive pairs
    Example: [1, 2, 3, 1, 2] -> {(1, 2): 2, (2, 3): 1, (3, 1): 1}
    Optionally allows to update an existing dictionary of counts
    """
    counts = {} if counts is None else counts
    for pair in zip(ids, ids[1:]): # iterate consecutive elements
        counts[pair] = counts.get(pair, 0) + 1
    return counts
```

`zip(ids, ids[1:])` is the Pythonic way to walk over adjacent elements. The optional `counts` argument lets us add up counts across several separate lists, which will matter in the next chapter.

## Merging a pair

The second helper replaces every occurrence of a pair with a new token id:

```python
def merge(ids, pair, idx):
    """
    In the list of integers (ids), replace all consecutive occurrences
    of pair with the new integer token idx
    Example: ids=[1, 2, 3, 1, 2], pair=(1, 2), idx=4 -> [4, 3, 4]
    """
    newids = []
    i = 0
    while i < len(ids):
        # if not at the very last position AND the pair matches, replace it
        if ids[i] == pair[0] and i < len(ids) - 1 and ids[i+1] == pair[1]:
            newids.append(idx)
            i += 2
        else:
            newids.append(ids[i])
            i += 1
    return newids
```

Note the bounds check: at the last position there is no next element, so we must not look for one.

## Training

Training is a loop around those two functions. We decide in advance how big the vocabulary should be; the number of merges is that size minus the 256 bytes we start with. Each iteration counts pairs, picks the most frequent, mints the next id, and rewrites the sequence.

```python
def train(self, text, vocab_size, verbose=False):
    assert vocab_size >= 256
    num_merges = vocab_size - 256

    # input text preprocessing
    text_bytes = text.encode("utf-8") # raw bytes
    ids = list(text_bytes) # list of integers in range 0..255

    # iteratively merge the most common pairs to create new tokens
    merges = {} # (int, int) -> int
    vocab = {idx: bytes([idx]) for idx in range(256)} # int -> bytes
    for i in range(num_merges):
        # count up the number of times every consecutive pair appears
        stats = get_stats(ids)
        # find the pair with the highest count
        pair = max(stats, key=stats.get)
        # mint a new token: assign it the next available id
        idx = 256 + i
        # replace all occurrences of pair in ids with idx
        ids = merge(ids, pair, idx)
        # save the merge
        merges[pair] = idx
        vocab[idx] = vocab[pair[0]] + vocab[pair[1]]

    # save class variables
    self.merges = merges # used in encode()
    self.vocab = vocab   # used in decode()
```

Two data structures come out. `merges` maps a pair of ids to the new id; it is the tokenizer's actual knowledge, and it is ordered, because merges were learned in sequence. `vocab` maps every id to the bytes it stands for, built up by concatenating the bytes of its two parents. It is derived from `merges` and exists to make decoding fast.

The vocabulary size is a hyperparameter. GPT-2 used about 50,000 tokens; the GPT-4 tokenizer uses about 100,000. Bigger vocabularies compress text into shorter sequences, at the cost of a larger embedding table and rarer individual tokens.

### Watching it learn

`minbpe` ships with a test text: the Wikipedia article on Taylor Swift, about 185,000 characters. Here are the first twenty merges the `BasicTokenizer` learns from it:

```text
merge 1/20: (101, 32) -> 256 (b'e ') had 2981 occurrences
merge 2/20: (44, 32) -> 257 (b', ') had 2961 occurrences
merge 3/20: (100, 32) -> 258 (b'd ') had 2617 occurrences
merge 4/20: (46, 32) -> 259 (b'. ') had 2560 occurrences
merge 5/20: (114, 32) -> 260 (b'r ') had 2428 occurrences
merge 6/20: (50, 48) -> 261 (b'20') had 2365 occurrences
merge 7/20: (115, 32) -> 262 (b's ') had 2053 occurrences
merge 8/20: (105, 110) -> 263 (b'in') had 2006 occurrences
merge 9/20: (111, 110) -> 264 (b'on') had 1815 occurrences
merge 10/20: (114, 105) -> 265 (b'ri') had 1805 occurrences
merge 11/20: (116, 32) -> 266 (b't ') had 1802 occurrences
merge 12/20: (116, 104) -> 267 (b'th') had 1737 occurrences
merge 13/20: (101, 258) -> 268 (b'ed ') had 1736 occurrences
merge 14/20: (257, 261) -> 269 (b', 20') had 1705 occurrences
merge 15/20: (97, 110) -> 270 (b'an') had 1487 occurrences
merge 16/20: (97, 114) -> 271 (b'ar') had 1360 occurrences
merge 17/20: (101, 260) -> 272 (b'er ') had 1356 occurrences
merge 18/20: (121, 32) -> 273 (b'y ') had 1248 occurrences
merge 19/20: (97, 108) -> 274 (b'al') had 1164 occurrences
merge 20/20: (267, 256) -> 275 (b'the ') had 1142 occurrences
```

It is worth reading this list slowly. The first merge is "e" followed by a space, because English words very often end in "e". Commas and full stops followed by spaces come next. Token 261, "20", appears because a Wikipedia article is full of years like 2006 and 2014. Merges build on merges: token 268 is "e" plus token 258 ("d "), giving "ed ", and by merge 20 the tokenizer has assembled "the " out of "th" and "e ".

Merge 14 is a warning sign. Token 269 is ", 20", a comma, a space and the start of a year, glued into one symbol because the text is full of dates like "June 13, 2008". It is a statistically sensible merge and a semantically silly one. The next chapter is about preventing exactly this.

How much does this compress? The text is 185,768 bytes. After 20 merges it encodes to 147,440 tokens, a ratio of 1.26. After 256 merges it is 78,746 tokens, a ratio of 2.36. Either way, decoding the tokens gives back the original text exactly.

## Decoding

Decoding is the easy direction. Look up the bytes for each id, join them, and decode the bytes as UTF-8:

```python
def decode(self, ids):
    # given ids (list of integers), return Python string
    text_bytes = b"".join(self.vocab[idx] for idx in ids)
    text = text_bytes.decode("utf-8", errors="replace")
    return text
```

The `errors="replace"` matters. Not every sequence of bytes is valid UTF-8; a byte like 128 can only appear as the continuation of a multi-byte character, never on its own. A language model can perfectly well emit such a token, and strict decoding would crash. With `errors="replace"` the invalid bytes become the Unicode replacement character instead:

```python
print(repr(tokenizer.decode([128])))
# '�'
```

## Encoding

Encoding is the subtle direction. Given a new string, we have to apply the merges we learned, and we have to apply them in the order we learned them, because later merges are built out of earlier ones.

```python
def encode(self, text):
    # given a string text, return the token ids
    text_bytes = text.encode("utf-8") # raw bytes
    ids = list(text_bytes) # list of integers in range 0..255
    while len(ids) >= 2:
        # find the pair with the lowest merge index
        stats = get_stats(ids)
        pair = min(stats, key=lambda p: self.merges.get(p, float("inf")))
        # subtle: if there are no more merges available, the key will
        # result in an inf for every single pair, and the min will be
        # just the first pair in the list, arbitrarily
        # we can detect this terminating case by a membership check
        if pair not in self.merges:
            break # nothing else can be merged anymore
        # otherwise let's merge the best pair (lowest merge index)
        idx = self.merges[pair]
        ids = merge(ids, pair, idx)
    return ids
```

At each step we look at all the adjacent pairs currently in the sequence and ask which of them was learned *earliest* during training, that is, which has the lowest merge id. We merge that one and repeat. When none of the pairs present appear in `merges` at all, every pair maps to infinity, `min` just returns whichever pair came first, and the membership check stops the loop.

Running the 256-merge tokenizer on a short phrase shows the result:

```python
ids = tokenizer.encode("the year 2024")
print(ids)
print([tokenizer.decode([i]) for i in ids])

# [275, 121, 460, 260, 261, 497]
# ['the ', 'y', 'ea', 'r ', '20', '24']
```

The tokens are not words. They are whatever chunks happened to be frequent in the training text. That single observation explains a good share of the list at the end of Chapter 1: a model that sees "the year" as `the `, `y`, `ea`, `r ` has no direct view of the letters it is being asked to spell or reverse.
