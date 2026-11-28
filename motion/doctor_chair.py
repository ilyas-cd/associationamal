"""«طبيب الأمل» launch post, Ghaith studio style — 1080x1350 (3x render).
A wooden stool under one spotlight, a white doctor's coat draped on it with a stethoscope:
the doctor who works in the shadows (no face, only his trace).
"""
import math
import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.argv = sys.argv[:1]
sys.path.insert(0, HERE)
import thumbnail as T  # noqa: E402

S = 3
W, H = 1080 * S, 1350 * S
FLOOR = 3180
CX = W / 2
GOLD = (248, 182, 36)
OUT = os.path.join(ROOT, "thumbnail", "doctor_initiative")
os.makedirs(OUT, exist_ok=True)
F = lambda n, s: T.font({"r": "Tajawal-Regular.ttf", "b": "Tajawal-Bold.ttf", "x": "Tajawal-ExtraBold.ttf"}[n], int(s * S))
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)


def studio():
    t = np.clip(yy / FLOOR, 0, 1)[..., None]
    wall = np.array([20, 26, 25], np.float32) * (1 - t) + np.array([46, 54, 51], np.float32) * t
    fl = np.array([34, 40, 38], np.float32) + 8 * np.clip((yy - FLOOR) / 700, 0, 1)[..., None]
    k = np.clip((yy - FLOOR + 25) / 50, 0, 1)[..., None]
    bg = wall * (1 - k) + fl * k
    # spotlight cone from the top + pool of light on the floor
    cone = np.clip(1 - np.abs(xx - CX) / (260 + (yy / FLOOR) * 900), 0, 1) ** 1.6 * np.clip(yy / FLOOR, 0, 1) ** 0.6
    bg += (cone * 34)[..., None] * np.array([1.0, 0.97, 0.88], np.float32)
    pool = np.exp(-(((xx - CX) / 1050) ** 2 + ((yy - FLOOR - 120) / 230) ** 2))
    bg += (pool * 38 * (yy > FLOOR - 20))[..., None] * np.array([1.0, 0.96, 0.86], np.float32)
    v = np.sqrt(((xx - CX) / (W * 0.7)) ** 2 + ((yy - H * 0.55) / (H * 0.7)) ** 2)
    bg *= (1 - 0.45 * np.clip(v, 0, 1) ** 2)[..., None]
    # dust in the light
    rng = np.random.default_rng(3)
    dust = np.zeros((H, W), np.float32)
    for _ in range(160):
        y = rng.uniform(200, FLOOR - 300)
        x = CX + rng.normal(0, 140 + y / FLOOR * 380)
        cv2.circle(dust, (int(x), int(y)), int(rng.integers(2, 5)), float(rng.uniform(.2, .7)), -1)
    bg += cv2.GaussianBlur(dust, (0, 0), 2)[..., None] * np.array([255, 245, 220], np.float32) * 0.6
    return bg


def shade(mask, top, bot, y0, y1):
    t = np.clip((yy - y0) / max(1, y1 - y0), 0, 1)[..., None]
    col = np.array(top, np.float32) * (1 - t) + np.array(bot, np.float32) * t
    return col, mask[..., None]


def paint(img, mask, col, soft=1.2):
    m = cv2.GaussianBlur(mask.astype(np.float32), (0, 0), soft)[..., None]
    img[:] = img * (1 - m) + col * m


def poly(pts):
    m = np.zeros((H, W), np.uint8)
    cv2.fillPoly(m, [np.array(pts, np.int32)], 1, cv2.LINE_AA)
    return m


def ell(cx, cy, rx, ry):
    m = np.zeros((H, W), np.uint8)
    cv2.ellipse(m, (int(cx), int(cy)), (int(rx), int(ry)), 0, 0, 360, 1, -1, cv2.LINE_AA)
    return m


def stroke(img, pts, width, col, alpha=1.0, blur=2.0):
    m = np.zeros((H, W), np.float32)
    cv2.polylines(m, [np.array(pts, np.int32)], False, 1.0, int(width), cv2.LINE_AA)
    m = cv2.GaussianBlur(m, (0, 0), blur)[..., None] * alpha
    img[:] = img * (1 - m) + np.array(col, np.float32) * m


def stool(img):
    sy, rx, ry, th = 2030, 520, 135, 95
    wd, wm, wl = (66, 40, 24), (118, 76, 44), (168, 116, 72)
    # floor shadow
    sh = np.exp(-(((xx - CX - 40) / 640) ** 2 + ((yy - FLOOR - 20) / 75) ** 2))
    img *= (1 - 0.65 * sh)[..., None]
    for (x0, x1, col) in [(CX + 40, CX + 70, wd), (CX - 330, CX - 440, wm), (CX + 330, CX + 440, wm)]:
        paint(img, poly([(x0 - 30, sy + 60), (x0 + 30, sy + 60), (x1 + 22, FLOOR + 10), (x1 - 22, FLOOR + 10)]), np.array(col, np.float32))
    ring = np.zeros((H, W), np.uint8)
    cv2.ellipse(ring, (int(CX), sy + 690), (360, 70), 0, 0, 360, 1, 26, cv2.LINE_AA)
    paint(img, ring, np.array(wd, np.float32))
    paint(img, ell(CX, sy + th, rx, ry) | poly([(CX - rx, sy), (CX + rx, sy), (CX + rx, sy + th), (CX - rx, sy + th)]), np.array(wd, np.float32))
    top = ell(CX, sy, rx, ry)
    grain = (np.sin(xx / 9 + np.sin(yy / 40) * 3) * 0.5 + 0.5)[..., None] * 12
    hl = np.exp(-(((xx - CX + 140) / 330) ** 2 + ((yy - sy + 30) / 90) ** 2))[..., None]
    paint(img, top, np.array(wm, np.float32) + grain + (np.array(wl, np.float32) - np.array(wm, np.float32)) * hl)
    return sy, rx, ry, th


def coat(img, sy, rx, ry, th):
    white_t, white_b = (246, 246, 242), (196, 202, 200)
    # folded body of the coat lying on the seat (slightly larger than the seat, soft bulge)
    seat = poly([(CX - rx - 30, sy - 10), (CX - rx + 80, sy - ry - 40), (CX - 120, sy - ry - 95), (CX + 200, sy - ry - 70),
                 (CX + rx + 10, sy - 50), (CX + rx + 40, sy + 40), (CX + 380, sy + ry + 20), (CX - 360, sy + ry + 30)])
    col, _ = shade(seat, white_t, (220, 224, 222), sy - ry - 100, sy + ry + 40)
    paint(img, seat, col)
    # front drape hanging over the edge of the seat, with a wavy hem
    hem = [(CX + 400 - k * 780, sy + 745 + 26 * math.sin(k * math.pi * 3.2) + 14 * math.sin(k * math.pi * 7.1)) for k in np.linspace(0, 1, 80)]
    drape = poly([(CX - 380, sy + 60), (CX + 400, sy + 60)] + hem)
    col, _ = shade(drape, (236, 238, 234), white_b, sy + 40, sy + 800)
    paint(img, drape, col)
    under = np.exp(-(((xx - CX) / 420) ** 2 + ((yy - sy - 790) / 60) ** 2)) * (yy > sy + 760)
    img *= (1 - 0.5 * under)[..., None]
    # hanging sleeve on the right
    sleeve = poly([(CX + 330, sy + 30), (CX + 470, sy + 10), (CX + 560, sy + 600), (CX + 545, sy + 900), (CX + 430, sy + 910),
                   (CX + 420, sy + 600)])
    col, _ = shade(sleeve, (232, 234, 230), (180, 186, 184), sy, sy + 920)
    paint(img, sleeve, col)
    stroke(img, [(CX + 432, sy + 880), (CX + 548, sy + 872)], 22, (150, 156, 154), 0.8, 3)  # cuff
    # folds (soft shadows) on drape and sleeve
    for x0, dx in [(-250, 40), (-80, -30), (90, 35), (250, -25)]:
        stroke(img, [(CX + x0, sy + 120), (CX + x0 + dx * 0.5, sy + 400), (CX + x0 + dx, sy + 720)], 46, (170, 176, 174), 0.45, 18)
        stroke(img, [(CX + x0 + 26, sy + 140), (CX + x0 + 26 + dx * 0.5, sy + 400), (CX + x0 + 26 + dx, sy + 700)], 16, (255, 255, 255), 0.35, 6)
    stroke(img, [(CX + 470, sy + 80), (CX + 500, sy + 500), (CX + 520, sy + 850)], 30, (160, 166, 164), 0.45, 14)
    # lapel / collar on the seat top
    stroke(img, [(CX - 220, sy - ry - 40), (CX - 60, sy - 10), (CX + 120, sy - ry - 50)], 14, (175, 180, 178), 0.8, 3)
    stroke(img, [(CX - 60, sy - 10), (CX - 50, sy + 120)], 10, (180, 185, 183), 0.6, 3)
    # breast pocket with pens and a small gold badge
    pk = poly([(CX - 300, sy + 230), (CX - 100, sy + 230), (CX - 108, sy + 450), (CX - 292, sy + 450)])
    paint(img, pk, np.array([226, 229, 225], np.float32))
    stroke(img, [(CX - 300, sy + 230), (CX - 100, sy + 230)], 10, (165, 170, 168), 0.8, 2)
    for px, pc in [(CX - 255, (40, 90, 160)), (CX - 220, (30, 30, 34))]:
        paint(img, poly([(px - 9, sy + 150), (px + 9, sy + 150), (px + 9, sy + 250), (px - 9, sy + 250)]), np.array(pc, np.float32))
        paint(img, ell(px, sy + 150, 9, 9), np.array(pc, np.float32))
    badge = poly([(CX + 60, sy + 250), (CX + 300, sy + 250), (CX + 300, sy + 330), (CX + 60, sy + 330)])
    paint(img, badge, np.array(GOLD, np.float32))
    # buttons
    for by in (sy + 520, sy + 650):
        paint(img, ell(CX + 20, by, 16, 16), np.array([205, 208, 205], np.float32))


def stethoscope(img, sy, ry):
    tube_c, hi = (38, 40, 44), (120, 124, 130)
    # Y-shaped binaural over the coat, tube running down the front and hanging
    left = [(CX - 330, sy - ry - 10), (CX - 260, sy - 60), (CX - 170, sy + 10)]
    right = [(CX + 20, sy - ry - 60), (CX - 60, sy - 40), (CX - 170, sy + 10)]
    for path in (left, right):
        stroke(img, path, 22, tube_c, 1.0, 1.5)
        stroke(img, path, 6, hi, 0.6, 1.2)
    for (ex, ey) in [left[0], right[0]]:
        paint(img, ell(ex, ey, 22, 22), np.array([200, 204, 208], np.float32))
    tube = [(CX - 170, sy + 10)] + [(CX - 170 - 150 * math.sin(k * math.pi * 0.9), sy + 10 + 820 * k) for k in np.linspace(0, 1, 30)[1:]]
    stroke(img, tube, 26, tube_c, 1.0, 1.5)
    stroke(img, [(x - 7, y) for x, y in tube], 7, hi, 0.55, 1.2)
    bx, by = tube[-1]
    paint(img, ell(bx, by + 70, 82, 82), np.array([176, 182, 188], np.float32))
    paint(img, ell(bx, by + 70, 56, 56), np.array([140, 146, 152], np.float32))
    paint(img, ell(bx - 22, by + 48, 22, 16), np.array([235, 238, 240], np.float32))


def compose():
    img = studio()
    sy, rx, ry, th = stool(img)
    coat(img, sy, rx, ry, th)
    stethoscope(img, sy, ry)
    # spotlight falling on the objects (brighter top, darker bottom)
    light = np.clip(1 - np.abs(xx - CX) / 900, 0, 1) * np.clip(1 - (yy - sy) / 1600, 0.75, 1.1)
    img *= (0.88 + 0.16 * light)[..., None]
    img += np.random.default_rng(5).normal(0, 2.2, (H, W))[..., None]
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).convert("RGBA")


def main():
    c = compose()
    # template text
    mk = T.extract_mark()
    mk = mk.resize((int(mk.width * 125 * S / mk.height), int(125 * S)), Image.LANCZOS)
    a = np.asarray(mk.split()[3], np.float32) / 255
    mk.putalpha(Image.fromarray((np.clip((a - .2) / .6, 0, 1) * 255).astype(np.uint8)))
    c.alpha_composite(mk, (60 * S, 55 * S))
    T.soft_shadow_line(c, "طبيـــب الأمـــل", F("r", 70), cx=W / 2, baseline=int(255 * S))
    f2 = F("b", 104)
    l2 = "يداوي في الخفاء"
    x0, _, x1, _ = T.draw_line(Image.new("RGBA", (W, H)), l2, f2, cx=W / 2, baseline=int(385 * S))
    bt, bb = int((385 - 0.27 * 104) * S), int((385 + 0.09 * 104) * S)
    c.alpha_composite(T.brush_bar(int(x1 - x0) + 40 * S, bb - bt), (int(x0 - 20 * S), bt - 20))
    T.soft_shadow_line(c, l2, f2, opacity=0.3, cx=W / 2, baseline=int(385 * S))
    T.soft_shadow_line(c, "لا نعرف اسمه… ونعرف أثره", F("x", 52), cx=W / 2, baseline=int(1155 * S), opacity=0.55)
    T.draw_line(c, "فحص • تحليل • عملية — شوية منك، شوية منّا", F("r", 36), cx=W / 2, baseline=int(1212 * S),
                fill=(200, 210, 206, 255))
    # Ghaith-style footer: tag right with bar, «اقرأ الوصف» left
    ft = F("r", 38)
    T.soft_shadow_line(c, "طبيب الأمل", ft, right=W - 66 * S, baseline=int(1300 * S), opacity=0.6)
    ImageDraw.Draw(c).rectangle((W - 52 * S, 1266 * S, W - 49 * S, 1304 * S), fill=(255, 255, 255, 255))
    T.draw_line(c, "اقرأ الوصف", F("r", 32), right=60 * S + 180 * S, baseline=int(1300 * S), fill=(190, 200, 196, 255))
    out = c.convert("RGB")
    out.save(os.path.join(OUT, "post_chair.png"), optimize=True)
    out.resize((1080, 1350), Image.LANCZOS).save(os.path.join(OUT, "post_chair_1080x1350.png"))
    print("ok")


if __name__ == "__main__":
    main()
