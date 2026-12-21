"""v1.0.0.3.5: v1.0.0 Final ve v1.0.1 PDF sistemlerini Game'e bağlayan karışım (mixin).

Kirlilik, boss alanları ve terk edilmiş kamplar, özel mağara keşfi, yeraltı tehlike uyarıları, biyom müziği, yeni görev
türleri ve yeraltı canlısı gözlemi burada toplanır; game_state.py yalnızca birkaç satırla bu karışımı çağırır.
Kayıt: v050 sözlüğü içindeki "v1035" anahtarı (eski kayıtlarda yoksa varsayılanlarla başlar)."""

from .config import TILE
from .pollution import PollutionMixin, FILTERS
from .map_markers import MapMarkerMixin
from .biome_music import MusicDirector, pick as music_pick
from . import achievements_v1035 as _ach  # noqa: F401  (yeni başarımlar ve istatistikler)
from . import quests_v100

FILTER_SCAN = 10.0          # sn: filtre ve kamp ateşi taraması


class V1035Mixin(PollutionMixin, MapMarkerMixin):

    def _init_v1035(self, data=None):
        d = dict(data or {})
        self._init_pollution(d.get("poll"))
        self._init_mapmarks(d.get("marks"))
        self.caves_found = set(d.get("caves", []))
        self.fauna_known = set(d.get("fauna", []))
        self.music = MusicDirector()
        self._v1035_scan = 0.0
        self._cave_here = None
        from .special_caves import HazardTracker
        self.hazards = HazardTracker(d.get("hz"))
        self.cave_fx = {}
        from .crane import CraneNetwork
        self.crane_net = CraneNetwork(d.get("crane"))

    def v1035_dump(self):
        return {"poll": self.pollution_dump(), "marks": self.mapmarks_dump(), "caves": sorted(self.caves_found),
                "fauna": sorted(self.fauna_known),
                "hz": self.hazards.dump(), "crane": self.__dict__["crane_net"].dump()
                if "crane_net" in self.__dict__ else {}}

    # ------------------------------------------------------------ 1 sn döngüsü
    def v1035_second(self):
        if getattr(self, "is_client", False):
            return
        self._v1035_scan -= 1.0
        if self._v1035_scan <= 0:
            self._v1035_scan = FILTER_SCAN
            self._scan_pollution_objects()
        self.update_pollution(1.0)
        self.scan_map_points()
        self._cave_tick()
        self._expire_event_quests()

    def _scan_pollution_objects(self):
        surf = getattr(self, "surface", self.world)
        filt = {}
        for o in surf.objects.values():
            k = o["kind"]
            if k in FILTERS:
                key = (o["tx"] // 32, o["ty"] // 32)
                f = filt.setdefault(key, {})
                f[k] = f.get(k, 0) + 1
        self.pollution.filters = filt
        for oid in list(getattr(surf, "lit_campfires", ())):
            o = surf.objects.get(oid)
            if o is not None:
                self.pollution.emit("campfire", o["tx"], o["ty"], FILTER_SCAN)

    def _cave_tick(self):
        if getattr(self, "depth", 0) <= 0 or not hasattr(self.world, "cave_type"):
            self._cave_here = None
            self.cave_fx = {}
            self.hazards.tick(1.0, None)
            return
        from .special_caves import CAVE_TYPES
        p = self.player
        tx, ty = int(p.x // TILE), int(p.y // TILE)
        ct = self.world.cave_type(tx, ty)
        if ct != self._cave_here:
            self._cave_here = ct
            info = CAVE_TYPES.get(ct, {})
            if ct not in self.caves_found:
                self.caves_found.add(ct)
                self.stat_set("special_caves", len(self.caves_found))
                self.msg("Yeni mağara türü: %s. %s" % (info.get("name", ct), info.get("desc", "")), 4)
                if hasattr(self, "_journal_mark"):
                    self._journal_mark("biomes", "cave_" + ct, "Mağara keşfedildi: %s" % info.get("name", ct))
                if info.get("rare"):
                    self.sound("discover")
            haz = info.get("hazards") or []
            if haz:
                from .special_caves import HAZARDS
                names = [HAZARDS[h]["name"] for h in haz if h in HAZARDS]
                if names:
                    self.msg("Dikkat: %s" % ", ".join(names), 3)
        self._apply_hazards(ct)

    def _apply_hazards(self, ct):
        """Tehlikeler önce uyarır; bekleme süresinden sonra hafif etkiler. Koruma (iksir, giysi, ışık) etkiyi kaldırır."""
        from . import config as C
        prot = [k for k in ("res_heat", "res_cold", "res_poison", "def") if self.stat(k) > (2 if k == "def" else 0.1)]
        if self.stat("light") > 0:
            prot.append("light")
        light = float(self.player_light()) if hasattr(self, "player_light") else 0.0
        out = self.hazards.tick(1.0, ct, prot, light)
        for m in out["warn"]:
            self.msg(m, 3.5)
            self.sound("warn")
        fx = out["effects"]
        self.cave_fx = fx
        if getattr(self, "ghost", False) or self.rules.get("creative"):
            return
        p = self.player
        h = self.health
        if fx.get("thirst_mult", 1.0) > 1.0:
            p.thirst = max(0.0, p.thirst - C.THIRST_DECAY * (fx["thirst_mult"] - 1.0))
        if fx.get("hunger_mult", 1.0) > 1.0:
            p.hunger = max(0.0, p.hunger - C.HUNGER_DECAY * (fx["hunger_mult"] - 1.0))
        if fx.get("stamina_mult", 1.0) < 1.0 and hasattr(h, "stamina"):
            h.stamina = max(0.0, h.stamina - 2.0 * (1.0 - fx["stamina_mult"]))
        if fx.get("contamination"):
            h.add_contamination(fx["contamination"])
        moving = getattr(p, "moving", False)
        if fx.get("run_bleed") and getattr(self, "running", False) and self.rng.random() < fx["run_bleed"] * 10:
            p.damage(1, "Keskin kristaller")
        if fx.get("trap_dmg") and moving and self.rng.random() < 0.03:
            self.msg("Bir döşeme taşı çöktü: antik tuzak!", 2)
            p.damage(fx["trap_dmg"], "Antik tuzak")

    def fauna_seen(self, kind):
        if kind in self.fauna_known:
            return
        self.fauna_known.add(kind)
        from .cave_fauna import CAVE_SPECS
        cave_kinds = [k for k in self.fauna_known if k in CAVE_SPECS]
        self.stat_set("cave_creatures", len(cave_kinds))
        if hasattr(self, "_journal_mark"):
            from .entities import SPECS
            self._journal_mark("creatures", kind, "Yeraltı canlısı görüldü: %s" % SPECS[kind]["name"])

    def _expire_event_quests(self):
        qs = getattr(self, "quests", None)
        if not qs:
            return
        for q in list(qs.get("active", [])):
            if quests_v100.expired(self, q):
                qs["active"].remove(q)
                self.msg("Etkinlik bitti: '%s' görevi düştü." % q["title"], 3)

    # ------------------------------------------------------------ olay kancaları
    def v1035_crafted(self, r):
        st = r.get("station")
        if st in ("furnace", "smelter", "blast_furnace"):
            self.pollute("smelt", n=r.get("n", 1))
        elif st in ("leather_bench", "tannery"):
            self.pollute("tannery", n=0.5)

    def v1035_placed(self, kind, tx, ty):
        if kind in ("sapling", "tree_sapling") or kind.endswith("_sapling"):
            self.pollute("plant_sapling", tx, ty)
            self.stat_add("cleaned", 6)
        elif kind in FILTERS:
            self.pollution.add_filter(kind, tx, ty)

    # ------------------------------------------------------------ müzik
    def music_track(self, dt=0.0):
        """Şu an çalınacak biyom müziği parça kimliği (main.ambience çağırır)."""
        p = self.player
        tx, ty = int(p.x // TILE), int(p.y // TILE)
        depth = getattr(self, "depth", 0)
        cave_mus = None
        if depth > 0 and self._cave_here:
            from .special_caves import CAVE_TYPES
            cave_mus = CAVE_TYPES.get(self._cave_here, {}).get("ambient", {}).get("music")
        boss = any(getattr(b, "alive", False) for b in getattr(self, "bosses", ()))
        in_v = False
        try:
            in_v = depth == 0 and hasattr(self, "village_here") and self.village_here()[0] is not None
        except Exception:
            in_v = False
        want = music_pick(self.world.biome_at(tx, ty), depth, cave_mus, self.is_night(), in_v, boss)
        return self.music.update(dt, want)

    # ------------------------------------------------------------ vinç (v1.0.0 Final §4.3)
    def crane_options(self, obj):
        """[(kimlik, etiket, uygun mu, açıklama)] vinç penceresi için."""
        from . import crane as CR
        CR.ensure_data(obj)
        floors = self.elevator_floors() if hasattr(self, "elevator_floors") else [0]
        d = getattr(self, "depth", 0)
        out = []
        for tgt, lbl in ((d - 1, "Bir üst katmana çık"), (d + 1, "Bir alt katmana in")):
            if 0 <= tgt <= CR.MAX_DEPTH:
                ok, why = CR.can_lift_layer(obj, d, tgt, floors)
                out.append(("layer:%d" % tgt, lbl, ok, why))
        ht = self._crane_height_target(obj)
        out.append(("height", "Engelin üstünden aktar", ht is not None and CR.usable(obj),
                    "" if ht is not None else "Önünde aşılacak bir kaya ya da uçurum yok."))
        wear = CR.wear_frac(obj)
        out.append(("repair", "Halatı onar (%d ip)" % CR.REPAIR_ROPES, wear > 0.05 and self.inventory.count("rope") >=
                    CR.REPAIR_ROPES, "Halat sağlam." if wear <= 0.05 else "Yeterli ip yok."))
        return out

    def _crane_height_target(self, obj):
        from . import crane as CR
        w = self.world
        fx, fy = self.player.facing
        return CR.height_target(obj["tx"], obj["ty"], (fx, fy), w.tile_at,
                                lambda x, y: w.obj_at(x, y) is not None and w.tile_blocked(x, y))

    def crane_use(self, obj, opt):
        from . import crane as CR
        net = self.__dict__.setdefault("crane_net", CR.CraneNetwork())
        if opt == "repair":
            used, why = CR.repair(obj, self.inventory.count("rope"))
            if used:
                self.inventory.remove("rope", used)
            self.msg(why, 2)
            return bool(used)
        if not CR.usable(obj):
            self.msg("Vincin halatı çok aşınmış; %d iple onar." % CR.REPAIR_ROPES, 2.5)
            return False
        if opt == "height":
            tgt = self._crane_height_target(obj)
            if tgt is None:
                self.msg("Önünde aşılacak bir engel yok.", 2)
                return False
            CR.start_op(obj, "height", tgt, self.play_time)
            p = self.player
            p.x, p.y = (tgt[0] + 0.5) * TILE, (tgt[1] + 0.5) * TILE
            net.finish()
            self.stat_add("crane_lifts", 1)
            self.sound("cart")
            self.msg("Vinç seni engelin öbür yanına aktardı.", 2)
            return True
        if opt.startswith("layer:"):
            tgt = int(opt.split(":")[1])
            ok, why = CR.can_lift_layer(obj, self.depth, tgt, self.elevator_floors())
            if not ok:
                self.msg(why, 2.5)
                return False
            CR.start_op(obj, "layer", tgt, self.play_time)
            src = (self.depth, obj["tx"], obj["ty"])
            if self.change_depth(tgt, obj["tx"], obj["ty"], portal="crane"):
                net.link(src, (tgt, obj["tx"], obj["ty"]))
                net.finish()
                self.stat_add("crane_lifts", 1)
                self.sound("cart")
                return True
        return False
