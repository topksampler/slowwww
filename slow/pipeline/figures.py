"""
figures: print diagrams as SVG, drawn in the slowwww "Typeset" style.

Each book can keep a figures.py that imports this module, draws its diagrams from the book's
own numbers, and writes them to assets/fig-*.svg. A chapter then uses them like any image:

    ![Caption printed under the figure.](assets/fig-bpe-merges.svg)

The canvas is W units wide, which is the text measure of both the 6 x 9 in book and the A5 issue
(117.5 mm), so 4 units = 1 mm and a 10 unit font prints at about 7 pt. Fonts are the Typeset
families; they resolve because the build loads typeset.css with the same font configuration.
Colours: ink, blue pencil (prints as a mid grey on a black and white laser), warm greys.
"""
from html import escape

INK = "#1C1B19"
PENCIL = "#2F4C9C"
GREY = "#6b6862"
RULE = "#bdb9b0"
FILL = "#f1efe9"
TINT = "#dfe4f1"   # pencil at about 15 percent
W = 470

FONTS = {"serif": "Newsreader Text", "display": "Newsreader Display", "mono": "IBM Plex Mono",
         "hand": "Kalam", "cjk": "Newsreader Text, WenQuanYi Zen Hei"}
MONO_ADVANCE = 0.6  # IBM Plex Mono advance width, in em


def mono_width(s, size):
    return len(s) * MONO_ADVANCE * size


def visible(s):
    """Show whitespace inside tokens: a middle dot for a space, \\n for a newline."""
    return s.replace(" ", "·").replace("\n", "\\n")


class Figure:
    def __init__(self, height, width=W):
        self.w, self.h, self.items = width, height, []

    def rect(self, x, y, w, h, fill=FILL, stroke=INK, sw=0.7, rx=1.2, dash=None):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.items.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" '
                          f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}/>')

    def text(self, x, y, s, size=10, font="serif", weight=400, italic=False, fill=INK, anchor="start",
             spacing=None, ghost=None):
        """ghost: characters to draw in grey inside the string (used for visible whitespace)."""
        style = ' font-style="italic"' if italic else ""
        ls = f' letter-spacing="{spacing}"' if spacing else ""
        if ghost:
            body = "".join(f'<tspan fill="{GREY}">{escape(c)}</tspan>' if c in ghost else escape(c) for c in s)
        else:
            body = escape(s)
        self.items.append(f'<text x="{x:.1f}" y="{y:.1f}" font-family="{FONTS[font]}" font-size="{size}" '
                          f'font-weight="{weight}"{style}{ls} fill="{fill}" text-anchor="{anchor}">{body}</text>')

    def label(self, x, y, s, fill=GREY, size=7, anchor="start"):
        self.text(x, y, s.upper(), size=size, font="mono", weight=500, fill=fill, anchor=anchor, spacing=1.1)

    def line(self, x1, y1, x2, y2, stroke=INK, sw=0.7, dash=None, arrow=False):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        m = ' marker-end="url(#arrow)"' if arrow else ""
        self.items.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
                          f'stroke="{stroke}" stroke-width="{sw}"{d}{m}/>')

    def path(self, d, stroke=INK, sw=0.7, fill="none", dash=None, arrow=False):
        ds = f' stroke-dasharray="{dash}"' if dash else ""
        m = ' marker-end="url(#arrow)"' if arrow else ""
        self.items.append(f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{ds}{m}/>')

    def token(self, x, y, s, w=None, h=17, size=9, fill=FILL, stroke=INK, color=INK, sw=0.7):
        """A token box with its text centred in mono, whitespace made visible. Returns its width."""
        t = visible(s)
        w = w if w is not None else mono_width(t, size) + 8
        self.rect(x, y, w, h, fill=fill, stroke=stroke, sw=sw)
        self.text(x + w / 2, y + h / 2 + size * 0.36, t, size=size, font="mono", fill=color, anchor="middle",
                  ghost="·\\n" if t != s else None)
        return w

    def box(self, x, y, w, h, title, sub=None, fill=FILL, stroke=INK, size=9.5):
        """A labelled stage box: a serif title and an optional italic line under it."""
        self.rect(x, y, w, h, fill=fill, stroke=stroke)
        ty = y + h / 2 + (size * 0.35 if not sub else -1)
        self.text(x + w / 2, ty, title, size=size, anchor="middle")
        if sub:
            self.text(x + w / 2, ty + size + 1.5, sub, size=size - 1.5, italic=True, fill=GREY, anchor="middle")

    def arrow(self, x1, y1, x2, y2, stroke=INK):
        self.line(x1, y1, x2, y2, stroke=stroke, arrow=True)

    def svg(self):
        defs = (f'<defs><marker id="arrow" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" '
                f'orient="auto-start-reverse"><path d="M0.5,0.8 L7,4 L0.5,7.2" fill="none" stroke="{INK}" '
                f'stroke-width="1"/></marker></defs>')
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" '
                f'width="{self.w / 4:.1f}mm" height="{self.h / 4:.1f}mm">{defs}' + "".join(self.items) + "</svg>\n")

    def save(self, path):
        from pathlib import Path
        Path(path).write_text(self.svg())
        return path
