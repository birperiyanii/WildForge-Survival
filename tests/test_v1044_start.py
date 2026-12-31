"""1.0.0.4.4: sıfırdan başlayan oyuncu tıkanmaz (elle üretim listesi, bakırdan ilk örs, her tarife ulaşılması)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
from game.game_state import Game, ITEMS  # noqa: E402
from game.v1044.handcraft import HAND  # noqa: E402


class Start(unittest.TestCase):
    def test_every_recipe_reachable(self):
        from reach44 import closed
        for mode in ("infinite", "easy"):
            rs = [r for r in Game(seed=1, mode=mode).recipes if not ITEMS[r["out"]].get("retired")]
            have, bad, steps, tier = closed(rs)
            self.assertEqual([r["id"] for r in bad], [], mode)
            self.assertEqual(tier, 5)

    def test_hand_list(self):
        g = Game(seed=1)
        self.assertEqual({r["out"] for r in g.recipes if not r["station"] and not ITEMS[r["out"]].get("retired")}, set(HAND))

    def test_first_anvil_from_copper(self):
        """Demir cevheri bakır kazma ister; örs hem demirden hem bakırdan yapılır, tek üründür."""
        g = Game(seed=1)
        rs = [r for r in g.recipes if r["out"] == "anvil"]
        self.assertEqual([sorted(r["needs"]) for r in rs], [["iron_ingot", "stone"], ["copper_ingot", "stone"]])
        g.inventory.add("copper_ingot", 4)
        g.inventory.add("stone", 4)
        self.assertEqual(g.craft_status("copper_anvil"), "station")


if __name__ == "__main__":
    unittest.main()
