"""1.0.0.4.4 hareketli yükleme ekranları (kullanıcı 2026-12-31: "Dördü de olsun", "1 olan sabit olsun", "Ekstra 6 tane daha
eklensin değiştirilebilir"). Çizimleri assets/yukleme/<id>/ altına yazar; hareketi ui/v1044_load.py oynatır.
python tools/make_v1044_load.py [id ...]"""
import json
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np                                                          # noqa: E402
from PIL import Image, ImageDraw, ImageFilter                    # noqa: E402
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


def _cloud(w, seed):
    size(80, 40)
    p = M.Pic()
    M.cloud(p, 40, 24, w, ((255, 255, 255), (244, 248, 252), (208, 224, 238)), seed)
    return p.image()


def _shaft():
    """468x900 dikey kesit."""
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



INK = (38, 26, 44)
OUT = {}


def P(w, h, *q):
    return poly(w, h, lambda d, s: d.polygon(s(q), fill=255))


def L(w, h, t, *q):
    return poly(w, h, lambda d, s: d.line(s(q), fill=255, width=int(t * 4), joint="curve"))


def E(cx, cy, rx, ry=None):
    return np.hypot((M.XX - cx) / float(rx), (M.YY - cy) / float(ry or rx)) < 1


def fill(p, m, cols, k=(.35, .65), o=INK, r=1, seed=3, n=.35, st=5):
    if not m.any():
        return m
    if o:
        p.put(grow(m, r), o)
    y, x = np.nonzero(m)
    v = (M.XX - x.min()) / float(x.max() - x.min() + 1) * k[0] + (M.YY - y.min()) / float(y.max() - y.min() + 1) * k[1] + (M.noise2(seed, st) - .5) * n
    p.put(m, M.ramp(v, cols))
    return m


def yaz(sid, ad, im):
    """RGB resimler 160 renge indirilir (dosya küçülsün), saydamlar olduğu gibi."""
    d = os.path.join(ROOT, "assets", "yukleme", sid)
    os.makedirs(d, exist_ok=True)
    if im.mode == "RGBA" and im.getextrema()[3][0] == 255:
        im = im.convert("RGB")
    if im.mode == "RGB":
        im = im.quantize(160, dither=0)
    im.save(os.path.join(d, ad + ".png"), optimize=True)


def serit(fs):
    """Kareleri yan yana tek resimde toplar."""
    o = Image.new("RGBA", (fs[0].width * len(fs), fs[0].height))
    for i, m in enumerate(fs):
        o.paste(m, (i * m.width, 0))
    return o


def kopya(sid, **ad):
    for k, v in ad.items():
        yaz(sid, k, M.spr(v))


def isik(o, x, y, r, taban, tavan):
    """Resme pişirilmiş ışık: uzakta taban, ortada tavan parlaklık."""
    a = np.asarray(o.convert("RGB"), float)
    yy, xx = np.mgrid[0:o.height, 0:o.width]
    size(o.width, o.height)
    v = M.steps(1 - np.hypot(xx - x, yy - y) / r, 10)
    return Image.fromarray(np.clip(a * (taban + (tavan - taban) * v)[..., None] + (v ** 3)[..., None] * np.array([46, 24, 0]), 0, 255).astype("uint8"))


# ---------------------------------------------------------------- 1-4: onaylanan dört sahne
def yol():
    yaz("yol", "yol", _road())
    yaz("yol", "cadir", _tent())
    for i, c in enumerate(((134, 126, 138), (255, 214, 104))):
        m = Image.new("RGBA", (11, 7))
        q = ImageDraw.Draw(m)
        q.ellipse((0, 0, 10, 6), fill=(62, 50, 60))
        q.ellipse((1, 1, 9, 4), fill=c)
        yaz("yol", "tas%d" % i, m)
    kopya("yol", ates0="campfire_lit", ates1="campfire_lit2", kurt0="wolf_0", kurt1="wolf_1")


def agac():
    yaz("agac", "tepe", _hill())
    fs = [_tree(k / 16.0) for k in range(17)]
    b = [f.getbbox() for f in fs]
    x0, y0, x1, y1 = min(q[0] for q in b), min(q[1] for q in b), max(q[2] for q in b), 170
    print("agac kare", x1 - x0, y1 - y0, "kok", 100 - x0, 166 - y0)
    yaz("agac", "agac", serit([f.crop((x0, y0, x1, y1)) for f in fs]))
    for i, w in enumerate((44, 34, 30)):
        yaz("agac", "bulut%d" % i, _cloud(w, i))
    kopya("agac", tavsan0="rabbit_0", tavsan1="rabbit_1")


def inis():
    yaz("inis", "kuyu", _shaft())
    w, h = 960, 440                                                          # fenerin dışındaki karanlık
    yy, xx = np.mgrid[0:h, 0:w]
    size(w, h)
    v = 1 - M.steps(1 - np.hypot(xx - w / 2, yy - h / 2) / 178.0, 9)
    a = np.zeros((h, w, 4), "uint8")
    a[..., :3] = (10, 6, 24)
    a[..., 3] = (v * 158).astype("uint8")
    yaz("inis", "karanlik", Image.fromarray(a))
    m = Image.new("RGBA", (52, 40))
    q = ImageDraw.Draw(m)
    q.rectangle((2, 33, 50, 38), fill=(112, 70, 52), outline=(56, 34, 44))
    q.line([(3, 34), (49, 34)], fill=(214, 150, 94))
    for x in (4, 47):
        q.rectangle((x, 4, x + 1, 33), fill=(134, 138, 158))
    q.rectangle((2, 1, 50, 4), fill=(150, 96, 62), outline=(56, 34, 44))
    q.rectangle((29, 6, 32, 10), fill=(255, 236, 150), outline=(120, 80, 50))
    yaz("inis", "asansor", m)
    kopya("inis", sandik="chest", yarasa0="bat_0", yarasa1="bat_1")


def harita():
    t = _table()
    bl, full = _maps()
    t.paste(bl.convert("RGB"), (0, 0), bl)
    yaz("harita", "masa", isik(t, 42, 116, 366, .5, 1.12))
    f = Image.new("RGBA", full.size)
    f.paste(isik(full.convert("RGB"), 42, 116, 366, .5, 1.12), (0, 0), Image.fromarray(((np.asarray(full)[..., 3] > 200) * 255).astype("uint8")))
    yaz("harita", "harita", f.crop((76, 56, 396, 190)))
    m = Image.new("RGBA", (54, 56))
    q = ImageDraw.Draw(m)
    q.ellipse((1, 3, 51, 53), fill=(40, 24, 36))
    q.ellipse((1, 1, 49, 49), fill=(206, 148, 70), outline=(76, 44, 44))
    q.ellipse((6, 6, 44, 44), fill=(236, 224, 196), outline=(140, 92, 56))
    for i in range(8):
        z = i * math.pi / 4
        q.line([(25 + 15 * math.cos(z), 25 + 15 * math.sin(z)), (25 + 18 * math.cos(z), 25 + 18 * math.sin(z))], fill=(140, 92, 56))
    yaz("harita", "pusula", m)
    size(32, 12)
    p = M.Pic()
    fill(p, P(32, 12, (31, 6), (16, 1), (16, 11)), [(255, 120, 100), (216, 60, 56)])
    fill(p, P(32, 12, (1, 6), (16, 1), (16, 11)), [(110, 130, 176), (70, 84, 124)])
    p.put(E(16, 6, 2.4), (255, 226, 140))
    yaz("harita", "ibre", p.image())
    m = Image.new("RGBA", (38, 42))
    q = ImageDraw.Draw(m)
    q.ellipse((1, 30, 36, 41), fill=(214, 152, 72), outline=(76, 44, 44))
    q.rectangle((13, 3, 25, 36), fill=(250, 238, 208), outline=(130, 96, 80))
    q.rectangle((21, 4, 24, 35), fill=(222, 200, 168))
    yaz("harita", "mum", m)
    fs = []
    for f in (-1.4, 0, 1.4, .4):
        size(12, 20)
        p = M.Pic()
        p.put(P(12, 20, (2, 15), (6 + f, 1 + abs(f)), (10, 15), (6, 19)), (255, 150, 54))
        p.put(P(12, 20, (4, 16), (6 + f * .6, 7), (8, 16), (6, 19)), (255, 240, 160))
        fs.append(p.image())
    yaz("harita", "alev", serit(fs))
    size(36, 48)
    p = M.Pic()
    p.put(L(36, 48, 2, (1, 46), (11, 32)), (60, 40, 50))
    fill(p, P(36, 48, (8, 37), (12, 25), (28, 2), (32, 16), (21, 32)), [(255, 255, 255), (232, 240, 252), (196, 208, 232)], o=(84, 92, 130))
    p.put(L(36, 48, 1, (9, 36), (28, 8)), (150, 166, 204))
    yaz("harita", "tuy", p.image())


# ---------------------------------------------------------------- 5. denizaltı dalışı
def denizalti():
    h = 900
    YY, XX = size(W, h)
    p = M.Pic()
    n = M.noise2(4, 26, 12) * .6 + M.noise2(5, 7) * .4
    p.put(YY >= 0, M.ramp(YY / 900.0 + (n - .5) * .05, [(126, 226, 226), (72, 190, 214), (44, 146, 196), (30, 104, 168), (26, 74, 136), (22, 50, 104), (18, 34, 78), (14, 22, 56), (10, 14, 38)]))
    for x, w, a in ((60, 30, .3), (170, 44, .26), (300, 34, .3), (410, 50, .22)):
        k = np.abs(XX - x + YY * .34) < w * (.35 + YY / 420.0)
        f = np.clip(1 - YY / 300.0, 0, 1) * a
        p.a = np.where(k[..., None], p.a * (1 - f[..., None]) + np.array((226, 255, 246)) * f[..., None], p.a)
    WAL = [((96, 150, 150), (66, 118, 132), (46, 90, 114)), ((60, 92, 128), (44, 68, 106), (32, 50, 86)), ((40, 48, 84), (28, 34, 66), (20, 24, 50))]
    r1, r2 = np.random.RandomState(7).rand(16), np.random.RandomState(8).rand(16)
    yy = np.arange(h)
    for j, (sd, base, amp) in enumerate(((0, 26, 46), (1, 26, 46))):
        k = yy * 14 / float(h)
        i = k.astype(int)
        f = M._smooth(k - i)
        q = (r1 if sd == 0 else r2)
        ed = base + amp * (q[i] * (1 - f) + q[np.minimum(i + 1, 15)] * f) + (np.repeat(np.random.RandomState(sd).rand(h // 5 + 1), 5)[:h] - .5) * 9
        m = XX < ed[:, None] if sd == 0 else XX > W - ed[:, None]
        for z, c in enumerate(WAL):
            b = m & (YY >= z * 300) & (YY < (z + 1) * 300 + 40)
            p.put(b, M.ramp(np.abs(XX - (0 if sd == 0 else W)) / 80.0 * -.5 + .6 + (n - .5) * 1.1, c))
        e = m & ~np.roll(m, 1, 0)
        p.a[e] = np.minimum(255, p.a[e] * 1.35)
        for y in range(40, h - 40, 46):                                      # yosun ve mercan çıkıntıları
            x = ed[y] if sd == 0 else W - ed[y]
            s_ = 1 if sd == 0 else -1
            d = y / float(h)
            c = [(250, 118, 128), (255, 190, 92), (190, 120, 232), (96, 220, 190)][(y // 46) % 4]
            c = tuple(int(v * (1 - d * .55)) for v in c)
            for b, (dx, r_) in enumerate(((2, 5.5), (7, 4.5), (11, 3.2), (5, 3.4))):       # yumrulu mercan
                m2 = E(x + s_ * dx, y - (0, 4, 1, -5)[b], r_, r_ * .85)
                p.put(grow(m2), tuple(v // 3 for v in c))
            for b, (dx, r_) in enumerate(((2, 5.5), (7, 4.5), (11, 3.2), (5, 3.4))):
                m2 = E(x + s_ * dx, y - (0, 4, 1, -5)[b], r_, r_ * .85)
                p.put(m2, M.ramp((YY - y + 6) / 12.0 + (n - .5) * .8, [tuple(min(255, v + 50) for v in c), c, tuple(int(v * .65) for v in c)]))
    # batık gemi (orta derinlik, solda)
    HU = [(136, 104, 104), (98, 74, 86), (66, 50, 70)]
    m = P(W, h, (62, 486), (150, 498), (142, 526), (84, 526))
    fill(p, m, HU, o=(24, 24, 48))
    for x in (84, 104, 124):
        p.box(x, x + 5, 508, 512, (24, 28, 56))
    fill(p, L(W, h, 3, (106, 492), (118, 444)), HU, o=(24, 24, 48))
    p.put(P(W, h, (117, 450), (138, 470), (112, 478)), (112, 122, 146))
    # dip: kum, bacalar, hazine, sütunlar
    g = (872 - M.noise(9, 50) * 14).astype(int)
    p.put(YY >= g[None, :], M.ramp((YY - 860) / 44.0 + (n - .5) * .7, [(112, 108, 140), (80, 78, 114), (54, 54, 88), (36, 36, 66)]))
    for x, t in ((352, 52), (372, 38), (396, 60)):
        fill(p, P(W, h, (x - 6, 880 - t), (x + 6, 880 - t), (x + 8, 880), (x - 8, 880)), [(150, 156, 184), (104, 110, 146), (70, 74, 112)], o=(20, 20, 44))
        p.box(x - 8, x + 9, 877 - t, 881 - t, (170, 176, 202))
    for x, t in ((120, 26), (136, 36), (154, 22)):
        fill(p, P(W, h, (x - 3, 880 - t), (x + 3, 880 - t), (x + 9, 882), (x - 9, 882)), [(100, 66, 82), (70, 46, 70), (46, 32, 56)], o=(20, 16, 40))
        p.box(x - 2, x + 3, 880 - t, 882 - t, (255, 160, 70))
    r = np.random.RandomState(5)
    for _ in range(80):                                                      # derinde ışıyan noktalar
        x, y = r.randint(20, W - 20), r.randint(520, 880)
        p.px(x, y, [(120, 246, 236), (190, 150, 255), (140, 255, 170)][r.randint(3)], .8)
    yaz("denizalti", "deniz", p.image())
    d = os.path.join(ROOT, "assets", "menu", "deniz")
    for a, b in (("denizalti0", "alti0"), ("denizalti1", "alti1"), ("sari0", "sari0"), ("sari1", "sari1"), ("mavi0", "mavi0"), ("mavi1", "mavi1")):
        yaz("denizalti", b, Image.open(os.path.join(d, a + ".png")).convert("RGBA"))
    for f in range(2):
        w, h = 58, 30                                                        # köpekbalığı (sola bakar)
        size(w, h)
        p = M.Pic()
        t = 3 if f else -3
        m = P(w, h, (2, 15), (14, 8), (30, 7), (46, 13), (56, 4 + t), (52, 15), (56, 25 + t), (46, 17), (30, 22), (12, 21)) | P(w, h, (24, 8), (32, 0), (34, 9)) | P(w, h, (22, 20), (32, 29), (31, 19))
        fill(p, m, [(150, 176, 206), (104, 132, 172), (70, 94, 136)], o=(26, 34, 66), k=(.1, .7))
        p.put(m & (M.YY > 17) & (M.XX < 40) & (M.YY < 22), (222, 232, 242))
        p.box(9, 11, 12, 14, (20, 24, 44))
        yaz("denizalti", "kopek%d" % f, p.image())
        w, h = 34, 28                                                        # fener balığı
        size(w, h)
        p = M.Pic()
        m = E(16, 17, 12, 9) | P(w, h, (25, 16), (33, 8 + t), (31, 17), (33, 26 + t))
        fill(p, m, [(126, 86, 128), (88, 58, 104), (56, 38, 78)], o=(20, 14, 40))
        p.put(P(w, h, (3, 18), (15, 19), (6, 25)), (24, 14, 36))
        for x in (5, 8, 11):
            p.put(P(w, h, (x, 18), (x + 2, 18), (x + 1, 22)), (240, 246, 236))
        p.put(E(10, 13, 2.6), (246, 250, 214))
        p.box(9, 11, 12, 14, (20, 14, 40))
        p.put(L(w, h, 1, (14, 9), (9, 2), (4, 3)), (126, 86, 128))
        p.put(E(3, 5, 2.6), (190, 255, 220))
        yaz("denizalti", "fener%d" % f, p.image())
        w, h = 22, 30                                                        # denizanası
        size(w, h)
        p = M.Pic()
        q = 1.0 + .1 * f
        for i in range(5):
            x = 4 + i * 3.5
            p.put(L(w, h, 1, (x, 11), (x + (1 if f else -1), 18), (x - (1 if f else -1), 24), (x, 29 - (i % 2) * 4)), (190, 130, 240))
        p.put(E(11, 11, 10 / q, 9 * q) & (M.YY < 12), (150, 96, 220))
        p.put(E(11, 11, 8.6 / q, 7.6 * q) & (M.YY < 11), (214, 164, 255))
        p.put(E(8, 7, 2.4, 1.6), (255, 240, 255))
        yaz("denizalti", "ana%d" % f, p.image())


# ---------------------------------------------------------------- 6. taş taş kurulan ev
def ev():
    YY, XX = size(W, H)
    p = M.Pic()
    p.put(YY >= 0, M.ramp(YY / 150.0, [(92, 170, 230), (140, 204, 240), (194, 230, 240), (246, 238, 204)]))
    for x, y, w in ((60, 40, 60), (236, 30, 46), (420, 46, 64)):
        M.cloud(p, x, y, w, ((255, 255, 255), (240, 248, 252), (202, 224, 238)), x)
    M.mountain(p, 14, 158, 54, 120, ((146, 182, 204), (118, 158, 190), (98, 136, 174)), None)
    M.forest(p, 17, 166, 14, 100, 90, 18, 40, ((102, 182, 120), (58, 142, 100), (36, 108, 90), (84, 60, 56)))
    h = (174 - M.noise(5, 70) * 4).astype(int)
    M.grass(p, h, [(206, 232, 114), (142, 200, 90), (84, 160, 84), (50, 118, 82), (34, 88, 78)], 12, 380, 4)
    p.put(E(338, 186, 84, 11), M.ramp(M.noise2(4, 5, 3), [(214, 170, 116), (192, 146, 98), (164, 118, 82)]))
    for x, y in ((246, 188), (254, 191), (250, 182), (430, 186)):             # taş yığını
        fill(p, E(x, y, 6, 4.4), [(206, 210, 224), (160, 166, 188), (116, 120, 148)], o=(56, 52, 76))
    for i in range(4):                                                       # keresteler
        fill(p, P(W, H, (408, 184 - i * 3), (446, 180 - i * 3), (446, 183 - i * 3), (408, 187 - i * 3)), [(226, 160, 100), (182, 116, 72)], o=(74, 42, 44))
    yaz("ev", "arsa", p.image())
    w, h = 148, 132
    YY, XX = size(w, h)
    o = np.full((h, w), 9.0)                                                 # her pikselin yerine konduğu an
    c = np.zeros((h, w, 3))
    ST = [(216, 212, 220), (180, 178, 196), (142, 140, 166), (108, 104, 134)]
    x0, x1, y0, y1 = 24, 124, 72, 126
    rs = np.random.RandomState(4)
    def koy(m, col, t):
        c[m] = col if np.ndim(col) == 1 else col[m]
        o[m] = t
    n = M.noise2(3, 4)
    kap = (XX >= 62) & (XX < 82) & (YY >= 92) & (YY < y1)
    pen = ((np.abs(XX - 43) < 9) | (np.abs(XX - 105) < 9)) & (YY >= 88) & (YY < 106)
    rows = 9
    for j in range(rows):                                                    # duvar taşları
        b = y1 - (j + 1) * 6
        x = x0 - (j % 2) * 5
        i = 0
        while x < x1:
            q = int(rs.randint(9, 14))
            m = (XX >= max(x, x0)) & (XX < min(x + q, x1)) & (YY >= b) & (YY < b + 6) & ~kap & ~pen
            t = .02 + .46 * (j + (x - x0) / 100.0) / rows
            koy(m, M.ramp((YY - b) / 7.0 * .6 + rs.rand() * .5 + (n - .5) * .3, ST), t)
            koy(m & ((XX == x) | (YY == b + 5)), np.array((92, 86, 114)), t)
            x += q
            i += 1
    gb = P(w, h, (74, 34), (124, 72), (24, 72))
    WD = [(226, 164, 104), (190, 124, 76), (148, 90, 62)]
    k = (XX // 8)
    koy(gb, M.ramp((XX % 8) / 9.0 + (n - .5) * .4, WD), 0)
    for i in range(16):
        o[gb & (k == i)] = .50 + .012 * i
    koy(gb & (XX % 8 == 0), np.array((104, 60, 52)), 0)
    for i in range(16):
        o[gb & (k == i)] = .50 + .012 * i
    dr = kap
    koy(dr, M.ramp((XX % 5) / 6.0 + (n - .5) * .3, [(182, 100, 72), (146, 74, 62), (108, 52, 54)]), .70)
    koy(dr & ((XX < 64) | (XX > 79) | (YY < 94)), np.array((92, 54, 50)), .70)
    koy(E(78, 110, 1.6), np.array((255, 220, 120)), .70)
    for i, x in enumerate((43, 105)):
        q = pen & (np.abs(XX - x) < 9)
        koy(q, np.array((74, 104, 146)), .74 + i * .03)
        koy(q & ((XX + YY) % 13 < 3), np.array((120, 158, 196)), .74 + i * .03)
        koy(q & ((np.abs(XX - x) < 1) | (np.abs(YY - 97) < 1) | (np.abs(XX - x) > 7) | (YY < 90) | (YY > 103)), np.array((214, 150, 94)), .74 + i * .03)
    ch = (XX >= 98) & (XX < 112) & (YY >= 26) & (YY < 64)
    koy(ch, M.ramp((YY % 6) / 8.0 + ((XX + (YY // 6 % 2) * 4) % 8 < 1) * .5 + (n - .5) * .3, [(206, 116, 98), (170, 84, 80), (124, 58, 68)]), .94)
    koy(ch & (YY < 30), np.array((226, 220, 226)), .94)
    rf = P(w, h, (74, 20), (138, 70), (132, 80), (74, 36), (16, 80), (10, 70))
    RT = [(244, 124, 98), (212, 82, 78), (166, 54, 68)]
    dd = np.abs(XX - 74)
    koy(rf, M.ramp(((dd + YY) % 7) / 8.0 + (n - .5) * .35, RT), .8)
    for i in range(9):                                                       # çatı uçlardan ortaya
        o[rf & (dd >= 64 - (i + 1) * 7.2) & (dd < 64 - i * 7.2 + 1)] = .80 + .015 * i
    fs = []
    for f in range(29):
        p = M.Pic()
        m = o <= f / 28.0 + 1e-6
        if f:
            p.put(grow(m) & ~m, (58, 36, 48))
            p.put(m, c)
        fs.append(p.image())
    yaz("ev", "ev", serit(fs))
    p = M.Pic()                                                              # yanan pencereler
    q = pen & ~((np.abs(XX - 43) < 1) | (np.abs(XX - 105) < 1) | (np.abs(YY - 97) < 1) | (YY < 90) | (YY > 103) | ((np.abs(XX - 43) > 7) & (XX < 74)) | ((np.abs(XX - 105) > 7) & (XX > 74)))
    p.put(q, M.ramp((YY - 88) / 20.0, [(255, 252, 206), (255, 226, 128), (250, 180, 84)]))
    yaz("ev", "isik", p.image())
    size(12, 9)
    p = M.Pic()
    fill(p, P(12, 9, (2, 2), (10, 1), (11, 7), (1, 7)), ST, o=(74, 66, 92))
    yaz("ev", "tas", p.image())
    kopya("ev", tavuk0="chicken_0", tavuk1="chicken_1")


# ---------------------------------------------------------------- 7. dört mevsim
def mevsim():
    PAL = (dict(sky=[(120, 196, 238), (168, 220, 244), (214, 238, 240), (252, 238, 224)], mt=((166, 196, 220), (136, 170, 204), (114, 148, 188)), sn=.45,
                pn=((132, 206, 124), (82, 166, 102), (48, 126, 90), (92, 64, 58)), gr=[(214, 240, 126), (156, 214, 100), (98, 176, 92), (58, 134, 88), (40, 100, 82)],
                lf=[(255, 232, 240), (255, 190, 214), (244, 142, 184), (206, 98, 154)], fl=((255, 120, 150), (255, 220, 110), (240, 240, 255)), rf=[(238, 124, 98), (206, 84, 78), (160, 56, 68)]),
           dict(sky=[(56, 150, 230), (104, 188, 244), (164, 218, 248), (230, 244, 232)], mt=((130, 172, 190), (100, 146, 172), (78, 122, 156)), sn=0,
                pn=((92, 184, 104), (50, 142, 88), (28, 104, 80), (84, 58, 54)), gr=[(190, 224, 92), (124, 192, 78), (66, 152, 78), (38, 112, 78), (26, 82, 74)],
                lf=[(178, 232, 98), (104, 196, 84), (52, 152, 80), (28, 108, 78)], fl=((255, 236, 120), (255, 150, 70), (130, 150, 255)), rf=[(238, 124, 98), (206, 84, 78), (160, 56, 68)]),
           dict(sky=[(126, 142, 196), (182, 172, 204), (238, 196, 176), (255, 222, 164)], mt=((184, 160, 180), (152, 130, 162), (124, 104, 142)), sn=.25,
                pn=((176, 170, 88), (136, 128, 76), (96, 96, 74), (84, 58, 54)), gr=[(238, 206, 110), (212, 164, 84), (172, 122, 74), (126, 88, 70), (92, 66, 66)],
                lf=[(255, 216, 98), (250, 156, 62), (218, 96, 52), (160, 58, 52)], fl=((236, 110, 50), (255, 180, 70), (190, 70, 50)), rf=[(238, 124, 98), (206, 84, 78), (160, 56, 68)]),
           dict(sky=[(112, 134, 184), (156, 176, 212), (198, 212, 232), (232, 236, 244)], mt=((222, 232, 246), (190, 206, 232), (158, 178, 214)), sn=.9,
                pn=((104, 160, 158), (66, 122, 136), (42, 90, 114), (70, 54, 62)), gr=[(255, 255, 255), (234, 243, 253), (206, 222, 243), (170, 192, 226), (140, 164, 206)],
                lf=None, fl=(), rf=[(255, 255, 255), (228, 238, 252), (188, 206, 238)]))
    for i, c in enumerate(PAL):
        YY, XX = size(W, H)
        p = M.Pic()
        p.put(YY >= 0, M.ramp(YY / 130.0, c["sky"]))
        for x, y, w in ((70, 34, 58), (330, 24, 66), (440, 50, 46)):
            M.cloud(p, x, y, w, ((255, 255, 255), (244, 246, 252), (208, 216, 234)), x)
        M.mountain(p, 22, 150, 74, 130, c["mt"], ((255, 255, 255), (222, 232, 248)) if c["sn"] else None, line=1 - c["sn"] if c["sn"] else .5)
        M.forest(p, 25, 150, 12, 90, 80, 14, 30, c["pn"], ((252, 254, 255), (212, 226, 246)) if i == 3 else None)
        lk = (YY >= 146) & (YY < 166)
        p.put(lk, M.ramp((YY - 146) / 20.0 + (M.noise2(6, 30, 2) - .5) * .5, [(236, 246, 252), (206, 226, 244), (176, 204, 234)] if i == 3 else [M.A3(c["sky"][2]) * .95, M.A3(c["sky"][1]) * .85, M.A3(c["sky"][0]) * .75]))
        h = (164 - M.noise(5, 80) * 6 - 5 * np.exp(-((M.XS - 110) / 50.0) ** 2)).astype(int)
        M.grass(p, h, c["gr"], 31, 90 if i == 3 else 420, 0 if i == 3 else 4)
        r = np.random.RandomState(8)
        for _ in range(120 if c["fl"] else 0):
            x, y = r.randint(0, W), r.randint(170, H)
            q = c["fl"][r.randint(len(c["fl"]))]
            p.px(x, y, q)
            p.px(x + 1, y, q)
            p.px(x, y - 1, q)
        # büyük ağaç
        BR = [(178, 122, 84), (134, 86, 66), (94, 58, 58)]
        tr = P(W, H, (103, 106), (117, 106), (118, 146), (128, 170), (92, 170), (102, 146))
        for a, b, t in (((108, 128), (80, 92), 6), ((112, 126), (140, 88), 6), ((110, 118), (110, 70), 6), ((88, 102), (66, 90), 3), ((132, 100), (156, 92), 3), ((110, 84), (94, 62), 3), ((111, 84), (128, 60), 3)):
            tr |= L(W, H, t, a, b)
        fill(p, tr, BR, o=(46, 32, 46))
        if c["lf"]:
            m = np.zeros((H, W), bool)
            for x, y, q in ((110, 62, 28), (82, 76, 22), (138, 74, 22), (62, 92, 14), (158, 90, 14), (98, 88, 18), (124, 88, 18)):
                m |= np.hypot(XX - x, YY - y) < q
            hole = (M.noise2(40, 7) > .86) if i == 2 else np.zeros((H, W), bool)
            m &= ~hole
            p.put(grow(m, 1), tuple(int(v * .5) for v in c["lf"][-1]))
            p.put(m, M.ramp((YY - 34) / 74.0 * .8 + (XX - 110) / 200.0 + (M.noise2(41, 6) - .5) * .7, c["lf"]))
        else:
            sn = np.roll(tr, -1, 0) & ~tr
            for q in (0, -1):
                p.put(np.roll(sn, q, 0) & (YY < 150), (255, 255, 255))
        # kulübe
        hx = 356
        wl = P(W, H, (hx - 34, 132), (hx + 34, 132), (hx + 34, 172), (hx - 34, 172)) | P(W, H, (hx, 100), (hx + 34, 133), (hx - 34, 133))
        fill(p, wl, [(230, 176, 118), (196, 136, 88), (152, 98, 70)], o=(62, 40, 48))
        p.put(wl & (YY % 7 == 0), (128, 80, 62))
        ch = (XX >= hx + 14) & (XX < hx + 24) & (YY >= 88) & (YY < 118)
        fill(p, ch, [(196, 116, 104), (150, 80, 84)], o=(62, 40, 48))
        fill(p, P(W, H, (hx, 90), (hx + 46, 134), (hx + 40, 141), (hx, 104), (hx - 40, 141), (hx - 46, 134)), c["rf"], o=(62, 40, 48))
        fill(p, P(W, H, (hx - 7, 148), (hx + 7, 148), (hx + 7, 172), (hx - 7, 172)), [(160, 88, 70), (118, 60, 58)], o=(62, 40, 48))
        for x in (hx - 22, hx + 22):
            q = (np.abs(XX - x) < 7) & (YY >= 146) & (YY < 158)
            p.put(grow(q), (92, 56, 52))
            p.put(q, (255, 230, 140) if i >= 2 else (150, 206, 232))
            p.put(q & ((XX == x) | (YY == 152)), (92, 56, 52))
        for x in range(226, 306, 14):                                        # çit
            p.box(x, x + 3, 158, 172, (196, 142, 94))
            p.box(x + 2, x + 3, 158, 172, (128, 84, 66))
            if i == 3:
                p.box(x - 1, x + 4, 156, 158, (255, 255, 255))
        p.box(222, 306, 162, 164, (176, 122, 82))
        p.box(222, 306, 167, 169, (150, 100, 74))
        if i == 3:                                                           # kardan adam
            for y, q in ((158, 10), (144, 7.4), (133, 5.4)):
                p.put(E(196, y, q + 1), (120, 144, 192))
                p.put(E(196, y, q), M.ramp((YY - y + q) / (2.0 * q), [(255, 255, 255), (226, 236, 250)]))
            p.put(P(W, H, (196, 133), (206, 135), (196, 136)), (250, 140, 60))
            p.box(193, 195, 130, 132, (40, 34, 56))
            p.box(198, 200, 130, 132, (40, 34, 56))
            p.box(190, 203, 138, 141, (222, 70, 74))
        elif i == 2:
            for x in (188, 200, 212):
                p.put(E(x, 165, 7, 5.4), (120, 56, 44))
                p.put(E(x, 165, 6, 4.6), M.ramp((XX - x + 6) / 12.0, [(255, 178, 74), (242, 130, 50), (200, 88, 46)]))
                p.box(x, x + 2, 163, 166, (96, 132, 66))
        elif i == 1:
            for x in (186, 198, 210):
                for q in range(16):
                    p.box(x, x + 1, 158 + q, 159 + q, (62, 140, 76))
                p.put(E(x, 155, 5), (255, 206, 70))
                p.put(E(x, 155, 2.2), (134, 82, 56))
        else:
            for x, q in ((186, (255, 108, 132)), (196, (255, 214, 96)), (206, (206, 130, 250)), (214, (255, 108, 132))):
                p.box(x, x + 1, 162, 172, (72, 160, 84))
                p.put(P(W, H, (x - 3, 156), (x, 159), (x + 3, 156), (x + 3, 163), (x - 3, 163)), q)
        yaz("mevsim", "m%d" % i, p.image())
    size(7, 7)
    for i, (a, b) in enumerate((((255, 206, 226), (240, 150, 190)), ((255, 240, 160), (120, 170, 255)), ((250, 160, 62), (214, 84, 48)), ((255, 255, 255), (226, 238, 252)))):
        p = M.Pic()
        if i == 1:                                                           # kelebek
            p.put(E(1.6, 2, 2) | E(5, 2, 2), b)
            p.box(3, 4, 0, 6, (52, 44, 70))
        elif i == 3:
            p.put(E(3, 3, 2), a)
        else:
            p.put(P(7, 7, (0, 3), (3, 0), (6, 3), (3, 6)), a)
            p.put(P(7, 7, (3, 3), (6, 3), (3, 6)), b)
        yaz("mevsim", "p%d" % i, p.image())


# ---------------------------------------------------------------- 8. kervan
def kervan():
    YY, XX = size(W, H)
    p = M.Pic()
    p.put(YY >= 0, M.ramp(YY / 130.0, [(92, 176, 232), (150, 208, 236), (224, 228, 210), (255, 224, 164), (255, 204, 136)]))
    M.mountain(p, 33, 140, 44, 150, ((226, 162, 132), (200, 130, 116), (172, 104, 104)), None)
    for k, (sd, b, am, st, c) in enumerate(((35, 146, 26, 130, [(255, 220, 150), (244, 194, 122), (222, 162, 102)]), (38, 166, 22, 110, [(255, 228, 154), (246, 200, 120), (222, 166, 98), (190, 132, 86)]))):
        h = b - am * M.noise(sd, st)
        s_ = (np.roll(h, -3) - np.roll(h, 3))[None, :]
        n = M.noise2(sd + 1, 18, 3)
        m = YY >= h[None, :]
        p.put(m, M.ramp((YY - h[None, :]) / 60.0 + (s_ > 0) * .3 + (n - .5) * .35, c))
        p.put(m & (YY < h[None, :] + 1.5), (255, 242, 190))
    p.put(YY >= 168 + 0 * XX, M.ramp((YY - 168) / 48.0 + (M.noise2(44, 22, 3) - .5) * .5, [(252, 212, 134), (238, 190, 112), (214, 158, 96), (178, 122, 84)]))
    for x, q in ((30, 1), (206, .8), (262, .7)):                              # kaktüs
        y = 172
        m = L(W, H, 5 * q, (x, y), (x, y - 26 * q)) | L(W, H, 3.6 * q, (x, y - 12 * q), (x - 9 * q, y - 13 * q), (x - 9 * q, y - 21 * q)) | L(W, H, 3.6 * q, (x, y - 9 * q), (x + 9 * q, y - 10 * q), (x + 9 * q, y - 18 * q))
        fill(p, m, [(150, 208, 110), (88, 164, 94), (50, 118, 84)], o=(34, 62, 60))
    MU = [(255, 238, 200), (240, 206, 156), (208, 160, 118), (166, 116, 96)]
    pen = np.zeros((H, W), bool)
    for x, w, t, dm in ((352, 34, 34, 0), (424, 44, 40, 1), (388, 40, 58, 1), (456, 30, 30, 0)):  # köy
        y = 172
        b = (XX >= x - w / 2) & (XX < x + w / 2) & (YY >= y - t) & (YY < y)
        if dm:
            fill(p, E(x, y - t, w * .36, w * .36) & (YY < y - t + 1), [(150, 226, 218), (74, 178, 182), (40, 124, 146)], o=(62, 44, 60))
            p.box(x - 1, x + 1, y - t - w * .36 - 6, y - t - w * .36, (255, 214, 110))
        fill(p, b, MU, o=(74, 48, 56), k=(.6, .3))
        for i in range(int(w // 8)):
            p.box(x - w / 2 + i * 8 + 1, x - w / 2 + i * 8 + 5, y - t - 3, y - t, MU[1])
        d = ((np.abs(XX - x) < 5) & (YY >= y - 13) & (YY < y)) | E(x, y - 13, 5)
        p.put(d, (96, 58, 62))
        pen |= d & (YY > y - 16)
        for q in (-w * .3, w * .3):
            e = (np.abs(XX - x - q) < 3) & (YY >= y - t + 9) & (YY < y - t + 17)
            p.put(e, (96, 58, 62))
            pen |= e
    for x, y, q in ((330, 174, 1.1), (404, 176, .9), (444, 176, 1.2)):         # palmiyeler
        for i in range(int(34 * q)):
            p.box(x + math.sin(i / 14.0) * 5 - 1, x + math.sin(i / 14.0) * 5 + 2, y - i - 1, y - i, (150, 98, 68) if i % 4 else (108, 68, 58))
        tx, ty = x + math.sin(34 * q / 14.0) * 5, y - 34 * q
        m = np.zeros((H, W), bool)
        for a in (-2.9, -2.3, -1.6, -.9, -.2, .4, 2.75 + .8):
            m |= L(W, H, 3.4, (tx, ty), (tx + 9 * math.cos(a) * q, ty + 9 * math.sin(a) * q - 2), (tx + 17 * math.cos(a) * q, ty + 15 * math.sin(a) * q + 5))
        fill(p, m, [(166, 224, 104), (92, 178, 88), (46, 128, 82)], o=(30, 66, 60))
    p.put(E(302, 184, 32, 6), (176, 128, 86))
    p.put(E(302, 183, 30, 5), M.ramp((YY - 178) / 10.0 + (M.noise2(50, 12, 2) - .5) * .5, [(150, 232, 232), (84, 192, 214), (46, 142, 186)]))
    yaz("kervan", "col", p.image())
    p = M.Pic()
    p.put(pen, M.ramp((YY - 110) / 60.0, [(255, 246, 180), (255, 214, 110), (250, 170, 76)]))
    im = p.image()
    b = im.getbbox()
    print("kervan isik", b)
    yaz("kervan", "isik", im.crop(b))
    d = os.path.join(ROOT, "assets", "menu", "col")
    for k in ("deve0", "deve1", "akbaba0", "akbaba1"):
        yaz("kervan", k, Image.open(os.path.join(d, k + ".png")).convert("RGBA"))


# ---------------------------------------------------------------- 9. demirci ocağı
def demirci():
    YY, XX = size(W, H)
    p = M.Pic()
    n = M.noise2(3, 6) * .5 + M.noise2(4, 22, 10) * .5
    row = YY // 14
    bx = (XX + (row % 2) * 13) // 26
    p.put(YY >= 0, M.ramp(((bx * 37 + row * 53) % 11) / 16.0 + (n - .5) * .6 + .1, [(112, 96, 116), (88, 74, 98), (66, 54, 80), (48, 38, 62)]))
    mo = (YY % 14 == 0) | ((XX + (row % 2) * 13) % 26 == 0)
    p.put(mo, (36, 28, 48))
    p.put(np.roll(mo, 1, 0) & ~mo, (128, 110, 128))
    for x in (6, 212, 456):                                                  # direkler
        p.box(x, x + 12, 0, 180, (112, 70, 56))
        p.box(x, x + 3, 0, 180, (160, 104, 72))
        p.box(x + 10, x + 12, 0, 180, (72, 44, 46))
    p.box(0, W, 10, 22, (122, 78, 58))
    p.box(0, W, 10, 13, (172, 114, 76))
    p.box(0, W, 20, 22, (72, 44, 46))
    p.put(YY >= 178, M.ramp((YY - 178) / 40.0 + (n - .5) * .6, [(122, 92, 84), (92, 68, 72), (64, 48, 60)]))
    p.box(0, W, 177, 179, (48, 34, 48))
    fr = P(W, H, (376, 180), (380, 92), (396, 72), (440, 72), (456, 92), (460, 180))         # ocak
    fill(p, fr, [(168, 142, 142), (128, 104, 116), (92, 72, 92)], o=(34, 24, 40), n=.6)
    fill(p, P(W, H, (398, 72), (404, 22), (432, 22), (438, 72)), [(148, 124, 130), (108, 88, 104), (78, 62, 84)], o=(34, 24, 40))
    ag = (E(418, 132, 28, 30) | ((np.abs(XX - 418) < 28) & (YY >= 132))) & (YY < 168)
    p.put(grow(ag, 3) & ~ag, (196, 170, 160))
    p.put(ag, M.ramp((YY - 102) / 66.0 + (n - .5) * .4, [(52, 20, 34), (130, 36, 36), (236, 96, 42), (255, 190, 80)]))
    for i, x in enumerate((238, 252, 266)):                                  # duvarda aletler
        p.box(x, x + 3, 52, 88 - i * 4, (166, 106, 70))
    fill(p, P(W, H, (230, 46), (248, 46), (248, 56), (230, 56)), [(190, 198, 220), (128, 136, 168)], o=(34, 24, 40))
    fill(p, P(W, H, (250, 44), (258, 48), (258, 58), (250, 60)), [(190, 198, 220), (128, 136, 168)], o=(34, 24, 40))
    fill(p, E(267, 50, 6, 7) & ~E(267, 48, 3, 4), [(190, 198, 220), (128, 136, 168)], o=(34, 24, 40))
    p.box(224, 284, 40, 44, (122, 78, 58))
    fill(p, P(W, H, (232, 178), (236, 150), (268, 150), (272, 178)), [(196, 134, 84), (150, 94, 66), (108, 64, 56)], o=(34, 24, 40))        # su fıçısı
    p.put(E(252, 151, 16, 4), (92, 176, 214))
    p.box(233, 272, 160, 163, (108, 112, 140))
    a = np.asarray(isik(p.image().convert("RGB"), 418, 138, 330, .42, 1.18))
    p = M.Pic()
    p.a[:], p.m[:] = a, 1
    ST = [(214, 222, 240), (150, 160, 190), (100, 108, 144), (66, 70, 106)]
    fill(p, P(W, H, (300, 196), (308, 178), (352, 178), (360, 196)), [(182, 118, 76), (134, 82, 62), (96, 56, 54)], o=INK, r=2)      # kütük + örs
    fill(p, P(W, H, (264, 134), (288, 128), (380, 128), (380, 146), (352, 150), (346, 166), (356, 180), (304, 180), (314, 166), (308, 150), (290, 148)), ST, o=INK, r=2, k=(.2, .8), n=.2)
    p.put((XX > 288) & (XX < 380) & (YY >= 128) & (YY < 130), (246, 250, 255))
    yaz("demirci", "ocak", p.image())
    fs = []
    for f in range(12):
        w, h = 128, 26
        YY, XX = size(w, h)
        p = M.Pic()
        g = f / 11.0
        ln, wd = 30 + 66 * min(1, g / .55), 9 - 4 * min(1, g / .55)
        x0, cy = 34, 13
        tp = 16 * max(0, min(1, (g - .2) / .4))
        b = P(w, h, (x0, cy - wd), (x0 + ln - tp, cy - wd), (x0 + ln, cy + (0 if tp else wd)), (x0 + ln - tp, cy + wd), (x0, cy + wd)) if tp else P(w, h, (x0, cy - wd), (x0 + ln, cy - wd), (x0 + ln, cy + wd), (x0, cy + wd))
        ht = max(0, 1 - max(0, g - .45) / .3)
        hot, cold = [(255, 255, 214), (255, 232, 120), (255, 164, 60), (236, 92, 44)], [(255, 255, 255), (222, 232, 250), (170, 186, 218), (120, 134, 176)]
        cols = [tuple(np.array(a) * ht + np.array(c) * (1 - ht)) for a, c in zip(hot, cold)]
        fill(p, b, cols, o=(96, 36, 40) if ht > .4 else INK, k=(.0, .8), n=.25)
        if g > .5:
            p.put(b & (YY == cy) & (XX < x0 + ln - 14), cols[3])
        if g >= .72:
            fill(p, P(w, h, (28, 3), (35, 3), (35, 23), (28, 23)), [(255, 236, 150), (246, 190, 78), (186, 118, 54)])
        if g >= .8:
            m = P(w, h, (8, 10), (28, 10), (28, 16), (8, 16))
            fill(p, m, [(186, 110, 72), (128, 68, 58)])
            p.put(m & (XX % 5 < 1), (92, 48, 48))
        if g >= .9:
            fill(p, E(6, 13, 4.6), [(255, 236, 150), (246, 190, 78), (186, 118, 54)])
            fill(p, E(31.5, 13, 2.6), [(150, 240, 255), (60, 170, 230)])
        fs.append(p.image())
    yaz("demirci", "kilic", serit(fs))
    w, h = 96, 40                                                            # çekiç: sap ucu sağda, baş solda
    size(w, h)
    p = M.Pic()
    fill(p, P(w, h, (16, 15), (92, 17), (92, 24), (16, 24)), [(224, 156, 98), (180, 114, 72), (132, 78, 60)])
    fill(p, P(w, h, (4, 4), (22, 4), (25, 8), (25, 32), (22, 37), (4, 37), (2, 32), (2, 8)), ST, r=1, k=(.5, .5))
    fill(p, P(w, h, (70, 12), (90, 12), (94, 17), (94, 25), (88, 30), (72, 30), (67, 24), (67, 16)), [(232, 176, 120), (196, 132, 92), (150, 92, 76)])
    for x in (73, 79, 85):
        p.box(x, x + 1, 14, 28, (132, 80, 68))
    yaz("demirci", "cekic", p.image())


# ---------------------------------------------------------------- 10. ejderha yumurtası
def yumurta():
    YY, XX = size(W, H)
    p = M.Pic()
    n = M.noise2(3, 9, 8) * .55 + M.noise2(4, 30, 22) * .45
    p.put(YY >= 0, M.ramp(np.hypot((XX - 334) / 1.5, YY - 110) / 170.0 + (n - .5) * .6, [(150, 92, 120), (108, 66, 106), (76, 46, 90), (50, 32, 70), (32, 22, 50)]))
    for x, w, t in ((20, 22, 70), (62, 14, 40), (120, 26, 56), (180, 16, 80), (228, 20, 44), (270, 12, 30), (396, 14, 34), (430, 24, 72), (460, 16, 50)):
        fill(p, P(W, H, (x - w / 2, 0), (x + w / 2, 0), (x + 1, t)), [(126, 82, 116), (88, 56, 94), (58, 38, 74)], o=(26, 16, 40), k=(.8, .1))
    g = (176 - M.noise(6, 60) * 7).astype(int)
    p.put(YY >= g[None, :], M.ramp((YY - 170) / 46.0 + (M.noise2(7, 8, 4) - .5) * .6, [(150, 98, 104), (112, 70, 90), (78, 48, 74), (52, 34, 60)]))
    LV = [(255, 250, 176), (255, 206, 84), (255, 140, 52), (226, 70, 46)]
    lv = E(120, 206, 110, 14) | E(452, 200, 34, 10)
    p.put(grow(lv, 2), (70, 26, 44))
    p.put(lv, M.ramp(M.noise2(12, 12, 3), LV))
    for x, y, t, c in ((214, 182, 28, 0), (226, 184, 18, 0), (204, 184, 16, 0), (426, 178, 34, 1), (440, 180, 22, 1), (30, 178, 30, 1), (44, 180, 18, 1)):
        cc = [((190, 255, 250), (84, 214, 232), (40, 140, 190)), ((244, 200, 255), (196, 120, 240), (130, 66, 186))][c]
        fill(p, P(W, H, (x - t * .22, y), (x - t * .2, y - t * .7), (x, y - t), (x + t * .2, y - t * .7), (x + t * .22, y)), cc, o=(34, 20, 56), k=(.9, .1), n=.1)
    r = np.random.RandomState(6)
    for _ in range(210):                                                     # altın yığını
        a, q = r.rand() * 6.28, r.rand() ** .5
        x, y = 334 + 74 * q * math.cos(a), 184 + 13 * q * math.sin(a)
        p.put(E(x, y, 4.2, 2.6), (150, 88, 46))
        p.put(E(x, y - .5, 3.4, 1.9), (255, 214, 100) if r.rand() < .6 else (238, 170, 66))
    for i in range(46):                                                      # çalı yuva
        a = r.rand() * 3.14 + 3.14
        x, y = 334 + 46 * math.cos(a) * -1, 172 - 9 * math.sin(a) * -1 * .6
        p.put(L(W, H, 2, (x - 14 + 28 * r.rand(), y + 6 * r.rand()), (x - 14 + 28 * r.rand(), y - 4 + 10 * r.rand())), [(176, 116, 78), (132, 82, 64), (96, 58, 56)][r.randint(3)])
    a = np.asarray(isik(p.image().convert("RGB"), 334, 130, 300, .62, 1.12))
    yaz("yumurta", "magara", Image.fromarray(a))
    size(120, 22)                                                            # yuvanın ön kenarı
    p = M.Pic()
    for i in range(60):
        x = 6 + 108 * r.rand()
        y = 8 + 7 * math.sin((x - 6) / 108.0 * math.pi)
        p.put(L(120, 22, 2, (x - 9, y + 4 * r.rand()), (x + 9, y - 3 + 6 * r.rand())), [(206, 142, 92), (166, 106, 74), (124, 76, 62), (92, 56, 56)][r.randint(4)])
    yaz("yumurta", "yuva", p.image())
    w, h = 84, 100
    CR = [[(42, 14), (36, 24), (44, 32), (34, 42), (42, 50)], [(44, 32), (56, 36), (60, 46), (70, 50)], [(34, 42), (22, 44), (18, 54), (10, 56)], [(42, 50), (48, 60), (42, 70), (50, 80)], [(60, 46), (56, 58), (64, 66)], [(18, 54), (26, 64), (20, 74)]]
    fs = []
    for f in range(10):
        YY, XX = size(w, h)
        p = M.Pic()
        g = f / 9.0
        rx = np.where(YY < 58, 34, 34)
        m = np.hypot((XX - 42) / rx.astype(float), (YY - 58) / np.where(YY < 58, 52.0, 38.0)) < 1
        v = (XX - 8) / 68.0 * .55 + (YY - 6) / 90.0 * .5
        p.put(grow(m, 2), INK)
        p.put(m, M.ramp(v + (M.noise2(5, 4) - .5) * .25, [(255, 196, 150), (246, 122, 98), (214, 74, 82), (160, 44, 74), (110, 30, 66)]))
        sc = m & (((((XX + (YY // 9 % 2) * 7) % 14) - 7) ** 2 / 49.0 + ((YY % 9) - 9) ** 2 / 64.0) > 1.0)
        p.a[sc] *= .8
        for x, y, q in ((26, 34, 6), (56, 26, 5), (62, 66, 7), (30, 76, 6), (46, 52, 4)):
            s_ = E(x, y, q, q * .8) & m
            p.put(s_, (255, 226, 150))
            p.put(s_ & (YY > y + q * .3), (240, 180, 104))
        p.put(E(26, 30, 4, 9) & m, (255, 236, 214))
        tot = g * len(CR)
        for i, q in enumerate(CR):
            k = min(1, max(0, tot - i))
            if k <= 0:
                continue
            nn = max(2, int(round(1 + k * (len(q) - 1))))
            a = L(w, h, 3.4, *q[:nn]) & m
            p.put(a, (90, 26, 50))
            p.put(L(w, h, 1.7, *q[:nn]) & m, (255, 240, 150))
        fs.append(p.image())
    yaz("yumurta", "yumurta", serit(fs))
    # alt kabuk ve yavru
    YY, XX = size(w, h)
    b = np.asarray(fs[-1]).copy()
    zz = 56 + 6 * np.abs(((XX + 4) % 16) / 8.0 - 1) * 1.6
    b[(YY < zz) & (b[..., 3] > 0)] = 0
    yaz("yumurta", "alt", Image.fromarray(b))
    u = np.asarray(fs[-1]).copy()
    u[(YY >= zz) & (u[..., 3] > 0)] = 0
    yaz("yumurta", "ust", Image.fromarray(u).crop((0, 0, w, 70)))
    G = [(188, 250, 150), (104, 214, 122), (48, 160, 116), (30, 108, 100)]
    fs = []
    for f in range(3):                                                       # 0 açık göz, 1 kırpma, 2 ağız açık
        YY, XX = size(88, 84)
        p = M.Pic()
        for s_ in (-1, 1):                                                   # kanat
            t = lambda *q: P(88, 84, *[(44 + s_ * x, y) for x, y in q])
            fill(p, t((14, 62), (30, 40), (42, 42), (36, 50), (40, 58), (30, 60), (30, 68), (18, 72)), [(255, 206, 130), (244, 150, 92), (196, 96, 80)])
            fill(p, t((12, 20), (18, 4), (22, 18)), [(255, 244, 206), (228, 194, 148)])
            fill(p, t((22, 32), (36, 24), (34, 36), (24, 42)), G[1:])
        fill(p, E(44, 72, 20, 18), G)
        p.put(E(44, 74, 11, 14), M.ramp((YY % 5) / 6.0, [(255, 240, 180), (240, 204, 136)]))
        fill(p, E(44, 34, 24, 21), G, k=(.2, .8), n=.25)
        fill(p, E(44, 44, 16, 11), [(214, 255, 176), (140, 230, 136), (84, 190, 120)], o=None)
        for x in (39, 49):
            p.box(x, x + 2, 39, 41, (30, 80, 80))
        if f == 2:
            p.put(E(44, 49, 7, 4.4), (110, 30, 56))
            p.put(E(44, 51, 4, 2), (250, 120, 120))
        else:
            p.put(L(88, 84, 1.4, (37, 47), (41, 50), (44, 48), (47, 50), (51, 47)), (30, 80, 80))
        for x in (32, 56):
            if f == 1:
                p.put(L(88, 84, 1.8, (x - 5, 31), (x, 34), (x + 5, 31)), INK)
            else:
                p.put(E(x, 31, 6.4, 7.4), INK)
                p.put(E(x, 31, 5.2, 6.2), (255, 214, 90))
                p.put(E(x, 31.5, 3, 5), INK)
                p.put(E(x - 2, 28.5, 1.8), (255, 255, 255))
        for x in (24, 64):
            p.put(E(x, 41, 3.4, 2), (250, 150, 130))
        for i, y in enumerate((8, 14)):
            fill(p, P(88, 84, (40 + i, y + 8), (44, y - 2), (48 - i, y + 8)), [(255, 206, 130), (230, 130, 90)])
        fs.append(p.image())
    yaz("yumurta", "yavru", serit(fs))


ALL = dict(yol=yol, agac=agac, inis=inis, harita=harita, denizalti=denizalti, ev=ev, mevsim=mevsim, kervan=kervan, demirci=demirci, yumurta=yumurta)

if __name__ == "__main__":
    for k in sys.argv[1:] or ALL:
        ALL[k]()
