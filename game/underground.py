"""Yeraltı dünyası (v0.2.0).

Yapı: yüzey (katman 0) + 5 yeraltı katmanı. Her katman, World'ün bir alt sınıfı olan ayrı bir
CaveLayer'dır; chunk, nesne, değişiklik, kayıt ve ışık altyapısının tamamını yüzeyle paylaşır.
Katmanlar aynı (tx, ty) koordinat sistemini kullanır: bir mağara girişi ya da çukur, alttaki
katmanda tam aynı noktaya iner. Varış noktası her zaman açılır (oyuncu taşa gömülmez) ve oraya
yukarı çıkış ipi konur; böylece aynı geçitten geri dönülebilir.

Katmanlar arası sınırlar keskin değil: geçişler doğal çukurlar ve iplerle olur; derinlikle
mağaralar genişler, tehlikeler ve kaynakların değeri artar."""

import math

from .biomes import (BIOMES, CAVE_FLOOR, CAVE_WALL, DIRT_FLOOR, CRYSTAL_FLOOR, ANCIENT_FLOOR, ANCIENT_WALL,
                     SECRET_WALL, GAS_FLOOR, CRACKED, RUBBLE, DEEP_FLOOR, WATER, DEEP, ICE, LAVA, MYCEL, flora_pick)
from .world import World, derive_seed, fbm, hash2

MAX_DEPTH = 5
CAVE_REV = 2          # 2: v1.0.0 mantar mağaraları, terk edilmiş madenler
DEPTH_NAMES = {0: "Yüzey", 1: "Yüzey Altı", 2: "Sığ Madenler", 3: "Derin Mağaralar", 4: "Antik Yeraltı",
               5: "Özel Derinlik Bölgeleri"}

from .ores import ORES, ORE_KIND, VEIN_SIZES

# ------------------------------------------------------------------ ganimet tabloları (derinliğe uygun)
LOOT = {
    1: [("torch", 2, 4), ("rope", 1, 3), ("berry", 2, 5), ("copper_ore", 2, 4), ("coal", 2, 5), ("bandage", 1, 2)],
    2: [("torch", 2, 5), ("iron_ore", 2, 4), ("coal", 3, 6), ("cooked_meat", 1, 3), ("silver_ore", 1, 2),
        ("recipe_scroll", 1, 1)],
    3: [("silver_ore", 1, 3), ("gold_ore", 1, 3), ("amethyst", 1, 2), ("antidote", 1, 2), ("recipe_scroll", 1, 1),
        ("ancient_coin", 1, 3)],
    4: [("gold_ore", 2, 4), ("ancient_coin", 2, 6), ("relic", 1, 1), ("emerald", 1, 1), ("ruby", 1, 1),
        ("recipe_scroll", 1, 1)],
    5: [("diamond", 1, 1), ("sapphire", 1, 2), ("relic", 1, 1), ("starstone", 1, 1), ("ancient_coin", 3, 8)],
}


def loot_for(depth, rng, rolls=4):
    table = LOOT[max(1, min(MAX_DEPTH, depth))]
    out = {}
    for _ in range(rolls):
        item, lo, hi = table[rng.randrange(len(table))]
        out[item] = out.get(item, 0) + rng.randint(lo, hi)
    return out


class _CaveLayerBase(World):
    """Bir yeraltı katmanı. Yüzeyle aynı koordinatlar; kendi üretim kuralları."""

    def __init__(self, seed, depth, surface=None, saved=None):
        self.depth = int(depth)
        self.surface = surface
        k = "cave%d-" % self.depth
        self.c_a = derive_seed(seed, k + "tunnel-a")
        self.c_b = derive_seed(seed, k + "tunnel-b")
        self.c_room = derive_seed(seed, k + "rooms")
        self.c_water = derive_seed(seed, k + "water")
        self.c_gas = derive_seed(seed, k + "gas")
        self.c_crack = derive_seed(seed, k + "crack")
        self.c_obj = derive_seed(seed, k + "objects")
        self.c_vein = derive_seed(seed, k + "veins")
        self.c_region = derive_seed(seed, "cave-regions")        # özel bölgeler katmanlar arası tutarlı
        self.c_secret = derive_seed(seed, k + "secret")
        self.c_hole = derive_seed(seed, k + "holes")
        self.c_mush = derive_seed(seed, "cave-mushroom")           # v1.0.0 mantar mağaraları
        self.c_mine = derive_seed(seed, k + "old-mines")           # v1.0.0 terk edilmiş madenler
        data = dict(saved or {})
        data["spawn_tile"] = [0, 0]                # yeraltında doğuş noktası aranmaz
        # v1.0.0 mağara revizyonu: eski kayıtta keşfedilmiş chunk'lar eski kurallarla üretilmeye devam eder
        if saved and saved.get("cave_rev", 1) < CAVE_REV:
            self.old_chunks = {tuple(c) for c in saved.get("explored", [])}
        else:
            self.old_chunks = {tuple(c) for c in (saved or {}).get("cave_old", [])}
        super().__init__(seed, None, 0.0, saved=data)
        self.chunk_rev = {}

    def new_gen(self, tx, ty):
        return (tx >> 4, ty >> 4) not in self.old_chunks

    def to_save(self):
        d = super().to_save()
        d["cave_rev"] = CAVE_REV
        d["cave_old"] = sorted(list(c) for c in self.old_chunks)
        return d

    # ------------------------------------------------------------ v1.0.0 terk edilmiş maden koridorları
    def mine_at(self, tx, ty):
        """Sığ Madenler (2) ve Derin Mağaralar (3): 64x64 hücre başına en fazla bir düz koridor.
        Dönüş: None ya da 'floor' / 'rail' / 'support' / 'chest' / 'cart_stop'."""
        if self.depth not in (2, 3) or not self.new_gen(tx, ty):
            return None
        cs = 64
        cx, cy = tx // cs, ty // cs
        if hash2(self.c_mine, cx, cy) > 0.42:
            return None
        horiz = hash2(self.c_mine + 1, cx, cy) < 0.5
        ln = 22 + int(hash2(self.c_mine + 2, cx, cy) * 18)
        a0 = cx * cs + 6 if horiz else cy * cs + 6
        b0 = (cy * cs + 12 + int(hash2(self.c_mine + 3, cx, cy) * 40)) if horiz else \
             (cx * cs + 12 + int(hash2(self.c_mine + 3, cx, cy) * 40))
        a, b = (tx, ty) if horiz else (ty, tx)
        if not (a0 <= a < a0 + ln and b0 - 1 <= b <= b0 + 1):
            return None
        k = a - a0
        if b == b0:
            if k == ln - 1:
                return "chest"
            if k == 0:
                return "cart_stop"
            return "rail"
        if k % 5 == 2:
            return "support"
        return "floor"

    # ------------------------------------------------------------ revizyon / biyom
    def rev_at(self, tx, ty):
        return 5

    def load_revisions(self, saved):
        pass

    def biome_at(self, tx, ty):
        d = self.depth
        if 2 <= d <= 4 and self.new_gen(tx, ty):            # v1.0.0 mantar mağaraları (mantar ormanı altında sık)
            m = fbm(self.c_mush, tx, ty, 110.0, 2)
            surf = self.surface.biome_at(tx, ty) if self.surface is not None and m > 0.6 else None
            if m > (0.6 if surf == "mushroom_forest" else 0.71):
                return "mushroom_caverns"
        if d >= 3:
            r = self._stretch(fbm(self.c_region, tx, ty, 150.0, 2))
            if d == 5:
                if r < 0.38:
                    return "crystal_caverns"
                if r > 0.64:
                    return "frozen_caverns"
                return "cave_5"
            if r > 0.86:
                return "crystal_caverns"
            if r < 0.12:
                return "frozen_caverns"
        return "cave_%d" % d

    def planned_biome_at(self, tx, ty):
        return self.biome_at(tx, ty)

    # ------------------------------------------------------------ gizli odalar (katman 3+)
    def _secret_room(self, tx, ty):
        """Hücre başına en fazla bir gizli oda: dikdörtgen antik oda, tek çatlak duvar girişi."""
        if self.depth < 3:
            return None, None
        cs = 48
        cx, cy = tx // cs, ty // cs
        h = hash2(self.c_secret, cx, cy)
        if h > (0.35 if self.depth >= 4 else 0.18):
            return None, None
        w = 5 + int(hash2(self.c_secret + 1, cx, cy) * 4)
        hgt = 4 + int(hash2(self.c_secret + 2, cx, cy) * 3)
        x0 = cx * cs + 6 + int(hash2(self.c_secret + 3, cx, cy) * (cs - w - 12))
        y0 = cy * cs + 6 + int(hash2(self.c_secret + 4, cx, cy) * (cs - hgt - 12))
        if not (x0 - 1 <= tx <= x0 + w and y0 - 1 <= ty <= y0 + hgt):
            return None, None
        info = (x0, y0, w, hgt)
        if tx in (x0 - 1, x0 + w) or ty in (y0 - 1, y0 + hgt):
            door = (x0 + w // 2, y0 - 1)          # güney duvarında tek çatlak geçit
            return (SECRET_WALL if (tx, ty) == door else ANCIENT_WALL), info
        return ANCIENT_FLOOR, info

    def secret_room_center(self, tx, ty):
        t, info = self._secret_room(tx, ty)
        if info is None:
            return None
        x0, y0, w, hgt = info
        return x0 + w // 2, y0 + hgt // 2

    # ------------------------------------------------------------ arazi
    def gen_tile(self, tx, ty):
        t, _ = self._secret_room(tx, ty)
        if t is not None:
            return t
        if self.mine_at(tx, ty):
            return DIRT_FLOOR                     # eski maden koridoru (ahşap destekli)
        d = self.depth
        n1 = fbm(self.c_a, tx, ty, 30.0 + 4 * d, 2)
        n2 = fbm(self.c_b, tx, ty, 19.0, 2)
        tunnel = abs(n1 - 0.5) < 0.034 + 0.005 * d or abs(n2 - 0.5) < 0.022
        room = fbm(self.c_room, tx, ty, 34.0 + 6 * d, 3)
        chamber = room > 0.63 - 0.015 * d
        if not (tunnel or chamber):
            return CAVE_WALL
        if chamber and not tunnel and hash2(self.c_obj + 7, tx, ty) < 0.018:
            return CAVE_WALL                       # kaya sütunu
        biome = self.biome_at(tx, ty)
        frozen = biome == "frozen_caverns"
        if chamber:
            wv = fbm(self.c_water, tx, ty, 26.0, 2)
            if wv < 0.31:
                if frozen:
                    return ICE                     # donmuş yeraltı gölü
                return DEEP if (wv < 0.27 and d >= 2) else WATER
            if d >= 3 and wv > 0.8 and not frozen and biome != "crystal_caverns":
                return LAVA                        # derinlerde küçük lav havuzları
        if chamber and not frozen:                     # v1.0.0.3.6: nadir mor (mana) ve derinde siyah göletler
            from .v1036_fluids import pool_tile
            pt = pool_tile(self, tx, ty, biome, d)
            if pt is not None:
                return pt
        if d >= 2 and not frozen and fbm(self.c_gas, tx, ty, 22.0, 2) > 0.775 - 0.008 * d:
            return GAS_FLOOR
        if d >= 2 and fbm(self.c_crack, tx, ty, 11.0, 2) > 0.77:
            return CRACKED
        if biome == "crystal_caverns":
            return CRYSTAL_FLOOR
        if biome == "mushroom_caverns":
            return MYCEL
        if frozen:
            return ICE
        if d == 1:
            return DIRT_FLOOR if fbm(self.c_room + 3, tx, ty, 16.0, 2) > 0.45 else CAVE_FLOOR
        if d == 2:
            return CAVE_FLOOR
        if d == 4 and fbm(self.c_room + 5, tx, ty, 24.0, 2) > 0.56:
            return ANCIENT_FLOOR                  # eski yapı kalıntıları
        return DEEP_FLOOR

    # ------------------------------------------------------------ nesneler
    def _vein(self, tx, ty):
        """Doğal cevher damarı: 10×10 hücre başına bir merkez, boyuta göre yarıçap."""
        cs = 10
        best = None
        for cx in (tx // cs - 1, tx // cs, tx // cs + 1):
            for cy in (ty // cs - 1, ty // cs, ty // cs + 1):
                h = hash2(self.c_vein, cx, cy)
                if h > min(0.6, 0.34 * getattr(self.surface, "ore_mult", 1.0)):     # v1.0.0 maden bolluğu
                    continue
                ore = self._vein_ore(cx, cy)
                if ore is None:
                    continue
                s = hash2(self.c_vein + 1, cx, cy)
                rad = next(r for p, r, _ in VEIN_SIZES if s <= p)
                if ORES[ore]["rarity"] in ("Destansı", "Efsanevi"):
                    rad = min(rad, 2.2)            # nadirler küçük damar
                ox = cx * cs + hash2(self.c_vein + 2, cx, cy) * cs
                oy = cy * cs + hash2(self.c_vein + 3, cx, cy) * cs
                dd = math.hypot(tx + 0.5 - ox, ty + 0.5 - oy)
                if dd < rad and (best is None or dd < best[1]):
                    best = (ore, dd)
        return best[0] if best else None

    def _vein_ore(self, cx, cy):
        cache = self.__dict__.setdefault("_veincache", {})
        key = (cx, cy)
        if key in cache:
            return cache[key]
        if len(cache) > 20000:
            cache.clear()
        tx, ty = cx * 10 + 5, cy * 10 + 5
        biome = self.biome_at(tx, ty)
        surf = self.surface.biome_at(tx, ty) if self.surface is not None else None
        opts = []
        for oid, o in ORES.items():
            w = o["depths"].get(self.depth, 0.0)
            if biome in o.get("special", {}):
                w = max(w, 0.0) + o["special"][biome]
            if w > 0 and surf:
                w *= o.get("surface", {}).get(surf, 1.0)
            if w > 0:
                opts.append((oid, w))
        ore = None
        if opts:
            r = hash2(self.c_vein + 4, cx, cy) * sum(w for _, w in opts)
            for oid, w in opts:
                r -= w
                if r <= 0:
                    ore = oid
                    break
            ore = ore or opts[-1][0]
        cache[key] = ore
        return ore

    def hole_at(self, tx, ty):
        """Bir alt katmana inen doğal çukur adayı (24×24 hücre başına en fazla bir)."""
        if self.depth >= MAX_DEPTH:
            return False
        cs = 24
        cx, cy = tx // cs, ty // cs
        if hash2(self.c_hole, cx, cy) > 0.55:
            return False
        hx = cx * cs + 3 + int(hash2(self.c_hole + 1, cx, cy) * (cs - 6))
        hy = cy * cs + 3 + int(hash2(self.c_hole + 2, cx, cy) * (cs - 6))
        return (tx, ty) == (hx, hy)

    def nest_at(self, tx, ty):
        cs = 64
        cx, cy = tx // cs, ty // cs
        if hash2(self.c_hole + 7, cx, cy) > 0.4:
            return False
        nx = cx * cs + 8 + int(hash2(self.c_hole + 8, cx, cy) * (cs - 16))
        ny = cy * cs + 8 + int(hash2(self.c_hole + 9, cx, cy) * (cs - 16))
        return (tx, ty) == (nx, ny)

    def gen_object_kind(self, tx, ty, tile):
        if tile in (CAVE_WALL, ANCIENT_WALL, SECRET_WALL, WATER, DEEP, LAVA, RUBBLE):
            return None
        if self.hole_at(tx, ty):
            return "cave_hole"
        c = self.secret_room_center(tx, ty)
        if c is not None:
            if (tx, ty) == c:
                return "old_chest"                 # gizli odanın hazinesi
            if (tx, ty) == (c[0] - 2, c[1]) and self.depth >= 4 and hash2(self.c_secret + 9, c[0], c[1]) < 0.6:
                return "golem_altar"               # boss: Taş Golem'in sunağı
            if (tx, ty) == (c[0] + 1, c[1]) and self.depth >= 4:
                return "artifact_pile"
            return None
        mine = self.mine_at(tx, ty)
        if mine:
            return {"rail": "rail", "support": "mine_support", "chest": "old_chest", "cart_stop": "rail_stop"}.get(mine)
        if self.depth == 3 and self.nest_at(tx, ty):
            return "spider_nest"                   # boss: Kraliçe Örümcek'in yuvası
        ore = self._vein(tx, ty)
        if ore and hash2(self.c_obj, tx, ty) < 0.62:
            return ORE_KIND[ore]
        r = hash2(self.c_obj + 1, tx, ty)
        if r < (0.0005 + 0.0002 * self.depth):
            return "old_chest"                    # terk edilmiş sandık
        return flora_pick(self.biome_at(tx, ty), tile, hash2(self.c_obj + 2, tx, ty))

    # ------------------------------------------------------------ geçiş noktası açma
    def carve_landing(self, tx, ty, r=2):
        """Varış noktasını açar (oyuncu taşa gömülmez); değişiklik kayda geçer."""
        ground = BIOMES[self.biome_at(tx, ty)].get("ground", [CAVE_FLOOR])[0]
        if ground in (ICE,):
            ground = CAVE_FLOOR
        if self.depth == 1:
            ground = DIRT_FLOOR
        for y in range(ty - r, ty + r + 1):
            for x in range(tx - r, tx + r + 1):
                if (x - tx) ** 2 + (y - ty) ** 2 > r * r + 1:
                    continue
                if self.tile_at(x, y) in (CAVE_WALL, WATER, DEEP, LAVA, RUBBLE, GAS_FLOOR, CRACKED, ANCIENT_WALL,
                                          SECRET_WALL):
                    self.set_tile(x, y, ground)
                o = self.obj_at(x, y)
                if o and o["kind"] not in ("cave_up",) and (o["id"].startswith("g:") or (x, y) == (tx, ty)
                                                            and o["kind"] != "cargo_platform"):
                    self.remove_object(o)               # 1.0.0.4.1: çevredeki oyuncu yapıları (sandık vb.) silinmez

    def find_kind_near(self, kind, tx, ty, r=3):
        for y in range(ty - r, ty + r + 1):
            for x in range(tx - r, tx + r + 1):
                o = self.obj_at(x, y)
                if o and o["kind"] == kind:
                    return o
        return None


# ---------------------------------------------------------------------- v1.0.0.3.5 özel mağara türleri
from .special_caves import SpecialCaveMixin, SPECIAL_CAVE_REV  # noqa: E402


class CaveLayer(SpecialCaveMixin, _CaveLayerBase):
    """v1.0.0 Final §3.2–3.3: lav, buz, göl, kalıntı, derin karanlık ve nadir özel mağaralar. Eski kayıtta
    keşfedilmiş chunk'lar eski kurallarla üretilmeye devam eder (oyuncunun gördüğü yer değişmez)."""

    def __init__(self, seed, depth, surface=None, saved=None):
        sv = saved or {}
        if saved and int(saved.get("sc_rev", 0)) < SPECIAL_CAVE_REV:
            self.special_old = {tuple(c) for c in sv.get("explored", [])} | {tuple(c) for c in sv.get("cave_old", [])}
        else:
            self.special_old = {tuple(c) for c in sv.get("sc_old", [])}
        super().__init__(seed, depth, surface, saved)

    def to_save(self):
        d = super().to_save()
        d["sc_rev"] = SPECIAL_CAVE_REV
        d["sc_old"] = sorted(list(c) for c in self.special_old)
        return d
