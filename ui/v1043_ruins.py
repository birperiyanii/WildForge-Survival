"""1.0.0.4.3 kalıntı bloklarının çizimi (game/v1043/ruins43.py): 52 biyomun duvar malzemesi, yıkık duvar, ikonlar ve inşa
önizlemesi. Malzeme karosu tek desendir, biyomun taş ve yosun rengiyle boyanır."""

from game.config import TILE
from game.v1042.struct_data import PAL
from game.v1043 import ruins43 as RU, walls43 as W43
from . import v1042_sites as V42, v1043_walls as VW

# 0 derz, 1 koyu, 2 orta, 3 açık taş · y yosun, Y koyu yosun
TILE_ROWS = ("3332332023322232", "3222222013222221", "3222212013222221", "0000000001110000", "2333yy0333333202", "2222Yy1322222102",
             "2222211322221102", "0000000000000000", "yy33332023332232", "Yy22222013222221", "2222212013222121", "0000000000000000",
             "2333320333yy3202", "2222221322Yy2102", "2212211322222102", "0000000000000000")
LOW = 14.0                          # yıkık duvar bu kadar alçak
_ICON = {}


def _shades(c):
    return {"0": tuple(int(v * 0.46) for v in c), "1": tuple(int(v * 0.78) for v in c), "2": tuple(min(255, int(v * 1.02)) for v in c),
            "3": tuple(min(255, int(v * 1.2 + 8)) for v in c)}


def tile_px(b):
    m, a = PAL[b][0], PAL[b][1]
    t = _shades(m)
    t["y"], t["Y"] = a, tuple(int(v * 0.72) for v in a)
    out = bytearray()
    for r in reversed(TILE_ROWS):                              # doku satırları alttan üste
        for c in r:
            out += bytes(t[c]) + b"\xff"
    return out


# ====================================================================== yıkık duvar
PROF = (1, 1, 2, 3, 3, 2, 0, 0, 0, 1, 4, 4, 3, 1, 0, 0)          # üst kenardan eksilen piksel
PROF_V = ((0, 1), (0, 1), (1, 0), (2, 0), (2, 0), (0, 0), (0, 0), (0, 2), (0, 3), (0, 2), (0, 0), (1, 0), (1, 0), (0, 0), (0, 1), (0, 1))


def ragged(px, w, h, k, vert):
    """Kapağın kenarından kopmuş parçalar; kırılan yerin kenarı koyu."""
    px = list(px)
    for y in range(h):
        for x in range(w):
            i = y * w + x
            if vert:
                l, r = PROF_V[(y // k) % 16]
                n = min(x // k - l, (w - 1 - x) // k - r)
            else:
                n = y // k - PROF[(x // k) % 16]
            if n < 0:
                px[i] = (0, 0, 0, 0)
            elif n == 0 and (vert and max(l, r) or not vert and PROF[(x // k) % 16]):
                px[i] = tuple(int(v * 0.62) for v in px[i][:3]) + (px[i][3],)
    return px


def _low_tex(S, n):
    """"lo:cap_h", "lo:cap_v" ya da "lo:<birleşim>"."""
    src = S["cap_v" if n == "cap_v" else n]
    r = VW._px(src)
    k = max(1, src.width // (16 if n == "cap_h" else 6))
    px = [p for row in r for p in row]
    if n in ("cap_h", "cap_v"):
        px = ragged(px, src.width, src.height, k, n == "cap_v")
    return VW._tex(px, src.width, src.height, src)


class Low(object):
    """Aynı malzemenin yıkık takımı: kapaklar kopuk, yüz aynı doku."""

    def __init__(self, S):
        self.S, self.c = S, {}

    def __getitem__(self, n):
        if n.startswith("face"):
            return self.S[n]
        q = self.c.get(n)
        if q is None:
            q = self.c[n] = _low_tex(self.S, n)
        return q


def low_set(S):
    q = S.__dict__.get("low43")
    if q is None:
        q = S.low43 = Low(S)
    return q


# ====================================================================== ikonlar
def _composite(sp, piece, b):
    """Parçanın bütün katmanları doğal boyda: [(r, g, b, a)] satırlar üstten alta."""
    from game.v1042.sites import PIECES
    col = V42.cols(b) if b else {r: (1.0, 1.0, 1.0) for r in "macn"}
    out = None
    for ro in PIECES[piece]["r"]:
        im = sp.tex.get("s42_%s%s" % (piece, "" if ro == "m" else "_" + ro))
        if im is None:
            continue
        k = max(1, im.width // PIECES[piece]["w"])
        rows = [r[::k] for r in VW._px(im)[::k]]
        if out is None:
            out = [[(0, 0, 0, 0)] * len(rows[0]) for _ in rows]
        q = col.get(ro, (1, 1, 1))
        for y, r in enumerate(rows[:len(out)]):
            for x, p in enumerate(r[:len(out[0])]):
                if p[3] > 100:
                    out[y][x] = (min(255, int(p[0] * q[0])), min(255, int(p[1] * q[1])), min(255, int(p[2] * q[2])), 255)
    return out


def shrink(rows, n=16):
    """Piksel çizimini n×n ikona indirir: her hücrede baskın renk, dışına koyu çizgi."""
    xs = [x for r in rows for x, p in enumerate(r) if p[3]]
    ys = [y for y, r in enumerate(rows) if any(p[3] for p in r)]
    if not xs:
        return [(0, 0, 0, 0)] * (n * n)
    x0, x1, y0, y1 = min(xs), max(xs) + 1, min(ys), max(ys) + 1
    w, h = x1 - x0, y1 - y0
    s = max(w, h) / float(n - (0 if max(w, h) <= n else 2))
    s = max(1.0, s)
    tw, th = min(n, max(1, int(round(w / s)))), min(n, max(1, int(round(h / s))))
    ox, oy = (n - tw) // 2, n - th - (1 if th < n else 0)
    out = [(0, 0, 0, 0)] * (n * n)
    for j in range(th):
        for i in range(tw):
            box = [rows[y][x] for y in range(int(y0 + j * h / th), max(int(y0 + j * h / th) + 1, int(y0 + (j + 1) * h / th)))
                   for x in range(int(x0 + i * w / tw), max(int(x0 + i * w / tw) + 1, int(x0 + (i + 1) * w / tw)))]
            sol = [p for p in box if p[3]]
            if len(sol) * 2 < len(box):
                continue
            lit = [p for p in sol if VW._lum(p) > 52] or sol
            if s > 1.0 and len(lit) * 3 < len(sol):
                lit = sol
            lit.sort(key=VW._lum)
            out[(oy + j) * n + ox + i] = lit[int(len(lit) * 0.55)][:3] + (255,)
    if s > 1.0:
        base = list(out)
        for y in range(n):
            for x in range(n):
                if base[y * n + x][3] == 0 and any(0 <= x + a < n and 0 <= y + b < n and base[(y + b) * n + x + a][3]
                                                   for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                    out[y * n + x] = (38, 26, 38, 255)
    return out


def icon(sp, it):
    q = _ICON.get(it)
    if q is None:
        p, b = RU.RB[it]
        if p in RU.WALLS:
            from .v1043_blocks import piece_icon
            q = piece_icon(sp, {"wall": "wood_wall", "corner": "wood_corner", "floor": "wood_floor", "low": "wood_low"}[p], RU.MAT + b)
        else:
            if p.startswith("n:"):
                t = sp.tex.get(p[2:]) or sp.icon("stone")
                k = max(1, sp.hd.get(id(t), 1))
                rows = [r[::k] for r in VW._px(t)[::k]]
            else:
                rows = _composite(sp, p, b)
            q = VW._tex(shrink(rows), 16, 16, None)
        _ICON[it] = q
    return q


# ====================================================================== bağlama
def install():
    from . import renderer as R, sprites as S, v1043_blocks as VB
    if getattr(R, "_v1043_ruins", False):
        return
    R._v1043_ruins = True
    _is = VB.is43
    VB.is43 = lambda m: _is(m) or bool(m) and m[:3] == RU.MAT and m[3:] in PAL
    _load = S.Sprites.load

    def mats(sp):
        _ICON.clear()
        for b in PAL:
            sp.tex["mat43_" + RU.MAT + b] = VB._mk(tile_px(b), (16, 16))

    def load(self, pack):
        r = _load(self, pack)
        mats(self)
        return r
    S.Sprites.load = load
    _ic = S.Sprites.icon

    def sp_icon(self, item_id):
        return icon(self, item_id) if item_id in RU.RB else _ic(self, item_id)
    S.Sprites.icon = sp_icon
    _do = R.WorldView._draw_obj

    def _draw_obj(self, pool, obj):
        """Çatlak Duvar yanındaki kalıntı duvarla aynı çizilir, üstünde çatlak görünür."""
        if obj["kind"] != "s42_wall_fake" or obj["data"].get("t"):
            return _do(self, pool, obj)
        import math
        tx, ty = obj["tx"], obj["ty"]
        sh = self.game.hit_fx.get(obj["id"], 0)
        VW.draw_piece(self, pool, tx, ty, "h", ("c", "c"), (1, 1, 1, 1), math.sin(sh * 90) * 2 if sh else 0.0,
                      RU.MAT + (obj["data"].get("b") or "forgotten_ruins"))
        x, y = tx * TILE + 12, ty * TILE - 6
        for i, (dx, dy, h) in enumerate(((0, 14, 6), (2, 8, 7), (4, 4, 5), (2, 0, 5), (7, 10, 5), (9, 13, 5))):
            pool.draw(self.sprites.white, x + dx, y + dy, 2, h, (0.12, 0.08, 0.08, 0.95))
    R.WorldView._draw_obj = _draw_obj
    _gh = R.WorldView._ghost

    def ghost(self, pool, kind, tx, ty, ok, *a, **k):
        q = RU.RB.get(kind)
        if q is None:
            return _gh(self, pool, kind, tx, ty, ok, *a, **k)
        p, b = q
        rot = k.get("rot", a[0] if a else 0)
        c = (0.55, 1, 0.55, 0.85) if ok else (1, 0.35, 0.35, 0.8)
        for x, y, _b in RU.cells(p, tx, ty):
            pool.draw(self.sprites.white, x * TILE, y * TILE, TILE, TILE, c[:3] + (0.22,))
        if p == "floor":
            pool.draw(VB.skin(self.sprites.tex, "wood_floor", RU.MAT + b) or self.sprites.white, tx * TILE, ty * TILE, TILE, TILE, c)
        elif p in RU.WALLS:
            v = W43.variant("wood_corner" if p == "corner" else "wood_wall", rot)
            VW.draw_piece(self, pool, tx, ty, v, W43.snap(self.game.world, tx, ty, v), c, 0.0, RU.MAT + b, p == "low")
        elif p.startswith("n:"):
            t = self.sprites.tex.get(p[2:])
            if t is not None:
                self._put(pool, t, (tx + 0.5) * TILE, ty * TILE, c, bool(rot % 2))
        else:
            cx = (tx + 0.5) * TILE + (TILE / 2.0 if V42.span(p) % 2 == 0 else 0)
            V42.draw_piece(self, pool, p, b, cx, ty * TILE + 1, a=0.8, k=1.0 if ok else 0.7, flip=bool(rot % 2))
    R.WorldView._ghost = ghost
