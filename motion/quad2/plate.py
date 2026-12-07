"""2.5D action plate from the still quad photo: the lead quad is cut out, the sand scrolls under it with
motion blur (faster near the camera), the quad bounces on the bumps, and dust is kicked up behind the wheels.

python3 motion/quad2/plate.py MASK.png OUTDIR SECONDS
"""
import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
MASK, OUT, SECS = sys.argv[1], sys.argv[2], float(sys.argv[3])
FPS, S = 30, 1350
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(4)

img = cv2.resize(cv2.imread(os.path.join(HERE, "assets", "hero.jpg")), (S, S), interpolation=cv2.INTER_LANCZOS4).astype(np.float32)
m = (cv2.imread(MASK, 0) > 127).astype(np.uint8)
alpha = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.6)

# background without the lead quad
hole = cv2.dilate(m, np.ones((11, 11), np.uint8))
bg = cv2.inpaint(img.astype(np.uint8), hole, 9, cv2.INPAINT_TELEA).astype(np.float32)
bg = np.where(hole[..., None] > 0, cv2.GaussianBlur(bg, (0, 0), 4), img)
# mirror-tile the ground so the scroll never shows a seam
bg2 = np.concatenate([bg, bg[:, ::-1]], axis=1)

# quad sprite (bbox)
ys, xs = np.nonzero(m)
y0, y1, x0, x1 = ys.min() - 6, ys.max() + 6, xs.min() - 6, xs.max() + 6
sprite = img[y0:y1, x0:x1]
sa = alpha[y0:y1, x0:x1]

HOR = 690  # rows below this are ground that flows past
yy = np.arange(S, dtype=np.float32)
depth = np.clip((yy - HOR) / (S - HOR), 0, 1) ** 1.3  # 0 at horizon, 1 at the bottom
SPEED = 760.0  # px/s at the bottom row
gx, gy = np.meshgrid(np.arange(S, dtype=np.float32), yy)
KS = [1, 7, 15, 27, 45]


def hblur(a, k):
    if k <= 1:
        return a
    ker = np.ones((1, k), np.float32) / k
    return cv2.filter2D(a, -1, ker, borderType=cv2.BORDER_REFLECT)


# dust particles: (birth, x, y, vx, vy, r0, life, emitter)
P = []
for _ in range(int(SECS * 110)):
    b = rng.uniform(-1.2, SECS)
    e = rng.choice(3, p=[0.45, 0.35, 0.20])
    ex, ey = [(455, 905), (560, 935), (880, 905)][e]
    P.append((b, ex + rng.normal(0, 14), ey + rng.normal(0, 8), -rng.uniform(380, 820) * (0.6 if e == 2 else 1.0),
              -rng.uniform(40, 190), rng.uniform(10, 26), rng.uniform(0.7, 1.6), e))

sunx = S * 0.86


def dust_layer(t):
    acc = np.zeros((S, S), np.float32)
    for b, ex, ey, vx, vy, r0, life, e in P:
        age = t - b
        if age < 0 or age > life:
            continue
        u = age / life
        x = ex + vx * age * (1 - 0.35 * u)
        y = ey + vy * age + 60 * age * age
        r = r0 + 110 * u ** 0.7
        a = (1 - u) ** 1.6 * min(1, age * 12) * 0.22
        X0, X1 = int(max(0, x - 2.5 * r)), int(min(S, x + 2.5 * r))
        Y0, Y1 = int(max(0, y - 2.5 * r)), int(min(S, y + 2.5 * r))
        if X1 <= X0 or Y1 <= Y0:
            continue
        sx = np.arange(X0, X1, dtype=np.float32)[None, :] - x
        sy = np.arange(Y0, Y1, dtype=np.float32)[:, None] - y
        acc[Y0:Y1, X0:X1] += a * np.exp(-(sx * sx + sy * sy) / (2 * r * r))
    return np.clip(acc, 0, 0.9)


lit = np.clip(0.75 + 0.45 * (gx / sunx), 0.7, 1.25)[..., None]
DUSTC = np.array([118, 168, 226], np.float32)  # BGR warm sand

# the riders behind ride along with us: keep their block static
BACKQ = np.zeros((S, S), np.float32)
BACKQ[600:800, 120:450] = 1
BACKQ = cv2.GaussianBlur(BACKQ, (0, 0), 18)

n = int(round(SECS * FPS))
for i in range(n):
    t = i / FPS
    # ground flow (leftwards, a little downward), wrap so the dunes keep coming
    off = SPEED * depth * t
    mapx = (gx + off[:, None]) % (2 * S)
    mapy = gy
    flow = cv2.remap(bg2, mapx, mapy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    # motion blur grows with depth
    blurred = [hblur(flow, k) for k in KS]
    w = depth * (len(KS) - 1)
    out = np.zeros_like(flow)
    for j in range(len(KS)):
        wj = np.clip(1 - np.abs(w - j), 0, 1)[:, None, None]
        out += blurred[j] * wj
    sky = np.maximum(np.clip((HOR + 20 - yy) / 40, 0, 1)[:, None], BACKQ)[..., None]
    out = bg * sky + out * (1 - sky)
    # dust behind the quad
    dl = dust_layer(t)[..., None]
    out = out * (1 - dl) + DUSTC * lit * dl
    # quad: bounce + tiny roll, creeping forward
    dy = 3.2 * np.sin(2 * np.pi * 7.3 * t) + 1.8 * np.sin(2 * np.pi * 11.7 * t + 1) + 5 * max(0, np.sin(2 * np.pi * 1.1 * t)) ** 12
    ang = 0.45 * np.sin(2 * np.pi * 5.1 * t)
    dx = 0.0
    sc = 1.0
    h, wd = sprite.shape[:2]
    Mx = cv2.getRotationMatrix2D((wd / 2, h * 0.8), ang, sc)
    Mx[0, 2] += x0 + dx - (sc - 1) * wd * 0.0
    Mx[1, 2] += y0 + dy - (sc - 1) * h * 0.8
    spr = cv2.warpAffine(sprite, Mx, (S, S), flags=cv2.INTER_LINEAR, borderValue=0)
    spa = cv2.warpAffine(sa, Mx, (S, S), flags=cv2.INTER_LINEAR, borderValue=0)[..., None]
    # contact shadows under the tyres, bouncing with the quad
    sh = np.zeros((S, S), np.float32)
    for (wx, wy, rx) in [(425, 928, 60), (605, 1000, 75), (895, 978, 70)]:
        cv2.ellipse(sh, (int(wx), int(wy + dy * 0.3)), (rx, 16), 0, 0, 360, 0.55 - 0.03 * abs(dy), -1)
    sh = cv2.GaussianBlur(sh, (0, 0), 11)[..., None]
    out = out * (1 - sh)
    out = out * (1 - spa) + spr * spa
    # a thin veil of dust in front, near the wheels
    front = cv2.GaussianBlur(dl[..., 0], (0, 0), 8)[..., None] * 0.35 * np.clip((gy - 780) / 120, 0, 1)[..., None]
    out = out * (1 - front) + DUSTC * lit * front
    out += rng.normal(0, 2.2, (S, S, 1)).astype(np.float32)
    cv2.imwrite(os.path.join(OUT, f"p_{i:04d}.jpg"), np.clip(out, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 93])
print("plate frames", n)
