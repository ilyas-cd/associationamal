import sys
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
im=Image.open('Nos_Sponsors_Child_Memories_1x1.5m.jpg').convert('RGB');k=im.width/1440;im.save(im.filename if hasattr(im,'filename') else 'Nos_Sponsors_Child_Memories_1x1.5m.jpg',quality=94,dpi=(150,150))
im.save('Nos_Sponsors_Child_Memories_1x1.5m.pdf',resolution=150,quality=93)
im.resize((1440,2160),3).save('Nos_Sponsors_WhatsApp_Instagram.jpg',quality=93)
