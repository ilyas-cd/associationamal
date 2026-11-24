"""White announcement thumbnail (Ghaith white-post style) for the Ramadan programme. 3375x6000."""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.argv = sys.argv[:1]
sys.path.insert(0, HERE)
import thumbnail as T  # noqa: E402  (shared helpers: font, draw_line, brush_bar, mark)

CW, CH = 3375, 6000
BLUE = (30, 132, 196)
BLUE_D = (24, 96, 150)
BLACK = (176, 128, 10, 255)  # association gold (deep enough to read on white)
GOLD_TOP, GOLD_BOT = (226, 170, 40), (160, 112, 6)


def gold_line(c, text, f, outline=0, **kw):
    """Draw text with a soft vertical gold gradient (for the big titles)."""
    layer = Image.new("RGBA", c.size, (0, 0, 0, 0))
    x0, y0, x1, y1 = T.draw_line(layer, text, f, fill=(255, 255, 255, 255), **kw)
    t = np.clip((np.arange(c.size[1]) - y0) / max(1, (y1 - y0)), 0, 1)[:, None]
    grad = np.zeros((c.size[1], c.size[0], 4), np.uint8)
    for k in range(3):
        grad[..., k] = (GOLD_TOP[k] * (1 - t) + GOLD_BOT[k] * t).astype(np.uint8)
    grad[..., 3] = np.asarray(layer.split()[3])
    if outline:
        ring = layer.split()[3].filter(ImageFilter.MaxFilter(outline))
        w = Image.new("RGBA", c.size, (255, 255, 255, 0))
        w.putalpha(ring)
        c.alpha_composite(w)
    c.alpha_composite(Image.fromarray(grad))
GRAY = (107, 114, 128, 255)
OUT = os.path.join(os.path.dirname(HERE), "thumbnail", "ramadan_program_white.png")

EVENTS = [
    ("15", "الأحد", "تنظيف وتجهيز المسجد", "ومسابقة حفظ القرآن"),
    ("21", "السبت", "إفطار صائم", None),
    ("22", "الأحد", "محاضرة دينية وصحية", None),
    ("28", "السبت", "إفطار صائم", None),
]


# ------------------------------------------------------------------ watercolor
rng = np.random.default_rng(11)


def noise(h, w, scale, seed):
    r = np.random.default_rng(seed)
    small = r.random((max(2, h // scale), max(2, w // scale))).astype(np.float32)
    im = Image.fromarray((small * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
    return np.asarray(im, np.float32) / 255


def watercolor(mask, color, strength=0.5, seed=0):
    """mask: L image. Returns RGBA wash with pigment variation and darker edges."""
    m = np.asarray(mask.filter(ImageFilter.GaussianBlur(6)), np.float32) / 255
    h, w = m.shape
    pig = 0.55 + 0.45 * (0.6 * noise(h, w, 90, seed) + 0.4 * noise(h, w, 25, seed + 1))
    inner = np.asarray(mask.filter(ImageFilter.MinFilter(15)).filter(ImageFilter.GaussianBlur(14)), np.float32) / 255
    edge = np.clip(m - inner, 0, 1) * 1.4  # pigment pooling at the edges
    a = np.clip((m * pig * 0.75 + edge * 0.6) * strength, 0, 1)
    out = np.zeros((h, w, 4), np.uint8)
    out[..., :3] = color
    out[..., 3] = (a * 255).astype(np.uint8)
    return Image.fromarray(out)


def sketch(d, pts, color, width=5, jitter=3.0, passes=2, closed=True):
    for p in range(passes):
        q = [(x + rng.normal(0, jitter), y + rng.normal(0, jitter)) for x, y in pts]
        if closed:
            q = q + [q[0]]
        d.line(q, fill=color, width=max(2, width - p * 2), joint="curve")


def lantern_pts(cx, top, w, h):
    """Classic fanous outline: cap, ring, body, pointed bottom."""
    cap = [(cx - w * 0.18, top + h * 0.10), (cx, top), (cx + w * 0.18, top + h * 0.10)]
    body = [(cx - w * 0.30, top + h * 0.16), (cx + w * 0.30, top + h * 0.16), (cx + w * 0.5, top + h * 0.42),
            (cx + w * 0.34, top + h * 0.78), (cx, top + h), (cx - w * 0.34, top + h * 0.78),
            (cx - w * 0.5, top + h * 0.42)]
    return cap, body


def illustration(w=2600, h=1250):
    canvas = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    line = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(line)
    ink = BLUE_D + (190,)
    # crescent (left)
    cx, cy, r = 760, 560, 360
    m = Image.new("L", (w, h), 0)
    md = ImageDraw.Draw(m)
    md.ellipse((cx - r, cy - r, cx + r, cy + r), fill=255)
    md.ellipse((cx - r + 170, cy - r - 60, cx + r + 170, cy + r - 60), fill=0)
    canvas.alpha_composite(watercolor(m, BLUE, 0.55, 3))
    outer = [(cx + r * math.cos(t), cy + r * math.sin(t)) for t in np.linspace(math.radians(40), math.radians(300), 60)]
    sketch(d, outer, ink, 6, 2.5, 2, closed=False)
    # small stars
    for sx, sy, s in [(1180, 300, 46), (1320, 470, 30), (470, 210, 34), (1060, 900, 26)]:
        star = [(sx + s * math.cos(math.radians(a)) * (1 if k % 2 == 0 else 0.42),
                 sy + s * math.sin(math.radians(a)) * (1 if k % 2 == 0 else 0.42)) for k, a in enumerate(range(-90, 270, 36))]
        sm = Image.new("L", (w, h), 0)
        ImageDraw.Draw(sm).polygon(star, fill=255)
        canvas.alpha_composite(watercolor(sm, BLUE, 0.6, sx))
        sketch(d, star, ink, 4, 1.2, 1)
    # three hanging lanterns (right)
    for lx, string, lw, lh, seed in [(1700, 240, 300, 560, 5), (2060, 80, 360, 680, 6), (2400, 330, 260, 480, 7)]:
        d.line([(lx + rng.normal(0, 1), 0), (lx, string)], fill=ink, width=4)
        cap, body = lantern_pts(lx, string, lw, lh)
        lm = Image.new("L", (w, h), 0)
        ImageDraw.Draw(lm).polygon(body, fill=255)
        ImageDraw.Draw(lm).polygon(cap, fill=255)
        canvas.alpha_composite(watercolor(lm, BLUE, 0.5, seed))
        # warm glow core
        gm = Image.new("L", (w, h), 0)
        ImageDraw.Draw(gm).ellipse((lx - lw * 0.16, string + lh * 0.32, lx + lw * 0.16, string + lh * 0.62), fill=255)
        canvas.alpha_composite(watercolor(gm, (120, 190, 235), 0.55, seed + 9))
        sketch(d, body, ink, 6, 2.0, 2)
        sketch(d, cap, ink, 5, 1.5, 1, closed=False)
        # window ribs
        for f in (-0.18, 0, 0.18):
            d.line([(lx + lw * f, string + lh * 0.2), (lx + lw * f * 0.7, string + lh * 0.8)], fill=BLUE_D + (120,), width=3)
        d.line([(lx - lw * 0.46, string + lh * 0.42), (lx + lw * 0.46, string + lh * 0.42)], fill=BLUE_D + (120,), width=3)
        d.line([(lx, string + lh), (lx, string + lh + 50)], fill=ink, width=4)
    canvas.alpha_composite(line.filter(ImageFilter.GaussianBlur(0.8)))
    # paper speckle
    sp = (noise(h, w, 2, 99) > 0.985).astype(np.uint8) * 40
    a = np.asarray(canvas.split()[3]).astype(np.int16)
    canvas.putalpha(Image.fromarray(np.clip(a - sp * (a > 0), 0, 255).astype(np.uint8)))
    return canvas


# ------------------------------------------------------------------ layout
def text_w(text, f):
    tmp = Image.new("L", (CW, 900))
    ImageDraw.Draw(tmp).text((200, 600), text, font=f, fill=255, direction="rtl", language="ar", anchor="ls")
    b = tmp.getbbox()
    return b[2] - b[0]


def corner_frame(d, x0, y0, x1, y1, L=150, wd=9, col=BLUE):
    for (x, y, dx, dy) in [(x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)]:
        d.line([(x, y + dy * L), (x, y), (x + dx * L, y)], fill=col, width=wd, joint="curve")


def main():
    c = Image.new("RGBA", (CW, CH), (255, 255, 255, 255))
    # very soft paper tone
    c.alpha_composite(Image.fromarray((np.dstack([np.full((CH, CW), v) for v in (246, 249, 252)] +
                                                 [(noise(CH, CW, 400, 1) * 18).astype(np.uint8)])).astype(np.uint8)))
    # black mark (same place as the photo template)
    mk = T.extract_mark().resize((541 - 212 + 1, 1339 - 902 + 1), Image.LANCZOS)
    from scipy import ndimage as nd
    a = np.asarray(mk.split()[3], np.float32) / 255
    lab, n = nd.label(a > 0.5)
    sizes = nd.sum(a > 0.5, lab, range(1, n + 1))
    keep = np.isin(lab, [k + 1 for k, sz in enumerate(sizes) if sz > 300])
    keep = nd.binary_dilation(keep, iterations=3)
    a = np.clip((a - 0.2) / 0.6, 0, 1) * keep
    blk = Image.new("RGBA", mk.size, (176, 128, 10, 0))
    blk.putalpha(Image.fromarray((a * 255).astype(np.uint8)))
    c.alpha_composite(blk, (212, 902))

    # titles: same system as the photo thumbnails
    gold_line(c, "شهـــر فبرايـــر", T.font("Tajawal-Regular.ttf", 300), cx=CW / 2, baseline=1938)
    f2 = T.font("Tajawal-Bold.ttf", 300)
    probe = Image.new("RGBA", c.size)
    x0, _, x1, _ = T.draw_line(probe, "البرنامج الرمضاني", f2, cx=CW / 2, baseline=2355)
    bt, bb = int(2355 + 0.10 * 300), int(2355 + 0.23 * 300)  # thin underline below the letters (gold stays clear)
    c.alpha_composite(T.brush_bar(int(x1 - x0) + 105, bb - bt), (int(x0 - 50), bt - 20))
    gold_line(c, "البرنامج الرمضاني", f2, outline=9, cx=CW / 2, baseline=2355)
    T.draw_line(c, "Ramadan Programme", T.font("Tajawal-Regular.ttf", 105), cx=CW / 2, baseline=2640, fill=GRAY)

    # watercolor illustration
    ill = illustration()
    ill = ill.resize((int(ill.width * 0.72), int(ill.height * 0.72)), Image.LANCZOS)
    c.alpha_composite(ill, ((CW - ill.width) // 2, 2700))

    # calendar grid, same structure as the association's original agenda
    d = ImageDraw.Draw(c)
    gx0, gx1 = 300, 3075
    cw = (gx1 - gx0) / 7
    top, head_h, row_h = 3640, 140, 305
    days = ["الأحد", "الاثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة", "السبت"]  # right -> left
    col_x = lambda k: gx1 - (k + 0.5) * cw  # centre x of weekday column k (Sunday = 0, on the right)
    corner_frame(d, gx0 - 40, top - 60, gx1 + 40, top + head_h + row_h * 4 + 60)
    fh = T.font("Tajawal-Bold.ttf", 66)
    for k, dn in enumerate(days):
        T.draw_line(c, dn, fh, cx=col_x(k), baseline=top + 95, fill=BLACK)
    d.rectangle((gx0, top + head_h - 8, gx1, top + head_h - 2), fill=BLUE + (255,))
    rows = [[None] * 6 + [7], list(range(8, 15)), list(range(15, 22)), list(range(22, 29))]
    circled = {15, 18, 19, 21, 22, 28}
    fnum, fnum_b = T.font("Tajawal-Regular.ttf", 92), T.font("Tajawal-Bold.ttf", 92)
    for r, week in enumerate(rows):
        y0 = top + head_h + r * row_h
        if r:
            d.line((gx0, y0, gx1, y0), fill=(226, 230, 235, 255), width=3)
        for k in range(1, 7):
            x = gx1 - k * cw
            d.line((x, y0 + 25, x, y0 + row_h - 25), fill=(236, 239, 243, 255), width=3)
        for k, n in enumerate(week):
            if n is None:
                continue
            cx, cy = gx1 - k * cw - 70, y0 + 78
            if n in circled:
                d.ellipse((cx - 62, cy - 62, cx + 62, cy + 62), outline=BLUE + (255,), width=7)
                T.draw_line(c, str(n), fnum_b, cx=cx, baseline=cy + 33, fill=BLUE + (255,))
            else:
                T.draw_line(c, str(n), fnum, cx=cx, baseline=cy + 33, fill=GRAY)

    def chip(week_row, k0, span, lines, style="blue"):
        y0 = top + head_h + week_row * row_h
        xr = gx1 - k0 * cw - 18
        xl = gx1 - (k0 + span) * cw + 18
        yt, yb = y0 + 148, y0 + row_h - 14
        if style == "blue":
            d.rounded_rectangle((xl, yt, xr, yb), 26, fill=BLUE + (255,))
            col = (255, 255, 255, 255)
        else:
            d.rounded_rectangle((xl, yt, xr, yb), 26, fill=(253, 246, 228, 255), outline=BLACK, width=5)
            col = BLACK
        fc = T.font("Tajawal-Bold.ttf", 50 if len(lines) > 1 else 58)
        mid = (yt + yb) / 2
        if len(lines) == 1:
            T.draw_line(c, lines[0], fc, cx=(xl + xr) / 2, baseline=int(mid + 18), fill=col)
        else:
            T.draw_line(c, lines[0], fc, cx=(xl + xr) / 2, baseline=int(mid - 8), fill=col)
            T.draw_line(c, lines[1], fc, cx=(xl + xr) / 2, baseline=int(mid + 52), fill=col)

    chip(2, 0, 2, ["تنظيف وتجهيز مسجد", "ومسابقة حفظ القرآن"])
    chip(2, 3, 2, ["بداية رمضان ☾" if False else "بداية رمضان", "18 أو 19"], style="gold")
    chip(2, 6, 1, ["إفطار صائم"])
    chip(3, 0, 2, ["محاضرة", "دينية وصحية"])
    chip(3, 6, 1, ["إفطار صائم"])

    # footer: tag + phone + blue rule (Ghaith white-post signature)
    ftag = T.font("Tajawal-Regular.ttf", 143)
    tmp = Image.new("L", (CW, 800))
    ImageDraw.Draw(tmp).text((200, 500), "البرنامج الرمضاني", font=ftag, fill=255, direction="rtl", language="ar", anchor="ls")
    desc = tmp.getbbox()[3] - 500
    T.draw_line(c, "البرنامج الرمضاني", ftag, right=3195, baseline=5420 - desc, fill=BLACK)
    d.rectangle((3242, 5283, 3253, 5420), fill=BLACK)
    fph = T.font("Tajawal-Bold.ttf", 110)
    d.text((180, 5420 - 18), "+212 605-295050", font=fph, fill=BLACK, anchor="ls")
    T.draw_line(c, "للتواصل", T.font("Tajawal-Regular.ttf", 80), cx=None, right=None or 180 + text_w("للتواصل", T.font("Tajawal-Regular.ttf", 80)),
                baseline=5260, fill=GRAY)
    d.rectangle((180, 5640, 3195, 5649), fill=BLUE + (255,))

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    c = c.convert("RGB")
    c.save(OUT, optimize=True)
    c.resize((1125, 2000), Image.LANCZOS).save(OUT.replace(".png", "_1125x2000.jpg"), quality=93)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
