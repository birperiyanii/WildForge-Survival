"""1.0.0.4: Kırmızı Sıvı (can yeniler), kovası, iksiri, boyası, Yakut Çanı ve kırmızılı 4 karışım."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from game import biomes as B, liquids as L, v1036_fluids as F  # noqa: E402
from game.items import ITEMS  # noqa: E402
from game.v1037 import liquids37 as Q  # noqa: E402
from test_v1040_temper import world  # noqa: E402

RED = ("vital", "mix_mr", "mix_er", "mix_sr", "mix_hr")


class Red(unittest.TestCase):
    def pool(self, g, t):
        tx, ty = int(g.player.x // 32), int(g.player.y // 32)
        for i in range(-2, 3):
            for j in range(-2, 3):
                g.world.set_tile(tx + i, ty + j, t)

    def test_heals_and_stops_bleeding(self):
        for grp in RED:
            g = world()
            self.pool(g, Q.tile_of(grp))
            g.player.health = 50.0
            g.st110.apply("bleed", 2.0, 20.0)
            g.health.conditions["cut"] = {"t": 100.0, "age": 0.0, "treated": False}
            g.rules["hostile"] = False
            for _ in range(60):
                g.update(0.05)
            self.assertGreater(g.player.health, 52.0, grp)
            self.assertFalse(g.st110.has("bleed"), grp)
            self.assertNotIn("cut", g.health.conditions)

    def test_items_mixes_and_tiles(self):
        ts = [Q.tile_of(k) for k in Q.GROUPS]
        self.assertEqual(len(set(ts)), 15)
        for other, mix in (("mana", "mix_mr"), ("energy", "mix_er"), ("satiety", "mix_sr"), ("shadow", "mix_hr")):
            self.assertEqual(Q.mix_of("vital", other), mix)
            self.assertIn("potion_" + mix, ITEMS)
        for k in RED:
            for pre in ("bucket_", "potion_", "dye_"):
                self.assertTrue(os.path.exists(os.path.join(os.path.dirname(__file__), "..", "assets", "sprites",
                                                            "icon_%s%s.png" % (pre, k))))
            self.assertIn(Q.tile_of(k), L.LIQUID_TILES)
        self.assertIn("ruby_bell", ITEMS)

    def test_bucket_and_pour_and_mix(self):
        g = world()
        g.player.facing = (1.0, 0.0)
        tx, ty = g._lq_front()
        g.world.set_tile(tx, ty, B.VITAL_POOL)
        g.inventory.slots[0] = ["bucket", 1]
        g.hotbar_index = 0
        self.assertTrue(g.use_selected())
        self.assertEqual(g.inventory.slots[0][0], "bucket_vital")
        g.world.set_tile(tx, ty, 3)
        g.world.set_tile(tx + 1, ty, B.SHADOW_POOL)
        self.assertTrue(g.use_selected())
        self.assertEqual(L.GROUP[g.world.tile_at(tx, ty)], "mix_hr")

    def test_potion(self):
        g = world()
        g.player.health = 40.0
        g.inventory.slots[1] = ["potion_vital", 1]
        g.drink_potion(1) if hasattr(g, "drink_potion") else g.use_slot(1)
        self.assertIn("lq_vital", g.buffs)
        for _ in range(100):
            g.update(0.05)
        self.assertGreater(g.player.health, 43.0)

    def test_ponds_only_in_the_two_biomes(self):
        self.assertEqual({b for b, t in F.SURFACE_POOLS.items() if B.VITAL_POOL in t}, {"ancient_forest", "waterfall_valley"})

        class W:
            seed = 7
        n = sum(F.pool_tile(W, x, y, "ancient_forest", 0) == B.VITAL_POOL for x in range(0, 280) for y in range(0, 280))
        self.assertGreater(n, 40)


if __name__ == "__main__":
    unittest.main()
