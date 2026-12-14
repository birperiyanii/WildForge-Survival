"""Biyom kayıt altyapısı (v0.1.0).

Dünya ayarları (sabit tasarım kararları): Infinite · Natural · Regional · Balanced.
Biyomlar iklim değerlerinden (sıcaklık, nem, yükseklik, suya yakınlık, bölge) seçilir.
Bu sürümde yalnızca Yeşil Orman uygulanmıştır; diğerleri kayıtlıdır ama "enabled"
değildir ve dünya üretiminde Yeşil Orman'ın uygun alt bölgesine düşer. Yeni bir biyom
eklemek = enabled=True + karo/nesne kuralları."""

WORLD_SETTINGS = {"size": "infinite", "distribution": "natural",
                  "variety": "regional", "rare_frequency": "balanced"}

# (id, ad, sıcaklık merkezi, nem merkezi, yükseklik merkezi, nadirlik ağırlığı, özel mi)
_MAIN = [
    ("green_forest", "Yeşil Orman", 0.50, 0.60, 0.50, 1.0),
    ("meadow", "Çayır", 0.55, 0.40, 0.48, 1.0),
    ("taiga", "Tayga", 0.25, 0.55, 0.55, 1.0),
    ("tundra", "Tundra", 0.10, 0.35, 0.55, 0.8),
    ("desert", "Çöl", 0.85, 0.10, 0.50, 0.9),
    ("savanna", "Savan", 0.78, 0.30, 0.48, 0.9),
    ("jungle", "Tropikal Orman", 0.85, 0.85, 0.48, 0.8),
    ("swamp", "Bataklık", 0.60, 0.90, 0.40, 0.7),
    ("mountains", "Dağlar", 0.35, 0.45, 0.80, 0.9),
    ("highlands", "Yaylalar", 0.45, 0.50, 0.68, 0.9),
    ("beach", "Sahil", 0.65, 0.50, 0.36, 0.8),
    ("snowfield", "Kar Ovası", 0.05, 0.50, 0.60, 0.7),
]
_SPECIAL = [
    ("cherry_grove", "Kiraz Korusu", 0.55, 0.65, 0.55, 0.15),
    ("mushroom_fields", "Mantar Diyarı", 0.50, 0.90, 0.45, 0.08),
    ("crystal_caves", "Kristal Vadisi", 0.30, 0.40, 0.75, 0.08),
    ("volcanic", "Volkanik Arazi", 0.95, 0.15, 0.75, 0.08),
    ("ancient_forest", "Kadim Orman", 0.45, 0.80, 0.52, 0.12),
    ("badlands", "Kızıl Kanyon", 0.90, 0.20, 0.62, 0.10),
    ("ice_spikes", "Buz Dikenleri", 0.02, 0.30, 0.58, 0.08),
    ("bamboo_forest", "Bambu Ormanı", 0.75, 0.80, 0.50, 0.12),
    ("autumn_forest", "Sonbahar Ormanı", 0.40, 0.55, 0.50, 0.15),
    ("oasis", "Vaha", 0.88, 0.60, 0.45, 0.06),
    ("glowing_marsh", "Işıltılı Bataklık", 0.55, 0.95, 0.38, 0.06),
    ("salt_flats", "Tuz Düzlüğü", 0.80, 0.05, 0.40, 0.06),
]

BIOMES = {}
for _row in _MAIN:
    BIOMES[_row[0]] = {"name": _row[1], "temp": _row[2], "humid": _row[3], "elev": _row[4],
                       "weight": _row[5], "special": False, "enabled": _row[0] == "green_forest"}
for _row in _SPECIAL:
    BIOMES[_row[0]] = {"name": _row[1], "temp": _row[2], "humid": _row[3], "elev": _row[4],
                       "weight": _row[5], "special": True, "enabled": False}

START_BIOME = "green_forest"
RARE_GATE = 0.62   # Balanced: özel biyomlar yalnızca "nadirlik" gürültüsü bu eşiğin üstündeyken aday olur


def classify(temp, humid, elev, rare):
    """İklim değerlerinden planlanan biyomu seçer (uygulanmış olsun ya da olmasın)."""
    best, bd = None, 1e9
    for bid, b in BIOMES.items():
        if b["special"] and rare < RARE_GATE:
            continue
        w = b["weight"] * (6.0 if b["special"] else 1.0)   # kapının içinde özel biyomlar öne çıkar
        d = ((temp - b["temp"]) ** 2 + (humid - b["humid"]) ** 2 + 1.5 * (elev - b["elev"]) ** 2) / w
        if d < bd:
            best, bd = bid, d
    return best


def realized(biome_id):
    """Uygulanmamış biyomlar bu sürümde Yeşil Orman olarak üretilir."""
    return biome_id if BIOMES[biome_id]["enabled"] else START_BIOME
