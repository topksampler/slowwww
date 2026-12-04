"""The mix sheet: the whole session as something a person can read, question and correct.
Every line carries the path to pin if you want it different."""
import json, os, sys
from .core import Session
from . import agents as A
def ts(t): return '%d:%05.2f' % (t // 60, t % 60)

def sheet(s):
    d = s.doc; o = ['# Mix sheet: ' + d.get('episode', ''), '', f"Length {ts(d['duration'])}. Targets: " + ', '.join(f'{k} {v}' for k, v in d['targets'].items()), '']
    o += ['## Buses', '']
    for b, v in d['buses'].items():
        o.append(f'- **{b}**: ' + '; '.join(f'{k} = {json.dumps(x) if isinstance(x, (dict, list)) else x}' for k, x in v.items()))
    o += ['', '## Notes (pitched cues)', '', '| time | what | level dB | pan | in a breath | state | path |', '|---|---|---|---|---|---|---|']
    for cid, c in sorted(s.clips('nt-'), key=lambda kv: kv[1]['at']):
        o.append(f"| {ts(c['at'] + c.get('nudge', 0))} | {c['reason']} | {c.get('gain_db', 0):.1f} | {c.get('pan', 0):+.2f} | {'yes' if c.get('in_gap') else 'no'} | {'muted' if c.get('mute') else 'plays'} | clips/{cid} |")
    o += ['', '## Music layers', '', '| layer | level dB | pan | room send | path |', '|---|---|---|---|---|']
    for cid, c in s.clips('mx-'): o.append(f"| {c.get('instrument')} | {c.get('gain_db', 0):.1f} | {c.get('pan', 0):+.2f} | {c.get('send_db')} | clips/{cid} |")
    o += ['', '## Voice takes', '', '| time | beat | level dB | path |', '|---|---|---|---|']
    for cid, c in s.clips('vo-'): o.append(f"| {ts(c['at'])} | {c['beat']} | {c.get('gain_db', 0):+.1f} | clips/{cid} |")
    pn = list(s.clips('pn-')); o += ['', f"## Pen strokes: {len(pn)} clips, {sum(1 for _, c in pn if c.get('mute'))} thinned out (each is clips/pn-NNNN, listed in session.json)", '']
    o += ['## Pins (set by a person, no agent may change them)', ''] + ([f"- {p} = {v['value']} ({v['by']}, {v['at']}) {v['note']}" for p, v in d['pins'].items()] or ['- none']) + ['']
    o += ['## Agents', ''] + [f"- **{a.name}** owns {', '.join(a.owns)}. {a.about}" for a in A.ALL]
    return '\n'.join(o)

if __name__ == '__main__':
    s = Session.load(os.path.join(sys.argv[1], 'session.json')); open(os.path.join(sys.argv[1], 'mix-sheet.md'), 'w').write(sheet(s)); print('wrote mix-sheet.md')
