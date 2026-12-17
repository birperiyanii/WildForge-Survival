"""v1.1.1 TNT ve Barut görselleri (piksel çizim): dünya nesnesi tnt.png (16×16), ikonlar icon_tnt ve
icon_gunpowder (temel 16 px, Doğal 24 px)."""
import os

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPR = os.path.join(ROOT, "assets", "sprites")
DOG = os.path.join(ROOT, "assets", "packs", "dogal")
O = (40, 20, 16, 255)
R1, R2, R3 = (150, 34, 30, 255), (196, 52, 42, 255), (226, 84, 66, 255)
W1, W2 = (220, 210, 190, 255), (250, 244, 226, 255)
K = (30, 26, 24, 255)
F = (120, 96, 60, 255)
S = (255, 210, 80, 255)
TNT = [
    "......S.........",
    ".......F........",
    "........F.......",
    "..oooooooooooo..",
    ".oRRRRRRRRRRRRo.",
    ".oQQRQQRQQRQQRo.",
    ".oQQRQQRQQRQQRo.",
    ".oWWWWWWWWWWWWo.",
    ".oVKKKVKKVKVVVo.",
    ".oVVKVVKVKVKVVo.",
    ".oWWWWWWWWWWWWo.",
    ".oQQRQQRQQRQQRo.",
    ".oQQRQQRQQRQQRo.",
    ".oPPPPPPPPPPPPo.",
    "..oooooooooooo..",
    "................",
]
PAL = {"o": O, "R": R1, "Q": R2, "P": R1, "W": W1, "V": W2, "K": K, "F": F, "S": S}
POWDER = [
    "................",
    "................",
    "......oooo......",
    ".....oCCCCo.....",
    "....oCDDDDCo....",
    "....oCCCCCCo....",
    "...oBBBBBBBBo...",
    "..oBBBBBBBBBBo..",
    "..oBBGGBBGBBBo..",
    "..oBGGBBGGBBBo..",
    "..oBBBBGBBBGBo..",
    "..oBBGBBBBGBBo..",
    "...oBBBBBBBBo...",
    "....oooooooo....",
    "................",
    "................",
]
PAL2 = {"o": O, "C": (176, 140, 92, 255), "D": (120, 92, 58, 255), "B": (70, 66, 64, 255),
        "G": (110, 104, 100, 255)}


def grid(rows, pal):
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    px = im.load()
    for y, r in enumerate(rows):
        for x, ch in enumerate(r):
            if ch in pal:
                px[x, y] = pal[ch]
    return im


def main():
    tnt = grid(TNT, PAL)
    pw = grid(POWDER, PAL2)
    for d in (SPR, DOG):
        tnt.save(os.path.join(d, "tnt.png"))
    tnt.save(os.path.join(SPR, "icon_tnt.png"))
    pw.save(os.path.join(SPR, "icon_gunpowder.png"))
    tnt.resize((24, 24), Image.NEAREST).save(os.path.join(DOG, "icon_tnt.png"))
    pw.resize((24, 24), Image.NEAREST).save(os.path.join(DOG, "icon_gunpowder.png"))
    prev = Image.new("RGBA", (200, 100), (60, 50, 40, 255))
    prev.alpha_composite(tnt.resize((96, 96), Image.NEAREST), (2, 2))
    prev.alpha_composite(pw.resize((96, 96), Image.NEAREST), (102, 2))
    prev.save("/tmp/tnt_preview.png")


if __name__ == "__main__":
    main()
