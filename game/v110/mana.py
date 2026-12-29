"""v1.1.0 mana erişimi. Oyunda TEK mana vardır: v1.0.0.3.4'te eklenen player.mana / player.max_mana (HUD'daki mana
barı, 45 sn'de dolar, config.MANA_REGEN; yenilenme game_state içinde). Büyü sistemi bu küçük arayüz üzerinden okur ve harcar:

    get() -> float      max() -> float      spend(n) -> bool      give(n)      refund(n)      regen(dt, mult)

Ek yenilenme (ekipman, iksir, rün: stat("mana_regen")) CombatV110Mixin.combat_player_tick içinde aynı alana
eklenir. En yüksek mana: v1.0.0.3.4 apply_skills (100 + Büyü Kabı) + ekipman stat("mana_max") (bkz. apply_skills
sarmalayıcısı, v110/__init__.py)."""


from .. import config as C


class PlayerMana:
    __slots__ = ("g",)

    def __init__(self, game):
        self.g = game

    def _p(self):
        return self.g.player

    def get(self):
        return float(getattr(self._p(), "mana", 0.0))

    def max(self):
        return float(getattr(self._p(), "max_mana", 100.0))

    def spend(self, n):
        p = self._p()
        if getattr(p, "mana", 0.0) + 1e-6 < n:
            return False
        p.mana -= n
        return True

    def give(self, n):
        p = self._p()
        p.mana = min(self.max(), self.get() + max(0.0, n))

    refund = give

    def regen(self, dt, mult=1.0):
        self.give(C.MANA_REGEN * mult * dt)
