"""Child Memories — print files for every banner / poster / sign of the event.

Edit CONFIG below, then run:
    python3 banners/build_banners.py && node banners/render.js
Every design is pure vector (SVG), drawn in real millimetres (1 unit = 1 mm at full size).
"""
import base64, json, math, pathlib, random

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "banners"

# ------------------------------------------------------------------ CONFIG (edit here)
CONFIG = {
    "website":   "www.amalmakers.kesug.com",
    "instagram": "@votre_instagram",            # <-- votre compte Instagram
    "facebook":  "Association Créateurs d'espoir",
    "phone":     "06 00 00 00 00",              # <-- votre téléphone / WhatsApp
}

# ------------------------------------------------------------------ assets / colours
LOGO = "data:image/png;base64," + base64.b64encode((ROOT / "assets/logo_white_full.png").read_bytes()).decode()
LOGO_AR = 3011 / 1626
KID_COLS = ["#2fbf4a", "#ef3b47", "#3d7bff", "#ffa62b", "#b06bff", "#14c8c8"]
BALLOONS = ["#1f5bff", "#ffffff", "#7ec3ff", "#1f5bff", "#ffffff", "#ffd54a"]
GOLD = "#ffd54a"


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


# ------------------------------------------------------------------ building blocks
DEFS = """<defs>
<linearGradient id="bg" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#0a2380"/><stop offset=".5" stop-color="#1642b8"/><stop offset="1" stop-color="#0a1f6e"/></linearGradient>
<radialGradient id="glow" cx=".5" cy=".5" r=".5">
  <stop offset="0" stop-color="#5fa8ff" stop-opacity=".55"/><stop offset=".5" stop-color="#2a5cff" stop-opacity=".18"/><stop offset="1" stop-color="#2a5cff" stop-opacity="0"/></radialGradient>
<radialGradient id="bokeh" cx=".5" cy=".5" r=".5">
  <stop offset="0" stop-color="#9fd0ff" stop-opacity=".35"/><stop offset="1" stop-color="#9fd0ff" stop-opacity="0"/></radialGradient>
<radialGradient id="ground" cx=".5" cy=".5" r=".5">
  <stop offset="0" stop-color="#ffd54a" stop-opacity=".35"/><stop offset="1" stop-color="#ffd54a" stop-opacity="0"/></radialGradient>
<linearGradient id="gold" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#fff6c2"/><stop offset=".35" stop-color="#ffd54a"/><stop offset=".7" stop-color="#f0a81a"/><stop offset="1" stop-color="#ffe9a0"/></linearGradient>
<linearGradient id="mem" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#ffffff"/><stop offset=".45" stop-color="#bfe3ff"/><stop offset="1" stop-color="#3f86ff"/></linearGradient>
<linearGradient id="swirl" x1="0" y1="0" x2="1" y2="0">
  <stop offset="0" stop-color="#ffd54a" stop-opacity="0"/><stop offset=".4" stop-color="#ffe680" stop-opacity=".9"/><stop offset="1" stop-color="#ffffff" stop-opacity="0"/></linearGradient>
<linearGradient id="band" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#02092b" stop-opacity=".72"/><stop offset="1" stop-color="#02092b" stop-opacity=".88"/></linearGradient>
<linearGradient id="flagShade" x1="0" y1="0" x2="1" y2="0">
  <stop offset="0" stop-color="#000" stop-opacity=".18"/><stop offset=".3" stop-color="#fff" stop-opacity=".12"/><stop offset=".6" stop-color="#000" stop-opacity=".15"/><stop offset="1" stop-color="#fff" stop-opacity=".1"/></linearGradient>
<radialGradient id="haze" cx=".5" cy=".5" r=".5">
  <stop offset="0" stop-color="#c03a9c" stop-opacity=".85"/><stop offset=".45" stop-color="#7a3cc8" stop-opacity=".45"/><stop offset="1" stop-color="#4b2fb0" stop-opacity="0"/></radialGradient>
<radialGradient id="flare" cx=".5" cy=".5" r=".5">
  <stop offset="0" stop-color="#fff4c4" stop-opacity="1"/><stop offset=".2" stop-color="#ffc94a" stop-opacity=".75"/><stop offset="1" stop-color="#ff9d1a" stop-opacity="0"/></radialGradient>
<linearGradient id="flareLine" x1="0" y1="0" x2="1" y2="0">
  <stop offset="0" stop-color="#ffd36b" stop-opacity="0"/><stop offset=".5" stop-color="#fff6d0" stop-opacity="1"/><stop offset="1" stop-color="#ffd36b" stop-opacity="0"/></linearGradient>
<linearGradient id="arc" x1="0" y1="0" x2="1" y2="0">
  <stop offset="0" stop-color="#ffffff" stop-opacity="0"/><stop offset=".35" stop-color="#dff0ff" stop-opacity=".95"/><stop offset=".8" stop-color="#ffe9a0" stop-opacity="1"/><stop offset="1" stop-color="#ffffff" stop-opacity="0"/></linearGradient>
<linearGradient id="memB" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#e6f4ff"/><stop offset=".35" stop-color="#7fbaff"/><stop offset=".7" stop-color="#2c6be0"/><stop offset="1" stop-color="#1a47b8"/></linearGradient>
<linearGradient id="goldC" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#fff3b8"/><stop offset=".4" stop-color="#ffd24a"/><stop offset=".75" stop-color="#e89a14"/><stop offset="1" stop-color="#ffd86b"/></linearGradient>
</defs>"""


def sparkle(x, y, r, color=GOLD, op=1):
    return (f'<path d="M{x},{y-r} Q{x},{y} {x+r},{y} Q{x},{y} {x},{y+r} Q{x},{y} {x-r},{y} Q{x},{y} {x},{y-r}Z" '
            f'fill="{color}" opacity="{op}"/>')


def background(W, H, seed=1, density=1.0):
    rnd = random.Random(seed)
    s = [f'<rect width="{W}" height="{H}" fill="url(#bg)"/>',
         f'<ellipse cx="{W/2}" cy="{H*.45}" rx="{W*.55}" ry="{H*.45}" fill="url(#glow)"/>']
    u = min(W, H)
    for _ in range(int(12 * density * (W * H) / (u * u))):          # bokeh
        r = u * rnd.uniform(.04, .12)
        s.append(f'<circle cx="{rnd.uniform(0,W):.0f}" cy="{rnd.uniform(0,H):.0f}" r="{r:.0f}" fill="url(#bokeh)"/>')
    for _ in range(int(260 * density * (W * H) / (u * u))):         # stars
        r = u * rnd.uniform(.0015, .005)
        s.append(f'<circle cx="{rnd.uniform(0,W):.0f}" cy="{rnd.uniform(0,H):.0f}" r="{r:.1f}" fill="#fff" opacity="{rnd.uniform(.35,1):.2f}"/>')
    for _ in range(int(16 * density * (W * H) / (u * u))):          # twinkles
        s.append(sparkle(round(rnd.uniform(0, W)), round(rnd.uniform(0, H)), round(u * rnd.uniform(.008, .02)),
                         rnd.choice(["#ffffff", GOLD]), round(rnd.uniform(.6, 1), 2)))
    return "".join(s)


def swirl(x0, y0, x1, y1, lift, width, seed=3):
    """Golden magic trail with sparkles (like a fairy-dust stroke)."""
    rnd = random.Random(seed)
    cx1, cy1 = x0 + (x1 - x0) * .3, y0 - lift
    cx2, cy2 = x0 + (x1 - x0) * .7, y1 + lift * .6
    d = f"M{x0},{y0} C{cx1},{cy1} {cx2},{cy2} {x1},{y1}"
    s = [f'<path d="{d}" fill="none" stroke="url(#swirl)" stroke-width="{width*k:.1f}" stroke-linecap="round" opacity="{o}"/>'
         for k, o in ((3, .18), (1.6, .35), (.6, 1))]
    for i in range(40):
        t = rnd.random()
        bx = (1-t)**3*x0 + 3*(1-t)**2*t*cx1 + 3*(1-t)*t*t*cx2 + t**3*x1
        by = (1-t)**3*y0 + 3*(1-t)**2*t*cy1 + 3*(1-t)*t*t*cy2 + t**3*y1
        s.append(sparkle(round(bx + rnd.uniform(-1, 1) * width * 3), round(by + rnd.uniform(-1, 1) * width * 3),
                         round(width * rnd.uniform(.8, 2.6)), rnd.choice([GOLD, "#ffffff"]), round(rnd.uniform(.5, 1), 2)))
    return "".join(s)


def morocco_flag(x, y, w):
    """Waving Moroccan flag (red field, green interlaced pentagram) with a gold pole. x,y = top-left of the cloth."""
    h = w * 2 / 3
    wv = h * .07
    cloth = (f'M{x},{y} Q{x+w*.25},{y-wv} {x+w*.5},{y} T{x+w},{y} L{x+w},{y+h} '
             f'Q{x+w*.75},{y+h+wv} {x+w*.5},{y+h} T{x},{y+h} Z')
    cx, cy, r = x + w / 2, y + h / 2, h * .3
    pts = [(cx + r * math.cos(math.radians(-90 + 72 * i)), cy + r * math.sin(math.radians(-90 + 72 * i))) for i in range(5)]
    order = [0, 2, 4, 1, 3, 0]
    star = "M" + " L".join(f"{pts[i][0]:.1f},{pts[i][1]:.1f}" for i in order) + "Z"
    pole = f'<rect x="{x-w*.06:.1f}" y="{y-h*.12:.1f}" width="{w*.045:.1f}" height="{h*1.9:.1f}" rx="{w*.02:.1f}" fill="url(#gold)"/>' \
           f'<circle cx="{x-w*.037:.1f}" cy="{y-h*.14:.1f}" r="{w*.04:.1f}" fill="url(#gold)"/>'
    return (pole + f'<path d="{cloth}" fill="#c1272d" stroke="#ffffff" stroke-width="{w*.012:.1f}" stroke-opacity=".6"/>'
            f'<path d="{star}" fill="none" stroke="#006233" stroke-width="{h*.055:.1f}" stroke-linejoin="miter"/>'
            f'<path d="{cloth}" fill="url(#flagShade)"/>')


PLANET_COLS = [("#ff8a3d", "#c2410c"), ("#8b7bff", "#4c1d95"), ("#2fd6c4", "#0f766e"), ("#ff5c8a", "#9d174d"), ("#ffd54a", "#b45309")]


def planet(cx, cy, r, k=0, ring=True, tilt=-18):
    c1, c2 = PLANET_COLS[k % len(PLANET_COLS)]
    gid = f"pl{k}_{int(cx)}_{int(cy)}"
    g = (f'<defs><radialGradient id="{gid}" cx=".35" cy=".3" r=".75"><stop offset="0" stop-color="#ffffff" stop-opacity=".9"/>'
         f'<stop offset=".25" stop-color="{c1}"/><stop offset="1" stop-color="{c2}"/></radialGradient></defs>')
    rx, ry, sw = r * 1.75, r * .42, r * .12
    back = f'<path d="M{cx-rx:.0f},{cy:.0f} A{rx:.0f},{ry:.0f} 0 0 1 {cx+rx:.0f},{cy:.0f}" fill="none" stroke="#ffe7a8" stroke-width="{sw:.1f}" opacity=".85"/>'
    front = f'<path d="M{cx-rx:.0f},{cy:.0f} A{rx:.0f},{ry:.0f} 0 0 0 {cx+rx:.0f},{cy:.0f}" fill="none" stroke="#ffe7a8" stroke-width="{sw:.1f}"/>'
    body = f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="{r:.0f}" fill="url(#{gid})"/>'
    band = f'<path d="M{cx-r*.95:.0f},{cy+r*.25:.0f} Q{cx:.0f},{cy+r*.45:.0f} {cx+r*.95:.0f},{cy+r*.25:.0f}" fill="none" stroke="#ffffff" stroke-opacity=".18" stroke-width="{r*.12:.1f}"/>'
    inner = (back if ring else "") + body + band + (front if ring else "")
    return g + f'<g transform="rotate({tilt} {cx:.0f} {cy:.0f})">{inner}</g>'


def shooting_star(x, y, length, angle=200):
    a = math.radians(angle)
    x2, y2 = x + length * math.cos(a), y + length * math.sin(a)
    return (f'<line x1="{x:.0f}" y1="{y:.0f}" x2="{x2:.0f}" y2="{y2:.0f}" stroke="url(#swirl)" stroke-width="{length*.02:.1f}" stroke-linecap="round"/>'
            + sparkle(round(x), round(y), round(length * .05), "#ffffff"))


def space(items):
    """items: list of ('p', cx, cy, r, colour_index, ring) or ('s', x, y, length)."""
    out = []
    for it in items:
        out.append(planet(*it[1:]) if it[0] == "p" else shooting_star(*it[1:]))
    return "".join(out)


def logo(cx, y, w):
    h = w / LOGO_AR
    return f'<image href="{LOGO}" x="{cx-w/2:.0f}" y="{y:.0f}" width="{w:.0f}" height="{h:.0f}"/>'


def title(cx, top, width):
    """'Child' in gold script over 'MEMORIES' in big glossy letters. Returns (svg, bottom_y)."""
    fs_c = width * .3
    fs_m = width * .2
    yc = top + fs_c * .78
    ym = yc + fs_m * .95
    t = []
    # Child
    for dx, dy, extra in ((0, fs_c * .05, 'fill="#020a35" opacity=".55"'), (0, 0, f'fill="url(#gold)" stroke="#8a4f00" stroke-width="{fs_c*.025:.1f}" paint-order="stroke"')):
        t.append(f'<text x="{cx+dx:.0f}" y="{yc+dy:.0f}" font-family="Pacifico" font-size="{fs_c:.0f}" text-anchor="middle" {extra}>Child</text>')
    # MEMORIES
    common = f'x="{cx-width/2:.0f}" font-family="Fredoka" font-weight="700" font-size="{fs_m:.0f}" textLength="{width:.0f}" lengthAdjust="spacingAndGlyphs"'
    t.append(f'<text {common} y="{ym+fs_m*.06:.0f}" fill="#020a35" stroke="#020a35" stroke-width="{fs_m*.16:.0f}" stroke-linejoin="round" opacity=".7">MEMORIES</text>')
    t.append(f'<text {common} y="{ym:.0f}" fill="url(#mem)" stroke="{GOLD}" stroke-width="{fs_m*.07:.0f}" stroke-linejoin="round" paint-order="stroke">MEMORIES</text>')
    # sparkles around Child
    t.append(sparkle(round(cx + width * .3), round(yc - fs_c * .55), round(fs_c * .16), GOLD))
    t.append(sparkle(round(cx + width * .36), round(yc - fs_c * .2), round(fs_c * .07), "#ffffff"))
    t.append(sparkle(round(cx - width * .33), round(yc - fs_c * .35), round(fs_c * .09), "#ffffff"))
    return "".join(t), ym + fs_m * .15


# ---------- original anime-style cartoon characters ----------
OL = "#1a1240"
SKINS = ["#ffd9b8", "#f6c49a", "#e8a87c", "#ffe1c6"]


def _o(w=4):
    return f'stroke="{OL}" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round"'


def _eyes(y, iris, dx=19, big=1.0):
    s = []
    for sx in (-1, 1):
        x = sx * dx
        s.append(f'<ellipse cx="{x}" cy="{y}" rx="{11*big:.1f}" ry="{15*big:.1f}" fill="#fff" {_o(3)}/>')
        s.append(f'<ellipse cx="{x}" cy="{y+2}" rx="{8.5*big:.1f}" ry="{12*big:.1f}" fill="{iris}"/>')
        s.append(f'<ellipse cx="{x}" cy="{y+4}" rx="{4.5*big:.1f}" ry="{7*big:.1f}" fill="{OL}"/>')
        s.append(f'<ellipse cx="{x-3*big:.1f}" cy="{y-5*big:.1f}" rx="{3.6*big:.1f}" ry="{4.6*big:.1f}" fill="#fff"/>')
        s.append(f'<circle cx="{x+3.5*big:.1f}" cy="{y+7*big:.1f}" r="{1.8*big:.1f}" fill="#fff"/>')
        s.append(f'<path d="M{x-12*big:.1f},{y-13*big:.1f} Q{x},{y-20*big:.1f} {x+12*big:.1f},{y-13*big:.1f}" fill="none" {_o(3.5)}/>')
    return "".join(s)


def _face(y, iris, mouth=True):
    s = [_eyes(y, iris)]
    s.append(f'<ellipse cx="-32" cy="{y+16}" rx="8" ry="4.5" fill="#ff7aa8" opacity=".65"/><ellipse cx="32" cy="{y+16}" rx="8" ry="4.5" fill="#ff7aa8" opacity=".65"/>')
    if mouth:
        s.append(f'<path d="M-9,{y+20} Q0,{y+34} 9,{y+20} Z" fill="#a0203a" {_o(2.5)}/><path d="M-4,{y+27} Q0,{y+31} 4,{y+27}" fill="#ff8fa3"/>')
    return "".join(s)


def _body(shirt, pants, shoe, skin, arms, sleeve=None):
    sleeve = sleeve or shirt
    s = []
    for x in (-12, 12):   # legs + shoes
        s.append(f'<rect x="{x-8}" y="-34" width="16" height="28" rx="6" fill="{pants}" {_o(3.5)}/>')
        s.append(f'<ellipse cx="{x+(-3 if x < 0 else 3)}" cy="-5" rx="13" ry="7" fill="{shoe}" {_o(3.5)}/>')
    for (sx, hx, hy) in arms:   # arms (dark outline under coloured sleeve) + hands
        d = f'M{sx*20},-70 Q{(sx*20+hx)/2+sx*8:.0f},{(-70+hy)/2:.0f} {hx},{hy}'
        s.append(f'<path d="{d}" fill="none" stroke="{OL}" stroke-width="19" stroke-linecap="round"/>')
        s.append(f'<path d="{d}" fill="none" stroke="{sleeve}" stroke-width="12" stroke-linecap="round"/>')
        s.append(f'<circle cx="{hx}" cy="{hy}" r="9" fill="{skin}" {_o(3.5)}/>')
    s.append(f'<path d="M-24,-80 Q-32,-50 -30,-30 L30,-30 Q32,-50 24,-80 Z" fill="{shirt}" {_o(4)}/>')
    s.append(f'<path d="M-24,-80 Q0,-70 24,-80" fill="none" stroke="#fff" stroke-width="3" opacity=".5"/>')
    return "".join(s)


def _head(skin, back_hair=""):
    return (back_hair + f'<ellipse cx="-49" cy="-118" rx="7" ry="10" fill="{skin}" {_o(3.5)}/><ellipse cx="49" cy="-118" rx="7" ry="10" fill="{skin}" {_o(3.5)}/>'
            f'<ellipse cx="0" cy="-122" rx="50" ry="48" fill="{skin}" {_o(4)}/>')


def _spikes(color, n=9, r0=54, r1=92, cy=-128):
    pts = []
    for i in range(2 * n + 1):
        a = math.radians(190 + 160 * i / (2 * n))
        r = r1 if i % 2 else r0
        pts.append(f"{math.cos(a)*r:.0f},{cy+math.sin(a)*r*.95:.0f}")
    bang = "L46,-140 L34,-128 L24,-150 L10,-132 L-2,-152 L-16,-132 L-28,-150 L-40,-130 L-50,-140"
    return f'<path d="M{pts[0]} L{" L".join(pts[1:])} {bang} Z" fill="{color}" {_o(4)}/>'


def _bangs(color, top=-186):
    return (f'<path d="M-56,-112 Q-62,{top} 0,{top} Q62,{top} 56,-112 L48,-138 L36,-126 L26,-148 L12,-132 '
            f'L0,-150 L-14,-132 L-26,-148 L-38,-126 L-48,-138 Z" fill="{color}" {_o(4)}/>'
            f'<path d="M-28,{top+12} Q-10,{top+4} 10,{top+10}" fill="none" stroke="#fff" stroke-width="5" opacity=".45" stroke-linecap="round"/>')


def _star(cx, cy, r, fill=GOLD):
    p = []
    for i in range(10):
        a = math.radians(-90 + 36 * i)
        rr = r if i % 2 == 0 else r * .45
        p.append(f"{cx+math.cos(a)*rr:.1f},{cy+math.sin(a)*rr:.1f}")
    return f'<polygon points="{" ".join(p)}" fill="{fill}" {_o(3)}/>'


UP = [(-1, -54, -118), (1, 54, -118)]           # both arms up (joy)
WAVE = [(-1, -40, -40), (1, 56, -112)]          # one arm waving
PEACE = [(-1, -38, -42), (1, 50, -96)]


def char_hero(skin, rnd):      # spiky-haired hero, headband
    hair = rnd.choice(["#ff4d3d", "#2a2a66", "#ffb31a"])
    return (_body("#2f6bff", "#1d2b6b", "#ff4d3d", skin, UP, "#2f6bff") + _head(skin) + _spikes(hair)
            + '<path d="M-50,-146 Q0,-160 50,-146 L50,-136 Q0,-150 -50,-136 Z" fill="#e8f0ff" ' + _o(3) + '/>'
            + '<circle cx="0" cy="-148" r="7" fill="' + GOLD + '" ' + _o(2.5) + '/>' + _face(-114, "#2f6bff"))


def char_twin(skin, rnd):      # twin-tails magical girl
    hair = rnd.choice(["#ff6fb5", "#8f6bff", "#22c7c7"])
    tails = "".join(f'<path d="M{sx*44},-160 Q{sx*104},-150 {sx*92},-70 Q{sx*86},-40 {sx*70},-50 Q{sx*80},-100 {sx*44},-140 Z" fill="{hair}" {_o(4)}/>' for sx in (-1, 1))
    bows = "".join(f'<path d="M{sx*44},-160 l{sx*16},-16 l{sx*4},22 Z M{sx*44},-160 l{sx*-4},-22 l{sx*18},6 Z" fill="#fff" {_o(3)}/>' for sx in (-1, 1))
    return (_body("#b05cff", "#ffffff", "#ff6fb5", skin, WAVE, "#b05cff") + tails + _head(skin) + _bangs(hair) + bows
            + _star(30, -170, 11) + _face(-114, "#c0186b"))


def char_cap(skin, rnd):       # boy with cap
    cap = rnd.choice(["#ff4d3d", "#14b85a", "#ff9f1a"])
    return (_body("#14b85a", "#2f3a8f", "#fff", skin, PEACE, "#14b85a") + _head(skin)
            + '<path d="M-46,-136 L-56,-120 L-40,-128 L-30,-112 L-24,-130 Z" fill="#3b2a1a" ' + _o(3) + '/>'
            + f'<path d="M-54,-140 Q-54,-196 0,-196 Q54,-196 54,-140 Z" fill="{cap}" {_o(4)}/>'
            + f'<path d="M-6,-142 Q40,-150 84,-134 Q50,-128 -6,-136 Z" fill="{cap}" {_o(4)}/>'
            + '<path d="M-20,-176 a14,14 0 1,0 28,0 a14,14 0 1,0 -28,0" fill="#fff" ' + _o(3) + '/>' + _face(-114, "#7a4a1a"))


def char_bob(skin, rnd):       # short-hair girl with magic wand
    hair = rnd.choice(["#3b2a7a", "#ffcf3a", "#ff7a3d"])
    back = f'<path d="M-60,-120 Q-66,-190 0,-192 Q66,-190 60,-120 L62,-80 L-62,-80 Z" fill="{hair}" {_o(4)}/>'
    arms = [(-1, -40, -40), (1, 56, -100)]
    wand = f'<line x1="56" y1="-100" x2="78" y2="-150" stroke="{OL}" stroke-width="5"/>' + _star(80, -156, 16, "#ffe86b")
    return (_body("#ff6f91", "#ff6f91", "#3b2a7a", skin, arms, "#ffb3c6") + wand + _head(skin, back) + _bangs(hair, -190)
            + '<circle cx="-40" cy="-162" r="9" fill="#ff3d6e" ' + _o(3) + '/>' + _face(-114, "#2f9e6b"))


def char_dragon(skin, rnd):    # little round dragon mascot
    g = rnd.choice(["#3ccf6e", "#ff8a3d", "#5ab0ff"])
    return (f'<path d="M30,-40 Q90,-30 92,-80 Q96,-60 80,-36 Q60,-14 20,-24 Z" fill="{g}" {_o(4)}/>'
            + f'<path d="M-40,-100 Q-96,-140 -84,-70 Q-70,-90 -40,-80 Z M40,-100 Q96,-140 84,-70 Q70,-90 40,-80 Z" fill="#b38bff" {_o(4)}/>'
            + "".join(f'<ellipse cx="{x}" cy="-8" rx="16" ry="9" fill="{g}" {_o(3.5)}/>' for x in (-20, 20))
            + f'<ellipse cx="0" cy="-58" rx="46" ry="52" fill="{g}" {_o(4)}/><ellipse cx="0" cy="-50" rx="28" ry="36" fill="#fff3b0" {_o(3)}/>'
            + "".join(f'<path d="M{sx*20},-80 L{sx*52},-112" stroke="{OL}" stroke-width="18" stroke-linecap="round"/><path d="M{sx*20},-80 L{sx*52},-112" stroke="{g}" stroke-width="11" stroke-linecap="round"/>' for sx in (-1, 1))
            + "".join(f'<path d="M{sx*24},-160 L{sx*34},-194 L{sx*42},-156 Z" fill="{GOLD}" {_o(3.5)}/>' for sx in (-1, 1))
            + f'<ellipse cx="0" cy="-126" rx="54" ry="46" fill="{g}" {_o(4)}/>' + _face(-126, "#ff6f00"))


def char_bunny(skin, rnd):     # star-bunny mascot
    c = rnd.choice(["#ffffff", "#ffe3f1", "#e3f0ff"])
    ears = "".join(f'<ellipse cx="{sx*24}" cy="-196" rx="15" ry="42" transform="rotate({sx*14} {sx*24} -170)" fill="{c}" {_o(4)}/>'
                   f'<ellipse cx="{sx*24}" cy="-194" rx="7" ry="28" transform="rotate({sx*14} {sx*24} -170)" fill="#ff9ec4"/>' for sx in (-1, 1))
    return (ears + "".join(f'<ellipse cx="{x}" cy="-8" rx="15" ry="9" fill="{c}" {_o(3.5)}/>' for x in (-18, 18))
            + f'<ellipse cx="0" cy="-52" rx="40" ry="44" fill="{c}" {_o(4)}/>'
            + "".join(f'<path d="M{sx*22},-74 L{sx*50},-108" stroke="{OL}" stroke-width="18" stroke-linecap="round"/><path d="M{sx*22},-74 L{sx*50},-108" stroke="{c}" stroke-width="11" stroke-linecap="round"/>' for sx in (-1, 1))
            + f'<ellipse cx="0" cy="-122" rx="52" ry="46" fill="{c}" {_o(4)}/>' + _star(0, -158, 12) + _face(-120, "#7b3cff"))


CHARS = [char_hero, char_twin, char_dragon, char_cap, char_bob, char_bunny]


def kid(x, ground, h, color, pose, rnd, flip=1, kind=None):
    s = h / 210
    f = (kind or rnd.choice(CHARS))(rnd.choice(SKINS), rnd)
    out = [f'<g transform="translate({x:.0f},{ground:.0f}) scale({s*flip:.3f},{s:.3f})">',
           f'<ellipse cx="0" cy="0" rx="46" ry="8" fill="#000" opacity=".25"/>', f]
    if pose == "balloon":
        hx, hy = 54, -118
        for k in range(rnd.randint(1, 2)):
            bx, by = hx + rnd.uniform(-30, 40), hy - rnd.uniform(110, 160)
            c = rnd.choice(BALLOONS)
            out.append(f'<path d="M{hx},{hy} Q{(hx+bx)/2+12:.0f},{(hy+by)/2:.0f} {bx:.0f},{by+44:.0f}" fill="none" stroke="#ffffff" stroke-width="2.4" opacity=".85"/>')
            out.append(f'<ellipse cx="{bx:.0f}" cy="{by:.0f}" rx="34" ry="42" fill="{c}" stroke="#ffffff" stroke-width="3"/>')
            out.append(f'<ellipse cx="{bx-11:.0f}" cy="{by-15:.0f}" rx="8" ry="13" fill="#ffffff" opacity=".45"/>')
    out.append("</g>")
    return "".join(out)


def kids(x0, x1, ground, h, n, seed=7, flip=1):
    rnd = random.Random(seed)
    out = [f'<ellipse cx="{(x0+x1)/2:.0f}" cy="{ground:.0f}" rx="{(x1-x0)*.55:.0f}" ry="{h*.12:.0f}" fill="url(#ground)"/>']
    xs = [x0 + (x1 - x0) * (i + .5) / n for i in range(n)]
    for i, x in enumerate(xs):
        hh = h * rnd.uniform(.78, 1.0)
        out.append(kid(x + rnd.uniform(-.1, .1) * (x1 - x0) / n, ground, hh, KID_COLS[(i + seed) % len(KID_COLS)],
                       "balloon" if (i + seed) % 2 == 0 else "joy", rnd, flip if rnd.random() < .5 else -flip))
    return "".join(out)


def heart(cx, cy, s, color="#ffffff"):
    return (f'<path transform="translate({cx-s/2:.0f},{cy-s/2:.0f}) scale({s/24:.3f})" fill="none" stroke="{color}" stroke-width="1.8" '
            f'stroke-linecap="round" stroke-linejoin="round" d="M12 21s-7-4.4-9.5-9A5.5 5.5 0 0 1 12 6a5.5 5.5 0 0 1 9.5 6c-2.5 4.6-9.5 9-9.5 9z"/>')


def tagline(cx, y, fs, arabic=True):
    s = [f'<text x="{cx}" y="{y:.0f}" font-family="Dancing Script" font-weight="700" font-size="{fs:.0f}" fill="#ffffff" text-anchor="middle">Une journée pleine</text>',
         f'<text x="{cx}" y="{y+fs*1.15:.0f}" font-family="Dancing Script" font-weight="700" font-size="{fs:.0f}" fill="#ffffff" text-anchor="middle">de magie et de bonheur</text>',
         heart(cx, y + fs * 1.95, fs * .7)]
    bottom = y + fs * 2.45
    if arabic:
        s.append(f'<text x="{cx}" y="{y+fs*3.05:.0f}" font-family="Noto Kufi Arabic" font-weight="700" font-size="{fs*.62:.0f}" fill="{GOLD}" text-anchor="middle" direction="rtl">يومٌ مليء بالسحر والسعادة</text>')
        bottom = y + fs * 3.3
    return "".join(s), bottom


ICONS = {
    "web": '<g fill="none" stroke="#04103f" stroke-width="1.9" stroke-linecap="round"><circle cx="12" cy="12" r="9"/><ellipse cx="12" cy="12" rx="4" ry="9"/><path d="M3 12h18M5 7.5h14M5 16.5h14"/></g>',
    "ig": '<g fill="none" stroke="#04103f" stroke-width="2"><rect x="3.5" y="3.5" width="17" height="17" rx="5"/><circle cx="12" cy="12" r="4"/></g><circle cx="16.9" cy="7.1" r="1.2" fill="#04103f"/>',
    "fb": '<path fill="#04103f" d="M13.5 21v-7h2.4l.4-3h-2.8V9.2c0-.8.3-1.4 1.4-1.4h1.5V5.1c-.3 0-1.2-.1-2.2-.1-2.2 0-3.6 1.3-3.6 3.8V11H8.2v3h2.4v7z"/>',
    "tel": '<path fill="#04103f" d="M6.6 10.8a15 15 0 0 0 6.6 6.6l2.2-2.2c.3-.3.7-.4 1-.2 1.1.4 2.3.6 3.6.6.6 0 1 .4 1 1V20c0 .6-.4 1-1 1A17 17 0 0 1 3 4c0-.6.4-1 1-1h3.5c.6 0 1 .4 1 1 0 1.3.2 2.5.6 3.6.1.3 0 .7-.2 1z"/>',
}
SOCIAL = [("web", "website"), ("ig", "instagram"), ("fb", "facebook"), ("tel", "phone")]


def social_item(x, y, fs, key, txt):
    """Icon (gold disc) at x, text after it; y = vertical centre."""
    d = fs * 1.45
    return (f'<circle cx="{x+d/2:.0f}" cy="{y:.0f}" r="{d/2:.0f}" fill="{GOLD}"/>'
            f'<g transform="translate({x+d*.18:.0f},{y-d*.32:.0f}) scale({d*.64/24:.3f})">{ICONS[key]}</g>'
            f'<text x="{x+d*1.25:.0f}" y="{y+fs*.36:.0f}" font-family="Fredoka" font-weight="600" font-size="{fs:.0f}" fill="#ffffff">{esc(txt)}</text>')


def socials_row(cx, y, fs):
    """One centred line; each slot sized to its text. Returns svg for a dark band + items."""
    d = fs * 1.45
    widths = [d * 1.25 + len(CONFIG[f]) * fs * .56 for _, f in SOCIAL]
    gap, pad = fs * 1.4, fs * 1.1
    total = sum(widths) + gap * (len(widths) - 1)
    x = cx - total / 2
    s = [f'<rect x="{x-pad:.0f}" y="{y-fs*1.25:.0f}" width="{total+2*pad:.0f}" height="{fs*2.5:.0f}" rx="{fs*1.25:.0f}" fill="url(#band)" stroke="{GOLD}" stroke-width="{fs*.06:.1f}"/>']
    for (k, f), w in zip(SOCIAL, widths):
        s.append(social_item(x, y, fs, k, CONFIG[f]))
        x += w + gap
    return "".join(s)


def socials_col(x, y, fs, gap=1.75, items=SOCIAL):
    return "".join(social_item(x, y + i * fs * gap, fs, k, CONFIG[f]) for i, (k, f) in enumerate(items))


def svg(W, H, body):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="100%" height="100%">{DEFS}{body}</svg>'



# ------------------------------------------------------------------ style of the event photo
def title_photo(cx, top, width):
    """Gold calligraphy 'Child' on a pink/violet glow + gold star, over 'MEMORIES' in bold roman blue letters."""
    fs_c, fs_m = width * .34, width * .19
    yc = top + fs_c * .82
    ym = yc + fs_m * .98
    t = [f'<ellipse cx="{cx:.0f}" cy="{yc-fs_c*.3:.0f}" rx="{width*.42:.0f}" ry="{fs_c*.62:.0f}" fill="url(#haze)"/>',
         f'<ellipse cx="{cx:.0f}" cy="{yc-fs_c*.3:.0f}" rx="{width*.25:.0f}" ry="{fs_c*.38:.0f}" fill="url(#haze)" opacity=".7"/>']
    t.append(f'<text x="{cx:.0f}" y="{yc+fs_c*.04:.0f}" font-family="Lobster" font-size="{fs_c:.0f}" text-anchor="middle" fill="#3a0b4a" opacity=".55">Child</text>')
    t.append(f'<text x="{cx:.0f}" y="{yc:.0f}" font-family="Lobster" font-size="{fs_c:.0f}" text-anchor="middle" fill="url(#goldC)" '
             f'stroke="#7a3d00" stroke-width="{fs_c*.02:.1f}" paint-order="stroke">Child</text>')
    # gold star after the word
    sx, sy, r = cx + width * .36, yc - fs_c * .32, fs_c * .17
    pts = " ".join(f"{sx + (r if i % 2 == 0 else r*.45) * math.cos(math.radians(-90 + 36*i)):.0f},{sy + (r if i % 2 == 0 else r*.45) * math.sin(math.radians(-90 + 36*i)):.0f}" for i in range(10))
    t.append(f'<circle cx="{sx:.0f}" cy="{sy:.0f}" r="{r*1.6:.0f}" fill="url(#flare)" opacity=".8"/><polygon points="{pts}" fill="url(#goldC)" stroke="#a85d00" stroke-width="{r*.06:.1f}"/>')
    common = f'x="{cx-width/2:.0f}" font-family="Cinzel" font-weight="900" font-size="{fs_m:.0f}" textLength="{width:.0f}" lengthAdjust="spacingAndGlyphs"'
    t.append(f'<text {common} y="{ym+fs_m*.05:.0f}" fill="#06124a" stroke="#06124a" stroke-width="{fs_m*.12:.0f}" stroke-linejoin="round" opacity=".6">MEMORIES</text>')
    t.append(f'<text {common} y="{ym:.0f}" fill="url(#memB)" stroke="#ffffff" stroke-width="{fs_m*.045:.1f}" stroke-linejoin="round" paint-order="stroke">MEMORIES</text>')
    return "".join(t), ym + fs_m * .12


def magic_arc(x0, y0, x1, y1, lift, w, seed=1):
    """Thin white-gold sparkling arc (the 'magic trail' above the title in the photo)."""
    rnd = random.Random(seed)
    mx, my = (x0 + x1) / 2, min(y0, y1) - lift
    d = f"M{x0},{y0} Q{mx},{my} {x1},{y1}"
    s = [f'<path d="{d}" fill="none" stroke="url(#arc)" stroke-width="{w*k:.1f}" stroke-linecap="round" opacity="{o}"/>' for k, o in ((4, .15), (2, .35), (.7, 1))]
    for _ in range(70):
        t = rnd.random()
        bx = (1-t)**2*x0 + 2*(1-t)*t*mx + t*t*x1
        by = (1-t)**2*y0 + 2*(1-t)*t*my + t*t*y1
        s.append(f'<circle cx="{bx+rnd.uniform(-1,1)*w*6:.0f}" cy="{by+rnd.uniform(-1,1)*w*6:.0f}" r="{w*rnd.uniform(.2,.7):.1f}" fill="{rnd.choice(["#ffffff", "#ffe9a0"])}" opacity="{rnd.uniform(.5,1):.2f}"/>')
    s.append(sparkle(round(x1), round(y1), round(w * 6), "#ffffff"))
    return "".join(s)


def flare(cx, cy, w):
    """Golden light burst under the group, like the photo."""
    s = [f'<ellipse cx="{cx:.0f}" cy="{cy:.0f}" rx="{w*.5:.0f}" ry="{w*.08:.0f}" fill="url(#flare)" opacity=".85"/>',
         f'<rect x="{cx-w*.5:.0f}" y="{cy-w*.004:.0f}" width="{w:.0f}" height="{w*.008:.1f}" fill="url(#flareLine)"/>',
         f'<ellipse cx="{cx:.0f}" cy="{cy:.0f}" rx="{w*.09:.0f}" ry="{w*.05:.0f}" fill="url(#flare)"/>']
    for a in range(-80, 81, 20):
        r = math.radians(a - 90)
        s.append(f'<line x1="{cx:.0f}" y1="{cy:.0f}" x2="{cx+math.cos(r)*w*.12:.0f}" y2="{cy+math.sin(r)*w*.12:.0f}" stroke="#ffe7a0" stroke-width="{w*.003:.1f}" opacity=".7"/>')
    return "".join(s)


def crowd(x0, x1, ground, h, seed=3, front=5, back=6, pb=.45):
    """Dense two-row group of children (in place of the cartoon characters)."""
    rnd = random.Random(seed)
    out = []
    for row, n, sc, dy in (("b", back, .82, -h * .18), ("f", front, 1.0, 0)):
        xs = [x0 + (x1 - x0) * (i + .5) / n for i in range(n)]
        for i, x in enumerate(xs):
            pose = "balloon" if rnd.random() < pb else "joy"
            out.append(kid(x + rnd.uniform(-.12, .12) * (x1 - x0) / n, ground + dy, h * sc * rnd.uniform(.88, 1),
                           None, pose, rnd, 1 if rnd.random() < .5 else -1, CHARS[(i * 2 + (row == "b") * 3 + seed) % len(CHARS)]))
    return "".join(out)


def tagline_photo(cx, y, fs):
    s = [f'<text x="{cx}" y="{y:.0f}" font-family="Grand Hotel" font-size="{fs:.0f}" fill="#ffffff" text-anchor="middle">Une journée pleine</text>',
         f'<text x="{cx}" y="{y+fs*1.15:.0f}" font-family="Grand Hotel" font-size="{fs:.0f}" fill="#ffffff" text-anchor="middle">de magie et de bonheur</text>']
    hy = y + fs * 2.05
    s.append(heart(cx, hy, fs * .75))
    for sgn in (-1, 1):
        s.append(f'<path d="M{cx+sgn*fs*.55:.0f},{hy+fs*.2:.0f} Q{cx+sgn*fs*1.5:.0f},{hy+fs*.32:.0f} {cx+sgn*fs*2.6:.0f},{hy+fs*.12:.0f}" fill="none" stroke="#ffffff" stroke-width="{fs*.035:.1f}" stroke-linecap="round"/>')
    return "".join(s), hy + fs * .5


def socials_line(cx, y, fs, items=SOCIAL):
    """Discreet single line of contacts (no box)."""
    d = fs * 1.45
    widths = [d * 1.25 + len(CONFIG[f]) * fs * .56 for _, f in items]
    gap = fs * 1.3
    total = sum(widths) + gap * (len(widths) - 1)
    x = cx - total / 2
    out = []
    for (k, f), w in zip(items, widths):
        out.append(social_item(x, y, fs, k, CONFIG[f]))
        x += w + gap
    return "".join(out)


def bg_photo(W, H, seed):
    u = min(W, H)
    return (background(W, H, seed, 1.0)
            + f'<ellipse cx="{W*.5:.0f}" cy="{H*.5:.0f}" rx="{W*.6:.0f}" ry="{H*.5:.0f}" fill="url(#glow)"/>')


# ------------------------------------------------------------------ layouts (mm) — matching the event photo
def center_banner():                     # 9 m x 2 m
    W, H = 9000, 2000
    b = [bg_photo(W, H, 11)]
    b.append(magic_arc(5600, 330, 8700, 1500, 500, 10, 4))
    b.append(magic_arc(300, 1300, 2700, 250, 250, 7, 6))
    b.append(logo(W / 2, 45, 760))
    t, bottom = title_photo(W / 2, 520, 2500)
    b.append(t)
    b.append(flare(1550, 1850, 2600)); b.append(flare(7450, 1850, 2600))
    b.append(crowd(200, 2900, 1880, 900, seed=3))
    b.append(crowd(6100, 8800, 1880, 900, seed=8))
    b.append(morocco_flag(8650, 90, 230))
    b.append(socials_line(W / 2, 1895, 56))
    return W, H, b


def vertical_banner():                   # 2 m x 6 m
    W, H = 2000, 6000
    b = [bg_photo(W, H, 21)]
    b.append(logo(W / 2, 200, 1500))
    b.append(magic_arc(120, 2200, 1880, 1500, 700, 8, 3))
    t, bottom = title_photo(W / 2, 1450, 1800)
    b.append(t)
    b.append(flare(W / 2, 4330, 1900))
    b.append(crowd(300, 1700, 4320, 1150, seed=5, front=3, back=4, pb=.2))
    tg, tb = tagline_photo(W / 2, 4720, 200)
    b.append(tg)
    b.append(morocco_flag(1700, 60, 170))
    b.append(socials_col(330, 5470, 62, 1.6, SOCIAL[:2]))
    b.append(socials_col(330, 5470 + 62 * 3.2, 62, 1.6, SOCIAL[2:]))
    return W, H, b


def poster():                            # 1 m x 1.5 m
    W, H = 1000, 1500
    b = [bg_photo(W, H, 31)]
    b.append(logo(W / 2, 40, 480))
    b.append(magic_arc(50, 560, 950, 380, 200, 4, 3))
    t, bottom = title_photo(W / 2, 360, 820)
    b.append(t)
    b.append(flare(W / 2, 1070, 950))
    b.append(crowd(70, 930, 1060, 240, seed=2, front=4, back=5, pb=0))
    tg, tb = tagline_photo(W / 2, 1150, 66)
    b.append(tg)
    b.append(morocco_flag(860, 30, 90))
    b.append(socials_line(W / 2, 1440, 20, SOCIAL[:2]))
    b.append(socials_line(W / 2, 1474, 20, SOCIAL[2:]))
    return W, H, b


def pole_flag():                         # 0.8 m x 2 m — logo only, like the photo
    W, H = 800, 2000
    b = [f'<rect width="{W}" height="{H}" fill="#0d2470"/>',
         f'<ellipse cx="{W/2}" cy="{H*.42}" rx="{W*.7}" ry="{H*.35}" fill="url(#glow)" opacity=".5"/>']
    b.append(logo(W / 2, 640, 700))
    b.append(socials_col(110, 1640, 34, 1.7, SOCIAL[:2]))
    return W, H, b


SIGN_ICONS = {
    "general": [(-46, 10, .78, None), (0, 10, 1.0, None), (46, 10, .78, None)],
    "family":  [(-26, 10, 1.0, None), (30, 10, .66, None)],
    "kids":    [(0, 10, 1.0, None)],
}


def person(x, ground, h, color, joy=False):
    s = h / 100
    arms = ('<path d="M-12,-62 Q-24,-74 -28,-92 M12,-62 Q24,-74 28,-92" fill="none" stroke="C" stroke-width="7" stroke-linecap="round"/>' if joy
            else '<path d="M-14,-62 Q-22,-44 -24,-30 M14,-62 Q22,-44 24,-30" fill="none" stroke="C" stroke-width="7" stroke-linecap="round"/>').replace("C", color)
    return (f'<g transform="translate({x},{ground}) scale({s:.3f})">{arms}'
            f'<path d="M-15,-68 Q0,-74 15,-68 L19,-26 L-19,-26Z" fill="{color}"/>'
            f'<rect x="-11" y="-30" width="9" height="30" rx="4.5" fill="{color}"/><rect x="2" y="-30" width="9" height="30" rx="4.5" fill="{color}"/>'
            f'<circle cx="0" cy="-84" r="12" fill="{color}"/></g>')


def sign(kind, ar, fr):                  # 60 x 40 cm — navy board, white frame, white pictogram + Arabic
    W, H = 600, 400
    b = [f'<rect width="{W}" height="{H}" fill="#0d2470"/>',
         f'<rect x="16" y="16" width="568" height="368" rx="22" fill="none" stroke="#ffffff" stroke-width="7"/>']
    for dx, _, sc, _c in SIGN_ICONS[kind]:
        b.append(person(300 + dx, 185, 135 * sc, "#ffffff", joy=(kind == "kids")))
    b.append(f'<text x="300" y="300" font-family="Noto Kufi Arabic" font-weight="800" font-size="74" fill="#ffffff" text-anchor="middle" direction="rtl">{ar}</text>')
    b.append(f'<text x="300" y="352" font-family="Fredoka" font-weight="600" font-size="30" fill="#bcd6ff" text-anchor="middle">{fr}</text>')
    return W, H, b


# ================================================================== v4 — same design as the association's own poster
EVENT = {
    "date_fr": "2 JANVIER 2027", "date_ar": "2 يناير 2027", "time": "14:30",
    "place_ar": "المركب الثقافي بالناظور",
    "tickets_ar": "التذاكر متوفرة هنا",
    "price_ar": "70 DH للشخص - 200 DH لأربعة أشخاص",
    "charity_ar": "ثمن التذاكر تبرع لعمل خيري",
}
CONFIG["website"] = "www.amalmakers.kesug.com"


def _img(name):
    p = ROOT / "assets" / name
    from PIL import Image as _I
    w, h = _I.open(p).size
    return "data:image/png;base64," + base64.b64encode(p.read_bytes()).decode(), w / h


ART, ART_AR = _img("cm_art.png")
TTL, TTL_AR = _img("cm_title.png")

DEFS_V4 = """<defs>
<linearGradient id="pbg" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#0c1c72"/><stop offset=".35" stop-color="#1a37a6"/><stop offset=".62" stop-color="#1f42b4"/><stop offset="1" stop-color="#0d1c6e"/></linearGradient>
<radialGradient id="teal" cx=".5" cy=".5" r=".5">
  <stop offset="0" stop-color="#4f86ff" stop-opacity=".55"/><stop offset=".5" stop-color="#2f5ce0" stop-opacity=".22"/><stop offset="1" stop-color="#2f5ce0" stop-opacity="0"/></radialGradient>
<radialGradient id="cyan" cx=".5" cy=".5" r=".5">
  <stop offset="0" stop-color="#8a6bff" stop-opacity=".55"/><stop offset=".5" stop-color="#5a46d8" stop-opacity=".22"/><stop offset="1" stop-color="#5a46d8" stop-opacity="0"/></radialGradient>
<radialGradient id="warm" cx=".5" cy=".5" r=".5">
  <stop offset="0" stop-color="#ffcf6b" stop-opacity=".35"/><stop offset="1" stop-color="#ffcf6b" stop-opacity="0"/></radialGradient>
<linearGradient id="pill" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#0d1f7a" stop-opacity=".9"/><stop offset="1" stop-color="#081457" stop-opacity=".94"/></linearGradient>
<linearGradient id="goldLine" x1="0" y1="0" x2="1" y2="0">
  <stop offset="0" stop-color="#ffd36b" stop-opacity="0"/><stop offset=".5" stop-color="#ffe9a8"/><stop offset="1" stop-color="#ffd36b" stop-opacity="0"/></linearGradient>
<linearGradient id="goldTxt" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#fff4c9"/><stop offset=".55" stop-color="#ffd567"/><stop offset="1" stop-color="#f0a92a"/></linearGradient>
</defs>"""


def bg_poster(W, H, seed=1, glows=()):
    rnd = random.Random(seed)
    u = min(W, H)
    s = [DEFS_V4, f'<rect width="{W}" height="{H}" fill="url(#pbg)"/>']
    for gx, gy, rx, ry, g in glows:
        s.append(f'<ellipse cx="{gx:.0f}" cy="{gy:.0f}" rx="{rx:.0f}" ry="{ry:.0f}" fill="url(#{g})"/>')
    for _ in range(int(10 * W * H / u / u)):                           # bokeh
        s.append(f'<circle cx="{rnd.uniform(0,W):.0f}" cy="{rnd.uniform(0,H):.0f}" r="{u*rnd.uniform(.03,.09):.0f}" fill="url(#bokeh)"/>')
    for _ in range(int(520 * W * H / u / u)):                          # gold fairy dust / fireflies
        c = rnd.choice(["#ffd76a", "#ffe9a8", "#fff", "#ffc23d", "#9fe8ff"])
        s.append(f'<circle cx="{rnd.uniform(0,W):.0f}" cy="{rnd.uniform(0,H):.0f}" r="{u*rnd.uniform(.0012,.0045):.1f}" fill="{c}" opacity="{rnd.uniform(.35,1):.2f}"/>')
    for _ in range(int(14 * W * H / u / u)):
        s.append(sparkle(round(rnd.uniform(0, W)), round(rnd.uniform(0, H)), round(u * rnd.uniform(.007, .016)),
                         rnd.choice(["#ffffff", "#ffe08a"]), round(rnd.uniform(.6, 1), 2)))
    return "".join(s)


def art(cx, y, w, src=None):
    src = src or (ART, ART_AR)
    h = w / src[1]
    return f'<image href="{src[0]}" x="{cx-w/2:.0f}" y="{y:.0f}" width="{w:.0f}" height="{h:.0f}" preserveAspectRatio="none"/>'


def T(x, y, txt, fs, fill="#ffffff", font="Noto Kufi Arabic", weight=800, anchor="middle", rtl=False, extra=""):
    d = ' direction="rtl"' if rtl else ""
    return (f'<text x="{x:.0f}" y="{y:.0f}" font-family="{font}" font-weight="{weight}" font-size="{fs:.0f}" fill="{fill}" '
            f'text-anchor="{anchor}"{d} stroke="#08124f" stroke-width="{fs*.06:.1f}" paint-order="stroke" stroke-linejoin="round" {extra}>{esc(txt)}</text>')


def sep(x, y, h, color="#ffe08a"):
    return f'<rect x="{x-h*.02:.1f}" y="{y-h*.82:.0f}" width="{h*.04:.1f}" height="{h:.0f}" rx="{h*.02:.1f}" fill="{color}" opacity=".9"/>'


def date_block(cx, y, fs):
    """2 JANVIER 2027 | 2 يناير 2027   /   14:30 | المركب الثقافي بالناظور  — like the poster."""
    g = fs * .55
    wl = len(EVENT["date_fr"]) * fs * .74
    wr = len(EVENT["date_ar"]) * fs * .55
    x0 = cx - (wl + wr + g * 2) / 2
    s = [T(x0 + wl, y, EVENT["date_fr"], fs, "#ffffff", "Cinzel", 900, "end"),
         sep(x0 + wl + g, y, fs * 1.05),
         T(x0 + wl + 2 * g, y, EVENT["date_ar"], fs, "#ffffff", anchor="start", rtl=False, extra='unicode-bidi="plaintext"')]
    f2 = fs * .82
    y2 = y + fs * 1.45
    wt = len(EVENT["time"]) * f2 * .62
    wp = len(EVENT["place_ar"]) * f2 * .52
    x1 = cx - (wt + wp + g * 2) / 2
    s += [T(x1 + wt, y2, EVENT["time"], f2, "url(#goldTxt)", "Fredoka", 700, "end"),
          sep(x1 + wt + g, y2, f2 * 1.05),
          T(x1 + wt + 2 * g + wp / 2, y2, EVENT["place_ar"], f2, "url(#goldTxt)", rtl=True)]
    return "".join(s)


def tickets(cx, y, w):
    """Rounded glowing ticket box exactly like the poster's."""
    h = w * .33
    fs = w * .085
    s = [f'<rect x="{cx-w/2-w*.01:.0f}" y="{y-w*.01:.0f}" width="{w*1.02:.0f}" height="{h+w*.02:.0f}" rx="{h/2+w*.01:.0f}" fill="none" stroke="#ffd76a" stroke-width="{w*.012:.1f}" opacity=".25"/>',
         f'<rect x="{cx-w/2:.0f}" y="{y:.0f}" width="{w:.0f}" height="{h:.0f}" rx="{h/2:.0f}" fill="url(#pill)" stroke="#ffd76a" stroke-width="{w*.004:.1f}"/>',
         T(cx, y + h * .36, EVENT["tickets_ar"], fs, "url(#goldTxt)", rtl=True),
         sparkle(round(cx - w * .36), round(y + h * .24), round(w * .018), "#ffe9a8"),
         sparkle(round(cx + w * .36), round(y + h * .3), round(w * .014), "#ffe9a8"),
         f'<rect x="{cx-w*.3:.0f}" y="{y+h*.47:.0f}" width="{w*.6:.0f}" height="{w*.003:.1f}" fill="url(#goldLine)"/>',
         f'<path d="M{cx},{y+h*.445:.0f} l{w*.008:.1f},{w*.007:.1f} l-{w*.008:.1f},{w*.007:.1f} l-{w*.008:.1f},-{w*.007:.1f}Z" fill="#ffe08a"/>',
         T(cx, y + h * .68, EVENT["price_ar"], fs * .54, "#ffffff", rtl=True),
         T(cx, y + h * .87, "♥ " + EVENT["charity_ar"] + " ♥", fs * .42, "#ffd76a", weight=700, rtl=True)]
    return "".join(s)


def website(cx, y, fs):
    return T(cx, y, CONFIG["website"], fs, "#ffffff", "Fredoka", 600, extra=f'letter-spacing="{fs*.04:.1f}"')


def center_banner():                     # 9 m x 2 m
    W, H = 9000, 2000
    b = [bg_poster(W, H, 21, [(4500, 1000, 2600, 1200, "teal"), (1500, 1200, 1800, 900, "teal"),
                              (7600, 1500, 1900, 900, "cyan"), (4500, 1500, 1600, 500, "warm")])]
    b.append(swirl(700, 1830, 8300, 1700, 260, 9, seed=8))
    aw = 1960 * ART_AR
    b.append(art(W / 2, 20, aw))
    L = (W / 2 - aw / 2) / 2                      # centre of left zone
    R = W - L
    b.append(logo(L, 1000 - 2400 / LOGO_AR / 2, 2400))
    b.append(tagline_photo(R, 700, 270)[0])
    b.append(website(R, 1640, 140))
    return W, H, b


def vertical_banner():                   # 2 m x 6 m
    W, H = 2000, 6000
    b = [bg_poster(W, H, 22, [(1000, 2300, 1500, 1500, "teal"), (1700, 5600, 1100, 900, "cyan"), (1000, 2700, 1100, 500, "warm")])]
    b.append(logo(W / 2, 450, 1750))
    b.append(art(W / 2, 1650, 2000))
    b.append(swirl(-100, 3250, 2100, 3150, 140, 7, seed=4))
    b.append(tagline_photo(W / 2, 3800, 235)[0])
    b.append(website(W / 2, 4850, 110))
    return W, H, b


def poster():                            # 1 m x 1.5 m
    W, H = 1000, 1500
    b = [bg_poster(W, H, 23, [(500, 700, 760, 700, "teal"), (900, 1450, 600, 400, "cyan")])]
    b.append(logo(W / 2, 50, 540))
    b.append(art(W / 2, 340, 1000))
    b.append(tagline_photo(W / 2, 1195, 82)[0])
    b.append(website(W / 2, 1470, 36))
    return W, H, b


def pole_flag():                         # 0.8 m x 2 m
    W, H = 800, 2000
    b = [bg_poster(W, H, 24, [(400, 1050, 700, 700, "teal"), (650, 1900, 500, 400, "cyan")])]
    b.append(logo(W / 2, 160, 700))
    b.append(art(W / 2, 800, 780, (TTL, TTL_AR)))
    b.append(tagline_photo(W / 2, 1380, 64)[0])
    b.append(website(W / 2, 1700, 36))
    return W, H, b


def sign(kind, ar, fr):                  # 60 x 40 cm
    W, H = 600, 400
    b = [bg_poster(W, H, 25, [(300, 200, 400, 260, "teal")]),
         f'<rect x="16" y="16" width="568" height="368" rx="22" fill="none" stroke="#ffd76a" stroke-width="7"/>']
    for dx, _, sc, _c in SIGN_ICONS[kind]:
        b.append(person(300 + dx, 185, 135 * sc, "#ffffff", joy=(kind == "kids")))
    b.append(T(300, 300, ar, 74, "#ffffff", rtl=True))
    b.append(T(300, 352, fr, 30, "url(#goldTxt)", "Fredoka", 600))
    return W, H, b


# ================================================================== v5 — full-bleed composition like the event photo
def _jpg(name):
    p = ROOT / "assets" / name
    return "data:image/jpeg;base64," + base64.b64encode(p.read_bytes()).decode()


CROWD_L, CROWD_R, CROWD = _img("cm_crowd_L.png"), _img("cm_crowd_R.png"), _img("cm_crowd.png")
ARCH = _img("cm_title_arch.png")
BGTEX = _jpg("cm_bgtex.jpg")

DEFS_V5 = """<defs>
<radialGradient id="ray" cx=".5" cy=".5" r=".5">
  <stop offset="0" stop-color="#ffffff" stop-opacity=".55"/><stop offset=".35" stop-color="#cfe0ff" stop-opacity=".18"/><stop offset="1" stop-color="#cfe0ff" stop-opacity="0"/></radialGradient>
<radialGradient id="vig" cx=".5" cy=".5" r=".72">
  <stop offset=".55" stop-color="#050b3d" stop-opacity="0"/><stop offset="1" stop-color="#050b3d" stop-opacity=".75"/></radialGradient>
<radialGradient id="halo" cx=".5" cy=".5" r=".5">
  <stop offset="0" stop-color="#ffe2a0" stop-opacity=".55"/><stop offset=".35" stop-color="#c76cff" stop-opacity=".28"/><stop offset="1" stop-color="#5a46d8" stop-opacity="0"/></radialGradient>
<linearGradient id="fadeTop" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#0c1c72" stop-opacity=".9"/><stop offset="1" stop-color="#0c1c72" stop-opacity="0"/></linearGradient>
</defs>"""


def scene(W, H, seed, glows):
    """Royal-blue sky + the poster's own magic forest, softly blurred, + dust + vignette."""
    return (bg_poster(W, H, seed, glows) + DEFS_V5
            + f'<image href="{BGTEX}" x="0" y="0" width="{W}" height="{H}" preserveAspectRatio="xMidYMid slice" opacity=".33" style="mix-blend-mode:screen"/>')


def rays(cx, cy, R, n=28, seed=1):
    rnd = random.Random(seed)
    s = [f'<g opacity=".55">']
    for i in range(n):
        a = 2 * math.pi * i / n + rnd.uniform(-.05, .05)
        da = rnd.uniform(.025, .06)
        r = R * rnd.uniform(.7, 1)
        s.append(f'<path d="M{cx:.0f},{cy:.0f} L{cx+math.cos(a-da)*r:.0f},{cy+math.sin(a-da)*r:.0f} L{cx+math.cos(a+da)*r:.0f},{cy+math.sin(a+da)*r:.0f}Z" fill="url(#ray)"/>')
    s.append("</g>")
    return "".join(s)


def floor(cx, y, w):
    return (f'<ellipse cx="{cx:.0f}" cy="{y:.0f}" rx="{w/2:.0f}" ry="{w*.06:.0f}" fill="url(#flare)" opacity=".7"/>'
            f'<rect x="{cx-w/2:.0f}" y="{y-w*.0025:.0f}" width="{w:.0f}" height="{w*.005:.1f}" fill="url(#flareLine)"/>')


def pic(src, x, y, w=None, h=None):
    if w is None:
        w = h * src[1]
    h = w / src[1]
    return f'<image href="{src[0]}" x="{x:.0f}" y="{y:.0f}" width="{w:.0f}" height="{h:.0f}" preserveAspectRatio="none"/>'


def hero(xc, ytop, k):
    """Arch title + all characters re-assembled at the poster's own proportions (no seam)."""
    return (pic(ARCH, xc + (150 - 579) * k, ytop, w=860 * k)
            + floor(xc, ytop + 770 * k, 1000 * k)
            + pic(CROWD, xc + (40 - 579) * k, ytop + 326 * k, w=1078 * k))


def vignette(W, H):
    return f'<rect width="{W}" height="{H}" fill="url(#vig)"/>'


def center_banner():                     # 9 m x 2 m — logo top-centre, title centre, characters both sides
    W, H = 9000, 2000
    b = [scene(W, H, 31, [(4500, 1050, 2600, 1100, "teal"), (1400, 1300, 1800, 900, "cyan"), (7600, 1300, 1800, 900, "cyan")])]
    b.append(rays(4500, 1150, 2600, 36, 3))
    b.append(f'<ellipse cx="4500" cy="1150" rx="1900" ry="900" fill="url(#halo)"/>')
    hl = 1960
    wl = hl * CROWD_L[1]; wr = hl * CROWD_R[1]
    b.append(floor(1350, 1960, 3200)); b.append(floor(7650, 1960, 3200))
    b.append(pic(CROWD_L, 60, H - hl, h=hl))
    b.append(pic(CROWD_R, W - 60 - wr, H - hl, h=hl))
    aw = 3000
    b.append(pic(ARCH, 4500 - aw / 2, 470, w=aw))
    b.append(logo(4500, 25, 800))
    b.append(website(4500, 1945, 80))
    b.append(vignette(W, H))
    return W, H, b


def vertical_banner():                   # 2 m x 6 m
    W, H = 2000, 6000
    b = [scene(W, H, 32, [(1000, 2300, 1400, 1500, "teal"), (1000, 3300, 1300, 900, "cyan")])]
    b.append(rays(1000, 2300, 1900, 30, 4))
    b.append(f'<ellipse cx="1000" cy="2300" rx="1100" ry="900" fill="url(#halo)"/>')
    b.append(logo(W / 2, 350, 1700))
    b.append(hero(1000, 1600, 2.3))
    b.append(tagline_photo(W / 2, 3900, 240)[0])
    b.append(website(W / 2, 4800, 105))
    b.append(vignette(W, H))
    return W, H, b


def poster():                            # 1 m x 1.5 m
    W, H = 1000, 1500
    b = [scene(W, H, 33, [(500, 720, 700, 650, "teal"), (500, 1050, 650, 400, "cyan")])]
    b.append(rays(500, 640, 850, 30, 6))
    b.append(f'<ellipse cx="500" cy="640" rx="560" ry="430" fill="url(#halo)"/>')
    b.append(logo(W / 2, 40, 520))
    b.append(hero(500, 320, 1.05))
    b.append(tagline_photo(W / 2, 1235, 62)[0])
    b.append(website(W / 2, 1462, 30))
    b.append(vignette(W, H))
    return W, H, b


def pole_flag():                         # 0.8 m x 2 m
    W, H = 800, 2000
    b = [scene(W, H, 34, [(400, 1000, 700, 700, "teal")])]
    b.append(rays(400, 1000, 900, 26, 7))
    b.append(logo(W / 2, 140, 700))
    b.append(pic(ARCH, -40, 800, w=880))
    b.append(tagline_photo(W / 2, 1460, 62)[0])
    b.append(website(W / 2, 1790, 34))
    b.append(vignette(W, H))
    return W, H, b


JOBS = [
    ("1_banniere_centrale_9x2m", center_banner, 2),
    ("2_banniere_verticale_2x6m", vertical_banner, 2),
    ("3_affiche_chevalet_1x1.5m", poster, 1),
    ("4_drapeau_lampadaire_0.8x2m", pole_flag, 1),
    ("5_panneau_entree_generale_60x40cm", lambda: sign("general", "الدخول العام", "Entrée générale"), 1),
    ("6_panneau_familles_60x40cm", lambda: sign("family", "العائلات", "Familles"), 1),
    ("7_panneau_enfants_60x40cm", lambda: sign("kids", "الأطفال", "Enfants"), 1),
]

FONTS = ("https://fonts.googleapis.com/css2?family=Pacifico&family=Lobster&family=Cinzel:wght@900&family=Grand+Hotel&family=Fredoka:wght@600;700"
         "&family=Dancing+Script:wght@700&family=Noto+Kufi+Arabic:wght@700;800&display=block")

if __name__ == "__main__":
    (OUT / "html").mkdir(parents=True, exist_ok=True)
    manifest = []
    for name, fn, scale in JOBS:
        W, H, body = fn()
        doc = (f'<!DOCTYPE html><html><head><meta charset="utf-8"><link rel="stylesheet" href="{FONTS}">'
               f'<style>@page{{size:{W/scale}mm {H/scale}mm;margin:0}}html,body{{margin:0;padding:0;background:#030b33}}'
               f'svg{{display:block;width:100vw;height:100vh}}</style></head><body>{svg(W, H, "".join(body))}</body></html>')
        (OUT / "html" / f"{name}.html").write_text(doc, encoding="utf-8")
        manifest.append({"name": name, "w": W, "h": H, "scale": scale})
    (OUT / "html" / "manifest.json").write_text(json.dumps(manifest, indent=1))
    print("\n".join(f"{m['name']}: {m['w']}x{m['h']} mm (PDF 1:{m['scale']})" for m in manifest))
