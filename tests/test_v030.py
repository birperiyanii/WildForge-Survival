"""v0.3.0 testleri (PDF §24'teki 32 madde). Çalıştır: python -m unittest tests.test_v030"""

import math
import os
import sys
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from game.biomes import GRASS, LAND_WALK
from game.bosses import BOSSES, Boss, BOSS_BALANCE, ATTACKS, scale
from game.config import TILE
from game.entities import Animal, SPECS
from game.equipment import (STATION_DEFS, MATERIALS, WEAPON_TYPES, ARMOR_PIECES, ACCESSORIES, POTIONS, RARITY,
                            TRAITS, EQUIP_SLOTS, MAX_BUFFS, meta_of, new_meta, upgrade_options, max_level)
from game.game_state import Game
from game.inventory import Inventory
from game.items import ITEMS
from game.ores import ORES
from game.recipes import RECIPES, RECIPE_BY_ID, STATIONS
from game.world import OBJ_SPECS, STRUCTURES


def clear_game(mode="infinite", seed=21):
    g = Game(seed=seed, mode=mode)
    g.animals.animals = []
    p = g.player
    tx, ty = int(p.x // TILE), int(p.y // TILE)
    t39 = g.terrain() if hasattr(g, "terrain") else None
    if t39 is not None:                      # 1.0.0.3.9: bu denemeler düz zeminde (yapılar yalnız düz zemine konur)
        t39.flat |= {((tx >> 4) + i, (ty >> 4) + j) for i in range(-3, 4) for j in range(-3, 4)}
        t39.invalidate()
    for y in range(ty - 6, ty + 7):
        for x in range(tx - 6, tx + 7):
            for lay in (g.world.tile_obj, g.world.floors):
                oid = lay.get((x, y))
                if oid and oid in g.world.objects:
                    g.world.remove_object(g.world.objects[oid])
            g.world.set_tile(x, y, GRASS)
    g.time = 0.5
    return g


def place_stations(g, kinds):
    p = g.player
    tx, ty = int(p.x // TILE), int(p.y // TILE)
    spots = [(tx - 2, ty), (tx + 2, ty), (tx, ty + 2), (tx, ty - 2), (tx - 2, ty + 2), (tx + 2, ty + 2),
             (tx - 2, ty - 2), (tx + 2, ty - 2), (tx - 1, ty + 2), (tx + 1, ty - 2), (tx - 2, ty + 1), (tx + 2, ty - 1)]
    for k, (x, y) in zip(kinds, spots):
        g.world.place(k, x, y)


def give(g, **items):
    for k, n in items.items():
        g.inventory.add(k, n)


def finish(g):
    # v1.0.0.3.6: istasyon işleri istasyonun kendi kuyruğunda bekler
    for _ in range(200):
        g.update_crafting(0.5)
        if not g.craft_queue and not g.__dict__.get("_st_live"):
            break


def equip_hand(g, item, meta=None):
    if not any(s and s[0] == item for s in g.inventory.slots[:6]):
        g.inventory.slots[0] = None
        g.inventory.slots[0] = [item, 1, (meta or {}).get("md", ITEMS[item]["durability"])] + ([meta] if meta else [])
        g.hotbar_index = 0
    else:
        g.hotbar_index = [i for i, s in enumerate(g.inventory.slots[:6]) if s and s[0] == item][0]
    g.inventory._changed()


def kill_all_near(g):
    g.animals.animals = []


class TestCrafting(unittest.TestCase):
    def test_01_stations_placeable(self):
        self.assertEqual(len(STATION_DEFS), 13)    # v1.0.0.3.7: + Asa Tezgâhı
        g = clear_game()
        kinds = [k for k in STATION_DEFS if k != "workbench"]
        for k in kinds:
            self.assertIn(k, ITEMS)
            self.assertEqual(ITEMS[k]["cat"], "placeable")
            self.assertIn(k, OBJ_SPECS)
            self.assertIn(k, STRUCTURES)
            self.assertIn("st_" + k, RECIPE_BY_ID)
        p = g.player
        tx, ty = int(p.x // TILE), int(p.y // TILE)
        for i, k in enumerate(kinds):
            g.inventory.slots[0] = [k, 1]
            g.hotbar_index = 0
            p.x, p.y = (tx + i * 2 + 0.5) * TILE - 0 * TILE, (ty + 0.5) * TILE
            g.world.ensure_chunks(p.x, p.y, 2, 3, budget=99)
            p.dir, p.facing = "up", (0, 1)
            fx, fy = g.front_tile()
            g.world.set_tile(fx, fy, GRASS)
            o = g.world.obj_at(fx, fy)
            if o:
                g.world.remove_object(o)
            self.assertTrue(g.place_selected(), k)
            self.assertEqual(g.world.obj_at(fx, fy)["kind"], k)
            self.assertTrue(g.near_station(k))
            g.open_craft = False
            g._interact_object(g.world.obj_at(fx, fy))
            self.assertEqual(g.open_craft, k)                  # istasyonun kendi arayüzü

    def test_02_recipes_require_materials(self):
        g = clear_game()
        place_stations(g, ["furnace"])
        self.assertEqual(g.craft_status("smelt_iron_ingot"), "materials")
        self.assertFalse(g.craft("smelt_iron_ingot"))
        self.assertEqual(g.craft_queue, [])
        give(g, iron_ore=2, coal=1)
        self.assertEqual(g.craft_status("smelt_iron_ingot"), "ok")
        g2 = clear_game()
        give(g2, iron_ore=2, coal=1)
        self.assertEqual(g2.craft_status("smelt_iron_ingot"), "station")
        for r in RECIPES:
            for k in list(r["needs"]) + [r["out"]]:
                self.assertIn(k, ITEMS, r["id"])
            self.assertIn(r["station"], STATIONS, r["id"])

    def test_03_ores_connected(self):
        used = set()
        for r in RECIPES:
            used.update(r["needs"])
        for oid in ORES:
            self.assertIn(oid, used, oid)                     # her maden bir tarifte kullanılıyor

    def test_04_ingots_and_alloys(self):
        g = clear_game()
        place_stations(g, ["furnace", "crystal_table", "stonecutter"])
        give(g, copper_ore=4, tin_ore=2, iron_ore=4, coal=10, silver_ore=4, gold_ore=2, crystal_ore=1, amethyst=1,
             starstone=1)
        for rid in ("smelt_copper_ingot", "smelt_copper_ingot", "smelt_tin_ingot", "alloy_bronze"):
            self.assertTrue(g.craft(rid), rid)
            finish(g)
        self.assertEqual(g.inventory.count("bronze_ingot"), 2)
        for rid in ("smelt_iron_ingot", "smelt_iron_ingot", "alloy_steel"):
            self.assertTrue(g.craft(rid), rid)
            finish(g)
        self.assertEqual(g.inventory.count("steel_ingot"), 1)
        for rid in ("smelt_silver_ingot", "smelt_silver_ingot", "smelt_gold_ingot"):
            self.assertTrue(g.craft(rid), rid)
            finish(g)
        give(g, copper_ingot=1)
        for rid in ("alloy_silver", "alloy_gold", "refine_crystal"):
            self.assertTrue(g.craft(rid), rid)
            finish(g)
        give(g, silver_alloy=1)
        self.assertTrue(g.craft("alloy_crystal"))
        finish(g)
        give(g, gold_alloy=1)
        self.assertTrue(g.craft("alloy_star"))
        finish(g)
        self.assertEqual(g.inventory.count("star_alloy"), 1)
        # alaşımlar farklı kullanım değerleri taşır
        self.assertLess(ITEMS["bronze_sword"]["damage"], ITEMS["steel_sword"]["damage"])
        self.assertLess(ITEMS["steel_sword"]["damage"], ITEMS["crystal_sword"]["damage"])
        self.assertLess(ITEMS["crystal_sword"]["damage"], ITEMS["star_sword"]["damage"])

    def test_05_recipe_discovery_saved(self):
        g = clear_game()
        self.assertEqual(g.craft_status("w_star_sword"), "locked")
        self.assertEqual(g.craft_status("w_golem_hammer"), "locked")
        g.inventory.add("recipe_scroll", 3)
        idx = [i for i, s in enumerate(g.inventory.slots) if s and s[0] == "recipe_scroll"][0]
        g.use_scroll(idx)
        first = set(g.unlocked)
        self.assertIn("miner_lantern", first)                 # önce erken aşama
        self.assertFalse(any(RECIPE_BY_ID[r].get("boss") for r in first))
        g2 = Game.from_save(g.to_save())
        self.assertEqual(g2.unlocked, g.unlocked)

    def test_06_inventory_and_chest(self):
        g = clear_game()
        meta = new_meta("steel_sword", rarity=3, rng=g.rng)
        meta["lvl"] = 2
        g.inventory.add("steel_sword", 1, meta=meta)
        idx = [i for i, s in enumerate(g.inventory.slots) if s and s[0] == "steel_sword"][0]
        chest = g.world.place("chest", int(g.player.x // TILE) + 1, int(g.player.y // TILE))
        inv = g.chest_inventory(chest)
        g.inventory.transfer_slot_to(idx, inv)
        g.store_chest(chest, inv)
        self.assertEqual(g.inventory.count("steel_sword"), 0)
        back = g.chest_inventory(chest)
        s = [x for x in back.slots if x][0]
        self.assertEqual(meta_of(s)["r"], 3)
        self.assertEqual(meta_of(s)["lvl"], 2)
        g2 = Game.from_save(g.to_save())
        s2 = [x for x in g2.chest_inventory(g2.world.objects[chest["id"]]).slots if x][0]
        self.assertEqual(meta_of(s2), meta_of(s))
        # yığın kuralları: ekipman yığınlanmaz, külçe yığınlanır
        inv2 = Inventory(4)
        inv2.add("steel_sword", 2)
        self.assertEqual(sum(1 for x in inv2.slots if x), 2)
        inv2 = Inventory(4)
        inv2.add("iron_ingot", 30)
        self.assertEqual(sum(1 for x in inv2.slots if x), 1)


class TestEquipment(unittest.TestCase):
    def test_07_all_weapon_types(self):
        subs = {ITEMS[i]["sub"] for i in ITEMS if ITEMS[i]["cat"] == "weapon" and ITEMS[i].get("sub")}
        self.assertTrue({"sword", "war_axe", "dagger", "spear", "hammer", "bow", "crossbow", "spell_staff"} <= subs)  # v1.0.0.3.6 asalar büyü yapar
        self.assertLess(ITEMS["steel_dagger"]["cd"], ITEMS["steel_sword"]["cd"])
        self.assertLess(ITEMS["steel_sword"]["cd"], ITEMS["steel_war_axe"]["cd"])
        self.assertGreater(ITEMS["steel_spear"]["reach"], ITEMS["steel_sword"]["reach"])
        self.assertGreater(ITEMS["steel_hammer"]["damage"], ITEMS["steel_war_axe"]["damage"])
        self.assertGreater(ITEMS["steel_crossbow"]["damage"], ITEMS["wood_bow"]["damage"])
        for wid in ("steel_sword", "steel_war_axe", "steel_dagger", "steel_spear", "steel_hammer"):
            g = clear_game()
            equip_hand(g, wid)
            p = g.player
            wolf = Animal("wolf", p.x, p.y + 30, g.rng)
            wolf.hp = 999
            g.animals.animals = [wolf]
            p.dir, p.facing = "up", (0, 1)
            p.action_cd = 0
            g.interact()
            self.assertLess(wolf.hp, 999, wid)
        g = clear_game()
        from game.v110 import enemies as _en                          # v1.1.0: kurt mermiden kaçabilir
        _dodge = _en.PROFILES["wolf"].get("dodge")
        _en.PROFILES["wolf"]["dodge"] = 0
        self.addCleanup(_en.PROFILES["wolf"].__setitem__, "dodge", _dodge)
        for wid, ammo in (("wood_bow", "arrow"), ("steel_crossbow", "bolt"), ("crystal_staff", None)):
            equip_hand(g, wid)
            if ammo:
                g.inventory.add(ammo, 5)
            p = g.player
            wolf = Animal("wolf", p.x, p.y + 150, g.rng)
            wolf.hp = 999
            g.animals.animals = [wolf]
            p.dir, p.facing = "up", (0, 1)
            p.action_cd = 0
            g.health.stamina = 100
            g.interact()
            self.assertTrue(g.projectiles, wid)
            for _ in range(30):
                g.update_projectiles(0.05)
            self.assertLess(wolf.hp, 999, wid)
            if ammo:
                self.assertEqual(g.inventory.count(ammo), 4)

    def test_08_armor_equip(self):
        g = clear_game()
        for piece in ("steel_helmet", "steel_chest", "steel_gloves", "steel_pants", "steel_boots"):
            g.inventory.add(piece, 1, meta=new_meta(piece, rarity=0))
        d0 = g.defense()
        for piece in ("steel_helmet", "steel_chest", "steel_gloves", "steel_pants", "steel_boots"):
            idx = [i for i, s in enumerate(g.inventory.slots) if s and s[0] == piece][0]
            self.assertTrue(g.equip(idx))
        self.assertEqual({k for k, v in g.equipment.items() if v}, {"head", "chest", "hands", "legs", "feet"})
        self.assertGreater(g.defense(), d0 + 15)
        self.assertEqual(g.inventory.count("steel_chest"), 0)
        g.inventory.add("leather_chest", 1, meta=new_meta("leather_chest", rarity=0))
        idx = [i for i, s in enumerate(g.inventory.slots) if s and s[0] == "leather_chest"][0]
        g.equip(idx)
        self.assertEqual(g.equipment["chest"][0], "leather_chest")
        self.assertEqual(g.inventory.count("steel_chest"), 1)         # eskisi envantere döner
        self.assertGreater(g.resist("res_cold"), 0)                   # deri: soğuk koruması
        self.assertTrue(g.unequip("head"))
        self.assertIsNone(g.equipment["head"])

    def test_09_shield_block(self):
        g = clear_game()
        p = g.player
        p.health = 100
        p.damage(20, "Kurt saldırısı")
        plain = 100 - p.health
        g.inventory.add("steel_shield", 1)
        idx = [i for i, s in enumerate(g.inventory.slots) if s and s[0] == "steel_shield"][0]
        g.equip(idx)
        g.set_blocking(True)
        self.assertTrue(g.blocking)
        p.health = 100
        p.invuln = 0
        st0 = g.health.stamina
        dur0 = g.equipment["offhand"][2]
        if hasattr(g, "def110"):
            g.def110["guard_t"] = 1.0          # v1.1.0: kalkanı kaldırdığın an mükemmel blok olur; burada normal blok

        p.damage(20, "Kurt saldırısı")
        self.assertLess(100 - p.health, plain * 0.4)
        self.assertLess(g.health.stamina, st0)
        self.assertEqual(g.equipment["offhand"][2], dur0 - 1)
        g.set_blocking(False)
        p.health, p.invuln = 100, 0
        p.damage(20, "Kurt saldırısı")
        # v1.0.0.3.6 (kullanıcı): kalkan takılıyken savunma kendiliğinden olur, düğme gerekmez
        self.assertLess(100 - p.health, plain * 0.6)
        g.equipment["offhand"] = None
        p.health, p.invuln = 100, 0
        p.damage(20, "Kurt saldırısı")
        self.assertAlmostEqual(100 - p.health, plain, places=3)       # kalkansız engel yok

    def test_10_durability(self):
        g = clear_game()
        equip_hand(g, "steel_sword")
        dur0 = g.inventory.slots[0][2]
        p = g.player
        wolf = Animal("wolf", p.x, p.y + 30, g.rng)
        wolf.hp = 9999
        g.animals.animals = [wolf]
        p.dir, p.facing = "up", (0, 1)
        for _ in range(5):
            p.action_cd = 0
            g.interact()
        self.assertEqual(g.inventory.slots[0][2], dur0 - 5)
        g.inventory.add("steel_chest", 1)
        idx = [i for i, s in enumerate(g.inventory.slots) if s and s[0] == "steel_chest"][0]
        g.equip(idx)
        d0 = g.equipment["chest"][2]
        for _ in range(4):
            p.invuln = 0
            p.health = 100
            p.damage(10, "Kurt saldırısı")
        self.assertEqual(g.equipment["chest"][2], d0 - 4)
        g.equipment["chest"][2] = 0
        self.assertEqual(g.defense(), 0)                              # kırık zırh korumaz

    def test_11_repair(self):
        g = clear_game()
        place_stations(g, ["anvil"])
        meta = new_meta("steel_sword", rarity=2, rng=g.rng)
        meta["tr"] = {"dmg": 0.12}
        g.inventory.add("steel_sword", 1, dur=10, meta=meta)
        idx = [i for i, s in enumerate(g.inventory.slots) if s and s[0] == "steel_sword"][0]
        st, cost = g.repair_status(("inv", idx))
        self.assertEqual(st, "materials")
        self.assertEqual(cost, {"steel_ingot": 4})
        give(g, steel_ingot=4)
        self.assertTrue(g.repair(("inv", idx)))
        s = g.inventory.slots[idx]
        self.assertEqual(s[2], meta["md"])
        self.assertEqual(meta_of(s)["tr"], {"dmg": 0.12})            # kimlik ve nitelik korunur
        self.assertEqual(g.inventory.count("steel_ingot"), 0)
        self.assertEqual(g.repair_status(("inv", idx))[0], "full")     # tam eşya tamir edilmez (istismar yok)
        self.assertEqual(g.inventory.count("steel_sword"), 1)

    def test_12_upgrade_choice(self):
        g = clear_game()
        place_stations(g, ["anvil"])
        g.inventory.add("steel_sword", 1, meta=new_meta("steel_sword", rarity=0))
        idx = [i for i, s in enumerate(g.inventory.slots) if s and s[0] == "steel_sword"][0]
        where = ("inv", idx)
        self.assertEqual(g.can_upgrade(where), "materials")
        give(g, steel_ingot=20, coal=10)
        s = g.inventory.slots[idx]
        opts = upgrade_options(s[0], meta_of(s))
        self.assertEqual(len(opts), 3)
        self.assertEqual(opts, upgrade_options(s[0], meta_of(s)))     # deterministik
        bad = [t for t in TRAITS if t not in opts][0]
        self.assertFalse(g.upgrade(where, bad))                       # sunulmayan nitelik seçilemez
        dmg0 = g.inventory.slots[0][0] and None
        before = dict(meta_of(s).get("tr", {}))
        self.assertTrue(g.upgrade(where, opts[0]))
        m = meta_of(g.inventory.slots[idx])
        self.assertEqual(m["lvl"], 1)
        self.assertEqual(len(m["tr"]), len(before) + (0 if opts[0] in before else 1))   # yalnızca biri
        while g.can_upgrade(where) == "ok":
            g.upgrade(where, upgrade_options(s[0], meta_of(g.inventory.slots[idx]))[0])
        self.assertEqual(g.can_upgrade(where), "max")
        self.assertEqual(meta_of(g.inventory.slots[idx])["lvl"], max_level("steel_sword", meta_of(g.inventory.slots[idx])))

    def test_13_accessory_slots(self):
        g = clear_game()
        for a in ("sapphire_ring", "sapphire_ring", "ruby_ring", "amethyst_necklace", "silver_bracelet"):
            g.inventory.add(a, 1)
        for a in ("sapphire_ring",):
            idx = [i for i, s in enumerate(g.inventory.slots) if s and s[0] == a][0]
            self.assertTrue(g.equip(idx))
        idx = [i for i, s in enumerate(g.inventory.slots) if s and s[0] == "sapphire_ring"][0]
        self.assertFalse(g.equip(idx))                               # aynı yüzükten ikisi olmaz
        idx = [i for i, s in enumerate(g.inventory.slots) if s and s[0] == "ruby_ring"][0]
        self.assertTrue(g.equip(idx))
        self.assertAlmostEqual(g.resist("res_cold"), 0.3)
        self.assertAlmostEqual(g.resist("res_heat"), 0.3)
        idx = [i for i, s in enumerate(g.inventory.slots) if s and s[0] == "silver_bracelet"][0]
        g.equip(idx)
        self.assertAlmostEqual(g.move_bonus(), 0.05)
        rings = [g.equipment["ring1"], g.equipment["ring2"]]
        self.assertTrue(all(rings))
        # yüzük yuvaları dolu: yeni yüzük eskisinin yerine geçer, ikiden fazla olmaz
        g.inventory.add("emerald_ring", 1)
        idx = [i for i, s in enumerate(g.inventory.slots) if s and s[0] == "emerald_ring"][0]
        g.equip(idx)
        n_rings = sum(1 for k in ("ring1", "ring2") if g.equipment[k])
        self.assertEqual(n_rings, 2)
        # soğuk direnci gerçekten vücut sıcaklığını korur
        g.health.body_temp = 37
        g.surface.biome_at = lambda *a: "snowy_mountains"
        g._biome = "snowy_mountains"


class TestAlchemy(unittest.TestCase):
    def test_14_potions_craftable(self):
        g = clear_game()
        place_stations(g, ["alchemy"])
        for pid, pt in POTIONS.items():
            for k, n in pt["needs"].items():
                g.inventory.add(k, n)
            rid = pt.get("rid", "p_" + pid)                  # v1.0.0.3.7 sıvı iksirleri kendi tarifinde
            self.assertEqual(g.craft_status(rid), "ok", pid)
            self.assertTrue(g.craft(rid))
            finish(g)
            self.assertGreaterEqual(g.inventory.count(pid), 1, pid)

    def test_15_potion_effects(self):
        g = clear_game()
        p = g.player
        def drink(pid):
            g.inventory.add(pid, 1)
            g.hotbar_index = [i for i, s in enumerate(g.inventory.slots[:6]) if s and s[0] == pid][0] \
                if any(s and s[0] == pid for s in g.inventory.slots[:6]) else self._to_hotbar(g, pid)
            return g.use_selected()
        p.health = 40
        drink("health_potion")
        self.assertEqual(p.health, 80)
        p.health = 40
        drink("health_potion")
        self.assertEqual(p.health, 40)                                # bekleme süresi
        d0 = g.defense()
        drink("ironskin_potion")
        self.assertEqual(g.defense(), d0 + 10)
        s0 = g.attack_stats()["damage"]
        drink("strength_potion")
        self.assertNotIn("def", g.buffs)                              # aynı gruptan (savaş) yalnızca biri
        self.assertAlmostEqual(g.attack_stats()["damage"], s0 * 1.25, places=3)
        l0 = g.player_light()
        drink("vision_potion")
        self.assertGreater(g.player_light() + g.stat("light"), l0)
        for _ in range(int(95 / 0.1)):
            g.update_combat(0.1)
        self.assertNotIn("dmg", g.buffs)                             # süre doldu

    def _to_hotbar(self, g, pid):
        i = [k for k, s in enumerate(g.inventory.slots) if s and s[0] == pid][0]
        g.inventory.swap(i, 5)
        return 5

    def test_16_cures_integrate(self):
        g = clear_game()
        g.health.add("poison")
        g.health.add("infection")
        for pid in ("strong_antidote", "cure_potion"):
            g.inventory.slots[5] = [pid, 1]
            g.hotbar_index = 5
            g.use_selected()
        self.assertFalse(g.health.has("poison"))
        self.assertFalse(g.health.has("infection"))
        self.assertGreater(g.resist("res_poison"), 0.5)               # süreli zehir direnci
        g.health.conditions.clear()
        g.player.hunger = 50
        g.inventory.slots[5] = ["toxic_mushroom", 1]
        g.hotbar_index = 5
        g.buffs.clear()
        g.use_selected()
        self.assertTrue(g.health.has("poison"))                       # zararlı madde zarar verir

    def test_17_buffs_do_not_stack(self):
        g = clear_game()
        for pid in ("strength_potion", "strength_potion"):
            g.inventory.slots[5] = [pid, 1]
            g.hotbar_index = 5
            g.use_selected()
        self.assertEqual(g.buffs["dmg"][0], 0.25)                      # değer birikmez, süre yenilenir
        for pid in ("warmth_potion", "cooling_potion", "vision_potion", "stamina_tonic"):
            g.inventory.slots[5] = [pid, 1]
            g.hotbar_index = 5
            g.use_selected()
        self.assertLessEqual(len(g.buffs), MAX_BUFFS)


class TestCombat(unittest.TestCase):
    def test_18_attack_dodge_defend(self):
        g = clear_game()
        p = g.player
        g.health.stamina = 100
        x0 = p.x
        p.dir, p.facing = "right", (1, 0)
        self.assertTrue(g.dodge(1.0, 0.0))
        self.assertGreater(p.invuln, 0)
        for _ in range(6):
            g.update_combat(0.05)
        self.assertGreater(p.x - x0, 60)
        self.assertFalse(g.dodge(1, 0))                              # bekleme süresi
        p.invuln = 0
        g.dodge_t = 0.1
        h0 = p.health
        p.damage(30, "Kurt saldırısı")
        self.assertEqual(p.health, h0)                                # kaçınırken hasar yok

    def test_19_range_and_direction(self):
        g = clear_game()
        equip_hand(g, "steel_sword")
        p = g.player
        behind = Animal("wolf", p.x, p.y - 30, g.rng)
        far = Animal("wolf", p.x, p.y + 140, g.rng)
        behind.hp = far.hp = 999
        g.animals.animals = [behind, far]
        p.dir, p.facing = "up", (0, 1)
        p.action_cd = 0
        g.interact()
        self.assertEqual(behind.hp, 999)                             # arkadaki vurulmaz
        self.assertEqual(far.hp, 999)                                # menzil dışı
        equip_hand(g, "steel_spear")
        near = Animal("wolf", p.x, p.y + 75, g.rng)
        near.hp = 999
        g.animals.animals = [near]
        p.action_cd = 0
        g.interact()
        self.assertLess(near.hp, 999)                                # mızrak uzaktan erişir
        equip_hand(g, "steel_sword")
        near.hp = 999
        p.action_cd = 0
        g.interact()
        self.assertEqual(near.hp, 999)                               # kılıç oraya yetişmez

    def test_20_enemy_ai_styles(self):
        g = clear_game()
        p = g.player
        bear = Animal("bear", p.x + 34, p.y, g.rng)
        bear.grudge, bear.angry = 30.0, 30.0                          # 1.0.0.4: gerçek hayvan ancak vurulunca saldırır
        g.animals.animals = [bear]
        h0 = p.health
        g.update(0.05)
        g.update(0.05)
        self.assertGreater(bear.windup, 0)                            # önce uyarı (ağır darbe hazırlığı)
        self.assertEqual(p.health, h0)
        for _ in range(20):
            g.update(0.05)
        self.assertLess(p.health, h0)
        g2 = clear_game()
        p2 = g2.player
        sp = Animal("cave_spider", p2.x + 200, p2.y, g2.rng)
        sp.angry = 10
        g2.animals.animals = [sp]
        for _ in range(10):
            g2.update(0.05)
        self.assertTrue(any(pr["owner"] == "enemy" for pr in g2.projectiles) or g2.slow_t > 0)   # uzaktan saldırı
        g3 = clear_game()
        p3 = g3.player
        boar = Animal("boar", p3.x + 100, p3.y, g3.rng)
        boar.angry = boar.grudge = 10
        g3.animals.animals = [boar]
        g3.update(0.05)
        self.assertGreater(boar.charge, 0)                            # hücum
        g4 = clear_game(mode="peaceful")
        b4 = Animal("bear", g4.player.x + 34, g4.player.y, g4.rng)
        g4.animals.animals = [b4]
        h0 = g4.player.health
        for _ in range(30):
            g4.update(0.05)
        self.assertEqual(g4.player.health, h0)                        # barışçıl mod korunur
        w = Animal("wolf", g.player.x + 300, g.player.y, g.rng)
        w.hp = 3
        g.animals.animals = [w]
        g.animals.hit(w, 1)
        self.assertGreater(w.flee_timer, 0)                           # zayıflayınca geri çekilir

    def test_21_damage_and_armor_math(self):
        g = clear_game()
        p = g.player
        st = {"damage": 10, "crit": 0.0, "dtype": "blunt", "reach": 0, "range": 0, "cd": 0.5}
        dmg, crit, weak = g.roll_damage(st, SPECS["crystal_crawler"])
        self.assertAlmostEqual(dmg, 10 * 1.5 - 4)                     # zayıflık × − zırh
        st["dtype"] = "slash"
        dmg2, _, _ = g.roll_damage(st, SPECS["crystal_crawler"])
        self.assertAlmostEqual(dmg2, 10 * 0.7 - 4)
        st["crit"] = 1.0
        dmg3, crit, _ = g.roll_damage(st, SPECS["wolf"])
        self.assertTrue(crit)
        self.assertAlmostEqual(dmg3, 18.0)
        g.buffs["def"] = [25, 60]
        p.health, p.invuln = 100, 0
        p.damage(40, "Kurt saldırısı")
        self.assertAlmostEqual(100 - p.health, 40 * 100 / (100 + 4 * 25), places=3)
        g.buffs.clear()
        g.inventory.add("wyrm_scale_chest", 1)
        idx = [i for i, s in enumerate(g.inventory.slots) if s and s[0] == "wyrm_scale_chest"][0]
        g.equip(idx)
        p.health, p.invuln = 100, 0
        p.damage(20, "Lav yanığı")
        self.assertLessEqual(100 - p.health, 20 * 0.5 + 1e-6)          # çevresel direnç (v1.1.0 zırh malzemesi ek direnç verir)
        self.assertGreater(100 - p.health, 0)

    def test_22_loot(self):
        g = clear_game()
        equip_hand(g, "steel_hammer")
        p = g.player
        deer = Animal("deer", p.x, p.y + 28, g.rng)
        deer.hp = 1
        g.animals.animals = [deer]
        p.dir, p.facing = "up", (0, 1)
        p.action_cd = 0
        g.interact()
        self.assertFalse(deer.alive)
        items = {d["item"] for d in g.world.drops}
        self.assertIn("raw_meat", items)
        g.rng.seed(1)
        hides = 0
        for _ in range(40):
            b = Animal("boar", p.x, p.y + 28, g.rng)
            g.world.drops = []
            g._loot_animal(b)
            hides += any(d["item"] == "hide" for d in g.world.drops)
        self.assertGreater(hides, 20)


class TestBosses(unittest.TestCase):
    def _boss_game(self, bid, mode="infinite"):
        g = clear_game(mode)
        b = BOSSES[bid]
        p = g.player
        shrine = g.world.place(b["shrine"], int(p.x // TILE), int(p.y // TILE) + 3)
        for k, n in b["summon"].items():
            g.inventory.add(k, n)
        return g, shrine

    def test_23_encounter_start(self):
        for bid in BOSSES:
            g, shrine = self._boss_game(bid)
            g._interact_object(shrine)
            self.assertEqual(len(g.bosses), 1, bid)
            self.assertEqual(g.bosses[0].bid, bid)
            for k in BOSSES[bid]["summon"]:
                self.assertEqual(g.inventory.count(k), 0)            # adak alındı
            g._interact_object(shrine)
            self.assertEqual(len(g.bosses), 1)                       # aynı anda tek boss
        g, shrine = self._boss_game("stone_golem")
        g.inventory.remove("ancient_coin", 3)
        g._interact_object(shrine)
        self.assertEqual(g.bosses, [])                               # adaksız olmaz
        # dünyada karşılaşma noktaları üretiliyor
        from game.underground import CaveLayer
        L3 = CaveLayer(21, 3)
        self.assertTrue(any(L3.nest_at(x, y) for x in range(0, 640) for y in range(0, 640)))

    def test_24_phases(self):
        g, shrine = self._boss_game("spider_queen")
        g.try_summon(shrine)
        b = g.bosses[0]
        self.assertEqual(b.phase_attacks()[0], 0)
        b.hp = b.max_hp * 0.5
        idx, atks = b.phase_attacks()
        self.assertEqual(idx, 1)
        self.assertIn("summon", atks)
        b.hp = b.max_hp * 0.2
        idx, atks = b.phase_attacks()
        self.assertEqual(idx, 2)
        self.assertIn("lunge", atks)
        g.player.health = 1e9
        g.player.max_health = 1e9
        n0 = len(g.animals.animals)
        for _ in range(400):
            g.update(0.05)
            if len(g.animals.animals) > n0:
                break
        self.assertGreater(len(g.animals.animals), n0)                # son aşamada yavru çağırır
        g2, sh2 = self._boss_game("stone_golem")
        g2.try_summon(sh2)
        b2 = g2.bosses[0]
        p2 = g2.player
        p2.health = 1e9
        p2.max_health = 1e9
        b2.x, b2.y = p2.x, p2.y + 40
        for _ in range(60):
            g2.update(0.05)
            if b2.zones:
                break
        self.assertTrue(b2.zones)                                    # saldırıdan önce uyarı alanı

    def test_25_weakness(self):
        g, shrine = self._boss_game("stone_golem")
        g.try_summon(shrine)
        b = g.bosses[0]
        hammer = g.roll_damage({"damage": 20, "crit": 0, "dtype": "blunt"}, b.spec)[0]
        sword = g.roll_damage({"damage": 20, "crit": 0, "dtype": "slash"}, b.spec)[0]
        self.assertGreater(hammer, sword * 2)
        self.assertTrue(BOSSES["stone_golem"]["hint"])
        gw, sw = self._boss_game("ember_wyrm")
        gw.try_summon(sw)
        w = gw.bosses[0]
        energy = gw.roll_damage({"damage": 20, "crit": 0, "dtype": "energy"}, w.spec)[0]
        slash = gw.roll_damage({"damage": 20, "crit": 0, "dtype": "slash"}, w.spec)[0]
        self.assertGreater(energy, slash)

    def test_26_boss_loot(self):
        g, shrine = self._boss_game("stone_golem")
        g.try_summon(shrine)
        b = g.bosses[0]
        b.take_hit(1e6, "blunt", g)
        self.assertFalse(b.alive)
        items = {d["item"] for d in g.world.drops}
        self.assertIn("golem_core", items)
        self.assertIn("steel_hammer", items)                         # nadir ekipman (meta ile)
        drop = [d for d in g.world.drops if d["item"] == "steel_hammer"][0]
        self.assertGreaterEqual(drop["meta"]["r"], 2)
        self.assertIn("w_golem_hammer", g.unlocked)                  # özel tarif
        self.assertNotEqual(g.craft_status("w_golem_hammer"), "locked")

    def test_27_boss_progress_saved(self):
        g, shrine = self._boss_game("stone_golem")
        g.try_summon(shrine)
        g.bosses[0].take_hit(1e6, "blunt", g)
        g.update(0.05)
        self.assertEqual(g.bosses, [])
        data = g.to_save()
        g2 = Game.from_save(data)
        self.assertEqual(g2.boss_state["stone_golem"]["defeated"], 1)
        self.assertIn("w_golem_hammer", g2.unlocked)
        self.assertFalse(g2.boss_available("stone_golem"))           # yeniden doğma bekler
        g2.inventory.add("ancient_coin", 3)
        sh = g2.world.objects[shrine["id"]]
        g2._interact_object(sh)
        self.assertEqual(g2.bosses, [])
        g2.day += BOSSES["stone_golem"]["respawn_days"]
        g2._interact_object(sh)
        self.assertEqual(len(g2.bosses), 1)
        # çok oyunculu hazırlık: merkezi ölçek
        hp2, dmg2, rate2 = scale(2)
        self.assertGreater(hp2, 1)
        self.assertEqual(Boss("stone_golem", 0, 0, 2).max_hp, BOSSES["stone_golem"]["hp"] * hp2)


class TestGeneral(unittest.TestCase):
    def test_28_previous_features(self):
        g = clear_game()
        give(g, wood=5, fiber=5)
        self.assertEqual(g.craft_status("torch"), "ok")
        p = g.player
        equip_hand(g, "axe") if False else None
        g.inventory.add("club", 1)
        idx = [i for i, s in enumerate(g.inventory.slots) if s and s[0] == "club"][0]
        g.inventory.swap(idx, 0)
        g.hotbar_index = 0
        rabbit = Animal("rabbit", p.x, p.y + 26, g.rng)
        rabbit.hp = 1
        g.animals.animals = [rabbit]
        p.dir, p.facing = "up", (0, 1)
        p.action_cd = 0
        g.interact()
        self.assertFalse(rabbit.alive)                                # eski sopa da çalışıyor
        self.assertGreater(len(RECIPES), 100)

    def test_29_save_load(self):
        g = clear_game()
        g.inventory.add("steel_chest", 1, meta=new_meta("steel_chest", rarity=3, rng=g.rng))
        idx = [i for i, s in enumerate(g.inventory.slots) if s and s[0] == "steel_chest"][0]
        g.equip(idx)
        g.inventory.add("ruby_ring", 1)
        g.equip([i for i, s in enumerate(g.inventory.slots) if s and s[0] == "ruby_ring"][0])
        g.buffs["dmg"] = [0.25, 50.0]
        g.world.place("anvil", int(g.player.x // TILE) + 2, int(g.player.y // TILE))
        g.world.place("spike_trap", int(g.player.x // TILE) - 2, int(g.player.y // TILE))
        g.inventory.add("health_potion", 2)
        count_before = sum(s[1] for s in g.inventory.slots if s)
        g2 = Game.from_save(g.to_save())
        self.assertEqual(g2.equipment["chest"][0], "steel_chest")
        self.assertEqual(meta_of(g2.equipment["chest"])["r"], 3)
        self.assertEqual(g2.equipment["ring1"][0], "ruby_ring")
        self.assertEqual(g2.buffs["dmg"][0], 0.25)
        self.assertEqual(sum(s[1] for s in g2.inventory.slots if s), count_before)   # çoğalma/kayıp yok
        kinds = {o["kind"] for o in g2.world.objects.values()}
        self.assertTrue({"anvil", "spike_trap"} <= kinds)
        self.assertAlmostEqual(g2.defense(), g.defense())

    def test_30_touch_api(self):
        """Dokunmatik düğmelerin çağırdığı API: Vur (interact), Kullan (use_selected), Kaçın (dodge), Savun."""
        g = clear_game()
        p = g.player
        equip_hand(g, "steel_sword")
        w = Animal("wolf", p.x + 28, p.y, g.rng)
        w.hp = 999
        g.animals.animals = [w]
        p.dir, p.facing = "right", (1, 0)
        p.action_cd = 0
        g.interact_held = True
        g.update(0.05)
        self.assertLess(w.hp, 999)
        g.interact_held = False
        g.inventory.add("steel_shield", 1)
        g.equip([i for i, s in enumerate(g.inventory.slots) if s and s[0] == "steel_shield"][0])
        g.set_blocking(True)
        x0 = p.x
        g.update(0.2, 1.0, 0.0)
        moved_block = p.x - x0
        g.set_blocking(False)
        x0 = p.x
        g.update(0.2, 1.0, 0.0)
        self.assertLess(moved_block, p.x - x0)                        # savunurken yavaş
        self.assertTrue(g.dodge(1, 0))

    def test_31_playable(self):
        g = clear_game()
        g.inventory.add("steel_sword", 1)
        g.inventory.add("wood_bow", 1)
        g.inventory.add("arrow", 30)
        for i in range(1500):
            a = i / 50.0
            if i % 300 == 0:
                g.animals.animals.append(Animal("wolf", g.player.x + 120, g.player.y, g.rng))
            g.hotbar_index = (i // 200) % 6
            g.update(0.05, math.cos(a), math.sin(a), run=(i % 100 < 30))
            if i % 13 == 0:
                g.player.action_cd = 0
                g.interact()
            if i % 97 == 0:
                g.dodge(math.cos(a), math.sin(a))
            if g.dead:
                g.respawn()
        Game.from_save(g.to_save()).update(0.05)

    def test_32_performance(self):
        g = clear_game()
        p = g.player
        for k in range(40):
            g.animals.animals.append(Animal("wolf" if k % 2 else "cave_spider", p.x + 200 + k * 3, p.y + k * 5, g.rng))
        g.inventory.add("wood_bow", 1)
        g.inventory.add("arrow", 60)
        g.player.health = 1e9
        g.player.max_health = 1e9
        t0 = time.time()
        for i in range(200):
            g.update(0.05)
            if i % 5 == 0:
                g.projectiles.append({"x": p.x, "y": p.y, "vx": 400, "vy": 0, "left": 300, "owner": "player",
                                      "kind": "bow", "st": {"damage": 1, "crit": 0, "dtype": "pierce"}, "fx": None})
        per = (time.time() - t0) / 200
        self.assertLess(per, 0.02, per)                               # masaüstü: kare başına < 20 ms
        self.assertLess(len(g.projectiles), 60)


if __name__ == "__main__":
    unittest.main(verbosity=2)
