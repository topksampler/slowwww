# The quirks, explained

With the algorithm understood, the lecture returns to the list of symptoms from Chapter 1 and takes them one at a time. Most of them now explain themselves.

## Spelling and string manipulation

Some tokens are long. Browsing the GPT-4 vocabulary, Karpathy finds that ".DefaultCellStyle" is a single token, a lot of characters crammed into one integer. If the model sees the whole thing as one atom, it has no direct view of its letters, so he suspects it will be bad at questions about its spelling.

It is. Asked how many letters "l" there are in ".DefaultCellStyle", GPT-4 answers three. The correct answer is four. Asked to reverse the string, it gives a jumble.

Then he tries a different approach. First, he asks, print every character separated by spaces; then reverse that list. This time both steps come out right. Once the string has been written out as individual characters, each one becomes its own token, and reversing a list of tokens is something the model can do. The task was never beyond it. The tokenization was hiding the letters.

## Non-English languages

Part of the gap is that models see less non-English data during training. But the tokenizer is also trained on less of it, so other languages get shorter, less efficient chunks. "Hello how are you" is 5 tokens; its Korean translation is 15, a threefold blow-up. Even "안녕하세요", the everyday Korean greeting, takes three tokens where English "hello" takes one. Everything is stretched out and diffuse, and that is part of why models do worse in these languages.

## Arithmetic

Addition, done by hand, is an algorithm over individual digits: add the ones, carry, add the tens, and so on. A model needs to refer to specific digits to do it. But numbers are tokenized according to whatever happened to merge during tokenizer training. A blog post titled "Integer tokenization is insane" maps this out systematically for GPT-2. Four-digit numbers are sometimes a single token, and otherwise split as 1 and 3 digits, 2 and 2, or 3 and 1, in an essentially arbitrary pattern. That the model can do arithmetic at all through this is remarkable, but it is a real headwind. It is one reason Meta's Llama 2 tokenizer splits every number into individual digits (the `split_digits` option from Chapter 8).

## GPT-2 and Python

Partly this is the model, its data and its size. But partly, as we saw in Chapter 1, it is tokenization: under GPT-2 every space of indentation is its own token, so Python code is extremely wasteful of context. Karpathy calls this almost a tokenization bug in GPT-2, and GPT-4's tokenizer fixed it.

## Halting at end-of-text

Ask GPT-4 to print the string `<|endoftext|>` and something goes wrong. It asks which string you mean, behaves as if it cannot see it, and when told explicitly what the string is, simply does not print it. Karpathy does not know what OpenAI does under the hood, but one plausible explanation is that somewhere the user's text is being encoded with special tokens allowed, so the characters are turned into the real special token instead of being spelled out. User input is attacker-controlled text and should never be parsed for special tokens. Whatever the cause, knowing about special tokens gives you an attack surface: if you want to confuse a model, try feeding it special tokens and see what breaks.

## The trailing whitespace warning

This one Karpathy describes as a lot of fun. In the OpenAI playground, using a completion model (closer to a base model than a chat model: it simply continues the token sequence), give it "Here's a tagline for an ice cream shop" and it completes happily. Add a space at the end of the prompt and the playground warns that the text ends in a trailing space, which causes worse performance due to how the API splits text into tokens.

Here is why. Imagine a tagline following that sentence in some document on the internet. In GPT's tokenizers a space is usually the *prefix* of the next word, so the first word of the tagline would be a token like " Oh", with its space included. When the prompt ends without a space, the model can sample exactly that token. When the prompt ends with a space, that space becomes its own token, 220, sitting at the end of the sequence. Now the model is in a situation it has almost never seen in training: a lone space token where it would normally have produced a space-plus-word token. The first token of the answer has effectively been split in two, the input is out of distribution, and arbitrary bad things can happen.

The same thing happens with long tokens. ".DefaultCellStyle" is a single token, so the model has essentially never seen ".DefaultCellSty" without the "le". Give it that partial string to complete and it immediately predicts the end of the sequence, producing nothing; the playground reports that the completion began with a stop sequence. Try again and the completion gets flagged as possibly violating usage policies. The model is far off its training distribution and does not know what to do. Karpathy calls this the problem of partial tokens.

There is evidence that OpenAI knows. Search the Rust source of `tiktoken` for "unstable" and you find a good deal of undocumented code for handling "unstable tokens". What a completion API really ought to do with a prompt that ends mid-token is not append the next whole token, but search over continuations of characters that would be likely if the text were re-tokenized. It is a hairy topic, and one Karpathy says might deserve a video of its own.

## SolidGoldMagikarp

Karpathy saves his favourite for last. It comes from a blog post that has become famous among people who work on language models. Its author clustered the tokens of GPT's embedding table and found a cluster of very strange ones, such as " SolidGoldMagikarp", " StreamerBot" and similar strings that look like nothing a normal vocabulary should contain.

The plot thickens when you ask the model about them. A harmless request, such as asking it to repeat the string "SolidGoldMagikarp" back, produces broken behaviour: evasion ("I can't hear you"), hallucinated answers, odd humour, even insults directed at the user. Including these strings in a prompt makes the model go haywire, sometimes in ways that break its usual safety behaviour.

The explanation, though Karpathy notes it has not been definitively established, comes back to the tokenizer being a separate stage with its own training data. SolidGoldMagikarp is a Reddit username. If the tokenizer's training data included a lot of Reddit text in which this user was mentioned often, the string would be merged into a single dedicated token, one of GPT-2's 50,000. If the language model's own training data did not include that Reddit text, the token would never appear in it. Its row in the embedding table would be initialised randomly at the start of training and then never updated, because a token that never occurs never takes part in a forward or backward pass.

Karpathy compares it to unallocated memory in a C program. At test time, using the token plucks out an untrained row of the embedding table and feeds it to the Transformer, and the result is undefined behaviour. Every token in that strange cluster is a candidate for the same effect, because they are all, for the model, completely out of distribution.

## Fishing for Magikarp

Karpathy's explanation was a hypothesis when he gave the lecture. Later that year two researchers at Cohere, Sander Land and Max Bartolo, turned it into a test. Their paper, "Fishing for Magikarp: Automatically Detecting Under-trained Tokens in Large Language Models" (EMNLP 2024), starts from the same picture of unallocated memory. If a token almost never appeared in the model's training data, its rows in the model's weights were barely touched by training, and that should be visible in the weights themselves, without ever running the model.

They look in two places. One is the input embedding table, the rows the Transformer reads tokens from. A row that training never updated tends to stay small, so they measure its length. The other is the output layer, which turns the model's final state back into a probability for every token. Many vocabularies contain a few tokens that are known never to be used, such as reserved placeholders, and they measure how close each token's output row is to the average of those known-dead rows. A token that sits right next to the dead ones is a suspect.

A suspect is then put to the test that broke GPT: ask the model to repeat it. Their code builds three prompts that make repetition the obvious next step (a "device that repeats its input exactly", an assistant asked what a phrase means, and a long run of the same phrase) and measures the probability that the model produces the token. A model that knows the token repeats it almost certainly. If the probability stays below one in a thousand in all three prompts, the token is confirmed as under-trained.

The results, published with their code and since extended to more than eighty open models, show that SolidGoldMagikarp was not a one-off. For GPT-2 they confirm 68 under-trained tokens out of about 2,300 suspects, including " RandomRedditor", " TheNitrome" and fragments of web shop boilerplate such as "InstoreAndOnline" and "embedreportprint". Llama 2's list is full of the boilerplate of non-English Wikipedia, such as " Mediabestanden" and " Portály", strings common in whatever the tokenizer was trained on and rare in what the model saw. Microsoft's Phi-2, whose vocabulary is built on GPT-2's, still carries "GoldMagikarp" and "TPPStreamerBot".

The same analysis turns up two further kinds of dead token that follow straight from earlier chapters. Some tokens are **unreachable**: no string, when encoded, ever produces them, because the merges always build something else first. And byte-level vocabularies contain **partial UTF-8** tokens, byte sequences that are only part of a character, the source of the `UnicodeDecodeError` in Chapter 4. GPT-2's vocabulary has 216 of them. None of this is a bug in BPE itself. It is the price of training the tokenizer and the model separately, on different data, and the practical lesson of the paper is that it can be measured and checked before a model is released.

## YAML versus JSON

The last point is more practical. Different formats, representations and languages have different token efficiency. Karpathy's example is the same structured data written as JSON and as YAML: 116 tokens in JSON, 99 in YAML. In a world where you pay per token, both in money and in context length, it is worth preferring the denser format, and more generally worth measuring. His advice is to spend time in the Tiktokenizer app comparing the token cost of different formats and settings.
