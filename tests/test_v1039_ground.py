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
        self.assertTrue(g._placement_ok("campfire", tx + 2, ty))
        t.over[(tx + 3, ty)] = 1
        self.assertFalse(g._placement_ok("campfire", tx + 2, ty))
        self.assertTrue(g._placement_ok("ladder", tx + 2, ty))
        self.assertTrue(g.world.can_place("campfire", tx + 2, ty))          # dünya üretimi etkilenmez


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


class Physics(unittest.TestCase):
    def test_lava_ignites_only_within_two(self):
        from game.biomes import LAVA
        g, tx, ty = fresh()
        g.health.rain = 0.0
        g.rules["fire_spread"] = True
        g.world.set_tile(tx + 4, ty, LAVA)
        near = g.world.place("wood_wall", tx + 2, ty)       # 2 karo
        far = g.world.place("wood_fence", tx + 1, ty - 4)   # 3+ karo
        for _ in range(60):
            g._heat_second()
        self.assertTrue(near["id"] in g._phy39()["sburn"] or near["id"] not in g.world.objects)
        self.assertIn(far["id"], g.world.objects)
        self.assertNotIn(far["id"], g._phy39()["sburn"])

    def test_campfire_does_not_ignite(self):
        g, tx, ty = fresh()
        g.health.rain = 0.0
        cf = g.world.place("campfire", tx + 2, ty)
        cf["state"] = "lit"
        wall = g.world.place("wood_wall", tx + 3, ty)
        for _ in range(40):
            g._heat_second()
        self.assertIn(wall["id"], g.world.objects)
        self.assertNotIn(wall["id"], g._phy39()["sburn"])

    def test_fire_rule_off(self):
        g, tx, ty = fresh()
        g.rules["fire_spread"] = False
        wall = g.world.place("wood_wall", tx + 1, ty)
        self.assertFalse(g.ignite_any(wall))

    def test_torch_double_tap_burns_wall(self):
        g, tx, ty = fresh()
        g.health.rain = 0.0
        wall = g.world.place("wood_wall", tx + 1, ty)
        hold(g, "torch")
        act(g)
        self.assertNotIn(wall["id"], g._phy39()["sburn"])
        self.assertIn("tekrar dokun", g.messages[-1][0])
        act(g)
        self.assertIn(wall["id"], g._phy39()["sburn"])
        for _ in range(12):
            g._heat_second()
        self.assertNotIn(wall["id"], g.world.objects)

    def test_ice_melts_near_lit_campfire(self):
        from game.biomes import ICE
        g, tx, ty = fresh()
        cf = g.world.place("campfire", tx + 2, ty)
        cf["state"] = "lit"
        g.world.set_tile(tx + 4, ty, ICE)        # 2 karo
        g.world.set_tile(tx + 2, ty + 3, ICE)    # 3 karo
        for _ in range(10):
            g._heat_second()
        self.assertEqual(g.world.tile_at(tx + 4, ty), WATER)
        self.assertEqual(g.world.tile_at(tx + 2, ty + 3), ICE)

    def test_stone_on_plate_does_not_hold_doors(self):
        g, tx, ty = fresh()                       # kullanıcı 2026-12-23 16:16: "Hayır, tutmasın"
        g.world.place("pressure_plate", tx + 2, ty)
        door = g.world.place("mech_door", tx + 6, ty)
        g.world.spawn_drop(["stone", 1], (tx + 2.5) * TILE, (ty + 0.5) * TILE)
        for _ in range(3):
            g._heat_second()
            g._mech_t = 0
            g._update_mechanics(0.1)
        self.assertEqual(door["state"], "closed")
        self.assertFalse(hasattr(g, "_hold_doors"))

    def test_drop_drifts_with_current(self):
        g = Game(seed=7)
        w = g.world
        spot = None
        p = g.player
        ptx, pty = int(p.x // TILE), int(p.y // TILE)
        for r in range(0, 300, 2):
            for x in range(ptx - r, ptx + r + 1, 2):
                for y in (pty - r, pty + r):
                    w.ensure_chunks(x * TILE, y * TILE, 1, 3, budget=9)
                    if w.river_flow(x, y):
                        spot = (x, y)
                        break
                if spot:
                    break
            if spot:
                break
        self.assertIsNotNone(spot)
        d = w.spawn_drop(["stone", 1], (spot[0] + 0.5) * TILE, (spot[1] + 0.5) * TILE, delay=0)
        d["pop"] = 0
        x0, y0 = d["x"], d["y"]
        p.x, p.y = d["x"] + 2000, d["y"]                      # oyuncu uzakta: mıknatıs çekmesin
        for _ in range(20):
            g.drift_drops(0.1)
        fl = w.river_flow(spot[0], spot[1])
        self.assertGreater((d["x"] - x0) * fl[0] + (d["y"] - y0) * fl[1], 10)


class Zones(unittest.TestCase):
    def _go(self, kind, seed=7):
        from game.v1039 import zones as Z
        g = Game(seed=seed)
        g.rules["creative"] = False
        p = g.player
        c = Z.zone_center(g.world, kind, int(p.x // TILE), int(p.y // TILE))
        self.assertIsNotNone(c, kind)
        p.x, p.y = (c[0] + 0.5) * TILE, (c[1] + 0.5) * TILE
        g.world.ensure_chunks(p.x, p.y, 2, 4, budget=99)
        self.assertEqual(g.zone39(), kind)
        return g

    def test_deterministic(self):
        from game.v1039 import zones as Z
        a, b = Game(seed=11).world, Game(seed=11).world
        for x in range(-400, 400, 13):
            for y in range(-400, 400, 17):
                self.assertEqual(Z.zone_at(a, x, y), Z.zone_at(b, x, y))

    def test_magnetic_compass_and_iron(self):
        g = self._go("magnetic")
        g.use_compass()
        self.assertIn("manyetik", g.messages[-1][0])
        g.equipment["chest"] = ["iron_chest", 1, 200]
        g.equipment["head"] = ["iron_helmet", 1, 180]
        inside = g.move_bonus()
        for k in range(1, 200):
            g.player.x += 37 * TILE
            if g.zone39() is None:
                break
        self.assertIsNone(g.zone39())
        self.assertAlmostEqual(inside, g.move_bonus() - 0.06, places=3)

    def test_fog_and_light(self):
        g = self._go("fog")
        g.time = 0.5
        for i in range(len(g.inventory.slots)):
            g.inventory.slots[i] = None
        g.hotbar_index = 1
        d_fog = g.view_darkness()
        self.assertGreater(d_fog, 0.3)
        g.inventory.slots[0] = ["torch", 1, 300]
        g.hotbar_index = 0
        self.assertLess(g.view_darkness(), d_fog)

    def test_magic_zones(self):
        from game.v110 import spells as SP
        sid = "fireball" if "fireball" in SP.SPELLS else next(iter(SP.SPELLS))
        g = Game(seed=7)
        base = g.spell_stats(sid)
        gm = self._go("mana")
        m = gm.spell_stats(sid)
        self.assertAlmostEqual(m["dmg"], base["dmg"] * 1.3, places=3)
        self.assertAlmostEqual(m["cost"], base["cost"] * 0.7, places=3)
        gn = self._go("null")
        self.assertAlmostEqual(gn.spell_stats(sid)["dmg"], base["dmg"] * 0.5, places=3)

    def test_entry_message_and_journal(self):
        g = self._go("mana")
        g.zone_second()
        self.assertIn("Mana Kaynağı", g.messages[-1][0])
        self.assertIn("mana", g.zones39_seen)
