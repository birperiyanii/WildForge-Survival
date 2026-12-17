"""v0.5.0 tarım ve hayvancılık (Game'e FarmMixin olarak eklenir).

Tarla: Çapa ile çimen/toprak karosu sürülür -> "farmland" zemin nesnesi (oyuncu yapısı gibi kalıcı, kayda yazılır).
Ekim: tohum seçiliyken tarlaya Kullan. Sulama: Sulama Kabı (suya yakınken dolar) ya da su dolu kase; yağmur da sular.
Büyüme: 4 aşama, oyun zamanına bağlı; mevsim, iklim, toprak, su, gübre ve hastalık etkiler. Hesap her karede değil,
2 saniyede bir yapılır (yüklü chunk'lardaki tarlalar). Hasat: elle (Vur/Topla) ya da Orak ile (+1 ürün).
Bazı bitkiler hasattan sonra yeniden ürün verir. Hastalık/zararlı: bakımsız bitki hastalanabilir; Budama Makası iyileştirir.

Hayvancılık: evcilleştirilmiş tavuk (yumurta, tüy), inek (süt — kova/kase gerekir, gübre), koyun (yün), dağ keçisi
(süt), yaban domuzu (gübre). Ürün canlıya zarar vermeden belli aralıklarla toplanır; tok ve dinlenmiş hayvan daha
sık ürün verir."""

from .config import TILE, DAY_LENGTH
from .biomes import (GRASS, FOREST, MEADOW, LEAVES, MOSS, SNOW, DRY, MUD, MARSH, JUNGLE, SAND, DUNE, ASH, MYCEL,
                     DIRT_FLOOR, ROCKY, BASALT)
from .items import ITEMS

# toprak verimi
SOIL = {MEADOW: 1.2, GRASS: 1.0, FOREST: 1.0, LEAVES: 1.05, MOSS: 1.0, JUNGLE: 1.15, MUD: 1.15, DRY: 0.8,
        DIRT_FLOOR: 0.9, SAND: 0.55, DUNE: 0.5, SNOW: 0.5, ROCKY: 0.6, ASH: 0.9, MYCEL: 1.0, BASALT: 0.5}
SOIL_NAMES = {MEADOW: "verimli çayır toprağı", GRASS: "çimenli toprak", FOREST: "orman toprağı",
              MUD: "nemli çamur", SAND: "kumlu toprak", SNOW: "donmuş toprak", ASH: "volkanik kül",
              MYCEL: "miselyum", JUNGLE: "tropikal toprak"}
# ürünler: ad, mevsimler, iklimler, süre (oyun günü), hasat, yeniden ürün (büyüme değerine döner), renk, özel toprak
CROPS = {
    "wheat": {"name": "Buğday", "seasons": ("spring", "summer", "autumn"), "climates": ("temperate", "cold"),
              "days": 1.6, "yield": ("wheat", 2, 4), "color": "e8c860"},
    "corn": {"name": "Mısır", "seasons": ("spring", "summer"), "climates": ("temperate", "hot", "tropical"),
             "days": 2.0, "yield": ("corn", 1, 3), "color": "f0d040"},
    "potato": {"name": "Patates", "seasons": ("spring", "summer", "autumn"), "climates": ("temperate", "cold"),
               "days": 1.8, "yield": ("potato", 2, 4), "color": "b08850"},
    "carrot": {"name": "Havuç", "seasons": ("spring", "autumn"), "climates": ("temperate", "cold"),
               "days": 1.4, "yield": ("carrot", 2, 3), "color": "f08020"},
    "onion": {"name": "Soğan", "seasons": ("spring", "autumn", "winter"), "climates": ("temperate", "cold", "hot"),
              "days": 1.5, "yield": ("onion", 2, 3), "color": "d8b0d0"},
    "tomato": {"name": "Domates", "seasons": ("summer",), "climates": ("temperate", "hot", "tropical"),
               "days": 1.8, "yield": ("tomato", 2, 4), "regrow": 0.6, "color": "e03828"},
    "pumpkin": {"name": "Kabak", "seasons": ("summer", "autumn"), "climates": ("temperate",),
                "days": 2.4, "yield": ("pumpkin", 1, 2), "color": "e88020"},
    "beans": {"name": "Fasulye", "seasons": ("spring", "summer"), "climates": ("temperate", "tropical"),
              "days": 1.5, "yield": ("beans", 2, 4), "regrow": 0.55, "color": "60a040"},
    "rice": {"name": "Pirinç", "seasons": ("spring", "summer"), "climates": ("tropical", "temperate"),
             "days": 2.0, "yield": ("rice", 2, 4), "soils": (MUD, MARSH, JUNGLE), "color": "f0f0d8"},
    "strawberry": {"name": "Çilek", "seasons": ("spring", "summer"), "climates": ("temperate",),
                   "days": 1.4, "yield": ("strawberry", 2, 4), "regrow": 0.6, "color": "e83048"},
    "blueberry": {"name": "Yaban Mersini", "seasons": ("summer", "autumn"), "climates": ("temperate", "cold"),
                  "days": 1.7, "yield": ("blueberry", 3, 5), "regrow": 0.6, "color": "4858c8"},
    "grape": {"name": "Üzüm", "seasons": ("summer", "autumn"), "climates": ("temperate", "hot"),
              "days": 2.4, "yield": ("grape", 2, 4), "regrow": 0.65, "color": "7838a0"},
    "watermelon": {"name": "Karpuz", "seasons": ("summer",), "climates": ("hot", "temperate", "tropical"),
                   "days": 2.2, "yield": ("watermelon", 1, 2), "color": "40a040"},
    "melon": {"name": "Kavun", "seasons": ("summer",), "climates": ("hot", "temperate"),
              "days": 2.1, "yield": ("melon", 1, 2), "color": "e8d070"},
    "cotton": {"name": "Pamuk", "seasons": ("summer", "autumn"), "climates": ("hot", "temperate", "tropical"),
               "days": 2.0, "yield": ("cotton", 2, 4), "color": "f8f8f0"},
    "herb": {"name": "Şifalı Ot", "seasons": ("spring", "summer", "autumn"), "climates": ("temperate", "tropical", "cold"),
             "days": 1.2, "yield": ("healing_herb", 2, 3), "regrow": 0.5, "color": "50c070"},
    # özel biyom bitkileri
    "glowcap": {"name": "Işıl Mantar", "seasons": ("spring", "summer", "autumn", "winter"), "climates": ("tropical",),
                "days": 1.8, "yield": ("glowcap", 2, 3), "soils": (MYCEL,), "color": "50e0e8", "special": True},
    "ember_pepper": {"name": "Kor Biberi", "seasons": ("spring", "summer", "autumn", "winter"), "climates": ("hot",),
                     "days": 1.8, "yield": ("ember_pepper", 2, 4), "soils": (ASH, BASALT), "color": "f04010",
                     "regrow": 0.6, "special": True},
}
STAGE_NAMES = ("Tohum", "Filiz", "Gelişiyor", "Olgun")
TILLABLE = set(SOIL)
FARM_ANIMALS = {
    "chicken": {"item": "egg", "n": (1, 2), "every": 0.35, "extra": ("feather", 0.4)},
    "cow": {"item": "bowl_milk", "n": (1, 1), "every": 0.5, "needs": "wooden_bowl", "extra": ("manure", 0.6)},
    "sheep": {"item": "wool", "n": (1, 3), "every": 0.7},
    "mountain_goat": {"item": "bowl_milk", "n": (1, 1), "every": 0.6, "needs": "wooden_bowl"},
    "boar": {"item": "manure", "n": (1, 2), "every": 0.45},
}
FARM_STEP = 2.0


def stage_of(g):
    return 3 if g >= 1.0 else (2 if g >= 0.5 else (1 if g >= 0.15 else 0))


class FarmMixin:
    def _init_farming(self):
        self._farm_t = 0.0

    # -------------------------------------------------------------- tarla hazırlama ve ekim
    def till(self, tx, ty):
        w = self.world
        if getattr(self, "depth", 0) > 0:
            self.msg("Yeraltında tarım yapılamaz.", 2)
            return False
        t = w.tile_at(tx, ty)
        if t not in TILLABLE:
            self.msg("Bu zemin sürülemez.", 1.8)
            return False
        if w.floor_at(tx, ty) is not None:
            self.msg("Burada zaten bir zemin/tarla var.", 1.5)
            return False
        o = w.obj_at(tx, ty)
        if o is not None:
            if o["kind"] in ("tall_grass", "fern", "flower_red", "flower_yellow", "flower_blue", "leaf_pile") \
                    and o["id"].startswith("g:"):
                w.remove_object(o)
            else:
                self.msg("Önce bu karodaki nesneyi kaldır.", 1.8)
                return False
        obj = w.place("farmland", tx, ty)
        obj["data"].update({"soil": int(t), "crop": None, "g": 0.0, "w": -1.0, "f": 0, "sick": False,
                            "t": self.play_time})
        self.health.spend(1.2)
        self.sound("hoe")
        self.stat_add("tilled", 1)
        self.floater((tx + 0.5) * TILE, (ty + 1) * TILE, "Toprak sürüldü (%s)" % SOIL_NAMES.get(t, "toprak"))
        return True

    def crop_fit(self, crop, obj):
        """(çarpan, sebep) — iklim, mevsim ve toprak uyumu."""
        c = CROPS[crop]
        d = obj["data"]
        soils = c.get("soils")
        if soils and d.get("soil") not in soils:
            return 0.0, "bu toprak uygun değil"
        cl = self.climate()
        if cl not in c["climates"]:
            return 0.15, "iklim uygun değil"
        if self.season not in c["seasons"]:
            return 0.0, "mevsimi değil"
        return SOIL.get(d.get("soil"), 1.0), ""

    def plant(self, obj, seed_item):
        crop = ITEMS[seed_item].get("seed")
        d = obj["data"]
        if d.get("crop"):
            self.msg("Bu tarlada zaten %s var." % CROPS[d["crop"]]["name"], 1.8)
            return False
        fit, why = self.crop_fit(crop, obj)
        if fit <= 0.0:
            self.msg("%s burada yetişmez: %s." % (CROPS[crop]["name"], why), 2.5)
            return False
        self.inventory.remove_from_slot(self.hotbar_index, 1)
        from .genetics import plant_genes
        store = self.__dict__.setdefault("seed_genes", {})          # v1.0.0: tohum soyu
        d.update({"crop": crop, "g": 0.0, "sick": False, "t": self.play_time, "day": self.day,
                  "gn": dict(plant_genes(store, crop)), "st": []})
        self.sound("place")
        self.stat_add("planted", 1)
        self.floater((obj["tx"] + 0.5) * TILE, (obj["ty"] + 1) * TILE,
                     "%s ekildi%s" % (CROPS[crop]["name"], "" if fit >= 0.8 else " (zayıf büyür: %s)" % why))
        self._journal_mark("plants", crop, "Yeni bitki ekildi: %s" % CROPS[crop]["name"])
        return True

    def water_crop_at(self, obj, slot_idx):
        s = self.inventory.slots[slot_idx]
        it = s[0]
        d = obj["data"]
        if it == "watering_can":
            if len(s) < 3 or s[2] <= 0:
                self.msg("Sulama kabı boş: suya yaklaşıp Kullan ile doldur.", 2)
                return True
            s[2] -= 1
            self.inventory._changed()
        elif it in ("bowl_water", "boiled_water"):
            self.inventory.remove_from_slot(slot_idx, 1)
            self.give({"wooden_bowl": 1})
        else:
            return False
        # sulama kabı çevredeki 3 tarlayı da sular
        n = 0
        for dx in ((-1, 0, 1) if it == "watering_can" else (0,)):
            o = self.world.floor_at(obj["tx"] + dx, obj["ty"])
            if o is not None and o["kind"] == "farmland":
                o["data"]["w"] = self.play_time + DAY_LENGTH * 0.5
                n += 1
        self.sound("pour")
        self.stat_add("watered", n)
        self.floater((obj["tx"] + 0.5) * TILE, (obj["ty"] + 1) * TILE, "Sulandı" + (" (%d)" % n if n > 1 else ""))
        return True

    def fill_can(self, slot_idx):
        p = self.player
        if not self.world.water_near(p.x, p.y, 48):
            return False
        s = self.inventory.slots[slot_idx]
        while len(s) < 3:
            s.append(0)
        s[2] = ITEMS["watering_can"]["durability"]
        self.inventory._changed()
        self.sound("drink")
        self.msg("Sulama kabı dolduruldu.", 1.5)
        return True

    def fertilize(self, obj, slot_idx):
        d = obj["data"]
        if d.get("f", 0) >= 3:
            self.msg("Bu tarla yeterince gübrelendi.", 1.5)
            return True
        self.inventory.remove_from_slot(slot_idx, 1)
        d["f"] = d.get("f", 0) + 2
        self.floater((obj["tx"] + 0.5) * TILE, (obj["ty"] + 1) * TILE, "Gübrelendi")
        self.sound("place")
        return True

    def prune(self, obj, slot_idx):
        d = obj["data"]
        if not d.get("sick"):
            self.msg("Bitki sağlıklı; budamaya gerek yok.", 1.5)
            return True
        d["sick"] = False
        self._wear(slot_idx)
        self.floater((obj["tx"] + 0.5) * TILE, (obj["ty"] + 1) * TILE, "Hastalıklı yapraklar budandı")
        self.sound("hoe")
        return True

    def harvest(self, obj, tool=None):
        d = obj["data"]
        crop = d.get("crop")
        if not crop:
            return False
        c = CROPS[crop]
        if d["g"] < 1.0:
            fit, why = self.crop_fit(crop, obj)
            st = "%s · %s · büyüme %%%d" % (c["name"], STAGE_NAMES[stage_of(d["g"])], d["g"] * 100)
            extra = []
            if d.get("w", -1) < self.play_time:
                extra.append("susuz")
            if d.get("sick"):
                extra.append("hastalıklı (budama makası)")
            if why:
                extra.append(why)
            from .genetics import notable, PLANT_TRAITS
            nt = notable(d.get("gn"), PLANT_TRAITS)
            if nt:
                extra.append(nt)
            self.msg(st + ((" · " + ", ".join(extra)) if extra else ""), 3)
            return True
        item, lo, hi = c["yield"]
        n = self.rng.randint(lo, hi) + (1 if tool == "sickle" else 0) + (1 if d.get("f", 0) > 0 else 0)
        if d.get("sick"):
            n = max(1, n // 2)
        gn = d.get("gn") or {}
        n = max(1, int(n * gn.get("amount", 1.0) + self.rng.random()))      # v1.0.0: kalıtsal ürün miktarı
        if gn.get("fruit", 1.0) >= 1.1 and self.rng.random() < (gn["fruit"] - 1.0) * 2.5:
            n += 1                                                         # iri ürün
        from .genetics import plant_harvested, notable, PLANT_TRAITS
        child, rare = plant_harvested(self.__dict__.setdefault("seed_genes", {}), crop, gn, self.rng,
                                      d.get("st", ()))
        nt = notable(child, PLANT_TRAITS)
        if rare or nt:
            self.msg("%s tohum soyu: %s%s" % (c["name"], nt or "dengeli", " (nadir değişim!)" if rare else ""), 3)
        drops = {item: n}
        if self.rng.random() < (0.85 if not c.get("regrow") else 0.35):
            drops["seed_" + crop] = 1 + (1 if self.rng.random() < 0.3 else 0)
        self.give(drops, (obj["tx"] + 0.5) * TILE, (obj["ty"] + 0.5) * TILE)
        self.stat_add("harvested", n)
        self.quest_event("harvest", item, n)
        self._journal_mark("plants", crop, "Hasat: %s" % c["name"])
        self.sound("harvest")
        if c.get("regrow"):
            d["g"] = c["regrow"]
        else:
            d.update({"crop": None, "g": 0.0, "sick": False})
        d["f"] = max(0, d.get("f", 0) - 1)
        if self.event_id() == "harvest_fest":
            self.event_participate("harvest")
        return True

    # -------------------------------------------------------------- büyüme
    def update_farming(self, dt):
        self._farm_t += dt
        if self._farm_t < FARM_STEP:
            return
        step = self._farm_t
        self._farm_t = 0.0
        w = getattr(self, "surface", self.world)
        if w is not self.world:
            return                                  # yeraltındayken yüzeydeki tarlalar zamanı birikir (t)
        rain = getattr(self.health, "rain", 0) > 0.1
        wx = self.weather()
        crop_k = wx.get("crops", 1.0) if wx else 1.0
        now = self.play_time
        for key in list(w.chunks):
            pass
        for oid, o in list(w.objects.items()):
            if o["kind"] != "farmland":
                continue
            d = o["data"]
            if not d.get("crop"):
                continue
            el = max(0.0, now - d.get("t", now))
            d["t"] = now
            if el <= 0:
                continue
            roof = w.roof_at(o["tx"], o["ty"]) is not None
            if rain and not roof:
                d["w"] = now + DAY_LENGTH * 0.4
            watered = d.get("w", -1) >= now
            fit, why = self.crop_fit(d["crop"], o)
            if fit <= 0.0:
                continue                             # mevsim dışı: büyümez (bekler)
            gn = d.get("gn") or {}
            st = d.setdefault("st", [])
            if fit < 1.0 and why and ("soğuk" in why or "kış" in why):     # v1.0.0: soğuk dayanımı
                fit = min(1.0, fit * gn.get("cold", 1.0))
                if "cold" not in st:
                    st.append("cold")
            ck = crop_k
            if ck < 1.0:                                                   # kuraklık dayanımı
                ck = min(1.0, ck * gn.get("drought", 1.0))
                if "drought" not in st:
                    st.append("drought")
            rate = 1.0 / (CROPS[d["crop"]]["days"] * DAY_LENGTH)
            rate *= fit * (1.0 if watered else 0.2) * (1.5 if d.get("f", 0) > 0 else 1.0)
            rate *= 0.3 if d.get("sick") else 1.0
            rate *= ck * gn.get("grow", 1.0)
            if hasattr(self, "pollution_factor"):                         # v1.1.1 kirli bölgede yavaş büyür
                rate *= 1.0 - 0.5 * self.pollution_factor((o["tx"] + 0.5) * TILE, (o["ty"] + 0.5) * TILE)
            before = stage_of(d["g"])
            d["g"] = min(1.0, d["g"] + rate * el)
            if not watered and not d.get("sick") and d["g"] < 1.0 and \
                    self.rng.random() < 0.0025 * el * (2.0 - gn.get("disease", 1.0)):
                d["sick"] = True                    # bakımsız (susuz) bitki hastalanabilir / zararlı
            if stage_of(d["g"]) == 3 and before < 3:
                w.__dict__.setdefault("dirty_objs", set()).add(oid)

    # -------------------------------------------------------------- hayvancılık
    def animal_product_ready(self, a):
        fa = FARM_ANIMALS.get(a.kind)
        if not fa or not a.pet or a.age != "adult":
            return False
        return self.play_time >= a.pet.get("prod_t", 0)

    def collect_product(self, a):
        fa = FARM_ANIMALS.get(a.kind)
        if not fa or not a.pet:
            return False
        if a.age != "adult":
            self.msg("Yavrudan ürün alınmaz.", 1.8)
            return False
        if not self.animal_product_ready(a):
            left = a.pet.get("prod_t", 0) - self.play_time
            self.msg("%s henüz hazır değil (~%d dk)." % (ITEMS[fa["item"]]["name"], max(1, left // 60 + 1)), 2)
            return False
        if a.hunger < 30:
            self.msg("%s aç; önce beslemelisin (aç hayvandan ürün alınmaz)." % a.pet["name"], 2.5)
            return False
        if fa.get("needs") and self.inventory.count(fa["needs"]) <= 0:
            self.msg("Süt için boş bir kase gerekiyor.", 2)
            return False
        if fa.get("needs"):
            self.inventory.remove(fa["needs"], 1)
        n = self.rng.randint(*fa["n"])
        gy = (getattr(a, "genes", None) or {}).get("yield", 1.0)       # v1.0.0: kalıtsal ürün verimi
        n = max(1, int(n * gy + self.rng.random()))                    # olasılıklı yuvarlama
        drops = {fa["item"]: n}
        ex = fa.get("extra")
        if ex and self.rng.random() < ex[1]:
            drops[ex[0]] = 1
        self.give(drops, a.x, a.y)
        k = 1.0 if a.hunger > 60 and a.energy > 50 else 1.4        # bakımlı hayvan daha sık ürün verir
        a.pet["prod_t"] = self.play_time + fa["every"] * DAY_LENGTH * k
        a.pet["loyalty"] = min(100.0, a.pet["loyalty"] + 0.5)
        self.stat_add("animal_products", n)
        self.sound("harvest")
        self._journal_mark("plants", "prod_" + fa["item"], "Çiftlik ürünü: %s" % ITEMS[fa["item"]]["name"])
        return True
