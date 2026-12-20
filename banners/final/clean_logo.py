"""Step 1: erase the old logo (white strokes inside its box) from each design with OpenCV inpainting."""
import sys, cv2, numpy as np, pathlib
D = pathlib.Path(__file__).resolve().parent
BOXES = {  # x0, y0, x1, y1 of the old logo on the original files
    "poster_1x1.5m": (350, 36, 815, 190),
    "verticale_2x6m": (110, 78, 570, 214),
    "centrale_9x2m": (793, 10, 1180, 100),
}
for name, (x0, y0, x1, y1) in BOXES.items():
    im = cv2.imread(str(D / "src" / f"{name}.webp"))
    g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    m = np.zeros(g.shape, np.uint8)
    sub = g[y0:y1, x0:x1]
    b = im[y0:y1, x0:x1].astype(int)
    bright = (sub > 95) | ((b[..., 2] > 150) & (b[..., 1] > 120))       # white / gold logo strokes and stars
    m[y0:y1, x0:x1] = bright.astype(np.uint8) * 255
    m = cv2.dilate(m, np.ones((7, 7), np.uint8))
    out = cv2.inpaint(im, m, 9, cv2.INPAINT_TELEA)
    # re-add a little star dust so the patch does not look smooth
    rng = np.random.default_rng(1)
    for _ in range(int((x1 - x0) * (y1 - y0) / 2000)):
        x, y = rng.integers(x0, x1), rng.integers(y0, y1)
        if m[y, x]:
            v = int(rng.integers(150, 255))
            cv2.circle(out, (int(x), int(y)), 1, (v, v, min(255, v + 20)), -1, cv2.LINE_AA)
    cv2.imwrite(str(D / "src" / f"{name}_clean.png"), out)
    print(name, "ok")
