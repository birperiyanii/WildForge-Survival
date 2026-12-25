"""1.0.0.4 çanta penceresinin klavye tuşları."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ui import inputmap as M  # noqa: E402


class TestBagKeys(unittest.TestCase):
    def test_defaults(self):
        kb = M.bindings({})
        for name, shift, act in (("f", False, "bag_use"), ("g", False, "bag_drop"), ("g", True, "bag_drop_all"),
                                 ("delete", False, "bag_del"), ("b", False, "bag_split"), ("r", False, "bag_sort"),
                                 ("e", False, "bag_equip"), ("i", False, "inventory"), ("w", False, None)):
            self.assertEqual(M.bag_action(kb, name, shift), act, name)
        self.assertEqual((kb["use"], kb["build"], kb["rotate"]), ("f", "b", "r"))        # oyundakiler yerinde
        self.assertEqual(M.label("shift+g"), "Shift + G")

    def test_rebind_groups(self):
        s = {"keybinds": M.rebind({}, "bag_use", "u")}
        s["keybinds"] = M.rebind(s["keybinds"], "map", "u")                               # ayrı küme: silinmez
        kb = M.bindings(s)
        self.assertEqual((kb["bag_use"], kb["map"]), ("u", "u"))
        s["keybinds"] = M.rebind(s["keybinds"], "bag_sort", "u")                          # aynı küme: devralır
        kb = M.bindings(s)
        self.assertEqual((M.bag_action(kb, "u", False), kb["bag_use"]), ("bag_sort", "f"))
        # başka düğmenin varsayılan tuşu seçilirse seçilen kazanır
        kb = M.bindings({"keybinds": M.rebind({}, "bag_equip", "f")})
        self.assertEqual(M.bag_action(kb, "f", False), "bag_equip")

    def test_custom_inventory_key_closes(self):
        kb = M.bindings({"keybinds": {"inventory": "tab"}})
        self.assertEqual(M.bag_action(kb, "tab", False), "inventory")
        self.assertIsNone(M.bag_action(kb, "i", False))


if __name__ == "__main__":
    unittest.main()
