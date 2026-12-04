"""Bring a studio episode onto the loom: voice takes, word timings, the picture's description of itself, the music
as separate layers, and the earlier spotting. It makes no mixing decision. Every fader starts at zero."""
import json, os, sys, shutil, subprocess
import numpy as np, soundfile as sf
from .core import Session
from . import sources, dsp

def warp(timing):
    """The scene was authored against one set of word times (words_before). The audio's true word times may differ.
    This is the map from authored time to true time: every word the two share is a fixed point, beat edges too."""
    import difflib; nrm = lambda w: ''.join(ch for ch in w[0].lower() if ch.isalnum()); xs, ys, t = [0.0], [0.0], 0.0
    for b in timing:
        old = b.get('words_before'); new = b['words']
        if old:
            for blk in difflib.SequenceMatcher(None, [nrm(w) for w in old], [nrm(w) for w in new], autojunk=False).get_matching_blocks():
                for k in range(blk.size):
                    o, n = old[blk.a + k], new[blk.b + k]
                    for x, y in ((t + o[1], t + n[1]), (t + o[1] + o[2], t + n[1] + n[2])):
                        if x > xs[-1] + 0.02 and y > ys[-1] + 0.02 and x < t + b['dur'] - 0.02 and y < t + b['dur'] - 0.02: xs.append(round(x, 3)); ys.append(round(y, 3))
        t += b['dur']; xs.append(round(t, 3)); ys.append(round(t, 3))
    return {'x': xs, 'y': ys}

def ingest(ep, out, studio=None):
    os.makedirs(out, exist_ok=True); rd = lambda f, dflt=None: json.load(open(os.path.join(ep, f))) if os.path.exists(os.path.join(ep, f)) else dflt
    timing = rd('timing.json'); script = rd('script.json'); G = rd('genome.json'); an = {b['id']: b for b in (rd('score/analysis.json') or {}).get('beats', [])}
    os.makedirs(os.path.join(out, 'voice'), exist_ok=True); os.makedirs(os.path.join(out, 'music'), exist_ok=True)
    clips, words, beats, t = {}, [], [], 0.0; S = {b['id']: b for b in script['beats']}
    for i, b in enumerate(timing):
        f = os.path.basename(b['audio']); src = os.path.join(ep, 'voice', f)
        if not os.path.exists(os.path.join(out, 'voice', f)): shutil.copy(src, os.path.join(out, 'voice', f))
        clips['vo-%02d' % i] = {'bus': 'dialogue', 'src': 'voice/' + f, 'at': round(t, 3), 'beat': b['id'], 'reason': 'narration, beat ' + b['id']}
        for w, a, d in b['words']: words.append([round(t + a, 3), round(t + a + d, 3), w, b['id']])
        a = an.get(b['id'], {}); beats.append({'id': b['id'], 'start': round(t, 3), 'dur': b['dur'], 'chapter': S.get(b['id'], {}).get('chapter'), 'role': a.get('role'), 'tension': a.get('tension'), 'music': a.get('music', 'full')})
        t += b['dur']
    total = round(t, 3)
    st = {b['id']: b['start'] for b in beats}
    secs = [dict(s, t=float(st.get(s.get('beat'), s.get('t', 0)))) for s in G['music'].get('sections', [])]
    layers, bars = sources.music_layers(G, total, secs)
    for L, o in layers.items():
        sf.write(os.path.join(out, 'music', L + '.wav'), o['audio'], dsp.SR, subtype='PCM_16')
        clips['mx-' + L] = {'bus': 'music', 'src': 'music/%s.wav' % L, 'at': 0.0, 'instrument': o['instrument'], 'weight': o['weight'], 'reason': 'music layer: ' + o['instrument']}
    os.makedirs(os.path.join(out, 'picture-src'), exist_ok=True)
    for fn in ('scene.js', 'look.json', 'camera.json'):
        if os.path.exists(os.path.join(ep, fn)): shutil.copy(os.path.join(ep, fn), os.path.join(out, 'picture-src', fn))
    json.dump([dict(id=b['id'], dur=b['dur'], words=b.get('words_before') or b['words']) for b in timing], open(os.path.join(out, 'picture-src', 'timing.json'), 'w'))
    json.dump(warp(timing), open(os.path.join(out, 'picture-src', 'warp.json'), 'w'))
    cues = (rd('score/score.json') or {}).get('cues', []); NUM = {'zero': '0', 'one': '1', 'two': '2', 'three': '3', 'four': '4', 'five': '5', 'six': '6', 'seven': '7', 'eight': '8', 'nine': '9', 'ten': '10'}; nrm = lambda w: NUM.get(''.join(ch for ch in w.lower() if ch.isalnum()), ''.join(ch for ch in w.lower() if ch.isalnum())); TB = {b['id']: b for b in timing}
    def occ(c):   # which occurrence of the word inside its beat the old spotting meant (its clock time may be stale)
        b = TB.get(c['beat']); old = b.get('words_before') or b['words']; m = [w for w in old if nrm(w[0]) == nrm(c['word'])]
        return 0 if not m else min(range(len(m)), key=lambda i: abs(st[c['beat']] + m[i][1] + m[i][2] - c['t']))
    doc = {'version': 1, 'episode': os.path.basename(os.path.abspath(ep)), 'sr': dsp.SR, 'duration': total,
           'targets': {'master_lufs': -16.0, 'true_peak_db': -1.0, 'voice_lufs': -18.5, 'music_under_voice': 17.0, 'music_in_gaps': 11.0, 'speech_band_clear': 25.0,
                       'note_under_voice': 16.0, 'pen_under_voice': 34.0, 'room_under_voice': 26.0},
           'music': {'key': G['music']['key'], 'mode': G['music']['mode'], 'bars': bars, 'texture': G.get('sfx', {}).get('texture', 'pencil'), 'timbre': G.get('sfx', {}).get('note_timbre', 'felt'),
                     'relative_from': next((s['t'] for s in secs if s.get('relative')), None)},
           'beats': beats, 'words': words, 'spots': [{'beat': c['beat'], 'word': c['word'], 'occ': occ(c), 'kind': c['sound'], 'why': c['why'], 'tension': c.get('tension', .5)} for c in cues],
           'buses': {'dialogue': {}, 'music': {}, 'fx': {}, 'bed': {}, 'room': {}, 'master': {}}, 'clips': clips, 'lanes': {}, 'pins': {}, 'journal': [], 'picture': {'file': 'picture.json'}}
    s = Session(doc, os.path.join(out, 'session.json')); s.save(); return s

if __name__ == '__main__':
    s = ingest(sys.argv[1], sys.argv[2]); print('session', s.path, 'clips', len(s.doc['clips']), 'words', len(s.doc['words']), 'duration', s.doc['duration'])
