"""v1.0.0.3.8 Hileler: "Hileler aktif" ayarı, ölüm sebepleri ve durumlar için 5 kademe, Gerçeklik yalnız hileli dünyada."""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from game.game_state import Game              # noqa: E402
from game import v1038_causes as CL           # noqa: E402
from game import modes as M                   # noqa: E402


def mk(opts=None, mode=None):
    g = Game(seed=3, options=opts or {}, mode=mode) if mode else Game(seed=3, options=opts or {})
    for _ in range(2):
        g.update(0.05)
    return g


class Causes38(unittest.TestCase):
    def test_options_registered(self):
        keys = M.options_for_mode("infinite", "cheats")
        self.assertEqual(keys[0], "cheats_on")
        self.assertIn("cause_hunger", keys)
        self.assertIn("cause_malnutrition", keys)
        self.assertEqual(len([k for k in keys if k.startswith("cause_")]), len(CL.ROWS))
        self.assertNotIn("cause_hunger", M.options_for_mode("creative", "cheats"))
        self.assertEqual(M.options_for_mode("brutal", "cheats"), [])

    def test_reality_needs_cheats_on(self):
        self.assertFalse(mk({"cheats_on": "off", "keep_inventory": "off"}).reality_allowed())
        self.assertTrue(mk({"cheats_on": "on"}).reality_allowed())
        self.assertFalse(mk({"cheats_on": "off"}, mode="creative").reality_allowed())
        self.assertFalse(mk({"keep_inventory": "off", "corpse_recover": "off"}).reality_allowed())  # eski hata

    def test_cheats_off_ignores_levels_and_keep_inventory(self):
        g = mk({"cheats_on": "off", "cause_attack": "off", "keep_inventory": "on"})
        self.assertEqual(CL.factor(g, "attack"), 1.0)
        self.assertFalse(g.rules.get("keep_inventory"))

    def test_levels_scale_damage(self):
        g = mk({"cheats_on": "on", "cause_attack": "off", "cause_lava": "deadly"})
        h0 = g.player.health
        g.player.damage(10, "Kurt saldırısı")
        self.assertEqual(g.player.health, h0)
        g.player.invuln = 0
        g.player.damage(5, "Lav yanığı")
        self.assertLess(g.player.health, h0 - 5)

    def test_condition_off_and_set_level(self):
        g = mk({"cheats_on": "on"})
        CL.set_level(g, "poison", "off")
        g.health.add("poison")
        self.assertNotIn("poison", g.health.conditions)
        CL.set_level(g, "poison", "normal")
        g.health.add("poison")
        self.assertIn("poison", g.health.conditions)

    def test_hunger_level(self):
        g = mk({"cheats_on": "on", "cause_hunger": "off"})
        g.player.hunger = 0
        h0 = g.player.health
        for _ in range(20):
            g.update(0.1)
        self.assertGreaterEqual(g.player.health, h0 - 0.01)


if __name__ == "__main__":
    unittest.main()
