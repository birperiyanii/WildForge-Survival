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


# Yaratıcı penceresinin zaman ve hava simgeleri
PAL.update({"y": (255, 226, 120), "Y": (232, 176, 60), "r": (240, 132, 76), "R": (204, 84, 72), "b": (120, 190, 244), "B": (66, 128, 206),
            "i": (236, 246, 255), "I": (168, 206, 238), "c": (222, 226, 240), "C": (168, 174, 204), "a": (226, 190, 120), "A": (182, 138, 78),
            "k": (126, 118, 132), "K": (92, 82, 98)})
MOON = ("................", ".....ooooo......", "...oocccco......", "..occcco........", "..occco.........", ".occcco.........", ".occco..........",
        ".occco..........", ".occcco.........", ".occccco....o...", "..occccco..oco..", "..oCccccooocco..", "...oCcccccccco..", "....ooCCCCCoo...",
        "......ooooo.....", "................")
SUNSET = ("................", ".......oo.......", "..oo...oro...oo.", "..oro..oro..oro.", "...oo.oooo..oo..", "....ooyyyyoo....", "...oyyyyyyyyo...",
          "...oyyyyyyyyo...", "..oYyyyyyyyyYo..", "..oYYYYYYYYYYo..", ".oooooooooooooo.", ".oRRRRRRRRRRRRo.", "..oooooooooooo..", "...oRRRRRRRRo...",
          "....oooooooo....", "................")
_CL = (".....oooo.......", "...oocccco......", "..occcccccoo....", ".occcccccccco...", ".occcccccccccoo.", "ocCccccccccccco.", "oCCCCCcccccCCCo.",
       ".ooooooooooooo..")
MORNING = tuple(r.replace("r", "y").replace("R", "b") for r in SUNSET)
RAIN = _CL + ("..ob...ob...ob..", ".obb..obb..obb..", ".oB...oB...oB...", "................", "....ob...ob.....", "...obb..obb.....", "...oB...oB......",
              "................")
SNOW = ("......oooo......", ".oo...oiio...oo.", ".oio.ooiioo.oio.", "..oio.oiio.oio..", "...oiooiiooio...", ".oo.oiiiiiio.oo.", "oiiooiiiiiiooiio",
        "oiiiiiiIIiiiiiio", "oiiiiiiIIiiiiiio", "oiiooiiiiiiooiio", ".oo.oiiiiiio.oo.", "...oiooiiooio...", "..oio.oiio.oio..", ".oio.ooiioo.oio.",
        ".oo...oiio...oo.", "......oooo......")
FOG = ("................", "...oooooooooo...", "..occccccccccoo.", "...oooooooooooo.", ".ooooooooooo....", "occccccccccco...", ".oooooooooooo...",
       "...ooooooooooooo", "..oCCCCCCCCCCCCo", "...ooooooooooooo", ".oooooooooo.....", "oCCCCCCCCCCo....", ".oooooooooo.....", "....ooooooooo...",
       "...occcccccccoo.", "....oooooooooo..")
BLIZZ = _CL + (".oio...oio..oio.", "oiiio.oiiio.oi..", ".oio...oio......", "...ooooo...ooo..", "..oiiiiio.oiiio.", "...oooooo..oooo.", ".oooooooooooo...",
               "oIIIIIIIIIIIo...")
SAND = ("................", "....ooooooo.....", "...oaaaaaaaoo...", "....oooooaaaao..", ".ooooooooooaao..", "oaaaaaaaaaaaao..", ".oooooooooooo...",
        "...oooooooooooo.", "..oAAAAAAAAAAAAo", "...oooooooooAAAo", ".oooooooo..oAAo.", "oaaaaaaaaoo.oo..", ".oooooooaaao....", "...oa..oaaao....",
        "..oaao..ooo.....", "...oo...........")
ASHF = tuple(r.replace("c", "k").replace("C", "K") for r in _CL) + ("..or...ok...or..", ".orr..okk..orr..", "..oo...oo...oo..", "................", "....ok...or.....",
                                                                    "...okk..orr.....", "....oo...oo.....", "................")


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
    for n, r in (("moon", MOON), ("morning", MORNING), ("sunset", SUNSET), ("rain", RAIN), ("snow", SNOW), ("fog", FOG), ("blizzard", BLIZZ), ("sandstorm", SAND), ("ashfall", ASHF)):
        draw(n, r)
    for d in ("assets/themes/_icons37", "assets/sprites"):          # Yinele: Geri Al'ın aynadaki hâli
        Image.open(os.path.join(ROOT, "assets/themes/_icons37/ui_ic_back.png")).convert("RGBA").transpose(0).save(os.path.join(ROOT, d, "ui_ic_redo.png"))
