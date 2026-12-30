"""1.0.0.4.3 Kolay Yolculuk modu."""
import unittest
from collections import Counter

from game.game_state import Game
from game.modes import MODE_ORDER, MODES
from game.v1043 import easy43 as E


class EasyMode(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.g = Game(seed=777, mode="easy")

    def test_listed_first(self):
        self.assertEqual(MODE_ORDER[0], "easy")
        self.assertEqual(MODES["easy"]["name"], "Kolay Yolculuk")

    def test_surface(self):
        w = self.g.world
        seen = {w.biome_at(x, y) for x in range(-1500, 1500, 53) for y in range(-1500, 1500, 53)}
        land = {b for b in seen if b and "sea" not in b and "ocean" not in b and b not in ("beach", "lake", "river", "shore")}
        self.assertTrue(set(E.BIOMES6) >= land, land - set(E.BIOMES6))
        self.assertGreaterEqual(len(land), 5)

    def test_mines(self):
        from game.underground import CaveLayer
        for d in range(1, 6):
            la = CaveLayer(self.g.seed, d, self.g.world)
            b, k = set(), Counter()
            for cx in range(-9, 9, 3):
                for cy in range(-9, 9, 3):
                    la.load_chunk(cx * 3, cy * 3)
                    b.add(la.biome_at(cx * 48, cy * 48))
            k.update(o["kind"] for o in la.objects.values())
            self.assertTrue(b <= set(E.CAVES[d]), (d, b))
            ores = {x[4:].replace("_big", "") for x in k if x.startswith("ore_")}
            bad = [o for o in ores if not any(o.startswith(q.replace("_ore", "")) for q in E.ORES6)]
            self.assertEqual(bad, [], d)

    def test_recipes(self):
        ban, _r, _i = E.forbidden()
        st = set()
        for r in self.g.recipes:
            st.add(r["station"])
            self.assertNotIn(r["out"], ban, r["id"])
            for n in r["needs"]:
                self.assertNotIn(n, ban, r["id"])
        self.assertTrue(st - {None, "campfire"} <= set(E.STATIONS6), st)
        self.assertGreater(len(self.g.recipes), 1500)

    def test_other_worlds_unchanged(self):
        n = Game(seed=5, mode="infinite")
        self.assertGreater(len(n.recipes), len(self.g.recipes))
        self.assertIn("arcane_desk", {r["station"] for r in n.recipes})

    def test_death(self):
        g = Game(seed=9, mode="easy")
        g.inventory.add("iron_ingot", 7)
        g.player.last_damage = "Susuzluk"
        g.player.health = 0
        g._die()
        self.assertEqual(g.options["deaths"], 1)
        self.assertFalse(g.game_over)
        self.assertIn("su", g.death_tip.lower())
        self.assertEqual(g.inventory.count("iron_ingot"), 7)
        g.respawn()
        self.assertGreater(g.player.health, 0)

    def test_rules(self):
        r = self.g.rules
        self.assertTrue(r["keep_inventory"])
        self.assertEqual(r["enemy_hp"], 0.5)
        self.assertEqual(r["temp_mult"], 0)

    def test_save_load(self):
        g = Game(seed=31, mode="easy")
        g.options["deaths"] = 3
        a = [g.world.biome_at(x, 200) for x in range(-900, 900, 60)]
        h = Game.from_save(g.to_save())
        self.assertEqual(h.mode, "easy")
        self.assertEqual(h.options["deaths"], 3)
        self.assertEqual(a, [h.world.biome_at(x, 200) for x in range(-900, 900, 60)])
        self.assertEqual(len(h.recipes), len(g.recipes))
        self.assertTrue(E.is_easy(h))


if __name__ == "__main__":
    unittest.main()
