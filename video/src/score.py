"""KikuAI / 15 second instrumental cue. One measure per product at 102.4 bpm."""

import numpy as np

from project import effect_time
from studio import blank, hit, wav

gtr, keys, bass, drums, air, fx, lead, top = [blank() for _ in range(8)]
dice = np.random.default_rng(2407)
rand = dice.uniform
quarter = 60 / 102.4


def beat(b):
    # Delay offbeat sixteenths slightly. Each app occupies one bar.
    phase = b % 1
    late = 0.017 if phase == 0.25 else 0.013 if phase == 0.75 else 0.004 if phase == 0.5 else 0
    return (2.4 + b) * quarter + late


G = dict(
    zip(
        [45, 48, 51, 54, 57, 60, 63, 66, 69, 72, 75],
        "a2 c3 eb3 gb3 a3 c4 eb4 gb4 a4 c5 eb5".split(),
    )
)
B = dict(zip([24, 26, 29, 32, 35, 38, 41, 44, 47, 50], "c1 d1 f1 ab1 b1 d2 f2 ab2 b2 d3".split()))
P = dict(
    zip(
        [48, 52, 54, 56, 58, 60, 62, 64, 66, 68, 70, 72, 74, 76, 78, 80],
        "C3 E3 Fs3 Gs3 As3 C4 D4 E4 Fs4 Gs4 As4 C5 D5 E5 Fs5 Gs5".split(),
    )
)


def find(bank, pitch):
    root = min(bank, key=lambda k: abs(k - pitch))
    return bank[root], 2 ** ((pitch - root) / 12)


def finger(t, pitch, length, vol, pan=0.27, up=False):
    key, rate = find(G, pitch)
    hit(
        gtr,
        t,
        "guitar-" + key + "-" + ("3" if up else "2"),
        vol,
        length,
        rate * rand(0.998, 1.003),
        pan,
        lp=4450,
        hp=116,
        att=0.00065,
        rel=min(0.085, length * 0.4),
        decay=0.9,
        rms=0.64,
    )


def comp(b, voicing, life, vel=1, reverse=False, width=0.009, push=0.0):
    t = beat(b) + push
    for i, pitch in enumerate(voicing[::-1] if reverse else voicing):
        t += rand(0.64, 1.2) * width
        finger(
            t,
            pitch,
            life * rand(0.91, 1.04),
            0.087 * vel * rand(0.78, 1.05),
            rand(0.17, 0.46),
            reverse,
        )


def choke(b, rr, amt=0.08):
    hit(
        gtr,
        beat(b) + 0.006,
        f"electric-mute_strings{rr}",
        amt,
        0.106,
        rand(0.93, 1.10),
        0.34,
        lp=5500,
        hp=190,
        rel=0.042,
    )


def piano(t, chord, life, vel=1.0, roll=0.005):
    for i, pitch in enumerate(chord):
        s, r = find(P, pitch)
        hit(
            keys,
            t,
            "piano-" + s,
            0.09 * vel * rand(0.77, 1.07),
            life * rand(0.93, 1.05),
            r,
            -0.3 + 0.012 * (pitch - 61),
            hp=87,
            lp=3700,
            rel=min(0.32, life * 0.46),
            decay=0.58,
            rms=0.88,
        )
        t += roll * rand(0.51, 1.55)


def phrase(t, pitch, vol, length, slur=0, accent=0):
    s, r = find(G, pitch)
    hit(
        lead,
        t,
        "guitar-" + s + "-" + ("3" if accent else "2"),
        vol,
        length,
        r * 1.001,
        0.025,
        hp=159,
        lp=3800,
        att=0.002,
        rel=min(0.16, length * 0.37),
        decay=0.51,
        bend=slur,
        rms=0.81,
    )
    s, r = find(P, pitch + 12)
    hit(
        top,
        t + 0.010,
        "piano-" + s,
        vol * (0.43 if t < 1 or t > 13 else 0.26),
        length + 0.2,
        r,
        -0.21,
        hp=225,
        lp=4400,
        rel=0.21,
        decay=1.04,
        rms=0.6,
    )


def low(b, pitch, life, vel=1, slide=0):
    s, r = find(B, pitch)
    t = beat(b) + rand(0.006, 0.018)
    hit(
        bass,
        t,
        "bass-" + s + "-" + ("mf" if vel < 0.85 else "f"),
        0.33 * vel,
        life * quarter,
        r,
        0,
        hp=29,
        lp=1010 if vel > 0.88 else 728,
        att=0.003,
        rel=min(0.077, life * 0.22),
        decay=0.68,
        rms=0.87,
        bend=slide,
    )


# A pickup and a three-note answer, reprised as the petals settle.
piano(0.009, [53, 60, 64, 69], 1.07, 1.15, 0.014)
comp(-2.39, [57, 62, 67, 72], 0.6, 0.80, width=0.016)
phrase(0.022, 72, 0.131, 0.42, -0.025)
phrase(beat(-1.75) + 0.006, 74, 0.137, 0.22, 0, 1)
phrase(beat(-1.5) + 0.017, 69, 0.164, 0.64, -0.023)
low(-2.39, 29, 1.35, 0.96)
low(-0.75, 41, 0.26, 0.67)
low(-0.5, 29, 0.34, 0.67)
choke(-1, 2, 0.095)
choke(-0.25, 1, 0.07)

# Gm9 / C13 / Fmaj9 / Am7 D7(b9) / Gm9 C13 / F6/9
gm = [53, 58, 62, 69]
c13 = [52, 58, 62, 69]
f9 = [52, 57, 60, 67]
am = [55, 60, 64, 69]
d7 = [54, 60, 63, 69]
piano(beat(0) + 0.006, [50, 53, 58, 65, 69], 1.17, 0.87)
comp(0, gm, 0.221, 1.15)
choke(0.75, 1, 0.065)
comp(1.5, [58, 62, 65, 69], 0.136, 0.77, True)
comp(2.25, [58, 62, 65, 69], 0.37, 0.94)
piano(beat(2.25) + 0.026, [53, 58, 62, 69], 0.77, 0.72)
choke(2.75, 3)
comp(3.5, [58, 62, 65], 0.117, 0.81, True)
piano(beat(4) + 0.012, [52, 58, 62, 69], 1.67, 0.87)
comp(4, c13, 0.44, 1.0)
choke(4.75, 1)
comp(5.5, [58, 62, 64], 0.119, 0.34, True)
comp(6, [58, 62, 64, 69], 0.28, 0.86)
phrase(beat(6.5) - 0.01, 67, 0.137, 0.174, -0.067, 1)
phrase(beat(6.75), 69, 0.138, 0.185)
phrase(beat(7) + 0.012, 70, 0.129, 0.271, 0, 1)
phrase(beat(7.50) + 0.004, 64, 0.135, 0.228)
piano(beat(8), [53, 57, 60, 64, 67], 0.93, 1)
comp(8, f9, 0.36, 0.85)
for b, p, v, l in [(8.25, 65, 0.11, 0.16), (8.5, 69, 0.123, 0.25), (8.75, 72, 0.144, 0.51)]:
    phrase(beat(b) + 0.008, p, v, l)
choke(9, 2, 0.062)
# Leave room for the mouse, play the answer on the check mark.
phrase(7.478, 76, 0.129, 0.33, -0.018)
piano(7.509, [57, 60, 64, 69], 0.62, 0.82)
comp(10.5, [57, 60, 64], 0.135, 0.8, True)
phrase(beat(11.25), 72, 0.137, 0.128)
phrase(beat(11.5), 69, 0.123, 0.272, 0, 1)
piano(beat(12) + 0.009, [52, 55, 60, 64], 0.93, 1.0)
comp(12, am, 0.15, 1.1)
comp(12.5, [55, 60, 64], 0.182, 0.89, True)
choke(13.75, 3, 0.068)
comp(14, d7, 0.265, 0.94)
piano(beat(14), [50, 54, 60, 63, 69], 0.835, 0.80)
comp(15.5, [54, 60, 63], 0.15, 0.86, True)
choke(15.75, 1, 0.082)
comp(16, gm, 0.55, 1.0)
piano(beat(16) + 0.012, [50, 53, 58, 65, 69], 0.942, 1.0)
phrase(beat(16.5) + 0.008, 70, 0.131, 0.269, -0.06)
phrase(beat(17) + 0.016, 69, 0.141, 0.15)
phrase(beat(17.25), 65, 0.12, 0.25, 0, 1)
piano(beat(18), [52, 58, 62, 67, 69], 0.75, 0.94)
comp(18, c13, 0.4, 0.92)
phrase(beat(18) + 0.024, 64, 0.13, 0.47)
choke(19, 1, 0.099)
piano(beat(20) + 0.003, [53, 60, 64, 69], 1.79, 1.07, 0.012)
comp(20, [57, 62, 67, 72], 1.42, 1.03, width=0.016)
phrase(beat(20) + 0.014, 72, 0.127, 0.4, -0.034)
phrase(beat(20.75) + 0.009, 74, 0.132, 0.196, 0, 1)
phrase(beat(21) + 0.011, 69, 0.171, 1.2, -0.025)
piano(beat(21) + 0.01, [60, 65, 69, 79], 1.17, 0.63, 0.01)

for group in [
    [
        (0, 31, 0.87, 1.0),
        (0.75, 43, 0.16, 0.52),
        (1.5, 38, 0.46, 0.90),
        (2.25, 31, 0.56, 0.95),
        (3.25, 34, 0.23, 0.8),
        (3.5, 35, 0.29, 0.74),
    ],
    [
        (4, 36, 1.17, 1.0, -0.03),
        (5.5, 36, 0.19, 0.53),
        (5.75, 36, 0.23, 0.44),
        (6.5, 43, 0.44, 0.90),
        (7.25, 40, 0.51, 0.87),
    ],
    [
        (8, 29, 0.67, 0.99),
        (8.75, 41, 0.38, 0.81),
        (9.5, 36, 0.3, 0.74),
        (10.5, 41, 0.46, 0.91),
        (11.25, 36, 0.27, 0.72),
        (11.5, 32, 0.4, 0.84, 0.025),
    ],
    [
        (12, 33, 0.41, 1.0),
        (12.5, 45, 0.36, 0.8),
        (13.5, 40, 0.35, 0.84),
        (14, 38, 0.64, 0.93),
        (14.75, 33, 0.42, 0.86),
        (15.50, 30, 0.42, 0.94),
    ],
    [
        (16, 31, 1.03, 1.0),
        (17.25, 38, 0.23, 0.71),
        (17.5, 34, 0.35, 0.84),
        (18, 36, 0.64, 0.99),
        (18.75, 48, 0.24, 0.70),
        (19, 36, 0.24, 0.97),
        (20, 29, 2.78, 1.08, -0.018),
    ],
]:
    for note in group:
        low(*note)


def kick(b, vol=1.0, rr=1, tail=0.265):
    t = beat(b) + rand(-0.004, 0.003)
    level = 13 if vol > 0.94 else 11 if vol > 0.73 else 8
    r = 1.62 * rand(0.99, 1.01)
    hit(
        drums,
        t,
        f"kick-{level}-{rr}",
        vol * 0.51,
        tail,
        r,
        0,
        lp=6100,
        hp=29,
        rel=0.09,
        decay=2.9,
        rms=0.35,
    )
    hit(
        drums,
        t + 0.001,
        f"kroom-11-{rr}",
        vol * 0.092,
        tail + 0.12,
        r,
        0,
        hp=75,
        lp=5900,
        rel=0.1,
        decay=3.1,
        rms=0.45,
    )


def snare(b, volume=1.0, rr=1, vel=8, loosen=False):
    t = beat(b) + rand(0.014, 0.026)
    hit(
        drums,
        t,
        f"sn-{vel}-{rr}",
        volume * 0.37,
        0.27 if loosen else 0.182,
        rand(0.898, 0.94),
        -0.085,
        hp=102,
        lp=11400,
        rel=0.077,
        decay=2.2,
        rms=0.67,
    )
    if volume > 0.55:
        hit(
            drums,
            t - 0.003,
            f"rim-3-{3 - rr}",
            0.133 * volume,
            0.134,
            1.18,
            0.055,
            hp=174,
            lp=8600,
            rel=0.068,
        )
        hit(
            air,
            t + 0.009,
            f"clap-{rr}",
            0.10 * volume,
            0.193,
            1.07,
            rand(0.12, 0.34),
            hp=700,
            lp=10200,
            rel=0.068,
            start=0.035,
            rms=0.8,
        )


def hat(b, v=1.0, rr=1, mode="hat", dur=0.092):
    t = beat(b) + rand(-0.003, 0.009)
    lay = (4 if v > 0.86 else 2) if mode == "loose" else 4 if v > 0.9 else 3 if v > 0.64 else 2
    hit(
        air,
        t,
        f"{mode}-{lay}-{rr}",
        0.103 * v,
        dur,
        rand(0.86, 0.94),
        -0.33,
        hp=4200,
        lp=15100,
        rel=dur * 0.52,
        decay=7.7,
        rms=0.8,
    )


def wash(at, level, dur, reverse=False):
    hit(
        air,
        at,
        "ride-3-1",
        level,
        dur,
        0.82,
        -0.19,
        hp=2150,
        lp=11700,
        att=dur * 0.94 if reverse else 0.001,
        rel=0.021 if reverse else dur * 0.48,
        start=0.044 if reverse else 0,
        reverse=reverse,
        rms=0.87,
    )


def ghost(b, vel, rr=1):
    t = beat(b) + rand(-0.005, 0.006)
    hit(
        drums,
        t,
        f"sn-3-{rr}",
        vel * 0.19,
        0.133,
        rand(0.904, 1.02),
        -0.12,
        hp=122,
        lp=5900,
        rel=0.054,
        rms=0.63,
    )


# Fingertip lift into the first full measure.
kick(-2.39, 0.78, 2, 0.37)
wash(0.016, 0.095, 0.62)
hit(
    drums,
    beat(-1) + 0.009,
    "side-3-1",
    0.245,
    0.136,
    1.025,
    -0.07,
    hp=235,
    lp=8200,
    rel=0.057,
    rms=0.55,
)
ghost(-0.25, 0.49, 2)
wash(0.889, 0.075, 0.498, True)
for i, (b, v) in enumerate(
    [
        (0, 1.0),
        (0.75, 0.73),
        (1.5, 0.83),
        (2.25, 0.98),
        (3.25, 0.71),
        (4, 1.0),
        (5.5, 0.55),
        (5.75, 0.38),
        (6.50, 0.96),
        (7.75, 0.55),
        (8, 0.99),
        (8.75, 0.72),
        (10.5, 0.9),
        (11.5, 0.77),
        (12, 0.99),
        (12.5, 0.68),
        (13.5, 0.74),
        (14, 0.99),
        (14.75, 0.68),
        (15.5, 0.81),
        (16, 0.96),
        (17.5, 0.82),
        (18, 0.92),
        (19, 0.94),
        (20, 1.0),
    ]
):
    kick(b, v, i % 2 + 1, 0.183 if v < 0.78 else 0.26 if b < 20 else 0.48)
for i, b in enumerate([1, 3, 5, 7, 9, 11, 13, 15, 17, 19]):
    snare(
        b,
        [0.94, 0.96, 0.97, 1.0, 0.92, 0.91, 0.895, 0.96, 0.94, 0.94][i],
        i % 2 + 1,
        8 if b % 4 == 1 else 10,
        b in [3, 7, 15],
    )
for i, (b, v) in enumerate(
    [
        (1.75, 0.43),
        (2.75, 0.56),
        (3.75, 0.65),
        (4.75, 0.46),
        (6.25, 0.54),
        (7.5, 0.51),
        (8.5, 0.41),
        (11.75, 0.72),
        (13.75, 0.54),
        (14.5, 0.48),
        (15.75, 0.64),
        (17.25, 0.58),
        (18.75, 0.68),
    ]
):
    ghost(b, v, 1 + i % 2)
for i, b in enumerate(
    [
        0.0,
        0.5,
        0.75,
        1.0,
        1.5,
        2.0,
        2.5,
        3.0,
        3.5,
        3.75,
        4.0,
        4.5,
        5.0,
        5.25,
        5.5,
        6.0,
        6.5,
        6.75,
        7.0,
        7.5,
        8.0,
        8.5,
        9.0,
        9.5,
        10.5,
        10.75,
        11.0,
        11.5,
        12.0,
        12.5,
        13.0,
        13.5,
        14.0,
        14.5,
        15.0,
        15.5,
        15.75,
        16.0,
        16.5,
        16.75,
        17.0,
        17.5,
        18.0,
        18.5,
        19.0,
    ]
):
    v = (0.74 if b % 1 == 0 else 1.0 if b % 1 == 0.5 else 0.45) * rand(0.87, 1.04)
    wide = b in [3.5, 7.5, 11.5, 15.5, 18.5]
    hat(
        b,
        v,
        1 if i % 2 == 0 else 2,
        "loose" if wide else "hat",
        0.207 if wide else rand(0.064, 0.122),
    )
for i in range(-4, 76):
    if 38 < i < 42 or 52 <= i <= 53 or 59 < i < 61 or i in (6, 7, 20, 21, 31, 68):
        continue
    b = i / 4
    d = "Down" if i % 2 == 0 else "Up"
    t = beat(b) + rand(-0.005, 0.006) - (0.046 if i % 2 == 0 else 0.025)
    intensity = [0.72, 0.43, 1.0, 0.56][i % 4] * rand(0.81, 1.08)
    hit(
        air,
        t,
        f"sh-{d}{dice.choice([1, 2])}",
        0.061 * intensity,
        0.165,
        rand(0.96, 1.10),
        0.46,
        hp=4900,
        rel=0.073,
        rms=0.65,
    )
for i, (b, m, v) in enumerate(
    [(3.75, 1, 0.18), (11.25, 1, 0.153), (11.50, 2, 0.17), (15.75, 1, 0.14), (18.75, 2, 0.19)]
):
    hit(
        drums,
        beat(b) - 0.005,
        ("t1-4-" if m == 1 else "t2-5-") + str(i % 2 + 1),
        v,
        0.24,
        1.08,
        0.215 if m == 1 else -0.22,
        hp=52,
        lp=6800,
        rel=0.096,
        rms=0.68,
    )
wash(beat(4), 0.061, 0.47)
wash(beat(12), 0.089, 0.61)
wash(beat(20), 0.126, 1.32)


# The on-screen actions supply the small sounds between the beats.
def foley(seconds, *args, **kwargs):
    hit(fx, effect_time(seconds), *args, **kwargs)


def paper(t, which, gain, speed, trim, pan, pan2=None, dur=0.4, lp=13400):
    foley(
        t,
        "card-" + which,
        gain,
        dur,
        speed,
        pan,
        hp=146,
        lp=lp,
        rel=0.047,
        start=trim,
        endpan=pan2,
        rms=0.65,
    )


paper(1.392, "fan-1", 0.097, 1.46, 0.028, -0.12, 0.48, 0.51)
paper(1.664, "place-1", 0.102, 1.04, 0.115, 0.33)
paper(2.347, "slide-8", 0.19, 1.17, 0.071, 0.22, 0.62, 0.38)
paper(2.615, "place-2", 0.099, 1.26, 0.029, 0.32, dur=0.23)
paper(3.472, "shove-3", 0.135, 0.77, 0.111, 0.36, -0.48, 0.268, 8560)
for sec, r, v in [(4.617, 0.961, 0.308), (4.831, 1.206, 0.222), (5.55, 0.953, 0.191)]:
    foley(sec - 0.018, "t1-4-2", v, 0.194, r, -0.17, lp=410, hp=55, att=0.006, rel=0.10, rms=0.4)
for sec, i, p, spd in [(6.214, 2, 0.11, 1.12), (6.313, 1, 0.29, 1.27), (6.401, 4, 0.37, 1.44)]:
    foley(sec, f"electric-perc_{i}", 0.075, 0.094, spd, p, hp=290, lp=5300, rel=0.05, rms=0.6)
foley(7.313, "mouseclick1", 0.238, 0.099, 0.874, 0.27, hp=180, lp=12500, start=0.007, rms=0.78)
foley(7.391, "click2", 0.143, 0.085, 1.17, 0.32, hp=290, lp=9300, rms=0.54)
paper(8.518, "slide-2", 0.101, 1.1, 0.023, -0.12, -0.37, 0.143, 6300)
paper(8.605, "slide-3", 0.093, 1.14, 0.041, -0.21, -0.42, 0.151, 7100)
for t, ix, start, rate, gain, pan in [
    (9.102, 1, 0.032, 0.886, 0.17, -0.39),
    (9.16, 5, 0.021, 1.02, 0.218, -0.12),
    (10.092, 2, 0.033, 0.92, 0.166, -0.34),
    (10.149, 4, 0.008, 1.12, 0.211, -0.11),
]:
    foley(
        t,
        f"keypress-{ix:03}",
        gain,
        0.229,
        rate,
        pan,
        hp=142,
        lp=10900,
        start=start,
        rms=0.68,
        rel=0.052,
    )
foley(9.645, "click3", 0.086, 0.082, 0.78, -0.24, hp=228, lp=5700, start=0.02)
foley(10.933, "switch6", 0.128, 0.24, 0.853, 0.32, hp=164, lp=7100, start=0.098, rms=0.56)
foley(11.054, "switch1", 0.092, 0.144, 1.16, 0.28, hp=170, lp=8400, start=0.065)
paper(11.514, "slide-4", 0.071, 0.812, 0, 0.35, 0.07, 0.222, 3700)
paper(12.366, "slide-4", 0.083, 1.04, 0, 0.35, 0.07, 0.153, 3960)
# The logo folds into place with a quiet mechanical stop.
foley(13.556, "switch18", 0.112, 0.27, 0.88, -0.09, hp=151, lp=6800, start=0.12)
foley(13.642, "click1", 0.086, 0.18, 0.69, 0.17, hp=152, lp=3800, start=0.005)
# The lens passes the camera just ahead of the logo.
foley(
    12.783,
    "card-slide-7",
    0.076,
    0.311,
    0.834,
    0.38,
    hp=140,
    lp=2480,
    att=0.212,
    rel=0.021,
    start=0.084,
    reverse=True,
    endpan=-0.21,
    rms=0.5,
)
foley(12.960, "switch21", 0.087, 0.172, 0.76, 0.05, hp=106, lp=3800, start=0.130)
for k, v in dict(
    drums=drums, air=air, fx=fx, lead=lead, top=top, bass=bass, guitar=gtr, keys=keys
).items():
    wav("dry-" + k + ".wav", v)
    print(k, round(abs(v).max(), 3), round(20 * np.log10(np.mean(v**2) ** 0.5), 2))
