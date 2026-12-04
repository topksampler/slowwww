#!/usr/bin/env python3
"""Score conductor: directs the sound team for one episode and keeps the cue sheet.

  python3 conductor.py WORKDIR [--rounds 2] [--no-musicgen] [--fresh] [--out NAME]

Needs WORKDIR/script.json, timing.json, events.json, genome.json, narration.wav (from build.py).
Writes WORKDIR/score/: analysis.json, score.json (cue sheet + report), music/, stems, mix.wav, NAME.mp4 (video with the new mix),
and appends every model call to WORKDIR/costs.jsonl. Run with the TTS venv python (numpy, scipy, soundfile, pyloudnorm, modal).

Order: analyst -> spotter -> placer -> conductor review (DeepSeek) -> foley library -> composer -> mixer -> critic, up to N fix rounds."""
import os, sys, json, subprocess, time, shutil
try: import torch  # load torch (CLAP) before the big audio arrays exist; loaded late, MKL failed to map libtorch_cpu.so (2026-11-05)
except Exception: pass
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
import llm, spot, compose, mix as M
LIB = os.path.join(HERE, 'library')
MODAL_ENV = dict(os.environ, SSL_CERT_FILE='/root/.ccr/ca-bundle.crt', MODAL_IMAGE_BUILDER_VERSION='2025.06')
MODAL = os.path.join(os.path.dirname(sys.executable), 'modal')
GPU_USD_H = {'A10G': 1.10, 'L40S': 1.95}

REVIEW = """You are the music director of a teaching video. Your sound team proposes a cue sheet. Sounds are a language here: each sound word has one meaning
(%s). A sound that does not mean what it says reads as a glitch to the viewer, and too many sounds tire them.
Read each cue with the line it sits on. Remove any cue whose meaning is not literally true at that moment, or that crowds the line. You may change a cue's sound word to the right one.
Keep the ask/land pairs that make a prediction feel rewarded. Do not add new cues.
JSON: {"remove": [index, ...], "change": [{"index": i, "sound": "..."}], "notes": "one or two sentences on the overall sound of the episode"}"""

def review(cues, script):
    text = {b['id']: b['text'] for b in script['beats']}
    rows = [{'index': i, 'sound': c['sound'], 'word': c['word'], 'line': text.get(c['beat'], '')[:260], 'why': c['why']} for i, c in enumerate(cues)]
    vocab = '; '.join(f'{k} = {m}' for k, (m, _) in spot.VOCAB.items())
    r = llm.chat('conductor-review', REVIEW % vocab, json.dumps(rows), max_tokens=16000)
    rm = set(int(i) for i in r.get('remove', []) if str(i).isdigit() or isinstance(i, int))
    for ch in r.get('change', []):
        if ch.get('sound') in spot.VOCAB and 0 <= int(ch.get('index', -1)) < len(cues): cues[int(ch['index'])]['sound'] = ch['sound']; cues[int(ch['index'])]['why'] += ' (director changed it)'
    kept = [c for i, c in enumerate(cues) if i not in rm]; gone = [dict(c, reason='director removed') for i, c in enumerate(cues) if i in rm]
    return kept, gone, r.get('notes', '')

def foley_library(words):
    """One clip per foley word, chosen once for the whole series: best CLAP match after a DSP check (no sub-bass, no hiss, a clear onset)."""
    os.makedirs(LIB, exist_ok=True); pick = os.path.join(LIB, 'library.json')
    have = json.load(open(pick)) if os.path.exists(pick) else {}
    if all(w in have for w in words): return {w: os.path.join(LIB, have[w]['file']) for w in words}
    gen = os.path.join(LIB, 'candidates'); t0 = time.time()
    if not os.path.exists(os.path.join(gen, 'foley_scores.json')): subprocess.run([MODAL, 'run', os.path.join(HERE, 'modal_foley.py'), '--spec', os.path.join(HERE, 'foley_spec.json'), '--out', gen], check=True, env=MODAL_ENV)
    sc = json.load(open(os.path.join(gen, 'foley_scores.json')))
    if not os.path.exists(pick): llm.log_cost('foley-tangoflux', 'modal-A10G', sc['gpu_seconds'] / 3600 * GPU_USD_H['A10G'], seconds=sc['gpu_seconds'])
    import soundfile as sf
    for w, rows in sc['scores'].items():
        best = None
        for r in rows:
            p = os.path.join(gen, f"{w}-{r['i']}.wav"); a, sr = sf.read(p); a = a if a.ndim == 1 else a.mean(1)
            X = np.abs(np.fft.rfft(a)) ** 2; f = np.fft.rfftfreq(len(a), 1 / sr)
            low = X[f < 150].sum() / (X.sum() + 1e-12); hiss = X[f > 8000].sum() / (X.sum() + 1e-12)
            flat = np.exp(np.mean(np.log(X[1:] + 1e-12))) / (np.mean(X[1:]) + 1e-12)  # spectral flatness: 1 = white noise
            env = np.abs(a); attack = env[:int(0.3 * sr)].max() / (env.max() + 1e-9)
            score = r['clap'] - 0.5 * low - 0.8 * hiss - 0.6 * flat + 0.1 * attack
            r.update(score=round(float(score), 4), low=round(float(low), 3), hiss=round(float(hiss), 3), flat=round(float(flat), 3))
            if best is None or score > best['score']: best = dict(r, file=os.path.relpath(p, LIB))
        have[w] = best
    json.dump(have, open(pick, 'w'), indent=1); json.dump(sc, open(os.path.join(gen, 'foley_scores.json'), 'w'), indent=1)
    return {w: os.path.join(LIB, have[w]['file']) for w in words}

def level_beats(v, timing, sr=44100, max_db=4.0):
    """Higgs voices each beat separately, so one beat can come out a few dB quieter. Pull each beat toward the
    median level of active speech (at most 4 dB), with 80 ms ramps so no step is heard."""
    st = np.cumsum([0] + [b['dur'] for b in timing])[:-1]; lv = []
    for s, b in zip(st, timing):
        x = v[int(s * sr):int((s + b['dur']) * sr)]; f = np.sqrt(np.mean(x[:len(x) // 441 * 441].reshape(-1, 441) ** 2, 1)) if len(x) > 441 else np.array([1e-9])
        act = f[f > f.max() * 0.1] if f.max() > 0 else f; lv.append(20 * np.log10(np.sqrt(np.mean(act ** 2)) + 1e-9))
    med = float(np.median(lv)); g = np.ones(len(v)); r = int(0.08 * sr)
    for s, b, l in zip(st, timing, lv):
        a, e = int(s * sr), min(len(v), int((s + b['dur']) * sr)); g[a:e] = 10 ** (np.clip(med - l, -max_db, max_db) / 20)
    g = M.smooth(g, r)  # O(n) moving average; a long np.convolve here would stall
    return v * g

def music(d, analysis, timing, G, use_gen):
    md = os.path.join(d, 'score', 'music'); os.makedirs(md, exist_ok=True)
    wins, total = compose.windows(analysis, timing, G)
    if not use_gen:
        import music as mu
        st, _ = compose.starts(timing)
        secs = [dict(s, t=float(st[s['beat']]) if s.get('beat') in st else s.get('t', 0)) for s in G['music'].get('sections', [])]
        return mu.render(G, total + 2, secs, []), {'source': 'synth'}
    gen = os.path.join(md, 'gen'); key = json.dumps([(w['id'], w['t0'], w['dur'], w['prompt']) for w in wins])
    stamp = os.path.join(gen, 'key.json')
    if not (os.path.exists(stamp) and open(stamp).read() == key):
        sk = compose.sketch(G, timing, os.path.join(md, 'sketch.wav')); jobs = compose.cut(sk, wins, md)
        jf = os.path.join(md, 'jobs.json'); json.dump(jobs, open(jf, 'w'))
        subprocess.run([MODAL, 'run', os.path.join(HERE, 'modal_music.py'), '--jobs', jf, '--out', gen], check=True, env=MODAL_ENV)
        g = json.load(open(os.path.join(gen, 'music_gpu.json')))
        llm.log_cost('composer-musicgen', 'modal-A10G', g['gpu_seconds'] / 3600 * GPU_USD_H['A10G'], seconds=g['gpu_seconds'], windows=g['n'])
        open(stamp, 'w').write(key)
    crit_p = os.path.join(md, 'critic.json')
    crit = json.load(open(crit_p)) if os.path.exists(crit_p) else compose.critic(wins, gen); json.dump(crit, open(crit_p, 'w'), indent=1)
    keep = [w for w in wins if not crit.get(w['id'], {}).get('drop')]
    return compose.stitch(keep, gen, total), {'source': 'musicgen-melody', 'windows': len(wins), 'dropped_by_critic': [w['id'] for w in wins if w not in keep]}

def main():
    a = sys.argv[1:]; d = os.path.abspath(a[0]); rounds = int(a[a.index('--rounds') + 1]) if '--rounds' in a else 2
    name = a[a.index('--out') + 1] if '--out' in a else 'video-score'
    sd = os.path.join(d, 'score'); os.makedirs(sd, exist_ok=True); llm.COST_LOG = os.path.join(d, 'costs.jsonl')
    rd = lambda f: json.load(open(os.path.join(d, f)))
    script, timing, events, G = rd('script.json'), rd('timing.json'), rd('events.json'), rd('genome.json')
    ap = os.path.join(sd, 'analysis.json')
    if '--fresh' in a and os.path.exists(ap): os.remove(ap)
    analysis = spot.analyse(script, ap)
    cues, dropped, total = spot.place(analysis, timing)
    rv = os.path.join(sd, 'review.json')
    if os.path.exists(rv) and '--fresh' not in a:
        R = json.load(open(rv)); cues = [c for c in cues if [c['beat'], c['sound'], c['word']] not in R['removed']]; notes = R['notes']
    else:
        cues, gone, notes = review(cues, script); dropped += gone
        json.dump({'removed': [[c['beat'], c['sound'], c['word']] for c in gone], 'notes': notes}, open(rv, 'w'), indent=1)
    foley = foley_library(['run', 'place', 'turn', 'fault'])
    mus, minfo = music(d, analysis, timing, G, '--no-musicgen' not in a)
    import soundfile as sf
    voice, sr = sf.read(os.path.join(d, 'narration.wav')); voice = voice if voice.ndim == 1 else voice.mean(1)
    if sr != M.SR:
        import scipy.signal as ss; voice = ss.resample_poly(voice, M.SR, sr)
    lv = {'music': 0, 'fx': 0, 'bed': 0, 'duck': 0}; history = []
    for rnd in range(rounds + 1):
        fx, bed = M.sfx(cues, G, foley, total, events, lv)
        out, st = M.mix(voice, mus, fx, bed, timing, analysis, lv)
        rep, fixes = M.critic(out, st, timing, cues, lv); history.append({'round': rnd, 'levels': dict(lv), 'report': rep, 'fixes': fixes})
        print('round', rnd, json.dumps(rep), [f['why'] for f in fixes], flush=True)
        if not fixes or rnd == rounds: break
        for f in fixes:
            if 'level' in f: lv[f['level']] += f['by']
            if 'move_out_of_words' in f: cues = M.move_out(cues, timing)
            if f.get('thin'): cues = sorted(sorted(cues, key=lambda c: spot.PRIORITY.index(c['sound']))[:int(len(cues) * 0.85)], key=lambda c: c['t'])
    for k in ('music', 'fx', 'bed'): sf.write(os.path.join(sd, f'stem-{k}.wav'), st[k].astype(np.float32), M.SR)
    sf.write(os.path.join(sd, 'mix.wav'), out.astype(np.float32), M.SR)
    json.dump({'cues': cues, 'dropped': dropped, 'director_notes': notes, 'music': minfo, 'rounds': history}, open(os.path.join(sd, 'score.json'), 'w'), indent=1)
    vid = os.path.join(d, 'video.mp4')
    if os.path.exists(vid):
        tmp = os.path.join('/tmp/studio-score', os.path.basename(d) + '-' + name + '.mp4'); os.makedirs(os.path.dirname(tmp), exist_ok=True)
        subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', vid, '-i', os.path.join(sd, 'mix.wav'), '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k',
                        '-shortest', '-movflags', '+faststart', tmp], check=True)
        shutil.copy(tmp, os.path.join(sd, name + '.mp4'))
    costs = [json.loads(l) for l in open(llm.COST_LOG)]
    print('cost so far for this episode: $%.3f' % sum(c['usd'] for c in costs))


MEANING = {'ask': 'a gentle rising two note question chime', 'land': 'a gentle resolving two note chime', 'wrong': 'a soft falling two note tone',
           'recap': 'a soft rising chord arpeggio', 'run': 'soft keyboard typing', 'place': 'a wooden block placed on a desk',
           'turn': 'a page turning', 'fault': 'a dull thud'}
SERIES = os.path.join(HERE, 'series.json')  # series memory: the sound language the viewer has learned, glitch verdicts

def alt_spots(script, analysis, path):
    """A second, hotter spotter run: more proposals for the population to choose from."""
    if os.path.exists(path): return json.load(open(path))
    beats = [{'id': b['id'], 'text': b['text'], 'role': x.get('role'), 'tension': x.get('tension')} for b, x in zip(script['beats'], analysis['beats'] + [{}] * 999)]
    vocab = '\n'.join(f'- {k}: {m}; {w}' for k, (m, w) in spot.VOCAB.items())
    r = llm.chat('spotter-alt', spot.SPOTTER % vocab, json.dumps({'beats': beats}), temperature=0.9, max_tokens=20000)
    json.dump(r.get('cues', []), open(path, 'w'), indent=1); return r.get('cues', [])

def main2():
    import soundfile as sf, listener as LI, render as R, softaudio as sa
    a = sys.argv[1:]; d = os.path.abspath(a[0]); name = a[a.index('--out') + 1] if '--out' in a else 'video-score'
    sd = os.path.join(d, 'score'); os.makedirs(sd, exist_ok=True); llm.COST_LOG = os.path.join(d, 'costs.jsonl')
    rd = lambda f: json.load(open(os.path.join(d, f))); log = lambda *x: print(time.strftime('%H:%M:%S'), *x, flush=True)
    script, timing, events, G = rd('script.json'), rd('timing.json'), rd('events.json'), rd('genome.json')
    series = json.load(open(SERIES)) if os.path.exists(SERIES) else {'lexicon': {'counts': {}, 'pairs': {}}, 'glitch': {}, 'episodes': []}
    # 1. read the lesson: analyst + two spotters (an ensemble of proposals)
    analysis = spot.analyse(script, os.path.join(sd, 'analysis.json'))
    analysis2 = dict(analysis, spots=analysis['spots'] + alt_spots(script, analysis, os.path.join(sd, 'spots-alt.json')))
    cands, dropped, total = spot.candidates(analysis2, timing); log('proposals', len(cands))
    # 2. the director removes proposals whose meaning is false (cached)
    rv = os.path.join(sd, 'review2.json')
    if os.path.exists(rv): R2 = json.load(open(rv))
    else:
        kept, gone, notes = review(cands, script); R2 = {'removed': [c['key'] for c in gone], 'notes': notes, 'changed': {c['key']: c['sound'] for c in kept}}
        json.dump(R2, open(rv, 'w'), indent=1)
    cands = [dict(c, sound=R2.get('changed', {}).get(c['key'], c['sound'])) for c in cands if c['key'] not in R2['removed']]; log('after director', len(cands))
    # 3. instruments: foley library (TangoFlux, picked by CLAP + DSP), tonal words in the episode key
    # --clean (Lalith, 2026-11-05: Ep 0's sparse soft notes worked, generated foley and MusicGen sounded like noise):
    # only soft tonal notes on reveals and recaps, synth music, at most one cue per 30 s
    clean = '--clean' in a; rng = np.random.default_rng(G.get('seed', 1) + 7); T = {}; foley = {}
    for k in (('land', 'recap') if clean else ('ask', 'land', 'wrong', 'recap')): x = M.tonal(k, G, rng); T[k] = x / np.abs(x).max() * M.db(-18)
    if clean: cands = [c for c in cands if c['sound'] in T]
    else:
        foley = foley_library(['run', 'place', 'turn', 'fault'])
        for k in ('run', 'place', 'turn', 'fault'): T[k] = M.load_foley(foley[k]) * M.db(-18)
    # 4. antibodies: the glitch hunter hears every sound word once over the real bed
    bed = sa.drawing_bed2(events, total, G['sfx']['texture'], gain=0.014, seed=G.get('seed', 1)); bed = M.hp(bed, 200)
    if not all(k in series['glitch'] for k in T):
        gh = LIstener_glitch(T, bed); series['glitch'].update(gh)
    flagged = [k for k in T if series['glitch'].get(k, {}).get('flag')]; log('glitch verdicts', {k: series['glitch'][k] for k in T}, 'flagged', flagged)
    # immune response: a tonal word that reads as an error gets other timbres until one reads as its meaning; foley falls back to its next-best take
    G['sfx'].setdefault('timbre_override', {})
    for k in list(flagged):
        if k in ('ask', 'land', 'wrong', 'recap'):
            for tim in ('felt', 'kalimba', 'glass', 'wood'):
                x = M.tonal(k, G, np.random.default_rng(3), timbre=tim); x = x / np.abs(x).max() * M.db(-18)
                v = LIstener_glitch({k: x}, bed)[k]; log('antibody', k, tim, v)
                if not v['flag']: T[k] = x; G['sfx']['timbre_override'][k] = tim; series['glitch'][k + '@' + tim] = v; flagged.remove(k); break
    cands = [c for c in cands if c['sound'] not in flagged]
    # 5. composer
    mus, minfo = music(d, analysis, timing, G, '--no-musicgen' not in a and not clean)
    voice, sr = sf.read(os.path.join(d, 'narration.wav')); voice = voice if voice.ndim == 1 else voice.mean(1)
    voice = level_beats(voice, timing); voice = voice * M.db(-18 - M.loud(voice)); mus = mus * M.db(-34 - M.loud(mus)) * M.music_states(timing, analysis, len(mus))
    # 6. the field and the Listener; a population of mixes, judged by what the viewer would hear
    F = LI.Field(voice, mus, bed, timing, events, T, total); L = LI.Listener(F, series['lexicon']); L.min_gap = 30.0 if clean else 1.2
    base = {'lam': 1, 'music': 0, 'fx': 0, 'bed': 0, 'duck': -8, 'carve': 0, 'bedduck': 0, 'bias': {}, 'nudge': {}}
    J0, det0 = L.hear(base, cands)
    genes, hist = LI.evolve(L, cands, pop=24, gens=10, log=lambda h: log('gen', h))
    if clean: genes['music'] = genes['music'] - 2.0  # clean palette: music sits further back in the gaps (inspector: 12 dB under the voice)
    J, det = L.hear(genes, cands); cues = det['cues']
    log('baseline', {k: v for k, v in det0.items() if k not in ('cues', 'masked_words')}); log('evolved', {k: v for k, v in det.items() if k not in ('cues', 'masked_words')})
    # 7. render for real: fx from the auction's cues, field carve on music and bed, loudness and peak
    fxbus = sa.Bus(total)
    for c in cues: fxbus.add(c['t'], T[c['sound']] * M.db(LI.FXDB[c['sound']] + 18))  # T peaks at -18 dBFS; FXDB is the cue peak in dBFS (voice sits at -18 LUFS)
    fx = M.hp(sa.reverb(fxbus.x, 0.22), 150)
    out, st = R.final(voice, mus, bed, fx, F, genes)
    sf.write(os.path.join(sd, 'mix.wav'), out.astype(np.float32), M.SR); sf.write(os.path.join(sd, 'voice.wav'), voice.astype(np.float32), M.SR)
    for k, x in st.items(): sf.write(os.path.join(sd, f'stem-{k}.wav'), x.astype(np.float32), M.SR)
    # 8. a real ear: Whisper on the mix vs the voice alone, on the five busiest minutes for music
    spans = [(t, t + 40) for t in np.linspace(5, max(6, total - 45), 6)]
    wc = R.whisper_check(os.path.join(sd, 'mix.wav'), os.path.join(sd, 'voice.wav'), spans); log('whisper', wc)
    lex = series['lexicon']
    prev = None
    for c in cues:
        s_ = c['sound']; lex['counts'][s_] = lex['counts'].get(s_, 0) + 1; lex['pairs'].setdefault(prev or '^', {}); lex['pairs'][prev or '^'][s_] = lex['pairs'][prev or '^'].get(s_, 0) + 1; prev = s_
    series['episodes'] = [e for e in series['episodes'] if e != os.path.basename(d)] + [os.path.basename(d)]
    if '--learn' in a: json.dump(series, open(SERIES, 'w'), indent=1)
    rep = {'cues': cues, 'genes': genes, 'evolution': hist, 'baseline': det0, 'listener': det, 'whisper': wc, 'director_notes': R2['notes'], 'music': minfo,
           'lufs': round(M.loud(out), 2), 'glitch': {k: series['glitch'][k] for k in T}, 'foley': {k: os.path.relpath(v, HERE) for k, v in foley.items()}}
    json.dump(rep, open(os.path.join(sd, 'score.json'), 'w'), indent=1, default=float)
    vid = os.path.join(d, 'video.mp4')
    if os.path.exists(vid):
        tmp = os.path.join('/tmp/studio-score', os.path.basename(d) + '-' + name + '.mp4'); os.makedirs(os.path.dirname(tmp), exist_ok=True)
        subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', vid, '-i', os.path.join(sd, 'mix.wav'), '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k',
                        '-shortest', '-movflags', '+faststart', tmp], check=True)
        shutil.copy(tmp, os.path.join(sd, name + '.mp4'))
    costs = [json.loads(l) for l in open(llm.COST_LOG)]
    log('episode cost so far: $%.3f' % sum(c['usd'] for c in costs))

def LIstener_glitch(T, bed):
    import listener as LI
    return LI.glitch_hunt(T, MEANING, bg=bed[int(30 * M.SR):int(40 * M.SR)])

if __name__ == '__main__':
    main() if '--v1' in sys.argv else main2()
