"""Step 3: put the association's real logo on each (upscaled) design and export print files.
Usage: python3 compose.py [x4|clean]   (x4 = use AI-upscaled files, clean = quick preview at original size)"""
import sys, pathlib
import numpy as np
from PIL import Image, ImageFilter, ImageEnhance

D = pathlib.Path(__file__).resolve().parent
LOGO = Image.open(D.parent.parent / "assets/logo_white_full.png").convert("RGBA")
src = sys.argv[1] if len(sys.argv) > 1 else "x4"
OUT = D / "Child_Memories_HD"
OUT.mkdir(exist_ok=True)

# name: (original width, logo centre x, logo top y, logo height) in original-file pixels, final size in m, pdf scale
JOBS = {
    "centrale_9x2m":  (2000, 986, 5, 100, (8.0, 2.0), 2, "1_banniere_centrale_8x2m"),  # kept exactly as designed (4:1)
    "verticale_2x6m": (667, 340, 62, 170, (2.0, 6.0), 2, "2_banniere_verticale_2x6m"),
    "poster_1x1.5m":  (1152, 582, 30, 178, (1.0, 1.5), 1, "3_affiche_1x1.5m"),
}


def put_logo(im, cx, top, h):
    w = round(h * LOGO.width / LOGO.height)
    lg = LOGO.resize((w, round(h)), Image.LANCZOS)
    a = lg.split()[3]
    pad = round(h * .25)
    sh = Image.new("L", (w + 2 * pad, round(h) + 2 * pad), 0)
    sh.paste(a, (pad, pad))
    sh = sh.filter(ImageFilter.GaussianBlur(h * .06)).point(lambda v: int(v * .55))
    x, y = round(cx - w / 2), round(top)
    im.paste((5, 10, 50), (x - pad, y - pad + round(h * .02)), sh)       # soft shadow = crisp on any background
    im.alpha_composite(lg, (x, y)) if im.mode == "RGBA" else im.paste(lg, (x, y), lg)
    return im


def extend_sides(im, ratio):
    """Widen to the exact print ratio by continuing the night-sky colour of each edge (no mirrored characters)."""
    W, H = im.size
    NW = round(H * ratio)
    e = (NW - W) // 2
    if e <= 0:
        return im
    arr = np.asarray(im).astype(np.float32)
    can = np.zeros((H, NW, 3), np.float32)
    can[:, e:e + W] = arr
    k = max(3, H // 60)
    rng = np.random.default_rng(3)
    for side in (0, 1):
        edge = arr[:, :max(8, W // 25)] if side == 0 else arr[:, -max(8, W // 25):]
        col = np.median(edge, axis=1)                             # background colour per row
        col = np.minimum(col, np.array([30, 50, 140]))           # keep it night-blue, drop character tones
        kk = H // 4
        pad = np.pad(col, ((kk, kk), (0, 0)), mode="edge")
        col = np.array([np.convolve(pad[:, c], np.ones(kk) / kk, mode="same")[kk:-kk] for c in range(3)]).T
        col = col * .45 + np.array([10, 22, 92]) * .55                # lock the hue to the banner's navy
        t = np.linspace(0, 1, e) if side == 0 else np.linspace(1, 0, e)   # 0 = outer edge
        shade = .7 + .3 * t
        ext = col[:, None, :] * shade[None, :, None]
        x0 = 0 if side == 0 else e + W
        can[:, x0:x0 + e] = ext
        # feather the seam into the artwork
        fw = max(4, e // 2)
        xs = slice(e, e + fw) if side == 0 else slice(e + W - fw, e + W)
        g = (np.linspace(0, 1, fw) if side == 0 else np.linspace(1, 0, fw))[None, :, None]
        g = g * g * (3 - 2 * g)
        can[:, xs] = can[:, xs] * g + col[:, None, :] * .97 * (1 - g)
        for _ in range(int(e * H / 450)):                         # stars
            x, y = int(rng.integers(x0, x0 + e)), int(rng.integers(0, H))
            v = rng.uniform(150, 255)
            r = 1 if rng.random() < .85 else 2
            can[max(0, y - r + 1):y + r, max(0, x - r + 1):x + r] = (v, v, min(255, v + 25))
    return Image.fromarray(np.clip(can, 0, 255).astype(np.uint8))


for name, (ow, cx, top, h, (wm, hm), pscale, out) in JOBS.items():
    f = D / "src" / (f"{name}_x4.png" if src == "x4" else f"{name}_clean.png")
    if not f.exists():
        print("skip", f.name); continue
    im = Image.open(f).convert("RGB")
    k = im.width / ow
    im = put_logo(im, cx * k, top * k, h * k)
    # design kept exactly as supplied: only the logo changes (extend_sides() left available, unused)
    tag = "" if src == "x4" else "_apercu"
    im.save(OUT / f"{out}{tag}.jpg", quality=95, subsampling=0, dpi=(round(im.width / (wm * 39.37 / pscale)),) * 2)
    if src == "x4":
        dpi = im.width / (wm * 39.37 / pscale)
        suffix = "" if pscale == 1 else f"_echelle_1-{pscale}"
        im.save(OUT / f"{out}{suffix}.pdf", resolution=dpi, quality=95)
    print(out, im.size)
