"""Special YouTube thumbnail (16:9) for the reportage «من الحلم… إلى بداية جديدة».

Photo: the man looking at the sea and the city lights at night (IMG_4356).
Style: full-bleed dark cinematic photo, subject lit, gold title with the blue line under it.
"""
import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "motion"))
import thumbnail as T  # noqa: E402
from segment import person_mask  # noqa: E402

W, H = 3840, 2160
BLUE = (30, 132, 196)
SRC = sys.argv[1]
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, "thumbnail", "reportage", "thumbnail_reportage.png")
T.CW = W  # draw_line probes use the canvas width


def smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def photo():
    bgr = cv2.imread(SRC)
    # remove the lamp pole on the left
    m = np.zeros(bgr.shape[:2], np.uint8)
    m[:, 292:428] = 255
    bgr = cv2.inpaint(bgr, m, 9, cv2.INPAINT_TELEA)
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    pm = person_mask(rgb)
    x0, y0, cw = 440, 100, 1480  # crop: man on the left third, room for the title on the right
    ch = cw * 9 // 16
    bgr, rgb, pm = bgr[y0:y0 + ch, x0:x0 + cw], rgb[y0:y0 + ch, x0:x0 + cw], pm[y0:y0 + ch, x0:x0 + cw]
    bgr = cv2.fastNlMeansDenoisingColored(bgr, None, 3, 6, 7, 21)
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    rgb = cv2.resize(rgb, (W, H), interpolation=cv2.INTER_LANCZOS4)
    pm = cv2.resize(pm, (W, H), interpolation=cv2.INTER_LINEAR)
    a = rgb.astype(np.float32) / 255
    lum = a.mean(2, keepdims=True)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    # night grade: cool deep shadows, warm city lights
    a = a ** 1.18
    warm = smooth((lum - 0.42) / 0.4)
    a = a * (1 - warm) + (a * np.array([1.18, 1.02, 0.78])) * warm
    a = a * np.array([0.86, 0.95, 1.10]) * (1 - warm) + a * warm
    # darken the sky from the top
    sky = smooth((1150 - yy) / 1150)[..., None]
    a *= 1 - 0.38 * sky
    # glow on the bright lights
    hi = np.clip(lum - 0.62, 0, 1) * 2.2
    glow = cv2.GaussianBlur((hi * np.array([1.0, 0.78, 0.42])).astype(np.float32), (0, 0), 28)
    a += 0.55 * glow
    # dark panel on the left for the title
    panel = smooth((xx - 1700) / 1700)[..., None]
    a *= 1 - 0.66 * panel
    # extra soft shade right behind the title block
    e = ((xx - 2860) / 1250) ** 2 + ((yy - 1150) / 700) ** 2
    a *= (1 - 0.55 * smooth(1.2 - e))[..., None]
    # vignette
    d = np.sqrt(((xx - W * 0.45) / (W * 0.66)) ** 2 + ((yy - H * 0.52) / (H * 0.70)) ** 2)
    a *= (1 - 0.55 * smooth(d - 0.55))[..., None]
    # light the subject: soft lift + cool rim
    p = pm[..., None]
    a = a * (1 - p) + (a * 1.45 + 0.018) * p
    edge = cv2.GaussianBlur(pm, (0, 0), 6) - cv2.GaussianBlur(pm, (0, 0), 1.5)
    rim = np.clip(-edge, 0, 1)[..., None] * 0  # outside rim not wanted
    inner = np.clip(pm - cv2.erode(pm, np.ones((9, 9), np.uint8)), 0, 1)[..., None]
    a += inner * np.array([0.10, 0.11, 0.13]) * 0.8 + rim
    out = (np.clip(a, 0, 1) * 255).astype(np.uint8)
    im = Image.fromarray(out).filter(ImageFilter.UnsharpMask(3, 60, 2))
    # fine film grain
    g = np.random.default_rng(7).normal(0, 3.2, (H, W, 1))
    im = Image.fromarray(np.clip(np.asarray(im, np.float32) + g, 0, 255).astype(np.uint8))
    return im.convert("RGBA")


def gold_text(canvas, text, f, cx, baseline, top=(252, 206, 96), bot=(206, 142, 22)):
    """Gold-gradient Arabic text with a soft dark halo. Returns ink box."""
    lay = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    box = T.draw_line(lay, text, f, cx=cx, baseline=baseline, fill=(255, 255, 255, 255))
    al = lay.split()[3]
    halo = al.filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.GaussianBlur(26))
    sh = Image.new("RGBA", canvas.size, (4, 10, 22, 0))
    sh.putalpha(halo.point(lambda v: int(v * 0.55)))
    canvas.alpha_composite(sh)
    y0, y1 = int(box[1]), int(box[3])
    grad = np.zeros((H, W, 3), np.float32)
    t = np.clip((np.arange(H) - y0) / max(1, y1 - y0), 0, 1)[:, None]
    col = np.array(top) * (1 - t) + np.array(bot) * t
    grad[:] = col[:, None, :]
    g = Image.fromarray(grad.astype(np.uint8)).convert("RGBA")
    g.putalpha(al)
    canvas.alpha_composite(g)
    return box


def main():
    c = photo()
    cx = 2860
    # kicker
    fk = T.font("Tajawal-Medium.ttf", 92) if os.path.exists(os.path.join(T.FONTS, "Tajawal-Medium.ttf")) \
        else T.font("Tajawal-Regular.ttf", 92)
    kb = T.soft_shadow_line(c, "ريبورتاج وثائقي", fk, opacity=0.5, cx=cx, baseline=700,
                            fill=(236, 240, 246, 255))
    d = ImageDraw.Draw(c)
    for x0, x1 in ((kb[0] - 230, kb[0] - 60), (kb[2] + 60, kb[2] + 230)):
        d.rectangle((x0, 663, x1, 669), fill=(226, 170, 40, 255))
    # line 1 (white), line 2 (gold, bold) with the blue line under it
    T.soft_shadow_line(c, "من الحلم…", T.font("Tajawal-Regular.ttf", 220), opacity=0.5, blur=22,
                       cx=cx, baseline=1010)
    f2 = T.font("Tajawal-ExtraBold.ttf", 280) if os.path.exists(os.path.join(T.FONTS, "Tajawal-ExtraBold.ttf")) \
        else T.font("Tajawal-Bold.ttf", 280)
    b2 = gold_text(c, "إلى بداية جديدة", f2, cx, 1370)
    ly = int(b2[3]) + 70
    d = ImageDraw.Draw(c)
    d.rounded_rectangle((int(b2[0]) + 40, ly, int(b2[2]) - 40, ly + 22), radius=11, fill=BLUE + (255,))
    # dates
    fd = T.font("Tajawal-Regular.ttf", 84)
    T.soft_shadow_line(c, "2025  —  2026", fd, opacity=0.5, cx=cx, baseline=ly + 170,
                       fill=(214, 222, 234, 255), ltr=True)
    # mark (gold) + association name, bottom left
    mark = T.extract_mark()
    mh = 250
    mark = mark.resize((int(mark.width * mh / mark.height), mh), Image.LANCZOS)
    gm = Image.new("RGBA", mark.size, (236, 184, 60, 0))
    al = np.asarray(mark.split()[3], np.float32) / 255
    al = np.clip((al - 0.2) / 0.6, 0, 1)
    gm.putalpha(Image.fromarray((al * 255).astype(np.uint8)))
    fn = T.font("Tajawal-Bold.ttf", 96)
    lay = Image.new("RGBA", c.size, (0, 0, 0, 0))
    nb = T.draw_line(lay, "جمعية صناع الأمل", fn, cx=W / 2, baseline=900)
    nw = nb[2] - nb[0]
    mx, my = W - 230 - mark.width, H - 200 - mh
    c.alpha_composite(gm, (mx, my))
    T.soft_shadow_line(c, "جمعية صناع الأمل", fn, opacity=0.5, right=mx - 50, baseline=my + 150)
    T.soft_shadow_line(c, "Association Créateurs d'espoir", T.font("Tajawal-Regular.ttf", 62), opacity=0.5,
                       right=mx - 50, baseline=my + 238, fill=(200, 210, 224, 255), ltr=True)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    c = c.convert("RGB")
    c.save(OUT, optimize=True)
    c.resize((1920, 1080), Image.LANCZOS).save(OUT.replace(".png", "_1920x1080.jpg"), quality=92)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
