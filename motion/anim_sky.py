"""Animated story «في سماء الأمل… نجمةٌ تنقصنا» — 1080x1920, 30 fps, silent (add the nasheed in Instagram).

Timeline (s): fade in 0-1 · title 0.6-2.1 · constellations draw 2.4-6.4 · dashed path 6.6-7.4 ·
gold star bursts 7.4 · «أنت» 7.8 · message/button/name 8.8-10.3 · hold with gentle pulse to 14.
"""
import math
import os
import subprocess
import sys

os.environ["SKY_S"] = "2"
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ARGS = sys.argv[1:]
sys.argv = sys.argv[:1]
sys.path.insert(0, HERE)
import story_sky as SS  # noqa: E402
import thumbnail as T  # noqa: E402
import ramadan_white as R  # noqa: E402

W2, H2, K, LAY, GOLD = SS.W, SS.H, SS.K, SS.LAY, SS.GOLD
POST = SS.POST
OW, OH, FPS, DUR = 1080, (1350 if POST else 1920), 30, 12.0
CW, CH = int(OW * (0.84 if POST else 0.82)), int(OH * (0.84 if POST else 0.82))
RS = CW / W2  # 2x layout -> card pixels
OUTP = os.path.join(ROOT, "thumbnail", "post_sky_animated.mp4" if POST else "story_sky_animated.mp4")


# ------------------------------------------------------------------ helpers
def ease(x):
    x = min(1.0, max(0.0, x))
    return 1 - (1 - x) ** 3


def back(x, s=1.8):
    x = min(1.0, max(0.0, x)) - 1
    return 1 + (s + 1) * x ** 3 + s * x ** 2


def prog(t, a, d):
    return min(1.0, max(0.0, (t - a) / d))


def down(arr):
    return cv2.resize(arr, (CW, CH), interpolation=cv2.INTER_AREA)


def rgba_down(im):
    return np.asarray(im.resize((CW, CH), Image.LANCZOS), np.float32) / 255


def sprite(r, col, flare=0, strength=1.0):
    """Glow star patch (additive, float RGB) of radius r (card px)."""
    n = int(r * max(14, flare * 1.2) + 6)
    yy, xx = np.mgrid[-n:n + 1, -n:n + 1].astype(np.float32)
    d = np.sqrt(xx ** 2 + yy ** 2)
    core = np.clip(1 - d / r, 0, 1) ** 1.5
    halo = np.exp(-(d / (r * 5)) ** 2) * 0.55 + np.exp(-(d / (r * 14)) ** 2) * 0.22
    a = (core + halo) * np.clip(1 - (d / n) ** 2, 0, 1) ** 2  # fade to zero at the patch edge
    if flare:
        L = r * flare
        fl = np.zeros_like(a)
        cv2.line(fl, (int(n - L), n), (int(n + L), n), 1.0, max(1, int(r / 8)))
        cv2.line(fl, (n, int(n - L)), (n, int(n + L)), 1.0, max(1, int(r / 8)))
        a += cv2.GaussianBlur(fl, (0, 0), 0.7) * 1.4
    return (a * strength)[..., None] * np.array(col, np.float32), n


def add_sprite(img, spr, x, y, k=1.0):
    patch, n = spr
    if k <= 0.01:
        return
    if abs(k - 1) > 0.02:
        sz = max(3, int((2 * n + 1) * k)) | 1
        patch = cv2.resize(patch, (sz, sz), interpolation=cv2.INTER_LINEAR)
        n = sz // 2
    x, y = int(round(x)), int(round(y))
    x0, y0, x1, y1 = max(0, x - n), max(0, y - n), min(CW, x + n + 1), min(CH, y + n + 1)
    if x0 >= x1 or y0 >= y1:
        return
    img[y0:y1, x0:x1] += patch[y0 - (y - n):y1 - (y - n), x0 - (x - n):x1 - (x - n)]


def over(img, layer, alpha=1.0, dy=0.0):
    """Alpha-composite an RGBA float layer (card size) onto img (RGB float 0-255)."""
    if alpha <= 0.005:
        return
    if abs(dy) > 0.5:
        M = np.float32([[1, 0, 0], [0, 1, dy]])
        layer = cv2.warpAffine(layer, M, (CW, CH))
    a = layer[..., 3:4] * alpha
    img[:] = img * (1 - a) + layer[..., :3] * 255 * a


def scaled_layer(layer, k, cx, cy):
    if abs(k - 1) < 0.01:
        return layer
    M = cv2.getRotationMatrix2D((cx, cy), 0, k)
    return cv2.warpAffine(layer, M, (CW, CH), flags=cv2.INTER_LINEAR)


# ------------------------------------------------------------------ static layers (rendered at 2x, then reduced)
print("building layers…", flush=True)
sky2 = SS.sky()
stars2 = SS.stars(np.zeros_like(sky2))
probe = np.full_like(sky2, 255.0)
SS.hills(probe)
hillmask2 = (probe.mean(2) < 200).astype(np.float32)
SS.hills(sky2)
BG = down(sky2)
STARS = down(stars2) * (1 - down(hillmask2))[..., None]
del sky2, stars2, probe
rng = np.random.default_rng(3)
TW1 = cv2.resize(rng.random((CH // 6, CW // 6)).astype(np.float32), (CW, CH), interpolation=cv2.INTER_NEAREST)
TW2 = cv2.resize(rng.random((CH // 6, CW // 6)).astype(np.float32), (CW, CH), interpolation=cv2.INTER_NEAREST)

# constellation geometry (same sampling as the poster)
sc = LAY["sc"] * K
lw = 302 * sc
ox, oy = W2 * 0.41 - lw / 2, H2 * LAY["oy"]
FIGS = []
for k in ["orange", "green", "red", "blue"]:
    a = np.asarray(Image.open(os.path.join(HERE, "parts", f"fig_{k}.png")).split()[3])
    m = (a > 110).astype(np.uint8)
    cnt = max(cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], key=cv2.contourArea)[:, 0, :].astype(np.float32)
    seg = np.sqrt((np.diff(cnt, axis=0, append=cnt[:1]) ** 2).sum(1))
    cum = np.concatenate([[0], np.cumsum(seg)])[:-1]
    idx = [int(np.searchsorted(cum, cum[-1] * i / 7)) for i in range(7)]
    FIGS.append([((ox + cnt[i, 0] * sc) * RS, (oy + cnt[i, 1] * sc) * RS) for i in idx])
srng = np.random.default_rng(12)
PT_SPR = [[sprite((4 + srng.random() * 3) * K * RS, (210, 228, 255), flare=4 if srng.random() < 0.3 else 0, strength=1.1)
           for _ in f] for f in FIGS]
gx, gy = W2 * 0.80 * RS, H2 * LAY["gy"] * RS
allpts = [p for f in FIGS for p in f]
NEAR = sorted(allpts, key=lambda p: (p[0] - gx) ** 2 + (p[1] - gy) ** 2)[:2]
GOLD_SPR = sprite(24 * K * RS, GOLD, flare=7, strength=1.5)


def text_layer(fn):
    im = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
    fn(im)
    return rgba_down(im)


def _mark(c):
    mk = T.extract_mark()
    mk = mk.resize((int(mk.width * 0.62 * K), int(mk.height * 0.62 * K)), Image.LANCZOS)
    a = np.asarray(mk.split()[3], np.float32) / 255
    mk.putalpha(Image.fromarray((np.clip((a - .25) / .55, 0, 1) * 255).astype(np.uint8)))
    c.alpha_composite(mk, (int(140 * K), int(150 * K)))


f2 = T.font("Tajawal-Bold.ttf", int(210 * K))
_x0, _, _x1, _ = T.draw_line(Image.new("RGBA", (W2, H2)), "نجمةٌ تنقصنا", f2, cx=W2 / 2, baseline=int(900 * K))
L_MARK = text_layer(_mark)
L_T1 = text_layer(lambda c: T.draw_line(c, "في سمـــاء الأمـــل", T.font("Tajawal-Regular.ttf", int(170 * K)), cx=W2 / 2,
                                        baseline=int(640 * K), fill=(225, 233, 250, 255)))
L_BAR = text_layer(lambda c: c.alpha_composite(T.brush_bar(int(_x1 - _x0) + int(70 * K), int(0.13 * 210 * K)),
                                               (int(_x0 - 35 * K), int((900 + 0.10 * 210) * K) - 20)))
BAR_X0, BAR_X1 = (_x0 - 35 * K) * RS, (_x1 + 35 * K) * RS
L_T2 = text_layer(lambda c: R.gold_line(c, "نجمةٌ تنقصنا", f2, cx=W2 / 2, baseline=int(900 * K)))
L_ANTA = text_layer(lambda c: R.gold_line(c, "أنت", T.font("Tajawal-ExtraBold.ttf", int(150 * K)), cx=gx / RS,
                                          baseline=int(gy / RS - 190 * K)))
L_MSG = text_layer(lambda c: T.soft_shadow_line(c, "سماؤنا تتلألأ بنا… ونورها يكتمل بك", T.font("Tajawal-Bold.ttf", int(104 * K)),
                                                cx=W2 / 2, baseline=int(LAY["txt"] * K), opacity=0.5))
ft = T.font("Tajawal-ExtraBold.ttf", int(118 * K))
tw = R.text_w("انخرط الآن", ft)
bw, bh = tw + int(320 * K), int(232 * K)
bx0, by0 = (W2 - bw) / 2, int(LAY["btn"] * K)
BTN_C = ((bx0 + bw / 2) * RS, (by0 + bh / 2) * RS)


def _glow(c):
    ImageDraw.Draw(c).rounded_rectangle((bx0, by0, bx0 + bw, by0 + bh), bh // 2, fill=GOLD + (160,))
    c.paste(c.filter(ImageFilter.GaussianBlur(40 * K)))


def _btn(c):
    d = ImageDraw.Draw(c)
    d.rounded_rectangle((bx0, by0, bx0 + bw, by0 + bh), bh // 2, fill=(224, 168, 40, 255))
    T.draw_line(c, "انخرط الآن", ft, cx=W2 / 2 + 45 * K, baseline=int(by0 + bh / 2 + 42 * K), fill=(12, 22, 52, 255))
    ax, ay = bx0 + 95 * K, by0 + bh / 2
    d.line([(ax + 60 * K, ay), (ax, ay)], fill=(12, 22, 52, 255), width=int(16 * K))
    d.line([(ax + 26 * K, ay - 30 * K), (ax, ay), (ax + 26 * K, ay + 30 * K)], fill=(12, 22, 52, 255), width=int(16 * K), joint="curve")


L_GLOW = text_layer(_glow)
L_BTN = text_layer(_btn)
L_NAME = text_layer(lambda c: T.draw_line(c, "جمعية صناع الأمل", T.font("Tajawal-Regular.ttf", int(84 * K)), cx=W2 / 2,
                                          baseline=int(LAY["name"] * K), fill=(170, 185, 215, 255)))

# outer frame: blurred surround + shadow (from the approved still)
src = Image.open(os.path.join(ROOT, "thumbnail", "post_sky.png" if POST else "story_sky.png")).convert("RGB")
bgo = src.resize((OW // 8, OH // 8), Image.LANCZOS).filter(ImageFilter.GaussianBlur(7)).resize((int(OW * 1.3), int(OH * 1.3)), Image.BICUBIC)
bgo = bgo.crop(((bgo.width - OW) // 2, (bgo.height - OH) // 2, (bgo.width - OW) // 2 + OW, (bgo.height - OH) // 2 + OH))
bgo = ImageEnhance.Brightness(bgo).enhance(0.5).convert("RGBA")
f = OW / 2160
CX0, CY0 = (OW - CW) // 2, (OH - CH) // 2
cmask = Image.new("L", (CW, CH), 0)
ImageDraw.Draw(cmask).rounded_rectangle((0, 0, CW - 1, CH - 1), int(70 * f), fill=255)
am = Image.new("L", (OW, OH), 0)
am.paste(cmask, (CX0, CY0))
for i in range(int(14 * f), 0, -1):
    e = Image.new("RGBA", (OW, OH), (6, 12, 30, 0))
    e.putalpha(am)
    bgo.alpha_composite(e, (0, i))
for blur, off, op in [(140, 120, 0.55), (50, 45, 0.6), (14, 14, 0.5)]:
    sh = Image.new("RGBA", (OW, OH), (0, 0, 0, 0))
    sh.putalpha(am.filter(ImageFilter.GaussianBlur(blur * f)).point(lambda v, op=op: int(v * op)))
    big = Image.new("RGBA", (OW, OH), (0, 0, 0, 0))
    big.alpha_composite(sh, (0, int(off * f)))
    bgo.alpha_composite(big)
OUTER = np.asarray(bgo.convert("RGB"), np.float32)
CMASK = (np.asarray(cmask, np.float32) / 255)[..., None]
yy_, xx_ = np.mgrid[0:CH, 0:CW].astype(np.float32)
GLOSS = (np.clip(1 - ((xx_ / CW) * 0.7 + (yy_ / CH) * 1.3), 0, 1) ** 2 * 30 / 255)[..., None]
print("layers ready", flush=True)


# ------------------------------------------------------------------ frame
def frame(t):
    img = BG.copy()
    tw_ = 0.65 + 0.35 * (np.sin(t * 2.3) * 0.5 + 0.5) * TW1 + 0.35 * (np.cos(t * 1.7) * 0.5 + 0.5) * TW2
    img += STARS * tw_[..., None]

    # constellations
    lines = np.zeros((CH, CW), np.float32)
    for fi, pts in enumerate(FIGS):
        p = prog(t, 1.8 + fi * 0.6, 0.6)
        if p <= 0:
            continue
        segs = list(zip(pts, pts[1:] + pts[:1]))
        drawn = p * len(segs)
        for si, (a, b) in enumerate(segs):
            if si >= drawn:
                break
            fr = min(1.0, drawn - si)
            e = (a[0] + (b[0] - a[0]) * fr, a[1] + (b[1] - a[1]) * fr)
            cv2.line(lines, (int(a[0] * 4), int(a[1] * 4)), (int(e[0] * 4), int(e[1] * 4)), 1.0,
                     1, cv2.LINE_AA, shift=2)
        for si, (x, y) in enumerate(pts):
            ap = prog(t, 1.8 + fi * 0.6 + si / len(segs) * 0.6, 0.3)
            if ap > 0:
                add_sprite(img, PT_SPR[fi][si], x, y, back(ap, 2.5) * (1 + 0.08 * math.sin(t * 3 + si)))
    if lines.any():
        img += (cv2.GaussianBlur(lines, (0, 0), 0.5) * 0.5 + cv2.GaussianBlur(lines, (0, 0), 1.7) * 0.2)[..., None] \
            * np.array([150, 195, 255], np.float32)

    # dashed gold path to the star
    p = prog(t, 4.3, 0.6)
    if p > 0:
        dl = np.zeros((CH, CW), np.float32)
        for a in NEAR:
            L = math.hypot(gx - a[0], gy - a[1])
            step, dash = 34 * K * RS, 16 * K * RS
            s = 0.0
            while s < L * ease(p):
                e = min(L * ease(p), s + dash)
                q0 = (a[0] + (gx - a[0]) * s / L, a[1] + (gy - a[1]) * s / L)
                q1 = (a[0] + (gx - a[0]) * e / L, a[1] + (gy - a[1]) * e / L)
                cv2.line(dl, (int(q0[0] * 4), int(q0[1] * 4)), (int(q1[0] * 4), int(q1[1] * 4)), 1.0,
                         1, cv2.LINE_AA, shift=2)
                s += step
        img += cv2.GaussianBlur(dl, (0, 0), 0.6)[..., None] * np.array(GOLD, np.float32) * 0.8

    # gold star burst
    p = prog(t, 5.0, 0.5)
    if p > 0:
        k = back(p, 3.0) * (1 + 0.07 * math.sin((t - 5.5) * 3.2) * (t > 5.5))
        add_sprite(img, GOLD_SPR, gx, gy, k)
        fl = prog(t, 5.0, 0.9)  # expanding light ring
        if fl < 1:
            ring = np.zeros((CH, CW), np.float32)
            cv2.circle(ring, (int(gx), int(gy)), int(10 + 170 * ease(fl)), 1.0, 3, cv2.LINE_AA)
            img += cv2.GaussianBlur(ring, (0, 0), 3)[..., None] * np.array(GOLD, np.float32) * (1 - fl) * 1.2
            img += (1 - fl) ** 3 * 40 * np.exp(-(((xx_ - gx) ** 2 + (yy_ - gy) ** 2) / (160 ** 2)))[..., None]

    # texts
    over(img, L_MARK, ease(prog(t, 0.4, 0.5)))
    p = prog(t, 0.6, 0.6)
    over(img, L_T1, ease(p), dy=(1 - ease(p)) * 20)
    p = prog(t, 1.0, 0.5)
    if p > 0:  # bar wipes right-to-left
        bar = L_BAR.copy()
        cut = BAR_X1 - (BAR_X1 - BAR_X0) * ease(p)
        bar[:, :int(max(0, cut)), 3] = 0
        over(img, bar)
    p = prog(t, 1.1, 0.6)
    over(img, L_T2, ease(p), dy=(1 - ease(p)) * 24)
    p = prog(t, 5.3, 0.5)
    over(img, L_ANTA, ease(p), dy=(1 - ease(p)) * 18)
    p = prog(t, 6.0, 0.5)
    over(img, L_MSG, ease(p), dy=(1 - ease(p)) * 22)
    p = prog(t, 6.5, 0.45)
    if p > 0:
        k = back(p, 2.2) * (1 + 0.025 * math.sin((t - 7.0) * 4.0) * (t > 7.0))
        pulse = 0.6 + 0.4 * (math.sin((t - 7.0) * 4.0) * 0.5 + 0.5) if t > 7.0 else 1.0
        over(img, scaled_layer(L_GLOW, k, *BTN_C), min(1, p * 2) * pulse)
        over(img, scaled_layer(L_BTN, k, *BTN_C), min(1, p * 2))
    p = prog(t, 6.9, 0.5)
    over(img, L_NAME, ease(p))

    img = img + GLOSS * 255 * (1 - img / 255)
    img = np.clip(img, 0, 255)
    out = OUTER.copy()
    region = out[CY0:CY0 + CH, CX0:CX0 + CW]
    out[CY0:CY0 + CH, CX0:CX0 + CW] = img * CMASK + region * (1 - CMASK)
    out *= ease(prog(t, 0.0, 0.8)) ** 0.8 * (1 - ease(prog(t, DUR - 0.6, 0.6)) * 0.0)  # fade in from black
    return np.clip(out, 0, 255).astype(np.uint8)


def main():
    if ARGS and ARGS[0] == "still":
        for t in ARGS[1:]:
            Image.fromarray(frame(float(t))).resize((360, 640)).save(f"/tmp/claude-0/-home-user-associationamal/f382f3a6-7b0f-5c97-ae1c-f429a13a1472/scratchpad/f_{t}.png")
        return
    n = int(DUR * FPS)
    enc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{OW}x{OH}",
                            "-r", str(FPS), "-i", "-", "-i", os.path.join(ROOT, "thumbnail", "story_sky_audio.wav"),
                            "-c:v", "libx264", "-preset", "slow", "-crf", "15", "-pix_fmt", "yuv420p",
                            "-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart", OUTP], stdin=subprocess.PIPE)
    for i in range(n):
        enc.stdin.write(frame(i / FPS).tobytes())
        if i % 60 == 0:
            print(f"{i / FPS:4.1f}s", flush=True)
    enc.stdin.close()
    enc.wait()
    print("wrote", OUTP)


if __name__ == "__main__":
    main()
