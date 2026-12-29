"""1.0.0.4.3: Pencere, Sütun, Basamak ve Bahçe Kapısı dünya çizimleri ve ikonları; 26 odunda mobilya, sal, tekne ve yapı
parçası ikonları; reçine, balmumu; çerçeveli hayvan yatağı; granit, diorit, andezit kayaları.
python tools/make_v1043_pieces.py [önizleme.png]"""
import importlib.util as _u
import os
import random
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]
SPR = os.path.join(ROOT, "assets", "sprites")
YT = os.path.join(ROOT, "assets", "packs", "yenitarz")
O = (38, 26, 38, 255)
W = [(92, 58, 34, 255), (132, 88, 50, 255), (170, 120, 72, 255), (204, 158, 104, 255)]      # meşe
G = [(96, 156, 190, 255), (150, 206, 228, 255), (206, 238, 248, 255)]
R = [(150, 126, 84, 255), (204, 182, 132, 255)]


def new(w, h):
    return Image.new("RGBA", (w, h))


def rect(im, x0, y0, x1, y1, c):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if 0 <= x < im.width and 0 <= y < im.height:
                im.putpixel((x, y), c)


def grain(im, x0, y0, x1, y1, seed, n=10):
    r = random.Random(seed)
    for _ in range(n):
        x, y = r.randint(x0, x1), r.randint(y0, y1)
        for i in range(r.randint(2, 4)):
            if x + i <= x1:
                im.putpixel((x + i, y), W[1])


def window():
    im = new(16, 30)
    rect(im, 0, 0, 15, 15, W[2])                                    # üst yüz (duvarın kalınlığı)
    rect(im, 0, 0, 15, 0, W[3]); rect(im, 0, 7, 15, 7, W[1]); rect(im, 0, 15, 15, 15, W[1])
    grain(im, 1, 2, 14, 13, 5)
    rect(im, 0, 16, 15, 29, W[1])
    rect(im, 0, 16, 15, 16, W[0]); rect(im, 0, 29, 15, 29, O)
    rect(im, 2, 18, 13, 26, O)                                      # cam çerçevesi
    rect(im, 3, 19, 12, 25, G[1])
    rect(im, 3, 24, 12, 25, G[0])
    for i in range(5):
        for d in (0, 1):
            x, y = 4 + i + d, 23 - i
            im.putpixel((x, y), G[2])
    rect(im, 7, 19, 8, 25, W[3]); rect(im, 3, 22, 12, 22, W[3])     # kayıt
    rect(im, 1, 27, 14, 27, W[3])
    return im


def pillar():
    im = new(16, 30)
    rect(im, 3, 1, 12, 9, O)
    rect(im, 4, 2, 11, 8, W[2]); rect(im, 4, 2, 11, 2, W[3])
    rect(im, 6, 4, 9, 6, W[1]); im.putpixel((7, 5), W[0]); im.putpixel((8, 5), W[0])       # yaş halkası
    rect(im, 3, 9, 12, 29, O)
    rect(im, 4, 10, 11, 28, W[2])
    rect(im, 4, 10, 5, 28, W[3]); rect(im, 10, 10, 11, 28, W[1])
    for y in (13, 14, 24, 25):
        rect(im, 3, y, 12, y, W[0] if y in (14, 25) else W[1])
    rect(im, 2, 26, 13, 29, O); rect(im, 3, 27, 12, 28, W[1]); rect(im, 3, 27, 12, 27, W[3])
    return im


def step():
    im = new(16, 16)
    for i, (y, c) in enumerate(((1, W[3]), (6, W[2]), (11, W[2]))):       # üç basamak, yukarı doğru
        rect(im, 0, y, 15, y + 4, O)
        rect(im, 1, y, 14, y + 2, c)
        rect(im, 1, y, 14, y, W[3])
        rect(im, 1, y + 3, 14, y + 3, W[0])
    grain(im, 2, 2, 12, 3, 1, 2); grain(im, 2, 7, 12, 8, 2, 2); grain(im, 2, 12, 12, 13, 3, 2)
    return im


def gate(opened, vert):
    im = new(16, 18)
    if not vert:
        for x in (0, 13):
            rect(im, x, 2, x + 2, 17, O); rect(im, x + 1, 3, x + 1, 16, W[2]); im.putpixel((x + 1, 3), W[3])
        if not opened:
            for y in (5, 11):
                rect(im, 3, y, 12, y + 2, O); rect(im, 3, y + 1, 12, y + 1, W[2])
            for x in (4, 7, 10):
                rect(im, x, 3, x + 1, 15, W[3]); rect(im, x + 1, 3, x + 1, 15, W[1])
            rect(im, 11, 8, 12, 9, R[1])
        else:
            rect(im, 3, 4, 5, 17, O); rect(im, 4, 5, 4, 16, W[3]); rect(im, 4, 8, 4, 8, W[0]); rect(im, 4, 13, 4, 13, W[0])
            im.putpixel((3, 9), R[1])
    else:
        rect(im, 6, 0, 9, 6, O); rect(im, 7, 1, 8, 5, W[2]); rect(im, 7, 1, 8, 1, W[3])
        rect(im, 6, 11, 9, 17, O); rect(im, 7, 12, 8, 16, W[2]); rect(im, 7, 12, 8, 12, W[3])
        if not opened:
            rect(im, 6, 3, 9, 14, O); rect(im, 7, 4, 8, 13, W[3]); rect(im, 8, 4, 8, 13, W[1])
            rect(im, 7, 8, 8, 9, R[1])
        else:
            rect(im, 8, 11, 15, 16, O); rect(im, 9, 12, 14, 13, W[3]); rect(im, 9, 14, 14, 15, W[1])
            im.putpixel((14, 12), R[1])
    return im


def pet_bed():
    """Ahşap çerçeveli hayvan yatağı (bugünkü minder, malzeme rengi alacak çerçeve)."""
    im = new(18, 12)
    rect(im, 0, 1, 17, 11, O)
    rect(im, 1, 2, 16, 10, W[2]); rect(im, 1, 2, 16, 2, W[3]); rect(im, 1, 9, 16, 10, W[1])
    rect(im, 3, 4, 14, 8, O)
    C = [(96, 62, 128, 255), (142, 98, 176, 255), (190, 150, 216, 255)]
    rect(im, 4, 4, 13, 7, C[1]); rect(im, 4, 4, 13, 4, C[2]); rect(im, 4, 7, 13, 7, C[0])
    for x in (6, 9, 12):
        im.putpixel((x, 6), C[0]); im.putpixel((x, 5), C[2])
    for x, y in ((0, 1), (17, 1), (0, 11), (17, 11)):
        im.putpixel((x, y), (0, 0, 0, 0))
    return im


def fit(im, crop=None):
    """Dünya çizimini 16×16 ikona yerleştirir (piksel atlamadan, gerekirse kısaltarak)."""
    im = im.crop(crop) if crop else im.crop(im.getbbox())
    if im.width > 16 or im.height > 16:
        z = min(16.0 / im.width, 16.0 / im.height)
        im = im.resize((max(1, int(im.width * z)), max(1, int(im.height * z))), Image.NEAREST)
    o = new(16, 16)
    o.paste(im, ((16 - im.width) // 2, 16 - im.height - (16 - im.height) // 2))
    return o


def icon_window():
    im = new(16, 16)
    rect(im, 1, 1, 14, 14, O); rect(im, 2, 2, 13, 13, W[2]); rect(im, 2, 2, 13, 2, W[3]); rect(im, 2, 13, 13, 13, W[1])
    rect(im, 4, 4, 11, 11, O); rect(im, 4, 4, 11, 11, G[1]); rect(im, 4, 10, 11, 11, G[0])
    for i in range(5):
        im.putpixel((5 + i, 9 - i), G[2]); im.putpixel((min(11, 6 + i), 9 - i), G[2])
    rect(im, 7, 4, 8, 11, W[3]); rect(im, 4, 7, 11, 8, W[3])
    return im


def icon_pillar():
    im = new(16, 16)
    rect(im, 4, 0, 11, 15, O); rect(im, 5, 1, 10, 14, W[2]); rect(im, 5, 1, 6, 14, W[3]); rect(im, 10, 1, 10, 14, W[1])
    for y in (0, 12):
        rect(im, 2, y, 13, y + 3, O); rect(im, 3, y + 1, 12, y + 2, W[2]); rect(im, 3, y + 1, 12, y + 1, W[3])
    return im


def icon_step():
    im = new(16, 16)
    for i in range(3):
        x, y = 1 + i * 4, 10 - i * 4
        rect(im, x, y, 14, 14, O); rect(im, x + 1, y + 1, 13, 13, W[2] if i % 2 else W[1]); rect(im, x + 1, y + 1, 13, y + 1, W[3])
    return im


def resin():
    im = new(16, 16)
    P = [(148, 58, 14, 255), (214, 104, 24, 255), (244, 150, 52, 255), (255, 214, 140, 255)]
    rows = {2: (7, 8), 3: (6, 9), 4: (6, 9), 5: (5, 10), 6: (4, 11), 7: (4, 12), 8: (3, 12), 9: (3, 13), 10: (3, 13), 11: (3, 13),
            12: (4, 12), 13: (5, 11)}
    for y, (a, b) in rows.items():
        rect(im, a - 1, y, b + 1, y, O)
    rect(im, 7, 1, 8, 1, O); rect(im, 5, 14, 11, 14, O)
    for y, (a, b) in rows.items():
        rect(im, a, y, b, y, P[1]); rect(im, b - (1 if y > 5 else 0), y, b, y, P[0]); rect(im, a, y, a + 1, y, P[2])
    rect(im, 5, 8, 6, 9, P[3]); im.putpixel((6, 6), P[3]); im.putpixel((9, 11), P[2])
    return im


def beeswax():
    im = new(16, 16)
    P = [(180, 122, 40, 255), (226, 178, 84, 255), (246, 214, 136, 255), (255, 242, 200, 255)]
    rect(im, 1, 4, 14, 13, O); rect(im, 2, 5, 13, 12, P[1]); rect(im, 2, 5, 13, 6, P[2]); rect(im, 2, 12, 13, 12, P[0])
    rect(im, 13, 6, 13, 12, P[0])
    for cx, cy in ((4, 9), (8, 9), (12, 9), (6, 11), (10, 11), (6, 7), (10, 7)):        # petek izi
        im.putpixel((cx, cy), P[0]); im.putpixel((cx - 1, cy), P[0]) if cx > 2 else None
        im.putpixel((cx, cy - 1), P[2]) if cy > 5 else None
    rect(im, 3, 5, 6, 5, P[3])
    for q in ((1, 4), (14, 4), (1, 13), (14, 13)):
        im.putpixel(q, (0, 0, 0, 0))
    return im


def rocks():
    """Granit, diorit ve andezit kayaları: bugünkü kayanın biçimi, taşın kendi renkleri ve benekleri."""
    from game.v1043.blocks_data import MAT, STONES31
    SP = {"granite": ((90, 48, 46), (236, 200, 186)), "diorite": ((54, 56, 62), (250, 250, 250)), "andesite": ((48, 52, 56), (176, 186, 186))}
    for d in (SPR, YT):
        b = Image.open(os.path.join(d, "rock.png")).convert("RGBA")
        for k, sp in SP.items():
            pal = MAT[k][4]
            im = b.copy()
            r = random.Random(7)
            px = [(x, y) for y in range(im.height) for x in range(im.width)
                  if im.getpixel((x, y))[3] > 200 and sum(im.getpixel((x, y))[:3]) > 170]
            vs = [sum(im.getpixel(q)[:3]) for q in px]
            lo, span = min(vs), max(1, max(vs) - min(vs))
            for q, v in zip(px, vs):
                t = (v - lo) / span * 3
                j = min(2, int(t)); f = t - j
                im.putpixel(q, tuple(int(pal[j][c] * (1 - f) + pal[j + 1][c] * f) for c in range(3)) + (255,))
            for q in r.sample(px, len(px) // 6):
                im.putpixel(q, sp[r.random() < 0.45] + (255,))
            im.save(os.path.join(d, k + "_rock.png"))
        for k in STONES31:                                      # 31 kaya: aynı biçim, taşın kendi dokusu
            tile = Image.open(os.path.join(SPR, "mat43_%s.png" % k)).convert("RGBA")
            im = b.copy()
            px = [(x, y) for y in range(im.height) for x in range(im.width)
                  if im.getpixel((x, y))[3] > 200 and sum(im.getpixel((x, y))[:3]) > 170]
            vs = [sum(im.getpixel(q)[:3]) for q in px]
            lo, span = min(vs), max(1, max(vs) - min(vs))
            for q, v in zip(px, vs):
                f = 0.62 + 0.52 * (v - lo) / span
                im.putpixel(q, tuple(min(255, int(c * f)) for c in tile.getpixel((q[0] % 16, q[1] % 16))[:3]) + (255,))
            im.save(os.path.join(d, k + "_rock.png"))


def main():
    rocks()
    import make_v1039_blocks as B9
    from game.v1043 import metals, woods_data as D, blocks_data as BD  # noqa: F401
    from game.v1039.blocks import WOOD_PAL
    from game.v1043.skin43 import recolor_wood, recolor_cloth, _cloth_px
    MINE = set(D.FURNITURE) | {"wood_window", "wood_pillar", "wood_step", "garden_gate"}
    out, world = {}, {}
    world["wood_window"], world["wood_pillar"], world["wood_step"] = window(), pillar(), step()
    for o_ in (0, 1):
        for v in (0, 1):
            world["garden_gate" + ("_v" if v else "") + ("_open" if o_ else "")] = gate(o_, v)
    world["pet_bed"] = pet_bed()
    out.update(wood_window=icon_window(), wood_pillar=icon_pillar(), wood_step=icon_step(), garden_gate=fit(gate(0, 0)),
               resin=resin(), beeswax=beeswax(), pet_bed=fit(pet_bed()))
    for k, im in world.items():
        im.save(os.path.join(SPR, k + ".png"))
        im.save(os.path.join(YT, k + ".png"))
    for k, im in out.items():
        im.save(os.path.join(SPR, "icon_%s.png" % k))
    pals = {w: list(p) for w, (_s, p) in WOOD_PAL.items() if w != "wood"}
    for w, v in D.NEW_WOODS.items():
        pals[w] = [tuple(c) for c in v[4]]
    n = 0
    base = {k: Image.open(os.path.join(SPR, "icon_%s.png" % k)).convert("RGBA") for k in list(D.FURNITURE) + ["raft", "boat"]}
    for k in ("bed", "pet_bed"):                                # özgün mavi/mor örnek: tools/base43
        base[k] = Image.open(os.path.join(ROOT, "tools", "base43", "icon_%s.png" % k)).convert("RGBA")
        Image.frombytes("RGBA", base[k].size, bytes(recolor_cloth(base[k].tobytes(), "wood"))).save(os.path.join(SPR, "icon_%s.png" % k))
    pieces = {p: B9.base_icon(p) for p in B9.WOOD_PIECES}
    pieces.update({k: out[k] for k in ("wood_window", "wood_pillar", "wood_step", "garden_gate")})
    corner = Image.open(os.path.join(SPR, "icon_wood_corner.png")).convert("RGBA")
    pieces["wood_corner"] = corner
    MINE.add("wood_corner")
    from game.v1039.blocks import STONE_PAL
    for m, (_n, _b, pal) in STONE_PAL.items():
        B9.recolor(corner, list(pal or B9.STONE_ICON_PAL[m]), "all").save(os.path.join(SPR, "icon_wood_corner__%s.png" % m))
    for w, pal in pals.items():
        for k, im in list(base.items()) + list(pieces.items()):
            if k in ("bed", "pet_bed"):                         # örtü ve minder odunun kumaş renginde
                o_ = im.tobytes()
                q = recolor_cloth(o_, w)
                z = recolor_wood(o_, pal)
                for i in range(0, len(o_), 4):
                    if z[i:i + 3] != o_[i:i + 3] and not _cloth_px(o_[i], o_[i + 1], o_[i + 2]):
                        q[i:i + 3] = z[i:i + 3]
                r = Image.frombytes("RGBA", im.size, bytes(q))
            elif k in MINE:                                     # minder, battaniye ve cam kendi renginde kalır
                r = Image.frombytes("RGBA", im.size, bytes(recolor_wood(im.tobytes(), pal)))
            else:
                r = B9.recolor(im, pal, "sat")
            r.save(os.path.join(SPR, "icon_%s__%s.png" % (k, w)))
            n += 1
    print(n, "ikon")
    if len(sys.argv) > 1:
        ims = list(world.values()) + list(out.values())
        for k in list(base) + list(pieces):
            for w in ("cherry_wood", "pale_oak_wood", "ash_wood", "moon_wood", "bamboo", "sequoia_wood"):
                ims.append(Image.open(os.path.join(SPR, "icon_%s__%s.png" % (k, w))))
        S, c = 5, 16
        sh = Image.new("RGBA", (c * 19 * S, (len(ims) // c + 1) * 32 * S), (60, 90, 60, 255))
        for i, im in enumerate(ims):
            im = im.convert("RGBA").resize((im.width * S, im.height * S), 0)
            sh.alpha_composite(im, ((i % c) * 19 * S, (i // c) * 32 * S))
        sh.convert("RGB").save(sys.argv[1])


if __name__ == "__main__":
    main()
