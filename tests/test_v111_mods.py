"""v1.1.1 mod sistemi: doğrulama, güvenli zip içe aktarma, veri uygulama, mod oluşturucu."""
import json
import os
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("KIVY_NO_ARGS", "1")

import game.game_state  # noqa: E402,F401
from game import mods as M  # noqa: E402


def make_zip(path, files):
    with zipfile.ZipFile(path, "w") as z:
        for n, data in files.items():
            z.writestr(n, data)


class Validation(unittest.TestCase):
    def test_bad_id_and_type(self):
        self.assertIsNotNone(M.validate({"id": "A!", "type": "creature"})[1])
        self.assertIsNotNone(M.validate({"id": "good_id", "type": "virus"})[1])
        self.assertIsNone(M.validate({"id": "good_id", "type": "creature"})[1])

    def test_examples_valid(self):
        for m, folder, src in M.discover():
            self.assertNotIn("error", m, m)
        ids = {m["id"] for m, f, s in M.discover()}
        for k in ("ornek_buz_kurdu", "ornek_hizli_tavsanlar", "ornek_guclu_golem", "ornek_parlak_recine",
                  "ornek_tohum_tuccari", "ornek_mor_tezgah", "ornek_mor_dugmeler"):
            self.assertIn(k, ids)


class ZipImport(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        M.set_root(os.path.join(self.tmp, "mods"))

    def test_good_zip(self):
        z = os.path.join(self.tmp, "a.zip")
        man = {"id": "zip_mod", "type": "behavior", "content": {"creatures": {"rabbit": {"speed": 70}}}}
        make_zip(z, {"zip_mod/mod.json": json.dumps(man)})
        mid, err = M.import_zip(z)
        self.assertIsNone(err)
        self.assertEqual(mid, "zip_mod")
        self.assertTrue(os.path.exists(os.path.join(M.root(), "zip_mod", "mod.json")))

    def test_rejects_traversal_and_code(self):
        man = json.dumps({"id": "evil_mod", "type": "resource"})
        for extra in ({"../../x.png": "x"}, {"run.py": "import os"}, {"lib.so": "x"}):
            z = os.path.join(self.tmp, "e.zip")
            files = {"mod.json": man}
            files.update(extra)
            make_zip(z, files)
            mid, err = M.import_zip(z)
            self.assertIsNotNone(err, extra)
            self.assertFalse(os.path.exists(os.path.join(M.root(), "evil_mod")))

    def test_no_manifest(self):
        z = os.path.join(self.tmp, "n.zip")
        make_zip(z, {"x.png": "x"})
        self.assertIsNotNone(M.import_zip(z)[1])


APPLY_SCRIPT = r"""
import os, sys, tempfile
sys.path.insert(0, %r)
os.environ.setdefault("KIVY_NO_ARGS", "1")
import game.game_state
from game import mods as M
tmp = tempfile.mkdtemp()
M.set_root(os.path.join(tmp, "mods"))
mid, err = M.create_creature_mod("bear", "Kızıl Ayı", 1.5, 1.0, 1.2, (1.2, 0.7, 0.6), ["tundra"])
assert err is None, err
done = M.apply_data(["ornek_buz_kurdu", "ornek_hizli_tavsanlar", "ornek_guclu_golem", "ornek_parlak_recine",
                     "ornek_tohum_tuccari", mid])
from game.entities import SPECS, Animal
from game.items import ITEMS
from game.recipes import RECIPE_BY_ID, RECIPES
from game import bosses, npcs, biomes
assert "frost_wolf" in SPECS and SPECS["frost_wolf"]["sprite_base"] == "wolf"
assert any(k == "frost_wolf" for k, w in biomes.BIOMES["tundra"]["fauna"])
assert SPECS["rabbit"]["run"] == 210
assert bosses.BOSSES["stone_golem"]["name"] == "Kadim Taş Golemi"
assert "glow_resin" in ITEMS and "mod_glow_resin" in RECIPE_BY_ID
assert any(r["id"] == "mod_glow_resin" for r in RECIPES)
assert "seed_trader" in npcs.PROFS
assert mid in done and M.data_signature(done)
from game.game_state import Game
g = Game(seed=3)
a = Animal("frost_wolf", g.player.x + 50, g.player.y, g.rng)
assert a.spec["name"] == "Buz Kurdu"
g.animals.animals.append(a)
for _ in range(60):
    g.update(0.1)
b = bosses.Boss("stone_golem", g.player.x + 200, g.player.y)
assert abs(b.dmg_m - 1.2) < 1e-6, b.dmg_m
print("OK")
"""


class Apply(unittest.TestCase):
    def test_apply_examples_and_creator(self):
        import subprocess
        root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
        r = subprocess.run([sys.executable, "-c", APPLY_SCRIPT % root], capture_output=True, text=True,
                           timeout=300)
        self.assertIn("OK", r.stdout, r.stdout[-1500:] + r.stderr[-3000:])



class Language(unittest.TestCase):
    def test_all_keys_translated(self):
        import json
        root = os.path.join(os.path.dirname(__file__), "..", "assets", "lang")
        keys = json.load(open(os.path.join(root, "keys.json"), encoding="utf-8"))
        for code in ("en", "fr", "it", "es", "de"):
            tab = json.load(open(os.path.join(root, code + ".json"), encoding="utf-8"))
            miss = [k for k in keys if not tab.get(k)]
            self.assertEqual(miss, [], code)

    def test_T_switches_and_falls_back(self):
        from ui import i18n
        try:
            i18n.set_language("en")
            self.assertEqual(i18n.T("Ayarlar"), "Settings")
            self.assertEqual(i18n.T("bilinmeyen metin"), "bilinmeyen metin")
            i18n.set_language("de")
            self.assertEqual(i18n.T("Kapat"), "Schließen")
            self.assertEqual(i18n.coverage("fr"), 1.0)
        finally:
            i18n.set_language("tr")
        self.assertEqual(i18n.T("Ayarlar"), "Ayarlar")


if __name__ == "__main__":
    unittest.main()
