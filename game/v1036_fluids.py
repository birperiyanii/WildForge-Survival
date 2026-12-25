"""v1.0.0.3.6 (kullanıcı isteği): renkli sıvılar ve gazlar.

Sıvılar küçük göletler, gazlar küçük bulutlar hâlinde, nadir ve uydukları yerde çıkar (kullanıcı onayı):
  Mor    — büyülü ve kristalli bölgeler, mağaralar.     Sıvı: manayı doldurur, geçici ekstra mana. Gaz: manayı azaltır.
  Sarı   — çöl ve volkan çevresi.                       Sıvı: enerjiyi geçici artırır.   Gaz: enerjiyi tüketir.
  Pembe  — çiçekli ve büyülü ormanlar.                  Sıvı: acıkmayı önler, doyurur.   Gaz: acıktırır.
  Kırmızı — Kadim Orman, Şelale Vadisi (1.0.0.4).      Sıvı: can yavaşça dolar, kanama durur.
  Kırmızı gaz — volkan ve lav yakınları: kanama; içindeyken can yenilenmez, yaralar iyileşmez.
  Mavi gaz    — bataklık ve kıyılar: susatır.
  Siyah  — yalnız derin yer altı (3. katman ve altı).  Sıvı: canlılar seni görmez.     Gaz: görüş daralır, harita
           gizlenir.
Bütün etkiler yalnız sıvının ya da gazın içinde bulunulduğu sürece geçerlidir. Görünüm öteki sıvı ve gazlarla aynıdır
(çok tonlu yumuşak geçiş). Saf Python: Kivy gerektirmez."""

import math

from .biomes import MANA_POOL, ENERGY_POOL, SATIETY_POOL, SHADOW_POOL, VITAL_POOL, TILE_INFO
from .config import TILE

POOL_CELL = 28            # karo; her hücrede en fazla bir gölet
GAS_CELL = 22
SURFACE_POOLS = {"luminous_forest": (MANA_POOL, SATIETY_POOL), "starfall_fields": (MANA_POOL,),
                 "desert": (ENERGY_POOL,), "red_canyon": (ENERGY_POOL,), "volcanic": (ENERGY_POOL,),
                 "ashlands": (ENERGY_POOL,), "blossom_valley": (SATIETY_POOL,), "meadow": (SATIETY_POOL,),
                 "ancient_forest": (VITAL_POOL,), "waterfall_valley": (VITAL_POOL,)}     # 1.0.0.4 (kullanıcı seçimi)
GASES = {
    "mana_gas": {"name": "Mor gaz", "color": (0.66, 0.36, 0.95), "text": "manan azalıyor"},
    "thirst_gas": {"name": "Mavi gaz", "color": (0.36, 0.62, 1.0), "text": "susuyorsun"},
    "bleed_gas": {"name": "Kırmızı gaz", "color": (0.95, 0.30, 0.22),
                  "text": "kanıyorsun: canın yenilenmez, yaraların iyileşmez"},
    "fatigue_gas": {"name": "Sarı gaz", "color": (0.98, 0.86, 0.26), "text": "enerjin tükeniyor"},
    "appetite_gas": {"name": "Pembe gaz", "color": (1.0, 0.56, 0.80), "text": "acıkıyorsun"},
    "shadow_gas": {"name": "Siyah gaz", "color": (0.06, 0.06, 0.09), "text": "görüşün daraldı, harita görünmüyor"},
}
SURFACE_GASES = {"luminous_forest": ("mana_gas", "appetite_gas"), "starfall_fields": ("mana_gas",),
                 "swamp": ("thirst_gas",), "deep_mire": ("thirst_gas",), "coral_shores": ("thirst_gas",),
                 "volcanic": ("bleed_gas", "fatigue_gas"), "ashlands": ("bleed_gas",),
                 "desert": ("fatigue_gas",), "red_canyon": ("fatigue_gas",),
                 "blossom_valley": ("appetite_gas",), "meadow": ("appetite_gas",)}
POOL_TEXT = {"mana": "manan doluyor, geçici ekstra mana kazandın", "energy": "enerjin artıyor",
             "satiety": "karnın doyuyor, acıkmıyorsun", "shadow": "canlılar seni göremiyor",
             "vital": "canın yavaşça doluyor, kanaman durdu"}
MANA_BONUS = 50.0


def _hash(seed, x, y):
    h = (seed * 374761393 + x * 668265263 + y * 2147483647) & 0xFFFFFFFF
    h = (h ^ (h >> 13)) * 1274126177 & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFFFF) / float(0x1000000)


def _seed(world, k):
    return (int(getattr(world, "seed", 0)) * 31 + k * 7919) & 0x7FFFFFFF


# ------------------------------------------------------------------ göletler (arazi üretiminde)
def pool_tile(world, tx, ty, biome, depth):
    """(tx, ty) bir renkli göletin içindeyse karo kimliği, değilse None. Biyom ve katmana göre nadir."""
    if depth == 0:
        kinds = SURFACE_POOLS.get(biome)
        p = 0.22
    elif depth >= 3:
        kinds = (SHADOW_POOL, SHADOW_POOL, MANA_POOL)
        p = 0.26
    else:
        kinds = (MANA_POOL,)
        p = 0.24 if biome == "crystal_caverns" else 0.1
    if not kinds:
        return None
    cs = POOL_CELL
    cx, cy = tx // cs, ty // cs
    s = _seed(world, 40 + depth)
    if _hash(s, cx, cy) > p:
        return None
    hx = cx * cs + 6 + _hash(s + 1, cx, cy) * (cs - 12)
    hy = cy * cs + 6 + _hash(s + 2, cx, cy) * (cs - 12)
    dx, dy = tx + 0.5 - hx, ty + 0.5 - hy
    r = 2.1 + _hash(s + 3, cx, cy) * 1.7
    ang = math.atan2(dy, dx)
    rr = r * (1.0 + 0.2 * math.sin(3 * ang + _hash(s + 4, cx, cy) * 6.28) + 0.1 * math.cos(5 * ang))
    if math.hypot(dx, dy) > rr:
        return None
    return kinds[int(_hash(s + 5, cx, cy) * len(kinds)) % len(kinds)]


# ------------------------------------------------------------------ gaz bulutları (üretilmez, hesaplanır)
def _gas_in_cell(world, cx, cy):
    depth = getattr(world, "depth", 0) or 0
    cache = world.__dict__.setdefault("_gas_cells", {})
    key = (cx, cy)
    if key in cache:
        return cache[key]
    if len(cache) > 4000:
        cache.clear()
    z = None
    cs = GAS_CELL
    s = _seed(world, 70 + depth)
    hx = cx * cs + 4 + _hash(s + 1, cx, cy) * (cs - 8)
    hy = cy * cs + 4 + _hash(s + 2, cx, cy) * (cs - 8)
    tx, ty = int(hx), int(hy)
    kinds = None
    if depth == 0:
        if not hasattr(world, "rev_at") or world.rev_at(tx, ty) >= 13:
            try:
                kinds = SURFACE_GASES.get(world.biome_at(tx, ty))
            except Exception:
                kinds = None
        p = 0.16
    elif depth >= 3:
        kinds = ("shadow_gas", "shadow_gas", "mana_gas")
        p = 0.2
    else:
        try:
            crystal = world.biome_at(tx, ty) == "crystal_caverns"
        except Exception:
            crystal = False
        kinds = ("mana_gas",)
        p = 0.2 if crystal else 0.08
    if kinds and _hash(s, cx, cy) <= p:
        t = world.tile_at(tx, ty)
        info = TILE_INFO.get(t)
        if info is not None and not info[1] and not info[2]:          # yürünür kara üstünde
            kind = kinds[int(_hash(s + 5, cx, cy) * len(kinds)) % len(kinds)]
            r = (2.2 + _hash(s + 3, cx, cy) * 1.6) * TILE
            z = ((tx + 0.5) * TILE, (ty + 0.5) * TILE, r, kind)
    cache[key] = z
    return z


def gas_zones(world, x0, y0, x1, y1):
    """Piksel dikdörtgeniyle kesişen gaz bulutları: [(x, y, r, tür), ...]."""
    cs = GAS_CELL * TILE
    out = []
    for cy in range(int(y0 // cs) - 1, int(y1 // cs) + 2):
        for cx in range(int(x0 // cs) - 1, int(x1 // cs) + 2):
            z = _gas_in_cell(world, cx, cy)
            if z is not None and x0 - z[2] < z[0] < x1 + z[2] and y0 - z[2] < z[1] < y1 + z[2]:
                out.append(z)
    return out


def gas_at(world, x, y):
    for zx, zy, r, kind in gas_zones(world, x - 1, y - 1, x + 1, y + 1):
        if math.hypot(x - zx, y - zy) < r * 0.8:
            return kind
    return None


# ------------------------------------------------------------------ oyun
class FluidMixin:
    def _fluid_tick(self, dt):
        if self.dead:
            return
        p = self.player
        h = self.health
        needs = self.rules["needs"]
        st = self.__dict__.setdefault("_fl", {"gas": None, "pool": None, "seen": [], "mana_base": None})
        li = self.liquid_here()
        grp = li[0] if li else None
        # --- mor sıvı: geçici ekstra mana (çıkınca geri alınır)
        if grp == "mana":
            if st["mana_base"] is None:
                st["mana_base"] = p.max_mana
                p.max_mana = p.max_mana + MANA_BONUS
            p.mana = min(p.max_mana, getattr(p, "mana", 0.0) + 30.0 * dt)
        elif st["mana_base"] is not None:
            if abs(p.max_mana - (st["mana_base"] + MANA_BONUS)) < 0.01:
                p.max_mana = st["mana_base"]
            p.mana = min(p.mana, p.max_mana)
            st["mana_base"] = None
        if grp == "energy":
            h.stamina = min(100.0, h.stamina + 22.0 * dt)
        elif grp == "satiety":
            p.hunger = min(100.0, p.hunger + 4.0 * dt)
        elif grp == "vital":
            self.vital_heal(3.0, dt)
        self.hidden_t = 0.3 if grp == "shadow" else max(0.0, getattr(self, "hidden_t", 0.0) - dt)
        if grp in POOL_TEXT and st["pool"] != grp:
            nm = {"mana": "Mor sıvı", "energy": "Sarı sıvı", "satiety": "Pembe sıvı", "shadow": "Siyah sıvı",
                  "vital": "Kırmızı sıvı"}[grp]
            self.msg("%s: %s." % (nm, POOL_TEXT[grp]), 2.6)
        st["pool"] = grp if grp in POOL_TEXT else None
        # --- gazlar
        kind = gas_at(self.world, p.x, p.y)
        if kind == "mana_gas":
            p.mana = max(0.0, getattr(p, "mana", 0.0) - 6.0 * dt)
        elif needs and kind == "thirst_gas":
            p.thirst = max(0.0, p.thirst - 2.5 * dt)
        elif needs and kind == "appetite_gas":
            p.hunger = max(0.0, p.hunger - 1.6 * dt)
        elif needs and kind == "fatigue_gas":
            h.stamina = max(0.0, h.stamina - 10.0 * dt)
        if kind == "bleed_gas" and needs:                  # kanama: can hiçbir yoldan artmaz
            cap = st.get("hp_cap")
            if cap is not None and p.health > cap:
                p.health = cap
            st["hp_cap"] = p.health
        else:
            st["hp_cap"] = None
        self.shadow_blind = 0.3 if kind == "shadow_gas" else max(0.0, getattr(self, "shadow_blind", 0.0) - dt)
        if kind is not None and st["gas"] != kind:
            g_ = GASES[kind]
            self.msg("%s: %s." % (g_["name"], g_["text"]), 2.6)
        st["gas"] = kind

    def vital_heal(self, rate, dt):
        """1.0.0.4 Kırmızı Sıvı: can saniyede `rate` dolar, kanama durur, açık kesik kapanır."""
        p = self.player
        if p.health <= 0:
            return
        st = getattr(self, "st110", None)
        if st is not None and st.has("bleed"):
            st.remove("bleed")
        c = getattr(self.health, "conditions", None)
        if isinstance(c, dict) and "cut" in c:
            del c["cut"]
        if p.health < p.max_health:
            p.health = min(p.max_health, p.health + rate * dt * (st.heal_mult() if st is not None else 1.0))

    def player_hidden(self):
        return getattr(self, "hidden_t", 0.0) > 0


def install(Game):
    for k, v in FluidMixin.__dict__.items():
        if callable(v) and not k.startswith("__"):
            setattr(Game, k, v)
    orig = Game._liquid_tick

    def _liquid_tick(self, dt):
        orig(self, dt)
        self._fluid_tick(dt)
    Game._liquid_tick = _liquid_tick
    Game._lava_check = _liquid_tick                 # oyun döngüsü sıvı adımını bu adla çağırır
    orig_dark = Game.darkness

    def darkness(self):
        d = orig_dark(self)
        return max(d, 0.86) if getattr(self, "shadow_blind", 0.0) > 0 else d
    Game.darkness = darkness
    orig_update = Game.update

    def update(self, dt, *a, **k):
        r = orig_update(self, dt, *a, **k)
        st = self.__dict__.get("_fl")
        cap = st.get("hp_cap") if st else None
        if cap is not None and self.player.health > cap:     # kırmızı gaz: bu karede gelen iyileşme geri alınır
            self.player.health = cap
        return r
    Game.update = update
