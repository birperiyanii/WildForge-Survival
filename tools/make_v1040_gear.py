"""1.0.0.4 "Yirmi Dört Diyar" ekipman simgeleri: 16×16, onaylı eşya simgesi tarzı (koyu dış çizgi, üç tonlu gölge).
Silahlar türüne göre çizilir; başlık, ağız ve siper biyomun kendi motifi ve kenar biçimiyle farklılaşır.
Kullanım: python tools/make_v1040_gear.py [çıktı klasörü] (varsayılan assets/sprites). Yalnız geliştirme (Pillow)."""
import os
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
OUTL = (38, 26, 38, 255)


def hx(s):
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))


C = {k: hx(v) for k, v in {
    "0": "261a26", "1": "f8fafc", "2": "c8d0dc", "3": "8a94a8", "4": "5a6478", "5": "3a4256",          # metal / gri
    "w": "a06c40", "W": "c8935a", "e": "6e4428", "E": "543220",                                          # odun
    "g": "4ea83c", "G": "8ed850", "h": "2c7034", "H": "1c4c2c",                                          # yeşil
    "r": "d83a30", "R": "f87058", "s": "94202c", "o": "f08c30", "O": "fcc058", "y": "fce070", "Y": "fff6b8", "q": "b87820",
    "b": "3a78d8", "B": "6cb8f4", "c": "b4e8fc", "C": "e8fafe", "n": "24488c",
    "t": "30b4b0", "T": "8ceade", "u": "1c7480",
    "p": "8a48c0", "P": "bc88ec", "v": "54287c", "V": "e0c4fc",
    "k": "f080b0", "K": "fcc4dc", "j": "b84480",
    "m": "b8925c", "M": "dcc08c", "N": "846040", "a": "545060", "A": "86808e", "z": "2e2a38", "x": "e8dcc0", "X": "b8a888",
}.items()}

# ------------------------------------------------------------------ biyom motifleri (en çok 8×8)
MOTIF = {
    "green_forest": ["...GG...", "..GggG..", ".Ggg.gG.", "Gg.gg..h", "..hggh..", "...wh...", "...w...."],
    "meadow": ["..K.K...", ".KkKkK..", "..kyk...", ".KkykK..", "..KkK...", "...h....", "..hG...."],
    "dense_forest": ["h...H...", ".hh.Hh..", "..hHHhG.", ".GhhH...", "...Hhh..", "..H...h.", "........"],
    "autumn_forest": ["...o....", ".o.O.o..", ".oOOOo..", "roOoOor.", "..rOr...", "...s....", "...s...."],
    "desert": ["...O....", ".O.y.O..", "..yYy...", "OyYYYyO.", "..yYy...", ".O.y.O..", "...O...."],
    "snowy_forest": ["...C....", ".C.c.C..", "..cBc...", "CcBCBcC.", "..cBc...", ".C.c.C..", "...C...."],
    "snowy_mountains": ["....C...", "...CcB..", "..CcB.C.", ".CcBbCcB", ".cBbCcBb", "..bnnbbn", "........"],
    "swamp": ["...G....", "...Gg...", "..Ggg...", ".GggghH.", ".gGgghh.", ".hggghH.", "..hhH..."],
    "rocky_mountains": ["..AA....", ".A2AAa..", "A2AAaaa.", "AAaA2az.", "aaaAAazz", ".zaazzz.", "........"],
    "tropical_forest": ["k...o...", "Kk.oO.t.", ".kKOo.tT", "..kygtT.", "..gGgT..", ".gG.hg..", "........"],
    "savanna": ["x.....x.", "xx...xx.", ".xXmXx..", "..mMm...", ".mzMzm..", "..mXm...", "...N...."],
    "tundra": ["T..G....", ".Tt.Gt.P", "..TtGt.P", ".T.tTGPp", "T.tT.pP.", "..T.p...", "........"],
    "volcanic": ["...y....", "..yO..o.", ".oYyo.y.", ".oYYyoo.", "royYYor.", ".srooos.", "..zszz.."],
    "mushroom_forest": ["..pPPp..", ".pVPPPp.", "pPPPVPPp", "vvPPPvvv", "...xX...", "...xX...", "..xxXX.."],
    "ancient_forest": ["..hGgh..", ".hGGggH.", "hGg.gggH", ".hhwEhH.", "...wE...", "..wwEE..", ".w.wE.E."],
    "luminous_forest": ["..T..Y..", ".YyT.T..", "..YYy...", "TYY1YyT.", "..yYy...", ".T.y.T..", "...T...."],
    "ashlands": ["..V..V..", ".V2222..", ".21112V.", ".101012.", ".21112..", "..2.2.2.", ".V..V..."],
    "blossom_valley": [".K..K...", "KkKKkK..", ".kKyKk..", "KKyYyKK.", ".kKyKk..", "KkKKkK..", ".K..K..."],
    "red_canyon": ["....YY..", "...Yy...", "..YyyY..", "...yyO..", "..yO....", ".yO.....", "yO......"],
    "coral_shores": ["R.R.R...", "RrR.Rr..", ".rRrR.R.", "..RrRRr.", "...rRr..", "...sr...", "..ssrs.."],
    "deep_mire": ["..TTT...", ".T111T..", "T10101T.", "T11111T.", ".tT1Tt..", "..t.t.t.", ".t..t..."],
    "forgotten_ruins": ["..q.q...", ".qOOOq..", "qOy.yOq.", ".O.t.O..", "qOy.yOq.", ".qOOOq..", "..q.q..."],
    "waterfall_valley": ["....C...", "..CBc...", ".CBbBc..", ".BbbbB..", "CBbnbBc.", ".cBbBc..", "..C.C..."],
    "starfall_fields": ["...Y....", "...y....", "..yYy...", "YyY1YyY.", "..yYy...", "...y...P", "...Y.P.."],
}
# 5×5 küçük motif (siper, zırh göğsü, takı)
MINI = {
    "green_forest": [".G.", "GgG", ".h."], "meadow": ["K.K", ".y.", "K.K"], "dense_forest": ["h.G", ".H.", "G.h"],
    "autumn_forest": [".o.", "oOo", ".r."], "desert": ["O.O", ".Y.", "O.O"], "snowy_forest": ["C.C", ".B.", "C.C"],
    "snowy_mountains": [".C.", "CBb", ".n."], "swamp": [".G.", "ggg", ".h."], "rocky_mountains": ["A2a", "2Aa", "aaz"],
    "tropical_forest": ["o.t", ".y.", "k.g"], "savanna": ["x.x", ".M.", ".x."], "tundra": ["T.P", ".T.", "G.p"],
    "volcanic": [".y.", "oYo", "ror"], "mushroom_forest": ["pPp", "PVP", ".x."], "ancient_forest": [".g.", "gGg", ".w."],
    "luminous_forest": [".T.", "TYT", ".T."], "ashlands": ["212", "101", ".2."], "blossom_valley": ["K.K", "kYk", "K.K"],
    "red_canyon": [".Yy", ".y.", "yO."], "coral_shores": ["R.R", "rRr", ".s."], "deep_mire": ["T1T", "101", "t.t"],
    "forgotten_ruins": ["qOq", "OtO", "qOq"], "waterfall_valley": [".c.", "cBc", "BbB"], "starfall_fields": [".Y.", "Y1Y", ".Y."],
}
# biyom paleti: ana (açık, orta, koyu) · ikinci (açık, orta, koyu) · sap (açık, koyu)
PAL = {
    "green_forest": ("Gg h", "Wwe", "we"), "meadow": ("12 3", "Kkj", "Ww"), "dense_forest": ("gh H", "23 4", "eE"),
    "autumn_forest": ("Oor", "Ors", "we"), "desert": ("YOq", "MmN", "mN"), "snowy_forest": ("CcB", "123", "we"),
    "snowy_mountains": ("cBb", "23 4", "ae"), "swamp": ("Ggh", "mNE", "eE"), "rocky_mountains": ("2Aa", "Aaz", "wE"),
    "tropical_forest": ("GgH", "OoR", "Ww"), "savanna": ("MmN", "xXm", "wE"), "tundra": ("1xX", "Ttu", "XN"),
    "volcanic": ("aza", "yor", "zE"), "mushroom_forest": ("xXm", "VPp", "XN"), "ancient_forest": ("Wwe", "Ggh", "wE"),
    "luminous_forest": ("1TT", "Yyt", "we"), "ashlands": ("Aaz", "Ror", "az"), "blossom_valley": ("1Kk", "Ggh", "Ww"),
    "red_canyon": ("OoR", "Yyq", "Ne"), "coral_shores": ("RrS", "Ttu", "MN"), "deep_mire": ("Ttu", "aaz", "eE"),
    "forgotten_ruins": ("Oqe", "Ttu", "34"), "waterfall_valley": ("CBb", "123", "Ww"), "starfall_fields": ("YyO", "VPp", "vz"),
}


def pal(b):
    out = []
    for s in PAL[b]:
        s = s.replace(" ", "")
        s = s.replace("S", "s")
        s = (s + s[-1] * 3)[:3]
        out.append([C[c] for c in s])
    return out


class Art:
    def __init__(self):
        self.px = {}

    def p(self, x, y, c):
        if c is not None and 0 <= x < 16 and 0 <= y < 16:
            self.px[(x, y)] = C[c] if isinstance(c, str) else c

    def stamp(self, rows, x, y, flip=False):
        for j, r in enumerate(rows):
            r = r[::-1] if flip else r
            for i, ch in enumerate(r):
                if ch != ".":
                    self.p(x + i, y + j, ch)

    def grid(self, rows, roles):
        """rol harfleri: roles sözlüğü; yoksa C."""
        for j, r in enumerate(rows):
            for i, ch in enumerate(r):
                if ch != "." and ch != " ":
                    self.p(i, j, roles.get(ch) or C.get(ch))

    def image(self):
        im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
        q = im.load()
        for (x, y), c in self.px.items():
            q[x, y] = tuple(c[:3]) + (255,)
        for y in range(16):
            for x in range(16):
                if (x, y) not in self.px and any((x + a, y + b) in self.px for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                    q[x, y] = OUTL
        return im


def shaft(a, x0, y0, n, col):
    """Sol alttan sağ üste sap."""
    for i in range(n):
        a.p(x0 + i, y0 - i, col[0])
        a.p(x0 + i, y0 - i + 1, col[1])


# ağız kenar biçimi: s (0 kabza ucu … 1 uç) -> kaç piksel taşma (sol, sağ)
EDGE = {"smooth": lambda i: (0, 0), "thorn": lambda i: (i % 3 == 1, i % 3 == 2), "saw": lambda i: (0, i % 2),
        "ice": lambda i: (i % 4 == 1, i % 4 == 3), "leaf": lambda i: ((2 <= i <= 6), (2 <= i <= 6)),
        "wave": lambda i: (i % 4 < 2, i % 4 >= 2), "crack": lambda i: (0, 0), "wide": lambda i: (1, 1)}


def blade(a, x, y, n, w, cols, edge="smooth", crack=None):
    """(x,y) kabzadan sağ üste n adım, w yarı genişlik (0 ince, 1 orta, 2 geniş)."""
    l, m, d = cols
    f = EDGE[edge]
    for i in range(n):
        el, er = f(i)
        ww = w if i < n - 1 else max(0, w - 1)
        cx, cy = x + i, y - i
        a.p(cx, cy, m)
        for k in range(1, ww + 1 + int(bool(el)) * (i < n - 1)):
            a.p(cx - k, cy, l)
            if k <= ww:
                a.p(cx - k + 1, cy - 1, l)
        for k in range(1, ww + 1 + int(bool(er)) * (i < n - 1)):
            a.p(cx, cy + k, d)
            if k <= ww:
                a.p(cx + 1, cy + k - 1, d)
        if ww == 0:
            a.p(cx, cy + 1, d)
    if crack:
        for i in range(1, n - 1, 2):
            a.p(x + i, y - i, crack)


def guard(a, x, y, cols, size=2):
    for k in range(-size, size + 1):
        a.p(x + k, y + k, cols[0] if k < 0 else cols[1] if k == 0 else cols[2])


def weapon(typ, b, w):
    """w: {'edge','var','crack','head'} türe özgü seçenekler."""
    a = Art()
    M, A2, H = pal(b) if "pal" not in w else [[C[c] for c in q] for q in (w["pal"][0], w["pal"][1], w["pal"][2] + w["pal"][2][-1])]
    b = w.get("motif", b)
    var = w.get("var", 0)
    if typ in ("sword", "guard_blade", "heavy_sword"):
        if typ == "heavy_sword":
            shaft(a, 1, 13, 4, H)
            blade(a, 5, 10, 9, 2, M, w.get("edge", "smooth"), w.get("crack"))
            guard(a, 4, 11, A2, 3)
            a.stamp(MINI[b], 0, 12)
        else:
            shaft(a, 2, 13, 3, H)
            blade(a, 5, 10, 9, 1, M, w.get("edge", "smooth"), w.get("crack"))
            guard(a, 4, 11, A2, 2)
            a.p(2, 13, A2[0])
        if typ == "guard_blade":
            sh = ["mmmmm", "mlllm", "mlldm", "mlddm", ".mdm.", "..m.."] if var == 0 else \
                 ["..m..", ".mlm.", "mlllm", "mlddm", ".mdm.", "..m.."] if var == 1 else \
                 [".mmm.", "mlllm", "mlllm", "mlddm", "mdddm", ".mmm."]
            a.grid([" " * 16] * 8 + [" " * 9 + r for r in sh], {"m": A2[2], "l": A2[0], "d": A2[1]})
            a.stamp(MINI[b], 10, 9)
    elif typ in ("dagger",):
        shaft(a, 3, 12, 3, H)
        blade(a, 6, 9, 6, 1, M, w.get("edge", "smooth"))
        guard(a, 5, 10, A2, 2)
    elif typ == "dual_daggers":
        for dx, dy in ((0, 0), (5, 5)) if var == 0 else ((0, 1), (6, 4)):
            shaft(a, 1 + dx, 8 + dy, 2, H)
            blade(a, 3 + dx, 6 + dy, 6, 0, M, w.get("edge", "smooth"))
            a.p(2 + dx, 6 + dy, A2[0])
            a.p(4 + dx, 8 + dy, A2[2])
            blade(a, 3 + dx, 6 + dy, 5, 1, M)
    elif typ in ("spear", "long_spear", "javelin"):
        if typ == "javelin":                              # cirit atıcı: kundaklı, üstünde cirit
            shaft(a, 1, 14, 8, H)
            for i in range(6):
                a.p(5 + i, 13 - i, A2[1])
                a.p(5 + i, 14 - i, A2[2])
            for i in range(3, 13):
                a.p(i, 13 - i, H[0])
            blade(a, 11, 3, 4, 1, M, w.get("edge", "smooth"))
            a.stamp(MINI[b], 3, 10)
        else:
            shaft(a, 0, 15, 11, H)
            if var == 0:
                blade(a, 10, 5, 5, 1, M, w.get("edge", "leaf"))
            elif var == 1:                                # çatallı uç
                blade(a, 10, 5, 6, 0, M)
                for i in range(4):
                    a.p(8 + i, 4 - i, M[0])
                    a.p(11 + i, 7 - i, M[2])
            else:
                blade(a, 9, 6, 6, 1, M, w.get("edge", "smooth"))
            a.stamp(MINI[b], 7, 6) if var != 1 else a.stamp(MINI[b], 8, 5)
    elif typ in ("hammer", "light_hammer"):
        n = 8 if typ == "hammer" else 9
        shaft(a, 1, 14, n, H)
        big = typ == "hammer"
        if var == 3:                                      # motif baş (mantar, meşe topuzu)
            a.stamp(MOTIF[b], 7, 1)
        else:
            s = 3 if big else 2
            cx, cy = 10, 5
            for i in range(-s - 1, s + 2):
                for k in range(-2, 3 if big else 2):
                    x, y = cx + i + (k // 2), cy + i - (k + 1) // 2
                    a.p(x, y, M[0] if k > 0 else M[1] if k > -1 else M[2])
                    a.p(x, y + 1, M[1] if k > 0 else M[2])
            if var == 1:                                  # dikenli
                for q in ((6, 3), (9, 0), (14, 5), (12, 11), (15, 8)):
                    a.p(q[0], q[1], A2[0])
            a.stamp(MINI[b], 9, 4)
    elif typ in ("war_axe", "hand_axe", "two_hand_axe"):
        shaft(a, 1 if typ != "hand_axe" else 3, 14 if typ != "hand_axe" else 12, 11 if typ != "hand_axe" else 8, H)
        ax = ["....lll.", "...llmm.", "..llmmd.", "..lmmmd.", "..lmmdd.", "...ld...", "........"]
        roles = {"l": M[0], "m": M[1], "d": M[2]}
        if typ == "two_hand_axe":
            a.grid(["......lll.......", ".....lmmmd......", "....lmmmmd......", "....lmmmm.......", "....lmm....l....", ".....l....lmd...",
                    ".........lmmd...", "........lmmmd...", ".........lmd....", "..........d....."], roles)
        elif typ == "war_axe":
            a.grid(["................", ".....ll.........", "....lmmm........", "...lmmmmd.......", "...lmmmmm.......", "...lmmmmd.......",
                    "....lmmd........", ".....ll........."], roles)
            for q in ((2, 4), (4, 1), (4, 8)):
                a.p(q[0], q[1], A2[0])
        else:
            a.grid(["................", "................", "......xx........", ".....xxXm.......", ".....xXXm.......", ".....xXm........", "......m........."], {})
        a.stamp(MINI[b], 9, 3) if typ != "hand_axe" else a.stamp(MINI[b], 9, 5)
    elif typ == "scythe":
        shaft(a, 2, 14, 10, H)
        rows = [["....lllllll.....", "..llmmmmmmmm....", ".lmmddd..ddmm...", "lmd.........m...", "ld..............", "l..............."],
                ["...l.l.l.l......", "..llllllllll....", ".lmmmmmmmmmmm...", "lmd.d.d.d..mm...", "ld..............", "l..............."],
                [".....llllll.....", "...llmmmmmmm....", "..lmmmmdd.mmm...", ".lmmd....d.mm...", "lmd.............", "ld.............."]][var]
        a.grid([""] + rows, {"l": M[0], "m": M[1], "d": M[2]})
        a.stamp(MINI[b], 10, 3)
    elif typ == "claws":
        for i, (x, n) in enumerate(((3, 7), (7, 8), (11, 7))):
            for k in range(n):
                c = M[0] if k < 2 else M[1] if k < 5 else M[2]
                a.p(x + (1 if k < 2 else 0) + (1 if k < 1 and var else 0), 1 + (i != 1) + k, c)
                a.p(x + 1 + (1 if k < 2 else 0), 1 + (i != 1) + k, M[2] if k > 1 else M[1])
        a.grid([""] * 9 + ["..xxxxxxxxxxx...", "..xyyyyyyyyzx...", "...yyyyyyyyz....", "....xzzzzzx.....", ".....yyyyz......"],
               {"x": A2[0], "y": A2[1], "z": A2[2]})
        a.stamp(MINI[b], 6, 10)
    elif typ == "chain":
        shaft(a, 0, 14, 4, H)
        ch = [(4, 10), (5, 9), (6, 8), (7, 9), (8, 8), (9, 7), (10, 6)] if var != 1 else \
             [(4, 10), (5, 9), (6, 9), (7, 10), (8, 10), (9, 9), (9, 8), (10, 7)]
        for i, q in enumerate(ch):
            a.p(q[0], q[1], (C["2"] if i % 2 else C["4"]) if w.get("metal", 1) else (M[0] if i % 2 else M[2]))
        if var == 0:                                      # kanca
            a.grid([".........lll....", "........lm.dm...", "........l...m...", "............m...", "...........md...", "..........md....", ".........md....."],
                   {"l": M[0], "m": M[1], "d": M[2]})
        elif var == 1:                                    # akrep iğnesi / kırbaç ucu
            a.grid(["........lll.....", ".......lmmmd....", ".......lm..md...", ".......d...mm...", "..........lmmd..", "..........lmd...", "..........md...."],
                   {"l": M[0], "m": M[1], "d": M[2]})
        else:                                             # topuz
            a.stamp(MOTIF[b], 8, 0)
    elif typ == "boomerang":
        g = [["..lll...........", ".lmmml..........", ".lmmmml.........", "..lmmmml........", "...lmmmml.......", "....lmmmml......", ".....lmmmd......",
              ".....lmmmd......", "....lmmmd.......", "...lmmmd........", "..lmmmd.........", "..lmmd..........", "...dd..........."],
             ["....llll........", "...lmmmml.......", "..lmmmmmml......", "..lmmddmmml.....", "..lmd..dmmml....", "...l....dmmml...", ".........dmmd...",
              "..........dmmd..", "..........dmmd..", "..........mmd...", "...........d...."],
             [".....l.l.l......", "...lxlxlxlxl....", "..lmxmxmxmxml...", ".lmmmxmxmxmmml..", ".lmmmmxxxmmmml..", "..dmmmmxmmmmd...", "....dmmxmmd.....",
              "......hhH.......", "......hhH.......", "......hhH......."]][var]
        a.grid(["", ""] + g, {"l": M[0], "m": M[1], "d": M[2], "x": A2[1], "h": H[0], "H": H[1]})
        if var == 0:
            for q, c in (((3, 4), A2[0]), ((4, 4), A2[1]), ((3, 12), A2[0]), ((4, 12), A2[1]), ((9, 8), A2[0])):
                a.p(q[0], q[1], c)
        elif var == 1:
            for i, c in enumerate(("r", "o", "y", "g", "B")):
                a.p(9 + i, 7 + i, c)
                a.p(8 + i, 7 + i, c)
    elif typ == "sling":
        a.grid(["................", "..h.......h.....", "..hH.....hH.....", "..shH...hHs.....", "..s.hH.hH.s.....", "..s..hhH..s.....", "...s.hH..s......",
                "...sshHsss......", "....xyyyz.......", ".....hH.........", ".....hH.........", ".....hH.........", ".....hH.........", ".....hH........."],
               {"h": H[0], "H": H[1], "s": C["x"], "x": A2[0], "y": A2[1], "z": A2[2]})
        a.stamp(MOTIF[b][:6] if var else [".yY.", "yYyO", "OyOq", ".Oq."], 9, 8)
    elif typ == "bow":
        l, m, d = M
        st = C[w.get("string", "x")]
        g = [["..ll............", "..slll..........", "..s.mmmm........", "..s....lll......", "...s.....lm.....", "...s......lm....", "....s......lm...", ".....s.....hh...",
              "......s....hh...", ".......s....m...", "........ss..md..", "..........ssmd..", "............sd..", "............dd.."],
             [".ll.............", "l..l............", "..ssllll........", "...s...mmm......", "...s.....mm.....", "....s.....hh....", "....s......hh...", ".....s......m...",
              "......s.....md..", ".......s.....m..", "........ss...m..", "..........ssmm..", "............m..d", ".............dd."],
             ["....l...........", "..lll...........", "...slllll.......", "...s.l.mmll.....", "...s.....mml....", "....s....l.mm...", "....s......hh...", ".....s.....hh...",
              "......s.....ml..", ".......s....md..", "........s..lmd..", ".........ss.md..", "...........sdd..", "............d.d."],
             ["..l.............", ".lll............", "..sll.l.........", "..s.lll.........", "...s..mlll......", "...s....mml.l...", "....s.....mll...", "....s......hh...",
              ".....s.....hh.l.", "......s.....ml..", ".......ss...md..", ".........ss.md..", "...........sdd..", "............d..."]][w.get("var", 0)]
        a.grid([""] + g, {"l": l, "m": m, "d": d, "s": st, "h": H[0]})
        a.stamp(MINI[b], 10, 7)
    elif typ == "crossbow":
        shaft(a, 2, 13, 8, H)
        for i, (x, y) in enumerate(((4, 2), (5, 2), (6, 3), (7, 3), (8, 4), (9, 5), (10, 5), (11, 6), (12, 7), (12, 8), (13, 9), (13, 10), (13, 11))):
            a.p(x, y, M[0] if i < 6 else M[1])
            a.p(x, y + 1, M[2])
        for i in range(5):
            a.p(8 + i, 6 - i, C["2"])
        a.p(13, 1, C["1"]), a.p(12, 1, C["2"]), a.p(13, 2, C["3"])
        a.stamp(MOTIF[b][:5] if var else MINI[b], 1 if var else 5, 7 if var else 8)
    elif typ == "blaster":
        g = [["................", "................", "............lm..", "..........llmmd.", "........llmmmmd.", "......llmmxxmd..", "....llmmxxmmd...",
              "...lmmmmmmdd....", "..lmmmmmdd......", ".hlmmmdd........", ".hHmmd..........", "..hHh...........", "..hHH...........", "...hH..........."],
             ["................", "...........ll...", "..........lxxm..", ".........lxxxmd.", ".......llmxxmd..", "......lmmmmmd...", ".....lmmmmdd....",
              "...llmmmmd......", "..lmmmmddh......", "..lmmdd.hH......", "..hHd...hH......", ".hHH............", ".hH.............", "................"],
             ["................", ".........l......", "........lmmlm...", ".......lmxxxmd..", ".......lxxxxxm..", ".......mxxxxmd..", "......lmmxxmd...",
              ".....lmmmmdd....", "....lmmmdd......", "...lmmdd........", "..hHmd..........", ".hHhH...........", ".hH.H...........", "................"]][var]
        a.grid(g, {"l": M[0], "m": M[1], "d": M[2], "x": A2[0], "h": H[0], "H": H[1]})
        a.stamp(MINI[b], 10 if var != 1 else 11, 3 if var != 1 else 2)
    elif typ == "thrown_set":
        if var == 0:                                      # yaprak bıçaklar
            for dx, dy in ((0, 0), (4, 4), (8, 8)):
                a.grid([""] * dy + [" " * dx + r for r in ("..ll..", ".lmmd.", "lmmd..", ".hd...", "h.....")],
                       {"l": M[0], "m": M[1], "d": M[2], "h": H[0]})
            a.p(12, 1, M[0])
        elif var == 1:                                    # obsidyen
            for k, (x, y) in enumerate(((1, 9), (4, 11), (7, 13))):
                blade(a, x + 2, y - 2, 6, 1, M)
                a.p(x, y, A2[1]), a.p(x + 1, y - 1, A2[0]), a.p(x + 1, y, A2[2])
        else:                                             # deniz yıldızı
            sr = ["..l..", "..m..", "lmxml", ".mmm.", ".m.m."]
            for x, y in ((1, 2), (9, 1), (5, 8)):
                a.grid([""] * y + [" " * x + r for r in sr], {"l": M[0], "m": M[1], "x": C["Y"]})
    elif typ == "staff":
        shaft(a, 1, 14, 9, H)
        a.stamp(MOTIF[b], 7, 0)
        if var == 1:
            for q in ((8, 8), (9, 9), (7, 7)):
                a.p(q[0], q[1], M[1])
    elif typ == "orb":
        l, m, d = M
        for y in range(16):
            for x in range(16):
                r = ((x - 7.5) ** 2 + (y - 6) ** 2) ** 0.5
                if r <= 5.6:
                    a.p(x, y, l if (x - 5.5) ** 2 + (y - 4) ** 2 < 3 else m if r < 4.6 and x + y < 16 else d)
        rows = [r[:7] for r in MOTIF[b]][:6]
        a.stamp([r for r in rows], 4, 3)
        a.p(4, 3, "1"), a.p(5, 2, "1")
        base = [["....hhhhhhhh....", "...hHHHHHHHHh..."], ["......hhhh......", "....hhHHHHhh...."], ["...h...hh...h...", "....hhhHHhhh...."]][var % 3]
        a.grid([""] * 12 + base, {"h": A2[1], "H": A2[2]})
        if var == 3:                                      # fener kafesi
            for y in range(1, 12):
                a.p(2, y, A2[2]), a.p(13, y, A2[2])
            for x in range(5, 11):
                a.p(x, 0, A2[1])
    elif typ == "tome":
        l, m, d = M
        for y in range(2, 14):
            for x in range(2, 13):
                a.p(x, y, d if x < 4 or y > 11 else m if x > 4 else l)
        for y in range(3, 14):
            a.p(13, y, "x" if y % 2 else "X")
        for x in range(3, 13):
            a.p(x, 13, "x" if x % 2 else "X")
        for q in ((4, 2), (12, 2), (4, 11), (12, 11)):
            a.p(q[0], q[1], A2[0])
        a.stamp(MOTIF[b], 5, 3)
        if var == 1:
            a.p(13, 7, A2[0]), a.p(12, 7, A2[1]), a.p(14, 7, A2[1])
    elif typ == "club":
        a.grid(["................", "..........WWw...", "........WWwGgw..", ".......WWwggwwe.", ".......WwwwwNwe.", "......WWNwwwwee.", "......WwwwwwNe..", ".....Wwwwwwee...",
                ".....WwNwee.....", "....Wwwee.......", "....Wwe.........", "...wwe..........", "..yMe...........", ".ywe............", ".ee............."], {})
    elif typ == "capmace":
        a.grid(["......PPPPp.....", "....PPVVPPPp....", "...PVVPPPVVPp...", "..PPVPPPPVPPPp..", "..PPPPVPPPPPpp..", "..pPPPPPPPPppv..", "...vvpppppvvv...", "....2.xxX.3.....", ".....2xxX3......",
                "......xxX.......", "......OqO.......", "......xxX.......", "......xxX.......", "......xxX.......", ".......X........"], {})
    elif typ == "rootstaff":
        shaft(a, 1, 14, 8, H)
        a.grid([".........ww.....", ".......wwwee....", "......ww..Gwe...", "......w..GGge...", "......e.GGgge...", ".......eGgghew..", "........egh..we.", "......e..ee...e.", ".....e.e........", "......e........."], {})
    elif typ == "elderaxe":
        shaft(a, 1, 14, 10, H)
        a.grid(["......lll.......", ".....lmmmm......", "....lmmgmm......", "....lmgGg.ww....", "....lmmg.wwe....", ".....ld.wwemll..", "......dwwe.mgml.", ".......we.mgGgd.", "..........mmgmd.",
                "..........dmmd..", "...........dd..."], {"l": C["1"], "m": C["2"], "d": C["3"]})
    elif typ == "horn":
        a.grid(["................", "...........lll..", ".........llmmml.", "........lmmxxxm.", ".......lmmmxxxm.", "......lmmmmxxxd.", ".....lmmmmmmmd..",
                "....lmmmdmmdd...", "...lmmmd.dd.....", "...lmmd.........", "..lmmd..........", "..lmd...........", "..hH............"],
               {"l": C["x"], "m": C["M"], "d": C["N"], "x": C["z"], "h": A2[0], "H": A2[1]})
        a.stamp(MINI[b], 5, 6)
    elif typ == "cauldron":
        a.grid(["....G....T......", "..T...G.........", "....GTG.G.......", "...zzzzzzzzz....", "..zGgGGgGTGgz...", "..aAAAAAAAAAa...", "..aaAaaaaaaza...",
                ".aaAaaaaaaazza..", ".aaAaaaaaaazza..", ".aaaaaaaaaazza..", "..aaaaaaaazza...", "...zaaaaazzz....", "...z.zzzz..z....", "...z.......z...."], {})
        a.stamp(MINI[b], 5, 7)
    elif typ == "totem":
        a.stamp(MOTIF[b], 4, 0)
        a.grid([""] * 7 + ["....mmmmmmm.....", "....lz.l.zd.....", "....llllldd.....", ".....lzzzd......", "....mmmmmmm.....", ".....lwwd.......", ".....lwwd.......", "....hhhhhhh....."],
               {"m": A2[1], "l": H[0], "d": H[1], "z": C["0"], "w": H[0], "h": A2[2]})
    elif typ == "hive":
        a.grid(["......hh........", ".....yYyy.......", "....yYYyyO......", "...qqqqqqqq.....", "...yYYyyyyO.....", "...yYyyyyOO.....", "...qqqqqqqq.....",
                "...yYy00yOO.....", "...yYy00yOO.....", "....qqqqqq......", ".....yyOO.......", "......qq........", "......hH........", "......hH........", "......hH........"],
               {"h": H[0], "H": H[1]})
        a.stamp(["12", "zy"], 12, 3), a.stamp(["12", "zy"], 0, 8)
    elif typ == "bell":
        a.grid(["......qq........", ".....q..q.......", "......OO........", ".....yYOq.......", "....yYyOOq......", "....yYyOOq......", "....yYyOOq......",
                "...yYyyOOOq.....", "...yYyyOOOq.....", "..yYyyyOOOOq....", "..qqqqqqqqqq....", ".....zAAz.......", "......zz........"], {})
        a.stamp(MOTIF[b][:6], 5, 4)
    return a.image()


# silah -> çizim seçenekleri (tür yerine başka gövde: "as")
OPT = {
    "oak_club": {"as": "club"}, "cap_mace": {"as": "capmace"}, "glacier_maul": {}, "rock_breaker": {"var": 1}, "canyon_echo": {},
    "petal_blade": {"edge": "leaf"}, "ruin_blade": {"edge": "saw"}, "comet_blade": {"edge": "wave", "crack": "1"},
    "mountain_heart": {"edge": "wide"}, "lion_mane": {"edge": "thorn"}, "volcano_heart": {"edge": "smooth", "crack": "y"},
    "thorn_dagger": {"edge": "thorn"}, "rose_thorn": {"edge": "saw"}, "ember_knives": {}, "current_blades": {"var": 1},
    "icicle_spear": {"var": 2, "edge": "ice"}, "rainbow_spear": {"var": 1}, "bamboo_pike": {"var": 0}, "copper_pike": {"var": 2},
    "coral_harpoon": {"edge": "thorn"}, "acacia_launcher": {}, "peak_launcher": {"edge": "ice"},
    "hunter_hook": {"var": 0}, "scorpion_tail": {"var": 1}, "cinder_hook": {"var": 0}, "leech_whip": {"var": 1, "metal": 0}, "meteor_flail": {"var": 2},
    "leaf_scythe": {"var": 0}, "antler_scythe": {"var": 1}, "dawn_scythe": {"var": 2},
    "fall_boomerang": {"var": 0}, "parrot_boomerang": {"var": 1, "pal": ("Rrs", "Yyq", "we")}, "blossom_fan": {"var": 2},
    "sand_sling": {"var": 0}, "mud_sling": {"var": 1}, "grove_bow": {"var": 0, "string": "G"}, "horn_bow": {"var": 1}, "moon_bow": {"var": 2, "string": "Y"},
    "cascade_bow": {"var": 3, "string": "C"}, "pinecone_xbow": {"var": 0}, "storm_xbow": {"var": 1},
    "magma_cannon": {"var": 0}, "gear_repeater": {"var": 1}, "star_cannon": {"var": 2}, "shade_leaves": {"var": 0}, "obsidian_fans": {"var": 1}, "star_shuriken": {"var": 2},
    "pollen_orb": {"var": 0}, "aurora_orb": {"var": 1}, "glow_lantern": {"var": 3}, "spring_orb": {"var": 2}, "pearl_orb": {"var": 1, "pal": ("1CK", "Ttu", "MN"), "motif": "waterfall_valley"},
    "autumn_storm": {"var": 0}, "venom_tome": {"var": 1}, "mourning_tome": {"var": 1}, "avalanche_horn": {"as": "horn"}, "witch_cauldron": {"as": "cauldron"},
    "hive_totem": {"as": "hive"}, "drowned_bell": {"as": "bell"}, "granite_guard": {"var": 0}, "moss_guard": {"var": 2}, "sentinel_guard": {"var": 1, "crack": "T"},
    "crocs": {}, "croc_claws": {"var": 0}, "jaguar_claws": {"var": 1, "pal": ("1xX", "Ooe", "wE")}, "root_staff": {"as": "rootstaff"}, "elder_axe": {"as": "elderaxe"}, "sun_staff": {"var": 1}, "wise_branch": {"var": 1},
}

# ------------------------------------------------------------------ zırh
CREST = {   # başlık süsü (0..5. satır), 16 sütun
    "green_forest": ["................", "....g..g..g.....", "....Gg.gg.Gg...."], "meadow": ["...K.K..........", "..KkyK..K.K.....", "...K.K.KkyK....."],
    "dense_forest": ["................", "......hh........", ".....hHHh......."], "autumn_forest": ["............o...", "..o.......oOr...", "..Oo.....oOr...."],
    "desert": ["......MM........", "....MMmmMM......", "...MmmOYmmM....."], "snowy_forest": ["................", "...1x1x1x1x.....", "..1xXxXxXxX1...."],
    "snowy_mountains": [".......C........", "...C..cB..C.....", "...cB.cBb.cB...."], "swamp": ["................", "...G..gg..G.....", "...g0gggg0g....."],
    "rocky_mountains": ["................", ".....2AAa.......", "...22AAAaaz....."], "tropical_forest": ["..r..o..y.......", "..Rr.oO.yg.t....", "...RroOygGtT...."],
    "savanna": ["...M.M.M.M......", "..MmMmMmMmM.....", ".MmNmNmNmNmM...."], "tundra": ["..x..x...x..x...", "...x.x...x.x....", "....xx...xx....."],
    "volcanic": ["......y.........", "...o.yO..y......", "...ro.oryo......"], "mushroom_forest": ["....pPPPPp......", "..pPVPPPVPPp....", ".pPPPPVPPPPPp..."],
    "ancient_forest": [".w...G....w.....", "..w.gGg..w......", "..wwgggwww......"], "luminous_forest": ["......T.........", ".....TYT........", "......T........."],
    "ashlands": ["................", "..z........z....", "..zz......zz...."], "blossom_valley": ["...K...K...K....", "..KyK.KyK.KyK...", "...K.g.K.g.K...."],
    "red_canyon": ["......O.........", "......oO........", ".....RooO......."], "coral_shores": ["...R..R...R.....", "...rR.r..Rr.....", "....r.r..r......"],
    "deep_mire": [".....tttt.......", "....tuuuut......", "...tuuuuuut....."], "forgotten_ruins": [".....qOOq.......", "......qq........", "....OOqqOO......"],
    "waterfall_valley": ["......c.........", ".....cBc........", "....cBbBc......."], "starfall_fields": ["......Y.........", "..Y..YyY..Y.....", "......Y........."],
}
HOODED = {"dense_forest", "deep_mire", "luminous_forest", "blossom_valley", "desert", "ashlands"}
SHOULDER = {"green_forest": "thorn", "dense_forest": "none", "snowy_forest": "fur", "snowy_mountains": "ice", "rocky_mountains": "big", "savanna": "fur",
            "tundra": "fur", "volcanic": "big", "ancient_forest": "big", "coral_shores": "shell", "forgotten_ruins": "big", "red_canyon": "big",
            "starfall_fields": "ice", "swamp": "shell", "autumn_forest": "leaf", "tropical_forest": "leaf"}


def armor(piece, b):
    a = Art()
    M, A2, H = pal(b)
    ro = {"l": M[0], "m": M[1], "d": M[2], "x": A2[0], "y": A2[1], "z": A2[2]}
    if piece == "helmet":
        if b in HOODED:
            g = ["....llllll......", "...lmmmmmmd.....", "..lmmmmmmmmd....", "..lm000000md....", "..lm000000md....", "..lm000000dd....", "..lmm0000mdd....", "...lmmmmmdd.....", "...xyyyyyyz....."]
        else:
            g = ["....llllmm......", "...lllmmmmd.....", "..llmmmmmmdd....", "..lmmmmmmmmd....", "..xyyyyyyyyz....", "..lm00mm00md....", "..lm00mm00dd....", "..lmm.mm.mdd....", "...m..mm..d....."]
        a.grid([""] * 4 + [r.replace("0", "\x00") for r in g], dict(ro, **{"\x00": C["0"]}))
        a.grid([""] + CREST[b], {})
        if b not in HOODED:
            a.stamp(MINI[b], 5, 5) if b in ("volcanic", "forgotten_ruins", "rocky_mountains", "swamp") else None
    elif piece == "chest":
        a.grid(["................", "...ll......mm...", "..llml....lmmd..", ".llmmmllllmmmdd.", ".lmmmmmmmmmmmdd.", ".ll.lmmmmmmd.dd.", "....lmmmmmmd....",
                "....lmmmmmmd....", "....xyyyyyyz....", "....lmmmmmmd....", "....lmmmmmdd....", "....ldmmmmdd....", ".....d....d....."], ro)
        k = SHOULDER.get(b)
        if k == "thorn":
            for q in ((0, 2), (2, 0), (4, 1), (11, 1), (13, 0), (15, 2)):
                a.p(q[0], q[1], A2[0])
        elif k == "fur":
            for x in (1, 2, 3, 4, 11, 12, 13, 14):
                a.p(x, 1 + x % 2, "x"), a.p(x, 2 + x % 2, "X")
        elif k == "ice":
            for q in ((1, 0), (1, 1), (3, 0), (12, 0), (14, 0), (14, 1)):
                a.p(q[0], q[1], "C")
        elif k == "big":
            for x, y in ((1, 1), (2, 1), (3, 1), (12, 1), (13, 1), (14, 1), (0, 2), (0, 3), (15, 2), (15, 3), (1, 2), (14, 2)):
                a.p(x, y, A2[0] if y == 1 else A2[1])
        elif k == "shell":
            for x, c in ((0, 0), (1, 1), (2, 0), (3, 1), (12, 0), (13, 1), (14, 0), (15, 1)):
                a.p(x, 2, A2[c]), a.p(x, 3, A2[2] if x % 2 else A2[1])
        elif k == "leaf":
            for q in ((0, 3), (1, 2), (2, 1), (13, 1), (14, 2), (15, 3)):
                a.p(q[0], q[1], A2[0]), a.p(q[0], q[1] + 1, A2[1])
        a.stamp(MOTIF[b] if b in ("mushroom_forest", "autumn_forest", "snowy_forest", "desert", "starfall_fields", "blossom_valley", "forgotten_ruins", "luminous_forest") else
                MINI[b], 4 if b in ("mushroom_forest", "autumn_forest", "snowy_forest", "desert", "starfall_fields", "blossom_valley", "forgotten_ruins", "luminous_forest") else 6,
                3 if b in ("mushroom_forest", "autumn_forest", "snowy_forest", "desert", "starfall_fields", "blossom_valley", "forgotten_ruins", "luminous_forest") else 4)
    else:
        a.grid(["................", "...xyyyyyyyz....", "...lmmmmmmmd....", "...lmmmmmmmd....", "...lmmmmmmmd....", "...lmmm.mmmd....", "...lmm...mmd....",
                "...xyy...yyz....", "...lmm...mmd....", "...lmm...mmd....", "...lmd...mdd....", "...lmd...mdd....", "...yyz...yyz...."], ro)
        a.stamp(MINI[b], 6, 1)
        k = SHOULDER.get(b)
        if k in ("fur",):
            for x in (3, 4, 5, 9, 10, 11):
                a.p(x, 11, "x"), a.p(x, 12, "X")
        elif k in ("big", "ice", "thorn"):
            for q in ((2, 6), (2, 7), (12, 6), (12, 7)):
                a.p(q[0], q[1], A2[0])
        elif k in ("leaf", "shell"):
            for x in (3, 5, 7, 9, 11):
                a.p(x, 5, A2[0]), a.p(x, 6, A2[1])
    return a.image()


# ------------------------------------------------------------------ takı, rün, büyü, öz, özel eşya
def accessory(kind, b, iid):
    a = Art()
    M, A2, H = pal(b)
    ro = {"l": M[0], "m": M[1], "d": M[2], "x": A2[0], "y": A2[1], "z": A2[2]}
    g_, s_ = ("Y", "O", "q"), ("1", "2", "4")
    mt = [C[c] for c in (g_ if b in ("savanna", "tropical_forest", "volcanic", "starfall_fields", "forgotten_ruins", "ashlands", "ancient_forest") else s_)]
    r2 = dict(ro, u=mt[0], v=mt[1], w=mt[2])
    if kind == "ring":
        a.grid([""] * 6 + ["....uuvvvv......", "...uv....vw.....", "..uv......vw....", "..uv......vw....", "..uv......vw....", "...vv....vw.....", "....vvvvww......"], r2)
        a.stamp(MOTIF[b], 4, 0)
    elif kind == "neck":
        a.grid(["..u..........v..", "..v..........w..", "..u..........v..", "...v........w...", "...u........v...", "....v......w....", ".....u....v....."], r2)
        a.stamp(MOTIF[b], 4, 7)
        for q in ((5, 6), (10, 6), (6, 7), (9, 7)):
            a.p(q[0], q[1], mt[1])
    elif kind == "wrist":
        a.grid([""] * 3 + ["....uuuuuuuu....", "..uuvvvvvvvvww..", ".uvv........vww.", ".uv..........vw.", ".uvv........vww.", ".xyuvvvvvvvvwyz.", "..xyyyyyyyyyyz..", "....wwwwwwww...."], r2)
        a.stamp(MOTIF[b][:6], 4, 6)
    elif kind == "belt":
        a.grid([""] * 5 + [".lllllllllllll..", "lmmmmmmmmmmmmmd.", "mmmmmmmmmmmmmmd.", "dddddddddddddd..", "..m.........m..."], dict(r2, l=H[0], m=H[0], d=H[1]))
        a.stamp(["uuuuuu", "uvvvvw", "uv..vw", "uv..vw", "uvvvvw", "wwwwww"], 4, 4) if False else a.grid([""] * 4 + ["....uuuuuuuu", "....uvvvvvvw", "....uv....vw", "....uv....vw", "....uvvvvvvw", "....wwwwwwww"], r2)
        a.stamp(MINI[b], 6, 5)
        if iid == "oasis_flask":
            a.grid([""] * 8 + ["..........ee....", ".........eBBe...", ".........eBbbe..", ".........ebbbe..", "..........eee..."], {})
        elif iid == "acorn_belt":
            a.stamp(["NNN", "mMm", ".m."], 1, 9), a.stamp(["NNN", "mMm", ".m."], 11, 9)
    elif kind == "brooch":
        a.grid([""] * 3 + ["....uuuuuuu.....", "...uvvvvvvvw....", "..uvzzzzzzzvw...", "..uvzzzzzzzvw...", "..uvzzzzzzzvw...", "..uvzzzzzzzvw...", "..uvzzzzzzzvw...", "...uvvvvvvvw....", "....wwwwwww....."], dict(r2, z=C["5"]))
        a.stamp(MOTIF[b][:7], 4, 4)
    elif kind == "cape":
        a.grid(["................", "....uv....vw....", "...lllllllllm...", "...lmmmmmmmmd...", "..llmmmmmmmmmd..", "..lmmmmmmmmmmd..", "..lmmmmmmmmmmd..", ".llmmmmmmmmmmmd.",
                ".lmmmmmmmmmmmmd.", ".lmmmmmmmmmmmdd.", ".lmmdmmmdmmmdmd.", ".lmd.lmd.lmd.dd.", "..d...d...d....."], r2)
        a.stamp(MOTIF[b], 4, 4)
    else:                                                 # charm
        if iid == "climber_boots":
            a.grid(["................", "................", "..uuv...........", "..uvv...........", "..lmmd..........", "..lmmd..........", "..lmmdd.........", "..lmmmmddd......",
                    "..lmmmmmmmd.....", "..xyyyyyyyz.....", "..u.v.u.v.w.....", "..v...v...v....."], dict(r2, l=H[0], m=H[0], d=H[1]))
            a.stamp(MINI[b], 9, 3)
        elif iid in ("aurora_lantern", "soul_lantern"):
            a.grid(["......uv........", ".....u..v.......", "....uvvvvw......", "...uvvvvvvw.....", "...v......w.....", "...v......w.....", "...v......w.....", "...v......w.....",
                    "...v......w.....", "...v......w.....", "...v......w.....", "...uvvvvvvw.....", "....wwwwww......"], r2)
            a.grid([""] * 4 + ["....zzzzzz"] * 7, {"z": C["5"]})
            a.stamp([r[:7] for r in MOTIF[b]], 4 if iid != "soul_lantern" else 3, 4)
            for y in range(4, 11):
                a.p(3, y, mt[1]), a.p(10, y, mt[2])
        else:
            a.grid(["......vv........", ".....v..v.......", "......vv........", "....uuuuuu......", "...uvvvvvvw.....", "..uvyyyyyyvw....", "..uvyyyyyyvw....", "..uvyyyyyyvw....", "..uvyyyyyyvw....",
                    "..uvyyyyyyvw....", "..uvyyyyyyvw....", "...uvvvvvvw.....", "....wwwwww......", ".....x..z.......", ".....y..y......."], dict(r2, y=C["z"]))
            a.stamp(MOTIF[b], 3, 5)
    return a.image()


GLYPH = {   # rün oyması 5×7
    "green_forest": ["..#..", ".###.", "#.#.#", "..#..", "..#..", ".#.#.", "#...#"], "meadow": [".#.#.", "#.#.#", ".#.#.", "..#..", "..#..", ".##..", "..#.."],
    "dense_forest": ["#...#", ".#.#.", "..#..", "##.##", "..#..", ".#.#.", "#...#"], "autumn_forest": ["###..", "...#.", ".##..", "#....", ".###.", "....#", "..##."],
    "desert": ["#.#.#", ".###.", "#####", ".###.", "#.#.#", ".....", "#####"], "snowy_forest": ["..#..", "#.#.#", ".###.", "#####", ".###.", "#.#.#", "..#.."],
    "snowy_mountains": ["..#..", ".#.#.", "#...#", "..#..", ".#.#.", "#...#", "#####"], "swamp": ["#...#", ".#.#.", ".###.", "#.#.#", ".###.", "..#..", "..#.."],
    "rocky_mountains": ["#####", "#...#", "#.#.#", "#...#", "#####", ".#.#.", ".#.#."], "tropical_forest": ["#....", "##..#", "#.##.", "#..#.", ".#.#.", "..#..", ".#..."],
    "savanna": ["#...#", "#...#", ".#.#.", "..#..", "..#..", ".#.#.", "..#.."], "tundra": ["#..#.", ".#..#", "#..#.", ".#..#", ".....", "#####", "..#.."],
    "volcanic": ["..#..", ".##..", ".#.#.", "#..##", "#...#", "#...#", ".###."], "mushroom_forest": [".###.", "#...#", "#####", "..#..", "..#..", ".#.#.", ".###."],
    "ancient_forest": ["#.#.#", ".###.", "..#..", ".###.", "#.#.#", "..#..", ".###."], "luminous_forest": ["..#..", "..#..", "##.##", "..#..", "..#..", "#...#", ".###."],
    "ashlands": [".###.", "#.#.#", "#####", ".#.#.", ".....", "#.#.#", ".#.#."], "blossom_valley": [".#.#.", "#.#.#", "#...#", ".#.#.", "..#..", ".#...", "..#.."],
    "red_canyon": ["...#.", "..#..", ".####", "...#.", "..#..", ".#...", "#...."], "coral_shores": [".....", ".#..#", "#.##.", ".....", ".#..#", "#.##.", "....."],
    "deep_mire": [".###.", "#...#", "#.#.#", "#...#", ".###.", "..#..", ".#.#."], "forgotten_ruins": ["#####", "#....", "#.###", "#.#.#", "#...#", "#####", "....."],
    "waterfall_valley": ["#.#.#", "#.#.#", "#.#.#", ".#.#.", ".....", "#.#.#", ".#.#."], "starfall_fields": ["..#..", "..#..", "#####", ".###.", ".#.#.", "#...#", "....."],
}


def rune(b, tier):
    a = Art()
    M, A2, H = pal(b)
    a.grid(["................", "....gGGGGg......", "...gGLLLLGg.....", "..gGLGGGGLGg....", "..gLGGGGGGGg....", "..gGGGGGGGGg....", "..gGGGGGGGGg....", "..gGGGGGGGGg....", "..gGGGGGGGGg....",
            "..gGGGGGGGGg....", "..gGGGGGGGGg....", "...gGGGGGGg.....", "....gggggg......"], {"g": C["4"], "G": C["3"], "L": C["2"]} if tier < 3 else {"g": C["q"], "G": C["5"], "L": C["O"]})
    col = {"volcanic": "o", "ashlands": "R", "savanna": "O", "tundra": "T", "rocky_mountains": "y", "snowy_mountains": "c", "ancient_forest": "G", "mushroom_forest": "P",
           "blossom_valley": "K", "coral_shores": "R", "deep_mire": "T", "forgotten_ruins": "O", "red_canyon": "Y", "autumn_forest": "o", "desert": "y", "dense_forest": "G",
           "waterfall_valley": "c", "starfall_fields": "Y", "luminous_forest": "Y", "meadow": "K", "tropical_forest": "k", "swamp": "G"}.get(b)
    col = C[col] if col else M[0]
    for j, r in enumerate(GLYPH[b]):
        for i, ch in enumerate(r):
            if ch == "#":
                a.p(4 + i, 3 + j, col)
    im = a.image()
    q = im.load()
    for i in range(tier):                                  # kademe: taşın alt kenarında 1, 2 ya da 3 nokta
        q[6 - (tier - 1) + i * 2, 11] = tuple(C["Y"]) + (255,)
    return im


def spell(b, kind):
    """Büyü simgesi: biyom motifi, büyü türünün hareketiyle."""
    a = Art()
    M, A2, H = pal(b)
    c0, c1, c2 = M
    if kind in ("zone", "aura", "veil"):
        for q in ((1, 11), (2, 12), (3, 13), (4, 13), (5, 14), (6, 14), (7, 14), (8, 14), (9, 14), (10, 13), (11, 13), (12, 12), (13, 11), (2, 9), (1, 10), (12, 9), (13, 10)):
            a.p(q[0], q[1], c1 if q[1] > 11 else c0)
        for q in ((4, 11), (7, 12), (10, 11)):
            a.p(q[0], q[1], c0)
        a.stamp(MOTIF[b], 4, 2)
    elif kind in ("wave", "lance", "chain"):
        for k in range(3):
            for i in range(4 + k * 2):
                x, y = 6 + k * 3 + (1 if 0 < i < 3 + k * 2 else 0), 6 - k + i
                a.p(x, y, (c0, c1, c2)[k % 3])
                a.p(x - 1, y, (c1, c2, c2)[k % 3])
        a.stamp(MOTIF[b], 0, 4)
    elif kind in ("strike", "nova"):
        a.stamp(MOTIF[b], 4, 0)
        for q in ((7, 8), (7, 9), (6, 10), (8, 10), (4, 11), (10, 11), (2, 12), (12, 12), (3, 14), (7, 13), (11, 14), (7, 11), (7, 12), (5, 12), (9, 12)):
            a.p(q[0], q[1], c0 if q[1] < 12 else c1)
    elif kind == "summon":
        for q in ((3, 13), (4, 14), (5, 14), (6, 14), (7, 14), (8, 14), (9, 14), (10, 14), (11, 13), (2, 12), (12, 12), (4, 12), (10, 12)):
            a.p(q[0], q[1], c1)
        a.stamp(MOTIF[b], 4, 3)
        for x in (5, 8):
            a.p(x, 6, "0"), a.p(x, 7, "0")
        for q in ((1, 4), (13, 5), (12, 2), (2, 1)):
            a.p(q[0], q[1], c0)
    elif kind in ("armor", "wall"):
        a.grid(["................", "..llllllllll....", "..lmmmmmmmmd....", "..lmmmmmmmmd....", "..lmmmmmmmmd....", "..lmmmmmmmmd....", "..lmmmmmmmmd....", "..lmmmmmmmmd....", "...lmmmmmmd.....",
                "....lmmmmd......", ".....lmmd.......", "......ld........"], {"l": A2[0], "m": A2[1], "d": A2[2]})
        a.stamp(MOTIF[b], 4, 2)
    elif kind in ("mark", "blink"):
        for i in range(8):
            a.p(2 + i, 13 - i, c1), a.p(3 + i, 13 - i, c2)
        a.stamp(MOTIF[b], 7, 0)
        for q in ((1, 9), (4, 14), (8, 12), (11, 9)):
            a.p(q[0], q[1], c0)
    return a.image()


def essence(b):
    a = Art()
    M, A2, H = pal(b)
    a.grid(["......xXN.......", "......mmN.......", ".....2222.......", "......23........", ".....2..3.......", "....2....3......", "...2......3.....", "..2........3....", "..2........3....", "..2........3....",
            "..2........3....", "...2......3.....", "....333333......"], {})
    for y in range(5, 12):
        for x in range(3, 11):
            if (x - 6.5) ** 2 + (y - 8) ** 2 < 15:
                a.p(x, y, M[2] if y < 7 else M[1])
    a.stamp(MOTIF[b][:6], 3, 5)
    a.p(4, 7, "1"), a.p(4, 8, "1")
    return a.image()


SPEC = {
    "blink_stone": ["................", ".......C........", "......Ccb.......", ".....CcBb.......", "....CccBbb......", "...CccBBbbn.....", "...cccBBbbn.....", "....cBBbbn......", ".....BBbn.......", "......bn........", "................", "..C..C..C..C....", ".c..c..c..c....."],
    "home_amulet": ["..O..........q..", "...O........q...", "....O......q....", ".....O....q.....", "......rRr.......", ".....rRRrs......", "....rRrrrss.....", "...rrrrrrrss....", "....xXWwXx......", "....xXeEXx......", "....xXeEXx......", ".....qqqq......."],
    "shadow_cloak": ["................", "....pvvvvp......", "...pvzzzzvp.....", "...vzzzzzzv.....", "..pvzVzzVzvp....", "..vvzzzzzzvv....", "..vzvzzzzvzv....", ".pvzvvvvvvzvp...", ".vzzvzzzzvzzv...", ".vzzvzzzzvzzv...", ".vzvzzzzzzvzv...", ".vv.vzvzvz.vv...", "................"],
    "guard_talisman": ["......OO........", ".....O..O.......", "......OO........", "...2222222......", "..2AAAAAAAa.....", "..2AAyYyAAa.....", "..2AyYOYyAa.....", "..2AAyYyAAa.....", "...2AAyAAa......", "....2AAAa.......", ".....2Aa........", "......a........."],
    "wind_feather": ["................", "...........1C...", ".........1Ccc...", "........1CcTT...", "......1CcTcT....", ".....1CTcTT.....", "....1CcTcTt.....", "...1CTcTTt......", "...CcTcTt.......", "...cTTTt........", "..x.tt..........", ".x..............", "x..............."],
    "element_crystal": ["................", ".......1........", "......RrB.......", ".....RRrBb......", "....RRrsBbb.....", "...RRrssBbbn....", "...OOyygGGgh....", "....OyyqgGgh....", ".....OyqgGh.....", "......OqGh......", ".......qh.......", "................"],
    "spirit_lamp": ["................", "........V.......", ".......V1V......", "......V11PV.....", ".......V1V......", "......qOOq......", ".O...OOyyOO.....", "O.O.OYyyyOOqq...", "O..OYyyyyOOOOqq.", ".O.OyyyyOOOqq...", "..OOOOOOOqq.....", "....qOOq........", "...qqqqqq......."],
    "magic_compass": ["......OO........", ".....qOOq.......", "...OOOOOOOq.....", "..OYxxrxxxOq....", ".OYxxxrrxxxOq...", ".OxxxxrRxxxOq...", ".OxxxxbBxxxxq...", ".OxxxbbBxxxOq...", ".OYxxxbbxxxOq...", "..OYxxxbxxOq....", "...OOxxxxOq.....", ".....qqqq......."],
    "seeker_crystal": ["...Y............", "..Y.......y.....", ".......K........", "......KkP..Y....", ".....KkPp.......", "....KkkPpv......", "....KkPPpv......", "....KkPPpv......", ".....kPpv...y...", "..y..kPpv.......", "......pv........", "....qOOOOq......", "...qqqqqqqq....."],
    "guardian_seal": ["................", "...gGGGGGGg.....", "..GgwWWWWwgG....", "..GwWzWWzWwG....", "..GWWzWWzWWG....", "..GWWWWWWWWG....", "..GwWeeeeWwG....", "..GgwWWWWwgG....", "...gGGGGGGg.....", ".....rr.rr......", "....rrs.srr.....", "....rs...sr....."],
    "absorb_stone": ["................", "....zzzzzz......", "...zaAAaazz.....", "..zaAaaaaazz....", "..zAarRRraaz....", "..zaaRrssRaz....", "..zaarssrRaz....", "..zaaRRrraaz....", "..zzaaaaaazz....", "...zzaaaazz.....", "....zzzzzz......", "................"],
    "sun_shard": ["......Y.........", "..Y...y...Y.....", "...y.yYy.y......", ".....yYYy.......", "....yYY1Yy......", ".Yy.yY11Yy.yY...", "....yYY1YO......", ".....yYYO.......", "...y.OyO.y......", "..Y...O...Y.....", "......Y........."],
}


def main():
    from game.v1040.gear24 import GEAR, PIECES, SPECIAL
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "assets", "sprites")
    os.makedirs(out, exist_ok=True)
    n = 0

    def save(name, im):
        nonlocal n
        im.save(os.path.join(out, "icon_%s.png" % name))
        n += 1
    for b, g in GEAR.items():
        for w in g["weapons"]:
            o = OPT.get(w["id"], {})
            save(w["id"], weapon(o.get("as", w["type"]), b, o))
        for pk, _nm, _sl, _d in PIECES:
            save("%s_%s" % (g["armor"]["id"], pk), armor(pk, b))
        save(g["acc"][0], accessory(g["acc"][2], b, g["acc"][0]))
        for t in (1, 2, 3):
            save("rune_%s_%d" % (g["rune"][0], t), rune(b, t))
        save("spell24_" + g["spell"][0], spell(b, g["spell"][3]))
        save(g["essence"][0], essence(b))
    for k, rows in SPEC.items():
        a = Art()
        a.grid(rows, {})
        save(k, a.image())
    assert set(SPEC) == set(SPECIAL)
    print(n, "simge ->", out)


if __name__ == "__main__":
    main()
