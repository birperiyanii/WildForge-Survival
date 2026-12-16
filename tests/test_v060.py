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
        self.assertGreaterEqual(g.inventory.count("wood"), 5)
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


if __name__ == "__main__":
    unittest.main()
