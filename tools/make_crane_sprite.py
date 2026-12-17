"""v1.1.1 Vinç görseli (piksel çizim; oturumda tek seferlik betikle üretildi, burada yeniden üretilebilir)."""
import os
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROWS = [
    "................", ".ooooooooooooo..", ".oWWWWWWWWWWWLo.", "...oFo......oR..", "...oFo.......R..",
    "...oFo.......R..", "...oFo......oYo.", "...oFo......oYo.", "...oFo.......o..", "...oFo..........",
    "...oFo..........", "..oFFFo.........", ".oWWWWWWWWWWo...", ".oLLLLLLLLLLo...", ".oWWWWWWWWWWo...",
    "..oooooooooo....",
]
PAL = {"o": (40, 30, 20, 255), "W": (150, 104, 60, 255), "L": (190, 140, 84, 255), "F": (120, 124, 130, 255),
       "R": (200, 180, 120, 255), "Y": (230, 180, 50, 255)}


def main():
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    px = im.load()
    for y, r in enumerate(ROWS):
        for x, c in enumerate(r):
            if c in PAL:
                px[x, y] = PAL[c]
    spr = os.path.join(ROOT, "assets", "sprites")
    dog = os.path.join(ROOT, "assets", "packs", "dogal")
    for d in (spr, dog):
        if os.path.isdir(d):
            im.save(os.path.join(d, "crane.png"))
    im.save(os.path.join(spr, "icon_crane.png"))
    if os.path.isdir(dog):
        im.resize((24, 24), Image.NEAREST).save(os.path.join(dog, "icon_crane.png"))


if __name__ == "__main__":
    main()
