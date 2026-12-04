import {
  Code, Line, LezerHighlighter, Node, Rect, Txt, CubicBezier, Circle,
  lines, word, makeScene2D,
} from '@motion-canvas/2d';
import {
  Vector2, all, chain, createRef, createSignal, delay, easeInOutCubic,
  easeInOutSine, easeOutBack, easeOutCubic, easeInCubic, linear, sequence,
  useTime, waitFor, ThreadGenerator, BBox,
} from '@motion-canvas/core';
import {parser} from '@lezer/cpp';
import {HighlightStyle} from '@codemirror/language';
import {tags as t} from '@lezer/highlight';
import narration from '../words.json';

// ---------------------------------------------------------------- palette
const C = {
  bg: '#F4F1EA', grid: '#ddd6c6', ink: '#1C1B19', quiet: '#857f73',
  key: '#2F4C9C', value: '#2E7D4F', beta: '#B5832A', error: '#C2412D',
  gate: '#7A4FA0', mark: '#A8326E', hlYellow: '#F6E27A', hlPink: '#F4B6C2',
  hlMint: '#BFE8D0', termBg: '#23221F', termText: '#EDE8DC', good: '#8FD19E',
  dim: '#9C968A', paper: '#FBF9F4',
};
const MONO = 'JetBrains Mono';
const HAND = 'Kalam';

// ---------------------------------------------------------------- timing
// Every storyboard beat waits for an absolute narration time from words.json.
const W = narration.words as {w: string; t: number; end: number}[];
function wordT(text: string, nth = 0): number {
  const hits = W.filter(w => w.w === text);
  if (!hits[nth]) throw new Error(`word ${text}#${nth} not in words.json`);
  return hits[nth].t;
}
const T = {
  line: wordT('next'),            // 1.62
  b: wordT('B,'),                 // 3.42
  moveHl: wordT('standard'),      // 5.14
  moveWord: wordT('move', 0),     // 5.46
  steal: wordT('move', 1),        // 7.90
  termB: wordT("B's"),            // 9.86
  twoB0: wordT('2B0.'),           // 11.02
  same: wordT('same'),            // 12.52
  andA: wordT('And'),             // 14.94
  aZero: wordT('size'),           // 16.10
  theft: wordT('theft.'),         // 19.144
  replay: wordT('takes'),         // 20.804
  valid: wordT('empty'),          // 24.204
  noCopy: wordT('No'),            // 26.184
  few: wordT('few'),              // 28.564
  slots: wordT('slots'),          // 28.784
  of: wordT('of', 1),             // 29.064
  handle: wordT('handle,'),       // 29.384
  n24: wordT('24'),               // 30.924
  end: narration.duration,        // 33.312
};

/** wait until absolute scene time `time` (seconds) */
function* at(time: number): ThreadGenerator {
  const d = time - useTime();
  if (d > 1e-6) yield* waitFor(d);
}
/** record the frame time a storyboard event starts moving (read by render.mjs) */
function ev(id: string) {
  const time = useTime();
  console.log(`MCEVENT ${id} ${time.toFixed(4)}`);
}

// screen px (top-left origin, like the brief) -> Motion Canvas (centre origin)
const P = (x: number, y: number) => new Vector2(x - 960, y - 540);

// ---------------------------------------------------------------- code highlighting (cream theme)
const style = HighlightStyle.define([
  {tag: [t.keyword, t.typeName, t.className, t.standard(t.typeName)], color: C.key},
  {tag: [t.namespace], color: C.quiet},
  {tag: [t.number], color: C.beta},
  {tag: [t.string, t.character], color: C.value},
  {tag: [t.function(t.variableName), t.function(t.name)], color: C.mark},
  {tag: [t.punctuation, t.paren, t.separator, t.derefOperator], color: C.quiet},
  {tag: [t.operator], color: C.ink},
  {tag: [t.variableName, t.name], color: C.ink},
]);
const cpp = new LezerHighlighter(parser, style);

// ---------------------------------------------------------------- layout constants
const SLOT_W = 110, SLOT_H = 96;
const OBJ_LEFT = 990;
const A_TOP = 280, B_TOP = 680;
const slotX = (i: number) => OBJ_LEFT + SLOT_W / 2 + i * SLOT_W; // 1045 1155 1265
const valY = (top: number) => top + 63;
const BUF_LEFT = 1486, BUF_Y = 510, CELL = 44;
const BUF_CELLS = ['x', 'x', 'x', 'x', 'x', '…', 'x'];
const RAIL_X = 1440;

// steal flight path for the ptr chip (bows left, out of the stack's way)
const flight = {
  p0: P(slotX(0), valY(A_TOP)),
  p1: P(895, 450),
  p2: P(895, 640),
  p3: P(slotX(0), valY(B_TOP)),
};
function bez(p: typeof flight, s: number) {
  const u = 1 - s;
  return p.p0.scale(u * u * u)
    .add(p.p1.scale(3 * u * u * s))
    .add(p.p2.scale(3 * u * s * s))
    .add(p.p3.scale(s * s * s));
}

export default makeScene2D(function* (view) {
  view.fill(C.bg);

  // ---------------- notebook grid
  const gridPts: Vector2[][] = [];
  for (let x = 0; x <= 1920; x += 24) gridPts.push([P(x, 0), P(x, 1080)]);
  for (let y = 0; y <= 1080; y += 24) gridPts.push([P(0, y), P(1920, y)]);
  view.add(<Node opacity={0.55}>{gridPts.map(p => <Line points={p} stroke={C.grid} lineWidth={1} />)}</Node>);

  // ---------------- refs
  const code = createRef<Code>();
  const codeHl = createRef<Rect>();
  const termL1a = createRef<Txt>();
  const termL1b = createRef<Txt>();
  const termHl = createRef<Rect>();
  const termL2 = createRef<Txt>();
  const caret = createRef<Rect>();
  const title = createRef<Txt>();
  const titleHl = createRef<Rect>();
  const objB = createRef<Node>();
  const tag = createRef<Node>();
  const ghost = createRef<Node>();
  const link = createRef<Line>();
  const linkLabel = createRef<Txt>();
  const validLbl = createRef<Txt>();
  const buffer = createRef<Node>();
  const counter = createRef<Node>();
  const replayPath = createRef<CubicBezier>();
  const replayDot = createRef<Circle>();
  const note = createRef<Txt>();
  const bOutline = createRef<Rect>();

  // ---------------- left: code panel
  view.add(
    <Rect position={P(456, 199)} width={800} height={270} fill={C.paper} stroke={C.ink}
      lineWidth={2} radius={10} clip>
      <Rect position={[0, -135 + 26]} width={800} height={52} fill={'#ECE7DC'} />
      <Line points={[[-400, -83], [400, -83]]} stroke={C.ink} lineWidth={2} />
      <Txt position={[-400 + 24, -109]} offset={[-1, 0]} text={'cast.cpp'} fontFamily={MONO}
        fontSize={28} fill={C.quiet} />
      <Code ref={code} position={[0, 26]} width={744} height={156} fontFamily={MONO}
        fontSize={34} lineHeight={52} fill={C.ink} highlighter={cpp}
        code={`std::string a(100, 'x');\nstd::string&& r = std::move(a);`}>
        <Rect ref={codeHl} fill={C.hlYellow} compositeOperation={'multiply'} radius={6}
          opacity={0} />
      </Code>
    </Rect>,
  );

  // ---------------- left: terminal panel
  view.add(
    <Rect position={P(456, 495)} width={800} height={230} fill={C.termBg} radius={10} clip>
      <Circle position={[-370, -89]} size={14} fill={'#C2412D'} />
      <Circle position={[-346, -89]} size={14} fill={'#B5832A'} />
      <Circle position={[-322, -89]} size={14} fill={'#2E7D4F'} />
      <Txt position={[-296, -89]} offset={[-1, 0]} text={'./cast'} fontFamily={MONO}
        fontSize={28} fill={C.dim} />
      <Line points={[[-400, -63], [400, -63]]} stroke={'#3a3833'} lineWidth={2} />
      <Rect ref={termHl} fill={C.hlYellow} opacity={0} radius={4} offset={[-1, 0]} height={6} />
      <Txt ref={termL1a} position={[-372, -16]} offset={[-1, 0]} text={''} fontFamily={MONO}
        fontSize={32} fill={C.termText} />
      <Txt ref={termL1b} offset={[-1, 0]} text={''} fontFamily={MONO} fontSize={32}
        fill={C.termText} fontWeight={700} />
      <Txt ref={termL2} position={[-372, 40]} offset={[-1, 0]} text={''} fontFamily={MONO}
        fontSize={32} fill={C.termText} />
      <Rect ref={caret} position={[-372 + 9, -16]} width={18} height={34} fill={C.dim} opacity={0.8} />
    </Rect>,
  );
  termL1b().position(() => termL1a().position().addX(termL1a().width()));

  // ---------------- left: title (lands at "theft")
  view.add(
    <Node position={P(456, 760)}>
      <Rect ref={titleHl} offset={[-1, 0]} height={64} fill={C.hlPink} radius={8} width={0}
        compositeOperation={'multiply'} />
      <Txt ref={title} text={'a move is a theft'} fontFamily={'Newsreader'} fontStyle={'italic'}
        fontSize={84} fill={C.ink} opacity={0} />
    </Node>,
  );
  titleHl().position(() => [-title().width() / 2 - 16, 8]);

  // ---------------- right: zones
  view.add(
    <>
      <Rect position={P(1135, 540)} width={430} height={940} fill={C.hlMint} opacity={0.6} radius={32} />
      <Txt position={P(950, 104)} offset={[-1, 0]} text={'stack'} fontFamily={HAND} fontSize={32} fill={C.quiet} />
      <Rect position={P(1645, 510)} width={490} height={640} fill={C.hlPink} opacity={0.55} radius={32} />
      <Txt position={P(1420, 224)} offset={[-1, 0]} text={'heap'} fontFamily={HAND} fontSize={32} fill={C.quiet} />
    </>,
  );

  // ---------------- string objects
  const slotNames = ['ptr', 'size', 'cap'];
  const slotBg: Record<'a' | 'b', Rect[]> = {a: [], b: []};
  function stringObject(name: 'a' | 'b', top: number) {
    const cy = top + SLOT_H / 2;
    return (
      <Node>
        <Txt position={P(958, cy)} text={name} fontFamily={HAND} fontWeight={700} fontSize={48} fill={C.gate} />
        {slotNames.map((_, i) => (
          <Rect ref={(r: Rect) => slotBg[name][i] = r} position={P(slotX(i), cy)} width={SLOT_W}
            height={SLOT_H} fill={C.paper} />
        ))}
        <Line points={[P(OBJ_LEFT + SLOT_W, top), P(OBJ_LEFT + SLOT_W, top + SLOT_H)]} stroke={C.gate} lineWidth={2} />
        <Line points={[P(OBJ_LEFT + 2 * SLOT_W, top), P(OBJ_LEFT + 2 * SLOT_W, top + SLOT_H)]} stroke={C.gate} lineWidth={2} />
        <Rect position={P(OBJ_LEFT + 1.5 * SLOT_W, cy)} width={3 * SLOT_W} height={SLOT_H}
          stroke={C.gate} lineWidth={3} radius={8} />
        {slotNames.map((s, i) => (
          <Txt position={P(slotX(i), top + 22)} text={s} fontFamily={HAND} fontSize={28} fill={C.quiet} />
        ))}
      </Node>
    );
  }
  view.add(stringObject('a', A_TOP));
  view.add(<Node ref={objB} opacity={0}>{stringObject('b', B_TOP)}</Node>);

  // value chips (separate nodes so they can travel between objects)
  const chip = (text: string, x: number, y: number, color = C.ink) => {
    const r = createRef<Txt>();
    view.add(<Txt ref={r} position={P(x, y)} text={text} fontFamily={MONO} fontSize={32} fill={color} />);
    return r;
  };
  const aPtr = chip('…2b0', slotX(0), valY(A_TOP), C.gate);
  const aSize = chip('100', slotX(1), valY(A_TOP), C.beta);
  const aCap = chip('100', slotX(2), valY(A_TOP), C.beta);
  const aNull = [chip('null', slotX(0), valY(A_TOP), C.quiet), chip('0', slotX(1), valY(A_TOP), C.quiet),
    chip('0', slotX(2), valY(A_TOP), C.quiet)];
  const bInit = [chip('null', slotX(0), valY(B_TOP), C.quiet), chip('0', slotX(1), valY(B_TOP), C.quiet),
    chip('0', slotX(2), valY(B_TOP), C.quiet)];
  aNull.forEach(r => r().opacity(0));
  bInit.forEach(r => r().opacity(0));

  // ---------------- heap buffer (never moves)
  view.add(
    <Node ref={buffer} position={P(BUF_LEFT + (BUF_CELLS.length * CELL) / 2, BUF_Y)}>
      {BUF_CELLS.map((c, i) => (
        <Rect position={[(i - (BUF_CELLS.length - 1) / 2) * CELL, 0]} width={CELL} height={58}
          fill={C.paper} stroke={C.gate} lineWidth={2}>
          <Txt text={c} fontFamily={MONO} fontSize={30} fill={C.gate} />
        </Rect>
      ))}
    </Node>,
  );
  view.add(<Txt position={P(1640, 576)} text={'100 chars'} fontFamily={HAND} fontSize={30} fill={C.quiet} />);

  // ---------------- the pointer arrow: tail is glued to the ptr chip
  const fly = createSignal(0);           // 0 = in a.ptr, 1 = in b.ptr
  const lift = createSignal(0);          // chip pop while airborne
  aPtr().position(() => bez(flight, fly()));
  aPtr().scale(() => 1 + 0.25 * lift());
  const side = () => {                   // -1: leaves upward (a), +1: leaves downward (b)
    const s = -Math.cos(Math.PI * fly());
    return Math.abs(s) < 0.08 ? (s < 0 ? -0.08 : 0.08) : s;
  };
  const arrowPts = () => {
    const c = aPtr().position();
    const tail = c.addY(side() * 48 - 15);   // a: slot top edge, b: slot bottom edge
    const railY = tail.y + side() * 40;
    return [tail, new Vector2(tail.x, railY), new Vector2(RAIL_X - 960, railY),
      new Vector2(RAIL_X - 960, BUF_Y - 540), new Vector2(BUF_LEFT - 960 - 2, BUF_Y - 540)];
  };
  view.add(<Line points={arrowPts} stroke={C.gate} lineWidth={4} radius={18} endArrow arrowSize={16} />);
  view.add(<Circle position={() => aPtr().position().addY(side() * 48 - 15)} size={12} fill={C.gate} />);
  aPtr().moveToTop();

  // ---------------- annotations (hidden until their beat)
  view.add(
    <Node ref={tag} position={P(1155, 430)} opacity={0} scale={0.6}>
      <Line points={[[-12, -34], [0, -48], [12, -34]]} stroke={C.beta} lineWidth={3} />
      <Rect width={290} height={58} radius={29} fill={'#FBF3E2'} stroke={C.beta} lineWidth={3} />
      <Txt text={'rvalue: take me'} fontFamily={'Caveat Brush'} fontSize={36} fill={C.beta} />
    </Node>,
  );
  view.add(
    <Node ref={ghost} position={P(slotX(0), valY(A_TOP))} opacity={0}>
      <Rect width={104} height={46} radius={6} fill={C.hlYellow} opacity={0.75} />
      <Rect width={104} height={46} radius={6} stroke={C.quiet} lineWidth={2} lineDash={[8, 6]} />
      <Txt text={'…2b0'} fontFamily={MONO} fontSize={32} fill={C.quiet} />
    </Node>,
  );
  view.add(<Line ref={link} points={[P(slotX(0), 452), P(slotX(0), B_TOP - 6)]} stroke={C.mark}
    lineWidth={3} lineDash={[10, 8]} end={0} endArrow arrowSize={12} />);
  view.add(<Txt ref={linkLabel} position={P(1072, 560)} offset={[-1, 0]} text={'same address\na had'}
    fontFamily={HAND} fontWeight={700} fontSize={32} lineHeight={38} fill={C.mark} opacity={0} />);
  view.add(<Txt ref={validLbl} position={P(1155, 428)} text={'empty, but valid'} fontFamily={HAND}
    fontWeight={700} fontSize={36} fill={C.value} opacity={0} />);
  view.add(
    <Node ref={counter} position={P(1730, 650)} opacity={0}>
      <Txt position={[-20, 0]} offset={[1, 0]} text={'chars copied:'} fontFamily={HAND} fontSize={34} fill={C.ink} />
      <Txt position={[0, 0]} offset={[-1, 0]} text={'0'} fontFamily={MONO} fontWeight={700} fontSize={48} fill={C.value} />
    </Node>,
  );
  // replay path: from under a.ptr, bowing left, into the top of b.ptr
  view.add(<CubicBezier ref={replayPath} p0={P(1018, 384)} p1={P(880, 450)} p2={P(880, 610)}
    p3={P(1018, B_TOP - 8)} stroke={C.mark} lineWidth={9} lineCap={'round'} end={0} opacity={0.9}
    shadowColor={C.mark} shadowBlur={18} endArrow arrowSize={18} />);
  view.add(<Circle ref={replayDot} size={26} fill={C.mark} opacity={0} position={P(1018, 384)}
    shadowColor={C.mark} shadowBlur={20} />);
  view.add(<Rect ref={bOutline} position={P(OBJ_LEFT + 1.5 * SLOT_W, B_TOP + SLOT_H / 2)}
    width={3 * SLOT_W + 24} height={SLOT_H + 24} radius={14} stroke={C.key} lineWidth={4}
    lineDash={[12, 8]} end={0} />);
  view.add(<Txt ref={note} position={P(1155, 912)} text={"like vector's 24-byte handle"}
    fontFamily={HAND} fontSize={32} fill={C.key} opacity={0} />);
  aPtr().moveToTop();


  // ================================================================ timeline
  // ctx @0: everything is already there; line 2 quietly dims (settle-in).
  ev('ctx');
  code().selection(lines(0, 1));
  yield* code().selection(lines(0), 0.8, easeInOutSine);

  // line @1.62 "next line": line 3 is typed in.
  yield* at(T.line);
  ev('line');
  yield* code().selection([lines(0), lines(2)], 0);
  yield* code().code.append(`\nstd::string b = std::move(a);`, 0.9);

  // b_appears @3.42 "B,": an empty string object b pops into the stack.
  yield* at(T.b);
  ev('b_appears');
  objB().position([0, 30]);
  yield* all(
    objB().opacity(1, 0.45, easeOutCubic),
    objB().position([0, 0], 0.5, easeOutCubic),
    sequence(0.08, ...bInit.map(r => r().opacity(1, 0.3))),
  );

  // move_hl @5.14 "standard move": std::move(a) gets the highlighter; tag on a.
  yield* at(T.moveHl);
  ev('move_hl');
  const moveRange = word(2, 16, 12);
  const bb = code().getSelectionBBox(moveRange).reduce((u: BBox, b: BBox) => u.union(b));
  codeHl().position([bb.x - 4, bb.center.y]).offset([-1, 0]).height(bb.height + 4).width(0).opacity(1);
  yield* all(
    codeHl().width(bb.width + 8, 0.45, easeInOutCubic),
    code().selection([lines(0), moveRange], 0.45),
  );
  yield* at(T.moveWord + 0.1);
  yield* all(tag().opacity(1, 0.3), tag().scale(1, 0.45, easeOutBack));

  // steal @7.90 "move constructor runs": THE CLIMAX
  yield* at(T.steal);
  ev('steal');
  yield* all(
    tag().opacity(0, 0.25),
    bInit[0]().opacity(0, 0.2),
    // the pointer value is lifted out of a, flies to b dragging the arrow tail with it
    lift(1, 0.18, easeOutCubic),
    fly(1, 0.8, easeInOutCubic),
    delay(0.62, lift(0, 0.25, easeInCubic)),
    // size and cap follow, staggered
    delay(0.28, all(
      bInit[1]().opacity(0, 0.15),
      aSize().position(P(slotX(1), valY(B_TOP)), 0.55, easeInOutCubic),
    )),
    delay(0.42, all(
      bInit[2]().opacity(0, 0.15),
      aCap().position(P(slotX(2), valY(B_TOP)), 0.55, easeInOutCubic),
    )),
    // a is left with null / 0 / 0
    delay(0.55, sequence(0.1, ...aNull.map(r => r().opacity(1, 0.3)))),
    delay(0.85, all(
      codeHl().opacity(0, 0.3),
      code().selection([lines(0), lines(2)], 0.4),
    )),
  );

  // term_b @9.86 "B's data": terminal types b.data(); 2b0 emphasised and matched to b.ptr.
  yield* at(T.termB);
  ev('term_b');
  yield* termL1a().text('b.data() = 0x555e20ed1', 0.85, linear);
  caret().position(() => termL1b().position().addX(termL1b().width() + 9));
  yield* termL1b().text('2b0', 0.2, linear);
  yield* at(T.twoB0);
  termHl().position(termL1b().position().addY(24)).width(0).opacity(1);
  const bPtrHl = slotBg.b[0];
  yield* all(
    termL1b().fill(C.hlYellow, 0.3),
    termHl().width(termL1b().width(), 0.35, easeOutCubic),
    bPtrHl.fill(C.hlYellow, 0.35),
    chain(aPtr().scale(1.2, 0.18), aPtr().scale(1, 0.25)),
  );

  // same_addr @12.52 "same address": a ghost of a's old ptr echoes out of a, linked to b.ptr.
  yield* at(T.same);
  ev('same_addr');
  yield* all(
    ghost().opacity(1, 0.3),
    ghost().position(P(slotX(0), 424), 0.5, easeOutCubic),
    delay(0.3, link().end(1, 0.5, easeInOutCubic)),
    delay(0.5, linkLabel().opacity(1, 0.35)),
  );

  // clear the echo before the next beat
  yield* at(T.andA);
  yield* all(ghost().opacity(0, 0.4), link().opacity(0, 0.4), linkLabel().opacity(0, 0.4),
    bPtrHl.fill(C.paper, 0.4), termHl().opacity(0, 0.4), termL1b().fill(C.termText, 0.4));

  // a_zero @16.10 "size 0": terminal types a.size(); a's size slot pulses.
  yield* at(T.aZero);
  ev('a_zero');
  caret().position(() => termL2().position().addX(termL2().width() + 9));
  yield* all(
    termL2().text('a.size() = 0', 0.5, linear),
    delay(0.3, all(
      slotBg.a[1].fill(C.hlYellow, 0.3),
      aNull[1]().fill(C.ink, 0.3),
      chain(aNull[1]().scale(1.5, 0.2, easeOutCubic), aNull[1]().scale(1, 0.3)),
    )),
  );
  yield* waitFor(1.4);
  yield* all(slotBg.a[1].fill(C.paper, 0.5), aNull[1]().fill(C.quiet, 0.5));

  // theft @19.14: the title lands with a pink highlighter swipe.
  yield* at(T.theft);
  ev('theft');
  title().position([0, -20]);
  yield* all(
    title().opacity(1, 0.35),
    title().position([0, 0], 0.45, easeOutCubic),
    delay(0.15, titleHl().width(title().width() + 32, 0.5, easeInOutCubic)),
  );

  // replay @20.80 "takes": the steal path is traced again a -> b.
  yield* at(T.replay);
  ev('replay');
  replayDot().position(() => replayPath().getPointAtPercentage(replayPath().end()).position);
  yield* all(
    replayDot().opacity(1, 0.1),
    replayPath().end(1, 0.7, easeInOutCubic),
    delay(0.7, all(chain(aPtr().scale(1.25, 0.15), aPtr().scale(1, 0.25)), replayDot().opacity(0, 0.3))),
  );
  yield* replayPath().start(1, 0.5, easeInOutCubic);
  replayPath().opacity(0);

  // valid @24.20 "empty": a calm label on a.
  yield* at(T.valid);
  ev('valid');
  validLbl().position(P(1155, 448));
  yield* all(validLbl().opacity(1, 0.4), validLbl().position(P(1155, 430), 0.5, easeOutCubic));

  // no_copy @26.18 "No characters copied": the buffer pulses in place; counter stays 0.
  yield* at(T.noCopy);
  ev('no_copy');
  yield* all(
    chain(buffer().scale(1.1, 0.25, easeOutCubic), buffer().scale(1, 0.3, easeInOutSine),
      buffer().scale(1.06, 0.2), buffer().scale(1, 0.25)),
    delay(0.2, counter().opacity(1, 0.4)),
  );

  // handle @28.56 "few slots": b's ptr, size, cap light one by one.
  const lightOn = (i: number) => all(
    slotBg.b[i].fill(C.hlYellow, 0.25),
    chain([aPtr, aSize, aCap][i]().scale(1.3, 0.15), [aPtr, aSize, aCap][i]().scale(1, 0.2)),
  );
  yield* at(T.few);
  ev('handle');
  yield* lightOn(0);
  yield* at(T.slots);
  yield* lightOn(1);
  yield* at(T.of);
  yield* lightOn(2);
  yield* at(T.handle);
  yield* bOutline().end(1, 0.6, easeInOutCubic);
  yield* at(T.n24);
  note().position(P(1155, 930));
  yield* all(note().opacity(1, 0.4), note().position(P(1155, 912), 0.5, easeOutCubic));

  // end @33.0: hold
  yield* at(33.0);
  ev('end');
  yield* at(T.end);
});
