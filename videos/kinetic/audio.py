import json, wave, numpy as np
SR=44100; rng=np.random.default_rng(7)
T=json.load(open('timing.json'))
durs=[b['dur']+0.25 for b in T]; st=np.concatenate([[0],np.cumsum(durs)[:-1]]); total=sum(durs)+0.8
W=lambda i,k: st[i]+T[i]['words'][k][1]
def env(n,a,d):  # attack, exp decay
    t=np.arange(n)/SR; e=np.exp(-t/d); a_n=max(1,int(a*SR)); e[:a_n]*=np.linspace(0,1,a_n); return e
def lp(x,fc):  # windowed-sinc lowpass
    n=101; h=np.sinc(2*fc/SR*(np.arange(n)-50))*np.hamming(n); h/=h.sum(); return np.convolve(x,h,'same')
def hp(x,fc): return x-lp(x,fc)
def pop(f0=900,f1=300,L=0.09):
    n=int(L*SR); t=np.arange(n)/SR; f=np.geomspace(f0,f1,n); ph=2*np.pi*np.cumsum(f)/SR
    return np.sin(ph)*env(n,0.002,L/4)
def tick():
    n=int(0.025*SR); x=hp(rng.standard_normal(n),3000)*env(n,0.0005,0.004)*0.6; p=pop(2400,1800,0.02); x[:len(p)]+=p*0.3; return x
def whoosh(L=0.45,up=True):
    n=int(L*SR); x=rng.standard_normal(n); out=np.zeros(n); seg=1024
    for s in range(0,n,seg):
        p=s/n; fc=(400+3500*p) if up else (3900-3500*p); out[s:s+seg]=lp(x[s:s+seg+0],fc)[:len(out[s:s+seg])]
    e=np.sin(np.pi*np.linspace(0,1,n))**2; return out*e*1.4
def impact():
    n=int(0.7*SR); t=np.arange(n)/SR; f=np.geomspace(120,40,n); body=np.sin(2*np.pi*np.cumsum(f)/SR)*env(n,0.001,0.18)
    crack=lp(rng.standard_normal(n),2500)*env(n,0.0005,0.03)
    return np.tanh((body*1.3+crack*0.8)*1.5)*0.9
def slap():  # paper landing
    n=int(0.12*SR); return lp(hp(rng.standard_normal(n),600),5000)*env(n,0.001,0.025)*0.9
def scribble(L=0.45):
    n=int(L*SR); t=np.arange(n)/SR; x=hp(rng.standard_normal(n),2500)
    am=0.5+0.5*np.sin(2*np.pi*14*t+np.sin(2*np.pi*3*t)*2); return x*am*np.sin(np.pi*t/L)*0.25
def chime():
    n=int(1.6*SR); t=np.arange(n)/SR; out=np.zeros(n)
    for i,f in enumerate([880,1318.5,1760]):
        d=int(i*0.07*SR); out[d:]+=np.sin(2*np.pi*f*t[:n-d])*env(n-d,0.003,0.5)*(0.5/(i+1))
    return out
sfx=np.zeros(int(total*SR)+SR)
def add(t,s,g=1.0):
    i=int(t*SR); 
    if i<0: return
    sfx[i:i+len(s)]+=s[:len(sfx)-i]*g
# scene cuts
for i in range(1,len(st)): add(st[i]-0.12,whoosh(0.28),0.35)
# scene 0
for i in range(5): add(0.1+i*0.12,pop(700+i*80,350,0.07),0.25)
for j in range(3): add(W(0,7)+j*0.08,pop(1100+j*150,500,0.08),0.45)
# scene 1
w=[W(1,k) for k in range(10)]
add(w[0],pop(800,300),0.4)
for k in range(40):  # counter ticks follow outCubic over 1.1s
    p=1-(1-(k+1)/40)**(1/3); add(w[0]+p*1.1,tick(),0.35)
add(w[3],pop(800,300),0.4); add(w[4],pop(1200,500),0.4)
for i in range(3): add(w[7]+i*0.15+0.2,slap(),0.7)
add(w[7],pop(1200,500),0.4)
# scene 2
w=[W(2,k) for k in range(6)]
add(w[2]-0.32,whoosh(0.35,True),0.5); add(w[2]+0.25,impact(),0.9); add(w[2]+0.3,scribble(0.4),0.9)
# scene 3
w=[W(3,k) for k in range(8)]
add(w[6]-0.15,whoosh(0.55),0.55); add(w[6],pop(1100,450),0.45)
add(w[7]+0.15,impact()[:int(0.25*SR)],0.5); add(w[7]+0.15,slap(),0.8)
# scene 4
for i in range(4): add(st[4]+0.15+i*0.28,whoosh(0.4),0.35); add(st[4]+0.15+i*0.28+0.4,slap(),0.5)
add(W(4,5),pop(1100,450),0.4); add(W(4,5)+0.1,scribble(0.5),0.9)
# scene 5
w=[W(5,k) for k in range(11)]
add(w[0]-0.1,whoosh(0.5),0.45); add(w[4],pop(900,400),0.4); add(w[5],pop(1300,700,0.06),0.3)
add(w[6]-0.15,whoosh(0.55),0.45); add(w[6]+0.4,slap(),0.5); add(w[7],pop(1000,450),0.4)
# scene 6
for i in range(7): add(st[6]+0.05+i*0.05,pop(600+i*90,400,0.05),0.15)
add(st[6]+0.45,chime(),0.45)
# ---------- bgm: soft lo-fi loop ----------
bpm=92; beat=60/bpm; n=int(total*SR)+SR; t=np.arange(n)/SR; bgm=np.zeros(n)
chords=[[53,57,60,64],[52,55,59,62],[50,53,57,60],[48,52,55,59]]  # Fmaj7 Em7 Dm7 Cmaj7
mf=lambda m:440*2**((m-69)/12)
bar=4*beat
for b in range(int(total/bar)+2):
    c=chords[b%4]; s=int(b*bar*SR); L=int(bar*SR); tt=np.arange(L)/SR
    e=np.minimum(1,tt/0.25)*np.exp(-tt/3.0)
    pad=sum(np.sin(2*np.pi*mf(m)*tt)+0.3*np.sin(2*np.pi*mf(m)*2.003*tt) for m in c)*e*0.05
    bass=np.sin(2*np.pi*mf(c[0]-12)*tt)*np.exp(-(tt%beat*2)/beat*1.5)*0.09
    seg=pad+bass; bgm[s:s+L]+=seg[:max(0,n-s)][:len(bgm[s:s+L])]
    for q in range(4):  # kick on 1,3; hat on offbeats
        k0=int((b*bar+q*beat)*SR)
        if q in (0,2):
            kn=int(0.25*SR); kt=np.arange(kn)/SR; kick=np.sin(2*np.pi*np.cumsum(np.geomspace(110,45,kn))/SR)*np.exp(-kt/0.09)*0.22
            bgm[k0:k0+kn]+=kick[:len(bgm[k0:k0+kn])]
        h0=int((b*bar+q*beat+beat/2)*SR); hn=int(0.04*SR)
        bgm[h0:h0+hn]+=(hp(rng.standard_normal(hn),6000)*np.exp(-np.arange(hn)/SR/0.012)*0.05)[:len(bgm[h0:h0+hn])]
bgm=lp(bgm,6000)
fade=np.ones(n); fo=int(1.5*SR); end=int(total*SR); fade[end-fo:end]=np.linspace(1,0,fo); fade[end:]=0; fade[:int(0.3*SR)]=np.linspace(0,1,int(0.3*SR))
bgm*=fade
def save(name,x):
    x=x[:int(total*SR)]; x=x/max(1e-9,np.abs(x).max())*0.9 if np.abs(x).max()>0.9 else x
    with wave.open(name,'wb') as f: f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR); f.writeframes((x*32767).astype(np.int16).tobytes())
save('sfx.wav',sfx); save('bgm.wav',bgm); print('ok',total)
