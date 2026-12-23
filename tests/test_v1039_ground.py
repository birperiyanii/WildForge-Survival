"""1.0.0.3.9 karo yükseklik ve arazi hafızası (PLAN.md bölüm A, onay 2026-12-23 13:21)."""
import json
import unittest

from game.game_state import Game
from game import config as C
from game.config import TILE
from game.biomes import GRASS, DIRT_FLOOR, CAVE_FLOOR, WATER
from game.v1039.terrain import Terrain, HMIN, HMAX


def fresh(seed=7):
    g = Game(seed=seed)
    g.rules["creative"] = False
    g.rules["needs"] = True
    for i in range(len(g.inventory.slots)):
        g.inventory.slots[i] = None
    g.animals.animals = []
    p = g.player
    tx, ty = int(p.x // TILE), int(p.y // TILE)
    t = g.terrain()
    t.flat |= {((tx >> 4) + i, (ty >> 4) + j) for i in (-1, 0, 1) for j in (-1, 0, 1)}
    t.invalidate()
    for dx in range(-4, 6):
        for dy in range(-4, 5):
            o = g.world.obj_at(tx + dx, ty + dy)
            if o:
                g.world.remove_object(o)
            g.world.set_tile(tx + dx, ty + dy, GRASS)
    p.x, p.y = (tx + 0.5) * TILE, (ty + 0.5) * TILE
    p.dir, p.facing, p.action_cd = "right", (1.0, 0.0), 0
    return g, tx, ty


def hold(g, item, n=1):
    g.inventory.slots[0] = None
    g.inventory.add(item, n)
    g.hotbar_index = next(i for i, s in enumerate(g.inventory.slots) if s and s[0] == item)


def act(g, times=1):
    for _ in range(times):
        g.player.action_cd = 0
        g.interact()


class NaturalTerrain(unittest.TestCase):
    def test_deterministic_and_smooth(self):
        a = Game(seed=42).terrain()
        b = Game(seed=42).terrain()
        bad = 0
        for x in range(-60, 60):
            for y in range(-60, 60):
                self.assertEqual(a.natural(x, y), b.natural(x, y))
                if abs(a.natural(x, y) - a.natural(x + 1, y)) > 1 or abs(a.natural(x, y) - a.natural(x, y + 1)) > 1:
                    bad += 1
        self.assertEqual(bad, 0)

    def test_range_and_variety(self):
        t = Game(seed=7).terrain()
        vals = {t.natural(x, y) for x in range(-300, 300, 3) for y in range(-300, 300, 3)}
        self.assertTrue(all(HMIN <= v <= HMAX for v in vals))
        self.assertTrue(any(v > 0 for v in vals) and any(v < 0 for v in vals), vals)


class Digging(unittest.TestCase):
    def test_shovel_two_levels_then_stone(self):
        g, tx, ty = fresh()
        t = g.terrain()
        hold(g, "shovel")
        act(g, 2)
        self.assertEqual(t.h(tx + 1, ty), -1)
        self.assertGreaterEqual(g.inventory.count("dirt"), 1)
        self.assertEqual(g.world.tile_at(tx + 1, ty), DIRT_FLOOR)
        act(g, 3)                                     # kil bandı 3 vuruş
        self.assertEqual(t.h(tx + 1, ty), -2)
        self.assertEqual(g.inventory.count("clay") + g.inventory.count("gravel"), 1)
        act(g, 3)
        self.assertEqual(t.h(tx + 1, ty), -2)         # taş katman: kürek kazmaz
        self.assertIn("Kazma", g.messages[-1][0])

    def test_pickaxe_stone_layers(self):
        g, tx, ty = fresh()
        t = g.terrain()
        t.set_h(tx + 1, ty, -2)
        hold(g, "stone_pickaxe" if "stone_pickaxe" in __import__("game.items", fromlist=["ITEMS"]).ITEMS
             else "pickaxe")
        for _ in range(30):
            act(g)
            if t.h(tx + 1, ty) == HMIN:
                break
        self.assertEqual(t.h(tx + 1, ty), HMIN)
        self.assertGreaterEqual(g.inventory.count("stone"), 1)
        self.assertEqual(g.world.tile_at(tx + 1, ty), CAVE_FLOOR)

    def test_idle_pickaxe_makes_no_pit(self):
        g, tx, ty = fresh()
        hold(g, "stone_pickaxe" if "stone_pickaxe" in __import__("game.items", fromlist=["ITEMS"]).ITEMS
             else "pickaxe")
        act(g, 6)
        self.assertEqual(g.terrain().h(tx + 1, ty), 0)

    def test_raise_and_refill(self):
        g, tx, ty = fresh()
        t = g.terrain()
        hold(g, "shovel")
        act(g, 2)
        self.assertEqual(t.h(tx + 1, ty), -1)
        hold(g, "dirt", 3)
        n0 = g.inventory.count("dirt")
        act(g)
        self.assertEqual(t.h(tx + 1, ty), 0)
        self.assertEqual(g.world.tile_at(tx + 1, ty), GRASS)       # doğal seviyede eski görünüm
        act(g)
        self.assertEqual(t.h(tx + 1, ty), 1)
        self.assertEqual(g.inventory.count("dirt"), n0 - 2)

    def test_roots_block_until_axe(self):
        g, tx, ty = fresh()
        g.world.place("oak", tx + 2, ty) if "oak" in __import__("game.world", fromlist=["OBJ_SPECS"]).OBJ_SPECS \
            else g.world.place("tree", tx + 2, ty)
        hold(g, "shovel")
        act(g)
        self.assertEqual(g.terrain().h(tx + 1, ty), 0)
        self.assertIn("kök", g.messages[-1][0].lower())
        hold(g, "stone_axe" if "stone_axe" in __import__("game.items", fromlist=["ITEMS"]).ITEMS else "axe")
        act(g)
        self.assertGreaterEqual(g.inventory.count("root"), 1)
        hold(g, "shovel")
        act(g, 2)
        self.assertEqual(g.terrain().h(tx + 1, ty), -1)


class Movement(unittest.TestCase):
    def test_wall_blocks_two_levels(self):
        g, tx, ty = fresh()
        g.terrain().over[(tx + 1, ty)] = 2
        x0 = g.player.x
        for _ in range(40):
            g._move_player(0.05, 1.0, 0.0)
        self.assertLess(g.player.x, (tx + 1) * TILE)
        self.assertGreater(g.player.x, x0 - 1)

    def test_ramp_one_level_walkable(self):
        g, tx, ty = fresh()
        g.terrain().over[(tx + 1, ty)] = 1
        for _ in range(40):
            g._move_player(0.05, 1.0, 0.0)
        self.assertGreaterEqual(int(g.player.x // TILE), tx + 1)

    def test_fall_damage_and_ladder(self):
        g, tx, ty = fresh()
        t = g.terrain()
        for dx in range(1, 4):
            t.over[(tx + dx, ty)] = -3
        hp0 = g.player.health
        for _ in range(30):
            g._move_player(0.05, 1.0, 0.0)
        self.assertLess(g.player.health, hp0)
        g2, tx2, ty2 = fresh()
        for dx in range(1, 4):
            g2.terrain().over[(tx2 + dx, ty2)] = -3
        g2.world.place("ladder", tx2 + 1, ty2)
        hp0 = g2.player.health
        for _ in range(30):
            g2._move_player(0.05, 1.0, 0.0)
        self.assertEqual(g2.player.health, hp0)

    def test_place_needs_level_ground(self):
        g, tx, ty = fresh()
        t = g.terrain()
        self.assertTrue(g.world.can_place("campfire", tx + 2, ty))
        t.over[(tx + 3, ty)] = 1
        self.assertFalse(g.world.can_place("campfire", tx + 2, ty))
        self.assertTrue(g.world.can_place("ladder", tx + 2, ty))


class Memory(unittest.TestCase):
    def test_save_roundtrip_and_bad_rows(self):
        g, tx, ty = fresh()
        t = g.terrain()
        t.set_h(tx + 1, ty, -2, "test", 1.0)
        d = json.loads(json.dumps(g._to_save()))
        g2 = Game.from_save(d)
        self.assertEqual(g2.terrain().h(tx + 1, ty), -2)
        d["terrain39"]["over"]["bad"] = [[1, 2, 3]]
        d["terrain39"]["over"]["0,0"] = [["x", 1, 2], [3, 3, 99]]
        g3 = Game.from_save(d)
        self.assertEqual(g3.terrain().h(3, 3), HMAX)

    def test_old_save_explored_flat(self):
        g = Game(seed=7)
        d = json.loads(json.dumps(g._to_save()))
        d.pop("terrain39", None)
        g2 = Game.from_save(d)
        t = g2.terrain()
        cx, cy = next(iter(g2.world.explored))
        self.assertTrue(all(t.natural(cx * 16 + i, cy * 16 + j) == 0 for i in range(16) for j in range(16)))

    def test_rain_fills_pit(self):
        g, tx, ty = fresh()
        t = g.terrain()
        t.set_h(tx + 2, ty, -2)
        g.health.rain = 1.0
        for _ in range(120):
            g.terrain_second()
        self.assertGreater(g._g39()["water"].get("%d,%d" % (tx + 2, ty), 0), 0.3)
        self.assertEqual(g.world.tile_at(tx + 2, ty), WATER)

    def test_worn_path(self):
        g, tx, ty = fresh()
        for _ in range(30):
            g._walk_step(tx + 1, ty)
        self.assertEqual(g.world.tile_at(tx + 1, ty), DIRT_FLOOR)
        g.play_time += 3 * C.DAY_LENGTH + 20
        g.play_time = int(g.play_time / 10) * 10
        g._worn_tick(g._g39())
        self.assertEqual(g.world.tile_at(tx + 1, ty), GRASS)


if __name__ == "__main__":
    unittest.main()


class Multiplayer(unittest.TestCase):
    def setUp(self):
        from tests.test_multiplayer import MP
        self.mp = MP()

    def tearDown(self):
        self.mp.close()

    def test_height_sync_and_guest_fall(self):
        mp = self.mp
        ht = mp.g.terrain()
        gp = mp.gstate("player")
        tx, ty = int(gp.x // TILE), int(gp.y // TILE)
        for dx in range(-3, 6):
            for dy in range(-2, 3):
                ht.set_h(tx + dx, ty + dy, 0)
        mp.step(10)
        ht.set_h(tx + 2, ty, -2, "host")
        ht.set_h(tx + 3, ty, -2, "host")
        ct = mp.cg.terrain()
        self.assertTrue(mp.until(lambda: ct.h(tx + 2, ty) == -2 and ct.h(tx + 3, ty) == -2, timeout=4))
        hp0 = gp.health
        mp.until(lambda: gp.health < hp0, timeout=5, mx=1.0)           # misafir çukura düşer, Host hasar verir
        self.assertLess(gp.health, hp0)
