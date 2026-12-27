"""1.0.0.4.2 "Aç / Kapa" oynanış ayarları (kullanıcı 2026-12-24 03:03-03:06). Kurallar modes.rules_for'da "t_*" anahtarıdır;
burada her biri oyunun ilgili yerine bağlanır. Ayar açıkken hiçbir şey değişmez."""

from ..config import TILE

MAGIC_OFF = "Bu dünyada büyücülük kapalı."


def on(g, key):
    return (getattr(g, "rules", None) or {}).get(key, True)


def magic_item(info):
    """Yalnız büyüyle işleyen eşya mı (asa, parşömen, büyü kitabı)?"""
    return bool(info.get("cast") or info.get("spell_scroll") or info.get("written_spell") or info.get("class") == "magic" or
                info.get("sub") in ("staff", "spell_staff", "book", "scroll", "tome"))


def _wrap(cls, name, make):
    f = getattr(cls, name, None)
    if f is not None:
        setattr(cls, name, make(f))


def install(Game):
    from ..entities import AnimalManager as AM, SPECS
    from ..ecosystem import eco
    from ..health import Health
    from ..items import ITEMS
    from ..v1037.vehicles37 import VEH
    from .. import v1036_fluids as F

    # ------------------------------------------------ ihtiyaçlar
    _us = Game._update_survival

    def _update_survival(self, dt):
        p = self.player
        if not on(self, "t_hunger"):
            p.hunger = 100.0
            self.health.nutrition = max(self.health.nutrition, 70.0)
        if not on(self, "t_thirst"):
            p.thirst = 100.0
        if not on(self, "t_energy"):
            self.health.stamina = 100.0
        return _us(self, dt)
    Game._update_survival = _update_survival

    _sp = Health.spend

    def spend(self, amount):
        g = self.game
        if not on(g, "t_energy"):
            return
        return _sp(self, amount)
    Health.spend = spend

    _hu = Health.update

    def update(self, dt, *a, **k):
        r = _hu(self, dt, *a, **k)
        g = self.game
        if not on(g, "t_temp"):
            self.body_temp, self.cold_exposure = 37.0, 0.0
        if not on(g, "t_energy"):
            self.stamina = 100.0
        return r
    Health.update = update
    _wrap(Game, "sleep_cold", lambda f: lambda self, kind: on(self, "t_temp") and f(self, kind))

    def _eat(f):
        def eat(self, slot_idx):
            if on(self, "t_hunger"):
                return f(self, slot_idx)
            s = self.inventory.slots[slot_idx]
            food = ITEMS[s[0]].get("food", 0) if s else 0
            if not food:
                return f(self, slot_idx)
            p = self.player                                  # açlık kapalı: yemek yalnız can verir (doyurmanın yarısı)
            if p.health >= p.max_health - 0.5 and not ITEMS[s[0]].get("effect"):
                self.msg("Canın zaten dolu.", 1.6)
                return False
            p.hunger = 40.0
            r = f(self, slot_idx)
            if r is not False:
                p.health = min(p.max_health, p.health + food * 0.5)
                self.floater(p.x, p.y + 30, "+%d can" % max(1, round(food * 0.5)))
            p.hunger = 100.0
            return r
        return eat
    _wrap(Game, "eat", _eat)

    def _wun(f):
        def would_use_now(self, it, info=None):
            info = info or ITEMS.get(it, {})
            if info.get("food") and not on(self, "t_hunger"):
                return self.player.health < self.player.max_health - 0.5
            return f(self, it, info)
        return would_use_now
    _wrap(Game, "would_use_now", _wun)

    # ------------------------------------------------ yaralar
    def _pst(f):
        def player_status(self, sid, *a, **k):
            if sid == "bleed" and not on(self, "t_wounds"):
                return False
            return f(self, sid, *a, **k)
        return player_status
    _wrap(Game, "player_status", _pst)
    _wrap(Game, "_fall", lambda f: lambda self, drop: f(self, drop) if on(self, "t_fall") else None)

    # ------------------------------------------------ canlılar
    def _surface(g):
        return not getattr(g, "depth", 0)

    def _wts(f):
        def weights(self, biome, air):
            g = self.game
            if on(g, "t_night") or not _surface(g) or not g.is_night():
                return f(self, biome, air)
            nd = g.__dict__.get("is_night")
            g.is_night = lambda: False                       # gündüzün canlıları doğar
            try:
                out = f(self, biome, air)
            finally:
                if nd is None:
                    del g.is_night
                else:
                    g.is_night = nd
            return [(k, w) for k, w in out if SPECS[k]["ai"] != "predator" and eco(k).get("active") != "night"]
        return weights
    _wrap(AM, "_weights", _wts)

    _pred = AM._ai_predator

    def ai_predator(self, a, dt):
        g = self.game
        if not on(g, "t_night") and _surface(g) and g.is_night() and a.angry <= 0:
            d = g.rules["detect"]
            g.rules["detect"] = 0.0
            try:
                return _pred(self, a, dt)
            finally:
                g.rules["detect"] = d
        return _pred(self, a, dt)
    AM._ai_predator = ai_predator
    _wrap(AM, "_wild_breeding", lambda f: lambda self: f(self) if on(self.game, "t_breed") else None)
    _wrap(Game, "_pet_breed", lambda f: lambda self, a: f(self, a) if on(self, "t_breed") else None)

    # ------------------------------------------------ hava ve gaz
    _wrap(Game, "weather_id", lambda f: lambda self: f(self) if on(self, "t_weather") or
          getattr(self, "weather_override", None) is not None else None)
    _wrap(Game, "rain_override", lambda f: lambda self, r: f(self, r if on(self, "t_weather") else 0.0))
    _wrap(Game, "fog_level", lambda f: lambda self: f(self) if on(self, "t_gas") else 0.0)

    _gz = F.gas_zones

    def gas_zones(world, *a):
        return [] if world.__dict__.get("_nogas42") else _gz(world, *a)
    gas_zones._v1037 = gas_zones._v1041 = True
    F.gas_zones = gas_zones

    # ------------------------------------------------ yer altı
    def _uu(f):
        def _update_underground(self, dt):
            gas, cave = on(self, "t_gas"), on(self, "t_cave")
            if gas and cave:
                return f(self, dt)
            h = self.health
            if not gas:
                c0 = h.contamination
                self._gas_t = 0.0
                self._warned.add("gas")
            if not cave:
                w, p = self.world, self.player
                t = (int(p.x // TILE), int(p.y // TILE))
                self._collapse[t] = 9.0                       # çatlak zemin uyarısı başlamaz
                self._flood = {}
            r = f(self, dt)
            if not gas:
                h.contamination = min(h.contamination, c0)
                self._gas_t = 0.0
            if not cave:
                self._collapse.clear()
            return r
        return _update_underground
    _wrap(Game, "_update_underground", _uu)
    for nm in ("_flood_check", "_flood_at", "_collapse_at"):
        _wrap(Game, nm, lambda f: lambda self, *a, **k: f(self, *a, **k) if on(self, "t_cave") else None)

    _upd = Game.update

    def g_update(self, dt, *a, **k):
        self.world.__dict__["_nogas42"] = not on(self, "t_gas")
        return _upd(self, dt, *a, **k)
    Game.update = g_update

    # ------------------------------------------------ büyücülük
    def _no_magic(f):
        def cast(self, *a, **k):
            if not on(self, "t_magic"):
                self.msg(MAGIC_OFF, 1.8)
                return False
            return f(self, *a, **k)
        return cast
    for nm in ("cast_spell", "cast_with_staff", "learn_spell"):
        _wrap(Game, nm, _no_magic)

    def _us2(f):
        def use_selected(self, *a, **k):
            it = self.selected_item()
            if it and magic_item(ITEMS[it]) and not on(self, "t_magic"):
                self.msg(MAGIC_OFF, 1.8)
                return
            return f(self, *a, **k)
        return use_selected
    _wrap(Game, "use_selected", _us2)

    def _int(f):
        def interact(self, *a, **k):
            it = self.selected_item()
            if it and not on(self, "t_magic") and magic_item(ITEMS[it]):
                self.msg(MAGIC_OFF, 1.8)
                self.player.action_cd = 0.4
                return
            return f(self, *a, **k)
        return interact
    _wrap(Game, "interact", _int)

    # ------------------------------------------------ üretim: büyü ve araç tarifleri kapanır
    def closed(self, rid):
        r = self.recipe_by_id.get(rid) or {}
        out = r.get("out")
        if out in VEH and not on(self, "t_vehicles"):
            return True
        return not on(self, "t_magic") and out in ITEMS and magic_item(ITEMS[out])
    Game.closed42 = closed

    _wrap(Game, "craft_status", lambda f: lambda self, rid: "locked" if closed(self, rid) else f(self, rid))
    _wrap(Game, "station_status", lambda f: lambda self, obj, rid: "locked" if closed(self, rid) else f(self, obj, rid))

    def _pl(f):
        def place_selected(self, *a, **k):
            it = self.selected_item()
            if it and ITEMS[it].get("place") in VEH and not on(self, "t_vehicles"):
                self.msg("Bu dünyada araçlar kapalı; yalnız sal ve tekne var.", 2.2)
                return False
            return f(self, *a, **k)
        return place_selected
    _wrap(Game, "place_selected", _pl)
