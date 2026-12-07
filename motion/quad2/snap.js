// node motion/quad2/snap.js page.html out.png [dpr]
const { chromium } = require("playwright"); const path = require("path");
(async () => { const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1080, height: 1350 }, deviceScaleFactor: +(process.argv[4] || 1) });
  await p.goto("file://" + path.resolve(process.argv[2]), { waitUntil: "networkidle" }); await p.evaluate(() => document.fonts.ready);
  await p.screenshot({ path: process.argv[3] }); await b.close(); })();
