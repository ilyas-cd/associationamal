"""Platform video thumbnails, drawn from scratch at 3375x6000 in our template.
1 «منصتنا الرقمية»  2 «دليل المنخرط»  3 «طلب المساعدة» — linked by a light 1-2-3 line.
"""
import math
import os
import sys

import cv2
import numpy as np
import qrcode
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.argv = sys.argv[:1]
sys.path.insert(0, HERE)
import thumbnail as T  # noqa: E402
import anim_backgrounds as A  # noqa: E402
from render import gradient  # noqa: E402

CW, CH = 3375, 6000
GOLD = (248, 182, 36)
TEAL, TEAL_D = (36, 104, 92), (20, 66, 58)
WHITE = (255, 255, 255, 255)
INK = (30, 41, 59, 255)
GREY = (120, 130, 140, 255)
OUTD = os.path.join(ROOT, "thumbnail", "platform_new")
os.makedirs(OUTD, exist_ok=True)
F = lambda n, s: T.font({"r": "Tajawal-Regular.ttf", "b": "Tajawal-Bold.ttf", "x": "Tajawal-ExtraBold.ttf"}[n], int(s))


def txt(c, s, f, fill, **kw):
    return T.draw_line(c, s, f, fill=fill, **kw)


# ------------------------------------------------------------------ background
def background(seed):
    yy, xx = np.mgrid[0:CH, 0:CW].astype(np.float32)
    top, bot = np.array([8, 24, 24], np.float32), np.array([14, 44, 40], np.float32)
    t = (yy / CH)[..., None]
    bg = top * (1 - t) + bot * t
    d = np.sqrt(((xx - CW / 2) / 1800) ** 2 + ((yy - 3900) / 2200) ** 2)
    bg += (np.clip(1 - d, 0, 1) ** 2 * 26)[..., None] * np.array([0.6, 1.0, 0.9], np.float32)
    rng = np.random.default_rng(seed)
    st = np.zeros((CH, CW), np.float32)
    for _ in range(420):
        cv2.circle(st, (int(rng.integers(0, CW)), int(rng.integers(0, CH))), int(rng.integers(2, 6)), float(rng.uniform(.25, .9)), -1)
    bg += (cv2.GaussianBlur(st, (0, 0), 1.5) * 1.0 + cv2.GaussianBlur(st, (0, 0), 10) * 0.6)[..., None] * np.array([235, 215, 150], np.float32)
    bg += np.random.default_rng(1).normal(0, 2, (CH, CW))[..., None]
    return Image.fromarray(np.clip(bg, 0, 255).astype(np.uint8)).convert("RGBA")


def shadowed(c, im, x, y, blur=60, op=0.55, dy=40, color=(0, 0, 0)):
    a = im.split()[3]
    sh = Image.new("RGBA", im.size, color + (0,))
    sh.putalpha(a.point(lambda v: int(v * op)))
    pad = blur * 3
    big = Image.new("RGBA", (im.width + pad * 2, im.height + pad * 2), (0, 0, 0, 0))
    big.alpha_composite(sh, (pad, pad))
    big = big.filter(ImageFilter.GaussianBlur(blur))
    c.alpha_composite(big, (int(x - pad), int(y - pad + dy)))
    c.alpha_composite(im, (int(x), int(y)))


# ------------------------------------------------------------------ icons (white line icons, drawn at 3x)
def icon(kind, s=150, col=(255, 255, 255, 255), w=13):
    ss = 3
    im = Image.new("RGBA", (s * ss, s * ss), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    W = w * ss
    c = s * ss / 2
    r = s * ss * 0.36
    if kind == "globe":
        d.ellipse((c - r, c - r, c + r, c + r), outline=col, width=W)
        d.ellipse((c - r * 0.45, c - r, c + r * 0.45, c + r), outline=col, width=W)
        d.line((c - r, c, c + r, c), fill=col, width=W)
    elif kind == "wallet":
        d.rounded_rectangle((c - r, c - r * 0.75, c + r, c + r * 0.8), r * 0.25, outline=col, width=W)
        d.rounded_rectangle((c + r * 0.2, c - r * 0.2, c + r + W / 2, c + r * 0.3), r * 0.15, outline=col, width=W)
        d.line((c - r * 0.9, c - r * 0.75, c + r * 0.5, c - r * 1.05), fill=col, width=W)
    elif kind == "grid":
        q = r * 0.85
        for dx in (-1, 1):
            for dy in (-1, 1):
                x0, y0 = c + (dx < 0) * -q - (dx > 0) * -W * 0.6, c + (dy < 0) * -q - (dy > 0) * -W * 0.6
                d.rounded_rectangle((x0, y0, x0 + q - W * 0.6, y0 + q - W * 0.6), q * 0.2, outline=col, width=W)
    elif kind == "pill":
        cap = Image.new("RGBA", im.size, (0, 0, 0, 0))
        dc = ImageDraw.Draw(cap)
        dc.rounded_rectangle((c - r * 1.15, c - r * 0.45, c + r * 1.15, c + r * 0.45), r * 0.45, outline=col, width=W)
        dc.line((c, c - r * 0.45, c, c + r * 0.45), fill=col, width=W)
        im = cap.rotate(45, Image.BICUBIC)
    elif kind == "bell":
        body = [(c - r * 0.95, c + r * 0.5)]
        for t in np.linspace(math.pi, 0, 40):
            body.append((c + math.cos(t) * r * 0.7, c - r * 0.15 - math.sin(t) * r * 0.75))
        body = [(c - r * 0.95, c + r * 0.5), (c - r * 0.7, c + r * 0.2), (c - r * 0.7, c - r * 0.15)] + body[1:] + \
            [(c + r * 0.7, c + r * 0.2), (c + r * 0.95, c + r * 0.5), (c - r * 0.95, c + r * 0.5)]
        d.line(body, fill=col, width=W, joint="curve")
        d.arc((c - r * 0.28, c + r * 0.45, c + r * 0.28, c + r * 0.95), 0, 180, fill=col, width=W)
        d.ellipse((c - W * 0.6, c - r * 1.05, c + W * 0.6, c - r * 0.85), fill=col)
    elif kind == "heart":
        pts = [(c + 16 * math.sin(t) ** 3 * r / 16, c - (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) * r / 16 + r * 0.1)
               for t in np.linspace(0, 2 * math.pi, 120)]
        d.line(pts + [pts[0]], fill=col, width=W, joint="curve")
    elif kind == "house":
        d.line([(c - r, c - r * 0.05), (c, c - r * 0.95), (c + r, c - r * 0.05)], fill=col, width=W, joint="curve")
        d.line([(c - r * 0.75, c - r * 0.3), (c - r * 0.75, c + r * 0.9), (c + r * 0.75, c + r * 0.9), (c + r * 0.75, c - r * 0.3)], fill=col, width=W, joint="curve")
        d.rounded_rectangle((c - r * 0.25, c + r * 0.25, c + r * 0.25, c + r * 0.9), r * 0.1, outline=col, width=W)
    elif kind == "gift":
        d.rounded_rectangle((c - r, c - r * 0.3, c + r, c + r * 0.9), r * 0.1, outline=col, width=W)
        d.line((c - r * 1.1, c - r * 0.3, c + r * 1.1, c - r * 0.3), fill=col, width=W)
        d.line((c, c - r * 0.3, c, c + r * 0.9), fill=col, width=W)
        d.ellipse((c - r * 0.6, c - r * 0.8, c - r * 0.05, c - r * 0.3), outline=col, width=W)
        d.ellipse((c + r * 0.05, c - r * 0.8, c + r * 0.6, c - r * 0.3), outline=col, width=W)
    elif kind == "send":
        d.line([(c - r, c + r * 0.1), (c + r, c - r * 0.8), (c + r * 0.1, c + r), (c - r * 0.1, c + r * 0.1), (c - r, c + r * 0.1)], fill=col, width=W, joint="curve")
    return im.resize((s, s), Image.LANCZOS)


def tile(kind, label, style="teal", s=330):
    """Floating feature tile (rounded square) with icon and label below."""
    out = Image.new("RGBA", (s + 80, s + 150), (0, 0, 0, 0))
    d = ImageDraw.Draw(out)
    if style == "teal":
        d.rounded_rectangle((40, 0, 40 + s, s), s * 0.26, fill=(22, 70, 62, 255), outline=GOLD + (230,), width=8)
        ic = icon(kind, int(s * 0.6), WHITE)
    elif style == "gold":
        d.rounded_rectangle((40, 0, 40 + s, s), s * 0.26, fill=GOLD + (255,))
        ic = icon(kind, int(s * 0.6), (20, 40, 36, 255), 14)
    else:  # pink circle
        d.ellipse((40, 0, 40 + s, s), fill=(236, 92, 140, 255))
        ic = icon(kind, int(s * 0.6), WHITE, 14)
    out.alpha_composite(ic, (40 + (s - ic.width) // 2, (s - ic.height) // 2))
    if label:
        txt(out, label, F("b", 92), WHITE, cx=40 + s / 2, baseline=s + 120)
    glow = Image.new("RGBA", out.size, ((236, 92, 140) if style == "pink" else GOLD) + (0,))
    glow.putalpha(out.split()[3].filter(ImageFilter.GaussianBlur(40)).point(lambda v: int(v * (0.35 if style != "teal" else 0.15))))
    res = Image.new("RGBA", out.size, (0, 0, 0, 0))
    res.alpha_composite(glow)
    res.alpha_composite(out)
    return res


# ------------------------------------------------------------------ phone
PW, PHH = 1240, 2560  # phone outer size
BZ = 34                # bezel


def phone(screen):
    sw, sh = PW - 2 * BZ, PHH - 2 * BZ
    ph = Image.new("RGBA", (PW, PHH), (0, 0, 0, 0))
    d = ImageDraw.Draw(ph)
    d.rounded_rectangle((0, 0, PW - 1, PHH - 1), 190, fill=(24, 26, 30, 255))
    d.rounded_rectangle((4, 4, PW - 5, PHH - 5), 186, outline=(90, 96, 104, 255), width=5)
    m = Image.new("L", (sw, sh), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, sw - 1, sh - 1), 160, fill=255)
    scr = screen.resize((sw, sh)) if screen.size != (sw, sh) else screen
    scr = scr.copy()
    scr.putalpha(m)
    ph.alpha_composite(scr, (BZ, BZ))
    d.rounded_rectangle((PW / 2 - 190, BZ + 34, PW / 2 + 190, BZ + 140), 53, fill=(8, 8, 10, 255))  # dynamic island
    return ph


def status(c, dark=False):
    col = WHITE if dark else INK
    txt(c, "9:41", F("b", 64), col, cx=170, baseline=150)  # LTR digits
    x = c.width - 250
    d = ImageDraw.Draw(c)
    for i in range(4):
        d.rounded_rectangle((x + i * 26, 128 - i * 12, x + i * 26 + 16, 150), 4, fill=col)
    d.rounded_rectangle((x + 120, 112, x + 200, 150), 10, outline=col, width=5)
    d.rounded_rectangle((x + 128, 120, x + 180, 142), 5, fill=col)


def small_mark(h, color=None):
    mk = T.extract_mark()
    mk = mk.resize((int(mk.width * h / mk.height), h), Image.LANCZOS)
    if color:
        g = Image.new("RGBA", mk.size, color[:3] + (0,))
        g.putalpha(mk.split()[3])
        mk = g
    return mk


def screen_home():
    sw, sh = PW - 2 * BZ, PHH - 2 * BZ
    c = Image.new("RGBA", (sw, sh), (244, 246, 245, 255))
    d = ImageDraw.Draw(c)
    hero = gradient(sw, 1180, (34, 98, 86), (18, 60, 52), 160)
    c.alpha_composite(hero, (0, 0))
    status(c, dark=True)
    txt(c, "جمعية صناع الأمل", F("b", 66), WHITE, right=sw - 90, baseline=330)
    c.alpha_composite(small_mark(80), (sw - 90 - 600, 262))
    d.rounded_rectangle((70, 262, 150, 342), 18, outline=(255, 255, 255, 200), width=5)
    mk = small_mark(330)
    c.alpha_composite(mk, ((sw - mk.width) // 2, 400))
    fh = F("x", 104)
    w1 = T.draw_line(Image.new("RGBA", (10, 10)), "كُن جزءًا من", fh, cx=0, baseline=0)
    w2 = T.draw_line(Image.new("RGBA", (10, 10)), "الأمل", fh, cx=0, baseline=0)
    a1, a2 = w1[2] - w1[0], w2[2] - w2[0]
    tot = a1 + a2 + 30
    right = sw / 2 + tot / 2
    txt(c, "كُن جزءًا من", fh, WHITE, right=right, baseline=880)
    txt(c, "الأمل", fh, GOLD + (255,), right=right - a1 - 30, baseline=880)
    txt(c, "معًا نصنع الفرق في حياة الناس", F("r", 58), (205, 225, 220, 255), cx=sw / 2, baseline=970)
    # buttons
    d.rounded_rectangle((90, 1040, sw / 2 - 20, 1150), 34, fill=GOLD + (255,))
    txt(c, "تبرّع  ♡", F("x", 64), (30, 36, 30, 255), cx=(90 + sw / 2 - 20) / 2, baseline=1118)
    d.rounded_rectangle((sw / 2 + 20, 1040, sw - 90, 1150), 34, outline=(255, 255, 255, 180), width=5)
    txt(c, "اطلب مساعدة", F("b", 60), WHITE, cx=(sw / 2 + 20 + sw - 90) / 2, baseline=1116)
    d.rounded_rectangle((90, 1200, sw - 90, 1300), 34, fill=WHITE)
    txt(c, "انضم إلينا", F("b", 60), INK, cx=sw / 2, baseline=1272)
    # campaigns
    txt(c, "الحملات الجارية", F("x", 70), INK, right=sw - 90, baseline=1440)
    card = gradient(sw - 180, 380, (245, 166, 35), (214, 110, 20), 0)
    cm = Image.new("L", card.size, 0)
    ImageDraw.Draw(cm).rounded_rectangle((0, 0, card.width - 1, card.height - 1), 46, fill=255)
    card.putalpha(cm)
    c.alpha_composite(card, (90, 1490))
    g = icon("gift", 170, WHITE, 12)
    c.alpha_composite(g, ((sw - 170) // 2, 1490 + 100))
    d.rounded_rectangle((sw - 330, 1520, sw - 120, 1590), 35, fill=(255, 226, 120, 255))
    txt(c, "حملة جارية", F("b", 44), (120, 60, 10, 255), cx=sw - 225, baseline=1570)
    d.rounded_rectangle((90, 1870, sw - 90, 2240), 46, fill=WHITE)
    txt(c, "قفة رمضان", F("x", 70), INK, right=sw - 140, baseline=1990)
    txt(c, "توزيع مواد غذائية على الأسر المحتاجة", F("r", 52), GREY, right=sw - 140, baseline=2080)
    d.rounded_rectangle((140, 2150, sw - 140, 2175), 12, fill=(230, 232, 234, 255))
    d.rounded_rectangle((140 + (sw - 280) * 0.32, 2150, sw - 140, 2175), 12, fill=GOLD + (255,))
    return c


def screen_members():
    sw, sh = PW - 2 * BZ, PHH - 2 * BZ
    c = Image.new("RGBA", (sw, sh), (244, 246, 245, 255))
    d = ImageDraw.Draw(c)
    d.rectangle((0, 0, sw, 400), fill=WHITE)
    status(c)
    txt(c, "فضاء الأعضاء", F("x", 72), INK, right=sw - 190, baseline=330)
    c.alpha_composite(small_mark(80, (36, 104, 92)), (sw - 170, 262))
    b = icon("bell", 90, INK, 12)
    c.alpha_composite(b, (80, 262))
    d.ellipse((140, 255, 180, 295), fill=(230, 60, 70, 255))
    # welcome card
    d.rounded_rectangle((70, 450, sw - 70, 680), 50, fill=WHITE)
    d.ellipse((sw - 250, 490, sw - 100, 640), fill=TEAL + (255,))
    txt(c, "ي", F("x", 90), WHITE, cx=sw - 175, baseline=600)
    txt(c, "مرحبًا بك", F("r", 50), GREY, right=sw - 290, baseline=545)
    txt(c, "ياسين المرابط", F("x", 70), INK, right=sw - 290, baseline=630)
    d.rounded_rectangle((90, 520, 380, 590), 35, fill=(220, 245, 228, 255))
    txt(c, "العضوية سارية", F("b", 42), (30, 130, 70, 255), cx=235, baseline=570)
    # calendar
    d.rounded_rectangle((70, 730, sw - 70, 1460), 50, fill=WHITE)
    txt(c, "نونبر 2026", F("x", 64), INK, right=sw - 130, baseline=830)
    days = ["ح", "ن", "ث", "ر", "خ", "ج", "س"]
    colw = (sw - 220) / 7
    for i, dn in enumerate(days):
        txt(c, dn, F("b", 46), GREY, cx=sw - 110 - colw * (i + 0.5), baseline=920)
    n = 1
    for r_ in range(5):
        for i in range(7):
            if n > 30:
                break
            cx = sw - 110 - colw * (i + 0.5)
            cy = 1000 + r_ * 95
            if n in (26, 28):
                d.ellipse((cx - 42, cy - 42, cx + 42, cy + 42), fill=(TEAL if n == 28 else GOLD) + (255,))
            txt(c, str(n), F("b", 48), WHITE if n in (26, 28) else INK, cx=cx, baseline=cy + 18)
            n += 1
    # activities
    txt(c, "الأنشطة القادمة", F("x", 66), INK, right=sw - 90, baseline=1580)
    for j, (title, sub, col) in enumerate([("توزيع قفة الشتاء", "السبت 28 نونبر · 09:00", (255, 236, 200)),
                                           ("ورشة الإسعافات الأولية", "الأحد 6 دجنبر · 10:00", (236, 228, 255))]):
        y = 1630 + j * 290
        d.rounded_rectangle((70, y, sw - 70, y + 250), 44, fill=WHITE)
        d.rounded_rectangle((sw - 230, y + 55, sw - 100, y + 185), 34, fill=col + (255,))
        c.alpha_composite(icon("gift" if j == 0 else "heart", 90, (200, 140, 30, 255) if j == 0 else (130, 100, 210, 255), 12), (sw - 210, y + 75))
        txt(c, title, F("x", 60), INK, right=sw - 270, baseline=y + 115)
        txt(c, sub, F("r", 46), GREY, right=sw - 270, baseline=y + 195)
        d.rounded_rectangle((110, y + 90, 330, y + 160), 35, fill=TEAL_D + (255,))
        txt(c, "سأحضر", F("b", 46), WHITE, cx=220, baseline=y + 140)
    # tab bar
    d.rectangle((0, sh - 230, sw, sh), fill=WHITE)
    for i, lab in enumerate(["التقويم", "المهام", "طلباتي", "الإشعارات", "القائمة"]):
        cx = sw - (sw / 5) * (i + 0.5)
        txt(c, lab, F("b", 40), TEAL + (255,) if i == 0 else GREY, cx=cx, baseline=sh - 110)
    return c


def screen_form():
    sw, sh = PW - 2 * BZ, PHH - 2 * BZ
    c = Image.new("RGBA", (sw, sh), (246, 247, 247, 255))
    d = ImageDraw.Draw(c)
    d.rectangle((0, 0, sw, 400), fill=WHITE)
    status(c)
    txt(c, "طلب مساعدة", F("x", 72), INK, right=sw - 190, baseline=330)
    c.alpha_composite(small_mark(80, (36, 104, 92)), (sw - 170, 262))
    d.rounded_rectangle((70, 270, 330, 340), 35, fill=(225, 240, 252, 255))
    txt(c, "دقيقتان", F("b", 42), (40, 110, 180, 255), cx=200, baseline=320)
    txt(c, "املأ المعلومات وسنتواصل معك في أقرب وقت", F("r", 50), GREY, right=sw - 90, baseline=520)
    y = 600
    for lab, ph in [("الاسم الكامل", "اكتب اسمك"), ("رقم الهاتف", "06 00 00 00 00"), ("نوع المساعدة", "اختر…"),
                    ("وصف الحالة", "اشرح حاجتك باختصار")]:
        txt(c, lab, F("b", 56), INK, right=sw - 90, baseline=y + 50)
        hh = 300 if lab == "وصف الحالة" else 150
        d.rounded_rectangle((80, y + 85, sw - 80, y + 85 + hh), 34, fill=WHITE, outline=(222, 226, 230, 255), width=4)
        txt(c, ph, F("r", 52), (165, 172, 180, 255), right=sw - 130, baseline=y + 175)
        y += 85 + hh + 70
    d.rounded_rectangle((80, y + 10, sw - 80, y + 170), 44, fill=TEAL_D + (255,))
    txt(c, "إرسال الطلب", F("x", 64), WHITE, cx=sw / 2 + 50, baseline=y + 115)
    c.alpha_composite(icon("send", 80, WHITE, 12), (int(sw / 2 - 230), int(y + 50)))
    return c


def member_card():
    W_, H_ = 1300, 820
    c = gradient(W_, H_, (40, 92, 82), (16, 50, 44), 135)
    m = Image.new("L", (W_, H_), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, W_ - 1, H_ - 1), 60, fill=255)
    big = small_mark(700)
    big.putalpha(big.split()[3].point(lambda v: int(v * 0.07)))
    c.alpha_composite(big, (W_ - 560, 260))
    d = ImageDraw.Draw(c)
    d.rectangle((0, H_ - 34, W_, H_), fill=GOLD + (255,))
    c.alpha_composite(small_mark(110), (W_ - 150, 50))
    txt(c, "جمعية صناع الأمل", F("x", 70), WHITE, right=W_ - 170, baseline=125)
    txt(c, "Association Créateurs d'espoir", F("r", 38), (200, 220, 214, 255), right=W_ - 170, baseline=180, rtl=False) if False else \
        d.text((W_ - 170, 180), "Association Créateurs d'espoir", font=F("r", 38), fill=(200, 220, 214, 255), anchor="rs")
    d.rounded_rectangle((60, 60, 330, 125), 32, fill=(70, 70, 30, 255), outline=GOLD + (255,), width=3)
    txt(c, "بطاقة المنخرط", F("b", 40), GOLD + (255,), cx=195, baseline=108)
    d.rounded_rectangle((W_ - 330, 280, W_ - 110, 500), 36, fill=(248, 236, 200, 255), outline=GOLD + (255,), width=6)
    txt(c, "ي", F("x", 140), TEAL_D + (255,), cx=W_ - 220, baseline=440)
    txt(c, "ياسين المرابط", F("x", 72), WHITE, right=W_ - 370, baseline=370)
    txt(c, "عضو نشيط", F("r", 50), (200, 220, 214, 255), right=W_ - 370, baseline=445)
    d.text((W_ - 370, 545), "MSR-26-000042", font=F("b", 58), fill=GOLD + (255,), anchor="rs")
    txt(c, "صالحة حتى 2027-11-26", F("b", 46), WHITE, right=W_ - 110, baseline=720)
    d.text((70, 760), "amalmakers.kesug.com", font=F("r", 34), fill=(190, 210, 205, 255), anchor="ls")
    q = qrcode.QRCode(border=1, box_size=20)
    q.add_data("https://amalmakers.kesug.com")
    q.make(fit=True)
    qi = q.make_image(fill_color=(16, 50, 44), back_color="white").convert("RGBA").resize((290, 290), Image.NEAREST)
    t = Image.new("RGBA", (340, 340), (0, 0, 0, 0))
    ImageDraw.Draw(t).rounded_rectangle((0, 0, 339, 339), 30, fill=(255, 255, 255, 255))
    t.alpha_composite(qi, (25, 25))
    c.alpha_composite(t, (70, 300))
    c.putalpha(m)
    ImageDraw.Draw(c).rounded_rectangle((2, 2, W_ - 3, H_ - 3), 58, outline=(255, 255, 255, 60), width=4)
    return c.rotate(6, Image.BICUBIC, expand=True)


# ------------------------------------------------------------------ template text + 1-2-3 line
LINE = {1: (390, 390, 390, "L"), 2: (390, 390, 390, "LR"), 3: (390, 390, 390, "R")}  # straight line


def template(c, num, l1, l2, tag):
    yr, yc, yl, arrows = LINE[num]
    k = CW / 900
    ln = Image.new("L", (CW, CH), 0)
    pts = []
    for x in np.linspace(CW + 20, -20, 400):
        t = abs(x - CW / 2) / (CW / 2)
        e = 3 * t * t - 2 * t ** 3
        y = yc + ((yr if x >= CW / 2 else yl) - yc) * e
        pts.append((x, y * k))
    ImageDraw.Draw(ln).line(pts, fill=255, width=9, joint="curve")
    for a, blur in [(0.35, 14), (0.6, 0)]:
        lay = Image.new("RGBA", (CW, CH), GOLD + (0,))
        lay.putalpha((ln.filter(ImageFilter.GaussianBlur(blur)) if blur else ln).point(lambda v, a=a: int(v * a)))
        c.alpha_composite(lay)
    d = ImageDraw.Draw(c)
    cx, cy, r = CW / 2, yc * k, 92
    halo = Image.new("L", (CW, CH), 0)
    ImageDraw.Draw(halo).ellipse((cx - r * 1.6, cy - r * 1.6, cx + r * 1.6, cy + r * 1.6), fill=255)
    hl = Image.new("RGBA", (CW, CH), GOLD + (0,))
    hl.putalpha(halo.filter(ImageFilter.GaussianBlur(40)).point(lambda v: int(v * 0.35)))
    c.alpha_composite(hl)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=GOLD + (255,))
    txt(c, str(num), F("x", 150), (28, 30, 22, 255), cx=cx, baseline=int(cy + 52))
    for side in arrows:
        ax, ay, ar = (0 if side == "L" else CW), (yl if side == "L" else yr) * k, 62
        d.ellipse((ax - ar, ay - ar, ax + ar, ay + ar), fill=(14, 30, 28, 255), outline=GOLD + (230,), width=8)
        hx = ax + (26 if side == "L" else -26)
        d.line([(hx + 14, ay), (hx - 18, ay)], fill=GOLD + (255,), width=8)
        d.line([(hx - 2, ay - 16), (hx - 18, ay), (hx - 2, ay + 16)], fill=GOLD + (255,), width=8, joint="curve")
    mark = T.extract_mark().resize((541 - 212 + 1, 1339 - 902 + 1), Image.LANCZOS)
    a = np.asarray(mark.split()[3], np.float32) / 255
    mark.putalpha(Image.fromarray((np.clip((a - .2) / .6, 0, 1) * 255).astype(np.uint8)))
    c.alpha_composite(mark, (212, 902))
    f2 = F("b", 300)
    x0, _, x1, _ = T.draw_line(Image.new("RGBA", (CW, CH)), l2, f2, cx=CW / 2, baseline=2355)
    bt, bb = int(2355 - 0.27 * 300), int(2355 + 0.09 * 300)
    c.alpha_composite(T.brush_bar(int(x1 - x0) + 105, bb - bt), (int(x0 - 50), bt - 20))
    T.soft_shadow_line(c, l2, f2, opacity=0.3, cx=CW / 2, baseline=2355)
    T.soft_shadow_line(c, l1, F("r", 300), cx=CW / 2, baseline=1938)
    ft = F("r", 143)
    tmp = Image.new("L", (CW, 800))
    ImageDraw.Draw(tmp).text((200, 500), tag, font=ft, fill=255, direction="rtl", language="ar", anchor="ls")
    desc = tmp.getbbox()[3] - 500
    T.soft_shadow_line(c, tag, ft, opacity=0.7, blur=12, right=3195, baseline=5420 - desc)
    d.rectangle((3242, 5283, 3253, 5420), fill=WHITE)


L1, TAG = "منصـــة صنـــاع الأمـــل", "منصة صناع الأمل"
PX, PY = (CW - PW) // 2, 2640


def save(c, name):
    c = c.convert("RGB")
    c.save(os.path.join(OUTD, f"{name}.png"), optimize=True)
    c.resize((1080, 1920), Image.LANCZOS).save(os.path.join(OUTD, f"{name}_1080x1920.png"))
    print("wrote", name)


def build(num):
    c = background(num)
    ph = phone({1: screen_home, 2: screen_members, 3: screen_form}[num]())
    # big faint watermark of the mark, centred behind the phone
    wm = small_mark(2600)
    wm.putalpha(wm.split()[3].point(lambda v: int(v * 0.06)))
    c.alpha_composite(wm, ((CW - wm.width) // 2, PY + PHH // 2 - wm.height // 2))
    # phone glow + shadow
    shadowed(c, ph, PX, PY, blur=70, op=0.6, dy=60)
    if num == 1:
        for (kind, lab, x, y) in [("globe", "الموقع", 2650, 2950), ("wallet", "الخزينة", 2650, 3650),
                                  ("grid", "الإدارة", 280, 2950), ("pill", "الصيدلية", 280, 3650)]:
            t = tile(kind, lab)
            c.alpha_composite(t, (x - 40, y))
        save_args = (1, "منصتنا الرقمية")
    elif num == 2:
        card = member_card()
        shadowed(c, card, 420, 3700, blur=50, op=0.6, dy=50)
        t = tile("bell", None, "gold", 360)
        c.alpha_composite(t, (2600, 3300))
        save_args = (2, "دليل المنخرط")
    else:
        t = tile("heart", None, "pink", 380)
        c.alpha_composite(t, (230, 3350))
        t = tile("house", None, "gold", 380)
        c.alpha_composite(t, (2620, 4000))
        save_args = (3, "طلب المساعدة")
    template(c, save_args[0], L1, save_args[1], TAG)
    save(c, f"{num}_{['', 'digital', 'member_guide', 'help_request'][num]}")


if __name__ == "__main__":
    for n in (1, 2, 3):
        build(n)
