"""Ear: rewrites each beat's spoken line the way a person would say it at a whiteboard.

  python ear.py WORKDIR [--apply]

Lalith on Ep 1 (2026-11-05): reading code out ("int pointer, pee, equals new int holding five") and toy talk
("an arrow to box p") sound as fake as it gets. Ep 0's lines are the reference: code is described, not read.
Writes WORKDIR/ear.json ({beat: {spoken, renamed}}). --apply writes beat['spoken'] into script.json and renames the
scene.js word anchors that the new line no longer contains (W(beat, 'old') -> W(beat, 'new'))."""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import llm

SYSTEM = """You rewrite narration lines for a C++ teaching video so they sound like a real, excited teacher talking at a whiteboard.
The written line (with code in backticks) stays on screen as captions; you write what the voice SAYS.

Rules:
1. Describe code the way a person explains it, never read it symbol by symbol. Good: "I make a pointer p to a brand new int on the heap, holding five." "Then a second pointer q, and I set q equal to p." "I delete p." Bad: "int pointer, p, equals new int holding five." Never say: equals sign, semicolon, star, ampersand, angle bracket, colon colon, open brace.
2. Variable names: write single letters as plain lowercase letters (p, q, a, b, x). Never respell them (no "pee", "cue", "ay", "bee"). Never isolate a letter between commas. Put a noun before it when it could be misheard: "pointer p", "vector a", "object b". Never start a sentence with a bare variable letter.
3. Do not use the box and arrow metaphor in speech. Say pointer, the int, the object, the memory, the heap, the address, the owner. ("points at" is fine.)
4. Library names as people say them: std::unique_ptr -> "unique pointer" (first use may be "standard unique pointer"), std::move -> "standard move" or "move", shared_ptr -> "shared pointer", noexcept -> "no except", RAII -> "R A I I" (letters), sizeof -> "size of", g++ -> "G plus plus", 0x55... addresses -> say "an address" or the last three hex digits as "ending in two B zero" only if the line needs it.
5. Keep the meaning, the order, the jokes, and the energy. Keep every [pause N] marker where it is. Keep length within 15 percent of the original.
6. Keep these anchor words when you can (the drawing on screen is timed to them). If an anchor word must go, list it in "renamed" with the single word that replaces it in your line.
7. Short sentences, contractions, spoken rhythm. No em dashes.

Here is how the liked Episode 0 sounded:
- "Watch this. In Python, I make a list called a, holding one and two. Then I say, b equals a. Then I append three to b. [pause 0.5] So what's inside a now? One, two, three."
- "Now the same shape in C++. A vector of ints called a, holding one and two. Then, b equals a. Then I push back three onto b. [pause 0.5] And a still has two things. Only two."
- "So. A char called c, holding the letter A. An int called i, holding forty two. How many bytes is each one? Say it out loud. [pause 0.5]"

Return JSON: {"beats": [{"id": "...", "spoken": "...", "renamed": {"oldword": "newword"}}]} for every beat you are given, in order."""

def run(d):
    s = json.load(open(os.path.join(d, 'script.json'))); B = s['beats']
    anchors = json.load(open(os.path.join(d, 'anchors.json'))) if os.path.exists(os.path.join(d, 'anchors.json')) else {}
    llm.COST_LOG = os.path.join(d, 'costs.jsonl'); out = {}
    whole = '\n'.join(f"{b['id']}: {b['text']}" for b in B)
    for i in range(0, len(B), 12):
        part = B[i:i + 12]
        user = "The whole episode, for context:\n" + whole + "\n\nRewrite these beats:\n" + json.dumps([{'id': b['id'], 'written': b['text'], 'anchors': anchors.get(b['id'], [])} for b in part], indent=1)
        r = llm.chat('ear', SYSTEM, user, temperature=0.4, max_tokens=12000)
        for x in r['beats']: out[x['id']] = {'spoken': x['spoken'], 'renamed': x.get('renamed') or {}}
    json.dump(out, open(os.path.join(d, 'ear.json'), 'w'), indent=1)
    return out

def apply(d):
    out = json.load(open(os.path.join(d, 'ear.json'))); sp = os.path.join(d, 'script.json'); s = json.load(open(sp))
    for b in s['beats']:
        if b['id'] in out: b['spoken'] = out[b['id']]['spoken']
    json.dump(s, open(sp, 'w'), indent=1, ensure_ascii=False)
    js = os.path.join(d, 'scene.js'); src = open(js).read(); ids = {b['id'] for b in s['beats']}; cur = {}; pieces = []; last = 0; n = 0
    for m in re.finditer(r"(\b\w+)\s*=\s*'([a-z0-9-]+)'|W\(\s*(\w+)\s*,\s*'([^']+)'", src):
        if m.group(1) and m.group(2) in ids: cur[m.group(1)] = m.group(2); continue
        if not m.group(3): continue
        bid = cur.get(m.group(3)); ren = out.get(bid, {}).get('renamed', {})
        alts = m.group(4).split('|'); new = [ren.get(a, a) for a in alts]
        if new != alts:
            a, e = m.span(4); pieces += [src[last:a], '|'.join(new)]; last = e; n += 1
    open(js, 'w').write(''.join(pieces) + src[last:])
    print('anchors renamed:', n)

if __name__ == '__main__':
    d = os.path.abspath(sys.argv[1])
    apply(d) if '--apply' in sys.argv else print(json.dumps(run(d), indent=1)[:3000])
