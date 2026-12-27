"""Finished 4K frames -> film, without shimmer. film.py OUT.mp4 SOUND.wav [SHOTS] [GRAIN]
Each frame is steadied against three neighbours on either side (steady.py), then developed like a phone. SIZE=1920x1080 makes the small copy."""

import cv2, os, sys, subprocess, functools, numpy as np
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import phone, steady as S

F = os.path.join(
    os.path.abspath(
        os.environ.get("U7_FRAMES", os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "frames"))
    ),
    "film",
    "",
)
W, H = (int(v) for v in os.environ.get("SIZE", "3840x2160").split("x"))
ORDER = (("C", 120), ("A", 144), ("D", 108), ("B", 168))
EV = dict(C=0.35, A=0.45, D=0.55, B=0.40)
WB = dict(B=(0.92, 1.08, 1.0))
R = 3


@functools.lru_cache(9)
def load(s, i):
    return S.prep(S.read(f"{F}{s}/f_{i:04d}.exr"))


def clean(s, i, n):
    k = [j for j in range(i - R, i + R + 1) if 0 <= j < n]
    P = [load(s, j) for j in k]
    c = k.index(i)
    x = S.steady(P, c, shot=s)
    return smear(x, P, c) if s == "D" else x


def smear(x, P, c):
    """The denoiser leaves blotches on a car that is already motion-blurred. Where the picture really moved, blur a little along the way it drives."""
    f = P[c][1]
    m = None
    for j in (c - 1, c + 1):
        if 0 <= j < len(P):
            e = cv2.blur(np.abs(f - P[j][1]), (41, 41))
            m = e if m is None else np.minimum(m, e)
    m = cv2.GaussianBlur(np.clip((m - 0.45) / 0.5, 0, 1), (0, 0), 12)[..., None]
    y = np.exp2(cv2.GaussianBlur(np.log2(x + 0.002), (0, 0), sigmaX=11, sigmaY=2.2)) - 0.002
    return x * (1 - m) + np.maximum(y, 0) * m


def run(a):  # a stretch of neighbouring frames, so each file is read once
    s, i0, i1, n, at, grain = a
    cv2.setNumThreads(2)
    out = []
    for i in range(i0, i1):
        x = clean(s, i, n) * np.float32(WB.get(s, (1, 1, 1)))
        if W != 3840:
            x = cv2.resize(x, (W, H), interpolation=cv2.INTER_AREA)
        out.append(phone.develop(x, EV[s], at + i, grain).round().astype(np.uint8).tobytes())
    return out


if __name__ == "__main__":
    pick = sys.argv[3] if len(sys.argv) > 3 else "CADB"
    grain = float(sys.argv[4]) if len(sys.argv) > 4 else 0.6
    J = []
    at = 0
    t0 = None
    for s, n in ORDER:
        if s in pick:
            J += [(s, i, min(i + 8, n), n, at, grain) for i in range(0, n, 8)]
            t0 = at if t0 is None else t0
        at += n
    T = sum(b - a for _, a, b, *_ in J)
    ff = subprocess.Popen(
        [
            "ffmpeg",
            "-y",
            "-v",
            "error",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "bgr24",
            "-s",
            f"{W}x{H}",
            "-r",
            "24",
            "-i",
            "-",
            "-ss",
            str(t0 / 24),
            "-t",
            str(T / 24),
            "-i",
            sys.argv[2],
            "-c:a",
            "aac",
            "-b:a",
            "256k",
            "-c:v",
            "libx264",
            "-crf",
            os.environ.get("CRF", "16"),
            "-preset",
            "medium",
            "-pix_fmt",
            "yuv420p",
            "-colorspace",
            "bt709",
            "-color_primaries",
            "bt709",
            "-color_trc",
            "bt709",
            "-movflags",
            "+faststart",
            sys.argv[1],
        ],
        stdin=subprocess.PIPE,
    )
    with ProcessPoolExecutor(3) as X:
        for k in range(0, len(J), 3):
            for q in X.map(run, J[k : k + 3]):
                [ff.stdin.write(b) for b in q]
    ff.stdin.close()
    print("film", ff.wait(), T, "frames")
