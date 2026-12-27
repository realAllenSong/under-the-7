"""Sound for making.py: the film's own mix over the same frames, opening up one layer at a time with the picture. making_sound.py MIX.wav OUT.wav"""

import os, sys, subprocess, numpy as np, soundfile as sf

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from audio import SR, band, db

x, r = sf.read(sys.argv[1])
assert r == SR
a = int(2.5 * SR)
x = x[a : a + int(8.5 * SR)]
T = np.arange(len(x)) / SR
at = lambda f: (f + 60) / 24
# how much of the street is let through while each layer is up: wire, clay, paint, lights, rain
CUT = (170, 420, 1100, 3200, 0)
GAIN = (-4, -3, -3, -1.5, 0)
EDGE = ((at(-26), at(-12)), (at(4), at(19)), (at(34), at(49)), (at(92), at(101)))
up = [np.interp(T, e, (0, 1)) for e in EDGE]
w = [1 - up[0]] + [up[i] * (1 - up[i + 1]) for i in range(3)] + [up[3]]
y = sum((band(x, 30, c) if c else x) * (np.sqrt(v) * db(g))[:, None] for c, g, v in zip(CUT, GAIN, w))
n = int(0.35 * SR)
y[:n] *= np.linspace(0, 1, n)[:, None]
n = int(0.7 * SR)
y[-n:] *= np.linspace(1, 0, n)[:, None]
raw = sys.argv[2] + ".raw.wav"
sf.write(raw, y / max(1, np.abs(y).max()), SR)
subprocess.run(
    ["ffmpeg", "-y", "-v", "error", "-i", raw, "-af", "loudnorm=I=-15.3:TP=-2.5:LRA=14", "-ar", "48000", sys.argv[2]],
    check=True,
)
os.remove(raw)
print(
    "level/half second",
    [round(20 * np.log10(np.sqrt((y[int(i * SR / 2) : int((i + 1) * SR / 2)] ** 2).mean()) + 1e-9)) for i in range(17)],
)
