Synthesis edition, 2026-10-16. Source pack: slow/curation/gpt-tokenizer-pack.md

Lecture chapters (01, 02, 04-08, 10-12, 91): copied from books/gpt-tokenizer (full edition, from the video transcript). Inputs for that edition live in books/gpt-tokenizer/source.

Chapter 03, Where BPE came from:
- Sennrich, Haddow, Birch, ACL 2016 (arXiv 1508.07909). arxiv.org and aclanthology.org are blocked from the cloud sandbox, so the paper itself was not re-read; facts are from its abstract (via web search) and the editor's knowledge of the paper.
- github.com/rsennrich/subword-nmt README (fetched 2026-10-16).
- The BPE listing was run in the sandbox; output is real.
- Gage 1994 and the GPT-2 paper (Radford et al. 2019): from the editor's knowledge, not re-fetched.

Chapter 09, WordPiece and Unigram:
- github.com/huggingface/course, chapters/en/chapter6/6.mdx and 7.mdx (Apache 2.0, fetched 2026-10-16).
- Code is a fresh implementation; outputs are from running it. Note: the course's own worked numbers for WordPiece's third merge and some Unigram probabilities contain arithmetic slips; the book uses the computed values.

Chapter 11, section "Fishing for Magikarp":
- github.com/cohere-ai/magikarp (Apache 2.0, cloned 2026-10-16): README, magikarp/fishing.py, magikarp/model.py, results/summary.md.
