// node motion/quad/shot.js t1,t2,... outprefix [dpr]
const { chromium } = require("playwright");
const path = require("path");
(async () => {
  const ts = process.argv[2].split(",").map(Number), pre = process.argv[3], dpr = +(process.argv[4] || 1);
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1080, height: 1350 }, deviceScaleFactor: dpr });
  await p.goto("file://" + path.resolve(__dirname, "quad.html"), { waitUntil: "networkidle" });
  await p.evaluate(() => document.fonts.ready);
  for (const t of ts) { await p.evaluate(([t, P]) => render(t, P), [t, !!process.env.POSTER]); await p.screenshot({ path: `${pre}_${t}.png` }); }
  await b.close();
})();
