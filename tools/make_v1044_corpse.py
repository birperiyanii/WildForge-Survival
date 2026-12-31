"""1.0.0.4.4 ceset çizimleri: yanındaki çanta, iskelet, mezar taşı ve harita simgeleri."""
import os
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = {"o": (44, 28, 44), "b": (236, 230, 212), "B": (196, 186, 170), "k": (52, 40, 56),
     "l": (196, 128, 72), "L": (150, 90, 54), "d": (108, 62, 46), "y": (240, 200, 96), "r": (190, 74, 66), "R": (138, 48, 54),
     "s": (176, 178, 192), "S": (136, 138, 158), "D": (100, 100, 124), "g": (110, 164, 72), "G": (72, 118, 58), "h": (208, 210, 220),
     "f": (238, 190, 150), "n": (106, 66, 46), "t": (84, 128, 190), "T": (58, 92, 146), "p": (92, 84, 108), "a": (124, 152, 84), "A": (84, 110, 66)}
CANTA = (".oooooooooo.", "orRrrrrrrRro", "orRRRRRRRRro", ".oooooooooo.", ".oaaaaaaaAo.", "oaaaaaaaaAAo", "oaLaaaaaaLAo", "oaLaaaaaaLAo", "oALooooooLAo", "oayoAAAAoyAo",
         "oaLoaaaaoLAo", "oALoAAAAoLAo", ".oAooooooAo.", "..oooooooo..")
SAL = (".oooooooooooooooooooo.", "olllLllllLlllllLllLllo", "oLLLdLLLLdLLLLLdLLdLLo", ".oooooooooooooooooooo.")
ISKELET = ("..ooooo.........oo.........",
           ".obbbbbo..oooooobbo........",
           "obbbbbbbo.obbbbbBBo........",
           "obbbbbbbBooooooooo..oooooo.",
           "obkkbbbbBobobobob.oobbbbbbo",
           "obkkbkbBBbbbbbbbbbbBooooobo",
           "obbbbkbBBobobobobBbo....oo.",
           "obkkbbbbBobobobob.oobbbbbbo",
           "obkkbbbBBooooooooo.ooooobbo",
           ".obbbbbBo.obbbbbBo......oo.",
           "..obobobo..ooooobbo........",
           "...ooooo........oo.........")
MEZAR = ("......oooooooo......", "....oohhhhhhhhoo....", "...ohsssssssssSDo...", "..ohssssssssssSSDo..", "..ohssssssssssSSDo..", ".ohsssssssssssSSSDo.",
         ".ohsssssssssssSSSDo.", ".ohsssssssssssSSSDo.", ".ohsssssssssssSSSDo.", ".ohsssssssssssSSSDo.", ".ohsssssssssssSSSDo.", ".ohsssssssssssSSSDo.",
         ".ohssSSSSSSSSsSSSDo.", ".ohsssssssssssSSSDo.", ".ohsssSSSSSSssSSSDo.", ".ohsssssssssssSSSDo.", ".ogsssssssssssSSgDo.", "ogGgssgsssssgsSgGgDo", "oGgGggGggggGggGgGgGo",
         ".oGGGGGGGGGGGGGGGGo.", "..oooooooooooooooo..")
IC_YATAN = ("................", "....oooooooo....", "...onnnnnnnno...", "..onnnnnnnnnno..", "..onnnnnnnnnno..", "..onfnnffnnfno..", "..offffffffffo..", "..offffffffffo..",
            "..okkkffffkkko..", "..offffffffffo..", "..offffffffffo..", "...offfkkfffo...", ".oooffffffffooo.", ".otttoooooottto.", ".ottttttttttTTo.", ".oooooooooooooo.")
IC_KEMIK = ("................", "....oooooooo....", "...obbbbbbbbo...", "..obbbbbbbbbbo..", "..obbbbbbbbbBo..", "..obkkbbbkkbBo..", "..obkkkbkkkbBo..", "..obkkbbbkkbBo..",
            "..obbbbkbbbBBo..", "...oobbbbbBoo...", ".oo.obobobBo.oo.", "obbo.oooooo.obbo", ".obbboo..oobbbo.", "...oobbbbbboo...", ".obbboo..oobbbo.", "..oo........oo..")
IC_MEZAR = ("................", "....oooooooo....", "...ohhhhhhhho...", "..ohssssssssDo..", "..ohssssssssDo..", "..ohsSSSSSSsDo..", "..ohssssssssDo..", "..ohssSSSSssDo..",
            "..ohssssssssDo..", "..ohsSSSSSSsDo..", "..ohssssssssDo..", "..ohssssssssDo..", ".oGgsssgssgsgGo.", "oGgGgGgGggGgGgGo", ".oooooooooooooo.", "................")


def img(rows):
    m = Image.new("RGBA", (max(map(len, rows)), len(rows)))
    for y, r in enumerate(rows):
        for x, c in enumerate(r):
            if c != ".":
                m.putpixel((x, y), P[c] + (255,))
    return m


if __name__ == "__main__":
    for n, r in (("ceset_canta", CANTA), ("ceset_iskelet", ISKELET), ("ceset_mezar", MEZAR), ("ceset_sal", SAL)):
        img(r).save(os.path.join(ROOT, "assets", "sprites", n + ".png"))
    for n, r in (("ceset1", IC_YATAN), ("ceset2", IC_KEMIK), ("ceset3", IC_MEZAR)):
        for d in ("assets/themes/_icons37", "assets/sprites"):
            img(r).resize((64, 64), 0).save(os.path.join(ROOT, d, "ui_ic_%s.png" % n))
