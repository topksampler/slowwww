"""Where the feel pipeline reads and writes."""
import os
S = '/tmp/claude-0/-home-user/55af800e-5797-5f83-bc2b-c2bd8b74b883/scratchpad'
FILM = os.path.join(S, 'films/cam'); W = os.path.join(FILM, 'feel'); DUR = 118.75; FPS = 24
CLIP = os.path.join(FILM, 'clip.mp4'); SF2 = os.path.join(S, 'sf/sso/sso.sf2'); PROBE = os.path.join(S, 'dir/probe.json')
def p(*a): return os.path.join(W, *a)
