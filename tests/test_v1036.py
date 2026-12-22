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

    def test_drowning_when_breath_gone(self):
        g = Game(seed=3)
        pool(g, DEEP, 3)
        hp = g.player.health
        for _ in range(30):
            g.update(1 / 30.0, 0, 0)
        self.assertLess(g.player.breath, 100.0)               # derin suda nefes azalır
        self.assertEqual(g.player.health, hp)
        g.player.breath = 0.5
        for _ in range(40):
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


class ExtraRequests(unittest.TestCase):
    """Kullanıcının 03:33 ek istekleri ve Fantezi görünümü."""

    def test_shallow_water_drowning_when_exhausted(self):
        g = Game(seed=3)
        pool(g, WATER, 3)
        tx, ty = int(g.player.x // TILE), int(g.player.y // TILE)
        for dy in range(-3, 4):                         # hepsi sığ olsun: tek sıra
            for dx in range(-3, 4):
                if (dx, dy) != (0, 0):
                    g.world.set_tile(tx + dx, ty + dy, GRASS)
        self.assertEqual(L.depth_at(g.world, tx, ty), 1)
        for _ in range(20):
            g.update(1 / 30.0, 0, 0)
        self.assertEqual(g.player.breath, 100.0)               # dinçken sığ suda nefes azalmaz
        for _ in range(20):
            g.health.stamina = 0.0
            g.update(1 / 30.0, 0, 0)
        self.assertLess(g.player.breath, 100.0)                # yorgunken sığ suda da boğulabilirsin

    def test_sea_breath_bracelet(self):
        g = Game(seed=3)
        pool(g, DEEP, 3)
        g.equipment["wrist"] = ["sea_breath_bracelet", 1]
        for _ in range(60):
            g.update(1 / 30.0, 0, 0)
        self.assertEqual(g.player.breath, 100.0)

    def test_boost_accessories(self):
        g = Game(seed=4)
        p = g.player
        for iid, slot in (("life_heart_brooch", "brooch"), ("satiety_belt", "belt"), ("dew_necklace", "neck"),
                          ("wind_cape", "cape"), ("mana_ring", "ring1")):
            self.assertIn(iid, ITEMS)
            self.assertTrue(any(r["out"] == iid for r in g.recipes), iid)
        h0 = g.health.effects["hunger"]
        m0 = g.move_bonus() if hasattr(g, "move_bonus") else 0
        g.equipment["brooch"] = ["life_heart_brooch", 1]
        g.equipment["belt"] = ["satiety_belt", 1]
        g.equipment["neck"] = ["dew_necklace", 1]
        g.equipment["cape"] = ["wind_cape", 1]
        g.equipment["ring1"] = ["mana_ring", 1]
        g.apply_gear_maxes()
        g.update(1 / 30.0, 0, 0)
        self.assertEqual(p.max_health, 130.0)
        self.assertEqual(p.max_mana, 150.0)
        self.assertLess(g.health.effects["hunger"], h0)
        self.assertLess(g.health.effects["thirst"], 1.0)
        self.assertGreater(g.stat("move"), 0.1)

    def test_armor_durability_for_hud(self):
        from game.v1036 import armor_durability
        g = Game(seed=4)
        self.assertEqual(armor_durability(g), (0, 0))
        mx = ITEMS["iron_chest"]["durability"]
        g.equipment["chest"] = ["iron_chest", 1, mx // 2]
        cur, m = armor_durability(g)
        self.assertEqual(m, mx)
        self.assertEqual(cur, mx // 2)

    def test_cheats_only_at_world_creation(self):
        from game.modes import EDIT_KEYS, options_for_mode, CHEAT_KEYS
        for k in CHEAT_KEYS:
            self.assertNotIn(k, EDIT_KEYS)
            self.assertIn(k, options_for_mode("infinite"))
            self.assertNotIn(k, options_for_mode("brutal"))
            self.assertNotIn(k, options_for_mode("creative"))

    def test_fantasy_pack_and_theme_files(self):
        with open(os.path.join(ROOT, "ui", "sprites.py"), encoding="utf-8") as f:     # kivy olmadan (CI testleri)
            src = f.read()
        self.assertIn('("fantezi", "Fantezi")', src)               # TEXTURE_STYLES → UI_THEMES, COMBOS
        with open(os.path.join(ROOT, "ui", "v1037_palette.py"), encoding="utf-8") as f:   # v1.0.0.3.7: Peritick = 3.6 arayüzü
            self.assertIn('"peritick"', f.read())
        pk = os.path.join(ROOT, "assets", "packs", "fantezi")
        th = os.path.join(ROOT, "assets", "themes", "fantezi")
        self.assertTrue(os.path.isdir(pk))
        # v1.0.0.3.7: Fantezi paketinin eşya ikonları kaldırıldı; bütün paketler ortak 16x16 Icon Pack tarzını kullanır
        self.assertGreater(len([f for f in os.listdir(SPR) if f.startswith("icon_")]), 550)
        for nm in ("ui_panel", "ui_btn", "ui_btn_down", "ui_slot", "ui_slot_sel", "ui_pause_frame", "hud_health"):
            self.assertTrue(os.path.exists(os.path.join(th, nm + ".png")), nm)
        for nm in ("hud_armor_full", "hud_armor_half", "hud_armor_empty", "hud_breath", "hud_breath_empty"):
            self.assertTrue(os.path.exists(os.path.join(SPR, nm + ".png")), nm)
        snd = os.path.join(ROOT, "assets", "sounds")
        self.assertTrue(os.path.exists(os.path.join(snd, "ui_cozy_click.wav")))


class PackItems(unittest.TestCase):
    """Paketlerde olup oyunda olmayan nesneler: her birinin kaydı, ikonu, kaynağı ve işi."""

    def test_all_registered_with_icons_and_source(self):
        from game import v1036_packs as P
        from game.archaeology import SITES
        from game.map_markers import CAMP_LOOT
        g = Game(seed=11)
        made = set(r["out"] for r in g.recipes)
        hunt = set(i for t in P.HUNT_EXTRA.values() for i, _, _ in t)
        nat = set(i for t in P.NATURE_EXTRA.values() for i, _, _ in t)
        sea = set(i for t in P.SEA_LOOT.values() for i, _ in t)
        site = set(i for s in SITES.values() for i in s["loot"])
        camp = set(x[0] for x in CAMP_LOOT)
        for iid in list(P.PACK_ITEMS) + list(P.VALUABLES):
            self.assertIn(iid, ITEMS)
            # v1.0.0.3.7: eşya ikonları paketten ortak sprite'a taşındı (16x16 Icon Pack tarzı, her pakette aynı)
            self.assertTrue(os.path.exists(os.path.join(SPR, "icon_%s.png" % iid)), iid)
            self.assertTrue(iid in made | hunt | nat | sea | site | camp | {"chest_key"}, "kaynağı yok: " + iid)  # anahtar kilitlerken verilir

    def test_hunt_extra_and_knife(self):
        g = Game(seed=12)
        from game.entities import SPECS

        class A:
            kind, x, y, age = "bear", g.player.x, g.player.y, "adult"
        got = {}
        old = g.drop_items
        g.drop_items = lambda d, x, y: [got.__setitem__(k, got.get(k, 0) + n) for k, n in d.items()]
        for _ in range(40):
            g._loot_animal(A())
        g.drop_items = old
        self.assertGreater(got.get("bone", 0), 20)
        self.assertGreater(got.get("claw", 0), 10)
        self.assertIn("bear", SPECS)

    def test_telescope_grapple_watch_sack(self):
        g = Game(seed=13)
        p = g.player
        g.inventory.slots[0] = ["telescope", 1, 30]
        n0 = len(g.world.explored)
        self.assertTrue(g.use_slot(0))
        self.assertGreater(len(g.world.explored), n0)
        g.inventory.slots[1] = ["gold_sack", 1]
        c0 = g.inventory.count("coin")
        self.assertTrue(g.use_slot(1))
        self.assertGreaterEqual(g.inventory.count("coin") - c0, 15)
        g.inventory.slots[2] = ["pocket_watch", 1]
        self.assertTrue(g.use_slot(2))
        # kanca: önü boş açık alanda ileri çeker
        tx, ty = int(p.x // TILE), int(p.y // TILE)
        for dx in range(0, 9):
            for dy in (-1, 0, 1):
                g.world.set_tile(tx + dx, ty + dy, GRASS)
                o = g.world.obj_at(tx + dx, ty + dy)
                if o:
                    g.world.remove_object(o) if hasattr(g.world, "remove_object") else None
        p.x, p.y = (tx + .5) * TILE, (ty + .5) * TILE
        p.facing = (1, 0)
        g.inventory.slots[3] = ["grappling_hook", 1, 40]
        x0 = p.x
        g.use_slot(3)
        self.assertGreater(p.x - x0, TILE * 2)

    def test_foods_and_recipes(self):
        g = Game(seed=14)
        for rid in ("p36_cheese", "p36_cake", "p36_sushi", "p36_katana", "p36_backpack", "p36_telescope",
                    "p36_grapple", "p36_bone_arrow", "p36_first_aid", "p36_pearl_necklace"):
            self.assertIn(rid, g.recipe_by_id)
        self.assertEqual(ITEMS["full_canteen"]["returns"], "canteen")
        self.assertEqual(ITEMS["big_backpack"]["bag_slots"], 36)
        from game.v110 import arms as AR
        self.assertIn("bone_arrow", AR.AMMO_FAMILIES["arrow"])

    def test_fantasy_fx_frames(self):
        for k in ("magic", "heal", "slash", "fire", "splash", "explosion", "dust"):
            for i in range(6):
                self.assertTrue(os.path.exists(os.path.join(ROOT, "assets", "packs", "fantezi", "fxa_%s_%d.png" % (k, i))))
        for i in range(6):
            self.assertTrue(os.path.exists(os.path.join(SPR, "fxa_wings_%d.png" % i)))

    def test_padlock_and_key(self):
        g = Game(seed=15)
        p = g.player
        tx, ty = g.front_tile()
        g.inventory.slots[0] = ["chest", 1]
        g.hotbar_index = 0
        g.world.set_tile(tx, ty, GRASS)
        o = g.world.obj_at(tx, ty)
        if o:
            g.world.remove_object(o)
        self.assertTrue(g.place_selected() if hasattr(g, "place_selected") else g.try_place())
        chest = g.world.obj_at(tx, ty)
        self.assertEqual(chest["kind"], "chest")
        g.inventory.slots[1] = ["padlock", 1]
        self.assertTrue(g.use_slot(1))
        self.assertTrue(chest.get("lock"))
        self.assertEqual(g.inventory.count("chest_key"), 1)
        g.inventory.remove("chest_key", 1)
        g._interact_object(chest)
        self.assertIsNone(g.open_chest)
        g.give({"chest_key": 1})
        g._interact_object(chest)
        self.assertIs(g.open_chest, chest)
        self.assertIn("lock", g.world.to_save()["placed"][-1])


class MapLayout(unittest.TestCase):
    """Harita penceresinin kalıcı düzeni: bölgeler tasarım alanının içinde ve birbiriyle çakışmıyor."""

    def test_regions(self):
        import ast                                   # pencere açmadan: sınıf sabitleri kaynaktan okunur
        src = ast.parse(open(os.path.join(ROOT, "ui", "panels2.py"), encoding="utf-8").read())
        cls = next(n for n in src.body if isinstance(n, ast.ClassDef) and n.name == "MapPanel")
        consts = {}
        for n in cls.body:
            if isinstance(n, ast.Assign):
                for t in n.targets:
                    if isinstance(t, ast.Name):
                        try:
                            consts[t.id] = ast.literal_eval(n.value)
                        except ValueError:
                            pass
                    elif isinstance(t, ast.Tuple):
                        for e, v in zip(t.elts, n.value.elts):
                            consts[e.id] = ast.literal_eval(v)
        M = type("M", (), consts)
        regs = [M.R_VIEW, M.R_SIDE, M.R_BOTTOM]
        for x, y, w, h in regs:
            self.assertTrue(0 <= x and x + w <= M.DW and 70 <= y and y + h <= M.DH - 20, (x, y, w, h))
        for i, a in enumerate(regs):
            for b in regs[i + 1:]:
                self.assertFalse(a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and
                                 b[1] < a[1] + a[3], (a, b))
        # işaret listesi yan sütuna sığar
        self.assertLessEqual(M.R_SIDE[1] + 220 + len(M.LEGEND) * 29, M.R_SIDE[1] + M.R_SIDE[3])
        for ic, _, _ in M.LEGEND:
            self.assertTrue(os.path.exists(os.path.join(SPR, "ui_ic_%s.png" % ic)), ic)
        for ic in M.KIND_ICONS.values():
            self.assertTrue(os.path.exists(os.path.join(SPR, "ui_ic_%s.png" % ic)), ic)


class ScreenButtons(unittest.TestCase):
    """v1.0.0.3.6: tek eylem düğmesi; asa eldeyken 1. hızlı yuvadaki büyü; kalkan kendiliğinden savunur."""

    def test_passive_shield(self):
        g = Game(seed=32)
        plain = g.mitigate_damage(20.0, "Kurt saldırısı")
        g.equipment["offhand"] = ["wood_shield", 1, 80]
        blocked = g.mitigate_damage(20.0, "Kurt saldırısı")
        self.assertLess(blocked, plain)
        self.assertFalse(g.blocking)                              # yürüme yavaşlamaz, düğme gerekmez

class Staffs(unittest.TestCase):
    """Her büyüye bir asa, 8 Usta Asa, Asa Tezgâhı."""

    def test_items_and_recipes(self):
        from game.v110 import spells as SP
        g = Game(seed=21)
        for sid in SP.SPELLS:
            self.assertIn("staff_" + sid, ITEMS)
            r = g.recipe_by_id["stf_" + sid]
            self.assertEqual(r["station"], "staff_bench")
            self.assertTrue(os.path.exists(os.path.join(SPR, "icon_staff_%s.png" % sid)))
        for sc in SP.SCHOOLS:
            from game.v1036_staffs import MASTER_RECIPE
            self.assertEqual(g.recipe_by_id[MASTER_RECIPE.get(sc, "stf_master_" + sc)]["station"], "staff_bench")
        self.assertIn("staff_bench", ITEMS)
        self.assertTrue(os.path.exists(os.path.join(SPR, "staff_bench.png")))

    def test_unlock_by_learning(self):
        from game.v110 import spells as SP
        g = Game(seed=22)
        self.assertEqual(g.craft_status("stf_fireball"), "locked")
        g.spellbook["known"]["fireball"] = 0.0
        self.assertNotEqual(g.craft_status("stf_fireball"), "locked")
        self.assertEqual(g.craft_status("stf_master_fire"), "locked")
        for sid in SP.spells_of("fire"):
            g.spellbook["known"][sid] = 0.0
        self.assertNotEqual(g.craft_status("stf_master_fire"), "locked")

    def test_cast_and_master_choice(self):
        g = Game(seed=23)
        p = g.player
        p.mana = p.max_mana
        g.inventory.slots[0] = ["staff_fireball", 1, 100]
        g.hotbar_index = 0
        m0 = p.mana
        self.assertTrue(g.try_weapon_attack())
        self.assertLess(p.mana, m0)
        g.inventory.slots[1] = ["master_staff_fire", 1, 400]
        self.assertFalse(g.set_master_spell(1, "fire_ring"))          # tezgâh yok
        g.world.place("staff_bench", int(p.x // TILE) + 1, int(p.y // TILE))
        self.assertTrue(g.set_master_spell(1, "fire_ring"))
        self.assertFalse(g.set_master_spell(1, "ice_bolt"))           # başka okul olmaz
        from game.v1036_staffs import staff_spell
        self.assertEqual(staff_spell(g.inventory.slots[1]), "fire_ring")
        g2 = Game.from_save(g.to_save())
        self.assertEqual(staff_spell(g2.inventory.slots[1]), "fire_ring")




class ColoredFluids(unittest.TestCase):
    """v1.0.0.3.6: renkli sıvılar ve gazlar; etkiler yalnız içindeyken."""

    def _pool(self, g, tile):
        from game.biomes import GRASS
        p = g.player
        tx, ty = int(p.x // TILE), int(p.y // TILE)
        for yy in range(ty - 4, ty + 5):
            for xx in range(tx - 4, tx + 5):
                g.world.set_tile(xx, yy, tile if (xx - tx) ** 2 + (yy - ty) ** 2 < 12 else GRASS)

    def _gas(self, g, kind):
        from game import v1036_fluids as F
        p = g.player
        g.world.__dict__["_gas_cells"] = {}
        key = (int(p.x // TILE) // F.GAS_CELL, int(p.y // TILE) // F.GAS_CELL)
        g.world._gas_cells[key] = (p.x, p.y, 3 * TILE, kind)

    def test_pools(self):
        from game.biomes import MANA_POOL, ENERGY_POOL, SATIETY_POOL, SHADOW_POOL, GRASS
        g = Game(seed=41)
        p = g.player
        self._pool(g, MANA_POOL)
        p.mana = 10
        for _ in range(20):
            g.update(0.05)
        self.assertGreater(p.max_mana, 100)                       # geçici ekstra mana
        self.assertGreater(p.mana, 30)
        self._pool(g, GRASS)
        g.update(0.05)
        self.assertLessEqual(p.mana, p.max_mana)
        self._pool(g, ENERGY_POOL)
        g.health.stamina = 20
        for _ in range(10):
            g.update(0.1)
        self.assertGreater(g.health.stamina, 25)
        self._pool(g, SATIETY_POOL)
        p.hunger = 40
        for _ in range(10):
            g.update(0.1)
        self.assertGreater(p.hunger, 40)
        self._pool(g, SHADOW_POOL)
        g.update(0.05)
        self.assertTrue(g.player_hidden())

    def test_gases(self):
        g = Game(seed=42)
        p = g.player
        for kind, attr in (("thirst_gas", "thirst"), ("appetite_gas", "hunger")):
            self._gas(g, kind)
            v0 = getattr(p, attr)
            for _ in range(10):
                g.update(0.1)
            self.assertLess(getattr(p, attr), v0, kind)
        self._gas(g, "bleed_gas")                                  # kanama: can yenilenmez
        p.health = p.max_health * 0.5
        g.update(0.1)
        h0 = p.health
        p.health += 5                                           # iyileşme denemesi (ör. bandaj)
        for _ in range(5):
            g.update(0.1)
        self.assertLessEqual(p.health, h0 + 0.01)
        self._gas(g, "fatigue_gas")
        g.health.stamina = 80
        for _ in range(10):
            g.update(0.1)
        self.assertLess(g.health.stamina, 80)
        self._gas(g, "mana_gas")
        p.mana = 50
        for _ in range(10):
            g.update(0.1)
        self.assertLess(p.mana, 50)
        self._gas(g, "shadow_gas")
        g.update(0.05)
        self.assertGreater(g.shadow_blind, 0)
        self.assertGreaterEqual(g.darkness(), 0.86)

    def test_generation_rare_and_matching(self):
        from game import v1036_fluids as F
        g = Game(seed=77)
        zs = F.gas_zones(g.world, -300 * TILE, -300 * TILE, 300 * TILE, 300 * TILE)
        for zx, zy, r, kind in zs:
            b = g.world.biome_at(int(zx // TILE), int(zy // TILE))
            self.assertIn(kind, F.SURFACE_GASES.get(b, ()), b)
