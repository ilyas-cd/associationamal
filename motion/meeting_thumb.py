"""Photo-template thumbnail (same template as the Aicha & Amina one) from a single still image.

python3 motion/meeting_thumb.py input.png out.png "line1" "line2" "tag" shift_1x
"""
import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
args = sys.argv[1:]
sys.argv = sys.argv[:1]
sys.path.insert(0, HERE)
import thumbnail as T  # noqa: E402
from enhance import upscale  # noqa: E402

SRC, OUTP, L1, L2, TAG = args[:5]
SHIFT = int(args[5]) * 3 if len(args) > 5 else 0  # move photo down (1x px) to free the dark top for the title
CW, CH = T.CW, T.CH
SHADE = float(args[6]) if len(args) > 6 else 0.0
TITLE_BOTTOM = 2480


def background(_t=None):
    src = np.array(Image.open(SRC).convert("RGB"))
    if src.shape[1] == CW and src.shape[0] == CH:  # already full-size artwork: use as is
        return Image.fromarray(src).convert("RGBA")
    src = cv2.fastNlMeansDenoisingColored(src, None, 3, 3, 7, 21)  # clean JPEG blocks before enlarging
    s = CW / src.shape[1]
    big = upscale(src, s)[:CH].astype(np.float32)
    # soft extension: the photo itself, enlarged and heavily blurred (no flat colour blocks)
    strip = src[: max(8, src.shape[0] // 9)].reshape(-1, 3).astype(np.float32)
    lum = strip.mean(1)
    wall = np.median(strip[lum >= np.percentile(lum, 45)], 0)  # wall colour only (ignores hair/heads)
    ext = np.ones((CH, CW, 3), np.float32) * wall
    ext *= (0.92 + 0.08 * cv2.resize(np.random.default_rng(1).random((6, 4)).astype(np.float32), (CW, CH)))[..., None]
    canvas = np.zeros((CH, CW, 3), np.float32)
    canvas[:min(CH, ext.shape[0])] = ext[:CH]
    if ext.shape[0] < CH:
        canvas[ext.shape[0]:] = ext[-1]
    h = min(CH - SHIFT, big.shape[0])
    ramp = np.ones((CH, 1, 1), np.float32)
    if SHIFT:
        ramp = np.clip((np.arange(CH) - SHIFT) / 420, 0, 1)[:, None, None]
    photo = np.zeros_like(canvas)
    photo[SHIFT:SHIFT + h] = big[:h]
    canvas = photo * ramp + canvas * (1 - ramp)
    # depth of field + gentle shade behind the title (subject below stays sharp)
    yy = np.arange(CH)
    q = np.clip((TITLE_BOTTOM - yy) / 600, 0, 1)
    mk = (q * q * (3 - 2 * q))[:, None, None]
    blur = cv2.GaussianBlur(canvas, (0, 0), 22)
    canvas = blur * mk + canvas * (1 - mk)
    canvas *= (1 - SHADE * np.clip((TITLE_BOTTOM + 300 - yy) / (TITLE_BOTTOM + 300), 0, 1) ** 0.8)[:, None, None]
    # fine grain: makes the enlarged photo read sharper
    rng = np.random.default_rng(3)
    canvas += rng.normal(0, 3.2, canvas.shape[:2])[..., None]
    return Image.fromarray(np.clip(canvas, 0, 255).astype(np.uint8)).convert("RGBA")


T.background = background
T.LINE1, T.LINE2, T.TAG, T.OUTP = L1, L2, TAG, OUTP
T.main()
