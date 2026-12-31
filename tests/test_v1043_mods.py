"""1.0.0.4.3 dosyadan mod yükleme, yapay zekâ promptu, dünya başına aç/kapa."""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from game.game_state import Game, ITEMS
from game.mods import ModError, ModStore, validate_manifest
from game.v1043 import modfile43 as F
from game.worlds import WorldStore

MID = "ates_meyvesi_modu"


class ModFileTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = ModStore(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_ai_answer_installs_and_is_stable(self):
        text = "İşte modun:\n```json\n" + F._dump(F.EXAMPLE) + "\n```\nİyi oyunlar!"
        m = F.install(self.store, text)
        self.assertEqual(m["id"], MID)
        self.assertEqual(validate_manifest(m), m)
        self.assertEqual(F.describe(m), "2 eşya · 1 tarif · 1 canlı · 1 köylü · 1 kural")
        self.assertEqual([x["id"] for x in self.store.world_mods()], [MID])
        self.assertEqual(self.store.enabled_ids(), set())                       # kapalı gelir

    def test_file_bytes_and_bom(self):
        kind, m = F.load(b"\xef\xbb\xbf" + json.dumps(F.EXAMPLE, ensure_ascii=False).encode("utf-8"))
        self.assertEqual((kind, m["id"]), ("manifest", MID))
        self.assertEqual(F.load(b"PK\x03\x04zz")[0], "package")
        with self.assertRaises(ModError):
            F.load(b"\xff\xfe\x00\x81")

    def test_errors_are_plain(self):
        for text, part in (("", "Panoda"), ("merhaba", "mod yok"), ('{"items":[{"name":"A"', "yarım"),
                           ('{"recipes":[{"out":"Ekmk","needs":{"Un":1}}]}', "Ekmek"),
                           ('{"creatures":[{"name":"X","base":"Ejderha","biomes":["Çöl"]}]}', "Ejderha"),
                           ('{"rules":{"Geceler":"Mor"}}', "Geceler"), (F.prompt(), "prompt"),
                           ('{"code":"x","items":[{"name":"b"}]}', "kod")):
            with self.assertRaises(ModError) as cm:
                F.load(text)
            self.assertIn(part, str(cm.exception))

    def test_loose_numbers_and_pixels(self):
        _k, m = F.load(json.dumps({"name": "Deneme", "items": [
            {"name": "Mor Taş", "stack": 500, "value": "7", "palette": {"a": "#f0f", "b": "kötü"},
             "pixels": ["aaa", "a.a", "aaaaaaaaaaaaaaaaaaaaaa"]}],
            "recipes": [{"out": "Mor Taş", "needs": [{"item": "taş", "n": 3}], "station": "el ile"}]}))
        it = m["items"][0]
        self.assertEqual((it["stack"], it["value"], len(it["pixels"])), (99, 7, 16))
        self.assertTrue(all(len(r) == 16 for r in it["pixels"]))
        self.assertEqual(it["palette"], {"a": "#ff00ff"})
        self.assertEqual(m["recipes"][0]["needs"], {"stone": 3})
        self.assertIsNone(m["recipes"][0]["station"])

    def test_prompt_lists_real_names(self):
        for p, lim in ((F.prompt(), 11000), (F.prompt(True), 24000)):            # 1.0.0.4.4: kısa ve tam
            self.assertLess(len(p), lim)
            self.assertTrue(p.startswith("WILDERA MOD PROMPTU"))
            self.assertTrue(p.rstrip().endswith("İSTEĞİM:"))
            for w in ("Silah Tezgâhı", "Yeşil Orman", "Kurt", "Demirci", "Demir Külçe", "Geceler", "windows"):
                self.assertIn(w, p)
            self.assertNotIn("%(", p)

    def test_every_prompt_example_loads(self):
        from game.v1044.modprompt44 import SMALL
        for n, o in SMALL + (("Kısa", F.EXAMPLE), ("Tam", F.EXAMPLE_WINDOW)):
            m = F.load(json.dumps(dict({"name": n}, **o), ensure_ascii=False))[1]
            self.assertEqual(validate_manifest(m), m)

    def test_prompt_names_exist(self):
        """Prompttaki her istasyon, biyom, canlı, meslek, malzeme ve ekipman adı oyunda bulunur."""
        from game.v1044 import modprompt44 as P
        t = P._tables()
        for k, kind in (("station", "station"), ("land", "biome"), ("under", "biome"), ("animals1", "animal"), ("prof", "prof")):
            for n in t[k].split(", "):
                F.find(kind, n)
        for n in P._materials(120).split(", "):
            F.find("item", n)
        metals, parts, acc = P._gear()
        for n in acc + ["%s %s" % (m, q) for m in metals for q in parts]:
            self.assertIn(ITEMS[F.find("item", n)]["cat"], ("weapon", "tool", "armor", "accessory"))

    def test_worn_speed_and_power(self):
        """1.0.0.4.4: botta speed yürüme hızı, takıda power bütün etkiler."""
        m = F.load(json.dumps({"name": "Hız", "items": [
            {"name": "Rüzgâr Botu", "base": "Demir Bot", "speed": 1.2, "color": "#ffffff"},
            {"name": "Güçlü Yüzük", "base": "Bakır Yüzük", "power": 3}]}))[1]
        g = Game(seed=5, mods={m["id"]: m})
        a, b = (ITEMS["%s:%s" % (m["id"], i["id"])] for i in m["items"])
        self.assertAlmostEqual(a["props"]["move"], (1 - 0.015) * 1.2 - 1, 3)
        self.assertEqual(b["props"]["def"], 3)
        self.assertEqual(ITEMS["copper_ring"]["props"]["def"], 1)
        self.assertEqual(ITEMS["iron_boots"]["props"]["move"], -0.015)
        self.assertIsNotNone(g)

    def test_world_uses_mod(self):
        m = F.install(self.store, F._dump(F.EXAMPLE))
        opts = {}
        F.toggle(opts, m, True)
        self.assertEqual(opts["nights"], "long")
        o, ids = F.take(opts)
        g = Game(seed=5, options=o, mods=self.store.manifests_for(ids))
        sword = MID + ":alev_kilici"
        self.assertEqual(ITEMS[sword]["damage"], round(ITEMS["iron_sword"]["damage"] * 1.5, 2))
        self.assertEqual(ITEMS[sword]["cat"], "weapon")
        r = next(r for r in g.recipes if r["out"] == sword)
        self.assertEqual(r["needs"], {"iron_ingot": 3, "fang": 2})
        self.assertEqual(g.mod_fauna["volcanic"][0][0], MID + ":ates_kurdu")
        from game.entities import SPECS, Animal
        wolf = Animal(MID + ":ates_kurdu", 0, 0, g.rng)
        self.assertEqual(wolf.spec["hp"], 2 * SPECS["wolf"]["hp"])
        self.assertEqual(wolf.spec["drops"], {"fang": 2, MID + ":ates_meyvesi": 1})
        self.assertEqual(g.mod_npcs[0]["name"], "Korhan")
        clean = Game(seed=5)                                                    # öteki dünya etkilenmez
        self.assertFalse(any(r.get("mod") for r in clean.recipes))
        self.assertEqual(clean.mod_fauna, {})

    def test_toggle_in_saved_world_keeps_items(self):
        m = F.install(self.store, F._dump(F.EXAMPLE))
        ws = WorldStore(self.tmp.name)
        g = Game(seed=6)
        ws.save("a", g.to_save())
        vals = {"nights": "normal", "mods_on": []}
        F.toggle(vals, m, True)
        ws.update("a", options={"nights": vals["nights"], "mods_prev": vals["mods_prev"]}, mods=vals["mods_on"],
                  mod_store=self.store)
        g = Game.from_save(ws.load("a"))
        self.assertTrue(any(r.get("mod") for r in g.recipes))
        g.inventory.add(MID + ":ates_meyvesi", 4)
        ws.save("a", g.to_save())
        self.assertEqual(ws.list()[0]["mods"], [MID])
        vals = dict(ws.load("a")["options"], mods_on=[MID])
        F.toggle(vals, m, False)
        self.assertEqual(vals["nights"], "normal")
        self.store.remove(MID)                                                  # mod silinse de dünya açılır
        ws.update("a", options={"nights": "normal"}, mods=vals["mods_on"], mod_store=self.store)
        g = Game.from_save(ws.load("a"))
        self.assertFalse(any(r.get("mod") for r in g.recipes))
        self.assertEqual(g.inventory.count(MID + ":ates_meyvesi"), 4)
        self.assertEqual(ws.list()[0]["mods"], [])


if __name__ == "__main__":
    unittest.main()
