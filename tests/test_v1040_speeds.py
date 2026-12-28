"""1.0.0.4 canlı hızları: her türün hızı farklı, yavaşlar yürüyerek, hızlılar koşarak yakalanır."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from game import config as C  # noqa: E402
from game.entities import SPECS as _ALL, Animal  # noqa: E402
from game.game_state import Game  # noqa: E402
from game.v1040 import speeds as S  # noqa: E402

SPECS = {k: v for k, v in _ALL.items() if ":" not in k}        # mod canlıları hızını temel türden alır
WALK, RUN = C.PLAYER_SPEED, C.PLAYER_SPEED * 1.45


class Speeds(unittest.TestCase):
    def test_every_species_has_its_own_speed(self):
        # Tapınak Muhafızı doğada gezmez: hızı sabittir ki öteki türlerin hızı kaymasın
        self.assertEqual(set(SPECS), set(S.ORDER) | {"tguard"}, "yeni canlı speeds.py tablosuna eklenmeli")
        self.assertEqual(len(S.ORDER), len(set(S.ORDER)))
        runs = [SPECS[k]["run"] for k in SPECS]
        self.assertEqual(len(runs), len(set(runs)))

    def test_slow_by_walking_fast_by_running(self):
        for k in S.SLOW:
            self.assertLessEqual(SPECS[k]["run"], WALK * 0.88, k)
        self.assertLessEqual(SPECS["tguard"]["run"], WALK * 0.88)
        for k in S.FAST:
            self.assertGreater(SPECS[k]["run"], WALK, k)
            self.assertLessEqual(SPECS[k]["run"], RUN * 0.82, k)

    def test_no_predator_got_faster(self):
        for k, s in SPECS.items():
            if s["ai"] in ("predator", "defensive"):
                self.assertLessEqual(s["run"], s.get("run39", s["run"]) + 5, k)

    def test_real_chase(self):
        import math
        for kind, run in (("chicken", False), ("cow", False), ("frog", False), ("deer", True), ("rabbit", True),
                          ("horse", True), ("lizard", True)):
            g = Game(seed=5)
            g.animals.animals = []
            g.world.tile_at = lambda x, y: 3
            g.world.collides = lambda *a, **k: False
            g.player_collides = lambda *a: False
            g.terrain().disabled = True
            p = g.player
            a = Animal(kind, p.x + 220, p.y, g.rng)
            g.animals.eco_new(a)
            g.animals.animals.append(a)
            a.flee_timer = 30
            t = 0
            while t < 20 * 30:
                dx, dy = a.x - p.x, a.y - p.y
                d = math.hypot(dx, dy)
                if d < 44:
                    break
                g._run_req = run
                g._move_player(1 / 30.0, dx / d, dy / d)
                g.animals._step(a, 1 / 30.0)
                t += 1
            self.assertLess(t, 6 * 30, kind)


if __name__ == "__main__":
    unittest.main()
