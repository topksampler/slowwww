"""Loom core: one session document that every agent reads and each agent may write only inside its own lane.

A session is a plain JSON document (the timeline of the whole episode, sound and picture). Nothing calls anything
else: agents never talk to each other. Each one looks at the session and at the measurements of the last render,
then proposes small changes to the few parameters it owns. The kernel accepts a change only if
  1. the path is inside the agent's lane (ownership),
  2. the path is not pinned by a person (pins always win),
  3. the change is larger than a just-noticeable step (so the loop settles instead of chattering).
Every accepted change is written to the journal with its reason, so any number in the mix can be traced.
"""
import json, fnmatch, os, time

EPS = {'gain_db': 0.25, 'send_db': 0.5, 'hall_db': 0.5, 'predelay_ms': 1, 'pan': 0.03, 'nudge': 0.004, 'trim_db': 0.1, 'hp': 2, 'lp': 20, 'duck_db': 0.3, 'carve_db': 0.3, 'fade_in': 0.001, 'fade_out': 0.001}

def _close(path, a, b):
    k = path.rsplit('/', 1)[-1]
    if isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool) and not isinstance(b, bool):
        return abs(a - b) < EPS.get(k, 1e-6)
    return a == b

class Session:
    def __init__(self, doc, path=None):
        self.doc = doc; self.path = path; self.dir = os.path.dirname(os.path.abspath(path)) if path else '.'
        for k in ('clips', 'buses', 'lanes', 'pins', 'journal', 'picture', 'targets'): doc.setdefault(k, {} if k != 'journal' else [])
        self.round = 0; self.refused = []

    @classmethod
    def load(cls, path): return cls(json.load(open(path)), path)
    def save(self, path=None):
        p = path or self.path; tmp = p + '.tmp'
        json.dump(self.doc, open(tmp, 'w'), indent=1); os.replace(tmp, p)

    # ---- addressing: 'clips/nt-003/gain_db', 'buses/music/hp', 'lanes/music.duck' ----
    def get(self, path, default=None):
        d = self.doc
        for k in path.split('/'):
            if not isinstance(d, dict) or k not in d: return default
            d = d[k]
        return d
    def _put(self, path, value):
        ks = path.split('/'); d = self.doc
        for k in ks[:-1]: d = d.setdefault(k, {})
        d[ks[-1]] = value

    def propose(self, agent, path, value, why):
        """An agent asks for a change. Returns True when the session actually changed."""
        name = agent if isinstance(agent, str) else agent.name; owns = getattr(agent, 'owns', ['*'])
        if not any(fnmatch.fnmatchcase(path, g) for g in owns):
            self.refused.append({'agent': name, 'path': path, 'why': 'outside its lane'}); return False
        if path in self.doc['pins']: return False
        old = self.get(path)
        if isinstance(value, float): value = round(value, 4)
        if old is not None and _close(path, old, value): return False
        self._put(path, value)
        big = isinstance(value, (list, dict))
        self.doc['journal'].append({'round': self.round, 'agent': name, 'path': path, 'old': None if big else old, 'new': '(%d items)' % len(value) if big else value, 'why': why})
        return True

    def pin(self, path, value, by='lalith', note=''):
        """A person fixes a value. No agent may touch it again; agents around it adapt on the next run."""
        old = self.get(path); self._put(path, value); self.doc['pins'][path] = {'value': value, 'by': by, 'note': note, 'at': time.strftime('%Y-%m-%d %H:%M')}
        self.doc['journal'].append({'round': self.round, 'agent': 'pin:' + by, 'path': path, 'old': old if not isinstance(old, (list, dict)) else None, 'new': value, 'why': note or 'pinned by ' + by})
    def unpin(self, path): self.doc['pins'].pop(path, None)

    def clips(self, prefix=None, live=False):
        for cid, c in self.doc['clips'].items():
            if prefix and not cid.startswith(prefix): continue
            if live and (c.get('mute') or c.get('veto')): continue
            yield cid, c
    def why(self, path): return [j for j in self.doc['journal'] if j['path'] == path]

class Agent:
    """One narrow job. `owns` lists the only paths it may change (shell globs)."""
    name = 'agent'; owns = []; needs = 'doc'   # 'doc' = can act before any sound exists, 'mix' = needs measurements of a render
    about = ''
    def run(self, s, f): raise NotImplementedError
    def say(self, s, path, value, why): return s.propose(self, path, value, why)
