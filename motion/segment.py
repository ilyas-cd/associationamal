"""Person mask: MediaPipe selfie-segmentation (tflite, from the npm package) refined with GrabCut."""
import os
import cv2
import numpy as np
from ai_edge_litert.interpreter import Interpreter

MODEL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models", "selfie_segmentation.tflite")


def coarse(img):
    it = Interpreter(model_path=MODEL)
    it.allocate_tensors()
    inp, out = it.get_input_details()[0], it.get_output_details()[0]
    h, w = inp["shape"][1:3]
    x = cv2.resize(img, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
    it.set_tensor(inp["index"], x[None])
    it.invoke()
    m = it.get_tensor(out["index"])[0, ..., 0]
    return cv2.resize(m, (img.shape[1], img.shape[0]), interpolation=cv2.INTER_CUBIC).clip(0, 1)


def refine(img, prob, work=720):
    """GrabCut seeded by the network mask -> crisp edges. Returns float mask 0..1 at image size."""
    s = work / img.shape[1]
    small = cv2.resize(img, (work, int(img.shape[0] * s)), interpolation=cv2.INTER_AREA)
    p = cv2.resize(prob, (small.shape[1], small.shape[0]))
    gc = np.full(p.shape, cv2.GC_PR_BGD, np.uint8)
    gc[p > 0.5] = cv2.GC_PR_FGD
    gc[cv2.erode((p > 0.9).astype(np.uint8), np.ones((9, 9), np.uint8)) > 0] = cv2.GC_FGD
    gc[cv2.dilate((p > 0.1).astype(np.uint8), np.ones((25, 25), np.uint8)) == 0] = cv2.GC_BGD
    bgd, fgd = np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64)
    cv2.grabCut(cv2.cvtColor(small, cv2.COLOR_RGB2BGR), gc, None, bgd, fgd, 5, cv2.GC_INIT_WITH_MASK)
    m = np.where((gc == cv2.GC_FGD) | (gc == cv2.GC_PR_FGD), 1.0, 0.0).astype(np.float32)
    # keep the largest blobs only
    n, lab, stats, _ = cv2.connectedComponentsWithStats((m > 0.5).astype(np.uint8))
    if n > 1:
        keep = 1 + np.argsort(stats[1:, cv2.CC_STAT_AREA])[::-1][:2]
        keep = [k for k in keep if stats[k, cv2.CC_STAT_AREA] > 0.02 * m.size]
        m = np.isin(lab, keep).astype(np.float32)
    m = cv2.resize(m, (img.shape[1], img.shape[0]), interpolation=cv2.INTER_LINEAR)
    return cv2.GaussianBlur(m, (0, 0), 1.5).clip(0, 1)


def person_mask(img):
    return refine(img, coarse(img))
