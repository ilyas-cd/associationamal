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


def background(_t=None):
    src = np.array(Image.open(SRC).convert("RGB"))
    if src.shape[1] == CW and src.shape[0] == CH:  # already full-size artwork: use as is
        return Image.fromarray(src).convert("RGBA")
    src = cv2.fastNlMeansDenoisingColored(src, None, 3, 3, 7, 21)  # clean JPEG blocks before enlarging
    s = CW / src.shape[1]
    big = upscale(src, s)
    big = big[:CH]
    canvas = np.zeros((CH, CW, 3), np.float32)
    top_col = np.median(src[:25].reshape(-1, 3), 0)
    canvas[:] = top_col
    h = min(CH - SHIFT, big.shape[0])
    canvas[SHIFT:SHIFT + h] = big[:h]
    # smooth seam between the extended dark top and the photo
    if SHIFT:
        ramp = np.clip((np.arange(CH) - SHIFT) / 500, 0, 1)[:, None, None]
        canvas = canvas * ramp + top_col * (1 - ramp)
    # fine grain: makes the enlarged photo read sharper
    rng = np.random.default_rng(3)
    canvas += rng.normal(0, 3.2, canvas.shape[:2])[..., None]
    return Image.fromarray(np.clip(canvas, 0, 255).astype(np.uint8)).convert("RGBA")


T.background = background
T.LINE1, T.LINE2, T.TAG, T.OUTP = L1, L2, TAG, OUTP
T.main()
