# Episode 1 brief: How tokenizers work

- Audience: curious people who use ChatGPT or Claude, some code, no ML background. Smart 16 year old test.
- Source: /mnt/project-files/slow/books/tokenizers/manuscript/ (our book, written from Karpathy's "Let's build the GPT Tokenizer" lecture; credit him).
- Length: 4 to 6 minutes, 4 or 5 chapters.
- The question: "Why does a model that writes poetry fail to count the r's in strawberry?"
- Payoff: it never sees letters, only token IDs, and the tokenizer decided those chunks before the model ever trained.
- Must cover: bytes and UTF-8, byte pair encoding as a loop, the vocabulary + merge rules, encoding new text, why this causes spelling, arithmetic and non-English quirks.
- Style: whiteboard on black, one canvas, Caveat Brush titles.
