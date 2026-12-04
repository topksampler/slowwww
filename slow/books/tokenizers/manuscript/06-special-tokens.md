# Special tokens

So far every token has come from text: 256 raw bytes, plus whatever BPE merged on top of them. Real tokenizers also carry a handful of tokens that never come from text at all. They are inserted deliberately, to mark structure in the token stream.

## The 50,257th token

GPT-2's `encoder.json` has 50,257 entries. That number is worth taking apart. There are 256 byte tokens, and OpenAI performed 50,000 merges, which accounts for 50,256. The last one, id 50256, is a special token called `<|endoftext|>`.

It exists to separate documents. When the training data is prepared, each document is tokenized, and `<|endoftext|>` is placed between one document and the next. It tells the model that what follows is unrelated to what came before. The model is not told what this means in any built-in way; it has to learn from data that, after this token, the preceding context is no longer useful for predicting what comes next.

You can see how it is handled in the Tiktokenizer app. Type the characters of `<|endoftext|>` one by one and, until the string is complete, they come out as ordinary tokens. The moment it is finished, the whole thing collapses into the single token 50256. That did not happen through BPE merges. The code that produces tokens has special-case logic that looks for registered special strings and swaps in their ids. That logic is absent from GPT-2's `encoder.py`, but the Rust implementation in `tiktoken` has plenty of it.

## Tokens for conversations

Special tokens matter even more after pretraining. A chat model does not just need to know where documents end; it needs to know where each message in a conversation begins and ends, and who is speaking. Switch the Tiktokenizer app to the GPT-3.5-turbo encoding and its default example shows tokens such as `<|im_start|>` and `<|im_end|>` wrapped around each message.

`tiktoken` lets you extend a tokenizer with your own special tokens: start from `cl100k_base`, add any strings you like with new ids, and the library will swap them in when it sees them. In `openai_public.py` you can see what OpenAI registered. GPT-2 has only `<|endoftext|>`. GPT-4 keeps it and adds more:

```python
GPT4_SPECIAL_TOKENS = {
    '<|endoftext|>': 100257,
    '<|fim_prefix|>': 100258,
    '<|fim_middle|>': 100259,
    '<|fim_suffix|>': 100260,
    '<|endofprompt|>': 100276
}
```

FIM stands for "fill in the middle", an idea from a separate paper in which the model learns to write the text that belongs between a given prefix and suffix, which is useful for code completion. Karpathy leaves the details for another day.

## Model surgery

Adding a special token to a tokenizer is easy. Adding it to a trained model takes what Karpathy calls a little model surgery. The new id needs a row in the embedding table, so the table grows by one row, typically initialised with small random numbers. And the model must be able to predict the new token, so the final projection layer, the one that produces a score for every token in the vocabulary, has to grow by one output as well. This is a very common operation, especially when a base model is fine-tuned into a chat model like ChatGPT.

## Special tokens in minbpe

Special tokens get ids after the last merge. If you train a vocabulary of 32,768, the regular tokens use ids 0 to 32,767 and the first special token should be exactly 32,768.

Special tokens are dangerous, and this is where the item in Chapter 1 about an LLM halting at `<|endoftext|>` comes from. If a tokenizer turns the *text* `<|endoftext|>` inside a user's message into the *special token*, an attacker can inject control signals simply by typing them. `tiktoken` and `minbpe` both make you declare your intent explicitly:

```python
tokenizer.register_special_tokens({"<|endoftext|>": 512})

tokenizer.encode("<|endoftext|>hello world", allowed_special="all")
# [512, 263, 301, 111, 340, 258, 509]

tokenizer.encode("<|endoftext|>hello world", allowed_special="none")
# [60, 124, 290, 100, 111, 279, 101, 120, 116, 124, 62, 263, 301, 111, 340, 258, 509]
```

With `"all"`, the string becomes the single special token 512. With `"none"`, it is treated as ordinary characters and spelled out with eleven regular tokens. The default, `"none_raise"`, refuses to encode at all if a special token appears in the text, which is the safe choice and also the default in `tiktoken`.

