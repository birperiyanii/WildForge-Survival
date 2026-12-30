"""1.0.0.4.3: Tarım ve Doğa'dan normal oyuna açılanlar ve balçık yaratıkları."""
import json
import os
import random
import unittest

from game.biomes import BIOMES, GRASS
from game.config import TILE
from game.entities import Animal, HOSTILE_AI, SPECS
from game import fishing
from game.fishing import FISH
from game.game_state import Game
from game.items import ITEMS
from game.v1040 import temper
from game.v1043 import ever43 as E, ever_data as D, ever_people as P, modeview, ooze43 as Z, open43 as O
from tests.test_multiplayer import clear_around

SPR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "sprites")


def new(mode="infinite"):
    g = Game(seed=7, mode=mode)
    clear_around(g, g.player.x, g.player.y, 8)
    g.inventory.slots[:] = [None] * g.inventory.size
    g.animals.animals = []
    x, y = int(g.player.x // TILE), int(g.player.y // TILE)
    return g, x, y


def ids(g):
    return {r["id"] for r in g.recipes}


class Lists(unittest.TestCase):
    def test_what_opens(self):
        g = new()[0]
        shown = {i for i, v in ITEMS.items() if v.get("ever") and not v["hidden"]}
        self.assertEqual(shown, set(O.ITEMS_OK))
        self.assertEqual((len(O.FISH_OK), len(O.DISH_ST)), (10, 9))
        self.assertFalse({"ev_f_miner", "ev_f_truffle", "ev_f_star"} & shown)
        self.assertEqual({i for i in ids(g) if i.startswith("ev_")}, set(O.SAME))
        self.assertEqual(sum(i.startswith("nev_") for i in ids(g)), 11)
        self.assertEqual(g.recipe_by_id["nev_sprinkler2"]["needs"], {"iron_ingot": 1, "slime_gel": 3})
        self.assertEqual(g.recipe_by_id["nev_sprinkler3"]["needs"], {"gold_ingot": 1, "slime_gel": 8, "amethyst": 1})
        self.assertEqual(ITEMS["ev_loomm"]["name"], "Otomatik Dokuma Tezgâhı")
        self.assertEqual({r["id"] for r in g.recipes if r["out"] == "cloth"} & {"weave_cloth", "cloth_cotton", "cloth_wool"},
                         {"weave_cloth", "cloth_cotton", "cloth_wool"})                      # eski tezgâh aynen
        for f in D.LEGEND:
            self.assertNotIn(f, FISH)
        for i in O.ITEMS_OK:
            self.assertTrue(os.path.exists(os.path.join(SPR, "icon_%s.png" % i)), i)

    def test_farm_mode_keeps_its_own(self):
        f = new("farm")[0]
        self.assertFalse(any(i.startswith("nev_") for i in ids(f)))
        self.assertEqual(f.recipe_by_id["ev_sprinkler2"]["needs"], {"iron_ingot": 1, "ev_drop": 3})
        self.assertEqual(ITEMS["ev_loomm"]["name"], "Dokuma Tezgâhı")
        self.assertIn("river_lord", FISH)
        self.assertNotIn("group", ITEMS["egg"])
        g = new()[0]
        self.assertNotIn("river_lord", FISH)
        self.assertEqual(FISH["reed_perch"]["env"], ("fresh",))
        self.assertIn("nev_f_stew", ids(g))

    def test_easy_mode(self):
        g = new("easy")[0]
        self.assertTrue({"ev_barrel", "ev_loomm", "ev_sprinkler1", "nev_sprinkler2", "nev_f_stew", "nev_f_pie"} <= ids(g))

    def test_dishes_cook(self):
        g, x, y = new()
        for d, st in O.DISH_ST.items():
            r = g.recipe_by_id["n" + d]
            self.assertEqual((r["station"], r["needs"]), (st, P.DISHES[d][3]))
        g.world.place("cooking_pot", x + 1, y)
        for i, n in (("potato", 2), ("carrot", 1), ("onion", 1), ("raw_meat", 1)):
            g.inventory.add(i, n)
        self.assertTrue(g.craft_status("nev_f_stew")[0] if isinstance(g.craft_status("nev_f_stew"), tuple) else g.craft_status("nev_f_stew"))

    def test_stand_ins(self):
        g = new()[0]
        g.inventory.add("ev_duck_egg", 2)
        g.inventory.add("ev_goat_milk", 1)
        self.assertEqual((g.inventory.count("egg"), g.inventory.count("bowl_milk")), (2, 1))
        g.inventory.remove("egg", 1)
        self.assertEqual(g.inventory.count("ev_duck_egg"), 1)


class Machines(unittest.TestCase):
    def test_barrel_and_loom(self):
        g, x, y = new()
        for k, i, out, n, h in (("ev_barrel", "apple", "ev_juice", 1, 20), ("ev_loomm", "wool", "cloth", 2, 5), ("ev_loomm", "cotton", "cloth", 1, 5)):
            g.inventory.slots[:] = [None] * g.inventory.size
            o = g.world.place(k, x, y - 1)
            g.inventory.add(i, 4)
            g.hotbar_index = 0
            g._interact_object(o)
            self.assertEqual((o["data"]["n"], o["data"]["dur"], g.inventory.count(i)), (1, h * 60, 3))
            g._interact_object(o)                                               # çalışırken bozulmaz
            self.assertEqual(o["data"]["n"], 1)
            g.play_time += h * 60 + 1
            g._interact_object(o)
            self.assertEqual((g.inventory.count(out), o["data"].get("n")), (n, None))
            g.world.remove_object(o)

    def test_window_without_upgrade(self):
        g, x, y = new()
        o = g.world.place("ev_loomm", x, y - 1)
        g.inventory.add("wool", 2)
        v = modeview.build(g, "ever", "makine:" + o["id"])
        self.assertEqual((v["title"], len(v["tabs"])), ("Otomatik Dokuma Tezgâhı", 1))
        names = [b[2] for r in v["rows"] for b in r.get("b", ())]
        self.assertEqual(names, ["mput"])
        self.assertNotIn("seviye", json.dumps(v, ensure_ascii=False))
        modeview.ACTS["ever", "mup"](g, o["id"])
        self.assertNotIn("lv", o["data"])
        modeview.ACTS["ever", "mput"](g, o["id"], "wool")
        self.assertEqual(o["data"]["n"], 1)
        g.play_time += 400
        self.assertIn("mtake", [b[2] for r in modeview.build(g, "ever", "makine:" + o["id"])["rows"] for b in r.get("b", ())])
        modeview.ACTS["ever", "mtake"](g, o["id"])
        self.assertEqual(g.inventory.count("cloth"), 2)
        self.assertEqual(len(modeview.build(g, "ever", "ciftlik")["tabs"]), 1)                # defter burada açılmaz
        self.assertIsNone(modeview.ACTS["ever", "sleep"](g))

    def test_sprinklers(self):
        for k, n in (("ev_sprinkler1", 4), ("ev_sprinkler2", 8), ("ev_sprinkler3", 24)):
            g, x, y = new()
            for i in range(-3, 4):
                for j in range(-3, 4):
                    if i or j:
                        g.world.place("farmland", x + i, y + j)["data"].update({"soil": GRASS, "crop": None, "w": -1, "g": 0, "t": 0})
            g.world.place(k, x, y)
            g._farm_t = 9
            g.update_farming(.1)
            wet = [o for o in g.world.objects.values() if o["kind"] == "farmland" and o["data"]["w"] > g.play_time]
            self.assertEqual(len(wet), n)
            for o in wet:
                o["data"]["w"] = -1
            g._farm_t = 9
            g.update_farming(.1)
            self.assertFalse([o for o in wet if o["data"]["w"] > g.play_time])                  # günde bir
            g.day += 1
            g._farm_t = 9
            g.update_farming(.1)
            self.assertEqual(sum(o["data"]["w"] > g.play_time for o in wet), n)


class Nature(unittest.TestCase):
    def test_fish_conditions(self):
        g = new()[0]
        seen = {}
        for s in ("spring", "summer", "autumn", "winter"):
            type(g).season, old = property(lambda _s, s=s: s), type(g).season
            try:
                for h in (3, 8, 14, 20, 23):
                    for wx in ("clear", "rain"):
                        g.time, g.weather_id = h / 24.0, lambda wx=wx: wx
                        for env in ("fresh", "sea", "cave", "cold", "swamp", "tropical"):
                            for f, _w in fishing.fish_table(g, env, "meadow"):
                                if f in O.FISH_OK:
                                    seen.setdefault(f, set()).add((env, s, h, wx))
            finally:
                type(g).season = old
        self.assertEqual(set(seen), set(O.FISH_OK))
        self.assertEqual({e for e, *_ in seen["blind_loach"]}, {"cave"})
        self.assertEqual({q[3] for q in seen["rain_eel"]}, {"rain"})
        self.assertEqual({q[1] for q in seen["glass_minnow"]}, {"winter"})
        self.assertEqual({q[2] for q in seen["lantern_ray"]}, {3, 20, 23})
        for f in ("fan_flounder", "sail_mackerel", "lantern_ray"):
            self.assertEqual({e for e, *_ in seen[f]}, {"sea"})

    def test_duck_and_goat(self):
        g, x, y = new()
        for k, bs, item in (("duck", {"green_forest", "meadow", "swamp"}, "ev_duck_egg"), ("goat", {"meadow", "rocky_mountains"}, "ev_goat_milk")):
            self.assertEqual({b for b, d in BIOMES.items() if any(q[0] == k for q in d.get("fauna", ()))}, bs)
            self.assertTrue(any(q == k for q, _w in g.animals._weights("meadow", False)))
            a = g.animals.spawn_at(k, x + 2, y, 0)
            a.age = "adult"
            for _ in range(20):
                if a.pet:
                    break
                for f in O.LIVE[k]["eco"]["foods"]:
                    g.inventory.add(f, 3)
                g.make_pet(a) if hasattr(g, "make_pet") else g.tame_animal(a)
            self.assertTrue(a.pet)
            a.hunger = 100
            g.play_time += 3000
            g.inventory.add("wooden_bowl", 1)
            self.assertTrue(g.collect_product(a))
            self.assertGreaterEqual(g.inventory.count(item) + sum(d["n"] for d in g.world.drops if d["item"] == item), 1)
            for v in ("", "@white" if k == "duck" else "@brown"):
                self.assertTrue(os.path.exists(os.path.join(SPR, "%s%s_1.png" % (k, v))))
        f = new("farm")[0]
        self.assertFalse({"duck", "goat"} & {q for q, _w in f.animals._weights("meadow", False)})


class Ooze(unittest.TestCase):
    def test_every_biome(self):
        g = new()[0]
        g.rules["hostile"] = True
        for b, d in BIOMES.items():
            out = g.animals._weights(b, False)
            self.assertTrue(set(Z.KINDS) | {"ooze_big"} <= {k for k, _w in out}, b)
            for k in Z.ALL:
                s = Z.SPEC[k, b]
                self.assertEqual(s["attacks"], "hurt" if b in Z.CALM else "sight")
                self.assertIn(d["name"], s["name"])
                for f in (0, 1):
                    self.assertTrue(os.path.exists(os.path.join(SPR, "%s@%s_%d.png" % (k, b, f))), (k, b))
        for k in Z.ALL:
            self.assertTrue(os.path.exists(os.path.join(SPR, k + "_0.png")))
        self.assertFalse(set(Z.ALL) & {k for k, _w in new("farm")[0].animals._weights("meadow", False)})

    def test_total_hostile_same(self):
        g = new()[0]
        g.rules["hostile"] = True
        from game.entities import AnimalManager as AM
        after = AM._weights
        before = after.__closure__[[c.cell_contents.__class__.__name__ for c in after.__closure__].index("function")].cell_contents
        for b in ("swamp", "volcanic", "cave_3", "savanna"):
            bad = lambda o: sum(w for k, w in o if SPECS[k]["ai"] in HOSTILE_AI)
            a, c = before(g.animals, b, False), after(g.animals, b, False)
            self.assertAlmostEqual(bad(a), bad(c), 5)
            self.assertAlmostEqual(sum(w for _k, w in a), sum(w for _k, w in c), 5)
        g.rules["hostile"] = False
        self.assertFalse(set(Z.ALL) & {k for k, _w in g.animals._weights("swamp", False)})

    def test_calm_until_hit(self):
        g = new()[0]
        for b, calm in (("silent_lake", True), ("swamp", False)):
            a = Animal("ooze_tekgoz", g.player.x + 60, g.player.y, g.rng)
            g.animals.eco_new(a, variant=b)
            self.assertEqual(temper.calm(a), calm)
            g.animals.animals.append(a)
            g.animals.hit(a, 1)
            self.assertFalse(temper.calm(a))

    def test_split(self):
        for dmg, whole in ((99, True), (4, False)):
            g = new()[0]
            g.rules["enemy_hp"] = 1.0
            am, a = g.animals, Animal("ooze_big", g.player.x + 60, g.player.y, g.rng)
            am.eco_new(a, variant="desert")
            am.animals.append(a)
            self.assertEqual(a.spec["name"], "Büyük Çöl Peltesi")
            goo, n = [], 0
            di = g.drop_items
            g.drop_items = lambda items, x, y: goo.append(items) or di(items, x, y)
            while True:
                t = next((q for q in am.animals if q.alive), None)
                if t is None:
                    break
                if am.hit(t, dmg):
                    g._loot_animal(t)
                n += 1
                self.assertLess(n, 60)
                self.assertLessEqual(sum(q.alive for q in am.animals), 4)
            made = [q.kind for q in am.animals]
            self.assertEqual([made.count(k) for k in Z.SPLIT], [1, 2, 4])
            self.assertLessEqual(sum(i.get("slime_gel", 0) for i in goo), 2)
            self.assertGreaterEqual(sum(i.get("slime_gel", 0) for i in goo), 1)
            self.assertLessEqual(sum(any("essence" in k for k in i) for i in goo), 3)

    def test_piece_limit(self):
        g = new()[0]
        am = g.animals
        for _ in range(9):
            a = Animal("ooze_big", g.player.x + 60, g.player.y, g.rng)
            am.eco_new(a, variant="swamp")
            am.animals.append(a)
        for _ in range(80):
            t = random.choice([q for q in am.animals if q.alive] or [None])
            if t is None:
                break
            am.hit(t, 50)
            self.assertLessEqual(sum(q.alive for q in am.animals), Z.MAX_PIECES + 1)

    def test_drops_and_save(self):
        g = new()[0]
        a = Animal("ooze_obur", g.player.x + 90, g.player.y, g.rng)
        g.animals.eco_new(a, variant="molten_core")
        self.assertEqual((a.spec["hp"], a.spec["damage"], a.spec["drops"]), (50, 12, {"slime_gel": 3}))
        a.keep = True
        g.animals.animals.append(a)
        q = Game.from_save(json.loads(json.dumps(g.to_save()))).animals.animals
        b = next(o for o in q if o.kind == "ooze_obur")
        self.assertEqual((b.variant, b.spec["name"], round(b.hp, 1)), ("molten_core", "Erimiş Çekirdek Oburu", round(a.hp, 1)))

    def test_hops_toward_player(self):
        g, x, y = new()
        g.rules["hostile"] = True
        a = Animal("ooze_lopur", g.player.x + 100, g.player.y, g.rng)
        g.animals.eco_new(a, variant="swamp")
        g.animals.animals = [a]
        d0, still, air = 100, 0, 0
        for _ in range(60):
            px = a.x
            g.player.health = 100
            g.animals.update(1 / 30.0)
            g.play_time += 1 / 30.0
            v = abs(a.x - px)
            still += v < .6
            air += v > 1.5
        self.assertLess(abs(a.x - g.player.x), d0 - 40)
        self.assertTrue(still > 5 and air > 5)


if __name__ == "__main__":
    unittest.main()
