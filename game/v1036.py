"""v1.0.0.3.6: 15 PDF karşılaştırmasında eksik/kısmi kalan özellikler ve sıvı sistemi.

Bu modül Game sınıfına install(Game) ile bağlanır (game_state.py'nin sonunda). Böylece ortak dosyalarda
küçük ve ayrı değişikliklerle kalınır. İçerik:
- Sıvılar (game/liquids.py): derinlik, şeffaflık, içine girme, sıvıya göre hız ve etki, nehir akıntısı.
- Yükseklikle düşen sıcaklık, "Çevresel tehlikeler" ayarının bütün tehlikelere uygulanması.
- Yeni eşyalar: Buz, Saz, Ateştaşı, nadir bitki ürünleri, Böcek Ağı, canlı kavanozları, Teraryum,
  Ateştaşı Tılsımı. Nadir bitki keşfi günlüğe yazılır.
- Canlı sergi alanı (Teraryum) ve ev konforundaki evcil alanının evcillere faydası.
- Saldırgan volkan canlısı: Magma Tazısı."""

import math

from .config import TILE
from . import liquids as L
from .items import ITEMS
from .equipment import _reg_item, _reg_recipe

# ------------------------------------------------------------------ eşyalar
NEW_ITEMS = {
    "ice": {"name": "Buz", "cat": "resource", "stack": 30, "value": 2,
            "desc": "Karlı dağlarda buz kütlesi ve buz sütunundan. Doğrudan içilmez; kamp ateşinde "
                    "kaseyle eritince içme suyu olur."},
    "reed": {"name": "Saz", "cat": "resource", "stack": 50, "material": True, "value": 1,
             "desc": "Bataklık sazı. İp ve lif yapımında."},
    "heatstone": {"name": "Ateştaşı", "cat": "resource", "stack": 30, "material": True, "value": 6,
                  "desc": "Volkanik bölgeye özgü, ısıya dayanıklı taş. Ateştaşı Tılsımı ve ızgara yapımında."},
    "heartwood": {"name": "Kalp Odunu", "cat": "resource", "stack": 10, "material": True, "value": 40, "rarity": 2,
                  "desc": "Dev Meşe'nin özü. Çok nadir ve değerli; müzede sergilenebilir."},
    "sky_petal": {"name": "Gök Mavisi Taç Yaprak", "cat": "resource", "stack": 10, "value": 30, "rarity": 2,
                  "desc": "Çayırlarda çok nadir açan gök mavisi çiçekten."},
    "golden_leaf": {"name": "Altın Yaprak", "cat": "resource", "stack": 10, "value": 30, "rarity": 2,
                    "desc": "Sonbahar ormanında nadir bulunan altın renkli yaprak."},
    "lotus_flower": {"name": "Nilüfer Çiçeği", "cat": "resource", "stack": 10, "value": 30, "rarity": 2,
                     "desc": "Bataklık sularında nadir açar."},
    "edelweiss_flower": {"name": "Dağ Yıldızı Çiçeği", "cat": "resource", "stack": 10, "value": 35, "rarity": 2,
                         "desc": "Yüksek dağlarda nadir bulunan beyaz yıldız çiçeği."},
    "orchid": {"name": "Nadir Orkide", "cat": "resource", "stack": 10, "value": 35, "rarity": 2,
               "desc": "Tropikal ormanın nadir çiçeği."},
    "ember_petal": {"name": "Kor Taç Yaprağı", "cat": "resource", "stack": 10, "value": 40, "rarity": 2,
                    "desc": "Volkanik bölgede açan Kor Çiçeği'nden. Hafifçe parlar."},
    "bug_net": {"name": "Böcek Ağı", "cat": "tool", "stack": 1, "durability": 40, "hold": True, "value": 8,
                "desc": "Elindeyken Vur/Topla: önündeki küçük canlıyı (kelebek, arı, ışıl böcek, böcek, kurbağa) "
                        "kavanoza yakalar. Teraryumda sergilenir."},
    "heatstone_charm": {"name": "Ateştaşı Tılsımı", "cat": "accessory", "sub": "charm", "slot": "charm", "stack": 1,
                        "props": {"res_heat": 0.35}, "rarity": 1, "value": 45,
                        "desc": "Sıcağa ve lav yanığına karşı %35 direnç."},
    # ek istek: canı, açlığı, susuzluğu, hızı ve manayı kalıcı artıran ekipmanlar + suda sınırsız nefes
    "life_heart_brooch": {"name": "Yaşam Kalbi Broşu", "cat": "accessory", "sub": "brooch", "slot": "brooch",
                          "stack": 1, "props": {"max_health": 30}, "rarity": 2, "value": 120,
                          "desc": "Takılıyken en yüksek can +30."},
    "satiety_belt": {"name": "Tokluk Kemeri", "cat": "accessory", "sub": "belt", "slot": "belt", "stack": 1,
                     "props": {"hunger_save": 0.35}, "rarity": 2, "value": 90,
                     "desc": "Takılıyken açlık %35 daha yavaş azalır."},
    "dew_necklace": {"name": "Çiy Kolyesi", "cat": "accessory", "sub": "neck", "slot": "neck", "stack": 1,
                     "props": {"thirst_save": 0.35}, "rarity": 2, "value": 90,
                     "desc": "Takılıyken susuzluk %35 daha yavaş azalır."},
    "wind_cape": {"name": "Rüzgâr Pelerini", "cat": "accessory", "sub": "cape", "slot": "cape", "stack": 1,
                  "props": {"move": 0.15}, "rarity": 2, "value": 100,
                  "desc": "Takılıyken yürüme hızı %15 artar."},
    "mana_ring": {"name": "Mana Yüzüğü", "cat": "accessory", "sub": "ring", "slot": "ring", "stack": 1,
                  "props": {"max_mana": 50, "mana_regen": 0.5}, "rarity": 2, "value": 120,
                  "desc": "Takılıyken en yüksek mana +50, mana %50 daha hızlı dolar."},
    "sea_breath_bracelet": {"name": "Deniz Nefesi Bilekliği", "cat": "accessory", "sub": "wrist", "slot": "wrist",
                            "stack": 1, "props": {"water_breath": 1}, "rarity": 3, "value": 150,
                            "desc": "Takılıyken suyun altında nefesin hiç azalmaz."},
    "terrarium": {"name": "Teraryum", "cat": "placeable", "stack": 5, "place": "terrarium", "value": 12,
                  "desc": "Canlı sergi alanı: kavanozdaki canlıyı seçip Kullan ile içine bırak. Ev konforunda "
                          "dekorasyon sayılır."},
}
# kavanozlar: canlı türü -> (eşya kimliği, ad)
JAR_OF = {"butterfly": "jar_butterfly", "bee": "jar_bee", "glow_bug": "jar_glowbug", "cave_beetle": "jar_beetle",
          "ice_beetle": "jar_beetle", "frog": "jar_frog", "spore_toad": "jar_frog"}
JARS = {"jar_butterfly": ("Kavanozda Kelebek", "butterfly"), "jar_bee": ("Kavanozda Arı", "bee"),
        "jar_glowbug": ("Kavanozda Işıl Böcek", "glow_bug"), "jar_beetle": ("Kavanozda Böcek", "cave_beetle"),
        "jar_frog": ("Kavanozda Kurbağa", "frog")}
for _jid, (_nm, _sp) in JARS.items():
    NEW_ITEMS[_jid] = {"name": _nm, "cat": "other", "stack": 5, "value": 8, "creature_jar": _sp,
                       "desc": "Böcek Ağı ile yakalandı. Teraryumda sergile ya da Kullan ile serbest bırak."}

NEW_RECIPES = (
    ("v1036_ice_water", "bowl_water", {"ice": 2, "wooden_bowl": 1}, "campfire", 2.0, 1),
    ("v1036_reed_rope", "rope", {"reed": 4}, None, 1.5, 1),
    ("v1036_reed_fiber", "fiber", {"reed": 2}, None, 1.0, 3),
    ("v1036_bug_net", "bug_net", {"wood": 2, "fiber": 4, "rope": 1}, "workbench", 2.0, 1),
    ("v1036_terrarium", "terrarium", {"wood": 6, "sand": 8, "moss": 2}, "workbench", 3.0, 1),
    ("v1036_heatstone_charm", "heatstone_charm", {"heatstone": 4, "obsidian": 1, "rope": 1}, "workbench", 4.0, 1),
    ("v1036_life_heart", "life_heart_brooch", {"heartwood": 1, "ruby": 1, "gold_ingot": 1}, "jewelry", 8.0, 1),
    ("v1036_satiety_belt", "satiety_belt", {"leather": 3, "golden_leaf": 2, "rope": 1}, "leather_bench", 6.0, 1),
    ("v1036_dew_necklace", "dew_necklace", {"lotus_flower": 1, "silver_ingot": 1, "sapphire": 1}, "jewelry", 8.0, 1),
    ("v1036_wind_cape", "wind_cape", {"cloth": 3, "sky_petal": 2, "feather": 4}, "loom", 6.0, 1),
    ("v1036_mana_ring", "mana_ring", {"amethyst": 2, "gold_ingot": 1, "crystal_shard": 2}, "jewelry", 8.0, 1),
    ("v1036_sea_breath", "sea_breath_bracelet", {"edelweiss_flower": 1, "lotus_flower": 2, "silver_ingot": 2},
     "jewelry", 10.0, 1),
)

# ------------------------------------------------------------------ canlı: Magma Tazısı (saldırgan volkan canlısı)
MAGMA_HOUND = {"name": "Magma Tazısı", "ai": "predator", "hp": 30, "speed": 62, "run": 140, "radius": 11,
               "aggro_r": 190, "night_aggro_r": 260, "damage": 11, "attack": "Magma tazısı ısırığı",
               "drops": {"raw_meat": 2}, "bonus": {"heatstone": 1}, "armor": 2, "weak": {"blunt": 1.3},
               "style": "charge", "glow": True}

# ------------------------------------------------------------------ köy: mesleğe özgü iş sesleri
WORK_SOUNDS = {"smith": "anvil", "farmer": "hoe", "miner": "mine", "carpenter": "sfx_work_saw",
               "fisher": "sfx_work_net", "cook": "sfx_cook_sizzle", "healer": "sfx_work_mortar",
               "crafter": "sfx_work_loom", "hunter": "sfx_work_bow", "merchant": "coin", "guard": "sfx_work_armor",
               "ash_guide": "fire", "glow_sage": "crystal"}
WORK_FX = {"smith": (1.0, 0.7, 0.25), "carpenter": (0.7, 0.55, 0.35), "miner": (0.6, 0.6, 0.62),
           "farmer": (0.55, 0.42, 0.28), "cook": (0.9, 0.9, 0.9), "glow_sage": (0.5, 0.9, 1.0)}

_REGISTERED = []
STATION_OUT = 8           # v1.0.0.3.6: istasyon çıktı bölmesi (yuva)
BREATH_MAX = 100.0        # nefes (10 baloncuk)


# v1.0.0.3.6 (cihaz testi: "her biyomda farklı bitkiler var ama toplayınca hepsi aynı ürün geliyor"):
# her bitki kendi ürününü verir. Ürünler tariflerde ait oldukları genel malzemenin yerine geçer (bir tarif
# "Kır Çiçeği" istiyorsa Gelincik de olur), böylece eski tarifler ve görevler bozulmaz.
# bitki -> (ürün, ad, genel malzeme, adet, açıklama, ek düşenler)
PLANT_PRODUCTS = {
    "flower_red": ("poppy", "Gelincik", "flower", 1, "Çayırların kırmızı çiçeği. Boya ve iksirlerde çiçek yerine geçer.", {}),
    "flower_yellow": ("buttercup", "Düğün Çiçeği", "flower", 1, "Sarı çayır çiçeği.", {}),
    "flower_blue": ("cornflower", "Peygamber Çiçeği", "flower", 1, "Mavi tarla çiçeği.", {}),
    "lily": ("water_lily", "Nilüfer Çiçeği", "flower", 1, "Bataklık ve göl yüzünde açar.", {}),
    "mountain_flower": ("alpine_aster", "Dağ Yıldızı", "flower", 1, "Yüksek yamaçların soğuğa dayanıklı çiçeği.", {}),
    "desert_flower": ("desert_bloom", "Çöl Çiçeği", "flower", 1, "Kuraklığa dayanan küçük çöl çiçeği.", {}),
    "volcanic_flower": ("ash_lily", "Kül Zambağı", "flower", 1, "Volkanik külde biten turuncu zambak.", {}),
    "autumn_flower": ("autumn_crocus", "Güz Çiğdemi", "flower", 1, "Sonbahar ormanında açan mor çiçek.", {}),
    "tropical_flower": ("hibiscus", "Ebegümeci", "flower", 1, "Tropik ormanın iri, parlak çiçeği.", {}),
    "fern": ("fern_frond", "Eğrelti Yaprağı", "fiber", 2, "Ormanın gölgesinde biten eğreltiden. Lif yerine geçer.", {}),
    "leaf_pile": ("dry_leaves", "Kuru Yaprak", "fiber", 1, "Yere dökülmüş yapraklar. Lif ve tutuşturucu.", {}),
    "cave_roots": ("cave_root", "Mağara Kökü", "fiber", 1, "Mağara tavanından sarkan sert kök.", {}),
    "vine": ("vine_strand", "Sarmaşık Dalı", "fiber", 2, "Sık ormanın sarmaşığından esnek dal.", {}),
    "swamp_roots": ("swamp_root", "Bataklık Kökü", "fiber", 1, "Çamura gömülü, ıslak kök.", {}),
    "mountain_grass": ("alpine_grass", "Dağ Otu", "fiber", 1, "Soğuk yamaçların kısa, sert otu.", {}),
    "heat_plant": ("heat_leaf", "Sıcak Yaprak", "fiber", 1, "Kurak toprakta biten kalın yaprak.", {}),
    "big_leaf": ("broad_leaf", "Geniş Yaprak", "fiber", 1, "Tropik ormanın dev yaprağı.", {}),
    "lichen": ("lichen_tuft", "Liken", "moss", 1, "Kaya ve kabukta biten liken. Yosun yerine geçer.", {}),
    "dead_bush": ("dry_twig", "Kuru Çalı Dalı", "fiber", 1, "Kurumuş çalının dalı. Lif yerine geçer.", {"wood": 1}),
    "mountain_shrub": ("shrub_twig", "Dağ Çalısı Dalı", "fiber", 1, "Dağ çalısının sert dalı.", {"wood": 1}),
    "swamp_shrub": ("swamp_leaf", "Bataklık Yaprağı", "fiber", 1, "Bataklık çalısının yaprağı.", {"reed": 1}),
    "ash_plant": ("ash_stem", "Kül Sapı", "fiber", 1, "Kül çölünde biten bitkinin sapı.", {"ash": 1}),
}


def _plant_products():
    from .nature import NATURE
    groups = {}
    for plant, (iid, name, base, n, desc, extra) in PLANT_PRODUCTS.items():
        if plant not in NATURE or base not in ITEMS:
            continue
        if iid not in ITEMS:
            b = ITEMS[base]
            _reg_item(iid, {"name": name, "cat": b["cat"], "stack": b.get("stack", 30), "material": True,
                            "value": b.get("value", 1), "desc": desc})
        d = {iid: n}
        d.update(extra)
        NATURE[plant]["drops"] = d
        groups.setdefault(base, []).append(iid)
    for base, ids in groups.items():
        g = list(ITEMS[base].get("group") or [base])
        g += [i for i in ids if i not in g]
        ITEMS[base]["group"] = g


def armor_durability(g):
    """Kuşanılan zırh parçalarının (kalkan dahil) toplam kalan / en yüksek dayanıklılığı (HUD zırh barı, Sağlık)."""
    cur = mx = 0.0
    for slot, it in (getattr(g, "equipment", None) or {}).items():
        if not it:
            continue
        info = ITEMS.get(it[0], {})
        if info.get("cat") != "armor" or not info.get("durability"):
            continue
        mx += info["durability"]
        cur += max(0.0, it[2] if len(it) > 2 else info["durability"])
    return int(cur), int(mx)


def register():
    if _REGISTERED:
        return
    _REGISTERED.append(True)
    for iid, d in NEW_ITEMS.items():
        if iid not in ITEMS:
            _reg_item(iid, dict(d))
    _plant_products()
    for rid, out, needs, st, tm, n in NEW_RECIPES:
        _reg_recipe(rid, out, needs, st, tm, n)
    # yeni nesneler ve canlı
    from . import world as W
    W.OBJ_SPECS["terrarium"] = {"hp": 10, "block": True}
    W.STRUCTURES.add("terrarium")
    from .nature import NATURE
    for k, n in NATURE.items():
        W.OBJ_SPECS.setdefault(k, {"hp": n["hp"], "block": n.get("block", False)})
        if n.get("regrow"):
            W.REGROW.setdefault(k, n["regrow"])
        if n.get("light"):
            W.GLOW_KINDS.add(k)
        if n["type"] == "tree":
            W.TREE_KINDS.add(k)
    from .entities import SPECS
    SPECS.setdefault("magma_hound", dict(MAGMA_HOUND))
    from .biomes import BIOMES
    for bid, wgt in (("volcanic", 1.6), ("ashlands", 1.0)):
        fa = BIOMES[bid].setdefault("fauna", [])
        if not any(k == "magma_hound" for k, _ in fa):
            fa.append(("magma_hound", wgt))
    from . import creature_voices as CV
    CV.VOICE.setdefault("magma_hound", "amb_magma_hound")
    from . import combat
    combat.ENV_RES.setdefault(L.LAVA_CAUSE, "res_heat")
    combat.ENV_RES.setdefault(L.POISON_CAUSE, "res_poison")
    from . import archaeology as A
    A.DISPLAYS["terrarium"] = ("Teraryum", ("creature",))
    A.DECOR.add("terrarium")
    _old_kind = A.item_kind
    if not getattr(_old_kind, "_v1036", False):
        def item_kind(item, _old=_old_kind):
            if ITEMS.get(item, {}).get("creature_jar"):
                return "creature"
            return _old(item)
        item_kind._v1036 = True
        A.item_kind = item_kind
    from . import audio_map as AM
    AM.CAPTIONS.update({"sfx_work_saw": "Testere sesi", "sfx_work_net": "Ağ atılıyor", "sfx_work_mortar": "Havan dövülüyor",
                        "sfx_work_loom": "Dokuma tezgâhı", "sfx_work_bow": "Yay gerildi", "sfx_work_armor": "Zırh şıngırtısı",
                        "sfx_swim": "Yüzülüyor", "sfx_wade": "Suda yürünüyor", "sfx_lava_bubble": "Lav fokurduyor",
                        "sfx_poison_bubble": "Zehirli su fokurduyor", "sfx_net_catch": "Ağla yakalandı",
                        "amb_magma_hound": "Magma tazısı hırlıyor", "sfx_river": "Nehir akıyor"})
    AM.CHANNEL_OF.update({"sfx_work_saw": "blocks", "sfx_work_net": "friendly", "sfx_work_mortar": "friendly",
                          "sfx_work_loom": "friendly", "sfx_work_bow": "friendly", "sfx_work_armor": "friendly",
                          "amb_magma_hound": "hostile", "sfx_river": "ambient", "sfx_lava_bubble": "ambient",
                          "sfx_poison_bubble": "ambient"})


register()


# ------------------------------------------------------------------ Game eklentisi
class V1036Mixin:
    # ---------------------------------------------------------------- tehlike çarpanı
    def hazard(self, amount):
        """v1.0.0.3.6: "Çevresel tehlikeler" ayarı (hazard_mult) her çevresel hasara uygulanır."""
        return amount * self.rules.get("hazard_mult", 1.0)

    # ---------------------------------------------------------------- yükseklik
    def altitude_temp(self):
        if getattr(self, "depth", 0):
            return 0.0
        from .biomes import altitude_temp
        p = self.player
        el = getattr(self.world, "elevation", None)
        if el is None:
            return 0.0
        return altitude_temp(el(int(p.x // TILE), int(p.y // TILE)))

    # ---------------------------------------------------------------- sıvılar
    def liquid_here(self):
        """(grup, derinlik, kayıt) ya da None. Teknede/uçarken sıvı yok sayılır."""
        if self.boat is not None or (getattr(self, "fly", False) and self.rules.get("creative")):
            return None
        p = self.player
        return L.info(self.world, int(p.x // TILE), int(p.y // TILE))

    def liquid_speed(self):
        li = self.liquid_here()
        return li[2]["speed"][li[1]] if li else 1.0

    def player_collides(self, px, py, r):
        return self.world.collides(px, py, r, swim=True)

    # ------------------------------------------------------------ nefes (v1.0.0.3.6 ek istek)
    def breath_drain(self, li):
        """Saniyede nefes kaybı. Su, bataklık ve zehirli suda: derin 6, orta 3; sığda yalnız yorgunken (enerji
        bitince yüzüstü düşersin) 5. Su Nefesi takısıyla 0."""
        if li is None or self.stat("water_breath") > 0:
            return 0.0
        grp, d, spec = li
        if grp == "lava":
            return 0.0
        if d >= 3:
            return 6.0
        if d == 2:
            return 3.0
        return 5.0 if self.health.stamina <= 0.5 else 0.0

    def _breath_tick(self, dt, li, needs):
        p = self.player
        if not hasattr(p, "breath"):
            p.breath = BREATH_MAX
        drain = self.breath_drain(li) if needs else 0.0
        if drain > 0:
            p.breath = max(0.0, p.breath - drain * dt)
            if p.breath <= 0:
                t = self.__dict__.get("_drown_t", 0.0) + dt
                if t >= 0.5:
                    t = 0.0
                    p.damage(self.hazard(L.DROWN_DMG * 0.5), L.DROWN_CAUSE)
                    self.fx("splash", p.x, p.y + 10, 0.5)
                self._drown_t = t
                if "drown" not in self._warned:
                    self._warned.add("drown")
                    self.msg("Nefesin bitti, boğuluyorsun! Hemen kıyıya çık.", 2.5)
            elif p.breath < 30 and "breath_low" not in self._warned:
                self._warned.add("breath_low")
                self.msg("Nefesin azalıyor.", 1.8)
        else:
            p.breath = min(BREATH_MAX, p.breath + 30.0 * dt)
            if p.breath > 60:
                self._warned.discard("drown")
                self._warned.discard("breath_low")

    def _liquid_tick(self, dt):
        """Her kare: sıvının içindeyken hız dışındaki bütün etkiler; lav kenarındaki sıcaklık (eski davranış)."""
        if self.dead:
            return
        p = self.player
        w = self.world
        needs = self.rules["needs"]
        li = self.liquid_here()
        st = self.__dict__.setdefault("_liq", {"key": None, "t": 0.0, "snd": 0.0, "pz": 0.0, "seen": []})
        self._breath_tick(dt, li, needs)
        if li is None:
            st["key"] = None
            st["pz"] = max(0.0, st["pz"] - dt)
            self._lava_edge(dt, needs)
            return
        grp, d, spec = li
        key = (grp, d)
        h = self.health
        if st["key"] != key:
            if st["key"] is None or st["key"][0] != grp:
                self.sound({"water": "splash", "marsh": "sfx_wade", "lava": "sfx_lava_bubble",
                            "poison": "sfx_poison_bubble"}.get(grp, "splash"))
                self.fx("fire", p.x, p.y + 4, 0.9) if grp == "lava" else self.fx("splash", p.x, p.y + 2, 0.7)
            first = grp + str(d) not in st["seen"]
            if first:
                st["seen"].append(grp + str(d))
            self.msg(self._liquid_text(grp, d, needs), 3.0 if first else 1.6)
            st["key"] = key
        # dayanıklılık: yüzme / sıvıda zor ilerleme
        cost = spec["stamina"][d]
        if cost and (p.moving or d >= spec["swim_from"]):
            h.spend(cost * dt)
        st["t"] += dt
        tick = st["t"] >= 0.5
        if tick:
            st["t"] = 0.0
        if grp == "water":
            if d >= 3 or w.tile_at(int(p.x // TILE), int(p.y // TILE)) not in (L.WATER,):
                h.wet = min(100.0, h.wet + 12.0 * dt)       # derin suda da ıslanılır (sağlık modülü sığı sayar)
            fl = w.river_flow(int(p.x // TILE), int(p.y // TILE)) if hasattr(w, "river_flow") else None
            if fl is not None:                               # nehir akıntısı yokuş aşağı sürükler
                nx = p.x + fl[0] * L.CURRENT_SPEED * dt
                ny = p.y + fl[1] * L.CURRENT_SPEED * dt
                if not self.player_collides(nx, p.y, p.radius):
                    p.x = nx
                if not self.player_collides(p.x, ny, p.radius):
                    p.y = ny
        elif grp == "marsh":
            if needs:
                h.add_contamination(0.5 * dt)
        elif grp == "lava":
            h.wet = 0.0
            if needs:
                h.body_temp = min(40.5, h.body_temp + 0.05 * dt * (1 - self.resist("res_heat")))
                if tick:
                    p.damage(self.hazard(spec["burn"][d] * 0.5), L.LAVA_CAUSE)
                    self.fx("fire", p.x, p.y + 6, 0.9)
        elif grp == "poison":
            if needs:
                st["pz"] += dt
                if tick:
                    p.damage(self.hazard(spec["dmg"][d] * 0.5), L.POISON_CAUSE)
                if st["pz"] > 2.5 / max(0.3, self.rules.get("hazard_mult", 1.0)) and not h.has("poison"):
                    h.add("poison")
        # sıvı sesleri
        st["snd"] -= dt
        if st["snd"] <= 0:
            if grp == "water" and p.moving:
                self.sound("sfx_swim" if d >= spec["swim_from"] else "sfx_wade")
                st["snd"] = 0.7
            elif grp == "marsh" and p.moving:
                self.sound("sfx_wade")
                st["snd"] = 0.8
            elif grp == "lava":
                self.sound("sfx_lava_bubble")
                st["snd"] = 1.4
            elif grp == "poison":
                self.sound("sfx_poison_bubble")
                st["snd"] = 1.2

    def _liquid_text(self, grp, d, needs):
        nm = L.describe(grp, d)
        if grp == "water":
            eff = ("yürüyebilirsin, ıslanırsın; enerjin biterse burada da boğulabilirsin" if d == 1 else
                   "yüzüyorsun: yavaşsın, enerji ve nefes harcarsın" if d == 2 else
                   "derin yüzme: nefesin hızla azalır, biterse boğulursun")
        elif grp == "marsh":
            eff = "çamurlu ve bulanık; çok yavaşlatır, hastalık bulaştırabilir"
        elif grp == "lava":
            eff = "YANIYORSUN! Hemen çık" if needs else "çok sıcak ve ağır; zor ilerlersin"
        elif grp == "poison":
            eff = "zehirler ve enerjini emer" if needs else "yapışkan ve ağır; zor ilerlersin"
        else:
            from game.v1036_fluids import POOL_TEXT
            eff = POOL_TEXT.get(grp, "ağır ilerlersin")
        return "%s: %s." % (nm, eff)

    def _lava_edge(self, dt, needs):
        """Lavın yanı çok sıcak: bitişikte durmak yakar (eski _lava_check; tehlike ayarıyla)."""
        from .biomes import LAVA
        p = self.player
        if needs and self.world.tile_near(p.x, p.y, p.radius + 10, {LAVA}):
            self._lava_t = getattr(self, "_lava_t", 0.0) + dt
            if self._lava_t >= 0.5:
                self._lava_t = 0.0
                p.damage(self.hazard(4.0), "Lav yanığı")
                self.fx("fire", p.x, p.y + 4, 0.8)
                if "lava" not in self._warned:
                    self._warned.add("lava")
                    self.msg("Lav çok sıcak! Uzak dur.", 2.5)
        else:
            self._lava_t = 0.0
            self._warned.discard("lava")

    # ---------------------------------------------------------------- böcek ağı ve kavanoz
    def try_catch(self):
        """Elde Böcek Ağı varsa önündeki küçük canlıyı kavanoza alır. True = eylem tüketildi."""
        it = self.selected_item()
        if isinstance(it, (list, tuple)):
            it = it[0] if it else None
        if it != "bug_net":
            return False
        p = self.player
        fx, fy = self.front_point(24)
        best, bd = None, 46.0 ** 2
        for a in self.animals.animals:
            if not a.alive or a.pet or a.kind not in JAR_OF:
                continue
            dd = (a.x - fx) ** 2 + (a.y - fy) ** 2
            if dd < bd:
                best, bd = a, dd
        self.sound("swing")
        if best is None:
            self.msg("Ağı savurdun ama yakında yakalanacak küçük bir canlı yok.", 1.8)
            return True
        jar = JAR_OF[best.kind]
        if not self.give({jar: 1}):
            return True
        best.alive = False
        self._wear(self.hotbar_index)
        self.sound("sfx_net_catch")
        self.burst(best.x, best.y, (0.9, 0.95, 0.7), 5)
        self.msg("%s yakalandı! Teraryumda sergileyebilirsin." % ITEMS[jar]["name"], 2.5)
        self._journal_mark("creatures", best.kind, None)
        self.stat_add("caught_jars", 1) if hasattr(self, "stat_add") else None
        return True

    def release_jar(self, slot_idx):
        s = self.inventory.slots[slot_idx]
        sp = ITEMS.get(s[0], {}).get("creature_jar") if s else None
        if not sp:
            return False
        p = self.player
        try:
            self.animals.spawn_at(sp, int(p.x // TILE), int(p.y // TILE), 0)
        except Exception:                      # noqa: BLE001 — serbest bırakma görsel bir eylemdir
            pass
        self.inventory.remove_from_slot(slot_idx, 1)
        self.msg("%s serbest bırakıldı." % ITEMS[s[0]]["name"].replace("Kavanozda ", ""), 1.8)
        self.burst(p.x, p.y + 14, (0.8, 1.0, 0.7), 4)
        return True

    # ---------------------------------------------------------------- nadir bitki keşfi
    def note_rare_plant(self, kind):
        from .nature import NATURE
        nm = NATURE[kind]["name"]
        if self._journal_mark("plants", "rare_" + kind, "Nadir bitki bulundu: %s" % nm):
            self.msg("Nadir bitki buldun: %s!" % nm, 4)
            self.sound("discover")

    # ---------------------------------------------------------------- ev: evcil alanı
    def pet_area_tick(self):
        """Ev konforunda evcil hayvan alanı (evcil yatağı) varsa: evdeki evcillerin sadakati ve sağlığı artar."""
        if not getattr(self, "shelter", {}).get("sheltered"):
            return 0
        try:
            score, have = self.comfort()
        except Exception:                      # noqa: BLE001
            return 0
        if not have.get("pets"):
            return 0
        p = self.player
        n = 0
        for a in self.animals.animals:
            if not (a.alive and a.pet) or (a.x - p.x) ** 2 + (a.y - p.y) ** 2 > (TILE * 7) ** 2:
                continue
            pt = a.pet
            pt["loyalty"] = min(100.0, pt.get("loyalty", 0.0) + 0.08)
            mx = getattr(a, "max_hp", None) or a.spec.get("hp", 10)
            a.hp = min(mx, a.hp + 0.15)
            n += 1
        if n and not self.__dict__.get("_pet_area_told"):
            self._pet_area_told = True
            self.msg("Evcil hayvan alanı: evdeki evcillerin daha hızlı iyileşiyor ve sana daha çok bağlanıyor.", 4)
        return n

    def v1036_second(self):
        self.pet_area_tick()
        self.apply_gear_maxes()

    # ---------------------------------------------------------------- kalıcı artış ekipmanları (ek istek)
    def base_max_health(self):
        sk = self.skill_rank("hardy") if hasattr(self, "skill_rank") else 0
        return 100.0 + 10.0 * sk + self.stat("max_health")

    def apply_gear_maxes(self):
        """Mana Yüzüğü: en yüksek mana ve dolma hızı. (Can, Yaşam Kalbi ile sağlık modülünde hesaplanır.)"""
        p = self.player
        if p is None:
            return
        sk = self.skill_rank("arcane") if hasattr(self, "skill_rank") else 0
        p.max_mana = 100.0 + 20.0 * sk + self.stat("max_mana")
        regen = self.stat("mana_regen")
        if regen and p.mana < p.max_mana:
            p.mana = min(p.max_mana, p.mana + 1.2 * regen)
        p.mana = min(p.mana, p.max_mana)
        self.health.effects = self.health._effects()

    # ---------------------------------------------------------------- ray eğimi
    def rail_slope(self, r):
        """Maden arabası: yüzeyde rayın gittiği yöndeki eğime göre hız (yokuş 0,55×, iniş 1,6×'e kadar)."""
        d = r.get("dir")
        el = getattr(self.world, "elevation", None)
        if not d or el is None or getattr(self, "depth", 0):
            return 1.0
        tx, ty = r["tx"], r["ty"]
        g = (el(tx + d[0] * 3, ty + d[1] * 3) - el(tx, ty)) / 3.0
        m = max(0.55, min(1.6, 1.0 - g * 90.0))
        r["slope"] = m
        return m

    # ---------------------------------------------------------------- istasyonların kendi üretimi
    # Her yerleştirilmiş istasyonun KENDİ kuyruğu (data["q"]) ve çıktı bölmesi (data["out"], 8 yuva) vardır.
    # İstasyonlar aynı anda, oyuncudan bağımsız çalışır; biten ürün istasyonun çıktısında bekler.


    def station_obj_kind(self, sid):
        from .recipes import STATIONS
        st = STATIONS.get(sid)
        return st.get("object") if st else None

    def nearest_station_obj(self, sid, extra=1.0):
        """Oyuncuya en yakın, bu istasyon türündeki yerleştirilmiş nesne (menzil içinde) ya da None."""
        from .recipes import STATIONS
        st = STATIONS.get(sid)
        if not st or not st.get("object"):
            return None
        p = self.player
        rr = int(st["range"] + extra) + 1
        tx0, ty0 = int(p.x // TILE), int(p.y // TILE)
        best, bd = None, (st["range"] + extra) * TILE
        for ty in range(ty0 - rr, ty0 + rr + 1):
            for tx in range(tx0 - rr, tx0 + rr + 1):
                o = self.world.obj_at(tx, ty)
                if o and o["kind"] == st["object"]:
                    d = math.hypot((tx + 0.5) * TILE - p.x, (ty + 0.5) * TILE - p.y)
                    if d <= bd:
                        best, bd = o, d
        return best

    def station_queue(self, obj):
        return obj["data"].setdefault("q", [])

    def station_output(self, obj):
        from .inventory import Inventory
        inv = Inventory(STATION_OUT)
        inv.load_list(obj["data"].get("out", []))
        return inv

    def _station_mark(self, obj):
        self.world.mark_changed(obj)
        live = self.__dict__.setdefault("_st_live", {})
        live[obj["id"]] = getattr(self, "depth", 0)

    def station_accepts(self, obj, r):
        k = obj["kind"]
        return r["station"] == k or (k == "workbench" and not r["station"])

    def station_status(self, obj, rid):
        r = self.recipe_by_id[rid]
        if r.get("hidden") and r["id"] not in getattr(self, "unlocked", ()):
            return "locked"
        if not self.station_accepts(obj, r):
            return "station"
        q = self.station_queue(obj)
        if self.rules["creative"]:
            return "queue" if len(q) >= _max_queue() else "ok"
        if not self.inventory.has_all(r["needs"]):
            return "materials"
        if len(q) >= _max_queue():
            return "queue"
        return "ok"

    def station_craft(self, obj, rid, count=1):
        """Malzemeleri düşer ve tarifi BU istasyonun kendi kuyruğuna ekler."""
        try:
            count = max(1, min(int(count), _max_queue()))
        except (TypeError, ValueError):
            count = 1
        r = self.recipe_by_id[rid]
        st = self.station_status(obj, rid)
        q = self.station_queue(obj)
        if st == "ok" and len(q) + count > _max_queue():
            st = "queue"
        if st == "ok" and not self.rules["creative"] and not self.inventory.has_all(
                {i: n * count for i, n in r["needs"].items()}):
            st = "materials"
        if st != "ok":
            self.msg({"station": "Bu tarif bu istasyonda yapılmaz.", "materials": "Malzemeler yetersiz.",
                      "queue": "Bu istasyonun kuyruğu dolu.", "locked": "Bu tarif henüz açılmadı."}[st], 1.8)
            return False
        if not self.rules["creative"]:
            for i, n in r["needs"].items():
                self.inventory.remove(i, n * count)
        t = self.craft_time(r) if r.get("station") else min(float(r.get("time", 1.0)), 1.5)
        q.extend([[rid, t, t] for _ in range(count)])
        self._station_mark(obj)
        self.sound("sfx_cook_sizzle" if obj["kind"] in ("cooking_pot", "stove", "oven", "ember_grill") else "craft")
        return True

    def station_cancel(self, obj, index):
        q = self.station_queue(obj)
        if not 0 <= index < len(q):
            return False
        rid = q.pop(index)[0]
        if not self.rules["creative"]:
            p = self.player
            for i, n in self.recipe_by_id[rid]["needs"].items():
                left = self.inventory.add(i, n)
                if left:
                    self.world.spawn_drop([i, left], p.x, p.y, delay=2.5)
        self._station_mark(obj)
        self.msg("Üretim iptal edildi, malzemeler iade edildi.", 1.8)
        return True

    def station_collect(self, obj):
        """İstasyonun çıktısındaki her şeyi çantaya alır. Alınan adet döner."""
        out = self.station_output(obj)
        moved = 0
        for i in range(out.size):
            moved += out.transfer_slot_to(i, self.inventory)
        obj["data"]["out"] = out.to_list()
        self._station_mark(obj)
        if moved:
            self.sound("pickup")
            self.msg("İstasyondaki ürünler çantaya alındı.", 1.6)
        elif any(out.slots):
            self.msg("Çanta dolu: ürünler istasyonda bekliyor.", 2)
        return moved

    def _station_finish(self, obj, rid):
        """Bir işi bitirir; ürün istasyonun çıktı bölmesine girer (nitelik, görev ve istatistikler ortak üretimle aynı).
        Çıktı doluysa False (iş bekler)."""
        r = self.recipe_by_id[rid]
        p = self.player
        near = math.hypot((obj["tx"] + 0.5) * TILE - p.x, (obj["ty"] + 0.5) * TILE - p.y) <= 4.0 * TILE
        if near and self.depth_of_obj(obj) and self.inventory.can_add_all({r["out"]: r["n"]}):
            keep_q = self.craft_queue                 # oyuncu yanındaysa ürün doğrudan çantaya
            self.craft_queue = [[rid, 0.0]]
            try:
                self.update_crafting(0.0)
            finally:
                self.craft_queue = keep_q
            return True
        out = self.station_output(obj)
        if not out.can_add_all({r["out"]: r["n"]}):
            return False
        keep_inv, keep_q = self.inventory, self.craft_queue
        self.inventory, self.craft_queue = out, [[rid, 0.0]]
        try:
            self.update_crafting(0.0)
        finally:
            self.inventory, self.craft_queue = keep_inv, keep_q
        obj["data"]["out"] = out.to_list()
        return True

    def depth_of_obj(self, obj):
        """İstasyon oyuncunun bulunduğu katmanda mı?"""
        return self.world.objects.get(obj["id"]) is obj

    def update_stations(self, dt):
        live = self.__dict__.get("_st_live")
        if live is None:                              # kayıttan sonra: kuyruğu olan istasyonları bul
            live = self.__dict__["_st_live"] = {}
            for d, w in (getattr(self, "layers", None) or {0: self.world}).items():
                for o in list(w.objects.values()):
                    if o["data"].get("q") if isinstance(o.get("data"), dict) else False:
                        live[o["id"]] = d
        if not live:
            return
        layers = getattr(self, "layers", None) or {getattr(self, "depth", 0): self.world}
        for oid, d in list(live.items()):
            w = layers.get(d) or (self.world if d == getattr(self, "depth", 0) else None)
            o = w.objects.get(oid) if w is not None else None
            if o is None:
                live.pop(oid, None)
                continue
            q = o["data"].get("q") or []
            if not q:
                live.pop(oid, None)
                continue
            job = q[0]
            job[1] -= dt
            if job[1] > 0:
                continue
            if self._station_finish(o, job[0]):
                q.pop(0)
                w.mark_changed(o) if hasattr(w, "mark_changed") else None
                o["data"].pop("full", None)
            else:
                job[1] = 0.0
                if not o["data"].get("full"):
                    o["data"]["full"] = True
                    self.msg("İstasyonun çıktı bölmesi dolu: ürünleri al.", 2.5)

    # ---------------------------------------------------------------- köy iş sesleri
    def village_work_sound(self, n):
        snd = WORK_SOUNDS.get(n.prof)
        if snd:
            self.sound(snd)
        col = WORK_FX.get(n.prof)
        if col:
            self.burst(n.x + 6, n.y + 6, col, 3)


def install(Game):
    """Game'e v1.0.0.3.6 davranışlarını bağlar (bir kez)."""
    if getattr(Game, "_v1036", False):
        return
    Game._v1036 = True
    for name, fn in V1036Mixin.__dict__.items():
        if callable(fn) and not name.startswith("__") and not hasattr(Game, name):
            setattr(Game, name, fn)
    # lav kontrolü artık bütün sıvıları yönetir
    Game._lava_check = V1036Mixin._liquid_tick
    from .v1036_packs import install as _packs_install     # paketlerdeki yeni eşyalar (av, olta, ağaç, araçlar)

    _old_try = Game.try_weapon_attack

    def held_staff_spell(self):
        """v1.0.0.3.6: Büyü düğmesi ve büyü yuvası düğmeleri ekrandan kalktı. Elde bir asa varken tek eylem düğmesi
        1. hızlı yuvadaki büyüyü yapar. (v1.0.0.3.7'nin asa sistemi bu yöntemi değiştirip her asanın kendi büyüsünü
        döndürür.) Dönüş: büyü kimliği ya da asa yoksa / yuva boşsa None."""
        it, _s = self.weapon()
        if not it or ITEMS[it].get("sub") != "staff" or not hasattr(self, "spellbook"):
            return None
        sid = self.spellbook["slots"][0]
        return sid if sid is not None and self.knows_spell(sid) else None

    def try_weapon_attack(self, *a, **kw):
        if self.try_catch():
            return True
        sid = self.held_staff_spell()
        if sid is not None:
            self.cast_spell(sid=sid)
            return True                                      # bekleme / mana mesajı da bir dokunuşu karşılar
        it, _s = self.weapon()
        if it and ITEMS[it].get("sub") == "staff" and "staff_slot_hint" not in self._warned:
            self._warned.add("staff_slot_hint")
            self.msg("Asayla büyü yapmak için Büyü Kitabı'nda 1. hızlı yuvaya bir büyü koy.", 3)
        return _old_try(self, *a, **kw)
    Game.try_weapon_attack = try_weapon_attack
    Game.held_staff_spell = held_staff_spell

    _old_nat = Game._interact_nature

    def _interact_nature(self, obj, spec, cx, cy):
        k = obj["kind"]
        r = _old_nat(self, obj, spec, cx, cy)
        if spec.get("rare") and (obj["kind"] != k or obj["id"] in self.world.removed or
                                 obj.get("state") not in (None, "", "berries")):
            self.note_rare_plant(k)
        return r
    Game._interact_nature = _interact_nature

    _old_use = Game.use_slot

    def use_slot(self, idx):
        s = self.inventory.slots[idx] if 0 <= idx < len(self.inventory.slots) else None
        if s and ITEMS.get(s[0], {}).get("creature_jar"):
            front = self.find_target_object()
            if not (front and front["kind"] == "terrarium"):
                return self.release_jar(idx)
        return _old_use(self, idx)
    Game.use_slot = use_slot

    _old_craft = Game.craft

    def craft(self, rid, count=1):
        """İstasyon tarifi, yanındaki istasyonun kendi kuyruğunda üretilir (çantadan istense de)."""
        r = self.recipe_by_id.get(rid)
        if r and r.get("station"):
            o = self.nearest_station_obj(r["station"], extra=0.0)
            if o is not None:
                return self.station_craft(o, rid, count)
        return _old_craft(self, rid, count)
    Game.craft = craft

    _old_uc = Game.update_crafting

    def update_crafting(self, dt):
        _old_uc(self, dt)
        if dt > 0 and not getattr(self, "is_guest_turn", False):     # misafir sırası istasyonları hızlandırmasın
            self.update_stations(dt)
    Game.update_crafting = update_crafting

    _old_sel = Game.use_selected

    def use_selected(self):
        it = self.selected_item()
        if it == "bug_net" and not getattr(self, "ghost", False):
            self.try_catch()
            return None
        if it and ITEMS.get(it, {}).get("creature_jar") and not getattr(self, "ghost", False):
            front = self.find_target_object()
            if front and front["kind"] == "terrarium":
                return self.display_put(front, self.hotbar_index)
            return self.release_jar(self.hotbar_index)
        return _old_sel(self)
    Game.use_selected = use_selected

    _old_v050 = Game._v050_second

    def _v050_second(self):
        r = _old_v050(self)
        self.v1036_second()
        return r
    Game._v050_second = _v050_second
    _packs_install(Game)
    from game.v1036_shield import install as _shield_install
    _shield_install(Game)
    from game.v1036_fluids import install as _fluids_install       # renkli sıvılar ve gazlar
    _fluids_install(Game)


def _max_queue():
    from .recipes import MAX_QUEUE
    return MAX_QUEUE


def flow_angle(fl):
    return math.atan2(fl[1], fl[0]) if fl else 0.0
