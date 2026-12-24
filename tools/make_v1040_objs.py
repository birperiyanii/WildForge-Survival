"""1.0.0.4 dünya nesneleri: moloz yığını (3 çeşit), Klasik ve Yeni Tarz. Oyundaki onaylı kaya çizimlerinden
kurulur. Çalıştır: python tools/make_v1040_objs.py"""
import os
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
from make_v1037_items import outline   # noqa: E402

SPR = os.path.join(ROOT, "assets", "sprites")
YT = os.path.join(ROOT, "assets", "packs", "yenitarz")
RAMP = [(66, 60, 64), (104, 96, 98), (146, 136, 132), (190, 180, 170), (224, 216, 204)]


def stone(d, w, h, seed):
    """Köşeli kaya parçası: üst sol aydınlık, alt sağ koyu, çatlak çizgisi."""
    import random
    r = random.Random(seed)
    for y in range(h):
        in_ = (1 if y == 0 else 0) + (1 if y == 0 and w > 6 else 0)
        for x in range(in_, w - in_ - (1 if y in (0, 1) and w > 5 else 0)):
            t = (x / max(1, w - 1)) * 0.55 + (y / max(1, h - 1)) * 0.75
            i = 4 if t < 0.16 else 3 if t < 0.45 else 2 if t < 0.8 else 1
            if y == h - 1:
                i = 0 if x in (0, w - 1) else 1
            if r.random() < 0.09:
                i = max(0, i - 1)
            d[(x, y)] = RAMP[i]
    cx = r.randrange(w // 3, max(w // 3 + 1, 2 * w // 3))
    for k in range(min(3, h - 2)):
        d[(cx + (k % 2), 1 + k)] = RAMP[1]
    return d


LAY = [[(1, 8, 9, 6), (10, 9, 8, 5), (4, 3, 8, 6), (12, 5, 5, 5), (8, 0, 5, 4)],
       [(0, 9, 7, 5), (6, 8, 7, 6), (12, 9, 6, 5), (3, 4, 7, 5), (9, 3, 7, 6)],
       [(0, 10, 7, 5), (6, 8, 10, 7), (1, 5, 7, 6), (11, 4, 6, 5), (6, 2, 7, 6)]]


def pile(n, yeni):
    im = Image.new("RGBA", (20, 18), (0, 0, 0, 0))
    order = sorted(LAY[n], key=lambda s: s[1] + s[3])
    for k, (x, y, w, h) in enumerate(order):
        s = Image.new("RGBA", (w + 2, h + 2), (0, 0, 0, 0))
        for (a, b), c in stone({}, w, h, n * 31 + k).items():
            if a < w and b < h:
                s.putpixel((a + 1, b + 1), c + (255,))
        s = outline(s)                                    # her taşın kendi dış çizgisi: yığın okunur
        if not yeni:                                      # Klasik: yumuşak, ince gölge çizgisi
            px = s.load()
            for i in range(s.width):
                for j in range(s.height):
                    if px[i, j][3] and sum(px[i, j][:3]) < 130:
                        px[i, j] = (52, 46, 50, 255)
        im.alpha_composite(s, (min(x, 20 - s.width), min(y + 1, 18 - s.height)))
    return im


def rim(name, add):
    """Klasik'te zeminle aynı koyulukta kalan nesnenin sol ve üst kenarı aydınlanır (biçimi değişmez)."""
    src = os.path.join(ROOT, "assets", "source", "v1040_" + name + ".png")
    p = os.path.join(SPR, name + ".png")
    if not os.path.exists(src):
        Image.open(p).save(src)
    im = Image.open(src).convert("RGBA")
    out = im.copy()
    w, h = im.size
    for y in range(h):
        for x in range(w):
            r, g, b, a = im.getpixel((x, y))
            if a < 128:
                continue
            edge = any(not (0 <= i < w and 0 <= j < h) or im.getpixel((i, j))[3] < 128
                       for i, j in ((x - 1, y), (x, y - 1), (x + 1, y)))
            if edge:
                out.putpixel((x, y), tuple(min(255, c + d) for c, d in zip((r, g, b), add)) + (a,))
    out.save(p)


def _load(yeni, n):
    p = os.path.join(YT if yeni else SPR, n + ".png")
    return Image.open(p if os.path.exists(p) else os.path.join(SPR, n + ".png")).convert("RGBA")


def _mul(im, k, add=(0, 0, 0)):
    out = im.copy()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = im.getpixel((x, y))
            if a:
                out.putpixel((x, y), tuple(max(0, min(255, int(c * f + d))) for c, f, d in zip((r, g, b), k, add)) + (a,))
    return out


def mine_parts(yeni):
    """Eski maden: kırık ray, çatlak destek, devrilmiş araba, sönük / yanan fener (oyundaki çizimlerden)."""
    out = {}
    rail = _load(yeni, "rail_h")
    b = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    for y in range(16):                                      # ortası kopuk, sağ yarısı kaymış, paslı
        for x in range(16):
            c = rail.getpixel((x, y))
            if not c[3] or x in (7, 8) or (x == 6 and y % 3) or (x == 9 and y % 2):
                continue
            q = (x, y) if x < 7 else (x, y + 2 if y + 2 < 16 else y)
            r, g, bb, a = c
            if abs(r - g) < 26 and abs(g - bb) < 30:          # metal: pas rengi
                l = (r + g + bb) // 3
                c = (min(255, int(l * 1.05 + 20)), int(l * 0.62 + 8), int(l * 0.42), a)
            b.putpixel(q, c)
    for x, y in ((7, 13), (9, 4), (8, 12), (10, 3)):          # kopan kıymıklar
        b.putpixel((x, y), (120, 78, 48, 255))
    out["broken_rail"] = b
    sup = _load(yeni, "mine_support")
    w = _mul(sup, (0.86, 0.82, 0.8))
    crack = [(sup.width // 2 - 1, 4), (sup.width // 2, 5), (sup.width // 2, 6), (sup.width // 2 - 1, 7), (3, 10), (4, 11),
             (4, 12), (3, 13), (sup.width - 4, 8), (sup.width - 5, 9), (sup.width - 4, 10), (sup.width - 5, 12)]
    for x, y in crack:
        if 0 <= x < w.width and 0 <= y < w.height and w.getpixel((x, y))[3]:
            w.putpixel((x, y), (30, 20, 22, 255))
            if x + 1 < w.width and w.getpixel((x + 1, y))[3]:
                w.putpixel((x + 1, y), (226, 178, 120, 255))
    out["weak_support"] = w
    cart = _load(yeni, "minecart").rotate(-28, resample=Image.NEAREST, expand=True)
    cart = cart.crop(cart.getbbox())
    out["broken_cart"] = _mul(cart, (0.95, 0.8, 0.72), (12, 0, 0))
    lamp = _load(yeni, "lamp")
    out["mine_lantern"] = lamp
    off = lamp.copy()
    for y in range(lamp.height):                              # sönük: ışıklı pikseller is rengi
        for x in range(lamp.width):
            r, g, bb, a = lamp.getpixel((x, y))
            if a and r > 170 and g > 110:
                off.putpixel((x, y), (74, 68, 78, a) if r < 235 else (104, 98, 108, a))
    out["old_lantern"] = off
    return out


def meteor_core(yeni):
    """Göktaşı çekirdeği: 24x22 yuvarlak koyu taş, içinden parlayan turuncu çatlaklar."""
    import math
    W, H = 24, 22
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    cx, cy = 11.5, 10.5
    dark = [(44, 36, 46), (66, 54, 64), (92, 76, 84), (124, 106, 108)]
    for y in range(H):
        for x in range(W):
            a = math.atan2(y - cy, x - cx)
            rr = 9.6 + 0.8 * math.sin(a * 5 + 1) + 0.5 * math.sin(a * 9)
            d = math.hypot((x - cx) / 1.05, (y - cy))
            if d > rr:
                continue
            lit = (-(x - cx) * 0.6 - (y - cy) * 0.8) / rr
            i = 3 if lit > 0.62 else 2 if lit > 0.2 else 1 if lit > -0.45 else 0
            im.putpixel((x, y), dark[i] + (255,))
    for px, py in ((7, 6), (15, 5), (16, 13)):                       # krater çukurları
        for x, y, c in ((0, 0, 0), (1, 0, 0), (0, 1, 1), (1, 1, 3), (2, 1, 3)):
            im.putpixel((px + x, py + y), dark[c] + (255,))
    hot = [(255, 236, 150), (255, 170, 60), (222, 86, 34)]
    for path in (((11, 3), (12, 4), (11, 5), (11, 6), (12, 7), (13, 8), (12, 9), (11, 10), (10, 11), (10, 12), (11, 13), (12, 14),
                  (12, 15), (11, 16), (11, 17)), ((13, 8), (14, 9), (15, 9), (16, 10), (17, 10), (18, 10)),
                 ((10, 11), (9, 11), (8, 12), (7, 13), (6, 13), (5, 12), (4, 12)), ((12, 14), (13, 15), (14, 16), (15, 16))):
        for n, (x, y) in enumerate(path):
            im.putpixel((x, y), hot[0 if 3 < n < 11 else 1] + (255,))
            for dx in (-1, 1):
                q = (x + dx, y)
                if im.getpixel(q)[3] and im.getpixel(q)[:3] in dark:
                    im.putpixel(q, hot[2] + (255,))
    out = outline(im)
    return out if yeni else _mul(out, (0.94, 0.94, 0.96), (6, 4, 6))


def tp_station(yeni, frame):
    """Işınlanma istasyonu: taş kaide, iki yanda kristal başlıklı direk, ortada dönen mor ışık (4 kare)."""
    import math
    W, H = 26, 32
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    st = [(70, 66, 82), (102, 98, 116), (142, 138, 154), (188, 184, 196)]
    gold = [(150, 98, 34), (214, 156, 58), (250, 214, 112)]
    cr = [(92, 44, 160), (150, 84, 224), (204, 150, 255), (246, 226, 255)]
    px = im.putpixel
    for y in range(23, 31):                                         # kaide: iki basamak
        x0, x1 = (3, 22) if y < 26 else (1, 24)
        for x in range(x0, x1 + 1):
            c = st[3] if y in (23, 26) else st[2] if x < 9 else st[1]
            if y in (25, 30):
                c = st[0]
            px((x, y), c + (255,))
    for x in (6, 12, 13, 19):
        px((x, 28), gold[1] + (255,))
        px((x, 27), gold[2] + (255,))
    for s in (3, 19):                                               # direkler ve altın halkalar
        for y in range(9, 23):
            for i in range(4):
                c = st[3 - i] if i < 3 else st[0]
                if y in (11, 21):
                    c = gold[2 - min(2, i)]
                px((s + i, y), c + (255,))
        for y, w in ((3, 1), (4, 1), (5, 2), (6, 2), (7, 2), (8, 1)):  # kristal
            for i in range(-w + 1, w + 1):
                px((s + 1 + i, y), (cr[3] if i == -w + 1 else cr[2] if i <= 0 else cr[1]) + (255,))
    out = outline(im)
    ph = frame * math.pi / 2                                         # ışık: dönen halka
    cx, cy = 12.5, 15.0
    for y in range(8, 23):
        for x in range(7, 19):
            dx, dy = (x - cx) / 5.4, (y - cy) / 7.2
            d = math.hypot(dx, dy)
            if d > 1 or out.getpixel((x, y))[3]:
                continue
            v = math.sin(math.atan2(dy, dx) * 2 + d * 5.0 - ph)
            i = 3 if d < 0.22 else (2 if v > 0.35 else 1 if v > -0.4 else 0)
            out.putpixel((x, y), cr[i] + (235 if d < 0.8 else 170,))
    return out if yeni else _mul(out, (0.93, 0.93, 0.93), (8, 6, 4))


def tp_icon():
    """Eşya simgesi 16x16: küçük istasyon."""
    P = {"s": (102, 98, 116), "S": (160, 156, 172), "d": (70, 66, 82), "g": (214, 156, 58), "c": (150, 84, 224),
         "C": (222, 186, 255), "v": (92, 44, 160), "w": (246, 226, 255)}
    rows = ["................", "..C.........C...", ".Cc........Cc...", ".cc..CCc...cc...", ".Ss.CcvcC..Ss...", ".Ss.cvCvc..Ss...",
            ".gg.cCwCv..gg...", ".Ss.CvCcc..Ss...", ".Ss.CcvcC..Ss...", ".Ss..cCC...Ss...", ".gg........gg...", ".SSSSSSSSSSss...",
            "SSSSggSSggssss..", "ssssssssssdddd..", "................", "................"]
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    for y, r in enumerate(rows):
        for x, c in enumerate(r):
            if c in P and x + 1 < 16:
                im.putpixel((x + 1, y + 1), P[c] + (255,))
    return outline(im)


def met_ball(n):
    """Ateş topu: 3 kare, 20x20."""
    import math
    im = Image.new("RGBA", (20, 20), (0, 0, 0, 0))
    ramp = [(255, 250, 214), (255, 222, 120), (255, 160, 50), (226, 84, 32), (130, 40, 34)]
    for y in range(20):
        for x in range(20):
            a = math.atan2(y - 9.5, x - 9.5)
            d = math.hypot(x - 9.5, y - 9.5) / (8.2 + 1.1 * math.sin(a * 6 + n * 2.1))
            if d <= 1:
                i = 0 if d < 0.32 else 1 if d < 0.55 else 2 if d < 0.76 else 3 if d < 0.92 else 4
                im.putpixel((x, y), ramp[i] + (255,))
    return im


def main():
    tp_icon().save(os.path.join(SPR, "icon_tp_station.png"))
    for n in range(3):
        met_ball(n).save(os.path.join(SPR, "met_ball_%d.png" % n))
    for yeni in (False, True):
        d_ = YT if yeni else SPR
        meteor_core(yeni).save(os.path.join(d_, "meteor_core.png"))
        for f in range(4):
            tp_station(yeni, f).save(os.path.join(d_, "tp_station_%d.png" % f if f else "tp_station.png"))
    for yeni in (False, True):
        for n, im in mine_parts(yeni).items():
            im.save(os.path.join(YT if yeni else SPR, n + ".png"))
    rim("obsidian_rock", (74, 58, 96))
    for n in range(3):
        pile(n, False).save(os.path.join(SPR, "rubble_pile_%d.png" % n))
        pile(n, True).save(os.path.join(YT, "rubble_pile_%d.png" % n))


if __name__ == "__main__":
    main()
