"""1.0.0.4.3 yeni taşların büyük kayaları (36 çizim): küçük kayanın büyütülmüşü değil; her taş yapısına uygun kendi biçiminde
(sütun, tabaka, kubbe, sarp blok, yumru) ve kendi damarı, beneği, fosili ya da kristaliyle.
python tools/make_v1043_bigrocks.py [önizleme.png]"""
import math
import os
import random
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]
SPR = os.path.join(ROOT, "assets", "sprites")
YT = os.path.join(ROOT, "assets", "packs", "yenitarz")
O = (38, 26, 38, 255)
W, H = 34, 28

# biçim: kubbe (yuvarlak kütleler), sarp (yüzeyli bloklar), tabaka (üst üste levhalar), sutun, yumru
DOME = {
    "granite": ((12, 27, 11, 19), (23, 27, 10, 14), (6, 27, 5, 8)), "diorite": ((20, 27, 12, 20), (8, 27, 7, 13)),
    "andesite": ((17, 27, 15, 17), (9, 14, 6, 6), (25, 27, 7, 11)), "gabbro": ((16, 27, 13, 21), (27, 27, 6, 9)),
    "peridotite": ((11, 27, 10, 16), (22, 27, 11, 20)), "syenite": ((17, 27, 12, 22), (6, 27, 5, 10), (28, 27, 5, 7)),
    "larvikite": ((14, 27, 13, 17), (25, 27, 8, 21)), "eclogite": ((10, 27, 9, 20), (22, 27, 11, 15)),
    "soapstone": ((17, 27, 15, 14), (14, 17, 9, 9)), "chalk": ((13, 27, 12, 22), (25, 27, 8, 16)),
    "tuff": ((9, 27, 7, 22), (20, 27, 7, 17), (28, 27, 5, 10)),
}
LUMP = {
    "pumice": ((12, 27, 11, 15), (22, 27, 10, 20), (15, 14, 7, 8)), "scoria": ((10, 27, 9, 18), (21, 27, 11, 13), (17, 17, 7, 9)),
    "conglomerate": ((17, 27, 15, 18), (22, 14, 8, 7)), "breccia": ((15, 27, 14, 20), (27, 27, 6, 12)),
    "flint": ((9, 27, 8, 13), (20, 27, 8, 21), (28, 27, 5, 11)),
}
# sarp: yüzey çokgenleri (noktalar, ışık)
CRAG = {
    "marble": (((3, 27), (6, 12), (13, 5), (16, 14), (14, 27), 1.06), ((13, 5), (21, 3), (25, 11), (16, 14), 1.2),
               ((14, 27), (16, 14), (25, 11), (31, 19), (31, 27), .8)),
    "black_marble": (((2, 27), (4, 16), (12, 11), (17, 18), (15, 27), 1.1), ((4, 16), (9, 7), (18, 3), (23, 9), (12, 11), 1.35),
                     ((15, 27), (17, 18), (12, 11), (23, 9), (28, 14), (31, 27), .8)),
    "green_marble": (((4, 27), (5, 10), (15, 8), (16, 27), 1.05), ((5, 10), (12, 2), (22, 4), (15, 8), 1.25),
                     ((16, 27), (15, 8), (22, 4), (27, 13), (30, 27), .8)),
    "red_marble": (((2, 27), (7, 14), (19, 16), (18, 27), 1.05), ((7, 14), (14, 6), (26, 7), (19, 16), 1.22),
                   ((18, 27), (19, 16), (26, 7), (32, 18), (31, 27), .78)),
    "quartzite": (((2, 27), (5, 15), (10, 9), (13, 27), 1.02), ((10, 9), (16, 2), (20, 12), (19, 27), (13, 27), 1.2),
                  ((16, 2), (23, 8), (25, 27), (19, 27), (20, 12), .92), ((23, 14), (28, 12), (32, 27), (25, 27), .74)),
    "dolomite": (((3, 27), (3, 13), (15, 17), (15, 27), 1.0), ((3, 13), (17, 6), (30, 11), (15, 17), 1.22),
                 ((15, 27), (15, 17), (30, 11), (31, 27), .78)),
    "serpentine": (((2, 27), (8, 9), (15, 6), (18, 27), 1.08), ((15, 6), (22, 3), (25, 14), (18, 27), .96),
                   ((25, 14), (22, 9), (29, 11), (32, 27), (18, 27), .76)),
}
OBS = (((3, 27), (8, 12), (13, 27)), ((9, 27), (16, 1), (23, 27)), ((19, 27), (26, 9), (32, 27)))
# tabaka: (sol, sağ, üst, alt) levhalar, alttan üste
SLAB = {
    "sandstone": ((1, 32, 21, 27), (3, 30, 15, 21), (5, 24, 9, 15), (7, 27, 4, 9)),
    "red_sandstone": ((2, 32, 20, 27), (5, 28, 13, 20), (9, 25, 8, 13), (6, 28, 3, 8)),
    "limestone": ((1, 32, 19, 27), (3, 29, 11, 19), (6, 25, 5, 11)),
    "travertine": ((1, 32, 22, 27), (4, 32, 16, 22), (3, 26, 10, 16), (8, 24, 4, 10)),
    "shale": ((1, 32, 23, 27), (3, 31, 19, 23), (2, 28, 15, 19), (6, 29, 11, 15), (5, 24, 7, 11), (9, 22, 3, 7)),
    "slate": ((2, 32, 22, 27), (1, 27, 17, 22), (6, 31, 12, 17), (4, 23, 7, 12), (10, 25, 3, 7)),
}
# eğik tabakalı kütle: kubbe biçimi, dokusu taşın kendi bandı
FOLD = {"rhyolite": ((13, 27, 12, 20), (25, 27, 7, 13)), "gneiss": ((18, 27, 14, 19), (6, 27, 5, 11)),
        "migmatite": ((15, 27, 14, 21), (27, 27, 6, 14)), "schist": ((11, 27, 10, 21), (23, 27, 10, 13))}
COLS = {"basalt": ((1, 6, 15), (6, 11, 8), (11, 17, 2), (17, 22, 6), (22, 27, 12), (27, 32, 18)),
        "gypsum": ((3, 7, 14), (7, 12, 6), (12, 16, 10), (16, 22, 1), (22, 26, 8), (26, 30, 17))}


def tile(m, seed):
    """Taşın 16x16 dokusunun başka tohumlu bir kopyası: kütleler aynı deseni yinelemez."""
    import make_v1043_blocks as MB
    from game.v1043.blocks_data import MAT, STONES31
    if m in STONES31:
        import stone31
        t = MB.T(sum(ord(c) * (i + 3) for i, c in enumerate(m)) + seed * 101)
        stone31.draw(t, m, MB.voronoi)
        return t.img(MAT[m][4])
    pal = {"sandstone": ((150, 102, 58), (190, 142, 86), (222, 180, 120), (246, 220, 168)),
           "obsidian": ((26, 20, 40), (48, 38, 72), (82, 64, 120), (146, 124, 196))}.get(m) or MAT[m][4]
    t = MB.T(seed * 37 + len(m))
    t.fill(lambda x, y: 1.7)
    r = t.r
    sp = {"granite": ((90, 48, 46), (236, 200, 186)), "diorite": ((54, 56, 62), (250, 250, 250)), "andesite": ((48, 52, 56), (176, 186, 186))}.get(m)
    if sp:
        for _ in range(46):
            t.c(r.randrange(16), r.randrange(16), sp[r.random() < 0.45])
        MB.noise(t, 24, 0.6); MB.noise(t, 16, -0.6)
    elif m == "sandstone":
        t.fill(lambda x, y: (2.2, 1.8, 2.4, 1.5)[(y + int(1.2 * math.sin(x / 2.6))) % 4]); MB.noise(t, 18, -0.6, 2)
    return t.img(pal)


def inside(p, x, y):
    c, n = False, len(p)
    for i in range(n):
        (x1, y1), (x2, y2) = p[i], p[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


class Rock:
    def __init__(self, m, size):
        """size: bugünkü Büyük Kaya'nın ölçüsü (çerçeve dâhil); kaya bunu tam doldurur."""
        self.m = m
        self.w, self.h = size[0] - 2, size[1] - 2
        self.sx, self.sy = self.w / 32.0, self.h / 27.0
        self.px, self.own = {}, {}          # (x, y): renk / kütle no
        self.r = random.Random(sum(map(ord, m)) * 7)
        self.tiles = [tile(m, i + 1) for i in range(4)]

    def put(self, x, y, k, f, ox=0, oy=0):
        c = self.tiles[k % 4].getpixel(((x + ox) % 16, (y + oy) % 16))[:3]
        f = round(f * 8) / 8.0
        self.px[(x, y)] = tuple(max(0, min(255, int(v * f + (255 - v) * max(0, f - 1) * 0.35))) for v in c)
        self.own[(x, y)] = k

    def paint(self, test, k, light, skew=0.0):
        for y in range(self.h):
            for x in range(self.w):
                X, Y = 1 + (x + 0.5) / self.sx, (y + 0.5) / self.sy
                if test(X, Y):
                    self.put(x, y, k, light(X, Y), k * 5, int(k * 3 + X * skew))

    def masses(self, ms, rough=0.0, skew=0.0):
        for k, (cx, by, rx, ry) in enumerate(ms):
            ph = self.r.uniform(0, 6)

            def rad(X, Y, cx=cx, by=by, rx=rx, ry=ry, ph=ph):
                dx, dy = (X - cx) / rx, (Y - by) / ry
                a = math.atan2(dy, dx)
                q = 1 + rough * (math.sin(a * 5 + ph) * 0.6 + math.sin(a * 9 + ph * 2) * 0.4)
                p = 2.5                                     # köşeli-yuvarlak kütle
                return (abs(dx) ** p + abs(dy) ** p) ** (1 / p) / q, dx, dy
            self.paint(lambda X, Y: Y <= by and rad(X, Y)[0] <= 1, k,
                       lambda X, Y: 1.0 - 0.20 * rad(X, Y)[1] - 0.34 * (rad(X, Y)[2] + 0.55), skew)

    def finish(self):
        im = Image.new("RGBA", (self.w + 2, self.h + 2))
        P = self.px
        for (x, y), c in list(P.items()):                   # kütlelerin birleştiği yer gölgeli
            k = self.own[(x, y)]
            n = self.own.get((x + 1, y)), self.own.get((x, y + 1))
            if any(v is not None and v > k for v in n):
                P[(x, y)] = tuple(int(v * 0.55) for v in c)
            elif (x, y - 1) not in P:
                P[(x, y)] = tuple(min(255, int(v + (255 - v) * 0.3)) for v in c)
        for (x, y), c in P.items():
            im.putpixel((x + 1, y + 1), c + (255,))
        for y in range(im.height):
            for x in range(im.width):
                if im.getpixel((x, y))[3] == 0 and any((x - 1 + a, y - 1 + b) in P for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                    im.putpixel((x, y), O)
        return im.crop(im.getbbox())

    # ---- taşa özgü işaretler
    def dot(self, x, y, c, f=False):
        q = (int((x - 1) * self.sx), int(y * self.sy))
        if q in self.px:
            self.px[q] = c

    def vein(self, pts, col, col2):
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            n = int(max(abs(x1 - x0), abs(y1 - y0)) * 1.5) + 1
            for i in range(n + 1):
                t = i / n
                self.dot(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, col if self.r.random() < 0.75 else col2)

    def chunk(self, cx, cy, w, h, col, sharp):
        cells = set()
        for j in range(h):
            for i in range(w):
                if (i in (0, w - 1) and j in (0, h - 1)) if not sharp else (i + j < 2 or i - j > w - 2 or (i + j > w + h - 4 and i > j)):
                    continue
                cells.add((cx + i, cy + j))
        cells = {(int((x - 1) * self.sx), int(y * self.sy)) for x, y in cells}
        if not cells <= set(self.px):
            return False
        for x, y in cells:
            f = 1.2 if (x, y - 1) not in cells else 0.78 if (x, y + 1) not in cells else 1.0
            self.px[(x, y)] = tuple(min(255, int(c * f)) for c in col)
        for x, y in cells:
            for q in ((x + 1, y), (x, y + 1)):
                if q not in cells and q in self.px:
                    self.px[q] = tuple(int(v * 0.6) for v in self.px[q])
        return True


def marks(k, m):
    r = k.r
    V = {"marble": (((8, 9), (11, 15), (8, 21), (10, 27)), ((17, 4), (20, 9), (24, 18), (22, 27)), (170, 172, 188), (204, 206, 218)),
         "black_marble": (((3, 20), (9, 17), (13, 21), (12, 27)), ((14, 4), (18, 10), (21, 17), (29, 22)), (240, 240, 244), (160, 160, 170)),
         "green_marble": (((7, 8), (10, 14), (7, 20), (12, 27)), ((14, 3), (20, 9), (19, 17), (26, 25)), (226, 244, 228), (150, 204, 160)),
         "red_marble": (((9, 13), (12, 19), (6, 25)), ((13, 7), (20, 10), (23, 17), (21, 27)), (250, 224, 214), (230, 160, 156))}
    if m in V:
        a, b, c, d = V[m]
        k.vein(a, c, d); k.vein(b, c, d)
        if m == "marble":
            k.vein(((25, 11), (22, 16), (27, 21), (26, 27)), (206, 166, 90), (226, 200, 146))
    elif m == "granite":
        for x, y in ((8, 13), (14, 17), (19, 21), (25, 18), (11, 22), (17, 11), (28, 23), (5, 23)):
            k.chunk(x, y, 3, 2, (242, 202, 190), True)
    elif m == "diorite":
        for x, y in ((14, 13), (21, 12), (25, 19), (17, 20), (7, 19), (11, 23), (23, 24)):
            for i in range(3):
                k.dot(x + i, y + (i // 2), (44, 46, 54))
    elif m == "andesite":
        for x, y in ((6, 20), (12, 17), (19, 15), (24, 21), (15, 23), (28, 24), (9, 12)):
            k.chunk(x, y, 2, 3, (196, 204, 204), False)
    elif m == "limestone":                                        # ammonit ve kabuk fosili
        cx, cy = 12, 21
        for i in range(30):
            a = i * 0.45; q = 0.6 + i * 0.115
            k.dot(cx + math.cos(a) * q, cy + math.sin(a) * q * 0.85, (116, 98, 52) if i % 4 else (244, 234, 190))
        for i, (x, y) in enumerate(((21, 15), (22, 14), (23, 14), (24, 14), (25, 15), (22, 16), (24, 16), (23, 17))):
            k.dot(x, y, (128, 108, 60))
        for x, y in ((11, 7), (13, 8), (15, 7), (17, 8)):
            k.dot(x, y, (140, 120, 70))
    elif m == "chalk":                                            # çakmaktaşı yumruları sıra sıra
        for x, y in ((6, 19), (11, 18), (17, 19), (23, 18), (28, 20)):
            k.chunk(x, y, 3, 2, (92, 92, 98), False)
        for x, y in ((9, 10), (15, 9)):
            k.dot(x, y, (150, 154, 160)); k.dot(x + 1, y, (150, 154, 160))
    elif m == "flint":                                            # dışta beyaz kabuk
        edge = [q for q in k.px if any((q[0] + a, q[1] + b) not in k.px for a, b in ((1, 0), (-1, 0), (0, -1)))]
        for q in edge:
            k.px[q] = (226, 214, 190) if r.random() < 0.8 else (190, 172, 144)
        for x, y in ((18, 12), (19, 11), (20, 11), (7, 20), (8, 19), (27, 21)):
            k.dot(x, y, (238, 206, 150))
    elif m in ("conglomerate", "breccia"):
        cols = (((186, 96, 76), (214, 196, 164), (118, 132, 142), (164, 146, 88), (232, 226, 214), (98, 116, 98)) if m == "conglomerate" else
                ((226, 200, 154), (172, 78, 54), (130, 134, 146), (236, 230, 218), (204, 146, 82)))
        n = 0
        used = set()
        for _ in range(900):
            w, h = r.randint(4, 7), r.randint(3, 5)
            x, y = r.randint(1, 30), r.randint(4, 21)
            box = {(x + i, y + j) for i in range(-1, w + 1) for j in range(-1, h + 1)}
            if box & used or not k.chunk(x, y, w, h, cols[n % len(cols)], m == "breccia"):
                continue
            used |= box; n += 1
            if n > 13:
                break
    elif m in ("pumice", "scoria"):
        d = (84, 78, 76) if m == "pumice" else (44, 14, 12)
        for x, y, q in ((9, 18, 3), (18, 12, 3), (24, 19, 4), (15, 22, 2), (21, 25, 2), (12, 11, 2), (6, 23, 2), (28, 15, 2)):
            for j in range(q):
                for i in range(q):
                    if q > 2 and i in (0, q - 1) and j in (0, q - 1):
                        continue
                    k.dot(x + i, y + j, d if j < q - 1 or i == 0 else tuple(int(c * 1.5) for c in d))
    elif m == "eclogite":                                         # iri granatlar
        for x, y in ((7, 12), (13, 18), (5, 21), (20, 16), (26, 21), (18, 23), (11, 24), (24, 15)):
            k.chunk(x, y, 3, 3, (206, 48, 56), False); k.dot(x + 1, y, (255, 150, 140))
    elif m == "larvikite":
        for x, y in ((7, 16), (13, 14), (18, 20), (24, 11), (28, 17), (10, 23), (23, 23)):
            for i, j, c in ((0, 0, (158, 206, 255)), (1, 0, (110, 164, 232)), (2, 0, (74, 122, 190)), (0, 1, (110, 164, 232)), (1, 1, (74, 116, 176))):
                k.dot(x + i, y + j, c)
    elif m == "syenite":
        for x, y in ((12, 10), (18, 13), (23, 19), (14, 20), (9, 23), (20, 24), (27, 23)):
            k.chunk(x, y, 3, 2, (228, 176, 172), True)
    elif m == "peridotite":
        for x, y in ((8, 17), (14, 21), (20, 12), (26, 18), (19, 21), (28, 23)):
            k.chunk(x, y, 2, 2, (196, 220, 106), False)
    elif m == "gabbro":
        for x, y in ((10, 14), (17, 11), (22, 17), (13, 21), (25, 23), (19, 23)):
            for i in range(4):
                k.dot(x + i, y + i // 2, (168, 174, 176))
    elif m == "tuff":
        for x, y in ((7, 12), (10, 19), (18, 15), (22, 21), (27, 22), (15, 23)):
            k.chunk(x, y, 3, 2, (124, 82, 54), True)
    elif m == "schist":
        for _ in range(26):
            k.dot(r.randint(2, 31), r.randint(6, 26), (246, 242, 255))
    elif m == "quartzite":
        for x, y in ((12, 13), (15, 8), (17, 20), (7, 19), (22, 14), (28, 20)):
            for a, b in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
                k.dot(x + a, y + b, (255, 252, 252))
    elif m == "soapstone":                                        # yumuşak, akıcı yollar
        k.vein(((3, 23), (10, 18), (18, 21), (28, 16)), (226, 236, 222), (196, 210, 192))
        k.vein(((6, 13), (12, 11), (20, 13)), (226, 236, 222), (196, 210, 192))
    elif m == "serpentine":
        k.vein(((9, 10), (13, 16), (10, 27)), (214, 232, 160), (170, 200, 110)); k.vein(((19, 5), (22, 13), (27, 22)), (214, 232, 160), (170, 200, 110))
    elif m == "dolomite":
        for x, y in ((6, 18), (11, 22), (20, 20), (26, 17), (15, 10), (22, 10)):
            for a, b, c in ((0, -1, 255), (-1, 0, 244), (0, 0, 255), (1, 0, 210), (0, 1, 196)):
                k.dot(x + a, y + b, (c, int(c * .92), int(c * .88)))


def make(m, size=(30, 22)):
    k = Rock(m, size)
    if m in DOME:
        k.masses(DOME[m], 0.03)
    elif m in LUMP:
        k.masses(LUMP[m], 0.09)
    elif m in FOLD:
        k.masses(FOLD[m], 0.05, {"gneiss": -0.35, "migmatite": 0.2, "rhyolite": 0.45, "schist": -0.6}[m])
    elif m in CRAG:
        for i, f in enumerate(CRAG[m]):
            k.paint(lambda X, Y: inside(f[:-1], X, Y), 0, lambda X, Y: f[-1] - (Y - 10) * 0.006)
    elif m == "obsidian":
        for i, (a, t, b) in enumerate(OBS):
            j = (0, 2, 1)[i]
            k.paint(lambda X, Y: inside((a, t, b), X, Y), j,
                    lambda X, Y: 1.35 if X < t[0] - (Y - t[1]) * 0.12 else 0.95 if X < t[0] + (Y - t[1]) * 0.14 else 0.55)
    elif m in SLAB:
        for i, (a, b, t, u) in enumerate(SLAB[m]):
            q = [k.r.uniform(0, 1.6) for _ in range(12)]
            k.paint(lambda X, Y: t <= Y < u and a + q[int(Y) % 5] + (1 if Y < t + 1 else 0) <= X <= b - q[5 + int(Y) % 5] - (1 if Y < t + 1 else 0),
                    0, lambda X, Y: 1.28 if Y < t + 1 else 0.66 if Y > u - 1 else 1.08 - 0.34 * (X - a) / (b - a), 0)
    elif m in COLS:
        for i, (a, b, t) in enumerate(COLS[m]):
            q = (b - a)
            cap = 3 if m == "basalt" else q * 0.8
            k.paint(lambda X, Y: a <= X < b and Y >= t + (cap * abs(X - (a + b) / 2) / q if m == "gypsum" else 0), 0,
                    lambda X, Y: (1.5 if m == "basalt" and Y < t + 2.4 else 0.45 if X > b - 1 else 1.22 if X < a + 1.5 else 0.8 if X > b - 2.4 else 1.0))
    marks(k, m)
    return k.finish()


def kinds():
    from game.v1043.blocks_data import STONES31
    return ["granite", "diorite", "andesite"] + list(STONES31) + ["sandstone", "obsidian"]


def fname(m):
    return {"sandstone": "desert_boulder"}.get(m, m + "_boulder")


def main():
    ims = []
    for m in kinds():
        a = make(m)
        a.save(os.path.join(YT, fname(m) + ".png"))
        make(m, (26, 20)).save(os.path.join(SPR, fname(m) + ".png"))
        ims.append((m, a))
    if len(sys.argv) > 1:
        S = 5
        sh = Image.new("RGBA", (9 * 38 * S, ((len(ims) + 8) // 9) * 50 * S), (92, 140, 78, 255))
        for i, (m, a) in enumerate(ims):
            x, y = (i % 9) * 38 * S, (i // 9) * 50 * S
            p = {"sandstone": "desert_rock"}.get(m, m + "_rock")
            b = Image.open(os.path.join(YT, p + ".png")).convert("RGBA")
            sh.alpha_composite(a.resize((a.width * S, a.height * S), 0), (x + 5, y + (30 - a.height) * S))
            sh.alpha_composite(b.resize((b.width * S, b.height * S), 0), (x + 5, y + 31 * S))
        sh.convert("RGB").save(sys.argv[1])
    print(len(ims), "büyük kaya")


if __name__ == "__main__":
    main()
