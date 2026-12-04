# Source pack: GPT tokenizer book

Chosen by Lalith on 2026-10-16: the recommended set ("plus three"). Curated with slow/pipeline/prompts/curator.md.

Anchor: Andrej Karpathy, "Let's build the GPT Tokenizer" (2024), plus minbpe (MIT).

| # | Resource | Gap it fills | Est. days | License |
|---|---|---|---|---|
| 1 | Sennrich, Haddow, Birch, "Neural Machine Translation of Rare Words with Subword Units", ACL 2016. https://arxiv.org/abs/1508.07909 | Origin of BPE for language | 1 | arXiv, check; cite and quote briefly |
| 2 | Hugging Face LLM course, chapter 6 (WordPiece, Unigram, building a tokenizer). https://huggingface.co/learn/llm-course/chapter6/7 | The algorithms Karpathy skips | 2 | check repo license |
| 3 | Glitch tokens: SolidGoldMagikarp (Rumbelow and Watkins, LessWrong, 2023) and Land and Bartolo, "Fishing for Magikarp" (2024). https://en.wikipedia.org/wiki/Glitch_token | What breaks, and why it is a tokenizer problem | 1 | cite and quote briefly |

Skipped: Sebastian Raschka, "BPE from scratch" (2025): overlaps most with the anchor.

Built 2026-10-16 as slow/books/tokenizers (synthesis edition, 86 pages): new Chapter 3 (history, from 1), new Chapter 9 (WordPiece and Unigram, from 2), and a "Fishing for Magikarp" section in Chapter 11 (from 3; the full edition already covered SolidGoldMagikarp itself, so 3 became a section, not a chapter).
