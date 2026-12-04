# Why tokenization matters

Karpathy opens the lecture by admitting that tokenization is his least favourite part of working with large language models. It is fiddly, full of hidden traps, and easy to dismiss as plumbing. His argument for spending two hours on it anyway is simple: a surprising amount of the odd behaviour people notice in language models does not come from the neural network at all. It comes from the step that turns text into numbers before the network ever sees it.

## Where we left off: characters

His previous lecture, *Let's build GPT from scratch*, already contained a tokenizer, though a deliberately naive one. The training data was the collected works of Shakespeare, held in memory as one long Python string. To feed it to a model, every distinct character in that string was given an integer. There turned out to be 65 of them.

```python
chars = sorted(list(set(text)))
stoi = { ch:i for i,ch in enumerate(chars) }
itos = { i:ch for i,ch in enumerate(chars) }
encode = lambda s: [stoi[c] for c in s]
decode = lambda l: ''.join([itos[i] for i in l])
```

With a character-level scheme, the first thousand characters of the text become exactly a thousand tokens. Each token is then used as a row index into an embedding table, a matrix with one row per vocabulary entry (here 65 rows). The row it selects is a vector of trainable parameters, adjusted by backpropagation, and that vector is what the Transformer actually receives at that position. Everything the model ever learns about a token, it learns through that one row.

## From characters to chunks

Production models do not work on characters. They work on chunks of characters, and the vocabulary of chunks is built by an algorithm called **byte pair encoding** (BPE), which is the main subject of this book.

The paper that brought byte-level BPE to language models is OpenAI's GPT-2 paper from 2019. Its section on input representation describes the scheme and lands on a vocabulary of 50,257 tokens and a context of 1,024 tokens. That second number is worth dwelling on. In the attention layers each position looks back at the positions before it, and the limit on how far it can look is counted in tokens, not characters or words. Tokens are the atoms of the model. The Llama 2 paper makes the same point by accident: search it for the word "token" and you get dozens of hits, including the headline figure that the model was trained on two trillion of them.

## A list of symptoms

Before building anything, Karpathy lists the kinds of problems that turn out to be tokenization problems in disguise. The lecture comes back to every one of them in its last hour.

- Language models are bad at spelling, and at simple string manipulation such as reversing a word.
- They do noticeably worse in languages other than English.
- They are unreliable at simple arithmetic.
- GPT-2 was weaker at Python than it needed to be.
- A model may stop dead when it sees the string `<|endoftext|>`.
- APIs warn you about a "trailing whitespace" at the end of a prompt.
- Asking an early GPT about "SolidGoldMagikarp" sent it off on bizarre tangents.
- Structured data is cheaper as YAML than as JSON.

None of these look related, and all of them trace back to how text was cut into tokens.

## Watching a tokenizer work

The quickest way to build intuition is to watch a real tokenizer in a browser. The Tiktokenizer web app runs OpenAI's tokenizers live in JavaScript: you type on the left and see the tokens on the right, each in its own colour, together with a running count.

![The Tiktokenizer web app with the GPT-2 tokenizer selected. Each coloured span is one token.](assets/tiktokenizer.png)

Karpathy pastes in a short block of mixed text and, with the GPT-2 tokenizer selected, it comes to 300 tokens. Reading the colours tells you a lot.

**Spaces belong to words.** The word "Tokenization" at the start of a sentence becomes two tokens. The token for " is" is three characters long, because the space in front of the word is part of it. The same goes for " at" and " the". Visualisations usually hide whitespace, but the model never gets to ignore it.

**Numbers are cut arbitrarily.** In a line of arithmetic, 127 is one token, while 677 is two (" 6" and "77"), and 804 is two again. Four-digit numbers split in whatever way the merges happen to fall: sometimes one token, sometimes two of various shapes. The model has to learn to add numbers that it sees through this broken window.

**The same word has many identities.** "Egg" at the start of a line is two tokens. " egg" with a leading space, in the middle of a sentence, is a single different token. Lowercase "egg" is another token, and "EGG" is yet another split. To the model these are unrelated integers. It has to discover from data alone that they all refer to the same thing.

**Other languages pay more.** Karpathy pastes a short paragraph in Korean. Part of why models do worse outside English is simply that they have seen less non-English text, but the tokenizer has the same bias: it was trained on mostly English data, so English gets long, efficient chunks and other languages get chopped into many small ones. The same sentence costs far more tokens in Korean or Japanese than in English. That means the text is stretched out from the Transformer's point of view, and it fills the fixed context window faster.

**Code can be wasteful.** The last example is a small FizzBuzz program in Python. Under GPT-2, every single space of indentation is its own token (number 220), one after another. The model has to process each of them individually, and an indented file eats through the context window. This is a large part of why GPT-2 was mediocre at Python, and it has nothing to do with the model's intelligence.

## The same text under GPT-4

Switching the app to `cl100k_base`, the tokenizer used by GPT-4, the same block of text drops from 300 tokens to 185. The GPT-4 vocabulary is roughly twice the size (about 100,000 tokens instead of about 50,000), so common sequences get packed into fewer tokens. For the model this is a real gain: with a fixed context length, denser input means it can see roughly twice as much text when predicting the next token.

That does not mean bigger is always better. Every extra vocabulary entry adds a row to the embedding table and an output to the final softmax, and there is a sweet spot that a later chapter returns to.

The most striking change is in the Python code. GPT-4's tokenizer groups runs of spaces together, so four spaces of indentation become a single token and longer runs are merged as well. This was a deliberate choice by OpenAI. It makes Python far denser in tokens, and so part of the improvement in coding ability from GPT-2 to GPT-4 comes not from the network or its training, but from the tokenizer's decision about how to group characters.

With that motivation in place, the lecture turns to code.
