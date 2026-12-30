"""1.0.0.4.4 arayüz simgesi düzeltmeleri: koyu pencerede görünmeyen Zzz simgesi açık renk, koyu kenarlı."""
import os
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(ROOT, "assets", "themes", "_icons37", "ui_ic_bed.png")


def zzz():
    m = Image.open(P).convert("RGBA").resize((16, 16), 0)
    if any(m.getpixel((x, y))[:3] == (232, 226, 255) for x in range(16) for y in range(16)):
        return                                          # zaten açık renk
    on = {(x, y) for x in range(16) for y in range(16) if m.getpixel((x, y))[3] > 120 and sum(m.getpixel((x, y))[:3]) > 200}
    o = Image.new("RGBA", (16, 16))
    for x in range(16):
        for y in range(16):
            if (x, y) in on:
                o.putpixel((x, y), (232, 226, 255, 255) if y % 5 < 3 else (190, 180, 240, 255))
            elif any((x + i, y + j) in on for i in (-1, 0, 1) for j in (-1, 0, 1)):
                o.putpixel((x, y), (52, 44, 92, 255))
    o.resize((64, 64), 0).save(P)


PAL = {"o": (70, 40, 58), "s": (214, 212, 236), "S": (156, 152, 196), "w": (150, 92, 58), "W": (108, 62, 44), "d": (196, 128, 72), "D": (146, 88, 52),
       "g": (250, 208, 92)}
AXE = ("................", ".....oooo.......", "...oossswoo.....", "..osssssWwwo....", ".osssssSowwo....", ".ossssSo.owwo...", ".osssSo...owwo..",
       ".oSSSo.....owwo.", "..ooo......owwo.", "............oWWo", ".............oWo", "..............o.", "................", "................",
       "................", "................")
DOOR = ("................", "...oooooooooo...", "..oddddddddddo..", "..odDDDddDDDdo..", "..odDddddddDdo..", "..odDddddddDdo..", "..odDDDddDDDdo..",
        "..oddddddddddo..", "..oddddddddgdo..", "..odDDDddDDDdo..", "..odDddddddDdo..", "..odDddddddDdo..", "..odDDDddDDDdo..", "..oddddddddddo..",
        "..oooooooooooo..", "................")


CHEST = ("................", "................", "..oooooooooooo..", ".oddddddddddddo.", ".odDDDDDDDDDDdo.", ".oddddddddddddo.", ".oDDDDDssDDDDDo.",
         ".oooooosSoooooo.", ".owwwwwsSwwwwwo.", ".owWWWWooWWWWwo.", ".owwwwwwwwwwwwo.", ".owWWWWWWWWWWwo.", ".owwwwwwwwwwwwo.", ".oWWWWWWWWWWWWo.",
         "..oooooooooooo..", "................")


def draw(name, rows):
    """16x16 satırlardan 64x64 düğme simgesi; ortaya hizalanır."""
    o = Image.new("RGBA", (16, 16))
    for y, r in enumerate(rows):
        for x, c in enumerate(r):
            if c != ".":
                o.putpixel((x, y), PAL[c] + (255,))
    b = o.getbbox()
    q = Image.new("RGBA", (16, 16))
    c = o.crop(b)
    q.paste(c, ((16 - c.width) // 2, (16 - c.height) // 2))
    for d in ("assets/themes/_icons37", "assets/sprites"):
        q.resize((64, 64), 0).save(os.path.join(ROOT, d, "ui_ic_%s.png" % name))


if __name__ == "__main__":
    zzz()
    draw("axe", AXE)
    draw("door2", DOOR)
    draw("chest", CHEST)                                # ahşap: oyundaki sandıkla aynı renk
