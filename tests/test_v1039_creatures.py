"""1.0.0.3.9: gece avcıları ve saldırgansız biyomlar."""
import unittest

from game.game_state import Game
from game import entities as E
from game.v1039.creatures import NO_AGGRO


def setup_wolf(g, night, kind="wolf"):
    g.time = 0.9 if night else 0.5
    p = g.player
    am = g.animals
    import random
    a = E.Animal(kind, p.x + 60, p.y, random.Random(1))
    a.age = "adult"
    am.animals.append(a)
    p.invuln = 0
    return a


class Creatures(unittest.TestCase):
    def test_day_wolf_ignores_player(self):
        g = Game(seed=5)
        a = setup_wolf(g, night=False)
        a.hunger = 50
        a.sleep = False
        g.animals._ai_predator(a, 0.1)
        self.assertNotEqual(a.state, "chase")

    def test_night_creature_attacks(self):              # 1.0.0.4: kurt gece de vurulmadan saldırmaz (test_v1040_temper)
        g = Game(seed=5)
        a = setup_wolf(g, night=True, kind="magma_hound")
        a.hunger = 50
        a.sleep = False
        g.animals._ai_predator(a, 0.1)
        self.assertEqual(a.state, "chase")

    def test_day_wolf_attacks_when_hit(self):
        g = Game(seed=5)
        a = setup_wolf(g, night=False)
        a.hunger = 50
        a.sleep = False
        a.hp = 500
        g.animals.hit(a, 1)
        g.animals._ai_predator(a, 0.1)
        self.assertEqual(a.state, "chase")
        self.assertIs(a.spec, E.SPECS["wolf"])

    def test_no_aggro_biomes(self):
        g = Game(seed=5)
        g.time = 0.9
        for b in ("mushroom_forest", "waterfall_valley"):
            w = g.animals._weights(b, False)
            self.assertFalse([k for k, _ in w if E.SPECS[k]["ai"] == "predator"], b)
        self.assertIn("silent_lake", NO_AGGRO)
        w = g.animals._weights("green_forest", False)
        self.assertTrue([k for k, _ in w if E.SPECS[k]["ai"] == "predator"])


if __name__ == "__main__":
    unittest.main()
