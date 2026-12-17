"""v1.1.0 derin uyku ve uyku tulumu (kullanıcı kararları 2026-12-17)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("KIVY_NO_ARGS", "1")

from game import config as C
from game.game_state import Game
from game.save import write_save, read_save   # noqa: F401
from game.deep_sleep import BAG_ID, BAG_USES, bag_uses
from game.items import ITEMS
from game.equipment import RECIPE_BY_ID


def idle(g, secs, step=1.0):
    p = g.player
    p.moving, p.action_cd = False, 0.0
    t = 0.0
    while t < secs:
        g._update_survival(step)
        t += step


class Rates(unittest.TestCase):
    def test_day_is_24_minutes(self):
        self.assertEqual(C.DAY_LENGTH, 1440.0)

    def test_idle_bars_last_two_days(self):
        g = Game(seed=7)
        g.rules["hunger"] = g.rules["thirst"] = 1.0
        rate = C.HUNGER_DECAY * 2 * C.DAY_LENGTH
        self.assertAlmostEqual(rate, 100.0, places=3)
        self.assertAlmostEqual(C.THIRST_DECAY, C.HUNGER_DECAY)

    def test_moving_drains_faster(self):
        g = Game(seed=7)
        p = g.player
        p.hunger = p.thirst = 100.0
        p.moving = False
        g._update_survival(10.0)
        idle_loss = 100.0 - p.hunger
        p.hunger = 100.0
        p.moving = True
        g._update_survival(10.0)
        self.assertAlmostEqual(100.0 - p.hunger, idle_loss * C.ACTIVE_NEED_MULT, places=4)


class DeepSleep(unittest.TestCase):
    def setUp(self):
        self.g = Game(seed=11)
        self.p = self.g.player
        self.p.hunger = self.p.thirst = 100.0

    def test_enters_after_one_day_and_needs_stop(self):
        idle(self.g, C.DAY_LENGTH - 5)
        self.assertFalse(self.g.ds_on)
        idle(self.g, 10)
        self.assertTrue(self.g.ds_on)
        self.assertEqual(self.g.ds_free, 2)
        h, t = self.p.hunger, self.p.thirst
        idle(self.g, 3 * C.DAY_LENGTH, step=5.0)
        self.assertEqual((self.p.hunger, self.p.thirst), (h, t))
        self.assertGreater(self.p.health, 0)

    def test_move_wakes_and_timer_restarts(self):
        idle(self.g, C.DAY_LENGTH + 2)
        self.assertTrue(self.g.ds_on)
        self.p.moving = True
        self.g._update_survival(0.1)
        self.assertFalse(self.g.ds_on)
        self.assertEqual(self.g.ds_idle, 0.0)
        idle(self.g, C.DAY_LENGTH / 2)
        self.assertFalse(self.g.ds_on)                  # sayaç baştan başladı

    def test_attack_wakes(self):
        idle(self.g, C.DAY_LENGTH + 2)
        self.p.damage(5, "Kurt saldırısı")
        self.g._update_survival(0.1)
        self.assertFalse(self.g.ds_on)

    def test_three_free_then_none(self):
        for i in range(3):
            idle(self.g, C.DAY_LENGTH + 2)
            self.assertTrue(self.g.ds_on)
            self.g.wake_deep_sleep()
        self.assertEqual(self.g.ds_free, 0)
        idle(self.g, C.DAY_LENGTH + 2)
        self.assertFalse(self.g.ds_on)

    def test_sleeping_bag_gives_seven(self):
        g = self.g
        g.ds_free = 0
        self.assertEqual(ITEMS[BAG_ID]["cat"], "accessory")
        self.assertEqual(RECIPE_BY_ID["j_" + BAG_ID]["station"], "workbench")
        g.inventory.add(BAG_ID, 1)
        idx = [i for i, s in enumerate(g.inventory.slots) if s and s[0] == BAG_ID][0]
        self.assertTrue(g.equip(idx))
        self.assertEqual(g.equipment["accessory"][0], BAG_ID)
        for i in range(BAG_USES):
            idle(g, C.DAY_LENGTH + 2)
            self.assertTrue(g.ds_on, "kullanım %d" % (i + 1))
            g.wake_deep_sleep()
            if i < BAG_USES - 1:
                self.assertEqual(bag_uses(g.equipment["accessory"]), BAG_USES - i - 1)
        self.assertIsNone(g.equipment["accessory"])     # tulum bitti, yeniden üretilmeli
        idle(g, C.DAY_LENGTH + 2)
        self.assertFalse(g.ds_on)

    def test_save_roundtrip(self):
        idle(self.g, C.DAY_LENGTH + 2)
        d = self.g.v050_dump()["deep_sleep"]
        g2 = Game(seed=11)
        g2._init_deep_sleep(d)
        self.assertEqual((g2.ds_free, g2.ds_on), (2, True))

    def test_old_save_defaults(self):
        g2 = Game(seed=3)
        g2._init_deep_sleep(None)
        self.assertEqual((g2.ds_free, g2.ds_on, g2.ds_idle), (3, False, 0.0))


if __name__ == "__main__":
    unittest.main()
