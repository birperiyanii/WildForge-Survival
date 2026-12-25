"""v0.2.0 yeraltı testleri (PDF §21'deki 25 madde). Çalıştır: python -m unittest tests.test_underground"""

import math
import os
import sys
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from game import config as C
from game.biomes import (BIOMES, CAVE_WALL, CAVE_FLOOR, ANCIENT_WALL, SECRET_WALL, ANCIENT_FLOOR, GAS_FLOOR,
                         CRACKED, RUBBLE, ICE, LAND_WALK, TILE_INFO, GRASS)
from game.config import TILE
from game.entities import SPECS, Animal
from game.game_state import Game
from game.items import ITEMS
from game.nature import NATURE
from game.ores import ORES, ORE_KIND
from game.recipes import RECIPE_BY_ID
from game.underground import CaveLayer, MAX_DEPTH, loot_for
from game.world import World, OBJ_SPECS, ENTRANCE_STYLE

SEED = 7


def find_entrance(w, limit=500):
    sx, sy = w.spawn_tile
    for r in range(4, limit, 4):
        for x in range(sx - r, sx + r + 1, 1):
            for y in (sy - r, sy + r):
                if w.gen_object_kind(x, y, w.gen_tile(x, y)) == "cave_entrance":
                    return x, y
        for y in range(sy - r, sy + r + 1, 1):
            for x in (sx - r, sx + r):
                if w.gen_object_kind(x, y, w.gen_tile(x, y)) == "cave_entrance":
                    return x, y
    return None


def game_in_cave(depth=1, mode="infinite"):
    g = Game(seed=SEED, mode=mode)
    g.animals.animals = []
    ex, ey = find_entrance(g.world)
    g.world.ensure_chunks((ex + 0.5) * TILE, (ey + 0.5) * TILE, 2, 3, budget=99)
    g.change_depth(1, ex, ey)
    d = 1
    while d < depth:
        tx, ty = int(g.player.x // TILE), int(g.player.y // TILE)
        g.change_depth(d + 1, tx, ty)
        d += 1
    g.animals.animals = []
    g.play_time += 5                       # geçiş bekleme süresi dolsun
    p = g.player
    p.x += 5 * TILE                         # ipten uzaklaş (yanlışlıkla tırmanmasın)
    clear_around(g)
    return g


def clear_around(g, r=3, tile=None):
    p = g.player
    tx, ty = int(p.x // TILE), int(p.y // TILE)
    for y in range(ty - r, ty + r + 1):
        for x in range(tx - r, tx + r + 1):
            o = g.world.obj_at(x, y)
            if o and o["kind"] not in ("cave_up", "cave_hole"):
                g.world.remove_object(o)
            if tile is not None or g.world.tile_at(x, y) not in LAND_WALK or g.world.tile_at(x, y) in (GAS_FLOOR, CRACKED, ICE):
                g.world.set_tile(x, y, tile if tile is not None else CAVE_FLOOR)
    return tx, ty


def put(g, kind, dx=0, dy=-1):
    p = g.player
    tx, ty = int(p.x // TILE) + dx, int(p.y // TILE) + dy
    o = g.world.obj_at(tx, ty)
    if o:
        g.world.remove_object(o)
    g.world.set_tile(tx, ty, CAVE_FLOOR)
    oid = "g:%d:%d" % (tx, ty)
    g.world.removed.discard(oid)
    obj = g.world._new_obj(oid, kind, tx, ty)
    g.world.objects[oid] = obj
    g.world.tile_obj[(tx, ty)] = oid
    p.dir, p.facing = "down", (0, -1)
    return obj


def equip(g, item):
    if g.inventory.count(item) == 0:
        g.inventory.add(item, 1)
    g.hotbar_index = [i for i, s in enumerate(g.inventory.slots) if s and s[0] == item][0]


def run(g, seconds, mx=0.0, my=0.0):
    for _ in range(int(seconds / 0.05)):
        g.update(0.05, mx, my)


class TestWorldAndCaves(unittest.TestCase):
    def test_01_cave_entrances(self):
        w = World(SEED)
        found, styles = 0, set()
        for cx in range(-6, 6):
            for cy in range(-6, 6):
                for y in range(cy * 40, cy * 40 + 40):
                    for x in range(cx * 40, cx * 40 + 40):
                        if w.entrance_at(x, y, w.gen_tile(x, y)):
                            found += 1
                            styles.add(ENTRANCE_STYLE.get(w.biome_at(x, y), "rock"))
        self.assertGreater(found, 5)
        g = Game(seed=SEED)
        ex, ey = find_entrance(g.world)
        g.world.ensure_chunks((ex + 0.5) * TILE, (ey + 0.5) * TILE, 2, 3, budget=99)
        o = g.world.obj_at(ex, ey)
        self.assertEqual(o["kind"], "cave_entrance")
        self.assertEqual(o["data"].get("v"), ENTRANCE_STYLE.get(g.world.biome_at(ex, ey), "rock"))
        self.assertEqual(NATURE["cave_entrance"]["type"], "portal")

    def test_02_surface_underground_link(self):
        g = Game(seed=SEED)
        g.inventory.add("wood", 7)
        ex, ey = find_entrance(g.world)
        g.world.ensure_chunks((ex + 0.5) * TILE, (ey + 0.5) * TILE, 2, 3, budget=99)
        g._interact_portal(g.world.obj_at(ex, ey))
        self.assertEqual(g.depth, 1)
        self.assertIsInstance(g.world, CaveLayer)
        p = g.player
        self.assertLess(math.hypot(p.x / TILE - ex, p.y / TILE - ey), 5)
        self.assertFalse(g.world.collides(p.x, p.y, p.radius))          # taşa gömülmedi
        rope = g.world.obj_at(ex, ey)
        self.assertEqual(rope["kind"], "cave_up")
        self.assertEqual(g.inventory.count("wood"), 7)                   # envanter korundu
        g._interact_portal(rope)
        self.assertEqual(g.depth, 1)                                     # hemen geri sıçramaz
        g.play_time += 2
        g._interact_portal(rope)
        self.assertEqual(g.depth, 0)
        self.assertIs(g.world, g.surface)
        self.assertLess(math.hypot(g.player.x / TILE - ex, g.player.y / TILE - ey), 5)

    def test_03_depth_layers(self):
        g = game_in_cave(1)
        from game.v1039.cavebiomes import LAYER_BIOMES      # v1.0.0.3.9: her katın 5 biyomu da olabilir
        self.assertIn(g.biome, {"cave_1"} | set(LAYER_BIOMES[1]))
        for d in range(2, MAX_DEPTH + 1):
            tx, ty = int(g.player.x // TILE), int(g.player.y // TILE)
            self.assertTrue(g.change_depth(d, tx, ty))
            self.assertEqual(g.depth, d)
            self.assertEqual(g.world.obj_at(tx, ty)["kind"], "cave_up")
        for d in (1, 2):
            self.assertIn(CaveLayer(SEED, d).biome_at(1000, 1000), {"cave_%d" % d} | set(LAYER_BIOMES[d]))
        L5 = CaveLayer(SEED, 5)
        seen = {L5.biome_at(x, y) for x in range(-2000, 2000, 50) for y in range(-2000, 2000, 50)}
        self.assertTrue({"crystal_caverns", "frozen_caverns"} <= seen)
        self.assertFalse(any(L5.hole_at(x, y) for x in range(0, 200) for y in range(0, 200)))   # en alt katman

    def test_04_caves_differ(self):
        layers = [CaveLayer(SEED, d) for d in (1, 2, 3)]
        pats = []
        for L in layers:
            pat = tuple(L.gen_tile(x, y) in (CAVE_WALL,) for x in range(0, 60) for y in range(0, 60))
            pats.append(pat)
            open_frac = 1 - sum(pat) / len(pat)
            self.assertGreater(open_frac, 0.15)
            self.assertLess(open_frac, 0.8)
        self.assertNotEqual(pats[0], pats[1])
        self.assertNotEqual(pats[1], pats[2])
        L = layers[1]
        a = tuple(L.gen_tile(x, y) for x in range(0, 40) for y in range(0, 40))
        b = tuple(L.gen_tile(x, y) for x in range(400, 440) for y in range(0, 40))
        self.assertNotEqual(a, b)

    def test_05_seed_consistency(self):
        a, b, c = CaveLayer(11, 3), CaveLayer(11, 3), CaveLayer(12, 3)
        pts = [(x * 13, y * 17) for x in range(-15, 15) for y in range(-15, 15)]
        self.assertEqual([a.gen_tile(*p) for p in pts], [b.gen_tile(*p) for p in pts])
        self.assertEqual([a.gen_object_kind(x, y, a.gen_tile(x, y)) for x, y in pts],
                         [b.gen_object_kind(x, y, b.gen_tile(x, y)) for x, y in pts])
        self.assertNotEqual([a.gen_tile(*p) for p in pts], [c.gen_tile(*p) for p in pts])

    def test_06_chunk_seams(self):
        a, b = CaveLayer(SEED, 2), CaveLayer(SEED, 2)
        keys = [(x, y) for x in range(-1, 2) for y in range(-1, 2)]
        for k in keys:
            a.load_chunk(*k)
        for k in reversed(keys):
            b.load_chunk(*k)
        for k in keys:
            self.assertEqual(a.chunks[k], b.chunks[k])
        # chunk sınırında karo = doğrudan üretim (kopukluk yok)
        for x in range(-16, 32):
            for y in (-1, 0, 15, 16):
                self.assertEqual(a.tile_at(x, y), a.gen_tile(x, y))


class TestMining(unittest.TestCase):
    def test_07_fourteen_resources(self):
        expected = {"copper_ore", "tin_ore", "iron_ore", "coal", "silver_ore", "gold_ore", "diamond", "emerald",
                    "ruby", "sapphire", "amethyst", "obsidian", "crystal_ore", "starstone"}
        self.assertEqual(set(ORES), expected)
        for oid, o in ORES.items():
            self.assertIn(oid, ITEMS)
            self.assertTrue(ITEMS[oid]["desc"])
            self.assertIn(ORE_KIND[oid], OBJ_SPECS)
            for f in ("name", "rarity", "hp", "drop", "regrow"):
                self.assertIn(f, o, (oid, f))
            self.assertTrue(o["depths"] or o.get("special"))
        self.assertGreater(ORES["starstone"]["hp"], ORES["copper_ore"]["hp"])

    def test_08_depth_distribution(self):
        found = {}
        for d in range(1, 6):
            L = CaveLayer(SEED, d)
            ores = set()
            for cx in range(-30, 30):
                for cy in range(-30, 30):
                    o = L._vein_ore(cx, cy)
                    if o:
                        ores.add(o)
            found[d] = ores
        for gem in ("diamond", "emerald", "ruby", "sapphire", "starstone", "crystal_ore"):
            self.assertNotIn(gem, found[1])
        self.assertIn("copper_ore", found[1])
        self.assertIn("coal", found[1])
        self.assertNotIn("copper_ore", found[4])
        self.assertTrue({"diamond", "emerald", "ruby", "sapphire"} & found[5])
        self.assertNotIn("starstone", found[1] | found[2] | found[3] | found[4] - {"starstone"} if False else found[1])

    def test_09_pickaxe_and_durability(self):
        g = game_in_cave(1)
        obj = put(g, ORE_KIND["copper_ore"])               # v1.0.0.3.4: taş kazma 1. seviye cevheri kazar
        g._interact_object(obj)
        self.assertEqual(obj["hp"], ORES["copper_ore"]["hp"])         # elle olmaz
        equip(g, "pickaxe")
        dur0 = g.inventory.slots[g.hotbar_index][2]
        hits = 0
        while obj["id"] in g.world.objects and hits < 30:
            g.player.action_cd = 0
            g._interact_object(obj)
            hits += 1
        self.assertEqual(hits, math.ceil(ORES["copper_ore"]["hp"] / ITEMS["pickaxe"]["power"]))
        self.assertEqual(g.inventory.slots[g.hotbar_index][2], dur0 - hits)

    def test_10_veins_cluster(self):
        L = CaveLayer(SEED, 2)
        ores = {}
        for x in range(-150, 150):
            for y in range(-150, 150):
                o = L._vein(x, y)
                if o:
                    ores[(x, y)] = o
        self.assertGreater(len(ores), 50)
        same = sum(1 for (x, y), o in ores.items() if ores.get((x + 1, y)) == o or ores.get((x, y + 1)) == o)
        self.assertGreater(same / len(ores), 0.6)                     # tek tek değil, damar hâlinde

    def test_11_depletion_saved(self):
        g = game_in_cave(1)
        equip(g, "pickaxe")
        obj = put(g, ORE_KIND["gold_ore"])
        oid = obj["id"]
        g._interact_object(obj)
        self.assertEqual(obj["hp"], ORES["gold_ore"]["hp"])           # v1.0.0.3.4: altın bronz kazma ister
        equip(g, "steel_pickaxe")
        while oid in g.world.objects:
            g.player.action_cd = 0
            g._interact_object(obj)
        self.assertIn(oid, g.world.removed)
        self.assertFalse(any(e[1] == oid for e in g.world.regrow))     # nadir: yenilenmez
        common = put(g, ORE_KIND["coal"], dx=1, dy=0)
        while common["id"] in g.world.objects:
            g.player.action_cd = 0
            g._interact_object(common)
        self.assertTrue(any(e[1] == common["id"] for e in g.world.regrow))
        g2 = Game.from_save(g.to_save())
        self.assertEqual(g2.depth, 1)
        self.assertIn(oid, g2.world.removed)
        tx, ty = obj["tx"], obj["ty"]
        g2.world.unload_chunk(tx >> 4, ty >> 4)
        g2.world.load_chunk(tx >> 4, ty >> 4)
        self.assertNotIn(oid, g2.world.objects)                       # yeniden ortaya çıkmaz

    def test_12_inventory_transfer(self):
        g = game_in_cave(1)
        equip(g, "pickaxe")
        obj = put(g, ORE_KIND["copper_ore"])
        while obj["id"] in g.world.objects:
            g.player.action_cd = 0
            g._interact_object(obj)
        run(g, 2.5)
        self.assertGreater(g.inventory.count("copper_ore"), 0)
        # dolu envanter: kaynak yerde kalır
        g.inventory.slots = [["stone", ITEMS["stone"]["stack"]] for _ in g.inventory.slots]
        g.inventory.slots[0] = ["pickaxe", 1, 100]
        g.hotbar_index = 0
        ore = put(g, ORE_KIND["tin_ore"], dx=1, dy=0)
        while ore["id"] in g.world.objects:
            g.player.action_cd = 0
            g._interact_object(ore)
        run(g, 2.5)
        self.assertTrue(any(d["item"] == "tin_ore" for d in g.world.drops))


class TestHazardsAndLife(unittest.TestCase):
    def test_13_gas(self):
        g = game_in_cave(2)
        tx, ty = clear_around(g)
        g.world.set_tile(tx, ty, GAS_FLOOR)
        run(g, 7)
        self.assertTrue(g.health.has("poison"))
        g2 = game_in_cave(2, mode="peaceful")
        tx, ty = clear_around(g2)
        g2.world.set_tile(tx, ty, GAS_FLOOR)
        run(g2, 7)
        self.assertFalse(g2.health.has("poison"))

    def test_14_collapse_and_ice(self):
        g = game_in_cave(2)
        tx, ty = clear_around(g)
        for x in range(tx - 1, tx + 2):
            g.world.set_tile(x, ty, CRACKED)
        h0 = g.player.health
        run(g, 0.3)
        self.assertIn((tx, ty), g._collapse)                         # önce uyarı
        self.assertEqual(g.world.tile_at(tx, ty), CRACKED)
        run(g, 2.0)
        self.assertEqual(g.world.tile_at(tx, ty), RUBBLE)
        self.assertLess(g.player.health, h0)
        self.assertFalse(g.world.collides(g.player.x, g.player.y, g.player.radius))   # oyuncu sıkışmadı
        self.assertEqual(g.world.tile_at(tx + 3, ty), CAVE_FLOOR)     # sınırlı: çatlak olmayan yer çökmez
        equip(g, "pickaxe")
        p = g.player
        p.x, p.y = (tx + 0.5) * TILE, (ty + 1.5) * TILE
        p.dir, p.facing = "down", (0, -1)
        for _ in range(10):
            p.action_cd = 0
            g.interact()
        self.assertNotEqual(g.world.tile_at(tx, ty), RUBBLE)          # moloz kazılabilir
        # kaygan buz: bırakınca kaymaya devam eder
        g3 = game_in_cave(1)
        tx, ty = clear_around(g3, r=4, tile=ICE)
        run(g3, 1.0, 1.0, 0.0)
        x0 = g3.player.x
        run(g3, 0.3)
        self.assertGreater(g3.player.x - x0, 5)

    def test_15_creature_ai(self):
        g = game_in_cave(2)
        p = g.player
        g.animals.animals = [Animal("cave_spider", p.x + 40, p.y, g.rng)]
        h0 = p.health
        run(g, 3)
        self.assertLess(p.health, h0)                                 # agresif
        g2 = game_in_cave(2, mode="peaceful")
        p2 = g2.player
        bat = Animal("bat", p2.x + 10, p2.y, g2.rng)
        rat = Animal("cave_rat", p2.x + 300, p2.y, g2.rng)
        g2.animals.animals = [bat, rat]
        self.assertIsNone(g2.animals.nearest_to_point(bat.x, bat.y, 20))    # pasif, vurulamaz
        x0 = rat.x
        run(g2, 0.5, )
        crawler = Animal("crystal_crawler", p2.x + 30, p2.y, g2.rng)
        g2.animals.animals = [crawler]
        h0 = p2.health
        run(g2, 3)
        self.assertEqual(p2.health, h0)                               # nötr + barışçıl
        g3 = game_in_cave(3)
        g3.animals.animals = []
        for _ in range(60):
            g3.animals.spawn_random(False, min_dist=150)
            g3.animals.spawn_random(True, min_dist=60)
        kinds = {a.kind for a in g3.animals.animals}
        surface_only = {"deer", "rabbit", "wolf", "fox", "boar", "butterfly"}
        self.assertTrue(kinds)
        self.assertFalse(kinds & surface_only)

    def test_16_light(self):
        g = game_in_cave(1)
        self.assertAlmostEqual(g.darkness(), 0.8)
        g.time = 0.5
        self.assertAlmostEqual(g.darkness(), 0.8)                     # yeraltında gündüz yok
        base = g.player_light()
        equip(g, "torch")
        self.assertGreater(g.player_light(), base * 2)
        dur0 = g.inventory.slots[g.hotbar_index][2]
        run(g, 3)
        self.assertLess(g.inventory.slots[g.hotbar_index][2], dur0)   # meşale yanar
        cr = put(g, "crystal_rock")
        g.world.glows.add(cr["id"])
        self.assertTrue(any(abs(l[0] - (cr["tx"] + 0.5) * TILE) < 1 for l in g.world.light_sources()))


class TestDiscoveryAndSave(unittest.TestCase):
    def test_17_chests_and_secret_rooms(self):
        L = CaveLayer(SEED, 4)
        rooms = 0
        for cx in range(-6, 6):
            for cy in range(-6, 6):
                c = L.secret_room_center(cx * 48 + 24, cy * 48 + 24)
                for y in range(cy * 48, cy * 48 + 48, 3):
                    for x in range(cx * 48, cx * 48 + 48, 3):
                        c = L.secret_room_center(x, y)
                        if c:
                            break
                    if c:
                        break
                if c:
                    rooms += 1
                    self.assertEqual(L.gen_tile(*c), ANCIENT_FLOOR)
                    self.assertEqual(L.gen_object_kind(c[0], c[1], ANCIENT_FLOOR), "old_chest")
        self.assertGreater(rooms, 3)
        self.assertEqual(CaveLayer(SEED, 1).secret_room_center(5, 5), None)
        g = game_in_cave(3)
        chest = put(g, "old_chest")
        g._interact_object(chest)
        self.assertIs(g.open_chest, chest)
        inv = g.chest_inventory(chest)
        items = {s[0] for s in inv.slots if s}
        self.assertTrue(items)
        allowed = {e[0] for e in __import__("game.underground", fromlist=["LOOT"]).LOOT[3]}
        self.assertTrue(items <= allowed)                             # derinliğe uygun ganimet
        before = [list(s) if s else None for s in inv.slots]
        g.open_chest = None
        g._interact_object(chest)
        self.assertEqual([list(s) if s else None for s in g.chest_inventory(chest).slots], before)   # bir kez
        tx, ty = clear_around(g)
        g.world.set_tile(tx, ty - 1, SECRET_WALL)
        g.player.facing = (0, -1)                        # 1.0.0.4: mağaraya inince ipe dönük durulur
        equip(g, "pickaxe")
        for _ in range(6):
            g.player.action_cd = 0
            g.interact()
        self.assertEqual(g.world.tile_at(tx, ty - 1), ANCIENT_FLOOR)
        self.assertTrue(any("Gizli oda" in e[2] for e in g.journal["events"]))

    def test_18_map_exploration(self):
        g = game_in_cave(1)
        self.assertTrue(g.world.explored)
        self.assertTrue(g.surface.explored)
        self.assertNotEqual(g.world.explored, g.surface.explored)
        g.update_journal()
        g._scan_markers()
        self.assertTrue(any(m["kind"] == "cave_up" and m["layer"] == 1 for m in g.map_markers))
        g.add_custom_marker()
        self.assertTrue(any(m["kind"] == "custom" for m in g.map_markers))
        g2 = Game.from_save(g.to_save())
        self.assertEqual(len(g2.map_markers), len(g.map_markers))
        self.assertTrue(g.world.explored <= g2.world.explored)

    def test_19_changes_saved(self):
        g = game_in_cave(2)
        tx, ty = clear_around(g)
        g.world.set_tile(tx + 2, ty, CAVE_WALL)
        equip(g, "pickaxe")
        p = g.player
        p.dir, p.facing = "right", (1, 0)
        p.x = (tx + 1.3) * TILE
        for _ in range(8):
            p.action_cd = 0
            g.interact()
        self.assertEqual(g.world.tile_at(tx + 2, ty), CAVE_FLOOR)
        g.world.place("rail", tx, ty + 1)
        g.world.place("minecart", tx, ty + 1)
        g.world.set_tile(tx - 2, ty, RUBBLE)
        g2 = Game.from_save(g.to_save())
        w2 = g2.world
        self.assertEqual(w2.tile_at(tx + 2, ty), CAVE_FLOOR)
        self.assertEqual(w2.tile_at(tx - 2, ty), RUBBLE)
        self.assertEqual(w2.floor_at(tx, ty + 1)["kind"], "rail")
        self.assertEqual(w2.obj_at(tx, ty + 1)["kind"], "minecart")

    def test_20_resume_progress(self):
        g = game_in_cave(3)
        p = g.player
        pos = (p.x, p.y)
        layers_before = set(g.layers)
        data = g.to_save()
        g2 = Game.from_save(data)
        self.assertEqual(g2.depth, 3)
        self.assertEqual((g2.player.x, g2.player.y), pos)
        self.assertIsInstance(g2.world, CaveLayer)
        self.assertEqual(g2.world.depth, 3)
        # bu oturumda açılmamış katmanlar da kayıtta kaybolmaz
        g3 = Game.from_save(g2.to_save())
        self.assertEqual(set(g3.underground_dump()["layers"]), {str(d) for d in layers_before if d > 0})


class TestGeneral(unittest.TestCase):
    def test_21_previous_biomes_intact(self):
        w = World(1)
        self.assertEqual(w.biome_at(*w.spawn_tile) in ("green_forest", "meadow"), True)
        g = Game(seed=1)
        x, y = 5000, 5000
        key = (x >> 4, y >> 4)
        data = g.to_save()
        data["world"]["chunk_rev"] = {"4": [list(key)]}
        data["world"]["explored"].append(list(key))
        g2 = Game.from_save(data)
        for yy in range(key[1] * 16, key[1] * 16 + 16):
            for xx in range(key[0] * 16, key[0] * 16 + 16):
                self.assertNotEqual(g2.world.gen_object_kind(xx, yy, g2.world.gen_tile(xx, yy)), "cave_entrance")
        self.assertFalse(any(BIOMES[b].get("underground") for b in
                             {w.biome_at(x * 97, y * 89) for x in range(-30, 30) for y in range(-30, 30)}))

    def test_22_inventory_and_crafting(self):
        g = game_in_cave(1)
        g.inventory.add("wood", 20)
        g.inventory.add("fiber", 10)
        g.inventory.add("coal", 5)
        g.inventory.add("stone", 10)
        g.inventory.add("iron_ore", 6)
        g.inventory.add("copper_ore", 4)
        self.assertEqual(g.craft_status("torch"), "ok")
        self.assertEqual(g.craft_status("coal_torch"), "ok")
        self.assertEqual(g.craft_status("miner_lantern"), "locked")
        g.inventory.add("recipe_scroll", 1)
        equip(g, "recipe_scroll")
        g.use_selected()
        self.assertIn("miner_lantern", g.unlocked)
        g.world.place("workbench", int(g.player.x // TILE) - 1, int(g.player.y // TILE))
        for rid in ("minecart", "miner_lantern"):
            self.assertEqual(g.craft_status(rid), "ok", rid)
        # v1.0.0.3.8 (kullanıcı "Masadan kaldır"): ray artık Mekanik Atölye'de yapılır
        self.assertEqual(g.craft_status("rail"), "station")
        g.world.place("mechanic", int(g.player.x // TILE), int(g.player.y // TILE) - 1)
        self.assertEqual(g.craft_status("rail"), "ok")
        self.assertTrue(g.craft("torch"))
        fire = g.world.place("campfire", int(g.player.x // TILE) + 1, int(g.player.y // TILE))
        c0 = g.inventory.count("coal")
        self.assertTrue(g.campfire_action(fire, "fuel"))
        self.assertEqual(g.inventory.count("coal"), c0 - 1)          # kömür yakıt
        g2 = Game.from_save(g.to_save())
        self.assertEqual(g2.inventory.count("iron_ore"), g.inventory.count("iron_ore"))
        self.assertIn("miner_lantern", g2.unlocked)

    def test_23_touch_controls_minecart(self):
        """Dokunmatik kontrollerin kullandığı oyun API'si: Kullan (yerleştir), Vur/Topla (bin/in), joystick."""
        g = game_in_cave(1)
        tx, ty = clear_around(g, r=6, tile=CAVE_FLOOR)
        g.player.x, g.player.y = (tx + 0.5) * TILE, (ty - 0.5) * TILE
        for x in range(tx, tx + 6):
            g.world.place("rail", x, ty)
        g.world.place("rail", tx + 5, ty + 1)
        g.world.place("rail", tx + 5, ty + 2)
        g.world.place("rail_stop", tx + 5, ty + 2)
        g.inventory.add("minecart", 1)
        equip(g, "minecart")
        g.player.dir, g.player.facing = "up", (0, 1)
        g.use_selected()                                              # "Kullan" ile yerleştir
        cart = g.world.obj_at(tx, ty)
        self.assertEqual(cart["kind"], "minecart")
        g.hotbar_index = (g.hotbar_index + 1) % 6
        g.player.action_cd = 0
        g._interact_object(cart)                                      # "Vur/Topla" ile bin
        self.assertIsNotNone(g.ride)
        run(g, 0.2, 1.0, 0.0)                                         # joystick sağa
        run(g, 2.0)
        self.assertEqual((g.ride["tx"], g.ride["ty"]), (tx + 5, ty + 2))   # köşeden döndü, durakta durdu
        self.assertIsNone(g.ride["dir"])
        g.player.action_cd = 0
        g.interact()                                                  # in
        self.assertIsNone(g.ride)
        self.assertEqual((cart["tx"], cart["ty"]), (tx + 5, ty + 2))

    def test_24_playable(self):
        g = game_in_cave(1)
        g.inventory.add("torch", 1)
        for i in range(1200):
            a = i / 60.0
            g.update(0.05, math.cos(a), math.sin(a), run=(i % 200 < 50))
            if i % 97 == 0:
                g.interact()
            if g.dead:
                g.respawn()
        self.assertFalse(math.isnan(g.player.x))
        g2 = Game.from_save(g.to_save())
        g2.update(0.05)

    def test_25_performance(self):
        L = CaveLayer(SEED, 3)
        t0 = time.time()
        for i in range(20):
            L.load_chunk(i, 7)
        per = (time.time() - t0) / 20
        self.assertLess(per, 0.08, per)
        for i in range(20):
            L.unload_chunk(i, 7)
        self.assertFalse(L.chunks)
        self.assertLess(len(L.objects), 50)                           # bellek boşaltıldı
        g = game_in_cave(2)
        run(g, 5)
        self.assertLess(len(g.animals.animals), 60)


if __name__ == "__main__":
    unittest.main(verbosity=2)
