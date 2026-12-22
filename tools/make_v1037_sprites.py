"""v1.0.0.3.7: taş/tuğla yapı dokuları ve yeni eşya ikonları (16×16 piksel). Çalıştır: python tools/make_v1037_sprites.py
Ahşap dokuların şekli (saydamlık) korunur, desen malzemeye göre yeniden boyanır; ikonlar mevcut ikonlardan türetilir."""
import os
import random

from PIL import Image, ImageEnhance

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPR = os.path.join(ROOT, "assets", "sprites")


def _lum(c):
    return (0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2]) / 255.0


def _mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


STONE = {"mortar": (92, 92, 96), "a": (136, 138, 142), "b": (176, 178, 182), "hl": (206, 208, 212)}
BRICK = {"mortar": (196, 180, 160), "a": (150, 64, 46), "b": (186, 88, 60), "hl": (212, 120, 86)}
SLATE = {"mortar": (52, 58, 70), "a": (78, 86, 102), "b": (104, 114, 132), "hl": (138, 148, 166)}
TILES = {"mortar": (120, 50, 34), "a": (170, 76, 48), "b": (204, 104, 66), "hl": (230, 140, 96)}


def repaint(src, pal, bw, bh, seed, vertical=False):
    im = src.convert("RGBA")
    w, h = im.size
    px = im.load()
    rng = random.Random(seed)
    shade = {}
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            u, v = (y, x) if vertical else (x, y)
            row = v // bh
            off = (bw // 2) if row % 2 else 0
            col = (u + off) // bw
            edge = (v % bh == bh - 1) or ((u + off) % bw == bw - 1)
            if edge:
                c = pal["mortar"]
            else:
                key = (row, col)
                if key not in shade:
                    shade[key] = rng.random()
                t = 0.25 + 0.6 * shade[key] + 0.25 * (_lum((r, g, b)) - 0.45)
                c = _mix(pal["a"], pal["b"], max(0.0, min(1.0, t)))
                if v % bh == 0:
                    c = _mix(c, pal["hl"], 0.5)
            px[x, y] = c + (a,)
    return im


PIECES = {  # ad: (taş blok w,h ; tuğla w,h ; dikey)
    "wall_face": ((6, 4), (4, 2), False), "wall_cap_h": ((6, 3), (4, 3), False),
    "wall_cap_v": ((3, 6), (3, 4), True), "wall_post": ((6, 6), (6, 6), False),
    "wall_h": ((6, 4), (4, 2), False), "wall_v": ((6, 4), (4, 2), True),
    "floor_inner": ((8, 8), (4, 2), False), "wood_fence": ((5, 4), (4, 2), False),
    "wood_fence_v": ((5, 4), (4, 2), True),
}


def make_mats():
    n = 0
    for name, (st, br, vert) in PIECES.items():
        src = Image.open(os.path.join(SPR, name + ".png"))
        repaint(src, STONE, st[0], st[1], hash(name) & 0xFFFF, vert).save(os.path.join(SPR, name + "__stone.png"))
        repaint(src, BRICK, br[0], br[1], hash(name) & 0xFFF, vert).save(os.path.join(SPR, name + "__brick.png"))
        n += 2
    roof = Image.open(os.path.join(SPR, "wood_roof.png"))
    repaint(roof, SLATE, 4, 3, 11).save(os.path.join(SPR, "wood_roof__stone.png"))
    repaint(roof, TILES, 3, 3, 12).save(os.path.join(SPR, "wood_roof__brick.png"))
    return n + 2


def tint(im, rgb, k=0.75):
    im = im.convert("RGBA")
    px = im.load()
    for y in range(im.size[1]):
        for x in range(im.size[0]):
            r, g, b, a = px[x, y]
            if a:
                l = _lum((r, g, b))
                c = _mix((int(rgb[0] * l * 1.4), int(rgb[1] * l * 1.4), int(rgb[2] * l * 1.4)), (r, g, b), 1 - k)
                px[x, y] = tuple(min(255, v) for v in c) + (a,)
    return im


def icon(name):
    return Image.open(os.path.join(SPR, "icon_%s.png" % name)).convert("RGBA")


def save_icon(im, name):
    im.save(os.path.join(SPR, "icon_%s.png" % name))


def make_icons():
    out = {}
    out["beech_wood"] = tint(icon("wood"), (205, 160, 110), 0.6)
    out["dry_wood"] = ImageEnhance.Color(tint(icon("wood"), (150, 135, 110), 0.7)).enhance(0.4)
    base_leaf = icon("fiber") if os.path.exists(os.path.join(SPR, "icon_fiber.png")) else icon("wood")
    out["leaves"] = tint(base_leaf, (90, 170, 60), 0.85)
    out["palm_leaf"] = tint(base_leaf, (120, 190, 70), 0.85).transpose(Image.FLIP_LEFT_RIGHT)
    out["pine_cone"] = tint(icon("acorn"), (130, 86, 50), 0.8)
    out["ice"] = tint(icon("stone"), (170, 220, 255), 0.85)
    br = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    brick = repaint(Image.new("RGBA", (12, 8), (200, 100, 60, 255)), BRICK, 4, 2, 7)
    br.paste(brick, (2, 5))
    px = br.load()
    for x in range(1, 15):
        px[x, 4] = (70, 30, 20, 255)
        px[x, 13] = (70, 30, 20, 255)
    for y in range(4, 14):
        px[1, y] = (70, 30, 20, 255)
        px[14, y] = (70, 30, 20, 255)
    out["brick"] = br
    for gem in ("diamond", "emerald", "ruby", "sapphire", "amethyst", "starstone"):
        if not os.path.exists(os.path.join(SPR, "icon_%s.png" % gem)):
            continue
        rock = ImageEnhance.Brightness(icon("stone")).enhance(0.85)
        g = icon(gem).resize((10, 10), Image.NEAREST)
        g = ImageEnhance.Color(g).enhance(0.75)
        rock.alpha_composite(g, (5, 2))
        out["raw_" + gem] = rock
    for k, im in out.items():
        save_icon(im, k)
    return len(out)


if __name__ == "__main__":
    print("dokular:", make_mats(), "ikonlar:", make_icons())


# ---------------------------------------------------------------------------- yollar, araçlar, sancak, NPC'ler
ROAD_COL = {
    "road_dirt": ((138, 106, 68), (112, 84, 52), None), "road_stone": ((150, 150, 154), (112, 112, 118), "block"),
    "road_forest": ((106, 90, 58), (82, 70, 44), "leaf"), "road_pass": ((128, 120, 114), (96, 90, 86), "block"),
    "road_desert": ((206, 176, 118), (176, 146, 94), None), "road_bridge": ((160, 112, 66), (110, 74, 40), "plank"),
    "road_boardwalk": ((176, 132, 82), (128, 92, 56), "plank"), "road_swamp": ((96, 96, 60), (70, 70, 44), "plank"),
    "road_tunnel": ((80, 74, 78), (56, 52, 56), "block"), "road_crystal": ((138, 200, 216), (96, 150, 170), "block"),
}


def make_roads():
    out = []
    for rid, (a, b, pat) in ROAD_COL.items():
        rng = random.Random(rid)
        im = Image.new("RGBA", (16, 16))
        px = im.load()
        for y in range(16):
            for x in range(16):
                t = rng.random()
                c = _mix(a, b, t * 0.5)
                if pat == "block" and (x % 8 == 7 or y % 4 == 3):
                    c = _mix(c, b, 0.8)
                if pat == "plank" and y % 4 == 3:
                    c = b
                if pat == "leaf" and rng.random() < 0.08:
                    c = (70, 110, 50)
                if x in (0, 15) and pat != "plank":
                    c = _mix(c, b, 0.6)
                px[x, y] = c + (255,)
        im.save(os.path.join(SPR, rid + ".png"))
        ic = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
        ic.paste(im.resize((12, 12), Image.NEAREST), (2, 2))
        q = ic.load()
        for i in range(1, 15):
            for (x, y) in ((i, 1), (i, 14), (1, i), (14, i)):
                q[x, y] = (40, 30, 20, 255)
        save_icon(ic, rid)
        out.append(rid)
    cart = icon("minecart")
    for vid, col in (("hand_cart", (180, 140, 90)), ("cargo_cart", (150, 110, 70)), ("horse_cart", (190, 120, 70)),
                     ("caravan_wagon", (220, 200, 160))):
        save_icon(tint(cart, col, 0.55), vid)
        out.append(vid)
    bn = Image.open(os.path.join(SPR, "v_banner.png")).convert("RGBA")
    bn.thumbnail((16, 16), Image.NEAREST)
    ic = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    ic.alpha_composite(bn, ((16 - bn.width) // 2, 16 - bn.height))
    save_icon(ic, "settlement_banner")
    hl = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    ring = icon("amethyst_necklace") if os.path.exists(os.path.join(SPR, "icon_amethyst_necklace.png")) else icon("relic")
    save_icon(tint(ring, (230, 190, 90), 0.5), "heirloom")
    return len(out) + 2


def make_npcs():
    import sys
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import make_v040 as M
    from pixelart import ramp, PANTS, GOLD, CLOTH
    looks = {
        "tailor": {"shirt": ramp("4a1040", "6e1a5e", "94287e", "b844a0", "d870c0"), "pants": PANTS, "hat": "band",
                   "scarf": GOLD},
        "tanner": {"shirt": ramp("3a2010", "5a341a", "7a4a26", "9a6036", "b87e50"), "pants": PANTS, "hat": None,
                   "apron": ramp("2a1a10", "3e2818", "553822", "6e4a2e")},
        "alchemist": {"shirt": ramp("10303a", "1a4a5a", "28687a", "3a8898", "5aa8b4"), "pants": PANTS,
                      "hat": "hood_white"},
        "librarian": {"shirt": ramp("20203a", "30305a", "44447a", "5c5c9a", "7c7cb8"), "pants": PANTS, "hat": None,
                      "sash": GOLD},
        "archaeologist": {"shirt": ramp("5a4a20", "7a6830", "9a8642", "b8a45a", "d4c27a"), "pants": PANTS,
                          "hat": "straw"},
        "jeweler": {"shirt": ramp("3a0a1a", "5a1228", "7e1e3a", "a2304e", "c64a68"), "pants": PANTS, "hat": "turban",
                    "sash": GOLD},
        "mason": {"shirt": ramp("3a3a3a", "565656", "727272", "8e8e8e", "aaaaaa"), "pants": PANTS, "hat": "cap_red",
                  "apron": ramp("3a3a30", "52524a", "6a6a60", "828276")},
    }
    n = 0
    for prof, look in looks.items():
        for d in ("down", "up", "right"):
            for f in range(3):
                c = M.Canvas(16, 24, 1)
                M.person(d, f, look)(c)
                c.img.save(os.path.join(SPR, "npc_%s_%s_%d.png" % (prof, d, f)))
                n += 1
                if d == "right":
                    c.img.transpose(Image.FLIP_LEFT_RIGHT).save(os.path.join(SPR, "npc_%s_left_%d.png" % (prof, f)))
                    n += 1
    return n


if __name__ == "__main__":
    print("yollar/araçlar:", make_roads(), "npc:", make_npcs())
