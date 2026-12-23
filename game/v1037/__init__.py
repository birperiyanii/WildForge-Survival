"""v1.0.0.3.7 paketi: 3.4 cihaz testi hataları + PDF v1.2.3 (yerleşimler), v1.2.4 (ticaret yolları),
v1.2.5 (loncalar ve uzmanlıklar). game_state.py sonunda install(Game) ile bağlanır; kayıtta "v1037" anahtarı."""

from . import fixes

fixes.register()


def install(Game):
    from .behavior import BehaviorMixin
    from . import materials
    materials.register()
    from .core import CoreMixin
    mixins = [BehaviorMixin, materials.MaterialMixin, CoreMixin]
    try:
        from .settlement import SettlementMixin
        mixins.append(SettlementMixin)
    except ImportError:
        pass
    try:
        from .trade import TradeMixin
        mixins.append(TradeMixin)
    except ImportError:
        pass
    try:
        from .guilds import GuildMixin
        mixins.append(GuildMixin)
    except ImportError:
        pass
    from . import liquids37                     # kova, iksir, karışım, boya, gaz maskesi/bombası, rüzgâr, sızıntı, buhar
    liquids37.register()
    from . import vehicles37                    # balon, kızak, kano, kazıcı, biçer (2026-12-23)
    vehicles37.register()
    from . import ecology                       # 3.4 hatası 3: gerçek dünya ekosistemi (biyom revizyonu 13)
    ecology.register()
    mixins.append(ecology.EcologyMixin)
    keep = {"reel": "_reel_v1034", "sleep": "_sleep_v1034", "build_cost": "_build_cost_v1034",
            "build_cycle_wood": "_build_cycle_wood_v1034", "_interact_object": "_interact_object_v1034",
            "use_selected": "_use_selected_v1034"}
    for name, old in keep.items():
        if not hasattr(Game, old) and hasattr(Game, name):
            setattr(Game, old, getattr(Game, name))
    for m in mixins:
        for name, val in m.__dict__.items():
            if name.startswith("__"):
                continue
            setattr(Game, name, val)

    orig_init = Game.__init__
    orig_update = Game.update
    orig_to_save = Game._to_save
    orig_from_save = Game.__dict__["from_save"].__func__

    def __init__(self, *a, **kw):
        orig_init(self, *a, **kw)
        self.sleeping = None
        self._init_v1037(None)

    def update(self, dt, mx=0.0, my=0.0, run=False):
        if getattr(self, "sleeping", None) and not self.dead:
            self._sleep_tick(min(dt, 0.1), mx, my)
            mx = my = 0.0
            run = False
        orig_update(self, dt, mx, my, run)
        if self.fishing:
            self._fish_v1037_tick(min(dt, 0.1))
        if not self.dead:
            self.update_v1037(min(dt, 0.1))

    def _to_save(self):
        d = orig_to_save(self)
        d["v1037"] = self.v1037_dump()
        return d

    def from_save(cls, data):
        g = orig_from_save(cls, data)
        g.sleeping = None
        g._init_v1037(data.get("v1037") if isinstance(data, dict) else None)
        return g

    from .. import game_state as _gs
    from .trade import ROADS
    for rid in ROADS:
        if rid not in _gs.BUILD_PIECES:
            _gs.BUILD_PIECES.append(rid)
    if "move_bonus" in Game.__dict__ or hasattr(Game, "move_bonus"):
        _mb = Game.move_bonus

        def move_bonus(self):
            b = _mb(self)
            w = self.world
            fl = w.floor_at(int(self.player.x // 32), int(self.player.y // 32)) if hasattr(w, "floor_at") else None
            if fl is not None and fl["kind"] in ROADS:
                b += ROADS[fl["kind"]][2] - 1.0          # v1.0.0.3.7 yollar: üzerinde daha hızlı yürünür
            return b
        Game.move_bonus = move_bonus
    if hasattr(Game, "mastery_xp"):            # v1.0.0.3.5 savaş/büyü ustalığı → lonca meslekleri (PDF v1.2.5 §1)
        _mxp = Game.mastery_xp

        def mastery_xp(self, b, n):
            _mxp(self, b, n)
            if hasattr(self, "prof"):
                self.guild_xp_event("m_" + b, n)
        Game.mastery_xp = mastery_xp
    if hasattr(Game, "spell_cast") or hasattr(Game, "cast_spell"):
        nm = "cast_spell" if hasattr(Game, "cast_spell") else "spell_cast"
        _cast = getattr(Game, nm)

        def cast(self, *a, **kw):
            r = _cast(self, *a, **kw)
            if r and hasattr(self, "prof"):
                self.guild_xp_event("spell", 1)
            return r
        setattr(Game, nm, cast)
    Game.__init__ = __init__
    Game.update = update
    Game._to_save = _to_save
    Game.from_save = classmethod(from_save)
    liquids37.install(Game)
    vehicles37.install(Game)
