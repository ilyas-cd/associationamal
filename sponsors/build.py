import segno,numpy as np,base64
from PIL import Image,ImageFilter
Image.MAX_IMAGE_PIXELS=None
Q=[('dar','dar.l3tar'),('perfect','buffetperfect'),('hajar','optique.hajar'),('orthoptie','cabinet_orthoptie_imane'),('hb','hbevents6'),('wr','weddingrifzaio'),('lk','_lk_management'),('printica','printica.ma'),('c3s','c3s.nador'),('ousayd','ousaydboutique')]
for l,u in Q:
    if u: segno.make('https://www.instagram.com/'+u+('/?utm_source=qr' if u.endswith('_') else ''),error='q').save(f'logos/qr_{l}.svg',border=0,dark='#0a1f5c',scale=10)
# Goku's hair overlapped the old card: cut it out so it stays in front of the new one
b=Image.open('bg.jpg');k=4900/1440;box=[round(v*k) for v in(1160,1520,1332,1634)];a=np.asarray(b.crop(box),'f4')
lum=a.max(2);al=np.clip((185-lum)/70,0,1);H=al.shape[0];yy=np.arange(H)[:,None]/k+1520
al=np.where(yy>1596,np.clip((66-a[...,2])/14,0,1),al)
import cv2
xx=np.arange(al.shape[1])[None,:]/k+1160
al=np.where((xx<1187)&(yy>1590)|(xx>1317)&(yy<1600),0,al)
n,lab,st,_=cv2.connectedComponentsWithStats((al>.35).astype('u1'));keep=1+st[1:,4].argmax();m=cv2.dilate((lab==keep).astype('u1'),np.ones((7,7)))
aa=np.maximum(al,.05)[...,None];a=np.where(al[...,None]<.98,np.clip((a-(1-aa)*248)/aa,0,45),a)
o=np.dstack([a,al*m*255]).astype('u1');Image.fromarray(o).save('logos/_hair.png')
# erase the old low-quality association logo from the badge (the sharp one goes on top)
X0,Y0,X1,Y1=[round(v*k) for v in(532,0,912,220)];t=np.asarray(b)[Y0:Y1,X0:X1].copy();sm=cv2.resize(t,None,fx=.25,fy=.25,interpolation=cv2.INTER_AREA)
mk=cv2.dilate(((sm.min(2)<222)|(sm.max(2).astype(int)-sm.min(2)>38)).astype('u1'),np.ones((9,9)))
h,w=mk.shape;mk[:, :6]=0;mk[:,-6:]=0
gy,gx=np.mgrid[:h,:w]*4/k;mk[((gx+532<566)&(gy>192))|((gx+532>884)&(gy>207))]=0  # leave the badge rim alone
fx=cv2.GaussianBlur(cv2.inpaint(sm,mk,9,cv2.INPAINT_TELEA),(0,0),3);A=cv2.GaussianBlur(cv2.resize(mk.astype('f4'),(t.shape[1],t.shape[0])),(0,0),3)[...,None];A[mk.shape[0]*4:]=0
t=(t*(1-A)+cv2.resize(fx,(t.shape[1],t.shape[0]),interpolation=cv2.INTER_CUBIC)*A).astype('u1');b.paste(Image.fromarray(t),(X0,Y0));
# remove the old cards, then lengthen the art from 1440x2000 to 1440x2160 (1 x 1.5 m)
im=np.asarray(b).astype('f4');M=np.zeros(im.shape[:2],'f4')
for x0,y0,x1,y1 in((104,694,1339,1604),(273,1600,1169,1889)): M[round(y0*k):round(y1*k),round(x0*k):round(x1*k)]=1
rng=np.random.default_rng(4);gh,gw=M.shape
# fill colour = the surrounding dark sky, spread smoothly under the old cards
sw,sh=gw//10,gh//10;q0=cv2.resize(im,(sw,sh),interpolation=cv2.INTER_AREA);hard=cv2.dilate(cv2.resize(M,(sw,sh)),np.ones((5,5)))
wt=((hard<.01)&(q0.max(2)<125)&(q0[...,2]>q0[...,0]+25)).astype('f4');num=q0*0;den=wt*0
for sg,g in((10,1),(30,.05),(90,.002)): num+=g*cv2.GaussianBlur(q0*wt[...,None],(0,0),sg);den+=g*cv2.GaussianBlur(wt,(0,0),sg)
fill=cv2.resize(num/(den[...,None]+1e-9),(gw,gh),interpolation=cv2.INTER_CUBIC)
for _ in range(260):
    x,y,q=rng.integers(0,gw),rng.integers(0,gh),rng.random();cv2.circle(fill,(int(x),int(y)),int(2+q*5),(255,225,150) if q>.5 else (170,195,255),-1,cv2.LINE_AA)
M=cv2.GaussianBlur(M,(0,0),9)[...,None];im=im*(1-M)+fill*M
hr=np.asarray(Image.fromarray(o),'f4');hy,hx=box[1],box[0];ha=hr[...,3:]/255;im[hy:hy+hr.shape[0],hx:hx+hr.shape[1]]=im[hy:hy+hr.shape[0],hx:hx+hr.shape[1]]*(1-ha)+hr[...,:3]*ha
Image.fromarray(im.clip(0,255).astype('u1')).save('bg_nocards.jpg',quality=96,subsampling=0)
E=160;ya,yb=704,928;yo=np.arange(round(2160*k))/k
src=np.interp(yo,[0,ya,yb+E,2160],[0,ya,yb,2000])*k
mx,my=np.meshgrid(np.arange(gw,dtype='f4'),src.astype('f4'));big=cv2.remap(im,mx,my,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
Image.fromarray(big.clip(0,255).astype('u1')).save('bg_clean.jpg',quality=95,subsampling=0)
def card(l,u,i):
    qr=f'<div class="q"><img src="logos/qr_{l}.svg"><b>@{u.replace('orthoptie_','orthoptie<br>_')}</b></div>' if u else ''
    return f'<div class="card {"" if u else "solo"} {"" if i%2 else "rev"}"><div class="lg"><img class="{l}" src="logos/{l}.png"></div>{qr}</div>'
c=[card(l,u,i) for i,(l,u) in enumerate(Q)]
open('poster.html','w').write('''<!DOCTYPE html><meta charset="utf-8"><style>*{box-sizing:border-box;margin:0}
body{width:1440px;height:2160px;position:relative;overflow:hidden;font-family:"Poppins",sans-serif}
.a{position:absolute}.panel{background:radial-gradient(120% 90% at 50% 20%,#123a9e,#071a5a 70%,#04103f);border:2.5px solid #e9bd62;border-radius:34px;box-shadow:0 0 0 5px #06154a,0 0 26px #ffcf6a66,inset 0 0 40px #0006;padding:13px;display:grid;gap:12px}
.card{background:linear-gradient(160deg,#fff,#fbf8f1);border-radius:22px;border:2px solid #e6b95c;display:flex;align-items:center;padding:12px 16px 12px 14px;min-width:0;min-height:0;box-shadow:0 5px 14px #0005}
.lg{flex:1;height:100%;display:flex;align-items:center;justify-content:center;min-width:0}.lg img{max-width:94%;max-height:94%;mix-blend-mode:multiply;object-fit:contain}
.lg img.perfect,.lg img.hajar,.lg img.ousayd{mix-blend-mode:normal;max-height:99%}
.q{width:158px;height:100%;border-left:2px solid #ecd39a;padding-left:14px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:9px;flex:none}
.q img{width:134px;height:134px}.q b{font-size:14.6px;font-weight:600;color:#0a1f5c;letter-spacing:-.2px;white-space:nowrap}
.rev{flex-direction:row-reverse;padding:12px 14px 12px 16px}.rev .q{border-left:0;border-right:2px solid #ecd39a;padding:0 14px 0 0}.q b{text-align:center;line-height:1.2}
.solo{padding:14px 22px}.top{left:515px;top:0;width:412px;height:219px;background:#fdfbf6}
</style><img class="a" src="bg_clean.jpg" style="left:0;top:0;width:1440px;height:2160px">
<img class="a" src="logos/amal.png" style="left:530px;top:2px;width:384px;height:216px;object-fit:contain;mix-blend-mode:multiply">
<div class="a panel" style="left:99px;top:730px;width:1244px;height:922px;grid-template:repeat(4,1fr)/1fr 1fr">'''+''.join(c[:8])+'''</div>
<div class="a panel" style="left:272px;top:1696px;width:898px;height:300px;grid-template:1fr/1.32fr 1fr">'''+''.join(c[8:])+'''</div>''')
