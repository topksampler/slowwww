"""What can be measured about a read. Not whether it is good: whether it is the same thing over and over.
measure(y, sr, words) -> pitch, pace, pauses and how each phrase ends. words = [[word, start, dur], ...]."""
import numpy as np
def phrases(W, gap=0.3):
    ph = []; cur = [W[0]]
    for a, b in zip(W, W[1:]):
        if b[1] - (a[1] + a[2]) > gap: ph.append(cur); cur = [b]
        else: cur.append(b)
    ph.append(cur); return ph
def measure(y, sr, W):
    import parselmouth
    pit = parselmouth.Sound(y.astype(np.float64), sr).to_pitch(time_step=0.01, pitch_floor=60, pitch_ceiling=350)
    f0 = pit.selected_array['frequency']; tt = pit.xs(); v = f0 > 0
    if v.sum() < 30 or len(W) < 3: return None
    st = 12 * np.log2(f0[v] / 100); ph = phrases(W)
    gaps = [b[1] - (a[1] + a[2]) for a, b in zip(W, W[1:]) if b[1] - (a[1] + a[2]) > 0.3]; rates = []; ends = []; means = []
    for q in ph:
        a = q[0][1]; b = q[-1][1] + q[-1][2]; m = (tt >= a) & (tt <= b) & v
        if b - a > 0.4: rates.append(len(q) / (b - a))
        if m.sum() > 20:
            s = 12 * np.log2(f0[m] / 100); means.append(np.median(s)); ends.append(np.median(s[-12:]) - np.median(s))
    sd = lambda x: float(np.std(x)) if len(x) > 1 else 0.0
    return {'f0_hz': float(100 * 2 ** (np.median(st) / 12)), 'range_st': float(np.percentile(st, 95) - np.percentile(st, 5)),
            'rate_wps': float(np.median(rates)) if rates else 0.0, 'rate_sd': sd(rates), 'pause_med': float(np.median(gaps)) if gaps else 0.0, 'pause_sd': sd(gaps),
            'pauses_per_10s': 10 * len(gaps) / (len(y) / sr), 'same_fall': float(np.mean(np.array(ends) < -3)) if ends else 0.0, 'end_sd': sd(ends), 'phrase_level_sd': sd(means),
            'words_per_phrase': len(W) / len(ph), 'gaps': [round(float(g), 2) for g in gaps], 'ends': [round(float(e), 1) for e in ends]}
def variety(m):
    """One number, higher = less repeated. A proxy, tuned on nothing: it only ranks takes of the same line."""
    return m['end_sd'] / 4 + m['phrase_level_sd'] / 2 + m['rate_sd'] + (m['pause_sd'] / m['pause_med'] if m['pause_med'] else 0) - m['same_fall']
