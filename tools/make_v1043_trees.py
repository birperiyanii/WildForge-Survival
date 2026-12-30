"""1.0.0.4.3 ağaçları: 8 yeni ağaç çizimi (Yeni Tarz), 27 fidan (dünya + ikon), 9 odun ikonu ve mobilya ikonları.
python tools/make_v1043_trees.py"""
import math
import os
import random
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools"), os.path.join(ROOT, "tools", "yeni_tarz")]
from agac import C, outline, shadow, trunk, canopy, LEAF, OAKL, JUNG, SWMP, BIRCH, MAPLE_O, MAPLE_R, PINE, PALMF, BEECH, BARK, GREY_BARK  # noqa
import importlib.util as _u  # noqa: E402
_s = _u.spec_from_file_location("woods_data", os.path.join(ROOT, "game", "v1043", "woods_data.py"))
WD = _u.module_from_spec(_s)
_s.loader.exec_module(WD)
SPR = os.path.join(ROOT, "assets", "sprites")
YT = os.path.join(ROOT, "assets", "packs", "yenitarz")

PINK = [(150, 62, 98), (196, 96, 132), (232, 142, 170), (250, 186, 204), (255, 226, 234)]
MANG = [(18, 60, 40), (30, 92, 52), (52, 126, 62), (94, 164, 78), (150, 206, 110)]
PALE = [(96, 104, 106), (134, 144, 142), (172, 182, 176), (206, 214, 206), (234, 240, 232)]
WILL = [(66, 92, 40), (96, 128, 54), (132, 164, 72), (170, 198, 98), (210, 228, 142)]
SEQ = [(20, 56, 36), (32, 82, 48), (50, 112, 60), (80, 146, 78), (128, 188, 108)]
MOON = [(42, 74, 140), (62, 112, 186), (96, 158, 220), (148, 206, 244), (214, 244, 255)]


# 2026-12-30: bu iki odunun tonu hafif değişti (onay 38); ağaç gövdesi eski çizimiyle kalır
TRUNK_PAL = {"palm_wood": [(116, 96, 34), (162, 138, 58), (196, 172, 88), (226, 206, 132)],
             "pale_oak_wood": [(130, 132, 146), (176, 180, 194), (208, 212, 224), (236, 240, 248)]}


def bark(w):
    return TRUNK_PAL.get(w) or WD.NEW_WOODS[w][4]


def cherry_tree():
    c = C(30, 40)
    shadow(c, 14.5, 37.5, 11)
    trunk(c, 14.5, 38, 20, 5, pal=[(70, 36, 38), (104, 58, 56), (140, 84, 76), (176, 116, 100)], seed=41)
    for i in range(5):
        c.p(11 - i, 25 - i, (104, 58, 56)); c.p(18 + i, 25 - i, (70, 36, 38))
    canopy(c, [(14.5, 12, 9.5), (6.5, 15, 6), (22.5, 15, 6), (10, 8, 6), (19.5, 8, 6)], PINK, seed=42)
    r = random.Random(43)
    for _ in range(5):                                    # kirazlar
        x, y = r.randrange(5, 25), r.randrange(9, 20)
        if c.has(x, y):
            c.p(x, y, (196, 24, 40)); c.p(x, y + 1, (140, 14, 30))
    for x, y in ((5, 35), (23, 36), (9, 38), (20, 34)):   # düşen yapraklar
        c.p(x, y, PINK[3])
    return outline(c.im)


def mangrove_tree():
    c = C(32, 42)
    B = bark("mangrove_wood")
    shadow(c, 15.5, 39.5, 13)
    trunk(c, 15.5, 31, 19, 5, pal=B, seed=44, flare=False)
    for sx, ex in ((14, 3), (14, 8), (15, 13), (17, 19), (17, 24), (18, 29)):   # kemerli dış kökler
        for i in range(12):
            t = i / 11.0
            x = sx + (ex - sx) * math.sin(t * math.pi / 2)
            y = 28 + t * t * 11
            c.p(x, y, B[2] if ex < 15 else B[1]); c.p(x + 1, y, B[1] if ex < 15 else B[0])
    canopy(c, [(15.5, 11, 9.5), (6.5, 14, 6), (24.5, 14, 6), (11, 7, 6), (20.5, 7, 6)], MANG, seed=45)
    return outline(c.im)


def pale_oak():
    c = C(30, 42)
    B = bark("pale_oak_wood")
    shadow(c, 14.5, 39.5, 11)
    trunk(c, 14.5, 40, 20, 6, pal=B, seed=46)
    for y in (28, 33):
        c.p(13, y, (90, 84, 86)); c.p(14, y, (90, 84, 86))
    canopy(c, [(14.5, 12, 9.5), (6.5, 16, 6), (22.5, 16, 6), (9.5, 8, 6), (19.5, 8, 6)], PALE, seed=47)
    r = random.Random(48)
    for x in (3, 6, 10, 18, 22, 25):                      # sarkan soluk yosun
        y0 = 19 + r.randrange(0, 3)
        for i in range(r.randrange(5, 11)):
            if not c.has(x, y0 + i) or i == 0:
                c.p(x, y0 + i, PALE[2] if i % 2 else PALE[1])
    return outline(c.im)


def willow_tree():
    c = C(34, 42)
    shadow(c, 16.5, 39.5, 12)
    trunk(c, 16.5, 40, 16, 5, pal=bark("willow_wood"), seed=49)
    canopy(c, [(16.5, 11, 9), (8, 13, 6.5), (25, 13, 6.5), (16.5, 7, 6)], WILL, seed=50)
    r = random.Random(51)
    for x in range(2, 32):                                # yere uzanan dallar
        d = abs(x - 16.5) / 15.0
        if d < 0.24:
            continue
        ln = int(8 + 14 * (1 - abs(d - 0.65)) + r.randrange(-3, 3))
        y0 = 15
        if x % 4 == 3:
            ln = int(ln * 0.55)
        for i in range(ln):
            c.p(x, y0 + i, WILL[3] if x % 3 == 0 and i < ln - 3 else WILL[2] if x % 3 == 1 else WILL[1])
    return outline(c.im)


def sequoia():
    c = C(40, 72)
    B = bark("sequoia_wood")
    shadow(c, 19.5, 69, 15, 2.6)
    for y in range(18, 71):
        w = 7 + int((y - 18) / 52.0 * 3) + (3 if y > 66 else 1 if y > 62 else 0)
        x0 = int(round(19.5 - w / 2.0))
        for i in range(w):
            t = i / (w - 1.0)
            col = B[3] if t < 0.18 else B[2] if t < 0.5 else B[1] if t < 0.85 else B[0]
            if (i * 7 + y // 9) % 4 == 0 and y % 9:
                col = B[max(0, B.index(col) - 1)]
            c.p(x0 + i, y, col)
    canopy(c, [(19.5, 7, 6.5), (19.5, 16, 9), (11, 21, 7), (28, 21, 7), (19.5, 26, 9.5), (8.5, 32, 7), (30.5, 32, 7),
               (19.5, 35, 9)], SEQ, seed=52)
    return outline(c.im)


def ash_tree():
    c = C(28, 40)
    B = bark("ash_wood")
    shadow(c, 13.5, 37.5, 9)
    trunk(c, 13.5, 38, 14, 5, pal=B, seed=53)
    for x, y in ((12, 30), (13, 29), (13, 28), (14, 24), (13, 23), (12, 19), (13, 18)):   # içten yanan çatlak
        c.p(x, y, (255, 150, 60)); c.p(x + 1, y, (206, 74, 28))
    for (x, y, dx, n) in ((11, 20, -1, 9), (16, 18, 1, 9), (11, 14, -1, 6), (15, 13, 1, 6), (13, 13, 0, 9)):
        for i in range(n):
            c.p(x, y, B[2]); c.p(x + 1, y, B[1])
            x += dx if i % 3 else 0
            y -= 1
    canopy(c, [(5, 10, 4.5), (22, 9, 4.5), (13.5, 5, 4.5)], [(46, 40, 48), (72, 64, 72), (104, 94, 100),
                                                              (146, 136, 138), (196, 188, 186)], seed=54)
    r = random.Random(55)
    for _ in range(7):
        x, y = r.randrange(2, 26), r.randrange(2, 14)
        if c.has(x, y):
            c.p(x, y, (255, 140, 50))
    return outline(c.im)


def shroom_tree():
    c = C(32, 46)
    B = bark("shroom_wood")
    shadow(c, 15.5, 43.5, 9)
    for y in range(12, 44):
        off = int(round(math.sin((y - 12) / 31.0 * 3.0) * 2))
        w = 5 if y < 40 else 7
        for i in range(w):
            t = i / (w - 1.0)
            c.p(13 + off + i - (1 if w == 7 else 0), y, B[3] if t < 0.3 else B[2] if t < 0.7 else B[1])

    def cap(cx, cy, rx, ry, seed):
        P = [(120, 30, 40), (168, 52, 58), (210, 88, 80), (238, 134, 112), (252, 184, 158)]
        for y in range(int(cy - ry), cy + 1):
            for x in range(int(cx - rx), int(cx + rx) + 1):
                dx, dy = (x - cx) / rx, (y - cy) / float(ry)
                if dx * dx + dy * dy <= 1:
                    t = dx * 0.5 + dy * 0.75
                    c.p(x, y, P[4] if t < -0.7 else P[3] if t < -0.35 else P[2] if t < 0.1 else P[1])
        for x in range(int(cx - rx) + 1, int(cx + rx)):
            c.p(x, cy + 1, B[1] if x % 2 else B[2])
        r = random.Random(seed)
        for _ in range(int(rx * 0.7)):
            x, y = int(cx + r.uniform(-rx, rx) * 0.7), int(cy - r.uniform(0.2, 0.8) * ry)
            if c.has(x, y):
                c.p(x, y, (255, 246, 232)); c.p(x + 1, y, (240, 222, 206))
    cap(15.5, 13, 13, 11, 56)
    for i in range(5):                                    # yan mantarlar
        c.p(18 + i, 27 - i // 2, B[2]); c.p(18 + i, 28 - i // 2, B[1])
    cap(24, 25, 6, 5, 57)
    for i in range(6):
        c.p(7 + i, 33 + (i > 3), B[2]); c.p(7 + i, 34 + (i > 3), B[1])
    cap(6, 31, 5, 4, 58)
    return outline(c.im)


def moon_tree():
    c = C(30, 42)
    shadow(c, 14.5, 39.5, 11)
    trunk(c, 14.5, 40, 20, 5, pal=bark("moon_wood"), seed=59)
    canopy(c, [(14.5, 12, 9.5), (6.5, 16, 6), (22.5, 16, 6), (10, 7, 5.5), (19.5, 8, 6), (14.5, 19, 6)], MOON, seed=60)
    r = random.Random(61)
    for _ in range(9):                                    # parlayan tomurcuklar
        x, y = r.randrange(4, 26), r.randrange(4, 24)
        if c.has(x, y):
            c.p(x, y, (255, 255, 236)); c.p(x + 1, y, (224, 250, 255))
    return outline(c.im)


def bamboo():
    c = C(26, 42)
    B = bark("bamboo")
    shadow(c, 12.5, 39.5, 10)
    r = random.Random(62)
    for x, y0, y1 in ((9, 5, 37), (16, 3, 38), (4, 11, 38), (12, 1, 39), (20, 9, 39)):
        for y in range(y0, y1 + 1):
            k = (y - y0) % 7 == 6
            c.p(x, y, B[1] if k else B[3]); c.p(x + 1, y, B[0] if k else B[2]); c.p(x + 2, y, B[0] if k else B[1])
        for q in range(4):
            y = y0 + 1 + q * 5
            d = -1 if (q + x) % 2 else 1
            for i in range(r.randrange(3, 5)):
                xx = x + (3 + i if d > 0 else -1 - i)
                c.p(xx, y - 1 + i // 2, PALMF[4] if i < 2 else PALMF[3]); c.p(xx, y + i // 2, PALMF[2])
    return outline(c.im)


SPRUCE = [(12, 34, 26), (20, 52, 36), (32, 76, 48), (50, 104, 62), (92, 148, 90)]
FIRB = [(18, 54, 66), (30, 80, 92), (48, 112, 120), (84, 152, 154), (146, 202, 198)]
JACA = [(70, 30, 120), (106, 52, 168), (146, 86, 212), (186, 134, 240), (226, 194, 255)]
LILA = [(124, 96, 166), (164, 134, 204), (200, 172, 232), (226, 206, 248), (248, 238, 255)]
BOUG = [(120, 12, 84), (172, 24, 122), (218, 52, 162), (246, 112, 202), (255, 186, 230)]
EUCA = [(14, 88, 98), (24, 126, 134), (46, 166, 170), (96, 206, 202), (170, 238, 228)]
JADE = [(4, 78, 40), (10, 116, 56), (30, 158, 78), (78, 204, 116), (164, 240, 178)]
NIGHT = [(12, 14, 46), (22, 28, 76), (36, 46, 112), (60, 76, 154), (110, 130, 206)]
SNOWP = [(200, 214, 236), (238, 244, 252)]


def pine_snow():
    """Karlı Ladin: ince uzun, dalları aşağı sarkar, koyu yeşil; uçlarında sarkan kahverengi kozalaklar."""
    c = C(24, 52)
    cx, P = 11.5, SPRUCE
    shadow(c, cx, 49.5, 7)
    trunk(c, cx, 50, 42, 3, pal=bark("spruce_wood"), seed=80, flare=False)
    tiers = [(6 + i * 5, 2.2 + i * 1.15) for i in range(8)]
    for n, (y0, w) in reversed(list(enumerate(tiers))):
        for x in range(int(cx - w), int(cx + w) + 2):
            a = abs(x - cx)
            if a > w + 0.5:
                continue
            top, bot = y0 - 4 + a * 1.05, y0 + 1.6 + a * 0.5 + (x % 3 == 0) * 0.8
            for y in range(int(round(top)), int(round(bot)) + 1):
                t = (x - cx) / max(1.0, w)
                v = (y - top) / max(1.0, bot - top)
                i = 3 if t < -0.35 else 2 if t < 0.25 else 1
                i -= v > 0.72
                if v > 0.9 and x % 2:
                    i = 0
                c.p(x, y, P[max(0, i)])
        for sx in (-1, 1):                                    # sarkık dal ucu
            c.p(cx + sx * w + (0.5 if sx > 0 else -0.5), y0 + 1.6 + w * 0.55, P[1 if sx < 0 else 0])
    for y, h in ((1, 0), (2, 0), (3, 1), (4, 1)):             # sivri tepe
        for x in range(11 - h, 13 + h):
            c.p(x, y, P[3] if x < 12 else P[1])
    for x, y in ((8, 25), (15, 22), (5, 38), (18, 34), (10, 33), (14, 40), (6, 30)):     # sarkan kozalaklar
        for i, col in enumerate(((150, 96, 52), (122, 74, 40), (88, 52, 30))):
            c.p(x, y + i, col)
    for y0, w in tiers[::2]:                                  # dallarda ince kar
        for x in range(int(cx - w * 0.7), int(cx + 1)):
            c.p(x, y0 - 3 + abs(x - cx) * 1.0, SNOWP[1 if x < cx - 1 else 0])
    return outline(c.im)


def fir_snow():
    """Karlı Köknar: geniş ve dolgun, dalları yukarı bakar, mavimsi yeşil; dalların üstünde dik kozalaklar."""
    c = C(36, 44)
    cx, P = 17.5, FIRB
    shadow(c, cx, 41.5, 13)
    trunk(c, cx, 42, 36, 5, pal=bark("fir_wood"), seed=81, flare=False)
    tiers = [(7, 4.5), (13, 8), (19, 11), (26, 14), (33, 16)]
    for n, (y0, w) in reversed(list(enumerate(tiers))):
        for x in range(int(cx - w), int(cx + w) + 2):
            a = abs(x - cx)
            if a > w + 0.5:
                continue
            k = a / w
            mid = y0 - a * 0.26
            top, bot = mid - 5.5 * (1 - k * 0.72), mid + 4.5 * (1 - k * 0.78)
            if n == 0 and a < 1:
                top = 1
            for y in range(int(round(top)), int(round(bot)) + 1):
                t = (x - cx) / w
                v = (y - top) / max(1.0, bot - top)
                i = 4 if v < 0.16 and t < 0.1 else 3 if t < -0.3 or v < 0.2 else 2 if t < 0.35 else 1
                i -= (v > 0.6) + (v > 0.86)
                if (x * 3 + y * 5) % 7 == 0:
                    i -= 1
                c.p(x, y, P[max(0, i)])
    for x, y in ((11, 5), (25, 5), (5, 14), (30, 14), (2, 21), (33, 21)):
        yy = next((q for q in range(y, 40) if c.has(x, q)), None)       # dalın üstünde dik kozalak
        if yy is not None and yy > 3:
            c.p(x, yy - 1, (150, 104, 66)); c.p(x, yy - 2, (214, 170, 118))
    for y0, w in tiers:
        for x in range(int(cx - w * 0.5), int(cx - w * 0.1)):
            a = abs(x - cx)
            c.p(x, y0 - a * 0.26 - 5.5 * (1 - a / w * 0.72) + 1, SNOWP[1])
    return outline(c.im)


def jacaranda_tree():
    c = C(38, 42)
    B = bark("jacaranda_wood")
    shadow(c, 18.5, 39.5, 14)
    trunk(c, 18.5, 40, 24, 5, pal=B, seed=82)
    for i in range(9):                                        # çatallanan dallar
        c.p(16 - i, 25 - i * 0.7, B[2]); c.p(16 - i, 26 - i * 0.7, B[1])
        c.p(21 + i, 25 - i * 0.7, B[1]); c.p(21 + i, 26 - i * 0.7, B[0])
    canopy(c, [(18.5, 10, 9), (8, 14, 6.5), (29, 14, 6.5), (12, 8, 6), (25, 8, 6), (4.5, 17, 3.6), (32.5, 17, 3.6)], JACA, seed=83)
    for x, y in ((6, 38), (12, 40), (27, 39), (31, 38), (9, 41), (24, 41)):
        c.p(x, y, JACA[3])
    return outline(c.im)


def lilac_tree():
    c = C(32, 36)
    B = bark("lilac_wood")
    shadow(c, 15.5, 33.5, 11)
    for x0, x1 in ((15, 7), (15, 15), (16, 24)):              # dipten çıkan üç gövde
        for i in range(17):
            x = x0 + (x1 - x0) * (i / 16.0) ** 1.3
            c.p(x, 34 - i, B[2] if x0 != 16 else B[1]); c.p(x + 1, 34 - i, B[1] if x0 != 16 else B[0])
    G = [(40, 84, 52), (60, 114, 64), (88, 146, 80), (124, 180, 104), (170, 212, 140)]
    canopy(c, [(15.5, 13, 9), (7, 16, 6), (24, 16, 6)], G, seed=84)
    r = random.Random(85)
    for cx, y0 in ((15, 1), (8, 4), (23, 4), (3, 10), (28, 10), (12, 8), (19, 8), (8, 13), (23, 13), (15, 15)):    # salkımlar
        for y in range(8):
            h = 0.6 + y * 0.42 if y < 6 else 2.2 - (y - 6)
            for x in range(int(round(cx - h)), int(round(cx + h)) + 1):
                t = (x - cx) / 3.0 + (y - 4) / 8.0
                c.p(x, y0 + y, LILA[4] if r.random() < 0.08 else LILA[3] if t < -0.4 else LILA[2] if t < 0.12 else LILA[1])
    return outline(c.im)


def bougain_tree():
    c = C(36, 40)
    B = bark("bougain_wood")
    shadow(c, 17.5, 37.5, 11)
    for y in range(18, 39):                                   # burgulu gövde
        off = int(round(math.sin((y - 18) / 20.0 * 6.0) * 1.8))
        w = 4 if y < 35 else 6
        for i in range(w):
            c.p(16 + off + i - (w == 6), y, B[3 - min(3, int(i / float(w) * 4))])
    canopy(c, [(17.5, 10, 8.5), (8.5, 12, 6.5), (26.5, 12, 6.5), (17.5, 16, 6)], BOUG, seed=86)
    r = random.Random(87)
    for sx in (-1, 1):                                        # iki yana dökülen sarkıtlar
        for k, ln in ((9, 9), (11, 14), (13, 17), (15, 13), (16, 8)):
            for i in range(ln):
                x, y = 17.5 + sx * (k + i * 0.12), 13 + i
                q = r.random()
                c.p(x, y, (74, 150, 70) if q < 0.14 else BOUG[3] if q < 0.42 else BOUG[2] if q < 0.8 else BOUG[1])
    for _ in range(9):
        x, y = r.randrange(5, 31), r.randrange(4, 20)
        if c.has(x, y):
            c.p(x, y, (96, 170, 84)); c.p(x + 1, y, (255, 246, 214))
    return outline(c.im)


def eucalyptus_tree():
    c = C(30, 56)
    B = bark("eucalyptus_wood")
    shadow(c, 14.5, 53.5, 9)
    trunk(c, 14.5, 54, 12, 4, pal=B, seed=88)
    r = random.Random(89)
    for y in range(16, 53):                                   # soyulan kabuk şeritleri
        if (y // 3) % 3 == 0:
            c.p(13, y, (236, 248, 240)); c.p(14, y, (206, 232, 226))
    for x0, y0, d, n in ((13, 34, -1, 7), (16, 29, 1, 8), (13, 22, -1, 7), (16, 18, 1, 6)):
        for i in range(n):
            c.p(x0 + d * i, y0 - i * 0.7, B[2 if d < 0 else 1])
    canopy(c, [(14.5, 7, 6), (7, 14, 5), (22, 11, 5), (5.5, 27, 4.4), (24, 21.5, 5), (14, 16, 4.5)], EUCA, seed=90)
    for x in range(1, 29):                                    # sarkan uzun yapraklar
        ys = [y for y in range(3, 34) if c.has(x, y) and not c.has(x, y + 1)]
        for y in ys:
            if r.random() < 0.6:
                for i in range(r.randrange(1, 4)):
                    c.p(x, y + 1 + i, EUCA[2 if i % 2 else 1])
    return outline(c.im)


def jade_tree():
    c = C(38, 38)
    B = bark("jade_wood")
    shadow(c, 18.5, 35.5, 12)
    trunk(c, 18.5, 36, 22, 8, pal=B, seed=91)
    for x0, y0, d, n in ((15, 25, -1, 9), (22, 25, 1, 9), (17, 22, -1, 6), (20, 22, 1, 6)):     # kalın kollar
        for i in range(n):
            for q in range(3):
                c.p(x0 + d * i, y0 - i * 0.8 + q, B[3 - q] if d < 0 else B[2 - q])
    for bx, by, rr in ((6, 16, 5), (31, 16, 5), (11.5, 10, 5.2), (26, 10, 5.2), (18.5, 5.8, 5.2), (18.5, 14.5, 4.6)):
        canopy(c, [(bx, by, rr)], JADE, seed=int(bx * 7), speck=0.04)       # ayrı ayrı dolgun yaprak kümeleri
        for i in range(-int(rr) + 1, int(rr)):
            c.p(bx + i, by + math.sqrt(max(0, rr * rr - i * i)), JADE[0])
        c.p(bx - 2, by - 2, (226, 255, 232)); c.p(bx - 1, by - 3, (226, 255, 232))
    return outline(c.im)


def night_tree():
    c = C(34, 48)
    B = bark("night_wood")
    shadow(c, 16.5, 45.5, 10)
    for y in range(10, 47):                                   # kıvrık ince gövde
        off = int(round(math.sin((y - 10) / 36.0 * 4.4) * 3))
        w = 3 if y < 28 else 4 if y < 43 else 6
        for i in range(w):
            c.p(15 + off + i - (w == 6), y, B[3 - min(3, int(i / float(w) * 4))])
    r = random.Random(93)
    for cy, h, dx in ((6, 9, 0), (15, 13, -2), (24, 15, 2)):  # yatay, uçları sivri yaprak katları
        for x in range(int(16.5 + dx - h), int(16.5 + dx + h) + 1):
            a = abs(x - 16.5 - dx) / h
            up, dn = 4.6 * math.sqrt(max(0, 1 - a * a)), 2.6 * (1 - a) + 0.6
            for y in range(int(round(cy - up)), int(round(cy + dn)) + 1):
                v = (y - cy + up) / (up + dn)
                i = 4 if v < 0.1 and x < 16 + dx else 3 if v < 0.32 else 2 if v < 0.62 else 1
                c.p(x, y, NIGHT[max(0, i - (r.random() < 0.18))])
            if r.random() < 0.3:
                c.p(x, cy + dn + 1, NIGHT[1]); c.p(x, cy + dn + 2, NIGHT[0])
    for x, y in ((12, 4), (20, 6), (8, 14), (16, 13), (22, 16), (12, 23), (20, 22), (27, 24), (6, 17), (18, 25)):
        if c.has(x, y):                                       # yıldız gibi tomurcuklar
            c.p(x, y, (255, 236, 150))
    for x, y in ((14, 14), (25, 22)):
        for ax, ay in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
            c.p(x + ax, y + ay, (255, 248, 210) if ax == ay == 0 else (226, 206, 130))
    return outline(c.im)


TREES = {f.__name__: f for f in (cherry_tree, mangrove_tree, pale_oak, willow_tree, sequoia, ash_tree, shroom_tree,
                                 moon_tree, bamboo, pine_snow, fir_snow, jacaranda_tree, lilac_tree, bougain_tree, eucalyptus_tree,
                                 jade_tree, night_tree)}
from mantar43 import SHROOMS, sporu  # noqa: E402
TREES.update(SHROOMS)
# fidan: (biçim, yaprak paleti, gövde paleti)
B0 = BARK
SAP = {
    "oak": ("round", OAKL, B0), "tree": ("two", LEAF, B0), "beech": ("tall", BEECH, GREY_BARK),
    "maple_red": ("round", MAPLE_R, B0), "maple_orange": ("round", MAPLE_O, B0),
    "birch_yellow": ("tall", BIRCH, [(40, 36, 36), (196, 190, 180), (236, 232, 222), (246, 244, 238)]),
    "dead_tree": ("bare", None, GREY_BARK), "palm": ("palm", PALMF, B0), "pine_snow": ("spruce", SPRUCE, bark("spruce_wood")),
    "fir_snow": ("firup", FIRB, bark("fir_wood")), "small_pine": ("pine", PINE, B0), "swamp_tree": ("weep", SWMP, B0),
    "jungle_tree": ("two", JUNG, B0), "banana_tree": ("banana", PALMF, [(76, 96, 44), (112, 136, 60), (150, 170, 80),
                                                                        (180, 196, 110)]),
    "giant_oak": ("acorn", OAKL, B0), "giant_mushroom": ("spore", [(110, 24, 20), (160, 40, 30), (206, 64, 44),
                                                                    (236, 110, 70), (252, 170, 130)], None),
    "acacia": ("flat", [(70, 84, 30), (98, 118, 40), (132, 152, 54), (170, 186, 78), (210, 218, 122)], B0),
    "baobab": ("fat", BEECH, [(90, 78, 70), (126, 112, 100), (158, 144, 130), (188, 176, 162)]),
    "bamboo": ("cane", PALMF, [(74, 104, 36), (120, 152, 56), (162, 190, 82), (206, 224, 128)]),
    "cherry_tree": ("two", PINK, B0), "mangrove_tree": ("roots", MANG, bark("mangrove_wood")),
    "pale_oak": ("round", PALE, bark("pale_oak_wood")), "willow_tree": ("weep", WILL, bark("willow_wood")),
    "sequoia": ("fir2", SEQ, bark("sequoia_wood")), "ash_tree": ("bare2", None, bark("ash_wood")),
    "shroom_tree": ("spore2", [(120, 30, 40), (168, 52, 58), (210, 88, 80), (238, 134, 112), (252, 184, 158)],
                    bark("shroom_wood")),
    "moon_tree": ("star", MOON, bark("moon_wood")),
    "jacaranda_tree": ("jaca", JACA, bark("jacaranda_wood")), "lilac_tree": ("lilac", LILA, bark("lilac_wood")),
    "bougain_tree": ("weep", BOUG, bark("bougain_wood")), "eucalyptus_tree": ("euca", EUCA, bark("eucalyptus_wood")),
    "jade_tree": ("jade", JADE, bark("jade_wood")), "night_tree": ("night", NIGHT, bark("night_wood")),
}


def sapling(kind):
    """16×16 fidan: altta küçük toprak topu, üstte ağacın kendi biçiminde sürgün."""
    if kind in SHROOMS:
        return sporu(kind)
    form, P, B = SAP[kind]
    c = C(16, 16)
    G = [(66, 42, 32), (98, 64, 44), (132, 90, 60)]
    if not form.startswith("spore"):
        for x in range(5, 11):
            c.p(x, 14, G[0])
        for x in range(4, 12):
            c.p(x, 13, G[2] if x < 7 else G[1])
        for x in range(5, 10):
            c.p(x, 12, G[2] if x < 7 else G[1])

    def stem(y0, y1, x=7, w=2):
        for y in range(y0, y1 + 1):
            for i in range(w):
                c.p(x + i, y, B[2] if i == 0 else B[0 if w < 3 or i == w - 1 else 1])

    def leaf(x, y, d=1, i=3):
        c.p(x, y, P[i]); c.p(x + d, y, P[max(0, i - 1)]); c.p(x + d, y - 1, P[min(4, i + 1)])
        c.p(x + 2 * d, y - 1, P[max(0, i - 1)])
    if form == "round":
        stem(8, 12); canopy(c, [(7.5, 5, 4), (4.5, 6.5, 2.5), (10.5, 6.5, 2.5)], P, seed=70)
    elif form == "tall":
        stem(8, 12); canopy(c, [(7.5, 4, 3), (7.5, 7, 2.8)], P, seed=71)
    elif form == "two":
        stem(5, 12); leaf(6, 9, -1); leaf(9, 8, 1); leaf(6, 6, -1); leaf(9, 5, 1)
        canopy(c, [(7.5, 3, 2.4)], P, seed=72)
    elif form in ("bare", "bare2"):
        stem(4, 12)
        for x, y, d in ((6, 8, -1), (9, 7, 1), (6, 5, -1), (9, 4, 1)):
            for i in range(3):
                c.p(x + d * i, y - i, B[2 if d < 0 else 1])
        if form == "bare2":
            for x, y in ((4, 6), (11, 5), (4, 3), (11, 2), (7, 9)):
                c.p(x, y, (255, 150, 60))
    elif form in ("palm", "banana"):
        stem(7, 12)
        for d, y in ((-1, 6), (1, 6)):
            for i in range(6):
                yy = y - 2 + (i * i) // 7
                c.p(7.5 + d * (i + 0.5), yy, P[3] if i < 3 else P[2])
                c.p(7.5 + d * (i + 0.5), yy + 1, P[1])
                if form == "banana" and i < 5:
                    c.p(7.5 + d * (i + 0.5), yy + 2, P[2]); c.p(7.5 + d * (i + 0.5), yy - 1, P[4])
        for i in range(4):
            c.p(7, 5 - i, P[3]); c.p(8, 5 - i, P[2])
    elif form in ("pine", "pine_s", "fir", "fir2"):
        stem(11, 12)
        steps = ((1, 1), (2, 1), (3, 2), (4, 3), (5, 2), (6, 3), (7, 4), (8, 3), (9, 4), (10, 5))
        if form == "pine":
            steps = ((3, 1), (4, 1), (5, 2), (6, 3), (7, 2), (8, 3), (9, 4), (10, 4))
        if form == "fir2":
            steps = ((1, 1), (2, 2), (3, 2), (4, 1), (5, 2), (6, 3), (7, 2), (8, 3), (9, 3), (10, 2))
        for y, h in steps:
            for x in range(8 - h, 8 + h):
                t = (x - 7.5) / h
                c.p(x, y, P[3] if t < -0.3 else P[2] if t < 0.35 else P[0 if form != "fir2" else 1])
            if form in ("pine_s", "fir") and y in ((1, 5, 8) if form == "pine_s" else (1, 2, 5, 8)):
                for x in range(8 - h, 8 + (h if form == "fir" else 0)):
                    c.p(x, y, (238, 244, 252))
    elif form == "spruce":                                    # ince, sarkık dallı
        stem(11, 12)
        for x in (7, 8):
            c.p(x, 1, P[3 if x == 7 else 1])
        for y0, w in ((9, 5), (6, 4), (3, 2)):
            for x in range(8 - w, 8 + w):
                a = abs(x - 7.5)
                for y in range(int(y0 - 1 + a * 0.5), int(y0 + 1.6 + a * 0.6) + 1):
                    c.p(x, y, P[3] if x < 7 else P[2] if x < 9 else P[1])
        for x, y in ((4, 11), (10, 9)):
            c.p(x, y, (150, 96, 52)); c.p(x, y + 1, (104, 62, 34))
    elif form == "firup":                                     # geniş, dalları yukarı bakan
        stem(10, 12)
        for y0, w in ((10, 7), (7, 5), (4, 3)):
            for x in range(8 - w, 8 + w):
                a = abs(x - 7.5)
                for y in range(int(round(y0 - 2.4 - a * 0.3 + a / w)), int(round(y0 + 1.4 - a * 0.42)) + 1):
                    c.p(x, y, P[4] if y < y0 - 2 - a * 0.3 else P[3] if x < 7 else P[2] if x < 10 else P[1])
        for x, y in ((3, 6), (11, 6)):
            c.p(x, y - 1, (182, 134, 88)); c.p(x, y, (150, 104, 66))
    elif form == "jaca":
        stem(7, 12); canopy(c, [(7.5, 4.5, 3), (3.8, 5.6, 2.4), (11.2, 5.6, 2.4)], P, seed=78)
    elif form == "lilac":
        stem(8, 12)
        for x, y in ((5, 10), (4, 9), (10, 10), (11, 9)):
            c.p(x, y, B[1])
        canopy(c, [(7.5, 7, 3.4)], [(40, 84, 52), (60, 114, 64), (88, 146, 80), (124, 180, 104), (170, 212, 140)], seed=79)
        for cx_, y0 in ((7, 1), (3, 4), (11, 4)):
            for y in range(5):
                for x in range(cx_ - (y + 1) // 2, cx_ + (y + 1) // 2 + 1):
                    c.p(x, y0 + y, P[3] if (x + y) % 3 == 0 else P[2] if x <= cx_ else P[1])
    elif form == "euca":
        stem(3, 12); canopy(c, [(7.5, 2.6, 2.2), (4, 6, 2), (11, 5.5, 2)], P, seed=80)
        for x, y in ((3, 8), (5, 8), (10, 8), (12, 8)):
            c.p(x, y, P[1])
    elif form == "jade":
        stem(6, 12, x=6, w=4)
        for bx, by in ((4, 6.5), (11, 6.5), (7.5, 3)):
            canopy(c, [(bx, by, 2.6)], P, seed=81, speck=0.03); c.p(bx - 1, by - 1, (226, 255, 232))
    elif form == "night":
        stem(3, 12)
        for y0, w in ((3, 3), (7, 5)):
            for x in range(8 - w, 8 + w):
                for y in range(y0 - (1 if abs(x - 7.5) < w - 1 else 0), y0 + 2):
                    c.p(x, y, P[3] if y < y0 else P[2] if y == y0 else P[1])
        for x, y in ((6, 3), (4, 7), (10, 7)):
            c.p(x, y, (255, 236, 150))
    elif form == "weep":
        stem(5, 12); canopy(c, [(7.5, 4.5, 3.8)], P, seed=73)
        for x, n in ((3, 6), (5, 4), (10, 4), (12, 6)):
            for i in range(n):
                c.p(x, 5 + i, P[3 if i % 2 else 1])
    elif form == "acorn":
        for x in range(4, 12):
            for y in range(7, 12):
                if ((x - 7.5) / 3.6) ** 2 + ((y - 8) / 4.6) ** 2 <= 1:
                    c.p(x, y, (196, 134, 66) if x < 7 else (150, 92, 42))
        for x in range(4, 12):
            c.p(x, 7, (98, 62, 36)); c.p(x, 6, (128, 84, 50) if 4 < x < 11 else (98, 62, 36))
        stem(3, 5); leaf(6, 4, -1); leaf(9, 3, 1)
        canopy(c, [(7.5, 2.2, 1.8)], P, seed=74)
    elif form == "flat":
        stem(6, 12)
        for i in range(3):
            c.p(6 - i, 7 - i, B[2]); c.p(9 + i, 7 - i, B[1])
        for y, h in ((2, 4), (3, 6), (4, 6)):
            for x in range(8 - h, 8 + h):
                c.p(x, y, P[4] if y == 2 else P[3] if x < 7 else P[1])
    elif form == "fat":
        stem(6, 12, x=6, w=4)
        canopy(c, [(4.5, 4, 2.2), (10.5, 4, 2.2), (7.5, 3, 2.4)], P, seed=75)
    elif form == "cane":
        for x, y0 in ((5, 4), (8, 1), (11, 5)):
            for y in range(y0, 13):
                c.p(x, y, B[0] if (y - y0) % 4 == 3 else B[3]); c.p(x - 1, y, B[0] if (y - y0) % 4 == 3 else B[2])
        leaf(9, 4, 1); leaf(12, 7, 1, 2); leaf(3, 6, -1)
    elif form == "roots":
        stem(5, 9)
        for d in (-1, 1):
            for i in range(4):
                c.p(7.5 + d * (i + 0.5), 9 + i, B[2 if d < 0 else 1])
        canopy(c, [(7.5, 4, 3.4)], P, seed=76)
    elif form == "star":
        stem(7, 12); canopy(c, [(7.5, 4.5, 3.8)], P, seed=77)
        for x, y in ((5, 3), (9, 5), (7, 6), (10, 3)):
            c.p(x, y, (255, 255, 236))
    elif form == "spore":                                     # açılmış küçük mantar + spor tozları
        for y in range(8, 14):
            for x in (7, 8):
                c.p(x, y, (246, 240, 226) if x == 7 else (196, 186, 168))
        for y in range(3, 9):
            for x in range(2, 14):
                if ((x - 7.5) / 5.6) ** 2 + ((y - 8) / 5.2) ** 2 <= 1:
                    t = (x - 7.5) / 11 + (y - 5.5) / 7
                    c.p(x, y, P[3] if t < -0.25 else P[2] if t < 0.25 else P[1])
        for x, y in ((5, 5), (9, 4), (10, 7), (6, 7)):
            c.p(x, y, (255, 250, 240))
        for x in range(4, 12):
            c.p(x, 14, (98, 64, 44))
    else:                                                     # spore2: iki uzun mantar filizi
        for x0, y0, r in ((5, 5, 3), (10, 8, 2)):
            for y in range(y0, 14):
                c.p(x0, y, B[3]); c.p(x0 + 1, y, B[1])
            for y in range(y0 - r, y0 + 1):
                for x in range(x0 - r, x0 + r + 2):
                    if ((x - x0 - 0.5) / (r + 0.6)) ** 2 + ((y - y0) / (r + 0.2)) ** 2 <= 1:
                        c.p(x, y, P[3] if x <= x0 else P[1])
            c.p(x0, y0 - 1, (255, 246, 232))
        for x in range(3, 13):
            c.p(x, 14, (98, 64, 44))
    return outline(c.im)


def _open(p):
    return Image.open(p).convert("RGBA")


def make():
    from make_v1037_items import recolor
    ids = []
    for k, f in TREES.items():
        im = f()
        for d in (SPR, YT):
            im.save(os.path.join(d, k + ".png"))
    for k, (iid, _n) in WD.SAPLINGS.items():
        im = sapling(k)
        im.save(os.path.join(SPR, "icon_%s.png" % iid))
        for d in (SPR, YT):
            im.save(os.path.join(d, iid + ".png"))
        ids.append(iid)
    own_trunks()
    ids += wood_icons()
    return ids


# her ağacın gövdesi kendi odununun renginde (Yeni Tarz; Klasik paket kendi çizimini korur)
TRUNKS = ("tree", "oak", "giant_oak", "maple_red", "maple_orange", "small_pine", "giant_mushroom",
          "beech", "dead_tree", "palm", "swamp_tree", "jungle_tree", "acacia", "baobab")
EXTRA = {"acacia": {(40, 24, 16): 0, (58, 35, 23): 0, (74, 44, 27): 1, (76, 49, 31): 1, (107, 65, 39): 2},
         "baobab": {(58, 44, 38): 0, (76, 49, 31): 0, (92, 74, 64): 1, (106, 80, 64): 1, (138, 106, 84): 2, (139, 90, 53): 2,
                    (168, 136, 108): 3}}


def own_trunks():
    import game.game_state  # noqa: F401
    from game.v1039.blocks import WOOD_PAL
    from game.woods import TREE_WOOD
    STEM = [(150, 140, 126), (196, 186, 168), (226, 218, 200), (246, 240, 226)]
    for k in TRUNKS:
        im = _open(os.path.join(ROOT, "tools", "base43", k + ".png"))
        pal = TRUNK_PAL.get(TREE_WOOD.get(k)) or [tuple(c) for c in WOOD_PAL[TREE_WOOD.get(k, "wood")][1]]
        m = {}
        for b in ((STEM,) if k == "giant_mushroom" else (GREY_BARK, BARK)):
            m.update({tuple(a): c for a, c in zip(b, pal)})
        m.update({a: pal[i] for a, i in EXTRA.get(k, {}).items()})
        q = im.load()
        y0 = 20 if k == "giant_mushroom" else 0             # mantarda yalnız gövde: şapkadaki benekler beyaz kalır
        for y in range(y0, im.height):
            for x in range(im.width):
                if q[x, y][3] == 255 and q[x, y][:3] in m:
                    q[x, y] = m[q[x, y][:3]] + (255,)
        im.save(os.path.join(YT, k + ".png"))


def wood_icons():
    """26 odunun simgesi, mobilya ve yapı parçasının paletinden (kullanıcı kuralı: renk malzemeye yakın)."""
    import game.game_state  # noqa: F401
    from game.v1039.blocks import WOOD_PAL
    base = _open(os.path.join(ROOT, "tools", "base43", "wood_log.png")).convert("RGBA")
    lum = lambda p: 0.3 * p[0] + 0.59 * p[1] + 0.11 * p[2]
    px = [p for p in base.getdata() if p[3] > 128 and lum(p) > 48]
    lo, hi = min(map(lum, px)), max(map(lum, px))
    out = []
    bm = _open(os.path.join(ROOT, "tools", "base43", "bamboo.png")).convert("RGBA")      # bambu: yalnız yeşili tona çeker
    q, pal = bm.load(), WOOD_PAL["bamboo"][1]
    for y in range(bm.height):
        for x in range(bm.width):
            p = q[x, y]
            if p[3] > 128 and lum(p) > 48:
                q[x, y] = tuple(pal[3 if lum(p) > 170 else 2 if lum(p) > 120 else 1 if lum(p) > 80 else 0]) + (255,)
    bm.save(os.path.join(SPR, "icon_bamboo.png"))
    for w, (_n, pal) in WOOD_PAL.items():
        if w == "bamboo":
            continue
        im = base.copy()
        q = im.load()
        for y in range(im.height):
            for x in range(im.width):
                p = q[x, y]
                if p[3] <= 128 or lum(p) <= 48:
                    continue
                t = ((lum(p) - lo) / (hi - lo)) ** 0.85 * 3
                i = min(2, int(t))
                f = t - i
                q[x, y] = tuple(int(round(pal[i][c] * (1 - f) + pal[i + 1][c] * f)) for c in range(3)) + (255,)
        im.save(os.path.join(SPR, "icon_%s.png" % w))
        out.append(w)
    return out


if __name__ == "__main__":
    ids = make()
    print(len(ids))
    ims = [f() for f in TREES.values()]
    S = 5
    W = Image.new("RGB", (1500, 900), (92, 140, 78))
    x = 6
    for im in ims:
        a = im.resize((im.width * S, im.height * S), 0)
        W.paste(a, (x, 372 - a.height), a)
        x += a.width + 6
    for i, k in enumerate(list(SAP) + list(SHROOMS)):
        a = sapling(k).resize((80, 80), 0)
        W.paste(a, (6 + (i % 16) * 92, 400 + (i // 16) * 90), a)
    for i, w in enumerate(WD.NEW_WOODS):
        a = _open(os.path.join(SPR, "icon_%s.png" % w)).resize((80, 80), 0)
        W.paste(a, (6 + i * 92, 600), a)
    W.save("/tmp/s43/trees.png")
