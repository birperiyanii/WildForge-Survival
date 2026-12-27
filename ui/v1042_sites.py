"""1.0.0.4.2 yapı çizimi: katmanlı parçalar biyomun malzeme / süs / ışık rengiyle boyanır (tools/art42.py), taş
döşeme ve çatı planın kendisinden çizilir."""
import math

from game.v1042.layouts import PIECES, span
from game.v1042.sites import plans_in, at
from game.v1042.struct_data import PAL

TILE = 32
DEF = ((160, 150, 140), (120, 150, 90), (240, 220, 140))
SLABS = ("s42t_slab0", "s42t_slab1", "s42t_slab2", "s42t_pit", "s42t_inner")
_C = {}
FACES = {}                      # parça -> fn(nesne, oyun) -> çizilecek parça adı (açık / kapalı görünüşler)


def cols(b):
    c = _C.get(b)
    if c is None:
        p = PAL.get(b, DEF)
        c = _C[b] = {r: tuple(v / 255.0 for v in p[i]) for i, r in enumerate("mac")}
        c["n"] = (1.0, 1.0, 1.0)
    return c


def draw_piece(r, pool, piece, b, cx, by, a=1.0, k=1.0, t=0.0, flip=False):
    """Parçanın bütün katmanları."""
    tex, c = r.sprites.tex, cols(b)
    for ro in PIECES[piece]["r"]:
        im = tex.get("s42_%s%s" % (piece, "" if ro == "m" else "_" + ro))
        if im is None:
            continue
        q = c[ro]
        m = k
        if ro == "c":
            m = k * (0.86 + 0.14 * math.sin(t * 2.2 + cx * 0.05))
        r._put(pool, im, cx, by, (min(1.0, q[0] * m), min(1.0, q[1] * m), min(1.0, q[2] * m), a), flip)


def draw_obj(r, pool, obj):
    k = obj["kind"][4:]
    if k == "block":
        return
    g = r.game
    if k in FACES:
        k = FACES[k](obj, g)
        if not k:
            return
    d = obj["data"]
    cx = (obj["tx"] + 0.5) * TILE
    if span(k) % 2 == 0:
        cx += TILE / 2.0
    sh = g.hit_fx.get(obj["id"], 0)
    if sh:
        cx += math.sin(sh * 90) * 2
    draw_piece(r, pool, k, d.get("b"), cx, obj["ty"] * TILE + 1, t=g.play_time)


def draw_slabs(r, fp, tx0, tx1, ty0, ty1):
    w = r.game.world
    tex = r.sprites.tex
    from game.biomes import LAND_WALK
    for p in plans_in(w, tx0, ty0, tx1, ty1):
        c = cols(p["b"])["m"]
        k = 1.12
        q = (min(1, c[0] * k), min(1, c[1] * k), min(1, c[2] * k), 1)
        for (x, y), v in p["slab"].items():
            if tx0 <= x < tx1 and ty0 <= y < ty1 and w.tile_at(x, y) in LAND_WALK:
                fp.draw(tex[SLABS[v]], x * TILE, y * TILE, TILE, TILE, q)


def draw_roofs(r, op, tx0, tx1, ty0, ty1):
    """Büyük yapıların çatısı: içerideyken kalkar. plan["roof"]: {karo: çatı dokusu}."""
    g = r.game
    w = g.world
    tex = r.sprites.tex
    px, py = int(g.player.x // TILE), int(g.player.y // TILE)
    for p in plans_in(w, tx0, ty0, tx1, ty1):
        if not p["roof"]:
            continue
        inside = (px, py) in p["roof"] or at(w, px, py) is p and p.get("open_all")
        st = r.__dict__.setdefault("_roof42", {})
        f = st.get(p["id"], 1.0)
        f = max(0.0, f - 0.08) if inside else min(1.0, f + 0.08)
        st[p["id"]] = f
        if f <= 0.01:
            continue
        c = cols(p["b"])
        for (x, y), v in p["roof"].items():
            if tx0 <= x < tx1 and ty0 <= y < ty1 + 1:
                q = c["a" if v == "canopy" else "m"]
                e = 0.0 if (x, y + 1) in p["roof"] else 0.16
                op.draw(tex["s42t_" + v], x * TILE, y * TILE + 26, TILE, TILE,
                        (min(1, q[0] + e), min(1, q[1] + e), min(1, q[2] + e), f))
