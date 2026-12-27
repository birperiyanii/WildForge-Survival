"""1.0.0.4.1 Karanlık Derinlikler: canlı madenler, zehirli maden, sıcak bölge, yük platformu, vagonlu araba."""

import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from game.biomes import CAVE_FLOOR, LAVA, WATER, ENERGY_POOL
from game.config import TILE
from game.game_state import Game
from game.items import ITEMS
from game.recipes import RECIPE_BY_ID
from game.v1041 import cargo as CG, hotzone as HZ, living as LV

NEW_ITEMS = ("heat_crystal", "water_crystal", "spark_crystal", "toxic_crystal", "cargo_platform", "cargo_wagon")


def cave(depth=3, seed=77, r=10, mode="infinite"):
    """depth. katta düz, boş bir alanda oyuncu."""
    g = Game(seed=seed, mode=mode)
    g.change_depth(depth, 40, 40)
    w = g.world
    for y in range(40 - r, 41 + r):
        for x in range(40 - r, 41 + r):
            w.set_tile(x, y, CAVE_FLOOR)
            for lay in (w.tile_obj, w.floors):
                o = w.objects.get(lay.get((x, y)))
                if o is not None:
                    w.remove_object(o)
    w.__dict__["_hz41"] = {}
    HZ_OFF(w)
    g.animals.animals = []
    g.player.action_cd = 0
    g.player.x, g.player.y = 40.5 * TILE, 40.5 * TILE
    g.player.facing, g.player.dir = (1, 0), "right"
    return g


def HZ_OFF(w):
    for cy in range(-3, 5):
        for cx in range(-3, 5):
            w.__dict__["_hz41"][(cx, cy)] = None


def hold(g, item, n=1):
    g.inventory.add(item, n)
    g.hotbar_index = next(i for i, s in enumerate(g.inventory.slots) if s and s[0] == item)


def break_it(g, obj, tries=40):
    hold(g, "steel_pickaxe" if "steel_pickaxe" in ITEMS else "pickaxe")
    for _ in range(tries):
        if obj["id"] not in g.world.objects:
            return True
        g.player.action_cd = 0
        g._interact_object(obj)
    return obj["id"] not in g.world.objects


def dropped(g, item):
    return sum(d["n"] for d in g.world.drops if d["item"] == item) + g.inventory.count(item)


class Living(unittest.TestCase):
    def test_items_have_names_icons_and_recipes(self):
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        for it in NEW_ITEMS:
            self.assertIn(it, ITEMS)
            self.assertTrue(os.path.exists(os.path.join(root, "assets", "sprites", "icon_%s.png" % it)), it)
        for k in list(LV.KINDS) + ["cargo_platform", "cargo_wagon"]:
            for d in ("sprites", "packs/yenitarz"):
                self.assertTrue(os.path.exists(os.path.join(root, "assets", d, k + ".png")), (d, k))
        for rid in ("cooling_water_crystal", "poison_arrow_crystal", "cargo_platform", "cargo_wagon"):
            self.assertIn(rid, RECIPE_BY_ID)
            for i in RECIPE_BY_ID[rid]["needs"]:
                self.assertIn(i, ITEMS)

    def test_generated_in_new_caves_and_deterministic(self):
        def kinds(g, d):
            w = g.get_layer(d)
            for cx in range(-3, 3):
                for cy in range(-3, 3):
                    w.load_chunk(cx, cy)
            return {o["id"]: o["kind"] for o in w.objects.values() if o["kind"] in LV.KINDS}
        seen = set()
        for d in range(1, 6):
            a, b = kinds(Game(seed=5), d), kinds(Game(seed=5), d)
            self.assertEqual(a, b)
            self.assertTrue(a, d)
            for k in a.values():
                self.assertIn(d, LV.KINDS[k]["depths"])
            seen |= set(a.values())
        self.assertEqual(seen, set(LV.KINDS))

    def test_old_save_keeps_explored_chunks(self):
        g = Game(seed=5)
        g.change_depth(4, 10, 10)
        data = g.to_save()

        def strip(d):                                    # 1.0.0.4.0 kaydı gibi
            if isinstance(d, dict):
                d.pop("m41_old", None)
                for v in d.values():
                    strip(v)
        strip(data)
        g2 = Game.from_save(data)
        w = g2.get_layer(4)
        self.assertTrue(w.m41_old)
        for cx, cy in list(w.m41_old)[:20]:
            w.load_chunk(cx, cy)
        self.assertFalse([o for o in w.objects.values() if o["kind"] in LV.KINDS and
                          (o["tx"] >> 4, o["ty"] >> 4) in w.m41_old and o["id"] not in g.world.objects])

    def test_heat_ore_reacts_and_gives_three(self):
        g = cave()
        o = g.world.place("living_heat", 42, 40)
        self.assertEqual(g.living_refresh(o), 0)
        g.world.set_tile(43, 41, LAVA)
        self.assertEqual(g.living_refresh(o), 1)
        self.assertTrue(break_it(g, o))
        self.assertEqual(dropped(g, "heat_crystal"), 3)

    def test_heat_ore_campfire_and_furnace(self):
        g = cave()
        o = g.world.place("living_heat", 42, 40)
        f = g.world.place("campfire", 42, 42)
        self.assertEqual(g.living_state(o), 0)
        f["state"] = "lit"
        self.assertEqual(g.living_state(o), 1)
        g.world.remove_object(f)
        g.world.place("furnace", 42, 42)
        self.assertEqual(g.living_state(o), 1)

    def test_dormant_gives_one(self):
        g = cave()
        for k in LV.REACT:
            o = g.world.place(k, 42, 40)
            self.assertTrue(break_it(g, o))
            self.assertEqual(dropped(g, LV.KINDS[k]["out"]), 1, k)

    def test_water_ore_near_water_or_poured(self):
        g = cave()
        o = g.world.place("living_water", 41, 40)
        self.assertEqual(g.living_state(o), 0)
        hold(g, "bowl_water")
        self.assertEqual(g.context_action(), "use")
        g.use_selected()
        self.assertEqual(g.inventory.count("bowl_water"), 0)
        self.assertEqual(g.inventory.count("wooden_bowl"), 1)
        self.assertEqual(LV.level(o), 1)
        g.play_time += 61
        self.assertEqual(g.living_refresh(o), 0)
        g.world.set_tile(42, 41, WATER)
        self.assertEqual(g.living_refresh(o), 1)
        self.assertTrue(break_it(g, o))
        self.assertEqual(dropped(g, "water_crystal"), 3)

    def test_energy_ore_grows_with_each_source(self):
        g = cave()
        o = g.world.place("living_energy", 42, 40)
        self.assertEqual(g.living_state(o), 0)
        s = g.world.place("tp_station", 44, 42)
        self.assertEqual(g.living_state(o), 0)            # boş istasyon enerji vermez
        s["data"].update(tp="A", e=10)
        self.assertEqual(g.living_state(o), 1)
        g.world.place("crystal_cluster", 44, 38)
        self.assertEqual(g.living_state(o), 2)
        g.world.set_tile(40, 43, ENERGY_POOL)
        g.world.set_tile(41, 43, ENERGY_POOL)
        self.assertEqual(g.living_state(o), 3)
        g.world.place("crystal_cluster", 42, 44)
        self.assertEqual(g.living_refresh(o), 3)          # en çok 4 kat
        self.assertTrue(break_it(g, o))
        self.assertEqual(dropped(g, "spark_crystal"), 4)

    def test_pickaxe_tier_and_kit(self):
        g = cave()
        o = g.world.place("living_energy", 41, 40)
        hold(g, "pickaxe")
        g._interact_object(o)
        self.assertEqual(o["hp"], LV.KINDS["living_energy"]["hp"])
        self.assertEqual(g._kit_need(), "pickaxe")

    def test_toxic_gas_hurts_and_mask_protects(self):
        g = cave()
        g.world.place("toxic_ore", 41, 40)
        hp = g.player.health
        for _ in range(3):
            g.living_second()
            g.player.invuln = 0
        self.assertLess(g.player.health, hp)
        self.assertEqual(g.player.last_damage, "Zehirli maden")
        g.equipment["accessory"] = ["gas_mask", 1, 100]
        hp = g.player.health
        g.player.invuln = 0
        g.living_second()
        self.assertEqual(g.player.health, hp)
        o = g.world.obj_at(41, 40)
        g.equipment["accessory"] = None
        self.assertTrue(break_it(g, o))
        from game.v1037.liquids37 import raw_gas_at
        self.assertIsNone(raw_gas_at(g.world, g.player.x, g.player.y))

    def test_crystals_as_fuel_and_teleport(self):
        from game.v1037.vehicles37 import fuel_value
        from game.v1040.teleport import FUEL
        self.assertGreater(fuel_value("heat_crystal"), fuel_value("coal"))
        self.assertIn("spark_crystal", FUEL)
        g = cave()
        f = g.world.place("campfire", 41, 40)
        hold(g, "heat_crystal")
        self.assertTrue(g.campfire_action(f, "fuel"))
        a = f["data"]["fuel"]
        f["data"]["fuel"] = 0
        hold(g, "coal")
        self.assertTrue(g.campfire_action(f, "fuel"))
        self.assertGreater(a, f["data"]["fuel"])


class HotZones(unittest.TestCase):
    def test_zones_exist_only_in_deep_layers(self):
        g = Game(seed=5)
        self.assertEqual(HZ.zones_near(g.world, -200, -200, 200, 200), [])
        self.assertEqual(HZ.zones_near(g.get_layer(1), -200, -200, 200, 200), [])
        for d in range(2, 6):
            self.assertTrue(HZ.zones_near(g.get_layer(d), -200, -200, 200, 200), d)

    def zone(self):
        g = cave(3)
        g.world._hz41[(40 // HZ.CELL, 40 // HZ.CELL)] = (40, 40, 7.0)
        return g

    def burn(self, g, sec):
        hp = g.player.health
        for _ in range(sec):
            g.player.invuln = 0
            g.hot_tick41(1.0)
        return hp - g.player.health

    def test_warning_grace_then_burn(self):
        g = self.zone()
        self.assertEqual(self.burn(g, 10), 0)
        self.assertTrue(any("Sıcak bölge" in m[0] for m in g.messages))
        self.assertGreater(self.burn(g, 5), 3)
        self.assertEqual(g.player.last_damage, "Sıcak bölge")
        self.assertGreater(g.altitude_temp(), 10)
        o = g.world.place("living_heat", 41, 42)
        self.assertEqual(g.living_state(o), 1)

    def test_cooling_potion_protects(self):
        g = self.zone()
        g.buffs["res_heat"] = [0.7, 180.0]
        self.assertGreaterEqual(g.resist("res_heat"), HZ.SAFE_RES)
        self.assertEqual(self.burn(g, 30), 0)

    def test_harmless_in_creative_and_off_switch(self):
        g = self.zone()
        g.rules["creative"] = True
        self.assertEqual(self.burn(g, 30), 0)
        g = self.zone()
        g.options["cause_lv"] = {"hot_zone": "off"}
        from game.v1038_causes import classify, ROW_NAMES
        self.assertEqual(classify(g, "Sıcak bölge"), "hot_zone")
        self.assertEqual(classify(g, "Zehirli maden"), "toxic_ore")
        self.assertIn("hot_zone", ROW_NAMES)


class Platform(unittest.TestCase):
    def setUp(self):
        self.g = g = cave(2)
        self.p = g.world.place("cargo_platform", 42, 40)
        g.get_layer(3)

    def test_store_load_send(self):
        g, p = self.g, self.p
        self.assertEqual(len(p["data"]["items"]), 36)
        g.inventory.add("iron_ore", 40)
        g.inventory.add("axe", 1)
        self.assertGreater(g.cargo_load(p), 39)
        self.assertEqual(g.inventory.count("iron_ore"), 0)
        self.assertEqual(g.inventory.count("axe") > 0, True)
        self.assertTrue(g.cargo_send(p, 3))
        self.assertEqual(g.depth, 2)
        self.assertEqual(CG.load_frac(p), 0)
        q = g.get_layer(3).obj_at(42, 40)
        self.assertEqual(q["kind"], "cargo_platform")
        self.assertEqual(g.chest_inventory(q).count("iron_ore"), 40)

    def test_ride_keeps_load_and_neighbours(self):
        g, p = self.g, self.p
        g.inventory.add("coal", 30)
        g.cargo_load(p)
        g.cargo_send(p, 3, True)
        self.assertEqual(g.depth, 3)
        q = g.world.obj_at(42, 40)
        self.assertEqual(g.chest_inventory(q).count("coal"), 30)
        c = g.world.place("chest", 43, 41)
        c["data"]["items"][0] = ["wood", 5]
        self.assertTrue(g.cargo_send(q, 2, True))
        self.assertTrue(g.cargo_send(g.world.obj_at(42, 40), 3, True))
        self.assertEqual(g.chest_inventory(g.world.obj_at(42, 40)).count("coal"), 30)
        self.assertIsNotNone(g.world.obj_at(43, 41))      # yanındaki sandık silinmez
        d2 = Game.from_save(g.to_save())
        self.assertEqual(d2.chest_inventory(d2.world.obj_at(42, 40)).count("coal"), 30)

    def test_refuses_unknown_and_same_floor(self):
        g, p = self.g, self.p
        g.inventory.add("coal", 5)
        g.cargo_load(p)
        self.assertFalse(g.cargo_send(p, 2))
        self.assertFalse(g.cargo_send(p, 5))
        self.assertEqual(g.chest_inventory(p).count("coal"), 5)

    def test_overflow_stays(self):
        g, p = self.g, self.p
        inv = g.chest_inventory(p)
        inv.load_list([["axe", 1, 10]] * 36)
        g.store_chest(p, inv)
        g.cargo_send(p, 3)
        inv = g.chest_inventory(p)
        inv.load_list([["coal", 5]] + [None] * 35)
        g.store_chest(p, inv)
        g.cargo_send(p, 3)
        self.assertEqual(g.chest_inventory(p).count("coal"), 5)


class Train(unittest.TestCase):
    def line(self, n=9, wagons=(39,), cart=40):
        g = cave(2, r=12)
        w = g.world
        for x in range(34, 34 + n + 8):
            w.place("rail", x, 40)
        self.cart = w.place("minecart", cart, 40)
        self.w = [w.place("cargo_wagon", x, 40) for x in wagons]
        return g

    def go(self, g, sec, mx, my=0.0):
        for _ in range(int(sec / 0.05)):
            g.player.invuln = 5
            g._update_ride(0.05, mx, my)

    def test_wagon_only_on_rail(self):
        g = self.line()
        self.assertFalse(g.world.can_place("cargo_wagon", 40, 43))
        self.assertTrue(g.world.can_place("cargo_wagon", 45, 40))
        self.assertEqual(len(self.w[0]["data"]["items"]), 25)

    def test_wagon_follows_and_keeps_load(self):
        g = self.line(wagons=(39, 38))
        self.w[0]["data"]["items"][0] = ["iron_ore", 30]
        g.start_ride(self.cart)
        self.go(g, 2.0, 1)
        self.assertEqual((self.cart["tx"], self.w[0]["tx"], self.w[1]["tx"]), (50, 49, 48))
        self.assertEqual(g.world.obj_at(49, 40)["id"], self.w[0]["id"])
        self.assertIsNone(g.world.obj_at(39, 40))
        self.go(g, 3.0, -1)                                # geri dönüş: araba öbür uca geçer
        self.assertEqual(self.cart["tx"], 34)
        self.assertEqual(sorted(q["tx"] for q in self.w), [35, 36])
        self.assertEqual(self.w[0]["data"]["items"][0], ["iron_ore", 30])
        g.stop_ride()
        self.assertIsNone(g.ride)

    def test_wagon_ahead_is_hooked(self):
        g = self.line(wagons=(44,))
        g.start_ride(self.cart)
        self.go(g, 2.0, 1)
        self.assertEqual(self.cart["tx"], 50)
        self.assertEqual(self.w[0]["tx"], 49)
        self.assertEqual(len({g.world.tile_obj.get((x, 40)) for x in range(34, 51)} - {None}), 2)

    def test_rail_stop_still_stops_and_survives(self):
        g = self.line(wagons=(39,))
        s = g.world.place("rail_stop", 44, 40)
        g.start_ride(self.cart)
        self.go(g, 0.1, 1)
        self.go(g, 1.5, 0)
        self.assertEqual(self.cart["tx"], 44)
        self.go(g, 2.0, 1)
        self.assertEqual(self.cart["tx"], 50)
        self.assertEqual(g.world.obj_at(44, 40)["id"], s["id"])

    def test_corner(self):
        g = self.line(wagons=(39, 38))
        for y in range(41, 47):
            g.world.place("rail", 50, y)
        g.start_ride(self.cart)
        self.go(g, 3.0, 1)
        self.go(g, 2.0, 0, 1)
        self.assertEqual((self.cart["tx"], self.cart["ty"]), (50, 46))
        self.assertEqual([(q["tx"], q["ty"]) for q in self.w], [(50, 45), (50, 44)])

    def test_transfer_to_platform(self):
        g = self.line(wagons=(41,))
        p = g.world.place("cargo_platform", 41, 41)
        self.w[0]["data"]["items"][0] = ["coal", 20]
        self.assertEqual(g.cargo_link(p)["id"], self.w[0]["id"])
        self.assertEqual(g.cargo_move(p), 20)
        self.assertEqual(g.chest_inventory(p).count("coal"), 20)
        self.assertEqual(g.cargo_move(self.w[0]), 20)       # boş vagon: geri yüklenir
        self.assertEqual(g.chest_inventory(self.w[0]).count("coal"), 20)

    def test_elevator_keeps_neighbour_chest(self):
        g = cave(2)
        e = g.world.place("elevator", 42, 40)
        g.get_layer(3)
        g.use_elevator(e, 3)
        c = g.world.place("chest", 43, 41)
        g.use_elevator(g.world.obj_at(42, 40), 2)
        g.use_elevator(g.world.obj_at(42, 40), 3)
        self.assertIn(c["id"], g.world.objects)

    def test_take_from_display_with_brush(self):
        """Elde fırça ya da kürek varken de "Al" sergilenen eseri alır."""
        for tool in ("brush", "shovel"):
            g = cave(2)
            c = g.world.place("display_case", 41, 40)
            c["data"]["item"] = "ruby"
            hold(g, tool)
            self.assertEqual(g.context_action(), "interact", tool)
            g.interact()
            self.assertIsNone(c["data"].get("item"), tool)
            self.assertEqual(g.inventory.count("ruby"), 1, tool)


if __name__ == "__main__":
    unittest.main()
