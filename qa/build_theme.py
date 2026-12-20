"""Thème officiel « Créateurs d'espoir » — questions / réponses, in the logo's own colours
(green, red, blue, orange figures on a light background). No space / cartoon style.

    python3 qa/build_theme.py && node qa/render_qa.js theme
Output: qa/theme/png/
"""
import base64, html, json, math, pathlib, random
from build_qa import FAQ, WEB, IG, txt          # same questions / answers, same handles

D = pathlib.Path(__file__).resolve().parent
ROOT = D.parent
OUT = D / "theme"
LOGO = "data:image/png;base64," + base64.b64encode((ROOT / "assets/logo.png").read_bytes()).decode()

G, R, B, O = "#0f6b22", "#a5000f", "#0b309c", "#f39220"   # logo colours
INK, CREAM = "#17203f", "#fffaf2"
ACCENTS = [G, R, B, O]

FONTS = ("https://fonts.googleapis.com/css2?family=Noto+Kufi+Arabic:wght@700;800;900"
         "&family=Tajawal:wght@500;700;800&family=Fredoka:wght@600&display=block")


def figure(x, y, s, rot, color, op=1):
    """One 'hope figure' like the logo: a tapered raised arm/body swoosh + round head."""
    return (f'<g transform="translate({x:.0f},{y:.0f}) rotate({rot}) scale({s:.3f})" fill="{color}" opacity="{op}">'
            '<path d="M0,0 C-34,-58 -30,-142 46,-212 C6,-146 2,-70 26,-2 Z"/>'
            '<circle cx="-34" cy="-128" r="25"/></g>')


def confetti(W, H, seed, n):
    rnd = random.Random(seed)
    s = []
    for _ in range(n):
        x, y, c = rnd.uniform(0, W), rnd.uniform(0, H), rnd.choice(ACCENTS)
        if .1 * W < x < .9 * W and .17 * H < y < .86 * H:      # keep the text area clean
            continue
        k = rnd.random()
        if k < .55:
            s.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{rnd.uniform(4,9):.1f}" fill="{c}" opacity="{rnd.uniform(.35,.8):.2f}"/>')
        elif k < .8:
            s.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{rnd.uniform(7,12):.1f}" fill="none" stroke="{c}" stroke-width="3.5" opacity=".6"/>')
        else:
            a = rnd.uniform(0, 180)
            s.append(f'<rect x="{x:.0f}" y="{y:.0f}" width="22" height="7" rx="3.5" fill="{c}" opacity=".6" transform="rotate({a:.0f} {x:.0f} {y:.0f})"/>')
    return "".join(s)


def background(W, H, seed, accent, mark=None):
    k = W / 1080
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="100%" height="100%">',
         '<defs><pattern id="dots" width="34" height="34" patternUnits="userSpaceOnUse"><circle cx="17" cy="17" r="2.2" fill="#e8dcc8"/></pattern>'
         f'<radialGradient id="soft" cx=".5" cy=".45" r=".6"><stop offset="0" stop-color="#ffffff"/><stop offset="1" stop-color="{CREAM}"/></radialGradient></defs>',
         f'<rect width="{W}" height="{H}" fill="url(#soft)"/><rect width="{W}" height="{H}" fill="url(#dots)" opacity=".75"/>']
    # soft colour blobs
    for (bx, by, r, c) in ((0, 0, 420, G), (W, 0, 420, R), (0, H, 480, O), (W, H, 460, B)):
        s.append(f'<circle cx="{bx}" cy="{by}" r="{r*k:.0f}" fill="{c}" opacity=".07"/>')
    # the four hope figures, big, in the corners (same order as the logo)
    s.append(figure(70 * k, 330 * k, 1.75 * k, -8, G))
    s.append(figure(W - 95 * k, 300 * k, 1.55 * k, 30, R))
    s.append(figure(-30 * k, H + 70 * k, 2.1 * k, 62, O))
    s.append(figure(W + 90 * k, H + 10 * k, 2.0 * k, -70, B))
    s.append(confetti(W, H, seed, int(110 * H / 1350)))
    if mark:
        s.append(f'<text x="{W/2}" y="{H*.74:.0f}" font-family="Noto Kufi Arabic" font-weight="900" font-size="{H*.58:.0f}" '
                 f'fill="{accent}" opacity=".08" text-anchor="middle">{mark}</text>')
    s.append("</svg>")
    return "".join(s)


CSS = """
*{margin:0;padding:0;box-sizing:border-box}
html,body{width:%(W)dpx;height:%(H)dpx;overflow:hidden;background:%(CREAM)s}
.bg{position:absolute;inset:0}
.layer{position:absolute;inset:0;padding-bottom:%(PB)dpx;display:flex;flex-direction:column;align-items:center;direction:rtl;font-family:'Tajawal',sans-serif;color:%(INK)s}
.logo{width:%(LW)dpx;margin-top:%(LT)dpx}
.badge{margin-top:%(BT)dpx;padding:12px 54px 18px;border-radius:999px;background:%(A)s;color:#fff;
  font-family:'Noto Kufi Arabic';font-weight:900;font-size:%(BF)dpx;box-shadow:0 12px 0 -4px rgba(0,0,0,.12),0 18px 40px rgba(0,0,0,.12);
  transform:rotate(-2deg)}
.num{display:flex;gap:12px;align-items:center;margin-top:26px;direction:ltr;font-family:'Fredoka';font-weight:600;font-size:30px;color:#8a8fa8;letter-spacing:3px}
.num b{width:14px;height:14px;border-radius:50%%;display:inline-block}
.q{font-family:'Noto Kufi Arabic';font-weight:800;text-align:center;line-height:1.55}
.big{font-size:%(QF)dpx;max-width:860px;margin:auto 0}
.big .hl{color:%(A)s}
.small{font-size:%(SF)dpx;max-width:880px;margin-top:30px;color:%(A)s}
.card{position:relative;margin:auto 0;width:900px;padding:70px 66px 60px;border-radius:40px;background:#fff;
  box-shadow:0 30px 70px rgba(23,32,63,.14),0 4px 0 rgba(23,32,63,.04);overflow:hidden}
.card:before{content:"";position:absolute;top:0;left:0;right:0;height:14px;
  background:linear-gradient(90deg,%(G)s 0 25%%,%(R)s 25%% 50%%,%(B)s 50%% 75%%,%(O)s 75%% 100%%)}
.quote{position:absolute;top:20px;right:40px;font-family:Georgia,serif;font-size:150px;line-height:1;color:%(A)s;opacity:.18}
.a{font-weight:700;font-size:%(AF)dpx;line-height:1.75;text-align:center;position:relative}
.foot{position:absolute;bottom:%(FB)dpx;left:0;right:0;display:flex;flex-direction:column;align-items:center;gap:18px}
.bar{display:flex;gap:10px}.bar i{width:70px;height:9px;border-radius:5px;display:block}
.links{display:flex;gap:40px;direction:ltr;background:#fff;padding:14px 38px;border-radius:999px;box-shadow:0 10px 30px rgba(23,32,63,.14);font-family:'Fredoka';font-weight:600;font-size:30px;color:%(INK)s}
.links span{display:flex;align-items:center;gap:10px}
.ask{margin:auto 0;width:880px;height:420px;border-radius:44px;border:5px dashed %(A)s;background:rgba(255,255,255,.85);
  display:flex;flex-direction:column;gap:10px;align-items:center;justify-content:center;font-size:50px;font-weight:800;color:%(A)s;text-align:center}
.sub{font-size:44px;font-weight:700;color:#4a5170;margin-top:22px;text-align:center}
"""

ICON = {
    "web": '<circle cx="12" cy="12" r="9"/><ellipse cx="12" cy="12" rx="4" ry="9"/><path d="M3 12h18"/>',
    "ig": '<rect x="3.5" y="3.5" width="17" height="17" rx="5"/><circle cx="12" cy="12" r="4"/>',
}


def ic(k, c):
    return f'<svg viewBox="0 0 24 24" width="34" height="34" fill="none" stroke="{c}" stroke-width="2.2">{ICON[k]}</svg>'


FOOT = ('<div class="foot"><div class="bar">' + "".join(f'<i style="background:{c}"></i>' for c in ACCENTS) + '</div>'
        f'<div class="links"><span>{ic("web", B)}{WEB}</span><span>{ic("ig", R)}{IG}</span></div></div>')


def page(W, H, body, seed, accent, mark=None, **k):
    v = dict(W=W, H=H, CREAM=CREAM, INK=INK, A=accent, G=G, R=R, B=B, O=O,
             LW=k.get("LW", 380), LT=k.get("LT", 64), BT=k.get("BT", 34), BF=k.get("BF", 56), QF=k.get("QF", 74),
             AF=k.get("AF", 44), SF=k.get("SF", 40), FB=k.get("FB", 50), PB=k.get("FB", 50) + 110)
    return (f'<!DOCTYPE html><html><head><meta charset="utf-8"><link rel="stylesheet" href="{FONTS}">'
            f'<style>{CSS % v}</style></head><body><div class="bg">{background(W, H, seed, accent, mark)}</div>'
            f'<div class="layer"><img class="logo" src="{LOGO}">{body}</div>{FOOT}</body></html>')


def dots(i, n):
    return "".join(f'<b style="background:{ACCENTS[j % 4] if j < i else "#d9d4ca"}"></b>' for j in range(n))


def question(i, q, n, W=1080, H=1350, **k):
    a = ACCENTS[(i - 1) % 4]
    num = f'<div class="num">{dots(i, n)}&nbsp;{i:02d}/{n:02d}</div>' if n else ""
    body = f'<div class="badge">سؤال</div>{num}<div class="q big">{txt(q)}</div>'
    return page(W, H, body, 10 + i, a, "؟", **k)


def answer(i, q, a_txt, n, W=1080, H=1350, **k):
    a = ACCENTS[(i - 1) % 4]
    body = (f'<div class="badge">الجواب</div><div class="q small">{txt(q)}</div>'
            f'<div class="card"><div class="quote">”</div><div class="a">{txt(a_txt)}</div></div>')
    return page(W, H, body, 30 + i, a, **k)


def ask_story(W=1080, H=1920):
    body = ('<div class="badge" style="margin-top:60px">اسألنا</div>'
            '<div class="q big" style="margin:56px 0 0;font-size:86px">عندك سؤال<br>على <span class="hl">الجمعية</span>؟</div>'
            '<div class="sub">اكتب سؤالك هنا، وسنجيبك في قصة قادمة ♡</div>'
            '<div class="ask">ضع ملصق الأسئلة هنا<span dir="ltr" style="font-size:30px;font-family:Fredoka;color:#8a8fa8">Instagram « Questions »</span></div>')
    return page(W, H, body, 99, O, LW=520, LT=150, BF=64, FB=120)


ST = dict(LW=480, LT=150, BF=64, FB=120)

if __name__ == "__main__":
    (OUT / "html").mkdir(parents=True, exist_ok=True)
    n = len(FAQ)
    jobs = [("00_modele_question_feed", question(1, "اكتب سؤالك هنا", 0), 1080, 1350),
            ("00_modele_reponse_feed", answer(2, "السؤال هنا", "اكتب الجواب هنا…", 0), 1080, 1350),
            ("00_modele_question_story", question(3, "اكتب سؤالك هنا", 0, 1080, 1920, QF=90, **ST), 1080, 1920),
            ("00_modele_reponse_story", answer(4, "السؤال هنا", "اكتب الجواب هنا…", 0, 1080, 1920, AF=54, SF=46, **ST), 1080, 1920),
            ("00_story_demandez-nous", ask_story(), 1080, 1920)]
    # blank backgrounds: only the theme, the logo and the footer
    jobs += [("00_vide_story_1080x1920", page(1080, 1920, "", 99, O, LW=520, LT=150, FB=120), 1080, 1920),
             ("00_vide_post_1080x1350", page(1080, 1350, "", 98, O), 1080, 1350),
             ("00_vide_carre_1080x1080", page(1080, 1080, "", 97, O, LW=340, LT=50, FB=40), 1080, 1080)]
    for i, (q, a) in enumerate(FAQ, 1):
        jobs += [(f"feed_{i:02d}a_question", question(i, q, n), 1080, 1350),
                 (f"feed_{i:02d}b_reponse", answer(i, q, a, n), 1080, 1350),
                 (f"story_{i:02d}a_question", question(i, q, n, 1080, 1920, QF=90, **ST), 1080, 1920),
                 (f"story_{i:02d}b_reponse", answer(i, q, a, n, 1080, 1920, AF=54, SF=46, **ST), 1080, 1920)]
    for name, doc, W, H in jobs:
        (OUT / "html" / f"{name}.html").write_text(doc, encoding="utf-8")
    (OUT / "html" / "manifest.json").write_text(json.dumps([{"name": j[0], "w": j[2], "h": j[3]} for j in jobs]))
    print(len(jobs), "pages")
