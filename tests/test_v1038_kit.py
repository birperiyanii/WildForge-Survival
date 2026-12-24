"""v1.0.0.3.8 Alet ve İhtiyaç yuvaları: uygunluk, kendiliğinden alet, kendiliğinden yeme/içme, sayım, kayıt."""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from game.game_state import Game                 # noqa: E402
from game.config import TILE                     # noqa: E402
from game import v1038_kit as K                  # noqa: E402
from game.equipment import EQUIP_SLOTS           # noqa: E402


def mk():
    g = Game(seed=9)
    for _ in range(3):
        g.update(0.05)
    return g


class Kit38(unittest.TestCase):
    def test_layout(self):
        self.assertEqual(len(K.KIT_KEYS), 18)
        self.assertEqual(len(EQUIP_SLOTS), 25)
        self.assertEqual([n for _, n in K.KIT[:9]], ["Balta", "Kazma", "Kürek", "Olta", "Kılıç", "Yay", "Mızrak",
                                                     "Orak", "Çekiç"])
        self.assertEqual([n for _, n in K.KIT[9:]], ["Yemek", "Su", "Bandaj", "Bandaj", "Sikke", "Asa", "Cephane",
                                                     "Cephane", "Işık"])     # v1.0.0.3.9: son yuva Işık

    def test_accepts(self):
        self.assertTrue(K.accepts("axe", "axe"))
        self.assertTrue(K.accepts("pickaxe", "pickaxe"))
        self.assertTrue(K.accepts("food", "bread"))
        self.assertTrue(K.accepts("ammo2", "arrow"))
        self.assertTrue(K.accepts("coin", "coin"))
        self.assertTrue(K.accepts("bandage1", "bandage"))
        self.assertFalse(K.accepts("axe", "stone"))
        self.assertFalse(K.accepts("food", "axe"))

    def test_put_take_count_save(self):
        g = mk()
        g.inventory.add("coin", 50)
        i = next(j for j, s in enumerate(g.inventory.slots) if s and s[0] == "coin")
        self.assertTrue(g.kit_put(i, "coin"))
        self.assertEqual(g.inventory.count("coin"), 50)          # kit de sayılır
        self.assertTrue(g.inventory.remove("coin", 30))
        self.assertEqual(g.kit_get("coin")[1], 20)
        d = g.to_save()
        g2 = Game.from_save(d)
        self.assertEqual(g2.kit_get("coin")[1], 20)
        self.assertEqual(g2.inventory.count("coin"), 20)
        self.assertTrue(g2.kit_take("coin"))
        self.assertIsNone(g2.kit_get("coin"))

    def test_auto_axe(self):
        g = mk()
        p = g.player
        tx, ty = int(p.x // TILE), int(p.y // TILE)
        for dx in range(-2, 3):
            for dy in range(-2, 3):
                o = g.world.obj_at(tx + dx, ty + dy)
                if o:
                    g.world.remove_object(o)
        tree = g.world.place("tree", tx + 1, ty)
        p.dir, p.facing = "right", (1.0, 0.0)
        p.x, p.y = (tx + 0.5) * TILE, (ty + 0.5) * TILE
        g.inventory.add("axe", 1)
        i = next(j for j, s in enumerate(g.inventory.slots) if s and s[0] == "axe")
        self.assertTrue(g.kit_put(i, "axe"))
        g.hotbar_index = next(j for j in range(9) if not g.inventory.slots[j]) if any(
            not g.inventory.slots[j] for j in range(9)) else 0
        hp0 = tree["hp"]
        dur0 = g.kit_get("axe")[2]
        p.action_cd = 0
        g.interact()
        self.assertLess(tree["hp"], hp0)
        self.assertLessEqual(g.kit_get("axe")[2], dur0)
        self.assertEqual(g.kit_get("axe")[0], "axe")

    def test_auto_eat(self):
        g = mk()
        g.inventory.add("bread", 3)
        i = next(j for j, s in enumerate(g.inventory.slots) if s and s[0] == "bread")
        g.kit_put(i, "food")
        g.player.hunger = 20
        for _ in range(25):
            g.update(0.05)
        self.assertGreater(g.player.hunger, 20)
        self.assertEqual(g.kit_get("food")[1], 2)


if __name__ == "__main__":
    unittest.main()
