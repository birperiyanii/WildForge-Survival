"""1.0.0.4.4 Hayalet simgesi (özgün çizim): python tools/make_v1044_ghost.py"""
import os
from PIL import Image
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
P = {"o": (38, 52, 84), "w": (240, 250, 255), "l": (206, 232, 248), "s": (158, 196, 226), "d": (120, 158, 200), "k": (44, 58, 92), "c": (255, 176, 190)}
ROWS = (".....oooooo.....", "...oowwwwwwoo...", "..owwwwwwwwllo..", "..owwwwwwwwllo..", ".owwwwwwwwwwlso.", ".owwkkwwkkwwlso.", ".owwkkwwkkwwlso.",
        ".owccwwwwccwlso.", "oowwwwkkwwwwlsoo", "olwwwwkkwwwwlsso", "oowwwwwwwwwllsoo", ".owwwwwwwwwllso.", ".owwwwwwwwllsdo.", ".owwlowwlowlsdo.", ".owlo.olo.olsdo.",
        "..oo...o...ooo..")
if __name__ == "__main__":
    m = Image.new("RGBA", (16, 16))
    for y, r in enumerate(ROWS):
        assert len(r) == 16, (y, len(r))
        for x, c in enumerate(r):
            if c != ".":
                m.putpixel((x, y), P[c] + (255,))
    for d in ("assets/themes/_icons37", "assets/sprites"):
        m.resize((64, 64), 0).save(os.path.join(ROOT, d, "ui_ic_ghost.png"))
