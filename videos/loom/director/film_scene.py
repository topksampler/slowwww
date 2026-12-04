"""A film scene, scored. The picture department has measured the shots, the director has read them; here the composer writes, the desks record,
and the console gets a session with the film's own dialogue (if any) under the new score.
  python3 -m director.film_scene FILM_DIR SF2 PROBE.json"""
import sys, os, json, shutil
from . import compose as C, orchestra as O
LOW = ('basses', 'basses_pizz', 'cellos', 'cellos_pizz', 'bassoon', 'tuba', 'timpani', 'bass_drum', 'piano', 'solo_cello', 'trombones', 'horns', 'horn')
def build(d, sf2, probef):
    R = json.load(open(os.path.join(d, 'reading.json'))); arc = json.load(open(os.path.join(d, 'arc.json'))); tl = json.load(open(os.path.join(d, 'timeline.json'))); probe = json.load(open(probef))
    scene = os.path.join(d, 'session'); os.makedirs(os.path.join(scene, 'voice'), exist_ok=True)
    sc = C.compose(arc, R, tl, probe); stems = O.render(sc['parts'], tl['duration'], sf2, os.path.join(scene, 'music'), probe); clips = {}; words = []
    talk = os.path.exists(os.path.join(d, 'dialogue.wav'))
    if talk:
        shutil.copy(os.path.join(d, 'dialogue.wav'), os.path.join(scene, 'voice', 'dialogue.wav'))
        clips['vo-00'] = {'bus': 'dialogue', 'src': 'voice/dialogue.wav', 'at': 0.0, 'beat': tl['beats'][0]['id'], 'reason': "the film's own dialogue, separated from its original music"}
        words = [[a, z, w, b['id']] for b in tl['beats'] for a, z, w in b['words']]
    for name in stems:
        p = sc['parts'][name]; pre, lo, hi, fam, pan, depth = O.DESKS[p['desk']]
        clips['mx-' + name] = {'bus': 'music', 'src': f'music/{name}.wav', 'at': 0.0, 'desk': p['desk'], 'instrument': p['desk'], 'weight': 1.0, 'seat': {'pan': pan, 'depth': depth, 'family': fam, 'low': p['desk'] in LOW},
                               'reason': f"orchestra, {p['desk'].replace('_', ' ')}: {len(p['notes'])} notes"}
    doc = {'version': 1, 'episode': os.path.basename(d.rstrip('/')), 'sr': 48000, 'duration': tl['duration'], 'sound_only': True, 'film': True, 'no_voice': not talk,
           'targets': {'master_lufs': -16.0, 'true_peak_db': -1.0, 'voice_lufs': -18.5, 'music_under_voice': 13.0, 'music_in_gaps': 7.5, 'music_even_ratio': 1.5, 'speech_band_clear': 22.0, 'note_under_voice': 16.0, 'pen_under_voice': 34.0, 'room_under_voice': 26.0},
           'music': {'key': 'D', 'mode': 'major', 'bars': [], 'texture': 'pencil', 'timbre': 'felt', 'quiet': sc['quiet']},
           'beats': [{'id': b['id'], 'start': b['start'], 'dur': round(b['end'] - b['start'], 3), 'chapter': R[b['id']]['chapter'], 'music': 'full'} for b in tl['beats']], 'words': words, 'spots': [],
           'buses': {'dialogue': {}, 'music': {}, 'fx': {}, 'bed': {}, 'room': {}, 'hall': {}, 'master': {}}, 'clips': clips, 'lanes': {}, 'pins': {}, 'journal': [], 'picture': {'file': 'picture.json'}}
    json.dump(doc, open(os.path.join(scene, 'session.json'), 'w'), indent=1); json.dump(sc, open(os.path.join(scene, 'score.json'), 'w')); json.dump(tl, open(os.path.join(scene, 'timeline.json'), 'w'), indent=1)
    mm = lambda t: f'{int(t // 60)}:{t % 60:04.1f}'
    with open(os.path.join(scene, 'cue-sheet.md'), 'w') as f:
        f.write(f"# Cue sheet\n\n{arc['logline']}\n\n| time | what | why |\n|---|---|---|\n")
        for c in sc['cues']: f.write(f"| {mm(c['t'])} | {c['what']} | {c['why']} |\n")
    print(len(sc['cues']), 'cues;', len(stems), 'desks:', ' '.join(sorted(stems)))
if __name__ == '__main__': build(*sys.argv[1:4])
