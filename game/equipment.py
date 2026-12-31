"""v0.3.0: merkezî ekipman, istasyon, işleme, simya ve mekanik veri modeli.

Bütün yeni eşyalar ve tarifler burada VERİ olarak tanımlanır ve items.ITEMS / recipes.RECIPES
içine kaydedilir. Eşya alanları (uygun olduğu ölçüde):
  id, name, desc, cat, sub, rarity (temel), stack, durability, damage / defense, props (özel özellikler),
  slot (kuşanma yeri), material (malzeme kademesi), upgrade (en yüksek seviye), repair (tamir malzemesi),
  value (ileride ticaret için), recipe (tarif kimliği)
Eşya ÖRNEKLERİ (envanterdeki tek bir kılıç vb.) yuvanın 4. alanında meta taşır:
  {"r": nadirlik 0-4, "lvl": geliştirme seviyesi, "tr": {nitelik: miktar}, "md": en yüksek dayanıklılık,
   "fx": özel etki}"""

import math

from .items import ITEMS, CATEGORY_NAMES, CATEGORY_ORDER
from .recipes import RECIPES, RECIPE_BY_ID, STATIONS

# ------------------------------------------------------------------ nadirlik
RARITY = [
    {"name": "Sıradan", "color": (0.85, 0.85, 0.85), "stat": 1.00, "dur": 1.00, "traits": 0},
    {"name": "Yaygın", "color": (0.55, 0.9, 0.5), "stat": 1.06, "dur": 1.15, "traits": 0},
    {"name": "Nadir", "color": (0.4, 0.65, 1.0), "stat": 1.13, "dur": 1.30, "traits": 1},
    {"name": "Destansı", "color": (0.75, 0.45, 1.0), "stat": 1.22, "dur": 1.50, "traits": 1},
    {"name": "Efsanevi", "color": (1.0, 0.7, 0.2), "stat": 1.35, "dur": 1.80, "traits": 2},
]

# ------------------------------------------------------------------ nitelikler (geliştirmede seçilir)
TRAITS = {
    "dmg": {"name": "Hasar", "step": 0.12, "for": ("weapon",), "desc": "+%12 hasar"},
    "spd": {"name": "Saldırı Hızı", "step": 0.08, "for": ("weapon",), "desc": "-%8 bekleme süresi"},
    "crit": {"name": "Kritik Vuruş", "step": 0.05, "for": ("weapon",), "desc": "+%5 kritik ihtimali"},
    "def": {"name": "Savunma", "step": 0.15, "for": ("armor",), "desc": "+%15 savunma"},
    "move": {"name": "Hareket Kolaylığı", "step": 0.03, "for": ("armor",), "desc": "+%3 hareket hızı"},
    "dur": {"name": "Dayanıklılık", "step": 0.20, "for": ("weapon", "armor", "tool"), "desc": "+%20 dayanıklılık"},
    "res_cold": {"name": "Soğuk Direnci", "step": 0.15, "for": ("armor",), "desc": "+%15 soğuk direnci"},
    "res_heat": {"name": "Sıcak Direnci", "step": 0.15, "for": ("armor",), "desc": "+%15 sıcak direnci"},
    "res_poison": {"name": "Zehir Direnci", "step": 0.15, "for": ("armor",), "desc": "+%15 zehir direnci"},
    "power": {"name": "Verim", "step": 1.0, "for": ("tool",), "desc": "+1 toplama gücü"},
}

# ------------------------------------------------------------------ istasyonlar (12)
STATION_DEFS = {
    "workbench": ("Çalışma Tezgâhı", "Temel üretim: aletler, yapılar, raylar."),
    "stonecutter": ("Taş Kesme Tezgâhı", "Taş tuğla, cilalı obsidyen."),
    "furnace": ("Demirci Ocağı", "Cevheri külçeye eritir, alaşım yapar. Kömür yakar."),
    "anvil": ("Örs", "Metal aletler; ekipman geliştirme ve metal tamiri."),
    "weapon_bench": ("Silah Tezgâhı", "Kılıç, balta, hançer, mızrak, çekiç, yay, arbalet, mühimmat."),
    "armor_bench": ("Zırh Tezgâhı", "Metal zırh parçaları ve kalkanlar."),
    "loom": ("Dokuma Tezgâhı", "Kumaş, ip, kumaş zırh astarı."),
    "leather_bench": ("Deri İşleme Tezgâhı", "Deri, deri zırh, yay kirişi; deri tamiri."),
    "alchemy": ("Simya Masası", "İksirler, panzehirler, tedaviler."),
    "jewelry": ("Mücevher Tezgâhı", "Yüzük, kolye, bileklik, tılsım."),
    "mechanic": ("Mekanik Atölye", "Dişli, yay, tuzak, mekanik kapı, tetikleyici."),
    "crystal_table": ("Kristal İşleme Masası", "Kristal ve yıldız alaşımı, asalar; kristal tamiri."),
}

# ------------------------------------------------------------------ malzeme kademeleri
# dmg: temel silah hasarı · def: zırh çarpanı · dur: temel dayanıklılık · ingot: tamir/geliştirme malzemesi
MATERIALS = {
    "bronze": {"name": "Bronz", "dmg": 7, "def": 2.0, "dur": 130, "ingot": "bronze_ingot", "tier": 1,
               "station_fix": "anvil", "rarity": 0},
    "steel": {"name": "Çelik", "dmg": 10, "def": 3.0, "dur": 210, "ingot": "steel_ingot", "tier": 2,
              "station_fix": "anvil", "rarity": 0},
    "silver": {"name": "Gümüş", "dmg": 9, "def": 2.6, "dur": 170, "ingot": "silver_alloy", "tier": 2,
               "station_fix": "anvil", "rarity": 1},
    "gold": {"name": "Altın", "dmg": 9, "def": 2.6, "dur": 150, "ingot": "gold_alloy", "tier": 2,
             "station_fix": "anvil", "rarity": 1},
    "crystal": {"name": "Kristal", "dmg": 14, "def": 4.0, "dur": 260, "ingot": "crystal_alloy", "tier": 3,
                "station_fix": "crystal_table", "rarity": 2},
    "star": {"name": "Yıldız", "dmg": 19, "def": 5.5, "dur": 400, "ingot": "star_alloy", "tier": 4,
             "station_fix": "crystal_table", "rarity": 3},
    "leather": {"name": "Deri", "dmg": 0, "def": 1.0, "dur": 110, "ingot": "leather", "tier": 0,
                "station_fix": "leather_bench", "rarity": 0},
}

# ------------------------------------------------------------------ silah türleri (8)
# mult: hasar çarpanı · cd: saldırı bekleme (sn) · reach: ek erişim (px) · crit · dtype: hasar türü
WEAPON_TYPES = {
    "sword": {"name": "Kılıç", "mult": 1.0, "cd": 0.45, "reach": 14, "crit": 0.08, "dtype": "slash", "ingots": 2,
              "desc": "Dengeli hasar ve hız."},
    "war_axe": {"name": "Savaş Baltası", "mult": 1.45, "cd": 0.78, "reach": 12, "crit": 0.06, "dtype": "slash",
                "ingots": 3, "desc": "Yavaş ama güçlü vuruş. Ağaç da keser."},
    "dagger": {"name": "Hançer", "mult": 0.6, "cd": 0.24, "reach": 4, "crit": 0.22, "dtype": "pierce", "ingots": 1,
               "desc": "Çok hızlı saldırı, yüksek kritik."},
    "spear": {"name": "Mızrak", "mult": 0.95, "cd": 0.62, "reach": 36, "crit": 0.08, "dtype": "pierce", "ingots": 1,
              "desc": "Uzun erişim: düşmanı uzakta tut."},
    "hammer": {"name": "Savaş Çekici", "mult": 1.8, "cd": 0.98, "reach": 12, "crit": 0.04, "dtype": "blunt",
               "ingots": 4, "desc": "Ağır darbe, geri itme; zırhlı düşmanlara karşı etkili."},
    "bow": {"name": "Yay", "mult": 1.0, "cd": 0.72, "range": 270, "crit": 0.1, "dtype": "pierce", "ammo": "arrow",
            "desc": "Ok ile uzaktan saldırı."},
    "crossbow": {"name": "Arbalet", "mult": 1.8, "cd": 1.45, "range": 330, "crit": 0.12, "dtype": "pierce",
                 "ammo": "bolt", "desc": "Daha güçlü ama daha yavaş; cıvata kullanır."},
    "staff": {"name": "Asa", "mult": 1.3, "cd": 0.9, "range": 250, "crit": 0.06, "dtype": "energy",
              "stamina": 12, "desc": "Enerji topu fırlatır; dayanıklılık (enerji) harcar."},
}
MELEE_MATERIALS = ("bronze", "steel", "silver", "crystal", "star")

# ------------------------------------------------------------------ zırh parçaları
ARMOR_PIECES = {
    "helmet": {"name": "Miğfer", "slot": "head", "def": 1.0, "share": 1},
    "chest": {"name": "Göğüslük", "slot": "chest", "def": 2.5, "share": 3},
    "gloves": {"name": "Eldiven", "slot": "hands", "def": 0.8, "share": 1},
    "pants": {"name": "Pantolon", "slot": "legs", "def": 1.8, "share": 2},
    "boots": {"name": "Bot", "slot": "feet", "def": 0.9, "share": 1},
}
ARMOR_MATERIALS = ("leather", "bronze", "steel", "crystal", "star")
# malzemeye göre çevresel koruma
ARMOR_PROPS = {
    "leather": {"res_cold": 0.06},
    "bronze": {"res_fall": 0.05},
    "steel": {"res_fall": 0.1, "move": -0.01},
    "crystal": {"res_poison": 0.06, "res_heat": 0.04},
    "star": {"res_cold": 0.05, "res_heat": 0.05, "res_poison": 0.05},
}
SHIELDS = {
    "wood_shield": {"name": "Tahta Kalkan", "block": 0.5, "dur": 90, "needs": {"wood": 6, "rope": 1}, "st": "workbench"},
    "bronze_shield": {"name": "Bronz Kalkan", "block": 0.6, "dur": 160, "needs": {"bronze_ingot": 3, "wood": 2},
                      "st": "armor_bench", "mat": "bronze"},
    "steel_shield": {"name": "Çelik Kalkan", "block": 0.75, "dur": 260, "needs": {"steel_ingot": 3, "leather": 1},
                     "st": "armor_bench", "mat": "steel"},
    "crystal_shield": {"name": "Kristal Kalkan", "block": 0.82, "dur": 320, "needs": {"crystal_alloy": 3, "steel_ingot": 1},
                       "st": "armor_bench", "mat": "crystal"},
}
EQUIP_SLOTS = ("head", "chest", "hands", "legs", "feet", "offhand", "bag", "ring1", "ring2", "neck", "wrist", "charm",
               "cape", "belt", "brooch", "accessory", "spare1", "sleepbag")
# v1.0.0.3.4: ekipman 9×2 = 18 yuva. Yedek 2 ve Yedek 3 kaldırıldı, yerine Uyku Tulumu yuvası geldi.
REMOVED_EQUIP_SLOTS = ("spare2", "spare3")
SLOT_NAMES = {"head": "Baş", "chest": "Gövde", "hands": "Eller", "legs": "Bacaklar", "feet": "Ayaklar",
              "offhand": "Kalkan", "bag": "Kese", "ring1": "Yüzük", "ring2": "Yüzük", "neck": "Kolye", "wrist": "Bileklik",
              "charm": "Tılsım", "cape": "Pelerin", "belt": "Kemer", "brooch": "Broş", "accessory": "Aksesuar",
              "spare1": "Yedek", "sleepbag": "Tulum"}
# v0.5.1: Yedek yuvaları kuşanılabilir her eşyayı saklar ama etki vermez (hızlı değiştirme için)
SPARE_SLOTS = ("spare1",)
# v1.0.0.3.8 (kullanıcı, onaylı taslak): ekipman ayrı 5x5 pencerede; 18 yuvanın ardından 7 adsız yedek yuva
EXTRA_SPARES = tuple("spare%d" % i for i in range(4, 11))
EQUIP_SLOTS = EQUIP_SLOTS + EXTRA_SPARES
SPARE_SLOTS = SPARE_SLOTS + EXTRA_SPARES
for _k in EXTRA_SPARES:
    SLOT_NAMES[_k] = ""

# ------------------------------------------------------------------ takılar (yuva sınırlı)
ACCESSORIES = {
    "copper_ring": {"name": "Bakır Yüzük", "kind": "ring", "props": {"def": 1}, "needs": {"copper_ingot": 1},
                    "desc": "+1 savunma."},
    "ruby_ring": {"name": "Yakut Yüzük", "kind": "ring", "props": {"res_heat": 0.3},
                  "needs": {"gold_alloy": 1, "ruby": 1}, "desc": "Sıcağa karşı %30 direnç."},
    "sapphire_ring": {"name": "Safir Yüzük", "kind": "ring", "props": {"res_cold": 0.3},
                      "needs": {"silver_alloy": 1, "sapphire": 1}, "desc": "Soğuğa karşı %30 direnç."},
    "emerald_ring": {"name": "Zümrüt Yüzük", "kind": "ring", "props": {"res_poison": 0.4},
                     "needs": {"gold_alloy": 1, "emerald": 1}, "desc": "Zehre karşı %40 direnç."},
    "diamond_ring": {"name": "Elmas Yüzük", "kind": "ring", "props": {"crit": 0.08},
                     "needs": {"gold_alloy": 1, "diamond": 1}, "desc": "+%8 kritik vuruş."},
    "amethyst_necklace": {"name": "Ametist Kolye", "kind": "neck", "props": {"stamina_regen": 0.3},
                          "needs": {"silver_alloy": 1, "amethyst": 2}, "desc": "Dayanıklılık %30 hızlı dolar."},
    "explorer_amulet": {"name": "Kâşif Muskası", "kind": "neck", "props": {"light": 60},
                        "needs": {"gold_alloy": 1, "crystal_shard": 2}, "desc": "Karanlıkta daha geniş görüş."},
    "silver_bracelet": {"name": "Gümüş Bileklik", "kind": "wrist", "props": {"move": 0.05},
                        "needs": {"silver_alloy": 2}, "desc": "+%5 hareket hızı."},
    "star_charm": {"name": "Yıldız Tılsımı", "kind": "charm", "props": {"res_cold": 0.15, "res_heat": 0.15,
                                                                      "res_poison": 0.15},
                   "needs": {"star_alloy": 1, "relic": 1}, "desc": "Bütün çevresel etkilere %15 direnç."},
    "bone_charm": {"name": "Kemik Tılsım", "kind": "charm", "props": {"def": 2},
                   "needs": {"ancient_coin": 3, "leather": 1}, "desc": "+2 savunma."},
}
ACCESSORIES.update({   # v0.5.1: pelerin, kemer ve broş yuvaları için takılar
    "wool_cape": {"name": "Yün Pelerin", "kind": "cape", "props": {"res_cold": 0.2}, "needs": {"wool": 4, "cloth": 1},
                  "desc": "Soğuğa karşı %20 direnç.", "st": "loom"},
    "desert_cloak": {"name": "Çöl Pelerini", "kind": "cape", "props": {"res_heat": 0.2},
                     "needs": {"cloth": 3, "cactus_flesh": 1}, "desc": "Sıcağa karşı %20 direnç.", "st": "loom"},
    "leather_belt": {"name": "Deri Kemer", "kind": "belt", "props": {"def": 1, "stamina_regen": 0.1},
                     "needs": {"leather": 2}, "desc": "+1 savunma, enerji %10 hızlı dolar.", "st": "leather_bench"},
    "copper_brooch": {"name": "Bakır Broş", "kind": "brooch", "props": {"crit": 0.03},
                      "needs": {"copper_ingot": 1, "cloth": 1}, "desc": "+%3 kritik vuruş."},
})
ACC_SLOTS = {"ring": ("ring1", "ring2"), "neck": ("neck",), "wrist": ("wrist",), "charm": ("charm",),
             "cape": ("cape",), "belt": ("belt",), "brooch": ("brooch",), "bag": ("bag",),
             "sleepbag": ("sleepbag",)}

# ------------------------------------------------------------------ iksirler (simya)
# buff: süreli etki (aynı iksir süreyi yeniler, birikmez) · group: aynı gruptan yalnızca biri
POTIONS = {
    "health_potion": {"name": "Sağlık İksiri", "heal": 40, "needs": {"berry": 3, "flower": 2, "wooden_bowl": 1},
                      "desc": "Anında 40 sağlık. 20 sn içinde yeniden içilemez.", "cooldown": 20},
    "stamina_tonic": {"name": "Enerji Toniği", "stamina": 100, "buff": ("stamina_regen", 0.6, 60),
                      "needs": {"glow_mushroom": 1, "berry": 2, "wooden_bowl": 1},
                      "desc": "Yorgunluğu giderir, 60 sn hızlı toparlanma."},
    "strong_antidote": {"name": "Güçlü Panzehir", "cure": ["poison"], "buff": ("res_poison", 0.8, 120),
                        "needs": {"poison_herb": 1, "moss": 1, "wooden_bowl": 1},
                        "desc": "Zehri temizler, 2 dk zehir direnci."},
    "cure_potion": {"name": "Şifa İksiri", "cure": ["infection", "stomach", "infected_wound", "cold"],
                    "needs": {"herbal_remedy": 1, "mushroom": 2, "wooden_bowl": 1},
                    "desc": "Enfeksiyon, mide rahatsızlığı ve üşütmeyi tedavi eder."},
    "warmth_potion": {"name": "Sıcaklık İksiri", "buff": ("res_cold", 0.7, 180),
                      "needs": {"cactus_flesh": 1, "coal": 1, "wooden_bowl": 1},
                      "desc": "3 dk soğuğa karşı koruma."},
    "cooling_potion": {"name": "Serinlik İksiri", "buff": ("res_heat", 0.7, 180),
                       "needs": {"winter_berry": 2, "wooden_bowl": 1}, "desc": "3 dk sıcağa karşı koruma."},
    "ironskin_potion": {"name": "Demir Deri İksiri", "buff": ("def", 10, 90), "group": "combat",
                        "needs": {"iron_ore": 2, "moss": 1, "wooden_bowl": 1}, "desc": "90 sn +10 savunma."},
    "strength_potion": {"name": "Güç İksiri", "buff": ("dmg", 0.25, 90), "group": "combat",
                        "needs": {"ruby": 1, "raw_meat": 1, "wooden_bowl": 1}, "desc": "90 sn +%25 hasar."},
    "vision_potion": {"name": "Görüş İksiri", "buff": ("light", 110, 180),
                      "needs": {"glow_mushroom": 2, "crystal_shard": 1, "wooden_bowl": 1},
                      "desc": "3 dk karanlıkta çok daha geniş görüş."},
}
MAX_BUFFS = 3

# ------------------------------------------------------------------ mekanik
MECHANICAL = {
    "gear": {"name": "Dişli", "cat": "material", "needs": {"iron_ingot": 1}, "n": 2, "desc": "Mekanik parça."},
    "spring": {"name": "Yay Parçası", "cat": "material", "needs": {"steel_ingot": 1}, "n": 2,
               "desc": "Tuzak ve kilitler için yaylı parça."},
    "spike_trap": {"name": "Diken Tuzağı", "cat": "placeable", "place": "spike_trap",
                   "needs": {"iron_ingot": 1, "wood": 2}, "n": 2,
                   "desc": "Üzerine basan saldırgan canlıya 10 hasar (8 kullanım)."},
    "bear_trap": {"name": "Kapan", "cat": "placeable", "place": "bear_trap",
                  "needs": {"spring": 1, "gear": 1, "iron_ingot": 1}, "n": 1,
                  "desc": "Yakaladığı canlıyı 4 sn tutar ve yaralar."},
    "pressure_plate": {"name": "Basınç Plakası", "cat": "placeable", "place": "pressure_plate",
                       "needs": {"gear": 1, "stone": 2}, "n": 1,
                       "desc": "Tetikleyici: üstüne canlı basınca 2 karo içindeki tuzakları kurar ve uyarır."},
    "mech_door": {"name": "Kilitli Mekanik Kapı", "cat": "placeable", "place": "mech_door",
                  "needs": {"gear": 2, "spring": 1, "wood": 4}, "n": 1,
                  "desc": "Yalnızca sen yaklaşınca açılır (mekanik kilit)."},
    "rail_kit": {"name": "Ray (Mekanik)", "cat": None, "out": "rail", "needs": {"gear": 1, "iron_ingot": 1, "wood": 2},
                 "n": 10, "desc": ""},
}

# ------------------------------------------------------------------ boss ödülleri / özel malzemeler
SPECIAL_MATERIALS = {
    "golem_core": ("Golem Çekirdeği", "Taş Golem'in kalbi. Efsanevi çekiç yapımında."),
    "venom_gland": ("Zehir Bezi", "Kraliçe Örümcek'ten. Zehirli hançer ve güçlü panzehirde."),
    "spider_silk": ("Örümcek İpeği", "Çok sağlam lif. Hafif zırh ve yay kirişinde."),
    "wyrm_scale": ("Kor Yılanı Pulu", "Kor Yılanı'nın ateşe dayanıklı pulu."),
}


def _reg_item(iid, data):
    data.setdefault("stack", 1)
    data.setdefault("rarity", 0)
    data.setdefault("value", 1)
    ITEMS[iid] = data


BOSS_RECIPES = {"w_golem_hammer", "w_venom_dagger", "a_wyrm_scale_chest", "w_composite_bow", "w_star_staff"}


def _reg_recipe(rid, out, needs, station, time=3.0, n=1, hidden=False):
    r = {"id": rid, "out": out, "n": n, "needs": dict(needs), "station": station, "time": time}
    if hidden:
        r["hidden"] = True
        r["tier"] = 4 if "star" in rid else 3            # parşömenle öğrenme sırası
        if rid in BOSS_RECIPES:
            r["boss"] = True                             # yalnızca boss ganimetiyle
    RECIPES.append(r)
    RECIPE_BY_ID[rid] = r


def register():
    """Bütün v0.3.0 verisini ITEMS / RECIPES / STATIONS içine ekler (bir kez)."""
    if ITEMS.get("bronze_ingot"):
        return
    CATEGORY_NAMES.update({"armor": "Zırh", "accessory": "Takı", "potion": "İksir", "ammo": "Mühimmat"})
    for c in ("armor", "accessory", "ammo"):
        if c not in CATEGORY_ORDER:
            CATEGORY_ORDER.insert(2, c)
    if "potion" not in CATEGORY_ORDER:
        CATEGORY_ORDER.insert(3, "potion")

    # --- istasyonlar
    for sid, (nm, desc) in STATION_DEFS.items():
        if sid != "workbench":
            STATIONS[sid] = {"name": nm, "object": sid, "range": 2.5}
            _reg_item(sid, {"name": nm, "cat": "placeable", "stack": 2, "place": sid, "desc": desc,
                            "sub": "station"})
        else:
            STATIONS[sid]["name"] = nm
    for sid, needs in (("stonecutter", {"stone": 8, "wood": 4}), ("furnace", {"stone": 14, "clay": 4, "coal": 2}),
                       ("anvil", {"iron_ingot": 4, "stone": 4}), ("weapon_bench", {"wood": 8, "iron_ingot": 2}),
                       ("armor_bench", {"wood": 6, "iron_ingot": 3, "leather": 1}),
                       ("loom", {"wood": 8, "fiber": 10}), ("leather_bench", {"wood": 6, "stone": 2, "fiber": 4}),
                       ("alchemy", {"wood": 4, "stone": 4, "wooden_bowl": 2, "mushroom": 2}),
                       ("jewelry", {"wood": 4, "silver_ingot": 1, "stone": 4}),
                       ("mechanic", {"wood": 6, "iron_ingot": 3, "stone": 4}),
                       ("crystal_table", {"stone_brick": 4, "crystal_shard": 4, "silver_ingot": 2})):
        st = "workbench" if sid in ("stonecutter", "furnace", "loom", "leather_bench", "alchemy") else \
            ("furnace" if sid == "anvil" else "anvil")
        if sid == "crystal_table":
            st = "stonecutter"
        _reg_recipe("st_" + sid, sid, needs, st, 4.0)

    # --- işlenmiş malzemeler
    simple = {
        "copper_ingot": ("Bakır Külçe", "Eritilmiş bakır. Bronz ve takılarda."),
        "tin_ingot": ("Kalay Külçe", "Bronz yapımında bakırla karıştırılır."),
        "iron_ingot": ("Demir Külçe", "Sağlam aletler, mekanik parçalar ve çelik için."),
        "silver_ingot": ("Gümüş Külçe", "Gümüş alaşımı ve takılar için."),
        "gold_ingot": ("Altın Külçe", "Altın alaşımı ve takılar için."),
        "bronze_ingot": ("Bronz", "Bakır + kalay alaşımı. Erken aşama ekipman."),
        "steel_ingot": ("Çelik", "Demir + kömür. Orta aşama, dayanıklı ekipman."),
        "silver_alloy": ("Gümüş Alaşımı", "Gümüş + bakır. Hafif ve parlak; takılar ve özel silahlar."),
        "gold_alloy": ("Altın Alaşımı", "Altın + gümüş. Değerli taş yuvaları."),
        "crystal_alloy": ("Kristal Alaşımı", "İleri aşama. Hafif ve çok sert; asaların özü."),
        "star_alloy": ("Yıldız Alaşımı", "En ileri aşama. Yıldız taşından dövülür."),
        "stone_brick": ("Taş Tuğla", "Kesilmiş taş. Gelişmiş istasyonlarda."),
        "polished_obsidian": ("Cilalı Obsidyen", "Keskin kenarlı volkanik cam."),
        "refined_crystal": ("Arıtılmış Kristal", "İşlenmiş kristal cevheri."),
        "cloth": ("Kumaş", "Dokunmuş lif. Astar ve sargılarda."),
        "hide": ("Ham Post", "Avlanan hayvanlardan. Deri işlemede tabaklanır."),
        "leather": ("Deri", "Tabaklanmış post. Deri zırh ve kemerlerde."),
    }
    for iid, (nm, desc) in simple.items():
        _reg_item(iid, {"name": nm, "cat": "material", "stack": 50, "material": True, "desc": desc,
                        "sub": "ingot" if "ingot" in iid or "alloy" in iid else "processed"})
    for iid, (nm, desc) in SPECIAL_MATERIALS.items():
        _reg_item(iid, {"name": nm, "cat": "material", "stack": 20, "material": True, "desc": desc, "rarity": 3,
                        "sub": "boss"})
    smelt = [("copper_ingot", {"copper_ore": 2, "coal": 1}), ("tin_ingot", {"tin_ore": 2, "coal": 1}),
             ("iron_ingot", {"iron_ore": 2, "coal": 1}), ("silver_ingot", {"silver_ore": 2, "coal": 1}),
             ("gold_ingot", {"gold_ore": 2, "coal": 1})]
    for out, needs in smelt:
        _reg_recipe("smelt_" + out, out, needs, "furnace", 4.0)
    _reg_recipe("alloy_bronze", "bronze_ingot", {"copper_ingot": 2, "tin_ingot": 1}, "furnace", 5.0, n=2)
    _reg_recipe("alloy_steel", "steel_ingot", {"iron_ingot": 2, "coal": 2}, "furnace", 6.0)
    _reg_recipe("alloy_silver", "silver_alloy", {"silver_ingot": 1, "copper_ingot": 1}, "furnace", 5.0)
    _reg_recipe("alloy_gold", "gold_alloy", {"gold_ingot": 1, "silver_ingot": 1}, "furnace", 5.0)
    _reg_recipe("refine_crystal", "refined_crystal", {"crystal_ore": 1}, "crystal_table", 4.0)
    _reg_recipe("alloy_crystal", "crystal_alloy", {"refined_crystal": 1, "silver_alloy": 1, "amethyst": 1},
                "crystal_table", 7.0)
    _reg_recipe("alloy_star", "star_alloy", {"starstone": 1, "gold_alloy": 1, "crystal_alloy": 1},
                "crystal_table", 9.0)
    _reg_recipe("cut_brick", "stone_brick", {"stone": 2}, "stonecutter", 2.0)
    _reg_recipe("polish_obsidian", "polished_obsidian", {"obsidian": 2}, "stonecutter", 3.0)
    _reg_recipe("weave_cloth", "cloth", {"fiber": 4}, "loom", 2.5)
    _reg_recipe("loom_rope", "rope", {"fiber": 2}, "loom", 1.0, n=2)
    _reg_recipe("tan_leather", "leather", {"hide": 1, "ash": 1}, "leather_bench", 3.0)
    _reg_recipe("tan_leather_salt", "leather", {"hide": 2, "sand": 1}, "leather_bench", 4.0)
    for g in ("emerald", "ruby", "sapphire", "diamond", "amethyst"):     # değerli taşlar: takı ve iksirde
        pass

    # --- mühimmat
    _reg_item("arrow", {"name": "Ok", "cat": "ammo", "stack": 60, "desc": "Yay için.", "sub": "ammo"})
    _reg_item("bolt", {"name": "Cıvata", "cat": "ammo", "stack": 40, "desc": "Arbalet için.", "sub": "ammo"})
    _reg_recipe("arrows", "arrow", {"wood": 1, "stone": 1, "fiber": 1}, "weapon_bench", 2.0, n=8)
    _reg_recipe("arrows_flint", "arrow", {"wood": 1, "polished_obsidian": 1}, "weapon_bench", 2.0, n=12)
    _reg_recipe("bolts", "bolt", {"iron_ingot": 1, "wood": 1}, "weapon_bench", 2.5, n=6)

    # --- silahlar
    for mat in MELEE_MATERIALS:
        m = MATERIALS[mat]
        for wt in ("sword", "war_axe", "dagger", "spear", "hammer"):
            w = WEAPON_TYPES[wt]
            iid = "%s_%s" % (mat, wt)
            _reg_item(iid, {"name": "%s %s" % (m["name"], w["name"]), "cat": "weapon", "sub": wt, "hold": True,
                            "damage": round(m["dmg"] * w["mult"], 1), "cd": w["cd"], "reach": w["reach"],
                            "crit": w["crit"], "dtype": w["dtype"], "durability": m["dur"], "material": mat,
                            "upgrade": 2 + m["tier"] // 2, "repair": {m["ingot"]: 1}, "rarity": m["rarity"],
                            "value": 10 * (m["tier"] + 1) * w.get("ingots", 1), "desc": w["desc"],
                            "tool": "axe" if wt == "war_axe" else None, "power": 4 if wt == "war_axe" else 1})
            needs = {m["ingot"]: w["ingots"], "wood": 1}
            if mat in ("crystal", "star"):
                needs["leather"] = 1
            _reg_recipe("w_" + iid, iid, needs, "weapon_bench", 5.0 + 2 * m["tier"],
                        hidden=(mat == "star"))
    _reg_item("obsidian_dagger", {"name": "Obsidyen Hançer", "cat": "weapon", "sub": "dagger", "hold": True,
                                  "damage": 8.5, "cd": 0.24, "reach": 4, "crit": 0.3, "dtype": "pierce",
                                  "durability": 90, "material": "obsidian", "upgrade": 2,
                                  "repair": {"polished_obsidian": 1}, "rarity": 1, "value": 30,
                                  "desc": "Kırılgan ama son derece keskin."})
    _reg_recipe("w_obsidian_dagger", "obsidian_dagger", {"polished_obsidian": 2, "leather": 1}, "weapon_bench", 4.0)
    ranged = {
        "wood_bow": ("Ahşap Yay", "bow", 6, 110, {"wood": 4, "rope": 2}, "weapon_bench", 0, "wood"),
        "composite_bow": ("Kompozit Yay", "bow", 10, 220, {"steel_ingot": 1, "leather": 1, "spider_silk": 1},
                          "weapon_bench", 2, "steel"),
        "steel_crossbow": ("Çelik Arbalet", "crossbow", 10, 240, {"steel_ingot": 2, "gear": 1, "spring": 1, "wood": 2},
                           "weapon_bench", 0, "steel"),
        "crystal_staff": ("Kristal Asa", "staff", 14, 260, {"crystal_alloy": 2, "refined_crystal": 1, "wood": 2},
                          "crystal_table", 2, "crystal"),
        "star_staff": ("Yıldız Asası", "staff", 19, 400, {"star_alloy": 2, "refined_crystal": 2}, "crystal_table", 3,
                       "star"),
    }
    for iid, (nm, wt, dmg, dur, needs, st, rar, mat) in ranged.items():
        w = WEAPON_TYPES[wt]
        _reg_item(iid, {"name": nm, "cat": "weapon", "sub": wt, "hold": True, "damage": round(dmg * w["mult"], 1),
                        "cd": w["cd"], "range": w["range"], "crit": w["crit"], "dtype": w["dtype"],
                        "ammo": w.get("ammo"), "stamina_cost": w.get("stamina", 0), "durability": dur,
                        "material": mat, "upgrade": 3, "rarity": rar,
                        "repair": {MATERIALS[mat]["ingot"] if mat in MATERIALS else "wood": 1},
                        "value": 20 + dmg * 3, "desc": w["desc"], "ranged": True})
        _reg_recipe("w_" + iid, iid, needs, st, 6.0, hidden=(iid in ("composite_bow", "star_staff")))
    # boss tarifleri (ganimetle öğrenilir)
    _reg_item("golem_hammer", {"name": "Golem Çekici", "cat": "weapon", "sub": "hammer", "hold": True, "damage": 34,
                               "cd": 0.95, "reach": 14, "crit": 0.06, "dtype": "blunt", "durability": 500,
                               "material": "star", "upgrade": 4, "repair": {"steel_ingot": 2}, "rarity": 4,
                               "value": 400, "fx": "quake", "desc": "Vuruşları çevredeki düşmanları da sarsar."})
    _reg_recipe("w_golem_hammer", "golem_hammer", {"golem_core": 1, "steel_ingot": 4, "stone_brick": 4},
                "weapon_bench", 10.0, hidden=True)
    _reg_item("venom_dagger", {"name": "Zehirli Hançer", "cat": "weapon", "sub": "dagger", "hold": True, "damage": 12,
                               "cd": 0.22, "reach": 4, "crit": 0.25, "dtype": "pierce", "durability": 260,
                               "material": "silver", "upgrade": 4, "repair": {"silver_alloy": 1}, "rarity": 3,
                               "value": 250, "fx": "venom", "desc": "Vurduğu canlıyı zehirler (süreli hasar)."})
    _reg_recipe("w_venom_dagger", "venom_dagger", {"venom_gland": 1, "silver_alloy": 2, "leather": 1},
                "weapon_bench", 8.0, hidden=True)
    _reg_item("wyrm_scale_chest", {"name": "Kor Pulu Göğüslük", "cat": "armor", "sub": "chest", "slot": "chest",
                                   "defense": 16, "durability": 500, "material": "star", "upgrade": 4,
                                   "props": {"res_heat": 0.5, "res_fall": 0.1}, "repair": {"steel_ingot": 2},
                                   "rarity": 4, "value": 400, "desc": "Ateş ve sıcağa karşı büyük koruma."})
    _reg_recipe("a_wyrm_scale_chest", "wyrm_scale_chest", {"wyrm_scale": 2, "steel_ingot": 3, "leather": 2},
                "armor_bench", 10.0, hidden=True)

    # --- zırhlar
    for mat in ARMOR_MATERIALS:
        m = MATERIALS[mat]
        for pk, pc in ARMOR_PIECES.items():
            iid = "%s_%s" % (mat, pk)
            props = dict(ARMOR_PROPS.get(mat, {}))
            _reg_item(iid, {"name": "%s %s" % (m["name"], pc["name"]), "cat": "armor", "sub": pk, "slot": pc["slot"],
                            "defense": round(pc["def"] * m["def"], 1), "durability": m["dur"], "material": mat,
                            "upgrade": 2 + m["tier"] // 2, "props": props, "repair": {m["ingot"]: 1},
                            "rarity": m["rarity"], "value": 8 * (m["tier"] + 1) * pc["share"],
                            "desc": "Kuşanılabilir zırh parçası."})
            st = "leather_bench" if mat == "leather" else "armor_bench"
            needs = {m["ingot"]: pc["share"] + (1 if mat == "leather" else 0)}
            if mat != "leather":
                needs["cloth"] = 1
            _reg_recipe("a_" + iid, iid, needs, st, 4.0 + 2 * m["tier"], hidden=(mat == "star"))
    for iid, s in SHIELDS.items():
        _reg_item(iid, {"name": s["name"], "cat": "armor", "sub": "shield", "slot": "offhand", "block": s["block"],
                        "defense": round(s["block"] * 4, 1), "durability": s["dur"], "material": s.get("mat", "wood"),
                        "upgrade": 3, "repair": {MATERIALS[s["mat"]]["ingot"] if "mat" in s else "wood": 1},
                        "rarity": 0, "value": 15, "desc": "Takılıyken saldırıları kendiliğinden engeller (%%%d)." %
                        int(s["block"] * 100)})
        _reg_recipe("a_" + iid, iid, s["needs"], s["st"], 5.0)

    # --- takılar
    for iid, a in ACCESSORIES.items():
        _reg_item(iid, {"name": a["name"], "cat": "accessory", "sub": a["kind"], "slot": a["kind"], "stack": 1,
                        "props": a["props"], "rarity": 2 if any(g in a["needs"] for g in
                                                                ("ruby", "sapphire", "emerald", "diamond")) else 1,
                        "value": 60, "desc": a["desc"]})
        _reg_recipe("j_" + iid, iid, a["needs"], a.get("st", "jewelry"), 6.0, hidden=(iid == "star_charm"))

    # --- iksirler
    for iid, pt in POTIONS.items():
        data = {"name": pt["name"], "cat": "potion", "stack": 5, "desc": pt["desc"], "potion": True,
                "returns": "wooden_bowl", "sub": "potion", "value": 25}
        _reg_item(iid, data)
        _reg_recipe("p_" + iid, iid, pt["needs"], "alchemy", 4.0)

    # --- mekanik
    for iid, mc in MECHANICAL.items():
        out = mc.get("out", iid)
        if out == iid:
            data = {"name": mc["name"], "cat": mc["cat"], "stack": 20, "desc": mc["desc"], "sub": "mechanical"}
            if mc.get("place"):
                data["place"] = mc["place"]
                data["stack"] = 10
            _reg_item(iid, data)
        _reg_recipe("m_" + iid, out, mc["needs"], "mechanic", 3.0, n=mc["n"])

    # --- metal aletler (Örs)
    for mat, power, dur in (("bronze", 5, 200), ("steel", 7, 320)):
        m = MATERIALS[mat]
        for t, nm in (("pickaxe", "Kazma"), ("axe", "Balta")):
            iid = "%s_%s" % (mat, t)
            _reg_item(iid, {"name": "%s %s" % (m["name"], nm), "cat": "tool", "tool": t, "hold": True,
                            "power": power, "damage": 3 + m["tier"], "durability": dur, "material": mat, "upgrade": 2,
                            "mine_tier": 1 + m["tier"],
                            "repair": {m["ingot"]: 1}, "value": 15 * m["tier"],
                            "desc": "Daha hızlı %s." % ("kazı" if t == "pickaxe" else "kesim")})
            _reg_recipe("t_" + iid, iid, {m["ingot"]: 3, "wood": 2}, "anvil", 5.0)
    # temel aletlere geriye dönük alanlar
    ITEMS["pickaxe"].setdefault("mine_tier", 1)
    for iid in ("axe", "pickaxe"):
        ITEMS[iid].setdefault("repair", {"wood": 1, "stone": 1})
        ITEMS[iid].setdefault("upgrade", 1)
    ITEMS["torch"].setdefault("repair", None)


register()


# ================================================================== örnek (instance) hesapları
def meta_of(slot):
    return slot[3] if slot and len(slot) > 3 and isinstance(slot[3], dict) else {}


def new_meta(item_id, rarity=None, rng=None):
    """Üretilen/düşen ekipman için örnek verisi. Nadirlik kalıtsal: temel + şans."""
    info = ITEMS[item_id]
    r = info.get("rarity", 0) if rarity is None else rarity
    if rarity is None and rng is not None:
        x = rng.random()
        if x < 0.04:
            r += 2
        elif x < 0.18:
            r += 1
    r = max(0, min(4, r))
    meta = {"r": r, "lvl": 0, "tr": {}}
    if rng is not None and RARITY[r]["traits"]:
        cat = "weapon" if info["cat"] == "weapon" else ("armor" if info["cat"] == "armor" else "tool")
        pool = [t for t, d in TRAITS.items() if cat in d["for"]]
        for _ in range(RARITY[r]["traits"]):
            t = pool[rng.randrange(len(pool))]
            meta["tr"][t] = meta["tr"].get(t, 0) + TRAITS[t]["step"]
    if info.get("durability"):
        meta["md"] = max_dur(item_id, meta)
    return meta


def max_dur(item_id, meta):
    base = ITEMS[item_id].get("durability") or 0
    r = meta.get("r", 0)
    return int(round(base * RARITY[r]["dur"] * (1 + meta.get("tr", {}).get("dur", 0))))


def weapon_stats(item_id, meta):
    info = ITEMS[item_id]
    r = meta.get("r", 0)
    tr = meta.get("tr", {})
    dmg = info.get("damage", 1) * RARITY[r]["stat"] * (1 + tr.get("dmg", 0))
    cd = info.get("cd", 0.38) * (1 - tr.get("spd", 0))
    crit = info.get("crit", 0.05) + tr.get("crit", 0)
    return {"damage": dmg, "cd": max(0.15, cd), "crit": min(0.6, crit), "reach": info.get("reach", 0),
            "range": info.get("range", 0), "dtype": info.get("dtype", "slash")}


def armor_value(item_id, meta):
    info = ITEMS[item_id]
    r = meta.get("r", 0)
    return info.get("defense", 0) * RARITY[r]["stat"] * (1 + meta.get("tr", {}).get("def", 0))


def upgrade_options(item_id, meta, n=3):
    """Bu seviyede sunulan nitelik seçenekleri (deterministik: aynı eşya + seviye → aynı 3 seçenek)."""
    info = ITEMS[item_id]
    cat = "weapon" if info["cat"] == "weapon" else ("armor" if info["cat"] in ("armor",) else "tool")
    pool = sorted(t for t, d in TRAITS.items() if cat in d["for"])
    if len(pool) <= n:
        return pool
    seed = sum(ord(c) for c in item_id) * 31 + meta.get("lvl", 0) * 7 + meta.get("r", 0)
    out = []
    i = seed
    while len(out) < n:
        t = pool[i % len(pool)]
        if t not in out:
            out.append(t)
        i = i * 1103515245 + 12345
        i &= 0x7FFFFFFF
    return out


def upgrade_cost(item_id, meta):
    info = ITEMS[item_id]
    lvl = meta.get("lvl", 0)
    mat = info.get("repair") or {"wood": 1}
    key = next(iter(mat))
    return {key: 2 + lvl * 2, "coal": 1 + lvl}


def max_level(item_id, meta):
    return ITEMS[item_id].get("upgrade", 0) + (1 if meta.get("r", 0) >= 3 else 0)


def repair_cost(item_id, meta, dur):
    """Eksik dayanıklılığa göre: her %25 eksik için 1 malzeme (en az 1). Tam eşya tamir edilmez."""
    info = ITEMS[item_id]
    md = meta.get("md") or info.get("durability") or 0
    if not md or dur >= md or not info.get("repair"):
        return None
    missing = (md - dur) / md
    k = max(1, int(math.ceil(missing * 4)))
    return {i: n * k for i, n in info["repair"].items()}


def repair_station(item_id):
    info = ITEMS[item_id]
    mat = info.get("material")
    if mat in MATERIALS:
        return MATERIALS[mat]["station_fix"]
    if mat == "obsidian":
        return "anvil"
    return "workbench"
