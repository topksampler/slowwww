"""Retime the pauses in a voice take so they follow the text, not the model's whims.
Finds each real silence between words (energy based, refined around Whisper word times) and sets its length
from the punctuation before it. Speech itself is never stretched.
  python retime.py in.wav out.wav "the script text"      (or import retime())"""
import re, sys, numpy as np, soundfile as sf

# seconds of silence after a word ending in ... (human conversational norms, slightly generous for teaching)
TARGET = {',': 0.18, ';': 0.3, ':': 0.3, '.': 0.42, '!': 0.42, '?': 0.55, '...': 0.75, None: 0.0}

def classify(word, nxt_words):
    w = word.strip()
    if w.endswith('...') or w.endswith('…'): return '...'
    p = w[-1] if w and w[-1] in ',;:.!?' else None
    return p

def target_gap(word, following, prev_sentence_len):
    p = classify(word, following); t = TARGET[p]
    if p == ',' and re.match(r'^(i|he|she|we|you|they|it)\b', following.lower()) and re.search(r'(says|said|asks|thinks)[,]?$', word.lower()): t = 0.12  # quote lead-in
    if p in ('.', '!') and prev_sentence_len <= 4: t += 0.2          # a short punchy line gets room to land
    if p == '?': t += 0.1 if prev_sentence_len <= 6 else 0.0    # rhetorical question: a beat before the answer
    return t

def retime(x, sr, words, extra=None):
    """words: [[text, start, dur]] (Whisper). extra: {word_index: seconds} forced pauses from [pause x] marks.
    The gap between two words (breaths included) is set to its target: long gaps lose their middle (with a short
    crossfade), short ones get silence inserted at the quietest point between the words."""
    out = []; pos = 0; sent_len = 0; xf = int(0.012 * sr); guard = int(0.03 * sr)
    for i in range(len(words) - 1):
        w, s0, d = words[i]; nxt = words[i + 1]; sent_len += 1
        a, b = int((s0 + d) * sr) + guard, int(nxt[1] * sr) - guard   # keep a little air around each word
        t = target_gap(w, nxt[0], sent_len) + (extra or {}).get(i, 0)
        if classify(w, nxt[0]) in ('.', '!', '?', '...'): sent_len = 0
        if b <= a or a < pos: continue
        gap = b - a; want = int(t * sr)
        if t == 0 and gap < int(0.15 * sr): continue          # inside a phrase: leave natural joins alone
        if gap > want:   # cut the middle out, crossfade the edges
            keep_l = want // 2; cut_from = a + keep_l; cut_to = b - (want - keep_l)
            seg = x[pos:cut_from + xf].copy(); tail = x[cut_to:cut_to + xf].copy()
            n = min(xf, len(seg), len(tail)); ramp = np.linspace(1, 0, n)
            seg[-n:] = seg[-n:] * ramp + tail[:n] * (1 - ramp); out.append(seg); pos = cut_to + n
        else:            # insert silence at the quietest 10 ms between the words
            win = int(0.01 * sr); seg = x[a:b]
            k = a + (int(np.argmin([np.abs(seg[j:j + win]).mean() for j in range(0, max(1, len(seg) - win), win)])) * win if len(seg) > win else 0)
            out += [x[pos:k], np.zeros(want - gap)]; pos = k
    out.append(x[pos:])
    return np.concatenate(out)

if __name__ == '__main__':
    from faster_whisper import WhisperModel
    x, sr = sf.read(sys.argv[1]); x = x if x.ndim == 1 else x.mean(1)
    m = WhisperModel('small.en', device='cpu', compute_type='int8')
    segs, _ = m.transcribe(sys.argv[1], word_timestamps=True)
    words = [[w.word.strip(), w.start, w.end - w.start] for sg in segs for w in sg.words]
    sf.write(sys.argv[2], retime(x, sr, words), sr)
