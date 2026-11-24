"""White Ghaith-style thumbnail for the members' meeting (اللقاء التواصلي / استقبال المنخرطين). 3375x6000.

Approved rules: blue + association gold + white, gold mark, gold titles with the blue line *under* the title.
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.argv = sys.argv[:1]
sys.path.insert(0, HERE)
import ramadan_white as R  # noqa: E402  (watercolor, sketch, gold_line, mark helpers)
import thumbnail as T  # noqa: E402

CW, CH = 3375, 6000
BLUE, BLUE_D, GOLD, GRAY = R.BLUE, R.BLUE_D, R.BLACK, R.GRAY
OUT = os.path.join(os.path.dirname(HERE), "thumbnail", "members_meeting_white.png")

LINE1 = "اللقـــاء التواصـــلي"
LINE2 = "استقبال المنخرطين"
EN = "Welcoming Our New Members"
TAG = "اللقاء التواصلي"
rng = np.random.default_rng(21)


def person(cx, base, size, hijab=False):
    """Clean standing figure: head (or hijab) + rounded shoulders, tapered body. Returns (shape pieces, outline)."""
    hr = size * 0.125
    hy = base - size * 0.80
    sw, bw = size * 0.25, size * 0.29
    top = base - size * 0.58
    body = [(cx + math.cos(t) * sw, top + 70 - math.sin(t) * 70) for t in np.linspace(math.pi, 0, 30)]
    body += [(cx + bw, base), (cx - bw, base)]
    if hijab:
        hood = [(cx + math.cos(t) * hr * 1.25, hy - math.sin(t) * hr * 1.3) for t in np.linspace(math.pi, 0, 30)]
        hood += [(cx + sw * 0.82, top + 40), (cx - sw * 0.82, top + 40)]
        return [("poly", body), ("poly", hood)], hood + [hood[0]], body[:30]
    head = [(cx + hr * math.cos(t), hy + hr * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 40)]
    return [("poly", body), ("poly", head)], head + [head[0]], body[:30]


def bubble(cx, cy, rw, rh, tail_left=True):
    pts = [(cx + rw * math.cos(t), cy + rh * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 50)]
    tx = cx - rw * 0.45 if tail_left else cx + rw * 0.45
    tail = [(tx - 25, cy + rh * 0.85), (tx - (60 if tail_left else -60), cy + rh * 1.6), (tx + 30, cy + rh * 0.9)]
    return pts, tail


def illustration(w=2700, h=1500):
    canvas = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    line = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(line)
    ink = BLUE_D + (185,)
    shades = [(30, 132, 196), (70, 160, 215), (110, 180, 225), (40, 110, 170)]
    # soft ground ellipse
    gm = Image.new("L", (w, h), 0)
    ImageDraw.Draw(gm).ellipse((250, h - 260, w - 250, h - 40), fill=255)
    pass
    # the association's four figures, large, in blue watercolor (members coming together)
    sc = 4.3
    shades4 = {"orange": (70, 160, 215), "green": (30, 132, 196), "red": (40, 110, 170), "blue": (110, 180, 225)}
    lw, lh = 434 * sc, 235 * sc
    ox, oy = (w - 302 * sc) / 2 - 120, h - lh - 30  # centre the four figures (logo bbox x 0-302)
    for k, col in shades4.items():
        fig = Image.open(os.path.join(HERE, "parts", f"fig_{k}.png")).split()[3]
        fig = fig.resize((int(434 * sc), int(235 * sc)), Image.LANCZOS).filter(ImageFilter.GaussianBlur(2))
        m = Image.new("L", (w, h), 0)
        m.paste(fig, (int(ox), int(oy)))
        m = m.point(lambda v: 255 if v > 110 else 0)
        canvas.alpha_composite(R.watercolor(m, col, 0.7, len(k) * 13))
        edge = ImageChops.subtract(m.filter(ImageFilter.MaxFilter(7)), m).filter(ImageFilter.GaussianBlur(1.2))
        e = Image.new("RGBA", (w, h), BLUE_D + (0,))
        e.putalpha(edge.point(lambda v: int(v * 0.7)))
        line.alpha_composite(e)
    # two speech bubbles = communication
    for cx, cy, rw, rh, left, seed in [(2120, 300, 230, 130, True, 1), (2430, 600, 175, 102, True, 2)]:
        pts, tail = bubble(cx, cy, rw, rh, left)
        m = Image.new("L", (w, h), 0)
        ImageDraw.Draw(m).polygon(pts, fill=255)
        ImageDraw.Draw(m).polygon(tail, fill=255)
        canvas.alpha_composite(R.watercolor(m, (120, 190, 235), 0.45, seed))
        R.sketch(d, pts, ink, 5, 1.5, 2)
        for k in range(3):  # dots
            dx = cx - 60 + k * 60
            d.ellipse((dx - 14, cy - 14, dx + 14, cy + 14), fill=BLUE + (200,))
    # small hearts floating
    for hx, hy, hs in [(560, 420, 30), (1500, 110, 34), (2520, 120, 24)]:
        m = Image.new("L", (w, h), 0)
        T_heart(ImageDraw.Draw(m), hx, hy, hs)
        canvas.alpha_composite(R.watercolor(m, (226, 170, 40), 0.7, hx))
    canvas.alpha_composite(line.filter(ImageFilter.GaussianBlur(0.8)))
    return canvas


def T_heart(d, hx, hy, hs):
    d.ellipse((hx - hs * 1.9, hy - hs * 1.2, hx - hs * 0.1, hy + hs * 0.5), fill=255)
    d.ellipse((hx - hs * 0.1, hy - hs * 1.2, hx + hs * 1.7, hy + hs * 0.5), fill=255)
    d.polygon([(hx - hs * 1.85, hy), (hx + hs * 1.65, hy), (hx - hs * 0.1, hy + hs * 1.8)], fill=255)


def gold_mark(c):
    from scipy import ndimage as nd
    mk = T.extract_mark().resize((541 - 212 + 1, 1339 - 902 + 1), Image.LANCZOS)
    a = np.asarray(mk.split()[3], np.float32) / 255
    lab, n = nd.label(a > 0.5)
    sizes = nd.sum(a > 0.5, lab, range(1, n + 1))
    keep = nd.binary_dilation(np.isin(lab, [k + 1 for k, sz in enumerate(sizes) if sz > 300]), iterations=3)
    a = np.clip((a - 0.2) / 0.6, 0, 1) * keep
    g = Image.new("RGBA", mk.size, GOLD[:3] + (0,))
    g.putalpha(Image.fromarray((a * 255).astype(np.uint8)))
    c.alpha_composite(g, (212, 902))


def main():
    c = Image.new("RGBA", (CW, CH), (255, 255, 255, 255))
    c.alpha_composite(Image.fromarray(np.dstack([np.full((CH, CW), v, np.uint8) for v in (246, 249, 252)] +
                                                [(R.noise(CH, CW, 400, 1) * 18).astype(np.uint8)])))
    gold_mark(c)
    # titles (same grid as every template)
    R.gold_line(c, LINE1, T.font("Tajawal-Regular.ttf", 300), cx=CW / 2, baseline=1938)
    size2 = 300
    while size2 > 225:
        if R.text_w(LINE2, T.font("Tajawal-Bold.ttf", size2)) <= 2700:
            break
        size2 -= 5
    f2 = T.font("Tajawal-Bold.ttf", size2)
    probe = Image.new("RGBA", c.size)
    x0, _, x1, _ = T.draw_line(probe, LINE2, f2, cx=CW / 2, baseline=2355)
    bt, bb = int(2355 + 0.10 * size2), int(2355 + 0.23 * size2)  # blue line UNDER the gold title
    c.alpha_composite(T.brush_bar(int(x1 - x0) + 105, bb - bt), (int(x0 - 50), bt - 20))
    R.gold_line(c, LINE2, f2, outline=9, cx=CW / 2, baseline=2355)
    T.draw_line(c, EN, T.font("Tajawal-Regular.ttf", 105), cx=CW / 2, baseline=2640, fill=GRAY)
    # illustration
    ill = illustration()
    c.alpha_composite(ill, ((CW - ill.width) // 2, 2950))
    # short line under the scene
    R.gold_line(c, "معًا نصنع الأمل", T.font("Tajawal-Bold.ttf", 120), cx=CW / 2, baseline=4800)
    d = ImageDraw.Draw(c)
    d.rounded_rectangle((CW / 2 - 90, 4855, CW / 2 + 90, 4867), 6, fill=BLUE + (255,))
    # footer: tag right, association name left, blue rule
    ftag = T.font("Tajawal-Regular.ttf", 143)
    tmp = Image.new("L", (CW, 800))
    ImageDraw.Draw(tmp).text((200, 500), TAG, font=ftag, fill=255, direction="rtl", language="ar", anchor="ls")
    desc = tmp.getbbox()[3] - 500
    T.draw_line(c, TAG, ftag, right=3195, baseline=5420 - desc, fill=GOLD)
    d.rectangle((3242, 5283, 3253, 5420), fill=GOLD)
    fa = T.font("Tajawal-Bold.ttf", 100)
    T.draw_line(c, "جمعية صناع الأمل", fa, right=180 + R.text_w("جمعية صناع الأمل", fa), baseline=5400, fill=GOLD)
    d.rectangle((180, 5640, 3195, 5649), fill=BLUE + (255,))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    c = c.convert("RGB")
    c.save(OUT, optimize=True)
    c.resize((1125, 2000), Image.LANCZOS).save(OUT.replace(".png", "_1125x2000.jpg"), quality=93)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
