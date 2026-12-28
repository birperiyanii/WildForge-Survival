"""1.0.0.4.2.0 "Kayıp Tapınaklar": doğal yapılar, tapınaklar, benzersiz eşyalar, Karakter ekranı, oynanış ayarları, Sefer."""
import json
import math
import os
import random
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from game.config import TILE  # noqa: E402
from game.game_state import Game  # noqa: E402
from game.items import ITEMS  # noqa: E402
from game.v1042 import persona, sefer as X, sefer_data as D, sefer_map as M, sites as S, temples as T, uniq as U  # noqa: E402
from game.v1042.struct_data import STRUCTS  # noqa: E402


def plans(w, name, n):
    cs = next(c for q, c, _f in S.PROVIDERS if q == name)
    k = n // cs
    return [p for p in (S.plan(w, name, x, y) for y in range(-k, k) for x in range(-k, k)) if p]


def gap(a, b):
    return max(a[0] - b[2], b[0] - a[2], a[1] - b[3], b[1] - a[3]) - 1


class Structures(unittest.TestCase):
    def test_every_biome_has_eight(self):
        from game.biomes import BIOMES
        self.assertEqual(len(STRUCTS), 52)
        for b, rows in STRUCTS.items():
            self.assertIn(b, BIOMES)
            self.assertEqual(len({r[0] for r in rows}), 8, b)

    def test_spacing_random_and_apart(self):
        w = Game(seed=1, mode="infinite", name="S").surface
        ps = plans(w, "struct", 320)
        side = 2 * (320 // S.CELL) * S.CELL
        self.assertTrue(44 <= math.sqrt(side * side / len(ps)) <= 58, len(ps))
        big = [p for n in ("temple", "giant", "water") for p in plans(w, n, 460)]
        boxes = [p["bbox"] for p in ps]
        for i, a in enumerate(boxes):
            for b in boxes[i + 1:] + [q["bbox"] for q in big]:
                self.assertGreaterEqual(gap(a, b), S.GAP)
        # ızgara değil: en yakın komşu uzaklıkları birbirinden çok farklı
        c = [p["c"] for p in ps]
        near = [min(math.dist(a, b) for b in c if b is not a) for a in c]
        self.assertGreater(max(near) - min(near), 15)

    def test_density_setting(self):
        n = {}
        for k in ("low", "normal", "high"):
            g = Game(seed=5, mode="infinite", name="S", options={"structures": k})
            n[k] = len(plans(g.surface, "struct", 260))
        self.assertLess(n["low"] * 1.4, n["normal"])
        self.assertGreater(n["high"], n["normal"])

    def test_same_world_in_any_order(self):
        def kinds(order):
            w = Game(seed=77, mode="infinite", name="S").surface
            for c in order:
                w.load_chunk(*c)
            return {(o["tx"], o["ty"]): o["kind"] for o in w.objects.values()}
        cs = [(x, y) for x in range(-5, 5) for y in range(-5, 5)]
        mix = list(cs)
        random.Random(3).shuffle(mix)
        self.assertEqual(kinds(cs), kinds(mix))


class Temples(unittest.TestCase):
    def test_eight_kinds_and_treasures(self):
        self.assertEqual(len(T.THEMES), 8)
        self.assertEqual(len({v[1] for v in T.THEMES.values()}), 8)              # her tapınağın bulmacası ayrı
        self.assertEqual(len(T.GIANTS), 7)
        self.assertEqual(len(U.UNIQ), 20)
        for k in list(U.UNIQ) + ["temple_key", "trap_kit"]:
            self.assertIn(k, ITEMS)

    def test_weapon_in_hand_still_opens(self):
        g = Game(seed=11, mode="infinite", name="S")
        g.animals.animals = []
        x, y = int(g.player.x // TILE), int(g.player.y // TILE)
        if g.world.obj_at(x, y + 1):
            g.world.remove_object(g.world.obj_at(x, y + 1))
        g.world.place("chest", x, y + 1)
        g.inventory.add("spear", 1)
        g.hotbar_index = next(i for i, v in enumerate(g.inventory.slots) if v and v[0] == "spear")
        g.player.x, g.player.y = (x + 0.5) * TILE, (y + 0.5) * TILE
        g.player.facing, g.player.action_cd = (0, 1), 0
        self.assertEqual(g.context_action(), "interact")
        g.interact()
        self.assertIsNotNone(g.open_chest)


class Persona(unittest.TestCase):
    def test_lists(self):
        self.assertEqual(len(persona.NEW_TRAITS), 20)                 # 5 eski kişilikle 25
        self.assertEqual(len(persona.START), 16)


def bot(g, a, m):
    """Seferi gerçek eylem düğmesiyle oynar."""
    def near(c, dy):
        g.player.x, g.player.y = (c[0] + 0.5) * TILE, (c[1] + dy + 0.5) * TILE
        g.world.ensure_chunks(g.player.x, g.player.y, 2, 3, budget=99)
        X.second(g)
        for z in X.tagged(g, "guard"):
            z.alive = False

    def press(o, n=9):
        for _ in range(n):
            if o["id"] not in g.world.objects or o["data"].get("on"):
                return
            for dx, dy in ((0, -1), (1, 0), (-1, 0), (0, 1)):
                if not g.world.tile_blocked(o["tx"] + dx, o["ty"] + dy):
                    g.player.x, g.player.y = (o["tx"] + dx + 0.5) * TILE, (o["ty"] + dy + 0.5) * TILE
                    g.player.facing = (-dx, -dy)
                    break
            g.animals.animals = [z for z in g.animals.animals if getattr(z, "sf", None)]
            g.player.action_cd, g.health.stamina = 0, 100
            g.interact()

    def objs(k, sid):
        return [o for o in list(g.world.objects.values()) if o["kind"] == "s42_" + k and o["data"].get("sid") == sid]
    names = {"mark": ("sfmark",), "trace": ("sftrace",), "dig": ("sfdig",), "surv": ("sfsurv",), "book": ("sfbook",),
             "relic": ("sfseal", "sfrelic")}
    for _ in range(40):
        if g.sefer["act"] is not a:
            break
        q = X.step_now(a)
        if q["k"] in names:
            for sid in q["s"]:
                near(m.sites[sid]["c"], -6)
                for k in names[q["k"]]:
                    for o in objs(k, sid):
                        press(o)
        elif q["k"] == "item":
            g.inventory.add(q["i"], q["n"])
            X.second(g)
        elif q["k"] == "hunt":
            near(m.sites["d0"]["c"], -6)
            for z in X.tagged(g, "hunt"):
                g.animals.hit(z, 1e5)
        elif q["k"] == "hold":
            near(m.sites["f0"]["c"], -3)
            if a["state"] != "hold":
                press(objs("sfflag", "f0")[0], 1)
            for _i in range(4):
                X.second(g)
            for z in X.tagged(g, "wave"):
                g.animals.hit(z, 1e5)
        elif q["k"] == "boss":
            near(m.sites["l0"]["c"], -3)
            press(objs("sflair", "l0")[0], 1)
            b = g.bosses[0]
            b.alive = False
            g.boss_defeated(b)
            g.bosses = []
        else:
            near(m.spawn, 0)
            post = next(o for o in g.world.objects.values() if o["kind"] == "s42_sfpost")
            g.player.x, g.player.y = (post["tx"] + 0.5) * TILE, (post["ty"] - 1 + 0.5) * TILE
            g.sefer_do("home")


class Sefer(unittest.TestCase):
    def setUp(self):
        self.g = Game(seed=17, mode="sefer", name="S")
        self.g.sefer["open"] = list(D.REGIONS)

    def go(self, t, b, d, seed=3):
        g = self.g
        g.sefer["board"] = [X.make_offer(g, "t", t, b, d, random.Random(seed))]
        g.inventory.slots[:] = [None] * g.inventory.size
        g.give({"bandage": 10, "camp_kit": 1})
        g.player.x, g.player.y = 16, -80
        g.player.max_health = g.player.health = 1e6
        self.assertEqual(g.sefer_do("start", "t"), "")
        return g.sefer["act"], X.region(g)

    def test_all_seven_types(self):
        for t, b in (("kesif", "green_forest"), ("kaynak", "root_cave"), ("arkeo", "desert"), ("kurtar", "swamp"),
                     ("av", "savanna"), ("savun", "autumn_forest"), ("boss", "crystal_caverns")):
            with self.subTest(t=t):
                a, m = self.go(t, b, "normal")
                self.assertTrue(X.in_region(self.g))
                bot(self.g, a, m)
                self.assertIsNone(self.g.sefer["act"], a["steps"])
                self.assertTrue(self.g.sefer["last"]["ok"])
                self.assertTrue(X.in_hub(self.g))
        self.assertIn("yedi", self.g.sefer["ach"])

    def test_plants_grow_where_asked(self):
        for b, (kind, item) in D.PLANTS.items():
            rec = M.record(1, 9, b, D.REGIONS[b][0], [["v0", "vein", {"o": kind, "pl": 1, "k": 5, "nm": ITEMS[item]["name"]}]])
            M.set_record(self.g.surface, rec)
            lay = D.REGIONS[b][0]
            w = self.g.get_layer(lay) if lay else self.g.surface
            M.forget(w)
            p = M.region(w).sites["v0"]
            self.assertEqual(sum(v[0] == kind for v in p["obj"].values()), 5, b)

    def test_death_takes_share_and_ends(self):
        a, _m = self.go("kesif", "green_forest", "zor")
        g = self.g
        g.give({"iron_ore": 10})
        g.player.health, g.player.invuln = 0, 0
        g._die()
        g.respawn()
        self.assertIsNone(g.sefer["act"])
        self.assertFalse(g.sefer["last"]["ok"])
        self.assertEqual(g.inventory.count("iron_ore"), 5)
        self.assertEqual(g.inventory.count("bandage"), 10)                      # yanında götürdükleri kaybolmaz
        self.assertTrue(X.in_hub(g))

    def test_every_way_to_fail(self):
        """Süre dolması, sancağın düşmesi, kampı bırakma, eserin kaybolması; kamp kurup toplama."""
        g = self.g
        a, _m = self.go("kesif", "green_forest", "normal")
        self.assertTrue(g.deploy_camp())
        self.assertFalse(g.deploy_camp())
        fl = next(o for o in g.world.objects.values() if o["kind"] == "camp_flag")
        g.pack_camp(fl)
        self.assertFalse(any(o["kind"] == "s42_sfkasa" for o in g.world.objects.values()))
        a["limit"], a["t"] = 100.0, 200.0
        X.second(g)
        self.assertFalse(g.sefer["last"]["ok"])
        for way in ("sancak", "uzak"):
            a, m = self.go("savun", "autumn_forest", "normal")
            c = m.sites["f0"]["c"]
            g.player.x, g.player.y = (c[0] + 0.5) * TILE, (c[1] - 2.5) * TILE
            g.world.ensure_chunks(g.player.x, g.player.y, 2, 3, budget=99)
            a["state"] = "hold"
            if way == "sancak":
                a["flag"] = 0.5
                for _ in range(200):
                    if g.sefer["act"] is not a:
                        break
                    X.second(g)
                    for z in X.tagged(g, "wave"):
                        z.x, z.y = (c[0] + 0.5) * TILE, (c[1] + 0.5) * TILE
            else:
                x, y = next((x, y) for x in range(m.c[0] - m.r, m.c[0] + m.r) for y in range(m.c[1] - m.r, m.c[1] + m.r)
                            if m.dist(x, y) < m.r - 2 and math.hypot(x - c[0], y - c[1]) > 42)
                g.player.x, g.player.y = (x + 0.5) * TILE, (y + 0.5) * TILE
                for _ in range(40):
                    X.second(g)
            self.assertIsNone(g.sefer["act"], way)
            self.assertFalse(g.sefer["last"]["ok"])
        a, _m = self.go("arkeo", "desert", "normal")
        for q in a["steps"]:
            if q["k"] != "back":
                q["p"] = q["n"]
        for _ in range(8):
            X.second(g)
        self.assertIsNone(g.sefer["act"])
        self.assertFalse(g.sefer["last"]["ok"])

    def test_save_in_the_middle(self):
        a, _m = self.go("arkeo", "root_cave", "kolay")
        g2 = Game.from_save(json.loads(json.dumps(self.g.to_save())))
        self.assertEqual(g2.sefer["act"]["b"], "root_cave")
        self.assertTrue(X.in_region(g2))
        self.assertEqual(g2.rules["enemy_hp"], self.g.rules["enemy_hp"])

    def test_reward_only_once(self):
        a, m = self.go("kesif", "meadow", "kolay")
        bot(self.g, a, m)
        n = self.g.inventory.count("silver_ingot")
        self.assertGreater(n, 0)
        self.g.sefer_do("home")                                                  # sefer yok: hiçbir şey vermez
        X.second(self.g)
        self.assertEqual(self.g.inventory.count("silver_ingot"), n)

    def test_other_modes_untouched(self):
        g = Game(seed=17, mode="infinite", name="S")
        self.assertIsNone(g.sefer)
        self.assertIsNone(Game.from_save(json.loads(json.dumps(g.to_save()))).sefer)



class Effects(unittest.TestCase):
    def test_every_piece_can_be_used_or_broken(self):
        """Her yapı parçasının işi (ara, su, dinlen, kutsa, harita, topla) ve kırılması hatasız çalışır."""
        from game.v1042 import sites as S
        from game.items import ITEMS
        g = Game(seed=5, mode="infinite")
        g.world.no_sites42 = True
        g.animals.animals = []
        w = g.world
        tx, ty = int(g.player.x // TILE) + 1, int(g.player.y // TILE)
        ok = 0
        for k in sorted(set(S.DOES) | set(S.BREAK)):
            if k in S.HANDLERS:
                continue
            for b in list(S.STRUCTS)[:: 1 if S.DOES.get(k) == "ara" and k == "tent" or k == "crate" else 17]:
                old = w.obj_at(tx, ty)
                if old is not None:
                    w.remove_object(old)
                hp = S.BREAK[k][0] if k in S.BREAK else 1
                o = {"id": "t:%d:%d" % (tx, ty), "kind": "s42_" + k, "tx": tx, "ty": ty, "hp": hp, "data": {"b": b}}
                w.objects[o["id"]] = o
                w.tile_obj[(tx, ty)] = o["id"]
                g.drops_seen = len(w.drops) if hasattr(w, "drops") else 0
                if k in S.BREAK:
                    for it, _n in list((S.BREAK[k][2] or {}).items()) + list(S.BREAK[k][3].items()):
                        self.assertIn(it, ITEMS, k)
                    for _ in range(60):
                        g.player.action_cd = 0
                        if g.site_touch(o):
                            break
                else:
                    g.player.action_cd = 0
                    r = g.site_touch(o)
                    if S.DOES[k] != "harita":
                        self.assertTrue(r, (k, b))
                        n = o["data"].get("used")
                        self.assertTrue(n is not None)
                        g.player.action_cd = 0
                        self.assertIsNone(g.site_touch(o), k)          # aynı gün ikinci kez kullanılamaz
                ok += 1
        self.assertGreater(ok, 150)


if __name__ == "__main__":
    unittest.main()
