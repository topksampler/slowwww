window.SCENE = () => {
  // pile of text
  region('pile', { x: 200, y: 200, w: 520, h: 600 });
  at('pile', 0.02, 1.0, txt(430, 270, 'tokenizer', { font: 'title', size: 72, a: 'middle' }), 'write');
  at('pile', 0.16, 0.7, txt(430, 318, 'where every language model starts', { c: 'quiet', size: 26, a: 'middle' }), 'write');
  docStack('pile', 0.5, 0.35, { x: 260, y: 370 });
  at('pile', 0.86, 0.6, txt(480, 720, 'a pile of text', { c: 'note', size: 34, a: 'middle' }), 'write');
  at('pile', 0.9, 0.6, txt(480, 758, 'books, web pages, code', { c: 'quiet', size: 22, a: 'middle' }), 'write');
  // bytes
  region('bytes', { x: 560, y: 300, w: 1000, h: 420 });
  at('bytes', 0.02, 0.6, arrow(560, 520, 700, 440), 'sketch');
  at('bytes', 0.06, 0.5, txt(600, 455, 'utf-8', { c: 'arrow', size: 24 }), 'write');
  [['h', 760, ['104'], 722, '1 byte'], ['é', 1010, ['195', '169'], 930, '2 bytes'], ['안', 1300, ['236', '149', '136'], 1180, '3 bytes']].forEach(([ch, cx, bs, x0, lab], i) => {
    const f = 0.14 + i * 0.15;
    at('bytes', f, 0.4, txt(cx, 390, ch, { size: 70, a: 'middle' }), 'write');
    at('bytes', f + 0.05, 0.35, arrow(cx, 410, cx, 478, 'ink', 2.2), 'sketch');
    const row = boxRow('bytes', f + 0.08, 0.08, { x: x0, y: 492, items: bs, w: 76, h: 56, c: 'good', size: 28, bold: true, sw: 2.4 });
    at('bytes', f + 0.18, 0.4, txt((row.x + row.right) / 2, 590, lab, { c: 'note', size: 24, a: 'middle' }), 'write'); });
  at('bytes', 0.74, 0.5, path('M 700 625 Q 1060 650 1440 625', 'quiet', 1.8), 'sketch');
  at('bytes', 0.78, 0.7, txt(1070, 690, 'every byte is a number from 0 to 255', { c: 'arrow', size: 30, a: 'middle' }), 'reveal');
  // pairs
  region('pairs', { x: 1720, y: 240, w: 1000, h: 420 });
  at('pairs', 0.0, 0.5, txt(1760, 276, 'bytes, shown as letters', { c: 'note', size: 24 }), 'write');
  const row = boxRow('pairs', 0.03, 0.25, { x: 1760, y: 300, items: 'this_that_then'.split(''), size: 34 });
  for (let k = 0; k < 13; k++) at('pairs', 0.32 + k * 0.022, 0.25, path(`M ${row.cx(k)} 372 Q ${row.cx(k) + 31} 388 ${row.cx(k + 1)} 372`, 'quiet', 1.6), k % 4 ? null : 'sketch');
  [0, 5, 10].forEach((k, i) => at('pairs', 0.62 + i * 0.05, 0.4, rect(row.left(k) - 5, 294, 128, 72, 'accent', 3), 'sketch'));
  at('pairs', 0.45, 0.5, txt(1800, 452, 'count every pair', { c: 'arrow', size: 28 }), 'write');
  [['th   3', 'accent'], ['hi   1'], ['is   1']].forEach(([s, c], i) => at('pairs', 0.52 + i * 0.05, 0.35, txt(1810, 505 + i * 46, s, { c: c || 'ink', size: 32, bold: !!c }), 'write'));
  [['s_   1'], ['_t   2'], ['at   1']].forEach(([s], i) => at('pairs', 0.6 + i * 0.05, 0.35, txt(1990, 505 + i * 46, s, { size: 32 }), 'write'));
  at('pairs', 0.82, 0.5, ell(1850, 494, 140, 62, 'accent', 3), 'reveal');
  // vocabulary
  region('vocab', { x: 2840, y: 180, w: 540, h: 720 });
  const tb = table('newtoken', 0.02, 0.5, { x: 2860, y: 244, w: 500, rowH: 70, title: 'vocabulary', col2: 210,
    rows: [['0 - 255', 'one per byte', null, 0.12], ['256', 't + h = th', 'accent', 0.48], ['257', '_ + th = _th', 'accent', ['repeat', 0.2]], ['258', 'th + e = the', 'accent', ['repeat', 0.36]], ['. . .', null, null, ['repeat', 0.5]], ['50,255', null, null, ['repeat', 0.6]], null, null, null] });
  at('newtoken', 0.3, 0.6, arrow(2650, 340, 2855, 372), 'sketch');
  [0, 5, 10].forEach((k, i) => at('newtoken', 0.66 + i * 0.06, 0.3, txt(row.cx(k) + 31, 414, '256', { c: 'good', size: 24, bold: true, a: 'middle' }), 'write'));
  at('newtoken', 0.86, 0.5, txt(2300, 452, 'a brand new token', { c: 'good', size: 28 }), 'reveal');
  // loop
  region('loop', { x: 2200, y: 620, w: 400, h: 420 });
  at('repeat', 0.02, 0.8, loopArrow(2380, 760, 105), 'sketch');
  at('repeat', 0.12, 0.4, txt(2380, 770, 'repeat', { c: 'arrow', size: 30, a: 'middle' }), 'write');
  at('repeat', 0.66, 0.5, txt(2380, 950, 'x 50,000 merges', { c: 'warn', size: 44, bold: true, a: 'middle' }), 'reveal');
  at('repeat', 0.78, 0.5, txt(2380, 992, 'that is what GPT-2 did', { c: 'quiet', size: 24, a: 'middle' }), 'write');
  // the tokenizer
  region('top', { x: 200, y: 180, w: 3240, h: 1260 });
  bracket('tokenizer', 0.22, 0.3, { x1: 640, x2: 3420, y: 1110 });
  at('tokenizer', 0.4, 0.9, txt(2030, 1290, 'the tokenizer', { font: 'title', size: 110, a: 'middle' }), 'reveal');
  at('tokenizer', 0.55, 1.0, txt(2030, 1380, 'vocabulary + merge rules, applied in order', { c: 'note', size: 60, a: 'middle' }), 'write');
  // network
  region('input', { x: 220, y: 1600, w: 1500, h: 400 });
  at('network', 0.0, 0.6, txt(440, 1775, 'hello world', { size: 56, a: 'middle' }), 'write');
  at('network', 0.08, 0.4, arrow(620, 1760, 800, 1760, 'arrow', 3), 'sketch');
  at('network', 0.12, 0.5, rect(820, 1690, 260, 130, 'good', 3), 'sketch');
  at('network', 0.16, 0.5, txt(950, 1772, 'tokenizer', { font: 'title', size: 40, c: 'good', a: 'middle' }), 'write');
  at('network', 0.24, 0.4, arrow(1100, 1760, 1230, 1760, 'arrow', 3), 'sketch');
  const tk = boxRow('network', 0.28, 0.06, { x: 1250, y: 1705, items: ['hello', '_world'], w: 190, h: 90, gap: 20, c: 'good', size: 40, bold: true, sw: 2.6 });
  [0, 1].forEach(k => { at('network', 0.4 + k * 0.02, 0.3, arrow(tk.cx(k), 1800, tk.cx(k), 1850, 'ink', 2.2), 'sketch'); at('network', 0.44 + k * 0.02, 0.4, txt(tk.cx(k), 1900, ['15339', '1917'][k], { size: 40, a: 'middle' }), 'write'); });
  at('network', 0.5, 0.5, txt(1450, 1950, 'GPT-4 token IDs', { c: 'quiet', size: 24, a: 'middle' }), 'write');
  region('net', { x: 1900, y: 1460, w: 1200, h: 560 });
  at('network', 0.55, 0.5, arrow(1690, 1880, 1940, 1780, 'arrow', 3), 'sketch');
  const nn = net('network', 0.58, 0.2, { x: 2000, y: 1760 });
  at('network', 0.8, 0.6, txt(2300, 1490, 'neural network', { c: 'note', size: 34, a: 'middle' }), 'write');
  at('network', 0.84, 0.4, arrow(nn.right, 1760, 2780, 1760, 'arrow', 3), 'sketch');
  at('network', 0.88, 0.4, rect(2800, 1710, 230, 100, 'ink', 2.6), 'sketch');
  at('network', 0.9, 0.4, txt(2915, 1772, 'next token', { size: 34, a: 'middle' }), 'write');
  at('network', 0.93, 0.5, txt(2000, 1960, 'only numbers go in', { c: 'warn', size: 30, a: 'middle' }), 'reveal');
  // punchline
  region('all', { x: 200, y: 180, w: 3400, h: 1960 });
  at('punchline', 0.35, 0.9, ell(1040, 370, 780, 170, 'warn', 7), 'sketch');
  at('punchline', 0.45, 0.9, ell(2300, 1760, 820, 560, 'warn', 7), 'sketch');
  at('punchline', 0.62, 1.0, txt(3180, 1500, 'it never saw', { c: 'warn', size: 110, a: 'middle' }), 'reveal');
  at('punchline', 0.72, 1.0, txt(3180, 1620, 'the letters', { c: 'warn', size: 110, a: 'middle' }), 'write');
};
