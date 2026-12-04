# slowwww website

A static site, no build step: one page, one stylesheet, one small script.

```
site/
  index.html        the invitation: masthead, "What have you been meaning to get to?",
                    what you could send, how it goes in four steps, gifting, start on WhatsApp
  styles.css        the "Typeset" look: Newsreader, IBM Plex Mono, Kalam; light only, on every device
  site.js           masthead date, reading time, WhatsApp links + QR, the hero cover
                    (your name on it, five example issues to circle: COVERS)
  tools/            artifact_preview.py (only for the claude.ai preview link)
```

## What the page is for

The pitch: your own magazine, made from the things you meant to read, and every issue picks up where the last one
left off. The loop (send it, written for you, the issue arrives, your answer, where we left off) and the
"Where we left off" page carry the continuity: the magazine reports back on what you read and where your threads are.

There are two ways to read it, pitched side by side: a PDF on your screen, anywhere, and the same issue printed and left
at your door (south Bangalore for now, PDF included). Never call paper optional, an extra or an add-on; it is another
way to read it, and the more fun one.

It is an invitation for anyone, with whatever they want to read or watch. It is not a case study of our own first issue:
no single topic, reader or technology at the centre. Every example (the covers, the slips, the list, the spread, the card,
the "Where we left off" page, the gift) is marked as an example and spread across interests: history, food, weather,
music, health, sport, money, ideas. Keep it that way when editing copy, and never promise a daily issue or a fixed
number of parts: an issue is made only when there is enough for a sitting.

The old issue page (Tokenizers No. 1, real pages) is archived in `slow/site-archive/issue-001-tokenizers/`.
Those pages are a private copy and stay off the public site.

## Look at it

```
cd slow/site && python3 -m http.server 8000      # then open http://localhost:8000
```

Any static host works as it is (Netlify drop, Cloudflare Pages, GitHub Pages).

## Before it goes public

Fill these in. Everything in `[BRACKETS]` on the page is a placeholder.

| What | Where |
|---|---|
| WhatsApp number | `site.js`, `SLOW.whatsapp` (digits with 91). Links, the number on the page and the QR code all follow it. |
| Prices | `index.html`, `[PRICE]` (on screen) and `[PRINT PRICE]` (on paper) in the tiers and start sections |
| Email | footer, `[EMAIL]` |
