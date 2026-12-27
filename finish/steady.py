"""Takes the shimmer out of a locked shot. Each frame is averaged with its neighbours wherever nothing moved; a neighbour is first
matched to this frame's local light level, so passing headlights stay, and moving things (cars, train, rings) fall back to the frame itself."""

import os

os.environ["OPENCV_IO_ENABLE_OPENEXR"] = "1"
import cv2, math, functools, numpy as np

Y = np.float32([0.0722, 0.7152, 0.2126])
E = 0.002


def read(p):
    return np.maximum(np.nan_to_num(cv2.imread(p, cv2.IMREAD_UNCHANGED)[..., :3]), 0).astype(np.float32)


def prep(x):
    k = x.shape[1] / 3840
    l = np.log2(x @ Y + E)
    f = cv2.GaussianBlur(l, (0, 0), 1.6 * k + 0.3)
    s = cv2.resize(
        cv2.resize(l, None, fx=0.25, fy=0.25, interpolation=cv2.INTER_AREA),
        (max(8, int(240)), 135),
        interpolation=cv2.INTER_AREA,
    )
    m = cv2.resize(
        cv2.GaussianBlur(cv2.resize(l, None, fx=0.25, fy=0.25, interpolation=cv2.INTER_AREA), (0, 0), 3.5 * k + 0.3),
        (x.shape[1], x.shape[0]),
        interpolation=cv2.INTER_LINEAR,
    )
    return x, f, m


# The wet road glints differently in every frame, which looks like movement but is noise. The road is a plane and the camera is locked, so the
# pixels are known: there, only a change on a large scale (a car, a headlight) counts. The rain rings (x, y in metres) are left alone.
CAM = dict(
    C=(-4.9, 10.2, 0.34, 19, 88, 40, 14, ((-6.1, 12.6), (-5.9, 13.6), (-5.7, 11.9))),
    A=(2.4, 0.4, 1.52, 6, 94.5, 36, 24, ((1.9, 5.3), (0.7, 6.1), (3.1, 6.6))),
    D=(4.4, 1.6, 1.35, 39, 90.6, 58, 24, ()),
    B=(-19, -1.5, 1.5, -58, 99.5, 30, 34, ()),
)  # x, y, z, yaw, pitch, lens, how far, rings


@functools.lru_cache(4)
def road(s, w, h):
    x0, y0, z0, yaw, pitch, lens, far, rings = CAM[s]
    a, b = math.radians(pitch), math.radians(yaw)
    X, Y = np.meshgrid((np.arange(w) + 0.5 - w / 2) / w * 36 / lens, (h / 2 - np.arange(h) - 0.5) / w * 36 / lens)
    X, Y = X.astype(np.float32), Y.astype(np.float32)
    u, v = Y * math.cos(a) + math.sin(a), Y * math.sin(a) - math.cos(a)
    dx, dy = X * math.cos(b) - u * math.sin(b), X * math.sin(b) + u * math.cos(b)
    t = np.where(v < -1e-4, -z0 / np.minimum(v, -1e-4), 1e6)
    gx, gy = x0 + dx * t, y0 + dy * t
    r = np.hypot(gx - x0, gy - y0)
    m = np.clip((far - r) / 4, 0, 1)
    for px, py in rings:
        m = m * np.clip((np.hypot(gx - px, gy - py) - 0.42) / 0.12, 0, 1)
    if s in "CA":
        m = m * np.clip((6.75 - np.abs(gx)) / 0.1, 0, 1)
    return m.astype(np.float32)


def coarse(x):
    """light and colour of the picture on the scale of a wheel: log luminance, then blue and red against green"""
    q = np.log2(cv2.GaussianBlur(cv2.resize(x, (480, 270), interpolation=cv2.INTER_AREA), (0, 0), 3) + E)
    return np.dstack([np.log2(np.exp2(q) @ Y), q[..., 0] - q[..., 1], q[..., 2] - q[..., 1]])


def steady(P, i, tol=0.32, shot=None):
    """P: prepared frames around this one, i: its place. tol: how much detail (in stops) may differ and still count as the same thing"""
    x, f, m = P[i]
    h, w_ = x.shape[:2]
    out = x.copy()
    W = np.ones((h, w_), np.float32)
    k = w_ / 3840
    big = lambda q: cv2.resize(q.astype(np.float32), (w_, h), interpolation=cv2.INTER_LINEAR)
    near = np.ones((13, 13), np.uint8)
    c = coarse(x)
    R = road(shot, w_, h) if shot else None
    for j, (y, g, n) in enumerate(P):
        if j == i:
            continue
        d = m - n
        e = np.abs(f - g - d)
        e = cv2.blur(e, (int(5 * k) | 1, int(5 * k) | 1))
        w = np.exp(-((e / tol) ** 2)) * np.exp(-((d / 0.9) ** 2))
        w[w < 0.08] = 0
        gain = 2 ** np.clip(d, -1.5, 1.5)
        dc = c - coarse(y)
        hue = cv2.dilate(np.hypot(dc[..., 1], dc[..., 2]), near)
        same = np.exp(-((hue / 0.40) ** 4))
        w = w * big(same)  # another colour: something passed
        if shot:
            r = R * big(same * np.exp(-((cv2.dilate(np.abs(dc[..., 0]), near) / 0.55) ** 4)))
            gain = gain * (1 - r) + big(2 ** np.clip(dc[..., 0], -1.0, 1.0)) * r
            w = np.maximum(w, r)
        out += y * (w * gain)[..., None]
        W += w
    return out / W[..., None]
