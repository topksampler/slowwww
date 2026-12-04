#!/usr/bin/env python3
"""Diction + voice with a verify loop.
  python3 voice.py WORKDIR        (system python; the TTS runs in the venv through build.py)
1. Diction writes beat['spoken'] for every beat (code and math as words, letters respelled). Cached on the written text.
2. build.voice() voices every beat (Higgs on Modal, one batch), Whisper aligns.
3. Beats whose take does not match the spoken line (similarity < 0.85) get a new take (take += 1), up to 2 more rounds;
   a beat that still fails is re-phrased by DeepSeek in simpler spoken words and voiced once more. Every round is logged to costs.jsonl."""
import os, sys, json, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
import diction as D, llm, build

REPHRASE = """The text to speech voice keeps garbling this narration line from a C++ teaching video. Rewrite it so it is easier to say: shorter sentences, no lists of single letters,
spell code as plain words. Keep every fact and the teacher's voice. Variables that are single letters are already written as letter names (ay, bee, pee): keep them. JSON {"spoken": "..."}"""

def main():
    d = os.path.abspath(sys.argv[1]); sp = os.path.join(d, 'script.json'); llm.COST_LOG = os.path.join(d, 'costs.jsonl')
    S = json.load(open(sp)); cache = os.path.join(d, 'diction.json'); C = json.load(open(cache)) if os.path.exists(cache) else {}
    for b in S['beats']:
        if b['text'] not in C: C[b['text']] = D.spoken(b['text'], context=b.get('show', ''))
        b['spoken'] = C[b['text']]['spoken']
    json.dump(C, open(cache, 'w'), indent=1); json.dump(S, open(sp, 'w'), indent=1)
    for rnd in range(4):
        t0 = time.time(); timing = build.voice(d, json.loads(json.dumps(S)))
        llm.log_cost('voice-higgs', 'modal-L40S', (time.time() - t0) / 3600 * 1.95, seconds=round(time.time() - t0), note=f'round {rnd}, wall time upper bound')
        flags = build.voice_flags(S, timing); bad = {f['beat']: f for f in flags if f['sim'] < 0.85}
        print(f'round {rnd}: {len(bad)} beats off', [(k, v['sim']) for k, v in bad.items()], flush=True)
        if not bad: break
        for b in S['beats']:
            if b['id'] not in bad: continue
            b['take'] = b.get('take', 0) + 1
            if rnd == 2:
                r = llm.chat('diction-rephrase', REPHRASE, json.dumps({'line': b['spoken'], 'heard': bad[b['id']]['heard']})); b['spoken'] = r.get('spoken', b['spoken'])
        json.dump(S, open(sp, 'w'), indent=1)
    json.dump(build.voice_flags(S, timing), open(os.path.join(d, 'voice_flags.json'), 'w'), indent=1)

if __name__ == '__main__': main()
