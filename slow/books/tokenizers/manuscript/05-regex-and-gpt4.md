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

`re.findall` walks the string from left to right, and at each position tries the alternatives in order until one matches; the matches are collected into a list. On a plain sentence, the letter rule does all the work:

```python
print(re.findall(GPT2_SPLIT_PATTERN, "Hello world how are you"))
print(re.findall(GPT2_SPLIT_PATTERN, "Hello world123 how are you"))
# ['Hello', ' world', ' how', ' are', ' you']
# ['Hello', ' world', '123', ' how', ' are', ' you']
```

"Hello" matches as a run of letters and stops at the space, because a space is not a letter. Then " world" matches as an optional space plus letters, and so on. Add digits and they come out as their own chunk, because the letter rule stops at the first digit and the number rule picks up from there.

The important thing is what happens next. The tokenizer does not encode the string as a whole. It encodes each chunk independently and concatenates the results. Merges can therefore only happen inside a chunk, never across two. The "e" at the end of "Hello" and the space before "world" sit in different chunks and can never be merged into the "e plus space" token that topped the list in the last chapter. The regex is a blunt but effective way of saying which merges are not allowed to happen: none across letters, numbers, punctuation and whitespace.

That leading space is also why the tokens in Chapter 1 were " is" and " the": the space belongs to the word after it.

## Quirks in the pattern

Karpathy is not fond of the apostrophe rules. They are hardcoded for the plain ASCII apostrophe, so a typographic apostrophe behaves completely differently, and they only list lowercase letters:

```python
print(re.findall(GPT2_SPLIT_PATTERN, "how's house"))
print(re.findall(GPT2_SPLIT_PATTERN, "how’s house"))
print(re.findall(GPT2_SPLIT_PATTERN, "HOW'S HOUSE"))
# ['how', "'s", ' house']
# ['how', '’', 's', ' house']
# ['HOW', "'", 'S', ' HOUSE']
```

OpenAI's own code has a comment admitting the pattern should have been case-insensitive. The rules are also specific to English; other languages that use apostrophes differently get tokenized inconsistently.

Punctuation is caught by the rule for "anything that is not whitespace, a letter or a number", so a run like "!!!?" becomes its own chunk. The whitespace rule is the subtlest. `\s+(?!\S)` uses a negative lookahead to match a run of spaces up to, but not including, the last one. That last space is left behind so it can attach to the following word:

```python
print(re.findall(GPT2_SPLIT_PATTERN, "Hello      you"))
# ['Hello', '     ', ' you']
```

" you" with a leading space is a very common token. Without this trick, extra spaces would change how the following word is tokenized; with it, the word always comes out as " you" and the surplus spaces are split off on their own. The GPT-2 tokenizer really likes the form "space followed by letters", and the pattern is built to keep producing it.

On a snippet of Python the pattern splits often, at every change of category:

```python
code = 'for i in range(1, 101):\n    if i % 3 == 0:\n        print("Fizz")'
print(re.findall(GPT2_SPLIT_PATTERN, code))
# ['for', ' i', ' in', ' range', '(', '1', ',', ' 101', '):', '\n   ',
#  ' if', ' i', ' %', ' 3', ' ==', ' 0', ':', '\n       ', ' print',
#  '("', 'Fizz', '")']
```

## What the pattern does not tell you

You might guess that OpenAI trained GPT-2's tokenizer by chunking text with this pattern and running BPE inside each chunk. That is not quite the whole story. Paste the Python snippet into the Tiktokenizer app and every one of those indentation spaces is still a separate token 220. If the tokenizer had simply been trained with BPE on these chunks, runs of spaces would surely have been merged. Some additional rule, never documented, kept them apart.

We cannot check, because OpenAI never released the training code for the GPT-2 tokenizer. What they released is inference code: it takes the finished merges and applies them to new text. Whatever the training procedure was, it was more than "chunk it and run BPE".

## tiktoken and the GPT-4 pattern

OpenAI's official tokenization library is `tiktoken`. Like the GPT-2 release, it is inference only: you can encode and decode with OpenAI's tokenizers, but you cannot train one. Encoding the same text with the GPT-2 and GPT-4 tokenizers shows the whitespace difference from Chapter 1 directly: under GPT-2 runs of spaces stay unmerged, under GPT-4 they merge.

To run the tokenizers, `tiktoken` has to publish their definitions, and the file `tiktoken_ext/openai_public.py` contains them. The GPT-2 pattern there is written slightly differently from the one in OpenAI's original code but is equivalent, just faster to execute. The GPT-4 pattern, under the name `cl100k_base`, is genuinely different.

## GPT-2 versus GPT-4

Karpathy declines to walk through the GPT-4 pattern symbol by symbol (he suggests stepping through it with the regex documentation and a chatbot), but its main changes are easy to see by running both on the same string:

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

![The same string cut by both patterns, spaces shown as dots. GPT-4 keeps ’S with its word, caps numbers at three digits, and treats newlines and runs of spaces differently.](assets/fig-split.svg)

Three differences show up:

1. **Case-insensitive contractions.** GPT-2 only recognises lowercase contractions, so "HOW'S" splits into "HOW", "'" and "S". The `(?i:...)` in the GPT-4 pattern fixes that, and "'S" stays together.
2. **Numbers in groups of at most three digits.** `\p{N}{1,3}` means GPT-4 never merges more than three digits into one token. "2024" becomes "202" and "4", and "12345" becomes "123" and "45". This caps the strange, arbitrary number tokens we saw in Chapter 1, though it does not make them disappear.
3. **Different whitespace handling.** Newlines are kept with the punctuation before them, and runs of spaces are treated separately, which matters a great deal for code, where indentation is mostly spaces.

As with GPT-2, none of these choices are documented. We get the pattern and have to infer the reasons. Along with the new pattern, the vocabulary grew from about 50,000 tokens to about 100,000.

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

## OpenAI's encoder.py

The last stop in this chapter is the file OpenAI released with GPT-2, `encoder.py`. Karpathy dislikes the name, since the file is a whole tokenizer that both encodes and decodes, but it is short and, with what we have built, readable.

At the bottom it loads two files, `encoder.json` and `vocab.bpe`. Download and inspect them and they turn out to be exactly our two data structures under different names. Their `encoder` is our `vocab` (inverted: it maps strings to integers rather than integers to bytes), and their `vocab.bpe`, confusingly, holds our `merges`. Those two objects are all you need to represent a trained tokenizer.

The one confusing extra is a `byte_encoder` and `byte_decoder`, a separate layer that runs before encoding and after decoding. Karpathy calls it a spurious implementation detail, not deep or interesting, and skips it. Ignoring that layer, the heart of the file is a function called `bpe`, and its loop is the same as ours: find the pair with the best rank among those present, merge it everywhere, and repeat until no known pair remains. The code is a little messy, but algorithmically it is identical to what we wrote in the last chapter.
