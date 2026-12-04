"""Word timings from the audio as it really is. The takes are the truth: any step that changed them after the
words were timed (pause retiming, re-takes) leaves the old timings wrong, and everything anchored to words drifts.

  python3 -m loom.align EPISODE_DIR      # rewrites timing.json words (old file kept as timing.before-align.json)
"""
import sys, os, json, shutil
import numpy as np
from scipy import signal
from . import sources

def snap_onsets(x, words, sr=48000):
    """A recogniser is often late on the first word after a pause. Where the voice audibly starts before the timed
    start, and there is real silence before that, move the word's start back onto the sound. Returns how many moved."""
    h = sr // 100; n = len(x) // h; e = np.sqrt((x[:n * h].astype(np.float64) ** 2).reshape(n, h).mean(1)); thr = np.percentile(e, 95) * 10 ** (-22 / 20); k = 0
    for i, w in enumerate(words):
        prev_end = words[i - 1][1] + words[i - 1][2] if i else 0.0
        if w[1] - prev_end < 0.25: continue
        j = int(w[1] * 100); lo = int((prev_end + 0.08) * 100)
        if j >= n or e[j] < thr: continue
        while j > lo and e[j - 1] >= thr: j -= 1
        new = j / 100.0
        if j > lo and 0.05 <= w[1] - new <= 0.7: w[2] = round(w[2] + w[1] - new, 3); w[1] = round(new, 3); k += 1
    return k

def align(ep, model='small.en'):
    os.environ.setdefault('SSL_CERT_FILE', '/root/.ccr/ca-bundle.crt')
    from faster_whisper import WhisperModel
    m = WhisperModel(model, device='cpu', compute_type='int8'); p = os.path.join(ep, 'timing.json'); T = json.load(open(p)); drift = []
    if not os.path.exists(os.path.join(ep, 'timing.before-align.json')): shutil.copy(p, os.path.join(ep, 'timing.before-align.json'))
    for b in T:
        x = sources.load(os.path.join('voice', os.path.basename(b['audio'])), ep); a = signal.resample_poly(x, 1, 3).astype(np.float32)
        segs, _ = m.transcribe(a, word_timestamps=True, vad_filter=False, condition_on_previous_text=False)
        ws = [[w.word.strip(), round(float(w.start), 3), round(float(w.end - w.start), 3)] for sg in segs for w in sg.words]
        snap_onsets(x, ws)
        if b['words'] and ws: drift.append(ws[-1][1] - b['words'][-1][1])
        b['words_before'] = b['words']; b['words'] = ws
    json.dump(T, open(p, 'w')); return drift

if __name__ == '__main__':
    if '--snap-only' in sys.argv:
        p = os.path.join(sys.argv[1], 'timing.json'); T = json.load(open(p)); k = sum(snap_onsets(sources.load(os.path.join('voice', os.path.basename(b['audio'])), sys.argv[1]), b['words']) for b in T)
        json.dump(T, open(p, 'w')); print('word starts moved onto the sound:', k); sys.exit()
    d = align(sys.argv[1]); print(json.dumps({'beats': len(d), 'last_word_moved_s': {'median': round(float(np.median(d)), 2), 'max': round(float(np.max(d)), 2), 'min': round(float(np.min(d)), 2)}}))
