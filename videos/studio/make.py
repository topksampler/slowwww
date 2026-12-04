#!/usr/bin/env python3
"""Resumable pipeline for long-form, multi-source explainers (coverage first, length follows).

  python3 make.py EPDIR init SOURCE...            create EPDIR, record the sources, ingest them
  python3 make.py EPDIR status                    where every stage and every part stands
  python3 make.py EPDIR next [--all]              the next action(s), with the brief to hand a subagent
  python3 make.py EPDIR build [--part pNN] [--dry] run every deterministic step that is ready
  python3 make.py EPDIR approve GATE [pNN] [--by NAME] [--note TEXT]
                                                  record a review gate (research, design, outline, script,
                                                  storyboard, final); approvals go stale when the files change
  python3 make.py EPDIR merge-research            merge research/*.facts.json + research/*.coverage.json
  python3 make.py EPDIR stitch                    stitch.py then the final coverage check

Stages (EPDIR/pipeline.json keeps approvals and build hashes; everything else is read from the files):
  ingest -> research (facts.json, coverage.json) [gate] -> design (learning.json) [gate] -> outline (outline.json) [gate]
  -> style (look.json, genome.json for the whole episode)
  -> per part: script [gate] -> art (scene.js) -> camera/look/sound -> storyboard (build.py) -> review [gate] -> video (build.py)
  -> stitch -> coverage -> final [gate] -> done
Part p01's storyboard must be signed off before any other part's script is written.
"""
import sys, os, re, json, glob, hashlib, subprocess, datetime, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
def canon(p):
    """Show paths as /mnt/project-files/... (the cwd may resolve the mount to /mnt/attach/...)."""
    p = os.path.abspath(p)
    return '/mnt/project-files' + p[len('/mnt/attach/project-files'):] if p.startswith('/mnt/attach/project-files') and os.path.isdir('/mnt/project-files') else p

HERE = canon(HERE)
STUDIO = HERE
FILE_RULES = """File rules (network mount): always put a trailing slash on directory paths; never run recursive
find/grep over /mnt/project-files; keep scratch files in /tmp/claude-0/pipeline/; re-read every shared file
about 10 s after writing it; write only the files named above (other departments own the rest); never edit
build.py, softaudio.py or variety.py."""
SOURCE_RULE = """No source-talk (hard rule, 02-writer.md): the narration never says "the paper says", "according to",
"the blog", "the authors", "section 3", "figure 2". Merge every source into one story in the teacher's voice.
Attribution lives in facts.json and in sources.txt (end credits / description)."""


# ---------------- helpers ----------------
def rd(p, default=None):
    try: return json.load(open(p))
    except FileNotFoundError: return default
    except Exception as e: return {'_error': str(e)}


def wr(p, obj):
    tmp = p + '.tmp'; json.dump(obj, open(tmp, 'w'), indent=1, ensure_ascii=False); os.replace(tmp, p)


def fhash(paths):
    h = hashlib.sha1()
    for p in paths:
        if not os.path.exists(p): h.update(b'-'); continue
        if p.endswith(('.mp4', '.wav', '.m4a', '.png')):
            st = os.stat(p); h.update(f'{st.st_size}:{int(st.st_mtime)}'.encode())
        else: h.update(open(p, 'rb').read())
    return h.hexdigest()[:12]


def now(): return datetime.datetime.now().isoformat(timespec='seconds')


class Ep:
    def __init__(self, d):
        self.d = canon(d); self.name = os.path.basename(self.d)
        self.pj = os.path.join(self.d, 'pipeline.json')
        self.state = rd(self.pj, {}) or {}
        self.state.setdefault('approvals', {}); self.state.setdefault('builds', {}); self.state.setdefault('sources', [])

    def p(self, *a): return os.path.join(self.d, *a)
    def save(self): wr(self.pj, self.state)
    def outline(self): return rd(self.p('outline.json'))

    def parts(self):
        ol = self.outline() or {}
        out = []
        for part in ol.get('parts', []) if isinstance(ol.get('parts'), list) else []:
            pid = part.get('id'); slug = part.get('slug', '')
            d = self.p('parts', f'{pid}-{slug}' if slug else pid)
            out.append((pid, d, part))
        return out

    # ---- approvals are tied to a hash of what was reviewed ----
    def gate_files(self, gate, part_dir=None):
        if gate == 'research': return [self.p('facts.json'), self.p('coverage.json')]
        if gate == 'design': return [self.p('learning.json'), self.p('coverage.json')]
        if gate == 'outline': return [self.p('outline.json')]
        if gate == 'script': return [os.path.join(part_dir, 'script.json')]
        if gate == 'storyboard': return part_inputs(part_dir)
        if gate == 'final': return [self.p('final.mp4'), self.p('coverage-report.json')]
        raise SystemExit(f'unknown gate {gate}')

    def approved(self, gate, pid=None, part_dir=None):
        a = self.state['approvals'].get(gate + (':' + pid if pid else ''))
        if not a: return None
        return 'ok' if a['hash'] == fhash(self.gate_files(gate, part_dir)) else 'stale'


def part_inputs(d):
    return [os.path.join(d, f) for f in ('script.json', 'scene.js', 'camera.json', 'look.json', 'sound.json', 'genome.json', 'surprise.json')]


def run_cov(ep, stage):
    r = subprocess.run(['python3', os.path.join(HERE, 'coverage.py'), ep.d, '--stage', stage, '--quiet'], capture_output=True, text=True)
    return r.returncode == 0, r.stdout + r.stderr


# ---------------- checks ----------------
def check_outline(ep):
    ol = ep.outline(); errs = []
    if ol is None: return ['no outline.json']
    if '_error' in ol: return ['outline.json: ' + ol['_error']]
    learn = rd(ep.p('learning.json'), {}) or {}
    steps = [s.get('id') or s.get('concept') for s in learn.get('path', [])]
    parts = ol.get('parts', [])
    if not parts: errs.append('outline.json has no parts')
    ids = [p.get('id') for p in parts]
    for i, p in enumerate(parts):
        if p.get('id') != f'p{i + 1:02}': errs.append(f'part {i + 1}: id must be p{i + 1:02} (got {p.get("id")})')
        if not re.match(r'^[a-z0-9]+(-[a-z0-9]+)*$', p.get('slug', '')): errs.append(f'{p.get("id")}: slug must be kebab-case')
        for k in ('title', 'stop', 'steps', 'chapters', 'est_min'):
            if k not in p: errs.append(f'{p.get("id")}: missing "{k}"')
    assigned = [s for p in parts for s in p.get('steps', [])]
    for s in steps:
        if s not in assigned: errs.append(f'path step {s} is in no part')
    for s in set(assigned):
        if s not in steps: errs.append(f'outline step {s} is not on learning.json path')
    stops = [s.get('id') for s in ol.get('stops', [])]
    if len(stops) < 2: errs.append('outline.json needs "stops" (the N-stop map, at least 2)')
    for p in parts:
        if p.get('stop') not in stops: errs.append(f'{p.get("id")}: stop {p.get("stop")!r} is not in stops')
    if not ol.get('map', {}).get('callback'): errs.append('outline.json map.callback: say how the map comes back between parts')
    if not ol.get('continuity', {}).get('voice'): errs.append('outline.json continuity.voice: the one voice every part uses (copy into each script)')
    return errs


def check_script(ep, pid, d, part):
    s = rd(os.path.join(d, 'script.json')); errs, warns = [], []
    if s is None: return ['no script.json'], []
    if '_error' in s: return ['script.json: ' + s['_error']], []
    beats = s.get('beats', [])
    if not beats: errs.append('no beats')
    seen = {c for b in beats for c in (b.get('concepts') or []) + ([b['step']] if b.get('step') else [])}
    for st in part.get('steps', []):
        if st not in seen: errs.append(f'step {st} is in no beat "concepts" (outline gives it to {pid})')
    ids = [b.get('id') for b in beats]
    if len(ids) != len(set(ids)): errs.append('duplicate beat ids')
    chs = {c['id'] for c in s.get('chapters', []) if isinstance(c, dict)}
    for b in beats:
        if b.get('chapter') not in chs: errs.append(f'beat {b.get("id")}: chapter {b.get("chapter")!r} not in chapters'); break
    ol = ep.outline() or {}
    v = ol.get('continuity', {}).get('voice')
    if v and s.get('voice') != v: errs.append('script voice differs from outline continuity.voice (every part must sound like the same teacher)')
    if pid != 'p01' and not any(b.get('map') for b in beats[:4]): errs.append('no map callback in the first 4 beats (a beat with "map": "<stop id>")')
    if pid != ep.parts()[-1][0] and not any(b.get('map') for b in beats[-3:]): warns.append('no map pointer to the next stop in the last 3 beats')
    try:
        sys.path.insert(0, HERE); import coverage as cv
        for b in beats:
            for rx, label in cv.SOURCE_TALK:
                if re.search(rx, b.get('text', ''), re.I): warns.append(f'source-talk "{label}" in {b["id"]}')
    except Exception: pass
    return errs, warns


# ---------------- state machine ----------------
def episode_items(ep):
    """Every stage as a row: (key, label, state, detail). state: done | ready | blocked | review | stale | build"""
    rows = []
    idx = rd(ep.p('source', 'index.json'))
    if idx and idx.get('sources'):
        n = sum(len(s['sections']) for s in idx['sources'])
        rows.append(('ingest', 'ingest', 'done', f"{len(idx['sources'])} sources, {n} sections, {sum(s['chars'] for s in idx['sources']) // 1000}k chars"))
    else:
        rows.append(('ingest', 'ingest', 'build' if ep.state['sources'] else 'ready', 'run init with the sources')); return rows
    # research
    have = os.path.exists(ep.p('facts.json')) and os.path.exists(ep.p('coverage.json'))
    if not have:
        rows.append(('research', 'research', 'ready', 'facts.json + coverage.json')); return rows
    ok, out = run_cov(ep, 'research')
    if not ok: rows.append(('research', 'research', 'ready', 'coverage check fails: ' + summary_line(out))); return rows
    a = ep.approved('research')
    rows.append(('research', 'research', 'done' if a == 'ok' else 'review', 'approved' if a == 'ok' else ('approval stale: files changed' if a else 'director: check out-of-scope reasons + disagreements, then approve research')))
    if a != 'ok': return rows
    # design
    if not os.path.exists(ep.p('learning.json')):
        rows.append(('design', 'learning design', 'ready', 'learning.json')); return rows
    ok, out = run_cov(ep, 'design')
    if not ok: rows.append(('design', 'learning design', 'ready', 'coverage check fails: ' + summary_line(out))); return rows
    a = ep.approved('design')
    rows.append(('design', 'learning design', 'done' if a == 'ok' else 'review', 'approved' if a == 'ok' else 'director: approve design'))
    if a != 'ok': return rows
    # outline
    if not os.path.exists(ep.p('outline.json')):
        rows.append(('outline', 'outline', 'ready', 'outline.json')); return rows
    errs = check_outline(ep)
    if errs: rows.append(('outline', 'outline', 'ready', f'{len(errs)} problem(s): ' + errs[0])); return rows
    a = ep.approved('outline'); ol = ep.outline()
    est = sum(p.get('est_min', 0) for p in ol['parts'])
    rows.append(('outline', 'outline', 'done' if a == 'ok' else 'review', f"{len(ol['parts'])} parts, ~{est:.0f} min" + ('' if a == 'ok' else '; director (and Lalith for the part list): approve outline')))
    if a != 'ok': return rows
    missing = [pid for pid, d, _ in ep.parts() if not os.path.isdir(d)]
    if missing: rows.append(('scaffold', 'part folders', 'build', 'create ' + ', '.join(missing)))
    # style
    look = rd(ep.p('look.json'))
    rows.append(('style', 'style (episode look + genome)', 'done' if look else 'ready', 'look.json' + (' + genome.json' if os.path.exists(os.path.join(HERE, 'variety.py')) else '') + ('' if look else ' (needed before art)')))
    if look and os.path.exists(os.path.join(HERE, 'variety.py')) and not os.path.exists(ep.p('genome.json')):
        rows.append(('genome', 'genome', 'build', 'variety.py on the episode, once'))
    # parts
    p01_ok = None; all_video = True
    for pid, d, part in ep.parts():
        r = part_row(ep, pid, d, part, p01_ok)
        rows.append(r)
        if pid == 'p01': p01_ok = ep.approved('storyboard', 'p01', d) == 'ok'
        if r[2] != 'done': all_video = False
    if not all_video: return rows
    vids = [os.path.join(d, 'video.mp4') for _, d, _ in ep.parts()]
    sh = fhash(vids)
    if not os.path.exists(ep.p('final.mp4')) or ep.state['builds'].get('stitch') != sh:
        rows.append(('stitch', 'stitch', 'build', 'final.mp4, chapters.txt, captions.srt, sources.txt')); return rows
    rows.append(('stitch', 'stitch', 'done', f"final.mp4 ({rd(ep.p('stitch.json'), {}).get('final_duration', 0) / 60:.1f} min)"))
    ok, out = run_cov(ep, 'script')
    rows.append(('coverage', 'coverage check', 'done' if ok else 'ready', summary_line(out)))
    if not ok: return rows
    a = ep.approved('final')
    rows.append(('final', 'final review', 'done' if a == 'ok' else 'review', 'approved' if a == 'ok' else 'director: watch final.mp4, read coverage report, approve final'))
    return rows


def summary_line(out):
    m = re.findall(r'(sections .*?%|in scope .*?%)', out)
    e = re.search(r'errors \((\d+)\)', out)
    return '; '.join(m) + (f'; {e.group(1)} errors' if e else '')


def part_row(ep, pid, d, part, p01_ok):
    key = 'part:' + pid; lbl = f'{pid} {part.get("title", "")[:34]}'
    if not os.path.isdir(d): return (key, lbl, 'build', 'folder not created yet')
    if pid != 'p01' and not p01_ok: return (key, lbl, 'blocked', 'waits for p01 storyboard sign-off')
    if not os.path.exists(os.path.join(d, 'script.json')): return (key + ':script', lbl, 'ready', 'script')
    errs, warns = check_script(ep, pid, d, part)
    if errs: return (key + ':script', lbl, 'ready', f'script: {len(errs)} problem(s): {errs[0]}')
    a = ep.approved('script', pid, d)
    if a != 'ok': return (key + ':script-review', lbl, 'review', 'director: approve script' + (' (stale: changed)' if a else '') + (f'; {len(warns)} warnings' if warns else ''))
    if not rd(ep.p('look.json')): return (key, lbl, 'blocked', 'script approved; art waits for the episode look.json (style)')
    if os.path.exists(os.path.join(HERE, 'variety.py')) and not os.path.exists(ep.p('genome.json')): return (key, lbl, 'blocked', 'waits for the episode genome.json')
    if not os.path.exists(os.path.join(d, 'scene.js')): return (key + ':art', lbl, 'ready', 'art: scene.js')
    need = [f for f in ('camera.json', 'sound.json') if not os.path.exists(os.path.join(d, f))]
    if not os.path.exists(os.path.join(d, 'spotlight.json')): need.append('spotlight.json')
    if need: return (key + ':ccls', lbl, 'ready', 'camera/look/sound: ' + ', '.join(need))
    if sync_needed(ep, d): return (key + ':sync', lbl, 'build', 'sync episode look/genome into the part')
    h = fhash(part_inputs(d)); b = ep.state['builds'].get(pid, {})
    if b.get('storyboard') != h or not os.path.exists(os.path.join(d, 'storyboard.png')):
        return (key + ':storyboard', lbl, 'build', 'build.py storyboard' + (' (inputs changed)' if b.get('storyboard') else ''))
    rep = rd(os.path.join(d, 'report.json'), {}) or {}
    a = ep.approved('storyboard', pid, d)
    if a != 'ok':
        return (key + ':review', lbl, 'review', f"storyboard: {rep.get('minutes', '?')} min, {rep.get('wpm', '?')} wpm, {len(rep.get('checks', []))} layout issues; editor notes + director sign-off" + (' (Lalith signs p01)' if pid == 'p01' else ''))
    if b.get('video') != h or not os.path.exists(os.path.join(d, 'video.mp4')): return (key + ':video', lbl, 'build', 'build.py video')
    return (key, lbl, 'done', f"video {rep.get('minutes', '?')} min")


def sync_needed(ep, d):
    want = merged_look(ep, d)
    if rd(os.path.join(d, 'look.json')) != want: return True
    g = ep.p('genome.json')
    if os.path.exists(g) and (not os.path.exists(os.path.join(d, 'genome.json')) or open(g, 'rb').read() != open(os.path.join(d, 'genome.json'), 'rb').read()): return True
    return False


def merged_look(ep, d):
    """Part look = the episode palette/fonts (never per part) + the part's own spotlight plan."""
    look = dict(rd(ep.p('look.json'), {}) or {}); look.pop('spotlight', None)
    sp = rd(os.path.join(d, 'spotlight.json'), {}) or {}
    look['spotlight'] = sp.get('spotlight', sp if isinstance(sp, list) else [])
    return look


# ---------------- briefs for `next` ----------------
def brief(ep, key, part=None, d=None):
    S = STUDIO; E = ep.d; dep = lambda f: f'{S}/departments/{f}'
    rel = lambda p: p
    ol = ep.outline() or {}
    if key == 'ingest':
        return ('pipeline', f'python3 {S}/make.py {E}/ init SOURCE...   (PDF paths, URLs, arXiv links, GitHub file URLs, .txt/.md)', [], [])
    if key == 'research':
        idx = rd(ep.p('source', 'index.json'), {}); srcs = idx.get('sources', [])
        big = sum(s['chars'] for s in srcs) > 90000 or len(srcs) > 3
        reads = [dep('01-research.md'), f'{E}/brief.md', f'{E}/source/index.json'] + [f"{E}/{s['file']}" for s in srcs]
        text = (f"You are the RESEARCH department. Read {dep('01-research.md')} (including 'Long-form, multi-source'). "
                f"Read EVERY source in full: {', '.join(s['id'] + ' ' + s['title'][:40] for s in srcs)}. "
                f"Write {E}/facts.json and {E}/coverage.json: every section in source/index.json maps to concept ids (or "
                f"out_of_scope with a reason the owner would accept), each concept gets a status, every section gets a one-line "
                f"'summary' in coverage.json. Cross-check facts that appear in more than one source and record disagreements "
                f"in facts.json 'disagreements'. Check: python3 {S}/coverage.py {E}/ --stage research")
        if big:
            groups = group_sources(srcs)
            text += ("\n\nSPLIT (material is large): run one research subagent per group, in parallel, each writing ONLY "
                     f"{E}/research/<group>.facts.json and {E}/research/<group>.coverage.json, with fact ids prefixed by the "
                     "group's first source (F3-01, E3-01) so they never collide:\n" +
                     '\n'.join(f"  group {g[0]['id']}: " + ', '.join(f"{s['id']} ({s['chars'] // 1000}k chars)" for s in g) for g in groups) +
                     f"\nThen: python3 {S}/make.py {E}/ merge-research, then ONE cross-check subagent reads the merged facts.json "
                     "and every source, merges duplicate facts and concepts that different sources name differently, and fills "
                     "'disagreements'.")
        return ('research', text, reads, [f'{E}/facts.json', f'{E}/coverage.json'])
    if key == 'design':
        return ('learning design',
                f"You are the LEARNING DESIGNER. Read {dep('01b-learning-design.md')} (especially 'Long-form: coverage first'), "
                f"{E}/brief.md, {E}/facts.json, {E}/coverage.json and the section summaries. Write {E}/learning.json: one path "
                f"that teaches or reminds EVERY in-scope concept in coverage.json (nothing cut for time), each step with weight, "
                f"why_weight, representations, check and cost_s. No 'cut' list. Update coverage.json concept statuses/steps "
                f"(assumed-known needs 'why'). Check: python3 {S}/coverage.py {E}/ --stage design",
                [dep('01b-learning-design.md'), f'{E}/facts.json', f'{E}/coverage.json'], [f'{E}/learning.json', f'{E}/coverage.json'])
    if key == 'outline':
        return ('learning design + director',
                f"Write {E}/outline.json (format in {dep('00-director.md')}, 'Long-form, multi-source'): split learning.json's "
                f"path into parts of 6 to 12 minutes (sum cost_s; a part ends at a natural stop), each with id p01.., slug, title, "
                f"stop, steps, chapters (60 to 120 s each), est_min, recap_from / teaser_next; the N-stop map ('stops'), map.drawing "
                f"and map.callback, and continuity (persona, voice block copied verbatim into every script, handles). "
                f"Every path step in exactly one part.", [f'{E}/learning.json', f'{E}/coverage.json'], [f'{E}/outline.json'])
    if key == 'style':
        return ('look (+ variety)',
                f"LOOK department: read {dep('05-look.md')}. Write the EPISODE palette once: {E}/look.json (background, titleFont, roles, dim; "
                f"no spotlight: each part's spotlight plan goes in parts/pNN-*/spotlight.json). make.py copies the palette into every part. "
                + (f"VARIETY: python3 {S}/variety.py {E}/ once for the whole episode (not per part), then make.py copies genome.json to parts."
                   if os.path.exists(os.path.join(S, 'variety.py')) else ''), [dep('05-look.md'), f'{E}/outline.json'], [f'{E}/look.json'])
    pid = part['id'] if part else ''; P = d
    prev = [x for x in ep.parts() if x[0] < pid]
    prev_s = f'{prev[-1][1]}/script.json' if prev else None
    cont = (f"Continuity: {E}/outline.json 'continuity' (persona, voice: copy it verbatim, handles: reuse them, never rename) and 'map'"
            + (f"; read the previous part's script {prev_s} so handles, callbacks and the running toy example carry on." if prev_s else '.'))
    if key == 'script':
        return ('writer',
                f"You are the WRITER for part {pid} '{part.get('title')}'. Read {dep('02-writer.md')}, {dep('00b-persona.md')}, "
                f"{dep('08-variety.md')} (content-level surprise), {E}/learning.json (steps {', '.join(part.get('steps', []))}), "
                f"{E}/facts.json, {E}/outline.json. Write {P}/script.json for ONLY this part's steps and chapters. Every beat "
                f"carries 'concepts' (the path step ids it teaches); facts cite ids from {E}/facts.json. "
                + ('Open with the series intro and the N-stop map (the 4 intro jobs). ' if pid == 'p01' else
                   f"Open with a 15 to 30 s map callback: a beat with \"map\": \"{part.get('stop')}\" (stops done ticked, this one circled) and the recap_from line. ")
                + ('' if prev and pid == ep.parts()[-1][0] else "End by pointing at the next stop (a beat with \"map\": next stop id). ")
                + cont + '\n' + SOURCE_RULE,
                [dep('02-writer.md'), f'{E}/learning.json', f'{E}/facts.json', f'{E}/outline.json'] + ([prev_s] if prev_s else []), [f'{P}/script.json'])
    if key == 'art':
        p01 = ep.parts()[0][1]
        return ('art',
                f"You are ART for part {pid}. Read {dep('03-art.md')}, {S}/KIT.md, {S}/LAYOUTS.md, {P}/script.json, {E}/facts.json, "
                f"{E}/look.json (roles). Write {P}/scene.js. The map drawing ({E}/outline.json map.drawing) is drawn the same way in every part"
                + (f": copy the map code from {p01}/scene.js" if pid != 'p01' else ': write it as a self-contained block other parts can copy')
                + ". Colour roles mean the same thing in every part (the mapping comment at the top of scene.js must match p01's).",
                [dep('03-art.md'), f'{S}/KIT.md', f'{P}/script.json'], [f'{P}/scene.js'])
    if key == 'ccls':
        return ('camera + look + sound (3 subagents in parallel)',
                f"CAMERA: read {dep('04-camera.md')}, write {P}/camera.json.  LOOK: read {dep('05-look.md')}, write ONLY the spotlight plan "
                f"{P}/spotlight.json ({{\"spotlight\":[...]}}); the palette comes from {E}/look.json and make.py writes {P}/look.json.  "
                f"SOUND: read {dep('06-sound.md')} and {dep('08-variety.md')}, write {P}/sound.json (and surprise.json if the variety "
                f"department schedules breaks). All three read {P}/script.json and the regions in {P}/scene.js.",
                [f'{P}/script.json', f'{P}/scene.js'], [f'{P}/camera.json', f'{P}/spotlight.json', f'{P}/sound.json'])
    if key == 'review':
        return ('editor + director',
                f"EDITOR: read {dep('07-editor.md')}, {P}/report.json and {P}/storyboard.png; write {P}/notes/editor.md with fixes per department. "
                f"DIRECTOR: review against {S}/PLAYBOOK.md; when it passes: python3 {S}/make.py {E}/ approve storyboard {pid} --by NAME"
                + (' (part 1: Lalith signs off before any other part is written)' if pid == 'p01' else ''),
                [f'{P}/report.json', f'{P}/storyboard.png'], [f'{P}/notes/editor.md'])
    if key == 'script-review':
        return ('director', f"Review {P}/script.json against {dep('00-director.md')} questions and the part's steps; then "
                f"python3 {S}/make.py {E}/ approve script {pid} --by NAME", [f'{P}/script.json'], [])
    return ('pipeline', f'python3 {S}/make.py {E}/ build' + (f' --part {pid}' if pid else ''), [], [])


def group_sources(srcs, cap=60000):
    groups, cur, n = [], [], 0
    for s in srcs:
        if cur and n + s['chars'] > cap: groups.append(cur); cur, n = [], 0
        cur.append(s); n += s['chars']
    if cur: groups.append(cur)
    return groups


# ---------------- commands ----------------
def cmd_status(ep):
    rows = episode_items(ep)
    print(f'PIPELINE  {ep.name}   ({ep.d}/)')
    sym = {'done': 'done', 'ready': 'TODO', 'build': 'BUILD', 'review': 'REVIEW', 'blocked': 'wait', 'stale': 'STALE'}
    for key, lbl, st, det in rows: print(f'  [{sym.get(st, st):>6}] {lbl:<42} {det}')
    ol = ep.outline()
    if ol and ol.get('parts'):
        est = sum(p.get('est_min', 0) for p in ol['parts'])
        act = [rd(os.path.join(d, 'report.json'), {}).get('minutes') for _, d, _ in ep.parts() if os.path.exists(os.path.join(d, 'report.json'))]
        print(f'  length: estimated {est:.1f} min over {len(ol["parts"])} parts' + (f'; built so far {sum(a or 0 for a in act):.1f} min ({len(act)} parts)' if act else ''))
    return rows


def cmd_next(ep, show_all):
    rows = [r for r in episode_items(ep) if r[2] in ('ready', 'build', 'review')]
    if not rows: print('nothing to do: ' + ('done' if any(r[0] == 'final' and r[2] == 'done' for r in episode_items(ep)) else 'everything left is blocked (see status)')); return
    parts = {pid: (d, part) for pid, d, part in ep.parts()}
    for n, (key, lbl, st, det) in enumerate(rows if show_all else rows[:1]):
        pk = key.split(':'); part = d = None
        if pk[0] == 'part':
            d, part = parts[pk[1]]; stage = pk[2] if len(pk) > 2 else 'build'
        else: stage = key
        if st == 'build': stage = 'build'
        who, text, reads, writes = brief(ep, stage, part, d)
        print(f"{'=' * 78}\nNEXT{'' if n == 0 else ' (also ready)'}: {lbl}  [{st}]  {det}\nDepartment: {who}")
        if reads: print('Reads:  ' + '\n        '.join(reads))
        if writes: print('Writes: ' + '\n        '.join(writes))
        print('\n' + text)
        if who not in ('pipeline',) and st != 'build': print('\n' + FILE_RULES)
    if not show_all and len(rows) > 1: print(f'\n({len(rows) - 1} more ready in parallel: make.py {ep.d}/ next --all)')


def cmd_build(ep, only_part=None, dry=False):
    did = 0
    for _ in range(200):
        rows = [r for r in episode_items(ep) if r[2] == 'build' and (not only_part or r[0].startswith('part:' + only_part) or not r[0].startswith('part:'))]
        if not rows: break
        key, lbl, st, det = rows[0]
        print(f'>> {lbl}: {det}')
        if dry: print('   (dry run: stopping at the first step)'); return
        if key == 'ingest':
            run(['python3', os.path.join(HERE, 'ingest.py'), ep.d] + ep.state['sources'])
        elif key == 'scaffold':
            for pid, d, part in ep.parts():
                os.makedirs(d, exist_ok=True); os.makedirs(os.path.join(d, 'notes'), exist_ok=True)
                wr(os.path.join(d, 'part.json'), part)
        elif key == 'genome':
            run(['python3', os.path.join(HERE, 'variety.py'), ep.d])
        elif key == 'stitch':
            cmd_stitch(ep)
        elif key.startswith('part:'):
            pid, stage = key.split(':')[1], key.split(':')[-1]; d = dict((p, x) for p, x, _ in ep.parts())[pid]
            if stage == 'sync' or not os.path.isdir(d):
                os.makedirs(d, exist_ok=True); wr(os.path.join(d, 'look.json'), merged_look(ep, d))
                if os.path.exists(ep.p('genome.json')): shutil.copy(ep.p('genome.json'), os.path.join(d, 'genome.json'))
            elif stage in ('storyboard', 'video'):
                h = fhash(part_inputs(d))
                env = dict(os.environ, FRAMES_DIR=f'/tmp/studio-frames/{ep.name}-{os.path.basename(d)}')
                run(['python3', os.path.join(HERE, 'build.py'), d, stage], env=env)
                ep.state['builds'].setdefault(pid, {})[stage] = h
                if stage == 'video':
                    ep.state['builds'][pid]['storyboard'] = h
                    shutil.rmtree(env['FRAMES_DIR'], ignore_errors=True)  # ~0.35 GB of JPEG frames per minute: free /tmp once video.mp4 is safe
                ep.save()
            else: print(f'   no builder for {key}'); break
        did += 1
    else: print('stopping: too many steps')
    print(f'build: {did} step(s) run'); cmd_status(ep)


def cmd_stitch(ep):
    run(['python3', os.path.join(HERE, 'stitch.py'), ep.d])
    ep.state['builds']['stitch'] = fhash([os.path.join(d, 'video.mp4') for _, d, _ in ep.parts()]); ep.save()
    r = subprocess.run(['python3', os.path.join(HERE, 'coverage.py'), ep.d]); return r.returncode


def cmd_approve(ep, args):
    gate = args[0]; pid = args[1] if len(args) > 1 and not args[1].startswith('--') else None
    by = args[args.index('--by') + 1] if '--by' in args else 'director'
    note = args[args.index('--note') + 1] if '--note' in args else ''
    d = None
    if gate in ('script', 'storyboard'):
        if not pid: sys.exit(f'approve {gate} needs a part id (p01 ...)')
        d = dict((p, x) for p, x, _ in ep.parts()).get(pid) or sys.exit(f'no part {pid} in outline.json')
    files = ep.gate_files(gate, d)
    if '--force' not in args:
        if gate in ('research', 'design'):
            ok, out = run_cov(ep, gate)
            if not ok: sys.exit(f'cannot approve {gate}: the coverage check fails ({summary_line(out)}); run coverage.py --stage {gate}, or --force')
        if gate == 'outline' and check_outline(ep): sys.exit('cannot approve outline:\n  ' + '\n  '.join(check_outline(ep)))
        if gate == 'script':
            e, w = check_script(ep, pid, d, dict((p, x) for p, _, x in ep.parts())[pid])
            if e: sys.exit('cannot approve script:\n  ' + '\n  '.join(e))
            if w: print('warnings:\n  ' + '\n  '.join(w))
    miss = [f for f in files if gate != 'storyboard' and not os.path.exists(f)]
    if miss: sys.exit('cannot approve: missing ' + ', '.join(miss))
    ep.state['approvals'][gate + (':' + pid if pid else '')] = {'by': by, 'at': now(), 'note': note, 'hash': fhash(files)}
    ep.save(); print(f'approved {gate}{" " + pid if pid else ""} by {by}')


def cmd_merge(ep):
    rdir = ep.p('research')
    ff = sorted(glob.glob(os.path.join(rdir, '*.facts.json'))); cf = sorted(glob.glob(os.path.join(rdir, '*.coverage.json')))
    if not ff and not cf: sys.exit(f'nothing in {rdir}/')
    facts = {'facts': [], 'examples': [], 'misconceptions': [], 'open_questions': [], 'disagreements': [], 'not_verified': []}
    seen, errs = {}, []
    for f in ff:
        j = rd(f)
        for k in facts:
            for x in j.get(k, []):
                if k in ('facts', 'examples'):
                    if x['id'] in seen: errs.append(f"{x['id']} in both {seen[x['id']]} and {os.path.basename(f)}"); continue
                    seen[x['id']] = os.path.basename(f)
                facts[k].append(x)
    cov = {'sections': {}, 'concepts': {}}
    for f in cf:
        j = rd(f)
        for k, v in j.get('sections', {}).items():
            if k in cov['sections']: errs.append(f'section {k} mapped twice ({os.path.basename(f)})')
            cov['sections'][k] = v
        for k, v in j.get('concepts', {}).items():
            if k in cov['concepts']:
                o = cov['concepts'][k]
                if o.get('status') != v.get('status'): errs.append(f'concept {k}: status {o.get("status")} vs {v.get("status")} ({os.path.basename(f)})')
                o['facts'] = sorted(set(o.get('facts', [])) | set(v.get('facts', []))); o['sources'] = sorted(set(o.get('sources', [])) | set(v.get('sources', [])))
            else: cov['concepts'][k] = v
    if errs: print('merge problems (fix, then merge again):\n  ' + '\n  '.join(errs)); sys.exit(1)
    for p, new in ((ep.p('facts.json'), facts), (ep.p('coverage.json'), cov)):
        if os.path.exists(p): shutil.copy(p, p + '.bak')
        wr(p, new)
    # section summaries also go into the index, where every later department sees them
    ip = ep.p('source', 'index.json'); idx = rd(ip)
    for s in idx['sources']:
        for sec in s['sections']:
            sm = cov['sections'].get(sec['id'], {}).get('summary')
            if sm: sec['summary'] = sm
    wr(ip, idx)
    print(f"merged {len(ff)} facts files ({len(facts['facts'])} facts, {len(facts['examples'])} examples) and {len(cf)} coverage files "
          f"({len(cov['sections'])} sections, {len(cov['concepts'])} concepts). Next: the cross-check subagent.")


def run(cmd, env=None):
    print('   $ ' + ' '.join(cmd)); subprocess.run(cmd, check=True, env=env)


def main():
    a = sys.argv[1:]
    if len(a) < 2: sys.exit(__doc__)
    ep = Ep(a[0]); c = a[1]
    if c == 'init':
        os.makedirs(ep.d, exist_ok=True)
        ep.state['sources'] = list(dict.fromkeys(ep.state['sources'] + a[2:])); ep.state.setdefault('created', now()); ep.save()
        run(['python3', os.path.join(HERE, 'ingest.py'), ep.d] + a[2:]); cmd_status(ep)
    elif c == 'status': cmd_status(ep)
    elif c == 'next': cmd_next(ep, '--all' in a)
    elif c == 'build': cmd_build(ep, a[a.index('--part') + 1] if '--part' in a else None, '--dry' in a)
    elif c == 'approve': cmd_approve(ep, a[2:])
    elif c == 'merge-research': cmd_merge(ep)
    elif c == 'stitch': sys.exit(cmd_stitch(ep))
    else: sys.exit(__doc__)


if __name__ == '__main__':
    main()
