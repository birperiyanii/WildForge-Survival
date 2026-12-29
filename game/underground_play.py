"""v0.2.0: yeraltının oyun mantığı (Game'e karışım olarak eklenir).

Katmanlar arası geçiş, madencilik, duvar kazma, sandıklar, gizli odalar, gaz/çökme/buz
tehlikeleri, taşınan ışık, maden arabası ve harita işaretleri."""

import math

from . import config as C
from .biomes import MOUNTAIN, CLIFF, PEAK, ROCKY, SNOW
from .biomes import (CAVE_WALLS, CAVE_FLOOR, DIRT_FLOOR, ANCIENT_FLOOR, SECRET_WALL, GAS_FLOOR, CRACKED, RUBBLE, WATER, DEEP, DEEP_FLOOR, CRYSTAL_FLOOR, MYCEL)
from .config import TILE
from .items import ITEMS
from .nature import NATURE
from .ores import ORES, KIND_ORE
from .recipes import RECIPES
from .underground import CaveLayer, DEPTH_NAMES, MAX_DEPTH, loot_for
SURFACE_ROCK = {MOUNTAIN: (ROCKY, 12), CLIFF: (ROCKY, 14), PEAK: (SNOW, 12)}   # karo -> (açılan zemin, can)

PORTALS = ("cave_entrance", "mine_entrance", "cave_hole", "cave_up")
RIDE_SPEED = 230.0
DIRS4 = ((1, 0), (-1, 0), (0, 1), (0, -1))


class UndergroundMixin:
    # ================================================================ kurulum ve kayıt
    def _init_underground(self, data=None):
        data = data or {}
        self.surface = self.world
        self.layers = {0: self.world}
        self._layer_saves = {int(k): v for k, v in data.get("layers", {}).items()}
        self.depth = 0
        self.unlocked = set(data.get("unlocked", []))
        self.map_markers = [dict(m) for m in data.get("map_markers", []) if "layer" in m]
        self.active_marker = next((m for m in self.map_markers if m.get("active")), None)
        self.ride = None
        self._slide = [0.0, 0.0]
        self._gas_t = 0.0
        self._collapse = {}
        self._flood = {}
        self._wall_hp = {}
        self._drip_t = 6.0
        self.layer_changed = False
        d = int(data.get("depth", 0))
        if 0 < d <= MAX_DEPTH:
            p = self.player
            self.world = self.get_layer(d)
            self.depth = d
            self.world.ensure_chunks(p.x, p.y, C.CHUNK_LOAD_R, C.CHUNK_KEEP_R, budget=99)

    def get_layer(self, d):
        if d not in self.layers:
            saved = self._layer_saves.pop(d, None)
            layer = CaveLayer(self.seed, d, self.surface, saved=saved)
            if saved:
                layer.apply_save(saved)
            self.layers[d] = layer
        return self.layers[d]

    def underground_dump(self):
        layers = {str(d): s for d, s in self._layer_saves.items()}
        for d, layer in self.layers.items():
            if d > 0:
                layers[str(d)] = layer.to_save()
        return {"depth": self.depth, "layers": layers, "unlocked": sorted(self.unlocked),
                "map_markers": self.map_markers}

    @property
    def depth_name(self):
        return DEPTH_NAMES[self.depth]

    # ================================================================ katman geçişi
    def change_depth(self, new_d, tx, ty, portal=None):
        """(tx, ty) noktasından new_d katmanına geçer; varış yeri açılır, dönüş geçidi bulunur."""
        new_d = max(0, min(MAX_DEPTH, int(new_d)))
        old = self.depth
        if new_d == old:
            return False
        if self.ride:
            self.stop_ride()
        dst = self.get_layer(new_d) if new_d > 0 else self.surface
        p = self.player
        px, py = (tx + 0.5) * TILE, (ty + 0.5) * TILE
        dst.ensure_chunks(px, py, C.CHUNK_LOAD_R, C.CHUNK_KEEP_R, budget=99)
        if portal in ("elevator", "crane", "cargo_platform"):   # v0.5.1 asansör / v1.0.0.3.5 vinç: varışta da aynısı kurulur
            if new_d > 0:
                dst.carve_landing(tx, ty, 2)
            o = dst.obj_at(tx, ty)
            if not (o and o["kind"] == portal):
                if o and o["kind"] not in ("cave_entrance", "mine_entrance", "cave_hole", "cave_up"):
                    dst.remove_object(o)
                    o = None
                if o is None:
                    from .biomes import GRASS as _G
                    if dst.tile_blocked(tx, ty) and new_d == 0:
                        dst.set_tile(tx, ty, _G)
                    dst.place(portal, tx, ty)
        elif new_d > 0:
            dst.carve_landing(tx, ty, 2)
            back = "cave_up" if new_d > old else "cave_hole"
            o = dst.obj_at(tx, ty)
            if not (o and o["kind"] == back):
                if o:
                    dst.remove_object(o)
                dst.place(back, tx, ty)         # aynı geçitten dönüş
        spot = self._free_spot(dst, tx, ty)
        actor = getattr(self, "_cur_actor", None)
        registry = getattr(self, "layer_runtimes", None)
        old_manager = self.animals
        old_animals = list(old_manager.animals)
        if registry is not None and actor is not None:
            old_manager.animals = [animal for animal in old_animals if not animal.pet]
            # The live Game depth is authoritative here. Some long single-player
            # sessions can leave the actor's runtime pointer stale after a save/load.
            registry.get(old).capture_from(self)
            runtime = registry.bind(actor, new_d)
            runtime.bind_to(self)
        else:
            self.world = dst
            self.depth = new_d
            self.animals.animals = []
            self.animals.carcasses = []
            self.animals.populate()
            self.active_npcs = []
        p.x, p.y = spot
        if registry is not None:
            self.animals.animals.extend(self.pets_on_layer_change(old_animals, new_d))
        self.quest_event("depth", new_d)
        self.layer_changed = True
        self._slide = [0.0, 0.0]
        self.open_chest = None
        self.update_status()
        self._portal_t = self.play_time
        p.action_cd = 0.8
        if new_d > 0:
            self.msg("%d. katman: %s" % (new_d, DEPTH_NAMES[new_d]), 3.5)
            if self._journal_mark("depths", str(new_d), "Yeni derinlik: %d. katman (%s)" % (new_d, DEPTH_NAMES[new_d])):
                pass
        else:
            self.msg("Yüzeye çıktın.", 2.5)
        self.sound("cave" if new_d > 0 else "place")
        return True

    # ================================================================ v0.5.1 asansör
    def elevator_floors(self):
        """Asansörün gidebileceği katmanlar: yüzey + keşfedilmiş (açılmış) katmanlar."""
        out = [0]
        for d in range(1, MAX_DEPTH + 1):
            if d in getattr(self, "layers", {}) or d in getattr(self, "_layer_saves", {}) or \
                    d in getattr(self, "unlocked", set()):
                out.append(d)
        return out

    def use_elevator(self, obj, d):
        """Asansörle d katmanına gider (yalnızca keşfedilmiş katmanlar)."""
        if obj is None or obj.get("kind") != "elevator":
            return False
        if d not in self.elevator_floors():
            self.msg("Bu katmana henüz inmedin: önce bir mağara yoluyla keşfet.", 3)
            return False
        if d == self.depth:
            self.msg("Zaten bu katmandasın.", 2)
            return False
        return self.change_depth(d, obj["tx"], obj["ty"], portal="elevator")

    def _free_spot(self, w, tx, ty):
        r = self.player.radius
        for rad in range(1, 5):
            for dx, dy in ((0, -1), (0, 1), (1, 0), (-1, 0), (1, -1), (-1, -1), (1, 1), (-1, 1)):
                x, y = (tx + dx * rad + 0.5) * TILE, (ty + dy * rad + 0.5) * TILE
                if not w.collides(x, y, r) and w.tile_at(tx + dx * rad, ty + dy * rad) not in (GAS_FLOOR, CRACKED):
                    return x, y
        return (tx + 0.5) * TILE, (ty - 0.5) * TILE

    def _interact_portal(self, obj):
        k = obj["kind"]
        if self.play_time - getattr(self, "_portal_t", -99.0) < 1.5:
            return                        # basılı tutulan düğme katmanlar arasında gidip gelmesin
        if k == "cave_up":
            target = self.depth - 1
        elif k in ("cave_entrance", "mine_entrance"):
            target = 1
        else:
            target = self.depth + 1
        if target > MAX_DEPTH:
            self.msg("Daha derine inilemiyor.", 2)
            return
        self.change_depth(target, obj["tx"], obj["ty"])

    # ================================================================ madencilik
    def _interact_ore(self, obj, cx, cy):
        ore = KIND_ORE[obj["kind"]]
        o = ORES[ore]
        need = o.get("tier", 1)
        if self.pickaxe_tier() < need:               # v1.0.0.3.4: kazma seviyesi
            from game.ores import TIER_NAMES
            t = self.current_tool()
            if t and ITEMS[t[0]].get("tool") == "pickaxe":
                self.msg("%s için en az %s gerekli." % (o["name"], TIER_NAMES[need]), 2.2)
                self.player.action_cd = 0.5
                return
        if self._hit_resource(obj, "pickaxe", False, "Cevheri çıkarmak için kazma gerekli."):
            self.burst(cx, cy, (0.75, 0.7, 0.6), 4)
            self.sound("mine")
            if obj["hp"] <= 0:
                self.pollute("mine", obj["tx"], obj["ty"])
                lo, hi = o["drop"]
                if obj["data"].get("big"):                 # v1.0.0.3.8: büyük cevher 3 kat verir
                    lo, hi = lo * 3, hi * 3
                from .v1037.fixes import gem_drop          # v1.0.0.3.7: değerli taşlar ham düşer
                self.drop_items({gem_drop(ore): self.rng.randint(lo, hi)}, cx, cy)
                if self.rng.random() < 0.5:
                    self.drop_items({"stone": 1}, cx, cy)
                self.world.remove_object(obj)        # damar tükendi (kayda geçer)
                if o["regrow"]:
                    self.world.schedule(self.play_time, o["regrow"], obj["id"], "respawn")
                self.sound("crumble")
                if o["rarity"] in ("Destansı", "Efsanevi"):
                    self.journal_event("Nadir cevher bulundu: %s" % o["name"])
                    self.add_marker(o["name"], "ore", obj["tx"], obj["ty"])

    def pickaxe_tier(self):
        t = self.current_tool()
        if t and t[2] and ITEMS[t[0]].get("tool") == "pickaxe":
            return ITEMS[t[0]].get("mine_tier", 1)
        return 0

    def dig_wall(self, tx, ty):
        """Kazma ile kaya duvarı / moloz / çatlak duvar kazılır → geçit açılır."""
        w = self.world
        t = w.tile_at(tx, ty)
        if self.depth == 0 and t in SURFACE_ROCK:         # v1.0.0.3.5: yüzeydeki dağ/uçurum blokları da kazılır
            return self._dig_surface_rock(tx, ty, t)
        if self.depth == 0 or t not in CAVE_WALLS:
            return False
        power, slot = self._tool_power("pickaxe")
        if slot is None:
            self.msg("Kaya duvarı kazmak için kazma gerekli.", 1.8)
            self.player.action_cd = 0.5
            return True
        hp = self._wall_hp.get((tx, ty), {RUBBLE: 4, SECRET_WALL: 6}.get(t, 9)) - power
        self.health.spend(3.0)
        self._wear(slot)
        cx, cy = (tx + 0.5) * TILE, (ty + 0.5) * TILE
        self.burst(cx, cy, (0.55, 0.5, 0.45), 4)
        self.sound("mine")
        if hp > 0:
            self._wall_hp[(tx, ty)] = hp
            return True
        self._wall_hp.pop((tx, ty), None)
        floor = ANCIENT_FLOOR if t == SECRET_WALL else (DIRT_FLOOR if self.depth == 1 else CAVE_FLOOR)
        w.set_tile(tx, ty, floor)
        self.drop_items({"stone": 1}, cx, cy)
        self.sound("crumble")
        self.layer_changed = True
        self._flood_check(tx, ty)                      # v1.0.0 su baskını
        if t == SECRET_WALL:
            self.journal_event("Gizli oda bulundu (%d. katman)" % self.depth)
            self.msg("Duvarın ardında gizli bir oda var!", 3.5)
            self.add_marker("Gizli oda", "secret", tx, ty)
        return True

    def _dig_surface_rock(self, tx, ty, t):
        """Yüzeyde blok gibi duran Dağ, Uçurum ve Karlı Zirve karoları kazmayla kırılır, yerine yürünebilir
        zemin (kayalık / kar) açılır ve taş düşer. Elle kırılmaz."""
        w = self.world
        power, slot = self._tool_power("pickaxe")
        if slot is None:
            self.msg("Bu kaya bloğunu kırmak için kazma gerekli.", 1.8)
            self.player.action_cd = 0.5
            return True
        hp = self._wall_hp.get((tx, ty), SURFACE_ROCK[t][1]) - power
        self.health.spend(3.0)
        self._wear(slot)
        cx, cy = (tx + 0.5) * TILE, (ty + 0.5) * TILE
        self.burst(cx, cy, (0.6, 0.58, 0.55), 4)
        self.sound("mine")
        if hasattr(self, "pollute"):
            self.pollute("mine", tx, ty, 0.5)
        if hp > 0:
            self._wall_hp[(tx, ty)] = hp
            return True
        self._wall_hp.pop((tx, ty), None)
        w.set_tile(tx, ty, SURFACE_ROCK[t][0])
        self.drop_items({"stone": 2}, cx, cy)
        self.sound("crumble")
        self.fx("dust", cx, cy, 1.0) if hasattr(self, "fx") else None
        return True

    def _front_wall(self):
        tx, ty = self.front_tile()
        return tx, ty

    # ================================================================ sandık / kasa
    def _open_container(self, obj):
        data = obj["data"]
        if not data.get("loot_done"):
            items = [None] * 12
            loot = loot_for(self.depth or 1, self.rng, 3 + self.depth // 2)
            for i, (it, n) in enumerate(loot.items()):
                if i < 12 and it in ITEMS:
                    items[i] = [it, n] + ([ITEMS[it]["durability"]] if ITEMS[it].get("durability") else [])
            from .v1043.enchant import chest_gear
            chest_gear(items, self.depth or 1, self.rng)               # 1.0.0.4.3: büyülü ya da lanetli eşya
            data["items"] = items
            data["loot_done"] = True
            self.world.mark_changed(obj)
            self.journal_event("Terk edilmiş sandık bulundu (%s)" % (DEPTH_NAMES[self.depth]))
            self.add_marker("Sandık", "chest", obj["tx"], obj["ty"])
        self.open_chest = obj
        self.sound("open")

    def _break_crate(self, obj, cx, cy):
        obj["hp"] -= 1
        self.hit_fx[obj["id"]] = 0.15
        self.world.mark_changed(obj)
        self.sound("chop")
        if obj["hp"] <= 0:
            apoc = obj.get("data", {}).get("apoc") or (self.rules.get("apocalypse") and not self.depth)
            self.drop_items(loot_for(3 if apoc else (self.depth or 1), self.rng, 4 if apoc else 2), cx, cy)
            self.world.remove_object(obj)
            self.msg("Ganimet sandığını açtın!" if apoc else "Eski maden deposunu açtın.", 2)

    # ================================================================ gizli tarifler
    def use_scroll(self, slot_idx):
        hidden = [r for r in RECIPES if r.get("hidden") and not r.get("boss") and r["id"] not in self.unlocked]
        if not hidden:
            self.msg("Bu parşömendeki tarifi zaten biliyorsun.", 2)
            return False
        low = min(r.get("tier", 0) for r in hidden)          # önce erken aşama tarifler öğrenilir
        hidden = [r for r in hidden if r.get("tier", 0) == low]
        r = hidden[self.rng.randrange(len(hidden))]
        self.unlocked.add(r["id"])
        self.inventory.remove_from_slot(slot_idx, 1)
        self.msg("Yeni tarif öğrendin: %s" % ITEMS[r["out"]]["name"], 3.5)
        self.journal_event("Gizli tarif öğrenildi: %s" % ITEMS[r["out"]]["name"])
        self.sound("craft")
        return True

    # ================================================================ ışık
    def player_light(self):
        """Oyuncunun taşıdığı ışığın yarıçapı (elde meşale/fener varsa büyür)."""
        t = self.current_tool()
        if t and t[2] and ITEMS[t[0]].get("light"):
            return ITEMS[t[0]]["light"]
        return 75.0 if self.depth > 0 else 70.0

    def _burn_light(self, dt):
        t = self.current_tool()
        if not (t and t[2] and ITEMS[t[0]].get("burn")):
            return
        if self.darkness() < 0.3:
            return
        self._burn_acc = getattr(self, "_burn_acc", 0.0) + dt
        if self._burn_acc >= 1.0:
            self._burn_acc -= 1.0
            if not self.rules["creative"]:
                self._wear(t[1])

    # ================================================================ tehlikeler
    def _update_underground(self, dt):
        self._burn_light(dt)
        if self.depth == 0:
            return
        p = self.player
        w = self.world
        tx, ty = int(p.x // TILE), int(p.y // TILE)
        tile = w.tile_at(tx, ty)
        needs = self.rules["needs"]
        # --- gaz cebi: uzun kalırsan zehirlenirsin
        if tile == GAS_FLOOR and needs:
            self._gas_t += dt
            self.health.add_contamination(1.5 * dt * self.rules.get("hazard_mult", 1.0))
            if "gas" not in self._warned:
                self._warned.add("gas")
                self.msg("Zehirli gaz! Burada uzun kalma.", 3)
                self.sound("gas")
            if self._gas_t > 5.0 / max(0.3, self.rules.get("hazard_mult", 1.0)) and not self.health.has("poison"):
                self.health.add("poison")
                self.msg("Gazdan zehirlendin!", 3)
        else:
            self._gas_t = max(0.0, self._gas_t - dt * 2)
            if tile != GAS_FLOOR:
                self._warned.discard("gas")
        # --- çatlak zemin: kısa bir uyarıdan sonra çöker (yalnız çatlak karolar)
        if tile == CRACKED and (tx, ty) not in self._collapse:
            self._collapse[(tx, ty)] = 1.8
            self.msg("Tavan çatırdıyor! Hemen uzaklaş!", 2.5)
            self.sound("rumble")
        for key in list(self._collapse):
            self._collapse[key] -= dt
            if self._collapse[key] <= 0:
                del self._collapse[key]
                self._collapse_at(*key)
        # --- v1.0.0 su baskını: uyarıdan sonra açılan delikten su yayılır
        fl = self.__dict__.setdefault("_flood", {})
        for key in list(fl):
            fl[key] -= dt
            if fl[key] <= 0:
                del fl[key]
                self._flood_at(*key)
        # --- yeraltı sesleri
        self._drip_t -= dt
        if self._drip_t <= 0:
            self._drip_t = self.rng.uniform(6.0, 14.0)
            self.sound("drip")

    def _flood_check(self, tx, ty):
        """Yeraltı gölünün yanındaki duvar kazılırsa su sızar: önce uyarı, 3,5 sn sonra su yayılır."""
        if self.depth < 2:
            return
        w = self.world
        near = any(w.tile_at(x, y) in (WATER, DEEP) for y in range(ty - 2, ty + 3) for x in range(tx - 2, tx + 3)
                   if (x, y) != (tx, ty))
        if not near or (tx, ty) in self.__dict__.setdefault("_flood", {}):
            return
        self._flood[(tx, ty)] = 3.5
        self.msg("Duvardan su sızıyor! Su baskını geliyor, geri çekil.", 3)
        self.sound("drip")
        self.burst((tx + 0.5) * TILE, (ty + 0.5) * TILE, (0.35, 0.55, 0.95), 6)

    def _flood_at(self, cx, cy):
        w = self.world
        floors = (CAVE_FLOOR, DIRT_FLOOR, DEEP_FLOOR, ANCIENT_FLOOR, CRYSTAL_FLOOR, MYCEL)
        p = self.player
        ptx, pty = int(p.x // TILE), int(p.y // TILE)
        seen, todo, n = {(cx, cy)}, [(cx, cy)], 0
        while todo and n < 9:
            x, y = todo.pop(0)
            if w.tile_at(x, y) in floors and abs(x - ptx) + abs(y - pty) > 1 and w.obj_at(x, y) is None:
                w.set_tile(x, y, WATER)
                n += 1
            for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if (nx, ny) not in seen and w.tile_at(nx, ny) in floors + (WATER,):
                    seen.add((nx, ny))
                    todo.append((nx, ny))
        self.layer_changed = True
        if n:
            self.msg("Su baskını! Geçidin bir kısmı suyla doldu.", 3)
            self.sound("splash")

    def _collapse_at(self, cx, cy):
        w = self.world
        hit = False
        p = self.player
        for y in range(cy - 1, cy + 2):
            for x in range(cx - 1, cx + 2):
                if w.tile_at(x, y) == CRACKED:
                    w.set_tile(x, y, RUBBLE)
                    if int(p.x // TILE) == x and int(p.y // TILE) == y:
                        hit = True
        self.layer_changed = True
        self.sound("crumble")
        self.burst((cx + 0.5) * TILE, (cy + 0.5) * TILE, (0.5, 0.45, 0.4), 10)
        if hit or w.collides(p.x, p.y, p.radius):
            if self.rules["needs"]:
                p.damage(14 * self.rules.get("hazard_mult", 1.0), "Mağara çökmesi")
                self.health.add("bruise")
            p.x, p.y = self._free_spot(w, int(p.x // TILE), int(p.y // TILE))
        self.msg("Mağara çöktü! Geçit molozla kapandı (kazma ile açılabilir).", 3)

    # ================================================================ buz
    def _move_on_ice(self, dt, mx, my):
        """Kaygan buz: hız yavaş değişir, bırakınca kayarsın."""
        p = self.player
        mag = math.hypot(mx, my)
        if mag > 1:
            mx, my = mx / mag, my / mag
        if mag < 0.12:
            mx = my = 0.0
        speed = C.PLAYER_SPEED * self.health.effects["speed"]
        k = min(1.0, dt * 2.2)
        self._slide[0] += (mx * speed - self._slide[0]) * k
        self._slide[1] += (my * speed - self._slide[1]) * k
        vx, vy = self._slide
        nx = p.x + vx * dt
        if not self.world.collides(nx, p.y, p.radius):
            p.x = nx
        else:
            self._slide[0] = 0.0
        ny = p.y + vy * dt
        if not self.world.collides(p.x, ny, p.radius):
            p.y = ny
        else:
            self._slide[1] = 0.0
        moving = abs(vx) + abs(vy) > 5
        p.moving = moving
        if mag >= 0.12:
            if abs(mx) > abs(my):
                p.dir = "right" if mx > 0 else "left"
            else:
                p.dir = "up" if my > 0 else "down"
            p.facing = {"up": (0, 1), "down": (0, -1), "left": (-1, 0), "right": (1, 0)}[p.dir]
        if moving:
            p.anim += dt * 6
        self.running = False

    # ================================================================ maden arabası
    def start_ride(self, cart):
        w = self.world
        if not w.is_rail(cart["tx"], cart["ty"]):
            self.msg("Araba rayın üstünde olmalı.", 2)
            return False
        self.ride = {"oid": cart["id"], "tx": cart["tx"], "ty": cart["ty"], "dir": None, "t": 0.0}
        p = self.player
        p.x, p.y = (cart["tx"] + 0.5) * TILE, (cart["ty"] + 0.5) * TILE
        self.msg("Arabaya bindin. Joystick ile yön seç, Vur/Topla ile in.", 3)
        self.sound("cart")
        return True

    def stop_ride(self):
        r = self.ride
        if not r:
            return
        w = self.world
        cart = w.objects.get(r["oid"])
        tx, ty = r["tx"], r["ty"]
        if cart is not None and (cart["tx"], cart["ty"]) != (tx, ty):
            w.move_object(cart, tx, ty)
        self.ride = None
        p = self.player
        p.x, p.y = self._free_spot(w, tx, ty)
        p.action_cd = 0.4
        self.msg("Arabadan indin.", 1.5)

    def _rail_options(self, tx, ty, back):
        w = self.world
        return [d for d in DIRS4 if d != back and w.is_rail(tx + d[0], ty + d[1])]

    def _update_ride(self, dt, mx, my):
        r = self.ride
        w = self.world
        cart = w.objects.get(r["oid"])
        if cart is None:
            self.ride = None
            return
        want = None
        if math.hypot(mx, my) > 0.4:
            want = (1 if mx > 0 else -1, 0) if abs(mx) > abs(my) else (0, 1 if my > 0 else -1)
        if r["dir"] is None:
            if want and w.is_rail(r["tx"] + want[0], r["ty"] + want[1]):
                r["dir"] = want
                r["t"] = 0.0
                self.sound("cart")
        else:
            r["t"] += RIDE_SPEED * dt / TILE * self.rail_slope(r)      # v1.0.0.3.6: yokuşta yavaş, inişte hızlı
            while r["t"] >= 1.0 and r["dir"] is not None:
                r["t"] -= 1.0
                r["tx"] += r["dir"][0]
                r["ty"] += r["dir"][1]
                w.move_object(cart, r["tx"], r["ty"])
                stop = w.obj_at(r["tx"], r["ty"])
                back = (-r["dir"][0], -r["dir"][1])
                opts = self._rail_options(r["tx"], r["ty"], back)
                if stop is not None and stop["kind"] == "rail_stop" or not opts:
                    r["dir"] = None            # durak ya da rayın sonu
                    r["t"] = 0.0
                    break
                if want in opts:
                    r["dir"] = want
                elif r["dir"] in opts:
                    pass                       # düz devam
                elif len(opts) == 1:
                    r["dir"] = opts[0]         # dönüş noktası
                else:
                    r["dir"] = None            # kavşak: oyuncu yön seçsin
                    r["t"] = 0.0
                    break
        d = r["dir"] or (0, 0)
        p = self.player
        p.x = (r["tx"] + 0.5 + d[0] * r["t"]) * TILE
        p.y = (r["ty"] + 0.5 + d[1] * r["t"]) * TILE
        p.moving = False
        if r["dir"]:
            p.dir = {(1, 0): "right", (-1, 0): "left", (0, 1): "up", (0, -1): "down"}[r["dir"]]

    # ================================================================ harita işaretleri
    def add_marker(self, label, kind, tx, ty, layer=None):
        layer = self.depth if layer is None else layer
        for m in self.map_markers:
            if m["layer"] == layer and m["kind"] == kind and abs(m["tx"] - tx) <= 2 and abs(m["ty"] - ty) <= 2:
                return False
        self.map_markers.append({"layer": layer, "kind": kind, "tx": int(tx), "ty": int(ty), "label": label})
        return True

    def add_custom_marker(self):
        p = self.player
        n = sum(1 for m in self.map_markers if m["kind"] == "custom") + 1
        if any(a.connected for a in getattr(self, "guests", {}).values()):      # v1.0.0: ortak işaret
            self.share_marker(int(p.x // TILE), int(p.y // TILE), self.depth, "İşaret %d" % n, "Host")
            self.msg("Ortak işaret bırakıldı (arkadaşın da görür).", 1.5)
            return
        self.add_marker("İşaret %d" % n, "custom", int(p.x // TILE), int(p.y // TILE))
        self.msg("Haritaya işaret bırakıldı.", 1.5)

    def _scan_markers(self):
        """Yakındaki geçitleri haritaya otomatik işaretler."""
        p = self.player
        w = self.world
        ptx, pty = int(p.x // TILE), int(p.y // TILE)
        for y in range(pty - 7, pty + 8):
            for x in range(ptx - 10, ptx + 11):
                o = w.obj_at(x, y)
                if o and o["kind"] in PORTALS:
                    self.add_marker(NATURE[o["kind"]]["name"], o["kind"], o["tx"], o["ty"])   # 2×2: sahibin karosu
