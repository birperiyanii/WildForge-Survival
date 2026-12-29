"""1.0.0.4.3 yapı blokları: kırınca kendi bloğu gelir, takılı kazma/balta kırar, tarifler, Köşe Duvar, tapınak duvarları,
evcil hayvana dokununca pencere açılmaz (kullanıcı 29 Aralık)."""
import json
import unittest

from game import game_state as GS
from game.items import ITEMS
from game.recipes import RECIPES, STATIONS
from game.v1042 import mechanics as M, sites as S
from game.v1043 import ruins43 as R, walls43 as W43
from game.world import World
from tests.test_v1042_use import flat, go, hold, mk


def kit(g, key, iid):
    g.inventory.slots[20] = [iid, 1] + ([ITEMS[iid]["durability"]] if ITEMS[iid].get("durability") else [])
    return g.kit_put(20, key)


def hit(g, x, y, n=40):
    """(x, y) karosunun altından yukarı bakıp n kez vurur; nesne kalkınca durur."""
    go(g, x, y + 1)
    for i in range(n):
        if g.world.obj_at(x, y) is None:
            return i
        g.player.action_cd = 0
        g.interact()
    return n


def drops(g):
    return {d["item"] for d in g.world.drops} | {s[0] for s in g.inventory.slots if s}


class Recipes(unittest.TestCase):
    def test_every_block_has_recipe(self):
        by = {r["out"]: r for r in RECIPES if r["out"] in R.RB}
        self.assertEqual(set(by), set(R.RB))
        for it, r in by.items():
            self.assertTrue(all(k in ITEMS for k in r["needs"]), it)
            self.assertIn(r["station"], STATIONS)
            self.assertNotIn(it, r["needs"])
        r = by["rk_wall__green_forest"]
        self.assertEqual((r["needs"], r["n"], r["station"]), ({"stone": 4, "moss": 1}, 4, "stonecutter"))
        self.assertEqual(by["rk_wall__desert"]["needs"], {"sandstone": 4, "sand": 1})
        self.assertEqual(len({r["grp"] for r in by.values() if r.get("grp")} |
                             {r["out"] for r in by.values() if not r.get("grp")}), len(R._BYP))      # parça başına tek satır

    def test_no_material_gain(self):
        """Doğal parçayı kıran malzeme ve blok alır; oyuncunun koyduğu blok yalnız kendini verir."""
        g = mk(4)
        x, y = flat(g)
        g.world.place("rb_bone", x, y - 2)
        hold(g, "iron_pickaxe")
        hit(g, x, y - 2)
        self.assertEqual(sum(d["n"] if "n" in d else 1 for d in g.world.drops if d["item"] != "rb_bone"), 0)


class Breaking(unittest.TestCase):
    def test_equipped_pickaxe(self):
        g = mk(4)
        x, y = flat(g)
        for it in ("rk_wall__green_forest", "rk_low__desert", "rk_corner__swamp", "rb_pillar__desert", "rb_statue__desert", "rn_ancient_pillar"):
            g.world.place(it, x, y - 2)
            g.inventory.slots[0] = None
            self.assertEqual(hit(g, x, y - 2, 6), 6, it)            # alet yokken kırılmaz
            self.assertTrue(kit(g, "pickaxe", "iron_pickaxe") is not False)
            self.assertLess(hit(g, x, y - 2), 40, it)
            self.assertIn(it, drops(g), it)
            g.kit_take("pickaxe")
            g.inventory.slots[:] = [None] * len(g.inventory.slots)
            g.world.drops[:] = []

    def test_equipped_axe_for_player_wood(self):
        g = mk(4)
        x, y = flat(g)
        g.world.place("wood_wall", x, y - 2)
        g.inventory.slots[0] = None
        kit(g, "axe", "iron_axe")
        self.assertLess(hit(g, x, y - 2), 40)

    def test_used_things_are_not_broken_by_tap(self):
        """Sandık, kapı, istasyon: takılı aletle tek dokunuş kırmaz, kullanır."""
        g = mk(4)
        x, y = flat(g)
        kit(g, "pickaxe", "iron_pickaxe")
        kit(g, "axe", "iron_axe")
        g.inventory.slots[0] = None
        for k in ("chest", "wood_door", "workbench", "rb_well__desert"):
            g.world.place(k, x, y - 2)
            o = g.world.obj_at(x, y - 2)
            go(g, x, y - 1)
            for _ in range(8):
                g.player.action_cd = 0
                g.interact()
                g.ui_request = g.open_chest = None
            self.assertIs(g.world.obj_at(x, y - 2), o, k)
            g.world.remove_object(o)

    def test_corner_variants_and_save(self):
        g = mk(4)
        x, y = flat(g)
        seen = set()
        for r in range(len(W43.CORNERS)):
            g.world.place("wood_corner", x, y - 2, r)
            o = g.world.obj_at(x, y - 2)
            seen.add(o["data"]["v"])
            g.world.remove_object(o)
        self.assertEqual(len(seen), 17)
        g.world.place("rk_corner__desert", x, y - 2, 5)
        v = g.world.obj_at(x, y - 2)["data"]["v"]
        w = json.loads(json.dumps(g.to_save()))
        g2 = GS.Game.from_save(w)
        o = g2.world.obj_at(x, y - 2)
        self.assertEqual(o["data"]["v"], v)
        self.assertEqual(R.piece_item(o), "rk_corner__desert")


class Temple(unittest.TestCase):
    def test_wall_breaks_after_puzzle(self):
        g = p = None
        for seed in range(1, 40):
            g = mk(seed)
            p = next((q for cx in range(-2, 3) for cy in range(-2, 3) for q in [S.plan(g.world, "temple", cx, cy)] if q), None)
            if p:
                break
        go(g, *p["c"])
        gold = [c for c, v in p["obj"].items() if v[0] == "goldchest"]
        far = lambda c: min(max(abs(c[0] - a), abs(c[1] - b)) for a, b in gold)
        walls = [(c, o) for c, o in M.pieces(g, p, *{v[0] for v in p["obj"].values() if v[1].get("t") and v[0].endswith("wall")})]
        out = next(o for c, o in walls if far(c) > 7)
        vault = next(o for c, o in walls if far(c) <= 4)
        hold(g, "diamond_pickaxe" if "diamond_pickaxe" in ITEMS else "iron_pickaxe")

        def strike(o):
            for _ in range(60):
                g.player.action_cd = 0
                g.site_touch(o)
                if o["id"] not in g.world.objects:
                    return True
            return False
        self.assertFalse(strike(out))
        M.solved(g, p)
        self.assertTrue(strike(out))
        self.assertFalse(strike(vault))                              # hazine odası: Muhafız'ın anahtarı da gerekli
        for _c, o in M.pieces(g, p, "tdoor_lock"):
            g.world.remove_object(o)
        self.assertTrue(strike(vault))


class Pets(unittest.TestCase):
    def test_touch_does_not_open_window(self):
        from game.entities import Animal
        g = mk(4)
        x, y = flat(g)
        go(g, x, y)
        a = Animal("wolf", g.player.x, g.player.y - 20, g.rng)
        g.animals.eco_new(a)
        if a not in g.animals.animals:
            g.animals.animals.append(a)
        self.assertIsNotNone(a)
        g.make_pet(a)
        g.inventory.slots[0] = None
        g.world.place("chest", x, y - 1)
        a.x, a.y = g.player.x, g.player.y - 10
        g.player.action_cd = 0
        g.ui_request = None
        g.interact()
        self.assertIsNone(g.ui_request)
        self.assertIsNotNone(g.open_chest)                           # tuş arkadaki sandığa çalışır
        self.assertGreater(a.hp, 0)


if __name__ == "__main__":
    unittest.main()
