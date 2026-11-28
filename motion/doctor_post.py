"""Launch post for the «طبيب الأمل» initiative — 1080x1350 (rendered 3x). Stethoscope forming a heart + pulse line."""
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
import ramadan_white as R  # noqa: E402

S = 3
W, H = 1080 * S, 1350 * S
GOLD = (248, 182, 36)
WHITE = (255, 255, 255, 255)
OUT = os.path.join(ROOT, "thumbnail", "doctor_initiative")
os.makedirs(OUT, exist_ok=True)
F = lambda n, s: T.font({"r": "Tajawal-Regular.ttf", "b": "Tajawal-Bold.ttf", "x": "Tajawal-ExtraBold.ttf"}[n], int(s * S))


def background():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    t = (yy / H)[..., None]
    bg = np.array([8, 30, 32], np.float32) * (1 - t) + np.array([12, 52, 50], np.float32) * t
    d = np.sqrt(((xx - W / 2) / (W * 0.55)) ** 2 + ((yy - H * 0.52) / (H * 0.38)) ** 2)
    bg += (np.clip(1 - d, 0, 1) ** 2 * 40)[..., None] * np.array([0.7, 1.0, 0.9], np.float32)
    rng = np.random.default_rng(9)
    st = np.zeros((H, W), np.float32)
    for _ in range(260):
        cv2.circle(st, (int(rng.integers(0, W)), int(rng.integers(0, H))), int(rng.integers(2, 5)), float(rng.uniform(.2, .7)), -1)
    bg += cv2.GaussianBlur(st, (0, 0), 1.5)[..., None] * np.array([235, 215, 150], np.float32)
    bg += np.random.default_rng(1).normal(0, 2, (H, W))[..., None]
    c = Image.fromarray(np.clip(bg, 0, 255).astype(np.uint8)).convert("RGBA")
    mk = T.extract_mark()
    mk = mk.resize((int(mk.width * 2900 / mk.height), 2900), Image.LANCZOS)
    mk.putalpha(mk.split()[3].point(lambda v: int(v * 0.05)))
    c.alpha_composite(mk, ((W - mk.width) // 2, int(H * 0.52 - mk.height / 2)))
    return c


def glow_line(c, pts, width, col, glow=0.55, blur=28, closed=False):
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).line(pts + ([pts[0]] if closed else []), fill=255, width=width, joint="curve")
    g = Image.new("RGBA", (W, H), col + (0,))
    g.putalpha(m.filter(ImageFilter.GaussianBlur(blur)).point(lambda v: int(v * glow)))
    c.alpha_composite(g)
    l = Image.new("RGBA", (W, H), col + (0,))
    l.putalpha(m)
    c.alpha_composite(l)


def stethoscope_heart(c, cx, cy, s):
    # heart curve for the tubing (open at the top, where the earpieces rise)
    ts = np.linspace(0.18, 2 * math.pi - 0.18, 400)
    hx = 16 * np.sin(ts) ** 3
    hy = -(13 * np.cos(ts) - 5 * np.cos(2 * ts) - 2 * np.cos(3 * ts) - np.cos(4 * ts))
    pts = [(cx + x * s, cy + y * s) for x, y in zip(hx, hy)]
    # ECG pulse through the heart
    ecg = []
    x0, x1 = cx - 19 * s, cx + 19 * s
    for x in np.linspace(x0, x1, 600):
        u = (x - cx) / s
        y = 0.0
        y += -9 * math.exp(-((u + 1.2) / 0.35) ** 2) + 12 * math.exp(-((u - 0.2) / 0.35) ** 2) - 4 * math.exp(-((u - 1.4) / 0.4) ** 2)
        y += -2.2 * math.exp(-((u + 5) / 0.9) ** 2) - 2.2 * math.exp(-((u - 5.5) / 0.9) ** 2)
        ecg.append((x, cy + 1.5 * s + y * s * 0.55))
    glow_line(c, ecg, int(5 * S), (120, 230, 200), glow=0.6, blur=22)
    glow_line(c, pts, int(15 * S), GOLD, glow=0.5, blur=36)
    # earpieces: two tubes rising from the heart's top lobes, ending in small round tips
    left_end, right_end = pts[0], pts[-1]
    for (ex, ey), sgn in [(left_end, 1), (right_end, -1)]:
        tube = [(ex, ey)]
        for k in np.linspace(0, 1, 40):
            tube.append((ex + sgn * 2.2 * s * math.sin(k * math.pi * 0.5), ey - 7.5 * s * k))
        glow_line(c, tube, int(12 * S), GOLD, glow=0.45, blur=24)
        tx, ty = tube[-1]
        r = 2.1 * s
        ImageDraw.Draw(c).ellipse((tx - r, ty - r, tx + r, ty + r), fill=(250, 245, 230, 255), outline=GOLD + (255,), width=int(4 * S))
    # chest piece hanging at the heart's bottom point
    bx, by = cx, cy + 17.5 * s
    tail = [(cx, cy + 16.2 * s), (bx, by + 3 * s)]
    glow_line(c, tail, int(12 * S), GOLD, glow=0.45, blur=24)
    r = 4.6 * s
    disc = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(disc)
    d.ellipse((bx - r, by + 3 * s, bx + r, by + 3 * s + 2 * r), fill=(225, 230, 232, 255), outline=GOLD + (255,), width=int(6 * S))
    d.ellipse((bx - r * 0.62, by + 3 * s + r * 0.38, bx + r * 0.62, by + 3 * s + r * 1.62), fill=(185, 195, 200, 255))
    d.ellipse((bx - r * 0.5, by + 3 * s + r * 0.5, bx - r * 0.05, by + 3 * s + r * 0.95), fill=(255, 255, 255, 170))
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sh.putalpha(disc.split()[3].filter(ImageFilter.GaussianBlur(30)).point(lambda v: int(v * 0.5)))
    c.alpha_composite(sh, (0, 30))
    c.alpha_composite(disc)
    # small cross (medical) inside the heart, top-right lobe
    cx2, cy2, a = cx + 7.2 * s, cy - 6.5 * s, 2.1 * s
    ImageDraw.Draw(c).rounded_rectangle((cx2 - a * 0.33, cy2 - a, cx2 + a * 0.33, cy2 + a), a * 0.15, fill=(255, 255, 255, 230))
    ImageDraw.Draw(c).rounded_rectangle((cx2 - a, cy2 - a * 0.33, cx2 + a, cy2 + a * 0.33), a * 0.15, fill=(255, 255, 255, 230))


def main():
    c = background()
    stethoscope_heart(c, W / 2, H * 0.455, 12.5 * S)
    # mark
    mk = T.extract_mark()
    mk = mk.resize((int(mk.width * 125 * S / mk.height), int(125 * S)), Image.LANCZOS)
    a = np.asarray(mk.split()[3], np.float32) / 255
    mk.putalpha(Image.fromarray((np.clip((a - .2) / .6, 0, 1) * 255).astype(np.uint8)))
    c.alpha_composite(mk, (60 * S, 55 * S))
    # titles (template: thin line + bold title with blue bar)
    T.soft_shadow_line(c, "مبـــادرة جديـــدة", F("r", 66), cx=W / 2, baseline=int(240 * S))
    f2 = F("b", 118)
    x0, _, x1, _ = T.draw_line(Image.new("RGBA", (W, H)), "طبيب الأمل", f2, cx=W / 2, baseline=int(380 * S))
    bt, bb = int((380 - 0.27 * 118) * S), int((380 + 0.09 * 118) * S)
    c.alpha_composite(T.brush_bar(int(x1 - x0) + 40 * S, bb - bt), (int(x0 - 20 * S), bt - 20))
    T.soft_shadow_line(c, "طبيب الأمل", f2, opacity=0.3, cx=W / 2, baseline=int(380 * S))
    # message
    T.soft_shadow_line(c, "شوية منك… شوية منّا… ونفرّجو كربة مريض", F("x", 50), cx=W / 2, baseline=int(1035 * S), opacity=0.5)
    T.draw_line(c, "فحص • تحليل • عملية — نداء لكل طبيب يحب يدير الخير", F("r", 36), cx=W / 2, baseline=int(1095 * S),
                fill=(195, 220, 212, 255))
    # gold button
    ft = F("x", 46)
    label = "سجّل كطبيب متطوع"
    tw = R.text_w(label, ft)
    bw, bh = tw + 110 * S, 88 * S
    bx0, by0 = (W - bw) / 2, 1145 * S
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(glow).rounded_rectangle((bx0, by0, bx0 + bw, by0 + bh), bh // 2, fill=GOLD + (150,))
    c.alpha_composite(glow.filter(ImageFilter.GaussianBlur(40)))
    ImageDraw.Draw(c).rounded_rectangle((bx0, by0, bx0 + bw, by0 + bh), bh // 2, fill=GOLD + (255,))
    T.draw_line(c, label, ft, cx=W / 2, baseline=int(by0 + bh / 2 + 17 * S), fill=(18, 40, 36, 255))
    T.draw_line(c, "جمعية صناع الأمل", F("r", 32), cx=W / 2, baseline=int(1290 * S), fill=(160, 190, 182, 255))
    out = c.convert("RGB")
    out.save(os.path.join(OUT, "post_launch.png"), optimize=True)
    out.resize((1080, 1350), Image.LANCZOS).save(os.path.join(OUT, "post_launch_1080x1350.png"))
    print("ok")


if __name__ == "__main__":
    main()
