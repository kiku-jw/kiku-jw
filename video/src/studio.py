"""Small sample player. Time in seconds, gates include the release."""

from functools import lru_cache

import numpy as np
import soundfile as sf
from scipy import signal

from project import ROOT, SECONDS

SR = 44100
L = SECONDS * SR
files = {p.stem: p for p in (ROOT / "samples").glob("*.wav")}


def n(t):
    return int(round(t * SR))


def blank():
    return np.zeros((L, 2))


def eq(x, lo=0, hi=0, order=2):
    for edge, kind in [(lo, "highpass"), (hi, "lowpass")]:
        if edge:
            x = signal.sosfilt(
                signal.butter(order, edge, btype=kind, fs=SR, output="sos"), x, axis=0
            )
    return x


def panmix(dst, t, x, pan=0):
    j = n(t)
    stop = min(len(dst), j + len(x))
    first = max(0, j)
    if first >= stop:
        return
    v = x[first - j : stop - j]
    if v.ndim == 1:
        v = v[:, None]
    dst[first:stop] += v * np.sqrt([1 - pan, 1 + pan])


@lru_cache(None)
def raw(key):
    data, rate = sf.read(files[key], always_2d=True, frames=n(3.6))
    if rate != SR:
        raise ValueError("Expected a 44.1 kHz source")
    return np.mean(data, axis=1)


def hit(
    bus,
    t,
    key,
    vol,
    dur=0.45,
    rate=1.0,
    pan=0.0,
    lp=0,
    hp=0,
    att=0.00022,
    rel=0.04,
    decay=0,
    start=0,
    rms=0.0,
    bend=0.0,
    reverse=False,
    endpan=None,
):
    x = raw(key)
    limit = min(len(x), int(n(dur) * rate + n(start) + n(0.016 + abs(bend) * 0.04)))
    idx = np.arange(n(dur)) * rate
    if bend:
        idx += (1.0 - np.exp(-idx / (0.04 * SR))) * bend * 0.04 * SR
    idx += n(start)
    idx = idx[idx < limit - 1]
    y = np.interp(idx, np.arange(limit), x[:limit])
    if reverse:
        y = y[::-1]
    y = eq(y, hp, lp)
    times = np.arange(len(y)) / SR
    a = np.minimum(1, times / max(att, 1 / SR))
    b = np.minimum(1, times[::-1] / max(rel, 1 / SR))
    y *= np.sin(a * (np.pi / 2)) * np.sin(b * (np.pi / 2)) ** 2 * np.exp(-times * decay)
    norm = np.max(np.abs(y)) + 1e-11
    if rms:
        z = y[: n(0.14)]
        norm = max(norm * 0.49, (1 - rms) * norm + rms * np.sqrt(np.mean(z * z)) * 3.7)
    y *= vol / norm
    if endpan is not None:
        p = np.linspace(pan, endpan, len(y))
        y = y[:, None] * np.sqrt(np.stack([1 - p, 1 + p], axis=1))
        pan = 0
    panmix(bus, t, y, pan)


# A short, asymmetric set of early reflections followed by a diffuse tail.
@lru_cache(None)
def impulse(size, seed):
    rng = np.random.default_rng(seed)
    seconds = np.arange(n(size * 1.05)) / SR
    v = rng.normal(size=len(seconds)) * np.exp(-seconds * 6.85 / size)
    v *= np.clip((seconds - 0.013 * size - 0.01) / 0.034, 0, 1)
    v = eq(v, 270, 5700)
    v /= np.linalg.norm(v)
    for i, amp in enumerate((0.82, -0.44, 0.27, -0.3, 0.37, -0.22)):
        v[n(0.009 + size * (0.007 + i * 0.005) + rng.uniform(0, 0.004))] += amp
    return v / np.linalg.norm(v)


def room(x, size=0.47):
    mono = x.mean(axis=1)
    return np.column_stack([signal.fftconvolve(mono, impulse(size, j))[:L] for j in (46, 73)])


def wav(path, x):
    sf.write(path, x, SR, subtype="FLOAT")
