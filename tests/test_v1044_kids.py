"""1.0.0.4.4 çocuk köylüler."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from game.game_state import Game                                            # noqa: E402
from game.v1044 import kids44 as K                                          # noqa: E402
from game.villages import village_at                                        # noqa: E402


def in_village(seed=12345, mode="infinite"):
    g = Game(seed=seed, mode=mode)
    v = min((v for x in range(-8, 9) for y in range(-8, 9) for v in [village_at(g.world, x, y)] if v),
            key=lambda v: abs(v["cx"]) + abs(v["cy"]))
    g.player.x, g.player.y = (v["cx"] + .5) * 32, (v["cy"] - 2.5) * 32
    return g, v


def run(g, sec, dt=1 / 20):
    for _ in range(int(sec / dt)):
        g.player.hp = 100
        g.update(dt)


class Kids(unittest.TestCase):
    def setUp(self):
        self.g, self.v = in_village()
        self.g.time = 0.42
        run(self.g, 1)

    def test_count_and_identity(self):
        ks = self.g.kids44
        self.assertIn(len(ks), (2, 3))
        self.assertEqual({k.d["female"] for k in ks}, {True, False})
        a = [(k.name, k.look, k.d["female"]) for k in ks]
        g2, _ = in_village()
        g2.time = 0.42
        run(g2, 1)
        self.assertEqual(a, [(k.name, k.look, k.d["female"]) for k in g2.kids44])

    def test_not_villagers(self):
        ids = {k.id for k in self.g.kids44}
        self.assertFalse(ids & set(self.g.npcs))
        self.assertFalse(ids & {n.id for n in self.g.active_npcs})

    def test_play_moves_and_changes(self):
        g, seen, far = self.g, set(), 0
        x0 = [(k.x, k.y) for k in g.kids44]
        for _ in range(40):
            run(g, 3)
            g.time = 0.42
            seen |= {q["mode"] for q in g._play44.values()}
            far = max(far, max(abs(k.x - a) + abs(k.y - b) for k, (a, b) in zip(g.kids44, x0)))
            for k in g.kids44:
                self.assertLess(abs(k.x // 32 - self.v["cx"]) + abs(k.y // 32 - self.v["cy"]), 40)
        self.assertGreaterEqual(len(seen), 2)
        self.assertGreater(far, 40)

    def test_night_home(self):
        self.g.time = 21 / 24
        for _ in range(30):
            run(self.g, 2)
            self.g.time = 21 / 24
        self.assertTrue(all(k.inside for k in self.g.kids44))

    def test_talk_no_window(self):
        g = self.g
        k = g.kids44[0]
        for n in g.active_npcs:
            n.inside = True
        k.inside = False
        g.player.x, g.player.y, g.player.facing, g.player.action_cd = k.x - 20, k.y, (1, 0), 0
        g.ui_request = None
        g.interact()
        self.assertTrue(k.bubble)
        self.assertIsNone(g.ui_request)

    def test_rows_roundtrip(self):
        g = self.g
        for k in g.kids44:
            k.inside = False
        r = K.rows(g, g.kids44[0].x, g.kids44[0].y, 9999, 9999)

        class C:
            is_client = True
        c = C()
        K.apply_rows(c, r)
        self.assertEqual([k.name for k in c.kids44], [k.name for k in g.kids44])
        for bad in (None, 5, [], [1], [[["x"]], [[1]]], {"a": 1}):
            K.apply_rows(c, bad)

    def test_every_biome_has_sheet(self):
        from ui.v1043_npcs import ROOT as A
        for f in os.listdir(A):
            self.assertTrue(os.path.exists(os.path.join(ROOT, "assets", "kids44", f)), f)


if __name__ == "__main__":
    unittest.main()
