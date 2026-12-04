"""v5: vet every model clip by measurement before it may be used. Rules are fixed here, before any clip is listened to (nobody listens).
  python3 -m feel.vet  -> v5work/vet.json (one row per clip), v5work/vet_table.txt, v5work/vet_by_class.txt
Measures (on the model's own 16 kHz output):
  dur, peak dBFS; hf share: energy share above 10 kHz (always 0 at 16 kHz, the model's rate: Nyquist is 8 kHz) and above 6 kHz (the reachable hiss band);
  floor: RMS dBFS of the quietest 200 ms, and floor_rel = floor - peak; music proxy: longest run of voiced frames (pyin) whose pitch stays within
  +-50 cents, in s; speech proxy: Whisper words (stock non-speech hallucinations removed); CLAP cosine to the class text, "music", "speech";
  onsets: clear onsets (onset strength peak with the 20 ms after it >= 12 dB over the 80 ms before it, and within 20 dB of the clip peak; an event in the first 30 ms is compared with the quietest 200 ms instead, as it has no before).
Reject when: CLAP class <= CLAP music or CLAP speech; whisper finds >= 3 words; stable pitch >= 1.0 s (not for hum, crickets, grumble: their own
sound is a held pitch); peak < -35 dBFS; hf share above 6 kHz > 0.5; one-shot classes: no clear onset, or floor_rel > -24 dB (a bed of noise under
the event); beds: floor_rel < -45 dB (drops out to silence, will not loop)."""
import json, os, re, glob, numpy as np, soundfile as sf, librosa
from .paths import p
from .sound_prompts import LIB
G = p('v5work', 'gen'); HALLU = {'you', 'thank you', 'thanks for watching', 'thank you for watching', 'bye', 'so', 'oh', 'ah', 'uh', 'hmm', 'mm', 'music', 'applause', 'laughter'}
PITCHED_OK = ('hum', 'crickets', 'grumble')
def words(t):
    t = re.sub(r'\[.*?\]|\(.*?\)|♪', ' ', t.lower()); t = re.sub(r'[^a-z\' ]', ' ', t).strip()
    if t in HALLU or not t: return 0
    w = [x for x in t.split() if x not in HALLU]; return len(w)
def onsets_clear(y, sr):
    """clear onsets: librosa onsets, kept when the loudest 10 ms in the 50 ms after is >= 12 dB over the mean level of the 80 ms before (ending 10 ms
    before the detected frame) and within 20 dB of the clip peak; the returned time is backtracked to where the rise starts."""
    env = librosa.onset.onset_strength(y=y, sr=sr, hop_length=160); fr = librosa.onset.onset_detect(onset_envelope=env, sr=sr, hop_length=160, units='samples')
    h = int(.01 * sr); e = np.sqrt(np.convolve(y ** 2, np.ones(h) / h, 'same')) + 1e-7; pk = e.max(); out = []
    for i in fr:
        if i >= len(e) - h: continue
        pre = e[max(0, i - int(.09 * sr)):max(1, i - h)].mean(); post = e[i:i + int(.05 * sr)].max()
        if 20 * np.log10(post / pre) >= 12 and 20 * np.log10(post / pk) >= -20:
            j = i
            while j > max(0, i - int(.05 * sr)) and e[j - 1] > pre * 2: j -= h // 2
            out.append(j / sr)
    # an event that starts in the clip's first 30 ms has no 80 ms before it: there it is compared with the clip's quietest 200 ms instead
    w = int(.2 * sr); fl = np.sqrt(np.convolve(y ** 2, np.ones(w) / w, 'valid').min() + 1e-14) if len(y) > w else 1e-7
    st = e[:int(.03 * sr)].max()
    if 20 * np.log10(st / (fl + 1e-9)) >= 12 and 20 * np.log10(st / pk) >= -20 and not any(x < .05 for x in out): out.append(0.0)
    out = sorted(set(round(x, 3) for x in out)); keep = []
    for x in out:
        if not keep or x - keep[-1] >= .05: keep.append(x)               # one event: onsets within 50 ms merge
    return keep
def stable_pitch(y, sr):
    f0, vf, _ = librosa.pyin(y, fmin=60, fmax=1900, sr=sr, frame_length=1024, hop_length=256)
    rms = librosa.feature.rms(y=y, frame_length=1024, hop_length=256)[0][:len(f0)]; loud = rms > rms.max() * 10 ** (-30 / 20)   # only frames within 30 dB of the loudest
    vf = vf[:len(rms)] & loud; f0 = f0[:len(rms)]
    best = run = 0; prev = None
    for f, v in zip(f0, vf):
        if v and f == f and prev is not None and abs(1200 * np.log2(f / prev)) <= 50: run += 1
        elif v and f == f: run = 1
        else: run = 0
        prev = f if (v and f == f) else None; best = max(best, run)
    return best * 256 / sr, float(np.mean(vf[loud])) if loud.any() else 0.0
def measure(f, m):
    y, sr = sf.read(f, dtype='float32'); c = m['cls']; kind = LIB[c][0]
    pk = 20 * np.log10(np.abs(y).max() + 1e-9); X = np.abs(np.fft.rfft(y)) ** 2; fq = np.fft.rfftfreq(len(y), 1 / sr); tot = X.sum() + 1e-12
    w = int(.2 * sr); e = np.convolve(y ** 2, np.ones(w) / w, 'valid'); floor = 10 * np.log10(e.min() + 1e-12) if len(e) else -120
    sp, voiced = stable_pitch(y, sr); on = onsets_clear(y, sr); nw = words(m.get('whisper', ''))
    r = {'clip': os.path.basename(f)[:-5], 'cls': c, 'kind': kind, 'dur': round(len(y) / sr, 2), 'peak': round(float(pk), 1), 'hf10k': round(float(X[fq > 10000].sum() / tot), 4),
         'hf6k': round(float(X[fq > 6000].sum() / tot), 4), 'floor': round(float(floor), 1), 'floor_rel': round(float(floor - pk), 1), 'pitch_run_s': round(float(sp), 2), 'voiced': round(voiced, 2),
         'whisper': m.get('whisper', ''), 'words': nw, 'clap_cls': round(m['clap_cls'], 3), 'clap_music': round(m['clap_music'], 3), 'clap_speech': round(m['clap_speech'], 3),
         'onsets': [float(x) for x in on], 'n_onsets': len(on), 'single_onset': len(on) == 1}
    why = []
    if m['clap_cls'] <= max(m['clap_music'], m['clap_speech']): why.append('clap closer to ' + ('music' if m['clap_music'] >= m['clap_speech'] else 'speech'))
    if nw >= 3: why.append(f'whisper words {nw}')
    if sp >= 1.0 and c not in PITCHED_OK: why.append(f'stable pitch {sp:.1f} s')
    if pk < -35: why.append('too quiet')
    if r['hf6k'] > .5: why.append('hiss share')
    if kind == 'one':
        if not on: why.append('no clear onset')
        if r['floor_rel'] > -24: why.append(f'floor {r["floor_rel"]} dB under peak')
    if kind == 'bed' and r['floor_rel'] < -45: why.append('drops to silence')
    r['reject'] = why; r['ok'] = not why; return r
def main():
    M = json.load(open(os.path.join(G, 'meta.json'))); rows = []
    for k, m in M.items():
        if k == '_meta': continue
        rows.append(measure(os.path.join(G, k + '.flac'), m))
    rows.sort(key=lambda r: r['clip']); json.dump(rows, open(p('v5work', 'vet.json'), 'w'), indent=1)
    hd = f"{'clip':18s} {'dur':>4s} {'peak':>6s} {'hf10k':>6s} {'hf6k':>6s} {'floor':>6s} {'f_rel':>6s} {'pitch':>5s} {'wds':>3s} {'clapC':>6s} {'clapM':>6s} {'clapS':>6s} {'ons':>3s}  verdict"
    L = ['VET TABLE (feel/vet.py; rules in its docstring)', hd]
    for r in rows:
        L.append(f"{r['clip']:18s} {r['dur']:4.1f} {r['peak']:6.1f} {r['hf10k']:6.3f} {r['hf6k']:6.3f} {r['floor']:6.1f} {r['floor_rel']:6.1f} {r['pitch_run_s']:5.2f} {r['words']:3d} "
                 f"{r['clap_cls']:6.3f} {r['clap_music']:6.3f} {r['clap_speech']:6.3f} {r['n_onsets']:3d}  {'ok' if r['ok'] else 'REJECT: ' + '; '.join(r['reject'])}")
    by = {}
    for r in rows: d = by.setdefault(r['cls'], {'made': 0, 'rejected': 0, 'ok': 0}); d['made'] += 1; d['ok' if r['ok'] else 'rejected'] += 1
    B = ['', f"{'class':12s} {'made':>4s} {'rej':>4s} {'ok':>4s}"] + [f"{c:12s} {d['made']:4d} {d['rejected']:4d} {d['ok']:4d}" for c, d in by.items()]
    B += ['', 'classes with no surviving clip (keep the synthesis stand-in): ' + (', '.join(c for c, d in by.items() if d['ok'] == 0) or 'none')]
    txt = '\n'.join(L + B); open(p('v5work', 'vet_table.txt'), 'w').write(txt + '\n'); json.dump(by, open(p('v5work', 'vet_by_class.json'), 'w'), indent=1); print('\n'.join(B))
if __name__ == '__main__': main()
