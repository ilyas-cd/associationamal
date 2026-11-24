"""Story poster «ينقصنا أنت» — white Ghaith style, gold + blue, the four logo figures and an empty fifth place."""
import math
import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.argv = sys.argv[:1]
sys.path.insert(0, HERE)
import ramadan_white as R  # noqa: E402
import thumbnail as T  # noqa: E402
from white_post import gold_mark  # noqa: E402

CW, CH = 3375, 6000
BLUE, BLUE_D, GOLD, GRAY = R.BLUE, R.BLUE_D, R.BLACK, R.GRAY
OUT = os.path.join(os.path.dirname(HERE), "thumbnail", "story_join_us.png")


def figures():
    """Four watercolor logo figures + a dashed empty fifth one. Returns RGBA layer (CW x 2300)."""
    w, h = CW, 2300
    canvas = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    line = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sc = 6.0
    shades = {"orange": (70, 160, 215), "green": (30, 132, 196), "red": (40, 110, 170), "blue": (110, 180, 225)}
    ox, oy = 360, h - 235 * sc - 260
    for k, col in shades.items():
        fig = Image.open(os.path.join(HERE, "parts", f"fig_{k}.png")).split()[3]
        fig = fig.resize((int(434 * sc), int(235 * sc)), Image.LANCZOS).filter(ImageFilter.GaussianBlur(2))
        m = Image.new("L", (w, h), 0)
        m.paste(fig, (int(ox), int(oy)))
        m = m.point(lambda v: 255 if v > 110 else 0)
        canvas.alpha_composite(R.watercolor(m, col, 0.7, len(k) * 13))
        edge = Image.fromarray(cv2.subtract(np.asarray(m.filter(ImageFilter.MaxFilter(7))), np.asarray(m)))
        e = Image.new("RGBA", (w, h), BLUE_D + (0,))
        e.putalpha(edge.filter(ImageFilter.GaussianBlur(1.2)).point(lambda v: int(v * 0.7)))
        line.alpha_composite(e)
    # the empty fifth place: the green figure (most "person"-like), mirrored, as a dashed gold outline
    fig = Image.open(os.path.join(HERE, "parts", "fig_red.png")).split()[3]
    bb = fig.getbbox()
    fig = fig.crop(bb).transpose(Image.FLIP_LEFT_RIGHT)
    s5 = sc * 1.0
    fig = fig.resize((int(fig.width * s5), int(fig.height * s5)), Image.LANCZOS)
    fx = int(ox + 302 * sc + 60)
    fy = int(oy + 30)
    m = np.zeros((h, w), np.uint8)
    m[fy:fy + fig.height, fx:fx + fig.width] = (np.asarray(fig) > 110).astype(np.uint8) * 255
    cnts, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    d = ImageDraw.Draw(line)
    for c in cnts:
        pts = c[:, 0, :]
        L, step = len(pts), 38
        for i in range(0, L, step * 2):
            seg = [tuple(map(int, p)) for p in pts[i:min(L, i + step)]]
            if len(seg) > 1:
                d.line(seg, fill=GOLD[:3] + (255,), width=14, joint="curve")
    # soft gold glow inside the empty place
    glow = Image.new("RGBA", (w, h), (226, 170, 40, 0))
    glow.putalpha(Image.fromarray(m).filter(ImageFilter.GaussianBlur(40)).point(lambda v: int(v * 0.18)))
    canvas.alpha_composite(glow)
    canvas.alpha_composite(line)
    # «أنت» label under the empty figure + small hearts
    cx5 = fx + fig.width / 2
    R.gold_line(canvas, "أنت", T.font("Tajawal-ExtraBold.ttf", 200), cx=cx5, baseline=fy + fig.height + 230)
    for hx, hy, hs in [(fx + fig.width + 40, fy + 60, 30), (fx - 30, fy - 40, 22)]:
        hm = Image.new("L", (w, h), 0)
        R_heart(ImageDraw.Draw(hm), hx, hy, hs)
        canvas.alpha_composite(R.watercolor(hm, (226, 170, 40), 0.8, hx))
    return canvas


def R_heart(d, hx, hy, hs):
    d.ellipse((hx - hs * 1.9, hy - hs * 1.2, hx - hs * 0.1, hy + hs * 0.5), fill=255)
    d.ellipse((hx - hs * 0.1, hy - hs * 1.2, hx + hs * 1.7, hy + hs * 0.5), fill=255)
    d.polygon([(hx - hs * 1.85, hy), (hx + hs * 1.65, hy), (hx - hs * 0.1, hy + hs * 1.8)], fill=255)


def main():
    c = Image.new("RGBA", (CW, CH), (255, 255, 255, 255))
    c.alpha_composite(Image.fromarray(np.dstack([np.full((CH, CW), v, np.uint8) for v in (246, 249, 252)] +
                                                [(R.noise(CH, CW, 400, 1) * 18).astype(np.uint8)])))
    gold_mark(c)
    R.gold_line(c, "نحـــن أربعـــة", T.font("Tajawal-Regular.ttf", 300), cx=CW / 2, baseline=1938)
    f2 = T.font("Tajawal-Bold.ttf", 300)
    t2 = "وينقصنا أنت"
    probe = Image.new("RGBA", c.size)
    x0, _, x1, _ = T.draw_line(probe, t2, f2, cx=CW / 2, baseline=2355)
    c.alpha_composite(T.brush_bar(int(x1 - x0) + 105, int(0.13 * 300)), (int(x0 - 50), int(2355 + 0.10 * 300) - 20))
    R.gold_line(c, t2, f2, outline=9, cx=CW / 2, baseline=2355)
    T.draw_line(c, "We are four… we're missing you", T.font("Tajawal-Regular.ttf", 105), cx=CW / 2, baseline=2640,
                fill=GRAY)
    ill = figures()
    c.alpha_composite(ill, (0, 2850))
    # message + call to action
    T.draw_line(c, "مكانك محفوظ في جمعية صناع الأمل", T.font("Tajawal-Bold.ttf", 120), cx=CW / 2, baseline=5290,
                fill=(55, 65, 81, 255))
    btn = R  # pill button
    ft = T.font("Tajawal-ExtraBold.ttf", 130)
    label = "انخرط الآن"
    tw = R.text_w(label, ft)
    bw, bh = tw + 330, 260
    bx0, by0 = (CW - bw) / 2, 5420
    pill = Image.new("RGBA", (int(bw), bh), (0, 0, 0, 0))
    g = T.gradient(int(bw), bh, (226, 170, 40), (176, 128, 10), 0) if hasattr(T, "gradient") else None
    d = ImageDraw.Draw(c)
    sh = Image.new("RGBA", c.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((bx0, by0 + 24, bx0 + bw, by0 + bh + 24), bh // 2, fill=(176, 128, 10, 90))
    c.alpha_composite(sh.filter(ImageFilter.GaussianBlur(28)))
    d.rounded_rectangle((bx0, by0, bx0 + bw, by0 + bh), bh // 2, fill=(212, 154, 26, 255))
    T.draw_line(c, label, ft, cx=CW / 2 + 70, baseline=int(by0 + bh / 2 + 48), fill=(255, 255, 255, 255))
    # arrow (pointing left = forward in RTL)
    ax, ay = bx0 + 120, by0 + bh / 2
    d.line([(ax + 70, ay), (ax, ay)], fill=(255, 255, 255, 255), width=18)
    d.line([(ax + 30, ay - 36), (ax, ay), (ax + 30, ay + 36)], fill=(255, 255, 255, 255), width=18, joint="curve")
    T.draw_line(c, "الرابط في البايو", T.font("Tajawal-Regular.ttf", 92), cx=CW / 2, baseline=5830, fill=GRAY)
    d.rectangle((180, 5905, 3195, 5914), fill=BLUE + (255,))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    c = c.convert("RGB")
    c.save(OUT, optimize=True)
    c.resize((1080, 1920), Image.LANCZOS).save(OUT.replace(".png", "_1080x1920.jpg"), quality=93)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
