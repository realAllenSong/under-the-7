"""The sound: a real elevated train recorded from the street in Astoria, Queens, carries the whole film; everything else is what a wet street does around it.
sound.py OUT.wav [--city FILE] [--drip FILE]

The two CC0 recordings that carry the film are in assets/sound. The film also has a quiet city bed and recorded water drops from
Apple's sound library, which may be used in a soundtrack but not passed on. Give your own recordings to fill those two layers, or leave them out."""

import os, sys, subprocess, numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from audio import SR, band, db, load, place

W = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "sound", "")
given = lambda k: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else None
CITY, DRIP = given("--city"), given("--drip")
END = 22.5
N = int(END * SR)
T = np.arange(N) / SR
M = np.zeros((N + 3 * SR, 2))
curve = lambda *p: np.interp(T, *zip(*p))
rms = lambda x: np.sqrt((x**2).mean()) + 1e-9
norm = lambda x, d: x / rms(x) * db(d)
fit = lambda x: np.vstack([x[:N], np.zeros((max(0, N - len(x)), 2))])


def xfade(a, b, s):
    n = int(s * SR)
    w = np.linspace(0, 1, n)[:, None]
    return np.vstack([a[:-n], a[-n:] * np.cos(w * np.pi / 2) + b[:n] * np.sin(w * np.pi / 2), b[n:]])


# the train: its nose is over the first camera at 4.4 s (13 s into the recording), its tail clears the crossing at 20.3 s (44 s into it)
f = W + "413387_astoria-nyc-elevated-train-passes-above.mp3"
tr = fit(norm(xfade(load(f, 8.6, 16.5), load(f, 39.2, 9.5), 1.0), -17))
near = band(tr, 38)
far = band(tr, 60, 5200)  # under it / from half a block away
g = lambda *p: curve(*p)[:, None]
M[:N] += near * db(
    g(
        (0, -4),
        (3, -2),
        (4.6, 0),
        (4.99, 0),
        (5.01, 1.5),
        (10.99, 1.5),
        (11.01, -1.5),
        (15.49, -1.5),
        (15.51, -60),
        (END, -60),
    )
)
M[:N] += far * db(g((0, -60), (15.49, -60), (15.51, 1.5), (18.5, 2), (20.1, 0), (21.3, -9), (22.5, -20)))
# the city under everything: it comes back when the train has gone
if CITY:
    M[:N] += fit(norm(band(load(CITY, 4, END + 1), 60, 7000), -20)) * db(
        g((0, -13), (4, -15), (16, -17), (20.2, -16), (21.3, -11), (22.5, -10))
    )
# tyres on wet asphalt, once, as the cross-street cars come on
car = load(W + "462862_passing-car-wet-road.mp3", 0, 5.7)
pk = np.argmax(np.convolve(np.abs(car).mean(1)[::480], np.ones(30), "same")) * 480 / SR
print("car is closest at", round(float(pk), 2), "s of its recording")


def pas(at, gain, pan, lo=120, hi=9000):  # its loudest moment lands when the car is nearest in the picture
    x = norm(band(car, lo, hi), -24)
    off = at - pk
    x = x[int(max(0, -off) * SR) :]
    n = int(0.3 * SR)
    x = x.copy()
    x[:n] *= np.linspace(0, 1, n)[:, None]
    place(M, x, max(0, off), gain, pan)


pas(3.7, 0, (-0.1, 0.7))
pas(9.0, 3, (0.8, -0.8))
pas(13.8, 2, (0.6, -0.8))
pas(21.6, -4, (0.35, -0.1))
# the shoe arcs on the wet rail: a short dry crackle, made here from noise
t_ = 5 + 52 / 24
r_ = np.random.default_rng(8)
for dt, a_ in ((0, 1.0), (0.042, 0.8), (0.125, 0.7), (0.375, 0.5)):
    n = int(0.07 * SR)
    z = r_.standard_normal((n, 2)) * (r_.random((n, 1)) > 0.82) * np.exp(-np.arange(n) / (0.014 * SR))[:, None] * a_
    place(M, band(z, 1800, 14000), t_ + dt, -15, 0.1)
# drips: one recorded drop per ring in the picture (periods and phases are the ones in shots.zsh)
LIST = []
on = []
if DRIP:
    d = load(DRIP, 0, 33)
    e = np.abs(band(d, 700)).max(1)
    h = int(0.01 * SR)
    env = e[: len(e) // h * h].reshape(-1, h).max(1)
    on = [
        i
        for i in range(3, len(env) - 30)
        if env[i] > 0.25 * env.max()
        and env[i] > 4 * env[i - 3 : i].mean()
        and env[i] == env[max(0, i - 10) : i + 20].max()
    ]
    r = np.random.default_rng(3)

    def drop(t, gain, pan):
        i = on[r.integers(len(on))] * h
        x = d[max(0, i - int(0.004 * SR)) : i + int(0.30 * SR)].copy()
        x *= np.linspace(1, 0, len(x))[:, None] ** 1.5
        place(M, x / np.abs(x).max(), t, gain, pan)
        LIST.append(round(float(t), 2))

    for per, ph, pan, gn in (
        (1.9, 0.3, -0.2, -19),
        (2.6, 1.4, -0.1, -21),
        (1.5, 0.8, -0.15, -23),
        (3.1, 2.2, -0.35, -18),
    ):
        t = per - ph
        while t < 4.95:
            drop(t, gn, pan)
            t += per
    for t, gn, pan in ((20.9, -24, -0.6), (21.5, -21, 0.5), (22.0, -25, -0.3)):
        drop(t, gn, pan)
x = M[:N]
n = int(0.25 * SR)
x[:n] *= np.linspace(0, 1, n)[:, None]
n = int(0.6 * SR)
x[-n:] *= np.linspace(1, 0, n)[:, None]
import soundfile as sf

raw = sys.argv[1] + ".raw.wav"
sf.write(raw, x / max(1, np.abs(x).max()), SR)
subprocess.run(
    ["ffmpeg", "-y", "-v", "error", "-i", raw, "-af", "loudnorm=I=-14:TP=-1.5:LRA=14", "-ar", "48000", sys.argv[1]],
    check=True,
)
os.remove(raw)
print("drops", len(on), "found; placed at", LIST)
print("level/s", [round(20 * np.log10(rms(x[i * SR : (i + 1) * SR]))) for i in range(int(END))])
