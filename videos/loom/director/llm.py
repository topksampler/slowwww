import os, json, urllib.request, time
def ask(system, user, temperature=0.4, log=None, what='director', retries=2):
    body = {'model': 'deepseek-chat', 'response_format': {'type': 'json_object'}, 'temperature': temperature, 'max_tokens': 8000,
            'messages': [{'role': 'system', 'content': system}, {'role': 'user', 'content': user}]}
    for k in range(retries + 1):
        try:
            rq = urllib.request.Request('https://api.deepseek.com/chat/completions', json.dumps(body).encode(), {'Content-Type': 'application/json', 'Authorization': 'Bearer ' + os.environ['DEEPSEEK_API_KEY']})
            r = json.load(urllib.request.urlopen(rq, timeout=300)); out = json.loads(r['choices'][0]['message']['content']); u = r['usage']; break
        except Exception as e:
            if k == retries: raise
            time.sleep(3)
    cost = u['prompt_tokens'] / 1e6 * 0.30 + u['completion_tokens'] / 1e6 * 1.20
    if log: open(log, 'a').write(json.dumps({'at': time.strftime('%Y-%m-%d %H:%M'), 'what': what, 'model': 'deepseek-chat', 'usd': round(cost, 5), 'tokens': [u['prompt_tokens'], u['completion_tokens']]}) + '\n')
    return out
