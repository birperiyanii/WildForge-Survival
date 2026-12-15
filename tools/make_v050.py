"""v0.5.0 pixel art üreticisi: tarla ve ürün evreleri, çiftlik hayvanları, kazı alanı, mutfak istasyonları,
sergiler, dekor, kamp, sal/tekne, meteor, katmanlı karakter parçaları ve bütün yeni eşya ikonları.
Çalıştırma: python tools/make_v050.py [önizleme.png]   (make_sprites.py ve make_v040.py'den sonra)

Bütün görseller özgündür ve bu dosyadaki kodla üretilir (lisans sorunu yoktur). Stil: 0.0.6 Beta kimliği —
üç çeyrek üstten bakış, sol üstten ışık, seçici ana hat, 5–6 tonluk rampalar."""

import os
import sys
import zlib

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pixelart import (Canvas, ramp, hexc, LEAF, BARK, STONE, WOOD, BERRY, FIRE, CLOTH, GOLD, WHITE,  # noqa
                      GRASS_BLADE, BLUE, SHIRT)
from make_v040 import quad, bird  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "sprites")
OUT_IMG = {}
K = hexc("15151c")
SOIL = ramp("1e120a", "2e1c10", "432a18", "5a3a22", "74502e", "8e6a42")
WET = ramp("120a06", "1c1008", "2a1a0e", "3a2616", "4a3420")
PLANK = ramp("3a2010", "5a3418", "7e4e26", "a06a36", "c08a4e", "dcae74")
GLASS = ramp("2a4a5a", "4a7a8a", "7ab0c0", "b0dce8", "e8fcff")
GREY = ramp("2c2c2c", "4a4a4a", "6c6c6c", "929292", "b8b8b8", "dedede")


def save(name, c):
    OUT_IMG[name] = c.img if isinstance(c, Canvas) else c


def seed(name):
    return zlib.crc32(name.encode()) & 0xFFFF


def hue(base_hex, n=5, dark=0.25):
    """Tek renkten 5 tonluk rampa."""
    r, g, b = hexc(base_hex)[:3]
    out = []
    for i in range(n):
        k = dark + (1.35 - dark) * i / (n - 1)
        out.append("%02x%02x%02x" % tuple(max(0, min(255, int(v * k + (40 * (k - 1) if k > 1 else 0))))
                                         for v in (r, g, b)))
    return ramp(*out)


# ===================================================================================== tarla ve ürünler
def farmland(wet):
    c = Canvas(16, 16, 501 + wet)
    R = WET if wet else SOIL
    c.rect(0, 0, 15, 15, R[2])
    for y in (2, 6, 10, 14):
        c.hline(0, 15, y, R[3])
        c.hline(0, 15, y + 1, R[1])
    c.speckle(0, 0, 15, 15, [R[4], R[0]], 14)
    return c


# ürün: (biçim, yaprak rengi, ürün rengi)
CROP_LOOK = {
    "wheat": ("grain", "6a9a3a", "e8c860"), "corn": ("stalk", "4a8a34", "f0d040"),
    "potato": ("root", "4a8a3a", "b08a58"), "carrot": ("root", "3a9a3a", "f08a28"),
    "onion": ("root", "6aaa5a", "e8d0a0"), "tomato": ("bush", "3a7a2a", "e03a2a"),
    "pumpkin": ("vine", "3a7a2a", "f08a1c"), "beans": ("stalk", "4a9a3a", "7aa83a"),
    "rice": ("grain", "5a9a4a", "e8e0b0"), "strawberry": ("bush", "3a8a3a", "e82a3a"),
    "blueberry": ("bush", "2a6a3a", "4a5ab8"), "grape": ("stalk", "3a7a2a", "7a3a9a"),
    "watermelon": ("vine", "2a7a2a", "3a8a2a"), "melon": ("vine", "4a8a2a", "d8c050"),
    "cotton": ("bush", "4a7a3a", "f4f4ee"), "herb": ("bush", "3a8a5a", "8ad878"),
    "glowcap": ("mush", "1a7a8a", "6ae8f0"), "ember_pepper": ("bush", "4a5a2a", "ff4a10"),
}


def crop(kind, stage):
    form, leaf_h, fruit_h = CROP_LOOK[kind]
    L = hue(leaf_h)
    F = hue(fruit_h)
    h = 20
    c = Canvas(16, h, seed(kind) + stage)
    base = h - 2
    if stage == 0:                                   # filiz
        for x in (4, 11):
            c.vline(x, base - 2, base, L[2]); c.put(x - 1, base - 3, L[3]); c.put(x + 1, base - 2, L[4])
        c.outline(0.6)
        return c
    hgt = {1: 5, 2: 9, 3: 11}[stage]
    if form == "grain":
        for x in range(2, 15, 2):
            top = base - hgt + (x % 3)
            c.vline(x, top, base, L[2] if stage < 3 else F[1])
            if stage >= 2:
                c.rect(x, top - 2, x, top, F[3] if stage == 3 else L[4])
    elif form == "stalk":
        for x in (4, 11):
            c.vline(x, base - hgt - 2, base, L[1]); c.vline(x + 1, base - hgt - 2, base, L[2])
            for y in range(base - hgt, base, 3):
                c.put(x - 1, y, L[3]); c.put(x + 2, y + 1, L[3])
            if stage == 3:
                c.blob(x + (2 if kind != "grape" else 0), base - hgt + 3, 1.6, 2.6, F, light=0.7, noise=0)
    elif form == "root":
        for x in (3, 8, 13):
            for dx in (-1, 0, 1):
                c.line(x, base, x + dx * 2, base - hgt + abs(dx), L[2 + dx % 2])
            if stage == 3:
                c.blob(x, base - 0.5, 2, 1.4, F, light=0.7, noise=0)
    elif form in ("bush", "mush"):
        if form == "mush":
            for x in (4, 11):
                c.vline(x, base - hgt // 2, base, CLOTH[2])
                c.blob(x, base - hgt // 2 - 1, 3 + stage * 0.4, 2, L if stage < 3 else F, light=0.7, noise=0.02)
        else:
            c.blob(8, base - hgt / 2, 6, hgt / 2, L, light=0.55)
            if stage == 3:
                for x, y in ((5, base - 4), (10, base - 6), (7, base - 8), (11, base - 3), (4, base - 7)):
                    c.blob(x, y, 1.3, 1.3, F, light=0.75, noise=0)
            elif stage == 2:
                for x, y in ((6, base - 5), (10, base - 3)):
                    c.put(x, y, hexc("f0f0e0"))
    elif form == "vine":
        c.line(2, base - 1, 14, base - 2, L[2]); c.line(2, base - 2, 14, base - 3, L[3])
        for x in range(3, 15, 3):
            c.blob(x, base - 3, 1.8, 1.4, L, light=0.6, noise=0)
        if stage >= 2:
            r = 2.2 if stage == 2 else 4
            c.blob(8, base - 3, r, r * 0.8, F if stage == 3 else L, light=0.65, noise=0.03)
            if kind == "watermelon" and stage == 3:
                for x in (6, 8, 10):
                    c.vline(x, base - 5, base - 1, F[4])
    c.outline(0.55)
    return c


# ===================================================================================== çiftlik hayvanları
COW = ramp("2a2420", "4a403a", "8a8078", "c8c0b8", "eae4dc", "fffaf4")
SHEEP = ramp("7a746a", "a8a094", "cec6b8", "e6e0d4", "f6f2ea", "ffffff")
SHEEP_B = ramp("141414", "222224", "323236", "46464c", "5e5e66")
HEN = ramp("8a6a40", "b89060", "dcc090", "f0e0c0", "fff8ea")


def cow(f):
    c = Canvas(28, 24, 551)
    quad(c, COW, (12, 12, 8, 4.4), (23, 8, 3.2), (6, 9, 15, 18), 7, f,
         tail=lambda c: c.line(4, 10, 2, 17, COW[1]),
         ears=lambda c: (c.put(21, 4, COW[2]), c.put(25, 4, COW[2]), c.put(22, 3, CLOTH[2]), c.put(24, 3, CLOTH[2])),
         extra=lambda c: (c.blob(10, 11, 2.6, 2, ramp("1c1814", "2e2620", "40362e"), light=0.5, noise=0),
                          c.blob(16, 13, 2, 1.6, ramp("1c1814", "2e2620", "40362e"), light=0.5, noise=0),
                          c.blob(24, 10, 1.8, 1.3, ramp("a86060", "d08888", "eab0aa"), light=0.7, noise=0),
                          c.put(22, 7, K), c.blob(11, 16, 1.6, 1, ramp("c87a7a", "e8a0a0"), light=0.7, noise=0)),
         leg_r=COW)
    return c


def sheep(f, R=SHEEP):
    c = Canvas(22, 18, 552)
    quad(c, R, (10, 9, 7, 4.6), (18, 8, 2.6), (6, 8, 12, 14), 5, f,
         extra=lambda c: ([c.put(5 + (i * 3) % 11, 6 + (i * 5) % 6, R[4]) for i in range(8)],
                          c.blob(18.5, 8.5, 2.2, 2.2, ramp("2a2420", "3e3630", "5a4e46", "7a6c62"), light=0.6, noise=0),
                          c.put(19, 8, hexc("eeeeee")), c.put(16, 7, R[1])),
         leg_r=ramp("1c1814", "2e2620", "40362e", "5a4e46"))
    return c


def chicken(f):
    c = Canvas(12, 12, 553)
    c.shadow(6, 11, 4, 1)
    for i, lx in enumerate((5, 7)):
        off = 1 if (i ^ f) else 0
        c.vline(lx + off, 8, 10, hexc("e8a020"))
    c.blob(6, 6.5, 4.2, 3.2, HEN, light=0.6)
    c.blob(8.5, 3.5, 2, 2, HEN, light=0.7, noise=0)
    c.put(8, 1, BERRY[2]); c.put(9, 1, BERRY[3]); c.put(9, 5, BERRY[2])
    c.put(10, 4, hexc("e8a020")); c.put(11, 4, hexc("c07010"))
    c.put(9, 3, K)
    c.line(2, 5, 1, 3, HEN[1]); c.put(2, 3, HEN[2])
    c.outline(0.55)
    return c


# ===================================================================================== yapılar
def dig_site(level):
    c = Canvas(20, 14, 560 + level)
    c.blob(10, 8, 9, 5, SOIL, light=0.5, noise=0.1)
    c.blob(10, 8.5, 6, 3, ramp("5a4a3a", "746050", "908070", "a89a8a"), light=0.45 - level * 0.1)
    for x, y in ((4, 6), (15, 9), (7, 11)):
        c.blob(x, y, 1.3, 1, STONE, light=0.6, noise=0)
    if level == 0:
        c.vline(17, 0, 7, PLANK[3]); c.rect(15, 1, 19, 3, BERRY[2])        # kazı işareti bayrağı
    c.put(9, 7, GOLD[3]); c.put(12, 9, hexc("d8d0c0"))
    c.outline(0.55)
    return c


def meteor():
    c = Canvas(18, 16, 565)
    c.shadow(9, 14, 8, 1.6)
    c.blob(9, 9, 7.5, 5.8, ramp("1a1418", "2a2028", "3e3040", "5a4a5e", "7e6e86"), light=0.5, noise=0.15)
    for x, y in ((6, 7), (11, 10), (9, 5), (13, 7)):
        c.put(x, y, hexc("8af0ff")); c.put(x + 1, y, hexc("3ab0d0"))
    c.put(5, 11, FIRE[3]); c.put(12, 12, FIRE[2])
    c.outline(0.5)
    return c


def station(kind):
    c = Canvas(18, 18, seed(kind))
    c.shadow(9, 16, 8, 1.5)
    if kind == "cooking_pot":
        for i, x in enumerate((3, 9, 14)):
            c.blob(x, 14, 2.4, 1.8, STONE, light=0.55)
        c.rect(5, 12, 13, 13, FIRE[2]); c.put(8, 11, FIRE[4]); c.put(10, 12, FIRE[3])
        c.blob(9, 8, 5.2, 4, GREY, light=0.5)
        c.hline(4, 14, 5, GREY[4]); c.rect(5, 5, 13, 6, ramp("6a3a20", "8a5030", "b07040")[1])
        c.put(7, 2, CLOTH[2]); c.put(10, 1, CLOTH[1])
    elif kind == "stove":
        c.box(2, 3, 15, 16, ramp("2a2a30", "3e3e48", "56566a", "72728a", "9a9ab0"), top=0.7, front=0.4, top_h=4)
        c.rect(5, 10, 12, 14, K); c.rect(6, 11, 11, 13, FIRE[2]); c.put(8, 12, FIRE[4])
        c.blob(6, 5, 2, 1, GREY, light=0.3, noise=0); c.blob(12, 5, 2, 1, GREY, light=0.3, noise=0)
        c.vline(14, 0, 3, GREY[2])
    elif kind == "oven":
        c.blob(9, 10, 7.5, 6.5, ramp("4a1e10", "6e3018", "96442a", "b86440", "d48a60"), light=0.55)
        c.rect(5, 10, 12, 15, K); c.rect(6, 12, 11, 15, FIRE[1]); c.put(8, 13, FIRE[3])
        c.vline(9, 0, 4, ramp("4a1e10", "6e3018", "96442a")[1])
    elif kind == "ember_grill":
        c.box(2, 7, 15, 16, ramp("100c10", "1c161c", "2a2230", "3a3044", "50465c"), top=0.65, front=0.35, top_h=3)
        c.rect(3, 6, 14, 7, FIRE[3])
        for x in range(3, 15, 2):
            c.vline(x, 3, 6, GREY[3])
        c.hline(2, 15, 3, GREY[4])
        c.put(6, 2, FIRE[4]); c.put(11, 1, FIRE[3])
    c.outline(0.55)
    return c


def display(kind):
    c = Canvas(18, 20, seed(kind))
    c.shadow(9, 18, 8, 1.4)
    if kind == "display_case":
        c.box(2, 10, 15, 18, PLANK, top=0.6, front=0.4, top_h=2)
        c.rect(3, 3, 14, 10, GLASS[1])
        c.rect(3, 3, 14, 3, GLASS[3]); c.line(4, 9, 8, 4, GLASS[4])
        c.vline(2, 3, 10, PLANK[2]); c.vline(15, 3, 10, PLANK[2]); c.hline(2, 15, 2, PLANK[4])
    elif kind == "display_shelf":
        c.rect(2, 2, 15, 18, PLANK[1])
        for y in (6, 12, 18):
            c.hline(2, 15, y, PLANK[4]); c.hline(2, 15, y - 1, PLANK[3])
        c.vline(2, 2, 18, PLANK[3]); c.vline(15, 2, 18, PLANK[2])
    elif kind == "aquarium":
        c.box(2, 15, 15, 18, PLANK, top=0.6, front=0.4, top_h=1)
        c.rect(3, 5, 14, 14, ramp("0a2a4a", "1a4a7a", "2a6aa0", "4a90c8", "8ac0e8")[2])
        c.rect(3, 5, 14, 6, GLASS[4])
        c.put(5, 12, LEAF[3]); c.vline(5, 10, 13, LEAF[2]); c.put(12, 13, STONE[3])
        for y in (9, 7):
            c.put(10, y, hexc("e0f8ff"))
    elif kind == "pedestal":
        c.box(4, 8, 13, 18, STONE, top=0.75, front=0.45, top_h=2)
        c.hline(3, 14, 8, STONE[4]); c.hline(3, 14, 18, STONE[2])
    c.outline(0.55)
    return c


def decor(kind):
    if kind == "rug":
        c = Canvas(16, 16, 571)
        R = ramp("4a1018", "7a1a28", "a42a3a", "c84a52", "e8846e")
        c.rect(1, 2, 14, 13, R[2]); c.rect(3, 4, 12, 11, GOLD[2]); c.rect(4, 5, 11, 10, R[1])
        c.rect(6, 7, 9, 8, GOLD[3])
        for x in range(1, 15, 2):
            c.put(x, 1, CLOTH[2]); c.put(x, 14, CLOTH[2])
        return c
    if kind == "flower_pot":
        c = Canvas(12, 16, 572)
        c.shadow(6, 15, 4, 1)
        c.box(3, 10, 9, 15, ramp("5a2410", "8a3a1a", "b8582a", "d87a48"), top=0.7, front=0.45, top_h=1)
        for x, y, col in ((4, 6, BERRY), (8, 5, GOLD), (6, 3, ramp("4a2a7a", "6a4aa8", "9a7ad8", "c8b0f0"))):
            c.vline(x, y + 1, 10, LEAF[2]); c.blob(x, y, 1.6, 1.4, col, light=0.75, noise=0)
        c.outline(0.55)
        return c
    if kind == "painting":
        c = Canvas(16, 14, 573)
        c.rect(1, 1, 14, 12, PLANK[3]); c.rect(2, 2, 13, 11, BLUE[3])
        c.rect(2, 8, 13, 11, LEAF[2]); c.blob(10, 4, 1.6, 1.6, GOLD, light=0.9, noise=0)
        c.line(2, 8, 6, 5, STONE[3]); c.line(6, 5, 9, 8, STONE[2])
        c.outline(0.6)
        return c


def camp(kind):
    if kind == "tent":
        c = Canvas(24, 20, 581)
        c.shadow(12, 18, 11, 1.6)
        T = ramp("2a3a1a", "3e5426", "56703a", "748c50", "94aa6e")
        for y in range(3, 19):
            w = (y - 3) * 0.72
            c.hline(12 - w, 12 + w, y, T[3 if y < 10 else 2])
        c.line(12, 3, 12 - 11, 18, T[1]); c.line(12, 3, 12 + 11, 18, T[1])
        for y in range(10, 19):
            w = (y - 10) * 0.35
            c.hline(12 - w, 12 + w, y, K)
        c.vline(12, 1, 3, PLANK[2])
        c.outline(0.55)
        return c
    if kind == "bedroll":
        c = Canvas(20, 12, 582)
        c.shadow(10, 10, 9, 1.2)
        c.blob(10, 7, 9, 3.5, ramp("2a1a3a", "3e2a56", "5a4078", "7a5c9a", "9c80ba"), light=0.6)
        c.blob(4, 6, 3, 2.4, CLOTH, light=0.75, noise=0)
        c.outline(0.55)
        return c
    if kind == "camp_flag":
        c = Canvas(12, 22, 583)
        c.shadow(4, 21, 3, 1)
        c.vline(3, 1, 20, PLANK[3]); c.vline(4, 1, 20, PLANK[2])
        c.rect(5, 2, 11, 7, BERRY[2]); c.hline(5, 11, 2, BERRY[3]); c.put(8, 4, GOLD[3]); c.put(7, 5, GOLD[3])
        c.outline(0.55)
        return c


def raft():
    c = Canvas(22, 16, 591)
    for i, y in enumerate(range(3, 14, 3)):
        c.box(1, y, 20, y + 2, PLANK, top=0.65, front=0.4, top_h=1)
    c.vline(5, 3, 14, ramp("6a5030", "8a7048", "aa9068")[1]); c.vline(16, 3, 14, ramp("6a5030", "8a7048", "aa9068")[1])
    c.outline(0.55)
    return c


def boat():
    c = Canvas(28, 18, 592)
    H = ramp("2a160a", "4a2812", "6e3e1c", "905628", "b07438", "cc9454")
    for y in range(4, 16):
        w = 13 - abs(y - 9) * 0.55
        c.hline(14 - w, 14 + w, y, H[2 if y > 9 else 3])
    c.hline(2, 26, 4, H[4]); c.hline(3, 25, 5, H[1])
    c.rect(6, 6, 22, 11, H[1]); c.hline(6, 22, 8, H[3])
    c.line(1, 9, 3, 5, H[3]); c.line(27, 9, 25, 5, H[3])
    c.line(18, 7, 26, 13, PLANK[4])                               # kürek
    c.outline(0.55)
    return c


# ===================================================================================== katmanlı karakter
DIRS = ("down", "up", "left", "right")


def gray(n=6, lo=0.42):
    vals = [int(255 * (lo + (1 - lo) * i / (n - 1))) for i in range(n)]
    return ramp(*["%02x%02x%02x" % (v, v, v) for v in vals])


GR = gray()
GR_SKIN = gray(5, 0.5)


def pc_body(d, f):
    c = Canvas(16, 24, 600 + f)
    c.shadow(8, 22, 6, 1.8, 80)
    step = (0, 1, -1)[f]
    S = GR_SKIN
    if d in ("down", "up"):
        c.rect(3, 12 + step, 3, 15 + step, S[3]); c.rect(12, 12 - step, 12, 15 - step, S[3])
    else:
        ax = 7 + step
        c.put(ax, 16, S[3])
    c.blob(8, 7, 5.2, 5, S, light=0.62, noise=0.02)
    if d == "down":
        c.put(8, 10, S[1])
    return c


def pc_pants(d, f):
    c = Canvas(16, 24, 610 + f)
    step = (0, 1, -1)[f]
    P = GR
    if d in ("down", "up"):
        c.rect(5, 16, 7, 21 - max(0, step), P[2]); c.rect(9, 16, 11, 21 - max(0, -step), P[2])
        c.hline(5, 7, 21 - max(0, step), P[0]); c.hline(9, 11, 21 - max(0, -step), P[0])
    else:
        c.rect(6 + step, 16, 8 + step, 21, P[2]); c.rect(8 - step, 16, 10 - step, 21, P[1])
        c.hline(6 + step, 9 + step, 21, P[0]); c.hline(8 - step, 11 - step, 21, P[0])
    c.outline(0.6)
    return c


def pc_shirt(style, d, f):
    c = Canvas(16, 24, 620 + f)
    step = (0, 1, -1)[f]
    R = GR
    c.box(4, 11, 11, 17, R, top=0.65, front=0.55, top_h=2)
    if d in ("down", "up"):
        c.rect(3, 11 + step, 3, 12 + step, R[3]); c.rect(12, 11 - step, 12, 12 - step, R[3])
        if style in ("jacket", "noble"):
            c.rect(3, 11 + step, 3, 14 + step, R[3]); c.rect(12, 11 - step, 12, 14 - step, R[3])
    else:
        ax = 7 + step
        c.rect(ax, 12, ax + 1, 15, R[1])
    if style == "vest" and d != "up":
        c.vline(7, 11, 17, R[0]); c.vline(8, 11, 17, R[5])
    if style == "jacket" and d != "up":
        c.vline(7, 11, 17, R[0]); c.hline(4, 11, 15, R[1]); c.put(6, 13, R[5]); c.put(9, 13, R[5])
    if style == "noble":
        c.hline(4, 11, 11, R[5]); c.hline(4, 11, 17, R[5])
        if d != "up":
            c.vline(8, 11, 17, R[5])
    c.outline(0.55)
    return c


def pc_hair(style, d):
    c = Canvas(16, 24, 630)
    H = GR
    if style == "bald":
        return c
    if d == "up":
        c.blob(8, 6.5, 5.4, 5, H, light=0.5, noise=0.05)
    elif d == "down":
        c.blob(8, 4.2, 5.4, 3.2, H, light=0.55, noise=0.05)
        c.put(3, 6, H[2]); c.put(13, 6, H[2])
    else:
        right = d == "right"
        c.blob(8 - (1 if right else -1), 4.6, 5.2, 3.6, H, light=0.55, noise=0.05)
    if style == "long":
        if d == "up":
            c.rect(3, 8, 13, 12, H[2])
        elif d == "down":
            c.rect(2, 5, 3, 11, H[2]); c.rect(13, 5, 14, 11, H[2])
        else:
            bx = 3 if d == "right" else 12
            c.rect(bx, 5, bx + 1, 12, H[2])
    elif style == "tied":
        if d == "up":
            c.blob(8, 3, 2, 2, H, light=0.6, noise=0)
        elif d in ("left", "right"):
            c.blob(3 if d == "right" else 13, 5, 1.8, 1.8, H, light=0.6, noise=0)
    elif style == "spiky":
        for x in range(4, 13, 2):
            c.put(x, 1, H[4]); c.put(x, 2, H[3])
    c.outline(0.55)
    return c


def pc_eyes(d, whites):
    c = Canvas(16, 24, 640)
    col = hexc("ffffff") if whites else hexc("d8d8d8")
    if d == "down":
        if whites:
            c.put(6, 7, col); c.put(10, 7, col)
        else:
            c.put(6, 8, col); c.put(10, 8, col)
    elif d in ("left", "right"):
        ex = 10 if d == "right" else 6
        c.put(ex, 7 if whites else 8, col)
    return c


def pc_hat(kind, d):
    c = Canvas(16, 24, 650)
    G = GR
    if kind == "cap":
        c.rect(4, 1, 11, 3, G[3]); c.hline(4, 11, 1, G[4])
        if d == "right":
            c.hline(11, 14, 4, G[1])
        elif d == "left":
            c.hline(1, 4, 4, G[1])
        elif d == "down":
            c.hline(4, 11, 4, G[1])
    elif kind == "hood":
        c.blob(8, 4.5, 5.8, 3.8, G, light=0.55, noise=0.03)
        if d == "up":
            c.blob(8, 7, 5.6, 4.6, G, light=0.5, noise=0.03)
        else:
            c.vline(2, 5, 10, G[1]); c.vline(14, 5, 10, G[1])
    elif kind == "hat_straw":
        Y = ramp("6a5420", "a08440", "d0b460", "ecd488", "fff0b8")
        c.hline(1, 14, 4, Y[2]); c.hline(2, 13, 5, Y[1]); c.rect(5, 1, 10, 3, Y[3]); c.hline(5, 10, 3, BERRY[2])
    elif kind == "hat_explorer":
        Y = ramp("3a2a14", "5a4220", "7e6030", "a07e44", "c4a060")
        c.hline(1, 14, 4, Y[1]); c.rect(4, 0, 11, 3, Y[3]); c.hline(4, 11, 3, Y[0]); c.hline(4, 11, 0, Y[4])
    elif kind == "hat_fisher":
        Y = ramp("6a5000", "a88000", "e0b010", "f8d84a", "fff090")
        c.hline(1, 14, 4, Y[2]); c.rect(4, 1, 11, 3, Y[3]); c.hline(4, 11, 1, Y[4]); c.hline(1, 14, 5, Y[1])
    elif kind == "hat_chef":
        c.rect(5, 0, 11, 4, CLOTH[3]); c.blob(8, 1.5, 4, 2, WHITE, light=0.9, noise=0); c.hline(4, 12, 4, CLOTH[2])
    elif kind == "hat_sailor":
        c.rect(4, 2, 11, 4, WHITE[3]); c.hline(4, 11, 4, BLUE[2]); c.hline(5, 10, 1, WHITE[2])
    if kind != "none":
        c.outline(0.55)
    return c


def pc_acc(kind, d):
    c = Canvas(16, 24, 660)
    if kind == "acc_scarf":
        R = BERRY
        c.hline(4, 11, 11, R[2]); c.hline(5, 10, 10, R[3])
        if d == "up":
            c.vline(9, 12, 14, R[1])
        elif d != "down":
            c.vline(5 if d == "right" else 10, 12, 14, R[2])
        else:
            c.vline(9, 12, 13, R[2])
    elif kind == "acc_monocle":
        if d == "down":
            c.put(10, 7, GOLD[3]); c.put(11, 8, GOLD[2]); c.put(11, 9, GOLD[1])
        elif d == "right":
            c.put(11, 7, GOLD[3]); c.put(11, 8, GOLD[2])
    elif kind == "acc_cape":
        R = ramp("2a0a12", "4a1420", "6e2030", "943044", "b85060")
        if d == "up":
            c.rect(3, 11, 12, 20, R[2]); c.hline(3, 12, 11, R[3]); c.vline(8, 12, 20, R[1])
        elif d in ("left", "right"):
            bx = 3 if d == "right" else 10
            c.rect(bx, 11, bx + 2, 19, R[2])
        else:
            c.vline(3, 11, 18, R[1]); c.vline(12, 11, 18, R[1])
    if kind != "none":
        c.outline(0.6)
    return c


def make_character():
    for d in DIRS:
        for f in range(3):
            save("pc_body_%s_%d" % (d, f), pc_body(d, f))
            save("pc_pants_%s_%d" % (d, f), pc_pants(d, f))
            for st in ("tunic", "vest", "jacket", "noble"):
                save("pc_shirt_%s_%s_%d" % (st, d, f), pc_shirt(st, d, f))
        for st in ("short", "long", "tied", "spiky", "bald"):
            save("pc_hair_%s_%s" % (st, d), pc_hair(st, d))
        save("pc_eyew_%s" % d, pc_eyes(d, True))
        save("pc_eye_%s" % d, pc_eyes(d, False))
        for h in ("cap", "hood", "hat_straw", "hat_explorer", "hat_fisher", "hat_chef", "hat_sailor"):
            save("pc_hat_%s_%s" % (h, d), pc_hat(h, d))
        for a in ("acc_scarf", "acc_monocle", "acc_cape"):
            save("pc_%s_%s" % (a, d), pc_acc(a, d))


# ===================================================================================== ikonlar
def icon(name, fn, ok=True):
    c = Canvas(16, 16, seed(name))
    fn(c)
    c.outline(0.5)
    save("icon_" + name, c)


def shrink(name, src_img):
    cv = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    sm = src_img.copy()
    sm.thumbnail((16, 16), Image.NEAREST)
    cv.paste(sm, ((16 - sm.size[0]) // 2, (16 - sm.size[1]) // 2), sm)
    OUT_IMG["icon_" + name] = cv


PRODUCE_ICON = {"wheat": "grain", "corn": "corn", "potato": "lump", "carrot": "carrot", "onion": "onion",
                "tomato": "round", "pumpkin": "pumpkin", "beans": "beans", "rice": "grain", "strawberry": "berry",
                "blueberry": "cluster", "grape": "cluster", "watermelon": "melon", "melon": "melon",
                "cotton": "puff", "healing_herb": "leaf", "glowcap": "mush", "ember_pepper": "pepper"}
PRODUCE_COLOR = {"healing_herb": "8ad878"}


def produce_icon(c, kind, F, L):
    if kind == "grain":
        c.line(4, 15, 11, 2, L[2])
        for i in range(5):
            c.blob(6 + i * 1.2, 11 - i * 2, 1.4, 1, F, light=0.7, noise=0)
    elif kind == "corn":
        c.blob(8, 8, 3, 6, F, light=0.65, noise=0.05)
        c.line(4, 15, 7, 5, L[2]); c.line(12, 15, 9, 5, L[3])
    elif kind == "lump":
        c.blob(8, 9, 6, 4.5, F, light=0.6, noise=0.1); c.put(6, 8, F[1]); c.put(10, 10, F[1])
    elif kind == "carrot":
        c.line(4, 13, 11, 5, F[2]); c.line(5, 13, 11, 6, F[3]); c.line(4, 12, 10, 5, F[3])
        c.blob(11, 5, 2, 2, F, light=0.6, noise=0)
        c.line(12, 4, 15, 1, L[3]); c.line(12, 4, 13, 0, L[2])
    elif kind == "onion":
        c.blob(8, 10, 5, 4.5, F, light=0.7, noise=0.03); c.vline(8, 2, 6, L[3]); c.put(7, 3, L[2])
    elif kind == "round":
        c.blob(8, 9, 5.5, 5, F, light=0.65, noise=0.03); c.rect(7, 3, 9, 4, L[3])
    elif kind == "pumpkin":
        c.blob(8, 9, 6.5, 5, F, light=0.6, noise=0.03)
        for x in (5, 8, 11):
            c.vline(x, 5, 13, F[1])
        c.rect(7, 2, 8, 4, L[1])
    elif kind == "beans":
        for x, y in ((5, 6), (9, 8), (6, 11), (11, 12)):
            c.blob(x, y, 2.2, 1.6, F, light=0.65, noise=0)
    elif kind == "berry":
        c.blob(8, 9, 4.5, 5, F, light=0.65, noise=0); c.rect(6, 3, 10, 4, L[3])
        for x, y in ((6, 8), (9, 10), (8, 12)):
            c.put(x, y, hexc("f8e070"))
    elif kind == "cluster":
        for x, y in ((6, 6), (10, 6), (8, 9), (5, 10), (11, 10), (8, 13)):
            c.blob(x, y, 2, 2, F, light=0.65, noise=0)
        c.vline(8, 1, 4, L[2])
    elif kind == "melon":
        c.blob(8, 9, 6.5, 5, F, light=0.6, noise=0.03)
        for x in (5, 9, 12):
            c.line(x, 5, x - 1, 13, F[4])
    elif kind == "puff":
        for x, y in ((6, 7), (10, 7), (8, 10), (5, 10), (11, 10)):
            c.blob(x, y, 2.6, 2.4, F, light=0.85, noise=0)
        c.vline(8, 12, 15, L[1])
    elif kind == "leaf":
        c.blob(8, 8, 3.5, 6, F, light=0.65, noise=0.03); c.line(8, 3, 8, 15, F[1])
    elif kind == "mush":
        c.rect(7, 8, 9, 14, CLOTH[2]); c.blob(8, 7, 6, 3.5, F, light=0.75, noise=0)
        c.put(6, 6, hexc("ffffff")); c.put(10, 7, hexc("ffffff"))
    elif kind == "pepper":
        c.line(4, 13, 11, 5, F[2]); c.line(5, 13, 12, 5, F[3]); c.line(4, 12, 10, 5, F[3])
        c.blob(11, 5, 2, 2, F, light=0.7, noise=0); c.line(12, 4, 14, 1, L[3])


FISH_COL = {"carp": "b08a3a", "perch": "7a9a4a", "trout": "8a9ab0", "pike": "5a7a4a", "catfish": "6a6050",
            "mudfish": "6a5a3a", "salmon": "e08a6a", "icefish": "c8e8f8", "tilapia": "9aa0a8", "piranha": "b05040",
            "sardine": "a8b8c8", "cod": "a89a7a", "clownfish": "f08020", "golden_carp": "f0c030",
            "ghost_koi": "e8f0ff", "crystal_fish": "8af0ff", "coelacanth": "3a4a7a"}


def fish_icon(fid):
    F = hue(FISH_COL.get(fid, "88aacc"))

    def fn(c):
        c.blob(7, 8, 5.5, 3 if fid not in ("pike", "trout", "salmon") else 2.4, F, light=0.65)
        c.line(12, 8, 15, 5, F[2]); c.line(12, 8, 15, 11, F[2]); c.put(4, 7, K)
        if fid == "clownfish":
            c.vline(6, 5, 11, WHITE[3]); c.vline(10, 6, 10, WHITE[3])
        if fid in ("golden_carp", "crystal_fish", "ghost_koi"):
            c.put(7, 6, hexc("ffffff")); c.put(9, 7, hexc("ffffff"))
        if fid == "piranha":
            c.put(2, 9, hexc("ffffff")); c.put(3, 9, hexc("ffffff"))
        if fid == "catfish":
            c.line(3, 9, 0, 11, F[1])
    icon("fish_" + fid, fn)


DISH = {  # yemek: (kap, yiyecek rengi, süs rengi)
    "roasted_corn": ("stick", "e8b030", "5a8a3a"), "baked_potato": ("plate", "b07840", "f0e0a0"),
    "vegetable_soup": ("bowl", "d07a30", "3a9a3a"), "mushroom_soup": ("bowl", "a88a68", "e8e0d0"),
    "porridge": ("bowl", "eae0c8", "c0a060"), "rice_beans": ("plate", "f0ead8", "7a4a2a"),
    "bread": ("loaf", "c88a40", "f0d090"), "omelette": ("plate", "f0d040", "3a9a3a"),
    "stir_fry": ("plate", "e08a30", "3a9a3a"), "pumpkin_pie": ("pie", "e88a20", "f0d090"),
    "grilled_fish": ("plate", "c08048", "e8e0c0"), "forest_pie": ("pie", "a8243a", "f0d090"),
    "desert_wrap": ("wrap", "e0c080", "5aa84a"), "snow_broth": ("bowl", "c89860", "ffffff"),
    "swamp_stew": ("bowl", "6a7a3a", "e8e0c0"), "tropical_salad": ("bowl", "f0c040", "e83a5a"),
    "ember_skewer": ("stick", "a83a1a", "ff6a10"), "glowcap_roast": ("plate", "4ad8e0", "c8fcff"),
    "berry_jam": ("jar", "a8243a", "f0f0f0"), "fish_pie": ("pie", "d0a060", "a8b8c8"),
}


def dish_icon(k):
    kind, fc, ac = DISH[k]
    F, A = hue(fc), hue(ac)

    def fn(c):
        if kind == "bowl":
            c.blob(8, 10, 6.5, 4, ramp("4a2a14", "6e4020", "925a30", "b47a48"), light=0.55, noise=0)
            c.blob(8, 8, 5.5, 1.8, F, light=0.65, noise=0.08)
            c.put(6, 8, A[3]); c.put(10, 8, A[3]); c.put(8, 5, CLOTH[1]); c.put(9, 3, CLOTH[0])
        elif kind == "plate":
            c.blob(8, 10, 7, 3.5, WHITE, light=0.7, noise=0)
            c.blob(8, 9, 4.5, 2.6, F, light=0.6, noise=0.08); c.put(6, 8, A[3]); c.put(10, 9, A[2])
        elif kind == "pie":
            c.blob(8, 9, 7, 4.5, hue("d09048"), light=0.6, noise=0.03)
            c.blob(8, 8.5, 5, 3, F, light=0.65, noise=0.05)
            c.line(4, 8, 12, 8, A[3]); c.line(8, 5, 8, 12, A[3])
        elif kind == "loaf":
            c.blob(8, 9, 6.5, 4, F, light=0.6, noise=0.05)
            for x in (5, 8, 11):
                c.line(x, 7, x + 1, 9, A[3])
        elif kind == "stick":
            c.line(2, 14, 14, 2, PLANK[4])
            for i in range(3):
                c.blob(5 + i * 3, 11 - i * 3, 2, 2, F if i != 1 else A, light=0.6, noise=0)
        elif kind == "wrap":
            c.blob(8, 9, 6.5, 3.5, F, light=0.65, noise=0.03); c.hline(4, 12, 7, A[3]); c.put(13, 8, A[2])
        elif kind == "jar":
            c.rect(4, 5, 11, 14, GLASS[2]); c.rect(5, 7, 10, 13, F[2]); c.rect(4, 3, 11, 5, A[2])
            c.put(6, 8, F[4])
    icon(k, fn)


ART_COL = {"Seramik": "b0603a", "Takı": "c89a2a", "Antik araç": "7a6a5a", "Heykel": "8a8a7a", "Yazıt": "9a8a6a",
           "Harita": "d8c898", "Mekanik kalıntı": "a07030", "Özel biyom eseri": "e0503a",
           "Nadir tarihî nesne": "6ae8f0"}


def artifact_icon(aid, name, rar, cat):
    F = hue(ART_COL.get(cat, "9a8a7a"))
    if aid in ("jade_figurine",):
        F = hue("3aa86a")
    if aid in ("obsidian_mask",):
        F = hue("3a2a4a")
    if aid in ("glow_relic", "spore_lantern"):
        F = hue("4ad8e0")
    if aid == "frozen_horn":
        F = hue("b0e0f8")

    def fn(c):
        if cat == "Seramik":
            if aid == "pottery_shard":
                c.line(3, 12, 8, 4, F[3]); c.line(8, 4, 13, 10, F[2]); c.line(3, 12, 13, 10, F[1])
                c.blob(8, 9, 3.5, 2.5, F, light=0.6, noise=0.05)
            else:
                c.blob(8, 10, 5, 4.5, F, light=0.6, noise=0.04); c.rect(6, 2, 10, 6, F[2])
                c.hline(5, 11, 2, F[3]); c.hline(4, 12, 10, F[1])
        elif cat == "Takı":
            c.blob(8, 8, 5, 5, F, light=0.7, noise=0); c.blob(8, 8, 2.2, 2.2, BERRY if aid == "bronze_brooch"
                                                                  else hue("3aa8a0"), light=0.8, noise=0)
        elif cat in ("Heykel",):
            if "mask" in aid:
                c.blob(8, 8, 5.5, 6.5, F, light=0.65, noise=0.03)
                c.rect(5, 6, 6, 7, K); c.rect(10, 6, 11, 7, K); c.hline(6, 10, 11, F[1])
            else:
                c.blob(8, 4, 2.6, 2.6, F, light=0.65, noise=0); c.blob(8, 10, 3.5, 4.5, F, light=0.6, noise=0.03)
                c.hline(4, 12, 15, F[1])
        elif cat == "Yazıt":
            c.box(3, 2, 13, 14, F, top=0.7, front=0.55, top_h=2)
            for y in (6, 8, 10, 12):
                c.hline(5, 11, y, F[0])
        elif cat == "Harita":
            c.rect(2, 3, 13, 13, F[3]); c.line(3, 11, 7, 6, BERRY[2]); c.line(7, 6, 11, 9, BERRY[2])
            c.put(11, 9, K); c.vline(2, 3, 13, F[1]); c.vline(13, 3, 13, F[1])
        elif cat == "Mekanik kalıntı":
            c.blob(8, 8, 6, 6, F, light=0.6, noise=0); c.blob(8, 8, 2, 2, K[:3] + (255,) if False else F, light=0.2,
                                                          noise=0)
            for x, y in ((8, 1), (8, 15), (1, 8), (15, 8), (3, 3), (13, 13), (3, 13), (13, 3)):
                c.put(x, y, F[2])
        elif cat == "Antik araç":
            if aid == "frozen_horn":
                c.line(2, 12, 12, 4, F[3]); c.line(3, 12, 13, 5, F[2]); c.blob(12, 4, 2.4, 2.4, F, light=0.7, noise=0)
            elif "lamp" in aid:
                c.box(5, 5, 11, 13, F, top=0.6, front=0.45, top_h=1); c.rect(6, 7, 10, 11, FIRE[2]); c.hline(6, 10, 3, F[3])
            else:
                c.line(3, 14, 11, 4, PLANK[2]); c.line(8, 3, 14, 6, F[3]); c.line(8, 4, 13, 7, F[2])
        else:
            c.blob(8, 8, 4.5, 6, F, light=0.75, noise=0); c.put(7, 5, hexc("ffffff"))
            for x, y in ((3, 3), (13, 4), (12, 13), (3, 12)):
                c.put(x, y, F[4])
        if rar >= 2:
            c.put(13, 2, GOLD[4]); c.put(14, 2, GOLD[3]); c.put(13, 1, GOLD[3])
    icon(aid, fn)


def tool_icons():
    icon("hoe", lambda c: (c.line(3, 14, 11, 3, PLANK[3]), c.line(4, 14, 12, 3, PLANK[2]),
                           c.rect(9, 2, 14, 3, STONE[3]), c.rect(12, 2, 14, 6, STONE[2])))
    icon("watering_can", lambda c: (c.box(3, 6, 11, 14, GREY, top=0.65, front=0.5, top_h=2),
                                    c.line(11, 9, 15, 5, GREY[3]), c.put(15, 4, BLUE[3]),
                                    c.line(4, 6, 6, 3, GREY[2]), c.line(6, 3, 9, 3, GREY[2]), c.line(9, 3, 10, 6, GREY[2])))
    icon("sickle", lambda c: (c.line(4, 14, 7, 9, PLANK[3]), c.line(5, 14, 8, 9, PLANK[2]),
                              c.line(7, 9, 4, 5, STONE[4]), c.line(4, 5, 6, 2, STONE[4]), c.line(6, 2, 11, 2, STONE[3]),
                              c.line(11, 2, 13, 5, STONE[3])))
    icon("pruning_shears", lambda c: (c.line(3, 14, 8, 8, BERRY[2]), c.line(13, 14, 8, 8, BERRY[2]),
                                      c.line(8, 8, 5, 2, STONE[4]), c.line(8, 8, 11, 2, STONE[3]), c.put(8, 8, GOLD[3])))
    icon("shovel", lambda c: (c.line(4, 14, 10, 6, PLANK[3]), c.line(5, 14, 11, 6, PLANK[2]),
                              c.blob(12, 4, 3, 3, STONE, light=0.7, noise=0), c.hline(2, 6, 14, PLANK[4])))
    icon("brush", lambda c: (c.line(3, 14, 9, 7, PLANK[3]), c.box(8, 3, 13, 8, GOLD, top=0.7, front=0.5, top_h=1),
                             [c.vline(x, 1, 3, CLOTH[1]) for x in (9, 11, 13)]))
    icon("fine_rod", lambda c: (c.line(2, 14, 13, 2, ramp("2a2a40", "3a3a5a", "5a5a8a")[2]), c.line(3, 14, 14, 2, GOLD[2]),
                                c.line(14, 2, 14, 12, CLOTH[2]), c.put(14, 13, BERRY[3]), c.blob(4, 12, 1.6, 1.6, GOLD, light=0.7, noise=0)))
    MAT = {"compost": ("6a4a2a", "sack"), "manure": ("6a4a20", "pile"), "worm_bait": ("d08a8a", "worm"),
           "fish_bait": ("c0a040", "jar"), "feather": ("f0f0f0", "feather"), "wool": ("f0ece0", "puff"),
           "flour": ("f4f0e6", "sack"), "spice_mix": ("c86a2a", "jar"), "meteor_fragment": ("5a4a6e", "rock")}
    for k, (col, kind) in MAT.items():
        F = hue(col)

        def fn(c, F=F, kind=kind, k=k):
            if kind == "sack":
                c.blob(8, 10, 5.5, 4.8, ramp("6e5030", "927040", "b49058", "d4b47c") if k == "flour" else F,
                       light=0.6, noise=0.05)
                c.rect(6, 3, 10, 5, CLOTH[1])
                if k == "flour":
                    c.blob(8, 8, 2.5, 1.5, F, light=0.9, noise=0)
            elif kind == "pile":
                c.blob(8, 11, 6, 3.5, F, light=0.5, noise=0.15)
            elif kind == "worm":
                for i in range(6):
                    c.blob(3 + i * 2, 9 + (1 if i % 2 else -1), 1.6, 1.4, F, light=0.65, noise=0)
            elif kind == "jar":
                c.rect(4, 5, 11, 14, GLASS[2]); c.rect(5, 8, 10, 13, F[2]); c.rect(4, 3, 11, 5, PLANK[2])
            elif kind == "feather":
                c.line(4, 14, 12, 2, F[1]); c.blob(9, 7, 2.5, 5, F, light=0.8, noise=0)
            elif kind == "puff":
                for x, y in ((6, 7), (10, 7), (8, 10), (5, 10), (11, 10)):
                    c.blob(x, y, 2.8, 2.6, F, light=0.85, noise=0)
            elif kind == "rock":
                c.blob(8, 9, 5.5, 4.5, F, light=0.55, noise=0.15); c.put(7, 7, hexc("8af0ff")); c.put(10, 10, hexc("8af0ff"))
        icon(k, fn)
    icon("egg", lambda c: c.blob(8, 9, 4, 5, ramp("b09a7a", "d4c0a0", "ecdcc0", "fff6e6"), light=0.7, noise=0))
    icon("bowl_milk", lambda c: (c.blob(8, 10, 6.5, 4, ramp("4a2a14", "6e4020", "925a30", "b47a48"), light=0.55, noise=0),
                                 c.blob(8, 8, 5.5, 1.8, WHITE, light=0.8, noise=0)))
    icon("camp_kit", lambda c: (c.blob(8, 9, 6, 5, ramp("2a3a1a", "3e5426", "56703a", "748c50", "94aa6e"), light=0.6),
                                c.hline(3, 13, 8, PLANK[3]), c.vline(12, 2, 8, PLANK[3]), c.rect(12, 2, 15, 4, BERRY[2])))
    icon("straw_hat", lambda c: (c.blob(8, 10, 7, 3, ramp("6a5420", "a08440", "d0b460", "ecd488", "fff0b8"), light=0.7,
                                        noise=0), c.blob(8, 7, 4, 3, ramp("6a5420", "a08440", "d0b460", "ecd488"),
                                                         light=0.7, noise=0), c.hline(4, 12, 9, BERRY[2])))
    icon("explorer_jacket", lambda c: (c.box(3, 3, 12, 14, ramp("3a2a14", "5a4220", "7e6030", "a07e44", "c4a060"),
                                              top=0.6, front=0.6, top_h=1), c.vline(8, 3, 14, K),
                                       c.put(6, 7, GOLD[3]), c.put(10, 7, GOLD[3])))
    icon("wool_scarf", lambda c: (c.line(2, 5, 13, 5, BERRY[2]), c.line(2, 6, 13, 6, BERRY[3]),
                                  c.rect(10, 6, 12, 14, BERRY[2]), [c.put(x, 15, BERRY[1]) for x in (10, 12)]))


def make_icons():
    from game.items_v050 import PRODUCE, DISHES
    from game.farming import CROPS
    from game.fishing import FISH
    from game.archaeology import ARTIFACTS
    for k in PRODUCE:
        crop_k = next((c for c, d in CROPS.items() if d["yield"][0] == k), k)
        look = CROP_LOOK.get(crop_k) or CROP_LOOK.get(k) or ("bush", "3a8a3a", PRODUCE_COLOR.get(k, "aaaaaa"))
        F = hue(PRODUCE_COLOR.get(k, look[2]))
        L = hue(look[1])
        icon(k, lambda c, k=k, F=F, L=L: produce_icon(c, PRODUCE_ICON.get(k, "round"), F, L))
    for cid, cd in CROPS.items():
        look = CROP_LOOK[cid]
        F = hue(look[2])

        def fn(c, F=F):
            c.blob(8, 9, 5.5, 5, ramp("4a3418", "6e5028", "927040", "b49058", "d4b47c"), light=0.6)
            c.hline(5, 11, 5, CLOTH[1])
            c.blob(8, 10, 2.4, 2.4, F, light=0.7, noise=0)
        icon("seed_" + cid, fn)
    for fid in FISH:
        fish_icon(fid)
    for k in DISHES:
        dish_icon(k)
    for aid, a in ARTIFACTS.items():
        artifact_icon(aid, a[0], a[1], a[2])
    tool_icons()


def make_world():
    save("farmland", farmland(0))
    save("farmland_wet", farmland(1))
    for cid in CROP_LOOK:
        for st in range(4):
            save("crop_%s_%d" % (cid, st), crop(cid, st))
    for f in range(2):
        save("cow_%d" % f, cow(f))
        save("sheep_%d" % f, sheep(f))
        save("sheep@black_%d" % f, sheep(f, SHEEP_B))
        save("chicken_%d" % f, chicken(f))
    save("dig_site", dig_site(0))
    save("dig_site_1", dig_site(1))
    save("dig_site_2", dig_site(2))
    save("meteor_rock", meteor())
    for k in ("cooking_pot", "stove", "oven", "ember_grill"):
        save(k, station(k))
    for k in ("display_case", "display_shelf", "aquarium", "pedestal"):
        save(k, display(k))
    for k in ("rug", "flower_pot", "painting"):
        save(k, decor(k))
    for k in ("tent", "bedroll", "camp_flag"):
        save(k, camp(k))
    save("raft", raft())
    save("boat", boat())
    for k in ("cooking_pot", "stove", "oven", "ember_grill", "display_case", "display_shelf", "aquarium", "pedestal",
              "rug", "flower_pot", "painting", "tent", "bedroll", "camp_flag", "raft", "boat"):
        shrink(k, OUT_IMG[k])
    shrink("meteor_rock", OUT_IMG["meteor_rock"])


def ui_icon(name, fn):
    c = Canvas(16, 16, 9)
    fn(c)
    c.outline(0.35)
    OUT_IMG["ui_ic_" + name] = c.img.resize((64, 64), Image.NEAREST)


def make_ui():
    W_ = ramp("c0c0c0", "e0e0e0", "f4f4f4", "ffffff")
    ui_icon("leaf", lambda c: (c.blob(8, 8, 5, 7, W_, light=0.85, noise=0), c.line(8, 2, 8, 15, hexc("8a8a8a"))))
    ui_icon("trophy", lambda c: (c.blob(8, 6, 5, 4.5, W_, light=0.85, noise=0), c.rect(7, 10, 9, 12, W_[2]),
                                 c.rect(4, 13, 12, 14, W_[3])))
    K_ = hexc("8a8a8a")
    ui_icon("list", lambda c: [(c.rect(2, y, 4, y + 2, W_[3]), c.rect(6, y, 14, y + 1, W_[2])) for y in (2, 7, 12)])
    ui_icon("search", lambda c: (c.blob(6.5, 6.5, 4.5, 4.5, W_, light=0.8, noise=0), c.blob(6.5, 6.5, 2.6, 2.6,
                                 ramp("4a4a4a", "6a6a6a"), light=0.5, noise=0), c.line(10, 10, 14, 14, W_[3]),
                                 c.line(11, 10, 15, 14, W_[2])))
    ui_icon("food", lambda c: (c.blob(7, 7, 5, 4.5, W_, light=0.85, noise=0), c.line(10, 10, 14, 14, W_[2]),
                               c.line(13, 12, 15, 11, W_[3]), c.line(13, 12, 12, 15, W_[3])))
    ui_icon("fish", lambda c: (c.blob(7, 8, 5.5, 3.2, W_, light=0.85, noise=0), c.line(12, 8, 15, 5, W_[2]),
                               c.line(12, 8, 15, 11, W_[2]), c.put(4, 7, K_)))
    ui_icon("scroll", lambda c: (c.rect(3, 3, 12, 13, W_[2]), c.rect(2, 2, 13, 3, W_[3]), c.rect(2, 13, 13, 14, W_[3]),
                                 [c.hline(5, 10, y, K_) for y in (6, 8, 10)]))
    ui_icon("chart", lambda c: (c.rect(2, 10, 4, 14, W_[2]), c.rect(6, 6, 8, 14, W_[3]), c.rect(10, 2, 12, 14, W_[3]),
                                c.hline(1, 14, 15, W_[1])))
    ui_icon("compass", lambda c: (c.blob(8, 8, 6.5, 6.5, W_, light=0.8, noise=0), c.line(8, 3, 8, 8, hexc("c03030")),
                                  c.line(8, 8, 8, 13, K_), c.put(8, 8, K_)))
    ui_icon("relic", lambda c: (c.blob(8, 9, 4.5, 5.5, W_, light=0.8, noise=0), c.rect(6, 2, 10, 4, W_[2]),
                                c.put(7, 8, K_), c.put(9, 8, K_)))
    ui_icon("save", lambda c: (c.rect(2, 2, 13, 13, W_[2]), c.rect(4, 2, 11, 6, W_[3]), c.rect(5, 9, 10, 13, W_[1])))
    ui_icon("reload", lambda c: (c.blob(8, 8, 6, 6, W_, light=0.8, noise=0), c.blob(8, 8, 3.5, 3.5,
                                 ramp("3a3a3a", "4a4a4a"), light=0.5, noise=0), c.rect(11, 2, 14, 5, W_[3])))
    ui_icon("exit", lambda c: (c.rect(2, 2, 9, 14, W_[2]), c.rect(4, 4, 7, 12, ramp("3a3a3a", "4a4a4a")[1]),
                               c.line(8, 8, 14, 8, W_[3]), c.line(12, 6, 14, 8, W_[3]), c.line(12, 10, 14, 8, W_[3])))
    ui_icon("rotate", lambda c: (c.blob(8, 8, 6, 6, W_, light=0.8, noise=0), c.blob(8, 8, 3.5, 3.5,
                                 ramp("3a3a3a", "4a4a4a"), light=0.5, noise=0), c.rect(1, 6, 4, 9, W_[3])))
    ui_icon("store", lambda c: (c.rect(2, 7, 13, 14, W_[2]), c.rect(1, 3, 14, 7, W_[3]),
                                [c.vline(x, 3, 7, K_) for x in (4, 8, 12)], c.rect(6, 10, 9, 14, K_)))
    ui_icon("keyboard", lambda c: (c.rect(1, 4, 14, 12, W_[2]), [c.put(x, y, K_) for x in (3, 6, 9, 12)
                                                                for y in (6, 8)], c.hline(4, 11, 10, K_)))
    ui_icon("edit", lambda c: (c.line(3, 13, 12, 4, W_[3]), c.line(4, 13, 13, 4, W_[2]), c.put(2, 14, W_[1])))
    ui_icon("bluetooth", lambda c: (c.vline(8, 1, 14, W_[3]), c.line(8, 1, 12, 5, W_[3]), c.line(12, 5, 4, 11, W_[3]),
                                    c.line(8, 14, 12, 10, W_[3]), c.line(12, 10, 4, 4, W_[3])))
    ui_icon("anvil", lambda c: (c.rect(2, 4, 13, 7, W_[3]), c.rect(0, 4, 2, 5, W_[2]), c.rect(5, 7, 10, 10, W_[2]),
                                c.rect(3, 11, 12, 13, W_[3]), c.hline(2, 13, 4, W_[3])))
    ui_icon("person", lambda c: (c.blob(8, 5, 3.5, 3.5, W_, light=0.85, noise=0), c.blob(8, 13, 6, 4, W_, light=0.85,
                                                                                         noise=0, flat_bottom=14)))


def write():
    for name, im in OUT_IMG.items():
        im.save(os.path.join(OUT, name + ".png"))
    print("v0.5.0: %d görsel yazıldı" % len(OUT_IMG))


def sheet(path):
    items = [(k, v) for k, v in OUT_IMG.items() if not k.startswith("pc_") or k.endswith("down_0")
             or "_down" in k[-6:]]
    cols = 16
    cell = 80
    rows = (len(items) + cols - 1) // cols
    im = Image.new("RGBA", (cols * cell, rows * cell), (70, 110, 60, 255))
    for i, (k, v) in enumerate(items):
        s = 2 if max(v.size) > 24 else 3
        t = v.resize((v.size[0] * s, v.size[1] * s), Image.NEAREST)
        im.paste(t, ((i % cols) * cell + (cell - t.size[0]) // 2, (i // cols) * cell + (cell - t.size[1]) // 2), t)
    im.save(path)


if __name__ == "__main__":
    make_world()
    make_character()
    make_icons()
    make_ui()
    write()
    if len(sys.argv) > 1:
        sheet(sys.argv[1])
