# About this edition

In February 2024 Andrej Karpathy recorded a two hour lecture, *Let's build the GPT Tokenizer*, in which he writes a working tokenizer from scratch and uses it to explain a surprising amount of the strange behaviour of large language models. Alongside the video he published the code as the `minbpe` repository and began a written version of the talk, `lecture.md`. The written version stops early, with a note that he might continue it "unless we figure out how to generate it automatically from the video".

This book is an experiment in exactly that. It is meant to be read slowly, on paper, with a pencil.

This is the **preview edition**. It was assembled from the material Karpathy wrote himself: the opening of `lecture.md`, the `minbpe` README, the exercise sheet and the source code. Every program output shown was produced by running that code. The full edition will be rebuilt from the lecture transcript, which covers much more ground (Unicode in depth, SentencePiece and Llama 2, how vocabulary size interacts with the model, and the long tour of tokenization failures at the end of the talk).

The code quoted in this book is from `minbpe`, released under the MIT License. The ideas, examples and the structure are the author's; any errors of adaptation are the editor's.
