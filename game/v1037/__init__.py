"""v1.0.0.3.7 paketi: 3.4 cihaz testi hataları + PDF v1.2.3 (yerleşimler), v1.2.4 (ticaret yolları),
v1.2.5 (loncalar ve uzmanlıklar). game_state.py sonunda install(Game) ile bağlanır; kayıtta "v1037" anahtarı."""

from . import fixes

fixes.register()


def install(Game):
    from .behavior import BehaviorMixin
    from . import materials
    materials.register()
    mixins = [BehaviorMixin, materials.MaterialMixin]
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
    keep = {"reel": "_reel_v1034", "sleep": "_sleep_v1034", "build_cost": "_build_cost_v1034",
            "build_cycle_wood": "_build_cycle_wood_v1034"}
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

    Game.__init__ = __init__
    Game.update = update
    Game._to_save = _to_save
    Game.from_save = classmethod(from_save)
    if not hasattr(Game, "_init_v1037"):
        Game._init_v1037 = lambda self, data=None: None
        Game.v1037_dump = lambda self: {}
        Game.update_v1037 = lambda self, dt: None
