"""v1.0.0.3.7 araçlar: Uçan Balon, Buz Kızağı, Kano, Matkaplı Kazıcı, Ağaç Biçer."""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from game.game_state import Game                    # noqa: E402
from game.config import TILE                        # noqa: E402
from game import biomes as B                        # noqa: E402
from game.equipment import RECIPE_BY_ID             # noqa: E402
from game.items import ITEMS                        # noqa: E402
from game.v1037 import vehicles37 as V              # noqa: E402


def clear(g, r=6):
    p = g.player
    tx, ty = int(p.x // TILE), int(p.y // TILE)
    for dx in range(-r, r + 1):
        for dy in range(-r, r + 1):
            o = g.world.obj_at(tx + dx, ty + dy)
            if o:
                g.world.remove_object(o)
            g.world.set_tile(tx + dx, ty + dy, B.GRASS)
    p.x, p.y = (tx + 0.5) * TILE, (ty + 0.5) * TILE
    p.dir, p.facing = "right", (1.0, 0.0)
    g.animals.animals = []
    return tx, ty


def ride(g, kind, fuel=None):
    g.inventory.add(kind, 1)
    g.hotbar_index = next(i for i, s in enumerate(g.inventory.slots) if s and s[0] == kind)
    g.use_selected()
    g.player.action_cd = 0
    g.interact()
    if fuel:
        g.veh["data"]["fuel"][0] = list(fuel)
    return g.veh


class Vehicles(unittest.TestCase):
    def setUp(self):
        self.g = Game(seed=7)
        for _ in range(3):
            self.g.update(0.05)
        self.t = clear(self.g)

    def test_recipes_and_icons(self):
        for k, v in V.VEH.items():
            r = RECIPE_BY_ID["veh_" + k[4:]]
            self.assertEqual(r["station"], "workbench")
            self.assertEqual(r["needs"].get("amethyst"), 2)
            self.assertIn(k, ITEMS)
            root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            self.assertTrue(os.path.exists(os.path.join(root, "assets", "sprites", "icon_%s.png" % k)))
            self.assertTrue(os.path.exists(os.path.join(root, "assets", "sprites", "%s.png" % k)))
        self.assertEqual(RECIPE_BY_ID["veh_balloon"]["needs"],
                         {"cloth": 8, "rope": 4, "wood": 6, "iron_ingot": 2, "amethyst": 2})
        self.assertEqual(V.VEH["veh_balloon"]["store"], 36)
        self.assertEqual(V.VEH["veh_drill"]["store"], 25)
        self.assertEqual(V.VEH["veh_harvester"]["store"], 25)
        self.assertEqual(V.VEH["veh_sled"]["store"], 16)
        self.assertEqual(V.VEH["veh_canoe"]["store"], 9)      # v1.0.0.3.8: 3x3

    def test_fuel_values(self):
        self.assertEqual(V.fuel_value("wood"), 5.0)
        self.assertEqual(V.fuel_value("pine_wood"), 5.0)
        self.assertEqual(V.fuel_value("coal"), 20.0)
        self.assertEqual(V.fuel_value("bucket_energy"), 180.0)
        self.assertEqual(V.fuel_value("stone"), 0.0)

    def test_place_board_leave(self):
        g = self.g
        ride(g, "veh_sled")
        self.assertIsNotNone(g.veh)
        self.assertEqual(g.context_action(), "interact")
        g.player.action_cd = 0
        g.interact()
        self.assertIsNone(g.veh)
        self.assertTrue(any(o["kind"] == "veh_sled" for o in g.world.objects.values()))

    def test_balloon_flies_over_water_and_lands_when_empty(self):
        g = self.g
        tx, ty = self.t
        ride(g, "veh_balloon", ["wood", 1])
        for dx in range(2, 6):
            for dy in (-1, 0, 1):
                g.world.set_tile(tx + dx, ty + dy, B.WATER)
        x0 = g.player.x
        for _ in range(20):
            g.update(0.1, 1.0, 0.0)
        self.assertGreater(g.player.x - x0, 3 * TILE)
        for _ in range(80):
            g.update(0.1, 0.0, 0.0)
        self.assertIsNone(g.veh)
        b = [o for o in g.world.objects.values() if o["kind"] == "veh_balloon"]
        self.assertTrue(b)
        self.assertNotIn(g.world.tile_at(b[0]["tx"], b[0]["ty"]), (B.WATER, B.DEEP, B.LAVA))

    def test_balloon_without_fuel_stays_on_ground(self):
        g = self.g
        ride(g, "veh_balloon")
        x0 = g.player.x
        for _ in range(10):
            g.update(0.1, 1.0, 0.0)
        self.assertEqual(g.player.x, x0)
        self.assertIsNotNone(g.veh)

    def test_drill_collects_only_rock(self):
        g = self.g
        tx, ty = self.t
        ride(g, "veh_drill", ["coal", 3])
        g.world.place("rock", tx + 3, ty)
        g.world.place("tree", tx, ty + 2)
        for _ in range(20):
            g.update(0.05)
        inv = g.veh_inv()
        self.assertEqual(inv.count("stone"), 4)
        self.assertEqual(inv.count("wood"), 0)
        self.assertIsNotNone(g.world.obj_at(tx, ty + 2))          # ağaç kesilmedi

    def test_harvester_collects_only_wood(self):
        g = self.g
        tx, ty = self.t
        ride(g, "veh_harvester", ["coal", 3])
        g.world.place("tree", tx - 2, ty + 1)
        g.world.place("rock", tx, ty - 2)
        for _ in range(20):
            g.update(0.05)
        inv = g.veh_inv()
        self.assertGreaterEqual(inv.count("wood"), 4)
        self.assertEqual(inv.count("leaves"), 0)
        self.assertEqual(g.world.obj_at(tx, ty - 2)["kind"], "rock")

    def test_no_fuel_no_break(self):
        g = self.g
        tx, ty = self.t
        ride(g, "veh_harvester")
        g.world.place("tree", tx + 1, ty + 1)
        for _ in range(20):
            g.update(0.05)
        self.assertEqual(g.veh_inv().count("wood"), 0)

    def test_yellow_bucket_burns_once(self):
        g = self.g
        ride(g, "veh_drill")
        g.inventory.add("bucket_energy", 1)
        i = next(i for i, s in enumerate(g.inventory.slots) if s and s[0] == "bucket_energy")
        self.assertTrue(g.veh_put_fuel(i))
        self.assertAlmostEqual(g.veh_fuel_left(), 180.0)
        g._veh_refuel()
        self.assertEqual(g.veh["data"]["fuel"][0], ["bucket", 1])     # boş kova geri gelir

    def test_sled_and_canoe_speeds(self):
        g = self.g
        ride(g, "veh_sled")
        self.assertGreater(g._veh_speed(B.SNOW), 2 * g._veh_speed(B.GRASS))
        g.player.action_cd = 0
        g.interact()
        clear(g)
        ride(g, "veh_canoe")
        self.assertGreater(g._veh_speed(B.MARSH), 3 * g._veh_speed(B.GRASS))
        self.assertFalse(g._veh_collides(*self._tile_center(g, B.MARSH)))

    @staticmethod
    def _tile_center(g, tile):
        p = g.player
        tx, ty = int(p.x // TILE) + 1, int(p.y // TILE)
        g.world.set_tile(tx, ty, tile)
        return (tx + 0.5) * TILE, (ty + 0.5) * TILE, 6

    def test_storage_kept_and_pick_up(self):
        g = self.g
        ride(g, "veh_canoe")
        inv = g.veh_inv()
        inv.add("stone", 5)
        g.veh_store(inv)
        s = g._to_save()
        g2 = Game.from_save(s)
        self.assertEqual(g2.veh["kind"], "veh_canoe")
        self.assertEqual(g2.veh_inv().count("stone"), 5)
        self.assertTrue(g.pick_up_vehicle())
        self.assertIsNone(g.veh)
        self.assertEqual(g.inventory.count("veh_canoe"), 1)
        self.assertGreaterEqual(g.inventory.count("stone"), 5)


if __name__ == "__main__":
    unittest.main()
