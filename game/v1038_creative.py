"""v1.0.0.3.8 Yaratıcı mod (kullanıcı isteği, 2026-12-23). Yalnız Yaratıcı dünyada geçerlidir:

- açlık, susuzluk, enerji, mana ve can gerekmez (HUD'da çubuklar gizlenir, değerler hep dolu);
- karakter ölümsüzdür, hiçbir sağlık durumu (kesik, zehir, soğuk...) onu etkilemez;
- kırılabilen her şey en çok 2 vuruşta kırılır (alet gerekmez);
- gece karakterin çevresi elinde meşale varmış gibi hep aydınlıktır;
- hiçbir canlı karakterden kaçmaz;
- uçarken hız yürümekten ve koşmaktan belirgin biçimde fazladır.
Saf Python: Kivy gerektirmez."""

import math

TORCH_LIGHT = 150.0


def creative(g):
    r = getattr(g, "rules", None) or {}
    return bool(r.get("creative")) and not r.get("creative_survival")   # Hayatta kalma göstergeleri açıksa eskisi gibi


def keep_full(g):
    p = getattr(g, "player", None)
    if p is None:
        return
    h = getattr(g, "health", None)
    mx = 100.0
    if h is not None:
        try:
            mx = float(h.effects.get("max_health", 100.0))
        except Exception:
            mx = 100.0
        h.stamina = 100.0
        if getattr(h, "conditions", None):
            h.conditions.clear()
            h.effects = h._effects()
        if hasattr(h, "nutrition"):
            h.nutrition = max(h.nutrition, 80.0)
        if hasattr(h, "body_temp"):
            h.body_temp = 37.0
        if hasattr(h, "wet"):
            h.wet = 0.0
        if hasattr(h, "contamination"):
            h.contamination = 0.0
    p.health = max(p.health, mx)
    p.hunger = 100.0
    p.thirst = 100.0
    if hasattr(p, "max_mana"):
        p.mana = p.max_mana
    if hasattr(p, "breath"):
        p.breath = max(p.breath, 100.0)


def creative_clear_inventory(self):
    """Yaratıcı envanterde Hepsini Sil: çanta ve hızlı erişim yuvaları boşalır (kuşanılan ekipman kalır)."""
    inv = self.inventory
    n = 0
    for i, sl in enumerate(inv.slots):
        if sl:
            inv.slots[i] = None
            n += 1
    if n:
        inv._changed()          # v1.0.0.3.9 (kullanıcı: "Hepsini sil butonu çalışmıyor"): çanta ve hızlı erişim yeniden çizilsin
    return n


def install(Game):
    Game.creative_clear_inventory = creative_clear_inventory
    orig_update = Game.update

    def update(self, dt, mx=0.0, my=0.0, run=False):
        from .guard import safe
        if creative(self):
            safe("yaratıcı", keep_full, self)
        orig_update(self, dt, mx, my, run)
        if creative(self):
            safe("yaratıcı", keep_full, self)
    Game.update = update

    orig_mit = Game.mitigate_damage

    def mitigate_damage(self, amount, cause):
        if creative(self):
            return 0.0                                   # ölümsüz
        return orig_mit(self, amount, cause)
    Game.mitigate_damage = mitigate_damage

    orig_die = Game._die

    def _die(self):
        if creative(self):
            keep_full(self)
            return
        return orig_die(self)
    Game._die = _die

    orig_hit = Game._hit_resource

    def _hit_resource(self, obj, needed, allow_hand, wrong_msg):
        if not creative(self):
            return orig_hit(self, obj, needed, allow_hand, wrong_msg)
        hp0 = obj.get("_hp0")
        if hp0 is None:
            hp0 = obj["_hp0"] = max(1.0, float(obj.get("hp", 1)))
        obj["hp"] -= max(1.0, math.ceil(hp0 / 2.0))     # en çok 2 vuruş, alet gerekmez
        self.hit_fx[obj["id"]] = 0.15
        self.world.mark_changed(obj)
        return True
    Game._hit_resource = _hit_resource

    orig_light = Game.player_light

    def player_light(self):
        r = orig_light(self)
        return max(r, TORCH_LIGHT) if creative(self) else r
    Game.player_light = player_light


def install_animals(AnimalManager):
    orig = AnimalManager._player_threat

    def _player_threat(self, a, r):
        if creative(self.game):
            return False                                 # Yaratıcı: hiçbir canlı oyuncudan kaçmaz
        return orig(self, a, r)
    AnimalManager._player_threat = _player_threat
    orig_step = AnimalManager._step

    def _step(self, a, dt):
        if creative(self.game):
            a.flee_timer = 0.0
        return orig_step(self, a, dt)
    AnimalManager._step = _step
