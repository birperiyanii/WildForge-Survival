"""1.0.0.4 terk edilmiş maden ocakları (kullanıcı: "Eski maden tünelleri, ray sistemleri, maden arabaları, depolar ve
çökmüş galeriler bulunabilir. Oyuncu bunları onararak kendi maden ulaşım ağını kurabilir.").

* 80×80 karoluk hücre başına en çok bir ocak: ortada depo salonu (sandıklar, devrilmiş araba, sönük fenerler), dört
  yana raylı tüneller, uçlarında cevher odası, malzeme deposu ya da çöküntünün ardında kapalı hazine odası.
* Komşu ocakların salonları raylı tünelle birbirine bağlıdır: raylar onarılınca arabayla ocaktan ocağa gidilir.
* Onarım: kırık ray (1 Ray ya da 1 Odun + 1 Demir Cevheri), çatlak destek (2 Odun; onarılmazsa altındaki tavan çöker),
  devrilmiş araba (4 Odun + 2 Demir Cevheri), sönük fener (1 Meşale ya da 1 Kömür). Çöküntü kazmayla açılır, altından
  kırık ray çıkar. Bir ocağın bütün rayları onarılınca hat çalışır (günlük kaydı ve harita işareti).
* Eski kayıtta keşfedilmiş bölümler eski kurallarla kalır. Saf Python."""

from ..config import TILE
from ..items import ITEMS
from ..world import derive_seed, hash2

CS = 80
CHANCE = {1: 0.35, 2: 0.65, 3: 0.55, 4: 0.3}
REPAIR = {
    "broken_rail": {"name": "Kırık Ray", "cost": ({"rail": 1}, {"wood": 1, "iron_ore": 1}), "sound": "anvil"},
    "weak_support": {"name": "Çatlak Maden Desteği", "cost": ({"wood": 2},), "sound": "chop"},
    "broken_cart": {"name": "Devrilmiş Maden Arabası", "cost": ({"wood": 4, "iron_ore": 2},), "sound": "anvil"},
    "old_lantern": {"name": "Sönük Maden Feneri", "cost": ({"torch": 1}, {"coal": 1}), "sound": "fire"},
}
KIND = {"rail": "rail", "brail": "broken_rail", "support": "mine_support", "weak": "weak_support",
        "lantern": "old_lantern", "crate": "supply_crate", "chest": "old_chest", "bcart": "broken_cart"}


def register():
    from ..nature import NATURE
    from .. import world as W
    if "broken_rail" in NATURE:
        return
    for k, r in REPAIR.items():
        block = k in ("weak_support",)
        NATURE[k] = {"name": r["name"], "type": "repair", "hp": 99, "block": block}
        W.OBJ_SPECS[k] = {"hp": 99, "block": block}
    NATURE["mine_lantern"] = {"name": "Maden Feneri", "type": "decor", "hp": 99, "block": False, "light": 120.0,
                              "info": "Onardığın eski maden feneri. Tüneli aydınlatıyor."}
    W.OBJ_SPECS["mine_lantern"] = {"hp": 99, "block": False}
    W.GLOW_KINDS.add("mine_lantern")


# ---------------------------------------------------------------------- yerleşim planı
def _seed(layer):
    s = layer.__dict__.get("_m40s")
    if s is None:
        s = layer.__dict__["_m40s"] = derive_seed(layer.seed, "cave%d-mines40" % layer.depth)
    return s


def exists(layer, cx, cy):
    return hash2(_seed(layer), cx, cy) < CHANCE.get(layer.depth, 0.0)


def center(layer, cx, cy):
    s = _seed(layer)
    return (cx * CS + 22 + int(hash2(s + 1, cx, cy) * (CS - 44)), cy * CS + 22 + int(hash2(s + 2, cx, cy) * (CS - 44)))


def _line(a, b):
    (x0, y0), (x1, y1) = a, b
    dx, dy = (x1 > x0) - (x1 < x0), (y1 > y0) - (y1 < y0)
    out = [(x0, y0)]
    while out[-1] != (x1, y1):
        out.append((out[-1][0] + dx, out[-1][1] + dy))
    return out


def _tunnel(m, path, rnd, collapse=True):
    """Üç karo geniş tünel, ortasında ray. rnd(i) -> 0..1 (deterministik)."""
    for k, (x, y) in enumerate(path):
        for i in (-1, 0, 1):
            for j in (-1, 0, 1):
                m.setdefault((x + i, y + j), "floor")
    n = len(path)
    k = 0
    while k < n:
        x, y = path[k]
        straight = 0 < k < n - 1 and (path[k - 1][0] == path[k + 1][0] or path[k - 1][1] == path[k + 1][1])
        side = ((0, 1), (0, -1)) if straight and path[k - 1][1] == path[k + 1][1] else ((1, 0), (-1, 0))
        if collapse and straight and k % 23 == 14 and k < n - 5 and rnd(k) < 0.5:       # çökmüş galeri
            ln = 2 + int(rnd(k + 500) * 2)
            for q in range(k, min(n - 2, k + ln)):
                px, py = path[q]
                for sx, sy in ((0, 0),) + side:
                    m[(px + sx, py + sy)] = "rubble"
                m[(px, py)] = "rubble_rail"
            k += ln
            continue
        if m.get((x, y)) in ("floor", "support", "weak", None):
            m[(x, y)] = "brail" if rnd(k + 900) < 0.16 else "rail"
        if straight and k % 5 == 2:
            weak = k % 20 == 12 and rnd(k + 1300) < 0.6
            for sx, sy in side:
                if m.get((x + sx, y + sy)) == "floor":
                    m[(x + sx, y + sy)] = "weak" if weak else "support"
            if weak:                                                   # desteğin altındaki tavan çatlak
                m[(x, y)] = "crack"
                for q in (k - 1, k + 1):
                    for sx, sy in ((0, 0),) + side:
                        c = (path[q][0] + sx, path[q][1] + sy)
                        if m.get(c) in ("floor", "rail", "brail"):
                            m[c] = "crack"
        k += 1


def _room(m, cx, cy, rw, rh, what, rnd):
    cells = [(cx + i, cy + j) for j in range(-rh, rh + 1) for i in range(-rw, rw + 1)]
    for n, c in enumerate(cells):
        corner = abs(c[0] - cx) == rw and abs(c[1] - cy) == rh
        if m.get(c) in ("rail", "brail"):
            continue
        r = rnd(n * 3 + 7)
        role = "floor"
        if corner:
            role = "support"
        elif what == "ore" and r < 0.42 and c != (cx, cy):
            role = "ore"
        elif what == "depot" and (abs(c[0] - cx) == rw or abs(c[1] - cy) == rh) and r < 0.45:
            role = "crate"
        elif what == "vault":
            role = "chest" if c == (cx, cy + rh - 1) or c == (cx - rw + 1, cy) else ("crate" if r < 0.2 else "floor")
        m[c] = role
    m[(cx + rw - 1, cy + rh - 1)] = "lantern"


def plan(layer, cx, cy):
    cache = layer.__dict__.setdefault("_m40", {})
    key = (cx, cy)
    m = cache.get(key)
    if m is not None:
        return m
    if len(cache) > 60:
        cache.clear()
    m = {}
    if layer.depth in CHANCE and exists(layer, cx, cy):
        s = _seed(layer)
        hx, hy = center(layer, cx, cy)

        def rn(salt):
            b = s + 7000 + salt * 101
            return lambda i: hash2(b + i, cx, cy)
        right, up = exists(layer, cx + 1, cy), exists(layer, cx, cy + 1)
        left, down = exists(layer, cx - 1, cy), exists(layer, cx, cy - 1)
        # salon: ray kavşağı, sandıklar, devrilmiş araba, fenerler
        r0 = rn(0)
        for j in range(-4, 5):
            for i in range(-6, 7):
                m[(hx + i, hy + j)] = "floor"
        for i in range(-6, 7):
            m[(hx + i, hy)] = "rail" if r0(i + 40) > 0.12 else "brail"
        for j in range(-4, 5):
            m[(hx, hy + j)] = "rail" if r0(j + 80) > 0.12 else "brail"
        for i, j in ((-4, -2), (4, -2), (-4, 2), (4, 2)):
            m[(hx + i, hy + j)] = "support"
        for i, j in ((-3, 2), (3, 2), (-3, -2), (3, -2)):
            m[(hx + i, hy + j)] = "lantern"
        for n, (i, j) in enumerate(((-6, 4), (-5, 4), (-6, 3), (5, 4), (6, 4), (6, 3), (-6, -4), (-5, -4), (6, -4))):
            if r0(n + 120) < 0.55:
                m[(hx + i, hy + j)] = "crate"
        m[(hx + 5, hy - 4)] = "chest"
        m[(hx + 2, hy)] = "bcart"
        # komşu ocaklara raylı bağlantı (sağ ve üst; sol ve alt komşular kendi planlarından gelir)
        if right:
            nx, ny = center(layer, cx + 1, cy)
            mid = (cx + 1) * CS
            p = _line((hx + 7, hy), (mid, hy)) + _line((mid, hy), (mid, ny))[1:] + _line((mid, ny), (nx - 7, ny))[1:]
            _tunnel(m, p, rn(1))
        if up:
            nx, ny = center(layer, cx, cy + 1)
            mid = (cy + 1) * CS
            p = _line((hx, hy + 5), (hx, mid)) + _line((hx, mid), (nx, mid))[1:] + _line((nx, mid), (nx, ny - 5))[1:]
            _tunnel(m, p, rn(2))
        # bağlantısı olmayan yönlere çıkmaz galeriler
        ends = []
        for n, (has, dx, dy) in enumerate(((right, 1, 0), (left, -1, 0), (up, 0, 1), (down, 0, -1))):
            if has:
                continue
            r = rn(10 + n)
            ln = 11 + int(r(3) * 11)
            a = (hx + dx * (7 if dx else 0), hy + dy * (5 if dy else 0))
            b = (a[0] + dx * ln, a[1] + dy * ln)
            _tunnel(m, _line(a, b), r)
            ends.append((b[0] + dx * 3, b[1] + dy * 3, ("ore", "depot", "vault")[int(r(4) * 3) % 3], r, dx, dy))
        # yan galeri: salondan çapraz çıkan kısa tünel (her ocakta en az bir oda olsun)
        r = rn(30)
        sx = 1 if r(1) < 0.5 else -1
        a = (hx + sx * 4, hy - 5)
        b = (a[0], a[1] - 9 - int(r(2) * 6))
        _tunnel(m, _line(a, b), r, collapse=False)
        ends.append((b[0], b[1] - 3, "vault" if r(5) < 0.4 else "ore", r, 0, -1))
        for ex, ey, what, r, dx, dy in ends:
            _room(m, ex, ey, 3, 2, what, r)
            if what == "vault":                                       # hazine odasının girişi çökmüş
                for q in range(-1, 2):
                    c = (ex - dx * 3 + (q if dy else 0), ey - dy * 3 + (q if dx else 0))
                    m[c] = "rubble"
    cache[key] = m
    return m


def role_at(layer, tx, ty):
    if layer.depth not in CHANCE or (tx >> 4, ty >> 4) in layer.__dict__.get("m40_old", ()):
        return None
    cx, cy = tx // CS, ty // CS
    best = None
    for c in ((cx, cy), (cx - 1, cy), (cx, cy - 1)):
        r = plan(layer, *c).get((tx, ty))
        if r is not None and (best is None or best == "floor" or r in ("rail", "brail")):
            best = r
    return best


def ore_kind(layer, tx, ty):
    from ..v1039.mines import LAYERS
    row = LAYERS.get(layer.depth, {"iron_ore": 1.0})
    h = hash2(_seed(layer) + 77, tx // 4, ty // 4) * sum(row.values())
    for oid, w in row.items():
        h -= w
        if h <= 0:
            break
    from ..ores import ORE_KIND
    return ORE_KIND[oid]


# ---------------------------------------------------------------------- bağlama
def install(Game):
    from .. import underground as U
    from ..biomes import CRACKED, DIRT_FLOOR, RUBBLE
    register()
    L = U.CaveLayer
    if getattr(L, "_m40", False):
        return
    L._m40 = True
    _init, _save, _mine, _gt, _go = L.__init__, L.to_save, L.mine_at, L.gen_tile, L.gen_object_kind

    def __init__(self, seed, depth, surface=None, saved=None):
        if saved:
            old = saved["m40_old"] if "m40_old" in saved else saved.get("explored", [])
            self.m40_old = {tuple(c) for c in old}
        else:
            self.m40_old = set()
        _init(self, seed, depth, surface, saved)

    def to_save(self):
        d = _save(self)
        d["m40_old"] = sorted(list(c) for c in self.m40_old)
        return d

    def mine_at(self, tx, ty):
        if (tx >> 4, ty >> 4) in self.m40_old:
            return _mine(self, tx, ty)
        return role_at(self, tx, ty)

    def gen_tile(self, tx, ty):
        r = role_at(self, tx, ty)
        if r is None:
            return _gt(self, tx, ty)
        t, _i = self._secret_room(tx, ty)
        if t is not None:
            return t
        return RUBBLE if r in ("rubble", "rubble_rail") else (CRACKED if r == "crack" else DIRT_FLOOR)

    def gen_object_kind(self, tx, ty, tile):
        r = role_at(self, tx, ty)
        if r is None or self._secret_room(tx, ty)[0] is not None:
            return _go(self, tx, ty, tile)
        if r == "ore":
            return ore_kind(self, tx, ty)
        return KIND.get(r)
    L.__init__, L.to_save, L.mine_at = __init__, to_save, mine_at
    L.gen_tile, L.gen_object_kind = gen_tile, gen_object_kind

    # ---- onarım
    _nat = Game._interact_nature

    def _interact_nature(self, obj, spec, cx, cy):
        if spec.get("type") == "repair" and obj["kind"] in REPAIR:
            return self.repair_mine(obj)
        return _nat(self, obj, spec, cx, cy)
    Game._interact_nature = _interact_nature

    def repair_cost(self, kind):
        """(bedel, yeterli mi): eldeki malzemeye uyan ilk bedel, yoksa ilki."""
        opts = REPAIR[kind]["cost"]
        for c in opts:
            if all(self.inventory.count(i) >= n for i, n in c.items()):
                return c, True
        return opts[0], False
    Game.repair_cost = repair_cost

    def repair_mine(self, obj):
        k = obj["kind"]
        w = self.world
        cost, ok = self.repair_cost(k)
        free = bool(self.rules.get("creative"))
        self.player.action_cd = 0.45
        if not ok and not free:
            self.msg("%s · onarmak için: %s" % (REPAIR[k]["name"], " ya da ".join(
                " + ".join("%d %s" % (n, ITEMS[i]["name"]) for i, n in c.items()) for c in REPAIR[k]["cost"])), 3.0)
            return False
        if not free:
            for i, n in cost.items():
                self.inventory.remove(i, n)
        tx, ty = obj["tx"], obj["ty"]
        x, y = (tx + 0.5) * TILE, (ty + 0.5) * TILE
        w.remove_object(obj)
        if k == "broken_rail":
            w.place("rail", tx, ty)
        elif k == "broken_cart":
            if not w.is_rail(tx, ty):
                w.place("rail", tx, ty)
            w.place("minecart", tx, ty)
            self.msg("Maden arabası onarıldı. Dokunup binebilirsin.", 3.0)
        elif k == "old_lantern":
            w.place("mine_lantern", tx, ty)
        else:                                                        # destek: çevresindeki çatlak tavan sağlamlaşır
            w.place("mine_support", tx, ty)
            for j in range(ty - 2, ty + 3):
                for i in range(tx - 2, tx + 3):
                    if w.tile_at(i, j) == CRACKED:
                        w.set_tile(i, j, DIRT_FLOOR)
                        self._collapse.pop((i, j), None)
                        if role_at(w, i, j) == "crack" and w.floor_at(i, j) is None and w.obj_at(i, j) is None and \
                                _on_line(w, i, j):
                            w.place("broken_rail", i, j)
            self.msg("Destek onarıldı: tavan artık çökmez.", 2.5)
            self.layer_changed = True
        self.sound(REPAIR[k]["sound"])
        self.burst(x, y, (0.95, 0.8, 0.4), 8)
        if k in ("broken_rail", "broken_cart"):
            self._mine_line_check(tx, ty)
        return True
    Game.repair_mine = repair_mine

    def _on_line(w, tx, ty):
        """Rayın geçtiği orta hat: iki karşı komşusunda ray (kırık olsa da) ya da çatlak hat var."""
        def rl(x, y):
            o = w.obj_at(x, y)
            return w.is_rail(x, y) or (o is not None and o["kind"] in ("broken_rail", "broken_cart"))
        h = sum(rl(tx + d, ty) for d in (-1, 1, -2, 2))
        v = sum(rl(tx, ty + d) for d in (-1, 1, -2, 2))
        side = (role_at(w, tx, ty + 1), role_at(w, tx, ty - 1), role_at(w, tx + 1, ty), role_at(w, tx - 1, ty))
        return (h > 0 and None not in side[:2]) or (v > 0 and None not in side[2:])

    def _mine_line_check(self, tx, ty):
        w = self.world
        if not getattr(self, "depth", 0):
            return
        for c in ((tx // CS, ty // CS), (tx // CS - 1, ty // CS), (tx // CS, ty // CS - 1)):
            m = plan(w, *c)
            if (tx, ty) not in m:
                continue
            left = sum(1 for (x, y), r in m.items() if r == "brail" and "g:%d:%d" % (x, y) not in w.removed and
                       (x >> 4, y >> 4) not in w.m40_old and w._secret_room(x, y)[0] is None)
            hx, hy = center(w, *c)
            if left == 0:
                if self._journal_mark("mines40", "%d:%d:%d" % (self.depth, c[0], c[1])):
                    pass
                self.journal_event("Eski maden hattı onarıldı (%d. katman)" % self.depth)
                self.msg("Maden hattı yeniden çalışıyor! Arabayla uçtan uca gidebilirsin.", 4.0)
                self.sound("discover")
                for mk in self.map_markers:
                    if mk["layer"] == self.depth and mk["kind"] == "old_mine" and (mk["tx"], mk["ty"]) == (hx, hy):
                        mk["label"] = "Çalışan maden hattı"
            elif left <= 5 or left % 5 == 0:
                self.msg("Bu hatta onarılacak %d ray kaldı." % left, 2.0)
            return
    Game._mine_line_check = _mine_line_check

    _dig = Game.dig_wall

    def dig_wall(self, tx, ty):
        w = self.world
        was = w.tile_at(tx, ty) if getattr(self, "depth", 0) else None
        r = _dig(self, tx, ty)
        if r and was == RUBBLE and w.tile_at(tx, ty) != RUBBLE and w.obj_at(tx, ty) is None and \
                w.floor_at(tx, ty) is None and role_at(w, tx, ty) == "rubble_rail":
            w.place("broken_rail", tx, ty)                           # çöküntünün altından hattın devamı çıkar
        return r
    Game.dig_wall = dig_wall

    _scan = Game._scan_markers

    def _scan_markers(self):
        _scan(self)
        d = getattr(self, "depth", 0)
        if d not in CHANCE:
            return
        w = self.world
        tx, ty = int(self.player.x // TILE), int(self.player.y // TILE)
        c = (tx // CS, ty // CS)
        if not exists(w, *c):
            return
        hx, hy = center(w, *c)
        if abs(hx - tx) <= 9 and abs(hy - ty) <= 7 and role_at(w, hx, hy) is not None:
            if self.add_marker("Terk edilmiş maden ocağı", "old_mine", hx, hy):
                self.msg("Terk edilmiş bir maden ocağı buldun. Rayları, desteği ve arabayı onarabilirsin.", 4.5)
                self.journal_event("Terk edilmiş maden ocağı bulundu (%d. katman)" % d)
    Game._scan_markers = _scan_markers

    _ctx = Game.context_action

    def context_action(self):
        c = _ctx(self)
        if c in ("gather", "attack"):
            o = self.find_target_object()
            if o is not None and o["kind"] in REPAIR and c == "gather":
                return "interact"
        return c
    Game.context_action = context_action
