"""Tests for layer-scoped multiplayer runtime ownership."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from game.layer_runtime import LayerRuntime, LayerRuntimeRegistry


class Actor:
    pass


class LayerRuntimeTests(unittest.TestCase):
    def setUp(self):
        self.surface = object()
        self.registry = LayerRuntimeRegistry(
            self.surface, lambda depth: LayerRuntime(depth, ("world", depth)))

    def test_surface_runtime_uses_existing_surface_world(self):
        runtime = self.registry.get(0)
        self.assertEqual(runtime.depth, 0)
        self.assertIs(runtime.world, self.surface)

    def test_same_layer_actors_share_one_runtime(self):
        host, guest = Actor(), Actor()
        host_runtime = self.registry.bind(host, 2)
        guest_runtime = self.registry.bind(guest, 2)
        self.assertIs(host_runtime, guest_runtime)
        self.assertIs(self.registry.for_actor(host), self.registry.for_actor(guest))

    def test_different_layers_have_isolated_mutable_state(self):
        host, guest = Actor(), Actor()
        surface = self.registry.bind(host, 0)
        cave = self.registry.bind(guest, 3)
        cave.bosses.append("cave-boss")
        cave.wall_hp[(4, 5)] = 2
        self.assertIsNot(surface, cave)
        self.assertEqual(surface.bosses, [])
        self.assertEqual(surface.wall_hp, {})
        self.assertEqual(cave.depth, 3)

    def test_snapshot_exposes_all_layer_owned_state(self):
        runtime = self.registry.get(2)
        refs = runtime.snapshot_refs()
        for key in ("world", "animals", "bosses", "projectiles", "active_npcs",
                    "wall_hp", "collapse", "flood"):
            self.assertIs(refs[key], getattr(runtime, key))
        for key in ("depth", "gas_t", "drip_t", "chunk_t", "mechanic_t", "portal_t"):
            self.assertEqual(refs[key], getattr(runtime, key))

    def test_layer_timers_and_hazards_are_isolated(self):
        surface = self.registry.get(0)
        cave = self.registry.get(2)
        cave.gas_t = 3.5
        cave.drip_t = 1.25
        cave.collapse[(8, 9)] = 2.0
        self.assertEqual(surface.gas_t, 0.0)
        self.assertEqual(surface.drip_t, 6.0)
        self.assertEqual(surface.collapse, {})

    def test_capture_and_bind_round_trip_layer_state(self):
        runtime = self.registry.get(2)
        class GameState:
            pass
        game = GameState()
        game.world = runtime.world
        game.depth = 2
        game.animals = ["animals"]
        game.bosses = ["boss"]
        game.projectiles = ["projectile"]
        game.active_npcs = ["npc"]
        game._wall_hp = {"wall": 3}
        game._collapse = {"tile": 1.5}
        game._flood = {"flooded-tile": 2.5}
        game._gas_t = 2.0
        game._drip_t = 4.0
        game._chunk_t = 0.2
        game._mech_t = 0.3
        game._portal_t = 12.0

        runtime.capture_from(game)
        game.world = object()
        game.animals = []
        game.bosses = []
        game.projectiles = []
        game.active_npcs = []
        game._wall_hp = {}
        game._collapse = {}
        game._flood = {}
        game._gas_t = game._drip_t = game._chunk_t = 0.0
        game._mech_t = game._portal_t = 0.0

        runtime.bind_to(game)
        self.assertIs(game.world, runtime.world)
        self.assertEqual(game.depth, 2)
        self.assertEqual(game.animals, ["animals"])
        self.assertEqual(game.bosses, ["boss"])
        self.assertEqual(game.projectiles, ["projectile"])
        self.assertEqual(game.active_npcs, ["npc"])
        self.assertEqual(game._wall_hp, {"wall": 3})
        self.assertEqual(game._collapse, {"tile": 1.5})
        self.assertEqual(game._flood, {"flooded-tile": 2.5})
        self.assertEqual((game._gas_t, game._drip_t, game._chunk_t), (2.0, 4.0, 0.2))
        self.assertEqual((game._mech_t, game._portal_t), (0.3, 12.0))

    def test_loaded_current_layer_is_bound_before_first_update(self):
        from game.game_state import Game

        game = Game(seed=17)
        game.change_depth(1, 0, 0)
        game._chunk_t = 0.2
        game._mech_t = 0.3
        loaded = Game.from_save(game.to_save())
        runtime = loaded.layer_runtimes.for_actor(loaded.host_actor)

        self.assertEqual(runtime.depth, loaded.depth)
        self.assertIs(loaded.world, runtime.world)
        self.assertEqual((loaded._chunk_t, loaded._mech_t), (0.2, 0.3))
        loaded.update(0.05)

    def test_depth_transition_captures_the_live_layer(self):
        from game.game_state import Game

        game = Game(seed=19)
        live_world = game.world
        live_animals = game.animals
        game.host_actor.layer_runtime = game.layer_runtimes.get(2)

        self.assertTrue(game.change_depth(1, 0, 0))
        self.assertEqual(game.host_actor.layer_runtime.depth, 1)
        self.assertIs(game.layer_runtimes.get(0).world, live_world)
        self.assertIs(game.layer_runtimes.get(0).animals, live_animals)

    def test_bind_rejects_missing_layer_animal_manager(self):
        runtime = self.registry.get(2)
        class GameState:
            pass
        with self.assertRaises(RuntimeError):
            runtime.bind_to(GameState())

    def test_capture_rejects_a_different_depth(self):
        runtime = self.registry.get(2)
        class GameState:
            depth = 3
        with self.assertRaises(ValueError):
            runtime.capture_from(GameState())

    def test_runtime_is_reused_after_actor_leaves_and_returns(self):
        actor = Actor()
        first = self.registry.bind(actor, 4)
        self.registry.bind(actor, 0)
        returned = self.registry.bind(actor, 4)
        self.assertIs(first, returned)

    def test_invalid_depth_is_rejected(self):
        with self.assertRaises(ValueError):
            self.registry.get(-1)

    def test_factory_must_return_matching_runtime(self):
        registry = LayerRuntimeRegistry(self.surface, lambda depth: object())
        with self.assertRaises(TypeError):
            registry.get(1)


if __name__ == "__main__":
    unittest.main()
