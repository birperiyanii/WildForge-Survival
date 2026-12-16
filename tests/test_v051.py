"""v0.5.1 testleri: yol bulma, yeni biyomlar (rev 9), ekipman yuvasına takma."""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from game.biomes import BIOMES, GRASS, MOUNTAIN, available, realized
from game.config import TILE
from game.game_state import Game
from game.pathfind import find_path, line_clear, waypoint


def flat_area(g, r=9):
    w = g.world
    p = g.player
    tx, ty = int(p.x // TILE), int(p.y // TILE)
    for y in range(ty - r, ty + r + 1):
        for x in range(tx - r, tx + r + 1):
            for lay in (w.tile_obj, w.floors):
                oid = lay.get((x, y))
                if oid and oid in w.objects:
                    w.remove_object(w.objects[oid])
            w.set_tile(x, y, GRASS)
    return tx, ty


class TestPathfinding(unittest.TestCase):
    def setUp(self):
        self.g = Game(seed=7)
        self.tx, self.ty = flat_area(self.g)
        for y in range(self.ty - 5, self.ty + 6):
            self.g.world.set_tile(self.tx + 3, y, MOUNTAIN)

    def test_path_around_wall(self):
        g, tx, ty = self.g, self.tx, self.ty
        goal = ((tx + 6.5) * TILE, (ty + 0.5) * TILE)
        path = find_path(g.world, g.player.x, g.player.y, *goal)
        self.assertTrue(path)
        pts = [(g.player.x, g.player.y)] + path
        for a, b in zip(pts, pts[1:]):
            self.assertTrue(line_clear(g.world, a, b))
        self.assertEqual((int(path[-1][0] // TILE), int(path[-1][1] // TILE)), (tx + 6, ty))

    def test_no_path_when_enclosed(self):
        g, tx, ty = self.g, self.tx, self.ty
        for x in range(tx + 5, tx + 9):
            for y in (ty - 2, ty + 2):
                g.world.set_tile(x, y, MOUNTAIN)
        for y in range(ty - 2, ty + 3):
            g.world.set_tile(tx + 5, y, MOUNTAIN)
            g.world.set_tile(tx + 8, y, MOUNTAIN)
        self.assertIsNone(find_path(g.world, g.player.x, g.player.y, (tx + 6.5) * TILE, (ty + 0.5) * TILE))

    def test_entity_walks_around_wall(self):
        g, tx, ty = self.g, self.tx, self.ty

        class E:
            pass
        e = E()
        e.x, e.y = g.player.x, g.player.y
        goal = ((tx + 6.5) * TILE, (ty + 0.5) * TILE)
        for i in range(600):
            wx, wy = waypoint(g.world, e, goal[0], goal[1], i * 0.05)
            dx, dy = wx - e.x, wy - e.y
            d = (dx * dx + dy * dy) ** 0.5
            if d < 2:
                break
            st = min(d, 6.0)
            nx, ny = e.x + dx / d * st, e.y + dy / d * st
            self.assertFalse(g.world.tile_blocked(int(nx // TILE), int(ny // TILE)))
            e.x, e.y = nx, ny
        self.assertLess(abs(e.x - goal[0]) + abs(e.y - goal[1]), 12)


class TestNewBiomes(unittest.TestCase):
    NEW = ["savanna", "tundra", "ancient_forest", "luminous_forest", "ashlands", "blossom_valley", "red_canyon",
           "coral_shores", "deep_mire", "forgotten_ruins", "waterfall_valley", "starfall_fields"]

    def test_registered_and_open(self):
        for b in self.NEW:
            self.assertIn(b, available())
            self.assertNotIn(b, available(8))          # eski bölgeler (rev ≤ 8) değişmez
            self.assertTrue(BIOMES[b]["flora"])
            self.assertTrue(BIOMES[b]["fauna"])

    def test_old_worlds_unchanged(self):
        for b in self.NEW:
            self.assertIn(realized(b, 8), available(8))

    def test_new_biomes_generate(self):
        g = Game(seed=31337)
        w = g.world
        seen = {w.planned_biome_at(x, y) for x in range(-20000, 20000, 400) for y in range(-20000, 20000, 400)}
        self.assertTrue({"savanna", "tundra"} <= seen)
        self.assertGreaterEqual(len(seen & set(self.NEW)), 6)


class TestElevator(unittest.TestCase):
    def test_elevator_between_layers(self):
        g = Game(seed=11)
        p = g.player
        tx, ty = int(p.x // TILE) + 2, int(p.y // TILE)
        o = g.world.place("elevator", tx, ty)
        self.assertEqual(g.elevator_floors(), [0])
        self.assertFalse(g.use_elevator(o, 1))           # keşfedilmemiş katmana gitmez
        g.unlocked.add(1)
        self.assertTrue(g.use_elevator(o, 1))
        self.assertEqual(g.depth, 1)
        o2 = g.world.obj_at(tx, ty)
        self.assertEqual(o2["kind"], "elevator")          # varışta da asansör var
        self.assertTrue(g.use_elevator(o2, 0))
        self.assertEqual(g.depth, 0)

    def test_recipe_and_item(self):
        from game.items import ITEMS
        from game.recipes import RECIPE_BY_ID
        self.assertEqual(ITEMS["elevator"]["place"], "elevator")
        self.assertIn("elevator", RECIPE_BY_ID)


class TestCustomWorld(unittest.TestCase):
    def test_only_biome(self):
        g = Game(seed=5, mode="custom", options={"only_biome": "tundra"})
        w = g.world
        self.assertEqual({w.planned_biome_at(x, y) for x in range(-300, 300, 37) for y in range(-300, 300, 41)},
                         {"tundra"})
        from game.game_state import Game as G2
        g2 = G2.from_save(g.to_save())
        self.assertEqual(g2.world.planned_biome_at(999, -999), "tundra")      # kayıttan da aynı

    def test_start_biome(self):
        g = Game(seed=8, mode="custom", options={"start_biome": "desert"})
        tx, ty = g.world.spawn_tile
        self.assertEqual(g.world.planned_biome_at(tx, ty), "desert")

    def test_rules_and_villages(self):
        g = Game(seed=9, mode="custom", options={"hostile_opt": "off", "needs_opt": "off", "villages": "off",
                                                  "start_time": "evening"})
        self.assertFalse(g.rules["hostile"])
        self.assertFalse(g.rules["needs"])
        self.assertTrue(g.world.no_villages)
        self.assertAlmostEqual(g.time, 0.70, places=2)
        from game.villages import village_at
        self.assertIsNone(village_at(g.world, 0, 0))

    def test_edit_mode_and_name(self):
        import tempfile
        from game.worlds import WorldStore
        st = WorldStore(tempfile.mkdtemp())
        g = Game(seed=4)
        wid = st.new_id(g.world_name)
        st.save(wid, g.to_save())
        st.update(wid, name="Yeni Ad", mode="peaceful", options={"difficulty": "hard"})
        d = st.load(wid)
        self.assertEqual((d["world_name"], d["mode"]), ("Yeni Ad", "peaceful"))
        self.assertEqual(d["options"]["difficulty"], "hard")


class TestEquipSlot(unittest.TestCase):
    def test_equip_to_spare(self):
        g = Game(seed=3)
        g.inventory.add("leather_belt", 1)
        i = [k for k, s in enumerate(g.inventory.slots) if s and s[0] == "leather_belt"][0]
        g.equip(i, "spare2")
        self.assertEqual(g.equipment["spare2"][0], "leather_belt")


if __name__ == "__main__":
    unittest.main()
