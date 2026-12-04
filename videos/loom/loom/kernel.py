"""The loop. Render, measure, let every agent look and propose, repeat until nobody has anything left to change.

  python3 -m loom.kernel SESSION_DIR prepare                      # only the agents that need no sound yet (picture retimes, spotting, placement)
  python3 -m loom.kernel SESSION_DIR settle [--from 0 --to 90]    # run the agents until the mix settles
  python3 -m loom.kernel SESSION_DIR render                       # write stems + master wav from the session as it is
  python3 -m loom.kernel SESSION_DIR pin PATH VALUE [note]        # fix a value by hand; agents adapt around it
  python3 -m loom.kernel SESSION_DIR why PATH                     # who set this value, and why
"""
import sys, os, json, time
import numpy as np, soundfile as sf
from .core import Session
from .field import Field
from .render import render
from . import agents as A, dsp

def settle(s, t0=0.0, t1=None, max_rounds=8, log=print):
    f = Field(s); s.round = 0
    for _ in range(4):  # agents that only need the document go first, until they are quiet
        f = Field(s); n = sum(_run(a, s, f) for a in A.ALL if a.needs == 'doc')
        if not n: break
    hist = []
    for r in range(1, max_rounds + 1):
        s.round = r; t = time.time(); stems, info = render(s, t0, t1); f = Field(s, stems, info)
        ch = {a.name: _run(a, s, f) for a in A.ALL}; ch = {k: v for k, v in ch.items() if v}
        hist.append({'round': r, 'changed': ch, 'lufs': round(dsp.lufs(stems['master']), 2), 'sec': round(time.time() - t, 1)}); log(json.dumps(hist[-1]), flush=True)
        if not ch: break
    if hist: s.doc['settle'] = {'rounds': hist, 'settled': not hist[-1]['changed'], 'window': [t0, t1 or s.doc['duration']]}
    return hist

NEEDS_VOICE = ('voice_', 'duck', 'carve', 'music_peaks', 'music_level', 'space')
def _run(a, s, f):
    if s.doc.get('no_voice') and a.name.startswith(NEEDS_VOICE): return 0      # a film with no words: nothing to protect, the music is the lead
    before = len(s.doc['journal']); a.run(s, f); return len(s.doc['journal']) - before

def write(s, out=None, t0=0.0, t1=None):
    out = out or os.path.join(s.dir, 'out'); os.makedirs(out, exist_ok=True); stems, info = render(s, t0, t1)
    for k, x in stems.items(): sf.write(os.path.join(out, k + '.wav'), x, dsp.SR, subtype='PCM_24' if k == 'master' else 'PCM_16')
    return stems, info

def main():
    a = sys.argv; s = Session.load(os.path.join(a[1], 'session.json')); cmd = a[2]
    opt = lambda k, d=None: float(a[a.index(k) + 1]) if k in a else d
    if cmd == 'prepare': settle(s, max_rounds=0); s.save(); print('document agents done; picture retimes:', len(s.doc['picture'].get('retime') or {}), 'underlines:', len(s.doc['picture'].get('points') or []))
    elif cmd == 'settle': settle(s, opt('--from', 0.0), opt('--to')); s.doc['refused'] = s.refused; s.save(); print('refused (outside lane):', len(s.refused))
    elif cmd == 'render': write(s, t0=opt('--from', 0.0), t1=opt('--to'))
    elif cmd == 'pin':
        v = a[4]
        try: v = json.loads(v)
        except Exception: pass
        s.pin(a[3], v, note=' '.join(a[5:])); s.save(); print('pinned', a[3], '=', v)
    elif cmd == 'why':
        for j in s.why(a[3]): print(f"round {j['round']:>2}  {j['agent']:<16} {j['old']} -> {j['new']}   {j['why']}")

if __name__ == '__main__': main()
