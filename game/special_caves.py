"""v1.0.0.3.5 özel mağara türleri (PDF §3.2 mağara çeşitliliği, §3.3 mağara üretimi, §3.5 tehlike uyarıları).

game/underground.py zaten şunları üretir: katmanlı tüneller ve odalar, yeraltı gölleri (su/derin su/buz), derin
katmanlarda küçük lav havuzları, gaz cepleri, çatlak zemin, gizli antik odalar (katman 3+), terk edilmiş maden
koridorları (katman 2-3), bir alt katmana inen doğal çukurlar (dikey bağlantı) ve Kristal / Donmuş / Mantar
mağarası biyomları. Bu modül bunları YENİDEN YAZMAZ; üstüne bölge (64×64 karo) ölçeğinde bir "mağara türü" katmanı
ekler:

  stone (Doğal Taş Mağarası) · crystal (Kristal) · ice (Buz) · mushroom (Mantar) · lake (Yeraltı Gölü) ·
  lava (Lav Mağarası) · ruins (Antik Kalıntı) · deep_dark (Derin Karanlık) · nadir: geode (Dev Jeot Odası),
  star_grotto (Yıldız Mağarası), sunken_temple (Batık Tapınak), fossil_hall (Fosil Galerisi)

Her tür için zemin/duvar karoları, ortam (ışık, renk tonu, ses, müzik), ganimet, tehlike ve canlı tabloları vardır.
Üretim tamamen deterministiktir: (seed, katman, bölge koordinatı) -> aynı sonuç; chunk sistemiyle uyumludur, çünkü
her karo tek başına hesaplanabilir (komşu chunk'a bağımlılık yoktur). Oyuncunun değiştirdiği karolar zaten
World'ün değişiklik kaydında tutulur; bu modül yalnızca ilk üretimi etkiler.

Bağlantı (kanca) noktaları için docs/V1035_HOOKS_v100.md dosyasına bakın. SpecialCaveMixin, CaveLayer'a
eklenerek (class CaveLayer(SpecialCaveMixin, World)) üretimi devreye sokar; testler bunu alt sınıfla doğrular."""

import functools
import math

from .biomes import (CAVE_FLOOR, CAVE_WALL, DIRT_FLOOR, CRYSTAL_FLOOR, ANCIENT_FLOOR, ANCIENT_WALL, SECRET_WALL,
                     GAS_FLOOR, CRACKED, RUBBLE, DEEP_FLOOR, WATER, DEEP, ICE, LAVA, MYCEL, BASALT)
from .world import derive_seed, fbm, hash2

SPECIAL_CAVE_REV = 3          # underground.CAVE_REV 2'nin üstü: bu kurallar yalnızca yeni chunk'larda uygulanır
REGION = 64                   # mağara türü bölgesi (karo)
RARE_P = 0.045                # bir bölgenin nadir özel mağara olma olasılığı (uygun katmanda)
START_SAFE_R = 2              # (0,0) çevresindeki bu kadar bölge, katman 1-2'de daima doğal taş mağarası
FLOORS = (CAVE_FLOOR, DIRT_FLOOR, DEEP_FLOOR, CRYSTAL_FLOOR, ANCIENT_FLOOR, MYCEL, ICE, BASALT)

# ------------------------------------------------------------------ mağara türleri
# depths: {katman: ağırlık} · floor/wall: tercih edilen karolar · ambient: dark (0 aydınlık .. 1 zifiri),
# tint (RGB çarpanı), sound (assets/sounds), music (biome_music.TRACKS) · loot: [(eşya, en az, en çok)]
# hazards: HAZARDS anahtarları · creatures: [(tür, ağırlık)] (entities.SPECS + cave_fauna.CAVE_SPECS)
# biome: bağlı olduğu mevcut biyom kaydı (varsa) · surface: yüzey biyomu -> ağırlık çarpanı
CAVE_TYPES = {
    "stone": {
        "name": "Doğal Taş Mağarası", "rare": False, "depths": {1: 6.0, 2: 5.0, 3: 3.5, 4: 2.0, 5: 1.0},
        "floor": CAVE_FLOOR, "wall": CAVE_WALL, "biome": None,
        "desc": "Sarkıt ve dikitlerle dolu, dolambaçlı kaya tünelleri.",
        "ambient": {"dark": 0.55, "tint": (1.0, 0.98, 0.95), "sound": "drip", "music": "cave_shallow"},
        "loot": [("torch", 2, 4), ("coal", 2, 5), ("copper_ore", 1, 3), ("rope", 1, 2)],
        "hazards": ["collapse"], "creatures": [("bat", 3), ("cave_rat", 2), ("cave_beetle", 2), ("echo_bat", 0.8)],
        "surface": {"rocky_mountains": 1.6, "snowy_mountains": 1.2, "red_canyon": 1.4},
    },
    "crystal": {
        "name": "Kristal Mağarası", "rare": False, "depths": {2: 0.8, 3: 1.0, 4: 1.0, 5: 1.6},
        "floor": CRYSTAL_FLOOR, "wall": CAVE_WALL, "biome": "crystal_caverns",
        "desc": "Duvarlarından kristaller fışkıran, kendi ışığıyla parlayan salonlar.",
        "ambient": {"dark": 0.3, "tint": (0.85, 0.95, 1.15), "sound": "crystal", "music": "cave_crystal"},
        "loot": [("crystal_shard", 2, 4), ("amethyst", 1, 2), ("crystal_ore", 1, 1), ("glow_mushroom", 1, 3)],
        "hazards": ["sharp_crystal"],
        "creatures": [("crystal_crawler", 2), ("crystal_snail", 3), ("glow_moth", 2), ("prism_wisp", 0.4)],
        "surface": {"starfall_fields": 2.0, "luminous_forest": 1.5},
    },
    "ice": {
        "name": "Buz Mağarası", "rare": False, "depths": {1: 0.6, 2: 1.0, 3: 1.0, 4: 0.6, 5: 0.5},
        "floor": ICE, "wall": CAVE_WALL, "biome": "frozen_caverns",
        "desc": "Kaygan buz zeminli, donmuş göllü, nefesinin buğulandığı soğuk geçitler.",
        "ambient": {"dark": 0.45, "tint": (0.9, 1.0, 1.15), "sound": "cave", "music": "cave_ice"},
        "loot": [("sapphire", 1, 1), ("silver_ore", 1, 3), ("warmth_potion", 1, 1), ("torch", 2, 3)],
        "hazards": ["cold", "slippery"], "creatures": [("ice_beetle", 3), ("frost_moth", 2), ("bat", 1)],
        "surface": {"snowy_forest": 4.0, "snowy_mountains": 4.0, "tundra": 4.0},
    },
    "mushroom": {
        "name": "Mantar Mağarası", "rare": False, "depths": {1: 0.5, 2: 1.2, 3: 1.0, 4: 0.7},
        "floor": MYCEL, "wall": CAVE_WALL, "biome": "mushroom_caverns",
        "desc": "Miselyum kaplı zemin, dev mantarlar ve havada süzülen ışıl sporlar.",
        "ambient": {"dark": 0.35, "tint": (1.05, 0.9, 1.1), "sound": "drip", "music": "cave_mushroom"},
        "loot": [("glow_mushroom", 2, 5), ("mushroom", 2, 4), ("antidote", 1, 1)],
        "hazards": ["spores"], "creatures": [("spore_toad", 2), ("spore_shambler", 1.2), ("glow_moth", 2),
                                             ("cave_rat", 1)],
        "surface": {"mushroom_forest": 3.0, "luminous_forest": 2.0, "deep_mire": 1.5},
    },
    "lake": {
        "name": "Yeraltı Gölü", "rare": False, "depths": {1: 2.0, 2: 2.0, 3: 1.5, 4: 1.0, 5: 0.4},
        "floor": CAVE_FLOOR, "wall": CAVE_WALL, "biome": None,
        "desc": "Karanlık, durgun sularla kaplı geniş göl salonları; kıyılarda balık ve semender.",
        "ambient": {"dark": 0.5, "tint": (0.9, 0.97, 1.1), "sound": "drip", "music": "cave_lake"},
        "loot": [("raw_fish", 1, 3), ("rope", 1, 2), ("silver_ore", 1, 2)],
        "hazards": ["flood", "deep_water"],
        "creatures": [("blind_salamander", 3), ("cave_crayfish", 3), ("cave_eel", 1), ("ghost_fish", 0.3)],
        "surface": {"swamp": 3.0, "deep_mire": 3.0, "waterfall_valley": 3.0, "coral_shores": 2.5},
    },
    "lava": {
        "name": "Lav Mağarası", "rare": False, "depths": {2: 0.4, 3: 1.5, 4: 1.5, 5: 2.0},
        "floor": BASALT, "wall": CAVE_WALL, "biome": None,
        "desc": "Kızıl ışıkla aydınlanan lav nehirleri. Kenarları volkanik taşla çevrilidir: siyah taşı görünce dur.",
        "ambient": {"dark": 0.2, "tint": (1.2, 0.9, 0.75), "sound": "fire", "music": "cave_lava"},
        "loot": [("obsidian", 2, 4), ("ruby", 1, 1), ("coal", 3, 6), ("cooling_potion", 1, 1)],
        "hazards": ["heat", "lava"],
        "creatures": [("lava_salamander", 2), ("lava_crab", 2), ("ember_lizard", 1.5), ("magma_slug", 1.0)],
        "surface": {"volcanic": 4.0, "ashlands": 4.0, "desert": 1.3, "red_canyon": 1.5},
    },
    "ruins": {
        "name": "Antik Kalıntı Mağarası", "rare": False, "depths": {1: 0.2, 2: 0.6, 3: 1.0, 4: 3.0, 5: 1.5},
        "floor": ANCIENT_FLOOR, "wall": ANCIENT_WALL, "biome": None,
        "desc": "Yarı gömülü sütunlar, yıkık duvarlar ve unutulmuş bir halkın taş döşemeleri.",
        "ambient": {"dark": 0.6, "tint": (1.05, 1.0, 0.88), "sound": "cave", "music": "cave_ancient"},
        "loot": [("ancient_coin", 2, 5), ("relic", 1, 1), ("recipe_scroll", 1, 1), ("gear", 1, 2)],
        "hazards": ["collapse", "traps"],
        "creatures": [("clockwork_beetle", 1.5), ("cave_spider", 1.5), ("ruin_sentinel", 0.5), ("bat", 1)],
        "surface": {"forgotten_ruins": 3.0, "ancient_forest": 2.0, "desert": 1.4},
    },
    "deep_dark": {
        "name": "Derin Karanlık Mağara", "rare": False, "depths": {3: 1.5, 4: 2.0, 5: 3.0},
        "floor": DEEP_FLOOR, "wall": CAVE_WALL, "biome": None,
        "desc": "Işığın neredeyse hiç ulaşmadığı, dar geçitli derinlikler. Meşalesiz girme.",
        "ambient": {"dark": 0.92, "tint": (0.75, 0.78, 0.95), "sound": "rumble", "music": "cave_deep"},
        "loot": [("diamond", 1, 1), ("amethyst", 1, 2), ("miner_lantern", 1, 1), ("ancient_coin", 2, 4)],
        "hazards": ["darkness", "gas"],
        "creatures": [("shadow_stalker", 1.2), ("cave_lurker", 1.0), ("echo_bat", 2), ("cave_spider", 1.5)],
        "surface": {},
    },
    # ---------------------------------------------------------- nadir özel mağaralar
    "geode": {
        "name": "Dev Jeot Odası", "rare": True, "depths": {2: 1.0, 3: 1.2, 4: 1.0},
        "floor": CRYSTAL_FLOOR, "wall": CAVE_WALL, "biome": None,
        "desc": "İçi baştan başa ametist kaplı, yumurta biçimli dev bir taş boşluğu.",
        "ambient": {"dark": 0.25, "tint": (1.05, 0.85, 1.2), "sound": "crystal", "music": "cave_crystal"},
        "loot": [("amethyst", 3, 6), ("crystal_shard", 2, 4), ("crystal_ore", 1, 1)],
        "hazards": ["sharp_crystal"], "creatures": [("crystal_snail", 3), ("prism_wisp", 1)],
        "surface": {},
    },
    "star_grotto": {
        "name": "Yıldız Mağarası", "rare": True, "depths": {4: 1.0, 5: 1.6},
        "floor": CRYSTAL_FLOOR, "wall": CAVE_WALL, "biome": None,
        "desc": "Tavanından yıldız taşı damarları sarkan, gece göğü gibi parıldayan bir mağara.",
        "ambient": {"dark": 0.3, "tint": (0.85, 0.85, 1.25), "sound": "crystal", "music": "cave_crystal"},
        "loot": [("starstone", 1, 1), ("meteor_fragment", 1, 2), ("sapphire", 1, 1)],
        "hazards": ["darkness"], "creatures": [("prism_wisp", 2), ("glow_moth", 2)],
        "surface": {"starfall_fields": 5.0},
    },
    "sunken_temple": {
        "name": "Batık Tapınak", "rare": True, "depths": {3: 1.0, 4: 1.4},
        "floor": ANCIENT_FLOOR, "wall": ANCIENT_WALL, "biome": None,
        "desc": "Bir yeraltı gölünün ortasında, taş bir yolla ulaşılan antik tapınak.",
        "ambient": {"dark": 0.55, "tint": (0.85, 1.0, 1.1), "sound": "drip", "music": "cave_ancient"},
        "loot": [("relic", 1, 1), ("ancient_coin", 4, 8), ("emerald", 1, 1), ("recipe_scroll", 1, 1)],
        "hazards": ["deep_water", "traps"], "creatures": [("ghost_fish", 1.5), ("cave_eel", 1.5),
                                                          ("ruin_sentinel", 0.6)],
        "surface": {"coral_shores": 3.0, "waterfall_valley": 2.0, "forgotten_ruins": 2.0},
    },
    "fossil_hall": {
        "name": "Fosil Galerisi", "rare": True, "depths": {1: 0.8, 2: 1.0, 3: 0.8},
        "floor": DIRT_FLOOR, "wall": CAVE_WALL, "biome": None,
        "desc": "Duvarlarında dev canlıların taşlaşmış kemikleri görülen eski bir galeri. Fırçayla kazı yap.",
        "ambient": {"dark": 0.6, "tint": (1.08, 1.0, 0.9), "sound": "cave", "music": "cave_ancient"},
        "loot": [("ancient_coin", 1, 3), ("relic", 1, 1), ("brush", 1, 1)],
        "hazards": ["collapse"], "creatures": [("cave_beetle", 3), ("cave_rat", 2), ("golden_beetle", 0.5)],
        "surface": {"desert": 2.0, "red_canyon": 2.0, "rocky_mountains": 1.4},
    },
}
COMMON = [k for k, v in CAVE_TYPES.items() if not v["rare"]]
RARE = [k for k, v in CAVE_TYPES.items() if v["rare"]]
BIOME_TO_TYPE = {v["biome"]: k for k, v in CAVE_TYPES.items() if v["biome"]}

# ------------------------------------------------------------------ tehlikeler (önce uyarı, sonra hafif etki)
# warn: uyarı mesajı · grace: uyarıdan sonra etki başlamadan önceki süre (sn) · protect: koruyan güçlendirme /
# eşya (biri yeter) · effect: oyuncu üzerindeki hafif etkiler (saniye başına ya da çarpan) · light: bu ışık
# yarıçapı (px) ve üstünde etki yoktur · existing: tehlike zaten underground_play.py'de uygulanıyor
HAZARDS = {
    "collapse": {"name": "Maden Çökmesi", "existing": True,
                 "warn": "Tavan çatırdıyor! Çatlak zeminden uzak dur."},
    "gas": {"name": "Gaz Cebi", "existing": True, "warn": "Zehirli gaz! Burada uzun kalma."},
    "flood": {"name": "Su Baskını", "existing": True, "warn": "Duvardan su sızıyor! Geri çekil."},
    "lava": {"name": "Lav", "existing": True, "warn": "İleride lav var. Siyah volkanik taşı geçme."},
    "heat": {"name": "Kavurucu Sıcak", "grace": 12.0, "protect": ("res_heat", "cooling_potion"),
             "warn": "Hava çok sıcak! Serinlik İksiri iç ya da çok oyalanma.",
             "effect": {"thirst_mult": 1.8, "stamina_mult": 0.85}},
    "cold": {"name": "Dondurucu Soğuk", "grace": 15.0, "protect": ("res_cold", "warmth_potion"),
             "warn": "Buz gibi bir soğuk var. Sıcaklık İksiri ya da kalın giysi işe yarar.",
             "effect": {"hunger_mult": 1.5, "temp": -8}},
    "spores": {"name": "Spor Bulutu", "grace": 10.0, "protect": ("res_poison", "antidote"),
               "warn": "Havada yoğun spor var; öksürüyorsun. Uzun kalırsan midene dokunabilir.",
               "effect": {"contamination": 0.25}},
    "darkness": {"name": "Zifiri Karanlık", "grace": 4.0, "light": 160.0, "protect": ("light", "vision_potion"),
                 "warn": "Göz gözü görmüyor. Meşaleni yak ya da fener kullan; karanlıkta yaratıklar cesurlaşır.",
                 "effect": {"vision_mult": 0.55, "creature_bold": 1.3}},
    "sharp_crystal": {"name": "Keskin Kristaller", "grace": 6.0, "protect": ("def",),
                      "warn": "Kristaller cam gibi keskin; koşarken dikkat et.",
                      "effect": {"run_bleed": 0.03}},
    "slippery": {"name": "Kaygan Buz", "existing": True, "warn": "Zemin buz tutmuş; kayabilirsin."},
    "deep_water": {"name": "Derin Su", "grace": 0.0, "warn": "Su derin; tekne olmadan geçemezsin.", "effect": {}},
    "traps": {"name": "Antik Tuzaklar", "grace": 3.0, "protect": ("def",),
              "warn": "Döşeme taşlarında oyuklar var; antik tuzaklara dikkat et.", "effect": {"trap_dmg": 4.0}},
}

DIRS8 = ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1))


# ================================================================== sınıflandırma
def region_of(tx, ty):
    return (tx // REGION, ty // REGION)


def _pick(weights, h):
    tot = sum(w for _, w in weights)
    if tot <= 0:
        return None
    r = h * tot
    for k, w in weights:
        r -= w
        if r <= 0:
            return k
    return weights[-1][0]


@functools.lru_cache(maxsize=8192)
def cave_type_at(seed, depth, rx, ry, surface_biome=None):
    """Bir mağara bölgesinin türü (deterministik). surface_biome: bölge merkezinin üstündeki yüzey biyomu."""
    depth = int(depth)
    if depth <= 0:
        return None
    if depth <= 2 and abs(rx) <= START_SAFE_R and abs(ry) <= START_SAFE_R:
        return "stone"                                      # başlangıç çevresi: sakin, öğretici mağara
    s = derive_seed(seed, "special-caves-%d" % depth)
    if hash2(s, rx, ry) < RARE_P:
        cands = [(k, CAVE_TYPES[k]["depths"].get(depth, 0.0) * CAVE_TYPES[k]["surface"].get(surface_biome, 1.0))
                 for k in RARE]
        k = _pick([c for c in cands if c[1] > 0], hash2(s + 1, rx, ry))
        if k:
            return k
    cands = [(k, CAVE_TYPES[k]["depths"].get(depth, 0.0) * CAVE_TYPES[k]["surface"].get(surface_biome, 1.0))
             for k in COMMON]
    return _pick([c for c in cands if c[1] > 0], hash2(s + 2, rx, ry)) or "stone"


def classify(seed, depth, tx, ty, layer_biome=None, surface_biome=None):
    """Bir karonun mağara türü. Mevcut mağara biyomu (Kristal/Donmuş/Mantar) varsa ona saygı gösterir; böylece
    underground.py'nin ürettiği biyomlarla çelişki olmaz."""
    if layer_biome in BIOME_TO_TYPE:
        return BIOME_TO_TYPE[layer_biome]
    rx, ry = region_of(tx, ty)
    return cave_type_at(seed, depth, rx, ry, surface_biome)


def info(ctype):
    return CAVE_TYPES[ctype]


def ambient(ctype):
    """Ortam verisi: karanlık, renk tonu, ses ve müzik parçası."""
    return dict(CAVE_TYPES.get(ctype, CAVE_TYPES["stone"])["ambient"])


# ================================================================== bölge yapıları
def _feat(kind, x, y, **kw):
    d = {"kind": kind, "x": int(x), "y": int(y)}
    d.update(kw)
    return d


@functools.lru_cache(maxsize=4096)
def _region_features(seed, depth, rx, ry, ctype):
    s = derive_seed(seed, "cave-feat-%d" % depth)
    x0, y0 = rx * REGION, ry * REGION
    out = []

    def pos(salt, margin):
        return (x0 + margin + int(hash2(s + salt, rx, ry) * (REGION - 2 * margin)),
                y0 + margin + int(hash2(s + salt + 1, rx, ry) * (REGION - 2 * margin)))

    def corridors(cx, cy, r, salt):
        """Odadan dışarı iki düz koridor: mevcut tünel ağına bağlanma olasılığını çok yükseltir."""
        dirs = ((1, 0), (-1, 0), (0, 1), (0, -1))
        a = dirs[int(hash2(s + salt, rx, ry) * 4) % 4]
        b = dirs[(dirs.index(a) + 1 + int(hash2(s + salt + 1, rx, ry) * 3)) % 4]
        w = 0 if ctype == "deep_dark" else 1                  # derin karanlıkta dar geçit (1 karo)
        for d in (a, b):
            out.append(_feat("corridor", cx, cy, dx=d[0], dy=d[1], length=r + 22, half=w))

    rare = CAVE_TYPES[ctype]["rare"]
    if ctype == "geode":
        cx, cy = pos(10, 16)
        out.append(_feat("geode", cx, cy, r=9))
        corridors(cx, cy, 9, 12)
    elif ctype == "star_grotto":
        cx, cy = pos(10, 16)
        out.append(_feat("great_hall", cx, cy, rx_=11, ry_=8, pillars=0.0))
        out.append(_feat("rare_room", cx, cy, r=4, ore="starstone"))
        corridors(cx, cy, 11, 12)
    elif ctype == "sunken_temple":
        cx, cy = pos(10, 18)
        out.append(_feat("temple_lake", cx, cy, r=13, w=7, h=5))
        corridors(cx, cy, 14, 12)
    elif ctype == "fossil_hall":
        cx, cy = pos(10, 14)
        out.append(_feat("great_hall", cx, cy, rx_=12, ry_=6, pillars=0.0))
        out.append(_feat("fossil_wall", cx, cy, rx_=12, ry_=6))
        corridors(cx, cy, 12, 12)
    if not rare:
        # geniş oda (büyük salon) — bölgelerin yarısında
        if hash2(s + 20, rx, ry) < 0.5:
            cx, cy = pos(21, 14)
            hx = 7 + int(hash2(s + 23, rx, ry) * 6)
            hy = 5 + int(hash2(s + 24, rx, ry) * 4)
            out.append(_feat("great_hall", cx, cy, rx_=hx, ry_=hy,
                             pillars=0.04 if ctype in ("stone", "ruins", "deep_dark") else 0.015))
            corridors(cx, cy, max(hx, hy), 25)
        # nadir kaynak odası — küçük, ore bakımından zengin
        if hash2(s + 30, rx, ry) < (0.12 + 0.04 * depth):
            cx, cy = pos(31, 10)
            out.append(_feat("rare_room", cx, cy, r=3, ore=_rare_ore(depth, ctype, hash2(s + 33, rx, ry))))
            corridors(cx, cy, 3, 34)
        # gizli alan — küçük, tek çatlak duvar girişli cep (katman 1-2; 3+ için underground gizli odaları var)
        if depth <= 2 and hash2(s + 40, rx, ry) < 0.22:
            cx, cy = pos(41, 8)
            out.append(_feat("hidden_stash", cx, cy, w=3, h=3))
        # antik yapı — kalıntı türünde ya da derinlerde
        if ctype == "ruins" or (depth >= 4 and hash2(s + 50, rx, ry) < 0.2):
            cx, cy = pos(51, 12)
            out.append(_feat("ancient_structure", cx, cy, w=6 + int(hash2(s + 53, rx, ry) * 4),
                             h=5 + int(hash2(s + 54, rx, ry) * 3)))
            corridors(cx, cy, 6, 55)
        # geniş yeraltı gölü — göl türünde
        if ctype == "lake":
            cx, cy = pos(61, 14)
            out.append(_feat("lake", cx, cy, r=6 + int(hash2(s + 63, rx, ry) * 5)))
        # lav nehri — lav türünde (kenarı volkanik taşla çevrili)
        if ctype == "lava":
            cx, cy = pos(71, 14)
            out.append(_feat("lava_pool", cx, cy, r=3 + int(hash2(s + 73, rx, ry) * 3)))
    return tuple(tuple(sorted(f.items())) for f in out)


def region_features(seed, depth, rx, ry, ctype=None):
    """Bölgenin yapı listesi: [{kind, x, y, ...}] (deterministik, önbellekli)."""
    if ctype is None:
        ctype = cave_type_at(seed, depth, rx, ry)
    return [dict(f) for f in _region_features(seed, int(depth), rx, ry, ctype)]


def _rare_ore(depth, ctype, h):
    by_type = {"crystal": ["crystal_ore", "amethyst"], "ice": ["sapphire", "silver_ore"],
               "lava": ["ruby", "obsidian"], "ruins": ["gold_ore", "emerald"], "deep_dark": ["diamond", "amethyst"],
               "lake": ["silver_ore", "emerald"], "mushroom": ["emerald", "amethyst"]}
    by_depth = {1: ["copper_ore", "tin_ore", "coal"], 2: ["iron_ore", "silver_ore"], 3: ["silver_ore", "gold_ore"],
                4: ["gold_ore", "emerald", "ruby"], 5: ["diamond", "sapphire"]}
    opts = by_type.get(ctype) if depth >= 3 else None
    opts = opts or by_depth.get(depth, ["iron_ore"])
    return opts[int(h * len(opts)) % len(opts)]


def _in_ellipse(tx, ty, cx, cy, a, b):
    return ((tx - cx) / float(a)) ** 2 + ((ty - cy) / float(b)) ** 2 <= 1.0


def feature_tile(f, tx, ty, seed=0):
    """Bir yapının bu karoya koyduğu karo ya da None."""
    k = f["kind"]
    x, y = f["x"], f["y"]
    if k == "corridor":
        L, half, dx, dy = f["length"], f["half"], f["dx"], f["dy"]
        if dx:
            a, b = (tx - x) * dx, ty - y
        else:
            a, b = (ty - y) * dy, tx - x
        if 0 <= a <= L and abs(b) <= half:
            return "floor"
        return None
    if k == "great_hall":
        if _in_ellipse(tx, ty, x, y, f["rx_"], f["ry_"]):
            if f.get("pillars") and hash2(seed + 911, tx, ty) < f["pillars"] and \
                    abs(tx - x) + abs(ty - y) > 3:
                return CAVE_WALL                             # kaya sütunu
            return "floor"
        return None
    if k == "rare_room":
        r = f["r"]
        if (tx - x) ** 2 + (ty - y) ** 2 <= r * r:
            return "floor"
        return None
    if k == "geode":
        r = f["r"]
        d2 = (tx - x) ** 2 + (ty - y) ** 2
        if d2 <= r * r:
            return CRYSTAL_FLOOR
        return None
    if k == "hidden_stash":
        w, h = f["w"], f["h"]
        if x - 1 <= tx <= x + w and y - 1 <= ty <= y + h:
            if tx in (x - 1, x + w) or ty in (y - 1, y + h):
                return SECRET_WALL if (tx, ty) == (x + w // 2, y - 1) else CAVE_WALL
            return DIRT_FLOOR
        return None
    if k == "ancient_structure":
        w, h = f["w"], f["h"]
        x0, y0 = x - w // 2, y - h // 2
        if x0 - 1 <= tx <= x0 + w and y0 - 1 <= ty <= y0 + h:
            edge = tx in (x0 - 1, x0 + w) or ty in (y0 - 1, y0 + h)
            if edge:
                door = (tx == x0 + w // 2 and ty in (y0 - 1, y0 + h)) or (ty == y0 + h // 2 and tx in (x0 - 1, x0 + w))
                broken = hash2(seed + 917, tx, ty) < 0.25          # yıkık duvar boşlukları
                return ANCIENT_FLOOR if (door or broken) else ANCIENT_WALL
            return ANCIENT_FLOOR
        return None
    if k == "lake":
        r = f["r"]
        d = math.hypot(tx - x, ty - y)
        if d <= r - 1.5:
            return DEEP if d <= r - 3.5 else WATER
        if d <= r + 1:
            return "floor"                                   # kıyı
        return None
    if k == "lava_pool":
        r = f["r"]
        d = math.hypot(tx - x, ty - y)
        if d <= r:
            return LAVA
        if d <= r + 2.2:
            return BASALT                                    # uyarı kenarı: lavın çevresinde en az 2 karo
        return None
    if k == "temple_lake":
        r, w, h = f["r"], f["w"], f["h"]
        x0, y0 = x - w // 2, y - h // 2
        if x0 <= tx < x0 + w and y0 <= ty < y0 + h:            # tapınak adası
            if tx in (x0, x0 + w - 1) and ty in (y0, y0 + h - 1):
                return ANCIENT_WALL                          # köşe sütunları
            return ANCIENT_FLOOR
        if abs(ty - y) <= 1 and x0 - r <= tx < x0:            # batıdan taş yol (2-3 karo genişliğinde)
            return ANCIENT_FLOOR
        d = math.hypot(tx - x, ty - y)
        if d <= r:
            return DEEP if d <= r - 2 else WATER
        if d <= r + 1.5:
            return "floor"
        return None
    if k == "fossil_wall":
        return None                                          # yalnızca nesne (fosil kazı noktaları) üretir
    return None


# ================================================================== karo ve nesne üretimi
def _type_floor(ctype, depth, base):
    fl = CAVE_TYPES[ctype]["floor"]
    if ctype == "stone":
        return base if base in FLOORS else (DIRT_FLOOR if depth == 1 else CAVE_FLOOR)
    if ctype == "deep_dark":
        return DEEP_FLOOR
    return fl


_FEAT_PRI = {"corridor": 1, "great_hall": 2, "lake": 3, "rare_room": 4, "lava_pool": 9, "geode": 6,
             "ancient_structure": 6, "temple_lake": 7, "hidden_stash": 8, "fossil_wall": 0}
LAVA_ZONE = 0.66              # lav gürültüsü bu eşiğin üstünde: "sıcak bölge" (volkanik taş kenarı)
LAVA_CORE = 0.74              # bu eşiğin üstünde ve çevresi tamamen sıcak bölgeyse: lav
WALKABLE = set(FLOORS) | {GAS_FLOOR, CRACKED}


def _bbox(f):
    k, x, y = f["kind"], f["x"], f["y"]
    if k == "corridor":
        L, h, dx, dy = f["length"], f["half"], f["dx"], f["dy"]
        xs = (x, x + dx * L) if dx else (x - h, x + h)
        ys = (y, y + dy * L) if dy else (y - h, y + h)
        return min(xs), min(ys), max(xs), max(ys)
    if k in ("great_hall", "fossil_wall"):
        return x - f["rx_"], y - f["ry_"], x + f["rx_"], y + f["ry_"]
    if k in ("geode", "rare_room"):
        return x - f["r"], y - f["r"], x + f["r"], y + f["r"]
    if k == "lake":
        return x - f["r"] - 1, y - f["r"] - 1, x + f["r"] + 1, y + f["r"] + 1
    if k == "lava_pool":
        return x - f["r"] - 3, y - f["r"] - 3, x + f["r"] + 3, y + f["r"] + 3
    if k == "temple_lake":
        return x - f["r"] - 2, y - f["r"] - 2, x + f["r"] + 2, y + f["r"] + 2
    if k == "hidden_stash":
        return x - 1, y - 1, x + f["w"], y + f["h"]
    if k == "ancient_structure":
        x0, y0 = x - f["w"] // 2, y - f["h"] // 2
        return x0 - 1, y0 - 1, x0 + f["w"], y0 + f["h"]
    return x, y, x, y


_NEAR = {}


def _features_near(seed, depth, rx, ry, region_type):
    """Bu bölgeye taşabilecek bütün yapılar (3x3 bölge), sınır kutularıyla: [(x0, y0, x1, y1, öncelik, f, tür)]."""
    key = (seed, depth, rx, ry, region_type)
    hit = _NEAR.get(key)
    if hit is not None:
        return hit
    if len(_NEAR) > 2048:
        _NEAR.clear()
    types = tuple(region_type(rx + ox, ry + oy) for oy in (-1, 0, 1) for ox in (-1, 0, 1))
    out = []
    gx0, gy0, gx1, gy1 = rx * REGION, ry * REGION, rx * REGION + REGION - 1, ry * REGION + REGION - 1
    i = 0
    for oy in (-1, 0, 1):
        for ox in (-1, 0, 1):
            nt = types[i]
            i += 1
            for ft in _region_features(seed, depth, rx + ox, ry + oy, nt):
                f = dict(ft)
                if f["kind"] == "fossil_wall":
                    continue
                b = _bbox(f)
                if b[2] < gx0 or b[0] > gx1 or b[3] < gy0 or b[1] > gy1:
                    continue
                out.append((b[0], b[1], b[2], b[3], _FEAT_PRI[f["kind"]], f, nt))
    out.sort(key=lambda r: -r[4])
    out = tuple(out)
    _NEAR[key] = out
    return out


@functools.lru_cache(maxsize=64)
def default_region_type(seed, depth):
    """Yüzey biyomu bilinmediğinde kullanılan bölge türü fonksiyonu (aynı nesne döner: önbellek anahtarı)."""
    return lambda rx, ry: cave_type_at(seed, depth, rx, ry, None)


def _lava_noise(seed, depth, tx, ty):
    return fbm(derive_seed(seed, "lava-river-%d" % depth), tx, ty, 18.0, 2)


def _lava_river(seed, depth, tx, ty):
    """Lav nehri karosu mu? Yalnızca çevresindeki 8 karonun hepsi sıcak bölgedeyse ve bölge sınırına değmiyorsa:
    böylece her lav karosunun çevresi lav ya da volkanik taştır (uyarısız lav yok)."""
    if not (1 <= tx % REGION <= REGION - 2 and 1 <= ty % REGION <= REGION - 2):
        return False
    if _lava_noise(seed, depth, tx, ty) <= LAVA_CORE:
        return False
    for dx, dy in DIRS8:
        if _lava_noise(seed, depth, tx + dx, ty + dy) < LAVA_ZONE:
            return False
    return True


def override_tile(seed, depth, tx, ty, base, ctype=None, region_type=None, neighbor_base=None, ctype_at=None):
    """Mevcut üretilmiş karoyu (base) mağara türüne göre dönüştürür. Dönüş: yeni karo (base de olabilir).

    ctype: bu karonun türü (classify ile; mevcut biyom varsa ona uyar) · region_type(rx, ry): bölge türü fonksiyonu
    (yapılar bununla hesaplanır; komşu bölgelerden bakıldığında da aynı sonucu vermesi için) · neighbor_base(x, y):
    komşu karonun ham üretimi (mevcut lav havuzlarına kenar eklemek için; verilmezse kenarsız lav taşa döner) ·
    ctype_at(x, y): komşu karonun türü (verilmezse ctype kullanılır).
    Kurallar: gizli oda / maden koridoru karolarına dokunulmaz (kanca bunları önce eler); başlangıç bölgesi sakin."""
    depth = int(depth)
    if depth <= 0:
        return base
    region_type = region_type or default_region_type(seed, depth)
    rx, ry = region_of(tx, ty)
    if ctype is None:
        ctype = region_type(rx, ry)
    t = _override_core(seed, depth, tx, ty, base, ctype, region_type)
    if t == LAVA:
        if base == LAVA and not (region_type(rx, ry) == "lava" and _lava_river(seed, depth, tx, ty)):
            # mevcut (underground.py) lav havuzu: kenar karosuysa volkanik taşa dönüşür
            if neighbor_base is None:
                return BASALT
            for dx, dy in DIRS8:
                nx, ny = tx + dx, ty + dy
                nb = neighbor_base(nx, ny)
                nc = ctype_at(nx, ny) if ctype_at else ctype
                nf = _override_core(seed, depth, nx, ny, nb, nc, region_type)
                if nf in WALKABLE and nf != BASALT:
                    return BASALT
    return t


def _override_core(seed, depth, tx, ty, base, ctype, region_type):
    rx, ry = region_of(tx, ty)
    lava_region = region_type(rx, ry) == "lava"
    hit = None
    for x0, y0, x1, y1, pri, f, nt in _features_near(seed, depth, rx, ry, region_type):
        if tx < x0 or tx > x1 or ty < y0 or ty > y1:
            continue
        t = feature_tile(f, tx, ty, seed)
        if t is not None:
            hit = (pri, t, nt)
            break                                           # öncelik sırasına göre dizili
    if hit is not None:
        t = hit[1]
        if t == "floor":
            if base in (WATER, DEEP) and hit[0] <= _FEAT_PRI["corridor"]:
                return base                                 # koridor gölü doldurmaz
            t = _type_floor(hit[2], depth, base)
        if lava_region and t in WALKABLE and _lava_noise(seed, depth, tx, ty) >= LAVA_ZONE:
            return BASALT
        return t
    if base in (CAVE_WALL, ANCIENT_WALL, SECRET_WALL, RUBBLE):
        return base
    if lava_region:                                         # lav nehirleri bölge türüne bağlı (biyomdan bağımsız)
        if _lava_river(seed, depth, tx, ty):
            return LAVA
        if _lava_noise(seed, depth, tx, ty) >= LAVA_ZONE:
            return BASALT                                   # lavın uyarı kenarı (sıcak bölge)
    # --- türe özgü dönüşümler (yalnızca zemin/su karoları)
    if ctype == "lava":
        if base in (GAS_FLOOR, WATER, DEEP):
            return BASALT                                   # gaz + lav birlikte haksız; göl yatağı buharlaşmış
        if base == LAVA:
            return LAVA
        return BASALT if fbm(derive_seed(seed, "lava-floor"), tx, ty, 9.0, 2) > 0.45 else base
    if base == LAVA:
        return LAVA                                         # kenar denetimi override_tile'da
    if ctype == "ice":
        if base in (WATER, DEEP, GAS_FLOOR):
            return ICE                                      # donmuş göl; soğukta gaz cebi yok
        return ICE if base in FLOORS and fbm(derive_seed(seed, "ice-floor"), tx, ty, 12.0, 2) > 0.38 else base
    if ctype in ("crystal", "geode", "star_grotto"):
        return CRYSTAL_FLOOR if base in FLOORS else base
    if ctype == "mushroom":
        return MYCEL if base in FLOORS else base
    if ctype == "lake":
        if base in FLOORS and fbm(derive_seed(seed, "lake-extra-%d" % depth), tx, ty, 20.0, 2) < 0.34:
            return WATER
        return base
    if ctype in ("ruins", "sunken_temple"):
        if base in FLOORS:
            return ANCIENT_FLOOR if fbm(derive_seed(seed, "ruin-floor"), tx, ty, 10.0, 2) > 0.42 else base
        return base
    if ctype == "deep_dark":
        return DEEP_FLOOR if base in FLOORS else base
    if ctype == "fossil_hall":
        return DIRT_FLOOR if base in FLOORS else base
    return base


def override_object(seed, depth, tx, ty, tile, ctype=None, region_type=None):
    """Bu karoya mağara türünün koyduğu nesne türü ya da None (mevcut üretim nesnesi korunur)."""
    depth = int(depth)
    if depth <= 0 or tile in (CAVE_WALL, ANCIENT_WALL, SECRET_WALL, WATER, DEEP, LAVA, RUBBLE):
        return None
    region_type = region_type or default_region_type(seed, depth)
    rx, ry = region_of(tx, ty)
    if ctype is None:
        ctype = region_type(rx, ry)
    for f in region_features(seed, depth, rx, ry, region_type(rx, ry)):
        k, x, y = f["kind"], f["x"], f["y"]
        if k == "rare_room":
            if (tx, ty) == (x, y):
                return "old_chest"
            if (tx - x) ** 2 + (ty - y) ** 2 <= f["r"] ** 2 and hash2(seed + 931, tx, ty) < 0.45:
                return "ore_" + f["ore"]
        elif k == "geode":
            d2 = (tx - x) ** 2 + (ty - y) ** 2
            if (tx, ty) == (x, y):
                return "old_chest"
            if (f["r"] - 2) ** 2 <= d2 <= f["r"] ** 2 and hash2(seed + 933, tx, ty) < 0.5:
                return "ore_amethyst"
            if d2 < (f["r"] - 2) ** 2 and hash2(seed + 934, tx, ty) < 0.06:
                return "crystal_cluster"
        elif k == "hidden_stash":
            if (tx, ty) == (x + f["w"] // 2, y + f["h"] // 2):
                return "old_chest"
        elif k == "ancient_structure":
            if (tx, ty) == (x, y):
                return "old_chest"
            if (tx, ty) == (x + 1, y) and hash2(seed + 935, x, y) < 0.6:
                return "artifact_pile"
            w, h = f["w"], f["h"]
            if (tx, ty) in ((x - w // 2 + 1, y - h // 2 + 1), (x + (w - 1) // 2 - 1, y + (h - 1) // 2 - 1)):
                return "ancient_pillar"
        elif k == "temple_lake":
            if (tx, ty) == (x, y):
                return "old_chest"
            if (tx, ty) == (x + 1, y):
                return "artifact_pile"
        elif k == "fossil_wall":
            if tile in (DIRT_FLOOR, CAVE_FLOOR) and _in_ellipse(tx, ty, x, y, f["rx_"], f["ry_"]) and \
                    not _in_ellipse(tx, ty, x, y, f["rx_"] - 1.5, f["ry_"] - 1.5) and hash2(seed + 937, tx, ty) < 0.12:
                return "artifact_pile"                       # fosil kazı noktası (mevcut eser yığını)
        elif k == "great_hall" and ctype == "star_grotto":
            if _in_ellipse(tx, ty, x, y, f["rx_"], f["ry_"]) and hash2(seed + 939, tx, ty) < 0.025:
                return "ore_starstone"
    # türe özgü süs/kaynak nesneleri (seyrek)
    h = hash2(derive_seed(seed, "cave-obj-%d" % depth), tx, ty)
    acc = 0.0
    for kind, p in DECO.get(ctype, ()):
        acc += p
        if h < acc:
            return kind
    return None


DECO = {"crystal": (("crystal_cluster", 0.02),), "ice": (("ice_pillar", 0.02), ("ice_crystal", 0.01)),
        "lava": (("obsidian_rock", 0.015),), "ruins": (("ancient_pillar", 0.012), ("ruin_statue", 0.003)),
        "mushroom": (("giant_mushroom", 0.02), ("glow_mushroom", 0.03)), "deep_dark": (("stalagmite", 0.03),),
        "star_grotto": (("crystal_cluster", 0.03),), "stone": (("stalagmite", 0.02),),
        "sunken_temple": (("ancient_pillar", 0.008),), "fossil_hall": (("stalagmite", 0.01),)}


def loot_for(ctype, depth, rng, rolls=4):
    """Sandık içeriği: katmanın mevcut ganimet tablosu (underground.LOOT) + mağara türünün tablosu."""
    from .underground import LOOT, MAX_DEPTH
    table = list(LOOT[max(1, min(MAX_DEPTH, int(depth)))]) + list(CAVE_TYPES[ctype]["loot"]) * 2
    out = {}
    for _ in range(rolls):
        item, lo, hi = table[rng.randrange(len(table))]
        out[item] = out.get(item, 0) + rng.randint(lo, hi)
    return out


def creatures_for(ctype):
    return list(CAVE_TYPES[ctype]["creatures"])


def danger(ctype, depth):
    """1-5 arası tehlike puanı (harita ve uyarılar için)."""
    base = {"stone": 0, "crystal": 1, "ice": 1, "mushroom": 1, "lake": 1, "lava": 2, "ruins": 1, "deep_dark": 2,
            "geode": 0, "star_grotto": 1, "sunken_temple": 2, "fossil_hall": 0}[ctype]
    return max(1, min(5, base + (int(depth) + 1) // 2))


# ================================================================== tehlike izleyici
class HazardTracker:
    """Oyuncu başına tehlike durumu: önce uyarı verir, bekleme süresi dolduktan sonra hafif etki uygular.
    Etkiler hiçbir zaman tek başına ölümcül değildir (çarpanlar ve küçük değerler); koruma varsa etki yoktur."""

    def __init__(self, data=None):
        data = data or {}
        self.timers = {k: float(v) for k, v in (data.get("timers") or {}).items() if k in HAZARDS}
        self.warned = set(k for k in (data.get("warned") or []) if k in HAZARDS)

    def tick(self, dt, ctype, protections=(), light_radius=0.0):
        """dt sn; protections: oyuncunun etkin güçlendirme/eşya anahtarları; light_radius: taşıdığı ışık (px).
        Dönüş: {"warn": [mesajlar], "effects": {anahtar: değer}, "active": [tehlike kimlikleri]}"""
        out = {"warn": [], "effects": {}, "active": []}
        if ctype not in CAVE_TYPES:
            self.timers.clear()
            self.warned.clear()
            return out
        prot = set(protections)
        present = [h for h in CAVE_TYPES[ctype]["hazards"] if not HAZARDS[h].get("existing")]
        for hz in list(self.timers):
            if hz not in present:
                del self.timers[hz]
                self.warned.discard(hz)
        for hz in present:
            hd = HAZARDS[hz]
            if any(p in prot for p in hd.get("protect", ())):
                self.timers.pop(hz, None)
                continue
            if hd.get("light") is not None and light_radius >= hd["light"]:
                self.timers.pop(hz, None)
                continue
            if hz not in self.warned:
                self.warned.add(hz)
                out["warn"].append(hd["warn"])
            t = self.timers.get(hz, 0.0) + dt
            self.timers[hz] = t
            if t >= hd.get("grace", 0.0):
                out["active"].append(hz)
                for k, v in hd.get("effect", {}).items():
                    if k.endswith("_mult"):
                        out["effects"][k] = out["effects"].get(k, 1.0) * v
                    else:
                        out["effects"][k] = out["effects"].get(k, 0.0) + v
        return out

    def dump(self):
        return {"timers": {k: round(v, 2) for k, v in self.timers.items()}, "warned": sorted(self.warned)}

    @classmethod
    def load(cls, data):
        return cls(data)


# ================================================================== keşif atlası (kalıcı)
class CaveAtlas:
    """Keşfedilen mağara bölgeleri ve yapıları. Değişen karolar World kaydında tutulur; burada yalnızca
    'hangi tür mağarayı nerede buldum' bilgisi saklanır (harita, başarım ve istatistik için)."""

    def __init__(self, data=None):
        data = data or {}
        self.regions = {}
        for row in data.get("regions", []):
            try:
                d, rx, ry, t = int(row[0]), int(row[1]), int(row[2]), str(row[3])
            except (TypeError, ValueError, IndexError):
                continue
            if t in CAVE_TYPES:
                self.regions[(d, rx, ry)] = t
        self.features = {tuple(x) for x in data.get("features", []) if isinstance(x, (list, tuple)) and len(x) == 4}

    def visit(self, seed, depth, tx, ty, layer_biome=None, surface_biome=None):
        """Oyuncunun bulunduğu bölgeyi kaydeder. Yeni bir tür ilk kez bulunduysa türü döndürür, yoksa None."""
        if depth <= 0:
            return None
        rx, ry = region_of(tx, ty)
        key = (int(depth), rx, ry)
        if key in self.regions:
            return None
        t = classify(seed, depth, tx, ty, layer_biome, surface_biome)
        first = t not in self.types_found()
        self.regions[key] = t
        return t if first else None

    def note_feature(self, depth, kind, x, y):
        k = (int(depth), str(kind), int(x), int(y))
        if k in self.features:
            return False
        self.features.add(k)
        return True

    def types_found(self):
        return set(self.regions.values())

    def rare_found(self):
        return sorted(t for t in self.types_found() if CAVE_TYPES[t]["rare"])

    def dump(self):
        return {"regions": [[d, rx, ry, t] for (d, rx, ry), t in sorted(self.regions.items())],
                "features": [list(f) for f in sorted(self.features)]}

    @classmethod
    def load(cls, data):
        return cls(data)


# ================================================================== CaveLayer karışımı (kanca)
class SpecialCaveMixin:
    """CaveLayer'ın önüne eklenince üretimi özel mağaralarla genişletir:
        class CaveLayer(SpecialCaveMixin, World)
    Kurallar yalnızca yeni (henüz keşfedilmemiş) chunk'larda uygulanır: self.special_old içindeki chunk'lar
    eski kurallarla üretilmeye devam eder (kayıt uyumluluğu; bkz. docs/V1035_HOOKS_v100.md)."""

    def special_ok(self, tx, ty):
        if getattr(self, "depth", 0) <= 0:
            return False
        if hasattr(self, "new_gen") and not self.new_gen(tx, ty):
            return False
        return (tx >> 4, ty >> 4) not in getattr(self, "special_old", ())

    def region_type(self, rx, ry):
        """Bölge türü: yüzey biyomu (bölge merkezinde) ağırlıkları etkiler. Önbellekli."""
        cache = self.__dict__.setdefault("_sc_rtype", {})
        k = (rx, ry)
        t = cache.get(k)
        if t is None:
            if len(cache) > 4096:
                cache.clear()
            surf = getattr(self, "surface", None)
            sb = None
            if surf is not None:
                sb = surf.biome_at(rx * REGION + REGION // 2, ry * REGION + REGION // 2)
            t = cache[k] = cave_type_at(self.seed, self.depth, rx, ry, sb)
        return t

    def cave_type(self, tx, ty):
        """Karonun mağara türü: mevcut mağara biyomu (Kristal/Donmuş/Mantar) önceliklidir."""
        lb = super().biome_at(tx, ty)
        if lb in BIOME_TO_TYPE:
            return BIOME_TO_TYPE[lb]
        return self.region_type(*region_of(tx, ty))

    def gen_tile(self, tx, ty):
        base = super().gen_tile(tx, ty)
        if not self.special_ok(tx, ty):
            return base
        if getattr(self, "_secret_room", None) and self._secret_room(tx, ty)[0] is not None:
            return base                                       # mevcut gizli odalar korunur
        if getattr(self, "mine_at", None) and self.mine_at(tx, ty):
            return base                                       # terk edilmiş maden koridorları korunur
        sup = super()
        return override_tile(self.seed, self.depth, tx, ty, base, self.cave_type(tx, ty), self.region_type,
                             neighbor_base=lambda x, y: sup.gen_tile(x, y), ctype_at=self.cave_type)

    def gen_object_kind(self, tx, ty, tile):
        existing = super().gen_object_kind(tx, ty, tile)
        if not self.special_ok(tx, ty):
            return existing
        if existing in ("cave_hole", "old_chest", "golem_altar", "spider_nest", "artifact_pile", "rail",
                        "rail_stop", "mine_support"):
            return existing                                   # geçitler ve boss/maden nesneleri önceliklidir
        k = override_object(self.seed, self.depth, tx, ty, tile, self.cave_type(tx, ty), self.region_type)
        return k if k is not None else existing
