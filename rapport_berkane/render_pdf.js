// Render rapport_berkane.html → A4 PDF: cover (full bleed) + content with running header/footer
const { chromium } = require('playwright');
const path = require('path'), fs = require('fs');
(async () => {
  const dir = __dirname;
  const FR = process.argv[2] === 'fr';
  const L = FR ? {html:'rapport_berkane_fr.html', dir:'ltr', title:'Rapport de projet – Caravane médicale pluridisciplinaire – Province de Berkane', assoc:"Association Créateurs d'espoir"} : {html:'rapport_berkane.html', dir:'rtl', title:'تقرير مشروع القافلة الطبية متعددة التخصصات – إقليم بركان', assoc:'جمعية صناع الأمل'};
  const logo = fs.readFileSync(path.join(dir, 'logo_b64.txt'), 'utf8');
  const b = await chromium.launch();
  const p = await b.newPage();
  await p.goto('file://' + path.join(dir, L.html), { waitUntil: 'networkidle' });
  await p.evaluate(() => document.fonts.ready);
  // cover only
  await p.addStyleTag({ content: 'main{display:none}' });
  await p.pdf({ path: path.join(dir, '_cover.pdf'), width: '210mm', height: '297mm', printBackground: true, pageRanges: '1', margin: {top:0,bottom:0,left:0,right:0} });
  // content only
  await p.addStyleTag({ content: 'main{display:block !important}.cover{display:none}' });
  const head = `<div style="width:100%;margin:0 14mm;direction:${L.dir};display:flex;justify-content:space-between;align-items:center;font-family:Tajawal,Arial;font-size:9.5px;color:#475569;border-bottom:1px solid #E2E8F0;padding-bottom:4px">
     <span>${L.title}</span><img style="height:30px" src="data:image/png;base64,${logo}"></div>`;
  const foot = `<div style="width:100%;margin:0 14mm;direction:${L.dir};display:flex;justify-content:space-between;font-family:Tajawal,Arial;font-size:9.5px;color:#475569">
     <span><b style="color:#2A7F62">${L.assoc}</b> · amalmakers.kesug.com · @createurs_despoir</span>
     <span dir="ltr" style="direction:ltr;unicode-bidi:isolate;-webkit-print-color-adjust:exact;background:#2A7F62;color:#fff;border-radius:10px;padding:1px 8px"><span class="pageNumber"></span> / <span class="totalPages"></span></span></div>`;
  await p.pdf({ path: path.join(dir, '_body.pdf'), format: 'A4', printBackground: true, displayHeaderFooter: true,
    headerTemplate: head, footerTemplate: foot, margin: { top: '24mm', bottom: '18mm', left: '14mm', right: '14mm' } });
  await b.close();
  console.log('pdf parts ok');
})();
