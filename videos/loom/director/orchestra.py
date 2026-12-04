"""Orchestra department, the players. Notes in, one dry stem per desk out. The samples are real recordings (Sonatina Symphonic Orchestra).
No reverb, no panning here: seating and the hall belong to the console.

  python3 -m director.orchestra probe SF2 OUT.json      -> how each instrument really behaves (range, attack, level, tuning)
  render(parts, dur, sf2, outdir, probe) -> {part: wav path}
A note is [start_s, dur_s, midi_pitch, velocity]. A part may also carry 'expr': [[t, 0..1], ...], the player's swell."""
import os, sys, json, subprocess, tempfile, numpy as np
SR = 48000
# name: (preset, low, high, family, seat pan -1..1, depth 0 front .. 1 back)
DESKS = {
 'violins1': (2, 55, 96, 'strings', -.55, .25), 'violins2': (4, 55, 88, 'strings', -.25, .3), 'violas': (6, 48, 81, 'strings', .2, .3),
 'cellos': (8, 36, 72, 'strings', .45, .3), 'basses': (10, 28, 52, 'strings', .6, .4),
 'violins1_pizz': (3, 55, 91, 'strings', -.55, .25), 'violins2_pizz': (5, 55, 86, 'strings', -.25, .3), 'violas_pizz': (7, 48, 79, 'strings', .2, .3),
 'cellos_pizz': (9, 36, 69, 'strings', .45, .3), 'basses_pizz': (11, 28, 50, 'strings', .6, .4),
 'solo_violin': (12, 55, 96, 'solo', -.15, .1), 'solo_cello': (13, 36, 76, 'solo', .15, .1),
 'flute': (14, 60, 96, 'winds', -.12, .55), 'oboe': (16, 58, 86, 'winds', .12, .55), 'clarinet': (20, 50, 89, 'winds', -.2, .6), 'bassoon': (23, 34, 67, 'winds', .2, .6),
 'horn': (29, 41, 74, 'brass', -.35, .75), 'horns': (30, 41, 74, 'brass', -.35, .8), 'trumpets': (28, 55, 82, 'brass', .25, .85), 'trombones': (32, 40, 70, 'brass', .4, .85), 'tuba': (34, 28, 55, 'brass', .5, .85),
 'harp': (1, 31, 96, 'keys', -.7, .45), 'piano': (0, 28, 96, 'keys', -.4, .2), 'glock': (39, 79, 103, 'perc', .1, .7),
 'timpani': (40, 40, 55, 'perc', 0.0, .9), 'bass_drum': (37, 36, 36, 'perc', .1, .95)}
def write_midi(path, notes, preset, expr=None, bank=0):
    import mido
    m = mido.MidiFile(ticks_per_beat=480); tr = mido.MidiTrack(); m.tracks.append(tr); tk = lambda s: int(round(max(0, s) * 960))   # 120 bpm: 960 ticks a second
    ev = [(0, 0, mido.Message('control_change', control=0, value=bank)), (0, 1, mido.Message('program_change', program=preset)), (0, 2, mido.Message('control_change', control=7, value=110)),
          (0, 3, mido.Message('control_change', control=11, value=127)), (0, 3, mido.Message('control_change', control=91, value=0)), (0, 3, mido.Message('control_change', control=93, value=0))]
    for t, v in expr or []: ev.append((tk(t), 4, mido.Message('control_change', control=11, value=int(np.clip(round(v * 127), 0, 127)))))
    for s, d, p, v in notes:
        ev.append((tk(s), 6, mido.Message('note_on', note=int(p), velocity=int(np.clip(v, 1, 127))))); ev.append((tk(s + d), 5, mido.Message('note_off', note=int(p), velocity=0)))
    ev.sort(key=lambda e: (e[0], e[1])); last = 0
    tr.append(mido.MetaMessage('set_tempo', tempo=500000, time=0))
    for t, _, msg in ev: tr.append(msg.copy(time=t - last)); last = t
    m.save(path)
def synth(mid, sf2, wav):
    subprocess.run(['fluidsynth', '-ni', '-q', '-g', '0.6', '-r', str(SR), '-o', 'synth.reverb.active=0', '-o', 'synth.chorus.active=0', '-o', 'synth.polyphony=512', '-F', wav, sf2, mid],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
def play(notes, preset, sf2, expr=None, tail=3.0):
    import soundfile as sf
    with tempfile.TemporaryDirectory() as d:
        end = max(s + du for s, du, _, _ in notes) + tail
        write_midi(d + '/a.mid', list(notes) + [[end, .01, 0, 1]], preset, expr); synth(d + '/a.mid', sf2, d + '/a.wav'); x, sr = sf.read(d + '/a.wav', dtype='float32')
    return x if x.ndim == 2 else np.stack([x, x], 1)
def probe(sf2, out):
    """Play every desk alone and write down what the samples really do. The composer leans on this, not on what an instrument ought to do."""
    import librosa
    P = {}
    for name, (pre, lo, hi, fam, pan, depth) in DESKS.items():
        mid = int(np.clip((lo + hi) // 2, lo, hi)); x = play([[0.5, 1.5, mid, 90]], pre, sf2).mean(1); env = np.abs(x); k = int(.005 * SR)
        env = np.convolve(env, np.ones(k) / k, 'same'); pk = env.max(); r = {'preset': pre}
        if pk < 1e-4: r['silent'] = True; P[name] = r; print(name, 'SILENT'); continue
        on = int(.5 * SR); i10 = np.argmax(env[on:] > .1 * pk); i80 = np.argmax(env[on:] > .8 * pk); r['onset_ms'] = round(1000 * i10 / SR, 1); r['attack_ms'] = round(1000 * i80 / SR, 1)
        off = int(2.0 * SR); tailenv = env[off:]; r['release_ms'] = round(1000 * np.argmax(tailenv < .1 * env[off - 100]) / SR, 1) if (tailenv < .1 * env[off - 100]).any() else 3000
        seg = x[on + i80: off]; r['sustains'] = bool(len(seg) > 2000 and np.sqrt(np.mean(seg[-4800:] ** 2)) > .25 * np.sqrt(np.mean(seg[:4800] ** 2)))
        f0 = librosa.yin(seg[:SR].astype(np.float64), fmin=30, fmax=2500, sr=SR, frame_length=4096) if len(seg) > 8192 else np.array([0]); f = np.median(f0)
        r['pitch_off_st'] = round(float(12 * np.log2(f / (440 * 2 ** ((mid - 69) / 12)))), 2) if f > 0 else None
        lv = {}
        for v in (40, 80, 120):
            y = play([[0.2, 1.0, mid, v]], pre, sf2).mean(1); lv[v] = round(float(20 * np.log10(np.sqrt(np.mean(y[int(.2 * SR):int(1.2 * SR)] ** 2)) + 1e-9)), 1)
        r['rms_db'] = lv; ye = play([[0.2, 1.0, mid, 80]], pre, sf2, expr=[[0, .5]]).mean(1); r['expr_half_db'] = round(float(20 * np.log10(np.sqrt(np.mean(ye[int(.2 * SR):int(1.2 * SR)] ** 2)) + 1e-9)) - lv[80], 1)
        live = []
        for p in range(lo - 5, hi + 6):
            y = play([[0.1, .4, p, 80]], pre, sf2, tail=.3).mean(1)
            if np.abs(y).max() > 1e-3: live.append(p)
        r['range'] = [min(live), max(live)] if live else None
        P[name] = r; print(f"{name:14s} onset {r['onset_ms']:6.1f} attack {r['attack_ms']:6.1f} release {r['release_ms']:6.0f} sustains {r['sustains']} tune {r['pitch_off_st']} rms {lv} expr/2 {r['expr_half_db']} range {r['range']}", flush=True)
    json.dump(P, open(out, 'w'), indent=1); return P
def render(parts, dur, sf2, outdir, probe=None):
    """parts: {name: {'desk': desk name, 'notes': [...], 'expr': [...]}}. Sustained desks speak late, so their notes are sent early by the measured onset."""
    import soundfile as sf
    os.makedirs(outdir, exist_ok=True); out = {}
    for name, p in parts.items():
        if not p['notes']: continue
        desk = p['desk']; pre = DESKS[desk][0]; lead = ((probe or {}).get(desk, {}).get('attack_ms', 0) or 0) / 1000 * (0.6 if (probe or {}).get(desk, {}).get('sustains') else 0.0)
        notes = [[max(0, s - lead), d + (lead if s - lead >= 0 else 0), pt, v] for s, d, pt, v in p['notes']]
        x = play(notes, pre, sf2, expr=[[max(0, t - lead), v] for t, v in p.get('expr') or []], tail=4.0); n = int(dur * SR)
        x = np.pad(x, ((0, max(0, n - len(x))), (0, 0)))[:max(n, 1)]; x = x.mean(1)   # mono per desk: the console seats it
        f = os.path.join(outdir, name + '.wav'); sf.write(f, x, SR, subtype='PCM_24'); out[name] = f
    return out
if __name__ == '__main__':
    if sys.argv[1] == 'probe': probe(sys.argv[2], sys.argv[3])
