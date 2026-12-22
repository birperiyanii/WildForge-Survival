"""v1.0.0.3.8: Renkler penceresinin damlalık ikonu (ui_ic_dropper, 64×64; 16×16 piksel çizimin 4 katı).
Arayüz temaları (tools/make_appearance.py) bu görseli diğer ui_* görselleri gibi dönüştürür.
Çalıştır: python tools/make_v1038_ui.py"""
import os

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "sprites")
PAL = {".": None, "k": (34, 22, 14), "g": (200, 214, 226), "G": (236, 244, 250), "s": (150, 166, 182),
       "r": (176, 52, 44), "R": (222, 92, 74), "b": (60, 120, 230), "B": (120, 170, 250)}
DROPPER = [
    "...........kkk..",
    "..........krRRk.",
    ".........krRRRk.",
    "........kkrrRk..",
    ".......kgkkrk...",
    "......kgGgkk....",
    ".....kgGgk......",
    "....kgGgk.......",
    "...kgGgk........",
    "..kbGgk.........",
    ".kbBgk..........",
    ".kbbk...........",
    "kbbk............",
    "kbk.............",
    "kk..............",
    "................"]


def draw(rows, scale=4):
    im = Image.new("RGBA", (16 * scale, 16 * scale), (0, 0, 0, 0))
    px = im.load()
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            c = PAL.get(ch)
            if c is None:
                continue
            for dy in range(scale):
                for dx in range(scale):
                    px[x * scale + dx, y * scale + dy] = c + (255,)
    return im


if __name__ == "__main__":
    draw(DROPPER).save(os.path.join(OUT, "ui_ic_dropper.png"))
    print("ui_ic_dropper.png")
