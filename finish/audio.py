"""The few sound helpers the mix needs. Sounds are (n, 2) float arrays at 48 kHz; numpy and ffmpeg only."""

import subprocess

import numpy as np

SR = 48000


def db(d):
    """decibels -> factor"""
    return 10 ** (np.asarray(d) / 20)


def load(path, start=0.0, dur=None):
    """a stretch of any audio file, as stereo at 48 kHz"""
    length = ["-t", str(dur)] if dur else []
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-ss", str(start), *length, "-i", path]
    r = subprocess.run([*cmd, "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True)
    if not r.stdout:
        raise FileNotFoundError(f"{path}: {r.stderr.decode()[:200]}")
    return np.frombuffer(r.stdout, np.float32).reshape(-1, 2).astype(float)


def band(x, lo=None, hi=None, order=2):
    """keep what lies between lo and hi hertz"""
    n = len(x) + SR // 2
    f = np.maximum(np.fft.rfftfreq(n, 1 / SR), 1e-6)
    H = np.ones(len(f))
    if lo:
        H = H / np.sqrt(1 + (lo / f) ** (2 * order))
    if hi:
        H = H / np.sqrt(1 + (f / hi) ** (2 * order))
    return np.fft.irfft(np.fft.rfft(x, n, axis=0) * H[:, None], n, axis=0)[: len(x)]


def place(buf, x, at, gain=0.0, pan=0.0):
    """add x to buf at a time in seconds; gain in dB, pan -1..1 or (from, to) for a sound that travels"""
    s = int(round(at * SR))
    x = x[max(0, -s) :]
    s = max(0, s)
    n = min(len(x), len(buf) - s)
    if n <= 0:
        return
    p = np.linspace(*pan, n) if isinstance(pan, tuple) else np.full(n, float(pan))
    g = db(gain)
    for channel, side in enumerate((np.cos, np.sin)):
        buf[s : s + n, channel] += x[:n, channel] * side((p + 1) * np.pi / 4) * 2**0.5 * g
