"""v1.0.0.3.7 (3.4 cihaz testi hatası 3): gerçek dünyaya karşılık gelen biyomların canlıları ve bitkileri.

Yeni canlılar (2 kare) ve doğal nesneler pixelart.Canvas ile, v0.4.0 üslubunda (üç çeyrek üstten bakış, sol üstten
ışık, ana hat) çizilir. Bütün görseller bu dosyadaki kodla üretilir.
Çalıştır: python tools/make_v1037_fauna.py"""
import os
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pixelart import Canvas, ramp, hexc, LEAF, LEAF_DARK, BARK, STONE, FUR_GREY, FUR_BROWN, FUR_TAN, WHITE  # noqa
from make_v040 import quad, bird, K  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SP = os.path.join(ROOT, "assets", "sprites")

LION = ramp("4a2c10", "7a4a1a", "a8702c", "cc9440", "e4b464", "f6d898")
MANE = ramp("2a1408", "4a2410", "6e3816", "8e4c1e", "b06a2c")
ZEBRA = ramp("7a7a7a", "b8b8b8", "dadada", "ececec", "f8f8f8", "ffffff")
GIRAFFE = ramp("6a4214", "9a6420", "c88c34", "e0ae52", "f0cc7a", "f8e4ac")
ELEPH = ramp("2e2c30", "48464c", "65636a", "838189", "a3a1a8", "c4c2c8")
REIN = ramp("2e2016", "4a3426", "6a503a", "8c6e52", "ae9070", "d2b896")
POLAR = ramp("8a929a", "b4bcc4", "d4dae0", "e8ecf0", "f6f8fa", "ffffff")
MOOSE = ramp("1c120c", "2e1e14", "46301e", "5e432a", "7a5a3a", "98784e")
LYNX = ramp("4a3a2a", "6e5a44", "927a5c", "b49c7c", "d2bea0", "eedcc4")
BEAVER = ramp("2a1608", "4a2810", "6a3c18", "8a5424", "a86e36")
CRABR = ramp("4a0e08", "7a1a0e", "b02c16", "d84a26", "f07a48", "ffb090")
TURTLE = ramp("1a3020", "2a4a30", "3c6a42", "56885a", "7aa878", "a8cca0")
SHELL = ramp("3a2a14", "5c4420", "806030", "a08048", "c0a066")
GULL = ramp("7a8088", "a8aeb6", "ccd0d6", "e8eaee", "ffffff")
MARMOT = ramp("3a2a1a", "5a4228", "7c5c3a", "9e7c52", "bea070", "dcc49a")
HORN = ramp("5a4a30", "8a7650", "b8a274", "dccaa0")


def antlers(c, x, y, big=False, col=HORN):
    s = 2 if big else 1
    c.line(x, y, x - 2 * s, y - 3 * s, col[2])
    c.line(x - 1 * s, y - 2 * s, x - 3 * s, y - 2 * s, col[2])
    c.line(x + 2, y, x + 3 * s + 1, y - 3 * s, col[3])
    c.line(x + 2 + s, y - 2 * s, x + 4 * s + 1, y - 2 * s, col[3])
    if big:                                   # geyik/ren geyiği değil, kürek boynuz (Kanada geyiği)
        c.rect(x - 5, y - 6, x - 2, y - 5, col[2])
        c.rect(x + 3, y - 6, x + 7, y - 5, col[3])


def lion(f):
    c = Canvas(30, 22, 101)
    quad(c, LION, (13, 12, 8.5, 4.2), (24.5, 8.5, 3.0), (7, 9, 17, 19), 6, f,
         tail=lambda c: (c.line(5, 11, 1, 14, LION[2]), c.rect(0, 14, 1, 15, MANE[1])),
         ears=lambda c: c.blob(23.5, 8, 4.6, 4.4, MANE, light=0.55),
         extra=lambda c: (c.blob(25.5, 9, 2.6, 2.4, LION, light=0.7), c.put(26, 8, K), c.put(28, 10, LION[0])),
         leg_r=LION)
    return c


def lioness(f):
    c = Canvas(28, 20, 102)
    quad(c, LION, (12, 11, 8, 3.8), (23, 7.5, 2.6), (7, 9, 16, 18), 6, f,
         tail=lambda c: c.line(4, 10, 1, 13, LION[2]),
         ears=lambda c: (c.put(22, 5, LION[2]), c.put(24, 5, LION[3])),
         extra=lambda c: (c.put(24, 7, K), c.put(25, 9, LION[0])), leg_r=LION)
    return c


def zebra(f):
    c = Canvas(30, 26, 103)

    def stripes(c):
        for x in range(7, 22, 3):
            c.line(x, 9, x + 1, 16, hexc("1a1a1e"))
        for i in range(4):
            c.put(19 + i // 2, 6 + i, hexc("1a1a1e"))
        c.put(26, 5, K)
        c.rect(27, 7, 28, 8, hexc("2a2a2e"))
    quad(c, ZEBRA, (13, 13, 8.5, 4.5), (25.5, 6.5, 3.0), (7, 9, 17, 19), 8, f,
         tail=lambda c: (c.line(5, 11, 2, 18, hexc("2a2a2e"))),
         ears=lambda c: (c.line(19, 11, 23, 6, ZEBRA[3]), c.line(20, 12, 24, 7, ZEBRA[2]), c.put(24, 3, K)),
         extra=stripes, leg_r=ZEBRA)
    return c


def giraffe(f):
    c = Canvas(30, 40, 104)
    c.shadow(13, 38, 9, 1.6)
    for i, lx in enumerate((8, 10, 17, 19)):
        off = 1 if (i % 2) ^ f else -1
        c.rect(lx + off * 0.5, 26, lx + off * 0.5 + 1, 37, GIRAFFE[2])
        c.put(lx + off * 0.5, 37, GIRAFFE[0])
    c.line(5, 24, 2, 31, GIRAFFE[1])
    c.blob(13, 24, 8, 4.6, GIRAFFE, light=0.55)
    for k in range(13):                       # uzun boyun
        y = 21 - k
        c.rect(19 + k * 0.45, y, 21 + k * 0.45, y, GIRAFFE[3 if k % 3 else 2])
    c.blob(25.5, 6.5, 3.0, 2.2, GIRAFFE, light=0.65)
    c.rect(24, 2, 24, 4, GIRAFFE[1])
    c.rect(26, 2, 26, 4, GIRAFFE[1])
    c.put(26, 6, K)
    for x, y in ((9, 22), (13, 21), (16, 23), (11, 25), (15, 26), (19, 18), (21, 13), (23, 9)):
        c.rect(x, y, x + 1, y + 1, GIRAFFE[0])
    c.outline(0.5)
    return c


def elephant(f):
    c = Canvas(36, 30, 105)
    c.shadow(17, 28, 13, 2)
    for i, lx in enumerate((7, 11, 21, 25)):
        off = 1 if (i % 2) ^ f else -1
        c.rect(lx + off * 0.5, 19, lx + off * 0.5 + 3, 27, ELEPH[2 if i % 2 else 1])
    c.line(4, 13, 2, 19, ELEPH[1])
    c.blob(16, 14, 12, 7.5, ELEPH, light=0.55)
    c.blob(28.5, 10.5, 5, 5, ELEPH, light=0.62)
    c.blob(25, 10, 3.2, 4.6, ELEPH, light=0.45)        # kulak
    c.line(32, 12, 33, 19, ELEPH[2])
    c.line(33, 19, 34, 23 - f, ELEPH[3])               # hortum
    c.line(31, 14, 33, 16, hexc("f0ead8"))             # fildişi
    c.put(30, 9, K)
    c.outline(0.5)
    return c


def reindeer(f):
    c = Canvas(26, 26, 106)
    quad(c, REIN, (11, 15, 7, 3.6), (20.5, 10.5, 2.4), (6, 8, 14, 16), 7, f,
         tail=lambda c: c.put(3, 13, WHITE[2]),
         ears=lambda c: antlers(c, 19, 7),
         extra=lambda c: (c.hline(8, 16, 18, WHITE[1]), c.put(21, 10, K), c.put(23, 11, REIN[0])), leg_r=REIN)
    return c


def moose(f):
    c = Canvas(32, 32, 107)
    quad(c, MOOSE, (13, 19, 9, 4.8), (25.5, 14, 3.0), (7, 9, 18, 20), 8, f,
         tail=lambda c: c.put(3, 17, MOOSE[1]),
         ears=lambda c: antlers(c, 24, 10, big=True),
         extra=lambda c: (c.rect(26, 16, 28, 18, MOOSE[1]), c.put(26, 13, K)), leg_r=MOOSE)
    return c


def polar_bear(f):
    c = Canvas(30, 20, 108)
    quad(c, POLAR, (13, 10, 10, 5), (25, 9, 3.6), (6, 9, 17, 20), 5, f,
         ears=lambda c: (c.put(23, 5, POLAR[1]), c.put(26, 5, POLAR[1])),
         extra=lambda c: (c.put(28, 10, K), c.put(25, 8, K)), leg_r=POLAR)
    return c


def lynx(f):
    c = Canvas(22, 16, 109)
    quad(c, LYNX, (10, 9, 6.5, 3.2), (18, 6.5, 2.6), (5, 7, 13, 15), 5, f,
         tail=lambda c: c.rect(2, 7, 3, 8, LYNX[1]),
         ears=lambda c: (c.put(16, 4, LYNX[2]), c.put(16, 3, K), c.put(19, 4, LYNX[2]), c.put(19, 3, K)),
         extra=lambda c: ([c.put(x, y, LYNX[0]) for x, y in ((7, 8), (10, 7), (12, 9), (9, 10))],
                          c.put(19, 6, K), c.hline(17, 20, 8, LYNX[5])), leg_r=LYNX)
    return c


def beaver(f):
    c = Canvas(18, 11, 110)
    c.shadow(9, 10, 7, 1.2)
    c.blob(3, 8, 2.8, 1.4, ramp("1a1410", "2a2018", "3c3024"), light=0.5)   # kürek kuyruk
    c.blob(9, 6.5 - f * 0.4, 5.2, 3.4, BEAVER, light=0.55)
    c.blob(14, 6, 2.6, 2.2, BEAVER, light=0.65)
    c.put(15, 5, K)
    c.put(16, 7, hexc("f0e0a0"))
    for lx in (6, 11):
        c.put(lx + f, 10, BEAVER[0])
    c.outline(0.55)
    return c


def crab(f):
    c = Canvas(15, 10, 111)
    c.shadow(7, 9, 6, 1.1)
    for k, (ex, ey) in enumerate(((1, 8), (3, 9), (11, 9), (13, 8))):
        c.line(7, 6, ex + (f if k % 2 else -f), ey, CRABR[1])
    c.blob(7.5, 5.5, 4.8, 2.8, CRABR, light=0.6)
    c.blob(1.8, 4 - f, 1.6, 1.3, CRABR, light=0.6)
    c.blob(13.2, 4 + f, 1.6, 1.3, CRABR, light=0.6)
    c.put(6, 3, K)
    c.put(9, 3, K)
    c.outline(0.5)
    return c


def sea_turtle(f):
    c = Canvas(20, 14, 112)
    c.shadow(10, 13, 8, 1.2)
    for (x, y), d in zip(((4, 4), (15, 4), (5, 11), (15, 11)), (1, -1, -1, 1)):
        c.blob(x + d * f * 0.5, y, 2.2, 1.3, TURTLE, light=0.6)
    c.blob(10, 7.5, 6.5, 4.4, SHELL, light=0.55)
    for x, y in ((8, 6), (11, 6), (10, 9), (7, 9), (13, 8)):
        c.put(x, y, SHELL[0])
    c.blob(17.5, 7, 2.2, 1.8, TURTLE, light=0.65)
    c.put(18, 6, K)
    c.outline(0.5)
    return c


def marmot(f):
    c = Canvas(14, 13, 113)
    c.shadow(7, 12, 5, 1.1)
    c.blob(7, 8 - f * 0.5, 4, 3.6, MARMOT, light=0.55)
    c.blob(8.5, 4 - f * 0.5, 2.6, 2.3, MARMOT, light=0.65)
    c.put(9, 3 - f, K)
    c.put(10, 5 - f, MARMOT[0])
    c.rect(4, 11, 5, 11, MARMOT[1])
    c.rect(9, 11, 10, 11, MARMOT[1])
    c.outline(0.55)
    return c


# ------------------------------------------------------------------------------------------ bitkiler, yapılar
ACACIA_LEAF = ramp("2a3a18", "3e5420", "56702a", "728c36", "92aa48", "b4c462")
BAMBOO = ramp("2a4a1a", "3e6a22", "56902e", "74b03c", "98cc58", "c4e488")
ADOBE = ramp("5a3a20", "7e5430", "a27244", "bc8c5a", "d4aa78", "e8c89a")
TERM = ramp("4a2e16", "6a4422", "8c5c30", "a87642", "c49458")
SAGUARO = ramp("1a3a22", "24502c", "306a38", "428a48", "5aa45c", "7cc076")
SAND_STONE = ramp("6a5038", "8e6e4e", "b08e68", "ccaa84", "e2c6a2")


def acacia():
    c = Canvas(40, 36, 201)
    c.shadow(20, 34, 12, 2)
    c.box(18, 18, 21, 34, BARK, top=0.5, front=0.3, top_h=1)
    c.line(19, 22, 12, 13, BARK[2])
    c.line(20, 22, 28, 12, BARK[3])
    for cx, cy, rx, ry in ((8, 11, 7, 3.2), (20, 9, 9, 3.8), (31, 11, 7, 3.2), (14, 8, 6, 2.6), (26, 8, 6, 2.6)):
        c.blob(cx, cy, rx, ry, ACACIA_LEAF, light=0.62)                    # şemsiye taç
    c.outline(0.55)
    return c.img


def baobab():
    c = Canvas(34, 40, 202)
    c.shadow(17, 38, 11, 2)
    c.box(11, 14, 23, 38, ramp("4a3628", "6a5040", "8a6a54", "a8886c", "c4a688"), top=0.55, front=0.3, top_h=2)
    for x0, x1 in ((12, 4), (16, 13), (19, 22), (22, 30)):
        c.line(x0, 15, x1, 8, BARK[3])
    for cx, cy in ((5, 7), (13, 5), (22, 6), (30, 8)):
        c.blob(cx, cy, 4.4, 2.6, LEAF_DARK, light=0.6)
    c.outline(0.55)
    return c.img


def termite_mound():
    c = Canvas(18, 26, 203)
    c.shadow(9, 24, 7, 1.6)
    c.blob(9, 18, 7, 6, TERM, light=0.55, flat_bottom=True)
    c.blob(8, 11, 4.6, 5.6, TERM, light=0.58)
    c.blob(9, 5, 2.6, 4, TERM, light=0.62)
    for x, y in ((6, 14), (11, 17), (8, 9), (12, 21)):
        c.put(x, y, TERM[0])
    c.outline(0.55)
    return c.img


def saguaro():
    c = Canvas(20, 34, 204)
    c.shadow(10, 32, 6, 1.6)
    c.box(8, 4, 12, 32, SAGUARO, top=0.6, front=0.3, top_h=1)
    c.box(2, 12, 5, 21, SAGUARO, top=0.6, front=0.3, top_h=1)
    c.rect(5, 19, 8, 21, SAGUARO[2])
    c.box(15, 8, 18, 18, SAGUARO, top=0.6, front=0.3, top_h=1)
    c.rect(12, 16, 15, 18, SAGUARO[3])
    for y in range(6, 31, 3):
        c.put(10, y, SAGUARO[5])
    c.outline(0.55)
    return c.img


def bamboo():
    c = Canvas(18, 38, 205)
    c.shadow(9, 36, 6, 1.4)
    for x, top in ((4, 4), (8, 1), (12, 6)):
        c.rect(x, top, x + 1, 36, BAMBOO[3])
        c.vline(x, top, 36, BAMBOO[2])
        for y in range(top + 5, 36, 6):
            c.hline(x, x + 1, y, BAMBOO[1])
        c.line(x + 1, top + 3, x + 5, top, BAMBOO[4])
        c.line(x, top + 8, x - 3, top + 5, BAMBOO[4])
    c.outline(0.5)
    return c.img


def shell_pile():
    c = Canvas(14, 9, 206)
    c.shadow(7, 8, 6, 1)
    pink = ramp("8a4a5a", "c07a88", "e6a8b4", "fad4dc", "ffffff")
    c.blob(4, 6, 2.6, 1.8, pink, light=0.7)
    c.blob(9, 5, 2.8, 2.2, SHELL, light=0.7)
    c.blob(11.5, 7, 1.8, 1.2, WHITE, light=0.7)
    c.line(8, 4, 10, 6, SHELL[0])
    c.outline(0.5)
    return c.img


def beaver_dam():
    c = Canvas(34, 16, 207)
    c.shadow(17, 14, 15, 1.6)
    c.blob(17, 10, 15, 4.6, ramp("2a2016", "4a3826", "6a5038", "86684a"), light=0.5, flat_bottom=True)
    for i in range(9):
        x = 3 + i * 3.4
        c.line(x, 13 - (i % 3), x + 5, 6 + (i % 2), BARK[2 + i % 3])
    c.outline(0.5)
    return c.img


def inuksuk():
    c = Canvas(18, 30, 208)
    c.shadow(9, 28, 7, 1.4)
    c.box(4, 21, 7, 28, STONE, top=0.6, front=0.35, top_h=1)
    c.box(11, 21, 14, 28, STONE, top=0.6, front=0.35, top_h=1)
    c.box(2, 16, 16, 20, STONE, top=0.65, front=0.35, top_h=1)
    c.box(6, 10, 12, 15, STONE, top=0.6, front=0.35, top_h=1)
    c.box(0, 7, 18, 9, STONE, top=0.65, front=0.35, top_h=1)
    c.box(7, 2, 11, 6, STONE, top=0.6, front=0.35, top_h=1)
    c.outline(0.55)
    return c.img


def adobe_ruin():
    c = Canvas(40, 30, 209)
    c.shadow(20, 28, 18, 2)
    c.box(2, 10, 18, 28, ADOBE, top=0.6, front=0.35, top_h=2)
    c.box(18, 14, 38, 28, ADOBE, top=0.6, front=0.35, top_h=2)
    c.rect(7, 18, 11, 28, ADOBE[0])                          # kapı boşluğu
    c.rect(25, 19, 28, 22, ADOBE[0])                         # pencere
    c.rect(32, 19, 34, 21, ADOBE[0])
    for x in range(3, 18, 4):
        c.rect(x, 8, x + 1, 9, ADOBE[3])                     # kırık dişli üst kenar
    c.line(38, 14, 34, 18, ADOBE[1])
    c.outline(0.55)
    return c.img


def coral():
    c = Canvas(18, 16, 210)
    c.shadow(9, 15, 7, 1.2)
    cor = ramp("6a1a2a", "a02c40", "d44a5a", "f07a80", "ffb0a8")
    for x0, x1, y1 in ((9, 4, 3), (9, 9, 1), (9, 14, 4), (6, 2, 8), (12, 16, 9)):
        c.line(x0, 14, x1, y1, cor[2])
        c.put(x1, y1, cor[4])
    c.blob(9, 13, 4, 2, ramp("4a3a5a", "6a5a7a", "8a7a9a"), light=0.6)
    c.outline(0.5)
    return c.img


def sandstone_arch():
    c = Canvas(44, 34, 211)
    c.shadow(22, 32, 20, 2)
    c.box(2, 10, 11, 32, SAND_STONE, top=0.6, front=0.35, top_h=2)
    c.box(33, 12, 42, 32, SAND_STONE, top=0.6, front=0.35, top_h=2)
    c.blob(22, 9, 20, 5, SAND_STONE, light=0.6)
    c.outline(0.55)
    return c.img


# ------------------------------------------------------------------------------------------ ikonlar
def icon_bamboo():
    c = Canvas(16, 16, 301)
    for x in (4, 8, 11):
        c.line(x, 14, x + 2, 2, BAMBOO[3])
        c.put(x + 1, 8, BAMBOO[1])
    c.outline(0.5)
    return c.img


def icon_seashell():
    c = Canvas(16, 16, 302)
    pink = ramp("8a4a5a", "c07a88", "e6a8b4", "fad4dc", "ffffff")
    c.blob(8, 9, 5.5, 4.2, pink, light=0.7)
    for x in (5, 7, 9, 11):
        c.line(8, 13, x, 6, pink[1])
    c.outline(0.5)
    return c.img


def icon_wood(col):
    c = Canvas(16, 16, 303)
    c.box(2, 5, 13, 11, col, top=0.6, front=0.35, top_h=2)
    c.blob(13, 8, 2, 3, col, light=0.8)
    c.put(13, 8, col[1])
    c.outline(0.5)
    return c.img


def icon_antler():
    c = Canvas(16, 16, 304)
    antlers(c, 6, 12, col=HORN)
    c.line(6, 12, 9, 14, HORN[2])
    c.outline(0.5)
    return c.img


def icon_baobab_fruit():
    c = Canvas(16, 16, 305)
    c.blob(8, 9, 4.2, 5.4, ramp("4a4020", "6e6230", "948646", "b8aa62", "d6ca88"), light=0.62)
    c.line(8, 3, 9, 1, BARK[2])
    c.outline(0.5)
    return c.img


def icon_coral():
    img = coral()
    return img.resize((16, 14), Image.NEAREST)


def main():
    out = {}
    for f in (0, 1):
        for name, fn in (("lion", lion), ("lion@lioness", lioness), ("zebra", zebra), ("giraffe", giraffe),
                         ("elephant", elephant), ("reindeer", reindeer), ("moose", moose), ("polar_bear", polar_bear),
                         ("lynx", lynx), ("beaver", beaver), ("beach_crab", crab), ("sea_turtle", sea_turtle),
                         ("marmot", marmot)):
            out["%s_%d" % (name, f)] = fn(f).img
        out["seagull_%d" % f] = bird(GULL, 13, 11, f, head=WHITE, beak=hexc("f0b030"), stand=(f == 0)).img
    for name, fn in (("acacia", acacia), ("baobab", baobab), ("termite_mound", termite_mound), ("saguaro", saguaro),
                     ("bamboo", bamboo), ("shell_pile", shell_pile), ("beaver_dam", beaver_dam),
                     ("inuksuk", inuksuk), ("adobe_ruin", adobe_ruin), ("coral", coral),
                     ("sandstone_arch", sandstone_arch)):
        out[name] = fn()
    out["icon_bamboo"] = icon_bamboo()
    out["icon_seashell"] = icon_seashell()
    out["icon_acacia_wood"] = icon_wood(ramp("4a2a16", "7a4a26", "a86a3a", "c88c52", "e2b07a"))
    out["icon_baobab_wood"] = icon_wood(ramp("4a3628", "6a5040", "8a6a54", "a8886c", "c4a688"))
    out["icon_antler"] = icon_antler()
    out["icon_coral"] = icon_coral()
    out["icon_baobab_fruit"] = icon_baobab_fruit()
    for k, img in out.items():
        img.save(os.path.join(SP, k + ".png"))
    print("v1037 canlı/bitki görselleri:", len(out))
    return out


if __name__ == "__main__":
    main()
