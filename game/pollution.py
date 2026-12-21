"""v1.0.0.3.5 (v1.0.0 Final PDF §6.1 Kirlilik): bölge bazlı hafif kirlilik modeli.

Dünya 32×32 karoluk bölgelere ayrılır; yalnızca kirlenmiş bölgeler saklanır (seyrek sözlük). Her bölgenin üç değeri
vardır: hava, su, toprak (0..100). Kaynaklar (ocakta eritme, madencilik, yangın, TNT, kesilen ağaçlar, çöp)
bölgeye kirlilik ekler; her saniye bölge hafifçe komşularına yayılır ve doğal olarak azalır. Yağmur havayı
temizler ama suyu bir miktar kirletir. Oyuncu fidan dikerek, filtre kurarak ve çöpü toplayarak bölgeyi temizler.

Etkiler (eşikler: 25 hafif, 50 orta, 75 ağır):
  bitki büyümesi yavaşlar · hayvanlar bölgeden uzaklaşır (doğma çarpanı düşer) · balık azalır ·
  ham su daha çok mikrop taşır · ağır hava kirliliği dayanıklılık yenilenmesini düşürür ve hafif öksürük yapar.
Ölüm yaratmaz: en kötü durumda oyuncu önce uyarı alır; sağlık kaybı yalnızca çok yavaştır ve 30 sağlığın altına inmez."""

import math

REGION = 32
CHANNELS = ("air", "water", "soil")
CH_NAMES = {"air": "Hava", "water": "Su", "soil": "Toprak"}
MAX = 100.0
LEVELS = ((75.0, "heavy", "Ağır"), (50.0, "moderate", "Orta"), (25.0, "light", "Hafif"), (0.0, "clean", "Temiz"))

# kaynak: kanal -> miktar (bir olay başına)
SOURCES = {
    "smelt": {"air": 2.2, "soil": 0.4},          # ocak / demirci ocağında eritme
    "mine": {"soil": 0.6, "water": 0.25},        # cevher kırma
    "fire": {"air": 1.6, "soil": 0.3},           # yanan karo (orman yangını)
    "campfire": {"air": 0.05},                   # sürekli yanan kamp ateşi (saniyede)
    "tnt": {"air": 6.0, "soil": 4.0},
    "tree_cut": {"air": 0.25},                   # kesilen ağacın bıraktığı boşluk (havayı temizleyen ağaç azaldı)
    "trash": {"soil": 1.2, "water": 0.5},        # yere atılıp çürüyen çöp / leş
    "tannery": {"water": 1.5},                   # deri işleme
    "dye": {"water": 1.0},
}
# temizleyiciler: kanal -> miktar (eksi)
CLEANERS = {
    "plant_sapling": {"air": -6.0, "soil": -3.0},
    "plant_crop": {"soil": -0.8},
    "pick_trash": {"soil": -2.0, "water": -0.6},
    "compost": {"soil": -4.0},
}
# yerleştirilebilir filtreler: saniyede temizlenen miktar (kendi bölgesinde)
FILTERS = {
    "moss_filter": {"air": 0.35},
    "reed_filter": {"water": 0.4},
    "charcoal_filter": {"air": 0.25, "water": 0.25},
}
DECAY = {"air": 0.012, "water": 0.006, "soil": 0.003}    # saniyede oransal doğal azalma
SPREAD = {"air": 0.05, "water": 0.03, "soil": 0.005}     # saniyede komşulara giden pay
RAIN_AIR_WASH = 3.0         # yağmurda hava azalması çarpanı
RAIN_TO_WATER = 0.25        # yağmurun yıkadığı havanın suya geçen payı
PURGE_BELOW = 0.2           # bu değerin altındaki bölgeler silinir
MAX_REGIONS = 4000          # kayıt boyutu güvenliği
HEALTH_FLOOR = 30.0         # kirlilik oyuncunun sağlığını bunun altına indirmez


def region_of(tx, ty):
    return (int(tx) // REGION, int(ty) // REGION)


def level_of(v):
    for th, key, name in LEVELS:
        if v >= th:
            return key, name
    return "clean", "Temiz"


def effects(vals):
    """vals: {'air','water','soil'} -> oyun çarpanları (1.0 = etkisiz)."""
    a = float(vals.get("air", 0.0)) / MAX
    w = float(vals.get("water", 0.0)) / MAX
    s = float(vals.get("soil", 0.0)) / MAX
    return {
        "plant_growth": max(0.35, 1.0 - 0.45 * s - 0.2 * a),     # ekin/ağaç büyüme hızı
        "animal_spawn": max(0.25, 1.0 - 0.55 * max(a, s)),       # bölgede canlı doğma olasılığı
        "fish": max(0.3, 1.0 - 0.7 * w),                         # balık tutma olasılığı
        "water_germs": 1.0 + 2.0 * w,                            # ham suyun hastalık riski çarpanı
        "stamina_regen": max(0.6, 1.0 - 0.5 * max(0.0, a - 0.5)),  # yalnızca %50 üstünde etkili
        "cough": a >= 0.75,                                      # ağır hava kirliliği: hafif öksürük
        "health_drain": 0.02 if a >= 0.9 else 0.0,               # saniyede (çok yavaş, tabanı var)
    }


class Pollution:
    """Seyrek bölge kirlilik haritası (yalnızca yüzey dünyası; yeraltı kendi madencilik payını yüzeye yansıtır)."""

    def __init__(self, data=None):
        self.regions = {}        # (rx, ry) -> [air, water, soil]
        self.filters = {}        # (rx, ry) -> {filter_id: adet}
        self.total = {"in": 0.0, "out": 0.0}
        if data:
            self.load(data)

    # ------------------------------------------------------------ veri
    def get(self, rx, ry):
        v = self.regions.get((rx, ry))
        return {"air": v[0], "water": v[1], "soil": v[2]} if v else {"air": 0.0, "water": 0.0, "soil": 0.0}

    def at(self, tx, ty):
        return self.get(*region_of(tx, ty))

    def _add(self, key, ch, n):
        i = CHANNELS.index(ch)
        v = self.regions.get(key)
        if v is None:
            if n <= 0:
                return 0.0
            if len(self.regions) >= MAX_REGIONS:
                self._drop_cleanest()
            v = self.regions[key] = [0.0, 0.0, 0.0]
        old = v[i]
        v[i] = max(0.0, min(MAX, old + n))
        d = v[i] - old
        if d > 0:
            self.total["in"] += d
        else:
            self.total["out"] -= d
        return d

    def _drop_cleanest(self):
        k = min(self.regions, key=lambda r: sum(self.regions[r]))
        self.regions.pop(k, None)

    def emit(self, kind, tx, ty, n=1.0):
        """Kaynak veya temizleyici olay: SOURCES / CLEANERS anahtarı. Döner: kanal başına değişim."""
        table = SOURCES.get(kind) or CLEANERS.get(kind)
        if not table:
            return {}
        key = region_of(tx, ty)
        return {ch: self._add(key, ch, amt * n) for ch, amt in table.items()}

    def add_filter(self, fid, tx, ty):
        if fid not in FILTERS:
            return False
        f = self.filters.setdefault(region_of(tx, ty), {})
        f[fid] = f.get(fid, 0) + 1
        return True

    def remove_filter(self, fid, tx, ty):
        key = region_of(tx, ty)
        f = self.filters.get(key)
        if not f or not f.get(fid):
            return False
        f[fid] -= 1
        if f[fid] <= 0:
            del f[fid]
        if not f:
            del self.filters[key]
        return True

    # ------------------------------------------------------------ simülasyon
    def tick(self, dt=1.0, raining=0.0):
        """Saniyede bir çağrılır: filtreler, yayılma, doğal azalma, yağmur. Hafif: yalnızca kirli bölgeler."""
        for key, f in list(self.filters.items()):
            for fid, k in f.items():
                for ch, amt in FILTERS[fid].items():
                    self._add(key, ch, -amt * k * dt)
        flow = {}
        for key, v in self.regions.items():
            rx, ry = key
            for i, ch in enumerate(CHANNELS):
                if v[i] <= 1.0:
                    continue
                give = v[i] * SPREAD[ch] * dt
                share = give / 4.0
                for nk in ((rx + 1, ry), (rx - 1, ry), (rx, ry + 1), (rx, ry - 1)):
                    flow[(nk, i)] = flow.get((nk, i), 0.0) + share
                flow[(key, i)] = flow.get((key, i), 0.0) - give
        for (key, i), d in flow.items():
            v = self.regions.get(key)
            if v is None:
                if d < 0.05:
                    continue
                v = self.regions[key] = [0.0, 0.0, 0.0]
            v[i] = max(0.0, min(MAX, v[i] + d))
        rain = max(0.0, min(1.0, float(raining or 0.0)))
        for key in list(self.regions):
            v = self.regions[key]
            air_k = DECAY["air"] * (1.0 + (RAIN_AIR_WASH - 1.0) * rain)
            washed = v[0] * air_k * dt
            v[0] = max(0.0, v[0] - washed)
            v[1] = min(MAX, max(0.0, v[1] - v[1] * DECAY["water"] * dt + washed * RAIN_TO_WATER * rain))
            v[2] = max(0.0, v[2] - v[2] * DECAY["soil"] * dt)
            if max(v) < PURGE_BELOW:
                del self.regions[key]

    def worst(self, n=5):
        """En kirli bölgeler (harita ve günlük için): [(rx, ry, toplam)]."""
        rows = sorted(((k[0], k[1], sum(v)) for k, v in self.regions.items()), key=lambda r: -r[2])
        return rows[:n]

    def summary(self, tx, ty):
        vals = self.at(tx, ty)
        parts = []
        for ch in CHANNELS:
            key, name = level_of(vals[ch])
            parts.append("%s: %s" % (CH_NAMES[ch], name))
        return ", ".join(parts)

    # ------------------------------------------------------------ kayıt
    def dump(self):
        return {"r": [[k[0], k[1]] + [round(x, 2) for x in v] for k, v in self.regions.items()],
                "f": [[k[0], k[1], f] for k, f in self.filters.items()],
                "t": {k: round(v, 1) for k, v in self.total.items()}}

    def load(self, data):
        self.regions = {}
        self.filters = {}
        for row in (data or {}).get("r", []):
            try:
                rx, ry, a, w, s = row[:5]
                self.regions[(int(rx), int(ry))] = [max(0.0, min(MAX, float(x))) for x in (a, w, s)]
            except (TypeError, ValueError):
                continue
        for row in (data or {}).get("f", []):
            try:
                rx, ry, f = row[:3]
                self.filters[(int(rx), int(ry))] = {k: int(n) for k, n in dict(f).items() if k in FILTERS and n > 0}
            except (TypeError, ValueError):
                continue
        t = (data or {}).get("t") or {}
        self.total = {"in": float(t.get("in", 0.0)), "out": float(t.get("out", 0.0))}


# ------------------------------------------------------------------ eşyalar ve tarifler
FILTER_ITEMS = {
    "moss_filter": {"name": "Yosun Filtresi", "desc": "Bulunduğu bölgenin havasını yavaşça temizler.",
                    "needs": {"moss": 6, "wood": 3, "rope": 1}, "st": "workbench"},
    "reed_filter": {"name": "Saz Filtresi", "desc": "Suya yakın kurulur; bölgenin suyunu temizler.",
                    "needs": {"fiber": 8, "stone": 4, "clay": 2}, "st": "workbench"},
    "charcoal_filter": {"name": "Kömür Filtresi", "desc": "Havayı ve suyu birlikte temizler.",
                        "needs": {"coal": 4, "sand": 4, "wood": 2, "rope": 1}, "st": "workbench"},
}


def register():
    from .items import ITEMS
    from .recipes import RECIPES, RECIPE_BY_ID
    for iid, d in FILTER_ITEMS.items():
        if iid not in ITEMS:
            ITEMS[iid] = {"name": d["name"], "desc": d["desc"], "cat": "placeable", "stack": 10, "place": iid,
                          "value": 6, "rarity": 0}
        from . import world as W
        W.OBJ_SPECS.setdefault(iid, {"hp": 8, "block": True})
        W.STRUCTURES.add(iid)
        rid = "v1035_" + iid
        if rid not in RECIPE_BY_ID:
            r = {"id": rid, "out": iid, "n": 1, "needs": dict(d["needs"]), "station": d["st"], "time": 3.0}
            RECIPES.append(r)
            RECIPE_BY_ID[rid] = r


register()


class PollutionMixin:
    """Game'e kirlilik: _init_pollution, pollute, update_pollution, pollution_dump."""

    def _init_pollution(self, data=None):
        self.pollution = Pollution(data)
        self._poll_warn = 0.0

    def pollute(self, kind, tx=None, ty=None, n=1.0):
        if getattr(self, "pollution", None) is None or not self.rules.get("pollution", True):
            return {}
        if tx is None:
            from .config import TILE
            tx, ty = int(self.player.x // TILE), int(self.player.y // TILE)
        if getattr(self, "depth", 0) > 0 and kind in SOURCES:
            n *= 0.35                         # yeraltı olayları yüzeye zayıf yansır (su ve toprak)
        return self.pollution.emit(kind, tx, ty, n)

    def pollution_here(self):
        from .config import TILE
        p = self.player
        return self.pollution.at(int(p.x // TILE), int(p.y // TILE))

    def pollution_fx(self):
        if getattr(self, "pollution", None) is None or getattr(self, "depth", 0) > 0:
            return effects({})
        return effects(self.pollution_here())

    def update_pollution(self, dt):
        """Saniyede bir (Game.update'in 1 sn döngüsü) çağrılır."""
        if getattr(self, "pollution", None) is None:
            return
        rain = 0.0
        try:
            rain = float(self.rain_level()) if hasattr(self, "rain_level") else 0.0
        except Exception:
            rain = 0.0
        self.pollution.tick(dt, rain)
        if getattr(self, "depth", 0) > 0 or getattr(self, "ghost", False):
            return
        fx = self.pollution_fx()
        p = self.player
        self._poll_warn = max(0.0, self._poll_warn - dt)
        if fx["cough"] and self._poll_warn <= 0:
            self._poll_warn = 45.0
            self.msg("Hava çok kirli: öksürüyorsun. Fidan dik ya da filtre kur.", 3.5)
        if fx["health_drain"] > 0 and p.health > HEALTH_FLOOR:
            p.health = max(HEALTH_FLOOR, p.health - fx["health_drain"] * dt)

    def pollution_dump(self):
        return self.pollution.dump() if getattr(self, "pollution", None) is not None else {}
