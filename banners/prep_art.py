"""Cuts the artwork (arch + title + characters + golden swirl) and the title alone out of the
association's own Child Memories poster, with soft feathered edges, for use in the banners.
Source: assets/child_memories_poster_hd.jpg if present (upscaled / original HD file), else the webp."""
import pathlib
import numpy as np
from PIL import Image, ImageFilter

A = pathlib.Path(__file__).resolve().parent.parent / "assets"
src = A / "child_memories_poster_hd.jpg"
if not src.exists():
    src = A / "child_memories_poster.webp"
im = Image.open(src).convert("RGB")
W, H = im.size
REF_W, REF_H = 1152, 1600            # coordinates below are measured on the 1152x1600 poster


def cut(box, feather, out, max_w):
    x0, y0, x1, y1 = (round(v * W / REF_W) if i % 2 == 0 else round(v * H / REF_H) for i, v in enumerate(box))
    c = im.crop((x0, y0, x1, y1))
    if c.width > max_w:
        c = c.resize((max_w, round(c.height * max_w / c.width)), Image.LANCZOS)
    c = c.filter(ImageFilter.UnsharpMask(radius=2, percent=60, threshold=2))
    # pull the poster's teal/cyan forest tones to the royal blue of the event banners (~226 deg)
    hsv = np.array(c.convert("HSV")).astype(np.int16)
    hdeg = hsv[..., 0] * 360 / 255
    m = (hdeg > 135) & (hdeg < 222)
    hsv[..., 0] = np.where(m, np.round((hdeg + (226 - hdeg) * .9) * 255 / 360), hsv[..., 0])
    c = Image.fromarray(hsv.astype(np.uint8), "HSV").convert("RGB")
    w, h = c.size
    l, t, r, b = feather
    xs, ys = np.arange(w) / w, np.arange(h) / h
    sm = lambda v: v * v * (3 - 2 * v)
    ax = sm(np.clip(np.minimum(xs / l, (1 - xs) / r), 0, 1))
    ay = sm(np.clip(np.minimum(ys / t, (1 - ys) / b), 0, 1))
    alpha = (np.outer(ay, ax) * 255).astype(np.uint8)
    c.putalpha(Image.fromarray(alpha))
    c.save(A / out, optimize=True)
    print(out, c.size)


cut((20, 272, 1132, 1092), (.12, .05, .12, .1), "cm_art.png", 3000)      # full artwork with characters
cut((170, 318, 990, 650), (.08, .12, .08, .14), "cm_title.png", 1600)      # "Child MEMORIES" + arch top only
