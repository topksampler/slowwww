import sys, json, subprocess, numpy as np
sys.path.insert(0, '..'); from softaudio import *
T = json.load(open('timing.json'))
durs = [b['dur'] + 0.25 for b in T]; st = np.concatenate([[0], np.cumsum(durs)[:-1]]); total = sum(durs) + 0.8
W = lambda i, k: st[i] + T[i]['words'][k][1]
b = Bus(total); a = b.add
for i in range(1, len(st)): a(st[i] - 0.25, swoosh(0.45, 0.03, 200, 900))          # scene cuts: soft air
for i in range(5): a(0.1 + i * 0.12, tap(i, 0.025))
for j in range(3): a(W(0, 7) + j * 0.08, tap(4 + j, 0.045))
w = [W(1, k) for k in range(10)]
a(w[0], tap(2, 0.04))
for k in range(0, 40, 3): p = 1 - (1 - (k + 1) / 40) ** (1 / 3); a(w[0] + p * 1.1, tick(0.018))
a(w[3], tap(3, 0.04)); a(w[4], tap(5, 0.04)); a(w[7], tap(6, 0.04))
for i in range(3): a(w[7] + i * 0.15 + 0.2, paper(0.06))
w = [W(2, k) for k in range(6)]
a(w[2] - 0.35, swoosh(0.4, 0.04, 200, 1000)); a(w[2] + 0.2, boom(0.22)); a(w[2] + 0.3, sketch(0.4))
w = [W(3, k) for k in range(8)]
a(w[6] - 0.2, swoosh(0.7, 0.045)); a(w[6], tap(5, 0.045)); a(w[7] + 0.1, boom(0.09)); a(w[7] + 0.12, paper(0.07))
for i in range(4): a(st[4] + 0.1 + i * 0.28, swoosh(0.55, 0.03)); a(st[4] + 0.5 + i * 0.28, paper(0.045))
a(W(4, 5), tap(6, 0.045)); a(W(4, 5) + 0.1, sketch(0.5))
w = [W(5, k) for k in range(11)]
a(w[0] - 0.15, swoosh(0.65, 0.04)); a(w[4], tap(4, 0.04)); a(w[5], tap(2, 0.03))
a(w[6] - 0.2, swoosh(0.7, 0.04)); a(w[6] + 0.4, paper(0.05)); a(w[7], tap(5, 0.04))
a(st[6] + 0.2, chime(0.05))
save('sfx_soft.wav', reverb(b.x, 0.28), total); save('bgm_soft.wav', music(total), total)
subprocess.run(['ffmpeg','-y','-v','error','-i','narration.m4a','-i','sfx_soft.wav','-i','bgm_soft.wav','-filter_complex',MIX.format(mv=1.3,sv=1.0),'-map','[out]','-c:a','aac','-b:a','192k','mix_soft.m4a'],check=True)
