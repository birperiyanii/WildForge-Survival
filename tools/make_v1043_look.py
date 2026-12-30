"""1.0.0.4.3 karakter: Kadın / Erkek bedeni, 14 yeni saç, 8 üst ve 5 alt giyim (pc_*: gri tonlu katman, seçilen renkle boyanır;
pc_x_*: kendi renginde ayrıntı), giyilince görünmeyen 8 takımın katmanları (fx/armor43b.png) ve 4 pelerin (fx/cape43.png).
python tools/make_v1043_look.py [önizleme.png]"""
import os
import random
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]
SPR = os.path.join(ROOT, "assets", "sprites")
FX = os.path.join(ROOT, "assets", "fx")
DIRS = ("down", "up", "left", "right")
W, H = 16, 24


def load(n):
    return Image.open(os.path.join(SPR, n + ".png")).convert("RGBA")


def save(im, n):
    im.save(os.path.join(SPR, n + ".png"), optimize=True)


def g(v):
    v = max(0, min(255, int(v * 26 + 8)))
    return (v, v, v, 255)


def mirror(im):
    return im.transpose(Image.FLIP_LEFT_RIGHT)


# ---------------------------------------------------------------------------- saç
def spans(s):
    """'1:5-10 2:3-12,14-14' -> {(x, y)}"""
    out = set()
    for part in s.split():
        y, xs = part.split(":")
        for q in xs.split(","):
            a, _, b = q.partition("-")
            out |= {(x, int(y)) for x in range(int(a), int(b or a) + 1)}
    return out


def shade(px, seed, flow=None):
    """Kenarı koyu, sol üstü açık, dokulu saç kütlesi. flow(x, y): tutam çizgisi (-1..1)."""
    im = Image.new("RGBA", (W, H))
    r = random.Random(seed)
    if not px:
        return im
    y0 = min(y for _x, y in px)
    for x, y in px:
        if not (0 <= x < W and 0 <= y < H):
            continue
        n = [(x + a, y + b) in px for a, b in ((-1, 0), (1, 0), (0, -1), (0, 1))]
        v = 7.2 + (0.9 if y - y0 < 3 and x < 9 else 0) - (y - y0) * 0.07 + r.choice((-0.6, 0, 0, 0.6))
        if flow:
            v += flow(x, y)
        if not n[0] or not n[1] or not n[3]:
            v = 3.6 + r.choice((0, 0.5))
        elif not n[2]:
            v = 3.2
        im.putpixel((x, y), g(v))
    return im


CAP = {"down": "1:5-10 2:3-12 3:3-12 4:3-12 5:3-12", "left": "1:6-11 2:5-12 3:4-13 4:4-13 5:4-13 6:5-12 7:6-11",
       "up": "1:5-10 2:4-11 3:3-12 4:3-12 5:3-12 6:3-12 7:3-12 8:3-12 9:4-11 10:5-10"}
strand = lambda x, y: (0.8 if x % 3 == 0 else -0.9 if x % 3 == 1 else 0)
wave = lambda x, y: (0.9 if (x + y // 2) % 3 == 0 else -0.8 if (x + y // 2) % 3 == 1 else 0)
braid = lambda x, y: 0
back = lambda x, y: (0.7 if y % 2 else -0.7)
# saç: (ad, cinsiyet, {yön: ek parçalar}, tutam, {yön: baştan çıkan})
HAIRS = {
    "ponytail": ("At Kuyruğu", "f", {"down": "6:3-5,11-12 7:3,12 5:13 6:13-14 7:13-14 8:13-14 9:13-14 10:14",
                                     "left": "3:14 4:14-15 5:13-15 6:13-15 7:12-15 8:13-15 9:13-15 10:13-15 11:14-15 12:14-15 13:14",
                                     "up": "6:3-12 11:6-9 12:6-9 13:6-9 14:6-9 15:7-9 16:7-8"}, strand, {}),
    "bob": ("Küt Saç", "f", {"down": "6:2-13 7:2-4,11-13 8:2-3,12-13 9:2-3,12-13 10:2-3,12-13 11:2-3,12-13 3:2-13 4:2-13 5:2-13",
                             "left": "6:4-14 7:6-14 8:7-14 9:7-14 10:7-14 11:8-13 4:4-14 5:4-14",
                             "up": "4:2-13 5:2-13 6:2-13 7:2-13 8:2-13 9:2-13 10:2-13 11:3-12"}, strand, {}),
    "wavy": ("Dalgalı Uzun", "f", {"down": "3:2-13 4:2-13 5:2-13 6:2-5,11-13 7:1-3,12-14 8:2-3,12-13 9:1-3,12-14 10:1-2,13-14 11:2-3,12-13 12:1-3,12-14 13:1-2,13-14 14:2-3,12-13",
                                   "left": "4:4-14 5:4-14 6:5-14 7:7-15 8:8-14 9:9-15 10:9-15 11:10-14 12:9-15 13:10-15 14:11-14",
                                   "up": "3:2-13 4:2-13 5:2-13 6:2-13 7:1-14 8:2-13 9:1-14 10:1-14 11:2-13 12:1-14 13:2-14 14:3-12 15:4-6,8-11"}, wave, {}),
    "twin": ("İki Örgü", "f", {"down": "6:3-5,10-12 7:2-3,12-13 8:2-3,12-13 9:2-3,12-13 10:2-3,12-13 11:2-3,12-13 12:2-3,12-13 13:2-3,12-13 15:2-3,12-13",
                               "left": "6:4-12 7:9-12 8:9-11 9:9-11 10:9-10 11:9-10 12:9-10 13:9-10 15:9-10",
                               "up": "11:3-4,11-12 12:3-4,11-12 13:3-4,11-12 14:3-4,11-12 16:3-4,11-12"}, strand, {}),
    "curly": ("Kıvırcık Kabarık", "f", {"down": "0:4-5,7-8,10-11 1:2-13 2:1-14 3:1-14 4:0-15 5:1-14 6:0-4,11-15 7:1-3,12-14 8:0-3,12-15 9:1-3,12-14 10:0-2,13-15 11:1-2,13-14",
                                        "left": "0:6-7,9-10,12 1:4-14 2:3-15 3:3-15 4:3-15 5:4-15 6:5-15 7:7-15 8:7-15 9:8-15 10:8-15 11:9-14 12:10-11,13",
                                        "up": "0:4-5,7-8,10-11 1:2-13 2:1-14 3:1-14 4:0-15 5:0-15 6:0-15 7:0-15 8:0-15 9:1-14 10:0-15 11:1-14 12:2-4,6-9,11-13"}, None, {}),
    "bangs": ("Kâküllü Uzun", "f", {"down": "6:2-13 7:2-4,8,12-13 8:2-3,12-13 9:2-3,12-13 10:2-3,12-13 11:2-3,12-13 12:2-3,12-13 13:2-3,12-13 14:2-3,12-13 4:2-13 5:2-13",
                                    "left": "4:3-14 5:3-14 6:3-14 7:7-14 8:8-14 9:9-14 10:9-14 11:9-14 12:9-14 13:9-14 14:10-14",
                                    "up": "4:2-13 5:2-13 6:2-13 7:2-13 8:2-13 9:2-13 10:2-13 11:2-13 12:2-13 13:2-13 14:2-13 15:3-12"}, strand, {}),
    "crown": ("Taç Örgü", "f", {"down": "0:5-10 6:3-4,11-12 7:3,12", "left": "0:6-11 8:12-14 9:12-14 10:12-14 7:12-14",
                                "up": "0:5-10 10:5-10 11:6-9 12:6-9"}, strand, {}),
    "fade": ("Yanları Kısa", "m", {"down": "0:5-10 1:4-11 6:3,12", "left": "0:6-11 1:5-12", "up": "0:5-10 1:4-11 2:3-12"}, wave, {}),
    "slick": ("Geriye Taranmış", "m", {"down": "", "left": "3:14 4:14 5:13-14 6:13-14 7:12-14 8:12-13", "up": "11:5-10"}, None,
              {"down": "4:5-10 5:4-11", "left": "5:4-6 4:4 6:5-7 7:6-8"}),
    "mohawk": ("Mohikan", "m", None, None, {}),
    "curls": ("Kısa Kıvırcık", "m", {"down": "0:4,6-7,9,11 1:3-12 2:2-13 3:2-13 4:2-13 5:2-13 6:3-4,6,9,11-12",
                                     "left": "0:5,7-8,10,12 1:4-13 2:4-14 3:3-14 4:3-14 5:4-14 6:4-13 7:7-13 8:10-12",
                                     "up": "0:4,6-7,9,11 1:3-12 2:2-13 3:2-13 4:2-13 5:2-13 6:2-13 7:2-13 8:3-12 9:4-6,8-10"}, None, {}),
    "manbun": ("Tepe Topuzu", "m", {"down": "0:6-9 -1:6-9 6:3,12", "left": "0:9-12 1:9-13 2:10-14", "up": "0:6-9 1:5-10 2:5-10"}, strand,
               {"down": "5:5-10", "left": "5:4-5 6:5-6"}),
    "fringe": ("Perçemli", "m", {"down": "0:5-9 6:3-9,12 7:3-5", "left": "6:3-12 7:4-5,9-11 5:3-13", "up": ""}, wave, {}),
    "side": ("Yana Taranmış", "m", {"down": "0:7-12 1:5-13 2:3-13 3:3-13 6:3,11-12", "left": "0:5-10 1:4-11", "up": "0:4-9 1:3-11"}, wave, {}),
}


def hair(k):
    nm, _s, add, flow, cut = HAIRS[k]
    out = {}
    for i, d in enumerate(("down", "left", "up")):
        if k == "mohawk":
            px = spans({"down": "0:7-8 1:6-9 2:6-9 3:6-9 4:6-9 5:7-8", "left": "0:6,8,10 1:5-11 2:5-12 3:6-13 4:9-13 5:11-13 6:12-13 7:12-13 8:12",
                        "up": "0:7-8 1:6-9 2:6-9 3:6-9 4:6-9 5:6-9 6:6-9 7:6-9 8:6-9 9:7-8"}[d])
        else:
            px = (set() if k in ("curly", "curls") else spans(CAP[d])) | spans(add.get(d, ""))
            px -= spans(cut.get(d, ""))
        im = shade(px, k + d, flow)
        P = im.load()
        if k == "mohawk":                                   # yanlarda kısa kök
            root = spans({"down": "3:4-5,10-11 4:3-5,10-12 5:3-4,11-12", "left": "3:5 4:5-8 5:6-10 6:9-11 7:10-11",
                          "up": "3:4-5,10-11 4:3-5,10-12 5:3-5,10-12 6:3-5,10-12 7:3-5,10-12 8:4-5,10-11"}[d])
            for x, y in root:
                if P[x, y][3] == 0:
                    P[x, y] = g(3.4 + (x * 3 + y) % 3 * 0.5)
        if k == "fade":
            for x, y in list(px):
                if y >= 4 and (d != "down" or x in (3, 4, 11, 12)) and (d != "left" or x > 5):
                    P[x, y] = g((4.6 if y < 6 else 3.6) + (x * 3 + y) % 3 * 0.4)
        if k == "slick":
            for x, y in px:
                if P[x, y][0] > 130 and (y % 2 if d == "left" else x % 2):
                    P[x, y] = g(9.0)
        if k in ("twin", "crown", "curly", "curls"):        # örgü boğumu / bukle
            for x, y in px:
                if not (0 <= x < W and 0 <= y < H):
                    continue
                if k == "twin" and y > 6 and (x < 4 or x > 11 or d == "left" and x > 8 or d == "up" and y > 10):
                    P[x, y] = g(8.2 if (x + y) % 2 else 4.2)
                elif k == "crown" and (y < 2 or d == "up" and y > 9 or d == "left" and y > 7):
                    P[x, y] = g(8.8 if (x + y) % 2 else 4.4)
                elif k in ("curly", "curls"):
                    a = random.Random(x // 2 * 31 + (y + x // 2 % 2) // 2 * 7 + len(k)).random()
                    c = ((x % 2) + ((y + x // 2 % 2) % 2) * 2)       # 2x2 bukle: sol üstü açık, sağ altı koyu
                    P[x, y] = g((8.4, 6.8, 6.4, 4.0)[c] + a * 0.8)
        if k == "side" and d == "down":
            for y in (1, 2, 3):
                P[4 + (y == 1), y] = g(2.6)
        if k == "bob":
            for x, y in px:
                if P[x, y][0] > 130 and y == 3:
                    P[x, y] = g(9.0)
        out[d] = im
    out["right"] = mirror(out["left"])
    return out


TIE = (214, 70, 84, 255)


def hair_extra(k, d):
    """Kendi renginde toka: tutamın bağlandığı yer."""
    im = Image.new("RGBA", (W, H))
    m = {"ponytail": {"down": ((13, 4),), "left": ((13, 4), (13, 5)), "up": ((6, 10), (7, 10), (8, 10), (9, 10))},
         "twin": {"down": ((2, 14), (3, 14), (12, 14), (13, 14)), "left": ((9, 14), (10, 14)), "up": ((3, 15), (4, 15), (11, 15), (12, 15))}}.get(k)
    if not m:
        return None
    for q in m["left" if d == "right" else d]:
        im.putpixel(q, TIE)
    return mirror(im) if d == "right" else im


# ---------------------------------------------------------------------------- beden
def body(d, f):
    """Kadın bedeni: çenesi dar, omzu ve kolu içeride."""
    from game.v1043.look43 import shape
    im = load("pc_body_%s_%d" % (d, f))
    arms = Image.new("RGBA", (W, H))
    for y in range(10, 18):
        for x in range(W):
            if y >= 12 or (d in ("down", "up") and x in (3, 12)):
                p = im.getpixel((x, y))
                if p[3] > 100:
                    arms.putpixel((x, y), p)
                    im.putpixel((x, y), (0, 0, 0, 0))
    a = Image.frombytes("RGBA", (W, H), bytes(shape(arms.tobytes(), W, H, 0, d, skin=True)))
    for q in ((3, 9), (12, 9), (4, 10), (11, 10)):
        im.putpixel(q, (0, 0, 0, 0))
    im.alpha_composite(a)
    return im


def face(d):
    """Kirpik ve dudak (kendi renginde)."""
    im = Image.new("RGBA", (W, H))
    if d == "up":
        return im
    L = (34, 22, 30, 255)
    if d == "down":
        for q in ((5, 7), (11, 7), (5, 6), (11, 6)):
            im.putpixel(q, L)
        for x in (7, 8, 9):
            im.putpixel((x, 10), (196, 72, 84, 255))
        im.putpixel((8, 10), (164, 48, 64, 255))
        return im
    for q in ((5, 7), (5, 6)):
        im.putpixel(q, L)
    im.putpixel((5, 10), (190, 66, 80, 255))
    return mirror(im) if d == "right" else im


# ---------------------------------------------------------------------------- üst giyim
CREAM, WHITE, GOLD, BROWN, RED = (236, 226, 204, 255), (240, 242, 246, 255), (232, 186, 74, 255), (96, 62, 38, 255), (186, 54, 58, 255)


def dark(c, k=0.75):
    return tuple(int(v * k) for v in c[:3]) + (255,)


SHIRTS = {"dress": ("Elbise", "f"), "blouse": ("Bluz", "f"), "cardigan": ("Hırka", "f"), "sash": ("Kuşaklı Üst", "f"),
          "button": ("Gömlek", "m"), "hoodie": ("Kapüşonlu", "m"), "overalls": ("Tulum", "m"), "coat": ("Uzun Palto", "m")}
LEGY = 16


def rowx(im, y):
    return [x for x in range(W) if im.getpixel((x, y))[3] > 100]


def shirt(k, d, f):
    """-> (boyanan katman, kendi renginde ayrıntı)"""
    if d == "right":
        a, b = shirt(k, "left", f)
        return mirror(a), mirror(b)
    im, ex = load("pc_shirt_tunic_%s_%d" % (d, f)), Image.new("RGBA", (W, H))
    P, E = im.load(), ex.load()
    front, side = d == "down", d == "left"
    c0, c1 = (7, 8) if d != "left" else (5, 5)

    def clear(x, y):
        P[x, y] = (0, 0, 0, 0)

    def skirt(rows, light=7.4):
        for y, (a, b) in rows.items():
            sw = (0 if f == 0 else 1 if f == 1 else -1) if y >= 19 else 0
            for x in range(a + sw, b + sw + 1):
                edge = x in (a + sw, b + sw)
                fold = (x - sw) % 3 == 0
                P[x, y] = g(3.6 if edge else (light - 1.8 if fold else light) - (y - 17) * 0.25)
    if k == "dress":
        if front:
            clear(7, 11); clear(8, 11)
        skirt({17: (4, 11), 18: (4, 11), 19: (3, 12), 20: (3, 12)} if d != "left" else {17: (4, 11), 18: (4, 11), 19: (4, 12), 20: (4, 12)})
        for x in rowx(im, 16):
            E[x, 16] = CREAM if x not in (4, 11) else dark(CREAM)
        for x in rowx(im, 20):
            if x % 2:
                E[x, 20] = CREAM
    elif k == "blouse":
        if front:
            for q in ((7, 11), (8, 11), (7, 12), (8, 12)):
                clear(*q)
            E[6, 11] = E[9, 11] = E[6, 12] = E[9, 12] = CREAM; E[7, 13] = E[8, 13] = CREAM
        if side:
            clear(4, 11); E[5, 11] = CREAM
        for x in rowx(im, 17):
            clear(x, 17)
        for x in rowx(im, 12):
            if x in (3, 12):
                P[x, 12] = g(9.4)
        for x in rowx(im, 15):
            P[x, 15] = g(4.4)
    elif k == "cardigan":
        for y in range(11, 18):
            if front:
                for x in (6, 7, 8, 9) if y < 14 else (7, 8):
                    if P[x, y][3]:
                        E[x, y] = CREAM if x in (7, 8) else P[x, y][:3] and dark(CREAM, 0.86)
                for x in (5, 10) if y < 14 else (6, 9):
                    P[x, y] = g(4.0)
            elif side:
                for x in (4, 5):
                    if P[x, y][3]:
                        E[x, y] = CREAM
                P[6, y] = g(4.0)
        for x in range(4, 12):
            for y in range(12, 17):
                if P[x, y][3] and (x + y) % 2 and P[x, y][0] > 150:
                    P[x, y] = g(6.4)
    elif k == "sash":
        if front:
            for i, y in enumerate(range(11, 15)):           # çapraz kapanan yaka
                P[5 + i, y] = g(3.4); P[min(11, 10 - i), y] = g(9.4 if i < 2 else 7.0)
            clear(7, 11); clear(8, 11)
        for y in (15, 16):
            for x in rowx(im, y):
                if 4 <= x <= 11:
                    E[x, y] = RED if y == 15 else dark(RED)
        if front:
            E[10, 17] = RED; E[10, 18] = dark(RED); E[9, 17] = dark(RED)
        if side:
            E[10, 17] = RED; E[10, 18] = dark(RED)
        if d == "up":
            E[7, 17] = E[8, 17] = RED; E[7, 18] = dark(RED)
    elif k == "button":
        for x in rowx(im, 11):
            if front and x in (5, 6, 9, 10):
                E[x, 11] = WHITE
            elif d == "up" and 5 <= x <= 10:
                E[x, 11] = WHITE
            elif side and x in (4, 5, 6):
                E[x, 11] = WHITE
        if front:
            clear(7, 11); clear(8, 11); E[6, 12] = E[9, 12] = dark(WHITE, 0.85)
            for y in range(12, 18):
                P[8, y] = g(4.2); P[7, y] = g(8.6)
            for y in (13, 15):
                E[7, y] = WHITE
            P[10, 13] = g(4.4); P[9, 13] = g(4.4)
        for x in rowx(im, 17):
            P[x, 17] = g(5.0)
    elif k == "hoodie":
        hood = {"down": ((4, 11), (5, 10), (6, 10), (9, 10), (10, 10), (11, 11), (5, 11), (10, 11), (4, 10), (11, 10)),
                "up": tuple((x, y) for y in (9, 10, 11, 12) for x in range(4, 12) if y > 9 or 5 <= x <= 10),
                "left": ((9, 9), (10, 9), (11, 9), (8, 10), (9, 10), (10, 10), (11, 10), (12, 10), (9, 11), (10, 11), (11, 11), (12, 11), (7, 11))}[d]
        for x, y in hood:
            P[x, y] = g(5.2 if (x + y) % 3 else 6.8)
        if d == "up":
            for x in range(5, 11):
                P[x, 12] = g(3.4)
        if front:
            clear(7, 11); clear(8, 11)
            E[6, 12] = E[9, 12] = WHITE; E[6, 13] = E[9, 13] = dark(WHITE)
            for y in (15, 16):
                for x in range(6, 10):
                    P[x, y] = g(5.0 if y == 15 else 6.0)
            P[5, 16] = P[10, 16] = g(5.0)
        for x in rowx(im, 17):
            P[x, 17] = g(4.0)
    elif k == "overalls":
        for y in range(10, 14):                             # içteki açık gömlek
            for x in rowx(im, y):
                if y < 13 or x in (3, 12, 4, 11):
                    v = P[x, y][0] / 255.0
                    E[x, y] = tuple(int(c * (0.62 + 0.42 * v)) for c in CREAM[:3]) + (255,)
        for y in (11, 12):
            for x in ((5, 10) if d != "left" else (6, 9)):
                E[x, y] = (0, 0, 0, 0); P[x, y] = g(5.2)
        for y in range(13, 18):
            for x in rowx(im, y):
                if 5 <= x <= 10:
                    P[x, y] = g(7.6 if (x + y) % 4 else 6.6)
        if front:
            E[5, 13] = E[10, 13] = GOLD
            for x in range(6, 10):
                P[x, 14] = g(4.6)
            P[6, 15] = P[9, 15] = g(4.6)
        leg = load("pc_pants_%s_%d" % (d, f))
        for y in range(16, 21):
            for x in rowx(leg, y):
                if y < 18 and P[x, y][3]:
                    continue
                P[x, y] = g(leg.getpixel((x, y))[0] / 26.0 + (1.6 if leg.getpixel((x, y))[0] > 120 else 0.4))
        for x in rowx(leg, 20):
            if P[x, 20][3]:
                P[x, 20] = g(4.4)
    elif k == "coat":
        rows = {17: (4, 11), 18: (4, 11), 19: (4, 11)}
        for y, (a, b) in rows.items():
            for x in range(a, b + 1):
                if y >= 18 and ((front and x in (7, 8)) or (side and x in (4, 5))):
                    continue
                P[x, y] = g(3.8 if x in (a, b) or (front and x in (6, 9) and y >= 18) else 6.4 - (y - 17) * 0.3 + (0.5 if x % 2 else 0))
        if front:
            for y in range(11, 18):
                P[8, y] = g(3.6)
            for x in (5, 6, 9, 10):
                P[x, 11] = g(8.8)
            P[6, 12] = P[9, 12] = g(8.8); clear(7, 11)
            for y in (13, 15, 17):
                E[7, y] = GOLD
        if side:
            for y in range(12, 18):
                P[5, y] = g(3.8)
            P[4, 11] = P[5, 11] = g(8.8)
        if d == "up":
            for x in range(4, 12):
                P[x, 11] = g(8.4)
            for y in range(16, 20):
                P[7, y] = g(3.6)
            E[6, 15] = E[9, 15] = GOLD
    return im, ex


# ---------------------------------------------------------------------------- alt giyim
PANTS = {"skirt": ("Etek", "f"), "long_skirt": ("Uzun Etek", "f"), "leggings": ("Tayt", "f"), "baggy": ("Şalvar", "m"), "rolled": ("Kıvrık Paça", "m")}
BARE = ("skirt", "long_skirt", "rolled")                   # altında bacak görünen


def pants(k, d, f):
    if d == "right":
        a, b = pants(k, "left", f)
        return mirror(a), mirror(b)
    src = load("pc_pants_%s_%d" % (d, f))
    im, ex = Image.new("RGBA", (W, H)), Image.new("RGBA", (W, H))
    P, E = im.load(), ex.load()
    if k in ("skirt", "long_skirt"):
        rows = {16: (4, 11), 17: (4, 11), 18: (3, 12), 19: (3, 12)} if k == "skirt" else {16: (4, 11), 17: (4, 11), 18: (4, 11), 19: (3, 12), 20: (3, 12)}
        for y, (a, b) in rows.items():
            sw = (0, 1, -1)[f] if y >= (18 if k == "skirt" else 19) else 0
            if d == "left" and b == 12:
                a = 4
            for x in range(a + sw, b + sw + 1):
                P[x, y] = g(3.6 if x in (a + sw, b + sw) or y == max(rows) else (5.6 if (x - sw) % 2 else 7.4) if k == "skirt" else 5.6 if (x - sw) % 3 == 0 else 7.2)
        return im, ex
    for y in range(16, 22):
        for x in rowx(src, y):
            v = src.getpixel((x, y))[0] / 26.0
            if k == "leggings":
                P[x, y] = g(v + 0.8 if y < 19 else 0)
                if y >= 19:                                 # deri çizme
                    P[x, y] = (0, 0, 0, 0)
                    E[x, y] = BROWN if y > 19 else dark((150, 104, 66), 1.0)
            elif k == "rolled":
                if y < 19:
                    P[x, y] = g(v)
                elif y == 19:
                    E[x, y] = CREAM
            else:
                P[x, y] = g(v if y == 21 else v + 0.6)
    if k == "baggy":
        for y in range(16, 21):
            xs = rowx(src, y)
            if not xs or (d != "left" and f and y == 20 and len(xs) < 4):
                continue
            a, b = min(xs) - (1 if 17 <= y < 20 else 0), max(xs) + (1 if 17 <= y < 20 else 0)
            for x in range(a, b + 1):
                if y == 20 and x not in xs:
                    continue
                if y == 19 and d != "left" and a + 3 < x < b - 3 + 1 and x not in xs:
                    continue
                P[x, y] = g(3.8 if x in (a, b) or y == 20 else 6.8 if (x + y) % 3 else 5.4)
    return im, ex


# ---------------------------------------------------------------------------- takımlar ve pelerinler
SETS = ("storm", "tide", "nomad", "polar", "jungle", "wyrm", "cloth", "leather")
ICON = {"wyrm": ("wyrm_helmet", "wyrm_scale_chest", "wyrm_pants"), "cloth": (None, "cloth_tunic", "cloth_trousers")}
CAPES = ("wool_cape", "desert_cloak", "wind_cape", "petal_cape")


def tones(ic):
    """Simgenin malzeme renkleri, koyudan açığa 4 ton + süs rengi."""
    import colorsys
    cs = [c[:3] for c in ic.getdata() if c[3] > 100 and sum(c[:3]) > 150]
    cs.sort(key=sum)
    t = [cs[int(len(cs) * q)] for q in (0.12, 0.38, 0.66, 0.92)]
    if sum(t[3]) - sum(t[0]) < 150:                          # düz renkli simge: tonları kendisi açılır
        b = t[1] if sum(t[1]) < 560 else t[0]
        t = [tuple(min(255, int(v * q)) for v in b) for q in (0.5, 0.74, 0.96, 1.2)]
    mid = colorsys.rgb_to_hsv(*[v / 255.0 for v in t[2]])

    def far(c):
        h, s, v = colorsys.rgb_to_hsv(*[q / 255.0 for q in c])
        dh = abs(h - mid[0])
        return min(dh, 1 - dh) * s * 3 + abs(v - mid[2]) * 0.4
    return t, max(set(cs), key=lambda c: far(c) + cs.count(c) / len(cs))


OUT = (38, 26, 38, 255)
CREST = {   # takımın kendi süsü: ön/arka ve yan görünüşte (x, y, renk: a süs, 3 açık, 1 koyu)
    "storm": ("7:0-3a 8:1-3a 6:2-33 9:3-3a", "8:0-3a 9:1-3a 10:2-3a 7:2-33"),
    "tide": ("7:0-7a 8:0-7a", "8:0-3a 9:0-3a 10:1-3a 11:2-4a 12:3-5a"),
    "nomad": ("3:7-93 12:7-91 5:7-7a 10:7-7a", "13:8-133 14:9-141 8:7-7a"),
    "polar": ("2:8-133 13:8-133 3:9-143 12:9-143 4:4-43 11:4-43", "8:8-133 13:12-143 9:8-83 9:13-133"),
    "jungle": ("4:2-4a 5:3-4a 11:2-4a 10:3-4a 7:3-43", "6:3-4a 7:2-4a 11:2-4a 12:3-5a"),
    "wyrm": ("2:2-51 1:1-23 3:4-51 13:2-51 14:1-23 12:4-51", "11:3-41 12:2-31 13:1-23")}


def hood(m, d, t, acc):
    """Takım miğferi: yüzü açık, başa oturan; 16x28 tuvalde (gövdeden 4 satır yukarıda)."""
    if d == "right":
        return mirror(hood(m, "left", t, acc))
    out = Image.new("RGBA", (16, 28))
    if d == "left":
        mask = spans("4:6-11 5:4-12 6:3-13 7:3-13 8:3-13 9:3-13 10:8-13 11:8-13 12:8-13 13:8-13 14:9-12")
    else:
        mask = spans("4:5-10 5:3-12 6:2-13 7:2-13 8:2-13 9:2-13 10:2-13 11:2-13 12:2-13 13:2-13 14:3-12")
        if d == "down":
            mask -= spans("9:5-10 10:4-11 11:4-11 12:4-11 13:4-11 14:5-10")
    for x, y in mask:
        e = any((x + a, y + b) not in mask for a, b in ((-1, 0), (1, 0), (0, -1), (0, 1)))
        inner = d == "down" and 4 <= x <= 11 and y >= 8 or d == "left" and (y == 9 and x < 8 or x == 8 and y >= 10)
        v = 3 if (x in (5, 6) and y < 8) else 2 if x < 9 else 1 if x < 12 else 0
        c = tuple(t[0]) if inner else OUT[:3] if e else tuple(t[v]) if y != 8 else tuple(acc)
        out.putpixel((x, y), tuple(c) + (255,))
    for q in CREST[m][1 if d == "left" else 0].split():
        x, rg = q.split(":")
        c = acc if rg[-1] == "a" else t[int(rg[-1])]
        a, b = rg[:-1].split("-")
        for y in range(int(a), int(b) + 1):
            if d == "down" and 4 <= int(x) <= 11 and y >= 9:
                continue
            out.putpixel((int(x), y), tuple(c) + (255,))
    return out


def armor():
    import make_v1040_armor as M40
    CW, CH = M40.CW, M40.CH
    sh = Image.new("RGBA", (CW * 36, CH * len(SETS)))
    for j, m in enumerate(SETS):
        for pi, part in enumerate(("helmet", "chest", "pants")):
            nm = ICON.get(m, tuple("%s_%s" % (m, p) for p in ("helmet", "chest", "pants")))[pi]
            if nm is None:
                continue
            ic = M40.load("icon_" + nm)
            t, acc = tones(ic)
            for di, d in enumerate(M40.DIRS):
                for f in range(3):
                    if part == "helmet" and m == "leather":
                        im = Image.new("RGBA", (CW, CH)); im.paste(load("ov_head_leather"), (0, 4))
                    elif part == "helmet":
                        im = hood(m, d, t, acc)
                    else:
                        im = M40.recolor(M40.load("pc_%s_%s_%d" % ("shirt_tunic" if part == "chest" else "pants", d, f)), t, (38, 26, 38), acc,
                                         "chest" if part == "chest" else "legs")
                    sh.paste(im, ((pi * 12 + di * 3 + f) * CW, j * CH))
    sh.save(os.path.join(FX, "armor43b.png"), optimize=True)
    # pelerin: önde omuzda ve yanlarda, arkada bütün sırt; yürürken eteği sallanır
    sh = Image.new("RGBA", (W * 12, H * len(CAPES)))
    for j, c in enumerate(CAPES):
        t, acc = tones(load("icon_" + c))
        for di, d in enumerate(DIRS):
            for f in range(3):
                im = Image.new("RGBA", (W, H))
                sw = (0, 1, -1)[f]
                if d == "up":
                    rows = {10: (5, 10), 11: (3, 12), 12: (3, 12), 13: (3, 12), 14: (3, 12), 15: (3, 12), 16: (3, 12), 17: (2, 13), 18: (2, 13), 19: (2, 13)}
                elif d == "down":
                    rows = {11: (3, 12), 12: (2, 3), 13: (2, 3), 14: (2, 3), 15: (2, 3), 16: (2, 3), 17: (2, 3), 18: (1, 2), 19: (1, 2)}
                else:
                    rows = {10: (8, 11), 11: (8, 12), 12: (9, 13), 13: (10, 13), 14: (10, 13), 15: (10, 14), 16: (10, 14), 17: (10, 14), 18: (10, 15), 19: (11, 15)}
                cells = set()
                for y, (a, b) in rows.items():
                    s_ = (abs(sw) if d in ("left", "right") else sw if d == "up" else 0) if y >= 18 else 0
                    for x in range(a + s_, b + s_ + 1):
                        cells.add((x, y))
                        if d == "down" and y > 11:
                            cells.add((15 - x, y))
                cells = {(x, y) for x, y in cells if 0 <= x < W}
                for x, y in cells:
                    e = (x - 1, y) not in cells or (x + 1, y) not in cells
                    b = (x, y + 1) not in cells
                    k = 0 if e else 1 if (x % 3 == 0 and y > 12) else 2 if y % 5 else 3
                    col = acc if (b and d != "down") or (y == 11 and d == "down" and x in (7, 8)) or (y == 18 and d == "up" and x % 2) else t[k]
                    im.putpixel((x, y), tuple(col) + (255,))
                if d == "down":
                    for x in (5, 6, 9, 10):
                        im.putpixel((x, 11), tuple(t[2]) + (255,))
                sh.paste(mirror(im) if d == "right" else im, ((di * 3 + f) * W, j * H))
    sh.save(os.path.join(FX, "cape43.png"), optimize=True)


def main():
    n = 0
    for k in HAIRS:
        hs = hair(k)
        for d in DIRS:
            save(hs[d], "pc_hair_%s_%s" % (k, d)); n += 1
            x = hair_extra(k, d)
            if x:
                save(x, "pc_x_hair_%s_%s" % (k, d)); n += 1
    for d in DIRS:
        save(face(d), "pc_facef_%s" % d)
        for f in range(3):
            save(body(d, f), "pc_bodyf_%s_%d" % (d, f))
            for k in SHIRTS:
                a, b = shirt(k, d, f)
                save(a, "pc_shirt_%s_%s_%d" % (k, d, f)); save(b, "pc_x_shirt_%s_%s_%d" % (k, d, f)); n += 2
            for k in PANTS:
                a, b = pants(k, d, f)
                save(a, "pc_pants_%s_%s_%d" % (k, d, f)); n += 1
                if b.getbbox():
                    save(b, "pc_x_pants_%s_%s_%d" % (k, d, f)); n += 1
    armor()
    print(n, "katman")


if __name__ == "__main__":
    main()
