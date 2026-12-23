"""1.0.0.3.9 yapı bloğu çeşitleri (kullanıcı kararları 2026-12-23 16:40-16:56)."""
import unittest

from game.config import TILE
from game.biomes import WATER
from game.items import ITEMS
from game.recipes import RECIPE_BY_ID
from game.v1039.blocks import WOOD_PAL, STONE_PAL, BLOCK, variant_id
from test_v1039_ground import fresh


def build(g, piece, mat, tx, ty):
    g.build_toggle(True)
    g.build["piece"] = piece
    g.build["wood"] = mat
    g.build["cursor"] = (tx, ty)
    return g.build_confirm()


class Materials(unittest.TestCase):
    def test_all_11_woods_and_7_stones_in_build_cycle(self):
        g, tx, ty = fresh()
        g.build_toggle(True)
        g.build["piece"] = BLOCK
        seen = set()
        for _ in range(40):
            seen.add(g.build_cycle_wood())
        for w in WOOD_PAL:
            self.assertIn(w, seen, w)
        for m in STONE_PAL:
            self.assertIn(m, seen, m)

    def test_stone_not_offered_for_door_and_chest(self):
        g, tx, ty = fresh()
        g.build_toggle(True)
        for piece in ("wood_door", "chest"):
            g.build["piece"] = piece
            seen = {g.build_cycle_wood() for _ in range(40)}
            self.assertFalse(seen & set(STONE_PAL), piece)

    def test_new_stone_items_cut_at_stonecutter(self):
        self.assertEqual(RECIPE_BY_ID["cut_paving"]["needs"], {"stone": 2})
        self.assertEqual(RECIPE_BY_ID["cut_paving"]["station"], "stonecutter")
        self.assertEqual(RECIPE_BY_ID["cut_sandstone"]["needs"], {"sand": 2})
        self.assertEqual(ITEMS["paving_stone"]["name"], "Döşeme Taşı")
        self.assertEqual(ITEMS["sandstone"]["name"], "Kumtaşı")


class BlockWall(unittest.TestCase):
    def test_block_wall_from_pine_uses_5_pine_and_blocks(self):
        g, tx, ty = fresh()
        g.inventory.add("pine_wood", 5)
        self.assertTrue(build(g, BLOCK, "pine_wood", tx + 2, ty))
        o = g.world.obj_at(tx + 2, ty)
        self.assertEqual(o["kind"], BLOCK)
        self.assertEqual(o["data"]["wood"], "pine_wood")
        self.assertEqual(g.inventory.count("pine_wood"), 0)
        self.assertTrue(g.world.obj_blocks(o))
        self.assertTrue(g.world.collides((tx + 2.5) * TILE, (ty + 0.5) * TILE, 4))

    def test_block_wall_from_each_stone(self):
        g, tx, ty = fresh()
        for i, m in enumerate(STONE_PAL):
            g.inventory.add(m, 5)
            self.assertTrue(build(g, BLOCK, m, tx + 2, ty - 3 + i), m)
            o = g.world.obj_at(tx + 2, ty - 3 + i)
            self.assertEqual(o["data"]["wood"], m)
            self.assertEqual(g.inventory.count(m), 0, m)

    def test_extra_wood_builds_floor_and_thin_wall(self):
        g, tx, ty = fresh()
        g.inventory.add("acacia_wood", 7)
        need = g.build_full_cost("wood_floor")["wood"] + g.build_full_cost("wood_wall")["wood"]
        self.assertTrue(build(g, "wood_floor", "acacia_wood", tx + 2, ty))
        self.assertTrue(build(g, "wood_wall", "acacia_wood", tx + 3, ty))
        self.assertEqual(g.world.floor_at(tx + 2, ty)["data"]["wood"], "acacia_wood")
        self.assertEqual(g.inventory.count("acacia_wood"), 7 - need)

    def test_door_joins_block_walls(self):
        g, tx, ty = fresh()
        g.inventory.add("wood", 30)
        g.inventory.add("rope", 2)
        build(g, BLOCK, None, tx + 2, ty + 1)
        build(g, BLOCK, None, tx + 2, ty - 1)
        l, r, d, u = g.world.wall_mask(tx + 2, ty)
        self.assertTrue(d and u)

    def test_extra_woods_count_as_wood_in_recipes(self):
        g, tx, ty = fresh()
        g.inventory.add("baobab_wood", 3)
        self.assertEqual(g.inventory.count("wood"), 3)


class Boats(unittest.TestCase):
    def test_raft_and_boat_for_every_wood(self):
        for base, n in (("raft", 9), ("boat", 18)):
            for w in WOOD_PAL:
                iid = variant_id(base, w)
                self.assertIn(iid, ITEMS)
                r = RECIPE_BY_ID["v39_%s_%s" % (base, w)]
                self.assertEqual(r["out"], iid)
                self.assertEqual(r["needs"][w], n)
                self.assertEqual(r["station"], "workbench")
        self.assertEqual(ITEMS["raft__pine_wood"]["name"], "Çam Salı")
        self.assertEqual(ITEMS["boat__jungle_wood"]["name"], "Tropik Teknesi")
        self.assertEqual(RECIPE_BY_ID["palm_raft"]["out"], "raft__palm_wood")

    def test_pine_raft_launch_and_pick_up_returns_pine_raft(self):
        g, tx, ty = fresh()
        g.world.set_tile(tx + 1, ty, WATER)
        g.inventory.add("raft__pine_wood", 1)
        g.hotbar_index = next(i for i, s in enumerate(g.inventory.slots) if s and s[0] == "raft__pine_wood")
        self.assertTrue(g.place_boat(g.hotbar_index))
        o = g.world.obj_at(tx + 1, ty)
        self.assertEqual(o["kind"], "raft")
        self.assertEqual(o["data"]["wood"], "pine_wood")
        self.assertEqual(g.inventory.count("raft__pine_wood"), 0)
        g.inventory.add("axe", 1)
        g.hotbar_index = next(i for i, s in enumerate(g.inventory.slots) if s and s[0] == "axe")
        self.assertTrue(g._interact_v050(o))
        self.assertEqual(g.inventory.count("raft__pine_wood"), 1)
        self.assertEqual(g.inventory.count("raft"), 0)

    def test_variant_boat_same_speed_and_storage(self):
        from game.transport import BOATS, BOAT_STORE
        self.assertEqual(ITEMS["boat__birch_wood"]["place"], "boat")
        self.assertTrue(ITEMS["boat__birch_wood"]["boat"])
        self.assertIn("boat", BOATS)
        self.assertEqual(BOAT_STORE["boat"], 9)


if __name__ == "__main__":
    unittest.main()
