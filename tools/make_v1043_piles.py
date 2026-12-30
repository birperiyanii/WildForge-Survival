"""1.0.0.4.3 yerden toplanan yığınlar: küçük ve büyük boy, kayaların çizim tarzında (koyu dış çizgi, ışık sol üstten).
python tools/make_v1043_piles.py -> assets/packs/yenitarz/<ad>_pile[_big].png"""
import math
import os
import random
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = (38, 26, 38, 255)
SIZE = {False: (22, 15), True: (32, 22)}
# koyudan açığa 5 ton
PAL = {
    "dirt": [(66, 40, 26), (96, 60, 36), (128, 84, 50), (160, 110, 68), (190, 140, 92)],
    "sand": [(150, 108, 56), (192, 148, 82), (222, 184, 110), (242, 212, 142), (254, 236, 182)],
    "snow": [(120, 146, 190), (166, 190, 222), (208, 224, 244), (236, 244, 252), (255, 255, 255)],
    "ice": [(52, 110, 168), (88, 156, 208), (134, 200, 236), (184, 230, 250), (240, 252, 255)],
    "mud": [(36, 26, 24), (66, 50, 42), (100, 80, 64), (136, 114, 92), (190, 174, 150)],
    "clay": [(112, 58, 44), (154, 88, 66), (192, 120, 92), (222, 154, 122), (244, 192, 162)],
    "gravel": [(62, 60, 68), (98, 96, 104), (136, 134, 140), (172, 168, 170), (208, 204, 200)],
    "rust_dirt": [(74, 30, 18), (116, 50, 26), (158, 78, 38), (198, 112, 56), (228, 154, 88)],
    "shadow_dirt": [(22, 16, 38), (42, 30, 66), (66, 48, 98), (94, 72, 132), (136, 112, 178)],
    "stardust": [(44, 48, 110), (78, 88, 164), (124, 140, 210), (178, 192, 240), (238, 242, 255)],
    "root": [(48, 28, 18), (82, 50, 30), (122, 78, 46), (162, 110, 68), (202, 152, 102)],
    "wild_hive": [(120, 66, 18), (170, 104, 32), (214, 148, 52), (242, 192, 92), (255, 228, 150)],
    "resin": [(120, 42, 8), (176, 76, 14), (222, 120, 28), (250, 172, 62), (255, 226, 150)],
}


class Im:
    def __init__(self, w, h, seed):
        self.w, self.h = w, h
        self.g = {}
        self.r = random.Random(seed)

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.g[(int(x), int(y))] = c

    def fin(self):
        """Dış çizgi: biçimin hemen içindeki kenar pikselleri değil, çevresine koyu hat."""
        im = Image.new("RGBA", (self.w + 2, self.h + 2))
        for (x, y), c in self.g.items():
            im.putpixel((x + 1, y + 1), tuple(c[:3]) + (255,))
        src = im.copy()
        for y in range(im.height):
            for x in range(im.width):
                if src.getpixel((x, y))[3] == 0 and any(
                        0 <= x + a < im.width and 0 <= y + b < im.height and src.getpixel((x + a, y + b))[3]
                        for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                    im.putpixel((x, y), OUT)
        return im


def mound(m, P, tops, light=1.0, dith=0.0, rough=0.0):
    """tops: [(merkez, yarı genişlik, yükseklik, üs)] tepelerin birleşimi; ton eğime göre."""
    w, h = m.w, m.h
    top = []
    for x in range(w):
        t = 0
        for cx, hw, hh, e in tops:
            u = abs(x + .5 - cx) / hw
            if u < 1:
                t = max(t, hh * (1 - u ** e))
        top.append(t + (m.r.random() - .5) * rough if t > 1.2 else t)
    for x in range(w):
        t = top[x]
        if t < 0.8:
            continue
        y0 = h - int(round(t))
        sl = (top[min(w - 1, x + 2)] - top[max(0, x - 2)]) / 4          # >0: sola bakan yüz
        for y in range(y0, h):
            dep = (y - y0) / max(1, h)
            v = 2.1 + sl * 1.5 * light + 0.9 - dep * 3.0 - (x / w - .45) * 1.3
            if dith and (x + y) % 2:
                v += dith
            m.set(x, y, P[max(0, min(4, int(round(v))))])
    return top


def dirt(m, P, big):
    k = m.w / 20
    mound(m, P, [(9 * k, 9.5 * k, m.h * .95, 2.2), (15.5 * k, 5 * k, m.h * .55, 2)], .9, 0, .8)
    for _ in range(9 if not big else 20):                             # kesekler ve ufak taşlar
        x, y = m.r.randrange(2, m.w - 2), m.r.randrange(m.h // 3, m.h - 1)
        if (x, y) in m.g and (x, y - 1) in m.g:
            m.set(x, y, P[1]); m.set(x, y - 1, P[4] if m.r.random() < .5 else P[3])
    for x, y in ((5 * k, m.h * .62), (12.5 * k, m.h * .5)):
        m.set(x, y, (150, 148, 152)); m.set(x + 1, y, (112, 110, 116))
    G = ((58, 104, 44), (92, 148, 60), (132, 184, 84))               # ot tutamı ve kök
    for cx in ([6 * k] if not big else [5 * k, 16 * k]):
        ty = min(y for (x, y) in m.g if x == int(cx))
        for a, b, c in ((-1, 0, 0), (0, 0, 1), (1, 0, 0), (-2, -1, 1), (0, -1, 2), (2, -1, 1), (0, -2, 2)):
            m.set(int(cx) + a, ty + b, G[c])


def sand(m, P, big):
    k = m.w / 20
    mound(m, P, [(9 * k, 9.6 * k, m.h * .92, 1.85), (15 * k, 5.4 * k, m.h * .46, 1.9)], 1.0)
    for i, y in enumerate(range(m.h - 3, 2, -3)):                    # rüzgâr çizgileri
        xs = sorted(x for (x, yy) in m.g if yy == y)
        for x in xs[2 + i % 2:-3]:
            if (x + i * 2) % 7 < 5:
                q = y + (1 if (x // 3 + i) % 2 else 0)
                if (x, q) in m.g:
                    m.set(x, q, P[max(1, P.index(m.g[(x, q)]) - 1)] if m.g[(x, q)] in P else P[2])


def snow(m, P, big):
    k = m.w / 20
    mound(m, P, [(7 * k, 7.5 * k, m.h * .78, 2.6), (12.5 * k, 6.5 * k, m.h * .97, 2.6), (17 * k, 3.4 * k, m.h * .42, 2)], .8)
    for _ in range(7 if not big else 16):
        x, y = m.r.randrange(2, m.w - 2), m.r.randrange(2, m.h - 1)
        if (x, y) in m.g:
            m.set(x, y, P[4]); m.set(x + 1, y + 1, P[1]) if (x + 1, y + 1) in m.g else None


def ice(m, P, big):
    """Köşeli kütle: birkaç prizma yan yana."""
    k = m.w / 20
    H = m.h
    for x0, x1, t0, t1, cut in ((1, 7, .45, .62, 5), (12, 19, .52, .38, 16), (5, 14, .98, .8, 10)):
        a, b, c = x0 * k, x1 * k, cut * k
        for x in range(int(a), int(b)):
            u = (x - a) / (b - a)
            hh = (t0 + (t1 - t0) * u) * H
            if u < .18:
                hh -= (0.18 - u) * H * 1.1
            y0 = int(H - hh)
            for y in range(max(0, y0), H):
                left = x < c - (y - y0) * .12
                v = 3 if left else 2 if x < c + 2 * k else 1
                if y - y0 < 2 + (1 if big else 0):
                    v = 4
                m.set(x, y, P[v])
        for i in range(int(4 * k)):                                  # iç parıltı
            q = (int(a + 1.2 * k + i * .7), int(H - 2 * k - i))
            if q in m.g:
                m.set(q[0], q[1], P[4])
    for x in range(int(3 * k), int(17 * k)):                          # tabanda kırağı
        if m.r.random() < .5:
            m.set(x, H - 1, P[4])


def mud(m, P, big):
    k = m.w / 20
    mound(m, P, [(8 * k, 8 * k, m.h * .66, 3), (13.5 * k, 6.4 * k, m.h * .52, 3), (10 * k, 10 * k, m.h * .26, 5)], .5)
    for x, y, r in ((6, .52, 1.6), (12.5, .62, 1.2)) + (((9.5, .8, 1.1), (16, .8, 1.)) if big else ()):   # ıslak parlak kabarcık
        cx, cy = x * k, m.h * y
        for yy in range(m.h):
            for xx in range(m.w):
                d = math.hypot(xx - cx, (yy - cy) * 1.25)
                if d < r * k * .8 and (xx, yy) in m.g:
                    m.set(xx, yy, P[1] if d > r * k * .45 else P[2])
        m.set(cx - 1, cy - 1, (222, 212, 188))
    for x, y, n in ((4, .72, 3), (10, .5, 4), (14, .72, 3)):
        for i in range(int(n * k)):
            q = (int(x * k) + i, int(m.h * y))
            if q in m.g:
                m.set(q[0], q[1], P[4] if i in (1, 2) else P[3])
    for x in (2 * k, 17 * k):                                         # saz sapı
        for i in range(int(4 * k)):
            m.set(x, m.h - 2 - i, (96, 118, 52) if i % 2 else (124, 146, 66))


def clay(m, P, big):
    """Yumuşak, elle koparılmış yuvarlak topaklar; kürek izli."""
    k = m.w / 20
    for cx, r, top, e in ((14.6, 5.2, .56, 2.8), (5.6, 5.6, .66, 2.8), (10.2, 6.0, .97, 2.5)):
        cx, r, hh = cx * k, r * k, top * m.h
        for x in range(int(cx - r) - 1, int(cx + r) + 2):
            u = abs(x + .5 - cx) / r
            if u >= 1:
                continue
            t = hh * (1 - u ** e)
            for y in range(int(m.h - t), m.h):
                q = (x - cx) / r * .9 + (y - (m.h - hh)) / hh * 1.1
                m.set(x, y, P[4 if q < -.45 else 3 if q < .15 else 2 if q < .95 else 1])
            if u > .8 and x > cx:
                m.set(x, int(m.h - t), P[1])
    for x, y, n in ((7.5, .3, 5), (8.5, .42, 4), (3, .62, 4), (13.2, .66, 4)):      # kürek sıyırığı
        for i in range(int(n * k)):
            q = (int(x * k) + i, int(m.h * y) + i // 3)
            if q in m.g:
                m.set(q[0], q[1], P[1]); m.set(q[0], q[1] + 1, P[4])


def gravel(m, P, big):
    k = m.w / 20
    rows = ((.86, 0.8, 19.2), (.6, 3, 17), (.36, 5.5, 14.5), (.14, 8, 12))
    T = ((0, 0, 0), (10, 2, -6), (-6, 0, 8), (16, 8, -2))
    mound(m, [P[0]] * 5, [(10 * k, 9.4 * k, m.h * .92, 1.25)])
    for yy, a, b in rows:
        x = a * k
        while x < b * k - 1:
            r = m.r.choice((1.5, 1.9, 2.3)) * (1.12 if big else 1)
            cx, cy = x + r, yy * m.h + m.r.uniform(-.6, .6)
            t = m.r.choice(T)
            for y in range(int(cy - r - 1), int(cy + r + 2)):
                for xx in range(int(cx - r - 1), int(cx + r + 2)):
                    d = math.hypot(xx - cx, (y - cy) * 1.15)
                    if d <= r and y < m.h:
                        q = (xx - cx) + (y - cy) * 1.3
                        v = 4 if q < -r * .7 else 3 if q < 0 else 2 if q < r * .8 else 1
                        if d > r - .55 and q > 0:
                            v = 0
                        m.set(xx, y, tuple(max(0, min(255, P[v][i] + t[i])) for i in range(3)))
            x += r * 1.75


def rust_dirt(m, P, big):
    k = m.w / 20
    mound(m, P, [(11 * k, 9.2 * k, m.h * .96, 2), (5 * k, 5 * k, m.h * .55, 2)], .95, 0, 1.2)
    for _ in range(10 if not big else 24):
        x, y = m.r.randrange(2, m.w - 2), m.r.randrange(3, m.h - 1)
        if (x, y) in m.g:
            m.set(x, y, m.r.choice((P[0], P[4], (118, 132, 120))))
    for x, y in ((8 * k, .55), (14 * k, .7)):                         # pas pulu
        for i, c in enumerate(((168, 172, 170), (122, 112, 104), P[4])):
            m.set(x + i, int(m.h * y), c)
        m.set(x, int(m.h * y) + 1, P[0]); m.set(x + 1, int(m.h * y) + 1, P[0])


def resin(m, P, big):
    k = m.w / 20
    for cx, r, top in ((13.5, 4.6, .36), (6.5, 5.6, .12), (10.5, 3.4, .62)):
        cx *= k; r *= k
        cy = m.h * top + r * .95
        for y in range(m.h):
            for x in range(m.w):
                yy = min(y, cy) if y > cy else y
                d = math.hypot(x + .5 - cx, (yy - cy))
                if y > cy + r * .75:
                    continue
                if y > cy:
                    d = math.hypot(x + .5 - cx, (y - cy) * 1.2)
                if d < r:
                    q = ((x - cx) + (y - cy) * 1.1) / r
                    v = 3 if q < -.55 else 2 if q < .45 else 1 if d < r - 1 else 3      # ışık alttan da geçer
                    m.set(x, y, P[v])
        for a, b in ((-.45, -.5), (-.55, -.35), (-.35, -.58)):
            m.set(cx + a * r, cy + b * r, P[4])
    for y in range(m.h):                                              # zemine yayılan akıntı
        for x in range(m.w):
            u = (x + .5 - 10 * k) / (9.6 * k); q = (y - m.h * .9) / (m.h * .13)
            if u * u + q * q < 1:
                m.set(x, y, P[3] if q < -.2 and u < 0 else P[2] if q < .5 else P[1])
    m.set(13 * k, m.h * .55, (74, 34, 16)); m.set(13 * k + 1, m.h * .55, (74, 34, 16)); m.set(13 * k, m.h * .55 + 1, (74, 34, 16))


def shadow_dirt(m, P, big):
    k = m.w / 20
    mound(m, P, [(8 * k, 8.4 * k, m.h * .7, 2.2), (13 * k, 7 * k, m.h * .52, 2.2)], .8, 0, 1.4)
    for _ in range(6 if not big else 14):
        x, y = m.r.randrange(2, m.w - 2), m.r.randrange(m.h // 2, m.h - 1)
        if (x, y) in m.g:
            m.set(x, y, m.r.choice(((196, 120, 255), P[0], P[0])))
    for cx, n in ((6, 4), (11, 3)) + (((15, 3),) if big else ()):     # yükselen gölge dumanı
        x = int(cx * k); top = min([y for (a, y) in m.g if a == x] or [m.h])
        for i in range(int(n * k)):
            m.set(x + (0, 1, 1, 0, -1, -1)[i % 6], top - i, P[2] if i < n * k * .5 else P[3])


def stardust(m, P, big):
    k = m.w / 20
    mound(m, P, [(11 * k, 8.8 * k, m.h * .8, 2), (5.4 * k, 5.2 * k, m.h * .5, 2)], .9)
    for _ in range(10 if not big else 24):
        x, y = m.r.randrange(2, m.w - 2), m.r.randrange(2, m.h - 1)
        if (x, y) in m.g:
            m.set(x, y, m.r.choice(((255, 232, 130), (255, 255, 255), (255, 214, 96))))
    for cx, cy in ((11, .34), (5, .66)) + (((15, .66),) if big else ()):          # dört köşeli yıldızlar
        x, y = int(cx * k), int(cy * m.h)
        for a, b in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)) + (((2, 0), (-2, 0), (0, 2), (0, -2)) if big else ()):
            m.set(x + a, y + b, (255, 255, 255) if a == b == 0 else (255, 228, 120))


def root(m, P, big):
    """Birbirine dolanmış kökler."""
    k = m.w / 20
    mound(m, [P[0]] * 5, [(10 * k, 8.6 * k, m.h * .74, 2)])
    th = 2 if not big else 3
    paths = [((1, .98), (5, .3), (11, .16), (15, .55)), ((19, .98), (15, .36), (9, .2), (4, .6)), ((3, .98), (8, .62), (13, .66), (18, .95)),
             ((6, .98), (10, .5), (14, .3), (16.5, .12)), ((10, .98), (7, .74), (4, .5), (2.6, .2))]
    for pi, pt in enumerate(paths):
        for i in range(90):
            t = i / 89.
            b = ((1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3)
            x = sum(q[0] * w for q, w in zip(pt, b)) * k; y = sum(q[1] * w for q, w in zip(pt, b)) * (m.h - 1)
            n = max(1, round(th * (1.25 - t * .75)))
            for a in range(n + 1):
                m.set(x, y + a, P[0] if a == n else P[4] if a == 0 and pi % 2 == 0 else P[3] if a == 0 else P[2])
    for x, y in ((8, .4), (13, .8)):                                  # toprak kırıntısı
        m.set(x * k, m.h * y, (96, 60, 36)); m.set(x * k + 1, m.h * y, (66, 40, 26))


def wild_hive(m, P, big):
    """Kütüğe yapışmış yabani arı kovanı: katmanlı kâğıt kovan, giriş deliği ve arılar."""
    k = m.w / 20
    cx, rx = 9.6 * k, 6.6 * k
    B = ((60, 36, 24), (96, 60, 38), (134, 90, 56), (170, 122, 80))
    for y in range(int(m.h * .72), m.h):                              # kütük
        for x in range(int(3.2 * k), int(16.4 * k)):
            q = (x - 3.2 * k) / (13.2 * k)
            m.set(x, y, B[3] if y == int(m.h * .72) else B[2 if q < .4 else 1 if q < .8 else 0] if x % 3 else B[0])
    top, bot = 0, int(m.h * .82)
    for y in range(top, bot):
        u = (y - top) / (bot - top)
        r = rx * (math.sin(min(1, u * 1.35 + .2) * math.pi / 2) if u < .6 else math.cos((u - .6) / .4 * 1.15))
        for x in range(m.w):
            d = (x + .5 - cx) / max(.1, r)
            if abs(d) < 1:
                v = 4 if d < -.6 else 3 if d < -.05 else 2 if d < .6 else 1
                band = 3 if not big else 4
                if (y - top) % band == band - 1:
                    v -= 1
                m.set(x, y, P[max(0, v)])
    ex, ey = cx + .4 * k, m.h * .5
    for y in range(m.h):
        for x in range(m.w):
            if math.hypot(x + .5 - ex, (y + .5 - ey) * 1.1) < 1.7 * k:
                m.set(x, y, (58, 30, 16))
    for i in range(int(3 * k)):                                       # akan bal
        m.set(cx + 3.6 * k, m.h * .5 + i, (255, 190, 48) if i else (255, 232, 140))
    for bx, by in ((17.6, .22), (1, .4)) + (((16.6, .5),) if big else ()):          # arılar
        x, y = int(bx * k), int(by * m.h)
        m.set(x, y, (250, 206, 60)); m.set(x + 1, y, (52, 36, 24)); m.set(x, y - 1, (226, 240, 250))


DRAW = {f.__name__: f for f in (dirt, sand, snow, ice, mud, clay, gravel, rust_dirt, resin, shadow_dirt, stardust, root, wild_hive)}


def draw(kind, big):
    w, h = SIZE[big]
    h = {"mud": h - (3 if not big else 5), "resin": h - 1, "ice": h + (1 if not big else 2), "wild_hive": h + (4 if not big else 7)}.get(kind, h)
    m = Im(w - 2, h - 2, 5 + len(kind) + big * 3)
    DRAW[kind](m, PAL[kind], big)
    return m.fin()


def mud_brick():
    """Çamur Tuğlası dokusu 16x16."""
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import make_v1043_blocks as B
    t = B.T(41)
    B.mortar(t, 8, 5, 0.0, 2.6)
    B.noise(t, 16, -0.6)
    for x, y in ((3, 2), (11, 2), (6, 7), (14, 8), (2, 12), (10, 13)):
        t.c(x, y, (150, 136, 96)); t.c(x + 1, y, (128, 112, 76))
    return t.img([(48, 36, 28), (82, 64, 48), (112, 90, 66), (144, 120, 90)])


def mud_icon():
    """Çamur eşya simgesi 16x16: ıslak, parlak topak."""
    P = PAL["mud"]
    m = Im(14, 12, 3)
    mound(m, P, [(6, 6.4, 9, 2.4), (10.5, 3.6, 6, 2.2)], .7)
    for x, y, c in ((4, 5, P[4]), (5, 5, P[4]), (3, 6, P[4]), (9, 7, P[4]), (10, 7, (222, 212, 188)), (6, 9, P[0]), (7, 9, P[0]), (3, 10, P[0]),
                    (11, 10, (124, 146, 66))):
        m.set(x, y, c)
    im = Image.new("RGBA", (16, 16)); im.paste(m.fin(), (0, 2))
    return im


if __name__ == "__main__":
    W = Image.new("RGB", (5 * 34 * 2 * 5, 3 * 31 * 5), (104, 140, 90))
    for i, k in enumerate(DRAW):
        for b in (False, True):
            a = draw(k, b); a = a.resize((a.width * 5, a.height * 5), 0)
            W.paste(a, ((i % 5) * 340 + (150 if b else 10), (i // 5) * 155 + 145 - a.height), a)
    W.save("/tmp/s43/m.png")
