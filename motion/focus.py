"""Full-bleed photo template + Ghaith-style dark background: subject stays bright, everything else goes dark.

python3 motion/focus.py SRC OUT LINE1 LINE2 TAG KIND SHIFT_1x
  KIND = person | sign
"""
import os
import sys

import cv2
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
args = sys.argv[1:]
sys.argv = sys.argv[:1]
sys.path.insert(0, HERE)
import thumbnail as T  # noqa: E402
from enhance import upscale  # noqa: E402
from segment import person_mask  # noqa: E402

SRC, OUTP, L1, L2, TAG, KIND = args[:6]
SHIFT = int(args[6]) * 3 if len(args) > 6 else 0
CW, CH = T.CW, T.CH
DARK = 0.30      # brightness kept in the background
DESAT = 0.65     # how much colour is removed from the background


def sign_mask(img):
    hsv = cv2.cvtColor(img, cv2.COLOR_RGB2HSV)
    yellow = ((hsv[..., 0] > 15) & (hsv[..., 0] < 40) & (hsv[..., 1] > 80) & (hsv[..., 2] > 120)).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(yellow)
    m = (lab == 1 + np.argmax(st[1:, cv2.CC_STAT_AREA])).astype(np.uint8)
    hull = cv2.convexHull(max(cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0], key=cv2.contourArea))
    full = np.zeros_like(m)
    cv2.fillPoly(full, [hull], 1)
    full = cv2.dilate(full, np.ones((23, 23), np.uint8))
    return cv2.GaussianBlur(full.astype(np.float32), (0, 0), 1.2)


def background(_t=None):
    src = np.array(Image.open(SRC).convert("RGB"))
    src = cv2.fastNlMeansDenoisingColored(src, None, 3, 3, 7, 21)
    if KIND == "group":  # wide group shot: soft spotlight on the group instead of a hard cut-out
        pm = person_mask(src)
        ys, xs = np.nonzero(pm > 0.5)
        cy, cx = (ys.min() + ys.max()) / 2, (xs.min() + xs.max()) / 2
        ry, rx = (ys.max() - ys.min()) * 0.62, (xs.max() - xs.min()) * 0.62
        yy0, xx0 = np.mgrid[0:src.shape[0], 0:src.shape[1]].astype(np.float32)
        d = np.sqrt(((xx0 - cx) / rx) ** 2 + ((yy0 - cy) / ry) ** 2)
        mask = np.clip((1.35 - d) / 0.7, 0, 1)
        mask = mask * mask * (3 - 2 * mask)  # smooth spotlight only (no halo following the outlines)
    else:
        mask = person_mask(src) if KIND == "person" else sign_mask(src)
    s = CW / src.shape[1]
    big = upscale(src, s)[:CH].astype(np.float32)
    bm = cv2.resize(mask, (big.shape[1], big.shape[0]), interpolation=cv2.INTER_LINEAR)[:CH]
    # top extension: wall colour only (no ghost of the subject)
    strip = src[: max(8, src.shape[0] // 9)].reshape(-1, 3).astype(np.float32)
    lum = strip.mean(1)
    wall = np.median(strip[lum >= np.percentile(lum, 45)], 0)
    canvas = np.ones((CH, CW, 3), np.float32) * wall
    M = np.zeros((CH, CW), np.float32)
    h = min(CH - SHIFT, big.shape[0])
    ramp = np.clip((np.arange(CH) - SHIFT) / 420, 0, 1)[:, None, None] if SHIFT else np.ones((CH, 1, 1), np.float32)
    photo = np.zeros_like(canvas)
    photo[SHIFT:SHIFT + h] = big[:h]
    M[SHIFT:SHIFT + h] = bm[:h]
    canvas = photo * ramp + canvas * (1 - ramp)
    # Ghaith look: background darker, less colour, a little softer; subject untouched
    gray = canvas.mean(2, keepdims=True)
    bg = (canvas * (1 - DESAT) + gray * DESAT) * DARK
    bg = cv2.GaussianBlur(bg, (0, 0), 6)
    yy, xx = np.mgrid[0:CH, 0:CW].astype(np.float32)
    vig = 1 - 0.45 * np.clip(np.sqrt(((xx - CW / 2) / (CW * 0.75)) ** 2 + ((yy - CH * 0.6) / (CH * 0.65)) ** 2), 0, 1)
    bg *= vig[..., None]
    Ms = cv2.GaussianBlur(M, (0, 0), 3 if KIND != "group" else 40)[..., None]
    # soft light falling around the subject (keeps it from looking cut out)
    halo = cv2.GaussianBlur(M, (0, 0), 90)[..., None]
    bg = bg * (1 + (0.6 if KIND != "group" else 0.0) * halo)
    out = canvas * Ms + bg * (1 - Ms)
    out += np.random.default_rng(3).normal(0, 2.6, (CH, CW))[..., None]
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).convert("RGBA")


T.background = background
T.LINE1, T.LINE2, T.TAG, T.OUTP = L1, L2, TAG, OUTP
T.main()
