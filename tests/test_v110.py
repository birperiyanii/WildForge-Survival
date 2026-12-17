"""v1.1.0 Silah ve Savunma — Aşama A: hasar türleri, dirençler, durum etkileri, silahlar, mühimmat, kalkanlar,
zırh sınıfları, set bonusları, kayıt."""
import json
import math
import os
import unittest

from game.game_state import Game
from game.items import ITEMS
from game.combat_ext import (STATUS, apply_status, tick_status, status_mods, enemy_multiplier, AMMO, NEW_SHIELDS,
                             NEW_WEAPON_TYPES, NEW_ARMOR_MATERIALS, set_bonuses, RES_CAP, clamp_res)
from game.entities import Animal
from game import equipment as EQ

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def fresh(seed=11):
    g = Game(seed=seed, mode="infinite")
    g.animals.animals.clear()
    return g


def hold(g, iid, n=1):
    g.inventory.slots[0] = None
    g.inventory.add(iid, n)
    g.hotbar_index = next(i for i, s in enumerate(g.inventory.slots) if s and s[0] == iid)


def spawn(g, kind, dx=24, dy=0):
    p = g.player
    p.facing = (1.0, 0.0)
    p.dir = "right"
    a = Animal(kind, p.x + dx, p.y + dy, g.rng)
    g.animals.eco_new(a)
    g.animals.animals.append(a)
    return a


class StatusRules(unittest.TestCase):
    def test_refresh_not_stack(self):
        s = {}
        self.assertEqual(apply_status(s, "burn", 2.0), "on")
        self.assertEqual(apply_status(s, "burn", 4.0), "refresh")
        self.assertEqual(s["burn"][2], 1)
        self.assertAlmostEqual(s["burn"][0], 4.0)

    def test_poison_stacks_to_three(self):
        s = {}
        for _ in range(5):
            apply_status(s, "poison")
        self.assertEqual(s["poison"][2], 3)
        out = tick_status(s, 1.0)
        self.assertAlmostEqual(out["dmg"]["nature"], STATUS["poison"]["dps"] * 3, places=4)

    def test_opposed_and_cleanse(self):
        s = {}
        apply_status(s, "burn")
        self.assertEqual(apply_status(s, "freeze"), "neutral")      # ısı değişimi
        self.assertEqual(s, {})
        apply_status(s, "burn")
        apply_status(s, "wet")
        self.assertNotIn("burn", s)                                 # ıslaklık yanmayı söndürür
        apply_status(s, "curse")
        apply_status(s, "bless")
        self.assertNotIn("curse", s)

    def test_resistance_shortens_and_blocks_cc(self):
        s = {}
        apply_status(s, "slow", 4.0, res=0.5)
        self.assertAlmostEqual(s["slow"][0], 2.0)
        self.assertEqual(apply_status({}, "freeze", res=RES_CAP), "resisted")
        b = {}
        apply_status(b, "stun", 2.0, boss=True)
        self.assertAlmostEqual(b["stun"][0], 0.8)                    # boss kontrol etkisinden çabuk kurtulur

    def test_mods(self):
        s = {}
        apply_status(s, "freeze")
        apply_status(s, "weaken")
        m = status_mods(s)
        self.assertTrue(m["stop"] and m["noact"])
        self.assertAlmostEqual(m["dmg"], 0.7)
        w = {}
        apply_status(w, "wet")
        self.assertEqual(status_mods(w)["amp"]["lightning"], 1.5)

    def test_expiry(self):
        s = {}
        apply_status(s, "stun", 0.5)
        tick_status(s, 0.6)
        self.assertEqual(s, {})

    def test_resist_clamp(self):
        self.assertEqual(clamp_res(3.0), RES_CAP)
        self.assertEqual(clamp_res(-3.0), -0.5)


class PlayerElements(unittest.TestCase):
    def test_element_resist_from_gear_and_legacy(self):
        g = fresh()
        self.assertEqual(g.resist_type("fire"), 0.0)
        g.buffs["res_heat"] = [0.6, 30.0]                            # eski sıcaklık direnci yarım katkı
        self.assertAlmostEqual(g.resist_type("fire"), 0.3)
        g.inventory.add("ruby_chest", 1)
        idx = next(i for i, s in enumerate(g.inventory.slots) if s and s[0] == "ruby_chest")
        g.equip(idx)
        self.assertAlmostEqual(g.resist_type("fire"), 0.38)

    def test_damage_types(self):
        g = fresh()
        h0 = g.player.health
        g.player.damage(20, "Test", "fire")
        self.assertAlmostEqual(h0 - g.player.health, 20.0)
        g.buffs["res_heat"] = [1.0, 30.0]                            # %50 ateş direnci
        g.player.invuln = 0
        h1 = g.player.health
        g.player.damage(20, "Test", "fire")
        self.assertAlmostEqual(h1 - g.player.health, 10.0)

    def test_wet_amplifies_lightning(self):
        g = fresh()
        g.add_status("wet")
        h0 = g.player.health
        g.player.damage(10, "Test", "lightning")
        self.assertAlmostEqual(h0 - g.player.health, 15.0)

    def test_freeze_blocks_movement_and_attack(self):
        g = fresh()
        g.add_status("freeze")
        self.assertEqual(g.move_bonus(), -1.0)
        hold(g, "steel_sword")
        a = spawn(g, "wolf")
        hp = a.hp
        g.player.action_cd = 0
        g.interact()
        self.assertEqual(a.hp, hp)                                   # donmuşken saldıramaz

    def test_dot_ticks_and_cures(self):
        g = fresh()
        g.add_status("bleed")
        h0 = g.player.health
        for _ in range(20):
            g.update(0.05)
        self.assertLess(g.player.health, h0)
        g.inventory.add("bandage", 1)
        idx = next(i for i, s in enumerate(g.inventory.slots) if s and s[0] == "bandage")
        g.hotbar_index = idx
        g.eat(idx)
        self.assertNotIn("bleed", g.pstatus)


class WeaponsAndAmmo(unittest.TestCase):
    def test_registry_and_icons(self):
        for mat in EQ.MELEE_MATERIALS:
            for wt in NEW_WEAPON_TYPES:
                iid = "%s_%s" % (mat, wt)
                self.assertIn(iid, ITEMS)
        miss = []
        for iid, info in ITEMS.items():
            if iid.startswith("any_"):
                continue
            ok = any(os.path.exists(os.path.join(ROOT, d, "icon_%s.png" % iid))
                     for d in ("assets/sprites", "assets/packs/dogal"))
            if not ok:
                miss.append(iid)
        self.assertEqual(miss, [])

    def test_weapon_profiles(self):
        dg, hs = ITEMS["steel_dual_daggers"], ITEMS["steel_heavy_sword"]
        self.assertLess(dg["cd"], hs["cd"])
        self.assertGreater(hs["damage"], dg["damage"])
        self.assertGreater(ITEMS["steel_long_spear"]["reach"], ITEMS["steel_spear"]["reach"])
        self.assertTrue(hs["two"])
        self.assertEqual(ITEMS["steel_great_axe"]["pierce_armor"], 1.0)
        for iid in ("steel_sword", "wood_bow", "crystal_staff"):
            self.assertIn("crit_mult", ITEMS[iid])

    def test_two_handed_blocks_shield(self):
        g = fresh()
        g.inventory.add("iron_shield", 1)
        g.equip(next(i for i, s in enumerate(g.inventory.slots) if s and s[0] == "iron_shield"))
        hold(g, "steel_great_axe")
        g.set_blocking(True)
        self.assertFalse(g.blocking)
        hold(g, "steel_sword")
        g.set_blocking(True)
        self.assertTrue(g.blocking)

    def test_great_axe_ignores_armor(self):
        g = fresh()
        st = {"damage": 10.0, "crit": 0.0, "dtype": "slash", "pierce_armor": 1.0}
        d, _, _ = g.roll_damage(st, {"armor": 4}, "boar")
        self.assertAlmostEqual(d, 10.0)
        st["pierce_armor"] = 0.0
        d2, _, _ = g.roll_damage(st, {"armor": 4}, "boar")
        self.assertAlmostEqual(d2, 6.0)

    def test_element_vs_enemy(self):
        sp = {"weak": {"blunt": 1.4}}
        self.assertAlmostEqual(enemy_multiplier(sp, "lava_crab", "fire"), 0.25)
        self.assertAlmostEqual(enemy_multiplier(sp, "lava_crab", "water"), 1.6)
        self.assertAlmostEqual(enemy_multiplier(sp, "lava_crab", "blunt"), 1.4)
        self.assertAlmostEqual(enemy_multiplier({"weak": {"energy": 1.5}}, "ember_wyrm", "energy"),
                               1.5)                                   # eski "enerji" zayıflığı korunur

    def test_fire_arrow_burns_and_is_consumed(self):
        g = fresh()
        hold(g, "long_bow")
        g.inventory.add("arrow", 5)
        g.inventory.add("arrow_fire", 3)
        g.ammo_sel["arrow"] = "arrow_fire"
        a = spawn(g, "boar", dx=60)                                  # yaban domuzu oklardan kaçınmaz
        a.hp = 999
        g.player.action_cd = 0
        g.interact()
        self.assertEqual(g.inventory.count("arrow_fire"), 2)
        self.assertEqual(g.inventory.count("arrow"), 5)
        for _ in range(40):
            g.update_projectiles(0.02)
        self.assertLess(a.hp, 999)
        burned = 0
        for _ in range(30):                                          # %60 yakma ihtimali: birkaç atış
            if "burn" in a.__dict__.get("st", {}):
                burned = 1
                break
            g.player.action_cd = 0
            g.inventory.add("arrow_fire", 1)
            g.interact()
            for _ in range(40):
                g.update_projectiles(0.02)
        self.assertTrue(burned)

    def test_use_button_cycles_ammo(self):
        g = fresh()
        hold(g, "short_bow")
        g.inventory.add("arrow", 2)
        g.inventory.add("arrow_ice", 2)
        first = g.pick_ammo("arrow")
        g.use_selected()
        self.assertNotEqual(g.pick_ammo("arrow"), first)

    def test_thrown_weapon_consumed(self):
        g = fresh()
        hold(g, "throwing_knife", 3)
        spawn(g, "wolf", dx=80).hp = 999
        g.player.action_cd = 0
        g.interact()
        self.assertEqual(g.inventory.count("throwing_knife"), 2)

    def test_enemy_status_dot_kills_and_loots(self):
        g = fresh()
        a = spawn(g, "rabbit" if "rabbit" in __import__("game.entities", fromlist=["SPECS"]).SPECS else "wolf")
        a.hp = 1.0
        g.apply_enemy_status(a, "burn", 1.0)
        for _ in range(30):
            g.animals.update(0.05)
        self.assertFalse(a.alive)

    def test_frozen_enemy_stops(self):
        g = fresh()
        a = spawn(g, "wolf", dx=120)
        g.apply_enemy_status(a, "freeze", 1.0)
        x0 = a.x
        for _ in range(5):
            g.animals.update(0.05)
        self.assertAlmostEqual(a.x, x0)

    def test_enemy_attack_applies_status(self):
        g = fresh()
        a = spawn(g, "scorpion", dx=10)
        got = False
        for _ in range(400):
            a.attack_cd = 0
            g.player.invuln = 0
            g.player.health = 100
            g.animals.update(0.05)
            if "poison" in g.pstatus:
                got = True
                break
        self.assertTrue(got)


class ShieldsArmor(unittest.TestCase):
    def test_shields(self):
        self.assertEqual(len(NEW_SHIELDS) + 4, 14)
        for iid in NEW_SHIELDS:
            self.assertEqual(ITEMS[iid]["slot"], "offhand")
            self.assertIn("cap", ITEMS[iid])

    def test_fire_ward(self):
        g = fresh()
        g.inventory.add("obsidian_shield", 1)
        g.equip(next(i for i, s in enumerate(g.inventory.slots) if s and s[0] == "obsidian_shield"))
        hold(g, "steel_sword")
        g.set_blocking(True)
        h0 = g.player.health
        g.player.damage(20, "Test", "fire")
        self.assertLess(h0 - g.player.health, 20 * (1 - 0.8))         # blok + ateş koruması

    def test_set_bonus_and_classes(self):
        g = fresh()
        for pc in ("helmet", "chest", "gloves", "pants", "boots"):
            g.inventory.add("ruby_" + pc, 1)
            g.equip(next(i for i, s in enumerate(g.inventory.slots) if s and s[0] == "ruby_" + pc))
        bon, cnt = set_bonuses(g.equipment)
        self.assertEqual(cnt.get("ruby"), 5)
        self.assertTrue(any("ateş" in b[1].lower() for b in bon))
        self.assertGreater(g.resist_type("fire"), 0.4)
        for mat in NEW_ARMOR_MATERIALS:
            self.assertIn(ITEMS[mat + "_chest"]["aclass"], ("light", "medium", "heavy", "mage"))

    def test_weight_slows(self):
        g = fresh()
        base = g.move_bonus()
        for pc in ("helmet", "chest", "gloves", "pants", "boots"):
            g.inventory.add("obsidian_" + pc, 1)
            g.equip(next(i for i, s in enumerate(g.inventory.slots) if s and s[0] == "obsidian_" + pc))
        hold(g, "steel_great_axe")
        self.assertGreater(g.gear_weight(), 12)
        self.assertLess(g.move_bonus(), base)

    def test_unique_rarity(self):
        self.assertEqual(EQ.RARITY[5]["name"], "Benzersiz")


class SaveLoad(unittest.TestCase):
    def test_status_and_ammo_saved(self):
        g = fresh()
        g.add_status("poison")
        g.ammo_sel["arrow"] = "arrow_ice"
        g2 = Game.from_save(json.loads(json.dumps(g.to_save())))
        self.assertIn("poison", g2.pstatus)
        self.assertEqual(g2.ammo_sel["arrow"], "arrow_ice")

    def test_guest_has_own_status(self):
        g = fresh()
        a = g.new_guest("Misafir", "tok")
        g.run_as(a, g.add_status, "burn")
        self.assertNotIn("burn", g.pstatus)
        self.assertIn("burn", g.actor_state(a, "pstatus"))
        d = g.guest_dump(a)
        self.assertIn("burn", d["combat"]["ext"]["pstatus"])


if __name__ == "__main__":
    unittest.main()
