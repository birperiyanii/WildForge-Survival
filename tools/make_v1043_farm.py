"""1.0.0.4.3 çiftçilik çizimleri: ürün, tohum, yemek simgeleri (16×16), ekin aşamaları ve yapılar.
Çalıştır: python tools/make_v1043_farm.py"""
import importlib.util as _u
import math
import os
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
_s = _u.spec_from_file_location("farm_data", os.path.join(ROOT, "game", "v1043", "farm_data.py"))
FD = _u.module_from_spec(_s)
_s.loader.exec_module(FD)
SPR = os.path.join(ROOT, "assets", "sprites")
YT = os.path.join(ROOT, "assets", "packs", "yenitarz")
OUT = (38, 26, 38, 255)


def h(s):
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4)) + (255,)


P = {k: h(v) for k, v in {
    "r": "f05a5e", "R": "b8303e", "k": "7a1c34", "g": "86d04e", "G": "449c3c", "h": "28683a", "a": "cdec94", "A": "92c85e",
    "p": "9a5ac8", "P": "5e2f8c", "q": "cfa4f0", "y": "ffe270", "Y": "e4a62e", "o": "ff9e40", "O": "c8641e", "w": "fffaf0", "W": "ddd6cc",
    "v": "a8a0a8", "b": "b88858", "B": "825434", "n": "523220", "c": "f6e0b0", "C": "dab478", "m": "f27cb0", "M": "b83e78",
    "s": "94d4f4", "S": "5090cc", "d": "645a6c", "D": "382e40", "e": "f0b48c", "E": "cc8458", "t": "9ab0bc", "T": "647888",
    "u": "e8784c", "U": "a84a2c", "i": "ffffff", "z": "f8c8a0", "l": "c0f0dc", "L": "7cd0b0"}.items()}


def art(rows, size=16, pal=None, outline=True, dy=0):
    """ASCII çizim → ortalanmış resim + koyu ana hat."""
    rows = rows.split("|") if isinstance(rows, str) else rows
    w = max(map(len, rows))
    W_, H_ = (size, size) if isinstance(size, int) else size
    im = Image.new("RGBA", (W_, H_))
    ox, oy = (W_ - w) // 2, (H_ - len(rows)) // 2 + dy
    q = dict(P, **(pal or {}))
    for y, r in enumerate(rows):
        for x, ch in enumerate(r):
            if ch not in ". " and 0 <= x + ox < W_ and 0 <= y + oy < H_:
                im.putpixel((x + ox, y + oy), q[ch])
    return edge(im) if outline else im


def edge(im):
    o = im.copy()
    W_, H_ = im.size
    for y in range(H_):
        for x in range(W_):
            if im.getpixel((x, y))[3] == 0 and any(0 <= x + a < W_ and 0 <= y + b < H_ and im.getpixel((x + a, y + b))[3]
                                                   for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                o.putpixel((x, y), OUT)
    return o


ICON = {
    "pepper": ".....hG.....|.....G......|..rrrGGrrr..|.rrrrhGrrrr.|.rwrrRrrrrR.|.rwrrRrrrrR.|.rwrrRrrrRR.|.rrrrRrrrRR.|.RrrrRrrrR..|..RrrRrrRR..|..RRrRRRR...|...RR.RR....",
    "cucumber": "........hhG.|.......GgGGh|......GggGGh|.....GagGGh.|....GggGGh..|...GagGGh...|..GggGGh....|.GagGGh.....|.GggGGh.....|.GgGGh......|..hhh.......",
    "eggplant": "........Gh..|.......GGG..|......gGGGh.|.....PpGGPh.|....PpppPP..|...PpqpPPP..|..PpqppPPP..|.PpqppPPP...|.PppppPPP...|.PPpPPPP....|..PPPPP.....",
    "lettuce": "....gg.gg...|..ggGgggGgg.|.gGggGGggGgg|.ggGgggGgggG|gGgggGgggGgG|ggGgGggGgggG|gGggggGggGGG|.ggGgggGgGG.|.GgggGggGGh.|..GGgccGGh..|....ccC.....",
    "cabbage": "....AAAA....|..AAaaaaAA..|.AaaAaaaaAG.|.AaAaaaAaaG.|AaaAaaAaaaAG|AaaaAaAaaAAG|AaaAAaaAaAAG|AaAaaaaaAaAG|.AaaaaaaaAG.|.GAaaaaAAG..|..GGAAAGG...",
    "spinach": "...hG...hG..|..hGGh.hGGh.|..GgGh.GgGGh|.hGgGGhGgGGh|.hGgGGhGgGG.|..GgGhhGgGh.|..hGgh.Ggh..|...hGhhGh...|....gGGg....|....MggM....|.....MM.....",
    "radish": "...gG..Gg...|..gGh..hGg..|...GhhGG....|....hGG.....|...mmmmM....|..mwmmmmM...|..mwmmmmM...|..mmmmmMM...|...mmmMM....|....wwW.....|.....w......|.....W......",
    "beet": "...Gk..kG...|..gGk.kGg...|...Gk.kG....|....kkk.....|..RRMMMRR...|.RMmMMMMRk..|.RMmMMMMRk..|.RMMMMMRRk..|..RMMMRRk...|...RRRkk....|.....R......|......R.....",
    "peas": "..........Gh|.........GG.|......GGGGh.|.....GgaagG.|....GgaagGh.|...GaagggGh.|..GgaagGGh..|.GaaggGGh...|.GggGGhh....|..GGhh......",
    "garlic": ".....cC.....|.....wC.....|....wwW.....|...wwwWW....|..wwWwwWv...|.wwwWwwWWv..|.wwWwwwWWv..|.wwWwwwWWv..|..wwWwWWv...|...CcCCc....",
    "broccoli": "...GG.GGG...|..GgGGgGGG..|.GgGGgGgGGh.|.GGgGGGgGGh.|hGGGgGGGGhh.|.hhGGGhGhh..|..hhaGah....|....aaA.....|....aaA.....|...aaAA.....|...AAAA.....",
    "raspberry": "....GhG.....|...GgGgG....|..mrGrGmR...|.mrmrmrmRR..|.rmrmrmrRR..|.mrmrmrmRR..|..rmrmrRR...|..mrmrRRR...|...rmRRR....|....RRR.....",
    "pineapple": "..g..G..h...|...gGGGh....|..ggGGGhh...|...gGGGh....|...YyyYO....|..yYyyYyO...|..YyYYyYO...|..yYyyYyO...|..YyYYyYO...|..yYyyYyO...|...YYYOO....",
    "sunflower": "....yyYy....|..yYyyyyYy..|..yyBBBByy..|.yyBbBnBByy.|.YyBnBbBByY.|.yyBBnBnByy.|..yyBBBByY..|..yYyyyyYy..|....yYyy....|.....Gh.....|....gGh.....",
    "mint": "......lL....|.....lLLG...|...llLLG....|..lLLLG.ll..|.lLLGGhlLLG.|.lLGG.lLLLG.|..GGhlLLGG..|...hhGLGG...|..llhGh.....|.lLLhG......|.LLGhG......|.....h......",
    "thyme": "....q..q....|...pGqGp....|....hG......|..aGhGa.....|...Ghh.aG...|.aG.hGGa....|..aGhh......|....hGaG....|..GahG......|...Gh.......|....h.......",
    "basil": "....GgG.....|...GggGh....|...GgGGh....|GGG.GGhGGG..|GggGhhGggGh.|GgGGhhGgGGh.|.GGGhhGGGh..|..hhGhGhh...|....Gh......|....Gh......",
    "cumin": "....cb......|..cb.cb.....|...cbbcb....|.cb.cb.cb...|..cbcbcb.cb.|.cbcbcCbcb..|cbCbcbcbCbcb|.bcbCbcbcbb.|..bbbbbbbb..",
    "black_pepper": "....dD......|...dvdD.....|....DD.dD...|.dD...dvdD..|dvdDdD.DD...|.DDdvdDdD...|..dDDDdvdD..|.dvdDdDDD...|..DDdvdD....|....DD......",
    "saffron": "....p..p....|...pqprqp...|...pqrrqp...|..PpqrrqpP..|..PppqqppP..|...PpppPP...|....PPPP....|.....Gh.....|..g..Gh..g..|..Gg.Gh.gG..|...GGGhGG...",
    "orange": "......hG....|.....BGGG...|...ooBooO...|..oyyoooOO..|.oyyooooooO.|.oyooooooOO.|.ooooooooOO.|.ooooooooOO.|..oooooOOO..|...OOOOO....",
    "olive": "...hGG......|....hGGg....|.....B......|...GG.B.....|..GaGG.GG...|.GaGGGGaGG..|.GGGGhGGGGh.|.GGGGhGGGGh.|..GGh.GGGh..|.......hh...",
    "plant_oil": "....bB....|....bB....|....tT....|...tyYT...|..tyyyYT..|..yiyyYY..|..yiyyYY..|..yiyyYY..|..yyyyYY..|..yyyyYY..|..YYYYYY..",
    "rotten_food": "..g...a.....|....g...g...|...BBnB.....|..BbGbBnB...|.BbBGGBbBn..|.BBnBbGGBBn.|.nBBGBBbBGn.|.nGBBBnBBBn.|..nnBnnnBn..",
    "sandwich": "..eeeeeeee..|.ezzzzzzzeE.|.EEEEEEEEEE.|GgGgGgGgGgGg|.rrRrrrRrrR.|.yyyyyyyyyY.|ggGgGgGgGgG.|.ezzzzzzzeE.|..EEEEEEEE..",
    "meat_wrap": "........GgG.|......ccBBrg|.....cceBUrG|....ccecCBg.|...cceccCC..|..ccecEcC...|.WwceccCC...|.WwwccCC....|.WwwwCC.....|..WWWW......",
    "honey_bread": "..eeeeeee...|.eyyYyyyyE..|.eyyyyYyyE..|.eYyyyyyyE..|.eyyYyyYyE..|.eyyyyyyyE..|.EeYeeYeEE..|..EyEEyEE...|...Y..Y.....",
    "fries": ".y.y.y.yy...|yYyYyYyYY.y.|yYyYyYyYYyY.|rrrrrrrrrrR.|.rrrwwrrrR..|.rrwwwwrrR..|.rrrwwrrrR..|..rrrrrrR...|..RRRRRRR...",
    "pizza": "............|.eeeeeeeeeeE|.EeeeeeeeeEE|..yryyGyyry.|..yyyyyyRyy.|...yRyyyyy..|...yyyGyry..|....yryyy...|....yyyRy...|.....yyy....|......y.....",
    "stuffed_pepper": "....wCwC....|...wcwwcw...|..rRcwcRrR..|.rrrRRRrrrR.|.rwrrrrrrrR.|.rwrrrrrrrR.|.rrrrrrrrRR.|..rrrrrrRR..|WwwwwwwwwwwW|.WWWWWWWWWW.",
    "cabbage_roll": "............|...AaaaA....|..AaAaaAAG..|.AaaAaAAAG..|..GGGGGGGAaa|.Aaaa.AaaAAG|AaAaaAaAaAG.|AaaAaAAaaG..|WwwwwwwwwwwW|.WWWWWWWWWW.",
    "karniyarik": "............|...PPPPPPP..|..PpUrUBUpP.|.PpUBgUrUpPh|.PprUUBgUPGG|.PPpUrUUPPP.|..PPPPPPPP..|WwwwwwwwwwwW|.WWWWWWWWWW.",
    "spinach_pie": "............|...yeeeeee..|..yezezezeE.|.yeeeeeeeeE.|.EGgGgGgGgE.|.eezezezezE.|.EgGgGgGgGE.|.eeeeeeeeeE.|..EEEEEEEE..",
    "apple_pie": "............|...eYeYeY...|..eYeYeYeYE.|.YeYeYeYeYE.|.eYeYeYeYeE.|.EeeeeeeeeE.|.tEEEEEEEET.|..tttttttT..|...TTTTTT...",
    "pineapple_cake": ".....yY.....|...yyYYyy...|..yeYrrYeyE.|..YyyYYyyYE.|.eeeeeeeeeE.|.ezezezezeE.|.eeeeeeeeeE.|WwwwwwwwwwwW|.WWWWWWWWWW.",
    "pickles": "..tttttttT..|..TTTTTTTT..|.saGgsaGgsS.|.sGgsrrsGgS.|.sggaRrGgsS.|.sGsaGgsaGS.|.sagGgsGgsS.|.srrsagGgsS.|.sRrGgssaGS.|..SSSSSSSS..",
    "dried_fruit": "............|....uO......|..uOoU.oO...|.uooOUuooO..|.UoOU.UoOU..|..UU.uOUU...|.oO.uooOU...|uooOUoOU....|.UOU.UU.....",
    "dried_tomato": "............|...rRr......|..RuyuR.rR..|..RyuyRruR..|...RRRRuyuR.|..rR...RyuR.|.RuyR...RR..|.RyuR.rRr...|..RR.RuyuR..|.....RRRR...",
    "dried_mushroom": "............|...bbBb.....|..bcccbB....|..BBcBB.bB..|...bcB.bcbB.|..bB.BbccBB.|.bccB..BcB..|bcccBB.bcB..|BBcBB...B...|..cB........",
    "dried_fish": "...B....B...|...nBBBBn...|...B....B...|..eE...eE...|..EeE.EeE...|..eeE.eeE...|..EwE.EwE...|..eeE.eeE...|..EeE.EeE...|...E...E....|..E.E.E.E...",
    "smoked_fish": ".........U.E|...UUUUU.UU.|..UuEuEuUUE.|.UuDuEuEuU..|.UuuEuEuUUE.|..UuUuUU.UU.|...UUUU...E.",
    "smoked_meat": "........ww..|.......wWww.|..UUUU.wWW..|.UuEuUUw....|.UuuEuUU....|UuEuuEuU....|UuuEuuUU....|.UuuuUUn....|..UUUUn.....",
    "smoked_cheese": "............|......OO....|....OOyoO...|..OOyyyyoU..|OOyyoyyyooU.|OyyyyyyyyoU.|OyoyyyoyyoU.|OyyyyyyyyoU.|UUUUUUUUUUU.",
    "mint_tea": "...w...w....|....w...w...|............|.WwwwwwwW...|.wsaLaLsw.W.|.wWWWWWWwWW.|.wwwwwwwW.W.|.wwwwwwwWW..|..wwwwwW....|...WWWW.....",
}


def bowl(soup, bits, rim="E", body="e", dark="U"):
    """Kâse: üstte içerik (renk çifti) ve 8 parça."""
    rows = ["............", ".%s." % (rim * 10), "%s%s%s" % (rim, soup[0] * 10, rim), "%s%s%s" % (rim, soup[0] * 10, rim),
            "%s%s%s" % (rim, (soup[1] + soup[0]) * 5, rim), "%s%s%s" % (body, rim * 10, dark), ".%s%s." % (body * 8, dark * 2),
            "..%s%s.." % (body * 5, dark * 3), "...%s..." % (dark * 6)]
    g = [list(r) for r in rows]
    for i, ch in enumerate(bits):
        x, y = ((2, 2), (5, 3), (8, 2), (3, 4), (7, 4), (9, 3), (5, 1), (10, 4), (1, 3), (6, 2))[i]
        g[y][x] = ch
    return ["".join(r) for r in g]


def glass(col, extra=""):
    a, b = col
    rows = [".......r....", "......w.....", ".tttttwttT..", ".t%s%swT.." % (a * 2, a * 3), ".ti%s%sT.." % (a * 4, b), ".ti%s%sT.." % (a * 4, b),
            ".ti%s%sT.." % (a * 4, b), "..t%s%sT..." % (a * 3, b), "..t%s%sT..." % (a * 3, b), "...TTTTT...."]
    if extra:
        rows[1] = "..%s%s.w....." % (extra, extra)
        rows[2] = ".t%sttwttT.." % (extra * 1)
    return rows


ICON.update({
    "shepherd_salad": bowl("gG", "rwGRwgrwRG"), "season_salad": bowl("gA", "ooMwoMwgoM"), "fruit_salad": bowl("oy", "rRmYpGrymP"),
    "cacik": bowl("wW", "GgaGagGaga", "t", "s", "T"), "tomato_soup": bowl("rR", "GwgwG"), "broccoli_soup": bowl("Aa", "GhGGhG"),
    "beet_soup": bowl("MR", "wwWMGw", "t", "w", "T"), "pea_rice": bowl("wW", "gGgGggGgGg"), "menemen": bowl("oy", "yrGyrwGyRy", "T", "d", "D"),
    "lemonade": glass("yY", "g"), "fruit_juice": glass("mM", "p"), "melon_juice": glass("rR", "G"), "ayran": glass("wW", "L"),
})


def seed_icon(col):
    """Tohum paketi: öteki tohumlarla aynı kese, ortasında ürün rengi."""
    im = Image.open(os.path.join(SPR, "icon_seed_tomato.png")).convert("RGBA")
    base = h(col)
    lo = tuple(int(c * 0.72) for c in base[:3]) + (255,)
    hi = tuple(min(255, int(c * 1.15 + 18)) for c in base[:3]) + (255,)
    for y in range(16):
        for x in range(16):
            r, g, b, a = im.getpixel((x, y))
            if a and r > 200 and g < 170 and b < 170 and r - g > 50:            # domatesin kırmızı lekesi
                im.putpixel((x, y), hi if (r + g + b) > 480 else base if (r + g + b) > 400 else lo)
    return im


# ---------------------------------------------------------------- yapılar (dünya)
OBJ = {
    "kitchen_bench": (20, 20, "..........rr........|....aA...rRRr.......|...aAAG..RRRR..tt...|...AAGG...RR..tTTt..|..........BBBBtTTT..|eeeeeeeeeeeeeeeeeee.|ezzzzezzzzzzzzezzzeE|eezzzzzzzezzzzzzzeeE|EEEEEEEEEEEEEEEEEEEE|BbbbbbbbbBbbbbbbbbBn|BbBBBBBBbBbBBBBBbbBn|BbBbbbbBbBbBbbbBbbBn|BbBbYbbBbBbBbbYBbbBn|BbBbbbbBbBbBbbbBbbBn|BbBBBBBBbBbBBBBBbbBn|BnnnnnnnnnnnnnnnnnBn|Bn................Bn"),
    "drying_rack": (20, 20, "bB................bB|bBBBBBBBBBBBBBBBBBbB|bBnnnnnnnnnnnnnnnnbB|bB.c...c...c...c..bB|bB.UU..eE.rR...UU.bB|bBUuuU.EeErRRr.UuUbB|bBUuuUeewErRRr.UuUbB|bBUuUU.EeE.RR..UUUbB|bB.UU..EE..R....U.bB|bB.....E.E........bB|bB................bB|bBBBBBBBBBBBBBBBBBbB|bBnnnnnnnnnnnnnnnnbB|bB................bB|bB................bB|Bn................Bn"),
    "smoker": (18, 26, "......TT..........|.....TttT.........|.....TttT.........|.....TTTT.........|..BBBBBBBBBBBB....|.BbbbbbbbbbbbbB...|BbbbbbbbbbbbbbbB..|nnnnnnnnnnnnnnnn..|.BbbBbbBbbBbbBn...|.BDDDDDDDDDDbBn...|.BDUuDDeEDDDbBn...|.BDUuUDEeEDDbBn...|.BDuUUDewEDDbBn...|.BDUUDDEeEDDbBn...|.BDDDDDDDDDDbBn...|.BBBBBBBBBBBBBn...|.BbbBTTTTBbbbBn...|.BbbBoyyoBbbbBn...|.BbbBroorBbbbBn...|.BbbBTTTTBbbbBn...|.nnnnnnnnnnnnnn..."),
    "beehive": (18, 22, "....eeeeeeeeE.....|..eezzzzzzzzeEE...|.eEEEEEEEEEEEEEE..|..yyyyyyyyyyyyY...|..yYyyYyyYyyYyY...|..YYYYYYYYYYYYO...|..yyyyyyyyyyyyY...|..yYyyYyyYyyYyY...|..YYYYYYYYYYYYO...|..yyyyDDDDyyyyY...|..yYyDDDDDDyYyY...|..YYYYDDDDYYYYO...|..yyyyyyyyyyyyY...|..OOOOOOOOOOOOO...|..Bb........bB....|..Bn........Bn...."),
    "compost_bin": (18, 18, "..G.g.B..g.G......|.gGBbGBgBbGgBG....|bBgGBnGbGBgnGGbB..|bBnBnBnBnBnBnBbB..|bBbbbbbbbbbbbbbB..|bBnnnnnnnnnnnnbB..|bBbbbbbbbbbbbbbB..|bBnnnnGnnnnnnnbB..|bBbbbbGbbbbbbbbB..|bBnnnnnnnnnnnnbB..|bBbbbbbbbbbbbbbB..|bB............bB..|Bn............Bn.."),
    "scarecrow": (22, 30, "........BBBBB.........|.......BbbbbbB........|.......BBBBBBB........|.....BBBBBBBBBBB......|.......ccccccC........|.......cDccDcC........|.......ccccccC........|.......cDDDDcC........|........CCCCC.........|........rrrr..........|.yy.rRrRrRrRrRrRr.yy..|yYyRrRrRrRrRrRrRrRyYy.|.yy.RrRrRrRrRrRrR.yy..|........RrRrR.........|........rRrRr.........|........RrRrR.........|........SSSSS.........|........SsSsS.........|........SsBsS.........|........SS.SS.........|........yY.yY.........|..........B...........|..........B...........|..........B...........|.........nBn.........."),
}


def tree(kind, fruit=True):
    """Meyve ağacı: yuvarlak taç, meyve rengi noktalar."""
    leaf = {"apple_tree43": ("2c6e34", "4a9a3c", "7cc050"), "lemon_tree43": ("2e7a3c", "56a848", "94cc5c"),
            "orange_tree43": ("24663a", "3f923e", "72b84c"), "olive_tree43": ("4a6a4a", "73906a", "a4b890")}[kind]
    fr = {"apple_tree43": ("e8404a", "ff9a94"), "lemon_tree43": ("ffd83c", "fff6b0"), "orange_tree43": ("ff9430", "ffd08a"),
          "olive_tree43": ("3c4a2c", "6e7e48")}[kind]
    W_, H_ = 34, 40
    im = Image.new("RGBA", (W_, H_))
    L = [h(c) for c in leaf]
    for y in range(24, 38):                                                 # gövde
        w = 2 if y < 34 else 3
        for x in range(17 - w, 17 + w):
            im.putpixel((x, y), h("8a5a34") if x < 17 else h("5e3a22"))
    for cx, cy, r in ((17, 12, 10), (9, 17, 7), (25, 17, 7), (17, 20, 8)):
        for y in range(H_):
            for x in range(W_):
                d = math.hypot(x - cx, (y - cy) * 1.1)
                if d <= r:
                    t = (x - cx) * 0.5 + (y - cy) * 0.9 + ((x * 7 + y * 13) % 5 - 2) * 0.9
                    im.putpixel((x, y), L[2] if t < -r * 0.45 else L[1] if t < r * 0.35 else L[0])
    if fruit:
        for x, y in ((10, 12), (17, 6), (23, 11), (7, 19), (14, 18), (20, 21), (27, 18), (24, 23), (12, 24), (18, 13)):
            for a, b in ((0, 0), (1, 0), (0, 1), (1, 1)):
                im.putpixel((x + a, y + b), h(fr[1]) if (a, b) == (0, 0) else h(fr[0]))
    return edge(im)


def sapling(kind):
    im = tree(kind, True)
    a = im.crop((0, 0, 34, 28)).resize((12, 10), Image.NEAREST)
    o = Image.new("RGBA", (16, 16))
    o.alpha_composite(a, (2, 1))
    for y in range(10, 13):
        o.putpixel((7, y), h("8a5a34"))
        o.putpixel((8, y), h("5e3a22"))
    for x in range(4, 12):
        o.putpixel((x, 13), h("7c5030"))
        if 4 < x < 11:
            o.putpixel((x, 14), h("523220"))
    return edge(o)


HEAD = ("lettuce", "cabbage", "spinach", "broccoli", "pineapple", "sunflower", "mint", "thyme", "basil", "saffron", "cucumber", "black_pepper")
ROOT = ("radish", "beet", "garlic")


def ripe(k, base):
    """Olgun ekin: ürünün kendisi tarlada; köklülerin altı toprağa gömülü."""
    ic = art(ICON[k])
    ic = ic.crop(ic.getbbox())
    o = Image.new("RGBA", (16, 20))
    if k in ("cucumber", "black_pepper", "garlic"):
        o.alpha_composite(base, (0, 20 - base.height))
    if k in ROOT:
        ic = ic.crop((0, 0, ic.width, ic.height - 4))
    if k in ("cucumber", "black_pepper"):
        ic = ic.resize((max(1, ic.width * 3 // 4), max(1, ic.height * 3 // 4)), Image.NEAREST)
    if k == "sunflower":
        for y in range(10, 19):
            o.putpixel((7, y), h("4a8a34"))
            o.putpixel((8, y), h("2e6428"))
        for x, y in ((5, 14), (6, 15), (9, 13), (10, 12), (9, 16)):
            o.putpixel((x, y), h("5ca840"))
        ic = ic.crop((0, 0, ic.width, ic.height - 2))
        o.alpha_composite(ic, ((16 - ic.width) // 2, 1))
        return o
    o.alpha_composite(ic, ((16 - ic.width) // 2, 19 - ic.height))
    return o


def save(im, name, world=False):
    im.save(os.path.join(SPR, name + ".png"))
    if world:
        im.save(os.path.join(YT, name + ".png"))


def make():
    ids = []
    for k, rows in ICON.items():
        save(art(rows), "icon_" + k)
        ids.append(k)
    import make_v050 as V
    for k, v in FD.CROPS43.items():
        V.CROP_LOOK[k] = v[10]
        for st in range(4):
            save(ripe(k, V.crop(k, 2).img) if st == 3 and k in HEAD + ROOT else V.crop(k, st).img, "crop_%s_%d" % (k, st))
        save(seed_icon(v[10][2]), "icon_seed_" + k)
        ids.append("seed_" + k)
    for k, (w, hh, rows) in OBJ.items():
        im = art(rows, (w, hh), dy=0)
        b = im.getbbox()
        im = im.crop((0, b[1], w, b[3]))
        save(im, k, True)
        s = max(im.size)
        f = Image.new("RGBA", (s, s))
        f.alpha_composite(im, ((s - im.width) // 2, s - im.height))
        save(ico(k) if k in OICON else f.resize((16, 16), Image.BOX), "icon_" + k)
        ids.append(k)
    for k, v in FD.FRUIT_TREES.items():
        save(tree(k, True), k, True)
        save(tree(k, False), k + "_bare", True)
        save(sapling(k), "icon_sap_" + v[1])
        save(sapling(k), "sap_" + v[1], True)
        ids.append("sap_" + v[1])
    return ids


OICON = {
    "kitchen_bench": "....aA..rr....|...aAAG.RRr.tt|eeeeeeeeeeeeee|ezzzzzzzzzzzze|EEEEEEEEEEEEEE|.BbbbbBbbbbbB.|.BbYbbBbbYbbB.|.BbbbbBbbbbbB.|.BBBBBBBBBBBB.|.n..........n.",
    "drying_rack": "bBBBBBBBBBBBbB|bB.c...c..c.bB|bBUU..eE.rR.bB|bBuuU.EeErRRbB|bBuUUeewErRRbB|bBUU..EeE.R.bB|bB....E.E...bB|bBBBBBBBBBBBbB|bB..........bB|Bn..........Bn",
    "smoker": "....tT.......|....tT.......|.BBBBBBBBBB..|BbbbbbbbbbbB.|nnnnnnnnnnnn.|.BDDDDDDDbB..|.BDUuDeEDbB..|.BDuUDEeDbB..|.BDDDDDDDbB..|.BBBBBBBBBB..|.BbToyyTbbB..|.BbTroorTbB..|.nnnnnnnnnn..",
    "beehive": "..eeeeeeee..|.EEEEEEEEEE.|..yyYyyYyY..|..YYYYYYYO..|..yYyyYyyY..|..YYYYYYYO..|..yyDDDDyY..|..YYDDDDYO..|..yyyyyyyY..|..OOOOOOOO..|..Bn....Bn..",
    "compost_bin": ".G.gB.gG.g..|gGBbGBgBGgBG|bBnBnBnBnBbB|bBbbbbbbbbbB|bBnnnnnnnnbB|bBbbbGbbbbbB|bBnnnGnnnnbB|bBbbbbbbbbbB|bBnnnnnnnnbB|Bn........Bn",
    "scarecrow": "....BBBB....|...BBBBBB...|..BBBBBBBB..|....cccC....|....cDDC....|.....CC.....|.yrRrRrRrRy.|yYRrRrRrRrYy|....rRrR....|....RrRr....|....SsSs....|.....B......|....nBn.....",
}


def ico(k):
    return art(OICON[k])


def sheet(ids, path, cols=16, s=4):
    W_ = Image.new("RGBA", (cols * 18 * s, -(-len(ids) // cols) * 18 * s), (92, 110, 84, 255))
    for i, k in enumerate(ids):
        im = Image.open(os.path.join(SPR, "icon_%s.png" % k)).convert("RGBA").resize((16 * s, 16 * s), 0)
        W_.alpha_composite(im, ((i % cols) * 18 * s + s, (i // cols) * 18 * s + s))
    W_.save(path)


if __name__ == "__main__":
    ids = make()
    print(len(ids))
    if len(sys.argv) > 1:
        sheet(ids, sys.argv[1])
