#!/usr/bin/env python3
"""Stitch an episode's parts into one video with chapters, captions and a source list.

  python3 stitch.py EPDIR [--by chapter|part] [--no-subs]

Parts: EPDIR/outline.json "parts" (in order; dir parts/<id>-<slug>/ or the part's "dir"), else every
EPDIR/parts/p*/ in name order. Each part needs video.mp4; captions.srt, script.json and timing.json are used
when present (chapter start times come from the beats' durations in timing.json).

Writes
  EPDIR/final.mp4      parts concatenated (stream copy when every part has the same codecs/size/fps/audio
                       format, else re-encoded to 1920x1080 30 fps h264 + aac), with ffmpeg chapter markers
                       and the captions as a soft subtitle track
  EPDIR/captions.srt   all parts' captions, offset and renumbered
  EPDIR/chapters.txt   YouTube description chapter list ("00:00 Title")
  EPDIR/sources.txt    credits / description source list from source/index.json (attribution lives here,
                       never in the narration)
  EPDIR/stitch.json    what was done: part offsets, chapters, checks
"""
import sys, os, re, json, glob, subprocess, shutil

SCRATCH = '/tmp/claude-0/pipeline'
def canon(p):
    """Show paths as /mnt/project-files/... (the cwd may resolve the mount to /mnt/attach/...)."""
    p = os.path.abspath(p)
    return '/mnt/project-files' + p[len('/mnt/attach/project-files'):] if p.startswith('/mnt/attach/project-files') and os.path.isdir('/mnt/project-files') else p

MIN_CH = 10.0   # YouTube ignores chapter lists with a chapter shorter than 10 s


def rd(p, default=None):
    return json.load(open(p)) if os.path.exists(p) else default


def probe(path):
    out = json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-print_format', 'json', '-show_format', '-show_streams', path]))
    v = next((s for s in out['streams'] if s['codec_type'] == 'video'), {}); a = next((s for s in out['streams'] if s['codec_type'] == 'audio'), {})
    sig = (v.get('codec_name'), v.get('width'), v.get('height'), v.get('r_frame_rate'), v.get('pix_fmt'), v.get('profile'),
           a.get('codec_name'), a.get('sample_rate'), a.get('channels'))
    return float(out['format']['duration']), sig, out


def parts_of(ep):
    ol = rd(os.path.join(ep, 'outline.json'), {})
    res = []
    if ol.get('parts'):
        for p in ol['parts']:
            d = p.get('dir') or next(iter(sorted(glob.glob(os.path.join(ep, 'parts', p['id'] + '-*')) + glob.glob(os.path.join(ep, 'parts', p['id'])))), None)
            if not d: sys.exit(f"stitch: part {p['id']} has no directory under {ep}/parts/")
            res.append((os.path.join(ep, d) if not os.path.isabs(d) else d, p))
    else:
        for d in sorted(glob.glob(os.path.join(ep, 'parts', 'p*'))):
            if os.path.isdir(d): res.append((d, {'id': os.path.basename(d).split('-')[0]}))
    if not res: sys.exit(f'stitch: no parts in {ep}/outline.json or {ep}/parts/')
    return ol, res


def srt_parse(text):
    blocks = []
    for blk in re.split(r'\n\s*\n', text.strip()):
        ln = blk.strip().split('\n')
        i = next((k for k, l in enumerate(ln) if '-->' in l), None)
        if i is None: continue
        a, b = [x.strip() for x in ln[i].split('-->')]
        blocks.append((ts_in(a), ts_in(b.split()[0]), '\n'.join(ln[i + 1:])))
    return blocks


def ts_in(s):
    h, m, rest = s.replace('.', ',').split(':'); sec, ms = rest.split(',')
    return int(h) * 3600 + int(m) * 60 + int(sec) + int(ms) / 1000


def ts_srt(t):
    ms = int(round(t * 1000)); h, ms = divmod(ms, 3600000); m, ms = divmod(ms, 60000); s, ms = divmod(ms, 1000)
    return f'{h:02}:{m:02}:{s:02},{ms:03}'


def ts_yt(t, long):
    t = int(t); h, r = divmod(t, 3600); m, s = divmod(r, 60)
    return f'{h}:{m:02}:{s:02}' if long else f'{m:02}:{s:02}'


def part_chapters(d, meta, by):
    """[(start_within_part, title)] from script chapters + timing; one chapter per part as the fallback."""
    script, timing = rd(os.path.join(d, 'script.json')), rd(os.path.join(d, 'timing.json'))
    ptitle = meta.get('title') or (script or {}).get('title') or os.path.basename(d)
    if by == 'part' or not script or not timing or not isinstance(script.get('chapters'), list):
        return [(0.0, ptitle)], ptitle
    titles = {c['id']: c.get('title', c['id']) for c in script['chapters'] if isinstance(c, dict)}
    dur = {t['id']: t['dur'] for t in timing}
    out, t, last = [], 0.0, None
    for b in script['beats']:
        ch = b.get('chapter')
        if ch != last and ch is not None: out.append((t, titles.get(ch, ch))); last = ch
        t += dur.get(b['id'], 0.0)
    if not out or out[0][0] > 0.01: out.insert(0, (0.0, ptitle))
    return out, ptitle


def sources_txt(ep):
    idx = rd(os.path.join(ep, 'source', 'index.json'))
    if not idx: return None
    lines = ['Sources', '']
    for s in idx['sources']:
        title = re.sub(r'\s*\|\s*[^|]+$', '', s.get('title', '')) if s.get('type') == 'html' else s.get('title', '')
        who = s.get('authors', '').strip()
        if who and s.get('type') == 'arxiv' and ',' in who:  # "Yang, Songlin, Kautz, Jan" -> "Songlin Yang, Jan Kautz"
            bits = [b.strip() for b in who.split(',')]
            if len(bits) % 2 == 0: who = ', '.join(f'{bits[i + 1]} {bits[i]}' for i in range(0, len(bits), 2))
        year = (s.get('date') or '')[:4]
        where = s.get('url') or (f"arXiv:{s['arxiv_id']}" if s.get('arxiv_id') else os.path.basename(s.get('path', '')))
        lines.append(f"- {title}" + (f" ({who}{', ' + year if year else ''})" if who else (f' ({year})' if year else '')) + (f'. {where}' if where else ''))
    lines += ['', 'Every number in this video is quoted from these sources or computed from them (facts.json).']
    return '\n'.join(lines) + '\n'


def main():
    a = sys.argv[1:]
    if not a: sys.exit(__doc__)
    ep = canon(a[0]); by = a[a.index('--by') + 1] if '--by' in a else 'chapter'; subs = '--no-subs' not in a
    ol, parts = parts_of(ep)
    work = os.path.join(SCRATCH, 'stitch-' + os.path.basename(ep)); shutil.rmtree(work, ignore_errors=True); os.makedirs(work)
    infos, missing = [], []
    for d, meta in parts:
        v = os.path.join(d, 'video.mp4')
        if not os.path.exists(v): missing.append(v); continue
        dur, sig, _ = probe(v); infos.append((d, meta, v, dur, sig))
    if missing: sys.exit('stitch: missing part videos:\n  ' + '\n  '.join(missing))
    same = len({i[4] for i in infos}) == 1
    # ---- chapters, captions ----
    chapters, caps, off, rows = [], [], 0.0, []
    for d, meta, v, dur, sig in infos:
        chs, ptitle = part_chapters(d, meta, by)
        for t, title in chs:
            if any(c[1] == title for c in chapters): title = f"{title} (part {len(rows) + 1})"  # chapter titles must be unique
            chapters.append([off + t, title])
        sp = os.path.join(d, 'captions.srt')
        if os.path.exists(sp):
            for s0, s1, txt in srt_parse(open(sp, encoding='utf-8').read()): caps.append((off + s0, min(off + s1, off + dur), txt))
        rows.append({'part': meta.get('id'), 'dir': os.path.relpath(d, ep), 'title': ptitle, 'start': round(off, 3), 'duration': round(dur, 3)})
        off += dur
    total = off
    # YouTube rule: every chapter at least MIN_CH long. A short chapter is folded into the one after it
    # (its start, the later title); a short last chapter is folded into the one before.
    clean = []
    for t, title in chapters:
        if clean and t - clean[-1][0] < MIN_CH: clean[-1][1] = title
        else: clean.append([t, title])
    if len(clean) > 1 and total - clean[-1][0] < MIN_CH: clean.pop()
    clean = [[t, ti, clean[i + 1][0] if i + 1 < len(clean) else total] for i, (t, ti) in enumerate(clean)]
    warn = []
    if len(clean) < 3: warn.append(f'only {len(clean)} chapters: YouTube needs at least 3 to show chapter markers')
    # ---- files ----
    meta_txt = [';FFMETADATA1', 'title=' + (ol.get('title') or os.path.basename(ep)).replace('=', '\\=').replace(';', '\\;').replace('\n', ' ')]
    for t, title, end in clean:
        esc = title.replace('\\', '\\\\').replace('=', '\\=').replace(';', '\\;').replace('#', '\\#')
        meta_txt += ['[CHAPTER]', 'TIMEBASE=1/1000', f'START={int(round(t * 1000))}', f'END={int(round(end * 1000))}', f'title={esc}']
    open(os.path.join(work, 'chapters.ffmeta'), 'w').write('\n'.join(meta_txt) + '\n')
    caps.sort()
    srt = '\n'.join(f'{n}\n{ts_srt(s0)} --> {ts_srt(s1)}\n{txt}\n' for n, (s0, s1, txt) in enumerate(caps, 1))
    open(os.path.join(work, 'captions.srt'), 'w', encoding='utf-8').write(srt)
    long = total >= 3600
    chtxt = '\n'.join(f'{ts_yt(t, long)} {title}' for t, title, _ in clean) + '\n'
    # ---- video ----
    out = os.path.join(work, 'final.mp4')
    sub_in = ['-i', os.path.join(work, 'captions.srt')] if subs and caps else []
    if same:
        lst = os.path.join(work, 'list.txt')
        open(lst, 'w').write(''.join("file '%s'\n" % i[2].replace("'", "'\\''") for i in infos))
        cmd = ['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-i', os.path.join(work, 'chapters.ffmeta'), *sub_in,
               '-map', '0:v', '-map', '0:a'] + (['-map', '2:s'] if sub_in else []) + \
              ['-map_metadata', '1', '-map_chapters', '1', '-c', 'copy'] + (['-c:s', 'mov_text', '-metadata:s:s:0', 'language=eng'] if sub_in else []) + ['-movflags', '+faststart', out]
        mode = 'stream copy'
    else:
        ins, fl = [], []
        for k, i in enumerate(infos):
            ins += ['-i', i[2]]
            fl.append(f'[{k}:v]scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2,fps=30,format=yuv420p,setsar=1[v{k}];'
                      f'[{k}:a]aresample=44100,aformat=channel_layouts=stereo,apad=whole_dur={i[3]:.3f}[a{k}]')
        n = len(infos); fc = ';'.join(fl) + ';' + ''.join(f'[v{k}][a{k}]' for k in range(n)) + f'concat=n={n}:v=1:a=1[v][a]'
        mi = n; si = n + 1
        cmd = ['ffmpeg', '-y', '-v', 'error', *ins, '-i', os.path.join(work, 'chapters.ffmeta'), *sub_in, '-filter_complex', fc,
               '-map', '[v]', '-map', '[a]'] + (['-map', f'{si}:s', '-c:s', 'mov_text', '-metadata:s:s:0', 'language=eng'] if sub_in else []) + \
              ['-map_metadata', str(mi), '-map_chapters', str(mi), '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', out]
        mode = 're-encode (parts differ: ' + '; '.join(sorted({str(i[4]) for i in infos})) + ')'
    subprocess.run(cmd, check=True)
    # ---- verify ----
    fdur, _, pj = probe(out)
    got = json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-print_format', 'json', '-show_chapters', out]))['chapters']
    if abs(fdur - total) > 0.5: warn.append(f'final duration {fdur:.2f}s differs from the sum of parts {total:.2f}s')
    if len(got) != len(clean): warn.append(f'final.mp4 has {len(got)} chapter markers, expected {len(clean)}')
    for g, c in zip(got, clean):
        if abs(float(g['start_time']) - c[0]) > 0.05 or g.get('tags', {}).get('title') != c[1]:
            warn.append(f'chapter marker mismatch: {g.get("tags", {}).get("title")} @ {g["start_time"]} vs {c[1]} @ {c[0]:.3f}')
    # ---- publish to the episode folder ----
    shutil.copy(out, os.path.join(ep, 'final.mp4'))
    open(os.path.join(ep, 'captions.srt'), 'w', encoding='utf-8').write(srt)
    open(os.path.join(ep, 'chapters.txt'), 'w').write(chtxt)
    src = sources_txt(ep)
    if src: open(os.path.join(ep, 'sources.txt'), 'w').write(src)
    else: warn.append('no source/index.json: sources.txt not written (credits need a home)')
    rep = {'mode': mode, 'parts': rows, 'total': round(total, 3), 'final_duration': round(fdur, 3), 'captions': len(caps),
           'chapters': [{'start': round(t, 3), 'end': round(e, 3), 'title': ti} for t, ti, e in clean],
           'markers_in_file': len(got), 'warnings': warn}
    json.dump(rep, open(os.path.join(ep, 'stitch.json'), 'w'), indent=1, ensure_ascii=False)
    print(f'stitched {len(infos)} parts ({mode}) -> {ep}/final.mp4  {fdur / 60:.2f} min, {len(got)} chapter markers, {len(caps)} captions')
    for r in rows: print(f"  {r['part']:<5} {ts_yt(r['start'], long)}  {r['duration'] / 60:5.2f} min  {r['title'][:60]}")
    print('chapters.txt:'); print('  ' + chtxt.strip().replace('\n', '\n  '))
    for w in warn: print('  ! ' + w)
    sys.exit(1 if any('mismatch' in w or 'differs' in w or 'markers' in w for w in warn) else 0)


if __name__ == '__main__':
    main()
