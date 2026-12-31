"""1.0.0.4.4 ana menü arka planı örnekleri (kullanıcı 2026-12-31 01:06). Dört özgün piksel sahne, 520x216 sanat pikseli."""
import math
import os
import sys
import numpy as np
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H = 520, 216
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0 - 0.47
YY, XX = np.mgrid[0:H, 0:W]
DITH = np.tile(BAYER, (H // 4 + 1, W // 4 + 1))[:H, :W]


def spr(name):
    for d in ("packs/yenitarz", "sprites"):
        p = os.path.join(ROOT, "assets", d, name + ".png")
        if os.path.exists(p):
            return Image.open(p).convert("RGBA")
    raise KeyError(name)


def noise(seed, n, step):
    r = np.random.RandomState(seed)
    k = r.rand(n // step + 3)
    x = np.arange(n) / float(step)
    i = x.astype(int)
    f = x - i
    f = f * f * (3 - 2 * f)
    return k[i] * (1 - f) + k[i + 1] * f


def noise2(seed, step, h=H, w=W, sy=None):
    sy = sy or step
    r = np.random.RandomState(seed)
    k = r.rand(h // sy + 3, w // step + 3)
    y, x = np.arange(h) / float(sy), np.arange(w) / float(step)
    i, j = y.astype(int), x.astype(int)
    fy, fx = (y - i)[:, None], (x - j)[None, :]
    fy, fx = fy * fy * (3 - 2 * fy), fx * fx * (3 - 2 * fx)
    a = k[i][:, j] * (1 - fx) + k[i][:, j + 1] * fx
    b = k[i + 1][:, j] * (1 - fx) + k[i + 1][:, j + 1] * fx
    return a * (1 - fy) + b * fy


def ramp(v, cols, d=.8):
    """v 0..1 -> renk basamakları, Bayer geçişli."""
    n = len(cols)
    i = np.clip(np.floor(v * (n - 1) + .5 + DITH * d), 0, n - 1).astype(int)
    return np.array(cols, float)[i]


class Pic:
    def __init__(self):
        self.a = np.zeros((H, W, 3), float)

    def put(self, mask, col):
        self.a[mask] = col if np.ndim(col) == 1 else col[mask]

    def img(self, m, x, by, flip=False, k=1, tint=None, amt=0.0):
        """Resmi yatayda x'e ortalar, tabanını by satırına oturtur."""
        if isinstance(m, str):
            m = spr(m)
        if k != 1:
            m = m.resize((m.width * k, m.height * k), 0)
        if flip:
            m = m.transpose(0)
        q = np.asarray(m, float)
        x0, y0 = int(x - m.width // 2), int(by - m.height)
        for yy in range(m.height):
            Y = y0 + yy
            if 0 <= Y < H:
                for xx in range(m.width):
                    X = x0 + xx
                    if 0 <= X < W and q[yy, xx, 3] > 20:
                        al = q[yy, xx, 3] / 255.0
                        c = q[yy, xx, :3]
                        if tint is not None:
                            c = c * (1 - amt) + np.array(tint) * amt
                        self.a[Y, X] = self.a[Y, X] * (1 - al) + c * al

    def glow(self, cx, cy, r, col, p=1.0, sy=1.0):
        d = np.sqrt((XX - cx) ** 2 + ((YY - cy) / sy) ** 2) / r
        v = np.clip(1 - d, 0, 1)
        v = np.floor(v * 6 + .5 + DITH * .8) / 6.0
        self.a += np.clip(v, 0, 1)[..., None] * np.array(col, float) * p

    def save(self, n, out):
        Image.fromarray(np.clip(self.a, 0, 255).astype("uint8")).save(os.path.join(out, n))


def ridge(seed, base, amp, step, sharp=False):
    v = noise(seed, W, step) * .6 + noise(seed + 1, W, max(2, step // 3)) * .28 + noise(seed + 2, W, max(2, step // 9)) * .12
    if sharp:
        v = 1 - np.abs(v * 2 - 1)
    return (base - amp * v).astype(int)


def mountain(p, seed, base, amp, step, cols, snow=None, light=-1, gap=None):
    """Sivri dağ: ışık alan ve gölgeli yüzler, isteğe bağlı kar."""
    h = ridge(seed, base, amp, step, True)
    if gap:                                              # güneşin doğduğu vadi
        k = 1 - gap[2] * np.exp(-((np.arange(W) - gap[0]) / float(gap[1])) ** 2)
        h = (base - (base - h) * k).astype(int)
    n = noise2(seed + 5, 7, sy=11)
    s = np.gradient(noise(seed, W, step) * .6 + noise(seed + 1, W, max(2, step // 3)) * .28)
    body = YY >= h[None, :]
    lit = (np.roll(s, 0)[None, :] * light * 60 + (n - .5) * 1.6) > 0
    p.put(body, np.array(cols[1]))
    p.put(body & lit, np.array(cols[0]))
    p.put(body & ~lit & (n > .66), np.array(cols[2]))
    if snow:
        line = h[None, :] + 7 + (n * 12)
        top = body & (YY < line) & (h[None, :] < base - amp * .55)
        p.put(top, np.array(snow[1]))
        p.put(top & lit, np.array(snow[0]))
    return h


def pine(p, x, by, h, c):
    """Çam: üst üste etekler; c = (açık, orta, koyu, gövde)."""
    r = np.random.RandomState(int(x * 7 + by))
    for i in range(max(2, h // 12)):
        for q in (0, 1):
            if by - 1 - i < H and 0 <= x + q < W:
                p.a[min(H - 1, by - 1 - i), x + q] = c[3]
    top = by - h
    tiers = max(3, h // 7)
    for y in range(h - max(2, h // 12)):
        t = y / float(h)
        k = (y * tiers / float(h)) % 1.0
        w = (0.09 + 0.27 * t) * h * (.55 + .45 * k)
        for dx in range(-int(w), int(w) + 1):
            X, Y = x + dx, top + y
            if 0 <= X < W and 0 <= Y < H:
                if abs(dx) > w - 1.2 and r.rand() < .35:
                    continue
                v = dx / max(1.0, w) + (r.rand() - .5) * .7 + (k - .5) * .5
                p.a[Y, X] = c[0] if v < -.35 else c[1] if v < .35 else c[2]


def forest(p, seed, base, amp, step, n, h0, h1, c):
    r = np.random.RandomState(seed)
    g = ridge(seed, base, amp, step)
    xs = sorted(r.randint(-4, W + 4, n))
    p.put(YY >= g[None, :], np.array(c[1]))
    for x in xs:
        pine(p, int(x), int(g[min(W - 1, max(0, x))]) + 3, int(r.randint(h0, h1)), c)
    return g


def cloud(p, x, y, w, c, seed):
    r = np.random.RandomState(seed)
    m = np.zeros((H, W), bool)
    for i in range(7):
        cx, rr = x + (i - 3) * w / 7.0 + r.rand() * 4, w * (.10 + .09 * r.rand()) * (1.25 - abs(i - 3) * .22)
        m |= ((XX - cx) ** 2 + ((YY - (y - rr * .35)) * 1.25) ** 2) < rr * rr
    m &= YY <= y
    p.put(m, np.array(c[1]))
    up = m & ~np.roll(m, 2, 0)
    p.put(up, np.array(c[0]))
    lo = m & (YY > y - 3)
    p.put(lo, np.array(c[2]))


def grass(p, h, cols, seed, tufts=260):
    """Ön zemin: tonlu çim, uçlarda otlar."""
    n = noise2(seed, 9, sy=5) * .6 + noise2(seed + 1, 3, sy=2) * .4
    m = YY >= h[None, :]
    d = np.clip((YY - h[None, :]) / 60.0, 0, 1)
    p.put(m, ramp(np.clip(d * .75 + (n - .5) * .55 + .1, 0, 1), cols))
    r = np.random.RandomState(seed)
    for x in range(W):
        for k in range(int(r.randint(0, 4))):
            if 0 <= h[x] - k < H:
                p.a[h[x] - k, x] = cols[0] if k else cols[1]
    for _ in range(tufts):
        x = r.randint(2, W - 2)
        y = r.randint(min(H - 3, h[x] + 3), H)
        for dx, k in ((0, 4), (-1, 2), (1, 3)):
            for q in range(k):
                if 0 <= y - q < H:
                    p.a[y - q, x + dx] = cols[0] if q > k - 3 else cols[1]


def water(p, y0, y1, cols, src=None, seed=3, amt=.55, mask=None):
    """Su: gökyüzünün yansıması, yatay parıltılar."""
    m = (YY >= y0) & (YY < y1)
    if mask is not None:
        m &= mask
    d = (YY - y0) / float(max(1, y1 - y0))
    base = ramp(np.clip(d, 0, 1), cols)
    if src is not None:
        yy = np.clip(2 * y0 - YY - 1 - ((YY - y0) * .25).astype(int), 0, H - 1)
        wob = (np.sin(YY * 1.9 + noise2(seed, 30) * 9) * (1 + (YY - y0) * .05)).astype(int)
        ref = src[yy, np.clip(XX + wob, 0, W - 1)]
        base = base * (1 - amt) + ref * amt
    p.put(m, base)
    n = noise2(seed + 4, 13, sy=2)
    k = m & (n > .80 - d * .06)
    p.a[k] = p.a[k] * .55 + np.array(cols[0]) * .45


# ====================================================================== 1. gün doğumu: orman ve göl
def dawn():
    p = Pic()
    p.a[:] = ramp(np.clip(YY / 128.0, 0, 1), [(74, 78, 150), (104, 92, 168), (148, 106, 176), (204, 122, 160), (244, 148, 128), (252, 184, 116), (255, 218, 142), (255, 238, 180)])
    cx, cy = 116, 96
    p.glow(cx, cy, 120, (70, 44, 6))
    d = np.hypot(XX - cx, YY - cy)
    p.put(d < 19, np.array((255, 236, 170)))
    p.put(d < 15, np.array((255, 250, 220)))
    for i, (x, y, w) in enumerate(((52, 44, 84), (210, 30, 70), (400, 52, 104), (486, 26, 60), (300, 62, 60))):
        cloud(p, x, y, w, ((255, 214, 176), (244, 158, 148), (196, 116, 156)), 40 + i)
    mountain(p, 11, 128, 78, 66, ((178, 130, 168), (134, 104, 158), (112, 90, 148)), ((255, 226, 196), (206, 164, 190)), gap=(116, 52, .8))
    mountain(p, 23, 134, 46, 44, ((126, 104, 146), (92, 84, 134), (78, 74, 124)), gap=(116, 44, .6))
    forest(p, 31, 134, 12, 60, 130, 14, 25, ((84, 112, 118), (56, 86, 104), (44, 70, 94), (50, 46, 70)))
    sky = p.a.copy()
    water(p, 136, H, [(255, 214, 150), (226, 150, 140), (150, 110, 156), (88, 88, 150), (58, 70, 128)], sky, 5, .62)
    for y in range(138, 196):
        w = 3 + (y - 138) * .34
        k = (np.abs(XX[y] - cx - 3 * math.sin(y * 1.3)) < w * (.5 + .5 * ((y * 7) % 5) / 4)) & (y % 2 == 0)
        p.a[y, k] = p.a[y, k] * .35 + np.array((255, 238, 180)) * .65
    left = np.clip(176 + (np.arange(W) - 0) * .16 + noise(8, W, 26) * 12, 0, 400)
    right = np.clip(172 + (W - np.arange(W)) * .15 + noise(9, W, 30) * 12, 0, 400)
    bank = np.minimum(left, right).astype(int)
    bank = np.minimum(bank, H + 6)
    grass(p, np.minimum(bank, H - 1) + (bank >= H) * 9, [(168, 200, 84), (104, 158, 70), (66, 122, 66), (42, 92, 62), (30, 68, 56)], 14)
    warm = (120, 70, 90)
    for n, x, y, f in (("tree", 24, 190, 0), ("tree", 66, 200, 1), ("tree", 486, 184, 0), ("tree", 448, 200, 1), ("tree", 508, 206, 0), ("boulder", 410, 203, 0),
                       ("deer_0", 388, 199, 1), ("bush_berries", 112, 208, 0), ("fern", 92, 212, 0), ("flower_red", 428, 212, 0), ("flower_yellow", 140, 214, 0)):
        p.img(n, x, y, bool(f), tint=warm, amt=.10)
    p.img("tree", 2, 214, k=1, tint=warm, amt=.16)
    return p


# ====================================================================== 2. gece kampı
def night():
    p = Pic()
    v = np.clip(YY / 150.0, 0, 1)
    p.a[:] = ramp(v, [(12, 14, 40), (16, 22, 58), (22, 34, 78), (30, 52, 100), (42, 78, 122), (64, 108, 138)])
    band = np.exp(-((YY - (96 - XX * .15)) / 26.0) ** 2) * noise2(3, 24, sy=14)
    p.a += (np.floor(np.clip(band * 1.7, 0, 1) * 5 + .5 + DITH * .8) / 5.0)[..., None] * np.array((44, 36, 74))
    r = np.random.RandomState(4)
    for _ in range(330):
        x, y = r.randint(0, W), int(140 * r.rand() ** 1.2)
        c = [(255, 255, 255), (190, 214, 255), (255, 232, 190)][r.randint(3)]
        k = .35 + .65 * r.rand()
        p.a[y, x] = p.a[y, x] * (1 - k) + np.array(c) * k
        if r.rand() < .07 and 1 < x < W - 2 and y > 1:
            for a, b in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                p.a[y + a, x + b] = p.a[y + a, x + b] * .5 + np.array(c) * .5
    mx, my = 418, 40
    p.glow(mx, my, 70, (40, 50, 70))
    d = np.hypot(XX - mx, YY - my)
    p.put(d < 17, np.array((236, 240, 232)))
    p.put((d < 17) & (np.hypot(XX - mx + 5, YY - my + 4) > 16.5), np.array((198, 208, 222)))
    for a, b, q in ((-4, -3, 3.4), (5, 4, 2.6), (3, -8, 2), (-7, 6, 2)):
        p.put(np.hypot(XX - mx - a, YY - my - b) < q, np.array((206, 214, 220)))
    mountain(p, 52, 146, 70, 70, ((52, 74, 116), (36, 54, 96), (30, 46, 86)), ((150, 176, 208), (92, 118, 164)), 1)
    forest(p, 61, 150, 12, 50, 110, 18, 34, ((34, 70, 86), (22, 50, 72), (16, 38, 60), (20, 26, 44)))
    forest(p, 71, 168, 10, 70, 42, 34, 58, ((26, 60, 66), (16, 42, 54), (12, 30, 44), (22, 22, 36)))
    g = (176 - noise(77, W, 60) * 8).astype(int)
    grass(p, g, [(70, 122, 78), (42, 88, 70), (28, 64, 60), (20, 46, 52), (14, 32, 42)], 15, 200)
    dark = (14, 24, 52)
    for n, x, y, f in (("tree", 18, 196, 0), ("tree", 500, 192, 1), ("tree", 470, 208, 0), ("tree", 52, 210, 1)):
        p.img(n, x, y, bool(f), tint=dark, amt=.58)
    # çadır
    tx, ty = 352, 204
    for y in range(34):
        for x in range(-26, 27):
            if abs(x) <= y * .76 + .5:
                c = (206, 128, 74) if x < 0 else (150, 84, 62)
                if abs(abs(x) - y * .76) < 1.3:
                    c = (92, 50, 50)
                if x > -4 - y * .06 and abs(x - 2) < (y - 9) * .3:
                    c = (58, 32, 44) if x < 2 + (y - 9) * .2 else (110, 62, 54)
                if (x + y) % 11 == 0 and x < -5:
                    c = (226, 156, 92)
                p.a[ty - 34 + y, tx + x] = c
    fx, fy = 412, 206
    p.img("log" if os.path.exists(os.path.join(ROOT, "assets/packs/yenitarz/log.png")) else "boulder", 446, 210, tint=dark, amt=.3)
    p.glow(fx, fy - 8, 96, (150, 74, 20), .9, .62)
    p.img("campfire_lit", fx, fy + 3)
    for i in range(16):
        x, y = fx + int(r.randint(-9, 10) * (1 + i * .08)), fy - 26 - i * 4 + r.randint(-2, 3)
        if 0 <= y < H:
            p.a[y, x] = (255, 206 - i * 6, 96)
    p.img("chest", 312, 211, tint=(120, 60, 40), amt=.12)
    for i in range(46):                                                     # ateş böcekleri
        x, y = r.randint(0, 250), r.randint(150, 212)
        if r.rand() < .7:
            p.a[y, x] = (214, 246, 130)
            if x + 1 < W:
                p.a[y, x + 1] = p.a[y, x + 1] * .5 + np.array((120, 160, 80)) * .5
    adam(p, 390, 210, tint=(90, 44, 30), amt=.18)
    p.img("fox_0", 150, 210, tint=dark, amt=.35)
    return p


# ====================================================================== 3. yüzey ve maden kesiti
def cut():
    p = Pic()
    p.a[:] = ramp(np.clip(YY / 76.0, 0, 1), [(70, 150, 220), (104, 180, 234), (150, 208, 242), (200, 232, 246)])
    for i, (x, y, w) in enumerate(((70, 26, 80), (236, 18, 70), (430, 30, 100))):
        cloud(p, x, y, w, ((255, 255, 255), (232, 242, 250), (184, 210, 232)), 60 + i)
    mountain(p, 83, 74, 40, 60, ((150, 184, 206), (116, 154, 188), (104, 142, 178)), ((250, 252, 255), (200, 220, 236)))
    forest(p, 91, 72, 8, 60, 100, 9, 18, ((84, 148, 96), (58, 118, 88), (46, 98, 80), (60, 60, 60)))
    g = (72 - noise(95, W, 80) * 7 + 3 * np.sin(np.arange(W) / 30.0)).astype(int)
    n = noise2(17, 8, sy=6) * .6 + noise2(18, 3) * .4
    dep = (YY - g[None, :])
    soil = dep >= 0
    p.put(soil, ramp(np.clip((n - .2) * 1.3, 0, 1), [(112, 72, 50), (132, 86, 58), (152, 102, 68)]))
    wob = noise(19, W, 22) * 9
    st1 = dep > 26 + wob
    p.put(st1, ramp(np.clip((n - .2) * 1.3, 0, 1), [(78, 80, 104), (96, 98, 122), (116, 118, 140)]))
    st2 = dep > 78 + noise(20, W, 28) * 12
    p.put(st2, ramp(np.clip((n - .2) * 1.3, 0, 1), [(48, 46, 76), (62, 58, 92), (76, 70, 108)]))
    st3 = dep > 118 + noise(21, W, 24) * 9
    p.put(st3, ramp(np.clip((n - .2) * 1.3, 0, 1), [(58, 32, 46), (78, 42, 52), (98, 54, 56)]))
    cr = noise2(23, 11, sy=9)
    seam = (np.abs(cr - .5) < .022) & st1
    p.a[seam] = p.a[seam] * .66
    p.put((dep >= 0) & (dep < 5 + noise(24, W, 5) * 4), np.array((86, 160, 64)))
    p.put((dep >= 0) & (dep < 2), np.array((142, 206, 84)))

    def cave(cx, cy, rx, ry, seed, c0, c1):
        a = np.arctan2(YY - cy, XX - cx)
        k = noise(seed, 720, 40)
        w = 1 + (k[((a + math.pi) / (2 * math.pi) * 719).astype(int)] - .5) * .35 * np.minimum(1, np.minimum(a + math.pi, math.pi - a) * 3)
        d = np.sqrt(((XX - cx) / float(rx)) ** 2 + ((YY - cy) / float(ry)) ** 2) / w
        m = d < 1
        p.put(m, ramp(np.clip(d * .9 + (noise2(seed + 1, 9) - .5) * .4, 0, 1), [c1, c0, tuple(int(v * .62) for v in c0)]))
        e = m & (d > .93)
        p.a[e] = p.a[e] * .5
        rim = (d >= 1) & (d < 1.06)
        p.a[rim] = np.minimum(255, p.a[rim] * 1.28)
        return m
    c1 = cave(86, 124, 76, 25, 31, (34, 32, 54), (52, 50, 78))
    c2 = cave(436, 118, 72, 24, 33, (30, 34, 56), (46, 56, 84))
    c3 = cave(420, 186, 92, 24, 35, (46, 22, 40), (92, 40, 40))
    c4 = cave(70, 190, 72, 20, 37, (26, 24, 52), (44, 40, 88))
    shaft = (np.abs(XX - 124) < 7) & (YY > 66) & (YY < 112)                    # kuyu ve merdiven
    p.put(shaft, np.array((40, 32, 44)))
    for y in range(64, 146):
        for x in (120, 128):
            p.a[y, x] = (166, 112, 66)
        if y % 5 == 0:
            p.a[y, 120:129] = (196, 140, 82)
    fl = {}
    for m, y0, k in ((c1, 140, "a"), (c2, 134, "b"), (c4, 202, "d")):
        q = m & (YY > y0)
        p.put(q, ramp(np.clip((n - .2) * 1.2, 0, 1), [(74, 74, 100), (92, 92, 120), (112, 112, 140)]) * (1 if k != "d" else .8))
        p.a[y0, m[y0]] = (142, 142, 168)
        fl[k] = y0 + 1
    lava = c3 & (YY > 194)
    p.put(lava, ramp(np.clip((YY - 194) / 16.0 + (n - .5) * .5, 0, 1), [(255, 232, 120), (255, 176, 60), (240, 108, 40), (196, 60, 40)]))
    p.glow(420, 200, 88, (120, 46, 8), .7, .42)
    for x in range(14, 160):                                                  # raylar
        if c1[138, x]:
            p.a[139, x] = (190, 196, 214)
            if x % 6 < 3:
                p.a[141, x] = (134, 88, 58)
    light = np.array
    p.glow(66, 126, 46, (96, 66, 20), .9, .7)
    p.img("minecart", 38, 142)
    p.img("ore_gold_ore_stone", 154, 145)
    p.img("torch" if os.path.exists(os.path.join(ROOT, "assets/packs/yenitarz/torch.png")) else "campfire_lit", 96, 141)
    adam(p, 70, 141)
    p.glow(456, 122, 40, (30, 60, 96), .8, .7)
    p.img("crystal_cluster", 470, 137)
    p.img("ore_diamond_stone", 398, 137)
    p.img("bat_0", 430, 114)
    p.img("chest", 440, 136)
    p.glow(60, 192, 44, (54, 34, 96), .8, .5)
    p.img("ore_amethyst_stone", 34, 205)
    p.img("mushroom_purple", 66, 204)
    p.img("mushroom", 84, 204)
    p.img("ore_starstone_stone", 112, 205)
    r = np.random.RandomState(9)
    for i in range(120):                                                      # taştaki maden taneleri
        x, y = r.randint(3, W - 4), r.randint(104, H - 3)
        if (c1 | c2 | c3 | c4)[y - 2:y + 3, x - 3:x + 4].any() or not st1[y, x]:
            continue
        c = [(232, 186, 80), (226, 134, 84), (110, 214, 232), (206, 120, 232), (120, 226, 150)][r.randint(5)]
        for a, b in ((0, 0), (0, 1), (1, 0), (1, 2), (2, 1)):
            p.a[y + a - 1, x + b - 1] = np.array(c) * (1 if (a + b) % 2 == 0 else .7)
    for n_, x, f in (("tree", 26, 0), ("tree", 62, 1), ("tree", 494, 0), ("tree", 452, 1), ("bush_berries", 160, 0), ("deer_0", 416, 1), ("boulder", 382, 0),
                     ("flower_red", 96, 0), ("flower_yellow", 478, 0), ("tree", 344, 0), ("tree", 184, 0)):
        p.img(n_, x, int(g[x]) + 4, bool(f))
    return p


def adam(p, x, by, flip=False, tint=None, amt=0.0):
    """Oyunun kendi karakteri (yandan)."""
    p.img("player_right_0", x, by, flip, tint=tint, amt=amt)


# ====================================================================== 4. deniz kıyısı ve uzakta tapınak
def coast():
    p = Pic()
    p.a[:] = ramp(np.clip(YY / 108.0, 0, 1), [(38, 122, 206), (62, 152, 224), (98, 184, 236), (146, 212, 242), (198, 234, 240), (244, 244, 214)])
    p.glow(300, 104, 150, (40, 32, 10), .8)
    for i, (x, y, w) in enumerate(((60, 40, 110), (190, 24, 60), (446, 34, 96), (330, 58, 70), (510, 66, 70))):
        cloud(p, x, y, w, ((255, 255, 255), (236, 246, 250), (180, 214, 236)), 80 + i)
    hz = 110
    sky = p.a.copy()
    water(p, hz, H, [(150, 230, 226), (84, 200, 214), (48, 164, 202), (32, 128, 188), (26, 100, 168)][::-1], sky, 7, .18)
    d = (YY - hz) / float(H - hz)
    n = noise2(41, 26, sy=3)
    k = (YY > hz) & (np.abs(n - .5) < .018 + d * .02)
    p.a[k] = p.a[k] * .4 + np.array((220, 250, 248)) * .6
    # uzakta ada ve tapınak
    ix = 398
    prof = np.clip(1 - ((np.arange(W) - ix) / 74.0) ** 2, 0, 1) ** .6
    top = (hz + 4 - prof * (30 + noise(43, W, 9) * 9)).astype(int)
    isl = (YY >= top[None, :]) & (YY < hz + 5) & (prof[None, :] > 0)
    nn = noise2(44, 6, sy=9)
    p.put(isl, ramp(np.clip(nn * 1.2 - .1, 0, 1), [(116, 112, 140), (146, 142, 164), (180, 172, 182)]))
    p.put(isl & (YY < top[None, :] + 6 + noise(45, W, 4) * 6), np.array((92, 160, 98)))
    p.put(isl & (YY < top[None, :] + 2), np.array((150, 206, 112)))
    p.put((YY >= hz + 3) & (YY < hz + 6) & (prof[None, :] > 0), np.array((232, 250, 246)))
    ty = int(top[ix]) + 3
    A, B, C, D = (238, 226, 196), (206, 188, 164), (162, 142, 138), (110, 92, 108)

    def box(x0, x1, y0, y1, c):
        p.a[y0:y1, x0:x1] = c
    box(ix - 34, ix + 35, ty - 4, ty + 2, B)
    box(ix - 34, ix + 35, ty - 4, ty - 3, A)
    box(ix - 29, ix + 30, ty - 8, ty - 4, C)
    box(ix - 29, ix + 30, ty - 8, ty - 7, A)
    box(ix - 25, ix + 26, ty - 32, ty - 8, D)
    for x in range(ix - 25, ix + 26, 10):
        box(x - 1, x + 4, ty - 30, ty - 8, B)
        box(x - 1, x + 1, ty - 30, ty - 8, A)
        box(x - 2, x + 5, ty - 32, ty - 30, A)
    box(ix - 4, ix + 5, ty - 24, ty - 8, (54, 40, 66))
    box(ix - 30, ix + 31, ty - 37, ty - 32, B)
    box(ix - 30, ix + 31, ty - 37, ty - 36, A)
    for y in range(13):
        w = int(30 - y * 2.3)
        box(ix - w, ix + w + 1, ty - 38 - y, ty - 37 - y, C if y % 4 == 3 else B)
        p.a[ty - 38 - y, ix - w] = A
    box(ix - 3, ix + 4, ty - 45, ty - 41, (88, 214, 208))
    for x, h in ((330, 12), (344, 15), (352, 10), (446, 14), (458, 10), (438, 9)):
        pine(p, x, int(top[x]) + 3, h, ((120, 184, 104), (76, 146, 92), (52, 112, 84), (90, 70, 60)))
    # yelkenli
    sx, sy = 112, 130
    for y in range(24):
        w = int(y * .62)
        p.a[sy - 30 + y, sx + 1:sx + 2 + w] = (250, 244, 226) if y % 6 else (214, 90, 74)
        w2 = int(y * .42)
        p.a[sy - 30 + y, sx - 1 - w2:sx - 1] = (232, 222, 204)
    p.a[sy - 32:sy, sx - 1:sx + 1] = (112, 74, 54)
    for y in range(6):
        p.a[sy - 5 + y, sx - 15 + y:sx + 17 - y] = (150, 92, 58) if y else (206, 140, 86)
    p.a[sy + 1, sx - 14:sx + 16] = (232, 250, 246)
    r = np.random.RandomState(12)
    for x, y in ((250, 34), (262, 40), (238, 42), (120, 62), (132, 58)):          # martılar
        for a, b in ((0, -3), (-1, -2), (-1, -1), (0, 0), (-1, 1), (-1, 2), (0, 3)):
            p.a[y + a, x + b] = (250, 252, 255)
    # kumsal
    xs = np.arange(W)
    left = 158 + xs * .24 + noise(51, W, 40) * 14
    right = 176 + (W - xs) * .22 + noise(52, W, 36) * 12
    b = np.minimum(left, right)
    wet = YY >= b[None, :] - 5 + noise(53, W, 12)[None, :] * 4
    p.put(wet, np.array((176, 236, 226)))
    foam = (YY >= b[None, :] - 2) & (YY < b[None, :] + 1.5)
    p.put(YY >= b[None, :] + 1, np.array((206, 170, 124)))
    p.put(foam, np.array((250, 255, 252)))
    q = noise2(55, 8, sy=4) * .6 + noise2(56, 2) * .4
    p.put(YY >= b[None, :] + 6, ramp(np.clip(q * 1.3 - .15, 0, 1), [(222, 186, 130), (238, 208, 150), (250, 228, 176)]))
    for n_, x, y, f in (("palm", 28, 198, 0), ("palm", 98, 193, 1), ("palm", 142, 208, 0), ("palm", 488, 190, 1), ("palm", 452, 204, 0), ("boulder", 176, 213, 0), ("rock", 414, 212, 0),
                        ("chest", 392, 214, 0)):
        p.img(n_, x, y, bool(f))
    for _ in range(26):
        x, y = r.randint(0, W), r.randint(180, H - 1)
        if y > b[x] + 9:
            p.a[y, x] = [(255, 250, 236), (240, 150, 130), (200, 150, 110)][r.randint(3)]
    return p


if __name__ == "__main__":
    out = sys.argv[1]
    for i, f in enumerate((dawn, night, cut, coast)):
        if len(sys.argv) < 3 or str(i + 1) in sys.argv[2]:
            f().save("menu44_%d.png" % (i + 1), out)
