"""The next tries. Each must descend from a try in the ledger and say how it bends it. A share are mad on purpose: tries the record says should not work,
kept because taste that never risks garbage never finds genius. The proposer does not grade itself: every proposal is sent to the critic for its bet."""
import json
from director.llm import ask
from . import ledger as G, critic
SYS = """You are the wild half of a system that makes sound and music for film. Its director judges by ear. You are given the record of what was tried and what he said, and a scene.
Propose new tries for this scene. Each is ONE conviction held whole: an idea a listener could state in a sentence after hearing it, a cast of at most three sound sources, a list of what is forbidden, and how the idea changes across the scene. Never a blend of two ideas, never a variation on a feeling word such as warm or tense.
Each try must name its parent: the id of a recorded try it descends from, and what it keeps from that parent and what it bends.
Sane tries build on what landed. MAD tries do something the record says should fail, or that no sensible sound designer would do, and must say why it might be genius anyway. A mad try is still one clear idea, not noise.
The system can: see events in the picture to the frame (footfalls, hits), place sounds on them, write melodies for sampled instruments, generate sound textures from text, and leave silence. It cannot record real voices or lyrics.
Answer in JSON: {"tries": [{"id": short-kebab-id, "parent": id, "mad": true or false, "idea": sentence, "cast": [..], "forbidden": [..], "changes": sentence, "keeps": sentence, "bends": sentence, "why_it_might_land": sentence}]}"""
def propose(L, scene, n=4, mad=1, log=None):
    rec = [{'id': e['id'], 'tried': e['tried'], 'his_verdict': e.get('his'), 'his_words': e.get('words', ''), 'parent': e.get('parent')} for e in L['entries'] if e.get('his')]
    user = json.dumps({'record': rec, 'build_on_first': [e['id'] for e in G.best(L)[:3]], 'scene': scene, 'how_many': n, 'how_many_mad': mad}, ensure_ascii=False)
    out = []
    for t in ask(SYS, user, temperature=1.0, log=log, what='taste-wild')['tries'][:n]:
        if not isinstance(t, dict) or not all(isinstance(t.get(k), str) and t.get(k) for k in ('id', 'idea', 'changes')) or not isinstance(t.get('cast'), list) or not isinstance(t.get('forbidden'), list): continue   # a malformed proposal is skipped, not fatal
        if not G.get(L, t.get('parent')) or G.get(L, t['id']): continue                     # a try with no ancestor in the record is not building on anything
        tried = f"{t['idea']} Cast: {', '.join(t['cast'])}. Forbidden: {', '.join(t['forbidden'])}. {t['changes']}"
        b = critic.bet(L, tried, parent=t['parent'], log=log)
        out.append(G.add(L, {'id': t['id'], 'tried': tried, 'parent': t['parent'], 'mad': bool(t.get('mad')), 'status': 'proposed, not built', 'scene': scene, 'keeps': t.get('keeps'), 'bends': t.get('bends'),
                             'bet': b['bet'], 'bet_confidence': b.get('confidence'), 'bet_reason': b['reason'], 'he_will_say': b.get('he_will_say'), 'why_it_might_land': t.get('why_it_might_land')}))
    return out
