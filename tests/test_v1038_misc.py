"""v1.0.0.3.8 cihaz notları: evcil hayvanı sahiplikten çıkarma, köy görevleri yerleşimde ayrı öğe."""

import os
import sys
import unittest
import importlib.util as _ilu
HAS_KIVY = _ilu.find_spec("kivy") is not None     # CI'nin test işinde Kivy yok: arayüz yardımcı testleri orada atlanır

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from game.game_state import Game          # noqa: E402


class Misc38(unittest.TestCase):
    def test_release_pet(self):
        g = Game(seed=5)
        for _ in range(3):
            g.update(0.05)
        a = next((x for x in g.animals.animals if not x.spec.get("ai") in ("predator",)), None)
        if a is None:
            self.skipTest("canlı yok")
        g.make_pet(a)
        a.pet["pack"] = [["stone", 3]] + [None] * (len(a.pet["pack"]) - 1 if a.pet["pack"] else 0)
        n0 = g.inventory.count("stone")
        self.assertIn(a, g.all_pets())
        self.assertTrue(g.release_pet(a))
        self.assertNotIn(a, g.all_pets())
        self.assertIsNone(a.pet)
        self.assertEqual(g.inventory.count("stone"), n0 + 3)

    @unittest.skipUnless(HAS_KIVY, "Kivy yok")
    def test_quest_layout_key(self):
        from ui.hud2 import BOX_SIZE, HIDEABLE, EDIT_NAMES, default_layout
        self.assertIn("quest", BOX_SIZE)
        self.assertIn("quest", HIDEABLE)
        self.assertEqual(EDIT_NAMES["quest"], "Köy görevleri")
        L = default_layout(1560, 720)
        self.assertIn("quest", L)
        self.assertLess(L["quest"][1], L["cond"][1])


if __name__ == "__main__":
    unittest.main()
