# Build your own GPT-4 tokenizer

At this point in the lecture Karpathy stops to say that the viewer now has everything needed to build a GPT-4 tokenizer. He did exactly that while preparing the lecture, and published the result as the `minbpe` repository, along with an exercise sheet that breaks the job into steps. Reading code is not the same as having written it, so the suggestion is to rebuild `minbpe` yourself, checking against the real thing at each stage and looking at the repository or its tests only when stuck. The steps below follow his exercise sheet.

## Step 1: the BasicTokenizer

Write a `BasicTokenizer` class with three methods:

```python
def train(self, text, vocab_size, verbose=False)
def encode(self, text)
def decode(self, ids)
```

Train it on any text you like and look at the merged tokens. Do they look reasonable? A good default is the `tests/taylorswift.txt` file in the repository, which lets you compare your first merges with the list in Chapter 2.

## Step 2: the RegexTokenizer

Convert your `BasicTokenizer` into a `RegexTokenizer` that takes a regex pattern and splits the text exactly as GPT-4 would. Process the parts separately as before, then concatenate the results. Retrain and compare the merges before and after. You should find that no token now crosses a category boundary: numbers, letters, punctuation, and runs of more than one whitespace character all stay apart. Use the GPT-4 pattern:

```python
GPT4_SPLIT_PATTERN = r"""'(?i:[sdmt]|ll|ve|re)|[^\r\n\p{L}\p{N}]?+\p{L}+|\p{N}{1,3}| ?[^\s\p{L}\p{N}]++[\r\n]*|\s*[\r\n]|\s+(?!\S)|\s+"""
```

## Step 3: match tiktoken

Load the merges from the GPT-4 tokenizer and show that your tokenizer produces identical results to `tiktoken`, in both directions:

```python
# match this
import tiktoken
enc = tiktoken.get_encoding("cl100k_base") # this is the GPT-4 tokenizer
ids = enc.encode("hello world!!!? (안녕하세요!) lol123 😉")
text = enc.decode(ids) # get the same text back
```

You will run into the two issues described at the end of this chapter. First, the raw merges are not stored directly; you can read the ranks from `enc._mergeable_ranks` and recover the merges with a function like `recover_merges`. Second, GPT-4 permutes its raw bytes, and you can recover that permutation as

```python
byte_shuffle = {i: enc._mergeable_ranks[bytes([i])] for i in range(256)}
```

and apply it in both `encode` and `decode`.

## Step 4: special tokens

This step is optional, and in Karpathy's words "irritating, not obviously useful". Add the ability to handle special tokens, so that you match `tiktoken` even when they are present:

```python
import tiktoken
enc = tiktoken.get_encoding("cl100k_base")
ids = enc.encode("<|endoftext|>hello world", allowed_special="all")
```

Without `allowed_special`, `tiktoken` raises an error, and so should you.

## Step 5: beyond OpenAI

If you have made it this far, you understand LLM tokenization better than most people who use it. You are not quite done, because Llama, Mistral and many other models use SentencePiece, which runs BPE on Unicode code points instead of UTF-8 bytes (Chapter 7). The stretch goal is to rewrite your BPE to work on code points and match the Llama 2 tokenizer.

## Your merges versus GPT-4's

Once you can train, you can compare your vocabulary with OpenAI's. The `minbpe` README does this side by side. On one side are GPT-4's merges in the order they were learned, starting after the 256 raw bytes. The very first merge GPT-4 performed was two spaces into a single token, id 256. On the other side are the merges `minbpe` learns from its test text, the Wikipedia article on Taylor Swift, chosen (Karpathy explains) because it is one of the longest articles on Wikipedia.

The two lists look broadly alike, because they come from the same algorithm. Both merge "i" and "n" into "in" early on, and both soon produce " t" (a space then "t"), though at slightly different points. The differences come from the training data. GPT-4 spends early merges on whitespace, which suggests to Karpathy that its tokenizer's training set contained a lot of Python code, while a Wikipedia article has little of that. Train on your own data and you will get something similar, shaped by what you trained on.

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


## Checking your work

`minbpe` has a test suite under `tests/`, run with `pytest`. It is the quickest way to find out whether your encode and decode are truly inverses of each other, and whether your GPT-4 tokenizer really matches `tiktoken` on awkward inputs, such as emoji, Korean text, and strings that contain special tokens.
