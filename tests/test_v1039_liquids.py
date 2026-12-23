"""1.0.0.3.9 sıvıların yüksekten aşağı akması (kullanıcı 2026-12-23 19:15 "Böyle olsun")."""
import unittest

from game.biomes import WATER, LAVA, POISON, BASALT
from test_v1039_ground import fresh


def run(g, n):
    for _ in range(n):
        g.terrain_second()


class Flow(unittest.TestCase):
    def test_lava_flows_into_pit_slower_than_water(self):
        g, tx, ty = fresh()
        t = g.terrain()
        w = g.world
        w.set_tile(tx + 2, ty + 2, LAVA)
        t.set_h(tx + 3, ty + 2, -2)
        w.set_tile(tx + 2, ty - 2, WATER)
        t.set_h(tx + 3, ty - 2, -2)
        run(g, 3)
        ex = g._g39()
        lava = ex["water"].get("%d,%d" % (tx + 3, ty + 2), 0)
        water = ex["water"].get("%d,%d" % (tx + 3, ty - 2), 0)
        self.assertGreater(lava, 0)
        self.assertGreater(water, lava)
        run(g, 30)
        self.assertEqual(w.tile_at(tx + 3, ty + 2), LAVA)
        self.assertEqual(ex["lq"]["%d,%d" % (tx + 3, ty + 2)], "lava")

    def test_poison_flows_down_steps(self):
        g, tx, ty = fresh()
        t = g.terrain()
        w = g.world
        w.set_tile(tx + 2, ty, POISON)
        t.set_h(tx + 3, ty, -1)
        t.set_h(tx + 4, ty, -2)
        run(g, 60)
        self.assertEqual(w.tile_at(tx + 4, ty), POISON)
        self.assertEqual(g._g39()["lq"].get("%d,%d" % (tx + 4, ty)), "poison")

    def test_lava_meets_water_turns_to_stone(self):
        g, tx, ty = fresh()
        t = g.terrain()
        w = g.world
        t.set_h(tx + 3, ty, -2)
        g._water_set(tx + 3, ty, 1.0, "water")
        w.set_tile(tx + 2, ty, LAVA)
        run(g, 3)
        self.assertEqual(w.tile_at(tx + 3, ty), BASALT)
        self.assertNotIn("%d,%d" % (tx + 3, ty), g._g39()["water"])

    def test_small_lava_pond_drains_to_basalt(self):
        g, tx, ty = fresh()
        t = g.terrain()
        w = g.world
        w.set_tile(tx + 2, ty, LAVA)                     # tek karoluk lav göleti
        for dx in range(3, 6):
            t.set_h(tx + dx, ty, -2)
        run(g, 400)
        self.assertEqual(w.tile_at(tx + 2, ty), BASALT)

    def test_poured_water_runs_down_from_raised_ground(self):
        g, tx, ty = fresh()
        t = g.terrain()
        w = g.world
        for dx in range(1, 3):
            for dy in range(-1, 2):
                t.set_h(tx + dx, ty + dy, 1)
        g.inventory.add("bucket_water", 1)
        g.hotbar_index = next(i for i, s in enumerate(g.inventory.slots) if s and s[0] == "bucket_water")
        p = g.player
        p.dir, p.facing = "right", (1.0, 0.0)
        fx, fy = g._lq_front()
        self.assertTrue(g.bucket_pour(g.hotbar_index))
        self.assertEqual(w.tile_at(fx, fy), WATER)
        t.set_h(fx, fy - 1, 0)                          # yanındaki zemin bir seviye aşağıda
        run(g, 40)
        self.assertGreater(g._g39()["water"].get("%d,%d" % (fx, fy - 1), 0), 0)

    def test_big_lake_does_not_flood_flat_land(self):
        g, tx, ty = fresh()
        w = g.world
        for dx in range(2, 5):
            for dy in range(-1, 2):
                w.set_tile(tx + dx, ty + dy, WATER)
        run(g, 30)
        self.assertNotIn("%d,%d" % (tx + 5, ty), g._g39()["water"])


if __name__ == "__main__":
    unittest.main()
