"""1.0.0.4.1 zehirli mineral gazı; 1.0.0.4.3'te Köz, Damla, Kıvılcım ve Zehir cevherleri kalktı (kullanıcı 2026-12-28).

* Uranyum cevheri çevresine zehirli gaz yayar; Gaz Maskesi korur, cevher kırılınca gaz kalkar.
* Eski kayıtta 1.0.0.4.1–1.0.0.4.2 ile gezilmiş bölümlerdeki kümeler aynı yerde, yeni karşılığıyla durur (NOW). Saf Python."""

from ..config import TILE
from ..world import derive_seed, hash2

# eski kümelerin yeri: kat ağırlıkları değişirse eski dünyalar kayar, dokunma
KINDS = {
    "living_heat": {"depths": {2: 1.0, 3: 1.4, 4: 1.6, 5: 1.2}},
    "living_water": {"depths": {1: 1.6, 2: 1.4, 3: 1.4, 4: 0.8}},
    "living_energy": {"depths": {3: 0.9, 4: 1.1, 5: 1.6}},
    "toxic_ore": {"depths": {2: 0.8, 3: 1.0, 4: 1.3, 5: 1.2}},
}
NOW = {"living_heat": "ore_coal", "living_water": "ore_sapphire", "living_energy": "ore_uranium", "toxic_ore": "ore_uranium"}
CELL = 16
CHANCE = 0.24                       # 16×16 karoluk hücrede bir küme olasılığı
GAS = "toxic_gas"
GAS_R = 2.7                         # karo
GAS_DMG = 2.0                       # saniyede


def register():
    from .. import v1036_fluids as F
    from ..v1037 import liquids37 as LQ
    F.GASES[GAS] = {"name": "Zehirli maden gazı", "color": (0.52, 0.86, 0.22),
                    "text": "canın azalıyor, Gaz Maskesi tak ya da uzaklaş"}
    LQ.HARMFUL.add(GAS)
    from .. import entities as E
    E.SOFT_FLASH_CAUSES = frozenset(E.SOFT_FLASH_CAUSES) | {"Zehirli maden", "Sıcak bölge"}


# ---------------------------------------------------------------------- dünya üretimi
def _seed(layer):
    s = layer.__dict__.get("_l41s")
    if s is None:
        s = layer.__dict__["_l41s"] = derive_seed(layer.seed, "cave%d-living41" % layer.depth)
    return s


def _pick(layer, h):
    row = [(k, d["depths"].get(layer.depth, 0.0)) for k, d in KINDS.items()]
    h *= sum(w for _, w in row)
    for k, w in row:
        h -= w
        if w and h <= 0:
            return k
    return next((k for k, w in row if w), None)


def cluster(layer, cx, cy, gen):
    """Hücredeki küme: {(tx, ty): tür}. gen(tx, ty) → (karo, var olan nesne türü)."""
    cache = layer.__dict__.setdefault("_l41", {})
    key = (cx, cy)
    m = cache.get(key)
    if m is not None:
        return m
    if len(cache) > 4000:
        cache.clear()
    m = cache[key] = {}
    s = _seed(layer)
    if hash2(s, cx, cy) >= CHANCE:
        return m
    from ..biomes import TILE_INFO, LAVA, WATER, DEEP, GAS_FLOOR, CRACKED
    kind = _pick(layer, hash2(s + 1, cx, cy))
    if kind is None:
        return m

    def free(x, y):
        t, o = gen(x, y)
        i = TILE_INFO.get(t)
        return o is None and i is not None and not i[1] and not i[2] and t not in (GAS_FLOOR, CRACKED)
    want = {"living_heat": (LAVA,), "living_water": (WATER, DEEP)}.get(kind, ())
    best = None
    for n in range(7):
        x = cx * CELL + int(hash2(s + 10 + n, cx, cy) * CELL)
        y = cy * CELL + int(hash2(s + 30 + n, cx, cy) * CELL)
        if not free(x, y):
            continue
        near = bool(want) and any(layer.gen_tile(x + i, y + j) in want for i, j in
                                  ((2, 0), (-2, 0), (0, 2), (0, -2), (1, 1), (-1, 1), (1, -1), (-1, -1)))
        if best is None or near:
            best = (x, y)
        if near or not want:
            break
    if best is None:
        return m
    m[best] = kind
    extra = 0 if kind == "toxic_ore" else int(hash2(s + 50, cx, cy) * 3)
    for i, j in ((1, 0), (0, 1), (-1, 0), (0, -1)):
        if extra <= 0:
            break
        c = (best[0] + i, best[1] + j)
        if hash2(s + 51, c[0], c[1]) < 0.6 and c[0] // CELL == cx and c[1] // CELL == cy and free(*c):
            m[c] = kind
            extra -= 1
    return m


def _install_gen():
    from .. import underground as U
    L = U.CaveLayer
    if getattr(L, "_m41", False):
        return
    L._m41 = True
    _init, _save, _go = L.__init__, L.to_save, L.gen_object_kind

    def __init__(self, seed, depth, surface=None, saved=None):
        old = ()
        if saved:                                          # eski kayıt: keşfedilmiş bölümler olduğu gibi kalır
            old = saved["m41_old"] if "m41_old" in saved else saved.get("explored", [])
        self.m41_old = {tuple(c) for c in old}
        _init(self, seed, depth, surface, saved)

    def to_save(self):
        d = _save(self)
        d["m41_old"] = sorted(list(c) for c in self.m41_old)
        return d

    def gen_object_kind(self, tx, ty, tile):
        k = _go(self, tx, ty, tile)
        c = (tx >> 4, ty >> 4)
        if k is not None or c in self.m41_old or c not in self.m43_old:
            return k                                       # 1.0.0.4.3: küme yalnız 1.0.0.4.1–2'de gezilen bölümlerde
        if self.mine_at(tx, ty) or self._secret_room(tx, ty)[0] is not None:
            return None

        def gen(x, y):
            t = self.gen_tile(x, y)
            if self.mine_at(x, y) or self._secret_room(x, y)[0] is not None:
                return t, "x"
            return t, _go(self, x, y, t)
        return NOW.get(cluster(self, tx // CELL, ty // CELL, gen).get((tx, ty)))
    L.__init__, L.to_save, L.gen_object_kind = __init__, to_save, gen_object_kind


# ---------------------------------------------------------------------- gaz
def _install_gas():
    from .. import v1036_fluids as F
    orig = F.gas_zones
    if getattr(orig, "_v1041", False):
        return

    def gas_zones(world, x0, y0, x1, y1):
        out = orig(world, x0, y0, x1, y1)
        if getattr(world, "depth", 0) >= 2 or world.__dict__.get("_tox41"):
            r = GAS_R * TILE
            for oid in world.glows:
                o = world.objects.get(oid)
                if o is None or o["kind"] != "ore_uranium":
                    continue
                x, y = (o["tx"] + 0.5) * TILE, (o["ty"] + 0.5) * TILE
                if x0 - r < x < x1 + r and y0 - r < y < y1 + r:
                    out.append((x, y, r, GAS))
        return out
    gas_zones._v1037 = gas_zones._v1041 = True
    F.gas_zones = gas_zones


# ---------------------------------------------------------------------- oyun
def install(Game):
    register()
    _install_gen()
    _install_gas()

    # ---- gaz şişesi: maden gazı şişeye girmez
    _flask = Game.use_gas_flask

    def use_gas_flask(self, slot_idx):
        from ..v1037.liquids37 import raw_gas_at
        self.world.__dict__["_mask_on"] = False
        if raw_gas_at(self.world, self.player.x, self.player.y) == GAS:
            self.msg("Maden gazı şişede durmuyor.", 2)
            return False
        return _flask(self, slot_idx)
    Game.use_gas_flask = use_gas_flask

    def mask_on41(self):
        m = self.equipment.get("accessory")
        return bool(m and m[0] == "gas_mask" and len(m) > 2 and m[2] > 0)
    Game.mask_on41 = mask_on41

    # ---- saniyede bir: her oyuncunun çevresi
    def living_second(self):
        from ..v1037.liquids37 import raw_gas_at
        for a in self.all_actors():
            with self.acting(a):
                if not self.depth or self.dead or harmless41(self) or not self.rules["needs"] or self.mask_on41():
                    continue
                p = self.player
                if raw_gas_at(self.world, p.x, p.y) == GAS:
                    p.damage(GAS_DMG * self.rules.get("hazard_mult", 1.0), "Zehirli maden")
    Game.living_second = living_second
    _sec = Game._v050_second

    def _v050_second(self):
        _sec(self)
        if not self.is_client:
            self.living_second()
    Game._v050_second = _v050_second


def harmless41(g):
    return bool(g.rules.get("creative")) or g.mode == "peaceful" or getattr(g, "ghost", False)
