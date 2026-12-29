"""1.0.0.4.3 büyü basma simgeleri: 66 büyü + 2 lanet + büyü XP'si. 16×16; mor taş levha üstüne 10×10 işaret.
Çalıştır: python tools/make_v1043_ench.py"""
import os
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
SPR = os.path.join(ROOT, "assets", "sprites")


def h(s):
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4)) + (255,)


C = {k: h(v) for k, v in {
    "w": "ffffff", "s": "cfd6e2", "S": "8089a0", "m": "aaa4b0", "M": "625c70", "k": "1c1626", "g": "ffd45a", "G": "c08a24",
    "r": "f0504a", "R": "9c2436", "b": "5aa0f4", "B": "2c58b8", "c": "a4ecf8", "e": "7cdc64", "E": "2c8c48", "p": "d8a4ff",
    "P": "9050d0", "n": "b4784c", "N": "744630", "o": "ff9a3c", "y": "fff2a0", "t": "ecd0a0", "f": "ff9cc4"}.items()}
PLATE = {"o": h("261a26"), "0": h("38285c"), "1": h("4c387c"), "2": h("6a50a4"), "3": h("8e74cc")}
CURSE = {"o": h("261a26"), "0": h("3a1822"), "1": h("5a2230"), "2": h("7c3440"), "3": h("a85058")}
A = {
    "iron_will": "...ssss...|..sswwss..|.ssw..wss.|.ss....ss.|SssssssssS|SswwwwwssS|SsssMMsssS|SsssMMsssS|SssssssssS|.SSSSSSSS.",
    "self_mend": "..eeee....|.e....e.e.|e......ee.|e.....eee.|....g.....|.....g....|.eee.....e|.ee......e|.e.e....e.|....eeee..",
    "rock_shell": "...mmmm...|..mwmmmM..|.mwmMmmmM.|.mmMmmMmM.|mmmmmMmmmM|mwmMmmmmMM|mmmmmmMmmM|.mMmmmmMM.|.mmmMmMMM.|..MMMMMM..",
    "arrow_break": "w.......ss|.w.....sss|..n...sss.|...n.g....|......g...|..g...n...|.....g.n..|r......n..|rr......n.|.rr.......",
    "quake_ward": "o...oo...o|.o.oyyo.o.|..oyyyyo..|.ssssssss.|.sswwwwsS.|.ssbbbbsS.|.ssbbbbsS.|..ssbbsS..|...ssSS...|....SS....",
    "fish_breath": "......cc..|.....c..c.|......cc..|..bbb.....|.bbbbb..b.|bwkbbbb.bb|bbbbbbbbbb|.bbbbb.bbb|..bbb...b.|....cc....",
    "deep_master": "g........s|.gg....sss|..ggnsssS.|...nnsS...|...nnn....|..nn..n...|cc.cc.cc.c|bccbccbccb|bbbbbbbbbb|BBbBBbBBbB",
    "clear_mind": "....y.....|..y.w.y...|...cwc....|.ycwwwcy..|..cwwwc...|...cwc....|..ffffff..|.ffRffRff.|.fRffRffR.|..ffffff..",
    "hedgehog": "..w..w..w.|.wnw.nw.nw|..nnnnnnn.|.nnNnnNnnn|nnnnNnnnNn|tkttnnNnnn|ttttnnnnnn|rttttnnnn.|..tt...tt.|..N.....N.",
    "rooted": "...ssss...|...swws...|...swws...|...ssss...|...SnnS...|.nn.nn.nn.|n..n..n..n|..n.nn.n..|.n..n.n.n.|....n...n.",
    "last_stand": "rr..rr....|rfrrrrr...|rfrrrrr...|.rrrrr.g..|..rrr.ggg.|...r.gg.gg|.....g...g|..ssssgg..|.sS..Sggg.|.....gggg.",
    "quick_hand": "..t.t.t...|..t.t.t.t.|..t.t.t.t.|..ttttttt.|tt.tttttt.|.ttttttt..|..tttttt..|ss.tttt...|...tttt.ss|.sss......",
    "master_hand": "sss.......|sssn......|sss.n..tt.|.....n.ttt|......nttt|.....tttt.|....tttt..|...tttt...|gggggggg..|GGGGGGGG..",
    "thrifty_hand": "....gg....|...gyyg...|...gyyg...|....gg....|t........t|tt......tt|.tttttttt.|..tttttt..|...tttt...|...tttt...",
    "secret_pocket": "nnnnnnnnnn|nNNNNNNNNn|ntntntntnn|nnnnnnnnnn|nnnnggnnnn|nnnnGGnnnn|nnnnnnnnnn|nnnnnnnnnn|.nnnnnnnn.|..NNNNNN..",
    "spry_legs": ".....bbb..|....bbbb..|....bbbbb.|..bbb..bbb|cc.b....b.|...bb...bb|c..bb....b|..bb.....b|cbb......n|.nnn....nn",
    "healing_stitch": "......s...|.....s.s..|....s.s...|n..s.w....|nn..rr..nn|nnn.rr.nnn|.nrrrrrrn.|..rrrrrr..|n...rr...n|nnn.rr.nnn",
    "cat_foot": "..n....n..|.nnn..nnn.|.nnn..nnn.|n.n.nn.n.n|nnnnnnnnnn|nn.nffn.nn|..nffffn..|..nffffn..|...nffn...|c..c..c..c",
    "dolphin_fin": "......bb..|.....bbb..|....bbbb..|...bbbbb..|...bbbbbb.|..bbBbbbb.|..bBbbbbb.|c.bbbbbb.c|bc.cbbc.cb|bbcbbbbcbb",
    "reed_step": ".E..n..E..|.E..n..E..|.Ee.n.eE..|..E.E.E...|..EEEEE...|...nnn....|..nnnn....|.nnnnnnn..|MMNNNNNNMM|MMMMMMMMMM",
    "ice_trail": "..nn......|..nnn.....|..nnnnn...|...NNNNN..|cwccwccwcc|wcccccccwc|bccwcccccb|.b.cb.bc..|...b....b.|..........",
    "desert_wind": "..nn...tt.|..nnn....t|..nnnnnttt|...NNNN...|ttttt.....|.....t....|..ttt..gg.|gg....gyyg|yyggggyyyy|GGGGGGGGGG",
    "mirror_face": ".gggggggg.|.gcwcccbg.|.gwcccbbg.|.gcccbbcg.|.gccbbcwg.|.gcbbcwcg.|.gbbcwccg.|..gcwccg..|...gccg...|....gg....",
    "bell_blow": "w...gg...w|..gggggg..|..gygggG..|..gygggG..|..gygggG..|.gyggggGG.|.gygggggG.|GGGGGGGGGG|....rr....|w...rr...w",
    "comrade_guard": "..t....t..|.ttt..ttt.|..t....t..|.bbb..rrr.|bsssssssrr|bsswwwssrr|.sswwwss..|..sswss...|...sss....|....s.....",
    "keen_edge": ".........w|........ww|..y....wws|......wws.|.....wws..|....wws...|.g.wws..y.|..gws.....|.ngg......|nn..g.....",
    "looter": ".......s..|..gg..sss.|.gyyg..s..|...n......|..nnnnn...|.nnnggnn..|.nnnggnnn.|nnnnnnnnnn|.nnnnnnnn.|..NNNNNN..",
    "half_moon": "...sss....|.....sss..|......sss.|.......sss|.......ssw|.......ssw|.......sss|......sss.|.....sss..|...sss....",
    "ram_head": ".nn....nn.|nNNnttnNNn|nN.tttt.Nn|nN.tkkt.Nn|.nNttttNn.|..ntttttn.|...tttt...|...tkkt...|....tt....|..........",
    "grave_ward": "...mmmm...|..mmmmmm..|.mmmkkmmm.|.mmkkkkmm.|.mmmkkmmm.|.mmmkkmmm.|.mmmkkmmm.|.mmmmmmmM.|.mMmmmmMM.|EeEEeEEeEE",
    "bug_crush": "M..M..M..M|.M.MMMM.M.|..MMrrMM..|MMMrrrrMMM|..MMrrMM..|.MMMMMMMM.|M.MMMMMM.M|..M....M..|gggggggggg|GGGGGGGGGG",
    "armor_split": "ss......ss|sssss.ssss|.ssss.ssS.|.sss.sssS.|.ssss.ssS.|.sss.sssS.|..sss.sS..|..ss.ssS..|..sss.sS..|...s.ss...",
    "last_verdict": "...wwww...|..wwwwww..|..wkwwkw..|..wwwwww..|...wkkw...|...w..w...|.r......r.|rrrrrrrrrr|.r......r.|..........",
    "shadow_cut": "..kkkk....|.kkkkkk...|.kPkkPk..w|.kkkkkk.ws|..kkkk.ws.|.kkkkkws..|kkkkkkgk..|kkkkkgkgk.|kkkkkkkkk.|kkkkkkkkk.",
    "feather_blade": "........ww|......wwws|.....wwsw.|....wwsww.|...wwsww..|...wsww...|..wsww....|..sw......|.g........|n.........",
    "shark_tooth": "bbbbbbbbbb|BbbbbbbbbB|wBwBwBwBwB|wwwwwwwwww|w.w.w.w.w.|...........|.w.w.w.w.w|wwwwwwwwww|BbbbbbbbbB|bbbbbbbbbb",
    "skewer": ".........s|.......sss|......ss..|..rr.s....|.rrrr..rr.|.rrrr.rrrr|..rr..rrrr|...n...rr.|..n.......|nn........",
    "long_arm": ".......sss|........ss|.......s.s|......n...|.....n....|....n.....|...n......|..n.......|gn........|.g........",
    "loyal_spear": "......sss.|..eee.sss.|.e...ess..|e....n.e..|....n..e..|...n...e..|..n..eee..|.n....eee.|n......e..|..........",
    "storm_call": ".mmm.mmm..|mmmmmmmmm.|mmmmmmmmmm|.MMMMMMMM.|....yy....|...yy.....|..yyyyy...|....yy....|...yy.....|...y......",
    "anvil_blow": "...nn.....|.sssss....|.sssss..o.|...n...o..|.......o.o|SSSSSSSSS.|SssssssSSS|..SssSS...|..SssS....|.SSSSSS...",
    "lead_foot": "...nnn....|...nnn....|...nnnn...|...nnnnnn.|...NNNNNNN|..MMMMMMMM|.MmmmmmmmM|.MmMmMmMmM|.MmmmmmmmM|.MMMMMMMMM",
    "tight_string": "nn........|n.nn....s.|n...n..sss|n....n..n.|gsssssnnnn|n....n..n.|n...n..sss|n.nn....s.|nn........|..........",
    "punch_hole": "....mmm...|...mMMMm..|...mMMMm..|r..mMkMm.s|rnnnnnnnss|r..mMkMm.s|...mMMMm..|...mMMMm..|....mmm...|..........",
    "quick_load": "....gg....|...yyyy...|.nnnnnnnn.|n..n..n..n|s...nn...s|.s..nn..s.|..ssnnss..|....nn....|....nn....|....NN....",
    "stingy_quiver": "..r.r.r...|..w.w.w...|..n.n.n...|.nnnnnnn..|.nNNNNNn..|.nnnnnnn..|.nnggnnn..|.nnggnnn..|.nnnnnnn..|..NNNNN...",
    "wind_arrow": "cc...cc...|..c.c..c..|...c......|r........s|rnnnnnnnss|r........s|...c......|..c.c..c..|cc...cc...|..........",
    "triple_load": "......s...|r...nsss..|.rnnn.s...|........s.|r......sss|rnnnnnnnss|r......sss|........s.|.rnnn.s...|r...nsss..",
    "drip_mana": "....b.....|...bb.....|...bbb....|..bcbbb...|.bcbbbbb..|.bcbbbbb..|.bbbbbbB..|.bbbbbBB..|..bbBBB...|..........",
    "swift_tongue": ".......pp.|.......pwp|y......ppn|.yy.....n.|......n...|yyy..n....|....n.....|y..n......|..n.......|.n........",
    "wide_ring": "..pppppp..|.p......p.|p...pp...p|p..p..p..p|p.p.ww.p.p|p.p.ww.p.p|p..p..p..p|p...pp...p|.p......p.|..pppppp..",
    "mole_claw": "s..s..s..s|s..s..s..s|ss.ss.ss.s|.s..s..s..|.nn.nn.nn.|.nnnnnnnn.|.nnnnnnnn.|..nnnnnn..|NnNNnNNnNN|NNNNNNNNNN",
    "rich_vein": "MMMMMMMMMM|MggMMMMMMM|MgygMMMggM|MMggMMgygM|MMMMggggMM|MMMgyggMMM|MMggggMMMM|MggMMMMggM|MMMMMMgygM|MMMMMMMggM",
    "fine_work": "....cc....|...cwcb...|..cwccbb..|.cwcccbbb.|.cccccbbb.|..ccccbb..|...cccb...|t...cb...t|tt..tt..tt|.tttttttt.",
    "lumber_arm": ".sss......|ssssn.....|ssss.n....|.ss...n...|.....n.n..|.nnnn.....|nttttn....|ntNNtnnnn.|nttttnNNNn|.nnnnnnnn.",
    "lush_forest": "....ee....|...eeee...|..eeEeee..|.eeeeeEee.|..eEeeee..|.eeeeEeee.|eeEeeeeeEe|....nn....|...nnnn...|..tttttt..",
    "sapling_care": "....ee....|..e.ee.e..|.eee..eee.|..ee.eee..|....nn....|....nn....|...nnnn...|.NNNNNNNN.|..nnnnnn..|...nnnn...",
    "fertile_soil": ".g..g..g..|ygy.g.ygy.|.g.ygy.g..|.E..g..E..|.Ee.E.eE..|..E.E.E...|NNNNNNNNNN|nNnnNnnNnn|NNNNNNNNNN|nnNnnNnnNn",
    "treasure_nose": "eeEeeEeeEe|NNNNNNNNNN|NnnNNnnNNN|NNnnnnnnNN|NnggggggnN|NngyggggnN|NnGGkkGGnN|NnggggggnN|NNnnnnnnNN|NNNNNNNNNN",
    "sea_luck": "....gg....|...gyyg...|..gyyyyg..|...gyyg...|....gg....|..........|c.cc.cc.cc|bcbbcbbcbb|bbbbbbbbbb|BBbBBbBBbB",
    "sweet_bait": "...s......|...s......|...s..ff..|...s.f..f.|...s.f.ff.|s..s.ff...|ss.sff....|.sss.f....|......f...|.....ff...",
    "double_catch": "..bbb...b.|.bbbbb.bb.|bwkbbbbbb.|.bbbbb.bb.|..bbb...b.|...ooo...o|..ooooo.oo|.owkoooooo|..ooooo.oo|...ooo...o",
    "crane_neck": "...ww.....|..wkwoo...|..ww......|..ww......|...ww.....|....ww....|.....ww...|.....wwww.|....wwwwws|....wwwsss",
    "threshing_wind": ".g.g......|ggyg...cc.|.gyg.cc..c|..g.c.....|..G...ccc.|..G.cc...c|..Gc......|..G...cc..|..G.cc..c.|..G.......",
    "giant_fell": "...tttt...|..tttttt..|..tkttkt..|..tttttt..|..tNNNNt..|r..tttt..r|.rrnnnnrr.|..rrnnrr..|.nn.rr.nn.|.nn.rr.nn.",
    "whirlwind": "..cccccc..|.c......c.|...cccc..c|..c....c.c|.c..ww.c.c|.c..w..c..|.c...cc..c|..c.....c.|...ccccc..|......s...",
    "sticky_curse": "..PPPPPP..|.PPPPPPPP.|.PPppPPPP.|.PPPPPPPP.|.eePPPPee.|.eeeeeeee.|.e.ee.eee.|.e..e..e..|....e..e..|....e.....",
    "ash_curse": "....r.....|...ro.....|..rooor...|..royor...|.royyoor..|.royyyor..|..rrrrr...|.MMmMMmM..|MmMMmMMMm.|MMMMMMMMMM",
    "xp": "....p.....|....pp....|...ppp....|...pwpp...|..ppwwpp..|.pppwwppp.|..ppwwpp..|...pwpp...|....pP....|....P.....",
}


def plate(pal):
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    for y in range(16):
        for x in range(16):
            e = min(x, y, 15 - x, 15 - y)
            if (x in (0, 15) and y in (0, 1, 14, 15)) or (y in (0, 15) and x in (0, 1, 14, 15)):
                continue
            c = "o" if e == 0 or (x, y) in ((1, 1), (14, 1), (1, 14), (14, 14)) else \
                ("3" if y == 1 or x == 1 else "0") if e == 1 else "2" if x + y < 12 else "1"
            im.putpixel((x, y), pal[c])
    return im


def icon(k):
    im = plate(CURSE if k.endswith("curse") else PLATE)
    rows = A[k].split("|")
    px = {}
    for j, r in enumerate(rows[:10]):
        for i, ch in enumerate(r[:10]):
            if ch != ".":
                px[(i + 3, j + 3)] = C[ch]
    for (x, y) in px:                                         # işaretin altına ince gölge
        for q in ((x + 1, y + 1), (x, y + 1)):
            if q not in px and 1 < q[0] < 14 and 1 < q[1] < 14:
                im.putpixel(q, h("2a1c44") if not k.endswith("curse") else h("2c1018"))
    for q, c in px.items():
        im.putpixel(q, c)
    return im


def main():
    for k in A:
        (gem() if k == "xp" else icon(k)).save(os.path.join(SPR, "ench_%s.png" % k), optimize=True)
    from game.v1043.enchant import E, CURSES
    miss = [k for k in list(E) + list(CURSES) if k not in A]
    print(len(A), "simge; eksik:", miss)


def gem():
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    rows = A["xp"].split("|")
    px = {(i + 3, j + 3): C[ch] for j, r in enumerate(rows) for i, ch in enumerate(r) if ch != "."}
    for (x, y) in px:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (x + dx, y + dy) not in px:
                im.putpixel((x + dx, y + dy), h("261a26"))
    for q, c in px.items():
        im.putpixel(q, c)
    return im


if __name__ == "__main__":
    main()
