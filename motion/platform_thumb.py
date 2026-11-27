"""Re-do an existing 9:16 design in our thumbnail template: keep its middle (phone mockup + icons),
replace its header/title/pill with a clean dark background, then our mark, titles, blue bar and tag.

python3 motion/platform_thumb.py SRC OUT LINE1 LINE2 TAG [Y0 Y1]   (Y0..Y1 = kept band, in source px of a 900x1600 image)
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

SRC, OUTP, L1, L2, TAG = args[:5]
Y0, Y1 = (int(args[5]), int(args[6])) if len(args) > 6 else (785, 1262)
CW, CH = T.CW, T.CH
TOP = 2640  # where the kept band starts (template px), just under the title


def background(_t=None):
    src = np.array(Image.open(SRC).convert("RGB"))
    src = cv2.resize(src, (900, 1600), interpolation=cv2.INTER_AREA) if src.shape[:2] != (1600, 900) else src
    s = CW / src.shape[1]
    # clean background: per-row colour of the darker pixels, smoothed (keeps the original's tint and light)
    lum = src.mean(2)
    prof = np.array([np.median(src[y][lum[y] <= np.percentile(lum[y], 55)], 0) for y in range(src.shape[0])], np.float32)
    bad = slice(1180, 1420)  # rows of the yellow pill/glow: interpolate the background across them
    prof[bad] = np.linspace(prof[1170], prof[1430], 1420 - 1180)
    prof = cv2.GaussianBlur(prof[:, None, :], (0, 0), 60)[:, 0, :]
    prof = cv2.resize(prof[:, None, :], (1, CH), interpolation=cv2.INTER_LINEAR)[:, 0, :]
    canvas = np.repeat(prof[:, None, :], CW, 1).astype(np.float32)
    yy, xx = np.mgrid[0:CH, 0:CW].astype(np.float32)
    v = np.sqrt(((xx - CW / 2) / (CW * 0.8)) ** 2 + ((yy - CH * 0.55) / (CH * 0.7)) ** 2)
    canvas *= (1.08 - 0.3 * np.clip(v, 0, 1) ** 2)[..., None]
    rng = np.random.default_rng(4)  # faint stars like the original
    for _ in range(260):
        x, y, r = rng.integers(0, CW), rng.integers(0, CH), rng.uniform(2, 6)
        cv2.circle(canvas, (int(x), int(y)), int(r), tuple(float(c) for c in rng.uniform(150, 230) * np.array([1, .95, .75])), -1)
    canvas = cv2.GaussianBlur(canvas, (0, 0), 1.2)
    # the kept band, enlarged a little and placed under the title
    z = s  # no zoom: side icons stay whole
    band = upscale(src[Y0:Y1], z).astype(np.float32)
    cx0 = (band.shape[1] - CW) // 2
    band = band[:, cx0:cx0 + CW]
    by0 = TOP
    h = min(band.shape[0], CH - by0)
    ramp = np.ones(h, np.float32)
    f = int(80 * z)
    ramp[:f] = np.linspace(0, 1, f) ** 1.5
    ramp[-f:] = np.linspace(1, 0, f) ** 1.5
    a = ramp[:, None, None]
    canvas[by0:by0 + h] = band[:h] * a + canvas[by0:by0 + h] * (1 - a)
    canvas += np.random.default_rng(3).normal(0, 2.2, (CH, CW))[..., None]
    return Image.fromarray(np.clip(canvas, 0, 255).astype(np.uint8)).convert("RGBA")


T.background = background
T.LINE1, T.LINE2, T.TAG, T.OUTP = L1, L2, TAG, OUTP
T.main()
