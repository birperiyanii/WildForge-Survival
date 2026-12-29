"""1.0.0.4.3: 12 mantar ağacı (kullanıcı 2026-12-29 23:48 "12'si de eklensin"). Sap kendi odununun renginde; fidanlar sporu()."""
import math
import os
import random
import sys

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.abspath(__file__)), "yeni_tarz")]
from agac import C, shadow, outline  # noqa: E402
import importlib.util as _u  # noqa: E402
_s = _u.spec_from_file_location("woods_data", os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "game", "v1043", "woods_data.py"))
_W = _u.module_from_spec(_s)
_s.loader.exec_module(_W)


def bark(w):
    return [tuple(c) for c in _W.NEW_WOODS[w][4]]



def ramp(*c):
    return [tuple(x) for x in c]


def stem(c, cx, y0, y1, w, P, bend=0.0, foot=2, ring=None):
    """Sapı çizer; bend: sağa sola kıvrım. Dönüş: tepenin x'i."""
    for y in range(y0, y1):
        off = bend * math.sin((y - y0) / float(y1 - y0) * math.pi * 0.9 + 0.2)
        ww = w + (foot if y > y1 - 4 else 0)
        for i in range(ww):
            t = i / max(1.0, ww - 1.0)
            c.p(int(round(cx + off - ww / 2.0 + 0.5)) + i, y, P[3] if t < 0.3 else P[2] if t < 0.65 else P[1])
    if ring:
        for x in range(int(cx - w), int(cx + w) + 1):
            c.p(x, ring, P[3]); c.p(x, ring + 1, P[1])


def dome(c, cx, cy, rx, ry, P, power=2.0, gills=None, flat=1):
    """Kubbe şapka (power>2 kutu gibi, <2 sivri); gills: alt yüz tonları."""
    for y in range(int(cy - ry), int(cy) + 1):
        for x in range(int(cx - rx), int(cx + rx) + 1):
            dx, dy = abs(x - cx) / float(rx), abs(y - cy) / float(ry)
            if dx ** power + dy ** power <= 1.0:
                t = (x - cx) / float(rx) * 0.5 - dy * 0.75
                c.p(x, y, P[4] if t < -0.72 else P[3] if t < -0.36 else P[2] if t < 0.08 else P[1] if t < 0.34 else P[0])
    if gills:
        for k in range(flat):
            for x in range(int(cx - rx) + 1 + k * 2, int(cx + rx) - k * 2):
                c.p(x, int(cy) + 1 + k, gills[(x + k) % 2])


def dots(c, pts, a, b=None):
    for x, y, s in pts:
        for i in range(s):
            for j in range(max(1, s - 1)):
                if c.has(x + i, y + j):
                    c.p(x + i, y + j, a if i + j == 0 or b is None else b)


CREAM = ramp((150, 132, 106), (196, 178, 148), (228, 214, 186), (250, 242, 222))


def bolet_shroom():
    c = C(32, 38); P = ramp((70, 36, 18), (108, 60, 30), (150, 90, 48), (188, 126, 76), (226, 174, 122))
    shadow(c, 15.5, 35.5, 11); S = bark("bolet_wood"); stem(c, 15.5, 17, 36, 11, S, foot=2)
    for x, y in ((11, 24), (14, 27), (18, 25), (13, 31), (19, 30), (16, 22)):
        c.p(x, y, S[0]); c.p(x, y + 1, S[0])
    dome(c, 15.5, 17, 14, 14, P, 2.3, ((214, 190, 96), (178, 150, 66)), 2)
    return outline(c.im)


def umbrella_shroom():
    c = C(42, 38); P = ramp((66, 30, 96), (98, 50, 140), (138, 82, 184), (178, 124, 220), (220, 180, 250))
    S = bark("umbrella_wood")
    shadow(c, 20.5, 35.5, 9); stem(c, 20.5, 12, 36, 4, S, ring=20)
    dome(c, 20.5, 13, 20, 8, P, 1.7, (S[1], S[2]))
    for y in range(2, 6):
        for x in range(18, 24):
            if abs(x - 20.5) < (y - 1) * 0.9:
                c.p(x, y, P[4] if x < 20 else P[3])
    dots(c, ((9, 10, 2), (14, 7, 2), (26, 7, 2), (31, 11, 2), (20, 10, 2), (5, 12, 1), (36, 12, 1)), (250, 226, 150), (222, 186, 104))
    return outline(c.im)


def cone_shroom():
    c = C(26, 46); P = ramp((18, 50, 112), (32, 80, 160), (58, 118, 204), (104, 168, 238), (178, 220, 255))
    S = bark("cone_wood")
    shadow(c, 12.5, 43.5, 7); stem(c, 12.5, 24, 44, 4, S, bend=1.0)
    for y in range(2, 26):
        w = 0.8 + (y - 2) / 23.0 * 10.5 + (1.2 if y > 22 else 0)
        for x in range(int(12.5 - w), int(12.5 + w) + 1):
            t = (x - 12.5) / w
            c.p(x, y, P[4] if t < -0.7 else P[3] if t < -0.3 else P[2] if t < 0.25 else P[1] if t < 0.7 else P[0])
    for x in range(3, 23, 2):
        c.p(x, 26, P[1]); c.p(x + 1, 26, S[3])
    for y0 in (9, 15, 21):
        for x in range(3, 23):
            if c.has(x, y0) and (x + y0) % 3 == 0:
                c.p(x, y0, (232, 246, 255)); c.p(x, y0 + 1, P[3])
    return outline(c.im)


def funnel_shroom():
    c = C(34, 36); P = ramp((156, 78, 6), (204, 116, 14), (242, 164, 36), (255, 204, 84), (255, 236, 164))
    S = bark("funnel_wood"); shadow(c, 16.5, 33.5, 8)
    for y in range(8, 34):
        w = 15 - (y - 8) * 1.05 if y < 17 else 5.6 - (y - 17) * 0.14
        for x in range(int(16.5 - w), int(16.5 + w) + 1):
            t = (x - 16.5) / w
            i = 3 if t < -0.45 else 2 if t < 0.35 else 1
            if y < 24 and int((x - 16.5) * (6.0 / w) + 40) % 3 == 0:
                i -= 1
            c.p(x, y, S[i] if y > 25 else P[max(0, i)])
    for x in range(1, 33):
        k = abs(x - 16.5) / 15.8
        top = 4 + int(1.6 * math.sin(x * 1.1) + 1.5 * (1 - k))
        for y in range(top, 9 - int(k * 1.5)):
            c.p(x, y, P[4] if y == top else P[3] if x < 15 else P[2])
        if k < 0.7:
            c.p(x, 7, P[1]); c.p(x, 8, P[0])
    return outline(c.im)


def glow_shroom():
    c = C(34, 40); P = ramp((8, 84, 92), (16, 130, 134), (40, 184, 178), (110, 230, 214), (206, 255, 244))
    S = bark("glowcap_wood")
    shadow(c, 16.5, 37.5, 9); stem(c, 16.5, 16, 38, 5, S, bend=1.4)
    dome(c, 16.5, 16, 15, 12, P, 2.0, (S[3], P[3]))
    for x, n in ((3, 5), (6, 9), (9, 4), (12, 7), (21, 7), (24, 4), (27, 10), (30, 5)):      # sarkan ışıklı iplikler
        for i in range(n):
            c.p(x, 18 + i, P[3] if i < n - 1 else (240, 255, 190))
    dots(c, ((8, 9, 3), (15, 6, 3), (22, 10, 3), (12, 13, 2), (27, 13, 2), (18, 13, 1)), (244, 255, 206), (170, 246, 200))
    return outline(c.im)


def veil_shroom():
    c = C(34, 42); P = ramp((96, 74, 58), (142, 112, 86), (186, 154, 120), (220, 194, 160), (246, 230, 206))
    S = ramp((176, 178, 190), (210, 212, 222), (234, 236, 242), (255, 255, 255))
    shadow(c, 16.5, 39.5, 12); stem(c, 16.5, 12, 40, 6, bark("veil_wood"))
    for y in range(13, 34):                               # dantel etek
        w = 4 + (y - 13) * 0.52
        for x in range(int(16.5 - w), int(16.5 + w) + 1):
            if (x + y) % 4 == 0 or (x - y) % 4 == 0 or y > 32:
                c.p(x, y, S[3] if x < 17 else S[1])
    dome(c, 16.5, 13, 8, 11, P, 1.8, (P[0], P[1]))
    for x, y in ((12, 8), (15, 5), (19, 7), (14, 11), (20, 11), (17, 9)):
        c.p(x, y, P[0]); c.p(x + 1, y, P[1])
    return outline(c.im)


def tier_shroom():
    c = C(36, 50); P = ramp((120, 34, 60), (166, 56, 84), (212, 90, 114), (242, 138, 152), (255, 200, 204))
    shadow(c, 17.5, 47.5, 9); stem(c, 17.5, 6, 48, 6, bark("tier_wood"))
    for cy, rx, ry in ((35, 15, 8), (23, 12, 8), (11, 8, 9)):
        dome(c, 17.5, cy, rx, ry, P, 1.9, (CREAM[3], CREAM[1]))
        dots(c, ((int(17.5 - rx * 0.5), cy - 3, 2), (int(17.5 + rx * 0.2), cy - 5, 2), (int(17.5 + rx * 0.6), cy - 2, 1)), (255, 250, 236), (246, 222, 214))
    return outline(c.im)


def bracket_shroom():
    c = C(36, 48); B = ramp((58, 22, 6), (92, 38, 10), (130, 58, 18), (170, 86, 36))
    P = ramp((140, 58, 10), (194, 92, 22), (234, 138, 46), (252, 190, 98), (255, 232, 178))
    shadow(c, 17.5, 45.5, 10); stem(c, 17.5, 3, 46, 9, B, foot=3)
    r = random.Random(4)
    for _ in range(26):
        c.p(r.randrange(14, 22), r.randrange(6, 42), B[0])
    for y, sx, w in ((9, 1, 9), (14, -1, 10), (21, 1, 12), (27, -1, 11), (34, 1, 10), (38, -1, 7)):
        for i in range(w):
            for j in range(4):
                if i + j * 1.5 > w or (j == 3 and i > w * 0.6):
                    continue
                c.p(17.5 + sx * (3 + i), y + j, (P[4], P[3], P[2], CREAM[2])[j] if i < w - 2 else (P[4], P[1], P[1], P[0])[j])
    return outline(c.im)


def swan_shroom():
    c = C(36, 48); P = ramp((30, 80, 34), (52, 118, 48), (92, 160, 70), (146, 202, 104), (210, 240, 160))
    S = bark("swan_wood")
    shadow(c, 13, 45.5, 8)
    for i in range(150):                                  # yukarı çıkıp sağa dönen kıvrık boyun
        t = i / 149.0
        if t < 0.62:
            x, y = 11 + 1.5 * math.sin(t * 5), 45 - t / 0.62 * 32
        else:
            a = (t - 0.62) / 0.38 * math.pi * 0.95
            x, y = 17.5 - 6.5 * math.cos(a), 13 - 8 * math.sin(a)
        for k in range(5):
            c.p(x + k - 2, y, S[3] if k < 2 else S[2] if k < 4 else S[1])
    for y in range(12, 29):                               # aşağı bakan çan şapka
        w = 3 + (y - 12) * 0.5 + (1 if y > 26 else 0)
        for x in range(int(24.5 - w), int(24.5 + w) + 1):
            t = (x - 24.5) / w
            c.p(x, y, P[4] if t < -0.7 else P[3] if t < -0.25 else P[2] if t < 0.35 else P[1])
    for x in range(14, 36, 2):
        if c.has(x, 28):
            c.p(x, 29, P[1])
    dots(c, ((21, 17, 2), (26, 20, 2), (20, 24, 2), (28, 25, 2)), (246, 255, 214), (206, 234, 160))
    return outline(c.im)


def coral_shroom():
    c = C(40, 46); P = ramp((150, 40, 74), (204, 74, 102), (242, 122, 136), (255, 176, 176), (255, 224, 210))
    S = bark("coralcap_wood"); shadow(c, 19.5, 43.5, 9)
    r = random.Random(12)

    def br(x, y, a, ln, w):
        for i in range(int(ln)):
            x += math.cos(a); y -= math.sin(a)
            for k in range(w):
                c.p(x + k - w / 2.0, y, P[3] if k == 0 else P[2] if k < w - 1 else P[1])
        if w > 1:
            n = 3 if w > 4 else 2
            for j in range(n):
                br(x, y, a + (j - (n - 1) / 2.0) * r.uniform(0.6, 0.85), ln * r.uniform(0.62, 0.8), w - 2)
        else:
            c.p(x, y - 1, (255, 246, 200)); c.p(x + 1, y - 1, (255, 224, 150)); c.p(x, y - 2, (255, 246, 200))
    for y in range(36, 44):
        for k in range(9):
            c.p(15 + k, y, S[3] if k < 3 else S[2] if k < 6 else S[1])
    for a in (2.45, 1.95, 1.5, 1.1, 0.65):
        br(19.5, 37, a, 10, 5 if a == 1.5 else 3)
    return outline(c.im)


def cluster_shroom():
    c = C(38, 42); P = ramp((168, 140, 92), (208, 180, 128), (238, 216, 170), (252, 240, 208), (255, 254, 242))
    S = bark("cluster_wood")
    shadow(c, 18.5, 39.5, 12)
    for x0, x1, y0, rx in ((18, 18, 8, 5), (14, 9, 13, 4.4), (22, 28, 12, 4.4), (11, 4, 21, 3.8), (26, 33, 20, 3.8), (16, 14, 19, 4), (21, 23, 20, 4)):
        for y in range(y0, 40):
            t = (y - y0) / float(40 - y0)
            x = x1 + (x0 - x1) * t ** 0.8 + (18.5 - x0) * 0.25 * t
            for k in range(3):
                c.p(x + k - 1, y, S[3] if k == 0 else S[2] if k == 1 else S[1])
        dome(c, x1, y0, rx, rx * 0.95, P, 2.2, (P[0], P[1]))
    return outline(c.im)


def ink_shroom():
    c = C(28, 46); P = ramp((16, 14, 24), (34, 30, 48), (60, 54, 80), (104, 96, 130), (176, 168, 200))
    S = bark("ink_wood")
    shadow(c, 13.5, 43.5, 8); stem(c, 13.5, 20, 44, 4, S, ring=30)
    for y in range(3, 25):
        w = 11 * min(1.0, ((y - 2) / 9.0)) ** 0.55
        for x in range(int(13.5 - w), int(13.5 + w) + 1):
            t = (x - 13.5) / w
            i = 4 if t < -0.7 else 3 if t < -0.4 else 2 if t < 0.2 else 1
            if (x + y * 2) % 5 == 0 and y < 17:
                i = min(4, i + 1)
            c.p(x, y, P[i if y < 20 else max(0, i - 1)])
    for x, n in ((3, 4), (5, 7), (8, 3), (10, 5), (17, 6), (19, 3), (22, 8), (24, 4)):       # damlayan mürekkep
        for i in range(n):
            c.p(x, 25 + i, P[1] if i < n - 1 else P[0])
    return outline(c.im)


def sporu(kind):
    """16×16 fidan: ağacın kendi biçiminde küçük mantar."""
    c = C(16, 16)
    W = bark(next(iter(_W.NEW_TREES[kind][3])))
    n = kind.split("_")[0]
    P = {"bolet": ((108, 60, 30), (150, 90, 48), (188, 126, 76), (226, 174, 122)), "umbrella": ((98, 50, 140), (138, 82, 184), (178, 124, 220), (220, 180, 250)),
         "cone": ((32, 80, 160), (58, 118, 204), (104, 168, 238), (178, 220, 255)), "funnel": ((204, 116, 14), (242, 164, 36), (255, 204, 84), (255, 236, 164)),
         "glow": ((16, 130, 134), (40, 184, 178), (110, 230, 214), (206, 255, 244)), "veil": ((142, 112, 86), (186, 154, 120), (220, 194, 160), (246, 230, 206)),
         "tier": ((166, 56, 84), (212, 90, 114), (242, 138, 152), (255, 200, 204)), "bracket": ((194, 92, 22), (234, 138, 46), (252, 190, 98), (255, 232, 178)),
         "swan": ((52, 118, 48), (92, 160, 70), (146, 202, 104), (210, 240, 160)), "coral": ((204, 74, 102), (242, 122, 136), (255, 176, 176), (255, 224, 210)),
         "cluster": ((208, 180, 128), (238, 216, 170), (252, 240, 208), (255, 254, 242)), "ink": ((34, 30, 48), (60, 54, 80), (104, 96, 130), (176, 168, 200))}[n]

    def sap(x, y0, w=2, y1=14):
        for y in range(y0, y1):
            for i in range(w):
                c.p(x + i, y, W[3] if i == 0 else W[2] if i < w - 1 else W[1])

    def cap(cx, cy, rx, ry, pw=2.0):
        for y in range(int(cy - ry), int(cy) + 1):
            for x in range(int(cx - rx), int(cx + rx) + 2):
                dx, dy = abs(x - cx) / rx, abs(y - cy) / ry
                if dx ** pw + dy ** pw <= 1.0:
                    t = (x - cx) / rx * 0.6 - dy * 0.7
                    c.p(x, y, P[3] if t < -0.6 else P[2] if t < -0.15 else P[1] if t < 0.35 else P[0])
    if n == "bolet":
        sap(5, 8, 5); cap(7.5, 8, 5.6, 5.5, 2.3)
        for x in range(4, 12):
            c.p(x, 9, (214, 190, 96))
    elif n == "umbrella":
        sap(7, 6); cap(7.5, 6, 7, 3.4, 1.7); c.p(7, 2, P[3]); c.p(8, 2, P[2])
        for x in (4, 7, 11):
            c.p(x, 5, (250, 226, 150))
    elif n == "cone":
        sap(7, 9)
        for y in range(1, 10):
            w = 0.8 + (y - 1) * 0.55
            for x in range(int(round(7.5 - w)), int(round(7.5 + w)) + 1):
                c.p(x, y, P[3] if x < 7.5 - w * 0.4 else P[1] if x < 7.5 + w * 0.4 else P[0])
        for x, y in ((6, 5), (9, 7), (5, 8)):
            c.p(x, y, (232, 246, 255))
    elif n == "funnel":
        for y in range(4, 14):
            w = 6 - (y - 4) * 0.7 if y < 9 else 1.6
            for x in range(int(round(7.5 - w)), int(round(7.5 + w)) + 1):
                q = P if y < 9 else W
                c.p(x, y, q[3] if x < 7.5 - w * 0.3 else q[2] if x % 2 else q[1])
        for x in range(2, 14):
            c.p(x, 3 + x % 2, P[3]); c.p(x, 4, P[0] if 4 < x < 11 else P[2])
    elif n == "glow":
        sap(7, 7); cap(7.5, 7, 5.5, 5)
        for x, h in ((3, 2), (5, 3), (10, 3), (12, 2)):
            for i in range(h):
                c.p(x, 8 + i, P[2] if i < h - 1 else (240, 255, 190))
        for x, y in ((5, 4), (9, 5), (7, 3)):
            c.p(x, y, (244, 255, 206))
    elif n == "veil":
        sap(7, 5)
        for y in range(6, 12):
            w = 2 + (y - 6) * 0.7
            for x in range(int(round(7.5 - w)), int(round(7.5 + w)) + 1):
                if (x + y) % 2 == 0:
                    c.p(x, y, (255, 255, 255) if x < 8 else (210, 212, 222))
        cap(7.5, 5, 3.4, 4, 1.8)
    elif n == "tier":
        sap(7, 3); cap(7.5, 11, 5.6, 3); cap(7.5, 7, 4.4, 3); cap(7.5, 3.6, 3, 3)
        for x, y in ((5, 10), (9, 10), (7, 6), (7, 2)):
            c.p(x, y, (255, 250, 236))
    elif n == "bracket":
        for y in range(2, 14):
            for i, q in enumerate(((170, 86, 36), (130, 58, 18), (92, 38, 10), (58, 22, 6))):
                c.p(6 + i, y, q)
        for y, d, w in ((4, 1, 4), (7, -1, 5), (10, 1, 5)):
            for i in range(w):
                x = 9 + i if d > 0 else 6 - i
                c.p(x, y, P[3]); c.p(x, y + 1, P[1 if i < w - 1 else 0])
    elif n == "swan":
        for x, y in ((4, 13), (4, 12), (4, 11), (3, 10), (3, 9), (3, 8), (4, 7), (4, 6), (5, 5), (5, 4), (6, 3), (7, 2), (8, 2), (9, 3)):
            c.p(x, y, W[3]); c.p(x + 1, y, W[1])
        for y in range(3, 10):
            w = 1 + (y - 3) * 0.45
            for x in range(int(round(10.5 - w)), int(round(10.5 + w)) + 1):
                c.p(x, y, P[3] if x < 10 else P[1] if x < 12 else P[0])
    elif n == "coral":
        for x0, y0, x1, y1 in ((7, 13, 7, 3), (7, 10, 3, 5), (8, 10, 12, 4), (4, 7, 2, 7), (11, 7, 13, 8), (7, 6, 5, 2), (8, 6, 10, 2)):
            m = max(abs(x1 - x0), abs(y1 - y0))
            for i in range(m + 1):
                x, y = round(x0 + (x1 - x0) * i / m), round(y0 + (y1 - y0) * i / m)
                c.p(x, y, P[2]); c.p(x + 1, y, P[1])
            c.p(x1, y1, (255, 246, 200))
        sap(6, 11, 4)
    elif n == "cluster":
        for x, y in ((3, 7), (6, 4), (9, 3), (12, 6)):
            sap(x, y); cap(x + 0.5, y, 2.2, 2.4, 2.2)
    elif n == "ink":
        sap(7, 9)
        for y in range(2, 10):
            w = 4.4 * min(1.0, (y - 1) / 4.0) ** 0.6
            for x in range(int(round(7.5 - w)), int(round(7.5 + w)) + 1):
                c.p(x, y, P[3] if x < 5 else P[2] if x < 7 else P[1] if x < 10 else P[0])
        for x, h in ((3, 2), (5, 1), (10, 3), (12, 1)):
            for i in range(h):
                c.p(x, 10 + i, P[0])
    for x in range(4, 12):
        c.p(x, 14, (98, 64, 44))
    return outline(c.im)


SHROOMS = {f.__name__: f for f in (bolet_shroom, umbrella_shroom, cone_shroom, funnel_shroom, glow_shroom, veil_shroom, tier_shroom,
                                   bracket_shroom, swan_shroom, coral_shroom, cluster_shroom, ink_shroom)}
