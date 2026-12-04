# slow

Turn a video, a playlist or an article into a book you can print and read slowly.

```
  URL ──fetch──> source/ ──transcript──> transcript.md ──write──> manuscript/*.md ──build──> out/<slug>.pdf
                 captions, info, video     timestamped,            one file per             6 x 9 in, print-ready
                 (or article.md)           split by chapter        chapter, editable
```

## Layout

```
slow/
  pipeline/
    slow.py             the four stages (python3 pipeline/slow.py -h)
    prompts/chapter.md  editing instructions for the write stage
    style/book.css      page size, fonts, running heads (edit to restyle every book)
    requirements.txt
  books/
    gpt-tokenizer/      the pilot: Karpathy, "Let's build the GPT Tokenizer"
      book.yaml         title page and credits
      source/           inputs (SOURCES.md says where each came from)
      manuscript/       00-*.md front matter, 01..89 chapters, 9x-*.md appendices
      assets/           images; video frames land here too
      out/              book.html and the PDF
```

## Run it

```
pip install -r pipeline/requirements.txt          # needs ffmpeg for frame grabs

python3 pipeline/slow.py fetch "https://www.youtube.com/watch?v=zduSFxRajkE" books/gpt-tokenizer --video
python3 pipeline/slow.py transcript books/gpt-tokenizer
python3 pipeline/slow.py write books/gpt-tokenizer          # needs Anthropic API credentials
python3 pipeline/slow.py build books/gpt-tokenizer
```

- **Playlists**: `fetch` on a playlist URL creates `source/parts/01, 02, ...`, one per video. Run `transcript` on each part, or treat each part as its own book.
- **Articles**: `fetch` on any non-video URL saves `source/article.md`; `write` then works from that instead of a transcript.
- **Figures**: in a chapter, `![caption](frame:00:12:30)` grabs that moment of the video at build time.
- **Companion material**: drop notes or code into `source/extra/`; `write` passes it to the model alongside the transcript.
- The write stage never overwrites a chapter you have edited unless you pass `--force`. Rerunning `build` after an edit takes a few seconds.
- Page size is set at the top of `style/book.css` (6 x 9 in; switch to A5 or Letter for home printing).

## Status

- The pilot is now a **full edition** (72 pages, out/gpt-tokenizer.pdf), written from the real captions fetched on 2026-10-16. The earlier preview manuscript and PDF are kept in books/gpt-tokenizer/source/preview-manuscript/.
- YouTube from the cloud sandbox: needs `www.youtube.com` allowed in the environment. YouTube sometimes answers "Sign in to confirm you're not a bot"; upgrading yt-dlp (`pip install -U yt-dlp`) and retrying, or `--extractor-args "youtube:player_client=android"`, got the captions. Video download for frame grabs also needs `*.googlevideo.com`.
- `transcript` was validated on the real auto-caption file: no duplicated lines, 3,422 caption lines into 24 chapter sections.
- `write` was done by Claude in-thread (no API key in the sandbox).

## Issues

`pipeline/issue.py` turns a finished book, and short pieces, into issues for a reader in `readers/<name>/` (reader file, queue, state, `shorts/`, `errata.md`, `issues/`). There are no fixed days: an issue prints only when there is enough for a sitting (`next` exits with status 3 otherwise).

```
python3 pipeline/issue.py plan readers/lalith books/tokenizers --whole   # one-shot edition (or no --whole: 20 to 40 min parts)
python3 pipeline/issue.py next readers/lalith --date 2026-10-17          # build the next issue, if there is enough
python3 pipeline/issue.py show readers/lalith
```

- Each issue comes as `<date>-noNNN.pdf` (A5 pages) and `<date>-noNNN-print.pdf` (A4, two pages a side, booklet order, padded to a multiple of 4). Print both sides, flip on the short edge, fold and staple each section (at most 8 sheets).
- Look: Typeset (Newsreader, IBM Plex Mono, Kalam), fonts in `pipeline/style/fonts/` (OFL), loaded by `typeset.css`. WeasyPrint only uses @font-face when the same FontConfiguration goes to the CSS and to write_pdf; `slow.stylesheets()` does that.
- Back page: what comes next, and a card to circle (length, density, format, next) and photograph.
- Diagrams: `pipeline/figures.py` draws SVG in the Typeset style; each book can keep a `figures.py` (see `books/tokenizers/figures.py`) that computes its numbers and writes `assets/fig-*.svg`.

An evening check (about 9 pm IST) reads what Lalith sent, writes shorts from short links, updates the reader file from the cards, and builds an issue only when one is ready.
