"""v0.1.1+ biyom testleri. Çalıştır: python -m unittest tests.test_biomes"""

import math
import os
import sys
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from game import config as C
from game.biomes import (BIOMES, BIOME_REV, available, MEADOW, LEAVES, MOSS, FOREST, GRASS, WATER, TILE_INFO,
                         LAND_WALK, SAND, DUNE, DRY, SNOW, ICE, PEAK, MUD, MARSH, CLIFF, JUNGLE, DEEP,
                         LAVA, ASH, BASALT, MYCEL, special_biomes, SPECIAL_FIELDS, realized)
from game.world import GLOW_KINDS
from game.config import TILE, CHUNK
from game.entities import SPECS, Animal
from game.game_state import Game
from game.nature import NATURE
from game.world import World, OBJ_SPECS

REQUIRED = ("name", "theme", "ground", "terrain", "flora", "trees", "resources", "fauna", "water", "temp",
            "humidity", "weather", "structures", "danger", "rare", "effects")
_FOUND = {}


def find_biome(w, biome, step=24, limit=4000):
    """Başlangıçtan dışa doğru tarayıp biyomun içinde (çevresi de aynı biyom) bir karo bulur."""
    key = (w.seed, biome)
    if key in _FOUND:
        return _FOUND[key]
    for r in range(0, limit, step):
        n = max(8, int(r / 6))
        for k in range(n):
            a = k / n * math.tau
            x, y = int(math.cos(a) * r), int(math.sin(a) * r)
            if w.biome_at(x, y) == biome and all(w.biome_at(x + dx, y + dy) == biome
                                                  for dx, dy in ((12, 0), (-12, 0), (0, 12), (0, -12))):
                _FOUND[key] = (x, y)
                return x, y
    return None


def sample(w, cx, cy, r=14):
    tiles, objs = {}, {}
    for y in range(cy - r, cy + r):
        for x in range(cx - r, cx + r):
            t = w.gen_tile(x, y)
            tiles[t] = tiles.get(t, 0) + 1
            k = w.gen_object_kind(x, y, t)
            if k:
                objs[k] = objs.get(k, 0) + 1
    return tiles, objs


def game_at(seed, biome, mode="infinite"):
    g = Game(seed=seed, mode=mode)
    g.animals.animals = []
    pos = find_biome(g.world, biome)
    x, y = pos
    for dx in range(0, 40):
        if g.world.tile_at(x + dx, y) in LAND_WALK and not g.world.tile_blocked(x + dx, y):
            x += dx
            break
    g.player.x, g.player.y = (x + 0.5) * TILE, (y + 0.5) * TILE
    g.world.ensure_chunks(g.player.x, g.player.y, 2, 3, budget=99)
    for dy in range(-3, 4):                 # testler için çevreyi temizle (engel ve su yok)
        for dx in range(-3, 4):
            o = g.world.obj_at(x + dx, y + dy)
            if o:
                g.world.remove_object(o)
            if g.world.tile_at(x + dx, y + dy) not in LAND_WALK:
                g.world.set_tile(x + dx, y + dy, GRASS)
    g.update_status()
    return g


class TestV011Biomes(unittest.TestCase):
    SEED = 1

    @classmethod
    def setUpClass(cls):
        cls.w = World(cls.SEED)

    def test_01_biome_data_complete(self):
        self.assertGreaterEqual(BIOME_REV, 1)
        for bid in ("green_forest", "meadow", "dense_forest", "autumn_forest"):
            self.assertIn(bid, available())
            b = BIOMES[bid]
            for f in REQUIRED:
                self.assertIn(f, b, (bid, f))
            for tile, rows in b["flora"].items():
                self.assertIn(tile, TILE_INFO)
                for kind, p in rows:
                    self.assertIn(kind, OBJ_SPECS, kind)
                self.assertLess(sum(p for _, p in rows), 0.6)
            for kind, wgt in b["fauna"]:
                self.assertIn(kind, SPECS, kind)
        for k, n in NATURE.items():          # tüm doğal nesnelerin verisi tutarlı
            self.assertIn(n["type"], ("tree", "pick", "log", "rock", "bush", "cactus", "decor", "portal", "ore",
                                      "container", "crate", "shrine", "repair", "living", "s42"), k)

    def test_02_new_biomes_exist(self):
        for b in ("meadow", "dense_forest", "autumn_forest", "green_forest"):
            self.assertIsNotNone(find_biome(self.w, b), b)

    def test_03_meadow_content(self):
        tiles, objs = sample(self.w, *find_biome(self.w, "meadow"), r=20)
        self.assertGreater(tiles.get(MEADOW, 0), 200)
        self.assertTrue({"flower_red", "flower_yellow", "flower_blue"} & set(objs))
        self.assertIn("tall_grass", objs)
        trees = sum(v for k, v in objs.items() if k in ("tree", "oak", "beech"))
        self.assertLess(trees / max(1, sum(tiles.values())), 0.03)        # seyrek ağaç

    def test_04_dense_forest_content(self):
        tiles, objs = sample(self.w, *find_biome(self.w, "dense_forest"), r=20)
        self.assertGreater(tiles.get(FOREST, 0) + tiles.get(MOSS, 0), 250)
        self.assertIn("oak", objs)
        self.assertIn("beech", objs)
        self.assertIn("fern", objs)
        trees = sum(v for k, v in objs.items() if k in ("tree", "oak", "beech"))
        self.assertGreater(trees / sum(tiles.values()), 0.08)               # sık

    def test_05_autumn_content(self):
        tiles, objs = sample(self.w, *find_biome(self.w, "autumn_forest"), r=20)
        self.assertGreater(tiles.get(LEAVES, 0), 300)
        self.assertTrue({"maple_red", "maple_orange"} & set(objs))
        self.assertIn("birch_yellow", objs)
        self.assertIn("leaf_pile", objs)

    def test_06_transitions_are_natural(self):
        w = self.w
        x0, y0 = find_biome(w, "meadow")
        changes = isolated = 0
        for y in range(y0 - 300, y0 + 300, 5):
            row = [w.biome_at(x, y) for x in range(x0 - 300, x0 + 300)]
            for i in range(1, len(row) - 1):
                if row[i] != row[i - 1]:
                    changes += 1
                if row[i] != row[i - 1] and row[i] != row[i + 1]:
                    isolated += 1
        self.assertGreater(changes, 0)
        self.assertLess(isolated / changes, 0.5)        # sınırlar dişli ama gürültü değil
        self.assertLess(changes / (120 * 600), 0.03)    # biyomlar geniş bölgeler

    def test_07_seed_determinism(self):
        a, b, c = World(42), World(42), World(43)
        pts = [(x * 37, y * 41) for x in range(-20, 20) for y in range(-20, 20)]
        self.assertEqual([a.biome_at(*p) for p in pts], [b.biome_at(*p) for p in pts])
        pts = pts[::8]                      # dağınık karoda her yapının planı baştan kurulur: 200 örnek yeter
        self.assertEqual([a.gen_tile(*p) for p in pts], [b.gen_tile(*p) for p in pts])
        self.assertEqual([a.gen_object_kind(x, y, a.gen_tile(x, y)) for x, y in pts],
                         [b.gen_object_kind(x, y, b.gen_tile(x, y)) for x, y in pts])
        self.assertNotEqual([a.gen_tile(*p) for p in pts], [c.gen_tile(*p) for p in pts])

    def test_08_chunk_order_independent(self):
        a, b = World(9), World(9)
        cx, cy = find_biome(a, "autumn_forest")
        keys = [((cx >> 4) + dx, (cy >> 4) + dy) for dx in range(-1, 2) for dy in range(-1, 2)]
        for k in keys:
            a.load_chunk(*k)
        for k in reversed(keys):
            b.load_chunk(*k)
        for k in keys:
            self.assertEqual(a.chunks[k], b.chunks[k])
            self.assertEqual(sorted(o for o in a.chunk_objs[k]), sorted(o for o in b.chunk_objs[k]))

    def test_09_old_save_keeps_explored_area(self):
        """v0.1.0 kaydı: keşfedilmiş chunk'lar eski üretimle aynı kalır, yeniler yeni biyomlarla üretilir."""
        g = Game(seed=1)
        data = g.to_save()
        w = data["world"]
        w.pop("chunk_rev", None)                      # v0.1.0'da bu alan yoktu
        data["worldgen_version"] = 2
        x0, y0 = find_biome(g.world, "autumn_forest")
        far = ((x0 >> 4), (y0 >> 4))
        w["explored"].append(list(far))              # eski oyuncu bu bölgeyi görmüştü
        g2 = Game.from_save(data)
        self.assertEqual(g2.world.biome_at(x0, y0), "green_forest")   # eski hali korunur
        self.assertEqual(g2.world.biome_at(x0 + 40, y0 + 40) in BIOMES, True)
        self.assertEqual(g2.world.spawn_tile, g.world.spawn_tile)
        # keşfedilmemiş komşu bölge yeni biyomu alır
        nx = x0 + 3 * CHUNK
        if g.world.biome_at(nx, y0) == "autumn_forest":
            self.assertEqual(g2.world.biome_at(nx, y0), "autumn_forest")

    def test_10_revisions_persist(self):
        g = Game(seed=3)
        g.world.load_chunk(50, 50)
        g.world.chunk_rev[(50, 50)] = 0              # eski revizyonlu bölge
        data = g.to_save()
        g2 = Game.from_save(data)
        self.assertEqual(g2.world.chunk_rev[(50, 50)], 0)
        self.assertEqual(g2.world.biome_at(50 * 16 + 3, 50 * 16 + 3), "green_forest")
        for c in g.world.explored:
            self.assertIn(c, g2.world.chunk_rev)

    def test_11_gather_new_resources(self):
        g = game_at(1, "dense_forest")
        p = g.player
        tx, ty = int(p.x // TILE), int(p.y // TILE)
        front = (tx, ty - 1)
        p.dir, p.facing = "down", (0, -1)
        for kind, item in (("oak", "wood"), ("fern", "fiber"), ("moss_patch", "moss"), ("flower_blue", "flower")):
            o = g.world.obj_at(*front)
            if o:
                g.world.remove_object(o)
            oid = "g:%d:%d" % front
            g.world.removed.discard(oid)
            obj = g.world._new_obj(oid, kind, *front)
            g.world.objects[oid] = obj
            g.world.tile_obj[front] = oid
            before = g.inventory.count(item)
            for _ in range(30):
                p.action_cd = 0
                g._interact_object(obj)
                if obj["kind"] != kind or oid not in g.world.objects:
                    break
            for _ in range(60):
                g.update(0.05)
            self.assertGreater(g.inventory.count(item), before, kind)
            if kind == "oak":
                self.assertEqual(obj["kind"], "stump")
                g.world.update_regrowth(g.play_time + 5000, lambda *a: False)
                self.assertEqual(obj["kind"], "oak")              # kütük yine meşe olur
        g.inventory.add("moss", 2)
        g.inventory.add("fiber", 1)
        self.assertEqual(g.craft_status("moss_bandage"), "ok")

    def test_12_fauna_matches_biome(self):
        for biome in ("meadow", "dense_forest", "autumn_forest"):
            g = game_at(1, biome)
            allowed = {k for k, _ in BIOMES[biome]["fauna"]}
            for _ in range(25):
                g.animals.spawn_random(False, min_dist=200)
                g.animals.spawn_random(True, min_dist=100)
            kinds = {a.kind for a in g.animals.animals}
            self.assertTrue(kinds, biome)
            # sınırlar dişli olduğundan komşu biyomdan da gelebilir; çoğunluk bu biyomun olmalı
            own = sum(1 for a in g.animals.animals if a.kind in allowed)
            self.assertGreater(own / len(g.animals.animals), 0.6, biome)
        g = game_at(1, "meadow", mode="peaceful")
        for _ in range(40):
            g.animals.spawn_random(False, min_dist=200)
        self.assertFalse(any(SPECS[a.kind]["ai"] == "predator" for a in g.animals.animals))

    def test_13_boar_and_ambient_behaviour(self):
        g = game_at(1, "dense_forest")
        p = g.player
        boar = Animal("boar", p.x + 40, p.y, g.rng)
        g.animals.animals = [boar]
        g.time = 0.5
        h0 = p.health
        for _ in range(80):
            g.update(0.05)
        self.assertEqual(p.health, h0)                # 1.0.0.4: vurulmadan saldırmaz
        boar.x, boar.y, boar.grudge = p.x + 40, p.y, 99.0
        for _ in range(80):
            g.update(0.05)
        self.assertLess(p.health, h0)                 # vurulunca saldırır
        g2 = game_at(1, "dense_forest", mode="peaceful")
        p2 = g2.player
        g2.animals.animals = [Animal("boar", p2.x + 40, p2.y, g2.rng)]
        h0 = p2.health
        for _ in range(80):
            g2.update(0.05)
        self.assertEqual(p2.health, h0)
        bf = Animal("butterfly", p2.x + 10, p2.y, g2.rng)
        g2.animals.animals = [bf]
        self.assertIsNone(g2.animals.nearest_to_point(bf.x, bf.y, 50))   # vurulamaz
        x0, y0 = bf.x, bf.y
        for _ in range(100):
            g2.update(0.05)
        self.assertLess(math.hypot(bf.x - x0, bf.y - y0), 400)            # merkezinden uzaklaşmaz

    def test_14_effects_journal_and_performance(self):
        g = game_at(1, "meadow")
        self.assertEqual(g.biome, "meadow")
        self.assertEqual(g.biome_name(), "Çayır")
        g.update_journal()
        self.assertIn("meadow", g.journal["biomes"])
        # Çayır: susuzluk biraz daha hızlı
        g.player.thirst = 100
        for _ in range(200):
            g.update(0.05)
        meadow_drop = 100 - g.player.thirst
        g2 = game_at(1, "green_forest")
        g2.player.thirst = 100
        for _ in range(200):
            g2.update(0.05)
        self.assertGreater(meadow_drop, 100 - g2.player.thirst)
        # başlangıç ılıman bir yerde
        w = World(777)
        self.assertIn(w.biome_at(*w.spawn_tile), ("green_forest", "meadow"))
        # chunk üretimi hızlı (masaüstü; telefonda birkaç kat yavaş olabilir)
        w = World(5)
        t0 = time.time()
        for i in range(20):
            w.load_chunk(100 + i, -40)
        per = (time.time() - t0) / 20
        self.assertLess(per, 0.06, per)


class TestV012Biomes(unittest.TestCase):
    """v0.1.2: Çöl, Karlı Orman, Karlı Dağlar."""
    SEED = 1

    @classmethod
    def setUpClass(cls):
        cls.w = World(cls.SEED)

    def _region(self, biome, r=16):
        return sample(self.w, *find_biome(self.w, biome), r=r)

    def _temp_after(self, g, seconds, time_of_day):
        g.time = time_of_day
        for _ in range(int(seconds / 0.1)):          # update dt'yi 0.1 ile sınırlar
            g.time = time_of_day
            g.update(0.1)
        return g.health.body_temp

    def test_01_data_complete(self):
        self.assertGreaterEqual(BIOME_REV, 2)
        for bid in ("desert", "snowy_forest", "snowy_mountains"):
            self.assertIn(bid, available())
            for f in REQUIRED:
                self.assertIn(f, BIOMES[bid], (bid, f))
            for kind, _ in BIOMES[bid]["fauna"]:
                self.assertIn(kind, SPECS)
            for rows in BIOMES[bid]["flora"].values():
                for kind, _ in rows:
                    self.assertIn(kind, OBJ_SPECS)

    def test_02_desert_terrain(self):
        tiles, objs = self._region("desert", 20)
        self.assertGreater(tiles.get(DUNE, 0) + tiles.get(SAND, 0), 400)
        self.assertIn(DRY, tiles)                                    # kuru yataklar / çatlak toprak
        self.assertIn("cactus", objs)
        self.assertIn("dead_bush", objs)
        self.assertNotIn("oak", objs)

    def test_03_oasis_exists(self):
        w = self.w
        found = False
        for r in range(0, 3000, 30):
            for k in range(max(8, r // 8)):
                a = k / max(8, r // 8) * math.tau
                x, y = int(math.cos(a) * r), int(math.sin(a) * r)
                if w.biome_at(x, y) == "desert" and w.gen_tile(x, y) == WATER:
                    found = True
                    break
            if found:
                break
        self.assertTrue(found)

    def test_04_desert_heat_and_thirst(self):
        g = game_at(1, "desert")
        t = self._temp_after(g, 240, 0.5)
        self.assertGreater(t, 38.3)
        self.assertIn("hot", g.health.derived())
        g.player.thirst = 100
        for _ in range(100):
            g.time = 0.5
            g.update(0.1)
        d_desert = 100 - g.player.thirst
        g2 = game_at(1, "green_forest")
        g2.player.thirst = 100
        for _ in range(100):
            g2.time = 0.5
            g2.update(0.1)
        self.assertGreater(d_desert, (100 - g2.player.thirst) * 1.5)

    def test_05_desert_cold_night(self):
        g = game_at(1, "desert")
        t = self._temp_after(g, 400, 0.0)
        self.assertLess(t, 35.8)

    def test_06_snowy_forest_content(self):
        tiles, objs = self._region("snowy_forest", 20)
        from game.v1040.powder import POWDER          # 1.0.0.4: karın bir kısmı Tozlu Kar öbeği
        self.assertGreater(tiles.get(SNOW, 0) + tiles.get(POWDER, 0), 600)
        self.assertIn("pine_snow", objs)
        self.assertIn("fir_snow", objs)
        self.assertIn("winter_bush", objs)

    def test_07_frozen_water(self):
        w = self.w
        ice = 0
        for b in ("snowy_forest", "snowy_mountains"):
            x0, y0 = find_biome(w, b)
            for y in range(y0 - 120, y0 + 120, 2):
                for x in range(x0 - 120, x0 + 120, 2):
                    if w.biome_at(x, y) == b:
                        t = w.gen_tile(x, y)
                        ice += t == ICE
                        self.assertNotEqual(t, WATER, (b, x, y))     # karlı bölgede açık su yok
        self.assertGreater(ice, 0)
        self.assertFalse(TILE_INFO[ICE][1])                            # buz üstünde yürünür
        g = game_at(1, "snowy_forest")
        p = g.player
        tx, ty = int(p.x // TILE), int(p.y // TILE)
        g.world.set_tile(tx + 1, ty, ICE)
        self.assertFalse(g.world.water_near(p.x, p.y, 40))            # v1.0.0.3.6 cihaz testi: buzdan içilmez

    def test_08_snow_slows(self):
        def dist_on(tile):
            g = game_at(1, "meadow")
            p = g.player
            tx, ty = int(p.x // TILE), int(p.y // TILE)
            for dx in range(-1, 12):
                g.world.set_tile(tx + dx, ty, tile)
                o = g.world.obj_at(tx + dx, ty)
                if o:
                    g.world.remove_object(o)
            x0 = p.x
            for _ in range(10):
                g.update(0.05, 1.0, 0.0)
            return p.x - x0
        self.assertLess(dist_on(SNOW), dist_on(GRASS) * 0.9)

    def test_09_cold_and_campfire(self):
        g = game_at(1, "snowy_forest")
        t = self._temp_after(g, 300, 0.5)
        self.assertLess(t, 35.8)                                       # gündüz bile üşütür
        g2 = game_at(1, "snowy_forest")
        p = g2.player
        fire = g2.world.place("campfire", int(p.x // TILE) + 1, int(p.y // TILE))
        fire["state"] = "lit"
        fire["data"]["fuel"] = 9999
        g2.world.lit_campfires.add(fire["id"])
        g2.update_status()
        self.assertGreater(self._temp_after(g2, 300, 0.5), t + 0.5)

    def test_10_snowy_mountains(self):
        tiles, objs = self._region("snowy_mountains", 30)
        self.assertIn(SNOW, tiles)
        self.assertTrue(TILE_INFO[PEAK][1])
        w = self.w
        caves = 0
        x0, y0 = find_biome(w, "snowy_mountains")
        for y in range(y0 - 200, y0 + 200):
            for x in range(x0 - 200, x0 + 200):
                if w.biome_at(x, y) == "snowy_mountains" and w.gen_object_kind(x, y, w.gen_tile(x, y)) == "cave_entrance":
                    caves += 1
        self.assertGreater(caves, 0)                                  # yalnızca küçük girişler
        self.assertIn(NATURE["cave_entrance"]["type"], ("decor", "portal"))   # v0.2.0'da gerçek geçit

    def test_11_fauna_per_biome(self):
        # v1.0.0.3.6: oran tek tohumda sınıra çok yakındı (bir canlı farkla değişiyordu), birkaç tohumun toplamına bakılır
        for biome in ("desert", "snowy_forest", "snowy_mountains"):
            own = total = 0
            for seed in (1, 3, 5):
                g = game_at(seed, biome)
                allowed = {k for k, _ in BIOMES[biome]["fauna"]}
                for _ in range(30):
                    g.animals.spawn_random(False, min_dist=200)
                    g.animals.spawn_random(True, min_dist=100)
                self.assertTrue(g.animals.animals, biome)
                own += sum(1 for a in g.animals.animals if a.kind in allowed)
                total += len(g.animals.animals)
                # v0.4.0: her canlı, doğduğu karonun biyomuna ait olmalı (sınır bölgelerindeki komşu biyom canlıları dahil)
                for a in g.animals.animals:
                    tx, ty = int(a.home[0] // TILE), int(a.home[1] // TILE)
                    b = g.world.biome_at(tx, ty)
                    self.assertIn(a.kind, {k for k, _ in BIOMES[b]["fauna"]}, (biome, b, a.kind))
            self.assertGreater(own / total, 0.5, biome)

    def test_12_venom(self):
        g = game_at(1, "desert")
        g.time = 0.9  # v1.0.0.3.9 gece avcıları: yırtıcılar gündüz ancak vurulunca saldırır, deneme gece
        p = g.player
        poisoned = False
        for _ in range(12):
            g.health.conditions.clear()
            p.health = 100
            p.invuln = 0
            g.animals.animals = [Animal("snake", p.x + 14, p.y, g.rng)]
            g.animals.animals[0].grudge = 99.0  # 1.0.0.4: gerçek hayvan ancak vurulunca saldırır
            for _ in range(30):
                g.update(0.05)
            if g.health.has("poison"):
                poisoned = True
                break
        self.assertTrue(poisoned)

    def test_13_bear_attacks_and_cuts(self):
        g = game_at(1, "snowy_mountains")
        p = g.player
        g.animals.animals = [Animal("bear", p.x + 50, p.y, g.rng)]
        g.animals.animals[0].grudge = 99.0  # 1.0.0.4: gerçek hayvan ancak vurulunca saldırır
        h0 = p.health
        for _ in range(120):                          # 1.0.0.4: canlı hızları değişti, ayı daha geç yetişir
            g.update(0.05)
        self.assertLess(p.health, h0 - 10)
        self.assertTrue(g.health.has("cut"))

    def test_14_cactus(self):
        g = game_at(1, "desert")
        p = g.player
        tx, ty = int(p.x // TILE), int(p.y // TILE) - 1
        oid = "g:%d:%d" % (tx, ty)
        obj = g.world._new_obj(oid, "cactus", tx, ty)
        g.world.objects[oid] = obj
        g.world.tile_obj[(tx, ty)] = oid
        h0 = p.health
        p.invuln = 0
        g._interact_object(obj)
        self.assertLess(p.health, h0)                                 # elle: diken
        g.inventory.add("axe", 1)
        g.hotbar_index = [i for i, s_ in enumerate(g.inventory.slots) if s_ and s_[0] == "axe"][0]
        h1 = p.health
        for _ in range(5):
            p.action_cd = 0
            g._interact_object(obj)
        self.assertEqual(p.health, h1)                                # balta ile güvenli
        for _ in range(40):
            g.update(0.05)
        self.assertGreater(g.inventory.count("cactus_flesh"), 0)
        p.thirst = 50
        g.hotbar_index = [i for i, s_ in enumerate(g.inventory.slots) if s_ and s_[0] == "cactus_flesh"][0]
        g.use_selected()
        self.assertGreater(p.thirst, 60)

    def test_15_old_revision_regions_stay(self):
        """v0.1.1'de keşfedilmiş bölge (rev 1): çöl iklimi orada Çayır/benzeri olarak kalır."""
        g = Game(seed=1)
        x0, y0 = find_biome(g.world, "desert")
        key = (x0 >> 4, y0 >> 4)
        data = g.to_save()
        data["world"]["chunk_rev"] = {"1": [list(key)]}
        data["world"]["explored"].append(list(key))
        g2 = Game.from_save(data)
        self.assertNotEqual(g2.world.biome_at(x0, y0), "desert")
        self.assertEqual(g2.world.chunk_rev[key], 1)
        self.assertEqual(Game.from_save(g2.to_save()).world.chunk_rev[key], 1)

    def test_16_peaceful_no_venomous_spawns_and_no_cold(self):
        g = game_at(1, "desert", mode="peaceful")
        for _ in range(40):
            g.animals.spawn_random(False, min_dist=200)
        self.assertFalse(any(a.kind in ("snake", "scorpion") for a in g.animals.animals))
        g2 = game_at(1, "snowy_mountains", mode="peaceful")
        self.assertGreater(self._temp_after(g2, 200, 0.0), 36.5)


class TestV013Biomes(unittest.TestCase):
    """v0.1.3: Bataklık, Kayalık Dağlar, Tropikal Orman."""
    SEED = 1

    @classmethod
    def setUpClass(cls):
        cls.w = World(cls.SEED)

    def _region(self, biome, r=18):
        return sample(self.w, *find_biome(self.w, biome), r=r)

    def _put(self, g, kind, dx=0, dy=-1):
        p = g.player
        tx, ty = int(p.x // TILE) + dx, int(p.y // TILE) + dy
        o = g.world.obj_at(tx, ty)
        if o:
            g.world.remove_object(o)
        oid = "g:%d:%d" % (tx, ty)
        g.world.removed.discard(oid)
        obj = g.world._new_obj(oid, kind, tx, ty)
        g.world.objects[oid] = obj
        g.world.tile_obj[(tx, ty)] = oid
        return obj

    def test_01_data_complete(self):
        self.assertGreaterEqual(BIOME_REV, 3)
        for bid in ("swamp", "rocky_mountains", "tropical_forest"):
            self.assertIn(bid, available())
            for f in REQUIRED:
                self.assertIn(f, BIOMES[bid], (bid, f))
            for kind, _ in BIOMES[bid]["fauna"]:
                self.assertIn(kind, SPECS)
            for rows in BIOMES[bid]["flora"].values():
                for kind, _ in rows:
                    self.assertIn(kind, OBJ_SPECS)

    def test_02_swamp_terrain(self):
        tiles, objs = self._region("swamp", 22)
        self.assertGreater(tiles.get(MARSH, 0), 50)
        self.assertGreater(tiles.get(MUD, 0), 50)
        for k in ("reeds", "swamp_tree"):
            self.assertIn(k, objs)
        self.assertTrue({"lily", "clay_deposit"} & set(objs))

    def test_03_mud_and_marsh_slow(self):
        def dist_on(tile):
            g = game_at(1, "swamp")
            p = g.player
            tx, ty = int(p.x // TILE), int(p.y // TILE)
            for dx in range(-1, 12):
                g.world.set_tile(tx + dx, ty, tile)
                o = g.world.obj_at(tx + dx, ty)
                if o:
                    g.world.remove_object(o)
            x0 = p.x
            for _ in range(10):
                g.update(0.05, 1.0, 0.0)
            return p.x - x0
        grass = dist_on(GRASS)
        self.assertLess(dist_on(MUD), grass * 0.8)
        marsh = dist_on(MARSH)
        self.assertGreater(marsh, 0)                       # sığ bataklıkta yürünür
        self.assertLess(marsh, grass * 0.7)

    def test_04_marsh_water_wet_and_dirty(self):
        g = game_at(1, "swamp")
        p = g.player
        tx, ty = int(p.x // TILE), int(p.y // TILE)
        g.world.set_tile(tx, ty, MARSH)
        for _ in range(50):
            g.update(0.1)
        self.assertGreater(g.health.wet, 20)               # bataklıkta yürümek ıslatır
        g.health.contamination = 0
        p.thirst = 40
        g.drink()
        marsh_c = g.health.contamination
        g2 = game_at(1, "green_forest")
        p2 = g2.player
        g2.world.set_tile(int(p2.x // TILE) + 1, int(p2.y // TILE), WATER)
        g2.health.contamination = 0
        p2.thirst = 40
        g2.drink()
        self.assertGreater(marsh_c, g2.health.contamination * 2)

    def test_05_mosquitoes_spread_disease(self):
        g = game_at(1, "swamp")
        p = g.player
        g.health.contamination = 0
        g.animals.animals = [Animal("mosquito", p.x + 5, p.y + 5, g.rng) for _ in range(4)]
        for _ in range(200):
            for a in g.animals.animals:
                a.ax, a.ay = p.x, p.y
            g.update(0.05)
        self.assertGreater(g.health.contamination, 0)

    def test_06_wounds_infect_faster_in_swamp(self):
        res = {}
        for biome in ("swamp", "green_forest"):
            g = game_at(1, biome)
            g.health.add("cut")
            g.player.health = 100
            for _ in range(800):                           # 80 sn
                g.player.health = 100
                g.update(0.1)
            res[biome] = g.health.has("infected_wound")
        self.assertTrue(res["swamp"])
        self.assertFalse(res["green_forest"])

    def test_07_crocodile_habitat_and_attack(self):
        g = game_at(1, "swamp")
        g.time = 0.9  # v1.0.0.3.9 gece avcıları: yırtıcılar gündüz ancak vurulunca saldırır, deneme gece
        w = g.world
        for _ in range(200):
            g.animals.spawn_at("crocodile", 0, 0, 0) if False else None
        g.animals.animals = []
        for _ in range(80):
            g.animals.spawn_random(False, min_dist=200)
        crocs = [a for a in g.animals.animals if a.kind == "crocodile"]
        for a in crocs:
            tx, ty = int(a.x // TILE), int(a.y // TILE)
            self.assertTrue(w.tile_at(tx, ty) in (MARSH, MUD) or any(
                w.tile_at(tx + dx, ty + dy) in (WATER, MARSH) for dx in range(-2, 3) for dy in range(-2, 3)))
        p = g.player
        g.animals.animals = [Animal("crocodile", p.x + 40, p.y, g.rng)]
        g.animals.animals[0].grudge = 99.0  # 1.0.0.4: gerçek hayvan ancak vurulunca saldırır
        h0 = p.health
        for _ in range(80):
            g.update(0.05)
        self.assertLess(p.health, h0 - 10)

    def test_08_fish_stay_in_water(self):
        g = game_at(1, "swamp")
        p = g.player
        tx, ty = int(p.x // TILE), int(p.y // TILE)
        for dy in range(2, 6):
            for dx in range(-3, 4):
                g.world.set_tile(tx + dx, ty + dy, MARSH)
        fish = Animal("swamp_fish", (tx + 0.5) * TILE, (ty + 3.5) * TILE, g.rng)
        g.animals.animals = [fish]
        for _ in range(300):
            g.update(0.05)
            self.assertIn(g.world.tile_at(int(fish.x // TILE), int(fish.y // TILE)), (MARSH, WATER, DEEP))

    def test_09_rocky_cliffs_block_but_passes_exist(self):
        w = self.w
        x0, y0 = find_biome(w, "rocky_mountains")
        tiles, _ = sample(w, x0, y0, 40)
        self.assertGreater(tiles.get(CLIFF, 0), 10)
        self.assertTrue(TILE_INFO[CLIFF][1])
        # geçitler: bölgedeki yürünebilir alanın büyük kısmı birbirine bağlı
        R = 40
        walk = {(x, y) for y in range(y0 - R, y0 + R) for x in range(x0 - R, x0 + R)
                if w.gen_tile(x, y) in LAND_WALK}
        start = max(walk, key=lambda c: -abs(c[0] - x0) - abs(c[1] - y0))
        seen, stack = {start}, [start]
        while stack:
            x, y = stack.pop()
            for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if n in walk and n not in seen:
                    seen.add(n)
                    stack.append(n)
        self.assertGreater(len(seen) / len(walk), 0.6)
        # oyuncu uçurumdan geçemez
        g = game_at(1, "rocky_mountains")
        p = g.player
        tx, ty = int(p.x // TILE), int(p.y // TILE)
        for dy in range(-3, 4):
            g.world.set_tile(tx + 2, ty + dy, CLIFF)
        for _ in range(60):
            g.update(0.05, 1.0, 0.0)
        self.assertLess(p.x, (tx + 2) * TILE)

    def test_10_minerals_and_clay(self):
        g = game_at(1, "rocky_mountains")
        g.inventory.add("pickaxe", 1)
        g.hotbar_index = [i for i, s_ in enumerate(g.inventory.slots) if s_ and s_[0] == "pickaxe"][0]
        obj = self._put(g, "mineral_rock")
        for _ in range(20):
            g.player.action_cd = 0
            g._interact_object(obj)
        clay = self._put(g, "clay_deposit", dx=1, dy=0)
        g._interact_object(clay)
        for _ in range(60):
            g.update(0.05)
        self.assertGreater(g.inventory.count("copper_ore"), 0)
        self.assertGreater(g.inventory.count("clay"), 0)

    def test_11_tropical_terrain(self):
        tiles, objs = self._region("tropical_forest", 22)
        self.assertGreater(tiles.get(JUNGLE, 0), 500)
        for k in ("jungle_tree", "banana_tree", "palm", "fruit_bush", "poison_plant"):
            self.assertIn(k, objs)

    def test_12_tropical_rains_often(self):
        def rainy_hours(biome):
            g = game_at(1, biome)
            n = 0
            for day in range(1, 11):
                g.day = day
                for hour in range(24):
                    g.time = (hour + 0.5) / 24
                    n += g.health._biome_rain(g) > 0
            return n
        self.assertGreater(rainy_hours("tropical_forest"), rainy_hours("green_forest") * 2)
        self.assertEqual(rainy_hours("desert"), 0)

    def test_13_poison_plant_and_antidote(self):
        g = game_at(1, "tropical_forest")
        poisoned = False
        for _ in range(10):
            g.health.conditions.clear()
            obj = self._put(g, "poison_plant")
            g._interact_object(obj)
            if g.health.has("poison"):
                poisoned = True
                break
        self.assertTrue(poisoned)
        for _ in range(40):
            g.update(0.05)
        self.assertGreater(g.inventory.count("poison_herb"), 0)
        g.inventory.add("berry", 2)
        g.world.place("workbench", int(g.player.x // TILE) - 1, int(g.player.y // TILE))
        self.assertEqual(g.craft_status("herb_antidote"), "ok")

    def test_14_jaguar_and_monkeys(self):
        g = game_at(1, "tropical_forest")
        g.time = 0.9  # v1.0.0.3.9 gece avcıları: yırtıcılar gündüz ancak vurulunca saldırır, deneme gece
        p = g.player
        g.animals.animals = [Animal("jaguar", p.x + 60, p.y, g.rng)]
        g.animals.animals[0].grudge = 99.0  # 1.0.0.4: gerçek hayvan ancak vurulunca saldırır
        h0 = p.health
        for _ in range(60):
            g.update(0.05)
        self.assertLess(p.health, h0)
        self.assertTrue(g.health.has("cut"))
        g2 = game_at(1, "tropical_forest", mode="peaceful")
        p2 = g2.player
        m = Animal("monkey", p2.x + 300, p2.y, g2.rng)
        j = Animal("jaguar", p2.x + 420, p2.y, g2.rng)
        g2.animals.animals = [m, j]
        x0 = m.x
        for _ in range(10):
            g2.update(0.05)
        self.assertLess(m.x, x0)                           # maymun jaguardan kaçar

    def test_15_fauna_per_biome(self):
        for biome in ("swamp", "rocky_mountains", "tropical_forest"):
            g = game_at(1, biome)
            allowed = {k for k, _ in BIOMES[biome]["fauna"]}
            for _ in range(40):
                g.animals.spawn_random(False, min_dist=200)
                g.animals.spawn_random(True, min_dist=100)
            self.assertTrue(g.animals.animals, biome)
            own = sum(1 for a in g.animals.animals if a.kind in allowed)
            self.assertGreater(own / len(g.animals.animals), 0.5, biome)
            # v0.4.0: her canlı, doğduğu karonun biyomuna ait olmalı (sınır bölgelerindeki komşu biyom canlıları dahil)
            for a in g.animals.animals:
                tx, ty = int(a.home[0] // TILE), int(a.home[1] // TILE)
                b = g.world.biome_at(tx, ty)
                self.assertIn(a.kind, {k for k, _ in BIOMES[b]["fauna"]}, (biome, b, a.kind))

    def test_16_tropical_food_and_old_regions(self):
        g = game_at(1, "tropical_forest")
        p = g.player
        for item in ("banana", "coconut", "tropical_fruit"):
            g.inventory.add(item, 1)
            p.hunger, p.thirst = 50, 50
            g.hotbar_index = [i for i, s_ in enumerate(g.inventory.slots) if s_ and s_[0] == item][0]
            g.use_selected()
            self.assertGreater(p.hunger + p.thirst, 105, item)
        g = Game(seed=1)
        x0, y0 = find_biome(g.world, "swamp")
        key = (x0 >> 4, y0 >> 4)
        data = g.to_save()
        data["world"]["chunk_rev"] = {"2": [list(key)]}
        data["world"]["explored"].append(list(key))
        g2 = Game.from_save(data)
        self.assertNotEqual(g2.world.biome_at(x0, y0), "swamp")    # v0.1.2'de görülmüş bölge değişmez


class TestV014Special(unittest.TestCase):
    """v0.1.4: özel biyom altyapısı, Volkanik Bölge, Mantar Ormanı."""
    SEED = 1

    @classmethod
    def setUpClass(cls):
        cls.w = World(cls.SEED)

    def _find(self, b):
        return find_biome(self.w, b, limit=8000)

    def _put(self, g, kind, dx=0, dy=-1):
        p = g.player
        tx, ty = int(p.x // TILE) + dx, int(p.y // TILE) + dy
        o = g.world.obj_at(tx, ty)
        if o:
            g.world.remove_object(o)
        oid = "g:%d:%d" % (tx, ty)
        g.world.removed.discard(oid)
        obj = g.world._new_obj(oid, kind, tx, ty)
        g.world.objects[oid] = obj
        g.world.tile_obj[(tx, ty)] = oid
        if kind in GLOW_KINDS:
            g.world.glows.add(oid)
        return obj

    def _game(self, biome, mode="infinite"):
        find_biome(World(1), biome, limit=8000)
        return game_at(1, biome, mode)

    def _equip(self, g, item):
        g.inventory.add(item, 1)
        g.hotbar_index = [i for i, s_ in enumerate(g.inventory.slots) if s_ and s_[0] == item][0]

    def test_01_special_infrastructure(self):
        self.assertGreaterEqual(BIOME_REV, 4)
        impl = [b for b in special_biomes(implemented_only=True) if not BIOMES[b].get("underground")]
        self.assertTrue({"volcanic", "mushroom_forest"} <= set(impl))
        self.assertEqual(len(impl), 12)                       # v0.5.1: +10 yüzey özel biyomu
        for bid in impl:
            for f in SPECIAL_FIELDS + REQUIRED:
                self.assertIn(f, BIOMES[bid], (bid, f))

    def test_02_future_special_registered_not_active(self):
        future = ["ancient_forest", "luminous_forest", "ashlands",       # kristal/donmuş mağaralar v0.2.0'da yeraltında
                  "blossom_valley", "red_canyon", "coral_shores", "deep_mire", "forgotten_ruins",
                  "waterfall_valley", "starfall_fields"]
        allsp = special_biomes()
        for b in future:                                   # v0.5.1 (rev 9) ile açıldılar; eski bölgeler bozulmaz
            self.assertIn(b, allsp)
            self.assertNotIn(b, available(8))
            self.assertIn(b, available())
            self.assertIn(realized(b, 8), available(8))     # rev 8 bölgelerinde açık bir biyoma düşer
            self.assertEqual(realized(b), b)
        w = self.w
        seen = {w.biome_at(x, y) for x in range(-6000, 6000, 120) for y in range(-6000, 6000, 120)}
        self.assertTrue(seen & set(future))

    def test_03_rarity_balanced(self):
        w = self.w
        c, n = {}, 0
        for x in range(-6000, 6000, 100):
            for y in range(-6000, 6000, 100):
                b = w.biome_at(x, y)
                c[b] = c.get(b, 0) + 1
                n += 1
        for b in ("volcanic", "mushroom_forest"):
            self.assertGreater(c.get(b, 0) / n, 0.0005, b)    # var
            self.assertLess(c.get(b, 0) / n, 0.05, b)         # ama nadir
        self.assertNotIn(w.biome_at(*w.spawn_tile), ("volcanic", "mushroom_forest"))

    def test_04_volcanic_terrain(self):
        tiles, objs = sample(self.w, *self._find("volcanic"), r=16)
        self.assertGreater(tiles.get(LAVA, 0), 10)
        self.assertGreater(tiles.get(ASH, 0) + tiles.get(BASALT, 0), 200)
        self.assertIn("obsidian_rock", objs)

    def test_05_lava_blocks(self):
        # v1.0.0.3.6: lav artik girilebilir sivi; arazi icin hala engel,
        # oyuncu icinde yavaslar ve yanar.
        self.assertTrue(TILE_INFO[LAVA][1])
        g = self._game("volcanic")
        p = g.player
        tx, ty = int(p.x // TILE), int(p.y // TILE)
        for dy in range(-3, 4):
            for dx in range(-3, 4):
                g.world.set_tile(tx + dx, ty + dy, LAVA)
        self.assertLess(g.liquid_speed(), 0.6)
        h0 = p.health
        for _ in range(20):
            g.update(0.05, 0.0, 0.0)
        self.assertLess(p.health, h0)

    def test_06_lava_burns(self):
        g = self._game("volcanic")
        p = g.player
        g.world.set_tile(int(p.x // TILE) + 1, int(p.y // TILE), LAVA)
        h0 = p.health
        for _ in range(30):
            p.invuln = 0
            g.update(0.05)
        self.assertLess(p.health, h0)
        g2 = self._game("volcanic", "peaceful")
        p2 = g2.player
        g2.world.set_tile(int(p2.x // TILE) + 1, int(p2.y // TILE), LAVA)
        h0 = p2.health
        for _ in range(30):
            g2.update(0.05)
        self.assertGreaterEqual(p2.health, h0)

    def test_07_volcanic_heat(self):
        g = self._game("volcanic")
        for _ in range(2400):
            g.time = 0.5
            g.update(0.1)
        self.assertIn("hot", g.health.derived())

    def test_08_obsidian_and_crystal(self):
        g = self._game("volcanic")
        obj = self._put(g, "obsidian_rock")
        g._interact_object(obj)
        self.assertIn(obj["id"], g.world.objects)             # kazmasız kırılmaz
        self._equip(g, "pickaxe")
        for _ in range(40):
            g.player.action_cd = 0
            if obj["id"] not in g.world.objects:
                break
            g._interact_object(obj)
        cr = self._put(g, "crystal_rock", dx=1, dy=0)
        for _ in range(40):
            g.player.action_cd = 0
            if cr["id"] not in g.world.objects:
                break
            g._interact_object(cr)
        for _ in range(60):
            g.update(0.05)
        self.assertGreater(g.inventory.count("obsidian"), 0)
        self.assertGreater(g.inventory.count("crystal_shard"), 0)

    def test_09_glowing_objects_light(self):
        g = self._game("mushroom_forest")
        obj = self._put(g, "glow_mushroom")
        cr = self._put(g, "crystal_rock", dx=2, dy=0)
        lights = list(g.world.light_sources())
        cx = (obj["tx"] + 0.5) * TILE
        self.assertTrue(any(abs(l[0] - cx) < 1 for l in lights))
        self.assertTrue(any(abs(l[0] - (cr["tx"] + 0.5) * TILE) < 1 for l in lights))
        g.world.remove_object(obj)
        self.assertFalse(any(abs(l[0] - cx) < 1 and abs(l[1] - (obj["ty"] + 0.6) * TILE) < 1
                             for l in g.world.light_sources()))

    def test_10_mushroom_forest_terrain(self):
        tiles, objs = sample(self.w, *self._find("mushroom_forest"), r=14)
        self.assertGreater(tiles.get(MYCEL, 0), 300)
        for k in ("giant_mushroom", "glow_mushroom", "mushroom_purple", "mushroom"):
            self.assertIn(k, objs)

    def test_11_giant_mushroom_regrows(self):
        g = self._game("mushroom_forest")
        self._equip(g, "axe")
        obj = self._put(g, "giant_mushroom")
        for _ in range(30):
            g.player.action_cd = 0
            if obj["kind"] != "giant_mushroom":
                break
            g._interact_object(obj)
        for _ in range(40):
            g.update(0.05)
        self.assertGreater(g.inventory.count("mushroom"), 0)
        self.assertEqual(obj["kind"], "stump")
        g.world.update_regrowth(g.play_time + 5000, lambda *a: False)
        self.assertEqual(obj["kind"], "giant_mushroom")

    def test_12_mushroom_kinds(self):
        g = self._game("mushroom_forest")
        p = g.player
        p.hunger = 40
        self._equip(g, "purple_mushroom")
        g.use_selected()
        self.assertTrue(g.health.has("poison"))              # zehirli
        g.health.conditions.clear()
        g.health.stamina = 20
        self._equip(g, "glow_mushroom")
        g.use_selected()
        self.assertGreater(g.health.stamina, 60)             # özel etki
        self.assertFalse(g.health.has("poison"))

    def test_13_glow_bugs_at_night(self):
        g = self._game("mushroom_forest")
        g.time = 0.0
        g.animals.animals = []
        for _ in range(60):
            g.animals.spawn_random(True, min_dist=60)
        self.assertTrue(any(a.kind == "glow_bug" for a in g.animals.animals))
        self.assertTrue(SPECS["glow_bug"].get("glow"))

    def test_14_special_discovery_journal(self):
        g = self._game("volcanic")
        g.journal["biomes"].pop("volcanic", None)
        n = len(g.journal["events"])
        g.update_journal()
        self.assertIn("volcanic", g.journal["biomes"])
        self.assertTrue(any("Nadir bölge" in str(e) for e in g.journal["events"][n:]))
        n2 = len(g.journal["events"])
        g.update_journal()
        self.assertEqual(len(g.journal["events"]), n2)        # yalnızca bir kez

    def test_15_old_regions_and_save(self):
        g = Game(seed=1)
        x0, y0 = self._find("volcanic")
        key = (x0 >> 4, y0 >> 4)
        data = g.to_save()
        data["world"]["chunk_rev"] = {"3": [list(key)]}
        data["world"]["explored"].append(list(key))
        g2 = Game.from_save(data)
        self.assertNotEqual(g2.world.biome_at(x0, y0), "volcanic")   # v0.1.3'te görülmüş bölge aynı
        g3 = self._game("mushroom_forest")
        g3.inventory.add("glow_mushroom", 3)
        g4 = Game.from_save(g3.to_save())
        self.assertEqual(g4.inventory.count("glow_mushroom"), g3.inventory.count("glow_mushroom"))
        self.assertEqual(g4.biome, "mushroom_forest")


if __name__ == "__main__":
    unittest.main(verbosity=2)
