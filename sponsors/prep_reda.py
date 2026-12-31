"""Reda Events badge: emblem AI-upscaled from the 150px profile picture; rings and small text redrawn on top."""
import sys,subprocess,os,numpy as np
from PIL import Image
from upscale import model,up
a=Image.open('src/reda_profile.jpg').convert('RGB');g=np.asarray(a,'f4').max(2)
yy,xx=np.mgrid[:150,:150]
best=max(((np.mean([g[int(round(cy+65.8*np.sin(t)*r/65.8)),int(round(cx+r*np.cos(t)))] for t in np.linspace(0,6.28,180) for r in(62.7,69.4)]),cx,cy) for cx in np.arange(73,77,.5) for cy in np.arange(73,77,.5)))
_,cx,cy=best;r=np.hypot(xx-cx,yy-cy);print(best,[(round(q,1),int(g[(r>q)&(r<=q+.5)].mean())) for q in np.arange(59,74,.5)])
m=model(sys.argv[1]);u=up(m,up(m,a).resize((600,600),3))
b=np.asarray(u,'f4');b=np.clip((b-14)*255/241,0,255);Image.fromarray(b.astype('u1')).crop((480,460,2000,1440)).save('_re.png')  # emblem only
open('_reda.html','w').write(f'''<!DOCTYPE html><meta charset=utf-8><style>*{{margin:0}}@font-face{{font-family:A;src:url(fonts/archivo.ttf)}}@font-face{{font-family:T;src:url(fonts/tinos.ttf)}}body{{width:1440px;height:1440px;background:#fff}}</style>
<svg width="1440" height="1440" viewBox="{cx+.5-72} {cy+.5-72} 144 144"><defs>
<linearGradient id="o" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#b8702a"/><stop offset=".2" stop-color="#f3c766"/><stop offset=".4" stop-color="#d9923a"/><stop offset=".62" stop-color="#c47a2c"/><stop offset=".82" stop-color="#ffdf85"/><stop offset="1" stop-color="#c17a30"/></linearGradient>
<linearGradient id="r" x1="0" x2="1"><stop offset="0" stop-color="#e88a3c"/><stop offset=".55" stop-color="#e9a455"/><stop offset="1" stop-color="#a9622b"/></linearGradient>
<linearGradient id="s" x1="0" x2="1"><stop offset="0" stop-color="#b9bbc0"/><stop offset=".5" stop-color="#eceef1"/><stop offset="1" stop-color="#c3c5ca"/></linearGradient></defs>
<circle cx="{cx+.5}" cy="{cy+.5}" r="70.6" fill="#000"/><image href="_re.png" x="30" y="28.75" width="95" height="61.25"/>
<g fill="none" stroke="url(#o)"><circle cx="{cx+.5}" cy="{cy+.5}" r="69.4" stroke-width="3"/><circle cx="{cx+.5}" cy="{cy+.5}" r="63" stroke-width="2.8"/></g>
<g font-family="A" font-size="8.9"><text x="29.7" y="97.8" textLength="33.2" lengthAdjust="spacingAndGlyphs" fill="url(#r)">REDA</text><text x="66" y="97.8" textLength="48.8" lengthAdjust="spacingAndGlyphs" fill="url(#s)">EVENTS</text></g>
<text x="28.3" y="106.8" font-family="T" font-size="6" textLength="89.4" lengthAdjust="spacing" fill="#e2b45c">Organisation Tous Les événements</text></svg>''')
subprocess.run(['node','render.js',os.path.abspath('logos/reda.png'),'1','_reda.html','1440'],check=True);os.remove('_re.png');os.remove('_reda.html')
