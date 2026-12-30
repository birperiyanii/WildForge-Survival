"""1.0.0.4.3 ağaçların hâlleri (kullanıcı 2026-12-29 23:31 "Üçü de eklensin"): mevsim görünüşü, büyüme ara boyu, kendi kütüğü.
Her ağacın kendi çiziminden üretilir: yaprak ve gövde pikselleri ayrılır, mevsimin paletiyle boyanır, kışın yaprak dökenlerin
dalları çizilir. python tools/make_v1043_tree_states.py [önizleme.png]"""
import math
import os
import random
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools"), os.path.join(ROOT, "tools", "yeni_tarz")]
from agac import C, outline, BARK, GREY_BARK  # noqa: E402

SPR = os.path.join(ROOT, "assets", "sprites")
YT = os.path.join(ROOT, "assets", "packs", "yenitarz")
OUT = (38, 26, 38)
SNOW = [(176, 196, 222), (214, 228, 244), (246, 250, 255)]

GREEN_SP = [(44, 96, 34), (74, 138, 46), (116, 180, 62), (164, 216, 92), (214, 244, 150)]
YEL = [(126, 80, 12), (176, 120, 20), (220, 166, 36), (244, 204, 76), (255, 234, 142)]
RUST = [(92, 40, 16), (142, 64, 22), (188, 94, 32), (222, 134, 54), (246, 180, 98)]
COPPER = [(100, 48, 28), (150, 78, 38), (196, 112, 54), (226, 152, 82), (248, 196, 130)]
CRIM = [(82, 12, 20), (132, 20, 28), (184, 34, 36), (222, 66, 48), (250, 122, 82)]
DRY = [(74, 76, 28), (112, 112, 40), (152, 146, 56), (188, 178, 84), (220, 210, 128)]
# tür: (biçim, ilkbahar paleti ya da None (kendi rengi açılır), çiçek rengi, sonbahar paleti, kış)
#   kış: "bare" yaprak döker + kar · "snow" yaprağı kalır + kar · "dull" karsız, soluk · "frost" yalnız üstü kırağı
S = {
    "tree": (GREEN_SP, (250, 240, 170), YEL, "bare"), "oak": (GREEN_SP, (222, 226, 120), RUST, "bare"),
    "beech": (GREEN_SP, None, COPPER, "bare"), "giant_oak": (GREEN_SP, (222, 226, 120), RUST, "bare"),
    "maple_red": ([(126, 40, 30), (176, 66, 42), (220, 104, 66), (244, 150, 100), (255, 200, 150)], (170, 210, 90), CRIM, "bare"),
    "maple_orange": ([(120, 84, 24), (170, 124, 36), (214, 166, 60), (240, 204, 104), (255, 234, 160)], (170, 210, 90),
                     [(126, 34, 10), (184, 60, 16), (232, 98, 28), (252, 146, 52), (255, 198, 110)], "bare"),
    "birch_yellow": ([(104, 112, 24), (150, 160, 36), (196, 204, 60), (228, 232, 104), (248, 250, 170)], None,
                     [(126, 62, 10), (178, 96, 18), (224, 138, 32), (248, 180, 66), (255, 216, 128)], "bare"),
    "cherry_tree": ([(178, 96, 130), (220, 136, 168), (246, 182, 206), (255, 214, 228), (255, 242, 248)], (255, 255, 255), CRIM, "bare"),
    "pale_oak": ([(112, 128, 104), (150, 168, 138), (188, 204, 172), (218, 230, 202), (242, 250, 230)], (255, 236, 180),
                 [(106, 94, 84), (146, 130, 114), (184, 168, 148), (214, 200, 180), (238, 228, 212)], "bare"),
    "willow_tree": (GREEN_SP, (250, 240, 150), YEL, "bare"),
    "swamp_tree": ([(44, 72, 34), (68, 104, 46), (98, 140, 62), (136, 176, 86), (184, 214, 126)], (214, 190, 240),
                   [(70, 52, 24), (104, 78, 34), (142, 108, 48), (180, 144, 72), (212, 182, 108)], "dull"),
    "moon_tree": ([(74, 96, 170), (104, 142, 214), (142, 186, 240), (190, 224, 252), (236, 250, 255)], (255, 220, 250),
                  [(74, 52, 132), (108, 78, 176), (148, 114, 214), (190, 158, 240), (228, 208, 255)], "bare"),
    "apple_tree43": (GREEN_SP, (255, 226, 236), RUST, "bare"),
    "pine_snow": (None, (150, 214, 130), None, "snow"), "fir_snow": (None, (150, 214, 130), None, "snow"),
    "small_pine": (None, (150, 214, 130), None, "snow"), "sequoia": (None, (150, 214, 130), None, "snow"),
    "palm": (None, (255, 226, 120), DRY, "dull"), "banana_tree": (None, (236, 240, 120), DRY, "dull"),
    "jungle_tree": (None, (244, 120, 170), [(44, 62, 22), (78, 98, 32), (118, 136, 46), (160, 172, 72), (204, 208, 118)], "dull"),
    "mangrove_tree": (None, (255, 244, 180), DRY, "dull"), "bamboo": (None, (238, 250, 170), DRY, "dull"),
    "acacia": (None, (255, 220, 70), [(98, 74, 26), (138, 108, 36), (178, 144, 52), (208, 178, 82), (232, 210, 130)], "dull"),
    "baobab": (None, (255, 250, 240), [(98, 74, 26), (138, 108, 36), (178, 144, 52), (208, 178, 82), (232, 210, 130)], "dull"),
    "jacaranda_tree": ([(98, 50, 150), (138, 80, 200), (178, 122, 236), (212, 168, 252), (240, 216, 255)], (255, 236, 255),
                       [(92, 70, 40), (134, 104, 52), (176, 142, 70), (206, 176, 96), (232, 210, 142)], "dull"),
    "lilac_tree": (None, (255, 250, 255), [(116, 82, 40), (160, 118, 52), (200, 156, 72), (226, 190, 104), (246, 222, 156)], "bare"),
    "bougain_tree": (None, (255, 240, 200), [(150, 60, 20), (196, 92, 34), (232, 130, 58), (250, 172, 96), (255, 212, 150)], "dull"),
    "eucalyptus_tree": (None, (255, 244, 170), [(60, 104, 78), (88, 138, 96), (122, 170, 118), (164, 202, 146), (208, 230, 184)], "dull"),
    "jade_tree": (None, (255, 214, 232), [(70, 96, 20), (104, 134, 30), (146, 174, 46), (188, 208, 80), (226, 238, 138)], "dull"),
    "night_tree": (None, (200, 220, 255), [(48, 14, 58), (76, 26, 90), (110, 42, 124), (150, 70, 162), (196, 116, 204)], "frost2"),
    "lemon_tree43": (None, (255, 255, 255), DRY, "dull"), "orange_tree43": (None, (255, 255, 255), DRY, "dull"),
    "olive_tree43": (None, (250, 246, 200), DRY, "dull"),
    "dead_tree": ("buds", (140, 200, 80), (196, 104, 40), "frost"),
    "ash_tree": ("buds", (255, 190, 80), (206, 74, 28), "frost"),
    "giant_mushroom": ("cap", None, [(96, 34, 20), (134, 52, 28), (172, 80, 42), (204, 116, 66), (232, 164, 112)], "frost"),
    "shroom_tree": ("cap", None, [(96, 46, 34), (134, 70, 48), (172, 100, 68), (206, 138, 98), (234, 184, 146)], "frost"),
    "bolet_shroom": ("cap", None, [(62, 24, 14), (98, 40, 22), (140, 60, 32), (182, 92, 52), (222, 146, 98)], "frost"),
    "umbrella_shroom": ("cap", None, [(74, 22, 54), (112, 36, 82), (156, 62, 116), (196, 104, 152), (232, 168, 204)], "frost"),
    "cone_shroom": ("cap", None, [(34, 38, 80), (54, 60, 118), (84, 92, 156), (128, 138, 192), (192, 200, 228)], "frost"),
    "funnel_shroom": ("cap", None, [(120, 46, 6), (166, 72, 12), (208, 108, 28), (236, 150, 64), (252, 204, 134)], "frost"),
    "glow_shroom": ("cap", None, [(20, 62, 92), (32, 96, 130), (56, 138, 170), (110, 184, 206), (196, 232, 240)], "frost"),
    "veil_shroom": ("cap", None, [(78, 50, 32), (118, 78, 48), (160, 112, 72), (198, 152, 108), (232, 200, 162)], "frost"),
    "tier_shroom": ("cap", None, [(96, 20, 26), (140, 36, 34), (188, 64, 48), (224, 108, 78), (248, 176, 140)], "frost"),
    "bracket_shroom": ("cap", None, [(108, 34, 8), (156, 56, 14), (200, 88, 28), (232, 136, 62), (250, 196, 136)], "frost"),
    "swan_shroom": ("cap", None, [(74, 72, 16), (112, 108, 26), (156, 148, 42), (198, 188, 76), (232, 224, 140)], "frost"),
    "coral_shroom": ("cap", None, [(130, 44, 30), (180, 72, 44), (222, 110, 70), (246, 158, 114), (255, 212, 176)], "frost"),
    "cluster_shroom": ("cap", None, [(138, 100, 54), (178, 134, 78), (212, 170, 112), (236, 204, 154), (252, 234, 200)], "frost"),
    "ink_shroom": ("cap", None, [(30, 16, 14), (52, 30, 28), (82, 52, 48), (126, 92, 84), (188, 160, 150)], "frost"),
}
SEASONS = ("spring", "autumn", "winter")
FRUIT = {"apple_tree43": (200, 40, 50), "lemon_tree43": (245, 210, 60), "orange_tree43": (240, 140, 40), "olive_tree43": (70, 80, 40)}


def path(k):
    p = os.path.join(YT, k + ".png")
    return p if os.path.exists(p) else os.path.join(SPR, k + ".png")


def lum(c):
    return 0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2]


def trunk_cols(kind):
    import game.game_state  # noqa: F401
    from game.v1039.blocks import WOOD_PAL
    from game.woods import TREE_WOOD
    from make_v1043_trees import EXTRA, TRUNK_PAL
    cols = {tuple(c) for c in TRUNK_PAL.get(TREE_WOOD.get(kind)) or WOOD_PAL[TREE_WOOD.get(kind, "wood")][1]} | {tuple(c) for c in EXTRA.get(kind, {})}
    cols |= {tuple(c) for c in BARK} | {tuple(c) for c in GREY_BARK}
    cols |= {(70, 36, 38), (104, 58, 56), (140, 84, 76), (176, 116, 100), (90, 84, 86), (40, 36, 36), (196, 190, 180), (236, 232, 222),
             (246, 244, 238)}
    return cols


def is_brown(c):
    r, g, b = c
    return r > g >= b and r - b > 18 and g < r * 0.82 and r < 190


CONES = {(150, 96, 52), (122, 74, 40), (88, 52, 30), (150, 104, 66), (182, 134, 88), (214, 170, 118)}
STARS = {(255, 236, 150), (255, 248, 210), (226, 206, 130)}


def split(im, kind):
    """(yaprak pikselleri, gövde pikselleri). Meyve ağaçlarında gövde kahverengi ve altta."""
    px = im.load()
    leaf, wood = set(), set()
    tc = trunk_cols(kind)
    fruit = kind in FRUIT
    for y in range(im.height):
        for x in range(im.width):
            c = px[x, y]
            if c[3] < 200 or c[:3] == OUT:
                continue
            if fruit:
                (wood if is_brown(c[:3]) and y > im.height * 0.62 and abs(x - im.width / 2.0) < im.width * 0.2 else leaf).add((x, y))
            else:
                (wood if c[:3] in tc or c[:3] in CONES and kind in ("pine_snow", "fir_snow") or c[:3] in STARS and kind == "night_tree"
                 else leaf).add((x, y))
    if kind == "banana_tree" or kind == "bamboo":            # gövdesi yeşil: yalnız ortadaki sütun gövde
        pass
    return leaf, wood


def ranks(px, leaf):
    cols = sorted({px[p][:3] for p in leaf}, key=lum)
    n = max(1, len(cols) - 1)
    lo, hi = lum(cols[0]), max(lum(cols[-1]), lum(cols[0]) + 1)
    return {c: min(4, int((lum(c) - lo) / (hi - lo) * 4.999)) for c in cols} if n else {cols[0]: 2}


def fruit_px(px, leaf, kind):
    t = FRUIT.get(kind)
    if not t:
        return set()
    return {p for p in leaf if not (px[p][1] >= px[p][0] - 4)} if kind != "olive_tree43" else {
        p for p in leaf if lum(px[p]) < 84}


def recolor(im, kind, pal, keep=()):
    o = im.copy()
    px, q = im.load(), o.load()
    leaf, _w = split(im, kind)
    leaf = {p for p in leaf if p not in keep}
    rk = ranks(px, leaf)
    for p in leaf:
        q[p] = tuple(pal[rk[px[p][:3]]]) + (255,)
    return o


def shift(c, k, add=(0, 0, 0)):
    return tuple(max(0, min(255, int(v * k + a))) for v, a in zip(c, add))


def tint(im, kind, k, add, keep=()):
    o = im.copy()
    px, q = im.load(), o.load()
    for p in split(im, kind)[0]:
        if p not in keep:
            q[p] = shift(px[p][:3], k, add) + (255,)
    return o


def specks(o, pts, col, share, seed, two=True):
    r = random.Random(seed)
    q = o.load()
    pts = sorted(pts)
    for p in r.sample(pts, max(1, int(len(pts) * share))):
        q[p] = tuple(col) + (255,)
        n = (p[0] + 1, p[1])
        if two and n in pts:
            q[n] = shift(col, 0.86) + (255,)


def snow_top(o, pts, seed, deep=3):
    """Üstü açık yerlere kar: her sütunda en üst pikseller, kenarı dalgalı."""
    r = random.Random(seed)
    q = o.load()
    tops = [p for p in pts if (p[0], p[1] - 1) not in pts]
    for x, y in tops:
        d = 1 + (r.random() < 0.75) + (deep > 2 and r.random() < 0.4)
        for i in range(d):
            if (x, y + i) in pts:
                q[x, y + i] = SNOW[2 if i == 0 else 1 if i < d - 1 or d == 1 else 0] + (255,)


def line(pts, x0, y0, x1, y1):
    n = int(max(abs(x1 - x0), abs(y1 - y0), 1))
    for i in range(n + 1):
        pts.append((int(round(x0 + (x1 - x0) * i / n)), int(round(y0 + (y1 - y0) * i / n))))


def bare(im, kind, seed):
    """Yaprağını dökmüş ağaç: gövde aynı kalır, dallar tacın biçimine uyar."""
    from game.v1039.blocks import WOOD_PAL
    from game.woods import TREE_WOOD
    px = im.load()
    leaf, wood = split(im, kind)
    from make_v1043_trees import TRUNK_PAL
    pal = TRUNK_PAL.get(TREE_WOOD.get(kind)) or [tuple(c) for c in WOOD_PAL[TREE_WOOD.get(kind, "wood")][1]]
    if kind in FRUIT:
        pal = [(74, 46, 30), (104, 66, 40), (132, 86, 52), (164, 116, 74)]
    c = C(im.width, im.height)
    sh = {(x, y): px[x, y] for y in range(im.height) for x in range(im.width) if 0 < px[x, y][3] < 200}
    for p, v in sh.items():
        c.px[p] = v
    low = {p for p in wood if p[1] > min(q[1] for q in wood) + 0}
    xs = [p[0] for p in leaf]
    top = min(p[1] for p in leaf)
    wy = [p[1] for p in wood]
    base_y = sorted(wy)[int(len(wy) * 0.35)]
    row = sorted(p[0] for p in wood if p[1] == max(base_y, sorted(wy)[len(wy) // 2]))
    cx = (row[0] + row[-1]) / 2.0
    wd = row[-1] - row[0] + 1
    r = random.Random(seed)
    crown = max(p[1] for p in leaf if abs(p[0] - cx) < 4)
    # gövde tacın ortasına kadar incelerek uzanır
    mid = top + (crown - top) * 0.42
    for y in range(int(mid), int(crown) + 3):
        t = (y - mid) / max(1.0, crown + 2 - mid)
        w = max(2, int(round(wd * (0.45 + 0.55 * t))))
        x0 = int(round(cx - (w - 1) / 2.0))
        for i in range(w):
            u = i / max(1.0, w - 1.0)
            c.p(x0 + i, y, pal[3] if u < 0.25 else pal[2] if u < 0.55 else pal[1] if u < 0.9 else pal[0])
    for p in low | wood:
        if p[1] >= crown - 1:
            c.px[p] = px[p]
    thick, thin = [], []
    half = (max(xs) - min(xs)) / 2.0
    for i, (sx, k, h) in enumerate(((-1, 0.86, 0.42), (1, 0.86, 0.38), (-1, 0.55, 0.16), (1, 0.58, 0.14), (-1, 0.2, 0.02), (1, 0.24, 0.05))):
        y0 = crown + 1 - (i // 2) * (crown - mid) * 0.33
        x1 = cx + sx * half * k + r.uniform(-1, 1)
        y1 = top + (crown - top) * h + r.uniform(-1, 1)
        kx, ky = cx + sx * half * k * 0.55, y0 - (y0 - y1) * 0.35
        line(thick, cx + sx * wd * 0.2, y0, kx, ky)
        line(thick if i < 2 else thin, kx, ky, x1, y1)
        for t, dx, dy in ((0.35, sx * 0.25, -0.24), (0.7, -sx * 0.2, -0.24), (0.55, sx * 0.3, -0.06)):
            bx, by = kx + (x1 - kx) * t, ky + (y1 - ky) * t
            line(thin, bx, by, bx + dx * half, by + dy * (crown - top))
    ok = lambda p: (min(xs) <= p[0] <= max(xs)) and top <= p[1]  # noqa: E731
    for x, y in thick:
        if ok((x, y)):
            if not c.has(x, y):
                c.p(x, y, pal[2])
            if not c.has(x, y + 1):
                c.p(x, y + 1, pal[1])
    for x, y in thin:
        if ok((x, y)) and not c.has(x, y):
            c.p(x, y, pal[1])
    o = outline(c.im)
    q = o.load()
    r2 = random.Random(seed + 1)
    tw = set(thick) | set(thin)
    for x, y in sorted(tw):                                    # dalların üstünde kar
        if ok((x, y)) and 0 < y and q[x, y - 1][:3] == OUT and r2.random() < 0.62:
            q[x, y - 1] = SNOW[2 if r2.random() < 0.7 else 1] + (255,)
    return o


def leaves_on_ground(o, im, cols, seed):
    """Sonbahar: dibine dökülmüş birkaç yaprak."""
    px, q = im.load(), o.load()
    r = random.Random(seed)
    g = [(x, y) for y in range(im.height) for x in range(im.width) if 0 < px[x, y][3] < 200]
    for p in r.sample(g, min(len(g), 6)) if g else ():
        q[p] = tuple(r.choice(cols)) + (255,)


def season(im, kind, s, seed):
    sp, flo, au, wi = S[kind]
    leaf, wood = split(im, kind)
    px = im.load()
    keep = fruit_px(px, leaf, kind)
    body = leaf - keep
    if sp == "buds":                                           # kuru ağaçlar
        o = im.copy()
        allp = leaf | wood
        up = {p for p in allp if p[1] < im.height * 0.55}
        if s == "spring":
            specks(o, up, flo, 0.13, seed)
        elif s == "autumn":
            specks(o, up, au, 0.08, seed); leaves_on_ground(o, im, [au], seed)
        else:
            snow_top(o, allp, seed, 2)
        return o
    if sp == "cap":                                            # mantarlar
        if s == "spring":
            return tint(im, kind, 1.08, (14, 14, 14))
        if s == "autumn":
            white = {p for p in leaf if min(px[p][:3]) > (246 if kind == "cluster_shroom" else 190)}
            return recolor(im, kind, au, white)
        o = im.copy()
        snow_top(o, leaf, seed, 2)
        return o
    if s == "spring":
        o = recolor(im, kind, sp, keep) if sp else tint(im, kind, 1.06, (12, 16, 4), keep)
        if flo:
            if wi == "snow":                                   # taze sürgün uçları: alt kenarlar
                tips = {p for p in body if (p[0], p[1] + 1) not in leaf and min(px[p][:3]) < 190}
                specks(o, tips, flo, 0.7, seed, False)
            else:
                specks(o, body, flo, 0.09 if kind != "cherry_tree" else 0.16, seed)
        return o
    if s == "autumn":
        if wi == "snow":
            o = tint(im, kind, 0.9, (12, 2, -6), {p for p in leaf if min(px[p][:3]) > 170})
            specks(o, {p for p in body if min(px[p][:3]) < 170}, (150, 98, 54), 0.03, seed)       # kozalaklar
            return o
        o = recolor(im, kind, au, keep)
        if wi == "dull":                                       # sıcak iklim: yaprağın bir kısmı yeşil kalır
            q, r = o.load(), random.Random(seed)
            for p in sorted(body):
                if (p[0] // 3 * 7 + p[1] // 3 * 5) % 4 == 0 or r.random() < 0.1:
                    q[p] = px[p]
        else:
            leaves_on_ground(o, im, au[1:4], seed)
        return o
    if wi == "bare":
        return bare(im, kind, seed)
    if wi == "frost2":
        o = tint(im, kind, 0.95, (4, 8, 16))
        snow_top(o, leaf, seed, 2)
        return o
    if wi == "snow":
        o = tint(im, kind, 0.92, (0, 4, 12), {p for p in leaf if min(px[p][:3]) > 170})
        snow_top(o, leaf, seed)
        r, q = random.Random(seed + 9), o.load()
        for x, y in sorted(leaf):                              # iç dalların üstünde de kar
            if (y * 5 + x // 4 * 3) % 11 in (0, 1) and r.random() < 0.6:
                q[x, y] = SNOW[2 if r.random() < 0.5 else 1] + (255,)
        return o
    return tint(im, kind, 0.8, (10, 8, 14), keep)


def middle(im, kind):
    """Orta boy: ağacın kendi biçimi, üçte iki boyda; dış çizgisi yeniden çekilir."""
    k = 0.56 if im.height > 60 else 0.66
    px = im.load()
    leaf, wood = split(im, kind)
    c = C(im.width, im.height)
    for p in leaf | wood:
        c.px[p] = px[p]
    W, H = int(round(im.width * k)), int(round(im.height * k))
    s = c.im.resize((W, H), Image.NEAREST)
    o = C(W + 2, H + 2)
    yb = H - max(1, int(2 * k))
    cx = W / 2.0 + 0.5
    for x in range(int(cx - W * 0.33), int(cx + W * 0.33) + 1):
        for y in range(yb - 1, yb + 2):
            if ((x - cx) / (W * 0.33)) ** 2 + ((y - yb) / 1.6) ** 2 <= 1:
                o.p(x, y, (20, 30, 16, 70))
    q = s.load()
    for y in range(H):
        for x in range(W):
            if q[x, y][3] > 200:
                o.px[x + 1, y + 1] = q[x, y]
    return outline(o.im)


def stump(kind):
    from game.v1039.blocks import WOOD_PAL
    from game.woods import TREE_WOOD
    im = Image.open(path("stump")).convert("RGBA")
    pal = [tuple(c) for c in WOOD_PAL["bamboo" if kind == "bamboo" else TREE_WOOD.get(kind, "wood")][1]]
    if kind == "banana_tree":
        pal = [(76, 96, 44), (112, 136, 60), (150, 170, 80), (206, 216, 140)]
    if kind == "bamboo":                                       # kesik kamışlar
        c = C(im.width, im.height)
        b = im.height - 2
        for x, h in ((1, 5), (4, 7), (7, 4), (10, 6)):
            if x + 2 < im.width:
                for y in range(b - h, b + 1):
                    c.p(x, y, pal[2]); c.p(x + 1, y, pal[1])
                c.p(x, b - h, pal[3]); c.p(x + 1, b - h, pal[3])
        return outline(c.im)
    px = im.load()
    pts = [(x, y) for y in range(im.height) for x in range(im.width) if px[x, y][3] > 200 and px[x, y][:3] != OUT]
    cols = sorted({px[p][:3] for p in pts}, key=lum)
    lo, hi = lum(cols[0]), lum(cols[-1])
    light = tuple(int(v + (255 - v) * 0.45) for v in pal[3])
    ramp = [shift(pal[0], 0.8)] + pal + [light]
    o = im.copy()
    q = o.load()
    for p in pts:
        t = (lum(px[p]) - lo) / max(1.0, hi - lo) * 5
        q[p] = ramp[min(5, int(round(t)))] + (255,)
    return o


def main():
    out = {}
    for i, kind in enumerate(S):
        im = Image.open(path(kind)).convert("RGBA")
        mid = middle(im, kind)
        out[kind + "_mid"] = mid
        out["stump_" + kind] = stump(kind)
        for j, s in enumerate(SEASONS):
            out["%s_%s" % (kind, s)] = season(im, kind, s, 100 * i + j)
            out["%s_mid_%s" % (kind, s)] = season(mid, kind, s, 100 * i + j + 50)
            if kind in FRUIT:
                b = Image.open(path(kind + "_bare")).convert("RGBA")
                out["%s_bare_%s" % (kind, s)] = season(b, kind, s, 100 * i + j)
    for k, im in out.items():
        im.save(os.path.join(YT, k + ".png"))
    print(len(out), "çizim")
    if len(sys.argv) > 1:
        Z = 3
        W = Image.new("RGB", (8 * 130 * 2, 16 * 226), (92, 140, 78))
        for i, kind in enumerate(S):
            x0, y0 = (i // 16) * 8 * 130, (i % 16) * 226
            row = [Image.open(path(kind)).convert("RGBA")] + [out["%s_%s" % (kind, s)] for s in SEASONS] + [
                out[kind + "_mid"], out[kind + "_mid_autumn"], out[kind + "_mid_winter"], out["stump_" + kind]]
            for j, im in enumerate(row):
                a = im.resize((im.width * Z, im.height * Z), 0)
                W.paste(a, (x0 + j * 130 + (130 - a.width) // 2, y0 + 222 - a.height), a)
        W.save(sys.argv[1])


if __name__ == "__main__":
    main()
