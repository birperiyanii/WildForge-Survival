"""v1.0.0.1 Karakter ekranı için yeni karakter katmanları (gri tonlu, oyunda seçilen renkle boyanır).

Üretilenler (assets/sprites):
- pc_hair_messy_<yön> (Dağınık), pc_hair_braid_<yön> (Örgülü)
- pc_beard_<stil>_<yön>: stubble, short, full, mustache (yukarı yön boş)
- pc_eyet_<tip>_<yön>: calm, sharp, happy (göz kapağı/kaş katmanı, sabit koyu renk; yukarı yön boş)
- pc_pants_shorts_<yön>_<kare> + pc_legs_<yön>_<kare> (şort: üst kısım kumaş, bacaklar ten rengi)
- icon_explorer_compass (Kâşif Pusulası, 16×16)
Doku paketleri tools/make_style_packs.py ile yeniden üretilir."""
import os

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPR = os.path.join(ROOT, "assets", "sprites")
DIRS = ("down", "up", "left", "right")
L, M, D = 236, 168, 96                     # açık / orta / koyu gri (boyanınca saç tonları)
LID = (62, 40, 30)


def load(n):
    return np.array(Image.open(os.path.join(SPR, n + ".png")).convert("RGBA"))


def save(a, n):
    Image.fromarray(a.astype(np.uint8), "RGBA").save(os.path.join(SPR, n + ".png"))


def blank():
    return np.zeros((24, 16, 4), np.uint8)


def put(a, x, y, v, alpha=255):
    if 0 <= x < 16 and 0 <= y < 24:
        a[y, x] = (v, v, v, alpha) if isinstance(v, int) else (v[0], v[1], v[2], alpha)


def mirror(a):
    return a[:, ::-1].copy()


def pix(n):
    a = load(n)
    ys, xs = np.nonzero(a[..., 3])
    return list(zip(xs.tolist(), ys.tolist()))


# ---------------------------------------------------------------- saç
def hair_messy(d):
    a = load("pc_hair_short_%s" % d)
    ys, xs = np.nonzero(a[..., 3])
    top, bot = ys.min(), ys.max()
    whites = set(pix("pc_eyew_%s" % d)) if d != "up" else set()
    for x in range(xs.min(), xs.max() + 1):
        col = ys[xs == x]
        if not len(col):
            continue
        if x % 3 == 1:                                   # üstte dağınık tutamlar
            put(a, x, col.min() - 1, M)
        if x % 3 == 2 and (x, bot + 1) not in whites:    # alında düşen perçemler
            put(a, x, col.max() + 1, D if d != "up" else M)
    return a


def hair_braid(d):
    a = load("pc_hair_short_%s" % d)
    ys, xs = np.nonzero(a[..., 3])
    bot = ys.max()
    if d == "down":
        cx = xs.min() - 0                                # yandan omuza inen örgü
        rng = range(bot, bot + 8)
    elif d == "up":
        cx = (xs.min() + xs.max()) // 2                  # sırtta ortadan
        rng = range(bot, bot + 9)
    elif d == "right":
        cx = xs.min()                                    # başın arkasında
        rng = range(bot - 1, bot + 8)
    else:
        cx = xs.max() - 1
        rng = range(bot - 1, bot + 8)
    for i, y in enumerate(rng):
        put(a, cx, y, L if i % 2 == 0 else M)
        put(a, cx + 1, y, M if i % 2 == 0 else D)
    put(a, cx, rng[-1] + 1, D)                           # örgü bağı
    put(a, cx + 1, rng[-1] + 1, D)
    return a


# ---------------------------------------------------------------- sakal
BEARD_DOWN = {
    "stubble": [(5, 10, M, 120), (7, 10, M, 120), (10, 10, M, 120), (6, 11, M, 120), (9, 11, M, 120),
                (4, 9, M, 90), (11, 9, M, 90)],
    "short": [(4, 10, M, 255), (5, 10, M, 255), (6, 10, L, 255), (7, 10, M, 255), (9, 10, M, 255),
              (10, 10, L, 255), (11, 10, M, 255), (6, 11, M, 255), (7, 11, L, 255), (8, 11, M, 255),
              (9, 11, M, 255)],
    "full": [(3, 8, M, 255), (12, 8, M, 255), (3, 9, M, 255), (4, 9, L, 255), (11, 9, L, 255), (12, 9, M, 255),
             (4, 10, M, 255), (5, 10, L, 255), (6, 10, M, 255), (7, 10, L, 255), (9, 10, L, 255),
             (10, 10, M, 255), (11, 10, M, 255), (5, 11, M, 255), (6, 11, L, 255), (7, 11, M, 255),
             (8, 11, L, 255), (9, 11, M, 255), (10, 11, M, 255), (6, 12, D, 255), (7, 12, M, 255),
             (8, 12, M, 255), (9, 12, D, 255)],
    "mustache": [(7, 9, M, 255), (8, 9, L, 255), (9, 9, M, 255), (6, 10, D, 255), (10, 10, D, 255)],
}
BEARD_RIGHT = {
    "stubble": [(9, 10, M, 120), (11, 10, M, 120), (8, 11, M, 120), (7, 9, M, 90)],
    "short": [(8, 10, M, 255), (9, 10, L, 255), (10, 10, M, 255), (11, 10, M, 255), (7, 11, M, 255),
              (8, 11, L, 255), (9, 11, M, 255)],
    "full": [(6, 8, M, 255), (6, 9, M, 255), (7, 9, L, 255), (11, 9, M, 255), (12, 9, M, 255), (6, 10, M, 255),
             (7, 10, L, 255), (8, 10, M, 255), (9, 10, L, 255), (10, 10, M, 255), (11, 10, M, 255),
             (6, 11, M, 255), (7, 11, L, 255), (8, 11, M, 255), (9, 11, M, 255), (7, 12, D, 255),
             (8, 12, M, 255), (9, 12, D, 255)],
    "mustache": [(11, 9, M, 255), (12, 9, L, 255), (11, 10, D, 255)],
}


def beard(style, d):
    a = blank()
    if d == "up":
        return a
    src = BEARD_DOWN if d == "down" else BEARD_RIGHT
    for x, y, v, al in src[style]:
        put(a, x, y, v, al)
    return mirror(a) if d == "left" else a


# ---------------------------------------------------------------- göz tipi
def eye_type(t, d):
    a = blank()
    if d == "up":
        return a
    for (x, y) in pix("pc_eye_%s" % d):
        outer = -1 if (d == "down" and x < 8) or d == "left" else 1
        if t == "calm":                                  # yarı kapalı kapak: beyaz yerine kapak çizgisi
            put(a, x, y - 1, LID)
            put(a, x + outer, y - 1, LID, 180)
        elif t == "sharp":                               # dış köşede eğik kapak
            put(a, x + outer, y - 1, LID)
            put(a, x + outer, y, LID, 150)
        elif t == "happy":                               # ^ biçimli gülen göz
            put(a, x, y - 1, LID)
            put(a, x - 1, y, LID)
            put(a, x + 1, y, LID)
    return a


# ---------------------------------------------------------------- şort ve bacaklar
def shorts_and_legs(d, f):
    p = load("pc_pants_%s_%d" % (d, f))
    ys, xs = np.nonzero(p[..., 3])
    if not len(ys):
        return p, blank()
    y0, y1 = ys.min(), ys.max()
    sh = p.copy()
    sh[y0 + 2:] = 0                                      # kumaş: üst 2 sıra (+ paça kıvrımı)
    for x in set(xs.tolist()):
        if p[y0 + 1, x, 3]:
            put(sh, x, y0 + 2, D)
    legs = blank()
    for x, y in zip(xs.tolist(), ys.tolist()):
        if y >= y0 + 3:
            put(legs, x, y, 60 if y == y1 else L)        # en alt sıra: ayakkabı (koyu)
    return sh, legs


def compass_icon():
    a = np.zeros((16, 16, 4), np.uint8)
    cx = cy = 7.5
    for y in range(16):
        for x in range(16):
            r = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5
            if r <= 7.2:
                a[y, x] = (92, 60, 30, 255) if r > 6.0 else ((196, 150, 70, 255) if r > 5.0 else (236, 226, 196, 255))
    for i in range(4):                                   # kuzey (kırmızı) ve güney (gri) iğne
        a[3 + i, 7:9] = (200, 50, 40, 255)
        a[8 + i, 7:9] = (90, 96, 108, 255)
    a[7:9, 7:9] = (60, 40, 24, 255)
    a[1, 7:9] = (150, 110, 50, 255)                      # halka
    a[0, 7:9] = (110, 80, 40, 255)
    return a


def main():
    n = 0
    for d in DIRS:
        save(hair_messy(d), "pc_hair_messy_%s" % d)
        save(hair_braid(d), "pc_hair_braid_%s" % d)
        n += 2
        for st in ("stubble", "short", "full", "mustache"):
            save(beard(st, d), "pc_beard_%s_%s" % (st, d))
            n += 1
        for t in ("calm", "sharp", "happy"):
            save(eye_type(t, d), "pc_eyet_%s_%s" % (t, d))
            n += 1
        for f in range(3):
            sh, lg = shorts_and_legs(d, f)
            save(sh, "pc_pants_shorts_%s_%d" % (d, f))
            save(lg, "pc_legs_%s_%d" % (d, f))
            n += 2
    Image.fromarray(compass_icon(), "RGBA").save(os.path.join(SPR, "icon_explorer_compass.png"))
    print(n + 1, "görsel")


if __name__ == "__main__":
    main()
