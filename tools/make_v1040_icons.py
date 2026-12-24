"""1.0.0.4 arayüz ikonları: Koş düğmesi ve Normal oyun modu. Icons Essential tarzı (tools/make_v1037_icons.py çizim ve
eşlemeleri); hem temalı ikon klasörüne hem Peritick yedeğine yazılır.
Çalıştırma: python tools/make_v1040_icons.py"""
import os
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_v1037_icons import MAP, ROOT, SPR, icon16  # noqa: E402

NEW = ("run", "mode_normal", "mode2_normal")

if __name__ == "__main__":
    for n in NEW:
        im = icon16(MAP[n]).resize((64, 64), Image.NEAREST)
        for d in (SPR, os.path.join(ROOT, "assets", "sprites")):
            im.save(os.path.join(d, "ui_ic_%s.png" % n), optimize=True)
    print(len(NEW), "ikon")
