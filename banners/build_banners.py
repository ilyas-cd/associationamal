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
    "website":   "www.votre-site.ma",           # <-- votre site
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
  <stop offset="0" stop-color="#030b33"/><stop offset=".45" stop-color="#0a2a8f"/><stop offset="1" stop-color="#051444"/></linearGradient>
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


def kid(x, ground, h, color, pose, rnd, flip=1):
    """Flat 'sticker' child: pose 'joy' (both arms up) or 'balloon' (one arm up holding strings)."""
    s = h / 200
    out = [f'<g transform="translate({x:.0f},{ground:.0f}) scale({s*flip:.3f},{s:.3f})">']
    rim = 'stroke="#ffffff" stroke-width="5" stroke-linejoin="round" paint-order="stroke"'
    arm = f'fill="none" stroke="{color}" stroke-width="12" stroke-linecap="round"'
    if pose == "joy":
        out.append(f'<path d="M-20,-128 Q-44,-146 -56,-182" {arm}/><path d="M20,-128 Q44,-146 56,-182" {arm}/>')
    else:
        out.append(f'<path d="M20,-128 Q36,-150 40,-188" {arm}/><path d="M-20,-126 Q-36,-100 -40,-74" {arm}/>')
    out.append(f'<rect x="-19" y="-64" width="14" height="64" rx="7" fill="{color}" {rim}/><rect x="5" y="-64" width="14" height="64" rx="7" fill="{color}" {rim}/>')
    out.append(f'<path d="M-24,-140 Q0,-150 24,-140 L34,-58 Q0,-50 -34,-58 Z" fill="{color}" {rim}/>')
    out.append(f'<circle cx="0" cy="-170" r="23" fill="{color}" {rim}/>')
    out.append('<path d="M-8,-166 Q0,-158 8,-166" fill="none" stroke="#ffffff" stroke-width="3.5" stroke-linecap="round"/>')
    if pose != "joy":
        hx, hy = 40, -190
        for k in range(rnd.randint(1, 3)):
            bx, by = hx + rnd.uniform(-45, 45), hy - rnd.uniform(95, 150)
            c = rnd.choice(BALLOONS)
            out.append(f'<path d="M{hx},{hy} Q{(hx+bx)/2+12:.0f},{(hy+by)/2:.0f} {bx:.0f},{by+44:.0f}" fill="none" stroke="#ffffff" stroke-width="2.4" opacity=".85"/>')
            out.append(f'<ellipse cx="{bx:.0f}" cy="{by:.0f}" rx="34" ry="42" fill="{c}" stroke="#ffffff" stroke-width="3"/>')
            out.append(f'<ellipse cx="{bx-11:.0f}" cy="{by-15:.0f}" rx="8" ry="13" fill="#ffffff" opacity=".45"/>')
            out.append(f'<path d="M{bx-6:.0f},{by+48:.0f} L{bx+6:.0f},{by+48:.0f} L{bx:.0f},{by+40:.0f}Z" fill="{c}" stroke="#ffffff" stroke-width="2"/>')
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


# ------------------------------------------------------------------ layouts (mm)
def center_banner():                     # 9 m x 2 m
    W, H = 9000, 2000
    b = [background(W, H, 11), swirl(2600, 820, 6500, 620, 380, 14, 5)]
    b.append(space([("p", 600, 380, 210, 0, True), ("p", 8450, 330, 170, 1, True), ("p", 2950, 260, 70, 2, False),
                    ("p", 6150, 230, 90, 3, False), ("s", 1900, 200, 600), ("s", 7700, 150, 520)]))
    b.append(logo(W / 2, 40, 700))
    b.append(morocco_flag(4950, 80, 280))
    t, bottom = title(W / 2, 580, 2400)
    b.append(t)
    b.append(kids(250, 2700, 1950, 760, 5, seed=3))
    b.append(kids(6300, 8750, 1950, 760, 5, seed=8))
    b.append(socials_row(W / 2, 1800, 74))
    return W, H, b


def vertical_banner():                   # 2 m x 6 m
    W, H = 2000, 6000
    b = [background(W, H, 21), swirl(150, 1650, 1850, 1350, 300, 10, 9)]
    b.append(space([("p", 1720, 330, 150, 0, True), ("p", 280, 3000, 130, 1, True), ("p", 1790, 3150, 70, 2, False),
                    ("s", 1500, 2700, 450)]))
    b.append(logo(W / 2, 330, 1250))
    b.append(morocco_flag(160, 150, 300))
    t, bottom = title(W / 2, 1180, 1760)
    b.append(t)
    b.append(kids(110, 1890, 4330, 1050, 4, seed=5))
    tg, tb = tagline(W / 2, 4620, 190)
    b.append(tg)
    b.append(f'<rect x="170" y="{tb+60:.0f}" width="1660" height="{6000-tb-220:.0f}" rx="80" fill="url(#band)" stroke="{GOLD}" stroke-width="6"/>')
    b.append(socials_col(290, tb + 190, 74, 1.72))
    return W, H, b


def poster():                            # 1 m x 1.5 m (stands on the ground)
    W, H = 1000, 1500
    b = [background(W, H, 31), swirl(60, 520, 940, 420, 120, 4, 4)]
    b.append(space([("p", 885, 110, 60, 0, True), ("p", 95, 760, 42, 3, True), ("p", 915, 730, 26, 2, False), ("s", 800, 650, 180)]))
    b.append(logo(W / 2, 45, 420))
    b.append(morocco_flag(70, 70, 130))
    t, bottom = title(W / 2, 360, 820)
    b.append(t)
    b.append(kids(90, 910, 1055, 195, 4, seed=2))
    tg, tb = tagline(W / 2, 1122, 54)
    b.append(tg)
    b.append(f'<rect x="50" y="{tb+12:.0f}" width="900" height="{1500-tb-50:.0f}" rx="34" fill="url(#band)" stroke="{GOLD}" stroke-width="2.5"/>')
    fs = 25
    b.append(socials_col(85, tb + 58, fs, 1.7, SOCIAL[:2]))
    b.append(socials_col(525, tb + 58, fs, 1.7, SOCIAL[2:]))
    return W, H, b


def pole_flag():                         # 0.8 m x 2 m (street lamp banner)
    W, H = 800, 2000
    b = [background(W, H, 41)]
    b.append(space([("p", 660, 1260, 70, 1, True), ("p", 130, 1250, 40, 0, False), ("s", 560, 560, 200)]))
    b.append(morocco_flag(300, 70, 210))
    b.append(logo(W / 2, 300, 600))
    t, bottom = title(W / 2, 700, 700)
    b.append(t)
    b.append(swirl(40, 1150, 760, 1050, 100, 4, 2))
    b.append(kids(80, 720, 1560, 230, 3, seed=4))
    b.append(f'<rect x="40" y="1620" width="720" height="340" rx="40" fill="url(#band)" stroke="{GOLD}" stroke-width="3"/>')
    b.append(socials_col(80, 1680, 40, 1.85))
    return W, H, b


SIGN_ICONS = {
    "general": [(-42, 10, .78, "#7ec3ff"), (0, 10, 1.0, "#ffffff"), (42, 10, .78, "#7ec3ff")],
    "family":  [(-26, 10, 1.0, "#ffffff"), (30, 10, .66, GOLD)],
    "kids":    [(0, 10, 1.0, GOLD)],
}


def person(x, ground, h, color, joy=False):
    s = h / 100
    arms = ('<path d="M-12,-62 Q-24,-74 -28,-92 M12,-62 Q24,-74 28,-92" fill="none" stroke="C" stroke-width="7" stroke-linecap="round"/>' if joy
            else '<path d="M-14,-62 Q-22,-44 -24,-30 M14,-62 Q22,-44 24,-30" fill="none" stroke="C" stroke-width="7" stroke-linecap="round"/>').replace("C", color)
    return (f'<g transform="translate({x},{ground}) scale({s:.3f})">{arms}'
            f'<path d="M-15,-68 Q0,-74 15,-68 L19,-26 L-19,-26Z" fill="{color}"/>'
            f'<rect x="-11" y="-30" width="9" height="30" rx="4.5" fill="{color}"/><rect x="2" y="-30" width="9" height="30" rx="4.5" fill="{color}"/>'
            f'<circle cx="0" cy="-84" r="12" fill="{color}"/></g>')


def sign(kind, ar, fr):                  # 60 cm x 40 cm direction sign
    W, H = 600, 400
    b = [background(W, H, 51, .6)]
    b.append(f'<rect x="14" y="14" width="572" height="372" rx="30" fill="none" stroke="{GOLD}" stroke-width="5"/>')
    b.append(planet(545, 70, 26, 0, True))
    b.append(morocco_flag(48, 42, 78))
    b.append(f'<circle cx="300" cy="118" r="78" fill="#ffffff" fill-opacity=".1" stroke="#ffffff" stroke-width="4"/>')
    for dx, _, sc, c in SIGN_ICONS[kind]:
        b.append(person(300 + dx, 178, 125 * sc, c, joy=(kind == "kids")))
    b.append(f'<text x="300" y="282" font-family="Noto Kufi Arabic" font-weight="800" font-size="70" fill="#ffffff" text-anchor="middle" direction="rtl">{ar}</text>')
    b.append(f'<text x="300" y="345" font-family="Fredoka" font-weight="600" font-size="34" fill="{GOLD}" text-anchor="middle">{fr}</text>')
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

FONTS = ("https://fonts.googleapis.com/css2?family=Pacifico&family=Fredoka:wght@600;700"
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
