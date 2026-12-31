import sys,numpy as np
from PIL import Image
from upscale import model,up
i=Image.open('src/rma.jpg').convert('RGB');print(i.size);k=i.width/1600
c=i.crop([int(v*k) for v in(205,5,1395,795)]);f=min(1,900/c.width);c=c.resize((int(c.width*f),int(c.height*f)),3)
a=np.asarray(up(model(sys.argv[1]),c),'f4')/255;a=np.clip(a/.93,0,1);Image.fromarray((a*255).astype('u1')).resize((2380,1580),3).save('logos/rma.png')
