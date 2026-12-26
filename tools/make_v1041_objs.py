"""1.0.0.4.1 dünya nesneleri ve eşya simgeleri: tepki veren üç maden (Köz, Damla, Kıvılcım), Zehir Cevheri, Yük
Platformu ve Yük Vagonu. Klasik (assets/sprites) ve Yeni Tarz (assets/packs/yenitarz); onaylı cevher ve araba
çizimlerinin tabanı ve ışığı kullanılır. Çalıştır: python tools/make_v1041_objs.py"""
import os
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from make_v1037_items import outline  # noqa: E402

SPR = os.path.join(ROOT, "assets", "sprites")
YT = os.path.join(ROOT, "assets", "packs", "yenitarz")
DARK = (38, 26, 38)

# rampa: koyu, orta, açık, parlak (0-3); her madenin her hâli ayrı
RAMPS = {
    "heat": {0: [(58, 34, 40), (92, 54, 56), (128, 78, 74), (160, 108, 98)],
             1: [(150, 36, 22), (226, 88, 28), (255, 170, 52), (255, 240, 170)]},
    "water": {0: [(62, 74, 84), (92, 108, 118), (124, 142, 150), (158, 174, 180)],
              1: [(18, 84, 150), (38, 150, 214), (104, 212, 246), (228, 252, 255)]},
    "energy": {0: [(84, 72, 48), (122, 108, 70), (156, 142, 98), (188, 176, 134)],
               1: [(120, 92, 26), (176, 140, 40), (214, 184, 76), (238, 220, 140)],
               2: [(156, 108, 16), (226, 172, 30), (250, 218, 80), (255, 246, 186)],
               3: [(190, 120, 10), (255, 206, 40), (255, 238, 120), (255, 255, 236)]},
    "toxic": {0: [(44, 78, 26), (86, 140, 34), (146, 204, 54), (218, 250, 140)]},
}
# Yeni Tarz kristalleri (24x22, kubbenin üstüne): 0-3 rampa, o koyu çizgi, k lav çatlağı, d su damlası, b kabarcık
ART = {
    "heat": ["", "", "", "", "............o", "...........o3o", "..........o32oo", "......o...o321o.o", ".....o3o.o3221oo3o",
             ".....o32oo2221o32o", "....o3221o2211o321o", "....o2211o2110o221o", "...oo2110o1100o210oo", "...k.oo0k.ooo.koo.k",
             "....k..kk..k...kk.k", ".....kk...k.kk..k", "...k....kk....k..k", "....kk.....kk...k", "......k..k...kk"],
    "water": ["", "", "", "", "...........o", "..........o3o", "..........o32o", ".....o...o322o", "....o3o..o3221o..o",
              "....o32o.o2221o.o3o", "...o322o.o2211o.o32o", "...o2211oo2110oo3221o", "...o2110oo1100oo2211o", "....o00o..o00o.o2100o",
              ".....oo....oo...o00o", ".d....d...d......oo", "...d.....d...d...d", ".....d..d..d...d", "...d......d...d"],
    "energy": ["", "", "...........oo", "..........o33o", "..........o321o", ".....oo...o321o", "....o33o..o321o.oo", "....o321o.o321oo33o",
               "....o321o.o221oo321o", "...oo321o.o321oo321o", "...oo221oo3221oo321o", "....o210oo2210oo221o", "....o110oo2110oo210o",
               ".....oo..o1100o.oo", "..k.......oooo...k", "...kk...k......kk", ".k...kkk..kk..k..k", "...k.....k..kk", "....kk....k....kk"],
    "toxic": ["", "", "", "", "", ".............oo", "......oo....o32o", ".....o32o...o321o", ".....o321o.oo321oo", "...o.o321oo3o221o3o",
              "..o3oo221oo2o211o2o", "..o2oo2110o1o110o1o", "..o1oo1100o0oo0oo0o", "...o..oo0oo..o..oo", "..b..k...k..b...k", "....kbk....k.k.b",
              ".k....k..b....k..k", "...k.....k.k....b", "....b.k......kk"],
}


def dome():
    """Onaylı Yakut kayasının tabanı, kristalleri taş rengiyle kapatılmış."""
    im = Image.open(os.path.join(YT, "ore_ruby_stone.png")).convert("RGBA")
    stone = {(184, 184, 200): 0, (146, 146, 162): 1, (112, 112, 128): 2, (84, 84, 98): 3}
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    for y in range(im.height):
        for x in range(im.width):
            c = im.getpixel((x, y))
            if not c[3] or y < 9:
                continue
            if c[:3] not in stone and c[:3] != DARK:
                c = ((184, 184, 200, 255) if x + y < 20 else (146, 146, 162, 255) if x + y < 27 else (112, 112, 128, 255))
            elif c[:3] == DARK and 10 <= y < 21 and 3 < x < 20:
                c = (146, 146, 162, 255) if x + y < 27 else (112, 112, 128, 255)
            out.putpixel((x, y), c)
    for x in range(6, 18):                                     # kubbenin tepesi düz kapanır
        out.putpixel((x, 9), DARK + (255,))
        if out.getpixel((x, 10))[:3] == DARK or not out.getpixel((x, 10))[3]:
            out.putpixel((x, 10), (184, 184, 200, 255))
    return out


def yeni(kind, st):
    im = dome()
    r = RAMPS[kind][st]
    vein = r[2] if kind != "heat" or st else r[1]
    for y, row in enumerate(ART[kind]):
        for x, c in enumerate(row):
            if c in "0123":
                im.putpixel((x + 1, y), r[int(c)] + (255,))
            elif c == "o":
                im.putpixel((x + 1, y), DARK + (255,))
            elif c in "kdb" and im.getpixel((x + 1, y))[3] and im.getpixel((x + 1, y))[:3] != DARK:
                im.putpixel((x + 1, y), (vein if c == "k" else r[3] if c == "d" else r[2]) + (255,))
    if kind == "energy" and st == 3:                           # en güçlü hâl: iki yıldız parıltısı
        for cx, cy in ((3, 3), (20, 5)):
            for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
                im.putpixel((cx + dx, cy + dy), (r[3] if (dx, dy) == (0, 0) else r[2]) + (255,))
    return im


# Klasik: 16x14, küçük kaya (Yakut kayasının tabanı) ve üstünden çıkan kısa kristaller
KART = {
    "heat": ["", ".......3", "......321..3", "..3...321.32", ".321.3221.321", ".3211.2110.210", "..210.110..10", "...0...0.k..k",
             "..k..k..k.k", "...k..k...k"],
    "water": ["", ".......3", "...3...32", "..32..322..3", "..321.3221.32", "..221.2211.321", "..210.2110.211", "...0...00..10",
              "..d...d..d", ".....d...d"],
    "energy": [".......33", ".......32", "...3...321.3", "...32..321.32", "...321.321.321", "...221.221.221", "...210.210.210", "....0...0...0",
               "..k..k.k..k", "...kk...kk"],
    "toxic": ["", "", "....3....3", "...32...321", "..321.3.321.3", "..221.2.221.2", "..210.1.110.1", "...0..0..0..0", "..b..k..b.k",
              "...k..b..k"],
}


def klasik(kind, st):
    base = Image.open(os.path.join(SPR, "ore_ruby_stone.png")).convert("RGBA")
    im = Image.new("RGBA", (16, 14), (0, 0, 0, 0))
    for y in range(base.height):
        for x in range(base.width):
            c = base.getpixel((x, y))
            if c[3] == 255 and max(c[:3]) - min(c[:3]) > 40 or c[3] == 255 and min(c[:3]) > 170:
                v = 100 if (x + y) % 2 else 78
                c = (v, v - 2, v + 8, 255)
            if c[3]:
                im.putpixel((x, y + 2), c)
    r = RAMPS[kind][st]
    for y, row in enumerate(KART[kind]):
        for x, c in enumerate(row):
            if c in "0123":
                im.putpixel((x + 1, y + 1), r[int(c)] + (255,))
            elif c in "kdb" and im.getpixel((x + 1, y + 1))[3] == 255:
                im.putpixel((x + 1, y + 1), r[2 if c != "d" else 3] + (255,))
    return im


# ------------------------------------------------------------------ yük platformu ve vagon
WOOD = [(76, 30, 18), (132, 66, 30), (188, 108, 50), (228, 156, 86)]
IRON = [(54, 52, 74), (96, 98, 120), (150, 152, 170), (206, 208, 220)]
GOLD = [(140, 88, 26), (214, 154, 52), (252, 214, 110)]


def platform(new):
    """Dört köşe zincirli, demir çerçeveli ahşap platform; üstünde kasalar ve ortada makara (30x32)."""
    W, H = 30, 32
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    def p(x, y, c):
        if 0 <= x < W and 0 <= y < H:
            im.putpixel((x, y), tuple(c) + (255,))

    def rect(x0, y0, x1, y1, ramp, top=True):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                c = ramp[3] if y == y0 and top else ramp[0] if y == y1 or x == x1 else ramp[2] if x < (x0 + x1) // 2 else ramp[1]
                p(x, y, c)
    rect(3, 1, 26, 3, IRON)                                     # üst kiriş
    for x in (13, 14, 15, 16):                                  # makara
        for y in range(3, 8):
            if (x, y) not in ((13, 3), (16, 3), (13, 7), (16, 7)):
                p(x, y, GOLD[2 if x < 15 and y < 5 else 1])
    p(14, 5, IRON[0])
    p(15, 5, IRON[0])
    for y in range(4, 22):                                      # zincirler
        for x in (4, 25):
            p(x, y, IRON[3] if y % 3 == 0 else IRON[1] if y % 3 == 1 else IRON[2])
            if y % 3 == 0:
                p(x + 1 if x < 10 else x - 1, y, IRON[1])
    rect(7, 11, 14, 20, WOOD)                                   # iki kasa
    rect(15, 13, 22, 20, WOOD)
    for x0, y0, x1 in ((7, 11, 14), (15, 13, 22)):
        for x in range(x0, x1 + 1):
            p(x, y0 + 4, WOOD[0])
        p(x0 + 3, y0 + 2, GOLD[2])
        p(x0 + 4, y0 + 2, GOLD[1])
    for x, y, c in ((8, 9, 2), (9, 9, 3), (10, 10, 2), (11, 9, 1), (12, 10, 2), (9, 10, 1), (11, 10, 1), (8, 10, 1)):
        p(x, y, ((120, 56, 30), (176, 92, 46), (220, 132, 70), (246, 186, 120))[c])        # kasadan taşan bakır
    for x, y, c in ((17, 11, 3), (18, 11, 2), (19, 12, 2), (20, 12, 1), (17, 12, 2), (18, 12, 1), (16, 12, 1)):
        p(x, y, ((96, 98, 120), (130, 136, 150), (176, 182, 196), (228, 232, 240))[c])     # demir
    rect(2, 21, 27, 24, WOOD)                                   # tabla: kalaslar
    for x in range(6, 27, 5):
        for y in (22, 23):
            p(x, y, WOOD[0])
    rect(1, 25, 28, 28, IRON)
    for x in range(4, 27, 5):
        p(x, 26, GOLD[2])
    for x in (4, 5, 24, 25):
        p(x, 29, IRON[1])
        p(x, 30, IRON[0])
    if new:
        return outline(im)
    return soften(im)


def soften(im):
    """Klasik: dış çizgi yok, renkler hafif soluk, altta ince gölge."""
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = im.getpixel((x, y))
            if a:
                m = (r + g + b) / 3.0
                k = 0.9 if (x + y) % 2 else 0.84
                out.putpixel((x, y), tuple(int((c * 0.86 + m * 0.14) * k) for c in (r, g, b)) + (255,))
    w, h = im.size
    for x in range(2, w - 2):
        if not out.getpixel((x, h - 1))[3]:
            out.putpixel((x, h - 1), (12, 16, 24, 70))
    return out


def wagon(new, load):
    """Yük vagonu: maden arabasından geniş ve alçak ahşap kasa, demir köşebent, dört teker (26x16). load 0 boş,
    1 yarım, 2 dolu: üstünde cevher yığını."""
    W, H = 26, 18
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    def p(x, y, c):
        if 0 <= x < W and 0 <= y < H:
            im.putpixel((x, y), tuple(c) + (255,))
    for y in range(6, 14):                                      # kasa
        for x in range(2, 24):
            c = WOOD[3] if y == 6 else WOOD[0] if y in (9, 13) else WOOD[2] if x < 12 else WOOD[1]
            if (x - 2) % 6 == 5 and y > 6:
                c = WOOD[0]
            p(x, y, c)
    for x in (2, 3, 22, 23):                                    # demir köşebentler
        for y in range(6, 14):
            p(x, y, IRON[3] if y == 6 else IRON[2] if x in (2, 22) else IRON[1])
        p(x, 9, GOLD[1])
    for x in range(1, 25):
        p(x, 14, IRON[1] if x % 2 else IRON[0])
    for cx in (6, 19):                                          # tekerler
        for dx in range(-2, 3):
            for dy in range(-1, 3):
                if abs(dx) + abs(dy - 0.5) < 2.8:
                    p(cx + dx, 14 + dy, IRON[3] if (dx, dy) == (-1, 0) else IRON[2] if abs(dx) + abs(dy) < 2 else IRON[0])
    p(0, 12, IRON[2])
    p(25, 12, IRON[2])
    if load:                                                    # cevher yığını: bakır, demir, altın parçaları
        rows = {1: [(5, 6, 15)], 2: [(4, 4, 21), (3, 7, 18), (2, 10, 15)]}[load]
        rows = [(5, 4, 21)] + rows if load == 2 else rows
        cols = [[(176, 92, 46), (220, 132, 70), (250, 196, 134)], [(110, 112, 130), (160, 164, 180), (222, 226, 236)],
                [(190, 136, 34), (240, 196, 62), (255, 240, 160)], [(38, 34, 40), (62, 58, 66), (104, 100, 114)]]
        for y, a, b in rows:
            for x in range(a, b + 1):
                q = cols[((x // 3) * 7 + y * 3) % 4]
                p(x, y, q[2] if x % 3 == 0 else q[1] if x % 3 == 1 else q[0])
    return outline(im) if new else soften(im)


# ------------------------------------------------------------------ eşya simgeleri (16x16, onaylı simge tarzı)
ICON = {
    "heat_crystal": ("heat", 1, ["", "........3", ".......332", "...3...3321", "...32.33221.3", "..3321.3221.32", "..3221.32213321", "..32211322113221",
                                 "..322113221122211", "...2211322113221", "...2111221012210", "....110221012110", ".....10211011100", "......0111010",
                                 ".......000"]),
    "water_crystal": ("water", 1, ["", ".......3", ".......33", "......3322", "......3221", ".....33221", "....3332211", "....3322211",
                                   "...333222211", "...332222211", "...332222110", "...322222110", "....22221100", "....12211100", "......1000"]),
    "spark_crystal": ("energy", 3, ["", ".........33", "........332", ".......3321", "......33221", ".....332221", "....3322223", "....2222221", ".......3221",
                                    "......33211", "......3211", ".....3211", ".....321", "....321", "....21"]),
    "toxic_crystal": ("toxic", 0, ["", "......3", ".....332...3", ".....3221.332", "..3..3221.3221", ".332.3221.3221", ".3221322113221", ".3221322132211",
                                   ".3211322132211", ".2211221132110", "..211221022110", "..1102210221", "...10211021", "....0111010", ".....000"]),
}


def icon(name):
    kind, st, rows = ICON[name]
    r = RAMPS[kind][st]
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    for y, row in enumerate(rows):
        for x, c in enumerate(row[:15]):
            if c in "0123":
                im.putpixel((x, y), r[int(c)] + (255,))
    return outline(im)


def fit(im):
    bb = im.getbbox()
    im = im.crop(bb)
    k = min(14.0 / im.width, 14.0 / im.height, 1.0)
    im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.NEAREST)
    out = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    out.alpha_composite(im, ((16 - im.width) // 2, 15 - im.height))
    return out


P_ICON = ["ggggggggggggggg", ".i.....YY....i.", ".i.....YY....i.", ".j...........j.", ".i.aaaa......i.", ".i.bbbbcccc..i.", ".j.bYbbbccb..j.",
          ".i.bbbbcccb..i.", ".i.dddddddd..i.", "aaaaaaaaaaaaaaa", "bbdbbbdbbbdbbbd", "gggggggggggggGG", "hhYhhhYhhhYhhhG", ".GG.........GG."]
W_ICON = ["", "", "...Yy.mM.oO", "..YyyoOmMMoOY", ".YyoOOmmMoOOYy", "gaaaaaaaaaaaag", "hbbbdbbbcdccch", "hbbbdbbbcdccch", "hdddddddddddGh",
          "hbbbdbbbcdccch", "GddddddddddddG", ".ghg......ghg", ".hGh......hGh", ".GGG......GGG"]
PAL = {"g": IRON[3], "h": IRON[2], "i": IRON[2], "j": IRON[1], "G": IRON[0], "a": WOOD[3], "b": WOOD[2], "c": WOOD[1], "d": WOOD[0], "Y": GOLD[2],
       "y": GOLD[1], "m": (222, 226, 236), "M": (150, 154, 172), "o": (246, 186, 120), "O": (200, 110, 56)}


def ricon(rows):
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    for y, row in enumerate(rows):
        for x, c in enumerate(row[:15]):
            if c in PAL:
                im.putpixel((x + (1 if len(max(rows, key=len)) < 15 else 0), y + 1), PAL[c] + (255,))
    return outline(im)


def main():
    out = {}
    for kind, sts in RAMPS.items():
        nm = {"heat": "living_heat", "water": "living_water", "energy": "living_energy", "toxic": "toxic_ore"}[kind]
        for st in sts:
            out["%s_%d" % (nm, st)] = (klasik(kind, st), yeni(kind, st))
        out[nm] = out[nm + "_0"]
    out["cargo_platform"] = (platform(False), platform(True))
    for n in (0, 1, 2):
        out["cargo_wagon" + ("" if n == 0 else "_%d" % n)] = (wagon(False, n), wagon(True, n))
    for k, (a, b) in out.items():
        a.save(os.path.join(SPR, k + ".png"))
        b.save(os.path.join(YT, k + ".png"))
    for n in ICON:
        icon(n).save(os.path.join(SPR, "icon_%s.png" % n))
    ricon(P_ICON).save(os.path.join(SPR, "icon_cargo_platform.png"))
    ricon(W_ICON).save(os.path.join(SPR, "icon_cargo_wagon.png"))
    return out


if __name__ == "__main__":
    main()
