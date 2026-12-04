"""One phrase per feeling, played by 1, 2, 3, 5 and 8 instruments.

The melody never changes inside a feeling: version n simply adds the first n
roles, so a listener hears the same tune with a growing body around it.

  python -m feel.versions dump OUT.json
  python -m feel.versions render SF2 PROBE OUTDIR
"""
import json
import os
import sys

from director.orchestra import DESKS

SR = 48000
FEELINGS = ['light', 'warm', 'sad', 'tense']
COUNTS = [1, 2, 3, 5, 8]
ROLES = ['melody', 'bass', 'pad', 'pulse', 'double', 'counter', 'pad2', 'accent']

BPM = {'light': 112, 'warm': 66, 'sad': 56, 'tense': 96}
KEY = {'light': 62, 'warm': 57, 'sad': 62, 'tense': 64}
SCALES = {
    'light': [0, 2, 4, 5, 7, 9, 11],
    'warm': [0, 2, 4, 5, 7, 9, 11],
    'sad': [0, 2, 3, 5, 7, 8, 10],
    'tense': [0, 2, 3, 5, 7, 8, 10],
}
ROOTS = {'light': [0, 4, 3, 0], 'warm': [0, 3, 1, 0], 'sad': [0, 5, 3, 0], 'tense': [0, 0, 5, 4]}

# melody: four bars, each [beat, dur_beats, scale_degree]
PHRASES = {
    'light': [
        [[0, .5, 4], [.5, .5, 4], [1, .5, 5], [1.5, .5, 4], [2, 1, 2], [3, 1, 4]],
        [[0, .5, 4], [.5, .5, 4], [1, .5, 5], [1.5, .5, 4], [2, 1, 1], [3, 1, 4]],
        [[0, .5, 5], [.5, .5, 5], [1, .5, 7], [1.5, .5, 5], [2, 1, 4], [3, .5, 2], [3.5, .5, 1]],
        [[0, 1, 2], [1, 1, 1], [2, 2, 0]],
    ],
    'warm': [
        [[0, 2, 2], [2, 2, 4]],
        [[0, 3, 5], [3, 1, 4]],
        [[0, 2, 3], [2, 1, 2], [3, 1, 1]],
        [[0, 4, 2]],
    ],
    'sad': [
        [[0, 2, 4], [2, 1, 3], [3, 1, 2]],
        [[0, 3, 2], [3, 1, 0]],
        [[0, 2, 5], [2, 1, 4], [3, 1, 2]],
        [[0, 4, 0]],
    ],
    'tense': [
        [[0, .5, 0], [.5, .5, 1], [1, 1, 0], [2.5, .5, 0], [3, .5, 1], [3.5, .5, 2]],
        [[0, 1, 1], [1.5, .5, 0], [2, 2, 0]],
        [[0, .5, 2], [.5, .5, 3], [1, 1, 2], [2.5, .5, 2], [3, .5, 3], [3.5, .5, 4]],
        [[0, 1, 3], [1, 1, 2], [2, 2, 1]],
    ],
}

DESK_ROLES = {
    'light': ['clarinet', 'cellos_pizz', 'violas', 'harp', 'flute', 'bassoon', 'horns', 'glock'],
    'warm': ['solo_cello', 'basses', 'violas', 'harp', 'solo_violin', 'clarinet', 'horns', 'glock'],
    'sad': ['bassoon', 'basses', 'violas', 'piano', 'oboe', 'solo_cello', 'horns', 'timpani'],
    'tense': ['violas', 'basses', 'cellos', 'cellos_pizz', 'violins1', 'bassoon', 'horns', 'timpani'],
}

VELOCITY = {'melody': 78, 'bass': 64, 'pad': 46, 'pulse': 56, 'double': 66,
            'counter': 54, 'pad2': 40, 'accent': 60}


def _scale_pitch(feeling, degree):
    octave, index = divmod(int(degree), 7)
    return KEY[feeling] + 12 * octave + SCALES[feeling][index]


def _fit(pitch, low, high):
    """Move a pitch by whole octaves into [low, high]."""
    options = [pitch + 12 * k for k in range(-10, 11) if low <= pitch + 12 * k <= high]
    if options:
        return min(options, key=lambda p: abs(p - pitch))
    return min(max(pitch, low), high)


def _fit_chord(pitches, low, high):
    """Shift a close chord by whole octaves until it sits inside [low, high]."""
    best = None
    for k in range(-8, 9):
        shifted = [p + 12 * k for p in pitches]
        if all(low <= p <= high for p in shifted):
            center = (min(shifted) + max(shifted)) / 2
            score = (abs(center - (low + high) / 2), max(shifted) - min(shifted), abs(k))
            if best is None or score < best[0]:
                best = (score, shifted)
    if best is not None:
        return best[1]
    return [_fit(p, low, high) for p in pitches]


def _middle(pitch, low, high, target=60):
    options = [pitch + 12 * k for k in range(-10, 11) if low <= pitch + 12 * k <= high]
    if options:
        return min(options, key=lambda p: abs(p - target))
    return _fit(pitch, low, high)


def _swell(bar):
    points = []
    for b in range(4):
        start = b * bar
        points.append([start, .45])
        points.append([start + bar / 2, .75])
        points.append([start + bar, .45])
    return points


def _melody(feeling, beat):
    notes = []
    for bar_index, bar_notes in enumerate(PHRASES[feeling]):
        for beat_pos, dur_beats, degree in bar_notes:
            start = (bar_index * 4 + beat_pos) * beat
            notes.append([start, dur_beats * beat, _scale_pitch(feeling, degree), VELOCITY['melody']])
    return notes


def _double(melody, low, high):
    notes = []
    for start, dur, pitch, _ in melody:
        up = pitch + 12
        down = pitch - 12
        if low <= up <= high:
            p = up
        elif low <= down <= high:
            p = down
        else:
            p = _fit(up, low, high)
        notes.append([start, dur, p, VELOCITY['double']])
    return notes


def _first_in_bar(melody, b, bar):
    inside = [n for n in melody if b * bar - 1e-9 <= n[0] < (b + 1) * bar - 1e-9]
    return min(inside, key=lambda n: n[0]) if inside else None


def _accent(feeling, melody, beat, bar, low, high):
    notes = []
    roots = ROOTS[feeling]
    if feeling == 'light':
        for b in range(4):
            n = _first_in_bar(melody, b, bar)
            if n:
                notes.append([n[0], n[1], _fit(n[2], low, high), VELOCITY['accent']])
    elif feeling == 'warm':
        for b in (0, 2):
            n = _first_in_bar(melody, b, bar)
            if n:
                notes.append([n[0], n[1], _fit(n[2], low, high), VELOCITY['accent']])
    elif feeling == 'sad':
        for b in (0, 3):
            p = _fit(_scale_pitch(feeling, roots[b]), low, high)
            notes.append([b * bar, beat, p, VELOCITY['accent']])
    elif feeling == 'tense':
        for b in range(4):
            p = _fit(_scale_pitch(feeling, roots[b]), low, high)
            notes.append([b * bar, beat, p, VELOCITY['accent']])
    return notes


def _bass(feeling, beat, bar, low, high):
    notes = []
    for b, root in enumerate(ROOTS[feeling]):
        p = _fit(_scale_pitch(feeling, root), low, high)
        if feeling == 'light':
            for beat_pos in (0, 2):
                notes.append([b * bar + beat_pos * beat, .5 * beat, p, VELOCITY['bass']])
        else:
            notes.append([b * bar, bar, p, VELOCITY['bass']])
    return notes


def _pad(feeling, bar, low, high):
    notes = []
    for b, root in enumerate(ROOTS[feeling]):
        degrees = [root, root + 2, root + 4]
        voiced = _fit_chord([_scale_pitch(feeling, d) for d in degrees], 55, 72)
        for p in voiced:
            notes.append([b * bar, bar, _fit(p, low, high), VELOCITY['pad']])
    return notes


def _pulse(feeling, beat, bar, low, high):
    notes = []
    for b, root in enumerate(ROOTS[feeling]):
        triad = [_scale_pitch(feeling, root + i) for i in (0, 2, 4)]
        if feeling == 'light':
            for i in range(8):
                p = triad[i % 3] + 12 * (i // 3)
                notes.append([b * bar + i * beat / 2, beat / 2, _fit(p, low, high), VELOCITY['pulse']])
        elif feeling == 'warm':
            for i in range(4):
                p = triad[i % 3] + 12 * (i // 3)
                notes.append([b * bar + i * beat, beat, _fit(p, low, high), VELOCITY['pulse']])
        elif feeling == 'sad':
            p = _fit(triad[0], low, high)
            for beat_pos in (0, 2):
                notes.append([b * bar + beat_pos * beat, beat, p, VELOCITY['pulse']])
        elif feeling == 'tense':
            p = _fit(triad[0], low, high)
            for i in range(8):
                notes.append([b * bar + i * beat / 2, beat / 2, p, VELOCITY['pulse']])
    return notes


def _counter(feeling, beat, bar, low, high):
    notes = []
    for b, root in enumerate(ROOTS[feeling]):
        third = _middle(_scale_pitch(feeling, root + 2), low, high)
        fifth = _middle(_scale_pitch(feeling, root + 4), low, high)
        notes.append([b * bar, 2 * beat, third, VELOCITY['counter']])
        notes.append([b * bar + 2 * beat, 2 * beat, fifth, VELOCITY['counter']])
    return notes


def _pad2(feeling, bar, low, high):
    notes = []
    for b, root in enumerate(ROOTS[feeling]):
        for degree in (root, root + 4):
            p = _fit(_scale_pitch(feeling, degree), low, high)
            notes.append([b * bar, bar, p, VELOCITY['pad2']])
    return notes


def build(feeling, n):
    """The phrase for `feeling` played by the first `n` roles."""
    if feeling not in FEELINGS:
        raise ValueError('unknown feeling: %s' % feeling)
    n = int(n)
    if not 1 <= n <= len(ROLES):
        raise ValueError('n must be between 1 and %d' % len(ROLES))

    bpm = BPM[feeling]
    beat = 60.0 / bpm
    bar = 4 * beat
    dur = 4 * bar + 2.5
    desks = DESK_ROLES[feeling]

    melody_low, melody_high = DESKS[desks[0]][1], DESKS[desks[0]][2]
    melody = [[t, d, _fit(p, melody_low, melody_high), v] for t, d, p, v in _melody(feeling, beat)]

    roles = list(ROLES[:n])
    parts = {}
    for i, role in enumerate(roles):
        desk = desks[i]
        low, high = DESKS[desk][1], DESKS[desk][2]
        if role == 'melody':
            notes = melody
        elif role == 'bass':
            notes = _bass(feeling, beat, bar, low, high)
        elif role == 'pad':
            notes = _pad(feeling, bar, low, high)
        elif role == 'pulse':
            notes = _pulse(feeling, beat, bar, low, high)
        elif role == 'double':
            notes = _double(melody, low, high)
        elif role == 'counter':
            notes = _counter(feeling, beat, bar, low, high)
        elif role == 'pad2':
            notes = _pad2(feeling, bar, low, high)
        else:  # accent
            notes = _accent(feeling, melody, beat, bar, low, high)

        part = {'desk': desk, 'notes': notes}
        sustained = (role in ('pad', 'pad2')
                     or (role == 'bass' and feeling != 'light')
                     or (role == 'melody' and feeling in ('warm', 'sad')))
        if sustained:
            part['expr'] = _swell(bar)
        parts[role] = part

        if role == 'accent' and feeling == 'tense':
            parts['accent_bass_drum'] = {
                'desk': 'bass_drum',
                'notes': [[3 * bar + 2 * beat, .5 * beat, 36, VELOCITY['accent']]],
            }

    declash(parts, bpm)
    return {'feeling': feeling, 'n': n, 'bpm': bpm, 'dur': dur,
            'roles': roles, 'parts': parts}


def dump(path):
    """Write build() for every feeling and count to one JSON file."""
    data = [build(feeling, n) for feeling in FEELINGS for n in COUNTS]
    folder = os.path.dirname(os.path.abspath(path))
    os.makedirs(folder, exist_ok=True)
    with open(path, 'w') as f:
        json.dump(data, f, indent=1)
    return data


PRE = 0.3            # silence before the first bar, so slow instruments can start early
def declash(parts, bpm):
    """Harmony: a supporting note (pad, pad2, counter) a semitone away from a melody note that sits on it for a beat or more is dropped."""
    beat = 60.0 / bpm; mel = parts.get('melody', {}).get('notes', [])
    for name in ('pad', 'pad2', 'counter'):
        if name not in parts: continue
        keep = []
        for s0, d0, p0, v0 in parts[name]['notes']:
            bad = any(min((p0 - p1) % 12, (p1 - p0) % 12) == 1 and min(s0 + d0, s1 + d1) - max(s0, s1) >= beat - 1e-6 for s1, d1, p1, _ in mel)
            if not bad: keep.append([s0, d0, p0, v0])
        parts[name]['notes'] = keep
    return parts
def timed(parts, cal, feeling=''):
    """Togetherness: every desk is sent early by how late it was measured to speak (cal: desk -> ms), after a short pre-roll."""
    out = {}
    for name, part in parts.items():
        sh = PRE - cal.get(feeling + ':' + part['desk'], cal.get(part['desk'], 0)) / 1000.0
        out[name] = {'desk': part['desk'], 'notes': [[max(0.0, s + sh), d, p, v] for s, d, p, v in part['notes']], 'expr': [[max(0.0, t + sh), e] for t, e in part.get('expr') or []]}
    return out
def render_all(sf2, probe_json_path, outdir):
    """Render, mix and loudness-match every version. Needs fluidsynth + a soundfont."""
    import numpy as np
    import soundfile as sf
    import pyloudnorm as pyln
    from director.orchestra import render
    from loom.dsp import pan, reverb, limit

    probe = None
    if probe_json_path and os.path.exists(probe_json_path):
        with open(probe_json_path) as f:
            probe = json.load(f)

    os.makedirs(outdir, exist_ok=True)
    meter = pyln.Meter(SR)
    index = []
    ceiling = 10 ** (-1 / 20)

    for feeling in FEELINGS:
        for n in COUNTS:
            b = build(feeling, n); cal = json.load(open(probe_json_path)) if probe_json_path and os.path.exists(probe_json_path) else {}
            b['parts'] = timed(b['parts'], cal, feeling); b['dur'] += PRE; probe = None
            stems_dir = os.path.join(outdir, '%s-%d' % (feeling, n), 'stems')
            stems = render(b['parts'], b['dur'], sf2, stems_dir, probe)

            length = int(round(b['dur'] * SR))
            mix = np.zeros((length, 2), np.float32)
            for name, filename in stems.items():
                x, _ = sf.read(filename, dtype='float32', always_2d=True)
                mono = x.mean(1)
                panned = pan(mono, DESKS[b['parts'][name]['desk']][4] * .6)
                if len(panned) < length:
                    panned = np.pad(panned, ((0, length - len(panned)), (0, 0)))
                mix += panned[:length]

            wet = reverb(mix, room=.35, damping=.6, width=.8)
            mix = (mix + .18 * wet).astype(np.float32)

            loudness = meter.integrated_loudness(mix.astype(np.float64))
            mix = (mix * 10 ** ((-20.0 - loudness) / 20.0)).astype(np.float32)
            if mix.size and float(np.max(np.abs(mix))) > ceiling:
                mix = limit(mix, ceiling_db=-1)

            wav = os.path.join(outdir, '%s-%d.wav' % (feeling, n))
            sf.write(wav, mix, SR, subtype='FLOAT')

            index.append({
                'feeling': feeling,
                'n': n,
                'roles': b['roles'],
                'desks': sorted({part['desk'] for part in b['parts'].values()}),
                'file': os.path.abspath(wav),
            })

    with open(os.path.join(outdir, 'index.json'), 'w') as f:
        json.dump(index, f, indent=1)
    return index


def main(argv=None):
    argv = list(sys.argv if argv is None else argv)
    if len(argv) >= 3 and argv[1] == 'dump':
        dump(argv[2])
    elif len(argv) >= 5 and argv[1] == 'render':
        render_all(argv[2], argv[3], argv[4])
    else:
        print('usage: python -m feel.versions dump OUT.json')
        print('       python -m feel.versions render SF2 PROBE OUTDIR')
        return 2
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
