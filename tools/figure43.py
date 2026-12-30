"""1.0.0.4.3 insan figürü çizimi: köylüler (24 biyom x 20 meslek x kadın/erkek x yaşlı) ve onay resimleri.

Tuval 22x27; gövde eski köylü ve oyuncu çizimleriyle aynı ölçü ve ayak hizasındadır (16x24 + kenar payı 3),
böylece şapkalar, sırttaki ve eldeki aletler sığar. Yönler: down, up, right (left ayna)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pixelart import Canvas, hexc, ramp                                 # noqa: E402

W, H = 22, 27
OX, OY = 3, 3


def mk(h, n=5):
    """Tek renkten 5 tonluk rampa: gölge soğuk ve koyu, ışık sıcak ve açık."""
    r, g, b, _a = hexc(h)
    out = []
    for k in (0.42, 0.66, 1.0, 1.0, 1.0)[:3]:
        out.append((int(r * k), int(g * k), int(min(255, b * (k + 0.05))), 255))
    for t in (0.22, 0.46):
        out.append((int(r + (255 - r) * t), int(g + (250 - g) * t), int(b + (225 - b) * t), 255))
    return out


BLACK = hexc("1c1c28")
WHITE = hexc("ffffff")
SKINS = {"light": ramp("8f5a43", "c98f6e", "eebd97", "fbd3b0", "ffe6cc"),
         "tan": ramp("6e3f28", "a86e48", "d39a6c", "e6b587", "f4cda4"),
         "olive": ramp("5e4028", "94683f", "bb8c5c", "d2a878", "e6c49a"),
         "brown": ramp("3e2416", "6a402a", "925e3e", "ab7750", "c4936a"),
         "dark": ramp("2a1810", "4a2c1e", "6c442e", "835840", "9e7054"),
         "ash": ramp("4a3a34", "6e5a50", "94786a", "b89a88", "d2b8a6")}
HAIRS = {"black": mk("2c2830"), "brown": mk("6a4226"), "dark": mk("45291a"), "blond": mk("d0a24c"), "red": mk("b1481f"),
         "grey": mk("b4b4bc"), "white": mk("e6e6ea"), "teal": mk("3aa6b0"), "pink": mk("d87aa4"), "green": mk("4e8a4a")}
WOODC = mk("8b5a35")
IRON = ramp("33363f", "5a6070", "8b93a5", "b9c0cf", "e6eaf2")
GOLDC = ramp("5a3b0c", "8e6214", "c79a2a", "f0cc52", "fff0a0")
LEATH = mk("7a4a28")


class Fig:
    def __init__(self, d, f):
        self.c = Canvas(W, H, 1)
        self.d, self.f = d, f
        self.step = (0, 1, -1)[f]

    def p(self, x, y, c):
        self.c.put(x + OX, y + OY, c)

    def h(self, a, b, y, c):
        for x in range(a, b + 1):
            self.p(x, y, c)

    def v(self, x, a, b, c):
        for y in range(a, b + 1):
            self.p(x, y, c)

    def r(self, a, y0, b, y1, c):
        for y in range(y0, y1 + 1):
            self.h(a, b, y, c)

    def ell(self, cx, cy, rx, ry, R, y1=None):
        """Yumuşak gölgeli yuvarlak (ışık sol üstten); y1: alt sınır."""
        for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
            for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
                dx, dy = (x + .5 - cx) / rx, (y + .5 - cy) / ry
                if dx * dx + dy * dy > 1 or y1 is not None and y > y1:
                    continue
                q = dx * .55 + dy * .75
                self.p(x, y, R[3] if q < -.42 else R[2] if q < .38 else R[1])


# ------------------------------------------------------------------ gövde
def legs(g, R, boot, skin, kind):
    """kind: pants, bare (diz altı çıplak), boots (uzun çizme)"""
    s = g.step
    if g.d == "right":
        for x, q in ((8 - s, 1), (6 + s, 2)):
            for y in range(17, 22):
                c = R[q] if kind != "bare" or y < 19 else skin[q]
                if y >= (19 if kind == "boots" else 21):
                    c = boot[q]
                g.h(x, x + 2, y, c)
            g.p(x + 3, 21, boot[q])
    else:
        for x0, up in ((5, max(0, s)), (9, max(0, -s))):
            for y in range(17, 22 - up):
                c = R[2] if kind != "bare" or y < 19 else skin[2]
                e = R[1] if kind != "bare" or y < 19 else skin[1]
                if y >= (19 if kind == "boots" else 21) - up:
                    c, e = boot[2], boot[1]
                g.h(x0, x0 + 2, y, c)
                g.p(x0 + 2, y, e)


def torso(g, R, T, style, fem, S2):
    """Üst giysi. R ana kumaş, T süs, S2 ikinci kumaş."""
    d = g.d
    x0, x1 = (5, 10) if d == "right" else (4, 11)
    bot = {"robe": 20, "kimono": 20, "coat": 19, "fur": 18, "cloak": 19, "poncho": 16}.get(style, 17)
    if fem and style in ("tunic", "vest", "leaf", "wrap", "stripe"):
        bot = 19                                            # etek
    for y in range(11, bot + 1):
        a, b = x0, x1
        if fem and style not in ("fur", "poncho", "cloak") and 13 <= y <= 14 and d != "right":
            a, b = x0 + 1, x1 - 1                           # bel
        if y > 17 and d != "right" or fem and y > 16:
            a, b = x0 - (y > 18 and fem), x1 + (y > 18 and fem)
        if style == "poncho":
            w = (y - 11) // 2
            a, b = x0 - min(1, w), x1 + min(1, w)
        for x in range(a, b + 1):
            q = 3 if x <= a + 1 and y < 14 else 1 if x >= b - 1 or y == bot else 2
            g.p(x, y, R[q])
    mid = (x0 + x1) // 2
    if style == "stripe":
        for y in range(12, bot + 1, 2):
            g.h(x0 + (fem and y == 14), x1 - (fem and y == 14), y, T[2])
    elif style == "poncho":
        g.h(x0 - 1, x1 + 1, 15, T[2])
        for x in range(x0 - 1, x1 + 2, 2):
            g.p(x, 16, T[3])
        for x in range(x0, x1 + 1, 2):
            g.p(x, 13, S2[2])
    elif style == "fur":
        for x in range(x0, x1 + 1):
            g.p(x, 11, T[3 - (x % 2)])
            g.p(x, 18, T[3 - ((x + 1) % 2)])
        if d == "down":
            g.v(mid + 1, 12, 17, T[2])
    elif style == "coat":
        if d == "down":
            g.v(mid, 12, 19, R[0]); g.p(mid + 1, 13, T[3]); g.p(mid + 1, 15, T[3])
        g.h(x0, x1, 11, T[2])
    elif style == "robe":
        if d == "down":
            g.v(mid, 12, 20, T[2]); g.v(mid + 1, 12, 20, T[1])
        g.h(x0, x1, 15, S2[2]); g.h(x0, x1, 20, T[2])
    elif style == "kimono":
        if d == "down":
            for i in range(4):
                g.p(5 + i, 11 + i, T[3]); g.p(10 - i, 11 + i, T[2] if i < 2 else R[2])
        g.h(x0 + (fem and d != "right"), x1 - (fem and d != "right"), 14, S2[2]); g.h(x0, x1, 15, S2[1])
        for x, y in ((5, 18), (9, 17), (7, 19)):
            g.p(x, y, T[3])
    elif style == "leaf":
        for x in range(x0, x1 + 1):
            g.p(x, bot, R[3] if x % 2 else R[0]); g.p(x, bot - 1, R[2 + x % 2])
        g.h(x0, x1, 15, T[2])
        if d == "down":
            g.p(mid, 12, T[3]); g.p(mid + 1, 12, T[2])
    elif style == "wrap":
        for i in range(6):
            xx = x0 + 1 + i if d != "up" else x1 - 1 - i
            if x0 <= xx <= x1:
                g.p(xx, 11 + i // 2 + (i > 3), S2[3]); g.p(xx, 12 + i // 2 + (i > 3), S2[2])
        g.h(x0 + 1, x1 - 1, 15, T[2])
    elif style == "vest":
        if d == "down":
            g.v(mid, 11, 15, T[3]); g.v(mid + 1, 11, 15, T[2])
        g.h(x0 + (fem and d != "right"), x1 - (fem and d != "right"), 16 if not fem else 14, LEATH[1])
    elif style == "cloak":
        g.h(x0, x1, 11, T[2])
        if d == "down":
            g.r(6, 13, 9, 16, S2[2]); g.h(6, 9, 16, S2[1])
        for x in (x0, x0 + 3, x1 - 1):
            g.p(x, 19, (0, 0, 0, 0)) if False else None
    else:                                                    # tunic
        g.h(x0 + (fem and d != "right"), x1 - (fem and d != "right"), 14 if fem else 16, LEATH[1])
        if d == "down":
            g.p(mid, 14 if fem else 16, GOLDC[3])
            g.p(mid, 11, T[3]); g.p(mid + 1, 11, T[3]); g.p(mid, 12, T[2])
        if fem:
            g.h(x0 - 1 if d != "right" else x0, x1 + 1 if d != "right" else x1, bot, T[2])


def arms(g, R, skin, style, glove):
    s = g.step
    bare = style in ("leaf", "wrap", "vest")
    hand = glove or skin
    if g.d == "right":
        x = 7 + s
        for y in range(12, 16):
            g.p(x, y, (skin if bare and y > 12 else R)[1 if not bare else 2]); g.p(x + 1, y, (skin if bare and y > 12 else R)[2])
        g.p(x, 16, hand[2]); g.p(x + 1, 16, hand[3])
    else:
        for x, q in ((3, s), (12, -s)):
            for y in range(11, 16):
                c = skin if bare and y > 12 else R
                g.p(x, y + q, c[2] if x == 3 else c[1])
            g.p(x, 15 + q, hand[3 if x == 3 else 2]); g.p(x, 16 + q, hand[2])


# ------------------------------------------------------------------ baş
def head(g, skin, fem, old):
    g.ell(8, 7.2, 5.1, 4.9, skin)
    if g.d == "down":
        for x in (6, 10):
            g.p(x, 8, BLACK); g.p(x, 7, WHITE)
        if fem:
            g.p(5, 7, BLACK); g.p(11, 7, BLACK)
            g.p(5, 9, (232, 150, 130, 150)); g.p(11, 9, (232, 150, 130, 150))
            g.p(8, 10, hexc("b8504a"))
        else:
            g.p(8, 10, skin[1])
        if old:
            g.p(4, 9, skin[1]); g.p(12, 9, skin[1])
    elif g.d == "right":
        g.p(10, 8, BLACK); g.p(10, 7, WHITE)
        g.p(13, 9, skin[2])
        if fem:
            g.p(11, 7, BLACK); g.p(10, 9, (232, 150, 130, 150))


def hair(g, R, kind, up=False):
    """Saç; kind: short, side, messy, curly, bald, tail (erkek) | long, bob, braid, bun, tails, wavy (kadın)"""
    d = g.d
    if d == "up":
        if kind == "bald":
            g.h(4, 11, 9, R[2]); g.h(4, 11, 10, R[1]); g.p(3, 8, R[2]); g.p(12, 8, R[1])
            return
        g.ell(8, 6.6, 5.4, 5.2, R)
        for x in (5, 8, 11):
            g.v(x, 5, 9, R[1])
        if kind in ("long", "wavy"):
            g.r(4, 9, 11, 14, R[2]); g.v(4, 9, 14, R[3]); g.v(11, 9, 14, R[1]); g.v(7, 10, 14, R[1])
            if kind == "wavy":
                g.p(3, 12, R[2]); g.p(12, 13, R[1]); g.p(3, 14, R[2]); g.p(12, 11, R[1])
        elif kind == "braid":
            for y in range(11, 17):
                g.h(7, 8, y, R[2 + (y % 2)]); g.p(7 + y % 2, y, R[1])
        elif kind == "bun":
            g.ell(8, 1.4, 2.3, 2.0, R)
        elif kind == "tails":
            for x in (2, 12):
                g.r(x, 9, x + 1, 14, R[2]); g.p(x + 1, 13, R[1]); g.p(x, 14, R[1])
        elif kind == "tail":
            g.r(7, 11, 8, 14, R[1])
        return
    if d == "down":
        if kind == "bald":
            g.p(3, 7, R[2]); g.p(12, 7, R[1]); g.p(3, 8, R[2]); g.p(12, 8, R[1])
            return
        g.ell(8, 5, 5.5, 3.9, R, y1=5)
        g.p(3, 6, R[2]); g.p(12, 6, R[1]); g.p(3, 7, R[1]); g.p(12, 7, R[1])
        if kind == "side":
            g.h(4, 8, 6, R[2]); g.p(4, 7, R[2])
        elif kind == "messy":
            for x, y in ((4, 0), (7, 0), (10, 1), (12, 3), (5, 6), (8, 6), (11, 6)):
                g.p(x, y, R[2])
        elif kind == "curly":
            for x, y in ((3, 2), (5, 0), (8, 0), (11, 1), (13, 3), (2, 4), (13, 6), (2, 6), (5, 6), (7, 6), (10, 6)):
                g.p(x, y, R[2 + (x % 2)])
        elif kind in ("long", "wavy", "bob", "braid", "tails", "bun"):
            g.h(4, 5, 6, R[2]); g.h(10, 11, 6, R[1]); g.p(4, 7, R[2]); g.p(12, 7, R[1])
            end = {"long": 14, "wavy": 13, "bob": 10}.get(kind, 8)
            g.v(3, 6, end, R[2]); g.v(12, 6, end, R[1])
            if kind != "bun" and kind != "braid" and kind != "tails":
                g.v(2, 7, end - 1, R[1]); g.v(13, 7, end - 1, R[0])
            if kind == "wavy":
                g.p(1, 10, R[2]); g.p(14, 9, R[1]); g.p(1, 13, R[2]); g.p(14, 12, R[1])
            if kind == "braid":
                for y in range(9, 16):
                    g.p(11 + y % 2, y, R[2]); g.p(12 - y % 2, y, R[1])
                g.p(12, 16, hexc("d84a5a"))
            if kind == "tails":
                for x in (1, 13):
                    g.r(x, 8, x + 1, 13, R[2]); g.p(x + 1, 12, R[1]); g.p(x, 13, R[1]); g.p(x + (x < 5), 8, hexc("d84a5a"))
            if kind == "bun":
                g.ell(8, 0.6, 2.3, 1.9, R)
        return
    if kind == "bald":
        g.h(3, 5, 8, R[2]); g.h(3, 4, 9, R[1])
        return
    g.ell(7.4, 5.4, 5.3, 4.2, R, y1=6)
    g.r(3, 6, 6, 9, R[2]); g.v(3, 6, 9, R[1]); g.p(7, 7, R[1]); g.h(3, 5, 9, R[1])
    if kind in ("messy", "curly"):
        for x, y in ((4, 1), (7, 0), (10, 1), (2, 4), (12, 4), (2, 7)):
            g.p(x, y, R[2])
    elif kind in ("long", "wavy"):
        g.r(3, 9, 5, 14, R[2]); g.v(3, 9, 14, R[1])
        if kind == "wavy":
            g.p(2, 11, R[1]); g.p(2, 14, R[1]); g.p(6, 12, R[2])
    elif kind == "bob":
        g.r(3, 9, 6, 11, R[2]); g.h(3, 6, 11, R[1])
    elif kind == "braid":
        for y in range(10, 17):
            g.h(3, 4, y, R[2]); g.p(3 + y % 2, y, R[1])
    elif kind == "bun":
        g.ell(3.4, 2.6, 2.3, 2.1, R)
    elif kind == "tails":
        g.r(3, 9, 4, 14, R[2]); g.p(3, 14, R[1])
    elif kind == "tail":
        g.r(2, 8, 3, 12, R[1])


def beard(g, R, kind):
    if g.d == "up" or not kind:
        return
    if g.d == "down":
        if kind == "full":
            g.h(4, 11, 10, R[2]); g.h(5, 10, 11, R[2]); g.h(6, 9, 12, R[1]); g.p(4, 9, R[2]); g.p(11, 9, R[1])
            g.h(7, 8, 10, R[0])
        elif kind == "long":
            g.h(4, 11, 10, R[2]); g.h(5, 10, 11, R[2]); g.h(5, 10, 12, R[2]); g.h(6, 9, 13, R[1]); g.h(7, 8, 14, R[1])
            g.p(4, 9, R[2]); g.p(11, 9, R[1]); g.h(7, 8, 10, R[0])
        elif kind == "mous":
            g.h(6, 9, 9, R[1]); g.p(5, 10, R[1]); g.p(10, 10, R[1])
        else:
            g.h(6, 9, 11, R[1])
    else:
        if kind in ("full", "long"):
            g.r(9, 10, 12, 11, R[2]); g.h(9, 11, 12, R[1])
            if kind == "long":
                g.r(9, 13, 10, 14, R[1])
        elif kind == "mous":
            g.h(11, 12, 9, R[1])
        else:
            g.h(10, 11, 11, R[1])


# ------------------------------------------------------------------ başlıklar
def hat(g, kind, R, T):
    d = g.d
    side = d == "right"
    if kind == "brim":                                       # geniş kenarlı çiftçi şapkası
        g.r(5, 0, 10, 2, R[3]); g.h(5, 10, 0, R[4]); g.v(10, 0, 2, R[2]); g.h(5, 10, 3, T[2])
        g.h(1, 14, 4, R[3]); g.h(2, 13, 5, R[1])
    elif kind == "feather":                                  # avcı şapkası
        g.r(4, 1, 11, 3, R[2]); g.h(5, 10, 0, R[3]); g.h(3, 12, 4, R[1])
        if side:
            g.h(11, 14, 4, R[1])
        g.p(11, 1, T[3]); g.p(12, 0, T[3]); g.p(13, -1, T[4]); g.p(12, 1, T[2])
    elif kind == "hood":
        g.ell(8, 5, 6.2, 5.2, R, y1=4 if d != "up" else 10)
        if d == "down":
            g.v(2, 5, 9, R[2]); g.v(13, 5, 9, R[1]); g.p(3, 5, R[1]); g.p(12, 5, R[1]); g.p(3, 10, R[1]); g.p(12, 10, R[0])
            g.h(4, 11, 4, T[2])
        elif side:
            g.r(2, 5, 5, 10, R[2]); g.v(2, 5, 10, R[1]); g.h(3, 5, 10, R[1]); g.h(6, 11, 4, T[2])
    elif kind == "bucket":                                   # balıkçı şapkası
        g.r(4, 1, 11, 3, R[2]); g.h(5, 10, 0, R[3]); g.v(4, 1, 3, R[3]); g.h(2, 13, 4, R[3]); g.h(1, 14, 5, R[1])
        g.p(10, 2, T[3]); g.p(11, 3, IRON[4])
    elif kind == "band":
        g.h(3, 12, 4, R[2]); g.h(4, 11, 5, R[1])
        if d == "up":
            g.p(8, 6, R[2]); g.p(9, 7, R[2]); g.p(7, 7, R[1])
        elif side:
            g.p(2, 5, R[2]); g.p(1, 6, R[1])
    elif kind == "cap":
        g.r(4, 1, 11, 3, R[2]); g.h(5, 10, 0, R[3]); g.v(4, 1, 3, R[3])
        if d == "down":
            g.h(4, 11, 4, R[1]); g.h(5, 10, 5, R[0])
        elif side:
            g.h(9, 14, 4, R[1])
        else:
            g.h(4, 11, 4, R[2])
        g.p(12, 5, T[3]) if d == "down" else None           # kulakta kalem
    elif kind == "lamp":                                     # madenci bareti
        g.ell(8, 3.4, 5.6, 3.6, R, y1=3); g.h(2, 13, 4, R[1])
        if d == "down":
            g.r(7, 1, 8, 2, hexc("fff6c0")); g.p(7, 0, GOLDC[2]); g.p(8, 0, GOLDC[2])
        elif side:
            g.r(12, 1, 13, 2, hexc("fff6c0"))
    elif kind == "turban":
        g.ell(8, 2.8, 5.8, 3.6, R, y1=4)
        g.h(3, 12, 4, R[1])
        for i in range(4):
            g.p(4 + i * 2, 3 - (i % 2), R[3])
        if d != "up":
            x = 8 if d == "down" else 11
            g.p(x, 1, GOLDC[3]); g.p(x, 2, hexc("e84a5a")); g.p(x, 0, GOLDC[4])
    elif kind == "nurse":                                    # şifacı başlığı
        g.r(4, 1, 11, 3, R[3]); g.h(4, 11, 0, R[4]); g.h(3, 12, 4, R[2])
        if d == "down":
            g.p(7, 1, T[2]); g.p(8, 1, T[2]); g.h(6, 9, 2, T[2]); g.p(7, 3, T[2]); g.p(8, 3, T[2])
        elif d == "up":
            g.r(4, 4, 11, 8, R[2]); g.h(4, 11, 8, R[1])
        else:
            g.r(3, 4, 5, 9, R[2])
    elif kind == "chef":
        g.r(4, 1, 11, 4, R[3]); g.h(4, 11, 4, T[2]); g.ell(8, 0, 5.2, 2.6, R[1:] + [R[4]])
        g.v(6, 1, 3, R[2]); g.v(9, 1, 3, R[2])
    elif kind == "helm":
        g.ell(8, 4, 5.9, 4.4, R, y1=5)
        g.h(3, 12, 5, R[1]); g.p(8, -1, T[2]); g.v(8, 0, 1, T[3]); g.p(7, 0, T[2])
        if d == "down":
            g.p(8, 6, R[1]); g.p(3, 6, R[2]); g.p(12, 6, R[1]); g.p(3, 7, R[1]); g.p(12, 7, R[1])
        elif side:
            g.r(3, 5, 6, 8, R[2]); g.p(3, 8, R[1])
        else:
            g.r(4, 6, 11, 8, R[2]); g.h(4, 11, 8, R[1])
    elif kind == "mush":                                     # mantar şapka
        g.ell(8, 2.6, 7.2, 4.6, R, y1=4)
        g.h(3, 12, 5, T[3])
        for x, y in ((4, 2), (8, 0), (11, 2), (7, 3)):
            g.p(x, y, T[4])
    elif kind == "beret":
        g.ell(7, 2.4, 6.0, 2.9, R, y1=3); g.h(3, 12, 4, R[1]); g.p(7, -1, R[1])
    elif kind == "goggles":
        g.h(3, 12, 4, LEATH[1])
        if d == "down":
            for x in (5, 9):
                g.r(x, 3, x + 1, 4, hexc("9fe4f0")); g.p(x, 3, WHITE)
                g.p(x - 1, 4, GOLDC[2]); g.p(x + 2, 4, GOLDC[2]); g.h(x, x + 1, 5, GOLDC[1])
        elif side:
            g.r(10, 3, 11, 4, hexc("9fe4f0")); g.p(9, 4, GOLDC[2]); g.p(12, 4, GOLDC[2])
    elif kind == "pith":                                     # kâşif miğferi
        g.ell(8, 2.6, 5.4, 3.4, R, y1=3); g.h(4, 11, 3, T[2]); g.h(1, 14, 4, R[3]); g.h(2, 13, 5, R[1])
    elif kind == "kerchief":                                 # duvarcı bandanası
        g.ell(8, 3.2, 5.6, 3.8, R, y1=4); g.h(3, 12, 4, R[1])
        for x, y in ((5, 2), (8, 1), (10, 3), (7, 3)):
            g.p(x, y, T[3])
        if d == "up":
            g.p(7, 5, R[2]); g.p(9, 5, R[2]); g.p(6, 6, R[1]); g.p(10, 6, R[1])
        elif side:
            g.p(2, 5, R[2]); g.p(1, 6, R[2])
    elif kind == "tiara":
        g.h(3, 12, 4, GOLDC[2])
        if d == "down":
            g.p(8, 3, T[3]); g.p(8, 4, T[4]); g.p(5, 4, GOLDC[4]); g.p(11, 4, GOLDC[4])
        elif side:
            g.p(12, 3, T[3])


# ------------------------------------------------------------------ iklim eki
def climate(g, kind, R, T):
    """Biyomun başa ve omza eklediği şey."""
    d = g.d
    if kind == "fur":                                        # kulaklık ve yaka kürkü
        for x in range(4, 12):
            g.p(x, 11, T[3 - (x % 2)])
        if d == "down":
            g.r(2, 6, 3, 8, T[2]); g.r(12, 6, 13, 8, T[2]); g.p(2, 6, T[3]); g.p(12, 6, T[3])
        elif d == "right":
            g.r(5, 6, 7, 8, T[2]); g.p(5, 6, T[3])
    elif kind == "veil":                                     # çöl ensesi
        if d == "down":
            g.v(2, 5, 11, R[2]); g.v(13, 5, 11, R[1]); g.p(3, 11, R[2]); g.p(12, 11, R[1])
        elif d == "up":
            g.r(3, 5, 12, 11, R[2]); g.v(12, 5, 11, R[1]); g.h(3, 12, 11, R[1])
        else:
            g.r(2, 5, 5, 11, R[2]); g.v(2, 5, 11, R[1])
    elif kind == "scarf":
        g.h(4, 11, 11, R[2]); g.h(5, 10, 10, R[3]) if d == "up" else None
        g.r(9, 11, 10, 14, R[2]) if d == "down" else None
        g.p(10, 14, R[1]) if d == "down" else None
    elif kind == "mask":                                     # kül maskesi
        if d == "down":
            g.r(5, 9, 10, 11, R[2]); g.h(5, 10, 11, R[1]); g.p(4, 9, R[1]); g.p(11, 9, R[1])
        elif d == "right":
            g.r(9, 9, 12, 11, R[2]); g.h(5, 8, 9, R[1])
    elif kind == "flower":
        x = {"down": 11, "right": 6, "up": 4}[d]
        y = 5
        for a, b in ((0, -1), (-1, 0), (1, 0), (0, 1)):
            g.p(x + a, y + b, T[3])
        g.p(x, y, GOLDC[3])
    elif kind == "leaves":
        for x, y in (((3, 11), (5, 12), (10, 12), (12, 11), (4, 11), (11, 11))):
            g.p(x, y, T[2 + (x % 2)])
    elif kind == "glow":
        for x, y in ((5, 13), (10, 15), (7, 16)):
            g.p(x, y, T[4])
        if d == "down":
            g.p(4, 10, T[3]); g.p(11, 10, T[3])
    elif kind == "stars":
        for x, y in ((5, 13), (9, 12), (10, 16), (6, 17)):
            g.p(x, y, T[4])
    elif kind == "beads":
        if d == "down":
            for i, x in enumerate((5, 6, 7, 8, 9, 10)):
                g.p(x, 11 + (i in (1, 2, 3, 4)), (T[3], GOLDC[3])[i % 2])
    elif kind == "shell":
        if d == "down":
            for x in range(5, 11):
                g.p(x, 11, T[3 + (x % 2)])
            g.p(8, 12, hexc("fff4ea"))
    elif kind == "waders":                                   # bataklık askısı
        if d != "right":
            g.r(5, 14, 10, 18, R[1]); g.v(5, 11, 14, R[1]); g.v(10, 11, 14, R[1]); g.h(5, 10, 14, R[2])
        else:
            g.r(5, 14, 10, 18, R[1]); g.h(5, 10, 14, R[2])


# ------------------------------------------------------------------ meslek önlüğü ve aletleri
def apron(g, R, bib=True):
    if g.d == "up":
        g.h(4, 11, 14, R[1]); g.p(7, 14, R[3]); g.p(8, 15, R[2])
        return
    if g.d == "right":
        g.r(8, 13, 10, 18, R[2]); g.v(10, 13, 18, R[1])
        return
    if bib:
        g.r(6, 11, 9, 13, R[2]); g.p(6, 11, R[3]); g.p(9, 11, R[3])
    g.r(5, 14, 10, 18, R[2]); g.v(10, 14, 18, R[1]); g.h(5, 10, 18, R[1]); g.h(6, 9, 15, R[3]); g.h(6, 9, 16, R[1])


def tool(g, kind, back):
    """Elde ya da sırtta taşınan meslek aleti. back=True: gövdenin arkasında çizilen kısım."""
    d, s = g.d, g.step
    hx, hy = {"down": (13, 16 - s), "up": (2, 16 - s), "right": (9 + s, 16)}[d]
    lx = {"down": 14, "up": 1, "right": 12}[d]
    front = not back
    B = WOODC
    if kind == "hoe" and front:
        g.v(lx, 7, 20, B[2]); g.h(lx - 1, lx + 2 if lx < 14 else lx + 1, 6, IRON[3]); g.p(lx - 1, 7, IRON[2])
    elif kind == "bow":
        if back and d == "down" or front and d == "up":
            for i, y in enumerate(range(8, 18)):
                g.p(13 + (1 if 1 < i < 8 else 0) if d == "down" else 11 - i // 2 + 0, y, B[2])
        if d == "up" and front:
            g.r(9, 9, 11, 14, LEATH[2]); g.v(11, 9, 14, LEATH[1])
            g.h(9, 11, 9, LEATH[3])
        if d == "right" and back:
            for i, y in enumerate(range(8, 18)):
                g.p(3 - (1 if 1 < i < 8 else 0), y, B[2])
            g.v(4, 8, 17, hexc("d8d0c0"))
    elif kind == "rod" and front:
        for i in range(12):
            g.p(lx + (i > 7) + (i > 10), 17 - i, B[2 + (i > 8)])
        g.v(lx + 2, 7, 11, (230, 236, 244, 170)); g.p(lx + 2, 12, hexc("d8404a"))
    elif kind == "hammer" and front:
        g.v(lx, 12, 18, B[2]); g.r(lx - 1, 10, lx + 1, 11, IRON[2]); g.h(lx - 1, lx + 1, 10, IRON[3])
    elif kind == "saw" and front:
        g.r(lx - 1, 15, lx, 16, B[2])
        for i in range(5):
            g.p(lx, 17 + i - 7, IRON[3]) if False else None
        g.v(lx, 9, 14, IRON[3]); g.v(lx + 1, 9, 14, IRON[2]); g.p(lx + 2, 10, IRON[2]); g.p(lx + 2, 12, IRON[2])
    elif kind == "pick" and front:
        g.v(lx, 9, 19, B[2]); g.h(lx - 2, lx + 2, 8, IRON[2]); g.p(lx - 3, 9, IRON[3]); g.p(lx + 3, 9, IRON[1])
    elif kind == "pack":
        if d == "up" and front:
            g.r(4, 10, 11, 16, LEATH[2]); g.r(4, 10, 11, 11, LEATH[3]); g.v(11, 10, 16, LEATH[1]); g.h(4, 11, 16, LEATH[1])
            g.r(5, 8, 10, 9, hexc("c85a4a")); g.p(7, 13, GOLDC[3]); g.p(8, 13, GOLDC[3])
        elif d == "right" and back:
            g.r(1, 10, 4, 16, LEATH[2]); g.v(1, 10, 16, LEATH[1]); g.r(1, 8, 4, 9, hexc("c85a4a"))
        elif d == "down" and front:
            g.v(5, 11, 14, LEATH[1]); g.v(10, 11, 14, LEATH[1])
        elif d == "down" and back:
            g.r(2, 9, 3, 15, LEATH[1]); g.r(12, 9, 13, 15, LEATH[1])
    elif kind == "satchel" and front:
        if d == "down":
            for i in range(6):
                g.p(5 + i, 11 + i, LEATH[1])
            g.r(10, 15, 12, 18, LEATH[2]); g.h(10, 12, 15, LEATH[3]); g.p(11, 16, hexc("e0404a")); g.p(11, 17, WHITE)
        elif d == "right":
            g.r(6, 15, 9, 18, LEATH[2]); g.h(6, 9, 15, LEATH[3]); g.p(8, 16, hexc("e0404a"))
        else:
            for i in range(6):
                g.p(10 - i, 11 + i, LEATH[1])
    elif kind == "ladle" and front:
        g.v(lx, 10, 16, IRON[2]); g.r(lx - 1, 8, lx + 1, 9, IRON[3]); g.p(lx, 8, hexc("c8642a"))
    elif kind == "yarn" and front:
        g.ell(lx, 16.5, 2.2, 2.2, mk("d8506a")); g.p(lx - 1, 16, hexc("ffb0bc")); g.p(lx + 1, 14, IRON[4]); g.p(lx + 2, 13, IRON[4])
    elif kind == "spear" and front:
        g.v(lx, 3, 21, B[2]); g.v(lx, 0, 2, IRON[3]); g.p(lx - 1, 2, IRON[2]); g.p(lx + 1, 2, IRON[2]); g.p(lx, -1, IRON[4])
        g.p(lx - 1, 4, hexc("d84a4a")); g.p(lx + 1, 4, hexc("d84a4a"))
    elif kind == "lantern" and front:
        g.p(lx, 15, IRON[1]); g.r(lx - 1, 16, lx + 1, 19, hexc("ffc24a")); g.p(lx, 17, hexc("fff4c0")); g.h(lx - 1, lx + 1, 15, IRON[1])
        g.h(lx - 1, lx + 1, 20, IRON[1])
    elif kind == "gstaff" and front:
        g.v(lx, 7, 21, B[2]); g.ell(lx + .5, 5, 2.4, 2.2, mk("48c8e8")); g.p(lx, 4, WHITE)
    elif kind == "tape" and front:
        if d == "down":
            g.v(5, 11, 16, hexc("f4d860")); g.v(10, 11, 15, hexc("f4d860"))
            for y in (12, 14, 16):
                g.p(5, y, hexc("8a5a20"))
            g.p(10, 13, hexc("8a5a20"))
        elif d == "right":
            g.v(9, 11, 15, hexc("f4d860"))
        else:
            g.h(5, 10, 11, hexc("f4d860"))
    elif kind == "hide" and front:
        c = mk("b07a48")
        g.r(lx - 1, 14, lx + 1, 19, c[2]); g.p(lx - 1, 14, c[3]); g.p(lx + 1, 19, c[1]); g.p(lx, 20, c[1]); g.p(lx - 1, 13, c[2])
        g.p(lx + 1, 13, c[1])
    elif kind == "flask" and front:
        g.p(lx, 13, hexc("e8f4f4")); g.p(lx, 14, hexc("bfe4e4")); g.r(lx - 1, 15, lx + 1, 17, hexc("4ae07a")); g.p(lx - 1, 15, WHITE)
        g.p(lx, 18, hexc("2aa050"))
    elif kind == "book" and front:
        if d != "up":
            x = lx - 2 if d == "down" else 9
            g.r(x, 14, x + 3, 17, hexc("8a2a3a")); g.v(x + 3, 14, 17, hexc("f4ecd8")); g.p(x + 1, 15, GOLDC[3])
        else:
            g.r(1, 14, 3, 17, hexc("8a2a3a"))
    elif kind == "brush" and front:
        g.v(lx, 14, 18, B[2]); g.r(lx - 1, 12, lx + 1, 13, hexc("e8d8a8")); g.h(lx - 1, lx + 1, 11, hexc("fff4d0"))
    elif kind == "gem" and front:
        g.p(lx, 13, hexc("c8f4ff")); g.h(lx - 1, lx + 1, 14, hexc("5ad0f0")); g.h(lx - 1, lx + 1, 15, hexc("38a8d8")); g.p(lx, 16, hexc("2a7ab0"))
    elif kind == "trowel" and front:
        g.v(lx, 15, 17, B[2]); g.r(lx - 1, 12, lx + 1, 13, IRON[3]); g.p(lx, 11, IRON[4]); g.p(lx, 14, IRON[2])


def glasses(g):
    if g.d == "down":
        for x in (5, 9):
            g.h(x, x + 2, 6, GOLDC[1]); g.p(x, 8, GOLDC[1]); g.p(x + 2, 8, GOLDC[1]); g.h(x, x + 2, 9, GOLDC[1])
        g.p(8, 7, GOLDC[1])
    elif g.d == "right":
        g.h(9, 11, 6, GOLDC[1]); g.h(9, 11, 9, GOLDC[1]); g.h(5, 8, 7, GOLDC[1])


def plate(g, R):
    """Bekçinin göğüslüğü."""
    x0, x1 = (5, 10) if g.d == "right" else (4, 11)
    g.r(x0, 11, x1, 15, R[2]); g.v(x0, 11, 14, R[3]); g.v(x1, 11, 15, R[1]); g.h(x0, x1, 15, R[1]); g.h(x0 + 1, x1 - 1, 11, R[4])
    if g.d == "down":
        g.v(7, 12, 14, R[3])


# ------------------------------------------------------------------ biyomlar ve meslekler
# (üst giysi biçimi, ana renk, ikinci, süs, çizme, bacak, iklim eki, eldiven, ten seçenekleri, saç seçenekleri)
B24 = {
    "green_forest": ("tunic", "4f8a3a", "6b4a2c", "c8d86a", "5a3a22", "pants", None, None, ("light", "tan"), ("brown", "red")),
    "meadow": ("vest", "d8b44a", "4a7ab0", "fff0c0", "7a5232", "pants", None, None, ("light", "tan"), ("blond", "brown")),
    "dense_forest": ("cloak", "2f5a3c", "5a4630", "8aa84a", "3e2c1c", "pants", "leaves", None, ("tan", "olive"), ("dark", "brown")),
    "autumn_forest": ("tunic", "b8602a", "5a3a2a", "f0b84a", "4e2e1c", "pants", "scarf", None, ("light", "tan"), ("red", "brown")),
    "desert": ("robe", "e6d3a4", "b8502e", "c8842e", "8a5a30", "bare", "veil", None, ("brown", "olive"), ("black", "dark")),
    "snowy_forest": ("fur", "3e6a8c", "4a4a5e", "f0ece2", "5a4434", "boots", "fur", "8a3a3a", ("light", "light"), ("blond", "brown")),
    "snowy_mountains": ("fur", "8a3440", "3e4458", "f4f2ec", "4a3a34", "boots", "fur", "3a4a6a", ("light", "tan"), ("dark", "blond")),
    "swamp": ("tunic", "7a8248", "4a4a30", "c8b25a", "3a3a2a", "boots", "waders", None, ("olive", "tan"), ("dark", "brown")),
    "rocky_mountains": ("coat", "7a7470", "4a4038", "c89a5a", "3e342c", "boots", None, "6a4a30", ("tan", "light"), ("dark", "brown")),
    "tropical_forest": ("leaf", "3f9a4a", "c84a6a", "ffd24a", "8a5a34", "bare", "flower", None, ("brown", "dark"), ("black", "dark")),
    "savanna": ("wrap", "d0762c", "8a2e2a", "f4d060", "8a5430", "bare", "beads", None, ("dark", "brown"), ("black", "black")),
    "tundra": ("fur", "8c7a62", "5a5048", "fbfaf4", "4e4038", "boots", "fur", "5a4a3a", ("tan", "light"), ("black", "dark")),
    "volcanic": ("coat", "4a3a3c", "2e2628", "f0702a", "2a2224", "boots", "mask", "6a3a24", ("ash", "brown"), ("black", "red")),
    "mushroom_forest": ("cloak", "8a5a8e", "d8c8a8", "f0a8b8", "5a4040", "pants", "glow", None, ("light", "olive"), ("pink", "brown")),
    "ancient_forest": ("robe", "3e5e3a", "8a6a3a", "b8c878", "4a3622", "pants", "leaves", None, ("olive", "tan"), ("grey", "dark")),
    "luminous_forest": ("robe", "2c4a8a", "1c2c58", "6ae0f0", "1e2440", "pants", "glow", None, ("light", "olive"), ("teal", "black")),
    "ashlands": ("cloak", "5c5250", "8a4632", "c8b8a8", "2e2826", "boots", "mask", "4a3e3a", ("ash", "ash"), ("grey", "black")),
    "blossom_valley": ("kimono", "ec9ab8", "b0486e", "fff0f4", "8a5a5a", "pants", "flower", None, ("light", "light"), ("black", "pink")),
    "red_canyon": ("poncho", "b8482e", "e0b060", "4aa0a0", "6a3a24", "pants", None, None, ("brown", "tan"), ("black", "dark")),
    "coral_shores": ("stripe", "f0f4f6", "2e5a8a", "e0685a", "a87a4a", "bare", "shell", None, ("tan", "brown"), ("blond", "dark")),
    "deep_mire": ("coat", "4a5a4a", "35402e", "a8c05a", "2a3024", "boots", "waders", "4a4a38", ("olive", "ash"), ("grey", "black")),
    "forgotten_ruins": ("cloak", "b0a080", "6a5a48", "4aa08a", "5a4a38", "pants", None, None, ("tan", "olive"), ("brown", "grey")),
    "waterfall_valley": ("wrap", "3aa0b4", "e8f4f4", "bfeaf0", "4a5a5a", "bare", None, None, ("tan", "light"), ("dark", "teal")),
    "starfall_fields": ("robe", "3a2e6a", "7a5ab0", "ffe88a", "2a2444", "pants", "stars", None, ("light", "olive"), ("white", "black")),
}
STRAW, FELT = "d8b860", None
# meslek: (başlık, başlık rengi (None: biyom kumaşı), başlık süsü, önlük, alet, ek)
P20 = {
    "farmer": ("brim", "dcbc62", "c8423a", None, "hoe", None),
    "hunter": ("feather", None, "e84a4a", None, "bow", None),
    "fisher": ("bucket", "f0c030", "e84a4a", None, "rod", None),
    "smith": ("band", "c8323e", "c8323e", "5a3820", "hammer", None),
    "carpenter": ("cap", "c8502e", "ffd84a", "b08050", "saw", None),
    "miner": ("lamp", "e8b020", "ffffff", None, "pick", None),
    "merchant": ("turban", "7c4cb8", "f0cc52", None, "pack", "sash"),
    "healer": ("nurse", "f4f4ee", "e0404a", "f0f0ea", "satchel", None),
    "cook": ("chef", "f6f6f0", "d8d2c4", "f4f2ea", "ladle", None),
    "crafter": (None, None, None, "4a90a0", "yarn", None),
    "guard": ("helm", "9aa2b4", "d8404a", None, "spear", "plate"),
    "ash_guide": ("hood", "4a4240", "f0702a", None, "lantern", None),
    "glow_sage": ("mush", "38b0e0", "f4fcff", None, "gstaff", None),
    "tailor": ("beret", "c83a8a", "ffffff", None, "tape", None),
    "tanner": (None, None, None, "6e4424", "hide", None),
    "alchemist": ("goggles", None, None, None, "flask", None),
    "librarian": (None, None, None, None, "book", "glasses"),
    "archaeologist": ("pith", "d8c490", "8a5a30", None, "brush", None),
    "jeweler": ("tiara", None, "5ad0f0", None, "gem", None),
    "mason": ("kerchief", "5a7aa0", "f0f0f0", "8a8a86", "trowel", None),
}
BIOMES24, PROFS20 = tuple(B24), tuple(P20)
HM = ("short", "side", "messy", "curly", "tail")
HF = ("long", "bob", "braid", "bun", "tails", "wavy")
BD = (None, "full", "mous", None, "short")


def villager(biome, prof, fem, old, d, f):
    """Bir köylünün bir karesi (Fig)."""
    st, c1, c2, tr, boot, lg, clim, glove, skins, hairs = B24[biome]
    hk, hc, ht, ap, tl, ex = P20[prof]
    bi, pi = BIOMES24.index(biome), PROFS20.index(prof)
    i = bi * 7 + pi * 3 + fem * 5
    R, S2, T = mk(c1), mk(c2), mk(tr)
    skin = SKINS[skins[(i // 2) % 2]]
    hr = HAIRS["grey" if old and i % 3 else "white" if old else hairs[(i // 3) % 2]]
    hs = (HF if fem else HM)[i % (6 if fem else 5)]
    if old:
        hs = ("bun", "bob", "long")[i % 3] if fem else ("bald", "side", "short")[i % 3]
    if hs == "bun" and hk not in (None, "band", "goggles", "tiara"):
        hs = "bob"                                          # topuz şapkanın üstünden taşmasın
    bd = None if fem else ("long", "full", "mous")[i % 3] if old else BD[(i // 2) % 5]
    g = Fig(d, f)
    g.c.shadow(8 + OX, 22 + OY, 6, 1.8, 80)
    tool(g, tl, True)
    legs(g, S2, mk(boot), skin, lg)
    torso(g, R, T, st, fem, S2)
    if clim in ("waders", "leaves", "glow", "stars"):
        climate(g, clim, S2 if clim == "waders" else R, T)
    if ap:
        apron(g, mk(ap))
    if ex == "plate":
        plate(g, IRON)
    if ex == "sash" and d != "up":
        for k in range(7):
            g.p(4 + k if d == "down" else 5 + min(k, 5), 11 + k, GOLDC[3])
    arms(g, R if st != "stripe" else T, skin, st, mk(glove) if glove else None)
    head(g, skin, fem, old)
    beard(g, hr, bd if clim != "mask" else None)
    if clim in ("fur", "veil", "mask", "scarf", "beads", "shell"):
        climate(g, clim, {"veil": R, "mask": S2, "scarf": T}.get(clim, R), T if clim != "beads" else S2)
    hair(g, hr, hs)
    if clim == "fur" and d != "up":
        climate(g, "fur", R, T)
    if hk:
        cloth = {"tropical_forest": "8ab04a", "savanna": "b87a3a"}.get(biome, c1)
        hat(g, hk, mk(hc or cloth), mk(ht or tr))
        if clim == "fur" and hk not in ("band", "goggles", "tiara", "brim", "pith"):
            for x in range(3, 13):                           # kürk kenar
                g.p(x, 4, T[3 - (x % 2)])
    if clim == "flower" and hk in (None, "band", "tiara", "goggles") and (fem or biome == "tropical_forest"):
        climate(g, "flower", R, mk("ffffff") if biome == "blossom_valley" else mk("f0486a"))
    if ex == "glasses":
        glasses(g)
    tool(g, tl, False)
    g.c.outline(0.5)
    return g


def sheet(biomes, profs, scale=3, d="down", f=0, cols=None):
    from PIL import Image
    im = Image.new("RGB", (len(profs) * W * scale, len(biomes) * 2 * H * scale), (96, 132, 84))
    for y, b in enumerate(biomes):
        for x, p in enumerate(profs):
            for k in (0, 1):
                a = villager(b, p, k, (x + y) % 5 == 4, d, f).c.img.resize((W * scale, H * scale), 0)
                im.paste(a, (x * W * scale, (y * 2 + k) * H * scale), a)
    return im


DIRS = ("down", "up", "right")
COLS = 40


def atlas(biome):
    """Bir biyomun bütün köylüleri: 40 sütun (20 meslek x erkek/kadın), 18 satır (genç/yaşlı x 3 yön x 3 kare)."""
    from PIL import Image
    im = Image.new("RGBA", (COLS * W, 18 * H))
    for pi, p in enumerate(PROFS20):
        for fem in (0, 1):
            for old in (0, 1):
                for di, d in enumerate(DIRS):
                    for f in range(3):
                        im.paste(villager(biome, p, fem, bool(old), d, f).c.img,
                                 ((pi * 2 + fem) * W, (old * 9 + di * 3 + f) * H))
    return im


def main():
    import json
    out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "npc43")
    os.makedirs(out, exist_ok=True)
    for b in BIOMES24:
        atlas(b).quantize(255, method=2, dither=0).save(os.path.join(out, b + ".png"), optimize=True)
    with open(os.path.join(out, "index.json"), "w") as f:
        json.dump({"w": W, "h": H, "cols": COLS, "rows": 18, "profs": PROFS20, "dirs": DIRS}, f)


if __name__ == "__main__":
    main()
