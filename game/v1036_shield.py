"""v1.0.0.3.6 (kullanıcı): kalkan takılıyken savunma kendiliğinden olur.

Karakterin iki eli var: bir elde silah, öbüründe kalkan. Ayrı bir Savun düğmesi yok; kalkan takılıysa gelen
her vuruşu kalkan kendiliğinden karşılar ve oyuncu ana düğmeyle saldırmaya devam eder. Kendiliğinden savunmada
"kusursuz savunma" penceresi yoktur (o, eski elle savunmanın zamanlamasına bağlıydı); kalkan dayanıklılığı ve
kalkan kırılması aynen işler.
"""


def passive_block_ready(g):
    shield = g.equipment.get("offhand") if hasattr(g, "equipment") else None
    if not shield or (len(shield) >= 3 and shield[2] <= 0):
        return False
    dv = getattr(g, "def110", None)
    if dv is not None and dv.get("broken_t", 0) > 0:
        return False
    return True


def install(Game):
    orig = Game.mitigate_damage

    def mitigate_damage(self, amount, cause):
        if getattr(self, "blocking", False) or not passive_block_ready(self):
            return orig(self, amount, cause)
        dv = getattr(self, "def110", None)
        gt = dv.get("guard_t") if dv is not None else None
        self.blocking = True
        if dv is not None:
            dv["guard_t"] = 99.0                     # kusursuz savunma penceresi dışında
        try:
            return orig(self, amount, cause)
        finally:
            self.blocking = False
            if dv is not None and gt is not None:
                dv["guard_t"] = gt

    Game.mitigate_damage = mitigate_damage
    Game.passive_block_ready = passive_block_ready
