"""1.0.0.4.1 madenlerde sıcak bölgeler (kullanıcı: "Gaz cepleri, sıcak bölgeler, zehirli mineraller…").

* 2–5. katlarda yarıçapı 5–9 karo olan kızgın alanlar; derine indikçe sıklaşır. Tohuma göre hep aynı yerde, yalnız yeni
  keşfedilen bölümlerde. Soğuk mağaralarda, Yeraltı Bahçesi'nde ve Sessiz Göl'de yok.
* Girince uyarı gelir; vücut ısınır, su çabuk biter. 10 saniye kalınırsa yakmaya başlar, merkeze yakın daha çok.
* Serinlik İksiri ya da yüksek sıcaklık direnci yanmayı keser. Çıkınca birkaç saniyede serinlenir.
* Köz Cevheri burada kendiliğinden parlar. Saf Python."""

import math

from ..config import TILE
from ..world import derive_seed, hash2

CELL = 44
CHANCE = {2: 0.22, 3: 0.34, 4: 0.46, 5: 0.5}
GRACE = 10.0
SAFE_RES = 0.6                       # Serinlik İksiri 0,7 verir
DMG = (1.2, 2.2)                     # kenar + merkez katkısı (saniyede)
THIRST = 0.7
AMB = 24.0
NEVER = {"underground_garden", "silent_lake", "frozen_caverns", "mushroom_caverns"}


def zone_in(layer, cx, cy):
    """Hücredeki sıcak bölge: (tx, ty, yarıçap) ya da None."""
    cache = layer.__dict__.setdefault("_hz41", {})
    key = (cx, cy)
    if key in cache:
        return cache[key]
    z = None
    s = derive_seed(layer.seed, "cave%d-hot41" % layer.depth)
    if hash2(s, cx, cy) < CHANCE.get(layer.depth, 0.0):
        tx = cx * CELL + 10 + int(hash2(s + 1, cx, cy) * (CELL - 20))
        ty = cy * CELL + 10 + int(hash2(s + 2, cx, cy) * (CELL - 20))
        b = layer.biome_at(tx, ty)
        from ..biomes import BIOMES
        if (tx >> 4, ty >> 4) not in layer.__dict__.get("m41_old", ()) and b not in NEVER and \
                BIOMES.get(b, {}).get("temp", 12) >= 6:
            z = (tx, ty, 5.0 + hash2(s + 3, cx, cy) * 4.0)
    if len(cache) > 2000:
        cache.clear()
    cache[key] = z
    return z


def zones_near(layer, tx0, ty0, tx1, ty1):
    """Karo dikdörtgenine değen sıcak bölgeler."""
    if layer is None or not 2 <= getattr(layer, "depth", 0) <= 5:
        return []
    out = []
    for cy in range((ty0 - 10) // CELL, (ty1 + 10) // CELL + 1):
        for cx in range((tx0 - 10) // CELL, (tx1 + 10) // CELL + 1):
            z = zone_in(layer, cx, cy)
            if z is not None and tx0 - z[2] <= z[0] <= tx1 + z[2] and ty0 - z[2] <= z[1] <= ty1 + z[2]:
                out.append(z)
    return out


def heat(layer, x, y):
    """0..1: bu noktadaki sıcaklık (merkezde 1, kenarda 0)."""
    tx, ty = int(x // TILE), int(y // TILE)
    k = 0.0
    for z in zones_near(layer, tx, ty, tx, ty):
        d = math.hypot((z[0] + 0.5) * TILE - x, (z[1] + 0.5) * TILE - y) / TILE / z[2]
        if d < 1.0:
            k = max(k, 1.0 - d * d)
    return k


def install(Game):
    from .living import harmless41

    def hot_at41(self, x, y):
        return heat(self.world, x, y)
    Game.hot_at41 = hot_at41

    _alt = Game.altitude_temp

    def altitude_temp(self):
        t = _alt(self)
        if self.depth:
            k = heat(self.world, self.player.x, self.player.y)
            if k > 0.05:
                t += AMB * min(1.0, 0.35 + k)
        return t
    Game.altitude_temp = altitude_temp

    def hot_state(self):
        st = self.__dict__.get("_hot41")
        if st is None:
            st = self._hot41 = {"t": 0.0, "in": False, "burn": False}
        return st
    Game.hot_state41 = hot_state

    def hot_tick(self, dt=1.0):
        """Bir oyuncunun saniyelik adımı (g.acting içinde)."""
        st = hot_state(self)
        p = self.player
        k = heat(self.world, p.x, p.y) if self.depth and not getattr(self, "fly", False) else 0.0
        inside = k > 0.05
        if inside and not st["in"]:
            self.msg("Sıcak bölge! Uzun kalırsan yanarsın. Serinlik İksiri korur.", 3.5)
            self.sound("sfx_event_start")
            self._journal_mark("living41", "hot_zone", "İlk kez bir sıcak bölgeye girdin")
        st["in"] = inside
        if not inside:
            st["t"] = max(0.0, st["t"] - 3.0 * dt)
            st["burn"] = False
            return
        if harmless41(self) or not self.rules["needs"]:
            return
        res = self.resist("res_heat")
        p.thirst = max(0.0, p.thirst - THIRST * (1.0 - res) * dt)
        if res >= SAFE_RES:
            st["t"] = max(0.0, st["t"] - dt)
            st["burn"] = False
            return
        st["t"] += dt
        if st["t"] > GRACE:
            if not st["burn"]:
                st["burn"] = True
                self.msg("Sıcaktan yanıyorsun! Hemen çık ya da Serinlik İksiri iç.", 3.0)
            p.damage((DMG[0] + DMG[1] * k) * (1.0 - res) * self.rules.get("hazard_mult", 1.0) * dt, "Sıcak bölge")
    Game.hot_tick41 = hot_tick

    _sec = Game._v050_second

    def _v050_second(self):
        _sec(self)
        if self.is_client:
            return
        for a in self.all_actors():
            with self.acting(a):
                if not self.dead:
                    self.hot_tick41(1.0)
    Game._v050_second = _v050_second
