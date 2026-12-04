# WordPiece and Unigram

The lecture is about byte pair encoding, because that is what the GPT models use. But BPE is one of three algorithms that between them cover nearly every modern tokenizer, and the last chapter brushed against the other two. SentencePiece's `model_type` option can be set to `unigram` as well as `bpe`, and `shrinking_factor`, the option that was irrelevant to BPE, belongs to Unigram. This chapter, which follows the tokenizers chapter of the Hugging Face LLM course, fills in the rest of the family.

| Algorithm | Used by (examples) | Trains by |
|---|---|---|
| BPE | GPT-2, GPT-4, Llama, Mistral | merging up from small pieces |
| WordPiece | BERT, DistilBERT, MobileBERT | merging up, with a different score |
| Unigram | T5, ALBERT, mBART, XLNet | pruning down from a big vocabulary |

To compare them fairly, the course runs all three on the same toy corpus: five words with their counts.

```text
("hug", 10), ("pug", 5), ("pun", 12), ("bun", 4), ("hugs", 5)
```

The code in this chapter is a short implementation written for this edition, following the course's explanations, and the outputs come from running it.

## WordPiece

WordPiece was developed at Google, first for Japanese and Korean voice search, and became widely known as the tokenizer of BERT in 2018. Google never published its training code, so what the course describes, and what is described here, is a careful reconstruction from the papers.

Training starts like BPE, from single characters, with one twist in notation. Every character that is not at the start of a word gets the prefix `##`, so "hug" begins life as `h ##u ##g`. The prefix records that a piece continues a word rather than starting one, the same distinction Sennrich's `</w>` made from the other end.

The real difference is how the next merge is chosen. BPE merges the most frequent pair. WordPiece divides the pair's frequency by the frequencies of its two parts:

```text
score = freq(pair) / (freq(first) x freq(second))
```

The effect is to prefer pairs whose parts are rarely seen apart. In the toy corpus the most frequent pair is `##u ##g`, which occurs 20 times, but `##u` is everywhere (36 occurrences), so its score is low. Here is the scoring and merging code:

```python
from collections import defaultdict

word_freqs = {"hug": 10, "pug": 5, "pun": 12, "bun": 4, "hugs": 5}
splits = {w: [c if i == 0 else "##" + c for i, c in enumerate(w)]
          for w in word_freqs}

def pair_scores(splits):
    sym, pair = defaultdict(int), defaultdict(int)
    for w, f in word_freqs.items():
        s = splits[w]
        for a in s:
            sym[a] += f
        for a, b in zip(s, s[1:]):
            pair[a, b] += f
    return {p: n / (sym[p[0]] * sym[p[1]]) for p, n in pair.items()}
```

Running three rounds of "score every pair, merge the best one" gives:

```text
('##g', '##s') score 0.0500 -> '##gs'
('h', '##u') score 0.0278 -> 'hu'
('hu', '##gs') score 0.0667 -> 'hugs'
```

The first merge is `##g ##s`, a pair that occurs only five times, because neither half is common on its own. BPE would have started with `##u ##g`.

### Tokenizing by longest match

The second difference comes after training. A BPE tokenizer keeps its list of merges and replays them, in order, on new text. WordPiece throws the merges away and keeps only the final vocabulary. To tokenize a word, it takes the longest piece from the start of the word that is in the vocabulary, then the longest piece of what remains, and so on.

```python
def tokenize(word):
    tokens, start = [], 0
    while start < len(word):
        end = len(word)
        while end > start:
            piece = word[start:end] if start == 0 else "##" + word[start:end]
            if piece in vocab:
                break
            end -= 1
        if end == start:
            return ["[UNK]"]
        tokens.append(piece)
        start = end
    return tokens
```

```text
hug  ['hu', '##g']
pugs ['p', '##u', '##gs']
bugs ['b', '##u', '##gs']
mug  ['[UNK]']
```

The last line shows the price. The letter "m" never appeared in training, so "mug" cannot be spelled, and WordPiece gives up on the **whole word**. BPE on characters would mark only the "m" as unknown, and byte-level BPE, as Chapter 2 explained, never needs an unknown token at all.

## Unigram

Unigram, introduced by Taku Kudo in 2018 and usually run inside SentencePiece, works in the opposite direction. Instead of growing a vocabulary by merging, it starts with a vocabulary that is far too large and prunes it. For the toy corpus, take every substring of the words:

```text
h u g hu ug p pu n un b bu s hug gs ugs
```

The algorithm treats this vocabulary as the simplest possible language model, one in which every token is independent of the ones around it. A token's probability is its frequency in the corpus divided by the total. "ug" appears inside "hug", "pug" and "hugs", 20 times in all, and the frequencies of all fifteen pieces add up to 210, so the probability of "ug" is 20/210.

### Tokenizing by best probability

Under this model, the probability of splitting a word a particular way is the product of the probabilities of its pieces. Unigram tokenizes each word with the split that has the highest probability. Fewer pieces usually win, since every extra factor makes the product smaller. Finding the best split does not require trying them all. The Viterbi algorithm walks through the word once, keeping for each position the best way to reach it:

```python
import math

def viterbi(word, cost):          # cost[t] = -log P(t)
    best = [(0.0, None)] + [(math.inf, None)] * len(word)
    for end in range(1, len(word) + 1):
        for start in range(end):
            t = word[start:end]
            if t in cost and best[start][0] + cost[t] < best[end][0]:
                best[end] = (best[start][0] + cost[t], start)
    tokens, end = [], len(word)
    while end > 0:
        start = best[end][1]
        tokens.insert(0, word[start:end])
        end = start
    return tokens, best[-1][0]
```

With the full starting vocabulary, the corpus words come out as follows:

```text
hug  ['hug']        p=0.071429
pug  ['p', 'ug']    p=0.007710
pun  ['p', 'un']    p=0.006168
bun  ['b', 'un']    p=0.001451
hugs ['h', 'ugs']   p=0.001701
```

and the unseen word "unhug" is split as `['un', 'hug']`.

### Training by removing what is least missed

Training needs a measure of how well a vocabulary explains the corpus. Unigram uses the negative log likelihood: for every word, take minus the log of the probability of its best split, multiply by the word's count, and add it all up. Lower is better. For the starting vocabulary the loss is 169.8.

Now ask, for each token, what would happen to the loss if it were removed and the probabilities recomputed without it:

```text
loss                169.8
without 'pu'        164.6
without 'hug'       188.0
```

Removing "pu" costs nothing, because "pug" and "pun" were already being split another way. Removing "hug" makes things clearly worse. So "pu" goes and "hug" stays. A real trainer does this for every token, removes the 10 or 20 percent that matter least (that percentage is SentencePiece's `shrinking_factor`), recomputes, and repeats until the vocabulary reaches the target size. The single characters are never removed, so that every word can still be spelled.

Because Unigram is a probability model rather than a list of rules, it also knows the second best and third best ways to split a word. Kudo's paper, "Subword Regularization", uses that to sample different splits of the same training text, so the model learns that `un hug` and `u n hug` mean the same thing.

## Three answers to one question

All three algorithms answer the same question, which pieces deserve a slot in a fixed vocabulary, and they differ in what they store and how they use it.

| | BPE | WordPiece | Unigram |
|---|---|---|---|
| Trains | merges the most frequent pair | merges the best scored pair | prunes the least needed token |
| Stores | ordered merges | vocabulary | vocabulary and probabilities |
| Tokenizes | replays the merges | longest match | most probable split |
| Unknowns | none (byte level) | whole word becomes [UNK] | per character, or byte fallback |

Karpathy's preference for byte-level BPE is easier to see from here. It is the only one of the three that can represent any input without an unknown token and without extra machinery, and its tokenization rule is a deterministic replay of what training did. The others make different trade-offs, and both are still in wide use, so you will meet them whenever you open a model that is not from the GPT line.
