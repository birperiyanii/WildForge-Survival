"""Yeşil Orman dünyası: deterministik karo üretimi + dünya nesneleri.

Tasarım notu (v0.1.0 hazırlığı):
- Her karo ve her doğal nesne yalnızca (seed, tx, ty) ile hesaplanır. Bu yüzden
  ileride chunk chunk üretmek için aynı fonksiyonlar kullanılabilir.
- Kayıtta doğal nesnelerin tamamı değil, yalnızca oyuncunun değiştirdikleri
  (modified) ve yerleştirdiği yapılar (placed) saklanır.
"""

import math
import zlib

from .config import TILE, WORLD_W, WORLD_H, CHUNK

from .biomes import (DEEP, WATER, SAND, GRASS, FOREST, ROCKY, MOUNTAIN, MEADOW, LEAVES, MOSS, SNOW, ICE, DUNE, DRY, MUD, MARSH, JUNGLE, CLIFF, PEAK, ASH, LAVA, BASALT, MYCEL, BLOCKING, BIOMES, BIOME_REV, START_CALM_R, classify, realized, flora_pick)
from .biomes import LAND_WALK as _LW, DIRT_FLOOR, ANCIENT_FLOOR  # noqa: E402
from .biomes import POISON, BASALT_PATH, CRATER_RIM, CRACKED, RARE_PLANTS, RARE_CELL  # noqa: E402  v1.0.0.3.6
from .biomes import MANA_POOL, ENERGY_POOL, SATIETY_POOL, SHADOW_POOL, VITAL_POOL  # noqa: E402  v1.0.0.3.6 renkli göletler
from .nature import NATURE, TREE_KINDS
from . import equipment as _equipment     # v0.3.0 eşya/tarif verisini kaydeder

# v0.2.0: biyoma göre mağara girişi olasılığı (hücre başına) ve görünümü
ENTRANCE_P = {"green_forest": 0.22, "meadow": 0.12, "dense_forest": 0.3, "autumn_forest": 0.25, "desert": 0.35,
              "snowy_forest": 0.25, "snowy_mountains": 0.6, "swamp": 0.3, "rocky_mountains": 0.65,
              "tropical_forest": 0.28, "volcanic": 0.55, "mushroom_forest": 0.45,
              # v0.5.1 (rev 9)
              "savanna": 0.2, "tundra": 0.3, "ancient_forest": 0.35, "luminous_forest": 0.4, "ashlands": 0.5,
              "blossom_valley": 0.1, "red_canyon": 0.6, "coral_shores": 0.15, "deep_mire": 0.3,
              "forgotten_ruins": 0.5, "waterfall_valley": 0.45, "starfall_fields": 0.25}
ENTRANCE_STYLE = {"desert": "sand", "snowy_forest": "snow", "snowy_mountains": "snow", "swamp": "swamp",
                  "volcanic": "volcanic", "mushroom_forest": "mushroom", "dense_forest": "forest",
                  "green_forest": "forest", "autumn_forest": "forest", "tropical_forest": "forest", "meadow": "forest",
                  "savanna": "sand", "tundra": "snow", "ancient_forest": "forest", "luminous_forest": "mushroom",
                  "ashlands": "volcanic", "blossom_valley": "forest", "red_canyon": "sand", "coral_shores": "sand",
                  "deep_mire": "swamp", "forgotten_ruins": "forest", "waterfall_valley": "forest",
                  "starfall_fields": "forest"}

# v1.0.0.3.8 (kullanıcı): mağara/maden girişleri ve büyük cevherler 2×2 karo kaplar. Nesne sahibinin karosu sağ alttadır;
# kapladığı öbür karolar solu, üstü ve sol üstüdür (çizim orada ortalanır). obj_at bu karolarda da sahibini döndürür.
BIG_KINDS = frozenset(("cave_entrance", "mine_entrance"))
MINE_BIOMES = ("rocky_mountains", "snowy_mountains")      # maden girişi doğal olarak bu dağlarda çıkar
ORE_LIKE = frozenset(["coal_rock", "silver_rock"])        # cevher kayaları (yüzey)
BIG_ORE_P = 1.0 / 6.0                                     # büyük cevher küçüklerden 5 kat seyrek


def ore_base(biome):
    """Cevher kayasının dibi: bulunduğu yüzey biyomuna en yakın taban (taş, orman, mantar, kum, kar, bataklık,
    volkan)."""
    st = ENTRANCE_STYLE.get(biome)
    return st if st in ("forest", "mushroom", "sand", "snow", "swamp", "volcanic") else "stone"


def is_big(o):
    """2×2 karo kaplayan nesne (mağara ve maden girişi). Büyük cevher Büyük kaya gibi tek karodur (kullanıcı)."""
    return o is not None and o["kind"] in BIG_KINDS
ENTRANCE_TILES = {GRASS, FOREST, ROCKY, MEADOW, LEAVES, MOSS, SNOW, DUNE, SAND, DRY, MUD, JUNGLE, ASH, BASALT, MYCEL}

BUSH_KINDS = {"bush"} | {k for k, v in NATURE.items() if v["type"] == "bush"}
GLOW_KINDS = {k for k, v in NATURE.items() if v.get("light")}

BLOCKING_TILES = set(BLOCKING)
_LIQ = {DEEP, WATER, MARSH, LAVA, POISON, MANA_POOL, ENERGY_POOL, SATIETY_POOL, SHADOW_POOL, VITAL_POOL}        # v1.0.0.3.6: oyuncunun girebildiği sıvılar
WATER_TILES = {DEEP, WATER, MARSH}     # içilebilir su (bataklık kirli). v1.0.0.3.6: buzdan doğrudan içilmez, kırılıp eritilir
NEAR_WATER_TILES = {DEEP, WATER, MARSH, ICE}   # yerleşim/site seçimi için su yakınlığı

# Nesne özellikleri: hp, engel olup olmadığı, etkileşim türü
OBJ_SPECS = {
    "tree":       {"hp": 6, "block": True},
    "stump":      {"hp": 2, "block": False},
    "rock":       {"hp": 9, "block": True},
    "boulder":    {"hp": 16, "block": True},
    "pebble":     {"hp": 1, "block": False},
    "bush":       {"hp": 1, "block": False},
    "tall_grass": {"hp": 1, "block": False},
    "mushroom":   {"hp": 1, "block": False},
    "campfire":   {"hp": 10, "block": True},
    "wood_floor": {"hp": 10, "block": False, "floor": True},
    "wood_wall":  {"hp": 20, "block": True},
    "wood_door":  {"hp": 15, "block": True},
    "chest":      {"hp": 10, "block": True},
    "workbench":  {"hp": 15, "block": True},
    "wood_roof":  {"hp": 10, "block": False, "roof": True},
    "bed":        {"hp": 10, "block": True},
    "table":      {"hp": 10, "block": True},
    "chair":      {"hp": 8, "block": False},
    "shelf":      {"hp": 10, "block": True},
    "lamp":       {"hp": 8, "block": True},
    "rail":       {"hp": 6, "block": False, "floor": True},
    "minecart":   {"hp": 10, "block": False},
    "rail_stop":  {"hp": 8, "block": False},
    # v0.3.0 mekanik
    "spike_trap": {"hp": 8, "block": False},
    "bear_trap":  {"hp": 8, "block": False},
    "pressure_plate": {"hp": 6, "block": False},
    "mech_door":  {"hp": 30, "block": True},
}
for _sid in _equipment.STATION_DEFS:
    OBJ_SPECS.setdefault(_sid, {"hp": 15, "block": True})
# v0.4.0: ağıl/çiftlik altyapısı ve köy yapıları
OBJ_SPECS.update({"wood_fence": {"hp": 14, "block": True}, "feeder": {"hp": 12, "block": True},
                  "water_trough": {"hp": 12, "block": True}, "pet_bed": {"hp": 8, "block": False}})
for _vk in ("v_house", "v_barn", "v_tower", "v_well", "v_oasis_well", "v_stall", "v_board", "v_fire", "v_totem",
            "v_brazier", "v_glowtotem", "v_station", "v_fence", "v_lamp", "v_banner", "v_block"):
    OBJ_SPECS[_vk] = {"hp": 999, "block": True}
OBJ_SPECS["v_crop"] = {"hp": 999, "block": False}
OBJ_SPECS["tnt"] = {"hp": 4, "block": True}         # v1.0.0.3.4
# v0.5.0: tarla, kazı alanı, mutfak, sergi, dekor, kamp, su araçları, meteor
OBJ_SPECS.update({
    "farmland": {"hp": 4, "block": False, "floor": True}, "rug": {"hp": 4, "block": False, "floor": True},
    "dig_site": {"hp": 999, "block": False}, "meteor_rock": {"hp": 14, "block": True},
    "cooking_pot": {"hp": 10, "block": True}, "stove": {"hp": 14, "block": True}, "oven": {"hp": 16, "block": True},
    "ember_grill": {"hp": 16, "block": True}, "display_case": {"hp": 10, "block": True},
    "display_shelf": {"hp": 8, "block": True}, "aquarium": {"hp": 10, "block": True},
    "pedestal": {"hp": 12, "block": True}, "flower_pot": {"hp": 4, "block": True},
    "painting": {"hp": 4, "block": False}, "tent": {"hp": 10, "block": False}, "bedroll": {"hp": 4, "block": False},
    "camp_flag": {"hp": 4, "block": False}, "raft": {"hp": 999, "block": False}, "boat": {"hp": 999, "block": False},
    "elevator": {"hp": 20, "block": True},              # v0.5.1 asansör
})
V050_STRUCTS = {"elevator", "farmland", "rug", "cooking_pot", "stove", "oven", "ember_grill", "display_case", "display_shelf",
                "aquarium", "pedestal", "flower_pot", "painting", "tent", "bedroll", "camp_flag"}
for _k, _n in NATURE.items():
    OBJ_SPECS.setdefault(_k, {"hp": _n["hp"], "block": _n.get("block", False)})
STRUCTURES = {"campfire", "wood_floor", "wood_wall", "wood_door", "chest", "workbench",
              "wood_roof", "bed", "table", "chair", "shelf", "lamp", "rail", "minecart", "rail_stop",
              "spike_trap", "bear_trap", "pressure_plate", "mech_door",
              "wood_fence", "feeder", "water_trough", "pet_bed", "tnt"} | set(_equipment.STATION_DEFS) | V050_STRUCTS
ROTATABLE = {"wood_wall", "wood_door", "bed"}
# v1.0.0.3.4: mobilyalar da döndürülebilir (yönü değişir, ayna görünüm)
FLIP_ROTATABLE = {"table", "chair", "shelf", "chest", "workbench", "feeder", "water_trough", "pet_bed", "lamp"}
ROTATABLE |= FLIP_ROTATABLE
STORAGE = {"chest": 24, "shelf": 4}      # 1.0.0.4.3 (kullanıcı): sandık 4 sütun x 6 satır
LAMP_LIGHT = 170.0

# Yenilenme süreleri (sn, oyun süresi). Büyük kayalar yenilenmez.
REGROW = {"tree": 600.0, "bush": 240.0, "bush_bare": 360.0,
          "tall_grass": 300.0, "mushroom": 420.0, "pebble": 600.0}
for _k, _n in NATURE.items():
    if _n.get("regrow"):
        REGROW.setdefault(_k, _n["regrow"])
MAX_DROPS = 1000


def derive_seed(seed, name):
    """Ana seed'den bağımsız alt seed'ler (arazi, nem, nesne...)."""
    return zlib.crc32(("%d:%s" % (seed, name)).encode()) & 0x7FFFFFFF


def hash2(seed, x, y):
    h = (x * 374761393 + y * 668265263 + seed * 2246822519) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    h ^= h >> 16
    return h / 4294967295.0


def value_noise(seed, x, y):
    x0 = math.floor(x)
    y0 = math.floor(y)
    fx = x - x0
    fy = y - y0
    sx = fx * fx * (3 - 2 * fx)
    sy = fy * fy * (3 - 2 * fy)
    a = hash2(seed, x0, y0)
    b = hash2(seed, x0 + 1, y0)
    c = hash2(seed, x0, y0 + 1)
    d = hash2(seed, x0 + 1, y0 + 1)
    top = a + (b - a) * sx
    bot = c + (d - c) * sx
    return top + (bot - top) * sy


def fbm(seed, x, y, scale, octaves=4):
    total = 0.0
    amp = 1.0
    norm = 0.0
    freq = 1.0 / scale
    for i in range(octaves):
        total += value_noise(seed + i * 1013, x * freq, y * freq) * amp
        norm += amp
        amp *= 0.5
        freq *= 2.0
    return total / norm


from .villages import chunk_villages, village_tile_info, make_objects  # noqa: E402


ON_CHUNK = [None]


class World:
    """Chunk tabanlı, teorik olarak sonsuz dünya.

    gen_version 1: v0.0.x'in 160×160 sonlu dünyası (eski kayıtlar birebir korunur).
    gen_version 2: v0.1.0 sonsuz prosedürel dünya.
    Karolar ve doğal nesneler yalnızca (seed, tx, ty) ile hesaplanır; chunk'lar oyuncunun
    çevresinde yüklenir, uzaklaşınca bellekten atılır. Oyuncu değişiklikleri (modified,
    removed, placed, drops, regrow) her zaman bellekte kalır ve kayda yazılır."""

    def __init__(self, seed, gen_version=None, scarcity=0.0, saved=None, opts=None):
        from .config import WORLDGEN_VERSION
        self.seed = seed
        # v0.5.1 Özelleştirilmiş Dünya: tek biyomlu dünya, biyom boyutu, başlangıç biyomu
        o = opts or {}
        fb = o.get("only_biome")
        self.force_biome = fb if fb and fb != "none" else None
        self.biome_scale = {"small": 0.6, "normal": 1.0, "large": 1.8}.get(o.get("biome_size"), 1.0)
        self.no_villages = o.get("villages") == "off"
        from .modes import start_biome_pool
        pool = start_biome_pool(o) if not self.force_biome else None
        # v0.6.0: çoklu seçimde dünya seed'e göre BİR başlangıç biyomu seçer (bütün seçilenlerde aynı anda doğulmaz)
        self.start_biome_pool = pool
        self.start_biome = pool[int(hash2(derive_seed(seed, "startpick"), 0, 0) * len(pool)) % len(pool)] if pool else None
        self.rare_mult = {"low": 0.8, "high": 1.22}.get(o.get("rare_biomes"), 1.0)
        self.structure_mult = {"low": 0.45, "high": 1.6}.get(o.get("structures"), 1.0)
        self.special_mult = {"low": 0.5, "high": 1.5}.get(o.get("special_sites"), 1.0)
        self.ore_mult = {"low": 0.6, "high": 1.5}.get(o.get("ore_amount"), 1.0)          # v1.0.0
        self.tree_density = o.get("tree_density", "normal")
        self.rich = o.get("resources") == "rich"
        self.apocalypse = bool(o.get("_apocalypse"))
        self.scarcity = float(scarcity)
        self.gen_version = WORLDGEN_VERSION if gen_version is None else int(gen_version)
        self.w = WORLD_W            # yalnızca gen_version 1 sınırları için
        self.h = WORLD_H
        self.s_elev = derive_seed(seed, "elev")
        self.s_moist = derive_seed(seed, "moist")
        self.s_obj = derive_seed(seed, "objects")
        self.s_cont = derive_seed(seed, "continent")
        self.s_river = derive_seed(seed, "river")
        self.s_temp = derive_seed(seed, "temperature")
        self.s_rare = derive_seed(seed, "rare")
        self.s_zone = derive_seed(seed, "apoc_zone")
        self.s_humid = derive_seed(seed, "humidity")
        self.s_jit = derive_seed(seed, "biome-jitter")
        self.s_cliff = derive_seed(seed, "cliff")
        self.s_pass = derive_seed(seed, "pass")
        self.s_oasis = derive_seed(seed, "oasis")
        self.s_cave = derive_seed(seed, "cave-entrances")
        self.chunk_rev = {}      # (cx, cy) -> biyom revizyonu (ilk üretildiği sürüm)
        self._bcache = {}        # biyom hücresi önbelleği (4×4 karo)
        self.chunks = {}         # (cx, cy) -> bytearray(CHUNK*CHUNK)
        self.chunk_objs = {}     # (cx, cy) -> o chunk'ın yüklü doğal nesne kimlikleri
        self.explored = set()
        self.tile_over = {}      # (tx, ty) -> karo (oyuncu/araç arazi değişiklikleri)
        self.objects = {}        # id -> nesne sözlüğü
        self.tile_obj = {}       # (tx,ty) -> id (zemin dışındaki nesneler)
        self.floors = {}         # (tx,ty) -> id
        self.roofs = {}          # (tx,ty) -> id (çatı katmanı)
        self.modified = set()    # değişen doğal nesne kimlikleri (hiç boşaltılmaz)
        self.removed = set()     # kaldırılan doğal nesne kimlikleri
        self.next_id = 1
        self.lit_campfires = set()
        self.lamps = set()
        self.glows = set()       # ışık veren doğal nesneler (kristal, parlayan mantar)
        self.drops = []          # yerdeki eşyalar
        self.next_drop_id = 1
        self.regrow = []         # [zaman, nesne id, eylem]
        if saved is not None:
            # Eski kayıt: chunk revizyonları ve başlangıç noktası, üretimden ÖNCE bilinmeli
            self.load_revisions(saved)
            st = saved.get("spawn_tile") if self.gen_version != 1 else None
            if st:
                self.spawn_tile = (int(st[0]), int(st[1]))
                self._memo = None
                return
        self._memo = {}          # yalnızca başlangıç aramasında kullanılan önbellek
        self.spawn_tile = self._find_spawn()
        if self.start_biome:
            t = self.find_biome_spawn(self.start_biome)
            if t:
                self.spawn_tile = t
        self._memo = None
        self.ensure_chunks(*self.spawn_px, budget=99)

    def load_revisions(self, saved):
        revs = saved.get("chunk_rev")
        if isinstance(revs, dict):
            for rev, lst in revs.items():
                for c in lst:
                    self.chunk_rev[(int(c[0]), int(c[1]))] = int(rev)
        # v0.1.0 kayıtları: keşfedilmiş her chunk eski (rev 0) dünyadır
        for c in saved.get("explored", []):
            self.chunk_rev.setdefault((int(c[0]), int(c[1])), 0)

    def rev_at(self, tx, ty):
        return self.chunk_rev.get((tx >> 4, ty >> 4), BIOME_REV)

    # ------------------------------------------------------------ arazi üretimi
    def gen_tile(self, tx, ty):
        return self._gen_tile_v1(tx, ty) if self.gen_version == 1 else self._gen_tile_v2(tx, ty)

    # ------------------------------------------------------------ biyomlar
    @staticmethod
    def _stretch(v):
        v = (v - 0.5) * 1.7 + 0.5
        return 0.0 if v < 0 else (1.0 if v > 1 else v)

    def biome_climate(self, tx, ty):
        """Biyom ölçeğinde (sıcaklık, nem, yükseklik, nadirlik), 0..1."""
        t = self._stretch(fbm(self.s_temp, tx, ty, 320.0, 2))
        h = self._stretch(fbm(self.s_humid, tx, ty, 260.0, 2))
        e = self._stretch(fbm(self.s_cont, tx, ty, 240.0, 3))
        rare = self._stretch(fbm(self.s_rare, tx, ty, 180.0, 2))
        if getattr(self, "rare_mult", 1.0) != 1.0:      # v0.6.0 nadir biyom sıklığı
            rare = min(1.0, rare * self.rare_mult)
        d = math.hypot(tx, ty)
        if d < START_CALM_R:          # başlangıç bölgesi ılıman ve tanıdık
            f = min(1.0, (START_CALM_R - d) / (START_CALM_R - 90.0))
            f = f * f * (3 - 2 * f)
            t += (0.50 - t) * f
            h += (0.58 - h) * f
            e += (0.50 - e) * f
            rare *= 1.0 - f
        return t, h, e, rare

    def _planned_cell(self, bx, by):
        key = (bx, by)
        b = self._bcache.get(key)
        if b is None:
            if len(self._bcache) > 30000:
                self._bcache.clear()
            b = classify(*self.biome_climate(bx * 4 + 2, by * 4 + 2))
            self._bcache[key] = b
        return b

    def find_biome_spawn(self, bid, limit=2600, step=24):
        """v0.5.1: istenen biyomda, yürünebilir ve yakınında su olan bir başlangıç karosu (halka araması)."""
        for r in range(0, limit, step):
            pts = [(0, 0)] if r == 0 else []
            for k in range(-r, r + 1, step):
                pts += [(k, -r), (k, r), (-r, k), (r, k)]
            for dx, dy in pts:
                if self.planned_biome_at(dx, dy) != bid:
                    continue
                for ox in range(-6, 7, 3):
                    for oy in range(-6, 7, 3):
                        tx, ty = dx + ox, dy + oy
                        if self.gen_tile(tx, ty) in _LW and self.planned_biome_at(tx, ty) == bid:
                            return (tx, ty)
        return None

    def planned_biome_at(self, tx, ty):
        if self.force_biome:                         # v0.5.1: tek biyomlu özel dünya
            return self.force_biome
        if self.biome_scale != 1.0:                  # v0.5.1: biyom boyutu
            tx, ty = int(tx / self.biome_scale), int(ty / self.biome_scale)
        h = int(hash2(self.s_jit, tx, ty) * 25)       # sınırları doğal, dişli yapar
        return self._planned_cell((tx + h % 5 - 2) >> 2, (ty + h // 5 - 2) >> 2)

    def biome_at(self, tx, ty):
        bo = self.__dict__.get("biome_over")
        if bo:
            b = bo.get((tx, ty))                    # v0.6.0 Yaratıcı: biyom değiştirme aracı
            if b:
                return b
        if self.gen_version == 1:
            return "green_forest"
        rev = self.rev_at(tx, ty)
        if rev == 0:
            return "green_forest"
        return realized(self.planned_biome_at(tx, ty), rev)

    def _gen_tile_v1(self, tx, ty):
        if not (0 <= tx < self.w and 0 <= ty < self.h):
            return DEEP
        e = fbm(self.s_elev, tx, ty, 30.0, 4)
        edge = min(tx, ty, self.w - 1 - tx, self.h - 1 - ty)
        if edge < 7:  # dünya kenarı doğal bir göl kıyısına dönüşür
            e -= (7 - edge) * 0.07
        m = fbm(self.s_moist, tx, ty, 22.0, 3)
        if e < 0.27:
            return DEEP
        if e < 0.32:
            return WATER
        if e < 0.345:
            return SAND
        if e > 0.68:
            return ROCKY
        if m > 0.53:
            return FOREST
        return GRASS

    def climate(self, tx, ty):
        """(yükseklik, nem, sıcaklık, nehir, nadirlik) — biyom ve arazi kararlarının girdisi."""
        local = fbm(self.s_elev, tx, ty, 34.0, 4)
        cont = fbm(self.s_cont, tx, ty, 240.0, 3)
        elev = local * 0.55 + cont * 0.65 - 0.10
        moist = fbm(self.s_moist, tx, ty, 26.0, 3)
        temp = fbm(self.s_temp, tx, ty, 320.0, 2)
        river = fbm(self.s_river, tx, ty, 95.0, 3)
        return elev, moist, temp, river, local

    def _gen_tile_v2(self, tx, ty):
        memo = self._memo
        if memo is not None:
            t = memo.get((tx, ty))
            if t is not None:
                return t
        local = fbm(self.s_elev, tx, ty, 34.0, 4)
        cont = fbm(self.s_cont, tx, ty, 240.0, 3)
        elev = local * 0.55 + cont * 0.65 - 0.10
        if self.rev_at(tx, ty) == 0:
            t = self._classify_v2(tx, ty, elev, local)
        else:
            t = self._classify_v3(tx, ty, elev, local, self.biome_at(tx, ty))
        if memo is not None:
            memo[(tx, ty)] = t
        return t

    def _classify_v2(self, tx, ty, elev, local):
        if elev < 0.30:
            return DEEP                      # okyanus / büyük göl
        if elev < 0.335:
            return WATER                     # sığ kıyı suyu
        if elev < 0.36:
            return SAND                      # sahil
        # Nehir: sırt gürültüsünün orta çizgisi; alçak arazide genişler, dağlara çıkmaz
        if elev < 0.66:
            river = fbm(self.s_river, tx, ty, 95.0, 3)
            width = 0.008 + max(0.0, 0.62 - elev) * 0.06
            if abs(river - 0.5) < width:
                return WATER
            if abs(river - 0.5) < width + 0.004 and elev < 0.45:
                return SAND
        # İç göller: yerel çukurlar
        if local < 0.29 and elev < 0.6:
            return WATER
        if elev > 0.74:
            return MOUNTAIN                  # geçilmez dağ zirvesi
        if elev > 0.64:
            return ROCKY                     # tepe / kayalık
        if fbm(self.s_moist, tx, ty, 26.0, 3) > 0.53:
            return FOREST
        return GRASS

    def _classify_v3(self, tx, ty, elev, local, bid):
        """v0.1.1+ arazi: yükseklik/su aynı mantık, zemin ve su yapısı biyoma göre."""
        water = BIOMES[bid]["water"]
        rev11 = self.rev_at(tx, ty) >= 12                    # v1.0.0.3.6 (rev 12) arazi ayrıntıları
        if rev11:
            t11 = self._classify_v11(tx, ty, elev, local, bid, water)
            if t11 is not None:
                return t11
        if elev < 0.30:
            return DEEP
        if elev < 0.335:
            return ICE if water == "frozen" else (MARSH if water == "marsh" else WATER)
        if elev < 0.36:
            return SNOW if water == "frozen" else (MUD if water == "marsh" else SAND)
        if elev < 0.66:
            river = fbm(self.s_river, tx, ty, 95.0, 3)
            width = 0.008 + max(0.0, 0.62 - elev) * 0.06
            if abs(river - 0.5) < width:
                return {"dry": DRY, "frozen": ICE, "marsh": MARSH, "lava": LAVA}.get(water, WATER)
            if abs(river - 0.5) < width + 0.004 and elev < 0.45:
                return {"frozen": SNOW, "marsh": MUD}.get(water, SAND)
        if local < 0.29 and elev < 0.6:
            if water == "dry":
                if hash2(self.s_oasis, tx >> 5, ty >> 5) < 0.35:     # vaha
                    return WATER if local < 0.245 else GRASS
                return DRY
            return {"frozen": ICE, "marsh": MARSH, "lava": LAVA}.get(water, WATER)
        if water == "marsh" and elev < 0.6:
            if local < 0.43:
                return MARSH
            if local < 0.47:
                return MUD
        if water == "ponds" and local < 0.315 and elev < 0.6:
            return WATER
        moist = fbm(self.s_moist, tx, ty, 26.0, 3)
        if bid == "snowy_mountains":
            if elev > 0.70:
                return PEAK
            if elev > 0.6:
                return ROCKY if moist > 0.6 else SNOW
            return SNOW
        if bid == "rocky_mountains":
            if elev > 0.76:
                return MOUNTAIN
            if elev > 0.5 and abs(fbm(self.s_cliff, tx, ty, 40.0, 2) - 0.5) < 0.024 \
                    and fbm(self.s_pass, tx, ty, 14.0, 2) > 0.40:
                return CLIFF                 # sarp kayalık sırtı, aralarında geçitler kalır
            return ROCKY if elev > 0.56 or moist > 0.62 else GRASS
        if bid == "volcanic":
            if elev > 0.78:
                return MOUNTAIN
            lv = abs(fbm(self.s_cliff, tx, ty, 30.0, 2) - 0.5)
            if lv < 0.022:
                if rev11 and fbm(self.s_pass, tx, ty, 9.0, 2) > 0.6:
                    return BASALT_PATH               # v1.0.0.3.6: lav akıntısının üstünden güvenli geçit
                return LAVA
            if rev11 and lv < 0.03 and moist < 0.4:
                return CRACKED                       # lav kenarında çatlak, sıcak zemin
            return ASH if moist > 0.55 else BASALT
        if elev > 0.74:
            return MOUNTAIN
        if elev > BIOMES[bid].get("rocky_at", 0.64):
            return ROCKY
        if bid == "meadow":
            return GRASS if moist > 0.66 else MEADOW
        if bid == "dense_forest":
            return MOSS if moist > 0.58 else (GRASS if moist < 0.30 else FOREST)
        if bid == "autumn_forest":
            return GRASS if moist < 0.32 else LEAVES
        if bid == "desert":
            return SAND if moist > 0.62 else (DRY if moist < 0.28 else DUNE)
        if bid == "snowy_forest":
            return SNOW
        if bid == "swamp":
            return MUD if moist > 0.4 else GRASS
        if bid == "tropical_forest":
            return GRASS if moist < 0.3 else JUNGLE
        if bid == "mushroom_forest":
            return MYCEL
        # ---- v0.5.1 (rev 9)
        if bid == "savanna":
            return GRASS if moist > 0.6 else DRY
        if bid == "tundra":
            return GRASS if moist > 0.62 else SNOW
        if bid == "ancient_forest":
            return FOREST if moist < 0.45 else MOSS
        if bid == "luminous_forest":
            return MOSS if moist < 0.42 else MYCEL
        if bid == "ashlands":
            return BASALT if moist > 0.6 else ASH
        if bid == "blossom_valley":
            return GRASS if moist > 0.68 else MEADOW
        if bid == "red_canyon":
            if elev > 0.5 and abs(fbm(self.s_cliff, tx, ty, 36.0, 2) - 0.5) < 0.03 \
                    and fbm(self.s_pass, tx, ty, 14.0, 2) > 0.38:
                return CLIFF
            return ROCKY if moist > 0.6 else (DUNE if moist < 0.3 else DRY)
        if bid == "coral_shores":
            if local < 0.38 and elev < 0.6:
                return WATER if local < 0.35 else SAND        # lagünler
            return SAND if moist < 0.5 else GRASS
        if bid == "deep_mire":
            return MARSH if local < 0.5 else MUD
        if bid == "forgotten_ruins":
            g = hash2(self.s_oasis + 3, tx >> 3, ty >> 3)
            return ANCIENT_FLOOR if g < 0.45 and moist < 0.6 else GRASS
        if bid == "waterfall_valley":
            if abs(fbm(self.s_cliff, tx, ty, 32.0, 2) - 0.5) < 0.022 and fbm(self.s_pass, tx, ty, 12.0, 2) > 0.42:
                return CLIFF
            return FOREST if moist > 0.55 else GRASS
        if bid == "starfall_fields":
            return GRASS if moist > 0.6 else MEADOW
        return FOREST if moist > 0.53 else GRASS

    # ------------------------------------------------------------ v1.0.0.3.6 (rev 12) arazi
    def _crater_at(self, tx, ty):
        """Volkanik kraterler: 64×64 hücrede en fazla bir tane. (merkeze uzaklık / ölçek, yol açısına uzaklık)."""
        cs = 64
        cx, cy = tx // cs, ty // cs
        if hash2(self.s_cave + 21, cx, cy) > min(0.95, 0.6 * getattr(self, "special_mult", 1.0)):
            return None
        hx = cx * cs + 14 + hash2(self.s_cave + 22, cx, cy) * (cs - 28)
        hy = cy * cs + 14 + hash2(self.s_cave + 23, cx, cy) * (cs - 28)
        sc = 1.0 + hash2(self.s_cave + 24, cx, cy) * 0.5
        dx, dy = tx + 0.5 - hx, ty + 0.5 - hy
        d = math.hypot(dx, dy) / sc
        if d > 9.5:
            return None
        ang = math.atan2(dy, dx)
        gap = hash2(self.s_cave + 25, cx, cy) * math.tau
        da = abs((ang - gap + math.pi) % math.tau - math.pi)
        return d, da

    def _classify_v11(self, tx, ty, elev, local, bid, water):
        """rev 12 özel arazi: krater, volkanik tepe yamacı, vadi, dağ göleti, zehirli göl. Yoksa None."""
        if 0.37 <= elev < 0.66 and self.rev_at(tx, ty) >= 13:
            from .v1036_fluids import pool_tile           # rev 13: nadir renkli sıvı göletleri
            pt = pool_tile(self, tx, ty, bid, 0)
            if pt is not None:
                return pt
        if bid in ("volcanic", "ashlands") and elev >= 0.30:
            c = self._crater_at(tx, ty)
            if c is not None:
                d, da = c
                path = da < 0.42 / max(1.0, d * 0.25)
                if d < 2.3:
                    return LAVA                      # krater gölü
                if d < 3.8:
                    return BASALT_PATH if path else CRATER_RIM
                if d < 6.5:
                    return BASALT_PATH if path else CRACKED
                if path and d < 9.0:
                    return BASALT_PATH               # kratere çıkan güvenli yol
            if bid == "volcanic" and local < 0.29 and elev < 0.7 and \
                    hash2(self.s_oasis + 7, tx >> 4, ty >> 4) < 0.35:
                return POISON                        # kükürtlü zehirli gölcük
            if bid == "volcanic" and 0.70 < elev <= 0.78:
                return CRACKED                       # volkanik tepenin çatlak yamacı
        if bid in ("rocky_mountains", "snowy_mountains") and elev >= 0.36:
            v = abs(fbm(self.s_river + 5, tx, ty, 70.0, 2) - 0.5)
            frozen = bid == "snowy_mountains"
            if v < 0.032 and elev < 0.82:            # derin vadi: tabanı yürünür, ortasından dere geçer
                if v < 0.008 and local < 0.5:
                    return ICE if frozen else WATER
                return SNOW if frozen else GRASS
            if 0.58 < elev < 0.8 and local < 0.33:   # dağ göleti (yüksekte çukur)
                return ICE if frozen else WATER
        if bid in ("desert", "red_canyon") and 0.30 <= elev < 0.6 and local < 0.35 and \
                hash2(self.s_oasis + 11, tx >> 5, ty >> 5) < 0.32:
            if local < 0.27:                         # v1.0.0.3.6 çöl bataklığı: tuzlu, sazlı vaha batağı
                return MARSH
            if local < 0.31:
                return MUD
            return GRASS
        if water == "marsh" and 0.36 <= elev < 0.6 and local < 0.33 and \
                hash2(self.s_oasis + 9, tx >> 4, ty >> 4) < 0.3:
            return POISON                            # bataklıkta zehirli göl
        return None

    def elevation(self, tx, ty):
        """Karonun dünya yüksekliği (0..1). Yeraltında 0. Önbellekli."""
        if getattr(self, "depth", 0) or self.gen_version == 1:
            return 0.0
        c = self.__dict__.setdefault("_elev_c", {})
        e = c.get((tx, ty))
        if e is None:
            if len(c) > 40000:
                c.clear()
            local = fbm(self.s_elev, tx, ty, 34.0, 4)
            cont = fbm(self.s_cont, tx, ty, 240.0, 3)
            e = local * 0.55 + cont * 0.65 - 0.10
            c[(tx, ty)] = e
        return e

    def river_flow(self, tx, ty):
        """Nehir karosunda akıntı: (fx, fy) yokuş aşağı birim yön × güç. Nehir değilse None. (rev 12)"""
        if getattr(self, "depth", 0) or self.gen_version == 1 or self.rev_at(tx, ty) < 12:
            return None
        if self.tile_at(tx, ty) != WATER or (tx, ty) in self.tile_over:
            return None
        c = self.__dict__.setdefault("_flow_c", {})
        key = (tx, ty)
        if key in c:
            return c[key]
        if len(c) > 20000:
            c.clear()
        out = None
        e = self.elevation(tx, ty)
        if 0.36 <= e < 0.66:
            river = fbm(self.s_river, tx, ty, 95.0, 3)
            width = 0.008 + max(0.0, 0.62 - e) * 0.06
            if abs(river - 0.5) < width:
                gx = self.elevation(tx + 4, ty) - self.elevation(tx - 4, ty)
                gy = self.elevation(tx, ty + 4) - self.elevation(tx, ty - 4)
                m = math.hypot(gx, gy)
                if m > 1e-6:
                    k = min(1.0, 0.35 + m * 40.0)    # dik yerde akıntı güçlü
                    out = (-gx / m * k, -gy / m * k)
        c[key] = out
        return out

    def rare_plant_at(self, tx, ty, tile):
        """v1.0.0.3.6 nadirlik kuralı: 36×36 hücrede tek aday konum; biyom ve zemin tutarsa p olasılıkla."""
        cs = RARE_CELL
        cx, cy = tx // cs, ty // cs
        hx = cx * cs + 3 + int(hash2(self.s_obj + 41, cx, cy) * (cs - 6))
        hy = cy * cs + 3 + int(hash2(self.s_obj + 42, cx, cy) * (cs - 6))
        if (tx, ty) != (hx, hy):
            return None
        b = self.biome_at(tx, ty)
        for kind, rp in RARE_PLANTS.items():
            if b in rp["biomes"] and tile in rp["tiles"]:
                if hash2(self.s_obj + 43, cx, cy) < rp["p"] * getattr(self, "rare_mult", 1.0):
                    return kind
                return None
        return None

    ZONE_NAMES = ("Güvenli Bölge", "Riskli Bölge", "Ölümcül Bölge")

    def zone_at(self, tx, ty):
        """v0.6.0 Kıyamet: 0 güvenli, 1 riskli, 2 ölümcül. Başlangıç çevresi her zaman güvenlidir."""
        if not getattr(self, "apocalypse", False) or getattr(self, "depth", 0):
            return 0
        sx, sy = getattr(self, "spawn_tile", (0, 0))
        d = math.hypot(tx - sx, ty - sy)
        if d < 55:
            return 0
        v = fbm(self.s_zone, tx, ty, 150.0, 2)
        if d < 110:
            v -= (110 - d) / 110 * 0.25                  # başlangıçtan uzaklaştıkça tehlike artar
        return 2 if v > 0.64 else 1 if v > 0.5 else 0

    def entrance_at(self, tx, ty, tile):
        """v0.2.0: biyoma uygun doğal mağara girişleri (40×40 karo hücre başına en fazla bir)."""
        if tile not in ENTRANCE_TILES:
            return False
        rev10 = self.rev_at(tx, ty) >= 10              # v1.0.0.3.4: maden girişi biraz daha sık (30×30 hücre)
        cs = 30 if rev10 else 40
        cx, cy = tx // cs, ty // cs
        sm = getattr(self, "special_mult", 1.0)
        if sm < 1.0 and hash2(self.s_cave + 3, cx, cy) > sm:      # v0.6.0: özel alanlar az
            return False
        hx = cx * cs + 4 + int(hash2(self.s_cave, cx, cy) * (cs - 8))
        hy = cy * cs + 4 + int(hash2(self.s_cave + 1, cx, cy) * (cs - 8))
        if (tx, ty) != (hx, hy):
            return False
        sx, sy = self.spawn_tile if hasattr(self, "spawn_tile") else (10 ** 9, 10 ** 9)
        if abs(tx - sx) < 6 and abs(ty - sy) < 6:
            return False
        p = ENTRANCE_P.get(self.biome_at(tx, ty), 0.2)
        if rev10:
            p = min(0.85, p * 1.35 + 0.05)
        return hash2(self.s_cave + 2, cx, cy) < p

    def shrine_at(self, tx, ty, tile):
        """v0.3.0: Volkanik Bölge'de ateş sunakları (Kor Yılanı karşılaşması)."""
        if tile not in (ASH, BASALT):
            return False
        cs = 50
        cx, cy = tx // cs, ty // cs
        if hash2(self.s_cave + 5, cx, cy) > min(0.95, 0.7 * getattr(self, "special_mult", 1.0)):
            return False
        hx = cx * cs + 6 + int(hash2(self.s_cave + 6, cx, cy) * (cs - 12))
        hy = cy * cs + 6 + int(hash2(self.s_cave + 7, cx, cy) * (cs - 12))
        return (tx, ty) == (hx, hy) and self.biome_at(tx, ty) == "volcanic"

    def site_at(self, tx, ty, tile):
        """v0.5.0: biyoma uygun kazı alanı (40×40 karoluk hücrede en fazla bir tane). Tür adı ya da None."""
        if tile in BLOCKING_TILES or tile in (WATER, DEEP, MARSH, LAVA, POISON, BASALT_PATH, MANA_POOL, ENERGY_POOL, SATIETY_POOL,
                                                              SHADOW_POOL, VITAL_POOL) or getattr(self, "depth", 0):
            return None
        cs = 40
        cx, cy = tx // cs, ty // cs
        if hash2(self.s_cave + 11, cx, cy) > min(0.95, 0.55 * getattr(self, "special_mult", 1.0)):
            return None
        hx = cx * cs + 4 + int(hash2(self.s_cave + 12, cx, cy) * (cs - 8))
        hy = cy * cs + 4 + int(hash2(self.s_cave + 13, cx, cy) * (cs - 8))
        if (tx, ty) != (hx, hy):
            return None
        from .archaeology import SITES
        b = self.biome_at(tx, ty)
        for sid, sd in SITES.items():
            if b in sd["biomes"]:
                return sid
        return None

    # v1.0.0.3.5: yapılar (maden girişi, ateş sunağı, kazı alanı, terk edilmiş kamp) arasında en az mesafe
    SITE_GAP = 16
    _SITE_RANK = {"wild_camp": 0, "cave_entrance": 1, "fire_shrine": 2, "dig_site": 3}

    def _raw_site(self, kind, tx, ty):
        """Mesafe kuralı olmadan bu karoda bu türden yapı çıkar mı (yalnız üretim kuralları)."""
        if self.gen_version == 1:
            return False
        rv = self.rev_at(tx, ty)
        t = self.tile_over.get((tx, ty))
        if t is None:
            t = self.gen_tile(tx, ty)
        if kind == "cave_entrance":
            return rv >= 5 and self.entrance_at(tx, ty, t)
        if kind == "fire_shrine":
            return rv >= 6 and self.shrine_at(tx, ty, t)
        if kind == "dig_site":
            return rv >= 8 and bool(self.site_at(tx, ty, t))
        return False

    def _site_points_near(self, tx, ty, r):
        """(rank, x, y) yakındaki aday yapı noktaları; her tür hücre başına en fazla bir nokta üretir."""
        out = []
        cells = (("cave_entrance", 30, self.s_cave, 4), ("cave_entrance", 40, self.s_cave, 4),
                 ("fire_shrine", 50, self.s_cave + 6, 6), ("dig_site", 40, self.s_cave + 12, 4))
        for kind, cs, s0, m in cells:
            for cy in range((ty - r) // cs, (ty + r) // cs + 1):
                for cx in range((tx - r) // cs, (tx + r) // cs + 1):
                    hx = cx * cs + m + int(hash2(s0, cx, cy) * (cs - 2 * m))
                    hy = cy * cs + m + int(hash2(s0 + 1, cx, cy) * (cs - 2 * m))
                    if (hx, hy) == (tx, ty) or abs(hx - tx) > r or abs(hy - ty) > r:
                        continue
                    if self._raw_site(kind, hx, hy):
                        if (self._SITE_RANK[kind], hx, hy) not in out:
                            out.append((self._SITE_RANK[kind], hx, hy))
        try:
            from .map_markers import wild_camps_near
            sp = getattr(self, "spawn_px", (0, 0))
            spawn = (int(sp[0] // TILE), int(sp[1] // TILE))
            for cx_, cy_, _n in wild_camps_near(self.seed, tx, ty, r, spawn):
                out.append((0, cx_, cy_))
        except Exception:
            pass
        return out

    def site_crowded(self, kind, tx, ty):
        """Yakında (SITE_GAP karo) öncelikli başka bir yapı varsa True: bu yapı üretilmez."""
        gap = self.SITE_GAP
        if gap <= 0:
            return False
        try:                                              # köylerin dibinde yapı yok
            from .villages import villages_near_tile, layout
            for v in villages_near_tile(self, tx, ty, 1):
                bx0, by0, bx1, by1 = layout(self, v)["bbox"]
                if bx0 - 8 <= tx <= bx1 + 8 and by0 - 8 <= ty <= by1 + 8:
                    return True
        except Exception:
            pass
        me = (self._SITE_RANK[kind], tx, ty)
        for rank, x, y in self._site_points_near(tx, ty, gap):
            if (x - tx) ** 2 + (y - ty) ** 2 <= gap * gap and (rank, x, y) < me:
                return True
        return False

    def gen_object_kind(self, tx, ty, tile):
        r = hash2(self.s_obj, tx, ty)
        if self.gen_version != 1 and self.rev_at(tx, ty) > 0:
            rev = self.rev_at(tx, ty)
            spaced = rev >= 11            # v1.0.0.3.5 (rev 11): yeni bölgelerde yapı mesafesi
            for kind, ok in (("cave_entrance", rev >= 5 and self.entrance_at(tx, ty, tile)),
                             ("fire_shrine", rev >= 6 and self.shrine_at(tx, ty, tile)),
                             ("dig_site", rev >= 8 and self.site_at(tx, ty, tile))):
                if ok:
                    if spaced and self.site_crowded(kind, tx, ty):
                        break
                    if kind == "cave_entrance" and self.biome_at(tx, ty) in MINE_BIOMES and \
                            hash2(self.s_cave + 21, tx, ty) < 0.5:
                        return "mine_entrance"    # v1.0.0.3.8: dağlarda girişlerin yarısı maden girişi
                    return kind
            if rev >= 8 and tile not in BLOCKING_TILES and self.biome_at(tx, ty) in MINE_BIOMES:
                nt = self.tile_over.get((tx - 3, ty))       # v1.0.0.3.8: Terk Edilmiş Maden kazı alanının yanında
                if nt is None:
                    nt = self.gen_tile(tx - 3, ty)
                if self.site_at(tx - 3, ty, nt) == "mine" and not (spaced and self.site_crowded("dig_site", tx - 3, ty)):
                    return "mine_entrance"
            if rev >= 12:                 # v1.0.0.3.6 (rev 12): nadir bitkiler
                rp = self.rare_plant_at(tx, ty, tile)
                if rp:
                    return rp
            k = flora_pick(self.biome_at(tx, ty), tile, r, rev)
            if spaced and k == "cave_entrance":
                return "boulder"          # dağlarda rastgele giriş yok; girişler hücre düzeninde ve aralıklı
            return k
        if tile == FOREST:
            if r < 0.15: return "tree"
            if r < 0.18: return "bush"
            if r < 0.196: return "mushroom"
            if r < 0.24: return "tall_grass"
            if r < 0.25: return "rock"
            if r < 0.258: return "pebble"
        elif tile == GRASS:
            if r < 0.03: return "tree"
            if r < 0.052: return "bush"
            if r < 0.11: return "tall_grass"
            if r < 0.122: return "rock"
            if r < 0.125: return "mushroom"
            if r < 0.137: return "pebble"
        elif tile == ROCKY:
            if r < 0.11: return "rock"
            if r < 0.14: return "tree"
            if r < 0.17: return "tall_grass"
            if r < 0.205: return "boulder"
            if r < 0.23: return "pebble"
        elif tile == SAND:
            if r < 0.02: return "rock"
            if r < 0.04: return "pebble"
        return None

    # ------------------------------------------------------------ chunk yönetimi
    @staticmethod
    def chunk_of(tx, ty):
        return tx >> 4, ty >> 4   # CHUNK = 16; negatif koordinatlarda da doğru

    def load_chunk(self, cx, cy):
        key = (cx, cy)
        if key in self.chunks:
            return False
        if ON_CHUNK[0] is not None:                          # 1.0.0.4.4: yükleme ekranı gerçek ilerlemeyi buradan sayar
            ON_CHUNK[0]()
        tiles = bytearray(CHUNK * CHUNK)
        ids = []
        sx, sy = self.spawn_tile if hasattr(self, "spawn_tile") else (10 ** 9, 10 ** 9)
        x0, y0 = cx * CHUNK, cy * CHUNK
        vlays = self._chunk_villages(cx, cy)
        vbuild = []
        for ly in range(CHUNK):
            for lx in range(CHUNK):
                tx, ty = x0 + lx, y0 + ly
                t = self.tile_over.get((tx, ty))
                vclear = False
                if t is None:
                    t = self.gen_tile(tx, ty)
                    if vlays:                     # v0.4.0 köy: yol, temizlenmiş alan, yapı
                        vpath, vclear, vit = village_tile_info(vlays, tx, ty, self.village_level)
                        if vpath and (t in _LW or t in (MARSH, MUD)):
                            t = DIRT_FLOOR
                        if vit is not None and (tx, ty) == vit["foot"][0]:
                            vbuild.append(vit)
                elif vlays:
                    vclear = village_tile_info(vlays, tx, ty, self.village_level)[1]
                tiles[ly * CHUNK + lx] = t
                if vclear:
                    continue
                kind = self.gen_object_kind(tx, ty, t)
                if not kind and getattr(self, "rich", False) and hash2(self.s_obj + 13, tx, ty) < 0.07 \
                        and self.gen_version != 1 and self.rev_at(tx, ty) > 0:
                    kind = flora_pick(self.biome_at(tx, ty), t, hash2(self.s_obj + 14, tx, ty),
                                      self.rev_at(tx, ty))                                  # bol kaynak
                td = getattr(self, "tree_density", "normal")                     # v1.0.0 ağaç yoğunluğu
                if td != "normal" and self.gen_version != 1:
                    ht = hash2(self.s_obj + 31, tx, ty)
                    if td == "sparse" and kind in TREE_KINDS and ht < 0.55:
                        kind = None
                    elif td == "dense" and not kind and ht < 0.06:
                        fl = [f for f, _p in BIOMES[self.biome_at(tx, ty)].get("flora", {}).get(t, ())
                              if f in TREE_KINDS]
                        kind = fl[int(hash2(self.s_obj + 32, tx, ty) * len(fl))] if fl else None
                if getattr(self, "apocalypse", False) and self.gen_version != 1:    # v0.6.0 Kıyamet dünyası
                    hz = hash2(self.s_obj + 21, tx, ty)
                    if kind in ("tree", "oak", "beech", "birch_yellow", "maple_red", "maple_orange") and hz < 0.35:
                        kind = "dead_tree"                       # kurumuş ağaçlar
                    elif kind in ("bush", "bush_berries", "flower_red", "flower_yellow", "flower_blue") and hz < 0.4:
                        kind = "dead_bush"
                    elif not kind and t in _LW:
                        z = self.zone_at(tx, ty)
                        if hz < 0.004 * z:
                            kind = "supply_crate"                # tehlikeli bölgede değerli ganimet
                        elif hz > 0.992:
                            kind = "ash_pile"                    # çevresel bozulma
                if not kind or (abs(tx - sx) <= 2 and abs(ty - sy) <= 2):
                    continue
                if self.scarcity and hash2(self.s_obj + 9, tx, ty) < self.scarcity:
                    continue          # Kıyamet: kaynaklar daha kıt
                oid = "g:%d:%d" % (tx, ty)
                if oid in self.removed or oid in self.objects:
                    continue
                obj = self._new_obj(oid, kind, tx, ty)
                if kind in BUSH_KINDS:
                    obj["state"] = "berries"
                elif kind == "dig_site":
                    obj["data"]["site"] = self.site_at(tx, ty, t)
                self._variant(obj)
                self.objects[oid] = obj
                self.layer_of(kind)[(tx, ty)] = oid       # v1.0.0: üretilen raylar zemin katmanında
                ids.append(oid)
                if kind in GLOW_KINDS:
                    self.glows.add(oid)
        self.chunks[key] = tiles
        for vit in vbuild:
            lay = next(l for l in vlays if vit in l["items"])
            ids.extend(self._place_village_item(lay, vit))
        self.chunk_objs[key] = ids
        self.explored.add(key)
        self.chunk_rev.setdefault(key, BIOME_REV)
        return True

    # ------------------------------------------------------------ v0.4.0 köyler
    def village_level(self, vid):
        return self.__dict__.setdefault("vlevels", {}).get(vid, 1)

    def _chunk_villages(self, cx, cy):
        if self.gen_version < 2 or getattr(self, "depth", 0) != 0 or not hasattr(self, "spawn_tile"):
            return []
        return chunk_villages(self, cx, cy)

    def _place_village_item(self, lay, it):
        """Bir köy yapısını (ayak izi dahil) yükler; oyuncunun yapısı varsa o yapıyı atlar."""
        if any(c in self.tile_obj and not self.tile_obj[c].startswith("v:") for c in it["foot"]):
            return []
        out = []
        for obj in make_objects(self, lay, it, self.village_level(lay["v"]["vid"])):
            if obj["id"] in self.objects or obj["id"] in self.removed:   # v0.6.0: yaratıcıda silinen yapı
                continue
            self.objects[obj["id"]] = obj
            self.tile_obj[(obj["tx"], obj["ty"])] = obj["id"]
            out.append(obj["id"])
            if obj["data"]["spr"] in ("lamp", "v_glowtotem", "v_brazier", "campfire_lit"):
                self.lamps.add(obj["id"]) if obj["kind"] != "v_block" else None
        return out

    def refresh_village(self, vid):
        """Seviye değişince yüklü chunk'lardaki köy yapılarını yeniden yerleştirir (yeni yapılar görünür)."""
        for key in list(self.chunks):
            lays = [l for l in self._chunk_villages(*key) if l["v"]["vid"] == vid]
            if not lays:
                continue
            lay = lays[0]
            x0, y0 = key[0] * CHUNK, key[1] * CHUNK
            ids = self.chunk_objs.setdefault(key, [])
            lvl = self.village_level(vid)
            for it in lay["items"]:
                fx, fy = it["foot"][0]
                if not (x0 <= fx < x0 + CHUNK and y0 <= fy < y0 + CHUNK) or it["min"] > lvl:
                    continue
                for c in it["foot"]:               # yeni yapının yerindeki doğal nesneleri kaldır
                    o = self.obj_at(*c)
                    if o is not None and o["id"].startswith("g:"):
                        self.remove_object(o)
                for oid in self._place_village_item(lay, it):
                    ids.append(oid)
            for oid in ids:
                o = self.objects.get(oid)
                if o is not None and oid.startswith("v:"):
                    o["data"]["lvl"] = lvl

    def unload_chunk(self, cx, cy):
        key = (cx, cy)
        if key not in self.chunks:
            return
        for oid in self.chunk_objs.pop(key, []):
            self.glows.discard(oid)
            if oid.startswith("v:"):
                self.lamps.discard(oid)
            if oid in self.modified:
                continue      # değişmiş doğal nesneler bellekte kalır
            obj = self.objects.get(oid)
            if obj is not None:
                del self.objects[oid]
                k = (obj["tx"], obj["ty"])
                if self.tile_obj.get(k) == oid:
                    del self.tile_obj[k]
                elif self.floors.get(k) == oid:
                    del self.floors[k]
        del self.chunks[key]

    def ensure_chunks(self, px, py, load_r=2, keep_r=3, budget=1):
        """Oyuncu çevresini yükler. Yakın 3×3 hemen, dış halka kare başına `budget` chunk."""
        if self.gen_version == 1:
            load_r = max(load_r, 0)
        pcx, pcy = self.chunk_of(int(px // TILE), int(py // TILE))
        loaded = []
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if self.load_chunk(pcx + dx, pcy + dy):
                    loaded.append((pcx + dx, pcy + dy))
        need = [(pcx + dx, pcy + dy) for dy in range(-load_r, load_r + 1) for dx in range(-load_r, load_r + 1)
                if (pcx + dx, pcy + dy) not in self.chunks]
        need.sort(key=lambda c: (c[0] - pcx) ** 2 + (c[1] - pcy) ** 2)
        for c in need[:budget]:
            self.load_chunk(*c)
            loaded.append(c)
        centers = [(pcx, pcy)]
        for ex, ey in getattr(self, "extra_centers", ()):       # çok oyunculu: diğer oyuncunun çevresi
            ecx, ecy = self.chunk_of(int(ex // TILE), int(ey // TILE))
            centers.append((ecx, ecy))
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    if self.load_chunk(ecx + dx, ecy + dy):
                        loaded.append((ecx + dx, ecy + dy))
        for c in list(self.chunks):
            if all(max(abs(c[0] - x), abs(c[1] - y)) > keep_r for x, y in centers):
                self.unload_chunk(*c)
        return loaded

    def set_tile(self, tx, ty, t):
        """Kalıcı arazi değişikliği (kayda yazılır)."""
        self.tile_over[(tx, ty)] = t
        log = self.__dict__.get("tile_log")
        if log is not None:                     # çok oyunculu: misafirlere gönderilecek karo değişiklikleri
            log.append((tx, ty, t))
        c = self.chunk_of(tx, ty)
        ch = self.chunks.get(c)
        if ch is not None:
            ch[(ty & 15) * CHUNK + (tx & 15)] = t
        # çizim önbelleği: bu chunk ve komşuları (duvar ön yüzü komşuya bağlı) yeniden çizilmeli
        d = self.__dict__.setdefault("dirty_chunks", set())
        d.add(c)
        d.add(self.chunk_of(tx, ty + 1))

    # ------------------------------------------------------------ başlangıç noktası
    def _find_spawn(self):
        cx, cy = (self.w // 2, self.h // 2) if self.gen_version == 1 else (0, 0)
        best = None
        limit = 60 if self.gen_version == 1 else 400
        for radius in range(0, limit):
            step = 1 if radius < 60 else 4
            for dy in range(-radius, radius + 1, step):
                for dx in range(-radius, radius + 1, step):
                    if max(abs(dx), abs(dy)) != radius:
                        continue
                    tx, ty = cx + dx, cy + dy
                    if self.gen_tile(tx, ty) not in (GRASS, FOREST):
                        continue
                    if best is None:
                        best = (tx, ty)
                    if self._spawn_ok(tx, ty):
                        return (tx, ty)
        tx, ty = best or (cx, cy)
        for dy in range(-1, 2):           # son çare: yakına küçük gölet
            for dx in range(-1, 2):
                self.tile_over[(tx + 5 + dx, ty + 5 + dy)] = WATER
        return (tx, ty)

    def _spawn_ok(self, tx, ty):
        if not (self._near_tile(tx, ty, NEAR_WATER_TILES, 9) and self._near_tile(tx, ty, {FOREST}, 12)):
            return False
        if self.gen_version == 1:
            return True
        if self._near_tile(tx, ty, {MOUNTAIN}, 6):
            return False
        # Küçük adada başlama: 12 karo çevresinin çoğu kara olmalı
        land = sum(1 for dy in range(-12, 13, 3) for dx in range(-12, 13, 3)
                   if self.gen_tile(tx + dx, ty + dy) not in (DEEP, WATER, MOUNTAIN))
        return land >= 60

    def _near_tile(self, tx, ty, kinds, r):
        memo = self._memo
        if memo is not None:                                 # 1.0.0.4.4: başlangıç aramasında daireler üst üste biner
            top = memo.get("top")
            if top is None:
                top = memo["top"] = {}
            get, gen, r2 = top.get, self.gen_tile, r * r
            for dy in range(-r, r + 1):
                y, m = ty + dy, r2 - dy * dy
                for dx in range(-r, r + 1):
                    if dx * dx <= m:
                        k = (tx + dx, y)
                        t = get(k)
                        if t is None:
                            t = top[k] = gen(tx + dx, y)
                        if t in kinds:
                            return True
            return False
        for dy in range(-r, r + 1):
            for dx in range(-r, r + 1):
                if dx * dx + dy * dy <= r * r and self.gen_tile(tx + dx, ty + dy) in kinds:
                    return True
        return False

    def gen_object(self, tx, ty):
        """Bir doğal nesneyi seed'den yeniden üretir (yenilenme için)."""
        kind = self.gen_object_kind(tx, ty, self.tile_at(tx, ty))
        if not kind:
            return None
        obj = self._new_obj("g:%d:%d" % (tx, ty), kind, tx, ty)
        if kind in BUSH_KINDS:
            obj["state"] = "berries"
        self._variant(obj)
        return obj

    def _variant(self, obj):
        """Deterministik tür varyasyonu (v0.0.5): mantarların ~%25'i zehirli."""
        if obj["kind"] == "mushroom" and hash2(self.s_obj + 5, obj["tx"], obj["ty"]) < 0.25:
            obj["data"]["toxic"] = True
        elif obj["kind"] == "cave_entrance" and getattr(self, "depth", 0) == 0:
            bm_ = self.biome_at(obj["tx"], obj["ty"])
            obj["data"]["v"] = ENTRANCE_STYLE.get(bm_, "rock")
            obj["data"]["b"] = bm_                   # v1.0.0.3.8: her biyomun kendi girişi (Yeni Tarz)
        elif obj["kind"].startswith("ore_") or obj["kind"] in ORE_LIKE:
            # v1.0.0.3.8: cevher kayasının dibi biyoma göre; ~1/6'sı büyük (3 kat cevher, 3 kat vuruş)
            d = obj["data"]
            d["ob"] = ore_base(self.biome_at(obj["tx"], obj["ty"])) if getattr(self, "depth", 0) == 0 else "stone"
            if obj["kind"].startswith("ore_") and hash2(self.s_obj + 31, obj["tx"], obj["ty"]) < BIG_ORE_P:
                d["big"] = True
                obj["hp"] = OBJ_SPECS[obj["kind"]]["hp"] * 3

    def _new_obj(self, oid, kind, tx, ty):
        return {"id": oid, "kind": kind, "tx": tx, "ty": ty,
                "hp": OBJ_SPECS[kind]["hp"], "state": "", "data": {}}

    # ------------------------------------------------------------ sorgular
    @property
    def spawn_px(self):
        return ((self.spawn_tile[0] + 0.5) * TILE, (self.spawn_tile[1] + 0.5) * TILE)

    def in_bounds(self, tx, ty):
        if self.gen_version == 1:
            return 0 <= tx < self.w and 0 <= ty < self.h
        return True

    def tile_at(self, tx, ty):
        ch = self.chunks.get((tx >> 4, ty >> 4))
        if ch is not None:
            return ch[(ty & 15) * CHUNK + (tx & 15)]
        t = self.tile_over.get((tx, ty))
        return self.gen_tile(tx, ty) if t is None else t

    def obj_at(self, tx, ty):
        oid = self.tile_obj.get((tx, ty))
        o = self.objects.get(oid) if oid else None
        if o is not None and is_big(o):
            return o
        tob, obs = self.tile_obj, self.objects          # v1.0.0.3.8: 2×2 nesnenin kapladığı karolar
        for dx, dy in ((1, 0), (0, -1), (1, -1)):
            oid2 = tob.get((tx + dx, ty + dy))
            if oid2:
                o2 = obs.get(oid2)
                if o2 is not None and is_big(o2):
                    return o2
        return o

    def floor_at(self, tx, ty):
        oid = self.floors.get((tx, ty))
        return self.objects.get(oid) if oid else None

    def roof_at(self, tx, ty):
        oid = self.roofs.get((tx, ty))
        return self.objects.get(oid) if oid else None

    def layer_of(self, kind):
        spec = OBJ_SPECS[kind]
        if spec.get("floor"):
            return self.floors
        if spec.get("roof"):
            return self.roofs
        return self.tile_obj

    def obj_blocks(self, obj):
        if not OBJ_SPECS[obj["kind"]]["block"]:
            return False
        if obj["kind"] in ("wood_door", "mech_door") and obj["state"] == "open":
            return False
        return True

    def is_shallow(self, tx, ty):
        """v1.0.0.3.4 kıyı: karaya komşu su karosu sığdır, içine girilir (yavaşlatır, ıslatır)."""
        if self.tile_at(tx, ty) != WATER or getattr(self, "depth", 0):
            return False
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if self.tile_at(tx + dx, ty + dy) not in (WATER, DEEP):
                return True
        return False

    def tile_blocked(self, tx, ty):
        t = self.tile_at(tx, ty)
        if t in BLOCKING_TILES:
            if t == WATER and self.is_shallow(tx, ty):
                obj = self.obj_at(tx, ty)
                return bool(obj and self.obj_blocks(obj))
            return True
        obj = self.obj_at(tx, ty)
        return bool(obj and self.obj_blocks(obj))

    # ---------------------------------------------------------------- v0.5.1 kenar duvarları
    WALL_T = 12.0                                   # duvar kalınlığı (dünya pikseli)
    WALL_FACE = 14.0                                # yatay duvarın ön yüzünün katı kısmı

    WALL_NB = (("s", 0, -1), ("w", -1, 0), ("n", 0, 1), ("e", 1, 0))
    WALL_DIAG = (("sw", -1, -1), ("se", 1, -1), ("nw", -1, 1), ("ne", 1, 1))

    def auto_wall_side(self, tx, ty):
        """v1.0.0 otomatik duvar kenarı (zemine göre, her çizimde yeniden hesaplanır):
        - Zeminli karo: zeminin bittiği BÜTÜN kenarlar (köşe karosunda L: örn. "sw").
        - Zeminsiz karo: zemine bakan kenarlar; yalnız çaprazda zemin varsa o köşede direk ("x" + köşe).
        - Hiç zemin yoksa karo ortası "c" (komşu duvarlarla kollarla bağlanır)."""
        fl = self.floor_at
        if fl(tx, ty) is not None:
            miss = "".join(sd for sd, dx, dy in self.WALL_NB if fl(tx + dx, ty + dy) is None)
            return miss or "c"
        face = "".join(sd for sd, dx, dy in self.WALL_NB if fl(tx + dx, ty + dy) is not None)
        if face:
            return face
        for sd, dx, dy in self.WALL_DIAG:
            if fl(tx + dx, ty + dy) is not None:
                return "x" + sd
        return "c"

    def wall_side(self, obj):
        """Duvarın kenar(lar)ı. Otomatik (ve eski kayıtlardaki ortadaki) duvarlar zemine göre hesaplanır."""
        if not obj:
            return "c"
        d = obj.get("data") or {}
        sd = d.get("side", "c")
        if d.get("auto") or sd == "c" and not d.get("manual"):
            return self.auto_wall_side(obj["tx"], obj["ty"])
        return sd

    def wall_rects(self, obj, sd=None):
        """Kenar duvarının çarpışma dikdörtgenleri [(x, y, w, h)]; merkez duvarda [] (bütün karo)."""
        sd = sd or self.wall_side(obj)
        if sd == "c":
            return []
        t, h = TILE, self.WALL_T / 2.0
        x, y = obj["tx"] * t, obj["ty"] * t
        if sd.startswith("x"):                       # köşe direği
            cx = x + (t if "e" in sd[1:] else 0)
            cy = y + (t if "n" in sd[1:] else 0)
            return [(cx - h, cy - h, 2 * h, 2 * h)]
        out = []
        f = self.WALL_FACE                            # v1.0.0.3.4: duvarın ön yüzü de katı (içinden geçilmiş gibi durmaz)
        for c in sd:
            if c == "s":
                out.append((x - h, y - h - f, t + 2 * h, 2 * h + f))
            elif c == "n":
                out.append((x - h, y + t - h - f, t + 2 * h, 2 * h + f))
            elif c == "w":
                out.append((x - h, y - h, 2 * h, t + 2 * h))
            elif c == "e":
                out.append((x + t - h, y - h, 2 * h, t + 2 * h))
        return out

    def wall_rect(self, obj):
        r = self.wall_rects(obj)
        return r[0] if r else None

    def collides(self, px, py, r, swim=False):
        """swim=True (oyuncu, v1.0.0.3.6): su, lav ve zehir gibi sıvı karolarına girilebilir."""
        t = TILE
        x0 = int((px - r) // t)
        x1 = int((px + r - 0.001) // t)
        y0 = int((py - r) // t)
        y1 = int((py + r - 0.001) // t)
        for ty in range(y0, y1 + 1):
            for tx in range(x0, x1 + 1):
                if self.tile_blocked(tx, ty):
                    if swim and self.tile_at(tx, ty) in _LIQ:
                        o = self.obj_at(tx, ty)
                        if not (o and self.obj_blocks(o)):
                            continue
                    o = self.obj_at(tx, ty)
                    if o and o["kind"] == "wood_wall" and self.wall_side(o) != "c" and \
                            self.tile_at(tx, ty) not in BLOCKING_TILES:
                        continue                    # kenar duvarı: aşağıda ince dikdörtgen olarak sınanır
                    return True
        for ty in range(y0 - 1, y1 + 2):           # kenar duvarları komşu karoya taşar
            for tx in range(x0 - 1, x1 + 2):
                o = self.obj_at(tx, ty)
                if o and o["kind"] == "wood_wall":
                    for rx, ry, rw, rh in self.wall_rects(o):
                        cx = min(max(px, rx), rx + rw)
                        cy = min(max(py, ry), ry + rh)
                        if (cx - px) ** 2 + (cy - py) ** 2 < r * r:
                            return True
        return False

    def water_near(self, px, py, dist):
        t = TILE
        for ty in range(int((py - dist) // t), int((py + dist) // t) + 1):
            for tx in range(int((px - dist) // t), int((px + dist) // t) + 1):
                if self.tile_at(tx, ty) in WATER_TILES:
                    cx = min(max(px, tx * t), tx * t + t)
                    cy = min(max(py, ty * t), ty * t + t)
                    if (cx - px) ** 2 + (cy - py) ** 2 <= dist * dist:
                        return True
        return False

    def tile_near(self, px, py, dist, kinds):
        t = TILE
        for ty in range(int((py - dist) // t), int((py + dist) // t) + 1):
            for tx in range(int((px - dist) // t), int((px + dist) // t) + 1):
                if self.tile_at(tx, ty) in kinds:
                    cx = min(max(px, tx * t), tx * t + t)
                    cy = min(max(py, ty * t), ty * t + t)
                    if (cx - px) ** 2 + (cy - py) ** 2 <= dist * dist:
                        return True
        return False

    # ------------------------------------------------------------ değişiklik
    def mark_changed(self, obj):
        if obj["id"].startswith("g:"):
            self.modified.add(obj["id"])

    def remove_object(self, obj):
        oid = obj["id"]
        self.objects.pop(oid, None)
        key = (obj["tx"], obj["ty"])
        layer = self.layer_of(obj["kind"])
        if layer.get(key) == oid:
            del layer[key]
        self.lit_campfires.discard(oid)
        self.lamps.discard(oid)
        self.glows.discard(oid)
        if oid.startswith("g:"):
            self.modified.discard(oid)
            self.removed.add(oid)

    def change_kind(self, obj, kind):
        obj["kind"] = kind
        obj["hp"] = OBJ_SPECS[kind]["hp"]
        self.mark_changed(obj)

    def can_place(self, kind, tx, ty):
        if not self.in_bounds(tx, ty) or self.tile_at(tx, ty) in BLOCKING_TILES:
            return False
        if kind in ("minecart", "rail_stop", "cargo_wagon"):
            f = self.floor_at(tx, ty)
            return bool(f and f["kind"] == "rail") and (tx, ty) not in self.tile_obj
        if OBJ_SPECS[kind].get("floor"):
            return (tx, ty) not in self.floors and not self._blocking_natural(tx, ty)
        if OBJ_SPECS[kind].get("roof"):
            return (tx, ty) not in self.roofs and not self._blocking_natural(tx, ty)
        return (tx, ty) not in self.tile_obj

    def _blocking_natural(self, tx, ty):
        obj = self.obj_at(tx, ty)
        return bool(obj and obj["kind"] not in STRUCTURES and self.obj_blocks(obj))

    def place(self, kind, tx, ty, rot=0, side=None):
        oid = "p%d" % self.next_id
        self.next_id += 1
        obj = self._new_obj(oid, kind, tx, ty)
        if kind in ROTATABLE:
            obj["rot"] = rot % 2
        if kind == "wood_wall" and side:
            obj["data"]["side"] = side
        if kind in ("wood_door", "mech_door"):
            obj["state"] = "closed"
        if kind in STORAGE:
            obj["data"]["items"] = [None] * STORAGE[kind]
        if kind == "campfire":
            obj["data"]["fuel"] = 0.0
        if OBJ_SPECS[kind].get("floor"):            # v1.0.0.3.4: zeminin altında bitki kalmaz / büyümez
            nat = self.obj_at(tx, ty)
            if nat is not None and nat["kind"] not in STRUCTURES and not self.obj_blocks(nat):
                self.remove_object(nat)
        self.objects[oid] = obj
        self.layer_of(kind)[(tx, ty)] = oid
        if kind == "lamp":
            self.lamps.add(oid)
        if kind in GLOW_KINDS:
            self.glows.add(oid)
        return obj

    def is_rail(self, tx, ty):
        f = self.floor_at(tx, ty)
        return bool(f and f["kind"] == "rail")

    def rail_mask(self, tx, ty):
        """(sol, sağ, alt, üst) ray komşuları."""
        return (self.is_rail(tx - 1, ty), self.is_rail(tx + 1, ty), self.is_rail(tx, ty - 1), self.is_rail(tx, ty + 1))

    def move_object(self, obj, tx, ty):
        layer = self.layer_of(obj["kind"])
        if layer.get((obj["tx"], obj["ty"])) == obj["id"]:
            del layer[(obj["tx"], obj["ty"])]
        obj["tx"], obj["ty"] = tx, ty
        layer[(tx, ty)] = obj["id"]

    def wall_mask(self, tx, ty):
        """Duvar/kapı komşuları: (sol, sağ, alt, üst) birleşimi için (yalnızca karo ortasındaki duvarlar)."""
        def is_wall(x, y):
            o = self.obj_at(x, y)
            return bool(o and o["kind"] in ("wood_wall", "wood_door") and
                        (o["kind"] == "wood_door" or self.wall_side(o) == "c"))
        return (is_wall(tx - 1, ty), is_wall(tx + 1, ty), is_wall(tx, ty - 1), is_wall(tx, ty + 1))

    def fence_mask(self, tx, ty):
        def is_f(x, y):
            o = self.obj_at(x, y)
            return bool(o and o["kind"] in ("wood_fence", "wood_door"))
        return (is_f(tx - 1, ty), is_f(tx + 1, ty), is_f(tx, ty - 1), is_f(tx, ty + 1))

    def enclosed(self, tx, ty, limit=150):
        """Oyuncunun bulunduğu alan duvarlarla çevrili mi? (taşma dolgusu, en fazla limit karo)"""
        seen = {(tx, ty)}
        stack = [(tx, ty)]
        while stack:
            x, y = stack.pop()
            for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if (nx, ny) in seen:
                    continue
                o = self.obj_at(nx, ny)
                if o and o["kind"] in ("wood_wall", "wood_door") and self.obj_blocks(o):
                    continue
                if self.tile_at(nx, ny) in BLOCKING_TILES:
                    return False, len(seen)   # su kenarı kapalı alan sayılmaz
                seen.add((nx, ny))
                if len(seen) > limit:
                    return False, len(seen)
                stack.append((nx, ny))
        return True, seen

    def roof_coverage(self, tiles):
        if not tiles:
            return 0.0
        return sum(1 for t in tiles if t in self.roofs) / float(len(tiles))

    def update_campfires(self, dt):
        for oid in list(self.lit_campfires):
            obj = self.objects.get(oid)
            if not obj:
                self.lit_campfires.discard(oid)
                continue
            obj["data"]["fuel"] = max(0.0, obj["data"].get("fuel", 0.0) - dt)
            if obj["data"]["fuel"] <= 0:
                obj["state"] = ""
                self.lit_campfires.discard(oid)

    def light_sources(self):
        """(x, y, yarıçap) — kamp ateşleri ve fenerler."""
        from .config import CAMPFIRE_LIGHT
        for oid in self.lit_campfires:
            obj = self.objects[oid]
            yield (obj["tx"] + 0.5) * TILE, (obj["ty"] + 0.5) * TILE, CAMPFIRE_LIGHT
        for oid in self.lamps:
            obj = self.objects.get(oid)
            if obj:
                yield (obj["tx"] + 0.5) * TILE, (obj["ty"] + 0.8) * TILE, LAMP_LIGHT
        for oid in self.glows:
            obj = self.objects.get(oid)
            if obj and obj["kind"] in GLOW_KINDS:
                # 1.0.0.4: doğa nesnesi olmayan ışıklı yapılar (Işınlanma İstasyonu) NATURE'da yok
                lr = (NATURE.get(obj["kind"]) or OBJ_SPECS.get(obj["kind"]) or {}).get("light") or 90
                if obj["data"].get("on") and obj["kind"].startswith("living_"):      # 1.0.0.4.1: etkin canlı maden
                    lr = 108.0
                yield (obj["tx"] + 0.5) * TILE, (obj["ty"] + 0.6) * TILE, lr

    # ------------------------------------------------------------ yenilenme
    def schedule(self, now, delay, oid, action):
        self.regrow.append([now + delay, oid, action])

    def update_regrowth(self, now, occupied):
        """occupied(tx, ty) -> oyuncu/canlı orada mı. Zamanı gelen kaynakları yeniler."""
        if not self.regrow:
            return []
        done, keep, grown = [], [], []
        for entry in self.regrow:
            (done if entry[0] <= now else keep).append(entry)
        for entry in done:
            due, oid, action = entry
            if action == "respawn":
                if oid not in self.removed:
                    continue
                _, tx, ty = oid.split(":")
                tx, ty = int(tx), int(ty)
                if (tx, ty) in self.tile_obj or (tx, ty) in self.floors or occupied(tx, ty):
                    entry[0] = now + 30.0   # yer müsait değil, sonra tekrar dene
                    keep.append(entry)
                    continue
                obj = self.gen_object(tx, ty)
                if obj:
                    self.removed.discard(oid)
                    self.objects[oid] = obj
                    self.tile_obj[(tx, ty)] = oid
                    if obj["kind"] in GLOW_KINDS:
                        self.glows.add(oid)
                    ids = self.chunk_objs.get(self.chunk_of(tx, ty))
                    if ids is not None:
                        ids.append(oid)
                    else:
                        self.modified.add(oid)   # yüklü değilse bellekte tut
                    grown.append(obj)
            else:
                obj = self.objects.get(oid)
                if not obj:
                    continue
                if action == "tree" and obj["kind"] == "stump":
                    if (obj["tx"], obj["ty"]) in self.floors:      # v1.0.0.3.4: zemin üstünde ağaç büyümez
                        continue
                    if occupied(obj["tx"], obj["ty"]):
                        entry[0] = now + 30.0
                        keep.append(entry)
                        continue
                    self.change_kind(obj, obj["data"].pop("was", "tree"))
                    grown.append(obj)
                elif action == "bush" and obj["kind"] in BUSH_KINDS and obj["state"] != "berries":
                    obj["state"] = "berries"
                    self.mark_changed(obj)
                    grown.append(obj)
        self.regrow = keep
        return grown

    # ------------------------------------------------------------ yerdeki eşyalar
    def spawn_drop(self, slot, x, y, delay=0.4, vx=0.0, vy=0.0):
        item_id, n = slot[0], slot[1]
        if len(slot) < 3:
            for d in self.drops:   # yakındaki aynı eşyayla birleştir
                if (d["item"] == item_id and "dur" not in d and d["pop"] <= 0 and
                        (d["x"] - x) ** 2 + (d["y"] - y) ** 2 < 24 ** 2):
                    d["n"] += n
                    return d
        d = {"id": self.next_drop_id, "item": item_id, "n": n, "x": x, "y": y,
             "delay": delay, "pop": 0.35, "vx": vx, "vy": vy}
        if len(slot) > 2:
            d["dur"] = slot[2]
        if len(slot) > 3 and isinstance(slot[3], dict):
            d["meta"] = dict(slot[3])
        self.next_drop_id += 1
        self.drops.append(d)
        if len(self.drops) > MAX_DROPS:   # en eski küçük yığın birleşir değil, kaldırılır
            self.drops.pop(0)
        return d

    def update_drops(self, dt):
        for d in self.drops:
            if d["delay"] > 0:
                d["delay"] -= dt
            if d["pop"] > 0:
                d["pop"] -= dt
                nx, ny = d["x"] + d["vx"] * dt, d["y"] + d["vy"] * dt
                if not self.collides(nx, ny, 4):
                    d["x"], d["y"] = nx, ny

    # ------------------------------------------------------------ kayıt
    def to_save(self):
        modified = {oid: self.objects[oid] for oid in self.modified if oid in self.objects}
        placed = [o for oid, o in self.objects.items() if oid.startswith("p")]
        return {"seed": self.seed, "next_id": self.next_id, "gen_version": self.gen_version,
                "spawn_tile": list(self.spawn_tile),
                "explored": sorted(list(c) for c in self.explored),
                "chunk_rev": self._revs_dump(),
                "tile_over": [[k[0], k[1], v] for k, v in self.tile_over.items()],
                "biome_over": [[k[0], k[1], v] for k, v in self.__dict__.get("biome_over", {}).items()],
                "modified": modified, "removed": sorted(self.removed),
                "placed": placed,
                "drops": [{k: d[k] for k in ("item", "n", "x", "y", "dur", "meta") if k in d} for d in self.drops],
                "regrow": self.regrow}

    def _revs_dump(self):
        out = {}
        for c in self.explored:
            out.setdefault(str(self.chunk_rev.get(c, BIOME_REV)), []).append(list(c))
        return out

    def apply_save(self, data):
        for x, y, t in data.get("tile_over", []):
            self.set_tile(int(x), int(y), int(t))
        bo = {(int(x), int(y)): b for x, y, b in data.get("biome_over", []) if isinstance(b, str)}
        if bo:
            self.biome_over = bo
        self.explored.update(tuple(c) for c in data.get("explored", []))
        for oid in data.get("removed", []):
            obj = self.objects.get(oid)
            if obj:
                self.remove_object(obj)
            self.removed.add(oid)
        for oid, saved in data.get("modified", {}).items():
            if saved.get("kind") not in OBJ_SPECS:
                continue
            obj = self.objects.get(oid)
            if obj:
                obj.update(saved)
            else:                      # yüklü olmayan chunk'taki değişmiş nesne
                obj = dict(saved)
                obj.setdefault("data", {})
                self.objects[oid] = obj
                self.tile_obj[(obj["tx"], obj["ty"])] = oid
            self.modified.add(oid)
        for saved in data.get("placed", []):
            kind = saved.get("kind")
            if kind not in OBJ_SPECS:
                continue
            obj = dict(saved)
            obj.setdefault("data", {})
            self.objects[obj["id"]] = obj
            key = (obj["tx"], obj["ty"])
            self.layer_of(kind)[key] = obj["id"]
            if kind == "lamp":
                self.lamps.add(obj["id"])
            if kind in GLOW_KINDS:
                self.glows.add(obj["id"])
            if kind == "campfire" and obj["state"] == "lit":
                self.lit_campfires.add(obj["id"])
        self.next_id = max(self.next_id, int(data.get("next_id", 1)))
        from .items import ITEMS
        for d in data.get("drops", []):
            if d.get("item") in ITEMS and int(d.get("n", 0)) > 0:
                slot = [d["item"], int(d["n"])] + ([int(d["dur"])] if "dur" in d else []) + \
                    ([dict(d["meta"])] if isinstance(d.get("meta"), dict) and "dur" in d else [])
                self.spawn_drop(slot, float(d["x"]), float(d["y"]), delay=0.0)
                self.drops[-1]["pop"] = 0
        self.regrow = [list(e) for e in data.get("regrow", []) if len(e) == 3]
