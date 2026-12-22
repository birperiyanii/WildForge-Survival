"""v1.0.0.3.6: yeni biyom bitkileri, nadir bitkiler, yüzey cevherleri, Magma Tazısı, Teraryum ve yeni eşya
ikonları (temel paket, assets/sprites). Mevcut piksel sanat dokularından türetilir ya da pixelart.Canvas ile
çizilir; böylece oyunun ışık/ana hat üslubu korunur. Diğer doku paketleri bulamazsa bu temel dokuya düşer.
Çalıştır: python tools/make_v1036_sprites.py"""
import colorsys
import os
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pixelart import (Canvas, LEAF, LEAF_DARK, BARK, STONE, ramp)  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SP = os.path.join(ROOT, "assets", "sprites")


def load(name):
    return Image.open(os.path.join(SP, name + ".png")).convert("RGBA")


def save(img, name):
    img.save(os.path.join(SP, name + ".png"))


def hsv_map(img, fn):
    """fn(h, s, v, a) -> (h, s, v) ya da None (değişmez). h,s,v 0..1."""
    out = img.copy()
    px = out.load()
    for y in range(out.height):
        for x in range(out.width):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            h, s, v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
            res = fn(h, s, v, a)
            if res is None:
                continue
            h2, s2, v2 = res
            r2, g2, b2 = colorsys.hsv_to_rgb(h2 % 1.0, max(0, min(1, s2)), max(0, min(1, v2)))
            px[x, y] = (int(r2 * 255), int(g2 * 255), int(b2 * 255), a)
    return out


def is_green(h, s, v):
    return 0.18 < h < 0.48 and s > 0.2


def is_petal(h, s, v):
    return not (0.17 < h < 0.5) and s > 0.25 and v > 0.35


def sparkle(img, pts, col=(255, 250, 200, 255)):
    px = img.load()
    for x, y in pts:
        if 0 <= x < img.width and 0 <= y < img.height:
            px[x, y] = col
    return img


# ------------------------------------------------------------------ çizimler
def draw_vine():
    c = Canvas(16, 22, 3)
    c.shadow(8, 20, 6, 2)
    for y in range(3, 21):                              # destek dalı
        c.put(7, y, BARK[2] if y % 3 else BARK[3])
        c.put(8, y, BARK[1])
    import math
    for y in range(2, 20):                              # sarılan sarmaşık
        x = 7.5 + math.sin(y * 0.9) * 3.2
        c.put(round(x), y, LEAF[2])
        if y % 3 == 0:
            c.blob(round(x) + (2 if math.sin(y * 0.9) > 0 else -2), y, 2.2, 1.6, LEAF, light=0.6)
    c.blob(8, 3, 3, 2.2, LEAF, light=0.65)
    c.outline(0.55)
    return c.img


def draw_small_pine():
    c = Canvas(18, 28, 4)
    c.shadow(9, 26, 6, 2)
    c.box(8, 20, 10, 26, BARK, top=0.5, front=0.3, top_h=1)
    for i, (cy, rx) in enumerate(((17, 7), (12, 5.5), (7, 4), (3, 2.4))):
        for y in range(int(cy - 4), int(cy + 3)):
            span = rx * (y - (cy - 4)) / 7.0 + 0.6
            for x in range(int(9 - span), int(9 + span) + 1):
                v = 0.62 - (x - 9) * 0.04 - (y - cy) * 0.03
                c.put(x, y, c._shade(LEAF_DARK, x, y, v))
    c.outline(0.55)
    return c.img


def draw_big_leaf():
    c = Canvas(24, 18, 5)
    c.shadow(12, 16, 9, 2)
    for x, y, rx, ry in ((6, 10, 5.5, 3.2), (18, 10, 5.5, 3.2), (12, 6, 4.2, 4.6), (9, 13, 4.5, 2.6),
                         (15, 13, 4.5, 2.6)):
        c.blob(x, y, rx, ry, LEAF, light=0.55)
    for y in range(4, 16):
        c.put(12, y, LEAF[1])
    c.outline(0.55)
    return c.img


def draw_lichen():
    c = Canvas(16, 10, 6)
    c.shadow(8, 8, 6, 2)
    c.blob(8, 5, 6, 3.6, STONE, light=0.62)
    orange = ramp("8a4a12", "c8781e", "e8a83a")
    yel = ramp("6a7a22", "9ab03a", "c8d860")
    for i in range(14):
        x, y = c.rng.randint(3, 12), c.rng.randint(2, 7)
        if c.solid(x, y):
            c.put(x, y, (orange if i % 2 else yel)[c.rng.randint(0, 2)])
    c.outline(0.55)
    return c.img


def draw_heatstone_icon():
    c = Canvas(16, 16, 7)
    red = ramp("2a0a08", "5a120c", "8a2414", "b8401c", "e8742a", "ffc060")
    c.blob(8, 9, 6, 5, red, light=0.5)
    for x, y in ((6, 8), (9, 10), (7, 11), (10, 7)):
        c.put(x, y, (255, 200, 90, 255))
    c.outline(0.55)
    return c.img


def draw_ice_icon():
    c = Canvas(16, 16, 8)
    ice = ramp("3a6a9a", "5a9ac8", "86c2e8", "b8e2f8", "e8f8ff")
    c.box(3, 4, 12, 13, ice, top=0.85, front=0.5, top_h=3)
    for x, y in ((5, 5), (6, 6), (9, 8)):
        c.put(x, y, (255, 255, 255, 255))
    c.outline(0.6)
    return c.img


def draw_heartwood_icon():
    c = Canvas(16, 16, 9)
    c.blob(8, 8, 6.5, 6.5, ramp("5a3612", "8a5a22", "c08a3a", "e8b85a", "ffe08a"), light=0.6)
    import math
    for r in (2, 4):
        for k in range(24):
            a = k * math.tau / 24
            c.put(round(8 + math.cos(a) * r), round(8 + math.sin(a) * r), (120, 70, 26, 255))
    c.put(8, 8, (90, 50, 16, 255))
    c.outline(0.5)
    return c.img


def draw_bug_net_icon():
    c = Canvas(16, 16, 10)
    for i in range(8):
        c.put(3 + i // 2, 15 - i, BARK[3])
        c.put(4 + i // 2, 15 - i, BARK[2])
    import math
    for k in range(30):
        a = k * math.tau / 30
        c.put(round(10 + math.cos(a) * 4.5), round(4.5 + math.sin(a) * 3.8), (210, 200, 170, 255))
    for x in range(7, 14, 2):
        for y in range(2, 8):
            if (x - 10) ** 2 / 16.0 + (y - 4.5) ** 2 / 11.0 < 1:
                c.put(x, y, (230, 225, 205, 160))
    c.outline(0.6)
    return c.img


def draw_jar(body, body2, kind):
    c = Canvas(16, 16, 11)
    glass = (190, 225, 240, 110)
    edge = (120, 170, 200, 255)
    for y in range(4, 15):
        for x in range(4, 12):
            c.put(x, y, glass)
    for y in range(4, 15):
        c.put(3, y, edge)
        c.put(12, y, edge)
    c.hline(4, 11, 15, edge)
    c.rect(4, 1, 11, 3, (150, 96, 52, 255))            # kapak
    c.hline(4, 11, 3, (110, 66, 32, 255))
    if kind == "wings":
        c.rect(5, 8, 7, 11, body)
        c.rect(9, 8, 11, 11, body)
        c.vline(8, 7, 12, body2)
    elif kind == "stripe":
        c.blob(8, 10, 3, 2.2, ramp("2a2008", "8a6a12", "e8c030", "fff070"), light=0.6)
        c.vline(7, 8, 12, (30, 24, 10, 255))
        c.vline(9, 8, 12, (30, 24, 10, 255))
    elif kind == "glow":
        c.blob(8, 10, 2.2, 2.2, ramp("2a8a8a", "5ad8d0", "b0fff4", "ffffff"), light=0.7)
        for x, y in ((6, 7), (10, 7), (5, 11), (11, 12)):
            c.put(x, y, (200, 255, 240, 200))
    elif kind == "shell":
        c.blob(8, 11, 3, 2.4, ramp("10141a", "2a3240", "4a5468", "7a88a0"), light=0.55)
    else:
        c.blob(8, 11, 3.2, 2.4, ramp("1a4a1a", "2a7a2a", "4aa83a", "8ad860"), light=0.6)
        c.put(7, 9, (250, 250, 220, 255))
        c.put(9, 9, (250, 250, 220, 255))
    return c.img


def draw_charm_icon():
    c = Canvas(16, 16, 12)
    import math
    for k in range(22):
        a = math.pi * k / 21
        c.put(round(8 + math.cos(a) * 5), round(6 - math.sin(a) * 4), (160, 120, 70, 255))
    red = ramp("2a0a08", "6a140c", "a8301a", "e06a26", "ffc068")
    c.blob(8, 10, 3.4, 3.8, red, light=0.55)
    c.put(7, 9, (255, 230, 150, 255))
    c.outline(0.55)
    return c.img


def fit_icon(img):
    """Bir dünya dokusunu 16×16 ikona sığdırır (gerekirse 2:1 küçültme, alttan hizalı)."""
    im = img
    if im.width > 16 or im.height > 16:
        k = max(im.width, im.height) / 16.0
        im = im.resize((max(1, int(im.width / k)), max(1, int(im.height / k))), Image.NEAREST)
    out = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    out.paste(im, ((16 - im.width) // 2, 16 - im.height), im)
    return out


def terrarium():
    aq = load("aquarium")
    t = hsv_map(aq, lambda h, s, v, a: (0.3, s * 0.8, v * 0.85) if 0.5 < h < 0.7 and s > 0.25 else None)
    px = t.load()
    w, hh = t.size
    for x in range(4, w - 4):                       # toprak taban ve küçük bitkiler
        for y in range(hh - 7, hh - 4):
            if px[x, y][3]:
                px[x, y] = (110, 80, 50, 255) if (x + y) % 3 else (90, 64, 40, 255)
    for x, y in ((6, hh - 8), (7, hh - 9), (12, hh - 8), (12, hh - 10), (13, hh - 9)):
        if 0 <= x < w and 0 <= y < hh:
            px[x, y] = (80, 170, 70, 255)
    return t


def magma_hound(frame):
    wolf = load("wolf_%d" % frame)

    def fn(h, s, v, a):
        if v > 0.72:
            return (0.06, 0.95, 1.0)                # açık tüyler kor gibi parlar
        return (0.02, s * 0.4 + 0.2, v * 0.45)      # koyu bazalt kürk
    return hsv_map(wolf, fn)


def giant_oak():
    oak = load("oak")
    W, H = oak.width + 22, oak.height + 10
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    canopy = oak.crop((0, 0, oak.width, int(oak.height * 0.68)))
    out.paste(canopy, (0, 10), canopy)
    out.paste(canopy, (22, 10), canopy)
    trunk = oak.crop((0, int(oak.height * 0.55), oak.width, oak.height))
    out.paste(trunk, (11, 10 + int(oak.height * 0.55)), trunk)
    trunk2 = oak.crop((10, int(oak.height * 0.55), oak.width - 10, oak.height))
    out.paste(trunk2, (19, 10 + int(oak.height * 0.55)), trunk2)
    out.paste(canopy, (11, 0), canopy)
    return sparkle(out, ((14, 6), (30, 4), (40, 16), (8, 20)), (250, 236, 150, 255))


def lotus():
    lily = load("lily")
    out = Image.new("RGBA", (lily.width, lily.height + 4), (0, 0, 0, 0))
    out.paste(lily, (0, 4), lily)
    c = Canvas(out.width, out.height, 13)
    c.img = out
    c.px = out.load()
    pink = ramp("8a2a5a", "c84a8a", "f08ab8", "ffd0e8", "ffffff")
    cx = out.width // 2
    for dx, dy in ((-2, 3), (2, 3), (0, 1), (-1, 2), (1, 2), (0, 3), (-3, 4), (3, 4)):
        c.put(cx + dx, dy, pink[2 if abs(dx) > 1 else 3])
    c.put(cx, 2, (255, 230, 120, 255))
    return out


def main():
    made = {}
    made["vine"] = draw_vine()
    made["small_pine"] = draw_small_pine()
    made["big_leaf"] = draw_big_leaf()
    made["lichen"] = draw_lichen()
    made["swamp_roots"] = hsv_map(load("cave_roots"), lambda h, s, v, a: (0.08, 0.55, v * 0.9 + 0.08))
    made["mountain_shrub"] = hsv_map(load("bush_bare"), lambda h, s, v, a: (0.3, s * 0.45, v * 0.95)
                                     if is_green(h, s, v) else None)
    made["mountain_grass"] = hsv_map(load("tall_grass"), lambda h, s, v, a: (0.17, s * 0.7, v * 0.95))
    made["mountain_flower"] = hsv_map(load("flower_blue"), lambda h, s, v, a: (0.8, s * 0.75, v * 1.05)
                                      if is_petal(h, s, v) else None)
    made["desert_flower"] = hsv_map(load("flower_red"), lambda h, s, v, a: (0.9, s, v * 1.08)
                                    if is_petal(h, s, v) else (0.28, s * 0.6, v) if is_green(h, s, v) else None)
    made["heat_plant"] = hsv_map(load("dead_bush"), lambda h, s, v, a: (0.0 + v * 0.06, 0.75, v * 0.9 + 0.1))
    made["ash_plant"] = hsv_map(load("fern"), lambda h, s, v, a: (0.75, s * 0.12, v * 0.85))
    made["volcanic_flower"] = hsv_map(load("flower_yellow"), lambda h, s, v, a: (0.04, 0.95, min(1, v * 1.15))
                                      if is_petal(h, s, v) else (0.05, 0.3, v * 0.5) if is_green(h, s, v) else None)
    made["autumn_flower"] = hsv_map(load("flower_red"), lambda h, s, v, a: (0.075, s, v * 1.05)
                                    if is_petal(h, s, v) else (0.12, s * 0.6, v * 0.9) if is_green(h, s, v) else None)
    made["tropical_flower"] = hsv_map(load("flower_red"), lambda h, s, v, a: (0.93, 0.85, min(1, v * 1.12))
                                      if is_petal(h, s, v) else None)
    made["tropical_mushroom"] = hsv_map(load("mushroom"), lambda h, s, v, a: (0.07, 0.85, min(1, v * 1.1))
                                        if s > 0.3 and v > 0.3 else None)
    made["swamp_shrub"] = hsv_map(load("bush_bare"), lambda h, s, v, a: (0.42, s * 0.8, v * 0.75)
                                  if is_green(h, s, v) else None)
    # nadir bitkiler
    made["giant_oak"] = giant_oak()
    made["sky_bloom"] = sparkle(hsv_map(load("flower_blue"), lambda h, s, v, a: (0.53, 0.75, 1.0)
                                        if is_petal(h, s, v) else None), ((3, 1), (12, 2)), (240, 255, 255, 255))
    made["golden_leaf_pile"] = sparkle(hsv_map(load("leaf_pile"), lambda h, s, v, a: (0.13, 0.85, min(1, v * 1.2))),
                                       ((4, 2), (12, 3), (8, 1)))
    made["lotus"] = lotus()
    made["edelweiss"] = hsv_map(load("flower_yellow"), lambda h, s, v, a: (0.15, 0.04, 0.97)
                                if is_petal(h, s, v) and v > 0.55 else None)
    made["jungle_orchid"] = sparkle(hsv_map(load("flower_red"), lambda h, s, v, a: (0.8, 0.7, min(1, v * 1.15))
                                            if is_petal(h, s, v) else None), ((7, 1),), (255, 255, 255, 255))
    made["ember_bloom"] = sparkle(hsv_map(load("flower_red"), lambda h, s, v, a: (0.09, 1.0, 1.0)
                                          if is_petal(h, s, v) else (0.02, 0.5, v * 0.5) if is_green(h, s, v)
                                          else None), ((4, 1), (11, 1)), (255, 240, 160, 255))
    # yüzey kaynakları
    made["ice_block"] = hsv_map(load("snow_rock"), lambda h, s, v, a: (0.55, 0.35 + s * 0.3, min(1, v * 1.05)))
    made["coal_rock"] = hsv_map(load("mineral_rock"), lambda h, s, v, a: (h, s * 0.2, v * 0.25)
                                if s > 0.35 else None)
    made["silver_rock"] = hsv_map(load("mineral_rock"), lambda h, s, v, a: (0.58, 0.08, min(1, v * 1.4))
                                  if s > 0.35 else None)
    dm = load("desert_rock")
    made["desert_mineral"] = sparkle(dm, ((5, dm.height - 6), (9, dm.height - 8), (12, dm.height - 5),
                                          (7, dm.height - 4)), (250, 210, 70, 255))
    made["heatstone_rock"] = hsv_map(load("obsidian_rock"), lambda h, s, v, a: (0.02 + v * 0.05, 0.85,
                                                                                min(1, v * 1.6 + 0.12)))
    # canlı ve yapı
    made["magma_hound_0"] = magma_hound(0)
    made["magma_hound_1"] = magma_hound(1)
    made["terrarium"] = terrarium()
    for k, im in made.items():
        save(im, k)
    # ikonlar
    icons = {
        "ice": draw_ice_icon(), "heatstone": draw_heatstone_icon(), "heartwood": draw_heartwood_icon(),
        "bug_net": draw_bug_net_icon(), "heatstone_charm": draw_charm_icon(),
        "reed": fit_icon(load("reeds")), "sky_petal": fit_icon(made["sky_bloom"]),
        "golden_leaf": fit_icon(made["golden_leaf_pile"]), "lotus_flower": fit_icon(made["lotus"]),
        "edelweiss_flower": fit_icon(made["edelweiss"]), "orchid": fit_icon(made["jungle_orchid"]),
        "ember_petal": fit_icon(made["ember_bloom"]), "terrarium": fit_icon(made["terrarium"]),
        "jar_butterfly": draw_jar((230, 140, 40, 255), (60, 30, 20, 255), "wings"),
        "jar_bee": draw_jar(None, None, "stripe"), "jar_glowbug": draw_jar(None, None, "glow"),
        "jar_beetle": draw_jar(None, None, "shell"), "jar_frog": draw_jar(None, None, "frog"),
    }
    # cihaz testi: her bitkinin kendi ürünü var; ikonu bitkinin kendi dünya dokusundan
    sys.path.insert(0, ROOT)
    from game.v1036 import PLANT_PRODUCTS
    for plant, spec in PLANT_PRODUCTS.items():
        src = made.get(plant) or (load(plant) if os.path.exists(os.path.join(SP, plant + ".png")) else None)
        if src is not None:
            icons[spec[0]] = fit_icon(src)
    for k, im in icons.items():
        save(im, "icon_" + k)
    print("v1.0.0.3.6 dokuları:", len(made), "dünya,", len(icons), "ikon")


if __name__ == "__main__":
    main()
