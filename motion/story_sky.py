"""Story 1080x1920 — «سماء الأمل»: night sky, the logo figures as constellations, one gold star = you."""
import math
import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.argv = sys.argv[:1]
sys.path.insert(0, HERE)
import thumbnail as T  # noqa: E402
import ramadan_white as R  # noqa: E402

S = int(os.environ.get("SKY_S", "4"))
K = S / 3  # layout values are in S=3 pixels
POST = bool(os.environ.get("POST"))  # 4:5 feed post instead of 9:16 story
W, H = 1080 * S, (1350 if POST else 1920) * S
# layout (S=3 pixels): story values unchanged
LAY = dict(sc=4.6, oy=0.30, gy=0.34, hill=0.87, txt=2700, btn=2820, name=3240) if POST else \
    dict(sc=5.2, oy=0.36, gy=0.40, hill=0.84, txt=3750, btn=3870, name=4280)
GOLD = (236, 184, 60)
OUT = os.path.join(os.path.dirname(HERE), "thumbnail", "post_sky.png" if POST else "story_sky.png")
rng = np.random.default_rng(12)


def sky():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    t = (yy / H)[..., None]
    top, mid, low = np.array([4, 8, 26], np.float32), np.array([12, 28, 72], np.float32), np.array([30, 62, 128], np.float32)
    c = top * (1 - np.clip(t / 0.6, 0, 1)) + mid * np.clip(t / 0.6, 0, 1)
    k = np.clip((t - 0.6) / 0.4, 0, 1)
    c = c * (1 - k) + low * k
    # milky way band (diagonal, noisy)
    n = sum(cv2.resize(rng.random((max(2, H // s), max(2, W // s))).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC) * a
            for s, a in [(500, .5), (200, .3), (60, .2)])
    band = np.exp(-(((xx - W * 0.2) * 0.55 + (yy - H * 0.15) * 0.83 - 0) / 520) ** 2 * 0 - ((xx * 0.83 - yy * 0.55 + H * 0.08) / 420) ** 2)
    c += (band * np.clip(n - 0.35, 0, 1) * 55)[..., None] * np.array([0.7, 0.8, 1.0], np.float32)
    # warm horizon glow
    g = np.exp(-((yy - H * 0.86) / (H * 0.12)) ** 2) * np.exp(-((xx - W / 2) / (W * 0.7)) ** 2)
    c += (g * 40)[..., None] * np.array([1.0, 0.7, 0.35], np.float32)
    return c


def stars(c):
    layer = np.zeros((H, W), np.float32)
    for _ in range(1400):
        x, y = rng.integers(0, W), rng.integers(0, int(H * 0.82))
        b = rng.random() ** 3
        r = 1 + int(b * 3)
        cv2.circle(layer, (int(x), int(y)), r, float(0.35 + 0.65 * b), -1)
    glow = cv2.GaussianBlur(layer, (0, 0), 6) * 1.6
    tw = (layer + glow)[..., None] * np.array([230, 238, 255], np.float32)
    return c + tw


def glow_star(img, x, y, r, col, strength=1.0, flare=9):
    yy, xx = np.ogrid[0:H, 0:W]
    d = np.sqrt((xx - x) ** 2 + (yy - y) ** 2).astype(np.float32)
    core = np.clip(1 - d / r, 0, 1) ** 1.5
    halo = np.exp(-(d / (r * 5)) ** 2) * 0.55 + np.exp(-(d / (r * 14)) ** 2) * 0.22
    img += ((core + halo) * strength)[..., None] * np.array(col, np.float32)
    # 4-point flare
    for ang in ((0, 90) if flare else ()):
        L = r * flare
        a = math.radians(ang)
        fl = np.zeros((H, W), np.float32)
        cv2.line(fl, (int(x - L * math.cos(a)), int(y - L * math.sin(a))), (int(x + L * math.cos(a)), int(y + L * math.sin(a))), 1.0, max(3, int(r / 8)))
        img += (cv2.GaussianBlur(fl, (0, 0), 2.5) * 1.4 * strength)[..., None] * np.array(col, np.float32)


def constellations(img):
    sc = LAY["sc"] * K
    lw, lh = 302 * sc, 235 * sc
    ox, oy = W * 0.41 - lw / 2, H * LAY["oy"]
    lines = np.zeros((H, W), np.float32)
    pts_all = []
    for k in ["orange", "green", "red", "blue"]:
        a = np.asarray(Image.open(os.path.join(HERE, "parts", f"fig_{k}.png")).split()[3])
        m = (a > 110).astype(np.uint8)
        cnt = max(cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], key=cv2.contourArea)[:, 0, :].astype(np.float32)
        seg = np.sqrt((np.diff(cnt, axis=0, append=cnt[:1]) ** 2).sum(1))
        cum = np.concatenate([[0], np.cumsum(seg)])[:-1]
        n = 7
        idx = [int(np.searchsorted(cum, cum[-1] * i / n)) for i in range(n)]
        pts = [(ox + cnt[i, 0] * sc, oy + cnt[i, 1] * sc) for i in idx]
        for p, q in zip(pts, pts[1:] + pts[:1]):
            cv2.line(lines, (int(p[0]), int(p[1])), (int(q[0]), int(q[1])), 1.0, int(3 * K), cv2.LINE_AA)
        pts_all += pts
    img += (cv2.GaussianBlur(lines, (0, 0), 1.0) * 0.35 + cv2.GaussianBlur(lines, (0, 0), 8) * 0.12)[..., None] * np.array([150, 195, 255], np.float32)
    for x, y in pts_all:
        glow_star(img, x, y, (4 + rng.random() * 3) * K, (210, 228, 255), 0.75, flare=4 if rng.random() < 0.3 else 0)
    return pts_all, (ox + lw, oy)


def hills(img):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    h1 = H * LAY["hill"] + 60 * np.sin(xx / 410) + 35 * np.sin(xx / 170 + 1)
    h2 = H * (LAY["hill"] + 0.05) + 45 * np.sin(xx / 300 + 2) + 20 * np.sin(xx / 90)
    m1 = np.clip((yy - h1) / 4, 0, 1)[..., None]
    m2 = np.clip((yy - h2) / 4, 0, 1)[..., None]
    img[:] = img * (1 - m1) + np.array([10, 20, 46], np.float32) * m1
    img[:] = img * (1 - m2) + np.array([5, 10, 26], np.float32) * m2


def main():
    img = stars(sky())
    pts, (rx, ry) = constellations(img)
    hills(img)
    # the gold star: «أنت»
    gx, gy = W * 0.80, H * LAY["gy"]
    dl = np.zeros((H, W), np.float32)
    near = sorted(pts, key=lambda p: (p[0] - gx) ** 2 + (p[1] - gy) ** 2)[:2]
    for p in near:
        L = math.hypot(gx - p[0], gy - p[1])
        for s in np.arange(0, L, 34 * K):
            a = (int(p[0] + (gx - p[0]) * s / L), int(p[1] + (gy - p[1]) * s / L))
            b = (int(p[0] + (gx - p[0]) * min(L, s + 16 * K) / L), int(p[1] + (gy - p[1]) * min(L, s + 16 * K) / L))
            cv2.line(dl, a, b, 1.0, int(4 * K), cv2.LINE_AA)
    img += cv2.GaussianBlur(dl, (0, 0), 1.2)[..., None] * np.array(GOLD, np.float32) * 0.8
    glow_star(img, gx, gy, 24 * K, GOLD, 1.5, flare=7)
    c = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).convert("RGBA")
    R.gold_line(c, "أنت", T.font("Tajawal-ExtraBold.ttf", int(150 * K)), cx=gx, baseline=int(gy - 190 * K))

    # titles + mark
    mk = T.extract_mark()
    mk = mk.resize((int(mk.width * 0.62 * K), int(mk.height * 0.62 * K)), Image.LANCZOS)
    a = np.asarray(mk.split()[3], np.float32) / 255
    mk.putalpha(Image.fromarray((np.clip((a - .25) / .55, 0, 1) * 255).astype(np.uint8)))
    c.alpha_composite(mk, (int(140 * K), int(150 * K)))
    T.draw_line(c, "في سمـــاء الأمـــل", T.font("Tajawal-Regular.ttf", int(170 * K)), cx=W / 2, baseline=int(640 * K), fill=(225, 233, 250, 255))
    f2 = T.font("Tajawal-Bold.ttf", int(210 * K))
    x0, _, x1, _ = T.draw_line(Image.new("RGBA", c.size), "نجمةٌ تنقصنا", f2, cx=W / 2, baseline=int(900 * K))
    c.alpha_composite(T.brush_bar(int(x1 - x0) + int(70 * K), int(0.13 * 210 * K)), (int(x0 - 35 * K), int((900 + 0.10 * 210) * K) - 20))
    R.gold_line(c, "نجمةٌ تنقصنا", f2, cx=W / 2, baseline=int(900 * K))

    # message + button
    T.soft_shadow_line(c, "سماؤنا تتلألأ بنا… ونورها يكتمل بك", T.font("Tajawal-Bold.ttf", int(104 * K)), cx=W / 2, baseline=int(LAY["txt"] * K), opacity=0.5)
    ft = T.font("Tajawal-ExtraBold.ttf", int(118 * K))
    label = "انخرط الآن"
    tw = R.text_w(label, ft)
    bw, bh = tw + int(320 * K), int(232 * K)
    bx0, by0 = (W - bw) / 2, int(LAY["btn"] * K)
    glow = Image.new("RGBA", c.size, (0, 0, 0, 0))
    ImageDraw.Draw(glow).rounded_rectangle((bx0, by0, bx0 + bw, by0 + bh), bh // 2, fill=GOLD + (160,))
    c.alpha_composite(glow.filter(ImageFilter.GaussianBlur(40 * K)))
    d = ImageDraw.Draw(c)
    d.rounded_rectangle((bx0, by0, bx0 + bw, by0 + bh), bh // 2, fill=(224, 168, 40, 255))
    T.draw_line(c, label, ft, cx=W / 2 + 45 * K, baseline=int(by0 + bh / 2 + 42 * K), fill=(12, 22, 52, 255))
    ax, ay = bx0 + 95 * K, by0 + bh / 2
    d.line([(ax + 60 * K, ay), (ax, ay)], fill=(12, 22, 52, 255), width=int(16 * K))
    d.line([(ax + 26 * K, ay - 30 * K), (ax, ay), (ax + 26 * K, ay + 30 * K)], fill=(12, 22, 52, 255), width=int(16 * K), joint="curve")
    T.draw_line(c, "جمعية صناع الأمل", T.font("Tajawal-Regular.ttf", int(84 * K)), cx=W / 2, baseline=int(LAY["name"] * K), fill=(170, 185, 215, 255))

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    c = c.convert("RGB")
    c.save(OUT, optimize=True)
    c.resize((1080, H // S), Image.LANCZOS).save(OUT.replace(".png", f"_1080x{H // S}.jpg"), quality=94)
    print("ok")


if __name__ == "__main__":
    main()
