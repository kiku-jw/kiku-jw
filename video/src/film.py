import ctypes as ct
import glob
import os
import subprocess
import sys
import time
from math import cos, exp, pi, radians, sin
from pathlib import Path

import numpy as np
from PIL import Image

import paint as P
from paint import (
    begin,
    box,
    dot,
    finish,
    font,
    grad,
    icons,
    image,
    line,
    path,
    rect,
    rgb,
    txt,
)
from project import BEATS, BRAND, BY_ID, FPS, IDS, SCENES, SECONDS, cuts, locate

E = ct.CDLL("./build/engine.dylib")
ptr = ct.c_void_p
E.loadTexture.argtypes = [ct.c_int, ptr]
E.draw.argtypes = [ptr, ct.c_int, ptr, ptr]
W = int(os.getenv("W", 1200))
H = int(W * 0.45)
SS = int(os.getenv("SS", 1))
data = np.zeros((8 + 24 * 8, 4), np.float32)
output = np.empty((H, W, 4), "uint8")
files = sorted(glob.glob("build/tex/*.png"))
idx = {Path(fn).stem: i for i, fn in enumerate(files)}
idx["script"] = len(idx)
if E.init(W, H, len(idx)) != 0:
    raise RuntimeError("Metal initialization failed")
E.draw.restype = None
E.loadTexture.restype = None


def settex(k, ar):
    E.loadTexture(idx[k], ar.ctypes.data)


for fn in files:
    settex(Path(fn).stem, np.array(Image.open(fn)))


def smooth(a, b, v):
    q = max(0, min(1, (v - a) / (b - a)))
    return q * q * (3 - 2 * q)


def ease(a, b, v):
    q = max(0, min(1, (v - a) / (b - a)))
    return 1 - (1 - q) ** 4


def drive(a, b, v):
    q = max(0, min(1, (v - a) / (b - a)))
    return q**3


def bump(z):
    return exp(-z * z)


def vec(h):
    return np.array(rgb(h)) / 255


def rot(x=0, y=0, z=0):
    a, b, c = map(radians, [x, y, z])
    cx, sx = cos(a), sin(a)
    cy, sy = cos(b), sin(b)
    cz, sz = cos(c), sin(c)
    return np.array(
        [
            [cz * cy, cz * sy * sx - sz * cx, cz * sy * cx + sz * sx],
            [sz * cy, sz * sy * sx + cz * cx, sz * sy * cx - cz * sx],
            [-sy, cy * sx, cy * cx],
        ]
    )


def add(
    pos, dim, r, tex=None, R=None, col="e9e9ff", bev=5, metal=0.84, kind=0, curve=0.0, gloss=0.19, em=0
):
    global n
    if R is None:
        R = np.eye(3)
    offset = 8 + 8 * n
    n += 1
    o = data[offset : offset + 8]
    o[0, :3] = pos
    o[0, 3] = idx[tex] if tex else -1
    o[1, :3] = np.array(dim) / 2
    o[1, 3] = r
    o[2:5, :3] = R.T
    o[5, :3] = vec(col)
    o[5, 3] = min(bev, dim[2] * 0.49)
    o[6] = kind, metal, curve, gloss
    o[7, 0] = em


def local(center, R):
    def item(p, d, r, tex=None, T=None, **kw):
        add(center + R @ p, d, r, tex, R if T is None else R @ T, **kw)

    return item


def animate(t, x, y, sz, u, v=0, f="b", track=-0.010, lag=0.022, delay=0.05):
    ft = font(sz, f)
    widths = ft.getWidths(ft.textToGlyphs(t))
    a = 1 - smooth(0, 0.9, v)
    C.save()
    C.clipRect(box(x - 36, y - sz * 1.01, 1800, sz * 1.30))
    for i, ch in enumerate(t):
        prog = ease(delay + lag * i, 0.99 + delay + lag * i, u)
        dy = (1 - prog) * sz * 1.41 - v * sz * 1.35
        if dy < sz * 1.16:
            txt(ch, x, y + dy, sz, "ffffff", f, a=a)
        x += widths[i] + sz * track
    C.restore()


def label(k, u):
    left = k % 2 == 0
    x = 124 if left else 983
    scene = BY_ID[IDS[k]]
    lines = scene["title"].split("\n")
    two_lines = len(lines) == 2
    sub = scene["subtitle"]
    platform = scene["platform"]
    v = drive(4.10, 4.88, u)
    arr = ease(0.02, 0.96, u)
    y = 173 if two_lines else 253
    x = x + (1 if left else -1) * (-105 * (1 - arr) - 75 * v + 3 * (u - 2))
    C.save()
    C.translate(x + 47, y + 47 - 61 * (1 - arr))
    C.rotate((1 - arr) * -40 - 12 * v)
    sc = arr * (1 - v) * (1 + 0.065 * bump((u - 0.79) * 5))
    C.scale(sc, sc)
    image(icons[k], -47, -47, 94, 94, 21)
    rect(-47, -47, 94, 94, "ffffff", 21, 0.33, 1.6)
    C.restore()
    txt(platform, x + 121, y + 59, 36, "f6f7ff", "s", track=0.2, a=arr * (1 - v) * 0.85)
    size = scene["title_size"]
    if not two_lines:
        animate(lines[0], x - 6, 513, size, u, v)
    else:
        animate(lines[0], x - 4, 413, size, u, v)
        animate(lines[1], x - 5, 546, size, u - 0.1, v)
    z = ease(0.44, 1.34, u)
    y = (619 if two_lines else 600) + (45 * (1 - z) if z <= 0.998 else 0)
    txt(sub, x + 1, y, 48 if k != 4 else 46, "eff2ff", "r", 0, -0.77, a=z * (1 - v) * 0.91)


def brand(u):
    # first three and final four beats form a single seven-beat movement
    k = 1 - ease(-3.94, -2.03, u)
    sw = drive(1.65, 3.02, u)
    closed = 1 - ease(-3.9, -1.64, u)
    x = 575 + 385 * k + 285 * sw
    z = -60 + 1980 * sw + 1200 * k
    y = -4 + 65 * sw
    size = 353 + 9 * cos(u * 2.2)
    R = rot(
        3 * sin(u * 1.6) + 35 * k, -8 * sin(u * 1.3) - 34 * k, 3 * sin(u * 1.83) + 126 * sw - 113 * k
    )
    petals = local(np.array([x - 960, y, z]), R)
    for j in range(7):
        t = j * 360 / 7
        angle = rot(0, 0, t)
        radius = size * (0.342 + closed * 0.39 + sw * 0.29)
        phase = 25 * closed * sin(j * 3.13 + u) + 18 * sw
        petals(
            angle @ [0, -radius, 0],
            (size * 0.391, size * 0.391, 36),
            8,
            "petal",
            angle @ rot(phase, closed * 80 + sw * 43, 0),
            col="f7f9ff",
            bev=12,
            metal=0.94,
            kind=1,
            curve=0.37,
            gloss=0.26,
        )
    for j in [-1, 1]:
        petals(
            (j * 0.057 * size, 0, 3),
            (size * 0.037, size * 0.116, 19),
            6.5,
            col="ffffff",
            bev=5,
            metal=0.72,
        )
    if u > -3.65:
        x = 816
        animate(BRAND["title"], x - 8, 471, 237, u + 3.30, sw, track=-0.010, lag=0.044)
        v = ease(-3.05, -1.90, u) * (1 - smooth(1.83, 2.79, u))
        txt(BRAND["subtitle"], x + 2, 562 + (1 - v) * 37, 54, "eef1ff", "r", track=-0.5, a=v)


def say(u):
    p = 1 - ease(-0.13, 1.0, u)
    v = drive(4.14, 5.0, u)
    f = smooth(1.96, 2.87, u)
    pulse = bump((u - 3.04) * 4)
    center = np.array(
        [461 + 330 * p - 630 * v, 4 + 28 * sin(u * 1.6) + 320 * p - 170 * v, -100 + 42 * u + 1420 * v]
    )
    R = rot(
        -8 + 3 * sin(u * 1.4) + 49 * p, -13 + 3.2 * u + 46 * p - 60 * v, -8 + 1.6 * u - 74 * p - 42 * v
    )
    card = local(center, R)
    for j in [-1, 1]:
        fan = ease(0.19, 1.74, u - 0.13 * j)
        card(
            (j * (126 * fan + 17 * f), 20 + 26 * fan, -110 + j * 37),
            (429, 548, 23),
            34,
            "card" + str(1 if j < 0 else 2),
            rot(0, 0, j * (19 * fan + 1.4 * sin(u * 1.7))),
            col="ea773e" if j < 0 else "ffb74d",
            bev=7,
            metal=0.27,
        )
    card(
        (0, -22, 0),
        (438, 558, 24),
        34,
        "card0",
        rot(0, 0, 2.4 + 5 * (1 - f) - 2 * pulse),
        col="ffd6bc",
        bev=7,
        metal=0.22,
    )
    if f < 1:
        card(
            (f * 1140, -19 - 244 * f + 72 * sin(f * pi), 74 + 379 * f),
            (442, 562, 21),
            34,
            "card1",
            rot(4 * f, -59 * f, 3 + 49 * f),
            col="ff6733",
            bev=6,
            metal=0.18,
        )


def fit(u):
    p = 1 - ease(-0.08, 1.2, u)
    v = drive(4.23, 5, u)
    pulse = bump((u - 1.85) * 6) + 0.56 * bump((u - 2.31) * 7) + 0.7 * bump((u - 3.84) * 6)
    x = -465 + 200 * p + 550 * v
    y = -10 + 15 * sin(u * 1.7)
    z = 34 + 1570 * p + 1710 * v
    R = rot(
        7 * sin(u * 1.7) - 27 * p, 14 * cos(1.4 * u) + 120 * p - 58 * v, -12 + 7 * sin(u * 1.7) - 40 * p
    )
    a = 561 + 42 * pulse
    add(
        (x, y, z),
        (a, a, 123),
        50,
        "heart",
        R,
        col="50e4cd",
        bev=49,
        metal=0.60,
        kind=1,
        curve=0.72,
        gloss=0.23,
    )
    face = local(np.array([x, y, z]), R)
    for side in (-1, 1):
        face(
            (side * 0.104 * a, -0.039 * a, 61),
            (0.061 * a, 0.16 * a, 12),
            0.0305 * a,
            col="031621",
            bev=4,
            metal=0.17,
            gloss=0.02,
        )
    for i in range(2):
        j = 2 * i - 1
        fr = 1 - ease(0.32 + i * 0.31, 1.68 + i * 0.31, u)
        add(
            (
                x + j * (137 + fr * 620),
                y + j * (217 + 14 * sin(u * 1.9) + fr * 130),
                z + 159 + 43 * cos(u * 1.55 + i),
            ),
            (350, 100, 33),
            50,
            "pill" + str(i),
            rot(-7 * j, 8 * sin(2 * u) - 24 * fr, -7 + 5 * i + fr * 62),
            col="95fce6",
            bev=11,
            metal=0.77,
        )


def download(u):
    p = 1 - ease(-0.08, 1.21, u)
    v = drive(4.25, 5, u)
    center = np.array(
        [489 + 310 * p - 513 * v, 7 + 13 * sin(u * 1.7) - 640 * p, -73 - 920 * p + 1470 * v]
    )
    R = rot(-6 + 6 * cos(1.1 * u) + 51 * p, -22 + 3.9 * u - 38 * p, -5 + 1.3 * u + 21 * p)
    web = local(center, R)
    web((0, 0, -25), (793, 556, 44), 44, "browser", col="9caeca", bev=12)
    for i in [-1, 1, 0]:
        delay = 1 - ease(0.15 + 0.12 * (i + 1), 1.27 + 0.12 * (i + 1), u)
        lift = (smooth(1.44, 2.4, u) - smooth(2.61, 3.23, u)) if i == 0 else 0
        j = 1 if i != 0 else 0
        web(
            (i * 255, 32 + delay * 530 - 23 * lift, 32 + 67 * lift + j * 6),
            (231, 383, 21),
            19,
            "art" + str(i if i > 0 else -i * 2),
            rot(0, i * 7, -i * 2.2 - 6 * lift),
            col="deecff",
            bev=6,
            metal=0.65,
        )


def clip(u):
    p = 1 - ease(-0.04, 1.12, u)
    v = drive(4.18, 5, u)
    click = bump((u - 1.54) * 6) + bump((u - 3.65) * 6)
    center = np.array(
        [-445 - 140 * p + 590 * v, -70 + 18 * cos(1.8 * u) - 96 * v, 46 - 1080 * p + 1418 * v]
    )
    R = rot(-10 + 3 * sin(u * 1.51) + 61 * p, 14 - 4 * u + 90 * p - 31 * v, 8 - 2 * u + 45 * p + 70 * v)
    stack = local(center, R)
    for i in range(3):
        z = 1 - ease(0.03 + 0.075 * i, 0.99 + 0.075 * i, u)
        spread = 1 - ease(1.35, 2.31, u)
        lift = smooth(2.7, 3.63, u)
        stack(
            (
                (i - 1) * (49 + spread * 22) - z * 390,
                -144 + (i - 1) * (-51 * spread) + i * 138 - 522 * z + (i == 2) * lift * 6,
                65 * (i - 1) + (i == 2) * lift * 48,
            ),
            (596, 172, 35),
            34,
            "note" + str(i),
            rot(0, 0, (-6 + i * 3) + z * 52 + (i == 2) * lift * (-4)),
            col="c7b9ff",
            bev=11,
            metal=0.84,
        )
    for j in range(2):
        f = 1 - ease(0.53 + 0.14 * j, 1.39 + 0.14 * j, u)
        flip = smooth(2.06, 2.97, u) if j else 0
        stack(
            (-52 + 164 * j, 279 + 470 * f + click * 6, 210 - click * 43),
            (145, 145, 64),
            30,
            "cmd" if not j else ("C" if flip < 0.5 else "V"),
            rot(-14 - 49 * f + 360 * flip, 5, -10 + j * 13 - 37 * f),
            col="c3bde1",
            bev=17,
            metal=0.51,
        )


def prompt(u):
    begin(bg="090a10")
    P.C.scale(1024 / 720, 1024 / 355)
    rect(0, 0, 720, 355, grad(0, 0, 690, 355, "1c1e2e", "05060e", "141221"))
    yy = 197 - 72 * smooth(1.33, 2.16, u) - 72 * smooth(3.12, 3.96, u)
    for i, t in enumerate(BY_ID["kyuva"]["script"]):
        y = yy + 72 * i
        if 20 < y < 315:
            txt(
                t,
                93,
                y,
                54,
                "ffffff",
                "s",
                track=-1,
                a=(0.34 + 0.66 * bump((y - 197) / 42)) * smooth(312, 265, y) * smooth(21, 78, y),
            )
    path([(40, 159), (64, 178), (40, 196)], "a794ff")
    rect(43, 313, 634, 5, "515063", 2)
    rect(43, 313, 634 * (0.24 + 0.14 * u), 5, "a48dff", 2)
    settex("script", finish())


def kyuva(u):
    p = 1 - ease(-0.11, 1.27, u)
    v = drive(4.17, 5.0, u)
    center = np.array(
        [483 + 89 * p - 483 * v, 61 + 11 * cos(u * 1.96) + 226 * v, -57 + 1292 * p + 1990 * v]
    )
    R = rot(4 + 4 * sin(u * 1.53) + 27 * p, -15 + 3 * u + 54 * p - 13 * v, -6 + 1.39 * u - 45 * p)
    mac = local(center, R)
    mac((0, 143, -82), (839, 867, 59), 54, col="13131e", bev=13, metal=0.85)
    mac((0, 151, -48), (813, 847, 19), 45, "art2", col="171724", bev=7, metal=0.1)
    mac((0, -231, -20), (264, 98, 39), 36, col="04050b", bev=9, metal=0.12)
    size = 72 + 153 * p + 2 * cos(3 * u) + 238 * v
    mac((0, -229, 5), (size, size, 15), size / 2, "lens", col="252739", bev=6, metal=0.72)
    mac((72, -226, 6), (13, 13, 9), 6.5, col="51fc91", bev=4, em=1)
    mac(
        (0, 32 + 242 * v, 41),
        (715, 352, 43),
        38,
        "script",
        rot(-3, 0, 0),
        col="3a3755",
        bev=9,
        metal=0.94,
    )


def arrow(u):
    t = ease(1.06, 1.9, u)
    v = 1 - smooth(4.22, 4.82, u)
    if t * v <= 0.001:
        return
    press = bump((u - 2.64) * 9)
    check = smooth(2.60, 3.08, u)
    x, y = 1435 + 9 * cos(1.71 * u), 659 + 9 * sin(1.86 * u)
    C.save()
    C.translate(x, y)
    sc = (t + 0.10 * bump((u - 1.73) * 6) - 0.16 * press) * v
    C.scale(sc, sc)
    if 0 < check < 1:
        dot(0, 0, 91 + 78 * check, "e0fffc", 1 - check, 6)
    for i in range(6):
        dot(0, 8, 90 + 4 * i, "020524", 0.053)
    dot(0, 0, 92, grad(0, -90, 0, 90, "b0e3ff", "3856ca"))
    dot(0, 0, 87, grad(0, -86, 0, 85, "4584ff", "1247e1"))
    dot(0, 0, 87, grad(0, -86, 0, 85, "36d5c3", "009591"), check)
    C.save()
    C.scale(1 - 0.24 * check, 1 - 0.24 * check)
    a = 1 - check
    if a:
        line(0, -42 + 7 * press, 0, 15 + 7 * press, "ffffff", 12, a)
        path([(-25, -9 + 7 * press), (0, 17 + 7 * press), (25, -9 + 7 * press)], "ffffff", a, 12, False)
        path([(-39, 27), (-39, 40), (39, 40), (39, 27)], "ffffff", a, 11, False)
    if check:
        path([(-48, 1), (-14, 35), (48, -32)], "ffffff", check, 16, False)
    C.restore()
    C.restore()
    enter = 1 - ease(1.86, 2.62, u) + drive(3.02, 3.96, u)
    C.save()
    C.translate(x + 44 + 465 * enter, y + 11 + 300 * enter)
    C.rotate(-12 + 20 * enter)
    path([(0, 0), (3, 97), (29, 75), (49, 118), (72, 107), (52, 65), (85, 61)], "ffffff")
    path([(0, 0), (3, 97), (29, 75), (49, 118), (72, 107), (52, 65), (85, 61)], "0b1227", 1, 6)
    C.restore()


def waves(u):
    # A pulse travels from edge to edge underneath the heart.
    t = ease(0.1, 1.1, u) * (1 - drive(4.12, 4.87, u))
    if t <= 0:
        return
    for j in range(2):
        x = 66 + 735 * j
        C.save()
        C.translate(x, 440 + 8 * cos(u * 3))
        C.scale(t, t)
        for i in range(6):
            height = (9 + 80 * abs(sin(u * 4.6 + i * 0.7 + j * 1.5)) ** 3) * (
                0.3 + 0.7 * sin(i * 0.52 + 0.35)
            )
            rect(i * 21, -height / 2, 8, height, "83ffe4", 4, 0.82)
        C.restore()


pal = [BY_ID[name]["palette"] for name in IDS] + [BRAND["palette"]]


def frame(b):
    global n, C
    b = (b + 4) % BEATS - 4
    n = 0
    data.fill(0)
    k, u = locate(b)
    if k == 4:
        prompt(u)
    C = begin(W, H)
    C.scale(W / 1920, W / 1920)
    if k == 5:
        brand(u)
    else:
        [say, fit, download, clip, kyuva][k](u)
        if k == 2:
            arrow(u)
        if k == 1:
            waves(u)
        label(k, u)
    side = 1 if k % 2 == 0 else -1
    x = 0 if k == 5 else 501 * side
    speed = 0 if k == 5 else max((1 - ease(0.0, 0.62, u)), drive(4.40, 5, u))
    if k == 5:
        speed = max(drive(2.40, 3, u), 1 - ease(-4, -3.43, u))
    data[0] = W, H, b, n
    data[1] = x, 0, side, 0 if k == 5 else 1
    for i, col in enumerate(pal[k]):
        data[2 + i, :3] = vec(col)
    data[5] = 0.72 if k == 5 else 0.91, speed * 0.4, speed * 0.15, SS
    data[6, 1] = speed
    data[6, 2] = side
    data[6, 0] = float(os.getenv("GRAIN", ".010"))
    ov = finish()
    E.draw(data.ctypes.data, (8 + 8 * n) * 16, ov.ctypes.data, output.ctypes.data)
    return output


if __name__ == "__main__":
    start = time.time()
    if sys.argv[1] == "video":
        fps = int(sys.argv[2])
        name = sys.argv[3]
        proc = subprocess.Popen(
            [
                "ffmpeg",
                "-loglevel",
                "error",
                "-y",
                "-f",
                "rawvideo",
                "-pixel_format",
                "rgba",
                "-s",
                f"{W}x{H}",
                "-r",
                str(fps),
                "-i",
                "-",
                "-filter_threads",
                "2",
                "-vf",
                "scale=out_color_matrix=bt709,format=yuv420p",
                "-c:v",
                "h264_videotoolbox",
                "-b:v",
                str(int(W * W * 5.1)),
                "-profile:v",
                "high",
                "-g",
                "60",
                "-color_primaries",
                "bt709",
                "-color_trc",
                "bt709",
                "-colorspace",
                "bt709",
                name,
            ],
            stdin=subprocess.PIPE,
        )
        for i in range(fps * SECONDS):
            proc.stdin.write(frame(i / fps * BEATS / SECONDS).data)
            if i % (fps // 2) == 0:
                print(i, time.time() - start, flush=True)
        proc.stdin.close()
        if proc.wait() != 0:
            raise RuntimeError("ffmpeg could not encode the movie")
    else:
        # One representative frame per shot. Use the revealed question, after the swipe.
        previews = []
        for i, (_, first, last) in enumerate(cuts()[:-1]):
            scene = SCENES[i - 1]["id"] if i else "opening"
            fraction = {"say-more": 0.70, "clipstash": 0.73, "downloader": 0.63}.get(scene, 0.52)
            beat = (first + (last - first) * fraction) * BEATS / (FPS * SECONDS)
            previews.append(Image.fromarray(frame(beat)).convert("RGB"))
        sheet = Image.new("RGB", (2 * W, 3 * H))
        for index, img in enumerate(previews):
            sheet.paste(img, ((index % 2) * W, (index // 2) * H))
        sheet.save("build/preview.jpg", quality=95)
