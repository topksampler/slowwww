"""Diction A/B: the same lines voiced as written (raw) and through Diction, then checked by Whisper.
  python3 diction_ab.py OUTDIR [--voice]   (--voice runs Higgs on Modal; without it only the text table)"""
import sys, os, json, re, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
import diction as D, llm
LINES = [
 "Watch this. I make a vector called a, holding one and two. Then b equals a. Then I push back three onto b. So what's inside a now?",
 "`int& r = x;` Then `r = r + 1;`. What is x?",
 "`std::unique_ptr<Widget> p = std::make_unique<Widget>();` Now p owns the Widget.",
 "`auto q = std::move(p);` After this line, p is empty and q owns it.",
 "`sizeof(v)` is twenty four, and `v.data()` points into the heap.",
 "`T&& t` binds to a temporary.",
 "The address ends in `0x7ffd35b`.",
 "A is a matrix. Multiply A by x and you get b.",
 "The update is $S_t = S_{t-1} + \\beta_t v_t k_t^T$, one small write per token.",
 "`for (int i = 0; i < n; ++i) a[i] = i * 2;`",
]
out = os.path.abspath(sys.argv[1]); os.makedirs(out, exist_ok=True); llm.COST_LOG = os.path.join(out, 'costs.jsonl')
rows = []
for k, l in enumerate(LINES):
    d = D.spoken(l); rows.append({'k': k, 'raw': d['display'], 'spoken': d['spoken'], 'vars': d['vars'], 'how': d['how']})
json.dump(rows, open(os.path.join(out, 'lines.json'), 'w'), indent=1)
for r in rows: print(r['k'], '\n  RAW   :', r['raw'], '\n  SPOKEN:', r['spoken'])
if '--voice' in sys.argv:
    S = os.path.dirname(os.path.dirname(HERE))
    jobs = [{'text': r[w], 'out': os.path.join(out, f"{r['k']:02d}-{w}")} for r in rows for w in ('raw', 'spoken')]
    jf = os.path.join(out, 'jobs.json')
    json.dump({'engine': 'higgs', 'ref_audio': os.path.join(S, 'voices/en_man.wav'), 'ref_text': open(os.path.join(S, 'voices/en_man.txt')).read().strip(), 'jobs': jobs}, open(jf, 'w'))
    import time; t0 = time.time()
    subprocess.run([os.environ.get('TTS_PY', '/tmp/claude-0/tts/venv/bin/python'), os.path.join(S, 'tts_open.py'), jf], check=True)
    llm.log_cost('voice-higgs', 'modal-L40S', (time.time() - t0) / 3600 * 1.95, seconds=round(time.time() - t0), note='wall time incl. cold start, upper bound')
