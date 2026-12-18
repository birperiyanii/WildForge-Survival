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
                    "wall_hp", "collapse"):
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
