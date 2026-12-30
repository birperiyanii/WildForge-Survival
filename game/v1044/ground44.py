"""1.0.0.4.4 (kullanıcı 2026-12-30): "Zemini kazmak ve yüzeye blok eklemek dahili olarak kapalı gelecek hilelerden açılabilecek".

Kapalıyken kürekle zemin kazılmaz, toprak / kum / taş yere konup zemin yükseltilmez. Yapı kurmak, yığın toplamak, define kazmak,
maden duvarı kırmak ve Yaratıcı mod etkilenmez. Eskiden kazılmış çukur doğal yüksekliğine kadar doldurulabilir."""

KEY = "ground_edit"
OFF_MSG = "Zemin kazma ve yükseltme kapalı. Hileler'den açabilirsin."


def on(g):
    return bool(g.rules.get("creative")) or (getattr(g, "options", None) or {}).get(KEY) == "on" or bool(g.rules.get(KEY))


def set_on(g, v):
    g.options[KEY] = "on" if v else "off"
    g.rules[KEY] = bool(v)


def tell(g):
    now = g.play_time
    if now - g.__dict__.get("_ge_t", -99.0) > 6.0:
        g._ge_t = now
        g.msg(OFF_MSG, 2.4)


DESC = {"dirt": "Toprak yığınından kürekle toplanır.", "snow": "Kar yığınından kürekle toplanır.", "sand": "Kum yığınından kürekle, çöl taşlarından kazmayla toplanır.",
        "gravel": "Çakıl yığınından kürekle toplanır.", "clay": "Kil yığınından kürekle, kil yataklarından kazmayla toplanır.",
        "salt": "Tuz kristalinden kazmayla çıkar.", "rust_dirt": "Paslı toprak yığınından kürekle toplanır.",
        "shadow_dirt": "Gölge toprağı yığınından kürekle toplanır.", "stardust": "Yıldız tozu yığınından kazmayla toplanır.",
        "mud": "Bataklıktaki ve su kenarındaki çamur yığınından kürekle toplanır.", "ice": "Buz kütlesinden kazmayla çıkar.",
        "resin": "Reçine topağından baltayla toplanır."}


def install(Game):
    from .. import modes as M
    from ..items import ITEMS
    for k, v in DESC.items():
        if k in ITEMS:
            ITEMS[k]["desc"] = v
    from ..v1040 import feedback as F
    _rf = M.rules_for

    def rules_for(mode, overrides=None):
        r = _rf(mode, overrides)
        r[KEY] = (overrides or {}).get(KEY) == "on"
        return r
    M.rules_for = rules_for
    import sys
    for m in list(sys.modules.values()):                   # adı doğrudan almış modüller
        if getattr(m, "rules_for", None) is _rf:
            m.rules_for = rules_for

    _dig, _raise = Game._dig, Game._raise

    def dig(self, tx, ty, tool):
        if on(self):
            return _dig(self, tx, ty, tool)
        if not self._front_free(tx, ty):
            return False
        tell(self)
        self.player.action_cd = 0.4
        return True

    def raise_(self, tx, ty, it):
        if on(self):
            return _raise(self, tx, ty, it)
        t = self.terrain()
        if t.h(tx, ty) < t.natural(tx, ty):                # eski çukur doldurulur
            return _raise(self, tx, ty, it)
        if not self._front_free(tx, ty):
            return False
        tell(self)
        self.player.action_cd = 0.4
        return True
    Game._dig, Game._raise = dig, raise_

    _dt = F.dig_target

    def dig_target(g):
        q = _dt(g)
        if q is None or on(g):
            return q
        t = g.terrain()
        return q if q[2] == "raise" and t.h(q[0], q[1]) < t.natural(q[0], q[1]) else None
    F.dig_target = dig_target
    for m in list(sys.modules.values()):
        if getattr(m, "dig_target", None) is _dt:
            m.dig_target = dig_target

    _tn = getattr(Game, "kit_tile_need", None)
    if _tn is not None:
        Game.kit_tile_need = lambda self: _tn(self) if on(self) else None
