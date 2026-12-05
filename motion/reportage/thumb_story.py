"""Instagram (9:16) thumbnail for the reportage in the association's usual template.

python3 motion/reportage/thumb_story.py SRC_FRAME OUT
Photo: the man next to the lit street light facing the sea at night (IMG_4356 start), sky extended upward,
dark cinematic grade, subject lit; template mark / thin line / bold title with blue bar / tag.
"""
import os
import sys

import cv2
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "motion"))
SRC, OUT = sys.argv[1], sys.argv[2]
sys.argv = sys.argv[:1]
import thumbnail as T  # noqa: E402
from segment import person_mask  # noqa: E402

CW, CH = T.CW, T.CH
X0, X1 = 300, 1160   # crop: street light on the left, man on the right
Y_TOP = 1762         # where the photo starts on the canvas


def smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def background(_t=None):
    bgr = cv2.imread(SRC)
    sky = bgr[:560].copy()  # smooth the compression bands in the sky
    for _ in range(3):
        sky = cv2.bilateralFilter(sky, 15, 12, 9)
    bgr[:560] = sky
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    pm = person_mask(rgb)[:, X0:X1]
    bgr = cv2.fastNlMeansDenoisingColored(bgr, None, 3, 6, 7, 21)[:, X0:X1]
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    s = CW / rgb.shape[1]
    ph = int(round(rgb.shape[0] * s))
    big = cv2.resize(rgb, (CW, ph), interpolation=cv2.INTER_LANCZOS4).astype(np.float32) / 255
    bm = cv2.resize(pm, (CW, ph), interpolation=cv2.INTER_LINEAR)
    h = CH - Y_TOP
    big, bm = big[:h], bm[:h]
    # sky extension above the photo: column colours of the photo's top band, darkening upward
    band = cv2.GaussianBlur(big[:400].mean(0, keepdims=True), (0, 0), 60)
    canvas = np.repeat(band, CH, 0)
    M = np.zeros((CH, CW), np.float32)
    ramp = smooth((np.arange(CH) - Y_TOP) / 420)[:, None, None]
    photo = np.zeros_like(canvas)
    photo[Y_TOP:] = big
    M[Y_TOP:] = bm
    a = photo * ramp + canvas * (1 - ramp)
    yy, xx = np.mgrid[0:CH, 0:CW].astype(np.float32)
    lum = a.mean(2, keepdims=True)
    # night grade: cool deep shadows, warm city lights
    a = a ** 1.2
    warm = smooth((lum - 0.42) / 0.4)
    a = a * np.array([0.86, 0.95, 1.10]) * (1 - warm) + a * np.array([1.18, 1.02, 0.78]) * warm
    sky = smooth((3600 - yy) / 3600)[..., None]
    a *= 1 - 0.55 * sky
    hi = np.clip(lum - 0.62, 0, 1) * 2.2
    a += 0.5 * cv2.GaussianBlur((hi * np.array([1.0, 0.78, 0.42])).astype(np.float32), (0, 0), 40)
    d = np.sqrt(((xx - CW * 0.5) / (CW * 0.85)) ** 2 + ((yy - CH * 0.6) / (CH * 0.62)) ** 2)
    a *= (1 - 0.5 * smooth(d - 0.5))[..., None]
    # light the subject
    p = cv2.GaussianBlur(M, (0, 0), 3)[..., None]
    a = a * (1 - p) + (a * 1.5 + 0.02) * p
    inner = np.clip(M - cv2.erode(M, np.ones((15, 15), np.uint8)), 0, 1)
    a += cv2.GaussianBlur(inner, (0, 0), 4)[..., None] * np.array([0.09, 0.10, 0.12])
    a = np.clip(a, 0, 1) * 255 + np.random.default_rng(3).normal(0, 2.6, (CH, CW, 1))
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA")


T.background = background
T.LINE1, T.LINE2, T.TAG, T.OUTP = "من الحلم…", "إلى بداية جديدة", "ريبورتاج", OUT
T.main()
