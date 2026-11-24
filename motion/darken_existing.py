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
keep = np.zeros((H, W), np.float32); keep[5250:5450, 1850:3290] = 1  # tag strip: leave exactly as designed
keep = cv2.GaussianBlur(keep, (0, 0), 30)
M = cv2.GaussianBlur(np.maximum(pm * spot, spot * 0.8), (0, 0), 25)[..., None]
# quality: gentle denoise + detail sharpening on the lit subject (not on the dark background)
den = cv2.fastNlMeansDenoisingColored(im.astype(np.uint8), None, 3, 3, 7, 21).astype(np.float32)
blur = cv2.GaussianBlur(den, (0, 0), 2.0)
sharp = np.clip(den + 0.9 * (den - blur), 0, 255)
blur2 = cv2.GaussianBlur(sharp, (0, 0), 12)
sharp = np.clip(sharp + 0.25 * (sharp - blur2), 0, 255)  # a little local contrast (clarity)
subj = cv2.GaussianBlur((pm * spot).astype(np.float32), (0, 0), 8)[..., None]
im_orig = im.copy()
im = sharp * subj + im * (1 - subj)
gray = im.mean(2, keepdims=True)
bg = (im * 0.35 + gray * 0.65) * 0.32
bg = cv2.GaussianBlur(bg, (0, 0), 6)
out = im * M + bg * (1 - M)
# protect the design elements: thin bright strokes (text/mark) via top-hat, and the bar by its exact colour
g = im_orig.mean(2).astype(np.uint8)
zone = np.zeros((H, W), bool)
zone[880:1360, 180:580] = True          # mark
zone[1650:2470, 250:3150] = True        # titles + bar
th = cv2.morphologyEx(g, cv2.MORPH_TOPHAT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (41, 41)))
text = (th > 22) & (g > 185)
# fill the inside of thick strokes (bold title) from the white core
fillzone = zone.copy(); fillzone[5000:] = False  # thin tag strokes need no filling (avoids grabbing white clothes)
text |= fillzone & (im_orig.min(2) > 215) & cv2.dilate(text.astype(np.uint8), np.ones((71, 71), np.uint8)).astype(bool)
text = cv2.morphologyEx(text.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)).astype(bool) & (fillzone | (zone & (th > 22) & (g > 185)))
bar_col = np.array([19, 116, 172], np.float32)
bar = (np.abs(im_orig - bar_col).max(2) < 38) & zone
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
# tag: restore only its white text, strictly inside the tag rows (white clothes above stay untouched)
tagp = np.zeros((H, W), np.float32)
strip = im_orig[5270:5428, 1880:3262].min(2)
tagp[5270:5428, 1880:3262] = np.clip((strip - 232) / 18, 0, 1)
prot = np.maximum(prot, tagp[..., None])
out = im_orig * prot + out * (1 - prot)
Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(OUT)
Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).resize((1125, 2000), Image.LANCZOS).save(OUT.replace(".png", "_1125x2000.jpg"), quality=93)
print("wrote", OUT)
