"""1.0.0.3.9 paralel bölüm: kitaba büyü yazma, Ustalık Kitabı tarifleri, bedensel uyarlanma."""
import json
import os
import unittest

from game.game_state import Game
from game import config as C
from game.items import ITEMS
from game.recipes import RECIPE_BY_ID
from game.v1039 import adapt as A
from game.v1039.books import BLANK, written_id, MASTER_STONES

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DAY = C.DAY_LENGTH


def fresh(creative=False):
    g = Game(seed=7)
    g.rules["creative"] = creative
    g.rules["needs"] = True
    for i in range(len(g.inventory.slots)):
        g.inventory.slots[i] = None
    return g


def near_desk(g):
    p = g.player
    tx, ty = int(p.x // 32), int(p.y // 32)
    o = g.world.obj_at(tx + 1, ty)
    if o:
        g.world.remove_object(o)
    g.world.place("arcane_desk", tx + 1, ty)
    return g.near_station("arcane_desk")


class BookTests(unittest.TestCase):
    def test_blank_book_recipe(self):
        r = RECIPE_BY_ID["mg_blank_book"]
        self.assertEqual(r["out"], BLANK)
        self.assertEqual(r["needs"], {"cloth": 2, "leather": 1})          # kullanıcı: "Kumaş + Deri"
        self.assertEqual(r["station"], "arcane_desk")

    def test_master_recipes_seven_schools(self):
        stones = {"fire": "ruby", "ice": "diamond", "water": "sapphire", "nature": "emerald",
                  "lightning": "gold_ingot", "light": "starstone", "dark": "obsidian"}
        self.assertEqual(MASTER_STONES, stones)
        for sc, stone in stones.items():
            r = RECIPE_BY_ID["mg_grimoire_" + sc]
            self.assertEqual(r["out"], "grimoire_" + sc)
            self.assertEqual(r["station"], "arcane_desk")
            self.assertEqual(r["needs"], {"spellbook_" + sc: 1, stone: 2, "rune_%s_1" % sc: 1})
            for i in r["needs"]:
                self.assertIn(i, ITEMS)
        self.assertNotIn("mg_grimoire_crystal", RECIPE_BY_ID)            # Kristal bosstan düşer

    def test_craft_master_book_at_desk(self):
        g = fresh()
        self.assertTrue(near_desk(g))
        g.inventory.add("spellbook_ice", 1)
        g.inventory.add("diamond", 2)
        g.inventory.add("rune_ice_1", 1)
        self.assertTrue(g.can_craft("mg_grimoire_ice"))
        g.craft("mg_grimoire_ice")
        for _ in range(200):
            g.update_crafting(0.1)
        self.assertEqual(g.inventory.count("grimoire_ice"), 1)
        self.assertEqual(g.inventory.count("spellbook_ice"), 0)

    def test_write_only_known_and_needs_blank(self):
        g = fresh()
        self.assertTrue(near_desk(g))
        self.assertFalse(g.write_spell_book("fireball"))                # bilinmiyor
        g.learn_spell("fireball", "book", quiet=True)
        self.assertEqual(g.writable_spells(), ["fireball"])
        self.assertFalse(g.write_spell_book("fireball"))                # boş kitap yok
        g.inventory.add(BLANK, 2)
        self.assertTrue(g.write_spell_book("fireball"))
        self.assertEqual(g.inventory.count(BLANK), 1)
        self.assertEqual(g.inventory.count(written_id("fireball")), 1)

    def test_write_needs_desk(self):
        g = fresh()
        g.learn_spell("fireball", "book", quiet=True)
        g.inventory.add(BLANK, 1)
        p = g.player
        p.x += 40 * 32
        self.assertFalse(g.near_station("arcane_desk"))
        self.assertFalse(g.write_spell_book("fireball"))
        self.assertEqual(g.inventory.count(BLANK), 1)

    def test_written_book_teaches_and_stays(self):
        g = fresh()
        g.inventory.add(written_id("ice_bolt"), 1)
        i = next(k for k, s in enumerate(g.inventory.slots) if s and s[0] == written_id("ice_bolt"))
        self.assertFalse(g.knows_spell("ice_bolt"))
        self.assertTrue(g.use_slot(i))
        self.assertTrue(g.knows_spell("ice_bolt"))
        self.assertEqual(g.inventory.count(written_id("ice_bolt")), 1)  # kitap kaybolmaz
        self.assertIn(written_id("ice_bolt"), g.spellbook["collection"])

    def test_apprentice_book_unchanged(self):
        g = fresh()
        g.inventory.add("spellbook_fire", 1)
        i = next(k for k, s in enumerate(g.inventory.slots) if s and s[0] == "spellbook_fire")
        self.assertTrue(g.use_slot(i))
        self.assertTrue(g.knows_spell("fireball"))

    def test_icons_registered(self):
        data = json.load(open(os.path.join(ROOT, "assets", "source", "item_icons_v1037.json"), encoding="utf-8"))
        from PIL import Image
        new = [BLANK] + [i for i, d in ITEMS.items() if d.get("written_spell")]
        self.assertEqual(len(new), 49)
        for i in new:
            self.assertIn(i, data)
            with Image.open(os.path.join(ROOT, "assets", "sprites", "icon_%s.png" % i)) as im:
                self.assertEqual(im.size, (16, 16))

    def test_mp_rpc(self):
        from game.v110.netsync import V110_RPC, ClientV110Mixin
        self.assertIn("v_write39", V110_RPC)
        self.assertTrue(hasattr(ClientV110Mixin, "write_spell_book"))


class AdaptTests(unittest.TestCase):
    def test_full_in_three_days(self):
        st = A.new_state()
        t = 0.0
        while t < 3 * DAY - 1:
            A.step(st, {"cold": True}, 10.0)
            t += 10.0
        self.assertLess(st["cold"]["v"], 1.0)
        A.step(st, {"cold": True}, 20.0)
        self.assertEqual(st["cold"]["v"], 1.0)

    def test_dark_full_with_nights_only(self):
        st = A.new_state()
        for _day in range(3):                       # her gün yalnız gecenin %40'ı karanlıkta
            for _ in range(int(DAY * 0.4 / 10)):
                A.step(st, {"dark": True}, 10.0)
            for _ in range(int(DAY * 0.6 / 10)):
                A.step(st, {}, 10.0)
        self.assertGreaterEqual(st["dark"]["v"], 0.98)

    def test_lost_in_five_days(self):
        st = A.new_state()
        st["heat"]["v"] = 1.0
        t = 0.0
        while t < 4.9 * DAY:
            A.step(st, {}, 10.0)
            t += 10.0
        self.assertGreater(st["heat"]["v"], 0.0)
        while t < 5.0 * DAY + 20:
            A.step(st, {}, 10.0)
            t += 10.0
        self.assertEqual(st["heat"]["v"], 0.0)

    def test_grace_one_day(self):
        st = A.new_state()
        st["labor"]["v"] = 0.8
        for _ in range(int(DAY * 0.95 / 10)):
            A.step(st, {}, 10.0)
        self.assertEqual(st["labor"]["v"], 0.8)

    def test_events(self):
        st = A.new_state()
        st["cold"]["v"] = 0.499
        ev = A.step(st, {"cold": True}, 60.0)
        self.assertIn(("cold", "half"), ev)

    def test_effects(self):
        g = fresh()
        base_c = g.resist("res_cold")
        g.adapt39["cold"]["v"] = 1.0
        self.assertAlmostEqual(g.resist("res_cold"), min(0.9, base_c + 0.4), places=5)
        d0 = g.darkness()
        g.adapt39["dark"]["v"] = 1.0
        self.assertAlmostEqual(g.view_darkness(), d0 * 0.65, places=5)
        self.assertEqual(g.darkness(), d0)                # ortam sıcaklığı hesabı etkilenmez
        g.health.stamina = 100.0
        g.health.spend(10.0)
        s1 = g.health.stamina
        g.adapt39["labor"]["v"] = 1.0
        g.health.stamina = 100.0
        g.health.spend(10.0)
        self.assertAlmostEqual(100.0 - g.health.stamina, (100.0 - s1) * 0.65, places=4)
        mb0 = g.move_bonus()
        g.adapt39["travel"]["v"] = 1.0
        self.assertAlmostEqual(g.move_bonus(), mb0 + 0.05, places=5)

    def test_cold_exposure_in_game(self):
        g = fresh()
        g.health.ambient = -5.0
        g.warm = False
        g.adapt_tick(60.0)
        self.assertGreater(g.adapt_level("cold"), 0.0)
        g.health.ambient = 22.0
        g._a39_labor = g.play_time
        g.adapt_tick(60.0)
        self.assertGreater(g.adapt_level("labor"), 0.0)

    def test_travel_exposure(self):
        g = fresh()
        g._a39_pos = (g.player.x, g.player.y)
        g.player.x += 120
        g.adapt_tick(1.0)
        self.assertGreater(g.adapt_level("travel"), 0.0)

    def test_save_roundtrip(self):
        g = fresh()
        g.adapt39["altitude"]["v"] = 0.42
        g.adapt39["dark"]["v"] = 0.7
        d = g.to_save()
        d = json.loads(json.dumps(d))
        g2 = Game.from_save(d)
        self.assertAlmostEqual(g2.adapt_level("altitude"), 0.42, places=3)
        self.assertAlmostEqual(g2.adapt_level("dark"), 0.7, places=3)

    def test_old_save_defaults(self):
        g = fresh()
        d = json.loads(json.dumps(g.to_save()))
        d.get("combat", {}).pop("a39", None)
        g2 = Game.from_save(d)
        self.assertEqual(g2.adapt_level("cold"), 0.0)

    def test_corrupt_values_clamped(self):
        st = A.load_state({"cold": {"v": 7, "idle": -3}, "heat": "x", "dark": {"v": "bad"}})
        self.assertEqual(st["cold"]["v"], 1.0)
        self.assertEqual(st["cold"]["idle"], 0.0)
        self.assertEqual(st["heat"]["v"], 0.0)
        self.assertEqual(st["dark"]["v"], 0.0)

    def test_guest_separate(self):
        g = fresh()
        a = g.new_guest("misafir", "tok")
        g.adapt39["cold"]["v"] = 0.9
        with g.acting(a):
            self.assertEqual(g.adapt_level("cold"), 0.0)
            g.adapt39["heat"]["v"] = 0.5
        self.assertEqual(g.adapt_level("heat"), 0.0)
        self.assertEqual(g.adapt_level("cold"), 0.9)
        dump = g.guest_dump(a)
        self.assertAlmostEqual(dump["combat"]["a39"]["heat"]["v"], 0.5)


if __name__ == "__main__":
    unittest.main()
