#!/usr/bin/env python3
"""Copy the site into OUT_DIR shaped for a claude.ai Artifact preview.

The Artifact wraps its main page in its own <html>/<head>/<body>, so index.html
loses those tags (and the charset and viewport metas the wrapper supplies).
Every other file is copied as it is.

    python3 tools/artifact_preview.py OUT_DIR
"""
import re
import shutil
import sys
from pathlib import Path

SITE = Path(__file__).resolve().parent.parent


def main():
    out = Path(sys.argv[1]).resolve()
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(SITE, out, ignore=shutil.ignore_patterns("tools", "README.md", ".*"))
    page = out / "index.html"
    s = page.read_text()
    for pat in (r"<!doctype html>\s*", r"<html[^>]*>\s*", r"</html>\s*", r"<head>\s*", r"</head>\s*",
                r"<body[^>]*>\s*", r"</body>\s*", r'<meta charset="utf-8">\s*', r'<meta name="viewport"[^>]*>\s*'):
        s = re.sub(pat, "", s, flags=re.I)
    page.write_text(s)
    print(f"preview written to {out}")


if __name__ == "__main__":
    main()
