"""1.0.0.4.3 mekanizmalar: her devre parçası kurulur, bağlanır ve gerçekten çalışır."""
import json
import unittest

from game import biomes as B
from game.config import TILE
from game.entities import Animal
from game.game_state import Game
from game.items import ITEMS
from game.recipes import RECIPES
from game.v1043 import mech43 as X, mech_data as MD
from tests.test_v1042_use import flat, go, hold, mk


def step(g, sec=0.6):
    n = int(sec / 0.05)
    for _ in range(n):
        g.play_time += 0.05
        X.tick(g, 0.05)
        X.belts(g, 0.05)


def put(g, k, x, y, d=None):
    o = g.world.place(k, x, y)
    if d:
        o["data"]["d"] = d
    return o


def foe(g, x, y):
    a = Animal("wolf", (x + .5) * TILE, (y + .5) * TILE, g.rng)
    a.hp = 60
    g.animals.animals.append(a)
    return a


class Mech(unittest.TestCase):
    def setUp(self):
        self.g = mk(4)
        self.x, self.y = flat(self.g)
        self.g.time = 0.5

    def on(self, o):
        return bool(o["data"].get("on"))

    def sig(self, o):
        return bool(o["data"].get("sig"))

    def test_all_have_recipe_and_place(self):
        g, by = self.g, {r["out"]: r for r in RECIPES}
        for k in list(MD.DEV) + list(MD.ITEM43):
            self.assertIn(k, by, k)
            self.assertTrue(all(n in ITEMS for n in by[k]["needs"]), k)
        for k in MD.DEV:
            if k in ("rail_boost", "rail_switch"):
                g.world.place("rail", self.x, self.y - 2)
            go(g, self.x, self.y - 1)
            hold(g, k)
            self.assertTrue(g.place_selected(), k)
            o = next((q for q in g.world.objects.values() if q["kind"] == k), None)
            self.assertIsNotNone(o, k)
            g.world.remove_object(o)
            f = g.world.floor_at(self.x, self.y - 2)
            if f:
                g.world.remove_object(f)

    def test_link_tool(self):
        g, x, y = self.g, self.x, self.y
        a, b = put(g, "lever43", x - 3, y), put(g, "lamp", x + 3, y)
        for q in (a, b):
            go(g, q["tx"], y + 1)
            hold(g, "link_tool")
            g.use_selected()
        self.assertEqual(a["data"].get("ln"), [b["id"]])
        step(g)
        self.assertNotIn(b["id"], g.world.lamps)
        go(g, a["tx"], y + 1)
        g.inventory.slots[0] = None
        g.interact()
        step(g)
        self.assertTrue(self.on(a) and self.sig(b))
        self.assertIn(b["id"], g.world.lamps)
        for q in (a, b):                                       # ikinci kez: bağ çözülür
            go(g, q["tx"], y + 1)
            hold(g, "link_tool")
            g.use_selected()
        self.assertFalse(a["data"].get("ln"))
        far = put(g, "lamp", x + 9, y - 5)
        X.LINK_R, r = 5, X.LINK_R
        try:
            self.assertIn("uzak", X.link(g, a, far))
        finally:
            X.LINK_R = r

    def test_gates(self):
        g, x, y = self.g, self.x, self.y
        a, b = put(g, "lever43", x - 4, y), put(g, "lever43", x - 4, y + 2)
        gates = {k: put(g, k, x + i, y - 4) for i, k in enumerate(("gate_and", "gate_or", "gate_not", "latch43", "delay43"))}
        for o in gates.values():
            X.link(g, a, o)
            if o["kind"] in ("gate_and", "gate_or"):
                X.link(g, b, o)
        step(g)
        self.assertEqual({k: self.on(o) for k, o in gates.items()},
                         {"gate_and": 0, "gate_or": 0, "gate_not": 1, "latch43": 0, "delay43": 0})
        X.tap(g, a)
        step(g, 1.0)
        self.assertEqual((self.on(gates["gate_and"]), self.on(gates["gate_or"]), self.on(gates["gate_not"]), self.on(gates["latch43"]),
                          self.on(gates["delay43"])), (False, True, False, True, False))
        step(g, 2.0)
        self.assertTrue(self.on(gates["delay43"]))
        X.tap(g, b)
        step(g)
        self.assertTrue(self.on(gates["gate_and"]))
        X.tap(g, a)
        step(g)
        self.assertTrue(self.on(gates["latch43"]))              # Bellek kapalı kalmaz, tetiği bekler
        X.tap(g, a)
        step(g)
        self.assertFalse(self.on(gates["latch43"]))

    def test_inputs(self):
        g, x, y = self.g, self.x, self.y
        go(g, x + 8, y + 8)
        bt, day, tm, bat = put(g, "button43", x, y), put(g, "day_sensor", x + 1, y), put(g, "timer43", x + 2, y), put(g, "battery43", x + 3, y)
        X.tap(g, bt)
        step(g)
        self.assertTrue(self.on(bt) and self.on(bat))
        self.assertEqual(self.on(day), g.is_night())
        step(g, 2.4)
        self.assertFalse(self.on(bt))
        X.tap(g, day)
        step(g)
        self.assertEqual(self.on(day), not g.is_night())
        seen = set()
        for _ in range(60):
            step(g, 0.1)
            seen.add(self.on(tm))
        self.assertEqual(seen, {True, False})
        sn = put(g, "beam_sensor", x - 6, y + 4, "right")
        put(g, "wall_mirror", x - 2, y + 4, "up")
        step(g)
        self.assertFalse(self.on(sn))
        go(g, x - 2, y + 7)                                    # aynadan yukarı dönen ışının üstünde
        step(g)
        self.assertTrue(self.on(sn))

    def test_defence(self):
        g, x, y = self.g, self.x, self.y
        go(g, x + 8, y + 8)
        ar = put(g, "arrow_launcher", x, y, "right")
        ar["data"]["ammo"] = 5
        a = foe(g, x + 4, y)
        step(g, 1.5)
        self.assertLess(a.hp, 60)
        self.assertLess(ar["data"]["ammo"], 5)
        a.hp, a.x, a.y = 60, (x - 4.5) * TILE, (y + 4.5) * TILE
        fe, bat = put(g, "electric_fence", x - 6, y + 4), put(g, "battery43", x - 6, y + 6)
        step(g)
        self.assertEqual(a.hp, 60)                             # güçsüz çit çarpmaz
        X.link(g, bat, fe)
        step(g, 1.5)
        self.assertLess(a.hp, 60)
        g.world.remove_object(fe)
        a.hp = 60
        put(g, "poison_trap", int(a.x // TILE), int(a.y // TILE))
        step(g, 3)
        self.assertLess(a.hp, 60)
        a.hp = 60
        a.x += 3 * TILE
        put(g, "ember_mine", int(a.x // TILE), int(a.y // TILE))
        step(g)
        self.assertLessEqual(a.hp, 30)
        self.assertFalse([o for o in g.world.objects.values() if o["kind"] == "ember_mine"])

    def test_conveyor_mover_chest(self):
        g, x, y = self.g, self.x, self.y
        go(g, x + 8, y + 8)
        for i in range(4):
            put(g, "conveyor43", x - 4 + i, y, "right")
        ch = g.world.place("chest", x, y)
        g.world.spawn_drop(["stone", 7], (x - 3.5) * TILE, (y + .5) * TILE, delay=0)
        step(g, 5)
        self.assertEqual(g.chest_inventory(ch).count("stone"), 7)
        put(g, "mover_arm", x + 1, y, "right")
        c2 = g.world.place("chest", x + 2, y)
        step(g, 9)
        self.assertEqual((g.chest_inventory(ch).count("stone"), g.chest_inventory(c2).count("stone")), (0, 7))

    def test_harvest_and_water(self):
        g, x, y = self.g, self.x, self.y
        go(g, x + 8, y + 8)
        f = g.world.place("farmland", x, y)
        f["data"].update(crop="carrot", g=1.0, t=g.play_time, w=-1)
        put(g, "harvester43", x + 1, y + 1)
        ch = g.world.place("chest", x + 2, y + 1)
        step(g, 1)
        self.assertGreater(g.chest_inventory(ch).count("carrot"), 0)
        self.assertEqual((f["data"]["crop"], f["data"]["g"]), ("carrot", 0.0))
        for i in range(4):
            g.world.set_tile(x - 8, y - 3 + i, B.WATER)
        put(g, "water_pump", x - 7, y - 2)
        for i in range(4):
            put(g, "water_pipe", x - 6 + i, y - 2)
        tap = put(g, "water_tap", x - 5, y - 1)
        put(g, "sprinkler43", x - 2, y - 2)
        f["data"]["w"] = -1
        step(g, 9)
        self.assertGreater(f["data"]["w"], g.play_time)
        go(g, tap["tx"], tap["ty"] + 1)
        g.inventory.slots[0] = ["wooden_bowl", 1]
        g.hotbar_index = 0
        X.tap(g, tap)
        self.assertEqual(g.inventory.count("bowl_water"), 1)

    def test_launch_pad_and_doors(self):
        g, x, y = self.g, self.x, self.y
        put(g, "launch_pad", x, y, "right")
        go(g, x, y)
        step(g, 2)
        self.assertAlmostEqual(g.player.x / TILE, x + 6.5, delta=.2)
        d = put(g, "blast_door", x - 5, y)
        step(g)
        self.assertTrue(g.world.obj_blocks(d))
        go(g, x - 5, y + 1)
        step(g)
        self.assertFalse(g.world.obj_blocks(d))
        lv = put(g, "lever43", x - 3, y)
        X.link(g, lv, d)
        step(g)
        self.assertTrue(g.world.obj_blocks(d))                 # bağlı kapı yalnız güçle açılır
        X.tap(g, lv)
        step(g)
        self.assertFalse(g.world.obj_blocks(d))

    def test_wish_stone_and_items(self):
        g = self.g
        g.inventory.slots[:] = [None] * len(g.inventory.slots)
        g.inventory.add("stone", 5)
        g.inventory.add("wish_stone", 1)
        g._drop_on_death()
        self.assertEqual((g.inventory.count("stone"), g.inventory.count("wish_stone")), (5, 0))
        g.inventory.add("firework43", 2)
        g.hotbar_index = next(i for i, s in enumerate(g.inventory.slots) if s and s[0] == "firework43")
        g.use_selected()
        self.assertEqual(g.inventory.count("firework43"), 1)

    def test_save(self):
        g, x, y = self.g, self.x, self.y
        a, b = put(g, "lever43", x, y), put(g, "lamp", x + 2, y)
        X.link(g, a, b)
        X.tap(g, a)
        step(g)
        h = Game.from_save(json.loads(json.dumps(g.to_save())))
        q = h.world.obj_at(x, y)
        self.assertEqual(q["data"]["ln"], [h.world.obj_at(x + 2, y)["id"]])
        step(h)
        self.assertTrue(h.world.obj_at(x + 2, y)["data"].get("sig"))


if __name__ == "__main__":
    unittest.main()
