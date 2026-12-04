#!/usr/bin/env python3
"""Ingest sources into an episode: one clean text file per source plus a section index.

  python3 ingest.py EPDIR SOURCE [SOURCE ...]

SOURCE can be:
  - a local PDF, .txt, .md (or any text/code file)
  - an http(s) URL to an HTML page (main content is extracted, headings become sections)
  - an arXiv link (abs/, pdf/ or html/; the PDF is fetched, the outline gives the sections)
  - a direct PDF URL
  - a GitHub file URL (github.com/o/r/blob/branch/path -> raw), or a repo URL (its README)
YouTube is not reachable from this sandbox: pass a transcript as a .txt file instead.

Writes
  EPDIR/source/<id>.txt       clean text (ids S1, S2, ... in the order given; re-runs append)
  EPDIR/source/raw/<id>.*     what was downloaded (pdf/html/...), for provenance
  EPDIR/source/index.json     {"sources":[{id,title,type,url|path,authors,file,chars,sections:[...]}]}
Each section: {id:"S2.s3", heading, level, start, end, chars, kind, summary:""}; `kind` is a hint for
research (body | front-matter | abstract | references | acknowledgments | appendix | code), and
`summary` is a placeholder the research department fills with one line.
Re-running with a source already in the index skips it (pass --force to re-fetch it in place).
"""
import sys, os, re, json, subprocess, time, datetime, urllib.parse

UA = {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) explainer-studio-ingest/1.0'}
SPLIT_CHARS = 12000      # sections longer than this are split at paragraph breaks into .1, .2, ...
MIN_SECTION = 200        # shorter sections are merged into the previous one (headings with no body)


def die(msg):
    sys.stderr.write('ingest: ' + msg + '\n'); sys.exit(2)


def fetch(url, binary=True):
    import requests
    ca = '/root/.ccr/ca-bundle.crt'
    for attempt in range(3):
        try:
            r = requests.get(url, headers=UA, timeout=60, verify=ca if os.path.exists(ca) else True)
            r.raise_for_status()
            return r
        except Exception as e:
            if attempt == 2: die(f'could not fetch {url}: {e}')
            time.sleep(2 ** attempt)


# ---------- text helpers ----------
def norm(s):
    return re.sub(r'[^A-Z0-9]', '', s.upper())


def desmallcap(s):
    """pdftotext renders small caps as 'I NTRODUCTION'; glue them back: 'INTRODUCTION'."""
    s = re.sub(r'\b([A-Z]) (?=[A-Z]{2,})', r'\1', s)
    return re.sub(r'\s+', ' ', s).strip()


KIND_RX = [('references', r'^(references|bibliography|works cited)$'),
           ('acknowledgments', r'^acknowledg'),
           ('abstract', r'^abstract$'),
           ('appendix', r'^(appendix|appendices|supplementary)')]


def kind_of(heading, default='body'):
    h = re.sub(r'^[0-9A-Z](\.[0-9]+)*\s+', '', heading.strip()).lower() if re.match(r'^[0-9]', heading.strip()) else heading.strip().lower()
    for k, rx in KIND_RX:
        if re.search(rx, h): return k
    return default


def sections_from_marks(text, marks, sid, front=('Front matter (title, authors)', 'front-matter')):
    """marks: sorted [(start, heading, level, kind)]. Builds contiguous sections covering all text."""
    marks = sorted(marks, key=lambda m: m[0])
    if not marks or marks[0][0] > 0:
        first = text[:marks[0][0] if marks else len(text)]
        if first.strip(): marks = [(0, front[0] if marks else 'Full text', 1, front[1] if marks else 'body')] + marks
    raw = []
    for i, (st, h, lv, kd) in enumerate(marks):
        en = marks[i + 1][0] if i + 1 < len(marks) else len(text)
        if en > st: raw.append([st, en, h, lv, kd])
    # merge tiny sections (a heading followed straight by a subheading) forward into the next one
    merged = []
    for s in raw:
        if merged and len(text[merged[-1][0]:merged[-1][1]].strip()) < MIN_SECTION and merged[-1][4] == s[4]:
            merged[-1] = [merged[-1][0], s[1], merged[-1][2] + ' / ' + s[2], merged[-1][3], s[4]]
        else:
            merged.append(s)
    out, k = [], 0
    for st, en, h, lv, kd in merged:
        k += 1
        chunks = split_long(text, st, en)
        for j, (a, b) in enumerate(chunks):
            out.append({'id': f'{sid}.s{k}' + (f'.{j + 1}' if len(chunks) > 1 else ''),
                        'heading': h + (f' (part {j + 1} of {len(chunks)})' if len(chunks) > 1 else ''),
                        'level': lv, 'start': a, 'end': b, 'chars': b - a, 'kind': kd,
                        'first_words': re.sub(r'\s+', ' ', text[a:b]).strip()[:140],
                        'summary': ''})
    return out


def split_long(text, st, en):
    if en - st <= SPLIT_CHARS: return [(st, en)]
    n = -(-(en - st) // SPLIT_CHARS); target = (en - st) / n; cuts = [st]
    for i in range(1, n):
        want = int(st + i * target); p = text.rfind('\n\n', cuts[-1] + 1000, want + 1500)
        if p < 0: p = text.rfind('\n', cuts[-1] + 1000, want + 1500)
        cuts.append(p if p > cuts[-1] else want)
    cuts.append(en)
    return list(zip(cuts[:-1], cuts[1:]))


# ---------- PDF ----------
def pdf_text(path):
    try:
        return subprocess.run(['pdftotext', '-enc', 'UTF-8', path, '-'], check=True, capture_output=True, text=True).stdout
    except Exception:
        import pypdf
        return '\n\n'.join((p.extract_text() or '') for p in pypdf.PdfReader(path).pages)


def pdf_ingest(path, sid):
    text = pdf_text(path).replace('\f', '\n\n')
    text = re.sub(r'[ \t]+\n', '\n', text)
    meta_title, authors, outline = '', '', []
    try:
        import pypdf
        r = pypdf.PdfReader(path)
        md = r.metadata or {}
        meta_title, authors = (md.get('/Title') or '').strip(), (md.get('/Author') or '').strip()
        def walk(o, d=1):
            for x in o:
                if isinstance(x, list): walk(x, d + 1)
                else: outline.append((x.title.strip(), d))
        walk(r.outline)
    except Exception:
        pass
    lines, pos, off = text.split('\n'), [], 0
    for ln in lines: pos.append(off); off += len(ln) + 1
    nl = [norm(desmallcap(l)) for l in lines]
    marks, cursor = [], 0
    def find(title, frm):
        t = norm(title)
        if len(t) < 3: return None
        for i in range(frm, len(lines)):
            n = nl[i]
            if n == t or (n.lstrip('0123456789').startswith(t) and len(n) - len(t) < 6) or (len(t) > 12 and n.startswith(t[:len(n)]) and len(n) > 0.6 * len(t)):
                return i
        return None
    if outline:
        for title, d in outline:
            i = find(title, cursor)
            if i is None: continue
            marks.append((pos[i], title, d, kind_of(title))); cursor = i + 1
    else:  # numbered headings: "2.1 Background" on a line of its own (also small caps)
        for i, l in enumerate(lines):
            s = desmallcap(l)
            if re.match(r'^([0-9]{1,2}(\.[0-9]{1,2}){0,2}|[A-H](\.[0-9]{1,2}){0,2})\s+[A-Z][A-Za-z0-9 ,:;()\-/&]{2,80}$', s) and not s.endswith('.'):
                marks.append((pos[i], s, s.split()[0].count('.') + 1, kind_of(s)))
    # unnumbered landmarks the outline usually omits
    have = {m[0] for m in marks}
    for i, n in enumerate(nl):
        for k, word in [('abstract', 'ABSTRACT'), ('references', 'REFERENCES'), ('references', 'BIBLIOGRAPHY'), ('acknowledgments', 'ACKNOWLEDGMENT'), ('acknowledgments', 'ACKNOWLEDGMENTS'), ('acknowledgments', 'ACKNOWLEDGEMENTS'), ('appendix', 'APPENDIX')]:
            if n == word and pos[i] not in have:
                marks.append((pos[i], word.title(), 1, k)); have.add(pos[i])
    # anything after References that is not an appendix heading stays 'references' until the next heading
    marks.sort()
    in_app = False
    fixed = []
    for st, h, lv, kd in marks:
        if kd == 'references': in_app = True
        elif in_app and kd == 'body': kd = 'appendix'
        fixed.append((st, h, lv, kd))
    title = meta_title
    if not title:  # first substantial lines before the abstract, skipping venue / arXiv boilerplate
        head = []
        for l in lines[:60]:
            t = desmallcap(l)
            if norm(t) in ('ABSTRACT', 'INTRODUCTION'): break
            if len(t) < 8 or re.search(r'(?i)published as|preprint|under review|arxiv|proceedings|conference|workshop', t): 
                if head: break
                continue
            head.append(t)
            if len(head) == 2 or not t.isupper(): break
        title = ' '.join(head) or 'Untitled'
        if title.isupper(): title = title.title()
    return text, title, authors, sections_from_marks(text, fixed, sid)


# ---------- HTML ----------
def html_ingest(html, url, sid):
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(html, 'html.parser')
    title = ''
    for sel in [('meta', {'property': 'og:title'}), ('meta', {'name': 'citation_title'}), ('meta', {'name': 'twitter:title'})]:
        m = soup.find(*sel)
        if m and m.get('content'): title = m['content'].strip(); break
    if not title and soup.title: title = soup.title.get_text(strip=True)
    authors = ', '.join(m['content'] for m in soup.find_all('meta', {'name': 'citation_author'}) if m.get('content')) or \
        next((m['content'] for m in soup.find_all('meta', {'name': 'author'}) if m.get('content')), '')
    # MathJax / KaTeX: keep the TeX source, drop the rendered duplicate
    for s in soup.find_all('script', type=re.compile(r'math/tex')):
        s.replace_with(('$$%s$$' if 'display' in (s.get('type') or '') else '$%s$') % s.string)
    for a in soup.find_all('annotation', encoding='application/x-tex'):
        k = a.find_parent(class_=re.compile('katex')) or a.find_parent('math')
        if k: k.replace_with('$' + a.get_text() + '$')
    for t in soup(['script', 'style', 'noscript', 'nav', 'footer', 'header', 'aside', 'form', 'svg', 'button', 'iframe']):
        t.decompose()
    for t in soup.select('[class*=sidebar], [class*=navbar], [class*=comments], [id*=comments], [class*=footer], [class*=share], [role=navigation], d-toc, .toc, #toc'):
        t.decompose()
    # readability-style: the known article containers, else the block with the most paragraph text
    main = None
    for sel in ['d-article', 'article', 'main', '[role=main]', '.post-content', '.post', '.entry-content', '.markdown-body', '#content', '.content']:
        c = soup.select(sel)
        if c: main = max(c, key=lambda x: len(x.get_text())); break
    if main is None:
        cands = soup.find_all(['div', 'section', 'body'])
        main = max(cands, key=lambda x: sum(len(p.get_text()) for p in x.find_all('p', recursive=False)) + 0.1 * len(x.get_text()), default=soup)
    # keep the page title as h1 if the container dropped it
    lines, marks = [], []
    def emit(s):
        s = re.sub(r'[ \t ]+', ' ', s).strip()
        if s: lines.append(s)
    BLOCK = {'h1', 'h2', 'h3', 'h4', 'h5', 'p', 'li', 'pre', 'blockquote', 'figcaption', 'table', 'dt', 'dd'}
    CONTAINER = {'div', 'section', 'article', 'main', 'd-article', 'ul', 'ol', 'dl', 'figure', 'details', 'body'}
    from bs4 import NavigableString, Comment
    buf = []
    def flush():
        if buf: emit(' '.join(buf)); buf.clear()
    def walk(node):  # document order, so text between blocks (display maths, bare text) is kept
        for ch in node.children:
            if isinstance(ch, Comment): continue
            if isinstance(ch, NavigableString):
                if ch.strip(): buf.append(ch.strip())
                continue
            nm = ch.name
            if nm in ('h1', 'h2', 'h3', 'h4', 'h5'):
                flush(); h = ch.get_text(' ', strip=True)
                if not h or h.lower() in ('contents', 'table of contents'): continue
                marks.append((sum(len(l) + 2 for l in lines), h, int(nm[1]), kind_of(h))); emit(h)
            elif nm == 'pre':
                flush(); lines.append(ch.get_text().rstrip())
            elif nm == 'table':
                flush()
                for tr in ch.find_all('tr'): emit(' | '.join(c.get_text(' ', strip=True) for c in tr.find_all(['td', 'th'])))
            elif nm == 'li':
                flush(); emit('- ' + ch.get_text(' ', strip=True))
            elif nm in BLOCK:
                flush(); emit(ch.get_text(' ', strip=True))
            elif nm in CONTAINER or ch.find(list(BLOCK)) is not None:
                flush(); walk(ch); flush()
            else:
                t = ch.get_text(' ', strip=True)
                if t: buf.append(t)
    walk(main); flush()
    text = '\n\n'.join(lines) + '\n'
    if len(text) < 500:  # unusual markup: fall back to all visible text
        text = re.sub(r'\n{3,}', '\n\n', main.get_text('\n')); marks = []
    # the first h1 equal to the page title is the front of the article, not a section of its own
    return text, title or url, authors, sections_from_marks(text, marks, sid, ('Opening (before the first heading)', 'body'))


# ---------- markdown / text / code ----------
def md_ingest(text, sid):
    marks, off, fence = [], 0, False
    for ln in text.split('\n'):
        if ln.strip().startswith('```'): fence = not fence
        m = re.match(r'^(#{1,4})\s+(.+?)\s*#*$', ln)
        if m and not fence: marks.append((off, m.group(2), len(m.group(1)), kind_of(m.group(2))))
        off += len(ln) + 1
    title = marks[0][1] if marks else ''
    return text, title, sections_from_marks(text, marks, sid, ('Opening (before the first heading)', 'body'))


def code_ingest(text, sid):
    marks, off = [], 0
    for ln in text.split('\n'):
        m = re.match(r'^(class|def|async def|function|export function|fn|func)\s+([A-Za-z_][\w]*)', ln)
        if m: marks.append((off, f'{m.group(1)} {m.group(2)}', 1, 'code'))
        off += len(ln) + 1
    secs = sections_from_marks(text, marks, sid, ('Imports and module header', 'code'))
    for s in secs:
        if s['kind'] == 'body': s['kind'] = 'code'
    return text, secs


def txt_ingest(text, sid):
    marks, off = [], 0
    for ln in text.split('\n'):
        s = ln.strip()
        if re.match(r'^([0-9]{1,2}(\.[0-9]{1,2}){0,2}\.?|Chapter [0-9]+[:.]?)\s+[A-Z].{2,80}$', s) and not s.endswith('.') or \
           (s.isupper() and 4 <= len(s) <= 60 and len(s.split()) <= 8):
            marks.append((off, s, 1, kind_of(s)))
        off += len(ln) + 1
    return text, sections_from_marks(text, marks, sid)


CODE_EXT = {'.py', '.js', '.ts', '.c', '.cc', '.cpp', '.h', '.cu', '.rs', '.go', '.java', '.jl', '.sh'}


# ---------- dispatch ----------
def classify(src):
    if re.match(r'https?://', src):
        u = urllib.parse.urlparse(src); host = u.netloc.lower()
        if any(h in host for h in ('youtube.com', 'youtu.be', 'youtube-nocookie.com')):
            die(f'{src}: YouTube is not reachable from this sandbox (no video or transcript access). '
                'Download the transcript elsewhere and pass it as a .txt file, e.g. source-notes/talk.txt.')
        m = re.match(r'/(abs|pdf|html)/([0-9]{4}\.[0-9]{4,5}|[a-z\-]+(\.[A-Z]{2})?/[0-9]{7})(v[0-9]+)?(\.pdf)?/?$', u.path)
        if 'arxiv.org' in host and m:
            return 'arxiv', m.group(2) + (m.group(4) or '')
        if host == 'github.com':
            p = u.path.strip('/').split('/')
            if len(p) >= 5 and p[2] in ('blob', 'raw'):
                return 'github', f'https://raw.githubusercontent.com/{p[0]}/{p[1]}/{p[3]}/' + '/'.join(p[4:])
            if len(p) == 2:
                return 'github-repo', (p[0], p[1])
        if host == 'raw.githubusercontent.com':
            return 'github', src
        if u.path.lower().endswith('.pdf'):
            return 'pdf-url', src
        return 'url', src
    if not os.path.exists(src): die(f'{src}: no such file')
    ext = os.path.splitext(src)[1].lower()
    if ext == '.pdf': return 'pdf', src
    if ext in ('.md', '.markdown'): return 'md', src
    if ext in CODE_EXT: return 'code', src
    if ext in ('.html', '.htm'): return 'html-file', src
    return 'txt', src


def ingest_one(src, sid, srcdir):
    kind, ref = classify(src); raw = os.path.join(srcdir, 'raw'); os.makedirs(raw, exist_ok=True)
    rec = {'id': sid, 'input': src}
    authors = ''
    if kind == 'arxiv':
        aid = ref; rec.update(type='arxiv', url=f'https://arxiv.org/abs/{aid}', arxiv_id=aid)
        absr = fetch(f'https://arxiv.org/abs/{aid}', False)
        from bs4 import BeautifulSoup
        s = BeautifulSoup(absr.text, 'html.parser')
        meta = lambda n: [m['content'] for m in s.find_all('meta', {'name': n}) if m.get('content')]
        pdf = os.path.join(raw, sid + '.pdf'); open(pdf, 'wb').write(fetch(f'https://arxiv.org/pdf/{aid}').content)
        text, t2, a2, secs = pdf_ingest(pdf, sid)
        rec['title'] = (meta('citation_title') or [t2])[0]; authors = ', '.join(meta('citation_author')) or a2
        rec['date'] = (meta('citation_date') or meta('citation_online_date') or [''])[0]
        rec['raw'] = os.path.relpath(pdf, os.path.dirname(srcdir))
    elif kind in ('pdf', 'pdf-url'):
        pdf = os.path.join(raw, sid + '.pdf')
        if kind == 'pdf-url': open(pdf, 'wb').write(fetch(ref).content); rec.update(type='pdf', url=ref)
        else: import shutil; shutil.copy(ref, pdf); rec.update(type='pdf', path=os.path.abspath(ref))
        text, rec['title'], authors, secs = pdf_ingest(pdf, sid); rec['raw'] = os.path.relpath(pdf, os.path.dirname(srcdir))
    elif kind in ('url', 'html-file'):
        if kind == 'url':
            r = fetch(ref, False); ctype = r.headers.get('content-type', '')
            if 'pdf' in ctype:
                pdf = os.path.join(raw, sid + '.pdf'); open(pdf, 'wb').write(r.content)
                text, rec['title'], authors, secs = pdf_ingest(pdf, sid); rec.update(type='pdf', url=ref)
                rec['raw'] = os.path.relpath(pdf, os.path.dirname(srcdir))
                return finish(rec, text, secs, authors, srcdir)
            r.encoding = r.apparent_encoding if not r.encoding or r.encoding.lower() == 'iso-8859-1' else r.encoding
            html = r.text; rec.update(type='html', url=ref)
        else:
            html = open(ref, encoding='utf-8', errors='replace').read(); rec.update(type='html', path=os.path.abspath(ref))
        open(os.path.join(raw, sid + '.html'), 'w').write(html); rec['raw'] = f'source/raw/{sid}.html'
        text, rec['title'], authors, secs = html_ingest(html, ref, sid)
    elif kind in ('github', 'github-repo'):
        if kind == 'github-repo':
            o, n = ref; text = None
            for br in ('main', 'master'):
                for f in ('README.md', 'readme.md', 'README.rst', 'README'):
                    try:
                        import requests
                        r = requests.get(f'https://raw.githubusercontent.com/{o}/{n}/{br}/{f}', headers=UA, timeout=30)
                        if r.ok: text, ref = r.text, r.url; break
                    except Exception: pass
                if text: break
            if text is None: die(f'{src}: could not find a README on main/master; pass a blob URL to the file you want')
        else:
            text = fetch(ref, False).text
        rec.update(type='github', url=src, raw_url=ref)
        ext = os.path.splitext(urllib.parse.urlparse(ref).path)[1].lower()
        if ext in CODE_EXT: text, secs = code_ingest(text, sid); rec['title'] = urllib.parse.urlparse(src).path.strip('/')
        else: text, t, secs = md_ingest(text, sid); rec['title'] = t or urllib.parse.urlparse(src).path.strip('/')
        open(os.path.join(raw, sid + (ext or '.txt')), 'w').write(text)
    else:
        text = open(ref, encoding='utf-8', errors='replace').read(); rec.update(type={'md': 'markdown', 'code': 'code', 'txt': 'text'}[kind], path=os.path.abspath(ref))
        if kind == 'md': text, t, secs = md_ingest(text, sid); rec['title'] = t or os.path.basename(ref)
        elif kind == 'code': text, secs = code_ingest(text, sid); rec['title'] = os.path.basename(ref)
        else: text, secs = txt_ingest(text, sid); rec['title'] = os.path.basename(ref)
    return finish(rec, text, secs, authors, srcdir)


def finish(rec, text, secs, authors, srcdir):
    rec['title'] = re.sub(r'\s+', ' ', rec.get('title') or '').strip()
    rec['authors'] = authors
    rec['file'] = f"source/{rec['id']}.txt"; rec['chars'] = len(text)
    rec['words'] = len(text.split()); rec['fetched'] = datetime.date.today().isoformat()
    rec['sections'] = secs
    if len(text.strip()) < 300: sys.stderr.write(f"ingest: WARNING {rec['id']} has only {len(text.strip())} chars of text; check the source\n")
    open(os.path.join(srcdir, rec['id'] + '.txt'), 'w').write(text)
    return rec


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]; force = '--force' in sys.argv
    if len(args) < 2: die(__doc__)
    ep, sources = os.path.abspath(args[0]), args[1:]
    for src in sources: classify(src)  # fail fast (YouTube, missing files) before writing anything
    srcdir = os.path.join(ep, 'source'); os.makedirs(srcdir, exist_ok=True)
    ip = os.path.join(srcdir, 'index.json')
    index = json.load(open(ip)) if os.path.exists(ip) else {'sources': []}
    byinput = {s.get('input'): s for s in index['sources']}
    for src in sources:
        if src in byinput and not force:
            print(f"skip {src} (already {byinput[src]['id']}; --force to re-fetch)"); continue
        sid = byinput[src]['id'] if src in byinput else f"S{1 + max([int(s['id'][1:]) for s in index['sources']] or [0])}"
        rec = ingest_one(src, sid, srcdir)
        index['sources'] = [s for s in index['sources'] if s['id'] != sid] + [rec]
        index['sources'].sort(key=lambda s: int(s['id'][1:]))
        print(f"{sid}  {rec['type']:<8} {len(rec['sections']):>3} sections  {rec['chars']:>7} chars  {rec['title'][:70]}")
        json.dump(index, open(ip, 'w'), indent=1, ensure_ascii=False)  # save after each source: resumable
    n = sum(len(s['sections']) for s in index['sources'])
    print(f"index: {ip}  ({len(index['sources'])} sources, {n} sections)")


if __name__ == '__main__':
    main()
