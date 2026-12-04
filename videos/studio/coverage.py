#!/usr/bin/env python3
"""Coverage contract check: every section of every source is accounted for, and everything in scope is taught.

  python3 coverage.py EPDIR [--stage research|design|script] [--quiet]

Reads EPDIR/source/index.json, EPDIR/coverage.json, EPDIR/facts.json, EPDIR/learning.json and every script:
EPDIR/script.json (a single-part episode) and EPDIR/parts/*/script.json. Writes EPDIR/coverage-report.json.
--stage defaults to the furthest stage whose files exist. Exit code 0 only if in-scope coverage is 100%
and there are no errors at that stage. Source-talk in the narration is reported as warnings (not fatal).

coverage.json (written by research, statuses updated by learning design):
{
 "sections": {
   "S1.s3":  {"concepts": ["delta-rule", "decay-gate"], "note": "optional"},
   "S1.s14.1": {"concepts": [], "out_of_scope": "reference list"}          # a whole section can be out of scope
 },
 "concepts": {
   "delta-rule":  {"name": "delta rule", "status": "taught",   "step": "delta-rule", "facts": ["F12"], "sources": ["S1.s5", "S2.s4"]},
   "kv-cache":    {"name": "KV cache",   "status": "reminded", "step": "kv-cache"},
   "matvec":      {"name": "matrix-vector product", "status": "assumed-known", "why": "brief: audience is comfortable with matrices"},
   "wy-repr":     {"name": "WY representation", "status": "out-of-scope", "reason": "kernel implementation detail; a separate engineering episode"}
 }
}
status: taught | reminded (both need `step`, a learning.json path step id, or the concept id itself on the path)
        assumed-known (needs `why`) | out-of-scope (needs `reason` the owner would accept; never "time" or "length")
"""
import sys, os, re, json, glob

STATUSES = ('taught', 'reminded', 'assumed-known', 'out-of-scope')
# reasons that are really "cut for time": coverage first, length follows, so these are rejected
TIME_REASONS = re.compile(r"(?i)\b(for|of|due to|to save|saves?|short on|over|fit the) (time|length|budget|runtime)\b|\btoo long\b|\bkeep (it|the video|things) short\b|\bnot needed for the payoff\b|\bnice[- ]to[- ]have\b|\btight (budget|path)\b|\bno room\b")
# narration must never sound like RAG (departments/02-writer.md, "No source-talk")
SOURCE_TALK = [
    (r"\bpapers?\b", 'paper'), (r"\bauthors?\b", 'authors'), (r"\baccording to\b", 'according to'),
    (r"\b(the|this|that|her|his|their) blog\b|\bblog ?posts?\b", 'the blog'), (r"\b(the|this|that) book\b", 'the book'),
    (r"\bsection \d+|\bsec\. ?\d+|\bchapter \d+ of\b", 'section N'), (r"\bfig(ure|\.)? ?\d+", 'figure N'), (r"\btable \d+", 'table N'),
    (r"\bet al\b", 'et al.'), (r"\bsays that\b", 'says that'), (r"\b(the|this|that) (article|study|source|post|preprint|write-?up)\b", 'the article/study'),
    (r"\bthe researchers\b", 'the researchers'), (r"\b(they|she|he) (write|writes|wrote|argue|argues|argued|claim|claims|show|shows|showed) that\b", 'they write that'),
    (r"\bas (the|they|she|he) (put|puts|explain|explains|say|says) it\b", 'as they put it'), (r"\barxiv\b", 'arXiv'),
]


def rd(p, default=None):
    if not os.path.exists(p): return default
    try: return json.load(open(p))
    except Exception as e: sys.exit(f'coverage: {p} is not valid JSON: {e}')


def scripts(ep):
    out = []
    if os.path.exists(os.path.join(ep, 'script.json')): out.append(('', os.path.join(ep, 'script.json')))
    for p in sorted(glob.glob(os.path.join(ep, 'parts', '*', 'script.json'))):
        out.append((os.path.basename(os.path.dirname(p)), p))
    return out


def main():
    a = sys.argv[1:]
    if not a: sys.exit(__doc__)
    ep = os.path.abspath(a[0]).replace('/mnt/attach/project-files', '/mnt/project-files'); quiet = '--quiet' in a
    stage = a[a.index('--stage') + 1] if '--stage' in a else None
    index = rd(os.path.join(ep, 'source', 'index.json'))
    cov = rd(os.path.join(ep, 'coverage.json'))
    facts = rd(os.path.join(ep, 'facts.json'), {})
    learn = rd(os.path.join(ep, 'learning.json'))
    outline = rd(os.path.join(ep, 'outline.json'))
    scr = scripts(ep)
    if stage is None: stage = 'script' if scr else 'design' if learn else 'research'
    order = ['research', 'design', 'script']; lvl = order.index(stage)
    errors, warnings = [], []
    if index is None: sys.exit(f'coverage: no {ep}/source/index.json (run ingest.py first)')
    if cov is None:
        print(f'coverage: no coverage.json yet; {sum(len(s["sections"]) for s in index["sources"])} sections waiting for research'); sys.exit(1)
    csec, ccon = cov.get('sections', {}), cov.get('concepts', {})

    # ---- 1. concepts are well formed ----
    path = (learn or {}).get('path', [])
    steps = {}
    for p in path:
        for k in (p.get('id'), p.get('concept')):
            if k: steps[k] = p
    fact_ids = {f['id'] for f in facts.get('facts', [])} | {e['id'] for e in facts.get('examples', [])}
    for cid, c in ccon.items():
        st = c.get('status')
        if st not in STATUSES: errors.append(f'concept {cid}: status {st!r} is not one of {", ".join(STATUSES)}'); continue
        if st == 'assumed-known' and not c.get('why'): errors.append(f'concept {cid}: assumed-known needs "why"')
        if st == 'out-of-scope':
            r = c.get('reason', '')
            if not r: errors.append(f'concept {cid}: out-of-scope needs "reason"')
            elif TIME_REASONS.search(r): errors.append(f'concept {cid}: out-of-scope reason sounds like a cut for time ({r!r}); coverage comes first: put it on the path (a later part) or give a real reason')
        if st in ('taught', 'reminded') and lvl >= 1:
            step = c.get('step') or cid
            if step not in steps: errors.append(f'concept {cid}: {st}, but step {step!r} is not on learning.json path')
        for f in c.get('facts', []):
            if fact_ids and f not in fact_ids: errors.append(f'concept {cid}: fact {f} is not in facts.json')

    # ---- 2. every section is covered ----
    allsec = [(sec['id'], sec) for s in index['sources'] for sec in s['sections']]
    known_ids = {sid for sid, _ in allsec}
    for k in csec:
        if k not in known_ids: errors.append(f'coverage.json names section {k}, which is not in source/index.json')
    sec_rows, unmapped = [], []
    for sid, sec in allsec:
        e = csec.get(sid)
        row = {'id': sid, 'heading': sec['heading'], 'chars': sec['chars'], 'state': 'unmapped', 'concepts': []}
        if e is None:
            unmapped.append(sid)
        elif e.get('out_of_scope'):
            r = e['out_of_scope']
            if TIME_REASONS.search(r): errors.append(f'section {sid}: out_of_scope reason sounds like a cut for time ({r!r})')
            row['state'] = 'out-of-scope'; row['reason'] = r
        elif not e.get('concepts'):
            errors.append(f'section {sid} "{sec["heading"][:60]}" maps to no concepts and is not marked out_of_scope')
        else:
            row['concepts'] = e['concepts']; row['state'] = 'mapped'
            for c in e['concepts']:
                if c not in ccon: errors.append(f'section {sid}: concept {c!r} is not defined in coverage.json concepts')
        sec_rows.append(row)
    if unmapped: errors.insert(0, f'{len(unmapped)} section(s) not in coverage.json: {", ".join(unmapped)}')
    orphan = [c for c in ccon if not any(c in (csec.get(s) or {}).get('concepts', []) for s in known_ids)]
    if orphan: warnings.append(f'{len(orphan)} concept(s) not tied to any source section (fine for bridges and toys): {", ".join(orphan[:12])}')

    # ---- 3. design: every in-scope concept is on the path; every path step has a weight ----
    if lvl >= 1:
        if learn is None: errors.append('no learning.json')
        nw = [p.get('id') or p.get('concept') for p in path if 'weight' not in p]
        if nw: errors.append(f'{len(nw)} path step(s) have no weight (1 to 5): {", ".join(nw)}')
        if learn and learn.get('cut'):
            errors.append(f'learning.json has a "cut" list ({len(learn["cut"])} items): long-form covers everything; move each item to the path (a later part), or mark it out-of-scope in coverage.json with a real reason')
        if outline:
            assigned = {}
            for part in outline.get('parts', []):
                for s in part.get('steps', []): assigned.setdefault(s, []).append(part['id'])
            for p in path:
                k = p.get('id') or p.get('concept')
                if k not in assigned: errors.append(f'path step {k} is in no outline part')
                elif len(assigned[k]) > 1 and p.get('treatment') == 'teach': warnings.append(f'path step {k} is taught in several parts: {assigned[k]} (remind in the later ones)')

    # ---- 4. script: every taught/reminded concept appears in a beat; every fact id exists; no source-talk ----
    seen_c, seen_f, talk = {}, {}, []
    if lvl >= 2:
        for pname, sp in scr:
            s = rd(sp)
            for b in s.get('beats', []):
                where = f'{pname + "/" if pname else ""}{b.get("id")}'
                for c in (b.get('concepts') or []) + ([b['step']] if b.get('step') else []): seen_c.setdefault(c, []).append(where)
                for f in b.get('facts') or []:
                    seen_f.setdefault(f, []).append(where)
                    if f not in fact_ids: errors.append(f'{where}: fact {f} is not in facts.json')
                txt = b.get('text', '')
                for rx, label in SOURCE_TALK:
                    m = re.search(rx, txt, re.I)
                    if m: talk.append(f'{where}: "{label}" in narration: ...{txt[max(0, m.start() - 30):m.end() + 30]}...')
        if not scr: errors.append('no script.json yet (EPDIR/script.json or EPDIR/parts/*/script.json)')
        if talk: warnings += ['SOURCE-TALK ' + t for t in talk]

    # ---- tally ----
    con_rows, inscope, covered = [], 0, 0
    for cid, c in ccon.items():
        st = c.get('status'); ok = None; how = ''
        if st == 'out-of-scope': ok = None
        elif st == 'assumed-known': inscope += 1; ok = bool(c.get('why')); how = 'assumed: ' + c.get('why', '')[:60]
        elif st in ('taught', 'reminded'):
            inscope += 1; step = c.get('step') or cid
            if lvl == 0: ok = True; how = 'pending design'
            elif lvl == 1: ok = step in steps; how = f'on path as {step}' if ok else 'NOT on path'
            else:
                hits = seen_c.get(cid, []) + (seen_c.get(step, []) if step != cid else [])
                if hits: ok = True; how = f'beats {", ".join(hits[:3])}' + (' ...' if len(hits) > 3 else '')
                else:
                    fh = sorted({w for f in c.get('facts', []) for w in seen_f.get(f, [])})
                    if fh:
                        ok = True; how = f'via facts only ({", ".join(fh[:2])})'
                        warnings.append(f'concept {cid}: found only through its facts; add "concepts": ["{cid}"] to the beat that teaches it')
                    else:
                        ok = False; how = 'in no beat'; errors.append(f'concept {cid} ({st}, step {step}) appears in no script beat (beat "concepts" or "facts")')
        if ok is not None: covered += bool(ok)
        con_rows.append({'id': cid, 'status': st, 'covered': ok, 'how': how})
    # a section is covered when it is out of scope for a stated reason, or all its in-scope concepts are covered
    cstate = {r['id']: r['covered'] for r in con_rows}
    sec_ok = 0
    for r in sec_rows:
        if r['state'] == 'out-of-scope': r['covered'] = True
        elif r['state'] == 'mapped': r['covered'] = all(cstate.get(c) is not False and c in ccon for c in r['concepts'])
        else: r['covered'] = False
        sec_ok += r['covered']
    nsec = len(sec_rows)
    pct_s = 100.0 * sec_ok / nsec if nsec else 0.0
    pct_c = 100.0 * covered / inscope if inscope else 0.0
    chars_all = sum(r['chars'] for r in sec_rows) or 1
    chars_oos = sum(r['chars'] for r in sec_rows if r['state'] == 'out-of-scope')
    by = {k: sum(1 for r in con_rows if r['status'] == k) for k in STATUSES}
    rep = {'stage': stage, 'sources': len(index['sources']), 'sections': nsec, 'sections_covered': sec_ok,
           'sections_pct': round(pct_s, 1), 'concepts': len(ccon), 'concepts_by_status': by,
           'in_scope_concepts': inscope, 'in_scope_covered': covered, 'in_scope_pct': round(pct_c, 1),
           'source_chars_out_of_scope_pct': round(100.0 * chars_oos / chars_all, 1),
           'errors': errors, 'warnings': warnings, 'section_rows': sec_rows, 'concept_rows': con_rows}
    json.dump(rep, open(os.path.join(ep, 'coverage-report.json'), 'w'), indent=1, ensure_ascii=False)

    print(f'COVERAGE REPORT  {os.path.basename(ep)}  (stage: {stage})')
    print(f'  sources  {len(index["sources"])}   sections {nsec}   covered {sec_ok}/{nsec} = {pct_s:.1f}%')
    print(f'  concepts {len(ccon)}  ' + '  '.join(f'{k} {v}' for k, v in by.items()))
    print(f'  in scope {covered}/{inscope} covered = {pct_c:.1f}%   (source text marked out of scope: {rep["source_chars_out_of_scope_pct"]}%)')
    if not quiet:
        print('\n  sections:')
        for r in sec_rows:
            mark = 'ok ' if r['covered'] else 'GAP'
            what = ('out of scope: ' + r.get('reason', '')) if r['state'] == 'out-of-scope' else ', '.join(r['concepts']) or '(unmapped)'
            print(f'   {mark} {r["id"]:<10} {r["heading"][:44]:<44} {what[:70]}')
        oos = [r for r in con_rows if r['status'] == 'out-of-scope']
        if oos:
            print('\n  out-of-scope concepts (owner check the reasons):')
            for r in oos: print(f'   - {r["id"]}: {ccon[r["id"]].get("reason", "")}')
    gaps = [r for r in con_rows if r['covered'] is False]
    if gaps:
        print('\n  GAPS (in scope, not covered):')
        for r in gaps: print(f'   - {r["id"]} [{r["status"]}] {r["how"]}')
    if warnings:
        print(f'\n  warnings ({len(warnings)}):')
        for w in warnings[:40]: print('   ! ' + w)
        if len(warnings) > 40: print(f'   ... {len(warnings) - 40} more in coverage-report.json')
    if errors:
        print(f'\n  errors ({len(errors)}):')
        for e in errors[:60]: print('   x ' + e)
        if len(errors) > 60: print(f'   ... {len(errors) - 60} more in coverage-report.json')
    ok = not errors and pct_s >= 100 and pct_c >= 100
    print('\n  RESULT: ' + ('PASS: 100% of in-scope material covered' if ok else 'FAIL'))
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
