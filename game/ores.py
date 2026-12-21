"""v0.2.0: 14 temel maden kaynağı (veri)."""

# ------------------------------------------------------------------ 14 maden kaynağı
# depths: katman -> ağırlık · surface: yukarıdaki yüzey biyomuna göre ağırlık çarpanı
# hp: dayanıklılık (kazma vuruşu) · drop: (en az, en çok) · regrow: sn (None = yenilenmez)
ORES = {
    "copper_ore": {"name": "Bakır", "rarity": "Yaygın", "hp": 10, "drop": (1, 3), "regrow": 3600.0,
                   "depths": {1: 5, 2: 3}, "surface": {"rocky_mountains": 2.0, "desert": 1.3}},
    "tin_ore": {"name": "Kalay", "rarity": "Yaygın", "hp": 10, "drop": (1, 3), "regrow": 3600.0,
                "depths": {1: 4, 2: 3}, "surface": {"meadow": 1.4, "swamp": 1.3}},
    "coal": {"name": "Kömür", "rarity": "Yaygın", "hp": 8, "drop": (2, 4), "regrow": 3600.0,
             "depths": {1: 5, 2: 4, 3: 2}, "surface": {"dense_forest": 1.6, "swamp": 1.5, "volcanic": 1.5}},
    "iron_ore": {"name": "Demir", "rarity": "Yaygın", "hp": 14, "drop": (1, 2), "regrow": 7200.0,
                 "depths": {1: 2, 2: 4, 3: 3}, "surface": {"rocky_mountains": 1.8, "snowy_mountains": 1.4}},
    "silver_ore": {"name": "Gümüş", "rarity": "Nadir", "hp": 16, "drop": (1, 2), "regrow": None,
                   "depths": {2: 1.5, 3: 2.5, 4: 2}, "surface": {"snowy_mountains": 1.8, "snowy_forest": 1.4},
                   "special": {"frozen_caverns": 2}},
    "gold_ore": {"name": "Altın", "rarity": "Nadir", "hp": 16, "drop": (1, 2), "regrow": None,
                 "depths": {2: 0.8, 3: 2, 4: 2.5}, "surface": {"desert": 2.0, "tropical_forest": 1.4}},
    "diamond": {"name": "Elmas", "rarity": "Destansı", "hp": 26, "drop": (1, 1), "regrow": None,
                "depths": {4: 0.5, 5: 1.5}, "surface": {"volcanic": 2.0}},
    "emerald": {"name": "Zümrüt", "rarity": "Destansı", "hp": 24, "drop": (1, 1), "regrow": None,
                "depths": {3: 0.6, 4: 1, 5: 1.5}, "surface": {"tropical_forest": 2.0, "dense_forest": 1.4}},
    "ruby": {"name": "Yakut", "rarity": "Destansı", "hp": 24, "drop": (1, 1), "regrow": None,
             "depths": {3: 0.6, 4: 1, 5: 1.5}, "surface": {"volcanic": 2.2, "desert": 1.4}},
    "sapphire": {"name": "Safir", "rarity": "Destansı", "hp": 24, "drop": (1, 1), "regrow": None,
                 "depths": {3: 0.6, 4: 1, 5: 1.5}, "surface": {"snowy_mountains": 2.0},
                 "special": {"frozen_caverns": 2}},
    "amethyst": {"name": "Ametist", "rarity": "Nadir", "hp": 18, "drop": (1, 2), "regrow": None,
                 "depths": {3: 1.5, 4: 2}, "surface": {"mushroom_forest": 2.0},
                 "special": {"crystal_caverns": 2}},
    "obsidian": {"name": "Obsidyen", "rarity": "Nadir", "hp": 20, "drop": (1, 2), "regrow": None,
                 "depths": {3: 1, 4: 1.5}, "surface": {"volcanic": 3.0}},
    "crystal_ore": {"name": "Kristal Cevheri", "rarity": "Efsanevi", "hp": 22, "drop": (1, 1), "regrow": None,
                    "depths": {}, "special": {"crystal_caverns": 3, "frozen_caverns": 0.5}},
    "starstone": {"name": "Yıldız Taşı", "rarity": "Efsanevi", "hp": 32, "drop": (1, 1), "regrow": None,
                  "depths": {5: 0.3}, "special": {"crystal_caverns": 0.15}},
}
# v1.0.0.3.4: her cevher her kazmayla kırılmaz. 1 = taş kazma, 2 = bronz, 3 = çelik
ORE_TIER = {"copper_ore": 1, "tin_ore": 1, "coal": 1, "iron_ore": 2, "silver_ore": 2, "gold_ore": 2,
            "amethyst": 2, "obsidian": 3, "diamond": 3, "emerald": 3, "ruby": 3, "sapphire": 3,
            "crystal_ore": 3, "starstone": 3}
TIER_NAMES = {1: "Taş Kazma", 2: "Bronz Kazma", 3: "Çelik Kazma"}
for _oid, _t in ORE_TIER.items():
    ORES[_oid]["tier"] = _t
ORE_KIND = {oid: "ore_" + oid for oid in ORES}        # dünya nesnesi adı
KIND_ORE = {v: k for k, v in ORE_KIND.items()}
VEIN_SIZES = ((0.55, 1.6, "Küçük"), (0.88, 2.6, "Orta"), (1.0, 3.8, "Büyük"))   # (olasılık sınırı, yarıçap, ad)

