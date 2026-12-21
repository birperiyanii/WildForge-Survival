"""v1.0.0.3.4: TNT dokuları (yapı, yanan yapı, simge). Temel sprite klasörüne yazılır; paketler make_appearance ile."""
import os
from PIL import Image

OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "sprites")
RED, DARK, BAND, WICK, SPARK = (196, 46, 38, 255), (120, 24, 20, 255), (232, 214, 170, 255), (70, 50, 30, 255), (255, 210, 80, 255)


def block(w=14, h=14, lit=False):
    im = Image.new("RGBA", (w, h + 3), (0, 0, 0, 0))
    px = im.load()
    for y in range(3, h + 3):
        for x in range(w):
            edge = x in (0, w - 1) or y in (3, h + 2)
            px[x, y] = DARK if edge else RED
            if not edge and 3 + h // 2 - 2 <= y <= 3 + h // 2 + 1:
                px[x, y] = BAND
    for x in range(3, w - 3, 3):                # şerit üstünde "TNT" çizgileri
        px[x, 3 + h // 2 - 1] = DARK
        px[x, 3 + h // 2] = DARK
    px[w // 2, 2] = WICK
    px[w // 2, 1] = WICK
    if lit:
        px[w // 2, 0] = SPARK
        px[w // 2 + 1, 1] = SPARK
    return im


if __name__ == "__main__":
    block().save(os.path.join(OUT, "tnt.png"))
    block(lit=True).save(os.path.join(OUT, "tnt_lit.png"))
    ic = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    ic.paste(block(12, 12), (2, 0))
    ic.save(os.path.join(OUT, "icon_tnt.png"))
    print("ok")
