"""Ghaith-style pop-out thumbnail: dark background, photo in a rounded frame, subject breaking out of the frame top.

python3 motion/popout.py SRC OUT LINE1 LINE2 TAG KIND [WIDTH]
  KIND = person | sign
"""
import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
args = sys.argv[1:]
sys.argv = sys.argv[:1]
sys.path.insert(0, HERE)
import thumbnail as T  # noqa: E402
from enhance import upscale  # noqa: E402
from segment import person_mask  # noqa: E402

SRC, OUTP, L1, L2, TAG, KIND = args[:6]
PHOTO_W = int(args[6]) if len(args) > 6 else 2400
CW, CH = T.CW, T.CH
FX0, FX1, FY0, FY1, FR = 687, 2687, 2950, 5180, 130  # frame ("phone screen")
POP_TOP = 2580  # where the top of the subject lands (just under the title)


def sign_mask(img):
    hsv = cv2.cvtColor(img, cv2.COLOR_RGB2HSV)
    yellow = ((hsv[..., 0] > 15) & (hsv[..., 0] < 40) & (hsv[..., 1] > 80) & (hsv[..., 2] > 120)).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(yellow)
    k = 1 + np.argmax(st[1:, cv2.CC_STAT_AREA])
    m = (lab == k).astype(np.uint8)
    cnt = max(cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0], key=cv2.contourArea)
    hull = cv2.convexHull(cnt)
    full = np.zeros_like(m)
    cv2.fillPoly(full, [hull], 1)
    full = cv2.dilate(full, np.ones((23, 23), np.uint8))  # include the black border of the plaque
    return cv2.GaussianBlur(full.astype(np.float32), (0, 0), 1.2)


def main():
    src = np.array(Image.open(SRC).convert("RGB"))
    src = cv2.fastNlMeansDenoisingColored(src, None, 3, 3, 7, 21)
    mask = person_mask(src) if KIND == "person" else sign_mask(src)
    ys, xs = np.nonzero(mask > 0.5)
    top_y, cx = ys.min(), np.median(xs)
    s = PHOTO_W / src.shape[1]
    photo = upscale(src, s).astype(np.float32)
    m = cv2.resize(mask, (photo.shape[1], photo.shape[0]), interpolation=cv2.INTER_LINEAR)
    ox = int(np.clip(CW / 2 - cx * s, FX1 - photo.shape[1], FX0))
    oy = int(POP_TOP - top_y * s)
    oy = min(oy, FY0 - 40)  # photo must start above the frame
    assert oy + photo.shape[0] >= FY1, "photo too short for the frame"

    def place(a, fill=0.0):
        out = np.full((CH, CW) + a.shape[2:], fill, np.float32)
        y0, x0 = max(0, oy), max(0, ox)
        y1, x1 = min(CH, oy + a.shape[0]), min(CW, ox + a.shape[1])
        out[y0:y1, x0:x1] = a[y0 - oy:y1 - oy, x0 - ox:x1 - ox]
        return out

    P = place(photo)
    M = place(m)
    # dark Ghaith-style background: same photo, blurred, desaturated, very dark + vignette
    ext_src = cv2.resize(src, (CW, int(src.shape[0] * CW / src.shape[1])))
    bg = cv2.resize(cv2.GaussianBlur(ext_src, (0, 0), 40), (CW, CH)).astype(np.float32)
    gray = bg.mean(2, keepdims=True)
    bg = (bg * 0.4 + gray * 0.6) * 0.13
    yy, xx = np.mgrid[0:CH, 0:CW].astype(np.float32)
    vig = 1 - 0.55 * np.clip(np.sqrt(((xx - CW / 2) / (CW * 0.8)) ** 2 + ((yy - CH * 0.55) / (CH * 0.7)) ** 2), 0, 1)
    bg *= vig[..., None]
    # frame region
    fm = Image.new("L", (CW, CH), 0)
    ImageDraw.Draw(fm).rounded_rectangle((FX0, FY0, FX1, FY1), FR, fill=255)
    F = np.asarray(fm, np.float32)[..., None] / 255
    # pop-out: subject visible outside the frame, but only above the frame bottom
    above = (yy < FY1 - 200).astype(np.float32)[..., None]
    # sides: whatever leaves the frame sideways fades out softly (no hard photo edges)
    side = np.clip(1 - np.maximum(FX0 - xx, xx - FX1) / 220, 0, 1)
    edge_fade = np.clip(np.minimum(xx - ox, ox + photo.shape[1] - xx) / 260, 0, 1)
    edge_fade = edge_fade * edge_fade * (3 - 2 * edge_fade)
    pop = np.clip(M[..., None] * above * (side * edge_fade)[..., None], 0, 1)
    vis = np.maximum(F, pop)
    canvas = bg * (1 - vis) + P * vis
    img = Image.fromarray(np.clip(canvas, 0, 255).astype(np.uint8)).convert("RGBA")
    # soft shadow of the popped-out part, falling on the dark background
    popa = Image.fromarray((np.clip(pop[..., 0] - F[..., 0], 0, 1) * 255).astype(np.uint8))
    sh = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    sh.putalpha(popa.filter(ImageFilter.GaussianBlur(30)).point(lambda v: int(v * 0.6)))
    base = Image.fromarray(np.clip(bg * (1 - F) + P * F, 0, 255).astype(np.uint8)).convert("RGBA")
    base.alpha_composite(sh, (18, 30))
    over = img.copy()
    over.putalpha(Image.fromarray((np.clip(vis[..., 0], 0, 1) * 255).astype(np.uint8)))
    base.alpha_composite(over)
    # thin light edge on the frame
    ImageDraw.Draw(base).rounded_rectangle((FX0, FY0, FX1, FY1), FR, outline=(255, 255, 255, 70), width=6)
    # re-draw the popped subject over the frame edge so it truly steps out
    edge_pop = img.copy()
    edge_pop.putalpha(Image.fromarray((np.clip(pop[..., 0] * (yy < FY0 + 40), 0, 1) * 255).astype(np.uint8)))
    base.alpha_composite(edge_pop)
    grain = np.random.default_rng(3).normal(0, 2.5, (CH, CW))[..., None]
    out = np.asarray(base.convert("RGB"), np.float32) + grain
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).convert("RGBA")


T.background = lambda _t=None: main()
T.LINE1, T.LINE2, T.TAG, T.OUTP = L1, L2, TAG, OUTP
T.main()
