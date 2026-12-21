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


class TestEdgeWalls(unittest.TestCase):
    def setUp(self):
        self.g = Game(seed=7)
        self.tx, self.ty = flat_area(self.g)

    def test_auto_side_on_floor_edge(self):
        g, tx, ty = self.g, self.tx, self.ty
        for x in range(tx, tx + 3):
            for y in range(ty, ty + 3):
                g.world.place("wood_floor", x, y)
        self.assertEqual(g.wall_side_for(tx + 1, ty, 0), "s")          # zeminin güney sınırı
        self.assertEqual(g.wall_side_for(tx, ty + 1, 0), "w")
        self.assertEqual(g.wall_side_for(tx + 1, ty + 3, 0), "s")      # zeminsiz karo, kuzeyinde zemin -> ...
        self.assertEqual(g.wall_side_for(tx + 1, ty + 1, 0), "c")      # her yanı zemin

    def test_edge_wall_collision_thin(self):
        g, tx, ty = self.g, self.tx + 4, self.ty
        o = g.world.place("wood_wall", tx, ty, 0, side="s")
        T = TILE
        self.assertFalse(g.world.collides((tx + 0.5) * T, (ty + 0.6) * T, 8))     # karonun içinde durulur
        self.assertTrue(g.world.collides((tx + 0.5) * T, ty * T, 8))              # kenardan geçilemez
        self.assertEqual(g.world.wall_side(o), "s")

    def test_manual_rotation_sides(self):
        g = self.g
        self.assertEqual([g.wall_side_for(0, 0, r) for r in range(1, 10)],      # v1.0.0: + L köşeler
                         ["s", "w", "n", "e", "sw", "se", "nw", "ne", "c"])

    def test_center_walls_connect(self):
        g, tx, ty = self.g, self.tx, self.ty
        for p in ((tx, ty), (tx + 1, ty), (tx + 1, ty + 1)):
            g.world.place("wood_wall", p[0], p[1], 0, side="c")
        self.assertEqual(g.world.wall_mask(tx + 1, ty), (True, False, False, True))   # L köşe

    def test_build_flow_places_side(self):
        g, tx, ty = self.g, self.tx, self.ty
        g.world.place("wood_floor", tx + 2, ty + 2)
        g.inventory.add("wood_wall", 3)
        g.build_toggle(True)
        g.build_select("wood_wall")
        g.build_set_cursor(tx + 2, ty + 2)
        prev = g.build_preview()
        if prev and prev[3]:
            g.build_confirm()
            o = g.world.obj_at(tx + 2, ty + 2)
            self.assertEqual(o["kind"], "wood_wall")
            sd = g.world.wall_side(o)                      # v1.0.0: tek zemin karosu dört kenarı da kapatır
            self.assertTrue(sd and set(sd) <= set("swne"))


class TestWallCorners(unittest.TestCase):
    """v1.0.0: duvar köşeleri birleşir ve duvar zeminin yönüne göre kenara yaslanır (zemin sonradan döşense bile)."""

    def setUp(self):
        self.g = Game(seed=21, mode="creative")
        p = self.g.player
        self.tx, self.ty = int(p.x // TILE) + 3, int(p.y // TILE) + 3
        w = self.g.world
        for x in range(self.tx - 2, self.tx + 6):
            for y in range(self.ty - 2, self.ty + 6):
                for getter in (w.obj_at, w.floor_at):
                    o = getter(x, y)
                    if o:
                        w.remove_object(o)

    def test_room_corner_is_L(self):
        w, tx, ty = self.g.world, self.tx, self.ty
        for x in range(tx, tx + 3):
            for y in range(ty, ty + 3):
                w.place("wood_floor", x, y)
        o = w.place("wood_wall", tx, ty, 0)
        o["data"]["auto"] = True
        self.assertEqual(w.wall_side(o), "sw")                 # sol alt köşe: iki kenar
        self.assertEqual(len(w.wall_rects(o)), 2)
        e = w.place("wood_wall", tx + 1, ty, 0)
        e["data"]["auto"] = True
        self.assertEqual(w.wall_side(e), "s")

    def test_wall_follows_floor_placed_later(self):
        w, tx, ty = self.g.world, self.tx, self.ty
        o = w.place("wood_wall", tx, ty, 0)
        o["data"]["auto"] = True
        self.assertEqual(w.wall_side(o), "c")
        w.place("wood_floor", tx + 1, ty)                     # zemin sağda: duvar doğu kenarına yaslanır
        self.assertEqual(w.wall_side(o), "e")

    def test_outer_corner_post(self):
        w, tx, ty = self.g.world, self.tx, self.ty
        w.place("wood_floor", tx + 1, ty + 1)
        o = w.place("wood_wall", tx, ty, 0)
        o["data"]["auto"] = True
        self.assertEqual(w.wall_side(o), "xne")
        r = w.wall_rects(o)[0]
        self.assertAlmostEqual(r[0] + r[2] / 2, (tx + 1) * TILE)

    def test_manual_side_kept(self):
        w, tx, ty = self.g.world, self.tx, self.ty
        w.place("wood_floor", tx + 1, ty)
        o = w.place("wood_wall", tx, ty, 0, side="n")
        o["data"]["manual"] = True
        self.assertEqual(w.wall_side(o), "n")


class TestEquipSlot(unittest.TestCase):
    def test_equip_to_spare(self):
        g = Game(seed=3)
        g.inventory.add("leather_belt", 1)
        i = [k for k, s in enumerate(g.inventory.slots) if s and s[0] == "leather_belt"][0]
        g.equip(i, "spare1")                      # v1.0.0.3.4: yalnızca bir yedek yuva kaldı
        self.assertEqual(g.equipment["spare1"][0], "leather_belt")


if __name__ == "__main__":
    unittest.main()


class WeatherFx(unittest.TestCase):
    """Rüzgârlı havada esinti, sisli havada sis efekti oluşur; açık havada oluşmaz (yalnız görsel)."""

    def _game(self):
        from game.game_state import Game
        return Game(seed=4242)

    def test_wind_and_fog(self):
        g = self._game()
        g.fx_anims = []
        g.weather = lambda: {"wind": True}
        g.fog_level = lambda: 0.0
        g._wfx_t = 0
        g._weather_fx(0.1)
        self.assertTrue(any(a[0] == "wind" for a in g.fx_anims))
        g.fx_anims = []
        g.weather = lambda: {"fog": 0.45}
        g.fog_level = lambda: 0.45
        g._wfx_t = 0
        g._weather_fx(0.1)
        self.assertTrue(any(a[0] == "fog" for a in g.fx_anims))
        g.fx_anims = []
        g.weather = lambda: {}
        g.fog_level = lambda: 0.0
        g._wfx_t = 0
        g._weather_fx(0.1)
        self.assertEqual(g.fx_anims, [])
