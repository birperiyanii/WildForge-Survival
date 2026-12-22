"""v1.0.0.3.7 eşya ikonları (kullanıcı seçimi "A, eksikleri çiz" = 16x16 Icon Pack, Omar Ibrahem).

Oyundaki her eşyanın ikonu (assets/sprites/icon_<id>.png, 16×16) bu tarzda olur:
- Paketten: karşılığı olan eşya paketteki ikonla; malzeme/öğe çeşitleri (bronz, çelik, kristal... kılıç,
  zırh; balık türleri; iksir renkleri) aynı paket ikonunun malzeme rengine boyanmasıyla.
- Yeni çizilen: pakette karşılığı olmayanlar onaylı tarzda (16×16, koyu mor-siyah dış hat (40,25,47),
  dolgun renkler, üstte açık vurgu): rün taşları, pantolonlar, tohum keseleri ızgarayla çizilir; geri kalanlar
  eski çizimin biçimi korunarak bu tarzda yeniden çizilir (renkler dolgunlaşır, dış hat ve üst vurgu eklenir).
Paket ham hâliyle depoya konmaz (lisans): WF_ICONPACK ortam değişkeni ya da varsayılan yol paketin
"Individual Icons" klasörünü gösterir. Kural (kullanıcı, 2026-12-22): sonraki sürümlerde eklenen her yeni eşya
da bu araçla ikon alır.
Çalıştırma: python tools/make_v1037_items.py [--sheet çıktı.png]"""

import colorsys
import glob
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
SPR = os.path.join(ROOT, "assets", "sprites")
PACK = os.environ.get("WF_ICONPACK", "/tmp/ip/16x16 Icon Pack/Individual Icons")
OUT = (40, 25, 47)
ORIG = os.path.join(ROOT, "assets", "source", "item_icons_v1036")      # eski ikonlar (yeniden çizim kaynağı)

_cache = {}


def pk(name):
    if name not in _cache:
        fs = glob.glob(os.path.join(PACK, "*", name + ".png"))
        if not fs:
            raise KeyError(name)
        _cache[name] = Image.open(fs[0]).convert("RGBA")
    return _cache[name].copy()


def mix(a, b, t):
    return tuple(int(round(a[i] * (1 - t) + b[i] * t)) for i in range(3))


def lum(c):
    return c[0] * 0.299 + c[1] * 0.587 + c[2] * 0.114


def sat(c):
    return colorsys.rgb_to_hsv(*(v / 255.0 for v in c[:3]))[1]


def is_out(c):
    return abs(c[0] - OUT[0]) + abs(c[1] - OUT[1]) + abs(c[2] - OUT[2]) < 40 or lum(c) < 34


R = {   # malzeme rampaları (koyu -> açık)
    "bronze": [(110, 60, 30), (170, 100, 50), (215, 145, 75), (245, 195, 125)],
    "copper": [(120, 55, 35), (180, 90, 55), (222, 132, 82), (246, 178, 132)],
    "tin": [(95, 105, 110), (150, 160, 165), (195, 205, 210), (235, 240, 242)],
    "iron": [(80, 82, 92), (130, 132, 145), (180, 182, 195), (225, 226, 235)],
    "steel": [(70, 80, 100), (120, 135, 162), (175, 190, 212), (226, 236, 246)],
    "silver": [(110, 115, 130), (170, 175, 192), (215, 220, 232), (250, 250, 255)],
    "gold": [(140, 90, 20), (210, 150, 30), (245, 200, 60), (255, 240, 150)],
    "crystal": [(40, 110, 150), (80, 180, 210), (150, 230, 240), (225, 255, 255)],
    "star": [(90, 60, 150), (150, 110, 220), (210, 180, 255), (255, 245, 200)],
    "diamond": [(60, 150, 170), (120, 220, 230), (190, 250, 250), (245, 255, 255)],
    "emerald": [(20, 100, 50), (40, 160, 80), (100, 220, 120), (190, 255, 200)],
    "ruby": [(110, 20, 40), (180, 40, 60), (230, 80, 90), (255, 170, 170)],
    "sapphire": [(20, 50, 130), (40, 90, 200), (90, 150, 240), (180, 210, 255)],
    "amethyst": [(70, 30, 110), (120, 60, 170), (170, 110, 220), (222, 192, 250)],
    "obsidian": [(25, 18, 38), (50, 38, 72), (85, 68, 118), (145, 125, 185)],
    "starstone": [(90, 80, 40), (160, 140, 70), (220, 200, 110), (255, 246, 192)],
    "storm": [(50, 60, 110), (90, 110, 180), (150, 170, 230), (255, 236, 120)],
    "tide": [(20, 90, 110), (40, 150, 170), (90, 200, 210), (180, 240, 245)],
    "nomad": [(120, 90, 50), (170, 130, 80), (210, 175, 120), (240, 216, 170)],
    "polar": [(130, 150, 172), (190, 206, 222), (228, 238, 248), (255, 255, 255)],
    "jungle": [(40, 80, 30), (70, 130, 50), (110, 172, 70), (172, 222, 122)],
    "wyrm": [(70, 20, 30), (120, 40, 40), (172, 72, 50), (222, 132, 92)],
    "leather": [(90, 55, 30), (135, 85, 50), (175, 120, 70), (212, 162, 112)],
    "wood": [(90, 55, 30), (130, 85, 45), (172, 122, 72), (206, 162, 106)],
    "stone": [(70, 72, 78), (112, 114, 120), (156, 158, 164), (200, 202, 208)],
    "rust": [(90, 45, 25), (140, 75, 40), (180, 110, 60), (210, 150, 100)],
    "bone": [(150, 140, 115), (200, 190, 165), (232, 225, 200), (255, 250, 235)],
    "fire": [(130, 30, 20), (210, 70, 30), (250, 140, 50), (255, 220, 110)],
    "ice": [(50, 110, 160), (100, 170, 220), (170, 220, 250), (235, 250, 255)],
    "lightning": [(130, 100, 20), (220, 180, 40), (255, 225, 90), (255, 250, 190)],
    "water": [(20, 60, 140), (40, 110, 200), (90, 170, 240), (180, 225, 255)],
    "nature": [(30, 90, 40), (60, 150, 60), (120, 205, 90), (200, 245, 160)],
    "light": [(170, 140, 60), (230, 200, 100), (252, 236, 160), (255, 255, 230)],
    "dark": [(30, 15, 45), (70, 35, 95), (120, 70, 150), (180, 140, 210)],
    "mana": [(40, 40, 130), (80, 80, 210), (140, 140, 250), (210, 210, 255)],
    "power": [(120, 25, 25), (190, 50, 45), (235, 100, 80), (255, 180, 160)],
    "defense": [(50, 70, 100), (90, 120, 160), (140, 170, 210), (210, 225, 245)],
    "durability": [(90, 60, 30), (150, 105, 55), (200, 150, 90), (235, 200, 150)],
    "venom": [(60, 30, 80), (110, 60, 140), (160, 200, 60), (220, 250, 140)],
    "rune": [(50, 50, 110), (90, 90, 180), (140, 150, 235), (200, 220, 255)],
    "straw": [(150, 110, 40), (205, 165, 70), (235, 205, 110), (255, 238, 170)],
    "white": [(150, 150, 160), (205, 205, 215), (235, 235, 242), (255, 255, 255)],
    "pink": [(140, 50, 90), (210, 90, 140), (245, 150, 190), (255, 210, 230)],
    "prism": [(120, 60, 160), (90, 170, 230), (250, 200, 120), (255, 250, 250)],
    "red": [(110, 20, 30), (190, 40, 45), (235, 80, 70), (255, 160, 150)],
    "orange": [(140, 60, 20), (215, 110, 35), (250, 165, 60), (255, 220, 150)],
    "yellow": [(140, 110, 20), (215, 180, 40), (250, 225, 80), (255, 250, 180)],
    "green": [(30, 90, 40), (60, 150, 60), (120, 205, 90), (200, 245, 160)],
    "cyan": [(30, 110, 130), (60, 180, 200), (130, 230, 240), (220, 255, 255)],
    "blue": [(20, 50, 130), (40, 90, 200), (90, 150, 240), (180, 210, 255)],
    "purple": [(70, 30, 110), (120, 60, 170), (170, 110, 220), (222, 192, 250)],
    "brown": [(80, 50, 30), (130, 85, 50), (175, 125, 80), (215, 170, 120)],
    "black": [(30, 26, 36), (55, 50, 64), (85, 80, 96), (130, 125, 140)],
    "grey": [(80, 82, 92), (130, 132, 145), (180, 182, 195), (225, 226, 235)],
    "pale": [(170, 150, 120), (210, 195, 165), (236, 226, 202), (255, 250, 235)],
    "cooked": [(90, 45, 25), (150, 85, 45), (200, 130, 70), (240, 185, 120)],
}
R["frost"] = R["ice"]
R["shadow"] = R["dark"]
R["glow"] = R["cyan"]


def ramp_at(ramp, t):
    t = max(0.0, min(1.0, t)) * (len(ramp) - 1)
    i = min(int(t), len(ramp) - 2)
    return mix(ramp[i], ramp[i + 1], t - i)


def recolor(im, ramp, mode="grey", smax=0.28):
    """mode: grey = yalnız gri/metal pikseller, sat = yalnız renkli pikseller, all = dış hat dışında hepsi."""
    if isinstance(ramp, str):
        ramp = R[ramp]
    im = im.copy()
    px = im.load()
    sel = []
    for y in range(im.height):
        for x in range(im.width):
            c = px[x, y]
            if c[3] == 0 or is_out(c):
                continue
            s = sat(c)
            if (mode == "grey" and s <= smax) or (mode == "sat" and s > smax) or mode == "all":
                sel.append((x, y, lum(c)))
    if not sel:
        return im
    lo = min(v for _, _, v in sel)
    hi = max(v for _, _, v in sel)
    span = max(1.0, hi - lo)
    for x, y, v in sel:
        a = px[x, y][3]
        px[x, y] = ramp_at(ramp, (v - lo) / span) + (a,)
    return im


def outline(im):
    """Dış hat (40,25,47): saydam olup dolu bir komşusu olan piksellere."""
    im = im.copy()
    px = im.load()
    src = im.copy().load()
    w, h = im.size
    for y in range(h):
        for x in range(w):
            if src[x, y][3] == 0 and any(0 <= x + dx < w and 0 <= y + dy < h and src[x + dx, y + dy][3] > 0
                                         and not is_out(src[x + dx, y + dy])
                                         for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                px[x, y] = OUT + (255,)
    return im


def restyle(im):
    """Eski çizimi onaylı tarzda yeniden çizer: 14×14 içine sığar, koyu pikseller dış hat rengine çekilir,
    renkler dolgunlaşır (paletin 5 kademesine), dış hat eklenir, her sütunun üst pikseli açık vurgu alır."""
    im = im.convert("RGBA")
    bb = im.getbbox()
    if bb is None:
        return im
    im = im.crop(bb)
    if im.width > 14 or im.height > 14:
        k = 14.0 / max(im.width, im.height)
        im = im.resize((max(1, int(im.width * k)), max(1, int(im.height * k))), Image.NEAREST)
    can = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    can.alpha_composite(im, ((16 - im.width) // 2, (16 - im.height) // 2))
    px = can.load()
    for y in range(16):
        for x in range(16):
            r, g, b, a = px[x, y]
            if a < 90:
                px[x, y] = (0, 0, 0, 0)
                continue
            if lum((r, g, b)) < 42:
                px[x, y] = OUT + (255,)
                continue
            h_, s_, v_ = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
            s_ = min(1.0, s_ * 1.25 + 0.04) if s_ > 0.08 else s_
            v_ = round(min(1.0, v_ * 1.05) * 6) / 6.0
            r2, g2, b2 = colorsys.hsv_to_rgb(h_, s_, max(0.2, v_))
            px[x, y] = (int(r2 * 255), int(g2 * 255), int(b2 * 255), 255)
    can = outline(can)
    px = can.load()
    for x in range(16):                      # üst vurgu
        for y in range(16):
            c = px[x, y]
            if c[3] and not is_out(c):
                px[x, y] = mix(c, (255, 255, 255), 0.28) + (255,)
                break
            if c[3] and is_out(c):
                continue
    return can


def G(rows, pal):
    """Izgara çizimi: harf -> renk; dış hat kendiliğinden."""
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    px = im.load()
    for y, r in enumerate(rows):
        for x, ch in enumerate(r.ljust(16, ".")[:16]):
            if ch != ".":
                px[x, y] = pal[ch] + (255,)
    return outline(im)


def rune(elem, level):
    ramp = R.get(elem, R["rune"])
    st = R["stone"]
    pal = {"s": st[1], "S": st[2], "L": st[3], "d": st[0], "e": ramp[2], "E": ramp[3], "k": ramp[1]}
    glyph = {"power": ["....eE....", "...eEe....", "..eEEEe...", "....e....."],
             "defense": ["..eEEEe...", "..eEEEe...", "...eEe....", "....e....."],
             "fire": ["....e.....", "...eEe....", "..eEEEe...", "..eeEee..."],
             "ice": ["..e.e.e...", "...eEe....", "..eEEEe...", "...e.e...."],
             "lightning": ["....ee....", "...ee.....", "..eeEe....", "....e....."],
             "water": ["....e.....", "...eEe....", "..eEEEe...", "...eee...."],
             "nature": ["...eEe....", "..eEeEe...", "...eEe....", "....k....."],
             "light": ["..e.e.e...", "...eEe....", "..eEEEe...", "...eEe...."],
             "dark": ["...kkk....", "..k...k...", "..k.e.k...", "...kkk...."],
             "crystal": ["....e.....", "...eEe....", "...eEe....", "....e....."],
             "mana": ["...eEe....", "..eE.Ee...", "..eE.Ee...", "...eEe...."],
             "durability": ["..eeeee...", "..e...e...", "..e...e...", "..eeeee..."],
             "blank": ["..........", "..........", "..........", ".........."]}[elem if elem in (
                 "power", "defense", "fire", "ice", "lightning", "water", "nature", "light", "dark", "crystal",
                 "mana", "durability") else "blank"]
    rows = ["", "....ssssss....", "...sSSSSSSs...", "..sSLLSSSSSs..", "..sSL" + glyph[0][2:] + "s",
            "..sS" + glyph[1][1:] + "s", "..sS" + glyph[2][1:] + "s", "..sS" + glyph[3][1:] + "s",
            "..sSSSSSSSSs..", "..sSSSSSSSds..", "...sSSSSSds...", "....dddddd....", ""]
    rows = [r[:16] for r in rows]
    im = G(rows, pal)
    pxl = im.load()
    for i in range(int(level)):              # seviye noktaları
        x = 6 + i * 2
        pxl[x, 13] = R["light"][3] + (255,)
    return im


def pants(material):
    ramp = R.get(material, R["iron"])
    pal = {"a": ramp[1], "b": ramp[2], "c": ramp[3], "d": ramp[0], "w": R["leather"][1]}
    rows = ["", "", "...wwwwwwwwww...", "...abbbbbbbba...", "...abccbbbcba...", "...abcbbbbbba...",
            "...abbba.abba...", "...abbba.abba...", "...abbba.abba...", "...abbda.abda...", "...abbda.abda...",
            "...addda.addd...", "...ddddd.dddd...", ""]
    return G(rows, pal)


SEED_COL = {"wheat": (230, 200, 90), "corn": (250, 210, 60), "potato": (180, 130, 80), "carrot": (240, 130, 40),
            "onion": (220, 180, 200), "tomato": (220, 60, 50), "pumpkin": (240, 140, 40), "beans": (110, 170, 60),
            "rice": (240, 240, 220), "strawberry": (230, 50, 70), "blueberry": (70, 90, 210),
            "grape": (140, 70, 170), "watermelon": (70, 170, 70), "melon": (220, 200, 90),
            "cotton": (245, 245, 250), "herb": (90, 180, 80), "glowcap": (90, 220, 230),
            "ember_pepper": (240, 80, 30)}


def seed(crop):
    c = SEED_COL.get(crop, (150, 190, 90))
    pal = {"p": (222, 196, 150), "P": (240, 222, 186), "d": (170, 140, 96), "c": c, "C": mix(c, (255, 255, 255), 0.4)}
    rows = ["", "....dddddddd....", "....pPPPPPPp....", "...pPPPPPPPPp...", "...pPPcCCcPPp...",
            "...pPcCCCCcPp...", "...pPcCCCCcPp...", "...pPPcCCcPPp...", "...pPPPPPPPPp...", "...pPPPPPPPPp...",
            "...ppPPPPPPpp...", "....pppppppp....", ""]
    return G(rows, pal)


def glyph_overlay(im, ramp):
    """Parşömen ve kitapların köşesine öğe renginde küçük taş."""
    im = im.copy()
    px = im.load()
    r = R[ramp] if isinstance(ramp, str) else ramp
    for (x, y), c in (((12, 11), r[2]), ((13, 11), r[1]), ((12, 12), r[1]), ((13, 12), r[0]), ((12, 10), r[3])):
        px[x, y] = c + (255,)
    for (x, y) in ((11, 10), (11, 11), (11, 12), (12, 13), (13, 13), (14, 11), (14, 12), (12, 9), (13, 10)):
        if px[x, y][3] == 0:
            px[x, y] = OUT + (255,)
    return im


MARKS = [((1, 0), (0, 1), (1, 1), (2, 1), (1, 2)),            # artı
         ((0, 0), (2, 0), (1, 1), (0, 2), (2, 2)),            # çarpı
         ((0, 0), (1, 0), (2, 0), (0, 1), (2, 1), (0, 2), (1, 2), (2, 2)),   # halka
         ((1, 0), (0, 1), (2, 1), (1, 2)),                    # elmas
         ((0, 0), (1, 0), (2, 0), (1, 1), (1, 2)),            # T
         ((0, 2), (1, 1), (2, 0), (2, 1), (2, 2))]            # köşe


def mark(im, el, variant):
    """Büyü parşömenleri: sağ altta öğe renginde, her büyüde farklı biçimli küçük işaret."""
    im = im.copy()
    px = im.load()
    r = R[el]
    cells = MARKS[variant % len(MARKS)]
    ox, oy = 11, 10
    for x in range(ox - 1, ox + 4):
        for y in range(oy - 1, oy + 4):
            if 0 <= x < 16 and 0 <= y < 16:
                px[x, y] = OUT + (255,)
    for x in range(ox, ox + 3):
        for y in range(oy, oy + 3):
            px[x, y] = r[0] + (255,)
    for i, (cx, cy) in enumerate(cells):
        px[ox + cx, oy + cy] = (r[3] if i % 2 == 0 else r[2]) + (255,)
    return im


_SCROLLS = {}


def scroll_index(iid):
    from game.items import ITEMS
    el = scroll_elem(iid)
    if el not in _SCROLLS:
        _SCROLLS[el] = [k for k in ITEMS if k.startswith("scroll_") and scroll_elem(k) == el]
    lst = _SCROLLS[el]
    return lst.index(iid) if iid in lst else 0


MATS = ("bronze", "copper", "iron", "steel", "silver", "gold", "crystal", "star", "diamond", "emerald", "ruby",
        "sapphire", "amethyst", "obsidian", "starstone", "storm", "tide", "nomad", "polar", "jungle", "wyrm",
        "leather", "wood", "rune", "fire", "frost", "desert", "scale")
ELEMS = ("fire", "ice", "lightning", "water", "nature", "light", "dark", "crystal", "mana", "power", "defense",
         "durability")
CLOTH = ("nomad", "polar", "jungle")


def armor_icon(mat, part):
    ramp = {"desert": "straw", "scale": "wyrm"}.get(mat, mat)
    cloth = mat in CLOTH or mat == "leather"
    if part == "pants":
        return pants(ramp)
    base = {"helmet": "Helmet_1" if cloth else "Helmet_2", "chest": "Chestpiece_1" if cloth else "Chestpiece_2",
            "gloves": "Gauntlets_1" if cloth else "Gauntlets_2", "boots": "Boots_1" if cloth else "Boots_2",
            "shield": "Shield_3"}[part]
    if mat == "iron" and not cloth:
        return pk(base)
    return recolor(pk(base), ramp, "all" if cloth else "grey")


WEAPON = {"sword": ("Sword_1", "grey"), "heavy_sword": ("Sword_3", "grey"), "dagger": ("Knife", "grey"),
          "dual_daggers": ("Knife", "grey"), "war_axe": ("Axe_2", "grey"), "hand_axe": ("Axe_1", "grey"),
          "two_hand_axe": ("Axe_3", "grey"), "spear": ("Spear_1", "grey"), "long_spear": ("Spear_2", "grey"),
          "hammer": ("Hammer_2", "grey"), "light_hammer": ("Hammer_1", "grey"), "pickaxe": ("Pickaxe", "grey"),
          "axe": ("Axe_1", "grey")}

DIRECT = {
    # kaynaklar
    "wood": "Wood_Log", "flower": "Flower", "copper_ore": "Copper_Ore", "iron_ore": "Iron_Ore", "gold_ore": "Gold_Ore",
    "coal": "Coal", "diamond": "Diamond_1", "emerald": "Gem_1", "ruby": "Gem_2", "amethyst": "Gem_3",
    "crystal_shard": "Glass_Shard", "glass": "Glass_Shard", "ancient_coin": "Coin_Ancient", "relic": "Statue_1",
    "feather": "Feather", "wool": "Wool_Cluster_7", "cotton": "Wool_Cluster_7", "bone": "Bone", "fang": "Fang_1",
    "claw": "Claw_1", "monster_scale": "Monster_Scale", "slime_gel": "Slime", "bamboo": "Bamboo_1",
    "brick": "Brick", "leaves": "Leaf", "broad_leaf": "Leaf", "dry_twig": "Stick_1", "shrub_twig": "Stick_2",
    "herbs_bundle": "Herbs_Bundle", "healing_herb": "Herbs_Bundle", "fern_frond": "Leaf", "vine_strand": "Tree_Branch",
    "seed_pouch": "Gold_Sack_1",
    # malzemeler
    "rope": "Rope", "copper_ingot": "Copper_Ingot", "iron_ingot": "Iron_Ingot", "gold_ingot": "Gold_Ingot",
    "bronze_ingot": "Bronze_Ingot", "cloth": "Fabric_7", "hide": "Leather_Scrap", "leather": "Fabric_6",
    "spider_silk": "Spider_Web", "gear": "Gear", "spring": "Coil", "iron_nails": "Iron_Nails",
    "chain_link": "Chain_Link", "thread": "Thread", "needle": "Needle",
    # yiyecek ve içecek
    "toxic_mushroom": "Mushroom_1", "mushroom": "Mushroom_2", "raw_meat": "Meat_Raw_1", "cooked_meat": "Meat_Cooked_1",
    "raw_fish": "Fish_1", "corn": "Corn", "potato": "Potato", "carrot": "Carrot", "tomato": "Tomato",
    "banana": "Banana", "egg": "Egg", "bread": "Bread_1", "toast": "Toast", "croissant": "Croissant_1",
    "donut": "Donut", "cake": "Cake_1", "cheese": "Cheese_1", "apple": "Apple_2", "pumpkin_pie": "Pie",
    "forest_pie": "Pie", "fish_pie": "Pie", "vegetable_soup": "Bowl_Of_Soup_1", "mushroom_soup": "Bowl_Of_Soup_3",
    "porridge": "Bowl_Of_Soup_6", "rice_beans": "Bowl_Of_Soup_4", "stir_fry": "Bowl_Of_Soup_5",
    "snow_broth": "Bowl_Of_Soup_3", "swamp_stew": "Bowl_Of_Soup_2", "tropical_salad": "Bowl_Of_Soup_4",
    "rations": "Rations_Pack_1", "bowl_milk": "Milk_1", "herbal_tea": "Coffee_Cup_1", "full_canteen": "Canteen_1",
    "canteen": "Canteen_2", "boiled_water": "Water_Bottle",
    # tıbbi
    "bandage": "Bandage", "herbal_remedy": "Ointment_Tube_5", "medicine": "Pill_Bottle", "antidote": "Antidote_Vial",
    "first_aid_kit": "First_Aid_Kit", "salve": "Ointment_Tube_1",
    # iksirler
    "health_potion": "Potion_Red_1", "greater_health_potion": "Potion_Red_2", "mana_potion": "Potion_Blue_1",
    "greater_mana_potion": "Potion_Blue_2", "mana_tonic": "Potion_Blue_4", "stamina_tonic": "Potion_Yellow_1",
    "strong_antidote": "Potion_Green_2", "cure_potion": "Potion_Green_1", "cooling_potion": "Potion_Blue_3",
    "strength_potion": "Potion_Red_4", "vision_potion": "Potion_Yellow_2", "endurance_potion": "Potion_Yellow_3",
    "guard_potion": "Potion_Green_3", "speed_potion": "Potion_Yellow_4", "shadow_ward": "Potion_X_2",
    "arcane_elixir": "Potion_X_2", "purifying_draught": "Potion_Empty_3",
    # aletler
    "axe": "Axe_1", "pickaxe": "Pickaxe", "torch": "Torch", "miner_lantern": "Lantern", "fishing_rod": "Fishing_Rod",
    "shovel": "Shovel_1", "explorer_compass": "Compass", "telescope": "Telescope", "grappling_hook": "Grappling Hook",
    "padlock": "Padlock_1", "chest_key": "Key_1", "sickle": "Scythe_2",
    # silahlar
    "spear": "Spear_1", "katana": "Katana", "scythe": "Scythe_1", "mace": "Mace_1", "hunting_knife": "Knife",
    "throwing_knife": "Knife", "throwing_axe": "Axe_4", "slingshot": "Slingshot", "wood_bow": "Bow_1",
    "short_bow": "Bow_2", "long_bow": "Bow_3", "composite_bow": "Bow_4", "elemental_bow": "Bow_5",
    "steel_crossbow": "Crossbow", "crystal_staff": "Staff_2", "star_staff": "Staff_6", "warden_staff": "Staff_7",
    "rune_wand": "Wand_6", "club": "Tree_Branch", "arrow": "Arrow_1", "bolt": "Arrow_2",
    # zırh ve aksesuar
    "wood_shield": "Shield_1", "leather_shield": "Shield_4", "scale_shield": "Shield_2",
    "copper_ring": "Ring_1", "ruby_ring": "Ring_1", "sapphire_ring": "Ring_2", "emerald_ring": "Ring_3",
    "diamond_ring": "Ring_2", "mana_ring": "Ring_4", "amethyst_necklace": "Necklace_4", "explorer_amulet": "Necklace_2",
    "fang_necklace": "Necklace_1", "pearl_necklace": "Necklace_3", "dew_necklace": "Necklace_2",
    "silver_bracelet": "Bracelet_2", "sea_breath_bracelet": "Bracelet_3", "leather_belt": "Belt",
    "satiety_belt": "Belt", "wool_cape": "Cloak_White_1", "desert_cloak": "Cloak_Yellow_1",
    "wind_cape": "Cloak_Blue_2", "leather_satchel": "Backpack_2", "big_backpack": "Backpack_1",
    "claw_gloves": "Gauntlets_4", "bond_charm": "Necklace_3",
    # diğer
    "coin": "Coin_1", "gold_sack": "Gold_Sack_1", "old_crown": "Crown", "golden_chalice": "Golden_Chalice",
    "hand_mirror": "Mirror_1", "old_hourglass": "Old_Hourglass", "royal_scepter": "Imperial_Scepter_1",
    "small_statue": "Statue_2", "old_letter": "Letter_1", "wanted_poster": "Wanted_Poster",
    "pocket_watch": "Gold_Pocket_Watch", "recipe_scroll": "Scroll", "old_map": "Map", "ore_map": "Map",
    "burial_mask": "Mask_5", "scarab_amulet": "Necklace_2", "stone_idol": "Statue_1", "pet_leash": "Rope",
    # yerleştirilebilir
    "anvil": "Anvil", "chest": "Treasure_Chest_1", "lamp": "Lantern",
}
RECOLOR = {   # eşya -> (paket ikonu, rampa, kip)
    "tin_ore": ("Iron_Ore", "tin", "grey"), "silver_ore": ("Iron_Ore", "silver", "grey"),
    "sapphire": ("Gem_2", "sapphire", "all"), "starstone": ("Gem_1", "starstone", "all"),
    "crystal_ore": ("Diamond_Ore", "crystal", "sat"), "obsidian": ("Coal", "obsidian", "all"),
    "pearl": ("Gem_3", "pale", "all"), "golden_leaf": ("Leaf", "gold", "all"), "dry_leaves": ("Leaf", "orange", "all"),
    "heat_leaf": ("Leaf", "red", "all"), "swamp_leaf": ("Leaf", "jungle", "all"), "palm_leaf": ("Leaf", "green", "all"),
    "lichen_tuft": ("Leaf", "pale", "all"), "alpine_grass": ("Leaf", "nature", "all"),
    "tin_ingot": ("Iron_Ingot", "tin", "all"), "silver_ingot": ("Iron_Ingot", "silver", "all"),
    "steel_ingot": ("Iron_Ingot", "steel", "all"), "silver_alloy": ("Gold_Ingot", "silver", "all"),
    "gold_alloy": ("Gold_Ingot", "gold", "all"), "crystal_alloy": ("Gold_Ingot", "crystal", "all"),
    "star_alloy": ("Gold_Ingot", "star", "all"), "stone_brick": ("Brick", "stone", "all"),
    "polished_obsidian": ("Gem_3", "obsidian", "all"), "refined_crystal": ("Diamond_1", "crystal", "all"),
    "golem_core": ("Gem_3", "stone", "all"), "venom_gland": ("Slime", "venom", "all"),
    "wyrm_scale": ("Monster_Scale", "wyrm", "all"), "glow_mushroom": ("Mushroom_2", "cyan", "all"),
    "purple_mushroom": ("Mushroom_2", "purple", "all"), "cooked_fish": ("Fish_2", "cooked", "all"),
    "baked_potato": ("Potato", "cooked", "all"), "roasted_corn": ("Corn", "cooked", "sat"),
    "bowl_water": ("Bowl_Of_Soup_6", "water", "sat"), "warmth_potion": ("Potion_Red_3", "orange", "sat"),
    "ironskin_potion": ("Potion_Green_4", "iron", "sat"), "fire_ward": ("Potion_X_1", "fire", "sat"),
    "frost_ward": ("Potion_X_1", "ice", "sat"), "storm_ward": ("Potion_X_1", "lightning", "sat"),
    "prismatic_ward": ("Potion_X_1", "pink", "sat"),
    "fine_rod": ("Fishing_Rod", "copper", "grey"), "bronze_pickaxe": ("Pickaxe", "bronze", "grey"),
    "steel_pickaxe": ("Pickaxe", "steel", "grey"), "bronze_axe": ("Axe_1", "bronze", "grey"),
    "steel_axe": ("Axe_1", "steel", "grey"), "pruning_shears": ("Tongs", "steel", "grey"),
    "light_crossbow": ("Crossbow", "wood", "all"), "heavy_crossbow": ("Crossbow", "iron", "all"),
    "repeater": ("Crossbow", "steel", "all"),
    "desert_scimitar": ("Sword_2", "gold", "grey"), "frost_glaive": ("Spear_2", "ice", "grey"),
    "jungle_machete": ("Sword_2", "jungle", "grey"), "volcanic_maul": ("Hammer_2", "fire", "grey"),
    "swamp_trident": ("Spear_2", "tide", "grey"), "prism_blade": ("Sword_3", "prism", "grey"),
    "rune_blade": ("Sword_1", "rune", "grey"), "rune_spear": ("Spear_1", "rune", "grey"),
    "ember_fang": ("Knife", "fire", "grey"), "silk_whisper": ("Knife", "white", "grey"),
    "golem_hammer": ("Hammer_2", "stone", "all"), "venom_dagger": ("Knife", "venom", "grey"),
    "obsidian_dagger": ("Knife", "obsidian", "grey"),
    "star_charm": ("Necklace_4", "star", "sat"), "bone_charm": ("Necklace_1", "bone", "sat"),
    "heatstone_charm": ("Necklace_2", "fire", "sat"), "life_heart_brooch": ("Bracelet_1", "red", "sat"),
    "copper_brooch": ("Bracelet_1", "copper", "all"), "bronze_brooch": ("Bracelet_1", "bronze", "all"),
    "obsidian_mask": ("Mask_5", "obsidian", "all"), "jade_figurine": ("Statue_1", "emerald", "all"),
    "rusty_pick": ("Pickaxe", "rust", "grey"), "mech_gear_old": ("Gear", "rust", "all"),
    "miner_lamp_old": ("Lantern", "rust", "grey"), "spore_lantern": ("Lantern", "green", "sat"),
    "farmer_sickle_old": ("Scythe_2", "rust", "grey"), "frozen_horn": ("Fang_1", "ice", "all"),
    "ember_relic": ("Statue_2", "fire", "all"), "glow_relic": ("Statue_2", "cyan", "all"),
    "star_fragment_relic": ("Gem_1", "star", "all"), "pet_collar": ("Belt", "red", "all"),
    "pet_bandana_red": ("Fabric_1", "red", "all"), "pet_bandana_blue": ("Fabric_2", "blue", "all"),
    "pet_bandana_gold": ("Fabric_5", "gold", "all"), "wool_scarf": ("Fabric_1", "red", "all"),
    "wyrm_scale_chest": ("Chestpiece_4", "wyrm", "all"), "explorer_jacket": ("Chestpiece_1", "nomad", "all"),
    "straw_hat": ("Helmet_1", "straw", "all"), "beech_wood": ("Wood_Log", "brown", "all"),
}
WOODS = {"pine_wood": "brown", "palm_wood": "straw", "jungle_wood": "jungle", "swamp_wood": "black",
         "maple_wood": "red", "birch_wood": "pale", "heartwood": "wyrm", "dry_wood": "pale",
         "acacia_wood": "orange", "baobab_wood": "grey"}
FLOWERS = {"sky_petal": "cyan", "lotus_flower": "pink", "edelweiss_flower": "white", "orchid": "purple",
           "ember_petal": "fire", "poppy": "red", "buttercup": "yellow", "cornflower": "blue", "water_lily": "pink",
           "alpine_aster": "purple", "desert_bloom": "orange", "ash_lily": "white", "autumn_crocus": "purple",
           "hibiscus": "red"}
FISH = {"fish_carp": "bronze", "fish_perch": "green", "fish_trout": "pink", "fish_pike": "jungle",
        "fish_catfish": "brown", "fish_mudfish": "black", "fish_salmon": "orange", "fish_icefish": "ice",
        "fish_tilapia": "grey", "fish_piranha": "red", "fish_sardine": "silver", "fish_cod": "pale",
        "fish_clownfish": "orange", "fish_golden_carp": "gold", "fish_ghost_koi": "white",
        "fish_crystal_fish": "crystal", "fish_coelacanth": "blue", "any_fish": "grey"}
GEM_RAMP = {"diamond": "diamond", "emerald": "emerald", "ruby": "ruby", "sapphire": "sapphire",
            "amethyst": "amethyst", "starstone": "starstone"}
ARROW_RAMP = {"pierce_arrow": "steel", "heavy_arrow": "iron", "fire_arrow": "fire", "ice_arrow": "ice",
              "poison_arrow": "venom", "storm_arrow": "lightning", "thorn_arrow": "nature",
              "crystal_arrow": "crystal", "rune_arrow": "rune", "obsidian_arrow": "obsidian",
              "frost_shard_arrow": "ice", "bone_arrow": "bone", "pierce_bolt": "steel", "frost_bolt": "ice",
              "fire_bolt": "fire"}
SHIELD_RAMP = {"bronze": "bronze", "steel": "steel", "crystal": "crystal", "copper": "copper", "iron": "iron",
               "silver": "silver", "gold": "gold", "obsidian": "obsidian", "rune": "rune", "fire": "fire",
               "frost": "ice", "storm": "storm", "desert": "straw", "jungle": "jungle"}
SCROLL_ELEM = {"fire": "fire", "flame": "fire", "flaming": "fire", "ice": "ice", "frost": "ice", "freezing": "ice", "shock": "lightning",
               "thunder": "lightning", "chain": "lightning", "electric": "lightning", "lightning": "lightning",
               "charged": "lightning", "water": "water", "tidal": "water", "healing_water": "water",
               "pressure": "water", "root": "nature", "vine": "nature", "natural": "nature", "plant": "nature",
               "thorn": "nature", "nature": "nature", "light": "light", "purification": "light",
               "healing": "light", "smite": "light", "shadow": "dark", "dark": "dark", "energy_drain": "dark",
               "crystal": "crystal", "energy_reflect": "crystal"}


def scroll_elem(iid):
    k = iid[len("scroll_"):]
    for key in sorted(SCROLL_ELEM, key=len, reverse=True):
        if k.startswith(key):
            return SCROLL_ELEM[key]
    return "rune"


STAFF_BASE = {1: "Wand_1", 2: "Staff_Short_1", 3: "Staff_4"}      # büyü asası: kademeye göre boy
MASTER_BASE = "Staff_6"                                            # Usta Asa: büyük yuvarlak taşlı asa
_STAFF_IDX = {}


def staff_icon(iid):
    """v1.0.0.3.7 asa sistemi: büyü asası = kademeye göre paketteki değnek/kısa asa/asa, taşı okul renginde,
    sağ altta büyüye özgü işaret; yeni Usta Asalar = paketteki büyük asa, taşı okul renginde."""
    from game.items import ITEMS
    d = ITEMS.get(iid) or {}
    if d.get("sub") != "spell_staff":
        return None
    sc = d.get("master") or d.get("school")
    if sc not in R:
        return None
    if d.get("master"):
        if iid.startswith("master_staff_"):
            return recolor(pk(MASTER_BASE), sc, "sat")
        if iid in DIRECT:                                        # eski 4 asa: kendi biçimi, taşı okul renginde
            return recolor(pk(DIRECT[iid]), sc, "sat")
        return None
    from game.v110 import spells as SP
    sid = d.get("cast")
    sp_ = SP.SPELLS.get(sid) or {}
    if sc not in _STAFF_IDX:
        _STAFF_IDX[sc] = [k for k in SP.SPELLS if SP.SPELLS[k]["school"] == sc]
    lst = _STAFF_IDX[sc]
    base = STAFF_BASE.get(sp_.get("tier", 1), "Wand_1")
    return mark(recolor(pk(base), sc, "sat"), sc, lst.index(sid) if sid in lst else 0)


# ------------------------------------------------------------------ v1.0.0.3.7 sıvı, boya, gaz eşyaları
LQ_TONES = {"water": ((120, 200, 230), (60, 150, 210), (32, 100, 180), (18, 60, 130)),
            "mana": ((200, 156, 250), (150, 88, 234), (104, 42, 198), (58, 16, 124)),
            "energy": ((255, 238, 122), (248, 204, 44), (220, 156, 14), (150, 92, 0)),
            "satiety": ((255, 188, 220), (240, 124, 182), (210, 74, 144), (132, 30, 90)),
            "shadow": ((150, 150, 172), (96, 96, 118), (56, 56, 74), (24, 24, 34))}


def lq_ramp(grp):
    """Sıvının koyu -> açık rampası; karışım iki rengin ortası."""
    from game.v1037.liquids37 import MIX_TONES
    if grp in MIX_TONES:
        t = list(MIX_TONES[grp])
    else:
        t = list(LQ_TONES[grp])
    return [tuple(int(v) for v in c) for c in reversed(t)]


def gas_ramp(kind):
    from game.v1036_fluids import GASES
    c = tuple(int(v * 255) for v in GASES[kind]["color"])
    if kind == "shadow_gas":
        c = (70, 66, 90)
    return [mix(c, (20, 16, 28), 0.55), mix(c, (20, 16, 28), 0.2), c, mix(c, (255, 255, 255), 0.45)]


def bucket_icon(grp=None):
    pal = {"m": (96, 100, 116), "M": (150, 156, 172), "h": (205, 210, 222), "d": (66, 68, 82)}
    rows = ["", "....dddddddd....", "...d........d...", "..d..........d..",
            "..mMMMMMMMMMMm..", "..mhhhhhhhhhhm..", "..mMMMMMMMMMMm..", "...mMMMMMMMMm...",
            "...mMhMMMMMMm...", "...mMhMMMMMMm...", "...mMMMMMMMMm...", "....mMMMMMMm....",
            "....mmmmmmmm....", ""]
    if grp is not None:
        r = lq_ramp(grp)
        pal.update({"a": r[1], "b": r[2], "c": r[3]})
        rows[4] = "..mhhhhhhhhhhm.."
        rows[5] = "..mbcbbbbbcbbm.."
        rows[6] = "..mabbbcbbbbam.."
        rows[7] = "...maabbbbaam..."
    return G(rows, pal)


def mask_icon():
    pal = {"k": (58, 60, 66), "K": (96, 100, 108), "g": (150, 220, 235), "G": (220, 250, 255), "f": (120, 110, 90),
           "F": (170, 156, 120), "s": (80, 70, 60)}
    rows = ["", "...ssssssssss...", "..sKKKKKKKKKKs..", ".sKKkKKKKKKkKKs.", ".sKgGgKKKKgGgKs.",
            ".sKggGKKKKggGKs.", ".sKKggKKKKggKKs.", "..sKKKKkkKKKKs..", "...sKKkFFkKKs...",
            "....skfFFfks....", "....sfFFFFfs....", "....sfFkkFfs....", ".....sffffs.....", "......ssss......"]
    return G(rows, pal)


def filter_icon():
    pal = {"k": (58, 60, 66), "K": (110, 114, 124), "f": (120, 110, 90), "F": (176, 160, 122), "h": (210, 196, 160)}
    rows = ["", "", ".....kkkkkk.....", "....kKKKKKKk....", "....kffffffk....", "....kFhFFhFk....",
            "....kFFhhFFk....", "....kFhFFhFk....", "....kFFhhFFk....", "....kffffffk....",
            "....kKKKKKKk....", ".....kkkkkk.....", ""]
    return G(rows, pal)


def liquid_icon(iid):
    from game.items import ITEMS
    d = ITEMS.get(iid) or {}
    if iid == "bucket":
        return bucket_icon()
    if iid.startswith("bucket_") and d.get("liquid"):
        return bucket_icon(d["liquid"])
    if iid.startswith("potion_") and d.get("liquid"):
        return recolor(pk("Potion_Blue_1"), lq_ramp(d["liquid"]), "sat")
    if iid.startswith("dye_") and d.get("dye"):
        return recolor(pk("Antidote_Vial"), lq_ramp(d["dye"]), "all")
    if iid == "gas_mask":
        return mask_icon()
    if iid == "gas_filter":
        return filter_icon()
    if iid == "gas_flask":
        return pk("Potion_Empty_3")
    if iid.startswith("gas_bomb_") and d.get("gas"):
        return recolor(pk("Potion_Empty_3"), gas_ramp(d["gas"]), "all")
    plants = {"violet_lily": ("Flower", "mana", "sat"), "gold_reed": ("Bamboo_1", "energy", "all"),
              "rose_lotus": ("Flower", "satiety", "sat"), "dusk_moss": ("Leaf", "shadow", "all")}
    if iid in plants:
        b, grp, m = plants[iid]
        return recolor(pk(b), lq_ramp(grp), m)
    return None


def make(iid, orig):
    """(ikon, kaynak) — kaynak: "paket", "paket+boya", "çizim", "yeniden çizim"."""
    st = staff_icon(iid)
    if st is not None:
        return st, "paket+boya"
    lq = liquid_icon(iid)
    if lq is not None:
        return lq, ("çizim" if iid == "bucket" or iid.startswith("bucket_") or iid in ("gas_mask", "gas_filter")
                    else "paket+boya")
    if iid in DIRECT:
        return pk(DIRECT[iid]), "paket"
    if iid in RECOLOR:
        n, r, m = RECOLOR[iid]
        return recolor(pk(n), r, m), "paket+boya"
    if iid in WOODS:
        return recolor(pk("Wood_Log"), WOODS[iid], "all"), "paket+boya"
    if iid in FLOWERS:
        return recolor(pk("Flower"), FLOWERS[iid], "sat"), "paket+boya"
    if iid in FISH:
        return recolor(pk("Fish_1"), FISH[iid], "all"), "paket+boya"
    if iid in ARROW_RAMP:
        return recolor(pk("Arrow_2" if "bolt" in iid else "Arrow_1"), ARROW_RAMP[iid], "grey"), "paket+boya"
    if iid.startswith("raw_") and iid[4:] in GEM_RAMP:
        return recolor(pk("Diamond_Ore"), GEM_RAMP[iid[4:]], "sat"), "paket+boya"
    if iid.startswith("seed_"):
        return seed(iid[5:]), "çizim"
    if iid == "blank_rune":
        return rune("blank", 0), "çizim"
    if iid.startswith("rune_") and iid[-1].isdigit():
        return rune(iid[5:-2], int(iid[-1])), "çizim"
    if iid.startswith(("spellbook_", "grimoire_")):
        el = iid.split("_", 1)[1]
        base = "Book_1" if iid.startswith("spellbook") else "Book_11"
        return glyph_overlay(recolor(pk(base), el, "sat"), el), "paket+boya"
    if iid.startswith("scroll_"):
        el = scroll_elem(iid)
        pale = [mix(c, (255, 240, 200), 0.45) for c in R[el]]
        return mark(recolor(pk("Scroll"), pale, "sat"), el, scroll_index(iid)), "paket+boya"
    if iid == "ancient_scroll":
        return recolor(pk("Scroll"), "straw", "all"), "paket+boya"
    parts = iid.split("_")
    # zırh: <malzeme>_<parça>
    if parts[-1] in ("helmet", "chest", "gloves", "pants", "boots") and "_".join(parts[:-1]) in MATS:
        return armor_icon("_".join(parts[:-1]), parts[-1]), ("çizim" if parts[-1] == "pants" else "paket+boya")
    if parts[-1] == "shield" and "_".join(parts[:-1]) in SHIELD_RAMP:
        return recolor(pk("Shield_3"), SHIELD_RAMP["_".join(parts[:-1])], "grey"), "paket+boya"
    # silah/alet: <malzeme>_<tür>
    for kind, (base, mode) in sorted(WEAPON.items(), key=lambda kv: -len(kv[0])):
        if iid.endswith("_" + kind):
            mat = iid[:-len(kind) - 1]
            if mat in R:
                return recolor(pk(base), mat, mode), "paket+boya"
    if orig is not None:
        return restyle(orig), "yeniden çizim"
    return None, None


def build(sheet=None):
    from game.game_state import Game
    from game.items import ITEMS
    Game(seed=1)                                      # bütün sürüm eklerinin eşyaları kaydolsun
    os.makedirs(ORIG, exist_ok=True)
    stats = {}
    report = []
    for iid, it in ITEMS.items():
        src_path = os.path.join(ORIG, "icon_%s.png" % iid)
        cur = os.path.join(SPR, "icon_%s.png" % iid)
        if not os.path.exists(src_path) and os.path.exists(cur):
            Image.open(cur).save(src_path)            # ilk çalıştırmada eski ikon saklanır (yeniden çizim kaynağı)
        orig = Image.open(src_path).convert("RGBA") if os.path.exists(src_path) else None
        im, how = make(iid, orig)
        if im is None:
            continue
        im.save(cur, optimize=True)
        stats[how] = stats.get(how, 0) + 1
        report.append((it.get("cat", "other"), iid, it.get("name", iid), im, how))
    for pack in ("fantezi", "dogal"):                 # doku paketleri eşya ikonlarını ezmesin
        d = os.path.join(ROOT, "assets", "packs", pack)
        for iid in ITEMS:
            p = os.path.join(d, "icon_%s.png" % iid)
            if os.path.exists(p):
                os.remove(p)
    if sheet:
        draw_sheet(report, sheet)
    with open(os.path.join(ROOT, "assets", "source", "item_icons_v1037.json"), "w", encoding="utf-8") as f:
        json.dump({iid: how for _, iid, _, _, how in report}, f, ensure_ascii=False, indent=0)
    return stats


CAT_TR = [("weapon", "Silah"), ("armor", "Zırh"), ("ammo", "Mühimmat"), ("tool", "Alet"), ("magic", "Büyü"),
          ("potion", "İksir"), ("medical", "Tıbbi"), ("drink", "İçecek"), ("food", "Yemek"),
          ("resource", "Kaynak"), ("material", "Malzeme"), ("accessory", "Aksesuar"),
          ("placeable", "Yerleştirilebilir"), ("other", "Diğer")]


def draw_sheet(report, path, cols=28, s=3):
    fr = os.path.join(ROOT, "assets", "fonts", "FiraSans-Bold.ttf")
    ft = os.path.join(ROOT, "assets", "fonts", "Bitter-ExtraBold.ttf")
    F = ImageFont.truetype(ft, 26)
    Fs = ImageFont.truetype(fr, 15)
    cell = 16 * s + 10
    rows = []
    for cat, name in CAT_TR:
        items = [r for r in report if r[0] == cat]
        if items:
            rows.append((name, items))
    H = 20
    for _, items in rows:
        H += 44 + ((len(items) + cols - 1) // cols) * cell + 12
    W = cols * cell + 40
    im = Image.new("RGB", (W, H), (52, 60, 78))
    d = ImageDraw.Draw(im)
    y = 14
    for name, items in rows:
        d.text((20, y), "%s (%d)" % (name, len(items)), font=F, fill=(240, 236, 228))
        y += 40
        for i, (_, iid, nm, ic, how) in enumerate(items):
            x = 20 + (i % cols) * cell
            yy = y + (i // cols) * cell
            d.rectangle((x, yy, x + cell - 6, yy + cell - 6), fill=(70, 82, 106), outline=(40, 46, 60))
            b = ic.resize((16 * s, 16 * s), Image.NEAREST)
            im.paste(b, (x + 2, yy + 2), b)
        y += ((len(items) + cols - 1) // cols) * cell + 12
    d.text((W - 20, 14), "Toplam %d eşya" % len(report), font=Fs, fill=(220, 225, 235), anchor="ra")
    im.save(path, optimize=True)


if __name__ == "__main__":
    sheet = sys.argv[sys.argv.index("--sheet") + 1] if "--sheet" in sys.argv else None
    print(build(sheet))
