"""Ghaith 'studio' thumbnail (like «حصالة المجتمع»): cut-out subject on a dark studio background,
template title on top, a meeting icon in place of the bottom tag.

python3 motion/studio.py SRC OUT LINE1 LINE2
"""
import math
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

SRC, OUTP, L1, L2 = args[:4]
CW, CH = T.CW, T.CH
BG_TOP, BG_MID, BG_FLOOR = np.array([34, 39, 36]), np.array([62, 71, 65]), np.array([44, 50, 46])

# region of the video inside the phone screenshot (1080x2400) and subject boxes in that crop
VY0, VY1 = 240, 2160
OBJ = [(0, 790, 1010, 1130), (48, 990, 505, 1920)]          # desk+laptop, chair
EXCL = [(700, 1400, 980, 1640), (1010, 880, 1080, 1650), (962, 950, 1080, 1250), (930, 1005, 1080, 1250), (870, 1120, 1080, 1320), (0, 0, 300, 260)]  # blue blur, neighbour, logo
FG_POLY = [[(470, 1100), (614, 806), (1004, 850), (862, 1118)], [(262, 1066), (470, 1072), (470, 1094), (262, 1088)]]  # laptop lid, base
SCALE, FEET_Y, BODY_CX = 1.8, 5650, 330


def cutout(img):
    pm = person_mask(img)
    sc = 2
    sm = cv2.resize(img, (img.shape[1] // sc, img.shape[0] // sc), interpolation=cv2.INTER_AREA)
    p = cv2.resize(pm, (sm.shape[1], sm.shape[0]))
    gc = np.full(p.shape, cv2.GC_BGD, np.uint8)
    gc[cv2.dilate((p > 0.4).astype(np.uint8), np.ones((15, 15), np.uint8)) > 0] = cv2.GC_PR_BGD
    gc[p > 0.6] = cv2.GC_PR_FGD
    gc[cv2.erode((p > 0.92).astype(np.uint8), np.ones((7, 7), np.uint8)) > 0] = cv2.GC_FGD
    for x0, y0, x1, y1 in OBJ:
        x0, y0, x1, y1 = x0 // sc, y0 // sc, x1 // sc, y1 // sc
        sub = gc[y0:y1, x0:x1]
        sub[sub == cv2.GC_BGD] = cv2.GC_PR_BGD
        sub[sub == cv2.GC_PR_BGD] = cv2.GC_PR_FGD
    for poly in FG_POLY:
        cv2.fillPoly(gc, [np.array(poly, np.int32) // sc], cv2.GC_FGD)
    for x0, y0, x1, y1 in EXCL:
        gc[y0 // sc:y1 // sc, x0 // sc:x1 // sc] = cv2.GC_BGD
    b, f = np.zeros((1, 65)), np.zeros((1, 65))
    cv2.grabCut(cv2.cvtColor(sm, cv2.COLOR_RGB2BGR), gc, None, b, f, 8, cv2.GC_INIT_WITH_MASK)
    m = ((gc == cv2.GC_FGD) | (gc == cv2.GC_PR_FGD)).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    if n > 1:
        m = np.isin(lab, [k for k in range(1, n) if st[k, cv2.CC_STAT_AREA] > 0.01 * m.size]).astype(np.uint8)
    for poly in FG_POLY:
        cv2.fillPoly(m, [np.array(poly, np.int32) // sc], 1)
    for x0, y0, x1, y1 in EXCL:  # final say: excluded areas never come back
        m[y0 // sc:y1 // sc, x0 // sc:x1 // sc] = 0
    m = cv2.erode(m, np.ones((2, 2), np.uint8))
    m = cv2.resize(m.astype(np.float32), (img.shape[1], img.shape[0]), interpolation=cv2.INTER_LINEAR)
    return cv2.GaussianBlur(m, (0, 0), 1.2)


def studio_bg(cx, floor_y):
    yy, xx = np.mgrid[0:CH, 0:CW].astype(np.float32)
    t = np.clip(yy / floor_y, 0, 1)[..., None]
    wall = BG_TOP * (1 - t) + BG_MID * t
    floor = np.broadcast_to(BG_FLOOR, (CH, CW, 3)).astype(np.float32)
    k = np.clip((yy - floor_y + 60) / 120, 0, 1)[..., None]
    bg = wall * (1 - k) + floor * k
    # soft key light behind the subject + gentle vignette
    d = np.sqrt(((xx - cx) / 1700) ** 2 + ((yy - floor_y * 0.78) / 2300) ** 2)
    bg *= (0.72 + 0.45 * np.clip(1 - d, 0, 1) ** 1.5)[..., None]
    v = np.sqrt(((xx - CW / 2) / (CW * 0.85)) ** 2 + ((yy - CH * 0.55) / (CH * 0.75)) ** 2)
    bg *= (1 - 0.35 * np.clip(v, 0, 1) ** 2)[..., None]
    return bg


def background(_t=None):
    shot = np.array(Image.open(SRC).convert("RGB"))[VY0:VY1]
    shot = cv2.fastNlMeansDenoisingColored(shot, None, 3, 3, 7, 21)
    m = cutout(shot)
    big = upscale(shot, SCALE).astype(np.float32)
    M = cv2.resize(m, (big.shape[1], big.shape[0]), interpolation=cv2.INTER_LINEAR)
    # the subject touches the left edge of the video: fade that cut softly into the dark
    fade = np.clip(np.arange(big.shape[1]) / 260, 0, 1) ** 1.5
    M *= fade[None, :]
    ox = int(CW / 2 - BODY_CX * SCALE)
    oy = int(FEET_Y - big.shape[0])
    bg = studio_bg(CW / 2 + 150, FEET_Y - 40)
    # contact shadow on the floor
    sh = np.zeros((CH, CW), np.float32)
    cv2.ellipse(sh, (int(CW / 2 + 120), FEET_Y - 10), (1050, 120), 0, 0, 360, 1.0, -1)
    sh = cv2.GaussianBlur(sh, (0, 0), 70)
    bg *= (1 - 0.55 * sh)[..., None]
    # subject grade: match the studio (slightly cooler, a bit less bright than the white room)
    sub = big * np.array([0.93, 0.96, 0.95]) * 0.92
    out = bg.copy()
    y0, y1 = max(0, oy), min(CH, oy + big.shape[0])
    x0, x1 = max(0, ox), min(CW, ox + big.shape[1])
    a = M[y0 - oy:y1 - oy, x0 - ox:x1 - ox][..., None]
    out[y0:y1, x0:x1] = sub[y0 - oy:y1 - oy, x0 - ox:x1 - ox] * a + out[y0:y1, x0:x1] * (1 - a)
    out += np.random.default_rng(4).normal(0, 2.2, (CH, CW))[..., None]
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).convert("RGBA")


def meeting_icon(c):
    """White line icon (round table, three people) in place of the bottom tag, with the template's bar."""
    S = 4
    w, h = 360 * S, 170 * S
    im = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(im)
    lw = 11 * S
    # table
    d.ellipse((60 * S, 105 * S, 300 * S, 160 * S), outline=255, width=lw)
    # three people behind the table
    for cx, cy, r in [(180, 38, 26), (75, 58, 22), (285, 58, 22)]:
        d.ellipse(((cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S), fill=255)
        d.arc(((cx - r * 1.9) * S, (cy + r * 1.25) * S, (cx + r * 1.9) * S, (cy + r * 4.6) * S), 180, 360,
              fill=255, width=lw)
    im = im.resize((w // S, h // S), Image.LANCZOS)
    x1, y1 = 3195, 5420
    layer = Image.new("RGBA", c.size, (255, 255, 255, 0))
    a = Image.new("L", c.size, 0)
    a.paste(im, (x1 - im.width, y1 - im.height))
    shadow = Image.new("RGBA", c.size, (10, 20, 35, 0))
    shadow.putalpha(a.filter(ImageFilter.GaussianBlur(10)).point(lambda v: int(v * 0.5)))
    c.alpha_composite(shadow)
    layer.putalpha(a)
    c.alpha_composite(layer)
    ImageDraw.Draw(c).rectangle((3242, 5283, 3253, 5420), fill=(255, 255, 255, 255))


T.background = background
T.TAG_ICON = meeting_icon
T.LINE1, T.LINE2, T.TAG, T.OUTP = L1, L2, "x", OUTP
T.main()
