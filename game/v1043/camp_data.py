"""1.0.0.4.3 terk edilmiş kamplar: 52 biyomun her birine özel (kullanıcı 2026-12-27 23:13). Saf veri.
biyom: (ad, barınak, 4 kamp eşyası, o kampa özel ganimet)"""

CAMPS = {
    # ---- yüzey (24)
    "green_forest": ("Oduncu Kampı", "lean", ("stew", "log", "tools", "pack"), {"wood": 8, "rope": 1}),
    "meadow": ("Çoban Kampı", "yurt", ("stew", "roll", "barrel", "flag"), {"wool": 2, "bread": 2}),
    "dense_forest": ("İzci Kampı", "root", ("stew", "rack", "log", "lamp"), {"arrow": 10, "leather": 2}),
    "autumn_forest": ("Yaprak Toplayıcı Kampı", "canvas", ("stew", "barrel", "log", "roll"), {"mushroom": 4, "berry": 5}),
    "desert": ("Kervan Konağı", "awning", ("barrel", "roll", "table", "flag"), {"boiled_water": 2, "coin": 15}),
    "snowy_forest": ("Kürk Avcısı Kampı", "teepee", ("stew", "rack", "log", "roll"), {"leather": 3, "hide": 2}),
    "snowy_mountains": ("Zirve Kampı", "igloo", ("flag", "pack", "scope", "roll"), {"rope": 3, "cooked_meat": 2}),
    "swamp": ("Kurbağacı Kampı", "stilt", ("lamp", "fish", "barrel", "stew"), {"raw_fish": 2, "healing_herb": 2}),
    "rocky_mountains": ("Dağcı Kampı", "rock", ("tools", "pack", "stew", "flag"), {"rope": 2, "iron_ore": 3}),
    "tropical_forest": ("Kaptan Hamağı", "hammock", ("fish", "barrel", "log", "stew"), {"coconut": 2, "banana": 3}),
    "savanna": ("Göçebe Kampı", "hut", ("rack", "stew", "roll", "barrel"), {"cooked_meat": 3, "leather": 2}),
    "tundra": ("Ren Geyiği Kampı", "bone", ("rack", "stew", "roll", "log"), {"hide": 3, "bone": 4}),
    "volcanic": ("Yanardağ Gözcü Kampı", "rock", ("scope", "table", "barrel", "lamp"), {"obsidian": 3, "coal": 5}),
    "mushroom_forest": ("Mantar Toplayıcı Evi", "shroom", ("barrel", "stew", "log", "lamp"), {"mushroom": 6, "glow_mushroom": 2}),
    "ancient_forest": ("Bilge Kovuğu", "root", ("table", "lamp", "stew", "roll"), {"healing_herb": 3, "ancient_coin": 2}),
    "luminous_forest": ("Işık Avcısı Kampı", "cryst", ("lamp", "scope", "roll", "table"), {"crystal_shard": 3, "torch": 3}),
    "ashlands": ("Kül Yolcusu Kampı", "mine", ("barrel", "pack", "roll", "tools"), {"coal": 6, "boiled_water": 1}),
    "blossom_valley": ("Ressam Kampı", "bell", ("table", "log", "stew", "flag"), {"flower": 5, "honey": 1}),
    "red_canyon": ("Kanyon Akıncı Kampı", "teepee", ("tools", "flag", "stew", "barrel"), {"gunpowder": 2, "copper_ingot": 2}),
    "coral_shores": ("Kazazede Barınağı", "boat", ("fish", "log", "barrel", "stew"), {"raw_fish": 3, "rope": 2}),
    "deep_mire": ("Bataklık Cadısı Kulübesi", "hut", ("stew", "lamp", "fish", "barrel"), {"antidote": 1, "healing_herb": 3}),
    "forgotten_ruins": ("Arkeolog Kampı", "canvas", ("table", "tools", "lamp", "pack"), {"ancient_coin": 3, "relic": 1}),
    "waterfall_valley": ("Balıkçı Kampı", "stilt", ("fish", "log", "stew", "pack"), {"raw_fish": 4, "rope": 1}),
    "starfall_fields": ("Yıldız Gözlem Kampı", "bell", ("scope", "table", "lamp", "roll"), {"crystal_shard": 2, "coin": 20}),
    # ---- 1. kat
    "root_cave": ("Kök Kazıcı Kampı", "root", ("tools", "lamp", "barrel", "roll"), {"wood": 6, "fiber": 6}),
    "seep_pools": ("Suyolcu Kampı", "hammock", ("lamp", "barrel", "fish", "pack"), {"boiled_water": 3, "copper_ore": 3}),
    "bug_nests": ("Böcekbilimci Kampı", "dome", ("table", "lamp", "barrel", "pack"), {"antidote": 1, "torch": 3}),
    "clay_tunnels": ("Çömlekçi Kampı", "hut", ("barrel", "stew", "tools", "lamp"), {"clay": 8, "pottery_shard": 2}),
    "underground_garden": ("Gizli Bahçıvan Kampı", "canvas", ("barrel", "log", "lamp", "stew"), {"seed_pouch": 2, "healing_herb": 2}),
    # ---- 2. kat
    "coal_seams": ("Kömürcü Vardiyası", "mine", ("tools", "barrel", "lamp", "log"), {"coal": 10, "torch": 3}),
    "stalactite_forest": ("Mağaracı Kampı", "bell", ("lamp", "pack", "stew", "tools"), {"rope": 4, "torch": 4}),
    "echo_canyon": ("Yankı Dinleyicisi Kampı", "yurt", ("scope", "lamp", "roll", "table"), {"coin": 20, "rope": 2}),
    "salt_cave": ("Tuzcu Kampı", "igloo", ("barrel", "tools", "lamp", "pack"), {"salt": 6, "cooked_meat": 2}),
    "rust_gallery": ("Hurdacı Kampı", "wagon", ("tools", "barrel", "lamp", "pack"), {"iron_ingot": 2, "gear": 2}),
    # ---- 3. kat
    "fossil_gallery": ("Fosil Kazı Kampı", "bone", ("table", "tools", "lamp", "barrel"), {"bone": 6, "relic": 1}),
    "underground_river": ("Yeraltı Kayıkçısı Kampı", "boat", ("lamp", "fish", "roll", "barrel"), {"raw_fish": 3, "rope": 3}),
    "spider_webs": ("İpek Toplayıcı Kampı", "hammock", ("lamp", "rack", "barrel", "table"), {"spider_silk": 4, "antidote": 1}),
    "mist_corridor": ("Fenerci Kampı", "canvas", ("lamp", "log", "pack", "stew"), {"torch": 6, "silver_ore": 2}),
    "silent_lake": ("Sessiz Balıkçı Kampı", "stilt", ("fish", "lamp", "log", "barrel"), {"raw_fish": 4, "silver_ore": 2}),
    # ---- 4. kat
    "magma_chambers": ("Lav Ölçüm Kampı", "dome", ("scope", "barrel", "table", "tools"), {"obsidian": 4, "gold_ore": 2}),
    "shadow_pits": ("Gölge Avcısı Kampı", "awning", ("lamp", "rack", "tools", "pack"), {"arrow": 15, "health_potion": 1}),
    "bone_yard": ("Kemik Avcısı Kampı", "bone", ("stew", "rack", "barrel", "lamp"), {"bone": 8, "gold_ore": 1}),
    "acid_lakes": ("Zehir Araştırma Kampı", "dome", ("table", "barrel", "lamp", "pack"), {"antidote": 2, "uranium": 1}),
    "petrified_forest": ("Taşçı Kampı", "rock", ("tools", "log", "lamp", "stew"), {"stone": 10, "gold_ore": 2}),
    # ---- 5. kat
    "star_well": ("Son Gözlemevi", "yurt", ("scope", "table", "lamp", "flag"), {"starstone": 1, "gold_ingot": 1}),
    "obsidian_keep": ("Kuşatma Kampı", "wagon", ("flag", "barrel", "tools", "stew"), {"obsidian": 5, "gunpowder": 3}),
    "molten_core": ("Isı Kalkanı Kampı", "dome", ("lamp", "tools", "barrel", "flag"), {"obsidian": 4, "gold_ingot": 2}),
    "diamond_cliffs": ("Elmasçı Kampı", "mine", ("tools", "table", "lamp", "roll"), {"diamond": 1, "rope": 3}),
    "ancient_vent": ("Kadim Ağız Kampı", "rock", ("barrel", "lamp", "scope", "roll"), {"gold_ingot": 2, "obsidian": 3}),
    # ---- özel mağaralar
    "crystal_caverns": ("Kristal Avcısı Kampı", "cryst", ("tools", "lamp", "barrel", "table"), {"crystal_shard": 5, "refined_crystal": 1}),
    "frozen_caverns": ("Buz Kâşifi Kampı", "igloo", ("lamp", "stew", "pack", "flag"), {"ice": 5, "hide": 2}),
    "mushroom_caverns": ("Spor Toplayıcı Kampı", "shroom", ("lamp", "barrel", "stew", "table"), {"glow_mushroom": 4, "mushroom": 5}),
}
NAMES = {
    "k_lean": "Dal Barınak", "k_canvas": "Bez Çadır", "k_teepee": "Sivri Çadır", "k_yurt": "Keçe Çadır", "k_igloo": "Kubbe Ev",
    "k_awning": "Gölgelik", "k_hut": "Saz Kulübe", "k_stilt": "Kazıklı Barınak", "k_hammock": "Hamak", "k_wagon": "Örtülü Araba",
    "k_boat": "Kayık Barınak", "k_shroom": "Mantar Ev", "k_bone": "Kemik Çadır", "k_rock": "Taş Siper", "k_cryst": "Kristal Barınak",
    "k_mine": "Direkli Siper", "k_dome": "Cam Kubbe", "k_root": "Kök Kovuğu", "k_bell": "Çan Çadır",
    "k_stew": "Kamp Kazanı", "k_roll": "Uyku Tulumu", "k_log": "Kütük Oturak", "k_rack": "Post Askısı", "k_fish": "Balık Askısı",
    "k_table": "Harita Masası", "k_tools": "Alet Sehpası", "k_barrel": "Erzak Fıçısı", "k_pack": "Unutulmuş Çanta",
    "k_lamp": "Kamp Feneri", "k_flag": "Kamp Flaması", "k_scope": "Dürbün Sehpası", "k_chest": "Kamp Sandığı",
}
SHELTERS = [k for k in NAMES][:19]
# iş: dinlen (günde bir) · yemek43 (günde bir) · ara (bir kez) · harita (bir kez) · kampsandık (bir kez)
DOES = dict([(k, "dinlen") for k in SHELTERS] + [("k_roll", "dinlen"), ("k_log", "dinlen"), ("k_stew", "kazan43"),
            ("k_chest", "kamp43"), ("k_barrel", "erzak43"), ("k_pack", "erzak43"), ("k_rack", "erzak43"), ("k_fish", "erzak43"),
            ("k_tools", "erzak43"), ("k_table", "harita"), ("k_scope", "harita")])
HINT = {"kazan43": "Karnını doyur", "kamp43": "Sandığı aç", "erzak43": "İçine bak"}
SOFT = ("k_roll",)
SMALL = {"k_barrel": (("boiled_water", 1, 2), ("bread", 1, 2), ("berry", 2, 5)), "k_pack": (("bandage", 1, 2), ("coin", 3, 12), ("rope", 1, 2)),
         "k_rack": (("leather", 1, 2), ("hide", 1, 2)), "k_fish": (("cooked_fish", 1, 2),),
         "k_tools": (("iron_ingot", 1, 1), ("copper_ingot", 1, 2), ("torch", 1, 3))}
LOOT = (("rope", 1, 3), ("torch", 2, 5), ("bandage", 1, 3), ("cooked_meat", 1, 3), ("coin", 8, 25), ("arrow", 4, 10))

# ====================================================================== haritalar
MAPS = {
    "treasure_map": ("Hazine Haritası", "Kullan: gömülü sandığın yeri haritana X olarak işlenir. Üstüne gelip kürekle kaz.", 30),
    "temple_map": ("Tapınak Haritası", "Kullan: en yakın bilmediğin tapınak haritana işlenir.", 45),
    "site_map43": ("Yapı Haritası", "Kullan: adında yazan yapının yeri haritana işlenir.", 14),
}
MAP_ODDS = (("treasure_map", 30), ("site_map43", 45), ("ore_map", 15), ("temple_map", 10))
TREASURE = (("coin", 40, 90), ("gold_ingot", 1, 3), ("ancient_coin", 3, 8), ("ruby", 1, 2), ("sapphire", 1, 2), ("emerald", 1, 2),
            ("diamond", 1, 1), ("relic", 1, 1), ("health_potion", 1, 2), ("starstone", 1, 1), ("refined_crystal", 1, 2), ("silver_ingot", 2, 4))
