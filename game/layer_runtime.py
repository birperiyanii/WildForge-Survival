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
        self.gas_t = 0.0
        self.drip_t = 6.0
        self.chunk_t = 0.0
        self.mechanic_t = 0.0
        self.portal_t = -99.0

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
            "gas_t": self.gas_t,
            "drip_t": self.drip_t,
            "chunk_t": self.chunk_t,
            "mechanic_t": self.mechanic_t,
            "portal_t": self.portal_t,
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
        self.gas_t = game._gas_t
        self.drip_t = game._drip_t
        self.chunk_t = getattr(game, "_chunk_t", 0.0)
        self.mechanic_t = getattr(game, "_mech_t", 0.0)
        self.portal_t = getattr(game, "_portal_t", -99.0)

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
        game._gas_t = self.gas_t
        game._drip_t = self.drip_t
        game._chunk_t = self.chunk_t
        game._mech_t = self.mechanic_t
        game._portal_t = self.portal_t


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
