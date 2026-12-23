"""v1.0.0.3.8 araç düzeltmeleri (kullanıcı cihaz notları): balon su üstünde kalmaz, kızak karda hızlı, Kazıcı
uçurum/kaya duvarı deler, Kano ile Sal farkı, Kano adı, Kano ve Tekne 3x3 depo."""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from test_v1037_vehicles import clear, ride            # noqa: E402
from game.game_state import Game                        # noqa: E402
from game.config import TILE                            # noqa: E402
from game import biomes as B                            # noqa: E402
from game.items import ITEMS                            # noqa: E402
from game.v1037 import vehicles37 as V                  # noqa: E402


class V38(unittest.TestCase):
    def setUp(self):
        self.g = Game(seed=7)
        for _ in range(3):
            self.g.update(0.05)
        self.t = clear(self.g, 8)

    def test_canoe_name_and_store(self):
        self.assertEqual(ITEMS["veh_canoe"]["name"], "Kano")
        self.assertEqual(V.VEH["veh_canoe"]["store"], 9)
        o = V.VehicleMixin._veh_fix({"kind": "veh_canoe", "data": {"items": [["stone", 1]] * 12}})
        self.assertEqual(len(o["data"]["items"]), 9)
        self.assertEqual(len(o["data"]["over"]), 3)          # taşan eşyalar kaybolmaz

    def test_sled_faster_than_walking_on_snow(self):
        g = self.g
        tx, ty = self.t
        for dx in range(-8, 9):
            for dy in range(-8, 9):
                g.world.set_tile(tx + dx, ty + dy, B.SNOW)
        ride(g, "veh_sled")
        self.assertGreater(g._veh_speed(B.SNOW), 2.0)
        x0 = g.player.x
        for _ in range(10):
            g.update(0.05, 1.0, 0.0)
        sled = g.player.x - x0
        g.leave_vehicle()
        g.pick_up_vehicle() if g.veh else None
        g.player.x, g.player.y = (tx - 6 + 0.5) * TILE, (ty + 0.5) * TILE
        x0 = g.player.x
        for _ in range(10):
            g.update(0.05, 1.0, 0.0)
        walk = g.player.x - x0
        self.assertGreater(sled, walk * 1.8)

    def test_canoe_vs_raft(self):
        g = self.g
        ride(g, "veh_canoe")
        self.assertGreater(g._veh_speed(B.MARSH), 1.5)
        self.assertLess(g._veh_speed(B.WATER), 0.8)
        g.leave_vehicle()
        tx, ty = self.t
        g.world.set_tile(tx + 1, ty, B.WATER)
        raft = g.world.place("raft", tx + 1, ty)
        raft["hp"] = 100
        g.board(raft)
        self.assertGreater(g.boat_speed(), 1.2)
        g.world.set_tile(tx + 1, ty, B.MARSH)
        self.assertLess(g.boat_speed(), 0.6)

    def test_drill_breaks_cliff(self):
        g = self.g
        tx, ty = self.t
        g.world.set_tile(tx + 2, ty, B.CLIFF)
        g.world.set_tile(tx - 2, ty, B.MOUNTAIN)
        ride(g, "veh_drill", ["coal", 5])
        for _ in range(40):
            g.update(0.05)
        self.assertNotIn(g.world.tile_at(tx + 2, ty), V.ROCK_TILES)
        self.assertNotIn(g.world.tile_at(tx - 2, ty), V.ROCK_TILES)
        inv = g.veh_inv()
        self.assertGreaterEqual(inv.count("stone"), 6)

    def test_balloon_drifts_to_land_over_deep_water(self):
        g = self.g
        tx, ty = self.t
        for x in range(tx - 8, tx + 9):
            for y in range(ty - 8, ty + 9):
                g.world.set_tile(x, y, B.DEEP)
        for x in range(tx + 9, tx + 14):
            for y in range(ty - 2, ty + 3):
                g.world.set_tile(x, y, B.GRASS)
        g.world.set_tile(tx + 1, ty, B.GRASS)
        g.player.dir, g.player.facing = "right", (1.0, 0.0)
        ride(g, "veh_balloon", ["wood", 1])
        for _ in range(20):
            g.update(0.05)
        self.assertTrue(g._veh_air)
        g.player.x = (tx - 2 + 0.5) * TILE                 # suyun ortasında yakıt biter
        for _ in range(400):
            g.update(0.05)
            if g.veh is None:
                break
        self.assertIsNone(g.veh)                           # balon karaya süzülüp indi
        self.assertNotIn(g.world.tile_at(int(g.player.x // TILE), int(g.player.y // TILE)), (B.DEEP, B.WATER))

    def test_boat_store_3x3(self):
        g = self.g
        tx, ty = self.t
        g.world.set_tile(tx + 1, ty, B.DEEP)
        boat = g.world.place("boat", tx + 1, ty)
        boat["hp"] = 200
        g.board(boat)
        o = g.boat_store_obj()
        self.assertEqual(len(o["data"]["items"]), 9)
        o["data"]["items"][0] = ["stone", 4]
        g.boat_items_drop(o)
        self.assertGreaterEqual(g.inventory.count("stone"), 4)


if __name__ == "__main__":
    unittest.main()
