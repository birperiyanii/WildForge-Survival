"""1.0.0.4.1 yük taşıma (kullanıcı: "Derin madenlere inmek için asansör, vinç, raylı taşıma ve yük platformları
kurulabilir. Büyük miktarda cevher taşımayı kolaylaştırır." · onay: "Böyle olsun").

* Yük Platformu: 36 yuva. Yükü keşfedilmiş katlar arasında tek başına ya da oyuncuyla birlikte taşır; varışta aynı
  noktaya bir platform kendiliğinden kurulur (asansördeki gibi). Sığmayan yük geldiği yerde kalır.
* Yük Vagonu: 25 yuva, yalnız raya konur. Maden arabası kalkarken arkasındaki vagonlar takılır (en çok 3); önüne çıkan
  vagon da arkaya takılır. Geri dönünce araba öbür uca geçer.
* Vagon ile platform yan yanaysa yük tek düğmeyle aktarılır.
* Çok oyunculuda misafir de arabaya binip vagon çeker (sync41). Saf Python."""

import math

from ..config import TILE
from ..items import ITEMS

PLATFORM, WAGON = "cargo_platform", "cargo_wagon"
SLOTS = {PLATFORM: 36, WAGON: 25}
MAX_CARS = 3
LINK_R = 2                              # vagon ile platform arası en çok karo
DIRS4 = ((1, 0), (-1, 0), (0, 1), (0, -1))


def register():
    from .. import world as W
    from ..equipment import _reg_item, _reg_recipe
    if PLATFORM in ITEMS:
        return
    _reg_item(PLATFORM, {"name": "Yük Platformu", "cat": "placeable", "stack": 2, "place": PLATFORM, "sub": "transport",
                         "value": 60, "desc": "36 yuvalık yükü maden katmanları arasında indirir ve çıkarır. Vardığı "
                                              "katmanda kendi platformunu kurar."})
    _reg_item(WAGON, {"name": "Yük Vagonu", "cat": "placeable", "stack": 2, "place": WAGON, "sub": "transport",
                      "value": 40, "desc": "25 yuva yük taşır. Raya koy; Maden Arabası kalkınca arkasına takılır."})
    _reg_recipe(PLATFORM, PLATFORM, {"wood": 14, "rope": 4, "iron_ingot": 4, "stone": 6}, "workbench", 6.0)
    _reg_recipe(WAGON, WAGON, {"wood": 10, "iron_ingot": 3, "stone": 2}, "workbench", 6.0)
    W.OBJ_SPECS[PLATFORM] = {"hp": 20, "block": True}
    W.OBJ_SPECS[WAGON] = {"hp": 12, "block": False}
    W.STRUCTURES.update((PLATFORM, WAGON))
    W.STORAGE.update(SLOTS)
    from .. import creative
    creative.VEHICLES.add(WAGON)


def is_ore(it):
    """Tek düğmeyle yüklenen madenler: cevherler, taşlar, külçeler, değerli taşlar, kristaller."""
    from ..v1037.vehicles37 import is_rock_item
    d = ITEMS.get(it, {})
    if d.get("cat") in ("tool", "weapon", "armor", "accessory", "placeable", "potion", "ammo"):
        return False
    return is_rock_item(it) or "ingot" in it or it in ("crystal_shard", "starstone", "meteor_fragment", "salt", "sulfur",
                                                       "polished_obsidian", "ancient_coin")


def load_frac(obj):
    """Doluluk 0..1 (yuva sayısına göre)."""
    items = (obj.get("data") or {}).get("items") or ()
    return sum(1 for s in items if s) / float(SLOTS.get(obj["kind"], 1))


def pour(src, dst):
    """src envanterindeki her şeyi dst'ye aktarır; sığmayan kalır. Dönüş: aktarılan adet."""
    before = sum(s[1] for s in src.slots if s)
    for i, s in enumerate(src.slots):
        if s:
            src.transfer_slot_to(i, dst)
    return before - sum(s[1] for s in src.slots if s)


def install(Game):
    from .. import underground_play as UP
    from .. import world as W
    register()
    World = W.World
    _can = World.can_place

    def can_place(self, kind, tx, ty):
        if kind == WAGON:
            return _can(self, "minecart", tx, ty)
        return _can(self, kind, tx, ty)
    World.can_place = can_place

    _lvl = Game.placement_level_ok

    def placement_level_ok(self, kind, tx, ty):
        return True if kind == WAGON else _lvl(self, kind, tx, ty)
    Game.placement_level_ok = placement_level_ok

    # ================================================================ doldurma ve aktarma
    def cargo_load(self, obj):
        """Çantadaki bütün madenleri yükler (seçili alet ve eşyalar kalır)."""
        inv = self.chest_inventory(obj)
        n = 0
        for i, s in enumerate(self.inventory.slots):
            if s and is_ore(s[0]):
                n += self.inventory.transfer_slot_to(i, inv)
        if n:
            self.store_chest(obj, inv)
            self.sound("pickup")
        self.msg("%d maden yüklendi." % n if n else "Çantanda yüklenecek maden yok ya da depo dolu.", 1.8)
        return n
    Game.cargo_load = cargo_load

    def cargo_link(self, obj):
        """Yük aktarılabilecek yakındaki öbür taşıyıcı (vagon ↔ platform) ya da None."""
        want = WAGON if obj["kind"] == PLATFORM else PLATFORM
        best = None
        for y in range(obj["ty"] - LINK_R, obj["ty"] + LINK_R + 1):
            for x in range(obj["tx"] - LINK_R, obj["tx"] + LINK_R + 1):
                o = self.world.obj_at(x, y)
                if o is not None and o["kind"] == want:
                    d = (load_frac(o) == 0, abs(x - obj["tx"]) + abs(y - obj["ty"]))
                    if best is None or d < best[0]:
                        best = (d, o)
        return best[1] if best else None
    Game.cargo_link = cargo_link

    def cargo_move(self, obj):
        """Vagonun yükü platforma geçer (pencere hangisinden açılırsa açılsın)."""
        o = self.cargo_link(obj)
        if o is None:
            return 0
        wag, plat = (obj, o) if obj["kind"] == WAGON else (o, obj)
        if load_frac(wag) == 0 and load_frac(plat) > 0:          # boş vagon: platformdan vagona yüklenir
            wag, plat = plat, wag
        a, b = self.chest_inventory(wag), self.chest_inventory(plat)
        n = pour(a, b)
        if n:
            self.store_chest(wag, a)
            self.store_chest(plat, b)
            self.sound("cart")
        self.msg("%d parça %s aktarıldı." % (n, "platforma" if plat["kind"] == PLATFORM else "vagona") if n else
                 "Aktarılacak yük ya da boş yer yok.", 1.8)
        return n
    Game.cargo_move = cargo_move

    # ================================================================ platform
    def _dest(self, obj, d):
        """Varış platformu: varsa o, yoksa kurulur. Dönüş: (platform, uyarı)."""
        tx, ty = obj["tx"], obj["ty"]
        dst = self.get_layer(d) if d > 0 else self.surface
        dst.ensure_chunks((tx + 0.5) * TILE, (ty + 0.5) * TILE, 1, 3, budget=99)
        o = dst.obj_at(tx, ty)
        if o is not None and o["kind"] == PLATFORM:
            return dst, o, ""
        if o is not None and (o["kind"] in UP.PORTALS or not o["id"].startswith("g:") or o["kind"].startswith("v_")):
            return dst, None, "O katmanda platformun yeri dolu."
        if d > 0:
            dst.carve_landing(tx, ty, 2)
            o = dst.obj_at(tx, ty)
        elif dst.tile_blocked(tx, ty):
            from ..biomes import WATER, DEEP, LAVA
            if dst.tile_at(tx, ty) in (WATER, DEEP, LAVA):
                return dst, None, "Yüzeyde platformun yeri su."
            from ..biomes import ROCKY
            dst.set_tile(tx, ty, ROCKY)
        if o is not None:
            dst.remove_object(o)
        o = dst.place(PLATFORM, tx, ty)
        return dst, o, ""

    def cargo_send(self, obj, d, ride=False):
        """Yükü d katına gönderir; ride ise oyuncu da gider."""
        if obj is None or obj.get("kind") != PLATFORM or self.dead:
            return False
        d, src = int(d), self.depth
        if d == src:
            self.msg("Platform zaten bu katmanda.", 2)
            return False
        if d not in self.elevator_floors():
            self.msg("Bu katmana henüz inmedin: önce bir mağara yoluyla keşfet.", 3)
            return False
        if not ride and load_frac(obj) == 0:
            self.msg("Platform boş: önce yük koy.", 2)
            return False
        dst, o, why = _dest(self, obj, d)
        if o is None:
            self.msg(why, 2.5)
            return False
        a, b = self.chest_inventory(obj), self.chest_inventory(o)
        n = pour(a, b)
        left = sum(s[1] for s in a.slots if s)
        if n:
            obj["data"]["items"] = a.to_list()
            self.world.mark_changed(obj)
            o["data"]["items"] = b.to_list()
            dst.mark_changed(o)
        where = "yüzeye" if d == 0 else "%d. katmana" % d
        self.open_chest = None
        if ride:
            self.change_depth(d, obj["tx"], obj["ty"], portal=PLATFORM)
        self.sound("cart")
        self.player.action_cd = max(self.player.action_cd, 0.5)
        if n:
            self.msg("%d parça yük %s %s.%s" % (n, where, "indi" if d > src else "çıktı",
                                               " %d parça sığmadı." % left if left else ""), 3)
        elif left:
            self.msg("Varıştaki platform dolu: yük yerinde kaldı.", 3)
        return True
    Game.cargo_send = cargo_send

    # ================================================================ vagonlu maden arabası
    def _chain(self, cart, ahead=None):
        """Arabaya bitişik vagon dizisi (gidiş yönündeki hariç), en çok MAX_CARS."""
        w = self.world
        out, seen = [], {(cart["tx"], cart["ty"])}
        x, y = cart["tx"], cart["ty"]
        while len(out) < MAX_CARS:
            nxt = None
            for dx, dy in DIRS4:
                c = (x + dx, y + dy)
                if c in seen or (not out and ahead == (dx, dy)) or not w.is_rail(*c):
                    continue
                o = w.obj_at(*c)
                if o is not None and o["kind"] == WAGON and not self.cart_busy41(o["id"]):
                    nxt = o
                    break
            if nxt is None:
                break
            out.append(nxt["id"])
            x, y = nxt["tx"], nxt["ty"]
            seen.add((x, y))
        return out

    def cart_busy41(self, oid):
        """Bu araba ya da vagon başka bir oyuncunun yolculuğunda mı?"""
        cur = self._cur_actor
        for a in self.all_actors():
            if a is cur:
                continue
            r = self.actor_state(a, "ride")
            if r and (r.get("oid") == oid or oid in (r.get("cars") or ())):
                return True
        return False
    Game.cart_busy41 = cart_busy41

    _start = Game.start_ride

    def start_ride(self, cart):
        if self.cart_busy41(cart["id"]):
            self.msg("Bu arabada başka biri var.", 1.8)
            return False
        if not _start(self, cart):
            return False
        # raydaki durak levhaları: üstünden araba geçince yerleri kaybolmasın
        w = self.world
        self.ride["cars"] = []
        self.ride["trk"] = {"%d:%d" % (o["tx"], o["ty"]): o["id"] for o in w.objects.values()     # 1.0.0.4.3
                            if o["kind"] in ("rail_boost", "rail_switch")}
        self.ride["stops"] = {"%d:%d" % (o["tx"], o["ty"]): o["id"] for o in w.objects.values() if o["kind"] == "rail_stop"}
        self.player.action_cd = max(self.player.action_cd, 0.35)
        return True
    Game.start_ride = start_ride

    def _put(self, o, x, y):
        w = self.world
        old = (o["tx"], o["ty"])
        w.move_object(o, x, y)
        sid = self.ride.get("stops", {}).get("%d:%d" % old) or self.ride.get("trk", {}).get("%d:%d" % old)
        if sid and old != (x, y) and old not in w.tile_obj and sid in w.objects:
            w.tile_obj[old] = sid

    def _others(self, x, y, own):
        """Önündeki rayda duran, bu katara ait olmayan araba ya da vagon."""
        o = self.world.obj_at(x, y)
        return o if o is not None and o["kind"] in ("minecart", WAGON) and o["id"] not in own else None

    def _swap_ends(self, cart, cars):
        """Araba katarın öbür ucuna geçer (geri dönüş): karolar aynı kalır, sıra ters döner."""
        w = self.world
        objs = [cart] + [w.objects[c] for c in cars]
        tiles = [(o["tx"], o["ty"]) for o in objs]
        for o in objs:
            if w.tile_obj.get((o["tx"], o["ty"])) == o["id"]:
                del w.tile_obj[(o["tx"], o["ty"])]
        for o, (x, y) in zip(objs, tiles[::-1]):
            o["tx"], o["ty"] = x, y
            w.tile_obj[(x, y)] = o["id"]
            w.mark_changed(o)
        r = self.ride
        r["tx"], r["ty"] = cart["tx"], cart["ty"]

    def _update_ride(self, dt, mx, my):
        r = self.ride
        w = self.world
        cart = w.objects.get(r["oid"])
        if cart is None:
            self.ride = None
            return
        cars = r["cars"] = [c for c in r.get("cars", []) if c in w.objects]
        want = None
        if math.hypot(mx, my) > 0.4:
            want = (1 if mx > 0 else -1, 0) if abs(mx) > abs(my) else (0, 1 if my > 0 else -1)

        def depart(d):
            """d yönüne kalkış: vagonlar takılır, öndeki vagon arkaya alınır. False: yol kapalı."""
            x, y = r["tx"] + d[0], r["ty"] + d[1]
            o = w.obj_at(x, y)
            if o is not None and o["id"] in cars:                    # geri dönüş: araba öbür uca geçer
                _swap_ends(self, cart, cars)
                x, y = r["tx"] + d[0], r["ty"] + d[1]
                back = w.objects[cars[0]]
                if (x, y) == (back["tx"], back["ty"]) or not w.is_rail(x, y):
                    b = (back["tx"] - r["tx"], back["ty"] - r["ty"])      # dönemeçte: çıkan tek yola sap
                    opts = [q for q in DIRS4 if q != b and w.is_rail(r["tx"] + q[0], r["ty"] + q[1])]
                    if not opts:
                        return None
                    d = opts[0]
                    x, y = r["tx"] + d[0], r["ty"] + d[1]
            if not cars:
                cars.extend(_chain(self, cart, d))
                if cars:
                    self.msg("%d vagon takıldı." % len(cars), 1.6)
            return d if clear(d) else None

        def clear(d):
            """Önündeki karo boş mu; duran vagon varsa arkaya takılır."""
            x, y = r["tx"] + d[0], r["ty"] + d[1]
            o = _others(self, x, y, [cart["id"]] + cars)
            if o is None:
                return True
            if o["kind"] == WAGON and len(cars) < MAX_CARS and not self.cart_busy41(o["id"]):
                last = w.objects[cars[-1]] if cars else cart
                lx, ly = last["tx"], last["ty"]
                r["hook"] = o["id"]                                   # adım atılınca boşalan karoya geçer
                r["hook_at"] = (lx, ly)
                return True
            if self.play_time - r.get("warn", -9) > 2.5:
                r["warn"] = self.play_time
                self.msg("Raydaki %s yolu kapatıyor." % ("araba" if o["kind"] == "minecart" else "vagon"), 2)
            return False

        def step(d):
            """Bir karo ilerle: araba öne, her vagon öndekinin boşalttığı karoya."""
            px, py = r["tx"], r["ty"]
            hook = r.pop("hook", None)
            r.pop("hook_at", None)
            ho = w.objects.get(hook) if hook else None
            if ho is not None and w.tile_obj.get((ho["tx"], ho["ty"])) == hook:
                del w.tile_obj[(ho["tx"], ho["ty"])]
            r["tx"], r["ty"] = px + d[0], py + d[1]
            _put(self, cart, r["tx"], r["ty"])
            for c in cars:
                o = w.objects[c]
                nx, ny = px, py
                px, py = o["tx"], o["ty"]
                _put(self, o, nx, ny)
                w.mark_changed(o)
            w.mark_changed(cart)
            if ho is not None:
                ho["tx"], ho["ty"] = px, py
                w.tile_obj[(px, py)] = hook
                w.mark_changed(ho)
                cars.append(hook)
                self.msg("Vagon arabaya takıldı.", 1.6)
                self.sound("cart")
        if r["dir"] is None:
            if want and w.is_rail(r["tx"] + want[0], r["ty"] + want[1]):
                d = depart(want)
                if d is not None:
                    r["dir"] = d
                    r["t"] = 0.0
                    self.sound("cart")
        else:
            k = 1.0 - 0.08 * len(cars)                                # yüklü katar biraz ağır gider
            if r.get("boost", 0) > 0:
                k *= 2.0
            r["t"] += UP.RIDE_SPEED * k * dt / TILE * self.rail_slope(r)
            while r["t"] >= 1.0 and r["dir"] is not None:
                r["t"] -= 1.0
                step(r["dir"])
                r["boost"] = max(0, r.get("boost", 0) - 1)
                trk = w.objects.get(r.get("trk", {}).get("%d:%d" % (r["tx"], r["ty"])))
                turn = None
                if trk is not None and trk["kind"] == "rail_boost" and (not trk["data"].get("wired") or trk["data"].get("sig")):
                    r["boost"] = 5
                    self.sound("cart")
                elif trk is not None and trk["kind"] == "rail_switch":
                    turn = {"right": (1, 0), "left": (-1, 0), "up": (0, 1), "down": (0, -1)}[trk["data"].get("d", "right")]
                back = (-r["dir"][0], -r["dir"][1])
                opts = self._rail_options(r["tx"], r["ty"], back)
                if "%d:%d" % (r["tx"], r["ty"]) in r.get("stops", {}) or not opts:
                    r["dir"] = None                                   # durak ya da rayın sonu
                    r["t"] = 0.0
                    break
                nd = turn if turn in opts else want if want in opts else (r["dir"] if r["dir"] in opts else (opts[0] if len(opts) == 1 else None))
                if nd is None or not clear(nd):                       # kavşak: oyuncu yön seçsin
                    r["dir"] = None
                    r["t"] = 0.0
                    break
                r["dir"] = nd
        d = r["dir"] or (0, 0)
        p = self.player
        p.x = (r["tx"] + 0.5 + d[0] * r["t"]) * TILE
        p.y = (r["ty"] + 0.5 + d[1] * r["t"]) * TILE
        p.moving = False
        if r["dir"]:
            p.dir = {(1, 0): "right", (-1, 0): "left", (0, 1): "up", (0, -1): "down"}[r["dir"]]
    Game._update_ride = _update_ride

    def wagon_offset41(self, oid):
        """Çizim: hareket eden katarda vagonun karosundan kayması (piksel)."""
        r = self.ride
        if not r or not r.get("dir") or oid not in (r.get("cars") or ()):
            return 0.0, 0.0
        w = self.world
        i = r["cars"].index(oid)
        o = w.objects.get(oid)
        f = w.objects.get(r["cars"][i - 1]) if i else None
        fx, fy = (f["tx"], f["ty"]) if f else (r["tx"], r["ty"])
        if o is None:
            return 0.0, 0.0
        return (fx - o["tx"]) * r["t"] * TILE, (fy - o["ty"]) * r["t"] * TILE
    Game.wagon_offset41 = wagon_offset41
