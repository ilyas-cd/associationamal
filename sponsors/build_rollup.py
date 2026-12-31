"""85 x 200 cm roll-up (1440 x 3388 css px), thirteen equal white cards, original logo colours."""
import re,numpy as np,cv2
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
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
smooth(1575,1632,96,300,10);smooth(1575,1632,1150,1205,10);smooth(1868,1912,300,1150,9)
side=np.clip((np.abs(x-720)-505)/110,0,1)[None,:,None].astype('f4')
h=R(960);put(0,960,0,ramp(h,0,240))
h=R(930)-R(505);put(505,930,1370,ramp(h,150,150)*side,True)
h=R(2000)-R(1052);put(1052,2000,2340,ramp(h,70,0))
tail=out[R(3288)-60:R(3288)-4].mean(0,keepdims=True) if 0 else src[-30:];n=gh-R(3248)
z=cv2.resize(cv2.GaussianBlur(src[-R(14):],(0,0),190).mean(0,keepdims=True),(gw,gh-R(3288)+R(26)))*np.linspace(1,.62,gh-R(3288)+R(26),dtype='f4')[:,None,None];m=ramp(z.shape[0],26,0);out[-z.shape[0]:]=out[-z.shape[0]:]*(1-m)+z*m
Image.fromarray(out.clip(0,255).astype('u1')).save('bg_rollup.jpg',quality=95,subsampling=0)
# ---- page
s=open('build.py').read();Q=eval(re.search(r'^Q=(.*)$',s,re.M).group(1))
Q=Q[:8]+[('taiba','taiba_patisserie_boulangerie'),('rma','bouabbous_chaymae')]+Q[8:]+[('reda','reda___events')]
for p in(('perfect','hajar'),('wr','rma')): a,b=[next(i for i,q in enumerate(Q) if q[0]==n) for n in p];Q[a],Q[b]=Q[b],Q[a]
import segno
for l,u in(*[q for q in Q if q[0] in('taiba','rma','reda')],('amal','createurs_despoir')): segno.make('https://www.instagram.com/'+u,error='q').save(f'logos/qr_{l}.svg',border=0,dark='#0a1f5c',scale=10)
IG='<svg class="ig" viewBox="0 0 100 100"><rect width="100" height="100" rx="26" fill="url(#ig)"/><rect x="21" y="21" width="58" height="58" rx="18" fill="none" stroke="#fff" stroke-width="7.5"/><circle cx="50" cy="50" r="14.5" fill="none" stroke="#fff" stroke-width="7.5"/><circle cx="67" cy="33" r="4.6" fill="#fff"/></svg>'
def card(l,u,i): return f'<div class="card {"" if i%2 else "rev"}"><div class="lg"><img class="{l}" src="logos/{l}.png"></div><div class="q"><span>{IG}Instagram</span><img src="logos/qr_{l}.svg"><b>@{u.replace("orthoptie_","orthoptie<br>_").replace("sserie_","sserie<br>_").replace("bbous_","bbous<br>_")}</b></div></div>'
c=[card(l,u,i) for i,(l,u) in enumerate(Q)]
open('rollup.html','w').write('''<!DOCTYPE html><meta charset="utf-8"><style>*{box-sizing:border-box;margin:0}@font-face{font-family:Lz;src:url(../soldout/Lalezar.ttf)}
body{width:1440px;height:3388px;position:relative;overflow:hidden;font-family:"Poppins",sans-serif}.a{position:absolute}
.g{display:grid;gap:16px 20px}.card{border:3px solid #e6b95c;border-radius:32px;background:linear-gradient(160deg,#fff,#fbf8f1);box-shadow:0 0 0 6px rgba(5,18,72,.65),0 0 30px rgba(255,205,100,.35);display:flex;align-items:center;padding:8px 14px 8px 12px;min-width:0;min-height:0}
.rev{flex-direction:row-reverse;padding:8px 12px 8px 14px}
.lg{flex:1;height:100%;min-width:0;display:flex;align-items:center;justify-content:center}.lg img{width:93%;height:92%;object-fit:contain;mix-blend-mode:multiply}.lg .perfect,.lg .hajar,.lg .ousayd{mix-blend-mode:normal}.lg .hajar,.lg .perfect{height:86%}.lg .reda{height:97%}
.q{flex:none;width:210px;height:100%;border-left:2.5px solid #ecd39a;padding-left:12px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:8px}.rev .q{border-left:0;border-right:2.5px solid #ecd39a;padding:0 12px 0 0}
.q span{display:flex;align-items:center;gap:9px;font-size:25px;font-weight:600;color:#c4246f}.ig{width:38px;height:38px}.q img{width:164px;height:164px}.q b{font-size:18.5px;line-height:1.12;font-weight:600;color:#0a1f5c;text-align:center;white-space:nowrap}
.base{left:266px;top:2872px;width:910px;height:300px;border:3px solid #e9bd62;border-radius:34px;background:radial-gradient(110% 130% at 50% 0,#17409f,#081f66 65%,#05154a);box-shadow:0 0 0 6px #06154a,0 0 26px rgba(255,207,106,.4)}
.base{display:flex;align-items:center;gap:40px;padding:0 44px 0 40px}.base .w{flex:none;width:238px;height:238px;padding:17px;background:#fff;border-radius:24px;box-shadow:0 0 0 4px #e9bd62}.base .w img{width:204px;height:204px;display:block}
.t{flex:1;text-align:center;color:#fff;font-family:Lz;text-shadow:0 4px 12px #000a;white-space:nowrap}.t i{font-style:normal;color:#ffd46b}.t em{display:block;font:600 27px Poppins;color:#ffe3a3}.t span{display:inline-flex;align-items:center;gap:12px;font:600 31px Poppins}.base .t{font-size:80px;line-height:92px}.base .ig{width:50px;height:50px}
.cta{border:3px solid #e9bd62;border-radius:32px;background:radial-gradient(110% 130% at 50% 0,#17409f,#081f66 65%,#05154a);box-shadow:0 0 0 6px rgba(5,18,72,.65),0 0 30px rgba(255,205,100,.35);display:flex;align-items:center;position:relative}.cta .t{font-size:78px;line-height:88px}.cta .ig{width:62px;height:62px;margin-bottom:4px}.cta .st{position:absolute;filter:drop-shadow(0 0 9px rgba(255,210,110,.8))}
</style><svg width="0" height="0" style="position:absolute"><linearGradient id="ig" x1="0" y1="1" x2="1" y2="0"><stop offset="0" stop-color="#ffc83d"/><stop offset=".35" stop-color="#f5442f"/><stop offset=".65" stop-color="#d32a86"/><stop offset="1" stop-color="#6a3fd8"/></linearGradient></svg>
<img class="a" src="bg_rollup.jpg" style="left:0;top:0;width:1440px;height:3388px">
<img class="a" src="logos/amal.png" style="left:530px;top:2px;width:384px;height:216px;object-fit:contain;mix-blend-mode:multiply">
<div class="a g" style="left:96px;top:738px;width:1248px;height:2096px;grid-template:repeat(7,1fr)/1fr 1fr">'''+''.join(c)+'''<div class="cta"><svg class="st" viewBox="-50 -50 100 100" style="left:36px;top:34px;width:44px"><path d="M0-47L13-16 46-14 21 7 29 39 0 22-29 39-21 7-46-14-13-16Z" fill="#ffd36a" stroke="#ffeebc" stroke-width="4" stroke-linejoin="round"/></svg><svg class="st" viewBox="-50 -50 100 100" style="left:92px;top:26px;width:22px"><path d="M0-47L13-16 46-14 21 7 29 39 0 22-29 39-21 7-46-14-13-16Z" fill="#ffd36a" stroke="#ffeebc" stroke-width="4" stroke-linejoin="round"/></svg><svg class="st" viewBox="-50 -50 100 100" style="right:36px;top:34px;width:44px"><path d="M0-47L13-16 46-14 21 7 29 39 0 22-29 39-21 7-46-14-13-16Z" fill="#ffd36a" stroke="#ffeebc" stroke-width="4" stroke-linejoin="round"/></svg><svg class="st" viewBox="-50 -50 100 100" style="right:92px;top:26px;width:22px"><path d="M0-47L13-16 46-14 21 7 29 39 0 22-29 39-21 7-46-14-13-16Z" fill="#ffd36a" stroke="#ffeebc" stroke-width="4" stroke-linejoin="round"/></svg><div class="t">'''+IG+'''<p dir="rtl">تابعوا <i>شركاءنا</i></p><em>Suivez nos sponsors</em></div></div></div>
<div class="a base"><div class="w"><img src="logos/qr_amal.svg"></div><div class="t"><span>'''+IG+'''Instagram</span><p dir="rtl"><i>جمعية صناع الأمل</i></p><em>Association Créateurs d’espoir</em></div></div>''')
