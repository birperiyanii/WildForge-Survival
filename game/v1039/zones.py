"""1.0.0.3.9 Yerel fizik kuralları (PLAN.md; kullanıcı onayı 2026-12-23 13:21). Aynı tohumla hep aynı yerlerde.

* Manyetik bölge: Kâşif Pusulası ve haritadaki yön oku/yön yazısı şaşar. Demir ya da çelik zırh parçası başına %3
  yavaşlatır (en çok %12); demir dışı zırhla yavaşlama olmaz.
* Yoğun sis: görüş daralır, canlılar seni daha geç fark eder (%40 daha yakından). Elde ışık (meşale, fener) ya da
  Görüş İksiri sisi büyük ölçüde açar.
* Yeraltı hava akımı: yeraltında yakında gizli bir duvar (gizli açıklık) varsa toz o yöne akar, mesajla yön söylenir.
* Büyü bölgeleri: Mana Kaynağı'nda büyüler %30 güçlü ve %30 ucuz; Büyüsüz bölgede büyüler yarı güçte.
Bölgeye girince kısa bilgi ve Günlük kaydı (ilk kez)."""

import math

from ..config import TILE
from ..items import ITEMS
from ..world import derive_seed, hash2

CELL = 112
ZONES = {
    "magnetic": {"name": "Manyetik Bölge", "p": 0.07,
                 "msg": "Manyetik bölge: pusula şaşıyor. Demir zırh seni yavaşlatır."},
    "fog": {"name": "Yoğun Sis", "p": 0.08,
            "msg": "Yoğun sis: görüş daraldı, canlılar seni geç fark eder. Fener ya da Görüş İksiri sisi açar."},
    "mana": {"name": "Mana Kaynağı", "p": 0.04, "msg": "Mana Kaynağı: büyüler %30 güçlü ve %30 ucuz."},
    "null": {"name": "Büyüsüz Bölge", "p": 0.04, "msg": "Büyüsüz bölge: büyüler yarı güçte."},
}
ORDER = ("magnetic", "fog", "mana", "null")
FOG_DARK = 0.38
FOG_DETECT = 0.6
DIRS = ("doğu", "kuzeydoğu", "kuzey", "kuzeybatı", "batı", "güneybatı", "güney", "güneydoğu")


def zone_at(world, tx, ty):
    """Yüzeyde (tx, ty) hangi yerel kural bölgesinde: anahtar ya da None. Her hücrede en çok bir bölge."""
    if world is None or getattr(world, "depth", 0) or getattr(world, "gen_version", 2) == 1:
        return None
    s = derive_seed(world.seed, "zones39")
    cx, cy = tx // CELL, ty // CELL
    for gy in (cy - 1, cy, cy + 1):
        for gx in (cx - 1, cx, cx + 1):
            r = hash2(s, gx, gy)
            acc = 0.0
            kind = None
            for k in ORDER:
                acc += ZONES[k]["p"]
                if r < acc:
                    kind = k
                    break
            if kind is None:
                continue
            zx = gx * CELL + 20 + int(hash2(s + 1, gx, gy) * (CELL - 40))
            zy = gy * CELL + 20 + int(hash2(s + 2, gx, gy) * (CELL - 40))
            rad = 18 + hash2(s + 3, gx, gy) * 16
            if (tx - zx) ** 2 + (ty - zy) ** 2 <= rad * rad:
                return kind
    return None


def zone_center(world, kind, near_tx, near_ty, span=40):
    """Testler ve haritalar için: (near) çevresindeki bu türden ilk bölgenin merkezi."""
    s = derive_seed(world.seed, "zones39")
    cx, cy = near_tx // CELL, near_ty // CELL
    for d in range(span):
        for gy in range(cy - d, cy + d + 1):
            for gx in range(cx - d, cx + d + 1):
                if max(abs(gx - cx), abs(gy - cy)) != d:
                    continue
                r = hash2(s, gx, gy)
                acc = 0.0
                for k in ORDER:
                    acc += ZONES[k]["p"]
                    if r < acc:
                        if k == kind:
                            return (gx * CELL + 20 + int(hash2(s + 1, gx, gy) * (CELL - 40)),
                                    gy * CELL + 20 + int(hash2(s + 2, gx, gy) * (CELL - 40)))
                        break
    return None


class ZoneMixin:
    def zone39(self):
        p = self.player
        surf = getattr(self, "surface", None) or self.world
        if getattr(self, "depth", 0):
            return None
        return zone_at(surf, int(p.x // TILE), int(p.y // TILE))

    def _fog_cleared(self):
        light = float(self.player_light()) if hasattr(self, "player_light") else 0.0
        return light > 100 or self.stat("light") > 0          # 70/75 = el boş (çıplak göz)

    def iron_pieces39(self):
        n = 0
        for s in self.equipment.values():
            if s and ITEMS.get(s[0], {}).get("material") in ("iron", "steel") and ITEMS[s[0]].get("cat") == "armor":
                n += 1
        return n

    def compass_facing(self):
        """Haritanın yön oku: manyetik bölgede sabit olmayan, yanlış bir açıyla döner."""
        fx, fy = self.player.facing
        if self.zone39() != "magnetic":
            return fx, fy
        a = math.atan2(fy, fx) + 2.3 + math.sin(self.play_time * 0.7) * 1.1
        return math.cos(a), math.sin(a)

    def zone_second(self):
        z = self.zone39()
        last = self.__dict__.get("_zone39")
        if z != last:
            self._zone39 = z
            if z is not None:
                self.msg(ZONES[z]["msg"], 4)
                seen = self.__dict__.setdefault("zones39_seen", set())
                if z not in seen:
                    seen.add(z)
                    if hasattr(self, "journal_event"):
                        self.journal_event("Yerel kural bölgesi keşfedildi: %s" % ZONES[z]["name"])
            elif last is not None:
                self.msg("%s bölgesinden çıktın." % ZONES[last]["name"], 2)
        self._air_current()

    def _air_current(self):
        """Yeraltında yakındaki gizli duvar yönünde hava akımı (toz) ve mesaj."""
        if not getattr(self, "depth", 0):
            return
        from ..biomes import SECRET_WALL
        w = self.world
        p = self.player
        ptx, pty = int(p.x // TILE), int(p.y // TILE)
        best = None
        for ty in range(pty - 9, pty + 10):
            for tx in range(ptx - 9, ptx + 10):
                if w.tile_at(tx, ty) == SECRET_WALL:
                    d = (tx - ptx) ** 2 + (ty - pty) ** 2
                    if best is None or d < best[0]:
                        best = (d, tx, ty)
        if best is None:
            return
        _, tx, ty = best
        dx, dy = tx - ptx, ty - pty
        if hasattr(self, "fx"):
            m = math.hypot(dx, dy) or 1.0
            self.fx("dust", p.x + dx / m * 20, p.y + dy / m * 20, 0.6) if self.rng.random() < 0.5 else None
        told = self.__dict__.setdefault("_air39", set())
        key = (getattr(self, "depth", 0), tx, ty)
        if key not in told:
            told.add(key)
            ang = math.degrees(math.atan2(dy, dx)) % 360
            self.msg("Hava akımı hissediyorsun: toz %s yönüne akıyor. Orada gizli bir açıklık olabilir." %
                     DIRS[int((ang + 22.5) // 45) % 8], 4)


def install(Game):
    from ..entities import AnimalManager
    for k, v in ZoneMixin.__dict__.items():
        if not k.startswith("__"):
            setattr(Game, k, v)

    orig_vd = Game.view_darkness

    def view_darkness(self):
        d = orig_vd(self)
        if self.zone39() == "fog":
            add = FOG_DARK * 0.2 * (0.3 if self._fog_cleared() else 1.0)      # 1.0.0.4.4: sis karartmaz, beyaz pus çizilir
            d = min(0.92, d + add)
        return d

    Game.view_darkness = view_darkness

    orig_compass = Game.use_compass

    def use_compass(self):
        if self.zone39() == "magnetic":
            self.msg("Pusula iğnesi deli gibi dönüyor: burada yön gösteremiyor (manyetik bölge).", 3)
            return True
        return orig_compass(self)

    Game.use_compass = use_compass

    orig_mb = Game.move_bonus

    def move_bonus(self):
        b = orig_mb(self)
        if self.zone39() == "magnetic":
            b -= min(0.12, 0.03 * self.iron_pieces39())
        return b

    Game.move_bonus = move_bonus

    orig_ss = Game.spell_stats

    def spell_stats(self, sid):
        out = orig_ss(self, sid)
        z = self.zone39()
        if z == "mana":
            out["dmg"] *= 1.3
            out["cost"] *= 0.7
        elif z == "null":
            out["dmg"] *= 0.5
        return out

    Game.spell_stats = spell_stats

    orig_pred = AnimalManager._ai_predator

    def _ai_predator(self, a, dt, *args, **kw):
        g = self.game
        if g.zone39() != "fog" or g._fog_cleared():
            return orig_pred(self, a, dt, *args, **kw)
        old = g.rules.get("detect", 1.0)
        g.rules["detect"] = old * FOG_DETECT
        try:
            return orig_pred(self, a, dt, *args, **kw)
        finally:
            g.rules["detect"] = old

    AnimalManager._ai_predator = _ai_predator

    orig_update = Game.update

    def update(self, dt, mx=0.0, my=0.0, run=False):
        orig_update(self, dt, mx, my, run)
        if getattr(self, "is_client", False) or self.dead:
            return
        self._z39 = getattr(self, "_z39", 0.0) + min(dt, 0.1)
        if self._z39 >= 1.0:
            self._z39 = 0.0
            self.zone_second()

    Game.update = update

    try:                                      # misafir: bölge bilgisi kendi ekranında (Host'a bağlı değil)
        from ..net.client_game import ClientGame
    except Exception:
        return
    orig_cu = ClientGame.client_update

    def client_update(self, dt, mx=0.0, my=0.0, run=False):
        r = orig_cu(self, dt, mx, my, run)
        self._z39 = getattr(self, "_z39", 0.0) + min(dt, 0.1)
        if self._z39 >= 1.0 and not self.dead:
            self._z39 = 0.0
            self.zone_second()
        return r

    ClientGame.client_update = client_update
