"""v1.0.0.3.6 birim testleri: sıvılar, yükseklik sıcaklığı, tehlike ayarı, rev 12 dünya ayrıntıları, nadir bitkiler,
yeni eşyalar, Böcek Ağı ve Teraryum, istasyonların kendi üretimi, ray eğimi, köy iş sesleri."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from game.game_state import Game  # noqa: E402
from game.config import TILE  # noqa: E402
from game.biomes import (WATER, DEEP, LAVA, POISON, MARSH, GRASS, BASALT_PATH, CRATER_RIM, CRACKED, BIOMES,  # noqa: E402
                         RARE_PLANTS, RARE_CELL, altitude_temp, flora_pick, LEAVES, MOSS)
from game import liquids as L  # noqa: E402
from game.items import ITEMS  # noqa: E402
from game.nature import NATURE, RARE_KINDS  # noqa: E402
from game import v1036  # noqa: E402

SPR = os.path.join(ROOT, "assets", "sprites")


def pool(g, tile, r=3):
    """Oyuncunun çevresini (2r+1)² sıvı yapar ve ortasına koyar."""
    p = g.player
    tx, ty = int(p.x // TILE) + 40, int(p.y // TILE)
    g.world.ensure_chunks((tx + .5) * TILE, (ty + .5) * TILE, 1, 3, budget=99)
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            g.world.set_tile(tx + dx, ty + dy, tile)
            o = g.world.obj_at(tx + dx, ty + dy)
            if o:
                g.world.remove_object(o)
    p.x, p.y = (tx + .5) * TILE, (ty + .5) * TILE
    return tx, ty


class Liquids(unittest.TestCase):
    def test_depth_levels(self):
        g = Game(seed=3)
        tx, ty = pool(g, WATER, 3)
        w = g.world
        self.assertEqual(L.depth_at(w, tx + 3, ty), 1)
        self.assertEqual(L.depth_at(w, tx, ty), 2)
        tx2, ty2 = pool(g, LAVA, 3)
        self.assertEqual(L.depth_at(w, tx2, ty2), 3)
        self.assertEqual(L.depth_at(w, tx2 + 3, ty2), 1)
        w.set_tile(tx2, ty2, DEEP)
        self.assertEqual(L.depth_at(w, tx2, ty2), 3)

    def test_every_liquid_enterable_animals_not(self):
        g = Game(seed=3)
        for t in (WATER, DEEP, LAVA, POISON, MARSH):
            pool(g, t, 2)
            p = g.player
            self.assertFalse(g.player_collides(p.x, p.y, p.radius), t)
            if t != MARSH:
                self.assertTrue(g.world.collides(p.x, p.y, p.radius), t)      # canlılar girmez

    def test_speed_differs_by_liquid_and_depth(self):
        g = Game(seed=3)
        speeds = {}
        for t in (WATER, LAVA, POISON, MARSH):
            pool(g, t, 3)
            speeds[t] = g.liquid_speed()
        self.assertEqual(len(set(speeds.values())), 4)
        self.assertLess(speeds[LAVA], speeds[WATER])
        pool(g, WATER, 3)
        mid = g.liquid_speed()
        g.player.x += 3 * TILE
        self.assertGreater(g.liquid_speed(), mid)                               # sığ, ortadan hızlı

    def test_lava_burns_poison_poisons(self):
        g = Game(seed=3)
        pool(g, LAVA, 3)
        hp = g.player.health
        for _ in range(30):
            g.update(1 / 30.0, 0, 0)
        self.assertLess(g.player.health, hp - 5)
        self.assertEqual(g.player.last_damage, L.LAVA_CAUSE)
        g.player.health = 100
        pool(g, POISON, 3)
        for _ in range(110):
            g.update(1 / 30.0, 0, 0)
        self.assertTrue(g.health.has("poison"))

    def test_drowning_when_stamina_gone(self):
        g = Game(seed=3)
        pool(g, DEEP, 3)
        g.health.stamina = 0.0
        hp = g.player.health
        for _ in range(40):
            g.health.stamina = 0.0
            g.update(1 / 30.0, 0, 0)
        self.assertLess(g.player.health, hp)
        self.assertEqual(g.player.last_damage, L.DROWN_CAUSE)

    def test_peaceful_no_liquid_damage(self):
        g = Game(seed=3, mode="peaceful")
        pool(g, LAVA, 3)
        hp = g.player.health
        for _ in range(60):
            g.update(1 / 30.0, 0, 0)
        self.assertEqual(g.player.health, hp)
        self.assertLess(g.liquid_speed(), 1.0)

    def test_heat_resistance_reduces_lava(self):
        from game import combat
        self.assertEqual(combat.ENV_RES[L.LAVA_CAUSE], "res_heat")
        self.assertEqual(combat.ENV_RES[L.POISON_CAUSE], "res_poison")


class Hazards(unittest.TestCase):
    def _lava_loss(self, mult):
        g = Game(seed=3)
        g.rules["hazard_mult"] = mult
        pool(g, LAVA, 3)
        hp = g.player.health
        for _ in range(30):
            g.update(1 / 30.0, 0, 0)
        return hp - g.player.health

    def test_hazard_setting_scales_damage(self):
        self.assertGreater(self._lava_loss(1.5), self._lava_loss(0.6) * 2)

    def test_hazard_helper(self):
        g = Game(seed=3)
        g.rules["hazard_mult"] = 1.5
        self.assertAlmostEqual(g.hazard(4), 6.0)

    def test_altitude_cools(self):
        self.assertEqual(altitude_temp(0.5), 0.0)
        self.assertLess(altitude_temp(0.75), -8)


class WorldGen(unittest.TestCase):
    def test_rev11_features_exist(self):
        g = Game(seed=12345)
        w = g.world
        c = w.find_biome_spawn("volcanic", limit=6000, step=48)
        self.assertIsNotNone(c)
        seen = set()
        for ty in range(c[1] - 90, c[1] + 90, 2):
            for tx in range(c[0] - 90, c[0] + 90, 2):
                if w.biome_at(tx, ty) == "volcanic":
                    seen.add(w.gen_tile(tx, ty))
        self.assertIn(CRACKED, seen)
        self.assertTrue({BASALT_PATH, CRATER_RIM} & seen)

    def test_old_chunks_keep_old_flora(self):
        b = "swamp"
        self.assertNotEqual(BIOMES[b]["_flora_cum"], BIOMES[b]["_flora_cum11"])
        from game.biomes import MUD
        kinds11 = {flora_pick(b, MUD, i / 1000.0, 11) for i in range(1000)}    # v1.0.0.3.5'te keşfedilen
        kinds12 = {flora_pick(b, MUD, i / 1000.0, 12) for i in range(1000)}
        self.assertNotIn("vine", kinds11)
        self.assertIn("vine", kinds12)

    def test_rare_plant_rule_one_per_cell(self):
        g = Game(seed=12345)
        w = g.world
        hits = []
        for ty in range(-150, 150):
            for tx in range(-150, 150):
                k = w.rare_plant_at(tx, ty, MOSS) or w.rare_plant_at(tx, ty, LEAVES)
                if k:
                    hits.append((tx // RARE_CELL, ty // RARE_CELL))
        self.assertEqual(len(hits), len(set(hits)))

    def test_river_flows_downhill(self):
        g = Game(seed=12345)
        w = g.world
        found = 0
        for ty in range(-120, 120, 3):
            for tx in range(-120, 120, 3):
                fl = w.river_flow(tx, ty)
                if fl:
                    found += 1
                    e0 = w.elevation(tx, ty)
                    m = (fl[0] ** 2 + fl[1] ** 2) ** 0.5
                    e1 = w.elevation(int(round(tx + fl[0] / m * 4)), int(round(ty + fl[1] / m * 4)))
                    e2 = w.elevation(int(round(tx - fl[0] / m * 4)), int(round(ty - fl[1] / m * 4)))
                    self.assertLessEqual(e1, e2 + 0.005)          # akış yönü, ters yönden alçakta
        self.assertGreater(found, 0)


class Content(unittest.TestCase):
    def test_new_nature_has_sprites_and_specs(self):
        from game.world import OBJ_SPECS
        new = ["vine", "swamp_roots", "lichen", "mountain_shrub", "mountain_grass", "mountain_flower", "small_pine",
               "desert_flower", "heat_plant", "ash_plant", "volcanic_flower", "autumn_flower", "tropical_flower",
               "tropical_mushroom", "big_leaf", "swamp_shrub", "ice_block", "coal_rock", "silver_rock",
               "desert_mineral", "heatstone_rock"] + sorted(RARE_KINDS)
        for k in new:
            self.assertIn(k, NATURE)
            self.assertIn(k, OBJ_SPECS)
            self.assertTrue(os.path.exists(os.path.join(SPR, k + ".png")), k)
            for it in NATURE[k].get("drops", {}):
                self.assertIn(it, ITEMS, (k, it))
            for it in NATURE[k].get("bonus", {}):
                self.assertIn(it, ITEMS, (k, it))
        self.assertEqual(set(RARE_PLANTS), RARE_KINDS)

    def test_new_items_have_icons(self):
        for k in v1036.NEW_ITEMS:
            self.assertIn(k, ITEMS)
            self.assertTrue(os.path.exists(os.path.join(SPR, "icon_%s.png" % k)), k)

    def test_reeds_give_reed_and_ice_pillar_ice(self):
        self.assertIn("reed", NATURE["reeds"]["drops"])
        self.assertIn("ice", NATURE["ice_pillar"]["drops"])

    def test_magma_hound_aggressive_in_volcanic(self):
        from game.entities import SPECS
        self.assertEqual(SPECS["magma_hound"]["ai"], "predator")
        self.assertIn("magma_hound", [k for k, _ in BIOMES["volcanic"]["fauna"]])
        self.assertTrue(os.path.exists(os.path.join(SPR, "magma_hound_0.png")))

    def test_village_work_sounds_cover_all_professions(self):
        from game.npcs import PROFS
        snd = os.path.join(ROOT, "assets", "sounds")
        for prof in PROFS:
            self.assertIn(prof, v1036.WORK_SOUNDS)
            self.assertTrue(os.path.exists(os.path.join(snd, v1036.WORK_SOUNDS[prof] + ".wav")), prof)


class CatchAndTerrarium(unittest.TestCase):
    def test_bug_net_catches_and_terrarium_displays(self):
        from game.entities import Animal
        g = Game(seed=9)
        g.inventory.add("bug_net", 1)
        g.hotbar_index = [i for i, s in enumerate(g.inventory.slots) if s and s[0] == "bug_net"][0]
        fx, fy = g.front_point(24)
        a = Animal("butterfly", fx, fy, g.rng)
        g.animals.animals.append(a)
        self.assertTrue(g.try_catch())
        self.assertFalse(a.alive)
        self.assertEqual(g.inventory.count("jar_butterfly"), 1)
        p = g.player
        tx, ty = int(p.x // TILE), int(p.y // TILE) - 2
        o = g.world.obj_at(tx, ty)
        if o:
            g.world.remove_object(o)
        t = g.world.place("terrarium", tx, ty)
        i = [k for k, s in enumerate(g.inventory.slots) if s and s[0] == "jar_butterfly"][0]
        g.display_put(t, i)
        self.assertEqual(t["data"]["item"], "jar_butterfly")
        g.inventory.add("stone", 1)
        t2 = g.world.place("terrarium", tx + 1, ty) if not g.world.obj_at(tx + 1, ty) else None
        if t2:
            j = [k for k, s in enumerate(g.inventory.slots) if s and s[0] == "stone"][0]
            g.display_put(t2, j)
            self.assertFalse(t2["data"].get("item"))


class StationProduction(unittest.TestCase):
    def setUp(self):
        g = Game(seed=777)
        p = g.player
        tx, ty = int(p.x // TILE) + 2, int(p.y // TILE)
        for k, x in (("workbench", tx), ("furnace", tx + 1)):
            o = g.world.obj_at(x, ty)
            if o:
                g.world.remove_object(o)
            g.world.place(k, x, ty)
        g.inventory.add("wood", 40)
        g.inventory.add("fiber", 30)
        g.inventory.add("rope", 5)
        g.inventory.add("sand", 20)
        g.inventory.add("moss", 5)
        self.g = g
        self.wb = g.nearest_station_obj("workbench")
        self.fu = g.nearest_station_obj("furnace")

    def test_each_station_has_own_queue(self):
        g, wb, fu = self.g, self.wb, self.fu
        self.assertTrue(g.station_craft(wb, "v1036_bug_net", 2))
        self.assertEqual(len(g.station_queue(wb)), 2)
        self.assertEqual(g.station_queue(fu), [])
        self.assertEqual(g.craft_queue, [])
        self.assertEqual(g.station_status(fu, "v1036_bug_net"), "station")

    def test_near_station_product_goes_to_bag(self):
        g, wb = self.g, self.wb
        g.station_craft(wb, "v1036_bug_net", 1)
        for _ in range(30 * 4):
            g.update(1 / 30.0, 0, 0)
        self.assertEqual(g.inventory.count("bug_net"), 1)
        self.assertEqual(g.station_output(wb).count("bug_net"), 0)

    def test_finishes_into_station_output_and_collect(self):
        g, wb = self.g, self.wb
        g.station_craft(wb, "v1036_bug_net", 1)
        p = g.player
        home = (p.x, p.y)
        p.x += 12 * TILE                                   # oyuncu uzakta: istasyon kendi çalışır
        for _ in range(30 * 4):
            g.update_crafting(1 / 30.0)
        p.x, p.y = home
        out = g.station_output(wb)
        self.assertEqual(out.count("bug_net"), 1)
        self.assertEqual(g.inventory.count("bug_net"), 0)
        self.assertEqual(g.station_collect(wb), 1)
        self.assertEqual(g.inventory.count("bug_net"), 1)

    def test_global_craft_routes_to_nearby_station(self):
        g, wb = self.g, self.wb
        self.assertTrue(g.craft("v1036_terrarium", 1))
        self.assertEqual(len(g.station_queue(wb)), 1)
        self.assertEqual(g.craft_queue, [])

    def test_cancel_refunds(self):
        g, wb = self.g, self.wb
        w0 = g.inventory.count("wood")
        g.station_craft(wb, "v1036_bug_net", 1)
        self.assertTrue(g.station_cancel(wb, 0))
        self.assertEqual(g.inventory.count("wood"), w0)

    def test_queue_and_output_survive_save(self):
        g, wb = self.g, self.wb
        g.station_craft(wb, "v1036_bug_net", 2)
        g.player.x += 12 * TILE
        for _ in range(30 * 3):
            g.update_crafting(1 / 30.0)
        g2 = Game.from_save(g.to_save())
        o = g2.world.objects[wb["id"]]
        total = g2.station_output(o).count("bug_net") + len(g2.station_queue(o))
        self.assertEqual(total, 2)
        for _ in range(30 * 4):
            g2.update_crafting(1 / 30.0)
        self.assertEqual(g2.station_output(o).count("bug_net"), 2)


class Rail(unittest.TestCase):
    def test_slope_factor_bounded(self):
        g = Game(seed=12345)
        for tx in range(-60, 60, 7):
            m = g.rail_slope({"dir": (1, 0), "tx": tx, "ty": 5})
            self.assertTrue(0.55 <= m <= 1.6)


if __name__ == "__main__":
    unittest.main()


class DeviceBugs(unittest.TestCase):
    """v1.0.0.3.4 cihaz testinde bulunan, v1.0.0.3.6'ya verilen hatalar."""

    def test_ice_not_drinkable(self):
        from game.world import WATER_TILES
        from game.biomes import ICE
        self.assertNotIn(ICE, WATER_TILES)
        self.assertNotEqual(ITEMS["ice"]["cat"], "drink")
        g = Game(seed=4)
        tx, ty = pool(g, ICE, 2)
        p = g.player
        p.thirst = 40
        g.world.set_tile(tx, ty, GRASS)
        p.action_cd = 0
        g.interact()
        self.assertEqual(p.thirst, 40)                 # buzdan içilmedi

    def test_water_still_drinkable(self):
        g = Game(seed=4)
        pool(g, WATER, 2)
        p = g.player
        g.world.set_tile(int(p.x // TILE), int(p.y // TILE), GRASS)
        p.thirst = 40
        p.action_cd = 0
        g.interact()
        self.assertGreater(p.thirst, 40)

    def test_desert_marsh_exists(self):
        from game.world import World
        from game.biomes import MUD
        w = World(seed=12345)
        seen = set()
        for ty in range(-1500, 1500, 6):
            for tx in range(-1500, 1500, 6):
                if w.biome_at(tx, ty) == "desert":
                    seen.add(w.gen_tile(tx, ty))
            if MARSH in seen and MUD in seen:
                break
        self.assertIn(MARSH, seen)
        self.assertIn(MUD, seen)
        self.assertEqual(flora_pick("desert", MARSH, 0.01), "reeds")

    def test_disease_option(self):
        from game.modes import rules_for, CUSTOM_DEFAULTS, options_for_mode, EDIT_KEYS
        self.assertEqual(CUSTOM_DEFAULTS["diseases"], "mild")
        self.assertIn("diseases", options_for_mode("infinite"))
        self.assertNotIn("diseases", options_for_mode("creative"))
        self.assertIn("diseases", EDIT_KEYS)
        g = Game(seed=5)
        g.rules = rules_for("infinite", {"diseases": "off"})
        g.health.add("cold")
        g.health.add("stomach")
        self.assertFalse(g.health.has("cold") or g.health.has("stomach"))
        g.health.add("poison")                         # zehir hastalık sayılmaz
        self.assertTrue(g.health.has("poison"))
        g.rules = rules_for("infinite", {"diseases": "on"})
        g.health.add("stomach")
        full = g.health.conditions["stomach"]["t"]
        drain_on = g.health._effects()["drain"]
        g.health.remove("stomach")
        g.rules = rules_for("infinite", {"diseases": "mild"})
        g.health.add("stomach")
        self.assertAlmostEqual(g.health.conditions["stomach"]["t"], full / 2)
        self.assertLess(g.health._effects()["drain"], drain_on)

    def test_exertion_drains_needs(self):
        g = Game(seed=6)
        p = g.player
        p.hunger = p.thirst = 80.0
        for _ in range(50):
            g.health.spend(2.0)                       # 50 kazma vuruşu
        self.assertLess(p.hunger, 76.0)
        self.assertLess(p.thirst, 74.0)

    def test_plants_give_own_products(self):
        prods = set()
        for plant, spec in v1036.PLANT_PRODUCTS.items():
            iid = spec[0]
            self.assertIn(iid, NATURE[plant]["drops"], plant)
            self.assertIn(iid, ITEMS[spec[2]]["group"], plant)
            self.assertTrue(os.path.exists(os.path.join(SPR, "icon_%s.png" % iid)), iid)
            prods.add(iid)
        self.assertEqual(len(prods), len(v1036.PLANT_PRODUCTS))   # her bitkinin ürünü ayrı
        g = Game(seed=7)
        g.inventory.add("poppy", 2)
        g.inventory.add("vine_strand", 3)
        self.assertEqual(g.inventory.count("flower"), 2)            # tarifte Kır Çiçeği yerine geçer
        self.assertTrue(g.inventory.remove("fiber", 3))
        self.assertEqual(g.inventory.count("vine_strand"), 0)

    def test_collapse_keeps_textures(self):
        """Mağara çökmesi bütün zemin dokularını silmez (eskiden ekran yeşil karelerle yanıp sönüyordu)."""
        with open(os.path.join(ROOT, "ui", "renderer.py"), encoding="utf-8") as f:
            src = f.read()
        self.assertNotIn("self.chunk_tex.clear()       # arazi değiştiyse", src)
        self.assertIn("_stale_tex", src)
