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
TINT = os.environ.get("TINT")  # e.g. "10,48,34" deep green-black, "10,30,62" deep blue-black
if TINT:
    tc = np.array([float(v) for v in TINT.split(",")], np.float32)
    lum = cv2.GaussianBlur(gray, (0, 0), 6)[..., None] if gray.ndim == 2 else cv2.GaussianBlur(gray[..., 0], (0, 0), 6)[..., None]
    bg = bg * 0.55 + tc * (0.25 + 0.55 * lum / 255)
out = im * M + bg * (1 - M)
# protect the design elements: overlay text/mark are exact pure white (255,255,255); photo highlights rarely are
zone = np.zeros((H, W), bool)
zone[880:1360, 150:600] = True          # mark
zone[1650:2470, 150:3250] = True        # titles + bar
zone[5240:5460, 1500:3290] = True       # tag
mn0, sat0 = im_orig.min(2), im_orig.max(2) - im_orig.min(2)
pure = (im_orig >= 254.5).all(2) & zone
markz = np.zeros((H, W), bool); markz[880:1360, 150:600] = True
pure |= markz & (mn0 >= 249) & (sat0 < 14)
# tag: semi-transparent white (value varies per design) -> adaptive level + must stand out locally
tagz = np.zeros((H, W), bool); tagz[5265:5435, 1500:3290] = True
tv = mn0[tagz]; tv = tv[tv >= 236]
if tv.size > 500:
    lvl = np.bincount(tv.astype(int)).argmax()
    g0 = im_orig.mean(2).astype(np.uint8)
    th0 = cv2.morphologyEx(g0, cv2.MORPH_TOPHAT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31)))
    pure |= tagz & (mn0 >= lvl - 6) & (sat0 < 14) & (th0 > 12)
pure = pure.astype(np.uint8)
n, lab, st, _ = cv2.connectedComponentsWithStats(pure)
keepc = np.zeros(n, bool); keepc[1:] = st[1:, cv2.CC_STAT_AREA] > 60
text = cv2.dilate((keepc[lab]).astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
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
out = im_orig * prot + out * (1 - prot)
Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(OUT)
Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).resize((1125, 2000), Image.LANCZOS).save(OUT.replace(".png", "_1125x2000.jpg"), quality=93)
print("wrote", OUT)
