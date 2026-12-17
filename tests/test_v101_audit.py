"""v1.0.1 denetim regresyon testleri: veri bütünlüğü (tarif listesi, ikonlar, tablolar)."""
import os
import subprocess
import sys
import unittest

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, ROOT)
os.environ.setdefault("KIVY_NO_ARGS", "1")

import game.game_state  # noqa: E402,F401
from game.recipes import RECIPES, RECIPE_BY_ID  # noqa: E402


class DataIntegrity(unittest.TestCase):
    def test_every_recipe_is_listed(self):
        """Üretim menüsü RECIPES'i gezer: RECIPE_BY_ID'deki her tarif listede de olmalı."""
        ids = {r["id"] for r in RECIPES}
        missing = [k for k in RECIPE_BY_ID if k not in ids]
        self.assertEqual(missing, [])

    def test_v110_items_in_menu(self):
        outs = {r["out"] for r in RECIPES}
        for k in ("bronze_heavy_sword", "copper_helmet", "arrow_fire", "leather_shield", "throwing_knife",
                  "sleeping_bag", "ice_crystal"):
            self.assertIn(k, outs, k)

    def test_audit_tool_clean(self):
        r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "audit_data.py")], capture_output=True,
                           text=True)
        self.assertEqual(r.returncode, 0, r.stdout[-2000:])

    def test_no_undefined_names(self):
        r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "audit_names.py"),
                            os.path.join(ROOT, "game"), os.path.join(ROOT, "ui"), os.path.join(ROOT, "main.py")],
                           capture_output=True, text=True)
        self.assertIn("toplam: 0", r.stdout, r.stdout[-2000:])


if __name__ == "__main__":
    unittest.main()
