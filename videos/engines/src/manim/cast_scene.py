"""cast.cpp: a move is a theft -- Manim Community 0.22.1 version.

All timing comes from /tmp/w/words.json. The scene clock is tracked in whole
frames (self.f); every animation/wait is given run_time=(n-0.5)/fps so that
Manim's np.arange time progression yields exactly n frames.
"""
import json
import math
from pathlib import Path

import numpy as np
from manim import *

FPS = 30
WORDS = json.load(open("/tmp/w/words.json"))
OUT_EVENTS = Path("/tmp/w/manim/events.json")

# palette
BG = "#F4F1EA"; GRID = "#DDD6C6"; INK = "#1C1B19"; QUIET = "#857F73"
KEY = "#2F4C9C"; VALUE = "#2E7D4F"; BETA = "#B5832A"; ERR = "#C2412D"
GATE = "#7A4FA0"; MARK = "#A8326E"
HL_Y = "#F6E27A"; HL_P = "#F4B6C2"; HL_M = "#BFE8D0"
T_BG = "#23221F"; T_TXT = "#EDE8DC"; T_GOOD = "#8FD19E"; T_DIM = "#9C968A"
PAPER = "#FBF9F4"

MONO = "JetBrains Mono NoLig"; HAND = "Kalam"; SERIF = "Newsreader 16pt 16pt"

config.background_color = BG

# Manim font_size 48 ~= 90 px em at 1080p, so font_size 16 ~= 30 px.
CODE_FS = 20      # ~37 px
TERM_FS = 19      # ~35 px
VAL_FS = 17       # ~32 px
LABEL_FS = 19     # ~36 px (Kalam has a small x-height)


def word_t(w, after=0.0):
    for x in WORDS["words"]:
        if x["t"] >= after - 1e-9 and x["w"].strip(".,").lower() == w.lower():
            return x["t"]
    raise KeyError(w)


def mono(s, fs=CODE_FS, color=INK, **kw):
    return Text(s, font=MONO, font_size=fs, color=color, **kw)


def hand(s, fs=LABEL_FS, color=INK, weight=NORMAL):
    return Text(s, font=HAND, font_size=fs, color=color, weight=weight)


class CastScene(Scene):
    # ------------------------------------------------------------ clock
    def setup(self):
        self.f = 0
        self.events = []

    def _n(self, seconds):
        return max(1, int(round(seconds * FPS)))

    def run(self, *anims, dur=0.5):
        n = self._n(dur)
        self.play(*anims, run_time=(n - 0.5) / FPS)
        self.f += n

    def at(self, t):
        """Wait so the next animation starts on the first frame >= t."""
        target = math.ceil(t * FPS - 1e-6)
        n = target - self.f
        assert n >= 0, f"clock overrun: at {self.f / FPS:.3f}s, wanted {t:.3f}s"
        if n > 0:
            self.wait((n - 0.5) / FPS, frozen_frame=False)
            self.f = target

    def mark(self, eid):
        self.events.append({"id": eid, "t": round(self.f / FPS, 3)})

    # ------------------------------------------------------------ build
    def construct(self):
        # grid notebook background
        grid = VGroup()
        step = 24 / 135
        x = -config.frame_width / 2
        while x <= config.frame_width / 2:
            grid.add(Line([x, -4.1, 0], [x, 4.1, 0], stroke_width=1, color=GRID))
            x += step
        y = -4.0
        while y <= 4.0:
            grid.add(Line([-7.2, y, 0], [7.2, y, 0], stroke_width=1, color=GRID))
            y += step
        grid.set_z_index(-10)
        self.add(grid)

        # ---------------- code panel (left, top)
        cp_left, cp_top, cp_w, cp_h = -6.85, 3.6, 6.35, 2.6
        code_panel = RoundedRectangle(corner_radius=0.08, width=cp_w, height=cp_h,
                                      stroke_color=INK, stroke_width=2.5,
                                      fill_color=PAPER, fill_opacity=1)
        code_panel.move_to([cp_left + cp_w / 2, cp_top - cp_h / 2, 0])
        code_bar = Line([cp_left, cp_top - 0.52, 0], [cp_left + cp_w, cp_top - 0.52, 0],
                        stroke_color=INK, stroke_width=1.5)
        code_title = mono("cast.cpp", fs=17, color=QUIET)
        code_title.move_to([cp_left + 0.25, cp_top - 0.26, 0], aligned_edge=LEFT)
        self.add(code_panel, code_bar, code_title)

        tc = {"std::string": KEY, "100": VALUE, "'x'": VALUE}
        line_y = [cp_top - 0.98, cp_top - 1.53, cp_top - 2.08]
        src = ["std::string a(100, 'x');",
               "std::string&& r = std::move(a);",
               "std::string b = std::move(a);"]
        lines, nums = [], []
        for i, s in enumerate(src):
            ln = mono(s, t2c=tc if i != 1 else None)
            ln.move_to([cp_left + 0.72, line_y[i], 0], aligned_edge=LEFT)
            num = mono(str(i + 1), fs=17, color=QUIET)
            num.move_to([cp_left + 0.3, line_y[i], 0], aligned_edge=LEFT)
            ln.set_z_index(5)
            lines.append(ln); nums.append(num)
        lines[1].set_color(QUIET).set_opacity(0.85)
        self.add(lines[0], nums[0], lines[1], nums[1])

        # ---------------- terminal panel (left, below)
        tp_top, tp_h = 0.62, 1.95
        term = RoundedRectangle(corner_radius=0.08, width=cp_w, height=tp_h,
                                stroke_width=0, fill_color=T_BG, fill_opacity=1)
        term.move_to([cp_left + cp_w / 2, tp_top - tp_h / 2, 0])
        dots = VGroup(*[Dot(radius=0.06, color=c) for c in (ERR, BETA, VALUE)]).arrange(RIGHT, buff=0.1)
        dots.move_to([cp_left + 0.42, tp_top - 0.28, 0])
        term_title = mono("./cast", fs=17, color=T_DIM)
        term_title.next_to(dots, RIGHT, buff=0.25)
        self.add(term, dots, term_title)
        t1 = mono("b.data() = 0x555e20ed12b0", fs=TERM_FS, color=T_TXT)
        t1.move_to([cp_left + 0.3, tp_top - 0.88, 0], aligned_edge=LEFT)
        t2 = mono("a.size() = 0", fs=TERM_FS, color=T_TXT)
        t2.move_to([cp_left + 0.3, tp_top - 1.45, 0], aligned_edge=LEFT)
        t2[-1].set_color(T_GOOD)
        for t in (t1, t2):
            t.set_z_index(5)

        # ---------------- stack and heap zones (right)
        zone_top, zone_bot = 3.6, -3.5
        stack = RoundedRectangle(corner_radius=0.3, width=3.75, height=zone_top - zone_bot,
                                 stroke_width=0, fill_color=HL_M, fill_opacity=0.6)
        stack.move_to([0.0 + 3.75 / 2, (zone_top + zone_bot) / 2, 0])
        heap = RoundedRectangle(corner_radius=0.3, width=2.95, height=zone_top - zone_bot,
                                stroke_width=0, fill_color=HL_P, fill_opacity=0.55)
        heap.move_to([4.0 + 2.95 / 2, (zone_top + zone_bot) / 2, 0])
        stack_lbl = hand("stack", color=QUIET).move_to([0.25, zone_bot + 0.3, 0], aligned_edge=LEFT)
        heap_lbl = hand("heap", color=QUIET).move_to([4.25, zone_bot + 0.3, 0], aligned_edge=LEFT)
        for m in (stack, heap):
            m.set_z_index(-5)
        self.add(stack, heap, stack_lbl, heap_lbl)

        # ---------------- string handles
        SW, SH = 0.98, 0.92
        HX0 = 0.55  # left edge of slots

        def slot_center(yc, i):
            return np.array([HX0 + SW * (i + 0.5), yc, 0])

        def make_handle(name, yc, vals):
            boxes = VGroup(*[Rectangle(width=SW, height=SH, stroke_color=GATE, stroke_width=3,
                                       fill_color=PAPER, fill_opacity=1).move_to(slot_center(yc, i))
                             for i in range(3)])
            heads = VGroup(*[hand(h, fs=17, color=QUIET).move_to(slot_center(yc, i) + UP * 0.23)
                             for i, h in enumerate(("ptr", "size", "cap"))])
            boxes.set_z_index(1)
            heads.set_z_index(2)
            label = hand(name, fs=24, color=GATE, weight=BOLD).move_to([0.18, yc + 0.2, 0])
            values = VGroup(*[mono(v, fs=VAL_FS).move_to(slot_center(yc, i) + DOWN * 0.19)
                              for i, v in enumerate(vals)])
            values.set_z_index(6)
            return boxes, heads, label, values

        AY, BY = 2.15, -1.05
        a_boxes, a_heads, a_name, a_vals = make_handle("a", AY, ("…2b0", "100", "100"))
        b_boxes, b_heads, b_name, b_vals = make_handle("b", BY, ("null", "0", "0"))
        a_null = VGroup(*[mono(v, fs=VAL_FS).move_to(slot_center(AY, i) + DOWN * 0.19)
                          for i, v in enumerate(("null", "0", "0"))]).set_z_index(6)
        self.add(a_boxes, a_heads, a_name, a_vals)

        # ---------------- heap buffer
        BUF_Y, CW = 0.55, 0.42
        cells = VGroup()
        for i, ch in enumerate("xxxx…x"):
            box = Rectangle(width=CW, height=0.58, stroke_color=QUIET, stroke_width=1.5,
                            fill_color=PAPER, fill_opacity=1)
            box.move_to([4.215 + CW * (i + 0.5), BUF_Y, 0])
            glyph = mono(ch, fs=VAL_FS, color=INK).move_to(box)
            cells.add(VGroup(box, glyph))
        buf_outline = Rectangle(width=CW * 6, height=0.58, stroke_color=GATE, stroke_width=3)
        buf_outline.move_to(cells)
        buf_lbl = hand("100 chars", color=QUIET).next_to(cells, DOWN, buff=0.14)
        buffer = VGroup(cells, buf_outline)
        self.add(buffer, buf_lbl)
        buf_in = np.array([buffer.get_left()[0], BUF_Y, 0])

        # ---------------- pointer arrow (always_redraw from a moving tail)
        tail = Dot(radius=0.07, color=GATE).move_to(slot_center(AY, 0) + UP * SH / 2)
        tail.set_z_index(7)

        buf_top = np.array([buffer.get_left()[0] + CW / 2, BUF_Y + 0.29, 0])

        def ptr_geom(p0):
            """Arrow end + controls; blends from 'over the top, down onto the
            buffer' (tail high, as for a) to 'straight across into its left
            edge' (tail low, as for b) so the arrow morphs smoothly mid-steal."""
            w = float(np.clip((p0[1] - BUF_Y) / 1.6, 0.0, 1.0))
            w = w * w * (3 - 2 * w)
            end = (1 - w) * buf_in + w * buf_top
            c1 = p0 + UP * (0.75 + 0.15 * w)
            c2_low = buf_in + LEFT * 0.8
            c2_high = np.array([buf_top[0], p0[1] + 0.85, 0])
            c2 = (1 - w) * c2_low + w * c2_high
            return c1, c2, end

        def ptr_curve(p0, end=None):
            c1, c2, e = ptr_geom(p0)
            return CubicBezier(p0, c1, c2, e if end is None else end)

        def make_arrow():
            p0 = tail.get_center()
            end = ptr_geom(p0)[2]
            curve = ptr_curve(p0, end)
            d = end - curve.point_from_proportion(0.96)
            d = d / (np.linalg.norm(d) + 1e-9)
            n = np.array([-d[1], d[0], 0])
            tip_len, tip_w = 0.24, 0.11
            base = end - d * tip_len
            curve2 = ptr_curve(p0, base)
            curve2.set_stroke(GATE, 4)
            tip = Polygon(end, base + n * tip_w, base - n * tip_w, stroke_width=0,
                          fill_color=GATE, fill_opacity=1)
            return VGroup(curve2, tip).set_z_index(4)

        arrow = always_redraw(make_arrow)
        self.add(arrow, tail)

        # ============================================================ timeline
        # ctx @0: everything is up; quiet settle-in (line 2 dims, arrow tail breathes)
        self.mark("ctx")
        self.run(lines[1].animate.set_opacity(0.55),
                 Indicate(tail, scale_factor=1.6, color=GATE), dur=0.8)

        # line @ "next" 1.62: line 3 is typed
        self.at(word_t("next"))
        self.mark("line")
        self.add(nums[2])
        self.run(AddTextLetterByLetter(lines[2]), dur=0.7)

        # b_appears @ "B," 3.42
        self.at(word_t("B"))
        self.mark("b_appears")
        b_group = VGroup(b_boxes, b_heads, b_name, b_vals)
        self.run(FadeIn(b_group, shift=UP * 0.25, scale=0.9), dur=0.5)

        # move_hl @ "standard" 5.14: highlight std::move(a) in line 3, tag on a
        self.at(word_t("standard"))
        self.mark("move_hl")
        mv = lines[2][13:25]
        hl = Rectangle(width=mv.width + 0.14, height=0.42, stroke_width=0,
                       fill_color=HL_Y, fill_opacity=1).move_to(mv).set_z_index(3)
        self.run(GrowFromEdge(hl, LEFT), mv.animate.set_color(MARK), dur=0.45)
        tag_txt = hand("rvalue: take me", fs=LABEL_FS + 1, color=MARK)
        tag_bg = RoundedRectangle(corner_radius=0.1, width=tag_txt.width + 0.3,
                                  height=tag_txt.height + 0.2, stroke_color=MARK, stroke_width=2,
                                  fill_color=HL_P, fill_opacity=1)
        tag = VGroup(tag_bg, tag_txt.move_to(tag_bg)).move_to([HX0 + 1.5 * SW + 0.1, AY - 0.9, 0])
        tag.set_z_index(5)
        self.run(FadeIn(tag, shift=DOWN * 0.15), dur=0.45)
        # the tag has said its piece: clear the stage before the steal
        self.at(6.9)
        self.run(FadeOut(tag, shift=DOWN * 0.1), dur=0.3)

        # steal @ "move" 7.90: THE CLIMAX
        self.at(word_t("move", after=7.5))
        self.mark("steal")
        a_ptr_start = a_vals[0].get_center()
        rider = VGroup(a_vals[0], tail)
        r_off = rider.get_center() - a_ptr_start
        ya, yb = AY - 0.19, BY - 0.19          # value rows of a and b
        xp, xs, xc = (slot_center(0, i)[0] for i in range(3))

        def lane(*pts):
            return VMobject().set_points_smoothly([np.array([x, y, 0.0]) for x, y in pts])

        # ptr leaves a to the LEFT and enters b from the left at value height
        steal_path = lane((xp, ya), (0.62, ya), (0.58, ya - 0.45), (0.56, (ya + yb) / 2), (0.58, yb + 0.45),
                          (0.62, yb), (xp, yb))
        rider_path = steal_path.copy().shift(r_off)
        # cap leaves a to the RIGHT, down the outer lane, into b from the right
        cap_path = lane((xc, ya), (xc + 0.55, ya - 0.1), (3.8, ya - 0.8), (3.8, yb + 0.8),
                        (xc + 0.55, yb + 0.1), (xc, yb))
        # size drops out of a's floor, follows cap down the outer lane, passes
        # under b and rises into its slot from below (crossing no labels)
        size_path = lane((xs, ya), (xs, ya - 0.55), (xs + 0.6, ya - 0.95), (3.35, ya - 1.05),
                         (3.8, ya - 1.55), (3.8, yb - 0.25), (3.4, yb - 0.72),
                         (xs + 0.45, yb - 0.72), (xs, yb - 0.4), (xs, yb))
        T = 1.05
        win = {"ptr": (0.0, 0.9), "cap": (0.0, 0.75), "size": (0.12, 1.05),
               "bfade": (0.0, 0.25), "anull": (0.62, 0.98)}

        def rf(key, f=smooth):
            d0, d1 = win[key]
            return lambda a: f(float(np.clip((a * T - d0) / (d1 - d0), 0.0, 1.0)))

        # offline collision audit: moving values vs each other and every label
        def bbox(c, m):
            return (c[0] - m.width / 2, c[0] + m.width / 2, c[1] - m.height / 2, c[1] + m.height / 2)

        def hit(b1, b2, pad=0.02):
            return b1[0] < b2[1] + pad and b2[0] < b1[1] + pad and b1[2] < b2[3] + pad and b2[2] < b1[3] + pad

        movers = {"ptr": (steal_path, a_vals[0]), "cap": (cap_path, a_vals[2]), "size": (size_path, a_vals[1])}
        statics = [a_name, b_name, *a_heads, *b_heads, buf_lbl, stack_lbl]
        problems = set()
        for k in range(121):
            al = k / 120
            pos = {n: path.point_from_proportion(rf(n)(al)) for n, (path, _) in movers.items()}
            boxes = {n: bbox(pos[n], movers[n][1]) for n in movers}
            names = list(movers)
            for i in range(3):
                for j in range(i + 1, 3):
                    if hit(boxes[names[i]], boxes[names[j]]):
                        problems.add((names[i], names[j]))
            for n in names:
                for st in statics:
                    if hit(boxes[n], bbox(st.get_center(), st), pad=-0.01):
                        problems.add((n, st.text, round(float(st.get_center()[1]), 2)))
                if rf("bfade")(al) < 0.7:   # b's old values still visible
                    for v in b_vals:
                        if hit(boxes[n], bbox(v.get_center(), v), pad=-0.01) and al * T > 0.02:
                            problems.add((n, "old b " + v.text))
                if rf("anull")(al) > 0.05:  # a's new null/0/0 visible
                    for v in a_null:
                        if hit(boxes[n], bbox(v.get_center(), v), pad=-0.01):
                            problems.add((n, "new a " + v.text))
        print("STEAL COLLISIONS", sorted(problems))

        self.run(
            MoveAlongPath(rider, rider_path, rate_func=rf("ptr")),
            MoveAlongPath(a_vals[2], cap_path, rate_func=rf("cap")),
            MoveAlongPath(a_vals[1], size_path, rate_func=rf("size")),
            FadeOut(b_vals, shift=DOWN * 0.2, rate_func=rf("bfade", linear)),
            FadeIn(a_null, rate_func=rf("anull", linear)),
            dur=T,
        )
        steal_arc = steal_path
        b_ptr_val, b_size_val, b_cap_val = a_vals[0], a_vals[1], a_vals[2]
        self.run(Indicate(VGroup(b_ptr_val, b_size_val, b_cap_val), scale_factor=1.15, color=GATE),
                 Circumscribe(b_boxes, color=GATE, buff=0.06, stroke_width=3), dur=0.45)

        # term_b @ "B's" 9.86: terminal types b.data()
        self.at(word_t("B's"))
        self.mark("term_b")
        self.run(AddTextLetterByLetter(t1), dur=0.75)
        # emphasise 2b0 on "2B0." and match it to b.ptr
        self.at(word_t("2B0"))
        t_2b0 = t1[20:23]
        p_2b0 = b_ptr_val[1:4]
        p_hl = Rectangle(width=p_2b0.width + 0.1, height=0.34, stroke_width=0,
                         fill_color=HL_Y, fill_opacity=1).move_to(p_2b0).set_z_index(5)
        self.run(t_2b0.animate.set_color(HL_Y), FadeIn(p_hl),
                 Circumscribe(t_2b0, color=HL_Y, buff=0.06, stroke_width=3),
                 Circumscribe(b_boxes[0], color=MARK, buff=0.06, stroke_width=4), dur=0.9)

        # same_addr @ "same" 12.52: ghost of a's old ptr + dashed link to b.ptr
        self.at(word_t("same"))
        self.mark("same_addr")
        ghost = mono("…2b0", fs=VAL_FS, color=MARK).move_to(a_ptr_start).set_z_index(6)
        echo_box = DashedVMobject(Rectangle(width=SW + 0.14, height=SH + 0.14).move_to(slot_center(AY, 0))
                                  .set_stroke(MARK, 5), num_dashes=18).set_z_index(7)
        link_path = lane((0.47, ya), (0.4, ya - 0.45), (0.38, (ya + yb) / 2), (0.4, yb + 0.45), (0.47, yb))
        link = DashedVMobject(link_path.set_stroke(MARK, 4), num_dashes=18).set_z_index(3)
        self.run(a_null[0].animate.set_opacity(0.0), FadeIn(ghost, scale=1.4),
                 Create(echo_box), Create(link), dur=0.3)
        self.at(word_t("had", after=13.0))
        self.run(Indicate(ghost, color=MARK, scale_factor=1.3),
                 Indicate(b_ptr_val, color=MARK, scale_factor=1.25), dur=0.6)
        self.at(14.75)
        self.run(FadeOut(ghost), FadeOut(link), FadeOut(echo_box), a_null[0].animate.set_opacity(1.0), dur=0.5)

        # a_zero @ "size" 16.10: terminal types a.size(); a's size slot flagged
        self.at(word_t("size"))
        self.mark("a_zero")
        self.run(AddTextLetterByLetter(t2), dur=0.45)
        self.run(Circumscribe(a_boxes[1], color=KEY, buff=0.05, stroke_width=4),
                 Indicate(a_null[1], color=KEY, scale_factor=1.5),
                 Indicate(t2[-1], color=T_GOOD, scale_factor=1.5), dur=0.8)

        # theft @ "theft" 19.14: the title lands
        self.at(word_t("theft"))
        self.mark("theft")
        title = Text("a move is a theft", font=SERIF, slant=ITALIC, font_size=34, color=INK)
        title.move_to([cp_left + 0.35, -2.45, 0], aligned_edge=LEFT).set_z_index(5)
        hi = Rectangle(width=title.width + 0.4, height=title.height * 0.62, stroke_width=0,
                       fill_color=HL_P, fill_opacity=1)
        hi.move_to(title.get_center() + DOWN * 0.05).rotate(0.012).set_z_index(3)
        self.run(GrowFromEdge(hi, LEFT), FadeIn(title, shift=UP * 0.12, scale=1.06), dur=0.5)

        # replay @ "takes" 20.80: the steal path glows again, then b's arrow
        self.at(word_t("takes"))
        self.mark("replay")
        glow = steal_arc.copy().set_stroke(MARK, 10)
        glow_dot = Dot(radius=0.11, color=MARK).move_to(steal_arc.get_start()).set_z_index(8)
        self.add(glow_dot)
        self.run(ShowPassingFlash(glow, time_width=0.6),
                 MoveAlongPath(glow_dot, steal_arc, rate_func=smooth), dur=0.85)
        arr_glow = ptr_curve(tail.get_center()).set_stroke(MARK, 10)
        self.run(ShowPassingFlash(arr_glow, time_width=0.6), FadeOut(glow_dot, scale=0.5), dur=0.6)

        # valid @ "empty" 24.20: calm label on a
        self.at(word_t("empty"))
        self.mark("valid")
        v_txt = hand("empty, but valid", fs=LABEL_FS + 1, color=INK)
        v_bg = RoundedRectangle(corner_radius=0.1, width=v_txt.width + 0.3, height=v_txt.height + 0.2,
                                stroke_color=VALUE, stroke_width=2, fill_color=HL_M, fill_opacity=1)
        valid = VGroup(v_bg, v_txt.move_to(v_bg)).move_to([HX0 + 1.5 * SW + 0.1, AY - 0.9, 0]).set_z_index(5)
        self.run(FadeIn(valid, shift=DOWN * 0.15),
                 Circumscribe(a_boxes, color=VALUE, buff=0.08, stroke_width=3), dur=0.8)

        # no_copy @ "No" 26.18 ("no characters copied"): buffer pulses in place, counter = 0
        self.at(word_t("No", after=26.0))
        self.mark("no_copy")
        chars = ValueTracker(0)
        bytes_ = ValueTracker(0)
        counter = always_redraw(lambda: hand(f"chars copied: {int(round(chars.get_value()))}",
                                             fs=LABEL_FS + 1, color=INK)
                                .move_to([4.25, -0.7, 0], aligned_edge=LEFT).set_z_index(5))
        self.run(FadeIn(counter, shift=UP * 0.1),
                 LaggedStart(*[Indicate(c, color=MARK, scale_factor=1.15) for c in cells], lag_ratio=0.12),
                 Indicate(buf_outline, color=MARK, scale_factor=1.0), dur=1.1)
        self.run(Circumscribe(counter, color=MARK, buff=0.08, stroke_width=3), dur=0.6)

        # handle @ "few" 28.56: b's slots light up one by one, bytes counter climbs
        self.at(word_t("few"))
        self.mark("handle")
        bcount = always_redraw(lambda: hand(f"bytes copied: {int(round(bytes_.get_value()))}",
                                            fs=LABEL_FS + 1, color=GATE)
                               .move_to([4.25, -1.25, 0], aligned_edge=LEFT).set_z_index(5))
        self.add(bcount)
        lit_times = [word_t("few"), word_t("few") + 0.42, word_t("handle")]
        for i, tt in enumerate(lit_times):
            self.at(tt)
            self.run(b_boxes[i].animate.set_fill(HL_Y, 1),
                     Indicate(VGroup(b_heads[i], a_vals[i]), color=GATE, scale_factor=1.2),
                     bytes_.animate.set_value(8 * (i + 1)), dur=0.3)
        self.at(word_t("24"))
        note = hand("like vector's 24-byte handle", fs=LABEL_FS + 1, color=QUIET)
        note.move_to([HX0 + 1.5 * SW, BY - 0.85, 0])
        self.run(FadeIn(note, shift=UP * 0.12), Indicate(bcount, color=GATE, scale_factor=1.1), dur=0.6)

        # end @ 33.0: hold
        self.at(33.0)
        self.mark("end")
        total = math.ceil(WORDS["duration"] * FPS - 1e-6)  # 1000 frames
        self.at(total / FPS)

        OUT_EVENTS.write_text(json.dumps(self.events, indent=1))
        print("SCENE FRAMES", self.f)
