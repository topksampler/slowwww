# Why tokenization matters

Tokenization is a relatively complex and gnarly component of state of the art language models, and it is tempting to treat it as plumbing. That would be a mistake. A lot of the shortcomings of LLMs that look like problems with the neural network, or that otherwise appear mysterious, trace back to tokenization. Understanding it in some detail is the cheapest way to make a lot of LLM behaviour stop being surprising.

## Where we left off: characters

Karpathy's previous lecture, *Let's build GPT from scratch*, already contained a tokenizer, but a very simple one that worked one character at a time. The training data there was a single large Python string, the collected works of Shakespeare:

```text
First Citizen: Before we proceed any further, hear me speak.

All: Speak, speak.

First Citizen: You are all resolved rather to die than to famish?

All: Resolved. resolved.
```

A language model cannot read a string. It needs numbers. The first step was to build a vocabulary of every character that appears anywhere in the training set:

```python
# here are all the unique characters that occur in this text
chars = sorted(list(set(text)))
vocab_size = len(chars)
print(''.join(chars))
print(vocab_size)

# !$&',-.3:;?ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz
# 65
```

The second step was a lookup table in each direction, from character to integer and back:

```python
stoi = { ch:i for i,ch in enumerate(chars) }
itos = { i:ch for i,ch in enumerate(chars) }
encode = lambda s: [stoi[c] for c in s]
decode = lambda l: ''.join([itos[i] for i in l])

print(encode("hii there"))
print(decode(encode("hii there")))

# [46, 47, 47, 1, 58, 46, 43, 56, 43]
# hii there
```

Once a string is a sequence of integers, each integer is used as an index into an embedding table of trainable parameters. With a vocabulary of 65 characters the table has 65 rows:

```python
class BigramLanguageModel(nn.Module):

    def __init__(self, vocab_size):
        super().__init__()
        self.token_embedding_table = nn.Embedding(vocab_size, n_embd)

    def forward(self, idx, targets=None):
        tok_emb = self.token_embedding_table(idx) # (B,T,C)
```

The integer "plucks out" one row of the table, and that row is the vector that represents the token. The vector then feeds into the Transformer as the input at that time step. Everything the model ever learns about a token, it learns through that row.

## From characters to chunks

Character level tokenization is fine for a toy model. Real language models do something more complicated: they work on *chunks* of characters, and they build their vocabulary of chunks with an algorithm called **Byte Pair Encoding** (BPE).

The paper that popularised byte level BPE for language models is OpenAI's GPT-2 paper from 2019, *Language Models are Unsupervised Multitask Learners*. Section 2.2, "Input Representation", describes and motivates the algorithm, and ends with this:

> The vocabulary is expanded to 50,257. We also increase the context size from 512 to 1024 tokens and a larger batchsize of 512 is used.

Recall that in the attention layer of a Transformer, every token attends to a finite list of tokens that came before it. GPT-2's context length is 1,024 *tokens*, up from 512 in GPT-1. Tokens, not characters or words, are the fundamental atoms at the input of the model. Tokenization is the process that turns raw strings into lists of tokens and back again.

Once you notice this you see it everywhere. Search the Llama 2 paper for the word "token" and you get 63 hits; the paper reports, for example, that the model was trained on two trillion tokens. The unit of everything is the token.

## A taste of the trouble

Before getting into the implementation, it is worth listing some of what tokenization is responsible for. Each of the questions below has the same one word answer.

- Why can't an LLM spell words? **Tokenization.**
- Why can't an LLM do super simple string processing, like reversing a string? **Tokenization.**
- Why is an LLM worse at non-English languages, such as Japanese? **Tokenization.**
- Why is an LLM bad at simple arithmetic? **Tokenization.**
- Why did GPT-2 have more trouble than necessary coding in Python? **Tokenization.**
- Why did my LLM abruptly halt when it saw the string `<|endoftext|>`? **Tokenization.**
- What is this weird warning about a "trailing whitespace"? **Tokenization.**
- Why did the LLM break when asked about "SolidGoldMagikarp"? **Tokenization.**
- Why should I prefer YAML over JSON with LLMs? **Tokenization.**
- Why is an LLM not actually end to end language modelling? **Tokenization.**
- What is the real root of suffering? **Tokenization.**

The lecture returns to these at the end. By then most of them answer themselves.

## Seeing tokens

The easiest way to build intuition is to watch a tokenizer work. The Tiktokenizer web app (tiktokenizer.vercel.app) runs tokenization live in the browser: you type a string on the left and see the tokens on the right, each in its own colour.

![The Tiktokenizer web app with the gpt2 tokenizer selected. Each coloured span is one token.](assets/tiktokenizer.png)

<p class="caption">The Tiktokenizer web app showing the GPT-2 tokenizer.</p>

With the `gpt2` tokenizer selected, the example text in the figure comes to 300 tokens. The word "Tokenization" becomes two tokens, 30642 followed by 1634. The token " is" is index 318, and it is three characters long, *including the space in front*. That space matters. Whitespace is part of the string and has to be tokenized along with everything else; visualisations usually hide it for clarity, but the model never gets to ignore it. In the same way " at" is 379 and " the" is 262.

Arithmetic shows how arbitrary the chunks can be. The number 127 is a single token of three characters. The number 677 is two tokens: " 6" (again with the space in front) and "77". The model has to learn, somewhere inside its parameters and purely from training data, that those two tokens together mean the number 677. If it wants to answer that a sum is 804, it has to emit that over two time steps, first " 8" and then "04". A little further down, 1275 is "12" followed by "75", 6773 is " 6" and "773", and 8041 is " 8" and "041". None of these splits mean anything. The model is asked to do arithmetic on numbers it sees through a broken window.

The rest of this book builds the machine that produces those splits.
