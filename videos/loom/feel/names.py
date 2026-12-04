"""Naming by a second model (Qwen2.5-VL-7B on Modal, feel/modal_name.py). Reads eye.json only.
  python3 -m feel.names scale   -> shot_scale.json   (per shot: legs visible -> wide, not visible -> close, from two frames; the eye uses it when its box rule cannot tell)
  python3 -m feel.names name    -> names.json        (per span and hit: what the part is doing, what sound it makes, one class from CLASSES)
  python3 -m feel.names rule    -> names_rule.json   (fallback by rule, no model)
  python3 -m feel.names join --namer F [--namer-eye eye_v3.json] [--eye eye_v4.json] [--out names.json]
                                -> names.json, vetoed.json   (v4: the namer is a pluggable stage. Any namer's answers, keyed by the ids of the eye
                                   it was shown (--namer-eye), are joined with the times of the eye in use (--eye). When the eye in use is a re-run,
                                   each of its items takes the name of the namer's item of the same shot and part that overlaps it most (at least 30%
                                   of the new item; hits: same time within 0.05 s); an item no named item covers is 'unnamed'.)
Crops: 7 frames across the span cropped to the part's region (from the eye's tracked box), plus one wider context frame with the part boxed."""
import json, os, subprocess, sys, time, numpy as np
from PIL import Image, ImageDraw
from .paths import CLIP, DUR, FPS, FILM, p
CLASSES = ['chew', 'lick', 'sniff', 'graze', 'steps', 'gallop', 'drag', 'breath', 'grumble', 'head_shake', 'shock', 'arcing', 'thud', 'launch', 'flame', 'hum', 'none']
ENV = dict(os.environ, SSL_CERT_FILE='/root/.ccr/ca-bundle.crt', MODAL_IMAGE_BUILDER_VERSION='2025.06')
RATE = {'A10G': 1.10, 'L4': 0.80, 'L40S': 1.95}            # Modal list price, USD per GPU hour (container CPU/RAM not counted)
W, H = 1280, 720
def frame(t):
    t = min(max(0.0, t), DUR - 1 / FPS)
    if REPARSE: return Image.new('RGB', (W, H))                                        # crops already made; only the jobs list is rebuilt
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{t:.3f}', '-i', CLIP, '-frames:v', '1', '-vf', f'scale={W}:{H}', '-pix_fmt', 'rgb24', '-f', 'rawvideo', '-'], capture_output=True, check=True).stdout
    return Image.frombytes('RGB', (W, H), raw)
def run_modal(jobs, tag):
    d = p('names_work'); os.makedirs(d, exist_ok=True); jf, of = os.path.join(d, f'{tag}_jobs.json'), os.path.join(d, f'{tag}_answers.json')
    json.dump(jobs, open(jf, 'w'))
    t = time.time(); r = subprocess.run(['modal', 'run', os.path.join(os.path.dirname(__file__), 'modal_name.py'), '--jobs', jf, '--out', of], env=ENV, capture_output=True, text=True)
    print(r.stdout[-3000:], r.stderr[-3000:])
    if r.returncode != 0: raise SystemExit(f'modal run failed ({r.returncode})')
    A = json.load(open(of)); m = A['_meta']; g = next((k for k in RATE if k in m['gpu']), None)
    usd = round((m['load_s'] + m['infer_s'] + 30) / 3600 * RATE.get(g, 1.95), 4)   # + about 30 s of container start
    with open(os.path.join(FILM, 'costs.jsonl'), 'a') as f:
        f.write(json.dumps({'at': time.strftime('%Y-%m-%d %H:%M'), 'what': f'feel names {tag}', 'model': 'Qwen2.5-VL-7B-Instruct (Modal)', 'gpu': m['gpu'],
                            'gpu_s': round(m['load_s'] + m['infer_s'], 1), 'usd_est': usd, 'wall_s': m.get('wall_s')}) + '\n')
    print('cost est', usd, 'USD on', m['gpu']); return A
def scale():
    E = json.load(open(p('eye.json'))); d = p('names_work', 'scale'); os.makedirs(d, exist_ok=True); jobs = []
    q = ("These are two frames from one shot of an animated film. Look at the main animal. Are its legs or hooves visible in the frames? "
         "Answer with one word: yes, no, or none if there is no animal.")
    for s in E['shots']:
        if s['t1'] - s['t0'] < .2: continue
        fs = []
        for k, f in enumerate((.3, .7)):
            fn = os.path.join(d, f"shot{s['shot']:02d}_{k}.jpg"); frame(s['t0'] + f * (s['t1'] - s['t0'])).resize((640, 360)).save(fn, quality=88); fs.append(fn)
        jobs.append({'id': str(s['shot']), 'images': fs, 'prompt': q, 'max_new_tokens': 5})
    A = run_modal(jobs, 'scale'); out = {}
    for s in E['shots']:
        a = A.get(str(s['shot']), '').strip().lower(); out[str(s['shot'])] = {'answer': a, 'scale': 'none' if a.startswith('none') else 'close' if a.startswith('no') else ('wide' if a.startswith('yes') else 'none')}
    json.dump(out, open(p('shot_scale.json'), 'w'), indent=1); print(out)
def crop_box(E, item, t):
    """the part's region at time t, in 1280x720 pixels, from the eye's tracked subject box and the part geometry."""
    Z = np.load(p('eye_curves.npz')); i = int(round(t * FPS)); x0, x1, y0, y1 = Z['boxes'][min(i, len(Z['boxes']) - 1)] * 4
    sc = item.get('scale', 'wide'); part = item.get('part', 'body'); bw, bh = x1 - x0, y1 - y0
    if sc == 'close':
        sh = next(s for s in E['shots'] if s['shot'] == item['shot']); f0, f1 = sh.get('face_rows') or (0, 1); fh = f1 - f0
        geo = {'mouth': (.0, 1.0, f0 + .35 * fh, f1 + .1), 'body': (0, 1, f0, 1.0)}.get(part, (0, 1, 0, 1))
    else:
        geo = {'mouth': (-.1, 1.1, -.1, .5), 'feet': (-.1, 1.1, .6, 1.1), 'body': (-.1, 1.1, -.1, 1.1)}.get(part, (0, 1, 0, 1))
    a, b, c, d = x0 + geo[0] * bw, x0 + geo[1] * bw, y0 + geo[2] * bh, y0 + geo[3] * bh
    cx, cy = (a + b) / 2, (c + d) / 2; s = max(b - a, d - c, 160) * 1.15                     # square-ish, at least 160 px
    return [int(max(0, cx - s / 2)), int(max(0, cy - s / 2)), int(min(W, cx + s / 2)), int(min(H, cy + s / 2))]
def name():
    E = json.load(open(p('eye.json'))); d = p('names_work', 'crops' if not REPARSE else 'crops_reparse_blank'); os.makedirs(d, exist_ok=True); jobs = []; meta = {}
    cl = ', '.join(CLASSES)
    for s in E['spans']:
        ts = np.linspace(s['t0'] + .02, s['t1'] - .02, 7); fs = []
        for k, t in enumerate(ts):
            im = frame(t); bx = crop_box(E, s, t); fn = os.path.join(d, f"{s['id']}_{k}.jpg"); im.crop(bx).resize((256, 256)).save(fn, quality=88); fs.append(fn)
            if k == 3:
                ctx = im.copy(); ImageDraw.Draw(ctx).rectangle(bx, outline=(255, 0, 0), width=6); cf = os.path.join(d, f"{s['id']}_ctx.jpg"); ctx.resize((640, 360)).save(cf, quality=85)
        part = {'mouth': 'mouth and head', 'feet': 'legs and feet', 'body': 'body'}[s['part']]
        q = (f"The first image is a wide frame from an animated film with a red box. The next 7 images are crops of that red box, {s['t1'] - s['t0']:.1f} seconds in order, "
             f"showing the animal's {part}. A motion detector found activity there ({len(s['cycles'])} motion peaks, about {s['rate_hz']:.1f} per second). "
             f"In one line, say what the {part} is doing and what sound that makes. Then on a second line write CLASS: one of [{cl}]. Use none if nothing in the crops makes a sound.")
        jobs.append({'id': s['id'], 'images': [cf] + fs, 'prompt': q, 'max_new_tokens': 70}); meta[s['id']] = 'span'
    for k, h in enumerate(E['hits']):
        fs = []
        for j, dt in enumerate((-.12, -.04, 0, .04, .08, .17, .3)):
            fn = os.path.join(d, f"hit{k:02d}_{j}.jpg"); frame(h['t'] + dt).resize((448, 252)).save(fn, quality=88); fs.append(fn)
        q = (f"These 7 frames from an animated film span about half a second around a sudden visual event (a {h['kind']}: "
             f"{'the picture suddenly gets brighter' if h['kind'] == 'flash' else 'a large sudden change in the picture'}). "
             f"In one line, say what happens and what sound that makes. Then on a second line write CLASS: one of [{cl}]. Use none if it makes no sound (for example a camera cut or a fade).")
        hid = f"h{k:02d}"; jobs.append({'id': hid, 'images': fs, 'prompt': q, 'max_new_tokens': 70}); meta[hid] = 'hit'
    A = run_modal(jobs, 'name') if not REPARSE else json.load(open(p('names_work', 'name_answers.json'))); out = {'model': 'Qwen/Qwen2.5-VL-7B-Instruct', 'classes': CLASSES, 'meta': A.get('_meta'), 'items': {}}
    for j in jobs:
        a = A.get(j['id'], ''); c = parse(a); out['items'][j['id']] = {'kind': meta[j['id']], 'answer': a, 'class': c}
    for k, h in enumerate(E['hits']): out['items'][f'h{k:02d}']['t'] = h['t']
    for s in E['spans']: out['items'][s['id']].update({'t0': s['t0'], 't1': s['t1'], 'part': s['part']})
    json.dump(out, open(p('names.json'), 'w'), indent=1)
    for k, v in out['items'].items(): print(k, v['class'], '|', v['answer'].replace('\n', ' ')[:150])
def parse(a):
    lo = a.lower().strip(); i = lo.rfind('class:')
    seg = lo[i + 6:] if i >= 0 else (lo.split('\n')[-1] if '\n' in lo else lo.rsplit('.', 1)[-1] if lo.rsplit('.', 1)[-1].strip() else lo)
    found = [(seg.find(c), c) for c in CLASSES if c in seg or c.replace('_', ' ') in seg]
    if not found: return 'unknown'
    return min((x if x >= 0 else 999, c) for x, c in found)[1]
def rule():
    E = json.load(open(p('eye.json'))); out = {'model': 'rule (no vision model)', 'items': {}}
    for s in E['spans']:
        c = 'chew' if (s['part'] == 'mouth' and s['cyclic'] and 1.5 <= s['rate_hz'] <= 4) else 'steps' if (s['part'] == 'feet' and s['cyclic']) else 'unknown'
        out['items'][s['id']] = {'kind': 'span', 'class': c, 't0': s['t0'], 't1': s['t1'], 'part': s['part']}
    for k, h in enumerate(E['hits']): out['items'][f'h{k:02d}'] = {'kind': 'hit', 'class': 'shock' if h['kind'] == 'flash' else 'unknown', 't': h['t']}
    json.dump(out, open(p('names_rule.json'), 'w'), indent=1)
def _arg(k, d=None):
    return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
def join():
    nf = _arg('--namer'); src = json.load(open(p(_arg('--namer-eye', 'eye_v3.json')))); E = json.load(open(p(_arg('--eye', 'eye_v4.json'))))
    NM = json.load(open(p(nf) if not os.path.isabs(nf) else nf)); A = NM['items']; model = NM.get('model', os.path.basename(nf))
    srcs = {s['id']: s for s in src['spans']}; out = {'model': model, 'namer_file': nf, 'eye': _arg('--eye', 'eye_v4.json'), 'namer_eye': _arg('--namer-eye', 'eye_v3.json'), 'items': {}}
    def take(a):
        return {k: a.get(k) for k in ('class', 'seen', 'sound', 'confident')}
    for s in E['spans']:
        best = None
        for o in src['spans']:
            if o['shot'] != s['shot'] or o['part'] != s['part']: continue
            ov = min(o['t1'], s['t1']) - max(o['t0'], s['t0'])
            if ov > 0 and (best is None or ov > best[0]): best = (ov, o['id'])
        it = {'kind': 'span', 't0': s['t0'], 't1': s['t1'], 'part': s['part'], 'shot': s['shot'], 'scale': s['scale']}
        if best and best[0] >= .3 * (s['t1'] - s['t0']) and best[1] in A:
            it.update(take(A[best[1]])); it['from'] = best[1]; it['overlap_s'] = round(best[0], 3)
        else: it.update({'class': 'unnamed', 'seen': None, 'sound': None, 'confident': False, 'from': None})
        if it['class'] in (None, ''): it['class'] = 'unknown'
        out['items'][s['id']] = it
    sh = src['hits']
    for k, h in enumerate(E['hits']):
        j = min(range(len(sh)), key=lambda q: abs(sh[q]['t'] - h['t'])) if sh else None; it = {'kind': 'hit', 't': h['t'], 'shot': h['shot'], 'strong': h['strong']}
        if j is not None and abs(sh[j]['t'] - h['t']) <= .05 and f'h{j:02d}' in A: it.update(take(A[f'h{j:02d}'])); it['from'] = f'h{j:02d}'
        else: it.update({'class': 'unnamed', 'seen': None, 'sound': None, 'confident': False, 'from': None})
        out['items'][f'h{k:02d}'] = it
    json.dump(out, open(p(_arg('--out', 'names.json')), 'w'), indent=1)
    vet = [{'id': k, **{x: v.get(x) for x in ('kind', 't0', 't1', 't', 'part', 'shot', 'seen', 'confident', 'from')}} for k, v in out['items'].items() if v['class'] == 'none']
    unn = [{'id': k, **{x: v.get(x) for x in ('kind', 't0', 't1', 't', 'part', 'shot')}} for k, v in out['items'].items() if v['class'] == 'unnamed']
    json.dump({'about': 'items the namer called none: they make no sound and the judge does not count them as activity (the namer\'s veto over the eye\'s box mistakes)',
               'namer': model, 'vetoed': vet, 'unnamed_by_this_namer': unn}, open(p(_arg('--vetoed', 'vetoed.json')), 'w'), indent=1)
    from collections import Counter
    print(len(out['items']), 'items;', Counter(v['class'] for v in out['items'].values()).most_common(), '; vetoed', len(vet), '; unnamed', len(unn))
REPARSE = '--reparse' in sys.argv     # parse the saved answers again (no model call); the crops and jobs are rebuilt the same way
if __name__ == '__main__': {'scale': scale, 'name': name, 'rule': rule, 'join': join}[sys.argv[1]]()
