"""Backgrounds (3375x6000) for thumbnails of animation videos: open door (registration) and member card."""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.argv = sys.argv[:1]
sys.path.insert(0, HERE)
import thumbnail as T  # noqa: E402

CW, CH = 3375, 6000
BLUE = (30, 132, 196)
OUTD = os.path.join(ROOT, "input", "anim")
os.makedirs(OUTD, exist_ok=True)
rng = np.random.default_rng(5)


def navy_bg():
    y = np.linspace(0, 1, CH)[:, None, None]
    top, bot = np.array([7, 18, 38], np.float32), np.array([12, 38, 70], np.float32)
    arr = top * (1 - y) + bot * y
    arr = np.repeat(arr, CW, 1)
    return Image.fromarray(arr.astype(np.uint8)).convert("RGBA")


def glow(img, cx, cy, rx, ry, col, a):
    yy, xx = np.mgrid[0:CH:4, 0:CW:4].astype(np.float32)
    d = np.sqrt(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2)
    al = (np.clip(1 - d, 0, 1) ** 2 * a * 255).astype(np.uint8)
    g = np.zeros(al.shape + (4,), np.uint8)
    g[..., :3] = col
    g[..., 3] = al
    img.alpha_composite(Image.fromarray(g).resize((CW, CH), Image.BILINEAR))


def bokeh(img, n, seed, col=(120, 180, 235), amax=0.18, rmin=20, rmax=90, ymin=0, ymax=CH):
    r = np.random.default_rng(seed)
    layer = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for _ in range(n):
        x, y, rad = r.uniform(0, CW), r.uniform(ymin, ymax), r.uniform(rmin, rmax)
        d.ellipse((x - rad, y - rad, x + rad, y + rad), fill=col + (int(255 * r.uniform(0.3, 1) * amax),))
    img.alpha_composite(layer.filter(ImageFilter.GaussianBlur(10)))


def grain(img, s=3.0):
    arr = np.asarray(img.convert("RGB"), np.float32)
    arr += rng.normal(0, s, arr.shape[:2])[..., None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")


# ------------------------------------------------------------------ 1. open door
def door():
    c = navy_bg()
    cx, w, top, floor = CW / 2, 1150, 3020, 4960
    x0, x1 = cx - w / 2, cx + w / 2
    glow(c, cx, (top + floor) / 2, 2100, 1900, (60, 140, 220), 0.45)
    # wall panel texture: faint vertical lines
    d = ImageDraw.Draw(c)
    # floor
    fl = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    fa = np.clip((np.arange(CH) - floor + 30) / 60, 0, 1)[:, None] * np.ones((1, CW))
    fl = Image.new("RGBA", (CW, CH), (6, 16, 32, 0))
    fl.putalpha(Image.fromarray((fa * 235).astype(np.uint8)))
    c.alpha_composite(fl)
    # light spill on the floor
    spill = Image.new("L", (CW, CH), 0)
    ImageDraw.Draw(spill).polygon([(x0 + 40, floor), (x1 - 40, floor), (x1 + 900, CH), (x0 - 900, CH)], fill=255)
    spill = spill.filter(ImageFilter.GaussianBlur(70))
    ramp = np.clip(1 - (np.arange(CH) - floor) / (CH - floor), 0, 1)[:, None] ** 1.3
    sa = (np.asarray(spill, np.float32) * ramp * 0.75).astype(np.uint8)
    sl = Image.new("RGBA", (CW, CH), (255, 236, 200, 0))
    sl.putalpha(Image.fromarray(sa))
    c.alpha_composite(sl)
    # bloom around the opening
    bloom = Image.new("L", (CW, CH), 0)
    ImageDraw.Draw(bloom).rectangle((x0, top, x1, floor), fill=255)
    for rad, a, col in [(260, 0.55, (140, 200, 255)), (90, 0.8, (255, 240, 215))]:
        b = Image.new("RGBA", (CW, CH), col + (0,))
        b.putalpha(bloom.filter(ImageFilter.GaussianBlur(rad)).point(lambda v: int(v * a)))
        c.alpha_composite(b)
    # bright opening with soft gradient
    op = np.zeros((int(floor - top), int(w), 4), np.uint8)
    yy, xx = np.mgrid[0:op.shape[0], 0:op.shape[1]].astype(np.float32)
    dd = np.sqrt(((xx - w / 2) / (w * 0.7)) ** 2 + ((yy - op.shape[0] * 0.55) / (op.shape[0] * 0.8)) ** 2)
    t = np.clip(dd, 0, 1)[..., None]
    op[..., :3] = (np.array([255, 252, 244]) * (1 - t) + np.array([255, 226, 175]) * t).astype(np.uint8)
    op[..., 3] = 255
    c.alpha_composite(Image.fromarray(op), (int(x0), int(top)))
    # door leaf, opened inwards (hinged on the right)
    leaf = [(x1, top), (x1 - 430, top + 150), (x1 - 430, floor - 90), (x1, floor)]
    d = ImageDraw.Draw(c)
    d.polygon(leaf, fill=(18, 48, 86, 255))
    for k, (a0, a1) in enumerate([(0.08, 0.45), (0.53, 0.92)]):
        def pt(fx, fy):
            xa = x1 + (-430) * fx
            ytop = top + 150 * fx
            ybot = floor - 90 * fx
            return (xa, ytop + (ybot - ytop) * fy)
        d.polygon([pt(0.2, a0), pt(0.8, a0), pt(0.8, a1), pt(0.2, a1)], outline=(60, 110, 165, 255), width=8)
    d.ellipse((x1 - 370, (top + floor) / 2 + 40, x1 - 330, (top + floor) / 2 + 80), fill=(230, 200, 140, 255))
    d.line(leaf[:2], fill=(255, 240, 210, 200), width=6)
    # door frame
    d.rectangle((x0 - 40, top - 40, x1 + 40, floor), outline=(40, 85, 140, 255), width=22)
    # dust in the light
    bokeh(c, 140, 9, (255, 240, 210), 0.5, 4, 14, top - 200, CH)
    c = grain(c, 2.5)
    c.convert("RGB").save(os.path.join(OUTD, "registration_bg.png"))
    print("door ok")


# ------------------------------------------------------------------ 2. member card
def perspective_coeffs(src, dst):
    A, B = [], []
    for (x, y), (u, v) in zip(dst, src):
        A.append([x, y, 1, 0, 0, 0, -u * x, -u * y]); B.append(u)
        A.append([0, 0, 0, x, y, 1, -v * x, -v * y]); B.append(v)
    return np.linalg.solve(np.array(A, float), np.array(B, float)).tolist()


def card_face(W=2500, H=1576):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    t = np.clip((xx / W) * 0.6 + (yy / H) * 0.4, 0, 1)[..., None]
    arr = np.array([42, 150, 214]) * (1 - t) + np.array([12, 62, 120]) * t
    # flowing light waves
    wave = (np.sin(xx / 260 + yy / 520) * 0.5 + 0.5) ** 6 * 26
    arr = arr + wave[..., None]
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, W - 1, H - 1), 110, fill=255)
    img.putalpha(mask)
    d = ImageDraw.Draw(img)
    # big faint mark as watermark
    mk = T.extract_mark()
    big = mk.resize((int(mk.width * 2.6), int(mk.height * 2.6)), Image.LANCZOS)
    big.putalpha(big.split()[3].point(lambda v: int(v * 0.10)))
    img.alpha_composite(big, (W - big.width + 120, H - big.height + 260))
    # header: white mark + association name (RTL, top right)
    sm = mk.resize((int(mk.width * 0.62), int(mk.height * 0.62)), Image.LANCZOS)
    img.alpha_composite(sm, (W - sm.width - 130, 110))
    T.draw_line(img, "جمعية صناع الأمل", T.font("Tajawal-Bold.ttf", 110), right=W - sm.width - 190, baseline=250,
                fill=(255, 255, 255, 255))
    T.draw_line(img, "Association Créateurs d'espoir", T.font("Tajawal-Regular.ttf", 62), right=W - sm.width - 190,
                baseline=345, fill=(215, 232, 245, 255))
    T.draw_line(img, "بطاقة المنخرط", T.font("Tajawal-ExtraBold.ttf", 190), right=W - 140, baseline=820,
                fill=(255, 255, 255, 255))
    T.draw_line(img, "MEMBER CARD", T.font("Tajawal-Bold.ttf", 70), right=W - 145, baseline=930, fill=(200, 225, 245, 255))
    # chip
    d.rounded_rectangle((170, 470, 470, 700), 40, fill=(222, 228, 236, 255))
    for k in range(1, 4):
        d.line((170, 470 + k * 57, 470, 470 + k * 57), fill=(170, 180, 195, 255), width=6)
    d.line((320, 470, 320, 700), fill=(170, 180, 195, 255), width=6)
    # member number + name placeholder
    d.text((170, 1380), "N° 0001", font=T.font("Tajawal-Bold.ttf", 96), fill=(255, 255, 255, 255), anchor="ls")
    d.rounded_rectangle((W - 1240, 1180, W - 140, 1215), 17, fill=(255, 255, 255, 120))
    d.rounded_rectangle((W - 900, 1290, W - 140, 1325), 17, fill=(255, 255, 255, 80))
    # glossy top highlight
    gl = Image.new("L", (W, H), 0)
    ImageDraw.Draw(gl).ellipse((-W * 0.3, -H * 1.1, W * 1.1, H * 0.35), fill=60)
    hl = Image.new("RGBA", (W, H), (255, 255, 255, 0))
    hl.putalpha(Image.fromarray(np.minimum(np.asarray(gl), np.asarray(mask))).filter(ImageFilter.GaussianBlur(40)))
    img.alpha_composite(hl)
    # thin edge
    ImageDraw.Draw(img).rounded_rectangle((2, 2, W - 3, H - 3), 108, outline=(255, 255, 255, 90), width=5)
    return img


def card():
    c = navy_bg()
    glow(c, CW / 2, 3950, 2200, 1700, (40, 130, 215), 0.55)
    bokeh(c, 45, 3, (110, 180, 240), 0.22, 30, 110, 2600, CH)
    face = card_face()
    W, H = face.size
    # tilted in 3D: slight perspective + rotation
    cx, cy = CW / 2, 3980
    dst = [(cx - 1350, cy - 640), (cx + 1260, cy - 860), (cx + 1380, cy + 600), (cx - 1230, cy + 800)]
    co = perspective_coeffs([(0, 0), (W, 0), (W, H), (0, H)], dst)
    warped = face.transform((CW, CH), Image.PERSPECTIVE, co, Image.BICUBIC)
    # shadow + glow under the card
    a = warped.split()[3]
    sh = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    sh.putalpha(a.filter(ImageFilter.GaussianBlur(80)).point(lambda v: int(v * 0.65)))
    c.alpha_composite(sh, (0, 140))
    gl = Image.new("RGBA", (CW, CH), (90, 170, 240, 0))
    gl.putalpha(a.filter(ImageFilter.GaussianBlur(160)).point(lambda v: int(v * 0.45)))
    c.alpha_composite(gl)
    c.alpha_composite(warped)
    # sparkles
    d = ImageDraw.Draw(c)
    for sx, sy, s in [(cx + 1250, cy - 900, 60), (cx - 1300, cy + 860, 44), (cx + 1420, cy + 420, 34), (cx - 1180, cy - 760, 30)]:
        pts = [(sx + s * math.cos(math.radians(k * 45)) * (1 if k % 2 == 0 else 0.25),
                sy + s * math.sin(math.radians(k * 45)) * (1 if k % 2 == 0 else 0.25)) for k in range(8)]
        d.polygon(pts, fill=(255, 255, 255, 230))
    c = grain(c, 2.5)
    c.convert("RGB").save(os.path.join(OUTD, "member_card_bg.png"))
    print("card ok")


if __name__ == "__main__":
    door()
    card()
