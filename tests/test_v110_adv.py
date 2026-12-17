"""v1.1.0 Aşama C–F: aktif savunma, güçlü saldırı, hedef seçimi, rünler, kalite, savaş iksirleri, düşman
büyüleri/kaçınma, boss savunmaları, uzmanlaşma, çok oyunculu istekler, kayıt."""
import json
import unittest

from game.game_state import Game
from game.items import ITEMS
from game import equipment as EQ
from game.combat_adv import (RUNES, rune_id, can_socket, rune_effects, BRANCHES, BR_XP, SPECIALS, COMBAT_POTIONS,
                             PARRY_WIN, ENEMY_CAST, BOSS_DEFENSE)
from game.entities import Animal


def fresh(seed=31):
    g = Game(seed=seed, mode="infinite")
    g.animals.animals.clear()
    g.player.facing = (1.0, 0.0)
    g.player.dir = "right"
    return g


def hold(g, iid):
    g.inventory.add(iid, 1)
    g.hotbar_index = next(i for i, s in enumerate(g.inventory.slots) if s and s[0] == iid)


def equip(g, iid):
    g.inventory.add(iid, 1)
    g.equip(next(i for i, s in enumerate(g.inventory.slots) if s and s[0] == iid))


def enemy(g, kind="wolf", dx=30, hp=999):
    a = Animal(kind, g.player.x + dx, g.player.y, g.rng)
    g.animals.eco_new(a)
    g.animals.animals.append(a)
    a.hp = hp
    a.angry = 5
    return a


class ActiveDefense(unittest.TestCase):
    def setUp(self):
        self.g = fresh()
        equip(self.g, "iron_shield")
        hold(self.g, "steel_sword")

    def test_perfect_parry_blocks_all_and_opens_counter(self):
        g = self.g
        g.play_time = 5.0
        g.set_blocking(True)
        h = g.player.health
        g.player.damage(30, "Test", "slash")
        self.assertEqual(g.player.health, h)
        self.assertGreater(g._counter_t, 0)

    def test_late_block_partial(self):
        g = self.g
        g.play_time = 5.0
        g.set_blocking(True)
        g.play_time = 5.0 + PARRY_WIN + 0.5
        h = g.player.health
        g.player.damage(30, "Test", "slash")
        self.assertGreater(h - g.player.health, 0)
        self.assertLess(h - g.player.health, 30)

    def test_counter_attack_bonus(self):
        g = self.g
        a = enemy(g)
        g._counter_t = 1.0
        g.player.action_cd = 0
        g.interact()
        self.assertEqual(g._counter_t, 0.0)
        self.assertLess(a.hp, 999)

    def test_shield_bash_while_blocking(self):
        g = self.g
        a = enemy(g)
        g.set_blocking(True)
        g.player.action_cd = 0
        st0 = g.health.stamina
        g.interact()
        self.assertLess(g.health.stamina, st0)
        self.assertLess(a.hp, 999)
        self.assertGreater(g.bash_cd, 0)

    def test_sidestep_when_blocking(self):
        g = self.g
        g.set_blocking(True)
        self.assertTrue(g.dodge(0, 1))
        self.assertAlmostEqual(g.dodge_t, 0.14)
        self.assertEqual(g.player.invuln, 0)                         # sıyrılma dokunulmazlık vermez


class PowerAndTarget(unittest.TestCase):
    def test_every_special_defined(self):
        for iid, info in ITEMS.items():
            if info.get("cat") == "weapon" and info.get("special"):
                self.assertIn(info["special"], SPECIALS, iid)

    def test_power_cost_cooldown(self):
        g = fresh()
        hold(g, "steel_war_axe")
        a = enemy(g)
        st0 = g.health.stamina
        self.assertTrue(g.power_attack())
        self.assertLess(g.health.stamina, st0)
        self.assertLess(a.hp, 999)
        self.assertFalse(g.power_attack())                           # bekleme süresi

    def test_cleave_hits_several(self):
        g = fresh()
        hold(g, "steel_heavy_sword")
        a, b = enemy(g, dx=30), enemy(g, dx=26)
        b.y += 20
        g.power_attack()
        self.assertLess(a.hp, 999)
        self.assertLess(b.hp, 999)

    def test_flurry_bleeds(self):
        g = fresh()
        hold(g, "steel_dual_daggers")
        a = enemy(g)
        for _ in range(6):
            g.power_cd = 0
            g.health.stamina = 100
            g.power_attack()
            if "bleed" in a.__dict__.get("st", {}):
                break
        self.assertIn("bleed", a.st)

    def test_charged_shot_pierces(self):
        g = fresh()
        hold(g, "long_bow")
        g.inventory.add("arrow", 5)
        es = [enemy(g, dx=60 + i * 40) for i in range(3)]
        g.power_attack()
        for _ in range(60):
            g.update_projectiles(0.02)
        self.assertGreaterEqual(sum(1 for e in es if e.hp < 999), 2)

    def test_target_lock(self):
        g = fresh()
        hold(g, "steel_sword")
        far = enemy(g, dx=-60)
        enemy(g, dx=40)
        g.cycle_target()
        g.cycle_target()
        self.assertEqual(g.lock_uid, far.uid)
        g.face_lock()
        self.assertLess(g.player.facing[0], 0)


class Runes(unittest.TestCase):
    def test_registry(self):
        for k in RUNES:
            for lvl in (1, 2, 3):
                self.assertIn(rune_id(k, lvl), ITEMS)

    def test_rules(self):
        meta = {"r": 3}
        self.assertIsNone(can_socket("steel_sword", meta, "rune_fire"))
        meta["sk"] = ["rune_fire"]
        self.assertIsNotNone(can_socket("steel_sword", meta, "rune_fire_2"))      # aynı rün iki kez yok
        self.assertIsNotNone(can_socket("steel_sword", meta, "rune_ice"))         # tek element rünü
        self.assertIsNone(can_socket("steel_sword", meta, "rune_power"))
        self.assertIsNotNone(can_socket("steel_sword", {"r": 0}, "rune_power"))   # sıradan: yuva yok
        self.assertIsNotNone(can_socket("steel_chest", {"r": 2}, "rune_power"))   # güç rünü zırha değil

    def test_weapon_and_armor_effects(self):
        g = fresh()
        hold(g, "steel_sword")
        s = g.inventory.slots[g.hotbar_index]
        g._ensure_meta(s)["r"] = 3
        d0 = g.attack_stats()["damage"]
        g.inventory.add("rune_power_3", 1)
        g.socket_rune(("inv", g.hotbar_index), next(i for i, x in enumerate(g.inventory.slots)
                                                     if x and x[0] == "rune_power_3"))
        self.assertAlmostEqual(g.attack_stats()["damage"], d0 * 1.2, places=3)
        equip(g, "steel_chest")
        ch = g.equipment["chest"]
        g._ensure_meta(ch)["r"] = 2
        g.inventory.add("rune_fire_2", 1)
        g.socket_rune(("eq", "chest"), next(i for i, x in enumerate(g.inventory.slots)
                                             if x and x[0] == "rune_fire_2"))
        self.assertAlmostEqual(g.resist_type("fire"), 0.1, places=3)
        self.assertTrue(g.unsocket_rune(("eq", "chest"), 0))
        self.assertEqual(g.inventory.count("rune_fire_2"), 1)

    def test_merge_recipe(self):
        from game.recipes import RECIPE_BY_ID
        r = RECIPE_BY_ID["rn_fire_2"]
        self.assertEqual(r["needs"]["rune_fire"], 3)


class Quality(unittest.TestCase):
    def test_upgrade_until_legendary(self):
        g = fresh()
        g.rules["creative"] = True
        hold(g, "steel_sword")
        w = ("inv", g.hotbar_index)
        for _ in range(6):
            g.upgrade_quality(w)
        self.assertEqual(EQ.meta_of(g.inventory.slots[g.hotbar_index])["r"], 4)   # Benzersiz yalnız boss

    def test_cost_required(self):
        g = fresh()
        hold(g, "steel_sword")
        self.assertFalse(g.upgrade_quality(("inv", g.hotbar_index)))


class Potions(unittest.TestCase):
    def test_purify_and_resist(self):
        g = fresh()
        g.add_status("poison")
        g.add_status("curse")
        g.inventory.add("purify_potion", 1)
        g.drink_potion(next(i for i, s in enumerate(g.inventory.slots) if s and s[0] == "purify_potion"))
        self.assertEqual(g.pstatus, {})
        g.inventory.add("fire_resist_potion", 1)
        g.drink_potion(next(i for i, s in enumerate(g.inventory.slots) if s and s[0] == "fire_resist_potion"))
        self.assertAlmostEqual(g.resist_type("fire"), 0.3, places=3)
        self.assertEqual(len(COMBAT_POTIONS), 7)


class Enemies(unittest.TestCase):
    def test_enemy_casts(self):
        g = fresh()
        a = enemy(g, "ember_lizard", dx=150)
        for _ in range(100):
            g.enemy_magic_tick(0.1)
            if g.projectiles:
                break
        self.assertTrue(g.projectiles)
        self.assertEqual(g.projectiles[-1]["dtype"], "fire")

    def test_enemy_evades_sometimes(self):
        g = fresh()
        a = enemy(g, "jaguar")
        n = sum(1 for _ in range(200) if g.enemy_evades(a))
        self.assertTrue(20 < n < 120)

    def test_golem_shell(self):
        from game.bosses import Boss
        g = fresh()
        b = Boss("stone_golem", g.player.x + 40, g.player.y)
        b.shell_t = 5.0
        self.assertEqual(g.boss_defense_mult(b, "slash"), 0.2)
        self.assertEqual(g.boss_defense_mult(b, "blunt"), 1.0)
        self.assertEqual(set(BOSS_DEFENSE), {"stone_golem", "spider_queen", "ember_wyrm"})


class Specialization(unittest.TestCase):
    def test_levels_and_bonus(self):
        g = fresh()
        self.assertEqual(len(BRANCHES), 9)
        g.spec_gain("ranged", BR_XP[3])
        self.assertEqual(g.spec_level("ranged"), 3)
        self.assertAlmostEqual(g.spec_bonus("dmg", "long_bow"), 0.09)

    def test_requirement_penalty(self):
        g = fresh()
        self.assertTrue(g.req_note("steel_great_axe"))
        self.assertAlmostEqual(g.spec_bonus("dmg", "steel_great_axe"), -0.25)
        g.spec_gain("heavy", BR_XP[2])
        self.assertEqual(g.req_note("steel_great_axe"), "")

    def test_actions_give_xp(self):
        g = fresh()
        hold(g, "steel_sword")
        enemy(g)
        g.player.action_cd = 0
        g.interact()
        self.assertGreater(g.spec_xp.get("melee", 0), 0)


class SaveAndMultiplayer(unittest.TestCase):
    def test_saved(self):
        g = fresh()
        g.spec_gain("shield", 30)
        g2 = Game.from_save(json.loads(json.dumps(g.to_save())))
        self.assertEqual(g2.spec_level("shield"), g.spec_level("shield"))

    def test_rpc_table_and_guest_state(self):
        from game.net.session import HostSession
        for k in ("cast", "power", "target", "spell_up", "quick", "socket", "unsocket", "quality"):
            self.assertIn(k, HostSession.RPC)
        g = fresh()
        a = g.new_guest("M", "t")
        g.run_as(a, g.spec_gain, "melee", 15)
        self.assertEqual(g.spec_xp.get("melee", 0), 0)
        self.assertGreater(g.actor_state(a, "spec_xp")["melee"], 0)


if __name__ == "__main__":
    unittest.main()
