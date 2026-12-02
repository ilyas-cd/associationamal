"""«طبيب الأمل» — emotional call to doctors, Ghaith style: the verse as the headline, the coat on the stool below."""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.argv = sys.argv[:1]
sys.path.insert(0, HERE)
import thumbnail as T  # noqa: E402
import doctor_chair as DC  # noqa: E402

S, W, H = DC.S, DC.W, DC.H
GOLD = (236, 184, 60, 255)
FONTS = os.path.join(ROOT, "brand", "fonts")
AMIRI = lambda w, s: ImageFont.truetype(os.path.join(FONTS, f"Amiri-w{w}.ttf"), int(s * S), layout_engine=ImageFont.Layout.RAQM)
F = DC.F


def width(text, f):
    b = T.draw_line(Image.new("RGBA", (10, 10)), text, f, cx=0, baseline=0)
    return b[2] - b[0]


def main():
    c = DC.compose()
    # mark
    mk = T.extract_mark()
    mk = mk.resize((int(mk.width * 110 * S / mk.height), int(110 * S)), Image.LANCZOS)
    a = np.asarray(mk.split()[3], np.float32) / 255
    mk.putalpha(Image.fromarray((np.clip((a - .2) / .6, 0, 1) * 255).astype(np.uint8)))
    c.alpha_composite(mk, (60 * S, 55 * S))
    # the verse (Amiri, with full diacritics)
    l1 = "وَمَنْ أَحْيَاهَا"
    l2 = "فَكَأَنَّمَا أَحْيَا النَّاسَ جَمِيعًا"
    size = 96
    while width(l2, AMIRI(700, size)) > 940 * S:
        size -= 2
    T.soft_shadow_line(c, l1, AMIRI(700, size), cx=W / 2, baseline=int(300 * S), opacity=0.45)
    T.soft_shadow_line(c, l2, AMIRI(700, size), cx=W / 2, baseline=int(300 * S + size * 1.45 * S), opacity=0.45)
    ref_y = int(300 * S + size * 1.45 * S + 70 * S)
    T.draw_line(c, "﴿ المائدة: 32 ﴾", F("r", 30), cx=W / 2, baseline=ref_y, fill=GOLD)
    ImageDraw.Draw(c).rounded_rectangle((W / 2 - 70 * S, ref_y + 28 * S, W / 2 + 70 * S, ref_y + 33 * S), 3 * S,
                                        fill=(30, 132, 196, 255))
    # the call to doctors
    T.soft_shadow_line(c, "إلى كل طبيبٍ رقّ قلبه…", F("x", 50), cx=W / 2, baseline=int(1120 * S), opacity=0.55)
    T.draw_line(c, "مريضٌ ينتظر يدك، ودعوةٌ صادقة تنتظر أن تُرفع لك", F("r", 36), cx=W / 2, baseline=int(1180 * S),
                fill=(205, 214, 210, 255))
    T.draw_line(c, "كن «طبيب الأمل» — تواصل معنا في الرسائل", F("b", 36), cx=W / 2, baseline=int(1232 * S), fill=GOLD)
    # Ghaith footer
    T.soft_shadow_line(c, "طبيب الأمل", F("r", 36), right=W - 66 * S, baseline=int(1305 * S), opacity=0.6)
    ImageDraw.Draw(c).rectangle((W - 52 * S, 1272 * S, W - 49 * S, 1308 * S), fill=(255, 255, 255, 255))
    T.draw_line(c, "اقرأ الوصف", F("r", 30), right=60 * S + 170 * S, baseline=int(1305 * S), fill=(185, 196, 192, 255))
    out = c.convert("RGB")
    out.save(os.path.join(DC.OUT, "post_verse.png"), optimize=True)
    out.resize((1080, 1350), Image.LANCZOS).save(os.path.join(DC.OUT, "post_verse_1080x1350.png"))
    print("ok size", size)


if __name__ == "__main__":
    main()
