"""v1.1.0 Aşama B: mana, büyü öğrenme, kullanım, gelişim, kombinasyonlar, kalkan/güçlendirme, kayıt."""
import json
import os
import unittest

from game.game_state import Game
from game.items import ITEMS
from game.magic import SPELLS, ELEMENTS, UPGRADES, upgrade_choices, combo_mult, XP_PER_LEVEL, MAX_LEVEL
from game.entities import Animal

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def fresh(seed=21):
    g = Game(seed=seed, mode="infinite")
    g.animals.animals.clear()
    g.player.facing = (1.0, 0.0)
    g.player.dir = "right"
    return g


def enemy(g, kind="wolf", dx=80, hp=999):
    a = Animal(kind, g.player.x + dx, g.player.y, g.rng)
    g.animals.eco_new(a)
    g.animals.animals.append(a)
    a.hp = hp
    a.angry = 10
    return a


def fly(g, n=40):
    for _ in range(n):
        g.update_projectiles(0.02)


class Data(unittest.TestCase):
    def test_48_spells_8_elements(self):
        self.assertEqual(len(SPELLS), 48)
        for el in ELEMENTS:
            self.assertEqual(sum(1 for s in SPELLS.values() if s[0] == el), 6)

    def test_icons(self):
        for sid in SPELLS:
            self.assertTrue(os.path.exists(os.path.join(ROOT, "assets/sprites/icon_spell_%s.png" % sid)))
        for iid in ("spellbook_fire", "spell_scroll", "arcane_tome", "mana_potion", "paper"):
            self.assertIn(iid, ITEMS)
            self.assertTrue(os.path.exists(os.path.join(ROOT, "assets/packs/dogal/icon_%s.png" % iid)))


class Learning(unittest.TestCase):
    def test_nothing_known_at_start(self):
        self.assertEqual(fresh().spells, {})

    def test_book_teaches_tier1_first_and_persists(self):
        g = fresh()
        g.inventory.add("spellbook_ice", 1)
        g.hotbar_index = next(i for i, s in enumerate(g.inventory.slots) if s and s[0] == "spellbook_ice")
        g.use_selected()
        self.assertEqual(len(g.spells), 1)
        sid = next(iter(g.spells))
        self.assertEqual(SPELLS[sid][0], "ice")
        self.assertEqual(SPELLS[sid][3]["tier"], 1)
        self.assertEqual(g.quick[0], sid)
        self.assertEqual(g.inventory.count("spellbook_ice"), 0)
        g2 = Game.from_save(json.loads(json.dumps(g.to_save())))
        self.assertIn(sid, g2.spells)
        self.assertEqual(g2.quick[0], sid)

    def test_tome_teaches_advanced(self):
        g = fresh()
        g.inventory.add("arcane_tome", 1)
        g.read_magic_item(next(i for i, s in enumerate(g.inventory.slots) if s and s[0] == "arcane_tome"))
        self.assertEqual(SPELLS[next(iter(g.spells))][3]["tier"], 3)

    def test_sources_exist(self):
        from game.bosses import BOSSES
        from game.archaeology import SITES
        from game.npcs import PROFS
        self.assertTrue(all("arcane_tome" in b["loot_first"] for b in BOSSES.values()))
        self.assertTrue(any("spell_scroll" in s["loot"] for s in SITES.values()))
        self.assertTrue(any(it == "spellbook_light" for it, n, m in PROFS["healer"]["sells"]))
        from game.recipes import RECIPE_BY_ID
        self.assertIn("sb_fire", RECIPE_BY_ID)
        self.assertIn("research_spell", RECIPE_BY_ID)


class Casting(unittest.TestCase):
    def test_mana_cost_cooldown_regen(self):
        g = fresh()
        g.learn_spell("fireball")
        m0 = g.mana
        self.assertTrue(g.cast_spell("fireball"))
        self.assertAlmostEqual(g.mana, m0 - SPELLS["fireball"][3]["cost"])
        self.assertFalse(g.cast_spell("fireball"))                 # bekleme süresi
        g.spell_cd.clear()
        g.mana = 1
        self.assertFalse(g.cast_spell("fireball"))                 # mana yetersiz
        g.magic_tick(2.0)
        self.assertAlmostEqual(g.mana, 1 + 2 * g.mana_regen(), places=3)

    def test_unknown_spell_refused(self):
        g = fresh()
        self.assertFalse(g.cast_spell("fireball"))

    def test_bolt_hits_and_burns(self):
        g = fresh()
        g.learn_spell("fireball")
        a = enemy(g)
        burned = False
        for _ in range(12):
            g.spell_cd.clear()
            g.mana = 60
            g.cast_spell("fireball")
            fly(g)
            if "burn" in a.__dict__.get("st", {}):
                burned = True
                break
        self.assertLess(a.hp, 999)
        self.assertTrue(burned)

    def test_fire_resistant_enemy(self):
        g = fresh()
        g.learn_spell("fireball")
        crab = enemy(g, "lava_crab")
        g.cast_spell("fireball")
        fly(g)
        lost_crab = 999 - crab.hp
        g.spell_cd.clear()
        g.learn_spell("water_bolt")
        crab2 = enemy(g, "lava_crab", dx=80)
        crab.alive = False
        g.animals.animals.remove(crab)
        g.cast_spell("water_bolt")
        fly(g)
        self.assertGreater(999 - crab2.hp, lost_crab)            # lav yengeci suya zayıf, ateşe dirençli

    def test_aoe_ring_hits_all_around(self):
        g = fresh()
        g.learn_spell("fire_ring")
        a, b = enemy(g, dx=40), enemy(g, dx=-40)
        g.cast_spell("fire_ring")
        self.assertLess(a.hp, 999)
        self.assertLess(b.hp, 999)

    def test_chain_jumps(self):
        g = fresh()
        g.learn_spell("chain_lightning")
        es = [enemy(g, dx=80 + i * 50) for i in range(4)]
        g.cast_spell("chain_lightning")
        self.assertEqual(sum(1 for e in es if e.hp < 999), 4)

    def test_zone_ticks(self):
        g = fresh()
        g.learn_spell("freezing_field")
        a = enemy(g, dx=100)
        g.cast_spell("freezing_field", a.x, a.y)
        for _ in range(20):
            g.update_spell_zones(0.1)
        self.assertLess(a.hp, 999)
        self.assertIn("slow", a.__dict__.get("st", {}))

    def test_heal_and_cleanse(self):
        g = fresh()
        g.learn_spell("holy_heal")
        g.learn_spell("purify")
        g.player.health = 40
        g.cast_spell("holy_heal")
        self.assertGreater(g.player.health, 70)
        g.add_status("poison")
        g.add_status("weaken")
        g.cast_spell("purify")
        self.assertEqual(g.pstatus, {})

    def test_ward_absorbs(self):
        g = fresh()
        g.learn_spell("crystal_shield")
        g.cast_spell("crystal_shield")
        h0 = g.player.health
        g.player.damage(20, "Test", "slash")
        self.assertEqual(g.player.health, h0)
        self.assertLess(g.ward[0], 45 * g.spell_power("crystal"))

    def test_weapon_enchant(self):
        g = fresh()
        g.inventory.add("steel_sword", 1)
        g.hotbar_index = next(i for i, s in enumerate(g.inventory.slots) if s and s[0] == "steel_sword")
        self.assertEqual(g.attack_stats()["dtype"], "slash")
        g.learn_spell("flaming_weapon")
        g.cast_spell("flaming_weapon")
        st = g.attack_stats()
        self.assertEqual(st["dtype"], "fire")
        self.assertEqual(st["status"][0], "burn")
        g.magic_tick(40)
        self.assertEqual(g.attack_stats()["dtype"], "slash")         # süre bitti

    def test_mana_potion(self):
        g = fresh()
        g.mana = 0
        g.inventory.add("mana_potion", 2)
        i = next(i for i, s in enumerate(g.inventory.slots) if s and s[0] == "mana_potion")
        self.assertTrue(g.drink_potion(i))
        self.assertAlmostEqual(g.mana, 50)
        i = next(i for i, s in enumerate(g.inventory.slots) if s and s[0] == "mana_potion")
        self.assertFalse(g.drink_potion(i))                          # bekleme


class Progression(unittest.TestCase):
    def test_levels_and_choice(self):
        g = fresh()
        g.learn_spell("ice_bolt")
        for _ in range(XP_PER_LEVEL[1]):
            g.spell_cd.clear()
            g.mana = 60
            g.cast_spell("ice_bolt")
        s = g.spells["ice_bolt"]
        self.assertEqual(s["lvl"], 2)
        self.assertEqual(s["pending"], 1)
        opts = upgrade_choices("ice_bolt", 2)
        self.assertEqual(len(opts), 2)
        self.assertNotEqual(opts[0], opts[1])
        bad = next(u for u in UPGRADES if u not in opts)
        self.assertFalse(g.choose_upgrade("ice_bolt", bad))         # sunulmayan seçilemez
        before = g.sv("ice_bolt", opts[0] if opts[0] in ("cost", "cd") else "dmg")
        self.assertTrue(g.choose_upgrade("ice_bolt", opts[0]))
        self.assertEqual(s["pending"], 0)
        self.assertFalse(g.choose_upgrade("ice_bolt", opts[1]))     # ikincisi alınamaz
        self.assertEqual(len(s["ups"]), 1)

    def test_max_level(self):
        g = fresh()
        g.learn_spell("spark")
        for _ in range(XP_PER_LEVEL[-1] + 20):
            g.gain_spell_xp("spark")
        self.assertEqual(g.spells["spark"]["lvl"], MAX_LEVEL)

    def test_mastery_scales(self):
        g = fresh()
        g.learn_spell("fireball")
        d0 = g.sv("fireball", "dmg")
        g.spells["fireball"]["lvl"] = 5
        self.assertGreater(g.sv("fireball", "dmg"), d0)


class Combos(unittest.TestCase):
    def test_rules(self):
        self.assertEqual(combo_mult({"wet": [1, 1, 1]}, "lightning"), 1.5)
        self.assertEqual(combo_mult({"root": [1, 1, 1]}, "fire"), 1.4)
        self.assertEqual(combo_mult({"curse": [1, 1, 1]}, "light"), 1.4)
        self.assertEqual(combo_mult({"wet": [1, 1, 1], "burn": [1, 1, 1]}, "crystal"), 1.25)
        self.assertLessEqual(combo_mult({"wet": [1, 1, 1], "root": [1, 1, 1]}, "lightning"), 1.5)

    def test_water_then_ice_freezes(self):
        g = fresh()
        g.learn_spell("water_bolt")
        g.learn_spell("ice_bolt")
        a = enemy(g)
        a.__dict__["st"] = {"wet": [5.0, 1.0, 1]}
        g.cast_spell("ice_bolt")
        fly(g)
        self.assertIn("freeze", a.st)


class MultiplayerAndSave(unittest.TestCase):
    def test_guest_own_mana_and_spells(self):
        g = fresh()
        a = g.new_guest("M", "t")
        g.run_as(a, g.learn_spell, "spark")
        self.assertNotIn("spark", g.spells)
        self.assertIn("spark", g.actor_state(a, "spells"))
        d = g.guest_dump(a)
        self.assertIn("spark", d["combat"]["magic"]["spells"])

    def test_save_mana_levels_upgrades(self):
        g = fresh()
        g.learn_spell("fireball")
        g.spells["fireball"].update({"lvl": 3, "ups": ["dmg", "cost"]})
        g.mana = 33
        g2 = Game.from_save(json.loads(json.dumps(g.to_save())))
        self.assertEqual(g2.spells["fireball"]["lvl"], 3)
        self.assertEqual(g2.spells["fireball"]["ups"], ["dmg", "cost"])
        self.assertAlmostEqual(g2.mana, 33)


if __name__ == "__main__":
    unittest.main()
