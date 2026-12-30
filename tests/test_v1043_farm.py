"""1.0.0.4.3 Tarım ve Doğa modu."""
import json
import os
import unittest

from game.config import TILE
from game.game_state import Game
from game.inventory import Inventory
from game.items import ITEMS
from game.v1043 import ever43 as E, ever_data as D, ever_hooks as H, ever_map as M, ever_people as P, ever_view as V, modeview, slots43

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPR = os.path.join(ROOT, "assets", "sprites")


def new():
    g = Game(seed=5, mode="farm")
    g.inventory.add("coin", 60000)
    return g


def do(g, act, *a):
    return modeview.run(g, "ever", act, *a) if hasattr(modeview, "run") else modeview.ACTS["ever", act](g, *a)


def at(g, x, y):
    g.player.x, g.player.y = (x + .5) * TILE, (y + .5) * TILE
    g.world.ensure_chunks(x, y, 2, 3, budget=99)


def days(g, n=1, h=8.0):
    for _ in range(n):
        g.day += 1
        g.play_time += 1440
        g.time = h / 24
        g._ev_t = 0
        E.tick(g, .1)


class Quality(unittest.TestCase):
    def test_stacks(self):
        v = Inventory(6)
        v.add("carrot", 5)
        v.add("carrot", 5, 0, {"q": 2})
        v.add("carrot", 3, 0, {"q": 2})
        v.add("carrot", 1, 0, {"q": 3})
        self.assertEqual([s and (s[1], E.slot_q(s)) for s in v.slots[:4]], [(5, 0), (8, 2), (1, 3), None])
        self.assertEqual(v.count("carrot"), 14)
        v.swap(1, 0)                                           # farklı kalite birleşmez, yer değiştirir
        self.assertEqual((v.slots[0][1], v.slots[1][1]), (8, 5))
        j = v.split(0)
        self.assertEqual((v.slots[j][1], E.slot_q(v.slots[j])), (4, 2))
        w = Inventory(6)
        w.load_list(json.loads(json.dumps(v.to_list())))
        self.assertEqual([s and (s[1], E.slot_q(s)) for s in w.slots], [s and (s[1], E.slot_q(s)) for s in v.slots])
        w.sort()
        self.assertEqual(sorted((s[1], E.slot_q(s)) for s in w.slots if s), [(1, 3), (5, 0), (8, 2)])
        w.remove("carrot", 6)                                   # önce sıradan olan harcanır
        self.assertEqual(sum(s[1] for s in w.slots if s and E.slot_q(s) == 0), 0)
        self.assertEqual(w.count("carrot"), 8)

    def test_drag(self):
        v = Inventory(4)
        v.slots = [["egg", 4, 0, {"q": 1}], ["egg", 2, 0, {"q": 1}], ["egg", 3], None]
        self.assertTrue(slots43.move(v, 0, v, 1))
        self.assertEqual(v.slots[1], ["egg", 6, 0, {"q": 1}])
        slots43.move(v, 1, v, 2)
        self.assertEqual((v.slots[2][1], v.slots[1][1]), (6, 3))
        j = slots43.part(v, 2, 2)
        self.assertEqual(v.slots[j], ["egg", 2, 0, {"q": 1}])
        self.assertEqual(slots43.gather(v, 2), 2)


class Drawings(unittest.TestCase):
    def test_all_drawn(self):
        need = ["ev_l_%s@%s_%d" % (k, b[0], f) for k, r in D.LIVE.items() for b in r[6] for f in (0, 1)]
        need += ["%s_%d" % (k, f) for k in D.MOBS for f in (0, 1)]
        need += [E.b_spr(k, l + 1) for k, r in D.BUILD.items() for l in range(len(r[3]))]
        need += [r[3] for r in M.HOUSES] + ["ev_t_fountain", "ev_t_stage", "ev_sign", "ev_gate", "ev_gate2", "ev_gate_v", "ev_gate2_v", "ev_bin", "ev_glass",
                                          "ev_glass_v", "ev_lift", "ev_n_bell", "ev_n_moon", "ev_q1", "ev_q2", "ev_q3"]
        need += ["ev_token_" + f[0] for f in P.FESTS.values()]
        need += list(D.MACH) + [k + "_on" for k in D.MACH] + list(D.SPRINK) + list(E.DECOR)
        need += ["crop_%s_%d" % (k, i) for k in ("star_melon", "moonvine") for i in range(4)]
        need += ["icon_" + i for i, v in ITEMS.items() if v.get("ever")]
        self.assertEqual([n for n in need if not os.path.exists(os.path.join(SPR, n + ".png"))], [])


class Farm(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.g = new()

    def test_01_start(self):
        g = self.g
        self.assertEqual(g.mode, "farm")
        self.assertEqual(g.biome_name(), "Çiftliğin")
        self.assertGreaterEqual(g.inventory.count("hoe"), 1)
        self.assertFalse(any(E.on(q) for q in (Game(seed=5, mode="infinite"),)))

    def test_02_gates(self):
        from collections import deque
        from game.biomes import MOUNTAIN, WATER, DEEP
        g = self.g

        def walk(closed):
            shut = {(x + (0 if a in ("gol", "koru", "bahce") else i), y + (i if a in ("gol", "koru", "bahce") else 0))
                    for a, (x, y) in M.GATES.items() for i in (-1, 0, 1)} if closed else set()
            seen, q = {M.SPAWN}, deque([M.SPAWN])
            while q:
                x, y = q.popleft()
                for c in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                    if c not in seen and c not in shut and M.ground(g.surface, *c) not in (MOUNTAIN, WATER, DEEP):
                        seen.add(c)
                        q.append(c)
            n = {}
            for c in seen:
                n[M.zone(*c)] = n.get(M.zone(*c), 0) + 1
            return n
        a, b = walk(True), walk(False)
        for z in M.GATES:
            self.assertLess(a.get(z, 0), 120, z)
            self.assertGreater(b[z], 300, z)

    def test_03_build_and_animals(self):
        g = self.g
        g.ever["stage"] = 3
        for i, n in (("coop", 1), ("barn", 1), ("silo", 1)):
            g.inventory.slots = [["coin", 9000]] * 1 + [["wood", 99], ["wood", 99], ["stone", 99], ["stone", 99], ["clay", 30], ["iron_ingot", 30]] + [None] * (g.inventory.size - 7)
            do(g, "up", i)
            self.assertEqual(g.ever["b"].get(i), n, i)
            o = g.surface.obj_at(*D.BUILD[i][2])
            self.assertEqual((o["kind"], o["data"]["b"]), ("ev_bld", i))
        g.inventory.slots = [["coin", 9000]] + [None] * (g.inventory.size - 1)
        g.time = .5
        do(g, "buyan", "chicken")
        do(g, "buyan", "cow")
        self.assertEqual([a["k"] for a in g.ever["an"]], ["chicken", "cow"])
        a = g.ever["an"][0]
        h = a["h"]
        do(g, "pet", a["i"])
        self.assertGreater(a["h"], h)
        a["a"], a["h"], a["f"] = 99, 100, 1
        days(g)
        self.assertIsNotNone(a["r"])
        do(g, "take", a["i"])
        self.assertEqual(g.inventory.count("egg"), 1)
        self.assertIsNone(a["r"])

    def test_04_sell_box(self):
        g = self.g
        g.inventory.slots = [["carrot", 10, 0, {"q": 3}], ["carrot", 10]] + [None] * (g.inventory.size - 2)
        do(g, "bin", 0, 10)
        do(g, "bin", 1, 10)
        self.assertEqual(g.inventory.count("carrot"), 0)
        g.ever["mk"]["veg"] = 1.0
        a, b = E.price(g, "carrot", 3), E.price(g, "carrot", 0)
        self.assertGreater(a, b)
        c = E.coins(g)
        days(g)
        self.assertEqual(E.coins(g) - c, 10 * (a + b))

    def test_05_machines(self):
        g = self.g
        at(g, 0, 3)
        for k, r in D.MACH.items():
            for q in r[3]:
                it = {"@fruit": "berry", "@veg": "carrot"}.get(q, q)
                if it.startswith("@"):
                    continue
                o = g.world.obj_at(2, 3)
                if o:
                    g.world.remove_object(o)
                o = g.world.place(k, 2, 3)
                g.inventory.slots = [[it, 3]] + [None] * (g.inventory.size - 1)
                g.hotbar_index = 0
                H.touch(g, o)
                self.assertTrue(o["data"].get("n"), (k, it))
                self.assertFalse(E.m_ready(g, o))
                g.play_time += o["data"]["dur"] + 1
                self.assertTrue(E.m_ready(g, o))
                out = E.recipe(k, it)[0]
                H.touch(g, o)
                self.assertGreater(g.inventory.count(out), 0, (k, it, out))
        g.inventory.slots = [["coin", 9000], ["copper_ingot", 9], ["iron_ingot", 9], ["gear", 3]] + [None] * (g.inventory.size - 4)
        do(g, "mup", o["id"])
        do(g, "mup", o["id"])
        self.assertEqual(o["data"]["lv"], 2)

    def test_06_people(self):
        g = self.g
        q = E.me(g)
        at(g, *M.TOWN)
        for _ in range(20):
            g.update(.1)
        for k in P.PEOPLE:
            n = E.npc_of(g, k)
            self.assertIsNotNone(n, k)
            t, opts = E.talk(g, n, "greet")
            self.assertTrue(t and opts)
            g.inventory.slots[0] = [P.PEOPLE[k]["love"][0], 5]
            g.hotbar_index = 0
            f = q["fr"][k]
            E.talk(g, n, "gift")
            self.assertGreater(q["fr"][k], f, k)
            q["fr"][k] = 1000
            for i, s in enumerate(P.PEOPLE[k]["scenes"]):
                t, o = E.talk(g, n, "ev:scene")
                self.assertEqual(len(o), len(s[2]))
                E.talk(g, n, o[0][1])
            self.assertIsNone(E.next_scene(g, k))
        ro = next(k for k, v in P.PEOPLE.items() if v.get("ro"))
        g.ever["b"]["house"] = 3
        g.inventory.slots[0] = ["ev_ring", 1]
        E.talk(g, E.npc_of(g, ro), "gift")
        self.assertEqual(q["sp"], ro)
        days(g, 3)

    def test_07_festivals(self):
        g = self.g
        done = set()
        for _ in range(365):
            days(g, 1, 10)
            f = E.fest_today(g)
            if not f or f[0] in done:
                continue
            done.add(f[0])
            if f[2] == "animal" and not g.ever["an"]:
                E.add_animal(g, "cow", age=99)
            it = {"flower": "flower", "crop": "carrot", "dish": "tomato_soup"}.get(f[2], "carrot")
            g.inventory.slots = [[it, 3]] + [None] * (g.inventory.size - 1)
            E.me(g)["big"] = [g.day, 60.0, "Sazan"]
            r = do(g, "compete", 0) if f[2] not in ("animal", "fish", "harvest", "gift") else do(g, "compete")
            self.assertIn("in", g.ever["fest"], r)
            self.assertTrue(g.ever["fest"]["in"], (f, r))
            at(g, M.TOWN[0], M.TOWN[1])
            m = g.inventory.count("ev_medal")
            do(g, "game")
            ids = list(g.ever["fest"]["run"]["ids"])
            self.assertEqual(len(ids), E.GAME_N)
            for i in ids:
                o = g.surface.objects[i]
                g.player.x, g.player.y = (o["tx"] + .5) * TILE, (o["ty"] + .5) * TILE
                E.game_tick(g, .1)
            self.assertIsNone(g.ever["fest"]["run"])
            self.assertEqual(g.inventory.count("ev_medal"), m + 3)
            g.inventory.add("ev_medal", 40)
            i, c = P.FEST_SHOP[f[0]]
            do(g, "fbuy", i, c)
            self.assertGreaterEqual(g.inventory.count(i), 1)
            self.assertTrue(V._view(g, "senlik")["rows"])
        self.assertEqual(done, {f[0] for f in P.FESTS.values()})

    def test_08_hall_museum(self):
        g = self.g
        for r, (n, needs, *_x) in P.BUNDLES.items():
            for i, c in needs.items():
                g.inventory.slots = [[i, c]] + [None] * (g.inventory.size - 1)
                do(g, "bundle", r, i)
        self.assertTrue(set(P.BUNDLES) <= set(g.ever["open"]))
        for k, (n, ls) in P.MUSEUM.items():
            for i in ls:
                self.assertTrue(P.MUS_HINT.get(i) or D.where_fish(i), i)
                g.inventory.slots = [[i, 1]] + [None] * (g.inventory.size - 1)
                do(g, "donate", i)
        self.assertEqual(len(g.ever["mus"]), sum(len(v[1]) for v in P.MUSEUM.values()))

    def test_09_mine(self):
        g = self.g
        g.ever["deep"] = 5
        for d in range(1, 6):
            self.assertEqual(do(g, "lift", d), "close!")
            self.assertEqual(g.depth, d)
            self.assertEqual(g.biome_name(), "Maden")
        g.ever["queen"] = 0
        g.player.x, g.player.y = (M.QUEEN[0] + 4) * TILE, M.QUEEN[1] * TILE
        g._ev_t = 0
        E.tick(g, .1)
        qn = [a for a in g.animals.animals if a.kind == "ev_queen"]
        self.assertEqual(len(qn), 1)
        for _ in range(60):
            if qn[0].alive:
                g.animals.hit(qn[0], 30)
        self.assertFalse(qn[0].alive)
        g._loot_animal(qn[0])
        self.assertGreater(g.ever["queen"], g.day)
        do(g, "lift", 0)
        self.assertEqual(g.depth, 0)

    def test_10_all_pages(self):
        g = self.g
        a = E.add_animal(g, "cow", age=99)
        tabs = [t[0] for t in V.TABS] + ["satis", "senlik", "asansor", "hayvan:%d" % a["i"]] + ["yapi:" + k for k in D.BUILD] + \
            ["dukkan:" + k for k in g.ever["shop"]] + ["kisi:" + k for k in P.PEOPLE]
        for t in tabs:
            r = V._view(g, t)
            self.assertTrue(r["title"] and r["rows"], t)
            json.dumps(r)
        n = len(g.ever["an"])
        do(g, "sell", a["i"])
        self.assertEqual(len(g.ever["an"]), n - 1)

    def test_11_cook_book_pond_sleep(self):
        g = self.g
        q = E.me(g)
        g.ever["b"]["house"] = 2
        for d, r in P.DISHES.items():
            g.inventory.slots = [[{"any_fish": "fish_reed_perch", "any_fruit43": "berry"}.get(i, i), c] for i, c in r[3].items()] + [None] * (g.inventory.size - len(r[3]))
            if d not in q["rec"]:
                q["rec"].append(d)
            m = do(g, "cook", d)
            self.assertEqual(g.inventory.count(d), 1, (d, m))
        q["rec"] = []
        g.inventory.slots[0] = ["ev_book", 1]
        g.hotbar_index = 0
        g.use_selected()
        self.assertEqual(len(q["rec"]), 1)
        g.ever["b"]["pond"] = 1
        g.inventory.slots[0] = ["fish_reed_perch", 1]
        do(g, "pond_set", "fish_reed_perch")
        days(g, 4)
        do(g, "pond_take")
        self.assertGreater(g.inventory.count("fish_reed_perch"), 0)
        at(g, 0, 9)
        g.time = 22 / 24.0
        d0 = g.day
        self.assertEqual(do(g, "sleep"), "close!")
        for _ in range(400):
            g.update(.1)
        self.assertTrue(g.day > d0 or g.sleeping if hasattr(g, "sleeping") else g.day > d0)

    def test_12_sprinkler_green(self):
        g = self.g
        at(g, 5, -4)
        for x in range(3, 8):
            for y in range(-6, -1):
                o = g.world.obj_at(x, y)
                if o:
                    g.world.remove_object(o)
        g.world.place("ev_sprinkler3", 5, -4)
        f = g.world.place("farmland", 7, -2)
        f["data"].update({"soil": 21, "crop": "carrot", "g": .2, "w": -1.0, "f": 0, "sick": False, "t": g.play_time})
        E.water_day(g)
        self.assertGreater(f["data"]["w"], g.play_time)

    def test_13_save(self):
        g = self.g
        g.inventory.slots[0] = ["carrot", 7, 0, {"q": 2}]
        d = json.loads(json.dumps(g.to_save()))
        h = Game.from_save(d)
        self.assertEqual(h.ever["b"], g.ever["b"])
        self.assertEqual(h.inventory.slots[0], ["carrot", 7, 0, {"q": 2}])
        self.assertEqual(len(h.ever["an"]), len(g.ever["an"]))


class TwoPlayers(unittest.TestCase):
    def test_shared_farm(self):
        from tests.test_v1040_mp import Party
        g = new()
        g.animals.animals = []
        pt = Party(1, game=g)
        try:
            c = pt.cg["Ayşe"]
            self.assertEqual(c.mode, "farm")
            pt.until(lambda: getattr(c, "ever", None))
            self.assertEqual(c.ever["b"]["house"], 1)
            self.assertIn("hasat", E.goal_line(c))
            self.assertEqual(c.biome_name(), "Çiftliğin")
            self.assertEqual(M.ground(c.world, 0, 3), M.ground(g.world, 0, 3))
            self.assertTrue(pt.until(lambda: any(o["kind"] == "ev_sign" for o in c.world.objects.values())))
            a = next(q for q in g.all_actors() if q.name == "Ayşe")
            pt.until(lambda: g.ever["p"].get("Ayşe", {}).get("kit"))
            with g.acting(a):
                self.assertEqual(g.inventory.count("hoe"), 1)
            # misafir pencere açar, alışveriş yapar; kesesi ve dostlukları kendinin
            with g.acting(a):
                g.inventory.add("coin", 500)
            c.do43("mv_open", "ever", "dukkan:tohum", None)
            self.assertTrue(pt.until(lambda: c.__dict__.get("mv43_in")))
            self.assertEqual(c.mv43_in["title"], P.SHOPS["tohum"][0])
            i = next(k for k, r in enumerate(g.ever["shop"]["tohum"]) if r[0].startswith("seed_"))
            it = g.ever["shop"]["tohum"][i][0]
            with g.acting(a):
                n = g.inventory.count(it)
            c.do43("mv", "ever", "buy", "tohum", i, 1)

            def got():
                with g.acting(a):
                    return g.inventory.count(it) > n
            self.assertTrue(pt.until(got))
            # ortak çiftlik: misafirin kurduğu yapı ikisinde de görünür
            with g.acting(a):
                g.inventory.slots = [["coin", 9000], ["wood", 99], ["stone", 99]] + [None] * (g.inventory.size - 3)
            c.do43("mv", "ever", "up", "coop")
            self.assertTrue(pt.until(lambda: g.ever["b"].get("coop") == 1))
            self.assertTrue(pt.until(lambda: c.ever["b"].get("coop") == 1))
            self.assertTrue(pt.until(lambda: any(o["kind"] == "ev_bld" and o["data"].get("b") == "coop" for o in c.world.objects.values())))
            # hayvan misafirde de ürün simgesiyle görünür
            q = E.add_animal(g, "chicken", age=99)
            q["r"] = 1
            g.time = .5
            self.assertTrue(pt.until(lambda: any(x.kind == "ev_l_chicken" and x.ev_it == "egg" for x in c.animals.animals), 15))
            # kaliteli ürün misafirin çantasına kalitesiyle gider
            with g.acting(a):
                E.give_q(g, "carrot", 4, 2)
            self.assertTrue(pt.until(lambda: any(s and s[0] == "carrot" and E.slot_q(s) == 2 and s[1] == 4 for s in c.inventory.slots)))
            with g.acting(a):
                E.me(g)["xp"]["farm"] = 50
            self.assertNotEqual(g.ever["p"].get("Host", {}).get("xp", {}).get("farm"), 50)
        finally:
            pt.close()


if __name__ == "__main__":
    unittest.main()
