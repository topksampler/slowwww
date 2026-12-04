"""One scene, end to end: pick the takes, lay the voice out, let the composer write to it, record the orchestra, hand it all to the console.

  python3 -m director.scene READING_DIR CAST_DIR OPTION SCENE_DIR SF2      (OPTION = a casting name from takes.json, e.g. directed)
Every pause between beats is the director's: after a drop the silence is left to sit."""
import sys, os, json, shutil, numpy as np, soundfile as sf
from . import compose as C, orchestra as O
from .ear import variety
REST = {'drop': 2.2, 'reveal': 1.3, 'payoff': 1.3, 'question': 1.2}
def pick(takes, option, beats):
    """Best take per beat among the chains of one casting: right words first, then the least sameness, and it must still be the same voice."""
    chains = [k for k in takes if k == option or (k.rsplit('-', 1)[0] == option and k.rsplit('-', 1)[1].isdigit())]; out = {}
    f0 = np.median([takes[c][b]['m']['f0_hz'] for c in chains for b in beats if takes[c].get(b, {}).get('m')])
    for b in beats:
        ok = [(c, takes[c][b]) for c in chains if b in takes[c] and takes[c][b]['m'] and takes[c][b]['words_kept'] >= .92 and abs(takes[c][b]['m']['f0_hz'] / f0 - 1) < .07]
        if not ok: ok = [(c, takes[c][b]) for c in chains if b in takes[c] and takes[c][b]['m']]
        out[b] = max(ok, key=lambda ct: ct[1]['variety'])
    return out
def lay(reading, chosen, beats, scene):
    """Voice files and true word times on one clock."""
    import librosa
    from faster_whisper import WhisperModel
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from loom.align import snap_onsets
    wm = WhisperModel('small.en', device='cpu', compute_type='int8'); os.makedirs(os.path.join(scene, 'voice'), exist_ok=True); t = 0.6; tl = []; clips = {}
    for i, b in enumerate(beats):
        y, sr = librosa.load(chosen[b][1]['file'], sr=48000); idx = np.where(np.abs(y) > .01 * np.abs(y).max())[0]; y = y[max(0, idx[0] - 1440): idx[-1] + 7200]
        f = f'{i:02d}-{b}.wav'; sf.write(os.path.join(scene, 'voice', f), y, 48000, subtype='PCM_24')
        segs, _ = wm.transcribe(librosa.resample(y, orig_sr=48000, target_sr=16000), word_timestamps=True, vad_filter=False, condition_on_previous_text=False)
        ws = [[w.word.strip(), round(float(w.start), 3), round(float(w.end - w.start), 3)] for s in segs for w in s.words]; snap_onsets(y, ws)
        o = reading[b]; rest = max([REST.get(h['kind'], 0) for h in o['hits']] + [REST.get(o['function'], 0.9)])
        dur = len(y) / 48000 + rest
        tl.append({'id': b, 'start': round(t, 3), 'end': round(t + dur, 3), 'file': 'voice/' + f, 'take': chosen[b][0], 'words': [[round(t + a, 3), round(t + a + d, 3), w] for w, a, d in ws]}); t += dur
    return {'duration': round(t + 2.5, 3), 'beats': tl}
def hits_to_words(reading, tl):
    """The reading counted words in the script; the take has its own. Find each quote in what was actually said."""
    from .read import norm
    for b in tl['beats']:
        said = [''.join(norm(w[2])) for w in b['words']]
        for h in reading[b['id']]['hits'] + reading[b['id']].get('effects', []):
            q = norm(h['quote']); best = None
            for i in range(len(said)):
                k = sum(1 for j, w in enumerate(q) if i + j < len(said) and (said[i + j] == w or said[i + j].startswith(w[:4])))
                if best is None or k > best[0]: best = (k, i)
            h['word'] = min(best[1] + len(q) - 1, len(said) - 1); h['found'] = best[0] / len(q)
def build(rd, cast, option, scene, sf2):
    R = json.load(open(os.path.join(rd, 'reading.json'))); arc = json.load(open(os.path.join(rd, 'arc.json'))); T = json.load(open(os.path.join(cast, 'takes.json'))); probe = json.load(open(os.path.join(rd, 'probe.json')))
    beats = json.load(open(os.path.join(cast, 'plan.json')))['beats']; os.makedirs(scene, exist_ok=True)
    chosen = pick(T['takes'], option, beats); tl = lay(R, chosen, beats, scene); hits_to_words(R, tl)
    sc = C.compose(arc, R, tl, probe); stems = O.render(sc['parts'], tl['duration'], sf2, os.path.join(scene, 'music'), probe)
    clips = {}; words = []; sb = []
    for i, b in enumerate(tl['beats']):
        clips['vo-%02d' % i] = {'bus': 'dialogue', 'src': b['file'], 'at': b['start'], 'beat': b['id'], 'reason': f"narration, beat {b['id']}, take {b['take']}"}
        words += [[a, z, w, b['id']] for a, z, w in b['words']]; sb.append({'id': b['id'], 'start': b['start'], 'dur': round(b['end'] - b['start'], 3), 'chapter': R[b['id']]['chapter'], 'music': 'full'})
    for name in stems:
        p = sc['parts'][name]; pre, lo, hi, fam, pan, depth = O.DESKS[p['desk']]; why = '; '.join(sorted({c['what'] for c in sc['cues'] if p['desk'].replace('_', ' ') in c['what']}))[:160]
        clips['mx-' + name] = {'bus': 'music', 'src': f'music/{name}.wav', 'at': 0.0, 'desk': p['desk'], 'instrument': p['desk'], 'weight': 1.0,
                               'seat': {'pan': pan, 'depth': depth, 'family': fam, 'low': p['desk'] in ('basses', 'basses_pizz', 'cellos', 'cellos_pizz', 'bassoon', 'tuba', 'timpani', 'bass_drum', 'piano', 'solo_cello', 'trombones', 'horns', 'horn')},
                               'reason': f"orchestra, {p['desk'].replace('_', ' ')}: {len(p['notes'])} notes" + (f' ({why})' if why else '')}
    doc = {'version': 1, 'episode': os.path.basename(scene), 'sr': 48000, 'duration': tl['duration'],
           'targets': {'master_lufs': -16.0, 'true_peak_db': -1.0, 'voice_lufs': -18.5, 'music_under_voice': 16.0, 'music_in_gaps': 9.0, 'speech_band_clear': 25.0, 'note_under_voice': 16.0, 'pen_under_voice': 34.0, 'room_under_voice': 26.0},
           'music': {'key': 'D', 'mode': 'major', 'bars': [], 'texture': 'pencil', 'timbre': 'felt', 'quiet': sc['quiet']}, 'beats': sb, 'words': words, 'spots': [],
           'buses': {'dialogue': {}, 'music': {}, 'fx': {}, 'bed': {}, 'room': {}, 'hall': {}, 'master': {}}, 'clips': clips, 'lanes': {}, 'pins': {}, 'journal': [], 'picture': {'file': 'picture.json'}}
    json.dump(doc, open(os.path.join(scene, 'session.json'), 'w'), indent=1); json.dump(sc, open(os.path.join(scene, 'score.json'), 'w')); json.dump(tl, open(os.path.join(scene, 'timeline.json'), 'w'), indent=1)
    mm = lambda t: f'{int(t // 60)}:{t % 60:04.1f}'
    with open(os.path.join(scene, 'cue-sheet.md'), 'w') as f:
        f.write(f"# Cue sheet\n\n{arc['logline']}\n\n| time | what | why |\n|---|---|---|\n")
        for c in sc['cues']: f.write(f"| {mm(c['t'])} | {c['what']} | {c['why']} |\n")
    for c in sc['cues']: print(f"{mm(c['t']):>7} {c['what']:44s} {c['why'][:130]}")
    print('takes:', {b: chosen[b][0] for b in beats}); print('hits found:', [(h['quote'], round(h['found'], 2)) for b in tl['beats'] for h in R[b['id']]['hits']]); print('stems:', sorted(stems))
if __name__ == '__main__': build(*sys.argv[1:6])
