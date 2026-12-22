"""v0.6.0: beş modun kuralları, dünya ayarlarının üretime etkisi, başlangıç biyomu, seed paylaşımı,
modlar arası veri güvenliği, Acımasız koşu arşivi, Kıyamet dünyası."""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from game.biomes import BIOMES
from game.game_state import Game, parse_seed
from game.modes import (MODES, rules_for, options_for_mode, start_biome_pool, share_code, parse_share_code,
                        mode_change_allowed, validate_save, START_MAX_DANGER, V060)
from game.world import World


class ModeRules(unittest.TestCase):
    def test_five_modes_selectable_and_start(self):
        for m in ("infinite", "brutal", "peaceful", "apocalypse", "creative"):
            g = Game(seed=11, mode=m)
            self.assertEqual(g.mode, m)
            g.update(0.1)

    def test_brutal_identity(self):
        r = rules_for("brutal", {"difficulty": "easy", "hostile_opt": "off"})
        self.assertTrue(r["permadeath"])                      # hiçbir ayar kalıcı ölümü kaldıramaz
        self.assertGreater(rules_for("brutal")["hunger"], rules_for("infinite")["hunger"])
        self.assertGreater(rules_for("brutal")["enemy_dmg"], rules_for("infinite")["enemy_dmg"])

    def test_peaceful_and_creative(self):
        self.assertFalse(rules_for("peaceful", {"hostile_opt": "on"})["hostile"])
        r = rules_for("creative")
        self.assertTrue(r["creative"])
        self.assertFalse(r["needs"])

    def test_infinite_respawn_keeps_world(self):
        g = Game(seed=12, mode="infinite")
        g.inventory.add("wood", 5)
        g.player.health = 0
        g._die()
        self.assertFalse(g.game_over)
        self.assertTrue(g.respawn() is not False)
        # v1.0.0.3.5: dünya korunur, eşyalar ölüm yerinde yerde bekler (Envanteri koru hilesi kapalı)
        self.assertGreaterEqual(sum(d["n"] for d in g.world.drops if d["item"] == "wood"), 5)
        self.assertGreater(g.player.invuln, 0)              # kısa süreli hasar bağışıklığı

    def test_brutal_death_ends_run(self):
        g = Game(seed=13, mode="brutal")
        g._die()
        self.assertTrue(g.game_over)
        self.assertFalse(g.respawn())

    def test_options_hidden_per_mode(self):
        self.assertNotIn("difficulty", options_for_mode("creative"))
        self.assertNotIn("hostile_opt", options_for_mode("peaceful"))
        self.assertIn("only_biome", options_for_mode("custom"))
        self.assertNotIn("only_biome", options_for_mode("infinite"))


class WorldSettings(unittest.TestCase):
    def test_rare_biomes_affect_generation(self):
        def special_share(opt):
            w = World(4242, opts={"rare_biomes": opt})
            n = s = 0
            for x in range(-1600, 1600, 64):
                for y in range(-1600, 1600, 64):
                    n += 1
                    s += bool(BIOMES[w.planned_biome_at(x, y)].get("special"))
            return s / n
        self.assertGreater(special_share("high"), special_share("low"))

    def test_structures_affect_villages(self):
        from game.villages import village_at
        def count(opt):
            w = World(99, opts={"structures": opt})
            return sum(1 for vx in range(-12, 12) for vy in range(-12, 12) if village_at(w, vx, vy))
        self.assertGreater(count("high"), count("low"))

    def test_rules_from_options(self):
        r = rules_for("infinite", {"creatures": "high", "weather_freq": "low", "seasons": "off", "day_cycle": "off",
                                   "time_speed": "fast", "bosses": "off", "temp_effects": "harsh",
                                   "hazards": "mild", "boss_diff": "hard"})
        self.assertGreater(r["creature_mult"], 1)
        self.assertLess(r["weather_mult"], 1)
        self.assertFalse(r["seasons"])
        self.assertFalse(r["day_cycle"])
        self.assertGreater(r["time_speed"], 1)
        self.assertFalse(r["bosses"])
        self.assertGreater(r["temp_mult"], 1)
        self.assertLess(r["hazard_mult"], 1)
        self.assertGreater(r["boss_mult"], 1)

    def test_day_cycle_and_time_speed(self):
        g = Game(seed=14, mode="infinite", options={"day_cycle": "off"})
        g.time = 0.95
        self.assertFalse(g.is_night())
        self.assertEqual(g.darkness(), 0.0)
        a = Game(seed=15, mode="infinite", options={"time_speed": "fast"})
        b = Game(seed=15, mode="infinite")
        t0a, t0b = a.time, b.time
        a.update(0.1)
        b.update(0.1)
        self.assertGreater(a.time - t0a, b.time - t0b)

    def test_seasons_off(self):
        g = Game(seed=16, mode="infinite", options={"seasons": "off"})
        g.day = 40
        self.assertEqual(g.season, "spring")

    def test_bosses_off(self):
        g = Game(seed=17, mode="infinite", options={"bosses": "off"})
        self.assertFalse(g.try_summon({"kind": "golem_altar", "tx": 0, "ty": 0}))


class StartBiome(unittest.TestCase):
    def test_multi_pick_one(self):
        pool = ["desert", "meadow", "savanna"]
        g = Game(seed=21, mode="infinite", options={"start_biomes": pool})
        self.assertIn(g.surface.start_biome, pool)
        tx, ty = g.surface.spawn_tile
        self.assertEqual(g.surface.planned_biome_at(tx, ty), g.surface.start_biome)
        self.assertEqual(start_biome_pool({"start_biomes": []}), None)

    def test_unsafe_biomes_not_offered(self):
        opts = dict((k, o) for k, _, o, _ in V060)["start_biomes"]
        for b, _ in opts[1:]:
            self.assertLessEqual(BIOMES[b].get("danger", 1), START_MAX_DANGER)

    def test_save_has_start_info(self):
        g = Game(seed=22, mode="peaceful", options={"start_biomes": ["meadow"]})
        d = g.to_save() if hasattr(g, "to_save") else g.save_data()
        self.assertEqual(d["start_biome"], "meadow")
        self.assertEqual(len(d["start_tile"]), 2)
        self.assertIn("worldgen_version", d)


class SeedAndSafety(unittest.TestCase):
    def test_seed_parse(self):
        self.assertEqual(parse_seed("12345"), 12345)
        self.assertLess(parse_seed("9" * 80), 2 ** 31)
        self.assertEqual(parse_seed("abc"), parse_seed("abc"))
        a, b = World(777), World(777)
        self.assertEqual([a.gen_tile(x, 3) for x in range(-50, 50)], [b.gen_tile(x, 3) for x in range(-50, 50)])

    def test_share_code_roundtrip(self):
        c = share_code(4321, "peaceful", {"rare_biomes": "high", "start_biomes": ["desert", "volcanic"], "x": 1})
        seed, mode, opts = parse_share_code(c)
        self.assertEqual((seed, mode), (4321, "peaceful"))
        self.assertEqual(opts, {"rare_biomes": "high", "start_biomes": ["desert"]})
        self.assertIsNone(parse_share_code("WF-bozuk"))

    def test_mode_change_rules(self):
        self.assertFalse(mode_change_allowed("brutal", "infinite")[0])
        self.assertFalse(mode_change_allowed("infinite", "brutal")[0])
        self.assertFalse(mode_change_allowed("creative", "infinite")[0])
        self.assertFalse(mode_change_allowed("apocalypse", "peaceful")[0])
        self.assertTrue(mode_change_allowed("infinite", "peaceful")[0])
        self.assertTrue(mode_change_allowed("peaceful", "creative")[0])

    def test_validate_save(self):
        self.assertTrue(validate_save({"mode": "infinite"})[0])
        self.assertFalse(validate_save({"mode": "hile"})[0])
        self.assertFalse(validate_save("bozuk")[0])

    def test_store_blocks_mode_change_and_archives(self):
        from game.worlds import WorldStore
        from game.save import write_save
        d = tempfile.mkdtemp()
        st = WorldStore(d)
        write_save(st.path("w1"), Game(seed=1, mode="brutal").to_save())
        st.update("w1", mode="infinite")
        self.assertEqual(st.load("w1")["mode"], "brutal")
        st.archive_run({"name": "A", "days": 5})
        st.archive_run({"name": "B", "days": 9})
        self.assertEqual([r["name"] for r in st.runs()], ["B", "A"])


class Apocalypse(unittest.TestCase):
    def test_zones_and_decay(self):
        g = Game(seed=31, mode="apocalypse")
        w = g.world
        self.assertTrue(w.apocalypse)
        zones = {w.zone_at(x, y) for x in range(-500, 500, 10) for y in range(-500, 500, 10)}
        self.assertEqual(zones, {0, 1, 2})
        sx, sy = w.spawn_tile
        self.assertEqual(w.zone_at(sx, sy), 0)                 # başlangıç güvenli
        self.assertFalse(Game(seed=31, mode="infinite").world.apocalypse)

    def test_abandoned_village(self):
        from game.villages import village_at
        g = Game(seed=32, mode="apocalypse")
        v = None
        for vx in range(-6, 7):
            for vy in range(-6, 7):
                v = village_at(g.world, vx, vy)
                if v:
                    break
            if v:
                break
        self.assertIsNotNone(v)
        g._discover(v)
        st = g.vstates[v["vid"]]
        self.assertTrue(st.get("abandoned"))
        self.assertEqual(st["npcs"], [])


class Creative(unittest.TestCase):
    """v0.6.0 Yaratıcı Mod: envanter, araçlar, geri al/yinele, zaman, hava, canlı/NPC, uçuş, kayıt."""

    def setUp(self):
        self.g = Game(seed=5, mode="creative")
        p = self.g.player
        self.tx, self.ty = int(p.x // 32) + 5, int(p.y // 32) + 3

    def test_inventory_categories_from_data(self):
        from game import creative as CR
        from game.items import ITEMS
        cats = {c for c, _ in CR.CATEGORIES}
        for need in ("blocks", "build", "furniture", "tools", "weapons", "armor", "resources", "minerals",
                     "plants", "farm", "food", "potions", "vehicles", "special", "creatures", "mounts", "npcs",
                     "nature", "structures"):
            self.assertIn(need, cats)
        listed = {e[0][5:] for c in cats for e in CR.entries(c) if e[0].startswith("item:")}
        real = {i for i in ITEMS if not i.startswith("any_")}
        self.assertEqual(listed, real)                       # her eşya otomatik olarak bir kategoride
        self.assertTrue(CR.entries("", "kılıç"))             # arama bütün kategorilerde
        self.assertTrue(self.g.creative_take("item:" + sorted(real)[0]))

    def test_creative_only(self):
        g = Game(seed=5, mode="infinite")
        self.assertFalse(g.creative_take("item:stone"))
        g.creative_set_tool("fill")
        self.assertFalse(g.creative_apply(1, 1))

    def test_fill_undo_redo_and_limit(self):
        from game import creative as CR
        g, tx, ty = self.g, self.tx, self.ty
        before = g.world.tile_at(tx, ty)
        g.creative_set_tool("fill", radius=2, paint=8)
        self.assertTrue(g.creative_apply(tx, ty))
        self.assertEqual(g.world.tile_at(tx, ty), 8)
        g.creative_undo()
        self.assertEqual(g.world.tile_at(tx, ty), before)
        g.creative_redo()
        self.assertEqual(g.world.tile_at(tx, ty), 8)
        g.creative_set_tool("fill", radius=0)
        for i in range(CR.HISTORY_LIMIT + 10):
            g.creative_set_tool("fill", paint=8 if i % 2 else 3)
            g.creative_apply(tx + 20, ty)
        self.assertLessEqual(len(g._cr()["undo"]), CR.HISTORY_LIMIT)

    def test_terrain_water_biome_tools(self):
        from game.biomes import WATER
        g, tx, ty = self.g, self.tx, self.ty
        g.creative_set_tool("water_add", radius=1)
        g.creative_apply(tx, ty)
        self.assertEqual(g.world.tile_at(tx, ty), WATER)
        g.creative_set_tool("water_del", radius=1)
        g.creative_apply(tx, ty)
        self.assertNotEqual(g.world.tile_at(tx, ty), WATER)
        g.creative_set_tool("biome", radius=1, biome="desert")
        g.creative_apply(tx, ty)
        self.assertEqual(g.world.biome_at(tx, ty), "desert")
        from game import creative_ext as CX            # v0.6.0 PDF: gerçek yükseklik seviyeleri
        g.creative_set_tool("raise", radius=0)
        l0 = CX.level_at(g, tx + 3, ty)
        g.creative_apply(tx + 3, ty)
        self.assertGreater(CX.level_at(g, tx + 3, ty), l0)

    def test_clear_confirm_and_plant(self):
        g, tx, ty = self.g, self.tx, self.ty
        g.creative_set_tool("plant", radius=2, plant="tree")
        g.creative_apply(tx, ty)
        g.creative_set_tool("clear", radius=5)
        self.assertEqual(g.creative_apply(tx, ty), "confirm")
        self.assertTrue(g.creative_apply(tx, ty, confirm=True))
        self.assertIsNone(g.world.obj_at(tx, ty))

    def test_prefab_move_copy_delete(self):
        g, tx, ty = self.g, self.tx, self.ty
        g.creative_take("prefab:0")
        self.assertTrue(g.creative_apply(tx, ty))
        self.assertEqual(g.world.obj_at(tx, ty)["kind"], "v_house")
        g.creative_set_tool("delete")
        g.creative_apply(tx - 1, ty + 1)                     # ayak izinin herhangi bir karosu bütün yapıyı siler
        self.assertIsNone(g.world.obj_at(tx, ty))
        g.creative_undo()
        self.assertEqual(g.world.obj_at(tx, ty)["kind"], "v_house")
        g.creative_set_tool("plant", radius=0, plant="rock")
        g.creative_apply(tx + 8, ty)
        g.creative_set_tool("copy")
        self.assertEqual(g.creative_apply(tx + 8, ty), "picked")
        self.assertTrue(g.creative_apply(tx + 9, ty))
        self.assertEqual(g.world.obj_at(tx + 9, ty)["kind"], "rock")
        self.assertIsNotNone(g.world.obj_at(tx + 8, ty))
        g.creative_set_tool("move")
        g.creative_apply(tx + 9, ty)
        g.creative_apply(tx + 10, ty)
        self.assertIsNone(g.world.obj_at(tx + 9, ty))
        self.assertEqual(g.world.obj_at(tx + 10, ty)["kind"], "rock")

    def test_time_weather_fly(self):
        g = self.g
        g.creative_set_time("night")
        self.assertTrue(g.is_night())
        g.creative_set_time("freeze")
        t = g.time
        for _ in range(20):
            g.update(0.1, 0, 0)
        self.assertEqual(g.time, t)
        g.creative_set_time("normal")
        for w in ("", "cloudy", "rain", "storm", "fog", "snow", "sandstorm"):
            self.assertTrue(g.creative_set_weather(w))
            self.assertEqual(g.weather_id(), w or None)
        self.assertFalse(g.creative_set_weather("bogus"))
        g.creative_set_weather("rain")
        g.time = 0.95
        g.update(0.1, 0, 0)
        self.assertGreater(g.health.rain, 0)
        g.creative_set_weather("")
        g.update(0.1, 0, 0)
        self.assertEqual(g.health.rain, 0)
        self.assertTrue(g.creative_toggle_fly())
        x0 = g.player.x
        for _ in range(40):
            g.update(0.05, 1.0, 0.0)
        self.assertGreater(g.player.x - x0, 32 * 8)

    def test_creatures_and_npcs(self):
        g, tx, ty = self.g, self.tx, self.ty
        n0 = len(g.animals.animals)
        g.creative_take("creature:horse")
        g.creative_apply(tx, ty)
        self.assertEqual(len(g.animals.animals), n0 + 1)
        a = g.animals.animals[-1]
        self.assertTrue(g.creative_tame(a))
        self.assertTrue(a.pet)
        g.creative_move_entity(a, g.player.x, g.player.y)
        self.assertEqual(a.x, g.player.x)
        g.creative_take("npc:farmer")
        g.creative_apply(tx + 2, ty)
        self.assertEqual(sum(1 for n in g.npcs.values() if n.d.get("creative")), 1)
        npc = [n for n in g.npcs.values() if n.d.get("creative")][0]
        self.assertTrue(g.creative_set_profession(npc, "merchant"))
        self.assertEqual(npc.prof, "merchant")
        g.creative_undo()                                    # NPC yerleştirme geri alınır
        self.assertNotIn(npc.id, g.npcs)
        self.assertTrue(g.creative_remove_creature(a))

    def test_save_load_keeps_edits(self):
        g, tx, ty = self.g, self.tx, self.ty
        g.creative_set_tool("biome", radius=0, biome="desert")
        g.creative_apply(tx, ty)
        g.creative_set_weather("snow")
        g.creative_set_time("freeze")
        g.creative_toggle_fly()
        d = g.to_save()
        self.assertIn("creative_edits", d)
        g2 = Game.from_save(d)
        self.assertEqual(g2.world.biome_at(tx, ty), "desert")
        self.assertEqual(g2.weather_id(), "snow")
        self.assertTrue(g2.time_frozen and g2.fly)


if __name__ == "__main__":
    unittest.main()
