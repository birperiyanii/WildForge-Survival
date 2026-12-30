"""1.0.0.4.4 arayüz simgesi düzeltmeleri: koyu pencerede görünmeyen Zzz simgesi açık renk, koyu kenarlı."""
import os
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(ROOT, "assets", "themes", "_icons37", "ui_ic_bed.png")


def zzz():
    m = Image.open(P).convert("RGBA").resize((16, 16), 0)
    on = {(x, y) for x in range(16) for y in range(16) if m.getpixel((x, y))[3] > 120 and sum(m.getpixel((x, y))[:3]) > 200}
    o = Image.new("RGBA", (16, 16))
    for x in range(16):
        for y in range(16):
            if (x, y) in on:
                o.putpixel((x, y), (232, 226, 255, 255) if y % 5 < 3 else (190, 180, 240, 255))
            elif any((x + i, y + j) in on for i in (-1, 0, 1) for j in (-1, 0, 1)):
                o.putpixel((x, y), (52, 44, 92, 255))
    o.resize((64, 64), 0).save(P)


if __name__ == "__main__":
    zzz()
