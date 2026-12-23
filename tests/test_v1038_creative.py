"""v1.0.0.3.8 Yaratıcı mod (kullanıcı): ölümsüz, ihtiyaç yok, durum yok, 2 vuruşta kırma, gece ışığı, canlılar kaçmaz,
hızlı uçuş, Hepsini Sil. Hayatta kalma modunda hiçbiri geçerli değil."""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from game.game_state import Game             # noqa: E402
from game.config import TILE, PLAYER_SPEED   # noqa: E402


def mk(mode=None):
    g = Game(seed=11, mode=mode) if mode else Game(seed=11)
    for _ in range(3):
        g.update(0.05)
    return g


class Creative38(unittest.TestCase):
    def test_immortal_and_full(self):
        g = mk("creative")
        g.player.damage(500, "Kurt saldırısı")
        g.player.hunger = 0
        g.player.thirst = 0
        g.health.stamina = 0
        g.health.add("poison")
        g.update(0.05)
        self.assertFalse(g.dead)
        self.assertGreaterEqual(g.player.health, 99)
        self.assertEqual(g.player.hunger, 100)
        self.assertEqual(g.player.thirst, 100)
        self.assertEqual(g.health.stamina, 100)
        self.assertFalse(g.health.conditions)

    def test_survival_unchanged(self):
        g = mk()
        g.player.damage(20, "Kurt saldırısı")
        self.assertLess(g.player.health, 100)
        g.health.add("poison")
        self.assertIn("poison", g.health.conditions)

    def test_two_hits(self):
        g = mk("creative")
        p = g.player
        tx, ty = int(p.x // TILE), int(p.y // TILE)
        o = g.world.obj_at(tx + 1, ty)
        if o:
            g.world.remove_object(o)
        o = g.world.place("boulder", tx + 1, ty)
        o["hp"] = 16
        g._hit_resource(o, "pickaxe", False, "x")
        self.assertGreater(o["hp"], 0)
        g._hit_resource(o, "pickaxe", False, "x")
        self.assertLessEqual(o["hp"], 0)

    def test_light_and_fly(self):
        g = mk("creative")
        self.assertGreaterEqual(g.player_light(), 150)
        s = mk()
        self.assertLess(s.player_light(), 150)
        g.fly = True
        x0 = g.player.x
        for _ in range(10):
            g.update(0.05, 1.0, 0.0)
        self.assertGreater(g.player.x - x0, PLAYER_SPEED * 0.5 * 2.0)

    def test_animals_dont_flee(self):
        g = mk("creative")
        am = g.animals
        if not am.animals:
            self.skipTest("canlı yok")
        a = am.animals[0]
        self.assertFalse(am._player_threat(a, 999))

    def test_clear_all(self):
        g = mk("creative")
        g.inventory.add("stone", 5)
        n = g.creative_clear_inventory()
        self.assertGreater(n, 0)
        self.assertFalse(any(g.inventory.slots))


if __name__ == "__main__":
    unittest.main()
