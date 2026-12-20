import cv2, numpy as np, sys, time
sr = cv2.dnn_superres.DnnSuperResImpl_create(); sr.readModel(sys.argv[1]); sr.setModel("edsr", 4)
im = cv2.imread(sys.argv[2]); H, W = im.shape[:2]; T, P = 256, 12
out = np.zeros((H*4, W*4, 3), np.uint8); t = time.time()
for y in range(0, H, T):
    for x in range(0, W, T):
        y0, x0 = max(0, y-P), max(0, x-P); y1, x1 = min(H, y+T+P), min(W, x+T+P)
        up = sr.upsample(im[y0:y1, x0:x1])
        ty, tx = min(T, H-y), min(T, W-x)
        out[y*4:(y+ty)*4, x*4:(x+tx)*4] = up[(y-y0)*4:(y-y0+ty)*4, (x-x0)*4:(x-x0+tx)*4]
    print(y, round(time.time()-t), flush=True)
cv2.imwrite(sys.argv[3], out)
