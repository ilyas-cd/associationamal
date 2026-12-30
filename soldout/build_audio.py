"""Original soundtrack for the sold-out clip: 150 BPM synth music + SFX + Arabic/English voice."""
import numpy as np, wave, pathlib
from scipy.signal import butter, sosfilt, resample_poly
H=pathlib.Path(__file__).parent; SR=44100; D=9.6; N=int(SR*D); B=.4
rng=np.random.default_rng(7)
mus=np.zeros(N); fx=np.zeros(N); vo=np.zeros(N)
def add(bus,s,t,g=1):
    i=int(t*SR); s=s[:max(0,N-i)]; bus[i:i+len(s)]+=s*g
def T(d): return np.arange(int(d*SR))/SR
def filt(x,f,k): return sosfilt(butter(2,f,k,fs=SR,output='sos'),x)
hz=lambda m:440*2**((m-69)/12)
def saw(f,d,dec=6,cut=3500):
    t=T(d); x=sum(2*((t*f*c)%1)-1 for c in(.995,1,1.006))/3
    return filt(x*np.exp(-t*dec)*np.minimum(1,t/.004),cut,'low')
def pluck(f,d=.3):
    t=T(d); return (np.sign(np.sin(2*np.pi*f*t))*.4+np.sin(2*np.pi*f*t)*.6)*np.exp(-t*11)*np.minimum(1,t/.002)
def kick():
    t=T(.28); return np.sin(2*np.pi*(48*t+95*(1-np.exp(-t*32))/32))*np.exp(-t*11)
def clap():
    t=T(.2); return filt(rng.normal(size=len(t)),[900,6500],'band')*np.exp(-t*22)
def hat(): t=T(.06); return filt(rng.normal(size=len(t)),7500,'high')*np.exp(-t*70)
def whoosh(d=.45):
    t=T(d); n=rng.normal(size=len(t)); a=filt(n,[300,1500],'band'); b=filt(n,[1500,7000],'band'); r=t/d
    return (a*(1-r)+b*r)*np.sin(np.pi*r)**2
def boom():
    t=T(1.1); s=np.sin(2*np.pi*(36*t+140*(1-np.exp(-t*20))/20))*np.exp(-t*4.2)
    n=filt(rng.normal(size=len(t)),2600,'low')*np.exp(-t*20); return np.tanh(1.8*(s+n*.9))
def ding(f):
    t=T(.9); return sum(np.sin(2*np.pi*f*h*t)*np.exp(-t*(4+3*h))/h for h in(1,2,3))
# music: I-V-vi-IV in D major
ch=[(50,[62,66,69]),(45,[61,64,69]),(47,[62,66,71]),(43,[62,67,71])]
for b in range(24):
    t=b*B; root,tri=ch[(b//4+ (0 if b<6 else 2))%4] if b<6 else ch[((b-6)//4)%4]
    intro=b<6
    if b>=22: continue
    if not intro or b%2==0: add(mus,kick(),t,.85)
    if not intro and (b-6)%2==1: add(mus,clap(),t,.55)
    for e in range(4): add(mus,hat(),t+e*B/4,.12 if e%2 else .2)
    if not intro:
        for e in(.5,): add(mus,saw(hz(root),.2,9,900),t+e*B,.8)
        for n in tri: add(mus,saw(hz(n),.36,5),t+(B/2 if b%2 else 0),.17)
    for e in range(4 if intro else 2):
        n=tri[(b*2+e)%3]+12*(1+((b+e)%2)); add(mus,pluck(hz(n)),t+e*B/(4 if intro else 2),.13)
for i,n in enumerate([74,78,81,86]): add(mus,pluck(hz(n),.4),7.2+i*.1,.3)
for n in(50,62,66,69,74): add(mus,saw(hz(n),1.2,2.4,3000),8.8-0.0,.2)
add(mus,kick(),8.8,.9)
# riser + ticks while the meter fills
t=T(1.5); add(fx,np.sin(2*np.pi*(200*t+330*t*t))*(t/1.5)**2,.85,.13); add(fx,filt(rng.normal(size=len(t)),3000,'high')*(t/1.5)**2,.85,.1)
for i in range(14): add(fx,pluck(1100+60*i,.06),.8+1.5*(i/14)**.8,.16)
for w in(0,3.72,5.25,6.9): add(fx,whoosh(),w,.75)
for w,g in((2.4,1),(4.0,.95),(4.4,.5),(5.6,.5),(7.6,.8)): add(fx,boom(),w,g)
for i,f in enumerate((1175,1480,1760)): add(fx,ding(f),7.2+.07*i,.12); add(fx,ding(f),2.5+.07*i,.1)
# voices (slightly raised and tightened for energy)
def voice(n,rate):
    w=wave.open(str(H/f'{n}.wav')); x=np.frombuffer(w.readframes(w.getnframes()),'<i2')/32768; sr=w.getframerate()
    x=resample_poly(x,SR,int(sr*rate)); a=np.where(abs(x)>.02)[0]; x=x[a[0]:a[-1]+2000]
    x=filt(x,110,'high'); x=np.tanh(2.2*x/abs(x).max()); return x/abs(x).max()
for n,t,r in(('en1',2.52,1.05),('ar1',4.08,1.06),('ar2',5.66,1.12),('en2',6.62,1.05),('en3',7.75,1.05)):
    v=voice(n,r); print(n,t,round(t+len(v)/SR,2)); add(vo,v,t,.85)
env=filt(abs(vo),8,'low'); duck=1-.62*np.clip(env/.18,0,1)
mix=(mus*.5+fx*.55)*duck+vo*.95
mix*=np.clip((D-np.arange(N)/SR)/.25,0,1)
mix=np.tanh(mix*1.15); mix*=.93/abs(mix).max()
with wave.open(str(H/'audio.wav'),'wb') as w:
    w.setnchannels(1);w.setsampwidth(2);w.setframerate(SR);w.writeframes((mix*32767).astype('<i2').tobytes())
