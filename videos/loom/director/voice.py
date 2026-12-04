"""Voice department. The director's note for a beat becomes the scene the performer plays; each line hears the one before it;
every line is recorded more than once and the ear keeps the take that says the right words with the least sameness.

  python3 -m director.voice plan  READING_DIR OUT_DIR chapter     -> jobs for each casting option
  python3 -m director.voice judge READING_DIR OUT_DIR             -> takes.json: words kept, measures, pick per option"""
import sys, os, json, re, pickle, io, difflib, numpy as np, soundfile as sf
from .read import norm
from . import ear
ROOM = "Audio is recorded in a small quiet room with a close microphone. A man is talking to one friend at a whiteboard. He has no script; he is working it out as he speaks, and he likes this friend."
VOICE = "SPEAKER0: masculine; low, warm baritone; relaxed American accent; unhurried and a little husky; sounds like a person talking, never an announcer."
PACE = {'slow': 'He takes his time.', 'easy': 'He is in no hurry.', 'brisk': 'He moves along quickly.'}
def scene(o, described=False):
    v = o['voice']; s = f"{ROOM} {v.get('note', '')} Right now he feels {o['emotion']}" + (f", turning to {o['toward']}" if o['toward'] != o['emotion'] else '') + f". {PACE.get(v.get('pace'), '')}"
    return s + ('\n' + VOICE if described else '')
def say(t): return re.sub(r'\s+', ' ', t.replace('C++', 'C plus plus')).strip()
def chunks(t, n=28):
    """Orpheus is steadier on short stretches: split at sentence ends, about n words each."""
    out = []; cur = ''
    for s in re.findall(r'[^.!?]+(?:\.\.\.|[.!?]+)?\s*', t):
        if cur and len((cur + s).split()) > n: out.append(cur.strip()); cur = s
        else: cur += s
    if cur.strip(): out.append(cur.strip())
    return out
def plan(rd, out, ch, ref_wav, ref_text):
    R = [o for o in json.load(open(os.path.join(rd, 'reading.json'))).values() if o['chapter'] == ch]; os.makedirs(out, exist_ok=True)
    ref = [[ref_text, open(ref_wav, 'rb').read()]]; H = {}; meta = {}
    def chain(name, described, text, seed, temp):
        H[name] = [{'text': say(text(o)), 'scene': scene(o, described), 'ref': [] if described else ref, 'chain': True, 'seed': seed + i, 'temperature': temp} for i, o in enumerate(R)]
        meta[name] = {'engine': 'higgs', 'voice': 'described' if described else 'en_man', 'words': 'spoken' if text is sp else 'script', 'seed': seed, 'temperature': temp}
    sp = lambda o: o['voice'].get('spoken') or o['text']; orig = lambda o: o['text']
    for k, (seed, temp) in enumerate([(11, .8), (23, .8), (37, 1.0)]):
        chain(f'directed-{k + 1}', False, sp, seed, temp); chain(f'newvoice-{k + 1}', True, sp, seed, temp)
    chain('directed-scriptwords', False, orig, 11, .8)
    O = []; okeys = []
    for vname in ['leo', 'dan', 'zac']:
        meta[f'orpheus-{vname}'] = {'engine': 'orpheus', 'voice': vname, 'words': 'spoken'}
        for i, o in enumerate(R):
            for c, t in enumerate(chunks(say(sp(o)).replace('...', ','))): O.append({'text': t, 'voice': vname, 'seed': 5 + i, 'temperature': .6}); okeys.append((f'orpheus-{vname}', o['id'], c))
    pickle.dump(list(H.values()), open(os.path.join(out, 'higgs.jobs'), 'wb')); pickle.dump(O, open(os.path.join(out, 'orpheus.jobs'), 'wb'))
    json.dump({'beats': [o['id'] for o in R], 'higgs': list(H), 'orpheus': okeys, 'meta': meta, 'texts': {n: [j['text'] for j in H[n]] for n in H}}, open(os.path.join(out, 'plan.json'), 'w'), indent=1)
    print(len(H), 'higgs chains', sum(len(v) for v in H.values()), 'takes;', len(O), 'orpheus pieces')
def unpack(out):
    P = json.load(open(os.path.join(out, 'plan.json'))); os.makedirs(os.path.join(out, 'takes'), exist_ok=True); T = {}
    f = os.path.join(out, 'higgs.out')
    if os.path.exists(f):
        for name, ws in zip(P['higgs'], pickle.load(open(f, 'rb'))):
            for b, w in zip(P['beats'], ws): p = os.path.join(out, 'takes', f'{name}__{b}.wav'); open(p, 'wb').write(w); T[(name, b)] = p
    f = os.path.join(out, 'orpheus.out')
    if os.path.exists(f):
        parts = {}
        for (name, b, c), w in zip(P['orpheus'], pickle.load(open(f, 'rb'))): parts.setdefault((name, b), []).append(w)
        for (name, b), ws in parts.items():
            if any(w is None for w in ws): print('orpheus failed', name, b); continue
            ys = []
            for w in ws:
                y, sr = sf.read(io.BytesIO(w)); idx = np.where(np.abs(y) > 0.01 * np.abs(y).max())[0]; y = y[max(0, idx[0] - 480): idx[-1] + 1920]
                ys += [y, np.zeros(int(.38 * sr))]
            p = os.path.join(out, 'takes', f'{name}__{b}.wav'); sf.write(p, np.concatenate(ys[:-1]), sr); T[(name, b)] = p
    return P, T
def judge(rd, out):
    import librosa
    from faster_whisper import WhisperModel
    R = json.load(open(os.path.join(rd, 'reading.json'))); P, T = unpack(out); wm = WhisperModel('small.en', device='cpu', compute_type='int8'); res = {}
    for (name, b), p in sorted(T.items()):
        y, sr = librosa.load(p, sr=16000); segs, _ = wm.transcribe(y, word_timestamps=True, vad_filter=True)
        W = [[w.word.strip(), w.start, w.end - w.start] for s in segs for w in s.words]
        want = norm(say(R[b]['text'] if P['meta'][name]['words'] == 'script' else (R[b]['voice'].get('spoken') or R[b]['text'])).replace('...', ' ')); got = norm(' '.join(w[0] for w in W))
        fid = difflib.SequenceMatcher(None, numnorm(want), numnorm(got)).ratio(); m = ear.measure(y, sr, W) if len(W) > 3 else None
        res.setdefault(name, {})[b] = {'file': p, 'dur': len(y) / sr, 'words_kept': round(fid, 3), 'heard': ' '.join(w[0] for w in W), 'm': m, 'variety': round(ear.variety(m), 2) if m else None}
        print(f"{name:22s} {b:20s} {len(y) / sr:5.1f}s kept {fid:.2f} " + (f"f0 {m['f0_hz']:.0f} rate {m['rate_wps']:.1f} pauses/10s {m['pauses_per_10s']:.1f} same-fall {m['same_fall']:.2f} variety {ear.variety(m):.2f}" if m else 'no measure'), flush=True)
    json.dump({'meta': P['meta'], 'takes': res}, open(os.path.join(out, 'takes.json'), 'w'), indent=1)
N = {'zero': '0', 'one': '1', 'two': '2', 'three': '3', 'four': '4', 'five': '5', 'six': '6', 'seven': '7', 'eight': '8', 'nine': '9', 'ten': '10', 'c++': 'c plus plus'}
def numnorm(ws): return [N.get(w, w) for w in ws]
if __name__ == '__main__':
    if sys.argv[1] == 'plan': plan(sys.argv[2], sys.argv[3], sys.argv[4], '/mnt/project-files/videos/studio/voices/en_man.wav', open('/mnt/project-files/videos/studio/voices/en_man.txt').read().strip())
    else: judge(sys.argv[2], sys.argv[3])
