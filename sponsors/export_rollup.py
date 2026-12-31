from PIL import Image;import cv2,os
Image.MAX_IMAGE_PIXELS=None
i=Image.open('_r.jpg').convert('RGB');print(i.size);i.save('Rollup_Sponsors_85x200cm.pdf',resolution=150,quality=94)
i.resize((1440,3388),3).save('Rollup_Sponsors_apercu.jpg',quality=92);os.remove("_r.jpg")
import zxingcpp
k=i.width/1440;w=Image.open('Rollup_Sponsors_apercu.jpg')
for n,im,z in(('print',i,k),('preview',w,1)):
    got=set()
    for r in range(6): got|={b.text for b in zxingcpp.read_barcodes(im.crop([int(v*z) for v in(0,733+r*347,1440,1080+r*347)]).resize((2880,694)))}
    print(n,len(got),*sorted(got),sep='\n ')
