"""v1.1.1 ceset görseli (ölünce eşyaların kaldığı yer): toprak yığını, üstünde küçük mezar taşı ve bez çanta.
Temel (assets/sprites) ve Doğal paket aynı 16×14 çizimi kullanır; diğer paketler make_appearance ile türetilir."""
import os

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
O = (40, 28, 20, 255)          # kontur
D1, D2, D3 = (104, 76, 50, 255), (128, 96, 62, 255), (150, 116, 78, 255)      # toprak
S1, S2 = (150, 150, 158, 255), (186, 186, 194, 255)                          # taş
B1, B2 = (170, 132, 80, 255), (204, 168, 110, 255)                          # çanta
ROWS = [
    "................",
    "...ooooo........",
    "..oSTTTSo.......",
    "..oSTTTSo.......",
    "..oSSSSSo.......",
    "..oSTTSSo.oooo..",
    "..oSSSSSooBCCBo.",
    ".ooSSSSSoBCCCCBo",
    "oDDoooooDoBBBBo.",
    "oDEEEDEEEDooooDo",
    "oDEFFEEFFEEEEDDo",
    ".oDDEEEEEEEDDDo.",
    "..ooooooooooooo.",
    "................",
]
PAL = {"o": O, "D": D1, "E": D2, "F": D3, "S": S1, "T": S2, "B": B1, "C": B2}


def main():
    im = Image.new("RGBA", (16, 14), (0, 0, 0, 0))
    px = im.load()
    for y, row in enumerate(ROWS):
        for x, ch in enumerate(row):
            if ch in PAL:
                px[x, y] = PAL[ch]
    for d in (os.path.join(ROOT, "assets", "sprites"), os.path.join(ROOT, "assets", "packs", "dogal")):
        im.save(os.path.join(d, "corpse.png"))
    big = im.resize((128, 112), Image.NEAREST)
    big.save("/tmp/corpse_preview.png")


if __name__ == "__main__":
    main()
