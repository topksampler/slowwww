import json
import os
import tempfile

import numpy as np
import soundfile as sf
from scipy import signal

from feel.where import Where, heard_pan, SR


def _write_where(frames, shots=None):
    d = tempfile.mkdtemp(prefix='where-')
    path = os.path.join(d, 'where.json')
    with open(path, 'w') as f:
        json.dump({'frames': frames}, f)
    return Where(path, shots=shots), d


def _click(n=0.05 * SR):
    x = np.zeros(int(n), np.float32)
    x[0] = 1.0
    return x


def _rms(x):
    return float(np.sqrt((x ** 2).mean() + 1e-16))


def _band_energy(x, lo, hi, fs=SR):
    b = signal.sosfilt(signal.butter(4, [lo, hi], 'bp', fs=fs, output='sos'), x.mean(1))
    return float(np.sqrt((b ** 2).mean() + 1e-16))


def _impulse_pos(ch):
    return int(np.argmax(np.abs(ch)))


# --------------------------------------------------------------------------
# Where.at
# --------------------------------------------------------------------------
def test_at_left_negative_right_positive_middle_near_zero():
    left, _ = _write_where({f'{i:06d}': {'thing': [[0.05, 0.4, 0.15, 0.5], 0.9]}
                            for i in range(1, 49)})
    right, _ = _write_where({f'{i:06d}': {'thing': [[0.85, 0.4, 0.95, 0.5], 0.9]}
                             for i in range(1, 49)})
    mid, _ = _write_where({f'{i:06d}': {'thing': [[0.45, 0.4, 0.55, 0.5], 0.9]}
                           for i in range(1, 49)})
    assert left.at('thing', 0.0)[0] < -0.5
    assert right.at('thing', 0.0)[0] > 0.5
    assert abs(mid.at('thing', 0.0)[0]) < 0.15


def test_at_small_box_larger_distance_than_large_box():
    # the same thing, big in the first second, small later: distance is
    # relative to its own largest size, so the small (far) view is further.
    frames = {}
    for i in range(1, 25):   # height 0.5  -> closest
        frames[f'{i:06d}'] = {'thing': [[0.3, 0.1, 0.7, 0.6], 0.9]}
    for i in range(25, 97):  # height 0.05 -> far
        frames[f'{i:06d}'] = {'thing': [[0.3, 0.45, 0.7, 0.5], 0.9]}
    w, _ = _write_where(frames)
    near = w.at('thing', 0.5)[1]
    far = w.at('thing', 3.0)[1]
    assert far > near


def test_at_unknown_label_and_unseen_frame_seen_false():
    frames = {f'{i:06d}': {'thing': [[0.1, 0.4, 0.3, 0.5], 0.9]} for i in range(1, 25)}
    frames.update({f'{i:06d}': {} for i in range(25, 97)})  # unseen for 3 s
    w, _ = _write_where(frames)
    assert w.at('nobody', 0.0)[2] is False
    assert w.at('thing', 0.5)[2] is True
    # unseen for longer than the 1 s hold -> falls back to centre, says not seen
    assert w.at('thing', 2.5)[2] is False


# --------------------------------------------------------------------------
# Where.place on a mono click
# --------------------------------------------------------------------------
def test_place_right_thing_right_ear_louder_and_earlier():
    frames = {f'{i:06d}': {'thing': [[0.7, 0.4, 0.9, 0.5], 0.9]} for i in range(1, 49)}
    w, _ = _write_where(frames)
    out, send, ok = w.place(_click(), 0.0, 'thing')
    assert ok
    pl, pr = _impulse_pos(out[:, 0]), _impulse_pos(out[:, 1])
    assert pr < pl                                   # right ear hears it first
    assert (pr - pl) / SR < 0.001                    # under 1 ms
    assert _rms(out[:, 1]) > _rms(out[:, 0])         # right ear louder


def test_place_left_thing_left_ear_louder_and_earlier():
    frames = {f'{i:06d}': {'thing': [[0.1, 0.4, 0.3, 0.5], 0.9]} for i in range(1, 49)}
    w, _ = _write_where(frames)
    out, send, ok = w.place(_click(), 0.0, 'thing')
    assert ok
    pl, pr = _impulse_pos(out[:, 0]), _impulse_pos(out[:, 1])
    assert pl < pr                                   # left ear hears it first
    assert (pl - pr) / SR < 0.001
    assert _rms(out[:, 0]) > _rms(out[:, 1])


def test_place_output_length_equals_input():
    frames = {f'{i:06d}': {'thing': [[0.7, 0.4, 0.9, 0.5], 0.9]} for i in range(1, 49)}
    w, _ = _write_where(frames)
    y = _click(0.2 * SR)
    out, send, ok = w.place(y, 0.0, 'thing')
    assert out.shape[0] == len(y)
    assert send.shape[0] == len(y)


def test_place_far_thing_quieter_and_duller_than_near():
    frames = {}
    for i in range(1, 25):
        frames[f'{i:06d}'] = {'thing': [[0.3, 0.1, 0.7, 0.6], 0.9]}
    for i in range(25, 97):
        frames[f'{i:06d}'] = {'thing': [[0.3, 0.45, 0.7, 0.5], 0.9]}
    w, _ = _write_where(frames)
    rng = np.random.default_rng(0)
    burst = rng.standard_normal(int(0.2 * SR)).astype(np.float32)
    near, _, _ = w.place(burst, 0.2, 'thing')
    far, _, _ = w.place(burst, 3.0, 'thing')
    assert _rms(far) < _rms(near)
    assert _band_energy(far, 6000, 16000) < _band_energy(near, 6000, 16000)


# --------------------------------------------------------------------------
# Where.place on a long sound while the thing moves
# --------------------------------------------------------------------------
def test_place_long_sound_moves_and_is_click_free():
    frames = {}
    for i in range(1, 49):                       # 2 s, left -> right
        x = (i - 1) / 48.0
        frames[f'{i:06d}'] = {'thing': [[x, 0.4, x + 0.1, 0.5], 0.9]}
    w, _ = _write_where(frames)
    rng = np.random.default_rng(1)
    y = rng.standard_normal(int(2.0 * SR)).astype(np.float32)
    out, _, _ = w.place(y, 0.0, 'thing')
    assert heard_pan(out, 0.02) < 0
    assert heard_pan(out, 1.9) > 0
    src_jump = np.abs(np.diff(y)).max()
    out_jump = np.abs(np.diff(out.mean(1))).max()
    assert out_jump < 3 * src_jump


# --------------------------------------------------------------------------
# Where.follow
# --------------------------------------------------------------------------
def test_follow_untouched_when_unseen_moved_when_seen_energy_within_1db():
    frames = {f'{i:06d}': {'thing': [[0.1, 0.4, 0.3, 0.5], 0.9]} for i in range(1, 25)}
    frames.update({f'{i:06d}': {} for i in range(25, 97)})
    w, _ = _write_where(frames)
    rng = np.random.default_rng(2)
    m = rng.standard_normal(int(4.0 * SR)).astype(np.float32)
    stem = np.stack([m, m], 1)                   # a mono source in both ears
    out = w.follow(stem, 'thing')
    # unseen (well past the 1 s hold): untouched
    a, b = int(3.0 * SR), int(3.5 * SR)
    assert np.allclose(out[a:b], stem[a:b])
    # seen: moved to the left (left ear louder)
    sa, sb = int(0.05 * SR), int(0.25 * SR)
    assert _rms(out[sa:sb, 0]) > _rms(out[sa:sb, 1])
    # total energy change under 1 dB
    assert abs(10 * np.log10((out ** 2).sum() / (stem ** 2).sum())) < 1.0


# --------------------------------------------------------------------------
# tracks never bridge a cut
# --------------------------------------------------------------------------
def test_tracks_never_bridge_a_cut():
    frames = {f'{i:06d}': {'thing': [[0.1, 0.4, 0.2, 0.5], 0.9]} for i in range(1, 25)}
    frames.update({f'{i:06d}': {'thing': [[0.8, 0.4, 0.9, 0.5], 0.9]} for i in range(25, 49)})
    w, _ = _write_where(frames, shots=[{'t0': 0.0}, {'t0': 1.0}])
    assert w.at('thing', 0.95)[0] < -0.3       # still clearly left before the cut
    assert w.at('thing', 1.05)[0] > 0.3        # and right after it


# --------------------------------------------------------------------------
# feel.place main (reads only finished audio)
# --------------------------------------------------------------------------
def _build_place_out(center=False):
    out = tempfile.mkdtemp(prefix='place-out-')
    os.makedirs(os.path.join(out, 'stems', 'parts'))
    frames = {}
    for i in range(1, 97):
        t = (i - 1) / 24.0
        x = 0.5 if center else (0.15 if t < 2.0 else 0.85)
        frames[f'{i:06d}'] = {'llama': [[x, 0.4, x + 0.1, 0.5], 0.9]}
    wheref = os.path.join(out, 'where.json')
    with open(wheref, 'w') as f:
        json.dump({'frames': frames}, f)
    eyef = os.path.join(out, 'eye.json')
    with open(eyef, 'w') as f:
        json.dump({'shots': [{'t0': 0.0}]}, f)
    w = Where(wheref, [{'t0': 0.0}])
    n = int(4.0 * SR)
    feet = np.zeros((n, 2), np.float32)
    times = [0.2 + i * 0.22 for i in range(8)] + [2.2 + i * 0.22 for i in range(8)]
    for t in times:
        placed, _, _ = w.place(_click(0.05 * SR), t, 'llama')
        i0 = int(round(t * SR))
        feet[i0:i0 + len(placed)] += placed
    sf.write(os.path.join(out, 'stems', 'parts', 'feet.wav'), feet, SR)
    sf.write(os.path.join(out, 'stems', 'parts', 'mouth.wav'), np.zeros((n, 2), np.float32), SR)
    sf.write(os.path.join(out, 'stems', 'parts', 'body.wav'), np.zeros((n, 2), np.float32), SR)
    return out, wheref, eyef


def test_place_main_reports_pass():
    from feel import place
    out, wheref, eyef = _build_place_out()
    place.main(out, wheref, eyef)
    with open(os.path.join(out, 'place.txt')) as f:
        assert 'PASS' in f.readline()


def test_place_main_swapped_ears_reports_fail():
    from feel import place
    out, wheref, eyef = _build_place_out()
    for k in ('feet', 'mouth', 'body'):
        p = os.path.join(out, 'stems', 'parts', k + '.wav')
        x, sr = sf.read(p)
        sf.write(p, x[:, ::-1], sr)
    place.main(out, wheref, eyef)
    with open(os.path.join(out, 'place.txt')) as f:
        assert 'FAIL' in f.readline()


def test_place_main_dead_centre_reports_fail():
    from feel import place
    out, wheref, eyef = _build_place_out(center=True)
    place.main(out, wheref, eyef)
    with open(os.path.join(out, 'place.txt')) as f:
        assert 'FAIL' in f.readline()


# --------------------------------------------------------------------------
# edge cases: none may raise
# --------------------------------------------------------------------------
def test_edge_empty_frames_dict():
    w, _ = _write_where({})
    assert w.at('thing', 0.0) == (0.0, 1.5, False)
    out, send, ok = w.place(_click(), 0.0, 'thing')
    assert ok is False and out.shape == (int(0.05 * SR), 2)
    stem = np.ones((4800, 2), np.float32)
    assert np.allclose(w.follow(stem, 'thing'), stem)


def test_edge_label_seen_in_only_two_frames():
    frames = {f'{i:06d}': {} for i in range(1, 97)}
    frames['000001'] = {'thing': [[0.1, 0.4, 0.3, 0.5], 0.9]}
    frames['000002'] = {'thing': [[0.2, 0.4, 0.4, 0.5], 0.9]}
    w, _ = _write_where(frames)
    assert w.at('thing', 0.0)[2] is False          # fewer than 3 frames -> dropped
    assert w.place(_click(), 0.0, 'thing')[2] is False


def test_edge_box_covering_whole_picture():
    frames = {f'{i:06d}': {'thing': [[0.0, 0.0, 1.0, 1.0], 0.9]} for i in range(1, 49)}
    w, _ = _write_where(frames)
    assert w.at('thing', 0.0)[2] is False          # a full-frame box is not a place


def test_edge_sound_starting_past_last_frame():
    frames = {f'{i:06d}': {'thing': [[0.1, 0.4, 0.3, 0.5], 0.9]} for i in range(1, 49)}
    w, _ = _write_where(frames)
    out, send, ok = w.place(_click(), 5.0, 'thing')   # past the 2 s track
    assert out.shape == (int(0.05 * SR), 2)           # clips to the last frame, no raise


def test_edge_zero_length_sound():
    frames = {f'{i:06d}': {'thing': [[0.1, 0.4, 0.3, 0.5], 0.9]} for i in range(1, 49)}
    w, _ = _write_where(frames)
    out, send, ok = w.place(np.zeros(0, np.float32), 0.0, 'thing')
    assert out.shape == (0, 2)   # empty in, empty out; ok just reflects the thing at t0
