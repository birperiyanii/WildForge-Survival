"""1.0.0.4.2.0: yeni eşya, bulmaca, tuzak, kişilik ve ayarların HER BİRİ gerçekten çalıştırılır (yalnız listelenmez)."""
import json
import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from game import biomes as B  # noqa: E402
from game.config import TILE  # noqa: E402
from game.entities import Animal  # noqa: E402
from game.game_state import Game  # noqa: E402
from game.items import ITEMS  # noqa: E402
from game.v1042 import mechanics as M, persona, sites as S, temples as T, uniq as U  # noqa: E402


def mk(seed=5, **kw):
    g = Game(seed=seed, mode="infinite", name="S", **kw)
    g.animals.animals = []
    g.player.invuln = 0
    return g


def go(g, x, y, face=(0, -1)):
    p = g.player
    p.x, p.y = (x + 0.5) * TILE, (y + 0.5) * TILE
    p.facing, p.action_cd, p.health = (float(face[0]), float(face[1])), 0.0, 100.0
    g.dead = False
    g.world.ensure_chunks(p.x, p.y, 2, 3, budget=99)


def hold(g, iid):
    g.inventory.slots[0] = [iid, 1] + ([ITEMS[iid]["durability"]] if ITEMS[iid].get("durability") else [])
    g.hotbar_index = 0
    g.player.action_cd = 0.0


def flat(g, r=9, tile=None):
    """Oyuncunun çevresi: engelsiz düz zemin."""
    tx, ty = int(g.player.x // TILE), int(g.player.y // TILE)
    for x in range(tx - r, tx + r + 1):
        for y in range(ty - r, ty + r + 1):
            o = g.world.obj_at(x, y)
            if o is not None:
                g.world.remove_object(o)
            g.world.set_tile(x, y, B.GRASS if tile is None else tile)
    return tx, ty


def temples():
    """Her bulmaca türünden bir tapınak: {bulmaca: (oyun, plan)}."""
    out = {}
    for seed in range(1, 60):
        if len(out) == 8:
            break
        g = mk(seed)
        for cy in range(-2, 3):
            for cx in range(-2, 3):
                p = S.plan(g.world, "temple", cx, cy)
                if p and p["puz"] not in out:
                    out[p["puz"]] = (g, p)
    return out


class Puzzles(unittest.TestCase):
    def solve(self, g, p):
        k, w = p["puz"], g.world
        go(g, p["c"][0], p["c"][1])
        for gx in ("glyphstone",):
            for _c, o in M.pieces(g, p, gx):
                g.player.action_cd = 0
                self.assertTrue(g.site_touch(o), k)

        def plates():
            return M.pieces(g, p, "plate")
        if k == "order":
            for i in p["seq"]:
                c = next(c for c, o in plates() if o["data"]["g"] == i)
                M.step(g, *c)
        elif k == "stars":
            for c, o in plates():
                if p["pat"][o["data"]["n"]]:
                    M.step(g, *c)
        elif k == "path":
            bad = next(c for c, o in plates() if not o["data"].get("ok"))
            M.step(g, *bad)
            for c, o in sorted(plates(), key=lambda q: q[0][1]):
                if o["data"].get("ok"):
                    M.step(g, *c)
        elif k == "fire":
            for _c, o in M.pieces(g, p, "brazier"):
                g.site_touch(o)
        elif k == "bells":
            by = {o["data"]["n"]: o for _c, o in M.pieces(g, p, "bell")}
            g.site_touch(by[(p["tune"][0] + 1) % len(by)])
            for n in p["tune"]:
                g.site_touch(by[n])
        elif k == "lever":
            lv = [o for _c, o in sorted(M.pieces(g, p, "lever"), key=lambda q: q[1]["data"]["n"])]
            st = [1 if o["data"].get("on") else 0 for o in lv]
            for m in range(1 << len(lv)):
                q = list(st)
                for i in range(len(lv)):
                    if m >> i & 1:
                        for j in (i - 1, i, i + 1):
                            if 0 <= j < len(q):
                                q[j] ^= 1
                if all(q):
                    break
            for i, o in enumerate(lv):
                if m >> i & 1:
                    g.site_touch(o)
        elif k == "mirror":
            mir = [o for _c, o in M.pieces(g, p, "mirror_d")]
            for n in range(4 ** len(mir)):
                if M.tst(g, p).get("solved"):
                    break
                for i, o in enumerate(mir):
                    if n % (4 ** i) == 0:
                        g.site_touch(o)
        elif k == "push":
            goal = [c for c, v in p["obj"].items() if v[0] == "plate"]
            s = M.stones(g, p)[0]
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                go(g, s["tx"] - dx, s["ty"] - dy, (dx, dy))
                g.site_touch(s)
            rst = next(o for _c, o in M.pieces(g, p, "lever") if o["data"].get("reset"))
            g.site_touch(rst)
            for c in goal[:-1]:
                M._move_stone(g, next(q for q in M.stones(g, p) if (q["tx"], q["ty"]) not in goal), *c)
            s = next(q for q in M.stones(g, p) if (q["tx"], q["ty"]) not in goal)
            x, y = goal[-1]
            d = next(d for d in ((1, 0), (-1, 0), (0, 1), (0, -1)) if (x - d[0], y - d[1]) in p["rooms"]
                     and (x - 2 * d[0], y - 2 * d[1]) in p["rooms"])
            q = w.obj_at(x - d[0], y - d[1])
            if q is not None and q["id"] != s["id"]:
                w.remove_object(q)
            if (s["tx"], s["ty"]) != (x - d[0], y - d[1]):
                M._move_stone(g, s, x - d[0], y - d[1])
            s = w.obj_at(x - d[0], y - d[1])
            go(g, x - 2 * d[0], y - 2 * d[1], d)
            g.site_touch(s)

    def test_all_eight(self):
        ts = temples()
        self.assertEqual(len(ts), 8, sorted(ts))
        for k, (g, p) in sorted(ts.items()):
            with self.subTest(k):
                g.rules["hostile"] = True
                go(g, p["c"][0], p["c"][1])
                for _c, o in M.pieces(g, p, "tdoor", "tdoor_lock"):
                    self.assertIsNone(g.site_touch(o))
                self.solve(g, p)
                self.assertTrue(M.tst(g, p).get("solved"), k)
                self.assertFalse(M.pieces(g, p, "tdoor"))
                for _c, o in M.pieces(g, p, "glyphstone", "lever", "brazier", "bell", "mirror_d"):
                    g.site_touch(o)                                        # çözülmüşken de hatasız
                # muhafız: salona girince uyanır, yenilince anahtar düşer
                hall = next(c for c, v in p["rooms"].items() if v == (p["hall"],) and not g.world.tile_blocked(*c))
                go(g, *hall)
                M.second(g)
                a = next(q for q in g.animals.animals if q.kind == "tguard")
                for _ in range(40):
                    g.player.health = 100
                    g.update(0.05)
                a.alive = False
                M.second(g)
                self.assertTrue(any(d["item"] == "temple_key" for d in g.world.drops))
                g2 = Game.from_save(json.loads(json.dumps(g.to_save())))
                self.assertTrue(M.tst(g2, p).get("solved"))
                g.inventory.slots[5] = ["temple_key", 1]
                for _c, o in M.pieces(g, p, "tdoor_lock"):
                    self.assertTrue(g.site_touch(o))
                for _c, o in M.pieces(g, p, "goldchest"):
                    self.assertTrue(g.site_touch(o))
                    self.assertIsNone(g.site_touch(o))
                self.assertTrue(any(d["item"] in U.UNIQ for d in g.world.drops) or
                                any(g.inventory.count(i) for i in U.UNIQ), k)
                for _c, o in M.pieces(g, p, "wall_fake"):
                    for _ in range(3):
                        g.site_touch(o)
                for c, v in p["obj"].items():
                    if v[0] in ("vent", "spikes"):
                        M.step(g, *c)


class Traps(unittest.TestCase):
    def test_every_trap_with_and_without_kit(self):
        for depth_trap in M.TRAP_NAMES:
            for kit in (0, 1, 2):
                g = mk(7)
                tx, ty = flat(g)
                o = g.world.place("s42_tchest", tx + 1, ty)
                o["data"].update(tr=depth_trap, b="green_forest")
                if kit:
                    g.inventory.slots[3] = ["trap_kit", 1, 8]
                if kit == 2:
                    hold(g, "prism_eye")
                self.assertTrue(g.site_touch(o))
                self.assertTrue(g.site_touch(o))                          # sandığın içi açılır
                self.assertTrue(any(o["data"]["items"]))
                for _ in range(20):
                    g.update(0.05)
                if not kit and depth_trap == "sleep":
                    self.assertLess(g.health.stamina, 40)
                if not kit and depth_trap == "alarm":
                    self.assertTrue(any(a.angry > 0 for a in g.animals.animals))

    def test_fake_wall(self):
        g = mk(7)
        tx, ty = flat(g)
        o = g.world.place("s42_wall_fake", tx + 1, ty)
        for _ in range(3):
            self.assertTrue(g.site_touch(o))
        self.assertIsNone(g.world.obj_at(tx + 1, ty))


class Uniques(unittest.TestCase):
    def setup_for(self, g, k):
        tx, ty = flat(g)
        p, w = g.player, g.world
        p.facing = (1.0, 0.0)
        g.time = 0.45
        g.rain42 = [9e9, 0.0]
        if k in ("root_seed", "frost_spike"):
            for x in range(tx + 1, tx + 8):
                for y in range(ty - 3, ty + 4):
                    w.set_tile(x, y, B.WATER)
        elif k == "sun_mirror":
            f = w.place("campfire", tx + 3, ty)
            f["state"] = "out"
            w.spawn_drop(["raw_meat", 1], p.x + 64, p.y)
            g.animals.animals.append(Animal("ruin_sentinel", p.x + 80, p.y, g.rng))
        elif k == "ember_heart":
            for i, q in enumerate(U.SMELT):
                g.inventory.slots[3 + i] = [q, 6]
        elif k == "tide_bell":
            w.spawn_drop(["stone", 2], p.x + 200, p.y)
        elif k == "spore_pouch":
            g.animals.animals.append(Animal("ruin_sentinel", p.x + 60, p.y, g.rng))
        elif k == "mountain_hammer":
            w.place("rock", tx + 2, ty)
        elif k == "hollow_whistle":
            a = Animal("cow", p.x + 200, p.y, g.rng)
            a.pet = {"name": "Sarı", "mode": "follow"}
            g.animals.animals.append(a)
        elif k == "root_rope":
            g.change_depth(1, tx, ty)
        elif k == "bone_flute":
            a = Animal("cow", p.x + 60, p.y, g.rng)
            a.angry = 5.0
            g.animals.animals.append(a)
        elif k == "pearl_flask":
            p.thirst = 40.0

    def test_every_active_item(self):
        self.assertEqual(set(U.FN), {k for k, v in U.UNIQ.items() if v[2] != 0})
        for k in U.FN:
            with self.subTest(k):
                g = mk(1)
                hold(g, k)
                self.setup_for(g, k)
                hold(g, k)
                self.assertTrue(U.FN[k](g), k)
                g = mk(1)
                self.setup_for(g, k)
                hold(g, k)
                g.use_selected()
                g.player.action_cd = 0
                g.use_selected()                                            # bekleme / günlük hak
                g.player.action_cd = 0
                g.use_slot(0)
                for _ in range(30):
                    g.update(0.05)
                g2 = Game.from_save(json.loads(json.dumps(g.to_save())))
                self.assertEqual(U.u42(g2), U.u42(g))
                for q in g.__dict__.get("tmp42", []):
                    q[5] = 0.0
                g.rain42 = [g.play_time + 99, 0.8]
                g._v050_second()
                self.assertFalse(g.__dict__.get("tmp42"))

    def test_every_item_when_it_cannot_work(self):
        g = mk(1)
        tx, ty = flat(g)
        g.time = 0.0
        for depth in (0, 1):
            if depth:
                g.change_depth(1, tx, ty)
            for k in U.UNIQ:
                g.u42 = None
                g.player.health = 100.0
                hold(g, k)
                g.use_selected()
                for _ in range(8):
                    g.update(0.05)

    def test_passive(self):
        g = mk(1)
        flat(g)
        hold(g, "cap_parasol")
        g.health.wet = 80.0
        g._fall(6)
        g._v050_second()
        self.assertLess(g.health.wet, 80.0)
        hold(g, "ice_lantern")
        a = Animal("ruin_sentinel", g.player.x + 40, g.player.y, g.rng)
        g.animals.animals.append(a)
        self.assertGreaterEqual(g.stat("res_heat"), 0.8)
        g._v050_second()
        hold(g, "simple_rod")
        g.inventory.slots[4] = ["coral_lure", 1]
        tx, ty = int(g.player.x // TILE), int(g.player.y // TILE)
        for i in range(1, 6):
            for j in range(-3, 4):
                g.world.set_tile(tx + i, ty + j, B.WATER)
        g.player.facing = (1.0, 0.0)
        g.start_fishing()
        for _ in range(400):
            g.update(0.05)
            if not g.fishing:
                break


class Dives(unittest.TestCase):
    def test_all_five(self):
        from game.v1042 import dive as D
        seen = set()
        for seed in range(1, 40):
            if len(seen) == 5:
                break
            g = mk(seed)
            for cy in range(-3, 4):
                for cx in range(-3, 4):
                    p = S.plan(g.world, "water", cx, cy)
                    if not p or p["spot"] in seen:
                        continue
                    seen.add(p["spot"])
                    go(g, *p["c"])
                    for c, o in M.pieces(g, p, "sunkchest", "clam", "wreckship", "anchor", "statue", "shell", "star"):
                        go(g, c[0], c[1] - 1)
                        g.player.breath = 0.0
                        self.assertIsNone(g.site_touch(o))
                        g.player.breath, g.player.action_cd = 100.0, 0
                        self.assertTrue(g.site_touch(o), (p["spot"], o["kind"]))
                        self.assertIsNone(g.site_touch(o))
        self.assertEqual(seen, set(D.SPOTS))


def life(g):
    """Kısa bir gün: ağaç, kaya, bitki, av, evcilleştirme, yemek, balık, ekim, inşa, üretim, gece."""
    tx, ty = flat(g)
    w, p = g.world, g.player
    p.facing = (1.0, 0.0)
    for i, (it, n) in enumerate((("steel_axe" if "steel_axe" in ITEMS else "axe", 1), ("pickaxe", 1), ("fishing_rod", 1), ("wood", 40),
                                 ("stone", 40), ("bread", 5), ("hoe", 1), ("wheat_seeds" if "wheat_seeds" in ITEMS else "seed_wheat", 5),
                                 ("wheat", 9), ("fiber", 30))):
        if it in ITEMS:
            g.inventory.slots[i] = [it, n] + ([ITEMS[it]["durability"]] if ITEMS[it].get("durability") else [])
    for kind, slot in (("oak", 0), ("tree", 0), ("rock", 1), ("iron_ore", 1), ("bush", 1), ("berry_bush", 1), ("tall_grass", 1)):
        try:
            o = w.place(kind, tx + 1, ty)
        except KeyError:
            continue
        g.hotbar_index = slot
        for _ in range(30):
            p.action_cd = 0
            g.interact()
            if w.obj_at(tx + 1, ty) is not o:
                break
        o = w.obj_at(tx + 1, ty)
        if o is not None:
            w.remove_object(o)
    a = Animal("cow", p.x + 40, p.y, g.rng)
    g.animals.animals.append(a)
    g.feed_animal(a, 8)
    a.alive = False
    g._loot_animal(a)
    p.hunger, p.thirst, p.health = 50.0, 50.0, 50.0
    g.eat(5)
    g.would_use_now("bread")
    g.player_status("bleed", 1.0, 1.0, 2.0)
    g.sleep_cold("bed")
    g._fall(3)
    for rid in list(g.recipe_by_id)[::25]:
        g.craft_status(rid)
        g.craft_time(g.recipe_by_id[rid])
    f = w.place("farmland", tx, ty + 1) if "farmland" in __import__("game.world", fromlist=["x"]).OBJ_SPECS else None
    if f is not None:
        sd = next((k for k, v in ITEMS.items() if v.get("seed")), None)
        g.inventory.slots[7] = [sd, 5]
        g.plant(f, sd)
    for i in range(1, 6):
        for j in range(-3, 4):
            w.set_tile(tx + i, ty + j, B.WATER)
    g.hotbar_index = 2
    g.start_fishing()
    for _ in range(20):
        g.update(0.05)
    g.fishing = None
    p.x += TILE * 3
    for _ in range(10):
        g.update(0.05, 1.0, 0.0)
    g.weather_id(), g.fog_level(), g.view_darkness(), g.move_bonus()
    g.time = 0.95
    b = Animal("ruin_sentinel", p.x + 120, p.y, g.rng)
    g.animals.animals.append(b)
    g.animals._weights("green_forest", False)
    g.animals._wild_breeding()
    for _ in range(40):
        p.health = 100.0
        g.update(0.05, 0.3, 0.2)
    p.x, p.y = (tx + 0.5) * TILE, (ty + 3.5) * TILE
    g.change_depth(1, tx, ty)
    for _ in range(30):
        p.health = 100.0
        g.update(0.05, 0.3, 0.2)


class Persona(unittest.TestCase):
    def test_builder_keeps_material(self):
        g = mk(5)
        g.look["trait"] = "builder"
        flat(g)
        g.player.facing = (1.0, 0.0)
        g.inventory.slots[1:4] = [["wood", 50], ["stone", 50], ["fiber", 50]]
        g.rng.random = lambda: 0.0                                       # "malzeme cebinde kalır" kesin çıksın
        g.build_open() if hasattr(g, "build_open") else None
        if not g.build:
            g.build = {"piece": "wood_floor", "rot": 0, "cursor": None, "remove": False}
        n = g.inventory.count("wood")
        self.assertTrue(g.build_confirm())
        self.assertEqual(g.inventory.count("wood"), n)

    def test_every_trait_lives_a_day(self):
        from game.character import TRAIT_ORDER
        self.assertEqual(len(TRAIT_ORDER), 25)
        for t in TRAIT_ORDER:
            with self.subTest(t):
                g = mk(5)
                g.look["trait"] = t
                life(g)

    def test_every_start_item_used(self):
        for s in persona.START:
            with self.subTest(s[0]):
                g = mk(5)
                g.look["start_item"] = s[0]
                self.assertTrue(g.give_start_item())
                self.assertFalse(g.give_start_item())
                flat(g)
                g.player.facing = (1.0, 0.0)
                for i in range(len(g.inventory.slots)):
                    if g.inventory.slots[i]:
                        g.hotbar_index = i
                        for _ in range(3):
                            g.player.action_cd = 0
                            if g.inventory.slots[i]:
                                g.use_selected()
                        g.update(0.05)
                tent = next((o for o in g.world.objects.values() if o["kind"] == "tent"), None)
                if s[0] == "tent_cloth":
                    self.assertIsNotNone(tent)
                    g._demolish(tent)
                    self.assertEqual(g.inventory.count("tent_cloth"), 0)
                json.dumps(g.to_save())


class Toggles(unittest.TestCase):
    def test_every_setting_off(self):
        from game.modes import rules_for
        keys = [k for k in rules_for("infinite") if k.startswith("t_")]
        self.assertGreaterEqual(len(keys), 15)
        for k in keys + ["hepsi"]:
            with self.subTest(k):
                g = mk(5)
                for q in keys:
                    if k in (q, "hepsi"):
                        g.rules[q] = False
                life(g)
                staff = next(i for i, v in ITEMS.items() if v.get("cast"))
                hold(g, staff)
                g.use_selected()
                hold(g, staff)
                g.interact()


if __name__ == "__main__":
    unittest.main()
