"""v1.1.1 Kirlilik sistemi (kullanıcı kararı 2026-12-17: basit ve dengeli).

Kirlilik bölge başına (yüzeyde chunk = 16×16 karo) 0-100 arası tutulur ve kayda yazılır.
- Kirletenler: fırında eritme/alaşım (+4 her üretim), madencilik (kaya/maden kırma +0.6), ağaç kesimi (+0.8).
  Aşırı ağaç kesimi: bölgede 12'den fazla ağaç kesilince her ağaç iki kat kirletir.
- Temizleyenler: zamanla kendiliğinden azalır (dakikada ~1.5), Meşe Palamudu dikmek (-8) — fidan bir oyun
  gününde ağaca dönüşür.
- Etkiler (30'un üstünde, giderek artan): bölgedeki ekinler yavaş büyür (en çok %50), içilen ham su daha kirli
  olur. Sağlık penceresinde "Kirli bölge" görünür.
Yer altı katmanları kirlenmez. Barışçıl ve Yaratıcı'da da çalışır (oyun kuralı değil, dünya durumu)."""
from .config import TILE, DAY_LENGTH

CHUNK = 16
CLEAN_PER_SEC = 1.5 / 60.0
SAPLING_GROW = DAY_LENGTH


def _ck(tx, ty):
    return (tx // CHUNK, ty // CHUNK)


class PollutionMixin:
    def _init_pollution(self, data=None):
        d = data or {}
        self.pollution = {}
        for k, v in (d.get("p") or {}).items():
            try:
                x, y = k.split(",")
                self.pollution[(int(x), int(y))] = max(0.0, min(100.0, float(v)))
            except (ValueError, AttributeError):
                pass
        self.felled = {}
        for k, v in (d.get("f") or {}).items():
            try:
                x, y = k.split(",")
                self.felled[(int(x), int(y))] = int(v)
            except (ValueError, AttributeError):
                pass

    def pollution_dump(self):
        return {"p": {"%d,%d" % k: round(v, 1) for k, v in self.pollution.items() if v >= 0.5},
                "f": {"%d,%d" % k: v for k, v in self.felled.items() if v}}

    def pollute(self, tx, ty, amount):
        if getattr(self, "depth", 0) > 0 or not hasattr(self, "pollution"):
            return
        k = _ck(tx, ty)
        self.pollution[k] = max(0.0, min(100.0, self.pollution.get(k, 0.0) + amount))

    def pollution_at(self, x, y):
        """Piksel konumundaki kirlilik (0..100)."""
        if getattr(self, "depth", 0) > 0 or not hasattr(self, "pollution"):
            return 0.0
        return self.pollution.get(_ck(int(x // TILE), int(y // TILE)), 0.0)

    def pollution_factor(self, x, y):
        """0..1 etki gücü: 30'un altında 0, 100'de 1."""
        return max(0.0, min(1.0, (self.pollution_at(x, y) - 30.0) / 70.0))

    def on_tree_felled(self, tx, ty):
        k = _ck(tx, ty)
        self.felled[k] = self.felled.get(k, 0) + 1
        self.pollute(tx, ty, 0.8 * (2 if self.felled[k] > 12 else 1))

    def update_pollution(self, dt):
        if not getattr(self, "pollution", None):
            return
        dec = CLEAN_PER_SEC * dt
        for k in list(self.pollution):
            v = self.pollution[k] - dec
            if v <= 0:
                del self.pollution[k]
            else:
                self.pollution[k] = v
        for k in list(self.felled):                 # ağaçlar yeniden büyüdükçe "aşırı kesim" sayacı da azalır
            if self.rng.random() < dt / 300.0:
                self.felled[k] = max(0, self.felled[k] - 1)

    def plant_sapling(self):
        """Elde Meşe Palamudu: önündeki boş çimene fidan diker (bir oyun gününde ağaç olur), bölgeyi temizler."""
        if getattr(self, "depth", 0) > 0:
            self.msg("Fidan yalnız yüzeyde dikilir.", 2)
            return False
        tx, ty = self.front_tile()
        w = self.world
        from .biomes import GRASS, FOREST, MEADOW
        if w.obj_at(tx, ty) is not None or w.tile_at(tx, ty) not in (GRASS, FOREST, MEADOW) or \
                w.floor_at(tx, ty) is not None:
            self.msg("Fidanı önündeki boş çimene dik.", 2)
            return False
        o = w.place("stump", tx, ty)
        o["data"]["was"] = "tree"
        o["data"]["sapling"] = True
        w.schedule(self.play_time, SAPLING_GROW, o["id"], "tree")
        self.inventory.remove("acorn", 1)
        self.pollute(tx, ty, -8.0)
        self.msg("Fidan diktin: bir günde ağaç olur, bölgenin havasını temizler.", 2.5)
        self.sound("place")
        self.stat_add("planted") if hasattr(self, "stat_add") else None
        return True
