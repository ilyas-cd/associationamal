"""«من الحلم… إلى بداية جديدة» — documentary reportage for جمعية صناع الأمل.

Stage 1 (this file): timeline -> per-shot renders -> concat -> text overlays -> timeline.json for the audio stage.
python3 motion/reportage/build.py [--only-timeline] [--preview]
"""
import json
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.dirname(HERE))
sys_argv = sys.argv[:]
sys.argv = sys.argv[:1]
import thumbnail as T  # noqa: E402

SRC = os.path.join(ROOT, "input", "reportage")
WORK = os.path.join(ROOT, "input", "reportage_work")
OUT = os.path.join(WORK, "build")
os.makedirs(os.path.join(OUT, "shots"), exist_ok=True)
os.makedirs(os.path.join(OUT, "txt"), exist_ok=True)
W, H, FPS = 1920, 1080, 30
PREVIEW = "--preview" in sys_argv
IV = {n: os.path.join(SRC, "interviws", f"{n}.mp4") for n in ["aicha", "amina", "aymane", "elyoubi", "morad"]}
BR = os.path.join(SRC, "other zawaya of interviews and beach footage and kawalis")
OLD = os.path.join(WORK, "old")
B = lambda n: os.path.join(BR, f"{n}.MOV")
O = lambda k: os.path.join(OLD, f"o{k:02d}.mp4")
IVX = os.path.join(BR, "IMG_4344.MOV")      # new-era group interview
IVA = os.path.join(BR, "IMG_4329.MOV")      # aymane wide
GOLD = (236, 184, 60)
F = lambda n, s: T.font({"r": "Tajawal-Regular.ttf", "b": "Tajawal-Bold.ttf", "x": "Tajawal-ExtraBold.ttf"}[n], int(s))

GRADES = {
    "dark": "hue=s=0,eq=brightness=-0.07:contrast=1.25:gamma=0.9,vignette=angle=PI/2.6",
    "nost": "eq=saturation=0.85:contrast=1.05:gamma=1.02,colorbalance=rs=0.06:gs=0.02:bs=-0.06:rh=0.04:bh=-0.05,vignette=angle=PI/4.5,noise=alls=5:allf=t",
    "cold": "eq=saturation=0.55:contrast=1.08:brightness=-0.035,colorbalance=rs=-0.07:bs=0.09:rm=-0.03:bm=0.05,vignette=angle=PI/4",
    "neutral": "eq=contrast=1.04:saturation=1.06,vignette=angle=PI/5",
    "warm": "eq=saturation=1.14:contrast=1.06,colorbalance=rs=0.05:rm=0.04:bs=-0.05:bm=-0.03,vignette=angle=PI/5",
    "beach": "eq=contrast=1.08:saturation=0.9:gamma=1.15:brightness=0.025,colorbalance=bs=0.06:bm=0.03:rs=-0.02,vignette=angle=PI/4",
}


# ------------------------------------------------------------------ timeline model
class TL:
    def __init__(self):
        self.v = []      # video shots
        self.a = []      # dialog events
        self.txt = []    # text overlays (png, t0, t1)
        self.amb = []    # ambience events (file, ss, at, dur, gain)
        self.sfx = []    # (name, at, gain)
        self.sections = []
        self.vo = []
        self.t = 0.0

    def shot(self, kind, dur, **kw):
        s = dict(kind=kind, at=round(self.t, 3), dur=round(dur, 3), **kw)
        if kind == "h" and s.get("src") in IV.values():
            s.setdefault("frame", (1.34, 0.5, 0.36))
        elif kind == "h" and s.get("src") == IVX:
            s.setdefault("frame", (1.12, 0.5, 0.35))
        self.v.append(s)
        self.t += dur
        return s

    def dialog(self, who, src, ss, dur, at=None, subs=(), echo=None, gain=1.0):
        e = dict(who=who, src=src, ss=ss, dur=dur, at=round(self.t if at is None else at, 3), subs=list(subs), echo=echo, gain=gain)
        self.a.append(e)
        return e

    def sync_iv(self, e, dur, kind="h", grade="neutral", **kw):
        """Interview picture locked to its dialog event; long takes alternate a medium and a close 'second camera'."""
        z = kw.pop("zoom", (1.0, 1.04))
        fade = kw.pop("fade", (0, 0))
        close = {"h": (1.78, 0.5, 0.27), "ely": (1.4, 0.5, 0.3)}[kind] if (kind == "ely" or e["src"] in IV.values()) else (1.4, 0.5, 0.3)
        parts = [dur] if dur < 5.0 else [dur / round(dur / 3.4)] * int(round(dur / 3.4))
        for j, d in enumerate(parts):
            ss = e["ss"] + (self.t - e["at"])
            extra = {}
            if j % 2 == 1:
                extra["frame"] = close
            fd = (fade[0] if j == 0 else 0, fade[1] if j == len(parts) - 1 else 0)
            self.shot(kind, d, src=e["src"], ss=round(ss, 3), grade=grade, zoom=(z[0], z[0] + (z[1] - z[0]) * 0.6) if j % 2 == 0 else (1.0, 1.02),
                      fade=fd, **extra, **kw)

    def section(self, name):
        self.sections.append((name, round(self.t, 3)))


# ------------------------------------------------------------------ text pngs
_txt_id = [0]


def png(draw_fn, name=None):
    _txt_id[0] += 1
    p = os.path.join(OUT, "txt", f"{_txt_id[0]:03d}_{name or 't'}.png")
    c = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw_fn(c)
    c.save(p)
    return p


def shadow_text(c, text, f, fill=(255, 255, 255, 255), op=0.75, blur=10, **kw):
    T.soft_shadow_line(c, text, f, opacity=op, blur=blur, fill=fill, **kw)


def wrap(text, f, maxw):
    words, lines, cur = text.split(), [], ""
    for w in words:
        test = (cur + " " + w).strip()
        b = T.draw_line(Image.new("RGBA", (10, 10)), test, f, cx=0, baseline=0)
        if b[2] - b[0] > maxw and cur:
            lines.append(cur)
            cur = w
        else:
            cur = test
    lines.append(cur)
    return lines


def sub_png(text, big=False):
    f = F("b", 66 if big else 54)
    lines = wrap(text, f, 1500)
    lh = 86 if big else 70
    base = (H - 120) if not big else (H - 170)

    def d(c):
        for i, ln in enumerate(lines):
            y = base - (len(lines) - 1 - i) * lh
            shadow_text(c, ln, f, cx=W / 2, baseline=int(y), op=0.9, blur=12)
    return png(d, "sub")


def name_png(name, role="عضو في جمعية صناع الأمل"):
    def d(c):
        x = W - 120
        dd = ImageDraw.Draw(c)
        dd.rectangle((x + 18, 842, x + 24, 942), fill=GOLD + (255,))
        shadow_text(c, name, F("x", 56), right=x, baseline=890, op=0.8)
        T.soft_shadow_line(c, role, F("r", 34), right=x, baseline=935, opacity=0.8, fill=GOLD + (255,))
    return png(d, "name")


def chapter_png(num, title):
    def d(c):
        shadow_text(c, num, F("r", 40), right=W - 120, baseline=150, op=0.7, fill=(230, 230, 230, 255))
        f2 = F("x", 74)
        x0, _, x1, _ = T.draw_line(Image.new("RGBA", (W, H)), title, f2, right=W - 120, baseline=240)
        c.alpha_composite(T.brush_bar(int(x1 - x0) + 40, 26), (int(x0 - 20), 240 + 6 - 20))
        shadow_text(c, title, f2, right=W - 120, baseline=240, op=0.6)
    return png(d, "chap")


def center_png(l1=None, l2=None, l3=None, s1=70, s2=120, y=560, gold2=False, ltr1=False, ltr2=False):
    def d(c):
        if l1:
            shadow_text(c, l1, F("r", s1), cx=W / 2, baseline=y - (s2 * 0.95 if l2 else 0), op=0.85, ltr=ltr1)
        if l2:
            shadow_text(c, l2, F("x", s2), cx=W / 2, baseline=y + (s2 * 0.25 if l1 else 0), op=0.85,
                        fill=(GOLD + (255,)) if gold2 else (255, 255, 255, 255), ltr=ltr2)
        if l3:
            shadow_text(c, l3, F("r", 40), cx=W / 2, baseline=y + s2 * 0.25 + 90, op=0.85, fill=(220, 225, 230, 255))
    return png(d, "center")


def word_png(word):
    def d(c):
        f = F("x", 150)
        T.soft_shadow_line(c, word, f, cx=W / 2, baseline=H // 2 + 60, opacity=0.9, blur=24, fill=GOLD + (255,))
    return png(d, "word")


def number_png(num, label):
    def d(c):
        dim = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(dim).ellipse((W / 2 - 700, H / 2 - 360, W / 2 + 700, H / 2 + 360), fill=(0, 0, 0, 150))
        c.alpha_composite(dim.filter(ImageFilter.GaussianBlur(120)))
        c.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, 0)))
        fnum = F("x", 230)
        bb = T.draw_line(Image.new("RGBA", (W, H)), num, fnum, cx=W / 2, baseline=600)
        T.soft_shadow_line(c, num, fnum, cx=W / 2, baseline=600, opacity=0.6, blur=20, fill=GOLD + (255,))
        shadow_text(c, label, F("b", 72), cx=W / 2, baseline=720, op=0.8)
    return png(d, "num")


def title_png():
    def d(c):
        mk = T.extract_mark()
        mk = mk.resize((int(mk.width * 190 / mk.height), 190), Image.LANCZOS)
        a = np.asarray(mk.split()[3], np.float32) / 255
        mk.putalpha(Image.fromarray((np.clip((a - .2) / .6, 0, 1) * 255).astype(np.uint8)))
        c.alpha_composite(mk, ((W - mk.width) // 2, 240))
        shadow_text(c, "من الحلـــم…", F("r", 92), cx=W / 2, baseline=600, op=0.6)
        f2 = F("x", 132)
        x0, _, x1, _ = T.draw_line(Image.new("RGBA", (W, H)), "إلى بداية جديدة", f2, cx=W / 2, baseline=770)
        c.alpha_composite(T.brush_bar(int(x1 - x0) + 60, 40), (int(x0 - 30), int(770 - 0.27 * 132) - 20))
        shadow_text(c, "إلى بداية جديدة", f2, cx=W / 2, baseline=770, op=0.5)
        T.draw_line(c, "جمعية صناع الأمل", F("r", 36), cx=W / 2, baseline=880,
                    fill=(200, 205, 210, 255))
    return png(d, "title")


def endcard_png():
    def d(c):
        logo = Image.open(os.path.join(ROOT, "brand", "assets", "logo.png")).convert("RGBA")
        # white version of the full logo
        a = logo.split()[3]
        wl = Image.new("RGBA", logo.size, (255, 255, 255, 0))
        wl.putalpha(a)
        wl = wl.resize((int(logo.width * 1.6), int(logo.height * 1.6)), Image.LANCZOS)
        c.alpha_composite(wl, ((W - wl.width) // 2, 250))
        shadow_text(c, "والحكاية… مستمرة", F("b", 64), cx=W / 2, baseline=760, op=0.7, fill=GOLD + (255,))
        T.draw_line(c, "03 . 02 . 2025   —   05 . 11 . 2026", F("r", 40), cx=W / 2, baseline=840, fill=(210, 215, 220, 255), ltr=True)
        T.draw_line(c, "amalmakers.kesug.com", F("r", 34), cx=W / 2, baseline=950, fill=(170, 180, 190, 255), ltr=True)
    return png(d, "end")


# ------------------------------------------------------------------ the edit
def build_timeline():
    tl = TL()
    # ---------------- A. cold open: the strongest words in the dark, echo on the last word
    tl.section("cold")
    tl.shot("black", 3.0)

    def cold(who, src, ss, dur, subs, echo, tail=1.9, big=True):
        e = tl.dialog(who, src, ss, dur, subs=subs, echo=echo)
        e["_cold"] = True
        kind = "ely" if who == "elyoubi" else "h"
        tl.shot(kind, dur, src=src, ss=ss, grade="dark", zoom=(1.04, 1.10), fade=(0.35, 0.25))
        for (t0, t1, text) in subs:
            tl.txt.append((sub_png(text, big=big), e["at"] + t0 - ss, min(e["at"] + t1 - ss, tl.t)))
        if echo:
            w0, w1 = echo
            word = subs[-1][2].replace("…", "").replace("«", "").replace("»", "").split()[-1]
            ta = tl.t
            tl.shot("slowmo", tail, src=src, ss=round(w0 - 0.12, 3), span=round(w1 - w0 + 0.32, 3), ely=(who == "elyoubi"),
                    grade="dark", zoom=(1.10, 1.16), fade=(0, 0.6))
            tl.txt.append((word_png(word), ta + 0.05, ta + tail - 0.15))
        else:
            tl.shot("black", tail)

    cold("amina", IV["amina"], 93.6, 3.7, [(93.6, 97.3, "كانو الوليدات كيقولو ليا: «واش نتي ماما؟»")], None, tail=0.5)
    cold("amina", IV["amina"], 102.7, 2.6, [(102.7, 105.3, "صراحة… حاجة صعيبة بزاف")], (104.65, 105.1))
    cold("morad", IV["morad"], 97.2, 10.4, [(97.2, 101.0, "شفنا بزاف ديال الناس كانو ناعسين فالزنقة…"),
                                            (101.0, 104.8, "كيعانيو بصراحة من البرد…"),
                                            (104.8, 107.6, "ويقول ليك: الله يرحم الوالدين")], (107.15, 107.6))
    cold("elyoubi", IV["elyoubi"], 98.7, 4.3, [(98.7, 101.3, "كتحسب عندك مشاكل كبار…"),
                                                (101.3, 103.0, "حتى كتشوف الواقع ديالهم")], (102.55, 103.0))
    cold("aicha", IV["aicha"], 105.8, 12.0, [(105.8, 111.8, "ما كنحسوش بلي جينا نعطيو للناس مساعدة…"),
                                             (111.8, 117.8, "كنحسو بلي عائلة… جينا نتجمعو معاهم باش نفرحو كاملين")],
         (117.35, 117.8))
    cold("amina", IV["amina"], 174.0, 1.95, [(174.0, 175.95, "ما زال الخير في الناس…")], (175.35, 175.95), tail=2.6)

    # ---------------- B. title
    tl.section("title")
    t0 = tl.t
    tl.shot("still_blur", 6.5, src=B("IMG_4357"), ss=0.6, grade="beach", zoom=(1.0, 1.06), fade=(1.2, 1.0), dim=0.55)
    tl.txt.append((title_png(), t0 + 0.6, t0 + 6.2))
    tl.sfx += [("impact.wav", t0 + 0.6, 0.8), ("shimmer.wav", t0 + 0.9, 0.35)]

    # ---------------- C. the beach — walking in the dusk (VO comes later)
    tl.section("beach")
    t0 = tl.t
    tl.shot("h", 5.7, src=B("IMG_4349"), ss=0, grade="beach", zoom=(1.0, 1.05), fade=(1.0, 0))
    tl.shot("h", 5.4, src=B("IMG_4350"), ss=0.1, grade="beach", zoom=(1.05, 1.0))
    tl.shot("h", 5.4, src=B("IMG_4352"), ss=0.1, grade="beach", zoom=(1.0, 1.05))
    tl.shot("h", 3.2, src=B("IMG_4351"), ss=0.05, grade="beach", zoom=(1.04, 1.0))
    tl.shot("h", 6.0, src=B("IMG_4356"), ss=0.0, grade="beach", zoom=(1.0, 1.06), fade=(0, 0.8))
    tl.txt.append((center_png("هناك حكايات…", "لا تبدأ بالكلام", s1=64, s2=96, y=560), t0 + 1.4, t0 + 6.0))
    tl.txt.append((center_png(None, "03 . 02 . 2025", s2=110, y=600, ltr2=True), t0 + 8.0, t0 + 11.8))
    tl.txt.append((center_png("في البداية…", "كنا مجرد حلم", s1=64, s2=96, y=560), t0 + 21.0, t0 + 25.2))
    tl.vo.append(dict(ss=0.0, dur=16.3, at=t0 + 8.0))
    for nm, ss, at, dur in [("IMG_4349", 0, 0, 5.7), ("IMG_4350", 0.1, 5.7, 5.4), ("IMG_4352", 0.1, 11.1, 5.4),
                            ("IMG_4351", 0.05, 16.5, 3.2), ("IMG_4356", 0, 19.7, 6.0)]:
        pass

    # ---------------- D. the beginnings — memories (nostalgic)
    tl.section("memories")
    t0 = tl.t
    tl.txt.append((chapter_png("الفصـــل الأول", "البدايات"), t0 + 0.5, t0 + 4.5))
    tl.shot("tri", 4.2, srcs=[(O(6), 4), (O(7), 1), (O(6), 13)], grade="nost", zoom=(1.0, 1.04), fade=(0.6, 0))
    e = tl.dialog("morad", IV["morad"], 9.8, 16.8, at=tl.t - 1.6, subs=[
        (9.8, 12.6, "من النهار الأول اللي بديت مع صناع الأمل…"), (12.7, 15.6, "تأثرت بزاف بزاف بالحوايج"),
        (16.4, 21.0, "من خلال الأنشطة اللي درنا… بحال القافلة الطبية"), (21.2, 26.6, "اللي كانت أول مرة ليا… كانت تجربة زوينة بزاف")])
    tl.txt.append((name_png("مراد"), tl.t + 0.3, tl.t + 4.0))
    tl.sync_iv(e, 6.2, grade="nost", zoom=(1.0, 1.05))
    tl.shot("tri", 4.4, srcs=[(O(7), 29), (O(8), 25), (O(7), 61)], grade="nost", zoom=(1.04, 1.0))
    tl.sync_iv(e, 4.0, grade="nost", zoom=(1.0, 1.04))
    tl.shot("vert", 3.2, src=O(10), ss=8.5, grade="nost", zoom=(1.0, 1.06))
    e = tl.dialog("aicha", IV["aicha"], 12.4, 7.3, at=tl.t - 0.4, subs=[
        (12.4, 16.5, "كنا كنشوفو الفرحة فوجوه الناس…"), (16.5, 19.7, "كانو كيجيو ناس كبار ويدعيو معانا")])
    tl.txt.append((name_png("عائشة", "عضوة في جمعية صناع الأمل"), tl.t + 0.3, tl.t + 3.6))
    tl.sync_iv(e, 3.8, grade="nost", zoom=(1.0, 1.05))
    tl.shot("vert", 3.4, src=O(12), ss=21, grade="nost", zoom=(1.06, 1.0))
    # Mama Razika story
    tl.shot("vert", 2.6, src=O(3), ss=0.2, grade="nost", zoom=(1.0, 1.05))
    e = tl.dialog("amina", IV["amina"], 66.1, 19.4, at=tl.t - 1.2, subs=[
        (66.1, 69.6, "آخر حاجة… عند ماما رزيقة"), (69.8, 74.6, "ملي كنا كنمشيو تما، كان واحد الولد كيقول ليه:"),
        (76.2, 78.2, "«أجي تشوف… ماماك جات!»"), (78.4, 82.2, "جا كيجري عندي…"), (82.3, 85.5, "صراحة كانت حاجة مؤثرة بزاف")])
    tl.txt.append((name_png("أمينة", "عضوة في جمعية صناع الأمل"), tl.t + 0.3, tl.t + 3.6))
    tl.sync_iv(e, 5.0, grade="nost", zoom=(1.0, 1.05))
    tl.shot("vert", 3.6, src=O(3), ss=136.5, grade="nost", zoom=(1.0, 1.07))
    tl.shot("vert", 3.4, src=O(13), ss=32.5, grade="nost", zoom=(1.06, 1.0))
    tl.shot("vert", 3.0, src=O(3), ss=41, grade="nost", zoom=(1.0, 1.05))
    tl.sync_iv(e, 4.9, grade="nost", zoom=(1.05, 1.1), fade=(0, 0))
    tl.shot("tri", 4.0, srcs=[(O(0), 13), (O(0), 61), (O(0), 141)], grade="nost", zoom=(1.0, 1.04), fade=(0, 0.6))

    # ---------------- E. the hard days — cold
    tl.section("hard")
    t0 = tl.t
    tl.txt.append((chapter_png("الفصـــل الثانـــي", "الأيام الصعبة"), t0 + 0.6, t0 + 4.4))
    tl.shot("vert", 4.0, src=O(5), ss=44, grade="cold", zoom=(1.0, 1.05), fade=(0.6, 0), crop_top=0.15)
    e = tl.dialog("morad", IV["morad"], 84.4, 11.4, at=tl.t - 0.5, subs=[
        (84.4, 89.6, "الخرجة ديال الشتاء الدافئ اللي درنا…"), (91.0, 95.8, "بصراحة… كان عليها تأثير بزاف")])
    tl.shot("vert", 4.2, src=O(5), ss=52, grade="cold", zoom=(1.05, 1.0), crop_top=0.15)
    tl.sync_iv(e, 6.7, grade="cold", zoom=(1.0, 1.05))
    tl.shot("vert", 3.8, src=O(5), ss=81, grade="cold", zoom=(1.0, 1.06), crop_top=0.15)
    e = tl.dialog("aymane", IV["aymane"], 36.8, 15.2, at=tl.t - 0.3, subs=[
        (36.8, 41.6, "ملي كتشوف داك المنظر… اللي كتعاونهم"), (41.6, 45.8, "كتحس بحال إلا نتا جزء منهم"),
        (45.8, 52.0, "ما عرفتش كيفاش نوصفها… ولكن كتحس براحة وسعادة")])
    tl.txt.append((name_png("أيمن"), tl.t + 0.3, tl.t + 3.6))
    tl.sync_iv(e, 7.0, grade="cold", zoom=(1.0, 1.05))
    tl.shot("vert", 3.8, src=O(5), ss=24.5, grade="cold", zoom=(1.06, 1.0), crop_top=0.15)
    tl.sync_iv(e, 4.0, grade="cold", zoom=(1.03, 1.07))
    # the hardest feeling: someone still in need, nothing left to give
    tl.shot("black", 0.8)
    e = tl.dialog("aicha", IV["aicha"], 171.2, 17.9, subs=[
        (171.2, 175.3, "وكان كيجي الوقت… يجي شي واحد ويكون باقي محتاج"),
        (175.3, 181.0, "كنحسو بواحد الإحساس… ماشي إحساس خايب"),
        (181.0, 189.1, "ولكن إحساس أننا ما قدرناش نزيدو شي حاجة نعطيوها لداك الشخص")])
    tl.sync_iv(e, 9.5, grade="cold", zoom=(1.0, 1.09), fade=(0.5, 0))
    tl.shot("vert", 4.0, src=O(5), ss=93, grade="cold", zoom=(1.0, 1.05), crop_top=0.15)
    tl.sync_iv(e, 4.4, grade="cold", zoom=(1.06, 1.1), fade=(0, 0.6))
    tl.shot("black", 0.8)
    e = tl.dialog("elyoubi", IV["elyoubi"], 103.8, 10.1, subs=[
        (103.8, 107.6, "كتحس بلي داكشي اللي درتي كان مفيد…"), (107.6, 110.9, "حيت عندهم فرق كبير"),
        (110.9, 113.9, "كيبان شي حاجة بسيطة… ولكن عندها أثر كبير")])
    tl.txt.append((name_png("اليوبي"), tl.t + 0.3, tl.t + 3.6))
    tl.sync_iv(e, 5.6, kind="ely", grade="cold", zoom=(1.0, 1.05), fade=(0.5, 0))
    tl.shot("vert", 4.5, src=O(10), ss=33, grade="cold", zoom=(1.0, 1.05), fade=(0, 0.5))

    # ---------------- F. how we grew — cold to warm, numbers
    tl.section("growth")
    t0 = tl.t
    tl.txt.append((chapter_png("الفصـــل الثالـــث", "كيف كبرنا"), t0 + 0.4, t0 + 4.2))
    e = tl.dialog("morad", IV["morad"], 138.2, 11.1, subs=[
        (138.2, 141.3, "داك الشي اللي درنا… عندو تأثير"), (141.3, 144.8, "الحاجة نديروها… حسن ما نديروهاش"),
        (144.8, 147.4, "حتى إلا غير واحد… ولا جوج… ولا تلاتة"), (147.4, 149.3, "حسن ما نديروها ليه")])
    tl.sync_iv(e, 11.1, grade="warm", zoom=(1.0, 1.07), fade=(0.4, 0))
    nums = [("+3172", "مستفيد", [(O(12), 9), (O(10), 33), (O(11), 29)]),
            ("+45", "مبادرة", [(O(0), 61), (O(7), 73), (O(9), 41)]),
            ("+80", "متطوع", [(O(14), 65), (O(0), 69), (O(8), 57)]),
            ("+15", "شريك", [(O(9), 9), (O(12), 57), (O(14), 97)])]
    tl.sfx.append(("riser.wav", tl.t - 1.6, 0.45))
    tl.vo.append(dict(ss=16.6, dur=9.1, at=tl.t + 0.3))
    for i, (n, lab, srcs) in enumerate(nums):
        tl.txt.append((number_png(n, lab), tl.t + 0.15, tl.t + 2.45))
        tl.sfx.append(("impact.wav" if i in (0, 3) else "pop_low.wav", tl.t + 0.15, 0.55))
        tl.shot("tri", 2.6, srcs=srcs, grade="warm", zoom=(1.0, 1.05))
    e = tl.dialog("amina", IV["amina"], 186.5, 4.7, subs=[
        (186.5, 189.3, "ما زال الخير كاين فالبلاد…"), (189.3, 191.2, "ما زال الناس كيعاونو… الحمد لله")])
    tl.sync_iv(e, 5.2, grade="warm", zoom=(1.0, 1.05), fade=(0, 0.7))

    # ---------------- G. the new era
    tl.section("newera")
    t0 = tl.t
    tl.shot("vert", 7.0, src=O(14), ss=8, grade="warm", zoom=(1.0, 1.07), fade=(0.8, 0), dim=0.6)
    tl.txt.append((center_png("05 . 11 . 2026", "العهد الجديد", s1=60, s2=130, y=600, gold2=True, ltr1=True), t0 + 0.6, t0 + 6.7))
    tl.vo.append(dict(ss=26.0, dur=6.5, at=t0 + 0.4))
    tl.sfx.append(("shimmer.wav", t0 + 0.6, 0.35))
    e = tl.dialog("amina", IVX, 15.6, 7.4, subs=[
        (15.6, 20.5, "العهد الجديد… عهد جديد، طاقة جديدة، شباب جداد"), (20.5, 23.0, "بزاف ديال الحوايج الجديدة… ومفاجآت")])
    tl.sync_iv(e, 4.0, grade="warm", zoom=(1.0, 1.05))
    tl.shot("tri", 3.4, srcs=[(O(14), 25), (O(14), 29), (O(14), 45)], grade="warm", zoom=(1.04, 1.0))
    e = tl.dialog("aymane", IVX, 2.1, 10.5, subs=[
        (2.1, 5.6, "غادي تكون بزاف ديال الحوايج الزوينة…"), (5.6, 8.0, "بزاف ديال الفرحة نتقاسموها مع الناس"),
        (8.8, 12.6, "وإن شاء الله… الجاي أحسن")])
    tl.sync_iv(e, 6.0, grade="warm", zoom=(1.0, 1.05))
    tl.shot("vert", 4.5, src=O(14), ss=69, grade="warm", zoom=(1.0, 1.06))
    e = tl.dialog("aymane", IV["aymane"], 90.2, 23.8, subs=[
        (90.2, 93.1, "كنتمناو نزيدو لقدام…"), (93.1, 98.3, "وتكون بزاف ديال الحوايج… ونفرحو بزاف ديال الناس"),
        (99.5, 104.1, "إن شاء الله… مع الأعضاء"), (104.1, 109.3, "ومع الناس اللي كيدعمونا… داخل الوطن وخارجو"),
        (109.3, 114.0, "كنآمنو بلي غادي نوصلو للي بغينا")])
    tl.sync_iv(e, 6.5, grade="warm", zoom=(1.0, 1.05))
    tl.shot("tri", 4.4, srcs=[(O(14), 97), (O(14), 113), (O(14), 161)], grade="warm", zoom=(1.0, 1.04))
    tl.shot("vert", 4.4, src=O(13), ss=40.5, grade="warm", zoom=(1.0, 1.06))
    tl.sync_iv(e, 8.5, grade="warm", zoom=(1.03, 1.08), fade=(0, 0.8))

    # ---------------- H. the end — back to the sea
    tl.section("final")
    t0 = tl.t
    tl.shot("h", 7.8, src=B("IMG_4357"), ss=0.0, grade="beach", zoom=(1.0, 1.06), fade=(1.0, 0))
    tl.shot("h", 4.4, src=B("IMG_4356"), ss=1.5, grade="beach", zoom=(1.0, 1.04))
    tl.shot("h", 4.5, src=B("IMG_4354"), ss=0.0, grade="beach", zoom=(1.0, 1.04))
    tl.txt.append((center_png("… ومن هنا", "نبدأ من جديد", s1=64, s2=110, y=560), t0 + 10.7, t0 + 16.5))
    tl.vo.append(dict(ss=32.7, dur=13.3, at=t0 + 0.8))
    t1 = tl.t
    tl.shot("black", 9.0)
    tl.txt.append((endcard_png(), t1 + 0.8, t1 + 8.6))
    e = tl.dialog("aicha", IVX, 60.3, 3.9, at=t1 + 1.2, subs=[(60.3, 64.2, "ومرحبا بكم… في عائلة صناع الأمل")])
    tl.section("end")
    # subtitles for all non-cold dialog
    for ev in tl.a:
        if ev.get("_cold"):
            continue
        for (a, b, text) in ev["subs"]:
            tl.txt.append((sub_png(text), ev["at"] + a - ev["ss"], ev["at"] + min(b, ev["ss"] + ev["dur"]) - ev["ss"]))
    return tl


# ------------------------------------------------------------------ rendering
def zoom_filter(z, dur, frame=(1.0, 0.5, 0.5)):
    fs, cx, cy = frame
    z0, z1 = z[0] * fs, z[1] * fs
    if abs(z1 - z0) < 1e-4 and abs(z0 - 1) < 1e-4:
        return ""
    return (f",scale=w='trunc({W}*({z0}+({z1}-{z0})*t/{dur})/2)*2':h=-2:eval=frame:flags=bicubic,"
            f"crop={W}:{H}:(iw-{W})*{cx}:(ih-{H})*{cy}")


def render_shot(i, s):
    out = os.path.join(OUT, "shots", f"{i:03d}.mp4")
    key = json.dumps({k: v for k, v in s.items() if k != "at"}, sort_keys=True, ensure_ascii=False) + GRADES.get(s.get("grade", ""), "")
    kf = out + ".key"
    if os.path.exists(out) and os.path.exists(kf) and open(kf).read() == key:
        return out
    dur = s["dur"]
    fin, fout = s.get("fade", (0.0, 0.0))
    z = s.get("zoom", (1.0, 1.0))
    grade = GRADES.get(s.get("grade", "neutral"), "")
    fr = s.get("frame", (1.0, 0.5, 0.5))
    post = f"{zoom_filter(z, dur, fr)},{grade}" if grade else zoom_filter(z, dur, fr)
    if s.get("dim"):
        post += f",eq=brightness={-0.25 * (1 - s['dim']):.3f}"
    if fin:
        post += f",fade=t=in:st=0:d={fin}"
    if fout:
        post += f",fade=t=out:st={dur - fout:.3f}:d={fout}"
    post += ",format=yuv420p,setsar=1"
    inputs, fc = [], ""
    k = s["kind"]
    if k == "black":
        inputs = ["-f", "lavfi", "-i", f"color=c=black:s={W}x{H}:r={FPS}:d={dur}"]
        fc = "[0:v]format=yuv420p,setsar=1[v]"
    elif k in ("h", "ely"):
        inputs = ["-ss", str(s["ss"]), "-t", str(dur + 0.2), "-i", s["src"]]
        base = f"[0:v]fps={FPS},"
        if k == "ely":
            base += f"crop=1080:608:0:190,scale={W}:{H}:flags=lanczos,unsharp=5:5:0.6"
        else:
            base += f"scale={W}:{H}:flags=lanczos"
        fc = base + post + "[v]"
    elif k == "slowmo":
        k_ = dur / s["span"]
        inputs = ["-ss", str(s["ss"]), "-t", str(s["span"] + 0.1), "-i", s["src"]]
        geo = (f"crop=1080:608:0:190,scale={W}:{H}:flags=lanczos" if s.get("ely") else f"scale={W}:{H}:flags=lanczos")
        fc = f"[0:v]setpts={k_:.4f}*(PTS-STARTPTS),fps={FPS},{geo},tpad=stop_mode=clone:stop_duration=2" + post + "[v]"
    elif k == "still_blur":
        inputs = ["-ss", str(s["ss"]), "-t", str(dur + 0.2), "-i", s["src"]]
        fc = f"[0:v]fps={FPS},scale={W}:{H},gblur=sigma=6" + post + "[v]"
    elif k == "vert":
        inputs = ["-ss", str(s["ss"]), "-t", str(dur + 0.2), "-i", s["src"]]
        ct = s.get("crop_top", 0)
        pre = f"crop=iw:ih*{1 - ct:.3f}:0:ih*{ct:.3f}," if ct else ""
        fc = (f"[0:v]fps={FPS},{pre}split[a][b];"
              f"[a]scale={W}:-2,crop={W}:{H},gblur=sigma=40,eq=brightness=-0.18:saturation=0.8[bg];"
              f"[b]scale=-2:{H}:flags=lanczos[fg];[bg][fg]overlay=(W-w)/2:0" + post + "[v]")
    elif k == "tri":
        for (src, ss) in s["srcs"]:
            inputs += ["-ss", str(ss), "-t", str(dur + 0.2), "-i", src]
        parts = []
        for j in range(3):
            pad = f",pad=644:{H}:0:0:black" if j < 2 else ""
            parts.append(f"[{j}:v]fps={FPS},scale=632:-2:flags=lanczos,crop=632:{H}{pad}[t{j}]")
        fc = ";".join(parts) + ";[t0][t1][t2]hstack=3" + post + "[v]"
    cmd = ["ffmpeg", "-loglevel", "error", "-y"] + inputs + ["-filter_complex", fc, "-map", "[v]", "-t", str(dur),
                                                             "-r", str(FPS), "-an", "-c:v", "libx264", "-preset",
                                                             "veryfast" if PREVIEW else "medium", "-crf", "15", out]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"shot {i} {s['kind']}: {r.stderr[-800:]}")
    open(kf, "w").write(key)
    return out


def main():
    tl = build_timeline()
    total = tl.t
    print(f"timeline {total:.1f}s, {len(tl.v)} shots, {len(tl.a)} dialogs, {len(tl.txt)} texts")
    json.dump(dict(total=total, v=tl.v, a=tl.a, vo=tl.vo, amb=tl.amb, sfx=tl.sfx, sections=tl.sections,
                   txt=[(os.path.basename(p), a, b) for p, a, b in tl.txt]),
              open(os.path.join(OUT, "timeline.json"), "w"), ensure_ascii=False, indent=1)
    if "--only-timeline" in sys_argv:
        return
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(3) as ex:
        files = list(ex.map(lambda p: render_shot(*p), enumerate(tl.v)))
    with open(os.path.join(OUT, "concat.txt"), "w") as f:
        for p in files:
            f.write(f"file '{p}'\n")
    base = os.path.join(OUT, "base.mp4")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", os.path.join(OUT, "concat.txt"),
                    "-c", "copy", base], check=True)
    if "--no-text" in sys_argv:
        print("base ready")
        return
    # text overlay pass (batched to keep the graph small)
    cur = base
    batch = 12
    for bi in range(0, len(tl.txt), batch):
        grp = tl.txt[bi:bi + batch]
        ins, fc, last = ["-i", cur], "", "[0:v]"
        for j, (p, a, b) in enumerate(grp):
            ins += ["-loop", "1", "-framerate", str(FPS), "-t", f"{b + 0.5:.3f}", "-i", p]
            fd = 0.35
            fc += (f"[{j + 1}:v]format=rgba,fade=t=in:st={a:.3f}:d={fd}:alpha=1,"
                   f"fade=t=out:st={max(a + fd, b - fd):.3f}:d={fd}:alpha=1[o{j}];")
            fc += f"{last}[o{j}]overlay=0:0:eof_action=pass:enable='between(t,{a:.3f},{b:.3f})'[x{j}];"
            last = f"[x{j}]"
        fc = fc.rstrip(";")
        nxt = os.path.join(OUT, f"txt_{bi // batch}.mp4")
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y"] + ins + ["-filter_complex", fc, "-map", last, "-c:v", "libx264",
                                                                       "-preset", "medium", "-crf", "15", "-pix_fmt", "yuv420p",
                                                                       nxt], check=True)
        if cur != base:
            os.remove(cur)
        cur = nxt
    os.replace(cur, os.path.join(OUT, "video_text.mp4"))
    print("video ready", total)


if __name__ == "__main__":
    main()
