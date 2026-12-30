from PIL import Image;import cv2,os
Image.MAX_IMAGE_PIXELS=None
i=Image.open('_r.jpg').convert('RGB');print(i.size);i.save('Rollup_Sponsors_85x200cm.pdf',resolution=150,quality=94)
i.resize((1440,3388),3).save('Rollup_Sponsors_apercu.jpg',quality=92);os.remove("_r.jpg")
c=cv2.imread('Rollup_Sponsors_apercu.jpg');ds=set()
k=i.width/1440
import numpy as np
for im,z in((i,k),(Image.open("Rollup_Sponsors_apercu.jpg"),1)):
  for r in range(5):
    for x in(105,1130):
      p=np.asarray(im.crop([int(v*z) for v in(x,745+r*413+90,x+208,745+r*413+320)]))[...,::-1];f=cv2.INTER_AREA if z>1 else cv2.INTER_CUBIC
      d=next((t for t in(cv2.QRCodeDetector().detectAndDecode(cv2.resize(p,(n,int(n*230/208)),interpolation=f))[0] for n in(520,620,760,900)) if t),"FAIL");print(z>1,r,x,d)
