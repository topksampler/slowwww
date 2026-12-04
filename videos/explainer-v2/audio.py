import sys, json, subprocess
sys.path.insert(0, '..'); from softaudio import *
T = json.load(open('timing.json')); total = sum(b['dur'] for b in T) + 0.5
ev = json.load(open('events.json')); bus = Bus(total)
bus.x += drawing_bed(ev, total)[:len(bus.x)]
for e in ev:
    if e['k'] == 'cam': bus.add(e['t'] - 0.1, swoosh(e['d'] + 0.3, 0.03, 150, 600))
# soft notes only on the big reveals: (time in seconds from scene)
starts = [0]; [starts.append(starts[-1] + b['dur']) for b in T]
for t, idx in [(starts[0] + 0.1, 0), (starts[2] + 0.82 * T[2]['dur'], 3), (starts[3] + 0.5 * T[3]['dur'], 4),
               (starts[5] + 0.4 * T[5]['dur'], 2), (starts[6] + 0.88 * T[6]['dur'], 5), (starts[7] + 0.62 * T[7]['dur'], 1)]:
    bus.add(t, tap(idx, 0.035, 1.2))
save('sfx.wav', reverb(bus.x, 0.3), total); save('bgm.wav', music(total), total)
subprocess.run(['ffmpeg','-y','-v','error','-i','narration.m4a','-i','sfx.wav','-i','bgm.wav','-filter_complex',MIX.format(mv=1.3,sv=1.0),'-map','[out]','-c:a','aac','-b:a','192k','mix.m4a'],check=True)
