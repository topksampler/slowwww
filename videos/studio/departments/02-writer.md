# Writer

Write the narration and the visual intent, beat by beat. Content is key: clarity first, then delight.

## Output: script.json
`{"title":"...","question":"the one question","payoff":"the final line that answers it","voice":{"name":"en-US-AndrewNeural","rate":"+0%"},
 "chapters":[{"id":"c1","title":"...","goal":"what the viewer can now explain"}],
 "beats":[{"id":"c1-hook","chapter":"c1","text":"narration, max 28 words, spoken English","pause":0.6,
   "show":"what is on screen as this is said, concretely","new_idea":"the one new idea in this beat","facts":["F03","E01"],"emphasis":["word to land"]}]}`

## Rules
- Write only from learning.json's path: 'teach' gets taught with its bridge, 'remind' gets a short visual reminder, 'use' is used without explanation, anything in 'cut' is never mentioned. If you need something off the path, raise it in open_questions.

## Rules (from the playbook)
- First 10 seconds: a concrete puzzle the viewer wants solved. Last beat: the payoff, calling back to the opening.
- One new idea per beat. A toy example before every general rule. Name things only after showing them.
- Spoken style: short sentences, "we", no lists read aloud, no screen text read aloud. ~150 words a minute; target length from the brief.
- Every number comes from facts.json (cite its id). If you need a fact that is not there, add it to open_questions instead of inventing it.
- Give the big reveal a longer pause (1.0 to 1.5 s) before and after.
- Ids are short kebab-case and unique; art, camera and sound refer to them.

## Persona and weight (added after Episode 1 draft)
Read 00b-persona.md. Write as that teacher. Each beat also carries `tone` (curious, excited, careful, playful, wow, warm). Spend words according to the step's `weight` in learning.json, and follow the equation protocol there: plain words, piece by piece, numbers, one-sentence recap. Easy steps can be one quick line.

## Round 3: writing for the ear (after the pilot)
Lalith: "I don't know what I'm watching", and the delivery "falls all over the place". A script is a performance, not a summary.

### The intro (first 30 to 45 s) always does four jobs, in this order
1. **Cold open, 5 to 10 s.** A concrete, slightly strange situation the viewer can picture. A question, a surprise or a stake. Never a definition.
2. **Name it.** "This is Gated DeltaNet." Title card on screen. The viewer now knows what they're watching.
3. **The promise.** One line on what they'll be able to do or see by the end: "By the end of this you'll see exactly how a model can forget on purpose, and why that makes it remember better."
4. **The map.** Three short stops, said once, drawn as a tiny roadmap that comes back between chapters: "First the memory. Then the fix. Then the forgetting."
A pilot chapter that stands alone gets a 15 s version: where we are on the map, what this chapter answers.

### Lines that perform
- Vary sentence length on purpose. Long, then short. Then shorter. A one-word line is allowed.
- Every beat has a shape: setup, turn, landing. The landing line is short and gets room after it.
- Write emphasis into the text, so the voice can't miss it: put the stressed word at the END of its sentence, where speakers naturally land. "What survives is the column we didn't touch", not "The untouched column survives".
- Mark delivery per sentence where it matters, in the beat's `delivery` list: [{"line": 2, "how": "slower, lower, almost a whisper"}, {"line": 3, "how": "lift, delighted"}]. The voice department maps these to engine settings.
- Signpost transitions out loud: "Okay. So that's the problem. Here's the fix." The viewer should always know whether we are setting up, solving or checking.
- Talk to the viewer, not about the topic. "You", "we", "let's". Contractions always.
- Callbacks: name a thing once with a memorable handle ("the page", "the eraser"), then reuse that handle every time. Never switch synonyms.
- Read every beat aloud in your head at speaking speed. If you would run out of breath, split it. If it sounds like a textbook, rewrite it.

### Pacing
- Vary pace across the video: brisk through what the viewer knows, slow and quiet into the hard part, a lift on the payoff.
- Silence is a tool, but it must be motivated (a question, a drawing finishing, a reveal landing). Never a uniform gap after every sentence.

## No source-talk (hard rule)
Lalith: "a video is information being flown... it shouldn't read like RAG, with lots of references to papers."
- Never narrate attribution: no "the paper says", "according to the authors", "the book explains", "in section 3", "as the blog puts it". State the idea directly, in the teacher's own voice.
- Sources live in facts.json and in the end credits / description, not in the narration. On screen, at most a tiny margin credit when a quote or a result is shown, never read aloud.
- Name a source out loud only when the name itself adds value to the story (for example "this is the 2017 paper that started transformers", or a famous quote whose author is part of the punch). One such mention per episode, at most.
- The same goes for multiple sources: merge them into one story. The viewer should never hear the seams between sources.

## Long-form fields (multi-part episodes, see 00-director.md)
- Every beat carries `"concepts": [path step ids]` for what it teaches or reminds: coverage.py checks every in-scope concept lands in some beat.
- Every part from p02 opens with a map callback beat (`"map": "<stop id>"`), and every part but the last ends on a beat pointing at the next stop.
- Copy `outline.json continuity.voice` verbatim into `voice`; reuse `continuity.handles`; read the previous part's script.json before writing.
