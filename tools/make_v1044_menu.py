"""1.0.0.4.4 giriş ekranının hareketli panoramaları (kullanıcı 2026-12-31 01:17: "Hepsi olsun ve değiştirilebilsin ekstra 6 tane
daha istiyorum ve hepsi paranoma olacak animasyonluda olacak"). On özgün piksel sahne; her katman eksiz döner.
python tools/make_v1044_menu.py [ad ...]  ->  assets/menu/<ad>/"""
import math
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np                                                                              # noqa: E402
import menu44_lib as M                                                                          # noqa: E402
from menu44_lib import (Pic, Scene, W, H, XX, YY, XS, A3, wx, wx1, spr, noise, noise2, ramp, steps, ridge, mountain, forest, pine, blob, cloud,  # noqa: E402
                        grass, adam, art)

BIRD = {"o": (52, 46, 74), "w": (250, 252, 255), "g": (196, 206, 224)}


def birds(pal, s="o"):
    a = art(("s.....s", ".s...s.", "..sss..", "...s..."), {"s": pal[s]})
    b = art((".......", "..sss..", ".s.s.s.", "s.....s"), {"s": pal[s]})
    return [a, b]


def glints(sc, L, y0, y1, c, n=34, seed=1, x=None):
    sc.add("spark", L=L, n=n, seed=seed, box=[0 if x is None else x[0], y0, W if x is None else x[1], y1], c=c, s=[[5, 1], [3, 1], [8, 1]], life=2.6, al=.8)


def sway(name, k=1):
    """Bitkinin hafif sallanan iki karesi (üst yarısı bir piksel kayar)."""
    m = spr(name) if isinstance(name, str) else name
    n = M.Image.new("RGBA", m.size)
    h = m.height // 2
    n.paste(m.crop((0, 0, m.width, h)), (k, 0))
    n.paste(m.crop((0, h, m.width, m.height)), (0, h))
    return [m, n]


# ====================================================================== 1. gün doğumunda göl
def gol():
    s = Scene("gol", "Gün doğumunda göl")
    p = Pic()
    p.put(YY >= 0, ramp(YY / 128.0, [(74, 78, 150), (104, 92, 168), (148, 106, 176), (204, 122, 160), (244, 148, 128), (252, 184, 116), (255, 218, 142), (255, 238, 180)]))
    cx, cy = 150, 66
    p.glow(cx, cy, 130, (70, 44, 6))
    d = np.hypot(wx(cx), YY - cy)
    p.put(d < 19, (255, 236, 170))
    p.put(d < 15, (255, 250, 220))
    m = YY >= 136
    t = (YY - 136) / 80.0
    p.put(m, ramp(t, [(255, 214, 150), (232, 158, 142), (164, 116, 158), (96, 92, 154), (60, 72, 130)]))
    n = noise2(9, 30, 2)
    p.a[m & (n > .74)] = p.a[m & (n > .74)] * .7 + A3((255, 226, 178)) * .3
    for y in range(138, 200):
        w = 3 + (y - 138) * .34
        k = (np.abs(wx1(cx) - 3 * math.sin(y * 1.3)) < w * (.5 + .5 * ((y * 7) % 5) / 4)) & (y % 2 == 0)
        p.a[y, k] = p.a[y, k] * .35 + A3((255, 238, 180)) * .65
    s.layer(p)
    p = Pic()
    for i, (x, y, w) in enumerate(((52, 44, 84), (210, 30, 70), (400, 52, 104), (560, 26, 60), (700, 60, 90), (850, 36, 110), (980, 24, 60))):
        cloud(p, x, y, w, ((255, 214, 176), (244, 158, 148), (196, 116, 156)), 40 + i)
    s.layer(p, 1.6)
    p = Pic()
    mountain(p, 11, 130, 48, 74, ((178, 130, 168), (134, 104, 158), (112, 90, 148)), ((255, 226, 196), (206, 164, 190)), bottom=138)
    s.layer(p, 2.6)
    p = Pic()
    g = forest(p, 31, 133, 12, 60, 230, 14, 27, ((84, 112, 118), (56, 86, 104), (44, 70, 94), (50, 46, 70)), bottom=138)
    ref = p.a.copy(), p.m.copy()
    for y in range(138, 168):                                                   # sudaki yansıma
        q = 137 - int((y - 138) * 1.15)
        o = int(round(math.sin(y * 1.7) * (1 + (y - 138) * .06)))
        k = np.roll(ref[1][q], o) > 0
        p.a[y, k] = np.roll(ref[0][q], o, 0)[k] * .7 + A3((120, 96, 150)) * .3
        p.m[y, k] = .62 * (1 - (y - 138) / 34.0)
    L = s.layer(p, 4.5)
    glints(s, 0, 140, 196, [(255, 244, 206), (255, 220, 170)], 30)
    s.add(s.sprite("kus", birds(BIRD)), L=1, x=300, y=70, vx=-9, fps=4, z=2)
    s.add({"t": "sprite", "n": "kus", "c": 2, "w": 7, "h": 4}, L=1, x=316, y=64, vx=-9, fps=4, ph=.4, z=2)
    s.add({"t": "sprite", "n": "kus", "c": 2, "w": 7, "h": 4}, L=1, x=322, y=76, vx=-9, fps=4, ph=.7, z=2)
    p = Pic()
    h = np.minimum(H + 4, 190 - 26 * np.cos((XS - 40) * 2 * math.pi / 520.0) * (.8 + .4 * noise(4, 120)) + noise(8, 26) * 9).astype(int)
    grass(p, h, [(168, 200, 84), (104, 158, 70), (66, 122, 66), (42, 92, 62), (30, 68, 56)], 14)
    warm = (120, 70, 90)
    for n_, x, f in (("tree", 4, 0), ("tree", 40, 1), ("tree", 84, 0), ("tree", 1012, 1), ("boulder", 116, 0), ("bush_berries", 984, 0), ("fern", 66, 0), ("flower_red", 20, 0),
                     ("tree", 520, 0), ("tree", 566, 1), ("tree", 608, 0), ("tree", 488, 1), ("bush_berries", 636, 0), ("flower_yellow", 548, 0), ("flower_red", 588, 0), ("fern", 470, 0)):
        p.img(n_, x, min(H + 6, int(h[x % W]) + 8 + (x * 7) % 9), bool(f), tint=warm, amt=.10)
    L = s.layer(p, 13)
    s.add(s.sprite("geyik", [spr("deer_0"), spr("deer_1")]), L=L, x=148, y=int(h[148]) + 7, fps=.8)
    s.add("float", L=L, n=16, seed=3, box=[0, 150, W, 200], c=[(255, 240, 180)], s=[[1, 1]], life=6, v=[3, -3], wob=5, al=.8)
    return s


# ====================================================================== 2. gece kampı
def kamp():
    s = Scene("kamp", "Gece kampı")
    p = Pic()
    p.put(YY >= 0, ramp(YY / 150.0, [(12, 14, 40), (16, 22, 58), (22, 34, 78), (30, 52, 100), (42, 78, 122), (64, 108, 138)]))
    band = np.exp(-((YY - (70 - 30 * np.sin(XX * 2 * math.pi / W))) / 26.0) ** 2) * noise2(3, 24, 14)
    p.a += steps(band * 1.7, 5)[..., None] * A3((44, 36, 74))
    r = np.random.RandomState(4)
    for _ in range(620):
        x, y = r.randint(0, W), int(140 * r.rand() ** 1.2)
        c, k = [(255, 255, 255), (190, 214, 255), (255, 232, 190)][r.randint(3)], .35 + .65 * r.rand()
        p.px(x, y, c, k)
        if r.rand() < .07 and y > 1:
            for a, b in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                p.px(x + b, y + a, c, .5)
    mx, my = 408, 40
    p.glow(mx, my, 70, (40, 50, 70))
    d = np.hypot(wx(mx), YY - my)
    p.put(d < 17, (236, 240, 232))
    p.put((d < 17) & (np.hypot(wx(mx - 5), YY - my + 4) > 16.5), (198, 208, 222))
    for a, b, q in ((-4, -3, 3.4), (5, 4, 2.6), (3, -8, 2), (-7, 6, 2)):
        p.put(np.hypot(wx(mx + a), YY - my - b) < q, (206, 214, 220))
    s.layer(p)
    s.add("spark", L=0, n=26, seed=5, box=[0, 4, W, 90], c=[(255, 255, 255), (200, 220, 255)], s=[[1, 1], [2, 1], [1, 2]], life=3.4, al=1)
    s.add("meteor", L=0, box=[60, 10, 480, 60], c=(236, 244, 255), every=11, dur=.9, v=[-150, 60], len=16)
    p = Pic()
    mountain(p, 52, 146, 74, 78, ((52, 74, 116), (36, 54, 96), (30, 46, 86)), ((150, 176, 208), (92, 118, 164)), 1, bottom=168)
    s.layer(p, 2)
    p = Pic()
    forest(p, 61, 150, 12, 50, 210, 18, 34, ((34, 70, 86), (22, 50, 72), (16, 38, 60), (20, 26, 44)), bottom=188)
    s.layer(p, 4.5)
    p = Pic()
    forest(p, 71, 170, 10, 70, 74, 34, 60, ((26, 60, 66), (16, 42, 54), (12, 30, 44), (22, 22, 36)), bottom=200)
    s.layer(p, 7.5)
    p = Pic()
    g = (180 - noise(77, 60) * 8).astype(int)
    grass(p, g, [(70, 122, 78), (42, 88, 70), (28, 64, 60), (20, 46, 52), (14, 32, 42)], 15, 400)
    dark = (14, 24, 52)
    for n_, x, y, f in (("tree", 18, 196, 0), ("tree", 500, 194, 1), ("tree", 540, 208, 0), ("tree", 60, 210, 1), ("tree", 700, 198, 0), ("tree", 742, 210, 1), ("tree", 930, 196, 1),
                        ("boulder", 650, 210, 0), ("tree", 980, 211, 0), ("bush_berries", 820, 208, 0), ("fern", 180, 210, 0)):
        p.img(n_, x, y, bool(f), tint=dark, amt=.58)
    for tx, ty, c0, c1 in ((312, 204, (206, 128, 74), (150, 84, 62)),):
        for y in range(34):
            for x in range(-26, 27):
                if abs(x) <= y * .76 + .5:
                    c = c0 if x < 0 else c1
                    if abs(abs(x) - y * .76) < 1.3:
                        c = (92, 50, 50)
                    if x > -4 - y * .06 and abs(x - 2) < (y - 9) * .3:
                        c = (58, 32, 44) if x < 2 + (y - 9) * .2 else (110, 62, 54)
                    if (x + y) % 11 == 0 and x < -5:
                        c = (226, 156, 92)
                    p.px(tx + x, ty - 34 + y, c)
    fx, fy = 380, 206
    p.img("boulder", 424, 210, tint=dark, amt=.3)
    p.glow(fx, fy - 8, 100, (150, 74, 20), .9, .62)
    p.img("chest", 270, 211, tint=(120, 60, 40), amt=.12)
    adam(p, 354, 210, tint=(90, 44, 30), amt=.18)
    L = s.layer(p, 12)
    s.add("halo", L=L, x=fx, y=fy - 12, r=64, c=(255, 150, 60), al=.26, per=.9, sy=.7)
    s.add(s.sprite("ates", [spr("campfire_lit"), spr("campfire_lit2")]), L=L, x=fx, y=fy + 3, fps=5)
    s.add("float", L=L, n=16, seed=6, box=[fx - 6, fy - 24, fx + 6, fy - 16], c=[(255, 206, 96), (255, 150, 60)], s=[[1, 1]], life=2.2, v=[2, -26], wob=4, al=1)
    s.add("float", L=L, n=9, seed=7, box=[fx - 3, fy - 34, fx + 3, fy - 28], c=[(150, 156, 184)], s=[[3, 3], [4, 4], [5, 4]], life=5, v=[5, -15], wob=3, al=.22, grow=1.8)
    s.add("spark", L=L, n=34, seed=8, box=[440, 150, 1240, 210], c=[(214, 246, 130)], s=[[1, 1], [2, 1]], life=2.8, al=1, drift=8)
    s.add(s.sprite("tilki", [spr("fox_0"), spr("fox_1")]), L=L, x=600, y=208, fps=6, vx=-9, run=[560, 900], tint=[.62, .68, .9])
    s.add(s.sprite("baykus", [spr("owl_0"), spr("owl_1")]), L=L, x=702, y=160, fps=.5, tint=[.7, .75, .95])
    return s


# ====================================================================== 3. yüzey ve yer altı
def maden():
    s = Scene("maden", "Yüzey ve yer altı")
    p = Pic()
    p.put(YY >= 0, ramp(YY / 76.0, [(70, 150, 220), (104, 180, 234), (150, 208, 242), (200, 232, 246)]))
    s.layer(p)
    p = Pic()
    for i, (x, y, w) in enumerate(((70, 26, 80), (236, 18, 70), (430, 30, 100), (620, 22, 70), (800, 34, 96), (960, 16, 60))):
        cloud(p, x, y, w, ((255, 255, 255), (232, 242, 250), (184, 210, 232)), 60 + i)
    s.layer(p, 3)
    p = Pic()
    mountain(p, 83, 74, 42, 64, ((150, 184, 206), (116, 154, 188), (104, 142, 178)), ((250, 252, 255), (200, 220, 236)), bottom=84)
    s.layer(p, 4)
    p = Pic()
    forest(p, 91, 72, 8, 60, 200, 9, 18, ((84, 148, 96), (58, 118, 88), (46, 98, 80), (60, 60, 60)), bottom=84)
    s.layer(p, 7)
    p = Pic()
    g = (72 - noise(95, 80) * 7 + 3 * np.sin(XS * 2 * math.pi * 5 / W)).astype(int)
    n = noise2(17, 8, 6) * .6 + noise2(18, 3) * .4
    dep = YY - g[None, :]
    q = (n - .2) * 1.3
    p.put(dep >= 0, ramp(q, [(112, 72, 50), (132, 86, 58), (152, 102, 68)]))
    st1 = dep > 26 + noise(19, 22) * 9
    p.put(st1, ramp(q, [(78, 80, 104), (96, 98, 122), (116, 118, 140)]))
    p.put(dep > 78 + noise(20, 28) * 12, ramp(q, [(48, 46, 76), (62, 58, 92), (76, 70, 108)]))
    p.put(dep > 118 + noise(21, 24) * 9, ramp(q, [(58, 32, 46), (78, 42, 52), (98, 54, 56)]))
    seam = (np.abs(noise2(23, 11, 9) - .5) < .022) & st1
    p.a[seam] *= .66
    p.put((dep >= 0) & (dep < 5 + noise(24, 5) * 4), (86, 160, 64))
    p.put((dep >= 0) & (dep < 2), (142, 206, 84))
    al = np.zeros((H, W), bool)

    def cave(cx, cy, rx, ry, seed, c0, c1, floor=None, fs=1.0):
        a = np.arctan2(YY - cy, wx(cx))
        k = np.random.RandomState(seed).rand(19)
        u = (a + math.pi) / (2 * math.pi) * 18
        i = u.astype(int)
        f = u - i
        f = f * f * (3 - 2 * f)
        w = 1 + ((k[i % 18] * (1 - f) + k[(i + 1) % 18] * f) - .5) * .35
        d = np.sqrt((wx(cx) / float(rx)) ** 2 + ((YY - cy) / float(ry)) ** 2) / w
        m = d < 1
        p.put(m, ramp(d * .9 + (noise2(seed + 1, 9) - .5) * .4, [c1, c0, tuple(int(v * .62) for v in c0)]))
        p.a[m & (d > .93)] *= .5
        rim = (d >= 1) & (d < 1.06)
        p.a[rim] = np.minimum(255, p.a[rim] * 1.28)
        al[m] = True
        if floor:
            z = m & (YY > floor)
            p.put(z, ramp((n - .2) * 1.2, [(74, 74, 100), (92, 92, 120), (112, 112, 140)]) * fs)
            p.a[floor, m[floor]] = A3((142, 142, 168)) * fs
        return m
    grey, blue, red, vio, grn = ((34, 32, 54), (52, 50, 78)), ((30, 34, 56), (46, 56, 84)), ((46, 22, 40), (92, 40, 40)), ((26, 24, 52), (44, 40, 88)), ((22, 38, 44), (34, 66, 66))
    c1 = cave(86, 124, 76, 25, 31, *grey, 140)
    cave(436, 118, 72, 24, 33, *blue, 134)
    c3 = cave(420, 186, 92, 24, 35, *red)
    cave(70, 190, 72, 20, 37, *vio, 202, .8)
    cave(640, 128, 84, 26, 39, *grn, 144)
    cave(880, 120, 86, 24, 41, *grey, 136)
    c7 = cave(760, 190, 100, 22, 43, *red)
    cave(950, 190, 62, 18, 45, *vio, 200, .8)
    cave(240, 176, 50, 16, 47, *grn, 184)
    for sx, y1 in ((124, 146), (840, 136)):                                    # kuyu ve merdiven
        p.put((np.abs(wx(sx)) < 7) & (YY > 66) & (YY < y1 - 34), (40, 32, 44))
        for y in range(64, y1):
            p.px(sx - 4, y, (166, 112, 66))
            p.px(sx + 4, y, (166, 112, 66))
            if y % 5 == 0:
                p.box(sx - 4, sx + 5, y, y + 1, (196, 140, 82))
    lava = (c3 | c7) & (YY > 194)
    p.put(lava, ramp((YY - 194) / 16.0 + (n - .5) * .5, [(255, 232, 120), (255, 176, 60), (240, 108, 40), (196, 60, 40)]))
    for x in (420, 760):
        p.glow(x, 200, 88, (120, 46, 8), .7, .42)
    for x in range(14, 160):
        if c1[138, x]:
            p.px(x, 139, (190, 196, 214))
            if x % 6 < 3:
                p.px(x, 141, (134, 88, 58))
    r = np.random.RandomState(9)
    for i in range(240):
        x, y = r.randint(3, W - 4), r.randint(104, H - 3)
        if al[y - 2:y + 3, x - 3:x + 4].any() or not st1[y, x]:
            continue
        c = [(232, 186, 80), (226, 134, 84), (110, 214, 232), (206, 120, 232), (120, 226, 150)][r.randint(5)]
        for a, b in ((0, 0), (0, 1), (1, 0), (1, 2), (2, 1)):
            p.px(x + b - 1, y + a - 1, A3(c) * (1 if (a + b) % 2 == 0 else .7))
    p.glow(66, 126, 46, (96, 66, 20), .9, .7)
    p.glow(456, 122, 40, (30, 60, 96), .8, .7)
    p.glow(60, 192, 44, (54, 34, 96), .8, .5)
    p.glow(900, 122, 46, (96, 66, 20), .9, .7)
    p.glow(640, 134, 50, (20, 80, 60), .8, .6)
    for n_, x, y in (("ore_gold_ore_stone", 150, 145), ("crystal_cluster", 470, 137), ("ore_diamond_stone", 398, 137), ("chest", 440, 136), ("ore_amethyst_stone", 34, 205),
                     ("mushroom_purple", 66, 204), ("mushroom", 84, 204), ("ore_starstone_stone", 112, 205), ("chest", 690, 147), ("ore_emerald_stone", 594, 147), ("mushroom_purple", 660, 146),
                     ("mushroom", 622, 146), ("ore_iron_ore_stone", 826, 139), ("minecart", 920, 138), ("crystal_cluster", 950, 203), ("ore_ruby_stone", 922, 203), ("ore_gold_ore_stone", 240, 187)):
        try:
            p.img(n_, x, y)
        except KeyError:
            p.img("boulder", x, y)
    adam(p, 884, 138, True)
    for n_, x, f in (("tree", 26, 0), ("tree", 62, 1), ("tree", 494, 0), ("tree", 452, 1), ("bush_berries", 160, 0), ("boulder", 382, 0), ("flower_red", 96, 0), ("flower_yellow", 478, 0),
                     ("tree", 344, 0), ("tree", 184, 0), ("tree", 570, 1), ("tree", 612, 0), ("tree", 706, 1), ("bush_berries", 660, 0), ("tree", 900, 0), ("tree", 942, 1), ("tree", 1000, 0),
                     ("flower_red", 870, 0), ("boulder", 780, 0)):
        p.img(n_, x, int(g[x]) + 4, bool(f))
    L = s.layer(p, 11)
    s.add("halo", L=L, x=96, y=126, r=34, c=(255, 180, 80), al=.3, per=.7)
    s.add("halo", L=L, x=904, y=122, r=34, c=(255, 180, 80), al=.3, per=.8)
    t2 = "campfire_lit2"
    s.add(s.sprite("ates", [spr("campfire_lit"), spr(t2)]), L=L, x=104, y=142, fps=5)
    s.add(s.sprite("araba", [spr("minecart")]), L=L, x=30, y=142, vx=11, run=[26, 78], turn=0)
    s.add(s.sprite("yarasa", [spr("bat_0"), spr("bat_1")]), L=L, x=400, y=114, fps=8, vx=16, run=[384, 486], bob=[4, 1.3])
    s.add({"t": "sprite", "n": "yarasa", "c": 2, "w": spr("bat_0").width, "h": spr("bat_0").height}, L=L, x=700, y=124, fps=8, vx=14, run=[580, 700], bob=[4, 1.6])
    s.add(s.sprite("geyik", [spr("deer_0"), spr("deer_1")]), L=L, x=416, y=int(g[416]) + 4, fps=.7, flip=1)
    for x0, x1, sd in ((340, 500, 2), (680, 850, 3)):
        s.add("float", L=L, n=12, seed=sd, box=[x0, 192, x1, 196], c=[(255, 190, 80), (255, 120, 50)], s=[[1, 1], [2, 2]], life=2.4, v=[0, -9], wob=2, al=1)
    s.add("spark", L=L, n=16, seed=4, box=[380, 118, 490, 136], c=[(190, 240, 255)], s=[[1, 1], [2, 1]], life=1.8, al=1)
    s.add("spark", L=L, n=12, seed=5, box=[20, 186, 130, 204], c=[(230, 190, 255)], s=[[1, 1], [2, 1]], life=2.2, al=1)
    s.add("float", L=L, n=10, seed=6, box=[590, 128, 700, 146], c=[(160, 255, 200)], s=[[1, 1]], life=4, v=[1, -5], wob=4, al=.9)
    s.add(s.sprite("kus", birds(BIRD)), L=1, x=260, y=40, vx=-14, fps=4, z=2)
    return s


# ====================================================================== 4. deniz kıyısı ve uzaktaki tapınak
def kiyi():
    s = Scene("kiyi", "Deniz ve uzaktaki tapınak")
    p = Pic()
    p.put(YY >= 0, ramp(YY / 108.0, [(38, 122, 206), (62, 152, 224), (98, 184, 236), (146, 212, 242), (198, 234, 240), (244, 244, 214)]))
    p.glow(300, 104, 150, (40, 32, 10), .8)
    hz = 110
    d = (YY - hz) / float(H - hz)
    p.put(YY >= hz, ramp(d, [(26, 100, 168), (32, 128, 188), (48, 164, 202), (84, 200, 214), (150, 230, 226)]))
    s.layer(p)
    p = Pic()
    for i, (x, y, w) in enumerate(((60, 40, 110), (190, 24, 60), (330, 58, 70), (446, 34, 96), (560, 66, 70), (680, 30, 90), (820, 50, 110), (960, 26, 70))):
        cloud(p, x, y, w, ((255, 255, 255), (236, 246, 250), (180, 214, 236)), 80 + i)
    s.layer(p, 2)
    p = Pic()                                                                  # yavaş kayan dalga çizgileri
    n = noise2(41, 26, 3)
    k = (YY > hz + 1) & (np.abs(n - .5) < .016 + d * .02)
    p.put(k, (222, 250, 248), .55)
    s.layer(p, 3.4, pulse=[.55, 1, 5])
    p = Pic()

    def island(ix, rw, hh, seed):
        prof = np.clip(1 - (wx1(ix) / float(rw)) ** 2, 0, 1) ** .6
        top = (hz + 4 - prof * (hh + noise(seed, 9) * 9)).astype(int)
        isl = (YY >= top[None, :]) & (YY < hz + 5) & (prof[None, :] > 0)
        p.put(isl, ramp(noise2(seed + 1, 6, 9) * 1.2 - .1, [(116, 112, 140), (146, 142, 164), (180, 172, 182)]))
        p.put(isl & (YY < top[None, :] + 6 + noise(seed + 2, 4) * 6), (92, 160, 98))
        p.put(isl & (YY < top[None, :] + 2), (150, 206, 112))
        p.put((YY >= hz + 3) & (YY < hz + 6) & (prof[None, :] > 0), (232, 250, 246))
        return top
    ix = 398
    top = island(ix, 74, 30, 43)
    ty = int(top[ix]) + 3
    A, B, C, D = (238, 226, 196), (206, 188, 164), (162, 142, 138), (110, 92, 108)
    p.box(ix - 34, ix + 35, ty - 4, ty + 2, B)
    p.box(ix - 34, ix + 35, ty - 4, ty - 3, A)
    p.box(ix - 29, ix + 30, ty - 8, ty - 4, C)
    p.box(ix - 29, ix + 30, ty - 8, ty - 7, A)
    p.box(ix - 25, ix + 26, ty - 32, ty - 8, D)
    for x in range(ix - 25, ix + 26, 10):
        p.box(x - 1, x + 4, ty - 30, ty - 8, B)
        p.box(x - 1, x + 1, ty - 30, ty - 8, A)
        p.box(x - 2, x + 5, ty - 32, ty - 30, A)
    p.box(ix - 4, ix + 5, ty - 24, ty - 8, (54, 40, 66))
    p.box(ix - 30, ix + 31, ty - 37, ty - 32, B)
    p.box(ix - 30, ix + 31, ty - 37, ty - 36, A)
    for y in range(13):
        w = int(30 - y * 2.3)
        p.box(ix - w, ix + w + 1, ty - 38 - y, ty - 37 - y, C if y % 4 == 3 else B)
        p.px(ix - w, ty - 38 - y, A)
    p.box(ix - 3, ix + 4, ty - 45, ty - 41, (88, 214, 208))
    gr = ((120, 184, 104), (76, 146, 92), (52, 112, 84), (90, 70, 60))
    for x, h in ((330, 12), (344, 15), (352, 10), (446, 14), (458, 10), (438, 9)):
        pine(p, x, int(top[x]) + 3, h, gr)
    top = island(820, 52, 18, 63)
    for x, h in ((792, 12), (806, 16), (822, 20), (836, 15), (848, 11)):
        pine(p, x, int(top[x]) + 3, h, gr)
    top = island(960, 26, 9, 66)
    Li = s.layer(p, 3.4)
    s.add("spark", L=Li, n=8, seed=3, box=[ix - 4, ty - 46, ix + 5, ty - 40], c=[(190, 255, 250)], s=[[1, 1], [2, 1]], life=2, al=1)
    boat = M.Image.new("RGBA", (38, 34))
    q = Pic()
    sx, sy = 20, 31
    for y in range(24):
        w = int(y * .62)
        q.box(sx + 1, sx + 2 + w, sy - 30 + y, sy - 29 + y, (250, 244, 226) if y % 6 else (214, 90, 74))
        q.box(sx - 1 - int(y * .42), sx - 1, sy - 30 + y, sy - 29 + y, (232, 222, 204))
    q.box(sx - 1, sx + 1, sy - 32, sy, (112, 74, 54))
    for y in range(6):
        q.box(sx - 15 + y, sx + 17 - y, sy - 5 + y, sy - 4 + y, (150, 92, 58) if y else (206, 140, 86))
    q.box(sx - 13, sx + 15, sy + 1, sy + 2, (232, 250, 246))
    boat = q.image().crop((0, 0, 40, 34))
    s.add(s.sprite("yelken", [boat]), L=Li, x=130, y=134, vx=5, run=[110, 300], bob=[1, 3], turn=1)
    s.add({"t": "sprite", "n": "yelken", "c": 1, "w": 40, "h": 34}, L=Li, x=690, y=140, vx=-5, run=[560, 740], bob=[1, 3.4], turn=1)
    glints(s, 0, hz + 6, 186, [(255, 255, 255), (206, 246, 246)], 40, 2)
    s.add(s.sprite("marti", birds(BIRD, "w")), L=1, x=250, y=40, vx=9, fps=3, bob=[3, 4])
    for x, y, f in ((264, 48, .4), (240, 52, .7), (700, 60, .2)):
        s.add({"t": "sprite", "n": "marti", "c": 2, "w": 7, "h": 4}, L=1, x=x, y=y, vx=9, fps=3, ph=f, bob=[3, 4])
    b = 190 - 16 * np.cos(XS * 2 * math.pi * 2 / W) + noise(51, 40) * 12
    p = Pic()                                                                  # kıyıya vuran köpük: yavaşça iner çıkar
    p.put(YY >= b[None, :] - 7 + noise(53, 12)[None, :] * 4, (176, 236, 226))
    p.put((YY >= b[None, :] - 8 + noise(53, 12)[None, :] * 4) & (YY < b[None, :] - 6 + noise(53, 12)[None, :] * 4), (250, 255, 252))
    p.m[YY > b[None, :] + 10] = 0
    s.layer(p, 13, bob=[2.4, 5])
    p = Pic()
    p.put(YY >= b[None, :] + 1, (206, 170, 124))
    q2 = noise2(55, 8, 4) * .6 + noise2(56, 2) * .4
    p.put(YY >= b[None, :] + 5, ramp(q2 * 1.3 - .15, [(222, 186, 130), (238, 208, 150), (250, 228, 176)]))
    for n_, x, dy, f in (("palm", 28, 10, 0), ("palm", 98, 14, 1), ("boulder", 176, 18, 0), ("palm", 500, 8, 1), ("palm", 548, 16, 0), ("rock", 414, 16, 0), ("chest", 610, 18, 0), ("palm", 1010, 12, 1),
                         ("palm", 700, 14, 0), ("rock", 830, 14, 0), ("palm", 470, 18, 0)):
        p.img(n_, x, min(H + 4, int(b[x]) + dy), bool(f))
    r = np.random.RandomState(12)
    for _ in range(60):
        x, y = r.randint(0, W), r.randint(180, H - 1)
        if y > b[x] + 8:
            p.px(x, y, [(255, 250, 236), (240, 150, 130), (200, 150, 110)][r.randint(3)])
    s.layer(p, 13)
    return s


# ====================================================================== 5. karlı dağlar ve kuzey ışıkları
def kar():
    s = Scene("kar", "Karlı dağlar ve kuzey ışıkları")
    p = Pic()
    p.put(YY >= 0, ramp(YY / 150.0, [(10, 14, 44), (14, 24, 64), (20, 40, 86), (32, 66, 112), (58, 104, 142), (110, 156, 182)]))
    r = np.random.RandomState(14)
    for _ in range(460):
        p.px(r.randint(0, W), int(110 * r.rand() ** 1.3), [(255, 255, 255), (200, 224, 255)][r.randint(2)], .3 + .7 * r.rand())
    s.layer(p)
    s.add("spark", L=0, n=22, seed=15, box=[0, 2, W, 70], c=[(255, 255, 255)], s=[[1, 1], [2, 1], [1, 2]], life=3, al=1)
    for i, (sd, y0, am, c0, c1, v, per) in enumerate(((3, 66, 26, (70, 240, 170), (40, 150, 190), 5, 7), (8, 46, 22, (150, 120, 250), (80, 220, 190), -3.4, 9))):
        p = Pic()
        base = y0 + np.sin(XS * 2 * math.pi * (2 + i) / W) * am * .5 + (noise(sd, 90) - .5) * am
        ray = noise(sd + 1, 7) * .55 + noise(sd + 2, 26) * .45
        h = 26 + ray * 34
        t = (base[None, :] - YY) / h[None, :]
        v_ = np.where((t >= 0) & (t < 1), (1 - t) ** 1.25 * (.35 + .75 * ray[None, :]), 0) + np.where((t < 0) & (t > -.12), .5 * ray[None, :], 0)
        v_ = steps(v_, 8)
        mix = np.clip(t, 0, 1)[..., None]
        p.a[:] = A3(c0) * (1 - mix) + A3(c1) * mix
        p.m = v_ * .72
        s.layer(p, v, pulse=[.45, 1, per])
    p = Pic()
    mountain(p, 152, 150, 92, 104, ((108, 138, 180), (74, 100, 148), (60, 84, 132)), ((232, 244, 255), (150, 180, 218)), 1, bottom=172, line=.25)
    s.layer(p, 2.4)
    p = Pic()
    mountain(p, 163, 160, 52, 60, ((92, 122, 160), (62, 88, 132), (50, 74, 118)), ((220, 236, 252), (134, 166, 206)), 1, bottom=184, line=.3)
    s.layer(p, 4.2)
    p = Pic()
    sn = ((236, 246, 255), (176, 202, 232))
    g = forest(p, 171, 172, 12, 70, 120, 20, 38, ((46, 92, 104), (30, 66, 86), (22, 50, 72), (40, 34, 50)), sn, fill=False)
    p.put(YY >= g[None, :], ramp((YY - g[None, :]) / 40.0 + (noise2(172, 12, 5) - .5) * .5, [(214, 230, 248), (180, 204, 234), (142, 172, 212)]))
    s.layer(p, 7)
    p = Pic()
    g = (190 - noise(177, 90) * 14).astype(int)
    p.put(YY >= g[None, :], ramp((YY - g[None, :]) / 34.0 + (noise2(178, 16, 5) - .5) * .6, [(250, 253, 255), (222, 236, 252), (186, 208, 238), (150, 178, 218)]))
    for x, h in ((14, 60), (46, 48), (78, 66), (470, 56), (506, 70), (548, 50), (660, 62), (884, 54), (920, 68), (1008, 52)):
        pine(p, x, int(g[x]) + 8, h, ((52, 104, 104), (32, 74, 86), (22, 54, 70), (62, 44, 48)), sn)
    hx, hy = 262, int(g[262]) + 12                                              # kütük kulübe
    for y in range(26):
        p.box(hx - 27, hx + 28, hy - 26 + y, hy - 25 + y, ((150, 96, 62), (128, 80, 54), (108, 66, 48), (84, 50, 42))[y % 4])
    for y in range(20):
        w = 34 - int(y * 1.55)
        p.box(hx - w, hx + w + 1, hy - 27 - y, hy - 26 - y, (92, 58, 48))
        p.box(hx - w - 1, hx + w + 2, hy - 30 - y, hy - 27 - y, (246, 251, 255))
    p.box(hx - w, hx + w + 1, hy - 49, hy - 46, (246, 251, 255))
    p.box(hx + 14, hx + 21, hy - 54, hy - 38, (118, 110, 124))
    p.box(hx + 13, hx + 22, hy - 56, hy - 54, (246, 251, 255))
    p.box(hx - 6, hx + 5, hy - 18, hy, (72, 42, 38))
    p.box(hx - 5, hx + 4, hy - 17, hy, (112, 68, 48))
    for wx0 in (hx - 21, hx + 11):
        p.box(wx0 - 1, wx0 + 11, hy - 19, hy - 9, (70, 42, 40))
        p.box(wx0, wx0 + 10, hy - 18, hy - 10, (255, 214, 118))
        p.box(wx0 + 5, wx0 + 6, hy - 18, hy - 10, (150, 92, 58))
        p.glow(wx0 + 5, hy + 4, 26, (90, 50, -30), .8, .5)
    p.box(hx - 30, hx + 31, hy, hy + 2, (206, 224, 246))
    L = s.layer(p, 12)
    for wx0 in (hx - 16, hx + 16):
        s.add("halo", L=L, x=wx0, y=hy - 14, r=24, c=(255, 200, 100), al=.3, per=2.4)
    s.add("float", L=L, n=11, seed=16, box=[hx + 15, hy - 60, hx + 20, hy - 57], c=[(196, 208, 230)], s=[[3, 3], [4, 3], [5, 4]], life=6, v=[6, -11], wob=3, al=.42, grow=2)
    s.add(s.sprite("tilki", [spr("arctic_fox_0"), spr("arctic_fox_1")]), L=L, x=360, y=int(g[380]) + 12, fps=6, vx=10, run=[340, 450])
    s.add(s.sprite("kurt", [spr("wolf@white_0"), spr("wolf@white_1")]), L=L, x=760, y=int(g[760]) + 13, fps=5, vx=-9, run=[700, 860])
    s.add("fall", n=60, seed=17, c=[(255, 255, 255), (226, 238, 255)], s=[[1, 1], [2, 2], [1, 1], [2, 1]], v=[-9, 26], wob=4, al=.95)
    return s


# ====================================================================== 6. çöl ve vaha
def dune(p, h, cols, seed, seam=True):
    n = noise2(seed, 14, 4)
    sl = (np.roll(h, -3).astype(float) - np.roll(h, 3)) / 6.0
    d = (YY - h[None, :]) / 60.0
    v = .42 + sl[None, :] * 1.1 + d * .35 + (n - .5) * .22
    p.put(YY >= h[None, :], ramp(v, cols))
    rip = (YY > h[None, :] + 4) & (np.abs(((YY + h[None, :] * .6 + n * 8) % 9) - 4) < .5) & (noise2(seed + 3, 22, 7) > .52)
    p.a[rip] *= .93
    if seam:
        p.put((YY >= h[None, :]) & (YY < h[None, :] + 1), cols[0])


def col():
    s = Scene("col", "Çöl ve vaha")
    p = Pic()
    p.put(YY >= 0, ramp(YY / 140.0, [(58, 118, 190), (94, 154, 208), (150, 190, 206), (214, 208, 178), (250, 214, 146), (255, 196, 112)]))
    cx, cy = 390, 58
    p.glow(cx, cy, 120, (60, 44, 6))
    d = np.hypot(wx(cx), YY - cy)
    p.put(d < 16, (255, 240, 176))
    p.put(d < 13, (255, 252, 226))
    s.layer(p)
    p = Pic()
    for i, (x, y, w) in enumerate(((120, 34, 60), (300, 22, 44), (620, 40, 66), (860, 26, 50))):
        cloud(p, x, y, w, ((255, 250, 236), (250, 232, 204), (232, 204, 180)), 140 + i, .9)
    s.layer(p, 1.6)
    p = Pic()                                                                  # masa dağları
    base = 128
    h = np.full(W, 400.0)
    for x, w, t in ((60, 46, 44), (150, 26, 30), (470, 60, 50), (560, 22, 34), (760, 40, 40), (930, 54, 46)):
        u = np.abs(wx1(x)) / w
        h = np.minimum(h, np.where(u < 1.25, base - t * np.clip((1.25 - u) * 4.2, 0, 1), 400))
    h = (h + noise(141, 6) * 3).astype(int)
    m = (YY >= h[None, :]) & (YY < base + 10)
    n = noise2(142, 5, 20)
    st = ((YY - h[None, :]) // 5) % 3
    p.put(m, np.array([(206, 124, 92), (188, 106, 84), (220, 144, 104)], float)[st] * (.88 + .2 * (n[..., None] > .5)))
    p.put(m & (YY < h[None, :] + 2), (240, 176, 124))
    s.layer(p, 2.6)
    p = Pic()
    h = (134 - 13 * np.sin(XS * 2 * math.pi * 3 / W) - noise(145, 120) * 16).astype(int)
    dune(p, h, [(250, 206, 132), (240, 186, 112), (226, 162, 98), (204, 136, 90)], 146)
    s.layer(p, 4.4)
    p = Pic()
    h2 = (156 - 15 * np.sin(XS * 2 * math.pi * 2 / W + 1) - noise(147, 150) * 14).astype(int)
    dune(p, h2, [(255, 220, 146), (248, 200, 122), (236, 176, 104), (212, 146, 94)], 148)
    L2 = s.layer(p, 7)
    cam = [spr("camel_0"), spr("camel_1")]
    c = s.sprite("deve", cam)
    for i in range(4):
        s.add(c, L=L2, x=250 - i * 30, y=0, fps=3, vx=5, ph=i * .3, ground=[int(v) + 5 for v in h2[::8]], z=L2)
    p = Pic()
    h3 = (190 - 12 * np.cos(XS * 2 * math.pi * 2 / W) - noise(149, 110) * 10).astype(int)
    dune(p, h3, [(255, 230, 160), (252, 212, 136), (242, 190, 116), (222, 160, 102)], 150)
    ox, oy = 270, 200                                                          # vaha
    e = (wx(ox) / 74.0) ** 2 + ((YY - oy) / 11.0) ** 2 + (noise(151, 12)[None, :] - .5) * .25
    p.put(e < 1.5, (120, 172, 84))
    p.put(e < 1.22, (84, 142, 76))
    p.put(e < 1.0, (60, 150, 186))
    p.put(e < .8, ramp((YY - oy + 10) / 20.0, [(150, 226, 226), (92, 196, 214), (60, 158, 198)]))
    for n_, x, y, f in (("palm", 206, 196, 0), ("palm", 226, 206, 1), ("palm", 326, 196, 1), ("palm", 348, 208, 0), ("fern", 300, 213, 0), ("bush_berries", 246, 214, 0), ("cactus", 60, 0, 0),
                        ("cactus", 470, 0, 0), ("boulder", 100, 0, 0), ("cactus", 640, 0, 0), ("boulder", 700, 0, 0), ("cactus", 812, 0, 0), ("palm", 900, 0, 0), ("rock", 520, 0, 0), ("cactus", 985, 0, 0)):
        p.img(n_, x, y or int(h3[x]) + 10, bool(f))
    L = s.layer(p, 13)
    glints(s, L, 194, 208, [(236, 255, 252)], 12, 5, (214, 326))
    s.add("fall", n=26, seed=18, c=[(255, 236, 190), (250, 214, 160)], s=[[2, 1], [1, 1], [3, 1]], v=[-34, 5], wob=3, al=.7, y=[96, 216])
    s.add(s.sprite("akbaba", birds({"o": (92, 62, 60)})), L=1, x=430, y=60, vx=7, fps=1.6, bob=[4, 6])
    s.add({"t": "sprite", "n": "akbaba", "c": 2, "w": 7, "h": 4}, L=1, x=456, y=50, vx=7, fps=1.6, ph=.5, bob=[4, 7])
    return s


# ====================================================================== 7. yanardağ
def volkan():
    s = Scene("volkan", "Yanardağ")
    p = Pic()
    p.put(YY >= 0, ramp(YY / 150.0, [(26, 16, 40), (46, 22, 50), (84, 30, 54), (134, 44, 50), (194, 74, 48), (242, 128, 60)]))
    s.layer(p)
    p = Pic()
    for i, (x, y, w) in enumerate(((60, 40, 130), (220, 26, 100), (380, 52, 150), (560, 30, 120), (720, 48, 140), (900, 30, 130))):
        cloud(p, x, y, w, ((112, 52, 66), (72, 34, 56), (48, 24, 46)), 160 + i)
    s.layer(p, 3)
    p = Pic()
    mountain(p, 181, 152, 58, 74, ((84, 40, 60), (58, 30, 54), (46, 24, 48)), None, 1, bottom=196)
    s.layer(p, 3.4)

    vx = (300, 830)
    size = ((150, 92, 17), (104, 62, 12))

    def cone(i):
        rw, hh, cr = size[i]
        u = np.abs(wx1(vx[i]))
        prof = np.where(u < cr, hh - 5 + 3 * (u / cr) ** 2, hh * np.clip(1 - (u - cr) / (rw - cr), 0, 1) ** 1.5)
        return (172 - prof - (noise(190 + i, 7) - .5) * 5 * (u > cr)).astype(int)
    p = Pic()
    hs = [cone(0), cone(1)]
    lay = np.minimum(hs[0], hs[1])
    n = noise2(191, 6, 12)
    m = (YY >= lay[None, :]) & (YY < 190) & (lay[None, :] < 171)
    side = np.where(np.abs(wx(vx[0])) < 160, wx(vx[0]) / 150.0, wx(vx[1]) / 104.0)
    p.put(m, ramp(.5 + side * .55 + (n - .5) * .7, [(118, 66, 72), (90, 48, 62), (68, 36, 54), (48, 26, 46)]))
    str_ = []
    for i, x0 in enumerate(vx):                                                # lav yolları
        rw, hh, cr = size[i]
        r = np.random.RandomState(200 + i)
        for j in range(4 if i == 0 else 3):
            x, y = x0 + (j - 1.4) * cr * .8, 172 - hh + 4
            dr = (j - 1.4) * .55
            path = []
            while y < 188:
                x += dr + (r.rand() - .5) * 2.0
                path.append((int(x), int(y), 1 + (y - 172 + hh) / 34.0 * .9 + r.rand() * .8))
                y += 1
            str_.append(path)
    for path in str_:
        for x, y, w in path:
            p.box(x - w - 1, x + w + 2, y, y + 1, (150, 44, 36))
    for i, x0 in enumerate(vx):
        p.glow(x0, 172 - size[i][1], 60, (150, 60, 10), .8, .8)
    Lv = s.layer(p, 5)
    hot = [(255, 246, 170), (255, 206, 84), (255, 150, 48), (232, 88, 38)]
    fr = []
    for f in range(4):                                                         # akan lav: 4 kare
        q = Pic()
        for path in str_:
            for x, y, w in path:
                c = hot[int(((y - f * 3) % 12) // 3)]
                q.box(x - w, x + w + 1, y, y + 1, c)
        for i, x0 in enumerate(vx):
            cr = size[i][2]
            q.box(x0 - cr + 2, x0 + cr - 1, 172 - size[i][1] + 3, 172 - size[i][1] + 6, hot[(f + i) % 2 + 1])
        fr.append(q)
    for f, q in enumerate(fr):
        s.layer(q, 5, frame=[f, 4, 5])
    for i, x0 in enumerate(vx):
        y0 = 172 - size[i][1]
        s.add("halo", L=Lv, x=x0, y=y0, r=66 - i * 18, c=(255, 130, 50), al=.36, per=3 + i)
        s.add("float", L=Lv, n=20 - i * 6, seed=20 + i, box=[x0 - 9, y0 - 4, x0 + 9, y0 + 2], c=[(94, 50, 66), (72, 38, 58), (124, 62, 66)], s=[[8, 7], [11, 9], [14, 11]], life=8, v=[5, -13], wob=5,
              al=.62, grow=2.4, z=Lv - 1)
        s.add("arc", L=Lv, n=16 - i * 5, seed=24 + i, x=x0, y=y0, c=[(255, 220, 110), (255, 140, 50)], s=[[2, 2], [1, 1], [1, 1]], life=2.6, v=[17, 46], g=34)
    p = Pic()                                                                  # lav gölü
    p.put(YY >= 178, ramp((YY - 178) / 30.0 + (noise2(195, 22, 3) - .5) * .7, [(255, 236, 140), (255, 190, 76), (250, 130, 50), (214, 76, 42)]))
    crust = (YY >= 180) & (noise2(196, 30, 4) > .6)
    p.put(crust, (112, 38, 44))
    p.put(crust & ~np.roll(crust, 1, 0), (170, 62, 48))
    s.layer(p, 7.5, pulse=[.86, 1, 3])
    glints(s, 8, 182, 206, [(255, 250, 200)], 26, 6)
    p = Pic()
    h = (198 - 16 * np.cos(XS * 2 * math.pi * 2 / W) - noise(197, 24) * 12).astype(int)
    n = noise2(198, 7, 6)
    d = (YY - h[None, :]) / 40.0
    p.put(YY >= h[None, :], ramp(.25 + d * .7 + (n - .5) * .8, [(104, 78, 96), (74, 52, 74), (52, 36, 58), (36, 24, 44)]))
    p.put((YY >= h[None, :]) & (YY < h[None, :] + 1), (190, 96, 72))
    r = np.random.RandomState(30)
    for x in list(range(0, 90, 11)) + list(range(480, 580, 12)) + [150, 420, 700, 730, 960, 1000]:      # bazalt sütunları
        hh, w = int(10 + r.rand() * 30), 4 + r.randint(3)
        by = int(h[x]) + 14
        for q in range(-w, w + 1):
            p.box(x + q, x + q + 1, by - hh - (2 if abs(q) < w - 1 else 0), by, (128, 92, 108) if q < -w * .3 else (88, 62, 84) if q < w * .4 else (58, 40, 62))
        p.box(x - w + 1, x + w, by - hh - 2, by - hh - 1, (206, 116, 84))
    dead = ("dead_tree", "tree_dead", "burnt_tree", "ash_tree")
    for x in (230, 620, 880):
        for n_ in dead:
            try:
                p.img(n_, x, int(h[x]) + 10, tint=(40, 20, 34), amt=.35)
                break
            except KeyError:
                pass
    s.layer(p, 13)
    s.add("fall", n=38, seed=19, c=[(255, 196, 90), (255, 130, 50), (255, 236, 160)], s=[[1, 1], [2, 1], [1, 1]], v=[-6, -17], wob=7, al=.95)
    return s


# ====================================================================== 8. deniz altı
def denizalti_img():
    """İki kişilik denizaltı: bakır gövde, iki cam lomboz, pervane."""
    out = []
    for f in range(2):
        q = Pic()
        cx, cy = 34, 24
        d = ((XX - cx) / 24.0) ** 2 + ((YY - cy) / 11.5) ** 2
        n = np.clip((YY - cy + 11) / 23.0 + (XX - cx) * .003, 0, 1)
        q.put(d < 1, ramp(n, [(255, 190, 120), (232, 142, 82), (196, 106, 68), (146, 72, 60), (100, 50, 54)]))
        q.put((d < 1) & (d > .87), (92, 44, 50))
        q.box(26, 43, 8, 14, (196, 106, 68))                                   # kule
        q.box(26, 43, 8, 9, (255, 190, 120))
        q.box(25, 26, 8, 14, (92, 44, 50))
        q.box(43, 44, 8, 14, (92, 44, 50))
        q.box(25, 44, 7, 8, (92, 44, 50))
        q.box(36, 38, 2, 7, (150, 156, 176))                                   # periskop
        q.box(36, 42, 1, 3, (188, 196, 214))
        q.box(41, 42, 1, 3, (110, 230, 240))
        for px in (30, 46):
            e = np.hypot(XX - px, YY - cy + 1)
            q.put(e < 6.4, (92, 44, 50))
            q.put(e < 5.4, (246, 206, 118))
            q.put(e < 4.2, ramp((YY - cy + 5) / 9.0, [(212, 252, 255), (130, 224, 240), (74, 168, 206)]))
            q.box(px - 2, px, cy - 4, cy - 3, (255, 255, 255))
        q.box(14, 54, cy + 7, cy + 8, (246, 206, 118))
        for k in range(5):                                                     # kuyruk ve pervane
            q.box(8 + k, 12 + k, cy - 6 + k, cy - 5 + k, (196, 106, 68))
            q.box(8 + k, 12 + k, cy + 5 - k, cy + 6 - k, (146, 72, 60))
        q.box(6, 11, cy - 1, cy + 1, (150, 156, 176))
        if f:
            q.box(5, 7, cy - 6, cy + 6, (206, 214, 230))
        else:
            q.box(5, 7, cy - 3, cy + 3, (168, 178, 200))
        q.box(56, 60, cy - 1, cy + 3, (255, 240, 170))                         # far
        q.box(55, 56, cy - 2, cy + 4, (92, 44, 50))
        out.append(q.image().crop((3, 0, 62, 37)))
    return out


def balik(c0, c1, c2, k=0):
    if k == 0:
        a = art(("...ooooo...", "o.oaaaaao..", "oooabaabaao", "obbbbbbbbko", "oooccccccco", "o.occccco..", "...ooooo..."), {"o": tuple(int(v * .42) for v in c0), "a": c0, "b": c1, "c": c2, "k": (24, 24, 40)})
        b = art(("...ooooo...", "..oaaaaao..", "o.oabaabaao", "oobbbbbbbko", "o.occccccco", "..occccco..", "...ooooo..."), {"o": tuple(int(v * .42) for v in c0), "a": c0, "b": c1, "c": c2, "k": (24, 24, 40)})
    else:
        a = art(("a.aaa.", ".abbka", "a.ccc."), {"a": c0, "b": c1, "c": c2, "k": (24, 24, 40)})
        b = art(("..aaa.", "aabbka", "..ccc."), {"a": c0, "b": c1, "c": c2, "k": (24, 24, 40)})
    return [a, b]


def coral_shape(p, x, by, h, c, seed, kind):
    r = np.random.RandomState(seed)
    lo, hi = tuple(int(v * .62) for v in c), tuple(min(255, int(v * 1.2 + 16)) for v in c)
    if kind == 0:                                                              # dallı
        def br(x, y, a, l, w):
            for i in range(int(l)):
                x += math.cos(a)
                y -= math.sin(a)
                p.box(x - w, x + w + 1, y, y + 1, c)
                p.px(x - w, y, hi)
                p.px(x + w, y, lo)
            if l > 5:
                for q in (-1, 1):
                    br(x, y, a + q * (.35 + r.rand() * .35), l * (.6 + r.rand() * .2), max(1, w - 1))
            else:
                p.box(x - 1, x + 2, y - 1, y + 1, hi)
        br(x, by, math.pi / 2, h * .42, 2)
    elif kind == 1:                                                            # beyin mercanı
        d = np.sqrt((wx(x) / (h * .8)) ** 2 + ((YY - by) / float(h * .6)) ** 2)
        m = (d < 1) & (YY <= by)
        p.put(m, ramp(d * .55 + (YY - by + h * .6) / (h * .6) * .4 + (noise2(seed, 4, 3) > .5) * .22, [hi, c, lo]))
    elif kind == 2:                                                            # boru süngerler
        for i in range(5):
            xx, hh = x + (i - 2) * 6 + r.randint(-1, 2), h * (.55 + .5 * r.rand())
            p.box(xx - 2, xx + 3, by - hh, by, c)
            p.box(xx - 2, xx - 1, by - hh, by, hi)
            p.box(xx + 2, xx + 3, by - hh, by, lo)
            p.box(xx - 1, xx + 2, by - hh, by - hh + 2, tuple(int(v * .35) for v in c))
    else:                                                                      # yelpaze
        for y in range(int(h)):
            w = math.sin(min(1, y / (h * .75)) * math.pi * .62) * h * .62
            for dx in range(-int(w), int(w) + 1):
                if (dx * 3 + y * 2) % 7 < 4 or abs(dx) > w - 1 or abs(dx) < 1:
                    p.px(x + dx, by - y, hi if dx < 0 and y > h * .5 else c if abs(dx) < w - 1 else lo)


def deniz():
    s = Scene("deniz", "Deniz altı")
    p = Pic()
    p.put(YY >= 0, ramp(YY / 200.0, [(120, 226, 232), (76, 196, 220), (44, 158, 204), (28, 120, 182), (22, 88, 152), (18, 60, 118)]))
    s.layer(p)
    p = Pic()                                                                  # ışık huzmeleri
    for x, w, a in ((40, 26, .3), (150, 40, .24), (290, 22, .3), (400, 46, .22), (560, 26, .28), (690, 44, .22), (840, 24, .3), (960, 40, .24)):
        sx = wx(x - 50) + (YY * .55)
        k = (np.abs(sx) < w * (.4 + YY / 260.0))
        v = k * steps(1 - YY / 190.0, 7) * a
        p.a[v > p.m] = (214, 255, 250)
        p.m = np.maximum(p.m, v)
    s.layer(p, 1.2, pulse=[.45, 1, 6])
    p = Pic()
    h = ridge(301, 164, 60, 90)
    p.put(YY >= h[None, :], ramp((YY - h[None, :]) / 90.0 + (noise2(302, 12) - .5) * .3, [(44, 132, 184), (34, 110, 168), (26, 88, 148)]))
    s.layer(p, 2.6)
    p = Pic()
    h = ridge(305, 178, 44, 60)
    n = noise2(306, 9)
    p.put(YY >= h[None, :], ramp((YY - h[None, :]) / 60.0 + (n - .5) * .6, [(52, 116, 158), (36, 88, 138), (28, 68, 118)]))
    r = np.random.RandomState(31)
    for i in range(30):
        x = r.randint(0, W)
        c = [(130, 96, 170), (70, 142, 160), (160, 90, 130), (60, 120, 150)][r.randint(4)]
        coral_shape(p, x, int(h[x]) + 4, 12 + r.randint(10), c, 40 + i, r.randint(4))
    L1 = s.layer(p, 5)
    fl = s.sprite("sari", balik((255, 214, 84), (255, 240, 170), (236, 150, 50)))
    fm = s.sprite("mercan", balik((250, 120, 84), (255, 232, 214), (214, 74, 74)))
    mv = s.sprite("mavi", balik((120, 200, 255), (220, 245, 255), (70, 130, 220), 1))
    sub = s.sprite("denizalti", denizalti_img())
    r = np.random.RandomState(33)
    for k in range(12):
        s.add(mv, L=1, x=int(120 + r.rand() * 70), y=int(70 + r.rand() * 34), vx=9, fps=5, ph=float(r.rand()), bob=[2, 2.5 + float(r.rand())])
    for k in range(9):
        s.add(mv, L=1, x=int(700 + r.rand() * 60), y=int(100 + r.rand() * 28), vx=-8, fps=5, flip=1, ph=float(r.rand()), bob=[2, 2.5 + float(r.rand())])
    s.add("cone", L=L1, x=0, y=0, follow="denizalti", c=(255, 246, 190), al=.26, len=74)
    s.add(sub, L=L1, x=250, y=122, vx=7, fps=7, bob=[3, 6], id="denizalti")
    s.add("float", L=L1, n=12, seed=34, box=[222, 96, 228, 108], c=[(224, 252, 255)], s=[[2, 2], [1, 1], [3, 3]], life=3.6, v=[-3, -17], wob=3, al=.8, vx=7, ring=1)
    p = Pic()
    h = (190 - 10 * np.sin(XS * 2 * math.pi * 3 / W) - noise(311, 60) * 10).astype(int)
    q = noise2(312, 9, 4) * .6 + noise2(313, 2) * .4
    p.put(YY >= h[None, :], ramp(q * .8 + (YY - h[None, :]) / 60.0, [(250, 232, 178), (232, 206, 150), (200, 170, 130), (150, 130, 122)]))
    p.put((YY >= h[None, :]) & (YY < h[None, :] + 1), (255, 244, 206))
    cs = [(248, 104, 112), (255, 160, 74), (232, 112, 214), (150, 110, 240), (88, 214, 180), (255, 214, 96)]
    r = np.random.RandomState(35)
    for i, x in enumerate((20, 52, 80, 118, 330, 366, 398, 430, 512, 540, 640, 676, 704, 742, 900, 934, 966, 1004)):
        coral_shape(p, x, int(h[x]) + 8 + r.randint(6), 18 + r.randint(16), cs[(i * 5 + 1) % 6], 60 + i, (i * 3) % 4)
    for x in (160, 470, 800):
        p.img("boulder", x, int(h[x]) + 10, tint=(40, 90, 130), amt=.3)
    p.img("chest", 238, int(h[238]) + 9, tint=(40, 80, 120), amt=.18)
    for x in (210, 600, 830, 290):                                             # deniz yıldızı
        yy = int(h[x]) + 12
        for a in range(5):
            for t in range(4):
                p.px(x + math.cos(a * 1.257 - 1.57) * t, yy + math.sin(a * 1.257 - 1.57) * t, (255, 150, 90) if t < 3 else (255, 196, 140))
    L = s.layer(p, 11)

    def kelp(hh, seed):
        fr = []
        for f in range(4):
            q = Pic()
            for k in range(3):
                for y in range(int(hh * (1 - k * .2))):
                    x = 14 + (k - 1) * 6 + math.sin(y * .11 + f * math.pi / 2 + k) * (y / float(hh)) * 5
                    q.box(x - 1, x + 1, H - y - 1, H - y, (66, 158, 96) if y % 7 < 5 else (44, 122, 84))
                    if y % 6 == 3 and y > 6:
                        sd = 1 if (y // 6 + k) % 2 else -1
                        for z in range(5):
                            q.px(x + sd * (z + 1), H - y - 1 - z // 2, (116, 200, 108) if z < 3 else (86, 178, 100))
            fr.append(q.image().crop((0, H - hh, 28, H)))
        return fr
    k1, k2 = s.sprite("yosun", kelp(62, 1)), s.sprite("yosunk", kelp(40, 2))
    for i, (x, k) in enumerate(((140, k1), (184, k2), (456, k1), (488, k2), (580, k2), (616, k1), (780, k2), (862, k1), (1024, k2))):
        s.add(k, L=L, x=x, y=int(h[x]) + 12, fps=2.4, ph=i * .4)
    for f, x, y, vx in ((fl, 60, 150, 8), (fl, 78, 160, 8), (fl, 44, 164, 8), (fm, 420, 156, -7), (fm, 440, 166, -7), (fl, 640, 148, 9), (fm, 900, 152, -8), (fm, 924, 144, -8), (fl, 660, 160, 9)):
        s.add(f, L=L, x=x, y=y, vx=vx, fps=5, flip=int(vx < 0), bob=[2, 3 + x % 3], ph=(x % 10) / 10.0)
    s.add("float", L=L, n=30, seed=36, box=[0, 150, W, 214], c=[(224, 252, 255), (190, 240, 250)], s=[[2, 2], [1, 1], [3, 3]], life=7, v=[0, -24], wob=4, al=.75, ring=1)
    return s


# ====================================================================== 9. sonbahar köyü
def house(p, x, by, w, h, wall, roof, seed, chim=True):
    """Ahşap iskeletli köy evi; kapı, ışıklı pencereler, kiremit çatı."""
    r = np.random.RandomState(seed)
    lo = tuple(int(v * .8) for v in wall)
    for y in range(h):
        p.box(x - w, x + w + 1, by - y - 1, by - y, wall)
    p.box(x + int(w * .5), x + w + 1, by - h, by, lo)
    bm = (112, 70, 52)
    for q in (-w, -w // 3, w // 3, w - 1):
        p.box(x + q, x + q + 2, by - h, by, bm)
    p.box(x - w, x + w + 1, by - h // 2 - 1, by - h // 2 + 1, bm)
    p.box(x - w - 1, x + w + 2, by - 4, by, (134, 128, 140))
    p.box(x - w - 1, x + w + 2, by - 4, by - 3, (176, 170, 180))
    rh = int(w * .92)
    for y in range(rh):
        ww = int((w + 6) * (1 - y / float(rh + 5)))
        yy = by - h - 1 - y
        row = y // 3
        for dx in range(-ww, ww + 1):
            k = ((dx + row * 3) % 6 == 0) or y % 3 == 0
            v = roof[0] if dx < -ww * .25 else roof[1]
            p.px(x + dx, yy, tuple(int(c * .74) for c in v) if k else v)
        p.px(x - ww, yy, (84, 48, 48))
        p.px(x + ww, yy, (84, 48, 48))
    p.box(x - w - 6, x + w + 7, by - h, by - h + 2, (84, 48, 48))
    p.box(x - 5, x + 6, by - 17, by, (76, 46, 42))
    p.box(x - 4, x + 5, by - 16, by, (156, 98, 62))
    p.box(x, x + 1, by - 16, by, (120, 74, 52))
    p.px(x + 3, by - 8, (250, 214, 110))
    win = []
    for q in ((-int(w * .66), by - 15), (int(w * .66), by - 15), (0, by - h - rh // 3 - 4)):
        p.box(x + q[0] - 5, x + q[0] + 5, q[1] - 5, q[1] + 5, (84, 48, 48))
        p.box(x + q[0] - 4, x + q[0] + 4, q[1] - 4, q[1] + 4, (255, 222, 130))
        p.box(x + q[0] - 1, x + q[0] + 1, q[1] - 4, q[1] + 4, (150, 92, 62))
        win.append((x + q[0], q[1]))
    top = None
    if chim:
        cx = x + int(w * .5)
        cy = by - h - rh // 2
        p.box(cx - 3, cx + 4, cy - 16, cy + 3, (150, 112, 112))
        p.box(cx - 3, cx - 1, cy - 16, cy + 3, (184, 142, 136))
        p.box(cx - 4, cx + 5, cy - 18, cy - 16, (108, 78, 86))
        top = (cx, cy - 19)
    return win, top


def koy():
    s = Scene("koy", "Sonbahar köyü")
    p = Pic()
    p.put(YY >= 0, ramp(YY / 140.0, [(98, 152, 206), (134, 178, 212), (184, 202, 206), (236, 214, 182), (255, 212, 150), (255, 192, 124)]))
    p.glow(420, 90, 130, (50, 30, 0), .8)
    s.layer(p)
    p = Pic()
    for i, (x, y, w) in enumerate(((80, 36, 90), (260, 24, 70), (440, 46, 100), (640, 30, 80), (820, 50, 110), (980, 26, 60))):
        cloud(p, x, y, w, ((255, 248, 230), (255, 226, 194), (232, 184, 168)), 240 + i)
    s.layer(p, 2)
    p = Pic()
    mountain(p, 252, 132, 54, 90, ((170, 146, 172), (142, 124, 160), (126, 112, 152)), ((255, 240, 224), (214, 192, 204)), bottom=150)
    s.layer(p, 2.6)
    aut = [[(255, 190, 80), (240, 146, 56), (206, 102, 48), (150, 66, 48)], [(255, 132, 74), (224, 86, 58), (176, 56, 54), (120, 38, 50)], [(255, 220, 100), (236, 186, 66), (196, 140, 52), (142, 96, 48)],
           [(190, 196, 90), (146, 164, 74), (104, 128, 66), (72, 92, 60)]]
    p = Pic()
    h = ridge(261, 146, 16, 80)
    p.put(YY >= h[None, :], ramp((YY - h[None, :]) / 44.0 + (noise2(267, 10, 4) - .5) * .7, [(214, 170, 84), (186, 150, 74), (154, 134, 68), (128, 120, 64)]))
    r = np.random.RandomState(50)
    for i, x in enumerate(sorted(r.randint(0, W, 84))):
        blob(p, int(x), int(h[x]) + 7, 20 + r.randint(8), 24 + r.randint(10), aut[r.randint(4)], 300 + i)
    p.a[p.m > 0] = p.a[p.m > 0] * .8 + A3((214, 160, 140)) * .2
    s.layer(p, 4.6)
    p = Pic()
    g = (176 - noise(265, 120) * 9).astype(int)
    M.grass(p, g, [(196, 190, 84), (158, 160, 70), (120, 134, 66), (90, 108, 62)], 266, 300)
    rf = (((226, 104, 74), (190, 76, 62)), ((92, 130, 170), (68, 102, 146)), ((214, 160, 80), (176, 124, 66)), ((132, 156, 96), (102, 126, 80)))
    wl = ((246, 226, 188), (236, 212, 176), (250, 234, 204))
    wins, tops = [], []
    for i, (x, w, hh) in enumerate(((70, 27, 26), (176, 22, 24), (330, 30, 28), (452, 23, 25), (610, 28, 27), (740, 22, 24), (872, 30, 28), (984, 22, 24))):
        a, t = house(p, x, int(g[x]) + 6, w, hh, wl[i % 3], rf[i % 4], 400 + i, i % 2 == 0 or i == 3)
        wins += a
        if t:
            tops.append(t)
    for i, x in enumerate((122, 232, 268, 396, 512, 556, 674, 800, 930, 1024)):
        blob(p, x, int(g[x]) + 6, 36 + (i * 7) % 10, 50 + (i * 5) % 12, aut[i % 3], 340 + i, (110, 72, 56))
    mx, my = 556, 0
    L = s.layer(p, 8)
    for i, (x, y) in enumerate(tops):
        s.add("float", L=L, n=9, seed=60 + i, box=[x - 2, y - 2, x + 2, y], c=[(236, 226, 224), (206, 198, 206)], s=[[3, 3], [4, 3], [5, 4]], life=6, v=[6, -10], wob=3, al=.5, grow=2.2)
    for x, y in wins[::2]:
        s.add("halo", L=L, x=x, y=y, r=13, c=(255, 206, 100), al=.32, per=2.6)
    p = Pic()
    g = (198 - noise(270, 100) * 7).astype(int)
    M.grass(p, g, [(224, 200, 92), (186, 172, 74), (140, 144, 66), (100, 114, 60)], 271, 420)
    path = (YY > g[None, :] + 5) & (YY < g[None, :] + 14)
    p.put(path, ramp(noise2(272, 6, 3) * 1.2 - .1, [(150, 116, 90), (176, 140, 106), (198, 164, 124)]))
    pk = art(("....g.....", "..ooggoo..", ".oaaobaao.", "oaababaabo", "oaababaabo", "oaababaabo", ".oabobabo.", "..oooooo.."), {"o": (140, 62, 36), "a": (250, 146, 48), "b": (222, 106, 40), "g": (96, 140, 62)})
    fence = Pic()
    for x0, x1 in ((20, 210), (560, 760)):
        for x in range(x0, x1):
            y = int(g[x]) + 1
            for q in (4, 9):
                p.box(x, x + 1, y - q, y - q + 2, (176, 122, 80) if q == 9 else (140, 92, 64))
            if (x - x0) % 16 < 3:
                p.box(x, x + 1, y - 13, y + 1, (196, 140, 92) if (x - x0) % 16 == 0 else (150, 100, 68))
    for x in (40, 56, 190, 400, 418, 590, 742, 900, 912):
        p.img(pk, x, int(g[x]) + 5 + x % 3)
    for i, x in enumerate((262, 500, 820, 1000)):
        blob(p, x, int(g[x]) + 6, 46, 66, aut[(i * 2 + 1) % 3], 380 + i, (104, 66, 54))
    L = s.layer(p, 13)
    for n_, x, vx in (("npc_cook_right", 300, 8), ("npc_carpenter_left", 480, -7), ("npc_alchemist_right", 660, 8)):
        try:
            fr = [spr("%s_%d" % (n_, i)) for i in (0, 1, 2, 1)]
        except KeyError:
            continue
        s.add(s.sprite(n_.split("_")[1], fr), L=L, x=x, y=0, fps=5, vx=vx, ground=[int(v) + 11 for v in g[::8]])
    s.add("fall", n=34, seed=21, c=[(255, 176, 66), (232, 96, 58), (255, 214, 96), (196, 74, 52)], s=[[2, 2], [3, 2], [2, 1]], v=[-15, 19], wob=9, al=1)
    s.add(s.sprite("kus", birds(BIRD)), L=1, x=320, y=56, vx=-10, fps=4)
    for x, y, f in ((332, 50, .3), (344, 44, .6), (332, 62, .5), (344, 68, .8)):
        s.add({"t": "sprite", "n": "kus", "c": 2, "w": 7, "h": 4}, L=1, x=x, y=y, vx=-10, fps=4, ph=f)
    return s


# ====================================================================== 10. gece mantar ormanı
def shroom(p, x, by, h, w, cap, stem, seed, spots=None, tint=None, amt=0.0):
    """Dev mantar: kubbe şapka, altı lamelli, gövde hafif eğik. Döner: şapkanın ortası."""
    r = np.random.RandomState(seed)
    mix = (lambda c: tuple(c[i] * (1 - amt) + tint[i] * amt for i in range(3))) if tint else (lambda c: c)
    ln, ch = (r.rand() - .5) * h * .16, w * .62
    sw = max(1.5, w * .16)
    for y in range(int(h)):
        t = y / float(h)
        cx, ww = x + ln * t * t, sw * (1.5 - t * .7)
        for dx in range(-int(ww), int(ww) + 1):
            v = dx / max(1, ww)
            p.px(cx + dx, by - y, mix(stem[0] if v < -.3 else stem[1] if v < .35 else stem[2]))
    cx, cy = x + ln, by - h
    d = np.sqrt((wx(cx) / float(w)) ** 2 + ((YY - cy) / float(ch)) ** 2)
    dome = (d < 1) & (YY <= cy)
    v = .1 + (wx(cx) / w) * .34 + (YY - cy + ch) / ch * .55 + (noise2(seed % 40 + 500, 5) - .5) * .2
    p.put(dome, ramp(v, [mix(c) for c in cap]))
    under = (np.abs(wx(cx)) < w * .94) & (YY > cy) & (YY <= cy + ch * .24 * np.sqrt(np.clip(1 - (wx(cx) / w) ** 2, 0, 1)))
    p.put(under, mix(tuple(c * .8 for c in stem[2])))
    p.put(under & (wx(cx).astype(int) % 3 == 0), mix(stem[1]))
    if spots:
        for _ in range(int(3 + w / 4)):
            a, q = r.rand() * 2 - 1, .25 + r.rand() * .55
            sx, sy, rr = cx + a * w * .75 * (1 - q * .3), cy - ch * q * math.sqrt(max(0, 1 - a * a * .6)), max(1.0, w * (.05 + .06 * r.rand()))
            m = (((wx(sx)) / (rr * 1.35)) ** 2 + ((YY - sy) / rr) ** 2 < 1) & dome
            p.put(m, mix(spots))
    return cx, cy - ch * .4


def mantar():
    s = Scene("mantar", "Gece mantar ormanı")
    p = Pic()
    p.put(YY >= 0, ramp(YY / 180.0, [(14, 12, 38), (22, 20, 58), (30, 34, 78), (32, 60, 98), (38, 94, 116), (60, 136, 136)]))
    r = np.random.RandomState(70)
    for _ in range(260):
        p.px(r.randint(0, W), int(80 * r.rand()), [(255, 255, 255), (190, 220, 255)][r.randint(2)], .25 + .6 * r.rand())
    s.layer(p)
    s.add("spark", L=0, n=16, seed=71, box=[0, 2, W, 60], c=[(230, 240, 255)], s=[[1, 1], [2, 1]], life=3, al=1)
    p = Pic()
    fog = (34, 74, 104)
    h = ridge(410, 170, 16, 90)
    p.put((YY >= h[None, :]) & (YY < 196), (30, 66, 94))
    capA = [(110, 160, 200), (76, 120, 176), (56, 90, 150), (42, 68, 122)]
    st = ((120, 160, 180), (84, 122, 154), (60, 92, 128))
    for i, x in enumerate((20, 80, 150, 214, 290, 360, 436, 500, 580, 650, 720, 800, 860, 930, 1000)):
        shroom(p, x, int(h[x]) + 6, 54 + (i * 37) % 60, 20 + (i * 13) % 16, capA, st, 500 + i, None, fog, .45)
    s.layer(p, 3)
    p = Pic()
    fog = (22, 50, 80)
    h = ridge(415, 182, 14, 70)
    p.put(YY >= h[None, :], (22, 48, 72))
    capB = [(150, 220, 230), (84, 170, 206), (62, 118, 180), (58, 78, 146)]
    capC = [(230, 160, 230), (180, 104, 206), (128, 74, 172), (84, 52, 132)]
    st2 = ((170, 200, 196), (120, 154, 166), (80, 112, 138))
    mid = []
    for i, x in enumerate((50, 130, 250, 330, 470, 540, 640, 770, 850, 980)):
        c = (capB, capC)[i % 2]
        mid.append(shroom(p, x, int(h[x]) + 6, 62 + (i * 41) % 46, 26 + (i * 11) % 14, c, st2, 540 + i, (206, 250, 246) if i % 2 == 0 else (255, 214, 250), fog, .2) + ((120, 230, 240) if i % 2 == 0 else (230, 140, 250),))
    L = s.layer(p, 6)
    for i, (x, y, c) in enumerate(mid):
        s.add("halo", L=L, x=float(x), y=float(y), r=46, c=c, al=.24, per=3 + i % 3)
    p = Pic()
    g = (192 - noise(420, 80) * 10).astype(int)
    M.grass(p, g, [(84, 170, 142), (48, 124, 122), (32, 88, 104), (24, 62, 84), (18, 42, 64)], 421, 420)
    capD = [(255, 206, 140), (246, 140, 100), (208, 88, 104), (140, 54, 98)]
    capE = [(190, 255, 220), (100, 226, 190), (54, 170, 168), (36, 110, 140)]
    st3 = ((240, 236, 214), (200, 194, 186), (146, 142, 158))
    near = []
    for i, (x, hh, w, c) in enumerate(((36, 104, 42, capD), (104, 60, 26, capE), (212, 38, 17, capC), (400, 44, 20, capD), (486, 112, 46, capE), (560, 64, 28, capC), (690, 40, 18, capE),
                                       (760, 98, 40, capC), (838, 52, 24, capD), (930, 34, 16, capE))):
        q = shroom(p, x, int(g[x]) + 12, hh, w, c, st3, 580 + i, (255, 250, 226))
        near.append(q + (w, {id(capD): (255, 170, 110), id(capE): (120, 255, 210), id(capC): (232, 150, 255)}[id(c)]))
    r = np.random.RandomState(80)
    for i in range(70):                                                        # küçük parlak mantarlar
        x = r.randint(0, W)
        y = int(g[x]) + 4 + r.randint(16)
        c = [(120, 255, 214), (255, 180, 120), (226, 150, 255), (140, 220, 255)][r.randint(4)]
        p.box(x, x + 1, y - 3, y, (220, 226, 214))
        p.box(x - 2, x + 3, y - 4, y - 3, c)
        p.box(x - 1, x + 2, y - 5, y - 4, tuple(min(255, v + 30) for v in c))
    for n_, x in (("fern", 160), ("fern", 330), ("fern", 640), ("boulder", 290), ("fern", 880), ("boulder", 1000)):
        p.img(n_, x, int(g[x]) + 10, tint=(24, 60, 90), amt=.42)
    adam(p, 262, int(g[262]) + 12, tint=(40, 90, 110), amt=.3)
    L = s.layer(p, 13)
    for i, (x, y, w, c) in enumerate(near):
        s.add("halo", L=L, x=float(x), y=float(y), r=int(w * 1.7), c=c, al=.26, per=2.6 + i % 3)
    s.add("float", L=L, n=54, seed=72, box=[0, 110, W, 210], c=[(150, 255, 220), (255, 200, 140), (230, 170, 255)], s=[[1, 1], [2, 2], [1, 1]], life=7, v=[2, -9], wob=6, al=.95)
    s.add("spark", L=L, n=24, seed=73, box=[0, 150, W, 206], c=[(220, 255, 150)], s=[[2, 1], [1, 1]], life=2.6, al=1, drift=9)
    s.add(s.sprite("kelebek", [spr("butterfly@glow_0"), spr("butterfly@glow_1")]), L=L, x=320, y=160, fps=7, vx=8, run=[290, 390], bob=[7, 3])
    s.add({"t": "sprite", "n": "kelebek", "c": 2, "w": spr("butterfly@glow_0").width, "h": spr("butterfly@glow_0").height}, L=L, x=620, y=150, fps=7, vx=8, run=[590, 720], bob=[8, 3.4])
    return s


ALL = (gol, kamp, maden, kiyi, kar, col, volkan, deniz, koy, mantar)

if __name__ == "__main__":
    out = os.path.join(M.ROOT, "assets", "menu")
    for f in ALL:
        if len(sys.argv) < 2 or f.__name__ in sys.argv[1:]:
            f().save(out)
            d = os.path.join(out, f.__name__)
            print(f.__name__, sum(os.path.getsize(os.path.join(d, q)) for q in os.listdir(d)) // 1024, "KB", len(os.listdir(d)))
