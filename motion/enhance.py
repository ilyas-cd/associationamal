"""Sharper still from video: optical-flow multi-frame stacking + Richardson-Lucy deconvolution."""
import subprocess
import cv2
import numpy as np
from skimage.restoration import richardson_lucy


def grab(src, t, n=5, fps=50):
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", str(t - (n // 2) / fps), "-i", src, "-frames:v", str(n),
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    k = len(raw) // (1080 * 1920 * 3)
    return list(np.frombuffer(raw, np.uint8)[:k * 1080 * 1920 * 3].reshape(k, 1920, 1080, 3))


def stack(frames):
    ref = frames[len(frames) // 2]
    rg = cv2.cvtColor(ref, cv2.COLOR_RGB2GRAY)
    h, w = rg.shape
    gx, gy = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
    acc = [ref.astype(np.float32)]
    for f in frames:
        if f is ref:
            continue
        fg = cv2.cvtColor(f, cv2.COLOR_RGB2GRAY)
        flow = cv2.calcOpticalFlowFarneback(rg, fg, None, 0.5, 4, 21, 5, 7, 1.5, 0)
        warped = cv2.remap(f, gx + flow[..., 0], gy + flow[..., 1], cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
        # reject badly aligned pixels
        err = np.abs(warped.astype(np.float32) - ref.astype(np.float32)).mean(2, keepdims=True)
        wgt = np.clip(1 - (err - 6) / 14, 0, 1)
        acc.append(warped.astype(np.float32) * wgt + ref.astype(np.float32) * (1 - wgt))
    return np.median(np.stack(acc), 0)


def deconv(img, sigma=1.15, iters=12, amount=0.85):
    ycc = cv2.cvtColor(np.clip(img, 0, 255).astype(np.uint8), cv2.COLOR_RGB2YCrCb).astype(np.float32)
    r = int(sigma * 4) | 1
    ax = np.arange(-r, r + 1)
    psf = np.exp(-(ax[:, None] ** 2 + ax[None, :] ** 2) / (2 * sigma ** 2))
    psf /= psf.sum()
    y = ycc[..., 0] / 255
    d = richardson_lucy(y, psf, num_iter=iters, clip=False)
    ycc[..., 0] = np.clip((y + amount * (d - y)) * 255, 0, 255)
    return cv2.cvtColor(ycc.astype(np.uint8), cv2.COLOR_YCrCb2RGB)


def upscale(img, s):
    h, w = img.shape[:2]
    up = cv2.resize(img, (int(w * s), int(h * s)), interpolation=cv2.INTER_LANCZOS4).astype(np.float32)
    blur = cv2.GaussianBlur(up, (0, 0), 2.2)
    return np.clip(up + 0.45 * (up - blur), 0, 255).astype(np.uint8)


def enhanced_frame(src, t):
    fr = grab(src, t)
    st = stack(fr)
    return deconv(st), fr[len(fr) // 2]
