"""1.0.0.3.9 inşa modunda parmakla 4x4 alan seçerek yerleştirme (game/v1039/build_area.py)."""
import unittest

from game.v1039.build_area import area_rect, area_tiles, area_size, area_preview, area_apply, area_label
from test_v1039_ground import fresh


def build_mode(g, piece="wood_floor", remove=False):
    g.build_toggle(True)
    g.build["piece"] = piece
    g.build["remove"] = remove
    return g.build


def floors(g, tiles):
    return [t for t in tiles if (g.world.floor_at(*t) or {}).get("kind") == "wood_floor"]


class Rect(unittest.TestCase):
    def test_clamped_to_4x4(self):
        self.assertEqual(area_rect((0, 0), (10, 10)), (0, 0, 3, 3))
        self.assertEqual(area_rect((5, 5), (-9, 7)), (2, 5, 5, 7))
        self.assertEqual(area_size((0, 0), (10, -10)), (4, 4))
        self.assertEqual(len(area_tiles((0, 0), (99, 99))), 16)

    def test_single_tile_and_lines(self):
        self.assertEqual(area_tiles((3, 4), (3, 4)), [(3, 4)])
        self.assertEqual(area_size((3, 4), (5, 4)), (3, 1))

    def test_order_starts_at_start_tile(self):
        self.assertEqual(area_tiles((5, 5), (2, 2))[0], (5, 5))
        self.assertEqual(area_tiles((0, 0), (3, 3))[0], (0, 0))


class Apply(unittest.TestCase):
    def area(self, g, tx, ty):
        # oyuncunun sağında, menzil içinde 4x4 (merkezler en çok ~4.3 karo uzakta)
        return (tx + 1, ty - 1), (tx + 4, ty + 2)

    def test_places_16_with_enough_materials(self):
        g, tx, ty = fresh()
        g.inventory.add("wood_floor", 20)
        build_mode(g)
        s, c = self.area(g, tx, ty)
        cells = area_preview(g, s, c)
        self.assertEqual(len(cells), 16)
        self.assertTrue(all(ok for (_x, _y, ok, _r) in cells), cells)
        self.assertEqual(area_label(g, s, c, cells), "4x4 alan (16 karo)")
        res = area_apply(g, s, c)
        self.assertEqual(res["placed"], 16)
        self.assertEqual(len(floors(g, area_tiles(s, c))), 16)
        self.assertEqual(g.inventory.count("wood_floor"), 4)
        self.assertEqual(g.messages[-1][0], "16 parça yerleştirildi.")

    def test_uses_recipe_materials_like_single_tap(self):
        g, tx, ty = fresh()
        g.inventory.add("wood", 16)            # Ahşap Zemin tarifi: 2 odun -> 2 zemin (karo başına 1 odun)
        build_mode(g)
        s, c = self.area(g, tx, ty)
        res = area_apply(g, s, c)
        self.assertEqual(res["placed"], 16)
        self.assertEqual(g.inventory.count("wood"), 0)

    def test_partial_when_materials_run_out(self):
        g, tx, ty = fresh()
        g.inventory.add("wood_floor", 12)
        build_mode(g)
        s, c = self.area(g, tx, ty)
        res = area_apply(g, s, c)
        self.assertEqual(res["placed"], 12)
        self.assertTrue(res["short"])
        self.assertEqual(len(floors(g, area_tiles(s, c))), 12)
        self.assertIn(s, floors(g, area_tiles(s, c)))        # başlangıç tarafı önce dolar
        self.assertEqual(g.messages[-1][0], "Malzeme yetmedi: 12/16")

    def test_out_of_range_tiles_skipped(self):
        g, tx, ty = fresh()
        g.inventory.add("wood_floor", 20)
        build_mode(g)
        s, c = (tx + 2, ty), (tx + 5, ty)       # tx+5 merkezi 5.0 karo: menzil (4.5) dışında
        cells = {(x, y): (ok, r) for (x, y, ok, r) in area_preview(g, s, c)}
        self.assertEqual(cells[(tx + 5, ty)], (False, "far"))
        res = area_apply(g, s, c)
        self.assertEqual(res["placed"], 3)
        self.assertIsNone(g.world.floor_at(tx + 5, ty))

    def test_occupied_tile_red_and_skipped(self):
        g, tx, ty = fresh()
        g.inventory.add("wood_floor", 20)
        build_mode(g)
        g.world.place("wood_floor", tx + 2, ty)
        s, c = (tx + 1, ty), (tx + 3, ty)
        cells = {(x, y): ok for (x, y, ok, _r) in area_preview(g, s, c)}
        self.assertFalse(cells[(tx + 2, ty)])
        res = area_apply(g, s, c)
        self.assertEqual(res["placed"], 2)

    def test_remove_mode_removes_area(self):
        g, tx, ty = fresh()
        g.inventory.add("wood_floor", 20)
        build_mode(g)
        s, c = self.area(g, tx, ty)
        area_apply(g, s, c)
        n0 = g.inventory.count("wood_floor")
        g.build_set_remove(True)
        res = area_apply(g, s, c)
        self.assertTrue(res["remove"])
        self.assertEqual(res["placed"], 16)
        self.assertEqual(floors(g, area_tiles(s, c)), [])
        self.assertEqual(g.inventory.count("wood_floor"), n0 + 16)      # parçalar iade
        self.assertEqual(g.messages[-1][0], "16 parça kaldırıldı.")

    def test_single_tile_unchanged(self):
        g, tx, ty = fresh()
        g.inventory.add("wood_floor", 5)
        build_mode(g)
        self.assertTrue(g.build_set_cursor(tx + 2, ty))
        self.assertTrue(g.build_confirm())
        self.assertEqual(g.world.floor_at(tx + 2, ty)["kind"], "wood_floor")
        self.assertEqual(g.inventory.count("wood_floor"), 4)
        # 1x1 alan da aynı yolu kullanır: tek parça
        res = area_apply(g, (tx + 3, ty), (tx + 3, ty))
        self.assertEqual(res["placed"], 1)
        self.assertEqual(g.inventory.count("wood_floor"), 3)

    def test_walls_follow_same_rules(self):
        g, tx, ty = fresh()
        g.inventory.add("wood_wall", 10)
        build_mode(g, "wood_wall")
        s, c = (tx + 1, ty + 2), (tx + 4, ty + 2)
        res = area_apply(g, s, c)
        self.assertEqual(res["placed"], 4)
        for x in range(tx + 1, tx + 5):
            o = g.world.obj_at(x, ty + 2)
            self.assertTrue(o is not None and o["kind"] == "wood_wall" and o["data"].get("manual"))


if __name__ == "__main__":
    unittest.main()
