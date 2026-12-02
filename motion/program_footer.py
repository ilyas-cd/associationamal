"""Members' welcome programme: new footer with a Google-Maps QR code and the full written address.
Optional: BUILDING=photo.jpg blends the building photo softly into the blue header.
"""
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

SRC = os.path.join(ROOT, "input", "program", "program_source.jpg")
OUT = os.path.join(ROOT, "thumbnail", "program")
MAPS = "https://maps.app.goo.gl/WMnsyTU2yr4eYenU6"
NAVY = (7, 31, 103)
WHITE = (255, 255, 255, 255)
F = lambda n, s: T.font({"r": "Tajawal-Regular.ttf", "b": "Tajawal-Bold.ttf", "x": "Tajawal-ExtraBold.ttf"}[n], int(s))


def pin(d, x, y, s, col):
    d.ellipse((x - s * 0.5, y - s * 0.95, x + s * 0.5, y + s * 0.05), outline=col, width=int(s * 0.13))
    d.polygon([(x - s * 0.36, y - s * 0.22), (x + s * 0.36, y - s * 0.22), (x, y + s * 0.45)], fill=col)
    d.ellipse((x - s * 0.17, y - s * 0.62, x + s * 0.17, y - s * 0.28), fill=NAVY + (255,))
    d.ellipse((x - s * 0.36, y - s * 0.82, x + s * 0.36, y - s * 0.1), outline=col, width=int(s * 0.12))


def calendar(d, x, y, s, col):
    w = int(s * 0.11)
    d.rounded_rectangle((x - s * 0.5, y - s * 0.75, x + s * 0.5, y + s * 0.2), s * 0.12, outline=col, width=w)
    d.line((x - s * 0.5, y - s * 0.45, x + s * 0.5, y - s * 0.45), fill=col, width=w)
    for dx in (-0.25, 0.25):
        d.line((x + dx * s, y - s * 0.9, x + dx * s, y - s * 0.62), fill=col, width=w)


def main():
    c = Image.open(SRC).convert("RGBA")
    W, H = c.size
    a = np.asarray(c).astype(np.float32)
    # optional: building photo blended into the header (header = rows above the white body)
    b = os.environ.get("BUILDING")
    if b:
        hdr_h = 1060
        ph = Image.open(b).convert("RGB")
        s = max(W / ph.width, hdr_h / ph.height)
        ph = ph.resize((int(ph.width * s), int(ph.height * s)), Image.LANCZOS)
        ph = ph.crop(((ph.width - W) // 2, (ph.height - hdr_h) // 2, (ph.width - W) // 2 + W, (ph.height - hdr_h) // 2 + hdr_h))
        p = np.asarray(ph, np.float32)
        lum = p.mean(2, keepdims=True) / 255
        tint = np.array([20, 60, 150], np.float32) * (0.3 + 0.9 * lum)     # duotone in the header blue
        hdr = a[:hdr_h, :, :3]
        xs = np.linspace(0, 1, W)[None, :, None]
        ys = np.linspace(0, 1, hdr_h)[:, None, None]
        mask = np.clip((xs - 0.0) / 0.55, 0, 1) * 0 + np.clip(1 - np.abs(xs - 0.5) * 0.9, 0, 1)  # soft, centred
        mask *= np.clip((1 - ys) * 2.2, 0, 1) * 0.0 + 1
        op = 0.22 * mask * np.clip((hdr_h - np.arange(hdr_h)[:, None, None]) / 160, 0, 1)
        a[:hdr_h, :, :3] = hdr * (1 - op) + np.maximum(hdr, tint) * op
        c = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA")
    # new footer band
    y0 = 2995
    band = np.zeros((H - y0, W, 3), np.float32)
    t = np.linspace(0, 1, W)[None, :, None]
    band[:] = np.array([5, 34, 104], np.float32) * (1 - t) + np.array([10, 44, 128], np.float32) * t
    ft = Image.fromarray(band.astype(np.uint8)).convert("RGBA")
    c.alpha_composite(ft, (0, y0))
    # soft swirl (the logo mark, faint) on the left of the footer, like the header
    mk = T.extract_mark()
    mk = mk.resize((int(mk.width * 520 / mk.height), 520), Image.LANCZOS)
    mk.putalpha(mk.split()[3].point(lambda v: int(v * 0.10)))
    c.alpha_composite(mk, (W - mk.width + 120, y0 - 40))
    d = ImageDraw.Draw(c)
    # QR (left)
    q = qrcode.QRCode(border=1, box_size=10, error_correction=qrcode.constants.ERROR_CORRECT_H)
    q.add_data(MAPS)
    q.make(fit=True)
    qs = 252
    qi = q.make_image(fill_color=NAVY, back_color="white").convert("RGBA").resize((qs, qs), Image.NEAREST)
    tx, ty, tp = 110, y0 + 34, 16
    d.rounded_rectangle((tx, ty, tx + qs + 2 * tp, ty + qs + 2 * tp), 30, fill=WHITE)
    c.alpha_composite(qi, (tx + tp, ty + tp))
    # centre logo-pin on the QR
    pcx, pcy = tx + tp + qs / 2, ty + tp + qs / 2
    d.ellipse((pcx - 34, pcy - 34, pcx + 34, pcy + 34), fill=WHITE)
    pin(d, pcx, pcy + 12, 46, NAVY + (255,))
    T.draw_line(c, "امسح الرمز", F("b", 40), cx=tx + tp + qs / 2 + 450, baseline=ty + 120, fill=(255, 214, 102, 255))
    T.draw_line(c, "للوصول إلى الموقع", F("r", 38), cx=tx + tp + qs / 2 + 450, baseline=ty + 180, fill=(210, 222, 245, 255))
    d.line((tx + qs + 2 * tp + 40, ty + 150, tx + qs + 2 * tp + 120, ty + 150), fill=(255, 214, 102, 255), width=6)
    d.polygon([(tx + qs + 2 * tp + 30, ty + 150), (tx + qs + 2 * tp + 56, ty + 134), (tx + qs + 2 * tp + 56, ty + 166)],
              fill=(255, 214, 102, 255))
    # written info (right)
    R = W - 110
    calendar(d, R - 30, y0 + 118, 64, WHITE)
    T.draw_line(c, "السبت 5 ديسمبر 2026 — ابتداءً من 14:00", F("x", 60), right=R - 90, baseline=y0 + 112, fill=WHITE)
    pin(d, R - 30, y0 + 222, 64, (255, 214, 102, 255))
    T.draw_line(c, "عمارة سباعي — عمارة التواصل 2، الطابق الرابع", F("b", 50), right=R - 90, baseline=y0 + 212, fill=WHITE)
    T.draw_line(c, "شارع تاويمة، حي أولاد لحسن ندى 36", F("r", 46), right=R - 90, baseline=y0 + 282, fill=(215, 226, 248, 255))
    d.text((R - 90, y0 + 345), "Imm. Sbai — Hay Oulad Lahcen Nada 36, 4ème étage", font=F("r", 36),
           fill=(170, 190, 230, 255), anchor="rs")
    os.makedirs(OUT, exist_ok=True)
    out = c.convert("RGB")
    out.save(os.path.join(OUT, "program_welcome.png"), optimize=True)
    out.save(os.path.join(OUT, "program_welcome.pdf"), resolution=288)
    out.resize((1080, int(H * 1080 / W)), Image.LANCZOS).save(os.path.join(OUT, "program_welcome_1080.png"))
    print("ok")


if __name__ == "__main__":
    main()
