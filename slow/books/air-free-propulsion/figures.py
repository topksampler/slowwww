#!/usr/bin/env python3
"""Diagrams for Air-free, at engine scale. Every number is computed here, not typed in.

    python3 books/air-free-propulsion/figures.py      # writes assets/fig-*.svg
"""
import sys
from pathlib import Path

BOOK = Path(__file__).resolve().parent
sys.path.insert(0, str(BOOK.parent.parent / "pipeline"))
from figures import Figure, INK, PENCIL, GREY, RULE, W  # noqa: E402

OUT = BOOK / "assets"
M_N2H4, M_NH3, M_N2, M_H2 = 32.045, 17.031, 28.014, 2.016


def products(x):
    """3 N2H4 -> 4(1-x) NH3 + (1+2x) N2 + 6x H2, x = fraction of ammonia dissociated."""
    return {"NH3": 4 * (1 - x), "N2": 1 + 2 * x, "H2": 6 * x}


def mean_molar_mass(x):
    p = products(x)
    mass = p["NH3"] * M_NH3 + p["N2"] * M_N2 + p["H2"] * M_H2
    assert abs(mass - 3 * M_N2H4) < 0.01  # mass is conserved (to rounding of atomic masses)
    return mass / sum(p.values())


def fig_dissociation():
    f = Figure(190)
    left, top, pw, ph = 46, 22, 320, 130
    lo, hi = 8, 20
    X = lambda x: left + x * pw
    Y = lambda m: top + ph * (hi - m) / (hi - lo)
    for m in range(lo, hi + 1, 4):
        f.line(left, Y(m), left + pw, Y(m), stroke=RULE, sw=0.4)
        f.text(left - 6, Y(m) + 3, str(m), size=7.5, font="mono", fill=GREY, anchor="end")
    for k in range(0, 11, 2):
        f.text(X(k / 10), top + ph + 12, f"{k * 10}%", size=7.5, font="mono", anchor="middle")
    f.label(0, top - 8, "mean molar mass, g/mol")
    f.text(left + pw / 2, top + ph + 26, "ammonia dissociated", size=8.5, italic=True, fill=GREY, anchor="middle")
    pts = [(X(i / 50), Y(mean_molar_mass(i / 50))) for i in range(51)]
    f.path("M" + " L".join(f"{a:.1f},{b:.1f}" for a, b in pts), stroke=PENCIL, sw=1.3)
    for x in (0, 0.5, 1):
        a, b = X(x), Y(mean_molar_mass(x))
        f.rect(a - 2, b - 2, 4, 4, fill=PENCIL, stroke=PENCIL, rx=2)
        f.text(a + (6 if x < 1 else -6), b - 6, f"{mean_molar_mass(x):.1f}", size=8, font="mono",
               fill=PENCIL, anchor="start" if x < 1 else "end")
    f.text(left + pw + 8, Y(19), "NH₃ + N₂", size=8, italic=True, fill=GREY)
    f.text(left + pw + 8, Y(10.7) + 3, "N₂ + H₂", size=8, italic=True, fill=GREY)
    f.text(0, 186, "from 3 N₂H₄ → 4(1−x) NH₃ + (1+2x) N₂ + 6x H₂", size=7.5, font="mono", fill=GREY)
    return f.save(OUT / "fig-dissociation.svg")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    print("wrote", fig_dissociation())
    print({x: round(mean_molar_mass(x), 2) for x in (0, 0.5, 1)})
