# Synthesized horror sound kit (no external samples). Deterministic.
import numpy as np, wave, os, sys
SR=48000; out=sys.argv[1]; rng=np.random.default_rng(7)
def save(name,x,peak=0.9):
    x=np.asarray(x,np.float64)
    if x.ndim==1: x=np.stack([x,x],1)
    x=x/ (np.abs(x).max()+1e-9)*peak
    d=(x*32767).astype(np.int16)
    with wave.open(os.path.join(out,name),'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(d.tobytes())
def t(sec): return np.arange(int(sec*SR))/SR
def lp(x,a):  # one-pole lowpass, a in (0,1)
    y=np.empty_like(x); s=0.0
    for i,v in enumerate(x): s+=a*(v-s); y[i]=s
    return y
def lpf(x,fc):  # fft lowpass
    X=np.fft.rfft(x); f=np.fft.rfftfreq(len(x),1/SR); X[f>fc]=0; return np.fft.irfft(X,len(x))
def bpf(x,lo,hi):
    X=np.fft.rfft(x); f=np.fft.rfftfreq(len(x),1/SR); X[(f<lo)|(f>hi)]=0; return np.fft.irfft(X,len(x))
def env(n,a,r):
    e=np.ones(n); A=int(a*SR); R=int(r*SR)
    if A: e[:A]=np.linspace(0,1,A)
    if R: e[-R:]*=np.linspace(1,0,R)**2
    return e
# drone bed 46 s: detuned low saws + filtered noise wind, slow swell
DL=float(sys.argv[2]) if len(sys.argv)>2 else 46
T=t(DL); L=len(T)
d=np.zeros(L)
for f,ph in [(43.65,0),(43.9,1),(65.4,2),(87.3,.5),(92.5,1.7)]:
    d+=np.sin(2*np.pi*f*T+ph)*(0.5 if f<70 else 0.25)
d+= bpf(rng.standard_normal(L),200,900)*0.6*(0.5+0.5*np.sin(2*np.pi*T/9))
d*=0.55+0.45*np.clip(T/(DL*0.85),0,1)
d*=env(L,2.0,3.0)
R=d.copy(); R[1200:]=d[:-1200]
save('drone.wav',np.stack([d,R],1),0.6)
# impact: sub boom + noise crack
x=t(2.2); n=len(x)
boom=np.sin(2*np.pi*(55*np.exp(-x*3)+30)*x)*np.exp(-x*2.2)
crack=lpf(rng.standard_normal(n),3000)*np.exp(-x*14)
save('impact.wav',boom*1.0+crack*0.5,0.95)
# whoosh: noise band sweep
x=t(1.0); n=len(x); w=rng.standard_normal(n)
seg=[bpf(w[i:i+4800],300+i/n*3000,900+i/n*5000) for i in range(0,n,4800)]
wh=np.concatenate(seg)[:n]*np.sin(np.pi*x/1.0)**2
save('whoosh.wav',wh,0.7)
# heartbeat: two thumps, 4 beats
x=t(4.0); hb=np.zeros(len(x))
def thump(at,amp):
    i=int(at*SR); k=t(0.25); s=np.sin(2*np.pi*48*k)*np.exp(-k*22)*amp
    hb[i:i+len(s)]+=s[:len(hb)-i]
for b in range(4):
    thump(b*0.95,1); thump(b*0.95+0.24,0.7)
save('heartbeat.wav',lpf(hb,180),0.95)
# tv static
x=t(5.0); st=bpf(rng.standard_normal(len(x)),800,9000)*(0.8+0.2*np.sin(2*np.pi*7*x))
save('static.wav',st*env(len(x),0.02,0.3),0.35)
# phone buzz: 175Hz square-ish, 2 pulses
x=t(1.3); bz=np.sign(np.sin(2*np.pi*175*x))*0.6+np.sin(2*np.pi*350*x)*0.3
gate=((x%0.65)<0.42).astype(float); bz=lpf(bz*gate,1200)
save('buzz.wav',bz,0.6)
# notification ping
x=t(0.9); pg=(np.sin(2*np.pi*1320*x)+0.5*np.sin(2*np.pi*1980*x))*np.exp(-x*6)
save('ping.wav',pg,0.5)
# typing tick
x=t(0.04); tk=bpf(rng.standard_normal(len(x)),1500,6000)*np.exp(-x*160)
save('tick.wav',tk,0.5)
# lock: metal slide + clunk
x=t(0.9); n=len(x); sl=bpf(rng.standard_normal(n),2000,7000)*np.clip(1-x/0.35,0,1)*0.4
cl=np.zeros(n); i=int(0.35*SR); k=t(0.5); c=(np.sin(2*np.pi*140*k)+0.6*np.sin(2*np.pi*610*k)+0.3*np.sin(2*np.pi*1730*k))*np.exp(-k*16)
cl[i:i+len(c)]=c[:n-i]
save('lock.wav',sl+cl,0.9)
# breath: filtered noise inhale/exhale
x=t(3.0); n=len(x); br=bpf(rng.standard_normal(n),300,2500)
e=np.sin(np.clip(x/1.3,0,1)*np.pi)**2*0.8 + np.sin(np.clip((x-1.5)/1.4,0,1)*np.pi)**2
save('breath.wav',br*e,0.55)
# sting: dissonant screech cluster rising
x=t(3.0); n=len(x); sg=np.zeros(n)
for f in [880,932,1245,1318,1864]:
    sg+=np.sin(2*np.pi*f*(1+0.04*x)*x+rng.random()*6)
sg*=env(n,0.03,1.6)*(1+0.3*np.sin(2*np.pi*11*x))
sg+=bpf(rng.standard_normal(n),2000,8000)*env(n,0.01,2.0)*0.6
save('sting.wav',sg,0.55)
# riser 3 s
x=t(3.0); n=len(x); rs=bpf(rng.standard_normal(n),400,6000)*(x/3)**2
rs+=np.sin(2*np.pi*(80+220*(x/3)**2)*x)*(x/3)**2
save('riser.wav',rs*env(n,0,0.05),0.6)
# creak: slow stick-slip friction
x=t(1.6); n=len(x); f0=180+60*np.sin(2*np.pi*0.7*x)
ph=np.cumsum(2*np.pi*f0/SR); ck=np.sign(np.sin(ph))*(0.5+0.5*np.sin(2*np.pi*23*x))
ck=bpf(ck,300,3500)*env(n,0.1,0.4)
save('creak.wav',ck,0.6)
# footsteps x4
x=t(2.0); st=np.zeros(len(x))
for k in range(4):
    i=int(k*0.48*SR); kk=t(0.18); s1=lpf(rng.standard_normal(len(kk)),900)*np.exp(-kk*30)+np.sin(2*np.pi*70*kk)*np.exp(-kk*25)
    st[i:i+len(s1)]+=s1[:len(st)-i]
save('steps.wav',st,0.7)
# click (flashlight)
x=t(0.08); save('click.wav',bpf(rng.standard_normal(len(x)),2000,8000)*np.exp(-x*120),0.6)
# fridge hum
x=t(5.0); hm=(np.sin(2*np.pi*50*x)+0.5*np.sin(2*np.pi*100*x)+0.2*np.sin(2*np.pi*150*x))*env(len(x),0.3,0.5)
save('hum.wav',hm,0.4)
# pop (caption)
x=t(0.12); save('pop.wav',np.sin(2*np.pi*(600+900*np.exp(-x*40))*x)*np.exp(-x*35),0.5)
print('ok')
