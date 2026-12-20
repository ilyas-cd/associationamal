"""Questions / Réponses — Association Créateurs d'espoir.
Always in the association's poster theme (royal blue, gold, stars, white logo).

Add or edit questions in FAQ below, then:
    python3 qa/build_qa.py && node qa/render_qa.js
Output: qa/png/  (Instagram feed 1080x1350 + story 1080x1920)
"""
import html, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "banners"))
import build_banners as B          # shared theme: background, logo, sparkles, swirl, gradients

OUT = pathlib.Path(__file__).resolve().parent
WEB = "amalmakers.kesug.com"
IG = "@createurs_despoir"

# ------------------------------------------------------------------ edit here
FAQ = [
    ("ما هي جمعية صناع الأمل؟",
     "جمعية صناع الأمل جمعية مغربية تعمل على زرع الأمل وإسعاد الأطفال والأسر، من خلال أنشطة اجتماعية وثقافية وترفيهية وأعمال خيرية."),
    ("كيف يمكنني الانضمام إلى الجمعية؟",
     "بكل بساطة! راسلنا على إنستغرام " + IG + " أو زر موقعنا " + WEB + "، وسنتواصل معك لنرحب بك بين أعضائنا."),
    ("ما هي لجان الجمعية؟",
     "تشتغل الجمعية بأربع لجان: لجنة التواصل، لجنة المحاسبة والمالية، لجنة الأنشطة والتنظيم، ولجنة الميديا."),
    ("كم عدد المستفيدين من أنشطتكم؟",
     "استفاد من أنشطة الجمعية أكثر من 3172 مستفيدا، والحمد لله… والقادم أجمل بإذن الله."),
    ("أين تذهب مداخيل التذاكر؟",
     "ثمن التذاكر تبرع لعمل خيري: كل درهم تساهم به يتحول إلى ابتسامة وأمل."),
    ("كيف أتابع أنشطتكم وجديدكم؟",
     "تابعنا على إنستغرام وفيسبوك وثريدز " + IG + " وعلى موقعنا " + WEB + " ليصلك كل جديد."),
]

# ------------------------------------------------------------------ theme
FONTS = ("https://fonts.googleapis.com/css2?family=Noto+Kufi+Arabic:wght@700;800;900"
         "&family=Tajawal:wght@500;700;800&family=Fredoka:wght@600&display=block")

CSS = """
*{margin:0;padding:0;box-sizing:border-box}
html,body{width:%(W)dpx;height:%(H)dpx;overflow:hidden;background:#0c1c72}
.bg{position:absolute;inset:0}
.layer{position:absolute;inset:0;padding-bottom:%(PB)dpx;display:flex;flex-direction:column;align-items:center;direction:rtl;font-family:'Tajawal',sans-serif;color:#fff}
.logo{width:%(LW)dpx;margin-top:%(LT)dpx;filter:drop-shadow(0 6px 18px rgba(3,8,50,.6))}
.badge{margin-top:%(BT)dpx;display:inline-flex;align-items:center;gap:18px;padding:14px 46px 18px;border-radius:999px;
  border:3px solid #ffd76a;background:linear-gradient(180deg,rgba(13,31,122,.9),rgba(8,20,87,.94));
  box-shadow:0 0 0 10px rgba(255,215,106,.12),0 10px 40px rgba(0,0,0,.35);
  font-family:'Noto Kufi Arabic';font-weight:900;font-size:%(BF)dpx;
  background-clip:padding-box}
.badge span{background:linear-gradient(180deg,#fff4c9,#ffd567 55%%,#f0a92a);-webkit-background-clip:text;color:transparent}
.num{font-family:'Fredoka';font-weight:600;font-size:30px;color:#bcd6ff;letter-spacing:4px;margin-top:22px;direction:ltr}
.q{font-family:'Noto Kufi Arabic';font-weight:800;text-align:center;line-height:1.55;text-shadow:0 4px 24px rgba(2,8,60,.8)}
.big{font-size:%(QF)dpx;max-width:880px;margin:auto 0}
.small{font-size:%(SF)dpx;max-width:900px;margin-top:34px;color:#ffe08a}
.card{margin:auto 0;width:920px;padding:56px 64px;border-radius:44px;border:3px solid rgba(255,215,106,.85);
  background:linear-gradient(180deg,rgba(10,26,110,.82),rgba(6,16,78,.9));box-shadow:0 20px 60px rgba(0,0,0,.35),inset 0 0 60px rgba(90,130,255,.15)}
.a{font-weight:700;font-size:%(AF)dpx;line-height:1.75;text-align:center}
.foot{position:absolute;bottom:%(FB)dpx;left:0;right:0;display:flex;justify-content:center;gap:42px;direction:ltr;
  font-family:'Fredoka';font-weight:600;font-size:30px;color:#fff}
.foot div{display:flex;align-items:center;gap:12px}
.foot i{width:46px;height:46px;border-radius:50%%;background:#ffd76a;display:inline-flex;align-items:center;justify-content:center}
.ask{margin-top:auto;width:900px;height:430px;border-radius:44px;border:4px dashed rgba(255,215,106,.9);background:rgba(255,255,255,.08);
  display:flex;align-items:center;justify-content:center;font-size:52px;font-weight:700;color:#ffe08a;text-align:center;line-height:1.6}
.sub{font-size:44px;font-weight:700;color:#dbe7ff;margin-top:26px;text-align:center}
"""


def txt(s):
    """Escape text and keep the website / Instagram handle left-to-right inside Arabic sentences."""
    s = html.escape(s)
    for t in (IG, WEB):
        s = s.replace(t, f'<bdi dir="ltr">{t}</bdi>')
    return s


def icon(k):
    return f'<i><svg viewBox="0 0 24 24" width="28" height="28">{B.ICONS[k]}</svg></i>'


FOOT = f'<div class="foot"><div>{icon("web")}{WEB}</div><div>{icon("ig")}{icon("fb")}{IG}</div></div>'


def background(W, H, seed, big_q=False):
    s = [B.bg_poster(W, H, seed, [(W / 2, H * .45, W * .75, H * .42, "teal"), (W * .85, H * .95, W * .6, H * .25, "cyan")]),
         B.DEFS_V5, B.rays(W / 2, H * .13, W * .9, 30, seed)]
    s.append(B.swirl(-60, H * .80, W + 60, H * .74, H * .06, 3.2, seed=seed + 2))
    s.append(B.swirl(-60, H * .20, W + 60, H * .28, -H * .05, 2.2, seed=seed + 5))
    if big_q:   # giant soft "?" behind the question
        s.append(f'<text x="{W/2}" y="{H*.80}" font-family="Noto Kufi Arabic" font-weight="900" font-size="{H*.70:.0f}" '
                 f'fill="#ffd76a" opacity=".09" text-anchor="middle">؟</text>')
    s.append(B.vignette(W, H))
    return B.svg(W, H, "".join(s))


def page(W, H, body, seed, big_q=False, **k):
    v = dict(W=W, H=H, LW=k.get("LW", 400), LT=k.get("LT", 60), BT=k.get("BT", 40), BF=k.get("BF", 58),
             QF=k.get("QF", 76), AF=k.get("AF", 46), FB=k.get("FB", 54), PB=k.get("FB", 54) + 70, SF=k.get("SF", 40))
    return (f'<!DOCTYPE html><html><head><meta charset="utf-8"><link rel="stylesheet" href="{FONTS}">'
            f'<style>{CSS % v}</style></head><body><div class="bg">{background(W, H, seed, big_q)}</div>'
            f'<div class="layer"><img class="logo" src="{B.LOGO}">{body}</div>{FOOT}</body></html>')


def question(i, q, n, W=1080, H=1350, **k):
    body = (f'<div class="badge"><span>سؤال</span></div><div class="num">{i:02d} / {n:02d}</div>'
            f'<div class="q big">{txt(q)}</div>')
    return page(W, H, body, 40 + i, big_q=True, **k)


def answer(i, q, a, n, W=1080, H=1350, **k):
    body = (f'<div class="badge"><span>الجواب</span></div><div class="q small">{txt(q)}</div>'
            f'<div class="card"><div class="a">{txt(a)}</div></div>')
    return page(W, H, body, 60 + i, **k)


def ask_story(W=1080, H=1920):
    body = ('<div class="badge" style="margin-top:70px"><span>اسألنا</span></div>'
            '<div class="q big" style="margin:60px 0 0;font-size:84px">عندك سؤال على الجمعية؟</div>'
            '<div class="sub">اكتب سؤالك هنا، وسنجيبك في قصة قادمة ♡</div>'
            '<div class="ask" style="margin:auto 0;flex-direction:column">ضع ملصق الأسئلة هنا<span dir="ltr" style="font-size:30px;color:#bcd6ff;font-family:Fredoka">Instagram « Questions »</span></div>')
    return page(W, H, body, 90, LW=520, LT=150, BF=64, FB=120)



if __name__ == "__main__":
    (OUT / "html").mkdir(exist_ok=True)
    jobs = []
    n = len(FAQ)
    for i, (q, a) in enumerate(FAQ, 1):
        jobs += [(f"feed_{i:02d}a_question", question(i, q, n), 1080, 1350),
                 (f"feed_{i:02d}b_reponse", answer(i, q, a, n), 1080, 1350),
                 (f"story_{i:02d}a_question", question(i, q, n, 1080, 1920, LW=480, LT=140, BF=64, QF=88, FB=120), 1080, 1920),
                 (f"story_{i:02d}b_reponse", answer(i, q, a, n, 1080, 1920, LW=480, LT=140, BF=64, AF=56, FB=120, SF=46), 1080, 1920)]
    jobs.append(("story_00_demandez-nous", ask_story(), 1080, 1920))
    # empty templates to fill by hand (Canva / Photoshop): same background, logo, badge, footer
    jobs.append(("modele_vide_question_feed", question(0, "", 0), 1080, 1350))
    jobs.append(("modele_vide_reponse_story", answer(0, "", "", 0, 1080, 1920, LW=480, LT=140, BF=64, FB=120), 1080, 1920))
    import json
    for name, doc, W, H in jobs:
        (OUT / "html" / f"{name}.html").write_text(doc, encoding="utf-8")
    (OUT / "html" / "manifest.json").write_text(json.dumps([{"name": j[0], "w": j[2], "h": j[3]} for j in jobs]))
    print(len(jobs), "pages")
