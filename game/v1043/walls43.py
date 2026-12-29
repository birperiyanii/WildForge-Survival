"""1.0.0.4.3 Duvar ve Köşe Duvar (kullanıcı 2026-12-29 22:26-22:29).

* Duvar yalnız düzdür: Döndür yatay ↔ dikey yapar, kendiliğinden köşeye dönüşmez.
* Köşe Duvar ayrı parçadır: Döndür dört dış köşe, dört iç köşe, dört T, + ve dört ucu sırayla gezer.
* Dünyada ikisi de "wood_wall" nesnesidir; data["v"] çizimi, data["j"] duvar çizgisinin karodaki yerini (x: w/c/e, y: s/c/n)
  tutar ve yerleştirildiği anda sabitlenir: yanına duvar ya da zemin konunca değişmez.
* Eski kayıttaki duvarlar (side/auto) görünüşüne uyan parçaya çevrilir. Çizim: ui/v1043_walls.py."""

from ..config import TILE

CORNER = "wood_corner"
CORNERS = ("tl", "tr", "br", "bl", "tl_in", "tr_in", "br_in", "bl_in", "t_down", "t_left", "t_up", "t_right", "cross",
           "end_l", "end_t", "end_r", "end_b")
NAMES = {"tl": "Sol üst köşe", "tr": "Sağ üst köşe", "bl": "Sol alt köşe", "br": "Sağ alt köşe",
         "tl_in": "Sol üst iç köşe", "tr_in": "Sağ üst iç köşe", "bl_in": "Sol alt iç köşe", "br_in": "Sağ alt iç köşe",
         "t_down": "T aşağı", "t_up": "T yukarı", "t_right": "T sağa", "t_left": "T sola", "cross": "Dörtlü birleşim",
         "end_l": "Sol uç", "end_r": "Sağ uç", "end_t": "Üst uç", "end_b": "Alt uç", "post": "Direk", "h": "Yatay", "v": "Dikey"}
# çizimin kolları: l sol, r sağ, d alt, u üst
ARMS = {"tl": "rd", "tr": "ld", "bl": "ru", "br": "lu", "t_down": "lrd", "t_up": "lru", "t_right": "rdu", "t_left": "ldu",
        "cross": "lrdu", "end_l": "r", "end_r": "l", "end_t": "d", "end_b": "u", "post": "", "h": "lr", "v": "du"}
ARMS.update({k + "_in": ARMS[k] for k in ("tl", "tr", "bl", "br")})
MASK = {(0, 1, 1, 0): "tl", (1, 0, 1, 0): "tr", (0, 1, 0, 1): "bl", (1, 0, 0, 1): "br", (1, 1, 1, 0): "t_down", (1, 1, 0, 1): "t_up",
        (0, 1, 1, 1): "t_right", (1, 0, 1, 1): "t_left", (1, 1, 1, 1): "cross", (0, 1, 0, 0): "end_l", (1, 0, 0, 0): "end_r",
        (0, 0, 1, 0): "end_t", (0, 0, 0, 1): "end_b", (0, 0, 0, 0): "post", (1, 1, 0, 0): "h", (0, 0, 1, 1): "v"}
L_OF = {"nw": "tl", "ne": "tr", "sw": "bl", "se": "br"}
LINE = ("wood_door", "wood_window", "wood_pillar")
POS = {"w": 0.0, "c": 0.5, "e": 1.0, "s": 0.0, "n": 1.0}


def variant(piece, rot):
    if piece == CORNER:
        return CORNERS[int(rot) % len(CORNERS)]
    return "v" if int(rot) % 2 else "h"


def snap(w, tx, ty, v):
    """Duvar çizgisi karonun neresinde: zeminin bittiği kenar, yoksa karo ortası. ("w"/"c"/"e", "s"/"c"/"n")"""
    fl = lambda x, y: w.floor_at(x, y) is not None               # noqa: E731
    a = ARMS[v]
    hor, ver = ("l" in a or "r" in a), ("d" in a or "u" in a)
    here = fl(tx, ty)
    s, n, w_, e = fl(tx, ty - 1), fl(tx, ty + 1), fl(tx - 1, ty), fl(tx + 1, ty)
    if not here and not (s or n or w_ or e):                     # yalnız çaprazda zemin: köşe parçası o köşeye oturur
        for c, dx, dy in (("sw", -1, -1), ("se", 1, -1), ("nw", -1, 1), ("ne", 1, 1)):
            if hor and ver and fl(tx + dx, ty + dy):
                return c[1], c[0]
        return "c", "c"
    if here:
        s, n, w_, e = not s, not n, not w_, not e                # zeminli karo: zeminin bittiği kenarlar
    jx = jy = "c"
    if hor:
        first = "n" if "d" in a and "u" not in a else "s"
        jy = first if (n if first == "n" else s) else "n" if n else "s" if s else "c"
    if ver:
        first = "e" if "l" in a and "r" not in a else "w"
        jx = first if (e if first == "e" else w_) else "e" if e else "w" if w_ else "c"
    return jx, jy


def side_of(v, j):
    """Eski kenar yazımı (çarpışma ve yol bulma bunu okur): "c", "s", "nw"... ya da çapraz direk "xse"."""
    jx, jy = j
    if jx == "c" and jy == "c":
        return "c"
    a, out = ARMS[v], ""
    if jy != "c" and ("l" in a and jx != "w" or "r" in a and jx != "e"):
        out += jy
    if jx != "c" and ("d" in a and jy != "s" or "u" in a and jy != "n"):
        out += jx
    if not out and jx != "c" and jy != "c":
        return "x" + jy + jx
    return "".join(c for c in "nswe" if c in out) or "c"


def rects(w, o):
    """Çarpışma dikdörtgenleri: birleşim karesi ve kollar; yatay kolların ön yüzü de katıdır."""
    v, (jx, jy) = o["data"]["v"], o["data"]["j"]
    if jx == "c" and jy == "c":
        return []
    x0, y0, h, f = o["tx"] * TILE, o["ty"] * TILE, w.WALL_T / 2.0, w.WALL_FACE
    x, y, a = x0 + POS[jx] * TILE, y0 + POS[jy] * TILE, ARMS[v]
    out = [(x - h, y - h - (0 if "d" in a else f), 2 * h, 2 * h + (0 if "d" in a else f))] if v not in "hv" else []
    if "l" in a or "r" in a:
        xa, xb = (x0 if "l" in a else x) - h, (x0 + TILE if "r" in a else x) + h
        out.append((xa, y - h - f, xb - xa, 2 * h + f))
    if "d" in a or "u" in a:
        ya, yb = (y0 if "d" in a else y) - h, (y0 + TILE if "u" in a else y) + h
        out.append((x - h, ya, 2 * h, yb - ya))
    return out


def line_of(w, o):
    """Kapı, pencere ya da sütun hangi duvar çizgisinde: "s" "n" "w" "e" (zemin kenarı), "h" "v" (karo ortası) ya da None."""
    x, y = o["tx"], o["ty"]

    def sides(a, b):
        q = w.obj_at(a, b)
        return w.wall_side(q) if q is not None and q["kind"] == "wood_wall" else None

    def arm(a, b, c):
        q = w.obj_at(a, b)
        v = q["data"].get("v") if q is not None and q["kind"] == "wood_wall" else None
        return v is None or c in ARMS[v]
    L, R, D, U = sides(x - 1, y), sides(x + 1, y), sides(x, y - 1), sides(x, y + 1)
    for s in ("s", "n"):
        if any(q and not q.startswith("x") and s in q for q in (L, R)):
            return s
    for s in ("w", "e"):
        if any(q and not q.startswith("x") and s in q for q in (D, U)):
            return s
    if L == "c" and arm(x - 1, y, "r") or R == "c" and arm(x + 1, y, "l"):
        return "h"
    if D == "c" and arm(x, y - 1, "u") or U == "c" and arm(x, y + 1, "d"):
        return "v"
    return None


# ====================================================================== eski kayıt
def _vmask(w, side, vx, vy):
    a, b, c, d = side(vx - 1, vy - 1), side(vx, vy - 1), side(vx - 1, vy), side(vx, vy)
    return (int("n" in a or "s" in c), int("n" in b or "s" in d), int("e" in a or "w" in b), int("e" in c or "w" in d))


def convert(w):
    """side/auto yazımındaki duvarları aynı görünen parçaya çevirir. Tek parçaya sığmayanlar (üç kenar) eski yazımında kalır."""
    old = [o for o in w.objects.values() if o["kind"] == "wood_wall" and "v" not in o["data"] and not o["data"].get("k43")]
    if not old:
        return 0
    memo = {}

    def side(x, y):
        if (x, y) not in memo:
            o = w.obj_at(x, y)
            s = w.wall_side(o) if o is not None and o["kind"] == "wood_wall" else ""
            memo[(x, y)] = "" if s == "c" or s.startswith("x") else s
        return memo[(x, y)]
    todo = []
    for o in old:
        x, y, s = o["tx"], o["ty"], w.wall_side(o)
        if s == "c":
            m = tuple(int(bool(q)) for q in w.wall_mask(x, y))
            v = MASK[m] if any(m) else ("v" if o.get("rot", 0) == 1 else "h")
            todo.append((o, v, ["c", "c"]))
        elif s.startswith("x"):
            jy, jx = s[1], s[2]
            v = MASK[_vmask(w, side, x + (jx == "e"), y + (jy == "n"))]
            todo.append((o, "post" if v in ("h", "v") else v, [jx, jy]))
        elif len(s) == 1:
            todo.append((o, "h", ["c", s]) if s in "sn" else (o, "v", [s, "c"]))
        elif s in L_OF:
            todo.append((o, L_OF[s], [s[1], s[0]]))
        elif s[::-1] in L_OF:
            todo.append((o, L_OF[s[::-1]], [s[0], s[1]]))
        else:
            o["data"]["k43"] = 1
    for o, v, j in todo:
        d = o["data"]
        for k in ("side", "auto", "manual"):
            d.pop(k, None)
        d["v"], d["j"] = v, j
        w.mark_changed(o)
    return len(todo)


# ====================================================================== oyun
def install(Game):
    from .. import equipment as EQ, game_state as GS, world as W
    from ..items import ITEMS
    from ..v1037 import materials as M
    from ..world import World
    r = next(q for q in GS.RECIPES if q["id"] == "wood_wall") if hasattr(GS, "RECIPES") else None
    if CORNER not in ITEMS:
        ITEMS["wood_wall"]["name"] = "Duvar"
        ITEMS["wood_wall"]["desc"] = "Düz duvar. İnşa'da Döndür: yatay ya da dikey."
        EQ._reg_item(CORNER, {"name": "Köşe Duvar", "cat": "placeable", "stack": 30, "place": CORNER, "value": ITEMS["wood_wall"].get("value", 3),
                              "desc": "Duvarları birleştirir. İnşa'da Döndür: dört köşe, iç köşeler, T, dörtlü ve uçlar."})
        needs, n, st, tm = (dict(r["needs"]), r["n"], r["station"], r["time"]) if r else ({"wood": 5}, 2, "workbench", 1.5)
        EQ._reg_recipe(CORNER, CORNER, needs, st, tm, n)
        W.OBJ_SPECS[CORNER] = dict(W.OBJ_SPECS["wood_wall"])
        W.STRUCTURES.add(CORNER)
        GS.STRUCT_HITS[CORNER] = GS.STRUCT_HITS["wood_wall"]
        GS.BUILD_PIECES.insert(GS.BUILD_PIECES.index("wood_wall") + 1, CORNER)
        M.MAT_PIECES = tuple(M.MAT_PIECES) + (CORNER,)
        M.PIECE_NAMES[CORNER] = "Köşe Duvar"
        from ..v1039 import blocks as B9
        B9.STONE_PIECES = tuple(B9.STONE_PIECES) + (CORNER,)
        from . import chests43
        chests43.WOODWORK.add(CORNER)
        try:
            from .. import creative
            creative.BUILD_IDS.add(CORNER)
        except (ImportError, AttributeError):
            pass

    # ------------------------------------------------ dünya
    _pl = World.place

    def place(self, kind, tx, ty, rot=0, side=None, *a, **k):
        if kind not in ("wood_wall", CORNER) or side is not None:
            return _pl(self, kind, tx, ty, rot, side, *a, **k)
        v = variant(kind, rot)
        o = _pl(self, "wood_wall", tx, ty, 1 if v == "v" else 0, *a, **k)
        o["data"]["v"], o["data"]["j"] = v, list(snap(self, tx, ty, v))
        return o
    World.place = place
    _ws, _wr, _wm = World.wall_side, World.wall_rects, World.wall_mask

    def wall_side(self, obj):
        d = obj.get("data") if obj else None
        if d and d.get("v"):
            return side_of(d["v"], d["j"])
        return _ws(self, obj)

    def wall_rects(self, obj, sd=None):
        if sd is None and (obj.get("data") or {}).get("v"):
            return rects(self, obj)
        return _wr(self, obj, sd)

    def wall_mask(self, tx, ty):
        """Komşu düz ve köşe duvarlar yalnız kolu buraya uzanıyorsa bağlanır (kapı ve pencere yönü bunu okur)."""
        m = list(_wm(self, tx, ty))
        for i, (x, y, c) in enumerate(((tx - 1, ty, "r"), (tx + 1, ty, "l"), (tx, ty - 1, "u"), (tx, ty + 1, "d"))):
            o = self.obj_at(x, y)
            v = o["data"].get("v") if o is not None and o["kind"] == "wood_wall" else None
            if v:
                m[i] = c in ARMS[v] and (o["data"]["j"] == ["c", "c"] or bool(m[i]))
        return tuple(m)
    World.wall_side, World.wall_rects, World.wall_mask = wall_side, wall_rects, wall_mask

    # ------------------------------------------------ inşa
    def build_rotate(self):
        if self.build is not None:
            from .ruins43 import is_corner
            n = len(CORNERS) if is_corner(self.build.get("piece")) else 2
            self.build["rot"] = (int(self.build["rot"]) + 1) % n
    Game.build_rotate = build_rotate
    _bs = Game.build_select

    def build_select(self, item_id):
        b = self.build
        if b is not None and b.get("piece") != item_id:
            keep = b.setdefault("rots43", {})
            keep[b.get("piece")] = b.get("rot", 0)
            _bs(self, item_id)
            b["rot"] = keep.get(item_id, 0) % (len(CORNERS) if item_id == CORNER else 2)
            return
        _bs(self, item_id)
    Game.build_select = build_select
    Game._wall_join_ok = lambda self, *a: False
    _de = Game._demolish

    def _demolish(self, obj):
        if obj["kind"] == "wood_wall" and obj["data"].get("v") in CORNERS:
            obj = obj
            obj["kind"] = CORNER                                 # iade edilen parça Köşe Duvar olur
        return _de(self, obj)
    Game._demolish = _demolish
    _fs = Game.from_save.__func__

    def from_save(cls, d, *a, **k):
        g = _fs(cls, d, *a, **k)
        for w in list(getattr(g, "layers", {}).values()) or [g.world]:
            convert(w)
        return g
    Game.from_save = classmethod(from_save)
    _gl = Game.get_layer

    def get_layer(self, d):
        new = d not in self.layers
        w = _gl(self, d)
        if new:
            convert(w)
        return w
    Game.get_layer = get_layer
