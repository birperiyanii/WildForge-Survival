"""1.0.0.4.3 mekanizma çizimleri: 34 parça, 7 eşya; yönlü parçalar dört yöne döndürülür. Çalıştır: python tools/make_v1043_mech.py"""
import os
import sys

from PIL import Image, ImageEnhance

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_v1043_farm import ROOT, SPR, YT, art, edge, h, sheet  # noqa: E402

sys.path.insert(0, ROOT)
PAL = {k: h(v) for k, v in {
    "1": "d8dce6", "2": "a8b0c0", "3": "767e92", "4": "4c5268",            # demir
    "5": "ffc48c", "6": "e0905a", "7": "a85c38",                            # bakır
    "8": "f4f8ff", "9": "c4d0e0",                                           # gümüş, cam
    "x": "ff5a6e", "X": "b02a48", "f": "ffb0b8",                            # yakut
    "j": "6ab4ff", "J": "2c6cd0", "Q": "c8e6ff",                            # safir, su
    "u": "a8f05a", "U": "58b030", "V": "2c6a24",                            # uranyum
    "H": "5a4a78", "K": "3a2e54", "N": "7e6aa4",                            # obsidyen
    "0": "242030"}.items()}


def A(rows, size=16):
    return art(rows, size, PAL)


# taş levha üstünde mantık kapıları: 14×14
def plate(mark, on=False):
    im = Image.new("RGBA", (16, 16))
    for y in range(2, 14):
        for x in range(1, 15):
            c = "8a8494" if y < 11 else "645e70"
            if x in (1, 14) or y == 2:
                c = "a49eae" if y == 2 else "787284"
            im.putpixel((x, y), h(c))
    for i, r in enumerate(mark):
        for j, ch in enumerate(r):
            if ch != ".":
                col = {"#": "7cf07c" if on else "3a3444", "+": "ffe06a" if on else "c87a48"}[ch]
                im.putpixel((8 - len(r) // 2 + j, 3 + i), h(col))
    return edge(im)


GATE = {
    "gate_and": ("#...#...", ".#.###..", "..#####+", "..#####+", ".#.###..", "#...#..."),
    "gate_or": ("#..##...", ".#..##..", ".#..###+", ".#..###+", ".#..##..", "#..##..."),
    "gate_not": ("##......", "####....", "######.+", "######.+", "####....", "##......"),
    "latch43": (".######.", ".#....#.", ".#.++.#.", ".#.++.#.", ".#....#.", ".######."),
    "timer43": ("..####..", ".#.#..#.", "#..#...#", "#..+++.#", ".#....#.", "..####.."),
    "delay43": (".######.", "..#..#..", "...##...", "...##...", "..#++#..", ".######."),
}
S = {
    "lever43": "...........|.......77..|......667..|......BB...|.....BB....|.....Bb....|....Bb.....|....BB.....|...B.B.....|.223333334.|.233333344.|.344444444.",
    "lever43_on": "...........|..77.......|..76.......|...BB......|...bB......|....bB.....|....bB.....|.....BB....|.....B.B...|.2uuuuuu34.|.23333uu44.|.344444444.",
    "button43": "............|............|............|...XXXXXX...|..XxfxxxxX..|..XxxxxxxX..|.2XXXXXXXX4.|.2233333344.|.2333333344.|.3444444444.",
    "button43_on": "............|............|............|............|............|...xffffx...|.2XxffffxX4.|.2233333344.|.2333333344.|.3444444444.",
    "battery43": "....55......|...5665.55..|..222222226.|.2uUUuUU334.|.2uUVuUU334.|.2uUUUuU334.|.2UVUUuU334.|.2uUUUUV334.|.2222222334.|.3333333344.",
    "day_sensor": "............|....jjjj....|..jjQQjjJJ..|.jQQjjyyjJJ.|.jQjjyyyyJJ.|.jjjjyyyyJJ.|.JjjJJyyJJJ.|..JJJJJJJJ..|.2233333344.|.3444444444.",
    "day_sensor_on": "............|....uuuu....|..uuaauuUU..|.uaauuyyuUU.|.uauuyyyyUU.|.uuuuyyyyUU.|.UuuUUyyUUU.|..UUUUUUUU..|.2233333344.|.3444444444.",
    "electric_fence": "..11....11..|..23....23..|5555555555555|..23....23..|..34....34..|..23....23..|5555555555555|..23....23..|..34....34..|..23....23..|..34....34..",
    "electric_fence_on": "..11.y..11..|..23.yy.23..|QjQQyQjQQjQy|..23yy..23y.|..34.y..34..|.y23....23..|QQjQyQQjQQQj|..23yy..23..|..34.y..34..|..23....23..|..34....34..",
    "poison_trap": "..............|..............|..u...uu...u..|..U.u.UU.u.U..|.2U.U.UU.U.U4.|.2uUUuUUuUUu4.|.22uuuuuuuu34.|.23333333333444|.34444444444..",
    "ember_mine": "............|............|.....x......|....xfx.....|..22xXx233..|.223xXx3334.|.2333333344.|.2323333434.|..34444444..",
    "silver_bell": "..BBBBBBBB..|..Bn.44.nB..|..B..99..B..|..B.8899.B..|..B.8892.B..|..B.8992.B..|..B889922.B.|..B899922.B.|..B...4..B..|..B......B..|.BbB....BbB.",
    "harvester43": "...t.t.t.t....|...T.T.T.T....|..23333333344..|.yyyyyyyyyyyY.|.yYGggGggGYYO.|.yYgGggGgGYYO.|.yYYYYYYYYYYO.|.yyyyyyyyyyyO.|.OOOOOOOOOOOO.|..44......44..|.4334....4334.|..44......44..",
    "rail_boost": "..............|..5........5..|..6..xx.xx.6..|..6.xf.xf..6..|..6xf.xf...6..|..6.xf.xf..6..|..6..xx.xx.6..|..7........7..",
    "water_pump": "....2333....|....3444....|..56666667..|..6QQjjjJ7..|..6QjjjjJ7..|..6QjjjJJ7..|..56666667..|.222333344..|.233333444..|.2.3344..4..|...3344.....|...4444.....",
    "water_tap": "....xxx.....|.....4......|...556667...|..5666667...|..56...67...|......567...|......67....|......j.....|......Q.....|.2333333334.|.3444444444.",
    "sprinkler43": "..Q.......Q.|Q..Q..Q..Q.Q|.Q...QQ...Q.|....2jj3....|...2jQJ34...|....5667....|.....67.....|.....67.....|...556677...|..56666777..",
    "ruby_stove": "......34....|......34....|..11223344..|.2222333344.|.23xxXXxx34.|.2xffxxfxX4.|.2xfyyyfxX4.|.2xxfyfxxX4.|.23XxxxXX34.|.2222333344.|.3344444444.|..4......4..",
    "cooler43": "..1111122...|.1888899924.|.18jjQjJ924.|.18jQQjJ924.|.18QjjQJ924.|.18jQjjJ924.|.18jjJJJ924.|.1999999924.|.2222222244.|.2j2j2j2j44.|.3444444444.",
    "icebox43": ".11112222224.|.18888888994.|.18QQQQQQ994.|.18Q8iQ8Q994.|.18QQ8QQ8994.|.12222222224.|.1899999993t.|.189jj999934.|.189jj999934.|.18999999934.|.13333333334.|..4......4...",
    "safe43": ".NNNNNNNNNK.|.NHHHHHHHHK.|.NHKKKKKHHK.|.NHK5665KHK.|.NHK6..6KHK.|.NHK6..6KHK.|.NHK5665KHK.|.NHKKKKKYHK.|.NHHHHHHHHK.|.KKKKKKKKKK.|..KK....KK..",
    "star_lantern": "....YYYY....|...Y....Y...|..YYYYYYYY..|..Y8ywwy8O..|..YywwwwyO..|..YwwiiwwO..|..YywwwwyO..|..Y8ywwy8O..|..YYYYYYYO..|....YYOO....|.....YO.....|....YYOO....",
    "water_filter43": "..bbbbbbbB..|.b........B.|.bJJjjjJJJB.|.bddDddDddB.|.bDddddDddB.|.bccCccCccB.|.bcCcccCccB.|.bQQjQQjQQB.|.bbbbbbbBBB.|.B...j...B..|.B...Q...B..",
}
DIR = {   # sağa bakan hâli
    "beam_sensor": "............|..2222233...|.223333344..|.23333334X..|.2333334xfX.|.2333334fxX.|.2333334xxX.|.23333334X..|.223333344..|..3444444...",
    "beam_sensor_on": "............|..2222233...|.223333344..|.2333333uU..|.233333uaau.|.233333uaaau|.233333uaau.|.2333333uU..|.223333344..|..3444444...",
    "wall_mirror": "..........|.22....22.|.2888899Q2|..88899Qj.|..8899Qj9.|..899Qj99.|..99Qj998.|..9Qj9988.|.2Qj999882|.22....22.",
    "arrow_launcher": "..............|.bbbbbbbbb....|.bBBBBBBBB22..|.bB3334BBB344.|.bB3004BBB3004|.bB3004BBB3004|.bB3444BBB344.|.bBBBBBBBB44..|.BnnnnnnnnB...|..............",
    "launch_pad": ".111111112222.|.1xx.....xx..3|.1.xx.....xx.3|.1..xx.....xx3|.1...xx.....x3|.1..xx.....xx3|.1.xx.....xx.3|.1xx.....xx..3|.33333333334444|..4.4.4.4.4...",
    "mover_arm": "..............|..........122.|..5.......1...|.565555555144.|.5665666661...|.5665777771...|.565.......144.|..5.......1...|.2333334...122.|.2333334......|.3444444......",
    "rail_switch": ".....55......|.....656.....|.xxxxx656....|.xffxxx656...|.xfxxxxx666..|.xXXXXX767...|.XXXXX767....|.....767.....|.....77......",
}


def rot(im, d):
    q = {"right": 0, "up": 90, "left": 180, "down": 270}[d]
    if d == "left":
        return im.transpose(Image.FLIP_LEFT_RIGHT)
    return im.rotate(q) if q else im


def conveyor(f):
    """Bant: 16×16 karo, sağa akan oklar."""
    im = Image.new("RGBA", (16, 16))
    for y in range(16):
        for x in range(16):
            c = "3c3a48" if (x + f * 2) % 8 else "2e2c38"
            if y in (0, 15):
                c = "a8b0c0" if y == 0 else "4c5268"
            elif y in (1, 14):
                c = "767e92"
            im.putpixel((x, y), h(c))
    for k in (0, 8):
        for i, (dx, dy) in enumerate(((0, 5), (1, 6), (2, 7), (2, 8), (1, 9), (0, 10))):
            im.putpixel(((k + dx + 3 + f * 2) % 16, dy), h("ffc84a"))
            im.putpixel(((k + dx + 4 + f * 2) % 16, dy), h("e0982c"))
    return im


def pipe(mask):
    """mask: 1 sol, 2 sağ, 4 alt, 8 üst."""
    im = Image.new("RGBA", (16, 16))

    def seg(x0, y0, x1, y1, vert):
        for y in range(y0, y1):
            for x in range(x0, x1):
                k = (x - 5) if vert else (y - 5)
                im.putpixel((x, y), h(("5a2e24", "ffc48c", "e0905a", "e0905a", "a85c38", "5a2e24")[k]))
    if mask & 3 or not mask:
        seg(0 if mask & 1 or not mask else 5, 5, 16 if mask & 2 or not mask else 11, 11, False)
    if mask & 12:
        seg(5, 0 if mask & 8 else 5, 11, 16 if mask & 4 else 11, True)
    if mask not in (3, 12, 0, 1, 2, 4, 8):
        for y in range(4, 12):
            for x in range(4, 12):
                im.putpixel((x, y), h("5a2e24" if x in (4, 11) or y in (4, 11) else "ffc48c" if x + y < 13 else "e0905a" if x + y < 18 else "a85c38"))
    return im


DOOR = ("NNNNNNNNNNNNNN|NHHHHHHHHHHHHK|NHNKKKKNKKKKHK|NHKHHHHKHHHHHK|NHKH66HKH66HHK|NHKHHHHKHHHHHK|NHKKKKKKKKKKHK|NHNKKKKNKKKKHK|NHKHHHHKH55HHK|"
        "NHKHHHHKH67HHK|NHKH66HKH66HHK|NHKHHHHKHHHHHK|NHKKKKKKKKKKHK|NKKKKKKKKKKKKK")
DOOR_O = ("NN..........NN|NHK........NHK|NHK........NHK|NHK........NHK|N6K........N6K|NHK........NHK|NHK........NHK|NHK........NHK|NHK........NHK|"
          "NHK........NHK|N6K........N6K|NHK........NHK|NHK........NHK|KKK........KKK")
ITEM = {
    "solder": "............|...1112.....|..1....2.99.|.1..99..2..9|.1.9..9.2..9|.1.9..9.3.9.|.2..99..399.|..2....399..|...2233.....",
    "link_tool": ".........55.|........5x65|.......5665.|......BB6...|.....bBn....|....bBn.....|...bBn......|..11n....yy.|.122....y..y|.12.....y..y|..1......yy.",
    "tin_can43": "...8888889..|..8999999993|..8888888893|..1222222234|..1222222234|..2333333334|..1222222234|..1222222234|..2333333344|...4444444..",
    "canned43": "...8888889..|..8999999993|..8888888893|..xffxxxxxX4|..xwwwwwwwX4|..xwoOOowwX4|..xwOoooOwX4|..xwwwwwwwX4|..xxxxxxxXX4|...4444444..",
    "firework43": ".....x......|....xxX.....|...xxxXX....|...yyyYY....|...jjjJJ....|...wwwWW....|...xxxXX....|...yyyYY....|...jjjJJ....|..x.BbB.X...|.....b......|.....B......|.....b......",
    "wish_stone": "......y.....|.....yiY....|.....yiY....|...N.yyY.K..|..NyyyiyyyYK|.NHyyiiiyYHK|.NHHyyyyYHHK|.NHyyiyyyYHK|.NHyYHHYyYHK|..NHHHHHHHK.|...KKKKKKK..",
    "bug_spray": "..444.......|.3..344.u...|.3....3..u..|...2222.u...|...2332.....|..uuuuuU....|..uUUUUV....|..uUDDUV....|..uDUUDV....|..uUDDUV....|..uUUUUV....|..VVVVVV....",
}


def off(im):
    return ImageEnhance.Brightness(ImageEnhance.Color(im).enhance(0.55)).enhance(0.72)


def out(im, name, icon=None):
    for d in (SPR, YT):
        im.save(os.path.join(d, name + ".png"))
    if icon:
        im.save(os.path.join(SPR, "icon_%s.png" % icon))


def make():
    ids = []
    for k, r in S.items():
        im = A(r)
        on = k.endswith("_on")
        out(im, k, None if on else k)
        if not on:
            ids.append(k)
    for k, m in GATE.items():
        out(plate(m), k, k)
        out(plate(m, True), k + "_on")
        ids.append(k)
    for k, r in DIR.items():
        on = k.endswith("_on")
        b = k[:-3] if on else k
        for d in ("right", "left", "up", "down"):
            out(rot(A(r), d), "%s_%s%s" % (b, d, "_on" if on else ""))
        if not on:
            out(A(r), k, k)
            ids.append(k)
    for f in range(4):
        im = conveyor(f)
        for d, q in (("right", 0), ("up", 90), ("left", 180), ("down", 270)):
            out(im.rotate(q), "conveyor43_%s_%d" % (d, f))
    out(conveyor(1), "conveyor43", "conveyor43")
    for m in range(16):
        out(pipe(m), "water_pipe_%d" % m)
    ip = pipe(3)
    out(ip, "water_pipe")
    pi = pipe(6).rotate(0)
    edge(pi).save(os.path.join(SPR, "icon_water_pipe.png"))
    out(A(DOOR), "blast_door", "blast_door")
    out(A(DOOR_O), "blast_door_open")
    ids += ["conveyor43", "water_pipe", "blast_door"]
    for k, r in ITEM.items():
        A(r).save(os.path.join(SPR, "icon_%s.png" % k))
        ids.append(k)
    return ids


if __name__ == "__main__":
    q = make()
    print(len(q))
    if len(sys.argv) > 1:
        sheet(q, sys.argv[1], 12, 5)
