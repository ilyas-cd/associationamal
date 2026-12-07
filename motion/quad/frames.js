// node motion/quad/frames.js OUTDIR [fps] [dur]
const { chromium } = require("playwright");
const path = require("path"), fs = require("fs");
(async () => {
  const out = process.argv[2], fps = +(process.argv[3] || 30), dur = +(process.argv[4] || 15);
  fs.mkdirSync(out, { recursive: true });
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1080, height: 1350 }, deviceScaleFactor: 1 });
  await p.goto("file://" + path.resolve(__dirname, "quad.html"), { waitUntil: "networkidle" });
  await p.evaluate(() => document.fonts.ready);
  const n = Math.round(fps * dur);
  for (let i = 0; i < n; i++) {
    await p.evaluate(t => render(t), i / fps);
    await p.screenshot({ path: path.join(out, `f_${String(i).padStart(4, "0")}.jpg`), type: "jpeg", quality: 95 });
  }
  await b.close(); console.log("frames", n);
})();
