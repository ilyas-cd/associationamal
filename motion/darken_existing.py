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
# precise cut-out (no spotlight/circle): GrabCut seeded by the person model, limited to the chosen regions
sc = 3
sm = cv2.resize(im.astype(np.uint8), (W // sc, H // sc), interpolation=cv2.INTER_AREA)
sp_s = cv2.resize(spot, (W // sc, H // sc))
pm_s = cv2.resize(pm, (W // sc, H // sc))
gc = np.full(sp_s.shape, cv2.GC_BGD, np.uint8)
roi = sp_s > 0.02
# only near the people (or listed objects) may anything become foreground
near_p = cv2.dilate((pm_s > 0.5).astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
gc[roi & near_p] = cv2.GC_PR_BGD
gc[roi & (pm_s > 0.6)] = cv2.GC_PR_FGD
gc[cv2.erode((roi & (pm_s > 0.9)).astype(np.uint8), np.ones((7, 7), np.uint8)) > 0] = cv2.GC_FGD
for r in [r for r in os.environ.get("OBJ", "").split(";") if r]:  # object boxes x0,y0,x1,y1 (full-res px)
    x0, y0, x1, y1 = [int(float(v)) // sc for v in r.split(",")]
    gc[y0:y1, x0:x1] = np.where(gc[y0:y1, x0:x1] == cv2.GC_FGD, cv2.GC_FGD, cv2.GC_PR_FGD)
    cx0, cy0 = (x0 + x1) // 2, (y0 + y1) // 2
    hw, hh = max(2, (x1 - x0) // 5), max(2, (y1 - y0) // 5)
    gc[cy0 - hh:cy0 + hh, cx0 - hw:cx0 + hw] = cv2.GC_FGD
    ring = np.zeros_like(gc, bool); pad = 12
    ring[max(0, y0 - pad):y1 + pad, max(0, x0 - pad):x1 + pad] = True
    ring[y0:y1, x0:x1] = False
    gc[ring & (gc == cv2.GC_BGD)] = cv2.GC_PR_BGD
for r in [r for r in os.environ.get("EXCL", "").split(";") if r]:  # forced background boxes
    x0, y0, x1, y1 = [int(float(v)) // sc for v in r.split(",")]
    sub = gc[y0:y1, x0:x1]
    sub[pm_s[y0:y1, x0:x1] < 0.85] = cv2.GC_BGD  # keep the person, drop everything else in the box
for r in [r for r in os.environ.get("EXCLH", "").split(";") if r]:  # hard background boxes
    x0, y0, x1, y1 = [int(float(v)) // sc for v in r.split(",")]
    gc[y0:y1, x0:x1] = cv2.GC_BGD
bgm, fgm = np.zeros((1, 65)), np.zeros((1, 65))
cv2.grabCut(cv2.cvtColor(sm, cv2.COLOR_RGB2BGR), gc, None, bgm, fgm, 6, cv2.GC_INIT_WITH_MASK)
cut = ((gc == cv2.GC_FGD) | (gc == cv2.GC_PR_FGD)).astype(np.uint8)
cut = cv2.morphologyEx(cut, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
cut = cv2.morphologyEx(cut, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
n, lab, st, _ = cv2.connectedComponentsWithStats(cut)
if n > 1:
    big = [k for k in range(1, n) if st[k, cv2.CC_STAT_AREA] > 0.004 * cut.size]
    cut = np.isin(lab, big).astype(np.uint8)
cut = cv2.erode(cut, np.ones((3, 3), np.uint8))  # pull the edge inside: no light fringe
cutf = cv2.resize(cut.astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR)
M = cv2.GaussianBlur(cutf, (0, 0), 2.5)[..., None]
pm, spot = cutf, np.ones_like(cutf)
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
for r in [r for r in os.environ.get("KILLBRIGHT", "").split(";") if r]:  # x0,y0,x1,y1,thr: drop non-dark pixels
    x0, y0, x1, y1, thr = [int(float(v)) for v in r.split(",")]
    keep_face = np.zeros((H, W), bool)
    for e in [e for e in os.environ.get("SAVE", "").split(";") if e]:
        ex, ey, erx, ery = [float(v) for v in e.split(",")]
        keep_face |= ((xx - ex) / erx) ** 2 + ((yy - ey) / ery) ** 2 < 1
    kill = np.zeros((H, W), bool); kill[y0:y1, x0:x1] = True
    kill &= (im_orig.mean(2) > thr) & ~keep_face
    kill = cv2.dilate(kill.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool) & ~keep_face
    M = M * (1 - cv2.GaussianBlur(kill.astype(np.float32), (0, 0), 2))[..., None]
if os.environ.get("HEADMASK"):  # cx,cy,rx,ry,x0,y0,x1,y1: arch-shaped head (hijab) replaces the cut inside box
    cx_, cy_, rx_, ry_, bx0, by0, bx1, by1 = [float(v) for v in os.environ["HEADMASK"].split(",")]
    hm = ((((xx - cx_) / rx_) ** 2 + ((yy - cy_) / ry_) ** 2) < 1) | ((yy >= cy_) & (xx >= cx_ - rx_ * 0.9) & (xx <= cx_ + rx_ * 0.9))
    hm = cv2.GaussianBlur(hm.astype(np.float32), (0, 0), 3)
    box = np.zeros((H, W), np.float32); box[int(by0):int(by1), int(bx0):int(bx1)] = 1
    box = cv2.GaussianBlur(box, (0, 0), 6)
    M = (M[..., 0] * (1 - box) + hm * box)[..., None]
if os.environ.get("SKY"):
    # Ghaith 'new harbour' sky: deep blue at the top, lighter towards the horizon, soft white clouds
    rng = np.random.default_rng(int(os.environ.get("SKY_SEED", "7")))
    t = (yy / H)[..., None]
    top, mid, hor = np.array([18, 62, 140], np.float32), np.array([52, 118, 196], np.float32), np.array([168, 206, 236], np.float32)
    k = np.clip(t / 0.62, 0, 1)
    sky = top * (1 - k) + mid * k
    k2 = np.clip((t - 0.62) / 0.38, 0, 1)
    sky = sky * (1 - k2) + hor * k2
    def octave(scale, amp):
        n = rng.random((max(2, H // scale), max(2, W // scale))).astype(np.float32)
        return cv2.resize(n, (W, H), interpolation=cv2.INTER_CUBIC) * amp
    nz = octave(900, 0.5) + octave(420, 0.25) + octave(180, 0.15) + octave(70, 0.10)
    nz = (nz - nz.min()) / (nz.max() - nz.min())
    band = np.exp(-((yy / H - 0.32) / 0.22) ** 2) * 0.75 + np.exp(-((yy / H - 0.72) / 0.12) ** 2) * 0.9
    cloud = np.clip((nz - 0.52) / 0.25, 0, 1) ** 1.4 * band
    cloud = cv2.GaussianBlur(cloud.astype(np.float32), (0, 0), 18)[..., None]
    shade = cv2.GaussianBlur(cloud[..., 0], (0, 0), 40)[..., None]
    white = np.array([246, 249, 252], np.float32) * (1 - 0.18 * shade)
    sky = sky * (1 - cloud * 0.92) + white * cloud * 0.92
    vig = 1 - 0.18 * np.clip(np.sqrt(((xx - W / 2) / (W * 0.8)) ** 2 + ((yy - H * 0.55) / (H * 0.8)) ** 2), 0, 1)
    bg = sky * vig[..., None]
    # subject: tiny cool grade so they sit in the blue light
    im = im * np.array([0.97, 0.99, 1.03], np.float32)
out = im * M + bg * (1 - M)
# protect the design elements: overlay text/mark are exact pure white (255,255,255); photo highlights rarely are
zone = np.zeros((H, W), bool)
zone[880:1360, 150:600] = True          # mark
zone[1650:2560, 150:3250] = True        # titles + bar (incl. hamza/descenders)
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
for k in range(1, n):  # below the title line only compact marks (hamza/dots) are text; thin flat dashes are photo
    x, y, w, h, a_ = st[k]
    if y > 2440 and (h < 18 or w > 3 * h):
        keepc[k] = False
text = cv2.dilate((keepc[lab]).astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
bar_col = np.array([19, 116, 172], np.float32)
bar = (np.abs(im_orig - bar_col).max(2) < 55) & (im_orig[..., 2] - im_orig[..., 0] > 90) & zone
bar[:2200] = False
bar[2560:] = False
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
