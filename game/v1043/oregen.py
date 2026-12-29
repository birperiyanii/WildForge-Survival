"""1.0.0.4.3 dünya üretimi: yeni 13 madenlik kat dağılımı. Eski kayıtta gezilmiş bölümlerde damarlar yerinde kalır:
kalay bakıra, obsidyen damarı Obsidyen kayasına döner (kullanıcı 2026-12-28 00:37, 00:40)."""

from ..world import hash2

OLD_LAYERS = {
    1: {"coal": 5.0, "copper_ore": 5.0, "tin_ore": 4.0},
    2: {"iron_ore": 5.0, "coal": 2.0},
    3: {"silver_ore": 3.0, "gold_ore": 2.5, "amethyst": 2.0},
    4: {"obsidian": 2.0, "emerald": 1.2, "ruby": 1.2, "sapphire": 1.2},
    5: {"diamond": 1.5, "crystal_ore": 0.8, "starstone": 0.5},
}
OLD_RARITY = {"copper_ore": 1.0, "tin_ore": 1.0, "coal": 1.0, "iron_ore": 1.0, "silver_ore": 0.5, "gold_ore": 0.5, "amethyst": 0.5,
              "obsidian": 0.5, "diamond": 0.25, "emerald": 0.25, "ruby": 0.25, "sapphire": 0.25, "crystal_ore": 0.12, "starstone": 0.12}
# eski sıra ve özel ağırlıklar (ORES sözlüğünün 1.0.0.4.2'deki hâli)
OLD_ORDER = ("copper_ore", "tin_ore", "coal", "iron_ore", "silver_ore", "gold_ore", "diamond", "emerald", "ruby", "sapphire",
             "amethyst", "obsidian", "crystal_ore", "starstone")
OLD_SPECIAL = {"silver_ore": {"frozen_caverns": 2}, "sapphire": {"frozen_caverns": 2}, "amethyst": {"crystal_caverns": 2},
               "crystal_ore": {"crystal_caverns": 3, "frozen_caverns": 0.5}, "obsidian": {"obsidian_keep": 2}}
OLD_SURFACE = {"tin_ore": {"meadow": 1.4, "swamp": 1.3}, "obsidian": {"volcanic": 3.0}}
SPILL = 0.15


def _old_depths():
    out = {}
    for d, row in OLD_LAYERS.items():
        for o, w in row.items():
            q = out.setdefault(o, {})
            q[d] = max(q.get(d, 0.0), w)
            if d < 5:
                q[d + 1] = max(q.get(d + 1, 0.0), w * SPILL)
    return out


def install(Game):
    from .. import underground as U
    from ..ores import ORES, ORE_KIND
    from ..v1039 import mines as MN
    L = U.CaveLayer
    base = U._CaveLayerBase
    if getattr(L, "_m43", False):
        return
    L._m43 = True
    MN.register._done = False
    MN.register()
    from .metals import RARE_MULT
    dep = _old_depths()
    ORES["crystal_ore"].setdefault("special", {}).update({"crystal_caverns": 2, "frozen_caverns": 0.5})
    _ab = MN.abundance

    def abundance(layer, oid):
        c = layer.__dict__.setdefault("_ore_ab39", {})
        if oid not in c:
            c[oid] = (0.4 + 1.2 * MN._rnd(layer, oid)) * RARE_MULT.get(oid, MN.RARITY.get(ORES[oid]["rarity"], 1.0))
        return c[oid]
    MN.abundance = abundance

    def old_pick(self, cx, cy):
        tx, ty = cx * 10 + 5, cy * 10 + 5
        biome = self.biome_at(tx, ty)
        surf = self.surface.biome_at(tx, ty) if self.surface is not None else None
        opts = []
        for oid in OLD_ORDER:
            w = dep.get(oid, {}).get(self.depth, 0.0)
            sp = OLD_SPECIAL.get(oid) or (ORES.get(oid) or {}).get("special", {})
            if w > 0 and biome in sp:
                w += sp[biome] * (1.0 if w >= 1.0 else SPILL)
            if w > 0 and surf:
                w *= (OLD_SURFACE.get(oid) or (ORES.get(oid) or {}).get("surface", {})).get(surf, 1.0)
            if w > 0:
                opts.append((oid, w * (0.4 + 1.2 * MN._rnd(self, oid)) * OLD_RARITY[oid]))
        if not opts:
            return None
        r = hash2(self.c_vein + 4, cx, cy) * sum(w for _, w in opts)
        for oid, w in opts:
            r -= w
            if r <= 0:
                return oid
        return opts[-1][0]
    _new = base._vein_ore

    def _vein_ore(self, cx, cy):
        """Damarın cevheri; hücrenin ortası eski gezilmiş bölümdeyse 1.0.0.4.2 seçimi."""
        if ((cx * 10 + 5) >> 4, (cy * 10 + 5) >> 4) not in self.m43_old:
            return _new(self, cx, cy)
        cache = self.__dict__.setdefault("_veincache43", {})
        k = (cx, cy)
        if k not in cache:
            o = old_pick(self, cx, cy)
            cache[k] = "copper_ore" if o == "tin_ore" else o
        return cache[k]
    base._vein_ore = _vein_ore
    ORES["obsidian"] = {"name": "Obsidyen", "rarity": "Nadir", "hp": 16, "drop": (1, 2), "regrow": None, "depths": {}, "tier": 1,
                        "legacy": True}
    ORE_KIND["obsidian"] = "obsidian_rock"

    _init, _save = L.__init__, L.to_save

    def __init__(self, seed, depth, surface=None, saved=None):
        old = ()
        if saved:
            old = saved["m43_old"] if "m43_old" in saved else saved.get("explored", [])
        self.m43_old = {tuple(c) for c in old}
        _init(self, seed, depth, surface, saved)

    def to_save(self):
        d = _save(self)
        d["m43_old"] = sorted(list(c) for c in self.m43_old)
        return d
    L.__init__, L.to_save = __init__, to_save
