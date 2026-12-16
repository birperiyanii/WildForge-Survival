"""'Doğal' paket yapıları: istasyonlar, mobilya, kapılar, duvar/zemin parçaları, raylar, araçlar, madenler.
3/4 bakış: üst yüz açık, ön yüz koyu; ışık sol üstten; 1 px sıcak koyu dış çizgi. Boyutlar klasikle aynı."""
import os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
from dogal_style import ramp, Img, OUTLINE

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "packs", "dogal")
CLASSIC = os.path.join(ROOT, "assets", "sprites")

WOOD = ramp("#a0703f", n=6, spread=0.44)
DWOOD = ramp("#70492b", n=6, spread=0.40)
METAL = ramp("#8f9aa8", n=6, spread=0.52, hue_dark=0.02)
IRON = ramp("#5a5e68", n=6, spread=0.42)
STONE = ramp("#8d8a86", n=6, spread=0.46)
BRICK = ramp("#a85a3e", n=6, spread=0.42)
GOLD = ramp("#d8a838", n=6, spread=0.44)
CLOTH_R = ramp("#b8403a", n=5, spread=0.42)
CLOTH_B = ramp("#4a6ab0", n=5, spread=0.42)
LINEN = ramp("#e8dcc4", n=5, spread=0.3)
GLASS = [(150, 200, 230, 150), (190, 230, 250, 170), (230, 248, 255, 200)]
FIRE = [(150, 40, 20, 255), (220, 80, 30, 255), (250, 150, 40, 255), (255, 214, 90, 255), (255, 246, 190, 255)]


def size_of(name):
    return Image.open(os.path.join(CLASSIC, name + ".png")).size


def new(name):
    w, h = size_of(name)
    return Img(w, h)


def shadow(img, x0, x1, y, rows=1):
    for yy in range(y, min(img.h, y + rows)):
        for x in range(x0, x1 + 1):
            if img.a[yy, x % img.w, 3] == 0:
                img.px(x, yy, (16, 24, 16, 80))


def box(img, x0, y0, x1, y1, top, R, planks="h", bands=None):
    """3/4 kutu: y0..y0+top-1 üst yüz (açık), sonrası ön yüz (koyu). planks: tahta çizgileri yönü."""
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if y < y0 + top:
                k = 4 if x < x0 + (x1 - x0) * 0.6 else 3
                if planks == "h" and (y - y0) % 3 == 2:
                    k -= 1
            else:
                k = 2 if x > x0 else 3
                if planks and (x - x0) % 4 == 3:
                    k = 1
                if y == y0 + top:
                    k = 1                                   # üst-ön kenar gölgesi
            img.px(x, y, R[k])
    for x in range(x0, x1 + 1):
        img.px(x, y0, R[5] if x < (x0 + x1) // 2 + 2 else R[4])   # ışık alan üst kenar
    if bands:
        for bx in bands:
            for y in range(y0, y1 + 1):
                img.px(bx, y, METAL[3] if y < y0 + top else METAL[2])


def table(img, x0, x1, ytop, yleg, R, thick=2, top_rows=3):
    for y in range(ytop, ytop + top_rows):
        for x in range(x0, x1 + 1):
            img.px(x, y, R[4] if (y - ytop) < top_rows - 1 or x < x0 + 2 else R[3])
    for x in range(x0, x1 + 1):
        img.px(x, ytop, R[5])
        for t in range(thick):
            img.px(x, ytop + top_rows + t, R[2] if t == 0 else R[1])
    for lx in (x0 + 1, x1 - 1):
        for y in range(ytop + top_rows + thick, yleg + 1):
            img.px(lx, y, R[2] if lx == x0 + 1 else R[1])
    shadow(img, x0 + 1, x1 - 1, yleg + 1)


def fire(img, cx, by, h, rng, frame=0):
    for y in range(by - h, by + 1):
        f = (by - y) / max(1, h)
        half = (1 - f) * h * 0.45 + 0.6
        for x in range(int(cx - half), int(cx + half) + 1):
            d = abs(x + 0.5 - cx) / max(0.5, half)
            k = int(round((1 - d) * 3 + (1 - f) * 1.2 + (rng.random() - .5) * 0.8 + (0.6 if frame else 0)))
            if f > 0.75 and rng.random() < 0.4:
                continue
            img.px(x, y, FIRE[max(0, min(4, k))])


def finish(img):
    img.outline(OUTLINE)
    return img


# ------------------------------------------------------------- istasyonlar (26x26) ve tezgâhlar
def bench_base(name, top_y=11):
    img = new(name)
    table(img, 2, img.w - 3, top_y, img.h - 3, WOOD, thick=2, top_rows=4)
    return img


def workbench():
    img = new("workbench")
    table(img, 1, 16, 6, 14, WOOD, top_rows=3)
    for x in range(3, 8):                               # testere
        img.px(x, 5, METAL[4]); img.px(x, 4, METAL[3] if x % 2 else METAL[2])
    img.px(8, 5, DWOOD[2]); img.px(9, 5, DWOOD[2])
    img.px(12, 3, IRON[3]); img.px(13, 3, IRON[3]); img.px(12, 4, IRON[2]); img.px(13, 4, IRON[1])   # çekiç
    img.px(14, 5, DWOOD[3]); img.px(15, 5, DWOOD[2])
    return finish(img)


def furnace():
    img = new("furnace")
    rng = np.random.default_rng(1)
    w, h = img.w, img.h
    for y in range(5, h - 2):                            # taş kubbe gövde
        f = (y - 5) / (h - 7)
        half = (w / 2 - 2) * min(1, 0.55 + f * 1.4)
        for x in range(int(w / 2 - half), int(w / 2 + half) + 1):
            row, col = (y // 3), (x + (y // 3) % 2 * 2) // 4
            k = 3 if (x < w / 2) else 2
            if y % 3 == 0 or (x + (y // 3) % 2 * 2) % 4 == 0:
                k = 1
            k = max(0, min(5, k + int(rng.integers(0, 2)) * (1 if f < .3 else 0)))
            img.px(x, y, STONE[k])
    for x in range(int(w / 2 - 2), int(w / 2 + 2)):        # baca
        for y in range(0, 6):
            img.px(x, y, BRICK[3 if x < w / 2 else 2])
    img.px(int(w / 2) - 2, 0, BRICK[4]); img.px(int(w / 2), 0, BRICK[4])
    mx0, mx1, my0, my1 = int(w / 2 - 5), int(w / 2 + 4), h - 12, h - 4     # ağız
    for y in range(my0, my1 + 1):
        for x in range(mx0, mx1 + 1):
            if (y - my0) == 0 and (x == mx0 or x == mx1):
                continue
            img.px(x, y, (40, 20, 16, 255))
    fire(img, w / 2, my1, 6, rng)
    for x in range(mx0, mx1 + 1):
        img.px(x, my0 - 1, STONE[5])
    shadow(img, 3, w - 4, h - 2)
    return finish(img)


def anvil():
    img = new("anvil")
    w, h = img.w, img.h
    for y in range(13, h - 2):                           # kütük
        for x in range(6, w - 6):
            img.px(x, y, DWOOD[3] if x < 10 else DWOOD[2] if x < w - 9 else DWOOD[1])
    img.ellipse(w / 2, 13, (w - 12) / 2, 2, WOOD[4]); img.ellipse(w / 2, 13, (w - 16) / 2, 1, WOOD[3])
    for x in range(3, w - 2):                            # örs üstü
        img.px(x, 7, METAL[5] if x < w - 8 else METAL[4])
        for y in (8, 9):
            img.px(x, y, METAL[3] if x < w / 2 else METAL[2])
    for x in range(1, 4):                                # boynuz
        img.px(x, 8, METAL[4]); img.px(x + 1, 9, METAL[3])
    for y in range(10, 13):
        for x in range(9, w - 9):
            img.px(x, y, IRON[3] if x < 12 else IRON[2])
    for x in range(7, w - 7):
        img.px(x, 12, IRON[1])
    shadow(img, 5, w - 6, h - 2)
    return finish(img)


def weapon_bench():
    img = bench_base("weapon_bench")
    for k, x in enumerate(range(6, 20)):                 # kılıç
        img.px(x, 8 - k // 7, METAL[4] if k % 2 else METAL[5])
    img.px(5, 9, GOLD[3]); img.px(4, 9, DWOOD[2]); img.px(5, 8, GOLD[4]); img.px(5, 10, GOLD[2])
    for x in range(14, 22):                              # balta sapı + baş
        img.px(x, 12, DWOOD[3])
    img.px(20, 10, METAL[4]); img.px(21, 10, METAL[3]); img.px(20, 11, METAL[3]); img.px(21, 11, METAL[2])
    return finish(img)


def armor_bench():
    img = bench_base("armor_bench", top_y=14)
    cx = img.w // 2                                       # göğüs zırhı mankeni
    for y in range(2, 13):
        half = 5 if y < 9 else 4
        for x in range(cx - half, cx + half + 1):
            img.px(x, y, METAL[4] if x < cx - 1 else METAL[3] if x < cx + 2 else METAL[2])
    for x in range(cx - 2, cx + 3):
        img.px(x, 2, (0, 0, 0, 0))
    img.px(cx, 2, IRON[2]); img.px(cx, 1, IRON[3])
    for y in range(3, 12):
        img.px(cx, y, METAL[5] if y % 3 else METAL[2])
    return finish(img)


def leather_bench():
    img = new("leather_bench")
    w, h = img.w, img.h
    for x in (2, w - 3):                                  # germe çerçevesi
        for y in range(1, h - 2):
            img.px(x, y, DWOOD[3])
    for y in (1, h - 5):
        for x in range(2, w - 2):
            img.px(x, y, DWOOD[3])
    L = ramp("#9a6038", n=5, spread=0.4)
    img.ellipse(w / 2, (h - 4) / 2 + 1, w / 2 - 4, (h - 6) / 2 - 1, L[2])
    img.ellipse(w / 2 - 1, (h - 4) / 2, w / 2 - 6, (h - 6) / 2 - 3, L[3])
    for (x, y) in ((4, 4), (w - 5, 4), (4, h - 8), (w - 5, h - 8)):
        img.px(x, y, LINEN[2])
    shadow(img, 3, w - 4, h - 2)
    return finish(img)


def loom():
    img = new("loom")
    w, h = img.w, img.h
    for x in (3, w - 4):
        for y in range(2, h - 2):
            img.px(x, y, DWOOD[3]); img.px(x + 1, y, DWOOD[2])
    for y in (3, 4, h - 9):
        for x in range(3, w - 3):
            img.px(x, y, WOOD[4] if y == 3 else WOOD[2])
    for x in range(6, w - 6):                             # iplikler + dokuma
        for y in range(5, h - 9):
            img.px(x, y, LINEN[2] if x % 2 else LINEN[1])
        for y in range(h - 14, h - 9):
            img.px(x, y, CLOTH_R[3] if (x + y) % 3 else CLOTH_R[2])
    shadow(img, 3, w - 4, h - 2)
    return finish(img)


def stonecutter():
    img = bench_base("stonecutter", top_y=13)
    cx, cy = 13, 9                                        # dairesel testere
    img.ellipse(cx, cy, 6, 6, METAL[3]); img.ellipse(cx - 1, cy - 1, 4, 4, METAL[4])
    img.ellipse(cx, cy, 1.5, 1.5, IRON[1])
    for a in np.linspace(0, 2 * np.pi, 14, endpoint=False):
        img.px(int(cx + np.cos(a) * 6.5), int(cy + np.sin(a) * 6.5), METAL[5])
    for x in range(3, 8):
        for y in range(9, 13):
            img.px(x, y, STONE[3] if x < 5 else STONE[2])
    return finish(img)


def jewelry():
    img = bench_base("jewelry")
    for (x, c) in ((7, (210, 40, 60, 255)), (12, (60, 150, 230, 255)), (17, (70, 190, 90, 255))):
        img.px(x, 10, c); img.px(x + 1, 10, tuple(int(v * .7) for v in c[:3]) + (255,)); img.px(x, 9, (255, 255, 255, 255))
    img.ellipse(19.5, 7.5, 2.5, 2.2, GOLD[3]); img.ellipse(19.5, 7.5, 1.2, 1.0, (0, 0, 0, 0))
    for y in range(3, 11):                                # büyüteç
        img.px(5, y, DWOOD[3]) if y > 7 else None
    img.ellipse(5.5, 5, 2.2, 2.2, METAL[4]); img.ellipse(5.5, 5, 1.2, 1.2, GLASS[1])
    return finish(img)


def alchemy():
    img = bench_base("alchemy")
    for (x, col, hgt) in ((6, (120, 220, 120, 255), 6), (12, (210, 90, 210, 255), 8), (18, (90, 170, 240, 255), 5)):
        for y in range(11 - hgt, 11):
            wdt = 2 if y > 11 - hgt + 2 else 1
            for dx in range(-wdt + 1, wdt):
                img.px(x + dx, y, col if y > 11 - hgt + 3 else GLASS[1])
        img.px(x, 11 - hgt - 1, DWOOD[3])
        img.px(x - 1, 11 - hgt + 4, (255, 255, 255, 255))
    return finish(img)


def mechanic():
    img = bench_base("mechanic", top_y=13)
    for (cx, cy, r) in ((9, 8, 4.5), (17, 7, 3.5)):
        img.ellipse(cx, cy, r, r, METAL[3]); img.ellipse(cx - .7, cy - .7, r - 1.5, r - 1.5, METAL[4])
        for a in np.linspace(0, 2 * np.pi, 8, endpoint=False):
            img.px(int(round(cx + np.cos(a) * (r + 0.8))), int(round(cy + np.sin(a) * (r + 0.8))), METAL[2])
        img.ellipse(cx, cy, 1.2, 1.2, IRON[1])
    return finish(img)


def crystal_table():
    img = bench_base("crystal_table")
    C = ramp("#7ab8f0", n=6, spread=0.5)
    for (x, hgt, w_) in ((10, 8, 2), (13, 10, 2), (16, 7, 2)):
        for y in range(11 - hgt, 11):
            for dx in range(w_):
                img.px(x + dx, y, C[5 if dx == 0 and y < 11 - hgt + 3 else 4 if dx == 0 else 2])
        img.px(x, 11 - hgt - 1, C[5])
    img.px(7, 10, (200, 140, 250, 255)); img.px(19, 10, (200, 140, 250, 255))
    return finish(img)


# ------------------------------------------------------------- mobilya
def chest(name="chest", R=WOOD, trim=METAL):
    img = new(name)
    w, h = img.w, img.h
    box(img, 1, 2, w - 2, h - 3, 4, R, planks="v", bands=[3, w - 4])
    for x in range(1, w - 1):
        img.px(x, 5, R[1])
    img.px(w // 2 - 1, 6, GOLD[4]); img.px(w // 2, 6, GOLD[3]); img.px(w // 2 - 1, 7, GOLD[2]); img.px(w // 2, 7, GOLD[1])
    shadow(img, 2, w - 3, h - 2)
    return finish(img)


def supply_crate():
    img = new("supply_crate")
    w, h = img.w, img.h
    box(img, 1, 2, w - 2, h - 3, 4, WOOD, planks="v")
    for k in range(h - 8):                                # çapraz destek
        img.px(2 + k, 7 + k, DWOOD[2]); img.px(w - 3 - k, 7 + k, DWOOD[2])
    shadow(img, 2, w - 3, h - 2)
    return finish(img)


def bed(rot=False):
    img = new("bed_v" if rot else "bed")
    w, h = img.w, img.h
    if not rot:
        box(img, 1, 3, w - 2, h - 3, 9, DWOOD, planks=None)
        for y in range(5, 11):                            # yorgan
            for x in range(2, w - 2):
                img.px(x, y, CLOTH_B[3] if x < 6 else CLOTH_B[2])
        for x in range(2, w - 2):
            img.px(x, 5, CLOTH_B[4]); img.px(x, 4, LINEN[2]); img.px(x, 3, LINEN[3])   # yastık
        for x in range(3, w - 3, 3):
            img.px(x, 8, CLOTH_B[1])
        for x in range(1, w - 1):
            img.px(x, 2, DWOOD[4]); img.px(x, 1, DWOOD[3])  # baş tahtası
    else:
        box(img, 3, 1, w - 4, h - 3, 11, DWOOD, planks=None)
        for y in range(4, h - 4):
            for x in range(4, w - 4):
                img.px(x, y, CLOTH_B[3] if x < 7 else CLOTH_B[2])
        for x in range(4, w - 4):
            img.px(x, 2, LINEN[3]); img.px(x, 3, LINEN[2])
    shadow(img, 2, w - 3, h - 2)
    return finish(img)


def bedroll():
    img = new("bedroll")
    w, h = img.w, img.h
    for y in range(3, h - 2):
        for x in range(1, w - 4):
            img.px(x, y, CLOTH_R[3] if y < 5 else CLOTH_R[2])
    img.ellipse(w - 4, (h - 1) / 2 + 0.5, 3, 3.5, CLOTH_R[3]); img.ellipse(w - 4, (h - 1) / 2 + 0.5, 1.5, 2, CLOTH_R[1])
    for x in range(2, 6):
        img.px(x, 4, LINEN[3]); img.px(x, 5, LINEN[2])
    shadow(img, 1, w - 2, h - 2)
    return finish(img)


def table_():
    img = new("table")
    table(img, 0, img.w - 1, 3, img.h - 3, WOOD, top_rows=4)
    return finish(img)


def chair():
    img = new("chair")
    w, h = img.w, img.h
    for y in range(1, 9):                                 # sırtlık
        img.px(2, y, WOOD[3]); img.px(w - 3, y, WOOD[2])
    for y in (2, 5):
        for x in range(2, w - 2):
            img.px(x, y, WOOD[4] if y == 2 else WOOD[3])
    table(img, 1, w - 2, 8, h - 3, WOOD, thick=1, top_rows=2)
    return finish(img)


def shelf():
    img = new("shelf")
    w, h = img.w, img.h
    for x in (0, w - 1):
        for y in range(0, h - 2):
            img.px(x, y, DWOOD[3] if x == 0 else DWOOD[2])
    for y in (0, 6, 11, h - 3):
        for x in range(0, w):
            img.px(x, y, WOOD[4]); img.px(x, y + 1, WOOD[2])
    rng = np.random.default_rng(3)
    for row in (2, 8, 13):                                # kitaplar / kavanozlar
        x = 2
        while x < w - 2:
            c = [CLOTH_R, CLOTH_B, ramp("#5a9a48", n=5), ramp("#d8a838", n=5)][int(rng.integers(4))]
            hh = int(rng.integers(3, 5))
            for y in range(row + 4 - hh, row + 4):
                img.px(x, y, c[3]); img.px(x + 1, y, c[2])
            x += 3
    shadow(img, 1, w - 2, h - 2)
    return finish(img)


def lamp():
    img = new("lamp")
    w, h = img.w, img.h
    for y in range(4, h - 2):
        img.px(2, y, DWOOD[3]); img.px(3, y, DWOOD[2])
    for x in range(2, w - 1):
        img.px(x, 3, DWOOD[3])
    for y in range(4, 6):
        img.px(w - 3, y, IRON[2])
    for y in range(6, 12):                                # fener
        for x in range(w - 5, w):
            edge = x in (w - 5, w - 1) or y in (6, 11)
            img.px(x, y, IRON[2] if edge else FIRE[4 if y < 9 else 3])
    img.px(w - 4, 7, (255, 255, 240, 255))
    for x in range(1, 5):
        img.px(x, h - 2, STONE[3])
    shadow(img, 0, 5, h - 1)
    return finish(img)


# ------------------------------------------------------------- mutfak ve ateş
def campfire(lit=False, frame=0):
    name = "campfire" if not lit else ("campfire_lit" if frame == 0 else "campfire_lit2")
    img = new(name)
    w, h = img.w, img.h
    rng = np.random.default_rng(7 + frame)
    for a in np.linspace(0, 2 * np.pi, 9, endpoint=False):  # taş halka
        x, y = w / 2 + np.cos(a) * (w / 2 - 2.5), h - 5 + np.sin(a) * 2.6
        img.ellipse(x, y, 1.7, 1.3, STONE[3]); img.px(int(x - 0.5), int(y - 0.6), STONE[5])
    for k in range(-3, 4):                                # kütükler (çapraz)
        img.px(int(w / 2) + k, h - 6 + abs(k) // 3, DWOOD[3]); img.px(int(w / 2) + k, h - 6 - k // 2, WOOD[3])
    if lit:
        fire(img, w / 2, h - 7, 9 if frame == 0 else 10, rng, frame)
    else:
        img.px(int(w / 2), h - 7, (80, 70, 66, 255)); img.px(int(w / 2) + 1, h - 7, (110, 100, 96, 255))
    return finish(img)


def stove():
    img = new("stove")
    w, h = img.w, img.h
    box(img, 1, 3, w - 2, h - 3, 5, IRON, planks=None)
    for (cx) in (5, 12):                                  # ocak gözleri
        img.ellipse(cx, 5, 2.4, 1.3, IRON[0]); img.px(cx, 5, FIRE[1])
    for y in range(10, h - 4):
        for x in range(4, w - 4):
            img.px(x, y, (30, 20, 16, 255) if y > 11 else IRON[1])
    fire(img, w / 2, h - 5, 3, np.random.default_rng(2))
    for x in range(3, 6):
        img.px(x, 1, METAL[4]); img.px(x, 2, METAL[3])        # tencere sapı
    shadow(img, 2, w - 3, h - 2)
    return finish(img)


def cooking_pot():
    img = new("cooking_pot")
    w, h = img.w, img.h
    rng = np.random.default_rng(4)
    for a in np.linspace(0, 2 * np.pi, 7, endpoint=False):
        img.ellipse(w / 2 + np.cos(a) * 6, h - 4 + np.sin(a) * 1.8, 1.6, 1.2, STONE[3])
    fire(img, w / 2, h - 4, 4, rng)
    for y in range(5, 12):                                # kazan
        half = 5.5 if 6 < y < 11 else 4.5
        for x in range(int(w / 2 - half), int(w / 2 + half) + 1):
            img.px(x, y, IRON[3] if x < w / 2 - 1 else IRON[2] if x < w / 2 + 3 else IRON[1])
    img.ellipse(w / 2, 5, 5, 1.4, IRON[4]); img.ellipse(w / 2, 5, 4, 0.8, (170, 110, 60, 255))
    for x in (2, w - 3):
        img.px(x, 3, IRON[1]); img.px(x, 4, IRON[1])
    for x in range(2, w - 2):
        img.px(x, 2, IRON[2])
    return finish(img)


def oven():
    img = new("oven")
    w, h = img.w, img.h
    rng = np.random.default_rng(5)
    for y in range(2, h - 2):
        f = (y - 2) / (h - 4)
        half = (w / 2 - 1) * min(1, 0.5 + f * 1.6)
        for x in range(int(w / 2 - half), int(w / 2 + half) + 1):
            k = 3 if x < w / 2 else 2
            if (x + (y // 3) % 2 * 2) % 4 == 0 or y % 3 == 0:
                k = 1
            img.px(x, y, BRICK[k])
    img.ellipse(w / 2, h - 5, 3.5, 3, (40, 20, 14, 255))
    fire(img, w / 2, h - 4, 3, rng)
    img.px(int(w / 2) - 2, h - 8, BRICK[4])
    shadow(img, 2, w - 3, h - 2)
    return finish(img)


def ember_grill():
    img = new("ember_grill")
    w, h = img.w, img.h
    rng = np.random.default_rng(6)
    for x in range(2, w - 2):                             # kor tabağı
        for y in range(7, 11):
            img.px(x, y, IRON[2] if y > 8 else IRON[3])
    for x in range(3, w - 3):
        img.px(x, 8, FIRE[2 if x % 2 else 1]); img.px(x, 7, FIRE[3] if rng.random() < .3 else IRON[1])
    for x in range(1, w - 1):                             # ızgara
        img.px(x, 6, METAL[4] if x % 2 else METAL[2])
    for x in (3, w - 4):                                  # bacaklar
        for y in range(11, h - 2):
            img.px(x, y, IRON[1])
    for x in range(5, 12):                                # şiş
        img.px(x, 5, (170, 90, 60, 255) if x % 3 else (90, 160, 70, 255))
    shadow(img, 2, w - 3, h - 2)
    return finish(img)


# ------------------------------------------------------------- sergi ve dekor
def case(name, kind):
    img = new(name)
    w, h = img.w, img.h
    box(img, 1, h - 7, w - 2, h - 3, 2, DWOOD, planks=None)          # kaide
    if kind == "case":
        for y in range(3, h - 7):
            for x in range(2, w - 2):
                img.px(x, y, GLASS[0] if x > 4 else GLASS[1])
        for x in range(2, w - 2):
            img.px(x, 3, GLASS[2]); img.px(x, 2, DWOOD[3])
        img.px(3, 5, (255, 255, 255, 230)); img.px(4, 6, (255, 255, 255, 200))
    elif kind == "shelf":
        for x in (1, w - 2):
            for y in range(1, h - 7):
                img.px(x, y, DWOOD[3])
        for y in (1, 6):
            for x in range(1, w - 1):
                img.px(x, y, WOOD[4]); img.px(x, y + 1, WOOD[2])
    elif kind == "aquarium":
        for y in range(3, h - 7):
            for x in range(2, w - 2):
                img.px(x, y, (60, 140, 200, 220) if y > 5 else (150, 210, 240, 200))
        for x in range(2, w - 2):
            img.px(x, h - 8, (200, 180, 120, 255))
        for (x, y) in ((5, 9), (12, 7)):
            img.px(x, y, (240, 140, 40, 255)); img.px(x + 1, y, (240, 140, 40, 255)); img.px(x - 1, y, (250, 200, 120, 255))
        img.px(9, h - 9, (70, 160, 80, 255)); img.px(9, h - 10, (70, 160, 80, 255)); img.px(10, h - 11, (90, 180, 90, 255))
        for x in range(1, w - 1):
            img.px(x, 2, METAL[3])
    elif kind == "pedestal":
        for y in range(6, h - 7):
            for x in range(5, w - 5):
                img.px(x, y, STONE[4] if x < 7 else STONE[3] if x < w - 7 else STONE[2])
        for x in range(3, w - 3):
            img.px(x, 5, STONE[5]); img.px(x, 6, STONE[3])
    shadow(img, 2, w - 3, h - 2)
    return finish(img)


def flower_pot():
    img = new("flower_pot")
    w, h = img.w, img.h
    for y in range(h - 7, h - 2):
        half = 3.5 if y < h - 5 else 2.5
        for x in range(int(w / 2 - half), int(w / 2 + half) + 1):
            img.px(x, y, BRICK[3] if x < w / 2 else BRICK[2])
    for x in range(int(w / 2 - 4), int(w / 2 + 4)):
        img.px(x, h - 8, BRICK[4])
    L = ramp("#4f9440", n=5)
    for y in range(4, h - 8):
        img.px(int(w / 2), y, L[2])
    img.px(int(w / 2) - 2, 7, L[3]); img.px(int(w / 2) - 1, 8, L[3]); img.px(int(w / 2) + 2, 6, L[2])
    for (x, y, c) in ((int(w / 2), 2, (230, 80, 120, 255)), (int(w / 2) - 3, 5, (250, 220, 90, 255)), (int(w / 2) + 3, 4, (240, 240, 240, 255))):
        img.px(x, y, c); img.px(x - 1, y, c); img.px(x + 1, y, c); img.px(x, y - 1, c); img.px(x, y + 1, c)
        img.px(x, y, (255, 220, 100, 255))
    return finish(img)


def painting():
    img = new("painting")
    w, h = img.w, img.h
    for y in range(1, h - 2):
        for x in range(1, w - 1):
            img.px(x, y, GOLD[3] if (x in (1, w - 2) or y in (1, h - 3)) else (120, 180, 230, 255) if y < h // 2 else (90, 160, 80, 255))
    for x in range(3, w - 3):
        img.px(x, h // 2 - 1 + (1 if 5 < x < 10 else 0), (230, 240, 250, 255) if 5 < x < 9 else (90, 160, 80, 255))
    img.px(w - 5, 3, (250, 230, 120, 255))
    return finish(img)


def rug():
    img = new("rug")
    w, h = img.w, img.h
    for y in range(1, h - 1):
        for x in range(0, w):
            edge = x in (0, w - 1) or y in (1, h - 2)
            pat = (abs(x - w / 2 + .5) + abs(y - h / 2 + .5)) % 4 < 1.5
            img.px(x, y, GOLD[3] if edge else CLOTH_R[3] if not pat else GOLD[2])
    for x in range(0, w, 2):
        img.px(x, 0, LINEN[2]); img.px(x, h - 1, LINEN[2])
    return img


def tent():
    img = new("tent")
    w, h = img.w, img.h
    C = ramp("#c8a868", n=6, spread=0.4)
    apex = (w // 2, 1)
    for y in range(1, h - 2):
        f = (y - 1) / (h - 3)
        half = f * (w / 2 - 1)
        for x in range(int(w / 2 - half), int(w / 2 + half) + 1):
            img.px(x, y, C[4] if x < w / 2 else C[2])
        img.px(int(w / 2 - half), y, C[5])
    for y in range(h // 2, h - 2):                        # giriş
        half = (y - h // 2) * 0.45
        for x in range(int(w / 2 - half), int(w / 2 + half) + 1):
            img.px(x, y, (60, 40, 30, 255))
    img.px(w // 2, 0, DWOOD[3])
    shadow(img, 1, w - 2, h - 2)
    return finish(img)


def camp_flag():
    img = new("camp_flag")
    w, h = img.w, img.h
    for y in range(1, h - 2):
        img.px(2, y, DWOOD[3])
    for y in range(2, 10):
        for x in range(3, w - 1):
            wave = int(np.sin((x - 3) * 0.9) * 0.8)
            if y + wave < 10:
                img.px(x, y + wave, CLOTH_R[3] if y < 6 else CLOTH_R[2])
    img.px(6, 5, GOLD[4]); img.px(7, 5, GOLD[3]); img.px(6, 6, GOLD[3])
    for x in range(0, 5):
        img.px(x, h - 2, STONE[3])
    return finish(img)


def trough(name, kind, full):
    img = new(name)
    w, h = img.w, img.h
    box(img, 1, 2, w - 2, h - 3, 3, WOOD, planks="v")
    for x in range(3, w - 3):
        for y in range(3, 5):
            if full:
                img.px(x, y, (230, 200, 100, 255) if kind == "feed" and (x + y) % 2 else (200, 170, 80, 255) if kind == "feed"
                       else (90, 160, 220, 255) if y == 3 else (60, 130, 200, 255))
            else:
                img.px(x, y, DWOOD[1])
    shadow(img, 2, w - 3, h - 2)
    return finish(img)


def pet_bed():
    img = new("pet_bed")
    w, h = img.w, img.h
    img.ellipse(w / 2, h / 2 + 1, w / 2 - 1, h / 2 - 1.5, CLOTH_R[2])
    img.ellipse(w / 2, h / 2, w / 2 - 3, h / 2 - 3, LINEN[2])
    img.ellipse(w / 2 - 1, h / 2 - 1, w / 2 - 5, h / 2 - 4, LINEN[3])
    return finish(img)


# ------------------------------------------------------------- tuzaklar, kapılar, inşa parçaları
def spike_trap():
    img = new("spike_trap")
    w, h = img.w, img.h
    box(img, 1, h - 5, w - 2, h - 2, 2, IRON, planks=None)
    for x in range(3, w - 3, 3):
        for k in range(5):
            img.px(x, h - 6 - k, METAL[5] if k > 2 else METAL[3]); img.px(x + 1, h - 6 - k + (1 if k > 2 else 0), METAL[2])
    return finish(img)


def bear_trap():
    img = new("bear_trap")
    w, h = img.w, img.h
    img.ellipse(w / 2, h / 2, w / 2 - 1, h / 2 - 1.5, METAL[2])
    img.ellipse(w / 2, h / 2, w / 2 - 3, h / 2 - 3, (0, 0, 0, 0))
    for x in range(2, w - 2, 2):
        img.px(x, 2, METAL[5]); img.px(x, h - 3, METAL[4])
    img.px(int(w / 2), int(h / 2), IRON[2]); img.px(int(w / 2) + 1, int(h / 2), IRON[1])
    return finish(img)


def pressure_plate():
    img = new("pressure_plate")
    w, h = img.w, img.h
    box(img, 1, 1, w - 2, h - 2, 3, STONE, planks=None)
    for x in range(3, w - 3):
        img.px(x, 2, STONE[5] if x < w - 6 else STONE[4])
    return finish(img)


def door(name, open_, vert, R=WOOD, mech=False):
    img = new(name)
    w, h = img.w, img.h
    fr = IRON if mech else DWOOD
    for y in range(0, h - 1):                              # kasa
        img.px(0, y, fr[3]); img.px(w - 1, y, fr[2])
    for x in range(0, w):
        img.px(x, 0, fr[4]); img.px(x, 1, fr[3])
    if not open_:
        for y in range(2, h - 1):
            for x in range(1, w - 1):
                k = 3 if x < w // 2 else 2
                if (x - 1) % 4 == 3:
                    k = 1
                img.px(x, y, (METAL if mech else R)[k])
        for x in range(1, w - 1):                          # kuşaklar
            img.px(x, 5, (IRON if mech else DWOOD)[2]); img.px(x, h - 6, (IRON if mech else DWOOD)[2])
        img.px(w - 4, h // 2, GOLD[4]); img.px(w - 4, h // 2 + 1, GOLD[2])
        if mech:
            img.ellipse(w / 2, h / 2, 2.5, 2.5, IRON[1]); img.px(int(w / 2), int(h / 2), GOLD[4])
    else:
        for y in range(2, h - 1):                          # açık: içerisi karanlık + yana açılmış kanat
            for x in range(1, w - 1):
                img.px(x, y, (40, 28, 22, 255))
            for x in range(1, 4):
                img.px(x, y, (METAL if mech else R)[4 - (x - 1)])
    if vert:
        for y in range(h - 4, h - 1):
            for x in range(1, w - 1):
                img.px(x, y, (img.a[y, x] * 0.85).astype(np.uint8)) if img.a[y, x, 3] else None
    return finish(img)


def floor_tile(name, R=WOOD):
    img = new(name)
    w, h = img.w, img.h
    for y in range(h):
        for x in range(w):
            row = y // 4
            off = 6 if row % 2 else 0
            k = 3 if (x + off) % 12 < 11 else 1
            if y % 4 == 3:
                k = 1
            elif y % 4 == 0:
                k = 4
            img.px(x, y, R[k])
    img.px(3, 2, R[2]); img.px(10, 6, R[2]); img.px(5, 10, R[2]); img.px(13, 14, R[2])   # çivi/budak
    return img


def roof():
    img = new("wood_roof")
    w, h = img.w, img.h
    R = ramp("#8a4a32", n=6, spread=0.42)
    for y in range(h):
        for x in range(w):
            row = y // 4
            off = 2 if row % 2 else 0
            k = 4 if y % 4 == 0 else 3 if y % 4 < 3 else 1
            if (x + off) % 4 == 0 and y % 4:
                k = 2
            img.px(x, y, R[k])
    return img


def fence(vert=False):
    img = new("wood_fence_v" if vert else "wood_fence")
    w, h = img.w, img.h
    if not vert:
        for x in (2, w - 3):
            for y in range(3, h - 2):
                img.px(x, y, WOOD[4] if x == 2 else WOOD[3]); img.px(x + 1, y, WOOD[2])
            img.px(x, 2, WOOD[5]); img.px(x + 1, 2, WOOD[4])
        for y in (6, 11):
            for x in range(0, w):
                img.px(x, y, WOOD[4]); img.px(x, y + 1, WOOD[2])
    else:
        cx = w // 2 - 1
        for y in range(0, h - 1):
            img.px(cx, y, WOOD[3]); img.px(cx + 1, y, WOOD[2])
        for y in (2, h - 4):
            for x in range(cx - 1, cx + 3):
                img.px(x, y, WOOD[4]); img.px(x, y + 1, WOOD[1])
    shadow(img, 1, w - 2, h - 2)
    return finish(img)


def wall_pieces():
    out = {}
    W = ramp("#9a6a3e", n=6, spread=0.44)
    cap = new("wall_cap_h")                               # üst yüz (yatay)
    for y in range(cap.h):
        for x in range(cap.w):
            cap.px(x, y, W[5] if y == 0 else W[4] if y < cap.h - 2 else W[3])
        cap.px(int(y * 3) % cap.w, y, W[3])
    out["wall_cap_h"] = cap
    capv = new("wall_cap_v")
    for y in range(capv.h):
        for x in range(capv.w):
            capv.px(x, y, W[5] if x == 0 else W[4] if x < capv.w - 2 else W[3])
    out["wall_cap_v"] = capv
    face = new("wall_face")                               # ön yüz: dikey kütükler
    for y in range(face.h):
        for x in range(face.w):
            k = 3 if x % 4 in (0, 1) else 2
            if x % 4 == 3:
                k = 1
            if y == 0:
                k = 1
            face.px(x, y, W[k])
    for x in range(face.w):
        face.px(x, face.h - 1, W[0])
    out["wall_face"] = face
    post = new("wall_post")
    for y in range(post.h):
        for x in range(post.w):
            post.px(x, y, W[5] if (x == 0 or y == 0) else W[4] if x < post.w - 2 else W[3])
    out["wall_post"] = post
    for nm, vert in (("wall_h", False), ("wall_v", True)):  # eski tip tam duvar (yedek)
        im = new(nm)
        box(im, 0, 0, im.w - 1, im.h - 1, 6, W, planks="v")
        out[nm] = finish(im)
    fi = floor_tile("floor_inner", ramp("#8a6440", n=6, spread=0.36))
    out["floor_inner"] = fi
    return out


def rails():
    out = {}
    TIE = DWOOD
    for nm in ("rail_h", "rail_v", "rail_ne", "rail_nw", "rail_se", "rail_sw", "rail_x"):
        im = new(nm)
        w, h = im.w, im.h

        def h_track(y0=0, x0=0, x1=w - 1):
            for x in range(x0, x1 + 1, 4):
                for y in range(3, 13):
                    im.px(x, y, TIE[3]); im.px(x + 1, y, TIE[2])
            for y in (5, 10):
                for x in range(x0, x1 + 1):
                    im.px(x, y, METAL[4]); im.px(x, y + 1, METAL[2])

        def v_track():
            for y in range(0, h, 4):
                for x in range(3, 13):
                    im.px(x, y, TIE[3]); im.px(x, y + 1, TIE[2])
            for x in (5, 10):
                for y in range(h):
                    im.px(x, y, METAL[4]); im.px(x + 1, y, METAL[2])
        if nm == "rail_h":
            h_track()
        elif nm == "rail_v":
            v_track()
        elif nm == "rail_x":
            v_track(); h_track()
        else:                                             # köşe: çeyrek yay
            cx = w if "e" in nm else 0
            cy = 0 if "n" in nm else h
            sx = -1 if "e" in nm else 1
            sy = 1 if "n" in nm else -1
            for a in np.linspace(0.05, np.pi / 2 - 0.05, 5):     # traversler (yay boyunca)
                for r in np.arange(3, 13.5, 0.5):
                    im.px(int(cx + sx * np.cos(a) * r), int(cy + sy * np.sin(a) * r), TIE[3])
            for r in (5.5, 10.5):
                for a in np.linspace(0, np.pi / 2, 60):
                    for dr, c in ((0, METAL[4]), (0.8, METAL[2])):
                        x = cx + sx * np.cos(a) * (r + dr)
                        y = cy + sy * np.sin(a) * (r + dr)
                        im.px(int(x), int(y), c)
        out[nm] = im
    return out


def rail_stop():
    img = new("rail_stop")
    w, h = img.w, img.h
    for x in (2, w - 3):
        for y in range(3, h - 1):
            img.px(x, y, DWOOD[3])
    box(img, 1, 3, w - 2, 7, 2, ramp("#c8483a", n=6), planks=None)
    for x in range(2, w - 2, 3):
        img.px(x, 6, (240, 230, 220, 255))
    return finish(img)


def minecart():
    img = new("minecart")
    w, h = img.w, img.h
    box(img, 1, 2, w - 2, h - 4, 3, IRON, planks=None, bands=[1, w // 2, w - 2])
    for x in range(3, w - 3):
        img.px(x, 3, (60, 60, 66, 255)) if x % 3 else img.px(x, 3, (150, 110, 70, 255))
    for cx in (4, w - 5):
        img.ellipse(cx + .5, h - 2.5, 2, 2, IRON[1]); img.px(cx, h - 3, METAL[4])
    return finish(img)


def boat(name):
    img = new(name)
    w, h = img.w, img.h
    if name == "raft":
        for k in range(5):
            y0 = 3 + k * 2
            for x in range(1, w - 1):
                img.px(x, y0, WOOD[4] if k % 2 else WOOD[3]); img.px(x, y0 + 1, WOOD[1])
        for x in (4, w - 5):
            for y in range(2, h - 3):
                img.px(x, y, (200, 180, 120, 255)) if y % 3 == 0 else None
        return finish(img)
    for y in range(3, h - 2):                             # tekne gövdesi
        f = (y - 3) / (h - 5)
        inset = int(f * f * 5) + (0 if y > 4 else 1)
        for x in range(1 + inset, w - 1 - inset):
            img.px(x, y, WOOD[4] if y < 6 else WOOD[2] if (y % 3) else WOOD[1])
    for y in range(4, h - 5):
        for x in range(5, w - 5):
            img.px(x, y, DWOOD[2] if (x - 5) % 5 else DWOOD[3])
    for x in range(2, w - 2):
        img.px(x, 3, WOOD[5])
    return finish(img)


def elevator():
    img = new("elevator")
    w, h = img.w, img.h
    for x in (1, w - 2):
        for y in range(0, h - 1):
            img.px(x, y, IRON[3] if x == 1 else IRON[2])
    for x in range(1, w - 1):
        img.px(x, 0, IRON[4]); img.px(x, 1, IRON[2])
    box(img, 2, h - 10, w - 3, h - 3, 3, WOOD, planks="v")
    for y in range(2, h - 10):
        img.px(w // 2, y, METAL[3] if y % 2 else METAL[2])
    img.ellipse(w / 2, 3, 2, 2, METAL[3])
    return finish(img)


def mine_support():
    img = new("mine_support")
    w, h = img.w, img.h
    for x in (2, w - 4):
        for y in range(3, h - 1):
            img.px(x, y, DWOOD[3]); img.px(x + 1, y, DWOOD[2])
    for x in range(0, w):
        img.px(x, 2, WOOD[4]); img.px(x, 3, WOOD[3]); img.px(x, 4, DWOOD[1])
    img.px(w // 2, 6, IRON[2]); img.px(w // 2, 7, FIRE[3]); img.px(w // 2, 8, FIRE[2])
    return finish(img)


# ------------------------------------------------------------- madenler
ORE_COL = {"coal": (40, 38, 44), "copper_ore": (214, 120, 70), "tin_ore": (200, 210, 214), "iron_ore": (196, 150, 120),
           "silver_ore": (220, 226, 236), "gold_ore": (246, 200, 60), "diamond": (150, 236, 250),
           "emerald": (70, 200, 110), "ruby": (226, 50, 70), "sapphire": (70, 110, 230), "amethyst": (170, 100, 220),
           "obsidian": (170, 110, 230), "crystal_ore": (140, 200, 255), "starstone": (250, 236, 150)}


def ore(kind):
    """Maden: kümeli kaya (doğa paketi tekniği) + iri, parlak cevher damarları / kristaller."""
    from make_dogal_nature import canopy, clamp_blobs, ground_shadow
    name = "ore_" + kind
    img = new(name)
    w, h = img.w, img.h
    rng = np.random.default_rng(sum(map(ord, kind)))
    base = STONE if kind != "obsidian" else ramp("#3e3448", n=6, spread=0.42)
    ground_shadow(img, w / 2, h - 2, w * 0.45, 1.4)
    r = h * 0.36
    blobs = clamp_blobs([(w * 0.32, h - r - 1.5, r), (w * 0.66, h - r * 0.9 - 1.5, r * 0.9),
                         (w * 0.5, h - r * 1.25 - 1.5, r * 0.85)], w, h)
    own = canopy(img, blobs, base, rng, highlight=False)
    col = ORE_COL[kind]
    C = ramp("#%02x%02x%02x" % col, n=5, spread=0.5)
    gems = kind in ("diamond", "emerald", "ruby", "sapphire", "amethyst", "crystal_ore", "starstone")
    ys, xs = np.nonzero(own >= 0)
    spots = []
    for x, y in sorted(zip(xs, ys), key=lambda p: rng.random()):
        if len(spots) >= (3 if gems else 4):
            break
        if 3 <= y < h - 4 and 2 <= x < w - 3 and all(abs(x - a) + abs(y - b) > 4 for a, b in spots):
            spots.append((int(x), int(y)))
    for x, y in spots:
        if gems:                                          # kristal: yukarı bakan 2 genişlikte prizma
            for k in range(4):
                img.px(x, y - k, C[4 if k >= 2 else 3]); img.px(x + 1, y - k, C[2] if k < 3 else C[3])
            img.px(x, y - 4, C[4]); img.px(x - 1, y, C[1])
        else:                                             # damar: 3x2 parlak öbek
            for dx in range(3):
                img.px(x + dx, y, C[3] if dx < 2 else C[2]); img.px(x + dx, y + 1, C[1])
            img.px(x, y, C[4]); img.px(x + 1, y - 1, C[3])
    return finish(img)


ALL = {
    "workbench": workbench, "furnace": furnace, "anvil": anvil, "weapon_bench": weapon_bench,
    "armor_bench": armor_bench, "leather_bench": leather_bench, "loom": loom, "stonecutter": stonecutter,
    "jewelry": jewelry, "alchemy": alchemy, "mechanic": mechanic, "crystal_table": crystal_table,
    "chest": chest, "old_chest": lambda: chest("old_chest", DWOOD), "supply_crate": supply_crate,
    "bed": lambda: bed(False), "bed_v": lambda: bed(True), "bedroll": bedroll, "table": table_, "chair": chair,
    "shelf": shelf, "lamp": lamp, "campfire": lambda: campfire(False), "campfire_lit": lambda: campfire(True, 0),
    "campfire_lit2": lambda: campfire(True, 1), "stove": stove, "cooking_pot": cooking_pot, "oven": oven,
    "ember_grill": ember_grill, "display_case": lambda: case("display_case", "case"),
    "display_shelf": lambda: case("display_shelf", "shelf"), "aquarium": lambda: case("aquarium", "aquarium"),
    "pedestal": lambda: case("pedestal", "pedestal"), "flower_pot": flower_pot, "painting": painting, "rug": rug,
    "tent": tent, "camp_flag": camp_flag, "feeder": lambda: trough("feeder", "feed", False),
    "feeder_full": lambda: trough("feeder_full", "feed", True), "water_trough": lambda: trough("water_trough", "water", False),
    "water_trough_full": lambda: trough("water_trough_full", "water", True), "pet_bed": pet_bed,
    "spike_trap": spike_trap, "bear_trap": bear_trap, "pressure_plate": pressure_plate,
    "wood_door": lambda: door("wood_door", False, False), "wood_door_open": lambda: door("wood_door_open", True, False),
    "wood_door_v": lambda: door("wood_door_v", False, True), "wood_door_v_open": lambda: door("wood_door_v_open", True, True),
    "mech_door": lambda: door("mech_door", False, False, mech=True),
    "mech_door_open": lambda: door("mech_door_open", True, False, mech=True),
    "wood_floor": lambda: floor_tile("wood_floor"), "wood_roof": roof, "wood_fence": lambda: fence(False),
    "wood_fence_v": lambda: fence(True), "rail_stop": rail_stop, "minecart": minecart, "boat": lambda: boat("boat"),
    "raft": lambda: boat("raft"), "elevator": elevator, "mine_support": mine_support,
}
for _k in ORE_COL:
    ALL["ore_" + _k] = (lambda k=_k: ore(k))


def main(only=None):
    os.makedirs(OUT, exist_ok=True)
    n = 0
    for name, fn in ALL.items():
        if only and name not in only:
            continue
        fn().to_pil().save(os.path.join(OUT, name + ".png"))
        n += 1
    if not only:
        for name, im in list(wall_pieces().items()) + list(rails().items()):
            im.to_pil().save(os.path.join(OUT, name + ".png"))
            n += 1
    print("%d yapı görseli çizildi" % n)


if __name__ == "__main__":
    main(sys.argv[1:] or None)
