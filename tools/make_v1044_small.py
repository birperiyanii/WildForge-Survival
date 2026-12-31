"""1.0.0.4.4: listede ve oyunda ne olduğu anlaşılmayan küçük uçan canlıların yeniden çizimi (iki kare: kanat yukarı / aşağı)."""
import os
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = os.path.join(ROOT, "assets", "packs", "yenitarz")      # Klasik paket kendi çizimini korur
OUT = (44, 28, 44)

BIRD = (("....oo........", "....ooo.......", ".....oDo......", ".....oDDo.ooo.", ".ooo.oDDDoMMMo", "oDDDooDDMMMwko", ".oDDMMMMMMMMMoY", "..ooMMLLLMMMo.",
         "....oLLLLLoo..", ".....ooooo....", "......y.y.....", ".............."),
        ("..............", "..............", "..............", "..........ooo.", ".ooo..oooMMMMo", "oDDDooMMMMMwko", ".oDDMMDDDMMMMoY", "..ooMoDDDDMMo.",
         "....oLoDDoo...", ".....ooDo.....", "......yoy.....", ".............."))
MOSQ = (("..ww...ww....", "..www.www....", "...wwwww.....", "...oowwoooo..", "oooggoorrkko.", "ggrrrrrrrkkeo", ".ooooooorookoo", "..o..o..o...o", ".o..o...o....", "............."),
        (".............", ".............", ".wwwww.......", "..wwwwwoooo..", "oooggwwwrkko.", "ggrrrrrrrkkeo", ".ooooooorookoo", "..o..o..o...o", ".o..o...o....", "............."))
MOTH = (("ooo......ooo.", "oABo.oo.oBAo.", "oAABoooBAAo..", "oABAAkkAABAo.", ".oAAAkkAAAo..", "..oBAkkABo...", ".oAABkkBAAo..", ".oABokkoBAo..", "..oo.oo.oo...", "............."),
        (".............", "..oo.oo.oo...", ".oAoooooAo...", ".oABAkkABAo..", ".oAAAkkAAAo..", ".oBAAkkAABo..", "..oABkkBAo...", "..oBokkoBo...", "...o.oo.o....", "............."))
BUG = ((".w........w..", "www.oooo.www.", "wwwoRRRRowww.", ".woRRRRRRow..", "..oRkRRkRo...", "..okkkkkko...", "..oAAAAAAo...", "..oAWWWWAo...", "...oAWWAo....", "....oooo....."),
       (".............", "....oooo.....", "...oRRRRo....", "wwoRRRRRRoww.", "wwoRkRRkRoww.", ".wokkkkkkow..", "..oAAAAAAo...", "..oAWWWWAo...", "...oAWWAo....", "....oooo....."))
WISP = (("....v....", "....v....", "...oGo...", "..oGWCo..", "vvGWWWCvv", "..oPWCo..", "...oPo...", "....v....", "....v...."),
        (".........", ".v.....v.", "...oGo...", "..oGWCo..", "..GWWWC..", "..oPWCo..", "...oPo...", ".v.....v.", "........."))


def put(name, frames, pal):
    pal = dict(pal, o=OUT, k=(38, 30, 46))
    for i, rows in enumerate(frames):
        w = max(map(len, rows))
        m = Image.new("RGBA", (w, len(rows)))
        for y, r in enumerate(rows):
            for x, c in enumerate(r):
                if c != ".":
                    q = pal[c]
                    m.putpixel((x, y), q if len(q) == 4 else q + (255,))
        m.save(os.path.join(S, "%s_%d.png" % (name, i)))


if __name__ == "__main__":
    for n, (d, m, l) in {"songbird": ((150, 100, 34), (226, 170, 62), (250, 228, 150)), "songbird@red": ((140, 38, 26), (224, 74, 46), (250, 176, 146)),
                         "songbird@blue": ((22, 66, 150), (58, 130, 226), (190, 222, 252))}.items():
        put(n, BIRD, {"D": d, "M": m, "L": l, "w": (255, 255, 255), "Y": (236, 150, 40), "y": (120, 84, 60)})
    put("mosquito", MOSQ, {"w": (226, 236, 246, 200), "g": (120, 104, 96), "r": (92, 78, 78), "e": (196, 52, 52)})
    put("glow_moth", MOTH, {"A": (150, 224, 246), "B": (226, 250, 255)})
    put("frost_moth", MOTH, {"A": (250, 206, 214), "B": (255, 244, 248)})
    put("glow_bug", BUG, {"w": (220, 246, 240, 190), "R": (96, 84, 100), "A": (124, 240, 180), "W": (226, 255, 234)})
    put("prism_wisp", WISP, {"v": (255, 255, 255, 170), "G": (150, 240, 160), "C": (140, 214, 255), "P": (246, 170, 236), "W": (255, 255, 255)})
    # Tapınak Muhafızı: listede renksiz görünen katmanlı çizim tek karede birleşir (Unutulmuş Harabeler renkleri)
    A = os.path.join(ROOT, "assets", "sprites")
    for i, b in enumerate(("s42_guard", "s42_guard_1")):
        base = None
        for lay, q in (("", (172, 166, 146)), ("_a", (142, 158, 104)), ("_c", (230, 210, 130)), ("_n", (255, 255, 255))):
            f = os.path.join(A, b + lay + ".png")
            m = Image.open(f).convert("RGBA")
            px = m.load()
            for y in range(m.height):
                for x in range(m.width):
                    r, g, bb, a = px[x, y]
                    px[x, y] = (r * q[0] // 255, g * q[1] // 255, bb * q[2] // 255, a)
            base = m if base is None else Image.alpha_composite(base, m)
        base.save(os.path.join(A, "tguard_%d.png" % i))
