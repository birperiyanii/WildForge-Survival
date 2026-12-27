"""1.0.0.4.2 Kayıp Tapınaklar dünya nesneleri: doğal yapı parçaları, tapınak düzenekleri, su altı kalıntıları.
Her parça katmanlıdır (art42.py); oyun, biyomun malzeme / süs / ışık rengini çizerken verir. Böylece 49 biyomun
hepsi aynı dosyaları kullanır. Klasik: assets/sprites, Yeni Tarz: assets/packs/yenitarz.
Çalıştır: python tools/make_v1042_objs.py [--sheet çıktı.png]"""
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, ROOT)
from art42 import Cv  # noqa: E402

SPR = os.path.join(ROOT, "assets", "sprites")
YT = os.path.join(ROOT, "assets", "packs", "yenitarz")
P = {}


def piece(name, w, h):
    def d(f):
        P[name] = (w, h, f)
        return f
    return d


# ================================================================ duvar ve mimari
@piece("wall", 16, 28)
def _(c):
    c.box(0, 16, 15, 27, lo=0.2, hi=0.56)
    c.bricks(0, 16, 15, 27, 6, 8, 0.12)
    c.box(0, 0, 15, 15, lo=0.62, hi=0.8)
    c.bricks(0, 0, 15, 15, 8, 16, 0.5)
    for x in range(16):
        c.put(x, 15, "m", 0.95)
    for x in (1, 2, 5, 9, 10, 13):
        c.put(x, 16 + (x % 3), "a", 0.7)
    for x, y in ((2, 2), (3, 2), (11, 5), (12, 5), (12, 6), (5, 11), (14, 12)):
        c.put(x, y, "a", 0.75)


@piece("wall_low", 16, 18)
def _(c):
    top = (5, 4, 4, 3, 2, 2, 1, 2, 3, 5, 6, 6, 5, 7, 8, 8)
    for x in range(16):
        for y in range(top[x], 18):
            f = y > top[x] + 6
            c.put(x, y, "m", (0.44 - 0.012 * (y - top[x]) - 0.012 * x if f else 0.76 - 0.01 * x) + c.r.uniform(-0.04, 0.04))
        c.put(x, top[x], "m", 0.94)
    c.bricks(0, 9, 15, 17, 5, 8, 0.12)
    c.moss(0.45, 2)


@piece("wall_fake", 16, 28)
def _(c):
    P["wall"][2](c)
    c.crack(6, 1, 13, v=0.3)
    c.crack(9, 16, 11, v=0.05, dx=-0.6)


@piece("pillar", 16, 34)
def _(c):
    c.box(2, 29, 13, 33, lo=0.24, hi=0.62)
    c.cyl(4, 7, 11, 28)
    c.line(6, 8, 6, 27, v=0.42)
    c.line(9, 8, 9, 27, v=0.2)
    c.box(2, 2, 13, 6, lo=0.4, hi=0.8)
    c.moss(0.4, 2)
    c.crack(8, 12, 7)
    c.put(5, 24, "a", 0.7)
    c.put(5, 25, "a", 0.5)


@piece("pillar_low", 16, 20)
def _(c):
    c.box(2, 15, 13, 19, lo=0.24, hi=0.62)
    c.cyl(4, 6, 11, 14)
    c.ell(8, 6, 4.2, 2.4, lo=0.6, hi=0.95)
    c.cut(4, 5)
    c.cut(5, 4)
    c.line(9, 8, 9, 14, v=0.2)
    c.moss(0.4, 2)


@piece("rubble", 18, 11)
def _(c):
    for x, y, r in ((4, 7, 3.6), (12, 7, 4.2), (8, 4, 3.4), (15, 9, 2.2), (2, 9, 1.8)):
        c.ell(x, y, r, r * 0.8, noise=0.06)
    c.moss(0.3, 1)


@piece("arch", 48, 46)
def _(c):
    c.box(1, 14, 9, 45)
    c.box(38, 14, 46, 45)
    for y in range(0, 22):
        for x in range(0, 48):
            d = math.hypot((x - 23.5) / 1.12, y - 21)
            if 13 < d < 21:
                c.put(x, y, "m", 0.72 - 0.01 * x + (0.2 if d > 19.6 else -0.22 if d < 14.2 else 0) + c.r.uniform(-0.04, 0.04))
    for a in range(-4, 5):
        t = a * 0.34 - math.pi / 2
        for r in range(13, 21):
            x, y = 23.5 + math.cos(t) * r * 1.12, 21 + math.sin(t) * r
            if c.has(int(x), int(y)):
                c.put(x, y, "m", 0.16)
    c.bricks(1, 22, 9, 45, 8, 20, 0.14)
    c.bricks(38, 22, 46, 45, 8, 20, 0.14)
    c.poly([(20, 0), (28, 0), (26, 9), (22, 9)], "m", lo=0.6, hi=0.95)
    c.put(23, 3, "c", 0.95)
    c.put(24, 3, "c", 0.7)
    c.put(23, 4, "c", 0.7)
    c.put(24, 4, "c", 0.5)
    c.moss(0.5, 3)


@piece("obelisk", 16, 44)
def _(c):
    c.box(1, 38, 14, 43, lo=0.24, hi=0.62)
    c.poly([(4, 6), (12, 6), (13, 38), (3, 38)], shade=lambda u, w: 0.86 - 0.62 * u)
    c.poly([(8, 0), (12, 6), (4, 6)], shade=lambda u, w: 0.98 - 0.6 * u)
    for y in range(11, 34, 5):
        for x, dy in ((6, 0), (7, 1), (8, 0), (9, 1), (6, 2), (8, 2)):
            c.put(x, y + dy, "c", 0.85 if x < 8 else 0.6)
    c.moss(0.3, 2, y1=99)
    c.crack(10, 20, 8)


@piece("statue", 22, 42)
def _(c):
    c.box(1, 35, 20, 41, lo=0.22, hi=0.6)
    c.poly([(5, 17), (17, 17), (19, 35), (3, 35)], lo=0.22, hi=0.8)
    c.ell(11, 9, 5, 5.6)
    c.box(3, 16, 18, 20, lo=0.3, hi=0.86)
    c.box(9, 20, 12, 33, lo=0.5, hi=0.95)
    c.line(5, 21, 5, 34, v=0.16)
    c.line(16, 21, 16, 34, v=0.1)
    c.put(9, 9, "c", 0.95)
    c.put(13, 9, "c", 0.95)
    c.line(10, 12, 12, 12, v=0.12)
    c.ell(11, 25, 2.2, 2.4, "c", lo=0.5)
    c.crack(14, 5, 6)
    c.moss(0.45, 3)


@piece("head", 34, 36)
def _(c):
    c.ell(17, 17, 15, 17, lo=0.14, hi=0.9)
    c.box(3, 27, 30, 35, lo=0.18, hi=0.5)
    for x0 in (7, 20):
        for x in range(x0, x0 + 7):
            for y in range(13, 18):
                c.put(x, y, "m", 0.08)
        c.put(x0 + 3, 15, "c", 0.95)
        c.put(x0 + 4, 15, "c", 0.75)
        c.put(x0 + 3, 16, "c", 0.7)
        c.line(x0 - 1, 11, x0 + 7, 11, v=0.95)
    c.poly([(15, 12), (19, 12), (21, 23), (13, 23)], shade=lambda u, w: 0.96 - 0.6 * u)
    for x in range(10, 25):
        c.put(x, 27, "m", 0.05)
        c.put(x, 28, "m", 0.62 if x % 3 else 0.1)
        c.put(x, 29, "m", 0.05)
    c.crack(24, 3, 10)
    c.moss(0.6, 4)


@piece("altar", 32, 24)
def _(c):
    c.box(0, 17, 31, 23, lo=0.2, hi=0.55)
    c.box(3, 9, 28, 16, lo=0.24, hi=0.62)
    c.box(1, 3, 30, 8, lo=0.62, hi=0.88)
    for x in (7, 15, 23):
        for dx, dy in ((0, 0), (1, 1), (0, 2), (1, 3), (0, 4)):
            c.put(x + dx, 11 + dy, "c", 0.85)
    c.ell(15.5, 3.5, 5, 2.4, "n", "gold", lo=0.3)
    c.ell(15.5, 3, 3.4, 1.2, "c", lo=0.7, hi=1)
    c.moss(0.3, 2)


@piece("well", 28, 34)
def _(c):
    c.ell(14, 26, 13, 7.4, lo=0.2, hi=0.6)
    c.ell(14, 22, 13, 6.4, lo=0.5, hi=0.95)
    c.ell(14, 22.4, 9, 4, "n", "water", lo=0.1, hi=0.6)
    c.bricks(1, 25, 27, 33, 4, 6, 0.12)
    c.box(3, 6, 4, 22, "n", "wood", top=False)
    c.box(23, 6, 24, 22, "n", "wood", top=False)
    c.poly([(14, 0), (27, 8), (0, 8)], "n", "wood", shade=lambda u, w: 0.85 - 0.5 * u)
    c.line(13, 8, 13, 17, "n", 0.8, "cloth", only=False)
    c.box(11, 17, 15, 20, "n", "wood")
    c.moss(0.35, 2, x0=0, x1=27)


@piece("sundial", 24, 20)
def _(c):
    c.ell(12, 13, 11.5, 6.6, lo=0.2, hi=0.5)
    c.ell(12, 10, 11.5, 6, lo=0.62, hi=0.9)
    for k in range(12):
        a = k * math.pi / 6
        c.put(12 + math.cos(a) * 9, 10 + math.sin(a) * 4.6, "c", 0.85)
    c.poly([(11, 1), (13, 10), (11, 12), (10, 10)], "n", "gold")
    c.moss(0.2, 1)


@piece("bell", 26, 36)
def _(c):
    c.box(1, 4, 4, 35, "n", "wood")
    c.box(21, 4, 24, 35, "n", "wood")
    c.box(0, 1, 25, 5, "n", "wood")
    c.poly([(10, 8), (16, 8), (18, 18), (20, 23), (6, 23), (8, 18)], "n", "gold", shade=lambda u, w: 0.95 - 0.75 * u)
    c.line(6, 22, 20, 22, "n", 0.95, "gold")
    c.box(12, 24, 14, 26, "n", "iron")
    c.line(8, 17, 17, 17, "c", 0.7)
    c.moss(0.5, 2, role="a")


@piece("totem", 18, 42)
def _(c):
    for i, (y0, y1) in enumerate(((30, 41), (17, 29), (4, 16))):
        c.cyl(2, y0, 15, y1, "n", "wood")
        c.line(2, y1, 15, y1, "n", 0.08, "wood")
        c.put(6, y0 + 4, "c", 0.95)
        c.put(11, y0 + 4, "c", 0.95)
        c.line(4, y0 + 2, 7, y0 + 3, "n", 0.05, "wood")
        c.line(10, y0 + 3, 13, y0 + 2, "n", 0.05, "wood")
        for x in range(5, 13):
            c.put(x, y0 + 8, "a", 0.9 if x % 2 else 0.35)
    c.poly([(0, 8), (4, 5), (4, 12)], "a")
    c.poly([(17, 8), (13, 5), (13, 12)], "a", lo=0.1, hi=0.5)
    c.poly([(8, 0), (13, 5), (4, 5)], "a")


@piece("grave", 14, 18)
def _(c):
    c.ell(7, 6, 5.6, 6, lo=0.3, hi=0.9)
    c.box(1, 6, 12, 15, lo=0.24, hi=0.74, top=False)
    c.line(4, 5, 9, 5, v=0.14)
    c.line(4, 8, 8, 8, v=0.14)
    c.line(5, 11, 9, 11, v=0.14)
    c.box(0, 15, 13, 17, lo=0.2, hi=0.5)
    c.moss(0.4, 2)


@piece("coffin", 32, 22)
def _(c):
    c.box(1, 10, 30, 21, lo=0.18, hi=0.56)
    c.poly([(3, 2), (28, 2), (31, 7), (28, 11), (3, 11), (0, 7)], lo=0.55, hi=0.92)
    for x in (8, 9, 22, 23):
        c.line(x, 3, x, 10, "n", 0.8 if x % 2 == 0 else 0.5, "gold")
    c.ell(15.5, 6.5, 3, 2.4, "c", lo=0.5)
    for x in (5, 12, 19, 26):
        c.put(x, 15, "c", 0.85)
        c.put(x, 16, "c", 0.55)
    c.moss(0.25, 1)


@piece("throne", 22, 38)
def _(c):
    c.box(3, 4, 18, 28, lo=0.24, hi=0.75)
    c.poly([(3, 4), (6, 0), (8, 4), (11, 0), (14, 4), (16, 0), (19, 4)], lo=0.4, hi=0.95)
    c.box(5, 8, 16, 21, "n", "red", lo=0.2, hi=0.7)
    c.box(1, 21, 20, 27, lo=0.5, hi=0.88)
    c.box(1, 27, 20, 37, lo=0.18, hi=0.5)
    c.box(0, 17, 3, 27, lo=0.3, hi=0.8)
    c.box(18, 17, 21, 27, lo=0.16, hi=0.5)
    c.put(10, 5, "c", 0.95)
    c.put(11, 5, "c", 0.8)
    c.put(10, 6, "c", 0.7)
    c.put(11, 6, "c", 0.5)
    c.moss(0.3, 2)


@piece("shelf", 26, 34)
def _(c):
    c.box(0, 1, 25, 33, "n", "wood", lo=0.1, hi=0.5)
    cols = ("red", "blue", "gold", "leaf", "purple", "cloth")
    for j, y in enumerate((4, 14, 24)):
        for x in range(2, 24):
            for yy in range(y, y + 8):
                c.put(x, yy, "n", 0.04, "wood")
        x = 2
        while x < 22:
            w = c.r.choice((2, 2, 3))
            if c.r.random() < 0.8:
                h = c.r.choice((6, 7, 5))
                c.box(x, y + 8 - h, x + w - 1, y + 7, "n", cols[c.r.randrange(6)], lo=0.3, hi=0.8)
            x += w
        c.line(0, y + 8, 25, y + 8, "n", 0.85, "wood")
    c.moss(0.3, 1)


@piece("kiln", 30, 32)
def _(c):
    c.ell(15, 17, 14, 14, lo=0.16, hi=0.88)
    c.box(1, 18, 28, 31, lo=0.18, hi=0.66, top=False)
    c.bricks(0, 4, 29, 31, 5, 8, 0.14)
    c.ell(15, 24, 6, 6.4, "n", "dark", lo=0, hi=0.3)
    c.ell(15, 26, 4, 3.6, "c", lo=0.4, hi=1)
    c.box(11, 0, 18, 6, lo=0.3, hi=0.8)
    c.moss(0.25, 2)


@piece("firepit", 26, 14)
def _(c):
    c.ell(13, 8, 10, 5, "n", "dark", lo=0.1, hi=0.5)
    for k in range(11):
        a = k * math.tau / 11
        c.ell(13 + math.cos(a) * 10.4, 8 + math.sin(a) * 4.6, 2.4, 2.2, noise=0.08)
    c.line(8, 9, 17, 6, "n", 0.35, "bark", 2)
    c.line(9, 5, 17, 9, "n", 0.55, "bark", 2)
    for x, y in ((12, 7), (13, 6), (14, 8)):
        c.put(x, y, "c", 0.85)


@piece("tent", 34, 28)
def _(c):
    c.poly([(17, 1), (33, 27), (1, 27)], "n", "cloth", shade=lambda u, w: 0.9 - 0.6 * u)
    c.poly([(17, 8), (23, 27), (12, 27)], "n", "dark", lo=0, hi=0.3)
    for k in range(3):
        c.line(16 - k * 5, 4 + k * 8, 12 - k * 5, 10 + k * 8, "n", 0.35, "cloth")
    c.poly([(24, 13), (29, 21), (25, 23), (22, 17)], "a", lo=0.4, hi=0.8)
    c.line(17, 0, 17, 5, "n", 0.5, "wood", only=False)
    c.line(26, 16, 28, 19, "n", 0.1, "cloth")


@piece("cart", 38, 26)
def _(c):
    c.box(5, 8, 34, 16, "n", "wood")
    for x in range(10, 34, 6):
        c.line(x, 9, x, 16, "n", 0.08, "wood")
    c.line(5, 12, 34, 12, "n", 0.12, "wood")
    for cx in (11, 30):
        for a in range(48):
            t = a * math.tau / 48
            c.put(cx + math.cos(t) * 6, 19 + math.sin(t) * 6, "n", 0.55 - 0.3 * math.cos(t - 0.8), "wood")
            c.put(cx + math.cos(t) * 5, 19 + math.sin(t) * 5, "n", 0.25, "wood")
        for a in range(6):
            t = a * math.pi / 3
            for r in range(5):
                c.put(cx + math.cos(t) * r, 19 + math.sin(t) * r, "n", 0.5, "wood")
        c.put(cx, 19, "n", 0.9, "iron")
    c.line(0, 21, 6, 13, "n", 0.6, "wood", 2, only=False)
    c.ell(17, 7, 5, 4, "n", "cloth")
    c.ell(26, 6, 4, 4, "a")
    c.moss(0.2, 1)


@piece("boat", 46, 30)
def _(c):
    c.poly([(0, 10), (45, 8), (40, 26), (8, 28)], "n", "wood", shade=lambda u, w: 0.8 - 0.3 * u - 0.35 * w)
    for y in (13, 17, 21):
        c.line(2, y, 44, y - 1, "n", 0.1, "wood")
    c.poly([(3, 10), (43, 8), (38, 13), (8, 14)], "n", "dark", lo=0.05, hi=0.3)
    c.box(21, 0, 23, 12, "n", "wood")
    c.poly([(24, 1), (35, 4), (30, 6), (34, 9), (24, 9)], "a", lo=0.3, hi=0.9)
    for x, y in ((15, 19), (16, 19), (16, 20), (17, 20), (31, 20), (32, 20), (32, 21)):
        c.put(x, y, "n", 0.02, "dark")
    c.ell(7, 27, 5, 2.6, "m")
    c.ell(39, 26, 6, 3, "m")


@piece("pot", 12, 15)
def _(c):
    c.ell(6, 9, 5.4, 5.4, "n", "clay")
    c.box(3, 2, 8, 4, "n", "clay")
    c.line(2, 8, 9, 8, "a", 0.8)
    c.line(3, 10, 8, 10, "n", 0.15, "clay")
    c.ell(6, 2.5, 2.4, 0.9, "n", "dark", lo=0.1, hi=0.3)


@piece("pots", 24, 18)
def _(c):
    for x, y, r in ((6, 11, 5.4), (17, 12, 5)):
        c.ell(x, y, r, r, "n", "clay")
        c.box(int(x) - 3, int(y - r) - 2, int(x) + 2, int(y - r) + 1, "n", "clay")
        c.line(int(x - r) + 1, int(y) - 1, int(x + r) - 2, int(y) - 1, "a", 0.8)
    c.poly([(9, 17), (13, 12), (15, 17)], "n", "clay")


# ================================================================ canlı izleri
@piece("nest", 34, 20)
def _(c):
    c.ell(17, 12, 16, 7.6, "n", "bark", lo=0.1, hi=0.7, noise=0.18)
    c.ell(17, 10, 11, 4.4, "n", "dark", lo=0.05, hi=0.4)
    for x, y in ((12, 9), (18, 8), (23, 10)):
        c.ell(x, y, 3.4, 4.2, "a", lo=0.35, hi=1)
        c.put(x - 1, y + 1, "c", 0.6)
        c.put(x + 1, y - 1, "c", 0.6)
    for k in range(16):
        a = k * 0.39 + 0.1
        c.line(17 + math.cos(a) * 12, 13 + math.sin(a) * 5, 17 + math.cos(a + 0.5) * 16, 13 + math.sin(a + 0.5) * 7, "n",
               c.r.uniform(0.3, 0.9), "wood", only=False)


@piece("hive", 26, 32)
def _(c):
    for i, (y, r) in enumerate(((6, 7), (12, 10), (18, 12), (24, 11.5), (28, 9))):
        c.ell(13, y, r, 4.6, "n", "gold", lo=0.12, hi=0.9)
    c.ell(13, 21, 3.4, 3.4, "n", "dark", lo=0, hi=0.3)
    c.ell(13, 27, 2.4, 1.6, "c", lo=0.5)
    c.moss(0.35, 2)


@piece("cocoon", 22, 36)
def _(c):
    c.ell(11, 20, 9, 14, "n", "cloth", lo=0.2, hi=1)
    for y in range(8, 33, 4):
        for x in range(2, 21):
            yy = y + round(2 * math.sin(x * 0.4))
            if c.has(x, yy):
                c.put(x, yy, "n", 0.3, "cloth")
    c.ell(11, 21, 3.6, 5, "c", lo=0.35, hi=0.9)
    for x0, x1 in ((11, 1), (11, 20), (10, 11)):
        c.line(x0, 7, x1, 0, "n", 0.85, "cloth", only=False)
    c.line(4, 30, 0, 35, "n", 0.7, "cloth", only=False)
    c.line(18, 30, 21, 35, "n", 0.6, "cloth", only=False)


@piece("skull", 44, 38)
def _(c):
    c.ell(22, 15, 18, 14.6, "n", "bone", lo=0.12, hi=0.95)
    c.poly([(10, 24), (34, 24), (31, 37), (13, 37)], "n", "bone", lo=0.14, hi=0.8)
    c.ell(14, 17, 5, 5.4, "n", "dark", lo=0, hi=0.35)
    c.ell(30, 17, 5, 5.4, "n", "dark", lo=0, hi=0.35)
    c.ell(14, 17, 1.7, 1.7, "c", lo=0.6)
    c.ell(30, 17, 1.7, 1.7, "c", lo=0.6)
    c.poly([(22, 20), (25, 27), (19, 27)], "n", "dark", lo=0, hi=0.2)
    for x in range(14, 32, 3):
        c.line(x, 30, x, 37, "n", 0.05, "bone")
    c.poly([(5, 8), (0, 0), (9, 4)], "n", "bone")
    c.poly([(39, 8), (43, 0), (35, 4)], "n", "bone", lo=0.1, hi=0.5)
    c.crack(28, 2, 8, "n", 0.1)
    c.moss(0.3, 3)
    for x in range(12, 33):
        if c.r.random() < 0.5:
            c.put(x, 3 + abs(x - 22) // 6, "a", 0.7)


@piece("ribs", 46, 30)
def _(c):
    for i, x0 in enumerate((3, 12, 21, 30)):
        h = (22, 28, 28, 22)[i]
        for k in range(h):
            t = k / float(h)
            x = x0 + 11 * math.sin(t * 2.2) ** 1.0
            for w in range(3 if t < 0.8 else 2):
                c.put(x + w, 29 - k, "n", (0.95, 0.66, 0.36)[w] - 0.2 * (1 - t), "bone")
    c.line(2, 28, 44, 28, "n", 0.5, "bone", only=False)
    c.line(2, 29, 44, 29, "n", 0.2, "bone", only=False)
    for x in range(4, 44, 5):
        c.ell(x, 28, 2.2, 1.8, "n", "bone")
    c.specks(12, "a", 0.7)


@piece("tusks", 34, 34)
def _(c):
    for s in (0, 1):
        for k in range(33):
            t = k / 33.0
            x = 6 + 9 * t ** 2 + 3 * math.sin(t * 3)
            w = 6 * (1 - t) + 1
            for q in range(int(w) + 1):
                xx = x + q
                c.put(xx if not s else 33 - xx, 33 - k, "n", (0.95 - 0.7 * q / max(1, w)) if not s else 0.35 + 0.5 * q / max(1, w), "bone")
    c.ell(7, 32, 7, 2.4, "m")
    c.ell(27, 32, 7, 2.4, "m")
    c.moss(0.1, 1)


@piece("fossil", 32, 26)
def _(c):
    c.poly([(2, 6), (10, 0), (26, 1), (31, 10), (29, 25), (3, 25), (0, 14)], lo=0.3, hi=0.8, noise=0.05)
    t = 0.0
    while t < 15:
        r = 1 + t * 0.66
        c.put(16 + math.cos(t) * r, 13 + math.sin(t) * r * 0.92, "n", 0.92, "bone")
        c.put(16 + math.cos(t) * (r + 0.9), 13 + math.sin(t) * (r + 0.9) * 0.92, "n", 0.35, "bone")
        t += 0.06
    c.crack(26, 3, 12)
    c.moss(0.3, 2)


@piece("mound", 28, 38)
def _(c):
    c.poly([(13, 0), (17, 4), (19, 12), (23, 20), (27, 37), (0, 37), (4, 22), (8, 14), (10, 5)], lo=0.2, hi=0.85, noise=0.08)
    for x, y in ((12, 10), (8, 20), (16, 18), (20, 28), (11, 29), (5, 33)):
        c.ell(x, y, 1.6, 2, "n", "dark", lo=0, hi=0.2)
    c.line(14, 4, 10, 35, v=0.12)
    c.line(17, 8, 22, 35, v=0.08)


# ================================================================ bitki ve doğa
@piece("stump", 30, 24)
def _(c):
    c.cyl(4, 8, 25, 21, "n", "bark")
    c.poly([(0, 23), (5, 15), (9, 23)], "n", "bark")
    c.poly([(21, 23), (25, 15), (29, 23)], "n", "bark", lo=0.1, hi=0.4)
    c.ell(15, 8, 11, 4.8, "n", "wood", lo=0.4, hi=0.95)
    for r in (2.5, 5.5, 8.5):
        for a in range(40):
            t = a * math.tau / 40
            c.put(15 + math.cos(t) * r, 8 + math.sin(t) * r * 0.42, "n", 0.35, "wood")
    c.ell(15, 17, 3, 3.6, "n", "dark", lo=0, hi=0.3)
    c.moss(0.35, 2)
    for x in (6, 7, 22, 23):
        c.put(x, 13, "a", 0.8)


@piece("bigtree", 64, 78)
def _(c):
    c.poly([(20, 30), (44, 30), (47, 62), (58, 77), (6, 77), (17, 62)], "n", "bark", shade=lambda u, w: 0.86 - 0.72 * u)
    for x0, x1 in ((24, 16), (30, 28), (36, 40), (41, 50)):
        c.line(x0, 32, x1, 76, "n", 0.08, "bark")
    c.ell(32, 65, 8, 13, "n", "dark", lo=0, hi=0.25, clip=lambda x, y: y < 78)
    c.ell(32, 68, 3.4, 5, "c", lo=0.3, hi=0.8)
    for x, y, r in ((12, 22, 12), (52, 22, 12), (32, 12, 15), (22, 30, 11), (43, 30, 11), (32, 25, 13)):
        c.ell(x, y, r, r * 0.82, "a", lo=0.08, hi=0.92, noise=0.09)
    c.specks(60, "a", 0.95, src="a")
    c.specks(60, "a", 0.12, src="a")


@piece("rootarch", 48, 36)
def _(c):
    for off, v in ((0, 0.8), (3, 0.55), (6, 0.3)):
        for a in range(0, 181):
            t = math.radians(a)
            x = 24 - math.cos(t) * (22 - off * 0.8)
            y = 35 - math.sin(t) * (32 - off)
            for w in range(4):
                c.put(x, y + w, "n", v + 0.12 - 0.09 * w, "bark")
    for x0, y0, x1, y1 in ((10, 14, 4, 35), (38, 14, 44, 35), (24, 5, 26, 14), (17, 7, 15, 17)):
        c.line(x0, y0, x1, y1, "n", 0.5, "bark", 2, only=False)
    c.moss(0.6, 3)
    for x in (12, 20, 29, 35):
        for k in range(c.r.randrange(4, 9)):
            c.put(x, 9 + k + abs(x - 24) // 3, "a", 0.8 - 0.06 * k)


@piece("bigshroom", 48, 52)
def _(c):
    c.cyl(17, 24, 30, 51, "n", "cloth")
    c.ell(24, 40, 5, 9, "n", "dark", lo=0, hi=0.25, clip=lambda x, y: y > 33)
    c.ell(24, 17, 23, 16, "a", lo=0.12, hi=0.95, clip=lambda x, y: y < 24)
    c.box(3, 22, 44, 25, "n", "cloth", lo=0.2, hi=0.6, top=False)
    for x, y, r in ((13, 11, 3.2), (26, 6, 3.6), (36, 14, 3), (20, 18, 2.2), (30, 18, 2)):
        c.ell(x, y, r, r * 0.8, "c", lo=0.6, hi=1)
    for x in range(5, 44, 3):
        c.line(x, 23, x, 25, "n", 0.12, "cloth")


@piece("bloom", 34, 44)
def _(c):
    c.cyl(15, 20, 18, 43, "n", "green")
    c.poly([(16, 34), (4, 26), (8, 38)], "n", "leaf")
    c.poly([(17, 38), (31, 30), (26, 41)], "n", "leaf", lo=0.1, hi=0.5)
    for k in range(8):
        a = k * math.pi / 4 + 0.2
        c.ell(17 + math.cos(a) * 9, 14 + math.sin(a) * 8, 6, 5.4, "a", lo=0.25, hi=1)
    c.ell(17, 14, 5, 4.6, "c", lo=0.4, hi=1)
    c.specks(8, "c", 0.35, src="c")


@piece("vines", 40, 36)
def _(c):
    c.box(1, 6, 5, 35, "n", "wood")
    c.box(34, 6, 38, 35, "n", "wood")
    c.box(0, 2, 39, 6, "n", "wood")
    for x in range(1, 39, 2):
        n = c.r.randrange(4, 20)
        for k in range(n):
            c.put(x + round(math.sin(k * 0.7 + x)), 5 + k, "n", 0.75 - 0.022 * k, "leaf")
        if c.r.random() < 0.5:
            c.ell(x, 6 + n, 1.8, 1.8, "a", lo=0.5)
    c.moss(0.7, 3)


@piece("crystal", 34, 40)
def _(c):
    c.ell(17, 36, 14, 4.4, "m")
    c.crystal(8, 36, 6, 17, -3)
    c.crystal(27, 36, 6, 20, 4)
    c.crystal(22, 37, 7, 26, 2)
    c.crystal(14, 38, 9, 37, -1)


@piece("spire", 26, 46)
def _(c):
    c.poly([(12, 0), (16, 8), (18, 20), (22, 34), (25, 45), (1, 45), (5, 32), (8, 18), (10, 8)], shade=lambda u, w: 0.92 - 0.7 * u, noise=0.05)
    c.line(12, 4, 9, 44, v=0.98)
    c.line(15, 10, 18, 44, v=0.12)
    c.poly([(3, 45), (5, 36), (8, 45)], shade=lambda u, w: 0.9 - 0.6 * u)
    c.moss(0.6, 4)


@piece("columns", 36, 34)
def _(c):
    for x, h in ((2, 14), (8, 22), (14, 31), (20, 26), (26, 18), (5, 9), (17, 12), (23, 8)):
        y = 33 - h
        c.cyl(x, y, x + 6, 33, noise=0.02)
        for dx in range(7):
            for dy in range(3):
                if not (dx in (0, 6) and dy != 1):
                    c.put(x + dx, y - 1 + dy, "m", 0.9 - 0.03 * dx)
    c.specks(10, "c", 0.6)


@piece("geyser", 36, 20)
def _(c):
    c.poly([(9, 3), (26, 3), (35, 19), (0, 19)], lo=0.24, hi=0.85, noise=0.06)
    c.ell(17.5, 4, 9, 3, lo=0.6, hi=0.98)
    c.ell(17.5, 4.4, 6.4, 1.8, "c", lo=0.3, hi=0.9)
    for y in (9, 13, 17):
        c.line(18 - y, y, 18 + y, y, "a", 0.6)
        c.line(18 - y, y + 1, 18 + y, y + 1, v=0.2)


@piece("coral", 38, 36)
def _(c):
    def br(x, y, a, n, w):
        for k in range(n):
            x += math.cos(a)
            y -= math.sin(a)
            for q in range(w):
                c.put(x + q, y, "a", 0.9 - 0.5 * q / max(1, w) - 0.1 * (k % 3 == 0))
        if n > 4:
            br(x, y, a + 0.5, int(n * 0.68), max(1, w - 1))
            br(x, y, a - 0.55, int(n * 0.62), max(1, w - 1))
        else:
            c.ell(x + 1, y, 1.8, 1.6, "c", lo=0.6)
    br(18, 34, math.pi / 2, 10, 4)
    br(15, 34, 2.2, 8, 3)
    br(22, 34, 0.95, 8, 3)
    c.ell(19, 34, 10, 2.8, "m")


@piece("shell", 34, 28)
def _(c):
    c.poly([(17, 27), (1, 13), (3, 6), (9, 1), (17, 0), (25, 1), (31, 6), (33, 13)], "a",
           shade=lambda u, w: 0.98 - 0.4 * u - 0.2 * w)
    for k in range(-4, 5):
        a = math.pi / 2 + k * 0.33
        for r in range(4, 27):
            x, y = 17 + math.cos(a) * r, 26 - math.sin(a) * r
            if c.has(int(x), int(y)):
                c.put(x, y, "a", 0.3)
    for r, v in ((14, 0.55), (21, 0.62)):
        for q in range(120):
            a = q * math.pi / 120
            x, y = 17 + math.cos(a) * r, 26 - math.sin(a) * r
            if c.has(int(x), int(y)) and q % 2:
                c.put(x, y, "a", v)
    c.ell(17, 25, 6, 2.6, "a", lo=0.3)
    c.ell(17, 20, 3, 3, "c", lo=0.6, hi=1)


@piece("star", 36, 40)
def _(c):
    c.ell(18, 36, 12, 4, "m")
    c.poly([(18, 0), (22, 12), (35, 15), (24, 22), (27, 36), (18, 28), (9, 36), (12, 22), (1, 15), (14, 12)], "c", lo=0.3, hi=1)
    c.line(18, 2, 18, 28, "c", 0.99)
    c.line(3, 15, 18, 19, "c", 0.95)
    c.line(33, 15, 18, 19, "c", 0.25)
    c.line(26, 34, 18, 19, "c", 0.2)


@piece("rune", 18, 30)
def _(c):
    c.poly([(5, 0), (13, 1), (17, 8), (16, 29), (1, 29), (0, 9)], lo=0.22, hi=0.85, noise=0.05)
    for x, y in ((8, 6), (9, 6), (6, 9), (8, 9), (11, 9), (8, 12), (9, 12), (7, 13), (10, 13), (6, 16), (11, 16), (8, 18), (9, 18), (8, 21), (9, 22)):
        c.put(x, y, "c", 0.9)
        c.put(x, y + 1, "c", 0.6)
    c.crack(13, 3, 9)
    c.moss(0.35, 2)


@piece("dolmen", 46, 32)
def _(c):
    c.poly([(5, 12), (13, 12), (14, 31), (3, 31)], lo=0.2, hi=0.75)
    c.poly([(33, 12), (41, 12), (43, 31), (32, 31)], lo=0.12, hi=0.6)
    c.poly([(14, 14), (32, 14), (32, 27), (14, 27)], "n", "dark", lo=0.02, hi=0.25)
    c.poly([(1, 5), (8, 0), (38, 1), (45, 7), (43, 13), (3, 14)], lo=0.35, hi=0.95, noise=0.05)
    c.ell(23, 24, 3, 2.6, "c", lo=0.4)
    c.moss(0.55, 3)


# ================================================================ eşya ve düzenek
@piece("lantern", 12, 34)
def _(c):
    c.box(5, 8, 7, 33, "n", "iron")
    c.box(2, 31, 10, 33, "n", "iron")
    c.box(2, 3, 9, 12, "n", "iron")
    c.box(4, 5, 7, 10, "c", lo=0.6, hi=1, top=False)
    c.poly([(1, 3), (5, 0), (7, 0), (11, 3)], "n", "iron")


@piece("flags", 40, 34)
def _(c):
    c.box(1, 2, 3, 33, "n", "wood")
    c.box(36, 2, 38, 33, "n", "wood")
    for k in range(34):
        y = 5 + int(7 * math.sin(k / 33.0 * math.pi))
        c.put(3 + k, y, "n", 0.5, "cloth")
        i = k // 6
        if k % 6 < 5:
            for q in range(1, 7 - abs(k % 6 - 2)):
                c.put(3 + k, y + q, ("a", "n", "c")[i % 3], 0.8 - 0.07 * q, "cloth" if i % 3 == 1 else None)


@piece("cage", 26, 32)
def _(c):
    for x in range(2, 24):
        for y in range(6, 28):
            c.put(x, y, "n", 0.04, "dark")
    c.ell(13, 23, 5, 4, "n", "bone")
    c.put(11, 22, "n", 0.02, "dark")
    c.put(14, 22, "n", 0.02, "dark")
    for x in (2, 7, 12, 17, 22):
        c.box(x, 5, x + 1, 28, "n", "iron", top=False)
    c.box(0, 26, 25, 30, "n", "iron")
    c.box(0, 3, 25, 6, "n", "iron")
    c.box(11, 0, 14, 3, "n", "iron")
    c.moss(0.3, 2)


@piece("orrery", 34, 38)
def _(c):
    c.box(9, 32, 24, 37, lo=0.24, hi=0.66)
    c.cyl(15, 20, 18, 31, "n", "gold")
    for rx, ry, rot in ((15, 6, 0.0), (13, 13, 0.0), (15, 5, 1.1)):
        for a in range(90):
            t = a * math.tau / 90
            x, y = math.cos(t) * rx, math.sin(t) * ry
            c.put(17 + x * math.cos(rot) - y * math.sin(rot), 15 + x * math.sin(rot) + y * math.cos(rot), "n",
                  0.65 - 0.3 * math.cos(t - 0.6), "gold")
    c.ell(17, 15, 4.4, 4.4, "c", lo=0.4, hi=1)
    c.ell(30, 13, 2.2, 2.2, "a", lo=0.3)
    c.ell(7, 22, 1.9, 1.9, "a", lo=0.3)


@piece("fountain", 40, 34)
def _(c):
    c.ell(20, 26, 19, 7.4, lo=0.2, hi=0.55)
    c.ell(20, 23, 19, 6.6, lo=0.5, hi=0.95)
    c.ell(20, 23.4, 15.6, 4.8, "c", lo=0.3, hi=0.8)
    c.cyl(17, 9, 22, 23)
    c.ell(20, 10, 9, 3, lo=0.5, hi=0.95)
    c.ell(20, 9.6, 6.6, 1.7, "c", lo=0.5, hi=0.95)
    c.cyl(18, 2, 21, 8)
    c.ell(20, 2, 2.4, 2.2)
    for x in (13, 27):
        c.line(x, 12, x, 21, "c", 0.9, only=False)
    c.moss(0.25, 2)


@piece("idol", 18, 28)
def _(c):
    c.box(1, 22, 16, 27, lo=0.24, hi=0.62)
    c.ell(9, 15, 6, 7, "n", "gold")
    c.ell(9, 6, 5, 5, "n", "gold")
    c.put(7, 6, "c", 0.95)
    c.put(11, 6, "c", 0.95)
    c.line(7, 9, 11, 9, "n", 0.05, "gold")
    c.poly([(2, 3), (5, 0), (6, 4)], "n", "gold")
    c.poly([(16, 3), (13, 0), (12, 4)], "n", "gold", lo=0.1, hi=0.5)
    c.line(5, 14, 13, 14, "n", 0.15, "gold")
    c.put(9, 16, "c", 0.9)


@piece("lens", 24, 36)
def _(c):
    c.box(7, 30, 16, 35, lo=0.24, hi=0.62)
    c.box(10, 22, 13, 30, "n", "iron")
    c.ell(12, 12, 11, 11.6, "n", "gold", lo=0.2)
    c.ell(12, 12, 8, 8.6, "c", lo=0.45, hi=1)
    c.line(7, 15, 13, 6, "c", 1.0)
    c.line(8, 17, 16, 6, "c", 1.0)


@piece("webpost", 36, 34)
def _(c):
    c.box(1, 3, 4, 33, "n", "bark")
    c.box(31, 3, 34, 33, "n", "bark")
    cx, cy = 18, 16
    for k in range(10):
        a = k * math.tau / 10
        c.line(cx, cy, cx + math.cos(a) * 14, cy + math.sin(a) * 14, "n", 0.8, "cloth", only=False)
    for r in (4, 8, 12):
        for k in range(10):
            a, b = k * math.tau / 10, (k + 1) * math.tau / 10
            c.line(cx + math.cos(a) * r, cy + math.sin(a) * r, cx + math.cos(b) * r, cy + math.sin(b) * r, "n", 0.95, "cloth", only=False)
    c.ell(22, 20, 2.6, 2.2, "c", lo=0.4)


@piece("gears", 38, 34)
def _(c):
    def gear(cx, cy, r, rp):
        for y in range(int(cy - r - 3), int(cy + r + 4)):
            for x in range(int(cx - r - 3), int(cx + r + 4)):
                d, a = math.hypot(x - cx, y - cy), math.atan2(y - cy, x - cx)
                rr = r + (2.4 if math.cos(a * 8) > 0.1 else 0)
                if d < rr and d > r * 0.24:
                    c.put(x, y, "n", 0.62 - 0.32 * math.cos(a - 0.7) + (0.12 if d > r - 1.4 else -0.12 if d < r * 0.45 else 0), rp)
    gear(13, 20, 10, "iron")
    gear(28, 11, 7, "gold")
    gear(29, 27, 5, "iron")
    c.ell(18, 32, 16, 2.4, "m")
    c.specks(14, "a", 0.6)


@piece("hourglass", 20, 34)
def _(c):
    c.box(0, 0, 19, 4, "n", "wood")
    c.box(0, 29, 19, 33, "n", "wood")
    c.box(1, 4, 2, 29, "n", "gold", top=False)
    c.box(17, 4, 18, 29, "n", "gold", top=False)
    c.poly([(4, 5), (16, 5), (11, 17), (16, 29), (4, 29), (9, 17)], "n", "water", lo=0.7, hi=1)
    c.poly([(7, 9), (13, 9), (10, 17)], "c", lo=0.5, hi=0.95)
    c.poly([(10, 22), (15, 29), (5, 29)], "c", lo=0.4, hi=0.95)
    c.line(9, 17, 9, 24, "c", 0.9)


@piece("anchor", 26, 32)
def _(c):
    c.box(11, 6, 14, 28, "n", "iron")
    c.box(5, 9, 20, 11, "n", "iron")
    for a in range(28):
        t = a * math.tau / 28
        c.put(12.5 + math.cos(t) * 3, 3 + math.sin(t) * 3, "n", 0.6, "iron")
    for a in range(0, 181, 3):
        t = math.radians(a)
        for w in range(3):
            c.put(12.5 - math.cos(t) * (11 - w), 20 + math.sin(t) * (10 - w), "n", 0.7 - 0.2 * w, "iron")
    c.poly([(0, 16), (5, 20), (0, 23)], "n", "iron")
    c.poly([(25, 16), (20, 20), (25, 23)], "n", "iron", lo=0.1, hi=0.5)
    c.ell(13, 30, 12, 2.4, "m")
    c.specks(16, "a", 0.6)


@piece("monolith", 30, 48)
def _(c):
    c.poly([(8, 0), (22, 3), (28, 14), (26, 47), (3, 47), (0, 16)], lo=0.18, hi=0.85, noise=0.05)
    c.line(9, 3, 5, 46, v=0.95)
    for a in range(60):
        t = a * math.tau / 60
        c.put(14 + math.cos(t) * 7, 18 + math.sin(t) * 7, "c", 0.85)
        c.put(14 + math.cos(t) * 3, 18 + math.sin(t) * 3, "c", 0.7)
    for y in range(28, 42, 3):
        c.line(10, y, 18, y, "c", 0.6 if y % 2 else 0.85)
    c.crack(20, 5, 14)
    c.moss(0.5, 4)


@piece("wreckship", 72, 52)
def _(c):
    c.poly([(2, 20), (70, 16), (62, 46), (14, 50)], "n", "wood", shade=lambda u, w: 0.78 - 0.32 * u - 0.36 * w)
    for y in (26, 32, 38, 44):
        c.line(4, y, 68, y - 3, "n", 0.08, "wood")
    c.poly([(4, 21), (68, 17), (60, 24), (14, 27)], "n", "dark", lo=0.03, hi=0.25)
    c.box(30, 0, 33, 24, "n", "wood")
    c.line(16, 8, 46, 4, "n", 0.5, "wood", 2, only=False)
    c.poly([(18, 9), (44, 6), (40, 16), (34, 14), (28, 19), (21, 17)], "a", lo=0.2, hi=0.85)
    c.poly([(42, 30), (52, 28), (54, 38), (46, 42), (40, 37)], "n", "dark", lo=0, hi=0.2)
    c.line(43, 31, 53, 36, "n", 0.4, "wood")
    c.poly([(66, 17), (71, 8), (70, 20)], "n", "gold")
    for x, y in ((12, 48), (30, 50), (52, 48), (64, 45)):
        c.ell(x, y, 7, 2.8, "m")
    c.specks(26, "a", 0.5)


# ================================================================ tapınak düzenekleri ve su altı
@piece("brazier", 16, 24)
def _(c):
    c.box(5, 13, 10, 23, lo=0.24, hi=0.7)
    c.box(3, 21, 12, 23, lo=0.24, hi=0.6)
    c.poly([(0, 7), (15, 7), (12, 14), (3, 14)], "n", "iron")
    c.ell(7.5, 7.5, 6.6, 2.2, "n", "dark", lo=0.1, hi=0.5)


@piece("brazier_on", 16, 32)
def _(c):
    c.box(5, 21, 10, 31, lo=0.24, hi=0.7)
    c.box(3, 29, 12, 31, lo=0.24, hi=0.6)
    c.poly([(0, 15), (15, 15), (12, 22), (3, 22)], "n", "iron")
    c.poly([(2, 16), (4, 8), (6, 11), (8, 1), (10, 10), (12, 7), (13, 16)], "n", "fire", shade=lambda u, w: 0.25 + 0.6 * w)
    c.poly([(5, 16), (7, 8), (10, 16)], "n", "fire", lo=0.85, hi=1)


@piece("lever", 14, 22)
def _(c):
    c.box(1, 15, 12, 21, lo=0.24, hi=0.7)
    c.line(6, 15, 2, 4, "n", 0.6, "wood", 2, only=False)
    c.ell(2.5, 3, 2.4, 2.4, "n", "iron")


@piece("lever_on", 14, 22)
def _(c):
    c.box(1, 15, 12, 21, lo=0.24, hi=0.7)
    c.line(6, 15, 10, 4, "n", 0.6, "wood", 2, only=False)
    c.ell(11, 3, 2.4, 2.4, "c", lo=0.6)
    c.line(4, 18, 9, 18, "c", 0.9)


@piece("plate", 16, 16)
def _(c):
    c.box(1, 2, 14, 14, lo=0.42, hi=0.72)
    c.box(3, 4, 12, 11, lo=0.6, hi=0.86)
    for x, y in ((7, 6), (8, 6), (6, 7), (9, 7), (7, 8), (8, 8), (7, 9)):
        c.put(x, y, "m", 0.2)


@piece("plate_on", 16, 16)
def _(c):
    c.box(1, 3, 14, 14, lo=0.3, hi=0.55)
    c.box(3, 5, 12, 12, lo=0.36, hi=0.5, top=False)
    for x, y in ((7, 7), (8, 7), (6, 8), (9, 8), (7, 9), (8, 9), (7, 10), (5, 6), (10, 6), (5, 11), (10, 11)):
        c.put(x, y, "c", 0.95)


@piece("pushstone", 16, 24)
def _(c):
    c.box(0, 11, 15, 23, lo=0.2, hi=0.62)
    c.box(0, 0, 15, 11, lo=0.62, hi=0.86)
    for x, y in ((7, 3), (8, 3), (5, 5), (10, 5), (7, 7), (8, 7), (7, 5), (8, 5), (4, 16), (11, 16), (7, 15), (8, 15), (7, 18), (8, 18)):
        c.put(x, y, "c", 0.85)


for _n, _v in (("r", (1, 0)), ("d", (0, 1)), ("l", (-1, 0)), ("u", (0, -1))):
    @piece("mirror_" + _n, 18, 28)
    def _(c, v=_v):
        c.box(4, 22, 13, 27, lo=0.24, hi=0.66)
        c.box(7, 17, 10, 22, "n", "gold")
        if v[0]:
            c.ell(9, 10, 5, 9, "n", "gold", lo=0.2)
            c.ell(9 + 2 * v[0], 10, 3.6, 7.4, "c", lo=0.45, hi=1)
            c.line(8 + 2 * v[0], 13, 10 + 2 * v[0], 6, "c", 1.0)
        else:
            c.ell(9, 10, 8, 8.6, "n", "gold", lo=0.2)
            c.ell(9, 10, 5.6, 6.2, "c" if v[1] > 0 else "n", None if v[1] > 0 else "wood", lo=0.4, hi=1 if v[1] > 0 else 0.6)
            if v[1] > 0:
                c.line(6, 12, 11, 5, "c", 1.0)


@piece("receiver", 18, 34)
def _(c):
    c.box(2, 26, 15, 33, lo=0.24, hi=0.66)
    c.poly([(4, 26), (7, 14), (11, 14), (14, 26)], lo=0.2, hi=0.8)
    c.crystal(9, 15, 7, 15, 0, "n", "iron")


@piece("receiver_on", 18, 34)
def _(c):
    c.box(2, 26, 15, 33, lo=0.24, hi=0.66)
    c.poly([(4, 26), (7, 14), (11, 14), (14, 26)], lo=0.2, hi=0.8)
    c.crystal(9, 15, 7, 15, 0, "c")


@piece("tdoor", 16, 32)
def _(c):
    c.box(0, 4, 15, 31, lo=0.26, hi=0.62)
    c.box(0, 0, 15, 5, lo=0.6, hi=0.9)
    c.line(7, 6, 7, 31, v=0.05)
    c.line(8, 6, 8, 31, v=0.8)
    for y in (10, 20):
        c.line(1, y, 14, y, "n", 0.6, "iron")
        c.line(1, y + 1, 14, y + 1, "n", 0.2, "iron")
    c.ell(8, 15.5, 3.4, 3.4, "c", lo=0.4)


@piece("tdoor_lock", 16, 32)
def _(c):
    P["tdoor"][2](c)
    c.box(4, 11, 11, 19, "n", "gold")
    c.put(7, 14, "n", 0.02, "dark")
    c.put(8, 14, "n", 0.02, "dark")
    c.put(7, 15, "n", 0.02, "dark")
    c.put(8, 16, "n", 0.02, "dark")


@piece("vent", 16, 16)
def _(c):
    c.box(1, 2, 14, 14, lo=0.3, hi=0.6)
    for y in (4, 7, 10):
        c.line(3, y, 12, y, "n", 0.03, "dark")
        c.line(3, y + 1, 12, y + 1, "n", 0.02, "dark")


@piece("spikes", 16, 20)
def _(c):
    c.box(1, 14, 14, 19, lo=0.3, hi=0.5)
    for x in (2, 6, 10):
        c.poly([(x + 1.5, 1), (x + 4, 15), (x, 15)], "n", "iron", shade=lambda u, w: 0.95 - 0.7 * u)
    for x in (4, 8, 12):
        c.poly([(x + 1.5, 6), (x + 3.4, 18), (x, 18)], "n", "iron", shade=lambda u, w: 0.9 - 0.7 * u)


@piece("clam", 26, 18)
def _(c):
    c.ell(13, 12, 12, 5.4, "a", lo=0.15, hi=0.7)
    c.ell(13, 6, 12, 6, "a", lo=0.3, hi=1)
    c.ell(13, 9.6, 9, 2.6, "n", "dark", lo=0.05, hi=0.35)
    c.ell(13, 9, 2.8, 2.6, "c", lo=0.7, hi=1)
    for x in range(3, 24, 3):
        c.line(x, 2 + abs(x - 13) // 4, x, 6, "a", 0.3)


@piece("sunkchest", 24, 20)
def _(c):
    c.box(2, 8, 21, 18, "n", "wood", lo=0.1, hi=0.6)
    c.ell(12, 8, 10, 6.4, "n", "wood", lo=0.25, hi=0.85, clip=lambda x, y: y < 9)
    for x in (5, 17):
        c.line(x, 3, x, 18, "n", 0.75, "gold", 2)
    c.box(10, 8, 13, 12, "n", "gold")
    c.moss(0.6, 3)
    for x, y in ((3, 14), (4, 15), (20, 12), (19, 13), (8, 16)):
        c.put(x, y, "a", 0.8)


@piece("mooring", 20, 32)
def _(c):
    c.cyl(4, 6, 13, 31, "n", "bark")
    c.ell(9, 6, 5, 2.4, "n", "wood", lo=0.5)
    c.box(3, 14, 14, 16, "n", "cloth")
    c.moss(0.3, 2)


# ================================================================ küçük yan parçalar
@piece("crate", 16, 17)
def _(c):
    c.box(0, 4, 15, 16, "n", "wood", lo=0.2, hi=0.62)
    c.box(0, 0, 15, 4, "n", "wood", lo=0.62, hi=0.86)
    for y in (4, 10, 16):
        c.line(0, y, 15, y, "n", 0.12, "wood")
    c.line(1, 5, 14, 15, "n", 0.8, "wood", 2)
    for x in (0, 14):
        c.line(x, 4, x, 16, "n", 0.55, "iron", 2)
    c.moss(0.2, 2)


@piece("flower", 16, 15)
def _(c):
    for x, y in ((3, 11), (6, 12), (9, 11), (12, 12), (7, 9)):            # yaprak öbeği
        c.ell(x, y, 2.8, 2.2, "n", "leaf", lo=0.35, hi=0.85)
    for x, y in ((4, 4), (11, 3), (8, 8)):
        c.ell(x + 0.5, y + 0.5, 3.1, 2.9, "n", "cloth", lo=0.6, hi=1)
        for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1)):
            c.put(x + dx, y + dy, "c", 0.9 - 0.2 * dy)


@piece("shroomlet", 18, 15)
def _(c):
    for x, y, r in ((5, 6, 4.6), (13, 9, 3.4)):
        c.box(x - 1, y, x + 1, 14, "n", "bone")
        c.ell(x + 0.5, y, r, r * 0.8, "a", lo=0.25, hi=0.95, clip=lambda a, b, y=y: b <= y)
        c.put(x - 1, y - 2, "c", 0.95)
        c.put(x + 2, y - 1, "c", 0.85)


@piece("leaf", 20, 9)
def _(c):
    for k in range(16):
        x, y = 1 + (k * 7) % 17, 7 - (k * 5) % 6 * (1 - abs((k * 7) % 17 - 8) / 12.0)
        c.poly([(x, y), (x + 3, y - 1), (x + 4, y + 1), (x + 1, y + 2)], "a", lo=0.2 + 0.05 * (k % 6), hi=0.95)


@piece("ice", 22, 20)
def _(c):
    c.crystal(5, 19, 5, 11, -2, "a")
    c.crystal(17, 19, 5, 9, 2, "a")
    c.crystal(11, 19, 7, 18, 0, "c")


@piece("salt", 20, 15)
def _(c):
    c.poly([(2, 6), (8, 3), (12, 7), (11, 14), (2, 14)], "a", lo=0.4, hi=1)
    c.poly([(10, 2), (16, 1), (19, 6), (18, 14), (11, 14)], "a", lo=0.3, hi=0.95)
    c.line(8, 4, 8, 13, "c", 0.6)
    c.line(15, 2, 15, 13, "c", 0.5)


@piece("ember", 18, 12)
def _(c):
    for x, y, r in ((5, 8, 3.8), (12, 8, 4.2), (9, 5, 3)):
        c.ell(x, y, r, r * 0.8, "n", "dark", lo=0.2, hi=0.9)
    for x, y in ((4, 8), (5, 9), (6, 8), (11, 7), (12, 8), (13, 8), (12, 9), (9, 4), (10, 5)):
        c.put(x, y, "c", 0.85)


@piece("glow", 14, 20)
def _(c):
    c.box(3, 16, 10, 19, lo=0.3, hi=0.7)
    c.cyl(5, 11, 8, 15)
    c.ell(7, 6, 5.4, 5.4, "c", lo=0.4, hi=1)
    c.put(5, 4, "c", 1.0)


@piece("bone", 20, 11)
def _(c):
    c.line(3, 8, 16, 3, "n", 0.8, "bone", 2, only=False)
    c.line(4, 3, 15, 8, "n", 0.6, "bone", 2, only=False)
    for x, y in ((2, 8), (3, 9), (16, 2), (18, 3), (3, 2), (4, 4), (16, 8), (17, 9)):
        c.ell(x, y, 1.7, 1.7, "n", "bone", lo=0.5)


# ================================================================ büyük yapıların duvarları, sandıklar, muhafız
@piece("barkwall", 16, 28)
def _(c):
    for x in range(16):
        for y in range(28):
            g = math.sin(x * 1.35) * 0.5 + 0.5
            v = (0.62 + 0.18 * g if y < 14 else 0.3 + 0.22 * g) + c.r.uniform(-0.06, 0.06)
            c.put(x, y, "n", v, "bark")
    for x in range(16):
        c.put(x, 14, "n", 0.86, "bark")
        c.put(x, 15, "n", 0.1, "bark")
    c.ell(8, 7, 4.6, 4, "n", "bark", lo=0.4, hi=0.8)
    c.ell(8, 7, 2.6, 2.2, "n", "wood", lo=0.4, hi=0.8)
    for x, y in ((1, 1), (2, 2), (3, 1), (13, 3), (14, 4), (2, 12), (12, 12), (4, 17), (5, 18), (11, 21), (11, 22)):
        c.put(x, y, "a", 0.75)


@piece("stemwall", 16, 28)
def _(c):
    for x in range(16):
        for y in range(28):
            g = abs((x % 5) - 2) / 2.0
            c.put(x, y, "n", (0.82 - 0.12 * g if y < 14 else 0.56 - 0.2 * g) + c.r.uniform(-0.04, 0.04), "bone")
    for x in range(16):
        c.put(x, 14, "n", 0.98, "bone")
        c.put(x, 15, "n", 0.2, "bone")
    for x, y in ((3, 4), (4, 4), (3, 5), (11, 9), (12, 9), (7, 20), (8, 20), (8, 21), (13, 18)):
        c.put(x, y, "a", 0.8)


@piece("rockwall", 16, 28)
def _(c):
    c.box(0, 0, 15, 27, lo=0.16, hi=0.4, noise=0.05)
    for x, y, r in ((4, 4, 4.6), (12, 3, 4.4), (8, 10, 5), (1, 11, 3.4), (14, 11, 3.4)):
        c.ell(x, y, r, r * 0.86, lo=0.36, hi=0.86, noise=0.05)
    for x, y, r in ((4, 20, 4.4), (12, 21, 4.6), (8, 26, 4)):
        c.ell(x, y, r, r, lo=0.1, hi=0.5, noise=0.05)
    c.moss(0.3, 2)


@piece("crystwall", 16, 28)
def _(c):
    c.box(0, 12, 15, 27, "c", lo=0.24, hi=0.5)
    c.box(0, 0, 15, 12, "c", lo=0.5, hi=0.8)
    c.poly([(0, 12), (5, 0), (9, 12), (7, 27), (1, 27)], "c", shade=lambda u, w: 0.92 - 0.5 * u - 0.24 * w)
    c.poly([(8, 12), (12, 2), (15, 12), (15, 27), (9, 27)], "c", shade=lambda u, w: 0.86 - 0.5 * u - 0.24 * w)
    c.line(3, 5, 3, 24, "c", 0.98)
    c.line(11, 7, 11, 22, "c", 0.94)


@piece("tchest", 20, 17)                         # tuzaklı sandık: kilidinin altında ince bir iğne, kapağı hafif aralık
def _(c):
    c.box(0, 8, 19, 16, "n", "wood", lo=0.1, hi=0.56)
    c.box(0, 1, 19, 6, "n", "wood", lo=0.34, hi=0.76)
    for x in range(1, 19):
        c.put(x, 7, "n", (30, 12, 18))
    for x in (2, 16):
        c.line(x, 1, x, 16, "n", 0.5, "iron", 2)
    c.box(8, 6, 11, 11, "n", "iron")
    c.put(9, 8, "n", (230, 60, 50))
    c.put(10, 8, "n", (150, 30, 34))
    c.put(9, 12, "n", (230, 240, 250))
    c.put(9, 13, "n", (170, 180, 200))


@piece("goldchest", 26, 22)
def _(c):
    c.box(1, 10, 24, 21, "n", "red", lo=0.1, hi=0.62)
    c.ell(12.5, 10, 12, 8.6, "n", "red", lo=0.3, hi=0.9, clip=lambda x, y: y < 10)
    for x in (3, 12, 20):
        c.line(x, 2 if x == 12 else 5, x, 21, "n", 0.75, "gold", 2)
    c.line(1, 10, 24, 10, "n", 0.8, "gold")
    c.line(1, 21, 24, 21, "n", 0.45, "gold")
    c.box(10, 8, 15, 14, "n", "gold")
    c.put(12, 11, "c", 0.95)
    c.put(13, 11, "c", 0.8)
    c.put(12, 12, "c", 0.6)


@piece("goldchest_open", 26, 24)
def _(c):
    c.box(1, 12, 24, 23, "n", "red", lo=0.1, hi=0.62)
    c.box(1, 2, 24, 8, "n", "red", lo=0.1, hi=0.4)
    c.box(2, 9, 23, 12, "n", "dark")
    for x in (3, 20):
        c.line(x, 2, x, 23, "n", 0.75, "gold", 2)
    c.line(1, 12, 24, 12, "n", 0.8, "gold")
    c.line(1, 23, 24, 23, "n", 0.45, "gold")


def _guard(c, f):
    """Tapınak Muhafızı: biyom taşından gövde, göğsünde ışık."""
    s = 1 if f else 0
    c.box(6, 27 - s, 11, 35, lo=0.18, hi=0.56)
    c.box(17, 27 - 1 + s, 22, 35 - s * 2, lo=0.14, hi=0.5)
    c.ell(14, 19, 9.4, 9.4, lo=0.16, hi=0.94)
    c.ell(3.6, 18 + s, 3.8, 4.4, lo=0.2, hi=0.9)
    c.ell(24.4, 18 - s, 3.8, 4.4, lo=0.14, hi=0.8)
    c.box(1, 21 + s, 6, 28 + s, lo=0.2, hi=0.66)
    c.box(22, 21 - s, 27, 28 - s, lo=0.16, hi=0.56)
    c.poly([(7, 11), (9, 2), (19, 2), (21, 11)], shade=lambda u, w: 0.92 - 0.5 * u - 0.12 * w)
    c.box(8, 5, 20, 7, "n", "dark", lo=0.05, hi=0.4)
    for x in (10, 11, 16, 17):
        c.put(x, 6, "c", 0.98)
    for x, y in ((14, 0), (13, 1), (14, 1), (15, 1), (14, 2)):
        c.put(x, y, "c", 0.8)
    for x, y in ((14, 14), (13, 15), (14, 15), (15, 15), (12, 16), (13, 16), (14, 16), (15, 16), (16, 16), (13, 17), (14, 17), (15, 17), (14, 18)):
        c.put(x, y, "c", 0.95 - 0.05 * (y - 14))
    c.line(7, 20, 21, 20, v=0.14)
    c.line(10, 25, 18, 25, v=0.12)
    c.moss(0.5, 3)
    c.crack(18, 12, 7)


@piece("guard", 28, 36)
def _(c):
    _guard(c, 0)


@piece("guard_1", 28, 36)
def _(c):
    _guard(c, 1)


@piece("glyphstone", 26, 26)                     # bulmaca yazıtı
def _(c):
    c.box(2, 21, 23, 25, lo=0.24, hi=0.62)
    c.poly([(3, 2), (22, 2), (21, 21), (4, 21)], shade=lambda u, w: 0.86 - 0.5 * u - 0.1 * w)
    c.box(6, 5, 19, 17, "n", "dark", lo=0.1, hi=0.4)
    for x, y in ((8, 7), (9, 7), (8, 8), (12, 7), (13, 7), (16, 8), (17, 7), (9, 11), (10, 12), (13, 11), (14, 11), (17, 11), (8, 15), (11, 15), (12, 15), (16, 15)):
        c.put(x, y, "c", 0.9)
    c.moss(0.3, 2)


# ================================================================ Sefer Modu
def _legs(c, x0, x1, y0, y1):
    for x in (x0, x1):
        c.box(x, y0, x + 2, y1, "n", "wood", lo=0.15, hi=0.6, top=False)


@piece("sfboard", 34, 36)                        # Görev Panosu
def _(c):
    _legs(c, 4, 27, 20, 35)
    c.box(1, 6, 32, 25, "n", "wood", lo=0.12, hi=0.5)
    c.box(3, 8, 30, 23, "n", "bark", lo=0.3, hi=0.62)
    c.poly([(16, 0), (34, 7), (0, 7)], "n", "wood", shade=lambda u, w: 0.92 - 0.55 * u)
    for x, y, w, h, r in ((5, 9, 6, 8, "cloth"), (13, 10, 7, 9, "bone"), (22, 9, 7, 6, "cloth"), (22, 17, 6, 5, "bone")):
        c.box(x, y, x + w, y + h, "n", r, lo=0.5, hi=0.95)
        for k in range(2, h - 1, 2):
            c.line(x + 1, y + k, x + w - 1 - k % 3, y + k, "n", 0.25, "bark")
        c.put(x + w // 2, y, "n", 0.6, "red")
    c.ell(16.5, 17, 1.6, 1.6, "n", "red", lo=0.3)
    c.moss(0.3, 1)


@piece("sfstand", 26, 38)                        # Ekipman Alanı: zırh askısı
def _(c):
    c.box(6, 34, 19, 37, "n", "wood", lo=0.15, hi=0.6)
    c.box(12, 24, 13, 35, "n", "wood", top=False)
    c.poly([(5, 13), (20, 13), (18, 27), (7, 27)], "n", "iron", lo=0.15, hi=0.85)
    c.ell(4.5, 14.5, 3.4, 3, "n", "iron")
    c.ell(21, 14.5, 3.4, 3, "n", "iron", lo=0.05, hi=0.6)
    c.line(12, 14, 12, 26, "n", 0.18, "iron")
    c.box(8, 25, 17, 26, "n", "gold")
    c.ell(12.5, 6, 5, 5.4, "n", "iron")
    c.box(9, 7, 16, 8, "n", "dark", lo=0.05, hi=0.25)
    c.line(12, 0, 12, 3, "n", 0.6, "red", 2, False)
    c.line(23, 9, 23, 34, "n", 0.55, "wood", 1, False)
    c.poly([(23, 2), (25, 8), (23, 11), (21, 8)], "n", "iron", lo=0.4, hi=0.95)


@piece("sfdepo", 36, 30)                         # Depo: iki büyük sandık, çuval
def _(c):
    c.box(1, 13, 20, 28, "n", "wood", lo=0.12, hi=0.62)
    c.box(1, 11, 20, 16, "n", "wood", lo=0.5, hi=0.92)
    for x in (4, 16):
        c.box(x, 11, x + 1, 28, "n", "iron", lo=0.3, hi=0.8)
    c.box(9, 15, 12, 18, "n", "gold")
    c.box(5, 2, 17, 11, "n", "wood", lo=0.18, hi=0.66)
    c.line(5, 6, 17, 6, "n", 0.1, "wood")
    c.line(5, 2, 17, 11, "n", 0.85, "wood")
    c.ell(28, 21, 7, 8, "n", "cloth", lo=0.15, hi=0.85)
    c.box(25, 11, 30, 14, "n", "cloth", lo=0.4, hi=0.9)
    c.line(24, 14, 31, 14, "n", 0.4, "red")
    c.moss(0.2, 1)


@piece("sfmap", 38, 28)                          # Harita Masası
def _(c):
    _legs(c, 3, 32, 17, 27)
    c.box(0, 13, 37, 19, "n", "wood", lo=0.12, hi=0.5)
    c.poly([(3, 3), (34, 3), (37, 13), (0, 13)], "n", "wood", lo=0.4, hi=0.9)
    c.poly([(7, 4), (31, 4), (33, 12), (5, 12)], "n", "cloth", lo=0.45, hi=0.95)
    c.ell(13, 8, 4, 2.4, "n", "leaf", lo=0.45)
    c.ell(24, 7, 4, 2, "n", "water", lo=0.45)
    for x, y in ((16, 10), (18, 9), (20, 10), (22, 10), (24, 10)):
        c.put(x, y, "n", 0.3, "red")
    c.line(26, 9, 28, 11, "n", 0.5, "red", 1, False)
    c.line(28, 9, 26, 11, "n", 0.5, "red", 1, False)
    c.ell(32, 4, 2.6, 2.4, "n", "gold")
    c.put(32, 4, "n", 0.5, "red")
    c.box(3, 0, 5, 6, "n", "bone")
    c.put(4, 0, "c", 0.9)


@piece("sftrophy", 36, 38)                       # Ödül Alanı
def _(c):
    c.box(1, 24, 34, 37, lo=0.18, hi=0.55)
    c.bricks(1, 24, 34, 37, 5, 8, 0.12)
    c.box(11, 15, 24, 25, lo=0.3, hi=0.75)
    c.box(0, 22, 11, 24, lo=0.6, hi=0.9)
    c.box(24, 22, 35, 24, lo=0.6, hi=0.9)
    c.poly([(12, 2), (23, 2), (21, 9), (18, 11), (17, 11), (14, 9)], "n", "gold", lo=0.2, hi=0.95)
    c.box(16, 11, 18, 13, "n", "gold")
    c.box(14, 13, 21, 14, "n", "gold")
    for x in (10, 24):
        c.line(x, 3, x, 6, "n", 0.7, "gold", 2, False)
    c.ell(6, 17, 4, 4.4, "n", "bone")
    c.box(4, 17, 5, 18, "n", "dark", lo=0, hi=0.2)
    c.box(7, 17, 8, 18, "n", "dark", lo=0, hi=0.2)
    c.crystal(29, 21, 6, 11, 1, "c")
    c.moss(0.3, 2)


@piece("sftent", 36, 30)                         # Keşif çadırı (sağlam)
def _(c):
    c.poly([(18, 2), (35, 29), (1, 29)], "n", "cloth", shade=lambda u, w: 0.98 - 0.55 * u)
    c.poly([(18, 2), (24, 11), (12, 11)], "n", "red", shade=lambda u, w: 0.85 - 0.5 * u)
    c.poly([(18, 11), (24, 29), (13, 29)], "n", "dark", lo=0.05, hi=0.35)
    c.poly([(13, 29), (18, 11), (15, 29)], "n", "cloth", lo=0.7, hi=1)
    c.line(18, 0, 18, 3, "n", 0.6, "wood", only=False)
    c.poly([(19, 0), (25, 1), (19, 3)], "a", lo=0.5, hi=0.9)
    c.line(0, 29, 3, 24, "n", 0.6, "wood", only=False)
    c.line(35, 29, 32, 24, "n", 0.4, "wood", only=False)


@piece("sfpost", 22, 40)                         # Dönüş Direği
def _(c):
    c.ell(11, 36, 8, 3.4, lo=0.25, hi=0.8)
    c.box(10, 6, 12, 36, "n", "wood", top=False)
    c.poly([(1, 9), (4, 6), (17, 6), (17, 13), (4, 13)], "n", "wood", lo=0.4, hi=0.95)
    c.poly([(20, 18), (17, 15), (5, 15), (5, 22), (17, 22)], "n", "wood", lo=0.3, hi=0.8)
    c.line(5, 9, 14, 9, "n", 0.12, "wood")
    c.line(7, 18, 15, 18, "n", 0.12, "wood")
    c.poly([(12, 0), (20, 2), (12, 5)], "a", lo=0.4, hi=0.95)
    c.ell(11, 27, 3, 3.4, "n", "iron")
    c.ell(11, 27, 1.8, 2.2, "c", lo=0.6, hi=1)


@piece("sfmark", 18, 32)                         # Keşif Kazığı
def _(c):
    c.line(4, 31, 9, 8, "n", 0.6, "wood", 1, False)
    c.line(14, 31, 9, 8, "n", 0.35, "wood", 1, False)
    c.line(9, 31, 9, 8, "n", 0.5, "wood", 1, False)
    c.box(5, 5, 13, 9, "n", "gold", lo=0.3, hi=0.95)
    c.ell(14.5, 7, 2.4, 2.4, "c", lo=0.6, hi=1)
    c.box(2, 4, 5, 8, "n", "bark")
    c.poly([(9, 0), (16, 1), (9, 4)], "a", lo=0.4, hi=0.95)
    c.line(9, 0, 9, 5, "n", 0.6, "wood", only=False)


@piece("sfmark_on", 18, 32)
def _(c):
    c.line(9, 31, 9, 2, "n", 0.55, "wood", 2, False)
    c.poly([(11, 2), (18, 4), (17, 12), (11, 11)], "n", "green", lo=0.35, hi=0.95)
    c.ell(9.5, 29, 5, 2.6, lo=0.3)
    c.line(13, 6, 14, 8, "n", 0.98, "bone")
    c.line(14, 8, 16, 5, "n", 0.98, "bone")


@piece("sfsurv", 20, 26)                         # yaralı kâşif (oturuyor)
def _(c):
    c.ell(10, 22, 9, 3.6, "n", "blue", lo=0.15, hi=0.6)
    c.box(5, 11, 14, 21, "n", "leaf", lo=0.2, hi=0.75)
    c.line(5, 15, 3, 20, "n", 0.5, "leaf", 2, False)
    c.line(14, 15, 16, 20, "n", 0.3, "leaf", 2, False)
    c.line(6, 12, 13, 19, "n", 0.5, "wood", 1)
    c.ell(9.5, 7, 4.8, 4.8, "n", "clay", lo=0.72, hi=1.0)
    c.ell(9.5, 3.8, 5.2, 3, "n", "bark", lo=0.2, hi=0.8)
    c.line(5, 5, 14, 5, "n", 0.95, "bone")
    c.put(12, 5, "n", 0.5, "red")
    c.put(8, 8, "n", 0.05, "dark")
    c.put(11, 8, "n", 0.05, "dark")
    c.line(4, 21, 8, 21, "n", 0.95, "bone")


@piece("sfsurv_up", 16, 32)                      # iyileşmiş kâşif (ayakta)
def _(c):
    c.box(4, 23, 6, 30, "n", "bark")
    c.box(9, 23, 11, 30, "n", "bark", lo=0.1, hi=0.5)
    c.box(3, 12, 12, 23, "n", "leaf", lo=0.2, hi=0.8)
    c.line(2, 13, 2, 21, "n", 0.6, "leaf", 1, False)
    c.line(13, 13, 14, 6, "n", 0.45, "leaf", 1, False)
    c.line(3, 13, 12, 21, "n", 0.5, "wood", 1)
    c.ell(7.5, 7.5, 4.6, 4.8, "n", "clay", lo=0.72, hi=1.0)
    c.ell(7.5, 4, 5.2, 3, "n", "bark", lo=0.2, hi=0.8)
    c.put(6, 8, "n", 0.05, "dark")
    c.put(9, 8, "n", 0.05, "dark")


@piece("sfbook", 18, 16)                         # Araştırma Kayıtları
def _(c):
    c.box(1, 8, 16, 15, "n", "wood", lo=0.15, hi=0.6)
    c.poly([(2, 3), (8, 5), (8, 10), (2, 8)], "n", "bone", lo=0.55, hi=1)
    c.poly([(16, 3), (9, 5), (9, 10), (16, 8)], "n", "bone", lo=0.4, hi=0.85)
    for k in (5, 7):
        c.line(3, k - 1, 7, k, "n", 0.3, "bark")
        c.line(11, k, 15, k - 1, "n", 0.3, "bark")
    c.line(12, 1, 15, 5, "n", 0.7, "gold", 1, False)


@piece("sftrace", 26, 18)                        # izler
def _(c):
    for x, y, s in ((5, 13, 1.0), (13, 7, 1.0), (20, 13, 0.9), (21, 3, 0.8)):
        c.ell(x, y, 2.8 * s, 2.2 * s, "n", "dark", lo=0.05, hi=0.45)
        for dx in (-2.4, 0, 2.4):
            c.put(x + dx * s, y - 3.4 * s, "n", 0.2, "dark")
            c.put(x + dx * s, y - 4.2 * s, "n", 0.35, "dark")
    c.line(9, 15, 11, 11, "c", 0.6, None, 1, False)


@piece("sfdig", 28, 16)                          # Kazı Yeri
def _(c):
    c.ell(14, 10, 13, 5.4, "n", "clay", lo=0.1, hi=0.55)
    c.ell(14, 10, 8, 3, "n", "dark", lo=0.1, hi=0.4)
    c.poly([(9, 9), (14, 6), (17, 11), (11, 12)], lo=0.4, hi=0.9)
    for x, y in ((1, 5), (26, 5), (2, 14), (25, 14)):
        c.line(x, y - 5, x, y, "n", 0.7, "wood", 1, False)
    c.line(1, 1, 26, 1, "n", 0.9, "cloth", 1, False)


@piece("sfdig_on", 28, 16)
def _(c):
    c.ell(14, 10, 13, 5.4, "n", "clay", lo=0.1, hi=0.55)
    c.ell(14, 10, 9.4, 3.8, "n", "dark", lo=0, hi=0.25)
    c.ell(24, 6, 4, 2.6, "n", "clay", lo=0.3, hi=0.8)


@piece("sfseal", 16, 28)                         # mühürlü taş (3 kazıdan sonra açılır)
def _(c):
    P["wall"][2](c)
    c.ell(7.5, 14, 6, 6.4, lo=0.35, hi=1)
    c.ell(7.5, 14, 3.4, 3.6, "n", "dark", lo=0.1, hi=0.4)
    for a in range(3):
        t = a * math.tau / 3 - math.pi / 2
        c.ell(7.5 + math.cos(t) * 4.6, 14 + math.sin(t) * 4.8, 1.2, 1.2, "c", lo=0.6, hi=1)


@piece("sfrelic", 20, 30)                        # eser kaidesi
def _(c):
    c.box(2, 24, 17, 29, lo=0.2, hi=0.55)
    c.box(5, 15, 14, 25, lo=0.3, hi=0.78)
    c.box(3, 12, 16, 15, lo=0.6, hi=0.95)
    c.ell(9.5, 6, 4.6, 5.4, "n", "gold", lo=0.15, hi=1)
    c.ell(9.5, 6, 2.2, 2.6, "c", lo=0.6, hi=1)
    c.box(7, 11, 12, 12, "n", "gold")
    c.moss(0.2, 1)


@piece("sfrelic_on", 20, 30)
def _(c):
    c.box(2, 24, 17, 29, lo=0.2, hi=0.55)
    c.box(5, 15, 14, 25, lo=0.3, hi=0.78)
    c.box(3, 12, 16, 15, lo=0.6, hi=0.95)
    c.moss(0.2, 1)


@piece("sfflag", 24, 44)                         # korunacak sancak
def _(c):
    c.ell(9, 39, 8.6, 4.2, lo=0.2, hi=0.85)
    c.box(8, 3, 10, 38, "n", "wood", top=False)
    c.ell(9, 2.4, 2.4, 2.4, "n", "gold")
    c.poly([(11, 5), (23, 7), (20, 13), (23, 20), (11, 21)], "n", "red", shade=lambda u, w: 0.85 - 0.45 * u - 0.1 * w)
    c.line(11, 7, 20, 8, "n", 0.9, "gold")
    c.line(11, 19, 20, 18, "n", 0.8, "gold")
    c.ell(15.5, 13, 2.8, 3, "n", "gold")


@piece("sfpike", 22, 18)                         # kazık çit
def _(c):
    for x, y in ((3, 1), (10, 0), (17, 2)):
        c.poly([(x, y), (x + 3, y + 5), (x + 3, 17), (x - 1, 17), (x - 1, y + 5)], "n", "wood", lo=0.2, hi=0.9)
    c.line(0, 12, 21, 11, "n", 0.45, "bark", 1, False)
    c.line(0, 13, 21, 12, "n", 0.25, "bark", 1, False)


@piece("sflair", 34, 34)                         # boss ini: davul taşı
def _(c):
    c.ell(17, 28, 16, 5.4, "n", "dark", lo=0.05, hi=0.4)
    c.poly([(5, 30), (3, 12), (9, 1), (14, 9), (20, 9), (25, 1), (31, 12), (29, 30)], lo=0.12, hi=0.85)
    c.ell(17, 21, 7.4, 8, "n", "dark", lo=0, hi=0.3)
    c.ell(13.5, 17, 1.8, 1.8, "c", lo=0.6, hi=1)
    c.ell(20.5, 17, 1.8, 1.8, "c", lo=0.6, hi=1)
    for x in (12, 15, 18, 21):
        c.poly([(x, 25), (x + 2, 25), (x + 1, 29)], "n", "bone")
    c.moss(0.3, 2)


@piece("sfcache", 20, 20)                        # gizli zula
def _(c):
    c.box(2, 8, 17, 18, "n", "wood", lo=0.1, hi=0.5)
    c.box(2, 6, 17, 10, "n", "wood", lo=0.4, hi=0.8)
    c.box(9, 9, 10, 12, "n", "gold")
    c.poly([(0, 5), (8, 2), (13, 7), (4, 11)], "a", lo=0.3, hi=0.9)
    c.poly([(11, 3), (19, 6), (18, 12), (12, 8)], "a", lo=0.15, hi=0.7)
    c.line(0, 19, 19, 19, "a", 0.4, None, 1, False)


@piece("sfgate", 26, 20)                         # gizli geçit: açık kapak
def _(c):
    c.ell(13, 13, 12, 6.4, lo=0.3, hi=0.9)
    c.ell(13, 13, 8.6, 4.4, "n", "dark", lo=0, hi=0.3)
    for y in (11, 13, 15):
        c.line(10, y, 16, y, "n", 0.75 - 0.12 * (y - 11), "wood", 1, False)
    c.line(9, 10, 9, 16, "n", 0.6, "wood", 1, False)
    c.line(17, 10, 17, 16, "n", 0.4, "wood", 1, False)
    c.poly([(3, 1), (12, 0), (14, 6), (4, 8)], "n", "wood", lo=0.3, hi=0.85)
    c.line(4, 4, 13, 3, "n", 0.8, "iron", 1, False)
    c.moss(0.3, 1)


@piece("sfkasa", 20, 18)                         # kamp sandığı
def _(c):
    c.box(1, 6, 18, 17, "n", "cloth", lo=0.12, hi=0.6)
    c.box(1, 3, 18, 8, "n", "cloth", lo=0.45, hi=0.95)
    for x in (4, 14):
        c.box(x, 3, x + 1, 17, "n", "bark", lo=0.3, hi=0.8)
    c.box(8, 7, 11, 10, "n", "gold")
    c.line(7, 1, 12, 1, "n", 0.5, "bark", 1, False)
    c.line(6, 2, 6, 3, "n", 0.5, "bark", 1, False)
    c.line(13, 2, 13, 3, "n", 0.5, "bark", 1, False)


# ================================================================ eşya simgeleri (16×16)
ICONS = {}


def ic(name):
    def d(f):
        ICONS[name] = f
        return f
    return d


@ic("root_seed")                                 # Köprü Tohumu
def _(c):
    c.ell(7, 8, 4.4, 5, "n", "wood")
    c.line(4, 11, 1, 13, "n", 0.5, "bark", only=False)
    c.line(9, 12, 12, 13, "n", 0.5, "bark", only=False)
    c.line(7, 3, 8, 0, "n", 0.7, "leaf", 1, False)
    c.ell(10, 2, 2.4, 1.6, "n", "leaf")
    c.line(5, 6, 6, 10, "n", 0.95, "wood")


@ic("sun_mirror")
def _(c):
    c.ell(7, 5.5, 5.6, 5.6, "n", "gold")
    c.ell(7, 5.5, 3.6, 3.6, "n", "fire", lo=0.55, hi=1)
    c.line(5, 4, 7, 3, "n", (255, 255, 246), only=False)
    c.box(6, 11, 7, 13, "n", "gold")


@ic("frost_spike")
def _(c):
    c.crystal(7, 13, 6, 14, 0, "n", "water")
    c.crystal(3, 13, 3, 7, -1, "n", "water")
    c.crystal(11, 13, 3, 6, 1, "n", "water")


@ic("ember_heart")
def _(c):
    c.poly([(1, 4), (4, 1), (7, 4), (10, 1), (13, 4), (13, 7), (7, 13), (1, 7)], "n", "fire", lo=0.12, hi=0.72)
    c.crack(7, 4, 8, "n", 0.98)
    for x, y in ((4, 4), (5, 5), (9, 6), (7, 8), (6, 7), (8, 9)):
        c.put(x, y, "n", 0.95, "fire")


@ic("tide_bell")
def _(c):
    c.poly([(5, 2), (9, 2), (11, 8), (13, 11), (1, 11), (3, 8)], "n", "blue", lo=0.2, hi=0.95)
    c.line(2, 10, 12, 10, "n", 0.8, "gold")
    c.box(6, 0, 7, 1, "n", "gold")
    c.ell(7, 12, 1.6, 1.5, "n", "gold")


@ic("spore_pouch")
def _(c):
    c.ell(7, 9, 5.4, 4.8, "n", "purple")
    c.box(4, 3, 9, 5, "n", "purple")
    c.line(4, 4, 9, 4, "n", 0.8, "gold")
    for x, y in ((3, 1), (7, 0), (11, 2), (6, 9), (9, 7), (4, 8)):
        c.put(x, y, "n", (190, 246, 120))


@ic("star_atlas")
def _(c):
    c.box(1, 2, 12, 11, "n", "blue", lo=0.05, hi=0.4)
    c.box(0, 1, 1, 12, "n", "wood")
    c.box(12, 1, 13, 12, "n", "wood")
    for x, y in ((4, 4), (7, 6), (9, 4), (10, 9), (5, 9)):
        c.put(x, y, "n", (255, 246, 170))
    for a, b, q, z in ((4, 4, 7, 6), (7, 6, 9, 4), (7, 6, 10, 9)):
        n = max(abs(q - a), abs(z - b))
        for i in range(1, n):
            c.put(round(a + (q - a) * i / n), round(b + (z - b) * i / n), "n", (128, 150, 220))


@ic("mountain_hammer")
def _(c):
    c.line(3, 13, 9, 6, "n", 0.55, "wood", 2, False)
    c.poly([(4, 0), (13, 5), (11, 9), (2, 4)], "n", "iron", lo=0.2, hi=0.9)
    c.line(6, 3, 10, 6, "n", 0.8, "gold")


@ic("hollow_whistle")
def _(c):
    c.ell(9, 9, 4, 4, "n", "wood")
    c.box(1, 5, 9, 8, "n", "wood")
    c.ell(9, 9, 1.4, 1.4, "n", "dark")
    c.box(4, 4, 5, 5, "n", "dark")
    c.ell(11, 3, 2, 1.4, "n", "leaf")


@ic("root_rope")
def _(c):
    for k, (rx, ry) in enumerate(((6.4, 5.8), (5.2, 4.6), (4.0, 3.4))):
        c.ell(6.5, 7.5, rx, ry, "n", "wood" if k % 2 == 0 else "bark", lo=0.3, hi=0.95 if k % 2 == 0 else 0.6)
    c.ell(6.5, 7.5, 2.2, 1.8, "n", "dark", lo=0.1, hi=0.3)
    c.line(10, 11, 13, 13, "n", 0.7, "wood", 1, False)
    for x, y in ((1, 5), (2, 4), (11, 3), (12, 4), (4, 12)):
        c.put(x, y, "n", 0.8, "leaf")


@ic("cap_parasol")
def _(c):
    c.line(7, 5, 7, 13, "n", 0.8, "bone", 1, False)
    c.put(8, 13, "n", 0.6, "bone")
    c.put(9, 12, "n", 0.6, "bone")
    c.ell(7, 6, 6.8, 5.6, "n", "red", clip=lambda x, y: y < 7)
    for x, y in ((4, 3), (5, 3), (9, 2), (10, 5), (7, 5), (2, 5)):
        c.put(x, y, "n", (255, 246, 226))


@ic("echo_stone")
def _(c):
    c.ell(7, 8, 5, 4.6, "n", "purple")
    c.ell(7, 8, 2.2, 2, "n", "water", lo=0.6)
    for x, y in ((1, 3), (2, 2), (3, 1), (11, 1), (12, 2), (13, 3), (5, 0), (9, 0)):
        c.put(x, y, "n", (150, 226, 255))


@ic("bone_flute")
def _(c):
    c.line(1, 11, 11, 1, "n", 0.85, "bone", 2, False)
    c.line(2, 12, 12, 2, "n", 0.55, "bone", 1, False)
    for x, y in ((4, 9), (6, 7), (8, 5)):
        c.put(x, y, "n", (60, 40, 40))
    c.ell(12, 1.5, 1.8, 1.8, "n", "bone")


@ic("ice_lantern")
def _(c):
    c.box(3, 3, 10, 12, "n", "iron")
    c.box(4, 4, 9, 11, "n", "water", lo=0.4, hi=1)
    c.crystal(7, 11, 3, 7, 0, "n", "water")
    c.line(5, 0, 8, 0, "n", 0.7, "iron", 1, False)
    c.put(4, 1, "n", 0.6, "iron")
    c.put(9, 1, "n", 0.4, "iron")
    c.box(2, 12, 11, 13, "n", "iron")


@ic("prism_eye")
def _(c):
    c.poly([(7, 0), (13, 12), (1, 12)], "n", "water", shade=lambda u, w: 0.95 - 0.5 * u)
    for i, col in enumerate(((236, 70, 70), (250, 170, 60), (250, 236, 90), (90, 210, 110), (80, 140, 240))):
        c.line(3 + i, 11 - (i % 2), 4 + i * 2, 11, "n", col)
    c.ell(7, 7, 2.2, 1.6, "n", "bone", lo=0.8)
    c.put(7, 7, "n", (40, 24, 60))


@ic("wreck_compass")
def _(c):
    c.ell(7, 7, 6.6, 6.6, "n", "gold")
    c.ell(7, 7, 4.6, 4.6, "n", "blue", lo=0.1, hi=0.6)
    c.line(7, 7, 10, 3, "n", (240, 80, 70), 1, False)
    c.line(6, 8, 4, 10, "n", (240, 240, 246), 1, False)
    c.put(7, 7, "n", (255, 250, 220))


@ic("pearl_flask")
def _(c):
    c.ell(7, 9, 5, 4.8, "n", "water", lo=0.4, hi=1)
    c.box(6, 2, 8, 5, "n", "water", lo=0.6, hi=1)
    c.box(5, 0, 9, 1, "n", "bone")
    c.ell(7, 9, 2, 2, "n", "bone", lo=0.7)


@ic("conch_horn")
def _(c):
    c.ell(8, 8, 5.4, 4.6, "n", "clay", lo=0.4, hi=1)
    c.poly([(0, 2), (7, 4), (5, 9)], "n", "clay", lo=0.5, hi=1)
    c.ell(10, 9, 2.6, 2.2, "n", "red", lo=0.2, hi=0.7)
    c.line(4, 4, 6, 11, "n", 0.3, "clay")
    c.line(7, 4, 9, 12, "n", 0.35, "clay")


@ic("coral_lure")
def _(c):
    c.line(7, 0, 7, 3, "n", 0.8, "iron", 1, False)
    c.ell(7, 6, 3, 3.4, "n", "red", lo=0.3, hi=1)
    c.put(6, 5, "n", (255, 255, 255))
    c.put(6, 6, "n", (30, 20, 40))
    for x, y in ((3, 9), (4, 10), (10, 9), (9, 10), (7, 10), (7, 11)):
        c.put(x, y, "n", 0.85, "fire")
    c.line(7, 11, 7, 13, "n", 0.8, "iron", 1, False)
    c.put(6, 13, "n", 0.8, "iron")
    c.put(5, 12, "n", 0.8, "iron")


@ic("anchor_charm")
def _(c):
    c.ell(7, 2, 2, 2, "n", "gold")
    c.line(7, 3, 7, 12, "n", 0.7, "iron", 1, False)
    c.line(4, 5, 10, 5, "n", 0.8, "iron", 1, False)
    for x, y in ((1, 8), (2, 10), (3, 11), (5, 12), (6, 13), (8, 13), (9, 12), (11, 11), (12, 10), (13, 8), (4, 12), (10, 12)):
        c.put(x, y, "n", 0.65, "iron")
    c.put(1, 9, "n", 0.8, "iron")
    c.put(13, 9, "n", 0.4, "iron")


@ic("temple_key")
def _(c):
    c.ell(4, 4, 3.8, 3.8, "n", "gold")
    c.ell(4, 4, 1.6, 1.6, "n", "blue", lo=0.5, hi=1)
    c.line(6, 6, 12, 12, "n", 0.75, "gold", 2, False)
    for x, y in ((11, 9), (12, 8), (13, 9), (9, 8), (10, 7)):
        c.put(x, y, "n", 0.8, "gold")


@ic("trap_kit")
def _(c):
    c.box(1, 5, 12, 12, "n", "wood")
    c.line(1, 8, 12, 8, "n", 0.8, "iron")
    c.box(6, 7, 7, 9, "n", "gold")
    c.line(3, 5, 5, 0, "n", 0.85, "iron", 1, False)
    c.line(8, 5, 10, 1, "n", 0.6, "iron", 1, False)
    c.put(11, 1, "n", 0.6, "iron")
    c.put(6, 0, "n", 0.85, "iron")


# ---- Karakter ekranı başlangıç eşyaları
@ic("start_flint")
def _(c):
    c.ell(5, 9, 4.6, 3.8, "n", "dark", lo=0.4, hi=1)
    c.poly([(4, 6), (9, 8), (6, 12)], "n", "iron", lo=0.2, hi=0.6)
    c.line(9, 1, 12, 4, "n", 0.75, "iron", 2, False)
    c.line(12, 4, 11, 7, "n", 0.55, "iron", 1, False)
    for x, y, v in ((6, 3, 0.95), (7, 4, 0.7), (4, 2, 0.6), (8, 6, 0.8), (5, 4, 0.5), (3, 4, 0.8)):
        c.put(x, y, "n", v, "fire")


@ic("stone_knife")
def _(c):
    c.poly([(12, 0), (13, 3), (7, 9), (4, 7)], "n", "iron", lo=0.3, hi=0.9)
    c.line(11, 2, 6, 7, "n", 0.95, "iron", 1, False)
    c.line(5, 8, 1, 12, "n", 0.5, "wood", 2, False)
    c.line(3, 7, 6, 10, "n", 0.8, "cloth", 1, False)


@ic("tent_cloth")
def _(c):
    c.poly([(7, 1), (13, 11), (0, 11)], "n", "cloth", lo=0.3, hi=0.95)
    c.poly([(7, 5), (9, 11), (5, 11)], "n", "dark")
    c.line(7, 1, 4, 11, "n", 0.35, "cloth")
    c.line(7, 0, 7, 1, "n", 0.6, "wood", 1, False)
    c.put(0, 12, "n", 0.5, "wood")
    c.put(13, 12, "n", 0.5, "wood")
    for x, y in ((9, 7), (10, 7), (9, 8), (10, 8)):
        c.put(x, y, "n", 0.6, "red")


@ic("simple_rod")
def _(c):
    c.line(1, 13, 10, 1, "n", 0.55, "wood", 2, False)
    c.line(11, 1, 12, 8, "n", 0.95, "cloth", 1, False)
    c.line(12, 8, 12, 10, "n", 0.8, "iron", 1, False)
    c.put(11, 11, "n", 0.8, "iron")
    c.put(10, 10, "n", 0.8, "iron")
    c.line(3, 9, 5, 11, "n", 0.8, "cloth", 1, False)


@ic("dry_bread")
def _(c):
    c.ell(7, 8, 6.4, 4.4, "n", "clay", lo=0.25, hi=0.9)
    for x in (4, 7, 10):
        c.line(x, 6, x - 1, 9, "n", 0.95, "clay")
    c.line(2, 11, 11, 11, "n", 0.15, "clay")


@ic("stone_pick")
def _(c):
    c.line(2, 13, 9, 5, "n", 0.55, "wood", 2, False)
    c.poly([(3, 2), (8, 1), (13, 6), (13, 10), (11, 6), (8, 4)], "n", "iron", lo=0.25, hi=0.85)
    c.line(4, 2, 8, 2, "n", 0.95, "iron")
    c.line(8, 5, 10, 7, "n", 0.8, "cloth", 1, False)


@ic("small_pouch")
def _(c):
    c.ell(7, 9, 5.4, 4.6, "n", "bark", lo=0.3, hi=1)
    c.box(3, 4, 10, 6, "n", "wood")
    c.line(3, 4, 4, 1, "n", 0.6, "cloth", 1, False)
    c.line(10, 4, 9, 1, "n", 0.6, "cloth", 1, False)
    c.line(4, 1, 9, 1, "n", 0.7, "cloth", 1, False)
    c.box(6, 7, 7, 9, "n", "gold")


@ic("map_scrap")
def _(c):
    c.poly([(1, 2), (12, 1), (13, 6), (10, 8), (11, 12), (2, 12), (3, 7)], "n", "cloth", lo=0.45, hi=0.95)
    for x, y in ((3, 10), (4, 9), (5, 8), (7, 7), (8, 6)):
        c.put(x, y, "n", 0.5, "bark")
    c.line(9, 3, 11, 5, "n", 0.55, "red", 1, False)
    c.line(11, 3, 9, 5, "n", 0.55, "red", 1, False)
    c.ell(5, 4.5, 1.7, 1.5, "n", "water")


@ic("cloth_tunic")
def _(c):
    c.box(4, 2, 9, 12, "n", "cloth")
    c.poly([(4, 2), (0, 5), (2, 8), (4, 6)], "n", "cloth", lo=0.4, hi=0.8)
    c.poly([(9, 2), (13, 5), (11, 8), (9, 6)], "n", "cloth", lo=0.2, hi=0.6)
    c.line(6, 2, 7, 5, "n", 0.2, "bark")
    c.line(4, 9, 9, 9, "n", 0.45, "bark")
    c.put(7, 3, "n", 0.2, "bark")


@ic("cloth_trousers")
def _(c):
    c.box(3, 1, 10, 5, "n", "cloth")
    c.box(3, 5, 5, 12, "n", "cloth")
    c.box(8, 5, 10, 12, "n", "cloth", lo=0.15, hi=0.65)
    c.line(3, 2, 10, 2, "n", 0.45, "bark")
    c.line(6, 3, 7, 5, "n", 0.25, "bark")


# ---- Sefer Modu
@ic("sf_notes")                                  # Araştırma Kaydı
def _(c):
    c.box(2, 1, 11, 12, "n", "bark", lo=0.2, hi=0.7)
    c.box(3, 2, 10, 11, "n", "bone", lo=0.55, hi=1)
    for y in (4, 6, 8):
        c.line(4, y, 9 - (y % 3), y, "n", 0.25, "bark")
    c.line(2, 1, 2, 12, "n", 0.6, "red", 1)
    c.line(12, 3, 9, 13, "n", 0.8, "gold", 1, False)


def _art(form, ramps):
    a, b = ramps

    def f(c):
        if form == "mask":
            c.poly([(2, 1), (11, 1), (12, 6), (9, 12), (7, 13), (4, 12), (1, 6)], "n", a, lo=0.25, hi=0.95)
            c.box(3, 5, 5, 6, "n", "dark", lo=0, hi=0.2)
            c.box(8, 5, 10, 6, "n", "dark", lo=0, hi=0.2)
            c.line(5, 10, 8, 10, "n", 0.1, "dark")
            c.line(6, 1, 6, 4, "n", 0.9, b, 2)
            c.put(3, 8, "n", 0.8, b)
            c.put(10, 8, "n", 0.8, b)
        elif form == "brooch":
            c.ell(6.5, 7, 6.2, 5.6, "n", b, lo=0.3, hi=1)
            c.ell(6.5, 7, 3.6, 3.2, "n", a, lo=0.3, hi=1)
            for x, y in ((6, 0), (0, 7), (13, 7), (6, 13)):
                c.put(x, y, "n", 0.8, b)
            c.put(5, 5, "n", 0.98, "bone")
        elif form == "tablet":
            c.poly([(2, 2), (6, 0), (12, 2), (12, 13), (1, 13)], "n", a, lo=0.25, hi=0.9)
            for y in (4, 6, 8, 10):
                for x in range(3, 11, 2):
                    if (x * y) % 5:
                        c.put(x, y, "n", 0.12, a)
            c.line(9, 0, 12, 4, "n", 0.8, b, 1)
        elif form == "figure":
            c.ell(6.5, 3.4, 3, 3, "n", a, lo=0.35, hi=1)
            c.poly([(4, 6), (9, 6), (11, 11), (2, 11)], "n", a, lo=0.25, hi=0.85)
            c.box(1, 11, 12, 13, "n", b, lo=0.3, hi=0.8)
            c.put(5, 3, "n", 0.05, "dark")
            c.put(8, 3, "n", 0.05, "dark")
            c.line(4, 8, 9, 8, "n", 0.85, b)
        elif form == "crown":
            c.poly([(0, 3), (3, 7), (6, 1), (7, 1), (10, 7), (13, 3), (12, 12), (1, 12)], "n", a, lo=0.3, hi=0.95)
            c.box(1, 10, 12, 12, "n", b, lo=0.3, hi=0.8)
            for x in (3, 6, 10):
                c.put(x, 9, "n", 0.98, "bone")
        elif form == "cup":
            c.poly([(1, 2), (12, 2), (10, 8), (7, 9), (6, 9), (3, 8)], "n", a, lo=0.25, hi=0.95)
            c.ell(6.5, 2, 5.4, 1.4, "n", "dark", lo=0.1, hi=0.4)
            c.box(6, 9, 7, 11, "n", b)
            c.box(3, 12, 10, 13, "n", b)
            c.line(3, 5, 10, 5, "n", 0.85, b)
        else:
            c.ell(6.5, 6, 5.8, 5.8, "n", a, lo=0.2, hi=1)
            c.ell(5, 4, 1.6, 1.4, "n", "bone", lo=0.8, hi=1)
            c.line(2, 8, 11, 5, "n", 0.85, b)
            c.box(3, 12, 10, 13, "n", b)
    return f


_ART_RAMP = {
    "green_forest": ("leaf", "wood"), "meadow": ("gold", "leaf"), "blossom_valley": ("cloth", "red"),
    "autumn_forest": ("fire", "bark"), "dense_forest": ("green", "gold"), "savanna": ("gold", "bark"),
    "mushroom_forest": ("purple", "bone"), "luminous_forest": ("blue", "gold"), "coral_shores": ("red", "bone"),
    "waterfall_valley": ("water", "bone"), "starfall_fields": ("dark", "gold"), "desert": ("gold", "red"),
    "snowy_forest": ("bone", "blue"), "swamp": ("bark", "green"), "rocky_mountains": ("iron", "gold"),
    "tropical_forest": ("green", "gold"), "tundra": ("bone", "bark"), "ancient_forest": ("wood", "leaf"),
    "red_canyon": ("clay", "gold"), "forgotten_ruins": ("gold", "blue"), "snowy_mountains": ("water", "iron"),
    "ashlands": ("dark", "fire"), "deep_mire": ("green", "bark"), "volcanic": ("dark", "red"),
    "root_cave": ("bark", "leaf"), "clay_tunnels": ("clay", "cloth"), "coal_seams": ("dark", "gold"),
    "salt_cave": ("bone", "water"), "fossil_gallery": ("cloth", "bark"), "spider_webs": ("iron", "purple"),
    "crystal_caverns": ("purple", "water"), "frozen_caverns": ("water", "bone"), "magma_chambers": ("fire", "dark"),
    "shadow_pits": ("purple", "dark"), "molten_core": ("fire", "gold"), "diamond_cliffs": ("water", "gold"),
}


def _arts():
    from game.v1042.sefer_data import ARTIFACTS
    for b, (_nm, form) in ARTIFACTS.items():
        ICONS["sf_art_" + b] = _art(form, _ART_RAMP[b])


_arts()


def icon_img(n):
    from PIL import Image
    c = Cv(14, 14, 3)
    ICONS[n](c)
    im = c.layers(True).get("n") if c.px else None
    ly = c.layers(True)
    im = Image.new("RGBA", (16, 15), (0, 0, 0, 0))
    for q in ly.values():
        im.alpha_composite(q)
    out = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    out.alpha_composite(im, (0, 0))
    for x in range(16):                                      # alt kenarın dış hattı
        if out.getpixel((x, 14))[3] and out.getpixel((x, 14))[:3] != (38, 26, 38):
            out.putpixel((x, 15), (38, 26, 38, 255))
    return out


# ================================================================ zemin ve çatı karoları (16×16, dış hatsız, tek katman)
T = {}


def tile(name):
    def d(f):
        T[name] = f
        return f
    return d


def _slab(c, seed, crack=0):
    c.r.seed(seed)
    c.box(0, 0, 15, 15, lo=0.5, hi=0.66, noise=0.05, top=False)
    ed = {1: ((0, 0, 7, 7), (8, 0, 15, 7), (0, 8, 15, 15)), 2: ((0, 0, 15, 7), (0, 8, 9, 15), (10, 8, 15, 15)),
          3: ((0, 0, 9, 9), (10, 0, 15, 9), (0, 10, 5, 15), (6, 10, 15, 15))}[seed]
    for x0, y0, x1, y1 in ed:
        k = c.r.uniform(-0.05, 0.05)
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                v = 0.6 + k + c.r.uniform(-0.05, 0.05)
                if x == x1 or y == y1:
                    v = 0.3
                elif x == x0 or y == y0:
                    v += 0.14
                c.put(x, y, "m", v)
    for i in range(crack):
        c.crack(4 + 5 * i, 2, 11, v=0.24)


@tile("slab0")
def _(c):
    _slab(c, 1)


@tile("slab1")
def _(c):
    _slab(c, 2)


@tile("slab2")
def _(c):
    _slab(c, 3, 2)
    for x, y in ((0, 0), (1, 0), (0, 1), (15, 15), (14, 15), (15, 14), (15, 13)):
        c.cut(x, y)


@tile("pit")
def _(c):
    for y in range(16):
        for x in range(16):
            c.put(x, y, "m", 0.24 + 0.05 * ((x * 7 + y * 3) % 5 == 0) + c.r.uniform(-0.04, 0.05))


@tile("inner")                                   # büyük yapıların iç zemini: koyu, düzgün döşeme
def _(c):
    for y in range(16):
        for x in range(16):
            v = 0.42 + c.r.uniform(-0.03, 0.03)
            if x == 15 or y == 15:
                v = 0.26
            elif x == 0 or y == 0:
                v = 0.52
            c.put(x, y, "m", v)
    for x, y in ((7, 7), (8, 7), (7, 8), (8, 8)):
        c.put(x, y, "m", 0.5)


@tile("roof")                                    # taş çatı
def _(c):
    for y in range(16):
        for x in range(16):
            row = y // 5
            v = 0.74 + c.r.uniform(-0.04, 0.04) - (0.26 if y % 5 == 4 else 0) - (0.18 if (x + row * 4) % 8 == 7 else 0)
            c.put(x, y, "m", v)


@tile("canopy")                                  # yaprak / şapka örtüsü
def _(c):
    for y in range(16):
        for x in range(16):
            q = math.sin(x * 0.785 + y * 0.39) + math.sin(y * 0.785 - x * 0.39)
            c.put(x, y, "m", 0.58 + 0.13 * q + c.r.uniform(-0.12, 0.12))


@tile("hide")                                    # henüz görülmemiş oda
def _(c):
    for y in range(16):
        for x in range(16):
            c.put(x, y, "m", 0.05 + 0.05 * c.r.random())


# yazıt işaretleri: Güneş, Ay, Yıldız, Dalga, Alev, Yaprak (9×9, beyaz; ışık rengiyle boyanır)
GLY = ["....#....|.#..#..#.|..#####..|..#####..|#########|..#####..|..#####..|.#..#..#.|....#....",
       "...###...|..###....|.###.....|.###.....|.###.....|.###.....|..###..#.|...#####.|....###..",
       "....#....|....#....|...###...|#########|.#######.|..#####..|..#####..|.##...##.|.#.....#.",
       ".........|.##...##.|####.####|#..###..#|.........|.##...##.|####.####|#..###..#|.........",
       "....#....|...##....|...###...|..####.#.|.####.##.|.#######.|.##.####.|.##..###.|..#####..",
       ".......##|....#####|..######.|.###.###.|.##.####.|.#.####..|.#####...|.###.....|#........"]


def gly_img(k):
    from PIL import Image
    im = Image.new("RGBA", (11, 11), (0, 0, 0, 0))
    rows = GLY[k].split("|")
    on = {(x + 1, y + 1) for y, r in enumerate(rows) for x, c in enumerate(r) if c == "#"}
    for x, y in on:
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                if (x + dx, y + dy) not in on:
                    im.putpixel((x + dx, y + dy), (20, 12, 24, 200))
    for x, y in on:
        im.putpixel((x, y), (255, 255, 255, 255))
    return im


def tile_img(n, new):
    from PIL import Image
    c = Cv(16, 16, 11)
    T[n](c)
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    for (x, y), (ro, col) in c.px.items():
        if not new:
            m = sum(col) / 3.0
            col = tuple(int((q * 0.85 + m * 0.15) * 0.93) for q in col)
        im.putpixel((x, y), tuple(col) + (255,))
    return im


def cv(name, seed=7):
    w, h, f = P[name]
    c = Cv(w, h, seed)
    f(c)
    return c


def render(name, new):
    return cv(name).layers(new)


def main():
    import json
    meta = {}
    for n in P:
        for d, new in ((SPR, False), (YT, True)):
            ly = render(n, new)
            for ro, im in ly.items():
                im.save(os.path.join(d, "s42_%s%s.png" % (n, "" if ro == "m" else "_" + ro)))
            meta[n] = {"w": P[n][0], "h": P[n][1], "r": "".join(r for r in "manc" if r in ly)}
    for n in T:
        for d, new in ((SPR, False), (YT, True)):
            tile_img(n, new).save(os.path.join(d, "s42t_%s.png" % n))
    for k in range(len(GLY)):
        for d in (SPR, YT):
            gly_img(k).save(os.path.join(d, "s42g_%d.png" % k))
    for n in ICONS:
        icon_img(n).save(os.path.join(SPR, "icon_%s.png" % n))
    with open(os.path.join(ROOT, "game", "v1042", "pieces.json"), "w") as f:
        json.dump(meta, f, separators=(",", ":"))
    return meta


def sheet(fn, new=True, k=3):
    from PIL import Image, ImageDraw, ImageFont
    from art42 import compose
    pal = [((128, 104, 74), (104, 176, 70), (120, 240, 110)), ((226, 184, 118), (246, 222, 160), (255, 176, 60)),
           ((176, 214, 240), (255, 255, 255), (110, 180, 255)), ((92, 74, 96), (240, 100, 50), (255, 120, 50))]
    names = list(P)
    f = ImageFont.truetype(os.path.join(ROOT, "assets", "fonts", sorted(q for q in os.listdir(os.path.join(ROOT, "assets", "fonts")) if q.endswith("ttf"))[0]), 13)
    W, x, y, rh = 1900, 10, 10, 0
    out = Image.new("RGB", (W, 6000), (92, 128, 76))
    d = ImageDraw.Draw(out)
    for i, n in enumerate(names):
        im = compose(render(n, new), *pal[i % 4])
        im = im.resize((im.width * k, im.height * k), Image.NEAREST)
        w = max(im.width, 70)
        if x + w > W - 10:
            x, y, rh = 10, y + rh + 26, 0
        out.paste(im, (x, y), im)
        d.text((x, y + im.height + 2), n, font=f, fill=(255, 255, 255))
        x += w + 14
        rh = max(rh, im.height)
    out.crop((0, 0, W, y + rh + 30)).save(fn)


if __name__ == "__main__":
    if "--sheet" in sys.argv:
        a = sys.argv[sys.argv.index("--sheet") + 1]
        sheet(a, "--klasik" not in sys.argv)
    else:
        print(len(main()), "parça")
