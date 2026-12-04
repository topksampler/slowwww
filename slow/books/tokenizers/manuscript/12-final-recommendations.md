# Final recommendations

Karpathy ends the lecture where he began: tokenization is tedious, irritating, and his least favourite stage of working with language models. But it should not be brushed off. It is full of sharp edges, security problems and safety problems, up to and including feeding the equivalent of unallocated memory into a model. It is worth understanding. And, he adds, eternal glory goes to whoever manages to get rid of it.

Until then, his practical advice comes in three parts.

**If you can reuse GPT-4's tokenizer, do.** If your application can use the GPT-4 vocabulary, use it, and use `tiktoken` to run it, since it is an efficient and pleasant library for inference. He likes the byte-level BPE approach that `tiktoken` and OpenAI use.

**If you must train your own vocabulary today, use SentencePiece with BPE, carefully.** He is not a fan: he dislikes its byte fallback, he dislikes that it runs BPE on code points rather than bytes, and it has a great many settings that are easy to miscalibrate, for example cropping your sentences because of a parameter you did not fully understand. Copy Meta's Llama 2 settings exactly, or spend real time with the hyperparameters and the source code to be sure they are right. Even configured correctly, he considers the algorithm inferior to the byte-level approach.

**What we really want is `tiktoken` with training code.** That does not exist yet. `minbpe` is an implementation of the idea, but it is written in Python and is not yet efficient. Perhaps the best plan, if you need to train a vocabulary, is to wait for `minbpe` to become as efficient as possible, which he hopes to work on.

He mentions there may one day be an even more detailed, even drier, follow-up. For now, the lecture stops here, and so does this book. The appendix that follows contains the complete `minbpe` source code that the chapters have been quoting.
