"""1.0.0.4.3 duvar birleşimleri (kullanıcı 2026-12-29 22:26: "sol üst ve alt, sağ üst ve alt köşelerini tekrar tasarla",
"Gerekirse her köşe varyasyonlarını tek tek çiz").

Duvar çizgileri karo köşelerinde birleşen kısa parçalardır. Her birleşim noktasının (dört dış köşe, dört iç köşe, dört T, +,
dört uç, tek direk) kendi 6×6 çizimi vardır; hiçbiri ötekinin döndürülmüşü değildir. Renkler duvarın kendi malzemesinden
alınır, böylece 20 odun, 7 taş ve bütün blok malzemelerinde aynı düzen çalışır. Kapı, pencere ve sütun duvarın çizgisine oturur."""

from game.config import TILE
from game.v1043.walls43 import ARMS, CORNER, LINE, MASK, POS, line_of, snap, variant

T, H, F = TILE, 6.0, 28.0
# l sol/üst aydınlık kenar · d sağ/alt koyu kenar · f dolgu · m ek yeri · h parlak · k en koyu · s gölge
ART = {
    # ---- dört dış köşe
    "tl": ("hlllll", "lmffff", "lfmfff", "lffmff", "lfffms", "lffffd"),
    "tr": ("lllllk", "ffffmd", "fffmfd", "ffmffd", "smfffd", "dffffd"),
    "bl": ("lffffd", "lfffms", "lffmff", "lfmfff", "lmffff", "kddddd"),
    "br": ("lffffd", "smfffd", "ffmffd", "fffmfd", "ffffmd", "dddddk"),
    # ---- dört iç köşe (odanın içe giren köşesi): kare köşe taşı
    "tl_in": ("llllll", "lhhhhm", "lhfffm", "lhfffm", "lhfffm", "lmmmmd"),
    "tr_in": ("llllll", "mhhhhd", "mhfffd", "mhfffd", "mhfffd", "dmmmmd"),
    "bl_in": ("lmmmms", "lhhhhm", "lhfffm", "lhfffm", "lffffm", "dddddd"),
    "br_in": ("smmmmd", "mhhhhd", "mhfffd", "mhfffd", "mffffd", "dddddd"),
    # ---- T birleşimleri
    "t_down": ("llllll", "ffffff", "fmmmmf", "fmffmf", "sffffs", "dffffd"),
    "t_up": ("lffffs", "sffffs", "fmffmf", "fmmmmf", "ffffff", "dddddd"),
    "t_right": ("lfffsd", "lffmmf", "lffmff", "lffmff", "lffmmf", "lfffsd"),
    "t_left": ("lsfffd", "fmmffd", "ffmffd", "ffmffd", "fmmffd", "dsfffd"),
    # ---- dörtlü
    "cross": ("lffffs", "fmmmmf", "fmhfmf", "fmffmf", "fmmmmf", "dffffd"),
    # ---- uçlar
    "end_l": ("hlllll", "lffmff", "lffmff", "lffmff", "lffmff", "kddddd"),
    "end_r": ("lllllk", "ffmffd", "ffmffd", "ffmffd", "ffmffd", "dddddk"),
    "end_t": ("hllllk", "lffffd", "lffffd", "lmmmmd", "lffffd", "lffffd"),
    "end_b": ("lffffd", "lffffd", "lmmmmd", "lffffd", "lffffd", "kddddk"),
    "post": ("hllllk", "lffffd", "lfhffd", "lfffsd", "lffssd", "kddddk"),
    # ---- düz
    "h": ("llllll", "ffffff", "ffffff", "ffffff", "ffffff", "dddddd"),
    "v": ("lffffd", "lffffd", "lffffd", "lffffd", "lffffd", "lffffd"),
}
_C = {}


# ====================================================================== renk ve doku
def _px(tex):
    w, h = tex.size
    from .v1039_blocks import up_pixels
    b = up_pixels(tex)
    return [[tuple(b[((h - 1 - y) * w + x) * 4 + c] for c in range(4)) for x in range(w)] for y in range(h)]


def _lum(c):
    return 0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2]


def _mul(c, k, add=0):
    return tuple(max(0, min(255, int(v * k + add))) for v in c[:3])


def tones(rows, k):
    """Kapak dokusundan 7 ton. rows: üst yüz dokusu (piksel satırları), k: bir oyun pikselinin doku pikseli."""
    ins = sorted((p for r in rows[k:len(rows) - k] for p in r if p[3]), key=_lum) or [(128, 128, 128, 255)]
    f = ins[int(len(ins) * 0.6)]
    a = min(p[3] for p in ins)
    return {"f": f[:3], "l": _mul(f, 1.16, 12), "h": _mul(f, 1.26, 26), "m": _mul(f, 0.80), "s": _mul(f, 0.88),
            "d": _mul(f, 0.56), "k": _mul(f, 0.42)}, a


def paint(name, rows, k):
    """6×6 çizimi doku yoğunluğunda (k) boyar; dolgu pikselleri kapak dokusunun kendi desenini taşır."""
    tn, a = tones(rows, k)
    n = 6 * k
    hh, ww = len(rows), len(rows[0])
    lo = _lum(tn["f"])
    out = []
    for y in range(n):
        for x in range(n):
            c = ART[name][y // k][x // k]
            v = tn[c]
            if c == "f":                                    # desen: yalnız hafif dalgalanma, kenar çizgisi taşınmaz
                p = rows[k + y % max(1, hh - 2 * k)][x % ww]
                q = max(0.93, min(1.05, _lum(p) / max(1.0, lo)))
                v = _mul(v, q)
            out.append((v[0], v[1], v[2], a))
    return out, n, n


def cap_line(rows, k, vert):
    """Düz duvarın üst yüzü: malzemenin deseni, iki yanında birleşimlerle aynı kenar çizgisi."""
    tn, a = tones(rows, k)
    h, w = len(rows), len(rows[0])
    lo = _lum(tn["f"])
    out = []
    for y in range(h):
        for x in range(w):
            i, n = (x, w) if vert else (y, h)
            p = rows[y][x]
            if i < k:
                v = tn["l"]
            elif i >= n - k:
                v = tn["d"]
            else:
                q = _lum(p) / max(1.0, lo)
                v = _mul(tn["f"], 0.82 if q < 0.86 else min(1.06, q))
            out.append((v[0], v[1], v[2], a))
    return out, w, h


def face_line(rows, k, side=None):
    """Ön yüz: üstte kapağın gölgesi, altta koyu taban; side: "l"/"r" duvarın biten ucunda köşe taşları."""
    h, w = len(rows), len(rows[0])
    ins = sorted((p for r in rows for p in r if p[3]), key=_lum)
    f = ins[int(len(ins) * 0.55)]
    a = min(p[3] for p in ins)
    out = []
    for y in range(h):
        for x in range(w):
            p = rows[y][x]
            v = p[:3]
            yy = y // k
            if side:                                        # 5-3-5 px taşan köşe taşları
                e = (x if side == "l" else w - 1 - x) // k
                row, blk = yy // 4, 5 if (yy // 4) % 2 == 0 else 3
                if e < blk:
                    v = _mul(f, 1.12 if e or yy % 4 else 1.2)
                    if yy % 4 == 3 or e == blk - 1:
                        v = _mul(f, 0.7)
                    if e == 0:
                        v = _mul(f, 1.2 if side == "l" else 0.62)
            if yy == 0:
                v = _mul(v, 0.58)
            elif yy == 1:
                v = _mul(v, 0.8)
            elif yy >= h // k - 1:
                v = _mul(v, 0.55)
            out.append((v[0], v[1], v[2], a))
    return out, w, h


def _tex(px, w, h, src):
    from .v1043_blocks import _mk
    buf = bytearray(w * h * 4)
    for y in range(h):
        for x in range(w):
            i = ((h - 1 - y) * w + x) * 4
            buf[i:i + 4] = bytes(px[y * w + x])
    return _mk(buf, (w, h), src)


class Set(object):
    """Bir malzemenin bütün duvar parçaları (ilk kullanımda üretilir, saklanır)."""

    def __init__(self, texd, mat):
        from .renderer import _MatTex
        self.t = _MatTex(texd, mat)
        self.c = {}

    def __getitem__(self, n):
        q = self.c.get(n)
        if q is None:
            q = self.c[n] = self._make(n)
        return q

    def _rows(self, n):
        s = self.t[n]
        return s, _px(s)

    def _make(self, n):
        if n.startswith("face"):
            s, r = self._rows("wall_face")
            return _tex(*face_line(r, max(1, s.width // 16), n[5:] or None), src=s)
        if n == "cap_v":
            s, r = self._rows("wall_cap_v")
            return _tex(*cap_line(r, max(1, s.width // 6), True), src=s)
        s, r = self._rows("wall_cap_h")
        k = max(1, s.width // 16)
        if n == "cap_h":
            return _tex(*cap_line(r, k, False), src=s)
        return _tex(*paint(n, r, k), src=s)


def tset(sp, mat):
    q = _C.get((id(sp.tex), mat))
    if q is None:
        q = _C[(id(sp.tex), mat)] = Set(sp.tex, mat)
    return q


def pane(tex):
    """Pencere dokusunun yalnız camı ve koyu çerçevesi (duvarın kendi yüzüne oturur)."""
    q = _C.get(("pane", id(tex)))
    if q is None:
        k = max(1, tex.width // 16)
        q = _C[("pane", id(tex))] = tex.get_region(2 * k, tex.height - 27 * k, 12 * k, 9 * k)
    return q


# ====================================================================== geometri
def _side(w, x, y):
    """Karodaki duvar parçasının kenarları; kapı/pencere/sütun kendi çizgisini sayar."""
    o = w.obj_at(x, y)
    if o is None:
        return ""
    if o["kind"] == "wood_wall":
        s = w.wall_side(o)
        return "" if s == "c" or s.startswith("x") else s
    if o["kind"] in LINE:
        s = line_of(w, o)
        return s if s in ("s", "n", "w", "e") else ""
    return ""


def vmask(w, vx, vy):
    """Karo köşesi (vx, vy): (sol, sağ, alt, üst) yönlerinde kenar duvarı var mı."""
    a, b, c, d = _side(w, vx - 1, vy - 1), _side(w, vx, vy - 1), _side(w, vx - 1, vy), _side(w, vx, vy)
    return (int("n" in a or "s" in c), int("n" in b or "s" in d), int("e" in a or "w" in b), int("e" in c or "w" in d))


def junction(w, vx, vy, m):
    """Birleşimin adı. Köşenin dışında kalan üç karo da zeminliyse iç köşedir."""
    n = MASK[m]
    if n in ("tl", "tr", "bl", "br"):
        fl = [w.floor_at(vx + i, vy + j) is not None for i, j in ((-1, -1), (0, -1), (-1, 0), (0, 0))]
        if sum(fl) == 3:
            n += "_in"
    return n


def _joined(w, tx, ty):
    """Dikey duvarın altında duvar sürüyor mu (sürmüyorsa ön yüzü görünür)."""
    o = w.obj_at(tx, ty - 1)
    if o is None:
        return False
    if o["kind"] == "wood_wall":
        v = o["data"].get("v")
        return (2 if o["data"].get("lo") else 1) if v is None or "u" in ARMS[v] else 0
    return o["kind"] == "block_wall" or o["kind"] in LINE and line_of(w, o) in ("v", "w", "e")


def draw_piece(r, pool, tx, ty, v, j, rgba, shake, mat, low=False):
    """Tek duvar parçası: kollar (yatay, sonra dikey) ve kendi birleşim çizimi. v: çizim adı, j: çizginin karodaki yeri.
    low: Yıkık Duvar; aynı duvarın alçak ve kopuk kenarlı hâli."""
    w = r.game.world
    S = tset(r.sprites, mat)
    x0, y0, a = tx * T + shake, ty * T, ARMS[v]
    x, y = x0 + POS[j[0]] * T, y0 + POS[j[1]] * T
    lone, g, z = v in ("h", "v"), F, 0.0                      # g: yüzün boyu, z: kapağın alçalması
    if low:
        from .v1043_ruins import LOW, low_set
        S, g, z = low_set(S), F - LOW, LOW

    def face(xa, xb, yy, el=False, er=False):
        if xb - xa < 1:
            return
        pool.draw(S["face"], xa, yy - H - F, xb - xa, g, rgba)
        if el:
            _part(pool, S["face_l"], xa, yy - H - F, 0.0, rgba, g)
        if er:
            _part(pool, S["face_r"], xb - 12, yy - H - F, 1.0, rgba, g)
    d, u, l, q = "d" in a, "u" in a, "l" in a, "r" in a
    if v == "h":
        nl, nr = (_wallish(w, tx - 1, ty, "r"), _wallish(w, tx + 1, ty, "l")) if j[1] == "c" else (True, True)
        face(x0, x0 + T, y, not nl, not nr)
        pool.draw(S["cap_h"], x0, y - H - z, T, 2 * H, rgba)
        return
    if l:
        face(x0, x - H if d else x + H, y, False, not q and not d)
        pool.draw(S["cap_h"], x0, y - H - z, max(0.0, x - x0), 2 * H, rgba) if x - x0 > 0 else None
    if q:
        face(x + H if d else x - H, x0 + T, y, not l and not d, False)
        pool.draw(S["cap_h"], x, y - H - z, x0 + T - x, 2 * H, rgba) if x0 + T - x > 0 else None
    if not (d or lone) and not (l and x - x0 > 0 or q and x0 + T - x > 0):
        face(x - H, x + H, y, not l, not q)                   # kolu karonun dışına taşan köşe
    if u and y0 + T - y > 0:
        pool.draw(S["cap_v"], x - H, y - z, 2 * H, y0 + T - y, rgba)
    if d:
        n = _joined(w, tx, ty)
        if not n:
            face(x - H, x + H, y0 + H, True, True)
        elif not low and n == 2:                              # altındaki parça yıkık: aradaki boy farkı görünür
            pool.draw(S["face"], x - H, y0 - 14.0, 2 * H, 14.0, rgba)
        if y - y0 > 0:
            pool.draw(S["cap_v"], x - H, y0 - z, 2 * H, y - y0, rgba)
    if v != "v":
        pool.draw(S[v], x - H, y - H - z, 2 * H, 2 * H, rgba)


def _wallish(w, tx, ty, arm):
    """Yandaki karoda bu yöne uzanan duvar, kapı ya da pencere var mı (yoksa duvarın ucu köşe taşıyla biter)."""
    o = w.obj_at(tx, ty)
    if o is None:
        return False
    if o["kind"] == "wood_wall":
        v = o["data"].get("v")
        return v is None or arm in ARMS[v]
    return o["kind"] in LINE or o["kind"] == "block_wall"


def draw(r, pool, tx, ty, side, rot, rgba, shake, mat):
    """Tek parçaya çevrilemeyen eski duvarlar (üç kenarlı karolar) ve çevrilmeyi bekleyenler."""
    w = r.game.world
    S = tset(r.sprites, mat)
    x0, y0 = tx * T + shake, ty * T

    def face(xa, xb, y, end_l=False, end_r=False):
        """Ön yüz; biten uçlarda köşe taşlı parça."""
        t = S["face"]
        n = (xb - xa) / T
        pool.draw(t, xa, y - H - F, xb - xa, F, rgba) if n <= 1.01 else pool.draw(t, xa, y - H - F, xb - xa, F, rgba)
        if end_l:
            _part(pool, S["face_l"], xa, y - H - F, 0.0, rgba)
        if end_r:
            _part(pool, S["face_r"], xb - 12, y - H - F, 1.0, rgba)

    def cap_h(xa, xb, y):
        pool.draw(S["cap_h"], xa, y - H, xb - xa, 2 * H, rgba)

    def cap_v(x, ya, yb):
        pool.draw(S["cap_v"], x - H, ya, 2 * H, yb - ya, rgba)

    def joint(x, y, name):
        pool.draw(S[name], x - H, y - H, 2 * H, 2 * H, rgba)
    if side.startswith("x"):                                  # yalnız çaprazında zemin olan köşe karosu
        vx, vy = tx + ("e" in side[1:]), ty + ("n" in side[1:])
        m = vmask(w, vx, vy)
        x, y = x0 + (T if "e" in side[1:] else 0), y0 + (T if "n" in side[1:] else 0)
        if not m[2]:
            face(x - H, x + H, y, not m[0], not m[1])
        joint(x, y, junction(w, vx, vy, m))
        return
    if side != "c":
        J = []
        for c in ("n", "w", "e", "s"):
            if c not in side:
                continue
            if c in "ns":
                y = y0 + (T if c == "n" else 0)
                vy = ty + (c == "n")
                ml, mr = vmask(w, tx, vy), vmask(w, tx + 1, vy)
                xa, xb = x0 - (0 if ml[2] else H), x0 + T + (0 if mr[2] else H)
                face(xa, xb, y, not ml[0] and not ml[2], not mr[1] and not mr[2])
                cap_h(x0, x0 + T, y)
                J += [(x0, y, tx, vy, ml), (x0 + T, y, tx + 1, vy, mr)]
            else:
                x = x0 + (T if c == "e" else 0)
                vx = tx + (c == "e")
                md, mu = vmask(w, vx, ty), vmask(w, vx, ty + 1)
                if not md[2] and not (md[0] or md[1]):
                    face(x - H, x + H, y0, True, True)
                cap_v(x, y0, y0 + T)
                J += [(x, y0, vx, ty, md), (x, y0 + T, vx, ty + 1, mu)]
        for x, y, vx, vy, m in J:
            joint(x, y, junction(w, vx, vy, m))
        return
    # ---- karo ortasındaki duvar
    l, q, d, u = w.wall_mask(tx, ty)
    cx, cy = x0 + T / 2.0, y0 + T / 2.0
    if not (l or q or d or u):
        if rot == 1:
            face(cx - H, cx + H, y0 + H, True, True)
            cap_v(cx, y0 + H, y0 + T - H)
            joint(cx, y0 + H, "end_b")
            joint(cx, y0 + T - H, "end_t")
        else:
            face(x0, x0 + T, cy, True, True)
            cap_h(x0 + H, x0 + T - H, cy)
            joint(x0 + H, cy, "end_l")
            joint(x0 + T - H, cy, "end_r")
        return
    m = (int(bool(l)), int(bool(q)), int(bool(d)), int(bool(u)))
    if l:
        face(x0, cx + (-H if d else H), cy, False, not q and not d)
        cap_h(x0, cx, cy)
    if q:
        face(cx - (-H if d else H), x0 + T, cy, not l and not d, False)
        cap_h(cx, x0 + T, cy)
    if not (l or q or d):
        face(cx - H, cx + H, cy, True, True)
    if u:
        cap_v(cx, cy, y0 + T)
    if d:
        cap_v(cx, y0, cy)
        o = w.obj_at(tx, ty - 1)                              # alttaki parça kapı/pencere ise dikey duvarın yüzü burada biter
        if o is not None and o["kind"] in LINE and line_of(w, o) != "v":
            face(cx - H, cx + H, y0 + H, True, True)
    n = MASK[m]
    if n not in ("h", "v"):
        joint(cx, cy, n)


def _part(pool, tex, x, y, u, rgba, h=F):
    """Köşe taşlı yüzün yalnız uçtaki 12 pikseli."""
    key = ("part", id(tex), u)
    q = _C.get(key)
    if q is None:
        w = max(1, tex.width * 6 // 16)
        q = _C[key] = tex.get_region(0 if u == 0.0 else tex.width - w, 0, w, tex.height)
    pool.draw(q, x, y, 12, h, rgba)


OFF = {"s": (0, -6.0 - 34.0 + 0), "n": (0, T - 40.0), "w": (-T / 2.0, 0), "e": (T / 2.0, 0), "h": (0, T / 2.0 - 40.0 + 0), "v": (0, 0)}


def install():
    from . import renderer as R, sprites as S
    if getattr(R, "_v1043_walls", False):
        return
    R._v1043_walls = True
    _load = S.Sprites.load

    def load(self, pack):
        _C.clear()
        return _load(self, pack)
    S.Sprites.load = load

    def _draw_wall(self, pool, tx, ty, side, rot, rgba=(1, 1, 1, 1), shake=0.0, mat=None):
        o = self.game.world.obj_at(tx, ty)
        d = o["data"] if o is not None and o["kind"] == "wood_wall" else {}
        if d.get("v"):
            return draw_piece(self, pool, tx, ty, d["v"], d["j"], rgba, shake, mat, bool(d.get("lo")))
        draw(self, pool, tx, ty, side, rot, rgba, shake, mat)
    R.WorldView._draw_wall = _draw_wall
    _gh = R.WorldView._ghost

    def ghost(self, pool, kind, tx, ty, ok, *a, **k):
        if kind not in ("wood_wall", CORNER):
            return _gh(self, pool, kind, tx, ty, ok, *a, **k)
        rot = k.get("rot", a[0] if a else 0)
        rgba = (0.55, 1, 0.55, 0.85) if ok else (1, 0.35, 0.35, 0.8)
        pool.draw(self.sprites.white, tx * TILE, ty * TILE, TILE, TILE, (rgba[0], rgba[1], rgba[2], 0.22))
        v = variant(kind, rot)
        draw_piece(self, pool, tx, ty, v, snap(self.game.world, tx, ty, v), rgba, 0.0, self.game.build_wood())
    R.WorldView._ghost = ghost
    _do = R.WorldView._draw_obj

    def _draw_obj(self, pool, obj):
        k = obj["kind"]
        if k not in LINE:
            return _do(self, pool, obj)
        ln = line_of(self.game.world, obj)
        if ln is None:
            return _do(self, pool, obj)
        g, sp = self.game, self.sprites
        cx, y0 = (obj["tx"] + 0.5) * T, obj["ty"] * T
        sh = g.hit_fx.get(obj["id"], 0)
        if sh:
            import math
            cx += math.sin(sh * 90) * 2
        mat = (obj.get("data") or {}).get("wood")
        if k == "wood_door":
            vert = ln in "wev"
            tex = sp.tex[("wood_door_v" if vert else "wood_door") + ("_open" if obj["state"] == "open" else "")]
            from .v1043_blocks import new_piece
            from game.v1039.blocks import WOOD_PAL
            if mat in WOOD_PAL and mat != "wood":                 # taş duvarda da kapı ahşaptır
                tex = new_piece(sp.tex, ("wood_door_v" if vert else "wood_door") + ("_open" if obj["state"] == "open" else ""), mat) or tex
            hh = tex.height * R.PS / sp.hd.get(id(tex), 1)
            if vert:
                self._put(pool, tex, cx + OFF[ln][0], y0 - 6.0, (1, 1, 1, 1))
            else:
                top = y0 + {"s": 0, "n": T, "h": T / 2.0}[ln] + H
                self._put(pool, tex, cx, top - hh, (1, 1, 1, 1))
            return
        if mat is None or mat == "wood":                          # malzemesi seçilmemişse yanındaki duvarın malzemesi
            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                q = g.world.obj_at(obj["tx"] + dx, obj["ty"] + dy)
                if q is not None and q["kind"] == "wood_wall":
                    mat = q["data"].get("wood")
                    break
        St, one = tset(sp, mat), (1, 1, 1, 1)
        if ln in "wev":                                        # dikey duvarda: üstten görünen camlı kapak
            x = cx + OFF[ln][0]
            pool.draw(St["cap_v"], x - H, y0, 2 * H, T, one)
            if k == "wood_window":
                pool.draw(sp.white, x - 4, y0 + 4, 8, T - 8, (0.16, 0.11, 0.16, 1))
                pool.draw(sp.white, x - 2, y0 + 6, 4, T - 12, (0.55, 0.80, 0.90, 1))
                pool.draw(sp.white, x - 2, y0 + T / 2.0, 2, T / 2.0 - 6, (0.82, 0.95, 1.0, 1))
            else:
                pool.draw(St["post"], x - 9, y0 + T / 2.0 - 9, 18, 18, one)
            return
        y = y0 + {"s": 0, "n": T, "h": T / 2.0}[ln]
        pool.draw(St["face"], cx - T / 2.0, y - H - F, T, F, one)
        pool.draw(St["cap_h"], cx - T / 2.0, y - H, T, 2 * H, one)
        if k == "wood_window":
            pool.draw(pane(sp.tex["wood_window"]), cx - 12, y - H - F + 5, 24, 18, one)
        else:
            _part(pool, St["face_l"], cx - 9, y - H - F - 2, 0.0, (1, 1, 1, 1))
            _part(pool, St["face_r"], cx - 3, y - H - F - 2, 1.0, (1, 1, 1, 1))
            pool.draw(St["post"], cx - 9, y - 9, 18, 18, one)
    R.WorldView._draw_obj = _draw_obj
