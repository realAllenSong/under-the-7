"""Linear EXR -> what a phone on a tripod would have saved. phone.py IN.exr OUT.(png|jpg) [ev] [seed]"""

import os

os.environ["OPENCV_IO_ENABLE_OPENEXR"] = "1"
import cv2, sys, numpy as np


def develop(a, ev=0.0, seed=0, grain=1.0):
    """a: linear BGR float"""
    h, w = a.shape[:2]
    k = w / 1920
    a = np.maximum(np.nan_to_num(a[..., :3]), 0).astype(np.float32) * 2**ev
    # lit rooms and signs outshine a wet street by more stops than the scene was lit for: open them up so they reach the clip
    y = a @ np.float32([0.0722, 0.7152, 0.2126])
    t = np.clip((cv2.GaussianBlur(y, (0, 0), 3 * k + 0.01) - 0.22) / 0.75, 0, 1)
    a *= (1 + 1.5 * t * t * (3 - 2 * t))[..., None]
    # lens: veiling glare and halation round lamps, measured in fractions of the frame; a little corner falloff and lateral colour
    hot = np.minimum(a, 45)
    q = cv2.resize(hot, (w // 4, h // 4), interpolation=cv2.INTER_AREA)
    G = sum(
        c * cv2.GaussianBlur(q, (0, 0), max(s * k / 4, 0.4))
        for s, c in ((4, 0.045), (14, 0.034), (48, 0.026), (170, 0.017))
    )
    H = cv2.GaussianBlur(np.maximum(q - 0.9, 0), (0, 0), max(9 * k / 4, 0.4))
    G += np.minimum(H, 6) * np.float32([0.010, 0.030, 0.105])  # halation: red bleeds furthest
    a = a * 0.878 + cv2.resize(G, (w, h), interpolation=cv2.INTER_LINEAR)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    r2 = ((xx - w / 2) ** 2 + (yy - h / 2) ** 2) / ((w / 2) ** 2 + (h / 2) ** 2)
    a *= (1 - 0.22 * r2)[..., None]
    for c, s in ((0, 1.0004), (2, 0.9996)):
        a[..., c] = cv2.warpAffine(
            a[..., c],
            np.float32([[s, 0, w / 2 * (1 - s)], [0, s, h / 2 * (1 - s)]]),
            (w, h),
            borderMode=cv2.BORDER_REPLICATE,
        )
    # sensor noise before the tone curve: shot + read, then the phone's own noise reduction (chroma smeared more than luma)
    g = np.random.default_rng(seed)
    a = a + g.normal(size=a.shape).astype(np.float32) * np.sqrt(a * 0.00045 + 0.0000035) * grain
    # tone: lifts shadows locally the way phone HDR does, S-curve, highlights roll to white and lose colour
    y = a @ np.float32([0.0722, 0.7152, 0.2126])
    base = cv2.GaussianBlur(np.log2(np.maximum(y, 1e-4)), (0, 0), 40 * k)
    a *= (2 ** np.clip((-3.4 - base) * 0.13, -0.35, 0.5))[..., None]
    y = np.maximum(a @ np.float32([0.0722, 0.7152, 0.2126]), 1e-6)[..., None]
    a = y + (a - y) * (1.06 / (1 + 0.10 * y))
    x = np.maximum(a, 0) * 1.15
    t = np.clip((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0, 1)
    v = np.where(t > 0.0031308, 1.055 * t ** (1 / 2.4) - 0.055, 12.92 * t) * 255
    yc = cv2.cvtColor(v.astype(np.float32) / 255, cv2.COLOR_BGR2YCrCb)
    yc[..., 1] = cv2.GaussianBlur(yc[..., 1], (0, 0), 1.6 * k + 0.01)
    yc[..., 2] = cv2.GaussianBlur(yc[..., 2], (0, 0), 1.6 * k + 0.01)
    d = yc[..., 0] - cv2.GaussianBlur(yc[..., 0], (0, 0), 1.1 * k + 0.2)
    yc[..., 0] += np.clip(d * 0.55, -0.05, 0.05)
    return np.clip(cv2.cvtColor(yc, cv2.COLOR_YCrCb2BGR) * 255, 0, 255)


if __name__ == "__main__":
    a = cv2.imread(sys.argv[1], cv2.IMREAD_UNCHANGED)
    o = develop(a, float(sys.argv[3]) if len(sys.argv) > 3 else 0.0, int(sys.argv[4]) if len(sys.argv) > 4 else 0)
    cv2.imwrite(
        sys.argv[2], o.round().astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 88] if sys.argv[2].endswith("jpg") else []
    )
