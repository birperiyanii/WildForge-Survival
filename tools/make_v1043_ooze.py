"""1.0.0.4.3 balçık yaratıkları: Löpür, Tekgöz, Obur ve bölünen Pelte (big, mid, small); her biyomun kendi rengi ve kendi izi.
python tools/make_v1043_ooze.py  -> assets/sprites/ooze_<tür>@<biyom>_<kare>.png (kare 0 yerde, 1 zıplarken)"""
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "tools"), ROOT]
import make_v040 as M  # noqa: E402
from pixelart import hexc  # noqa: E402

C = M.Canvas
K, WHT = hexc("15121a"), hexc("fbfaf0")
COL = {k: hexc(v) for k, v in dict(
    g="2f6b2c", G="4f9a3a", L="8fcf5a", y="ffd84a", o="e8842a", r="b8302a", R="ee7458", p="f8b4d0", P="d4608c", w="fbfaf0", W="d0d6e0", s="98a0ac",
    S="5c6270", k="22222c", b="5e3c22", B="a87a48", c="9ce8f6", C="3f8fd8", v="8450c4", V="ccaaf6", t="2a9c90", T="8cf2da", u="c89020", a="b8f43c",
    e="ff9430", f="ffe88a", d="4a3220", i="e0c484", h="ece4c8", q="a85426", Q="d88448").items()}
# biyom -> (gövde rengi, göz rengi, başındaki iz: satırlar yukarıdan aşağı)
LOOK = {
    "green_forest": ("7cae3c", "c8641e", "..LL.|.LGG.|.GGg.|..b..|..b.."),
    "meadow": ("a6c84a", "8450c4", "..w..|.wyw.|..w..|..G..|.LG.."),
    "dense_forest": ("3f7a44", "e0b030", "..g..|.gLg.|..g..|.gGg.|gGLGg|..b.."),
    "autumn_forest": ("c8803a", "4f8a3a", "..o..|r.o.r|.ror.|oorro|..r..|..b.."),
    "desert": ("dcb868", "2a7a8c", "..G..|G.L.G|GGL.G|..LGG|..G.."),
    "snowy_forest": ("a8c4dc", "3f6ab0", "...ww...|.wwwwww.|wwwwwwww|wWwwWwwW|.W..W..W"),
    "snowy_mountains": ("7c96c4", "e8a030", "c.....c|cw...wc|.cw.wc.|.CccCc."),
    "swamp": ("788a2c", "c8641e", "..b....|..b..b.|..b..b.|..G.GG.|.GG.G..|..G.G.."),
    "rocky_mountains": ("8c9098", "d08a20", "...W...|..sWs..|.sWSSs.|sWSsSSs"),
    "tropical_forest": ("34a870", "e84c8c", "LG...GL|.GGLGG.|L.GgG.L|..gbg..|...b..."),
    "savanna": ("c8a040", "8a3a1c", "i...i.i|.i.i.i.|.iyi.i.|..iyii.|..BiB.."),
    "tundra": ("98a890", "4a6a9c", "B...B|BB.BB|.B.B.|.BBB."),
    "volcanic": ("a8362a", "ffd84a", "..e..|.ef..|.efe.|eeffe|.oeo."),
    "mushroom_forest": ("a878b8", "3a8a5c", "..rrr..|.rwrrw.|rrrwrrr|..hhh..|..hhh.."),
    "ancient_forest": ("4c6e3c", "e8c040", ".GG...|G..G..|G.GL..|G....G|.G..G.|..GG.."),
    "luminous_forest": ("3c8ca8", "f06ab0", ".ccc...|cTcTc..|.ccc.c.|..w.ccc|..w..w."),
    "ashlands": ("6c6468", "ff7830", "..s....|.s..s..|..s.s..|.kek...|kkeekk."),
    "blossom_valley": ("ec9cc0", "5a9a4a", "..p..|pp.pp|.pyp.|pp.pp|..p..|..b.."),
    "red_canyon": ("c05c38", "3a8a94", ".RRRR.|rrrrrr|.oooo.|..rr..|.RRRR."),
    "coral_shores": ("f0a488", "2a80b8", "R..R.R|RR.RR.|.RRR.R|..RRR.|..RR.."),
    "deep_mire": ("4a5a30", "d8d040", "...p...|..pwp..|.GGpGG.|LGGGG.G|.GGGLG."),
    "forgotten_ruins": ("b0a888", "3a9a8a", "WWWWW|.WsW.|.WsW.|.WsW.|sssss"),
    "waterfall_valley": ("48a8d0", "e89030", "c..c..c|.c.w.c.|.cCwCc.|..CcC.."),
    "starfall_fields": ("5c64b8", "ffd84a", "...f...|...f...|fffyfff|.fyyyf.|..fyf..|.f...f."),
    "cave_1": ("96704a", "5aa040", "..dd...|.dBdd..|dddBdd.|ddBdddd"),
    "cave_2": ("6476a8", "d8a020", ".WWWW..|sW.BWs.|s..B.Ws|...B..s|...B..."),
    "cave_3": ("6a5c8c", "b8f43c", "..V..|.VwV.|v.V.v|.v.V.|...v."),
    "cave_4": ("7c8478", "40d8c0", "SSSSS|SsTsS|STTTS|SsTsS|SSSSS"),
    "cave_5": ("3c4460", "8cf2da", "....TT|....TT|..kk..|.k....|.k...."),
    "crystal_caverns": ("a07cd8", "ffd84a", "...V...|V.VvV..|Vv.vv.V|.vvVvVv|..vvvv."),
    "frozen_caverns": ("90d0ec", "2c5cb0", "..c....|..cw.c.|c.cC.cw|cCcCCcC|.CcCCC."),
    "mushroom_caverns": ("4c9c98", "f0a030", "..ttt..|.tTtTt.|...h.tt|tt.htTt|.h.h.h."),
    "root_cave": ("7c5c38", "9cd050", "b..b..b|.b.bb.b|.bBb.b.|..bBBb.|..dBd.."),
    "seep_pools": ("5088a8", "f0c040", "...c...|..cCc.c|..CCCcC|c..C..C|C......"),
    "bug_nests": ("b09048", "8a2c5c", "y.....y|.k...k.|..k.k..|.hh.hh.|hhhhhhh"),
    "clay_tunnels": ("c07850", "3a7aa0", "QQQQQ|.qQq.|qQQqq|qqQQq|.qqq."),
    "underground_garden": ("6cb858", "d83c50", "L...L|.LGL.|..G..|.GGG.|rr.rr|rr.rr"),
    "coal_seams": ("4c4c58", "ff9430", "..kk...|.kSkk..|kkkkSk.|kSkkkkk"),
    "stalactite_forest": ("8c8478", "50b0c8", "...s...|.s.W.s.|.sWs.W.|sWsWSsW"),
    "echo_canyon": ("6c88a0", "f07a40", ".CCCC.|C....C|C.cc.C|C.cc.C|C....C|.CCCC."),
    "salt_cave": ("dcd4d8", "c05878", "..WW...|..wWsW.|WWsWwWs|wWsWWsW"),
    "rust_gallery": ("a86440", "4aa0a0", ".q.q.q.|qQQQQQq|.Qq.qQ.|qQ...Qq|.QqqqQ.|q.q.q.q"),
    "fossil_gallery": ("ccb890", "6a4a90", ".hhhh.|hBBBBh|hBhhBh|hBhBBh|hBBhh.|.hhhhh"),
    "underground_river": ("3474b0", "f8c850", "...C...|..Cc...|.CcC...|CcCcC..|cCcCcC."),
    "spider_webs": ("8c8898", "c83030", "w..w..w|.w.w.w.|..www..|wwwWwww|..www..|.w.w.w."),
    "mist_corridor": ("a8b8bc", "6a5cb0", "..WW...|.WwwWW.|WwwwwwW|.WWWWW."),
    "silent_lake": ("3c6c84", "8cf2da", "...T...|.T.w.T.|.TTwTT.|TtTTTtT|..ttt.."),
    "magma_chambers": ("8c2c1c", "ffe88a", "..ee...|.keek..|kekkek.|kkekkek|.kkekk."),
    "shadow_pits": ("44305c", "f05cc0", "v..k..v|.k.v.k.|.kvkvk.|..kkk.."),
    "bone_yard": ("b8b09c", "c03028", "hh.....|hhh....|.hhh...|...hhh.|....hhh|.....hh"),
    "acid_lakes": ("90d030", "7a2ca0", "..aa..|.a.wa.|.aaaa.|a.aa.a|.....a"),
    "petrified_forest": ("948c80", "60b050", "S.s.S..|.Ss.S.s|..SsS.s|...Sss.|...Ss.."),
    "star_well": ("3a3c84", "ffe88a", "f...f..|..y...f|.yfy...|..y..f.|f....y."),
    "obsidian_keep": ("3a2c50", "e04838", "...V...|.k.kv..|.kvkk.V|kkVkvkk|kvkkkvk"),
    "molten_core": ("e06820", "7a1c14", "e..f..e|ee.f.ee|efefefe|ooooooo"),
    "diamond_cliffs": ("78c8e0", "2a4ca0", ".cwwc.|cwccwc|cccccc|.CccC.|..CC.."),
    "ancient_vent": ("5c4844", "ffa030", "..sWs..|.s.s...|..oeo..|.kkekk.|kkkkkkk"),
}


PELTE = {"coal_seams": "80808e", "shadow_pits": "5c4480", "obsidian_keep": "54407a", "cave_5": "4c5a88"}      # saydam gövde koyu zeminde kaybolmasın


def body(hx):
    b = hexc(hx)[:3]
    mix = lambda a, t: tuple(int(x + (y - x) * t) for x, y in zip(b, a)) + (255,)
    dk, lt = (18, 14, 34), (255, 255, 236)
    return [mix(dk, .74), mix(dk, .52), mix(dk, .26), b + (255,), mix(lt, .32), mix(lt, .66)]


def _stamp(c, x, y, rows):
    """İzi alt ortasından (x, y) noktasına basar; kontur sonradan çizildiği için kendi rengi kalır."""
    rows = rows.split("|")
    for j, r in enumerate(rows):
        for i, ch in enumerate(r):
            X, Y = x - len(r) // 2 + i, y - len(rows) + 1 + j
            if ch != "." and 0 <= X < c.w and 0 <= Y < c.h:
                c.put(X, Y, COL[ch])


def _specks(c, rows, pts):
    """İzin iki rengi gövdenin içinde de yüzer."""
    ch = [q for q in dict.fromkeys(rows.replace("|", "").replace(".", ""))]
    for i, (x, y) in enumerate(pts):
        c.put(x, y, COL[ch[i % len(ch)]])


def _gleam(c, x, y, r):
    c.put(x, y, r[5]); c.put(x + 1, y, r[5]); c.put(x, y + 1, r[5])


def lopur(r, eye, rows, f):
    c = C(20, 27, 311 + f)
    u = 2 if f else 0
    o = 6 - u
    c.shadow(9, 26, 7 - f, 1, 80)
    c.blob(9, 14 + o, 7.2 - f, 5.2 + f * .6, r, light=.62, noise=.02, flat_bottom=19 + o)
    c.blob(8, 9 + o, 4.2, 3.4, r, light=.7, noise=.02)
    c.blob(5, 6 + o, 2.2, 1.8, r, light=.7, noise=0)
    _gleam(c, 4, 12 + o, r)
    for x, t in ((10, 4), (14, 5)):
        c.vline(x, t + o + 1, 10 + o, r[2]); c.vline(x + 1, t + o + 2, 10 + o, r[3])
    c.hline(10, 14, 14 + o, r[0]); c.put(9, 13 + o, r[0]); c.put(15, 15 + o, r[0])
    _specks(c, rows, ((6, 15 + o), (8, 17 + o), (12, 17 + o), (4, 16 + o)))
    if f:
        c.put(5, 24, r[3]); c.put(11, 25, r[2])
    c.outline(.5)
    _stamp(c, 5, 5 + o, rows)
    for x, t in ((11, 4), (15, 5)):
        c.rect(x - 1, t + o - 1, x + 1, t + o + 1, WHT); c.rect(x, t + o, x + 1, t + o + 1, K); c.put(x, t + o + 1, hexc(eye))
        c.hline(x - 1, x + 1, t + o - 2, r[1])
    return c


def tekgoz(r, eye, rows, f):
    c = C(22, 25, 321 + f)
    u = 3 if f else 0
    o = 6 - u
    c.shadow(10.5, 24, 9 - f * 2, 1, 80)
    c.blob(10.5, 12.5 + o, 9.2 - f * 1.4, 5 + f * .8, r, light=.62, noise=.02, flat_bottom=17 + o)
    for x in (3.4 + f, 17.6 - f):
        c.blob(x, 15 + o, 2.4, 1.8, r, light=.6, noise=0)
    _specks(c, rows, ((5, 13 + o), (16, 11 + o), (7, 15 + o), (17, 14 + o)))
    c.blob(11, 12 + o, 3.3, 3, [WHT] * 3, light=1, noise=0)
    c.rect(11, 11 + o, 13, 13 + o, hexc(eye)); c.rect(12, 11 + o, 12, 13 + o, K); c.put(10, 10 + o, WHT)
    c.hline(8, 13, 8 + o, r[1]); c.put(7, 9 + o, r[1]); c.put(14, 9 + o, r[1])
    _gleam(c, 4, 10 + o, r)
    c.hline(10, 13, 16 + o, r[0])
    if f:
        for x in (6, 11, 15):
            c.vline(x, 21, 22, r[2])
    c.outline(.5)
    _stamp(c, 10, 8 + o, rows)
    return c


def obur(r, eye, rows, f):
    c = C(21, 27, 331 + f)
    u = 3 if f else 0
    o = 9 - u
    c.shadow(10, 26, 8 - f, 1, 80)
    c.blob(10, 10.5 + o, 8.4 - f * .6, 6 + f * .4, r, light=.62, noise=.02, flat_bottom=16 + o)
    for x, y, q in ((3.6, 5.6, 1.7), (15, 5, 1.6)):
        c.blob(x, y + o, q, q, r, light=.75, noise=0); c.put(int(x), int(y + o) - 1, r[5])
    _specks(c, rows, ((4, 9 + o), (6, 7 + o), (12, 6 + o), (4, 13 + o)))
    for x in (9, 14):
        c.rect(x, 7 + o, x + 1, 8 + o, hexc(eye)); c.put(x + 1, 8 + o, K); c.put(x + 1, 7 + o, K); c.put(x, 7 + o, WHT)
    m = 13 if f else 12
    c.rect(6, 11 + o, 17, m + 1 + o, hexc("1c1018")); c.hline(7, 16, m + 2 + o, r[1])
    c.hline(9, 14, m + 1 + o, hexc("b8404c"))
    for x in (7, 15):
        c.vline(x, 11 + o, 12 + o, WHT); c.put(x + 1, 11 + o, WHT)
    if f:
        c.put(5, 24, r[3]); c.put(14, 25, r[2])
    c.outline(.5)
    _stamp(c, 9, 5 + o, rows)
    return c


# ---------------------------------------------------------------------- bölünen tür: sade, yarı saydam jöle
SIZE = {"big": (34, 25), "mid": (22, 17), "small": (13, 11)}


def _pelte(u, v):
    """Alçak yuvarlak kubbe; altı erimiş gibi yere yayılır."""
    if v < .20:
        return abs(u) < .99 - max(0.0, v - .10) * 1.4 - (.05 if v < .05 else 0)
    return abs(u) < .80 and v < .97 * (1 - (abs(u) / .80) ** 2.2) ** .5 + .02


def pelte(r, eye, rows, size, f):
    """Pelte: arkası görünen jöle; biyomun izi içinde yüzer. Boylar aynı görünüş, yalnız ölçü değişir."""
    from PIL import Image
    W, H = SIZE[size]
    w, h = (W, H) if not f else (int(round(W * .88)), int(round(H * 1.14)))
    im = Image.new("RGBA", (W + 2, int(H * 1.14) + 5))
    base, ox = im.height - 2, (im.width - w) // 2
    ins = {(x, y) for x in range(w) for y in range(h) if _pelte((x + .5) / w * 2 - 1, (y + .5) / h)}
    sh = [x for x, y in ins if y <= h * .3]
    for x in range(min(sh) + 1, max(sh)):                                    # gölge
        im.putpixel((ox + x, im.height - 1), (0, 0, 0, 80))
    P = lambda x, y, c, a: im.putpixel((ox + x, base - y), tuple(c[:3]) + (a,))
    core = set()
    for x, y in ins:
        t = y / h
        if any(q not in ins for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1))):
            P(x, y, r[1] if t < .55 else r[2], 235)
        elif any(q not in ins for q in ((x + 2, y), (x - 2, y), (x, y + 2), (x, y - 2))):
            P(x, y, r[3] if t > .3 else r[2], 205)
        else:
            core.add((x, y))
            P(x, y, r[4] if t < .32 else r[3], 172 if t < .32 else 140 + int(30 * t))    # ışık içinden geçer: altı aydınlık
    k = {"big": 3, "mid": 2, "small": 1}[size]
    rs = rows.split("|")
    if k > 1:                                                               # biyomun izi: gözlerin üstünde, jölenin içinde
        n, top = max(len(q) for q in rs), int(h * (.94 if k > 2 else .97)) - 2
        for j, q in enumerate(rs):
            for i, ch in enumerate(q):
                X, Y = int(w / 2) - n // 2 + i + (1 if k > 2 else 0), top - j
                if ch != "." and (X, Y) in core:
                    P(X, Y, COL[ch], 222)
    ch = list(dict.fromkeys(rows.replace("|", "").replace(".", "")))
    for i, (u, v) in enumerate({3: ((.22, .22), (.72, .16), (.50, .28), (.80, .36)), 2: ((.24, .22), (.74, .24)), 1: ((.50, .74), (.42, .22), (.62, .55))}[k]):
        q = (int(w * u), int(h * v))
        if q in core:
            P(q[0], q[1], COL[ch[i % len(ch)]], 230)
    for i in range(k + 1):                                                  # sol üstte tek parıltı
        for j in range(max(1, k - 1)):
            q = (int(w * .24) + i, int(h * .70) + j - (i > k - 1))
            if q in ins:
                P(q[0], q[1], (255, 255, 255), 225)
    dk, ey = tuple(int(c * .55) for c in r[0][:3]), int(h * .34)
    for s in (-1, 1):                                                       # düğme gözler
        x = int(round(w * .5 + s * w * .17)) - (k + 1) // 2
        for i in range(k):
            for j in range(max(2, k + 1)):
                P(x + i, ey + j, dk, 255)
        if k > 1:
            P(x, ey + k, hexc(eye) if k > 2 else (255, 255, 255), 255)
        if k > 2:
            P(x, ey + k - 1, (255, 255, 255), 255)
    return im


KINDS = {"lopur": lopur, "tekgoz": tekgoz, "obur": obur}


def make(out):
    os.makedirs(out, exist_ok=True)
    for b, (hx, eye, rows) in LOOK.items():
        r = body(hx)
        for k, fn in KINDS.items():
            for f in (0, 1):
                im = fn(r, eye, rows, f).img
                im.save(os.path.join(out, "ooze_%s@%s_%d.png" % (k, b, f)))
                if b == "swamp":                                            # Günlük ve Yaratıcı listesindeki görünüş
                    im.save(os.path.join(out, "ooze_%s_%d.png" % (k, f)))
        for k in SIZE:
            for f in (0, 1):
                im = pelte(body(PELTE.get(b, hx)), eye, rows, k, f)
                im.save(os.path.join(out, "ooze_%s@%s_%d.png" % (k, b, f)))
                if b == "swamp":
                    im.save(os.path.join(out, "ooze_%s_%d.png" % (k, f)))


if __name__ == "__main__":
    make(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "assets", "sprites"))
