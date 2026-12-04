"""Inspector: checks what a finished video actually contains, before anyone watches it.

  python inspect.py WORKDIR [--video PATH] [--out DIR]

It works from the shipped file (the mp4), not from what the pipeline meant to make:
  1. sync    the narration inside the mp4 vs narration.wav, at the start, middle and end (offset and drift)
  2. voice   per beat: pitch movement (monotone check), speech rate, internal silences, level jumps,
             plus a lint of the spoken text (respelled letters, code read out symbol by symbol, toy metaphors)
  3. bed     residual = mp4 audio minus the narration (fitted gain per second) = everything that is not the voice.
             In the residual: crackle (broadband clicks), hiss in the speech gaps, energy above 8 kHz, sub-bass
  4. events  every audible onset in the residual, matched to the cue sheet and to what is on screen;
             an onset with no cue and no visual event is a "random sound"
  5. picture black or frozen stretches, length match, and a contact sheet of the frame at every sound
Writes OUT/report.md, OUT/report.json, OUT/spectro.png, OUT/cues.jpg. Exit code 1 if any check fails.
Run it with a Python that has numpy, scipy, soundfile, matplotlib, PIL and librosa. Do not put studio/ on
sys.path: studio/coverage.py shadows the coverage package that numba (librosa) imports."""
import json, os, re, subprocess, sys
import numpy as np, scipy.signal as ss, soundfile as sf

SR = 22050
A = sys.argv[1:]
D = os.path.abspath(A[0])
OUT = os.path.abspath(A[A.index('--out') + 1]) if '--out' in A else os.path.join(D, 'qa')
os.makedirs(OUT, exist_ok=True)

def find_video():
    if '--video' in A: return os.path.abspath(A[A.index('--video') + 1])
    sc = os.path.join(D, 'score'); c = [os.path.join(sc, f) for f in os.listdir(sc) if f.endswith('.mp4')] if os.path.isdir(sc) else []
    return max(c, key=os.path.getmtime) if c else os.path.join(D, 'video.mp4')

VIDEO = find_video()
db = lambda x: 10 * np.log10(np.maximum(x, 1e-20))
checks = []; info = {}
def check(name, ok, value, target, note='', warn=False):
    checks.append({'check': name, 'ok': bool(ok), 'value': value, 'target': target, 'note': note, 'warn': warn})

def load_audio_from(path):
    tmp = os.path.join(OUT, '_a.wav')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', path, '-vn', '-ac', '1', '-ar', str(SR), tmp], check=True)
    x, _ = sf.read(tmp); os.remove(tmp); return x

def load_wav(path):
    x, sr = sf.read(path); x = x if x.ndim == 1 else x.mean(1)
    return ss.resample_poly(x, SR, sr) if sr != SR else x

mix = load_audio_from(VIDEO)
voice = load_wav(os.path.join(D, 'narration.wav'))
_vs = os.path.join(os.path.dirname(VIDEO), 'voice.wav')
if os.path.exists(_vs): voice = load_wav(_vs)  # the voice as mixed (levelled per beat), when the engine wrote it
timing = json.load(open(os.path.join(D, 'timing.json')))
script = json.load(open(os.path.join(D, 'script.json')))
events = json.load(open(os.path.join(D, 'events.json'))) if os.path.exists(os.path.join(D, 'events.json')) else []
starts = np.cumsum([0] + [b['dur'] for b in timing])[:-1]
words = [(b['id'], w[0], s + w[1], s + w[1] + w[2]) for b, s in zip(timing, starts) for w in b['words']]

# ---------------------------------------------------------------- 1. sync
def env(x, rate=200):
    h = SR // rate; n = len(x) // h
    return np.sqrt((x[:n * h].reshape(n, h) ** 2).mean(1))

def offset_at(t0, span=30.0, rate=200):
    a = env(mix[int(t0 * SR):int((t0 + span) * SR)], rate); b = env(voice[int(t0 * SR):int((t0 + span) * SR)], rate)
    n = min(len(a), len(b)); a, b = a[:n] - a[:n].mean(), b[:n] - b[:n].mean()
    c = ss.correlate(a, b, 'full'); lag = np.argmax(c) - (n - 1)
    return round(lag / rate * 1000)  # ms; positive = the mp4's voice is late

total = len(voice) / SR
offs = [offset_at(t) for t in (2.0, max(2.0, total / 2 - 15), max(2.0, total - 35))]
info['sync_ms'] = offs
check('voice in sync with picture (start, middle, end)', max(abs(o) for o in offs) <= 40 and abs(offs[-1] - offs[0]) <= 20, offs, 'within 40 ms, drift under 20 ms')
vdur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', VIDEO], capture_output=True, text=True).stdout)
check('video length matches narration', abs(vdur - total) < 1.5, round(vdur - total, 2), 'within 1.5 s')

# drawing timed to words: every W(beat, 'word', from) in scene.js must find its word in what the voice said
sj = os.path.join(D, 'scene.js'); miss = []; nanch = 0
if os.path.exists(sj):
    NUMW = {'zero': '0', 'one': '1', 'two': '2', 'three': '3', 'four': '4', 'five': '5', 'six': '6', 'seven': '7', 'eight': '8', 'nine': '9', 'ten': '10', 'twelve': '12', 'sixteen': '16', 'twenty': '20', 'thirty': '30', 'forty': '40'}
    nrm = lambda x: (lambda y: NUMW.get(y, y))(re.sub(r'[^a-z0-9]', '', x.lower()))
    TB = {b['id']: b for b in timing}; ids = set(TB); cur = {}
    for m in re.finditer(r"(\b\w+)\s*=\s*'([a-z0-9-]+)'|W\(\s*(\w+)\s*,\s*'([^']+)'\s*(?:,\s*([0-9.]+))?", open(sj).read()):
        if m.group(1) and m.group(2) in ids: cur[m.group(1)] = m.group(2); continue
        if not m.group(3) or cur.get(m.group(3)) not in TB: continue
        B = TB[cur[m.group(3)]]; f0 = float(m.group(5) or 0); tg = [nrm(x) for x in m.group(4).split('|')]; nanch += 1
        if not any(w[1] / B['dur'] + 1e-6 >= f0 and any(nrm(w[0]).startswith(t) for t in tg) for w in B['words']): miss.append(f"{B['id']}:{m.group(4)}@{f0}")
check('every drawing finds its spoken word', len(miss) == 0, f'{len(miss)} of {nanch} missing', 'all found', ', '.join(miss[:8]))

# ---------------------------------------------------------------- 2. voice
import librosa
f0, vflag, _ = librosa.pyin(voice, fmin=60, fmax=300, sr=SR, frame_length=1024, hop_length=256)
ft = np.arange(len(f0)) * 256 / SR
spoken = {b['id']: b.get('spoken') or b['text'] for b in script['beats']}
LETTERS = r"\b(ay|bee|dee|ee|ef|gee|aitch|eye|jay|kay|el|em|en|oh|pee|cue|ar|ess|tee|vee|double you|ex|zee|zed)\b"
CODEY = r"\b(equals|semicolon|open brace|close brace|colon colon|ampersand|asterisk|star|open paren|close paren|angle bracket)\b"
TOY = r"\b(arrow|arrows|box|boxes)\b"
beats = []
for b, s in zip(timing, starts):
    m = (ft >= s) & (ft < s + b['dur']) & vflag & np.isfinite(f0)
    st = 12 * np.log2(f0[m] / np.median(f0[m])) if m.sum() > 20 else np.array([0.0])
    seg = voice[int(s * SR):int((s + b['dur']) * SR)]
    e = env(seg, 100); act = e > e.max() * 0.03 if len(e) else np.array([False])
    # longest internal silence between the first and last word
    gaps = [b['words'][i + 1][1] - (b['words'][i][1] + b['words'][i][2]) for i in range(len(b['words']) - 1)]
    txt = spoken.get(b['id'], '')
    pauses_asked = sum(float(p) for p in re.findall(r'\[pause ([0-9.]+)\]', txt))
    nw = len(b['words']); talk = max(0.5, sum(w[2] for w in b['words']))
    beats.append({'beat': b['id'], 'start': round(float(s), 2), 'range_st': round(float(np.percentile(st, 90) - np.percentile(st, 10)), 1),
                  'wpm': round(nw / max(1e-3, b['dur']) * 60), 'max_gap': round(max(gaps) if gaps else 0, 2), 'pause_asked': pauses_asked,
                  'lufs_ish': round(float(db((e[act] ** 2).mean())), 1) if len(e) and act.any() else -99,
                  'letters': re.findall(LETTERS, txt.lower()), 'codey': re.findall(CODEY, txt.lower()), 'toy': re.findall(TOY, txt.lower())})
rng = np.array([b['range_st'] for b in beats]); lv = np.array([b['lufs_ish'] for b in beats])
flat = [b['beat'] for b in beats if b['range_st'] < 4.0]
check('voice pitch moves (not monotone)', len(flat) <= len(beats) * 0.1, f'median {np.median(rng):.1f} st, {len(flat)} flat beats', 'p10 to p90 range of 4 semitones or more per beat', ', '.join(flat[:8]))
jumps = [beats[i]['beat'] for i in range(1, len(beats)) if abs(lv[i] - lv[i - 1]) > 4]
check('no level jumps between beats', len(jumps) == 0, jumps[:8], 'under 4 dB from one beat to the next')
holes = [f"{b['beat']} {b['max_gap']}s" for b in beats if b['max_gap'] > b['pause_asked'] + 1.2]
check('no unexplained silences inside a beat', len(holes) == 0, holes[:8], 'no gap over 1.2 s beyond a [pause]')
nl = sum(len(b['letters']) for b in beats); nc = sum(len(b['codey']) for b in beats); nt = sum(len(b['toy']) for b in beats)
mins = total / 60
check('spoken text: respelled letters', nl / mins <= 1.0, f'{nl} ({nl / mins:.1f}/min)', 'at most 1 per minute', ', '.join(sorted({x for b in beats for x in b['letters']})))
check('spoken text: code read symbol by symbol', nc / mins <= 0.5, f'{nc} ({nc / mins:.1f}/min)', 'at most 1 every 2 minutes', ', '.join(sorted({x for b in beats for x in b['codey']})))
check('spoken text: toy metaphors (box, arrow)', nt / mins <= 1.0, f'{nt} ({nt / mins:.1f}/min)', 'at most 1 per minute')
# the variable letter "a" said as the article "uh": a letter is about 0.25 s or more, the article about 0.1 s
VAR_BEFORE = r"(called|pointer|vector|string|object|struct|equals|of|from|overwrite|set|copy|move|reference)"
short = []
for bt in timing:
    txt = spoken.get(bt['id'], '').lower()
    want = len(re.findall(VAR_BEFORE + r"\s+a\b(?!\s+(new|brand|big|second|string|vector|pointer|struct|function|copy|block|reference|million|hundred|raw|unique|shared|type|class|member|char|int|double))", txt)) + len(re.findall(r"\ba's\b", txt))
    heard = [w for w in bt['words'] if re.sub(r"[^a-z']", '', w[0].lower()) in ("a", "a's")]
    if want and heard:
        longest = sorted(w[2] for w in heard)[-want:]
        short += [f"{bt['id']} {d:.2f}s" for d in longest if d < 0.15]
check('variable a said as a letter, not "uh"', len(short) == 0, short[:8], 'each variable a lasts 0.15 s or more (the article is about 0.10 s)')
# words the voice skipped or garbled: the spoken line vs what Whisper heard, runs of 3+ words missing
import difflib
NUM = {'0': 'zero', '1': 'one', '2': 'two', '3': 'three', '4': 'four', '5': 'five', '6': 'six', '7': 'seven', '8': 'eight', '9': 'nine', '10': 'ten', '42': 'fortytwo', '24': 'twentyfour', '16': 'sixteen'}
tk = lambda x: [NUM.get(w, w) for w in re.findall(r"[a-z0-9']+", re.sub(r'\[pause [0-9.]+\]', ' ', x.lower()).replace('+', ' plus'))]
dropped = []
for bt in timing:
    sp_ = tk(spoken.get(bt['id'], '')); hd = tk(' '.join(w[0] for w in bt['words']))
    ch = lambda T: ''.join(''.join(NUM.get(c, c) for c in w) if any(c.isdigit() for c in w) else w for w in T).replace("'", '')
    A_, H_ = ch(sp_), ch(hd)  # letters only: "R A I I" == "RAII", "two b zero" == "2B0"
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, A_, H_, autojunk=False).get_opcodes():
        if op in ('delete', 'replace') and i2 - i1 >= 14 and (j2 - j1) < (i2 - i1) / 2: dropped.append(f"{bt['id']}: '{A_[i1:i2]}'")
check('no words skipped by the voice', len(dropped) == 0, len(dropped), 'no run of 3+ script words missing', ' | '.join(dropped[:6]))
# every named variable ("string a", "pointer p") must be heard as that noun plus that letter
NOUNS = r"(string|vector|pointer|object|widget|buffer|struct)"
badvar = []
for bt in timing:
    want = re.findall(NOUNS + r"\s+([a-z])\b", spoken.get(bt['id'], '').lower())
    HOMO = {'queue': 'q', 'cue': 'q', 'pee': 'p', 'pea': 'p', 'bee': 'b', 'be': 'b', 'see': 'c', 'sea': 'c', 'em': 'm', 'are': 'r', 'ar': 'r', 'eye': 'i', 'ex': 'x', 'why': 'y'}
    heard = ' '.join(HOMO.get(re.sub(r'[^a-z]', '', w[0].lower()), w[0].lower()) for w in bt['words'])
    for nn, ll in want:
        if not re.search(nn + r"s?[,.]?\s+" + ll + r"\b", heard): badvar.append(f"{bt['id']}: {nn} {ll}")
check('named variables heard as letters', len(badvar) <= 1, len(badvar), 'at most 1 miss', ', '.join(badvar[:8]))
check('speech rate', 120 <= np.median([b['wpm'] for b in beats]) <= 175, int(np.median([b['wpm'] for b in beats])), '120 to 175 words per minute')

# ---------------------------------------------------------------- 3. bed: residual = mp4 audio minus the voice
n = min(len(mix), len(voice)); m_, v_ = mix[:n], voice[:n]
SD = os.path.dirname(VIDEO); stems = [os.path.join(SD, f) for f in ('stem-music.wav', 'stem-bed.wav', 'stem-fx.wav')]
if all(os.path.exists(x) for x in stems) and os.path.exists(os.path.join(SD, 'voice.wav')):
    # the engine's own stems: exact, no subtraction error. Scaled to the mp4 by the voice stem's fitted gain.
    vs = load_wav(os.path.join(SD, 'voice.wav'))[:n]; vs = np.pad(vs, (0, n - len(vs)))
    g = float(m_ @ vs / (vs @ vs)); v_ = vs * g
    res = sum(np.pad(load_wav(x)[:n], (0, max(0, n - len(load_wav(x)[:n])))) for x in stems) * g
    info['bed_from'] = 'stems'
    bedonly = np.pad(load_wav(stems[1])[:n], (0, max(0, n - len(load_wav(stems[1])[:n])))) * g
else:
    res = np.zeros(n); blk = SR; bedonly = None
    for i in range(0, n, blk):
        a, b = m_[i:i + blk], v_[i:i + blk]
        gg = float(a @ b / (b @ b)) if b @ b > 1e-6 else 0.0
        res[i:i + blk] = a - gg * b
    info['bed_from'] = 'residual'
sf.write(os.path.join(OUT, 'residual.wav'), res.astype(np.float32), SR)
# if the mix processed the voice (EQ, compression), the subtraction leaves voice behind and the bed checks below are void
ev, er = env(v_, 50), env(res, 50); leak = float(np.corrcoef(ev, er)[0, 1])
info['voice_leak'] = round(leak, 2)
check('residual is clean of voice (bed checks are valid)', leak < 0.5, round(leak, 2), 'correlation with the voice under 0.5', 'if NO, the bed and event checks are not reliable for this file')
speech = np.zeros(n, bool)
for _, _, a, e in words: speech[int(a * SR):int(e * SR)] = True
f, t, S = ss.stft(res, SR, nperseg=1024, noverlap=1024 - 220); P = np.abs(S) ** 2 + 1e-14
fi = np.clip((t * SR).astype(int), 0, n - 1); gap = ~speech[fi]
vl = db((v_[speech] ** 2).mean())
hi = P[f > 7000].sum(0); lo = P[(f > 200) & (f < 4000)].sum(0); tot = P.sum(0)
# crackle: a frame whose >7 kHz energy jumps 12 dB over its neighbourhood median, and is broadband (flat)
med = ss.medfilt(db(hi), 21); jump = db(hi) - med
flatn = np.exp(np.log(P).mean(0)) / P.mean(0)
crk = (jump > 12) & (db(hi) > vl - 60) & (flatn > 0.05)
crk_per_min = int(crk.sum() / mins)
check('no crackle or clicks in music and effects', crk_per_min <= 6, f'{crk_per_min} per minute', 'at most 6 per minute')
hf_share = float(hi.sum() / tot.sum())
check('music and effects not hissy (energy above 7 kHz)', hf_share < 0.02, f'{hf_share * 100:.1f}%', 'under 2% of their energy')
sub = float(P[f < 80].sum() / tot.sum())
check('no rumble (energy below 80 Hz)', sub < 0.15, f'{sub * 100:.1f}%', 'under 15%')
bed_gap = db((res[~speech] ** 2).mean()) - vl; bed_sp = db((res[speech] ** 2).mean()) - vl
check('music in the gaps sits under the voice', bed_gap < -12, f'{bed_gap:.1f} dB', 'at least 12 dB under the voice level')
check('music under speech leaves room', bed_sp < -20, f'{bed_sp:.1f} dB', 'at least 20 dB under the voice')
gflat = float(np.median(flatn[gap])) if gap.any() else 0
if bedonly is not None:
    pb = db((bedonly[speech] ** 2).mean()) - vl
    check('pencil texture stays low', pb < -30, f'{pb:.1f} dB', 'at least 30 dB under the voice')
check('gaps are not hiss (spectral flatness)', gflat < 0.2, round(gflat, 3), 'flatness under 0.2 (1 = white noise)')

# ---------------------------------------------------------------- 4. events: audible onsets in the residual
fxp = os.path.join(os.path.dirname(VIDEO), 'stem-fx.wav'); src = 'residual'
if os.path.exists(fxp):  # stems exist: effects are judged on their own stem, music notes are not "sounds"
    fx = load_wav(fxp)[:n]; _, _, Sf = ss.stft(fx, SR, nperseg=1024, noverlap=1024 - 220); Pf = np.abs(Sf) ** 2 + 1e-14
    lo, hi, tot = Pf[(f > 200) & (f < 4000)].sum(0), Pf[f > 7000].sum(0), Pf.sum(0); src = 'stem-fx'
info['events_from'] = src
flux = np.maximum(0, np.diff(db(lo + hi), prepend=db(lo + hi)[0]))
srcx = fx if src == 'stem-fx' else res  # frame level in the time domain, same scale as the voice level vl
fr_ = np.array([np.mean(srcx[max(0, int(tt * SR) - 220):int(tt * SR) + 1100] ** 2) for tt in t]) + 1e-20  # the attack can sit up to 46 ms after the frame time
lvl = db(fr_) - vl
pk, _ = ss.find_peaks(flux, height=10, distance=int(0.25 * SR / 220))
pk = [p for p in pk if lvl[p] > (-50 if src == 'stem-fx' else -30)]  # soft notes sit about 28 dB under the voice
cues = []
sc = os.path.join(os.path.dirname(VIDEO), 'score.json')
if os.path.exists(sc): cues = [(c['t'], c['sound']) for c in json.load(open(sc)).get('cues', [])]
vis = [e['t'] for e in events]
rows = []; random = 0
for p in pk:
    tt = float(t[p]); c = min(cues, key=lambda c: abs(c[0] - tt)) if cues else None
    vv = min(vis, key=lambda v: abs(v - tt)) if vis else None
    w = min(words, key=lambda w: abs(w[2] - tt))
    why = c[1] if c and abs(c[0] - tt) < 0.35 else None
    if why is None and not (vv is not None and abs(vv - tt) < 0.35): random += 1
    rows.append({'t': round(tt, 2), 'level_db': round(float(lvl[p]), 1), 'cue': why, 'visual_dt': round(vv - tt, 2) if vv is not None else None, 'word': w[1], 'beat': w[0]})
info['onsets'] = rows
check('every audible sound has a reason (a cue or something on screen)', random <= mins * 0.5, f'{random} unexplained of {len(rows)}', 'at most 1 every 2 minutes',
      ', '.join(f"{r['t']}s" for r in rows if r['cue'] is None and (r['visual_dt'] is None or abs(r['visual_dt']) >= 0.35))[:200])
mis = [f"{c[1]}@{c[0]:.1f}" for c in cues if not any(abs(r['t'] - c[0]) < 0.35 for r in rows)]
info['cues_not_heard'] = mis
loud = [r for r in rows if r['level_db'] > -6]
check('no sound louder than the voice', len(loud) == 0, [f"{r['t']}s {r['level_db']}dB" for r in loud][:6], 'every onset under the voice level')

# ---------------------------------------------------------------- 5. picture
bl = subprocess.run(['ffmpeg', '-v', 'info', '-i', VIDEO, '-vf', 'blackdetect=d=0.5:pix_th=0.05,freezedetect=n=0.001:d=12', '-an', '-f', 'null', '-'], capture_output=True, text=True).stderr
blacks = re.findall(r'black_start:([0-9.]+)', bl); frozen = re.findall(r'freeze_start: ([0-9.]+)', bl)
check('no black stretches', len(blacks) == 0, blacks[:5], 'none over 0.5 s')
check('picture never frozen for 12 s+', len(frozen) == 0, frozen[:5], 'none', 'warning only: look at these boards', warn=True)

# contact sheet: the frame at every onset, labelled, so the sound can be judged against the picture
from PIL import Image, ImageDraw
th = []
for r in rows[:48]:
    fp = os.path.join(OUT, '_f.jpg')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(r['t']), '-i', VIDEO, '-frames:v', '1', '-vf', 'scale=480:-1', fp], check=True)
    im = Image.open(fp).convert('RGB'); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 480, 34], fill=(0, 0, 0)); d.text((6, 4), f"{r['t']:.1f}s  {r['cue'] or 'NO CUE'}  '{r['word']}'  vis {r['visual_dt']}", fill=(255, 255, 0))
    th.append(im)
if th:
    w, h = th[0].size; cols = 4; sheet = Image.new('RGB', (w * cols, h * ((len(th) + cols - 1) // cols)), 'white')
    for i, im in enumerate(th): sheet.paste(im, ((i % cols) * w, (i // cols) * h))
    sheet.save(os.path.join(OUT, 'cues.jpg'), quality=80)
    os.remove(os.path.join(OUT, '_f.jpg'))

# spectrogram of the residual, one row per 2 minutes, onsets marked
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
rowsN = int(np.ceil(total / 120)); fig, ax = plt.subplots(rowsN, 1, figsize=(18, 2.4 * rowsN), squeeze=False)
for k in range(rowsN):
    sel = (t >= k * 120) & (t < (k + 1) * 120)
    ax[k, 0].pcolormesh(t[sel], f, db(P[:, sel]), vmin=vl - 90, vmax=vl, shading='auto', cmap='magma'); ax[k, 0].set_ylim(0, 11000)
    for r in rows:
        if k * 120 <= r['t'] < (k + 1) * 120: ax[k, 0].axvline(r['t'], color='lime' if r['cue'] else 'red', lw=0.8)
    ax[k, 0].set_ylabel(f'{k * 2}-{k * 2 + 2} min')
ax[0, 0].set_title('everything except the voice (green line = a planned cue, red = no cue)')
plt.tight_layout(); plt.savefig(os.path.join(OUT, 'spectro.png'), dpi=55)

# ---------------------------------------------------------------- report
ok = all(c['ok'] or c.get('warn') for c in checks)
json.dump({'video': VIDEO, 'pass': ok, 'checks': checks, 'beats': beats, **info}, open(os.path.join(OUT, 'report.json'), 'w'), indent=1)
L = [f"# Inspection: {os.path.basename(D)}", f"video: {VIDEO}", f"verdict: {'PASS' if ok else 'FAIL'}", '', '| check | ok | value | target | note |', '|---|---|---|---|---|']
L += [f"| {c['check']} | {'yes' if c['ok'] else ('warn' if c.get('warn') else 'NO')} | {c['value']} | {c['target']} | {c['note']} |" for c in checks]
open(os.path.join(OUT, 'report.md'), 'w').write('\n'.join(L) + '\n')
print('\n'.join(L))
sys.exit(0 if ok else 1)
