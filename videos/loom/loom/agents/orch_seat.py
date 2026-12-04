from ..core import Agent
from ._util import *
class OrchSeat(Agent):
    name = 'orch_seat'; owns = ['clips/mx-*/gain_db', 'clips/mx-*/pan', 'clips/mx-*/send_db', 'clips/mx-*/hall_db', 'clips/mx-*/hp', 'clips/mx-*/lp', 'buses/hall/*']
    about = 'Seats the orchestra: every desk at its place on the stage, left to right and front to back. The further back a desk sits, the more hall it gets and the softer its top. The composer wrote the dynamics; this agent never levels a desk against another.'
    TRIM = {'strings': 0.0, 'solo': 3.0, 'winds': -1.0, 'brass': -3.0, 'keys': 1.0, 'perc': -2.0}
    def run(self, s, f):
        seated = [(cid, c) for cid, c in s.clips('mx-') if c.get('desk')]
        if not seated: return
        for k, v, why in (('size', 0.82, 'a concert hall, about two seconds'), ('damping', 0.5, 'warm tail'), ('width', 1.0, 'full width'), ('hp', 180, 'no low mud in the tail'),
                          ('lp', 7000, 'no bright splash behind the voice'), ('predelay_ms', 24, 'the hall answers a moment after the player'), ('gain_db', -4.0, 'hall under the players')):
            self.say(s, 'buses/hall/' + k, v, why)
        for cid, c in seated:
            pan, depth, fam = c['seat']['pan'], c['seat']['depth'], c['seat']['family']
            self.say(s, f'clips/{cid}/pan', pan, f"{c['desk']} sits {'left' if pan < -.08 else 'right' if pan > .08 else 'centre'} on the stage")
            self.say(s, f'clips/{cid}/gain_db', self.TRIM.get(fam, 0.0), f'{fam}: a fixed trim; loud and soft come from the playing')
            self.say(s, f'clips/{cid}/hall_db', round(-15 + 10 * depth, 1), f'depth {depth:.2f} on stage: further back, more hall')
            self.say(s, f'clips/{cid}/send_db', -99.0, 'the orchestra is in the hall, not in the small room with the voice')
            self.say(s, f'clips/{cid}/lp', int(15000 - 7000 * depth), 'air takes the top off a far desk')
            self.say(s, f'clips/{cid}/hp', 35 if c['seat'].get('low') else 90, 'only the low desks carry the bottom')
