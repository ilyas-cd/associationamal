"""Build the Berkane caravan report as an HTML page styled like amalmakers.kesug.com.
Then render it to PDF: node rapport_berkane/render_pdf.js"""
import base64, re, pathlib, sys, markdown
FR = len(sys.argv) > 1 and sys.argv[1] == "fr"

HERE = pathlib.Path(__file__).parent
ROOT = HERE.parent
md = (HERE / ("rapport_fr.md" if FR else "rapport.md")).read_text(encoding="utf-8")

# drop title + byline (cover page carries them)
lines = md.splitlines()
body_md = "\n".join(l for l in lines[1:] if not re.match(r"^\w{3} \d+, \d{4} · @", l))
html = markdown.markdown(body_md, extensions=["tables"])

ICON_DOC = '<svg viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6"/><path d="M8 13h8M8 17h6"/></svg>'

# wrap each <h2> section in a card with an icon badge
parts = re.split(r"(<h2>.*?</h2>)", html)
cards, num = [], 0
i = 1
while i < len(parts):
    num += 1
    h = re.sub(r"</?h2>", "", parts[i])
    content = parts[i + 1] if i + 1 < len(parts) else ""
    cls = "card letter" if num == 1 else ("card p1end" if num == 2 else "card")
    if "خاتمة" in h or "Conclusion" in h:
        cls += " closing"
    cards.append(
        f'<section class="{cls}"><div class="card-head"><span class="badge">{ICON_DOC}</span>'
        f'<h2>{h}</h2><span class="num">{num:02d}</span></div><div class="card-body">{content}</div></section>'
    )
    i += 2

# signature table → styled signature boxes
body = "\n".join(cards).replace("<td>—</td>", '<td class="dash">—</td>')
# president: signature + stamp image if provided (assets/signature_cachet_president.png)
sig_file = ROOT / "assets/signature_cachet_president.png"
if sig_file.exists():
    sig = base64.b64encode(sig_file.read_bytes()).decode()
    pres = f'<img class="sigimg" src="data:image/png;base64,{sig}">'
else:
    pres = '<i>التوقيع والختم</i>'
if FR:
    body = re.sub(
        r"<table>\s*<thead>\s*<tr>\s*<th>Président</th>.*?</table>",
        f'<div class="sign"><div><b>Président</b><span>Ilyas El Kennafi</span>{pres}</div>'
        '<div class="nameonly"><b>Secrétaire générale</b><span>Imane Allouch</span></div></div>',
        body, flags=re.S)
body = re.sub(
    r"<table>\s*<thead>\s*<tr>\s*<th>رئيس الجمعية</th>.*?</table>",
    f'<div class="sign"><div><b>رئيس الجمعية</b><span>إلياس الكنافي</span>{pres}</div>'
    '<div class="nameonly"><b>الكاتبة العامة</b><span>إيمان عالوش</span></div></div>',
    body, flags=re.S)

logo = base64.b64encode((ROOT / "assets/logo.png").read_bytes()).decode()

ICON = {
 "cal": '<svg viewBox="0 0 24 24" fill="none" stroke="#2A7F62" stroke-width="2"><rect x="3" y="4" width="18" height="18" rx="2"/><path d="M16 2v4M8 2v4M3 10h18"/></svg>',
 "eye": '<svg viewBox="0 0 24 24" fill="none" stroke="#2A7F62" stroke-width="2"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>',
 "pin": '<svg viewBox="0 0 24 24" fill="none" stroke="#2A7F62" stroke-width="2"><path d="M21 10c0 7-9 13-9 13S3 17 3 10a9 9 0 0 1 18 0z"/><circle cx="12" cy="10" r="3"/></svg>',
 "steth": '<svg viewBox="0 0 24 24" fill="none" stroke="#2A7F62" stroke-width="2"><path d="M4 3v6a6 6 0 0 0 12 0V3"/><path d="M10 15v2a5 5 0 0 0 10 0v-3"/><circle cx="20" cy="12" r="2"/></svg>',
}

CSS = """
@page { size: A4; }
:root{--green:#2A7F62;--green-dark:#1E6B4F;--orange:#F8B400;--mint:#EEF6F3;--ink:#1E293B;--gray:#475569;--bg:#F8FAFC;}
*{box-sizing:border-box}
html,body{margin:0;font-family:'Tajawal',sans-serif;color:var(--ink);background:#fff;-webkit-print-color-adjust:exact;print-color-adjust:exact}
body{direction:rtl;font-size:10.6pt;line-height:1.65}
/* cover */
.cover{height:297mm;width:210mm;position:relative;overflow:hidden;background:var(--bg);page-break-after:always;display:flex;flex-direction:column;align-items:center;padding:26mm 20mm 0}
.cover:before{content:"";position:absolute;inset:auto -30mm -60mm -30mm;height:120mm;background:var(--green);border-radius:50% 50% 0 0}
.cover:after{content:"";position:absolute;left:-40mm;top:-40mm;width:110mm;height:110mm;border-radius:50%;background:var(--mint)}
.cover > *{position:relative;z-index:1}
.cover .logo{width:78mm;margin-bottom:12mm}
.pill{display:inline-flex;align-items:center;gap:6px;background:#fff;border:1px solid #E2E8F0;border-radius:999px;padding:4px 16px;font-weight:700;color:var(--green);font-size:10.5pt}
.cover h1{color:var(--green);font-size:27pt;line-height:1.45;text-align:center;margin:9mm 0 0;font-weight:800}
.bar{width:34mm;height:4px;background:var(--orange);border-radius:4px;margin:6mm auto}
.cover .sub{color:var(--gray);font-size:13pt;text-align:center;max-width:150mm}
.chips{display:flex;flex-wrap:wrap;justify-content:center;gap:10px;margin-top:10mm}
.chip{display:inline-flex;align-items:center;gap:8px;background:#fff;border-radius:999px;padding:7px 16px;font-weight:700;font-size:10.5pt;box-shadow:0 4px 14px rgba(15,23,42,.07)}
.chip svg{width:16px;height:16px}
.to{margin-top:12mm;background:#fff;border-radius:22px;padding:7mm 9mm;width:150mm;box-shadow:0 10px 30px rgba(15,23,42,.08);text-align:center}
.to small{display:block;color:var(--gray);font-size:10pt}
.to b{color:var(--green-dark);font-size:13pt}
.cover .foot{position:absolute;bottom:14mm;left:0;right:0;text-align:center;color:#fff;font-size:10.5pt;z-index:2}
.cover .foot b{display:block;font-size:13pt;margin-bottom:2px}
.stripe{display:flex;height:5px;width:60mm;margin:4mm auto 0;border-radius:4px;overflow:hidden}
.stripe i{flex:1}
/* running header/footer */
.runhead{position:fixed;top:-12mm;left:0;right:0;display:flex;justify-content:space-between;align-items:center;font-size:8.5pt;color:var(--gray);border-bottom:1px solid #E2E8F0;padding-bottom:2mm}
.runhead img{height:9mm}
.runfoot{position:fixed;bottom:-13mm;left:0;right:0;text-align:center;font-size:8.5pt;color:var(--gray)}
.runfoot span{color:var(--green);font-weight:700}
/* cards */
.card{background:#fff;border:1px solid #E5EAF0;border-radius:22px;padding:5mm 7mm 3mm;margin:0 0 5mm;box-shadow:0 6px 22px rgba(15,23,42,.05)}
.card-head{display:flex;align-items:center;gap:10px;margin-bottom:3mm;break-after:avoid}
.badge{width:34px;height:34px;border-radius:11px;background:var(--green);display:flex;align-items:center;justify-content:center;flex:none}
.badge svg{width:19px;height:19px}
.card h2{margin:0;font-size:15pt;color:var(--ink);font-weight:800;flex:1}
.num{color:var(--orange);font-weight:800;font-size:13pt}
.card-body p{margin:0 0 2.5mm;color:#334155}
.card-body strong{color:var(--green-dark)}
h3{color:var(--green);font-size:12.2pt;margin:5mm 0 2mm;padding-right:10px;border-right:4px solid var(--orange);break-after:avoid}
ul,ol{margin:0 0 3mm;padding-right:7mm}
li{margin-bottom:1.2mm;color:#334155}
ol li::marker{color:var(--green);font-weight:800}
ul li::marker{color:var(--orange)}
table{width:100%;border-collapse:separate;border-spacing:0;margin:3mm 0 4mm;border:1px solid #DDE7E2;border-radius:14px;overflow:hidden;font-size:10.2pt;break-inside:auto}
thead th{background:var(--green);color:#fff;font-weight:700;padding:2.4mm 3.5mm;text-align:right}
tbody td{padding:1.8mm 3.5mm;border-top:1px solid #E5EEEA;vertical-align:top;color:#334155}
tbody tr:nth-child(even) td{background:var(--mint)}
tbody td:first-child{font-weight:700;color:var(--green-dark)}
tr{break-inside:avoid}
td.dash{color:#94A3B8;text-align:center}
.p1end{break-after:page}
.closing .card-head{break-after:avoid}
.letter .card-body p:first-child{background:var(--mint);border-radius:12px;padding:3mm 4mm}
.sign{display:flex;gap:6mm;margin-top:0;break-inside:avoid}
.sign div{flex:1;border:none;padding:0 4mm;text-align:center;display:flex;flex-direction:column;gap:0;line-height:1.5}
.sign b{color:var(--green);font-size:11pt}
.sign span{font-weight:700;font-size:12pt}
.sign i{margin-top:auto;color:#94A3B8;font-style:normal;font-size:9pt}
.sign .sigimg{display:block;height:19mm;max-width:95%;margin:0 auto;object-fit:contain}
.sign .nameonly{border:none}
"""

STRIPE = '<div class="stripe"><i style="background:#0f6b22"></i><i style="background:#a5000f"></i><i style="background:#0b309c"></i><i style="background:#f39220"></i></div>'

page = f"""<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="utf-8">
<title>تقرير القافلة الطبية – بركان</title>
<link href="https://fonts.googleapis.com/css2?family=Tajawal:wght@400;500;700;800&display=swap" rel="stylesheet">
<style>{CSS}</style></head><body>
<div class="cover">
  <img class="logo" src="data:image/png;base64,{logo}">
  <span class="pill">تقرير مشروع · موجه إلى المندوبية الإقليمية للصحة</span>
  <h1>القافلة الطبية متعددة التخصصات<br>بإقليم بركان</h1>
  <div class="bar"></div>
  <div class="sub">فحوصات واستشارات طبية مجانية، مع عمليات جراحية لإزالة الماء الأبيض (الجلالة) لفائدة الأشخاص في وضعية هشاشة</div>
  <div class="chips">
    <span class="chip">{ICON['pin']} إقليم بركان</span>
    <span class="chip">{ICON['eye']} 35 – 40 عملية جراحية</span>
    <span class="chip">{ICON['steth']} قافلة متعددة التخصصات</span>
    <span class="chip">{ICON['cal']} مقترح: 15 – 30 يناير 2027</span>
  </div>
  <div class="to"><small>إلى</small><b>السيد المندوب الإقليمي لوزارة الصحة والحماية الاجتماعية بإقليم بركان</b><small style="margin-top:2mm">للنقاش خلال الاجتماع التنسيقي</small></div>
  <div class="foot"><b>جمعية صناع الأمل · Association Créateurs d'espoir</b>amalmakers.kesug.com · @createurs_despoir{STRIPE}</div>
</div>
<main>
{body}
</main>
</body></html>"""


if FR:
    CSS += """
body{direction:ltr;font-family:'Tajawal',sans-serif}
h3{padding-right:0;border-right:none;padding-left:10px;border-left:4px solid var(--orange)}
ul,ol{padding-right:0;padding-left:7mm}
thead th{text-align:left}
.cover h1{font-size:25pt}
body{font-size:10pt;line-height:1.58}
.card{padding:4.5mm 6.5mm 2.5mm;margin-bottom:4.5mm}
.card:not(.letter){break-inside:avoid}
"""
    page = f"""<!DOCTYPE html><html lang="fr" dir="ltr"><head><meta charset="utf-8">
<title>Rapport caravane médicale – Berkane</title>
<link href="https://fonts.googleapis.com/css2?family=Tajawal:wght@400;500;700;800&display=swap" rel="stylesheet">
<style>{CSS}</style></head><body>
<div class="cover">
  <img class="logo" src="data:image/png;base64,{logo}">
  <span class="pill">Rapport de projet · à l'attention de la Délégation provinciale de la santé</span>
  <h1>Caravane médicale pluridisciplinaire<br>province de Berkane</h1>
  <div class="bar"></div>
  <div class="sub">Consultations médicales gratuites et opérations de la cataracte au profit des personnes en situation de vulnérabilité</div>
  <div class="chips">
    <span class="chip">{ICON['pin']} Province de Berkane</span>
    <span class="chip">{ICON['eye']} 35 – 40 opérations</span>
    <span class="chip">{ICON['steth']} Caravane pluridisciplinaire</span>
    <span class="chip">{ICON['cal']} Proposition : 15 – 30 janvier 2027</span>
  </div>
  <div class="to"><small>À l'attention de</small><b>Monsieur le Délégué Provincial du Ministère de la Santé et de la Protection Sociale – Berkane</b><small style="margin-top:2mm">Pour discussion lors de la réunion de coordination</small></div>
  <div class="foot"><b>Association Créateurs d'espoir · جمعية صناع الأمل</b>amalmakers.kesug.com · @createurs_despoir{STRIPE}</div>
</div>
<main>
{body}
</main>
</body></html>"""

(HERE / ("rapport_berkane_fr.html" if FR else "rapport_berkane.html")).write_text(page, encoding="utf-8")
(HERE / "logo_b64.txt").write_text(logo)
print("ok", len(cards), "sections")
