"""Original soundtrack for the sold-out clip: 150 BPM synth music + SFX + Arabic voice + giant echoing "SOLD OUT" (Pedalboard effects)."""
import numpy as np, wave, pathlib, sys, soundfile as sf
from scipy.signal import butter, sosfilt, resample_poly
H=pathlib.Path(__file__).parent; SR=44100; D=11.2; N=int(SR*D); B=.4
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
for b in range(21):
    t=b*B; intro=b<6
    if 6<=b<12: continue            # music drops out: only the giant voice and the sub
    root,tri=ch[b//4] if intro else ch[((b-12)//4)%4]
    if not intro or b%2==0: add(mus,kick(),t,.85)
    if not intro and b%2==1: add(mus,clap(),t,.55)
    for e in range(4): add(mus,hat(),t+e*B/4,.12 if e%2 else .2)
    if not intro:
        for e in(.5,): add(mus,saw(hz(root),.2,9,900),t+e*B,.8)
        for n in tri: add(mus,saw(hz(n),.36,5),t+(B/2 if b%2 else 0),.17)
    for e in range(4 if intro else 2):
        n=tri[(b*2+e)%3]+12*(1+((b+e)%2)); add(mus,pluck(hz(n)),t+e*B/(4 if intro else 2),.13)
for i,n in enumerate([74,78,81,86]): add(mus,pluck(hz(n),.4),8.0+i*.1,.3)
for n in(50,62,66,69,74): add(mus,saw(hz(n),1.2,2.4,3000),8.4,.2)
add(mus,kick(),8.4,.9)
# riser + ticks while the meter fills
t=T(1.5); add(fx,np.sin(2*np.pi*(200*t+330*t*t))*(t/1.5)**2,.85,.13); add(fx,filt(rng.normal(size=len(t)),3000,'high')*(t/1.5)**2,.85,.1)
for i in range(14): add(fx,pluck(1100+60*i,.06),.8+1.5*(i/14)**.8,.16)
for w in(0,4.5,6.05,7.7): add(fx,whoosh(),w,.75)
for w,g in((2.4,.7),(4.8,.6),(5.2,.2),(6.4,.4),(8.4,.7)): add(fx,boom(),w,g)
for i,f in enumerate((1175,1480,1760)): add(fx,ding(f),8.0+.07*i,.12); add(fx,ding(f),2.5+.07*i,.1)
# voices (slightly raised and tightened for energy)
from pedalboard import Pedalboard,Compressor,HighpassFilter,HighShelfFilter,Reverb
def load(n):
    x,sr=sf.read(H/f'{n}.wav'); x=resample_poly(x,SR,sr) if sr!=SR else x
    a=np.where(abs(x)>.02*abs(x).max())[0]; x=x[max(0,a[0]-900):a[-1]+5000]; return (x/abs(x).max()).astype('f4')
def voice(n):   # studio polish only: no pitch change, no distortion
    x=Pedalboard([HighpassFilter(85),Compressor(-20,3,4,90),HighShelfFilter(5000,2.5),Reverb(room_size=.22,wet_level=.09,dry_level=.95)])(np.pad(load(n),(0,6000)),SR)
    return x/abs(x).max()
V=sys.argv[1] if len(sys.argv)>1 else 'f'     # f = woman, m = man
for n,t in((V+'_ar1',4.86),(V+'_ar2',6.7)):
    v=voice(n); print(n,t,round(t+len(v)/SR,2)); add(vo,v,t,.9)
# giant voice: three pitch layers -> saturation -> bass -> beat-synced echo + cathedral reverb
from pedalboard import (Pedalboard,PitchShift,Distortion,LowShelfFilter,HighShelfFilter,Compressor,Delay,Reverb,Limiter,Gain,HighpassFilter)
raw=load('en_big'); L=int(3.3*SR); raw=np.pad(raw,(int(.0*SR),L-len(raw))).astype('f4')
lay=lambda st,g:PitchShift(semitones=st)(raw,SR)*g
dry=raw+lay(-3,.6)+lay(-12,.25)+filt(raw,1500,'high').astype('f4')*.9
dry=Pedalboard([Distortion(drive_db=3),LowShelfFilter(140,5),HighShelfFilter(2500,6),Compressor(-20,5,3,120)])(dry.astype('f4'),SR); dry/=abs(dry).max()
t=np.arange(L)/SR; dry=dry*(1-.05*(.5+.5*np.sin(2*np.pi*17*t)))            # 17 Hz tremble
st=np.stack([dry,dry]).astype('f4')
echo=Pedalboard([HighpassFilter(180),Delay(.4,.55,1.0)])(st,SR)
echo[1]=np.roll(echo[1],int(.018*SR)); echo[1,:int(.018*SR)]=0
rev=Pedalboard([Reverb(room_size=.95,damping=.35,wet_level=1,dry_level=0,width=1)])(st+echo*.4,SR); rev/=abs(rev).max()
wetin=np.clip((t-.45)/.5,.25,1); big=st*1.25+echo*.6*wetin+rev*.38*wetin; big*=np.clip((L/SR-t)/.6,0,1)
def sub(d): # floor-shaking rumble
    t=T(d); return np.sin(2*np.pi*(44-5*t/d)*t)*(.6+.4*np.sin(2*np.pi*8.5*t))*np.exp(-t*1.1)*np.minimum(1,t/.02)
giant=np.zeros((2,N))
for w,g in((2.55,1.0),(8.55,.95)):
    i=int(w*SR); n=min(L,N-i); giant[:,i:i+n]+=big[:,:n]*g; add(fx,sub(2.2),w,.4)
from scipy.io import wavfile; wavfile.write('/tmp/giant.wav',SR,(big.T*.5).astype('f4'))
tail=np.arange(N)/SR; giant*=np.where((tail>4.5)&(tail<8.4),np.clip(1-(tail-4.5)/.35,0,1),1)
env=filt(abs(vo),8,'low'); duck=1-.88*np.clip(env/.06,0,1); duck*=np.where((tail>8.5)|((tail>2.5)&(tail<4.6)),.5,1)
wavfile.write('/tmp/vo_'+V+'.wav',SR,vo.astype('f4'))
mix=(mus*.5+fx*.55)*duck+vo*1.2+giant*1.15
mix*=np.clip((D-tail)/.3,0,1)
mix=Pedalboard([Compressor(-16,3,5,120),Gain(9),Limiter(-1.0,80)])(mix.astype('f4'),SR); mix*=.93/abs(mix).max()
with wave.open(str(H/f'audio_{V}.wav'),'wb') as w:
    w.setnchannels(2);w.setsampwidth(2);w.setframerate(SR);w.writeframes((mix.T*32767).astype('<i2').tobytes())
