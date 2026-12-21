"""v1.0.0.3.4: kendi dokusu olmayan ekipmanlara 16×16 piksel ikon (temel paket). Diğer doku paketleri ikonu
bulamazsa bu temel ikona düşer. Çalıştır: python tools/make_v1034_icons.py"""
import os

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "sprites")

PAL = {
    ".": None,
    "k": (38, 24, 16), "K": (24, 16, 12),                        # dış çizgi
    "b": (120, 74, 40), "B": (156, 102, 58), "n": (92, 56, 30),  # deri
    "g": (78, 118, 60), "G": (104, 150, 76), "h": (56, 86, 44),  # yeşil kumaş
    "w": (214, 206, 186), "W": (236, 230, 214), "v": (170, 160, 140),   # yün
    "s": (204, 168, 112), "S": (228, 198, 146), "d": (160, 126, 80),    # kum
    "y": (232, 190, 70), "Y": (255, 226, 120),                   # altın toka
    "c": (196, 108, 62), "C": (226, 146, 92), "o": (150, 76, 44),       # bakır
    "r": (60, 160, 150), "R": (130, 220, 205),                   # taş
    "t": (200, 190, 170),                                        # dikiş
}

ICONS = {
    "sleeping_bag": [
        "................",
        "................",
        "................",
        "....kkkkkkkk....",
        "..kkGGGGGGGGkk..",
        ".kGGgggggggggGk.",
        ".kGgkkkkgggggGk.",
        "kGgkGGGGkggggGGk",
        "kGgkGhhGkggggggk",
        "kgbkGhhGkbbbggbk",
        "kgbkGGGGkbYbggbk",
        ".kgkkkkkkbbbggk.",
        ".kggggggggggggk.",
        "..kkhhhhhhhhkk..",
        "....kkkkkkkk....",
        "................"],
    "leather_satchel": [
        "................",
        ".....kkkkkk.....",
        "....kn....nk....",
        "...kn......nk...",
        "..kkkkkkkkkkkk..",
        "..kBBBBBBBBBBk..",
        "..kBbbbbbbbbBk..",
        "..kBbbbYYbbbBk..",
        "..kkkkkYYkkkkk..",
        "..kbbbbbbbbbbk..",
        "..kbtbbbbbbtbk..",
        "..kbbbbbbbbbbk..",
        "..kbtbbbbbbtbk..",
        "..knnnnnnnnnnk..",
        "...kkkkkkkkkk...",
        "................"],
    "wool_cape": [
        "................",
        ".....kkkkkk.....",
        "....kWWWWWWk....",
        "...kWkkkkkkWk...",
        "...kWk....kWk...",
        "..kWwkkyykkwWk..",
        "..kWwwkyykwwWk..",
        ".kWwwwwwwwwwwWk.",
        ".kWwwvwwwwvwwWk.",
        ".kWwwvwwwwvwwWk.",
        "kWwwwvwwwwvwwwWk",
        "kWwwwvwwwwvwwwWk",
        "kWwwvvwwwwvvwwWk",
        "kvwwvwwwwwwvwwvk",
        ".kvvkkvvvvkkvvk.",
        "..kk..kkkk..kk.."],
    "desert_cloak": [
        "................",
        "......kkkk......",
        ".....kSSSSk.....",
        "....kSsssssk....",
        "....kSkkkksk....",
        "...kSk.KK.ksk...",
        "...kSskkkksSk...",
        "..kSsssssssssk..",
        "..kSsdssssdssk..",
        ".kSssdssssdsssk.",
        ".kSssdssssdsssk.",
        "kSsssdssssdssssk",
        "kSssddssssddsssk",
        "kdssdssssssdssdk",
        ".kddkkddddkkddk.",
        "..kk..kkkk..kk.."],
    "leather_belt": [
        "................",
        "................",
        "................",
        "................",
        "................",
        "kkkkkkkkkkkkkkkk",
        "kBBBBBkYYYYkBBBk",
        "kbbbbbkYkkYkbbbk",
        "kbtbtbkYkbYbtbtk",
        "kbbbbbkYkkYkbbbk",
        "knnnnnkYYYYknnnk",
        "kkkkkkkkkkkkkkkk",
        "................",
        "................",
        "................",
        "................"],
    "copper_brooch": [
        "................",
        "................",
        ".....kkkkkk.....",
        "....kCCCCCCk....",
        "...kCccccccCk...",
        "..kCcckkkkccCk..",
        "..kCckRRrrkcCk..",
        "..kCckRrrrkcok..",
        "..kCckrrrrkcok..",
        "..kCckrrrrkcok..",
        "..kCcckkkkccok..",
        "...kocccccook...",
        "....kooooook....",
        ".....kkkkkk.....",
        "................",
        "................"],
}


def build(name, rows):
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    px = im.load()
    for y, row in enumerate(rows):
        assert len(row) == 16, (name, y, len(row))
        for x, ch in enumerate(row):
            col = PAL[ch]
            if col is not None:
                px[x, y] = col + (255,)
    return im


def main():
    for name, rows in ICONS.items():
        build(name, rows).save(os.path.join(OUT, "icon_%s.png" % name))
        print("icon_%s.png" % name)


if __name__ == "__main__":
    main()
