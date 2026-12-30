import sys
from PIL import Image
im=Image.open('Nos_Sponsors_Child_Memories_HD.jpg').convert('RGB');k=im.width/1440
im.save('Nos_Sponsors_Child_Memories.pdf',resolution=300,quality=93)
im.resize((1440,2000),3).save('Nos_Sponsors_WhatsApp_Instagram.jpg',quality=93)
