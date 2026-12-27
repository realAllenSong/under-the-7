"""The street building itself: one locked shot from wire to rain, one layer at a time. making.py OUT.mp4 SOUND.wav [FAST]
Wipes run left to right; the last one hides behind the taxi, which leaves the road wet. SIZE=1920x1080 makes the small copy, FAST skips the steadying."""

import cv2, os, sys, subprocess, functools, numpy as np
from concurrent.futures import ProcessPoolExecutor
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import phone, steady as S

D = os.path.join(
    os.path.abspath(
        os.environ.get("U7_FRAMES", os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "frames"))
    ),
    "",
)
W, H = (int(v) for v in os.environ.get("SIZE", "3840x2160").split("x"))
K = W / 3840
FAST = "FAST" in sys.argv
A0, A1 = -60, 144
#        folder        first  last  ev    label        a line of the code that makes it
STAGE = (
    ("stages/wire", -60, -13, 0.0, "wireframe", "def rivets(P, N_, mat, r=.017):"),
    ("stages/clay", -26, 19, 1.5, "clay", "def beam(b, x, y0, y1, z0, z1, ...):"),
    ("stages/paint", 4, 49, 0.45, "paint", "def steel(wear=0.):"),
    ("stages/lamps", 34, 113, 0.45, "lights", "lampat((x, 9.6, 6.6), (1, .74, .44), 260, .3)"),
    ("film/A", 0, 143, 0.45, "rain", "def road(wet=1.):"),
)
WIPE = ((-26, -12), (4, 19), (34, 49))
TAXI = lambda f: 0.53 - 0.078 * (f - 96)  # where the middle of the taxi is, in frame widths
MONO = (
    "/System/Library/Fonts/Menlo.ttc",
    "C:/Windows/Fonts/consola.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
)


def mono(size):
    p = next((p for p in MONO if os.path.exists(p)), None)
    return ImageFont.truetype(p, size) if p else ImageFont.load_default(size)


ease = lambda t: (lambda q: q * q * (3 - 2 * q))(min(1.0, max(0.0, t)))


@functools.lru_cache(9)
def load(k, f):
    return S.prep(S.read(f"{D}{STAGE[k][0]}/f_{f:04d}.exr"))


@functools.lru_cache(3)
def pic(k, f):
    _, a, b, ev, *_ = STAGE[k]
    if FAST or k == 0:
        x = S.read(f"{D}{STAGE[k][0]}/f_{f:04d}.exr")
    else:
        q = [j for j in range(f - 3, f + 4) if a <= j <= b]
        x = S.steady([load(k, j) for j in q], q.index(f), shot="A" if k == 4 else None)
    if x.shape[1] != W:
        x = np.maximum(cv2.resize(x, (W, H), interpolation=cv2.INTER_AREA if x.shape[1] > W else cv2.INTER_CUBIC), 0)
    return phone.develop(x, ev, f + 500, 0.0 if k == 0 else 0.6)


def edge(x, soft):
    g = (np.arange(W, dtype=np.float32) / W - x) / soft
    return np.clip(0.5 - g, 0, 1)[None, :, None]  # 1 on the left of x


@functools.lru_cache(5)
def text(k):
    im = Image.new("L", (W, int(340 * K)))
    d = ImageDraw.Draw(im)
    F = lambda s: mono(int(s * K))
    d.text((150 * K, 10 * K), STAGE[k][4], 255, F(150))
    d.text((150 * K, 205 * K), STAGE[k][5], 205, F(80))
    return np.asarray(im, np.float32)[..., None] / 255


def frame(f):
    if f < WIPE[0][0]:
        x = pic(0, f)
    for k, (a, b) in enumerate(WIPE):
        if a <= f < b:
            e = edge(-0.04 + 1.08 * ease((f - a + 0.5) / (b - a)), 0.05)
            x = pic(k + 1, f) * e + pic(k, f) * (1 - e)
    for k, (a, b) in ((1, (-12, 4)), (2, (19, 34)), (3, (49, 86))):
        if a <= f < b:
            x = pic(k, f)
    if f >= 86:
        c = TAXI(f)
        if c > 1.12:
            x = pic(3, f)
        elif c < -0.12:
            x = pic(4, f)
        else:
            e = edge(c, 0.20)
            x = pic(3, f) * e + pic(4, f) * (1 - e)
    if f < A0 + 16:
        x = x * edge(-0.04 + 1.08 * ease((f - A0 + 0.5) / 16), 0.05)  # the wire draws itself on
    on = (A0 + 10, -17, 13, 43, 109)
    off = (-21, 9, 39, 90, 138)
    y0 = int(H - 440 * K)
    for k in range(5):
        a = min(ease((f - on[k]) / 5), ease((off[k] - f) / 5))
        if a > 0:
            t = text(k)
            q = x[y0 : y0 + t.shape[0]].copy()
            sh = cv2.GaussianBlur(t, (0, 0), 16 * K)[..., None]
            q *= 1 - 0.8 * a * np.clip(sh * 3.2, 0, 1)
            x = x.copy()
            x[y0 : y0 + t.shape[0]] = q + (np.float32([236, 240, 242]) - q) * t * a
    return x


def run(a):
    cv2.setNumThreads(2)
    return [np.clip(frame(f), 0, 255).round().astype(np.uint8).tobytes() for f in range(*a)]


if __name__ == "__main__":
    if sys.argv[1].endswith(".jpg"):
        [cv2.imwrite(sys.argv[1].replace(".jpg", f"_{int(f):+04d}.jpg"), frame(int(f))) for f in sys.argv[2].split(",")]
        sys.exit()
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
            "-shortest",
            sys.argv[1],
        ],
        stdin=subprocess.PIPE,
    )
    J = [(i, min(i + 6, A1)) for i in range(A0, A1, 6)]
    with ProcessPoolExecutor(2) as X:
        for k in range(0, len(J), 2):
            for q in X.map(run, J[k : k + 2]):
                [ff.stdin.write(b) for b in q]
    ff.stdin.close()
    print("making", ff.wait(), A1 - A0, "frames")
