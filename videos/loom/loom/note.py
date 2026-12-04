"""A person's note in plain words becomes pins. The note is the instruction; the session is only context.

  python3 -m loom.note SESSION_DIR "the pen is too loud in the cold open, and bring the music up a touch in the pauses"
One small model call (DeepSeek) turns the note into a short list of pins. They are printed, applied, and logged.
Run settle afterwards: every agent adapts around what you pinned and may never change it.
"""
import sys, os, json, urllib.request, time
from .core import Session
from .sheet import sheet
GUIDE = """You translate a listener's note about an audio mix into exact parameter changes ("pins") for a mixing session.
Paths you may pin:
- targets/<name>: number. Distances are in LU under the voice (larger = quieter): music_under_voice (while speaking), music_in_gaps (in pauses), pen_under_voice, note_under_voice, room_under_voice, speech_band_clear. voice_lufs, master_lufs are absolute.
- clips/<id>/gain_db, clips/<id>/pan (-1 left .. 1 right), clips/<id>/mute (true/false), clips/<id>/nudge (seconds).
- buses/<bus>/<setting> for bus in dialogue, music, fx, bed, room, master.
- lanes/music.ride: [[seconds, dB], ...] a hand fader move on the music for a stretch of time. A lane holds its first value before its first point, so always write four points: [[start-1, 0], [start, x], [end, x], [end+1, 0]]. Use this for "between 1:10 and 1:30" requests.
Prefer changing a target when the note is about a whole kind of sound, a clip when it is about one moment. A "touch" is 1.5, "a bit" 3, "a lot" 6.
Answer with JSON only: {"pins": [{"path": "...", "value": ..., "note": "why, in the listener's words"}], "unclear": "what you could not map, or empty"}"""
def note(sdir, text):
    s = Session.load(os.path.join(sdir, 'session.json')); body = {'model': 'deepseek-chat', 'response_format': {'type': 'json_object'}, 'temperature': 0,
        'messages': [{'role': 'system', 'content': GUIDE}, {'role': 'user', 'content': 'MIX SHEET\n' + sheet(s).split('## Voice takes')[0] + '\nCurrent targets: ' + json.dumps(s.doc['targets']) + '\n\nNOTE FROM THE LISTENER\n' + text}]}
    rq = urllib.request.Request('https://api.deepseek.com/chat/completions', json.dumps(body).encode(), {'Content-Type': 'application/json', 'Authorization': 'Bearer ' + os.environ['DEEPSEEK_API_KEY']})
    r = json.load(urllib.request.urlopen(rq, timeout=120)); out = json.loads(r['choices'][0]['message']['content']); u = r['usage']
    cost = u['prompt_tokens'] / 1e6 * 0.30 + u['completion_tokens'] / 1e6 * 1.20
    for p in out.get('pins', []):
        if p['path'].startswith('lanes/') and p['value']:   # a hand move must start and end at rest
            v = sorted(p['value']); v = ([[v[0][0] - 1, 0]] if v[0][1] else []) + v + ([[v[-1][0] + 1, 0]] if v[-1][1] else []); p['value'] = v
    for p in out.get('pins', []): s.pin(p['path'], p['value'], note=p.get('note', text)); print('pin', p['path'], '=', p['value'], '|', p.get('note', ''))
    if out.get('unclear'): print('unclear:', out['unclear'])
    s.save(); open(os.path.join(sdir, 'costs.jsonl'), 'a').write(json.dumps({'at': time.strftime('%Y-%m-%d %H:%M'), 'what': 'note->pins', 'model': 'deepseek-chat', 'usd': round(cost, 5), 'tokens': [u['prompt_tokens'], u['completion_tokens']]}) + '\n')
    return out
if __name__ == '__main__': note(sys.argv[1], ' '.join(sys.argv[2:]))
