# Choosing the vocabulary size

As the lecture starts to wind down, Karpathy returns to a question that has come up several times: how large should the vocabulary be? To answer it he goes back to the GPT model built in his previous lecture and looks for every place where the vocabulary size appears.

## Where vocabulary size lives in a Transformer

In that small model the vocabulary size was about 65, one entry per character. Search the code for `vocab_size` and it turns out to matter in only two places.

The first is the **token embedding table** at the input: a two-dimensional array with one row per token, each row a trainable vector whose length is the model's embedding dimension. Every extra token adds a row.

The second is the **language modelling head** at the output: the final linear layer that turns the Transformer's last hidden state into logits, one score per possible next token, which the softmax turns into probabilities. Every extra token adds one more output, which means one more dot product at every position.

Everything in between, the attention and feed-forward layers that make up most of the model, does not care how big the vocabulary is.

![Vocabulary size V lives in exactly two places: the embedding table at the input, one row per token, and the language modelling head at the output, one score per token. The blocks in between do not change.](assets/fig-vocab.svg)

## Why not make it huge

If more tokens compress text better, why not use a million? Karpathy gives several reasons.

- **Compute.** The embedding table and, more importantly, the output layer grow linearly with the vocabulary. The final layer becomes more expensive with every token.
- **Undertraining.** With a very large vocabulary each individual token appears more rarely in the training data. Its embedding row and output weights get fewer updates, and may end up poorly trained simply because the token does not come up often enough.
- **Too much per token.** Larger vocabularies make sequences shorter, which is good: the model can attend over more text. But each token then stands for a larger chunk of text, and there is a worry that too much information is being squeezed into a single position, more than one forward pass of the Transformer can properly process. Put another way, the model gets less "time to think" per character.

In the end it is an empirical hyperparameter. In state-of-the-art models today it tends to fall in the high tens of thousands, up to around 100,000.

## Adding tokens to a trained model

A related, and common, question is how to extend the vocabulary of a model that has already been trained. Fine-tuning a base model into a chat assistant like ChatGPT introduces many new special tokens for the structure of conversations and the metadata around them. People also add tokens for tools, such as using a browser. The temptation to add tokens for all kinds of new functionality is strong.

It is entirely possible, and it is the model surgery described in Chapter 6: add rows to the embedding table, initialised with small random numbers, and extend the output layer's weights so the model can produce probabilities for the new tokens. Both are simple resizing operations. A common recipe is to freeze the base model and train only the new parameters, though you are free to choose which parts to freeze and which to train.

## Learning new tokens: gist tokens

Adding tokens opens up a whole design space beyond special markers, and Karpathy gives one example. A paper on learning to compress prompts with "gist tokens" starts from a practical problem: some applications rely on very long prompts, which are slow and expensive because the model must process them and attend over them every time.

The idea is to introduce a few new tokens and train only their embeddings, keeping the whole model frozen. They are trained by distillation, so that the model given the new tokens behaves the same as the model given the long prompt. At test time you drop the long prompt and use the gist tokens in its place, with almost the same performance. It belongs to the family of parameter-efficient fine-tuning methods, but here nothing in the model is trained, not even small adapter weights; the only parameters being learned are token embeddings.

## Tokens for images, video and audio

The last topic in this part of the lecture is multimodality. There is a great deal of interest in Transformers that take not only text but images, video and audio as input, and that can produce them as output. One might expect this to demand a fundamentally different architecture.

The direction people seem to be converging on is the opposite: keep the Transformer and tokenize the other modalities, then treat everything as if it were text tokens. An image can be cut into pieces and mapped to integers, which become its tokens. These can be hard tokens, forced to be discrete integers, or soft tokens that are not discrete but are pushed through a bottleneck, as in an autoencoder. OpenAI's Sora, which impressed a great many people, describes the same idea: where language models have text tokens, Sora has visual patches. Videos are chunked into tokens with their own vocabulary, which can then be processed by autoregressive models as discrete tokens, or by diffusion models as soft ones.

All of this is active research and outside the scope of the lecture, but the takeaway is that tokenization is not only a text problem. It is the general question of how to turn the world into something a Transformer can consume.
