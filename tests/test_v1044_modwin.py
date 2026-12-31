"""1.0.0.4.4 mod pencereleri: düzeltme, denetim, takas, tarif öğrenme, sınırlar, kayıt."""
import copy
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from game.game_state import Game, ITEMS
from game.mods import ModError, example_mods, validate_manifest
from game.v1043 import modfile43 as F
from game.v1044 import modwin44 as W


def load(**k):
    return F.load(json.dumps(dict({"name": "Deneme"}, **k), ensure_ascii=False))[1]


class ModWindowTests(unittest.TestCase):
    def setUp(self):
        self.m = example_mods()[-1]
        self.mid = self.m["id"]
        self.g = Game(seed=5, mods={self.mid: copy.deepcopy(self.m)})
        self.g.inventory.slots[:] = [None] * self.g.inventory.size
        self.key = (self.mid, "ay_defteri")

    def test_every_example_is_stable(self):
        for m in example_mods():
            m = validate_manifest(m)
            self.assertEqual(validate_manifest(m), m)
        self.assertEqual(F.describe(self.m), "3 eşya · 2 tarif · 1 canlı · 1 köylü · 2 pencere")

    def test_open_by_item_and_npc(self):
        g = self.g
        g.inventory.add(self.mid + ":ay_defteri", 1)
        g.hotbar_index = 0
        self.assertEqual(g.context_action(), "use")
        g.use_selected()
        self.assertEqual(g.ui_request, ("modwin44", self.key))
        g.ui_request = None
        self.assertTrue(g.use_slot(0))
        self.assertEqual(g.ui_request, ("modwin44", self.key))

        class N:
            prof, name = "alchemist", "X"
        self.assertEqual([n for _k, n in W.by_npc(g, N)], ["Simyacının takası"])

    def test_trade_space_and_daily_limit(self):
        g, inv = self.g, self.g.inventory
        ok, text, _ = W.run(g, self.key, "takaslar", ("r", 1))
        self.assertFalse(ok)
        self.assertIn("Eksik", text)
        inv.add(self.mid + ":ay_parcasi", 13)
        self.assertTrue(W.run(g, self.key, "takaslar", ("r", 1))[0])
        self.assertEqual((inv.count("gold_ingot"), inv.count(self.mid + ":ay_parcasi")), (1, 7))
        self.assertTrue(W.run(g, self.key, "takaslar", ("r", 2))[0])
        self.assertFalse(W.run(g, self.key, "takaslar", ("r", 2))[0])
        g.day += 1
        self.assertTrue(W.run(g, self.key, "takaslar", ("r", 2))[0])
        for i in range(inv.size):                            # çanta dolu: alınan geri verilir
            if inv.slots[i] is None:
                inv.slots[i] = ["stone", ITEMS["stone"].get("stack", 64)]
        inv.slots[inv.slots.index(["gold_ingot", 1])] = ["stone", ITEMS["stone"].get("stack", 64)]
        ok, text, _ = W.run(g, self.key, "takaslar", ("r", 1))
        self.assertEqual((ok, text, inv.count(self.mid + ":ay_parcasi")), (False, "Çantanda yer yok.", 7))

    def test_learned_recipe_survives_save(self):
        g, rid = self.g, self.mid + ":ay_kilici"
        self.assertNotIn(rid, g.recipe_by_id)
        g.inventory.add(self.mid + ":ay_parcasi", 5)
        self.assertTrue(W.run(g, self.key, "gizli_tarif", ("r", 0))[0])
        self.assertIn(rid, g.recipe_by_id)
        self.assertEqual(W.why_not(g, self.key, "gizli_tarif", ("r", 0)), "Bunu zaten biliyorsun.")
        g2 = Game.from_save(json.loads(json.dumps(g.to_save())))
        self.assertIn(rid, g2.recipe_by_id)
        self.assertNotIn(rid, Game(seed=5, mods={self.mid: self.m}).recipe_by_id)

    def test_closed_mod_opens_nothing(self):
        g = self.g
        g._set_mods(g.mods, [self.mid])
        self.assertEqual(W.windows(g), {})
        self.assertIsNone(W.by_item(g, self.mid + ":ay_defteri"))

    def test_loose_writing(self):
        m = load(items=[{"name": "Not"}], windows=[
            {"name": "Not", "open": "not", "text": "Selam", "list": [{"text": "Al", "give": ["Elma"]}], "buttons": [{"text": "Kapat"}]},
            {"title": "Pano", "open": {"type": "tuş"}, "pages": [{"title": "A", "buttons": [{"text": "B'ye", "page": "B"}]}, {"title": "B"}]},
            {"name": "Üç", "pages": [{"name": "1", "text": "x"}, {"name": "2", "text": "y"}]}])
        a, b, c = m["windows"]
        self.assertEqual(a["open"], {"item": m["id"] + ":not"})
        self.assertEqual(a["pages"][0]["rows"][0]["act"]["give"], {"apple": 1})
        self.assertTrue(a["pages"][0]["buttons"][0]["close"])
        self.assertEqual((b["open"], b["menu"]), ({"key": True}, False))
        self.assertEqual((c["open"], c["menu"]), ({"key": True}, True))             # açılışı yazılmayana tuş, bağsız sayfalara menü

    def test_plain_errors(self):
        for w, part in (({"open": "Ejderha", "text": "x"}, "Ejderha"), ({"buttons": [{"text": "Zıpla"}]}, "Zıpla"),
                        ({"buttons": [{"text": "Git", "page": "Yok"}]}, "Yok"), ({"image": "Uzaylı"}, "Uzaylı"),
                        ({"list": [{"text": "a", "learn": "Demir Kılıç"}]}, "Demir Kılıç")):
            with self.assertRaises(ModError) as cm:
                load(windows=[dict({"name": "P"}, **w)])
            self.assertIn(part, str(cm.exception))
        with self.assertRaises(ModError) as cm:
            load(items=[{"name": "Elmas Ekmek", "food": 5}], windows=[{"name": "P", "open": "Elmas Ekmek", "text": "x"}])
        self.assertIn("pencere açamaz", str(cm.exception))


if __name__ == "__main__":
    unittest.main()
