import math
import wave
from math import pi

import numpy as np

from project import AUDIO, BEATS, SECONDS, effect_beat

rng = np.random.default_rng(1108)
sr = 48000
beat = SECONDS / BEATS
length = sr * SECONDS
music = np.zeros((length, 2))
drums = music.copy()
fx = music.copy()
tau = 2 * pi


def clock(d):
    return np.arange(round(sr * d), dtype="float64") / sr


def note(n):
    return 440 * 2 ** ((n - 69) / 12)


def fade(t, att=0.003, rel=0.018):
    return np.minimum(t / att, 1) * np.clip((t[-1] - t) / rel, 0, 1)


def put(bus, b, v, pan=0, echo=0):
    start = round(b * beat * sr)
    count = min(len(v), length - start)
    if count <= 0:
        return
    val = v[:count, None] * np.sqrt([1 - pan, 1 + pan])
    if start < 0:
        bus[: count + start] += val[-start:]
    else:
        bus[start : start + count] += val
    if echo:
        put(bus, b + 0.75, v * echo, -pan * 0.8 + 0.2)
        put(bus, b + 1.5, v * echo**2, pan * 0.7 - 0.2)


def noise(t, lo, hi):
    f = np.fft.rfftfreq(len(t), 1 / sr)
    env = np.minimum(f / lo, 1) ** 2 * np.exp(-((f / hi) ** 4))
    z = np.fft.irfft(np.fft.rfft(rng.normal(size=len(t))) * env, n=len(t))
    return z / z.std()


def kick(b, powr=1):
    t = clock(0.38)
    env = np.exp(-t * 10.8) * fade(t, 0.00055, 0.08)
    phase = tau * (48 * t + 3.2 * (1 - np.exp(-t * 44)) + 1.3 * (1 - np.exp(-t * 205)))
    tone = np.tanh(1.55 * np.sin(phase)) * env
    put(drums, b, powr * 0.75 * (tone + 0.13 * noise(t, 3100, 8600) * np.exp(-320 * t)))


def snare(b, powr=1):
    t = clock(0.24)
    n = noise(t, 1800, 10700)
    body = np.sin(tau * (181 * t + 0.31 * (1 - np.exp(-t * 86)))) * np.exp(-31 * t)
    put(drums, b, powr * 0.32 * (body + 0.59 * n * np.exp(-20 * t)) * fade(t, 0.001))
    for i in range(3):
        put(
            drums,
            b + 0.013 * i,
            0.108 * powr * noise(t, 880, 6800) * np.exp(-(87 if i < 2 else 25) * t) * fade(t, 0.0003),
            0.5 * (-1) ** i,
        )


def hat(b, loud=1, op=False):
    t = clock(0.19 if op else 0.078)
    put(
        drums,
        b,
        loud * 0.083 * noise(t, 10000, 15500) * np.exp(-t * (24 if op else 69)) * fade(t, 0.00072),
        rng.uniform(-0.6, 0.6),
    )


def bass(b, n, d, v=0.4):
    t = clock(d * beat)
    phase = tau * (note(n) * t + 0.045 * (1 - np.exp(-t * 45)))
    put(
        music,
        b,
        v
        * np.tanh(1.35 * np.sin(phase) + 0.25 * np.sin(phase * 2 + 0.15) + 0.09 * np.sin(phase * 3))
        * fade(t, 0.008, 0.046)
        * (0.59 + 0.41 * np.exp(-8 * t)),
    )


def bell(b, n, vol=0.18, pan=0.1, d=0.84):
    t = clock(d)
    phase = note(n) * tau * t
    z = np.exp(-t * 7)
    tone = (
        np.sin(phase + 1.1 * z * np.sin(2 * phase))
        + 0.29 * np.sin(phase * 2.006)
        + 0.13 * np.sin(phase * 3.01)
        + 0.07 * np.sin(phase * 5.01) * z
    )
    put(music, b, vol * tone * np.exp(-4.65 * t) * fade(t, 0.003), pan, 0.26)


def chord(b, notes, d, vol):
    t = clock(d * beat + 0.18)
    for j, n in enumerate(notes):
        p = tau * t * note(n)
        z = (
            np.sin(p + 0.35 * np.sin(2 * p) * np.exp(-10 * t))
            + 0.63 * np.sin(p * 0.996)
            + 0.28 * np.sin(p * 2.003)
            + 0.12 * np.sin(p * 3.01)
        )
        put(
            music,
            b + 0.016 * j,
            vol * z * (0.34 + 0.66 * np.exp(-7 * t)) * fade(t, 0.019, 0.20),
            (-1) ** j * 0.57,
            0.14,
        )


def sweep(b, d=0.45, v=1, pan=0.5):
    t = clock(d)
    x = t / d
    env = np.exp(-(((x - 0.71) / 0.232) ** 2)) * fade(t, 0.030, 0.07)
    y = (
        (
            0.043 * noise(t, 490, 2200)
            + 0.027 * noise(t, 5000, 11700)
            + 0.071 * np.sin(2 * pi * (105 * t + 415 * t**2))
        )
        * env
        * v
    )
    put(fx, b - d * 0.74 / beat, y * (1 - x), pan)
    put(fx, b - d * 0.74 / beat, y * x, -pan)


def click(b, n=430, p=0.1):
    t = clock(0.075)
    y = noise(t, 600, 8500) * 0.062 * np.exp(-t * 100) + 0.21 * np.sin(tau * t * n) * np.exp(-t * 74)
    put(fx, b, y * fade(t, 0.00026), p)


def drop(b, n=78):
    t = clock(0.22)
    p = note(n) * tau * (t + 0.004 * np.exp(-97 * t))
    put(fx, b, 0.168 * np.sin(p) * np.exp(-t * 15) * fade(t, 0.002), 0.15, 0.18)


chords = [
    (0, 30, [54, 57, 61, 68]),
    (3, 26, [54, 57, 61, 64]),
    (8, 33, [52, 56, 61, 71]),
    (13, 28, [52, 56, 59, 66]),
    (18, 30, [52, 57, 61, 68]),
    (23, 26, [54, 57, 61, 64]),
    (28, 33, [52, 59, 61, 68]),
]
for i, (b, n, notes) in enumerate(chords):
    chord(b, notes, 2.15 if b != 28 else 3.32, 0.056)
    bass(b, n, 1.33, 0.39)
    if i in range(1, 6):
        chord(b + 2.48, notes, 1.20, 0.061)
        chord(b + 4, notes, 0.39, 0.043)
        bass(b + 1.52, n + 12, 0.4, 0.28)
        bass(b + 2.48, n, 0.75, 0.37)
        bass(b + 3.70, n + 7, 0.48, 0.33)
    if b:
        sweep(effect_beat(b), 0.56, 0.94, (-1) ** i * 0.69)
for b in [
    0,
    2.48,
    3,
    4.5,
    5.75,
    7,
    8,
    9.5,
    10.75,
    12.5,
    13,
    14.5,
    15.75,
    17,
    18,
    19.5,
    20.75,
    22.5,
    23,
    24.5,
    25.75,
    27,
    28,
]:
    kick(b, 0.79 if b % 1 else 1)
for b in [1, 4, 6, 9, 11, 14, 16, 19, 21, 24, 26]:
    snare(b, 0.9)
for i in range(4, 56):
    hat(i * 0.5 + 0.016 * (i % 2), 0.74 if i % 2 else 0.46, i % 4 == 3)
    if i % 4 in [0, 3]:
        hat(i * 0.5 + 0.272, 0.33)
for b, n in [
    (0, 73),
    (0.51, 76),
    (1.5, 80),
    (2.28, 76),
    (3, 81),
    (3.74, 76),
    (4.5, 73),
    (5.5, 69),
    (6.25, 76),
    (7, 73),
    (8, 76),
    (8.75, 71),
    (9.5, 73),
    (10.5, 76),
    (11.25, 80),
    (12.25, 76),
    (13, 71),
    (13.75, 68),
    (14.5, 66),
    (16.25, 68),
    (17, 71),
    (18, 73),
    (18.75, 76),
    (19.5, 80),
    (20.5, 81),
    (21.25, 80),
    (22, 76),
    (23, 78),
    (23.75, 73),
    (24.5, 69),
    (25.5, 73),
    (26.25, 76),
    (27, 80),
    (28, 81),
    (28.5, 76),
    (29, 73),
    (29.75, 71),
    (30, 69),
]:
    bell(b, n, 0.158 if b % 1 == 0 else 0.102, 0.32 * math.sin(b * 3.14 / 3))
for b, n in [
    (3.4, 780),
    (3.56, 640),
    (3.71, 450),
    (15.63, 1320),
    (19.51, 520),
    (19.6, 349),
    (21.62, 735),
    (21.72, 470),
    (24.85, 552),
    (26.6, 620),
]:
    click(effect_beat(b), n)
for b, n in [(8.76, 83), (9.26, 88), (15.92, 85), (16.13, 88), (21.97, 85), (29.22, 88)]:
    drop(effect_beat(b), n)
sweep(effect_beat(5.36), 0.31, 0.97)
sweep(effect_beat(20.47), 0.33, 0.84)
sweep(28.67, 0.65, 0.71)
music *= AUDIO["music"]
drums *= AUDIO["drums"]
fx *= AUDIO["effects"]
mix = music + drums + fx
for i in range(6):
    start = int((0.061 + i * 0.0576) * sr)
    mix[start:] += music[:-start, ::-1] * (0.12 * (0.74**i))
mix = np.tanh(mix * 1.31)
mix *= 0.899 / max(1e-9, np.max(np.abs(mix)))
mix = fade(clock(SECONDS), 0.008, 0.38)[:, None] * mix
print(np.max(np.abs(mix)), np.mean(mix**2) ** 0.5)
with wave.open("build/soundtrack.wav", "wb") as w:
    w.setparams((2, 2, sr, length, "NONE", ""))
    w.writeframes(np.int16(mix * 32767).tobytes())
