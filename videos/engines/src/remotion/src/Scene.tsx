import React from "react";
import {
  AbsoluteFill, Easing, interpolate, spring, useCurrentFrame, useVideoConfig, Sequence,
} from "remotion";
import { evolvePath, getPointAtLength, getTangentAtLength, getLength } from "@remotion/paths";
import "./fonts";
import words from "./words.json";
import { buildFrames, wordFrame } from "./timing.mjs";

// ---------- palette ----------
const C = {
  bg: "#F4F1EA", grid: "#ddd6c6", ink: "#1C1B19", quiet: "#857f73", key: "#2F4C9C",
  value: "#2E7D4F", beta: "#B5832A", error: "#C2412D", gate: "#7A4FA0", mark: "#A8326E",
  hlYellow: "#F6E27A", hlPink: "#F4B6C2", hlMint: "#BFE8D0",
  tBg: "#23221F", tText: "#EDE8DC", tGood: "#8FD19E", tDim: "#9C968A",
};
const MONO = "'JB Mono', monospace";
const HAND = "Kalam, cursive";
const SERIF = "Newsreader, serif";
const BRUSH = "'Caveat Brush', cursive";

// ---------- timing (all from words.json) ----------
const F = buildFrames(words);           // frame on which each event is first visibly moving
const S = (id: string) => F[id] - 1;    // keyframe start: value is 0 here, moving on F[id]
const W = (w: string, near: number) => wordFrame(words, w, near);
const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
const ease = Easing.bezier(0.33, 0, 0.2, 1);
const easeOut = Easing.bezier(0.16, 1, 0.3, 1);
const ramp = (f: number, a: number, len: number, e = ease) =>
  interpolate(f, [a, a + len], [0, 1], { ...clamp, easing: e });

// ---------- layout ----------
const SLOT_W = 130, SLOT_H = 100, SLOT_X = 975;
const A_TOP = 200, B_TOP = 620;
const slotCx = (i: number) => SLOT_X + SLOT_W * i + SLOT_W / 2;
const BUF_X = 1470, BUF_Y = 440, CELL = 52, BUF_H = 64;
const ARROW_END = { x: BUF_X - 10, y: BUF_Y + BUF_H / 2 };
const SLOT_NAMES = ["ptr", "size", "cap"];
const A_VALS = ["…2b0", "100", "100"];

// steal path for chip i (from a's slot to b's slot), p in [0,1]
const BOW = [-80, -45, -45];
const chipPos = (i: number, p: number) => ({
  x: slotCx(i) + BOW[i] * Math.sin(Math.PI * p),
  y: A_TOP + SLOT_H / 2 + 6 + (B_TOP - A_TOP) * p,
});
const STEAL_PATH_PTR = (() => {
  const pts: string[] = [];
  for (let k = 0; k <= 40; k++) {
    const q = chipPos(0, k / 40);
    pts.push(`${k ? "L" : "M"}${q.x.toFixed(1)},${q.y.toFixed(1)}`);
  }
  return pts.join(" ");
})();

// ---------- small components ----------
const Panel: React.FC<{ x: number; y: number; w: number; h: number; title: string; dark?: boolean; children: React.ReactNode }> =
  ({ x, y, w, h, title, dark, children }) => (
    <div style={{
      position: "absolute", left: x, top: y, width: w, height: h, borderRadius: 14,
      background: dark ? C.tBg : "#FBF9F4", border: `2.5px solid ${dark ? C.tBg : C.ink}`,
      boxShadow: "0 6px 0 rgba(28,27,25,0.08)", overflow: "hidden",
    }}>
      <div style={{
        height: 52, display: "flex", alignItems: "center", gap: 10, padding: "0 20px",
        borderBottom: `2px solid ${dark ? "#3a3833" : "#d9d3c4"}`,
        fontFamily: MONO, fontSize: 28, color: dark ? C.tDim : C.quiet,
      }}>
        {dark ? ["#C2412D", "#B5832A", "#2E7D4F"].map((c) => (
          <span key={c} style={{ width: 14, height: 14, borderRadius: 7, background: c, display: "inline-block" }} />
        )) : null}
        <span style={{ marginLeft: dark ? 8 : 0 }}>{title}</span>
      </div>
      <div style={{ padding: "18px 24px" }}>{children}</div>
    </div>
  );

const typed = (s: string, f: number, start: number, cps = 40) => {
  const n = Math.max(0, Math.min(s.length, Math.floor(((f - start) / 30) * cps)));
  return n;
};

// ---------- scene ----------
export const Scene: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  // ctx settle-in (already on screen at frame 0)
  const settle = ramp(frame, 0, 0.8 * fps, easeOut);

  // line 3 typing
  const L3 = "std::string b = std::move(a);";
  const l3n = typed(L3, frame, S("line"), 52);
  const l3cursor = frame >= S("line") && frame < S("line") + 1.6 * fps && Math.floor(frame / 8) % 2 === 0;

  // b appears
  const bIn = spring({ frame: frame - S("b_appears"), fps, config: { damping: 14, stiffness: 140 } });

  // move highlight + tag
  const hl = ramp(frame, S("move_hl"), 0.45 * fps, easeOut);
  const tagIn = spring({ frame: frame - S("move_hl") - 4, fps, config: { damping: 12 } });
  const tagOut = ramp(frame, S("steal"), 0.3 * fps);

  // steal: ptr, size, cap leave in a short stagger
  const st = S("steal");
  const lift = [0, 3, 6].map((d) => ramp(frame, st + d, 5));
  const travel = [0, 3, 6].map((d) =>
    interpolate(frame, [st + 4 + d, st + 4 + d + 0.62 * fps], [0, 1], { ...clamp, easing: Easing.bezier(0.55, 0, 0.25, 1) }));
  const land = [0, 3, 6].map((d) => spring({ frame: frame - (st + 4 + d + Math.round(0.62 * fps)), fps, config: { damping: 9, stiffness: 180 } }));
  const aEmpty = ramp(frame, st + 0.75 * fps, 0.3 * fps);

  // arrow: tail rides on the ptr chip
  const pp = travel[0];
  const tailChip = chipPos(0, pp);
  const tail = { x: tailChip.x, y: tailChip.y - 6 + interpolate(pp, [0, 1], [SLOT_H / 2, -SLOT_H / 2]) };
  const c1 = { x: tail.x, y: tail.y + interpolate(pp, [0, 1], [130, -110]) };
  const arrowPath = `M${tail.x},${tail.y} C${c1.x},${c1.y} 1270,${ARROW_END.y} ${ARROW_END.x},${ARROW_END.y}`;
  const aLen = getLength(arrowPath);
  const tip = getPointAtLength(arrowPath, aLen);
  const tan = getTangentAtLength(arrowPath, aLen - 0.5);
  const ang = Math.atan2(tan.y, tan.x);
  const head = [0, 1, -1].map((k) => k === 0 ? `${tip.x + 6 * Math.cos(ang)},${tip.y + 6 * Math.sin(ang)}`
    : `${tip.x - 22 * Math.cos(ang) + k * 11 * Math.sin(ang)},${tip.y - 22 * Math.sin(ang) - k * 11 * Math.cos(ang)}`).join(" ");

  // terminal
  const T1 = "b.data() = 0x555e20ed12b0";
  const t1n = typed(T1, frame, S("term_b"), 34);
  const f2b0 = W("2B0.", 11);
  const em2b0 = ramp(frame, f2b0 - 1, 0.35 * fps, easeOut);
  const T2 = "a.size() = 0";
  const t2n = typed(T2, frame, S("a_zero"), 34);

  // same address link
  const sa = S("same_addr");
  const saIn = ramp(frame, sa, 0.7 * fps);
  const saOut = 1 - ramp(frame, W("And", 14.9) + 6, 0.5 * fps);
  const linkPath = `M${SLOT_X - 4},${A_TOP + 60} C${SLOT_X - 70},${A_TOP + 170} ${SLOT_X - 70},${B_TOP - 70} ${SLOT_X - 4},${B_TOP + 40}`;
  const link = evolvePath(saIn, linkPath);

  // a_zero pulse
  const az = S("a_zero");
  const azPulse = interpolate(frame, [az, az + 6, az + 22], [0, 1, 0], clamp);

  // theft title
  const th = S("theft");
  const thText = ramp(frame, th, 0.35 * fps, easeOut);
  const thHl = ramp(frame, th + 4, 0.5 * fps, easeOut);

  // replay
  const rp = S("replay");
  const rpP = interpolate(frame, [rp, rp + 1.1 * fps], [0, 1], { ...clamp, easing: Easing.bezier(0.45, 0, 0.25, 1) });
  const rpVis = interpolate(frame, [rp, rp + 3, rp + 1.4 * fps, rp + 2.2 * fps], [0, 1, 1, 0], clamp);
  const rpTrail = evolvePath(rpP, STEAL_PATH_PTR);
  const rpHead = chipPos(0, rpP);

  // valid
  const vIn = spring({ frame: frame - S("valid"), fps, config: { damping: 200 } });

  // no copy
  const nc = S("no_copy");
  const ncPulse = (frame >= nc ? Math.sin(Math.min(1, (frame - nc) / (1.3 * fps)) * Math.PI * 2 - Math.PI / 2) * 0.5 + 0.5 : 0)
    * (frame < nc + 1.3 * fps ? 1 : 0);
  const ncIn = spring({ frame: frame - nc - 6, fps, config: { damping: 14 } });

  // handle slots light up one by one
  const hd = S("handle");
  const hdOn = [0, 7, 14].map((d) => spring({ frame: frame - hd - d, fps, config: { damping: 15, stiffness: 160 } }));
  const noteIn = ramp(frame, S("note24"), 0.4 * fps, easeOut);

  // ---------- render helpers ----------
  const slotBox = (who: "a" | "b", i: number, extra?: React.CSSProperties) => {
    const top = who === "a" ? A_TOP : B_TOP;
    const lit = who === "b" ? hdOn[i] : 0;
    return (
      <div key={who + i} style={{
        position: "absolute", left: SLOT_X + SLOT_W * i, top, width: SLOT_W, height: SLOT_H,
        border: `3px solid ${C.gate}`, marginLeft: i ? -3 : 0, boxSizing: "border-box",
        background: lit > 0.01 ? `rgba(246,226,122,${0.95 * Math.min(1, lit)})` : "rgba(251,249,244,0.92)",
        ...extra,
      }}>
        <div style={{ position: "absolute", top: 4, width: "100%", textAlign: "center", fontFamily: HAND, fontSize: 28, color: C.quiet, lineHeight: "32px" }}>
          {SLOT_NAMES[i]}
        </div>
      </div>
    );
  };
  const valText = (t: string, i: number, color: string, opacity: number, top: number) => (
    <div key={t + i + top} style={{
      position: "absolute", left: SLOT_X + SLOT_W * i - (i ? 3 : 0), top: top + 44, width: SLOT_W, textAlign: "center",
      fontFamily: MONO, fontSize: 32, color, opacity, lineHeight: "44px", zIndex: 3,
    }}>{t}</div>
  );
  const ptrLabel = (dim = false) => (
    <span>…<span style={{ color: dim ? undefined : C.key, fontWeight: 700 }}>2b0</span></span>
  );

  // chips (a's values in flight)
  const chips = [0, 1, 2].map((i) => {
    const pos = chipPos(i, travel[i]);
    const flying = travel[i] > 0 && travel[i] < 1;
    const sc = 1 + 0.14 * lift[i] * (1 - travel[i]) + 0.12 * (travel[i] >= 1 ? (1 - land[i]) : 0);
    return (
      <div key={"chip" + i} style={{
        position: "absolute", left: pos.x - 60, top: pos.y - 24, width: 120, height: 48,
        display: "flex", alignItems: "center", justifyContent: "center",
        fontFamily: MONO, fontSize: 32, color: i === 0 ? C.key : C.ink, fontWeight: i === 0 ? 700 : 400,
        borderRadius: 10, scale: String(sc),
        background: flying || lift[i] * (1 - travel[i]) > 0.05 ? `rgba(246,226,122,${0.9 * Math.max(lift[i] * (1 - travel[i]), flying ? 1 : 0)})` : "transparent",
        boxShadow: flying ? "0 10px 18px rgba(28,27,25,0.22)" : "none",
        zIndex: 5,
      }}>
        {i === 0 ? <span>…<span style={{ fontWeight: 700 }}>2b0</span></span> : A_VALS[i]}
        {/* 2b0 match ring on b.ptr */}
        {i === 0 ? <div style={{
          position: "absolute", left: 40, top: 2, width: 66, height: 44, borderRadius: 8,
          border: `3px solid ${C.mark}`, opacity: em2b0 * (1 - ramp(frame, f2b0 + 2.4 * fps, 0.5 * fps)) + saIn * saOut,
        }} /> : null}
      </div>
    );
  });

  return (
    <AbsoluteFill style={{
      backgroundColor: C.bg,
      backgroundImage: `linear-gradient(${C.grid} 1px, transparent 1px), linear-gradient(90deg, ${C.grid} 1px, transparent 1px)`,
      backgroundSize: "24px 24px", backgroundPosition: "-1px -1px",
    }}>
      {/* ================= LEFT: code + terminal ================= */}
      <div style={{ translate: `0px ${(1 - settle) * 6}px` }}>
        <Panel x={60} y={70} w={800} h={262} title="cast.cpp">
          {[
            { n: 1, s: "std::string a(100, 'x');", o: 1 },
            { n: 2, s: "std::string&& r = std::move(a);", o: 0.38 },
          ].map((l) => (
            <div key={l.n} style={{ fontFamily: MONO, fontSize: 32, lineHeight: "58px", color: C.ink, opacity: l.o, whiteSpace: "pre" }}>
              <span style={{ color: C.quiet, marginRight: 22 }}>{l.n}</span>{l.s}
            </div>
          ))}
          <div style={{ fontFamily: MONO, fontSize: 32, lineHeight: "58px", color: C.ink, whiteSpace: "pre", position: "relative" }}>
            <span style={{ color: C.quiet, marginRight: 22, opacity: frame >= S("line") ? 1 : 0 }}>3</span>
            <span style={{ position: "relative" }}>
              {/* highlighter behind std::move(a) */}
              <span style={{
                position: "absolute", left: "16ch", top: 9, height: 42, width: `${12 * hl}ch`,
                background: C.hlYellow, borderRadius: 6, zIndex: 0,
              }} />
              <span style={{ position: "relative", zIndex: 1 }}>
                {L3.slice(0, Math.min(l3n, 16))}
                <span style={{ fontWeight: hl > 0.5 ? 700 : 400 }}>{L3.slice(16, Math.max(16, l3n))}</span>
              </span>
              <span style={{ position: "relative", zIndex: 1 }}>{l3n < 16 ? "" : ""}</span>
            </span>
            {l3cursor ? <span style={{ display: "inline-block", width: "0.6em", height: 36, background: C.ink, verticalAlign: -6, marginLeft: 2 }} /> : null}
          </div>
        </Panel>
        {/* NB: first 16 chars of line 3 are also gated by typing */}
        <Panel x={60} y={372} w={800} h={196} title="./cast" dark>
          <div style={{ fontFamily: MONO, fontSize: 32, lineHeight: "54px", color: C.tText, whiteSpace: "pre", position: "relative" }}>
            {T1.slice(0, Math.min(t1n, 22))}
            <span style={{ position: "relative", color: em2b0 > 0.3 ? C.tGood : C.tText, fontWeight: em2b0 > 0.3 ? 700 : 400 }}>
              {T1.slice(22, t1n)}
              <span style={{
                position: "absolute", left: -5, top: 4, width: "calc(3ch + 10px)", height: 46, borderRadius: 8,
                border: `3px solid ${C.hlPink}`, opacity: t1n >= T1.length ? em2b0 * (1 - ramp(frame, f2b0 + 2.4 * fps, 0.5 * fps)) : 0,
                scale: String(1 + 0.25 * (1 - em2b0)),
              }} />
            </span>
          </div>
          <div style={{ fontFamily: MONO, fontSize: 32, lineHeight: "54px", color: C.tGood, whiteSpace: "pre" }}>
            {T2.slice(0, t2n)}
          </div>
        </Panel>

        {/* theft title */}
        <div style={{ position: "absolute", left: 60, top: 640, opacity: thText, translate: `0px ${(1 - thText) * 18}px` }}>
          <div style={{ position: "relative", display: "inline-block", padding: "0 18px" }}>
            <div style={{
              position: "absolute", left: 0, top: 30, height: 74, width: `${100 * thHl}%`,
              background: C.hlPink, borderRadius: 8, rotate: "-0.6deg",
            }} />
            <div style={{ position: "relative", fontFamily: SERIF, fontStyle: "italic", fontSize: 92, color: C.ink, lineHeight: "130px" }}>
              a move is a theft
            </div>
          </div>
        </div>
      </div>

      {/* ================= RIGHT: stack + heap ================= */}
      <div style={{ position: "absolute", inset: 0, translate: `0px ${(1 - settle) * 10}px` }}>
        {/* zones */}
        <div style={{ position: "absolute", left: 898, top: 64, width: 488, height: 880, borderRadius: 48, background: "rgba(191,232,208,0.62)" }} />
        <div style={{ position: "absolute", left: 918, top: 76, fontFamily: HAND, fontSize: 30, color: C.quiet }}>stack</div>
        <div style={{ position: "absolute", left: 1428, top: 300, width: 452, height: 400, borderRadius: 48, background: "rgba(244,182,194,0.55)" }} />
        <div style={{ position: "absolute", left: 1450, top: 310, fontFamily: HAND, fontSize: 30, color: C.quiet }}>heap</div>

        {/* heap buffer: stays put; pulses on "no characters copied" */}
        <div style={{ position: "absolute", left: BUF_X - 6, top: 392, width: CELL * 7 + 12, textAlign: "center", fontFamily: MONO, fontSize: 28, color: C.quiet }}>
          0x555e20ed1<span style={{ color: C.key, fontWeight: 700 }}>2b0</span>
        </div>
        <div style={{
          position: "absolute", left: BUF_X, top: BUF_Y, width: CELL * 7, height: BUF_H, display: "flex",
          border: `3px solid ${C.gate}`, boxSizing: "border-box", background: "#FBF4F2",
          boxShadow: `0 0 0 ${10 * ncPulse}px rgba(168,50,110,${0.35 * ncPulse})`,
        }}>
          {["x", "x", "x", "x", "x", "…", "x"].map((c, k) => (
            <div key={k} style={{
              width: CELL, height: "100%", borderLeft: k ? `2px solid rgba(122,79,160,0.45)` : "none",
              display: "flex", alignItems: "center", justifyContent: "center",
              fontFamily: MONO, fontSize: 32, color: C.ink,
            }}>{c}</div>
          ))}
        </div>
        <div style={{ position: "absolute", left: BUF_X, top: BUF_Y + BUF_H + 8, width: CELL * 7, textAlign: "center", fontFamily: HAND, fontSize: 30, color: C.quiet }}>
          100 chars
        </div>
        {/* chars copied counter */}
        <div style={{
          position: "absolute", left: BUF_X - 10, top: 600, width: CELL * 7 + 20, textAlign: "center",
          fontFamily: HAND, fontWeight: 700, fontSize: 36, color: C.ink, opacity: Math.min(1, ncIn * 1.4),
          translate: `0px ${(1 - ncIn) * 16}px`,
        }}>
          chars copied: <span style={{ fontFamily: MONO, fontSize: 40, color: C.value, display: "inline-block", scale: String(0.6 + 0.4 * ncIn) }}>0</span>
        </div>

        {/* object a */}
        <div style={{ position: "absolute", left: SLOT_X, top: A_TOP - 64, fontFamily: HAND, fontWeight: 700, fontSize: 46, color: C.gate }}>a</div>
        {[0, 1, 2].map((i) => slotBox("a", i, i === 1 ? { boxShadow: `0 0 0 ${9 * azPulse}px rgba(168,50,110,${0.45 * azPulse})`, zIndex: 2 } : undefined))}
        {["null", "0", "0"].map((t, i) => valText(t, i, i === 1 && azPulse > 0.05 ? C.mark : C.quiet, aEmpty, A_TOP))}
        {/* same-address ghost in a.ptr */}
        <div style={{
          position: "absolute", left: SLOT_X + 8, top: A_TOP + 44, width: SLOT_W - 16, height: 46, borderRadius: 8,
          border: `3px dashed ${C.mark}`, opacity: saIn * saOut, background: C.bg, zIndex: 4,
          display: "flex", alignItems: "center", justifyContent: "center", fontFamily: MONO, fontSize: 30, color: C.mark,
        }}>…2b0</div>
        {/* tag on a */}
        <div style={{
          position: "absolute", left: SLOT_X + 70, top: A_TOP - 66, padding: "2px 16px", borderRadius: 10,
          border: `2.5px solid ${C.beta}`, background: "#FBF3E2", fontFamily: BRUSH, fontSize: 36, color: C.beta,
          opacity: Math.min(1, tagIn) * (1 - tagOut), scale: String(0.7 + 0.3 * tagIn), rotate: "-3deg", transformOrigin: "left center",
        }}>rvalue: take me</div>
        {/* empty but valid */}
        <div style={{
          position: "absolute", left: SLOT_X, top: A_TOP + SLOT_H + 10, fontFamily: HAND, fontWeight: 700, fontSize: 34, color: C.value,
          opacity: vIn, translate: `${(1 - vIn) * -20}px 0px`,
        }}>✓ empty, but valid</div>

        {/* object b */}
        <div style={{ opacity: Math.min(1, bIn * 1.5), scale: String(0.7 + 0.3 * bIn), transformOrigin: `${SLOT_X}px ${B_TOP}px`, position: "absolute", inset: 0 }}>
          <div style={{ position: "absolute", left: SLOT_X, top: B_TOP - 64, fontFamily: HAND, fontWeight: 700, fontSize: 46, color: C.gate }}>b</div>
          {[0, 1, 2].map((i) => slotBox("b", i))}
          {["null", "0", "0"].map((t, i) => valText(t, i, C.quiet, 1 - ramp(frame, st + 4 + i * 3 + 0.5 * fps, 4), B_TOP))}
        </div>
        {/* 8 B labels + vector note */}
        {[0, 1, 2].map((i) => (
          <div key={"8b" + i} style={{
            position: "absolute", left: SLOT_X + SLOT_W * i, top: B_TOP + SLOT_H + 6, width: SLOT_W, textAlign: "center",
            fontFamily: HAND, fontSize: 30, color: C.key, opacity: Math.min(1, hdOn[i]),
          }}>8 B</div>
        ))}
        <div style={{
          position: "absolute", left: SLOT_X - 40, top: B_TOP + SLOT_H + 62, fontFamily: HAND, fontWeight: 700, fontSize: 34, color: C.key,
          opacity: noteIn, translate: `0px ${(1 - noteIn) * 14}px`,
        }}>like vector's 24-byte handle</div>

        {/* svg overlay: arrow, link, replay */}
        <svg width={1920} height={1080} style={{ position: "absolute", left: 0, top: 0, overflow: "visible", zIndex: 4 }}>
          <path d={linkPath} fill="none" stroke={C.mark} strokeWidth={4} strokeDasharray={link.strokeDasharray}
            strokeDashoffset={link.strokeDashoffset} opacity={saOut} strokeLinecap="round" />
          <path d={arrowPath} fill="none" stroke={C.gate} strokeWidth={5} strokeLinecap="round" />
          <polygon points={head} fill={C.gate} />
          <circle cx={tail.x} cy={tail.y} r={8} fill={C.gate} />
          {/* replay: glowing trace of the steal */}
          <path d={STEAL_PATH_PTR} fill="none" stroke={C.mark} strokeWidth={12} strokeLinecap="round" opacity={0.35 * rpVis}
            strokeDasharray={rpTrail.strokeDasharray} strokeDashoffset={rpTrail.strokeDashoffset} />
          <circle cx={rpHead.x} cy={rpHead.y} r={16} fill={C.mark} opacity={rpVis * (rpP > 0 && rpP < 1 ? 0.9 : 0.4)}
            style={{ filter: "drop-shadow(0 0 10px rgba(168,50,110,0.8))" }} />
        </svg>
        {/* "same address" label */}
        <div style={{
          position: "absolute", left: SLOT_X - 40, top: 418, fontFamily: BRUSH, fontSize: 38, color: C.mark,
          opacity: ramp(frame, sa + 8, 10) * saOut, background: "rgba(244,241,234,0.85)", padding: "0 10px", borderRadius: 8, zIndex: 6,
        }}>same address</div>

        {chips}
      </div>
    </AbsoluteFill>
  );
};
