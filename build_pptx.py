"""Build the PowerPoint version of the presentation (Morph transitions + auto entrance animations).

Run:  python3 build_pptx.py   ->  جمعية_صناع_الأمل_تعريف.pptx
Objects named "!!xxx" are matched across slides by PowerPoint's Morph transition.
"""
import copy
from lxml import etree
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn

FONT = "Segoe UI"          # change here (e.g. "Noto Kufi Arabic" if installed on the presenting PC)
G, R, B, O = "0B5B11", "A2000D", "062E91", "F48817"
OD = "B86200"              # darker orange for text on white
INK, TXT, BG, LINE = "101218", "1F2330", "FBFAF6", "E4E1D8"
TINT = {G: "E7F1E8", R: "F8E5E7", B: "E5EAF6", O: "FDF0E1"}
W, H = 13.333, 7.5
LOGO, LOGO_AR = "assets/logo.png", 1400 / 805

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(W), Inches(H)
BLANK = prs.slide_layouts[6]


# ---------------------------------------------------------------- helpers
def rgb(h): return RGBColor.from_string(h)


def no_line(sh): sh.line.fill.background()


def shadow(sh, alpha=22, blur=28, dist=10):
    spPr = sh._element.spPr
    eff = etree.SubElement(spPr, qn("a:effectLst"))
    s = etree.SubElement(eff, qn("a:outerShdw"), blurRad=str(Pt(blur)), dist=str(Pt(dist)), dir="5400000", algn="t", rotWithShape="0")
    c = etree.SubElement(s, qn("a:srgbClr"), val="141428")
    etree.SubElement(c, qn("a:alpha"), val=str(alpha * 1000))


def shape(sl, kind, x, y, w, h, fill=None, line=None, lw=1.0, name=None, adj=None, alpha=None, soft=None):
    sh = sl.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill:
        sh.fill.solid(); sh.fill.fore_color.rgb = rgb(fill)
        if alpha is not None:
            clr = sh._element.spPr.find(qn("a:solidFill"))[0]
            etree.SubElement(clr, qn("a:alpha"), val=str(int(alpha * 1000)))
    else:
        sh.fill.background()
    if line:
        sh.line.color.rgb = rgb(line); sh.line.width = Pt(lw)
    else:
        no_line(sh)
    if adj is not None:
        for i, v in enumerate(adj if isinstance(adj, (list, tuple)) else [adj]):
            sh.adjustments[i] = v
    if soft:
        eff = etree.SubElement(sh._element.spPr, qn("a:effectLst"))
        etree.SubElement(eff, qn("a:softEdge"), rad=str(Inches(soft)))
    if name: sh.name = name
    sh.text_frame.text = ""
    return sh


def text(sl, x, y, w, h, runs, size=20, color=INK, bold=False, align="r", anchor="t", name=None, spacing=1.0, shape_obj=None):
    """runs: str | list of (text, color) | list of paragraphs (list of lists)."""
    if shape_obj is None:
        tb = sl.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    else:
        tb = shape_obj
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = {"t": MSO_ANCHOR.TOP, "ctr": MSO_ANCHOR.MIDDLE, "b": MSO_ANCHOR.BOTTOM}[anchor]
    if isinstance(runs, str): runs = [[(runs, color)]]
    elif runs and isinstance(runs[0], tuple): runs = [runs]
    for i, para in enumerate(runs):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = {"r": PP_ALIGN.RIGHT, "ctr": PP_ALIGN.CENTER, "l": PP_ALIGN.LEFT}[align]
        p.line_spacing = spacing
        p._pPr.set("rtl", "1")
        for t, c in para:
            r = p.add_run(); r.text = t
            f = r.font; f.size = Pt(size); f.bold = bold; f.color.rgb = rgb(c or color); f.name = FONT
            rPr = r._r.get_or_add_rPr(); rPr.set("lang", "ar-MA")
            for tag in ("a:ea", "a:cs"):
                e = rPr.find(qn(tag))
                if e is None: e = etree.SubElement(rPr, qn(tag))
                e.set("typeface", FONT)
    if name: tb.name = name
    return tb


def pill(sl, x, y, w, h, label, fill, tcolor="FFFFFF", size=18, name=None):
    sh = shape(sl, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h, fill=fill, adj=0.5, name=name)
    text(sl, 0, 0, 0, 0, label, size=size, color=tcolor, bold=True, align="ctr", anchor="ctr", shape_obj=sh)
    return sh


def pic(sl, path, x, y, w=None, h=None, name=None):
    p = sl.shapes.add_picture(path, Inches(x), Inches(y), Inches(w) if w else None, Inches(h) if h else None)
    if name: p.name = name
    return p


def icon(sl, ico, col, x, y, s):
    return pic(sl, f"assets/icons/i-{ico}-{col}.png", x, y, s, s)


# ---------------------------------------------------------------- background blobs (morph between slides)
BLOBS = [
    [(20, 25, 40, G), (80, 25, 40, R), (85, 85, 40, B), (15, 85, 40, O)],
    [(50, 50, 60, B), (10, 85, 35, G), (90, 15, 35, R), (90, 90, 30, O)],
    [(25, 55, 50, G), (85, 25, 35, B), (60, 95, 30, O), (5, 5, 25, R)],
    [(20, 80, 40, G), (50, 15, 40, R), (85, 80, 40, B), (50, 105, 30, O)],
    [(85, 60, 35, G), (60, 60, 35, R), (35, 60, 35, B), (12, 60, 35, O)],
    [(85, 90, 40, G), (60, 95, 35, R), (35, 95, 35, B), (10, 90, 40, O)],
    [(50, 50, 60, B), (10, 20, 40, G), (90, 85, 40, O), (85, 15, 30, R)],
    [(50, 15, 50, G), (20, 85, 40, B), (80, 85, 40, R), (50, 60, 25, O)],
    [(10, 50, 40, O), (35, 50, 40, B), (65, 50, 40, R), (90, 50, 40, G)],
    [(85, 55, 45, G), (15, 55, 45, R), (50, 5, 30, B), (50, 95, 30, O)],
    [(50, 40, 55, O), (20, 80, 40, G), (80, 20, 40, R), (50, 95, 30, B)],
    [(20, 25, 40, G), (80, 25, 40, R), (85, 85, 40, B), (15, 85, 40, O)],
]


def new_slide(i):
    sl = prs.slides.add_slide(BLANK)
    sl.background.fill.solid(); sl.background.fill.fore_color.rgb = rgb(BG)
    for k, (px, py, s, c) in enumerate(BLOBS[i]):
        d = W * s / 100 * 0.75
        shape(sl, MSO_SHAPE.OVAL, W * px / 100 - d / 2, H * py / 100 - d / 2, d, d, fill=c, alpha=11, soft=d * 0.35, name=f"!!blob{k}")
    return sl


def corner_logo(sl):
    h = 0.85
    return pic(sl, LOGO, W - 0.3 - h * LOGO_AR, 0.18, h * LOGO_AR, h, name="!!logo")


def head(sl, kicker, kcolor, title_runs, y=0.95, ktext="FFFFFF"):
    kw = 0.32 * len(kicker) * 0.55 + 0.9
    k = pill(sl, (W - kw) / 2, y, kw, 0.46, kicker, kcolor, tcolor=ktext, size=16, name="!!kicker")
    t = text(sl, 1.2, y + 0.55, W - 2.4, 0.95, title_runs, size=38, bold=True, align="ctr", name="!!title")
    return k, t


# ---------------------------------------------------------------- animations
class Anim:
    """Collects entrance effects; all auto-play after the slide transition (no clicks needed)."""

    def __init__(self, sl):
        self.sl, self.items = sl, []

    def add(self, sh, kind="rise", delay=0, dur=800):
        self.items.append((sh.shape_id, kind, delay, dur))
        return self

    def build(self):
        if not self.items: return
        ids = iter(range(5, 10000))
        P = "http://schemas.openxmlformats.org/presentationml/2006/main"
        effects = []
        for spid, kind, delay, dur in self.items:
            preset = {"fade": 10, "rise": 42, "zoom": 53, "wipe": 22, "wheel": 21, "slide": 42}[kind]
            sub = {"wipe": 2, "wheel": 1}.get(kind, 0)
            beh = [f'''<p:set><p:cBhvr><p:cTn id="{next(ids)}" dur="1" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst></p:cTn><p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl><p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst></p:cBhvr><p:to><p:strVal val="visible"/></p:to></p:set>''']
            filt = {"wipe": "wipe(left)", "wheel": "wheel(1)"}.get(kind, "fade")
            beh.append(f'''<p:animEffect transition="in" filter="{filt}"><p:cBhvr><p:cTn id="{next(ids)}" dur="{dur}"/><p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl></p:cBhvr></p:animEffect>''')

            def prop(attr, frm, to):
                return f'''<p:anim calcmode="lin" valueType="num"><p:cBhvr additive="base"><p:cTn id="{next(ids)}" dur="{dur}" decel="100000" fill="hold"/><p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl><p:attrNameLst><p:attrName>{attr}</p:attrName></p:attrNameLst></p:cBhvr><p:tavLst><p:tav tm="0"><p:val><p:strVal val="{frm}"/></p:val></p:tav><p:tav tm="100000"><p:val><p:strVal val="{to}"/></p:val></p:tav></p:tavLst></p:anim>'''
            if kind == "rise":
                beh.append(prop("ppt_y", "#ppt_y+0.06", "#ppt_y"))
            elif kind == "slide":
                beh.append(prop("ppt_x", "#ppt_x-0.08", "#ppt_x"))
            elif kind == "zoom":
                beh.append(prop("ppt_w", "#ppt_w*0.3", "#ppt_w")); beh.append(prop("ppt_h", "#ppt_h*0.3", "#ppt_h"))
            effects.append(f'''<p:par><p:cTn id="{next(ids)}" presetID="{preset}" presetClass="entr" presetSubtype="{sub}" fill="hold" grpId="0" nodeType="withEffect"><p:stCondLst><p:cond delay="{delay}"/></p:stCondLst><p:childTnLst>{''.join(beh)}</p:childTnLst></p:cTn></p:par>''')
        xml = f'''<p:timing xmlns:p="{P}"><p:tnLst><p:par><p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot"><p:childTnLst>
<p:seq concurrent="1" nextAc="seek"><p:cTn id="2" dur="indefinite" nodeType="mainSeq"><p:childTnLst>
<p:par><p:cTn id="3" fill="hold"><p:stCondLst><p:cond delay="indefinite"/><p:cond evt="onBegin" delay="0"><p:tn val="2"/></p:cond></p:stCondLst><p:childTnLst>
<p:par><p:cTn id="4" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>{''.join(effects)}</p:childTnLst></p:cTn></p:par>
</p:childTnLst></p:cTn></p:par>
</p:childTnLst></p:cTn><p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:prevCondLst><p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:nextCondLst></p:seq>
</p:childTnLst></p:cTn></p:par></p:tnLst></p:timing>'''
        self.sl._element.append(etree.fromstring(xml))


def morph(sl, dur=1600):
    xml = f'''<mc:AlternateContent xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006">
<mc:Choice xmlns:p159="http://schemas.microsoft.com/office/powerpoint/2015/09/main" Requires="p159">
<p:transition xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" xmlns:p14="http://schemas.microsoft.com/office/powerpoint/2010/main" spd="slow" p14:dur="{dur}"><p159:morph option="byObject"/></p:transition>
</mc:Choice><mc:Fallback><p:transition xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" spd="slow"><p:fade/></p:transition></mc:Fallback></mc:AlternateContent>'''
    el = etree.fromstring(xml)
    root = sl._element
    clr = root.find(qn("p:clrMapOvr"))
    (clr.addnext(el) if clr is not None else root.insert(1, el))


slides_anims = []


def done(sl, a):
    slides_anims.append((sl, a))


# ================================================================ 1 · INTRO
sl = new_slide(0); a = Anim(sl)
lw = 6.2
logo = pic(sl, LOGO, (W - lw) / 2, 0.45, lw, lw / LOGO_AR, name="!!logo")
k = pill(sl, (W - 3.0) / 2, 4.35, 3.0, 0.5, "لقاء الأعضاء الجدد", G, size=18, name="!!kicker")
t = text(sl, 1, 5.0, W - 2, 0.9, [("مرحبًا بكم في ", INK), ("عائلتنا ", G), ("الكبيرة", B)], size=40, bold=True, align="ctr", name="!!title")
hint = text(sl, 1, 6.25, W - 2, 0.4, "جمعية صنّاع الأمل  ·  Association Créateurs d'espoir", size=16, color=TXT, align="ctr")
a.add(logo, "zoom", 0, 1400).add(k, "rise", 1000).add(t, "rise", 1300).add(hint, "fade", 1900)
done(sl, a)

# ================================================================ 2 · KINETIC
sl = new_slide(1); a = Anim(sl); corner_logo(sl)
d = 5.3
ring = shape(sl, MSO_SHAPE.ROUNDED_RECTANGLE, (W - d) / 2, (H - d) / 2 + 0.15, d, d, fill="FFFFFF", line=LINE, adj=0.5, name="!!shape"); shadow(ring, 18, 40, 14)
for i, c in enumerate([G, R, B, O]):
    e = 0.22 + i * 0.2
    arc = shape(sl, MSO_SHAPE.ARC, (W - d) / 2 - e, (H - d) / 2 + 0.15 - e, d + 2 * e, d + 2 * e, line=c, lw=4.5)
    st = (270 + i * 90) % 360
    arc.adjustments[0] = st * 0.6; arc.adjustments[1] = ((st + 75) % 360) * 0.6
    a.add(arc, "wheel", 200 + i * 150, 1200)
l1 = text(sl, (W - 4.8) / 2, 2.1, 4.8, 0.6, "أنتم لم تنضمّوا إلى جمعية فقط…", size=22, color=TXT, align="ctr")
l2 = text(sl, (W - 4.8) / 2, 2.75, 4.8, 1.3, [("بل ", G), ("إلى ", R), ("عائلة", B)], size=60, bold=True, align="ctr")
l3 = text(sl, (W - 4.8) / 2, 4.2, 4.8, 0.7, [("عائلة ", INK), ("تصنع الأمل", OD), ("… ولا تنتظره.", INK)], size=22, bold=True, align="ctr")
a.add(l1, "rise", 400).add(l2, "zoom", 900, 1000).add(l3, "rise", 1600)
done(sl, a)

# ================================================================ 3 · ABOUT
sl = new_slide(2); a = Anim(sl); corner_logo(sl)
fx, fy, fs = 0.9, 1.75, 4.1
frame = shape(sl, MSO_SHAPE.ROUNDED_RECTANGLE, fx, fy, fs, fs, fill="FFFFFF", line=LINE, adj=0.16, name="!!shape"); shadow(frame, 18, 40, 14)
fl = pic(sl, LOGO, fx + 0.35, fy + (fs - (fs - 0.7) / LOGO_AR) / 2, fs - 0.7)
c1 = shape(sl, MSO_SHAPE.RECTANGLE, fx + fs - 1.1, fy - 0.08, 1.18, 0.1, fill=G); c2 = shape(sl, MSO_SHAPE.RECTANGLE, fx + fs - 0.02, fy - 0.08, 0.1, 1.18, fill=G)
c3 = shape(sl, MSO_SHAPE.RECTANGLE, fx - 0.08, fy + fs - 0.02, 1.18, 0.1, fill=O); c4 = shape(sl, MSO_SHAPE.RECTANGLE, fx - 0.08, fy + fs - 1.1, 0.1, 1.18, fill=O)
tx, tw = 5.6, 7.0
k = pill(sl, tx + tw - 1.7, 1.35, 1.7, 0.46, "من نحن؟", G, size=16, name="!!kicker")
t = text(sl, tx, 1.95, tw, 1.5, [[("جمعية ", INK), ("صنّاع ", G), ("الأمل", B)], [("حين يصبح الحلم أثرًا", INK)]], size=34, bold=True, name="!!title")
lead = text(sl, tx, 3.6, tw, 1.7, "جمعية مدنية مستقلة غير ربحية، تجمع شبابًا ومتطوعين يؤمنون بأن التغيير يبدأ بمبادرة صغيرة صادقة. نعمل بالقرب من الناس ونصنع معهم فرصًا للتعلّم والتضامن والعيش الكريم.", size=19, color=TXT, spacing=1.15)
bx = tx + tw
for i, (lab, c) in enumerate([("مستقلة", G), ("غير ربحية", R), ("تطوعية", B)]):
    bw = 1.55 if i != 1 else 1.85
    bx -= bw
    pill(sl, bx, 5.45, bw, 0.55, lab, c, size=18, name=f"!!c{i}")
    bx -= 0.2
a.add(fl, "zoom", 600, 1000)
for i, s in enumerate([c1, c2, c3, c4]): a.add(s, "wipe", 900 + i * 100, 500)
a.add(lead, "rise", 900)
done(sl, a)

# ================================================================ 4 · VISION
sl = new_slide(3); a = Anim(sl); corner_logo(sl)
head(sl, "بوصلتنا", B, [("إلى أين ", INK), ("نتّجه؟", B)])
cw, gap, cy, ch = 3.85, 0.35, 2.75, 3.85
items = [("رؤيتنا", "eye", G, "مجتمع متضامن يملك فيه كل فرد فرصة ليحلم ويبني مستقبله."),
         ("رسالتنا", "flag", R, "مبادرات اجتماعية وتربوية يقودها شباب متطوعون لخدمة الأكثر حاجة."),
         ("أهدافنا", "target", B, "تأطير الشباب، دعم التمدرس، الصحة والبيئة… بعمل ميداني ملموس.")]
x0 = (W - (3 * cw + 2 * gap)) / 2
for i, (h3, ico, c, p) in enumerate(items):
    x = x0 + (2 - i) * (cw + gap)
    card = shape(sl, MSO_SHAPE.ROUNDED_RECTANGLE, x, cy, cw, ch, fill="FFFFFF", line=LINE, adj=0.07, name=f"!!c{i}"); shadow(card)
    bar = shape(sl, MSO_SHAPE.RECTANGLE, x + 0.35, cy, cw - 0.7, 0.09, fill=c)
    ib = shape(sl, MSO_SHAPE.ROUNDED_RECTANGLE, x + cw - 0.35 - 0.75, cy + 0.35, 0.75, 0.75, fill=c, adj=0.28)
    ic = icon(sl, ico, "white", x + cw - 0.35 - 0.6, cy + 0.5, 0.45)
    num = text(sl, x + 0.3, cy + 0.25, 1.5, 0.8, f"0{i+1}", size=40, bold=True, color=TINT[c], align="l")
    tt = text(sl, x + 0.35, cy + 1.25, cw - 0.7, 0.6, h3, size=26, bold=True, color=c)
    pp = text(sl, x + 0.35, cy + 1.95, cw - 0.7, 1.8, p, size=18, color=TXT, spacing=1.15)
    d0 = 700 + i * 200
    a.add(bar, "wipe", d0, 600).add(ib, "zoom", d0).add(ic, "zoom", d0).add(num, "fade", d0).add(tt, "rise", d0 + 150).add(pp, "rise", d0 + 300)
done(sl, a)

# ================================================================ 5 · VALUES
sl = new_slide(4); a = Anim(sl); corner_logo(sl)
head(sl, "ما يجمعنا", R, [("قيمٌ ", INK), ("نعيش بها", R)])
vals = [("التضامن", "heart", G, "نقف مع من يحتاجنا"), ("الشفافية", "eye", R, "وضوح في كل قرار"),
        ("المسؤولية", "shield", B, "نلتزم بما نعد"), ("الإبداع", "spark", O, "أفكار جديدة دائمًا")]
cw, gap = 2.9, 0.25
x0 = (W - (4 * cw + 3 * gap)) / 2
for i, (h3, ico, c, p) in enumerate(vals):
    x = x0 + (3 - i) * (cw + gap)
    dd = 2.0
    bub = shape(sl, MSO_SHAPE.ROUNDED_RECTANGLE, x + (cw - dd) / 2, 2.65, dd, dd, fill=c, adj=0.5, name=f"!!v{i}"); shadow(bub, 30, 30, 12)
    ic = icon(sl, ico, "white", x + (cw - 0.85) / 2, 2.65 + (dd - 0.85) / 2, 0.85)
    tt = text(sl, x, 4.9, cw, 0.6, h3, size=28, bold=True, color=OD if c == O else c, align="ctr")
    pp = text(sl, x, 5.6, cw, 0.5, p, size=19, color=TXT, align="ctr")
    d0 = 600 + i * 180
    a.add(ic, "zoom", d0).add(tt, "rise", d0 + 150).add(pp, "rise", d0 + 300)
done(sl, a)

# ================================================================ 6 · DOMAINS
sl = new_slide(5); a = Anim(sl); corner_logo(sl)
head(sl, "ماذا نفعل؟", G, [("مجالات ", INK), ("عملنا", G)])
doms = [("العمل الاجتماعي", "users", G, ["قفة رمضان", "دعم الأسر الهشة", "مبادرات إنسانية"]),
        ("التربية والتعليم", "cap", R, ["دروس الدعم", "اللوازم المدرسية", "تكوين الشباب"]),
        ("الصحة والتحسيس", "pulse", B, ["قوافل طبية", "التبرع بالدم", "حملات توعوية"]),
        ("البيئة والثقافة", "leaf", O, ["التشجير والنظافة", "أنشطة ثقافية", "أنشطة رياضية"])]
for i, (h3, ico, c, lis) in enumerate(doms):
    x = x0 + (3 - i) * (cw + gap)
    fg = "1A1206" if c == O else "FFFFFF"
    card = shape(sl, MSO_SHAPE.ROUNDED_RECTANGLE, x, 2.6, cw, 4.1, fill=c, adj=0.1, name=f"!!v{i}"); shadow(card, 28, 30, 12)
    ib = shape(sl, MSO_SHAPE.OVAL, x + cw - 0.3 - 0.75, 2.9, 0.75, 0.75, fill="FFFFFF")
    ic = icon(sl, ico, {G: "g", R: "r", B: "b", O: "o"}[c], x + cw - 0.3 - 0.58, 3.07, 0.41)
    tt = text(sl, x + 0.3, 3.85, cw - 0.6, 0.55, h3, size=20, bold=True, color=fg)
    pp = text(sl, x + 0.3, 4.55, cw - 0.6, 1.9, [[("●  " + l, fg)] for l in lis], size=18, color=fg, spacing=1.35)
    d0 = 700 + i * 180
    a.add(ib, "zoom", d0).add(ic, "zoom", d0).add(tt, "rise", d0 + 150).add(pp, "rise", d0 + 300)
done(sl, a)

# ================================================================ 7 · NUMBERS  (edit the values here)
sl = new_slide(6); a = Anim(sl); corner_logo(sl)
head(sl, "أثرنا على أرض الواقع", B, [("الأرقام ", INK), ("تتكلّم", B)])
nums = [("+3,172", "مستفيد", "من أنشطتنا", G, 0.86), ("+45", "مبادرة", "منذ التأسيس", R, 0.75),
        ("+80", "متطوّع", "وأنتم الآن منهم", B, 0.66), ("+15", "شريك", "مؤسسات صديقة", O, 0.55)]
for i, (n, h3, p, c, frac) in enumerate(nums):
    x = x0 + (3 - i) * (cw + gap)
    tile = shape(sl, MSO_SHAPE.ROUNDED_RECTANGLE, x, 2.6, cw, 4.1, fill="FFFFFF", line=LINE, adj=0.1, name=f"!!v{i}"); shadow(tile)
    rd = 2.0; rx, ry = x + (cw - rd) / 2, 2.9
    donut = shape(sl, MSO_SHAPE.DONUT, rx, ry, rd, rd, fill="EEECE6", adj=0.1)
    arc = shape(sl, MSO_SHAPE.BLOCK_ARC, rx, ry, rd, rd, fill=c)
    arc.adjustments[0] = 270 * 0.6; arc.adjustments[1] = ((270 + 360 * frac) % 360) * 0.6; arc.adjustments[2] = 0.1
    nt = text(sl, rx, ry, rd, rd, n, size=28 if len(n) > 4 else 34, bold=True, color=OD if c == O else c, align="ctr", anchor="ctr")
    tt = text(sl, x, 5.15, cw, 0.6, h3, size=26, bold=True, align="ctr")
    pp = text(sl, x, 5.85, cw, 0.5, p, size=18, color=TXT, align="ctr")
    d0 = 700 + i * 180
    a.add(donut, "fade", d0, 500).add(arc, "wheel", d0 + 200, 1600).add(nt, "zoom", d0 + 300).add(tt, "rise", d0 + 400).add(pp, "rise", d0 + 500)
done(sl, a)

# ================================================================ 8 · STRUCTURE
sl = new_slide(7); a = Anim(sl); corner_logo(sl)
head(sl, "كيف ننتظم؟", G, [("الهيكل ", INK), ("التنظيمي", G)], y=0.8)
cx = W / 2
n1 = shape(sl, MSO_SHAPE.ROUNDED_RECTANGLE, cx - 2.3, 2.25, 4.6, 1.05, fill=G, adj=0.2); shadow(n1, 25)
text(sl, 0, 0, 0, 0, [[("الجمع العام", "FFFFFF")], [("أعلى هيئة تقريرية · جميع الأعضاء", "FFFFFF")]], size=17, bold=True, align="ctr", anchor="ctr", spacing=1.2, shape_obj=n1)
n1.text_frame.paragraphs[0].runs[0].font.size = Pt(22)
v1 = shape(sl, MSO_SHAPE.RECTANGLE, cx - 0.025, 3.3, 0.05, 0.3, fill=INK)
n2 = shape(sl, MSO_SHAPE.ROUNDED_RECTANGLE, cx - 3.6, 3.6, 7.2, 1.05, fill=B, adj=0.2); shadow(n2, 25)
text(sl, 0, 0, 0, 0, [[("المكتب المسيّر", "FFFFFF")], [("الرئيس · نائبه · الكاتب العام · أمين المال · المستشارون", "FFFFFF")]], size=16, bold=True, align="ctr", anchor="ctr", spacing=1.2, shape_obj=n2)
n2.text_frame.paragraphs[0].runs[0].font.size = Pt(22)
v2 = shape(sl, MSO_SHAPE.RECTANGLE, cx - 0.025, 4.65, 0.05, 0.25, fill=INK)
coms = [("لجنة التواصل", "التواصل الداخلي والخارجي", G), ("لجنة المحاسبة والمالية", "الميزانية والتقارير المالية", R),
        ("لجنة الأنشطة والتنظيم", "التخطيط والتنفيذ", B), ("لجنة الميديا", "التصوير والتصميم والنشر", O)]
xs = [x0 + (3 - i) * (cw + gap) + cw / 2 for i in range(4)]
hl = shape(sl, MSO_SHAPE.RECTANGLE, xs[3], 4.88, xs[0] - xs[3], 0.05, fill=INK)
a.add(n1, "zoom", 500).add(v1, "wipe", 900, 400).add(n2, "zoom", 1100).add(v2, "wipe", 1500, 400).add(hl, "fade", 1700, 600)
for i, (h3, p, c) in enumerate(coms):
    vv = shape(sl, MSO_SHAPE.RECTANGLE, xs[i] - 0.025, 4.9, 0.05, 0.35, fill=INK)
    nd = shape(sl, MSO_SHAPE.ROUNDED_RECTANGLE, xs[i] - 1.45, 5.25, 2.9, 1.05, fill="FFFFFF", line=LINE, adj=0.15); shadow(nd)
    top = shape(sl, MSO_SHAPE.RECTANGLE, xs[i] - 1.1, 5.25, 2.2, 0.08, fill=c)
    tt = text(sl, xs[i] - 1.45, 5.4, 2.9, 0.45, h3, size=18, bold=True, color=OD if c == O else c, align="ctr")
    pp = text(sl, xs[i] - 1.45, 5.85, 2.9, 0.4, p, size=15, color=TXT, align="ctr")
    d0 = 1900 + i * 150
    a.add(vv, "wipe", d0, 300).add(nd, "rise", d0 + 100).add(top, "wipe", d0 + 200, 400).add(tt, "rise", d0 + 200).add(pp, "rise", d0 + 250)
done(sl, a)

# ================================================================ 9 · JOURNEY
sl = new_slide(8); a = Anim(sl); corner_logo(sl)
head(sl, "من اليوم الأول", O, [("رحلتك ", INK), ("معنا", OD)], ktext="1A1206")
ly = 4.55; lx0, lx1 = 0.9, W - 0.9; seg = (lx1 - lx0) / 4
for i, c in enumerate([G, R, B, O]):
    s = shape(sl, MSO_SHAPE.RECTANGLE, lx1 - (i + 1) * seg, ly - 0.05, seg, 0.1, fill=c)
    a.add(s, "wipe", 400 + i * 400, 450)
steps = [("الانخراط", "تصبح عضوًا رسميًا", G), ("الترحيب", "لقاء تعارفي مع الفريق", R), ("اختر لجنتك", "حسب شغفك ومهاراتك", B),
         ("أول مبادرة", "أثرك الأول في الميدان", O), ("قائد مبادرة", "تقود فكرتك بدعم الجمعية", G)]
for i, (h3, p, c) in enumerate(steps):
    px = lx1 - 1.1 - i * ((lx1 - lx0 - 2.2) / 4)
    dd = 0.75
    dot = shape(sl, MSO_SHAPE.OVAL, px - dd / 2, ly - dd / 2, dd, dd, fill=c, line="FFFFFF", lw=4)
    text(sl, 0, 0, 0, 0, str(i + 1), size=22, bold=True, color="FFFFFF", align="ctr", anchor="ctr", shape_obj=dot)
    up = i % 2 == 0
    ty = ly - 0.55 - 1.15 if up else ly + 0.55
    tt = text(sl, px - 1.35, ty, 2.7, 0.5, h3, size=22, bold=True, color=OD if c == O else c, align="ctr")
    pp = text(sl, px - 1.35, ty + 0.55, 2.7, 0.5, p, size=17, color=TXT, align="ctr")
    d0 = 600 + i * 380
    a.add(dot, "zoom", d0, 600).add(tt, "rise", d0 + 150).add(pp, "rise", d0 + 250)
done(sl, a)

# ================================================================ 10 · RIGHTS & DUTIES
sl = new_slide(9); a = Anim(sl); corner_logo(sl)
head(sl, "عهدٌ متبادل", B, [("حقوقك ", INK), ("وواجباتك", B)])
pw, py, ph = 5.75, 2.6, 4.25
cols = [("حقوقك", "gift", G, ["المشاركة في الأنشطة والتكوينات", "التصويت والترشح في الجمع العام", "الاطلاع على التقارير", "اقتراح المبادرات والأفكار"]),
        ("واجباتك", "hand", R, ["احترام القانون الأساسي", "أداء واجب الانخراط السنوي", "الالتزام بالحضور والمسؤولية", "تمثيل الجمعية بأخلاق عالية"])]
for j, (h3, ico, c, lis) in enumerate(cols):
    x = W - 0.9 - pw - j * (pw + 0.35)
    panel = shape(sl, MSO_SHAPE.ROUNDED_RECTANGLE, x, py, pw, ph, fill="FFFFFF", line=LINE, adj=0.06, name=f"!!p{j}"); shadow(panel)
    side = shape(sl, MSO_SHAPE.RECTANGLE, x + pw - 0.12, py + 0.3, 0.12, ph - 0.6, fill=c)
    ib = shape(sl, MSO_SHAPE.ROUNDED_RECTANGLE, x + pw - 0.45 - 0.65, py + 0.3, 0.65, 0.65, fill=c, adj=0.28)
    ic = icon(sl, ico, "white", x + pw - 0.45 - 0.52, py + 0.43, 0.39)
    tt = text(sl, x + 0.4, py + 0.3, pw - 1.6, 0.65, h3, size=28, bold=True, color=c, anchor="ctr")
    a.add(side, "wipe", 600, 500).add(ib, "zoom", 600).add(ic, "zoom", 600).add(tt, "rise", 700)
    for k, l in enumerate(lis):
        ry = py + 1.15 + k * 0.72
        row = shape(sl, MSO_SHAPE.ROUNDED_RECTANGLE, x + 0.4, ry, pw - 0.85, 0.6, fill=TINT[c], adj=0.25)
        text(sl, 0, 0, 0, 0, l, size=18, bold=True, color=INK, anchor="ctr", shape_obj=row)
        row.text_frame.margin_right = Inches(0.75)
        bn = shape(sl, MSO_SHAPE.OVAL, x + 0.4 + pw - 0.85 - 0.6, ry + 0.09, 0.42, 0.42, fill=c)
        text(sl, 0, 0, 0, 0, str(k + 1), size=15, bold=True, color="FFFFFF", align="ctr", anchor="ctr", shape_obj=bn)
        a.add(row, "slide", 900 + k * 150 + j * 200).add(bn, "zoom", 1000 + k * 150 + j * 200)
done(sl, a)

# ================================================================ 11 · QUOTE
sl = new_slide(10); a = Anim(sl); corner_logo(sl)
qm = text(sl, 0, 0.55, W, 1.6, "”", size=150, bold=True, color=O, align="ctr")
q = text(sl, 1, 2.25, W - 2, 2.0, [[("لسنا هنا لنملأ الفراغ…", INK)], [("بل ", G), ("لنملأ ", R), ("القلوب ", B), ("أملًا", OD)]], size=42, bold=True, align="ctr", spacing=1.1, name="!!title")
sub = text(sl, 1, 4.45, W - 2, 0.6, "كل فكرة منك قد تكون بداية أمل جديد. كيف ستشارك؟", size=22, color=TXT, align="ctr")
chips = [("اقترح فكرة", G), ("تطوّع في نشاط", R), ("انشر رسالتنا", B), ("انضم إلى لجنة", O)]
cwid = [2.1, 2.5, 2.3, 2.5]; tot = sum(cwid) + 0.25 * 3; x = (W + tot) / 2
a.add(qm, "zoom", 0, 900).add(q, "rise", 400, 1000).add(sub, "rise", 1200)
for i, ((lab, c), w_) in enumerate(zip(chips, cwid)):
    x -= w_
    ch_ = pill(sl, x, 5.35, w_, 0.62, lab, c, tcolor="1A1206" if c == O else "FFFFFF", size=18)
    a.add(ch_, "zoom", 1500 + i * 150)
    x -= 0.25
done(sl, a)

# ================================================================ 12 · FINALE
sl = new_slide(11); a = Anim(sl)
lw = 5.8
pic(sl, LOGO, (W - lw) / 2, 0.45, lw, lw / LOGO_AR, name="!!logo")
t = text(sl, 1, 4.2, W - 2, 1.0, [("أنتم ", INK), ("صنّاع ", G), ("الأمل", B)], size=48, bold=True, align="ctr", name="!!title")
l = text(sl, 1, 5.35, W - 2, 0.6, "شكرًا لأنكم اخترتم أن تكونوا جزءًا من الحكاية", size=24, color=TXT, align="ctr")
dots = []
for i, c in enumerate([G, R, B, O]):
    dsh = shape(sl, MSO_SHAPE.RECTANGLE, W / 2 - 1.2 + i * 0.6, 6.25, 0.55, 0.09, fill=c); a.add(dsh, "wipe", 1500 + i * 120, 400)
a.add(l, "rise", 1100)
done(sl, a)

# ---------------------------------------------------------------- finalize: morph on every slide + animations
for i, (sl, a) in enumerate(slides_anims):
    if i > 0: morph(sl)
    a.build()

out = "جمعية_صناع_الأمل_تعريف.pptx"
prs.save(out)
print("saved", out, len(prs.slides), "slides")
