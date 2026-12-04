"""Final render for v2: the evolved genes applied to real audio, with the field carve done bin by bin, then a real hearing check.

  final(voice, music, bed, fx, F, genes)  -> mix (44.1 kHz), stems
  whisper_check(mix_path, voice_path, timing, spans) -> does the mix still say every word the voice alone says?"""
import numpy as np, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import listener as LI, mix as M
SR = LI.SR; HOP = LI.HOP; NFFT = LI.NFFT
d = lambda x: 10 ** (x / 20)

def carve_stem(x, F, genes, duck_db, nf):
    """Music and bed give way where the voice claims a band (stigmergy: they read the field, nobody tells them)."""
    import scipy.signal as ss  # not librosa: studio/coverage.py shadows the coverage package that numba imports
    _, _, S = ss.stft(x.astype(np.float32), fs=SR, nperseg=NFFT, noverlap=NFFT - HOP, boundary='even', padded=True); fr = min(S.shape[1], nf)
    f = np.fft.rfftfreq(NFFT, 1 / SR); band = np.clip(np.searchsorted(LI.EDGES, f) - 1, 0, 23)
    claim = np.zeros((24, S.shape[1])); claim[:, :fr] = F.claim[:, :fr]
    sp = np.zeros(S.shape[1]); sp[:fr] = np.convolve(F.speech, np.ones(30) / 30, 'same')[:fr]
    gain = (1 - (1 - d(genes['carve'])) * claim[band, :]) * (1 - (1 - d(duck_db)) * sp)[None, :]
    _, y = ss.istft(S * gain.astype(np.float32), fs=SR, nperseg=NFFT, noverlap=NFFT - HOP, boundary=True); y = np.pad(y, (0, max(0, len(x) - len(y))))[:len(x)]
    return y

def final(voice, music, bed, fx, F, genes):
    n = len(voice); P = lambda a: np.pad(a, (0, max(0, n - len(a))))[:n]
    music = carve_stem(P(music) * d(genes['music']), F, genes, genes['duck'], F.nf)
    bed = carve_stem(P(bed) * d(genes['bed']), F, genes, genes.get('bedduck', -6), F.nf)
    fx = P(fx) * d(genes['fx'])
    out = voice + music + bed + fx; out = out * d(-16 - M.loud(out))
    if np.abs(out).max() > d(-1): out = M._limit(out, d(-1))
    return out, {'music': music, 'bed': bed, 'fx': fx}

def whisper_check(mix_wav, voice_wav, spans, py_model='small.en'):
    """Transcribe the same stretches of the voice alone and of the final mix; any word lost in the mix is masking a person would hear."""
    from faster_whisper import WhisperModel
    import soundfile as sf, difflib, re
    wm = WhisperModel(py_model, device='cpu', compute_type='int8'); res = []
    a, sr = sf.read(mix_wav); v, sv = sf.read(voice_wav)
    for t0, t1 in spans:
        outs = []
        for x, s in ((v, sv), (a, sr)):
            seg = x[int(t0 * s):int(t1 * s)].astype(np.float32)
            if s != 16000:
                import scipy.signal as ss; seg = ss.resample_poly(seg, 16000, s).astype(np.float32)
            txt = ' '.join(z.text for z in wm.transcribe(seg, language='en')[0]); import spot; outs.append([spot.norm(w) for w in re.findall(r"[a-z0-9']+", txt.lower())])  # "3" and "three" are the same word
        r = difflib.SequenceMatcher(None, outs[0], outs[1]).ratio(); res.append({'span': [t0, t1], 'same_words': round(r, 3), 'voice_words': len(outs[0])})
    return res
