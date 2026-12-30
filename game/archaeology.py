"""v0.5.0 arkeoloji, tarihî eserler, koleksiyon/müze sergileri, kamp ve ev konforu (Game'e ExploreMixin).

Kazı alanları: v0.5.0 (biyom revizyonu 8) ile üretilen bölgelerde seed'e bağlı, biyoma uygun türde ("Eski Yerleşim",
"Antik Mezar", "Terk Edilmiş Maden", "Harabe", "Kül Altı Kalıntı", "Işık Tapınağı") kazı höyükleri çıkar. Kürek ya da
Fırça ile katman katman kazılır (Fırça nadir eser olasılığını artırır). Son katmandan sonra höyük kaybolur (kalıcı).
Antik Yeraltı'ndaki eser yığınlarından da eser çıkabilir.

Sergi: Cam Vitrin, Sergi Rafı, Akvaryum, Kaide. Seçili eşyayla Kullan -> sergilenir; boş elle Vur/Topla -> geri alınır.
Koleksiyon tek yerde tutulur (journal); müze göstergesi sergilenen benzersiz eşyaları sayar."""

from .config import TILE
from .items import ITEMS

SITES = {
    "settlement": {"name": "Eski Yerleşim", "biomes": ("green_forest", "meadow"), "loot": ["pottery_shard",
                   "old_pottery", "bronze_brooch", "farmer_sickle_old", "ancient_coin"]},
    "tomb": {"name": "Antik Mezar", "biomes": ("desert",), "loot": ["burial_mask", "scarab_amulet", "old_pottery",
             "ancient_coin", "inscribed_tablet"]},
    "mine": {"name": "Terk Edilmiş Maden", "biomes": ("rocky_mountains", "snowy_mountains"), "loot": ["miner_lamp_old",
             "rusty_pick", "ore_map", "ancient_coin", "mech_gear_old"]},
    "ruin": {"name": "Harabe", "biomes": ("dense_forest", "autumn_forest", "tropical_forest", "swamp", "forgotten_ruins",
                                     "ancient_forest", "deep_mire"),
             "loot": ["stone_idol", "inscribed_tablet", "jade_figurine", "old_map", "ancient_coin"]},
    "ashsite": {"name": "Kül Altı Kalıntı", "biomes": ("volcanic", "ashlands"), "loot": ["obsidian_mask", "ember_relic",
                "ancient_coin", "inscribed_tablet"]},
    "glowshrine": {"name": "Işık Tapınağı", "biomes": ("mushroom_forest", "luminous_forest"), "loot": ["spore_lantern", "glow_relic",
                   "jade_figurine", "ancient_coin"]},
    "frozen": {"name": "Buzul Kalıntısı", "biomes": ("snowy_forest", "tundra"), "loot": ["frozen_horn", "old_map",
               "bronze_brooch", "ancient_coin"]},
}
# eserler: ad, nadirlik (0-3), kategori, kısa hikâye
ARTIFACTS = {
    "pottery_shard": ("Çömlek Kırığı", 0, "Seramik", "Desenli bir testinin parçası; desen bugünkü köylerdekine benziyor."),
    "old_pottery": ("Eski Testi", 1, "Seramik", "Sağlam kalmış bir su testisi. İçinde kurumuş tohumlar var."),
    "bronze_brooch": ("Bronz Broş", 1, "Takı", "Pelerin iğnesi. Üzerinde kartal motifi."),
    "farmer_sickle_old": ("Paslı Orak", 0, "Antik araç", "İlk çiftçilerin kullandığı orak; sapı çoktan çürümüş."),
    "burial_mask": ("Defin Maskesi", 2, "Heykel", "Altın varaklı bir yüz maskesi. Gözleri lacivert taştan."),
    "scarab_amulet": ("Böcek Muska", 2, "Takı", "Kum böceği biçimli koruyucu muska."),
    "inscribed_tablet": ("Yazıtlı Tablet", 2, "Yazıt", "Çözülemeyen bir yazı. Bir yerde 'yıldızlar düştüğünde' "
                                                         "diye okunabilen bir işaret var."),
    "miner_lamp_old": ("Eski Maden Feneri", 0, "Antik araç", "Yağ lambası. İsten kararmış."),
    "rusty_pick": ("Paslı Kazma", 0, "Antik araç", "Madencilerin bıraktığı kırık kazma."),
    "ore_map": ("Damar Haritası", 2, "Harita", "Kayaya kazınmış maden damarları haritası."),
    "mech_gear_old": ("Antik Dişli", 1, "Mekanik kalıntı", "Kurmalı böceklerin dişlilerine çok benziyor."),
    "stone_idol": ("Taş Put", 1, "Heykel", "Orman halkının taptığı küçük bir put."),
    "jade_figurine": ("Yeşim Figür", 2, "Heykel", "Kurbağa biçimli yeşim figür; elde hafifçe serin."),
    "old_map": ("Eski Harita", 1, "Harita", "Kıyıları bugünkünden farklı çizilmiş bir dünya haritası."),
    "obsidian_mask": ("Obsidyen Maske", 2, "Heykel", "Kül Gezginlerinin atalarına ait tören maskesi."),
    "ember_relic": ("Kor Emaneti", 3, "Özel biyom eseri", "İçinde hâlâ sönmemiş bir kor parlıyor."),
    "spore_lantern": ("Spor Feneri", 1, "Özel biyom eseri", "Işık Halkı'nın eski fenerlerinden biri."),
    "glow_relic": ("Işık Emaneti", 3, "Özel biyom eseri", "Karanlıkta yumuşak mavi bir ışık yayar."),
    "frozen_horn": ("Donmuş Boru", 2, "Antik araç", "Buzun içinde korunmuş kemikten bir boru."),
    "star_fragment_relic": ("Yıldız Parçası Emaneti", 3, "Nadir tarihî nesne", "Bir meteor düşüşünün ardından "
                                                                                  "şekillendirilmiş bir taş."),
}
ART_RAR = ("Yaygın", "Nadir", "Çok nadir", "Efsanevi")
DISPLAYS = {"display_case": ("Cam Vitrin", ("artifact", "gem", "mineral", "any")),
            "display_shelf": ("Sergi Rafı", ("any",)),
            "aquarium": ("Akvaryum", ("fish",)),
            "pedestal": ("Kaide", ("artifact",))}
COMFORT = {"bed": ("Yatak", 2), "lamp": ("Aydınlatma", 1), "heat": ("Isınma", 2), "furniture": ("Mobilya", 1),
           "storage": ("Depolama", 1), "kitchen": ("Mutfak", 1), "pets": ("Evcil hayvan alanı", 1),
           "decor": ("Dekorasyon", 2)}
DECOR = {"rug", "flower_pot", "painting", "display_case", "display_shelf", "aquarium", "pedestal"}
KITCHEN = {"cooking_pot", "stove", "oven", "ember_grill"}


def item_kind(item):
    info = ITEMS.get(item, {})
    if item.startswith("fish_"):
        return "fish"
    if info.get("artifact_v5"):
        return "artifact"
    if info.get("gem"):
        return "gem"
    if info.get("ore"):
        return "mineral"
    return "any"


class ExploreMixin:
    # -------------------------------------------------------------- kazı
    def dig_site(self, obj, tool):
        d = obj["data"]
        site = SITES[d.get("site", "settlement")]
        if tool not in ("shovel", "brush"):
            self.msg("%s: kazı için Kürek ya da Fırça gerekir." % site["name"], 2.5)
            return True
        d["layer"] = d.get("layer", 0) + 1
        self.health.spend(1.5)
        self.sound("dig")
        self.burst((obj["tx"] + 0.5) * TILE, (obj["ty"] + 0.5) * TILE, (0.55, 0.42, 0.28), 5)
        loot = {}
        if self.rng.random() < 0.6:
            loot["stone" if self.rng.random() < 0.6 else "clay"] = 1
        rare_k = 1.6 if tool == "brush" else 1.0
        if self.rng.random() < 0.45 * rare_k or d["layer"] >= 3:
            pool = site["loot"]
            weights = [(a, (1.0, 0.45, 0.16, 0.05)[ARTIFACTS[a][1]] * (rare_k if ARTIFACTS[a][1] >= 1 else 1.0)
                        if a in ARTIFACTS else 0.6) for a in pool]
            tot = sum(w for _, w in weights)
            r = self.rng.uniform(0, tot)
            pick = weights[-1][0]
            for a, w in weights:
                r -= w
                if r <= 0:
                    pick = a
                    break
            loot[pick] = loot.get(pick, 0) + 1
            if pick in ARTIFACTS:
                self.record_artifact(pick, site["name"])
        self.give(loot, (obj["tx"] + 0.5) * TILE, (obj["ty"] + 0.5) * TILE)
        tool_idx = next((i for i, s in enumerate(self.inventory.slots) if s and s[0] == tool), None)
        if tool_idx is not None:
            self._wear(tool_idx)
        if d["layer"] >= 3:
            self.world.remove_object(obj)
            self.msg("%s tamamen kazıldı." % site["name"], 2.5)
            self.stat_add("digs", 1)
        else:
            self.msg("%s: katman %d/3" % (site["name"], d["layer"]), 1.8)
        self._journal_mark("structures", "site_" + d.get("site", "settlement"), "Kazı alanı bulundu: %s" % site["name"])
        return True

    def record_artifact(self, aid, where):
        book = self.journal.setdefault("artifacts", {})
        if aid not in book:
            book[aid] = {"day": self.day, "where": where}
            nm, r, cat, story = ARTIFACTS[aid]
            self.journal_event("Tarihî eser bulundu: %s" % nm)
            self.msg("Eser bulundu: %s (%s)" % (nm, ART_RAR[r]), 4)
            self.sound("discover")
        self.stat_add("artifacts", 1)
        if hasattr(self, "quest_event"):
            self.quest_event("dig")                          # v1.0.0.3.5 kazı görevleri

    # -------------------------------------------------------------- sergi
    def display_put(self, obj, slot_idx):
        s = self.inventory.slots[slot_idx]
        if not s:
            return False
        d = obj["data"]
        if d.get("item"):
            self.msg("Bu sergide zaten %s var. Almak için boş elle Vur/Topla." % ITEMS[d["item"]]["name"], 2.5)
            return True
        allowed = DISPLAYS[obj["kind"]][1]
        k = item_kind(s[0])
        if "any" not in allowed and k not in allowed:
            self.msg("%s yalnızca %s sergiler." % (DISPLAYS[obj["kind"]][0],
                                                   {"fish": "balık", "artifact": "tarihî eser"}.get(allowed[0], "uygun eşya")), 2.5)
            return True
        if len(s) > 2 and ITEMS[s[0]].get("durability"):
            self.msg("Kullanılmış/özel eşyalar sergilenmez.", 2)
            return True
        self.inventory.remove_from_slot(slot_idx, 1)
        d["item"] = s[0]
        self.world.mark_changed(obj)
        self.msg("%s sergilendi." % ITEMS[d["item"]]["name"], 2)
        self.sound("place")
        self.stat_set("displayed", self.museum_count())
        return True

    def display_take(self, obj):
        d = obj["data"]
        it = d.get("item")
        if not it:
            self.msg("%s boş. Sergilemek için eşyayı seçip Kullan." % DISPLAYS[obj["kind"]][0], 2.5)
            return True
        self.give({it: 1})
        d["item"] = None
        return True

    def museum_items(self):
        out = set()
        for w in getattr(self, "layers", {0: self.world}).values():
            for o in w.objects.values():
                if o["kind"] in DISPLAYS and o["data"].get("item"):
                    out.add(o["data"]["item"])
        return out

    def museum_count(self):
        return len(self.museum_items())

    # -------------------------------------------------------------- kamp
    def deploy_camp(self):
        """Kamp Seti: çadır, kamp ateşi ve kamp bayrağını önüne tek seferde kurar."""
        p = self.player
        w = self.world
        tx, ty = int(p.x // TILE), int(p.y // TILE)
        fx, fy = self.player.facing
        spots = []
        for dx, dy in ((int(fx) * 2, int(fy) * 2), (int(fx) * 2 + 1, int(fy) * 2 + 1),
                       (int(fx) * 2 - 1, int(fy) * 2 + 1), (-int(fx) or 1, -int(fy) or 0)):
            spots.append((tx + dx, ty + dy))
        kinds = ("tent", "campfire", "camp_flag")
        free = [s for s in [(tx + dx, ty + dy) for dy in range(-2, 3) for dx in range(-2, 3)
                            if (dx, dy) != (0, 0)] if w.can_place("tent", *s) and not w.tile_blocked(*s)]
        if len(free) < 3:
            self.msg("Kamp için çevrede yeterli boş yer yok.", 2)
            return False
        cid = "c%d" % int(self.play_time)
        placed = []
        for k, (x, y) in zip(kinds, free[:3]):
            o = w.place(k, x, y)
            o["data"]["camp"] = cid
            if k == "campfire":
                o["data"]["fuel"] = 120.0
                o["state"] = "lit"
                w.lit_campfires.add(o["id"])
            placed.append(o)
        self.inventory.remove_from_slot(self.hotbar_index, 1)
        fl = placed[2]
        self.map_markers.append({"tx": fl["tx"], "ty": fl["ty"], "layer": getattr(self, "depth", 0),
                                 "kind": "custom", "label": "Kamp", "camp": cid})
        self.msg("Kamp kuruldu: çadırda uyuyabilirsin, bayrak haritada işaretli. Toplamak için bayrağa dokun.", 4)
        self.stat_add("camps", 1)
        self.sound("place")
        return True

    def pack_camp(self, flag):
        cid = flag["data"].get("camp")
        w = self.world
        n = 0
        for o in list(w.objects.values()):
            if o["data"].get("camp") == cid and o["kind"] in ("tent", "campfire", "camp_flag"):
                w.remove_object(o)
                w.lit_campfires.discard(o["id"])
                n += 1
        self.map_markers[:] = [m for m in self.map_markers if m.get("camp") != cid]
        self.give({"camp_kit": 1})
        self.msg("Kamp toplandı.", 2)
        return n

    # -------------------------------------------------------------- ev konforu
    def comfort(self):
        """(puan 0-10, {öğe: var mı}) — oyuncunun içinde bulunduğu kapalı alan için."""
        if not self.shelter.get("sheltered"):
            return 0, {}
        p = self.player
        tx, ty = int(p.x // TILE), int(p.y // TILE)
        closed, tiles = self.world.enclosed(tx, ty)
        if not closed:
            return 0, {}
        w = self.world
        kinds = set()
        lit = False
        for t in tiles:
            o = w.obj_at(*t)
            if o:
                kinds.add(o["kind"])
                if o["kind"] == "campfire" and o["state"] == "lit":
                    lit = True
            f = w.floor_at(*t)
            if f and f["kind"] == "rug":
                kinds.add("rug")
        have = {"bed": bool(kinds & {"bed", "bedroll", "tent"}), "lamp": bool(kinds & {"lamp", "lantern_wall"}),
                "heat": lit or bool(kinds & {"stove", "fireplace", "oven"}),
                "furniture": bool(kinds & {"table", "chair"}), "storage": bool(kinds & {"chest", "shelf"}),
                "kitchen": bool(kinds & KITCHEN), "pets": "pet_bed" in kinds,
                "decor": len(kinds & DECOR) >= 2 or (len(kinds & DECOR) >= 1 and "rug" in kinds)}
        score = sum(COMFORT[k][1] for k, v in have.items() if v)
        if not have["decor"] and kinds & DECOR:
            score += 1
        return min(10, score), have

    def comfort_effects(self):
        """Hafif avantajlar: ısınma (+°C) ve uykuda dinlenme bonusu."""
        s = getattr(self, "_comfort", 0)
        return {"warmth": s * 0.6, "rest": 1.0 + s * 0.05}
