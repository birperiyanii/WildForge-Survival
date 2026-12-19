"""Layer-scoped runtime ownership for independent multiplayer exploration.

A runtime is shared by every actor currently on the same world layer. Actors on
different layers reference different runtimes. This module deliberately does
not tick or serialize gameplay systems; Game owns those policies.
"""


class LayerRuntime:
    """Mutable simulation state belonging to one world layer."""

    def __init__(self, depth, world):
        self.depth = int(depth)
        self.world = world
        self.animals = None
        self.bosses = []
        self.projectiles = []
        self.active_npcs = []
        self.wall_hp = {}
        self.collapse = {}
        self.flood = {}
        self.gas_t = 0.0
        self.drip_t = 6.0
        self.chunk_t = 0.0
        self.mechanic_t = 0.0
        self.portal_t = -99.0
        self.regrow_t = 0.0

    def snapshot_refs(self):
        """Return stable references used by Game's temporary actor binding."""
        return {
            "world": self.world,
            "depth": self.depth,
            "animals": self.animals,
            "bosses": self.bosses,
            "projectiles": self.projectiles,
            "active_npcs": self.active_npcs,
            "wall_hp": self.wall_hp,
            "collapse": self.collapse,
            "flood": self.flood,
            "gas_t": self.gas_t,
            "drip_t": self.drip_t,
            "chunk_t": self.chunk_t,
            "mechanic_t": self.mechanic_t,
            "portal_t": self.portal_t,
            "regrow_t": self.regrow_t,
        }

    def capture_from(self, game):
        """Capture the live Game fields owned by this layer."""
        if int(game.depth) != self.depth:
            raise ValueError("cannot capture Game state from a different layer")
        self.world = game.world
        self.animals = game.animals
        self.bosses = game.bosses
        self.projectiles = game.projectiles
        self.active_npcs = game.active_npcs
        self.wall_hp = game._wall_hp
        self.collapse = game._collapse
        self.flood = game._flood
        self.gas_t = game._gas_t
        self.drip_t = game._drip_t
        self.chunk_t = float(getattr(game, "_chunk_t", 0.0) or 0.0)
        self.mechanic_t = getattr(game, "_mech_t", 0.0)
        self.portal_t = getattr(game, "_portal_t", -99.0)
        self.regrow_t = getattr(game, "_regrow_t", 0.0)

    def to_save(self):
        """Serialize mutable layer simulation state; world geometry is saved by Game."""
        return {
            "depth": self.depth,
            "animals": self.animals.to_list() if self.animals is not None else [],
            "animal_hunted": [[x, y, value] for (x, y), value in self.animals.hunted.items()]
                              if self.animals is not None else [],
            "animal_seen_rare": sorted(self.animals._seen_rare) if self.animals is not None else [],
            "bosses": [{
                "bid": boss.bid, "x": boss.x, "y": boss.y, "hp": boss.hp, "max_hp": boss.max_hp,
                "home": list(boss.home), "phase": boss.phase, "cds": dict(boss.cds),
                "action": boss.action, "zones": boss.zones, "hurt": boss.hurt,
                "face": list(boss.face), "vx": boss.vx, "vy": boss.vy, "anim": boss.anim,
                "fight_t": boss.fight_t, "global_cd": boss.global_cd,
                "dmg_m": boss.dmg_m, "rate_m": boss.rate_m,
            } for boss in self.bosses if getattr(boss, "alive", False)],
            "projectiles": [dict(projectile) for projectile in self.projectiles],
            "wall_hp": [[x, y, hp] for (x, y), hp in self.wall_hp.items()],
            "collapse": [[x, y, timer] for (x, y), timer in self.collapse.items()],
            "flood": [[x, y, timer] for (x, y), timer in self.flood.items()],
            "gas_t": self.gas_t,
            "drip_t": self.drip_t,
            "chunk_t": self.chunk_t,
            "mechanic_t": self.mechanic_t,
            "portal_t": self.portal_t,
            "regrow_t": self.regrow_t,
        }

    def load_save(self, data, game):
        """Restore layer-owned simulation state after its world has been constructed."""
        if int(data.get("depth", self.depth)) != self.depth:
            raise ValueError("saved layer runtime depth does not match its registry key")
        from .entities import AnimalManager
        self.animals = AnimalManager(game)
        self.animals.load_list(data.get("animals", []))
        self.animals.hunted = {
            (int(x), int(y)): float(value)
            for x, y, value in data.get("animal_hunted", [])
            if isinstance(x, (int, float)) and isinstance(y, (int, float)) and
            isinstance(value, (int, float))
        }
        self.animals._seen_rare = set(data.get("animal_seen_rare", []))
        from .bosses import Boss, BOSSES
        self.bosses = []
        for saved in data.get("bosses", []):
            if not isinstance(saved, dict) or saved.get("bid") not in BOSSES:
                continue
            boss = Boss(saved["bid"], float(saved.get("x", 0)), float(saved.get("y", 0)))
            boss.hp = float(saved.get("hp", boss.hp))
            boss.max_hp = float(saved.get("max_hp", boss.max_hp))
            boss.home = tuple(saved.get("home", boss.home))
            boss.phase = int(saved.get("phase", 0))
            boss.cds = dict(saved.get("cds", {}))
            boss.action = saved.get("action") if isinstance(saved.get("action"), dict) else None
            boss.zones = list(saved.get("zones", []))
            boss.hurt = float(saved.get("hurt", 0.0))
            boss.face = tuple(saved.get("face", boss.face))
            boss.vx, boss.vy = float(saved.get("vx", 0.0)), float(saved.get("vy", 0.0))
            boss.anim = float(saved.get("anim", 0.0))
            boss.fight_t = float(saved.get("fight_t", 0.0))
            boss.global_cd = float(saved.get("global_cd", 1.2))
            boss.dmg_m = float(saved.get("dmg_m", boss.dmg_m))
            boss.rate_m = float(saved.get("rate_m", boss.rate_m))
            self.bosses.append(boss)
        self.projectiles = [dict(projectile) for projectile in data.get("projectiles", [])
                            if isinstance(projectile, dict)]
        self.wall_hp = {(int(x), int(y)): float(hp)
                        for x, y, hp in data.get("wall_hp", [])
                        if isinstance(x, (int, float)) and isinstance(y, (int, float))}
        self.collapse = {(int(x), int(y)): float(timer)
                         for x, y, timer in data.get("collapse", [])
                         if isinstance(x, (int, float)) and isinstance(y, (int, float))}
        self.flood = {(int(x), int(y)): float(timer)
                       for x, y, timer in data.get("flood", [])
                       if isinstance(x, (int, float)) and isinstance(y, (int, float))}
        self.gas_t = float(data.get("gas_t", 0.0))
        self.drip_t = float(data.get("drip_t", 6.0))
        self.chunk_t = float(data.get("chunk_t", 0.0) or 0.0)
        self.mechanic_t = float(data.get("mechanic_t", 0.0))
        self.portal_t = float(data.get("portal_t", -99.0))
        self.regrow_t = float(data.get("regrow_t", 0.0))
        self.active_npcs = []

    def bind_to(self, game):
        """Bind this layer's live state onto a Game during an actor turn."""
        if self.animals is None:
            raise RuntimeError("layer runtime has no AnimalManager; refusing cross-layer fallback")
        game.world = self.world
        game.depth = self.depth
        game.animals = self.animals
        game.bosses = self.bosses
        game.projectiles = self.projectiles
        game.active_npcs = self.active_npcs
        game._wall_hp = self.wall_hp
        game._collapse = self.collapse
        game._flood = self.flood
        game._gas_t = self.gas_t
        game._drip_t = self.drip_t
        game._chunk_t = self.chunk_t
        game._mech_t = self.mechanic_t
        game._portal_t = self.portal_t
        game._regrow_t = self.regrow_t


class LayerRuntimeRegistry:
    """Own exactly one live runtime per layer for a multiplayer world."""

    def __init__(self, surface_world, runtime_factory):
        self._factory = runtime_factory
        self._runtimes = {0: LayerRuntime(0, surface_world)}

    def get(self, depth):
        depth = int(depth)
        if depth < 0:
            raise ValueError("layer depth cannot be negative")
        runtime = self._runtimes.get(depth)
        if runtime is None:
            runtime = self._factory(depth)
            if not isinstance(runtime, LayerRuntime):
                raise TypeError("runtime_factory must return LayerRuntime")
            if runtime.depth != depth:
                raise ValueError("runtime_factory returned the wrong depth")
            self._runtimes[depth] = runtime
        return runtime

    def bind(self, actor, depth):
        """Associate an actor with the shared runtime for the requested layer."""
        runtime = self.get(depth)
        actor.layer_runtime = runtime
        return runtime

    def for_actor(self, actor):
        runtime = getattr(actor, "layer_runtime", None)
        if runtime is None:
            raise LookupError("actor has no layer runtime")
        return runtime

    def depths(self):
        return tuple(sorted(self._runtimes))
