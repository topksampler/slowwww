# Where byte pair encoding came from

Before building BPE, it is worth knowing that nobody invented it for language models. The algorithm has had three lives. It began as a way to make files smaller, became a way to translate words a system had never seen, and only then became the first stage of GPT. Each step kept the same small loop and changed what it was applied to. Knowing the history makes several of the design choices in the next chapters look less arbitrary.

## A compression trick

In February 1994 Philip Gage published "A New Algorithm for Data Compression" in *The C Users Journal*. His idea is the one in the toy example at the start of the next chapter. Find the pair of adjacent bytes that occurs most often in a file, replace every occurrence with a byte value the file never uses, and write down the substitution in a small table at the front. Repeat until no pair is frequent enough to be worth replacing, or until there are no unused byte values left.

Decompression runs the table backwards and restores the file exactly. The method was never the best compressor of its day, but it was simple, fast to decode and needed very little memory. Notice that the goal was purely shorter files. Nothing in it knows or cares that some byte pairs happen to spell English syllables.

## The rare word problem

Twenty years later the problem was translation. Neural machine translation systems of 2014 and 2015 read and wrote whole words, drawn from a fixed vocabulary of typically thirty to fifty thousand entries. Any word outside it became a single unknown token. For names, numbers, technical terms and the long compound words of German, that was a large share of what mattered in a sentence. The usual patch was a back-off dictionary: translate the unknown word separately after the fact, if it could be found.

Rico Sennrich, Barry Haddow and Alexandra Birch at the University of Edinburgh pointed out that many rare words do not need to be in the vocabulary at all, because they can be translated piece by piece. A name can be copied or transliterated letter by letter. A compound like the German word for "solar system" is translated from its parts. Cognates and loanwords share pieces across languages. What the system needs is not a bigger list of words but a vocabulary of **subword units** from which any word can be spelled.

Their 2015 preprint, published at ACL in 2016 as "Neural Machine Translation of Rare Words with Subword Units", proposed Gage's algorithm for the job. Run it on characters instead of bytes, and inside words only. Start with every word spelled as single characters, count which adjacent pair is most frequent across the corpus, merge it into a new symbol, and repeat for a chosen number of merges. The number of merges is the one knob: it trades vocabulary size against sequence length.

## The whole algorithm in one listing

The paper is famous for how little code it needs. The listing below follows the minimal implementation it presents, and its output comes from running it.

```python
import re, collections

def get_stats(vocab):
    pairs = collections.defaultdict(int)
    for word, freq in vocab.items():
        symbols = word.split()
        for i in range(len(symbols) - 1):
            pairs[symbols[i], symbols[i + 1]] += freq
    return pairs

def merge_vocab(pair, v_in):
    v_out = {}
    bigram = re.escape(' '.join(pair))
    p = re.compile(r'(?<!\S)' + bigram + r'(?!\S)')
    for word in v_in:
        w_out = p.sub(''.join(pair), word)
        v_out[w_out] = v_in[word]
    return v_out

vocab = {'l o w </w>': 5, 'l o w e r </w>': 2,
         'n e w e s t </w>': 6, 'w i d e s t </w>': 3}
for i in range(10):
    pairs = get_stats(vocab)
    best = max(pairs, key=pairs.get)
    vocab = merge_vocab(best, vocab)
    print(best)
```

```text
('e', 's')
('es', 't')
('est', '</w>')
('l', 'o')
('lo', 'w')
('n', 'e')
('ne', 'w')
('new', 'est</w>')
('low', '</w>')
('w', 'i')
```

Two details are worth slowing down for. First, the input is not running text but a dictionary of words with their counts: "low" five times, "newest" six times, and so on. Words are counted once and merges happen within them, so no merge can ever cross a word boundary. Second, every word ends with a special symbol, `</w>`. That lets the algorithm tell "est" at the end of a word (`est</w>`, as in "newest" and "widest") from "est" in the middle of one. After ten merges "newest" is a single symbol, while "lower" is still `low e r </w>`, because it appeared only twice.

Compare this with what we are about to build. Our `BasicTokenizer` works on the bytes of the whole text and merges across anything, which is why it learns a token for ", 20". The GPT tokenizers fix that in Chapter 5 by first cutting the text into chunks with a regular expression and merging only inside chunks. Those chunks are doing the job of Sennrich's words. The space that GPT attaches to the *front* of a word plays the role his `</w>` played at the end.

## What it bought

The paper reports that subword models beat the back-off dictionary baseline on the WMT 2015 English to German and English to Russian translation tasks, by up to 1.1 and 1.3 BLEU respectively, and handle rare and unseen words far better. More important than the numbers, it made open-vocabulary translation routine. Within a couple of years nearly every translation system segmented its input into subwords.

The authors released their implementation as `subword-nmt`, and its documentation adds two practical lessons. Segmented output marks the inside of a word with `@@`, so "lower" might be written `low@@ er`, and the original text comes back with a single substitution that deletes every `@@ `. And for two languages that share an alphabet, learning one set of merges on both languages together makes names segment the same way on each side, which makes copying them easier for the model.

## Back to bytes

In 2019 OpenAI's GPT-2 paper, "Language Models are Unsupervised Multitask Learners", took the last step. A language model meant to read anything on the internet cannot have an unknown token at all, and a base vocabulary of all Unicode characters would be enormous. So GPT-2 ran BPE on **bytes**, Gage's original unit, with the 256 byte values as the starting vocabulary. It then had to rediscover Sennrich's lesson, that unrestricted merging wastes the vocabulary on combinations like "dog." and "dog?", and it did so with the splitting rules we will meet in Chapter 5. The result was GPT-2's vocabulary of 50,257 tokens.

So the loop came full circle: a compression trick on bytes, adapted to characters inside words for translation, and applied to bytes again, with word-like chunks to keep it in check. Every tokenizer in the chapters ahead is some arrangement of those same parts.
