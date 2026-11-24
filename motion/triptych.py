"""Instagram 3-post panorama (each post 1080x1440, 3:4 = exactly what the profile grid shows).

Right  : «هذا الكرسي ينتظرك»   (invitation)
Middle : «بطاقتك تنتظرك»       (new e-card with QR)
Left   : «قبل وبعد انخراطك»    (the change)
One continuous dark studio, one floor line and a gold dashed path that runs through all three.
Rendered at 2x (6480x2880) then split.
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

S = 2
PW, PH = 1080 * S, 1440 * S
W, H = PW * 3, PH
FLOOR = 2330
GOLD = (226, 170, 40)
OUTD = os.path.join(ROOT, "thumbnail", "triptych")
os.makedirs(OUTD, exist_ok=True)
QR_URL = os.environ.get("QR_URL", "https://amalmakers.kesug.com")
U = "/root/.claude/uploads/f382f3a6-7b0f-5c97-ae1c-f429a13a1472/"


# ------------------------------------------------------------------ background
def studio():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    t = np.clip(yy / FLOOR, 0, 1)[..., None]
    wall = np.array([24, 29, 28], np.float32) * (1 - t) + np.array([56, 64, 60], np.float32) * t
    floor = np.array([38, 44, 41], np.float32) + 10 * np.clip((yy - FLOOR) / 500, 0, 1)[..., None]
    k = np.clip((yy - FLOOR + 30) / 60, 0, 1)[..., None]
    bg = wall * (1 - k) + floor * k
    light = np.zeros((H, W), np.float32)
    for i in range(3):  # one soft spotlight per post, centred on its object
        cx = PW * (2 - i) + PW / 2
        d = np.sqrt(((xx - cx) / 1150) ** 2 + ((yy - 1750) / 1500) ** 2)
        light = np.maximum(light, np.clip(1 - d, 0, 1) ** 1.6)
    bg *= (0.7 + 0.55 * light)[..., None]
    v = np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H * 0.55) / (H * 0.9)) ** 2)
    bg *= (1 - 0.3 * np.clip(v, 0, 1) ** 2)[..., None]
    bg += np.random.default_rng(2).normal(0, 2.2, (H, W))[..., None]
    return Image.fromarray(np.clip(bg, 0, 255).astype(np.uint8)).convert("RGBA")


def floor_shadow(c, cx, rx, ry=70, a=0.6, y=FLOOR + 40):
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).ellipse((cx - rx, y - ry, cx + rx, y + ry), fill=255)
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sh.putalpha(m.filter(ImageFilter.GaussianBlur(55)).point(lambda v: int(v * a)))
    c.alpha_composite(sh)


# ------------------------------------------------------------------ objects
def chair(c, cx):
    """Wooden stool (Ghaith studio style), drawn at 3x and downsampled."""
    ss = 3
    w, h = 1100 * ss, 1500 * ss
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    wood_d, wood_m, wood_l = (74, 46, 28), (122, 80, 48), (168, 118, 74)
    sx, sy, srx, sry, th = w / 2, 330 * ss, 440 * ss, 120 * ss, 70 * ss
    # legs (back leg first), tapered
    def leg(x0, x1, y1, col, wtop=46, wbot=30):
        d.polygon([(x0 - wtop * ss / 2, sy + th * 0.6), (x0 + wtop * ss / 2, sy + th * 0.6),
                   (x1 + wbot * ss / 2, y1), (x1 - wbot * ss / 2, y1)], fill=col)
    leg(sx, sx + 10 * ss, sy + 1020 * ss, wood_d)
    # ring stretcher
    d.ellipse((sx - 330 * ss, sy + 600 * ss, sx + 330 * ss, sy + 700 * ss), outline=wood_d, width=26 * ss)
    leg(sx - 300 * ss, sx - 400 * ss, sy + 1080 * ss, wood_m)
    leg(sx + 300 * ss, sx + 400 * ss, sy + 1080 * ss, wood_m)
    # seat: side band + top
    d.ellipse((sx - srx, sy - sry + th, sx + srx, sy + sry + th), fill=wood_d)
    d.rectangle((sx - srx, sy, sx + srx, sy + th), fill=wood_d)
    d.ellipse((sx - srx, sy - sry, sx + srx, sy + sry), fill=wood_m)
    im = im.resize((w // ss, h // ss), Image.LANCZOS)
    # wood grain + top highlight on the seat
    arr = np.asarray(im).astype(np.float32)
    hh, ww = arr.shape[:2]
    yy, xx = np.mgrid[0:hh, 0:ww].astype(np.float32)
    grain = (np.sin(xx / 9 + np.sin(yy / 40) * 3) * 0.5 + 0.5) * 10
    seat_top = ((((xx - ww / 2) / (srx / ss)) ** 2 + ((yy - sy / ss) / (sry / ss)) ** 2) < 1)
    hl = np.clip(1 - np.sqrt(((xx - ww / 2 + 120) / 330) ** 2 + ((yy - sy / ss + 40) / 90) ** 2), 0, 1)
    arr[..., :3] += (grain[..., None] - 5) * (arr[..., 3:4] > 0)
    arr[..., :3] += (np.array(wood_l) - np.array(wood_m)) * (hl * seat_top)[..., None] * 0.9
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    floor_shadow(c, cx, 480, 75, 0.7)
    c.alpha_composite(im, (int(cx - ww / 2), int(FLOOR + 40 - (sy / ss + 1080))))
    # a soft gold glow on the seat: "reserved for you"
    g = Image.new("RGBA", (W, H), GOLD + (0,))
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).ellipse((cx - 360, FLOOR + 40 - 1080 - 120, cx + 360, FLOOR + 40 - 1080 + 60), fill=255)
    g.putalpha(m.filter(ImageFilter.GaussianBlur(90)).point(lambda v: int(v * 0.35)))
    c.alpha_composite(g)


def card(c, cx):
    face = A.card_face(2500, 1576)
    # QR on the card (bottom-left), white tile
    q = qrcode.QRCode(border=1, box_size=20, error_correction=qrcode.constants.ERROR_CORRECT_M)
    q.add_data(QR_URL)
    q.make(fit=True)
    qi = q.make_image(fill_color=(12, 62, 120), back_color="white").convert("RGBA").resize((470, 470), Image.NEAREST)
    tile = Image.new("RGBA", (530, 530), (0, 0, 0, 0))
    ImageDraw.Draw(tile).rounded_rectangle((0, 0, 529, 529), 46, fill=(255, 255, 255, 255))
    tile.alpha_composite(qi, (30, 30))
    face.alpha_composite(tile, (150, 900))
    T.draw_line(face, "امسح للتحقق", T.font("Tajawal-Regular.ttf", 54), cx=415, baseline=1500, fill=(215, 232, 245, 255))
    # perspective tilt (like the member-card thumbnail)
    Wf, Hf = face.size
    cy = 1700
    s = 0.58
    dst = [(cx - 1350 * s, cy - 640 * s), (cx + 1260 * s, cy - 860 * s), (cx + 1380 * s, cy + 600 * s), (cx - 1230 * s, cy + 800 * s)]
    co = A.perspective_coeffs([(0, 0), (Wf, 0), (Wf, Hf), (0, Hf)], dst)
    warped = face.transform((W, H), Image.PERSPECTIVE, co, Image.BICUBIC)
    a = warped.split()[3]
    gl = Image.new("RGBA", (W, H), (90, 170, 240, 0))
    gl.putalpha(a.filter(ImageFilter.GaussianBlur(120)).point(lambda v: int(v * 0.45)))
    c.alpha_composite(gl)
    floor_shadow(c, cx, 520, 60, 0.55)
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sh.putalpha(a.filter(ImageFilter.GaussianBlur(50)).point(lambda v: int(v * 0.6)))
    c.alpha_composite(sh, (0, 80))
    c.alpha_composite(warped)
    d = ImageDraw.Draw(c)
    for sx, sy, r in [(cx + 600, cy - 470, 34), (cx - 640, cy + 430, 26), (cx + 690, cy + 220, 20)]:
        pts = [(sx + r * math.cos(math.radians(k * 45)) * (1 if k % 2 == 0 else 0.25),
                sy + r * math.sin(math.radians(k * 45)) * (1 if k % 2 == 0 else 0.25)) for k in range(8)]
        d.polygon(pts, fill=(255, 255, 255, 230))


def before_after(c, cx):
    """One real activity photo, split: right half grey & dim = before, left half vivid = after."""
    src = np.array(Image.open(U + "8f3f250e-image.png").convert("RGB"))[2650:5150, 150:3250]
    fw, fh = 1640, 1300
    s = max(fw / src.shape[1], fh / src.shape[0])
    ph = cv2.resize(src, (int(src.shape[1] * s), int(src.shape[0] * s)), interpolation=cv2.INTER_AREA)
    y0 = (ph.shape[0] - fh) // 2
    x0 = (ph.shape[1] - fw) // 2
    ph = ph[y0:y0 + fh, x0:x0 + fw].astype(np.float32)
    gray = ph.mean(2, keepdims=True)
    before = (ph * 0.1 + gray * 0.9) * 0.55
    before = cv2.GaussianBlur(before, (0, 0), 3)
    after = np.clip((ph - 128) * 1.08 + 128 + 6, 0, 255)
    xx = np.arange(fw)[None, :, None]
    yy = np.arange(fh)[:, None, None]
    split = fw / 2 + (yy - fh / 2) * 0.18  # slightly slanted divider
    mix = np.clip((xx - split + 6) / 12, 0, 1)  # 1 = right side (before)
    img = before * mix + after * (1 - mix)
    img = Image.fromarray(img.astype(np.uint8)).convert("RGBA")
    m = Image.new("L", (fw, fh), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, fw - 1, fh - 1), 70, fill=255)
    img.putalpha(m)
    d = ImageDraw.Draw(img)
    d.line([(fw / 2 - fh / 2 * 0.18, 0), (fw / 2 + fh / 2 * 0.18, fh)], fill=(255, 255, 255, 255), width=10)
    hx, hy = fw / 2, fh / 2
    d.ellipse((hx - 70, hy - 70, hx + 70, hy + 70), fill=(255, 255, 255, 255))
    for sgn in (-1, 1):
        d.polygon([(hx + sgn * 16, hy - 26), (hx + sgn * 46, hy), (hx + sgn * 16, hy + 26)], fill=(12, 62, 120, 255))
    # labels
    for txt, lx, col in [("قبل", fw * 0.78, (230, 230, 230, 255)), ("بعد", fw * 0.2, (255, 255, 255, 255))]:
        lab = Image.new("RGBA", (fw, fh), (0, 0, 0, 0))
        tb = T.draw_line(lab, txt, T.font("Tajawal-Bold.ttf", 96), cx=lx, baseline=fh - 80, fill=col)
        pill = Image.new("RGBA", (fw, fh), (0, 0, 0, 0))
        ImageDraw.Draw(pill).rounded_rectangle((tb[0] - 50, tb[1] - 30, tb[2] + 50, tb[3] + 40), 60,
                                              fill=(0, 0, 0, 110) if txt == "قبل" else GOLD + (235,))
        img.alpha_composite(pill)
        img.alpha_composite(lab)
    ox, oy = int(cx - fw / 2), 1050
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    big = Image.new("L", (W, H), 0)
    big.paste(m, (ox, oy))
    sh.putalpha(big.filter(ImageFilter.GaussianBlur(60)).point(lambda v: int(v * 0.65)))
    c.alpha_composite(sh, (0, 60))
    floor_shadow(c, cx, 700, 60, 0.5)
    c.alpha_composite(img, (ox, oy))


# ------------------------------------------------------------------ texts & connector
def titles(c, i, l1, l2):
    px = PW * (2 - i)
    panel = Image.new("RGBA", (PW, PH), (0, 0, 0, 0))
    size2 = 200
    while size2 > 140 and _w(l2, T.font("Tajawal-Bold.ttf", size2)) > PW - 380:
        size2 -= 5
    f2 = T.font("Tajawal-Bold.ttf", size2)
    x0, _, x1, _ = T.draw_line(Image.new("RGBA", (PW, PH)), l2, f2, cx=PW / 2, baseline=780)
    bt, bb = int(780 - 0.27 * size2), int(780 + 0.09 * size2)
    panel.alpha_composite(T.brush_bar(int(x1 - x0) + 70, bb - bt), (int(x0 - 35), bt - 20))
    T.soft_shadow_line(panel, l2, f2, opacity=0.3, cx=PW / 2, baseline=780)
    T.soft_shadow_line(panel, l1, T.font("Tajawal-Regular.ttf", 190), cx=PW / 2, baseline=560)
    mk = T.extract_mark()
    mk = mk.resize((int(mk.width * 0.62), int(mk.height * 0.62)), Image.LANCZOS)
    a = np.asarray(mk.split()[3], np.float32) / 255
    mk.putalpha(Image.fromarray((np.clip((a - 0.25) / 0.55, 0, 1) * 255).astype(np.uint8)))
    panel.alpha_composite(mk, (150, 150))
    c.alpha_composite(panel, (px, 0))


def _w(text, f):
    tmp = Image.new("L", (PW * 2, 600))
    ImageDraw.Draw(tmp).text((50, 400), text, font=f, fill=255, direction="rtl", language="ar", anchor="ls")
    b = tmp.getbbox()
    return b[2] - b[0]


def gold_path(c):
    """Dashed gold path on the floor, flowing from the chair (right) through the card to the result (left)."""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    xs = np.linspace(W - 120, 120, 900)
    ys = FLOOR + 260 + 70 * np.sin((xs / W) * math.pi * 3)
    pts = list(zip(xs, ys))
    for k in range(0, len(pts) - 1, 14):
        d.line(pts[k:k + 8], fill=GOLD + (235,), width=12)
    c.alpha_composite(layer.filter(ImageFilter.GaussianBlur(0.6)))
    # small arrow at the left end
    x, y = pts[-1]
    d2 = ImageDraw.Draw(c)
    d2.polygon([(x - 10, y), (x + 40, y - 26), (x + 40, y + 26)], fill=GOLD + (255,))


def bottom_text(c, i, txt):
    px = PW * (2 - i)
    T.soft_shadow_line(c, txt, T.font("Tajawal-Regular.ttf", 92), cx=px + PW / 2, baseline=2760, opacity=0.4)


def main():
    c = studio()
    chair(c, PW * 2 + PW / 2)
    card(c, PW + PW / 2)
    before_after(c, PW / 2)
    gold_path(c)
    titles(c, 0, "مقعـــد محجـــوز", "هذا الكرسي ينتظرك")
    titles(c, 1, "العهـــد الجديـــد", "بطاقتك تنتظرك")
    titles(c, 2, "انخـــرط معنـــا", "قبل وبعد انخراطك")
    bottom_text(c, 0, "مكانك بيننا… ينتظر أن تجلس عليه")
    bottom_text(c, 1, "بطاقة المنخرط الإلكترونية برمز QR")
    bottom_text(c, 2, "خطوة واحدة تصنع الفرق")
    full = c.convert("RGB")
    full.resize((W // S, H // S), Image.LANCZOS).save(os.path.join(OUTD, "panorama_3240x1440.jpg"), quality=93)
    names = {0: "3_right_chair", 1: "2_middle_card", 2: "1_left_before_after"}
    for i in range(3):
        px = PW * (2 - i)
        full.crop((px, 0, px + PW, PH)).resize((1080, 1440), Image.LANCZOS).save(
            os.path.join(OUTD, f"{names[i]}_1080x1440.jpg"), quality=95)
    print("ok")


if __name__ == "__main__":
    main()
