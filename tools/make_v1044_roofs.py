"""1.0.0.4.4 tapınak ve dev yapıların dıştan görünüşü (kullanıcı 2026-12-30: "Ama dışarıdan çok kötü görünüyor").

Gri tonlu parçalar oyunda biyomun duvar, çatı ve süs rengiyle boyanır (ui/v1044_roofs.py). 1 piksel = 2 dünya birimi.
  s44x_<desen>  : cephe (4 parça, 16x28), kat cephesi (16x14), çatı dokusu 32x32, kenar korkulukları
  s44g_<desen>  : kapı 48x46 (taş + süs katmanı)
  s44c_<tema>   : çatının ortasındaki simge 56x52 (taş + süs)
  s44b_leaf / s44b_cap / s44b_spot : dev ağaç ve mantar örtüsü"""
import math
import os
import random
from PIL import Image, ImageDraw
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "sprites")
K = (30, 24, 34, 255)                                   # kontur


def g(v, a=255):
    v = max(0, min(255, int(v)))
    return (v, v, v, a)


def new(w, h):
    m = Image.new("RGBA", (w, h))
    return m, ImageDraw.Draw(m)


def save(m, n):
    m.save(os.path.join(OUT, n + ".png"))


# ------------------------------------------------------------------ duvar dokuları (tekrarlanabilir)
def stone(w, h, kind, seed, base=206, dy=0):
    """kind: blok (düzgün taş), kaba (düzensiz taş), duz (büyük levha), kabuk (ağaç kabuğu)"""
    rng = random.Random(seed)
    m, d = new(w, h)
    d.rectangle((0, 0, w, h), fill=g(base))
    if kind == "kabuk":
        for x in range(0, w, 4):
            k = base + rng.choice((-26, -10, 8, 20))
            d.rectangle((x, 0, x + 3, h), fill=g(k))
            d.line((x, 0, x, h), fill=g(base - 86))
            d.line((x + 1, 0, x + 1, h), fill=g(k + 22))
            for _ in range(max(1, h // 12)):
                y = rng.randrange(h)
                d.line((x + 2, y, x + 3, y + 2), fill=g(base - 60))
        return m
    rh, rw = {"blok": (6, 12), "kaba": (7, 9), "duz": (10, 16)}[kind]
    row = 0
    y = 0
    while y < h:
        off = (row % 2) * (rw // 2)
        x = -off
        while x < w:
            ww = rw if kind != "kaba" else rw + ((row * 7 + x) % 3 - 1)
            k = base + rng.choice((-18, -8, 0, 8, 16))
            d.rectangle((x, y, x + ww - 1, y + rh - 1), fill=g(k))
            d.line((x, y, x + ww - 2, y), fill=g(k + 30))
            d.line((x, y, x, y + rh - 2), fill=g(k + 18))
            d.line((x, y + rh - 1, x + ww - 1, y + rh - 1), fill=g(base - 88))
            d.line((x + ww - 1, y, x + ww - 1, y + rh - 1), fill=g(base - 74))
            if kind != "duz" and rng.random() < 0.25:
                d.point((x + 3 + rng.randrange(3), y + 2 + rng.randrange(2)), fill=g(k - 40))
            x += ww
        y += rh
        row += 1
    return m


def facade(kind, part, seed):
    """16x28 cephe parçası. part: 0 düz, 1 sütunlu ve pencereli, 2 sol uç, 3 sağ uç"""
    m = stone(16, 28, kind, seed, 196)
    d = ImageDraw.Draw(m)
    for y in range(28):                                              # üstten gölge
        if y < 9:
            f = 0.62 + 0.38 * y / 9.0
            for x in range(16):
                q = m.getpixel((x, y))
                m.putpixel((x, y), g(q[0] * f))
    d.rectangle((0, 24, 15, 27), fill=g(150))                         # kaide
    d.line((0, 23, 15, 23), fill=g(232))
    d.line((0, 27, 15, 27), fill=K)
    if part == 1:                                                    # niş: koyu dar pencere
        d.rectangle((5, 9, 10, 20), fill=g(86))
        d.rectangle((6, 8, 9, 20), fill=g(40))
        d.line((5, 21, 10, 21), fill=g(236))
    if part in (2, 3):                                               # köşe sütunu
        x = 0 if part == 2 else 11
        d.rectangle((x, 4, x + 4, 25), fill=g(222))
        d.line((x + 1, 4, x + 1, 25), fill=g(250))
        d.line((x + 4, 4, x + 4, 25), fill=g(140))
        for y in (10, 17):
            d.line((x, y, x + 4, y), fill=g(150))
        d.line((0 if part == 2 else 15, 0, 0 if part == 2 else 15, 27), fill=K)
    return m


def roof_fill(kind, seed):
    """32x32 çatı dokusu: iri levhalar / kiremit"""
    rng = random.Random(seed)
    m, d = new(32, 32)
    if kind == "blok":                                               # yatay kiremit sıraları
        for r in range(8):
            y = r * 4
            for i in range(-1, 5):
                x = i * 8 + (r % 2) * 4
                k = 200 + rng.choice((-16, -6, 0, 6, 14))
                d.rectangle((x, y, x + 7, y + 3), fill=g(k))
                d.line((x, y, x + 6, y), fill=g(k + 26))
                d.line((x + 7, y, x + 7, y + 3), fill=g(140))
                d.line((x, y + 3, x + 7, y + 3), fill=g(124))
        for y in range(32):                                          # kaymış sıranın kesintisiz dönmesi
            m.putpixel((31, y), m.getpixel((31, y)))
    elif kind == "duz":                                              # iri levha
        for r in range(2):
            for c in range(2):
                x, y = c * 16, r * 16
                k = 208 + (6 if (r + c) % 2 else -8)
                d.rectangle((x, y, x + 15, y + 15), fill=g(k))
                d.line((x, y, x + 14, y), fill=g(k + 28))
                d.line((x, y, x, y + 14), fill=g(k + 18))
                d.line((x, y + 15, x + 15, y + 15), fill=g(136))
                d.line((x + 15, y, x + 15, y + 15), fill=g(148))
                d.point((x + 3, y + 3), fill=g(150))
                d.point((x + 12, y + 12), fill=g(150))
    else:                                                            # kaba: düzensiz taş levhalar
        ys = [0, 9, 17, 25, 32]
        for r in range(4):
            xs = sorted(rng.sample(range(4, 30, 4), 3))
            xs = [xs[-1] - 32] + xs
            for a, b in zip(xs, xs[1:]):
                k = 200 + rng.choice((-20, -8, 0, 8, 16))
                for x in range(a, b):
                    for y in range(ys[r], ys[r + 1]):
                        v = k
                        if y == ys[r]:
                            v = k + 26
                        if y == ys[r + 1] - 1 or x == b - 1:
                            v = 130
                        m.putpixel((x % 32, y), g(v))
        for _ in range(8):
            x, y = rng.randrange(32), rng.randrange(32)
            m.putpixel((x, y), g(150))
    return m


def sheet(kind, seed):
    """160x64: cephe 4x(16x28) | kat cephesi 2x(16x14) | çatı 32x32 | kenarlar"""
    m, d = new(160, 64)
    for i in range(4):
        m.paste(facade(kind, i, seed + i * 3), (i * 16, 0))
    for i in range(2):                                               # kat cephesi: aynı doku, kısa
        q = stone(16, 14, kind, seed + 40 + i, 188)
        e = ImageDraw.Draw(q)
        for y in range(5):
            for x in range(16):
                q.putpixel((x, y), g(q.getpixel((x, y))[0] * (0.6 + 0.08 * y)))
        e.line((0, 13, 15, 13), fill=K)
        if i:
            e.rectangle((6, 5, 9, 10), fill=g(44))
            e.line((5, 11, 10, 11), fill=g(236))
        m.paste(q, (64 + i * 16, 0))
    m.paste(roof_fill(kind, seed + 9), (96, 0))
    # korkuluk (duvar rengiyle): kuzey, güney, batı, doğu; 16x16, saydam zemin
    def bar(ox, oy, w, h, vert):
        d.rectangle((ox, oy, ox + w - 1, oy + h - 1), fill=g(226))
        if vert:
            d.line((ox, oy, ox, oy + h - 1), fill=K)
            d.line((ox + w - 1, oy, ox + w - 1, oy + h - 1), fill=g(110))
            d.line((ox + 1, oy, ox + 1, oy + h - 1), fill=g(252))
            for y in (oy + 7, oy + 15):
                d.line((ox + 1, y, ox + w - 1, y), fill=g(150))
        else:
            d.line((ox, oy, ox + w - 1, oy), fill=K)
            d.line((ox, oy + 1, ox + w - 1, oy + 1), fill=g(252))
            d.line((ox, oy + h - 1, ox + w - 1, oy + h - 1), fill=g(110))
            for x in (ox + 7, ox + 15):
                d.line((x, oy + 1, x, oy + h - 1), fill=g(150))
    bar(0, 32, 16, 6, False)                                         # kuzey: karonun üstünde
    d.rectangle((0, 38, 15, 39), fill=(0, 0, 0, 70))
    bar(16, 42, 16, 6, False)                                        # güney: karonun altında (saçak)
    d.line((16, 47, 31, 47), fill=K)
    bar(32, 32, 6, 16, True)                                         # batı
    d.rectangle((38, 32, 39, 47), fill=(0, 0, 0, 70))
    bar(58, 32, 6, 16, True)                                         # doğu
    d.line((63, 32, 63, 47), fill=K)
    d.line((58, 32, 58, 47), fill=g(150))
    # köşe taşı 10x14 (süs rengiyle)
    x, y = 70, 32
    d.rectangle((x, y + 6, x + 9, y + 13), fill=g(214), outline=K)
    d.line((x + 1, y + 7, x + 8, y + 7), fill=g(250))
    d.polygon([(x + 1, y + 6), (x + 4, y), (x + 5, y), (x + 8, y + 6)], fill=g(236), outline=K)
    d.line((x + 4, y + 2, x + 4, y + 5), fill=g(255))
    # saçak altı süs şeridi 16x5 (süs rengi)
    x, y = 84, 32
    d.rectangle((x, y, x + 15, y + 4), fill=g(222))
    d.line((x, y, x + 15, y), fill=g(252))
    d.line((x, y + 4, x + 15, y + 4), fill=g(96))
    for i in range(0, 16, 4):
        d.line((x + i, y + 1, x + i, y + 3), fill=g(140))
    return m


# ------------------------------------------------------------------ kapı
def gate(kind, seed):
    """48x46 kapı: taş (0..47) + süs (48..95)"""
    m, d = new(96, 46)
    s = stone(48, 46, kind, seed, 206)
    body = [(3, 45), (3, 12), (9, 12), (9, 7), (16, 7), (16, 3), (31, 3), (31, 7), (38, 7), (38, 12), (44, 12), (44, 45)]
    mask = Image.new("L", (48, 46))
    ImageDraw.Draw(mask).polygon(body, fill=255)
    m.paste(s, (0, 0), mask)
    d.line(body + [body[0]], fill=K)
    d.line([(4, 13), (9, 13)], fill=g(250))
    d.line([(10, 8), (16, 8)], fill=g(250))
    d.line([(17, 4), (30, 4)], fill=g(250))
    d.line([(32, 8), (37, 8)], fill=g(250))
    d.line([(39, 13), (43, 13)], fill=g(250))
    # kapı boşluğu: kemer
    d.rectangle((15, 26, 32, 45), fill=(22, 16, 26, 255))
    d.pieslice((15, 17, 32, 35), 180, 360, fill=(22, 16, 26, 255))
    d.arc((13, 15, 34, 37), 180, 360, fill=g(244), width=2)
    d.line((13, 26, 13, 45), fill=g(244))
    d.line((14, 26, 14, 45), fill=g(150))
    d.line((34, 26, 34, 45), fill=g(150))
    d.line((33, 26, 33, 45), fill=g(226))
    for i, v in enumerate((66, 54, 44)):                             # içeri giden basamaklar
        d.rectangle((16 + i, 43 - i * 3, 31 - i, 45 - i * 3), fill=g(v))
    # sütunlar
    for x in (4, 37):
        d.rectangle((x, 15, x + 6, 45), fill=g(228))
        d.line((x + 1, 15, x + 1, 45), fill=g(254))
        d.line((x + 3, 17, x + 3, 43), fill=g(176))
        d.line((x + 6, 15, x + 6, 45), fill=g(130))
        d.rectangle((x - 1, 13, x + 7, 16), fill=g(240), outline=K)
        d.rectangle((x - 1, 42, x + 7, 45), fill=g(196), outline=K)
    # süs katmanı: alınlık şeridi ve iki meşale kasesi yeri
    o = 48
    d.rectangle((o + 11, 10, o + 36, 12), fill=g(232))
    d.line((o + 11, 12, o + 36, 12), fill=g(120))
    d.ellipse((o + 19, 4, o + 28, 13), fill=g(242), outline=K)
    d.ellipse((o + 22, 7, o + 25, 10), fill=g(255))
    d.point((o + 21, 6), fill=g(255))
    return m


# ------------------------------------------------------------------ çatı simgeleri: (taş, süs) 56x52
def base_step(d, w=48, y=51):
    """basamaklı kaide"""
    c = 28
    for i, (hw, v) in enumerate(((w // 2, 176), (w // 2 - 4, 204), (w // 2 - 8, 226))):
        yy = y - i * 4
        d.rectangle((c - hw, yy - 5, c + hw - 1, yy), fill=g(v), outline=K)
        d.line((c - hw + 1, yy - 4, c + hw - 2, yy - 4), fill=g(min(255, v + 36)))
    return y - 13


def ball(m, cx, cy, rx, ry, lo=120, hi=255, tone=5):
    d = ImageDraw.Draw(m)
    d.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=K)
    for y in range(int(cy - ry) + 1, int(cy + ry)):
        for x in range(int(cx - rx) + 1, int(cx + rx)):
            u, v = (x - cx) / (rx - 0.6), (y - cy) / (ry - 0.6)
            if u * u + v * v < 1 and 0 <= x < m.width and 0 <= y < m.height:
                k = max(0.0, 1 - math.hypot(u + 0.38, v + 0.45) / 1.5)
                k = round(k * tone) / tone
                m.putpixel((int(x), int(y)), g(lo + (hi - lo) * k))


def spire(d, x, y0, y1, w, lo=130):
    """kristal / buz sivrisi: y0 uç, y1 taban"""
    d.polygon([(x - w, y1), (x - w, y0 + w * 2), (x, y0), (x + w, y0 + w * 2), (x + w, y1)], fill=g(210), outline=K)
    d.polygon([(x + 1, y1 - 1), (x + 1, y0 + 3), (x + w - 1, y0 + w * 2 + 1), (x + w - 1, y1 - 1)], fill=g(lo + 26))
    d.line((x - w + 2, y0 + w * 2 + 1, x - w + 2, y1 - 2), fill=g(255))
    d.line((x, y0 + 2, x, y1 - 1), fill=g(240))


def crown(k):
    a, da = new(56, 52)
    b, db = new(56, 52)
    c = 28
    if k == "kok":                                                   # kökleri çatıya sarılmış yaşlı ağaç
        base_step(da)
        for x0, x1 in ((22, 6), (24, 15), (32, 41), (34, 50)):
            da.line([(c, 34), (x0 if x0 < c else x0, 40), (x1, 50)], fill=K, width=5)
            da.line([(c, 34), (x0, 40), (x1, 49)], fill=g(168), width=3)
        da.rectangle((24, 24, 32, 42), fill=g(176), outline=K)
        da.line((26, 25, 26, 41), fill=g(216))
        da.line((30, 25, 30, 41), fill=g(120))
        for x, y, r in ((15, 19, 10), (41, 19, 10), (28, 12, 12), (21, 24, 8), (36, 24, 8)):
            ball(b, x, y, r, r * 0.9, 96, 250, 4)
    elif k == "gunes":                                               # basamaklı piramit ve güneş kursu
        for i in range(6):
            hw = 26 - i * 4
            y = 51 - i * 5
            da.rectangle((c - hw, y - 6, c + hw - 1, y), fill=g(178 + i * 12), outline=K)
            da.line((c - hw + 1, y - 5, c + hw - 2, y - 5), fill=g(252))
        for i in range(12):
            t = i * math.pi / 6
            db.line((c, 13, c + math.cos(t) * 13, 13 + math.sin(t) * 13), fill=K, width=4)
        for i in range(12):
            t = i * math.pi / 6
            db.line((c, 13, c + math.cos(t) * 12, 13 + math.sin(t) * 12), fill=g(226), width=2)
        ball(b, c, 13, 9, 9, 170, 255)
    elif k == "buz":                                                 # buz sivrileri
        base_step(da)
        for x, y0, w in ((12, 24, 4), (44, 24, 4), (19, 14, 5), (37, 14, 5), (28, 1, 6)):
            spire(db, x, y0, 42, w)
    elif k == "kor":                                                 # kor çanağı ve alev
        base_step(da)
        da.polygon([(12, 24), (44, 24), (37, 40), (19, 40)], fill=g(196), outline=K)
        da.line((13, 25, 43, 25), fill=g(250))
        da.rectangle((10, 21, 46, 25), fill=g(220), outline=K)
        db.polygon([(16, 21), (14, 12), (20, 15), (21, 4), (27, 11), (30, 0), (34, 10), (39, 5), (38, 14), (42, 12), (40, 21)],
                   fill=g(206), outline=K)
        db.polygon([(21, 20), (22, 13), (26, 15), (30, 6), (33, 14), (36, 12), (35, 20)], fill=g(255))
    elif k == "gelgit":                                              # taş havuz ve kabuk
        base_step(da)
        da.ellipse((8, 26, 48, 44), fill=g(214), outline=K)
        da.arc((9, 27, 47, 43), 190, 350, fill=g(252))
        db.ellipse((12, 28, 44, 40), fill=g(206), outline=K)
        db.line((17, 33, 24, 33), fill=g(255))
        db.line((31, 36, 39, 36), fill=g(255))
        ball(a, c, 19, 13, 12, 150, 255)
        for i in range(-2, 3):
            da.line((c, 30, c + i * 6, 9 + abs(i) * 3), fill=g(120))
        da.polygon([(23, 27), (33, 27), (30, 33), (26, 33)], fill=g(230), outline=K)
    elif k == "spor":                                                # mantar kümesi
        base_step(da)
        for x, y, rx, ry, h in ((14, 26, 9, 7, 16), (43, 27, 8, 6, 14), (28, 14, 15, 11, 28)):
            da.rectangle((x - 3, y, x + 3, y + h), fill=g(236), outline=K)
            da.line((x + 2, y + 2, x + 2, y + h - 1), fill=g(170))
            db.pieslice((x - rx, y - ry, x + rx, y + ry), 180, 360, fill=g(204), outline=K)
            db.line((x - rx, y, x + rx, y), fill=K)
            db.arc((x - rx + 2, y - ry + 2, x + rx - 2, y + ry), 200, 280, fill=g(255))
            for i, (u, v) in enumerate(((-0.5, -0.35), (0.1, -0.6), (0.55, -0.3))):
                xx, yy = int(x + u * rx), int(y + v * ry)
                db.rectangle((xx, yy, xx + 1, yy + 1), fill=(255, 255, 255, 255))
    elif k == "yildiz":                                              # gözlem kubbesi ve yıldız
        base_step(da)
        da.rectangle((12, 28, 43, 40), fill=g(206), outline=K)
        for x in range(16, 42, 6):
            da.rectangle((x, 31, x + 2, 38), fill=g(60))
        dome = Image.new("RGBA", (56, 52))
        ball(dome, c, 28, 17, 16, 120, 255)
        a.paste(dome.crop((0, 0, 56, 29)), (0, 0), dome.crop((0, 0, 56, 29)))
        da.line((11, 28, 45, 28), fill=K)
        da.polygon([(30, 13), (34, 14), (34, 27), (30, 27)], fill=g(40))
        pts = []
        for i in range(10):
            t = -math.pi / 2 + i * math.pi / 5
            r = 9 if i % 2 == 0 else 4
            pts.append((c + math.cos(t) * r, 9 + math.sin(t) * r))
        db.polygon(pts, fill=g(248), outline=K)
    elif k == "dag":                                                 # çan kulesi
        base_step(da)
        da.rectangle((13, 16, 42, 41), fill=g(206), outline=K)
        da.rectangle((19, 20, 36, 40), fill=(28, 22, 32, 255))
        for x in (14, 38):
            da.rectangle((x, 17, x + 3, 40), fill=g(236))
            da.line((x + 3, 17, x + 3, 40), fill=g(150))
        da.polygon([(9, 16), (28, 1), (46, 16)], fill=g(176), outline=K)
        da.line((13, 14, 28, 3), fill=g(240))
        db.polygon([(24, 22), (31, 22), (33, 32), (35, 35), (20, 35), (22, 32)], fill=g(220), outline=K)
        db.line((24, 24, 23, 33), fill=g(255))
        db.rectangle((26, 35, 29, 37), fill=g(160), outline=K)
    elif k == "kristal":                                             # kristal kubbe
        base_step(da)
        dome = Image.new("RGBA", (56, 52))
        dd = ImageDraw.Draw(dome)
        ball(dome, c, 38, 23, 36, 150, 255, 6)
        for x in (-14, -5, 5, 14):
            dd.line((c, 3, c + x, 39), fill=g(130))
        for y in (15, 27):
            dd.line((c - 22, y, c + 22, y), fill=g(150))
        q = dome.crop((0, 0, 56, 39))
        al = Image.new("L", (56, 39))
        ImageDraw.Draw(al).ellipse((5, 2, 51, 74), fill=255)
        b.paste(q, (0, 0), al)
        db.line((5, 38, 51, 38), fill=K)
        db.arc((5, 2, 51, 74), 180, 360, fill=K)
    elif k == "magara":                                              # kaya yığını ve tepedeki işaret taşı
        for x, y, rx, ry in ((14, 42, 13, 9), (42, 42, 13, 9), (28, 34, 17, 14), (20, 24, 9, 8), (35, 22, 10, 9)):
            ball(a, x, y, rx, ry, 110, 236, 4)
        da.rectangle((24, 3, 32, 22), fill=g(222), outline=K)
        da.line((25, 4, 25, 21), fill=g(254))
        db.line((28, 7, 28, 17), fill=g(240), width=2)
        db.line((25, 11, 31, 11), fill=g(240), width=2)
    m = Image.new("RGBA", (112, 52))
    m.paste(a, (0, 0))
    m.paste(b, (56, 0))
    return m


# ------------------------------------------------------------------ dev ağaç, dev mantar
def leaf(seed):
    """44x40 yaprak öbeği"""
    rng = random.Random(seed)
    m, d = new(44, 40)
    blobs = [(22 + math.cos(i * 0.9) * 12, 20 + math.sin(i * 0.9) * 10, rng.randrange(8, 11)) for i in range(7)] + [(22, 19, 13)]
    for x, y, r in blobs:
        d.ellipse((x - r - 1, y - r - 1, x + r + 1, y + r + 1), fill=g(66))
    for x, y, r in blobs:
        d.ellipse((x - r, y - r, x + r, y + r), fill=g(146))
    for x, y, r in blobs:
        d.ellipse((x - r + 1, y - r, x + r - 3, y + r - 4), fill=g(190))
    for x, y, r in blobs:
        if y < 24:
            d.ellipse((x - r + 3, y - r + 1, x + r - 7, y + r - 9), fill=g(228))
    px = m.load()
    for _ in range(90):
        x, y = rng.randrange(3, 41), rng.randrange(3, 37)
        if px[x, y][3] and px[x, y][0] > 100:
            v = px[x, y][0] + rng.choice((-44, -30, 26, 34))
            d.line((x, y, x + 1, y), fill=g(min(255, v)))
    return m


def cap():
    """88x40: konturlu kenar dilimi | düz iç dilim"""
    m, d = new(88, 40)
    d.ellipse((1, 1, 43, 39), fill=K)
    d.ellipse((2, 2, 42, 38), fill=g(150))
    d.ellipse((3, 2, 41, 33), fill=g(214))
    d.ellipse((46, 3, 86, 37), fill=g(214))
    return m


def spots():
    """3 benek: 96x28"""
    m, d = new(96, 28)
    for i, (a, b) in enumerate(((14, 11), (10, 8), (6, 5))):
        c = 16 + i * 32
        d.ellipse((c - a, 14 - b, c + a, 14 + b), fill=(96, 44, 58, 255))
        d.ellipse((c - a + 1, 14 - b + 1, c + a - 1, 14 + b - 1), fill=g(206))
        d.ellipse((c - a + 1, 14 - b + 1, c + a - 3, 14 + b - 4), fill=g(248))
        d.ellipse((c - a + 4, 14 - b + 2, c - 1, 13), fill=g(255))
    return m


if __name__ == "__main__":
    for i, k in enumerate(("blok", "kaba", "duz")):
        save(sheet(k, 100 + i * 50), "s44x_" + k)
        save(gate(k, 700 + i), "s44g_" + k)
    for k in ("kok", "gunes", "buz", "kor", "gelgit", "spor", "yildiz", "dag", "kristal", "magara"):
        save(crown(k), "s44c_" + k)
    for i in range(2):
        save(leaf(5 + i), "s44b_leaf%d" % i)
    save(cap(), "s44b_cap")
    save(spots(), "s44b_spot")
    q = stone(16, 28, "kabuk", 3, 190)                               # ağaç gövdesi / kök cephesi
    ImageDraw.Draw(q).line((0, 27, 15, 27), fill=K)
    save(q, "s44b_bark")
