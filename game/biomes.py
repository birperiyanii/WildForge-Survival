"""Biyom veri sistemi (v0.1.1+).

Dünya ayarları (sabit tasarım kararları): Infinite · Natural · Regional · Balanced.

Her biyom tek bir veri kaydıdır: kimlik, görsel tema, zemin türleri, arazi yapısı, bitki
örtüsü, ağaç türleri, kaynaklar, canlılar, su yapısı, sıcaklık/nem, hava, özel yapılar,
tehlike seviyesi, nadir nesneler ve oyuncu üzerindeki etkiler. Yeni bir biyom eklemek =
yeni bir kayıt + "since" değeri (hangi biyom revizyonunda açıldığı).

Biyom revizyonu (BIOME_REV): bir chunk ilk kez üretildiğinde o anki revizyon kayda yazılır.
Böylece yeni sürümle açılan biyomlar yalnızca HENÜZ KEŞFEDİLMEMİŞ bölgelerde görünür;
eski kayıtların keşfedilmiş alanları, üstündeki yapılar ve değişiklikler bozulmaz.
  rev 0 = v0.1.0 dünyası (yalnızca Yeşil Orman, eski arazi kuralları)
  rev 1 = v0.1.1 (Çayır, Sık Orman, Sonbahar Ormanı)
  rev 2 = v0.1.2 (Çöl, Karlı Orman, Karlı Dağlar)
  rev 3 = v0.1.3 (Bataklık, Kayalık Dağlar, Tropikal Orman)
  rev 4 = v0.1.4 (Volkanik Bölge, Mantar Ormanı)
  rev 9 = v0.5.1 (Savan, Tundra ve 10 yüzey özel biyomu)
"""

WORLD_SETTINGS = {"size": "infinite", "distribution": "natural",
                  "variety": "regional", "rare_frequency": "balanced"}

BIOME_REV = 15         # 1.0.0.4.3 (15): 8 yeni ağaç, granit, diorit, andezit (game/v1043/woods43.py)
# v1.0.0.3.7 (14): gerçek dünya ekosistemi (akasya, baobab, termit tepesi, saguaro, bambu, İnuksuk...). v1.0.0.3.6 (13): renkli sıvı göletleri. (12) v1.0.0.3.6: yeni bitkiler, nadir bitkiler, krater, vadi/dağ göletleri, zehirli göller, çöl bataklığı.
# v1.0.0.3.5 (11): yeni chunk'larda yapılar arası en az 16 karo. v1.0.0.3.4 (10): yeni chunk'larda daha çok mağara girişi. bu sürümde açık olan en yüksek revizyon (9: v0.5.1 Savan, Tundra, 10 özel biyom)
START_BIOME = "green_forest"
RARE_GATE = 0.66       # Balanced: özel biyomlar yalnızca nadirlik gürültüsü bu eşiğin üstündeyken aday olur
START_CALM_R = 260     # başlangıç çevresi (karo) ılıman iklime çekilir (ilk 90 karo tamamen)

# Zemin karo kimlikleri (world.py ile ortak). 0-6 eski karolar.
DEEP, WATER, SAND, GRASS, FOREST, ROCKY, MOUNTAIN = range(7)
MEADOW, LEAVES, MOSS, SNOW, ICE, DUNE, DRY, MUD, MARSH, JUNGLE, CLIFF, PEAK, ASH, LAVA, BASALT, MYCEL = range(7, 23)
# v0.2.0 yeraltı karoları
(CAVE_FLOOR, CAVE_WALL, DIRT_FLOOR, CRYSTAL_FLOOR, ANCIENT_FLOOR, ANCIENT_WALL, SECRET_WALL, GAS_FLOOR,
 CRACKED, RUBBLE, DEEP_FLOOR) = range(23, 34)
# v1.0.0.3.6: zehirli sıvı, soğumuş lav yolu (güvenli geçit), krater kenarı
POISON, BASALT_PATH, CRATER_RIM = range(34, 37)
# v1.0.0.3.6 (kullanıcı isteği): renkli sıvı göletleri (mor mana, sarı enerji, pembe tokluk, siyah gölge)
MANA_POOL, ENERGY_POOL, SATIETY_POOL, SHADOW_POOL = range(37, 41)
VITAL_POOL = 59                                     # 1.0.0.4 Kırmızı Sıvı (can yeniler)
CAVE_WALLS = {CAVE_WALL, ANCIENT_WALL, SECRET_WALL, RUBBLE}      # kazma ile kazılabilen engeller

TILE_INFO = {
    # id: (ad, engel mi, su mu, hareket çarpanı)
    DEEP: ("Derin Su", True, True, 1.0), WATER: ("Su", True, True, 1.0), SAND: ("Kum", False, False, 0.95),
    GRASS: ("Çimen", False, False, 1.0), FOREST: ("Orman Zemini", False, False, 1.0),
    ROCKY: ("Kayalık", False, False, 1.0), MOUNTAIN: ("Dağ", True, False, 1.0),
    MEADOW: ("Çiçekli Çayır", False, False, 1.0), LEAVES: ("Yaprak Örtüsü", False, False, 1.0),
    MOSS: ("Yosunlu Zemin", False, False, 0.97), SNOW: ("Kar", False, False, 0.82),
    ICE: ("Buz", False, False, 1.05), DUNE: ("Kum Tepesi", False, False, 0.88),
    DRY: ("Kuru Dere Yatağı", False, False, 1.0), MUD: ("Çamur", False, False, 0.7),
    MARSH: ("Bataklık Suyu", False, True, 0.6), JUNGLE: ("Tropikal Zemin", False, False, 0.95),
    CLIFF: ("Uçurum", True, False, 1.0), PEAK: ("Karlı Zirve", True, False, 1.0),
    ASH: ("Kül", False, False, 0.92), LAVA: ("Lav", True, False, 1.0),
    BASALT: ("Volkanik Taş", False, False, 1.0), MYCEL: ("Miselyum", False, False, 0.97),
    CAVE_FLOOR: ("Mağara Zemini", False, False, 1.0), CAVE_WALL: ("Kaya Duvar", True, False, 1.0),
    DIRT_FLOOR: ("Toprak Geçit", False, False, 1.0), CRYSTAL_FLOOR: ("Kristal Zemin", False, False, 1.0),
    ANCIENT_FLOOR: ("Antik Taş Döşeme", False, False, 1.0), ANCIENT_WALL: ("Antik Duvar", True, False, 1.0),
    SECRET_WALL: ("Çatlak Duvar", True, False, 1.0), GAS_FLOOR: ("Gazlı Zemin", False, False, 0.95),
    CRACKED: ("Çatlak Zemin", False, False, 1.0), RUBBLE: ("Moloz", True, False, 1.0),
    DEEP_FLOOR: ("Derin Mağara Zemini", False, False, 1.0),
    # v1.0.0.3.6
    POISON: ("Zehirli Su", True, False, 1.0), BASALT_PATH: ("Soğumuş Lav Yolu", False, False, 1.06),
    CRATER_RIM: ("Krater Kenarı", True, False, 1.0),
    VITAL_POOL: ("Kırmızı Sıvı", True, False, 1.0),
    MANA_POOL: ("Mor Sıvı", True, False, 1.0), ENERGY_POOL: ("Sarı Sıvı", True, False, 1.0),
    SATIETY_POOL: ("Pembe Sıvı", True, False, 1.0), SHADOW_POOL: ("Siyah Sıvı", True, False, 1.0),
}
BLOCKING = {k for k, v in TILE_INFO.items() if v[1]}
WATERY = {k for k, v in TILE_INFO.items() if v[2]}          # içilebilir su (bataklık: kirli)
LAND_WALK = {k for k, v in TILE_INFO.items() if not v[1] and not v[2]}

# ------------------------------------------------------------------ biyom kayıtları
# climate: (sıcaklık, nem, yükseklik) merkezleri 0..1   ·   weight: dağılım ağırlığı
# flora: zemin -> [(nesne, olasılık), ...]   ·   fauna: [(tür, ağırlık), ...]
# effects: thirst / hunger / move (çarpan), temp (°C gündüz farkı), night_temp (°C gece ek farkı)
_TEMPERATE_ROCKY = [("rock", 0.11), ("tree", 0.03), ("tall_grass", 0.03), ("boulder", 0.035), ("pebble", 0.025)]
_SAND_BITS = [("rock", 0.02), ("pebble", 0.02)]

BIOMES = {
    # ================================================================ ANA BİYOMLAR
    "green_forest": {
        "name": "Yeşil Orman", "since": 0, "special": False, "climate": (0.50, 0.58, 0.50), "weight": 1.35,
        "theme": (74, 134, 60), "ground": [GRASS, FOREST], "terrain": "Hafif tepeler, nehirler, göller",
        "flora": {
            FOREST: [("tree", 0.15), ("bush", 0.03), ("mushroom", 0.016), ("tall_grass", 0.044), ("rock", 0.01), ("pebble", 0.008)],
            GRASS: [("tree", 0.03), ("bush", 0.022), ("tall_grass", 0.058), ("rock", 0.012), ("mushroom", 0.003), ("pebble", 0.012)],
            ROCKY: _TEMPERATE_ROCKY, SAND: _SAND_BITS},
        "trees": ["tree"], "resources": ["wood", "stone", "fiber", "berry", "mushroom"],
        "fauna": [("rabbit", 5), ("deer", 3), ("fox", 2), ("wolf", 1.4)],
        "water": "normal", "temp": 18, "humidity": 0.6, "weather": {"rain": 1.0},
        "structures": [], "danger": 1, "rare": ["Zehirli mantar"],
        "effects": {},
    },
    "meadow": {
        "name": "Çayır", "since": 1, "special": False, "climate": (0.58, 0.40, 0.46), "weight": 1.0,
        "theme": (122, 170, 74), "ground": [MEADOW, GRASS], "terrain": "Geniş düzlükler, küçük göletler",
        "flora": {
            MEADOW: [("flower_red", 0.035), ("flower_yellow", 0.035), ("flower_blue", 0.03), ("tall_grass", 0.085),
                     ("tree", 0.01), ("bush", 0.016), ("pebble", 0.008), ("rock", 0.004)],
            GRASS: [("tree", 0.03), ("flower_yellow", 0.02), ("tall_grass", 0.08), ("bush", 0.02), ("pebble", 0.01)],
            ROCKY: _TEMPERATE_ROCKY, SAND: _SAND_BITS},
        "trees": ["tree"], "resources": ["flower", "fiber", "berry", "wood"],
        "fauna": [("rabbit", 6), ("deer", 3), ("fox", 2), ("butterfly", 4), ("bee", 3), ("wolf", 0.6)],
        "water": "ponds", "temp": 21, "humidity": 0.4, "weather": {"rain": 0.8, "wind": True},
        "structures": ["Gölet"], "danger": 1, "rare": ["Mavi kır çiçeği"],
        "effects": {"thirst": 1.05},
    },
    "dense_forest": {
        "name": "Sık Orman", "since": 1, "special": False, "climate": (0.45, 0.80, 0.52), "weight": 1.0,
        "theme": (34, 82, 40), "ground": [FOREST, MOSS], "rocky_at": 0.70, "terrain": "Sık ağaçlık, gölgeli ve sisli",
        "flora": {
            FOREST: [("oak", 0.13), ("beech", 0.09), ("tree", 0.03), ("fern", 0.08), ("mushroom", 0.03),
                     ("bush", 0.02), ("fallen_log", 0.008), ("rock", 0.008)],
            MOSS: [("oak", 0.08), ("beech", 0.06), ("fern", 0.1), ("moss_patch", 0.07), ("mushroom", 0.04),
                   ("fallen_log", 0.01)],
            GRASS: [("tree", 0.06), ("fern", 0.05), ("tall_grass", 0.08), ("bush", 0.03)],
            ROCKY: [("oak", 0.06), ("rock", 0.08), ("boulder", 0.03), ("fern", 0.04), ("pebble", 0.02)],
            SAND: _SAND_BITS},
        "trees": ["oak", "beech", "tree"], "resources": ["wood", "acorn", "moss", "mushroom", "fiber"],
        "fauna": [("deer", 3), ("rabbit", 3), ("fox", 2), ("wolf", 2), ("boar", 2.5), ("owl", 2)],
        "water": "normal", "temp": 15, "humidity": 0.85, "weather": {"rain": 1.2, "fog": True},
        "structures": [], "danger": 2, "rare": ["Dev meşe"],
        "effects": {"dark": 0.18},
    },
    "autumn_forest": {
        "name": "Sonbahar Ormanı", "since": 1, "special": False, "climate": (0.33, 0.50, 0.52), "weight": 1.0,
        "theme": (196, 112, 46), "ground": [LEAVES, GRASS], "rocky_at": 0.68, "terrain": "Yaprak kaplı yumuşak tepeler",
        "flora": {
            LEAVES: [("maple_red", 0.065), ("maple_orange", 0.06), ("birch_yellow", 0.05), ("leaf_pile", 0.045),
                     ("mushroom", 0.025), ("bush", 0.02), ("tall_grass", 0.025), ("fallen_log", 0.006),
                     ("rock", 0.01), ("pebble", 0.008)],
            GRASS: [("birch_yellow", 0.04), ("maple_orange", 0.02), ("tall_grass", 0.07), ("bush", 0.02)],
            ROCKY: _TEMPERATE_ROCKY, SAND: _SAND_BITS},
        "trees": ["maple_red", "maple_orange", "birch_yellow"], "resources": ["wood", "acorn", "mushroom", "fiber"],
        "fauna": [("deer", 3), ("rabbit", 3), ("fox", 2), ("squirrel", 3), ("owl", 1.5), ("boar", 2), ("wolf", 0.8)],
        "water": "normal", "temp": 12, "humidity": 0.55, "weather": {"rain": 1.1, "leaves": True},
        "structures": [], "danger": 2, "rare": ["Altın yaprak yığını"],
        "effects": {},
    },
    "desert": {
        "name": "Çöl", "since": 2, "special": False, "climate": (0.88, 0.12, 0.48), "weight": 1.1,
        "theme": (222, 190, 120), "ground": [DUNE, SAND, DRY], "terrain": "Kum tepeleri, kuru dere yatakları, vahalar",
        "flora": {
            DUNE: [("cactus", 0.022), ("dead_bush", 0.02), ("pebble", 0.01), ("desert_rock", 0.008)],
            SAND: [("cactus", 0.03), ("dead_bush", 0.025), ("palm", 0.004), ("pebble", 0.012), ("desert_rock", 0.01)],
            DRY: [("dead_bush", 0.03), ("pebble", 0.03), ("desert_rock", 0.02), ("dead_tree", 0.01)],
            GRASS: [("palm", 0.12), ("tall_grass", 0.1), ("bush", 0.03)],
            ROCKY: [("desert_rock", 0.1), ("boulder", 0.04), ("pebble", 0.03), ("cactus", 0.01)]},
        "trees": ["palm", "dead_tree", "cactus"], "resources": ["sand", "cactus_flesh", "stone", "wood"],
        "fauna": [("desert_fox", 2), ("snake", 1.5), ("scorpion", 2), ("lizard", 3), ("desert_hare", 3)],
        "water": "dry", "temp": 34, "night_temp": -26, "humidity": 0.1, "weather": {"rain": 0.15, "sand": True},
        "structures": ["Vaha"], "danger": 3, "rare": ["Vaha"],
        "effects": {"thirst": 1.7},
    },
    "snowy_forest": {
        "name": "Karlı Orman", "since": 2, "special": False, "climate": (0.12, 0.58, 0.52), "weight": 0.85,
        "theme": (226, 236, 240), "ground": [SNOW], "terrain": "Karlı ladin ormanı, donmuş göletler",
        "flora": {
            SNOW: [("pine_snow", 0.1), ("fir_snow", 0.07), ("winter_bush", 0.02), ("snow_rock", 0.012),
                   ("pebble", 0.006), ("fallen_log", 0.005)],
            ROCKY: [("snow_rock", 0.1), ("boulder", 0.03), ("pine_snow", 0.04)], SAND: _SAND_BITS},
        "trees": ["pine_snow", "fir_snow"], "resources": ["wood", "winter_berry", "stone"],
        "fauna": [("snow_hare", 4), ("wolf", 2.5), ("arctic_fox", 2), ("deer", 2), ("owl", 1.5)],
        "water": "frozen", "temp": -4, "night_temp": -10, "humidity": 0.6, "weather": {"rain": 0.0, "snow": True},
        "structures": ["Donmuş gölet"], "danger": 3, "rare": ["Kış meyvesi"],
        "effects": {"hunger": 1.25},
    },
    "snowy_mountains": {
        "name": "Karlı Dağlar", "since": 2, "special": False, "climate": (0.10, 0.40, 0.82), "weight": 0.8,
        "theme": (200, 212, 226), "ground": [SNOW, ROCKY, PEAK, ICE], "terrain": "Yüksek zirveler, buzullar, sarp yamaçlar",
        "flora": {
            SNOW: [("snow_rock", 0.05), ("pine_snow", 0.025), ("boulder", 0.02), ("pebble", 0.01), ("cave_entrance", 0.0006)],
            ROCKY: [("snow_rock", 0.1), ("boulder", 0.05), ("pebble", 0.02), ("cave_entrance", 0.001)],
            SAND: _SAND_BITS},
        "trees": ["pine_snow"], "resources": ["stone", "ice"],
        "fauna": [("mountain_goat", 4), ("wolf", 2), ("arctic_fox", 2), ("eagle", 2), ("snow_hare", 3), ("bear", 1)],
        "water": "frozen", "temp": -10, "night_temp": -12, "humidity": 0.4, "weather": {"rain": 0.0, "snow": True},
        "structures": ["Küçük mağara girişi", "Buzul"], "danger": 4, "rare": ["Buzul gölü"],
        "effects": {"hunger": 1.35},
    },
    "swamp": {
        "name": "Bataklık", "since": 3, "special": False, "climate": (0.62, 0.95, 0.40), "weight": 0.85,
        "theme": (84, 104, 62), "ground": [MUD, MARSH, GRASS], "terrain": "Sığ su, çamur, sazlık",
        "flora": {
            MUD: [("reeds", 0.08), ("swamp_tree", 0.05), ("clay_deposit", 0.02), ("mushroom", 0.02), ("fallen_log", 0.008)],
            MARSH: [("lily", 0.08), ("reeds", 0.06)],
            GRASS: [("swamp_tree", 0.06), ("reeds", 0.05), ("tall_grass", 0.06), ("bush", 0.02)],
            ROCKY: _TEMPERATE_ROCKY, SAND: _SAND_BITS},
        "trees": ["swamp_tree"], "resources": ["clay", "fiber", "wood"],
        "fauna": [("frog", 4), ("crocodile", 1.5), ("snake", 1.5), ("mosquito", 4), ("heron", 2), ("swamp_fish", 3)],
        "water": "marsh", "temp": 22, "humidity": 0.95, "weather": {"rain": 1.6, "fog": True},
        "structures": [], "danger": 3, "rare": ["Nilüfer çiçeği"],
        "effects": {"disease": 1.0},
    },
    "rocky_mountains": {
        "name": "Kayalık Dağlar", "since": 3, "special": False, "climate": (0.45, 0.30, 0.82), "weight": 0.8,
        "theme": (138, 128, 112), "ground": [ROCKY, CLIFF, GRASS], "terrain": "Sarp kayalıklar, vadiler, geçitler",
        "flora": {
            ROCKY: [("rock", 0.08), ("boulder", 0.05), ("mineral_rock", 0.015), ("clay_deposit", 0.008),
                    ("pebble", 0.03), ("tree", 0.01), ("cave_entrance", 0.0008)],
            GRASS: [("tree", 0.02), ("tall_grass", 0.06), ("rock", 0.03), ("pebble", 0.02), ("bush", 0.01)],
            SAND: _SAND_BITS},
        "trees": ["tree"], "resources": ["stone", "clay", "copper_ore"],
        "fauna": [("mountain_goat", 4), ("eagle", 2), ("wolf", 2), ("bear", 1.2), ("rabbit", 3), ("fox", 2)],
        "water": "normal", "temp": 12, "humidity": 0.3, "weather": {"rain": 0.8, "wind": True},
        "structures": ["Mağara girişi", "Dağ geçidi"], "danger": 3, "rare": ["Yüzey cevheri"],
        "effects": {},
    },
    "tropical_forest": {
        "name": "Tropikal Orman", "since": 3, "special": False, "climate": (0.90, 0.85, 0.46), "weight": 0.9,
        "theme": (36, 126, 62), "ground": [JUNGLE, GRASS], "terrain": "Sık tropikal bitki örtüsü, nehirler",
        "flora": {
            JUNGLE: [("jungle_tree", 0.1), ("palm", 0.04), ("banana_tree", 0.025), ("fruit_bush", 0.02),
                     ("fern", 0.08), ("poison_plant", 0.012), ("flower_red", 0.01)],
            GRASS: [("palm", 0.05), ("jungle_tree", 0.04), ("fern", 0.06), ("tall_grass", 0.06)],
            ROCKY: _TEMPERATE_ROCKY, SAND: [("palm", 0.05), ("coconut", 0.01), ("pebble", 0.01)]},
        "trees": ["jungle_tree", "palm", "banana_tree"], "resources": ["wood", "banana", "coconut", "tropical_fruit"],
        "fauna": [("monkey", 3), ("parrot", 3), ("jaguar", 1.2), ("toucan", 2), ("snake", 1.5), ("crocodile", 1),
                  ("frog", 2), ("butterfly", 3)],
        "water": "normal", "temp": 30, "humidity": 0.95, "weather": {"rain": 2.2},
        "structures": [], "danger": 3, "rare": ["Zehirli bitki"],
        "effects": {"thirst": 1.2},
    },
    # ================================================================ v0.5.1 (rev 9)
    "savanna": {
        "name": "Savan", "since": 9, "special": False, "climate": (0.78, 0.30, 0.46), "weight": 0.8,
        "theme": (196, 176, 96), "ground": [DRY, GRASS], "terrain": "Sarı otlaklar, seyrek ağaçlar, kuru dereler",
        "flora": {
            DRY: [("tall_grass", 0.09), ("dead_bush", 0.03), ("tree", 0.012), ("desert_rock", 0.012),
                  ("pebble", 0.01), ("bush", 0.01)],
            GRASS: [("tall_grass", 0.1), ("tree", 0.02), ("bush", 0.02), ("rock", 0.008), ("pebble", 0.01)],
            ROCKY: [("desert_rock", 0.06), ("boulder", 0.03), ("dead_bush", 0.02)], SAND: _SAND_BITS},
        "trees": ["tree"], "resources": ["fiber", "wood", "stone", "berry"],
        "fauna": [("deer", 3), ("desert_hare", 3), ("horse", 1.2), ("vulture", 1.5), ("lizard", 2), ("snake", 1),
                  ("wolf", 0.6)],
        "water": "normal", "temp": 28, "humidity": 0.25, "weather": {"rain": 0.4, "wind": True},
        "structures": ["Kuru dere yatağı"], "danger": 2, "rare": ["Yabani at sürüsü"],
        "effects": {"thirst": 1.25},
    },
    "tundra": {
        "name": "Tundra", "since": 9, "special": False, "climate": (0.06, 0.25, 0.50), "weight": 0.7,
        "theme": (170, 180, 160), "ground": [SNOW, GRASS, ROCKY], "terrain": "Donmuş ova, alçak çalılar, buz gölcükleri",
        "flora": {
            SNOW: [("snow_rock", 0.03), ("winter_bush", 0.025), ("fir_snow", 0.01), ("pebble", 0.01)],
            GRASS: [("tall_grass", 0.05), ("winter_bush", 0.03), ("moss_patch", 0.03), ("rock", 0.015)],
            ROCKY: [("snow_rock", 0.06), ("boulder", 0.03), ("moss_patch", 0.02)], SAND: _SAND_BITS},
        "trees": ["fir_snow"], "resources": ["stone", "fiber", "moss"],
        "fauna": [("arctic_fox", 3), ("snow_hare", 3), ("wolf", 1.5), ("mountain_goat", 1), ("owl", 1)],
        "water": "frozen", "temp": -6, "humidity": 0.3, "weather": {"rain": 0.5, "snow": True, "wind": True},
        "structures": ["Buz gölcüğü"], "danger": 3, "rare": ["Buz kristali"],
        "effects": {"hunger": 1.25},
    },

    # ================================================================ ÖZEL BİYOMLAR (v0.1.4 altyapısı)
    "volcanic": {
        "name": "Volkanik Bölge", "since": 4, "special": True, "climate": (0.95, 0.15, 0.70), "weight": 0.12,
        "theme": (60, 46, 44), "ground": [BASALT, ASH, LAVA], "terrain": "Lav akıntıları, kül, obsidyen",
        "conditions": "Sıcak ve kuru, yüksek arazi", "rarity": "Nadir",
        "flora": {BASALT: [("obsidian_rock", 0.03), ("crystal_rock", 0.008), ("boulder", 0.03), ("dead_tree", 0.01)],
                  ASH: [("ash_pile", 0.03), ("dead_tree", 0.015), ("obsidian_rock", 0.01)]},
        "trees": ["dead_tree"], "resources": ["obsidian", "crystal_shard", "ash", "stone"],
        "structures": ["Lav gölü", "Lav akıntısı"],
        "fauna": [("ember_lizard", 2), ("eagle", 0.5)], "water": "lava", "temp": 40, "humidity": 0.05,
        "weather": {"rain": 0.1, "ash": True}, "danger": 5, "rare": ["Kristal", "Obsidyen"],
        "rewards": ["obsidian", "crystal_shard"], "effects": {"thirst": 1.8},
    },
    "mushroom_forest": {
        "name": "Mantar Ormanı", "since": 4, "special": True, "climate": (0.55, 0.92, 0.45), "weight": 0.12,
        "theme": (120, 70, 140), "ground": [MYCEL], "terrain": "Dev ve parlayan mantarlar",
        "conditions": "Çok nemli, ılıman", "rarity": "Nadir",
        "flora": {MYCEL: [("giant_mushroom", 0.06), ("glow_mushroom", 0.04), ("mushroom", 0.04), ("mushroom_purple", 0.03)]},
        "trees": ["giant_mushroom"], "resources": ["mushroom", "glow_mushroom", "purple_mushroom", "fiber"],
        "structures": ["Dev mantar korusu"],
        "fauna": [("glow_bug", 4), ("frog", 1.5), ("rabbit", 1.5), ("deer", 1)], "water": "normal", "temp": 16, "humidity": 0.95,
        "weather": {"rain": 1.2, "spores": True}, "danger": 2, "rare": ["Parlayan mantar"],
        "rewards": ["glow_mushroom"], "effects": {},
    },
}

# ================================================================ YERALTI (v0.2.0)
# night_temp = 15 → gece/gündüz farkı yok (yeraltı sabit sıcaklık); weather rain 0 → yağış yok
_UG = {"special": False, "underground": True, "since": 5, "night_temp": 15, "weather": {"rain": 0.0},
       "water": "normal", "trees": [], "structures": [], "humidity": 0.7}
_UNDER = {
    "cave_1": {"name": "Yüzey Altı", "depth": 1, "theme": (110, 84, 58), "ground": [DIRT_FLOOR, CAVE_FLOOR],
               "terrain": "Doğal mağaralar, toprak ve taş geçitler, kökler, küçük su birikintileri",
               "flora": {DIRT_FLOOR: [("cave_roots", 0.05), ("stalagmite", 0.02), ("mushroom", 0.015), ("pebble", 0.02)],
                         CAVE_FLOOR: [("stalagmite", 0.03), ("pebble", 0.02), ("cave_roots", 0.02)]},
               "resources": ["copper_ore", "coal", "iron_ore", "stone", "fiber"],
               "fauna": [("bat", 3), ("cave_beetle", 3), ("cave_rat", 3), ("cave_spider", 0.6)],
               "temp": 10, "danger": 1, "rare": ["Terk edilmiş sandık"], "effects": {}},
    "cave_2": {"name": "Sığ Madenler", "depth": 2, "theme": (96, 96, 100), "ground": [CAVE_FLOOR],
               "terrain": "Geniş mağaralar, cevher damarları, kaya sütunları, göletler, eski kazı alanları",
               "flora": {CAVE_FLOOR: [("stalagmite", 0.03), ("pebble", 0.02), ("supply_crate", 0.002),
                                      ("mine_support", 0.004)]},
               "resources": ["iron_ore", "coal", "silver_ore", "gold_ore", "copper_ore"],
               "fauna": [("bat", 3), ("cave_beetle", 2), ("cave_rat", 2), ("cave_spider", 1.5), ("blind_salamander", 2)],
               "temp": 12, "danger": 2, "rare": ["Eski maden deposu"], "effects": {}},
    "cave_3": {"name": "Derin Mağaralar", "depth": 3, "theme": (60, 66, 84), "ground": [DEEP_FLOOR, GAS_FLOOR],
               "terrain": "Büyük boşluklar, gaz cepleri, derin göller, gizli geçitler",
               "flora": {DEEP_FLOOR: [("stalagmite", 0.035), ("glow_mushroom", 0.012), ("crystal_rock", 0.003)],
                         GAS_FLOOR: [("toxic_shroom", 0.05)]},
               "resources": ["silver_ore", "gold_ore", "amethyst", "emerald", "ruby", "sapphire", "obsidian"],
               "fauna": [("bat", 2), ("cave_spider", 2.5), ("blind_salamander", 2), ("cave_lurker", 0.6)],
               "temp": 16, "danger": 3, "rare": ["Gizli oda", "Nadir cevher"], "effects": {}},
    "cave_4": {"name": "Antik Yeraltı", "depth": 4, "theme": (110, 100, 80), "ground": [ANCIENT_FLOOR, DEEP_FLOOR],
               "terrain": "Eski taş yapılar, terk edilmiş kompleksler, gizli odalar",
               "flora": {ANCIENT_FLOOR: [("ancient_pillar", 0.03), ("ruin_statue", 0.006), ("artifact_pile", 0.006),
                                         ("pebble", 0.02)],
                         DEEP_FLOOR: [("stalagmite", 0.03), ("glow_mushroom", 0.01)]},
               "resources": ["gold_ore", "silver_ore", "diamond", "emerald", "ruby", "sapphire", "amethyst"],
               "fauna": [("bat", 2), ("cave_spider", 2), ("cave_lurker", 1), ("cave_rat", 2)],
               "temp": 17, "danger": 4, "rare": ["Arkeolojik eser", "Gizli oda"], "effects": {}},
    "cave_5": {"name": "Özel Derinlik Bölgesi", "depth": 5, "theme": (70, 50, 90), "ground": [DEEP_FLOOR],
               "terrain": "Nadir mineral bölgeleri, olağan dışı oluşumlar",
               "flora": {DEEP_FLOOR: [("crystal_rock", 0.01), ("stalagmite", 0.03), ("glow_mushroom", 0.02)]},
               "resources": ["diamond", "emerald", "ruby", "sapphire", "starstone"],
               "fauna": [("cave_lurker", 1.2), ("cave_spider", 2), ("bat", 2)],
               "temp": 20, "danger": 5, "rare": ["Yıldız Taşı"], "effects": {}},
}
for _id, _b in _UNDER.items():
    BIOMES[_id] = dict(_UG, **_b)
# v0.5.1 (rev 9): yüzeyin 10 özel biyomu. Hepsi nadirdir (nadirlik eşiği), kendi zemin karışımı,
# bitki örtüsü, canlıları, kaynakları ve etkileri vardır. Zemin kuralları world._classify_v3 içinde.
def _sp(name, climate, theme, ground, terrain, flora, resources, fauna, temp, hum, danger, rare, rewards,
        effects=None, water="normal", weather=None, conditions="", structures=()):
    return {"name": name, "since": 9, "special": True, "climate": climate, "weight": 0.12, "theme": theme,
            "ground": ground, "terrain": terrain, "flora": flora, "resources": resources, "fauna": fauna,
            "temp": temp, "humidity": hum, "danger": danger, "rare": rare, "rewards": rewards,
            "effects": effects or {}, "water": water, "weather": weather or {"rain": 1.0},
            "conditions": conditions, "rarity": "Nadir", "structures": list(structures), "trees": []}


BIOMES.update({
    "ancient_forest": _sp(
        "Kadim Orman", (0.45, 0.82, 0.52), (30, 70, 34), [MOSS, FOREST], "Dev yaşlı ağaçlar, devrik kütükler, yosun",
        {MOSS: [("oak", 0.16), ("beech", 0.06), ("fallen_log", 0.025), ("fern", 0.08), ("moss_patch", 0.06),
                ("mushroom", 0.03)],
         FOREST: [("oak", 0.14), ("fern", 0.06), ("fallen_log", 0.02), ("mushroom", 0.03), ("ruin_statue", 0.0015)],
         ROCKY: [("oak", 0.05), ("rock", 0.06), ("boulder", 0.03)], SAND: _SAND_BITS},
        ["wood", "acorn", "moss", "mushroom"], [("deer", 2), ("owl", 3), ("bear", 1.2), ("boar", 2), ("squirrel", 3)],
        13, 0.9, 3, ["Dev meşe", "Taş heykel"], ["acorn", "moss"], {}, "normal", {"rain": 1.3, "fog": True},
        "Nemli ve serin, ormanlık iklim"),
    "luminous_forest": _sp(
        "Işıltılı Orman", (0.50, 0.75, 0.50), (60, 110, 120), [MYCEL, MOSS], "Geceleri parlayan mantarlar ve sporlar",
        {MYCEL: [("glow_mushroom", 0.07), ("tree", 0.05), ("fern", 0.05), ("mushroom_purple", 0.03)],
         MOSS: [("glow_mushroom", 0.05), ("tree", 0.06), ("moss_patch", 0.05), ("fern", 0.05)],
         ROCKY: [("crystal_rock", 0.02), ("rock", 0.05)], SAND: _SAND_BITS},
        ["glow_mushroom", "wood", "moss", "fiber"], [("glow_bug", 5), ("owl", 2), ("frog", 2), ("rabbit", 1.5)],
        16, 0.8, 2, ["Parlayan mantar"], ["glow_mushroom"], {}, "normal", {"rain": 1.0, "spores": True},
        "Ilıman ve nemli"),
    "ashlands": _sp(
        "Kül Diyarı", (0.90, 0.20, 0.62), (80, 72, 70), [ASH, BASALT], "Kül tepeleri, yanmış ağaçlar, obsidyen",
        {ASH: [("ash_pile", 0.05), ("dead_tree", 0.03), ("obsidian_rock", 0.015)],
         BASALT: [("obsidian_rock", 0.025), ("boulder", 0.03), ("dead_tree", 0.01)]},
        ["ash", "obsidian", "stone"], [("ember_lizard", 2), ("vulture", 1.5), ("lava_crab", 1)],
        34, 0.08, 4, ["Obsidyen"], ["obsidian", "ash"], {"thirst": 1.5}, "dry", {"rain": 0.1, "ash": True},
        "Sıcak ve kuru"),
    "blossom_valley": _sp(
        "Çiçek Vadisi", (0.55, 0.65, 0.48), (150, 190, 110), [MEADOW, GRASS], "Rengârenk çiçek tarlaları, meyve çalıları",
        {MEADOW: [("flower_red", 0.06), ("flower_yellow", 0.06), ("flower_blue", 0.05), ("fruit_bush", 0.02),
                  ("tall_grass", 0.06), ("tree", 0.012)],
         GRASS: [("flower_yellow", 0.04), ("fruit_bush", 0.02), ("tree", 0.03), ("tall_grass", 0.06)],
         ROCKY: _TEMPERATE_ROCKY, SAND: _SAND_BITS},
        ["flower", "berry", "fiber", "wood"], [("butterfly", 5), ("bee", 4), ("songbird", 3), ("deer", 2),
                                               ("rabbit", 3)],
        21, 0.6, 1, ["Mavi kır çiçeği"], ["flower"], {}, "ponds", {"rain": 0.9}, "Ilıman, hafif nemli"),
    "red_canyon": _sp(
        "Kızıl Kanyon", (0.88, 0.22, 0.64), (170, 90, 60), [DRY, DUNE, ROCKY], "Kızıl kayalıklar, sarp yarlar, kaktüs",
        {DRY: [("cactus", 0.02), ("desert_rock", 0.04), ("dead_bush", 0.03), ("boulder", 0.015)],
         DUNE: [("cactus", 0.02), ("dead_bush", 0.02)],
         ROCKY: [("desert_rock", 0.07), ("boulder", 0.04), ("mineral_rock", 0.01)]},
        ["stone", "copper_ore", "clay"], [("scorpion", 2), ("vulture", 2), ("lizard", 3), ("snake", 1.5),
                                          ("desert_fox", 1.5)],
        33, 0.15, 3, ["Bakır damarı"], ["copper_ore"], {"thirst": 1.4}, "dry", {"rain": 0.15, "wind": True},
        "Sıcak, kuru ve yüksek"),
    "coral_shores": _sp(
        "Mercan Kıyıları", (0.80, 0.70, 0.36), (220, 200, 140), [SAND, GRASS], "Beyaz kumsallar, lagünler, palmiyeler",
        {SAND: [("palm", 0.05), ("coconut", 0.012), ("pebble", 0.02)],
         GRASS: [("palm", 0.04), ("fruit_bush", 0.015), ("tall_grass", 0.05)], ROCKY: _TEMPERATE_ROCKY},
        ["coconut", "wood", "stone"], [("heron", 3), ("parrot", 3), ("crocodile", 0.6), ("frog", 1)],
        28, 0.75, 2, ["Lagün"], ["coconut"], {"thirst": 1.1}, "ponds", {"rain": 1.4}, "Sıcak, nemli, alçak kıyı"),
    "deep_mire": _sp(
        "Derin Bataklık", (0.62, 0.98, 0.38), (60, 76, 48), [MARSH, MUD], "Geniş çamur ve sazlık, bataklık ağaçları",
        {MUD: [("swamp_tree", 0.07), ("reeds", 0.06), ("toxic_shroom", 0.015), ("lily", 0.01)],
         GRASS: [("swamp_tree", 0.05), ("reeds", 0.04), ("tall_grass", 0.05)],
         MARSH: [("lily", 0.04), ("reeds", 0.03)]},
        ["wood", "fiber", "clay", "mushroom"], [("crocodile", 1.5), ("mosquito", 4), ("frog", 4), ("heron", 2),
                                                 ("snake", 2), ("swamp_fish", 1)],
        22, 0.98, 4, ["Zehirli mantar"], ["clay"], {"thirst": 1.1}, "marsh", {"rain": 1.8, "fog": True},
        "Çok nemli, alçak arazi"),
    "forgotten_ruins": _sp(
        "Unutulmuş Harabeler", (0.50, 0.45, 0.55), (140, 130, 110), [ANCIENT_FLOOR, GRASS],
        "Yıkık taş döşemeler, sütunlar, heykeller",
        {ANCIENT_FLOOR: [("ancient_pillar", 0.03), ("ruin_statue", 0.008), ("artifact_pile", 0.006), ("rock", 0.02)],
         GRASS: [("tall_grass", 0.07), ("tree", 0.03), ("ancient_pillar", 0.008), ("bush", 0.02)],
         ROCKY: _TEMPERATE_ROCKY, SAND: _SAND_BITS},
        ["stone", "clay"], [("crow", 3), ("snake", 1.5), ("clockwork_beetle", 1), ("rabbit", 2)],
        18, 0.45, 3, ["Antik heykel"], ["clay"], {}, "normal", {"rain": 0.9}, "Ilıman, orta yükseklik"),
    "waterfall_valley": _sp(
        "Şelale Vadisi", (0.50, 0.70, 0.60), (70, 140, 110), [GRASS, FOREST, ROCKY],
        "Sarp yarlar arasında dereler ve gölcükler",
        {GRASS: [("tree", 0.04), ("tall_grass", 0.07), ("flower_blue", 0.02), ("bush", 0.02), ("reeds", 0.01)],
         FOREST: [("tree", 0.12), ("fern", 0.05), ("mushroom", 0.015)],
         ROCKY: [("rock", 0.06), ("boulder", 0.03), ("moss_patch", 0.03)], SAND: _SAND_BITS},
        ["wood", "stone", "fiber"], [("heron", 2), ("deer", 2), ("frog", 3), ("songbird", 3), ("otter", 0)],
        16, 0.75, 2, ["Gizli şelale"], ["fiber"], {}, "ponds", {"rain": 1.4, "fog": True}, "Nemli ve yüksek"),
    "starfall_fields": _sp(
        "Yıldız Düşen Ovalar", (0.40, 0.35, 0.50), (90, 100, 150), [MEADOW, GRASS],
        "Gökten düşmüş taşlar ve parlayan kristaller",
        {MEADOW: [("crystal_rock", 0.012), ("flower_blue", 0.04), ("tall_grass", 0.06), ("rock", 0.01)],
         GRASS: [("crystal_rock", 0.008), ("tall_grass", 0.07), ("tree", 0.01), ("boulder", 0.008)],
         ROCKY: [("crystal_rock", 0.03), ("boulder", 0.03)], SAND: _SAND_BITS},
        ["crystal_shard", "stone", "starstone"], [("glow_bug", 4), ("rabbit", 2), ("owl", 2), ("eagle", 0.6)],
        12, 0.35, 2, ["Yıldız Taşı"], ["crystal_shard"], {}, "normal", {"rain": 0.6}, "Serin ve açık ova"),
})
for _b in BIOMES.values():           # olmayan tür adları güvenle atlanır
    _b["fauna"] = [f for f in _b.get("fauna", []) if f[1] > 0]

BIOMES["crystal_caverns"] = dict(_UG, special=True, depth=3, **{
    "name": "Kristal Mağaraları", "theme": (90, 150, 220), "ground": [CRYSTAL_FLOOR],
    "climate": (0.30, 0.40, 0.75), "weight": 0.1, "conditions": "Derin katmanlarda (3-5), nadir bölgeler",
    "rarity": "Nadir", "terrain": "Büyük kristal oluşumları, kristal kaplı duvarlar, biyolüminesans",
    "flora": {CRYSTAL_FLOOR: [("crystal_rock", 0.05), ("crystal_cluster", 0.02), ("glow_mushroom", 0.02)]},
    "resources": ["crystal_ore", "amethyst", "starstone"], "rewards": ["crystal_ore", "starstone"],
    "fauna": [("crystal_crawler", 3), ("glow_bug", 3), ("bat", 1)],
    "temp": 14, "danger": 3, "rare": ["Yıldız Taşı damarı"], "effects": {}})
BIOMES["frozen_caverns"] = dict(_UG, special=True, depth=3, **{
    "name": "Donmuş Mağaralar", "theme": (170, 210, 236), "ground": [ICE],
    "climate": (0.04, 0.40, 0.70), "weight": 0.1, "conditions": "Derin katmanlarda (3-5), nadir bölgeler",
    "rarity": "Nadir", "terrain": "Buz kaplı zemin, buz sütunları, donmuş göller", "water": "frozen",
    "flora": {ICE: [("ice_pillar", 0.04), ("snow_rock", 0.02), ("ice_crystal", 0.015)]},
    "resources": ["sapphire", "silver_ore", "crystal_ore"], "rewards": ["sapphire"],
    "fauna": [("ice_beetle", 3), ("bat", 1), ("cave_lurker", 0.4)],
    "temp": -12, "danger": 4, "rare": ["Buz kristali"], "effects": {"hunger": 1.3}})

BIOMES["mushroom_caverns"] = dict(_UG, special=True, depth=2, **{     # v1.0.0
    "name": "Mantar Mağaraları", "theme": (120, 90, 150), "ground": [MYCEL],
    "climate": (0.55, 0.85, 0.5), "weight": 0.1, "conditions": "Katman 2-4; mantar ormanlarının altında sık",
    "rarity": "Nadir", "terrain": "Miselyum zemin, dev ve parlayan mantarlar, nemli hava",
    "flora": {MYCEL: [("giant_mushroom", 0.03), ("glow_mushroom", 0.04), ("mushroom_purple", 0.03),
                      ("mushroom", 0.03)]},
    "resources": ["glowcap", "mushroom", "amethyst"], "rewards": ["glowcap"],
    "fauna": [("glow_bug", 4), ("bat", 2), ("frog", 1)],
    "temp": 16, "danger": 2, "rare": ["Dev parlayan mantar"], "effects": {}})

for _b in BIOMES.values():
    _b.setdefault("flora", {})
    _b.setdefault("fauna", [])
    _b.setdefault("effects", {})
    _b.setdefault("temp", 18)
    _b.setdefault("night_temp", 0)
    _b.setdefault("weather", {"rain": 1.0})
    _b.setdefault("danger", 1)
    _b.setdefault("water", "normal")
    # olasılıkları birikimli tabloya çevir (hızlı seçim için)
    _cum = {}
    for _tile, _rows in _b["flora"].items():
        _acc, _lst = 0.0, []
        for _k, _p in _rows:
            _acc += _p
            _lst.append((_acc, _k))
        _cum[_tile] = _lst
    _b["_flora_cum"] = _cum


SPECIAL_FIELDS = ("conditions", "rarity", "terrain", "resources", "fauna", "effects", "rewards")


def special_biomes(implemented_only=False, rev=BIOME_REV):
    """Özel biyom altyapısı: tüm özel kayıtlar (gelecek olanlar dahil) ya da yalnızca açık olanlar."""
    out = []
    for bid, b in BIOMES.items():
        if not b["special"]:
            continue
        if implemented_only and not (b["since"] is not None and b["since"] <= rev):
            continue
        out.append(bid)
    return out


def available(rev=BIOME_REV):
    return [bid for bid, b in BIOMES.items() if b["since"] is not None and b["since"] <= rev]


def _dist(b, temp, humid, elev):
    t, h, e = b["climate"]
    return ((temp - t) ** 2 + (humid - h) ** 2 + 1.5 * (elev - e) ** 2) / b["weight"]


def classify(temp, humid, elev, rare):
    """İklim değerlerinden planlanan biyomu seçer (uygulanmış olsun ya da olmasın)."""
    best, bd = None, 1e9
    for bid, b in BIOMES.items():
        if b.get("underground"):
            continue
        if b["special"] and rare < RARE_GATE:
            continue
        d = _dist(b, temp, humid, elev) / (6.0 if b["special"] else 1.0)
        if d < bd:
            best, bd = bid, d
    return best


_REALIZE = {}


def realized(biome_id, rev=BIOME_REV):
    """Bu revizyonda açılmamış bir biyom, iklimce en yakın açık biyoma düşer."""
    key = (biome_id, rev)
    r = _REALIZE.get(key)
    if r is None:
        b = BIOMES[biome_id]
        if b["since"] is not None and b["since"] <= rev:
            r = biome_id
        else:
            t, h, e = b["climate"]
            opts = [x for x in available(rev) if not BIOMES[x]["special"] and not BIOMES[x].get("underground")] \
                or [START_BIOME]
            r = min(opts, key=lambda x: _dist(BIOMES[x], t, h, e) * BIOMES[x]["weight"])
        _REALIZE[key] = r
    return r


def flora_pick(biome_id, tile, r, rev=BIOME_REV):
    """r ∈ [0,1) için biyom+zemine göre doğal nesne (yoksa None). rev ≥ 12: v1.0.0.3.6 bitki tablosu."""
    b = BIOMES[biome_id]
    lst = (b.get("_flora_cum43") if rev >= 15 else None) or (b.get("_flora_cum13") if rev >= 14 else None) or (b.get("_flora_cum11") if rev >= 12 else None) \
        or b["_flora_cum"]
    lst = lst.get(tile)
    if not lst:
        return None
    for acc, kind in lst:
        if r < acc:
            return kind
    return None


# ================================================================ v1.0.0.3.6 (rev 12) biyom bitkileri
# PDF v0.1.1–v0.1.4 karşılaştırmasında eksik kalan bitkiler. Yalnızca rev 12 ile ilk kez üretilen
# chunk'larda çıkar (keşfedilmiş eski bölgeler, üstündeki değişiklikler ve yapılar bozulmaz).
FLORA_ADD = {
    "dense_forest": {MOSS: [("vine", 0.03), ("swamp_roots", 0.015)], FOREST: [("vine", 0.02)],
                     ROCKY: [("lichen", 0.03)]},
    "autumn_forest": {LEAVES: [("autumn_flower", 0.03)], GRASS: [("autumn_flower", 0.02)]},
    "meadow": {ROCKY: [("lichen", 0.015)]},
    "desert": {MARSH: [("reeds", 0.12), ("lily", 0.03)], MUD: [("reeds", 0.06), ("swamp_shrub", 0.03)],
               SAND: [("desert_flower", 0.005)], DUNE: [("desert_flower", 0.004)],
               DRY: [("desert_flower", 0.004), ("desert_mineral", 0.008)],
               ROCKY: [("desert_mineral", 0.02)]},
    "snowy_forest": {SNOW: [("lichen", 0.018), ("moss_patch", 0.01)], ROCKY: [("lichen", 0.04)]},
    "snowy_mountains": {SNOW: [("mountain_shrub", 0.015), ("mountain_grass", 0.02), ("lichen", 0.015),
                               ("ice_block", 0.012), ("coal_rock", 0.006), ("silver_rock", 0.004),
                               ("moss_patch", 0.006)],
                        ROCKY: [("lichen", 0.03), ("coal_rock", 0.012), ("silver_rock", 0.006),
                                ("mountain_flower", 0.006)],
                        ICE: [("ice_block", 0.03)]},
    "swamp": {MUD: [("vine", 0.025), ("swamp_roots", 0.03), ("moss_patch", 0.02), ("swamp_shrub", 0.02)],
              GRASS: [("swamp_shrub", 0.02), ("vine", 0.01)]},
    "rocky_mountains": {ROCKY: [("mountain_shrub", 0.02), ("mountain_grass", 0.03), ("small_pine", 0.02),
                                ("moss_patch", 0.01), ("mountain_flower", 0.01), ("lichen", 0.02)],
                        GRASS: [("small_pine", 0.03), ("mountain_flower", 0.015), ("mountain_grass", 0.03)]},
    "tropical_forest": {JUNGLE: [("vine", 0.04), ("big_leaf", 0.04), ("tropical_flower", 0.02),
                                 ("tropical_mushroom", 0.012)],
                        GRASS: [("big_leaf", 0.02), ("tropical_flower", 0.01)]},
    "volcanic": {BASALT: [("heat_plant", 0.012), ("volcanic_flower", 0.004), ("heatstone_rock", 0.008)],
                 ASH: [("ash_plant", 0.025), ("heat_plant", 0.01), ("volcanic_flower", 0.003)],
                 CRACKED: [("heat_plant", 0.012), ("heatstone_rock", 0.006)]},
    "mushroom_forest": {MYCEL: [("swamp_roots", 0.02), ("moss_patch", 0.025)]},
    "ashlands": {ASH: [("ash_plant", 0.02)], BASALT: [("heatstone_rock", 0.005)]},
    "ancient_forest": {MOSS: [("vine", 0.02), ("swamp_roots", 0.015)]},
    "deep_mire": {MUD: [("vine", 0.02), ("swamp_roots", 0.025), ("swamp_shrub", 0.015)]},
    "savanna": {DRY: [("desert_flower", 0.003)]},
    "tundra": {SNOW: [("lichen", 0.02)], ROCKY: [("lichen", 0.03)]},
}
for _bid, _adds in FLORA_ADD.items():
    _b = BIOMES[_bid]
    _f11 = {t: list(rows) for t, rows in _b["flora"].items()}
    for _tile, _rows in _adds.items():
        _f11.setdefault(_tile, [])
        _f11[_tile] = _f11[_tile] + list(_rows)
    _cum = {}
    for _tile, _rows in _f11.items():
        _acc, _lst = 0.0, []
        for _k, _p in _rows:
            _acc += _p
            _lst.append((_acc, _k))
        _cum[_tile] = _lst
    _b["flora11"] = _f11
    _b["_flora_cum11"] = _cum

# Nadir bitkiler: 36×36 karoluk hücrede en fazla bir aday; biyom ve zemin tutmalı, olasılık p (Balanced).
# Biyom açıklamasındaki "rare" metni artık gerçek nesnedir.
RARE_PLANTS = {
    "giant_oak": {"biomes": ("dense_forest", "ancient_forest"), "tiles": (FOREST, MOSS), "p": 0.42},
    "sky_bloom": {"biomes": ("meadow", "blossom_valley"), "tiles": (MEADOW, GRASS), "p": 0.45},
    "golden_leaf_pile": {"biomes": ("autumn_forest",), "tiles": (LEAVES,), "p": 0.45},
    "lotus": {"biomes": ("swamp", "deep_mire"), "tiles": (MARSH,), "p": 0.5},
    "edelweiss": {"biomes": ("snowy_mountains", "rocky_mountains"), "tiles": (SNOW, ROCKY, GRASS), "p": 0.4},
    "jungle_orchid": {"biomes": ("tropical_forest",), "tiles": (JUNGLE,), "p": 0.42},
    "ember_bloom": {"biomes": ("volcanic", "ashlands"), "tiles": (BASALT, ASH, CRACKED), "p": 0.4},
}
RARE_CELL = 36


def altitude_temp(elev):
    """v1.0.0.3.6: yükseklikle sıcaklık düşer (dağlarda zirveye doğru ~-9 °C). elev: dünya yüksekliği 0..1."""
    if elev <= 0.55:
        return 0.0
    return -(min(elev, 0.8) - 0.55) * 45.0
