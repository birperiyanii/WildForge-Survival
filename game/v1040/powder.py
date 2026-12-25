"""1.0.0.4 Tozlu Kar (kullanıcı 2026-12-24 23:14: "2" = yalnız yavaşlatır · "Dizine kadar batılmalı ama").

Karlı Orman, Karlı Dağlar ve Tundra'da öbek öbek. Yürüme ve koşma yavaşlar; hasar, tuzak ve ek soğuk yok. Oyuncu
dizine kadar, canlılar boyuna göre batar (çizim ui/v1040_powder.py). Küreklenince Tozlu Kar eşyası çıkar, elden geri
konur. Nesne üretimi Kar zemindeki gibi kalır, eski dünyalarda ağaç ve kayalar yerinden oynamaz."""

from ..items import ITEMS

POWDER = 57
ITEM = "powder_snow"
BIOMES = ("snowy_forest", "snowy_mountains", "tundra")
MOVE = 0.5
KNEE = 0.15          # gövde boyunun batan bölümü (oyuncu: diz)


def register():
    from .. import biomes as B
    from .. import world as W
    from .. import equipment as EQ
    from ..v1039.ground import RAISE_ITEMS
    if POWDER in B.TILE_INFO:
        return
    B.TILE_INFO[POWDER] = ("Tozlu Kar", False, False, MOVE)
    B.LAND_WALK.add(POWDER)
    W.ENTRANCE_TILES.add(POWDER)
    from ..v1037 import vehicles37 as V
    V.SNOWY.add(POWDER)
    from .. import farming, ecosystem
    for d in (farming.__dict__.values()):
        if isinstance(d, dict) and B.SNOW in d and B.SAND in d and B.MUD in d:
            d.setdefault(POWDER, d[B.SNOW])
    ecosystem.GRAZE_TILES.add(POWDER)
    EQ._reg_item(ITEM, {"name": "Tozlu Kar", "cat": "resource", "stack": 50, "value": 1,
                        "desc": "Tozlu karı kazınca çıkar. Elde tutup önündeki zemine eylem düğmesi: zemini bir seviye "
                                "yükseltir."})
    RAISE_ITEMS[ITEM] = ITEM
    return ITEMS


def install():
    from .. import biomes as B
    from ..world import World, fbm, derive_seed
    register()
    if getattr(World, "_powder40", False):
        return
    World._powder40 = True
    _gen, _obj = World.gen_tile, World.gen_object_kind

    def near_village(self, tx, ty):
        c = self.__dict__.setdefault("_pw_lays", {})
        k = (tx >> 4, ty >> 4)
        lays = c.get(k)
        if lays is None:
            if len(c) > 200:
                c.clear()
            lays = c[k] = ()                              # köy planı zemini sorarsa sonsuz döngü olmasın
            fn = getattr(self, "_chunk_villages", None)
            out = []
            busy, self._pw_busy = self.__dict__.get("_pw_busy", False), True      # plan yapılırken zemin ham kar kalır
            try:
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        out.extend(lay["bbox"] for lay in (fn(k[0] + dx, k[1] + dy) or ())
                                   if "bbox" in lay) if fn else None
            finally:
                self._pw_busy = busy
            lays = c[k] = tuple(out)
        if not lays:
            return False
        m = 2 + int(fbm(7717, tx, ty, 4.0, 1) * 7)         # kenar düz çizgi olmasın: pay 2-8 karo dalgalanır
        return any(x0 - m <= tx <= x1 + m and y0 - m <= ty <= y1 + m for x0, y0, x1, y1 in lays)

    def gen_tile(self, tx, ty):
        t = _gen(self, tx, ty)
        if t != B.SNOW or self.__dict__.get("_pw_busy") or self.gen_version == 1 or getattr(self, "depth", 0) or abs(tx) + abs(ty) < 14:
            return t
        s = self.__dict__.get("_pw_s")
        if s is None:
            s = self._pw_s = derive_seed(self.seed, "powder40")
        if fbm(s, tx, ty, 11.0, 2) < 0.63 or self.biome_at(tx, ty) not in BIOMES or near_village(self, tx, ty):
            return t
        return POWDER

    def gen_object_kind(self, tx, ty, tile):
        return _obj(self, tx, ty, B.SNOW if tile == POWDER else tile)

    # köy yeri aranırken zemin sorulur; Tozlu Kar da köyü sorar. Yer araması ham karı görür (ikisi de yürünür zemin).
    from .. import villages as VL
    _ok = VL._land_ok

    def _land_ok(world, tx, ty, wet=False):
        d = world.__dict__
        busy, d["_pw_busy"] = d.get("_pw_busy", False), True
        try:
            return _ok(world, tx, ty, wet)
        finally:
            d["_pw_busy"] = busy
    VL._land_ok = _land_ok
    World.gen_tile, World.gen_object_kind, World.near_village40 = gen_tile, gen_object_kind, near_village


def sink_of(world, x, y):
    """Bu noktada gövdenin batan oranı (0 = batmaz)."""
    return KNEE if world.tile_at(int(x // 32), int(y // 32)) in (POWDER, 58) else 0.0
