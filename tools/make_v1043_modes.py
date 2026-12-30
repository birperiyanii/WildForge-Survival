"""1.0.0.4.3 yeni oyun modlarının simgeleri (Icons Essential tarzı, make_v1037_icons.grid). python tools/make_v1043_modes.py"""
import os
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "tools")]
from make_v1037_icons import grid  # noqa: E402

D = {
    # çift yönlü tahta yol tabelası, dibinde çimen
    "easy": ["", ".......dd.......", "..WWWWWWWWWW....", "..WaaaaaaaaWW...", "..WWWWWWWWWWWw..", "..wwwwwwwwwww...", ".......dd.......",
             "....WWWWWWWWWW..", "...WWaaaaaaaaW..", "..wWWWWWWWWWWW..", "...wwwwwwwwwww..", ".......dd.......", ".......dd.......",
             "...E...dd..E....", "..eEeeEddEeEee..", ""],
    # kampın çadırı, arkada yükselen ev ve bayrak
    "colony": ["", ".........d......", ".........drrr...", ".........drR....", ".........d......", "........rrr.....", ".......rRRrr....",
               "......rRRrrrr...", "..Y..rrrrrrrrr..", ".YuY..aAAAAAA...", ".uuYu.aAbBAdA...", "YuudYu.AbbAdA...", "uuddduuaAAAdA...",
               "uuddduueeeeeee..", ""],
    # taç
    "kingdom": ["", "", "", "..y....y....y...", "..Y....Y....Y...", "..yy..yYy..yy...", "..yYyyYYyyYyy...", "..yYYyYYyYYyy...",
                "..yYYYYYYYYyy...", "..yYrYYbYYryu...", "..yyRyyByyRyu...", "..uuuuuuuuuuu...", "..yYYYYYYYYyu...", "..UUUUUUUUUUU...", ""],
    # içinde kalp olan ev
    "living": ["", ".......ww.......", "......wWWw.dd...", ".....wWWWWwdd...", "....wWWWWWWwd...", "...wWWWWWWWWw...", "..wwwwwwwwwwww..",
               "...aarraarraa...", "...arRrrrrrra...", "...arrrrrrrra...", "...aarrrrrraa...", "...aaarrrraaa...", "...aaaarraaaA...",
               "...AAAAAAAAAA...", ""],
    # buğday demeti ve filiz
    "farm": ["", ".....y....y.....", "....yYy..yYy....", "...yuYu..uYuy...", "....yYyy.yYy....", "...yuYuYyuYuy...", "....yYyYYyYy....",
             ".....fuYYuf.....", "......fuuf......", "....rrrrrrrr....", "....kkkkkkkk....", ".....fuYuf......", "....fuuYuuf.....",
             "...fu.uYu.uf....", "", ""],
}


def main():
    for k, rows in D.items():
        im = grid(rows)
        if k == "farm":                                          # demet ortalanır
            pass
        im = im.resize((64, 64), Image.NEAREST)
        for d in (os.path.join(ROOT, "assets", "sprites"), os.path.join(ROOT, "assets", "themes", "_icons37")):
            im.save(os.path.join(d, "ui_ic_mode2_%s.png" % k))
    print(len(D), "simge")
    if len(sys.argv) > 1:
        W = Image.new("RGB", (200 * len(D), 200), (110, 74, 48))
        for i, k in enumerate(D):
            a = grid(D[k]).resize((192, 192), 0)
            W.paste(a, (i * 200 + 4, 4), a)
        W.save(sys.argv[1])


if __name__ == "__main__":
    main()
