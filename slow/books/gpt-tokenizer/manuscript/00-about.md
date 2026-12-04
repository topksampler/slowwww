# About this edition

In February 2024 Andrej Karpathy published a lecture of a little over two hours, *Let's build the GPT Tokenizer*. In it he writes a working byte pair encoding tokenizer from scratch, compares it with the tokenizers behind GPT-2, GPT-4 and Llama 2, and then uses what he has built to explain a long list of strange behaviours in large language models. He also released the code as the `minbpe` repository and started a written version of the talk, which stops early with a note that he might finish it unless it can be generated from the video automatically.

This book is an attempt at that. It follows the lecture from start to finish, in its order and with its examples, rewritten as prose for reading on paper. It is meant to be read slowly, with a pencil, and ideally with a Python prompt nearby.

This is the **full edition**. It was written from the auto-generated captions of the video and cross-checked against the material Karpathy published with it: `lecture.md`, the `minbpe` README, the exercise sheet and the source code. It replaces an earlier preview that was built from the written material alone.

A few notes on how it was made:

- The text is an adaptation, not a transcript. Asides, false starts and on-screen navigation have been removed, and spoken explanations have been turned into explanations on the page. The ideas, the examples and their order are the lecture's.
- Where the lecture shows code, the book shows code from `minbpe` or short snippets that were run while preparing this edition, and printed outputs come from those runs. Where an output depends on something that could not be reached while typesetting (OpenAI's tokenizer files, the ChatGPT interface), the numbers are the ones read out in the lecture.
- Frames from the video are not included. The one screenshot is from the `minbpe` repository.

The code quoted in this book is from `minbpe`, released under the MIT License. The ideas, examples and structure are Karpathy's; any errors of adaptation are the editor's.
