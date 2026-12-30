"""1.0.0.4.3 Koloni ve Krallık yapıları (s43_*.png, 48×52 dokular) ile yeni meslek görünüşleri. Köy evleri gibi tek
çizim: assets/sprites; bütün paketler bunu kullanır. python tools/make_v1043_colony.py [önizleme.png]"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import make_v040 as M  # noqa: E402
from pixelart import ramp, hexc, PANTS, GOLD, CLOTH, BERRY  # noqa: E402
from PIL import Image  # noqa: E402

SPR = os.path.join(ROOT, "assets", "sprites")
C = M.Canvas
MARBLE = ramp("6a6a78", "8e8e9c", "b4b4c0", "d2d2da", "eaeaf0", "ffffff")
SAND = ramp("5a4020", "80602e", "a88446", "c8a462", "e2c488", "f4e0b0")
TEAL = ramp("0c3238", "14505a", "20747e", "34989e", "5cbcbc", "98dcd6")
PURP = ramp("24104a", "3a1c70", "5a3096", "7a4cba", "9c74d6", "c4a6ee")
IRON = ramp("22262e", "3a404c", "565e6e", "788294", "a0aabc", "ccd4e0")
RED = ramp("4a0e12", "74181c", "a02828", "c84038", "e46a56", "f6a088")
CREAM = ramp("7a6a4e", "a08e6a", "c4b28a", "dccca6", "eee2c4", "fbf5e2")
GRN = ramp("12301c", "1c4a2a", "2a6a3c", "3e8a50", "60ac6c", "92cc94")


def door(c, x0, x1, y0, y1, arch=True, R=M.DARKWOOD):
    c.rect(x0, y0, x1, y1, R[0])
    c.rect(x0 + 1, y0 + 1, x1 - 1, y1, R[3])
    m = (x0 + x1) // 2
    c.vline(m, y0 + 1, y1, R[1])
    if arch:
        c.put(x0, y0, R[1]); c.put(x1, y0, R[1])
    c.put(m - 1, (y0 + y1) // 2 + 1, GOLD[3]); c.put(m + 1, (y0 + y1) // 2 + 1, GOLD[3])


def flag(c, x, y0, y1, col, w=7, right=True):
    c.vline(x, y0, y1, M.DARKWOOD[2]); c.put(x, y0 - 1, GOLD[4])
    for i in range(w):
        for j in range(4 - (1 if i > w - 3 else 0)):
            c.put(x + (1 + i if right else -1 - i), y0 + j + (i // 3) % 2, col[3 if j < 2 else 2])


def field():
    """Tarla: sürülmüş toprak, altı sıra buğday, köşe çiti ve su kovası."""
    c = C(48, 36, 401)
    soil = ramp("2a1a10", "3e2818", "553822", "6e4a2e", "86603c")
    c.rect(1, 4, 46, 34, soil[1])
    for y in range(6, 34, 5):
        c.hline(2, 45, y, soil[3]); c.hline(2, 45, y + 1, soil[2]); c.hline(2, 45, y + 3, soil[0])
    leaf, gold = ramp("1a4a18", "2c6e24", "46963a", "74bc50"), ramp("8a5a10", "b88420", "e0b03a", "f8dc70")
    for r, y in enumerate(range(8, 34, 5)):
        for x in range(4 + (r % 2), 45, 4):
            h = 5 + (x * 7 + r * 3) % 2
            c.vline(x, y - h, y, leaf[2]); c.put(x - 1, y - 2, leaf[3]); c.put(x + 1, y - 3, leaf[1])
            c.rect(x, y - h - 1, x, y - h + 1, gold[3]); c.put(x + 1, y - h, gold[2]); c.put(x - 1, y - h + 1, gold[1])
    for x in (0, 47):
        for y in (3, 13, 23, 33):
            c.vline(x, y - 3, y + 1, M.PLANK[3]); c.put(x, y - 3, M.PLANK[5])
    c.rect(39, 28, 44, 33, M.PLANK[2]); c.hline(39, 44, 28, M.PLANK[4]); c.hline(40, 43, 29, hexc("5a95cc")); c.hline(39, 44, 31, IRON[3])
    c.outline(0.6)
    return c


def research():
    """Araştırma Merkezi: açık taş gövde, mavi kubbe, pirinç teleskop, yuvarlak pencere."""
    c = C(48, 56, 402)
    c.shadow(24, 53, 22, 3, 80)
    M.walls(c, 5, 30, 42, 52, CREAM, "brick")
    c.rect(3, 27, 44, 30, MARBLE[3]); c.hline(3, 44, 27, MARBLE[5]); c.hline(3, 44, 30, MARBLE[1])
    c.blob(24, 26, 16, 14, TEAL, light=0.6, noise=0.01, flat_bottom=27)
    c.rect(22, 11, 26, 26, TEAL[0]); c.vline(23, 12, 26, hexc("1a2440")); c.vline(24, 12, 26, hexc("28386a")); c.vline(25, 12, 26, hexc("1a2440"))
    for i in range(12):                                              # teleskop
        c.rect(23 + i, 16 - i, 25 + i, 18 - i, GOLD[2] if i % 4 else GOLD[4])
    c.rect(34, 4, 37, 8, GOLD[1]); c.rect(35, 4, 37, 6, hexc("bfe8ff"))
    door(c, 20, 27, 39, 52)
    for x in (11, 36):
        c.blob(x, 39, 4, 4, IRON, light=0.6, noise=0); c.blob(x, 39, 2.8, 2.8, ramp("d89020", "ffd46a", "fff4c0"), light=0.8, noise=0)
        c.vline(x, 36, 42, IRON[1]); c.hline(x - 3, x + 3, 39, IRON[1])
    c.rect(8, 46, 14, 50, M.DARKWOOD[2])                              # kitap sandığı
    for x, q in ((9, BERRY[3]), (11, TEAL[4]), (13, GOLD[3])):
        c.vline(x, 44, 48, q)
    c.outline(0.5)
    return c


def guild():
    """Lonca Binası: iki kat, ahşap çapraz kirişler, kırmızı çatı, çekiç-başak amblemli tabela."""
    c = C(48, 58, 403)
    c.shadow(24, 55, 22, 3, 80)
    M.walls(c, 5, 38, 42, 54, M.BRICK, "brick")
    M.walls(c, 4, 22, 43, 38, CREAM, "adobe")
    for x in (4, 14, 24, 33, 43):
        c.vline(x, 22, 38, M.DARKWOOD[2])
    c.hline(4, 43, 22, M.DARKWOOD[2]); c.hline(3, 44, 38, M.DARKWOOD[1]); c.hline(3, 44, 39, M.DARKWOOD[3])
    c.line(5, 37, 13, 24, M.DARKWOOD[2]); c.line(42, 37, 34, 24, M.DARKWOOD[2])
    M.roof(c, 1, 46, 3, 22, RED)
    M.window(c, 17, 27); M.window(c, 26, 27)
    door(c, 19, 28, 42, 54)
    M.window(c, 9, 43); M.window(c, 34, 43)
    c.rect(20, 8, 27, 17, M.DARKWOOD[1]); c.rect(21, 9, 26, 16, GOLD[2])           # amblem
    c.vline(23, 10, 15, M.DARKWOOD[1]); c.rect(22, 10, 25, 11, IRON[3]); c.put(25, 14, GRN[2]); c.put(25, 13, GRN[4])
    flag(c, 8, 1, 12, RED); flag(c, 39, 1, 12, RED, right=False)
    c.outline(0.5)
    return c


def workshop():
    """Büyük Üretim Atölyesi: testere dişi çatı, iki baca, dişli tabela, kütük ve külçe yığını."""
    c = C(48, 54, 404)
    c.shadow(24, 51, 22, 3, 80)
    for x in (8, 15):                                                 # bacalar
        c.rect(x, 3, x + 4, 22, M.BRICK[2]); c.vline(x, 3, 22, M.BRICK[1]); c.hline(x - 1, x + 5, 3, M.BRICK[4])
    for x, y, r in ((11, 0, 2), (18, 1, 2)):
        c.blob(x, y + 1, r + 0.6, r, ramp("9a9aa2", "c0c0c8", "e4e4ea"), light=0.7, noise=0.02)
    M.walls(c, 4, 26, 43, 50, M.DARKWOOD, "plank")
    for i in range(3):                                                # testere dişi çatı
        x0 = 3 + i * 14
        for k in range(14):
            h = int(12 * (1 - k / 14.0))
            c.vline(x0 + k, 26 - h, 27, IRON[3 if k % 4 else 2])
        c.vline(x0, 14, 27, hexc("bfe8ff")); c.vline(x0 + 1, 15, 27, hexc("8cc4e8"))
        c.vline(x0, 14, 15, IRON[5])
    c.hline(3, 44, 28, IRON[1])
    c.rect(15, 33, 32, 50, M.DARKWOOD[0]); c.rect(17, 35, 30, 50, hexc("3a2014"))
    c.blob(24, 47, 6, 3.4, ramp("b83a10", "f07a12", "ffc040", "fff0a0"), light=0.8, noise=0.05)      # ocak
    c.rect(20, 43, 28, 44, IRON[3]); c.rect(22, 45, 26, 46, IRON[2])
    c.blob(9, 37, 4.6, 4.6, IRON, light=0.7, noise=0); c.blob(9, 37, 1.8, 1.8, ramp("1a1410", "241c16"), light=0.5, noise=0)
    for dx, dy in ((-5, 0), (5, 0), (0, -5), (0, 5), (-4, -4), (4, 4), (-4, 4), (4, -4)):
        c.put(9 + dx, 37 + dy, IRON[4])
    for y in (47, 44):
        for x in (36, 39, 42)[: 3 if y == 47 else 2]:
            c.blob(x + (0 if y == 47 else 1), y, 1.9, 1.9, M.PLANK, light=0.6, noise=0)
    c.outline(0.5)
    return c


def monument():
    """Anıt: basamaklı kaide, beyaz sütun, altın başak tacı ve yazıt."""
    c = C(32, 54, 405)
    c.shadow(16, 51, 15, 2.5, 80)
    c.box(2, 43, 29, 51, MARBLE, top=0.75, front=0.4, top_h=3)
    c.box(6, 37, 25, 44, MARBLE, top=0.8, front=0.45, top_h=2)
    for y in range(12, 37):
        w = 4 if y > 16 else 3
        for x in range(16 - w, 16 + w):
            c.put(x, y, MARBLE[1 + (x - (16 - w)) % 3 + (1 if x < 16 else 0)])
    c.rect(10, 10, 21, 12, MARBLE[4]); c.hline(10, 21, 12, MARBLE[1])
    c.blob(16, 5, 4.4, 4.4, GOLD, light=0.75, noise=0)
    for y in range(1, 10):                                            # defne tacı
        w = 7 if 2 < y < 8 else 6
        for sx in (-1, 1):
            c.put(16 + sx * w, y, GRN[3]); c.put(16 + sx * (w + 1), y, GRN[4 if y % 2 else 1])
    c.hline(11, 21, 10, GRN[1])
    c.put(16, 0, GOLD[4])
    c.rect(11, 39, 20, 42, GOLD[1]); c.hline(12, 19, 40, GOLD[4]); c.hline(12, 17, 41, GOLD[3])
    for x in (4, 27):
        c.blob(x, 44, 2.4, 2, GRN, light=0.6); c.put(x, 42, BERRY[3])
    c.outline(0.5)
    return c


BUILD = {"s43_field": field, "s43_research": research, "s43_guild": guild, "s43_workshop": workshop, "s43_monument": monument}
LOOKS = {
    "settler": {"shirt": ramp("4a3a24", "6e5836", "92784c", "b49866", "d0b888"), "pants": PANTS, "hat": None, "scarf": GRN},
    "woodcutter": {"shirt": ramp("4a1010", "781c18", "a63026", "c84c3a", "e4785e"), "pants": PANTS, "hat": "band",
                   "apron": ramp("3a2412", "5a3a1e", "7a5430", "9a7044")},
    "builder": {"shirt": ramp("1c3454", "2a4e7c", "3c6ca4", "5a8cc4", "88b0dc"), "pants": PANTS, "hat": "helmet",
                "apron": ramp("6a4a1a", "8e6828", "b48a3a", "d2aa58")},
}


def npc(prof, look):
    out = {}
    for d in ("down", "up", "right"):
        for f in range(3):
            c = C(16, 24, 1)
            M.person(d, f, look)(c)
            out["npc_%s_%s_%d" % (prof, d, f)] = c.img
            if d == "right":
                out["npc_%s_left_%d" % (prof, f)] = c.img.transpose(Image.FLIP_LEFT_RIGHT)
    return out


def main():
    ims = {}
    for k, fn in BUILD.items():
        im = fn().img
        im.save(os.path.join(SPR, k + ".png"))
        ims[k] = im
    for k, look in LOOKS.items():
        for n, im in npc(k, look).items():
            im.save(os.path.join(SPR, n + ".png"))
            if n.endswith("_down_0") or n.endswith("_right_0"):
                ims[n] = im
    if len(sys.argv) > 1:
        S = 5
        W = Image.new("RGBA", (6 * 60 * S, (len(ims) // 6 + 1) * 62 * S), (96, 140, 78, 255))
        for i, im in enumerate(ims.values()):
            q = im.resize((im.width * S, im.height * S), 0)
            W.alpha_composite(q, ((i % 6) * 60 * S + 10, (i // 6) * 62 * S + 5))
        W.convert("RGB").save(sys.argv[1])


if __name__ == "__main__":
    main()
