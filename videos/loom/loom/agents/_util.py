import numpy as np
from .. import dsp, sources
SR = dsp.SR
def raw(s, c): return sources.load(c['src'], s.dir)
def clamp(x, a, b): return max(a, min(b, x))
def T(s, k): return s.doc['targets'][k]
def el_index(f): return {e['id']: e for e in f.picture['els']}
