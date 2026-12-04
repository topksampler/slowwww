# SentencePiece and Llama 2

`tiktoken` is not the only tokenizer library in wide use. The other one you will meet constantly is Google's SentencePiece, which is behind the Llama and Mistral families among many others. Unlike `tiktoken`, it can both train and run a tokenizer, and it is efficient at both. It supports several training algorithms, and one of them is the byte pair encoding we have been building.

## The order of operations

The big difference is subtle enough that Karpathy says it is easiest to understand by example, but it can be stated in a sentence. `tiktoken` first encodes code points to UTF-8 bytes and then merges bytes. SentencePiece merges **code points** directly.

It looks at the code points that appear in its training set and runs BPE on those. Code points that are too rare, as judged by a hyperparameter called `character_coverage`, do not get tokens of their own. When one of them turns up, there are two possibilities. Either it maps to a special unknown token, `<unk>`, or, if the `byte_fallback` option is on, it is encoded as UTF-8 and each of its bytes is represented by a special byte token. So SentencePiece is BPE on code points with a fallback to bytes for rare characters. Karpathy finds the `tiktoken` approach significantly cleaner.

![The order of operations. tiktoken turns every character into bytes and merges bytes. SentencePiece merges the code points it saw in training and drops to byte tokens only for rare ones (or to an unknown token when byte fallback is off).](assets/fig-order.svg)

## A toy tokenizer

To make this concrete, train a tiny SentencePiece model. It wants its input in a file, so we write a few sentences of text into `toy.txt`.

The first surprise is the number of options. SentencePiece has been around for a long time, tries to handle a great many use cases, and has accumulated some historical baggage along the way; many of its options are irrelevant to BPE (`shrinking_factor`, for example, belongs to a different algorithm). Karpathy's approach was to open the tokenizer model file that Meta released with Llama 2, read all of the options they used from it, and copy the relevant ones, so that his toy tokenizer is trained as close as possible to the way Llama 2's was.

```python
import os
import sentencepiece as spm

options = dict(
  # input spec
  input="toy.txt",
  input_format="text",
  # output spec
  model_prefix="tok400",
  # algorithm spec
  model_type="bpe",
  vocab_size=400,
  # normalization
  normalization_rule_name="identity",
  remove_extra_whitespaces=False,
  input_sentence_size=200000000,
  max_sentence_length=4192,
  seed_sentencepiece_size=1000000,
  shuffle_input_sentence=True,
  # rare word treatment
  character_coverage=0.99995,
  byte_fallback=True,
  # merge rules
  split_digits=True,
  split_by_unicode_script=True,
  split_by_whitespace=True,
  split_by_number=True,
  max_sentencepiece_length=16,
  add_dummy_prefix=True,
  allow_whitespace_only_pieces=True,
  # special tokens
  unk_id=0,
  bos_id=1,
  eos_id=2,
  pad_id=-1,
  num_threads=os.cpu_count(),
)
spm.SentencePieceTrainer.train(**options)
```

A few groups of options deserve comment.

**Normalization.** Before large language models, it was common in natural language processing to normalize text: lowercase it, collapse repeated whitespace, and so on. For language models the preference, and certainly Karpathy's as a deep learning person, is not to touch the data at all. Most of these settings are there to switch normalization off.

**Sentences.** SentencePiece thinks of its training data as a collection of independent sentences, with a maximum length, a number to sample, and shuffling. Karpathy finds this an odd fit for language models. Raw data is a stream of text, and it is genuinely hard to say what a sentence is, let alone in every language. He would rather treat a file as one long stream of bytes.

**Splitting rules.** Options such as `split_digits` and `split_by_whitespace` play roughly the role that the regex pattern plays in `tiktoken`: they keep certain categories from merging with each other.

**Special tokens.** SentencePiece hardcodes an unknown token, a beginning-of-sentence token, an end-of-sentence token and a padding token. As far as Karpathy can tell, the unknown token must exist. Here padding is switched off by giving it id -1.

## Reading the vocabulary

Training writes `tok400.model` and `tok400.vocab`. Load the model and list its vocabulary in order:

```python
sp = spm.SentencePieceProcessor()
sp.load("tok400.model")
vocab = [[sp.id_to_piece(idx), idx] for idx in range(sp.get_piece_size())]
```

The order is instructive. First come the special tokens, then the 256 byte tokens (present because byte fallback is on), then the merged pieces, and finally the individual code points seen in training:

```text
[['<unk>', 0], ['<s>', 1], ['</s>', 2], ['<0x00>', 3], ['<0x01>', 4], ...
 ['<0xFE>', 257], ['<0xFF>', 258], ['en', 259], ['▁t', 260], ['ce', 261], ...
 ['P', 394], ['S', 395], ['z', 396], ['v', 397], ['(', 398], [')', 399]]
```

The merges section lists only the parent pieces, not the pairs they came from. The code-point section contains every character in the training text, except any too rare to pass `character_coverage`, which would be dropped.

## Byte fallback in action

Now encode a string that includes characters the tokenizer has never seen, such as Korean:

```python
ids = sp.encode("hello 안녕하세요")
print(ids)
print([sp.id_to_piece(idx) for idx in ids])
# [370, 386, 371, 352, 377, 370, 239, 152, 139, 238, 136, 152, ...]
# ['▁', 'h', 'e', 'll', 'o', '▁', '<0xEC>', '<0x95>', '<0x88>',
#  '<0xEB>', '<0x85>', '<0x95>', ...]
```

The Korean characters were not in the training text, so they have no code-point tokens. Because byte fallback is on, SentencePiece encodes them as UTF-8 and emits one byte token per byte. The ids are the byte values shifted up by three, since the three special tokens occupy ids 0 to 2.

Retrain with `byte_fallback=False` and two things change. The byte tokens vanish from the vocabulary, freeing room for more merges. And the Korean text is no longer representable:

```text
[370, 244, 343, 370, 0]
['▁', 'he', 'llo', '▁', '<unk>']
```

The whole unfamiliar word has become token 0, `<unk>`. That is a poor thing to feed a language model: every rare string, whatever it was, collapses into the same token. Llama 2 uses byte fallback, which Karpathy considers the right call.

## The dummy prefix

Notice also that spaces appear as "▁", a bold underscore-like character. Karpathy is not sure why SentencePiece displays whitespace this way, but the more interesting question is why there is a "▁" in front of "hello" at all, when the input started with "h".

The answer is the option `add_dummy_prefix=True`. Recall from Chapter 1 that, in `tiktoken`, "world" at the start of a text and " world" after a space are different tokens with different ids, and the model has to learn that they mean the same thing. The dummy prefix is an attempt to reduce that problem. As a preprocessing step, SentencePiece adds a space to the start of the text, so that a word at the beginning looks the same as a word in the middle. Llama 2 has this option switched on.

## Verdict

Karpathy's summary is mixed. SentencePiece is widely used in industry because it is efficient and can both train and encode. But it carries historical baggage and concepts he finds confusing and potentially hazardous, such as the notion of a sentence and its maximum length. The mandatory unknown token and the way byte fallback is bolted on strike him as inelegant. And the documentation is thin: understanding it took him a lot of experimenting and visualising. Still, if you want to train your own tokenizer today, it is a capable tool, and copying Meta's Llama 2 settings is a sensible starting point.
