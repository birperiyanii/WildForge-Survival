"""1.0.0.4.3 Tarım ve Doğa çizimleri: çiftlik hayvanları, maden yaratıkları, çiftlik ve kasaba yapıları, makineler, süsler, simgeler.
Tek çizim: assets/sprites; bütün paketler bunu kullanır. python tools/make_v1043_ever.py"""
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, ROOT)
import make_v040 as M  # noqa: E402
import make_v1043_farm as F  # noqa: E402
from pixelart import ramp, hexc, GOLD, LEAF, STONE, BARK, FIRE  # noqa: E402
from PIL import Image  # noqa: E402

SPR = os.path.join(ROOT, "assets", "sprites")
C = M.Canvas
K = hexc("1c1420")
WH = ramp("8c8a94", "b4b2ba", "d6d4d8", "ecebec", "fbfaf6", "ffffff")
CREAM = ramp("7a6a4e", "a08e6a", "c4b28a", "dccca6", "eee2c4", "fbf5e2")
RUST = ramp("3e1610", "642416", "8e3a20", "b45430", "d07448", "eaa074")
BLK = ramp("0e0e16", "1c1c28", "2c2c3a", "40404f", "585868", "787888")
GOLDF = ramp("6a420c", "9a6614", "cc9224", "eebc40", "ffde78", "fff4c0")
BROWN = ramp("2e1c12", "4d2f1c", "71472a", "96633b", "b98454", "d9ab7c")
PINK = ramp("7a3440", "a85460", "d07c86", "eaa0a6", "f8c4c4", "ffe4e0")
NIGHT = ramp("141a40", "222c64", "344690", "4c68b8", "7696dc", "b4ccf8")
CLOUD = ramp("7888b0", "9cacd0", "c0cee8", "dce6f6", "f0f6ff", "ffffff")
GREY = ramp("3a3a44", "565662", "767684", "9898a4", "bcbcc6", "dedee4")
RED = ramp("4a0e12", "74181c", "a02828", "c84038", "e46a56", "f6a088")
GRN = ramp("12301c", "1c4a2a", "2a6a3c", "3e8a50", "60ac6c", "92cc94")
TEAL = ramp("0c3238", "14505a", "20747e", "34989e", "5cbcbc", "98dcd6")
BLU = ramp("16264e", "243e7c", "365ca8", "5082cc", "7caae6", "b4d4fa")
PURP = ramp("24104a", "3a1c70", "5a3096", "7a4cba", "9c74d6", "c4a6ee")
SANDR = ramp("5a4020", "80602e", "a88446", "c8a462", "e2c488", "f4e0b0")
IRON = ramp("22262e", "3a404c", "565e6e", "788294", "a0aabc", "ccd4e0")
WD = ramp("3b2414", "5c3a20", "7e532f", "a06e40", "c08d58", "dcb07a")
GLASSC = (hexc("9fd8ee"), hexc("d4f2fc"), hexc("6fb4d4"))


def out(c, name):
    (c.img if hasattr(c, "img") else c).save(os.path.join(SPR, name + ".png"))


# ====================================================================== çiftlik hayvanları (sağa bakar)
def hen(r, f, comb=RED, star=False, tail=None):
    c = C(16, 15, 21 + f)
    d = f
    c.shadow(8, 14, 5, 1, 70)
    for x in (6, 9):
        c.vline(x + (1 if (x == 6) ^ bool(f) else 0), 11, 13, hexc("d88a28"))
    c.blob(7.4, 8.2, 5, 3.6, r, light=0.62)
    for i in range(3):                                         # kuyruk
        c.line(3, 7, 1 + i, 3 + i, (tail or r)[2 + i % 2]); c.line(4, 7, 2 + i, 3 + i, (tail or r)[3])
    c.blob(11.4, 5 + d, 2.5, 2.6, r, light=0.7)
    c.line(5, 8, 8, 9, r[1]); c.line(5, 9, 7, 10, r[2])        # kanat
    c.put(12, 4 + d, K)
    c.put(14, 5 + d, hexc("f0a030")); c.put(14, 6 + d, hexc("c87820")); c.put(13, 7 + d, comb[3])
    c.hline(10, 12, 2 + d, comb[3]); c.put(10, 1 + d, comb[4]); c.put(12, 1 + d, comb[4])
    if star:
        for x, y in ((6, 6), (9, 8), (4, 9), (2, 4)):
            c.put(x, y, hexc("fff4a0"))
        c.put(7, 5, hexc("fffce0")); c.put(6, 5, hexc("ffe27a")); c.put(8, 5, hexc("ffe27a")); c.put(7, 4, hexc("ffe27a"))
    c.outline(0.5)
    return c


def duck(r, f, head=None):
    c = C(17, 15, 41 + f)
    c.shadow(8, 14, 6, 1, 70)
    for x in (6, 9):
        c.vline(x + (1 if (x == 6) ^ bool(f) else 0), 11, 12, hexc("e88a20")); c.hline(x, x + 1, 13, hexc("e88a20"))
    c.blob(7, 9, 5.6, 3.2, r, light=0.62)
    c.line(1, 6, 3, 8, r[3]); c.put(1, 5, r[4])
    c.blob(12, 4.6 + f, 2.4, 2.5, head or r, light=0.7)
    c.rect(11, 6 + f, 12, 8, (head or r)[3])
    if head:
        c.hline(10, 13, 8, WH[4])
    c.hline(14, 16, 5 + f, hexc("f0a030")); c.hline(14, 15, 6 + f, hexc("c87820"))
    c.put(12, 4 + f, K)
    c.line(4, 9, 8, 10, r[1]); c.line(4, 8, 8, 8, r[4])
    c.outline(0.5)
    return c


def bunny(r, f):
    c = C(17, 16, 61 + f)
    c.shadow(8, 15, 6, 1, 70)
    c.blob(7, 10.4 - f * .4, 5.8, 4.4, r, light=0.62, noise=0.16)
    c.blob(12, 8, 3, 2.8, r, light=0.7, noise=0.1)
    for x in (10, 12):
        c.vline(x, 1 + f, 6, r[3]); c.vline(x + 1, 2 + f, 6, PINK[3])
    c.blob(1.6, 11, 1.6, 1.6, WH, light=0.8, noise=0.1)
    c.put(13, 7, K); c.put(15, 9, PINK[2])
    c.hline(4, 6, 14, r[4]); c.hline(10, 12, 14, r[4])
    for x, y in ((4, 7), (7, 6), (9, 9), (5, 11), (8, 12)):
        c.put(x, y, r[5])
    c.outline(0.5)
    return c


def cow(r, f, spots=None, hair=False, horn=CREAM):
    c = C(31, 26, 81 + f)

    def ex(c):
        if spots:
            for x, y, a, b in ((9, 10, 3.2, 2.6), (17, 13, 2.6, 2.2), (14, 8, 1.8, 1.2)):
                c.blob(x, y, a, b, spots, light=0.5, noise=0.03)
        if hair:
            for x in range(5, 22):
                h = 2 + (x * 5) % 3
                c.vline(x, 15, 15 + h, r[1 + (x % 3)])
            for x in range(23, 28):
                c.vline(x, 4, 7 + x % 2, r[2 + x % 2])
        c.blob(22, 9.4, 3, 3.4, spots and WH or r, light=0.55, noise=0.05)
        c.blob(26, 7.6, 3.4, 3.4, r, light=0.7, noise=0.05)
        c.rect(27, 9, 29, 11, PINK[4]); c.put(29, 10, PINK[1]); c.put(28, 11, PINK[2])
        c.put(26, 7, K)
        c.line(23, 4, 22, 2, horn[4]); c.line(27, 4, 29, 2, horn[4])
        c.rect(13, 17, 16, 18, PINK[4])
    M.quad(c, r, (13, 11.5, 9, 5.4), (26, 7.6, 3.4), (6, 9, 17, 20), 7, f, tail=lambda c: (c.line(4, 9, 2, 16, r[2]), c.rect(1, 16, 2, 18, r[0])),
           ears=lambda c: (c.hline(21, 22, 6, r[2]),), extra=ex, leg_r=r)
    return c


def goat(r, f):
    c = C(25, 22, 101 + f)

    def ex(c):
        c.blob(17, 8.4, 2.4, 2.8, r, light=0.55, noise=0.05); c.blob(20, 6.6, 2.8, 2.8, r, light=0.7, noise=0.05)
        c.put(20, 6, K); c.put(23, 8, PINK[1])
        c.line(18, 3, 15, 0, GREY[3]); c.line(20, 3, 18, 0, GREY[4])
        c.vline(20, 9, 11, r[4]); c.vline(21, 9, 12, r[5]); c.put(21, 13, r[3])                         # sakal
        c.rect(10, 14, 12, 15, PINK[4])
    M.quad(c, r, (10.5, 10, 6.6, 4.2), (20, 6.6, 2.8), (5, 7, 13, 15), 7, f, tail=lambda c: (c.line(4, 8, 2, 5, r[4]),),
           ears=lambda c: (c.hline(16, 17, 6, r[2]),), extra=ex, leg_r=r)
    return c


def sheep(wool, face, f, cloud=False):
    c = C(26, 22, 121 + f)
    c.shadow(12, 21, 9, 1.4, 75)
    for i, x in enumerate((7, 9, 15, 17)):
        c.rect(x + (1 if (i % 2) ^ f else 0), 14, x + 1 + (1 if (i % 2) ^ f else 0), 19, face[1])
    for x, y, a in ((7, 9, 4.6), (12, 7.6, 5.2), (16.5, 9, 4.6), (9, 12, 4.6), (15, 12, 4.4)):
        c.blob(x, y, a, a * .8, wool, light=0.66, noise=0.12)
    if cloud:
        for x, y in ((5, 6), (11, 3), (17, 5), (20, 10), (3, 11)):
            c.blob(x, y, 2.2, 1.9, wool, light=0.8, noise=0.05)
        for x, y in ((8, 14), (13, 15), (17, 14)):
            c.put(x, y, NIGHT[4])
    c.blob(21.4, 9 + f * .5, 2.9, 3.1, face, light=0.6, noise=0.02)
    c.blob(20.4, 6 + f * .5, 2.4, 1.6, wool, light=0.8, noise=0.06)
    c.hline(17, 18, 9, face[2]); c.put(22, 8, K if face is not BLK else WH[5]); c.put(24, 11, PINK[2])
    c.outline(0.5)
    return c


def pig(r, f, spots=False):
    c = C(25, 19, 141 + f)

    def ex(c):
        if spots:
            for x, y, a, b in ((7, 7, 2, 1.6), (13, 9, 2.2, 1.6), (10, 5, 1.4, 1)):
                c.blob(x, y, a, b, BLK, light=0.5, noise=0.02)
        c.rect(22, 9, 23, 11, PINK[3]); c.put(23, 9, PINK[1]); c.put(23, 11, PINK[1])
        c.put(20, 7, K); c.line(17, 4, 18, 6, r[2]); c.line(20, 4, 20, 5, r[2])
    M.quad(c, r, (10, 8.6, 7.6, 5), (19.4, 8.4, 3.4), (5, 8, 13, 15), 4, f, tail=lambda c: (c.put(1, 6, r[3]), c.put(2, 5, r[2]), c.put(1, 4, r[3]), c.put(2, 7, r[2])),
           extra=ex, leg_r=r)
    return c


def livestock():
    L = {}
    for f in (0, 1):
        for v, a in (("white", (WH,)), ("red", (RUST,)), ("black", (BLK,)), ("gold", (GOLDF, f, RED))):
            L["chicken@%s_%d" % (v, f)] = hen(a[0], f)
        L["star_hen@star_%d" % f] = hen(NIGHT, f, GOLDF, True, PURP)
        L["duck@white_%d" % f] = duck(WH, f)
        L["duck@green_%d" % f] = duck(BROWN, f, GRN)
        L["rabbit@cream_%d" % f] = bunny(CREAM, f)
        L["rabbit@grey_%d" % f] = bunny(GREY, f)
        L["cow@pied_%d" % f] = cow(WH, f, BLK)
        L["cow@brown_%d" % f] = cow(RUST, f)
        L["cow@shaggy_%d" % f] = cow(ramp("5a2c10", "844618", "ac6424", "cc8438", "e4a458", "f6cc8c"), f, hair=True)
        L["goat@white_%d" % f] = goat(WH, f)
        L["goat@brown_%d" % f] = goat(BROWN, f)
        L["sheep@white_%d" % f] = sheep(WH, CREAM, f)
        L["sheep@black_%d" % f] = sheep(GREY, BLK, f)
        L["cloud_sheep@cloud_%d" % f] = sheep(CLOUD, NIGHT, f, True)
        L["pig@pink_%d" % f] = pig(PINK, f)
        L["pig@spot_%d" % f] = pig(PINK, f, True)
    for k, c in L.items():
        out(c, "ev_l_" + k)
        kind, _s, r = k.partition("@")
        v, f = r.split("_")
        if v in ("white", "star", "cream", "pied", "cloud", "pink"):
            out(c, "ev_l_%s_%s" % (kind, f))
    # normal oyunda doğada gezenler: Yeşilbaş ile Ak Ördek, Ak ile Kahve Keçi
    for f in (0, 1):
        for a, b in (("duck_%d", "duck@green_%d"), ("duck@white_%d", "duck@white_%d"), ("goat_%d", "goat@white_%d"), ("goat@brown_%d", "goat@brown_%d")):
            out(L[b % f], a % f)
    return ["ev_l_" + k for k in L]


# ====================================================================== maden ve doğa yaratıkları
def jelly(r, f, inner=None, eyes=K, w=16, h=14, crown=False):
    c = C(w, h, 161 + f)
    cx = w / 2.0 - .5
    sq = f * h * .09
    c.shadow(cx, h - 1, w / 2 - 1.5, max(1, h * .08), 80)
    c.blob(cx, h * .58 + sq * .5, w / 2 - 1.4 + sq * .5, h * .42 - sq * .5, r, light=0.62, noise=0.03, flat_bottom=h - 2)
    c.blob(cx - w * .24, h * .32 + sq, w * .08, h * .05, [r[5]] * 2, light=1, noise=0)                  # parıltı
    if inner:
        inner(c, sq)
    ex = w * .14
    for s in (-1, 1):
        x, y = int(round(cx + s * ex + 1)), int(h * .6 + sq)
        n = max(1, w // 16)
        c.rect(x, y, x + n - 1, y + n, eyes)
        c.put(x, y, WH[5])
    c.hline(int(cx), int(cx) + max(1, w // 16), int(h * .6 + sq) + max(2, h // 7), r[0])
    if crown:
        y = int(h * .16 + sq)
        for i in range(-6, 7):
            c.vline(int(cx) + i, y - (4 if i % 4 == 0 else 1 + (abs(i) % 2)), y + 2, GOLD[3 if i % 3 else 4])
        for i in (-4, 0, 4):
            c.put(int(cx) + i, y, RED[4])
    c.outline(0.5)
    return c


def crystal_in(c, sq):
    for x, y in ((6, 6), (9, 8)):
        c.vline(x, y + int(sq), y + 3 + int(sq), hexc("e8d8ff")); c.put(x + 1, y + 1 + int(sq), hexc("b48cf0"))


def ember_in(c, sq):
    for x, y in ((4, 9), (10, 10), (7, 5)):
        c.put(x, y + int(sq), FIRE[4]); c.put(x, y - 1 + int(sq), FIRE[5])
    c.put(7, 1, FIRE[3]); c.put(8, 0, FIRE[4]); c.put(5, 2, FIRE[2])


def queen_in(c, sq):
    for x, y, r in ((13, 17, GRN), (29, 19, BLU), (22, 25, GOLDF)):
        c.blob(x, y + sq, 3, 2.6, r, light=0.7, noise=0)
        c.put(x, int(y + sq), K); c.put(x + 2, int(y + sq), K)


def flit(f):
    c = C(19, 12, 181)
    w = PURP
    y = 5
    for s in (-1, 1):
        if f:
            pts = ((2, 5), (4, 6), (6, 8), (8, 7))
        else:
            pts = ((2, 3), (4, 1), (6, 0), (8, 2))
        for x, yy in pts:
            c.vline(9 + s * x, min(y, yy), max(y + 1, yy), w[1 + x % 3]); c.vline(9 + s * (x - 1), min(y, yy), y + 1, w[2])
    c.blob(9, 6, 3, 3, w, light=0.6)
    c.put(7, 2, w[3]); c.put(11, 2, w[3]); c.put(7, 3, w[2]); c.put(11, 3, w[2])
    c.put(8, 5, hexc("ffd24a")); c.put(10, 5, hexc("ffd24a")); c.put(8, 8, WH[5]); c.put(10, 8, WH[5])
    c.outline(0.5)
    return c


def shade(f):
    c = C(17, 21, 191 + f)
    r = ramp("0c0a18", "1a1630", "2a2448", "3c3462", "544a84", "7a6cb0")
    c.shadow(8, 20, 5, 1, 90)
    c.blob(8, 8, 5.6, 6.4, r, light=0.5, noise=0.06)
    for x in range(3, 14):
        c.vline(x, 8, 15 + ((x + f * 2) % 4) + (1 if 5 < x < 11 else 0), r[1 + (x % 3)])
    c.rect(5, 6, 11, 10, r[0])
    for x in (6, 10):
        c.put(x, 8, hexc("6af0ff")); c.put(x, 7, hexc("c8fcff"))
    c.line(13, 9, 15, 12 - f, r[3]); c.line(2, 9, 0, 12 - (1 - f), r[3])
    c.put(8, 1, r[4]); c.put(9, 0, r[3])
    c.outline(0.45)
    return c


def shell(f):
    c = C(23, 17, 201 + f)
    c.shadow(11, 16, 9, 1.2, 80)
    for i, x in enumerate((5, 9, 13, 16)):
        c.vline(x + (1 if (i % 2) ^ f else 0), 11, 14, BROWN[1])
    c.blob(10, 9, 8, 6.4, IRON, light=0.62, flat_bottom=13)
    for x in (6, 10, 14):
        c.line(x, 3, x - 1, 12, IRON[1])
    c.hline(3, 17, 12, IRON[0]); c.hline(3, 17, 11, IRON[4])
    for x, y in ((8, 6), (12, 7), (5, 9), (15, 9)):
        c.put(x, y, hexc("e08a40")); c.put(x + 1, y, hexc("b05a24"))
    c.blob(19, 10, 2.6, 2.4, BROWN, light=0.6)
    c.put(20, 9, hexc("ffd24a")); c.line(20, 7, 22, 5, BROWN[2])
    c.outline(0.5)
    return c


def spirit(f):
    c = C(13, 16, 211)
    c.blob(6, 9 - f, 4, 4.6, ramp("4a8a4a", "74b464", "a4d888", "ccf2ac", "ecffd4", "ffffff"), light=0.75, noise=0.02)
    c.line(6, 4 - f, 4, 1, LEAF[3]); c.line(6, 4 - f, 9, 1, LEAF[4]); c.put(4, 1 - 0, LEAF[5]); c.put(9, 0, LEAF[5])
    c.put(5, 9 - f, K); c.put(8, 9 - f, K); c.put(4, 11 - f, PINK[3]); c.put(9, 11 - f, PINK[3])
    c.put(2, 13 + f, hexc("d8ffb0")); c.put(10, 14 - f, hexc("d8ffb0")); c.put(6, 15, hexc("d8ffb0"))
    c.outline(0.6)
    return c


def strider(f):
    c = C(17, 10, 221)
    for x, d in ((3, -2), (7, 0), (11, 2)):
        c.line(x + 1, 5, x + d - (1 if f else 0), 9, BROWN[1]); c.line(x + 1, 5, x + d + (0 if f else 2), 9, BROWN[2])
    c.blob(7, 4, 5, 2, TEAL, light=0.6)
    c.blob(13, 3.4, 1.8, 1.6, TEAL, light=0.7); c.put(14, 3, K); c.line(14, 2, 16, 0, TEAL[2])
    c.hline(4, 9, 3, TEAL[5])
    c.outline(0.55)
    return c


def moth(f):
    c = C(15, 12, 231)
    r = ramp("8a5a18", "b88428", "e4b040", "f8d470", "fff0a8", "fffce4")
    for s in (-1, 1):
        if f:
            c.blob(7 + s * 3, 6, 2, 4, r, light=0.7)
        else:
            c.blob(7 + s * 4, 4, 3, 3, r, light=0.75); c.blob(7 + s * 3, 8, 2, 2, r, light=0.6)
        c.put(7 + s * 4, 4, BROWN[1])
    c.vline(7, 3, 9, BROWN[2]); c.put(6, 1, BROWN[3]); c.put(8, 1, BROWN[3])
    c.outline(0.6)
    return c


def hopper(f):
    c = C(16, 14, 241)
    y = 1 if not f else -1
    c.shadow(7, 13, 5, 1, 70)
    c.blob(7, 8 + y * .5, 4.6, 3, ramp("6a2c0c", "a04a14", "d06c1c", "f0922c", "ffbc58", "ffe0a0"), light=0.62)
    c.line(3, 8, 1, 4, RUST[3]); c.line(1, 4, 3, 11, RUST[2])
    c.line(2, 6, 8, 3, LEAF[3]); c.line(3, 6, 8, 4, hexc("e0a030")); c.put(8, 3, hexc("ffd060"))
    c.blob(12, 6 + y * .5, 2.2, 2, ramp("6a2c0c", "a04a14", "d06c1c", "f0922c", "ffbc58"), light=0.7)
    c.put(13, 6, K); c.line(12, 3, 15, 1, RUST[2]); c.vline(9, 11, 12, RUST[1])
    c.outline(0.5)
    return c


def creatures():
    for f in (0, 1):
        S = {"ev_jelly": jelly(GRN, f), "ev_jelly_ice": jelly(ramp("2a4a8a", "3c6cb8", "5c98dc", "8cc4f4", "c0e4ff", "f0faff"), f, crystal_in),
             "ev_jelly_fire": jelly(ramp("5a1408", "8c2410", "c0401c", "e8682c", "ff9c48", "ffd894"), f, ember_in),
             "ev_jelly_gold": jelly(GOLDF, f), "ev_queen": jelly(ramp("3a1450", "5c2478", "843ca0", "ac5cc4", "d08ce4", "f4ccff"), f, queen_in, w=46, h=38, crown=True),
             "ev_flit": flit(f), "ev_shade": shade(f), "ev_shell": shell(f), "ev_spirit": spirit(f), "ev_strider": strider(f), "ev_moth": moth(f), "ev_hopper": hopper(f)}
        for k, c in S.items():
            out(c, "%s_%d" % (k, f))


# ====================================================================== yapılar
def door(c, x0, x1, y0, y1, R=WD, arch=True):
    c.rect(x0, y0, x1, y1, R[0]); c.rect(x0 + 1, y0 + 1, x1 - 1, y1, R[2])
    c.vline((x0 + x1) // 2, y0 + 1, y1, R[1]); c.hline(x0 + 1, x1 - 1, (y0 + y1) // 2, R[1])
    if arch:
        c.put(x0, y0, R[1]); c.put(x1, y0, R[1])
    c.put(x1 - 2, (y0 + y1) // 2 + 1, GOLD[3])


def chim(c, x, y0, y1, smoke=True):
    c.rect(x, y0, x + 4, y1, M.BRICK[2]); c.vline(x, y0, y1, M.BRICK[1]); c.hline(x - 1, x + 5, y0, M.BRICK[4])
    if smoke:
        c.blob(x + 2, y0 - 3, 2.2, 1.6, WH, light=0.7, noise=0.02)


def flowers(c, x0, x1, y, n=5):
    c.hline(x0, x1, y, LEAF[2]); c.hline(x0, x1, y + 1, LEAF[1])
    for i in range(n):
        x = x0 + int((i + .5) * (x1 - x0) / n)
        c.put(x, y - 1, (RED[4], GOLDF[4], PURP[4], PINK[4])[i % 4]); c.put(x, y, LEAF[4])


def farmhouse(l):
    """Çiftlik Evi: 1 küçük kulübe, 2 mutfaklı, 3 iki katlı, 4 kilerli taş ev."""
    w, hh = 64, (46, 52, 66, 70)[l - 1]
    c = C(w, hh, 300 + l)
    y1 = hh - 3
    c.shadow(32, hh - 2, 29, 2.4, 80)
    R = (WD, WD, CREAM, STONE)[l - 1]
    roof = (ramp("5a3a1c", "7e5628", "a4783a", "c49a54", "dcbc7c"), RED, RED, BLU)[l - 1]
    x0, x1 = (12, 51) if l == 1 else (6, 57)
    top = y1 - 18
    M.walls(c, x0, top, x1, y1, R, "log" if l == 1 else "plank" if l == 2 else "adobe" if l == 3 else "brick")
    if l >= 3:
        M.walls(c, x0 + 6, top - 15, x1 - 6, top, CREAM, "adobe")
        for x in (x0 + 6, x0 + 18, x1 - 18, x1 - 6):
            c.vline(x, top - 15, top, WD[1])
        c.hline(x0, x1, top, WD[1]); c.hline(x0, x1, top + 1, WD[3])
        for x in (x0 + 10, 30, x1 - 14):
            M.window(c, x, top - 10)
        chim(c, x1 - 12, 6, 18)
        M.roof(c, x0 + 1, x1 - 1, 5, top - 14, roof)
        for x in range(x0, x1 + 1):                             # alt saçak
            c.put(x, top + 1, roof[2]); c.put(x, top + 2, roof[1])
    else:
        chim(c, x1 - 10, 5, 16)
        M.roof(c, x0 - 4, x1 + 4, 7, top + 1, roof, "thatch" if l == 1 else None)
    door(c, 28, 36, y1 - 12, y1)
    for x in (x0 + 5, x1 - 10):
        M.window(c, x, y1 - 12)
        flowers(c, x - 1, x + 5, y1 - 6, 3)
    if l == 1:                                                  # bakımsız ev: yamalı çatı, eğik tahta
        c.rect(20, 13, 26, 16, WD[4]); c.put(20, 13, K); c.put(26, 16, K); c.line(41, 20, 47, 18, WD[4])
    if l >= 4:
        c.rect(x0 + 1, y1 - 3, x0 + 5, y1, WD[1]); c.rect(44, y1 - 4, 50, y1, WD[2]); c.hline(44, 50, y1 - 2, IRON[3])
        c.vline(x0 + 8, 2, 12, WD[1]); c.rect(x0 + 9, 2, x0 + 14, 5, GOLD[3])
    c.outline(0.5)
    return c


def sign(c, animal, x, y):
    """Çatıdaki tabela: hayvanın kendi çizimi, koyu tahta üstünde."""
    a = animal.img.convert("RGBA")
    q = a.crop((0, 0, a.width, a.height - 2))
    W = c.img
    for i in range(-1, q.width + 1):
        for j in range(0, q.height + 1):
            edge = i in (-1, q.width) or j in (0, q.height)
            W.putpixel((x + i, y + j), (WD[1] if edge else hexc("6a4326"))[:3] + (255,))
    W.alpha_composite(q, (x, y))


def coop(l):
    c = C(48, 40 + l * 3, 320 + l)
    h = c.h
    c.shadow(24, h - 2, 21, 2, 80)
    M.walls(c, 6, h - 21, 41, h - 5, ramp("6a4a1e", "93682c", "bc8c40", "dcb05c", "f0cc84", "fbe6b4"), "plank")
    for x in (8, 38):
        c.rect(x, h - 5, x + 1, h - 3, WD[1])
    M.roof(c, 2, 45, 5, h - 20, (WD, RED, RED)[l - 1])
    c.rect(19, h - 15, 28, h - 5, WD[0]); c.blob(23.5, h - 15, 4.6, 3.4, [WD[0]] * 2, light=.5, noise=0)
    for i in range(5):                                                                    # rampa
        c.hline(18 + i // 2, 27 + i // 2, h - 5 + i, WD[3 if i % 2 else 4])
    for x in (9, 33):
        M.window(c, x, h - 15)
    for i in range(l - 1):
        c.blob(8 + i * 30, h - 5, 4, 2.6, GOLDF, light=.6, noise=.1)                       # saman yuva
    c.outline(0.5)
    sign(c, hen(WH, 0), 16, 5)
    return c


def barn(l):
    c = C(64, 52 + l * 4, 330 + l)
    h = c.h
    c.shadow(32, h - 2, 29, 2.4, 80)
    M.walls(c, 5, h - 26, 58, h - 3, (WD, RED, RED)[l - 1], "plank")
    roof = (STONE, WH, IRON)[l - 1]
    for y in range(6, h - 24):                                                              # iki kırıklı ahır çatısı
        t = (y - 6) / float(h - 30)
        ins = int(24 * (1 - t) ** 1.7)
        for x in range(1 + ins, 63 - ins):
            c.put(x, y, c._shade(roof, x, y, .72 - .3 * t + (.06 if x < 32 else -.04)))
        if y % 4 == 0:
            c.hline(2 + ins, 61 - ins, y, roof[1])
    c.hline(1, 62, h - 24, roof[0]); c.hline(1, 62, h - 25, roof[2])
    c.rect(20, h - 19, 43, h - 3, WH[4]); c.rect(21, h - 18, 42, h - 3, (WD[2], RED[2], RED[2])[l - 1])
    for a, b in ((21, 31), (32, 42)):
        c.line(a, h - 18, b, h - 3, WH[4]); c.line(b, h - 18, a, h - 3, WH[4])
    c.vline(31, h - 18, h - 3, WH[4]); c.vline(32, h - 18, h - 3, WH[2])
    c.rect(27, 14, 36, 21, WH[4]); c.rect(28, 15, 35, 20, WD[0]); c.blob(31, 20, 3, 2, GOLDF, light=.7, noise=.1)
    for x in (9, 50):
        M.window(c, x, h - 17)
    if l == 3:
        c.rect(52, 6, 59, h - 27, IRON[3]); c.vline(52, 6, h - 27, IRON[1]); c.vline(55, 6, h - 27, IRON[5]); c.blob(55.5, 6, 4, 3, IRON, light=.7, noise=0)
    c.outline(0.5)
    return c


def silo(l):
    c = C(32, 48 + l * 6, 340 + l)
    h = c.h
    c.shadow(16, h - 2, 13, 2, 80)
    R = (WD, IRON)[l - 1]
    for x in range(5, 27):
        v = .8 - abs(x - 12) / 22.0
        for y in range(13, h - 3):
            c.put(x, y, c._shade(R, x, y, v))
    for y in range(18, h - 4, 7):
        c.hline(5, 26, y, R[1]); c.hline(5, 26, y + 1, R[4])
    c.blob(15.5, 13, 12, 9, (RED, BLU)[l - 1], light=.6, noise=.02, flat_bottom=14)
    c.rect(13, h - 13, 19, h - 3, WD[0]); c.rect(14, h - 12, 18, h - 3, WD[2])
    c.blob(23, h - 5, 5, 3, GOLDF, light=.65, noise=.14)
    for y in range(20, h - 13, 4):
        c.hline(9, 11, y, WD[4])
    c.vline(9, 18, h - 13, WD[2]); c.vline(11, 18, h - 13, WD[2])
    c.outline(0.5)
    return c


def hatch(l):
    c = C(32, 40, 350 + l)
    c.shadow(16, 38, 13, 2, 80)
    M.walls(c, 4, 20, 27, 37, (CREAM, TEAL)[l - 1], "adobe")
    M.roof(c, 1, 30, 4, 20, GOLDF)
    c.blob(15.5, 13, 4.4, 5, WH, light=.8, noise=0)                                         # yumurta
    c.line(12, 13, 14, 11, GREY[2]); c.line(14, 11, 16, 13, GREY[2]); c.line(16, 13, 19, 11, GREY[2])
    door(c, 12, 19, 27, 37)
    for x in (6, 22):
        c.rect(x, 26, x + 3, 30, hexc("ff9c40")); c.put(x + 1, 27, hexc("ffe8a0")); c.hline(x - 1, x + 4, 31, WD[1])
    c.outline(0.5)
    return c


def care(l):
    c = C(48, 46, 360 + l)
    c.shadow(24, 44, 21, 2, 80)
    M.walls(c, 4, 22, 43, 43, WH, "brick" if l == 2 else "adobe")
    M.roof(c, 1, 46, 5, 22, GRN)
    c.blob(24, 14, 5, 5, WH, light=.8, noise=0)                                             # pati
    c.blob(24, 15.6, 2.2, 1.7, GRN, light=.4, noise=0)
    for x, y in ((21, 13), (23, 11), (25, 11), (27, 13)):
        c.put(x, y, GRN[2])
    door(c, 19, 28, 31, 43, GRN)
    M.window(c, 8, 29); M.window(c, 35, 29)
    c.rect(6, 38, 14, 43, WD[2]); c.hline(6, 14, 38, BLU[4]); c.hline(7, 13, 39, BLU[3])         # yıkama teknesi
    flowers(c, 32, 41, 41, 4)
    c.outline(0.5)
    return c


def pondb(l):
    c = C(48, 36, 370 + l)
    c.blob(24, 20, 23, 14, (STONE, IRON)[l - 1], light=.55, noise=.14)
    c.blob(24, 20, 19, 10.6, BLU, light=.42, noise=.03)
    for x, y, a in ((14, 16, 6), (28, 14, 7), (22, 24, 8), (33, 22, 5)):
        c.hline(x, x + a, y, BLU[5])
    for x, y, r in ((17, 20, RUST), (31, 19, GOLDF), (25, 27, WH)):
        c.blob(x, y, 3, 1.4, r, light=.7, noise=0); c.put(x - 4, y - 1, r[3]); c.put(x - 4, y + 1, r[3])
    for x, y in ((9, 22), (37, 25)):
        c.blob(x, y, 3, 1.8, LEAF, light=.6, noise=0); c.put(x, y - 1, PINK[4]); c.put(x + 1, y - 1, PINK[3])
    for x in (4, 6, 43):
        c.vline(x, 8, 18, LEAF[2]); c.rect(x, 6, x, 9, BROWN[2])
    if l == 2:
        c.rect(22, 3, 25, 10, IRON[3]); c.rect(20, 3, 27, 4, IRON[4]); c.vline(23, 10, 15, BLU[5]); c.vline(24, 10, 15, BLU[4])
    c.outline(0.5)
    return c


def well(l):
    c = C(32, 42, 380 + l)
    c.shadow(16, 40, 13, 2, 80)
    c.blob(16, 32, 12, 7, (STONE, STONE, IRON)[l - 1], light=.6, noise=.1, flat_bottom=39)
    c.blob(16, 28, 9, 3.4, BLU, light=.45, noise=0); c.hline(11, 17, 27, BLU[5])
    for x in (6, 25):
        c.rect(x, 12, x + 1, 30, WD[2]); c.vline(x, 12, 30, WD[4])
    M.roof(c, 2, 29, 3, 13, (WD, RED, BLU)[l - 1])
    c.hline(8, 24, 18, WD[1]); c.vline(16, 18, 23, CREAM[3]); c.rect(14, 23, 18, 26, WD[3]); c.hline(14, 18, 24, IRON[3])
    if l >= 2:
        c.rect(26, 30, 31, 31, hexc("c87840")); c.vline(31, 31, 38, hexc("c87840")); c.put(27, 30, hexc("ffc890"))        # bakır boru
    if l == 3:
        c.blob(4, 22, 3.4, 3.4, IRON, light=.7, noise=0); c.put(4, 22, K)
    c.outline(0.5)
    return c


def greenh(l):
    c = C(48, 48, 390 + l)
    c.shadow(24, 46, 21, 2, 80)
    F_ = (WD, IRON)[l - 1]
    c.rect(4, 20, 43, 45, GLASSC[0])
    for y in range(4, 21):
        t = (y - 4) / 16.0
        ins = int(19 * (1 - math.sin(t * math.pi / 2)))
        c.hline(3 + ins, 44 - ins, y, GLASSC[1] if y < 9 else GLASSC[0])
        c.put(3 + ins, y, F_[2]); c.put(44 - ins, y, F_[2])
    for x in range(6, 42, 5):                                                              # içerideki bitkiler
        hh = 6 + (x * 7) % 5
        c.vline(x, 44 - hh, 44, LEAF[2]); c.blob(x, 44 - hh, 2.4, 2, LEAF, light=.6, noise=.1)
        c.put(x, 43 - hh, (RED[4], GOLDF[4], PURP[4])[x % 3])
    for x in (4, 14, 23, 24, 33, 43):
        c.vline(x, 20 if x not in (14, 33) else 7, 45, F_[3]); c.put(x, 20, F_[4])
    for y in (20, 32, 45):
        c.hline(4, 43, y, F_[2])
    c.rect(19, 30, 28, 45, F_[1]); c.rect(20, 31, 27, 45, GLASSC[2]); c.vline(24, 31, 45, F_[2])
    for x, y in ((8, 24), (9, 23), (36, 25), (37, 24), (28, 9), (29, 8)):
        c.put(x, y, WH[5])
    c.outline(0.5)
    return c


def shed(l):
    c = C(48, 46, 400 + l)
    c.shadow(24, 44, 21, 2, 80)
    M.walls(c, 4, 20, 43, 43, (WD, STONE)[l - 1], "plank" if l == 1 else "brick")
    M.roof(c, 1, 46, 5, 21, TEAL)
    c.blob(24, 13, 5.4, 5.4, IRON, light=.7, noise=0); c.blob(24, 13, 2, 2, TEAL, light=.2, noise=0)
    for i in range(8):
        a = i * math.pi / 4
        c.put(24 + round(math.cos(a) * 6), 13 + round(math.sin(a) * 6), IRON[3])
    c.rect(16, 27, 31, 43, WD[0]); c.rect(17, 28, 30, 43, hexc("3a2414"))
    c.rect(19, 36, 28, 38, WD[4]); c.rect(20, 39, 21, 43, WD[2]); c.rect(26, 39, 27, 43, WD[2]); c.rect(22, 33, 25, 35, IRON[4])     # tezgâh
    M.window(c, 8, 27); M.window(c, 35, 27)
    if l == 2:
        chim(c, 37, 3, 12)
    c.outline(0.5)
    return c


BLD = {"house": (farmhouse, 4), "coop": (coop, 3), "barn": (barn, 3), "silo": (silo, 2), "hatch": (hatch, 2), "care": (care, 2), "pond": (pondb, 2),
       "well": (well, 3), "green": (greenh, 2), "shed": (shed, 2)}


def town(kind):
    """Kasaba yapıları: her dükkânın kendi rengi, tabelası ve önündeki eşyası."""
    w, h = {"hall": (60, 66), "museum": (56, 58), "inn": (54, 64)}.get(kind, (50, 54))
    c = C(w, h, 420 + sum(map(ord, kind)))
    m, y1 = w // 2, h - 3
    c.shadow(m, h - 2, m - 3, 2.4, 80)
    W, RF, wk = {"seed": (CREAM, GRN, "adobe"), "store": (WD, GOLDF, "plank"), "inn": (CREAM, RED, "adobe"), "hall": (WH, TEAL, "brick"), "museum": (SANDR, PURP, "brick"),
                 "smith": (STONE, IRON, "brick"), "wood": (WD, RUST, "log"), "heal": (WH, PINK, "adobe"), "tailor": (ramp("5a4a78", "7a6a9c", "9c8cbc", "bcb0d6", "dad2ec", "f0ecfa"), PURP, "adobe"),
                 "animal": (RED, WH, "plank"), "fish": (BLU, SANDR, "plank")}[kind]
    x0, x1 = 5, w - 6
    top = y1 - (20 if kind not in ("inn", "hall") else 32)
    M.walls(c, x0, top, x1, y1, W, wk)
    if kind == "museum":
        c.rect(3, y1 - 2, w - 4, y1, SANDR[4]); c.hline(3, w - 4, y1, SANDR[1])
        for x in (8, 16, w - 18, w - 10):
            c.rect(x, top, x + 2, y1 - 2, SANDR[5]); c.vline(x + 2, top, y1 - 2, SANDR[2])
        for y in range(6, top):                                                             # üçgen alınlık
            t = (y - 6) / float(top - 6)
            c.hline(int(m - (m - 2) * t), int(m + (m - 3) * t), y, RF[3 if y % 4 else 2])
        c.hline(2, w - 3, top - 1, SANDR[5]); c.hline(2, w - 3, top, SANDR[2])
        c.blob(m, top - 8, 4, 4, GOLDF, light=.7, noise=0)
    else:
        if kind in ("inn", "wood", "store"):
            chim(c, w - 14, 5, 16)
        M.roof(c, 1, w - 2, 6 if kind != "hall" else 14, top + 1, RF)
    if kind in ("inn", "hall"):
        c.hline(x0, x1, top + 15, WD[1]); c.hline(x0, x1, top + 16, WD[3])
        for x in range(x0 + 5, x1 - 5, 11):
            M.window(c, x, top + 5)
    if kind == "hall":                                                                     # saat kulesi
        c.rect(m - 7, 4, m + 6, 20, WH[3]); c.vline(m - 7, 4, 20, WH[1])
        M.roof(c, m - 9, m + 8, 0, 6, TEAL)
        c.blob(m - .5, 13, 4.4, 4.4, CREAM, light=.9, noise=0); c.vline(m, 10, 13, K); c.hline(m, m + 2, 13, K)
    if kind != "smith":
        door(c, m - 4, m + 4, y1 - 12, y1, WD)
        if kind != "museum":
            for x in (x0 + 4, x1 - 8):
                M.window(c, x, y1 - 13)
    if kind == "seed":
        flowers(c, x0 + 1, m - 7, y1 - 1, 4); flowers(c, m + 7, x1 - 1, y1 - 1, 4)
        c.vline(m, top - 9, top - 4, LEAF[1]); c.blob(m - 2, top - 9, 2.6, 1.6, LEAF, light=.8, noise=0); c.blob(m + 3, top - 10, 2.6, 1.6, LEAF, light=.8, noise=0)
    elif kind == "store":
        for i in range(x0, x1 + 1):
            for j in range(4):
                c.put(i, top + 3 + j, (RED[3], WH[4])[(i // 4) % 2] if j < 3 or i % 4 else (0, 0, 0, 0))
        for x, r in ((x0 + 2, RED), (x0 + 7, GOLDF), (x1 - 6, GRN)):
            c.rect(x, y1 - 3, x + 4, y1, WD[2]); c.blob(x + 2, y1 - 4, 2.4, 1.6, r, light=.7, noise=.1)
    elif kind == "inn":
        c.vline(x1 + 2, top + 12, top + 20, WD[1]); c.rect(x1 - 1, top + 18, x1 + 4, top + 23, GOLD[2]); c.rect(x1, top + 19, x1 + 2, top + 22, CREAM[4])
    elif kind == "hall":
        flowers(c, x0 + 1, m - 7, y1 - 1, 5); flowers(c, m + 7, x1 - 1, y1 - 1, 5)
    elif kind == "smith":
        c.rect(m - 9, y1 - 14, m + 9, y1, K); c.blob(m - 3, y1 - 3, 5, 4, FIRE, light=.7, noise=.05)
        c.rect(m + 3, y1 - 5, m + 8, y1 - 4, IRON[4]); c.rect(m + 5, y1 - 3, m + 6, y1, IRON[2])
        chim(c, 8, 3, 18); c.line(x1 - 8, y1 - 12, x1 - 3, y1 - 6, IRON[4]); c.rect(x1 - 5, y1 - 14, x1 - 2, y1 - 11, IRON[3])
    elif kind == "wood":
        for y in (y1, y1 - 4):
            for x in range(x0 + 1, x0 + 12 - (y1 - y), 4):
                c.blob(x + 1 + (y1 - y) // 2, y - 1, 2, 2, WD, light=.8, noise=0)
        c.line(m - 6, top - 6, m + 6, top - 10, IRON[4]); c.line(m - 6, top - 5, m + 6, top - 9, IRON[2]); c.rect(m + 6, top - 11, m + 8, top - 8, WD[4])
    elif kind == "heal":
        c.blob(m, top - 7, 4.4, 4.4, WH, light=.8, noise=0); c.line(m, top - 4, m, top - 9, LEAF[2]); c.blob(m - 1.6, top - 8, 1.6, 1.2, LEAF, light=.7, noise=0)
        c.blob(m + 2, top - 7, 1.6, 1.2, LEAF, light=.8, noise=0)
        flowers(c, x0 + 1, m - 7, y1 - 1, 4)
    elif kind == "tailor":
        for i, r in enumerate((RED, GOLDF, TEAL)):
            c.rect(x1 - 11 + i * 4, y1 - 5 - i, x1 - 9 + i * 4, y1, r[3]); c.put(x1 - 11 + i * 4, y1 - 5 - i, r[5])
        c.line(m - 5, top - 5, m + 5, top - 10, IRON[5]); c.put(m - 5, top - 5, IRON[3]); c.line(m + 5, top - 10, m + 2, top - 4, RED[4])
    elif kind == "animal":
        c.line(m - 4, y1 - 11, m + 4, y1, WH[4]); c.line(m + 4, y1 - 11, m - 4, y1, WH[4])
        c.blob(x0 + 5, y1 - 2, 4.4, 3, GOLDF, light=.65, noise=.14)
    elif kind == "fish":
        for y in range(y1 - 2, y1 + 1):
            c.hline(1, w - 2, y, WD[3 if y % 2 else 4])
        c.blob(m, top - 7, 5, 2.4, TEAL, light=.7, noise=0); c.line(m - 5, top - 7, m - 8, top - 10, TEAL[3]); c.line(m - 5, top - 7, m - 8, top - 4, TEAL[3]); c.put(m + 3, top - 8, K)
        c.line(x1 - 5, y1 - 3, x1 + 2, top - 2, WD[4]); c.vline(x1 + 2, top - 2, y1 - 8, WH[3])
        c.rect(x0 + 1, y1 - 7, x0 + 6, y1 - 3, WD[2]); c.hline(x0 + 1, x0 + 6, y1 - 7, BLU[4])
    c.outline(0.5)
    if kind == "animal":
        sign(c, sheep(WH, CREAM, 0), m - 13, top - 22)
    return c


def fountain():
    c = C(34, 40, 440)
    c.shadow(17, 38, 15, 2, 80)
    c.blob(17, 30, 15.5, 8, STONE, light=.6, noise=.08, flat_bottom=37)
    c.blob(17, 27, 12.6, 4.4, BLU, light=.5, noise=.02)
    c.rect(15, 12, 18, 27, STONE[4]); c.vline(18, 12, 27, STONE[2])
    c.blob(17, 13, 7, 2.6, STONE, light=.7, noise=.03)
    for x, y0, y1 in ((11, 13, 26), (23, 13, 26), (13, 9, 12), (21, 9, 12), (17, 5, 10), (16, 4, 9)):
        c.vline(x, y0, y1, BLU[5] if x % 2 else BLU[4])
    for x in (9, 14, 20, 25):
        c.hline(x, x + 2, 27, WH[5])
    c.outline(0.5)
    return c


def stage():
    c = C(34, 32, 441)
    c.shadow(17, 30, 15, 2, 80)
    c.rect(2, 20, 31, 29, WD[2]); c.hline(2, 31, 20, WD[5]); c.hline(2, 31, 21, WD[4])
    for x in range(6, 31, 6):
        c.vline(x, 22, 29, WD[1])
    for x in (3, 29):
        c.rect(x, 5, x + 1, 20, WD[3])
    for i in range(27):
        y = 5 + int(3 * math.sin(i / 26.0 * math.pi))
        c.put(4 + i, y, CREAM[3])
        if i % 4 == 1:
            r = (RED, GOLDF, TEAL, PURP)[i // 4 % 4]
            c.rect(4 + i, y + 1, 5 + i, y + 3, r[3]); c.put(4 + i, y + 4, r[4])
    c.rect(14, 14, 19, 20, RED[2]); c.hline(13, 20, 14, GOLD[3])
    c.outline(0.5)
    return c


def small():
    S = {}
    c = C(18, 24, 450)                                                                     # boş yapı yeri tabelası
    c.shadow(9, 22, 6, 1.2, 70)
    c.rect(8, 10, 9, 22, WD[2]); c.rect(1, 3, 16, 12, WD[3]); c.hline(1, 16, 3, WD[5]); c.hline(1, 16, 12, WD[1])
    c.line(5, 10, 11, 5, WD[1]); c.rect(10, 4, 13, 6, IRON[4]); c.put(4, 6, GOLD[3])
    c.outline(.5)
    S["ev_sign"] = c
    for v in (0, 1):
        for k in (1, 2):
            c = C(18, 26, 451 + v)                                                         # yol kapısı
            c.shadow(9, 24, 8, 1.4, 80)
            if v == 0:
                for y in (9, 15, 21):
                    c.rect(0, y, 17, y + 1, WD[3]); c.hline(0, 17, y, WD[5])
                c.line(0, 21, 17, 9, WD[2])
            else:
                for i, x in enumerate((1, 6, 11)):                                        # yan yana sivri kazıklar
                    c.rect(x, 4 + i % 2 * 2, x + 4, 24, WD[2 + i % 2]); c.vline(x, 4 + i % 2 * 2, 24, WD[4]); c.vline(x + 4, 5, 24, WD[1])
                    c.hline(x + 1, x + 3, 3 + i % 2 * 2, WD[4]); c.put(x + 2, 2 + i % 2 * 2, WD[5])
                c.rect(0, 9, 17, 10, IRON[2]); c.rect(0, 18, 17, 19, IRON[2])
            if k == 1:
                c.rect(4, 10, 13, 19, IRON[2]); c.rect(5, 11, 12, 18, GOLD[2]); c.rect(8, 13, 9, 16, K); c.hline(6, 11, 8, IRON[4]); c.vline(6, 8, 10, IRON[4]); c.vline(11, 8, 10, IRON[4])
            c.outline(.5)
            S["ev_gate%s%s" % ("" if k == 1 else "2", "_v" if v else "")] = c
    c = C(20, 22, 460)                                                                     # Satış Kutusu
    c.shadow(10, 20, 8, 1.4, 80)
    c.rect(2, 9, 17, 19, WD[2]); c.rect(2, 6, 17, 9, WD[4]); c.hline(2, 17, 6, WD[5]); c.hline(2, 17, 10, WD[0])
    for x in (2, 17):
        c.vline(x, 6, 19, IRON[3])
    c.blob(9.5, 14, 3.4, 3.4, GOLDF, light=.75, noise=0); c.vline(9, 13, 15, GOLDF[1])
    c.rect(7, 3, 12, 5, RED[3]); c.put(6, 5, GRN[3]); c.put(13, 4, GRN[4])
    c.outline(.5)
    S["ev_bin"] = c
    for v in (0, 1):
        c = C(16, 26, 461)                                                                 # sera camı
        if v == 0:
            c.rect(0, 6, 15, 23, hexc("9fd8ee", 150)); c.hline(0, 15, 6, IRON[4]); c.hline(0, 15, 14, IRON[3]); c.hline(0, 15, 23, IRON[2]); c.vline(0, 6, 23, IRON[4])
            for x, y in ((4, 12), (5, 11), (6, 10), (10, 20), (11, 19)):
                c.put(x, y, WH[5])
        else:
            c.rect(5, 2, 10, 25, hexc("9fd8ee", 150)); c.vline(5, 2, 25, IRON[4]); c.vline(10, 2, 25, IRON[2]); c.hline(5, 10, 2, IRON[4]); c.hline(5, 10, 13, IRON[3])
            c.put(7, 8, WH[5]); c.put(8, 7, WH[5])
        S["ev_glass" + ("_v" if v else "")] = c
    c = C(24, 34, 462)                                                                     # maden asansörü
    c.shadow(12, 32, 10, 1.6, 80)
    for x in (3, 19):
        c.rect(x, 4, x + 1, 31, IRON[3]); c.vline(x, 4, 31, IRON[5])
    c.rect(2, 2, 21, 5, WD[2]); c.hline(2, 21, 2, WD[4]); c.blob(11.5, 6, 3.4, 3.4, IRON, light=.7, noise=0); c.put(11, 6, K)
    c.vline(11, 9, 14, CREAM[3]); c.vline(12, 9, 14, CREAM[1])
    c.rect(5, 14, 18, 30, WD[1]); c.rect(6, 15, 17, 29, WD[0])
    for x in (8, 11, 14):
        c.vline(x, 15, 29, IRON[3])
    c.rect(5, 29, 18, 31, WD[3]); c.rect(20, 18, 22, 21, RED[3]); c.put(21, 17, GOLDF[4])
    c.outline(.5)
    S["ev_lift"] = c
    for k, col in (("bell", (PURP, PINK)), ("moon", (BLU, NIGHT))):
        c = C(14, 18, 470)
        c.shadow(7, 17, 4, 1, 60)
        if k == "bell":
            c.line(6, 16, 8, 4, LEAF[2]); c.line(5, 16, 2, 11, LEAF[3]); c.line(7, 16, 11, 11, LEAF[3])
            for x, y in ((8, 3), (5, 6), (10, 7)):
                c.blob(x, y, 1.9, 2, PINK, light=.7, noise=0); c.hline(x - 2, x + 2, y + 2, PURP[4]); c.put(x, y + 3, GOLDF[4])
        else:
            for a, b in ((1, 5), (4, 1), (7, 0), (10, 2), (12, 6)):
                c.line(7, 16, a, b, NIGHT[3]); c.line(7, 15, a + 1, b + 2, BLU[4]); c.put(a, b, hexc("e8f6ff")); c.put((7 + a) // 2, (16 + b) // 2, hexc("b8e4ff"))
        c.outline(.55)
        S["ev_n_" + k] = c
    # makine dışı yerleştirilenler
    for i in (1, 2, 3):
        R = (ramp("5a2c14", "8a4a20", "b86c34", "dc9454", "f4bc80", "ffe0b4"), IRON, GOLDF)[i - 1]
        c = C(14, 16, 480 + i)
        c.shadow(7, 14, 5, 1.2, 70)
        c.rect(6, 7, 7, 13, R[2]); c.rect(4, 12, 9, 14, R[1]); c.hline(4, 9, 12, R[4]); c.blob(6.5, 6, 2 + i * .4, 2, R, light=.7, noise=0)
        for a in range(1 + i):
            c.line(4 - a % 2, 5 + a, 1, 3 + a, R[3]); c.line(9 + a % 2, 5 + a, 12, 3 + a, R[3])
        c.put(0, 2, BLU[5]); c.put(13, 2, BLU[5]); c.put(6, 2, BLU[5]); c.put(7, 1, BLU[4])
        if i == 3:
            c.put(6, 6, PURP[4]); c.put(7, 6, PURP[5])
        c.outline(.5)
        S["ev_sprinkler%d" % i] = c
    c = C(32, 40, 490)                                                                     # Çiçek Kemeri
    for x in (3, 27):
        c.rect(x, 12, x + 1, 38, WD[3])
    for i in range(40):
        a = math.pi * i / 39.0
        x, y = 15.5 - math.cos(a) * 12.5, 14 - math.sin(a) * 11
        c.blob(x, y, 2.2, 2, LEAF, light=.6, noise=.1)
        if i % 4 == 0:
            r = (RED, PINK, GOLDF, PURP)[i // 4 % 4]
            c.put(x, y, r[4]); c.put(x + 1, y, r[3]); c.put(x, y - 1, r[5])
    for x in (3, 28):
        for y in range(14, 38, 5):
            c.put(x, y, LEAF[4]); c.put(x - 1, y + 1, PINK[4])
    c.outline(.55)
    S["ev_d_garland"] = c
    c = C(22, 32, 491)                                                                     # Şenlik Korkuluğu
    c.shadow(11, 30, 6, 1.2, 70)
    c.rect(10, 14, 11, 30, WD[2]); c.rect(2, 15, 19, 16, WD[3])
    c.rect(6, 14, 15, 23, RED[3]); c.rect(9, 14, 12, 23, GOLDF[3]); c.hline(6, 15, 20, RED[1])
    for x in (2, 3, 18, 19):
        c.vline(x, 16, 18, GOLDF[4])
    c.blob(10.5, 9, 4.4, 4, ramp("8a4a08", "c06a10", "e88c20", "ffb040", "ffd080"), light=.65, noise=.02)
    c.put(9, 8, K); c.put(12, 8, K); c.hline(9, 12, 11, K); c.rect(5, 4, 16, 5, PURP[2]); c.rect(8, 1, 13, 4, PURP[3])
    c.outline(.5)
    S["ev_d_scare"] = c
    c = C(14, 28, 492)                                                                     # Kâğıt Fener
    c.shadow(7, 26, 4, 1, 60)
    c.rect(6, 4, 7, 26, WD[2]); c.hline(3, 10, 4, WD[3])
    c.blob(6.5, 11, 5, 5.6, ramp("c0401c", "e8682c", "ff9c48", "ffcc78", "fff0b4"), light=.8, noise=0)
    for y in (8, 11, 14):
        c.hline(2, 11, y, hexc("d05a24"))
    c.rect(4, 5, 9, 5, K); c.rect(4, 17, 9, 17, K); c.vline(6, 18, 20, RED[4])
    c.outline(.5)
    S["ev_d_lamp"] = c
    c = C(22, 32, 493)                                                                     # Balık Bayrağı
    c.shadow(4, 30, 3, 1, 60)
    c.rect(3, 2, 4, 30, WD[3]); c.put(3, 1, GOLD[4])
    for i, (r, y) in enumerate(((RED, 6), (BLU, 14))):
        c.blob(12, y, 7, 2.8, r, light=.7, noise=0); c.line(18, y, 21, y - 3, r[3]); c.line(18, y, 21, y + 3, r[3]); c.put(7, y - 1, WH[5]); c.put(7, y, K)
        for x in (10, 13, 16):
            c.vline(x, y - 1, y + 1, r[5])
    c.outline(.5)
    S["ev_d_fish"] = c
    c = C(16, 20, 494)                                                                     # Kupa
    c.shadow(8, 18, 5, 1, 70)
    c.rect(4, 15, 11, 18, WD[1]); c.hline(4, 11, 15, WD[3]); c.rect(7, 11, 8, 15, GOLDF[2])
    c.blob(7.5, 6, 4.4, 5, GOLDF, light=.75, noise=0); c.hline(3, 12, 2, GOLDF[5]); c.vline(1, 4, 7, GOLDF[3]); c.vline(14, 4, 7, GOLDF[3]); c.put(2, 3, GOLDF[4]); c.put(13, 3, GOLDF[4])
    c.put(7, 6, RED[3]); c.put(8, 6, RED[3]); c.put(7, 5, RED[4])
    c.outline(.5)
    S["ev_d_cup"] = c
    c = C(20, 24, 495)                                                                     # Kardan Ayı
    c.shadow(10, 22, 7, 1.4, 70)
    c.blob(10, 17, 7, 5.4, WH, light=.75, noise=.03); c.blob(10, 8, 5.4, 5, WH, light=.8, noise=.03)
    for x in (5, 14):
        c.blob(x, 4, 1.8, 1.8, WH, light=.7, noise=0)
    c.put(8, 7, K); c.put(12, 7, K); c.rect(9, 9, 11, 10, K); c.rect(5, 12, 15, 13, RED[3]); c.rect(13, 13, 14, 17, RED[2])
    c.outline(.6)
    S["ev_d_snow"] = c
    for k, c in S.items():
        out(c, k)
    # şenlik oyunu işaretleri
    T = {"cicek": "...pp...|..pqqp..|.pqyyqp.|.pqyyqp.|..pqqp..|...pp...|...G....|..GG....", "hayvan": "...yy...|..yyyy..|..yDyyoo|.yyyyyy.|yyYyyyy.|yyyyyyY.|.YyyyY..|..o.o...",
         "panayir": "..rrrr..|.rwrrrr.|.rrrrrr.|.rrrrrR.|..rrrR..|...RR...|...w....|....w...", "balik": ".tttttt.|t......T|TsSssSsT|.TsssST.|.TssssT.|.TsSssT.|..TTTT..",
         "sonbahar": "...o....|..ooo.y.|.oOooyyy|.ooOoyY.|..oOyyY.|.rrROY..|.rRrr...|..rr....", "yemek": "...gG...|.rrgGrr.|rrrrrrrR|rwrrrrrR|rrrrrrRR|.rrrrRR.|..RRRR..",
         "hasat": "....G...|...GG...|.ooOooO.|ooOoOooO|ooOoOooO|ooOoOoOO|.oOoOoO.|..OOOO..", "isik": "..nnnn..|.oyyyyo.|oyiiyyyo|oyiyyyyo|oyyyyyyo|.oyyyyo.|..nnnn..|....r..."}
    for k, a in T.items():
        F.art(a, 12).save(os.path.join(SPR, "ev_token_%s.png" % k))


# ====================================================================== makineler: simge = dünya çizimi
MACH = {
    "ev_barrel": "...bbbbbb...|..bBbBbBbB..|.TTTTTTTTTT.|.bBbbBbbBbB.|bbBbbBbbBbBB|bbBbbBbbBbBB|TTTTTTTTTTTT|bbBbbBbbBbBB|bbBbbBbbBbBB|.bBbbBybBbB.|.TTTTTyTTTT.|..BBBBYBBB..",
    "ev_jar": "..EEEEEEEE..|..BBBBBBBB..|.tssssssssT.|tswrrRrrRssT|tsrrRrrrrRsT|tsrRrrRrrrsT|tswrrrRrrRsT|tsRrrrrrRrsT|tsrrRrrRrrsT|.tssssssssT.|bbbbbbbbbbbB|BBBBBBBBBBBB",
    "ev_press": ".....tt.....|.tttttttttT.|.....tT.....|b....tT....B|b..TTTTTT..B|b.yyyyyyyy.B|b.yoyyyyoY.B|b.yyyyoyyY.B|b.YYYYYYYY.B|bbbbbbbbbbbB|bB........bB|BB........BB",
    "ev_mayom": "...tttttt...|..twssssST..|..tswwwwST..|..tswccwST..|..tswwwwST..|...TTTTTT...|.uuuuuuuuuU.|.uUuuyyuuUU.|.uuuuyyuuuU.|.uuuuuuuuuU.|.UUUUUUUUUU.|..B......B..",
    "ev_loomm": "bbbbbbbbbbbB|b.w.w.w.w..B|b.w.w.w.w..B|bBBBBBBBBBBB|b.mmmmmmmm.B|b.mwwmmwwm.B|b.mmmmmmmm.B|b.sssssssS.B|b.sssssssS.B|bbbbbbbbbbbB|b..........B|B..........B",
    "ev_oilm": "...tT..tT...|..tttttttT..|..TvvvvvvT..|..tYyYyYyT..|...TyYyYT...|....TyYT....|TTTTTttTTTTT|ttttttttttTT|t.syyyyS..tT|t.syyyyS..tT|t.SYYYYS..tT|TT........TT",
    "ev_ovenm": "....vvvv....|..vvUuuUvv..|.vUuuUuuUuv.|vUuDDDDDDuUv|vuDDoyyoDDuv|vUDoyiiyoDUv|vuDOoyyoODuv|vUUDDDDDDUUv|vuUuuUuuUuuv|vvvvvvvvvvvv|vv.bBbBbB.vv|vv.BbBbBb.vv",
    "ev_dryer": "bbbbbbbbbbbB|b.r..o..m..B|b.rR.oO.mM.B|bBBBBBBBBBBB|b.y..r..c..B|b.yY.rR.cC.B|bBBBBBBBBBBB|b.o..m..y..B|b.oO.mM.yY.B|bbbbbbbbbbbB|b..........B|B..........B",
    "ev_seedm": "..YYYYYYYY..|..yyyyyyyY..|...yyyyyY...|...YyyyY....|..tttttttT..|.ttDtttDttT.|.tDvDtDvDtT.|.ttDtttDttT.|.tttgtttttT.|.TTTGGTTTTT.|...c.cc.....|..cc.c.cc...",
}


def machines():
    for k, a in MACH.items():
        im = F.art(a, 16)
        im.save(os.path.join(SPR, k + ".png"))
        im.save(os.path.join(SPR, "icon_%s.png" % k))
        q = im.copy()                                                                     # çalışırken: ışık ve buhar
        for x, y, col in ((3, 1, (255, 255, 255, 170)), (12, 0, (255, 255, 255, 140)), (4, 0, (255, 255, 255, 110)), (13, 2, (150, 255, 150, 255)), (13, 3, (60, 180, 80, 255))):
            q.putpixel((x, y), col)
        q.save(os.path.join(SPR, k + "_on.png"))


# ====================================================================== simgeler
def dish_plate(body, bits):
    return F.bowl(body, bits, "w", "w", "W")


ICON = {
    "ev_duck_egg": "....LLLL....|...LiiLLL...|..LiiLLLLl..|..LiLLLLLL..|.LLLLLLLLLl.|.LLLLsLLLLl.|.LLsLLLLsLl.|.LLLLLLLLll.|..LLLsLLll..|...llllll...",
    "ev_star_egg": "....SSSS....|...SssSSS...|..SsSSSySS..|..SSSSyiyS..|.SSyySSySSP.|.SyiiySSSSP.|.SSyySSSSPP.|.SSSSSSySPP.|..SSSSyiPP..|...PPPyPP...",
    "ev_goat_milk": "............|..b......b..|..wwwwwwwwB.|.bwiiwwwwwB.|.bbwwwwwwBB.|.bEbbbbbbBB.|.bbbEbbbBBB.|..bbbbbbBB..|...bbbBBB...|....BBBB....",
    "ev_cloud_wool": "............|....iii.....|..iiiiiii...|.iiwwiiiiii.|iiwwwwiiwwii|iwwwwwwwwwwi|swwwwwwwwwws|sswwsswwwsss|.ssssssssss.|..SS.SSS.S..",
    "ev_angora": "....cccc....|..cciicccc..|.ciicccccCc.|.ciccCccCcc.|cccCccccCccC|ccccccCccccC|CcCccccccCcC|.CccCcccCcC.|..CCcCCcCC..|....CCCC....",
    "ev_truffle": "...nnnnn....|..nBBBnBnn..|.nBbBnBBBnn.|nBBnBBBnBBnn|nBnBBnBBBnBn|nBBBnBbBnBBn|.nBnBBBnBBn.|..nnBBnBnnn.|....nnnnn...",
    "ev_hay": "..Y..y..Y...|.yYyYyyYyY..|yYyyYyYyyYyY|rrrrrrrrrrrR|yyYyyYyyYyyY|YyyYyyYyyYyY|rrrrrrrrrrrR|yYyyYyyYyyYy|.YyYyYyYyYY.|..Y.YY.Y.Y..",
    "ev_vet": "....bbbb....|....bBBB....|...tttttT...|..tLLLLLlT..|..tLwwwLlT..|..tLwGwLlT..|..tLGGGLlT..|..tLwGwLlT..|..tLLLLllT..|...TTTTTT...",
    "ev_jam": "..mwmwmwmw..|.mwmwmwmwmw.|..tttttttT..|.tRrrRrrRrT.|.trwrrRrrRT.|.tcccccccCT.|.tcrRccrRCT.|.tcccccccCT.|.tRrrRrrRrT.|..TTTTTTTT..",
    "ev_pickle": "..GGGGGGGG..|..hhhhhhhh..|..tttttttT..|.tsgGsrRgGT.|.tggGsrRgGT.|.tcccccccCT.|.tcgGgcgGCT.|.tcccccccCT.|.tgGsgGsrRT.|..TTTTTTTT..",
    "ev_juice": ".....bB.....|.....bB.....|....tTTT....|...tPppPT...|..tPppppPT..|..tpwpppPT..|..tccccccT..|..tcpPpPcT..|..tccccccT..|..tPppppPT..|...TTTTTT...",
    "ev_mayo": "...yyyyyy...|...YYYYYY...|..tttttttT..|.twwwwwwwWT.|.twiwwwwwWT.|.tyyyyyyyYT.|.tywwwwwyYT.|.tyyyyyyyYT.|.twwwwwwWWT.|..TTTTTTTT..",
    "ev_star_mayo": "...SSSSSS...|...PPPPPP...|..tttttttT..|.tqqqyqqqpT.|.tqwyiyqqpT.|.tqqqyqqqpT.|.tqyqqqyqpT.|.tyiyqyiypT.|.tqyqqqyppT.|..TTTTTTTT..",
    "ev_goat_cheese": "............|...wwwwww...|.wwwwwwwwww.|wwiwwwwwwwwW|wwwwwwwwwwWW|cWWWWWWWWWWC|cccccccccccC|cccCccccCccC|.CCCCCCCCCC.",
    "ev_fine_cloth": "...mmmmmmm..|..mMMMMMMmm.|.mmmmmmmMMm.|.mwmmmmmmMM.|.mmmqmmmmMM.|.mwmmmqmmMM.|.mmmmmmmmMM.|.mmqmmmmmMM.|.MMMMMMMMM..|..MMMMMMM...",
    "ev_truffle_oil": "....bB....|....bB....|....tT....|...tnYT...|..tYyyYT..|..tyiyYT..|..tynnyT..|..tnBBnT..|..tynnyT..|..tYyyYT..|..TTTTTT..",
    "ev_ring": "....sLLs....|...sLiiLs...|....sLLs....|....yYyY....|..yyY..Yyy..|.yyY....Yyy.|.yy......yY.|.yy......yY.|.yyy....yYY.|..yyyyyyYY..|...YYYYYY...",
    "ev_book": ".UUUUUUUUU..|.UuuuuuuuuU.|.UuuyyyyuuUc|.UuuyrryuuUc|.UuyrwrryuUc|.UuyrrrryuUc|.UuuyrryuuUc|.UuuuyyuuuUc|.UuuuuuuuuUc|.UUUUUUUUUcc|..cccccccccC",
    "ev_medal": ".rr......SS.|.rrr....SSS.|..rrr..SSS..|...rrrSSS...|....yyyy....|...yYiiYy...|..yYiyyYYy..|..yYyyyyYy..|..yYYyyYYy..|...yYYYYy...|....yyyy....",
    "ev_fos_fern": "..vvvvvvvv..|.vWWWBWWWvv.|vWBWBBWBWWvv|vWWBBWBBWWvv|vWBWBBWBWWvv|vWWBBWBBWWvv|vWBWBBWBWWv.|vWWWBBWWWvv.|.vvWWBWWvv..|...vvvvvv...",
    "ev_fos_shell": "...vvvvvv...|.vvWWWWWvv..|vWWBBBBBWvv.|vWBWWWWWBWv.|vWBWBBBWBWvv|vWBWBWBWBWvv|vWBWBBWWBWvv|vWWBWWWBWvv.|.vWWBBBWWvv.|..vvvvvvvv..",
    "ev_fos_tooth": "..CCCCCCC...|.CcccccccCC.|.CccwwcccCB.|..CcwwccCB..|..CcwwccCB..|...CcwcCB...|...CcwcCB...|....CccB....|....CccB....|.....CB.....",
    "ev_ant_mask": "..UUUUUUUU..|.UuuuuuuuuU.|UuuuwwwwuuuU|UuDDuuuuDDuU|UuDiuuuuiDuU|UuuuuEEuuuuU|.UuuuEEuuuU.|.UuwDDDDwuU.|..UuwDDwuU..|...UUuuUU...|.....UU.....",
    "ev_ant_flute": ".........ww.|........wwcC|.......wDcC.|......wwcC..|.....wDcC...|....wwcC....|...wDcC.....|..wwcC......|.rwcC.......|.rrC........",
    "ev_his_key": "..uUuU......|.uU..uU.....|uU....uU....|uU....uUuuuu|uU....uUUUUU|.uU..uU.u.u.|..uUuU..U.U.|........u...",
    "ev_his_letter": ".cccccccccC.|.cCCccccCCC.|.ccCCccCCcC.|.cccCCCCccC.|.ccccCCcccC.|.cccrrrrccC.|.ccrrRRrrcC.|.cccrRRrccC.|.CCCCrrCCCC.",
    "ev_his_bell": ".....yy.....|....yYYy....|...yyyyYY...|..yyiyyyYY..|..yiyyyyYY..|..yiyyyyYY..|..yyyyyyYY..|.yyyyyyyyYY.|yYYYYYYYYYYY|.....TT.....|.....TT.....",
    "ev_sec_eye": "...TTTTTT...|.TTtttttTTT.|TttllllllttT|TtlSSiiSSltT|TtlSiDDiSltT|TtlSiDDiSltT|TtlSSiiSSltT|TttllllllttT|.TTttttttTT.|...TTTTTT...",
    "ev_sec_seed": ".....g......|....gG......|.....i......|....yiiy....|...yiiiyy...|..yiiyyyyY..|..yiyyyyYY..|..yyyyyyYY..|...yyyyYY...|....YYYY....",
    "ev_pl_bell": ".....mm.....|....mmmM....|...qmmmMp...|....yYy.....|.mm..h..mm..|mmmM.h.mmmM.|qmMp.h.qmMp.|.yY..h..yY..|..h.hhh.h...|...hhGhh....|.....G......",
    "ev_pl_moon": ".i..L..i....|.sL.sL.sL.i.|..sL.sLsLsL.|i.sLsSsLsL..|sL.sSsSsL.i.|.sLsSSsLsL..|..ssSSSsL...|...sSSs.....|....SS......|....S.......",
    "ev_drop": ".....L......|....LlL.....|....LlL.....|...LiglL....|..LigggGL...|..LigggGL...|.LigggggGL..|.LggggggGL..|.LGggggGGL..|..LGGGGGL...|...LLLLL....",
    "star_melon": ".....hG.....|....SSGS....|..SSsSSSSS..|.SssSSySSSP.|.SsSSyiySSP.|SSSSyiiiySPP|SSySSyiySSPP|.SSSSSySSPP.|.SySSSSSyPP.|..PPSySPPP..|....PPPP....",
    "moonvine": "....iLLi....|...iLiiLi...|..iLiyyiLi..|..iLiyyiLi..|...iLiiLi...|.G..iLLi..S.|GgG..h..SSs.|.GgG.h.Ss...|..GGhhh.....|....hh......|.....h......",
    "ev_f_stew": dish_plate("UB", "oYGoYUGoYG"), "ev_f_garden": dish_plate("gG", "rorGrogrGo"), "ev_f_fisher": dish_plate("oO", "sSwGsSwGsG"), "ev_f_truffle": dish_plate("wW", "nBnnBnBnnB"),
    "ev_f_miner": "............|..eeeeeeee..|.ezezezezeE.|.EEEEEEEEEE.|.wwwWwwwWww.|GgGgGGgGgGgG|.wwWwwwwWwW.|.eeeeeeeeeE.|..EEEEEEEE..",
    "ev_f_tea": "....w..w....|...w..w.....|............|.LlllllllL..|.lyGyyGyyl.L|.lLLLLLLLlLL|.lllllllll.L|.lllllllllL.|..lllllll...|...LLLLL....",
    "ev_f_pie": "............|...eEeEeE...|..eyeyeyeyE.|.eGyGeGyGeyE|.eyeyeyeyeyE|.EeeeeeeeeEE|.wEEEEEEEEW.|..wwwwwwwW..|...WWWWWW...",
    "ev_f_star": ".....yy.....|....yiiy....|.yyyyiiyyyy.|..yiiiiiiy..|...yiiiiy...|..yiiyyiiy..|..yy....yy..|.mmmmmmmmmM.|WwwwwwwwwwwW|.WWWWWWWWWW.",
    "ev_f_corn": dish_plate("yY", "wOwyOwyOwO"), "ev_f_berry": "....r.S.r...|..wwwwwwww..|.wwrwwSwwwW.|.eEeEeEeEeE.|.mmmmmmmmmM.|.eEeEeEeEeE.|.wwwwwwwwwW.|WwwwwwwwwwwW|.WWWWWWWWWW.",
    "ev_f_kebab": "..........tT|.........tT.|.......UuT..|......rrU...|.....GuUr...|....UuGG....|...rrU......|..UuGr......|.tTUG.......|tT..........",
    "ev_f_melon": "............|...sLi.Ls...|.rrrrsLirrr.|GrDrrrrDrrrG|GrrrrDrrrrrG|.GrrDrrrDrG.|.wGrrrrrrGw.|WwwGGGGGGwwW|.WWWWWWWWWW.",
}


def fish(shape, a, b, d, extra=None):
    """Balık simgesi: gövde rengi a, koyusu b, süs d."""
    pal = {"a": F.h(a), "b": F.h(b), "d": F.h(d), "e": (28, 20, 32, 255), "x": tuple(min(255, v + 45) for v in F.h(a)[:3]) + (255,)}
    R = {
        "perch": "............|....dd......|..aaaaaa..b.|.axxaadaa.bb|aeaadaadaabb|aaaadaadaab.|.aaadaadaabb|..bbbbbbb.bb|....dd....b.",
        "slim": "............|............|..aaaaaaa..b|.axxxxxaaabb|aeaaaadadab.|abdddddddabb|.bbbbbbbb..b|...d...d....",
        "eel": "....aaaa....|..aaxxxaaa..|.aax...axaa.|.ab.....aab.|........aab.|..aaaaaaab..|.aaddddab...|.ab.........|.aaaaaaaa...|..bxaaaeab..|...bbbbbb...",
        "bream": ".....dd.....|...aaaaa...b|..axxxaaa.bb|.axxaadaaabb|aeaaadaadab.|aaaadaadaabb|.aaaadaab.bb|..bbbbbb...b|....dd......",
        "small": "............|............|...aaaaa..a.|..axxddaaaa.|..eaddddab..|...bbbbb.b..|..........b.",
        "flat": "............|..dddddddd..|.daaaaaaaad.|daxaadaaaaab|deaaaaadaabb|daeadaaaaaab|.daaaaadaad.|..dddddddd..",
        "ray": "......a.....|....aaaaa...|..aaxxxxaaa.|aaxdxaaxdaaa|.aaaaaaaaab.|..ae.aa.eb..|....abab....|.....ab.....|.....b......|......b.....|......b.....",
        "cat": "............|....d.......|..aaaaaaa..b|.axxxaaaaabb|aeaaaaadaab.|aaaaadaaaabb|b.bbbbbbb..b|.b..b.......|b..b........",
        "sword": "...........b|....dd....bb|...aaaaaaab.|..axxxxaaabb|ttteaaaaadb.|...abbbbbbbb|....d.....bb|...........b",
        "lord": "...ddddd....|..aaaaaaa..b|.axxadaadabb|aeaadaadaabb|aaaaadaadab.|yaaadaadaabb|.bbbbbbbb.bb|...dd.dd...b",
    }[shape]
    return F.art(R, 16, pal)


FISH = {"reed_perch": ("perch", "8cae54", "4e6c34", "36502a"), "copper_dace": ("slim", "c8804a", "8a4a24", "f4b070"), "rain_eel": ("eel", "5478a8", "2e4670", "a8d8f0"),
        "willow_bream": ("bream", "c0b468", "7e7434", "8a9c4a"), "glass_minnow": ("small", "bcecf8", "6cb0cc", "f07088"), "dusk_tench": ("bream", "7a6a9c", "48386a", "d8a060"),
        "fan_flounder": ("flat", "c8a878", "86663c", "9a7a4c"), "sail_mackerel": ("slim", "4a90b8", "a8c4d0", "1e4a70"), "lantern_ray": ("ray", "3c4a88", "20285a", "ffe070"),
        "blind_loach": ("cat", "e0c8c4", "a08080", "c0a09c"), "river_lord": ("lord", "3e8a50", "1c4a2a", "f0cc52"), "moon_carp": ("lord", "b8c8f0", "6878b0", "fff4b0"),
        "storm_blade": ("sword", "4a5cb0", "242e68", "ffe27a"), "ember_cat": ("cat", "e0642c", "8a2410", "ffd060")}


def icons():
    for k, a in ICON.items():
        F.art(a, 16).save(os.path.join(SPR, "icon_%s.png" % k))
    for k, a in FISH.items():
        fish(*a).save(os.path.join(SPR, "icon_fish_%s.png" % k))
    for k, col in (("star_melon", "4a7ac8"), ("moonvine", "d8e4ff")):
        F.seed_icon(col).save(os.path.join(SPR, "icon_seed_%s.png" % k))
    for k, a in PLACE.items():
        F.art(a, 16).save(os.path.join(SPR, "icon_%s.png" % k))


_SPR = ".l..l..l..l.|..l.l..l.l..|xxx..xx..xxx|XxxxxxxxxxxX|..XXxiixXX..|....xxxX....|.....xX.....|.....xX.....|....xxxX....|..xxxxxxxX..|..XXXXXXXX.."
PLACE = {
    "ev_sprinkler1": _SPR.replace("x", "u").replace("X", "U"), "ev_sprinkler2": _SPR.replace("x", "t").replace("X", "T"),
    "ev_sprinkler3": _SPR.replace("xiix", "yqqy").replace("x", "y").replace("X", "Y"),
    "ev_d_garland": "...gGrgGm...|.ggmGgGgygG.|gGg.GggG.gGg|rG..y..r..Gy|g..........g|mG........Gr|b..........b|bG........mb|b..........b|bg........gb|b..........b|bB........Bb",
    "ev_d_scare": "....mPPm....|..PPPPPPPP..|...oooooO...|...oDooDO...|...ooDDoO...|yb.rryyrrRby|bbbrryyrrRbb|y..rryyrrR.y|...RRyyRRR..|.....bB.....|.....bB.....|.....bB.....",
    "ev_d_lamp": "....DDDD....|..oyyyyyyo..|.oyyiiyyyyo.|.OOOOOOOOOO.|.oyyiiyyyyo.|.oyyyyyyyyo.|.OOOOOOOOOO.|..oyyyyyyo..|....DDDD....|.....r......|.....rR.....|.....r......",
    "ev_d_fish": "yb..........|.brrrrrr..r.|.rwrrRrrrrR.|.rDrRrrRrrR.|.bRRRRRR..R.|.b..........|.bllllll..l.|.lwllLlllL..|.lDlLllLllL.|.bLLLLLL..L.|.b..........|.bB.........",
    "ev_d_cup": "..yyyyyyyy..|yyyiyyyyYyyY|y.yiyyyyYY.Y|y.yiyrryYY.Y|yyyiyrryYYYY|..yyyyyyYY..|...yyyyYY...|....yyYY....|.....yY.....|....yyYY....|..bbbbbbbB..|..BBBBBBBB..",
    "ev_d_snow": "..ww....ww..|..wwwwwwww..|..wDwwwwDs..|..wwwDDwws..|...wwDDws...|..rrrrrrrR..|.wwwwwrRwws.|wwwwwwrRwwws|wwwwwwwwwwss|wwwwwwwwwwss|.wwwwwwwwss.|..ssssssss..",
}


def crops():
    import make_v050 as V
    for k, look in (("star_melon", ("vine", "4a9a5c", "4a7ac8")), ("moonvine", None)):
        if look is None:                                                                  # Ay Sarmaşığı: direğe sarılan beyaz çiçekler
            for st in range(4):
                c = C(16, 24, 500 + st)
                hh = (4, 10, 17, 20)[st]
                if st:
                    c.vline(8, 23 - hh, 22, WD[3]); c.vline(9, 23 - hh, 22, WD[1])
                for i in range(hh):
                    y = 22 - i
                    x = 8 + round(math.sin(i * .8) * 2.4)
                    c.put(x, y, LEAF[3]); c.put(x + (1 if i % 2 else -1), y, LEAF[2 if i % 3 else 4])
                    if st >= 2 and i % 5 == 2:
                        c.put(x + 2, y, LEAF[4]); c.put(x - 2, y, LEAF[3])
                if st == 3:
                    for x, y in ((5, 6), (11, 9), (6, 14), (11, 17), (8, 3)):
                        c.blob(x, y, 1.9, 1.9, WH, light=.9, noise=0); c.put(x, y, hexc("ffe88a"))
                c.outline(.55)
                out(c, "crop_%s_%d" % (k, st))
            continue
        V.CROP_LOOK[k] = look
        for st in range(4):
            im = V.crop(k, st).img
            if st == 3:
                im = Image.new("RGBA", (18, 20))
                b = V.crop(k, 2).img
                im.alpha_composite(b, (1, 20 - b.height))
                ic = F.art(ICON[k])
                ic = ic.crop(ic.getbbox())
                im.alpha_composite(ic, ((18 - ic.width) // 2, 19 - ic.height))
            im.save(os.path.join(SPR, "crop_%s_%d.png" % (k, st)))


def stars():
    """Ürün kalitesi yıldızı (yuvanın köşesinde): bronz, gümüş, altın."""
    a = ("....k....", "...kak...", "...kak...", "kkkaaakkk", "kaaaaabbk", ".kaaabbk.", ".kaabbbk.", "kaabkbbbk", "kkkk.kkkk")
    d = os.path.join(ROOT, "assets", "ui")
    d = d if os.path.isdir(d) else SPR
    for i, (x, y) in enumerate((("f0a868", "a8602c"), ("eef2f8", "9aa6b8"), ("ffe27a", "e0a020")), 1):
        im = Image.new("RGBA", (9, 9))
        for j, r in enumerate(a):
            for q, ch in enumerate(r):
                if ch != ".":
                    im.putpixel((q, j), K[:3] + (255,) if ch == "k" else F.h(x if ch == "a" else y))
        im.save(os.path.join(SPR, "ev_q%d.png" % i))


def main():
    L = livestock()
    creatures()
    for k, (fn, n) in BLD.items():
        for l in range(1, n + 1):
            out(fn(l), "ev_b_%s%d" % (k, l))
    for k in ("seed", "store", "inn", "hall", "museum", "smith", "wood", "heal", "tailor", "animal", "fish"):
        out(town(k), "ev_t_" + k)
    out(fountain(), "ev_t_fountain")
    out(stage(), "ev_t_stage")
    small()
    crops()
    stars()
    machines()
    icons()
    return L


if __name__ == "__main__":
    main()
