"""v1.0.0.3.7 (kullanıcı istekleri, 2026-12-23): yapılabilen araçlar.

- Uçan Balon: engellere takılmadan uçar (ağaç, dağ, su, lav dahil her şeyin üstünden geçer). Yakıtla uçar: her
  odun 5 sn, her kömür 20 sn, bir kova sarı sıvı tek seferde 3 dk. Yakıt bitince yavaşça yere iner. 6x6 depo.
- Buz Kızağı: karda, buzda ve karlı biyomlarda hızlı kayar (başka zeminde yavaş). Yakıtsız. 4x4 depo.
- Kano (v1.0.0.3.8'e kadar Bataklık Kanosu): bataklıkta, çamurda ve sazlıkta hızlı gider; açık suda zorlanır, karada
  çok yavaştır. Yakıtsız. 3x3 depo.
- Matkaplı Kazıcı: çevresinde 3 karoya kadar olan kayaları, cevherleri, kaya duvarlarını ve uçurumları deler;
  yalnız kaya ve maden toplar. 5x5 depo.
- Ağaç Biçer: çevresinde 3 karoya kadar olan ağaçları keser; yalnız odun türlerini toplar. 5x5 depo.
  Kazıcı ve Biçer balonla aynı yakıtları kullanır. Kırdıkları şeyden elle kırmakla aynı ürünler çıkar; araç
  toplamadığı ürünleri (yaprak, fidan...) yere bırakır.

Hepsi Çalışma Masası'nda üretilir (2 ametist ile). Kullan ile önündeki boş karoya konur; eylem düğmesiyle binilir,
joystick ile sürülür, yine eylem düğmesiyle inilir (araç olduğu yere iner). Sürerken Çanta düğmesi aracın
penceresini açar: depo, yedek yakıt yuvaları, yakıt durumu, İn ve Aracı Topla. Saf Python: Kivy gerektirmez."""

import math

from ..config import TILE
from .. import config as C
from ..items import ITEMS
from ..equipment import _reg_item, _reg_recipe
from .. import biomes as B
from ..inventory import Inventory

FUEL_SLOTS = 4
WOOD_FUEL = 5.0
COAL_FUEL = 20.0
YELLOW_FUEL = 180.0
BREAK_R = 3                       # karo: Kazıcı ve Biçer çevresindeki bu uzaklığa kadar kırar
BREAK_EVERY = 0.35                # sn: bir hedef

VEH = {
    "veh_balloon": {"name": "Uçan Balon", "fuel": True, "store": 36, "fly": True,
                    "needs": {"cloth": 8, "rope": 4, "wood": 6, "iron_ingot": 2, "amethyst": 2},
                    "desc": "Engellere takılmadan uçar. Yakıt: odun 5 sn, kömür 20 sn, bir kova sarı sıvı 3 dk. "
                            "Yakıt bitince yavaşça iner. 6x6 depo."},
    "veh_sled": {"name": "Buz Kızağı", "fuel": False, "store": 16,
                 "needs": {"wood": 6, "iron_ingot": 2, "leather": 2, "amethyst": 2},
                 "desc": "Karda, buzda ve karlı biyomlarda yürümekten çok daha hızlı kayar; başka zeminde yavaştır. "
                         "Yakıtsız. 4x4 depo."},
    "veh_canoe": {"name": "Kano", "fuel": False, "store": 9,
                  "needs": {"wood": 8, "rope": 4, "leather": 2, "amethyst": 2},
                  "desc": "Bataklıkta, çamurda ve sazlıkta hızlı gider; açık suda zorlanır (orada Sal iyidir), "
                          "karada çok yavaştır. Yakıtsız. 3x3 depo."},
    "veh_drill": {"name": "Matkaplı Kazıcı", "fuel": True, "store": 25, "breaks": "rock",
                  "needs": {"iron_ingot": 10, "wood": 6, "leather": 2, "amethyst": 2},
                  "desc": "Çevresinde 3 karoya kadar olan kayaları, cevherleri, kaya duvarlarını ve uçurumları "
                          "deler; yalnız kaya ve maden toplar. Balonla aynı yakıtlar. 5x5 depo."},
    "veh_harvester": {"name": "Ağaç Biçer", "fuel": True, "store": 25, "breaks": "tree",
                      "needs": {"iron_ingot": 8, "wood": 6, "leather": 2, "amethyst": 2},
                      "desc": "Çevresinde 3 karoya kadar olan ağaçları keser; yalnız odun türlerini toplar. "
                              "Balonla aynı yakıtlar. 5x5 depo."},
}
SNOWY = {B.SNOW, B.ICE, B.PEAK}
SNOW_BIOMES = ("snowy_forest", "snowy_mountains", "tundra")
CANOE_FAST = (B.MARSH, B.MUD)               # v1.0.0.3.8: kano bataklıkta rahat, açık suda zorlanır (sal tersi)
ROCK_TILES = {B.CLIFF, B.MOUNTAIN, B.PEAK, B.CRATER_RIM} | set(B.CAVE_WALLS)   # Kazıcı bunları da deler
ROCK_FLOOR = {B.CLIFF: B.ROCKY, B.MOUNTAIN: B.ROCKY, B.PEAK: B.SNOW, B.CRATER_RIM: B.BASALT}
_DONE = []


def register():
    if _DONE:
        return
    _DONE.append(1)
    from .. import world as W
    for k, v in VEH.items():
        _reg_item(k, {"name": v["name"], "cat": "tool", "stack": 1, "use": "vehicle", "value": 60,
                      "desc": v["desc"] + " Kullan ile önündeki boş karoya koy; eylem düğmesiyle bin ve in."})
        _reg_recipe("veh_" + k[4:], k, v["needs"], "workbench", 8.0)
        W.OBJ_SPECS.setdefault(k, {"hp": 999, "block": False})


def fuel_value(it):
    if not it:
        return 0.0
    if it == "coal":
        return COAL_FUEL
    if it == "heat_crystal":                    # 1.0.0.4.1 Köz Kristali: kömürden 3 kat uzun yanar
        return COAL_FUEL * 3
    if it == "bucket_energy":
        return YELLOW_FUEL
    if it == "wood" or ITEMS.get(it, {}).get("wood"):
        return WOOD_FUEL
    return 0.0


def is_rock_item(it):
    d = ITEMS.get(it, {})
    return bool(it in ("stone", "flint", "coal", "clay") or d.get("ore") or d.get("gem") or d.get("living") or
                it.endswith(("_ore", "_ingot_raw")) or it.startswith("raw_"))


def is_wood_item(it):
    return it == "wood" or bool(ITEMS.get(it, {}).get("wood"))


class VehicleMixin:
    # ------------------------------------------------------------------ durum
    def _veh_init(self, data=None):
        self._veh_drift = False
        self._veh_spot = None
        self.veh = None                          # binilen aracın nesnesi (dünyadan alınır, inince geri konur)
        self._veh_land = 0.0
        self._veh_air = False                     # balon havada mı
        self._veh_brk = 0.0
        self._veh_warn = 0.0
        if data:
            self.veh = {"kind": data["kind"], "data": dict(data.get("data") or {})}
            self._veh_fix(self.veh)
            self._veh_air = bool(data.get("air"))

    def _veh_dump(self):
        return {"kind": self.veh["kind"], "data": self.veh["data"], "air": self._veh_air} if self.veh else None

    @staticmethod
    def _veh_fix(o):
        v = VEH[o["kind"]]
        d = o.setdefault("data", {})
        items = list(d.get("items") or [])
        over = [it for it in items[v["store"]:] if it]
        items = (items + [None] * v["store"])[:v["store"]]
        if over:                                       # v1.0.0.3.8: depo küçüldü (Kano 4x4 → 3x3); fazlası kaybolmaz
            d["over"] = list(d.get("over") or []) + over
        d["items"] = items
        if v["fuel"]:
            fl = list(d.get("fuel") or [])
            d["fuel"] = (fl + [None] * FUEL_SLOTS)[:FUEL_SLOTS]
            d.setdefault("fuel_t", 0.0)
        return o

    def veh_inv(self, o=None):
        o = o or self.veh
        inv = Inventory(VEH[o["kind"]]["store"])
        inv.load_list(o["data"].get("items", []))
        return inv

    def veh_fuel_inv(self, o=None):
        o = o or self.veh
        inv = Inventory(FUEL_SLOTS)
        inv.load_list(o["data"].get("fuel", []))
        return inv

    def veh_store(self, inv=None, fuel=None, o=None):
        o = o or self.veh
        if inv is not None:
            o["data"]["items"] = inv.to_list()
        if fuel is not None:
            o["data"]["fuel"] = fuel.to_list()

    # ------------------------------------------------------------------ yerleştir / bin / in / topla
    def _veh_ground_ok(self, kind, tx, ty):
        w = self.world
        t = w.tile_at(tx, ty)
        if w.obj_at(tx, ty) is not None:
            return False
        if kind == "veh_canoe" and t in (B.WATER, B.MARSH) and t != B.DEEP:
            return True
        return not w.tile_blocked(tx, ty) and t not in (B.WATER, B.DEEP, B.LAVA)

    def place_vehicle(self, slot_idx):
        kind = self.inventory.slots[slot_idx][0]
        tx, ty = self.front_tile()
        if not self._veh_ground_ok(kind, tx, ty):
            self.msg("%s için önündeki boş karoya bak." % VEH[kind]["name"], 2.2)
            return False
        o = self.world.place(kind, tx, ty)
        self._veh_fix(o)
        self.inventory.remove_from_slot(slot_idx, 1)
        self.world.mark_changed(o)
        self.msg("%s kondu. Binmek için eylem düğmesine bas." % VEH[kind]["name"], 3)
        self.sound("build")
        return True

    def board_vehicle(self, obj):
        if self.veh is not None or getattr(self, "boat", None) is not None:
            return False
        if self.mount is not None:
            self.dismount()
        v = VEH[obj["kind"]]
        self.veh = self._veh_fix({"kind": obj["kind"], "data": dict(obj.get("data") or {})})
        p = self.player
        p.x, p.y = (obj["tx"] + 0.5) * TILE, (obj["ty"] + 0.5) * TILE
        self.world.remove_object(obj)
        self._veh_land = 0.0
        self._veh_air = False
        self._veh_drift = False
        over = self.veh["data"].pop("over", None)          # v1.0.0.3.8: küçülen depodan taşan eşyalar çantaya
        if over:
            rest = {}
            for sl in over:
                left = self.inventory.add_slot(list(sl)) if len(sl) > 2 else self.inventory.add(sl[0], sl[1])
                if left:
                    rest[sl[0]] = rest.get(sl[0], 0) + (sl[1] if len(sl) > 2 else left)
            if rest:
                self.drop_items(rest, p.x, p.y)
            self.msg("%s deposu 3x3 oldu; sığmayan eşyalar çantana alındı." % v["name"], 3)
        if v["fuel"] and self.veh["data"]["fuel_t"] <= 0 and not self._veh_refuel():
            self.msg("%s: yakıt yok. Çanta'dan aracın penceresini aç, yakıt yuvasına odun, kömür ya da sarı "
                     "sıvı koy." % v["name"], 4)
        else:
            self.msg("%s'a bindin. İnmek için eylem düğmesi; depo ve yakıt için Çanta." % v["name"], 3.5)
        self.sound("pickup")
        return True

    def _veh_free_tile(self, kind, tx, ty, r=10):
        for rr in range(0, r + 1):
            for dy in range(-rr, rr + 1):
                for dx in range(-rr, rr + 1):
                    if max(abs(dx), abs(dy)) == rr and self._veh_ground_ok(kind, tx + dx, ty + dy):
                        return tx + dx, ty + dy
        return None

    def leave_vehicle(self, quiet=False):
        """Araç olduğu yere iner; o karo uygun değilse en yakın uygun karoya."""
        o = self.veh
        if o is None:
            return True
        p = self.player
        tx, ty = int(p.x // TILE), int(p.y // TILE)
        spot = self._veh_free_tile(o["kind"], tx, ty)
        if spot is None:
            if not quiet:
                self.msg("Burada inecek boş yer yok; biraz ilerle.", 2)
            return False
        ob = self.world.place(o["kind"], spot[0], spot[1])
        ob["data"] = o["data"]
        self.world.mark_changed(ob)
        self.veh = None
        p.x, p.y = (spot[0] + 0.5) * TILE, (spot[1] + 0.5) * TILE
        for dx, dy in ((0, -1), (1, 0), (-1, 0), (0, 1)):
            nx, ny = p.x + dx * TILE, p.y + dy * TILE
            if not self.world.collides(nx, ny, p.radius):
                p.x, p.y = nx, ny
                break
        if not quiet:
            self.msg("%s'dan indin." % VEH[o["kind"]]["name"], 1.8)
        return True

    def pick_up_vehicle(self):
        """Pencereden Aracı Topla: araç çantaya döner; depodaki ve yakıt yuvasındaki eşyalar çantana, sığmayan
        yere bırakılır. Yanmakta olan yakıt kaybolur."""
        o = self.veh
        if o is None:
            return False
        p = self.player
        rest = {}
        for lst in (o["data"].get("items") or [], o["data"].get("fuel") or []):
            for s in lst:
                if s:
                    left = self.inventory.add_slot(list(s)) if len(s) > 2 else self.inventory.add(s[0], s[1])
                    if left:
                        rest[s[0]] = rest.get(s[0], 0) + (s[1] if len(s) > 2 else left)
        if self.inventory.add(o["kind"], 1):
            rest[o["kind"]] = rest.get(o["kind"], 0) + 1
        if rest:
            self.drop_items(rest, p.x, p.y)
            self.msg("Çantan doldu; sığmayanlar yere bırakıldı.", 2.5)
        self.veh = None
        self.msg("%s toplandı." % VEH[o["kind"]]["name"], 2)
        self.sound("pickup")
        return True

    # ------------------------------------------------------------------ yakıt
    def _veh_refuel(self):
        o = self.veh
        fl = o["data"]["fuel"]
        for i, s in enumerate(fl):
            if not s:
                continue
            val = fuel_value(s[0])
            if val <= 0:
                continue
            if s[0] == "bucket_energy":
                fl[i] = ["bucket", 1]                 # kova geri gelir (yakıt yuvasında kalır)
            elif s[1] > 1:
                s[1] -= 1
            else:
                fl[i] = None
            o["data"]["fuel_t"] = o["data"].get("fuel_t", 0.0) + val
            return True
        return False

    def veh_fuel_left(self):
        """Toplam yakıt süresi (sn): yanan + yuvalardaki."""
        o = self.veh
        if o is None or not VEH[o["kind"]]["fuel"]:
            return None
        t = o["data"].get("fuel_t", 0.0)
        for s in o["data"]["fuel"]:
            if s:
                t += fuel_value(s[0]) * (1 if s[0] == "bucket_energy" else s[1])
        return t

    def _veh_burn(self, dt):
        o = self.veh
        d = o["data"]
        if d.get("fuel_t", 0.0) <= 0 and not self._veh_refuel():
            return False
        d["fuel_t"] = max(0.0, d["fuel_t"] - dt)
        if d["fuel_t"] <= 0:
            self._veh_refuel()
        return True

    # ------------------------------------------------------------------ hareket
    def _veh_speed(self, tile):
        k = self.veh["kind"]
        if k == "veh_balloon":
            return 1.7
        if k == "veh_sled":
            p = self.player
            snowy = tile in SNOWY or self.world.biome_at(int(p.x // TILE), int(p.y // TILE)) in SNOW_BIOMES
            return 2.4 if snowy else 0.75
        if k == "veh_canoe":
            if tile in CANOE_FAST:
                return 1.9
            return 0.6 if tile == B.WATER else 0.45
        return 1.05

    def _veh_collides(self, px, py, r):
        k = self.veh["kind"]
        w = self.world
        if k == "veh_balloon":
            return False
        for ty in range(int((py - r) // TILE), int((py + r - 0.001) // TILE) + 1):
            for tx in range(int((px - r) // TILE), int((px + r - 0.001) // TILE) + 1):
                t = w.tile_at(tx, ty)
                ob = w.obj_at(tx, ty)
                if ob is not None and w.obj_blocks(ob):
                    return True
                if k == "veh_canoe" and t in (B.WATER, B.MARSH):
                    continue
                if t in (B.WATER, B.DEEP, B.LAVA) or w.tile_blocked(tx, ty):
                    return True
        return False

    def _veh_move(self, dt, mx, my):
        p = self.player
        o = self.veh
        v = VEH[o["kind"]]
        mag = math.hypot(mx, my)
        if o["kind"] == "veh_balloon" and not self._veh_air:
            p.moving = False
            if mag >= 0.12 and self._veh_warn <= 0:
                self._veh_warn = 3.0
                self.msg("Balon yerde: uçmak için Çanta'dan yakıt koy.", 2.5)
            return
        if mag < 0.12 or (self._veh_land > 0 and not self.__dict__.get("_veh_drift")):
            p.moving = False
            self.running = False
            return
        if v["fuel"] and o["kind"] != "veh_balloon" and not self._veh_burn(dt):
            p.moving = False
            if self._veh_warn <= 0:
                self._veh_warn = 3.0
                self.msg("%s: yakıt bitti. Çanta'dan yakıt koy." % v["name"], 2.5)
            return
        if mag > 1.0:
            mx /= mag
            my /= mag
        tile = self.world.tile_at(int(p.x // TILE), int(p.y // TILE))
        self.running = bool(getattr(self, "_run_req", False))
        speed = C.PLAYER_SPEED * self._veh_speed(tile) * (1.25 if self.running else 1.0)
        nx = p.x + mx * speed * dt
        if not self._veh_collides(nx, p.y, p.radius):
            p.x = nx
        ny = p.y + my * speed * dt
        if not self._veh_collides(p.x, ny, p.radius):
            p.y = ny
        if abs(mx) > abs(my):
            p.dir = "right" if mx > 0 else "left"
        else:
            p.dir = "up" if my > 0 else "down"
        from ..game_state import DIRS
        p.facing = DIRS[p.dir]
        p.moving = True
        p.anim += dt * 8 * min(1.0, mag)

    def veh_flying(self):
        return self.veh is not None and self.veh["kind"] == "veh_balloon" and self._veh_air

    def _veh_drift_to_land(self, dt):
        """Yakıtsız balon suyun üstündeyken en yakın uygun karaya doğru yavaşça süzülür."""
        p = self.player
        tx, ty = int(p.x // TILE), int(p.y // TILE)
        spot = self.__dict__.get("_veh_spot")
        if spot is None or not self._veh_ground_ok("veh_balloon", *spot):
            spot = self._veh_free_tile("veh_balloon", tx, ty, r=40)
            self._veh_spot = spot
        if spot is None:
            return
        dx, dy = (spot[0] + 0.5) * TILE - p.x, (spot[1] + 0.5) * TILE - p.y
        L = math.hypot(dx, dy) or 1.0
        step = min(L, C.PLAYER_SPEED * 0.9 * dt)
        p.x += dx / L * step
        p.y += dy / L * step

    # ------------------------------------------------------------------ her kare
    def vehicles_tick(self, dt):
        o = self.veh
        self._veh_warn = max(0.0, self._veh_warn - dt)
        if o is None:
            return
        v = VEH[o["kind"]]
        if o["kind"] == "veh_balloon":
            if not self._veh_air:                          # yerde: yakıt varsa havalanır
                if self._veh_burn(dt):
                    self._veh_air = True
                    self.msg("Balon havalandı.", 1.5)
                return
            if self._veh_land > 0:                         # yakıt bitti: yavaşça iner
                if self._veh_drift and not self.player.moving:
                    self._veh_drift_to_land(dt)
                self._veh_land -= dt
                if self._veh_land <= 0:
                    self._veh_land = 0.0
                    if not self.leave_vehicle(quiet=True):
                        # v1.0.0.3.8: suyun (derin su dahil) ya da lavın üstünde: inecek kara bulana kadar balon
                        # sürülebilir; joystick yoksa en yakın karaya kendiliğinden süzülür
                        self._veh_land = 0.5
                        self._veh_drift = True
                        if self._veh_warn <= 0:
                            self._veh_warn = 4.0
                            self.msg("Balonun yakıtı bitti; inecek kara arıyor. Karaya doğru sür ya da yakıt koy.", 3)
                        if self._veh_refuel():
                            self._veh_land = 0.0
                            self._veh_drift = False
                            self.msg("Balon yeniden yükseldi.", 1.5)
                    else:
                        self._veh_air = False
                        self._veh_drift = False
                        self.msg("Balonun yakıtı bitti; balon yavaşça yere indi.", 3)
                return
            if not self._veh_burn(dt):
                self._veh_land = 2.5
                self.msg("Balonun yakıtı bitti, iniyor...", 2.5)
            return
        if v.get("breaks"):
            self._veh_brk -= dt
            if self._veh_brk <= 0:
                self._veh_brk = BREAK_EVERY
                tgt = self._veh_target(v["breaks"])
                if tgt is not None:
                    if self._veh_burn(BREAK_EVERY * 0.5):
                        if tgt["kind"] == "_tile":
                            self._veh_break_tile(tgt["tx"], tgt["ty"])
                        else:
                            self._veh_break(tgt, v["breaks"])
                    elif self._veh_warn <= 0:
                        self._veh_warn = 3.0
                        self.msg("%s: yakıt bitti. Çanta'dan yakıt koy." % v["name"], 2.5)

    # ------------------------------------------------------------------ kırma (Kazıcı / Biçer)
    def _veh_kind_of(self, obj):
        from ..nature import NATURE
        k = obj["kind"]
        spec = NATURE.get(k)
        if spec:
            t = spec.get("type")
            if t == "tree":
                return "tree"
            if t in ("rock", "ore", "living"):
                return "rock"
            return None
        if k == "tree":
            return "tree"
        if k in ("rock", "boulder", "meteor_rock"):
            return "rock"
        try:
            from ..ores import KIND_ORE
            if k in KIND_ORE:
                return "rock"
        except ImportError:
            pass
        return None

    def _veh_target(self, what):
        p = self.player
        w = self.world
        tx0, ty0 = int(p.x // TILE), int(p.y // TILE)
        best = None
        for dy in range(-BREAK_R, BREAK_R + 1):
            for dx in range(-BREAK_R, BREAK_R + 1):
                d2 = dx * dx + dy * dy
                if d2 > BREAK_R * BREAK_R + 1:
                    continue
                ob = w.obj_at(tx0 + dx, ty0 + dy)
                if ob is not None and self._veh_kind_of(ob) == what and (best is None or d2 < best[0]):
                    best = (d2, ob)
                elif ob is None and what == "rock" and w.tile_at(tx0 + dx, ty0 + dy) in ROCK_TILES and \
                        (best is None or d2 < best[0]):
                    best = (d2, {"kind": "_tile", "tx": tx0 + dx, "ty": ty0 + dy})   # v1.0.0.3.8: kaya duvarı, uçurum
        return best[1] if best else None

    def _veh_break_tile(self, tx, ty):
        """Kazıcı kaya duvarını / uçurumu / dağı deler: karo yürünebilir kaya zemine döner, taş depoya gider."""
        w = self.world
        t = w.tile_at(tx, ty)
        under = getattr(self, "depth", 0) > 0
        w.set_tile(tx, ty, B.CAVE_FLOOR if (under or t in B.CAVE_WALLS) else ROCK_FLOOR.get(t, B.ROCKY))
        got = {"stone": 3}
        if self.rng.random() < 0.25:
            got["flint"] = 1
        inv = self.veh_inv()
        rest = {}
        for i, n in got.items():
            left = inv.add(i, n)
            if left:
                rest[i] = left
        self.veh_store(inv)
        if rest:
            self.drop_items(rest, (tx + 0.5) * TILE, (ty + 0.5) * TILE)
        self.fx("dust", (tx + 0.5) * TILE, (ty + 0.5) * TILE, 0.4) if hasattr(self, "fx") else None
        self.floater(self.player.x, self.player.y + 30, "+%d Taş" % got["stone"])
        self.sound("mine") if hasattr(self, "sound") else None

    def _veh_break(self, obj, what):
        """Elle kırmakla aynı yol: nesnenin kendi etkileşimi çalışır, ama alet ve dayanıklılık aranmaz; düşen
        ürünler aracın deposuna gider (aracın toplamadıkları yere)."""
        got = {}

        def hit(o, *a, **kw):
            o["hp"] = 0
            self.world.mark_changed(o)
            return True

        def drop(items, x=None, y=None, *a, **kw):
            for i, n in (items or {}).items():
                if n > 0:
                    got[i] = got.get(i, 0) + n
            return True
        saved = {}
        for nm, fn in (("_hit_resource", hit), ("drop_items", drop), ("give", lambda it, *a, **kw: drop(it)),
                       ("pickaxe_tier", lambda: 99), ("_demolish_tool", lambda: None),
                       ("msg", lambda *a, **kw: None)):
            saved[nm] = self.__dict__.get(nm)
            setattr(self, nm, fn)
        st = self.health.stamina
        try:
            self._interact_object(obj)
        finally:
            for nm, old in saved.items():
                if old is None:
                    self.__dict__.pop(nm, None)
                else:
                    setattr(self, nm, old)
            self.health.stamina = st
        keep = is_rock_item if what == "rock" else is_wood_item
        inv = self.veh_inv()
        rest = {}
        for i, n in got.items():
            if keep(i):
                left = inv.add(i, n)
                if left:
                    rest[i] = left
            else:
                rest[i] = n
        self.veh_store(inv)
        if rest:
            cx, cy = (obj["tx"] + 0.5) * TILE, (obj["ty"] + 0.5) * TILE
            self.drop_items(rest, cx, cy)
            if any(keep(i) for i in rest) and self._veh_warn <= 0:
                self._veh_warn = 3.0
                self.msg("%s deposu dolu; ürünler yere düştü." % VEH[self.veh["kind"]]["name"], 2.5)
        if got:
            self.floater(self.player.x, self.player.y + 30,
                         "  ".join("+%d %s" % (n, ITEMS[i]["name"]) for i, n in got.items() if keep(i)) or "")

    # ------------------------------------------------------------------ yakıt yuvası işlemleri (pencere)
    def veh_put_fuel(self, inv_idx):
        s = self.inventory.slots[inv_idx]
        if not s or fuel_value(s[0]) <= 0:
            self.msg("Yakıt olarak odun, kömür ya da bir kova sarı sıvı konur.", 2.2)
            return False
        fl = self.veh_fuel_inv()
        if s[0] == "bucket_energy":
            for i, f in enumerate(fl.slots):
                if f is None:
                    fl.slots[i] = ["bucket_energy", 1]
                    self.inventory.remove_from_slot(inv_idx, 1)
                    self.veh_store(fuel=fl)
                    return True
            self.msg("Yakıt yuvaları dolu.", 1.5)
            return False
        if self.inventory.transfer_slot_to(inv_idx, fl) == 0 and self.inventory.slots[inv_idx]:
            self.msg("Yakıt yuvaları dolu.", 1.5)
        self.veh_store(fuel=fl)
        return True

    def veh_take_fuel(self, idx):
        fl = self.veh_fuel_inv()
        if fl.transfer_slot_to(idx, self.inventory) == 0 and fl.slots[idx]:
            self.msg("Envanter dolu.", 1.5)
        self.veh_store(fuel=fl)


def install(Game):
    for name, val in VehicleMixin.__dict__.items():
        if not name.startswith("__"):
            setattr(Game, name, val)
    orig_init, orig_update = Game.__init__, Game.update
    orig_move, orig_interact = Game._move_player, Game.interact
    orig_iobj, orig_ctx = Game._interact_object, Game.context_action
    orig_use = Game.use_selected
    orig_lava = Game._lava_check if hasattr(Game, "_lava_check") else None
    orig_liq = Game.liquid_here if hasattr(Game, "liquid_here") else None
    orig_dump = Game.v1037_dump
    orig_i37 = Game._init_v1037

    def __init__(self, *a, **kw):
        orig_init(self, *a, **kw)
        if not hasattr(self, "veh"):
            self._veh_init(None)

    def _init_v1037(self, data=None):
        orig_i37(self, data)
        self._veh_init((data or {}).get("vehicle"))

    def v1037_dump(self):
        d = orig_dump(self)
        d["vehicle"] = self._veh_dump()
        return d

    def update(self, dt, mx=0.0, my=0.0, run=False):
        orig_update(self, dt, mx, my, run)
        if not self.dead and getattr(self, "veh", None) is not None:
            self.vehicles_tick(min(dt, 0.1))

    def _move_player(self, dt, mx, my):
        if getattr(self, "veh", None) is not None:
            return self._veh_move(dt, mx, my)
        return orig_move(self, dt, mx, my)

    def interact(self):
        if getattr(self, "veh", None) is not None and not self.dead:
            p = self.player
            if p.action_cd > 0:
                return
            p.action_cd = 0.4
            self.leave_vehicle()
            return
        return orig_interact(self)

    def _interact_object(self, obj):
        if obj["kind"] in VEH and "msg" not in self.__dict__:
            self.board_vehicle(obj)
            return
        return orig_iobj(self, obj)

    def context_action(self):
        if getattr(self, "veh", None) is not None:
            return "interact"
        o = self.find_target_object() if self.player is not None else None
        if o is not None and o["kind"] in VEH:
            return "interact"
        return orig_ctx(self)

    def use_selected(self):
        if getattr(self, "veh", None) is not None:
            return                                   # araçtayken eldeki eşya kullanılmaz (pencere Çanta'da)
        it = self.selected_item()
        if it and ITEMS.get(it, {}).get("use") == "vehicle" and not self.fishing:
            return self.place_vehicle(self.hotbar_index)
        return orig_use(self)

    def _lava_check(self, dt):
        if getattr(self, "veh", None) is not None and self.veh_flying():
            return
        if orig_lava:
            return orig_lava(self, dt)

    def liquid_here(self):
        if getattr(self, "veh", None) is not None:
            return None                              # araçtayken sıvıya batılmaz
        return orig_liq(self) if orig_liq else None

    Game.__init__ = __init__
    Game._init_v1037 = _init_v1037
    Game.v1037_dump = v1037_dump
    Game.update = update
    Game._move_player = _move_player
    Game.interact = interact
    Game._interact_object = _interact_object
    Game.context_action = context_action
    Game.use_selected = use_selected
    if orig_lava:
        Game._lava_check = _lava_check
    if orig_liq:
        Game.liquid_here = liquid_here
