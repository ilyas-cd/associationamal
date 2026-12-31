import sys,numpy as np
from PIL import Image
from upscale import model,up
i=Image.open('src/taiba.png').convert('RGB');print(i.size);k=i.width/1254
u=up(model(sys.argv[1]),i.crop([int(v*k) for v in(95,140,1165,992)])).resize((2140,1704),3)
a=np.asarray(u,'f4');p=np.median(a[:200,:300].reshape(-1,3),0);r=np.clip((a/p)/.86,0,1)   # paper and its soft shadow -> white
Image.fromarray((r*255).astype('u1')).save('logos/taiba.png')
