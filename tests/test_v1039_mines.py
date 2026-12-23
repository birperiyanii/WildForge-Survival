"""1.0.0.3.9 maden cevherleri: kat sırası, tohuma göre rastgele bolluk, nadirler az."""
import collections
import unittest

from game.game_state import Game
from game import underground as U
from game.ores import ORES
from game.v1039 import mines as M


def count(seed, d, r=90, step=3):
    g = Game(seed=seed)
    L = U.CaveLayer(g.seed, d, g.world)
    sx, sy = g.world.spawn_tile
    c = collections.Counter()
    for ty in range(sy - r, sy + r, step):
        for tx in range(sx - r, sx + r, step):
            o = L._vein(tx, ty)
            if o:
                c[o] += 1
    return L, c


class Mines(unittest.TestCase):
    def test_layers(self):
        self.assertEqual(set(ORES["diamond"]["depths"]), {5})
        self.assertEqual(set(ORES["coal"]["depths"]), {1, 2, 3})
        self.assertGreater(ORES["iron_ore"]["depths"][2], ORES["iron_ore"]["depths"][3])
        self.assertNotIn(1, ORES["iron_ore"]["depths"])
        self.assertIn(5, ORES["obsidian"]["depths"])            # bir alt katta nadiren

    def test_seed_varies_and_less_than_today(self):
        a, _ = count(11, 1, r=10)
        b, _ = count(98765, 1, r=10)
        self.assertNotEqual(M.density(a), M.density(b))
        for L in (a, b):
            self.assertTrue(0.5 <= M.density(L) <= 0.85)
        self.assertNotEqual(M.abundance(a, "coal"), M.abundance(b, "coal"))

    def test_rare_less_than_common(self):
        for seed in (3, 404, 2024):
            g = Game(seed=seed)
            L = U.CaveLayer(g.seed, 5, g.world)
            self.assertLess(M.abundance(L, "starstone"), 0.12 * 1.6 + 1e-9)
            self.assertGreater(0.4 * 1.0, M.abundance(L, "starstone"))

    def test_deep_layer_has_strong_ores(self):
        _, c = count(12345, 5)
        self.assertIn("diamond", c)
        self.assertNotIn("coal", c)
        self.assertNotIn("copper_ore", c)


if __name__ == "__main__":
    unittest.main()
