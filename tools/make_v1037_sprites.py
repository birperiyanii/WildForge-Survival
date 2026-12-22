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
