"""Instagram 3-post panorama v2 (each 1080x1440).
Right : white  — watercolor hourglass «ساعة واحدة تصنع فرقًا»
Middle: dark studio chair «هذا الكرسي ينتظرك», the dark fades to white on both sides
Left  : white  — member e-card with QR «بطاقتك تنتظرك»
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.argv = sys.argv[:1]
sys.path.insert(0, HERE)
import triptych as P  # noqa: E402
import ramadan_white as R  # noqa: E402
import thumbnail as T  # noqa: E402

PW, PH, W, H, FLOOR, GOLD = P.PW, P.PH, P.W, P.H, P.FLOOR, P.GOLD
BLUE, BLUE_D, GOLD_T, GRAY = R.BLUE, R.BLUE_D, R.BLACK, R.GRAY
OUTD = os.path.join(ROOT, "thumbnail", "triptych")


def background():
    """One bright studio across the three posts: paper wall, a very light continuous floor, soft halo on the chair."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    paper = np.dstack([np.full((H, W), v, np.float32) for v in (246, 249, 252)])
    paper -= (R.noise(H, W, 400, 1) * 6)[..., None]
    # continuous floor: slightly cooler/darker below the horizon, softly blended
    f = np.clip((yy - FLOOR + 40) / 80, 0, 1) * (0.55 + 0.45 * np.clip((yy - FLOOR) / 500, 0, 1))
    paper -= (f * 14)[..., None] * np.array([1.0, 0.85, 0.6], np.float32)
    # thin horizon line across all three
    hz = np.exp(-((yy - FLOOR) / 4) ** 2) * 10
    paper -= hz[..., None]
    # very soft cool halo behind the chair only
    d = np.sqrt(((xx - 1.5 * PW) / 900) ** 2 + ((yy - 1700) / 1100) ** 2)
    halo = np.clip(1 - d, 0, 1) ** 2
    paper -= (halo * 16)[..., None] * np.array([1.0, 0.75, 0.45], np.float32)
    return Image.fromarray(np.clip(paper, 0, 255).astype(np.uint8)).convert("RGBA"), None


def hourglass(c, cx, cy=1700):
    w, h = 1200, 1500
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    line = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(line)
    ink = BLUE_D + (200,)
    mx, top, bot, cap = w / 2, 170, h - 170, 90
    neck, bw = 34, 380

    def bulb(y0, y1, upper):
        pts = []
        for t in np.linspace(0, 1, 60):
            y = y0 + (y1 - y0) * t
            k = t if upper else 1 - t
            half = neck + (bw - neck) * (1 - k ** 2.2) ** 0.8
            pts.append((mx + half, y))
        return pts

    up = bulb(top + cap, h / 2, True)
    lo = bulb(h / 2, bot - cap, False)
    right = up + lo
    left = [(2 * mx - x, y) for x, y in right]
    glass = right + left[::-1]
    gm = Image.new("L", (w, h), 0)
    ImageDraw.Draw(gm).polygon(glass, fill=255)
    layer.alpha_composite(R.watercolor(gm, (150, 200, 235), 0.32, 3))
    # sand: small pile left on top, a larger mound at the bottom, thin falling stream
    sm = Image.new("L", (w, h), 0)
    sd = ImageDraw.Draw(sm)
    ty = top + cap + 330
    sd.polygon([(x, max(y, ty)) for x, y in up if y >= ty - 2] + [(mx - neck, h / 2 - 10), (mx + neck, h / 2 - 10)], fill=255)
    tpts = [p for p in up if p[1] >= ty]
    sd.polygon([(mx, ty - 40)] + [(mx + (x - mx) * 0.95, y) for x, y in tpts] +
               [(mx - (x - mx) * 0.95, y) for x, y in tpts[::-1]], fill=255)
    by = bot - cap
    sd.polygon([(mx - bw + 30, by - 5), (mx + bw - 30, by - 5), (mx + 120, by - 300), (mx, by - 360), (mx - 120, by - 300)], fill=255)
    sd.line([(mx, h / 2), (mx, by - 350)], fill=255, width=10)
    sm = Image.fromarray(np.minimum(np.asarray(sm), np.asarray(gm)))
    layer.alpha_composite(R.watercolor(sm, GOLD, 0.85, 9))
    # wooden caps + posts in blue watercolor
    cm = Image.new("L", (w, h), 0)
    cd = ImageDraw.Draw(cm)
    cd.rounded_rectangle((mx - bw - 90, top, mx + bw + 90, top + cap), 30, fill=255)
    cd.rounded_rectangle((mx - bw - 90, bot - cap, mx + bw + 90, bot), 30, fill=255)
    for sx in (mx - bw - 55, mx + bw + 55):
        cd.rounded_rectangle((sx - 18, top + cap, sx + 18, bot - cap), 14, fill=255)
    layer.alpha_composite(R.watercolor(cm, BLUE, 0.7, 5))
    R.sketch(d, glass, ink, 6, 1.6, 2)
    d.rounded_rectangle((mx - bw - 90, top, mx + bw + 90, top + cap), 30, outline=ink, width=5)
    d.rounded_rectangle((mx - bw - 90, bot - cap, mx + bw + 90, bot), 30, outline=ink, width=5)
    layer.alpha_composite(line.filter(ImageFilter.GaussianBlur(0.8)))
    c.alpha_composite(layer, (int(cx - w / 2), int(cy - h / 2)))


def gold_mark_at(c, x, y, scale, color):
    mk = T.extract_mark()
    mk = mk.resize((int(mk.width * scale), int(mk.height * scale)), Image.LANCZOS)
    a = np.asarray(mk.split()[3], np.float32) / 255
    a = np.clip((a - 0.25) / 0.55, 0, 1)
    g = Image.new("RGBA", mk.size, color + (0,))
    g.putalpha(Image.fromarray((a * 255).astype(np.uint8)))
    c.alpha_composite(g, (x, y))


def panel_titles(c, idx, l1, l2, white):
    px = PW * (2 - idx)
    panel = Image.new("RGBA", (PW, PH), (0, 0, 0, 0))
    size2 = 200
    while size2 > 140 and P._w(l2, T.font("Tajawal-Bold.ttf", size2)) > PW - 380:
        size2 -= 5
    f2 = T.font("Tajawal-Bold.ttf", size2)
    x0, _, x1, _ = T.draw_line(Image.new("RGBA", (PW, PH)), l2, f2, cx=PW / 2, baseline=780)
    if white:  # dark centre post: our photo template (white text, blue bar behind)
        bt, bb = int(780 - 0.27 * size2), int(780 + 0.09 * size2)
        panel.alpha_composite(T.brush_bar(int(x1 - x0) + 70, bb - bt), (int(x0 - 35), bt - 20))
        T.soft_shadow_line(panel, l2, f2, opacity=0.3, cx=PW / 2, baseline=780)
        T.soft_shadow_line(panel, l1, T.font("Tajawal-Regular.ttf", 190), cx=PW / 2, baseline=560)
        gold_mark_at(panel, 150, 150, 0.62, (255, 255, 255))
    else:  # white posts: gold text, blue line UNDER the title (approved rule)
        bt, bb = int(780 + 0.10 * size2), int(780 + 0.23 * size2)
        panel.alpha_composite(T.brush_bar(int(x1 - x0) + 70, bb - bt), (int(x0 - 35), bt - 20))
        R.gold_line(panel, l2, f2, outline=7, cx=PW / 2, baseline=780)
        R.gold_line(panel, l1, T.font("Tajawal-Regular.ttf", 190), cx=PW / 2, baseline=560)
        gold_mark_at(panel, 150, 150, 0.62, GOLD_T[:3])
    c.alpha_composite(panel, (px, 0))


def bottom(c, idx, text, white):
    px = PW * (2 - idx)
    f = T.font("Tajawal-Regular.ttf", 92)
    if white:
        T.soft_shadow_line(c, text, f, cx=px + PW / 2, baseline=2760, opacity=0.4)
    else:
        T.draw_line(c, text, f, cx=px + PW / 2, baseline=2760, fill=(75, 85, 99, 255))


def main():
    c, a = background()
    # right: hourglass + its three lines
    rx = 2.5 * PW
    hourglass(c, rx, 1650)
    lines = ["ساعة من وقتك = ابتسامة طفل", "ساعة من وقتك = دواء لمريض", "ساعة من وقتك = دفء لعائلة"]
    for k, t in enumerate(lines):
        T.draw_line(c, t, T.font("Tajawal-Bold.ttf" if k == 0 else "Tajawal-Regular.ttf", 86), cx=rx, baseline=2470 + k * 0,
                    fill=(0, 0, 0, 0))  # placeholder (keeps layout calc simple)
    T.draw_line(c, "ابتسامة طفل • دواء لمريض • دفء لعائلة", T.font("Tajawal-Bold.ttf", 80), cx=rx, baseline=2520,
                fill=BLUE_D + (255,))
    # middle: chair in the dark studio
    P.chair(c, 1.5 * PW)
    # left: card on white (soft blue shadow only)
    P.card(c, 0.5 * PW + 110)
    # gold path across all three
    P.gold_path(c)
    panel_titles(c, 0, "ساعـــة واحدة", "تصنع الفرق", False)
    panel_titles(c, 1, "مقعـــد محجـــوز", "هذا الكرسي ينتظرك", False)
    panel_titles(c, 2, "العهـــد الجديـــد", "بطاقتك تنتظرك", False)
    bottom(c, 0, "ساعة من وقتك قد تغيّر حياة", False)
    bottom(c, 1, "مكانك بيننا… ينتظر أن تجلس عليه", False)
    bottom(c, 2, "بطاقة المنخرط الإلكترونية برمز QR", False)
    full = c.convert("RGB")
    S = P.S
    full.resize((W // S, H // S), Image.LANCZOS).save(os.path.join(OUTD, "panorama_v3_3240x1440.jpg"), quality=93)
    names = {0: "1_right_hourglass", 1: "2_middle_chair", 2: "3_left_card"}
    for i in range(3):
        px = PW * (2 - i)
        full.crop((px, 0, px + PW, PH)).resize((1080, 1440), Image.LANCZOS).save(
            os.path.join(OUTD, f"v3_{names[i]}_1080x1440.jpg"), quality=95)
    print("ok")


if __name__ == "__main__":
    main()
