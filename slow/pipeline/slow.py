#!/usr/bin/env python3
"""
slow: turn a video, playlist or article into a printable book.

Each book lives in its own folder:

    books/<slug>/
      book.yaml          title, author, source, credits
      source/            raw inputs (info.json, captions, transcript.md, article.md)
      assets/            images and video frames used by the manuscript
      manuscript/        NN-chapter.md files, the edited text of the book
      out/<slug>.pdf     the typeset result

Stages (each one can be rerun on its own):

    slow.py fetch URL BOOK_DIR        captions, metadata, thumbnail (yt-dlp), or article text
    slow.py transcript BOOK_DIR       captions -> source/transcript.md, split by chapter
    slow.py write BOOK_DIR            transcript -> manuscript/*.md with Claude (needs API access)
    slow.py build BOOK_DIR            manuscript -> out/<slug>.pdf (WeasyPrint)

Frames: in a manuscript, `![caption](frame:00:12:30)` grabs that moment of the
video (source/video.*) with ffmpeg at build time and saves it under assets/.
"""
import argparse
import datetime as dt
import html
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


# ---------------------------------------------------------------- fetch

def is_youtube(url):
    return re.search(r"(youtube\.com|youtu\.be)/", url) is not None


def cmd_fetch(args):
    book = Path(args.book)
    src = book / "source"
    src.mkdir(parents=True, exist_ok=True)
    if is_youtube(args.url) or args.video_site:
        fetch_video(args.url, src, want_video=args.video)
    else:
        fetch_article(args.url, src)
    meta = load_meta(book)
    if not (book / "book.yaml").exists():
        write_book_yaml(book, meta, args.url)
    print(f"fetched into {src}")


def fetch_video(url, src, want_video=False):
    import yt_dlp

    # a playlist becomes one folder per video under source/parts/
    with yt_dlp.YoutubeDL({"quiet": True, "extract_flat": "in_playlist"}) as ydl:
        info = ydl.extract_info(url, download=False)
    if info.get("_type") == "playlist":
        (src / "playlist.json").write_text(json.dumps(
            {"title": info.get("title"), "uploader": info.get("uploader"),
             "entries": [{"id": e["id"], "title": e.get("title"), "url": e.get("url")}
                         for e in info["entries"]]}, indent=2))
        for n, e in enumerate(info["entries"], 1):
            part = src / "parts" / f"{n:02d}"
            part.mkdir(parents=True, exist_ok=True)
            fetch_video(e.get("url") or e["id"], part, want_video)
        return

    opts = {
        "quiet": True,
        "skip_download": not want_video,
        "writesubtitles": True,
        "writeautomaticsub": True,
        "subtitleslangs": ["en", "en-orig", "en-US"],
        "subtitlesformat": "vtt",
        "writeinfojson": True,
        "writethumbnail": True,
        "outtmpl": str(src / "video.%(ext)s"),
        # small video is enough for frame grabs
        "format": "bv*[height<=720]+ba/b[height<=720]/b",
    }
    with yt_dlp.YoutubeDL(opts) as ydl:
        ydl.download([url])


def fetch_article(url, src):
    import urllib.request
    from markdownify import markdownify

    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 slow/0.1"})
    raw = urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "replace")
    title = re.search(r"<title[^>]*>(.*?)</title>", raw, re.S | re.I)
    body = re.search(r"<article[^>]*>(.*?)</article>", raw, re.S | re.I)
    md = markdownify(body.group(1) if body else raw, heading_style="ATX")
    (src / "article.md").write_text(md)
    (src / "video.info.json").write_text(json.dumps(
        {"title": html.unescape(title.group(1).strip()) if title else url,
         "webpage_url": url, "kind": "article"}, indent=2))


def load_meta(book):
    p = Path(book) / "source" / "video.info.json"
    return json.loads(p.read_text()) if p.exists() else {}


def write_book_yaml(book, meta, url):
    title = meta.get("title", "Untitled")
    author = meta.get("uploader") or meta.get("channel") or ""
    date = meta.get("upload_date", "")
    year = date[:4] if date else ""
    (book / "book.yaml").write_text(
        f'title: "{title}"\n'
        f'subtitle: ""\n'
        f'author: "{author}"\n'
        f'source_url: "{url}"\n'
        f'source_year: "{year}"\n'
        f'edition: "First draft"\n'
        f'credit: "Adapted from the original by {author}. Not affiliated with or endorsed by the author."\n'
    )


# ---------------------------------------------------------------- transcript

TS = re.compile(r"(\d+):(\d\d):(\d\d)[.,](\d+)")


def secs(ts):
    h, m, s, ms = TS.match(ts).groups()
    return int(h) * 3600 + int(m) * 60 + int(s) + int(ms[:3].ljust(3, "0")) / 1000


def hms(t):
    t = int(t)
    return f"{t // 3600:02d}:{t % 3600 // 60:02d}:{t % 60:02d}"


def parse_vtt(path):
    """YouTube auto captions repeat each line as it scrolls; keep only new words."""
    out, start, last = [], None, ""
    for line in Path(path).read_text().splitlines():
        if "-->" in line:
            start = secs(line.split("-->")[0].strip())
        elif line == "":  # a truly empty line ends the cue; YouTube pads cues with " "
            start = None
        elif start is not None:
            text = html.unescape(re.sub(r"<[^>]+>", "", line)).strip()
            # each auto-caption line shows up in 2-3 consecutive cues; keep it once
            if text and text != last:
                out.append((start, text))
                last = text
    return out


def cmd_transcript(args):
    book = Path(args.book)
    src = book / "source"
    vtts = sorted(src.glob("video*.vtt"))
    if not vtts:
        sys.exit("no captions in source/; run fetch first (or drop a .vtt there)")
    segs = parse_vtt(vtts[0])
    meta = load_meta(book)
    chapters = meta.get("chapters") or []
    if not chapters:  # no YouTube chapters: cut every ~10 minutes
        end = segs[-1][0] if segs else 0
        chapters = [{"start_time": s, "title": f"Part {i + 1}"}
                    for i, s in enumerate(range(0, int(end) + 1, args.window))]
    lines = [f"# {meta.get('title', 'Transcript')}\n"]
    ci = -1
    para, para_t = [], None
    for t, text in segs:
        while ci + 1 < len(chapters) and t >= chapters[ci + 1]["start_time"]:
            if para:
                lines.append(f"[{hms(para_t)}] " + " ".join(para) + "\n")
                para = []
            ci += 1
            lines.append(f"\n## {chapters[ci]['title']} [{hms(chapters[ci]['start_time'])}]\n")
        if not para:
            para_t = t
        para.append(text)
        if t - para_t > 45:  # paragraph every ~45s keeps timestamps useful
            lines.append(f"[{hms(para_t)}] " + " ".join(para) + "\n")
            para = []
    if para:
        lines.append(f"[{hms(para_t)}] " + " ".join(para) + "\n")
    (src / "transcript.md").write_text("\n".join(lines))
    print(f"wrote {src / 'transcript.md'} ({len(segs)} caption lines, {len(chapters)} sections)")


# ---------------------------------------------------------------- write

def split_sections(transcript):
    parts = re.split(r"\n(?=## )", transcript)
    return [p for p in parts if p.startswith("## ")]


def cmd_write(args):
    import anthropic

    book = Path(args.book)
    src = book / "source"
    text = (src / "transcript.md").read_text() if (src / "transcript.md").exists() \
        else (src / "article.md").read_text()
    sections = split_sections(text) or [text]
    meta = load_meta(book)
    system = (HERE / "prompts" / "chapter.md").read_text()
    extra = ""
    for f in sorted((src / "extra").glob("*")) if (src / "extra").exists() else []:
        extra += f"\n<companion file='{f.name}'>\n{f.read_text()}\n</companion>\n"

    client = anthropic.Anthropic()
    out = book / "manuscript"
    out.mkdir(exist_ok=True)
    previous = ""
    groups = [sections[i:i + args.per_chapter] for i in range(0, len(sections), args.per_chapter)]
    for n, group in enumerate(groups, 1):
        target = out / f"{n:02d}.md"
        if target.exists() and not args.force:
            print(f"skip {target} (exists)")
            previous = target.read_text()[-3000:]
            continue
        prompt = (
            f"Book: {meta.get('title')} by {meta.get('uploader', '')}\n"
            f"This is chapter {n} of {len(groups)}.\n"
            f"{extra}\n"
            f"<previous_chapter_ending>\n{previous}\n</previous_chapter_ending>\n\n"
            f"<transcript>\n{''.join(group)}\n</transcript>"
        )
        with client.messages.stream(
            model=args.model,
            max_tokens=64000,
            thinking={"type": "adaptive"},
            output_config={"effort": "high"},
            system=system,
            messages=[{"role": "user", "content": prompt}],
        ) as stream:
            msg = stream.get_final_message()
        if msg.stop_reason == "refusal":
            sys.exit(f"chapter {n}: request declined ({msg.stop_details})")
        body = "".join(b.text for b in msg.content if b.type == "text")
        target.write_text(body.strip() + "\n")
        previous = body[-3000:]
        print(f"wrote {target}")


# ---------------------------------------------------------------- build

def read_yaml(p):
    import yaml
    return yaml.safe_load(Path(p).read_text()) or {}


def grab_frame(book, ts):
    video = next((p for p in (book / "source").glob("video.*")
                  if p.suffix in (".mp4", ".webm", ".mkv")), None)
    out = book / "assets" / f"frame_{ts.replace(':', '')}.jpg"
    if out.exists():
        return out
    if video is None:
        print(f"warning: no video file for frame {ts}; run fetch --video", file=sys.stderr)
        return None
    out.parent.mkdir(exist_ok=True)
    subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", ts, "-i", str(video),
                    "-frames:v", "1", "-q:v", "2", str(out)], check=True)
    return out


def md_to_html(md_text, book):
    import markdown

    def frame(m):
        path = grab_frame(book, m.group(2))
        if path is None:
            return f"*[missing frame at {m.group(2)}: {m.group(1)}]*"
        return f"![{m.group(1)}](assets/{path.name})"

    md_text = re.sub(r"!\[([^\]]*)\]\(frame:([\d:]+)\)", frame, md_text)
    body = markdown.markdown(
        md_text,
        extensions=["fenced_code", "codehilite", "tables", "footnotes", "attr_list", "md_in_html", "smarty"],
        extension_configs={"codehilite": {"guess_lang": False, "css_class": "hl"}},
    )
    # an image on its own line becomes a figure, with its alt text printed as the caption
    return re.sub(r'<p><img alt="([^"]*)" src="([^"]+)"\s*/?></p>',
                  r'<figure><img alt="\1" src="\2"><figcaption>\1</figcaption></figure>', body)


def stylesheets(*extra):
    """Typeset fonts, book.css, then any extra CSS strings. Returns (stylesheets, font_config);
    pass both to write_pdf, or @font-face is ignored and every page falls back to DejaVu."""
    from weasyprint import CSS
    from weasyprint.text.fonts import FontConfiguration
    fc = FontConfiguration()
    css = [CSS(HERE / "style" / "typeset.css", font_config=fc), CSS(HERE / "style" / "book.css", font_config=fc)]
    css += [CSS(string=x, font_config=fc) if isinstance(x, str) else CSS(x, font_config=fc) for x in extra]
    return css, fc


def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def cmd_build(args):
    from pygments.formatters import HtmlFormatter
    from weasyprint import HTML, CSS

    book = Path(args.book).resolve()
    meta = read_yaml(book / "book.yaml")
    files = sorted((book / "manuscript").glob("*.md"))
    if not files:
        sys.exit("manuscript/ is empty")

    chapters, toc = [], []
    for i, f in enumerate(files):
        body = md_to_html(f.read_text(), book)
        h1 = re.search(r"<h1[^>]*>(.*?)</h1>", body, re.S)
        title = re.sub("<[^>]+>", "", h1.group(1)) if h1 else f.stem
        cid = f"ch-{i}"
        kind = "appendix" if f.stem.startswith("9") else ("front" if f.stem.startswith("00") else "chapter")
        body = re.sub(r"<h1([^>]*)>", rf'<h1 id="{cid}"\1>', body, count=1)
        chapters.append(f'<section class="{kind}" data-title="{html.escape(title)}">{body}</section>')
        if kind != "front":
            toc.append(f'<li class="{kind}"><a href="#{cid}">{title}</a></li>')

    esc = lambda k: html.escape(str(meta.get(k, "") or ""))
    doc = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{esc('title')}</title></head>
<body>
<section class="title-page">
  <div class="tp-title">{esc('title')}</div>
  <div class="tp-subtitle">{esc('subtitle')}</div>
  <div class="tp-author">{esc('author')}</div>
  <div class="tp-edition">{esc('edition')}</div>
</section>
<section class="colophon">
  <p>{esc('credit')}</p>
  <p>Source: {esc('source_url')}</p>
  <p>{meta.get('colophon', '')}</p>
  <p>Typeset {dt.date.today().isoformat()} with the slow pipeline.</p>
</section>
<section class="toc"><div class="toc-title">Contents</div><ol>{''.join(toc)}</ol></section>
{''.join(chapters)}
</body></html>"""

    out = book / "out"
    out.mkdir(exist_ok=True)
    (out / "book.html").write_text(doc)
    css, fc = stylesheets(HtmlFormatter(style=args.code_style).get_style_defs(".hl"))
    pdf = out / f"{slugify(meta.get('slug') or book.name)}.pdf"
    HTML(string=doc, base_url=str(book)).write_pdf(pdf, stylesheets=css, font_config=fc)
    print(f"wrote {pdf}")


# ---------------------------------------------------------------- cli

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(required=True)

    p = sub.add_parser("fetch", help="download captions/metadata (video, playlist) or text (article)")
    p.add_argument("url")
    p.add_argument("book")
    p.add_argument("--video", action="store_true", help="also download a 720p video for frame grabs")
    p.add_argument("--video-site", action="store_true", help="treat a non-YouTube URL as a video")
    p.set_defaults(fn=cmd_fetch)

    p = sub.add_parser("transcript", help="clean captions into source/transcript.md")
    p.add_argument("book")
    p.add_argument("--window", type=int, default=600, help="section length in seconds when the video has no chapters")
    p.set_defaults(fn=cmd_transcript)

    p = sub.add_parser("write", help="rewrite the transcript into chapters with Claude")
    p.add_argument("book")
    p.add_argument("--model", default="claude-opus-5-5")
    p.add_argument("--per-chapter", type=int, default=2, help="transcript sections per book chapter")
    p.add_argument("--force", action="store_true", help="overwrite chapters that already exist")
    p.set_defaults(fn=cmd_write)

    p = sub.add_parser("build", help="typeset manuscript/ into out/<slug>.pdf")
    p.add_argument("book")
    p.add_argument("--code-style", default="friendly_grayscale", help="pygments style for code blocks")
    p.set_defaults(fn=cmd_build)

    args = ap.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
