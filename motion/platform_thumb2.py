"""Platform thumbnails v2: source pixels kept 1:1 (no upscaling), pill removed so the phone is whole,
the 1-2-3 connecting line kept but thin and light, our template text on top.

python3 motion/platform_thumb2.py SRC OUT_BASE LINE1 LINE2 TAG NUM YR YC YL ARROWS
  YR/YC/YL = line height at right edge / centre / left edge (900x1600 px); ARROWS = "L", "R", "LR"
Writes OUT_BASE_900x1600.png (pixel-exact) and OUT_BASE_1080x1920.png.
"""
import math
import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
args = sys.argv[1:]
sys.argv = sys.argv[:1]
sys.path.insert(0, HERE)
import thumbnail as T  # noqa: E402

SRC, OUTB, L1, L2, TAG, NUM = args[:6]
YR, YC, YL = [float(v) for v in args[6:9]]
ARROWS = args[9] if len(args) > 9 else ""
BW, BH = 900, 1600
CW, CH = T.CW, T.CH  # 3375x6000 text layer
F = CW / BW
GOLD = (248, 182, 36)
TOP_CUT = 768  # everything above this row in the source (header, number, big titles) is replaced


def clean_profile(src):
    lum = src.mean(2)
    prof = np.array([np.median(src[y][lum[y] <= np.percentile(lum[y], 50)], 0) for y in range(BH)], np.float32)
    prof[1180:1430] = np.linspace(prof[1170], prof[1440], 250)  # skip the yellow pill rows
    prof = cv2.GaussianBlur(prof[:, None, :], (0, 0), 50)[:, 0, :]
    return np.repeat(prof[:, None, :], BW, 1)


def build_base():
    src = np.array(Image.open(SRC).convert("RGB")).astype(np.float32)
    assert src.shape[:2] == (BH, BW), src.shape
    bg = clean_profile(src)
    yy, xx = np.mgrid[0:BH, 0:BW].astype(np.float32)
    rng = np.random.default_rng(int(NUM))
    stars = np.zeros((BH, BW), np.float32)
    for _ in range(90):
        cv2.circle(stars, (int(rng.integers(0, BW)), int(rng.integers(0, BH))), int(rng.integers(1, 3)), float(rng.uniform(.3, .8)), -1)
    bg += cv2.GaussianBlur(stars, (0, 0), 0.7)[..., None] * np.array([220, 205, 150], np.float32)
    out = src.copy()
    # 1) top: clean background instead of header / number / titles
    k = np.clip((yy - TOP_CUT + 30) / 30, 0, 1)[..., None]
    out = out * k + bg * (1 - k)
    # 2) the yellow pill (and its glow) over the phone
    hsv = cv2.cvtColor(src.astype(np.uint8), cv2.COLOR_RGB2HSV)
    yel = ((hsv[..., 0] > 12) & (hsv[..., 0] < 35) & (hsv[..., 1] > 110) & (hsv[..., 2] > 150)).astype(np.uint8)
    yel[:1240] = 0
    yel[1420:] = 0
    n, lab, st, _ = cv2.connectedComponentsWithStats(yel)
    kk = 1 + np.argmax(st[1:, cv2.CC_STAT_AREA])
    x0, y0, w, h = st[kk, :4]
    pill = np.zeros((BH, BW), np.uint8)
    cv2.rectangle(pill, (int(x0) - 8, int(y0) - 8), (int(x0 + w) + 8, int(y0 + h) + 8), 1, -1)
    glow = cv2.dilate(pill, np.ones((41, 41), np.uint8)) & (hsv[..., 1] > 60) & (hsv[..., 0] > 10) & (hsv[..., 0] < 38)
    mask = (pill | glow).astype(bool)
    # phone columns = bright screen right under the pill
    ys0, ys1 = int(y0 + h) + 10, int(y0 + h) + 40
    colb = src[ys0:ys1].mean((0, 2))
    scr = np.nonzero(colb > 170)[0]
    px0, px1 = (scr.min() - 16, scr.max() + 16) if scr.size else (0, -1)
    rows = np.nonzero(mask.any(1))[0]
    strip = src[int(y0) - 60:int(y0) - 20, max(0, px0 + 30):max(1, px1 - 30)].reshape(-1, 3)  # screen above the pill (no yellow glow)
    screen = np.median(strip[strip.mean(1) > 200], 0) if (strip.mean(1) > 200).any() else np.array([245, 246, 246], np.float32)
    ra, rb = rows.min() - 1, rows.max() + 1
    for x in range(BW):
        col = mask[:, x]
        if not col.any():
            continue
        if px0 <= x <= px1:  # inside the phone
            top, bot = out[ra, x], out[rb, x]
            if top.mean() > 150 and bot.mean() > 150:  # screen: plain screen colour
                out[col, x] = screen
            else:  # bezel / edge: continue it vertically
                for y in np.nonzero(col)[0]:
                    t = (y - ra) / (rb - ra)
                    out[y, x] = top * (1 - t) + bot * t
        else:
            out[col, x] = bg[col, x]
    # outside the phone: wider soft replacement so no glow/rectangle edge remains
    wide = cv2.dilate(pill, np.ones((71, 71), np.uint8)).astype(np.float32)
    wide[:, max(0, px0):px1 + 1] = 0
    wide = cv2.GaussianBlur(wide, (0, 0), 12)[..., None]
    out = bg * wide + out * (1 - wide)
    mfill = cv2.GaussianBlur(mask.astype(np.float32), (0, 0), 1.5)[..., None]
    smooth = cv2.GaussianBlur(out, (0, 0), 0.8)
    out = smooth * mfill + out * (1 - mfill)
    return np.clip(out, 0, 255)


def text_layer():
    c = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    # thin connecting line + small number circle + edge arrows
    ln = Image.new("L", (CW, CH), 0)
    d = ImageDraw.Draw(ln)
    cx = CW / 2
    pts = []
    for x in np.linspace(CW + 20, -20, 400):
        if x >= cx:
            t = (x - cx) / (CW - cx)
            y = YC + (YR - YC) * (3 * t * t - 2 * t * t * t)
        else:
            t = (cx - x) / cx
            y = YC + (YL - YC) * (3 * t * t - 2 * t * t * t)
        pts.append((x, y * F))
    d.line(pts, fill=255, width=9, joint="curve")
    glow = Image.new("RGBA", (CW, CH), GOLD + (0,))
    glow.putalpha(ln.filter(ImageFilter.GaussianBlur(14)).point(lambda v: int(v * 0.35)))
    c.alpha_composite(glow)
    line = Image.new("RGBA", (CW, CH), GOLD + (0,))
    line.putalpha(ln.point(lambda v: int(v * 0.6)))
    c.alpha_composite(line)
    r = 92
    cyy = YC * F
    cg = Image.new("L", (CW, CH), 0)
    ImageDraw.Draw(cg).ellipse((cx - r * 1.6, cyy - r * 1.6, cx + r * 1.6, cyy + r * 1.6), fill=255)
    halo = Image.new("RGBA", (CW, CH), GOLD + (0,))
    halo.putalpha(cg.filter(ImageFilter.GaussianBlur(40)).point(lambda v: int(v * 0.35)))
    c.alpha_composite(halo)
    dd = ImageDraw.Draw(c)
    dd.ellipse((cx - r, cyy - r, cx + r, cyy + r), fill=GOLD + (255,))
    T.draw_line(c, NUM, T.font("Tajawal-ExtraBold.ttf", 150), cx=cx, baseline=int(cyy + 52), fill=(28, 30, 22, 255))
    for side in ARROWS:
        ax = 0 if side == "L" else CW
        ay = (YL if side == "L" else YR) * F
        ar = 62
        dd.ellipse((ax - ar, ay - ar, ax + ar, ay + ar), fill=(14, 30, 28, 255), outline=GOLD + (230,), width=8)
        hx = ax + (26 if side == "L" else -26)
        dd.line([(hx + 14, ay), (hx - 18, ay)], fill=GOLD + (255,), width=8)
        dd.line([(hx - 2, ay - 16), (hx - 18, ay), (hx - 2, ay + 16)], fill=GOLD + (255,), width=8, joint="curve")
    # mark
    mark = T.extract_mark().resize((541 - 212 + 1, 1339 - 902 + 1), Image.LANCZOS)
    a = np.asarray(mark.split()[3], np.float32) / 255
    mark.putalpha(Image.fromarray((np.clip((a - .2) / .6, 0, 1) * 255).astype(np.uint8)))
    c.alpha_composite(mark, (212, 902))
    # titles (template sizes/positions)
    size2 = 300
    while size2 > 225 and T.draw_line(Image.new("RGBA", (10, 10)), L2, T.font("Tajawal-Bold.ttf", size2), cx=5, baseline=5)[2] - \
            T.draw_line(Image.new("RGBA", (10, 10)), L2, T.font("Tajawal-Bold.ttf", size2), cx=5, baseline=5)[0] > 2700:
        size2 -= 5
    f2 = T.font("Tajawal-Bold.ttf", size2)
    x0, _, x1, _ = T.draw_line(Image.new("RGBA", (CW, CH)), L2, f2, cx=CW / 2, baseline=2355)
    bt, bb = int(2355 - 0.27 * size2), int(2355 + 0.09 * size2)
    c.alpha_composite(T.brush_bar(int(x1 - x0) + 105, bb - bt), (int(x0 - 50), bt - 20))
    T.soft_shadow_line(c, L2, f2, opacity=0.3, cx=CW / 2, baseline=2355)
    T.soft_shadow_line(c, L1, T.font("Tajawal-Regular.ttf", 300), cx=CW / 2, baseline=1938)
    ft = T.font("Tajawal-Regular.ttf", 143)
    tmp = Image.new("L", (CW, 800))
    ImageDraw.Draw(tmp).text((200, 500), TAG, font=ft, fill=255, direction="rtl", language="ar", anchor="ls")
    desc = tmp.getbbox()[3] - 500
    T.soft_shadow_line(c, TAG, ft, opacity=0.7, blur=12, right=3195, baseline=5420 - desc)
    ImageDraw.Draw(c).rectangle((3242, 5283, 3253, 5420), fill=(255, 255, 255, 255))
    return c


def compose(base, layer, w, h):
    b = Image.fromarray(base.astype(np.uint8)).convert("RGBA")
    if (w, h) != (BW, BH):
        b = b.resize((w, h), Image.LANCZOS)
    l = layer.convert("RGBa").resize((w, h), Image.LANCZOS).convert("RGBA")
    b.alpha_composite(l)
    return b.convert("RGB")


def main():
    base = build_base()
    layer = text_layer()
    os.makedirs(os.path.dirname(OUTB), exist_ok=True)
    compose(base, layer, 900, 1600).save(OUTB + "_900x1600.png")
    compose(base, layer, 1080, 1920).save(OUTB + "_1080x1920.png")
    print("wrote", OUTB)


if __name__ == "__main__":
    main()
