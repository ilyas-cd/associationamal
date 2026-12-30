"""85 x 200 cm roll-up (1440 x 3388 css px), no white cards: logos sit directly on the blue."""
import re,numpy as np,cv2
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
# ---- logos for a dark background
def L(n): return np.asarray(Image.open(f'logos/{n}.png').convert('RGB'),'f4')
def save(n,rgb,a): Image.fromarray(np.dstack([rgb.clip(0,255),a.clip(0,1)*255]).astype('u1')).save(f'logos/dark/{n}.png')
def ink(c,r=60): # white paper -> transparent, colours kept
    a=np.clip((255-c.min(2))/r,0,1)[...,None];return np.where(a>.02,(c-(1-a)*255)/np.maximum(a,.02),c),a[...,0]
W=np.array([255,255,255],'f4')
for n in('dar','hb'): # keep the metallic shading, but in light golds that read on navy
    c=L(n);a=np.clip((248-c.min(2))/95,0,1);t=cv2.GaussianBlur(np.clip((c.mean(2)-95)/110,0,1),(0,0),2)[...,None]
    save(n,np.array([222,164,62],'f4')*(1-t)+np.array([255,231,158],'f4')*t,a)
c=L('wr');save('wr',c*0+W,1-c.mean(2)/255)
c=L('orthoptie');save('orthoptie',c*0+W,(255-c[...,0])/225)
c=L('lk');f,a=ink(c);gold=np.clip((c[...,0]-c[...,2]-18)/20,0,1);gold=cv2.dilate(gold,np.ones((3,3)))[...,None];an=1-c.mean(2)/255;save('lk',f*1.08*gold+W*(1-gold),np.where(gold[...,0]>.5,a,an))
c=L('printica');f,a=ink(c,90);org=np.clip((c[...,0]-c[...,2]-20)/20,0,1)[...,None];lt=((c[...,1]>58)&(c[...,2]>150)&(c[...,0]<60))[...,None];h,w=a.shape;lt[:,int(w*.2):]=False
save('printica',f*org+(1-org)*np.where(lt,np.array([176,205,255],'f4'),W),np.where(org[...,0]>.5,a,np.clip((255-c[...,0])/235,0,1)))
c=L('c3s');blue=((c[...,1]>70)&(c[...,2]>130)&(c[...,2]-c[...,0]>70))[...,None];blue[:,int(c.shape[1]*.43):]=False;bl=cv2.dilate(blue.astype('u1'),np.ones((9,9)))[...,None];bl[:,int(c.shape[1]*.145):int(c.shape[1]*.275)]=0
save('c3s',np.where(bl>0,np.array([86,172,255],'f4'),W),np.clip((255-c[...,0])/225,0,1))
for n,col in(('ousayd',(226,186,84)),('hajar',(232,184,82))):
    i=np.asarray(Image.open(f'logos/{n}.png'));save(n,np.zeros(i.shape[:2]+(3,),'f4')+np.array(col,'f4'),i[...,3]/255)
Image.open('logos/perfect.png').save('logos/dark/perfect.png')
# ---- background: header art on top, characters at the bottom, new sky and ribbons between
k=4900/1440;H=3388;src=cv2.imread('bg_nocards.jpg')[...,::-1].astype('f4');gh,gw=round(H*k),src.shape[1];R=lambda v:round(v*k)
rng=np.random.default_rng(11)
sky=np.zeros((H//4,360,3),'f4')+np.array([6,27,92],'f4')
for g,amp in((5,.20),(12,.13),(30,.06)): sky*=1+amp*cv2.resize(rng.normal(size=(int(g*2.35),g)).astype('f4'),(360,H//4),interpolation=cv2.INTER_CUBIC)[...,None].clip(-2,2)
out=cv2.resize(sky,(gw,gh),interpolation=cv2.INTER_CUBIC)
for _ in range(520):
    x,y,q=int(rng.integers(0,gw)),int(rng.integers(R(640),R(2950))),rng.random();r=1.5+q**3*8;cv2.circle(out,(x,y),int(r),(255,226,150) if rng.random()>.45 else (190,210,255),-1,cv2.LINE_AA)
def sparkle(x,y,s):
    for dx,dy in((1,0),(0,1)):
        for t in range(int(s)): 
            w=(1-t/s)**2;rad=max(1,int(s*.07*w))
            for z in(-1,1): cv2.circle(out,(int(x+z*dx*t),int(y+z*dy*t)),rad,(255,232,170),-1,cv2.LINE_AA)
for x,y,s in((60,1215,24),(1392,1290,20),(48,1880,18),(1385,1905,26),(62,2150,14)): sparkle(x*k,y*k,s*k)
def put(y0,y1,Y,mask,flip=False):
    p=src[R(y0):R(y1)];p=p[:,::-1] if flip else p;h=p.shape[0];Y=R(Y);out[Y:Y+h]=out[Y:Y+h]*(1-mask[:h])+p*mask[:h]
def ramp(h,a,b): # feather a px at the top, b px at the bottom
    y=np.arange(h)/k;m=np.ones(h,'f4');hh=h/k
    if a:m*=np.clip(y/a,0,1)
    if b:m*=np.clip((hh-y)/b,0,1)
    return (m*m*(3-2*m))[:,None,None].astype('f4')
x=np.arange(gw)/k
yy=np.arange(src.shape[0])/k
def smooth(y0,y1,x0,x1,sg):
    p=src[R(y0):R(y1),R(x0):R(x1)];b=cv2.GaussianBlur(p,(0,0),sg*k);h,w=p.shape[:2]
    m=np.minimum(1,np.minimum(np.arange(h),np.arange(h)[::-1])/(h*.35))[:,None]*np.minimum(1,np.minimum(np.arange(w),np.arange(w)[::-1])/(w*.12))[None];src[R(y0):R(y1),R(x0):R(x1)]=p*(1-m[...,None])+b*m[...,None]
smooth(697,760,60,1400,14);smooth(676,722,70,470,9);smooth(684,716,985,1395,9)
def fade(x0,x1,y0,y1): # dissolve cut clouds into the sky; x1 = cloud side
    a,b=sorted((R(x0),R(x1)));p=src[R(y0):R(y1),a:b];t=np.linspace(0,1,b-a,dtype='f4');t=t if x1>x0 else t[::-1];t=(t*t*(3-2*t))[None,:,None]
    e=R(x0)-(R(8) if x1>x0 else -R(8));c=cv2.GaussianBlur(src[R(y0):R(y1),e-3:e+3].mean(1,keepdims=True),(0,0),25)
    m=np.minimum(1,np.minimum(np.arange(p.shape[0]),np.arange(p.shape[0])[::-1])/60)[:,None,None];src[R(y0):R(y1),a:b]=p*(1-m)+m*(p*t+c*(1-t))
fade(1334,1412,1040,1602);fade(109,58,1040,1500);fade(109,86,1480,1604)
side=np.clip((np.abs(x-720)-505)/110,0,1)[None,:,None].astype('f4')
h=R(960);put(0,960,0,ramp(h,0,240))
h=R(930)-R(505);put(505,930,1370,ramp(h,150,150)*side,True)
h=R(2000)-R(1052);put(1052,2000,2340,ramp(h,70,0))
tail=out[R(3288)-60:R(3288)-4].mean(0,keepdims=True) if 0 else src[-30:];n=gh-R(3248)
z=cv2.resize(cv2.GaussianBlur(src[-R(14):],(0,0),190).mean(0,keepdims=True),(gw,gh-R(3288)+R(26)))*np.linspace(1,.62,gh-R(3288)+R(26),dtype='f4')[:,None,None];m=ramp(z.shape[0],26,0);out[-z.shape[0]:]=out[-z.shape[0]:]*(1-m)+z*m
Image.fromarray(out.clip(0,255).astype('u1')).save('bg_rollup.jpg',quality=95,subsampling=0)
# ---- page
s=open('build.py').read();Q=eval(re.search(r'^Q=(.*)$',s,re.M).group(1))
def card(l,u,i): return f'<div class="card"><div class="lg"><img class="{l}" src="logos/dark/{l}.png"></div><div class="q"><img src="logos/qr_{l}.svg"></div><b>@{u}</b></div>'
c=[card(l,u,i) for i,(l,u) in enumerate(Q)]
open('rollup.html','w').write('''<!DOCTYPE html><meta charset="utf-8"><style>*{box-sizing:border-box;margin:0}
body{width:1440px;height:3388px;position:relative;overflow:hidden;font-family:"Poppins",sans-serif}.a{position:absolute}
.g{display:grid;gap:20px}.card{border:3px solid #e9bd62;border-radius:34px;background:linear-gradient(165deg,rgba(26,72,190,.50),rgba(5,20,80,.72) 60%,rgba(3,12,56,.80));box-shadow:0 0 0 6px rgba(5,18,72,.6),0 0 30px rgba(255,205,100,.28),inset 0 0 50px rgba(90,150,255,.16);display:flex;flex-direction:column;align-items:center;padding:20px 22px 14px;min-width:0;min-height:0}
.lg{flex:1;width:100%;min-height:0;display:flex;align-items:center;justify-content:center;filter:drop-shadow(0 5px 9px rgba(0,0,20,.55))}.lg img{max-width:88%;max-height:96%;width:88%;height:96%;object-fit:contain}
.lg .c3s{width:98%;max-width:98%}.q{background:#fff;border-radius:16px;padding:13px;margin-top:14px;line-height:0;box-shadow:0 5px 16px rgba(0,0,20,.5)}.q img{width:138px;height:138px}
.card b{margin-top:9px;font-size:20px;font-weight:600;color:#ffe3a3;white-space:nowrap}
</style><img class="a" src="bg_rollup.jpg" style="left:0;top:0;width:1440px;height:3388px">
<img class="a" src="logos/amal.png" style="left:530px;top:2px;width:384px;height:216px;object-fit:contain;mix-blend-mode:multiply">
<div class="a g" style="left:96px;top:745px;width:1248px;height:1912px;grid-template:repeat(4,1fr)/1fr 1fr">'''+''.join(c[:8])+'''</div>
<div class="a g" style="left:278px;top:2677px;width:884px;height:463px;grid-template:1fr/1fr 1fr">'''+''.join(c[8:])+'''</div>''')
