"""Final edit of the interview video for جمعية صناع الأمل.

python3 motion/edit.py [input.mp4] [output.mp4] [--preview START END]
"""
import json
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.io import wavfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render import (DEEP, FPS, GOLD, GREEN, H, MINT, OUT, REPO, SR, W, clamp, ease_in_out, ease_out_back,  # noqa: E402
                    ease_out_cubic, figure_layers, font, heart, load_logo_parts, load_wav, lower_builder,
                    outro_builder, paste_center, prog, radial_glow, rounded, shadow, text_img, wipe)

SRC = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else os.path.join(REPO, "input", "source.mp4")
DST = sys.argv[2] if len(sys.argv) > 2 and not sys.argv[2].startswith("--") else os.path.join(OUT, "amal_final.mp4")
PREVIEW = None
if "--preview" in sys.argv:
    i = sys.argv.index("--preview")
    PREVIEW = (float(sys.argv[i + 1]), float(sys.argv[i + 2]))

VID_DUR = 43.70
WHITE = (255, 255, 255)

# ------------------------------------------------------------------ script
# Corrected transcript (Whisper large-v3 + medium, cleaned by hand). Times are source seconds.
SUBS = [
    ("أريد أن أفعل شيئًا مفيدًا للمجتمع", 2.00, 4.54),
    ("وأن أترك أثرًا جميلًا", 4.54, 6.60),
    ("لكن لا أعرف من أين أبدأ", 6.74, 8.10),
    ("لماذا لا تفكرين في التطوع؟", 8.74, 10.40),
    ("التطوع؟", 11.32, 12.12),
    ("ألا يحتاج إمكانيات مادية؟", 12.12, 14.00),
    ("لا، ماشي ضروري يكون عندك إمكانيات مادية", 14.00, 16.42),
    ("يكفي غير تعطي شوية من وقتك وجهدك", 16.42, 19.48),
    ("هادشي كافي", 19.48, 20.36),
    ("خطوة صغيرة منك", 20.36, 21.54),
    ("قادرة تبدّل بزاف ديال الحوايج", 21.54, 23.42),
    ("وفين نقدر نبدا هاد الخطوة؟", 24.10, 26.10),
    ("معانا فجمعية صناع الأمل", 26.10, 28.16),
    ("فين غادي تلقاي ناس بحالك", 28.16, 29.60),
    ("تجمعهم هدف واحد", 29.60, 30.88),
    ("نتعاونو، نتشاركو ونصنعو الخير", 30.88, 33.54),
    ("شنو كتسناو؟", 33.54, 35.24, "hide"),
    ("يمكن الأمل اللي كيقلب عليه شي واحد", 35.24, 37.24),
    ("يبدا منك", 37.24, 38.12),
    ("ما تسناوش الفرصة", 38.12, 39.32),
    ("باش تصنعو الفرق", 39.32, 40.10),
    ("كونو نتوما البداية", 40.10, 41.64, "hide"),
    ("معًا نصنع الأمل", 41.64, 43.44, "hide"),
]
SUB_HL = {"التطوع؟", "وقتك", "وجهدك", "صغيرة", "صناع", "الأمل", "واحد", "الخير", "منك", "الفرق", "جميلًا", "مفيدًا"}

CUTS = [0.0, 2.30, 8.26, 10.48, 14.20, 24.04, 34.06, VID_DUR]
PUNCH = [(9.64, 0.06), (13.40, 0.04), (18.20, 0.05), (21.0, 0.05), (26.9, 0.05), (33.54, 0.09), (37.24, 0.06),
         (40.10, 0.05)]
LEAKS = [8.26, 14.20, 24.04, 34.06]


def word_times():
    """Spread corrected words over Whisper's word timing (char-proportional)."""
    path = os.path.join(REPO, "input", "transcript_large.json")
    ww = []
    if os.path.exists(path):
        for s in json.load(open(path))["segments"]:
            ww += [(w["start"], w["end"], len(w["word"].strip())) for w in s["words"]]
    out = []
    for sub in SUBS:
        text, a, b = sub[:3]
        words = text.split()
        inside = [w for w in ww if w[1] > a + 0.05 and w[0] < b - 0.05]
        if inside:
            xs, ts, acc = [0.0], [max(a, inside[0][0])], 0
            tot = sum(w[2] for w in inside)
            for s0, e0, n in inside:
                acc += n
                xs.append(acc / tot)
                ts.append(min(b, e0))
        else:
            xs, ts = [0, 1], [a, b]
        lens = np.array([len(w) for w in words], float)
        starts = np.concatenate([[0], np.cumsum(lens)[:-1]]) / lens.sum()
        out.append([float(np.interp(f, xs, ts)) for f in starts])
    return out


WT = word_times()

# ------------------------------------------------------------------ assets
F_SUB = font("Tajawal-ExtraBold.ttf", 64)
F_CHIP = font("Tajawal-ExtraBold.ttf", 58)
F_BIG = font("ElMessiri-Bold.ttf", 120)
F_FINAL = font("ElMessiri-Bold.ttf", 150)


def word_img(w, color, f=F_SUB):
    return text_img(w, f, color)


def icon(kind, s=64):
    im = Image.new("RGBA", (s * 2, s * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = s
    if kind == "bulb":
        d.ellipse((c - 30, c - 44, c + 30, c + 16), fill=GOLD)
        d.rounded_rectangle((c - 15, c + 12, c + 15, c + 34), 5, fill=(255, 255, 255))
        d.line((c - 15, c + 22, c + 15, c + 22), fill=GREEN, width=3)
        for a in range(-150, -20, 32):
            r = math.radians(a)
            d.line((c + 40 * math.cos(r), c - 14 + 40 * math.sin(r), c + 54 * math.cos(r), c - 14 + 54 * math.sin(r)),
                   fill=GOLD, width=6)
    elif kind == "clock":
        d.ellipse((c - 36, c - 36, c + 36, c + 36), outline=GOLD, width=8)
        d.line((c, c, c, c - 22), fill=GOLD, width=7)
        d.line((c, c, c + 17, c + 8), fill=GOLD, width=7)
    elif kind == "heart":
        heart(d, c, c - 4, 20, GOLD)
    elif kind == "check":
        d.ellipse((c - 36, c - 36, c + 36, c + 36), fill=GOLD)
        d.line((c - 17, c + 1, c - 4, c + 14, c + 19, c - 13), fill=(255, 255, 255), width=9, joint="curve")
    elif kind == "coin":
        d.ellipse((c - 36, c - 36, c + 36, c + 36), fill=GOLD)
        d.ellipse((c - 25, c - 25, c + 25, c + 25), outline=(200, 140, 0), width=5)
    elif kind == "steps":
        for dx, dy in ((-16, 12), (16, -14)):
            d.ellipse((c + dx - 12, c + dy - 20, c + dx + 12, c + dy + 14), fill=GOLD)
            d.ellipse((c + dx - 8, c + dy + 17, c + dx + 8, c + dy + 30), fill=GOLD)
    return im.crop(im.getbbox())


def chip(text, ic=None, style="green", f=F_CHIP):
    fg = WHITE if style == "green" else GREEN
    t = text_img(text, f, fg)
    ii = icon(ic) if ic else None
    gap = 18
    w = t.width + 70 + ((ii.width + gap) if ii else 0)
    h = max(t.height + 20, 110)
    from render import gradient
    body = rounded(w, h, h // 2, gradient(w, h, GREEN, DEEP, 0) if style == "green" else (255, 255, 255, 255))
    if style == "white":
        ImageDraw.Draw(body).rounded_rectangle((2, 2, w - 3, h - 3), h // 2, outline=GOLD, width=5)
    x = w - 35
    if ii:
        body.alpha_composite(ii, (int(x - ii.width), (h - ii.height) // 2))
        x -= ii.width + gap
    body.alpha_composite(t, (int(x - t.width), (h - t.height) // 2 - 4))
    sh, pad = shadow(body, 22, 0.35)
    out = Image.new("RGBA", sh.size, (0, 0, 0, 0))
    out.alpha_composite(sh, (0, 10))
    out.alpha_composite(body, (pad, pad))
    return out


class Pop:
    """A card that pops in (back-ease), bobs gently, and pops out."""

    def __init__(self, img, t0, t1, x, y, rot=0):
        self.img, self.t0, self.t1, self.x, self.y, self.rot = img, t0, t1, x, y, rot

    def draw(self, c, t):
        if t < self.t0 or t > self.t1:
            return
        pin = prog(t, self.t0, 0.38)
        pout = prog(t, self.t1 - 0.25, 0.25)
        s = ease_out_back(pin, 2.0) * (1 - 0.25 * pout)
        bob = math.sin((t - self.t0) * 3.2) * 6
        paste_center(c, self.img, self.x, self.y + bob, s, clamp(pin * 3) * (1 - pout),
                     self.rot * (1 - ease_out_cubic(pin)))


def kinetic(words, gold_idx, t0, t1, y, f=F_BIG, stagger=0.14):
    """Big words dropping in one by one (RTL), returned as draw function."""
    imgs = []
    for i, w in enumerate(words):
        col = GOLD if i in gold_idx else WHITE
        im = text_img(w, f, col, stroke=5, stroke_fill=DEEP if i not in gold_idx else (110, 70, 0))
        imgs.append(im)
    space = 26
    total = sum(i.width for i in imgs) + space * (len(imgs) - 1)
    lines = [list(range(len(imgs)))]
    if total > W - 80:  # two lines
        half = len(imgs) // 2 + len(imgs) % 2
        lines = [list(range(half)), list(range(half, len(imgs)))]
    pos = {}
    lh = max(i.height for i in imgs) - 40
    for li, line in enumerate(lines):
        lw = sum(imgs[k].width for k in line) + space * (len(line) - 1)
        x = W / 2 + lw / 2
        for k in line:
            pos[k] = (x - imgs[k].width / 2, y + (li - (len(lines) - 1) / 2) * lh)
            x -= imgs[k].width + space

    def draw(c, t):
        if t < t0 or t > t1:
            return
        pout = prog(t, t1 - 0.25, 0.25)
        for k, im in enumerate(imgs):
            p = prog(t, t0 + k * stagger, 0.45)
            if p <= 0:
                continue
            cx, cy = pos[k]
            sh, pad = shadow(im, 18, 0.55)
            dy = (1 - ease_out_back(p, 2.4)) * -90
            sc = (1 - 0.15 * pout)
            paste_center(c, sh, cx, cy + dy + 10, sc, clamp(p * 2) * (1 - pout))
            paste_center(c, im, cx, cy + dy, sc, clamp(p * 2) * (1 - pout))

    return draw


# Subtitles ---------------------------------------------------------------
class Subs:
    def __init__(self):
        self.cache = {}

    def chunk(self, i):
        if i in self.cache:
            return self.cache[i]
        words = SUBS[i][0].split()
        white = [word_img(w, WHITE) for w in words]
        gold = [word_img(w, GOLD) for w in words]
        space, maxw, lines, cur, cw = 14, 960, [], [], 0
        for k, im in enumerate(white):
            if cur and cw + space + im.width > maxw:
                lines.append(cur)
                cur, cw = [], 0
            cur.append(k)
            cw += im.width + (space if len(cur) > 1 else 0)
        lines.append(cur)
        lh = max(i.height for i in white) - 22
        pos = {}
        for li, line in enumerate(lines):
            lw = sum(white[k].width for k in line) + space * (len(line) - 1)
            x = W / 2 + lw / 2
            for k in line:
                pos[k] = (x - white[k].width / 2, (li - (len(lines) - 1) / 2) * lh)
                x -= white[k].width + space
        self.cache[i] = (words, white, gold, pos, lh * len(lines))
        return self.cache[i]

    def draw(self, c, t, y=1590):
        for i, sub in enumerate(SUBS):
            text, a, b = sub[:3]
            if len(sub) > 3 and sub[3] == "hide":
                continue
            nxt = SUBS[i + 1][1] if i + 1 < len(SUBS) else b + 0.4
            end = nxt if nxt - b < 0.6 else b + 0.3
            if not (a - 0.05 <= t < end):
                continue
            words, white, gold, pos, hh = self.chunk(i)
            pin = ease_out_cubic(prog(t, a - 0.05, 0.2))
            pout = prog(t, end - 0.12, 0.12)
            layer = Image.new("RGBA", (W, 420), (0, 0, 0, 0))
            for k, w in enumerate(words):
                ws = WT[i][k]
                we = WT[i][k + 1] if k + 1 < len(words) else b
                active = ws <= t < we + 0.05
                spoken = t >= ws
                hl = w.strip("،.؟") in SUB_HL or w in SUB_HL
                im = gold[k] if (active or (spoken and hl)) else white[k]
                if not spoken:
                    im = im.copy()
                    im.putalpha(im.split()[3].point(lambda v: int(v * 0.55)))
                sc = 1.0 + 0.10 * (1 - ease_out_cubic(prog(t, ws, 0.18))) if active else 1.0
                cx, cy = pos[k]
                paste_center(layer, im, cx, 210 + cy - (1 - pin) * 18, sc)
            sh = Image.new("RGBA", layer.size, (0, 0, 0, 0))
            sh.putalpha(layer.split()[3].filter(ImageFilter.GaussianBlur(10)).point(lambda v: int(v * 0.85)))
            layer2 = Image.new("RGBA", layer.size, (0, 0, 0, 0))
            layer2.alpha_composite(sh, (0, 4))
            layer2.alpha_composite(layer)
            a_ = pin * (1 - pout)
            if a_ < 1:
                layer2.putalpha(layer2.split()[3].point(lambda v: int(v * a_)))
            c.alpha_composite(layer2, (0, int(y - 210)))


# Particles -----------------------------------------------------------------
class Particles:
    def __init__(self, t0, t1, n, seed, kind="heart", burst=False, cy=1150):
        r = np.random.default_rng(seed)
        self.t0, self.t1, self.kind, self.burst = t0, t1, kind, burst
        self.p = []
        for _ in range(n):
            if burst:
                ang = r.uniform(0, 2 * math.pi)
                sp = r.uniform(250, 900)
                self.p.append((W / 2, cy, math.cos(ang) * sp, math.sin(ang) * sp - 200, r.uniform(0, 0.25),
                               r.uniform(10, 26), r.choice(4)))
            else:
                self.p.append((r.uniform(120, W - 120), r.uniform(1300, 1700), r.uniform(-30, 30),
                               r.uniform(-260, -160), r.uniform(0, t1 - t0 - 1.0), r.uniform(12, 22), r.choice(4)))
        self.cols = [GOLD, (240, 136, 16), (255, 255, 255), (120, 210, 170)]

    def draw(self, c, t):
        if not (self.t0 <= t <= self.t1):
            return
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        for x, y, vx, vy, delay, s, ci in self.p:
            tt = t - self.t0 - delay
            if tt < 0:
                continue
            life = 1.4 if self.burst else 1.6
            if tt > life:
                continue
            a = math.sin(math.pi * tt / life)
            px = x + vx * tt + (math.sin(tt * 4 + s) * 20 if not self.burst else 0)
            py = y + vy * tt + (300 * tt * tt if self.burst else 0)
            col = self.cols[ci] + (int(230 * a),)
            if self.kind == "heart":
                heart(d, px, py, s * 0.6, col)
            else:
                r_ = s * (0.5 + 0.5 * a)
                d.polygon([(px, py - r_), (px + r_ * 0.3, py - r_ * 0.3), (px + r_, py), (px + r_ * 0.3, py + r_ * 0.3),
                           (px, py + r_), (px - r_ * 0.3, py + r_ * 0.3), (px - r_, py), (px - r_ * 0.3, py - r_ * 0.3)],
                          fill=col)
        c.alpha_composite(layer)


# ------------------------------------------------------------------ build timeline
def build():
    items = []
    sfx = []
    # opening title over the walking shot
    tag = chip("جمعية صناع الأمل", None, "white", font("Tajawal-Bold.ttf", 42))
    items.append(Pop(tag, 0.25, 2.25, W / 2, 330))
    items.append(kinetic(["خطوة", "صغيرة…"], {1}, 0.45, 2.25, 520, F_BIG))
    items.append(kinetic(["تصنع", "الفرق"], {1}, 0.85, 2.25, 680, F_BIG))
    sfx += [("swoosh_short.wav", 0.2, 0.45), ("pop.wav", 0.5, 0.5), ("pop_high.wav", 0.95, 0.5),
            ("whoosh.wav", 2.0, 0.55)]

    # "I don't know where to start" -> question mark near her head
    q = text_img("؟", font("ElMessiri-Bold.ttf", 190), GOLD, stroke=6, stroke_fill=WHITE)
    items.append(Pop(q, 7.05, 8.25, 860, 520, rot=-25))
    sfx.append(("pop_low.wav", 7.05, 0.55))
    # التطوع
    items.append(Pop(chip("التطوع", "bulb"), 9.62, 11.25, W / 2, 1230))
    sfx += [("ding.wav", 9.62, 0.4), ("pop_high.wav", 9.62, 0.5)]
    # material means?  -> coin chip, then struck through
    coin = chip("إمكانيات مادية", "coin", "white")
    items.append(Pop(coin, 13.3, 16.4, W / 2, 1010))
    sfx.append(("pop.wav", 13.3, 0.5))

    def strike(c, t):
        p = prog(t, 14.6, 0.35)
        if p <= 0 or t > 16.2:
            return
        cw = coin.width - 110
        x1 = W / 2 + cw / 2
        x0 = x1 - cw * ease_out_cubic(p)
        ImageDraw.Draw(c).rounded_rectangle((x0, 1002 + math.sin((t - 13.3) * 3.2) * 6, x1,
                                             1016 + math.sin((t - 13.3) * 3.2) * 6), 7, fill=(220, 50, 50))
    items.append(strike)
    sfx.append(("swoosh_short.wav", 14.6, 0.35))
    # time + effort = enough
    items.append(Pop(chip("وقتك", "clock"), 18.15, 20.85, W / 2 + 220, 1010))
    items.append(Pop(chip("+", None, "white"), 18.45, 20.85, W / 2, 1010))
    items.append(Pop(chip("جهدك", "heart"), 18.68, 20.85, W / 2 - 220, 1010))
    items.append(Pop(chip("هادشي كافي", "check", "white"), 19.75, 20.85, W / 2, 870))
    sfx += [("pop_low.wav", 18.15, 0.5), ("pop.wav", 18.68, 0.5), ("ding.wav", 19.75, 0.35)]
    # small step -> big change
    items.append(Pop(chip("خطوة صغيرة", "steps", "white", font("Tajawal-ExtraBold.ttf", 46)), 20.95, 23.4, W / 2, 1100))
    items.append(Pop(chip("تغيير كبير", None, "green", font("Tajawal-ExtraBold.ttf", 72)), 21.9, 23.4, W / 2, 1250))
    sfx += [("pop.wav", 20.95, 0.5), ("riser.wav", 20.6, 0.18), ("pop_high.wav", 21.9, 0.55)]

    # brand moment: logo card when she says "جمعية صناع الأمل"
    logo = Image.open(os.path.join(REPO, "brand", "assets", "logo.png"))
    logo = logo.resize((int(logo.width * 1.05), int(logo.height * 1.05)), Image.LANCZOS)
    card = rounded(logo.width + 80, logo.height + 60, 48, (255, 255, 255, 255))
    card.alpha_composite(logo, (40, 30))
    sh, pad = shadow(card, 30, 0.4)
    cardx = Image.new("RGBA", sh.size, (0, 0, 0, 0))
    cardx.alpha_composite(sh, (0, 14))
    cardx.alpha_composite(card, (pad, pad))
    items.append(Pop(cardx, 26.85, 29.5, W / 2, 1330))
    items.append(Particles(26.9, 29.0, 26, 5, "spark", burst=True, cy=1330))
    sfx += [("impact.wav", 26.85, 0.35), ("chime.wav", 26.9, 0.4), ("shimmer.wav", 27.0, 0.3)]

    # one goal: the 4 figures converge
    parts = load_logo_parts(0.9)
    layers, _ = figure_layers(parts)
    goal = chip("هدف واحد", None, "green")

    def converge(c, t):
        t0, t1 = 29.6, 31.4
        if not (t0 <= t <= t1):
            return
        pout = prog(t, t1 - 0.25, 0.25)
        for k, (name, sx) in enumerate([("orange", -600), ("green", -400), ("red", 400), ("blue", 600)]):
            p = ease_out_back(prog(t, t0 + k * 0.06, 0.55), 1.4)
            im, ox, oy = layers[name]
            paste_center(c, im, W / 2 + ox + sx * (1 - p), 1080 + oy, 1 - 0.2 * pout, clamp(p * 2) * (1 - pout))
        paste_center(c, goal, W / 2, 1265, ease_out_back(prog(t, t0 + 0.3, 0.4)), 1 - pout)
    items.append(converge)
    sfx += [("whoosh.wav", 29.55, 0.35), ("pop_high.wav", 29.95, 0.5)]
    items.append(Particles(30.9, 33.6, 22, 11, "heart"))
    sfx.append(("shimmer.wav", 31.0, 0.2))

    # call to action, big kinetic type
    items.append(kinetic(["شنو", "كتسناو؟"], {1}, 33.54, 35.2, 1250))
    sfx += [("whoosh.wav", 33.45, 0.5), ("pop_low.wav", 33.6, 0.5), ("pop_high.wav", 33.8, 0.5)]
    items.append(Pop(chip("يبدا منك", "heart"), 37.2, 38.3, W / 2, 1250))
    sfx.append(("pop.wav", 37.2, 0.5))
    items.append(kinetic(["كونو", "نتوما", "البداية"], {2}, 40.08, 41.62, 1250, stagger=0.12))
    sfx += [("swoosh_short.wav", 40.0, 0.45), ("pop.wav", 40.1, 0.4), ("pop.wav", 40.22, 0.4),
            ("pop_high.wav", 40.34, 0.5)]

    # finale
    fin = kinetic(["معًا", "نصنع", "الأمل"], {2}, 41.64, VID_DUR + 0.01, 1000, F_FINAL, 0.2)
    fparts = load_logo_parts(1.6)
    flayers, _ = figure_layers(fparts)

    def finale(c, t):
        if t < 41.4:
            return
        p = ease_in_out(prog(t, 41.4, 0.6))
        tint = Image.new("RGBA", (W, H), DEEP + (int(150 * p),))
        c.alpha_composite(tint)
        for k, (name, rot) in enumerate([("orange", -20), ("green", 15), ("red", -15), ("blue", 20)]):
            q = prog(t, 41.7 + k * 0.12, 0.5)
            if q > 0:
                im, ox, oy = flayers[name]
                paste_center(c, im, W / 2 + ox, 700 + oy, ease_out_back(q, 2.2), clamp(q * 3),
                             rot * (1 - ease_out_cubic(q)))
        fin(c, t)
        g = prog(t, 42.6, 0.5)
        if g > 0:
            lw_ = 260 * ease_out_cubic(g)
            ImageDraw.Draw(c).rounded_rectangle((W / 2 + 130 - lw_, 1110, W / 2 + 130, 1124), 7, fill=GOLD)
        f = prog(t, VID_DUR - 0.35, 0.35)
        if f > 0:
            c.alpha_composite(Image.new("RGBA", (W, H), (248, 250, 252, int(255 * ease_in_out(f)))))
    items.append(finale)
    items.append(Particles(42.4, VID_DUR, 40, 21, "spark", burst=True, cy=1000))
    sfx += [("riser.wav", 40.2, 0.3), ("impact.wav", 41.62, 0.55), ("chime.wav", 41.7, 0.5),
            ("shimmer.wav", 42.4, 0.35), ("pop_low.wav", 41.72, 0.4), ("pop.wav", 41.84, 0.4),
            ("pop.wav", 41.96, 0.4), ("pop_high.wav", 42.08, 0.4)]

    # name labels
    lab_a = lower_builder("أمينة اليعقوبي", "عضوة بجمعية صناع الأمل", 4.2, 1200)
    lab_i = lower_builder("عائشة حماد", "عضوة بجمعية صناع الأمل", 3.6, 1200)
    labels = [(lab_a, 2.45), (lab_i, 14.35)]
    sfx += [("whoosh.wav", 2.4, 0.35), ("whoosh.wav", 14.3, 0.35)]
    return items, labels, sfx


ITEMS, LABELS, SFX_EVENTS = build()
SUBTITLES = Subs()


# ------------------------------------------------------------------ camera
def zoom_at(t):
    z = 1.0
    for a, b in zip(CUTS[:-1], CUTS[1:]):
        if a <= t < b:
            z += 0.045 * ease_in_out((t - a) / (b - a))  # slow push-in per shot
            z += 0.05 * (1 - ease_out_cubic(clamp((t - a) / 0.4))) if a > 0 else 0  # settle after cut
    for t0, amt in PUNCH:
        if t >= t0 - 0.2:
            up = ease_out_cubic(clamp((t - t0 + 0.2) / 0.3))
            down = ease_in_out(clamp((t - t0 - 1.2) / 0.7))
            z += amt * up * (1 - down)
    if t > 41.4:
        z += 0.06 * ease_in_out(clamp((t - 41.4) / 2.3))
    return z


def camera(frame, t):
    z = zoom_at(t)
    if z <= 1.001:
        return frame
    cw, ch = W / z, H / z
    cx, cy = W / 2, 820
    x0 = clamp(cx - cw / 2, 0, W - cw)
    y0 = clamp(cy - ch / 2, 0, H - ch)
    return frame.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + cw, y0 + ch))


LEAK = radial_glow(W, H, W * 0.85, H * 0.15, 900, 1100, (255, 200, 120), 0.85)
BOTTOM = Image.new("RGBA", (W, H), (0, 0, 0, 0))
_g = np.zeros((H, W, 4), np.uint8)
_ramp = np.clip((np.arange(H) - 1250) / 670, 0, 1) ** 1.3 * 140
_g[..., 3] = _ramp[:, None].astype(np.uint8)
BOTTOM = Image.fromarray(_g)
WM = load_logo_parts(0.5)
WM_IMG = Image.open(os.path.join(REPO, "brand", "assets", "logo.png"))
WM_IMG = WM_IMG.resize((int(WM_IMG.width * 0.55), int(WM_IMG.height * 0.55)), Image.LANCZOS)
WM_CARD = rounded(WM_IMG.width + 36, WM_IMG.height + 24, 28, (255, 255, 255, 235))
WM_CARD.alpha_composite(WM_IMG, (18, 12))


def compose(frame, t):
    c = camera(frame, t).convert("RGBA")
    # light leaks on cuts
    for lt in LEAKS:
        p = prog(t, lt - 0.12, 0.6)
        if 0 < p < 1:
            a = math.sin(math.pi * p) * 0.55
            arr = np.asarray(c, np.float32)
            leak = np.asarray(LEAK, np.float32)
            add = leak[..., :3] * (leak[..., 3:4] / 255) * a
            arr[..., :3] = 255 - (255 - arr[..., :3]) * (255 - add) / 255  # screen blend
            c = Image.fromarray(arr.astype(np.uint8))
    c.alpha_composite(BOTTOM)
    # watermark
    p = prog(t, 2.6, 0.5)
    q = prog(t, 41.2, 0.3)
    if p > 0 and q < 1:
        paste_center(c, WM_CARD, W - 60 - WM_CARD.width / 2, 70 + WM_CARD.height / 2, ease_out_back(p), 0.95 * (1 - q))
    for lab, t0 in LABELS:
        if t0 <= t < t0 + 5:
            c.alpha_composite(lab(t - t0))
    SUBTITLES.draw(c, t)
    for it in ITEMS:
        (it.draw if hasattr(it, "draw") else it)(c, t)
    return c


# ------------------------------------------------------------------ audio
def build_audio(total, outro_events, path, t_from=0.0):
    voice = os.path.join(OUT, "voice.wav")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", SRC, "-vn", "-af",
                    "highpass=f=90,lowpass=f=12000,afftdn=nf=-28,"
                    "acompressor=threshold=-22dB:ratio=3:attack=8:release=180:makeup=2,"
                    "loudnorm=I=-16:TP=-2:LRA=7", "-ar", str(SR), "-ac", "2", voice], check=True)
    sr, v = wavfile.read(voice)
    v = v.astype(np.float32) / 32768
    out = np.zeros((int(total * SR), 2), np.float32)
    n = min(len(v), int(VID_DUR * SR), len(out))
    fade = np.ones(n)
    fade[-int(0.4 * SR):] = np.linspace(1, 0, int(0.4 * SR))
    out[:n] += v[:n] * fade[:, None]
    # music bed with ducking
    m = load_wav("music_bed.wav")
    m = m[: len(out)] if len(m) >= len(out) else np.pad(m, ((0, len(out) - len(m)), (0, 0)))
    tt = np.arange(len(out)) / SR
    env = np.interp(tt, [0, 1.6, 2.0, 41.2, 42.0, VID_DUR, total - 1.2, total],
                    [0.0, 0.42, 0.11, 0.11, 0.38, 0.38, 0.38, 0.0])
    env[: int(0.3 * SR)] *= np.linspace(0, 1, int(0.3 * SR))
    out += m * env[:, None] * 0.9
    for name, at, gain in SFX_EVENTS + [(nm, VID_DUR + a, g) for nm, a, g in outro_events]:
        x = load_wav(name) * gain * 0.8
        s = int(at * SR)
        e = min(len(out), s + len(x))
        if 0 <= s < len(out):
            out[s:e] += x[: e - s]
    out = out[int(t_from * SR):]
    tmp = path + ".raw.wav"
    wavfile.write(tmp, SR, np.clip(out, -1, 1).astype(np.float32))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp, "-af", "alimiter=limit=0.89:level=false",
                    "-ar", str(SR), path], check=True)
    os.remove(tmp)


# ------------------------------------------------------------------ main
def main():
    outro_frame, outro_dur, outro_events = outro_builder()
    total = VID_DUR + outro_dur
    t_a, t_b = (PREVIEW if PREVIEW else (0, total))
    wav = os.path.join(OUT, "final_audio.wav")
    build_audio(total, outro_events, wav, t_a)
    grade = ("fps=30,eq=contrast=1.06:saturation=1.14:gamma=0.98,"
             "colorbalance=rs=-0.02:bs=0.03:rm=0.01:rh=0.035:gh=0.015:bh=-0.03,"
             "vignette=angle=PI/5.5,unsharp=5:5:0.4")
    dec = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-ss", str(min(t_a, VID_DUR)), "-i", SRC, "-vf", grade,
                            "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest",
                            "-movflags", "+faststart", DST], stdin=subprocess.PIPE)
    nbytes = W * H * 3
    last = None
    nframes = int(round((t_b - t_a) * FPS))
    for i in range(nframes):
        t = t_a + i / FPS
        if t < VID_DUR:
            buf = dec.stdout.read(nbytes)
            if len(buf) == nbytes:
                last = Image.frombytes("RGB", (W, H), buf)
            img = compose(last, t)
        else:
            img = outro_frame(t - VID_DUR)
        enc.stdin.write(img.tobytes())
        if i % 60 == 0:
            print(f"{t:5.1f}s", flush=True)
    enc.stdin.close()
    enc.wait()
    dec.kill()
    print("wrote", DST)


if __name__ == "__main__":
    main()
