"""v1.0.0.3.8 Yeni Tarz ağaç çizimleri (onaylı kaya/maden tarzı: 4 tonlu palet, ışık sol üstten, koyu mor dış çizgi)."""
import math, os, random, sys
from PIL import Image

OUT = (38, 26, 38, 255)
SHADOW = (20, 30, 16, 70)


class C:
    def __init__(s, W, H):
        s.W, s.H = W, H
        s.im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        s.px = s.im.load()

    def p(s, x, y, c):
        x, y = int(x), int(y)
        if 0 <= x < s.W and 0 <= y < s.H:
            s.px[x, y] = tuple(c[:3]) + ((c[3],) if len(c) > 3 else (255,))

    def has(s, x, y):
        return 0 <= x < s.W and 0 <= y < s.H and s.px[x, y][3] > 200


def outline(im):
    w, h = im.size
    px = im.load()
    o = im.copy()
    op = o.load()
    for y in range(h):
        for x in range(w):
            if px[x, y][3] < 200 and any(0 <= x + dx < w and 0 <= y + dy < h and px[x + dx, y + dy][3] > 200
                                         for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                op[x, y] = OUT
    return o


def shadow(c, cx, yb, rx, ry=2.2):
    for y in range(int(yb - ry), int(yb + ry) + 1):
        for x in range(int(cx - rx), int(cx + rx) + 1):
            if ((x - cx) / rx) ** 2 + ((y - yb) / ry) ** 2 <= 1 and not c.has(x, y):
                c.p(x, y, SHADOW)


BARK = [(58, 36, 28), (92, 58, 38), (128, 84, 52), (164, 116, 74)]
GREY_BARK = [(62, 56, 58), (92, 84, 86), (126, 116, 114), (160, 150, 144)]


def trunk(c, cx, yb, ytop, w, pal=BARK, seed=1, flare=True):
    r = random.Random(seed)
    for y in range(ytop, yb + 1):
        ww = w + (2 if flare and y >= yb - 1 else (1 if flare and y >= yb - 3 else 0))
        x0 = int(round(cx - ww / 2.0))
        for i in range(ww):
            t = i / max(1, ww - 1)
            col = pal[3] if t < 0.2 else pal[2] if t < 0.5 else pal[1] if t < 0.85 else pal[0]
            if r.random() < 0.12 and 0.2 < t < 0.9:
                col = pal[0]
            c.p(x0 + i, y, col)


def canopy(c, blobs, pal, seed=1, speck=0.1, light=(-0.55, -0.8)):
    """blobs: (cx, cy, r). Tek parça taç: her piksel en yakın kümenin ışığıyla boyanır."""
    r = random.Random(seed)
    lx, ly = light
    pts = {}
    for (bx, by, rr) in blobs:
        for y in range(int(by - rr - 1), int(by + rr) + 2):
            for x in range(int(bx - rr - 1), int(bx + rr) + 2):
                d = math.hypot(x - bx, y - by) / rr
                if d <= 1.0:
                    # kümenin kendi ışığı (yuvarlak hacim hissi)
                    t = ((x - bx) / rr * lx + (y - by) / rr * ly)
                    shade = 0.5 - t * 0.55 + d * 0.25
                    if (x, y) not in pts or pts[(x, y)][0] > d:
                        pts[(x, y)] = (d, shade)
    for (x, y), (d, shade) in pts.items():
        v = shade + (r.random() - 0.5) * speck * 2
        col = pal[4] if v < 0.12 else pal[3] if v < 0.38 else pal[2] if v < 0.62 else pal[1] if v < 0.86 else pal[0]
        c.p(x, y, col)
    # yaprak dokusu: küçük açık kıvrımlar ve koyu boşluklar
    for (x, y), (d, shade) in pts.items():
        if r.random() < 0.05 and d < 0.8:
            c.p(x, y, pal[0])
            if (x + 1, y) in pts:
                c.p(x + 1, y, pal[1])
        elif r.random() < 0.035 and shade < 0.5:
            c.p(x, y, pal[4])


LEAF = [(24, 62, 34), (40, 94, 44), (66, 134, 56), (104, 176, 72), (160, 214, 104)]
OAKL = [(22, 54, 30), (36, 82, 40), (58, 118, 50), (92, 158, 64), (140, 196, 92)]
JUNG = [(14, 54, 36), (24, 86, 50), (40, 122, 64), (70, 162, 82), (124, 206, 112)]
SWMP = [(30, 46, 30), (48, 70, 42), (72, 98, 56), (104, 128, 74), (150, 170, 104)]
BIRCH = [(120, 84, 14), (170, 124, 24), (214, 168, 40), (240, 206, 80), (255, 236, 150)]
MAPLE_O = [(110, 40, 14), (164, 70, 24), (214, 112, 34), (240, 158, 56), (255, 206, 110)]
MAPLE_R = [(90, 18, 22), (140, 30, 32), (190, 52, 44), (226, 92, 66), (250, 150, 112)]
PINE = [(16, 46, 40), (24, 70, 54), (38, 100, 70), (60, 132, 86), (110, 176, 118)]
PALMF = [(30, 80, 30), (46, 116, 40), (74, 156, 56), (122, 196, 82), (176, 230, 120)]


def tree():
    c = C(26, 38)
    shadow(c, 12.5, 35.5, 9)
    trunk(c, 12.5, 36, 20, 4, seed=3)
    canopy(c, [(12.5, 12, 9), (7, 15, 5.5), (18, 15, 5.5), (12.5, 7, 6)], LEAF, seed=2)
    return outline(c.im)


def oak():
    c = C(30, 42)
    shadow(c, 14.5, 39.5, 11)
    trunk(c, 14.5, 40, 22, 6, seed=5)
    # dallar tacın altından görünür
    for i in range(4):
        c.p(11 - i, 24 - i, BARK[1]); c.p(18 + i, 24 - i, BARK[0])
    canopy(c, [(14.5, 13, 10), (6.5, 17, 6), (22.5, 17, 6), (9, 8, 6), (20, 8, 6), (14.5, 21, 6)], OAKL, seed=4)
    return outline(c.im)


def dead_tree():
    c = C(22, 34)
    shadow(c, 10.5, 31.5, 7)
    trunk(c, 10.5, 32, 9, 4, pal=GREY_BARK, seed=7)
    c.p(10, 24, GREY_BARK[0]); c.p(10, 25, GREY_BARK[0])            # kovuk
    im = outline(c.im)
    c.im = im
    c.px = im.load()
    # ince kuru dallar dış çizgisiz, 1 piksel; üst kenar açık, alt kenar koyu
    LINES = [((8, 19), (-1, -1), 8), ((3, 14), (0, -1), 4), ((5, 16), (-1, 0), 2),
             ((13, 16), (1, -1), 8), ((18, 11), (0, -1), 4), ((16, 13), (1, 0), 2),
             ((9, 8), (-1, -1), 5), ((12, 8), (1, -1), 6), ((10, 8), (0, -1), 7), ((7, 6), (0, -1), 3),
             ((13, 24), (1, -1), 4), ((8, 25), (-1, -1), 3)]
    for (x, y), (dx, dy), n in LINES:
        for i in range(n):
            c.p(x, y, (48, 40, 46) if i < n - 2 else GREY_BARK[0])
            x += dx
            y += dy
    return c.im


def palm():
    c = C(32, 42)
    shadow(c, 14, 39.5, 8)
    # kıvrık, halkalı gövde
    for y in range(14, 40):
        off = int(round(math.sin((y - 14) / 26.0 * 1.6) * 3))
        for i in range(3):
            col = BARK[3] if i == 0 else BARK[2] if i == 1 else BARK[0]
            if (y % 3) == 0:
                col = BARK[1] if i < 2 else BARK[0]
            c.p(13 + off + i, y, col)
    hx, hy = 15, 12
    r = random.Random(9)
    for ang, ln in ((-170, 13), (-140, 12), (-100, 9), (-60, 11), (-25, 13), (5, 12), (160, 11), (35, 9)):
        a = math.radians(ang)
        for i in range(ln):
            droop = (i / ln) ** 2 * 6
            x = hx + math.cos(a) * i
            y = hy + math.sin(a) * i * 0.55 + droop
            col = PALMF[3] if i < ln * 0.4 else PALMF[2] if i < ln * 0.75 else PALMF[1]
            c.p(x, y, col)
            c.p(x, y + 1, PALMF[1] if i < ln - 1 else PALMF[0])
            if i % 2 and i < ln - 2:
                c.p(x, y + 2, PALMF[0])
    for (x, y) in ((14, 13), (16, 14), (15, 15)):                  # hindistancevizi
        c.p(x, y, (110, 70, 36)); c.p(x + 1, y, (80, 50, 26))
    return outline(c.im)


def swamp_tree():
    c = C(28, 40)
    shadow(c, 13.5, 37.5, 10)
    trunk(c, 13.5, 38, 20, 5, seed=11)
    for x in (9, 18):                                             # kök ayakları
        c.p(x, 37, BARK[1]); c.p(x, 38, BARK[0])
    canopy(c, [(13.5, 13, 10), (6.5, 16, 5.5), (20.5, 16, 5.5), (13.5, 7, 6)], SWMP, seed=6)
    r = random.Random(12)
    for x in (5, 8, 12, 16, 19, 22):                              # sarkan yosun
        y0 = 18 + r.randrange(0, 3)
        for i in range(r.randrange(4, 8)):
            if not c.has(x, y0 + i) or i == 0:
                c.p(x, y0 + i, (110, 132, 70) if i % 2 else (84, 106, 56))
    return outline(c.im)


def jungle_tree():
    c = C(30, 44)
    shadow(c, 14.5, 41.5, 11)
    trunk(c, 14.5, 42, 22, 5, seed=13)
    for i in range(10):                                           # sarmaşık
        c.p(13 + (i % 3 == 0), 24 + i * 2, JUNG[2]); c.p(15, 25 + i * 2, JUNG[1])
    canopy(c, [(14.5, 14, 11), (5.5, 18, 6), (23.5, 18, 6), (9, 8, 6.5), (20, 8, 6.5), (14.5, 22, 6)], JUNG, seed=8)
    r = random.Random(14)
    for _ in range(5):                                            # meyve / çiçek noktası
        x, y = r.randrange(6, 24), r.randrange(8, 22)
        if c.has(x, y):
            c.p(x, y, (240, 120, 60)); c.p(x + 1, y, (200, 80, 40))
    return outline(c.im)


def banana_tree():
    c = C(26, 34)
    shadow(c, 13, 31.5, 7)
    for y in range(13, 32):                                       # yeşilimsi gövde
        for i, col in enumerate(((150, 170, 80), (112, 136, 60), (76, 96, 44))):
            c.p(12 + i, y, col if y % 4 else (96, 116, 52))
    hx, hy = 13, 11
    for ang, ln in ((-175, 12), (-140, 10), (-95, 8), (-50, 10), (-8, 12), (200, 9), (20, 9)):
        a = math.radians(ang)
        for i in range(ln):
            droop = (i / ln) ** 2 * 5
            x = hx + math.cos(a) * i
            y = hy + math.sin(a) * i * 0.5 + droop
            c.p(x, y, PALMF[4] if i < 3 else PALMF[3])
            c.p(x, y + 1, PALMF[2])
            c.p(x, y + 2, PALMF[1] if i < ln - 2 else PALMF[0])
    for (x, y) in ((12, 14), (14, 14), (13, 15), (12, 16), (14, 16), (13, 17)):   # muz salkımı
        c.p(x, y, (250, 220, 70))
        c.p(x + 1, y, (210, 170, 40))
    return outline(c.im)


def pine(snow=False, small=False):
    W, H = (18, 28) if small else (22, 40)
    c = C(W, H)
    cx = W / 2.0 - 0.5
    shadow(c, cx, H - 2.5, W / 2.0 - 2)
    trunk(c, cx, H - 2, H - 7, 3 if not small else 2, seed=17, flare=False)
    rows = H - 6
    top = 1
    for y in range(top, top + rows):
        k = (y - top) / float(rows)
        tier = ((y - top) % (rows // 3 + 1)) / float(rows // 3 + 1)
        half = (1.5 + k * (W / 2.0 - 1.5)) * (0.65 + tier * 0.45)
        for x in range(int(cx - half), int(cx + half) + 2):
            t = (x - cx) / max(1.0, half)
            col = PINE[3] if t < -0.45 else PINE[2] if t < 0.1 else PINE[1] if t < 0.6 else PINE[0]
            if tier > 0.85 and x % 2:
                col = PINE[0]
            if snow and tier < 0.3 and t < 0.4:
                col = (236, 242, 252) if tier < 0.15 else (200, 214, 236)
            c.p(x, y, col)
    return outline(c.im)


def round_tree(W, H, pal, seed):
    c = C(W, H)
    cx = W / 2.0 - 0.5
    shadow(c, cx, H - 2.5, W / 2.0 - 3)
    trunk(c, cx, H - 2, int(H * 0.52), 4, pal=GREY_BARK if pal is BIRCH else BARK, seed=seed)
    if pal is BIRCH:                                              # huşun beyaz kabuğu
        for y in range(int(H * 0.52), H - 1):
            for i in range(4):
                c.p(int(cx) - 2 + i, y, (236, 232, 222) if i < 2 else (196, 190, 180))
            if y % 3 == 0:
                c.p(int(cx) - 1, y, (40, 36, 36))
    rr = W / 2.0 - 2.5
    canopy(c, [(cx, rr + 2, rr), (cx - rr * 0.6, rr + 5, rr * 0.6), (cx + rr * 0.6, rr + 5, rr * 0.6),
               (cx, rr * 0.7, rr * 0.7)], pal, seed=seed)
    return outline(c.im)


BEECH = [(30, 70, 30), (50, 104, 40), (82, 146, 52), (124, 186, 70), (176, 222, 112)]


def beech():
    c = C(24, 42)
    shadow(c, 11.5, 39.5, 8)
    trunk(c, 11.5, 40, 22, 4, pal=GREY_BARK, seed=31)
    canopy(c, [(11.5, 12, 8.5), (11.5, 20, 7.5), (6.5, 14, 5), (16.5, 14, 5), (11.5, 6, 6)], BEECH, seed=32)
    return outline(c.im)


def fir_snow():
    c = C(26, 42)
    cx = 12.5
    shadow(c, cx, 39.5, 10)
    trunk(c, cx, 40, 34, 3, seed=33, flare=False)
    for tier, (y0, y1, w0, w1) in enumerate(((2, 12, 1.5, 6), (9, 21, 3, 9), (17, 30, 4, 11), (25, 36, 5, 12))):
        for y in range(y0, y1 + 1):
            k = (y - y0) / float(y1 - y0)
            half = w0 + (w1 - w0) * k
            for x in range(int(cx - half), int(cx + half) + 2):
                t = (x - cx) / max(1.0, half)
                col = PINE[3] if t < -0.45 else PINE[2] if t < 0.1 else PINE[1] if t < 0.6 else PINE[0]
                if k < 0.3 and t < 0.5:
                    col = (238, 244, 252) if k < 0.15 else (200, 214, 236)
                if y == y1 and x % 2:
                    col = PINE[0]
                c.p(x, y, col)
    return outline(c.im)


def giant_mushroom():
    c = C(30, 38)
    cx = 14.5
    shadow(c, cx, 35.5, 9)
    STEM = [(150, 140, 126), (196, 186, 168), (226, 218, 200), (246, 240, 226)]
    for y in range(18, 36):
        w = 6 if y < 33 else 8
        for i in range(w):
            t = i / (w - 1.0)
            c.p(int(cx - w / 2.0) + 1 + i, y, STEM[3] if t < 0.25 else STEM[2] if t < 0.6 else STEM[1] if t < 0.9 else STEM[0])
    for x in range(10, 20):                                        # etek
        c.p(x, 20, STEM[1])
    CAP = [(110, 24, 20), (160, 40, 30), (206, 64, 44), (236, 110, 70), (252, 170, 130)]
    for y in range(4, 20):
        for x in range(1, 29):
            dx = (x - cx) / 13.5
            dy = (y - 18) / 14.0
            if dx * dx + dy * dy <= 1 and y < 20:
                t = dx * 0.5 + dy * 0.8
                col = CAP[4] if t < -0.75 else CAP[3] if t < -0.35 else CAP[2] if t < 0.15 else CAP[1] if t < 0.5 else CAP[0]
                c.p(x, y, col)
    for x in range(3, 27):                                         # alt kenar gölgesi
        if c.has(x, 18):
            c.p(x, 19, CAP[0])
    for (x, y, big) in ((8, 8, 1), (15, 6, 1), (21, 9, 1), (5, 13, 0), (12, 12, 1), (19, 14, 0), (24, 14, 0)):
        c.p(x, y, (255, 250, 240)); c.p(x + 1, y, (236, 226, 214))
        if big:
            c.p(x, y + 1, (236, 226, 214)); c.p(x + 1, y + 1, (210, 196, 186))
    return outline(c.im)


def giant_oak():
    c = C(52, 52)
    shadow(c, 25.5, 49, 18, 3)
    trunk(c, 25.5, 50, 30, 9, seed=35)
    for i in range(6):                                             # kalın dallar
        c.p(21 - i, 33 - i, BARK[1]); c.p(21 - i, 34 - i, BARK[0])
        c.p(30 + i, 33 - i, BARK[0]); c.p(30 + i, 34 - i, BARK[0])
    for x in (16, 35):                                             # kökler
        for i in range(3):
            c.p(x + (i if x < 25 else -i), 49 - i, BARK[1])
    canopy(c, [(25.5, 18, 15), (11, 24, 9), (40, 24, 9), (16, 11, 10), (35, 11, 10), (25.5, 6, 8),
               (25.5, 27, 9)], OAKL, seed=36)
    r = random.Random(37)
    for _ in range(6):                                             # palamut
        x, y = r.randrange(8, 44), r.randrange(10, 30)
        if c.has(x, y):
            c.p(x, y, (176, 120, 50)); c.p(x, y + 1, (120, 80, 34))
    return outline(c.im)


def make(out):
    os.makedirs(out, exist_ok=True)
    res = {"tree": tree(), "oak": oak(), "dead_tree": dead_tree(), "palm": palm(), "swamp_tree": swamp_tree(),
           "jungle_tree": jungle_tree(), "banana_tree": banana_tree()}
    from PIL import Image as _I
    for k, (W, H, pal, sd) in {"birch_yellow": (22, 40, BIRCH, 21), "maple_orange": (26, 38, MAPLE_O, 22),
                               "maple_red": (26, 38, MAPLE_R, 23)}.items():
        res[k] = round_tree(W, H, pal, sd)
    res["pine_snow"] = pine(snow=True)
    res["small_pine"] = pine(small=True)
    res.update(beech=beech(), fir_snow=fir_snow(), giant_mushroom=giant_mushroom(), giant_oak=giant_oak())
    for k, im in res.items():
        im.save(os.path.join(out, k + ".png"))
    return res


if __name__ == "__main__":
    make(sys.argv[1])
