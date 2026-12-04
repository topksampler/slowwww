# Splitting text before merging

The `BasicTokenizer` of the last chapter is a complete BPE tokenizer, and it is not what GPT uses. It runs directly on the whole text, so it happily merges across any boundary at all. We saw the result: a token for ", 20", glued together from punctuation, a space and digits. OpenAI's GPT-2 paper points out the same problem with a different example. Left alone, BPE learns many versions of a common word, such as "dog", "dog.", "dog!" and "dog?", spending vocabulary slots on combinations of a word and its punctuation instead of on new words.

The fix introduced with GPT-2, and still in use in GPT-4, is a preprocessing stage. Before any merging, the text is split into chunks by a regular expression that separates letters, numbers, punctuation and whitespace. BPE then runs inside each chunk independently, so no merge can ever cross a category boundary.

## The split patterns

`minbpe` includes both of OpenAI's patterns, copied from the `tiktoken` library:

```python
GPT2_SPLIT_PATTERN = r"""'(?:[sdmt]|ll|ve|re)| ?\p{L}+| ?\p{N}+| ?[^\s\p{L}\p{N}]+|\s+(?!\S)|\s+"""
GPT4_SPLIT_PATTERN = r"""'(?i:[sdmt]|ll|ve|re)|[^\r\n\p{L}\p{N}]?+\p{L}+|\p{N}{1,3}| ?[^\s\p{L}\p{N}]++[\r\n]*|\s*[\r\n]|\s+(?!\S)|\s+"""
```

They need the third-party `regex` module rather than Python's built-in `re`, because they use Unicode classes: `\p{L}` matches any letter in any script, `\p{N}` any numeric character. Read the GPT-2 pattern as a list of alternatives, tried left to right:

- `'(?:[sdmt]|ll|ve|re)`: common English contractions, such as 's, 't, 'll, 've and 're.
- ` ?\p{L}+`: a run of letters, optionally with one space in front.
- ` ?\p{N}+`: a run of numbers, optionally with a space in front.
- ` ?[^\s\p{L}\p{N}]+`: a run of anything that is not whitespace, a letter or a number (punctuation, symbols), optionally with a space.
- `\s+(?!\S)` and `\s+`: whitespace. The first form grabs a run of spaces but leaves the last one, so that it can attach to the following word as its leading space.

That leading space is why the tokens in Chapter 1 were " is" and " the": the space belongs to the word after it.

## GPT-2 versus GPT-4

The GPT-4 pattern refines the GPT-2 one in a few ways that are easy to see by running both on the same string:

```python
import regex as re
s = "HOW'S the year 2024 going?\n\n    print(12345)"
print(re.findall(GPT2_SPLIT_PATTERN, s))
print(re.findall(GPT4_SPLIT_PATTERN, s))
```

```text
['HOW', "'", 'S', ' the', ' year', ' 2024', ' going', '?', '\n\n   ', ' print', '(', '12345', ')']
['HOW', "'S", ' the', ' year', ' ', '202', '4', ' going', '?\n\n', '   ', ' print', '(', '123', '45', ')']
```

Three differences show up:

1. **Case-insensitive contractions.** GPT-2 only recognises lowercase contractions, so "HOW'S" splits into "HOW", "'" and "S". The `(?i:...)` in the GPT-4 pattern fixes that, and "'S" stays together.
2. **Numbers in groups of at most three digits.** `\p{N}{1,3}` means GPT-4 never merges more than three digits into one token. "2024" becomes "202" and "4", and "12345" becomes "123" and "45". This caps the strange, arbitrary number tokens we saw in Chapter 1, though it does not make them disappear.
3. **Different whitespace handling.** Newlines are kept with the punctuation before them, and runs of spaces are treated separately, which matters a great deal for code, where indentation is mostly spaces.

## The RegexTokenizer

Adding the split to the tokenizer is a small change. During training, the text is first cut into chunks, each chunk becomes its own list of bytes, and pair counts are added up across all chunks. Merges are applied inside each chunk:

```python
text_chunks = re.findall(self.compiled_pattern, text)
ids = [list(ch.encode("utf-8")) for ch in text_chunks]

for i in range(num_merges):
    stats = {}
    for chunk_ids in ids:
        # passing in stats will update it in place, adding up counts
        get_stats(chunk_ids, stats)
    pair = max(stats, key=stats.get)
    idx = 256 + i
    ids = [merge(chunk_ids, pair, idx) for chunk_ids in ids]
    merges[pair] = idx
    vocab[idx] = vocab[pair[0]] + vocab[pair[1]]
```

This is why `get_stats` took an optional `counts` argument. Encoding works the same way: split, encode every chunk with the procedure from the last chapter, and concatenate the results.

Here are the first twenty merges of the `RegexTokenizer` on the same Taylor Swift article:

```text
merge 1/20: (101, 114) -> 256 (b'er') had 2359 occurrences
merge 2/20: (50, 48) -> 257 (b'20') had 2187 occurrences
merge 3/20: (111, 114) -> 258 (b'or') had 2076 occurrences
merge 4/20: (105, 110) -> 259 (b'in') had 2006 occurrences
merge 5/20: (101, 100) -> 260 (b'ed') had 1876 occurrences
merge 6/20: (32, 116) -> 261 (b' t') had 1824 occurrences
merge 7/20: (111, 110) -> 262 (b'on') had 1815 occurrences
merge 8/20: (104, 101) -> 263 (b'he') had 1772 occurrences
merge 9/20: (32, 83) -> 264 (b' S') had 1633 occurrences
merge 10/20: (97, 114) -> 265 (b'ar') had 1519 occurrences
merge 11/20: (97, 110) -> 266 (b'an') had 1487 occurrences
merge 12/20: (32, 65) -> 267 (b' A') had 1335 occurrences
merge 13/20: (261, 263) -> 268 (b' the') had 1169 occurrences
merge 14/20: (97, 108) -> 269 (b'al') had 1164 occurrences
merge 15/20: (114, 105) -> 270 (b'ri') had 1156 occurrences
merge 16/20: (118, 260) -> 271 (b'ved') had 1104 occurrences
merge 17/20: (115, 116) -> 272 (b'st') had 1089 occurrences
merge 18/20: (119, 105) -> 273 (b'wi') had 1049 occurrences
merge 19/20: (32, 82) -> 274 (b' R') had 1045 occurrences
merge 20/20: (257, 49) -> 275 (b'201') had 981 occurrences
```

Compare this with the list in the previous chapter. The trailing-space tokens ("e ", "d ", ", ") are gone, because a space can now only attach to the *front* of a word. Instead we get " t", " S", " A" and " R", word beginnings, and " the" with its leading space. There is no ", 20" any more; numbers only merge with numbers, and "20" grows into "201". Every token stays within one category: letters, numbers, punctuation, or whitespace.

## Special tokens

Real tokenizers have a few extra tokens that never come from text at all. GPT-4 has five:

```python
GPT4_SPECIAL_TOKENS = {
    '<|endoftext|>': 100257,
    '<|fim_prefix|>': 100258,
    '<|fim_middle|>': 100259,
    '<|fim_suffix|>': 100260,
    '<|endofprompt|>': 100276
}
```

`<|endoftext|>` separates documents during training, so the model learns that what follows it is unrelated to what came before. The "fim" tokens support fill-in-the-middle, where a model writes code that goes between a given prefix and suffix. Special tokens get ids after the last merge: if you train a vocabulary of 32,768, the regular tokens use ids 0 to 32,767 and your first special token should be exactly 32,768.

Special tokens are dangerous, and this is where the item in Chapter 1 about an LLM halting at `<|endoftext|>` comes from. If a tokenizer turns the *text* `<|endoftext|>` inside a user's message into the *special token*, an attacker can inject control signals simply by typing them. `tiktoken` and `minbpe` both make you declare your intent explicitly:

```python
tokenizer.register_special_tokens({"<|endoftext|>": 512})

tokenizer.encode("<|endoftext|>hello world", allowed_special="all")
# [512, 263, 301, 111, 340, 258, 509]

tokenizer.encode("<|endoftext|>hello world", allowed_special="none")
# [60, 124, 290, 100, 111, 279, 101, 120, 116, 124, 62, 263, 301, 111, 340, 258, 509]
```

With `"all"`, the string becomes the single special token 512. With `"none"`, it is treated as ordinary characters and spelled out with eleven regular tokens. The default, `"none_raise"`, refuses to encode at all if a special token appears in the text, which is the safe choice and also the default in `tiktoken`.

## Matching GPT-4 exactly

With the GPT-4 split pattern and GPT-4's merges, the `RegexTokenizer` reproduces GPT-4's tokenizer from the `tiktoken` library token for token:

```python
text = "hello123!!!? (안녕하세요!) 😉"

# tiktoken
import tiktoken
enc = tiktoken.get_encoding("cl100k_base")
print(enc.encode(text))
# [15339, 4513, 12340, 30, 320, 31495, 230, 75265, 243, 92245, 16715, 57037]

# ours
from minbpe import GPT4Tokenizer
tokenizer = GPT4Tokenizer()
print(tokenizer.encode(text))
# [15339, 4513, 12340, 30, 320, 31495, 230, 75265, 243, 92245, 16715, 57037]
```

Getting there requires two pieces of archaeology, both handled in `minbpe/gpt4.py`.

**Recovering the merges.** `tiktoken` does not store merges as pairs. It stores `mergeable_ranks`: every token's final bytes and its rank. To get back the pairs, `recover_merges` runs a small BPE over each token's bytes, using only merges of lower rank, until exactly two parts remain. Those two parts are the parents.

```python
def recover_merges(mergeable_ranks):
    merges = {}
    for token, rank in mergeable_ranks.items():
        if len(token) == 1:
            continue # skip raw bytes
        pair = tuple(bpe(mergeable_ranks, token, max_rank=rank))
        assert len(pair) == 2
        # recover the integer ranks of the pair
        ix0 = mergeable_ranks[pair[0]]
        ix1 = mergeable_ranks[pair[1]]
        merges[(ix0, ix1)] = rank
    return merges
```

**The byte shuffle.** For reasons that are probably historical, GPT-4's tokenizer does not map byte *i* to token *i*. The first 256 entries of its ranks are a permutation of the bytes. `GPT4Tokenizer` recovers it and applies it on the way in and undoes it on the way out:

```python
self.byte_shuffle = {i: mergeable_ranks[bytes([i])] for i in range(256)}
self.inverse_byte_shuffle = {v: k for k, v in self.byte_shuffle.items()}
```

Neither detail is deep. Both are the kind of thing that makes tokenization "gnarly": small, undocumented decisions, frozen into a model forever because changing them would change every token it has ever seen.

## Beyond GPT

Many models outside OpenAI, such as Llama and Mistral, use a different library, SentencePiece. The main difference is that SentencePiece runs BPE directly on Unicode code points rather than on UTF-8 bytes, with an option to fall back to bytes for rare characters. The ideas in this book carry over; the details, as Karpathy puts it, are "not too pretty".
