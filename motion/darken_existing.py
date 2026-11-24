"""Apply the Ghaith dark-background focus to an already-finished thumbnail, protecting mark/title/bar/tag."""
import sys, os
import cv2
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from segment import person_mask

SRC, OUT = sys.argv[1], sys.argv[2]
vals = [float(v) for v in sys.argv[3:]]  # one or more spotlights: cx cy rx ry ...
spots = [vals[i:i + 4] for i in range(0, len(vals), 4)]
im = np.array(Image.open(SRC).convert("RGB")).astype(np.float32)
H, W = im.shape[:2]
small = cv2.resize(im.astype(np.uint8), (W // 4, H // 4), interpolation=cv2.INTER_AREA)
pm = cv2.resize(person_mask(small), (W, H), interpolation=cv2.INTER_LINEAR)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
spot = np.zeros((H, W), np.float32)
for cx, cy, rx, ry in spots:
    d = np.sqrt(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2)
    sp = np.clip((1.3 - d) / 0.6, 0, 1)
    spot = np.maximum(spot, sp * sp * (3 - 2 * sp))
M = cv2.GaussianBlur(np.maximum(pm * spot, spot * 0.8), (0, 0), 25)[..., None]
gray = im.mean(2, keepdims=True)
bg = (im * 0.35 + gray * 0.65) * 0.32
bg = cv2.GaussianBlur(bg, (0, 0), 6)
out = im * M + bg * (1 - M)
# protect the design elements: thin bright strokes (text/mark) via top-hat, and the bar by its exact colour
g = im.mean(2).astype(np.uint8)
th = cv2.morphologyEx(g, cv2.MORPH_TOPHAT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (41, 41)))
text = (th > 22) & (g > 185)
tagz = np.zeros((H, W), bool); tagz[5080:5480, 1600:3280] = True
tw = tagz & (im.min(2) >= 250)  # the tag text is pure white (254); the clothes behind it stay below this
n, lab, st, _ = cv2.connectedComponentsWithStats(tw.astype(np.uint8))
keep = [k for k in range(1, n) if st[k, cv2.CC_STAT_AREA] > 40]
text |= np.isin(lab, keep) | (tagz & (th > 8) & (im.min(2) > 238))  # tag over white clothes: text is pure white, clothes slightly darker
zone = np.zeros((H, W), bool)
zone[880:1360, 180:580] = True
zone[1650:2470, 250:3150] = True
zone[5080:5480, 1600:3280] = True
text &= zone
# fill the inside of thick strokes (bold title) from the white core
fillzone = zone.copy(); fillzone[5000:] = False  # thin tag strokes need no filling (avoids grabbing white clothes)
text |= fillzone & (im.min(2) > 215) & cv2.dilate(text.astype(np.uint8), np.ones((71, 71), np.uint8)).astype(bool)
text = cv2.morphologyEx(text.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)).astype(bool) & (fillzone | (zone & (th > 22) & (g > 185)))
bar_col = np.array([19, 116, 172], np.float32)
bar = (np.abs(im - bar_col).max(2) < 38) & zone
bar[:2280] = False
bar[2470:] = False
# solid bar: close gaps under the letters, keep only the main (widest) piece
barc = cv2.morphologyEx(bar.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((45, 121), np.uint8))
n, lab, st, _ = cv2.connectedComponentsWithStats(barc)
if n > 1:
    k = 1 + np.argmax(st[1:, cv2.CC_STAT_WIDTH])
    bar = lab == k
    x0b, y0b, wb, hb = st[k, :4]
    bar |= (np.zeros_like(bar))
    box = np.zeros_like(bar); box[y0b:y0b + hb, x0b:x0b + wb] = True
    bar = cv2.morphologyEx(bar.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((61, 61), np.uint8)).astype(bool) & box
    # letters overlapping the bar + the pin icon: protect everything bright or bar-coloured near the bar
    near = cv2.dilate(box.astype(np.uint8), np.ones((1, 1), np.uint8)).astype(bool)
prot = (text | bar).astype(np.uint8)
prot = cv2.GaussianBlur(cv2.dilate(prot, np.ones((3, 3), np.uint8)).astype(np.float32), (0, 0), 1.2)[..., None]
out = im * prot + out * (1 - prot)
Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(OUT)
Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).resize((1125, 2000), Image.LANCZOS).save(OUT.replace(".png", "_1125x2000.jpg"), quality=93)
print("wrote", OUT)
