"""Oyunun tüm durumu ve kuralları. Kivy'ye bağlı değildir; testlerde doğrudan
kullanılabilir. Arayüz yalnızca bu sınıfı okur ve komut gönderir."""

import math
import random

from . import config as C
from .guard import safe
from .config import TILE
from .entities import Player, AnimalManager, SPECS
from .ecosystem import hunted_dump, hunted_load
from .health import Health
from .biomes import WORLD_SETTINGS, BIOMES, TILE_INFO, MARSH, WATER, DEEP, ICE, LAVA
from .modes import MODES, rules_for
from .inventory import Inventory
from .items import ITEMS, name as item_name, is_consumable, tool_base
from .recipes import RECIPES, RECIPE_BY_ID, STATIONS, MAX_QUEUE
from .mods import validate_world_mods, recipes_for_world, item_data
from .world import World, OBJ_SPECS, REGROW, STRUCTURES, STORAGE, BUSH_KINDS
from .nature import NATURE
from .underground_play import UndergroundMixin
from .equipment import new_meta, RARITY
from .combat import CombatMixin
from .bosses import BossMixin
from .actors import ActorMixin
from . import items_v040 as _items_v040     # noqa: F401  (v0.4.0 eşya/tarif kaydı)
from .pets import PetMixin
from .village_life import VillageMixin
from . import items_v050 as _items_v050     # noqa: F401  (v0.5.0 eşya/tarif kaydı)
from .seasons import SeasonMixin
from .farming import FarmMixin, FARM_ANIMALS
from .creative import CreativeMixin
from .petgear import PetGearMixin
from .character import CharacterMixin
from .coop import CoopMixin
from .wildfire import WildfireMixin, TntMixin
from .skills import SkillMixin
from .v110 import CombatV110, post_install as _v110_post_install      # v1.1.0 savaş, savunma ve büyü
from . import woods as _woods                 # noqa: F401  (v1.0.0 biyoma göre odun türleri)
from .fishing import FishingMixin
from .archaeology import ExploreMixin, DISPLAYS
from .progress import ProgressMixin
from .transport import TransportMixin
from .v1035 import V1035Mixin              # v1.0.0.3.5: v1.0.0 Final / v1.0.1 sistemleri


STRUCT_HITS = {"wood_wall": 3, "wood_floor": 2, "wood_door": 3, "stone_wall": 6, "chest": 3, "campfire": 2}
HOTBAR = 9            # v0.3.2: 9 yuvalı hızlı erişim çubuğu
INV_SIZE = HOTBAR + 54  # 1.0.0.4.3 (kullanıcı): 6×9 envanter; eski kayıttaki eşyalar aynı yuvada kalır


def parse_seed(seed):
    """Boş -> rastgele; sayı -> kendisi; metin -> deterministik sayı."""
    if seed is None or (isinstance(seed, str) and not seed.strip()):
        return random.randrange(1, 2 ** 31 - 1)
    if isinstance(seed, int):
        return seed
    s = str(seed).strip()[:64]                     # v0.6.0: geçersiz/uzun girişler güvenli biçimde işlenir
    if s.lstrip("-").isdigit():
        return abs(int(s)) % (2 ** 31 - 1) or 1
    import zlib
    return zlib.crc32(s.encode("utf-8")) & 0x7FFFFFFF
BUILD_RANGE = 4.5 * TILE
COOK_STATIONS = ("campfire", "cooking_pot", "stove", "oven", "ember_grill")   # v0.5.0 PDF yemek sesleri
BUILD_PIECES = ["wood_floor", "wood_wall", "wood_door", "wood_roof", "bed", "table", "chair",
                "shelf", "chest", "lamp", "campfire", "workbench", "wood_fence", "feeder", "water_trough", "pet_bed"]
DIRS = {"up": (0, 1), "down": (0, -1), "left": (-1, 0), "right": (1, 0)}


class Game(ActorMixin, CombatV110, CombatMixin, BossMixin, UndergroundMixin, PetMixin, VillageMixin, SeasonMixin, FarmMixin,
           FishingMixin, ExploreMixin, ProgressMixin, TransportMixin, CreativeMixin, PetGearMixin, CoopMixin, WildfireMixin, TntMixin,
           CharacterMixin, SkillMixin, V1035Mixin):
    def __init__(self, seed=None, mode="infinite", name=None, options=None, mods=None):
        self.seed = parse_seed(seed)
        self.mode = mode if mode in MODES else "infinite"
        self.options = dict(options or {})
        self.options.setdefault("diseases", "none")            # 1.0.0.4.3: yeni dünyada hastalık ve yara kapalı (kayıt kendi ayarını yükler)
        self._set_mods(mods)
        self.rules = rules_for(self.mode, self.options)
        self.world_name = name or "Dünya %d" % (self.seed % 10000)
        self.rng = random.Random(self.seed ^ 0x5EED)
        self.world = World(self.seed, scarcity=self.rules["scarcity"],
                           opts=dict(self.options, _sefer=self.mode == "sefer", _easy=self.mode == "easy", _farm=self.mode == "farm", _apocalypse=self.rules.get("apocalypse", False) or
                                     bool(self.options.get("gen_apocalypse"))))
        import time as _t
        self.world_info = {"id": "%08x-%d" % (self.seed, int(_t.time())), "created": _t.strftime("%Y-%m-%d %H:%M"),
                           "settings": dict(WORLD_SETTINGS)}
        sx, sy = self.world.spawn_px
        self.player = Player(sx, sy)
        self.inventory = Inventory(INV_SIZE)
        self.hotbar_index = 0
        self.time = C.START_TIME
        self.day = 1
        self.play_time = 0.0
        self.animals = AnimalManager(self)
        self.animals.populate()
        self.messages = []          # [metin, kalan süre]
        self.floaters = []          # [x, y, metin, kalan süre]
        self.particles = []         # [x, y, vx, vy, ömür, renk]
        self.hit_fx = {}            # nesne id -> sarsılma süresi
        self.fx_anims = []          # kare animasyonlu efektler: [tür, x, y, geçen süre, ölçek]
        self.dead = False
        self.death_cause = ""
        self.open_chest = None
        self.interact_held = False
        self._warned = set()
        self.sounds = []
        self._regrow_t = 0.0
        self.craft_queue = []       # [tarif id, kalan süre]
        self.open_craft = False
        self._init_v004()
        self.health = Health(self)
        self._init_beta()
        self._init_underground()
        self._init_combat()
        self._init_bosses()
        self._init_actors()
        self.saved_guests = {}
        self._init_villages()
        self._init_pets()
        self._init_layer_runtimes()
        from .tutorial import Tutorial
        self.tutorial = Tutorial()
        self.deep_sleep = {"used": 0, "on": False, "idle": 0.0}       # v1.0.0.3.4 derin uyku
        self.fishing = None
        self._init_v050()
        from .modes import START_KITS                # v0.5.1 dünya özelleştirmesi: başlangıç seti ve sikke
        kit = START_KITS.get(self.options.get("start_kit"))
        if kit:
            self.give(dict(kit))
        c = int(self.options.get("start_coins", 0) or 0)
        if c > 0:
            self.give({"coin": c})
        from .modes import START_TIMES
        if self.options.get("start_time") in START_TIMES:
            self.time = START_TIMES[self.options["start_time"]]
        rv = {"near": 4, "wide": 10}.get(self.options.get("map_reveal"))     # v1.0.0 başlangıç haritası
        if rv:
            cx, cy = int(self.player.x // TILE) >> 4, int(self.player.y // TILE) >> 4
            self.world.explored.update((x, y) for x in range(cx - rv, cx + rv + 1)
                                       for y in range(cy - rv, cy + rv + 1) if (x - cx) ** 2 + (y - cy) ** 2 <= rv * rv)

    def _set_mods(self, raw, off=()):
        """off: 1.0.0.4.3, bu dünyada kapatılan modlar: eşyaları adıyla durur, tarifleri ve canlıları gelmez."""
        self.mods = validate_world_mods(raw)
        self.mods_off = {m for m in (off or ()) if m in self.mods}
        # Mod eşya kimlikleri ad alanlıdır; farklı modlar veya eski kayıtlarla çakışmaz.
        for mod_id, manifest in self.mods.items():
            for definition in manifest.get("items", ()):
                item_id = "%s:%s" % (mod_id, definition["id"])
                ITEMS[item_id] = item_data(mod_id, definition)      # aynı modun yeni sürümü eskisinin yerini alır
        self.recipes = list(RECIPES)
        self.recipe_by_id = dict(RECIPE_BY_ID)
        for recipe in recipes_for_world(self.active_mods()):
            if recipe["id"] in self.recipe_by_id:
                raise ValueError("Mod tarif kimliği çakışıyor")
            self.recipes.append(recipe)
            self.recipe_by_id[recipe["id"]] = recipe
        self._apply_mod_kinds()

    def active_mods(self):
        return {k: m for k, m in self.mods.items() if k not in self.mods_off}

    def _apply_mod_kinds(self):
        """v1.0.0.3.4: canlı / boss / NPC / davranış modları. Canlılar oyundaki bir temel türden türetilir
        (yapay zekâ ve çizim ondan gelir; can, hız ve hasar çarpanla değişir) ve seçilen biyomlarda doğar."""
        import copy
        from .entities import SPECS
        self.mod_fauna = {}
        self.mod_npcs = []
        self.mod_behavior = {}
        for mod_id, manifest in self.mods.items():
            kind = manifest.get("kind", "content")
            on = mod_id not in self.mods_off            # kapalı modun doğmuş canlıları kalır, yenisi gelmez
            for c in manifest.get("creatures", ()):
                boss = kind == "boss" or bool(c.get("boss"))
                key = "%s:%s" % (mod_id, c["id"])
                spec = copy.deepcopy(SPECS[c["base"]])
                spec["name"] = c["name"]
                spec["hp"] = max(1, round(spec["hp"] * c["hp"] * (5 if boss else 1)))
                for sk in ("speed", "run"):
                    if sk in spec:
                        spec[sk] = spec[sk] * c["speed"]
                if "damage" in spec:
                    spec["damage"] = spec["damage"] * c["damage"] * (2 if boss else 1)
                spec["sprite"] = c["base"]
                spec["mod"] = mod_id
                if c.get("drops"):
                    spec["drops"] = dict(c["drops"])
                if c.get("size") or boss:
                    spec["mod_size"] = c.get("size") or 1.5
                if boss:
                    spec["mod_boss"] = True
                    spec["radius"] = int(spec["radius"] * 1.5)
                    if spec.get("ai") not in ("predator", "defensive"):
                        spec.update({"ai": "predator", "aggro_r": 170, "night_aggro_r": 260,
                                     "damage": max(6, spec.get("damage", 6)), "attack": c["name"]})
                SPECS[key] = spec
                for b in c["biomes"] if on else ():
                    self.mod_fauna.setdefault(b, []).append((key, c["weight"] * (0.15 if boss else 1)))
            if not on:
                continue
            self.mod_npcs.extend(manifest.get("npcs", ()))
            for k, v in manifest.get("behavior", {}).items():
                if k == "passive":
                    self.mod_behavior[k] = self.mod_behavior.get(k, False) or v
                else:
                    self.mod_behavior[k] = self.mod_behavior.get(k, 1.0) * v

    def _init_v050(self, data=None):
        data = data or {}
        self._init_seasons(data.get("seasons"))
        self._init_farming()
        self._init_progress(data.get("progress"))
        self._init_transport(data.get("transport"))
        self._comfort = 0
        self._comfort_best = int(data.get("comfort_best", 0))
        self._meteor_day = int(data.get("meteor_day", 0))
        self._init_v1035(data.get("v1035"))

    def v050_dump(self):
        return {"seasons": self.seasons_dump(), "progress": self.progress_dump(),
                "transport": {"look": self.look, "start_given": self.start_item_given}, "comfort_best": self._comfort_best, "meteor_day": self._meteor_day,
                "v1035": self.v1035_dump()}

    def sound(self, name):
        if len(self.sounds) < 8:
            self.sounds.append(name)

    # ================================================================ zaman
    def is_night(self):
        if not self.rules.get("day_cycle", True):        # v0.6.0: hep gündüz
            return False
        e = self.rules["night_ext"]
        return self.time < 0.22 + e or self.time > 0.80 - e

    def darkness(self):
        """0 = tam aydınlık, ~0.82 = en karanlık. Kıyamet modunda gece uzar."""
        if getattr(self, "depth", 0) > 0:
            return 0.8                    # yeraltı: güneş yok (ekran yine de tam karartılmaz)
        if not self.rules.get("day_cycle", True):
            return 0.0
        t = self.time
        e = self.rules["night_ext"]
        if 0.30 + e <= t <= 0.70 - e:
            return 0.0
        if 0.70 - e < t < 0.85 - e:
            return (t - 0.70 + e) / 0.15 * 0.82
        if 0.15 + e < t < 0.30 + e:
            return (0.30 + e - t) / 0.15 * 0.82
        return 0.82

    def biome_name(self):
        if getattr(self, "ever", None):                     # 1.0.0.4.3 Tarım ve Doğa: haritanın kendi yerleri
            from .v1043.ever_map import place_name
            return place_name(self)
        return BIOMES[self.biome]["name"]

    @property
    def biome(self):
        b = getattr(self, "_biome", None)
        if b is None:
            p = self.player
            b = self._biome = self.world.biome_at(int(p.x // TILE), int(p.y // TILE))
        return b

    def clock_text(self):
        minutes = int(self.time * 24 * 60)
        return "Gün %d  %02d:%02d" % (self.day, minutes // 60, minutes % 60)

    # ================================================================ mesajlar
    def msg(self, text, ttl=2.5):
        if self.messages and self.messages[-1][0] == text:
            self.messages[-1][1] = ttl
            return
        self.messages.append([text, ttl])
        if len(self.messages) > 4:
            self.messages.pop(0)

    def floater(self, x, y, text):
        self.floaters.append([x, y, text, 1.2])

    FX_DUR = {"dust": 0.45, "heal": 0.8, "magic": 0.45, "splash": 0.6, "explosion": 0.7, "slash": 0.18,
              "fire": 0.6, "wind": 0.9, "fog": 2.4, "wings": 1.1}

    def fx(self, kind, x, y, scale=1.0):
        """Kullanıcının efekt sayfasından 6 karelik animasyon (yalnız görsel; oyun durumunu etkilemez)."""
        lst = self.__dict__.setdefault("fx_anims", [])
        lst.append([kind, float(x), float(y), 0.0, scale])
        if len(lst) > 24:
            del lst[0]

    def _weather_fx(self, dt):
        """Hava efektleri (yalnız görsel): rüzgârlı havada esinti, sisli havada süzülen sis bulutları."""
        if getattr(self, "depth", 0) or not hasattr(self, "weather"):
            return
        try:
            w = self.weather() or {}
            fog = self.fog_level()
        except Exception:
            return
        p = self.player
        self._wfx_t = getattr(self, "_wfx_t", 0.0) - dt
        if self._wfx_t > 0:
            return
        if w.get("wind"):
            self.fx("wind", p.x + self.rng.uniform(-260, 260), p.y + self.rng.uniform(-160, 200), 1.6)
            self._wfx_t = self.rng.uniform(0.7, 1.6)
        elif fog > 0.15:
            self.fx("fog", p.x + self.rng.uniform(-300, 300), p.y + self.rng.uniform(-180, 220), 2.6 + fog * 2)
            self._wfx_t = self.rng.uniform(0.5, 1.2) / max(0.3, fog * 2)
        else:
            self._wfx_t = 1.0

    def burst(self, x, y, color, n=5):
        for _ in range(n):
            ang = self.rng.uniform(0, math.tau)
            sp = self.rng.uniform(30, 90)
            self.particles.append([x, y, math.cos(ang) * sp, math.sin(ang) * sp + 40,
                                   self.rng.uniform(0.3, 0.6), color])
        if len(self.particles) > 80:
            del self.particles[: len(self.particles) - 80]

    # ================================================================ envanter
    def selected_item(self):
        s = self.inventory.slots[self.hotbar_index]
        return s[0] if s else None

    def give(self, items, x=None, y=None):
        """Eşyaları ekler. Hepsi sığmıyorsa hiçbirini eklemez ve False döner."""
        if not self.inventory.can_add_all(items):
            self.msg("Envanter dolu!")
            return False
        parts = []
        for item_id, n in items.items():
            if n > 0:
                self.inventory.add(item_id, n)
                parts.append("+%d %s" % (n, item_name(item_id)))
        if parts and x is not None:
            self.floater(x, y, "  ".join(parts))
        return True

    # ================================================================ güncelleme
    def update(self, dt, mx=0.0, my=0.0, run=False):
        dt = min(dt, 0.1)
        if self.dead:
            return
        self.play_time += dt
        if not getattr(self, "time_frozen", False):        # v0.6.0 Yaratıcı: zamanı durdur
            self.time += dt / C.DAY_LENGTH * self.rules.get("time_speed", 1.0)
        if self.time >= 1.0:
            self.time -= 1.0
            self.day += 1
            self.msg("Yeni bir gün başladı: %s" % self.date_text())
            if self.day in (2, 3, 5, 7, 10, 15, 20, 30, 50, 100):
                self.journal_event("%d. güne ulaştın" % self.day)
        p = self.player
        p.action_cd = max(0.0, p.action_cd - dt)
        p.invuln = max(0.0, p.invuln - dt)
        p.hurt_flash = max(0.0, p.hurt_flash - dt)
        self._run_req = run
        if self.ride:
            safe("_update_ride", self._update_ride, dt, mx, my)
        elif self.world.tile_at(int(p.x // TILE), int(p.y // TILE)) == ICE:
            safe("_move_on_ice", self._move_on_ice, dt, mx, my)
        else:
            self._slide = [0.0, 0.0]
            safe("_move_player", self._move_player, dt, mx, my)
        self._chunk_t = float(getattr(self, "_chunk_t", 0.0) or 0.0) - dt
        # Yakın 3×3 her kare garanti; dış halka 0.1 sn'de en fazla bir chunk (ana döngüyü bloke etmez)
        budget = 0
        if self._chunk_t <= 0:
            self._chunk_t = 0.1
            budget = 1
        safe("harita", self.world.ensure_chunks, p.x, p.y, C.CHUNK_LOAD_R, C.CHUNK_KEEP_R, budget=budget)
        safe("explore_bonus", self.explore_bonus)                                          # v1.0.0.1 Kâşif kişiliği
        if self.interact_held and p.action_cd <= 0 and self.open_chest is None:
            safe("interact", self.interact)
        if not getattr(self, "ghost", False):
            safe("_update_survival", self._update_survival, dt)
        safe("animals.update", self.animals.update, dt)
        safe("update_villages", self.update_villages, dt)
        if self.pet_store:
            self._store_t = getattr(self, "_store_t", 0.0) + dt
            if self._store_t >= 1.0:
                safe("store_pets_tick", self.store_pets_tick, self._store_t)
                self._store_t = 0.0
        if self.fishing:
            safe("_update_fishing", self._update_fishing, dt)
        safe("update_farming", self.update_farming, dt)
        safe("update_progress", self.update_progress, dt)
        if self.boat is not None:
            safe("boat_moved", self.boat_moved, dt)
        safe("_process_damage", self._process_damage)
        safe("sağlık", self.health.update, dt, p.moving, bool(self.sitting), self.shelter["sheltered"], self.warm,
                           self._near_water)
        safe("world.update_campfires", self.world.update_campfires, dt)
        safe("update_crafting", self.update_crafting, dt)
        safe("world.update_drops", self.world.update_drops, dt)
        safe("_pickup_drops", self._pickup_drops, dt)
        self._regrow_t -= dt
        if self._regrow_t <= 0:
            self._regrow_t = 1.0
            safe("world.update_regrowth", self.world.update_regrowth, self.play_time, self._tile_occupied)
            safe("update_status", self.update_status)
            safe("update_journal", self.update_journal)
            safe("update_seasons", self.update_seasons)
            safe("update_wildfire", self.update_wildfire, 1.0)                 # v1.0.0 orman yangını ve toparlanma
            safe("_v050_second", self._v050_second)
            safe("_scan_markers", self._scan_markers)
            safe("v1035_second", self.v1035_second)                       # v1.0.0.3.5 kirlilik, harita noktaları, mağaralar
        safe("_update_fx", self._update_fx, dt)
        safe("update_tnt", self.update_tnt, dt)                           # v1.0.0.3.4 TNT fitili
        safe("_lava_check", self._lava_check, dt)
        safe("_zone_check", self._zone_check, dt)
        safe("_update_underground", self._update_underground, dt)
        safe("update_combat", self.update_combat, dt)
        if self.bosses and self.guests:          # boss en yakın oyuncuyu hedefler
            b = self.bosses[0]
            with self.acting(self.nearest_actor(b.x, b.y)):
                safe("update_bosses", self.update_bosses, dt)
        else:
            safe("update_bosses", self.update_bosses, dt)
        safe("_update_mechanics", self._update_mechanics, dt)
        if p.health <= 0:
            safe("_die", self._die)
        if self.guests:
            safe("update_guests", self.update_guests, dt)

    def _update_mechanics(self, dt):
        """v0.3.0 basit mekanik: tuzaklar, basınç plakası, kendiliğinden açılan kilitli kapı."""
        self._mech_t = float(getattr(self, "_mech_t", 0.0) or 0.0) - dt
        if self._mech_t > 0:
            return
        self._mech_t = 0.1
        w = self.world
        p = self.player
        ptx, pty = int(p.x // TILE), int(p.y // TILE)
        for dy in range(-2, 3):
            for dx in range(-2, 3):
                o = w.obj_at(ptx + dx, pty + dy)
                if o and o["kind"] == "mech_door" and not o["data"].get("wired"):     # 1.0.0.4.3: devreye bağlı kapıyı devre açar
                    if o["data"].get("lock", 0) > 0:
                        o["data"]["lock"] -= 0.1
                    want = "open" if (abs(dx) <= 1 and abs(dy) <= 1 and o["data"].get("lock", 0) <= 0) else "closed"
                    if o["state"] != want and not (want == "closed" and w.tile_blocked(ptx, pty)):
                        o["state"] = want
        for a in self.animals.animals:
            if not a.alive or a.ambient:
                continue
            o = w.obj_at(int(a.x // TILE), int(a.y // TILE))
            if not o:
                continue
            hostile = a.spec["ai"] in ("predator", "defensive")
            if o["kind"] == "spike_trap" and hostile and o["data"].get("uses", 8) > 0 and \
                    o["data"].get("cd", 0) <= self.play_time:
                o["data"]["uses"] = o["data"].get("uses", 8) - 1
                o["data"]["cd"] = self.play_time + 1.0
                w.mark_changed(o) if o["id"].startswith("g:") else None
                if self.animals.hit(a, 10):
                    self._loot_animal(a)
                self.sound("trap")
            elif o["kind"] == "bear_trap" and hostile and not o["data"].get("sprung"):
                o["data"]["sprung"] = True
                a.flee_timer = 0
                a.windup = 0
                a.recover = 4.0                 # kapana kısıldı: 4 sn kıpırdayamaz
                a.vx = a.vy = 0
                if self.animals.hit(a, 8):
                    self._loot_animal(a)
                self.msg("%s kapana yakalandı!" % a.spec["name"], 2)
                self.sound("trap")
            elif o["kind"] == "pressure_plate" and hostile and o["data"].get("cd", 0) <= self.play_time:
                o["data"]["cd"] = self.play_time + 5.0
                self.msg("Basınç plakası tetiklendi: yakın tuzaklar kuruldu, kapılar kilitlendi!", 2.5)
                self.sound("warn")
                for yy in range(o["ty"] - 3, o["ty"] + 4):
                    for xx in range(o["tx"] - 3, o["tx"] + 4):
                        t = w.obj_at(xx, yy)
                        if t and t["kind"] == "bear_trap":
                            t["data"]["sprung"] = False
                        elif t and t["kind"] == "spike_trap":
                            t["data"]["uses"] = max(t["data"].get("uses", 8), 8)
                        elif t and t["kind"] == "mech_door":
                            t["data"]["lock"] = 5.0
                            t["state"] = "closed"
        for a in self.animals.animals:
            if a.recover > 1.0:
                a.vx = a.vy = 0.0

    def _zone_check(self, dt):
        """v0.6.0 Kıyamet: bölge değişince uyar; ölümcül bölgede canlılar daha sık doğar."""
        w = self.world
        if not getattr(w, "apocalypse", False):
            return
        z = w.zone_at(int(self.player.x // TILE), int(self.player.y // TILE))
        from . import apocalypse_audio as _aa               # v0.6.0 PDF: Kıyamet sesleri
        _aa.tick(self, dt)
        if z != getattr(self, "zone", 0):
            _aa.on_zone_change(self, getattr(self, "zone", 0), z)
            self.zone = z
            self.msg(("Güvenli bölgeye döndün." , "Riskli bölgeye girdin. Dikkatli ol!",
                      "ÖLÜMCÜL BÖLGE! Düşmanlar burada çok daha yoğun.")[z], 3)
        if z == 2 and hasattr(self, "animals"):
            self.animals.respawn_timer = min(self.animals.respawn_timer, 2.0)

    def _lava_check(self, dt):
        """Lavın yanı çok sıcak: bitişikte durmak yakar (Barışçıl/Yaratıcı hariç)."""
        if not self.rules["needs"] or self.dead:
            return
        p = self.player
        if self.world.tile_near(p.x, p.y, p.radius + 10, {LAVA}):
            self._lava_t = getattr(self, "_lava_t", 0.0) + dt
            if self._lava_t >= 0.5:
                self._lava_t = 0.0
                p.damage(4 * self.rules.get("hazard_mult", 1.0), "Lav yanığı")
                self.fx("fire", p.x, p.y + 4, 0.8)
                if "lava" not in self._warned:
                    self._warned.add("lava")
                    self.msg("Lav çok sıcak! Uzak dur.", 2.5)
        else:
            self._lava_t = 0.0
            self._warned.discard("lava")

    def _move_player(self, dt, mx, my):
        p = self.player
        mag = math.hypot(mx, my)
        if mag < 0.12:
            p.moving = False
            self.running = False
            if self.mount is not None:
                self.mount_tick(dt, False, False)
            return
        if self.sitting:
            self.sitting = None
        if mag > 1.0:  # çapraz hareket dengelemesi
            mx /= mag
            my /= mag
        speed = C.PLAYER_SPEED * self.health.effects["speed"] * (1 + self.move_bonus())
        tile = self.world.tile_at(int(p.x // TILE), int(p.y // TILE))
        mounted = self.mount is not None
        if mounted:
            speed *= self.mount_speed()                   # v0.4.0 binek
            if tile not in (MARSH,):
                speed *= max(1.0, 1.0 / max(0.5, TILE_INFO.get(tile, TILE_INFO[3])[3])) ** 0.5
        speed *= TILE_INFO.get(tile, TILE_INFO[3])[3]      # kar, çamur, bataklık yavaşlatır
        if not mounted:
            speed *= self.liquid_speed()                    # v1.0.0.3.6 sıvıya ve derinliğe göre (su, lav, zehir)
        if self.fishing:
            self.fishing = None
            self.msg("Balık kaçtı (hareket ettin).", 1.5)
        h = self.health
        if h.stamina < 15:
            self.winded43 = True
        elif h.stamina >= C.RUN_AGAIN:
            self.winded43 = False
        self.running = bool(getattr(self, "_run_req", False)) and (mounted or not getattr(self, "winded43", False))
        if self.running:
            speed *= 1.45                     # koşma: tam itilmiş joystick
            if not mounted:
                h.spend_run(C.RUN_COST * dt) if self.boat is None else h.spend(3.0 * dt)             # binekteyken bineğin enerjisi harcanır
        if self.boat is not None:
            speed = C.PLAYER_SPEED * self.boat_speed() * (1.3 if self.running else 1.0)
            coll = self.boat_collides
        else:
            coll = self._mount_collides if mounted and self.mount_swims() else (
                self.world.collides if mounted else self.player_collides)     # v1.0.0.3.6: yaya sıvıya girer
        if getattr(self, "fly", False) and self.rules.get("creative"):     # v0.6.0 Yaratıcı: uçuş
            # v1.0.0.3.8 (kullanıcı): uçarken yürümekten (ve koşmaktan) belirgin biçimde hızlı
            speed = max(C.PLAYER_SPEED * 2.6, speed * 1.8) * (1.3 if self.running else 1.0)
            coll = lambda *a: False                                       # noqa: E731
        nx = p.x + mx * speed * dt
        if not coll(nx, p.y, p.radius):
            p.x = nx
        ny = p.y + my * speed * dt
        if not coll(p.x, ny, p.radius):
            p.y = ny
        if abs(mx) > abs(my):
            p.dir = "right" if mx > 0 else "left"
        else:
            p.dir = "up" if my > 0 else "down"
        p.facing = DIRS[p.dir]
        p.moving = True
        p.anim += dt * 8 * min(1.0, mag)
        if mounted:
            self.mount_tick(dt, True, self.running)

    def _mount_collides(self, px, py, r):
        """At sığ sudan yüzerek geçebilir (derin su ve engeller hariç)."""
        w = self.world
        for ty in range(int((py - r) // TILE), int((py + r - 0.001) // TILE) + 1):
            for tx in range(int((px - r) // TILE), int((px + r - 0.001) // TILE) + 1):
                t = w.tile_at(tx, ty)
                if t == WATER:
                    o = w.obj_at(tx, ty)
                    if o and w.obj_blocks(o):
                        return True
                    continue
                if w.tile_blocked(tx, ty):
                    return True
        return False

    def _deep_sleep_tick(self, dt):
        """v1.0.0.3.4 derin uyku: 24 dk (1 oyun günü) hiç kımıldamayan karakter derin uykuya geçer ve
        acıkmaz, susamaz. Her dünyada 3 kez ücretsiz; sonrası için kuşanılmış Uyku Tulumu (7 hak) gerekir.
        Hareket edince uyanır ve 24 dk sayaç yeniden başlar. True = şu an derin uykuda."""
        ds = self.__dict__.setdefault("deep_sleep", {"used": 0, "on": False, "idle": 0.0})
        p = self.player
        active = p.moving or self.interact_held or getattr(self, "is_guest_turn", False)
        if ds["on"]:
            if active:
                ds["on"] = False
                ds["idle"] = 0.0
                self.msg("Derin uykudan uyandın.", 2.5)
                return False
            return True
        if active:
            ds["idle"] = 0.0
            return False
        ds["idle"] += dt
        if ds["idle"] < C.DEEP_SLEEP_IDLE:
            return False
        bag = self.equipment.get("sleepbag")
        if ds["used"] < C.DEEP_SLEEP_FREE:
            ds["used"] += 1
            left = C.DEEP_SLEEP_FREE - ds["used"]
            self.msg("Derin uykuya daldın: açlık ve susuzluk durdu. Ücretsiz hak: %d kaldı." % left, 5)
        elif bag and len(bag) > 2 and bag[2] > 0:
            bag[2] -= 1
            self.msg("Uyku Tulumu ile derin uykuya daldın (%d hak kaldı)." % bag[2], 5)
            if bag[2] <= 0:
                self.equipment["sleepbag"] = None
                self.msg("Uyku Tulumunun hakları bitti; yenisini üretmelisin.", 5)
        else:
            ds["idle"] = C.DEEP_SLEEP_IDLE          # hak yok: uyumaz, sayaç dolu bekler
            return False
        ds["on"] = True
        self.sound("open")
        return True

    def _update_survival(self, dt):
        p = self.player
        e = self.health.effects
        if getattr(p, "mana", None) is not None and p.mana < p.max_mana:
            p.mana = min(p.max_mana, p.mana + self.mana_rate() * dt)   # v1.0.0.3.4 mana yenilenmesi
        if not self.rules["needs"]:
            p.hunger = p.thirst = 100.0   # Barışçıl / Yaratıcı: ihtiyaç baskısı yok
            if p.health < p.max_health:
                p.health = min(p.max_health, p.health + C.REGEN_RATE * dt)
            return
        run = 1.6 if self.running else 1.0
        if self._deep_sleep_tick(dt):
            return                                    # derin uykuda açlık / susuzluk ilerlemez
        idle = not p.moving and not self.interact_held
        if idle:
            run *= C.IDLE_NEEDS_MULT                    # v1.0.0.3.4: hareketsizken daha yavaş acıkılır, susanır
        run *= self.needs_skill_mult()
        be = BIOMES[self.biome]["effects"]
        p.hunger = max(0.0, p.hunger - C.HUNGER_DECAY * dt * e["hunger"] * self.rules["hunger"] * run * be.get("hunger", 1.0)
                       * self.trait("hunger"))
        p.thirst = max(0.0, p.thirst - C.THIRST_DECAY * dt * e["thirst"] * self.rules["thirst"] * run * be.get("thirst", 1.0)
                       * self.thirst_factor())
        if p.hunger <= 0:
            p.health -= C.STARVE_DAMAGE * dt * _cause_f(self, "hunger")
            p.last_damage = "Açlık"
        if p.thirst <= 0:
            p.health -= C.DEHYDRATE_DAMAGE * dt * _cause_f(self, "thirst")
            p.last_damage = "Susuzluk"
        self._heal43(p, dt)
        for key, val, text in (("hunger", p.hunger, "Çok acıktın! Bir şeyler ye."),
                               ("thirst", p.thirst, "Çok susadın! Su iç.")):
            if val < 20 and key not in self._warned:
                self._warned.add(key)
                self.msg(text, 4)
            elif val > 30:
                self._warned.discard(key)

    def _heal43(self, p, dt):
        """1.0.0.4.3 (kullanıcı 2026-12-29 01:11, 22:44-22:45): açlık en az 5 bar ve su en az 3 bar ise can yenilenir; biri altına
        inince durur. Açık olan hastalık, yara ya da enerji durdurmaz; kırmızı gaz ve lanet durdurur. Dolan her kalp (10 can)
        1,5 açlık barı (15) ve 1 su barı (10) azaltır."""
        bl = self.heal_block43()
        if self.__dict__.get("_gas43") and bl != "gas":  # gazdan çıkınca hemen: kalan kanama geciktirmez (22:44)
            st = getattr(self, "st110", None)
            if st is not None and st.has("bleed"):
                st.remove("bleed")
        self._gas43 = bl == "gas"
        p.healing43 = bl is None and 0 < p.health < p.max_health and bool(self.rules.get("natural_regen", True)) and \
            p.hunger >= C.HEAL_HUNGER and p.thirst >= C.HEAL_THIRST
        if not p.healing43:
            return
        rate = C.HEAL_RATE * self.trait("regen") * (3 if self.sitting else 1) + (0.3 if self.warm else 0.0)
        gain = min(p.max_health - p.health, rate * dt)
        p.health += gain
        if self.rules.get("needs", True):
            p.hunger = max(0.0, p.hunger - gain * 1.5)
            p.thirst = max(0.0, p.thirst - gain)

    def heal_block43(self):
        """Yenilenmeyi durduran etki: "gas" (kırmızı gazın içinde), "curse" (lanetli) ya da None."""
        if (self.__dict__.get("_fl") or {}).get("hp_cap") is not None:
            return "gas"
        st = getattr(self, "st110", None)
        return "curse" if st is not None and st.has("curse") else None

    def heal_note43(self):
        """Sağlık Durumu'ndaki satır: (yazı, iyi mi) ya da None (can tam)."""
        p = self.player
        if p.health >= p.max_health or p.health <= 0:
            return None
        if not self.rules.get("needs", True):
            return "Canın yenileniyor.", True
        if not self.rules.get("natural_regen", True):
            return "Bu dünyada can kendiliğinden yenilenmez.", False
        b = self.heal_block43()
        if b:
            return ("Kırmızı gazın içindesin, can yenilenmiyor." if b == "gas" else "Lanetlisin, can yenilenmiyor."), False
        low = [n for n, v, k in (("açlık", p.hunger, C.HEAL_HUNGER), ("su", p.thirst, C.HEAL_THIRST)) if v < k]
        if not low:
            return "Canın yenileniyor.", True
        t = {"açlık": "Can için açlık en az 5 bar olmalı.", "su": "Can için su en az 3 bar olmalı."}[low[0]] if len(low) == 1 else \
            "Can için en az 5 bar açlık ve 3 bar su olmalı."
        kit = getattr(self, "kit", None)
        if kit is not None:
            from .v1038_kit import KIT_KEYS, kind_of
            have = {kind_of(q[0]) for q in kit.slots if q}
            no = [n for n, k in (("Yemek", "food"), ("Su", "water")) if k not in have and k in {x.rstrip("0123456789") for x in KIT_KEYS} and
                  (n == "Su" and "su" in low or n == "Yemek" and "açlık" in low)]
            if no:
                t += " %s kutun boş." % " ve ".join(no)
        return t, False

    def _process_damage(self):
        p = self.player
        acc = self.__dict__.setdefault("_dmg_acc", {})
        for amount, cause in p.damage_log:
            # v1.0.0.3.8 (cihaz notu): kanama gibi küçük tikler "-0" yazısını art arda basıyordu. Küçük hasarlar
            # sebebe göre biriktirilir; yazı ancak en az 1 can edince çıkar. Hasarın kendisi aynen işlenir.
            tot = acc.get(cause, 0.0) + amount
            if tot >= 1.0:
                self.floater(p.x, p.y + 26, "-%d %s" % (int(tot), cause))
                tot -= int(tot)
            acc[cause] = tot
            self.health.on_damage(amount, cause)
        p.damage_log.clear()

    def _tile_occupied(self, tx, ty):
        x0, y0 = tx * TILE, ty * TILE
        p = self.player
        if x0 - 20 < p.x < x0 + TILE + 20 and y0 - 20 < p.y < y0 + TILE + 20:
            return True
        return any(x0 - a.radius < a.x < x0 + TILE + a.radius and y0 - a.radius < a.y < y0 + TILE + a.radius
                   for a in self.animals.animals)

    def _pickup_drops(self, dt):
        if getattr(self, "ghost", False):              # v1.0.0.3.4 hayalet hiçbir şey toplamaz
            return
        p = self.player
        inv = self.inventory
        picked = False
        for d in self.world.drops:
            if d["delay"] > 0 or d["n"] <= 0:
                continue
            dx, dy = p.x - d["x"], p.y - d["y"]
            dist2 = dx * dx + dy * dy
            reach = 160 if getattr(self, "beta_magnet", False) else 80        # v1.0.0.3.4 beta: güçlü mıknatıs
            if dist2 > reach * reach:
                continue
            if d["item"] not in ITEMS:               # 1.0.0.4.4: tanınmayan eşya yerde kalmasın
                d["n"] = 0
                continue
            if inv.space_for(d["item"]) <= 0 or ("dur" in d and inv.free_slots() == 0):
                if dist2 < 26 * 26 and not d.get("warned"):
                    d["warned"] = True
                    self.msg("Envanter dolu! Eşya yerde bekliyor.", 2)
                continue
            if dist2 > 22 * 22:   # mıknatıs etkisi
                dist = math.sqrt(dist2)
                step = min(dist, 160 * dt)
                d["x"] += dx / dist * step
                d["y"] += dy / dist * step
                continue
            slot = [d["item"], d["n"]] + ([d["dur"]] if "dur" in d else []) + \
                ([d["meta"]] if "meta" in d and "dur" in d else [])
            left = inv.add_slot(slot)
            got = d["n"] - left
            if got > 0:
                picked = True
                self.floater(p.x, p.y + 22, "+%d %s" % (got, item_name(d["item"])))
            d["n"] = left
            d["warned"] = False
        if picked:
            self.sound("pickup")
            self.world.drops = [d for d in self.world.drops if d["n"] > 0]

    def _update_fx(self, dt):
        self._weather_fx(dt)
        if getattr(self, "fx_anims", None):
            for a in self.fx_anims:
                a[3] += dt
            self.fx_anims = [a for a in self.fx_anims if a[3] < self.FX_DUR.get(a[0], 0.5)]
        for m in self.messages:
            m[1] -= dt
        self.messages = [m for m in self.messages if m[1] > 0]
        for f in self.floaters:
            f[1] += 22 * dt
            f[3] -= dt
        self.floaters = [f for f in self.floaters if f[3] > 0]
        for pt in self.particles:
            pt[0] += pt[2] * dt
            pt[1] += pt[3] * dt
            pt[3] -= 220 * dt
            pt[4] -= dt
        self.particles = [pt for pt in self.particles if pt[4] > 0]
        for k in list(self.hit_fx):
            self.hit_fx[k] -= dt
            if self.hit_fx[k] <= 0:
                del self.hit_fx[k]

    # ================================================================ ölüm
    def _die(self):
        self.dead = True
        self.death_cause = self.player.last_damage or "Bilinmeyen"
        self.game_over = bool(self.rules["permadeath"])   # Acımasız: macera biter
        self.journal_event("Öldün (%s)" % self.death_cause)
        self.open_chest = None
        self.interact_held = False
        if not self.game_over and not self.rules.get("keep_inventory", False):
            self._drop_on_death()

    def _drop_on_death(self):
        """v1.0.0.3.5: Envanteri koru (hile) kapalıyken eşyalar ölüm yerine düşer ve oraya dönüp toplanabilir.
        1.0.0.4.4: "Ölünce cesedin kalsın" (varsayılan açık) ise eşyalar saçılmaz, cesedin içinde durur."""
        p = self.player
        items = [s_ for s_ in self.inventory.slots if s_]
        worn = [(k, v) for k, v in self.equipment.items() if v]
        self.inventory.slots = [None] * self.inventory.size
        self.inventory._changed()
        for k in self.equipment:
            self.equipment[k] = None
        if self.rules.get("corpse_recover", False):       # 1.0.0.4.4: ceset yerde kalır, eşyalar içindedir
            from .v1044.corpse44 import leave
            leave(self, items, worn)
            self.corpse_note = "Eşyaların cesedinde, haritada işaretli." if items or worn else "Cesedin öldüğün yerde kaldı."
            return
        for it in items + [v for _k, v in worn]:
            self.world.spawn_drop(list(it), p.x, p.y, delay=1.5, vx=self.rng.uniform(-30, 30),
                                  vy=self.rng.uniform(-30, 30))
        self.corpse_note = "Eşyaların ölüm yerine düştü."

    def become_ghost(self):
        """v1.0.0.3.4 Acımasız: ölümden sonra hayalet seyirci. Dünya kayıtlı değil, hiçbir şey değiştirilemez."""
        self.ghost = True
        self.dead = False
        p = self.player
        p.health = p.max_health
        p.invuln = 1e9
        self.build = None
        self.msg("Hayaletsin: dünyayı yalnızca izleyebilirsin. Ana menüye Duraklat'tan dön.", 5)

    def respawn(self):
        """Infinite Survival: aynı dünyada doğ, envanter ve dünya korunur."""
        if self.game_over:
            return False
        p = self.player
        if getattr(self, "depth", 0) > 0:          # yeraltında ölünce yüzeyde doğarsın
            self.ride = None
            self.world = self.surface
            self.depth = 0
            self.layer_changed = True
            self.animals.animals = []
        st = self.__dict__.setdefault("stats", {})
        life = self.day - int(st.get("life_start", 1)) + 1                    # v1.0.0: en uzun yaşam
        st["best_life"] = max(float(st.get("best_life", 0)), float(life))
        st["life_start"] = float(self.day)
        p.x, p.y = self.respawn_point()
        self.world.ensure_chunks(p.x, p.y, C.CHUNK_LOAD_R, C.CHUNK_KEEP_R, budget=99)
        p.health = p.max_health                    # v0.6.0 PDF: Sonsuz Hayatta Kalma'da tam sağlıkla doğ
        p.hunger = max(p.hunger, 60.0)
        p.thirst = max(p.thirst, 60.0)
        p.invuln = 5.0
        p.last_damage = ""
        self.health.conditions.clear()
        self.health.body_temp = 37.0
        self.health.wet = 0.0
        self.health.stamina = 100.0
        self.dead = False
        for a in self.animals.animals:
            if a.kind == "wolf":
                a.angry = 0
                a.flee_timer = 3.0
        self.msg("Yatağının yanında yeniden doğdun." if self.spawn_bed in self.world.objects
                 else "Başlangıç noktasında yeniden doğdun.", 4)

    # ================================================================ etkileşim
    def front_point(self, dist=26):
        p = self.player
        return p.x + p.facing[0] * dist, p.y + p.facing[1] * dist

    def front_tile(self):
        fx, fy = self.front_point(TILE * 0.9)
        return int(fx // TILE), int(fy // TILE)

    def _weapon_damage(self):
        it = self.selected_item()
        k = self.trait("damage")                       # v1.0.0.1 Savaşçı kişiliği
        if it and ITEMS[it].get("damage"):
            return ITEMS[it]["damage"] * k, ITEMS[it].get("reach", 0)
        return 1 * k, 0

    def find_target_object(self):
        p = self.player
        ftx, fty = self.front_tile()
        cands = []
        for ty in range(int(p.y // TILE) - 1, int(p.y // TILE) + 2):
            for tx in range(int(p.x // TILE) - 1, int(p.x // TILE) + 2):
                for obj in (self.world.obj_at(tx, ty),):
                    if not obj:
                        continue
                    cx, cy = (tx + 0.5) * TILE, (ty + 0.5) * TILE
                    d = math.hypot(cx - p.x, cy - p.y)
                    if d > C.INTERACT_RANGE + 6:
                        continue
                    bonus = -40 if (tx, ty) == (ftx, fty) else 0
                    cands.append((d + bonus, obj))
        if (ftx, fty) not in [(o["tx"], o["ty"]) for _, o in cands]:
            obj = self.world.obj_at(ftx, fty)
            if obj:
                cands.append((0, obj))
        if not cands:
            return None
        cands.sort(key=lambda c: c[0])
        return cands[0][1]

    def interact(self):
        """Etkileşim / vuruş butonu."""
        p = self.player
        if self.dead or p.action_cd > 0 or getattr(self, "ghost", False):
            return
        p.action_cd = C.ACTION_COOLDOWN * self.health.effects["cd"]
        if self.ride:
            self.stop_ride()
            return
        if self.fishing:                          # v0.5.0: olta atılıyken eylem tuşu = çek
            self.reel()
            p.action_cd = 0.3
            return
        if self.boat is not None:                 # v0.5.0: teknede Vur/Topla = kıyıya in
            self.disembark()
            return
        # v0.4.0: önündeki NPC ile konuş, evcil hayvanınla etkileşime geç
        if getattr(self, "is_guest_turn", False):   # v1.0.0.3.5: misafir de köylüyle selamlaşır
            npc = self.npc_in_front()
            if npc is not None:                     # 1.0.0.4.1: misafirde de konuşma penceresi açılır
                self.ui_request = ("talk", npc.id)
                p.action_cd = 0.6
                return
        if not getattr(self, "is_guest_turn", False):
            npc = self.npc_in_front()
            if npc is not None:
                self.ui_request = ("talk", npc.id)
                p.action_cd = 0.4
                return
            fx_, fy_ = self.front_point(20)
            pet = None
            if self.mount is None:                # binekteyken eylem tuşu evcil hayvan penceresi açmaz
                pet = self.animals.nearest_to_point(fx_, fy_, 30, pets=True)
                if pet is None:
                    pet = self.animals.nearest_to_point(p.x, p.y, 26, pets=True)
            if pet is not None and pet.pet and pet.uid != self.mount and pet.kind in FARM_ANIMALS and \
                    self.animal_product_ready(pet):
                self.collect_product(pet)          # v0.5.0: hazır çiftlik ürünü önce toplanır
                p.action_cd = 0.4
                return                             # 1.0.0.4.3: pencere yalnız Evcil Hayvanlar tuşuyla açılır
        if self.try_weapon_attack():
            return
        dmg, reach = self._weapon_damage()
        fx, fy = self.front_point(20 + reach)
        a = self.animals.nearest_to_point(fx, fy, 30 + reach)
        if a is None:
            a = self.animals.nearest_to_point(p.x, p.y, 26 + reach)
        if a:
            self._attack(a, dmg)
            return
        f = self.front_farmland()
        if f is not None and f["data"].get("crop"):
            self.harvest(f, None)
            return
        obj = self.find_target_object()
        if obj:
            self._interact_object(obj)
            return
        if self.dig_wall(*self.front_tile()):
            return
        if self.mount is not None:
            self.dismount()
            return
        c = self.animals.carcass_near(p.x, p.y, 40)
        if c is not None:
            c[2] -= 1
            self.give({"raw_meat": 1})
            if c[2] <= 0 and c in self.animals.carcasses:
                self.animals.carcasses.remove(c)
            self.msg("Leşten biraz et aldın.", 1.8)
            return
        if self.world.water_near(p.x, p.y, C.INTERACT_RANGE * 0.8):
            self.drink()
            return
        if self.world.tile_near(p.x, p.y, C.INTERACT_RANGE * 0.8, {ICE}):
            self.msg("Buz donmuş, içilmez. Kazmayla buz kır, kamp ateşinde kaseyle erit.", 2.2)
            p.action_cd = 0.4
            return
        p.action_cd = 0.15
        if not self.interact_held:
            self.msg("Yakında etkileşilecek bir şey yok.", 1.5)

    def _attack(self, a, dmg):
        tool = self.current_tool()
        if tool and tool[2] and ITEMS[tool[0]].get("damage", 0) > 1:
            self._wear(tool[1])
        self.health.spend(1.5)
        killed = self.animals.hit(a, dmg)
        self.burst(a.x, a.y, (0.75, 0.1, 0.1), 4)
        self.sound("hit")
        if killed:
            self._loot_animal(a)

    # ---------------------------------------------------------------- araçlar
    def current_tool(self):
        """(item_id, yuva, kullanılabilir mi) — elde dayanıklı eşya yoksa None."""
        s = self.inventory.slots[self.hotbar_index]
        if not s or len(s) < 3 or not ITEMS[s[0]].get("durability"):      # 1.0.0.4.3: kaliteli ürün ve harita da bilgi taşır, alet değildir
            return None
        return s[0], self.hotbar_index, (s[2] or 0) > 0

    def _wear(self, idx):
        if self.inventory.use_durability(idx):
            self.msg("%s kırıldı ve yok oldu! Yenisini üretmen gerekiyor." % item_name(self.inventory.last_broken), 3)
            self.sound("break")

    def _tool_power(self, needed):
        """Uygun araç → (güç, yuva); yanlış/kırık araç veya el → (1, None)."""
        t = self.current_tool()
        if t and t[2] and ITEMS[t[0]].get("tool") == needed:
            bonus = self.skill_rank("lumber" if needed == "axe" else "miner") if needed in ("axe", "pickaxe") else 0
            return ITEMS[t[0]]["power"] + bonus, t[1]
        return 1, None

    def drop_items(self, items, x, y):
        """Kaynakları dünyaya düşürür; oyuncu yaklaşınca toplanır."""
        for item_id, n in items.items():
            if n <= 0:
                continue
            ang = self.rng.uniform(0, math.tau)
            sp = self.rng.uniform(25, 55)
            self.world.spawn_drop([item_id, n], x, y, 0.45, math.cos(ang) * sp, math.sin(ang) * sp)

    def _hit_resource(self, obj, needed, allow_hand, wrong_msg):
        power, slot = self._tool_power(needed)
        if slot is None and not allow_hand:
            self.msg(wrong_msg, 1.8)
            self.player.action_cd = 0.5
            return False
        obj["hp"] -= power
        self.add_xp(0.4)                                # v1.0.0.3.4 toplama deneyimi
        self.health.spend(2.0 if needed == "pickaxe" else 1.2)
        if (obj["kind"] == "boulder" or (NATURE.get(obj["kind"]) or {}).get("heavy")) and self.health.stamina < 10:
            self.player.damage(5, "Yorgunken ağır kaya")
            self.health.add("bruise")
        self.hit_fx[obj["id"]] = 0.15
        self.world.mark_changed(obj)
        if slot is not None:
            self._wear(slot)
        elif not self.interact_held and wrong_msg:
            self.msg(wrong_msg, 1.8)
        return True

    def _roll(self, spec):
        out = dict(spec.get("drops", {}))
        fr = self.skill_rank("forager")
        if fr and out and self.rng.random() < 0.1 * fr:           # v1.0.0.3.4 Toplayıcı yeteneği
            k0 = next(iter(out))
            out[k0] += 1
        for item_id, (p, n) in spec.get("bonus", {}).items():
            if self.rng.random() < p:
                out[item_id] = out.get(item_id, 0) + n
        return out

    def _interact_nature(self, obj, spec, cx, cy):
        """Biyom nesneleri (nature.py) için ortak etkileşim."""
        k = obj["kind"]
        w = self.world
        now = self.play_time
        t = spec["type"]
        if t in ("tree", "log"):
            if self._hit_resource(obj, "axe", True, "Balta ile çok daha hızlı kesersin."):
                self.burst(cx, cy + 12, (0.45, 0.3, 0.15), 3)
                self.sound("chop")
                if obj["hp"] <= 0:
                    self.drop_items(self._roll(spec), cx, cy)
                    if t == "tree":
                        self.pollute("tree_cut", obj["tx"], obj["ty"])
                        obj["data"]["was"] = k
                        w.change_kind(obj, "stump")
                        w.schedule(now, spec["regrow"], obj["id"], "tree")
                        self.sound("fall")
                        self.fx("dust", cx, cy + 4, 1.3)
                    else:
                        w.remove_object(obj)
                        if spec.get("regrow"):
                            w.schedule(now, spec["regrow"], obj["id"], "respawn")
        elif t == "rock":
            if self._hit_resource(obj, "pickaxe", False, "Bunu kırmak için kazma gerekli."):
                self.burst(cx, cy, (0.6, 0.6, 0.62), 4)
                self.sound("mine")
                if obj["hp"] <= 0:
                    self.drop_items(self._roll(spec), cx, cy)
                    w.remove_object(obj)
                    self.sound("crumble")
                    self.fx("dust", cx, cy, 1.4 if spec.get("heavy") else 1.0)
        elif t == "pick":
            if self.give(self._roll(spec), cx, cy):
                self.burst(cx, cy, (0.4, 0.7, 0.3), 3)
                w.remove_object(obj)
                if spec.get("regrow"):
                    w.schedule(now, spec["regrow"], obj["id"], "respawn")
                self.sound("gather")
                if spec.get("touch_poison") and self.rules["needs"] and self.rng.random() < spec["touch_poison"]:
                    self.health.add("poison")
                    self.msg("Zehirli bitkiye çıplak elle dokundun!", 2.5)
        elif t == "bush":
            if obj["state"] == "berries":
                from .seasonal_life import gather_amount          # v0.5.0 PDF: İlkbahar Çiçeklenmesi
                if self.give({spec["fruit"]: gather_amount(self, 3)}, cx, cy):
                    obj["state"] = "picked"
                    w.mark_changed(obj)
                    w.schedule(now, spec["regrow"], obj["id"], "bush")
                    self.sound("gather")
            elif obj["state"] == "picked":
                if self.give({"fiber": 2}, cx, cy):
                    obj["state"] = "bare"
                    w.mark_changed(obj)
                    w.regrow = [e for e in w.regrow if e[1] != obj["id"]]
                    w.schedule(now, spec["regrow"] * 1.5, obj["id"], "bush")
                    self.sound("gather")
            else:
                self.msg("Bu çalı yeniden meyve verecek, biraz bekle.", 1.5)
        elif t == "cactus":
            power, slot = self._tool_power("axe")
            if slot is None and self.rules["needs"]:
                self.player.damage(self.hazard(3), "Kaktüs dikeni")
                if self.rng.random() < 0.3:
                    self.health.add("cut")
                self.msg("Dikenler battı! Baltayla kesmek daha güvenli.", 2)
            if self._hit_resource(obj, "axe", True, ""):
                self.sound("chop")
                if obj["hp"] <= 0:
                    self.drop_items(self._roll(spec), cx, cy)
                    w.remove_object(obj)
                    w.schedule(now, spec["regrow"], obj["id"], "respawn")
        elif t == "portal":
            self._interact_portal(obj)
        elif t == "shrine":
            self.try_summon(obj)
        elif t == "ore":
            self._interact_ore(obj, cx, cy)
        elif t == "container":
            self._open_container(obj)
        elif t == "crate":
            self._break_crate(obj, cx, cy)
        else:
            self.msg(spec.get("info", spec["name"]), 2.5)

    def _demolish_tool(self):
        it = self.selected_item()
        if not it:
            return None
        info = ITEMS[it]
        if info.get("tool") in ("axe", "pickaxe") or info.get("sub") in ("hammer", "war_axe"):
            return it
        return None

    def _try_demolish(self, obj):
        """v0.3.2: balta, kazma ya da çekiçle vurulan oyuncu yapısı hasar alır ve yıkılınca parçası iade edilir."""
        it = self._demolish_tool()
        k = obj["kind"]
        if k not in STRUCTURES or it is None:
            return False
        usable = k in STORAGE or k in STATIONS or k in ("campfire", "bed", "chair", "table", "lamp", "wood_door",
                                                         "minecart", "garden_gate", "beehive", "crane", "lever43", "button43", "mech_door", "elevator")      # 1.0.0.4.4: son beşi
        if usable and ITEMS[it].get("sub") != "hammer":
            return False          # kullanılabilir yapılar: balta/kazmayla açılır; yıkmak için çekiç ya da İnşa > Kaldır
        full = STRUCT_HITS.get(obj["kind"], 4)
        from .v1037.materials import MAT_HITS          # v1.0.0.3.7: taş/tuğla parçalar daha dayanıklı
        full = int(round(full * MAT_HITS.get((obj.get("data") or {}).get("wood"), 1.0)))
        hp = obj.setdefault("bhp", full)
        obj["bhp"] = hp - 1
        cx, cy = (obj["tx"] + 0.5) * TILE, (obj["ty"] + 0.5) * TILE
        self.hit_fx[obj["id"]] = 0.15
        self.health.spend(1.0)
        self.player.action_cd = 0.35
        self.burst(cx, cy, (0.6, 0.45, 0.3), 3)
        self.sound("chop")
        self.world.mark_changed(obj)
        if obj["bhp"] <= 0:
            self._demolish(obj)
        else:
            self.floater(cx, cy + 16, "Yıkılıyor %d/%d" % (full - obj["bhp"], full))
        return True

    def _interact_object(self, obj):
        k = obj["kind"]
        w = self.world
        now = self.play_time
        cx, cy = (obj["tx"] + 0.5) * TILE, (obj["ty"] + 0.5) * TILE
        if k.startswith("v_"):
            self._interact_village(obj)
            return
        if self._interact_v050(obj):
            return
        if k in ("feeder", "water_trough", "pet_bed") and not self._demolish_tool():
            if k == "pet_bed":
                self.msg("Hayvan yatağı: yakındaki evcil hayvanlar burada dinlenir; burası onların evi olur.", 3)
            else:
                d = obj["data"]
                self.msg("%s: %d porsiyon. Doldurmak için uygun eşyayı seçip Kullan." %
                         ("Yemlik" if k == "feeder" else "Suluk", d.get("food" if k == "feeder" else "water", 0)), 3)
            return
        if k == "tnt" and not self._demolish_tool():   # v1.0.0.3.4: dokun = fitili ateşle
            self.ignite_tnt(obj)
            return
        if self._try_demolish(obj):
            return
        if k in ("minecart", "cargo_wagon"):                 # 1.0.0.4.3: Yük Vagonu'na da binilir
            self.start_ride(obj)
            return
        if k == "crane":                                    # v1.0.0.3.5: vinç seçenekleri
            self.ui_request = ("crane", obj["id"])
            return
        if k == "elevator":                                 # v0.5.1: kat seçme penceresi
            self.ui_request = ("elevator", obj["id"])
            return
        spec = NATURE.get(k)
        if spec:
            self._interact_nature(obj, spec, cx, cy)
            return
        if k == "tree":
            if self._hit_resource(obj, "axe", True, "Balta ile çok daha hızlı kesersin."):
                self.burst(cx, cy + 12, (0.45, 0.3, 0.15), 3)
                self.burst(cx, cy + 30, (0.2, 0.5, 0.2), 2)
                self.sound("chop")
                if obj["hp"] <= 0:
                    self.drop_items({"linden_wood": 4, "leaves": 1}, cx, cy)    # 1.0.0.4.3: Ihlamur; v1.0.0.3.7: lif değil yaprak
                    w.change_kind(obj, "stump")
                    obj["data"]["was"] = "tree"                 # 1.0.0.4.3: kütüğü kendi odununun renginde
                    w.schedule(now, REGROW["tree"], obj["id"], "tree")
                    self.sound("fall")
                    self.fx("dust", cx, cy + 4, 1.3)
        elif k == "stump":
            if self._hit_resource(obj, "axe", True, ""):
                self.sound("chop")
                if obj["hp"] <= 0:
                    from .woods import TREE_WOOD
                    self.drop_items({TREE_WOOD.get((obj.get("data") or {}).get("was", "tree"), "wood"): 1}, cx, cy)
                    w.remove_object(obj)   # kütük sökülürse ağaç geri gelmez
                    self.fx("dust", cx, cy, 0.8)
        elif k in ("rock", "boulder"):
            if self._hit_resource(obj, "pickaxe", False, "Bu kayayı kırmak için kazma gerekli."):
                self.burst(cx, cy, (0.6, 0.6, 0.62), 4)
                self.sound("mine")
                if obj["hp"] <= 0:
                    self.drop_items({"stone": 4 if k == "rock" else 8}, cx, cy)
                    w.remove_object(obj)   # büyük kayalar yenilenmez
                    self.sound("crumble")
                    self.fx("dust", cx, cy, 1.0 if k == "rock" else 1.4)
        elif k == "pebble":
            if self.give({"stone": 1}, cx, cy):
                w.remove_object(obj)
                w.schedule(now, REGROW["pebble"], obj["id"], "respawn")
                self.sound("pickup")
        elif k == "bush":
            if obj["state"] == "berries":
                from .seasonal_life import gather_amount          # v0.5.0 PDF: İlkbahar Çiçeklenmesi
                if self.give({"berry": gather_amount(self, 3)}, cx, cy):
                    obj["state"] = "picked"
                    w.mark_changed(obj)
                    w.schedule(now, REGROW["bush"], obj["id"], "bush")
                    self.sound("gather")
            elif obj["state"] == "picked":
                if self.give({"fiber": 2}, cx, cy):
                    obj["state"] = "bare"
                    w.mark_changed(obj)
                    w.regrow = [e for e in w.regrow if e[1] != obj["id"]]
                    w.schedule(now, REGROW["bush_bare"], obj["id"], "bush")
                    self.sound("gather")
            else:
                self.msg("Bu çalı yeniden meyve verecek, biraz bekle.", 1.5)
        elif k == "tall_grass":
            if self.give({"fiber": 2}, cx, cy):
                self.burst(cx, cy, (0.4, 0.7, 0.3), 3)
                w.remove_object(obj)
                w.schedule(now, REGROW["tall_grass"], obj["id"], "respawn")
                self.sound("gather")
        elif k == "mushroom":
            if self.give({"toxic_mushroom" if obj["data"].get("toxic") else "mushroom": 1}, cx, cy):
                w.remove_object(obj)
                w.schedule(now, REGROW["mushroom"], obj["id"], "respawn")
                self.sound("gather")
        elif k == "campfire":
            self.open_campfire = obj
            self.interact_held = False
        elif k == "bed":
            self.use_bed(obj)
        elif k == "chair":
            self.sit(obj)
        elif k == "table":
            self.msg("Masa: yanında yediğin yemekler %25 daha doyurucu.", 2)
        elif k == "lamp":
            self.msg("Fener direği: yakıt gerektirmeden ışık verir.", 2)
        elif k in STORAGE:
            self.open_chest = obj
            self.interact_held = False
            self.sound("open")
        elif k == "wood_door":
            self.toggle_door(obj)
            self.sound("open")
        elif k in STATIONS and k is not None:
            self.open_craft = k            # istasyonun kendi üretim arayüzü açılır
            self.interact_held = False
            if self.near_station(k) is False:
                pass
        elif k == "mech_door":
            self.msg("Mekanik kapı: sen yaklaşınca kendiliğinden açılır.", 2)
        elif k in ("spike_trap", "bear_trap", "pressure_plate"):
            self.msg("%s. Saldırgan canlılar üstüne basınca çalışır." % ITEMS[k]["name"], 2)
        elif k == "wood_wall":
            self.msg("Ahşap duvar.", 1.2)

    def toggle_door(self, obj):
        if obj["state"] == "open":
            p = self.player
            dx0, dy0 = obj["tx"] * TILE, obj["ty"] * TILE
            if (dx0 - p.radius < p.x < dx0 + TILE + p.radius and
                    dy0 - p.radius < p.y < dy0 + TILE + p.radius):
                self.msg("Kapının önünden çekil.", 1.5)
                return
            obj["state"] = "closed"
        else:
            obj["state"] = "open"
        self.world.mark_changed(obj)

    def drink(self):
        p = self.player
        if p.thirst >= C.FULL_LEVEL:
            self.msg("Susamadım; şimdi içmeme gerek yok.", 1.8)
            return False
        p.thirst = min(100.0, p.thirst + C.DRINK_AMOUNT)
        marsh = self.world.tile_near(p.x, p.y, C.INTERACT_RANGE * 0.8, {MARSH}) and \
            not self.world.tile_near(p.x, p.y, C.INTERACT_RANGE * 0.8, {WATER, DEEP, ICE})
        self.health.add_contamination(32 if marsh else 12)      # kaynatılmamış su; bataklık suyu çok kirli
        if marsh:
            self.msg("Bataklık suyu çok kirli! Kaynatmadan içmek hastalık riski.", 2.5)
        fx, fy = self.front_point()
        self.burst(fx, fy, (0.4, 0.6, 1.0), 4)
        self.floater(p.x, p.y + 20, "Su içtin")
        self.sound("drink")

    # ================================================================ kullanma
    CTX_LABELS = {"use": "Kullan", "attack": "Vur", "gather": "Topla", "interact": "Kullan"}
    CTX_ICONS = {"use": "hand", "attack": "sword", "gather": "pickaxe", "interact": "hand"}

    def context_action(self):
        """v1.0.0.3.4 tek eylem düğmesi: Vur / Topla / Kullan, öndeki hedefe ve eldeki eşyaya göre."""
        p = self.player
        if p is None or self.dead:
            return "attack"
        it = self.selected_item()
        info = ITEMS.get(it) if it else None
        usable = bool(info and (info.get("potion") or is_consumable(it) or info.get("scroll") or info.get("use")
                                or info["cat"] == "placeable"))
        # v1.0.0.3.8 (cihaz notu): tokken eldeki yemek, susuz değilken içecek, suyun yanında olmayan boş kase
        # düğmeyi "Kullan"a kilitlemez; düğme önündeki işe (topla, vur, su iç) geçer.
        if usable and info and not info.get("potion") and not info.get("scroll") and not self.would_use_now(it, info):
            usable = False
        if self.npc_in_front() is not None or self.fishing or self.boat is not None or self.mount is not None:
            return "interact"                     # konuş / olta / tekne / binek: eylem tuşunun kendi görevi
        fx, fy = self.front_point(20)
        pa_ = self.animals.nearest_to_point(fx, fy, 30, pets=True)
        if pa_ is not None and pa_.pet and pa_.uid != self.mount and pa_.kind in FARM_ANIMALS and \
                self.animal_product_ready(pa_):
            return "interact"                     # hazır süt, yün, yumurta: elle toplanır (1.0.0.4.3: pencere açılmaz)
        f = self.front_farmland()
        if f is not None and f["data"].get("crop"):
            if it in ("watering_can", "compost", "manure", "pruning_shears", "bowl_water", "boiled_water"):
                return "use"                      # v1.0.0.3.6 tek düğme: ekine sulama kabı / gübre
            return "gather"
        fx, fy = self.front_point(20)
        enemy = self.animals.nearest_to_point(fx, fy, 34)
        if enemy is not None and not enemy.pet and it and (is_consumable(it) or it in (
                "saddle", "bond_charm", "gear", "spring", "fiber", "pet_treat")) and self.tame_target() is enemy:
            return "use"                          # v1.0.0.3.6 tek düğme: elde yem varken canlıyı besler / evcilleştirir
        if enemy is not None and not enemy.pet:
            return "attack"
        if enemy is not None and enemy.pet:
            return "interact"
        if usable and (info or {}).get("use") == "key":
            o_ = self.find_target_object()
            from .world import STORAGE
            if o_ is not None and o_["kind"] in STORAGE:
                return "interact"                 # v1.0.0.3.6 tek düğme: anahtar eldeyken sandığa dokunmak onu açar
        it = tool_base(it)                        # 1.0.0.4.3: 7 madenin küreği, çapası, orağı
        if it in ("shovel", "brush"):
            o_ = self.find_target_object()
            if o_ is not None and o_["kind"] in ("display_case", "display_shelf", "aquarium", "pedestal", "terrarium") \
                    and o_["data"].get("item"):
                return "interact"                 # 1.0.0.4.1: elde fırça / kürek varken de sergilenen eser alınır (Al)
        if usable or (info or {}).get("creature_jar"):
            return "use"                          # kavanozdaki canlı: sergile ya da serbest bırak
        if it and it.startswith("seed_") and f is not None:
            return "use"                          # v1.0.0.3.6 tek düğme: sürülmüş tarlaya tohum ek
        obj = self.find_target_object()
        if obj is not None and it in ("shovel", "brush") and obj["kind"] == "dig_site":
            return "use"                          # v1.0.0.3.6 tek düğme: kazı alanında kürek / fırça
        if obj is not None and it and obj["kind"] in ("display_case", "display_shelf", "aquarium", "pedestal",
                                                      "terrarium") and not obj["data"].get("item") \
                and (info or {}).get("cat") not in ("weapon", "tool"):
            return "use"                          # v1.0.0.3.6 tek düğme: eldeki eseri / canlıyı sergile
        if obj is not None and not it and obj["kind"] in ("display_case", "display_shelf", "aquarium", "pedestal",
                                                          "terrarium") and obj["data"].get("item"):
            return "use"                          # boş elle sergilenen eseri al (Al)
        if obj is not None:
            from .world import STRUCTURES
            return "interact" if obj["kind"] in STRUCTURES else "gather"
        if self.npc_in_front() is not None:
            return "interact"
        return "attack"

    def would_use_now(self, it, info=None):
        """v1.0.0.3.8: eldeki tüketilebilir / doldurulabilir eşya şu an gerçekten kullanılır mı?"""
        info = info or ITEMS.get(it) or {}
        p = self.player
        if info.get("use") == "fill_water":
            return bool(self.world.water_near(p.x, p.y, C.INTERACT_RANGE * 0.8))
        if not is_consumable(it):
            return True
        if info.get("treat"):
            from .health import CONDITIONS as _CONDS
            conds = getattr(self.health, "conditions", {})
            return any(it in _CONDS.get(c, {}).get("cure", ()) for c in conds) or p.health < p.max_health - 1
        hungry = p.hunger < C.FULL_LEVEL
        thirsty = p.thirst < C.FULL_LEVEL
        if info["cat"] == "drink" or (info.get("water", 0) and not info.get("food", 0)):
            return thirsty
        if info.get("food", 0):
            return hungry or bool(info.get("water", 0) and thirsty)
        return True

    def use_selected(self):
        """'Kullan' butonu: yiyecek ye, yapı yerleştir, araçla vur."""
        if getattr(self, "ghost", False):
            return
        it = self.selected_item()
        if it is None:
            self.interact()
            return
        info = ITEMS[it]
        if self.fishing:
            self.reel()
            return
        if it == "bowl_water" and self.world.__dict__.get("fires", {}).get("burn"):   # v1.0.0: yangın söndür
            ftx, fty = self.front_tile()
            if self.extinguish_at(ftx, fty, 1):
                self.inventory.remove_from_slot(self.hotbar_index, 1)
                self.inventory.add("wooden_bowl", 1)
                return
        if info.get("use") == "fish":
            self.start_fishing()
            return
        if info.get("use") == "compass":                              # v1.0.0.1 Kâşif Pusulası
            self.use_compass()
            return
        if self._use_v050(it, info):
            return
        if is_consumable(it) or it in ("saddle", "bond_charm", "gear", "spring", "fiber", "pet_treat"):
            a = self.tame_target()
            if a is not None and self.feed_animal(a, self.hotbar_index):
                return
        if it in ("bowl_water", "boiled_water", "berry", "raw_meat", "cooked_meat", "raw_fish", "cooked_fish",
                  "mushroom", "acorn", "fiber", "winter_berry", "cactus_flesh", "pet_treat"):
            o = self.find_target_object()
            if o is not None and o["kind"] in ("feeder", "water_trough") and self.fill_pen(o):
                return
        if info.get("potion"):
            self.drink_potion(self.hotbar_index)
        elif is_consumable(it):
            if not self.would_use_now(it, info):          # v1.0.0.3.8: tokken yemek yerine önündeki iş
                self.interact()
            else:
                self.eat(self.hotbar_index)
        elif info.get("scroll"):
            self.use_scroll(self.hotbar_index)
        elif info.get("use") == "fill_water":
            if self.would_use_now(it, info):
                self.fill_bowl(self.hotbar_index)
            else:
                self.interact()                           # v1.0.0.3.8: su yoksa kase elde işlevsiz, düğme önündeki işe
        elif info["cat"] == "placeable":
            self.place_selected()
        else:
            self.interact()

    def fill_bowl(self, slot_idx):
        p = self.player
        if not self.world.water_near(p.x, p.y, C.INTERACT_RANGE * 0.8):
            self.msg("Kaseyi doldurmak için suya yaklaş.", 1.8)
            return False
        self.inventory.remove_from_slot(slot_idx, 1)
        left = self.inventory.add("bowl_water", 1)
        if left:
            self.world.spawn_drop(["bowl_water", 1], p.x, p.y, delay=2.5)
        self.sound("drink")
        self.floater(p.x, p.y + 20, "Kase dolduruldu")
        return True

    def eat(self, slot_idx):
        s = self.inventory.slots[slot_idx]
        if not s or not is_consumable(s[0]):
            return False
        info = ITEMS[s[0]]
        p = self.player
        if info.get("treat"):
            if not self.health.treat(s[0]):
                self.msg("%s şu anki durumuna iyi gelmez." % info["name"], 2.5)
                return False
            self.inventory.remove_from_slot(slot_idx, 1)
            self.floater(p.x, p.y + 20, "%s kullanıldı" % info["name"])
            self.sound("eat")
            self.fx("heal", p.x, p.y + 8, 1.2)
            return True
        # v0.3.2: aç değilken yemek, susuz değilken içmek yok
        hungry = p.hunger < C.FULL_LEVEL
        thirsty = p.thirst < C.FULL_LEVEL
        if info["cat"] == "drink" or (info.get("water", 0) and not info.get("food", 0)):
            if not thirsty:
                self.msg("Susamadım; şimdi içmeme gerek yok.", 1.8)
                return False
        elif info.get("food", 0) and not hungry and not (info.get("water", 0) and thirsty):
            self.msg("Aç değilim; şimdi yemeğe gerek yok.", 1.8)
            return False
        self.inventory.remove_from_slot(slot_idx, 1)
        self.health.on_eat(info)
        if info.get("returns"):
            if self.inventory.add(info["returns"], 1):
                self.world.spawn_drop([info["returns"], 1], p.x, p.y, delay=2.5)
        bonus = 1.25 if info.get("food") and self.near_kind("table", 1.6) else 1.0
        p.hunger = min(100.0, p.hunger + info.get("food", 0) * bonus * self.trait("food"))
        p.thirst = min(100.0, p.thirst + info.get("water", 0))
        if info.get("stamina"):
            self.health.stamina = min(100.0, self.health.stamina + info["stamina"])
        if info.get("hp") or info.get("heal") or info.get("cat") == "potion":
            self.fx("heal", p.x, p.y + 8, 1.2)
        if info.get("buff"):                      # v0.5.0 yemek güçlendirmesi (iksirle aynı sistem)
            k, v, dur = info["buff"]
            self.buffs[k] = [v, float(dur)]
            self.msg("%s: %s" % (info["name"], {"res_cold": "soğuğa dayanıklılık", "res_heat": "sıcağa dayanıklılık",
                                                "res_poison": "zehre direnç", "stamina_regen": "enerji yenilenmesi",
                                                "dmg": "güç", "light": "karanlıkta görüş"}.get(k, k)), 2.5)
        if info.get("region"):
            self._journal_mark("dishes", ITEMS[s[0]]["name"] if False else info["name"],
                               "Bölgesel yemek tadıldı: %s" % info["name"])
        if info.get("harm"):
            p.damage(info["harm"], "Çiğ et")
            self.msg("Çiğ et midene dokundu. Pişirmeyi dene.", 2.5)
        self.floater(p.x, p.y + 20, ("%s içtin" if info["cat"] == "drink" else "%s yedin") % info["name"])
        self.sound("eat")
        return True

    def placement_preview(self):
        it = self.selected_item()
        if not it or ITEMS[it]["cat"] != "placeable" or not ITEMS[it].get("place"):
            return None                       # kamp seti gibi tek seferde kurulan eşyalarda önizleme yok
        kind = ITEMS[it]["place"]
        tx, ty = self.front_tile()
        if ITEMS[it].get("boat"):             # v0.5.0 sal/tekne: yalnızca suya
            from .transport import BOATS
            t = self.world.tile_at(tx, ty)
            ok = t in (WATER, DEEP, MARSH) and (t != DEEP or BOATS[kind]["deep"]) and self.world.obj_at(tx, ty) is None
            return kind, tx, ty, ok
        return kind, tx, ty, self._placement_ok(kind, tx, ty)

    def _placement_ok(self, kind, tx, ty):
        if not self.world.can_place(kind, tx, ty):
            return False
        if OBJ_SPECS[kind]["block"]:
            x0, y0 = tx * TILE, ty * TILE
            p = self.player
            if x0 - p.radius < p.x < x0 + TILE + p.radius and y0 - p.radius < p.y < y0 + TILE + p.radius:
                return False
            for a in self.animals.animals:
                if x0 - a.radius < a.x < x0 + TILE + a.radius and y0 - a.radius < a.y < y0 + TILE + a.radius:
                    return False
        return True

    def place_selected(self):
        prev = self.placement_preview()
        if not prev:
            return False
        kind, tx, ty, ok = prev
        if not ok:
            self.msg("Buraya yerleştirilemez.", 1.5)
            return False
        it = self.selected_item()
        if not self.rules["creative"]:
            self.inventory.remove_from_slot(self.hotbar_index, 1)
        self.world.place(kind, tx, ty)
        self.v1035_placed(kind, tx, ty)
        self.burst((tx + 0.5) * TILE, (ty + 0.5) * TILE, (0.7, 0.55, 0.35), 5)
        self.msg("%s yerleştirildi." % item_name(it), 1.5)
        self.sound("place")
        self.note_build(kind, tx, ty)
        if kind == "campfire":
            self.tutorial.flag("fire")
        return True

    def drop_slot(self, idx, n=1):
        res = self.inventory.remove_from_slot(idx, n)
        if res:
            fx, fy = self.front_point(22)
            if self.world.collides(fx, fy, 4):
                fx, fy = self.player.x, self.player.y
            self.world.spawn_drop(res, fx, fy, delay=2.5)
            self.msg("%d %s yere bırakıldı." % (res[1], item_name(res[0])), 1.5)

    def destroy_slot(self, idx):
        """v0.3.2: eşyayı çantadan kalıcı olarak sil."""
        if not (0 <= idx < self.inventory.size) or not self.inventory.slots[idx]:
            return False
        s = self.inventory.slots[idx]
        self.inventory.slots[idx] = None
        self.inventory._changed()
        self.msg("%d %s silindi." % (s[1], item_name(s[0])), 1.5)
        return True

    def use_slot(self, idx):
        """v0.3.2: çantadaki eşyayı türüne göre kullan (ye/iç, iksir, kuşan, parşömen, su doldur);
        araç, silah ve yerleştirilebilirler hızlı erişim çubuğuna alınıp seçilir."""
        inv = self.inventory
        if not (0 <= idx < inv.size) or not inv.slots[idx]:
            return False
        it = inv.slots[idx][0]
        info = ITEMS[it]
        cat = info["cat"]
        if cat == "potion":
            return self.drink_potion(idx)
        if is_consumable(it):
            return self.eat(idx)
        if info.get("use") == "fill_water":
            return self.fill_bowl(idx)
        if it == "recipe_scroll" and hasattr(self, "use_scroll"):
            return self.use_scroll(idx)
        if self.equip_slot_for(it) is not None:
            return self.equip(idx)
        if idx < HOTBAR:
            self.hotbar_index = idx
            return True
        target = self.hotbar_index
        inv.swap(idx, target)
        self.msg("%s hızlı erişime alındı." % info["name"], 1.5)
        return True

    # ================================================================ üretim
    def near_station(self, station):
        if station is None:
            return True
        st = STATIONS[station]
        p = self.player
        r = st["range"] * TILE
        tx0, ty0 = int(p.x // TILE), int(p.y // TILE)
        rr = int(st["range"]) + 1
        for ty in range(ty0 - rr, ty0 + rr + 1):
            for tx in range(tx0 - rr, tx0 + rr + 1):
                obj = self.world.obj_at(tx, ty)
                if obj and obj["kind"] == st["object"]:
                    if math.hypot((tx + 0.5) * TILE - p.x, (ty + 0.5) * TILE - p.y) <= r:
                        return True
        return False

    def craft_status(self, rid):
        """'ok', 'materials', 'station' veya 'queue'."""
        r = self.recipe_by_id[rid]
        if r.get("hidden") and r["id"] not in getattr(self, "unlocked", ()):
            return "locked"
        if self.rules["creative"]:
            return "queue" if len(self.craft_queue) >= MAX_QUEUE else "ok"
        if not self.near_station(r["station"]):
            return "station"
        if not self.inventory.has_all(r["needs"]):
            return "materials"
        if len(self.craft_queue) >= MAX_QUEUE:
            return "queue"
        return "ok"

    def can_craft(self, rid):
        return self.craft_status(rid) == "ok"

    def craft(self, rid, count=1):
        """Malzemeleri hemen düşer ve istenen sayıda tarifi kuyruğa ekler."""
        try:
            count = max(1, min(int(count), MAX_QUEUE))
        except (TypeError, ValueError):
            count = 1
        st = self.craft_status(rid)
        r = self.recipe_by_id[rid]
        if st == "ok" and len(self.craft_queue) + count > MAX_QUEUE:
            st = "queue"
        if st == "ok" and not self.rules["creative"] and not self.inventory.has_all(
                {item_id: n * count for item_id, n in r["needs"].items()}):
            st = "materials"
        if st != "ok":
            self.msg({"station": "Bu tarif için %s yanında olmalısın." % STATIONS[r["station"]]["name"]
                      if r["station"] else "",
                      "materials": "Malzemeler yetersiz.",
                      "queue": "Üretim kuyruğu dolu."}[st], 1.8)
            return False
        if not self.rules["creative"]:
            for item_id, n in r["needs"].items():
                self.inventory.remove(item_id, n * count)
        self.craft_queue.extend([[rid, self.craft_time(r)] for _ in range(count)])
        # v0.5.0 PDF: pişirme istasyonunda yemek sesi
        self.sound("sfx_cook_sizzle" if r.get("station") in COOK_STATIONS else "craft")
        return True

    def craft_time(self, r):
        """v1.0.0.3.4: envanterde (el) üretimi en çok 1.5 sn, istasyonda tarifin süresi."""
        if self.rules["creative"]:
            return 0.2
        t = float(r.get("time", 1.0))
        return min(t, 1.5) if not r.get("station") else t

    def cancel_craft(self, index):
        if not 0 <= index < len(self.craft_queue):
            return False
        rid, _ = self.craft_queue.pop(index)
        p = self.player
        if self.rules["creative"]:
            return True
        for item_id, n in self.recipe_by_id[rid]["needs"].items():
            left = self.inventory.add(item_id, n)
            if left:
                self.world.spawn_drop([item_id, left], p.x, p.y, delay=2.5)
        self.msg("Üretim iptal edildi, malzemeler iade edildi.", 1.8)
        return True

    def update_crafting(self, dt):
        """Panel açıkken de çağrılır: üretim oyun duraklasa da sürer."""
        if not self.craft_queue:
            return
        job = self.craft_queue[0]
        job[1] -= dt
        if job[1] > 0:
            return
        self.craft_queue.pop(0)
        r = self.recipe_by_id[job[0]]
        info = ITEMS[r["out"]]
        if info["cat"] in ("weapon", "armor", "accessory") or (info.get("durability") and info.get("material")):
            left, drops, best = 0, [], 0
            for _ in range(r["n"]):                          # v1.0.0.3.4: her birime kendi niteliği
                meta = new_meta(r["out"], rng=self.rng)      # nadirlik ve nitelikler
                if info.get("bag_slots"):
                    meta["storage"] = [None] * int(info["bag_slots"])
                best = max(best, meta["r"])
                if self.inventory.add(r["out"], 1, meta=meta):
                    left += 1
                    drops.append([r["out"], 1, meta.get("md", info.get("durability") or 0), meta]
                                 if info.get("durability") else [r["out"], 1])
            if best >= 2:
                self.journal_event("%s üretildi: %s" % (RARITY[best]["name"], info["name"]))
            drop = drops
        else:
            left = self.inventory.add(r["out"], r["n"])
            drop = [[r["out"], left]] if left else []
        if left:
            p = self.player
            for d in drop:
                self.world.spawn_drop(d, p.x, p.y, delay=2.5)
            self.msg("Envanter dolu: %s yere bırakıldı." % item_name(r["out"]), 2.5)
        else:
            self.msg("%s üretildi." % item_name(r["out"]), 1.5)
        self.sound("sfx_cook_done" if r.get("station") in COOK_STATIONS else "place")
        self.quest_event("craft", r["out"], r["n"])
        self.stat_add("crafted", r["n"])
        self.v1035_crafted(r)
        if info.get("dish"):
            self.stat_add("dishes", r["n"])

    # ================================================================ sandık
    def chest_inventory(self, obj):
        rows = obj["data"].get("items", [])
        full = max([i + 1 for i, s in enumerate(rows) if s] or [0])
        inv = Inventory(max(STORAGE.get(obj["kind"], 24), full))       # yuva sayısı azalsa da eşya kaybolmaz
        inv.load_list(rows)
        return inv

    def store_chest(self, obj, inv):
        obj["data"]["items"] = inv.to_list()
        self.world.mark_changed(obj)

    # ================================================================ v0.0.4: inşa ve barınak
    def _init_v004(self):
        self.build = None            # {"piece", "rot", "cursor", "remove"}
        self.open_campfire = None
        self.sitting = None
        self.warm = False
        self.shelter = {"enclosed": False, "roof": 0.0, "sheltered": False}
        self._near_water = False
        self.spawn_bed = None

    def near_kind(self, kind, tiles):
        p = self.player
        r = int(tiles) + 1
        tx0, ty0 = int(p.x // TILE), int(p.y // TILE)
        for ty in range(ty0 - r, ty0 + r + 1):
            for tx in range(tx0 - r, tx0 + r + 1):
                o = self.world.obj_at(tx, ty)
                if o and o["kind"] == kind and \
                        math.hypot((tx + 0.5) * TILE - p.x, (ty + 0.5) * TILE - p.y) <= tiles * TILE:
                    if kind != "campfire" or o["state"] == "lit":
                        return o
        return None

    def update_status(self):
        """Saniyede bir: ısınma ve barınak durumu."""
        p = self.player
        self._biome = self.world.biome_at(int(p.x // TILE), int(p.y // TILE))
        self._near_water = self.world.water_near(p.x, p.y, 64)
        was_warm = self.warm
        self.warm = self.near_kind("campfire", 3.0) is not None or any(
            self.near_kind(k, 2.2) is not None for k in ("stove", "oven", "ember_grill"))
        if self.warm and not was_warm:
            self.msg("Ateşin yanında ısınıyorsun.", 1.5)
        tx, ty = int(p.x // TILE), int(p.y // TILE)
        closed, tiles = self.world.enclosed(tx, ty)
        roof = self.world.roof_coverage(tiles) if closed else 0.0
        sheltered = closed and roof >= 0.6
        if sheltered and not self.shelter["sheltered"]:
            self.msg("Barınaktasın.", 1.5)
        self.shelter = {"enclosed": closed, "roof": roof, "sheltered": sheltered}

    # --- yatak / sandalye / kamp ateşi
    def respawn_point(self):
        surf = getattr(self, "surface", self.world)
        bed = surf.objects.get(self.spawn_bed) if self.spawn_bed else None
        if bed:
            for dx, dy in ((0, -1), (1, 0), (-1, 0), (0, 1), (1, -1), (-1, -1), (1, 1), (-1, 1)):
                x, y = (bed["tx"] + dx + 0.5) * TILE, (bed["ty"] + dy + 0.5) * TILE
                if not surf.collides(x, y, self.player.radius):
                    return x, y
        cs = getattr(self, "custom_spawn", None)
        if cs:                                          # v1.0.0.3.4 Gerçekliği değiştir: doğma noktası
            return cs
        return surf.spawn_px

    def use_bed(self, bed):
        self.spawn_bed = bed["id"]
        if not self.rules.get("sleep_skip", True):
            self.msg("Doğma noktan bu yatak oldu. Bu dünyada gece uyuyarak atlanmıyor.", 2.5)
            return False
        if not self.is_night():
            self.msg("Doğma noktan bu yatak oldu. Geceleri burada uyuyabilirsin.", 2.5)
            return False
        return self.sleep(bed)

    def sleep_danger(self):
        p = self.player
        for a in self.animals.animals:
            if a.kind == "wolf" and math.hypot(a.x - p.x, a.y - p.y) < 350:
                self.msg("Yakında tehlike varken uyuyamazsın!", 2.5)
                return True
        return False

    def sleep_cold(self, kind):
        """Barınaksız uyku: gece 03:00'te soğuktan uyanılır (update_status'tan sonra çağrılır)."""
        return not self.shelter["sheltered"] and kind not in ("tent",) and (self.time > 0.6 or self.time < 0.13)

    def sleep_advance(self, cold_wake):
        """Dünya saatini uyanma saatine götürür; geçen saniyeyi döndürür."""
        target = 0.13 if cold_wake else 0.27
        secs = ((target - self.time) % 1.0) * C.DAY_LENGTH
        if self.time > target and target > 0.2 or (target <= 0.2 and self.time > 0.5):
            self.day += 1
        self.time = target
        self.play_time += secs          # yenilenme zamanlayıcıları ilerler
        return secs

    def sleep_rest(self, secs, cold_wake):
        """Uyuyan oyuncuya etkisi."""
        p = self.player
        p.hunger = max(10.0, p.hunger - C.HUNGER_DECAY * secs * 0.4)
        p.thirst = max(10.0, p.thirst - C.THIRST_DECAY * secs * 0.4)
        p.health = min(p.max_health, p.health + (10 if cold_wake else 30 * self.comfort_effects()["rest"]))
        self.health.sleep_progress(secs)
        if cold_wake:
            self.health.body_temp = min(self.health.body_temp, 35.4)
            self.health.cold_exposure += 45
            self.msg("Soğuktan uyandın! Çatılı, kapalı bir barınakta daha iyi uyursun.", 4)
        else:
            self.msg("Uyudun. %s sabahı." % self.date_text(), 3)
        self.sound("open")

    def sleep(self, bed):
        if self.sleep_danger():
            return False
        self.update_status()
        cold_wake = self.sleep_cold(bed.get("kind"))
        secs = self.sleep_advance(cold_wake)
        self.world.update_campfires(secs)
        self.sleep_rest(secs, cold_wake)
        return True

    def sit(self, chair):
        p = self.player
        p.x, p.y = (chair["tx"] + 0.5) * TILE, (chair["ty"] + 0.5) * TILE
        self.sitting = chair["id"]
        self.msg("Oturdun. Hareket edince kalkarsın.", 1.8)

    def campfire_action(self, obj, action):
        """action: 'fuel' | 'cook' | 'extinguish'"""
        if action == "fuel":
            fuel = "coal" if self.inventory.count("coal") > 0 else "wood"
            if self.inventory.count(fuel) <= 0:
                self.msg("Odun ya da kömür yok.", 1.5)
                return False
            amount = C.FUEL_PER_WOOD * (2 if fuel == "coal" else 1)       # kömür iki kat uzun yanar
            if obj["data"].get("fuel", 0) > C.MAX_FUEL - amount:
                self.msg("Ateş zaten dolu.", 1.5)
                return False
            self.inventory.remove(fuel, 1)
            obj["data"]["fuel"] = obj["data"].get("fuel", 0) + amount
            obj["state"] = "lit"
            self.world.lit_campfires.add(obj["id"])
            self.sound("fire")
            self.fx("fire", (obj["tx"] + 0.5) * TILE, obj["ty"] * TILE + 10, 0.9)
            return True
        if action == "cook":
            if obj["state"] != "lit":
                self.msg("Önce ateşi yak.", 1.5)
                return False
            raw, done = ("raw_meat", "cooked_meat") if self.inventory.count("raw_meat") > 0 else \
                ("raw_fish", "cooked_fish")
            if self.inventory.count(raw) <= 0:
                self.msg("Pişirecek çiğ et ya da balık yok.", 1.5)
                return False
            self.inventory.remove(raw, 1)
            if self.inventory.add(done, 1):
                self.world.spawn_drop([done, 1], self.player.x, self.player.y, delay=2.5)
            self.floater((obj["tx"] + 0.5) * TILE, (obj["ty"] + 1) * TILE,
                         "Et pişti!" if raw == "raw_meat" else "Balık pişti!")
            self.sound("sfx_cook_sizzle")                  # v0.5.0 PDF: pişirme sesi
            return True
        if action == "boil":
            if obj["state"] != "lit":
                self.msg("Önce ateşi yak.", 1.5)
                return False
            if self.inventory.count("bowl_water") <= 0:
                self.msg("Kaynatacak kase su yok.", 1.5)
                return False
            self.inventory.remove("bowl_water", 1)
            if self.inventory.add("boiled_water", 1):
                self.world.spawn_drop(["boiled_water", 1], self.player.x, self.player.y, delay=2.5)
            self.floater((obj["tx"] + 0.5) * TILE, (obj["ty"] + 1) * TILE, "Su kaynadı")
            self.sound("sfx_cook_boil")                    # v0.5.0 PDF: kaynama sesi
            return True
        if action == "extinguish":
            if obj["state"] != "lit":
                return False
            obj["state"] = ""
            obj["data"]["fuel"] = 0.0
            self.world.lit_campfires.discard(obj["id"])
            self.msg("Ateş söndürüldü.", 1.5)
            return True
        return False

    # --- inşa modu
    def build_toggle(self, on=None):
        on = (self.build is None) if on is None else on
        self.build = {"piece": None, "rot": 0, "cursor": None, "remove": False} if on else None
        if on:
            for it in BUILD_PIECES:
                if self.build_cost(it) is not None:
                    self.build["piece"] = it
                    break
            if self.build["piece"] is None:
                self.build["piece"] = BUILD_PIECES[0]

    def build_select(self, item_id):
        if self.build is not None:
            self.build["piece"] = item_id
            self.build["remove"] = False

    WALL_SIDES = (None, "s", "w", "n", "e", "sw", "se", "nw", "ne", "c")   # v1.0.0: L köşe varyantları
    WALL_SIDE_NAMES = {None: "Otomatik", "s": "Güney kenarı", "w": "Batı kenarı", "n": "Kuzey kenarı",
                       "e": "Doğu kenarı", "sw": "L köşe (GB)", "se": "L köşe (GD)", "nw": "L köşe (KB)",
                       "ne": "L köşe (KD)", "c": "Orta"}

    def wall_side_name(self, sd):
        """v1.0.0.3.4: kenar adı (eskiden aynı sözlük iki kez tanımlanıp '?' gösteriyordu)."""
        if sd in self.WALL_SIDE_NAMES:
            return self.WALL_SIDE_NAMES[sd]
        if sd and sd.startswith("x"):
            return "Köşe direği"
        if sd and all(c in "nswe" for c in sd):
            return "Duvar (%s)" % "+".join({"n": "K", "s": "G", "w": "B", "e": "D"}[c] for c in sd)
        return "Otomatik"

    def wall_side_for(self, tx, ty, rot):
        """v0.5.1: duvarın oturacağı kenar. rot 0 = otomatik: zemin döşeliyse zeminin bittiği kenara, zeminsiz
        karoda yanındaki zemine bakan kenara; ikisi de yoksa karo ortasına (komşularla köşe bağlar)."""
        sd = self.WALL_SIDES[rot % len(self.WALL_SIDES)] if rot else None
        if sd:
            return sd
        return self.world.auto_wall_side(tx, ty)          # v1.0.0: köşede L, çaprazda direk

    def placement_wall_side(self, tx, ty, rot):
        """v1.0.0.3.4: yerleştirilecek duvarın kenarı ve 'tek başına' mı. Zeminsiz ve komşusuz duvar karo ortasında
        asimetrik duruyordu: artık seçili karonun oyuncuya bakan kenarına oturur."""
        side = self.wall_side_for(tx, ty, rot)
        lone = side == "c" and rot % len(self.WALL_SIDES) == 0 and not any(self.world.wall_mask(tx, ty))
        if lone:
            p = self.player
            dx, dy = p.x - (tx + 0.5) * TILE, p.y - (ty + 0.5) * TILE
            side = ("e" if dx > 0 else "w") if abs(dx) > abs(dy) else ("n" if dy > 0 else "s")
        return side, lone

    @staticmethod
    def _merge_sides(a, b):
        """İki kenar kümesini birleştirir (ör. "s" + "e" -> "se"); orta ya da direk yeni kenarla değişir."""
        a = "" if (not a or a == "c" or a.startswith("x")) else a
        b = "" if (not b or b == "c" or b.startswith("x")) else b
        out = "".join(c for c in "nswe" if c in a or c in b)
        return out or "c"

    def _wall_join_ok(self, kind, tx, ty, rot):
        """Seçili karoda zaten kenar duvarı varsa ve yeni kenar henüz yoksa oraya eklenebilir."""
        if kind != "wood_wall":
            return False
        o = self.world.obj_at(tx, ty)
        if o is None or o["kind"] != "wood_wall":
            return False
        cur = self.world.wall_side(o)
        if cur == "c" or cur.startswith("x"):
            return False
        side, _lone = self.placement_wall_side(tx, ty, rot)
        if side == "c" or side.startswith("x"):
            return False
        return any(c not in cur for c in side)

    def build_rotate(self):
        if self.build is not None:
            n = len(self.WALL_SIDES) if self.build.get("piece") == "wood_wall" else 2   # duvar: oto, kenarlar, L, orta
            self.build["rot"] = (self.build["rot"] + 1) % n

    def build_set_remove(self, on):
        if self.build is not None:
            self.build["remove"] = on

    def build_set_cursor(self, tx, ty):
        if self.build is None:
            return False
        p = self.player
        if math.hypot((tx + 0.5) * TILE - p.x, (ty + 0.5) * TILE - p.y) > BUILD_RANGE:
            self.msg("Çok uzak. Yaklaş.", 1.2)
            return False
        self.build["cursor"] = (tx, ty)
        return True

    def build_target(self):
        cur = self.build and self.build.get("cursor")
        p = self.player
        if cur and math.hypot((cur[0] + 0.5) * TILE - p.x, (cur[1] + 0.5) * TILE - p.y) <= BUILD_RANGE:
            return cur
        return self.front_tile()

    def _remove_exact(self, item_id, n):
        inv = self.inventory
        for i in range(inv.size - 1, -1, -1):
            s_ = inv.slots[i]
            if n > 0 and s_ and s_[0] == item_id:
                t = min(n, s_[1])
                s_[1] -= t
                n -= t
                if s_[1] <= 0:
                    inv.slots[i] = None
        inv._changed()

    def build_wood(self):
        """v1.0.0 inşa malzemesi: None = otomatik (herhangi bir odun), ya da odun türü."""
        return (self.build or {}).get("wood")

    def build_uses_wood(self, item_id):
        r = self.recipe_by_id.get(item_id)
        return bool(r and "wood" in r["needs"])

    def build_cycle_wood(self):
        from .woods import WOOD_GROUP
        if self.build is None:
            return None
        opts = [None] + list(WOOD_GROUP)
        cur = self.build.get("wood")
        self.build["wood"] = opts[(opts.index(cur) + 1) % len(opts)] if cur in opts else None
        return self.build["wood"]

    def build_cost(self, item_id):
        """Önce hazır parça, yoksa tarif malzemeleri (adet başına). Karşılanamıyorsa None.
        v1.0.0: belirli bir odun türü seçildiyse parça o odundan yapılır (hazır parça kullanılmaz)."""
        if self.rules["creative"]:
            return {}
        wood = self.build_wood()
        use_type = wood is not None and self.build_uses_wood(item_id)
        if self.inventory.count(item_id) > 0 and not use_type:
            return {item_id: 1}
        r = self.recipe_by_id.get(item_id)
        if not r:
            return None
        need = {k: -(-v // r["n"]) for k, v in r["needs"].items()}
        if use_type:
            need[wood] = need.pop("wood")
            if wood == "wood":                     # yalnız sıradan Odun (grup değil)
                plain = sum(s[1] for s in self.inventory.slots if s and s[0] == "wood")
                return need if plain >= need["wood"] and self.inventory.has_all(
                    {k: v for k, v in need.items() if k != "wood"}) else None
        return need if self.inventory.has_all(need) else None

    def build_full_cost(self, item_id):
        r = self.recipe_by_id.get(item_id)
        return {k: -(-v // r["n"]) for k, v in r["needs"].items()} if r else {}

    def build_preview(self):
        if self.build is None or self.build["remove"]:
            return None
        kind = ITEMS[self.build["piece"]]["place"]
        tx, ty = self.build_target()
        ok = self._placement_ok(kind, tx, ty) or self._wall_join_ok(kind, tx, ty, self.build["rot"])
        reason = "" if ok else "Burası uygun değil"
        if ok and self.build_cost(self.build["piece"]) is None:
            ok, reason = False, "Malzeme yetersiz"
        return kind, tx, ty, ok, reason, self.build["rot"]

    def build_confirm(self):
        prev = self.build_preview()
        if not prev:
            return False
        kind, tx, ty, ok, reason, rot = prev
        if not ok:
            self.msg(reason + ".", 1.5)
            return False
        cost = self.build_cost(self.build["piece"])
        wood = self.build_wood() if self.build_uses_wood(self.build["piece"]) else None
        for it, n in cost.items():
            if it == "wood" and wood == "wood":
                self._remove_exact("wood", n)
            else:
                self.inventory.remove(it, n)
        self.world.place(kind, tx, ty, rot)                         # 1.0.0.4.3: duvar yalnız düz, köşeler ayrı parça (walls43)
        if wood or self.rules["creative"] and self.build_wood():
            o_ = self.world.obj_at(tx, ty) or self.world.floor_at(tx, ty) or self.world.roof_at(tx, ty)
            if o_ is not None and (o_["kind"] == kind or kind == "wood_corner" and o_["kind"] == "wood_wall"):
                o_["data"]["wood"] = self.build_wood()          # v1.0.0: odun türü görünüşe yansır
        self.note_build(kind, tx, ty)
        if not any(e[2].startswith("İlk yapı") for e in self.journal["events"]):
            self.journal_event("İlk yapı kuruldu: %s" % item_name(self.build["piece"]))
        self.burst((tx + 0.5) * TILE, (ty + 0.5) * TILE, (0.7, 0.55, 0.35), 5)
        self.sound("place")
        return True

    def build_remove_target(self):
        tx, ty = self.build_target()
        w = self.world
        for getter in (w.obj_at, w.roof_at, w.floor_at):
            o = getter(tx, ty)
            if o and o["kind"] in STRUCTURES:
                return o
        return None

    def build_remove(self):
        obj = self.build_remove_target()
        if obj is None:
            self.msg("Burada kaldırılabilecek bir yapı yok.", 1.5)
            return False
        return self._demolish(obj)

    def _demolish(self, obj):
        cx, cy = (obj["tx"] + 0.5) * TILE, (obj["ty"] + 0.5) * TILE
        if obj["kind"] in STORAGE:
            for s in obj["data"].get("items", []):
                if s:
                    self.world.spawn_drop(list(s), cx, cy, delay=0.6,
                                          vx=self.rng.uniform(-40, 40), vy=self.rng.uniform(-40, 40))
        if obj["id"] == self.spawn_bed:
            self.spawn_bed = None
        if self.sitting == obj["id"]:
            self.sitting = None
        if self.open_chest is obj:
            self.open_chest = None
        self.world.remove_object(obj)   # nesne silindiği için ikinci kez iade imkânsız
        item_id = obj["kind"]
        if self.inventory.add(item_id, 1):
            self.world.spawn_drop([item_id, 1], cx, cy, delay=0.4)
        self.burst(cx, cy, (0.6, 0.45, 0.3), 6)
        self.msg("%s kaldırıldı, parça iade edildi." % item_name(item_id), 1.5)
        self.sound("crumble")
        return True

    # ================================================================ 0.0.6 Beta
    def _init_beta(self):
        self.running = False
        self.game_over = False
        if not hasattr(self, "journal"):
            self.journal = {"biomes": {}, "creatures": {}, "items": {}, "events": [], "depths": {}}
        self._journal_t = 0.0

    def set_option(self, key, value):
        """Yaratıcı modda açlık/tehdit anahtarları."""
        if self.mode != "creative":
            return False
        self.options[key] = bool(value)
        self.rules = rules_for(self.mode, self.options)
        return True

    def creative_supply(self):
        """Yaratıcı: temel malzemelerden birer yığın verir."""
        if not self.rules["creative"]:
            return False
        for it in ("wood", "stone", "fiber", "rope", "berry", "cooked_meat"):
            self.inventory.add(it, 50)
        return True

    # --- keşif günlüğü ve koleksiyon
    def journal_event(self, text):
        ev = self.journal["events"]
        ev.append([self.day, self.clock_text().split("  ")[-1], text])
        from .journal_places import note_event        # v0.5.0 PDF: günlük kaydına konum
        note_event(self, ev[-1][0], ev[-1][1], text)
        if len(ev) > 200:
            del ev[: len(ev) - 200]

    def _journal_mark(self, kind, key, label=None):
        book = self.journal.setdefault(kind, {})
        if key not in book:
            book[key] = self.day
            if kind != "items":
                from .journal_places import note_mark     # v0.5.0 PDF: keşif konumu
                note_mark(self, kind, key)
            if label:
                self.journal_event(label)
                self.msg("Günlüğe eklendi: %s" % label.split(": ")[-1], 2.5)
            return True
        return False

    def update_journal(self):
        p = self.player
        b = self.world.biome_at(int(p.x // TILE), int(p.y // TILE))
        if getattr(self, "ever", None):                     # 1.0.0.4.3 Tarım ve Doğa: bölgenin kendi adı
            self._journal_mark("biomes", b, "Yeni yer keşfedildi: %s" % self.biome_name())
        elif BIOMES[b]["special"]:
            if self._journal_mark("biomes", b, "Nadir bölge keşfedildi: %s" % BIOMES[b]["name"]):
                self.msg("Nadir bir bölge buldun: %s!" % BIOMES[b]["name"], 4)
                self.sound("craft")
        else:
            self._journal_mark("biomes", b, "Yeni bölge keşfedildi: %s" % BIOMES[b]["name"])
        for a in self.animals.animals:
            if (a.x - p.x) ** 2 + (a.y - p.y) ** 2 < 320 ** 2:
                self._journal_mark("creatures", a.kind, "Yeni canlı görüldü: %s" % SPECS[a.kind]["name"])
        for s in self.inventory.slots:
            if s:
                self._journal_mark("items", s[0])

    def journal_dump(self):
        return self.journal

    def journal_load(self, data):
        j = {"biomes": {}, "creatures": {}, "items": {}, "events": [], "depths": {}, "villages": {},
             "communities": {}, "pets": {}, "trust": {}, "rare": {},
             # v0.5.0 keşif günlüğü kitapları
             "fish": {}, "plants": {}, "artifacts": {}, "minerals": {}, "dishes": {}, "world_events": {},
             "weather": {}, "where": {}}
        for k in j:
            if isinstance(data.get(k), type(j[k])):
                j[k] = data[k]
        self.journal = j

    # ================================================================ kayıt
    # ================================================================ v0.4.0: köy nesneleri, ağıl, balıkçılık
    def _interact_village(self, obj):
        d = obj["data"]
        vid = d.get("vid")
        if obj["kind"] == "v_block":
            o = self.world.obj_at(*d["of"]) if d.get("of") else None
            if o is not None and o is not obj and o["kind"] != "v_block":
                obj = o
        role = (obj["data"].get("role") or "")
        st = self.vstates.get(vid)
        if obj["data"].get("creative") and st is None:            # v0.6.0: yaratıcıda yerleştirilen hazır yapı
            if obj["kind"] in ("v_well", "v_oasis_well"):
                self.drink_from_well()
            else:
                self.msg("%s (yaratıcı yapı)" % obj["data"].get("name", "Yapı"), 2)
            return
        if st is None:
            self.msg("Köy sakinleri seni henüz tanımıyor.", 2)
            return
        lay = self.lay_of(vid)
        name = lay["v"]["name"] if lay else "Köy"
        k = obj["kind"]
        if k == "v_crop":
            self.water_crop(obj)
        elif k in ("v_board", "v_barn"):
            self.ui_request = ("village", vid)
        elif role.startswith("work:merchant") or k == "v_stall":
            npc = next((self.npcs[i] for i in st["npcs"] if i in self.npcs and self.npcs[i].prof in
                        ("merchant", "ash_guide", "glow_sage")), None)
            if npc is not None and npc in self.active_npcs and not npc.inside and npc.state != "sleep":
                self.ui_request = ("trade", npc.id)
            else:
                self.msg("Tezgâh boş; tüccar şu an başka yerde (sabah-akşam arası çalışır).", 2.5)
        elif k in ("v_well", "v_oasis_well"):
            it = self.selected_item()
            if it == "wooden_bowl":
                self.fill_bowl(self.hotbar_index) if self._well_fill() else None
            else:
                self.drink_from_well()
        elif k == "v_house":
            owners = [self.npcs[i].name for i in st["npcs"] if i in self.npcs and
                      tuple(self.npcs[i].d["home"]) == (obj["tx"], obj["ty"] - 1)]
            self.msg(("%s ailesinin evi." % " ve ".join(owners)) if owners else "Boş bir ev; köy büyüyünce biri yerleşir.",
                     2.5)
        elif k == "v_tower":
            self.msg("Gözetleme kulesi: bekçiler buradan köyü korur. Hasar: %%%d" % st.get("damage", 0), 2.5)
        else:
            self.msg("%s · %s" % (name, {"v_fence": "Köy çiti", "v_lamp": "Köy feneri", "v_banner": "Köy sancağı",
                                         "v_station": "Atölye"}.get(k, "Köy yapısı")), 2)

    def _well_fill(self):
        return True

    def drink_from_well(self):
        p = self.player
        if p.thirst >= C.FULL_LEVEL:
            self.msg("Susamadım; şimdi içmeme gerek yok.", 1.8)
            return
        p.thirst = min(100.0, p.thirst + 35)
        self.floater(p.x, p.y + 20, "Kuyudan temiz su içtin")
        self.sound("drink")

    def fill_pen(self, obj):
        it = self.selected_item()
        d = obj["data"]
        if obj["kind"] == "feeder":
            if it in ("bowl_water", "boiled_water"):
                return False
            info = ITEMS[it]
            if not info.get("food") and it != "fiber":
                return False
            if d.get("food", 0) >= 30:
                self.msg("Yemlik dolu.", 1.5)
                return True
            n = min(self.inventory.slots[self.hotbar_index][1], 30 - d.get("food", 0))
            self.inventory.remove_from_slot(self.hotbar_index, n)
            d["food"] = d.get("food", 0) + n
            self.msg("Yemliğe %d %s koydun (%d porsiyon)." % (n, info["name"], d["food"]), 2)
            self.sound("place")
            return True
        if it not in ("bowl_water", "boiled_water"):
            return False
        if d.get("water", 0) >= 20:
            self.msg("Suluk dolu.", 1.5)
            return True
        self.inventory.remove_from_slot(self.hotbar_index, 1)
        self.give({"wooden_bowl": 1})
        d["water"] = min(20, d.get("water", 0) + 5)
        self.msg("Suluk dolduruldu (%d)." % d["water"], 2)
        self.sound("drink")
        return True

    # ================================================================ v0.5.0 etkileşimleri
    def front_farmland(self):
        w = self.world
        for t in (self.front_tile(), (int(self.player.x // TILE), int(self.player.y // TILE))):
            f = w.floor_at(*t)
            if f is not None and f["kind"] == "farmland":
                return f
        return None

    def _use_v050(self, it, info):
        """Kullan: tarım araçları, tohum, gübre, kazı araçları, kamp seti, sal/tekne, sergi, kozmetik eşya."""
        idx = self.hotbar_index
        it, tid = tool_base(it), it
        f = self.front_farmland()
        obj = self.find_target_object()
        if obj is not None and obj["kind"] in DISPLAYS and info["cat"] not in ("placeable",) and \
                it not in ("hoe", "watering_can", "sickle", "pruning_shears", "shovel", "brush"):
            return self.display_put(obj, idx)
        if obj is not None and obj["kind"] in ("raft", "boat") and (it == "wood" or info.get("wood")):
            return self.repair_boat(obj, idx)
        if it == "hoe":
            if f is not None:
                if f["data"].get("crop"):
                    return self.harvest(f, None)
                self.msg("Burası zaten sürülmüş. Tohum seçip Kullan.", 1.8)
                return True
            ok = self.till(*self.front_tile())
            if ok:
                self._wear(idx)
            return True
        if it == "watering_can":
            if f is not None:
                return self.water_crop_at(f, idx)
            if obj is not None and obj["kind"] == "v_crop":
                return False
            if self.fill_can(idx):
                return True
            self.msg("Tarlaya bakarak sula ya da suya yaklaşıp doldur.", 2)
            return True
        if it in ("bowl_water", "boiled_water") and f is not None and f["data"].get("crop"):
            return self.water_crop_at(f, idx)
        if it == "sickle":
            if f is not None and f["data"].get("crop"):
                if self.harvest(f, tid) and f["data"].get("g", 0) < 1.0:
                    self._wear(idx)
                return True
            return False
        if it == "pruning_shears" and f is not None and f["data"].get("crop"):
            return self.prune(f, idx)
        if it in ("compost", "manure") and f is not None:
            return self.fertilize(f, idx)
        if info.get("seed"):
            if f is None:
                self.msg("Tohumu ekmek için sürülmüş bir tarlaya bak (Çapa ile sür).", 2.2)
                return True
            return self.plant(f, it)
        if it in ("shovel", "brush"):
            if obj is not None and obj["kind"] == "dig_site":
                return self.dig_site(obj, it)
            self.msg("Kazı alanına (höyük) bakarak kullan.", 1.8)
            return True
        if info.get("camp"):
            return self.deploy_camp()
        if info.get("boat"):
            return self.place_boat(idx)
        if info.get("cosmetic_item"):
            from .transport import UNLOCK_BY_ITEM
            c = UNLOCK_BY_ITEM.get(it)
            if c and c not in self.cosmetics:
                self.cosmetics.add(c)
                self.msg("Yeni görünüm açıldı: Duraklat > Karakter.", 3)
            else:
                self.msg("Bu görünüm açık. Duraklat > Karakter'den seçebilirsin.", 2.5)
            return True
        return False

    def _interact_v050(self, obj):
        k = obj["kind"]
        if k == "dig_site":
            t = tool_base(self.selected_item())
            return self.dig_site(obj, t if t in ("shovel", "brush") else None)
        if k in DISPLAYS and not self._demolish_tool():
            return self.display_take(obj)
        if k == "camp_flag":
            self.pack_camp(obj)
            return True
        if k in ("tent", "bedroll"):
            self.use_bed(obj)
            return True
        if k in ("raft", "boat"):
            if ITEMS.get(self.selected_item() or "", {}).get("wood") or self.selected_item() == "wood":
                return self.repair_boat(obj, self.hotbar_index)
            if self._demolish_tool():
                self.world.remove_object(obj)
                self.give({k: 1})
                self.boat_items_drop(obj)                  # v1.0.0.3.8: teknenin deposundakiler çantaya/yere
                self.msg("%s toplandı." % ITEMS[k]["name"], 1.8)
                return True
            self.board(obj)
            return True
        if k == "meteor_rock":
            if self._hit_resource(obj, "pickaxe", False, "Meteor taşını kırmak için kazma gerekli."):
                cx, cy = (obj["tx"] + 0.5) * TILE, (obj["ty"] + 0.5) * TILE
                self.world.remove_object(obj)
                self.drop_items({"meteor_fragment": self.rng.randint(2, 4), "iron_ore": 2}, cx, cy)
                self.event_participate("meteor")
                self.msg("Meteor taşı parçalandı!", 2)
            return True
        return False

    def _v050_second(self):
        """Saniyede bir: ev konforu, meteor etkinliği, envanterdeki kozmetik eşyalar."""
        self._v5t = getattr(self, "_v5t", 0) + 1
        if self._v5t % 3 == 0:
            self._comfort = self.comfort()[0]
            self._comfort_best = max(self._comfort_best, self._comfort)
        if self.event_id() == "meteor" and self._meteor_day != self.day and getattr(self, "depth", 0) == 0 \
                and 0.75 < self.time < 0.95:
            self._meteor_day = self.day
            p = self.player
            for _ in range(30):
                a = self.rng.uniform(0, math.tau)
                r = self.rng.uniform(8, 18)
                tx, ty = int(p.x // TILE + math.cos(a) * r), int(p.y // TILE + math.sin(a) * r)
                if self.world.can_place("meteor_rock", tx, ty) and not self.world.tile_blocked(tx, ty) and \
                        self.world.tile_at(tx, ty) not in (WATER, DEEP, MARSH, LAVA):
                    self.world.place("meteor_rock", tx, ty)
                    self.map_markers.append({"tx": tx, "ty": ty, "layer": 0, "kind": "custom",
                                             "label": "Meteor"})
                    self.msg("Gökten bir meteor düştü! Haritada işaretlendi.", 4)
                    self.sound("hit")
                    break

    def boss_beaten(self, bid):
        return bool(self.boss_state.get(bid, {}).get("defeated"))

    def to_save(self):
        with self.acting(self.host_actor):
            d = self._to_save()
        guests = dict(getattr(self, "saved_guests", {}))
        for a in self.guests.values():
            guests[a.name] = self.guest_dump(a)
        if guests:
            d["guests"] = guests
        if getattr(self, "mp_access", None):              # 1.0.0.4 şifreli dünya (yalnız sahibin kaydında)
            d["mp_access"] = self.mp_access
        return d

    def _layer_runtime_dump(self):
        registry = getattr(self, "layer_runtimes", None)
        if registry is None:
            return {}
        current = registry.for_actor(self.host_actor)
        if current.depth == int(self.depth):
            current.capture_from(self)
        return {str(depth): registry.get(depth).to_save() for depth in registry.depths()}

    def _to_save(self):
        return {
            "game_version": C.VERSION,
            "worldgen_version": self.surface.gen_version,
            # v0.6.0: gerçek başlangıç biyomu, başlangıç koordinatları, kurallar özeti (doğrulama için)
            "start_biome": getattr(self.surface, "start_biome", None) or self.surface.biome_at(
                *getattr(self.surface, "spawn_tile", (0, 0))),
            "start_tile": list(getattr(self.surface, "spawn_tile", (0, 0))),
            "creative_edits": getattr(self, "edit_history_meta", {}),
            "creative_state": self.creative_save(),
            "world_info": self.world_info,
            "seed": self.seed,
            "time": self.time,
            "day": self.day,
            "play_time": self.play_time,
            "mode": self.mode,
            "options": self.options,
            "mods": self.mods,
            "mods_off": sorted(self.mods_off),
            "tutorial": self.tutorial.to_save(),
            "deep_sleep": dict(self.deep_sleep),
            "mana": round(getattr(self.player, "mana", C.MANA_BASE), 2),
            "skills": self.skills_save(),
            "world_name": self.world_name,
            "journal": self.journal_dump(),
            "player": self.player.to_dict(),
            "inventory": self.inventory.to_list(),
            "hotbar_index": self.hotbar_index,
            "world": self.surface.to_save(),
            "underground": self.underground_dump(),
            "layer_runtimes": self._layer_runtime_dump(),
            "combat": self.combat_dump(),
            "bosses": self.boss_dump(),
            "animals": self.animals.to_list(),
            "craft_queue": self.craft_queue,
            "spawn_bed": self.spawn_bed if self.spawn_bed in self.surface.objects else None,
            "health": self.health.to_dict(),
            "villages": self.villages_dump(),
            "pets": self.pets_dump(),
            "seed_genes": self.__dict__.get("seed_genes", {}),
            "fires": self.fires_dump() if getattr(self, "depth", 0) == 0 or not hasattr(self, "surface")
            else {"burn": {}, "recover": dict(self.surface.__dict__.get("fires", {}).get("recover", {}))},
            "v050": self.v050_dump(),
            "eco": {"hunted": hunted_dump(self.animals.hunted),
                    "rare": sorted(self.animals._seen_rare)},
        }

    def _rebuild_regrow(self):
        """v0.0.1 kayıtlarında toplanmış kaynaklar için yenilenme kuyruğu oluşturur."""
        w = self.world
        now = self.play_time
        for oid in list(w.removed):
            _, tx, ty = oid.split(":")
            kind = w.gen_object_kind(int(tx), int(ty), w.tile_at(int(tx), int(ty)))
            if kind in ("tall_grass", "mushroom", "pebble"):
                w.schedule(now, REGROW[kind], oid, "respawn")
        for obj in w.objects.values():
            if obj["kind"] == "stump" and obj["id"].startswith("g:"):
                w.schedule(now, REGROW["tree"], obj["id"], "tree")
            elif obj["kind"] in BUSH_KINDS and obj["state"] in ("picked", "bare"):
                w.schedule(now, REGROW["bush"], obj["id"], "bush")

    @classmethod
    def from_save(cls, data):
        g = cls.__new__(cls)
        g.seed = int(data["seed"])
        g.mode = data.get("mode", "infinite")
        if g.mode not in MODES:
            g.mode = "infinite"          # v0.1.0 ve öncesi: "infinite_survival"
        g.options = dict(data.get("options", {}))
        g._set_mods(data.get("mods", {}), data.get("mods_off"))
        from .tutorial import Tutorial
        g.tutorial = Tutorial(data.get("tutorial"))
        ds = data.get("deep_sleep") or {}
        g.deep_sleep = {"used": int(ds.get("used", 0)), "on": bool(ds.get("on")), "idle": float(ds.get("idle", 0.0))}
        g.rules = rules_for(g.mode, g.options)
        g.creative_load(data.get("creative_state"))        # v1.0.0.3.4: Gerçekliği değiştir her modda kayıtlı
        g.world_name = data.get("world_name") or "Dünya %d" % (g.seed % 10000)
        g.rng = random.Random(g.seed ^ 0x5EED ^ int(data.get("play_time", 0)))
        g.world = World(g.seed, data.get("worldgen_version", 1), scarcity=g.rules["scarcity"],
                        saved=data.get("world", {}), opts=dict(g.options, _sefer=g.mode == "sefer", _easy=g.mode == "easy", _farm=g.mode == "farm", _apocalypse=g.rules.get("apocalypse", False) or
                                                            bool(g.options.get("gen_apocalypse"))))
        g.world.vlevels = {vid: int(st.get("level", 1)) for vid, st in
                           (data.get("villages", {}).get("states") or {}).items() if isinstance(st, dict)}
        g.world_info = data.get("world_info", {})
        g.world.apply_save(data.get("world", {}))
        g.player = Player(*g.world.spawn_px)
        g.player.load(data["player"])
        g.skills_load(data.get("skills"))                   # v1.0.0.3.4 yetenekler ve mana
        g.player.mana = min(g.player.max_mana, float(data.get("mana", C.MANA_BASE)))
        g.world.ensure_chunks(g.player.x, g.player.y, C.CHUNK_LOAD_R, C.CHUNK_KEEP_R, budget=99)
        g.inventory = Inventory(INV_SIZE)
        g.inventory.load_list(data.get("inventory", []))
        g.hotbar_index = int(data.get("hotbar_index", 0)) % HOTBAR
        g.time = float(data.get("time", C.START_TIME)) % 1.0
        g.day = int(data.get("day", 1))
        g.play_time = float(data.get("play_time", 0))
        g.animals = AnimalManager(g)
        g.animals.load_list(data.get("animals", []))
        eco_d = data.get("eco", {})
        g.animals.hunted = hunted_load(eco_d.get("hunted", []))
        g.animals._seen_rare = set(eco_d.get("rare", []))
        g.messages, g.floaters, g.particles, g.hit_fx = [], [], [], {}
        g.dead = False
        g.death_cause = ""
        g.open_chest = None
        g.interact_held = False
        g._warned = set()
        g.sounds = []
        g._regrow_t = 0.0
        g.open_craft = False
        g.craft_queue = [[r, float(t)] for r, t in data.get("craft_queue", []) if r in g.recipe_by_id]
        g._init_v004()
        g.spawn_bed = data.get("spawn_bed")
        g.health = Health(g)
        g.health.load(data.get("health", {}))
        g._init_beta()
        g.journal_load(data.get("journal", {}))
        g._init_underground(data.get("underground", {}))
        g._init_combat(data.get("combat", {}))
        g._init_bosses(data.get("bosses", {}))
        g._init_actors()
        g.mp_access = data["mp_access"] if isinstance(data.get("mp_access"), dict) else {}
        g.saved_guests = {k: v for k, v in data.get("guests", {}).items() if isinstance(v, dict)}
        g._init_villages(data.get("villages", {}))
        g._init_pets(data.get("pets", []))
        active_layer_pets = [animal for animal in g.animals.animals if animal.pet]
        g._init_layer_runtimes()
        for depth_key, runtime_data in data.get("layer_runtimes", {}).items():
            try:
                depth = int(depth_key)
                if depth < 0 or not isinstance(runtime_data, dict):
                    continue
                runtime = g.layer_runtimes.get(depth)
                runtime.load_save(runtime_data, g)
                if depth == int(g.depth) and "animal_hunted" not in runtime_data:
                    runtime.animals.hunted = dict(g.animals.hunted)
                    runtime.animals._seen_rare = set(g.animals._seen_rare)
            except (TypeError, ValueError):
                continue
        # Loading runtime snapshots replaces their owned state, so rebind the host's
        # active layer before the first update (legacy saves may not have timer fields).
        g.layer_runtimes.for_actor(g.host_actor).bind_to(g)
        # Pet records are stored separately from layer runtime animal snapshots.
        g.animals.animals.extend(active_layer_pets)
        fd = data.get("fires")
        if isinstance(fd, dict):                       # v1.0.0 yangın / toparlanma (yüzey dünyası)
            sw = getattr(g, "surface", None) or g.world
            sw.fires = {"burn": {k: float(v) for k, v in fd.get("burn", {}).items()},
                        "recover": {k: v for k, v in fd.get("recover", {}).items() if isinstance(v, dict)}, "n": 0}
        sg = data.get("seed_genes")
        if isinstance(sg, dict):                       # v1.0.0 tohum soyları
            from .genetics import _clamp
            g.seed_genes = {c: {k: _clamp(float(v)) for k, v in gd.items() if isinstance(v, (int, float))}
                            for c, gd in sg.items() if isinstance(gd, dict)}
        g.fishing = None
        g._init_v050(data.get("v050"))
        if data.get("_rebuild_regrow"):
            g._rebuild_regrow()
        if g.player.health <= 0:
            g.respawn()
        return g


_v110_post_install(Game)
# v1.0.0.3.6: sıvılar, yükseklik sıcaklığı, tehlike ayarı, nadir bitkiler, teraryum, istasyon üretimi (game/v1036.py)
from .v1036 import install as _v1036_install  # noqa: E402
_v1036_install(Game)
# v1.0.0.3.7: hata düzeltmeleri, yerleşimler, ticaret yolları, loncalar (game/v1037)
from .v1037 import install as _install_v1037  # noqa: E402
_install_v1037(Game)
# v1.0.0.3.8: Hileler > ölüm sebepleri ve durumlar için 5 kademe (game/v1038_causes.py)
from .v1038_causes import install as _install_v1038_causes, factor as _cause_f  # noqa: E402
_install_v1038_causes(Game)
# v1.0.0.3.8: Yaratıcı mod — ölümsüz, çubuklar yok, 2 vuruşta kırma, gece aydınlık, canlılar kaçmaz (game/v1038_creative.py)
from .v1038_creative import install as _install_v1038_creative, install_animals as _install_v1038_cr_animals  # noqa: E402
from .entities import AnimalManager as _AM38  # noqa: E402
_install_v1038_creative(Game)
_install_v1038_cr_animals(_AM38)
# v1.0.0.3.8: envanterde Alet ve İhtiyaç yuvaları, kendiliğinden alet seçimi ve yeme/içme (game/v1038_kit.py)
from .v1038_kit import install as _install_v1038_kit  # noqa: E402
_install_v1038_kit(Game)
# 1.0.0.3.9: kitaba büyü yazma, Ustalık Kitabı tarifleri, bedensel uyarlanma (game/v1039)
from .v1039 import install as _install_v1039  # noqa: E402
_install_v1039(Game)
# 1.0.0.4: Yirmi Dört Diyar (game/v1040)
from .v1040 import install as _install_v1040  # noqa: E402
_install_v1040(Game)
# 1.0.0.4.1: Karanlık Derinlikler (game/v1041)
from .v1041 import install as _install_v1041  # noqa: E402
_install_v1041(Game)
# 1.0.0.4.2: Kayıp Tapınaklar (game/v1042)
from .v1042 import install as _install_v1042  # noqa: E402
_install_v1042(Game)
# 1.0.0.4.3: Dişli ve Yol (game/v1043)
from .v1043 import install as _install_v1043  # noqa: E402
_install_v1043(Game)
# 1.0.0.4.4: Kuşatma (game/v1044)
from .v1044 import install as _install_v1044  # noqa: E402
_install_v1044(Game)
