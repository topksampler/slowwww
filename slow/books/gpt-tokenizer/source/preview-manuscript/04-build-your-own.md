# Build your own GPT-4 tokenizer

Reading code is not the same as having written it. Karpathy's suggested progression for studying BPE is to rebuild `minbpe` yourself, step by step, checking yourself against the real thing at each stage. The steps below follow his exercise sheet. Each one should take an evening at most.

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

You will run into the two issues described in Chapter 3. First, the raw merges are not stored directly; you can read the ranks from `enc._mergeable_ranks` and recover the merges with a function like `recover_merges`. Second, GPT-4 permutes its raw bytes, and you can recover that permutation as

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

If you have made it this far, you understand LLM tokenization better than most people who use it. You are not quite done, because Llama, Mistral and many other models use SentencePiece, which runs BPE on Unicode code points instead of UTF-8 bytes. The stretch goal is to rewrite your BPE to work on code points and match the Llama 2 tokenizer.

## Checking your work

`minbpe` has a test suite under `tests/`, run with `pytest`. It is the quickest way to find out whether your encode and decode are truly inverses of each other, and whether your GPT-4 tokenizer really matches `tiktoken` on awkward inputs, such as emoji, Korean text, and strings that contain special tokens.
