#!/usr/bin/env python3
"""Diagrams for Working without air. Every number is computed here, not typed in.

    python3 books/air-free/figures.py      # writes books/air-free/assets/fig-*.svg
"""
import math
import sys
from pathlib import Path

BOOK = Path(__file__).resolve().parent
sys.path.insert(0, str(BOOK.parent.parent / "pipeline"))
from figures import Figure, INK, PENCIL, GREY, RULE, FILL, TINT, W  # noqa: E402

OUT = BOOK / "assets"
SUP = lambda e: str(e).translate(str.maketrans("-0123456789", "\u207b\u2070\u00b9\u00b2\u00b3\u2074\u2075\u2076\u2077\u2078\u2079"))


# ---------------------------------------------------------------- Chapter 3: the line itself

def fig_line():
    f = Figure(190)
    x0, x1 = 70, 400
    yv, yg = 40, 70  # vacuum manifold, gas manifold
    for y, name, col in ((yv, "Vacuum manifold", INK), (yg, "Gas manifold", PENCIL)):
        f.rect(x0, y - 5, x1 - x0, 10, fill=FILL if col == INK else TINT, stroke=col, sw=0.9, rx=5)
        f.label(x0 + 6, y - 9, name, fill=col)
    # pump and trap on the left of the vacuum manifold
    f.line(x0, yv, 46, yv)
    f.rect(30, yv - 4, 16, 40, fill=FILL, stroke=INK, rx=3)
    f.text(38, yv + 50, "cold trap", size=8, italic=True, fill=GREY, anchor="middle")
    f.line(38, yv + 36, 38, 150)
    f.box(14, 150, 48, 22, "pump", size=8.5)
    # cylinder and bubbler on the right of the gas manifold
    f.line(x1, yg, 430, yg)
    f.box(424, 82, 38, 22, "Ar / N₂", size=8)
    f.line(443, yg, 443, 82)
    f.line(x1, yg - 2, 425, yg - 30)
    f.rect(420, 14, 20, 24, fill=TINT, stroke=PENCIL, rx=3)
    f.text(430, 10, "bubbler", size=8, italic=True, fill=GREY, anchor="middle")
    # taps and flasks
    for k in range(4):
        cx = 165 + k * 68
        f.line(cx, yv + 5, cx, yg - 5, stroke=GREY, sw=0.6)
        f.rect(cx - 7, (yv + yg) / 2 - 5, 14, 10, fill="#ffffff", stroke=INK, rx=4)
        f.line(cx, yg + 5, cx, 110)
        f.path(f"M{cx},110 C{cx},116 {cx - 24},120 {cx - 24},138 A24,24 0 1 0 {cx + 24},138 "
               f"C{cx + 24},120 {cx},116 {cx},110", fill=FILL)
        f.text(cx, 176, "flask " + str(k + 1), size=8, font="mono", fill=GREY, anchor="middle")
    return f.save(OUT / "fig-line.svg")


# ---------------------------------------------------------------- Chapter 3: evacuate and refill

O2_PPM = 209_500          # oxygen in dry air, ppm by volume
ATM = 1000.0              # refill pressure, mbar
VACUA = [(1.0, "1 mbar, a tired pump", GREY), (0.01, "0.01 mbar, a good line", PENCIL)]
GAS_O2 = 2.0              # ppm O2 allowed in typical 99.999 percent argon or nitrogen


def residual(p_vac, n):
    return O2_PPM * (p_vac / ATM) ** n


def fig_cycles():
    f = Figure(220)
    left, top, pw, ph = 52, 26, 300, 150
    lo, hi = -6, 6  # log10 ppm
    y = lambda v: top + ph * (hi - math.log10(max(v, 10 ** lo))) / (hi - lo)
    x = lambda n: left + n * pw / 4
    for e in range(lo, hi + 1, 2):
        f.line(left, y(10 ** e), left + pw, y(10 ** e), stroke=RULE, sw=0.4)
        f.text(left - 6, y(10 ** e) + 3, f"10{SUP(e)}" if e < 0 else f"{10 ** e:,}", size=7.5,
               font="mono", fill=GREY, anchor="end")
    f.label(0, top - 6, "O₂ left, ppm")
    for n in range(5):
        f.text(x(n), top + ph + 12, str(n), size=8, font="mono", anchor="middle")
    f.text(left + pw / 2, top + ph + 25, "evacuate and refill cycles", size=8.5, italic=True, fill=GREY, anchor="middle")
    f.line(left, y(GAS_O2), left + pw, y(GAS_O2), stroke=INK, sw=0.8, dash="3 2")
    f.text(left + pw + 6, y(GAS_O2) + 3, "O₂ in 99.999% gas", size=8, italic=True)
    for p, name, col in VACUA:
        pts = [(x(n), y(residual(p, n))) for n in range(5) if residual(p, n) >= 10 ** lo]
        f.path("M" + " L".join(f"{a:.1f},{b:.1f}" for a, b in pts), stroke=col, sw=1.2)
        for a, b in pts:
            f.rect(a - 2, b - 2, 4, 4, fill=col, stroke=col, rx=2)
        a, b = pts[-1]
        f.text(a + 6, b + 3, name, size=8, fill=col)
    # numbers the text relies on
    f.text(0, 215, f"after 2 cycles at 1 mbar: {residual(1.0, 2):.2f} ppm; at 0.01 mbar: {residual(0.01, 2):.0e} ppm",
           size=7.5, font="mono", fill=GREY)
    return f.save(OUT / "fig-cycles.svg")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for fn in (fig_line, fig_cycles):
        print("wrote", fn())
    for p, name, _ in VACUA:
        print(name, [f"{residual(p, n):.3g}" for n in range(5)])
