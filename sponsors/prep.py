import sys,time,numpy as np
from PIL import Image,ImageDraw,ImageFilter
from upscale import model,up
Image.MAX_IMAGE_PIXELS=None
s=model(sys.argv[1]);P=Image.open('src/poster_original.jpg').convert('RGB');k=P.width/1440;t=time.time()
B=lambda b:P.crop([round(v*k) for v in b])
def trim(im,al=None):
    b=(im.getchannel('A') if im.mode=='RGBA' else Image.fromarray((np.asarray(im).min(2)<235).astype('u1')*255)).getbbox();return im.crop(b)
def white(im,lo=.0,hi=.93): # push paper to pure white (logos are multiplied onto the card)
    a=np.asarray(im,'f4')/255;return Image.fromarray((np.clip((a-lo)/(hi-lo),0,1)*255).astype('u1'))
def flat(im,col,lo,hi): # one-colour gold logo -> clean alpha from colourfulness
    a=np.asarray(im,'f4');c=a[...,0]-a[...,2];al=np.clip((c-lo)/(hi-lo),0,1);o=np.zeros(a.shape[:2]+(4,),'u1');o[...,:3]=col;o[...,3]=al*255;return Image.fromarray(o)
trim(white(up(s,B((900,703,1150,873))))).save('logos/dar.png')
trim(white(up(s,B((262,1022,550,1167))))).save('logos/hb.png')
trim(white(up(s,B((915,1026,1140,1172))),.05)).save('logos/wr.png')
c=np.array(up(s,B((415,1614,1010,1772))));g=(c[...,0].astype(int)-c[...,2]>12);g[:int(c.shape[0]*.9)]=False;c[g]=255;trim(white(Image.fromarray(c))).save('logos/c3s.png')
p=up(s,B((320,700,497,873))).convert('RGBA');m=Image.new('L',p.size,0);w=4*k;ImageDraw.Draw(m).ellipse([3.2*w,4*w,172.2*w,170.8*w],fill=255);p.putalpha(m.filter(ImageFilter.GaussianBlur(2)));trim(p).save('logos/perfect.png')
trim(flat(up(s,B((268,1332,558,1500))),(165,130,38),35,85)).save('logos/ousayd.png')
trim(flat(up(s,Image.open('src/hajar.jpg').crop((165,470,392,720))),(214,163,62),40,105)).save('logos/hajar.png')
trim(white(up(s,Image.open('src/orthoptie.jpg').crop((40,110,500,425))))).save('logos/orthoptie.png')
trim(white(up(s,Image.open('src/lk.jpg').crop((110,940,1000,1475))),0,.96).resize((1780,1070),3)).save('logos/lk.png')
i=Image.open('src/printica.webp').convert('RGBA');i=Image.alpha_composite(Image.new('RGBA',i.size,'white'),i).convert('RGB');trim(up(s,i).resize((i.width*2,i.height*2),3)).save('logos/printica.png')
print('logos',time.time()-t,flush=True)
b=up(s,P).resize((4900,round(4900*P.height/P.width)),3);b.save('bg.jpg',quality=94,subsampling=0);print('bg',b.size,time.time()-t)
