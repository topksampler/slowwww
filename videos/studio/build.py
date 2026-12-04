#!/usr/bin/env python3
"""Explainer studio build: script.json + scene.js (+ camera.json, look.json, sound.json) -> video.

  python3 build.py WORKDIR storyboard   # voice, stills for every beat, checks, storyboard.png
  python3 build.py WORKDIR video        # everything above + frames, sound, mix, captions, video.mp4
  python3 build.py WORKDIR remix        # only sound + mix, remuxed onto the existing video.mp4 (video stream copied)

Sound: with genome.json + surprise.json (from variety.py) the music and SFX come from the genome; without them
the old fixed bed (76 bpm lo-fi electric piano, pencil bed, sine taps) plays, so old episodes build as before.
"""
import sys, os, json, hashlib, subprocess, wave
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import softaudio as sa

def sh(*a): subprocess.run(a, check=True)
def rd(d, f, default=None):
    p = os.path.join(d, f)
    return json.load(open(p)) if os.path.exists(p) else default

# ---------- voice ----------
def voice(d, script):
    cache = os.path.join(d, 'voice'); os.makedirs(cache, exist_ok=True)
    v = script.get('voice', {}); name = v.get('name', 'en-US-AndrewNeural'); rate = v.get('rate', '+0%')
    timing = []
    eng = v.get('engine', 'edge')
    if eng != 'edge':  # open models: batch every missing beat into one run so the model loads once
        jobs = []
        for b in script['beats']:
            say = b.get('spoken') or b['text']  # Score's Diction writes 'spoken' (code and math as words); the written text stays for captions
            key = hashlib.sha1(f"{eng}|{name}|{v.get('ref_audio')}|{b.get('tone')}|{say}|{b.get('take', 0)}".encode()).hexdigest()[:12]; b['_base'] = os.path.join(cache, key)
            if not os.path.exists(b['_base'] + '.json'): jobs.append({'text': say, 'out': b['_base'], 'tone': b.get('tone')})
        if jobs:
            jf = os.path.join(cache, 'jobs.json'); json.dump({'engine': eng, 'voice': name, 'ref_audio': v.get('ref_audio'), 'ref_text': v.get('ref_text'), 'scene': v.get('scene'), 'jobs': jobs}, open(jf, 'w'))
            sh(os.environ.get('TTS_PY', '/tmp/claude-0/tts/venv/bin/python'), os.path.join(HERE, 'tts_open.py'), jf)
    for b in script['beats']:
        key = hashlib.sha1(f"{name}|{rate}|{b['text']}".encode()).hexdigest()[:12]
        base = b.pop('_base', None) or os.path.join(cache, key)
        if not os.path.exists(base + '.json'):
            for attempt in range(4):  # the TTS service fails now and then; retry with backoff
                if subprocess.run(['python3', os.path.join(HERE, 'tts.py'), b['text'], base, name, rate], capture_output=True).returncode == 0: break
                import time; time.sleep(2 ** attempt)
            else: raise SystemExit(f"TTS failed 4 times for beat {b['id']}")
        dur = float(subprocess.check_output(['ffprobe', '-v', 'quiet', '-show_entries', 'format=duration', '-of', 'csv=p=0', base + '.mp3']))
        timing.append({'id': b['id'], 'dur': round(dur + b.get('pause', 0.6), 3), 'words': json.load(open(base + '.json')), 'audio': base + '.mp3'})
    json.dump(timing, open(os.path.join(d, 'timing.json'), 'w'))
    ins, parts = [], []
    for i, t in enumerate(timing):
        ins += ['-i', t['audio']]; parts.append(f'[{i}:a]aformat=sample_rates=44100:channel_layouts=mono,apad=whole_dur={t["dur"]}[a{i}]')
    f = ';'.join(parts) + ';' + ''.join(f'[a{i}]' for i in range(len(timing))) + f'concat=n={len(timing)}:v=0:a=1[out]'
    sh('ffmpeg', '-y', '-v', 'error', *ins, '-filter_complex', f, '-map', '[out]', os.path.join(d, 'narration.wav'))
    return timing

# ---------- voice QA: did the model say the script? (open TTS models sometimes babble or loop) ----------
NUMW = {'0': 'zero', '1': 'one', '2': 'two', '3': 'three', '4': 'four', '5': 'five', '6': 'six', '7': 'seven', '8': 'eight', '9': 'nine', '10': 'ten', '12': 'twelve', '16': 'sixteen', '20': 'twenty'}
def voice_flags(script, timing):
    import re, difflib
    tok = lambda x: [NUMW.get(w, w) for w in re.findall(r"[a-z0-9]+", re.sub(r'\[pause[^\]]*\]', '', x.lower()))]
    S = {b['id']: b for b in script['beats']}; out = []
    for t in timing:
        line = S[t['id']].get('spoken') or S[t['id']]['text']
        try:
            sys.path.insert(0, os.path.join(HERE, 'score')); import diction as _D; r = _D.similarity(line, ' '.join(w[0] for w in t['words'])); a = _D._toks(line)
        except Exception:
            a = tok(line); h = tok(' '.join(w[0] for w in t['words'])); r = difflib.SequenceMatcher(None, a, h).ratio()
        if r < 0.8 or t['dur'] > len(a) / 2.4 * 1.6 + 2: out.append({'beat': t['id'], 'sim': round(r, 2), 'dur': t['dur'], 'heard': ' '.join(w[0] for w in t['words'])[:160]})
    return out

# ---------- captions ----------
def srt(d, timing):
    def ts(s): h, r = divmod(s, 3600); m, s2 = divmod(r, 60); return f"{int(h):02}:{int(m):02}:{int(s2):02},{int((s2 % 1) * 1000):03}"
    out, n, start = [], 1, 0.0
    for t in timing:
        w = t['words']; i = 0
        while i < len(w):
            chunk = w[i:i + 7]; a = start + chunk[0][1]; b = start + chunk[-1][1] + chunk[-1][2] + 0.15
            out.append(f"{n}\n{ts(a)} --> {ts(b)}\n{' '.join(x[0] for x in chunk)}\n"); n += 1; i += 7
        start += t['dur']
    open(os.path.join(d, 'captions.srt'), 'w').write('\n'.join(out))

# ---------- storyboard ----------
def storyboard(d, script):
    from PIL import Image, ImageDraw, ImageFont
    stills = sorted(f for f in os.listdir(os.path.join(d, 'stills')) if f.endswith('.jpg'))
    cw, ch, th = 640, 360, 70; cols = 3; rows = (len(stills) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * cw, rows * (ch + th)), '#111')
    try: font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 17)
    except Exception: font = ImageFont.load_default()
    dr = ImageDraw.Draw(sheet)
    for i, f in enumerate(stills):
        im = Image.open(os.path.join(d, 'stills', f)).resize((cw, ch)); x, y = (i % cols) * cw, (i // cols) * (ch + th)
        sheet.paste(im, (x, y)); text = f"{i + 1}. {script['beats'][i]['text']}"
        words, lines, cur = text.split(), [], ''
        for wd in words:
            if len(cur) + len(wd) > 62: lines.append(cur); cur = wd
            else: cur = (cur + ' ' + wd).strip()
        lines.append(cur)
        for j, l in enumerate(lines[:3]): dr.text((x + 10, y + ch + 6 + j * 21), l, fill='#ddd', font=font)
    sheet.save(os.path.join(d, 'storyboard.png'))

# ---------- sound ----------
def resolve(S, timing):
    """surprise.json events -> absolute times from beat + offset (so breaks stay on their words after a re-voice)."""
    starts = np.concatenate([[0], np.cumsum([t['dur'] for t in timing])[:-1]]); idx = {t['id']: i for i, t in enumerate(timing)}; out = []
    for e in (S or {}).get('events', []):
        e = dict(e)
        if e.get('beat') in idx: e['t'] = float(starts[idx[e['beat']]] + e.get('offset', 0))
        if e['kind'] == 'drop': e['silence_at'] = e['t']; e['thin_from'] = e['t'] - e.get('thin', 3.0); e['return_at'] = e['t'] + e.get('hold', 2.0)
        out.append(e)
    return out

def genome_sfx(G, ev, bus, total, lv, events):
    """Palette SFX: the genome's drawing texture, and reveal notes in its timbre and key (establish / break)."""
    import music as mu
    sx = G['sfx']; rng = np.random.default_rng(G.get('seed', 1) + 99); tim = sx['note_timbre']; scale = sx['note_scale']
    bed = sa.drawing_bed2(ev, total, sx['texture'], gain=0.014 * lv.get('pencil', 1.0), seed=G.get('seed', 1)); bus.x[:len(bed)] += bed[:len(bus.x)]
    lift = next((e for e in events if e['kind'] == 'lift'), None)
    def tr(t): return lift['transpose'] if lift and t >= lift['t'] else 0
    base = len(scale) // 3  # signature degrees count up from here (around A4-D5)
    def play(t, degs, g, up=0, gap=0.12):
        for j, dg in enumerate(degs):  # humanised: pitch +-5 cents, timing +-25 ms, level +-1.5 dB
            m = scale[min(len(scale) - 1, max(0, base + dg))] + up + tr(t)
            gg = 0.035 * g * lv.get('reveal', 1.0) * 10 ** (rng.normal(0, 1.5) / 20) * (0.8 if j == 0 and len(degs) > 1 else 1.0)
            bus.add(t + j * gap + rng.normal(0, 0.012), sa.note2(tim, m, gg, cents=rng.normal(0, 5)))
    for e in events:
        if e['kind'] == 'note':
            g = e.get('gain', 0.55); dg = e.get('degrees', [0, 2]); v = e.get('variant')
            if v == 'signature': play(e['t'] + rng.normal(0, 0.02), dg, g)
            elif v == 'late-octave': play(e['t'] + 0.5, dg, g * 0.9, up=12)
            elif v == 'silent-then-high': play(e['t'] + 0.8, dg[-1:], g, up=12)
            elif v == 'inverted': play(e['t'], dg[::-1], g)
            elif v == 'extra-step': play(e['t'], dg + [dg[-1] + 2], g)
            elif v == 'with-return': play(e['t'], dg, g, up=12, gap=0.16)
        elif e['kind'] == 'flourish':
            k = mu.KEYS.index(G['music']['key']) + tr(e['t']); ch = mu.chord(G['music']['mode'], 0, True)
            mid = mu.place(ch, k, 69); bus.add(e['t'], sa.flourish(tim, mid + [mid[0] + 12], 0.05 * e.get('gain', 0.5), rng=rng))

def sound(d, timing):
    plan = rd(d, 'sound.json', {}); total = sum(t['dur'] for t in timing) + 0.5
    G, S = rd(d, 'genome.json'), rd(d, 'surprise.json')
    if G and S: return sound_genome(d, timing, plan, total, G, resolve(S, timing))
    return sound_legacy(d, timing, plan, total)

def sound_genome(d, timing, plan, total, G, events):
    import music as mu
    ev = rd(d, 'events.json', []); bus = sa.Bus(total); lv = plan.get('levels', {})
    genome_sfx(G, ev, bus, total, lv, events)
    starts = np.concatenate([[0], np.cumsum([t['dur'] for t in timing])[:-1]]); idx = {t['id']: i for i, t in enumerate(timing)}
    T = lambda c: starts[idx[c['beat']]] + c.get('frac', 0) * timing[idx[c['beat']]]['dur']
    for c in plan.get('cues', []):  # notes and chimes are now scheduled by surprise.json; the rest still play
        cue = c['cue']; t = T(c); g = c.get('gain', 1.0)
        if cue == 'boom': bus.add(t, sa.boom(0.15 * g))
        elif cue == 'swoosh': bus.add(t, sa.swoosh(c.get('dur', 0.6), 0.04 * g))
        elif cue == 'paper': bus.add(t, sa.paper(0.05 * g))
    sa.save(os.path.join(d, 'sfx.wav'), sa.fft_filter(sa.reverb(bus.x, 0.3), lo=220), total)
    m = plan.get('music', {})
    secs = [dict(s, t=float(starts[idx[s['beat']]]) if s['beat'] in idx else s.get('t', 0)) for s in G['music'].get('sections', [])]
    x = mu.render(G, total, secs, events) if m.get('on', True) else np.zeros(int(total * sa.SR))
    sa.save(os.path.join(d, 'music.wav'), x, total)
    r = mix_and_check(d, lv)
    r['genome'] = f"{G['music']['label']}, {G['music']['key']} {G['music']['mode']}, {G['music']['bpm']} bpm, {G['sfx']['texture']} + {G['sfx']['note_timbre']}"
    return r

def mix_and_check(d, lv):
    sh('ffmpeg', '-y', '-v', 'error', '-i', os.path.join(d, 'narration.wav'), '-i', os.path.join(d, 'sfx.wav'), '-i', os.path.join(d, 'music.wav'),
       '-filter_complex', sa.MIX.format(mv=1.3 * lv.get('music', 1.0), sv=1.0), '-map', '[out]', '-c:a', 'aac', '-b:a', '192k', os.path.join(d, 'mix.m4a'))
    # onset check: no sudden jumps in the effects track
    w = wave.open(os.path.join(d, 'sfx.wav')); x = np.frombuffer(w.readframes(w.getnframes()), np.int16) / 32768; win = 441
    db = 20 * np.log10(np.sqrt(np.convolve(x ** 2, np.ones(win) / win, 'valid')[::win] + 1e-12)); jump = np.diff(np.maximum(db, -70))
    X = np.abs(np.fft.rfft(x)) ** 2; fq = np.fft.rfftfreq(len(x), 1 / sa.SR); lowpct = 100 * X[fq < 120].sum() / (X.sum() + 1e-12)
    hipct = 100 * X[fq > 8000].sum() / (X.sum() + 1e-12)
    return {'sfx_low_pct': round(float(lowpct), 2), 'sfx_high_pct': round(float(hipct), 2), 'sfx_peak_db': round(float(db.max()), 1), 'sudden_rises': int(((jump > 12) & (db[1:] > -45)).sum())}

def sound_legacy(d, timing, plan, total):
    ev = rd(d, 'events.json', []); bus = sa.Bus(total)
    lv = plan.get('levels', {})
    bed = sa.drawing_bed(ev, total, gain=0.014 * lv.get('pencil', 1.0)); bus.x[:len(bed)] += bed[:len(bus.x)]
    for e in ev:
        if e['k'] == 'cam' and lv.get('camera', 0) > 0: bus.add(e['t'] - 0.1, sa.air(e['d'] + 0.3, 0.02 * lv['camera']))  # off by default: moves were rumbling woofers
    starts = np.concatenate([[0], np.cumsum([t['dur'] for t in timing])[:-1]]); idx = {t['id']: i for i, t in enumerate(timing)}
    T = lambda c: starts[idx[c['beat']]] + c.get('frac', 0) * timing[idx[c['beat']]]['dur']
    k = 0
    for e in ev:
        if e['k'] == 'reveal': bus.add(e['t'], sa.tap(k % 6, 0.035 * lv.get('notes', 1.0), 1.2)); k += 1
    for c in plan.get('cues', []):
        cue = c['cue']; t = T(c); g = c.get('gain', 1.0)
        if cue == 'note': bus.add(t, sa.tap(c.get('idx', 0), 0.035 * g, 1.2))
        elif cue == 'chime': bus.add(t, sa.chime(0.05 * g))
        elif cue == 'boom': bus.add(t, sa.boom(0.15 * g))
        elif cue == 'swoosh': bus.add(t, sa.swoosh(c.get('dur', 0.6), 0.04 * g))
        elif cue == 'paper': bus.add(t, sa.paper(0.05 * g))
    sa.save(os.path.join(d, 'sfx.wav'), sa.fft_filter(sa.reverb(bus.x, 0.3), lo=220), total)  # nothing below ~200 Hz in the effects
    m = plan.get('music', {})
    sa.save(os.path.join(d, 'music.wav'), sa.music(total, bpm=m.get('bpm', 76)) if m.get('on', True) else np.zeros(int(total * sa.SR)), total)
    return mix_and_check(d, lv)

def remix(d):
    """Redo only sound + mix (genome.json / surprise.json if present) and put the new audio on the existing video."""
    timing = rd(d, 'timing.json'); info = rd(d, 'report.json', {}); info.update(sound(d, timing))
    tmp = os.path.join('/tmp/studio-remix', os.path.basename(d) + '.mp4'); os.makedirs(os.path.dirname(tmp), exist_ok=True)
    sh('ffmpeg', '-y', '-v', 'error', '-i', os.path.join(d, 'video.mp4'), '-i', os.path.join(d, 'mix.m4a'), '-map', '0:v:0', '-map', '1:a:0',
       '-c:v', 'copy', '-c:a', 'copy', '-shortest', '-movflags', '+faststart', tmp)
    import shutil; shutil.copy(tmp, os.path.join(d, 'video.mp4'))
    json.dump(info, open(os.path.join(d, 'report.json'), 'w'), indent=1); print(json.dumps(info, indent=1))

def main():
    d, mode = os.path.abspath(sys.argv[1]), sys.argv[2]
    if mode == 'remix': return remix(d)
    # frames live on fast local disk: the project folder is a slow network mount
    fr = os.environ.setdefault('FRAMES_DIR', os.path.join('/tmp/studio-frames', os.path.basename(d)))
    os.makedirs(os.path.dirname(fr), exist_ok=True)
    script = json.load(open(os.path.join(d, 'script.json')))
    timing = voice(d, script); srt(d, timing)
    r = subprocess.run(['node', os.path.join(HERE, 'render.js'), d, '30'] + (['--stills'] if mode == 'storyboard' else []), check=True, capture_output=True, text=True)
    info = json.loads(r.stdout.splitlines()[0]); storyboard(d, script)
    words = sum(len(t['words']) for t in timing); info['minutes'] = round(info['total'] / 60, 2); info['wpm'] = round(words / (info['total'] / 60))
    if mode == 'video':
        info.update(sound(d, timing))
        out = os.path.join(fr + '.mp4')
        sh('ffmpeg', '-y', '-v', 'error', '-framerate', '30', '-i', os.path.join(fr, 'f%05d.jpg'), '-i', os.path.join(d, 'mix.m4a'),
           '-c:v', 'libx264', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-crf', '20', '-c:a', 'copy', '-shortest', '-movflags', '+faststart', out)
        import shutil; shutil.copy(out, os.path.join(d, 'video.mp4'))
    info['checks'] = rd(d, 'checks.json', [])
    info['voice_flags'] = voice_flags(script, timing)  # re-word and re-voice these beats (delete their voice/<key>.json)
    json.dump(info, open(os.path.join(d, 'report.json'), 'w'), indent=1); print(json.dumps(info, indent=1))

if __name__ == '__main__': main()
