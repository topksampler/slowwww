"""Eyes on the sound. Draws what a stretch of the mix is doing, so a claim about the audio can be looked at, not trusted.

  python3 -m loom.look SESSION_DIR OUT.png --from 185 --to 200
Top: spectrogram of the master. Middle: loudness of voice, music, pen, notes (LUFS). Bottom: words and cues on the timeline.
"""
import sys, os, json
import numpy as np, soundfile as sf
from scipy import signal
from .core import Session
from . import dsp
def look(sdir, out, t0, t1):
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    s = Session.load(os.path.join(sdir, 'session.json')); d = s.doc; a, b = int(t0 * dsp.SR), int(t1 * dsp.SR); st = {}
    for k in ('master', 'dialogue', 'music', 'fx', 'bed', 'room'): st[k] = sf.read(os.path.join(sdir, 'out', k + '.wav'), start=a, stop=b, dtype='float32')[0]
    fig, ax = plt.subplots(3, 1, figsize=(16, 9), sharex=True, gridspec_kw={'height_ratios': [3, 2.2, 1.3]})
    f, t, S = signal.spectrogram(st['master'].mean(1), dsp.SR, nperseg=2048, noverlap=1536); ax[0].pcolormesh(t + t0, f, 10 * np.log10(S + 1e-12), vmin=-110, vmax=-40, cmap='magma', shading='auto')
    ax[0].set_yscale('symlog', linthresh=200); ax[0].set_ylim(40, 16000); ax[0].set_yticks([60, 200, 1000, 4000, 12000]); ax[0].set_yticklabels(['60', '200', '1k', '4k', '12k']); ax[0].set_ylabel('master, Hz')
    for k, c in (('dialogue', '#111'), ('music', '#2a78d6'), ('bed', '#999'), ('fx', '#d6402a'), ('room', '#4a9')):
        tt, l = dsp.momentary(st[k]); ax[1].plot(tt + t0, np.maximum(l, -75), color=c, lw=1.4, label={'dialogue': 'voice', 'bed': 'pen', 'fx': 'notes'}.get(k, k))
    ax[1].set_ylim(-75, -8); ax[1].set_ylabel('LUFS (400 ms)'); ax[1].legend(loc='lower right', ncol=5, fontsize=9); ax[1].grid(alpha=.25)
    for w0, w1, w, _ in d['words']:
        if t0 <= w0 <= t1: ax[2].axvspan(w0, w1, color='#ddd'); ax[2].text((w0 + w1) / 2, 0.5, w, rotation=90, ha='center', va='center', fontsize=7)
    for cid, c in s.clips('nt-', live=True):
        x = c['at'] + c.get('nudge', 0)
        if t0 <= x <= t1: [a_.axvline(x, color='#d6402a', lw=1.2) for a_ in ax]; ax[2].text(x, 1.02, 'note', color='#d6402a', fontsize=8)
    for cid, c in s.clips('pn-', live=True):
        if t0 <= c['at'] <= t1: ax[2].plot([c['at'], c['at'] + c['src']['dur']], [0.08 + 0.04 * (c['el'] % 3)] * 2, color='#2a78d6', lw=2)
    ax[2].set_ylim(0, 1.1); ax[2].set_yticks([]); ax[2].set_xlabel('seconds'); ax[2].set_xlim(t0, t1)
    fig.tight_layout(); fig.savefig(out, dpi=90); plt.close(fig)
if __name__ == '__main__':
    a = sys.argv; look(a[1], a[2], float(a[a.index('--from') + 1]), float(a[a.index('--to') + 1]))
