"""One idea, held: the llama has a five-note walking tune, and every shock knocks a note out of it.
Cast: one breathy flute (the llama) and one cold fixed tone (the fence). Nothing else, ever. No chords, no change of key or speed.
  python3 -m feel.tune SF2 STEMS_DIR OUT_DIR     STEMS_DIR holds effects.wav and air.wav of the film mix this music joins"""
import os, sys, json, subprocess, tempfile, numpy as np, soundfile as sf, mido, pyloudnorm as pyln
from scipy import signal
SR = 48000; DUR = 118.75
# the tune: E G E D A (A minor pentatonic). up to the hope, back, a step down, the drop home.
PITCH = [76, 79, 76, 74, 69]; ONSET = [0.0, 0.3, 0.6, 1.2, 1.8]; LENGTH = [0.27, 0.27, 0.52, 0.52, 1.25]; WEIGHT = [70, 84, 66, 72, 76]
FLAME = 110.542
# where the tune sounds, and which of its five notes are still there. The gaps keep their time.
STATEMENTS = [
    (6.6,   '11111', 1.00, 'arrival: the tune, whole'),
    (9.6,   '11111', 0.92, 'still walking'),
    (19.0,  '11111', 0.96, 'along the fence, not yet a problem'),
    (34.2,  '11111', 0.80, 'the bush: this is what the tune is for'),
    (52.6,  '11011', 0.88, 'after the first shock: one note gone'),
    (67.6,  '10010', 0.80, 'on its back after the third: three gone'),
    (71.4,  '10010', 0.62, 'again, quieter'),
    (104.6, '00010', 0.72, 'charred: one note left, the one that wants to fall home'),
    (FLAME - 1.8, '11110', 0.95, 'at the bush it remembers all of it; the fire takes the last note'),
]
# the fence: one tone, D sharp, a note the tune does not own. It answers each shock and has the last word.
FENCE = [(41.0, 1.4, .8), (50.25, .7, 1.0), (54.9, .5, .7), (62.45, .7, 1.0), (64.7, .7, 1.0), (116.05, 2.4, .9)]
def flute(sf2, preset):
    rng = np.random.default_rng(11); mid = mido.MidiFile(ticks_per_beat=480); tr = mido.MidiTrack(); mid.tracks.append(tr); tk = lambda s: int(round(s * 960)); ev = []
    ev += [(0, 0, mido.Message('program_change', program=preset)), (0, 1, mido.Message('control_change', control=7, value=110)), (0, 1, mido.Message('control_change', control=91, value=0)), (0, 1, mido.Message('control_change', control=93, value=0))]
    played = []
    for k, (t0, mask, gain, why) in enumerate(STATEMENTS):
        # playing, not a ruler: the first two notes lean forward a little, the last one waits; no two statements alike
        lean = [0, -.012, .0, .010, .034]; jit = rng.normal(0, .007, 5); wj = rng.normal(0, 3.0, 5)
        for i in range(5):
            if mask[i] != '1': continue
            s = t0 + ONSET[i] + lean[i] + jit[i]; d = LENGTH[i] * (1 + rng.normal(0, .04)); v = int(np.clip(WEIGHT[i] * (0.55 + 0.45 * gain) + wj[i], 20, 120))
            if s + d > FLAME - .02 and t0 > 100: d = FLAME - .02 - s            # the fire cuts it
            ev.append((tk(s), 3, mido.Message('note_on', note=PITCH[i], velocity=v))); ev.append((tk(s + d), 2, mido.Message('note_off', note=PITCH[i], velocity=0)))
            # breath: each note swells a little after it starts and lets go before it ends
            for f, e in ((0, .78), (.25, 1.0), (.7, .9), (1.0, .62)): ev.append((tk(s + f * d) - (1 if f == 0 else 0), 1, mido.Message('control_change', control=11, value=int(127 * e * (0.7 + 0.3 * gain)))))
            played.append({'statement': k, 'note': i, 't': round(s, 3), 'dur': round(d, 3), 'vel': v})
    ev.append((tk(DUR), 9, mido.Message('note_on', note=1, velocity=1))); ev.sort(key=lambda e: (max(0, e[0]), e[1])); last = 0
    tr.append(mido.MetaMessage('set_tempo', tempo=500000, time=0))
    for t, _, m in ev: t = max(0, t); tr.append(m.copy(time=t - last)); last = t
    with tempfile.TemporaryDirectory() as d:
        mid.save(d + '/a.mid')
        subprocess.run(['fluidsynth', '-ni', '-q', '-g', '0.7', '-r', str(SR), '-o', 'synth.reverb.active=0', '-o', 'synth.chorus.active=0', '-F', d + '/a.wav', sf2, d + '/a.mid'], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        x, _ = sf.read(d + '/a.wav', dtype='float32')
    n = int(DUR * SR); x = np.pad(x, ((0, max(0, n - len(x))), (0, 0)))[:n]          # stereo kept as recorded
    return x, played
def fence():
    n = int(DUR * SR); y = np.zeros(n, np.float32); f0 = 622.25                        # D sharp 5: not a note of the tune
    for t0, d, g in FENCE:
        m = int(d * SR); t = np.arange(m) / SR
        tone = np.sin(2 * np.pi * f0 * t) + .22 * np.sin(2 * np.pi * 2 * f0 * t) + .08 * np.sin(2 * np.pi * 3 * f0 * t)
        tone *= 1 + .05 * signal.square(2 * np.pi * 50 * t)                              # mains: it does not breathe, it buzzes
        env = np.minimum(1, t / .004) * np.minimum(1, (d - t) / .08)                       # switched on, switched off
        i = int(t0 * SR); y[i:i + m] += (g * tone * env)[:n - i]
    return np.stack([y * .8, y], 1)                                                        # sits to the right, where the fence box is
def room(x, seconds=1.5, wet_db=-15.0, seed=3):
    """a small smooth room: decaying noise, darker as it fades, different in each ear"""
    rng = np.random.default_rng(seed); m = int(seconds * SR); t = np.arange(m) / SR; ir = rng.standard_normal((m, 2)) * np.exp(-t / (seconds / 6.9))[:, None]
    ir = signal.sosfilt(signal.butter(2, [250, 5500], 'bandpass', fs=SR, output='sos'), ir, axis=0); ir[:int(.018 * SR)] = 0; ir /= np.sqrt((ir ** 2).sum(0)).max()
    wet = np.stack([signal.fftconvolve(x[:, c], ir[:, c])[:len(x)] for c in (0, 1)], 1)
    return (x + 10 ** (wet_db / 20) * wet).astype(np.float32)
def main(sf2, stems, out):
    os.makedirs(out, exist_ok=True); meter = pyln.Meter(SR)
    fl, played = flute(sf2, 75)                                                            # 75 = pan flute in the general set
    a, b = int(6.4 * SR), int(12.2 * SR); fl *= 10 ** ((-26.0 - meter.integrated_loudness(fl[a:b].astype(np.float64))) / 20)   # the whole tune, at arrival, sets the level
    fl = room(fl)
    fe = fence(); seg = fe[int(41.0 * SR):int(42.4 * SR)]; fe *= 10 ** ((-38.0 - meter.integrated_loudness(np.tile(seg, (4, 1)).astype(np.float64))) / 20); fe = room(fe, .6, -22.0, 5)
    music = (fl + fe).astype(np.float32)
    fx, _ = sf.read(os.path.join(stems, 'effects.wav'), dtype='float32'); air, _ = sf.read(os.path.join(stems, 'air.wav'), dtype='float32')
    n = min(len(fx), len(air), len(music)); mix = fx[:n] + air[:n] + music[:n]
    pk = np.abs(mix).max(); mix = mix * min(1.0, 10 ** (-1.2 / 20) / pk)
    sf.write(os.path.join(out, 'tune-music.wav'), music, SR, subtype='PCM_24'); sf.write(os.path.join(out, 'tune-alone.wav'), fl, SR, subtype='PCM_24'); sf.write(os.path.join(out, 'master.wav'), mix, SR, subtype='PCM_24')
    json.dump({'idea': 'the llama has a five-note walking tune; every shock knocks a note out of it', 'tune_midi': PITCH, 'statements': [{'t': t, 'notes': m, 'why': w} for t, m, _, w in STATEMENTS], 'fence': FENCE, 'played': json.loads(json.dumps(played, default=float)),
               'lufs': round(meter.integrated_loudness(mix.astype(np.float64)), 2), 'peak_db': round(float(20 * np.log10(np.abs(mix).max())), 2), 'master_scaled_by_db': round(float(20 * np.log10(min(1.0, 10 ** (-1.2 / 20) / pk))), 2)}, open(os.path.join(out, 'tune.json'), 'w'), indent=1)
    print('lufs', round(meter.integrated_loudness(mix.astype(np.float64)), 2), 'peak', round(20 * np.log10(np.abs(mix).max()), 2), 'notes', len(played))
if __name__ == '__main__': main(*sys.argv[1:4])
