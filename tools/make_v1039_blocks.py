"""1.0.0.3.9 yapı bloğu çeşitleri: dünya dokuları ve ikonlar.

1) Duvar Bloğu dünya dokusu (block_wall, block_wall__stone, block_wall__brick): her doku paketinin kendi ince duvar
   parçalarından (üst kapak wall_cap_h + ön yüz wall_face) tek karoluk blok olarak birleştirilir. Bütün paketlere.
2) İkonlar (kesin kural: her yeni eşyaya onaylı 16x16 tarzda ikon): Duvar Bloğu, Döşeme Taşı, Kumtaşı, her odundan
   sal ve tekne, ve inşa çubuğunda görünen her parça x malzeme çeşidi (icon_<parça>__<malzeme>.png). Onaylı tarzdaki
   mevcut ikonlar malzemenin paletine boyanır (tools/make_v1037_items.py yardımcıları).
Çalıştırma: python tools/make_v1039_blocks.py [--sheet çıktı.png]"""

import os
import sys

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
from make_v1037_items import recolor, outline, OUT   # noqa: E402
from game.v1039.blocks import WOOD_PAL, STONE_PAL, BLOCK   # noqa: E402

SPR = os.path.join(ROOT, "assets", "sprites")
PACKS = os.path.join(ROOT, "assets", "packs")
STONE_ICON_PAL = {"stone": [(70, 72, 80), (106, 108, 118), (138, 140, 150), (176, 178, 188)],
                  "brick": [(110, 40, 32), (160, 68, 50), (196, 100, 72), (228, 150, 116)]}
WOOD_PIECES = ("wood_floor", BLOCK, "wood_wall", "wood_door", "wood_fence", "wood_roof", "chest")
STONE_PIECES = ("wood_floor", BLOCK, "wall_icon", "wood_fence", "wood_roof")


def _open(d, n):
    p = os.path.join(d, n + ".png")
    return Image.open(p).convert("RGBA") if os.path.exists(p) else None


def block_sprite(d, suffix=""):
    cap = _open(d, "wall_cap_h" + suffix) or _open(SPR, "wall_cap_h" + suffix)
    face = _open(d, "wall_face" + suffix) or _open(SPR, "wall_face" + suffix)
    if cap is None or face is None:
        return None
    w = face.width
    top = Image.new("RGBA", (w, w), (0, 0, 0, 0))
    y = 0
    while y < w:                                   # üst yüz: kapak şeritleri karoyu doldurur
        top.alpha_composite(cap.crop((0, 0, w, min(cap.height, w - y))), (0, y))
        y += cap.height
    im = Image.new("RGBA", (w, w + face.height), (0, 0, 0, 0))
    im.alpha_composite(top, (0, 0))
    im.alpha_composite(face, (0, w))
    return im


def world_sprites():
    n = 0
    dirs = [SPR] + [os.path.join(PACKS, p) for p in sorted(os.listdir(PACKS))]
    for d in dirs:
        if not os.path.isdir(d) or (d != SPR and not os.path.exists(os.path.join(d, "wall_face.png"))):
            continue
        for suf in ("", "__stone", "__brick"):
            im = block_sprite(d, suf)
            if im is not None:
                im.save(os.path.join(d, BLOCK + suf + ".png"))
                n += 1
    return n


def _icon(n):
    return Image.open(os.path.join(SPR, "icon_%s.png" % n)).convert("RGBA")


def block_icon():
    """Onaylı tarzda küçük blok: açık üst yüz, ahşap duvar ikonundan ön yüz, dış hat."""
    wall = _icon("wood_wall")
    pal = WOOD_PAL["wood"][1]
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle((2, 2, 13, 5), fill=pal[3] + (255,))
    for x in range(2, 14, 3):
        d.point((x, 3), fill=pal[2] + (255,))
    face = wall.crop((2, 4, 14, 14)).resize((12, 9), Image.NEAREST)
    im.alpha_composite(face, (2, 6))
    d.line((2, 6, 13, 6), fill=pal[1] + (255,))
    im = Image.composite(im, Image.new("RGBA", (16, 16), (0, 0, 0, 0)), im.split()[3])
    return outline(im)


def base_icon(piece):
    if piece == BLOCK:
        return block_icon()
    if piece == "wall_icon":
        return _icon("wood_wall")
    return _icon(piece)


def icons():
    out = {}
    out[BLOCK] = block_icon()
    out["paving_stone"] = recolor(_icon("stone_brick"), list(STONE_PAL["paving_stone"][2]), "all")
    out["sandstone"] = recolor(_icon("stone_brick"), list(STONE_PAL["sandstone"][2]), "all")
    for base in ("raft", "boat"):
        b = _icon(base)
        for w, (_s, pal) in WOOD_PAL.items():
            if w != "wood":
                out["%s__%s" % (base, w)] = recolor(b, list(pal), "sat")
    for piece in WOOD_PIECES:
        b = base_icon(piece)
        for w, (_s, pal) in WOOD_PAL.items():
            if w != "wood":
                out["%s__%s" % (piece, w)] = recolor(b, list(pal), "sat")
    for piece in STONE_PIECES:
        b = base_icon(piece)
        name = "wood_wall" if piece == "wall_icon" else piece
        for m, (_n, _b, pal) in STONE_PAL.items():
            out["%s__%s" % (name, m)] = recolor(b, list(pal or STONE_ICON_PAL[m]), "all")
    for k, im in out.items():
        im.save(os.path.join(SPR, "icon_%s.png" % k))
    return out


def sheet(res, path):
    keys = sorted(res)
    cols = 16
    S = 3
    rows = (len(keys) + cols - 1) // cols
    im = Image.new("RGBA", (cols * 20 * S, rows * 20 * S), (52, 58, 70, 255))
    for i, k in enumerate(keys):
        x, y = (i % cols) * 20 * S + 2 * S, (i // cols) * 20 * S + 2 * S
        im.alpha_composite(res[k].resize((16 * S, 16 * S), Image.NEAREST), (x, y))
    im.convert("RGB").save(path)


if __name__ == "__main__":
    n = world_sprites()
    res = icons()
    if "--sheet" in sys.argv:
        sheet(res, sys.argv[sys.argv.index("--sheet") + 1])
    print(n, "dünya dokusu,", len(res), "ikon", OUT)
