"""1.0.0.4.3 terk edilmiş kamp parçaları (52 biyomun kampları). 1.0.0.4.2 yapı parçalarıyla aynı katmanlı çizim:
m = biyomun taşı/ahşabı, a = biyomun süsü, c = biyomun ışığı, n = kendi rengi.
Çalıştır: python tools/make_v1043_camps.py [sheet.png]"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_v1042_objs as O  # noqa: E402

K = {}


def piece(name, w, h):
    def d(f):
        K["k_" + name] = O.P["k_" + name] = (w, h, f)
        return f
    return d


def poles(c, pts, wd=1):
    for x0, y0, x1, y1 in pts:
        c.line(x0, y0, x1, y1, "n", 0.55, "wood", wd, only=False)


# ================================================================ barınaklar
@piece("lean", 36, 26)                                      # dal barınak: eğik dallar, üstü yaprak
def _(c):
    c.poly([(4, 24), (30, 3), (34, 6), (34, 25)], "n", "dark", lo=0, hi=0.3)
    for k in range(8):
        c.line(2 + k * 3, 24 - k * 1.2, 22 + k * 1.6, 3 + k * 0.4, "n", 0.35 + 0.06 * (k % 3), "bark", 2, only=False)
    for k in range(26):
        x = 4 + c.r.randrange(22)
        y = 22 - int(x * 0.72) + c.r.randrange(-2, 4)
        c.ell(x, y, 3, 1.8, "a", lo=0.2, hi=0.9)
    poles(c, [(33, 4, 33, 25), (22, 2, 34, 5)], 2)


@piece("canvas", 40, 28)                                    # iki direkli bez çadır, çizgili
def _(c):
    c.poly([(9, 3), (33, 3), (39, 27), (2, 27)], "n", "cloth", shade=lambda u, w: 0.95 - 0.5 * u - 0.15 * w)
    for k in range(4):
        x = 11 + k * 6
        c.poly([(x, 3), (x + 3, 3), (x + 4 + (k - 1) * 1.6, 27), (x - 1 + (k - 2) * 1.6, 27)], "a", shade=lambda u, w: 0.85 - 0.4 * w)
    c.poly([(21, 8), (27, 27), (15, 27)], "n", "dark", lo=0, hi=0.3)
    c.poly([(15, 27), (21, 8), (17, 27)], "n", "cloth", lo=0.5, hi=0.95)
    poles(c, [(9, 0, 9, 4), (33, 0, 33, 4)], 1)
    c.line(8, 3, 34, 3, "n", 0.9, "cloth")


@piece("teepee", 34, 40)                                    # sivri çadır
def _(c):
    poles(c, [(12, 0, 18, 12), (21, 0, 15, 12), (17, 0, 17, 10)], 1)
    c.poly([(16, 7), (18, 7), (33, 39), (1, 39)], "n", "cloth", shade=lambda u, w: 1.0 - 0.75 * u)
    for y in (18, 20, 31, 33):
        hw = (y - 6) / 33.0 * 16
        for x in range(int(17 - hw), int(17 + hw) + 1):
            if (x + y // 2) % 4 < 2 or y in (18, 33):
                c.put(x, y, "a", 0.85 - 0.5 * (x - 17 + hw) / (2 * hw))
    c.poly([(17, 20), (23, 39), (12, 39)], "n", "dark", lo=0, hi=0.3)


@piece("yurt", 40, 28)                                      # keçe yuvarlak çadır
def _(c):
    c.cyl(3, 13, 36, 27, "n", "cloth", lo=0.3, hi=0.95)
    c.poly([(20, 1), (39, 13), (1, 13)], "a", shade=lambda u, w: 0.95 - 0.65 * u)
    c.ell(20, 3, 4, 2, "n", "wood")
    for x in range(3, 37):
        if (x // 3) % 2:
            c.put(x, 16, "a", 0.6)
            c.put(x, 17, "a", 0.45)
    c.box(16, 16, 23, 27, "n", "wood")
    c.box(18, 18, 21, 27, "n", "dark", lo=0, hi=0.3)


@piece("igloo", 40, 24)                                     # kar evi
def _(c):
    c.ell(19, 23, 18, 21, "a", lo=0.35, hi=1.0, clip=lambda x, y: y < 24)
    c.bricks(0, 0, 39, 23, 5, 9, 0.38, role="a")
    c.ell(30, 23, 9, 11, "a", lo=0.4, hi=1.0, clip=lambda x, y: y < 24)
    c.ell(31, 24, 5, 8, "n", "dark", lo=0, hi=0.3, clip=lambda x, y: y < 24)


@piece("awning", 42, 32)                                    # dört direkli gölgelik
def _(c):
    poles(c, [(4, 10, 4, 31), (37, 10, 37, 31), (11, 8, 11, 24), (30, 8, 30, 24)], 2)
    for x in range(1, 41):
        s = int(2.5 * math.sin((x - 1) / 40.0 * math.pi))
        for y in range(3 + s, 13 + s + (x // 4) % 2):
            c.put(x, y, "a" if (x // 5) % 2 else "n", 0.95 - 0.35 * (y - 3) / 10.0 - 0.2 * x / 40.0, None if (x // 5) % 2 else "cloth")
    c.box(14, 25, 28, 29, "a", lo=0.3, hi=0.7)              # halı
    c.box(16, 24, 21, 26, "n", "cloth")


@piece("hut", 38, 34)                                       # saz kulübe
def _(c):
    c.cyl(6, 17, 31, 33, "n", "bark", lo=0.25, hi=0.8)
    for x in range(7, 31, 3):
        c.line(x, 18, x, 33, "n", 0.2, "bark")
    c.poly([(19, 0), (37, 19), (1, 19)], "a", shade=lambda u, w: 1.0 - 0.7 * u)
    for k in range(40):
        x = c.r.randrange(3, 35)
        y = c.r.randrange(4, 19)
        if c.has(x, y):
            c.line(x, y, x + (1 if x > 19 else -1), y + 3, "a", 0.35)
    for x in range(1, 37, 2):
        c.put(x, 20, "a", 0.5)
    c.box(15, 21, 22, 33, "n", "dark", lo=0, hi=0.3)


@piece("stilt", 40, 40)                                     # kazıklı platform
def _(c):
    poles(c, [(6, 22, 6, 39), (32, 22, 32, 39), (14, 22, 14, 36), (25, 22, 25, 36)], 2)
    c.box(2, 20, 37, 24, "n", "wood")
    c.poly([(9, 6), (30, 6), (36, 13), (4, 13)], "a", shade=lambda u, w: 0.9 - 0.5 * u)
    poles(c, [(8, 12, 8, 20), (31, 12, 31, 20)], 1)
    c.box(10, 13, 29, 19, "n", "dark", lo=0, hi=0.35)
    c.box(12, 17, 21, 19, "n", "cloth")
    for y in range(25, 40, 3):
        c.line(18, y, 22, y, "n", 0.75, "wood", only=False)
    poles(c, [(17, 24, 17, 39), (23, 24, 23, 39)])


@piece("hammock", 42, 28)                                   # iki direk arası hamak
def _(c):
    poles(c, [(3, 2, 3, 27), (37, 2, 37, 27)], 2)
    for x in range(5, 37):
        s = 9 * math.sin((x - 5) / 32.0 * math.pi)
        for y in range(5):
            c.put(x, 8 + s + y * (0.4 + 0.12 * s), "a" if (x // 3) % 3 else "n", 0.95 - 0.13 * y - 0.2 * x / 40.0, None if (x // 3) % 3 else "cloth")
    c.poly([(1, 4), (20, 0), (40, 4), (40, 6), (1, 6)], "n", "cloth", shade=lambda u, w: 0.9 - 0.5 * u)
    c.ell(11, 13, 4, 2.4, "n", "cloth")


@piece("wagon", 42, 34)                                     # üstü örtülü araba
def _(c):
    c.ell(20, 14, 18, 13, "n", "cloth", lo=0.35, hi=1.0, clip=lambda x, y: y < 18)
    for x in (9, 16, 24, 31):
        for y in range(2, 18):
            if c.has(x, y):
                c.put(x, y, "a", 0.6)
    c.box(2, 18, 38, 24, "n", "wood")
    for x in (10, 30):
        c.ell(x, 27, 6, 6, "n", "wood", lo=0.2, hi=0.7)
        c.ell(x, 27, 3.6, 3.6, "n", "dark", lo=0, hi=0.4)
        c.line(x - 4, 27, x + 4, 27, "n", 0.6, "wood")
        c.line(x, 23, x, 31, "n", 0.6, "wood")
    c.line(38, 21, 41, 26, "n", 0.5, "wood", only=False)


@piece("boat", 44, 24)                                      # ters çevrilmiş kayık barınak
def _(c):
    c.ell(21, 16, 21, 15, "n", "wood", lo=0.25, hi=0.85, clip=lambda x, y: y < 17)
    for y in (6, 10, 14):
        for x in range(44):
            if c.has(x, y):
                c.put(x, y, "n", 0.22, "wood")
    for x in range(10, 33):
        c.put(x, 1 + int(((x - 21) / 9.0) ** 2), "a", 0.8)
    c.box(3, 17, 40, 19, "n", "dark", lo=0, hi=0.3)
    poles(c, [(5, 15, 5, 23), (37, 15, 37, 23), (21, 16, 21, 22)], 2)
    c.box(24, 18, 34, 21, "a", lo=0.3, hi=0.7)


@piece("shroom", 40, 36)                                    # mantar ev
def _(c):
    c.cyl(11, 16, 28, 35, "n", "bone", lo=0.35, hi=0.95)
    c.ell(20, 15, 19, 14, "a", lo=0.15, hi=0.95, clip=lambda x, y: y < 18)
    for x, y, r in ((10, 9, 2.6), (20, 5, 3), (30, 10, 2.4), (24, 13, 1.6), (15, 14, 1.5)):
        c.ell(x, y, r, r * 0.8, "n", "bone", lo=0.6, hi=1)
    c.ell(19, 35, 5, 11, "n", "wood", clip=lambda x, y: y < 36)
    c.ell(19, 35, 3.4, 9, "n", "dark", lo=0, hi=0.3, clip=lambda x, y: y < 36)
    c.box(25, 23, 27, 25, "c", lo=0.6, hi=1)


@piece("bone", 42, 30)                                      # kaburga kemikli post barınak
def _(c):
    c.poly([(6, 8), (35, 5), (39, 29), (2, 29)], "n", "bark", shade=lambda u, w: 0.8 - 0.5 * u)
    for k in range(5):
        x = 4 + k * 8
        for i in range(28):
            t = i / 27.0
            c.put(x + 3 * math.sin(t * 2.6) + 1, 2 + i, "n", 0.95 - 0.4 * t, "bone")
            c.put(x + 3 * math.sin(t * 2.6) + 2, 2 + i, "n", 0.7 - 0.4 * t, "bone")
    c.line(4, 4, 38, 2, "n", 0.8, "bone", 1, only=False)
    c.line(4, 5, 38, 3, "n", 0.5, "bone", 1, only=False)
    c.poly([(21, 12), (27, 29), (16, 29)], "n", "dark", lo=0, hi=0.3)
    for x, y in ((30, 14), (11, 17), (33, 21)):
        c.ell(x, y, 2, 2, "a", lo=0.4, hi=0.8)


@piece("rock", 40, 30)                                      # taş örme siper, bez kapı
def _(c):
    for x, y, r in ((5, 24, 5), (14, 25, 5), (26, 25, 5), (35, 24, 5), (6, 16, 5), (34, 16, 5), (9, 9, 5), (31, 9, 5)):
        c.ell(x, y, r, r * 0.9, noise=0.06)
    c.box(3, 2, 37, 8, lo=0.4, hi=0.85)
    c.crack(12, 2, 6)
    c.crack(28, 3, 5)
    c.box(11, 9, 29, 29, "n", "dark", lo=0, hi=0.3)
    c.poly([(11, 9), (23, 9), (17, 29), (11, 29)], "a", shade=lambda u, w: 0.9 - 0.5 * u)
    c.moss(0.4, 2)


@piece("cryst", 42, 34)                                     # kristaller arasına gerilmiş bez
def _(c):
    c.crystal(6, 33, 7, 30, -2)
    c.crystal(12, 33, 5, 18, 2)
    c.crystal(35, 33, 7, 26, 2)
    c.crystal(29, 33, 5, 14, -1)
    c.poly([(5, 11), (37, 13), (33, 21), (10, 20)], "n", "cloth", shade=lambda u, w: 0.95 - 0.45 * u - 0.2 * w)
    c.line(5, 11, 37, 13, "n", 0.95, "cloth")
    c.box(14, 21, 27, 30, "n", "dark", lo=0, hi=0.3)
    c.box(15, 27, 26, 30, "a", lo=0.4, hi=0.8)


@piece("mine", 40, 34)                                      # maden direkli siper, branda, fener
def _(c):
    c.box(5, 8, 34, 32, "n", "dark", lo=0, hi=0.35)
    c.poly([(8, 9), (31, 9), (26, 20), (8, 24)], "a", shade=lambda u, w: 0.85 - 0.45 * u)
    c.box(2, 4, 6, 33, "n", "wood")
    c.box(33, 4, 37, 33, "n", "wood")
    c.box(0, 1, 39, 6, "n", "wood", lo=0.3, hi=0.8)
    c.line(6, 11, 11, 6, "n", 0.6, "wood", 2, only=False)
    c.line(32, 11, 27, 6, "n", 0.6, "wood", 2, only=False)
    c.line(28, 7, 28, 11, "n", 0.4, "iron", only=False)
    c.box(26, 11, 30, 16, "n", "iron")
    c.box(27, 12, 29, 15, "c", lo=0.8, hi=1)
    c.box(9, 28, 24, 32, "n", "cloth")


@piece("dome", 42, 30)                                      # metal çerçeveli cam kubbe (zehirli ve sıcak yerler)
def _(c):
    c.ell(20, 29, 20, 28, "c", lo=0.25, hi=0.9, clip=lambda x, y: y < 30)
    for a in (-0.95, -0.45, 0.0, 0.45, 0.95):
        for i in range(60):
            t = i / 59.0 * math.pi / 2
            c.put(20 + math.sin(a) * 19.4 * math.cos(t) ** 0.9, 29 - 27.4 * math.sin(t), "n", 0.75 - 0.2 * a, "iron")
    for y in (12, 21):
        for x in range(42):
            if c.has(x, y):
                c.put(x, y, "n", 0.6, "iron")
    c.box(0, 27, 40, 29, "n", "iron", lo=0.3, hi=0.8)
    c.box(15, 14, 25, 29, "n", "iron", lo=0.3, hi=0.8)
    c.box(17, 16, 23, 28, "a", lo=0.3, hi=0.8)
    c.ell(20, 21, 2, 2, "n", "iron", lo=0.6, hi=1)


@piece("root", 42, 34)                                      # kök kovuğu
def _(c):
    c.ell(20, 22, 19, 20, "n", "bark", lo=0.12, hi=0.85, clip=lambda x, y: y < 34)
    for k in range(6):
        x = 4 + k * 7
        c.line(20 + (x - 20) * 0.3, 4, x, 33, "n", 0.7 if k % 2 else 0.2, "bark", 2)
    c.ell(20, 32, 8, 15, "n", "dark", lo=0, hi=0.3, clip=lambda x, y: y < 34)
    c.box(14, 29, 26, 33, "n", "cloth")
    for x in range(3, 38, 4):
        c.ell(x, 5 + abs(x - 20) * 0.62, 4, 2.6, "a", lo=0.3, hi=0.95)


@piece("bell", 40, 38)                                      # çan çadır, tepesinde flama
def _(c):
    poles(c, [(20, 0, 20, 8)])
    c.poly([(21, 0), (30, 3), (21, 6)], "a", lo=0.5, hi=0.95)
    c.poly([(19, 7), (22, 7), (36, 24), (4, 24)], "n", "cloth", shade=lambda u, w: 1.0 - 0.65 * u)
    c.cyl(4, 24, 35, 37, "n", "cloth", lo=0.35, hi=0.9)
    for x in range(4, 36):
        c.put(x, 24, "a", 0.8)
        if (x // 2) % 2:
            c.put(x, 25, "a", 0.6)
            c.put(x, 26, "a", 0.5)
    c.poly([(20, 18), (25, 37), (15, 37)], "n", "dark", lo=0, hi=0.3)
    c.poly([(20, 18), (17, 37), (13, 37)], "n", "cloth", lo=0.6, hi=1)


# ================================================================ kamp eşyaları
@piece("stew", 22, 24)
def _(c):
    poles(c, [(2, 23, 11, 0), (20, 23, 11, 0)])
    c.line(11, 1, 11, 9, "n", 0.4, "iron", only=False)
    for x, y in ((7, 21), (11, 20), (14, 21), (10, 22)):
        c.ell(x, y, 2.6, 2, "n", "fire", lo=0.3, hi=1)
    c.ell(11, 14, 7, 5.4, "n", "iron", lo=0.02, hi=0.6)
    c.ell(11, 10, 6, 1.8, "a", lo=0.4, hi=0.9)


@piece("roll", 24, 12)
def _(c):
    c.box(2, 3, 21, 11, "a", lo=0.3, hi=0.85)
    for x in (7, 14):
        c.line(x, 4, x, 11, "a", 0.3)
    c.ell(20, 7, 3.4, 4, "n", "cloth", lo=0.5, hi=1)


@piece("log", 26, 12)
def _(c):
    c.box(2, 3, 21, 10, "n", "bark", lo=0.2, hi=0.75)
    c.ell(21, 7, 3.4, 4, "n", "wood", lo=0.5, hi=0.95)
    c.ell(21, 7, 1.6, 2, "n", "wood", lo=0.2, hi=0.5)


@piece("rack", 26, 26)                                      # post germe askısı
def _(c):
    poles(c, [(3, 2, 3, 25), (21, 2, 21, 25), (1, 4, 24, 4), (2, 22, 23, 22)], 2)
    c.poly([(6, 7), (12, 6), (19, 7), (18, 14), (20, 20), (12, 19), (5, 20), (7, 14)], "n", "bark", shade=lambda u, w: 0.9 - 0.5 * u)
    for x, y in ((9, 10), (14, 12), (10, 15), (16, 16)):
        c.ell(x, y, 1.6, 1.2, "a", lo=0.4, hi=0.8)


@piece("fish", 28, 22)                                      # balık askısı
def _(c):
    poles(c, [(2, 1, 2, 21), (24, 1, 24, 21), (0, 3, 27, 3)], 2)
    for i, x in enumerate((7, 13, 19)):
        c.ell(x, 9, 2.4, 5, "n", "blue" if i % 2 else "iron", lo=0.3, hi=0.95)
        c.poly([(x - 2, 14), (x + 3, 14), (x + 3, 17), (x - 2, 17)], "n", "blue" if i % 2 else "iron", lo=0.3, hi=0.8)
        c.put(x - 1, 6, "n", 0.0, "dark")


@piece("table", 28, 18)                                     # harita masası
def _(c):
    poles(c, [(4, 9, 4, 17), (22, 9, 22, 17)], 2)
    c.box(1, 3, 26, 10, "n", "wood")
    c.box(5, 2, 19, 8, "n", "cloth", lo=0.6, hi=1)
    c.line(7, 6, 11, 4, "n", 0.4, "red")
    c.line(12, 5, 16, 6, "n", 0.4, "red")
    c.ell(22, 4, 1.8, 2.6, "c", lo=0.5, hi=1)


@piece("tools", 24, 24)                                     # alet sehpası
def _(c):
    c.line(6, 2, 6, 22, "n", 0.6, "wood", 2, only=False)
    c.line(1, 5, 6, 2, "n", 0.8, "iron", 2, only=False)
    c.line(7, 2, 12, 6, "n", 0.6, "iron", 2, only=False)
    c.line(17, 1, 15, 16, "n", 0.6, "wood", 2, only=False)
    c.poly([(12, 14), (18, 15), (17, 22), (12, 21)], "n", "iron", lo=0.3, hi=0.9)
    c.box(2, 12, 21, 14, "n", "bark")
    poles(c, [(2, 12, 2, 23), (21, 12, 21, 23)])


@piece("barrel", 16, 20)
def _(c):
    c.cyl(2, 2, 13, 19, "n", "wood")
    c.ell(8, 3, 6, 2, "n", "wood", lo=0.4, hi=0.8)
    for y in (6, 15):
        for x in range(2, 14):
            c.put(x, y, "n", 0.75 - 0.04 * x, "iron")
    c.box(6, 9, 9, 12, "a", lo=0.5, hi=0.9)


@piece("pack", 16, 18)                                      # sırt çantası
def _(c):
    c.ell(8, 10, 7, 8, "n", "bark", lo=0.25, hi=0.9)
    c.box(1, 0, 14, 4, "a", lo=0.4, hi=0.9)
    c.box(4, 10, 11, 15, "n", "wood", lo=0.3, hi=0.7)
    c.box(7, 11, 8, 12, "n", "gold", lo=0.6, hi=1)


@piece("lamp", 16, 32)
def _(c):
    poles(c, [(4, 1, 4, 31)], 2)
    poles(c, [(4, 2, 12, 2)])
    c.line(11, 3, 11, 5, "n", 0.4, "iron", only=False)
    c.box(8, 6, 14, 8, "n", "iron")
    c.box(8, 9, 14, 14, "c", lo=0.7, hi=1)
    c.box(8, 15, 14, 16, "n", "iron")


@piece("flag", 20, 34)
def _(c):
    poles(c, [(3, 0, 3, 33)], 2)
    for x in range(5, 19):
        for y in range(3, 15):
            if y - 3 < 12 - max(0, x - 13) * 0.8:
                c.put(x, y + int(1.3 * math.sin(x * 0.6)), "a", 0.9 - 0.03 * x - 0.02 * y)
    c.ell(11, 9, 2.6, 2.6, "n", "cloth", lo=0.6, hi=1)


@piece("scope", 22, 24)                                     # dürbün sehpası
def _(c):
    poles(c, [(11, 10, 3, 23), (11, 10, 19, 23), (11, 10, 11, 23)])
    c.poly([(1, 7), (17, 0), (20, 5), (4, 12)], "n", "gold", shade=lambda u, w: 0.9 - 0.6 * w)
    c.ell(18, 3, 2, 3, "c", lo=0.5, hi=1)


@piece("chest", 22, 18)                                     # kamp sandığı
def _(c):
    c.box(1, 7, 20, 17, "n", "wood")
    c.ell(11, 8, 10, 7, "n", "wood", lo=0.3, hi=0.95, clip=lambda x, y: y < 8)
    for x in (4, 16):
        c.box(x, 2, x + 1, 17, "n", "iron", lo=0.4, hi=0.8)
    c.line(1, 8, 20, 8, "n", 0.1, "wood")
    c.box(9, 7, 12, 11, "a", lo=0.6, hi=0.95)


def main():
    meta = {}
    for n in K:
        for d, new in ((O.SPR, False), (O.YT, True)):
            ly = O.render(n, new)
            for ro, im in ly.items():
                im.save(os.path.join(d, "s42_%s%s.png" % (n, "" if ro == "m" else "_" + ro)))
            meta[n] = {"w": O.P[n][0], "h": O.P[n][1], "r": "".join(r for r in "manc" if r in ly)}
    p = os.path.join(O.ROOT, "game", "v1043", "camp_pieces.json")
    with open(p, "w") as f:
        json.dump(meta, f, separators=(",", ":"))
    return meta


if __name__ == "__main__":
    print(len(main()), "parça")
    if len(sys.argv) > 1:
        for n in [n for n in O.P if n not in K]:
            del O.P[n]
        O.sheet(sys.argv[1])
