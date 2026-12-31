"""1.0.0.4.4 hareketli yükleme ekranı örnekleri (kullanıcı 2026-12-31 01:06: "yükleme ekranınıda yenileyelim"). Dört özgün fikir;
her kare f(p, t): p = gerçek ilerleme (0-1), t = saniye. python tools/make_v1044_load.py <çıktı> kare|gif"""
import json
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np                                                          # noqa: E402
from PIL import Image, ImageDraw, ImageFont, ImageFilter                    # noqa: E402
import menu44_lib as M                                                      # noqa: E402
ROOT = M.ROOT
W, H = 468, 216
HT = H


def size(w, h):
    M.W, M.H = w, h
    M.YY, M.XX = np.mgrid[0:h, 0:w]
    M.XS = np.arange(w)
    M.DITH = np.tile(M.BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w]
    return M.YY, M.XX


def poly(w, h, draw):
    m = Image.new("L", (w * 4, h * 4), 0)
    draw(ImageDraw.Draw(m), lambda pts: [(x * 4, y * 4) for x, y in pts])
    return np.asarray(m.resize((w, h), 4)) > 127


def grow(m, r=1):
    im = Image.fromarray((m * 255).astype("uint8"))
    for _ in range(r):
        im = im.filter(ImageFilter.MaxFilter(3))
    return np.asarray(im) > 127


_C = {}


def memo(k, f):
    if k not in _C:
        _C[k] = f()
    return _C[k]


def paste(o, m, x, by, flip=False):
    if isinstance(m, str):
        m = memo("s" + m, lambda: M.spr(m))
    if flip:
        m = m.transpose(0)
    o.paste(m, (int(x) - m.width // 2, int(by) - m.height), m)


def halo(o, x, y, r, col, al):
    """Basamaklı ışık."""
    a = np.asarray(o.convert("RGB"), float)
    yy, xx = np.mgrid[0:o.height, 0:o.width]
    size(o.width, o.height)
    v = M.steps(1 - np.hypot(xx - x, yy - y) / r, 6) * al
    return Image.fromarray(np.clip(a + v[..., None] * np.array(col, float), 0, 255).astype("uint8"))


# ---------------------------------------------------------------- 1. yolculuk: karakter kampa yürür
def _road():
    YY, XX = size(W, H)
    p = M.Pic()
    h = (142 - M.noise(3, 60) * 5).astype(int)
    M.grass(p, h, [(196, 226, 112), (128, 190, 92), (72, 146, 84), (40, 104, 82), (28, 72, 74)], 5, 260, 3)
    c = 163 + 3 * np.sin(M.XS / 60.0)
    d = np.abs(YY - c[None, :]) + (M.noise2(9, 5) - .5) * 5
    p.put(d < 9.5, (104, 78, 62))
    p.put(d < 8.4, M.ramp((M.noise2(4, 5, 3)) * .8 + .1, [(226, 184, 124), (206, 160, 106), (180, 134, 92)]))
    for x, h_ in ((14, 58), (446, 62), (30, 40), (426, 44)):
        M.pine(p, x, 150, h_, ((104, 190, 108), (54, 146, 94), (28, 102, 86), (84, 56, 50)))
    return p.image()


def _tent():
    m = Image.new("RGBA", (50, 40))
    d = ImageDraw.Draw(m)
    o = (58, 32, 46)
    d.polygon([(25, 2), (1, 38), (49, 38)], fill=(238, 146, 72), outline=o)
    d.polygon([(25, 2), (30, 38), (49, 38)], fill=(190, 92, 60), outline=o)
    d.polygon([(25, 10), (15, 38), (31, 38)], fill=(74, 36, 52))
    d.line([(25, 0), (25, 3)], fill=(120, 74, 56), width=2)
    return m


def yol(p, t):
    d = os.path.join(ROOT, "assets", "menu", "gol")
    j = memo("gol", lambda: json.load(open(os.path.join(d, "sahne.json"), encoding="utf-8")))
    o = Image.new("RGBA", (W, H))
    for L in j["layers"]:
        im = memo("gol" + L["f"], lambda: Image.open(os.path.join(d, L["f"] + ".png")).convert("RGBA"))
        x = -int(L["v"] * t * 1.6) % j["w"]
        for q in (x, x - j["w"]):
            if q < W:
                o.paste(im, (q, H - L["y"] - L["h"]), im)
    r = memo("road", _road)
    o.paste(r, (0, 0), r)
    x0, x1 = 62, 356
    for i in range(9):                                                       # yol taşları geçtikçe yanar
        x = x0 + (x1 - x0) * i / 8.0
        on = p * 8 >= i - .02
        q = ImageDraw.Draw(o)
        y = 175 + 3 * math.sin(x / 60.0)
        q.ellipse((x - 5, y - 3, x + 5, y + 3), fill=(62, 50, 60))
        q.ellipse((x - 4, y - 2, x + 4, y + 1), fill=(255, 214, 104) if on else (134, 126, 138))
    paste(o, memo("tent", _tent), 408, 162)
    paste(o, "campfire_lit" if int(t * 5) % 2 else "campfire_lit2", 378, 165)
    x = x0 + (x1 - x0) * p
    y = 166 + 3 * math.sin(x / 60.0)
    q = ImageDraw.Draw(o)
    q.ellipse((x - 7, y - 3, x + 7, y + 2), fill=(134, 100, 76))
    paste(o, "player_right_%d" % ((1, 0, 2, 0)[int(t * 7) % 4]), x, y)
    paste(o, "wolf_%d" % (int(t * 6) % 2), x - 24, y + 2)
    for i in range(3):
        bx = (t * 14 + i * 170) % (W + 40) - 20
        by = 78 + 14 * i + 3 * math.sin(t + i * 2)
        up = int(t * 5 + i) % 2
        q.line([(bx - 3, by - 2 * up), (bx, by), (bx + 3, by - 2 * up)], fill=(44, 52, 88))
    return halo(o, 378, 156, 54 + 3 * math.sin(t * 9), (90, 50, 10), .8)


# ---------------------------------------------------------------- 2. büyüyen ağaç
def _hill():
    YY, XX = size(W, H)
    p = M.Pic()
    p.put(YY >= 0, M.ramp(YY / 150.0, [(255, 214, 150), (255, 226, 176), (214, 236, 220), (150, 214, 226), (120, 196, 224)][::-1]))
    M.mountain(p, 6, 160, 62, 110, ((150, 176, 214), (126, 152, 200), (112, 136, 188)), ((250, 252, 255), (214, 226, 246)))
    M.forest(p, 9, 168, 10, 90, 70, 12, 24, ((120, 186, 150), (84, 154, 138), (62, 128, 126), (80, 84, 100)))
    h = (190 - 34 * np.exp(-((M.XS - 330) / 120.0) ** 2) - M.noise(5, 40) * 3).astype(int)
    M.grass(p, h, [(206, 236, 112), (138, 202, 86), (78, 158, 82), (44, 116, 82), (30, 84, 78)], 8, 420, 4)
    return p.image()


def _tree(g):
    """g 0..1: filizden dev ağaca. 200x170, kök alt ortada."""
    w, h = 200, 170
    YY, XX = size(w, h)
    p = M.Pic()
    cx, by, o = 100, 166, (46, 34, 48)
    ht = 10 + 76 * g ** .85
    tw = 1.2 + 11 * g ** 1.3
    tr = poly(w, h, lambda d, s: d.polygon(s([(cx - tw * .62, by - ht), (cx + tw * .62, by - ht), (cx + tw * .8, by - ht * .3), (cx + tw * 1.7, by), (cx - tw * 1.7, by), (cx - tw * .8, by - ht * .3)]), fill=255))
    if g > .3:
        for sx in (-1, 1):
            tr |= poly(w, h, lambda d, s: d.line(s([(cx, by - ht * .5), (cx + sx * ht * .42, by - ht * .84)]), fill=255, width=int(tw * 2.4)))
    p.put(grow(tr), o)
    p.put(tr, M.ramp((XX - cx) / (tw * 2.6 + 1) + .5 + (M.noise2(3, 3, 9) - .5) * .5, [(204, 138, 84), (160, 98, 66), (112, 66, 58)]))
    cols = [(214, 248, 116), (146, 218, 92), (78, 176, 86), (38, 126, 82), (24, 90, 76)]
    if g < .16:                                                              # filiz: iki yaprak
        k = 5 + g * 50
        for sx in (-1, 1):
            m = poly(w, h, lambda d, s: d.polygon(s([(cx, by - ht + 1), (cx + sx * k * .5, by - ht - k * .55), (cx + sx * k * 1.3, by - ht - k * .35), (cx + sx * k * .7, by - ht + 1)]), fill=255))
            p.put(grow(m), o)
            p.put(m, cols[1] if sx < 0 else cols[2])
    else:
        R = 10 + 44 * g
        m = np.zeros((h, w), bool)
        cy = by - ht - R * .12
        for a, b, r in ((0, -.42, .62), (-.62, -.1, .5), (.62, -.1, .5), (-1.02, .24, .34), (1.02, .24, .34), (-.34, .22, .42), (.34, .22, .42)):
            m |= np.hypot(XX - cx - a * R, YY - cy - b * R) < r * R
        p.put(grow(m, 2 if g > .5 else 1), (22, 58, 58))
        p.put(m, M.ramp((YY - cy + R) / (R * 1.9) * .75 + (XX - cx) / (R * 4) + (M.noise2(7, 6) - .5) * .7, cols))
        r = np.random.RandomState(4)
        for i in range(int(max(0, (g - .55) / .45) * 13 + .01)):
            x, y = cx + (r.rand() - .5) * R * 1.9, cy + (r.rand() - .55) * R * 1.0
            if m[int(y), int(x)]:
                p.put(np.hypot(XX - x, YY - y) < 3, (120, 30, 48))
                p.put(np.hypot(XX - x, YY - y) < 2.2, (250, 94, 80))
                p.px(x - 1, y - 1, (255, 222, 204))
    return p.image()


def agac(p, t):
    o = memo("hill", _hill).convert("RGBA")
    a = np.asarray(o.convert("RGB"), float)
    o = Image.fromarray(np.clip(a * (.80 + .2 * p) + np.array([18, -4, 14]) * (1 - p), 0, 255).astype("uint8")).convert("RGBA")
    q = ImageDraw.Draw(o)
    sx, sy = 90 + 130 * p, 104 - 74 * math.sin(p * 1.6)
    n = 16
    o = halo(o, sx, sy, 46, (70, 50, 10), 1).convert("RGBA")
    q = ImageDraw.Draw(o)
    q.ellipse((sx - 9, sy - 9, sx + 9, sy + 9), fill=(255, 226, 120))
    q.ellipse((sx - 7, sy - 7, sx + 7, sy + 7), fill=(255, 246, 190))
    for i, (cy, cw, v) in enumerate(((34, 44, 5), (62, 34, 8), (20, 30, 3.4))):
        m = memo("cl%d" % i, lambda: _cloud(cw, i))
        x = (i * 190 + 60 + t * v) % (W + 80) - 40
        o.paste(m, (int(x) - 40, cy - 20), m)
    k = int(round(p * n))
    m = memo("tr%d" % k, lambda: _tree(k / float(n)))
    o.paste(m, (330 - 100, 161 - 166), m)
    q = ImageDraw.Draw(o)
    if p > .3:
        for i in range(10):                                                  # süzülen yapraklar
            u = (t * .22 + i * .137) % 1
            x = 330 + (i * 37 % 110 - 55) + 9 * math.sin(t * 1.7 + i) - u * 18
            y = 60 + u * 112
            q.rectangle((x, y, x + 2, y + 1), fill=((214, 240, 110), (128, 204, 92), (250, 180, 90))[i % 3])
    if p > .5:
        bx = 250 + 14 * math.sin(t * .7)
        up = int(t * 6) % 2
        q.line([(bx - 4, 50 - 3 * up), (bx, 51), (bx + 4, 50 - 3 * up)], fill=(60, 60, 92))
    paste(o, "rabbit_%d" % (int(t * 3) % 2), 262 + 8 * math.sin(t * .5), 178)
    paste(o, "player_right_0", 286, 173)
    return o.convert("RGB")


def _cloud(w, seed):
    size(80, 40)
    p = M.Pic()
    M.cloud(p, 40, 24, w, ((255, 255, 255), (244, 248, 252), (208, 224, 238)), seed)
    return p.image()


# ---------------------------------------------------------------- 3. yerin altına iniş
def _shaft():
    """468x900 dikey kesit."""
    global _DEEP
    h = 900
    YY, XX = size(W, h)
    p = M.Pic()
    p.put(YY < 140, M.ramp(YY / 130.0, [(70, 150, 224), (120, 194, 238), (180, 226, 240), (236, 244, 214)]))
    M.mountain(p, 12, 136, 60, 100, ((132, 156, 206), (106, 128, 186), (92, 112, 172)), ((250, 252, 255), (212, 222, 244)), bottom=140)
    M.forest(p, 5, 132, 10, 80, 44, 14, 30, ((112, 200, 114), (60, 156, 98), (34, 110, 88), (92, 62, 54)), bottom=140)
    g = (124 - M.noise(5, 50) * 5).astype(int)
    n = M.noise2(7, 9, 6) * .6 + M.noise2(8, 4) * .4
    bands = [(g, [(150, 98, 66), (122, 76, 60), (98, 58, 56)]), (270, [(116, 118, 138), (92, 92, 116), (70, 70, 98)]), (420, [(74, 108, 134), (54, 82, 116), (40, 62, 98)]),
             (570, [(110, 82, 146), (82, 58, 122), (60, 42, 98)]), (720, [(98, 52, 62), (70, 36, 54), (48, 26, 46)])]
    for i, (y0, c) in enumerate(bands):
        y0 = y0 if i == 0 else y0 + (M.noise(20 + i, 40) - .5) * 26
        p.put(YY >= np.asarray(y0)[None, :], M.ramp(n, c[::-1]))
    d = YY - g[None, :]
    p.put((d >= 0) & (d < 8 + M.noise(6, 4)[None, :] * 5), (96, 180, 82))
    p.put((d >= 0) & (d < 3), (178, 232, 108))
    r = np.random.RandomState(3)
    ore = {1: (62, 58, 70), 2: (226, 142, 96), 3: (206, 216, 232), 4: (255, 212, 92), 5: (206, 132, 246), 6: (118, 236, 246), 7: (246, 92, 112)}
    for y0, y1, ks in ((150, 270, (1, 2)), (280, 420, (2, 3)), (430, 570, (4, 6)), (580, 720, (5, 6)), (730, 880, (7, 4))):
        for _ in range(26):
            x, y, c = r.randint(6, W - 6), r.randint(y0, y1), ore[ks[r.randint(2)]]
            for _ in range(5):
                a, b = r.randint(-5, 6), r.randint(-4, 5)
                p.box(x + a, x + a + 3, y + b, y + b + 3, tuple(int(v * .55) for v in c))
                p.box(x + a, x + a + 2, y + b, y + b + 2, c)
                p.px(x + a, y + b, tuple(min(255, v + 60) for v in c))
    for cx, cy, a, b, bg, gl in ((110, 330, 62, 24, ((44, 46, 70), (30, 30, 52)), None), (420, 480, 40, 26, ((30, 66, 96), (20, 40, 72)), (20, 70, 90)),
                                 (96, 640, 70, 30, ((60, 38, 96), (38, 24, 68)), (60, 20, 90)), (414, 800, 46, 30, ((74, 30, 40), (44, 18, 34)), (110, 40, 0)), (100, 820, 80, 28, ((74, 30, 40), (44, 18, 34)), (110, 40, 0))):
        v = np.hypot((XX - cx) / float(a), (YY - cy) / float(b)) + (M.noise2(cx, 8) - .5) * .3
        p.put(v < 1.12, tuple(int(q * .6) for q in bg[1]))
        p.put(v < 1, M.ramp((YY - cy + b) / (2.0 * b), [bg[1], bg[0]]))
        if gl:
            p.glow(cx, cy + b * .4, a * 1.2, gl, 1, .6)
    for cx, by, s in ((90, 664, 16), (104, 668, 24), (118, 664, 14), (410, 504, 18), (424, 506, 12)):
        for y in range(s):
            q = min(4, (s - y) * .8, 4)
            p.box(cx - q, cx + q, by - y - 1, by - y, (92, 214, 240) if by < 600 else (196, 128, 250))
            p.px(cx - q, by - y - 1, (230, 252, 255))
    lv = ((np.hypot((XX - 100) / 80.0, (YY - 820) / 28.0) < .95) | (np.hypot((XX - 414) / 46.0, (YY - 800) / 30.0) < .93)) & (YY > 828 - (XX > 300) * 18)
    p.put(lv, M.ramp(M.noise2(31, 12, 4), [(255, 236, 128), (255, 168, 60), (236, 92, 44)]))
    x0, x1 = 290, 344                                                        # kuyu
    sh = (XX >= x0) & (XX < x1) & (YY >= 112)
    p.put(sh, (30, 22, 38))
    p.put(sh & ((YY % 22) < 1), (44, 34, 52))
    for x in (x0 - 5, x1):
        m = (XX >= x) & (XX < x + 5) & (YY >= 108)
        p.put(m, (124, 78, 54))
        p.put(m & (XX == x), (176, 116, 74))
        p.put(m & (XX == x + 4), (78, 46, 44))
    m = (XX >= x0 - 5) & (XX < x1 + 5) & (YY >= 170) & ((YY - 20) % 75 < 5)
    p.put(m, (124, 78, 54))
    p.put(m & ((YY - 20) % 75 < 1), (176, 116, 74))
    for a, b in ((x0 - 9, 78), (x1 + 3, 78)):                                # kule
        p.box(a, a + 6, b, 128, (110, 68, 50))
        p.box(a, a + 2, b, 128, (170, 110, 70))
    p.box(x0 - 16, x1 + 16, 72, 79, (150, 92, 60))
    p.box(x0 - 16, x1 + 16, 72, 74, (206, 142, 88))
    for i in range(12):
        p.box(x0 - 20 + i * 2, x1 + 20 - i * 2, 71 - i, 72 - i, (196, 72, 62) if i % 4 else (146, 46, 54))
    return p.image().convert("RGB")


def inis(p, t):
    s = memo("shaft", _shaft)
    y = 104 + (900 - 104 - 70) * p                                           # asansörün tabanı
    cam = max(0, min(900 - H, y - 118))
    o = s.crop((0, int(cam), W, int(cam) + H)).convert("RGBA")
    ly = y - cam + .8 * math.sin(t * 5)
    q = ImageDraw.Draw(o)
    q.line([(317, max(-1, 74 - cam)), (317, ly - 30)], fill=(206, 170, 118))
    q.line([(318, max(-1, 74 - cam)), (318, ly - 30)], fill=(128, 92, 70))
    if cam < 80:
        w = 317, 74 - cam
        q.ellipse((w[0] - 6, w[1] - 6, w[0] + 6, w[1] + 6), fill=(76, 60, 70), outline=(40, 28, 40))
        for i in range(3):
            a = t * 4 + i * 2.09
            q.line([w, (w[0] + 5 * math.cos(a), w[1] + 5 * math.sin(a))], fill=(196, 200, 214))
    r = np.random.RandomState(8)
    for i in range(60):                                                      # cevher parıltıları
        x, yy, f = r.randint(4, W), r.randint(150, 890), r.rand() * 6
        yy -= cam
        if 0 < yy < H and not 284 < x < 350 and math.sin(t * 2.4 + f) > .9:
            q.line([(x - 2, yy), (x + 2, yy)], fill=(255, 255, 255))
            q.line([(x, yy - 2), (x, yy + 2)], fill=(255, 255, 255))
    for i in range(4):
        bx, by = 120 + 60 * math.sin(t * (.6 + .1 * i) + i * 2), 330 + 6 * math.sin(t * 3 + i) - cam
        if -10 < by < H + 10:
            paste(o, "bat_%d" % (int(t * 8 + i) % 2), bx, by)
    dk = min(1, max(0, (cam - 60) / 160.0))
    a = np.asarray(o.convert("RGB"), float)
    yy, xx = np.mgrid[0:H, 0:W]
    size(W, H)
    v = 1 - M.steps(1 - np.hypot(xx - 317, (yy - ly + 14)) / (178 + 4 * math.sin(t * 7)), 9)
    a = a * (1 - dk * .62 * v)[..., None]
    a += (M.steps(1 - np.hypot(xx - 317, yy - ly + 20) / 80.0, 6) * dk)[..., None] * np.array([70, 44, 8])
    o = Image.fromarray(np.clip(a, 0, 255).astype("uint8")).convert("RGBA")
    q = ImageDraw.Draw(o)
    q.rectangle((293, ly - 1, 341, ly + 4), fill=(112, 70, 52), outline=(56, 34, 44))
    q.line([(294, ly), (340, ly)], fill=(214, 150, 94))
    for x in (295, 338):
        q.rectangle((x, ly - 30, x + 1, ly), fill=(134, 138, 158))
    q.rectangle((293, ly - 33, 341, ly - 30), fill=(150, 96, 62), outline=(56, 34, 44))
    paste(o, "player_down_0", 313, ly)
    paste(o, "chest", 330, ly)
    q.rectangle((320, ly - 28, 323, ly - 24), fill=(255, 236, 150), outline=(120, 80, 50))
    return o.convert("RGB")


# ---------------------------------------------------------------- 4. çizilen harita
PT = [(118, 158), (140, 140), (134, 120), (160, 104), (190, 112), (206, 134), (232, 142), (254, 124), (250, 104), (278, 92), (306, 100), (322, 124), (346, 132)]


def _table():
    YY, XX = size(W, H)
    p = M.Pic()
    pl = YY // 27
    v = M.noise2(3, 40, 3) * .55 + ((pl * 37) % 11) / 24.0
    p.put(YY >= 0, M.ramp(v, [(120, 74, 56), (100, 60, 52), (82, 48, 48), (66, 38, 46)]))
    p.put(YY % 27 == 0, (44, 26, 38))
    p.put(YY % 27 == 1, (142, 92, 66))
    return p.image().convert("RGB")


def _maps():
    YY, XX = size(W, H)
    x0, x1, y0, y1 = 82, 386, 62, 182
    e = (M.noise2(5, 5) - .5) * 5
    pa = (XX > x0 + e) & (XX < x1 + e) & (YY > y0 + e) & (YY < y1 + e)
    n = M.noise2(8, 14) * .6 + M.noise2(9, 4) * .4
    ed = np.minimum(np.minimum(XX - x0, x1 - XX), np.minimum(YY - y0, y1 - YY)) / 16.0
    a = M.Pic()
    a.put(np.roll(np.roll(pa, 4, 0), 3, 1), (34, 20, 32), .6)
    a.put(grow(pa), (104, 66, 48))
    a.put(pa, M.ramp(np.clip(ed, 0, 1) * .8 + (n - .5) * .5, [(196, 146, 92), (222, 180, 120), (238, 204, 146), (246, 220, 166)]))
    ink = (96, 58, 46)
    blank = a.image()
    b = M.Pic()
    b.a, b.m = a.a.copy(), a.m.copy()
    ld = np.hypot((XX - 232) / 136.0, (YY - 122) / 50.0) + (M.noise2(12, 26) - .5) * .7 + (M.noise2(13, 9) - .5) * .25
    land = (ld < .92) & pa
    sea = pa & ~land & (ed > .22)
    b.put(sea, M.ramp((ld - .9) * 1.6 + (n - .5) * .3, [(150, 208, 200), (112, 184, 192), (84, 158, 182)]))
    b.put(land, M.ramp(n, [(214, 222, 128), (182, 206, 112), (156, 188, 102)]))
    b.put(land & (XX < 170) & (M.noise2(15, 20) > .3), M.ramp(n, [(120, 186, 104), (96, 164, 96), (80, 146, 92)]))
    b.put(land & (XX > 286) & (YY > 112), M.ramp(n, [(250, 222, 144), (240, 204, 122), (226, 186, 106)]))
    b.put(land & (YY < 100) & (XX > 180) & (XX < 290), M.ramp(n, [(252, 254, 255), (230, 238, 248), (208, 222, 240)]))
    co = grow(land) & ~land & pa
    b.put(co, ink)
    im = b.image()
    d = ImageDraw.Draw(im)
    for x, y, s in ((204, 92, 11), (222, 86, 14), (242, 92, 12), (262, 84, 10), (180, 90, 8)):
        d.polygon([(x - s, y + 6), (x, y - s), (x + s, y + 6)], fill=(160, 172, 200), outline=ink)
        d.polygon([(x, y - s), (x + s - 1, y + 5), (x + 2, y + 5)], fill=(118, 128, 168))
        d.polygon([(x, y - s + 1), (x - s // 3, y - s // 2), (x + s // 3, y - s // 2)], fill=(255, 255, 255))
    for x, y in ((112, 118), (122, 112), (130, 132), (112, 136), (146, 122), (124, 146), (150, 152), (162, 134), (104, 128)):
        d.rectangle((x, y, x, y + 3), fill=(110, 70, 52))
        d.polygon([(x - 5, y), (x, y - 10), (x + 5, y)], fill=(52, 138, 84), outline=ink)
    d.line([(236, 98), (226, 112), (232, 124), (216, 138), (222, 152), (212, 166)], fill=(76, 150, 196), width=3)
    for x, y in ((196, 148), (184, 142), (190, 156)):
        d.rectangle((x - 4, y - 3, x + 4, y + 3), fill=(236, 206, 156), outline=ink)
        d.polygon([(x - 6, y - 3), (x, y - 9), (x + 6, y - 3)], fill=(206, 84, 66), outline=ink)
    d.polygon([(296, 122), (308, 104), (320, 122)], fill=(236, 190, 96), outline=ink)
    d.polygon([(308, 104), (319, 121), (310, 121)], fill=(192, 140, 74))
    d.ellipse((288, 146, 304, 154), fill=(96, 184, 196), outline=ink)
    for x, y in ((104, 84), (124, 78), (358, 96), (352, 166), (116, 172)):
        d.arc((x - 4, y - 2, x, y + 2), 180, 360, fill=(230, 246, 244))
        d.arc((x, y - 2, x + 4, y + 2), 180, 360, fill=(230, 246, 244))
    d.line([(146, 82), (146, 72)], fill=ink)                                 # yelkenli
    d.polygon([(147, 72), (147, 80), (153, 80)], fill=(255, 250, 236), outline=ink)
    d.polygon([(139, 82), (155, 82), (151, 86), (143, 86)], fill=(156, 92, 60), outline=ink)
    return blank, im


def _route():
    o = []
    for (a, b), (c, e) in zip(PT, PT[1:]):
        n = max(1, int(math.hypot(c - a, e - b)))
        o += [(a + (c - a) * i / float(n), b + (e - b) * i / float(n)) for i in range(n)]
    return o + [PT[-1]]


def harita(p, t):
    o = memo("table", _table).copy()
    bl, full = memo("maps", _maps)
    R = memo("route", _route)
    k = int(p * (len(R) - 1))
    size(W, H)
    x, y = R[k]
    yy, xx = np.mgrid[0:H, 0:W]
    front = 82 + (386 - 82 + 26) * p                                         # soldan sağa boyanır
    m = (xx + (M.noise2(41, 14) - .5) * 34 + (M.noise2(42, 3) - .5) * 8) < front
    o.paste(bl.convert("RGB"), (0, 0), bl)
    a = np.asarray(full)[..., 3]
    o.paste(full.convert("RGB"), (0, 0), Image.fromarray(((m & (a > 0)) * 255).astype("uint8")))
    q = ImageDraw.Draw(o)
    for i in range(0, k, 6):
        q.rectangle((R[i][0] - 1, R[i][1] - 1, R[i][0] + 1, R[i][1] + 1), fill=(206, 58, 52))
    a, b = PT[-1]
    if p > .97:
        for d in (-1, 0, 1):
            q.line([(a - 5 + d, b - 5), (a + 5 + d, b + 5)], fill=(206, 40, 44))
            q.line([(a + 5 + d, b - 5), (a - 5 + d, b + 5)], fill=(206, 40, 44))
    cx, cy = 424, 124                                                        # pusula
    q.ellipse((cx - 24, cy - 22, cx + 26, cy + 28), fill=(40, 24, 36))
    q.ellipse((cx - 24, cy - 24, cx + 24, cy + 24), fill=(224, 164, 74), outline=(76, 44, 44))
    q.ellipse((cx - 19, cy - 19, cx + 19, cy + 19), fill=(250, 240, 214), outline=(140, 92, 56))
    for i in range(8):
        z = i * math.pi / 4
        q.line([(cx + 15 * math.cos(z), cy + 15 * math.sin(z)), (cx + 18 * math.cos(z), cy + 18 * math.sin(z))], fill=(140, 92, 56))
    z = math.atan2(PT[min(len(PT) - 1, 1 + int(p * 11.9))][1] - y, PT[min(len(PT) - 1, 1 + int(p * 11.9))][0] - x) + .18 * math.sin(t * 5)
    ux, uy = math.cos(z), math.sin(z)
    q.polygon([(cx + 14 * ux, cy + 14 * uy), (cx - 4 * uy, cy + 4 * ux), (cx + 4 * uy, cy - 4 * ux)], fill=(216, 60, 56))
    q.polygon([(cx - 14 * ux, cy - 14 * uy), (cx - 4 * uy, cy + 4 * ux), (cx + 4 * uy, cy - 4 * ux)], fill=(70, 84, 124))
    q.ellipse((cx - 2, cy - 2, cx + 2, cy + 2), fill=(255, 226, 140))
    kx, ky = 42, 150                                                         # mum
    q.ellipse((kx - 17, ky + 3, kx + 17, ky + 13), fill=(214, 152, 72), outline=(76, 44, 44))
    q.rectangle((kx - 6, ky - 26, kx + 6, ky + 7), fill=(250, 238, 208), outline=(130, 96, 80))
    q.rectangle((kx + 2, ky - 25, kx + 5, ky + 6), fill=(222, 200, 168))
    f = math.sin(t * 9) + .6 * math.sin(t * 15)
    q.polygon([(kx - 4, ky - 29), (kx + f, ky - 43 - f), (kx + 4, ky - 29), (kx, ky - 26)], fill=(255, 150, 54))
    q.polygon([(kx - 2, ky - 29), (kx + f * .5, ky - 37), (kx + 2, ky - 29), (kx, ky - 27)], fill=(255, 238, 150))
    j = 1.2 * math.sin(t * 13)                                               # tüy kalem
    fx, fy = x + j, y + j * .6
    q.line([(fx, fy), (fx + 9, fy - 13)], fill=(60, 40, 50), width=2)
    q.polygon([(fx + 7, fy - 9), (fx + 11, fy - 22), (fx + 28, fy - 44), (fx + 30, fy - 30), (fx + 20, fy - 14)], fill=(238, 244, 252), outline=(84, 92, 130))
    q.line([(fx + 8, fy - 11), (fx + 27, fy - 40)], fill=(150, 166, 204))
    a = np.asarray(o, float)
    v = M.steps(1 - np.hypot(xx - kx, (yy - ky + 34)) / (360 + 6 * f), 10)
    a = a * (.5 + .62 * v)[..., None] + (v ** 3)[..., None] * np.array([46, 24, 0])
    return Image.fromarray(np.clip(a, 0, 255).astype("uint8"))


# ---------------------------------------------------------------- yazı, çubuk ve logo (gerçek ekran çözünürlüğünde)
ALL = (("Yolculuk", yol, "orta"), ("Büyüyen ağaç", agac, "sol"), ("Yerin altına iniş", inis, "sol"), ("Çizilen harita", harita, "orta"))
MSG = ("Arazi hazırlanıyor…", "Ağaçlar dikiliyor…", "Canlılar yerleşiyor…", "Dünya hazır!")


def font(n, sz):
    return memo("f%s%d" % (n, sz), lambda: ImageFont.truetype(os.path.join(ROOT, "assets", "fonts", n + ".ttf"), sz))


def screen(i, p, t, w=1560):
    s = w / 1560.0
    h = int(720 * s)
    im = ALL[i][1](p, t).convert("RGB").resize((W * 5, H * 5), 0).resize((w, h), Image.BOX)
    pos = ALL[i][2]
    lw = int((470 if pos == "orta" else 560) * s)
    lg = memo("lg%d" % lw, lambda: Image.open(os.path.join(ROOT, "assets", "branding", "logo.png")).convert("RGBA").resize((lw, lw * 496 // 1152), 1))
    cx = w // 2 if pos == "orta" else int(400 * s)
    im.paste(lg, (cx - lw // 2, int((8 if pos == "orta" else 150) * s)), lg)
    d = ImageDraw.Draw(im)
    y = int((652 if pos == "orta" else 470) * s)
    bw = int((600 if pos == "orta" else 520) * s)
    f, g = font("FiraSans-SemiBold", int(24 * s)), font("FiraSans-Regular", int(19 * s))

    def text(ty, tx, fo):
        d.text((cx - d.textlength(tx, font=fo) / 2, ty), tx, font=fo, fill=(255, 250, 236), stroke_width=max(1, int(2 * s)), stroke_fill=(24, 20, 36))
    text(y - 36 * s, "%s  %%%d" % (MSG[min(3, int(p * 3))], round(p * 100)), f)
    x0, bh, e = cx - bw // 2, int(20 * s), max(1, int(3 * s))
    d.rectangle((x0 - 2 * e, y - 2 * e, x0 + bw + 2 * e, y + bh + 2 * e), fill=(38, 26, 40))
    d.rectangle((x0 - e, y - e, x0 + bw + e, y + bh + e), fill=(166, 112, 68))
    d.rectangle((x0, y, x0 + bw, y + bh), fill=(58, 38, 46))
    if p > 0:
        x1 = x0 + int(bw * p)
        d.rectangle((x0, y, x1, y + bh), fill=(240, 176, 62))
        d.rectangle((x0, y, x1, y + bh * 2 // 5), fill=(255, 218, 116))
        gx = x0 + int((t * 260 * s) % (bw + 80 * s) - 40 * s)
        a, b = max(x0, gx), min(x1, gx + int(26 * s))
        if b > a:
            d.rectangle((a, y, b, y + bh), fill=(255, 244, 196))
    text(y + bh + 14 * s, "İpucu: Ateşin yanında ısınırsın; gece soğuğuna dikkat et.", g)
    return im


if __name__ == "__main__":
    out, mode = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    for i in ([int(v) for v in sys.argv[3].split(",")] if len(sys.argv) > 3 else range(4)):
        if mode == "kare":
            for k, (p, t) in enumerate(((.08, .3), (.5, 2.1), (1.0, 4.4))):
                screen(i, p, t).save(os.path.join(out, "y%d_%d.png" % (i, k)))
        else:
            for k in range(60):
                screen(i, min(1, k / 52.0), k * .1, 780).save(os.path.join(out, "g%d_%03d.png" % (i, k)))
