"""v1.0.0.3.7: gölet bitkilerinin dünya sprite'ları (renkli göletlerin kenarında biten bitkiler).
Var olan bitki sprite'ları (nilüfer, saz, gelincik, yosun) göletin rengine boyanır. Çalıştır: python tools/make_v1037_liquids.py"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
from PIL import Image  # noqa: E402
from make_v1037_sprites import tint  # noqa: E402
from game.v1037.liquids37 import PLANT_INFO  # noqa: E402

SPR = os.path.join(ROOT, "assets", "sprites")


def main():
    for grp, (iid, nm, kind, src, col) in PLANT_INFO.items():
        im = Image.open(os.path.join(SPR, src + ".png")).convert("RGBA")
        out = tint(im, col, 0.8 if grp != "shadow" else 0.9)
        out.save(os.path.join(SPR, kind + ".png"), optimize=True)
        print(kind, out.size)


if __name__ == "__main__":
    main()
