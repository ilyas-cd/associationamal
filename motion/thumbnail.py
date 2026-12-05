"""Thumbnail in the association's template style (3375x6000 = 3x of 1125x2000).

Geometry measured from the association's own thumbnails:
  mark      x 212-541, y 902-1339
  line 1    Tajawal Regular 300px, centred, baseline y=1938
  line 2    Tajawal Bold (225-300px, fit), centred, baseline y=2355, blue brush bar behind lower part
  tag       Tajawal Regular 143px, right edge x=3195, ink bottom y=5420, white bar x 3242-3253 y 5283-5420
"""
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONTS = os.path.join(ROOT, "brand", "fonts")
CW, CH = 3375, 6000
BAR_BLUE = (30, 132, 196)

LINE1 = sys.argv[1] if len(sys.argv) > 1 else "دعـــوة للتطـــوع"
LINE2 = sys.argv[2] if len(sys.argv) > 2 else "معًا نصنع الأمل"
TAG = sys.argv[3] if len(sys.argv) > 3 else LINE1
FRAME_T = float(sys.argv[4]) if len(sys.argv) > 4 else 42.78
OUTP = sys.argv[5] if len(sys.argv) > 5 else os.path.join(ROOT, "thumbnail", "thumbnail_aicha_amina.png")


def font(name, size):
    return ImageFont.truetype(os.path.join(FONTS, name), size, layout_engine=ImageFont.Layout.RAQM)


def draw_line(canvas, text, f, cx=None, right=None, baseline=0, fill=(255, 255, 255, 255), ltr=False):
    """Draw RTL text with its ink box centred on cx (or ending at `right`), on a baseline. Returns ink bbox."""
    tmp = Image.new("L", (CW, 1400))
    kw = {} if ltr else dict(direction="rtl", language="ar")
    ImageDraw.Draw(tmp).text((200, 900), text, font=f, fill=255, anchor="ls", **kw)
    b = tmp.getbbox()
    w = b[2] - b[0]
    x0 = (cx - w / 2) if cx is not None else (right - w)
    dx = x0 - b[0]
    layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    ImageDraw.Draw(layer).text((200 + dx, baseline), text, font=f, fill=fill, anchor="ls", **kw)
    canvas.alpha_composite(layer)
    return (x0, baseline - (900 - b[1]), x0 + w, baseline + (b[3] - 900))


def soft_shadow_line(canvas, text, f, opacity=0.38, blur=16, **kw):
    """Very soft dark halo under white text: invisible on dark photos, keeps text readable on light ones."""
    fill = kw.pop("fill", (255, 255, 255, 255))
    layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    box = draw_line(layer, text, f, fill=(0, 0, 0, 255), **kw)
    a = layer.split()[3].filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(blur))
    sh = Image.new("RGBA", canvas.size, (10, 20, 35, 0))
    sh.putalpha(a.point(lambda v: int(v * opacity)))
    canvas.alpha_composite(sh)
    return draw_line(canvas, text, f, fill=fill, **kw)


def brush_bar(w, h, seed=4):
    """Marker-style bar: tapered brush tip on the left, slightly angled square end on the right."""
    ss = 2
    W_, H_ = w * ss, h * ss
    im = Image.new("L", (W_, H_ + 40 * ss), 0)
    d = ImageDraw.Draw(im)
    rng = np.random.default_rng(seed)
    top, bot = [], []
    n = 60
    for i in range(n + 1):
        x = W_ * i / n
        taper = min(1, (i / n) / 0.035) ** 0.7  # brush tip on the left
        mid = 20 * ss + H_ / 2 + (i / n) * (-6 * ss)  # tiny upward slant to the right
        half = H_ / 2 * (0.55 + 0.45 * taper)
        top.append((x, mid - half + rng.normal(0, 0.8 * ss)))
        bot.append((x, mid + half + rng.normal(0, 0.8 * ss)))
    bot[-1] = (W_ - 6 * ss, bot[-1][1])  # slightly angled cut on the right
    d.polygon(top + bot[::-1], fill=255)
    im = im.filter(ImageFilter.GaussianBlur(1.2 * ss)).resize((w, h + 40), Image.LANCZOS)
    out = Image.new("RGBA", im.size, BAR_BLUE + (0,))
    out.putalpha(im.point(lambda v: int(v * 0.94)))
    return out


def extract_mark():
    """White figure mark, cut out of the association's own thumbnail (light grey background)."""
    cache = os.path.join(ROOT, "brand", "assets", "mark_white.png")
    if os.path.exists(cache):
        return Image.open(cache)
    src = sys.argv[6] if len(sys.argv) > 6 else None
    a = np.array(Image.open(src).convert("RGB")).astype(np.float32)[850:1400, 150:650]
    L = a.mean(2)
    ys, xs = np.mgrid[0:L.shape[0], 0:L.shape[1]]
    bgmask = L < np.percentile(L, 60)
    A = np.c_[xs[bgmask], ys[bgmask], np.ones(bgmask.sum())]
    coef, *_ = np.linalg.lstsq(A, L[bgmask], rcond=None)
    bg = coef[0] * xs + coef[1] * ys + coef[2]
    alpha = np.clip((L - bg - 30) / (250 - bg - 30), 0, 1)
    alpha[alpha < 0.04] = 0
    out = np.zeros(L.shape + (4,), np.uint8)
    out[..., :3] = 255
    out[..., 3] = (alpha * 255).astype(np.uint8)
    im = Image.fromarray(out)
    im = im.crop(Image.fromarray(((alpha > 0.5) * 255).astype(np.uint8)).getbbox())
    im.save(cache)
    return im


def background(t):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from enhance import enhanced_frame, upscale
    enh, _ = enhanced_frame(os.path.join(ROOT, "input", "source.mp4"), t)  # multi-frame stack + deconvolution
    fr = Image.fromarray(enh)
    s = 3.0 * 1.0938
    big = Image.fromarray(upscale(enh, s))
    fw, fh = big.size
    ox, oy = int((CW - fw) / 2 + 30 * 3), 45 * 3  # lower the photo so heads sit under the title
    canvas = fr.resize((CW, CH), Image.LANCZOS).filter(ImageFilter.GaussianBlur(60))  # soft extension
    canvas.paste(big, (ox, oy))
    # soften the top edge seam
    seam = canvas.crop((0, 0, CW, oy + 300)).filter(ImageFilter.GaussianBlur(40))
    m = Image.fromarray((np.clip(1 - (np.arange(oy + 300) - oy) / 300, 0, 1)[:, None] * 255
                         * np.ones((1, CW))).astype(np.uint8))
    canvas.paste(seam, (0, 0), m)
    # depth of field + gentle shade behind the title (subjects stay sharp)
    blur = canvas.filter(ImageFilter.GaussianBlur(22))
    y = np.arange(CH)
    q = np.clip((2420 - y) / 700, 0, 1)
    mk = q * q * (3 - 2 * q)
    canvas = Image.composite(blur, canvas, Image.fromarray((mk[:, None] * np.ones((1, CW)) * 255).astype(np.uint8)))
    arr = np.asarray(canvas, np.float32)
    shade = 1 - 0.22 * np.clip((2500 - y) / 2500, 0, 1) ** 0.8
    arr *= shade[:, None, None]
    return Image.fromarray(arr.clip(0, 255).astype(np.uint8)).convert("RGBA")


TAG_ICON = None
MARK_COLOR = None


def main():
    c = background(FRAME_T)
    mark = extract_mark().resize((541 - 212 + 1, 1339 - 902 + 1), Image.LANCZOS)
    from scipy import ndimage as nd
    al = np.asarray(mark.split()[3], np.float32) / 255
    lab, n = nd.label(al > 0.5)
    sizes = nd.sum(al > 0.5, lab, range(1, n + 1))
    keep = nd.binary_dilation(np.isin(lab, [k + 1 for k, sz in enumerate(sizes) if sz > 300]), iterations=3)
    al = np.clip((al - 0.2) / 0.6, 0, 1) * keep  # drop the faint halo left from the cut-out
    mark.putalpha(Image.fromarray((al * 255).astype(np.uint8)))
    if MARK_COLOR is not None:
        mk2 = Image.new("RGBA", mark.size, MARK_COLOR + (0,))
        mk2.putalpha(mark.split()[3])
        mark = mk2
    c.alpha_composite(mark, (212, 902))
    # line 2 size: fit to 2700px width, between 225 and 300
    size2 = 300
    while size2 > 225:
        tmp = Image.new("L", (CW, 1000))
        ImageDraw.Draw(tmp).text((100, 600), LINE2, font=font("Tajawal-Bold.ttf", size2), fill=255,
                                 direction="rtl", language="ar", anchor="ls")
        b = tmp.getbbox()
        if b[2] - b[0] <= 2700:
            break
        size2 -= 5
    f2 = font("Tajawal-Bold.ttf", size2)
    base2 = 2355
    # measure line 2 to size the bar, draw bar first, then the text on top
    probe = Image.new("RGBA", c.size, (0, 0, 0, 0))
    x0, y0, x1, y1 = draw_line(probe, LINE2, f2, cx=CW / 2, baseline=base2)
    bar_top, bar_bot = int(base2 - 0.27 * size2), int(base2 + 0.09 * size2)
    bar = brush_bar(int(x1 - x0) + 50 + 55, bar_bot - bar_top)
    c.alpha_composite(bar, (int(x0 - 50), bar_top - 20))
    soft_shadow_line(c, LINE2, f2, opacity=0.25, cx=CW / 2, baseline=base2)
    soft_shadow_line(c, LINE1, font("Tajawal-Regular.ttf", 300), cx=CW / 2, baseline=1938)
    # tag (or a custom icon in its place)
    if TAG_ICON is not None:
        TAG_ICON(c)
        TAG_SKIP = True
    else:
        TAG_SKIP = False
    ft = font("Tajawal-Regular.ttf", 143)
    tmp = Image.new("L", (CW, 800))
    ImageDraw.Draw(tmp).text((200, 500), TAG, font=ft, fill=255, direction="rtl", language="ar", anchor="ls")
    desc = tmp.getbbox()[3] - 500
    if not TAG_SKIP:
        soft_shadow_line(c, TAG, ft, opacity=0.6, blur=12, right=3195, baseline=5420 - desc)
        ImageDraw.Draw(c).rectangle((3242, 5283, 3253, 5420), fill=(255, 255, 255, 255))
    os.makedirs(os.path.dirname(OUTP), exist_ok=True)
    c = c.convert("RGB")
    c.save(OUTP, optimize=True)
    c.resize((1125, 2000), Image.LANCZOS).save(OUTP.replace(".png", "_1125x2000.jpg"), quality=93)
    print("wrote", OUTP, "line2 size", size2)


if __name__ == "__main__":
    main()
