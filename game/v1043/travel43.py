"""1.0.0.4.3 madenden çıkışlar ve binilen vagonlar (kullanıcı 2026-12-29).

* "madenin altındayken yer yüzüne çıkan tüm yerleri keşfedince erişimimiz olmalı": üst katmandaki her mağara girişi, maden
  girişi ve çukur, alt katmanda da bir Tırmanma İpi'dir. Oyuncu yaklaştıkça yerleri açılır, en yakın galeriye bağlanır ve
  haritaya işaretlenir; hangisinden girildiği önemli değildir.
* "Vagonlarında envanteri olabilmeli ve diğer binilebilen araçlar gibi olmalı": Maden Arabası'nın 16 yuvalık deposu var;
  Yük Vagonu'na da binilir. İkisinde de Çanta aracın penceresini açar (depo, İn, Topla, takılı vagonların depoları)."""

from ..config import TILE
from ..items import ITEMS
from ..net import sync43

CART, WAGON = "minecart", "cargo_wagon"
RIDES = (CART, WAGON)
CART_SLOTS = 16
LINK_CELL = 16                          # karo: bağlantı bu büyüklükte parçalarda bir kez aranır
TUNNEL = 16                             # ip bu uzaklıktaki en yakın galeriye bağlanır
UP_KINDS = ("cave_entrance", "mine_entrance")


# ====================================================================== üst katmandaki geçitler
def _cell_points(w, cs, s0, m, x0, y0, x1, y1):
    from ..world import hash2
    for cy in range(y0 // cs, y1 // cs + 1):
        for cx in range(x0 // cs, x1 // cs + 1):
            hx = cx * cs + m + int(hash2(s0, cx, cy) * (cs - 2 * m))
            hy = cy * cs + m + int(hash2(s0 + 1, cx, cy) * (cs - 2 * m))
            if x0 <= hx <= x1 and y0 <= hy <= y1:
                yield hx, hy


def portals_in(up, depth, x0, y0, x1, y1):
    """Üst katmanda (up) bu alandaki aşağı inen geçitlerin karoları. Parçayı yüklemeden, üretim kuralından bulur."""
    cand = set()
    if depth == 0:
        if up.gen_version != 1:
            for cs in (30, 40):
                cand.update(_cell_points(up, cs, up.s_cave, 4, x0, y0, x1, y1))
            for x, y in _cell_points(up, 40, up.s_cave + 12, 4, x0 - 3, y0, x1, y1):       # terk edilmiş maden alanı
                if x0 <= x + 3 <= x1:
                    cand.add((x + 3, y))
        want = UP_KINDS
    else:
        cand.update(_cell_points(up, 24, up.c_hole + 1, 3, x0, y0, x1, y1))
        want = ("cave_hole",)
    out = []
    for x, y in sorted(cand):
        oid = "g:%d:%d" % (x, y)
        o = up.objects.get(oid)
        if o is None and oid in up.removed:
            continue
        kind = o["kind"] if o is not None else up.gen_object_kind(x, y, up.tile_at(x, y))
        if kind in want:
            out.append((x, y))
    for o in up.objects.values():                                        # oyuncunun açtığı geçitler
        if o["kind"] in want and x0 <= o["tx"] <= x1 and y0 <= o["ty"] <= y1 and (o["tx"], o["ty"]) not in out:
            out.append((o["tx"], o["ty"]))
    return out


def _connect(w, tx, ty):
    """İpin çevresinden en yakın açık galeriye bir karo genişliğinde yol açar."""
    from .. import biomes as B
    walls = (B.CAVE_WALL, B.ANCIENT_WALL)
    best = None
    for r in range(4, TUNNEL + 1):
        ring = [(tx + d, ty + s * r) for d in range(-r, r + 1) for s in (-1, 1)] + \
               [(tx + s * r, ty + d) for d in range(-r + 1, r) for s in (-1, 1)]
        for x, y in ring:
            if not w.tile_blocked(x, y) and w.tile_at(x, y) not in (B.WATER, B.DEEP, B.LAVA):
                d = abs(x - tx) + abs(y - ty)
                if best is None or d < best[0]:
                    best = (d, x, y)
        if best:
            break
    if best is None:
        return
    _, gx, gy = best
    x, y = tx, ty
    ground = B.DIRT_FLOOR if w.depth == 1 else B.CAVE_FLOOR
    while (x, y) != (gx, gy):
        if x != gx and (abs(gx - x) >= abs(gy - y) or y == gy):
            x += 1 if gx > x else -1
        else:
            y += 1 if gy > y else -1
        if w.tile_at(x, y) in walls:
            w.set_tile(x, y, ground)


def link_exits(g, limit=1):
    """Oyuncunun çevresindeki (3×3 parça) üst katman geçitlerini bu katmana ip olarak bağlar. Dönüş: açılan ip sayısı."""
    d, w = g.depth, g.world
    if d <= 0 or getattr(w, "arena", False):
        return 0
    done = w.__dict__.setdefault("linked43", set())
    px, py = int(g.player.x // TILE) // LINK_CELL, int(g.player.y // TILE) // LINK_CELL
    todo = [(px + dx, py + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if (px + dx, py + dy) not in done]
    todo.sort(key=lambda c: (c[0] - px) ** 2 + (c[1] - py) ** 2)
    if not todo:
        return 0
    up = g.surface if d == 1 else g.get_layer(d - 1)
    n = 0
    for c in todo[:limit]:
        done.add(c)
        x0, y0 = c[0] * LINK_CELL, c[1] * LINK_CELL
        for tx, ty in portals_in(up, d - 1, x0, y0, x0 + LINK_CELL - 1, y0 + LINK_CELL - 1):
            o = w.obj_at(tx, ty)
            if o is not None and (o["kind"] in ("cave_up", "cave_hole") or not o["id"].startswith("g:")):
                continue                                                 # zaten geçit ya da oyuncunun yapısı
            w.carve_landing(tx, ty, 1)
            if w.obj_at(tx, ty) is not None:
                continue
            w.place("cave_up", tx, ty)
            _connect(w, tx, ty)
            n += 1
    return n


# ====================================================================== binilen vagon
def ride_obj(g):
    r = getattr(g, "ride", None)
    return g.world.objects.get(r["oid"]) if r else None


def ride_cars(g):
    r = getattr(g, "ride", None)
    return [c for c in (r.get("cars") or ()) if c in g.world.objects] if r else []


@sync43.command("ride_box")
def _ride_box(g, i=-1):
    """Binilen aracın (i < 0) ya da takılı i. vagonun deposunu açar."""
    if not sync43.allowed(g, "chest"):
        g.msg("Host sandık iznini kapattı.", 2)
        return
    cars = ride_cars(g)
    o = ride_obj(g) if i < 0 else g.world.objects.get(cars[i]) if i < len(cars) else None
    if o is not None:
        g.open_chest = o
        g.sound("open")


@sync43.command("ride_leave")
def _ride_leave(g):
    if g.ride:
        g.open_chest = None
        g.stop_ride()


@sync43.command("ride_pick")
def _ride_pick(g):
    """Topla: araç ve içindekiler çantaya döner, sığmayanlar yere bırakılır (takılı vagonlar rayda kalır)."""
    o = ride_obj(g)
    if o is None:
        return
    g.open_chest = None
    g.stop_ride()
    p = g.player
    rest = {}
    for s in o["data"].get("items") or []:
        if s:
            left = g.inventory.add_slot(list(s)) if len(s) > 2 else g.inventory.add(s[0], s[1])
            if left and len(s) > 2:
                g.world.spawn_drop(list(s), p.x, p.y, delay=0.6)
            elif left:
                rest[s[0]] = rest.get(s[0], 0) + left
    o["data"]["items"] = []
    if g.inventory.add(o["kind"], 1):
        rest[o["kind"]] = rest.get(o["kind"], 0) + 1
    if rest:
        g.drop_items(rest, p.x, p.y)
        g.msg("Çantan doldu; sığmayanlar yere bırakıldı.", 2.5)
    g.world.remove_object(o)
    g.msg("%s toplandı." % ITEMS[o["kind"]]["name"], 2)
    g.sound("pickup")


def install(Game):
    from .. import world as W
    W.STORAGE[CART] = CART_SLOTS
    ITEMS[CART]["desc"] = "Raya koy, eylem düğmesiyle bin. 16 yuvalık deposu Çanta düğmesiyle açılır."
    ITEMS[WAGON]["desc"] = "25 yuva yük taşır. Raya koy; Maden Arabası'nın arkasına takılır ya da kendisine binilir. " \
                           "Deposu Çanta düğmesiyle açılır."

    _load = Game.from_save.__func__

    def from_save(cls, data):
        g = _load(cls, data)
        n = int(g.options.pop("coins_due", 0) or 0)       # Dünyayı Düzenle > Sikke ekle
        if n > 0 and not g.give({"coin": n}):
            g.drop_items({"coin": n}, g.player.x, g.player.y)
        rv = int(g.options.pop("reveal_due", 0) or 0)     # Harita
        if rv:
            cx, cy = int(g.player.x // TILE) >> 4, int(g.player.y // TILE) >> 4
            g.surface.explored.update((x, y) for x in range(cx - rv, cx + rv + 1) for y in range(cy - rv, cy + rv + 1)
                                      if (x - cx) ** 2 + (y - cy) ** 2 <= rv * rv)
        return g
    Game.from_save = classmethod(from_save)

    _scan = Game._scan_markers

    def _scan_markers(self):
        if self.depth > 0:
            link_exits(self)
        return _scan(self)
    Game._scan_markers = _scan_markers

    _start = Game.start_ride

    def start_ride(self, cart):
        ok = _start(self, cart)
        if ok:
            self.msg("%s: yönü çubukla seç. İnmek için eylem düğmesi, depo için Çanta." % ITEMS[cart["kind"]]["name"], 3)
        return ok
    Game.start_ride = start_ride

    from ..underground import CaveLayer
    _save, _apply = CaveLayer.to_save, CaveLayer.apply_save

    def to_save(self):
        d = _save(self)
        d["linked43"] = sorted(list(c) for c in self.__dict__.get("linked43", ()))
        return d
    CaveLayer.to_save = to_save

    def apply_save(self, data, *a, **kw):
        r = _apply(self, data, *a, **kw)
        self.linked43 = {tuple(c) for c in (data or {}).get("linked43", ())}
        return r
    CaveLayer.apply_save = apply_save
