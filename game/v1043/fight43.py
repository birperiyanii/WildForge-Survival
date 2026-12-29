"""1.0.0.4.3 yeni silahların dövüş davranışı: Teber ve Tırpan yay çizer, Bakır Kancalı Mızrak çeker, Ametist Tırpan mana verir,
Saçma Tüfeği altı saçma saçar."""
import math

from ..items import ITEMS


def install(Game):
    from ..v1040 import temper

    def threat(a):
        return getattr(a, "is_boss", False) or getattr(a, "angry", 0) > 0 or getattr(a, "grudge", 0) > 0 or \
            temper.mode(a) == "sight"

    _prof = Game.weapon_profile

    def weapon_profile(self, it, s):
        st = _prof(self, it, s)
        st["mana_hit"] += ITEMS[it].get("mana_hit", 0)
        return st
    Game.weapon_profile = weapon_profile

    _ammo = Game.ammo_for

    def ammo_for(self, info):
        if info.get("sub") == "scattergun":
            return "shot", {}
        return _ammo(self, info)
    Game.ammo_for = ammo_for

    _fire = Game.fire_v110

    def fire_v110(self, it, s, st, mult=1.0, mode="normal", spread=0, pierce=0, burst=0, ret=False):
        fan = ITEMS[it].get("fan43")
        if not fan:
            return _fire(self, it, s, st, mult, mode, spread, pierce, burst, ret)
        # bir Saçma bir atıştır: fırlayan parça sayısı yuvadan düşmez
        cr = self.rules["creative"]
        p = self.player
        if not cr and self.inventory.count("shot") < 1:
            self.msg("Saçma yok!", 1.5)
            p.action_cd = 0.4
            return True
        n0 = len(self.projectiles)
        self.rules["creative"] = True
        try:
            r = _fire(self, it, s, st, mult * (1.25 if spread else 1.0), mode, fan, 0, 0, False)
        finally:
            self.rules["creative"] = cr
        if not cr:
            self.inventory.remove("shot", 1)
            self.use_dur42(self.hotbar_index)
        for pr in self.projectiles[n0:]:
            pr["kind"] = "w24_sling"
            pr["it"] = it
            pr["fall43"] = 1
            v = self.rng.uniform(0.86, 1.14)
            pr["vx"] *= v
            pr["vy"] *= v
        return r
    Game.fire_v110 = fire_v110

    _try = Game.try_weapon_attack

    def try_weapon_attack(self, mult=1.0, mode="normal"):
        it, s = self.weapon()
        info = ITEMS.get(it, {}) if it else {}
        arc = info.get("arc") or info.get("sub") in ("halberd", "whip")
        if not (arc or info.get("hook")) or info.get("w24") or mode != "normal" or not self.st110.can_act():
            return _try(self, mult, mode)
        st = self.weapon_profile(it, s)
        main = self.melee_target(st["reach"])
        r = _try(self, mult, mode)
        if main is None:
            return r
        if info.get("hook"):
            pull(self, main)
        if arc:
            left = 1 if info.get("sub") != "scythe" else 3
            for a in self._arc_targets(st["reach"] + 4, 0.1):
                if left <= 0:
                    break
                if a is not main and a.alive and (a.kind == getattr(main, "kind", None) or threat(a)):
                    self.hit_target(a, dict(st, damage=st["damage"] * 0.75 * mult))
                    left -= 1
        return r
    Game.try_weapon_attack = try_weapon_attack

    def pull(self, a):
        """Kanca: ağır ve patron olmayan hedefi oyuncunun önüne kadar çeker."""
        p = self.player
        if not a.alive or getattr(a, "is_boss", False):
            return
        dx, dy = p.x - a.x, p.y - a.y
        d = math.hypot(dx, dy) or 1.0
        go = min(30.0, d - (a.radius + p.radius + 4))
        if go <= 0:
            return
        for k in (1.0, 0.6, 0.3):
            nx, ny = a.x + dx / d * go * k, a.y + dy / d * go * k
            if not self.world.collides(nx, ny, a.radius):
                a.x, a.y = nx, ny
                break
