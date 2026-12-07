// Builds the «طبيب الأمل» presentation PDF (A4 landscape) + PNG previews.
// node motion/doctor_deck/build.js
const fs = require("fs");
const path = require("path");
const { chromium } = require("playwright");

const HERE = __dirname;
const ROOT = path.resolve(HERE, "..", "..");
const OUT = path.join(ROOT, "thumbnail", "doctor_initiative");

const ico = {
  phone: '<svg viewBox="0 0 24 24" fill="none" stroke="#1e84c4" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1 1 .4 1.9.7 2.8a2 2 0 0 1-.5 2.1L8 9.9a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.4c.9.3 1.8.6 2.8.7a2 2 0 0 1 1.7 2z"/></svg>',
  mail: '<svg viewBox="0 0 24 24" fill="none" stroke="#1e84c4" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="4" width="20" height="16" rx="2"/><path d="m22 6-10 7L2 6"/></svg>',
  web: '<svg viewBox="0 0 24 24" fill="none" stroke="#1e84c4" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><path d="M2 12h20M12 2a15 15 0 0 1 0 20M12 2a15 15 0 0 0 0 20"/></svg>',
  pin: '<svg viewBox="0 0 24 24" fill="none" stroke="#d9951c" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 10c0 7-9 13-9 13S3 17 3 10a9 9 0 0 1 18 0z"/><circle cx="12" cy="10" r="3"/></svg>',
};
const footer = `<div class="footer">
  <img class="logo" src="assets/logo.png" alt="جمعية صناع الأمل">
  <div class="contacts">
    <span>${ico.pin}الناظور</span>
    <span>${ico.phone}<span class="ltr">+212 605 295 050</span></span>
    <span>${ico.mail}<span class="ltr">crea.despoir@gmail.com</span></span>
    <span>${ico.web}<span class="ltr">amalmakers.kesug.com</span></span>
  </div>
  <div class="slogan">خفّفوا عنهم الألم… وكونوا لهم أملًا</div>
</div>`;

// scalloped edge of the badge
let teeth = "";
for (let i = 0; i < 36; i++) {
  const a = (i / 36) * Math.PI * 2;
  teeth += `<circle cx="${(200 + 182 * Math.cos(a)).toFixed(1)}" cy="${(200 + 182 * Math.sin(a)).toFixed(1)}" r="13"/>`;
}

(async () => {
  let html = fs.readFileSync(path.join(HERE, "deck.html"), "utf8");
  html = html.replaceAll("FOOTER", footer).replace("TEETH", teeth);
  const built = path.join(HERE, "deck.built.html");
  fs.writeFileSync(built, html);
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1123, height: 794 }, deviceScaleFactor: 2 });
  await page.goto("file://" + built, { waitUntil: "networkidle" });
  await page.evaluate(() => document.fonts.ready);
  fs.mkdirSync(OUT, { recursive: true });
  await page.pdf({ path: path.join(OUT, "tabib_al_amal_presentation.pdf"), width: "297mm", height: "210mm", printBackground: true, preferCSSPageSize: true });
  const pages = await page.$$("section.page");
  fs.mkdirSync(path.join(OUT, "presentation_pages"), { recursive: true });
  for (let i = 0; i < pages.length; i++) {
    await pages[i].screenshot({ path: path.join(OUT, "presentation_pages", `page_${String(i + 1).padStart(2, "0")}.png`) });
  }
  await browser.close();
  console.log("pages", pages.length);
})();
