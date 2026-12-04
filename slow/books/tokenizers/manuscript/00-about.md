# About this edition

In February 2024 Andrej Karpathy published a lecture of a little over two hours, *Let's build the GPT Tokenizer*. In it he writes a working byte pair encoding tokenizer from scratch, compares it with the tokenizers behind GPT-2, GPT-4 and Llama 2, and then uses what he has built to explain a long list of strange behaviours in large language models.

This book follows that lecture from start to finish, in its order and with its examples, rewritten as prose for reading on paper. Around it, it adds three things the lecture leaves out, each drawn from a source chosen to fill one gap:

- **Where BPE came from** (Chapter 3): Philip Gage's 1994 compression algorithm and the 2016 paper by Rico Sennrich, Barry Haddow and Alexandra Birch that brought it to language, with the reference code from their `subword-nmt` repository.
- **The other two algorithms** (Chapter 9): WordPiece and Unigram, following the tokenizers chapter of the Hugging Face LLM course.
- **Hunting glitch tokens** (the end of Chapter 11): how Sander Land and Max Bartolo's 2024 paper "Fishing for Magikarp" turned the SolidGoldMagikarp story into a measurement, with figures from the results published alongside their code.

It is meant to be read slowly, with a pencil, and ideally with a Python prompt nearby.

A few notes on how it was made:

- The lecture chapters are an adaptation, not a transcript. They were written from the video's auto-generated captions and cross-checked against the material Karpathy published with it: `lecture.md`, the `minbpe` README, the exercise sheet and the source code.
- The three added parts are the editor's own writing, built on the sources named above. The code in Chapters 3 and 9 was written or run for this edition, and printed outputs come from those runs.
- Frames from the video are not included. The one screenshot is from the `minbpe` repository.

The code quoted from `minbpe` is released under the MIT License. The ideas, examples and structure of the lecture chapters are Karpathy's; the added chapters credit their sources in the text. Any errors are the editor's.
