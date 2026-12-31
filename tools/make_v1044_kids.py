"""1.0.0.4.4 çocuk köylüler (kullanıcı 2026-12-30: işi olmayan çocuk köylüler): 24 biyom x kız/erkek x 3 görünüş.
figure43 parçalarıyla çizilir; gövde satır ve sütun eksiltilerek küçülür, baş büyük kalır. -> assets/kids44/<biyom>.png"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import figure43 as F                                                      # noqa: E402
from pixelart import hexc                                                 # noqa: E402

W, H, OX, OY = F.W, F.H, F.OX, F.OY
LOOKS = 3
DOWN = 4                                                   # baş bu kadar aşağıda: çocuk yetişkinden 4-5 piksel kısa
HM = ("messy", "short", "curly", "side")
HF = ("tails", "bob", "braid", "wavy", "bun")
ALT = {"snowy_forest": "c8503e", "snowy_mountains": "3e7a9a", "tundra": "b86a3a", "volcanic": "b8502e", "ashlands": "9a6a4a",
       "deep_mire": "7a9a4a", "forgotten_ruins": "4aa08a", "rocky_mountains": "b8783e", "coral_shores": "e0685a",
       "luminous_forest": "3a7ac0", "starfall_fields": "6a4ab0", "ancient_forest": "7a9a4a", "dense_forest": "7a9a3e",
       "desert": "e09a4a", "swamp": "a89a48"}


def _shrink(src):
    """Yetişkin gövdesi -> çocuk gövdesi: gövdeden ve bacaktan satır, ortadan iki sütun eksilir."""
    from PIL import Image
    im = src.img
    rows = [y for y in range(11, 24) if y not in (14, 16, 18)]
    out = Image.new("RGBA", im.size)
    base = 22
    for i, y in enumerate(reversed(rows)):
        ty = base - i + 1
        for x in range(im.width):
            lx = x - OX
            if lx in (6, 9):
                continue
            nx = lx + (1 if lx < 6 else 0) - (1 if lx > 9 else 0)
            if y + OY < im.height and 0 <= nx + OX < im.width:
                q = im.getpixel((x, y + OY))
                if q[3]:
                    out.putpixel((nx + OX, ty + OY), q)
    return out


class Head(F.Fig):
    """Başın çizildiği tuval: her şey DOWN kadar aşağıda, şapkaya yukarıda yer kalır."""
    def p(self, x, y, c):
        if 0 <= y + OY + DOWN < H and 0 <= x + OX < W:
            self.c.put(x + OX, y + OY + DOWN, c)


# biyomun çocuğunu uzaktan tanıtan başlık: her biyomda başka
SIGN = {"green_forest": "sprout", "meadow": "straw", "dense_forest": "acorn", "autumn_forest": "maple", "desert": "agal",
        "snowy_forest": "bobble", "snowy_mountains": "parka", "swamp": "frog", "rocky_mountains": "horns",
        "tropical_forest": "parrot", "savanna": "lion", "tundra": "flaps", "volcanic": "goggle", "mushroom_forest": "shroom",
        "ancient_forest": "antler", "luminous_forest": "antenna", "ashlands": "cowl", "blossom_valley": "petal",
        "red_canyon": "ranch", "coral_shores": "sailor", "deep_mire": "lily", "forgotten_ruins": "pith",
        "waterfall_valley": "fish", "starfall_fields": "wizard"}
COVER = {"straw", "acorn", "agal", "bobble", "parka", "frog", "flaps", "shroom", "cowl", "ranch", "sailor", "lily", "pith", "fish",
         "wizard", "horns"}                                # saçın üstünü örten başlıklar


def sign(g, kind, R, T, fem):
    d, side = g.d, g.d == "right"
    mk = F.mk
    if kind == "sprout":                                    # yeşil bant ve iki yapraklı filiz
        q = mk("5aa83c")
        g.h(3, 12, 4, q[1]); g.v(8, -2, 1, q[1]); g.h(5, 7, -2, q[3]); g.h(6, 7, -1, q[2]); g.h(9, 11, -3, q[3]); g.h(9, 10, -2, q[2])
    elif kind == "straw":                                   # hasır şapka ve papatya
        q = mk("e0bc5c")
        g.r(5, 0, 10, 2, q[3]); g.h(5, 10, -1, q[4]); g.v(10, 0, 2, q[2]); g.h(5, 10, 3, hexc("4a7ab0"))
        g.h(0, 15, 4, q[3]); g.h(1, 14, 5, q[1])
        x = 11 if d != "up" else 4
        g.p(x, 2, F.WHITE); g.p(x - 1, 3, F.WHITE); g.p(x + 1, 3, F.WHITE); g.p(x, 4, F.WHITE); g.p(x, 3, F.GOLDC[3])
    elif kind == "acorn":                                   # meşe palamudu şapkası
        q = mk("7a5230")
        g.ell(8, 3, 6.4, 4.4, q, y1=4); g.h(2, 13, 4, q[1]); g.r(7, -3, 8, -1, q[1]); g.p(8, -3, q[0])
        for y in range(0, 4):
            for x in range(3 + y % 2, 13, 2):
                if (x - 7.5) ** 2 / 40 + (y - 3.5) ** 2 / 17 < .8:
                    g.p(x, y, q[1] if x > 8 else q[3])
    elif kind == "maple":                                   # başında kocaman kızıl yaprak
        q = mk("d8401c")
        for a, b, y in ((8, 8, -3), (7, 9, -2), (4, 12, -1), (5, 11, 0), (6, 10, 1), (5, 6, 2), (10, 11, 2)):
            g.h(a, b, y, q[3] if y < 0 else q[2])
        g.v(8, -2, 3, F.GOLDC[3])
    elif kind == "agal":                                    # beyaz örtü, siyah halka
        q = mk("f2ead6")
        g.ell(8, 4, 6.2, 5.2, q, y1=4)
        if d == "down":
            g.r(2, 4, 3, 12, q[2]); g.r(12, 4, 13, 12, q[1]); g.v(2, 4, 12, q[3])
        elif d == "up":
            g.r(2, 4, 13, 12, q[2]); g.v(13, 4, 12, q[1]); g.v(7, 6, 12, q[1])
        else:
            g.r(2, 4, 6, 12, q[2]); g.v(2, 4, 12, q[1])
        for x in range(2, 14):
            g.p(x, 2, hexc("b8502e") if x % 3 else F.GOLDC[3])
    elif kind == "bobble":
        _bobble(g, R, T)
    elif kind == "parka":                                   # kürk kenarlı kapüşon
        w = mk("f4f0e6")
        if d == "up":
            g.ell(8, 5.6, 6.6, 6.6, R); g.h(4, 11, 11, w[2]); g.v(8, 0, 10, R[1])
        elif side:
            g.ell(6.6, 5.2, 6.4, 6.0, R, y1=3); g.r(1, 4, 5, 11, R[2]); g.v(1, 4, 11, R[1])
            for y in range(1, 12):
                g.p(6 + (y < 4) * 1 + (y < 3), y, w[3 - y % 2])
            g.h(8, 12, 1, w[3]); g.h(9, 12, 2, w[2])
        else:
            g.ell(8, 4.4, 6.8, 6.4, R, y1=3); g.v(1, 4, 9, R[2]); g.v(14, 4, 9, R[1])
            for x in range(3, 13):
                g.p(x, 3 if 4 < x < 11 else 4, w[3 - x % 2])
            for y in range(5, 11):
                g.p(2, y, w[3 - y % 2]); g.p(13, y, w[2 - y % 2])
            g.h(4, 11, 11, w[2])
    elif kind == "frog":                                    # kurbağa şapka
        q = mk("6cb83a")
        g.ell(8, 3.4, 6.2, 4.6, q, y1=4); g.h(2, 13, 4, q[1])
        for x in ((3, 10) if not side else (9,)):
            g.r(x, -3, x + 2, 0, q[3]); g.v(x + 2, -3, 0, q[2])
            if d != "up":
                g.r(x, -2, x + 1, -1, F.WHITE); g.p(x + 1, -1, F.BLACK); g.p(x + (0 if side else 1), -2, F.BLACK if not side else F.WHITE)
        if d == "down":
            g.h(5, 10, 3, hexc("3e7a20")); g.p(4, 2, hexc("f08a9a")); g.p(11, 2, hexc("f08a9a"))
    elif kind == "horns":                                   # dağ keçisi boynuzlu bere
        q, b = mk("6a6660"), mk("e6d8b4")
        g.ell(8, 3.2, 5.8, 3.8, q, y1=4); g.h(3, 12, 4, mk("c89a5a")[2])
        for x, s_ in (((3, -1), (12, 1)) if not side else ((6, -1),)):
            g.p(x, 0, b[2]); g.p(x, -1, b[3]); g.p(x + s_, -2, b[3]); g.p(x + 2 * s_, -2, b[2]); g.p(x + 2 * s_, -1, b[1]); g.p(x + s_, -3, b[4])
    elif kind == "parrot":                                  # renkli tüylü taç
        g.h(3, 12, 4, hexc("8a5a34"))
        cs = ("e0402e", "ffd24a", "3fb04a", "2e8ae0", "e0402e")
        for i, x in enumerate((4, 6, 8, 10, 12)):
            t = -3 + abs(i - 2)
            q = mk(cs[i])
            g.v(x, t, 3, q[2]); g.p(x, t, q[4]); g.p(x - 1, t + 2, q[3]); g.p(x - 1, t + 3, q[1])
    elif kind == "lion":                                    # aslan yelesi ve kulakları
        q, m = mk("e8a83c"), mk("a8581e")
        if d != "up":
            g.ell(8, 3.4, 6.6, 5.0, m, y1=3); g.v(1, 4, 9, m[2]); g.v(14, 4, 9, m[1]); g.v(2, 4, 10, m[2]); g.v(13, 4, 10, m[1])
            for x in range(2, 14, 2):
                g.p(x, -1 if 4 < x < 12 else 0, m[3])
        else:
            g.ell(8, 6, 6.8, 6.6, m)
            for x in range(2, 14, 3):
                g.v(x, 3, 10, m[1])
        for x in ((3, 11) if not side else (6,)):
            g.r(x, -2, x + 1, 0, q[3]); g.p(x + 1, 0, q[1])
        g.h(4, 11, 3, q[2]) if d != "up" else None
    elif kind == "flaps":                                   # kulaklıklı kürk şapka
        q, w = mk("7a5a3c"), mk("efe6d2")
        g.ell(8, 2.6, 5.8, 3.6, q, y1=3); g.r(3, 2, 12, 4, w[2])
        for x in range(3, 13, 2):
            g.p(x, 2, w[4]); g.p(x + 1, 4, w[1])
        if d == "down":
            g.r(1, 4, 3, 10, w[2]); g.r(12, 4, 14, 10, w[1]); g.v(1, 4, 10, w[3]); g.p(2, 11, q[2]); g.p(13, 11, q[2])
        elif side:
            g.r(4, 4, 7, 10, w[2]); g.v(4, 4, 10, w[1]); g.p(6, 11, q[2])
        else:
            g.r(2, 5, 4, 9, w[2]); g.r(11, 5, 13, 9, w[1])
    elif kind == "goggle":                                  # kızıl bandana ve gözlük
        q = mk("d8401c")
        g.ell(8, 2.6, 5.8, 3.4, q, y1=2); g.h(3, 12, 3, F.LEATH[1]); g.h(3, 12, 4, F.LEATH[0])
        if d == "up":
            g.r(7, 4, 9, 6, q[2]); g.p(6, 7, q[1]); g.p(10, 7, q[1])
        for x in ((4, 9) if d == "down" else (9,) if side else ()):
            g.r(x, 2, x + 2, 4, hexc("ffb03a")); g.p(x, 2, hexc("fff0b0")); g.h(x, x + 2, 1, F.IRON[1]); g.h(x, x + 2, 5, F.IRON[1])
            g.v(x - 1, 2, 4, F.IRON[1]); g.v(x + 3, 2, 4, F.IRON[1])
    elif kind == "shroom":                                  # benekli mantar şapka
        q = mk("d83a4a")
        g.ell(8, 2.6, 7.6, 5.2, q, y1=4); g.h(1, 14, 4, q[1]); g.h(3, 12, 5, mk("f2e4cc")[2])
        for x, y in ((4, 1), (8, -1), (11, 2), (7, 2)):
            g.r(x, y, x + 1, y + 1, F.WHITE)
    elif kind == "antler":                                  # dal boynuz ve yaprak
        q, l = mk("8a6236"), mk("86b04a")
        g.h(3, 12, 4, q[1])
        for x, s_ in (((4, -1), (11, 1)) if not side else ((7, 1),)):
            g.v(x, -2, 3, q[2]); g.p(x + s_, 0, q[3]); g.p(x + 2 * s_, -1, q[3]); g.p(x + 2 * s_, -2, q[4]); g.p(x - s_, -2, q[3]); g.p(x - s_, -3, q[4])
            g.p(x + s_, 3, l[3]); g.p(x + s_, 2, l[2]); g.p(x - s_, 3, l[3])
    elif kind == "antenna":                                 # ışıklı antenler
        q = mk("5ae0f4")
        g.h(3, 12, 4, mk("2c4a8a")[2])
        for x, s_ in (((5, -1), (10, 1)) if not side else ((7, 1),)):
            g.v(x, 0, 3, mk("2c4a8a")[1]); g.r(x + s_ - (s_ < 0), -3, x + s_ + (s_ > 0), -1, q[3]); g.p(x + s_, -2, q[4]); g.p(x + s_, -3, F.WHITE)
        if d != "up":
            g.p(5 if not side else 9, 10, q[4]); g.p(11, 10, q[4])
    elif kind == "cowl":                                    # kül pelerin başlığı ve maske
        q, m = mk("6a5e5a"), mk("a8502e")
        if d == "up":
            g.ell(8, 5.6, 6.2, 6.4, q); g.v(8, 1, 10, q[1])
        elif side:
            g.ell(7, 4.6, 6.2, 5.6, q, y1=4); g.r(2, 4, 5, 11, q[2]); g.v(2, 4, 11, q[1]); g.r(8, 9, 13, 11, m[2]); g.h(8, 13, 11, m[1])
        else:
            g.ell(8, 4.4, 6.2, 5.6, q, y1=4); g.v(2, 5, 10, q[2]); g.v(13, 5, 10, q[1]); g.r(4, 9, 11, 11, m[2]); g.h(4, 11, 11, m[1])
            g.p(6, 10, m[0]); g.p(8, 10, m[0]); g.p(10, 10, m[0])
        g.p(8, -2, q[3]); g.p(7, -1, q[3])
    elif kind == "petal":                                   # kocaman kiraz çiçeği
        q = mk("f48ab0")
        x = {"down": 9, "right": 6, "up": 6}[d]
        g.r(x, -3, x + 1, -1, q[3]); g.r(x - 3, -1, x - 1, 1, q[3]); g.r(x + 2, -1, x + 4, 1, q[3])
        g.r(x - 2, 2, x, 3, q[2]); g.r(x + 1, 2, x + 3, 3, q[2]); g.r(x, 0, x + 1, 1, F.GOLDC[3])
        g.p(x - 2, 0, q[4]); g.p(x + 3, 0, q[4]); g.p(x, -2, q[4]); g.p(x, 0, F.GOLDC[4])
    elif kind == "ranch":                                   # kıvrık kenarlı kanyon şapkası
        q = mk("9a5a30")
        g.r(5, -2, 10, 2, q[2]); g.v(5, -2, 2, q[3]); g.v(10, -2, 2, q[1]); g.h(6, 7, -2, q[1]); g.h(5, 10, 3, hexc("3aa8a8"))
        g.h(1, 14, 4, q[2]); g.h(0, 1, 3, q[3]); g.h(14, 15, 3, q[3]); g.h(3, 12, 5, q[0])
    elif kind == "sailor":                                  # denizci kepi
        q, b = mk("f0f4f8"), mk("2e5a9a")
        g.r(4, 0, 11, 2, q[2]); g.h(4, 11, -1, q[3]); g.v(11, 0, 2, q[1]); g.h(3, 12, 3, b[2]); g.h(3, 12, 4, b[1])
        if d == "up":
            g.v(7, 5, 8, b[2]); g.v(9, 5, 7, b[2])
        else:
            g.r(7 if not side else 9, 0, 8 if not side else 10, 1, hexc("e0685a"))
    elif kind == "lily":                                    # nilüfer yaprağı ve çiçeği
        q, k_ = mk("4a9a4a"), mk("f0a0c8")
        g.h(3, 12, 1, q[3]); g.h(1, 14, 2, q[3]); g.h(0, 15, 3, q[2]); g.h(1, 14, 4, q[1])
        g.p(4, 2, q[4]); g.p(11, 3, q[0])
        g.h(6, 9, 0, k_[2]); g.p(5, -1, k_[3]); g.h(7, 8, -1, F.GOLDC[3]); g.p(10, -1, k_[3]); g.p(6, -1, k_[3]); g.p(9, -1, k_[3]); g.h(7, 8, -2, k_[4])
    elif kind == "pith":                                    # küçük kâşif miğferi
        q = mk("d8c490")
        g.ell(8, 2.2, 5.6, 4.0, q, y1=3); g.h(3, 12, 3, mk("4aa08a")[2]); g.h(1, 14, 4, q[3]); g.h(2, 13, 5, q[1]); g.r(7, -2, 8, -2, q[1])
    elif kind == "fish":                                    # balık şapka
        q, b = mk("3aa6d0"), mk("f0b04a")
        g.ell(8, 3, 6.2, 4.4, q, y1=4); g.h(2, 13, 4, b[2])
        g.r(7, -3, 9, -1, b[2]); g.p(9, -3, b[3]); g.p(7, -1, b[1])
        if d == "down":
            g.p(5, 1, F.WHITE); g.p(5, 2, F.BLACK); g.p(10, 1, F.WHITE); g.p(10, 2, F.BLACK); g.h(1, 1, 5, b[3]); g.h(14, 14, 5, b[3]); g.p(0, 6, b[2]); g.p(15, 6, b[2])
        elif side:
            g.p(11, 1, F.WHITE); g.p(11, 2, F.BLACK); g.p(1, 2, b[2]); g.p(0, 1, b[3]); g.p(0, 3, b[2]); g.p(1, 3, b[1])
        for x, y in ((7, 1), (8, 3), (6, 3)):
            g.p(x, y, q[4])
    elif kind == "wizard":                                  # yıldızlı sivri şapka
        q = mk("5a3ea0")
        for y, a, b_ in ((-3, 9, 10), (-2, 8, 10), (-1, 7, 10), (0, 6, 10), (1, 5, 10), (2, 5, 11), (3, 4, 11)):
            g.h(a, b_, y, q[2]); g.p(a, y, q[3]); g.p(b_, y, q[1])
        g.h(1, 14, 4, q[3]); g.h(2, 13, 5, q[1]); g.p(11, -3, F.GOLDC[4])
        if d != "up":
            for x, y in ((8, 0), (7, 1), (8, 1), (9, 1), (8, 2)):
                g.p(x, y, F.GOLDC[3])


def child(biome, fem, look, d, f):
    st, c1, c2, tr, boot, lg, clim, glove, skins, hairs = F.B24[biome]
    i = F.BIOMES24.index(biome) * 5 + look * 7 + fem * 3
    main = (c1, ALT.get(biome, tr), c2)[look]
    if look == 2 and biome in ALT:
        main = tr
    R, S2, T = F.mk(main), F.mk(c2 if look != 2 else c1), F.mk(tr if main != tr else c1)
    skin = F.SKINS[skins[(i // 2) % 2]]
    hn = hairs[look % 2]
    hr = F.HAIRS["brown" if hn in ("grey", "white") else hn]
    sg = SIGN[biome]
    hs = (HF if fem else HM)[(i + look) % (5 if fem else 4)]
    if sg in COVER and hs in ("bun", "curly", "messy"):
        hs = "tails" if fem else "short"
    b = F.Fig(d, f)
    F.legs(b, S2, F.mk(boot), skin, lg)
    F.torso(b, R, T, st, fem, S2)
    if clim in ("leaves", "glow", "stars", "waders"):
        F.climate(b, clim, S2 if clim == "waders" else R, T)
    F.arms(b, R if st != "stripe" else T, skin, st, F.mk(glove) if glove else None)
    g = Head(d, f)
    F.head(g, skin, fem, False)
    if d == "down" and not fem:
        g.p(5, 9, (232, 150, 130, 130)); g.p(11, 9, (232, 150, 130, 130))
    F.hair(g, hr, hs)
    if biome == "autumn_forest":
        F.climate(g, "scarf", T, T)
    elif clim == "shell":
        F.climate(g, "shell", R, T)
    elif clim == "beads":
        F.climate(g, "beads", R, S2)
    sign(g, sg, R, T, fem)
    out = F.Fig(d, f)
    out.c.shadow(8 + OX, 22 + OY, 5, 1.6, 80)
    out.c.img.alpha_composite(_shrink(b.c))
    out.c.img.alpha_composite(g.c.img)
    out.c.outline(0.5)
    tips(out.c, sg, d)
    return out.c.img


def tips(c, kind, d):
    """İnce uçlar kenar koyulaştırmasında sönmesin: çizgiden sonra yeniden boyanır."""
    side = d == "right"
    P = lambda x, y, q: c.put(x + OX, y + OY + DOWN, hexc(q))
    if kind == "antenna":
        for x in ((3, 11) if not side else (8,)):
            for a, b, q in ((0, -3, "ffffff"), (1, -3, "a8f6ff"), (0, -2, "a8f6ff"), (1, -2, "5ae0f4"), (0, -1, "5ae0f4"), (1, -1, "36b0d8")):
                P(x + a, b, q)
    elif kind == "sprout":
        for a, y, q in ((5, -2, "a8e85a"), (6, -2, "8fd848"), (7, -1, "6cb83a"), (9, -2, "8fd848"), (10, -3, "a8e85a"), (11, -3, "c0f070")):
            P(a, y, q)
    elif kind == "horns":
        for x, s_ in (((3, -1), (12, 1)) if not side else ((6, -1),)):
            P(x, 0, "cdbd94"); P(x, -1, "e6d8b4"); P(x + s_, -2, "f4ecd4"); P(x + 2 * s_, -2, "e6d8b4"); P(x + 2 * s_, -1, "cdbd94")
    elif kind == "antler":
        for x, s_ in (((4, -1), (11, 1)) if not side else ((7, 1),)):
            for a, y, q in ((x, -2, "c89a5e"), (x + s_, 0, "c89a5e"), (x + 2 * s_, -1, "d8ac70"), (x + 2 * s_, -2, "ecc88c"), (x - s_, -2, "d8ac70"), (x - s_, -3, "ecc88c")):
                P(a, y, q)
    elif kind == "parrot":
        for i, (x, q) in enumerate(zip((4, 6, 8, 10, 12), ("ff6a50", "ffe27a", "62d06c", "5ab0ff", "ff6a50"))):
            t = -3 + abs(i - 2)
            P(x, t, q); P(x, t + 1, q)


def _bobble(g, R, T):
    """Ponponlu yün bere."""
    a, b = (3, 12) if g.d != "right" else (3, 12)
    g.h(a + 2, b - 2, 0, R[3]); g.h(a + 1, b - 1, 1, R[3]); g.h(a, b, 2, R[2]); g.h(a, b, 3, R[2])
    for x in range(a, b + 1):
        g.p(x, 4, T[3 - (x % 2)])
    g.r(6, -2, 9, 0, T[3]); g.h(7, 8, -3, T[4]); g.v(9, -2, 0, T[2]); g.h(6, 9, 0, T[2])


def ball():
    """Çocukların topu 9x9."""
    from pixelart import Canvas
    c = Canvas(9, 9, 1)
    A, B = F.mk("e0524a"), F.mk("f4f0e4")
    for y in range(8):
        for x in range(8):
            dx, dy = (x - 3.5) / 3.6, (y - 3.5) / 3.6
            if dx * dx + dy * dy <= 1.05:
                q = dx * .5 + dy * .8
                R = B if x in (3, 4) else A
                c.put(x, y, R[3 if q < -.35 else 2 if q < .4 else 1])
    c.outline(0.5)
    return c.img


def main():
    from PIL import Image
    out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "kids44")
    os.makedirs(out, exist_ok=True)
    for b in F.BIOMES24:
        im = Image.new("RGBA", (W * LOOKS * 2, H * 9))
        for fem in (0, 1):
            for k in range(LOOKS):
                for di, d in enumerate(F.DIRS):
                    for f in range(3):
                        im.paste(child(b, fem, k, d, f), ((fem * LOOKS + k) * W, (di * 3 + f) * H))
        im.quantize(255, method=2, dither=0).save(os.path.join(out, b + ".png"), optimize=True)
    ball().save(os.path.join(out, "ball.png"))
    with open(os.path.join(out, "index.json"), "w") as fh:
        json.dump({"w": W, "h": H, "looks": LOOKS, "dirs": F.DIRS}, fh)


if __name__ == "__main__":
    main()
