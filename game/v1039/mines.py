"""1.0.0.3.9 madenler (kullanıcı kararları 2026-12-23):

* Cevher katları (19:18 "Böyle olsun"): en güçlüler en altta.
  1 Yüzey Altı: kömür, bakır, kalay · 2 Sığ Madenler: demir, biraz kömür · 3 Derin Mağaralar: gümüş, altın, ametist ·
  4 Kadim Yeraltı: obsidyen, zümrüt, yakut, safir · 5 Özel Derinlikler: elmas, kristal cevheri, yıldız taşı.
  Her cevher bir alt katta da nadiren çıkar.
* Cevher kayası sıklığı (20:03 "Random oluşmalı seedle beraber değişkenlik göstermeli", 20:04 "Tamamen rastgelelik
  olmalı her madenin fazlalık oranı değişmeli nadirler daha az olmalı gibi"): her dünyada tohuma göre toplam
  sıklık bugünkünün %50–85'i; her cevherin bolluğu ayrı ayrı %40–160 arası değişir; nadirlik çarpanı (Yaygın 1,
  Nadir 0,5, Destansı 0,25, Efsanevi 0,12) nadirleri her zaman yaygınlardan az tutar.
  Başlangıç madeninde de garanti yok (20:05 "O da rastgele")."""
import math

from ..ores import ORES

LAYERS = {
    1: {"coal": 5.0, "copper_ore": 5.0, "tin_ore": 4.0},
    2: {"iron_ore": 5.0, "coal": 2.0},
    3: {"silver_ore": 3.0, "gold_ore": 2.5, "amethyst": 2.0},
    4: {"obsidian": 2.0, "emerald": 1.2, "ruby": 1.2, "sapphire": 1.2},
    5: {"diamond": 1.5, "crystal_ore": 0.8, "starstone": 0.5},
}
SPILL = 0.15            # bir alt katta nadiren: kendi ağırlığının %15'i
RARITY = {"Yaygın": 1.0, "Nadir": 0.5, "Destansı": 0.25, "Efsanevi": 0.12}


def register():
    if getattr(register, "_done", False):
        return
    register._done = True
    for o in ORES.values():
        o["depths"] = {}
    for d, row in LAYERS.items():
        for oid, w in row.items():
            if oid not in ORES:
                continue
            dep = ORES[oid]["depths"]
            dep[d] = max(dep.get(d, 0.0), w)
            if d + 1 <= 5:
                dep[d + 1] = max(dep.get(d + 1, 0.0), w * SPILL)


def _rnd(layer, name):
    from ..world import derive_seed
    return (derive_seed(int(getattr(layer.surface, "seed", 0) or 0), "v1039-ore-" + name) % 10000) / 10000.0


def density(layer):
    """Dünyanın toplam cevher sıklığı: tohuma göre bugünkünün %50–85'i."""
    v = layer.__dict__.get("_ore_dens39")
    if v is None:
        v = layer.__dict__["_ore_dens39"] = 0.5 + 0.35 * _rnd(layer, "density")
    return v


def abundance(layer, oid):
    """Bu dünyada bu cevherin bolluğu: %40–160 × nadirlik çarpanı."""
    c = layer.__dict__.setdefault("_ore_ab39", {})
    v = c.get(oid)
    if v is None:
        v = c[oid] = (0.4 + 1.2 * _rnd(layer, oid)) * RARITY.get(ORES[oid]["rarity"], 1.0)
    return v


def install(Game):
    register()
    from .. import underground as U
    base = U._CaveLayerBase
    if getattr(base, "_v1039_mines", False):
        return
    base._v1039_mines = True
    from ..world import hash2
    from ..ores import ORE_KIND, VEIN_SIZES  # noqa: F401

    def _vein(self, tx, ty):
        cs = 10
        best = None
        mult = getattr(self.surface, "ore_mult", 1.0)
        for cx in (tx // cs - 1, tx // cs, tx // cs + 1):
            for cy in (ty // cs - 1, ty // cs, ty // cs + 1):
                h = hash2(self.c_vein, cx, cy)
                dens = density(self)
                if h > min(0.6, 0.34 * mult * dens):
                    continue
                ore = self._vein_ore(cx, cy)
                if ore is None:
                    continue
                s = hash2(self.c_vein + 1, cx, cy)
                rad = next(r for p, r, _ in VEIN_SIZES if s <= p)
                if ORES[ore]["rarity"] in ("Destansı", "Efsanevi"):
                    rad = min(rad, 2.2)
                ox = cx * cs + hash2(self.c_vein + 2, cx, cy) * cs
                oy = cy * cs + hash2(self.c_vein + 3, cx, cy) * cs
                dd = math.hypot(tx + 0.5 - ox, ty + 0.5 - oy)
                if dd < rad and (best is None or dd < best[1]):
                    best = (ore, dd)
        return best[0] if best else None

    def _pick(self, cx, cy):
        """Bugünkü seçimle aynı, ama özel mağara (kristal, buz) ağırlığı yalnız cevherin kendi katında ve
        bir altında geçer: en güçlüler en altta kalır."""
        tx, ty = cx * 10 + 5, cy * 10 + 5
        biome = self.biome_at(tx, ty)
        surf = self.surface.biome_at(tx, ty) if self.surface is not None else None
        opts = []
        for oid, o in ORES.items():
            w = o["depths"].get(self.depth, 0.0)
            if w > 0 and biome in o.get("special", {}):
                w += o["special"][biome] * (1.0 if w >= 1.0 else SPILL)
            if w > 0 and surf:
                w *= o.get("surface", {}).get(surf, 1.0)
            if w > 0:
                w *= abundance(self, oid)
                opts.append((oid, w))
        if not opts:
            return None
        r = hash2(self.c_vein + 4, cx, cy) * sum(w for _, w in opts)
        for oid, w in opts:
            r -= w
            if r <= 0:
                return oid
        return opts[-1][0]

    def _vein_ore(self, cx, cy):
        cache = self.__dict__.setdefault("_veincache39", {})
        key = (cx, cy)
        if key in cache:
            return cache[key]
        if len(cache) > 20000:
            cache.clear()
        ore = _pick(self, cx, cy)
        cache[key] = ore
        return ore

    base._vein = _vein
    base._vein_ore = _vein_ore
