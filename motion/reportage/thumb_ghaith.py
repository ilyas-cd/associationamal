"""Reportage Instagram thumbnail, Ghaith look + a special touch.

python3 motion/reportage/thumb_ghaith.py SRC_FRAME OUT
- 3375x6000 template geometry (mark, thin line, bold title, tag).
- Ghaith focus: everything around the man dark, desaturated and soft; the man bright and clear.
- Special: the street light keeps a warm gold glow; the title is gold with the blue line under it.
"""
import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "motion"))
SRC, OUT = sys.argv[1], sys.argv[2]
sys.argv = sys.argv[:1]
import thumbnail as T  # noqa: E402
from segment import person_mask  # noqa: E402

CW, CH = T.CW, T.CH
X0, X1 = 300, 1160
Y_TOP = 1762
BLUE = (30, 132, 196)
LINE1, LINE2, TAG = "من الحلم…", "إلى بداية جديدة", "ريبورتاج"


def smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def background():
    bgr = cv2.imread(SRC)
    sky = bgr[:560].copy()
    for _ in range(3):
        sky = cv2.bilateralFilter(sky, 15, 12, 9)
    bgr[:560] = sky
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    pm = person_mask(rgb)
    n, lab, st, _ = cv2.connectedComponentsWithStats((pm > 0.5).astype(np.uint8))
    keep = (lab == 1 + np.argmax(st[1:, cv2.CC_STAT_AREA])).astype(np.uint8)
    keep = cv2.morphologyEx(keep, cv2.MORPH_OPEN, np.ones((9, 9), np.uint8))
    pm = (cv2.GaussianBlur(cv2.erode(keep, np.ones((3, 3), np.uint8)).astype(np.float32), (0, 0), 1.2))[:, X0:X1]
    bgr = cv2.fastNlMeansDenoisingColored(bgr, None, 3, 6, 7, 21)[:, X0:X1]
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    # the man is dark: drop bright sand / rocks / sky that leaked into the mask
    L = cv2.GaussianBlur(rgb.mean(2).astype(np.float32) / 255, (0, 0), 1.5)
    pm = pm * np.clip((0.12 - L) / 0.05, 0, 1)
    pm = cv2.GaussianBlur(cv2.morphologyEx((pm > 0.5).astype(np.uint8), cv2.MORPH_OPEN,
                                           np.ones((5, 5), np.uint8)).astype(np.float32), (0, 0), 1.0)
    ph = int(round(rgb.shape[0] * CW / rgb.shape[1]))
    big = cv2.resize(rgb, (CW, ph), interpolation=cv2.INTER_LANCZOS4).astype(np.float32) / 255
    bm = cv2.resize(pm, (CW, ph), interpolation=cv2.INTER_LINEAR)
    h = CH - Y_TOP
    big, bm = big[:h], bm[:h]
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

    # Ghaith background: darker, less colour, a little softer
    gray = lum
    bg = (a * 0.35 + gray * 0.65) * 0.34
    bg = bg * np.array([0.92, 0.97, 1.06])
    bg = cv2.GaussianBlur(bg.astype(np.float32), (0, 0), 7)
    vig = 1 - 0.5 * np.clip(np.sqrt(((xx - CW * 0.62) / (CW * 0.8)) ** 2 + ((yy - CH * 0.66) / (CH * 0.6)) ** 2), 0, 1)
    bg *= vig[..., None]
    # special: the street light keeps its light, with a warm gold glow
    lamp = smooth((lum[..., 0] - 0.62) / 0.25) * (xx < CW * 0.4) * (yy < 3200)
    gold = np.array([1.0, 0.74, 0.28], np.float32)
    bg = bg * (1 - lamp[..., None]) + np.clip(a * 1.05, 0, 1) * lamp[..., None]
    bg += 0.9 * cv2.GaussianBlur(lamp, (0, 0), 70)[..., None] * gold
    bg += 0.55 * cv2.GaussianBlur(lamp, (0, 0), 240)[..., None] * gold
    # faint warm sparkle of the city lights on the water
    hi = smooth((lum[..., 0] - 0.55) / 0.3) * (yy > 3200)
    bg += 0.35 * cv2.GaussianBlur(hi, (0, 0), 6)[..., None] * gold
    # subject: bright and clear
    subj = np.clip(a, 0, 1) ** 0.85 * 1.25 + 0.01
    subj = subj * np.array([1.0, 1.0, 1.03])
    Ms = cv2.GaussianBlur(M, (0, 0), 5)[..., None]
    halo = cv2.GaussianBlur(M, (0, 0), 110)[..., None]
    bg = bg * (1 + 0.45 * halo)
    out = subj * Ms + bg * (1 - Ms)
    rim = np.clip(M - cv2.erode(M, np.ones((13, 13), np.uint8)), 0, 1)
    rimx = smooth((CW * 0.62 - xx) / 500)  # light comes from the street light side
    out += cv2.GaussianBlur(rim * (0.4 + 0.6 * rimx), (0, 0), 3)[..., None] * gold * 0.07
    out = np.clip(out, 0, 1) * 255 + np.random.default_rng(3).normal(0, 2.6, (CH, CW, 1))
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).convert("RGBA")


def gold_line(canvas, text, f, cx, baseline, top=(252, 208, 100), bot=(204, 140, 20)):
    lay = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    box = T.draw_line(lay, text, f, cx=cx, baseline=baseline)
    al = lay.split()[3]
    sh = Image.new("RGBA", canvas.size, (4, 10, 22, 0))
    sh.putalpha(al.filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.GaussianBlur(24)).point(lambda v: int(v * 0.5)))
    canvas.alpha_composite(sh)
    y0, y1 = int(box[1]), int(box[3])
    t = np.clip((np.arange(CH) - y0) / max(1, y1 - y0), 0, 1)[:, None]
    col = (np.array(top) * (1 - t) + np.array(bot) * t).astype(np.uint8)
    g = Image.fromarray(np.repeat(col[:, None, :], CW, 1)).convert("RGBA")
    g.putalpha(al)
    canvas.alpha_composite(g)
    return box


def main():
    c = background()
    mark = T.extract_mark().resize((541 - 212 + 1, 1339 - 902 + 1), Image.LANCZOS)
    al = np.clip((np.asarray(mark.split()[3], np.float32) / 255 - 0.2) / 0.6, 0, 1)
    mark.putalpha(Image.fromarray((al * 255).astype(np.uint8)))
    c.alpha_composite(mark, (212, 902))
    T.soft_shadow_line(c, LINE1, T.font("Tajawal-Regular.ttf", 300), cx=CW / 2, baseline=1938)
    b2 = gold_line(c, LINE2, T.font("Tajawal-Bold.ttf", 300), CW / 2, 2355)
    ly = int(b2[3]) + 55
    ImageDraw.Draw(c).rounded_rectangle((int(b2[0]) + 30, ly, int(b2[2]) - 30, ly + 26), radius=13,
                                        fill=BLUE + (255,))
    ft = T.font("Tajawal-Regular.ttf", 143)
    tmp = Image.new("L", (CW, 800))
    ImageDraw.Draw(tmp).text((200, 500), TAG, font=ft, fill=255, direction="rtl", language="ar", anchor="ls")
    desc = tmp.getbbox()[3] - 500
    T.soft_shadow_line(c, TAG, ft, opacity=0.6, blur=12, right=3195, baseline=5420 - desc)
    ImageDraw.Draw(c).rectangle((3242, 5283, 3253, 5420), fill=(226, 170, 40, 255))
    c = c.convert("RGB")
    c.save(OUT, optimize=True)
    c.resize((1125, 2000), Image.LANCZOS).save(OUT.replace(".png", "_1125x2000.jpg"), quality=93)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
