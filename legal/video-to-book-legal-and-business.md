# Video to Book: Legal and Business Check

Prepared 2026-10-16 for the "slowwww" project. This is research, not legal advice. Before selling anything, have a copyright/IP lawyer in your country review the specific model.

## The short answer

```
                 Turn a video/article into a book
                               |
              +----------------+----------------+
              |                                 |
        Just for me                      Sell or share it
              |                                 |
     Low risk. Go ahead.            Do you have permission?
   (keep it private, don't                      |
    post or share the PDF)          +-----------+-----------+
                                    |                       |
                                   Yes                      No
                                    |                       |
                      Creator license / CC BY /      Is the book your own
                      public domain. Viable          original guide, citing
                      business.                      the video, with only
                                                     short quotes?
                                                            |
                                                  +---------+---------+
                                                  |                   |
                                                 Yes                  No
                                                  |                   |
                                         Defensible, moderate   Near-certain
                                         risk (study-guide      infringement.
                                         model).                Don't sell.
```

1. **Personal use (print a book for yourself): fine in practice.** Legally it is still a copy, but a private, non-commercial copy for your own study has a strong fair use case in the US and real-world enforcement risk is essentially zero. The weak spot is how you fetch the video or transcript (platform terms), not the book.
2. **Selling a book made from someone else's video without permission: not OK.** A transcript-based book is a derivative work of the creator's spoken expression. It competes directly with the original for the same purpose (learning the material), so fair use is very unlikely to protect it, especially after the Supreme Court's *Warhol v. Goldsmith* (2023) decision.
3. **The business is viable if permission is built in.** Three clean paths: license from creators with a revenue share, sell a service to creators who want their catalog turned into books, or build a catalog only from openly licensed (CC BY) and public domain content.

## 1. Copyright: what is actually protected

| Element of a video | Protected? | Notes |
|---|---|---|
| The spoken words (the script, even if improvised) | Yes | Fixed in the recording, so it is a literary/audiovisual work owned by the creator |
| Ideas, facts, algorithms, concepts (e.g. how BPE tokenization works) | No | 17 U.S.C. 102(b): ideas and methods are free for anyone to explain |
| The specific structure, sequence and examples | Partly | Close paraphrase that follows the same order and examples can still infringe |
| Slides, diagrams, on-screen code | Yes, separately | Code may carry its own license. Karpathy's `minbpe` repo is MIT licensed, for example, which allows reuse with the notice kept |
| Auto-generated captions | Follows the speech | Captions are a copy of the creator's words, so they belong to the creator, not YouTube or you |

Turning a video into a book touches two exclusive rights of the owner: **reproduction** (copying the words) and **preparing derivative works** (adapting them to a new form). A book is a classic derivative form, like a novelization of a film.

**AI summarizing does not clean this up by itself.** If an LLM rewrites the transcript, the output is usually still based on the creator's expression, with the same structure, examples and flow. Rewriting into your own words in the facts-and-ideas sense helps; light rewording does not.

**Bonus problem: your own book may have thin protection.** The US Copyright Office's 2025 report on copyrightability says purely AI-generated text is not protected. If you sell AI-generated books, competitors could copy them freely unless you add substantial human authorship (editing, selection, original exercises, commentary).

## 2. US fair use, factor by factor

| Factor | Personal printed copy | Selling the book |
|---|---|---|
| 1. Purpose and character | Non-commercial, private study. Favors you | Commercial, and the same purpose as the original (teaching the material). *Warhol* (2023) says that cuts against you even if the format changes |
| 2. Nature of the work | Educational/factual. Slightly favors you | Same, but rarely decisive |
| 3. Amount used | Whole work. Against you, but tolerated for private copies (*Sony v. Universal* 1984 time-shifting logic) | Whole work. Strongly against you |
| 4. Market effect | No real market harm | Substitutes for the video and takes the creator's own book/course market. Strongly against you. *Thomson Reuters v. Ross* (2025) rejected fair use for a competing product built from copied content |

**Net:** personal use likely fair; commercial sale likely not.

## 3. Other jurisdictions, briefly

- **UK:** No general fair use. "Fair dealing" covers only listed purposes: non-commercial research and private study, criticism and review, quotation, and a few others. The UK's 2014 private copying exception was struck down in 2015. Selling would clearly fail; personal copies fall under non-commercial private study at best.
- **EU:** No fair use. Member states have closed lists of exceptions (InfoSoc Directive Art. 5). Most allow private copying for personal use (often funded by levies on devices). Text and data mining exceptions (DSM Directive Arts. 3 and 4) cover analysis, not publishing the output. Selling requires a license.
- **India:** Section 52 of the Copyright Act allows fair dealing for private or personal use including research, plus criticism and review. Selling would not fit.
- **Moral rights (EU, UK, India and others):** Creators keep rights of attribution and integrity even after licensing. An AI rewrite that distorts or misrepresents what they said can breach the integrity right. Always credit, and avoid putting words in their mouth.

## 4. Platform terms (YouTube and others)

This is a contract issue, separate from copyright, and it matters even for personal use.

- **YouTube Terms of Service** prohibit downloading content unless YouTube shows a download button or the owner gives permission, and prohibit accessing the service by automated means (scrapers, bots) other than public search engines. Tools like `yt-dlp` or scraping caption tracks breach these terms.
- **YouTube Data API:** downloading caption tracks through the official API requires the channel owner's authorization, so it does not give you a clean route to other people's transcripts.
- **Anti-circumvention (DMCA 1201):** in 2020 the RIAA argued that youtube-dl circumvents YouTube's technical protections. GitHub restored the repo after pushback, but the question is unsettled. A commercial service built on downloaders carries this risk.
- **Practical risk for personal use:** YouTube enforces against tools and services, not individuals reading their own transcripts. For a company, it means account bans, API cutoffs, or claims against the business.
- **Articles:** many news and blog sites have terms barring scraping and commercial reuse; paywalled sites even more so. Saving an article to read later via a read-it-later tool is common and tolerated; selling it is not.
- **Selling platforms:** Amazon KDP's content guidelines bar publishing content freely available on the web unless you hold the rights, and require disclosure of AI-generated content. "Summary of [famous book]" titles are routinely removed. Expect any marketplace to pull unlicensed conversions after a creator complaint.

## 5. Names, faces and endorsement

Putting "Andrej Karpathy" or his photo on a cover implies he endorsed or wrote the book. That raises false endorsement (US Lanham Act) and right of publicity claims, independent of copyright. If you ever sell an unofficial companion, label it clearly as unofficial and independent, and keep the creator's name in the subtitle in factual form ("A study guide to ...").

## 6. Personal use vs. selling vs. tool vs. service

| Model | Who makes the copy | Risk | Notes |
|---|---|---|---|
| A. You print books for yourself | You | Low | Keep PDFs private. Don't post them publicly |
| B. Tool/app: users paste a URL and get a PDF for themselves | User-initiated, your servers process | Medium | Similar to read-it-later and summarizer apps (Readwise Reader, NotebookLM, Eightify). Defensible if output is private per user and there is no public catalog. Server-side downloading from YouTube is the weak point. Add print-on-demand and you are now physically making copies, which increases risk |
| C. Storefront selling books of other people's videos | You | High | Direct infringement, likely not fair use, marketplace takedowns |
| D. Licensed catalog (creator agreement, revenue share) | You, with permission | Low | Cleanest business; needs creator deals |
| E. Service for creators ("turn your channel into books") | Creator is the client and owner | Low | Creator owns and sells the book; you charge for production. Precedents exist in podcast-to-book and ghostwriting services |
| F. Open content catalog (CC BY, public domain) | You, under license | Low | YouTube lets creators mark videos "Creative Commons Attribution", which allows commercial derivatives with credit. Check every item: much educational content (e.g. MIT OpenCourseWare) is CC BY-NC-SA, which forbids commercial use. US federal government works (e.g. NASA) are public domain |
| G. Original study guides that reference videos | You, mostly original | Moderate | Your own explanations, exercises and diagrams, timestamps pointing back to the video, short quotes only. This is the Blinkist/Shortform/CliffsNotes zone. Defensible but needs real original writing, not a rephrased transcript |

## 7. Licensing and revenue share with creators

A practical pitch to a creator:

- **What they get:** a polished book version of their content with no work on their part, a new revenue line, and a format that reaches readers who don't watch long videos. They approve the final text.
- **Terms to propose:** non-exclusive license to produce print and digital books from specified videos; creator approves content and cover; credit as author or "based on the lectures of"; revenue share (book industry royalties run roughly 10 to 25 percent for traditional publishers; a creator partnership where you do the production could reasonably offer 30 to 50 percent of net); term of 2 to 5 years; creator can end it if quality is poor.
- **Who to approach first:** educators who already open-source their work and care about learning formats. Karpathy is a plausible fit given Eureka Labs and his MIT-licensed code, but his videos themselves are not openly licensed as far as I could infer, so ask. Many smaller educational channels would welcome a book product.
- **Licensing at scale:** the friction is negotiating one creator at a time. A standard short-form agreement plus a self-serve "opt in your channel" flow makes this scale.

## 8. Recommendation

1. **Build the personal workflow now.** It is low risk for your own reading. Keep outputs private, and prefer transcript sources you are allowed to use (creator-published transcripts, CC BY videos, your own notes) where possible.
2. **Do not sell books made from other people's videos without permission.** Not Karpathy's, not anyone's.
3. **If you want a business, lead with model E (service for creators) or D (licensed catalog), and use F (CC BY) to build a launch catalog with zero negotiation.** Model G works as a supplement if you are writing substantial original material.
4. **Before launch:** one consult with an IP lawyer on the chosen model, a standard creator license template, and a takedown process.

## Per-item checklist before selling anything

- [ ] What is the license on the video/article? (Standard, CC BY, CC BY-NC, public domain)
- [ ] Do I have written permission or a license that allows commercial derivatives?
- [ ] Are slides, code and images separately licensed? Am I keeping required notices?
- [ ] Is the creator credited correctly, without implying endorsement they didn't give?
- [ ] Did I get the source material in a way the platform terms allow?
- [ ] Have I disclosed AI-generated content where the marketplace requires it?
- [ ] Is there enough human authorship for me to own my version?
