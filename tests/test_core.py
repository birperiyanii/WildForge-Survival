"""Oyun mantığı testleri (Kivy gerektirmez).  Çalıştırma:  python -m unittest -v"""

import math
import os
import random
import sys
import tempfile
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from game import config as C
from game.items import ITEMS
from game.config import TILE
from game.game_state import Game
from game.inventory import Inventory
from game.save import write_save, read_save
from game.world import World, WATER_TILES, GRASS, FOREST
from game.entities import Animal


def place_next_to(g, kind, state=""):
    """Oyuncunun önüne (sağına) belirli bir nesne yerleştirir."""
    p = g.player
    p.dir, p.facing = "right", (1, 0)
    tx, ty = int(p.x // TILE) + 1, int(p.y // TILE)
    old = g.world.obj_at(tx, ty)
    if old:
        g.world.remove_object(old)
    if kind in ("tree", "rock", "bush", "tall_grass", "mushroom"):
        oid = "g:%d:%d" % (tx, ty)
        obj = g.world._new_obj(oid, kind, tx, ty)
        obj["state"] = state
        g.world.objects[oid] = obj
        g.world.tile_obj[(tx, ty)] = oid
        g.world.removed.discard(oid)
        return obj
    return g.world.place(kind, tx, ty)


def quiet(g):
    g.animals.animals = []


def settle(g, seconds=1.5):
    """Yerdeki eşyaların toplanması için oyunu biraz çalıştırır."""
    for _ in range(int(seconds / 0.05)):
        g.update(0.05)


def equip(g, item_id):
    g.inventory.add(item_id, 1)
    g.hotbar_index = [i for i, s in enumerate(g.inventory.slots) if s and s[0] == item_id][0]
    return g.hotbar_index


class TestWorld(unittest.TestCase):
    def test_deterministic(self):
        a, b, c = World(1234), World(1234), World(999)
        pts = [(x, y) for x in range(-300, 300, 37) for y in range(-300, 300, 41)]
        self.assertEqual([a.tile_at(*q) for q in pts], [b.tile_at(*q) for q in pts])
        self.assertEqual(sorted(a.objects), sorted(b.objects))
        self.assertNotEqual([a.tile_at(*q) for q in pts], [c.tile_at(*q) for q in pts])

    def test_spawn_safe(self):
        for seed in (1, 42, 777, 2024, 31337):
            w = World(seed)
            sx, sy = w.spawn_px
            self.assertFalse(w.collides(sx, sy, C.PLAYER_RADIUS), seed)
            self.assertIn(w.tile_at(*w.spawn_tile), (GRASS, FOREST))
            self.assertTrue(w.water_near(sx, sy, 10 * TILE), seed)

    def test_resource_variety(self):
        w = World(7)
        kinds = {o["kind"] for o in w.objects.values()}
        for k in ("tree", "rock", "bush", "tall_grass", "mushroom"):
            self.assertIn(k, kinds)
        self.assertGreater(len(w.objects), 400)          # yalnızca başlangıçtaki 5×5 chunk yüklü

    def test_world_border_blocked(self):
        w = World(5, gen_version=1)              # eski sonlu dünya kenarı
        self.assertTrue(w.collides(-5, 100, 10))
        self.assertTrue(w.tile_blocked(0, 0))


class TestInventory(unittest.TestCase):
    def test_stack_and_limits(self):
        inv = Inventory(3)
        self.assertEqual(inv.add("wood", 120), 0)        # 50+50+20
        self.assertEqual(inv.add("wood", 40), 10)         # 30 sığar
        self.assertEqual(inv.count("wood"), 150)
        self.assertFalse(inv.can_add_all({"stone": 1}))
        self.assertTrue(inv.remove("wood", 75))
        self.assertEqual(inv.count("wood"), 75)
        self.assertFalse(inv.remove("wood", 76))
        self.assertEqual(inv.count("wood"), 75)

    def test_swap_merge(self):
        inv = Inventory(4)
        inv.slots[0] = ["wood", 30]
        inv.slots[1] = ["wood", 30]
        inv.swap(0, 1)
        self.assertEqual(inv.slots[1], ["wood", 50])
        self.assertEqual(inv.slots[0], ["wood", 10])
        inv.slots[2] = ["stone", 5]
        inv.swap(0, 2)
        self.assertEqual(inv.slots[0], ["stone", 5])

    def test_transfer_no_dupe(self):
        a, b = Inventory(2), Inventory(1)
        a.add("wood", 70)
        a.transfer_slot_to(0, b)
        self.assertEqual(a.count("wood") + b.count("wood"), 70)


class TestGameplay(unittest.TestCase):
    def setUp(self):
        self.g = Game(seed=4242)
        quiet(self.g)

    def test_movement_and_diagonal(self):
        g = self.g
        x0, y0 = g.player.x, g.player.y
        g.update(0.1, 1, 1)
        moved = math.hypot(g.player.x - x0, g.player.y - y0)
        self.assertLessEqual(moved, C.PLAYER_SPEED * 0.1 + 0.01)
        self.assertGreater(moved, 0)

    def test_collision_with_tree(self):
        g = self.g
        place_next_to(g, "tree")
        p = g.player
        p.x = (int(p.x // TILE) + 0.5) * TILE
        for _ in range(40):
            g.update(0.05, 1, 0)
        tree_left = (int(p.x // TILE) + 1) * TILE
        self.assertLessEqual(p.x + p.radius, tree_left + 0.01)

    def test_chop_tree_by_hand_and_axe(self):
        g = self.g
        tree = place_next_to(g, "tree")
        hits = 0
        while tree["kind"] == "tree" and hits < 20:
            g.player.action_cd = 0
            g.interact()
            hits += 1
        self.assertEqual(hits, 6)
        self.assertEqual(tree["kind"], "stump")
        self.assertEqual(g.inventory.count("wood"), 0)     # yere düştü
        settle(g)
        self.assertEqual(g.inventory.count("wood"), 4)     # yaklaşınca toplandı
        equip(g, "axe")
        tree2 = place_next_to(g, "tree")
        hits = 0
        while tree2["kind"] == "tree" and hits < 20:
            g.player.action_cd = 0
            g.interact()
            hits += 1
        self.assertEqual(hits, 2)

    def test_gather_variety(self):
        g = self.g
        place_next_to(g, "bush", "berries")
        g.interact(); g.player.action_cd = 0
        self.assertEqual(g.inventory.count("berry"), 3)
        g.interact(); g.player.action_cd = 0
        self.assertEqual(g.inventory.count("fiber"), 2)
        place_next_to(g, "mushroom")
        g.interact(); g.player.action_cd = 0
        self.assertEqual(g.inventory.count("mushroom"), 1)
        rock = place_next_to(g, "rock")
        g.interact(); g.player.action_cd = 0
        self.assertEqual(rock["hp"], 9)                      # elle kırılmaz
        equip(g, "pickaxe")
        for _ in range(3):
            g.player.action_cd = 0
            g.interact()
        settle(g)
        self.assertEqual(g.inventory.count("stone"), 4)
        self.assertNotIn(rock["id"], g.world.objects)

    def test_full_inventory_does_not_lose_items(self):
        g = self.g
        for i in range(g.inventory.size):
            g.inventory.slots[i] = ["stone", 50]
        tree = place_next_to(g, "tree")
        for _ in range(10):
            g.player.action_cd = 0
            g.interact()
        settle(g)
        self.assertEqual(tree["kind"], "stump")
        on_ground = sum(d["n"] for d in g.world.drops if d["item"] == "wood")
        self.assertEqual(on_ground, 5)        # ağaç 4 + kütük 1: kaybolmadı, yerde bekliyor
        g.inventory.slots[22] = g.inventory.slots[23] = None   # odun + lif için iki yuva
        settle(g)
        self.assertEqual(g.inventory.count("wood"), 5)

    def test_crafting(self):
        g = self.g
        self.assertFalse(g.craft("axe"))
        g.inventory.add("wood", 5); g.inventory.add("stone", 2); g.inventory.add("fiber", 3)
        self.assertTrue(g.craft("axe"))
        self.assertEqual(g.inventory.count("axe"), 0)        # üretim süresi var
        g.update_crafting(2.0)
        self.assertEqual(g.inventory.count("axe"), 1)
        self.assertEqual(g.inventory.count("wood"), 2)
        self.assertEqual(g.inventory.count("stone"), 0)
        self.assertEqual(g.inventory.count("fiber"), 1)
        g.inventory.add("wood", 2)
        self.assertTrue(g.craft("wood_floor"))
        g.update_crafting(1.0)
        self.assertEqual(g.inventory.count("wood_floor"), 2)

    def test_eat_and_drink(self):
        g = self.g
        p = g.player
        p.hunger, p.thirst = 50, 50
        g.inventory.slots[0] = ["cooked_meat", 1]
        g.hotbar_index = 0
        g.use_selected()
        self.assertAlmostEqual(p.hunger, 88)
        g.drink()
        self.assertAlmostEqual(p.thirst, 75)

    def test_starvation_damages(self):
        g = self.g
        p = g.player
        p.hunger, p.thirst, p.health = 0, 0, 100
        g.update(0.1)
        g.update(0.1)
        self.assertLess(p.health, 100)

    def test_hunger_decays_over_time(self):
        g = self.g
        for _ in range(600):
            g.update(0.1)
        self.assertLess(g.player.hunger, 100)
        self.assertLessEqual(g.player.thirst, g.player.hunger)   # v1.0.0.3.4: ikisi de 2 oyun gününde biter

    def test_place_structures_and_door(self):
        g = self.g
        g.inventory.slots[0] = ["wood_wall", 3]
        g.hotbar_index = 0
        place_next_to(g, "tall_grass")
        tx, ty = g.front_tile()
        g.world.remove_object(g.world.obj_at(tx, ty))
        self.assertTrue(g.place_selected())
        self.assertTrue(g.world.tile_blocked(tx, ty))
        self.assertFalse(g.place_selected())  # aynı yere ikinci kez olmaz
        self.assertEqual(g.inventory.count("wood_wall"), 2)
        g.world.remove_object(g.world.obj_at(tx, ty))
        door = g.world.place("wood_door", tx, ty)
        self.assertTrue(g.world.tile_blocked(tx, ty))
        g.toggle_door(door)
        self.assertFalse(g.world.tile_blocked(tx, ty))
        g.toggle_door(door)
        self.assertTrue(g.world.tile_blocked(tx, ty))

    def test_cannot_place_on_player(self):
        g = self.g
        g.inventory.slots[0] = ["wood_wall", 1]
        p = g.player
        tx, ty = int(p.x // TILE), int(p.y // TILE)
        self.assertFalse(g._placement_ok("wood_wall", tx, ty))

    def test_campfire(self):
        g = self.g
        fire = place_next_to(g, "campfire")
        g.inventory.add("wood", 2)
        g.inventory.add("raw_meat", 1)
        g.interact(); g.player.action_cd = 0
        self.assertIs(g.open_campfire, fire)                 # v0.0.4: ateş menüsü açılır
        self.assertTrue(g.campfire_action(fire, "fuel"))
        self.assertEqual(fire["state"], "lit")
        self.assertEqual(list(g.world.light_sources()).__len__(), 1)
        self.assertTrue(g.campfire_action(fire, "cook"))
        self.assertEqual(g.inventory.count("cooked_meat"), 1)
        for _ in range(int(C.FUEL_PER_WOOD / 0.1) + 5):
            g.update(0.1)
        self.assertEqual(fire["state"], "")

    def test_chest_storage(self):
        g = self.g
        chest = place_next_to(g, "chest")
        g.interact()
        self.assertIs(g.open_chest, chest)
        g.inventory.add("stone", 30)
        inv = g.chest_inventory(chest)
        idx = [i for i, s in enumerate(g.inventory.slots) if s and s[0] == "stone"][0]
        g.inventory.transfer_slot_to(idx, inv)
        g.store_chest(chest, inv)
        self.assertEqual(g.inventory.count("stone"), 0)
        self.assertEqual(g.chest_inventory(chest).count("stone"), 30)

    def test_day_night(self):
        g = self.g
        self.assertEqual(g.darkness(), 0)
        g.time = 0.95
        self.assertTrue(g.is_night())
        self.assertGreater(g.darkness(), 0.5)
        g.update(0.1)
        g.time = 0.99999                                   # v1.0.0.3.4: gün 24 dk, 0.1 sn daha küçük adım
        g.update(0.1)
        self.assertEqual(g.day, 2)

    def test_death_and_respawn(self):
        g = self.g
        g.time = 0.9  # v1.0.0.3.9 gece avcıları: yırtıcılar gündüz ancak vurulunca saldırır, deneme gece
        g.inventory.add("wood", 10)
        wolf = Animal("wolf", g.player.x + 15, g.player.y, g.rng)
        wolf.grudge = 99.0  # 1.0.0.4: gerçek hayvan ancak vurulunca saldırır
        g.animals.animals = [wolf]
        g.player.health = 5
        for _ in range(30):
            g.update(0.1)
            if g.dead:
                break
        self.assertTrue(g.dead)
        self.assertEqual(g.death_cause, "Kurt saldırısı")
        g.respawn()
        self.assertFalse(g.dead)
        # v1.0.0.3.5: "Envanteri koru" bir hile ve varsayılan kapalı: eşyalar ölüm yerine düşer
        self.assertEqual(g.inventory.count("wood"), 0)
        self.assertEqual(sum(d["n"] for d in g.world.drops if d["item"] == "wood"), 10)
        self.assertEqual((g.player.x, g.player.y), g.world.spawn_px)


class TestAnimals(unittest.TestCase):
    def setUp(self):
        self.g = Game(seed=99)
        quiet(self.g)

    def _animal(self, kind, dx):
        p = self.g.player
        a = Animal(kind, p.x + dx, p.y, self.g.rng)
        self.g.animals.animals.append(a)
        return a

    def test_rabbit_flees(self):
        a = self._animal("rabbit", 45)
        a.temper = 1.0
        d0 = abs(a.x - self.g.player.x)
        for _ in range(10):
            self.g.update(0.05, 0.3, 0.0)          # oyuncu tavşana doğru yürüyor
        self.assertGreater(math.hypot(a.x - self.g.player.x, a.y - self.g.player.y), d0 - 5)
        self.assertIn(a.state, ("flee", "hide"))     # v0.4.0: kaçan tavşan yakın çalıya saklanabilir

    def test_calm_animal_tolerates_still_player(self):
        """v0.3.2: duran oyuncunun yanında sakin bir geyik kaçmaz; koşan oyuncudan kaçar."""
        a = self._animal("deer", 110)
        a.temper = 0.6
        for _ in range(10):
            self.g.update(0.05)
        self.assertNotEqual(a.state, "flee")
        self.g.running = True
        self.g.player.moving = True
        self.assertTrue(self.g.animals._player_threat(a, a.spec["flee_r"]))

    def test_wolf_attacks(self):
        self.g.time = 0.9  # v1.0.0.3.9 gece avcıları: yırtıcılar gündüz ancak vurulunca saldırır, deneme gece
        w = self._animal("wolf", 80)
        h0 = self.g.player.health
        for _ in range(40):
            self.g.update(0.05)
        self.assertEqual(self.g.player.health, h0)      # 1.0.0.4: vurulmadan gece de saldırmaz
        w.x, w.y, w.grudge = self.g.player.x + 80, self.g.player.y, 99.0
        for _ in range(40):
            self.g.update(0.05)
        self.assertLess(self.g.player.health, h0)

    def test_fox_hunts_rabbit(self):
        g = self.g
        p = g.player
        for dx in range(8, 20):                       # av alanını düz çayır yap
            for dy in range(-6, 7):
                tx, ty = int(p.x // TILE) + dx, int(p.y // TILE) + dy
                g.world.set_tile(tx, ty, GRASS)
                o = g.world.obj_at(tx, ty)
                if o:
                    g.world.remove_object(o)
        fox = Animal("fox", p.x + 400, p.y, g.rng)
        fox.hunger = 30                               # v0.4.0: yalnızca aç avcı avlanır (besin zinciri)
        rabbit = Animal("rabbit", p.x + 440, p.y, g.rng)
        g.animals.animals = [fox, rabbit]
        for _ in range(100):
            g.update(0.05)
            if not rabbit.alive:
                break
        self.assertFalse(rabbit.alive)

    def test_hunt_gives_meat(self):
        g = self.g
        g.player.dir, g.player.facing = "right", (1, 0)
        a = self._animal("rabbit", 22)
        a.hp = 1
        g.interact()
        self.assertFalse(a.alive)
        settle(self.g)
        self.assertEqual(g.inventory.count("raw_meat"), 1)

    def test_population_respawns(self):
        g = self.g
        g.animals.respawn_timer = 0
        g.update(0.1)
        self.assertGreater(len(g.animals.animals), 0)


class TestSave(unittest.TestCase):
    def test_roundtrip(self):
        g = Game(seed=555)
        quiet(g)
        tree = next(o for o in g.world.objects.values() if o["kind"] == "tree"
                    and not g.world.tile_blocked(o["tx"] - 1, o["ty"]))
        g.player.x, g.player.y = (tree["tx"] - 0.5) * TILE, (tree["ty"] + 0.5) * TILE
        g.player.dir, g.player.facing = "right", (1, 0)
        for _ in range(6):
            g.player.action_cd = 0
            g.interact()
        settle(g)
        chest = g.world.place("chest", g.world.spawn_tile[0] - 2, g.world.spawn_tile[1])
        inv = g.chest_inventory(chest)
        inv.add("berry", 7)
        g.store_chest(chest, inv)
        g.inventory.add("stone", 13)
        g.time, g.day = 0.6, 3
        g.player.hunger = 42.5
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "save.json")
            write_save(path, g.to_save())
            write_save(path, g.to_save())  # .bak da oluşsun
            data = read_save(path)
            g2 = Game.from_save(data)
            # bozuk ana dosya -> yedekten okunur
            with open(path, "w") as f:
                f.write("{bozuk")
            self.assertIsNotNone(read_save(path))
        self.assertEqual(g2.world.objects[tree["id"]]["kind"], "stump")
        self.assertEqual(g2.chest_inventory(g2.world.objects[chest["id"]]).count("berry"), 7)
        self.assertEqual(g2.inventory.count("stone"), 13)
        self.assertEqual(g2.inventory.count("wood"), 4)
        self.assertEqual(g2.day, 3)
        self.assertAlmostEqual(g2.player.hunger, 42.5)
        self.assertAlmostEqual(g2.player.x, g.player.x)
        self.assertEqual(len(g2.animals.animals), 0)

    def test_removed_objects_stay_removed(self):
        g = Game(seed=556)
        quiet(g)
        place_next_to(g, "mushroom")
        oid = g.world.obj_at(*g.front_tile())["id"]
        g.interact()
        g2 = Game.from_save(g.to_save())
        self.assertNotIn(oid, g2.world.objects)


class TestV002(unittest.TestCase):
    def setUp(self):
        self.g = Game(seed=8080)
        quiet(self.g)

    def test_tool_durability_and_break(self):
        g = self.g
        idx = equip(g, "axe")
        self.assertEqual(g.inventory.slots[idx][2], 60)
        g.inventory.slots[idx][2] = 2
        tree = place_next_to(g, "tree")
        g.interact(); g.player.action_cd = 0
        g.interact(); g.player.action_cd = 0
        self.assertIsNone(g.inventory.slots[idx])          # v1.0.0.3.4: kırılan alet kalıcı olarak silinir
        self.assertEqual(tree["kind"], "stump")
        tree = place_next_to(g, "tree")
        g.interact(); g.player.action_cd = 0
        self.assertEqual(tree["hp"], 5)                     # alet yok = el gücü

    def test_wrong_tool_on_rock(self):
        g = self.g
        idx = equip(g, "axe")
        rock = place_next_to(g, "rock")
        g.interact()
        self.assertEqual(rock["hp"], 9)
        self.assertEqual(g.inventory.slots[idx][2], 60)

    def test_wrong_tool_on_tree_is_slow(self):
        g = self.g
        idx = equip(g, "pickaxe")
        tree = place_next_to(g, "tree")
        g.interact()
        self.assertEqual(tree["hp"], 5)
        self.assertEqual(g.inventory.slots[idx][2], ITEMS["pickaxe"]["durability"])     # yanlış araç aşınmaz

    def test_boulder_needs_more_hits(self):
        g = self.g
        equip(g, "pickaxe")
        b = place_next_to(g, "rock")
        g.world.change_kind(b, "boulder")
        n = 0
        while b["id"] in g.world.objects and n < 20:
            g.player.action_cd = 0
            g.interact()
            n += 1
        self.assertEqual(n, 6)
        settle(g)
        self.assertEqual(g.inventory.count("stone"), 8)

    def test_pebble_by_hand(self):
        g = self.g
        place_next_to(g, "rock")
        tx, ty = g.front_tile()
        g.world.remove_object(g.world.obj_at(tx, ty))
        oid = "g:%d:%d" % (tx, ty)
        obj = g.world._new_obj(oid, "pebble", tx, ty)
        g.world.objects[oid] = obj
        g.world.tile_obj[(tx, ty)] = oid
        g.interact()
        self.assertEqual(g.inventory.count("stone"), 1)

    def test_durability_survives_chest_and_save(self):
        g = self.g
        idx = equip(g, "spear")
        g.inventory.slots[idx][2] = 17
        chest = place_next_to(g, "chest")
        inv = g.chest_inventory(chest)
        g.inventory.transfer_slot_to(idx, inv)
        g.store_chest(chest, inv)
        g2 = Game.from_save(g.to_save())
        s = g2.chest_inventory(g2.world.objects[chest["id"]]).slots[0]
        self.assertEqual(s, ["spear", 1, 17])

    def test_two_axes_do_not_stack(self):
        inv = Inventory(4)
        inv.add("axe", 2)
        self.assertEqual(inv.slots[0][:2], ["axe", 1])
        self.assertEqual(inv.slots[1][:2], ["axe", 1])
        inv.slots[1][2] = 5
        inv.swap(0, 1)
        self.assertEqual(inv.slots[0][2], 5)

    def test_drop_and_pick_up(self):
        g = self.g
        g.inventory.slots[0] = ["wood", 10]
        g.drop_slot(0, 10)
        self.assertEqual(g.inventory.count("wood"), 0)
        self.assertEqual(len(g.world.drops), 1)
        settle(g, 1.0)
        self.assertEqual(g.inventory.count("wood"), 0)      # bırakınca hemen geri alınmaz
        settle(g, 2.5)
        self.assertEqual(g.inventory.count("wood"), 10)
        self.assertEqual(len(g.world.drops), 0)

    def test_drops_merge_and_persist(self):
        g = self.g
        p = g.player
        g.world.spawn_drop(["stone", 3], p.x + 300, p.y)
        g.world.drops[0]["pop"] = 0
        g.world.spawn_drop(["stone", 2], p.x + 305, p.y)
        self.assertEqual(len(g.world.drops), 1)
        self.assertEqual(g.world.drops[0]["n"], 5)
        g.world.spawn_drop(["axe", 1, 9], p.x + 300, p.y + 200)
        g2 = Game.from_save(g.to_save())
        self.assertEqual(sorted((d["item"], d["n"], d.get("dur")) for d in g2.world.drops),
                         [("axe", 1, 9), ("stone", 5, None)])

    def test_tree_regrows_but_dug_stump_does_not(self):
        g = self.g
        equip(g, "axe")
        tree = next(o for o in g.world.objects.values() if o["kind"] == "tree")
        g.player.x, g.player.y = (tree["tx"] - 3) * TILE, (tree["ty"] + 0.5) * TILE
        while tree["kind"] == "tree":
            g.player.action_cd = 0
            g._interact_object(tree)
        g.play_time += 601
        g.world.update_regrowth(g.play_time, lambda x, y: False)
        self.assertEqual(tree["kind"], "tree")
        while tree["kind"] == "tree":
            g._interact_object(tree)
        while tree["id"] in g.world.objects:
            g._interact_object(tree)
        g.play_time += 5000
        g.world.update_regrowth(g.play_time, lambda x, y: False)
        self.assertNotIn(tree["id"], g.world.objects)

    def test_bush_and_grass_regrow(self):
        g = self.g
        bush = place_next_to(g, "bush", "berries")
        g.interact(); g.player.action_cd = 0
        self.assertEqual(bush["state"], "picked")
        g.play_time += 241
        g.world.update_regrowth(g.play_time, lambda x, y: False)
        self.assertEqual(bush["state"], "berries")
        grass = next(o for o in g.world.objects.values() if o["kind"] == "tall_grass")
        g._interact_object(grass)
        self.assertNotIn(grass["id"], g.world.objects)
        g.play_time += 301
        g.world.update_regrowth(g.play_time, lambda x, y: True)   # dolu -> ertelenir
        self.assertNotIn(grass["id"], g.world.objects)
        g.play_time += 31
        g.world.update_regrowth(g.play_time, lambda x, y: False)
        self.assertIn(grass["id"], g.world.objects)

    def test_no_regrow_under_structure(self):
        g = self.g
        grass = next(o for o in g.world.objects.values() if o["kind"] == "tall_grass")
        g._interact_object(grass)
        g.world.place("wood_wall", grass["tx"], grass["ty"])
        g.play_time += 1000
        g.world.update_regrowth(g.play_time, lambda x, y: False)
        self.assertEqual(g.world.obj_at(grass["tx"], grass["ty"])["kind"], "wood_wall")

    def test_regrow_queue_saved(self):
        g = self.g
        grass = next(o for o in g.world.objects.values() if o["kind"] == "tall_grass")
        g._interact_object(grass)
        g2 = Game.from_save(g.to_save())
        g2.play_time += 301
        g2.world.update_regrowth(g2.play_time, lambda x, y: False)
        self.assertIn(grass["id"], g2.world.objects)

    def test_migrate_v1_save(self):
        g = self.g
        grass = next(o for o in g.world.objects.values() if o["kind"] == "tall_grass")
        g._interact_object(grass)
        data = g.to_save()
        data["save_version"] = 1
        data["inventory"][0] = ["axe", 1]          # v1: dayanıklılık yok
        del data["world"]["drops"], data["world"]["regrow"]
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "s.json")
            import json
            with open(path, "w") as f:
                json.dump(data, f)
            g2 = Game.from_save(read_save(path))
        self.assertEqual(g2.inventory.slots[0], ["axe", 1, 60])
        self.assertTrue(any(e[1] == grass["id"] for e in g2.world.regrow))

    def test_v001_objects_unchanged(self):
        """Yeni nesne türleri eski nesnelerin yerini değiştirmemeli (eski kayıt uyumu)."""
        w = World(1234, gen_version=1)
        kinds = {}
        for o in w.objects.values():
            kinds[o["kind"]] = kinds.get(o["kind"], 0) + 1
        self.assertIn("pebble", kinds)
        self.assertIn("boulder", kinds)

    def test_sound_events(self):
        g = self.g
        place_next_to(g, "tree")
        g.interact()
        self.assertIn("chop", g.sounds)


class TestV003(unittest.TestCase):
    def setUp(self):
        self.g = Game(seed=3003)
        quiet(self.g)

    def test_item_data_fields(self):
        from game.items import ITEMS, CATEGORY_NAMES
        for iid, d in ITEMS.items():
            self.assertIn(d["cat"], CATEGORY_NAMES, iid)
            self.assertTrue(d["name"] and d["desc"], iid)
            if d.get("durability"):
                self.assertEqual(d["stack"], 1, iid)
        cats = {d["cat"] for d in ITEMS.values()}
        for c in ("resource", "food", "drink", "tool", "weapon", "placeable", "material", "other"):
            self.assertIn(c, cats)

    def test_recipes_reference_valid_items(self):
        from game.recipes import RECIPES, STATIONS
        from game.items import ITEMS
        for r in RECIPES:
            self.assertIn(r["out"], ITEMS)
            self.assertIn(r["station"], STATIONS)
            for i in r["needs"]:
                self.assertIn(i, ITEMS)

    def test_station_required(self):
        g = self.g
        g.inventory.add("wood", 20)
        self.assertEqual(g.craft_status("wood_wall"), "station")
        self.assertFalse(g.craft("wood_wall"))
        self.assertEqual(g.inventory.count("wood"), 20)
        place_next_to(g, "workbench")
        self.assertEqual(g.craft_status("wood_wall"), "ok")
        self.assertTrue(g.craft("wood_wall"))
        g.update_crafting(5)
        self.assertEqual(g.inventory.count("wood_wall"), 2)
        self.assertEqual(g.inventory.count("wood"), 15)

    def test_workbench_opens_crafting(self):
        g = self.g
        place_next_to(g, "workbench")
        g.interact()
        self.assertTrue(g.open_craft)

    def test_queue_and_cancel_refund(self):
        g = self.g
        from game.recipes import MAX_QUEUE
        g.inventory.add("fiber", 50 + 3 * MAX_QUEUE)
        for _ in range(MAX_QUEUE):
            self.assertTrue(g.craft("rope"))
        self.assertEqual(g.craft_status("rope"), "queue")
        self.assertEqual(g.inventory.count("fiber"), 50)
        g.cancel_craft(4)
        self.assertEqual(g.inventory.count("fiber"), 53)
        g.update_crafting(2.0)
        g.update_crafting(2.0)
        self.assertEqual(g.inventory.count("rope"), 2)
        self.assertEqual(len(g.craft_queue), MAX_QUEUE - 3)

    def test_craft_output_full_inventory_drops(self):
        g = self.g
        g.inventory.add("fiber", 3)
        g.craft("rope")
        for i in range(g.inventory.size):
            g.inventory.slots[i] = ["stone", 50]
        g.update_crafting(2)
        self.assertEqual(sum(d["n"] for d in g.world.drops if d["item"] == "rope"), 1)

    def test_craft_queue_saved(self):
        g = self.g
        g.inventory.add("fiber", 3)
        g.craft("rope")
        g2 = Game.from_save(g.to_save())
        self.assertEqual(len(g2.craft_queue), 1)
        g2.update_crafting(2)
        self.assertEqual(g2.inventory.count("rope"), 1)

    def _go_near_water(self, near):
        g, w = self.g, self.g.world
        sx, sy = w.spawn_tile
        for ty in range(sy - 30, sy + 30):
            for tx in range(sx - 30, sx + 30):
                if w.tile_blocked(tx, ty):
                    continue
                x, y = (tx + 0.5) * TILE, (ty + 0.5) * TILE
                if w.water_near(x, y, 36 if near else 150) == near and not w.collides(x, y, 10):
                    g.player.x, g.player.y = x, y
                    return
        self.fail("uygun yer yok")

    def test_bowl_fill_and_drink(self):
        g = self.g
        self._go_near_water(True)
        g.inventory.slots[0] = ["wooden_bowl", 1]
        g.hotbar_index = 0
        g.use_selected()
        self.assertEqual(g.inventory.count("bowl_water"), 1)
        g.player.thirst = 40
        g.hotbar_index = [i for i, s in enumerate(g.inventory.slots) if s and s[0] == "bowl_water"][0]
        g.use_selected()
        self.assertAlmostEqual(g.player.thirst, 70)
        self.assertEqual(g.inventory.count("wooden_bowl"), 1)
        self.assertEqual(g.inventory.count("bowl_water"), 0)

    def test_bowl_needs_water(self):
        g = self.g
        self._go_near_water(False)
        g.inventory.slots[0] = ["wooden_bowl", 1]
        g.hotbar_index = 0
        g.use_selected()
        self.assertEqual(g.inventory.count("bowl_water"), 0)

    def test_split_and_sort(self):
        inv = Inventory(8)
        inv.slots[0] = ["wood", 30]
        j = inv.split(0)
        self.assertEqual((inv.slots[0][1], inv.slots[j][1]), (15, 15))
        inv.slots[5] = ["axe", 1, 12]
        inv.slots[6] = ["berry", 3]
        inv.sort()
        self.assertEqual(inv.slots[0], ["axe", 1, 12])
        self.assertEqual(inv.slots[1], ["berry", 3])
        self.assertEqual(inv.slots[2], ["wood", 30])
        self.assertIsNone(inv.slots[3])

    def test_sort_keeps_hotbar(self):
        inv = Inventory(10)
        inv.slots[0] = ["stone", 4]
        inv.slots[7] = ["axe", 1, 60]
        inv.sort(start=6)
        self.assertEqual(inv.slots[0], ["stone", 4])
        self.assertEqual(inv.slots[6], ["axe", 1, 60])

    def test_inventory_conservation_fuzz(self):
        """Rastgele işlemlerde eşya kaybolmaz veya çoğalmaz."""
        rng = random.Random(5)
        a, b = Inventory(10), Inventory(6)
        a.add("wood", 200); a.add("stone", 90); a.add("berry", 15)
        total = lambda: {k: a.count(k) + b.count(k) for k in ("wood", "stone", "berry")}
        before = total()
        for _ in range(3000):
            op = rng.randrange(5)
            i, j = rng.randrange(10), rng.randrange(10)
            if op == 0: a.swap(i, j)
            elif op == 1: a.split(i)
            elif op == 2: a.transfer_slot_to(i, b)
            elif op == 3: b.transfer_slot_to(rng.randrange(6), a)
            else: a.sort()
        self.assertEqual(total(), before)
        for inv in (a, b):
            for s in inv.slots:
                if s:
                    self.assertLessEqual(s[1], 50)

    def test_migrate_v2_save(self):
        g = self.g
        data = g.to_save()
        data["save_version"] = 2
        del data["craft_queue"]
        from game.save import migrate
        g2 = Game.from_save(migrate(data))
        self.assertEqual(g2.craft_queue, [])


class TestV004(unittest.TestCase):
    def setUp(self):
        self.g = Game(seed=4004)
        quiet(self.g)
        self.g.player.dir, self.g.player.facing = "right", (1, 0)

    def _clear_front(self, n=6):
        g = self.g
        p = g.player
        for dx in range(-n, n + 1):
            for dy in range(-n, n + 1):
                tx, ty = int(p.x // TILE) + dx, int(p.y // TILE) + dy
                o = g.world.obj_at(tx, ty)
                if o:
                    g.world.remove_object(o)
                g.world.set_tile(tx, ty, GRASS)

    def test_build_mode_place_with_preview(self):
        g = self.g
        self._clear_front()
        g.build_toggle(True)
        g.build_select("wood_wall")
        prev = g.build_preview()
        self.assertFalse(prev[3])
        self.assertEqual(prev[4], "Malzeme yetersiz")
        self.assertFalse(g.build_confirm())
        g.inventory.add("wood", 10)
        self.assertTrue(g.build_preview()[3])
        self.assertTrue(g.build_confirm())
        self.assertEqual(g.inventory.count("wood"), 7)      # 5 odun = 2 duvar -> parça başı 3
        tx, ty = g.front_tile()
        self.assertEqual(g.world.obj_at(tx, ty)["kind"], "wood_wall")
        self.assertFalse(g.build_preview()[3])               # çakışma

    def test_build_uses_ready_piece_first(self):
        g = self.g
        self._clear_front()
        g.inventory.add("wood_wall", 1)
        g.inventory.add("wood", 10)
        g.build_toggle(True); g.build_select("wood_wall")
        g.build_confirm()
        self.assertEqual(g.inventory.count("wood_wall"), 0)
        self.assertEqual(g.inventory.count("wood"), 10)

    def test_cursor_range_and_rotation(self):
        g = self.g
        self._clear_front()
        g.inventory.add("wood_door", 1)
        g.build_toggle(True); g.build_select("wood_door")
        p = g.player
        tx, ty = int(p.x // TILE), int(p.y // TILE)
        self.assertFalse(g.build_set_cursor(tx + 10, ty))
        self.assertTrue(g.build_set_cursor(tx + 2, ty + 1))
        g.build_rotate()
        g.build_confirm()
        d = g.world.obj_at(tx + 2, ty + 1)
        self.assertEqual((d["kind"], d["rot"]), ("wood_door", 1))

    def test_not_on_player_or_resource(self):
        g = self.g
        g.inventory.add("wood_wall", 3)
        g.build_toggle(True); g.build_select("wood_wall")
        p = g.player
        g.build_set_cursor(int(p.x // TILE), int(p.y // TILE))
        self.assertFalse(g.build_preview()[3])
        tree = place_next_to(g, "tree")
        g.build_set_cursor(tree["tx"], tree["ty"])
        self.assertFalse(g.build_preview()[3])

    def test_remove_refunds_once_and_drops_storage(self):
        g = self.g
        self._clear_front()
        g.inventory.add("chest", 1)
        g.build_toggle(True); g.build_select("chest")
        g.build_confirm()
        chest = g.world.obj_at(*g.front_tile())
        inv = g.chest_inventory(chest); inv.add("stone", 20); g.store_chest(chest, inv)
        g.build_set_remove(True)
        self.assertIs(g.build_remove_target(), chest)
        self.assertTrue(g.build_remove())
        self.assertFalse(g.build_remove())                  # ikinci kez iade yok
        self.assertEqual(g.inventory.count("chest"), 1)
        self.assertEqual(sum(d["n"] for d in g.world.drops if d["item"] == "stone"), 20)

    def test_cannot_remove_natural(self):
        g = self.g
        place_next_to(g, "tree")
        g.build_toggle(True); g.build_set_remove(True)
        self.assertIsNone(g.build_remove_target())

    def test_floor_wall_roof_layers(self):
        g = self.g
        self._clear_front()
        tx, ty = g.front_tile()
        g.world.place("wood_floor", tx, ty)
        g.world.place("wood_wall", tx, ty)
        g.world.place("wood_roof", tx, ty)
        self.assertEqual(g.world.floor_at(tx, ty)["kind"], "wood_floor")
        self.assertEqual(g.world.obj_at(tx, ty)["kind"], "wood_wall")
        self.assertEqual(g.world.roof_at(tx, ty)["kind"], "wood_roof")
        g.build_toggle(True); g.build_set_remove(True)
        self.assertEqual(g.build_remove_target()["kind"], "wood_wall")   # önce üstteki nesne

    def test_wall_mask(self):
        g = self.g
        self._clear_front()
        tx, ty = g.front_tile()
        for dx in range(3):
            g.world.place("wood_wall", tx + dx, ty)
        g.world.place("wood_wall", tx + 1, ty + 1)
        self.assertEqual(g.world.wall_mask(tx + 1, ty), (True, True, False, True))

    def _build_hut(self, roof=True):
        g = self.g
        self._clear_front(8)
        p = g.player
        cx, cy = int(p.x // TILE), int(p.y // TILE)
        for dx in range(-2, 3):
            for dy in range(-2, 3):
                if max(abs(dx), abs(dy)) == 2:
                    kind = "wood_door" if (dx, dy) == (2, 0) else "wood_wall"
                    g.world.place(kind, cx + dx, cy + dy)
                elif roof:
                    g.world.place("wood_roof", cx + dx, cy + dy)
        return cx, cy

    def test_shelter_detection(self):
        g = self.g
        self._build_hut(roof=True)
        g.update_status()
        self.assertTrue(g.shelter["enclosed"])
        self.assertTrue(g.shelter["sheltered"])
        door = g.world.obj_at(int(g.player.x // TILE) + 2, int(g.player.y // TILE))
        g.toggle_door(door)
        g.update_status()
        self.assertFalse(g.shelter["enclosed"])

    def test_shelter_needs_roof(self):
        g = self.g
        self._build_hut(roof=False)
        g.update_status()
        self.assertTrue(g.shelter["enclosed"])
        self.assertFalse(g.shelter["sheltered"])

    def test_walls_block_wolf(self):
        g = self.g
        self._build_hut()
        p = g.player
        g.animals.animals = [Animal("wolf", p.x + 5 * TILE, p.y, g.rng)]
        h = p.health
        for _ in range(200):
            g.update(0.05)
        self.assertEqual(p.health, h)

    def test_bed_spawn_and_sleep(self):
        g = self.g
        bed = place_next_to(g, "bed")
        g.time = 0.5
        g.interact()
        self.assertEqual(g.spawn_bed, bed["id"])
        self.assertEqual(g.time, 0.5)                       # gündüz uyunmaz
        g.time = 0.9
        day = g.day
        g.player.action_cd = 0
        g.interact()
        n = 0
        while g.sleeping and n < 5000:                  # v1.0.0.3.7: uyku gün döngüsüyle adım adım ilerler
            g.update(1 / 30)
            n += 1
        self.assertAlmostEqual(g.time, 0.13, places=3)          # v0.0.5: barınaksız uyku 03:00'te biter
        self.assertEqual(g.day, day + 1)
        g.player.health = 0
        g.update(0.01)
        g.respawn()
        self.assertLess(math.hypot(g.player.x - (bed["tx"] + 0.5) * TILE, g.player.y - (bed["ty"] + 0.5) * TILE), 2 * TILE)
        g2 = Game.from_save(g.to_save())
        self.assertEqual(g2.spawn_bed, bed["id"])

    def test_no_sleep_with_wolf_near(self):
        g = self.g
        bed = place_next_to(g, "bed")
        g.time = 0.9
        g.animals.animals = [Animal("wolf", g.player.x + 200, g.player.y + 200, g.rng)]
        self.assertFalse(g.sleep(bed))

    def test_chair_and_table(self):
        g = self.g
        chair = place_next_to(g, "chair")
        g.interact()
        self.assertEqual(g.sitting, chair["id"])
        g.player.health = 50
        for _ in range(10):
            g.update(0.1)
        self.assertGreater(g.player.health, 50 + C.REGEN_RATE * 2)
        g.update(0.1, 1, 0)
        self.assertIsNone(g.sitting)
        place_next_to(g, "table")
        g.player.hunger = 10
        g.inventory.slots[0] = ["mushroom", 1]
        g.hotbar_index = 0
        g.use_selected()
        self.assertAlmostEqual(g.player.hunger, 10 + 14 * 1.25, places=3)

    def test_shelf_storage(self):
        g = self.g
        shelf = place_next_to(g, "shelf")
        g.interact()
        self.assertIs(g.open_chest, shelf)
        self.assertEqual(g.chest_inventory(shelf).size, 4)

    def test_lamp_light_and_campfire_extinguish(self):
        g = self.g
        lamp = place_next_to(g, "lamp")
        self.assertEqual(len(list(g.world.light_sources())), 1)
        g2 = Game.from_save(g.to_save())
        self.assertEqual(len(list(g2.world.light_sources())), 1)
        fire = place_next_to(g, "campfire")
        g.inventory.add("wood", 1)
        g.campfire_action(fire, "fuel")
        g.update_status()
        self.assertTrue(g.warm)
        g.campfire_action(fire, "extinguish")
        g.update_status()
        self.assertFalse(g.warm)

    def test_structures_persist(self):
        g = self.g
        self._clear_front()
        tx, ty = g.front_tile()
        door = g.world.place("wood_door", tx, ty, rot=1)
        g.toggle_door(door)
        g.world.place("wood_roof", tx + 1, ty)
        g2 = Game.from_save(g.to_save())
        d = g2.world.obj_at(tx, ty)
        self.assertEqual((d["rot"], d["state"]), (1, "open"))
        self.assertEqual(g2.world.roof_at(tx + 1, ty)["kind"], "wood_roof")

    def test_migrate_v3(self):
        g = self.g
        self._clear_front()
        g.world.place("wood_wall", *g.front_tile())
        data = g.to_save()
        data["save_version"] = 3
        del data["spawn_bed"]
        for o in data["world"]["placed"]:
            o.pop("rot", None)
        from game.save import migrate
        g2 = Game.from_save(migrate(data))
        self.assertEqual(g2.world.obj_at(*g.front_tile())["rot"], 0)

    def test_big_build_perf(self):
        g = self.g
        p = g.player
        cx, cy = int(p.x // TILE), int(p.y // TILE)
        n = 0
        for dx in range(-15, 16):
            for dy in range(-15, 16):
                if g.world.can_place("wood_floor", cx + dx, cy + dy):
                    g.world.place("wood_floor", cx + dx, cy + dy); n += 1
                if (abs(dx) + abs(dy)) % 3 == 0 and g.world.can_place("wood_wall", cx + dx, cy + dy) \
                        and (dx, dy) != (0, 0):
                    g.world.place("wood_wall", cx + dx, cy + dy); n += 1
        t0 = time.time()
        for _ in range(100):
            g.update(0.05, 0.3, 0.2)
        self.assertLess((time.time() - t0) / 100, 0.01)
        self.assertGreater(n, 600)


class TestV005(unittest.TestCase):
    def setUp(self):
        self.g = Game(seed=5005)
        quiet(self.g)
        self.g.rules["diseases"] = "on"       # v1.0.0.3.6: Özelleştir > Hastalıklar: Tam (eski davranış)
        self.h = self.g.health

    def run_for(self, secs, mx=0.0, my=0.0):
        for _ in range(int(secs / 0.1)):
            self.g.update(0.1, mx, my)

    def use(self, item_id):
        g = self.g
        g.inventory.slots[0] = [item_id, 1]
        g.hotbar_index = 0
        g.use_selected()
        return g.inventory.count(item_id) == 0

    def test_food_values_and_nutrition(self):
        g, h = self.g, self.h
        h.nutrition = 30
        g.player.hunger = 20
        self.use("cooked_meat")
        self.assertAlmostEqual(h.nutrition, 55)
        self.assertAlmostEqual(g.player.hunger, 58)
        h.nutrition = 10
        self.run_for(1)
        self.assertIn("malnutrition", h.derived())
        self.assertLessEqual(g.player.max_health, 80)

    def test_toxic_mushroom_poisons_and_antidote(self):
        g, h = self.g, self.h
        g.player.hunger = 50
        self.use("toxic_mushroom")
        self.assertTrue(h.has("poison"))
        hp = g.player.health
        self.run_for(3)
        self.assertLess(g.player.health, hp)
        self.assertTrue(self.use("antidote"))
        self.assertFalse(h.has("poison"))

    def test_wrong_treatment_not_consumed(self):
        g, h = self.g, self.h
        h.add("poison")
        self.assertFalse(self.use("bandage"))
        self.assertTrue(h.has("poison"))
        self.assertEqual(g.inventory.count("bandage"), 1)

    def test_toxic_variant_deterministic(self):
        from game.world import World
        a, b = World(77), World(77)
        ta = sorted(o["id"] for o in a.objects.values() if o["data"].get("toxic"))
        tb = sorted(o["id"] for o in b.objects.values() if o["data"].get("toxic"))
        self.assertEqual(ta, tb)
        self.assertTrue(ta)

    def test_dirty_water_stomach(self):
        g, h = self.g, self.h
        for _ in range(4):
            g.player.thirst = 10
            self.use("bowl_water")
        self.assertTrue(h.has("stomach"))
        self.assertGreater(h.effects["thirst"], 1.0)
        self.assertTrue(self.use("herbal_remedy"))
        self.assertFalse(h.has("stomach"))

    def test_boiled_water_safe(self):
        g, h = self.g, self.h
        fire = place_next_to(g, "campfire")
        g.inventory.add("wood", 1)
        g.inventory.add("bowl_water", 1)
        g.campfire_action(fire, "fuel")
        self.assertTrue(g.campfire_action(fire, "boil"))
        self.assertEqual(g.inventory.count("boiled_water"), 1)
        for _ in range(8):
            g.player.thirst = 10
            self.use("boiled_water")
        self.assertFalse(h.has("stomach"))
        self.assertEqual(h.contamination, 0)

    def test_wolf_bite_cut_bleeds_and_bandage(self):
        g, h = self.g, self.h
        g.player.damage(9, "Kurt saldırısı")
        g.update(0.1)
        self.assertTrue(h.has("cut"))
        self.assertGreater(h.effects["drain"], 0)
        self.assertTrue(self.use("bandage"))
        self.assertTrue(h.conditions["cut"]["treated"])
        g.update(0.1)
        self.assertEqual(h.effects["drain"], 0)

    def test_untreated_cut_infects(self):
        g, h = self.g, self.h
        h.add("cut")
        g.player.health = 100
        self.run_for(121)
        self.assertFalse(h.has("cut"))
        self.assertTrue(h.has("infected_wound"))
        self.run_for(61)
        self.assertTrue(h.has("infection"))
        g.inventory.slots[1] = ["medicine", 2]
        g.hotbar_index = 1
        g.use_selected(); g.use_selected()
        self.assertFalse(h.has("infection") or h.has("infected_wound"))

    def test_tired_bruise_and_trauma(self):
        g, h = self.g, self.h
        h.stamina = 10
        g.player.damage(9, "Kurt saldırısı")
        g.player.damage(9, "Kurt saldırısı")
        g.update(0.1)
        self.assertTrue(h.has("bruise"))
        self.assertTrue(h.has("trauma"))
        self.assertLess(h.effects["speed"], 1)
        self.assertGreater(h.effects["cd"], 1)

    def test_stamina_spend_and_recover(self):
        g, h = self.g, self.h
        tree = place_next_to(g, "tree")
        for _ in range(5):
            g.player.action_cd = 0
            g.interact()
        self.assertLess(h.stamina, 100)
        low = h.stamina
        self.run_for(3)
        self.assertGreater(h.stamina, low)

    def test_body_temp_night_and_fire(self):
        g, h = self.g, self.h
        g.time = 0.0
        self.run_for(120)
        night_temp = h.body_temp
        self.assertLess(night_temp, 36.5)
        fire = place_next_to(g, "campfire")
        g.inventory.add("wood", 5)
        for _ in range(5):
            g.campfire_action(fire, "fuel")
        self.run_for(60)
        self.assertGreater(h.body_temp, night_temp + 0.5)

    def test_cold_exposure_causes_cold(self):
        g, h = self.g, self.h
        g.time = 0.0
        h.body_temp = 35.0
        h.wet = 90                       # ıslak + gece: vücut ısınamaz
        self.run_for(95)
        self.assertTrue(h.has("cold"))
        self.assertEqual(h.effects["regen"], 0.0)

    def test_rain_wets_and_roof_protects(self):
        g, h = self.g, self.h
        day = next(d for d in range(1, 200) if any(
            __import__("game.health", fromlist=["x"]).weather_rain(g.seed, d, t / 100.0) > 0.5 for t in range(100)))
        t = next(t / 1000.0 for t in range(1000) if __import__("game.health", fromlist=["x"]).weather_rain(g.seed, day, t / 1000.0) > 0.5)
        g.day, g.time = day, t
        self.run_for(5)
        self.assertGreater(h.wet, 5)
        wet = h.wet
        tx, ty = int(g.player.x // TILE), int(g.player.y // TILE)
        g.world.place("wood_roof", tx, ty)
        self.run_for(5)
        self.assertLess(h.wet, wet)

    def test_shelter_warms(self):
        g, h = self.g, self.h
        g.time = 0.0
        hut = TestV004._build_hut.__get__(self)
        self._clear_front = TestV004._clear_front.__get__(self)
        hut(roof=True)
        g.update_status()
        self.run_for(60)
        inside = h.ambient
        g.world.biome_at = lambda *a: "green_forest"     # aynı biyomda karşılaştır
        g.player.x += 20 * TILE
        g.update_status()
        g.update(0.1)
        self.assertGreater(inside, h.ambient + 4)

    def test_sheltered_sleep_full_night(self):
        g, h = self.g, self.h
        self._clear_front = TestV004._clear_front.__get__(self)
        TestV004._build_hut.__get__(self)(roof=True)
        p = g.player
        bed = g.world.place("bed", int(p.x // TILE) + 1, int(p.y // TILE))
        h.add("trauma")
        g.time = 0.9
        g.sleep(bed)
        n = 0
        while g.sleeping and n < 5000:                  # v1.0.0.3.7: uyku gün döngüsüyle adım adım ilerler
            g.update(1 / 30)
            n += 1
        self.assertAlmostEqual(g.time, 0.27, places=3)
        self.assertFalse(h.has("trauma"))
        self.assertEqual(h.stamina, 100)
        self.assertGreater(g.player.hunger, 10 - 0.001)

    def test_health_saved(self):
        g, h = self.g, self.h
        h.add("cut"); h.add("cold")
        h.stamina, h.nutrition, h.body_temp, h.wet = 40, 33, 35.9, 12
        g2 = Game.from_save(g.to_save())
        h2 = g2.health
        self.assertEqual(set(h2.conditions), {"cut", "cold"})
        self.assertEqual((h2.stamina, h2.nutrition, h2.body_temp, h2.wet), (40, 33, 35.9, 12))

    def test_migrate_v4(self):
        g = self.g
        data = g.to_save()
        data["save_version"] = 4
        del data["health"]
        from game.save import migrate
        g2 = Game.from_save(migrate(data))
        self.assertEqual(g2.health.body_temp, 37.0)

    def test_damage_source_visible(self):
        g = self.g
        g.player.damage(9, "Kurt saldırısı")
        g.update(0.05)
        self.assertTrue(any("Kurt" in f[2] for f in g.floaters))

    def test_balance_idle_day_not_lethal(self):
        """Gündüz yemek bulunan normal oynanışta sistemler sürekli cezalandırmamalı."""
        g, h = self.g, self.h
        g.time = 0.3
        for i in range(300):     # 5 dk
            if i % 60 == 0:
                g.player.hunger = min(100, g.player.hunger + 15)
                g.player.thirst = min(100, g.player.thirst + 20)
            g.update(1.0 / 10) if False else self.run_for(1.0)
        self.assertGreater(g.player.health, 90)
        self.assertFalse(h.conditions)


class TestV010(unittest.TestCase):
    def walk_to(self, g, x, y, step=200.0):
        """Oyuncuyu hedefe ışınlayarak adım adım taşır (chunk yükleme/boşaltma tetiklenir)."""
        p = g.player
        worst = 0.0
        # v1.0.0.3.8: adım sayısı baştan belli; hedef nehre denk gelirse akıntı oyuncuyu itse de döngü biter
        sx, sy = p.x, p.y
        n = max(1, int(math.ceil(math.hypot(x - sx, y - sy) / step)))
        for i in range(1, n + 1):
            p.x = sx + (x - sx) * i / n
            p.y = sy + (y - sy) * i / n
            for _ in range(3):
                t0 = time.time()
                g.update(0.05)
                worst = max(worst, time.time() - t0)
                if g.dead:
                    g.respawn()
                    p.x, p.y = p.x, p.y
        return worst

    def test_seeds(self):
        from game.game_state import parse_seed
        a, b = Game(seed=123), Game(seed="123")
        self.assertEqual(a.seed, b.seed)
        self.assertEqual(a.world.spawn_tile, b.world.spawn_tile)
        t1, t2 = Game(seed="Orman"), Game(seed="Orman")
        self.assertEqual(t1.seed, t2.seed)
        self.assertNotEqual(parse_seed(None), parse_seed(None))
        self.assertNotEqual(Game(seed=1).world.spawn_tile, Game(seed=2).world.spawn_tile)

    def test_same_seed_same_features(self):
        a, b = World(31337), World(31337)
        pts = [(x, y) for x in range(-2000, 2000, 97) for y in range(-2000, 2000, 89)]
        self.assertEqual([a.tile_at(*q) for q in pts[::9]], [b.tile_at(*q) for q in pts[::9]])
        self.assertEqual([a.planned_biome_at(*q) for q in pts[::7]], [b.planned_biome_at(*q) for q in pts[::7]])
        a.load_chunk(40, -12); b.load_chunk(40, -12)
        self.assertEqual(a.chunk_objs[(40, -12)], b.chunk_objs[(40, -12)])

    def test_chunks_load_in_all_directions_and_unload(self):
        g = Game(seed=777)
        quiet(g)
        sx, sy = g.player.x, g.player.y
        for dx, dy in ((1, 0), (0, 1), (-1, 0), (0, -1)):
            self.walk_to(g, sx + dx * 4000, sy + dy * 4000)
            pc = (int(g.player.x // TILE) >> 4, int(g.player.y // TILE) >> 4)
            self.assertIn(pc, g.world.chunks)
            for c in g.world.chunks:
                self.assertLessEqual(max(abs(c[0] - pc[0]), abs(c[1] - pc[1])), 3)
            self.assertLessEqual(len(g.world.chunks), 49)
        self.assertGreater(len(g.world.explored), 60)

    def test_chunk_border_seamless(self):
        w = World(2468)
        for c in list(w.chunks)[:6]:
            x0, y0 = c[0] * 16, c[1] * 16
            for i in range(16):
                for tx, ty in ((x0 - 1, y0 + i), (x0, y0 + i), (x0 + 15, y0 + i), (x0 + 16, y0 + i)):
                    self.assertEqual(w.tile_at(tx, ty), w.gen_tile(tx, ty))

    def test_walk_across_chunk_border(self):
        g = Game(seed=135)
        quiet(g)
        p = g.player
        bx = ((int(p.x // TILE) >> 4) + 1) * 16          # bir sonraki chunk sınırı
        ty = int(p.y // TILE)
        for tx in range(int(p.x // TILE) - 1, bx + 3):
            for yy in (ty - 1, ty, ty + 1):
                g.world.set_tile(tx, yy, GRASS)
                o = g.world.obj_at(tx, yy)
                if o:
                    g.world.remove_object(o)
        p.y = (ty + 0.5) * TILE
        while p.x < (bx + 2) * TILE:
            x0 = p.x
            g.update(0.05, 1, 0)
            self.assertGreater(p.x, x0)                    # hiç takılmadı
        self.assertTrue(g.world.set_tile)

    def test_changes_survive_unload(self):
        g = Game(seed=999)
        quiet(g)
        w = g.world
        tree = next(o for o in w.objects.values() if o["kind"] == "tree")
        grass = next(o for o in w.objects.values() if o["kind"] == "tall_grass")
        tid, gid = tree["id"], grass["id"]
        w.change_kind(tree, "stump")
        w.remove_object(grass)
        chest = w.place("chest", w.spawn_tile[0] + 1, w.spawn_tile[1] + 1)
        chest["data"]["items"][0] = ["stone", 9]
        w.spawn_drop(["wood", 3], *w.spawn_px)
        w.schedule(g.play_time, 9999, tid, "tree")
        sx, sy = g.player.x, g.player.y
        self.walk_to(g, sx + 6000, sy)
        self.assertNotIn((tree["tx"] >> 4, tree["ty"] >> 4), w.chunks)
        self.walk_to(g, sx, sy)
        self.assertEqual(w.objects[tid]["kind"], "stump")
        self.assertNotIn(gid, w.objects)
        self.assertEqual(w.obj_at(chest["tx"], chest["ty"])["data"]["items"][0], ["stone", 9])
        self.assertTrue(any(d["item"] == "wood" for d in w.drops) or g.inventory.count("wood") == 3)
        self.assertTrue(any(e[1] == tid for e in w.regrow))

    def test_changes_in_unloaded_chunks_saved(self):
        g = Game(seed=4321)
        quiet(g)
        w = g.world
        tree = next(o for o in w.objects.values() if o["kind"] == "tree")
        mush = next(o for o in w.objects.values() if o["kind"] in ("mushroom", "tall_grass", "pebble"))
        w.change_kind(tree, "stump")
        w.remove_object(mush)
        self.walk_to(g, g.player.x + 7000, g.player.y)
        data = g.to_save()
        g2 = Game.from_save(data)
        self.assertEqual(g2.world.gen_version, C.WORLDGEN_VERSION)
        self.walk_to(g2, *g.world.spawn_px)
        self.assertEqual(g2.world.objects[tree["id"]]["kind"], "stump")
        self.assertNotIn(mush["id"], g2.world.objects)
        self.assertGreaterEqual(len(g2.world.explored), len(g.world.explored))
        self.assertEqual(g2.world_info["settings"]["size"], "infinite")

    def test_start_area_safe_and_resourceful(self):
        for seed in (11, 22, 33, 44, 55, 66):
            g = Game(seed=seed)
            w = g.world
            sx, sy = w.spawn_tile
            near = [o["kind"] for o in w.objects.values() if abs(o["tx"] - sx) <= 14 and abs(o["ty"] - sy) <= 14]
            self.assertIn("tree", near, seed)
            self.assertTrue({"rock", "pebble", "boulder"} & set(near), seed)
            self.assertTrue({"tall_grass", "bush"} & set(near), seed)
            self.assertTrue({"bush", "mushroom"} & set(near), seed)
            self.assertTrue(w.water_near(*w.spawn_px, 10 * TILE), seed)
            self.assertFalse(w._near_tile(sx, sy, {6}, 6), seed)        # yakında dağ yok
            for a in g.animals.animals:
                if a.kind == "wolf":
                    self.assertGreater(math.hypot(a.x - w.spawn_px[0], a.y - w.spawn_px[1]), 640)

    def test_terrain_is_coherent(self):
        w = World(808)
        noisy = total = 0
        for x in range(-400, 400, 7):
            for y in range(-400, 400, 7):
                t = w.gen_tile(x, y)
                same = sum(1 for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)) if w.gen_tile(x + dx, y + dy) == t)
                total += 1
                if same == 0:
                    noisy += 1
        self.assertLess(noisy / total, 0.06)            # tek karoluk rastgele "gürültü" az

    def test_terrain_features_exist(self):
        from game.world import MOUNTAIN, DEEP, WATER, SAND, ROCKY
        w = World(2024)
        w.no_sites42 = True                              # doğal arazi denetlenir (68 bin dağınık karo)
        kinds = set()
        inland_water = 0
        for x in range(-3000, 3000, 23):
            for y in range(-3000, 3000, 23):
                t = w.gen_tile(x, y)
                kinds.add(t)
                if t == WATER:
                    elev = w.climate(x, y)[0]
                    if elev > 0.36:
                        inland_water += 1                # nehir / iç göl
        for t in (DEEP, WATER, SAND, GRASS, FOREST, ROCKY, MOUNTAIN):
            self.assertIn(t, kinds)
        self.assertGreater(inland_water, 20)

    def test_biome_registry_and_rarity(self):
        from game.biomes import BIOMES
        surface = [b for b in BIOMES.values() if not b.get("underground")]
        self.assertEqual(sum(1 for b in surface if not b["special"]), 12)
        # 12 yüzey özel biyomu + 3 yeraltı (Kristal, Donmuş, v1.0.0 Mantar Mağaraları)
        # + v1.0.0.3.9: 25 maden katı biyomu (her katta 5)
        self.assertEqual(sum(1 for b in BIOMES.values() if b["special"]), 40)
        w = World(55)
        counts = {}
        for x in range(-6000, 6000, 61):
            for y in range(-6000, 6000, 61):
                b = w.planned_biome_at(x, y)
                counts[b] = counts.get(b, 0) + 1
        n = sum(counts.values())
        special = sum(v for k, v in counts.items() if BIOMES[k]["special"]) / n
        self.assertGreater(len(counts), 5)                 # bölgesel çeşitlilik
        self.assertTrue(0.002 < special < 0.15, special)  # Balanced nadirlik
        self.assertEqual(w.biome_at(0, 0), "green_forest")  # uygulanmamışlar Yeşil Orman'a düşer

    def test_legacy_v1_save_world_identical(self):
        old = World(1234, gen_version=1)
        g = Game(seed=1234)
        data = g.to_save()
        data["save_version"] = 5
        data.pop("worldgen_version"); data.pop("world_info")
        data["player"]["x"], data["player"]["y"] = old.spawn_px
        from game.save import migrate
        g2 = Game.from_save(migrate(data))
        self.assertEqual(g2.world.gen_version, 1)
        self.assertEqual(g2.world.spawn_tile, old.spawn_tile)
        for oid in list(old.objects)[:200]:
            self.assertEqual(g2.world.objects[oid]["kind"], old.objects[oid]["kind"])
        self.assertTrue(g2.world.tile_blocked(-1, 5))      # eski dünya sınırı korunur

    def test_long_exploration_memory_and_frame_time(self):
        g = Game(seed=8642)
        sx, sy = g.player.x, g.player.y
        worst = 0
        for k in range(6):
            ang = k * 1.1
            worst = max(worst, self.walk_to(g, sx + math.cos(ang) * 5000, sy + math.sin(ang) * 5000, step=150))
        self.assertLessEqual(len(g.world.chunks), 49)
        natural = sum(1 for oid in g.world.objects if oid.startswith("g:"))
        self.assertLess(natural, 49 * 256 * 0.3)
        self.assertLess(len(g.animals.animals), 60)
        self.assertLess(worst, 0.08)                     # tek kare (en kötü durum, masaüstü)
        print("\n  keşif: %d chunk keşfedildi, en kötü kare %.1f ms" % (len(g.world.explored), worst * 1000))


class TestBeta006(unittest.TestCase):
    def test_mode_rules_isolated(self):
        from game.modes import MODES, rules_for
        self.assertEqual(len(MODES), 8)                    # v0.5.1: + Özelleştirilmiş Dünya, 1.0.0.4: + Normal, 1.0.0.4.2: + Sefer
        self.assertTrue(rules_for("brutal")["permadeath"])
        self.assertFalse(rules_for("infinite")["permadeath"])
        self.assertFalse(rules_for("peaceful")["hostile"])
        self.assertTrue(rules_for("creative")["creative"])
        self.assertFalse(rules_for("infinite")["creative"])
        r = rules_for("creative", {"needs": True})
        self.assertTrue(r["needs"])
        self.assertFalse(rules_for("infinite", {"needs": False, "hostile": False})["hostile"] is False)

    def test_brutal_permadeath(self):
        g = Game(seed=1, mode="brutal")
        quiet(g)
        g.player.health = -1
        g.update(0.1)
        self.assertTrue(g.dead and g.game_over)
        self.assertFalse(g.respawn())
        self.assertTrue(g.dead)

    def test_infinite_respawn_still_works(self):
        g = Game(seed=1, mode="infinite")
        quiet(g)
        g.player.health = -1
        g.update(0.1)
        self.assertFalse(g.game_over)
        g.respawn()
        self.assertFalse(g.dead)

    def test_peaceful_no_threats_no_needs(self):
        g = Game(seed=2, mode="peaceful")
        self.assertFalse(any(a.kind == "wolf" for a in g.animals.animals))
        g.animals.animals = [Animal("wolf", g.player.x + 40, g.player.y, g.rng)]
        g.time = 0.95
        h0 = g.player.health
        for _ in range(300):
            g.update(0.1)
        self.assertEqual(g.player.health, h0)
        self.assertEqual(g.player.hunger, 100)
        self.assertFalse(g.health.conditions)
        self.assertAlmostEqual(g.health.body_temp, 37.0)

    def test_apocalypse_harder(self):
        inf, apo = Game(seed=3), Game(seed=3, mode="apocalypse")
        self.assertLess(len(apo.world.objects), len(inf.world.objects) * 0.8)   # kıt kaynak
        apo.time = inf.time = 0.24
        self.assertTrue(apo.is_night())
        self.assertFalse(inf.is_night())
        for g in (inf, apo):
            quiet(g)
            g.player.hunger = 100
            for _ in range(100):
                g.update(0.1)
        self.assertLess(apo.player.hunger, inf.player.hunger)
        apo.day = 11
        self.assertAlmostEqual(apo.animals.power(), 1.6)
        w = Animal("wolf", apo.player.x + 15, apo.player.y, apo.rng)
        w.grudge = 99.0  # 1.0.0.4: gerçek hayvan ancak vurulunca saldırır
        apo.animals.animals = [w]
        hp = apo.player.health
        apo.player.invuln = 0
        apo.update(0.05)
        self.assertGreaterEqual(hp - apo.player.health, 9 * 1.5 * 1.6 - 0.01)

    def test_creative_free(self):
        g = Game(seed=4, mode="creative")
        quiet(g)
        self.assertEqual(g.craft_status("chest"), "ok")         # tezgâh ve malzeme gerekmez
        self.assertTrue(g.craft("chest"))
        g.update_crafting(1)
        self.assertEqual(g.inventory.count("chest"), 1)
        g.build_toggle(True); g.build_select("wood_wall")
        self.assertEqual(g.build_cost("wood_wall"), {})
        self.assertTrue(g.creative_supply())
        self.assertEqual(g.inventory.count("wood"), 50)
        g.set_option("needs", True)
        self.assertTrue(g.rules["needs"])
        g2 = Game.from_save(g.to_save())
        self.assertEqual(g2.mode, "creative")
        self.assertTrue(g2.rules["needs"])

    def test_mode_saved_and_legacy_mode(self):
        g = Game(seed=5, mode="apocalypse", name="Deneme")
        g2 = Game.from_save(g.to_save())
        self.assertEqual((g2.mode, g2.world_name), ("apocalypse", "Deneme"))
        self.assertAlmostEqual(g2.world.scarcity, 0.35)
        data = g.to_save()
        data["mode"] = "infinite_survival"
        self.assertEqual(Game.from_save(data).mode, "infinite")

    def test_running(self):
        g = Game(seed=6)
        quiet(g)
        x0 = g.player.x
        st = g.health.stamina
        p = g.player
        tx, ty = int(p.x // TILE), int(p.y // TILE)
        for dx in range(-1, 12):
            for dy in (-1, 0, 1):
                g.world.set_tile(tx + dx, ty + dy, GRASS)
                o = g.world.obj_at(tx + dx, ty + dy)
                if o:
                    g.world.remove_object(o)
        g.update(0.1, 1.0, 0, run=True)
        self.assertTrue(g.running)
        self.assertGreater(g.player.x - x0, C.PLAYER_SPEED * 0.1 * 1.4)
        self.assertLess(g.health.stamina, st)
        g.update(0.1, 0.5, 0)
        self.assertFalse(g.running)

    def test_journal(self):
        g = Game(seed=7)
        quiet(g)
        g.animals.animals = [Animal("deer", g.player.x + 100, g.player.y, g.rng)]
        g.inventory.add("berry", 2)
        g.update_journal()
        self.assertIn("green_forest", g.journal["biomes"])
        self.assertIn("deer", g.journal["creatures"])
        self.assertIn("berry", g.journal["items"])
        self.assertTrue(g.journal["events"])
        g2 = Game.from_save(g.to_save())
        self.assertIn("deer", g2.journal["creatures"])


class TestWorldStore(unittest.TestCase):
    def test_slots_and_legacy(self):
        from game.worlds import WorldStore
        with tempfile.TemporaryDirectory() as d:
            g = Game(seed=11)
            old = g.to_save()
            del old["world_name"]                # v0.1.0 kayıtlarında ad yoktu
            write_save(os.path.join(d, "wildforge_save.json"), old)
            st = WorldStore(d)
            lst = st.list()
            self.assertEqual(len(lst), 1)
            self.assertEqual(lst[0]["name"], "Eski Dünyam")
            g2 = Game(seed=12, mode="brutal", name="Çılgın Şövalye")
            wid = st.new_id(g2.world_name)
            self.assertEqual(wid, "cilgin-sovalye")
            st.save(wid, g2.to_save())
            self.assertEqual(st.new_id(g2.world_name), "cilgin-sovalye-2")
            names = [w["name"] for w in st.list()]
            self.assertEqual(names[0], "Çılgın Şövalye")
            self.assertEqual(Game.from_save(st.load(wid)).mode, "brutal")
            st.delete(wid)
            self.assertEqual(len(st.list()), 1)
            WorldStore(d)                       # ikinci açılış eski kaydı tekrar taşımaz
            self.assertEqual(len(WorldStore(d).list()), 1)


class TestLongRun(unittest.TestCase):
    def test_30_minutes_random_play(self):
        """30 dakikalık oyun süresi rastgele girdilerle: çökme, NaN, sızıntı yok."""
        g = Game(seed=2026)
        rng = random.Random(1)
        mx = my = 0.0
        t0 = time.time()
        for step in range(30 * 60 * 20):   # 20 FPS ile 30 dk
            if step % 40 == 0:
                mx, my = rng.uniform(-1, 1), rng.uniform(-1, 1)
            if step % 7 == 0:
                g.interact()
            g.update(0.05, mx, my)
            if g.dead:
                g.respawn()
            p = g.player
            self.assertFalse(math.isnan(p.x) or math.isnan(p.y))
            self.assertFalse(g.player_collides(p.x, p.y, p.radius - 1))
        self.assertLess(len(g.particles), 81)
        self.assertLess(len(g.animals.animals), 60)
        print("\n  36000 kare simülasyon süresi: %.1f sn" % (time.time() - t0))


if __name__ == "__main__":
    unittest.main(verbosity=2)


class TestV032(unittest.TestCase):
    """v0.3.2 telefon geri bildirimi düzeltmeleri."""

    def setUp(self):
        from game.game_state import Game
        self.g = Game(seed=5, mode="infinite")
        self.g.animals.animals = []

    def _front(self, kind):
        g = self.g
        p = g.player
        p.dir, p.facing = "up", (0.0, 1.0)
        tx, ty = g.front_tile()
        o = g.world.obj_at(tx, ty)
        if o:
            g.world.remove_object(o)
        from game.biomes import GRASS
        g.world.set_tile(tx, ty, GRASS)
        return g.world.place(kind, tx, ty), tx, ty

    def test_inventory_size_and_hotbar(self):
        from game.game_state import HOTBAR
        self.assertEqual(HOTBAR, 9)
        self.assertEqual(self.g.inventory.size, 45)          # 9 hızlı erişim + 6×6 çanta
        old = {"slots": None}
        data = self.g.to_save()
        data["inventory"] = [["wood", 5]] * 24              # eski 24 yuvalı kayıt
        from game.game_state import Game
        g2 = Game.from_save(data)
        self.assertEqual(g2.inventory.size, 45)
        self.assertEqual(g2.inventory.count("wood"), 120)

    def test_demolish_wall_with_axe_refunds(self):
        g = self.g
        wall, tx, ty = self._front("wood_wall")
        g.inventory.slots[0] = ["axe", 1, 100]
        g.hotbar_index = 0
        for _ in range(3):
            g.player.action_cd = 0
            g.interact()
        self.assertIsNone(g.world.obj_at(tx, ty))
        self.assertGreaterEqual(g.inventory.count("wood_wall") + sum(1 for d in g.world.drops if d["item"] == "wood_wall"), 1)

    def test_chest_opens_with_axe_not_demolished(self):
        g = self.g
        chest, tx, ty = self._front("chest")
        g.inventory.slots[0] = ["axe", 1, 100]
        g.hotbar_index = 0
        g.player.action_cd = 0
        g.interact()
        self.assertIs(g.open_chest, chest)
        self.assertIsNotNone(g.world.obj_at(tx, ty))

    def test_build_mode_remove(self):
        g = self.g
        wall, tx, ty = self._front("wood_wall")
        g.build_toggle(True)
        g.build_set_remove(True)
        g.build_set_cursor(tx, ty)
        self.assertTrue(g.build_remove())
        self.assertIsNone(g.world.obj_at(tx, ty))

    def test_no_eating_when_full(self):
        g = self.g
        p = g.player
        p.hunger, p.thirst = 95, 95
        g.inventory.slots[0] = ["cooked_meat", 2]
        self.assertFalse(g.eat(0))
        self.assertEqual(g.inventory.count("cooked_meat"), 2)
        g.inventory.slots[1] = ["bowl_water", 1]
        self.assertFalse(g.eat(1))
        p.hunger = 50
        self.assertTrue(g.eat(0))
        p.thirst = 95
        self.assertFalse(g.drink())

    def test_stamina_balance(self):
        g = self.g
        h = g.health
        h.stamina = 50
        for _ in range(20):
            g.update(0.1, 0.5, 0.0)                         # 2 sn yürüyüş
        self.assertGreater(h.stamina, 50)                   # yürürken de dolar
        h.stamina = 100
        for _ in range(30):
            g.update(0.1, 1.0, 0.0, run=True)               # 3 sn koşu
        self.assertGreater(h.stamina, 85)                   # koşu yavaş harcar (3/sn)
        h.stamina = 20
        for _ in range(30):
            g.update(0.1)                                    # 3 sn dinlenme
        self.assertGreater(h.stamina, 38)

    def test_use_slot_and_destroy(self):
        g = self.g
        g.inventory.slots[20] = ["axe", 1, 100]
        g.hotbar_index = 2
        self.assertTrue(g.use_slot(20))                     # araç hızlı erişime alınır
        self.assertEqual(g.inventory.slots[2][0], "axe")
        g.inventory.slots[21] = ["stone", 10]
        self.assertTrue(g.destroy_slot(21))
        self.assertIsNone(g.inventory.slots[21])
        g.player.health = 40
        g.inventory.slots[22] = ["health_potion", 1]
        self.assertTrue(g.use_slot(22))
        self.assertGreater(g.player.health, 40)
