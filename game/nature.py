"""Biyomlara özgü doğal nesneler (v0.1.1+): veri tablosu.

type:
  tree   — balta ile hızlı (elle de olur) kesilir, kütüğe döner, zamanla yeniden büyür
  pick   — elle toplanır, kaybolur, zamanla aynı yerde yeniden çıkar
  log    — devrik kütük: kesilir, odun verir, uzun sürede yeniden oluşur
  rock   — kazma gerekir, kırılınca kaybolur (yenilenmez)
  bush   — meyveli çalı: meyve → lif → yeniden meyve
  cactus — elle toplanırsa diken batar; balta ile güvenli
  decor  — yalnızca bilgi verir (ör. mağara girişi; mağaralar v0.2.0'da)
drops: kesin düşenler · bonus: {eşya: (olasılık, adet)}"""

NATURE = {
    # ---------------------------------------------------------------- v0.1.1
    "oak": {"name": "Meşe", "type": "tree", "hp": 9, "block": True, "regrow": 900.0,
            "drops": {"wood": 6, "fiber": 1}, "bonus": {"acorn": (0.7, 2)}},
    "beech": {"name": "Kayın", "type": "tree", "hp": 7, "block": True, "regrow": 700.0,
              "drops": {"wood": 5, "fiber": 1}},
    "maple_red": {"name": "Kızıl Akçaağaç", "type": "tree", "hp": 6, "block": True, "regrow": 650.0,
                  "drops": {"wood": 4, "fiber": 1}},
    "maple_orange": {"name": "Turuncu Akçaağaç", "type": "tree", "hp": 6, "block": True, "regrow": 650.0,
                     "drops": {"wood": 4, "fiber": 1}},
    "birch_yellow": {"name": "Sarı Huş", "type": "tree", "hp": 5, "block": True, "regrow": 600.0,
                     "drops": {"wood": 3, "fiber": 2}},
    "fern": {"name": "Eğrelti Otu", "type": "pick", "hp": 1, "regrow": 300.0, "drops": {"fiber": 2}},
    "moss_patch": {"name": "Yosun", "type": "pick", "hp": 1, "regrow": 420.0, "drops": {"moss": 2}},
    "flower_red": {"name": "Gelincik", "type": "pick", "hp": 1, "regrow": 360.0, "drops": {"flower": 1}},
    "flower_yellow": {"name": "Karahindiba", "type": "pick", "hp": 1, "regrow": 360.0, "drops": {"flower": 1}},
    "flower_blue": {"name": "Mavi Kır Çiçeği", "type": "pick", "hp": 1, "regrow": 420.0, "drops": {"flower": 1},
                    "bonus": {"fiber": (0.3, 1)}},
    "leaf_pile": {"name": "Yaprak Yığını", "type": "pick", "hp": 1, "regrow": 300.0,
                  "drops": {"fiber": 1}, "bonus": {"acorn": (0.45, 1), "mushroom": (0.1, 1)}},
    "fallen_log": {"name": "Devrik Kütük", "type": "log", "hp": 6, "block": True, "regrow": 1500.0,
                   "drops": {"wood": 3}, "bonus": {"mushroom": (0.35, 1)}},
    # ---------------------------------------------------------------- v0.1.2+
    "cactus": {"name": "Kaktüs", "type": "cactus", "hp": 3, "block": True, "regrow": 700.0,
               "drops": {"cactus_flesh": 2, "fiber": 1}},
    "dead_bush": {"name": "Kuru Çalı", "type": "pick", "hp": 1, "regrow": 400.0, "drops": {"fiber": 1, "wood": 1}},
    "dead_tree": {"name": "Kuru Ağaç", "type": "tree", "hp": 4, "block": True, "regrow": 1200.0, "drops": {"wood": 3}},
    "palm": {"name": "Palmiye", "type": "tree", "hp": 6, "block": True, "regrow": 800.0,
             "drops": {"wood": 3, "fiber": 2}, "bonus": {"coconut": (0.6, 1)}},
    "desert_rock": {"name": "Kumtaşı", "type": "rock", "hp": 8, "block": True, "drops": {"stone": 3, "sand": 2}},
    "pine_snow": {"name": "Karlı Ladin", "type": "tree", "hp": 7, "block": True, "regrow": 800.0,
                  "drops": {"wood": 5, "fiber": 1}},
    "fir_snow": {"name": "Karlı Köknar", "type": "tree", "hp": 8, "block": True, "regrow": 850.0,
                 "drops": {"wood": 5, "fiber": 1}},
    "winter_bush": {"name": "Kış Meyvesi Çalısı", "type": "bush", "hp": 1, "regrow": 300.0, "fruit": "winter_berry"},
    "snow_rock": {"name": "Karlı Kaya", "type": "rock", "hp": 9, "block": True, "drops": {"stone": 4}},
    "cave_entrance": {"name": "Mağara Girişi", "type": "decor", "hp": 99, "block": True,
                      "info": "Karanlık bir mağara girişi. Yeraltı henüz keşfedilemiyor."},
    # ---------------------------------------------------------------- v0.1.3+
    "reeds": {"name": "Saz", "type": "pick", "hp": 1, "regrow": 260.0, "drops": {"fiber": 3}},
    "lily": {"name": "Nilüfer", "type": "pick", "hp": 1, "regrow": 400.0, "drops": {"flower": 1}},
    "swamp_tree": {"name": "Bataklık Ağacı", "type": "tree", "hp": 6, "block": True, "regrow": 700.0,
                   "drops": {"wood": 4, "fiber": 2}},
    "clay_deposit": {"name": "Kil Yatağı", "type": "pick", "hp": 1, "regrow": 600.0, "drops": {"clay": 2}},
    "mineral_rock": {"name": "Cevherli Kaya", "type": "rock", "hp": 12, "block": True,
                     "drops": {"stone": 3, "copper_ore": 1}},
    "jungle_tree": {"name": "Tropikal Ağaç", "type": "tree", "hp": 9, "block": True, "regrow": 800.0,
                    "drops": {"wood": 6, "fiber": 2}},
    "banana_tree": {"name": "Muz Ağacı", "type": "tree", "hp": 4, "block": True, "regrow": 700.0,
                    "drops": {"banana": 2, "fiber": 2}},
    "fruit_bush": {"name": "Tropikal Meyve Çalısı", "type": "bush", "hp": 1, "regrow": 260.0, "fruit": "tropical_fruit"},
    "poison_plant": {"name": "Zehirli Bitki", "type": "pick", "hp": 1, "regrow": 400.0,
                     "drops": {"poison_herb": 1}, "touch_poison": 0.5},
    "coconut": {"name": "Hindistan Cevizi", "type": "pick", "hp": 1, "regrow": 600.0, "drops": {"coconut": 1}},
    # ---------------------------------------------------------------- v0.1.4+
    "obsidian_rock": {"name": "Obsidyen", "type": "rock", "hp": 16, "block": True, "drops": {"obsidian": 2}},
    "crystal_rock": {"name": "Kristal Kümesi", "type": "rock", "hp": 14, "block": True,
                     "drops": {"crystal_shard": 2}, "light": 70.0},
    "ash_pile": {"name": "Kül Yığını", "type": "pick", "hp": 1, "regrow": 500.0, "drops": {"ash": 2}},
    "giant_mushroom": {"name": "Dev Mantar", "type": "tree", "hp": 6, "block": True, "regrow": 800.0,
                       "drops": {"mushroom": 3, "fiber": 2}},
    "glow_mushroom": {"name": "Parlayan Mantar", "type": "pick", "hp": 1, "regrow": 500.0,
                      "drops": {"glow_mushroom": 1}, "light": 55.0},
    "mushroom_purple": {"name": "Mor Mantar", "type": "pick", "hp": 1, "regrow": 450.0, "drops": {"purple_mushroom": 1}},
}

# ---------------------------------------------------------------- v0.2.0 yeraltı
NATURE.update({
    "cave_entrance": {"name": "Mağara Girişi", "type": "portal", "hp": 99, "block": True, "to": 1,
                      "info": "Karanlık bir mağara girişi."},
    "mine_entrance": {"name": "Maden Girişi", "type": "portal", "hp": 99, "block": True, "to": 1,      # v1.0.0.3.8
                      "info": "Dağa oyulmuş eski bir maden girişi; yeraltına iner."},
    "cave_hole": {"name": "Derin Çukur", "type": "portal", "hp": 99, "block": False, "to": "+1",
                  "info": "Aşağıya inen doğal bir çukur."},
    "cave_up": {"name": "Tırmanma İpi", "type": "portal", "hp": 99, "block": False, "to": "-1",
                "info": "Yukarı çıkan ip."},
    "stalagmite": {"name": "Sarkıt", "type": "rock", "hp": 6, "block": True, "drops": {"stone": 2}},
    "cave_roots": {"name": "Yeraltı Kökleri", "type": "pick", "hp": 1, "regrow": 900.0, "drops": {"fiber": 2}},
    "toxic_shroom": {"name": "Zehirli Mağara Mantarı", "type": "pick", "hp": 1, "regrow": 900.0,
                     "drops": {"toxic_mushroom": 1}, "touch_poison": 0.3},
    "supply_crate": {"name": "Eski Maden Sandığı", "type": "crate", "hp": 3, "block": True},
    "mine_support": {"name": "Eski Maden Desteği", "type": "log", "hp": 4, "block": True, "regrow": None,
                     "drops": {"wood": 2}},
    "ancient_pillar": {"name": "Antik Sütun", "type": "decor", "hp": 99, "block": True,
                       "info": "Üzerinde silinmiş yazılar olan eski bir sütun."},
    "ruin_statue": {"name": "Unutulmuş Heykel", "type": "decor", "hp": 99, "block": True,
                    "info": "Kim olduğu bilinmeyen bir figür. Taşı binlerce yıllık."},
    "artifact_pile": {"name": "Antik Kalıntı", "type": "pick", "hp": 1, "regrow": None,
                      "drops": {"ancient_coin": 2}, "bonus": {"relic": (0.35, 1)}},
    "crystal_cluster": {"name": "Büyük Kristal", "type": "rock", "hp": 18, "block": True,
                        "drops": {"crystal_ore": 1, "crystal_shard": 2}, "light": 90.0},
    "ice_pillar": {"name": "Buz Sütunu", "type": "rock", "hp": 8, "block": True, "drops": {"stone": 1}},
    "ice_crystal": {"name": "Buz Kristali", "type": "pick", "hp": 1, "regrow": None,
                    "drops": {"crystal_shard": 1}, "light": 40.0},
    "old_chest": {"name": "Terk Edilmiş Sandık", "type": "container", "hp": 99, "block": True},
})


# ---------------------------------------------------------------- v0.3.0 boss karşılaşma noktaları
NATURE.update({
    "golem_altar": {"name": "Golem Sunağı", "type": "shrine", "hp": 99, "block": True},
    "spider_nest": {"name": "Örümcek Yuvası", "type": "shrine", "hp": 99, "block": True},
    "fire_shrine": {"name": "Ateş Sunağı", "type": "shrine", "hp": 99, "block": True, "light": 80.0},
})


# ---------------------------------------------------------------- v1.0.0.3.6 biyom bitkileri, nadir bitkiler, yüzey cevheri
NATURE.update({
    "vine": {"name": "Sarmaşık", "type": "pick", "hp": 1, "regrow": 360.0, "drops": {"fiber": 2},
             "bonus": {"rope": (0.15, 1)}},
    "swamp_roots": {"name": "Kökler", "type": "pick", "hp": 1, "regrow": 480.0, "drops": {"fiber": 2},
                    "bonus": {"healing_herb": (0.12, 1)}},
    "lichen": {"name": "Liken", "type": "pick", "hp": 1, "regrow": 600.0, "drops": {"moss": 1},
               "bonus": {"healing_herb": (0.08, 1)}},
    "mountain_shrub": {"name": "Dağ Çalısı", "type": "pick", "hp": 1, "regrow": 420.0,
                       "drops": {"fiber": 1, "wood": 1}},
    "mountain_grass": {"name": "Dayanıklı Dağ Otu", "type": "pick", "hp": 1, "regrow": 300.0, "drops": {"fiber": 2}},
    "mountain_flower": {"name": "Dağ Çiçeği", "type": "pick", "hp": 1, "regrow": 480.0, "drops": {"flower": 1},
                        "bonus": {"healing_herb": (0.2, 1)}},
    "small_pine": {"name": "Küçük Çam", "type": "tree", "hp": 4, "block": True, "regrow": 700.0,
                   "drops": {"wood": 3, "fiber": 1}},
    "desert_flower": {"name": "Çöl Çiçeği", "type": "pick", "hp": 1, "regrow": 900.0, "drops": {"flower": 1},
                      "bonus": {"cactus_flesh": (0.4, 1)}},
    "heat_plant": {"name": "Isıya Dayanıklı Bitki", "type": "pick", "hp": 1, "regrow": 600.0,
                   "drops": {"fiber": 2}, "bonus": {"ash": (0.3, 1)}},
    "ash_plant": {"name": "Kül Bitkisi", "type": "pick", "hp": 1, "regrow": 500.0, "drops": {"ash": 1, "fiber": 1}},
    "volcanic_flower": {"name": "Volkan Çiçeği", "type": "pick", "hp": 1, "regrow": 900.0, "drops": {"flower": 1},
                        "bonus": {"heatstone": (0.25, 1)}, "light": 30.0},
    "autumn_flower": {"name": "Sonbahar Çiçeği", "type": "pick", "hp": 1, "regrow": 420.0, "drops": {"flower": 1}},
    "tropical_flower": {"name": "Tropikal Çiçek", "type": "pick", "hp": 1, "regrow": 400.0, "drops": {"flower": 1},
                        "bonus": {"tropical_fruit": (0.15, 1)}},
    "tropical_mushroom": {"name": "Tropikal Mantar", "type": "pick", "hp": 1, "regrow": 450.0,
                          "drops": {"mushroom": 1}, "bonus": {"healing_herb": (0.1, 1)}},
    "big_leaf": {"name": "Büyük Yapraklı Bitki", "type": "pick", "hp": 1, "regrow": 380.0, "drops": {"fiber": 3}},
    "swamp_shrub": {"name": "Nem Çalısı", "type": "pick", "hp": 1, "regrow": 360.0, "drops": {"fiber": 1, "reed": 1}},
    # nadir bitkiler (biomes.RARE_PLANTS kuralıyla çıkar; toplayınca keşif günlüğüne yazılır)
    "giant_oak": {"name": "Dev Meşe", "type": "tree", "hp": 22, "block": True, "regrow": 3600.0, "rare": True,
                  "drops": {"wood": 14, "acorn": 4}, "bonus": {"heartwood": (1.0, 1)}},
    "sky_bloom": {"name": "Gök Mavisi Kır Çiçeği", "type": "pick", "hp": 1, "regrow": 2400.0, "rare": True,
                  "drops": {"sky_petal": 1, "flower": 1}, "light": 24.0},
    "golden_leaf_pile": {"name": "Altın Yaprak Yığını", "type": "pick", "hp": 1, "regrow": 2400.0, "rare": True,
                         "drops": {"golden_leaf": 1, "fiber": 1}, "bonus": {"acorn": (0.6, 2)}},
    "lotus": {"name": "Nilüfer Çiçeği", "type": "pick", "hp": 1, "regrow": 2400.0, "rare": True,
              "drops": {"lotus_flower": 1}},
    "edelweiss": {"name": "Dağ Yıldızı", "type": "pick", "hp": 1, "regrow": 2400.0, "rare": True,
                  "drops": {"edelweiss_flower": 1}},
    "jungle_orchid": {"name": "Nadir Orkide", "type": "pick", "hp": 1, "regrow": 2400.0, "rare": True,
                      "drops": {"orchid": 1}},
    "ember_bloom": {"name": "Kor Çiçeği", "type": "pick", "hp": 1, "regrow": 2400.0, "rare": True,
                    "drops": {"ember_petal": 1}, "light": 45.0},
    # yüzey kaynakları
    "ice_block": {"name": "Buz Kütlesi", "type": "rock", "hp": 7, "block": True, "drops": {"ice": 3}},
    "coal_rock": {"name": "Kömürlü Kaya", "type": "rock", "hp": 11, "block": True, "drops": {"stone": 2, "coal": 2}},
    "silver_rock": {"name": "Gümüşlü Kaya", "type": "rock", "hp": 14, "block": True,
                    "drops": {"stone": 2, "silver_ore": 1}},
    "desert_mineral": {"name": "Çöl Minerali", "type": "rock", "hp": 10, "block": True,
                       "drops": {"sand": 2, "stone": 1}, "bonus": {"gold_ore": (0.45, 1), "crystal_shard": (0.25, 1)}},
    "heatstone_rock": {"name": "Ateştaşı Kayası", "type": "rock", "hp": 15, "block": True,
                       "drops": {"heatstone": 2, "stone": 1}, "light": 26.0},
})
# reeds artık ayrı "Saz" eşyası da verir (bataklık: lif, saz, kil, odun, mantar)
NATURE["reeds"]["drops"] = {"reed": 2, "fiber": 1}
# buz sütunu buz verir (buz kaynağı)
NATURE["ice_pillar"]["drops"] = {"ice": 2, "stone": 1}
RARE_KINDS = {k for k, v in NATURE.items() if v.get("rare")}


def _ores():
    from .ores import ORES, ORE_KIND
    for oid, o in ORES.items():
        NATURE[ORE_KIND[oid]] = {"name": o["name"] + " Damarı", "type": "ore", "hp": o["hp"], "block": True,
                                 "ore": oid, "regrow": o["regrow"]}


TREE_KINDS = {"tree"} | {k for k, v in NATURE.items() if v["type"] == "tree"}


_ores()
TREE_KINDS = {"tree"} | {k for k, v in NATURE.items() if v["type"] == "tree"}
