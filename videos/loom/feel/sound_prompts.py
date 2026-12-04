"""v5: the prompts for the sound library, 2 or 3 short concrete prompts per class, 3 seeds each. The animal is a guanaco (llama-like); the
setting is a dry windy plain. kind: one (one-shots, cut at onsets), bed (loops or stretches), or both (a bed and one-shots cut from it).
  python3 -m feel.sound_prompts OUT.json  -> the jobs list for feel/modal_sound.py"""
import json, sys
NEG = "music, melody, speech, voice, low quality, hiss"
SEEDS = [11, 23, 37]
LIB = {
 'chew':  ('one', 2.5, 'an animal chewing dry grass', ["a single dry crunchy bite, close microphone, no background",
                                                        "a llama chewing dry grass, crunchy jaw, close microphone, quiet outdoors",
                                                        "three crisp crunchy chews of dry hay, close up, no background"]),
 'lick':  ('one', 2.0, 'an animal licking its lips', ["a single wet lip smack of an animal, close microphone, no background",
                                                      "an animal licking its lips, two short wet smacks, close up, quiet"]),
 'sniff': ('one', 2.0, 'an animal sniffing', ["a llama sniffing the ground, two short sharp sniffs through the nose, close microphone",
                                              "a single short animal sniff, nostrils, close up, no background"]),
 'graze': ('one', 3.0, 'an animal tearing dry grass', ["an animal tearing a tuft of dry grass with its teeth, short rip, close up",
                                                       "dry grass rustling and being pulled from the ground, short tugs, outdoors"]),
 'steps': ('one', 3.0, 'hooves walking on dry ground', ["small hooves stepping on dry sand, steady pace, outdoors",
                                                        "a single soft hoof step on dry dirt, close microphone, no background",
                                                        "an animal walking slowly on dry gravel, footsteps, outdoors"]),
 'gallop': ('one', 3.0, 'an animal galloping on dry ground', ["a llama galloping on dry dirt, fast hoof beats, outdoors",
                                                               "hooves running on hard dry ground, quick rhythmic footsteps"]),
 'drag':  ('both', 5.0, 'something dragged across sand', ["a body being dragged slowly across dry sand and gravel, scraping",
                                                          "a heavy sack scraping along dry dirt, continuous scrape, outdoors"]),
 'breath': ('one', 3.0, 'an animal breathing hard', ["a llama panting, short heavy breaths through the nose, close microphone",
                                                     "a single heavy exhale of a large animal, close up, no background"]),
 'grumble': ('both', 4.0, 'an animal grumbling low', ["a low grumbling growl of a llama, annoyed, close microphone",
                                                       "a grumpy animal muttering low in its throat, short grunts"]),
 'head_shake': ('one', 2.0, 'an animal shaking its head', ["an animal shaking its head quickly, ears flapping, fur flutter, close up",
                                                           "a quick flap of ears and a fur shake, short, no background"]),
 'shock': ('one', 2.0, 'an electric shock zap', ["a sharp electric shock zap, a loud crackling snap of electricity",
                                                 "a single electric spark snap from an electric fence, short crack",
                                                 "a powerful electric discharge, crackling zap with a buzz"]),
 'arcing': ('bed', 5.0, 'electricity arcing and crackling', ["continuous electric arcing, buzzing crackle of high voltage",
                                                             "sparks crackling and buzzing on an electric fence wire, continuous"]),
 'thud':  ('one', 2.0, 'a body falling on the ground', ["a heavy body falling onto dry dirt, a dull thud, outdoors",
                                                        "a single deep thump of an animal landing on the ground, no background"]),
 'dust':  ('one', 2.5, 'a puff of dust and dirt', ["a puff of dust and small pebbles falling on dry ground after an impact",
                                                   "dirt and sand scattering on the ground, short, outdoors"]),
 'launch': ('one', 3.0, 'a launch blast and whoosh', ["a blast and a rising whoosh, something launched into the sky",
                                                      "a powerful explosion boom followed by a rushing whoosh upward"]),
 'whoosh': ('one', 1.5, 'a quick whoosh', ["a quick swish of air, short whoosh, no background",
                                           "a fast whoosh of movement through the air, close"]),
 'flame': ('one', 3.0, 'a fire bursting into flames', ["a dry bush bursting into flames, a whoosh of fire then crackling",
                                                       "a sudden fireball ignition, roaring flames, crackling fire",
                                                       "a burst of fire igniting, whoomp, then burning crackle"]),
 'hum':   ('bed', 5.0, 'an electric fence humming', ["an electric fence humming with a steady buzz and a ticking pulse",
                                                     "a low electrical hum of a power line, steady buzz, outdoors"]),
 'wind':  ('bed', 10.0, 'wind on an open plain', ["wind blowing across a dry open plain, steady, no birds",
                                                  "gentle desert wind, soft gusts over dry grass, outdoors ambience"]),
 'crickets': ('bed', 10.0, 'crickets at night', ["crickets chirping at night on a dry plain, quiet ambience",
                                                  "night ambience, a few crickets chirping, light wind"]),
}
def jobs():
    out = []
    for c, (kind, sec, ctext, ps) in LIB.items():
        for i, pr in enumerate(ps): out.append({'id': f'{c}_p{i}', 'cls': c, 'kind': kind, 'prompt': pr, 'negative': NEG, 'seconds': sec, 'seeds': SEEDS, 'clap_text': ctext})
    return out
if __name__ == '__main__':
    J = jobs(); json.dump(J, open(sys.argv[1], 'w'), indent=1); print(len(J), 'prompts,', sum(len(j['seeds']) for j in J), 'clips')
