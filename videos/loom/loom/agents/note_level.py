from ..core import Agent
from ._util import *
class NoteLevel(Agent):
    name = 'note_level'; owns = ['clips/nt-*/gain_db', 'clips/nt-*/mute']
    about = 'Sets each note by its measured loudness, under the voice, lower still if it has to play under a word, and silences a note that follows another too closely.'
    MIN_GAP = 12.0
    def run(self, s, f):
        last = -99
        for cid, c in sorted(s.clips('nt-'), key=lambda kv: kv[1]['at']):
            x = raw(s, c); pk = float(dsp.momentary(dsp.pan(x, 0))[1].max()); under = T(s, 'note_under_voice') + (0 if c.get('in_gap', True) else 6) - 3 * (c.get('tension', .5) - .5)
            self.say(s, f'clips/{cid}/gain_db', (T(s, 'voice_lufs') - under) - pk, f'note peaks {under:.1f} LU under the voice' + ('' if c.get('in_gap', True) else ' (it plays under a word)'))
            t = c['at'] + c.get('nudge', 0); close = t - last < self.MIN_GAP
            self.say(s, f'clips/{cid}/mute', close, f'only {t - last:.0f} s after the previous note' if close else 'clear')
            if not close: last = t
