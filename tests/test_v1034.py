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
        self.assertEqual(len(EQUIP_SLOTS), 18)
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


if __name__ == "__main__":
    unittest.main()
