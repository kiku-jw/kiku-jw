import random
from functools import lru_cache
from math import cos, sin

import cv2
import numpy as np
import skia as s
from PIL import Image

from project import BY_ID, IDS

cv2.setNumThreads(2)


def face(name, w):
    t = s.Typeface.MakeFromFile("fonts/" + name + ".ttf")
    v = s.FontArguments.VariationPosition
    c = v.Coordinates([v.Coordinate(int.from_bytes(b"wght", "big"), w)])
    if name == "inter":
        c.append(v.Coordinate(int.from_bytes(b"opsz", "big"), 24))
    pos = v(c)
    return t.makeClone(s.FontArguments().setVariationDesignPosition(pos))


faces = {
    "b": face("tight", 710),
    "m": face("tight", 620),
    "r": face("inter", 490),
    "s": face("inter", 610),
    "x": face("inter", 730),
    "mono": s.Typeface.MakeFromFile("/System/Library/Fonts/Menlo.ttc"),
}


def rgb(h):
    return tuple(int(h[i : i + 2], 16) for i in (0, 2, 4))


def color(h, a=1):
    if isinstance(h, str):
        return s.Color(*rgb(h), max(0, min(255, round(255 * a))))
    return s.ColorWHITE


def pen(c, a=1, stroke=0):
    p = s.Paint(AntiAlias=True, Color=color(c, a))
    if not isinstance(c, str):
        p.setShader(c)
        p.setAlphaf(max(0, min(1, a)))
    if stroke:
        p.setStyle(s.Paint.kStroke_Style)
        p.setStrokeWidth(stroke)
        p.setStrokeCap(s.Paint.kRound_Cap)
        p.setStrokeJoin(s.Paint.kRound_Join)
    return p


def box(x, y, w, h):
    return s.Rect.MakeXYWH(x, y, w, h)


def rect(x, y, w, h, c, rad=0, a=1, st=0):
    C.drawRoundRect(box(x, y, w, h), rad, rad, pen(c, a, st))


def dot(x, y, r, c, a=1, st=0):
    C.drawCircle(x, y, r, pen(c, a, st))


def line(x, y, u, v, c, st=2, a=1):
    C.drawLine(x, y, u, v, pen(c, a, st))


def grad(x, y, u, v, *cs):
    return s.GradientShader.MakeLinear([(x, y), (u, v)], [color(i) for i in cs])


def radial(x, y, r, *cs):
    return s.GradientShader.MakeRadial((x, y), r, [color(i) for i in cs])


def path(pts, c, a=1, st=0, closed=True):
    p = s.Path()
    p.moveTo(*pts[0])
    for v in pts[1:]:
        p.lineTo(*v)
    if closed:
        p.close()
    C.drawPath(p, pen(c, a, st))


def arc(x, y, r, start, deg, c, st=3, a=1):
    C.drawArc(box(x - r, y - r, r * 2, r * 2), start, deg, False, pen(c, a, st))


@lru_cache(None)
def font(sz, f="b"):
    ft = s.Font(faces[f], sz)
    ft.setSubpixel(True)
    ft.setHinting(s.FontHinting.kNone)
    ft.setEdging(s.Font.Edging.kAntiAlias)
    return ft


def measure(t, sz, f="b", track=0):
    ft = font(sz, f)
    return sum(ft.getWidths(ft.textToGlyphs(t))) + track * (len(t) - 1)


def txt(t, x, y, sz, c="ffffff", f="b", align=0, track=0, a=1):
    ft = font(sz, f)
    x -= measure(t, sz, f, track) * align
    p = pen(c, a)
    if not track:
        C.drawString(t, x, y, ft, p)
    else:
        for z, w in zip(t, ft.getWidths(ft.textToGlyphs(t))):
            C.drawString(z, x, y, ft, p)
            x += w + track


def begin(w=1024, h=1024, bg=None):
    global S, C
    S = s.Surface(w, h)
    C = S.getCanvas()
    C.clear(s.ColorTRANSPARENT if not bg else color(bg))
    return C


def finish():
    return S.makeImageSnapshot().toarray(
        colorType=s.ColorType.kRGBA_8888_ColorType, alphaType=s.AlphaType.kUnpremul_AlphaType
    )


def image(a, x, y, w, h, r=0, alpha=1):
    C.save()
    if r:
        C.clipRRect(s.RRect.MakeRectXY(box(x, y, w, h), r, r), doAntiAlias=True)
    C.drawImageRect(a, box(x, y, w, h), s.SamplingOptions(s.FilterMode.kLinear), pen("ffffff", alpha))
    C.restore()


def openimg(f, pad=0):
    a = Image.open(f).convert("RGBA")
    if pad:
        a = a.crop((pad, pad, a.width - pad, a.height - pad))
    return s.Image.fromarray(np.array(a), colorType=s.ColorType.kRGBA_8888_ColorType)


icons = [openimg("art/" + name + ".png", pad) for name, pad in zip(IDS, [0, 0, 4, 99, 1])]
flower = openimg("art/kikuai.png", 242)


def sdf(ar):
    mask = np.uint8(ar > 127)
    df = cv2.distanceTransform(1 - mask, cv2.DIST_L2, cv2.DIST_MASK_PRECISE) - cv2.distanceTransform(
        mask, cv2.DIST_L2, cv2.DIST_MASK_PRECISE
    )
    return np.repeat(
        np.clip(127.5 + df * (255 / 471.04), 0, 255).astype("uint8")[:, :, None], 4, axis=2
    )


def mark():
    a = np.asarray(Image.open("art/kikuai.png"))[:, :, 3]
    k, b, stats, cent = cv2.connectedComponentsWithStats(np.uint8(a > 127))
    i = 1 + np.argmin(cent[1:, 1])
    x, y, w, h, _ = stats[i]
    u = Image.fromarray(a[y : y + h, x : x + w])
    m = Image.new("L", (1024, 1024))
    u = u.resize((int(904 * w / h), 904), 3)
    m.paste(u, ((1024 - u.width) // 2, 60))
    return sdf(np.array(m))


def heart():
    a = Image.open("art/fitkiku.png").convert("L")
    a = a.crop((90, 90, 422, 422)).resize((1024, 1024), 3)
    v = np.array(a)
    v[332:600, 350:681] = 255
    return sdf(v)


def sunburst(x, y, r, c, n=12):
    C.save()
    C.translate(x, y)
    for i in range(n):
        C.rotate(360 / n)
        rect(-r * 0.12, -r, r * 0.24, r, c, r * 0.1)
    C.restore()


def card(i):
    b = ["fff7e9", "ff542a", "ffc857", "311b24"][i]
    ink = ["1b121a", "fff7e9", "22161d", "fff2dc"][i]
    accent = ["ff4c24", "ffc857", "ff6022", "ff6635"][i]
    begin(bg=b)
    C.scale(1024 / 500, 1024 / 636)
    rect(15, 15, 470, 606, ink, 27, 0.24, 1.3)
    txt(BY_ID["say-more"]["card_heading"], 40, 68, 24, ink, "x", track=-0.65)
    txt(["01", "02", "03", "04"][i], 457, 68, 23, ink, "mono", 1)
    line(40, 92, 460, 92, ink, 1.8, 0.64)
    if i == 0:
        for j, t in enumerate(BY_ID["say-more"]["question"]):
            txt(t, 37, 183 + j * 66, 70, ink, "b", track=-0.7)
        C.save()
        C.translate(366, 491)
        C.rotate(-12)
        sunburst(0, 0, 92, accent, 14)
        dot(0, 0, 64, accent)
        rect(-24, -31, 10, 27, ink, 6)
        rect(9, -31, 10, 27, ink, 6)
        arc(0, 2, 36, 13, 154, ink, 6)
        C.restore()
        for k in range(2):
            line(44 + k * 11, 546, 44 + k * 11, 571, ink, 5)
        line(44, 559, 100, 559, ink, 4)
        path([(89, 548), (100, 559), (89, 570)], ink, 1, 4, False)
    else:
        C.save()
        C.translate(250, 322)
        C.rotate(i * 15 - 32)
        if i == 1:
            for z in range(5):
                dot(0, 0, 181 - z * 19, ink, 0.4, 1.5)
            txt("?", 0, 95, 290, ink, "b", 0.5)
        if i == 2:
            sunburst(0, 0, 198, ink, 11)
        if i == 3:
            for k in range(5):
                rect(-129, -129, 258, 258, accent, 48, 0.9, 10)
                C.rotate(18)
        C.restore()
    return finish()


def art(i, vertical=False):
    begin()
    random.seed(122)
    if i == 0:
        rect(0, 0, 1024, 1024, grad(0, 0, 0, 900, "4926ac", "fc4d69", "ffae59", "ffdb8a"))
        C.save()
        C.translate(629, 403)
        C.scale(1.44 if vertical else 0.96, 0.865 if vertical else 1.13)
        C.translate(-629, -403)
        dot(629, 403, 177, grad(0, 178, 0, 620, "ffffce", "ffbf42"))
        C.restore()
        for j, c in enumerate(["fb6351", "ce3855", "8c225d", "4c195a", "1d1246"]):
            pts = []
            for x in range(-2, 1030, 2):
                y = (
                    526
                    + j * 85
                    + 90 * sin(0.005 * x + j * 2)
                    + 34 * cos(0.011 * x + j)
                    + 6 * sin(x / 22)
                    + 4 * sin(x / 8)
                    + random.random() * 2
                )
                pts.append((x, y))
            path(pts + [(1030, 1025), (-2, 1025)], c)
        for x, y in [(201, 219), (300, 260), (248, 300)]:
            path([(x - 25, y - 9), (x, y + 5), (x + 21, y - 18)], "270e4f", 1, 6, False)
    elif i == 1:
        rect(0, 0, 1024, 1024, grad(0, 0, 1000, 980, "03416c", "00cec9", "eaffa3"))
        for j in range(45):
            C.save()
            C.translate(465 + 260 * cos(j * 0.098), 540 - 7 * j)
            C.rotate(j * 4 + 32)
            rect(
                -416,
                -199,
                832,
                398,
                grad(-350, -180, 380, 180, "11205c", "00c5bb", "dbff94"),
                198,
                1,
                22,
            )
            C.restore()
    else:
        rect(0, 0, 1024, 1024, grad(0, 0, 0, 1024, "efcaff", "6a35ef"))
        for j in range(38):
            C.save()
            C.translate(500, 500)
            C.rotate(j * 5)
            rect(
                -437 + j * 8,
                -437 + j * 8,
                874 - j * 16,
                874 - j * 16,
                grad(-360, 300, 300, -250, "281072", "b385ff", "ffe4fe"),
                110,
            )
            C.restore()
    return finish()


def browser():
    begin()
    C.scale(1024 / 820, 1024 / 574)
    rect(0, 0, 820, 574, grad(0, 0, 550, 570, "e6f0ff", "b5ceff", "e7f4ff"))
    for i, v in enumerate(["ff605c", "ffbe43", "3ace79"]):
        dot(39 + i * 24, 38, 8.5, v)
    rect(182, 16, 460, 43, "ffffff", 21, 0.82)
    txt(BY_ID["downloader"]["gallery"], 412, 46, 23, "18203d", "s", 0.5)
    for i in range(3):
        dot(756 + i * 12, 38, 3, "152550")
    line(0, 76, 820, 76, "8292c7", 1)
    return finish()


def note(i):
    thumb = art(0) if i == 2 else None
    begin()
    C.scale(1024 / 590, 1024 / 170)
    rect(
        0,
        0,
        590,
        170,
        grad(0, 0, 590, 170, *[("eee6ff", "9a84ef"), ("edf2ff", "b0c9ff"), ("fcfaff", "ebdfff")][i]),
    )
    if i == 0:
        txt("</>", 38, 103, 48, "38217a", "mono")
        txt(BY_ID["clipstash"]["items"][0], 180, 105, 55, "201636", "m", track=-1)
    elif i == 1:
        dot(81, 85, 47, "6742de")
        image(flower, 52, 56, 58, 58)
        txt(BY_ID["clipstash"]["items"][1], 164, 105, 57, "171432", "m", track=-1)
    else:
        image(
            s.Image.fromarray(thumb, colorType=s.ColorType.kRGBA_8888_ColorType), 24, 23, 147, 124, 15
        )
        txt(BY_ID["clipstash"]["items"][2], 201, 102, 49, "201533", "m", track=-1.3)
        for j in range(3):
            dot(532, 70 + j * 15, 4, "695e84")
    return finish()


def key(v):
    begin(bg="e1defe")
    rect(0, 0, 1024, 1024, radial(565, 430, 685, "faf9ff", "eaeaff", "c9c7e6", "fcfcff"), 164)
    if v == "cmd":
        for i in range(4):
            arc(306, 306, 103, 90, 270, "251e40", 54)
            line(306, 409, 718, 409, "251e40", 54)
            C.translate(1024, 0)
            C.rotate(90)
    else:
        txt(v, 512, 735, 640, "271e40", "s", 0.5)
    return finish()


def pill(index):
    begin()
    C.scale(1024 / 355, 1024 / 102)
    rect(0, 0, 355, 102, grad(0, 0, 355, 80, "f7ffff", "c9ffee"))
    dot(54, 51, 37, "092634")
    if not index:
        for i in range(4):
            rect(33 + i * 12, 60 - i * 8, 7, 10 + i * 8, "51ffc3", 3.5)
    else:
        dot(53, 51, 22, "51ffc3")
        dot(63, 42, 20, "092634")
    txt(BY_ID["fitkiku"]["metrics"][index][0], 104, 66, 41, "0a2230", "b", track=-1.1)
    txt(BY_ID["fitkiku"]["metrics"][index][1], index * 35 + 235, 65, 29, "224951", "r", track=-0.5)
    return finish()


def lens():
    begin(bg="050813")
    for r, c in [
        (509, "abadc1"),
        (502, "2e3243"),
        (489, "080912"),
        (463, "626370"),
        (459, "04050a"),
        (408, "181c2e"),
        (401, "040513"),
        (368, "353657"),
        (364, "11152a"),
    ]:
        dot(512, 512, r, grad(152, 35, 724, 941, c, "060610", c))
    dot(512, 512, 361, radial(564, 464, 402, "050512", "0b0b22", "20215b", "455aca", "110e31"))
    for i in range(8):
        arc(512, 512, 416 + i * 5, 0, 360, "5e6386", 1, 0.6)
    dot(512, 512, 244, radial(426, 601, 341, "000006", "050518", "121a46", "7b4cfb"))
    dot(512, 512, 132, "020414")
    dot(393, 344, 58, "b2edff", 0.43)
    dot(424, 353, 39, "e8edff", 0.47)
    dot(629, 679, 46, "6f4fff", 0.64)
    arc(512, 512, 321, 17, 56, "81eaff", 13, 0.45)
    arc(512, 512, 339, 209, 33, "caeaff", 10, 0.86)
    return finish()


def save():
    for name, func in (
        [("petal", mark), ("heart", heart), ("browser", browser), ("lens", lens)]
        + [(f"card{i}", lambda i=i: card(i)) for i in range(4)]
        + [(f"art{i}", lambda i=i: art(i, True)) for i in range(3)]
        + [(f"note{i}", lambda i=i: note(i)) for i in range(3)]
        + [(v, lambda v=v: key(v)) for v in ["cmd", "C", "V"]]
        + [(f"pill{i}", lambda i=i: pill(i)) for i in range(2)]
    ):
        Image.fromarray(func()).save("build/tex/" + name + ".png")


if __name__ == "__main__":
    save()
