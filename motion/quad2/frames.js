// node motion/quad2/frames.js OUTDIR fps dur
const { chromium } = require("playwright"); const path = require("path"), fs = require("fs");
(async () => { const out = process.argv[2], fps = +process.argv[3], dur = +process.argv[4]; fs.mkdirSync(out, { recursive: true });
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1080, height: 1350 } });
  await p.goto("file://" + path.resolve(__dirname, "video.html"), { waitUntil: "networkidle" }); await p.evaluate(() => document.fonts.ready);
  const only = process.env.ONLY ? process.env.ONLY.split(",").map(Number) : null;
  const n = Math.round(fps * dur);
  for (let i = 0; i < n; i++) { if (only && !only.includes(i)) continue; await p.evaluate(t => render(t), i / fps);
    await p.evaluate(() => Promise.all([...document.images].map(im => im.complete ? 1 : new Promise(r => { im.onload = im.onerror = r; }))));
    await p.screenshot({ path: path.join(out, `f_${String(i).padStart(4, "0")}.jpg`), type: "jpeg", quality: 94 }); }
  console.log(JSON.stringify(await p.evaluate(() => CUTS.map(c => +c.toFixed(3))))); await b.close(); })();
