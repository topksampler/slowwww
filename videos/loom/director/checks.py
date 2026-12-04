"""The director's own gate: did the orchestra do what the reading asked, measured on the recorded desks, not on the plan.
  python3 -m director.checks SCENE_DIR
Each measure first proves itself: the same test with every turning point moved half a second must fail."""
import sys, os, json, glob, numpy as np, soundfile as sf
def run(scene):
    sc = json.load(open(os.path.join(scene, 'score.json'))); tl = json.load(open(os.path.join(scene, 'timeline.json'))); X = {}
    for f in glob.glob(os.path.join(scene, 'music', '*.wav')): X[os.path.basename(f)[:-4]], sr = sf.read(f, dtype='float32')
    acc = sum(X[k] for k in X if 'pizz' in k or k in ('piano', 'harp', 'timpani', 'bass_drum')); sus = sum(X[k] for k in X if not ('pizz' in k or k in ('piano', 'harp', 'timpani', 'bass_drum', 'timpani_roll')))
    db = lambda z: float(20 * np.log10(np.sqrt(np.mean(z ** 2)) + 1e-9)) if len(z) else -120.0
    def onset(t, kind):
        """(ms from the word to the accent, dB the accent rises above the half second before it)."""
        src = X['piano'] if kind == 'lift' and 'piano' in X else acc      # a harp run leads into a lift; the piano plays only its arrival, so the arrival is measured there
        i = int(t * sr); c = int(.5 * sr); w = np.abs(src[max(0, i - c): i + c]); k = int(.004 * sr); e = np.convolve(w, np.ones(k) / k, 'same')
        if len(e) < 2 * c or e.max() < 1e-5: return None, -99.0
        lo = c - int(.1 * sr); pk = lo + int(np.argmax(e[lo: c + int(.15 * sr)])); j = pk      # a run of notes leads into a lift: only its arrival counts
        while j > lo and e[j] > .1 * e[pk]: j -= 1
        off = (j - c) / sr * 1000
        return off, db(acc[i - int(.02 * sr): i + int(.15 * sr)]) - db(acc[i - int(.5 * sr): i - int(.12 * sr)])
    allhits = [(b, h) for b in sc['beats'] for h in b['hits']]; hits = [(b, h) for b, h in allhits if h['kind'] in ('sting', 'drop', 'land', 'lift')]; R = []
    def landing(shift=0.0): return [onset(h['t'] + shift, h['kind']) for b, h in hits if h['kind'] in ('sting', 'drop', 'land', 'lift')]
    good = lambda o: all(x is not None and abs(x) <= 45 and r >= 3 for x, r in o)
    o = landing(); o2 = landing(.5)
    R.append(('measure proves itself: accents', not good(o2), 'fails when every turning point is moved 0.5 s' if not good(o2) else 'PASSED on moved turning points', 'must fail'))
    R.append(('accents land on their words', bool(o) and good(o), '; '.join(f"{h['kind']} {x:+.0f} ms, +{r:.0f} dB" if x is not None else f"{h['kind']} missing" for (b, h), (x, r) in zip(hits, o)), 'each within 45 ms of its word and at least 3 dB above what came before'))
    for b, h in allhits:
        if h['kind'] == 'drop':
            z = sus[int((h['t'] + .5) * sr): int((b['end'] - .9) * sr)]; before = sus[int((h['t'] - 2) * sr): int(h['t'] * sr)]
            R.append((f"held notes stop at the drop ('{h['quote']}')", db(z) < -70 and db(before) > -65, f'{db(before):.0f} dB before, {db(z):.0f} dB after', 'playing before, silent after'))
    W = [(a, z) for b in tl['beats'] for a, z, _ in b['words']]; on = [n[0] for k, p in sc['parts'].items() if k.startswith('theme_') for n in p['notes']]; first = {}
    for k, p in sc['parts'].items():
        if k.startswith('theme_'):
            for n in p['notes']: first.setdefault(round(min(c['t'] for c in sc['cues'] if c['what'].startswith('theme') and c['t'] <= n[0] + .2 and True) if any(c['what'].startswith('theme') and c['t'] <= n[0] + .2 for c in sc['cues']) else n[0], 1), n[0])
    starts = [c['t'] for c in sc['cues'] if c['what'].startswith('theme')]; inb = [not any(a + .05 < t < z - .05 for a, z in W) for t in starts]
    R.append(('themes enter in a breath, not on a word', np.mean(inb) >= .7 if starts else True, f'{sum(inb)} of {len(starts)} entries', 'at least 7 in 10'))
    P = json.load(open(os.path.join(os.path.dirname(scene.rstrip('/')), 'dir', 'probe.json'))) if os.path.exists(os.path.join(os.path.dirname(scene.rstrip('/')), 'dir', 'probe.json')) else {}
    bad = [k for k, p in sc['parts'].items() if P.get(p['desk'], {}).get('range') and p['desk'] not in ('timpani', 'bass_drum') and any(not P[p['desk']]['range'][0] <= n[2] <= P[p['desk']]['range'][1] for n in p['notes'])]
    R.append(('every desk plays only notes its instrument has', not bad, bad or 'all', 'none out of range'))
    emo = [(b['id'], b['mode'], b['bpm']) for b in sc['beats']]; R.append(('the feeling changes the music', len({(m, round(t)) for _, m, t in emo}) >= min(3, len(emo)), '; '.join(f'{i}: {m} {t:.0f} bpm' for i, m, t in emo), 'mode or tempo differs between beats'))
    txt = '\n'.join(f"{'PASS' if ok else 'FAIL'}  {n:52s} {g}   (want {w})" for n, ok, g, w in R); print(txt); open(os.path.join(scene, 'director-gate.txt'), 'w').write(txt + '\n'); return all(ok for _, ok, _, _ in R)
if __name__ == '__main__': sys.exit(0 if run(sys.argv[1]) else 1)
