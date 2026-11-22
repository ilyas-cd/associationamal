"""Branded motion graphics for the Amal (صناع الأمل) video — vertical 1080x1920.

Usage:
  python3 motion/render.py intro
  python3 motion/render.py outro
  python3 motion/render.py lower "الاسم" "الصفة" out.mov [duration]
"""
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy.io import wavfile

ROOT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(ROOT)
FONTS = os.path.join(REPO, "brand", "fonts")
PARTS = os.path.join(ROOT, "parts")
SFX = os.path.join(ROOT, "sfx")
OUT = os.path.join(ROOT, "out")
os.makedirs(OUT, exist_ok=True)

W, H, FPS = 1080, 1920, 30
SR = 48000

GREEN = (42, 127, 98)
DEEP = (30, 107, 79)
GOLD = (248, 180, 0)
MINT = (238, 246, 243)
INK = (30, 41, 59)
LIGHT = (248, 250, 252)

SLOGAN = "«خفّفوا عنهم الألم... وكونوا لهم أملًا»"
CLOSING = "لأن الخير حين يُزرع في القلوب، يُزهر حياة"
URL = "amalmakers.kesug.com"
DONATE = "تبرع الآن"


# ---------------------------------------------------------------- helpers
def font(name, size):
    return ImageFont.truetype(os.path.join(FONTS, name), size, layout_engine=ImageFont.Layout.RAQM)


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def prog(t, start, dur):
    return clamp((t - start) / dur)


def ease_out_cubic(x):
    return 1 - (1 - x) ** 3


def ease_in_out(x):
    return 0.5 - 0.5 * math.cos(math.pi * x)


def ease_out_back(x, s=1.9):
    x -= 1
    return 1 + (s + 1) * x ** 3 + s * x ** 2


def ease_out_elastic(x):
    if x in (0, 1):
        return x
    return 2 ** (-10 * x) * math.sin((x * 10 - 0.75) * (2 * math.pi) / 3) + 1


def gradient(w, h, c1, c2, angle=135):
    a = math.radians(angle)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = xx * math.cos(a) + yy * math.sin(a)
    d = (d - d.min()) / (d.max() - d.min())
    c1, c2 = np.array(c1, np.float32), np.array(c2, np.float32)
    img = c1 * (1 - d[..., None]) + c2 * d[..., None]
    return Image.fromarray(img.astype(np.uint8)).convert("RGBA")


def radial_glow(w, h, cx, cy, rx, ry, color, alpha):
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.sqrt(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2)
    a = np.clip(1 - d, 0, 1) ** 1.6 * alpha * 255
    arr = np.zeros((h, w, 4), np.uint8)
    arr[..., :3] = color
    arr[..., 3] = a.astype(np.uint8)
    return Image.fromarray(arr)


def text_img(text, fnt, fill, rtl=True, stroke=0, stroke_fill=None):
    kw = dict(direction="rtl", language="ar") if rtl else {}
    bbox = ImageDraw.Draw(Image.new("RGBA", (1, 1))).textbbox((0, 0), text, font=fnt, stroke_width=stroke, **kw)
    pad = 20
    im = Image.new("RGBA", (bbox[2] - bbox[0] + pad * 2, bbox[3] - bbox[1] + pad * 2), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((pad - bbox[0], pad - bbox[1]), text, font=fnt, fill=fill,
                            stroke_width=stroke, stroke_fill=stroke_fill, **kw)
    return im


def rounded(w, h, r, fill):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    if isinstance(fill, Image.Image):
        mask = Image.new("L", (w, h), 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, w - 1, h - 1), r, fill=255)
        im.paste(fill.resize((w, h)), (0, 0), mask)
    else:
        ImageDraw.Draw(im).rounded_rectangle((0, 0, w - 1, h - 1), r, fill=fill)
    return im


def shadow(im, blur=30, opacity=0.35, color=(0, 0, 0)):
    a = im.split()[3].point(lambda v: int(v * opacity))
    pad = blur * 3
    sh = Image.new("RGBA", (im.width + pad * 2, im.height + pad * 2), color + (0,))
    sh.putalpha(0)
    m = Image.new("L", sh.size, 0)
    m.paste(a, (pad, pad))
    sh.putalpha(m.filter(ImageFilter.GaussianBlur(blur)))
    return sh, pad


def paste_center(canvas, im, cx, cy, scale=1.0, alpha=1.0, rot=0.0):
    if scale <= 0.001 or alpha <= 0.001:
        return
    if scale != 1.0:
        im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.LANCZOS)
    if rot:
        im = im.rotate(rot, Image.BICUBIC, expand=True)
    if alpha < 1.0:
        im = im.copy()
        im.putalpha(im.split()[3].point(lambda v: int(v * alpha)))
    canvas.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))


def wipe(im, p, from_right=True, soft=60):
    """Reveal an image horizontally with a soft edge (RTL by default)."""
    if p >= 1:
        return im
    w = im.width
    x = np.arange(w, dtype=np.float32)
    edge = (1 - p) * (w + soft) - soft if from_right else p * (w + soft)
    m = np.clip((x - edge) / soft, 0, 1) if from_right else np.clip((edge - x) / soft, 0, 1)
    mask = (np.array(im.split()[3], np.float32) * m[None, :]).astype(np.uint8)
    out = im.copy()
    out.putalpha(Image.fromarray(mask))
    return out


class Bokeh:
    def __init__(self, n, seed, color=(255, 255, 255), amax=0.08):
        r = np.random.default_rng(seed)
        self.p = [(r.uniform(0, W), r.uniform(0, H), r.uniform(30, 160), r.uniform(-20, 20),
                   r.uniform(-45, -10), r.uniform(0.3, 1.0) * amax) for _ in range(n)]
        self.color = color

    def draw(self, canvas, t):
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        for x, y, rad, vx, vy, a in self.p:
            cx, cy = (x + vx * t) % W, (y + vy * t) % H
            d.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), fill=self.color + (int(255 * a),))
        canvas.alpha_composite(layer.filter(ImageFilter.GaussianBlur(14)))


def load_logo_parts(scale):
    parts = {}
    for n in ["orange", "green", "red", "blue"]:
        parts[n] = Image.open(os.path.join(PARTS, f"fig_{n}.png"))
    parts["text"] = Image.open(os.path.join(PARTS, "text.png"))
    out = {}
    for k, im in parts.items():
        big = im.resize((int(im.width * scale), int(im.height * scale)), Image.LANCZOS)
        out[k] = big.filter(ImageFilter.UnsharpMask(2, 60, 2))
    return out


def figure_layers(parts):
    """Each figure cropped to its bbox with its centre offset inside the full logo."""
    lw, lh = parts["text"].size
    layers = {}
    for k, im in parts.items():
        bb = im.getbbox()
        crop = im.crop(bb)
        cx = (bb[0] + bb[2]) / 2 - lw / 2
        cy = (bb[1] + bb[3]) / 2 - lh / 2
        layers[k] = (crop, cx, cy)
    return layers, (lw, lh)


def draw_logo(canvas, layers, cx, cy, t, t0, gscale=1.0, text_from=None):
    """Animated logo: four figures pop in one by one, then the wordmark."""
    order = [("orange", -18), ("green", 12), ("red", -12), ("blue", 16)]
    for i, (k, rot0) in enumerate(order):
        p = prog(t, t0 + i * 0.16, 0.55)
        if p <= 0:
            continue
        s = ease_out_back(p, 2.2)
        im, ox, oy = layers[k]
        # rise from below while popping
        dy = (1 - ease_out_cubic(p)) * 60
        paste_center(canvas, im, cx + ox * gscale, cy + (oy + dy) * gscale, s * gscale,
                     clamp(p * 3), rot0 * (1 - ease_out_cubic(p)))
    tt0 = text_from if text_from is not None else t0 + 0.85
    p = prog(t, tt0, 0.6)
    if p > 0:
        im, ox, oy = layers["text"]
        im2 = wipe(im, ease_out_cubic(p), from_right=True, soft=120)
        paste_center(canvas, im2, cx + ox * gscale, cy + (oy + (1 - ease_out_cubic(p)) * 18) * gscale, gscale, 1)


# ---------------------------------------------------------------- audio
def load_wav(name):
    sr, x = wavfile.read(os.path.join(SFX, name))
    x = x.astype(np.float32) / 32768
    if x.ndim == 1:
        x = np.stack([x, x], 1)
    return x


def mix(events, dur, path):
    out = np.zeros((int(SR * dur), 2), np.float32)
    for name, at, gain in events:
        x = load_wav(name) * gain
        s = int(at * SR)
        e = min(len(out), s + len(x))
        if s < len(out):
            out[s:e] += x[: e - s]
    peak = np.max(np.abs(out))
    if peak > 0.95:
        out *= 0.95 / peak
    wavfile.write(path, SR, (out * 32767).astype(np.int16))


def encode(frames_fn, n, path, audio=None, alpha=False):
    if alpha:
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}",
               "-r", str(FPS), "-i", "-", "-c:v", "qtrle", path]
    else:
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}",
               "-r", str(FPS), "-i", "-"]
        if audio:
            cmd += ["-i", audio, "-c:a", "aac", "-b:a", "192k", "-shortest"]
        cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p", "-movflags", "+faststart", path]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(n):
        pr.stdin.write(frames_fn(i / FPS).tobytes())
    pr.stdin.close()
    pr.wait()
    print("wrote", path)


# ---------------------------------------------------------------- INTRO
def intro():
    dur = 4.2
    bg = gradient(W, H, GREEN, DEEP, 120)
    bg.alpha_composite(radial_glow(W, H, W, 0, 900, 700, GOLD, 0.22))
    bg.alpha_composite(radial_glow(W, H, 0, H, 900, 900, (120, 220, 180), 0.18))
    bokeh = Bokeh(16, 3)
    parts = load_logo_parts(2.0)
    layers, (lw, lh) = figure_layers(parts)
    card_w, card_h = 960, 620
    card = rounded(card_w, card_h, 64, (255, 255, 255, 255))
    card_sh, card_pad = shadow(card, 40, 0.35)
    slogan = text_img(SLOGAN, font("Tajawal-ExtraBold.ttf", 58), (255, 255, 255))
    sub = text_img("Ease their suffering… and be a source of hope for them.", font("Tajawal-Regular.ttf", 34),
                   (220, 240, 232), rtl=False)
    tag = text_img("جمعية خيرية معتمدة", font("Tajawal-Bold.ttf", 34), (255, 255, 255))
    tag_pill = rounded(tag.width + 40, tag.height + 4, (tag.height + 4) // 2, (255, 255, 255, 40))
    tag_pill.alpha_composite(tag, (20, 2))
    cy_card = 820

    def frame(t):
        c = bg.copy()
        bokeh.draw(c, t)
        g = 1 + 0.035 * ease_in_out(prog(t, 0.6, 3.6))  # slow push-in
        # tag pill
        p = prog(t, 0.15, 0.5)
        paste_center(c, tag_pill, W / 2, cy_card - card_h / 2 - 90 + (1 - ease_out_cubic(p)) * 30, g, p)
        # card
        p = prog(t, 0.0, 0.55)
        s = ease_out_back(p, 1.4) * g
        paste_center(c, card_sh, W / 2, cy_card + 24, s, p)
        paste_center(c, card, W / 2, cy_card, s, clamp(p * 2))
        # logo figures + wordmark
        draw_logo(c, layers, W / 2, cy_card, t, 0.45, g, text_from=1.25)
        # slogan wipe RTL + gold underline
        p = prog(t, 1.85, 0.8)
        if p > 0:
            paste_center(c, wipe(slogan, ease_out_cubic(p)), W / 2, cy_card + card_h / 2 + 130, g)
        p = prog(t, 2.35, 0.6)
        if p > 0:
            lw_ = int(180 * ease_out_cubic(p))
            ImageDraw.Draw(c).rounded_rectangle((W / 2 + 90 - lw_, cy_card + card_h / 2 + 195,
                                                 W / 2 + 90, cy_card + card_h / 2 + 207), 6, fill=GOLD)
        p = prog(t, 2.6, 0.6)
        paste_center(c, sub, W / 2, cy_card + card_h / 2 + 265 + (1 - ease_out_cubic(p)) * 20, g, p)
        # exit flash (gold-white light sweep)
        p = prog(t, 3.7, 0.5)
        if p > 0:
            c.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(255 * ease_in_out(p)))))
        return np.array(c)

    wav = os.path.join(OUT, "intro.wav")
    mix([("whoosh.wav", 0.0, 0.8), ("pop_low.wav", 0.48, 0.7), ("pop.wav", 0.64, 0.7),
         ("pop.wav", 0.80, 0.7), ("pop_high.wav", 0.96, 0.7), ("impact.wav", 1.2, 0.6),
         ("shimmer.wav", 1.3, 0.35), ("chime.wav", 1.85, 0.55), ("swoosh_short.wav", 2.35, 0.5),
         ("riser.wav", 2.7, 0.35), ("whoosh.wav", 3.6, 0.7)], dur, wav)
    encode(frame, int(dur * FPS), os.path.join(OUT, "intro.mp4"), wav)


# ---------------------------------------------------------------- OUTRO
def heart(d, hx, hy, hs, color):
    d.ellipse((hx - hs * 1.9, hy - hs * 1.2, hx - hs * 0.1, hy + hs * 0.5), fill=color)
    d.ellipse((hx - hs * 0.1, hy - hs * 1.2, hx + hs * 1.7, hy + hs * 0.5), fill=color)
    d.polygon([(hx - hs * 1.85, hy), (hx + hs * 1.65, hy), (hx - hs * 0.1, hy + hs * 1.8)], fill=color)


def pill_button(text, filled=True, size=60, icon=True):
    t = text_img(text, font("Tajawal-ExtraBold.ttf", size), (255, 255, 255) if filled else GREEN)
    bw, bh = t.width + (150 if icon else 100), t.height + 36
    if filled:
        b = rounded(bw, bh, bh // 2, gradient(bw, bh, GREEN, DEEP, 0))
    else:
        b = rounded(bw, bh, bh // 2, (255, 255, 255, 255))
        ImageDraw.Draw(b).rounded_rectangle((2, 2, bw - 3, bh - 3), bh // 2, outline=GREEN, width=5)
    if icon:
        heart(ImageDraw.Draw(b), bw - 62, bh / 2, 15, GOLD)
    b.alpha_composite(t, ((bw - t.width) // 2 - (25 if icon else 0), (bh - t.height) // 2))
    return b


def outro_builder():
    dur = 5.5
    bg = Image.new("RGBA", (W, H), LIGHT + (255,))
    bg.alpha_composite(radial_glow(W, H, W, 0, 1100, 900, GREEN, 0.14))
    bg.alpha_composite(radial_glow(W, H, 0, H * 0.35, 900, 800, GOLD, 0.12))
    bg.alpha_composite(radial_glow(W, H, W * 0.5, H, 1000, 600, GREEN, 0.10))
    bokeh = Bokeh(12, 9, GREEN, 0.06)
    parts = load_logo_parts(2.1)
    layers, _ = figure_layers(parts)
    slogan = text_img(SLOGAN, font("Tajawal-ExtraBold.ttf", 56), GREEN)
    closing = text_img(CLOSING, font("Tajawal-Regular.ttf", 38), (71, 85, 105))
    url = text_img(URL, font("Tajawal-Bold.ttf", 44), DEEP, rtl=False)
    url_pill = rounded(url.width + 60, url.height + 10, (url.height + 10) // 2, MINT + (255,))
    ImageDraw.Draw(url_pill).rounded_rectangle((0, 0, url_pill.width - 1, url_pill.height - 1),
                                               url_pill.height // 2, outline=(42, 127, 98, 90), width=3)
    url_pill.alpha_composite(url, (30, 5))
    btn = pill_button("انخرط معنا", True)
    btn2 = pill_button("تطوع معنا", False, icon=False)
    btn2 = btn2.resize((btn.width, btn.height)) if btn2.width < btn.width else btn2
    btn_sh, _ = shadow(btn, 30, 0.35, DEEP)
    logo_y = 600

    def frame(t):
        c = bg.copy()
        bokeh.draw(c, t)
        draw_logo(c, layers, W / 2, logo_y, t, 0.2, 1.0, text_from=0.9)
        p = prog(t, 1.3, 0.8)
        if p > 0:
            paste_center(c, wipe(slogan, ease_out_cubic(p)), W / 2, logo_y + 360)
        p = prog(t, 1.8, 0.6)
        if p > 0:
            lw_ = int(160 * ease_out_cubic(p))
            ImageDraw.Draw(c).rounded_rectangle((W / 2 + 80 - lw_, logo_y + 425, W / 2 + 80, logo_y + 437), 6, fill=GOLD)
        p = prog(t, 2.0, 0.6)
        paste_center(c, closing, W / 2, logo_y + 500 + (1 - ease_out_cubic(p)) * 20, 1, p)
        by = logo_y + 700
        p = prog(t, 2.5, 0.9)
        if p > 0:
            s = ease_out_elastic(p)
            pulse = 1 + 0.03 * math.sin(max(0, t - 3.4) * 2 * math.pi * 1.1) * (t > 3.4)
            if t > 3.4:
                q = ((t - 3.4) * 1.1) % 1
                ring = rounded(btn.width, btn.height, btn.height // 2, GREEN + (int(110 * (1 - q)),))
                paste_center(c, ring, W / 2, by, 1 + q * 0.22)
            paste_center(c, btn_sh, W / 2, by + 16, s * pulse, clamp(p * 2))
            paste_center(c, btn, W / 2, by, s * pulse)
        p = prog(t, 2.8, 0.9)
        if p > 0:
            paste_center(c, btn2, W / 2, by + btn.height + 40, ease_out_elastic(p))
        p = prog(t, 3.2, 0.6)
        paste_center(c, url_pill, W / 2, by + 2 * btn.height + 120 + (1 - ease_out_cubic(p)) * 30, 1, p)
        p = prog(t, dur - 0.5, 0.5)
        if p > 0:
            c.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(255 * p))))
        return c

    events = [("swoosh_short.wav", 0.05, 0.5), ("pop_low.wav", 0.23, 0.6), ("pop.wav", 0.39, 0.6),
              ("pop.wav", 0.55, 0.6), ("pop_high.wav", 0.71, 0.6), ("shimmer.wav", 0.9, 0.3),
              ("chime.wav", 1.3, 0.45), ("pop_high.wav", 2.55, 0.8), ("pop.wav", 2.85, 0.6),
              ("ding.wav", 2.6, 0.45), ("swoosh_short.wav", 3.2, 0.35)]
    return frame, dur, events


def outro():
    frame, dur, events = outro_builder()
    wav = os.path.join(OUT, "outro.wav")
    mix(events, dur, wav)
    encode(lambda t: np.array(frame(t)), int(dur * FPS), os.path.join(OUT, "outro.mp4"), wav)


# ---------------------------------------------------------------- LOWER THIRD
def lower_builder(name, role, dur=5.0, y=1430):
    """Transparent name label. Slides in from the right (RTL), slides out at the end."""
    n_im = text_img(name, font("Tajawal-ExtraBold.ttf", 60), (255, 255, 255))
    r_im = text_img(role, font("Tajawal-Bold.ttf", 38), DEEP)
    parts = load_logo_parts(0.42)
    mark = Image.new("RGBA", parts["text"].size, (0, 0, 0, 0))
    for k in ["orange", "green", "red", "blue"]:
        mark.alpha_composite(parts[k])
    mark = mark.crop(mark.getbbox())
    bw = max(n_im.width, r_im.width + 40) + 200
    bw = min(bw, W - 80)
    bh = 120
    bar = rounded(bw, bh, bh // 2, gradient(bw, bh, GREEN, DEEP, 0))
    bar_sh, _ = shadow(bar, 26, 0.4)
    disc_r = 64
    disc = Image.new("RGBA", (disc_r * 2, disc_r * 2), (0, 0, 0, 0))
    ImageDraw.Draw(disc).ellipse((0, 0, disc_r * 2 - 1, disc_r * 2 - 1), fill=(255, 255, 255, 255))
    ImageDraw.Draw(disc).ellipse((3, 3, disc_r * 2 - 4, disc_r * 2 - 4), outline=GOLD, width=5)
    m = mark.copy()
    m.thumbnail((disc_r * 1.4, disc_r * 1.4), Image.LANCZOS)
    disc.alpha_composite(m, ((disc.width - m.width) // 2, (disc.height - m.height) // 2))
    role_pill = rounded(r_im.width + 30, r_im.height - 4, (r_im.height - 4) // 2, (255, 255, 255, 255))
    role_pill.alpha_composite(r_im, (15, -2))
    right = W - 60

    def frame(t):
        c = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        pin = ease_out_cubic(prog(t, 0.0, 0.55))
        pout = ease_in_out(prog(t, dur - 0.5, 0.5))
        off = (1 - pin) * (bw + 200) + pout * (bw + 200)
        if pin <= 0:
            return c
        # bar grows from the right
        grow = ease_out_cubic(prog(t, 0.1, 0.5))
        cur_w = max(bh, int(bw * grow))
        b = bar.crop((bw - cur_w, 0, bw, bh))
        b = rounded(cur_w, bh, bh // 2, b)
        sh, pad = shadow(b, 26, 0.4)
        x0 = right - cur_w + off
        c.alpha_composite(sh, (int(x0 - pad), int(y - pad + 12)))
        c.alpha_composite(b, (int(x0), y))
        # gold accent line
        ga = ease_out_cubic(prog(t, 0.35, 0.4))
        if ga > 0:
            ImageDraw.Draw(c).rounded_rectangle((x0 + 70, y + bh - 14, x0 + 70 + (cur_w - 220) * ga, y + bh - 8), 3, fill=GOLD)
        # name text wipes RTL
        p = prog(t, 0.3, 0.5)
        if p > 0:
            ni = wipe(n_im, ease_out_cubic(p))
            c.alpha_composite(ni, (int(right - 150 - ni.width + off), int(y + (bh - ni.height) / 2 - 6)))
        # role pill pops under bar
        p = prog(t, 0.55, 0.45)
        if p > 0:
            paste_center(c, role_pill, right - 150 - role_pill.width / 2 + off, y + bh + 40, ease_out_back(p), clamp(p * 2))
        # logo disc on the right edge, spins in
        p = prog(t, 0.05, 0.6)
        paste_center(c, disc, right - 40 + off, y + bh / 2, ease_out_back(p), clamp(p * 2), (1 - ease_out_cubic(p)) * -180)
        return c

    return frame


def lower_third(name, role, path, dur=5.0, y=1430):
    f = lower_builder(name, role, dur, y)
    encode(lambda t: np.array(f(t)), int(dur * FPS), path, alpha=True)


def preview_lower():
    """Burn the label over a sample site photo to check the look."""
    path = os.path.join(OUT, "lower_preview.mov")
    lower_third("الاسم هنا", "عضوة في جمعية صناع الأمل", path, 4.0)
    bgimg = os.path.join(REPO, "brand", "assets", "slider_1.webp")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-i", bgimg, "-i", path, "-filter_complex",
                    f"[0]scale=-2:{H},crop={W}:{H},setsar=1,fps={FPS}[b];[b][1]overlay=0:0:shortest=1,format=yuv420p",
                    "-t", "4", "-c:v", "libx264", "-crf", "18", os.path.join(OUT, "lower_preview.mp4")], check=True)
    print("wrote lower_preview.mp4")


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    if what in ("intro", "all"):
        intro()
    if what in ("outro", "all"):
        outro()
    if what in ("preview", "all"):
        preview_lower()
    if what == "lower":
        lower_third(sys.argv[2], sys.argv[3], sys.argv[4], float(sys.argv[5]) if len(sys.argv) > 5 else 5.0)
