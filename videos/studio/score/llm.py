"""DeepSeek calls for the Score agents, with a running cost log.

Every call appends one line to <episode>/costs.jsonl: {t, agent, model, in, out, usd}.
Prices are per million tokens and live in PRICES so they are easy to correct."""
import os, json, time, urllib.request

MODEL = os.environ.get('SCORE_LLM', 'deepseek-flash')
PRICES = {'deepseek-flash': (0.30, 1.20), 'deepseek-v4-pro': (0.30, 1.20)}  # USD per 1M tokens (input, output), first-party list price as reported Oct 2026; V4 Pro now routes to Flash
URL = 'https://api.deepseek.com/chat/completions'
COST_LOG = None  # set by the conductor to <episode>/costs.jsonl

def log_cost(agent, model, usd, **kw):
    if not COST_LOG: return
    with open(COST_LOG, 'a') as f: f.write(json.dumps({'t': time.strftime('%Y-%m-%dT%H:%M:%S'), 'agent': agent, 'model': model, 'usd': round(usd, 5), **kw}) + '\n')

def chat(agent, system, user, json_mode=True, model=None, temperature=0.2, max_tokens=8000, effort='low', _try=0):
    model = model or MODEL
    body = {'model': model, 'messages': [{'role': 'system', 'content': system}, {'role': 'user', 'content': user}],
            'temperature': temperature, 'max_tokens': max_tokens}
    if json_mode: body['response_format'] = {'type': 'json_object'}
    if effort: body['reasoning_effort'] = effort
    req = urllib.request.Request(URL, data=json.dumps(body).encode(), headers={'Content-Type': 'application/json', 'Authorization': 'Bearer ' + os.environ['DEEPSEEK_API_KEY']})
    body['max_tokens'] = min(body['max_tokens'], 64000)
    for attempt in range(4):
        try:
            r = json.load(urllib.request.urlopen(req, timeout=600)); break
        except Exception as e:
            if attempt == 3: raise
            time.sleep(2 ** attempt)
    u = r.get('usage', {}); pi, po = PRICES.get(model, (0.3, 1.2))
    log_cost(agent, model, (u.get('prompt_tokens', 0) * pi + u.get('completion_tokens', 0) * po) / 1e6, **{'in': u.get('prompt_tokens'), 'out': u.get('completion_tokens')})
    txt = r['choices'][0]['message']['content']
    if not json_mode: return txt
    txt = (txt or '').strip()
    if txt.startswith('```'): txt = txt.split('\n', 1)[1].rsplit('```', 1)[0]
    try: return json.loads(txt)
    except Exception:  # empty or cut off (the reasoning used the token budget): try again with more room
        if _try >= 2: raise
        return chat(agent, system, user, json_mode, model, temperature, max_tokens * 2, effort, _try + 1)
