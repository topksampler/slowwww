"""Composer (local side). The genome synth renders a sketch that fixes key, harmony and tempo for the whole episode;
the analyst's sections give each stretch a mood; MusicGen-melody arranges each window; windows are stitched with crossfades.

  windows(analysis, timing, total)         -> [{'id', 't0', 'dur', 'prompt'}]
  sketch(genome, total, timing, path)      -> 32 kHz mono sketch wav
  stitch(windows, gen_dir, total)          -> numpy music track at 44.1 kHz
"""
import os, sys, json, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
WIN, XF = 28.0, 2.0  # MusicGen window and crossfade (s)
STYLE = 'soft instrumental background music for a teaching video, sparse, gentle, no drums, no vocals, warm, intimate, quiet'

def starts(timing):
    s, t = {}, 0.0
    for x in timing: s[x['id']] = t; t += x['dur']
    return s, t

def windows(analysis, timing, genome):
    st, total = starts(timing); m = genome['music']
    secs = sorted([(st.get(s['from'], 0.0), s) for s in analysis['sections'] if s.get('from') in st], key=lambda x: x[0]) or [(0.0, {'mood': 'calm, curious', 'energy': 0.4})]
    secs[0] = (0.0, secs[0][1]); out = []
    for i, (t0, s) in enumerate(secs):
        t1 = secs[i + 1][0] if i + 1 < len(secs) else total + 1.0
        e = s.get('energy', 0.5); feel = 'very sparse and calm' if e < 0.4 else ('gently moving' if e < 0.65 else 'more motion, still soft')
        prompt = f"{s.get('mood', '')}, {m['label']}, {m['key']} {m['mode']}, {m['bpm']} bpm, {feel}, {STYLE}"
        t = t0; k = 0
        while t < t1 - 0.5:
            d = min(WIN, t1 - t + XF); out.append({'id': f's{i:02d}w{k:02d}', 't0': round(t, 3), 'dur': round(max(d, 4.0), 3), 'prompt': prompt, 'section': i}); t += WIN - XF; k += 1
    return out, total

def sketch(genome, timing, path):
    import music as mu, softaudio as sa, soundfile as sf
    st, total = starts(timing)
    secs = [dict(s, t=float(st[s['beat']]) if s.get('beat') in st else s.get('t', 0)) for s in genome['music'].get('sections', [])]
    x = mu.render(genome, total + 2, secs, [])
    import scipy.signal as ss
    y = ss.resample_poly(x, 320, 441); y = y / (np.abs(y).max() + 1e-9) * 0.8
    sf.write(path, y.astype(np.float32), 32000); return path

def cut(sketch_path, wins, out_dir):
    import soundfile as sf
    x, sr = sf.read(sketch_path); jobs = []
    for w in wins:
        a = x[int(w['t0'] * sr): int((w['t0'] + w['dur']) * sr)]
        p = os.path.join(out_dir, w['id'] + '-mel.wav'); sf.write(p, a.astype(np.float32), sr)
        jobs.append({'id': w['id'], 'prompt': w['prompt'], 'melody': p, 'dur': w['dur']})
    return jobs

def stitch(wins, gen_dir, total, sr_out=44100):
    import soundfile as sf, scipy.signal as ss
    out = np.zeros(int((total + 3) * sr_out)); xf = int(XF * sr_out)
    for i, w in enumerate(wins):
        p = os.path.join(gen_dir, w['id'] + '.wav')
        if not os.path.exists(p): continue
        a, sr = sf.read(p); a = a if a.ndim == 1 else a.mean(1)
        a = ss.resample_poly(a, 441, 320) if sr == 32000 else a
        a = a / (np.sqrt(np.mean(a ** 2)) + 1e-9) * 0.1  # every window at the same RMS, so seams do not jump
        env = np.ones(len(a)); k = min(xf, len(a) // 3)
        if i > 0 and wins[i - 1]['section'] == w['section'] or i > 0: env[:k] = np.sin(np.linspace(0, np.pi / 2, k)) ** 2
        env[-k:] = np.minimum(env[-k:], np.cos(np.linspace(0, np.pi / 2, k)) ** 2)
        s0 = int(w['t0'] * sr_out); n = min(len(a), len(out) - s0); out[s0:s0 + n] += (a * env)[:n]
    return out

def critic(wins, gen_dir):
    """Music critic: CLAP hears the middle 10 s of every window; a window that sounds more like singing, drums or noise
    than like calm instrumental music is dropped (stitch() then leaves the synth sketch's place empty, and the caller fills it)."""
    import torch, soundfile as sf, scipy.signal as ss
    from transformers import ClapModel, ClapProcessor
    m = ClapModel.from_pretrained("laion/larger_clap_general").eval(); p = ClapProcessor.from_pretrained("laion/larger_clap_general")
    texts = ['soft calm instrumental background music', 'a person singing', 'loud drums and percussion', 'harsh noise or static']
    out = {}
    for w in wins:
        f = os.path.join(gen_dir, w['id'] + '.wav')
        if not os.path.exists(f): continue
        a, sr = sf.read(f); a = ss.resample_poly(a, 3, 2).astype(np.float32) if sr == 32000 else a.astype(np.float32)
        c0 = max(0, len(a) // 2 - 240000); seg = a[c0:c0 + 480000]
        if len(seg) < 48000: continue
        with torch.no_grad():
            o = m(**p(text=texts, audio=[seg], sampling_rate=48000, return_tensors='pt', padding=True))
        s = torch.nn.functional.cosine_similarity(o.audio_embeds, o.text_embeds).tolist()
        out[w['id']] = {'calm': round(s[0], 3), 'worst': texts[1 + int(np.argmax(s[1:]))], 'worst_sim': round(max(s[1:]), 3), 'drop': max(s[1:]) > s[0]}
    return out
