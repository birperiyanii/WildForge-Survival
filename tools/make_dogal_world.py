"""'Doğal' paket: köy evleri ve köy yapıları, mağara girişleri, kayalar/kristaller, antik yapılar, diğer dekorlar.
Aynı stil: 3/4 bakış, sol üst ışık, sıcak koyu dış çizgi; boyutlar klasikle aynı."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from dogal_style import ramp, Img, OUTLINE
from make_dogal_nature import canopy, clamp_blobs, ground_shadow, rock_shape, mushroom, size_of
from make_dogal_structures import (box, fire, finish, shadow, WOOD, DWOOD, STONE, BRICK, METAL, IRON, GOLD, CLOTH_R,
                                   CLOTH_B, LINEN, FIRE, GLASS)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "packs", "dogal")
LIGHT_WIN = [(120, 80, 30, 255), (240, 190, 90, 255), (255, 226, 150, 255)]


def new(name):
    w, h = size_of(name)
    return Img(w, h)


# ------------------------------------------------------------------ duvar ve çatı malzemeleri
def wall_fill(img, x0, y0, x1, y1, mat, R, rng):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            t = (x - x0) / max(1, x1 - x0)
            k = 3 if t < 0.15 else 2
            if mat == "plank":
                if (y - y0) % 4 == 3:
                    k = 1
                elif (x + (y // 4) * 5) % 13 == 0:
                    k = 1
            elif mat == "log":
                k = 3 if (y - y0) % 4 < 2 else 2 if (y - y0) % 4 == 2 else 1
                if x in (x0, x1):
                    img.px(x, y, R[4] if (y - y0) % 4 < 3 else R[1])
                    continue
            elif mat == "stone":
                row = (y - y0) // 4
                off = 3 if row % 2 else 0
                if (y - y0) % 4 == 3 or (x - x0 + off) % 6 == 5:
                    k = 0
                elif (y - y0) % 4 == 0:
                    k = 4
                else:
                    k = 3 if rng.random() < 0.25 else 2
            elif mat == "adobe":
                k = 3 if t < 0.2 else 2
                if rng.random() < 0.05:
                    k = 1
            elif mat == "bamboo":
                k = 3 if (x - x0) % 3 == 0 else 2
                if (y - y0) % 6 == 5:
                    k = 1
            elif mat == "dark":
                row = (y - y0) // 4
                if (y - y0) % 4 == 3 or (x - x0 + (3 if row % 2 else 0)) % 6 == 5:
                    k = 0
                else:
                    k = 2 if rng.random() < .8 else 1
            img.px(x, y, R[k])


def roof_fill(img, x0, x1, y0, y1, R, kind, rng, snow=False):
    """Çatı: aşağı genişleyen yamuk; sıra sıra kiremit/saman; sol yarı ışıklı; üstte mahya."""
    cx = (x0 + x1) / 2
    for y in range(y0, y1 + 1):
        f = (y - y0) / max(1, y1 - y0)
        half = (x1 - x0) / 2 * (0.42 + 0.58 * f)
        for x in range(int(cx - half), int(cx + half) + 1):
            left = x < cx
            k = 4 if left else 2
            row = (y - y0)
            if kind == "tile":
                if row % 3 == 2:
                    k -= 1
                if (x + (row // 3) * 2) % 4 == 0 and row % 3 != 2:
                    k -= 1
            elif kind == "thatch":
                if (x * 3 + row) % 5 == 0:
                    k -= 1
                if row % 4 == 3:
                    k -= 1
            elif kind == "flat":
                k = 3 if left else 2
            img.px(x, y, R[max(0, k)])
        img.px(int(cx - half), y, R[5])
    for x in range(int(cx - (x1 - x0) * 0.21), int(cx + (x1 - x0) * 0.21) + 1):
        img.px(x, y0, R[5] if x < cx else R[3])
    for x in range(x0, x1 + 1):                               # saçak gölgesi
        img.px(x, y1 + 1, R[0])
    if snow:
        for y in range(y0, int(y0 + (y1 - y0) * 0.45)):
            f = (y - y0) / max(1, y1 - y0)
            half = (x1 - x0) / 2 * (0.42 + 0.58 * f)
            for x in range(int(cx - half), int(cx + half) + 1):
                if rng.random() < 0.9:
                    img.px(x, y, (246, 250, 255, 255) if x < cx else (214, 226, 242, 255))
        for x in range(x0, x1 + 1, 2):
            img.px(x, int(y0 + (y1 - y0) * 0.45), (226, 236, 248, 255))


def window(img, x, y, lit=True, box_=False, frame=DWOOD):
    for yy in range(y, y + 5):
        for xx in range(x, x + 5):
            edge = xx in (x, x + 4) or yy in (y, y + 4)
            img.px(xx, yy, frame[3] if edge else (LIGHT_WIN[2] if (xx - x + yy - y) < 4 else LIGHT_WIN[1]) if lit
                   else (40, 50, 70, 255))
    img.px(x + 2, y + 1, frame[2]); img.px(x + 2, y + 2, frame[2]); img.px(x + 2, y + 3, frame[2])
    img.px(x + 1, y + 2, frame[2]); img.px(x + 3, y + 2, frame[2])
    if box_:
        for xx in range(x - 1, x + 6):
            img.px(xx, y + 5, DWOOD[2])
        for xx in range(x, x + 5):
            img.px(xx, y + 4, (220, 70, 90, 255) if xx % 2 else (90, 170, 70, 255))


def door_(img, x, y, h=10, R=DWOOD):
    for yy in range(y, y + h):
        for xx in range(x, x + 6):
            edge = xx in (x, x + 5) or yy == y
            img.px(xx, yy, R[1] if edge else (R[3] if xx < x + 3 else R[2]))
    img.px(x + 4, y + h // 2, GOLD[4])
    for xx in range(x - 1, x + 7):
        img.px(xx, y + h, STONE[3])


HOUSE = {   # ad: (duvar malzemesi, duvar rampası, çatı rampası, çatı tipi, kar, ayaklı)
    "vh_wood": ("plank", ramp("#a0703f", n=6, spread=0.44), ramp("#b8483a", n=6, spread=0.44), "tile", False, False),
    "vh_stone": ("stone", ramp("#9a989a", n=6, spread=0.46), ramp("#b8483a", n=6, spread=0.44), "tile", False, False),
    "vh_cabin": ("log", ramp("#8a5a34", n=6, spread=0.44), ramp("#6a4a30", n=6, spread=0.40), "tile", True, False),
    "vh_farm": ("plank", ramp("#a0703f", n=6, spread=0.44), ramp("#c8a858", n=6, spread=0.40), "thatch", False, False),
    "vh_autumn": ("plank", ramp("#9a6a40", n=6, spread=0.44), ramp("#d8782e", n=6, spread=0.44), "tile", False, False),
    "vh_ash": ("dark", ramp("#4a4448", n=6, spread=0.40), ramp("#3a3438", n=6, spread=0.36), "flat", False, False),
    "vh_jungle": ("bamboo", ramp("#a8884a", n=6, spread=0.42), ramp("#4f8a3e", n=6, spread=0.44), "thatch", False, True),
    "vh_mountain": ("stone", ramp("#8e9098", n=6, spread=0.46), ramp("#4a6ab0", n=6, spread=0.42), "tile", True, False),
    "vh_oasis": ("adobe", ramp("#dcbf88", n=6, spread=0.34), ramp("#c8a670", n=6, spread=0.34), "flat", False, False),
    "vh_stilt": ("plank", ramp("#8a6a44", n=6, spread=0.44), ramp("#c0a060", n=6, spread=0.40), "thatch", False, True),
}


def house(name, level2=False):
    base = name[:-2] if name.endswith("_2") else name
    img = new(name)
    w, h = img.w, img.h
    rng = np.random.default_rng(sum(map(ord, name)))
    if base == "vh_glow":
        return glow_house(name)
    mat, WR, RR, rk, snow, stilt = HOUSE[base]
    ground_shadow(img, w / 2, h - 2, w * 0.46, 1.6)
    by = h - 3 - (6 if stilt else 0)
    wy0 = int(h * 0.48)
    if stilt:
        for x in (6, w // 2 - 1, w - 8):
            for y in range(by, h - 2):
                img.px(x, y, DWOOD[3]); img.px(x + 1, y, DWOOD[1])
        for x in range(w // 2 - 3, w // 2 + 3):             # merdiven
            for y in range(by + 1, h - 2, 2):
                img.px(x, y, WOOD[3])
    if rk == "flat":                                         # düz damlı: duvar yüksek, üstte dişli korkuluk
        wy0 = int(h * 0.3)
        wall_fill(img, 4, wy0, w - 5, by, mat, WR, rng)
        for x in range(3, w - 3):
            img.px(x, wy0 - 1, RR[4]); img.px(x, wy0 - 2, RR[3])
            if x % 4 < 2:
                img.px(x, wy0 - 3, RR[4]); img.px(x, wy0 - 4, RR[5] if x < w / 2 else RR[3])
    else:
        wall_fill(img, 5, wy0, w - 6, by, mat, WR, rng)
        roof_fill(img, 1, w - 2, 3, wy0 - 1, RR, rk, rng, snow=snow)
    door_(img, w // 2 - 3, by - 10)
    for wx in (10, w - 15):
        window(img, wx, wy0 + 4 if rk != "flat" else wy0 + 6, lit=True, box_=level2)
    if level2 or base in ("vh_cabin", "vh_mountain"):         # baca
        cx = w - 13
        for y in range(1, 9):
            for x in range(cx, cx + 4):
                img.px(x, y, BRICK[3] if x < cx + 2 else BRICK[2])
        img.px(cx, 0, (180, 180, 190, 160)); img.px(cx + 2, 0, (200, 200, 210, 120))
    if base == "vh_ash":                                     # kor damarları
        for _ in range(4):
            x, y = int(rng.integers(6, w - 6)), int(rng.integers(wy0 + 2, by - 2))
            img.px(x, y, FIRE[2]); img.px(x + 1, y, FIRE[3])
    if level2:                                               # flama
        for y in range(4, 12):
            img.px(3, y, DWOOD[3])
        for y in range(4, 8):
            for x in range(4, 8):
                img.px(x, y, CLOTH_R[3] if y < 6 else CLOTH_R[2])
    return finish(img)


def glow_house(name):
    """Işıltılı orman: dev mantar şapkalı yuvarlak ev."""
    img = new(name)
    w, h = img.w, img.h
    rng = np.random.default_rng(5)
    ground_shadow(img, w / 2, h - 2, w * 0.4, 1.6)
    ST = ramp("#e2dccc", n=6, spread=0.34)
    for y in range(int(h * 0.45), h - 3):
        for x in range(10, w - 10):
            img.px(x, y, ST[4] if x < 14 else ST[3] if x < w - 14 else ST[2])
    C = ramp("#4a9ad8", n=6, spread=0.48)
    for y in range(2, int(h * 0.5)):
        f = (y - 2) / (h * 0.5 - 2)
        half = (w / 2 - 1) * np.sqrt(max(0.05, 1 - (1 - f) ** 2))
        for x in range(int(w / 2 - half), int(w / 2 + half) + 1):
            lit = -(x - w / 2) / max(1, half) * 0.6 + (0.5 - f) * 0.9
            img.px(x, y, C[max(0, min(5, int(round((lit + 1) / 2 * 5))))])
    for _ in range(8):
        x, y = int(w / 2 + rng.integers(-16, 16)), int(rng.integers(5, int(h * 0.42)))
        if img.a[y, x, 3]:
            img.px(x, y, (220, 250, 255, 255)); img.px(x + 1, y, (170, 230, 255, 255))
    door_(img, w // 2 - 3, h - 13, R=ramp("#6a8aa8", n=6))
    window(img, 14, int(h * 0.55), True); window(img, w - 19, int(h * 0.55), True)
    return finish(img)


# ------------------------------------------------------------------ köy yapıları
def barn(name):
    img = new(name)
    w, h = img.w, img.h
    rng = np.random.default_rng(3)
    stone = "stone" in name
    WR = ramp("#9a989a", n=6, spread=0.46) if stone else ramp("#b04a3a", n=6, spread=0.44)
    ground_shadow(img, w / 2, h - 2, w * 0.46, 1.6)
    wall_fill(img, 3, int(h * 0.42), w - 4, h - 3, "stone" if stone else "plank", WR, rng)
    roof_fill(img, 0, w - 1, 2, int(h * 0.42) - 1, ramp("#6a4a30", n=6, spread=0.4), "tile", rng)
    x0, x1, y0 = w // 2 - 8, w // 2 + 7, h - 17               # büyük çift kanat kapı + X
    for y in range(y0, h - 3):
        for x in range(x0, x1 + 1):
            img.px(x, y, WOOD[3] if x < w // 2 else WOOD[2])
    for k in range(x1 - x0):
        img.px(x0 + k, y0 + int(k * (h - 3 - y0) / (x1 - x0)), LINEN[2])
        img.px(x1 - k, y0 + int(k * (h - 3 - y0) / (x1 - x0)), LINEN[2])
    for y in range(y0, h - 3):
        img.px(x0, y, LINEN[3]); img.px(x1, y, LINEN[2]); img.px(w // 2, y, LINEN[1])
    for x in range(x0, x1 + 1):
        img.px(x, y0, LINEN[3])
    window(img, w // 2 - 2, int(h * 0.42) - 9, lit=False)
    return finish(img)


def tower(name):
    img = new(name)
    w, h = img.w, img.h
    stone = "stone" in name
    rng = np.random.default_rng(4)
    ground_shadow(img, w / 2, h - 2, w * 0.4, 1.6)
    if stone:
        wall_fill(img, 7, 20, w - 8, h - 3, "stone", ramp("#9a989a", n=6, spread=0.46), rng)
        window(img, w // 2 - 2, 30, lit=True)
        door_(img, w // 2 - 3, h - 13)
    else:
        for x in (7, w - 9):                                  # kafes ayaklar
            for y in range(20, h - 2):
                img.px(x, y, DWOOD[3]); img.px(x + 1, y, DWOOD[2])
        for k in range(20, h - 4, 8):
            for t in range(w - 16):
                img.px(8 + t, k + int(t * 8 / (w - 16)), DWOOD[2])
                img.px(w - 9 - t, k + int(t * 8 / (w - 16)), DWOOD[2])
    box(img, 3, 14, w - 4, 21, 3, WOOD, planks="v")          # gözetleme platformu
    for x in (4, w - 5):
        for y in range(6, 14):
            img.px(x, y, DWOOD[3])
    roof_fill(img, 1, w - 2, 0, 6, ramp("#b8483a", n=6, spread=0.44), "tile", rng)
    return finish(img)


STALL_COL = {"v_stall_wood": ((200, 60, 50), (245, 238, 225)), "v_stall_oasis": ((60, 130, 200), (245, 236, 210)),
             "v_stall_ash": ((90, 80, 90), (220, 120, 60)), "v_stall_glow": ((60, 140, 210), (180, 240, 255)),
             "v_stall_mushroom": ((150, 80, 170), (240, 220, 240))}


def stall(name):
    img = new(name)
    w, h = img.w, img.h
    c1, c2 = STALL_COL[name]
    ground_shadow(img, w / 2, h - 2, w * 0.46, 1.4)
    box(img, 2, h - 13, w - 3, h - 3, 4, WOOD, planks="v")
    rng = np.random.default_rng(6)
    for x in range(4, w - 4, 3):                               # mallar
        c = [(220, 60, 50), (240, 170, 50), (90, 170, 70), (200, 140, 220)][int(rng.integers(4))]
        img.px(x, h - 14, c + (255,)); img.px(x + 1, h - 14, tuple(int(v * .75) for v in c) + (255,))
        img.px(x, h - 15, tuple(min(255, v + 50) for v in c) + (255,))
    for x in (3, w - 4):
        for y in range(6, h - 13):
            img.px(x, y, DWOOD[3])
    for y in range(2, 8):                                      # çizgili tente
        for x in range(1, w - 1):
            stripe = (x // 4) % 2
            col = c1 if stripe else c2
            img.px(x, y, tuple(int(v * (1.0 if y < 5 else 0.85)) for v in col) + (255,))
    for x in range(1, w - 1, 4):
        img.px(x, 8, c1 + (255,)); img.px(x + 1, 8, c1 + (255,))
    return finish(img)


def well(name):
    img = new(name)
    w, h = img.w, img.h
    oasis = "oasis" in name
    S = ramp("#d0b080", n=6, spread=0.38) if oasis else STONE
    ground_shadow(img, w / 2, h - 2, w * 0.46, 1.6)
    img.ellipse(w / 2, h - 8, w / 2 - 2, 6, S[2])
    img.ellipse(w / 2, h - 9, w / 2 - 2, 5, S[4])
    img.ellipse(w / 2, h - 9, w / 2 - 5, 3, (50, 110, 170, 255))
    img.ellipse(w / 2 - 2, h - 10, w / 2 - 9, 1.2, (120, 190, 240, 255))
    if not oasis:
        for x in (4, w - 5):
            for y in range(6, h - 9):
                img.px(x, y, DWOOD[3])
        for x in range(4, w - 4):
            img.px(x, 9, DWOOD[2])
        roof_fill(img, 1, w - 2, 1, 6, ramp("#b8483a", n=6, spread=0.44), "tile", np.random.default_rng(1))
        for y in range(10, 15):
            img.px(w // 2, y, LINEN[2])
        img.px(w // 2 - 1, 15, WOOD[3]); img.px(w // 2, 15, WOOD[3]); img.px(w // 2 + 1, 15, WOOD[2])
    else:
        for x in range(3, w - 3, 5):
            img.px(x, h - 14, (90, 170, 80, 255)); img.px(x + 1, h - 15, (110, 190, 90, 255))
    return finish(img)


def totem(name):
    img = new(name)
    w, h = img.w, img.h
    glow = "glow" in name
    ground_shadow(img, w / 2, h - 2, w * 0.4, 1.2)
    if glow:
        for y in range(10, h - 2):
            img.px(w // 2, y, (200, 200, 190, 255)); img.px(w // 2 + 1, y, (170, 170, 160, 255))
        img.ellipse(w / 2 + .5, 6, w / 2 - 1, 5, (90, 190, 240, 255))
        img.ellipse(w / 2 - 1, 5, w / 2 - 4, 3, (170, 235, 255, 255))
        for dx in (-5, 0, 5):
            img.px(int(w / 2 + dx), 3, (240, 255, 255, 255))
        return finish(img)
    cols = [ramp("#b8483a", n=5), ramp("#3f8a5a", n=5), ramp("#d8a838", n=5), ramp("#4a6ab0", n=5)]
    for i, y0 in enumerate(range(2, h - 3, 7)):
        C = cols[i % 4]
        for y in range(y0, min(h - 3, y0 + 7)):
            for x in range(3, w - 3):
                img.px(x, y, C[3] if x < w / 2 else C[2])
        img.px(5, y0 + 2, (250, 250, 240, 255)); img.px(w - 6, y0 + 2, (250, 250, 240, 255))
        for x in range(5, w - 5):
            img.px(x, y0 + 5, C[0])
    for x in range(0, w):
        img.px(x, 4, WOOD[3]) if x < 3 or x > w - 4 else None
    return finish(img)


def banner(name):
    img = new(name)
    w, h = img.w, img.h
    col = {"v_banner": CLOTH_R, "v_banner_ash": ramp("#5a5458", n=5), "v_banner_glow": ramp("#4a9ad8", n=5)}[name]
    for y in range(1, h - 2):
        img.px(2, y, DWOOD[3]); img.px(3, y, DWOOD[2])
    for y in range(3, 18):
        for x in range(4, w - 1):
            if y < 15 or (x - 4) % 4 in (0, 1, 2) and y < 15 + (1 if (x - 4) % 4 == 1 else 0):
                img.px(x, y, col[3] if x < 7 else col[2])
    img.px(7, 8, GOLD[4]); img.px(8, 8, GOLD[3]); img.px(7, 9, GOLD[3]); img.px(8, 9, GOLD[2])
    for x in range(0, 6):
        img.px(x, h - 2, STONE[3])
    return finish(img)


def brazier(name):
    img = new(name)
    w, h = img.w, img.h
    for y in range(10, h - 2):
        img.px(w // 2 - 1, y, IRON[3]); img.px(w // 2, y, IRON[2])
    for x in range(3, w - 3):
        img.px(x, h - 2, IRON[2])
    for y in range(8, 12):
        for x in range(3, w - 3):
            img.px(x, y, IRON[3] if y == 8 else IRON[2])
    fire(img, w / 2, 8, 7, np.random.default_rng(2))
    return finish(img)


def board(name):
    img = new(name)
    w, h = img.w, img.h
    for x in (3, w - 4):
        for y in range(4, h - 2):
            img.px(x, y, DWOOD[3])
    box(img, 1, 3, w - 2, 15, 1, WOOD, planks=None)
    for (x, y) in ((4, 6), (10, 5), (6, 10), (11, 10)):
        for yy in range(y, y + 4):
            for xx in range(x, x + 4):
                img.px(xx, yy, LINEN[3] if yy == y else LINEN[2])
        img.px(x + 1, y, (200, 50, 50, 255))
    return finish(img)


def vcrop(name):
    img = new(name)
    w, h = img.w, img.h
    soil = ramp("#5e4430" if "ash" not in name else "#3e3638", n=6)
    leaf = ramp({"v_crop": "#5a9a40", "v_crop_ash": "#8a7a40", "v_crop_glow": "#3ab8b8"}[name], n=6, spread=0.46)
    for y in range(h - 6, h - 1):
        for x in range(1, w - 1):
            img.px(x, y, soil[2 if y % 2 else 3])
    for x in range(2, w - 2, 3):
        for y in range(h - 11, h - 5):
            img.px(x, y, leaf[2 if y > h - 8 else 4])
        img.px(x - 1, h - 9, leaf[3]); img.px(x + 1, h - 10, leaf[4])
    return finish(img)


def vfence(name):
    img = new(name)
    w, h = img.w, img.h
    if "stone" in name:
        rng = np.random.default_rng(1)
        wall_fill(img, 0, 6, w - 1, h - 3, "stone", ramp("#9a989a", n=6, spread=0.46), rng)
        for x in range(0, w):
            img.px(x, 5, STONE[5])
    else:
        for x in (2, w - 3):
            for y in range(3, h - 2):
                img.px(x, y, WOOD[4] if x == 2 else WOOD[3]); img.px(x + 1, y, WOOD[2])
        for y in (7, 13):
            for x in range(0, w):
                img.px(x, y, WOOD[4]); img.px(x, y + 1, WOOD[2])
    return finish(img)


# ------------------------------------------------------------------ mağara ve doğal yapılar
ENT = {"cave_entrance": None, "cave_entrance_forest": "#4f9440", "cave_entrance_mushroom": "mush",
       "cave_entrance_sand": "#dcc187", "cave_entrance_snow": "snow", "cave_entrance_swamp": "#5f7f3e",
       "cave_entrance_volcanic": "lava"}


def cave_entrance(name):
    img = new(name)
    w, h = img.w, img.h
    rng = np.random.default_rng(sum(map(ord, name)))
    R = STONE if name != "cave_entrance_volcanic" else ramp("#4a4046", n=6, spread=0.4)
    if name == "cave_entrance_sand":
        R = ramp("#c8a670", n=6, spread=0.42)
    ground_shadow(img, w / 2, h - 2, w * 0.46, 1.4)
    blobs = clamp_blobs([(w * 0.22, h * 0.6, h * 0.36), (w * 0.5, h * 0.42, h * 0.45), (w * 0.78, h * 0.6, h * 0.36)],
                        w, h - 1)
    canopy(img, blobs, R, rng, highlight=False)
    for y in range(int(h * 0.45), h - 2):                    # karanlık ağız (kemer)
        f = (y - h * 0.45) / (h * 0.55)
        half = 6.5 * np.sqrt(max(0, min(1, f * 1.6)))
        for x in range(int(w / 2 - half), int(w / 2 + half) + 1):
            img.px(x, y, (18, 14, 16, 255) if f > 0.25 else (40, 34, 36, 255))
    top = ENT[name]
    if top == "snow":
        for x in range(w):
            col = np.nonzero(img.a[:, x, 3] > 0)[0]
            if len(col):
                img.px(x, col.min(), (248, 251, 255, 255)); img.px(x, col.min() + 1, (220, 232, 246, 255))
    elif top == "lava":
        for x in range(int(w / 2 - 5), int(w / 2 + 6)):
            img.px(x, h - 3, FIRE[2]); img.px(x, h - 4, FIRE[1])
    elif top == "mush":
        for (x, c) in ((6, (200, 60, 60)), (w - 7, (150, 80, 180))):
            img.ellipse(x, 6, 2.6, 1.8, c + (255,)); img.px(x - 1, 5, (250, 250, 250, 255))
            img.px(x, 8, (230, 220, 210, 255)); img.px(x, 9, (230, 220, 210, 255))
    elif top:
        L = ramp(top, n=6, spread=0.44)
        for x in range(w):
            col = np.nonzero(img.a[:, x, 3] > 0)[0]
            if len(col) and rng.random() < 0.8:
                img.px(x, col.min(), L[4]); img.px(x, col.min() + 1, L[3] if rng.random() < .6 else L[2])
    return finish(img)


def cave_hole(name):
    img = new(name)
    w, h = img.w, img.h
    img.ellipse(w / 2, h / 2, w / 2 - 1, h / 2 - 1, STONE[2])
    img.ellipse(w / 2, h / 2 - 1, w / 2 - 2, h / 2 - 2.5, STONE[4])
    img.ellipse(w / 2, h / 2 + 0.5, w / 2 - 4, h / 2 - 3.5, (20, 16, 18, 255))
    return finish(img)


def cave_up(name):
    img = new(name)
    w, h = img.w, img.h
    for x in (3, w - 4):
        for y in range(0, h - 1):
            img.px(x, y, WOOD[4] if x == 3 else WOOD[2])
    for y in range(2, h - 1, 4):
        for x in range(3, w - 3):
            img.px(x, y, WOOD[3]); img.px(x, y + 1, DWOOD[1])
    for y in range(0, 6):
        for x in range(0, w):
            if img.a[y, x, 3] == 0:
                img.px(x, y, (250, 240, 200, 60 + y * 10))
    return finish(img)


def crystal(name, hexc, n=3, rock=True):
    img = new(name)
    w, h = img.w, img.h
    rng = np.random.default_rng(sum(map(ord, name)))
    C = ramp(hexc, n=6, spread=0.5)
    ground_shadow(img, w / 2, h - 2, w * 0.42, 1.3)
    if rock:
        canopy(img, clamp_blobs([(w * 0.5, h - 4, min(w, h) * 0.22)], w, h - 1), STONE, rng, highlight=False)
    xs = np.linspace(w * 0.25, w * 0.75, n)
    for i, x in enumerate(xs):
        hh = int(h * (0.55 + 0.35 * (1 - abs(i - (n - 1) / 2) / max(1, n / 2))))
        wd = max(2, w // 8)
        for y in range(h - 3 - hh, h - 3):
            f = (y - (h - 3 - hh)) / hh
            half = wd * min(1, f * 3)
            for xx in range(int(x - half), int(x + half) + 1):
                img.px(xx, y, C[5] if xx < x - half * 0.3 else C[3] if xx < x + half * 0.4 else C[1])
        img.px(int(x), h - 3 - hh, C[5])
    return finish(img)


def pillar(name, broken=False):
    img = new(name)
    w, h = img.w, img.h
    S = ramp("#a89c80", n=6, spread=0.42)
    ground_shadow(img, w / 2, h - 2, w * 0.45, 1.3)
    top = 6 if not broken else 10
    for y in range(top, h - 4):
        for x in range(3, w - 3):
            k = 4 if x < 5 else 3 if x < w - 5 else 2
            if (x - 3) % 3 == 2:
                k -= 1
            img.px(x, y, S[k])
    for y in (h - 4, h - 3):
        for x in range(1, w - 1):
            img.px(x, y, S[4] if y == h - 4 else S[2])
    for y in (top - 2, top - 1):
        for x in range(1, w - 1):
            img.px(x, y, S[5] if y == top - 2 else S[3])
    img.px(5, h // 2, (90, 130, 70, 255)); img.px(6, h // 2 + 1, (90, 130, 70, 255))
    return finish(img)


def statue(name):
    img = new(name)
    w, h = img.w, img.h
    S = ramp("#9a9488", n=6, spread=0.44)
    ground_shadow(img, w / 2, h - 2, w * 0.45, 1.3)
    box(img, 1, h - 8, w - 2, h - 3, 2, S, planks=None)
    img.ellipse(w / 2, 6, 3.2, 3.5, S[4])                        # baş
    for y in range(10, h - 8):                                   # gövde
        half = 4 if y < 18 else 3
        for x in range(int(w / 2 - half), int(w / 2 + half) + 1):
            img.px(x, y, S[4] if x < w / 2 - 1 else S[3] if x < w / 2 + 2 else S[2])
    img.px(int(w / 2) - 1, 6, S[1]); img.px(int(w / 2) + 1, 6, S[1])
    img.px(int(w / 2) + 2, 2, S[2]); img.px(int(w / 2) + 3, 3, (0, 0, 0, 0))   # kırık
    return finish(img)


def altar(name):
    img = new(name)
    w, h = img.w, img.h
    S = ramp("#7a7480", n=6, spread=0.44)
    ground_shadow(img, w / 2, h - 2, w * 0.46, 1.4)
    box(img, 2, h - 12, w - 3, h - 3, 4, S, planks=None)
    box(img, 6, h - 20, w - 7, h - 12, 3, S, planks=None)
    for y in range(3, h - 20):                                   # golem çekirdeği taşı
        for x in range(w // 2 - 3, w // 2 + 3):
            img.px(x, y, (90, 200, 220, 255) if (x + y) % 3 else (160, 240, 250, 255))
    img.px(w // 2 - 1, 4, (255, 255, 255, 255))
    return finish(img)


def shrine(name):
    img = new(name)
    w, h = img.w, img.h
    S = ramp("#6a5a5e", n=6, spread=0.44)
    ground_shadow(img, w / 2, h - 2, w * 0.46, 1.4)
    for y in range(14, h - 3):
        for x in range(4, w - 4):
            img.px(x, y, S[4] if x < 7 else S[3] if x < w - 7 else S[2])
    for x in range(2, w - 2):
        img.px(x, 13, S[5]); img.px(x, 14, S[3])
    fire(img, w / 2, 12, 11, np.random.default_rng(9))
    for y in range(20, 26):
        img.px(w // 2, y, FIRE[2])
    return finish(img)


def spider_nest(name):
    img = new(name)
    w, h = img.w, img.h
    W_ = ramp("#d8d8dc", n=6, spread=0.3)
    ground_shadow(img, w / 2, h - 2, w * 0.46, 1.4)
    img.ellipse(w / 2, h * 0.6, w / 2 - 1, h * 0.38, W_[2])
    img.ellipse(w / 2 - 2, h * 0.52, w / 2 - 5, h * 0.26, W_[3])
    for a in np.linspace(np.pi, 2 * np.pi, 7):
        for r in np.arange(2, w / 2 - 1, 0.5):
            img.px(int(w / 2 + np.cos(a) * r), int(h * 0.6 + np.sin(a) * r * 0.8), W_[5])
    img.ellipse(w / 2, h * 0.7, 4, 2.5, (30, 24, 28, 255))
    for (x, y) in ((8, 12), (w - 10, 10), (w // 2, 6)):
        img.px(x, y, (240, 236, 220, 255)); img.px(x + 1, y, (220, 216, 200, 255))
    return finish(img)


def pile(name, hexc, items=12, glint=None):
    img = new(name)
    w, h = img.w, img.h
    rng = np.random.default_rng(sum(map(ord, name)))
    R = ramp(hexc, n=6, spread=0.44)
    canopy(img, clamp_blobs([(w * 0.35, h * 0.62, h * 0.38), (w * 0.62, h * 0.55, h * 0.45), (w * 0.8, h * 0.7, h * 0.3)],
                            w, h), R, rng)
    if glint:
        for _ in range(3):
            x, y = int(rng.integers(3, w - 3)), int(rng.integers(2, h - 3))
            if img.a[y, x, 3]:
                img.px(x, y, glint)
    return img


def dig_site(name, layer):
    img = new(name)
    w, h = img.w, img.h
    D = ramp("#7a5838", n=6, spread=0.4)
    img.ellipse(w / 2, h / 2 + 1, w / 2 - 1, h / 2 - 2, D[3])
    img.ellipse(w / 2, h / 2 + 1, w / 2 - 3 - layer, h / 2 - 3.5 - layer * 0.6, D[1 if layer else 2])
    if layer:
        img.ellipse(w / 2, h / 2 + 1.5, w / 2 - 6 - layer, h / 2 - 5 - layer * 0.3, (40, 28, 20, 255))
    for x in range(2, w - 2, 4):
        img.px(x, 2, D[4])
    img.px(w - 4, 3, (200, 200, 210, 255)); img.px(w - 5, 4, DWOOD[3]); img.px(w - 6, 5, DWOOD[3])
    return finish(img)


def fallen_log(name):
    img = new(name)
    w, h = img.w, img.h
    ground_shadow(img, w / 2, h - 2, w * 0.46, 1.3)
    B = ramp("#7a5533", n=6, spread=0.42)
    for y in range(3, h - 3):
        for x in range(2, w - 4):
            img.px(x, y, B[4] if y < 5 else B[3] if y < h - 6 else B[1])
    img.ellipse(w - 4, (h - 1) / 2, 3, (h - 6) / 2, (210, 170, 120, 255))
    img.ellipse(w - 4, (h - 1) / 2, 1.5, (h - 6) / 4, (170, 130, 86, 255))
    for x in range(4, w - 8, 5):
        img.px(x, 6, B[1]); img.px(x + 1, 7, B[1])
    img.px(8, 2, (90, 150, 70, 255)); img.px(9, 2, (110, 170, 80, 255))
    return finish(img)


def small(name, kind):
    img = new(name)
    w, h = img.w, img.h
    if kind == "coconut":
        img.ellipse(w / 2 - 1, h / 2 + .5, 3, 3, (120, 80, 50, 255)); img.ellipse(w / 2 + 2, h / 2 + 1, 2.4, 2.4, (100, 66, 40, 255))
        img.px(int(w / 2) - 2, int(h / 2) - 1, (160, 120, 80, 255))
    elif kind == "carcass":
        img.ellipse(w / 2, h / 2 + 1, w / 2 - 2, h / 2 - 2, (150, 60, 50, 255))
        for x in range(4, w - 4, 2):
            img.px(x, h // 2, (236, 226, 210, 255))
    elif kind == "beetle":
        img.ellipse(w / 2, h / 2 + 1, w / 2 - 3, h / 2 - 2, METAL[2])
        img.ellipse(w / 2 - 1, h / 2, w / 2 - 6, h / 2 - 4, METAL[4])
        for x in (4, 8, 12):
            img.px(x, h - 3, IRON[1]); img.px(x + 1, h - 2, IRON[1])
        img.px(w // 2 + 3, 3, GOLD[3]); img.px(w // 2 + 4, 2, (60, 60, 60, 255))
    elif kind == "poison":
        L = ramp("#6a8a3a", n=6, spread=0.46)
        for i, ang in enumerate(np.linspace(-2.6, -0.5, 5)):
            for t in np.linspace(0, 1, 10):
                img.px(int(w / 2 + np.cos(ang) * (w * 0.45) * t), int(h - 2 + np.sin(ang) * (h * 0.8) * t), L[3 if t > .5 else 2])
        for (x, y) in ((4, 4), (w - 5, 5), (w // 2, 2)):
            img.px(x, y, (170, 80, 200, 255)); img.px(x + 1, y, (130, 60, 170, 255))
    return finish(img)


ALL = {}
for _n in list(HOUSE) + ["vh_glow"]:
    ALL[_n] = (lambda n=_n: house(n))
for _n in ("vh_wood_2", "vh_stone_2", "vh_cabin_2"):
    ALL[_n] = (lambda n=_n: house(n, level2=True))
ALL.update({
    "v_barn_wood": lambda: barn("v_barn_wood"), "v_barn_stone": lambda: barn("v_barn_stone"),
    "v_tower_wood": lambda: tower("v_tower_wood"), "v_tower_stone": lambda: tower("v_tower_stone"),
    "v_well": lambda: well("v_well"), "v_oasis_well": lambda: well("v_oasis_well"),
    "v_totem": lambda: totem("v_totem"), "v_glowtotem": lambda: totem("v_glowtotem"),
    "v_brazier": lambda: brazier("v_brazier"), "v_board": lambda: board("v_board"),
    "v_fence_wood": lambda: vfence("v_fence_wood"), "v_fence_stone": lambda: vfence("v_fence_stone"),
})
for _n in STALL_COL:
    ALL[_n] = (lambda n=_n: stall(n))
for _n in ("v_banner", "v_banner_ash", "v_banner_glow"):
    ALL[_n] = (lambda n=_n: banner(n))
for _n in ("v_crop", "v_crop_ash", "v_crop_glow"):
    ALL[_n] = (lambda n=_n: vcrop(n))
for _n in ENT:
    ALL[_n] = (lambda n=_n: cave_entrance(n))
ALL.update({
    "cave_hole": lambda: cave_hole("cave_hole"), "cave_up": lambda: cave_up("cave_up"),
    "crystal_cluster": lambda: crystal("crystal_cluster", "#7ab8f0", 4), "crystal_rock": lambda: crystal("crystal_rock", "#a07ae0", 3),
    "ice_crystal": lambda: crystal("ice_crystal", "#a8e0f8", 2, rock=False), "ice_pillar": lambda: crystal("ice_pillar", "#b0e4fa", 1, rock=False),
    "stalagmite": lambda: crystal("stalagmite", "#8a8478", 1, rock=False),
    "desert_rock": lambda: rock_shape("desert_rock", 61, R=ramp("#c8a670", n=6, spread=0.46)),
    "meteor_rock": lambda: rock_shape("meteor_rock", 62, R=ramp("#5a4a52", n=6, spread=0.44)),
    "mineral_rock": lambda: rock_shape("mineral_rock", 63, R=ramp("#8a8e9a", n=6, spread=0.5)),
    "obsidian_rock": lambda: rock_shape("obsidian_rock", 64, R=ramp("#3e3448", n=6, spread=0.42)),
    "ancient_pillar": lambda: pillar("ancient_pillar"), "ruin_statue": lambda: statue("ruin_statue"),
    "golem_altar": lambda: altar("golem_altar"), "fire_shrine": lambda: shrine("fire_shrine"),
    "spider_nest": lambda: spider_nest("spider_nest"),
    "artifact_pile": lambda: pile("artifact_pile", "#9a7a56", glint=(250, 220, 120, 255)),
    "ash_pile": lambda: pile("ash_pile", "#6a6466", glint=(240, 120, 50, 255)),
    "clay_deposit": lambda: pile("clay_deposit", "#b0704a"),
    "dig_site": lambda: dig_site("dig_site", 0), "dig_site_1": lambda: dig_site("dig_site_1", 1),
    "dig_site_2": lambda: dig_site("dig_site_2", 2), "fallen_log": lambda: fallen_log("fallen_log"),
    "coconut": lambda: small("coconut", "coconut"), "carcass": lambda: small("carcass", "carcass"),
    "clockwork_beetle_broken": lambda: small("clockwork_beetle_broken", "beetle"),
    "poison_plant": lambda: small("poison_plant", "poison"),
    "toxic_shroom": lambda: mushroom("toxic_shroom", "#6aa830", 70),
})


def main(only=None):
    n = 0
    for name, fn in ALL.items():
        if only and name not in only:
            continue
        fn().to_pil().save(os.path.join(OUT, name + ".png"))
        n += 1
    print("%d köy/mağara/dekor görseli çizildi" % n)


if __name__ == "__main__":
    main(sys.argv[1:] or None)
