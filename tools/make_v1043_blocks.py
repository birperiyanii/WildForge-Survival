"""1.0.0.4.3 blok dokuları: her malzeme ve desen için 16×16 karo (assets/sprites/mat43_<kimlik>.png), blok ikonları ve
yeni parçaların (pencere, sütun, basamak, bahçe kapısı) taban çizimleri. python tools/make_v1043_blocks.py [önizleme]"""
import importlib.util as _u
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_s = _u.spec_from_file_location("blocks_data", os.path.join(ROOT, "game", "v1043", "blocks_data.py"))
BD = _u.module_from_spec(_s)
_s.loader.exec_module(BD)
SPR = os.path.join(ROOT, "assets", "sprites")
YT = os.path.join(ROOT, "assets", "packs", "yenitarz")
N = 16
OUT = (38, 26, 38, 255)


class T:
    """16×16 karo; değerler 0-3 ton (kesirli olabilir), sonunda palete çevrilir."""

    def __init__(self, seed):
        self.v = [[2.0] * N for _ in range(N)]
        self.over = {}
        self.r = random.Random(seed)

    def fill(self, f):
        for y in range(N):
            for x in range(N):
                self.v[y][x] = f(x, y)
        return self

    def add(self, x, y, d):
        self.v[y % N][x % N] += d

    def set(self, x, y, d):
        self.v[y % N][x % N] = d

    def c(self, x, y, col):
        self.over[(x % N, y % N)] = col

    def img(self, pal, alpha=255):
        im = Image.new("RGBA", (N, N))
        for y in range(N):
            for x in range(N):
                q = max(0.0, min(3.0, round(self.v[y][x] * 2) / 2.0))
                i = min(2, int(q))
                f = q - i
                a, b = pal[i], pal[i + 1]
                col = self.over.get((x, y)) or tuple(int(a[k] * (1 - f) + b[k] * f) for k in range(3))
                im.putpixel((x, y), tuple(col[:3]) + (col[3] if len(col) > 3 else alpha,))
        return im


def noise(t, n, d, size=1):
    for _ in range(n):
        x, y = t.r.randrange(N), t.r.randrange(N)
        for i in range(size):
            t.add(x + i, y, d)
    return t


def mortar(t, w, h, lo=0.0, hi=2.6, shift=True, mid=2.0):
    for y in range(N):
        row = y // h
        for x in range(N):
            xx = (x + (w // 2 if shift and row % 2 else 0)) % w
            if y % h == h - 1 or xx == w - 1:
                t.set(x, y, lo)
            elif y % h == 0 or xx == 0:
                t.set(x, y, hi)
            else:
                t.set(x, y, mid)
    k = {}
    for y in range(N):                                        # tuğla tuğla ton farkı
        for x in range(N):
            if t.v[y][x] > lo:
                b = (y // h, ((x + (w // 2 if shift and (y // h) % 2 else 0)) % N) // w)
                k.setdefault(b, t.r.choice((-0.5, 0, 0, 0.5)))
                t.v[y][x] += k[b]
    return t


def voronoi(t, n, edge=0.0, seedpts=None):
    pts = seedpts or [(t.r.uniform(0, N), t.r.uniform(0, N)) for _ in range(n)]
    ton = [t.r.choice((1.3, 1.8, 2.2)) for _ in pts]
    for y in range(N):
        for x in range(N):
            ds = []
            for i, (px, py) in enumerate(pts):
                dx, dy = abs(x + 0.5 - px), abs(y + 0.5 - py)
                dx, dy = min(dx, N - dx), min(dy, N - dy)
                sx = (x + 0.5 - px + N / 2) % N - N / 2
                sy = (y + 0.5 - py + N / 2) % N - N / 2
                ds.append((math.hypot(dx, dy), i, sx + sy))
            ds.sort()
            if ds[1][0] - ds[0][0] < 0.95:
                t.set(x, y, edge)
            else:
                t.set(x, y, ton[ds[0][1]] + (0.9 if ds[0][2] < -1.2 else -0.5 if ds[0][2] > 2 else 0))
    return t


def base(m, seed=1):
    """Malzemenin düz karosu -> T"""
    t = T(sum(ord(c) * (i + 3) for i, c in enumerate(m)) + seed)
    if m == "blk_snow":
        t.fill(lambda x, y: 2.4); noise(t, 22, 0.6); noise(t, 12, -0.6, 2)
        for x in range(N):
            t.set(x, 15, 1.0); t.set(x, 0, 3)
    elif m == "blk_ice":
        t.fill(lambda x, y: 1.6 + (0.5 if (x + y) % 16 < 5 else 0))
        for a, b, n in ((2, 6, 5), (3, 6, 3), (9, 13, 6), (10, 13, 4), (11, 5, 3)):
            for i in range(n):
                t.set(a + i, b - i, 3)
        for x in range(N):
            t.set(x, 0, 2.8); t.set(0, x, 2.8); t.set(x, 15, 0.4); t.set(15, x, 0.4)
    elif m == "blk_adobe":
        mortar(t, 16, 8, 0.2, 2.6); noise(t, 14, -0.6)
        for _ in range(9):
            x, y = t.r.randrange(N), t.r.randrange(N)
            if t.v[y][x] > 1:
                t.set(x, y, 3); t.set(x + 1, y, 2.8)
    elif m == "blk_gravel":
        voronoi(t, 11)
    elif m == "blk_rust":
        mortar(t, 8, 4, 0.0, 2.6); noise(t, 12, -0.9)
        for x, y in ((3, 2), (11, 9), (6, 13), (13, 5)):
            t.c(x, y, (110, 126, 116))
    elif m == "blk_salt":
        for y in range(N):
            for x in range(N):
                u, w = (x + y) % 8, (x - y) % 8
                t.set(x, y, 0.8 if u == 0 or w == 0 else 2.8 if u < 4 and w < 4 else 2.0 if u < 4 else 1.6)
    elif m == "blk_ash":
        mortar(t, 8, 8, 0.0, 2.4); noise(t, 18, -0.5); noise(t, 8, 0.8)
    elif m == "blk_moss":
        mortar(t, 8, 8, 0.2, 2.5)
        G = [(48, 84, 40), (74, 122, 52), (108, 160, 68)]
        for cx, cy, n in ((2, 1, 13), (11, 7, 13), (5, 13, 9), (14, 14, 7)):
            for _ in range(n):
                x, y = cx + t.r.randrange(-2, 3), cy + t.r.randrange(-1, 3)
                t.c(x, y, t.r.choice(G))
    elif m == "blk_glass":
        t.fill(lambda x, y: 1.5)
        for x in range(N):
            for q in ((x, 0), (0, x)):
                t.c(q[0], q[1], (236, 250, 255, 255))
            for q in ((x, 15), (15, x)):
                t.c(q[0], q[1], (110, 162, 184, 255))
        for a, b, n in ((3, 8, 6), (4, 8, 5), (9, 13, 4)):
            for i in range(n):
                t.c(a + i, b - i, (244, 254, 255, 235))
    elif m == "blk_wool":
        for y in range(N):
            for x in range(N):
                q = (x + (2 if (y // 4) % 2 else 0)) % 4
                t.set(x, y, 0.9 if y % 4 == 3 else 1.5 if q == 3 else 2.9 if q < 2 and y % 4 == 0 else 2.2)
    elif m == "blk_coral":
        voronoi(t, 9, 0.4)
        for y in range(N):
            for x in range(N):
                if t.v[y][x] > 1 and t.r.random() < 0.14:
                    t.set(x, y, 3)
    elif m == "blk_bone":
        for y in range(N):
            for x in range(N):
                q = x % 4
                kn = (y + (x // 4) * 5) % 16
                t.set(x, y, 0.2 if q == 3 else (2.9 if q == 0 else 2.3 if q == 1 else 1.6) - (0.9 if kn in (0, 8) else 0))
    elif m == "blk_light":
        for y in range(N):
            for x in range(N):
                d = max(abs(x - 7.5), abs(y - 7.5))
                t.set(x, y, 0.0 if d > 7 else 1.0 if d > 6 else 3.0 - max(0, math.hypot(x - 7.5, y - 7.5) - 2.5) * 0.35)
        for i in (0, 15):
            for j in range(16):
                t.c(i, j, (92, 70, 58)); t.c(j, i, (92, 70, 58))
        for i in range(16):
            t.c(i, 0, (134, 104, 82)); t.c(0, i, (134, 104, 82))
    elif m == "blk_honey":
        for y in range(N):
            for x in range(N):
                yy = y % 8
                off = 4 if (y // 8) % 2 else 0
                xx = (x + off) % 8
                e = (xx == 0 and yy not in (0, 7)) or (yy == 7 and 2 <= xx <= 6) or (yy == 0 and xx in (1, 7)) or \
                    (yy == 7 and xx in (1, 7))
                t.set(x, y, 0.0 if e else 2.9 if xx in (2, 3) and yy in (2, 3) else 2.1 if yy < 5 else 1.5)
    elif m == "blk_resin":
        t.fill(lambda x, y: 1.4 + 0.5 * math.sin((x + 2 * math.sin(y / 16.0 * 6.283)) / 16.0 * 6.283 * 2))
        for x, y in ((3, 4), (4, 3), (11, 9), (12, 8), (6, 12), (13, 2)):
            t.set(x, y, 3)
        for x in range(N):
            t.set(x, 0, 2.6); t.set(0, x, 2.6); t.set(x, 15, 0.2); t.set(15, x, 0.2)
    elif m == "blk_slime":
        for y in range(N):
            for x in range(N):
                d = max(abs(x - 7.5), abs(y - 7.5))
                t.set(x, y, 2.4 if d > 7 else 1.4 if d > 4 else 0.7 if d > 3 else 1.0)
        for x, y in ((2, 2), (3, 2), (2, 3), (11, 3), (4, 12), (12, 12), (12, 11)):
            t.set(x, y, 3)
        for x in range(16):
            t.set(x, 15, 0.2); t.set(15, x, 0.2)
    elif m == "blk_wax":
        t.fill(lambda x, y: 2.1)
        for x in range(N):
            ln = (5, 6, 6, 3, 2, 4, 8, 8, 5, 3, 3, 6, 10, 9, 5, 3)[x]
            for y in range(ln):
                t.set(x, y, 2.9 if y < ln - 1 else 1.2)
            t.set(x, 15, 0.6)
        noise(t, 8, -0.5, 2)
    elif m == "blk_straw":
        for x in range(N):
            for y in range(N):
                t.set(x, y, (2.6, 1.6, 2.2, 0.9)[(x + (y // 5)) % 4] + t.r.choice((-0.4, 0, 0, 0.4)))
        for y in (4, 11):
            for x in range(N):
                t.c(x, y, (146, 60, 40) if x % 3 else (188, 92, 58)); t.c(x, y + 1, (96, 40, 30))
    elif m.startswith("blk_plaster"):                         # düz sıva: belli belirsiz mala izleri, yumuşak kenar
        t = T(4343)                                           # 16 renkte aynı doku
        t.fill(lambda x, y: 2.0)
        for x, y, n in ((2, 3, 5), (9, 5, 4), (4, 9, 6), (11, 12, 3), (1, 13, 4)):
            for i in range(n):
                t.set(x + i, y - (i > n // 2), 2.45)
                t.set(x + i, y + 1 - (i > n // 2), 1.6)
        for i in range(N):
            t.set(i, 0, 2.7); t.set(0, i, 2.5); t.set(i, 15, 0.9); t.set(15, i, 1.1)
    elif m == "blk_mud":
        mortar(t, 8, 5, 0.0, 2.6); noise(t, 16, -0.6)
        for x, y in ((3, 2), (11, 2), (6, 7), (14, 8), (2, 12), (10, 13)):
            t.c(x, y, (150, 136, 96)); t.c(x + 1, y, (128, 112, 76))
    elif m == "blk_shadow":                                   # kıvrılan gölge damarları, mor kıvılcımlar
        for y in range(N):
            for x in range(N):
                q = math.sin((x + 2.2 * math.sin(y / 16.0 * 6.283)) / 16.0 * 6.283 * 2 + y / 16.0 * 6.283)
                t.set(x, y, 2.5 if q > 0.82 else 1.7 if q > 0.25 else 1.1 if q > -0.6 else 0.6)
        noise(t, 14, -0.5)
        for x, y in ((3, 3), (12, 6), (6, 11), (14, 13)):
            t.c(x, y, (206, 134, 255)); t.c(x, y + 1, (140, 84, 200))
        for x in range(N):
            t.set(x, 0, 2.4); t.set(x, 15, 0)
    elif m == "blk_star":                                     # tozdan basılmış blok, içinde dört köşeli yıldızlar
        t.fill(lambda x, y: 1.6); noise(t, 26, 0.6); noise(t, 20, -0.6)
        for x in range(N):
            t.set(x, 0, 3); t.set(0, x, 2.6); t.set(x, 15, 0.2); t.set(15, x, 0.4)
        for x, y in ((4, 5), (11, 10)):
            for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                t.c(x + a, y + b, (255, 226, 112))
            t.c(x, y, (255, 255, 238))
        for x, y in ((12, 3), (3, 12), (7, 13), (8, 2)):
            t.c(x, y, (255, 240, 170))
    elif m == "blk_root":                                     # hasır gibi örülmüş kökler
        for y in range(N):
            for x in range(N):
                bx, by, u, w = x // 4, y // 4, x % 4, y % 4
                a = w if (bx + by) % 2 else u                  # yatay ya da dikey kök
                e = u if (bx + by) % 2 else w
                t.set(x, y, 0.1 if a == 3 else (2.8 if a == 0 else 2.2 if a == 1 else 1.5) - (0.7 if e in (0, 3) else 0))
        noise(t, 10, -0.5)
    elif m == "blk_lush":                                     # tüylü yosun kümeleri
        voronoi(t, 8, 1.0); noise(t, 34, 0.6); noise(t, 26, -0.6)
        for x, y in ((3, 4), (12, 2), (8, 9), (2, 13), (13, 12)):
            t.set(x, y, 3); t.set(x + 1, y, 3); t.set(x, y + 1, 2.6)
        for x, y in ((6, 5), (11, 13)):
            t.c(x, y, (232, 232, 150))
    elif m == "blk_coal":                                     # köşeli, yer yer parlak kömür
        voronoi(t, 9, 0.0); noise(t, 12, -0.7)
        for x, y in ((3, 3), (10, 5), (6, 11), (13, 12)):
            t.set(x, y, 3); t.set(x + 1, y, 2.6); t.set(x, y + 1, 2.4)
    elif m in BD.STONES31:
        import stone31
        stone31.draw(t, m, voronoi)
    elif m in ("granite", "diorite", "andesite"):
        t.fill(lambda x, y: 1.7)
        k = {"granite": (26, 24, 14), "diorite": (22, 26, 18), "andesite": (18, 16, 8)}[m]
        noise(t, k[0], 0.9, 2); noise(t, k[1], -0.9, 2 if m != "andesite" else 1); noise(t, k[2], -1.7)
        if m == "diorite":
            for _ in range(12):
                t.c(t.r.randrange(N), t.r.randrange(N), (62, 64, 72))
        if m == "granite":
            for _ in range(8):
                t.c(t.r.randrange(N), t.r.randrange(N), (244, 222, 212))
    elif m.startswith("plate_"):
        t.fill(lambda x, y: 1.9 + (0.5 if (x + y) % 9 < 3 else 0))
        for i in range(N):
            t.set(i, 0, 3); t.set(0, i, 3); t.set(i, 15, 0); t.set(15, i, 0)
            t.set(i, 8, 0.6 if i not in (0, 15) else 0); t.set(i, 9, 2.8 if i != 15 else 0)
        for x in (3, 12):
            for y in (3, 12):
                t.set(x, y, 3); t.set(x + 1, y, 0.8); t.set(x, y + 1, 0.8); t.set(x + 1, y + 1, 0)
    elif m == "stone":
        voronoi(t, 7, 0.4); noise(t, 10, -0.5)
    elif m == "sandstone":
        t.fill(lambda x, y: (2.4, 2.0, 1.6, 2.2, 2.6, 1.8, 1.2, 2.1)[y % 8]); noise(t, 18, -0.5, 2)
    elif m == "obsidian":
        voronoi(t, 8, 0.2)
    elif m == "starstone":
        t.fill(lambda x, y: 1.6); noise(t, 20, 0.8); noise(t, 12, -0.7, 2)
    return t


def pattern(m, p):
    """Kesilmiş taş: 31 kayada taşın kendi dokusu (damar, benek, bant) kesimin içinden görünür."""
    t = _pattern(m, p)
    if m in BD.STONES31 and p != "cracked":
        b = base(m)
        mean = sum(map(sum, b.v)) / 256.0
        k = {"polished": 0.55, "bricks": 0.5, "tiles": 0.45, "carved": 0.25}[p]
        for y in range(N):
            for x in range(N):
                v = t.v[y][x]
                if v < 0.5 or v > 2.95 and p != "bricks":
                    continue
                t.v[y][x] = max(0.55, v + (b.v[y][x] - mean) * k)
                if (x, y) in b.over and p != "carved":
                    f = 0.8 + 0.12 * min(v, 3.0)
                    t.over[(x, y)] = tuple(min(255, int(c * f)) for c in b.over[(x, y)][:3])
    return t


def _pattern(m, p):
    t = T(sum(ord(c) * (i + 5) for i, c in enumerate(m + p)))
    if p == "polished":
        t.fill(lambda x, y: 1.9 + (0.6 if (x + y) in range(8, 12) else 0.4 if (x + y) in (14, 15) else 0))
        for i in range(N):
            t.set(i, 0, 3); t.set(0, i, 3); t.set(i, 15, 0.3); t.set(15, i, 0.3)
        for i in range(1, N - 1):
            t.set(i, 14, 1.2); t.set(14, i, 1.2)
    elif p == "bricks":
        mortar(t, 8, 4, 0.0, 2.8)
    elif p == "carved":
        t.fill(lambda x, y: 2.0)
        for i in range(N):
            t.set(i, 0, 3); t.set(0, i, 3); t.set(i, 15, 0.2); t.set(15, i, 0.2)
        for i in range(2, 14):
            t.set(i, 2, 0.4); t.set(2, i, 0.4); t.set(i, 13, 2.9); t.set(13, i, 2.9)
        rows = ("..aa....", ".a..a...", "a.bb.a..", "a.b.ba..", "a..b.a..", ".a...a..", "..aaa...", "........")
        for y in range(8):
            for x in range(8):
                q = rows[y][x]
                if q != ".":
                    t.set(4 + x, 4 + y, 0.3); t.set(5 + x, 5 + y, 2.8 if t.v[5 + y][5 + x] > 1 else t.v[5 + y][5 + x])
        for x, y in ((11, 4), (4, 11), (11, 11), (12, 12), (3, 12)):
            t.set(x, y, 0.5)
    elif p == "tiles":
        for y in range(N):
            for x in range(N):
                a, b = x % 8, y % 8
                k = (x // 8 + y // 8) % 2
                t.set(x, y, 0.0 if a == 7 or b == 7 else (2.9 if a == 0 or b == 0 else 2.4) - (1.0 if k else 0))
    elif p == "cracked":
        b = base(m)
        t.v, t.over = b.v, dict(b.over)
        if m in ("blk_ash", "blk_adobe"):
            t.over = {}
        for x, y, n, d in ((3, 0, 9, 1), (8, 5, 7, -1), (12, 2, 6, 1), (10, 9, 7, 1), (5, 9, 6, -1)):
            for i in range(n):
                t.set(x, y, 0.0); t.add(x + 1, y, 0.6)
                t.over.pop((x % N, y % N), None)
                y += 1
                if t.r.random() < 0.7:
                    x += d
    elif p == "bug":
        t = base(m)
        D, W = (54, 24, 14), (120, 56, 30)
        for x, y in ((7, 6), (7, 7), (7, 8), (7, 9), (8, 6), (8, 7), (8, 8), (8, 9), (7, 5), (8, 5), (7, 10), (8, 10)):
            t.c(x, y, D)
        for x, y in ((6, 3), (9, 3), (6, 4), (9, 4), (5, 6), (4, 5), (10, 6), (11, 5), (5, 8), (4, 9), (10, 8), (11, 9),
                     (5, 10), (10, 10), (5, 11), (10, 11)):
            t.c(x, y, D)
        for x, y in ((7, 8), (8, 8), (7, 7)):
            t.c(x, y, W)
    elif p == "leaf":
        t = base(m)
        for i in range(9):
            t.c(4 + i, 12 - i, (74, 86, 26))
        for i in range(2, 9):
            w = (1, 2, 3, 3, 2, 2, 1)[i - 2]
            for k in range(1, w + 1):
                t.c(4 + i - k, 12 - i - (k > 1), (132, 142, 44)); t.c(4 + i + k // 2, 12 - i + k, (104, 116, 34))
    elif p == "amber":
        t = base("blk_resin")
        for y in range(N):
            for x in range(N):
                t.v[y][x] = t.v[y][x] * 0.75
        for x, y in ((5, 6), (10, 4), (11, 11), (4, 11), (8, 9)):
            t.c(x, y, (255, 206, 110))
    elif p == "frost":
        t = base(m)
        for x in range(N):
            ln = (6, 7, 5, 4, 5, 7, 8, 6, 4, 3, 5, 6, 8, 7, 5, 5)[x]
            for y in range(ln):
                t.c(x, y, (255, 255, 255) if y < ln - 2 else (214, 228, 246))
        for x, y in ((4, 11), (10, 13), (12, 10)):
            t.c(x, y, (255, 255, 255))
    elif p == "deep":
        t = base(m)
    elif p == "fish":
        t = base(m)
        F, D, L = (236, 122, 60), (170, 70, 36), (255, 196, 130)
        for y, x0, x1 in ((6, 6, 10), (7, 5, 11), (8, 4, 11), (9, 5, 11), (10, 6, 10)):
            for x in range(x0, x1 + 1):
                t.c(x, y, L if y == 6 else D if y == 10 else F)
        for x, y in ((12, 7), (13, 6), (12, 9), (13, 10), (12, 8), (13, 7), (13, 9)):
            t.c(x, y, D)
        t.c(5, 8, (24, 20, 30)); t.c(8, 7, L); t.c(9, 9, D)
    return t


SPECIAL_PAL = {"amber": [(74, 24, 8), (126, 46, 14), (176, 78, 24), (222, 126, 52)],
               "deep": [(22, 58, 130), (38, 92, 176), (66, 132, 214), (136, 192, 246)]}


def tiles():
    out = {}
    for m in BD.MAT:
        out[m] = base(m).img(BD.MAT[m][4], int(255 * BD.SEE.get(m, 1.0)))
    for k, (_n, m, p) in BD.variants().items():
        out[k] = pattern(m, p).img(SPECIAL_PAL.get(p) or BD.pal_of(m), int(255 * BD.SEE.get(m, 1.0)))
    return out


def shade(im, f):
    r = im.copy()
    r.putdata([tuple(min(255, int(c * f)) for c in p[:3]) + (p[3],) for p in im.getdata()])
    return r


def cube(tile):
    """Blok ikonu: hafif perspektifli küp (üst yüz açık, ön yüz karo)."""
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    top, face = shade(tile, 1.12), tile
    for y in range(4):                                        # üst yüz
        for x in range(12):
            im.putpixel((2 + x, 1 + y), top.getpixel(((x * 16) // 12, y * 3 % 16)))
    f = face.resize((12, 9), Image.NEAREST) if False else face.crop((2, 3, 14, 12))
    im.paste(f, (2, 6))
    e = shade(tile, 1.3)
    for x in range(12):
        im.putpixel((2 + x, 5), e.getpixel((x + 2, 4)))
        q = im.getpixel((2 + x, 14))
        im.putpixel((2 + x, 14), tuple(int(c * 0.7) for c in q[:3]) + (q[3],))
    o = im.copy()
    for y in range(16):
        for x in range(16):
            if im.getpixel((x, y))[3] == 0 and any(
                    0 <= x + a < 16 and 0 <= y + b < 16 and im.getpixel((x + a, y + b))[3] > 0
                    for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                o.putpixel((x, y), OUT)
    return o


if __name__ == "__main__":
    ts = tiles()
    for k, im in ts.items():
        im.save(os.path.join(SPR, "mat43_%s.png" % k))
        cube(im).save(os.path.join(SPR, "icon_%s.png" % k)) if k in BD.MAT or k in BD.variants() else None
    print(len(ts))
    if len(sys.argv) > 1:
        S, i = Image.new("RGB", (1500, 1130), (64, 74, 70)), 0
        for k, im in ts.items():
            x, y = (i % 14) * 106 + 6, (i // 14) * 138 + 6
            b = im.resize((64, 64), 0)
            S.paste(b, (x, y), b)
            a = cube(im).resize((32, 32), 0)
            S.paste(a, (x + 68, y + 30), a)
            i += 1
        S.save(sys.argv[1])
