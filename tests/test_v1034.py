"""v1.0.0.3.4 isteklerinin birim testleri (oyun mantığı; arayüz testleri tools/uitest.py içinde)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from game.game_state import Game  # noqa: E402
from game.equipment import EQUIP_SLOTS, SLOT_NAMES  # noqa: E402
from game.items import ITEMS  # noqa: E402


class Equipment(unittest.TestCase):
    def test_9x2_with_sleeping_bag(self):
        self.assertEqual(len(EQUIP_SLOTS), 25)          # v1.0.0.3.8: ayrı 5x5 Ekipman penceresi (18 + 7 yedek)
        self.assertIn("sleepbag", EQUIP_SLOTS)
        self.assertNotIn("spare2", EQUIP_SLOTS)
        self.assertNotIn("spare3", EQUIP_SLOTS)
        self.assertIn("sleepbag", SLOT_NAMES)

    def test_sleeping_bag_equips_to_its_slot(self):
        g = Game(seed=5)
        g.inventory.add("sleeping_bag", 1)
        i = [k for k, s in enumerate(g.inventory.slots) if s and s[0] == "sleeping_bag"][0]
        self.assertTrue(g.equip(i))
        self.assertEqual(g.equipment["sleepbag"][0], "sleeping_bag")

    def test_old_spare_slots_move_to_inventory(self):
        g = Game(seed=5)
        g._init_combat({"equipment": {"spare2": ["leather_belt", 1], "spare3": ["copper_brooch", 1]}})
        self.assertEqual(g.inventory.count("leather_belt"), 1)
        self.assertEqual(g.inventory.count("copper_brooch"), 1)
        self.assertNotIn("spare2", g.equipment)

    def test_every_visible_item_has_base_icon(self):
        root = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "sprites")
        have = {f[5:-4] for f in os.listdir(root) if f.startswith("icon_")}
        missing = [k for k, v in ITEMS.items() if not v.get("hidden") and ":" not in k and k not in have]
        self.assertEqual(missing, [])


class SaveRegression(unittest.TestCase):
    def test_fishing_pressure_saves_and_loads(self):
        g = Game(seed=7)
        g.animals.hunted[("w", 3, 4)] = 2.0
        g.animals.hunted[(1, 2)] = 1.5
        data = g.to_save()
        g2 = Game.from_save(data)
        self.assertEqual(g2.animals.hunted.get(("w", 3, 4)), 2.0)
        self.assertEqual(g2.animals.hunted.get((1, 2)), 1.5)
        g2.animals.eco_daily() if hasattr(g2.animals, "eco_daily") else None


class Audio(unittest.TestCase):
    def test_channels(self):
        from game.audio_map import volume_for, channel_of, caption_of
        s = {"volume": 0.5, "sound_on": True, "vol_blocks": 0.5, "vol_sfx": 0.8, "vol_weather": 0.0}
        self.assertEqual(channel_of("chop"), "blocks")
        self.assertAlmostEqual(volume_for(s, "chop"), 0.5 * 0.5 * 0.8)
        self.assertEqual(volume_for(s, "rain"), 0.0)
        self.assertEqual(volume_for(dict(s, sound_on=False), "chop"), 0.0)
        self.assertTrue(caption_of("chop"))
        self.assertEqual(channel_of("voice_deep_0"), "players")


class Tutorial(unittest.TestCase):
    def test_steps_advance(self):
        g = Game(seed=9)
        t = g.tutorial
        self.assertEqual(t.step, 0)
        t.update(g)
        g.player.x += 32 * 5
        self.assertTrue(t.update(g))
        g.inventory.add("wood", 5)
        self.assertTrue(t.update(g))
        t.flag("bag")
        self.assertTrue(t.update(g))
        g2 = Game.from_save(g.to_save())
        self.assertEqual(g2.tutorial.step, 3)


class ModKinds(unittest.TestCase):
    def _mod(self, **kw):
        base = {"id": "test.mod", "name": "Test", "version": "1.0", "game_api": 1, "description": "deneme"}
        base.update(kw)
        return base

    def test_creature_and_behavior(self):
        from game.mods import validate_manifest
        from game.entities import SPECS
        m = validate_manifest(self._mod(kind="creature", creatures=[
            {"id": "big_wolf", "name": "Dev Kurt", "base": "wolf", "biomes": ["green_forest"], "hp": 2.0}]))
        b = validate_manifest(self._mod(id="test.beh", kind="behavior", behavior={"aggro": 0.5, "passive": True}))
        g = Game(seed=11, mods={m["id"]: m, b["id"]: b})
        key = "test.mod:big_wolf"
        self.assertIn(key, SPECS)
        self.assertEqual(SPECS[key]["hp"], SPECS["wolf"]["hp"] * 2)
        self.assertIn((key, 1.0), g.mod_fauna["green_forest"])
        self.assertTrue(g.mod_behavior["passive"])
        self.assertEqual(g.mod_behavior["aggro"], 0.5)
        g2 = Game.from_save(g.to_save())
        self.assertIn("green_forest", g2.mod_fauna)

    def test_texture_and_npc_validation(self):
        from game.mods import validate_manifest, ModError
        asset = {"path": "a.png", "sha256": "0" * 64}
        m = validate_manifest(self._mod(kind="texture", assets=[asset], textures=[{"sprite": "tree", "path": "a.png"}]))
        self.assertEqual(m["textures"][0]["sprite"], "tree")
        with self.assertRaises(ModError):
            validate_manifest(self._mod(kind="ui", assets=[asset], textures=[{"sprite": "tree", "path": "a.png"}]))
        n = validate_manifest(self._mod(kind="npc", npcs=[{"name": "Ali", "prof": "farmer"}]))
        self.assertEqual(n["npcs"][0]["name"], "Ali")
        with self.assertRaises(ModError):
            validate_manifest(self._mod(kind="npc", npcs=[{"name": "X", "prof": "nope"}]))


class I18n(unittest.TestCase):
    def test_translate(self):
        from ui.i18n import t, set_lang
        set_lang("en")
        self.assertEqual(t("Ayarlar"), "Settings")
        self.assertEqual(t("bilinmeyen"), "bilinmeyen")
        set_lang("tr")
        self.assertEqual(t("Ayarlar"), "Ayarlar")


class Stage4to9(unittest.TestCase):
    """v1.0.0.3.4 aşama 4-9 oyun mantığı."""

    def g(self, mode="infinite", **opts):
        return Game(seed=4242, mode=mode, options=opts)

    def test_broken_tool_is_removed(self):
        g = self.g()
        g.inventory.slots[0] = ["axe", 1, 1]
        g.hotbar_index = 0
        g._wear(0)
        self.assertIsNone(g.inventory.slots[0])

    def test_pickaxe_tiers(self):
        from game.ores import ORES
        self.assertEqual(ORES["copper_ore"]["tier"], 1)
        self.assertEqual(ORES["iron_ore"]["tier"], 2)
        self.assertEqual(ORES["diamond"]["tier"], 3)
        g = self.g()
        g.inventory.slots[0] = ["pickaxe", 1, 50]
        g.hotbar_index = 0
        self.assertEqual(g.pickaxe_tier(), 1)
        g.inventory.slots[0] = ["steel_pickaxe", 1, 50]
        self.assertEqual(g.pickaxe_tier(), 3)

    def test_hand_craft_fast_and_batch(self):
        from game.recipes import MAX_QUEUE
        g = self.g()
        hand = next(r for r in g.recipes if not r["station"] and r.get("time", 1) > 1.5)
        self.assertLessEqual(g.craft_time(hand), 1.5)
        self.assertGreaterEqual(MAX_QUEUE, 10)

    def test_wall_side_names(self):
        g = self.g()
        self.assertEqual(g.wall_side_name("s"), "Güney kenarı")
        self.assertEqual(g.wall_side_name("xne"), "Köşe direği")
        self.assertNotIn("?", g.wall_side_name("nw"))

    def test_floor_clears_plants(self):
        g = self.g()
        w = g.world
        p = g.player
        tx, ty = int(p.x // 32) + 2, int(p.y // 32) + 2
        o = w.obj_at(tx, ty)
        if o is not None:
            w.remove_object(o)
        w.place("chair", tx, ty)          # yapı korunur
        w.place("wood_floor", tx, ty)
        self.assertIsNotNone(w.obj_at(tx, ty))

    def test_world_rules(self):
        from game.modes import rules_for, options_for_mode, mode_change_policy
        r = rules_for("infinite", {"mob_loot": "off", "keep_inventory": "off", "tnt": "off"})
        self.assertFalse(r["mob_loot"])
        self.assertFalse(r["keep_inventory"])
        self.assertFalse(r["tnt"])
        self.assertFalse(rules_for("brutal", {"keep_inventory": "on"})["keep_inventory"])
        self.assertEqual(options_for_mode("brutal", "cheats"), [])
        self.assertIn("fire_spread", options_for_mode("infinite", "game"))
        self.assertEqual(mode_change_policy("creative", "brutal")[0], "deny")

    def test_keep_inventory_off_drops_items(self):
        g = self.g(keep_inventory="off")
        g.inventory.add("wood", 5)
        n0 = len(g.world.drops)
        g._die()
        self.assertEqual(g.inventory.count("wood"), 0)
        self.assertGreater(len(g.world.drops), n0)

    def test_tnt(self):
        g = self.g()
        w = g.world
        p = g.player
        tx, ty = int(p.x // 32) + 5, int(p.y // 32)
        for dx in (-1, 0, 1, 2):
            o = w.obj_at(tx + dx, ty)
            if o is not None:
                w.remove_object(o)
        t = w.place("tnt", tx, ty)
        w.place("chair", tx + 1, ty)
        g.ignite_tnt(t)
        for _ in range(40):
            g.update_tnt(0.1)
        self.assertIsNone(w.obj_at(tx, ty))
        self.assertIsNone(w.obj_at(tx + 1, ty))
        g2 = self.g(tnt="off")
        w2 = g2.world
        for dx in (-1, 0, 1, 2):
            o = w2.obj_at(tx + dx, ty)
            if o is not None:
                w2.remove_object(o)
        t2 = w2.place("tnt", tx, ty)
        w2.place("chair", tx + 1, ty)
        g2.ignite_tnt(t2)
        for _ in range(40):
            g2.update_tnt(0.1)
        self.assertIsNotNone(w2.obj_at(tx + 1, ty))

    def test_ghost(self):
        g = self.g(mode="brutal")
        g._die()
        g.become_ghost()
        self.assertFalse(g.dead)
        self.assertTrue(g.ghost)
        before = list(g.inventory.slots)
        g.use_selected()
        self.assertEqual(before, g.inventory.slots)

    def test_reality(self):
        g = self.g()
        self.assertFalse(g.reality_allowed())               # v1.0.0.3.6: hile açılmadıysa yok
        g.options["keep_inventory"] = True                  # dünya kurulurken hile açılmış gibi
        self.assertTrue(g.reality_allowed())
        g.reality_set_spawn()
        self.assertEqual(g.respawn_point(), g.custom_spawn)
        g.reality_set_weather("rain")
        self.assertEqual(g.weather_id(), "rain")
        g.reality_lock_day(True)
        t = g.time
        g.update(0.5, 0, 0)
        self.assertEqual(g.time, t)
        g2 = Game.from_save(g.to_save())
        self.assertEqual(tuple(g2.custom_spawn), tuple(g.custom_spawn))
        self.assertFalse(self.g(mode="brutal").reality_allowed())

    def test_day_and_needs(self):
        from game import config as C
        self.assertEqual(C.DAY_LENGTH, 1440.0)
        self.assertAlmostEqual(100.0 / C.HUNGER_DECAY, 2160.0)   # v1.0.0.3.6 cihaz testi: daha hızlı

    def test_deep_sleep(self):
        from game import config as C
        g = self.g()
        p = g.player
        p.moving = False
        self.assertFalse(g._deep_sleep_tick(C.DEEP_SLEEP_IDLE - 1))
        self.assertTrue(g._deep_sleep_tick(2))
        h = p.hunger
        g._update_survival(100.0)
        self.assertEqual(p.hunger, h)
        p.moving = True
        self.assertFalse(g._deep_sleep_tick(0.1))
        g.deep_sleep["used"] = C.DEEP_SLEEP_FREE
        p.moving = False
        self.assertFalse(g._deep_sleep_tick(C.DEEP_SLEEP_IDLE + 1))   # hak yok
        g.equipment["sleepbag"] = ["sleeping_bag", 1, 7]
        g.deep_sleep["idle"] = 0
        self.assertTrue(g._deep_sleep_tick(C.DEEP_SLEEP_IDLE + 1))
        self.assertEqual(g.equipment["sleepbag"][2], 6)

    def test_mana_and_skills(self):
        g = self.g()
        self.assertEqual(g.player.mana, 100.0)
        g.add_xp(200)
        self.assertGreater(g.skill_points(), 0)
        self.assertTrue(g.learn_skill("hardy"))
        self.assertEqual(g.player.max_health, 110.0)
        self.assertTrue(g.learn_skill("strength"))
        self.assertAlmostEqual(g.skill_stat("dmg"), 0.08)
        g2 = Game.from_save(g.to_save())
        self.assertEqual(g2.skill_rank("hardy"), 1)
        self.assertEqual(g2.player.max_health, 110.0)

    def test_shallow_water(self):
        from game.biomes import WATER
        g = self.g()
        w = g.world
        p = g.player
        found = None
        for r in range(4, 120):
            for dx in range(-r, r + 1, 2):
                for dy in (-r, r):
                    tx, ty = int(p.x // 32) + dx, int(p.y // 32) + dy
                    if w.tile_at(tx, ty) == WATER and w.is_shallow(tx, ty):
                        found = (tx, ty)
                        break
                if found:
                    break
            if found:
                break
        if found:
            self.assertFalse(w.tile_blocked(*found) and w.obj_at(*found) is None)

    def test_audio_channels(self):
        from game.audio_map import channel_of
        self.assertEqual(channel_of("amb_wolf"), "hostile")
        self.assertEqual(channel_of("amb_cow"), "friendly")
        self.assertEqual(channel_of("amb_apoc_wind"), "ambient")
        self.assertEqual(channel_of("ambient_day"), "ambient")
        self.assertEqual(channel_of("music_calm"), "music")
        self.assertEqual(channel_of("thunder"), "weather")
        for n in ("thunder", "heal", "ambient_day", "ambient_night", "ambient_cave", "music_calm", "tnt"):
            path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets",
                                "sounds" if n != "tnt" else "sprites", n + (".wav" if n != "tnt" else ".png"))
            self.assertTrue(os.path.exists(path), n)

    def test_context_action(self):
        g = self.g()
        g.inventory.slots[0] = ["cooked_meat", 2]
        g.hotbar_index = 0
        self.assertIn(g.context_action(), ("use", "attack"))
        g.inventory.slots[0] = None
        self.assertIn(g.context_action(), ("attack", "gather", "interact"))


if __name__ == "__main__":
    unittest.main()
