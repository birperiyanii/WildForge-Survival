"""1.0.0.4.3 aylara özel 4 canlı ve nadir kaynakları. Çalıştır: python tools/make_v1043_moon.py"""
import colorsys
import os
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_v1043_farm import SPR, YT, art, edge, h  # noqa: E402


def ramp(im, stops, keep_dark=60):
    """Parlaklığa göre renk basamağı: ana hat (koyu) kalır."""
    o = im.copy()
    st = [h(s) for s in stops]
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = im.getpixel((x, y))
            if a < 40:
                continue
            l = .3 * r + .59 * g + .11 * b
            if l < keep_dark:
                continue
            o.putpixel((x, y), st[min(len(st) - 1, int((l - keep_dark) / (256 - keep_dark) * len(st)))])
    return o


SRC = [SPR]


def base(k, f):
    return Image.open(os.path.join(SRC[0], "%s_%d.png" % (k, f))).convert("RGBA")


def pad(im, l, t, r, b):
    o = Image.new("RGBA", (im.width + l + r, im.height + t + b))
    o.paste(im, (l, t))
    return o


def dots(im, pts, col):
    for x, y in pts:
        if 0 <= x < im.width and 0 <= y < im.height:
            im.putpixel((x, y), h(col) if isinstance(col, str) else col)


def antler_top(im):
    """En üstteki dolu pikseller (boynuz uçları)."""
    pts = []
    for x in range(im.width):
        for y in range(8):
            if im.getpixel((x, y))[3] > 100:
                pts.append((x, y))
                break
    return pts


def bloom_deer(f):
    im = pad(ramp(base("deer", f), ("8a5a4a", "b87a62", "dca07e", "f2c8a4", "fff0e0")), 0, 2, 2, 0)
    tops = antler_top(im)
    for i, (x, y) in enumerate(tops):                                        # boynuzda çiçekler
        if i % 2 == 0:
            c = ("ff8cc0", "ffd45a", "ff6a9a")[(i // 2) % 3]
            dots(im, [(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)], c)
            dots(im, [(x, y)], "fff6c0")
    for i, (x, y) in enumerate(((4, 12), (7, 11), (10, 11), (13, 11))):       # sırtta sarmaşık
        if im.getpixel((x, y))[3]:
            dots(im, [(x, y)], "6cc04a")
            dots(im, [(x + 1, y)], ("ff8cc0", "fff0f6")[i % 2])
    return im


def ember_bird(f):
    im = pad(ramp(base("crow", f), ("d8401e", "f4702a", "ff9e34", "ffd45a"), 40), 5, 3, 0, 0)
    d = f
    dots(im, [(4, 4 + d), (3, 5 + d), (4, 6 + d), (2, 6 + d), (3, 7), (1, 7), (2, 4 + d)], "ff8a2c")
    dots(im, [(3, 6 + d), (4, 5 + d)], "ffe06a")
    dots(im, [(0, 6 - d), (1, 3 + d)], "ffd45a")
    xs = [x for x in range(im.width) if im.getpixel((x, 4))[3]]
    if xs:
        x = xs[-1] - 1
        dots(im, [(x, 2), (x - 1, 1), (x + 1, 1)], "ff6a2a")
    return im


def mist_fox(f):
    im = pad(ramp(base("fox", f), ("6f8fae", "93b4cc", "bcd8e6", "e2f4fa", "ffffff")), 5, 3, 0, 0)
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = im.getpixel((x, y))
            if a > 200 and r > b + 12:
                im.putpixel((x, y), h("4c6484") if r + g + b > 90 else h("2c3c58"))
    dots(im, [(4, 5), (3, 4), (3, 5), (2, 3), (4, 6), (2, 4)], (200, 230, 244, 235))    # ikinci, sisten kuyruk
    dots(im, [(1, 2), (0, 4), (1, 5)], (220, 240, 250, 150))
    for i in range(5):                                                        # ayak dibinde sis
        dots(im, [(5 + i * 4 + f, im.height - 1), (6 + i * 4 + f, im.height - 1)], (226, 242, 250, 170))
    return im


OWL = {"n": "26306a", "b": "3c4c96", "B": "5a70be", "l": "8ea6e8", "w": "eef4ff", "y": "ffd84a", "k": "1a1a2c", "o": "f0a040", "s": "fff6b0"}
OWL_ROWS = (
    "bb........bb|bbb......bbb|bbBbbbbbbBbb|bBwwwBBwwwBb|bwyywllwyywb|bwykwllwkywb|bBwwwoowwwBb|.bBBloolBBb.|bblwlllwlllb|bnblslwllsbn|bnlllwllllbn"
    "|bnblwlllwlbn|.nblllwllln.|..nbbllbbn..|...nbbbbn...|....o..o....",
    "bb........bb|bbb......bbb|bbBbbbbbbBbb|bBwwwBBwwwBb|bwyywllwyywb|bwykwllwkywb|bBwwwoowwwBb|.bBBloolBBb.|.blwlllwllb.|nbblslwllsbn|nnlllwlllbnn"
    "|bnblwlllwlnb|nnblllwllbnn|n.nbbllbbn.n|...nbbbbn...|...oo..oo...")


def night_owl(f):
    """Cepheden baykuş: iri sarı gözler, kulak tüyleri, yıldızlı göğüs."""
    return art(OWL_ROWS[f], (18, 18), {k: h(v) for k, v in OWL.items()})


RES = {
    "spring_essence": "...tt....|...bb....|..tllt...|..tLLt...|.tlGgLt..|tlGmgGLt.|tLgGmgLt.|tLGgGgLt.|.tLLLLt..|..tttt...",
    "ember_feather": "........y.|......yyo.|.....yooO.|....yooOR.|...yoYORR.|...ooYOR..|..ooYORR..|..oYORR...|..YRR.....|.Y........|Y.........",
    "mist_pearl": "..sss....|.swwls...|swiwllS..|swwlLsS..|slllssS..|.sLssS...|..SSS....|.........|t.tt..t.t|.tt.ttt..",
    "night_ice": "....i....|...isS...|..iswSS..|.issyssS.|iswsssSSS|issssysSP|.ssySSSP.|..sSSPP..|...SSP...|....P....",
}


def make():
    for k, fn in (("bloom_deer", bloom_deer), ("ember_bird", ember_bird), ("mist_fox", mist_fox), ("night_owl", night_owl)):
        for f in (0, 1):
            for d in (SPR, YT):
                SRC[0] = d
                fn(f).save(os.path.join(d, "%s_%d.png" % (k, f)))
            SRC[0] = SPR
    for k, r in RES.items():
        art(r).save(os.path.join(SPR, "icon_%s.png" % k))
    return list(RES)


if __name__ == "__main__":
    make()
    if len(sys.argv) > 1:
        W = Image.new("RGBA", (1100, 320), (90, 130, 80, 255))
        x = 4
        for k in ("deer", "bloom_deer", "crow", "ember_bird", "fox", "mist_fox", "owl", "night_owl"):
            for f in (0, 1):
                im = Image.open(os.path.join(YT, "%s_%d.png" % (k, f))).convert("RGBA")
                im = im.resize((im.width * 4, im.height * 4), 0)
                W.alpha_composite(im, (x, 4 + f * 105))
            x += 135
        for i, k in enumerate(RES):
            W.alpha_composite(Image.open(os.path.join(SPR, "icon_%s.png" % k)).convert("RGBA").resize((80, 80), 0), (10 + i * 100, 230))
        W.save(sys.argv[1])
