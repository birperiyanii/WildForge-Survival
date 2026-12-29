"""1.0.0.4.3 boss can çubukları: her boss'un kendi görünüşünden çerçeve + dolgu (assets/sprites/bossbar_<id>.png,
bossfill_<id>.png). Çerçeve 160×32, dolgu penceresi x 24-135, y 13-20. python tools/make_v1043_bars.py"""
import math
import os
import random
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools", "yeni_tarz"))
from agac import C, outline  # noqa: E402
SPR = os.path.join(ROOT, "assets", "sprites")
W, H = 160, 32
X0, X1, Y0, Y1 = 24, 135, 13, 20                # dolgu penceresi
DARK = (38, 26, 38)
STONE = [(66, 58, 60), (104, 94, 92), (142, 130, 122), (178, 166, 152), (216, 206, 190)]
PURP = [(30, 18, 44), (52, 32, 74), (80, 52, 106), (114, 80, 142), (156, 120, 182)]
LAVA = [(92, 22, 20), (150, 40, 26), (206, 74, 34), (242, 124, 50), (255, 184, 96)]
WARD = [(54, 40, 96), (88, 68, 146), (124, 102, 186), (162, 140, 218), (208, 190, 248)]


def ball(c, cx, cy, rx, ry, P, seed=1):
    r = random.Random(seed)
    for y in range(int(cy - ry), int(cy + ry) + 1):
        for x in range(int(cx - rx), int(cx + rx) + 1):
            dx, dy = (x + .5 - cx) / rx, (y + .5 - cy) / ry
            if dx * dx + dy * dy <= 1:
                t = dx * 0.5 + dy * 0.75 + r.uniform(-.1, .1)
                c.p(x, y, P[4] if t < -.55 else P[3] if t < -.15 else P[2] if t < .3 else P[1] if t < .62 else P[0])


def window(im):
    """Dolgu penceresini açar, iç kenarına koyu çizgi koyar."""
    px = im.load()
    for y in range(Y0 - 1, Y1 + 2):
        for x in range(X0 - 1, X1 + 2):
            inn = X0 <= x <= X1 and Y0 <= y <= Y1
            px[x, y] = (0, 0, 0, 0) if inn else DARK + (255,)
    return im


def golem():
    c = C(W, H)
    r = random.Random(3)
    for x in range(12, 148):                               # yontulmamış taş levha
        a = 8 + (x // 9 * 7) % 3 // 2
        b = 25 - (x // 11 * 5) % 3 // 2
        for y in range(a, b + 1):
            t = (y - a) / float(b - a)
            c.p(x, y, STONE[4] if t < .1 else STONE[3] if t < .3 else STONE[2] if t < .7 else STONE[1])
            if r.random() < .06:
                c.p(x, y, STONE[1])
    for x in range(20, 146, 13):                           # taş aralıkları
        for y in range(8, 26):
            if c.has(x, y):
                c.p(x + (y % 5 == 0), y, STONE[0])
    for x in list(range(30, 44)) + list(range(88, 97)) + list(range(118, 131)):   # yosun
        for k in range(r.randrange(1, 4)):
            if c.has(x, 9 + k):
                c.p(x, 9 + k, (74, 122, 52) if k else (112, 164, 70))
    ball(c, 14, 17, 12, 13, STONE, 4)                      # golemin başı
    for x in (9, 10, 11, 17, 18, 19):
        c.p(x, 16, (255, 214, 96)); c.p(x, 17, (236, 150, 40))
    for x in range(10, 19):
        c.p(x, 23, STONE[0])
    c.p(21, 9, STONE[0]); c.p(20, 10, STONE[0]); c.p(20, 11, STONE[0]); c.p(19, 12, STONE[0])
    ball(c, 146, 17, 12, 12, STONE, 5)                     # yumruk: çekirdekli
    ball(c, 146, 17, 5, 5, [(150, 90, 20), (206, 136, 36), (244, 190, 70), (255, 224, 120), (255, 246, 190)], 6)
    return window(outline(c.im))


def spider():
    c = C(W, H)
    for x in range(14, 146):                               # ağ örülü ince gövde
        for y in range(10, 24):
            t = (y - 10) / 13.0
            c.p(x, y, PURP[4] if t < .1 else PURP[3] if t < .25 else PURP[2] if t < .7 else PURP[1])
    WEB = (226, 220, 236)
    for x0 in range(20, 144, 14):                          # sarkan ağ kemerleri
        for i in range(15):
            y = 10 - 0 + int(round(-3 * math.sin(i / 14.0 * math.pi)))
            c.p(x0 + i, y - 1 if False else y, WEB)
            y2 = 23 + int(round(4 * math.sin(i / 14.0 * math.pi)))
            c.p(x0 + i, y2, WEB)
    for sx, d in ((14, -1), (146, 1)):                     # bacaklar
        for k, (yy, up) in enumerate(((8, -6), (13, -3), (20, 3), (24, 6))):
            for i in range(11):
                y = yy + up * math.sin(min(1, i / 6.0) * math.pi / 2) + (0 if i < 6 else (i - 6) * (1 if up < 0 else 0.4))
                x = sx + d * i * 1.1 - d * 2
                c.p(x, y, PURP[2]); c.p(x, y + 1, PURP[0])
    ball(c, 18, 16, 10, 10, PURP, 7)
    for i in range(-5, 6):                                 # kızıl haç
        c.p(18, 14 + i, (206, 28, 84)); c.p(19, 14 + i, (150, 14, 60))
        if abs(i) < 5:
            c.p(18 + i, 12, (206, 28, 84))
    ball(c, 142, 16, 10, 9, PURP, 8)                       # gözlü baş
    for x, y in ((137, 15), (140, 14), (143, 14), (146, 15), (139, 18), (144, 18)):
        c.p(x, y, (255, 92, 104)); c.p(x + 1, y, (255, 200, 200))
    for x in (139, 144):
        c.p(x, 22, WEB); c.p(x, 23, WEB); c.p(x, 24, (190, 180, 206))
    return window(outline(c.im))


def wyrm():
    c = C(W, H)
    for k in range(13):                                    # boğumlu gövde çerçeveyi sarar
        cx = 14 + k * 10.2
        cy = 16.5 + math.sin(k * 0.9) * 1.2
        ball(c, cx, cy, 8, 7.5 + min(k, 4) * 0.7, LAVA, 20 + k)
    for i in range(9):                                     # kuyruk
        w = 1 + i * 0.6
        for y in range(int(17 - w), int(17 + w) + 1):
            c.p(1 + i, y, LAVA[2] if y < 17 else LAVA[1])
    ball(c, 145, 15, 12, 12, [(120, 34, 22), (188, 62, 30), (236, 112, 44), (255, 164, 78), (255, 220, 150)], 40)
    for x, y in ((141, 13), (142, 13), (148, 13), (149, 13), (141, 14), (149, 14)):
        c.p(x, y, (40, 14, 18))
    c.p(142, 14, (255, 250, 200)); c.p(148, 14, (255, 250, 200))
    for x in range(139, 152):                              # dişli ağız
        c.p(x, 20, (80, 16, 18)); c.p(x, 21, (255, 240, 210) if x % 3 == 0 else (80, 16, 18))
    for d in (-1, 1):                                      # antenler
        for i in range(4):
            c.p(145 + d * (4 + i * 0.7), 4 - i, (76, 48, 96))
    for x in range(20, 134, 9):                            # sırt dikenleri
        for i in range(4):
            c.p(x + i - 1, 8 - (2 if i in (1, 2) else 0) - 1, LAVA[1]); c.p(x + i - 1, 8 - 1, LAVA[2])
        c.p(x + 1, 4, LAVA[3])
    return window(outline(c.im))


GEMS = (("red", [(120, 24, 24), (186, 44, 34), (236, 90, 50), (255, 154, 96), (255, 220, 180)]),
        ("blue", [(20, 50, 120), (34, 92, 180), (64, 144, 226), (132, 200, 250), (214, 240, 255)]),
        ("green", [(18, 82, 40), (36, 130, 60), (78, 182, 86), (148, 224, 130), (220, 250, 196)]),
        ("gold", [(130, 88, 14), (196, 144, 26), (244, 200, 56), (255, 232, 124), (255, 250, 214)]))


def gem(c, cx, cy, r, P):
    for y in range(cy - r, cy + r + 1):
        for x in range(cx - r, cx + r + 1):
            d = abs(x - cx) + abs(y - cy)
            if d <= r:
                c.p(x, y, P[4] if x <= cx and y < cy and d > r - 2 else P[3] if y < cy and x < cx else
                    P[2] if y < cy or x < cx else P[1] if d < r else P[0])


def warden():
    c = C(W, H)
    for x in range(12, 148):
        for y in range(9, 25):
            t = (y - 9) / 15.0
            c.p(x, y, WARD[4] if t < .08 else WARD[3] if t < .28 else WARD[2] if t < .72 else WARD[1])
    G = [(120, 84, 24), (190, 142, 44), (240, 204, 96)]
    for x in range(12, 148):                               # altın şeritler
        c.p(x, 10, G[2] if x % 6 < 3 else G[1]); c.p(x, 23, G[1] if x % 6 < 3 else G[0])
    for i in range(90):                                    # altın halkalar
        a = i / 90.0 * 2 * math.pi
        for cx in (13, 146):
            c.p(cx + math.cos(a) * 12, 16 + math.sin(a) * 12, G[2] if math.sin(a) < 0 else G[1])
    ball(c, 13, 16, 9, 9, WARD, 50)
    ball(c, 146, 16, 9, 9, WARD, 51)
    gem(c, 13, 16, 5, [(110, 40, 90), (170, 84, 140), (226, 150, 196), (250, 206, 232), (255, 244, 252)])
    gem(c, 146, 16, 5, [(110, 40, 90), (170, 84, 140), (226, 150, 196), (250, 206, 232), (255, 244, 252)])
    for i, (_n, P) in enumerate(GEMS):                     # dört element taşı, kendi çeyreğinin üstünde
        gem(c, 38 + i * 28, 7, 4, P)
    return window(outline(c.im))


def fill(bid):
    im = Image.new("RGBA", (X1 - X0 + 1, Y1 - Y0 + 1))
    P0 = {"stone_golem": [(150, 90, 20), (206, 136, 36), (244, 190, 70), (255, 224, 120), (255, 246, 190)],
          "spider_queen": [(96, 12, 60), (150, 20, 84), (206, 40, 110), (238, 96, 150), (255, 180, 206)],
          "ember_wyrm": [(170, 44, 16), (226, 84, 20), (252, 140, 34), (255, 196, 72), (255, 240, 160)]}.get(bid)
    r = random.Random(9)
    for x in range(im.width):
        P = P0 or GEMS[min(3, x * 4 // im.width)][1]
        for y in range(im.height):
            v = (4, 3, 3, 2, 2, 2, 1, 0)[y]
            if bid == "stone_golem" and (x + y * 2) % 13 == 0:
                v = max(0, v - 1)
            if bid == "spider_queen" and (x + y) % 8 == 0:
                v = min(4, v + 1)
            if bid == "ember_wyrm" and r.random() < .16:
                v = min(4, v + 1)
            if P0 is None and x and x % (im.width // 4) == 0:
                v = 0
            im.putpixel((x, y), P[v] + (255,))
    return im


ALL = {"stone_golem": golem, "spider_queen": spider, "ember_wyrm": wyrm, "element_warden": warden}
if __name__ == "__main__":
    sh = Image.new("RGB", (1000, 760), (70, 110, 60))
    for i, (b, f) in enumerate(ALL.items()):
        a, q = f(), fill(b)
        a.save(os.path.join(SPR, "bossbar_%s.png" % b))
        q.save(os.path.join(SPR, "bossfill_%s.png" % b))
        base = Image.new("RGBA", (W, H))
        for x in range(X0, X1 + 1):
            for y in range(Y0, Y1 + 1):
                base.putpixel((x, y), (26, 16, 26, 255))
        base.alpha_composite(q.crop((0, 0, int(q.width * .7), 8)), (X0, Y0))
        base.alpha_composite(a)
        k = base.resize((W * 6, H * 5 + H), 0)
        sh.paste(k, (10, 5 + i * 190), k)
    sh.save("/tmp/s43/bars.png")
