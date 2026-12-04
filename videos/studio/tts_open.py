"""Open-model TTS for the studio. Runs inside the venv at /tmp/claude-0/tts (python 3.11, CPU torch).
  python tts_open.py <jobs.json>
jobs.json: {"engine":"chatterbox"|"kokoro", "voice":..., "ref_audio":optional, "jobs":[{"text":..., "out":base, "tone":...}]}
Writes base.mp3 and base.json ([[word, start_s, dur_s], ...], same as tts.py). Models load once for all jobs."""
import sys, json, re, os, subprocess, numpy as np, soundfile as sf, torch
torch.set_num_threads(os.cpu_count())
rng = np.random.default_rng(7)
def phrases(text):
    """Split into speakable phrases, each with the silence that should follow it.
    Space is what makes it sound human: pauses vary with punctuation, and the script can ask for one with [pause 1.2]."""
    out = []
    for chunk in re.split(r'(\[pause [0-9.]+\])', text.strip()):
        mm = re.match(r'\[pause ([0-9.]+)\]', chunk)
        if mm:
            if out: out[-1][1] += float(mm.group(1))
            continue
        # split at sentence ends only: inside a sentence the model's own comma timing sounds more natural than stitched phrases
        for ph in re.findall(r'[^.!?\u2026]+(?:\.\.\.|[.!?\u2026]+)?', chunk):
            ph = ph.strip()
            if len(re.sub(r'\W', '', ph)) == 0: continue
            end = ph[-1]
            gap = {'.': 0.55, '!': 0.6, '?': 0.9}.get(end, 0.35)
            if ph.endswith('...') or end == '\u2026': gap = 0.9
            if len(ph.split()) <= 4: gap += 0.25   # a short punchy line gets room to land
            out.append([ph, gap * rng.uniform(0.85, 1.2)])
    return out

def trim(a, sr, thr=0.01):
    """Cut the model's own leading and trailing silence so our gaps are the real gaps."""
    idx = np.where(np.abs(a) > thr * np.abs(a).max())[0]
    if len(idx) == 0: return a
    return a[max(0, idx[0] - int(0.03 * sr)): idx[-1] + int(0.08 * sr)]

# tone -> (exaggeration, cfg_weight) for chatterbox; speed for kokoro
TONE = {'curious': (0.55, 0.5, 1.0), 'excited': (0.8, 0.35, 1.1), 'careful': (0.4, 0.5, 0.92), 'playful': (0.7, 0.4, 1.05),
        'wow': (0.9, 0.3, 1.0), 'warm': (0.5, 0.5, 0.98), None: (0.6, 0.45, 1.05)}
cfg = json.load(open(sys.argv[1])); eng = cfg.get('engine', 'chatterbox')
if eng == 'chatterbox':
    from chatterbox.tts import ChatterboxTTS
    m = ChatterboxTTS.from_pretrained(device='cpu'); SR = m.sr
    def say(text, tone):
        ex, cw, _ = TONE.get(tone, TONE[None]); parts = []
        kw = {'audio_prompt_path': cfg['ref_audio']} if cfg.get('ref_audio') else {}
        for s, gap in phrases(text):
            a = m.generate(s, exaggeration=ex, cfg_weight=cw, **kw).squeeze(0).numpy()
            parts += [trim(a, SR), np.zeros(int(gap * SR))]
        return np.concatenate(parts)
elif eng == 'higgs':  # GPU on Modal: the whole batch in one remote call, then align locally
    import tempfile
    hj = {k: cfg.get(k) for k in ('scene', 'ref_audio', 'ref_text')}; hj['jobs'] = [{'text': re.sub(r'\[pause [0-9.]+\]', ' ... ', j['text']), 'out': j['out']} for j in cfg['jobs']]
    jf = tempfile.mktemp(suffix='.json'); json.dump(hj, open(jf, 'w'))
    env = dict(os.environ, SSL_CERT_FILE='/root/.ccr/ca-bundle.crt', MODAL_IMAGE_BUILDER_VERSION='2025.06')
    subprocess.run([os.path.join(os.path.dirname(sys.executable), 'modal'), 'run', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'modal_higgs.py'), '--which', 'batch', '--jobs', jf], check=True, env=env)
    SR = None
    def say(text, tone): return None  # audio already written by the batch
else:
    from kokoro import KPipeline
    p = KPipeline(lang_code='a'); SR = 24000
    def say(text, tone): return np.concatenate([x[2] for x in p(text, voice=cfg.get('voice', 'am_puck'), speed=TONE.get(tone, TONE[None])[2])])
from faster_whisper import WhisperModel
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
wm = WhisperModel('small.en', device='cpu', compute_type='int8')
for j in cfg['jobs']:
    if eng != 'higgs':
        a = say(j['text'], j.get('tone')); a = a / (np.abs(a).max() + 1e-9) * 0.9
        sf.write(j['out'] + '.wav', a, SR)
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', j['out'] + '.wav', '-b:a', '160k', j['out'] + '.mp3'], check=True)
    # retime pauses to follow the punctuation (models place them erratically), then align the final take
    import retime as RT
    x, xsr = sf.read(j['out'] + '.wav'); x = x if x.ndim == 1 else x.mean(1)
    segs, _ = wm.transcribe(j['out'] + '.wav', word_timestamps=True)
    w0 = [[w.word.strip(), w.start, w.end - w.start] for sg in segs for w in sg.words]
    if len(w0) > 1: sf.write(j['out'] + '.wav', RT.retime(x, xsr, w0), xsr)
    segs, _ = wm.transcribe(j['out'] + '.wav', word_timestamps=True, vad_filter=True)  # no prompt: it made Whisper invent words in silences
    words = [[w.word.strip(), round(w.start, 3), round(w.end - w.start, 3)] for s in segs for w in s.words]
    json.dump(words, open(j['out'] + '.json', 'w')); os.remove(j['out'] + '.wav'); print('done', j['out'], flush=True)
