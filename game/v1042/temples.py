"""1.0.0.4.2 antik tapınaklar ve devasa doğal yapılar (kullanıcı: "Dünyada gizli tapınaklar bulunur. İçlerinde mekanik
bulmacalar, özel muhafızlar, kilitli odalar ve benzersiz ödüller yer alır." · "Dünyada içi keşfedilebilir dev ağaçlar,
doğal mağara labirentleri, dev mantarlar ve ağaç köklerinden oluşan yapılar bulunabilir.").

Tapınak: giriş salonu → tuzaklı koridor (yan oda, sahte duvarın ardında gizli oda) → bulmaca odası → muhafız salonu →
kilitli hazine odası. Çatı yalnız girilen odanın üstünden kalkar. Yerleşim tohumdan; sağ-sol aynalanır. Saf Python."""

import math
import random

from ..world import hash2
from . import sites as S
from .layouts import Sketch, span

T_CELL, T_CHANCE = 230, 0.8
G_CELL, G_CHANCE = 170, 0.8
# tema: ad, bulmaca, ödül, muhafız adı, biyomlar
THEMES = {
    "kok": ("Kök Tapınağı", "order", "root_seed", "Kök Muhafızı", ("green_forest", "dense_forest", "ancient_forest")),
    "gunes": ("Güneş Tapınağı", "mirror", "sun_mirror", "Güneş Muhafızı", ("desert", "savanna", "meadow")),
    "buz": ("Buz Tapınağı", "push", "frost_spike", "Buz Muhafızı", ("snowy_forest", "snowy_mountains", "tundra")),
    "kor": ("Kor Tapınağı", "fire", "ember_heart", "Kor Muhafızı", ("volcanic", "ashlands", "red_canyon")),
    "gelgit": ("Gelgit Tapınağı", "lever", "tide_bell", "Gelgit Muhafızı", ("coral_shores", "waterfall_valley", "swamp")),
    "spor": ("Spor Tapınağı", "path", "spore_pouch", "Spor Muhafızı", ("mushroom_forest", "deep_mire", "tropical_forest")),
    "yildiz": ("Yıldız Tapınağı", "stars", "star_atlas", "Yıldız Muhafızı",
               ("starfall_fields", "luminous_forest", "blossom_valley")),
    "dag": ("Dağ Tapınağı", "bells", "mountain_hammer", "Dağ Muhafızı",
            ("rocky_mountains", "forgotten_ruins", "autumn_forest")),
}
THEME_OF = {b: k for k, v in THEMES.items() for b in v[4]}
GIANTS = {
    "agac": ("Dev Kovuk Ağaç", "hollow_whistle", ("green_forest", "autumn_forest", "ancient_forest", "blossom_valley")),
    "kok": ("Kök Labirenti", "root_rope", ("dense_forest", "swamp", "deep_mire", "tropical_forest")),
    "mantar": ("Dev Mantar", "cap_parasol", ("mushroom_forest", "luminous_forest", "meadow")),
    "magara": ("Taş Labirent", "echo_stone", ("rocky_mountains", "red_canyon", "waterfall_valley", "forgotten_ruins")),
    "kemik": ("Dev Kemik Kafes", "bone_flute", ("desert", "savanna", "ashlands", "volcanic")),
    "buz": ("Buz Sarayı", "ice_lantern", ("snowy_forest", "snowy_mountains", "tundra")),
    "kristal": ("Kristal Kubbe", "prism_eye", ("starfall_fields", "coral_shores")),
}
GIANT_OF = {b: k for k, v in GIANTS.items() for b in v[2]}
GLYPHS = ("Güneş", "Ay", "Yıldız", "Dalga", "Alev", "Yaprak")


# ====================================================================== ortak: odalardan duvar ve çatı
def _enclose(s, rooms, wall, roof, floor=4, gaps=(), front=None):
    """rooms: {karo: oda no}. Odaların çevresine duvar örer, üstüne çatı koyar."""
    cells = set(rooms)
    ring = {}
    for x, y in cells:
        s.floor(x, y, floor)
        for i in (-1, 0, 1):
            for j in (-1, 0, 1):
                c = (x + i, y + j)
                if c not in cells:
                    ring.setdefault(c, set()).add(rooms[(x, y)])
    for c, rs in ring.items():
        if c in gaps or front is not None and c[1] <= front:
            continue
        if s.free(*c):
            s.put(c[0], c[1], wall, t=1)
    s.roof = {c: roof for c in list(cells) + list(ring) if front is None or c[1] > front}
    s.rooms = dict((c, (r,)) for c, r in rooms.items())
    s.rooms.update((c, tuple(sorted(rs))) for c, rs in ring.items())


def _box(rooms, x0, y0, x1, y1, no):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            rooms[(x, y)] = no


# ====================================================================== tapınak
def temple_sketch(rng, theme):
    s = Sketch(rng)
    puz, prize = THEMES[theme][1], THEMES[theme][2]
    m = rng.choice((1, -1))                                      # aynalama

    def P(x, y, piece, **d):
        n = span(piece)
        s.put(x * m - (1 if m < 0 and n % 2 == 0 else 0), y, piece, **d)
    R = {}

    def box(x0, y0, x1, y1, no):
        _box(R, *((x0, y0, x1, y1) if m > 0 else (-x1, y0, -x0, y1)) + (no,))
    box(-4, -12, 4, -10, 0)                                      # giriş salonu
    R[(0, -13)] = 0
    R[(0, -9)] = 1
    box(-1, -8, 1, -4, 1)                                        # tuzaklı koridor
    box(-7, -8, -3, -5, 2)                                       # yan oda
    R[(-2 * m, -6)] = 2
    box(4, -8, 8, -5, 3)                                         # gizli oda (sahte duvarın ardında)
    R[(3 * m, -7)] = 3
    R[(2 * m, -7)] = 3
    R[(0, -3)] = 4
    box(-7, -2, 7, 4, 4)                                         # bulmaca odası
    R[(-4 * m, 5)] = 5
    box(-9, 6, 0, 11, 5)                                         # muhafız salonu
    R[(1 * m, 9)] = 6
    box(2, 6, 8, 11, 6)                                          # hazine odası
    # ---- kapılar ve sahte duvar (duvardan önce yerlerini alır)
    P(2, -7, "wall_fake", fake=1)
    P(-4, 5, "tdoor", t=1, d="puzzle")
    P(1, 9, "tdoor_lock", t=1, d="lock")
    # ---- giriş
    P(-3, -10, "brazier_on")
    P(3, -10, "brazier_on")
    P(-3, -11, "pots")
    P(3, -11, "pillar_low", t=1)
    # ---- koridor tuzakları: her sırada bir güvenli karo
    for y in (-7, -5):
        safe = rng.choice((-1, 0, 1))
        for x in (-1, 0, 1):
            if x != safe:
                P(x, y, "vent" if y == -7 else "spikes", trap="gas" if y == -7 else "spike")
    # ---- yan oda, gizli oda
    P(-5, -7, "tchest", tr=rng.choice(("gas", "spike", "alarm")))
    P(-7, -5, "crate")
    P(-3, -5, "crate")
    P(-7, -7, "shelf", t=1)
    P(6, -6, "coffin", secret=1)
    P(8, -7, "pots")
    P(4, -7, "glow")
    P(8, -5, "crystal")
    # ---- bulmaca
    data = PUZZLES[puz](rng, P, m)
    P(-7, 4, "brazier_on")
    P(7, 4, "brazier_on")
    P(-7, -2, "pillar", t=1)
    P(7, -2, "pillar", t=1)
    # ---- muhafız salonu
    for x in (-8, -1):
        for y in (7, 10):
            P(x, y, "pillar", t=1)
    P(-4, 11, "throne", t=1)
    P(-9, 11, "brazier_on")
    P(0, 11, "brazier_on")
    # ---- hazine odası
    P(5, 10, "goldchest", prize=prize)
    P(3, 11, "brazier_on")
    P(8, 11, "brazier_on")
    P(3, 7, "pots")
    P(8, 7, "pots")
    P(6, 7, "crate")
    # ---- dış yüz
    s.obj[(0, -14)] = ("arch", {})
    s.block[(-1, -14)] = (0, -14, False)
    s.block[(1, -14)] = (0, -14, False)
    s.block[(0, -13)] = (0, -14, True)
    _enclose(s, R, "wall", "roof", 4, front=-14)
    for x in (-4, 4):
        s.put(x, -16, "statue")
    for y in range(-18, -13):
        for x in (-1, 0, 1):
            if rng.random() > 0.15:
                s.rnd_floor(x, y)
    s.scatter("rubble", 4, 10, 14, 13)
    data.update(theme=theme, m=m, puz=puz, guard=(-4 * m, 9), hall=5, vault=6)
    return s, data


# ---------------------------------------------------------------------- bulmacalar: (rng, P, ayna) -> veri
def pz_order(r, P, m):
    """Yazıttaki sırayla basamaklara bas."""
    g = r.sample(range(6), 5)
    spots = [(-5, 0), (-2, 2), (0, -1), (3, 2), (5, 0)]
    for (x, y), k in zip(spots, g):
        P(x, y, "plate", g=k)
    seq = g[:]
    r.shuffle(seq)
    P(0, 4, "glyphstone", t=1)
    return {"seq": seq}


def pz_mirror(r, P, m):
    """Işığı aynalarla alıcıya ulaştır: her ayna ışını baktığı yöne yollar."""
    y0, y1 = r.choice((-1, 0)), r.choice((2, 3))
    x1, x2 = r.choice((-3, -2)), r.choice((2, 3))
    P(-6, y0, "lens", t=1, src="r" if m > 0 else "l")
    for x, y in ((x1, y0), (x1, y1), (x2, y1)):
        P(x, y, "mirror_d", f=r.choice("rdlu"))
    P(x2, -2, "receiver", t=1)
    P(0, 4, "glyphstone", t=1)
    return {}


def pz_push(r, P, m):
    """Üç taşı üç basamağa it."""
    pl = r.sample([(-5, -1), (-4, 2), (0, 2), (4, 2), (5, -1)], 3)
    for x, y in pl:
        P(x, y, "plate", g=-1)
    n = 0
    for x, y in ((-2, 0), (0, 0), (2, 0)):
        P(x, y, "pushstone", n=n)
        n += 1
    P(0, 4, "glyphstone", t=1)
    P(6, 3, "lever", reset=1)
    return {}


def pz_fire(r, P, m):
    """Beş mangalı, ilki sönmeden yak."""
    for i, (x, y) in enumerate(((-5, -1), (-5, 2), (0, 2), (5, 2), (5, -1))):
        P(x, y, "brazier", n=i)
    P(0, 4, "glyphstone", t=1)
    return {}


def pz_lever(r, P, m):
    """Su kapakları: her kol kendini ve komşusunu çevirir, hepsi açık olmalı."""
    st = [1] * 5
    while all(st) or sum(st) == 0:
        for _ in range(4):
            k = r.randrange(5)
            for q in (k - 1, k, k + 1):
                if 0 <= q < 5:
                    st[q] ^= 1
    for i, x in enumerate((-4, -2, 0, 2, 4)):
        P(x, 2, "lever", n=i, on=st[i])
    P(0, 4, "glyphstone", t=1)
    return {}


def pz_path(r, P, m):
    """Görünmez güvenli yol: yazıt bir an gösterir. Yol güneyden kuzeye."""
    x, path = r.choice((-2, -1, 0, 1, 2)), []
    for y in range(-1, 3):
        path.append((x, y))
        nx = max(-3, min(3, x + r.choice((-1, 0, 1))))
        path += [(q, y) for q in (range(x, nx, 1 if nx > x else -1) if nx != x else ())][1:]
        if nx != x:
            path.append((nx, y))
        x = nx
    ps = set(path)
    for y in range(-1, 3):
        for q in range(-7, 8):
            P(q, y, "plate", g=-2, ok=1 if (q, y) in ps else 0)
    P(0, 4, "glyphstone", t=1)
    P(-3, -2, "glyphstone", t=1)
    return {}


def pz_stars(r, P, m):
    """Yazıttaki takımyıldızı yerdeki dokuz taşta yak."""
    pat = [1 if q < 4 + r.randint(0, 1) else 0 for q in range(9)]
    r.shuffle(pat)
    for i in range(9):
        P((i % 3 - 1) * 2, 3 - (i // 3) * 2, "plate", g=-3, n=i if m > 0 else (i // 3) * 3 + 2 - i % 3)
    P(0, 4, "glyphstone", t=1)
    return {"pat": pat}


def pz_bells(r, P, m):
    """Yazıtın çaldığı ezgiyi çanlarla tekrarla."""
    for i, x in enumerate((-5, -2, 2, 5)):
        P(x, 1, "bell", n=i)
    P(0, 4, "glyphstone", t=1)
    return {"tune": [r.randrange(4) for _ in range(5)]}


PUZZLES = {"order": pz_order, "mirror": pz_mirror, "push": pz_push, "fire": pz_fire, "lever": pz_lever, "path": pz_path,
           "stars": pz_stars, "bells": pz_bells}


# ====================================================================== devasa yapılar
def _round_rooms(rx, ry, no=0, y0=0):
    return {(x, y + y0): no for y in range(-ry, ry + 1) for x in range(-rx, rx + 1)
            if (x / (rx + 0.45)) ** 2 + (y / (ry + 0.45)) ** 2 <= 1}


def g_tree(r, s, prize):
    """İçi oyuk dev ağaç: geniş kovuk, yan kovuklar, dalların altında kök çıkıntıları."""
    R = _round_rooms(6, 5)
    side = r.choice((-1, 1))
    _box(R, *((-11, -1, -8, 2) if side < 0 else (8, -1, 11, 2)) + (1,))
    R[(7 * side, 0)] = 1
    _box(R, -2, 7, 2, 9, 2)
    R[(0, 6)] = 2
    R[(0, -6)] = 0
    R[(0, -7)] = 0
    s.put(0, 9, "goldchest", prize=prize)
    s.put(9 * side, 2, "hive")
    s.put(10 * side, -1, "nest")
    for x, y, p in ((-4, 2, "shelf"), (4, 2, "stump"), (0, 1, "firepit"), (-5, -1, "pots"), (3, -3, "crate"),
                    (-2, -3, "glow"), (2, 4, "glow"), (-1, 8, "glow")):
        s.put(x, y, p)
    _enclose(s, R, "barkwall", "canopy", 4, front=-8)
    s.roof.update({(x, y): "canopy" for (x, y) in _round_rooms(13, 9, 0, 2) if y > -6})
    for x, y in ((-8, -7), (8, -7), (-11, -4), (11, -4), (-4, -9), (4, -9)):
        s.put(x, y, "rootarch" if abs(x) == 8 else "stump")
    s.scatter("shroomlet", 6, 13, 10, 9)


def _maze_rooms(r, n, m):
    """n×m hücrelik labirentin açık karoları (2 geniş koridor yok; 1 karo yol, 1 karo duvar)."""
    op, st, seen, ends = set(), [(n // 2, 0)], {(n // 2, 0)}, []
    while st:
        x, y = st[-1]
        op.add((2 * x, 2 * y))
        nb = [(x + i, y + j) for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))
              if 0 <= x + i < n and 0 <= y + j < m and (x + i, y + j) not in seen]
        if not nb:
            if (x, y) not in ends:
                ends.append((x, y))
            st.pop()
            continue
        q = r.choice(nb)
        op.add((x + q[0], y + q[1]))
        seen.add(q)
        st.append(q)
    for _ in range(n * m // 7):                                  # birkaç kestirme: tek yol olmasın
        x, y = r.randrange(1, n - 1), r.randrange(1, m - 1)
        op.add((2 * x + 1, 2 * y))
    return op, ends


def _maze(r, s, prize, wall, roof, bits):
    n, m = 11, 8
    op, ends = _maze_rooms(r, n, m)
    ox, oy = n - 1, m - 1
    R = {(x - ox, y - oy): 0 for x, y in op}
    for x in range(-2, 3):                                       # ortada küçük meydan
        for y in range(-1, 2):
            R[(x, y)] = 0
    R[(2 * (n // 2) - ox, -oy - 1)] = 0                          # güney girişi
    leaf = [e for e in ends if (2 * e[0] - ox, 2 * e[1] - oy) in R and
            sum((2 * e[0] - ox + i, 2 * e[1] - oy + j) in R for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))) == 1]
    leaf.sort(key=lambda e: -(e[1] * 2 + abs(e[0] - n // 2)))
    if leaf:
        e = leaf[0]
        s.put(2 * e[0] - ox, 2 * e[1] - oy, "sunkchest", prize=prize)
    for k, e in enumerate(leaf[1:7]):
        s.put(2 * e[0] - ox, 2 * e[1] - oy, bits[k % len(bits)], **({"tr": r.choice(("gas", "spike", "sleep"))} if bits[k % len(bits)] == "tchest" else {}))
    s.put(0, 1, "firepit")
    _enclose(s, R, wall, roof, 4, front=-oy - 2)
    s.scatter("rubble", 5, 13, 11, 11)


def g_root(r, s, prize):
    _maze(r, s, prize, "barkwall", "canopy", ("crate", "tchest", "shroomlet", "pots", "glow", "cocoon"))


def g_stone(r, s, prize):
    _maze(r, s, prize, "rockwall", "roof", ("crystal", "tchest", "crate", "bone", "glow", "pots"))


def g_shroom(r, s, prize):
    """Dev mantar: sapın içi iki kat halka, şapkası çatı."""
    R = _round_rooms(6, 5)
    R[(0, -6)] = 0
    R[(0, -7)] = 0
    s.put(0, 4, "goldchest", prize=prize)
    for x, y, p in ((-4, 1, "bigshroom"), (4, 1, "bigshroom"), (-3, -3, "shroomlet"), (3, -3, "shroomlet"), (-1, 0, "glow"),
                    (1, 0, "glow"), (-5, -1, "pots"), (5, -1, "cocoon")):
        s.put(x, y, p)
    _enclose(s, R, "stemwall", "canopy", 4, front=-8)
    s.roof.update({c: "canopy" for c in _round_rooms(12, 8, 0, 2) if c[1] > -5})
    for i in range(10):
        a = i * math.tau / 10 + 0.2
        s.put(int(round(math.cos(a) * 14)), int(round(math.sin(a) * 9)) + 1, r.choice(("shroomlet", "glow", "bigshroom")))


def g_bone(r, s, prize):
    """Dev bir hayvanın iskeleti: kaburgaların altından kafatasına yürünür."""
    s.roof, s.rooms = {}, {}
    for y in range(-10, 7):
        for x in range(-3, 4):
            if r.random() > 0.2:
                s.floor(x, y, r.choice((0, 1, 2)))
    for k, y in enumerate((-9, -6, -3, 0, 3)):
        for sd in (-1, 1):
            s.put(4 * sd, y, "tusks")
            s.put(6 * sd, y + 1, "bone")
    for x in (-3, 3):
        s.put(x, 7, "tusks")
    s.put(0, 9, "skull")
    s.put(0, 6, "goldchest", prize=prize)
    s.put(-2, 2, "tchest", tr="spike")
    s.put(2, -1, "crate")
    s.put(-2, -5, "pots")
    s.scatter("bone", 8, 10, 11, 5)
    s.scatter("ribs", 2, 11, 9, 8)


def g_ice(r, s, prize):
    """Buz sarayı: taht salonu, iki yan salon."""
    R = {}
    _box(R, -4, -8, 4, -4, 0)
    R[(0, -9)] = R[(0, -10)] = 0
    R[(0, -3)] = 1
    _box(R, -5, -2, 5, 7, 1)
    R[(-6, 1)] = 2
    _box(R, -11, -1, -7, 4, 2)
    R[(6, 1)] = 3
    _box(R, 7, -1, 11, 4, 3)
    s.put(0, 6, "throne")
    s.put(3, 6, "goldchest", prize=prize)
    for x, y, p in ((-4, 5, "pillar"), (-4, 0, "pillar"), (4, 0, "pillar"), (-3, -5, "statue"), (3, -5, "statue"), (0, 2, "fountain"),
                    (-9, 3, "coffin"), (-11, 0, "ice"), (-8, 0, "crate"), (9, 3, "shelf"), (11, 0, "crystal"), (8, 0, "pots"),
                    (-3, -7, "ice"), (3, -7, "ice"), (-2, 6, "lantern")):
        s.put(x, y, p)
    s.put(10, 2, "tchest", tr="alarm")
    _enclose(s, R, "crystwall", "roof", 4, front=-11)
    for x in (-3, 3, -7, 7):
        s.put(x, -11, "ice")
    s.scatter("ice", 5, 13, 11, 11)


def g_crystal(r, s, prize):
    """Kristal kubbe: iç içe üç halka, her halkanın kapısı başka yönde."""
    R = {}
    for y in range(-9, 10):
        for x in range(-11, 12):
            q = math.hypot(x / 1.2, y)
            if q < 2.3:
                R[(x, y)] = 0
            elif 3.4 < q < 5.4:
                R[(x, y)] = 0
            elif 6.5 < q < 8.4:
                R[(x, y)] = 0
    a = r.choice((0, 1))
    for x in range(2, 5):
        R[((x + 1) * (1 if a else -1), 0)] = 0
    for y in (-6, -5):
        R[(0, y)] = 0
    R[(0, 6)] = R[(0, 5)] = 0
    R[((8) * (-1 if a else 1), 0)] = R[((7) * (-1 if a else 1), 0)] = 0
    del R[(0, -6)], R[(0, -5)]
    R[(0, -9)] = R[(0, -10)] = 0
    s.put(0, 0, "goldchest", prize=prize)
    for x, y, p in ((0, 4, "crystal"), (-5, 2, "glow"), (5, -2, "glow"), (-8, 3, "crystal"), (8, 3, "star"), (0, -4, "orrery"),
                    (-8, -3, "crate"), (6, -6, "pots")):
        if all((x + i, y) in R for i in range(span(p))):
            s.put(x, y, p)
    _enclose(s, R, "crystwall", "roof", 4, front=-11)
    s.scatter("crystal", 4, 14, 11, 12)


GIANT_FN = {"agac": g_tree, "kok": g_root, "mantar": g_shroom, "magara": g_stone, "kemik": g_bone, "buz": g_ice,
            "kristal": g_crystal}


def flood(s, start, block=()):
    """Taslakta yürünebilir karolar (doğrulama: her sandığa gidilebilmeli)."""
    from .layouts import OPEN, SOFT
    pas = set(OPEN) | set(SOFT) | {"tdoor", "tdoor_lock", "wall_fake"}
    blk = {c for c, v in s.obj.items() if v[0] not in pas or v[0] in block} | {c for c, v in s.block.items() if not v[2]}
    b = s.bbox()
    seen, st = {start}, [start]
    while st:
        x, y = st.pop()
        for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            c = (x + i, y + j)
            if c not in seen and c not in blk and b[0] - 2 <= c[0] <= b[2] + 2 and b[1] - 2 <= c[1] <= b[3] + 2:
                seen.add(c)
                st.append(c)
    return seen


def _touch(f, s, c):
    n = span(s.obj[c][0])
    return any((c[0] - (n - 1) // 2 + k + i, c[1] + j) in f for k in range(n) for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)))


def giant_sketch(rng, k):
    for _ in range(40):                                          # her sandığa ulaşılan ilk dizilim
        s = Sketch(rng)
        GIANT_FN[k](rng, s, GIANTS[k][1])
        f = flood(s, (0, s.bbox()[1] - 2))
        if all(_touch(f, s, c) for c, v in s.obj.items() if v[1].get("prize") or v[0] in ("tchest", "crate")):
            return s
    return s


# ====================================================================== yerleşim
TRIES = 24


def _try(w, cx, cy, cs, chance, salt, table, build):
    """Tek yer denemesi. Dönüş: (bitti mi, sonuç). Kaldığı yer dünyada durur; S.prep her karede birini yapar."""
    pr = w.__dict__.setdefault("_s42try", {})
    key = (salt, cx, cy)
    n = pr.get(key, 0)
    if not isinstance(n, int):
        return True, n[0]
    s = S._seed(w) + salt
    if n == 0 and (getattr(w, "depth", 0) or
                   hash2(s, cx, cy) >= min(1.0, chance * getattr(w, "structure_mult", 1.0) ** 0.5)) or n >= TRIES:
        pr[key] = (None,)
        return True, None
    pr[key] = n + 1
    x = cx * cs + 27 + int(hash2(s + 101 + n, cx, cy) * (cs - 54))
    y = cy * cs + 27 + int(hash2(s + 201 + n, cx, cy) * (cs - 54))
    k = table.get(w.biome_at(x, y))
    if k is None:
        return False, None
    sc = w.__dict__.setdefault("_s42sk", {})                     # aynı hücrenin taslağı her denemede aynı: bir kez çizilir
    if (key, k) not in sc:
        if len(sc) > 60:
            sc.clear()
        sc[(key, k)] = build(random.Random(int(hash2(s + 41, cx, cy) * 2 ** 31)), k)
    sk, kw = sc[(key, k)]
    bb = sk.bbox()
    bb = (x + bb[0], y + bb[1], x + bb[2], y + bb[3])
    if not S.surface_ok(w, bb, 0.8):
        return False, None
    pr[key] = ((sk, (x, y), k, kw, bb),)
    return True, pr[key][0]


def _make(w, *a):
    ok = False
    while not ok:
        ok, r = _try(w, *a)
    return r


def _clash(w, name, bb, pad=S.GAP):
    """Öncelikli büyük yapıların üstüne gelmesin."""
    for n, cs, _f in S.PROVIDERS:
        if n == name:
            return False
        e = pad + (S.PAD if n == "struct" else 0)                # biyom yapısı hücresinden taşabilir
        for qx in range((bb[0] - e) // cs, (bb[2] + e) // cs + 1):
            for qy in range((bb[1] - e) // cs, (bb[3] + e) // cs + 1):
                o = S.plan(w, n, qx, qy)
                if o and S._touch(o["bbox"], bb, pad):
                    return True
    return False


def _roofs(p, sk):
    x, y = p["c"]
    p["roof"] = {(x + i, y + j): v for (i, j), v in getattr(sk, "roof", {}).items()}
    p["rooms"] = {(x + i, y + j): v for (i, j), v in getattr(sk, "rooms", {}).items()}
    return p


def _giant(rng, k):
    return giant_sketch(rng, k), {"giant": k}


T_ARGS = (T_CELL, T_CHANCE, 5000, THEME_OF, temple_sketch)
G_ARGS = (G_CELL, G_CHANCE, 9000, GIANT_OF, _giant)


def _step(args):
    def f(w, cx, cy):
        with S.raw(w):
            return not _try(w, cx, cy, *args)[0]
    return f


S.STEP.update(temple=_step(T_ARGS), giant=_step(G_ARGS))


def temple_plan(w, cx, cy):
    q = _make(w, cx, cy, *T_ARGS)
    if q is None:
        return None
    sk, c, k, kw, bb = q
    kw = dict(kw, guard=(c[0] + kw["guard"][0], c[1] + kw["guard"][1]))   # taslak ortak: yerinde değiştirilmez
    b = w.biome_at(*c)
    return _roofs(S.make_plan(sk, c[0], c[1], b, THEMES[k][0], "temple", **kw), sk)


def giant_plan(w, cx, cy):
    q = _make(w, cx, cy, *G_ARGS)
    if q is None or _clash(w, "giant", q[4]):
        return None
    sk, c, k, kw, bb = q
    return _roofs(S.make_plan(sk, c[0], c[1], w.biome_at(*c), GIANTS[k][0], "giant", **kw), sk)


S.PROVIDERS[0:0] = [("temple", T_CELL, temple_plan), ("giant", G_CELL, giant_plan)]
