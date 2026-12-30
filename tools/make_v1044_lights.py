"""1.0.0.4.4 iki fener: Sonsuz Fener (elde) ve Madenci Feneri (başa takılır). 16x16 simgeler ve baştaki dört yön.
python tools/make_v1044_lights.py"""
import os
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPR = os.path.join(ROOT, "assets", "sprites")
P = {"o": "2a1a30", "g": "a06010", "G": "d89020", "y": "f8c840", "Y": "fff0a0", "w": "ffffff", "s": "fff6b8", "c": "8fe0f0", "b": "4a9ec8",
     "l": "5a3018", "L": "8a4e26", "m": "b46e38", "k": "8a3e1c", "K": "c0622c", "C": "e88e4e", "F": "ffc48e", "a": "ffe070", "A": "ffa830",
     "d": "4e5668", "D": "7c869c", "e": "a8b2c6", "h": "e0b080", "n": "6a5a34", "N": "94824a"}
# Sonsuz Fener: altın çerçeve, mavi cam, içinde yıldız taşı
FENER = (".....ooooo......", "....oGyyyGo.....", "...oGo...oGo....", "...oG.....Go....", "..ooooooooooo...", "..oyyyyyyyGGo...", "..ooooooooooo...",
         "..oGcccYccbgo...", "..oGccYwYcbgo...", "..oGcYwwwYbgo...", "..oGccYwYcbgo...", "..oGbbbYbbbgo...", "..ooooooooooo...", "..oyyyyyyyGGo...",
         "..ooooooooooo...", "................")
# Madenci Feneri: deri kafa bandı, önünde bakır fener
KAFA = ("................", "....oooooooo....", "..oommmmmmmmoo..", ".ommoooooooommo.", ".omo........omo.", ".omLo......oLmo.", ".oLLLoooooooLLo.",
        ".oLLoCCCCCKoLLo.", ".olLoCaaaAKoLlo.", "..ooCaawwaAKoo..", "...oCaawwaAKo...", "...oCaaaaaAKo...", "....oKAAAAKo....", ".....oKKKKo.....",
        "......oooo......", "................")
# baş: 16x24 oyuncu karesinin üstüne. (satır, metin)
BAS = {
    "down": {2: "......oooo......", 3: "...hhoCCKohhh...", 4: "...mmoawAommL...", 5: "......oKKo......"},
    "up": {3: "...hhhhhhhhhh...", 4: "...mmmmmmmmmL..."},
    "left": {3: "..oohhhhhhhhh...", 4: ".oaCommmmmmmL...", 5: ".owCo...........", 6: "..oo............"},
}


# elde taşınırken: elden sarkan küçük fener (7x9)
ELDE = ("..ooo..", ".oG.Go.", "ooooooo", "oyyyGGo", "oGcYbgo", "oGYwYgo", "oGcYbgo", "oyyyGGo", "ooooooo")


def rgba(h, a=255):
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (a,)


def grid(rows, w=16, h=16, sw=None):
    m = Image.new("RGBA", (w, h))
    for y, r in enumerate(rows):
        for x, c in enumerate(r[:w]):
            if c != ".":
                m.putpixel((x, y), rgba((sw or {}).get(c) or P[c]))
    return m


def center(m):
    b = m.getbbox()
    o = Image.new("RGBA", m.size)
    c = m.crop(b)
    o.paste(c, ((16 - c.width) // 2, (16 - c.height) // 2))
    return o


OFF = {"Y": "7c869c", "w": "a8b2c6", "c": "6a8ea0", "b": "4a6a80"}                 # Sonsuz Fener sönükken
LENS_OFF = {"a": "94824a", "A": "6a5a34", "w": "c8b890"}                           # Madenci Feneri dışarıda yanmaz


def main():
    out = {"icon_endless_lantern": center(grid(FENER)), "icon_endless_lantern_off": center(grid(FENER, sw=OFF)), "icon_miner_lantern": center(grid(KAFA))}
    out["ov_fener_1"], out["ov_fener_0"] = (grid(ELDE, 7, 9, q) for q in (None, OFF))
    for d in ("down", "up", "left", "right"):
        for on in (0, 1):
            src = BAS["left" if d == "right" else d]
            m = grid([src.get(y, "." * 16) for y in range(24)], 16, 24, None if on else LENS_OFF)
            out["ov_lamp_%s_%d" % (d, on)] = m.transpose(Image.FLIP_LEFT_RIGHT) if d == "right" else m
    for k, m in out.items():
        m.save(os.path.join(SPR, k + ".png"))
    return out


if __name__ == "__main__":
    main()
