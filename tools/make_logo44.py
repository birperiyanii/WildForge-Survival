"""1.0.0.4.4 ana menü oyun adı: dört özgün piksel yazı (kullanıcı 2026-12-30: "Oyun ismi daha güzel yazsın").
python tools/make_logo44.py ÇIKTI_KLASÖRÜ  ->  logo44_1..4.png (seçilen assets/branding/logo.png olur)."""
import math
import random
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter

W, H = 288, 124
T = (0, 0, 0, 0)

# ------------------------------------------------------------------ harfler (40 piksel boy)
UP = {
    "W": (48, [[(0, 0), (12, 0), (15, 23), (20, 8), (28, 8), (33, 23), (36, 0), (48, 0), (40, 40), (29, 40), (24, 25), (19, 40), (8, 40)]], []),
    "I": (12, [[(0, 0), (12, 0), (12, 40), (0, 40)]], []),
    "L": (28, [[(0, 0), (12, 0), (12, 30), (28, 30), (28, 40), (0, 40)]], []),
    "D": (33, [[(0, 0), (22, 0), (33, 10), (33, 30), (22, 40), (0, 40)]], [[(12, 10), (18, 10), (21, 13), (21, 27), (18, 30), (12, 30)]]),
    "E": (28, [[(0, 0), (28, 0), (28, 9), (11, 9), (11, 16), (24, 16), (24, 24), (11, 24), (11, 31), (28, 31), (28, 40), (0, 40)]], []),
    "R": (33, [[(0, 0), (24, 0), (32, 7), (32, 18), (26, 24), (33, 40), (21, 40), (15, 27), (12, 27), (12, 40), (0, 40)]],
          [[(11, 9), (19, 9), (21, 11), (21, 16), (19, 18), (11, 18)]]),
    "A": (36, [[(12, 0), (24, 0), (36, 40), (24, 40), (22, 33), (14, 33), (12, 40), (0, 40)]], [[(16, 9), (20, 9), (23, 25), (13, 25)]]),
}
SM = {"S": (".#####", "##....", "##....", ".####.", "....##", "....##", "#####."), "U": ("##..##",) * 6 + (".####.",),
      "R": ("#####.", "##..##", "##..##", "#####.", "##.##.", "##..##", "##..##"), "V": ("##..##",) * 5 + (".####.", "..##.."),
      "I": ("##",) * 7, "A": (".####.", "##..##", "##..##", "######", "##..##", "##..##", "##..##"), "L": ("##....",) * 6 + ("######",)}


def upper(text, gap=5, dy=lambda i: 0, serif=0):
    """Büyük harf maskesi, ortalı."""
    w = sum(UP[c][0] for c in text) + gap * (len(text) - 1)
    m = Image.new("L", (W, H), 0)
    x, boxes = (W - w) // 2, []
    for i, c in enumerate(text):
        g = Image.new("L", (W, H), 0)
        d = ImageDraw.Draw(g)
        y = 22 + dy(i)
        for p in UP[c][1]:
            d.polygon([(x + a - (1 if a == max(q[0] for q in p) else 0), y + b - (1 if b == 40 else 0)) for a, b in p], fill=255)
        for p in UP[c][2]:
            d.polygon([(x + a, y + b) for a, b in p], fill=0)
        m = ImageChops.lighter(m, g)
        boxes.append((c, x, y, UP[c][0]))
        x += UP[c][0] + gap
    return m, boxes


def rounded(gap=6, s=10):
    """Küçük harfli, yuvarlak uçlu el yazımı: Wildera."""
    m = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(m)

    def dot_(x, y):
        d.ellipse((x - s / 2 + .5, y - s / 2 + .5, x + s / 2 - .5, y + s / 2 - .5), fill=255)

    def line(pts):
        d.line(pts, fill=255, width=s)
        for x, y in pts:
            dot_(x, y)

    def ring(cx, cy, rx, ry, a=0, b=360):
        n = 90
        for i in range(n + 1):
            t = math.radians(a + (b - a) * i / float(n))
            dot_(cx + rx * math.cos(t), cy + ry * math.sin(t))
    top, mid, base = 22, 37, 62
    x, cy, ry = 25, 49.5, 12.5
    line([(x, top), (x + 11, base), (x + 25, top + 12), (x + 39, base), (x + 50, top)])
    x += 50 + s + gap
    line([(x, mid), (x, base)])
    dot = (x, top + 1)
    x += s + gap
    line([(x, top - 4), (x, base)])
    x += s + gap
    ring(x + 12, cy, 12, ry)
    line([(x + 24, top - 4), (x + 24, base)])
    x += 24 + s + gap
    ring(x + 12, cy, 12, ry)                                  # e: ince orta çizgi, altında sağa açılan yarık
    d.rectangle((x + 3, cy - 2, x + 28, cy + 1), fill=255)
    d.rectangle((x + 7, cy + 2, x + 30, cy + 6), fill=0)
    d.polygon([(x + 20, cy + 2), (x + 32, cy + 2), (x + 32, cy + 9), (x + 22, cy + 7)], fill=0)
    x += 24 + s + gap
    line([(x, mid), (x, base)])
    ring(x + 11, cy, 11, ry, 185, 300)
    x += 17 + s + gap - 2
    ring(x + 10, 54.5, 10, 7.5)                                 # iki katlı a: o ile karışmaz
    d.rectangle((x + 6, 52, x + 14, 56), fill=0)
    ring(x + 10, 47, 11, 10, 200, 360)
    line([(x + 21, 47), (x + 21, base)])
    m = m.point(lambda v: 255 if v > 127 else 0)
    b = m.getbbox()
    c = m.crop(b)
    o = Image.new("L", (W, H), 0)
    dx = (W - c.width) // 2
    o.paste(c, (dx, b[1]))
    return o, (dot[0] - b[0] + dx, dot[1])


def small(text, gap=2, k=1):
    w = sum(len(SM[c][0]) for c in text) + gap * (len(text) - 1)
    m = Image.new("L", (w, 7), 0)
    x = 0
    for c in text:
        for y, r in enumerate(SM[c]):
            for i, q in enumerate(r):
                if q == "#":
                    m.putpixel((x + i, y), 255)
        x += len(SM[c][0]) + gap
    return m.resize((w * k, 7 * k), 0)


# ------------------------------------------------------------------ yardımcılar
def grow(m, n):
    for _ in range(n):
        a = m
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            a = ImageChops.lighter(a, ImageChops.offset(m, dx, dy))
        m = a
    return m


def shift(m, dx, dy):
    o = Image.new("L", m.size, 0)
    o.paste(m, (dx, dy))
    return o


def edge(m, dx, dy):
    """Maskenin (dx, dy) yönüne bakan kenarı."""
    return ImageChops.subtract(m, shift(m, -dx, -dy))


def fill(im, m, c):
    im.paste(Image.new("RGBA", im.size, c if len(c) == 4 else c + (255,)), (0, 0), m)


def grad(stops):
    g = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(g)
    for y in range(H):
        for (y0, a), (y1, b) in zip(stops, stops[1:]):
            if y0 <= y <= y1 or y < stops[0][0] or y > stops[-1][0]:
                t = max(0, min(1, (y - y0) / float(y1 - y0)))
                if y > stops[-1][0]:
                    a = b = stops[-1][1]
                d.line((0, y, W, y), fill=tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3)) + (255,))
                break
    return g


def body(im, m, deep, dark, ol=(24, 20, 26)):
    """Dış hat, aşağı doğru kalınlık."""
    ex = m
    for i in range(1, deep + 1):
        ex = ImageChops.lighter(ex, shift(m, 0, i))
    fill(im, shift(grow(ex, 3), 0, 2), (0, 0, 0, 90))
    fill(im, grow(ex, 2), ol)
    fill(im, ex, dark)


def leaf(d, x, y, dx, dy, c=((60, 170, 70), (150, 226, 104))):
    """Küçük yaprak: (dx, dy) yönünde 7 piksel."""
    n = math.hypot(dx, dy)
    dx, dy = dx / n, dy / n
    p = lambda a, b: (x + dx * a - dy * b, y + dy * a + dx * b)
    d.polygon([p(0, 0), p(3, 3.4), p(8, 0), p(3, -3.4)], fill=(22, 62, 36))
    d.polygon([p(1, 0), p(3, 2.2), p(7, 0), p(3, -2.2)], fill=c[0])
    d.line([p(1, 0), p(6, 0)], fill=c[1])


def put_text(im, m, x, y, top, bot, ol):
    M = Image.new("L", im.size, 0)
    M.paste(m, (x, y))
    fill(im, grow(M, 1), ol)
    h = m.height
    for i in range(h):
        q = Image.new("L", im.size, 0)
        q.paste(m.crop((0, i, m.width, i + 1)), (x, y + i))
        fill(im, q, top if i < h / 2 else bot)


# ------------------------------------------------------------------ 1: yaprak ve sarmaşık
def yaprak():
    im = Image.new("RGBA", (W, H), T)
    rnd = random.Random(4)
    m, dot = rounded()
    body(im, m, 5, (24, 92, 58), (16, 36, 30))
    im.paste(grad([(20, (206, 246, 126)), (40, (110, 208, 92)), (68, (36, 146, 84))]), (0, 0), m)
    fill(im, edge(m, 0, -1), (244, 255, 190))
    fill(im, ImageChops.multiply(edge(m, 0, 2), m), (30, 120, 74))
    d = ImageDraw.Draw(im)
    px = im.load()
    for _ in range(150):
        x, y = rnd.randrange(W), rnd.randrange(24, 66)
        if m.getpixel((x, y)) and m.getpixel((min(W - 1, x + 2), y)) and m.getpixel((x, min(H - 1, y + 3))):
            px[x, y] = tuple(max(0, c - 26) for c in px[x, y][:3]) + (255,)
    # i noktası: kırmızı yemiş
    x, y = dot
    d.ellipse((x - 7, y - 7, x + 7, y + 7), fill=(16, 36, 30))
    d.ellipse((x - 5, y - 5, x + 5, y + 5), fill=(222, 66, 62))
    d.ellipse((x - 4, y - 4, x + 1, y), fill=(255, 150, 124))
    leaf(d, x, y - 5, 1, -.7)
    leaf(d, x, y - 5, -1, -.7)
    # sarmaşık
    pts = [(x, 74 + 3.2 * math.sin(x / 11.0)) for x in range(16, W - 16)]
    d.line(pts, fill=(16, 36, 30), width=5)
    d.line(pts, fill=(74, 128, 52), width=3)
    d.line([(a, b - 1) for a, b in pts], fill=(140, 190, 84), width=1)
    for i in range(6, len(pts) - 4, 15):
        a, b = pts[i]
        leaf(d, a, b, 1 if a > W / 2 else -1, -1.5 if (i // 15) % 2 else 1.4)
    for a, q in ((16, -1), (W - 17, 1)):                      # iki uçta çift yaprak
        leaf(d, a, 74, q, -.8)
        leaf(d, a, 74, q, .8)
    # şerit
    cx, y0, y1, hw = W // 2, 86, 106, 74
    for s in (-1, 1):
        a = cx + s * hw
        d.polygon([(a - s * 6, y0 + 5), (a + s * 20, y0 + 5), (a + s * 13, y0 + 15), (a + s * 20, y1 + 5), (a - s * 6, y1 + 5)], fill=(16, 36, 30))
        d.polygon([(a - s * 6, y0 + 7), (a + s * 17, y0 + 7), (a + s * 10, y0 + 15), (a + s * 17, y1 + 3), (a - s * 6, y1 + 3)], fill=(178, 112, 40))
    d.rectangle((cx - hw - 1, y0 - 2, cx + hw + 1, y1 + 1), fill=(16, 36, 30))
    d.rectangle((cx - hw + 1, y0, cx + hw - 1, y1 - 1), fill=(240, 186, 74))
    d.rectangle((cx - hw + 1, y0, cx + hw - 1, y0 + 1), fill=(255, 230, 140))
    d.rectangle((cx - hw + 1, y1 - 3, cx + hw - 1, y1 - 1), fill=(206, 142, 50))
    t = small("SURVIVAL", 3, 2).resize((124, 13), 0) if 0 else small("SURVIVAL", 2, 2)
    put_text(im, t, cx - t.width // 2, y0 + 3, (84, 44, 24), (64, 32, 20), (255, 222, 130))
    return im


# ------------------------------------------------------------------ 2: oyma ahşap
def ahsap():
    im = Image.new("RGBA", (W, H), T)
    rnd = random.Random(9)
    m, boxes = upper("WILDERA", 6, lambda i: (0, 3, 1, 4, 1, 3, 0)[i])
    body(im, m, 6, (84, 46, 28), (34, 18, 16))
    im.paste(grad([(20, (232, 172, 102)), (44, (206, 136, 74)), (70, (168, 102, 56))]), (0, 0), m)
    g = Image.new("RGBA", (W, H), T)
    d = ImageDraw.Draw(g)
    for c, x, y, w in boxes:                                   # damarlar ve budaklar
        for yy in range(y + 3, y + 40, 4):
            xx = x - 2
            while xx < x + w + 2:
                n = rnd.randrange(5, 15)
                d.line((xx, yy + rnd.choice((0, 0, 1)), xx + n, yy), fill=(146, 86, 46, 255) if rnd.random() < .7 else (242, 190, 122, 255))
                xx += n + rnd.randrange(2, 6)
    im.paste(g, (0, 0), ImageChops.multiply(m, g.split()[3]))
    fill(im, edge(m, 0, -1), (255, 216, 150))
    fill(im, shift(edge(m, 0, -1), 0, 1), (246, 196, 126)) if 0 else None
    fill(im, edge(m, -1, 0), (244, 190, 120))
    fill(im, edge(m, 0, 1), (120, 68, 38))
    fill(im, edge(m, 1, 0), (134, 78, 42))
    d = ImageDraw.Draw(im)
    for c, x, y, w in boxes:                                   # çiviler
        for a, b in {"W": ((5, 4), (42, 4)), "I": ((5, 5), (5, 34)), "L": ((5, 5), (22, 34)), "D": ((5, 5), (5, 34)), "E": ((5, 5), (5, 34)),
                     "R": ((5, 5), (5, 34)), "A": ((17, 4), (5, 35))}[c]:
            d.rectangle((x + a, y + b, x + a + 2, y + b + 2), fill=(60, 58, 70))
            d.point((x + a, y + b), fill=(190, 190, 206))
        px = im.load()                                          # üst kenarda çimen
        for xx in range(x, x + w):
            yy = next((q for q in range(y - 1, y + 14) if m.getpixel((min(W - 1, xx), q))), None)
            if yy is not None and yy < y + 3:
                n = rnd.choice((1, 2, 2, 3))
                for j in range(-n, 2):
                    px[xx, yy + j] = (120, 206, 74, 255) if j < 0 else (62, 148, 58, 255)
                px[xx, yy - n - 1] = (28, 62, 34, 255)
    # iple asılı tabela
    cx, y0, hw = W // 2, 86, 78
    for sx in (cx - 56, cx + 56):
        d.rectangle((sx - 2, 66, sx + 2, y0), fill=(34, 18, 16))
        for yy in range(68, y0, 3):
            d.rectangle((sx - 1, yy, sx + 1, yy + 1), fill=(224, 190, 124))
    pl = [(cx - hw, y0), (cx + hw, y0), (cx + hw + 11, y0 + 11), (cx + hw, y0 + 22), (cx - hw, y0 + 22), (cx - hw - 11, y0 + 11)]
    d.polygon([(a + (3 if a > cx else -3), b + (3 if b > y0 + 11 else -2 if b < y0 + 11 else 0)) for a, b in pl], fill=(34, 18, 16))
    d.polygon(pl, fill=(150, 90, 50))
    d.line([(cx - hw, y0), (cx + hw, y0)], fill=(214, 148, 88), width=2)
    for yy in (y0 + 6, y0 + 12, y0 + 18):
        xx = cx - hw
        while xx < cx + hw:
            n = rnd.randrange(8, 24)
            d.line((xx, yy, min(cx + hw, xx + n), yy), fill=(122, 70, 40))
            xx += n + rnd.randrange(3, 9)
    t = small("SURVIVAL", 2, 2)
    put_text(im, t, cx - t.width // 2, y0 + 4, (255, 238, 196), (246, 210, 146), (62, 32, 22))
    for sx in (cx - 74, cx + 72):
        d.rectangle((sx, y0 + 10, sx + 2, y0 + 12), fill=(60, 58, 70))
        d.point((sx, y0 + 10), fill=(190, 190, 206))
    return im


# ------------------------------------------------------------------ 3: taş ve altın
def tas():
    im = Image.new("RGBA", (W, H), T)
    rnd = random.Random(21)
    m, boxes = upper("WILDERA", 10)
    d0 = ImageDraw.Draw(m)
    for c, x, y, w in boxes:                                   # tırnaklar
        if c in "ILDER":
            d0.rectangle((x - 2, y, x + 3, y + 5), fill=255)
            d0.rectangle((x - 2, y + 34, x + 3, y + 39), fill=255)
        if c == "I":
            d0.rectangle((x + 9, y, x + 13, y + 5), fill=255)
            d0.rectangle((x + 9, y + 34, x + 13, y + 39), fill=255)
    big = grow(m, 2)
    body(im, big, 6, (112, 66, 20), (30, 22, 30))
    im.paste(grad([(18, (255, 238, 150)), (40, (244, 186, 62)), (66, (196, 124, 34))]), (0, 0), big)
    fill(im, edge(big, 0, -1), (255, 252, 214))
    fill(im, grow(m, 0), (58, 56, 76))
    inn = ImageChops.multiply(m, shift(m, 0, 1))
    im.paste(grad([(20, (214, 220, 234)), (42, (158, 164, 186)), (64, (108, 112, 138))]), (0, 0), inn)
    d = ImageDraw.Draw(im)
    g = Image.new("RGBA", (W, H), T)
    dg = ImageDraw.Draw(g)
    for j, yy in enumerate(range(22, 64, 8)):                  # taş örgüsü
        dg.line((0, yy, W, yy), fill=(94, 98, 124, 255))
        dg.line((0, yy + 1, W, yy + 1), fill=(226, 232, 244, 255))
        for xx in range((j % 2) * 9, W, 18):
            dg.line((xx, yy, xx, yy + 8), fill=(94, 98, 124, 255))
    for _ in range(170):
        dg.point((rnd.randrange(W), rnd.randrange(20, 66)), fill=(128, 132, 158, 255))
    im.paste(g, (0, 0), ImageChops.multiply(inn, g.split()[3]))
    fill(im, edge(inn, 0, -1), (244, 248, 255))
    fill(im, edge(inn, -1, 0), (222, 228, 242))
    fill(im, edge(inn, 1, 0), (92, 96, 122))
    for c, x, y, w in boxes:                                   # D'nin içinde zümrüt
        if c == "D":
            cx, cy = x + 17, y + 20
            d.polygon([(cx, cy - 9), (cx + 5, cy - 3), (cx + 5, cy + 3), (cx, cy + 9), (cx - 5, cy + 3), (cx - 5, cy - 3)], fill=(16, 60, 44))
            d.polygon([(cx, cy - 7), (cx + 3, cy - 2), (cx + 3, cy + 2), (cx, cy + 7), (cx - 3, cy + 2), (cx - 3, cy - 2)], fill=(44, 190, 116))
            d.polygon([(cx, cy - 7), (cx, cy), (cx - 3, cy + 1), (cx - 3, cy - 2)], fill=(170, 255, 200))
    cx, y0 = W // 2, 84
    t = small("SURVIVAL", 3, 2)
    put_text(im, shift_pad(t), cx - t.width // 2, y0 + 5, (255, 240, 160), (242, 178, 60), (58, 32, 22))
    for s in (-1, 1):                                          # iki yanda simetrik altın çizgi ve elmas
        a = cx + s * (t.width // 2 + 8)
        b = cx + s * 128
        d.rectangle((min(a, b) - 1, y0 + 9, max(a, b) + 1, y0 + 14), fill=(58, 32, 22))
        d.rectangle((min(a, b), y0 + 10, max(a, b), y0 + 11), fill=(255, 226, 120))
        d.rectangle((min(a, b), y0 + 12, max(a, b), y0 + 13), fill=(206, 138, 40))
        q = cx + s * (t.width // 2 + 24)
        d.polygon([(q, y0 + 3), (q + 9, y0 + 11), (q, y0 + 20), (q - 9, y0 + 11)], fill=(58, 32, 22))
        d.polygon([(q, y0 + 5), (q + 7, y0 + 11), (q, y0 + 18), (q - 7, y0 + 11)], fill=(44, 190, 116))
        d.polygon([(q, y0 + 5), (q, y0 + 11), (q - 7, y0 + 11)], fill=(170, 255, 200))
    return im


def shift_pad(t):
    return t


# ------------------------------------------------------------------ 4: harflerin içinde doğa
def manzara():
    im = Image.new("RGBA", (W, H), T)
    rnd = random.Random(12)
    m0, _b = upper("WILDERA", 6)
    # yay: kenardaki harfler uzun, ortadakiler biraz kısa
    m = Image.new("L", (W, H), 0)
    for x in range(W):
        t = abs(x - W / 2.0) / (W / 2.0)
        h = int(42 + 16 * t * t)
        col = m0.crop((x, 22, x + 1, 62)).resize((1, h), 0)
        m.paste(col, (x, 72 - h))
    body(im, grow(m, 2), 4, (22, 62, 92), (14, 26, 46))
    fill(im, grow(m, 2), (255, 250, 232))
    s = grad([(12, (66, 142, 214)), (34, (150, 212, 236)), (50, (255, 226, 160))])
    d = ImageDraw.Draw(s)
    d.ellipse((W // 2 - 13, 20, W // 2 + 13, 46), fill=(255, 244, 190))
    d.ellipse((W // 2 - 10, 23, W // 2 + 10, 43), fill=(255, 214, 92))
    for cx, cy in ((48, 24), (232, 22), (96, 33), (196, 34)):
        for dx, r in ((-8, 4), (0, 6), (8, 4)):
            d.ellipse((cx + dx - r, cy - r // 2 - 1, cx + dx + r, cy + r // 2 + 1), fill=(255, 255, 255))
    for cx, top, w in ((30, 28, 30), (78, 24, 34), (122, 36, 26), (166, 36, 26), (210, 24, 34), (258, 28, 30)):       # dağlar
        d.polygon([(cx - w, 62), (cx, top), (cx + w, 62)], fill=(96, 112, 156))
        d.polygon([(cx, top), (cx + w, 62), (cx + 4, 62)], fill=(70, 84, 128))
        d.polygon([(cx - 7, top + 10), (cx, top), (cx + 7, top + 10), (cx + 3, top + 8), (cx, top + 12), (cx - 3, top + 8)], fill=(244, 250, 255))
    d.rectangle((0, 58, W, 76), fill=(70, 160, 74))
    for x in range(-4, W + 6, 9):                                                                            # çamlar
        h = rnd.choice((13, 16, 19))
        y = 64
        for k in range(3):
            d.polygon([(x - 6 + k, y - k * h // 4), (x + 6 - k, y - k * h // 4), (x, y - h // 2 - k * h // 4)], fill=(26, 98, 62) if k < 2 else (52, 142, 80))
        d.rectangle((x - 1, y, x, y + 2), fill=(96, 58, 36))
    for x in range(0, W, 3):
        d.point((x, 66 + rnd.randrange(5)), fill=(150, 220, 96))
    d.rectangle((0, 69, W, 80), fill=(44, 132, 66))
    im.paste(s, (0, 0), m)
    fill(im, ImageChops.multiply(edge(m, 0, 1), m), (24, 84, 48))
    d = ImageDraw.Draw(im)
    cx, y0 = W // 2, 86
    t = small("SURVIVAL", 4, 2)
    put_text(im, t, cx - t.width // 2, y0 + 3, (255, 252, 236), (255, 206, 104), (14, 26, 46))
    for s_ in (-1, 1):                                                                                      # yanlarda birer çam
        for k, off in enumerate((16, 27)):
            x, h = cx + s_ * (t.width // 2 + off), (22, 16)[k]
            y = y0 + 18
            d.polygon([(x - 9 + k * 2, y + 2), (x + 9 - k * 2, y + 2), (x, y - h - 3)], fill=(14, 26, 46))
            for j in range(3):
                d.polygon([(x - 6 + j + k, y - j * h // 4), (x + 6 - j - k, y - j * h // 4), (x, y - h // 2 - j * h // 4)],
                          fill=((38, 124, 72), (58, 156, 86), (100, 196, 104))[j])
            d.rectangle((x - 1, y, x + 1, y + 3), fill=(96, 58, 36))
    return im


ALL = (yaprak, ahsap, tas, manzara)


def main(out):
    for i, f in enumerate(ALL):
        im = f()
        im.resize((W * 4, H * 4), 0).save("%s/logo44_%d.png" % (out, i + 1))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ".")
