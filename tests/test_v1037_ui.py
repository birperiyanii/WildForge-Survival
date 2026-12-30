"""v1.0.0.3.7 arayüz: 7 tema × 3 mod + Peritick, bar stilleri, ikonlar."""
import json
import os
import unittest
import importlib.util as _ilu
HAS_KIVY = _ilu.find_spec("kivy") is not None     # CI'nin test işinde Kivy yok: arayüz yardımcı testleri orada atlanır

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class ThemeTests(unittest.TestCase):
    def test_themes_and_modes(self):
        from ui.v1037_palette import THEMES, MODES, DEFAULT_THEME, DEFAULT_MODE, theme_dir
        keys = [k for k, _ in THEMES]
        self.assertEqual(keys, ["liquid", "klasik", "tas", "ahsap", "parsomen", "koyu", "kristal", "orman", "peritick"])
        self.assertEqual([k for k, _ in MODES], ["klasik", "gunduz", "gece"])
        self.assertEqual((DEFAULT_THEME, DEFAULT_MODE), ("klasik", "klasik"))
        self.assertEqual(theme_dir("peritick", "gece"), "fantezi")      # özgün (3.6) arayüz
        for th in keys[:-1]:
            for md, _ in MODES:
                d = os.path.join(ROOT, "assets", "themes", theme_dir(th, md))
                self.assertTrue(os.path.isfile(os.path.join(d, "ui_panel.png")), d)
        for th in keys:                                                # 1.0.0.4.3: her temanın cam sürümü
            for md, _ in MODES:
                d = os.path.join(ROOT, "assets", "themes", theme_dir(th, md, True))
                self.assertTrue(os.path.isfile(os.path.join(d, "ui_panel.png")), d)

    def test_day_night_layers(self):
        from ui.v1037_palette import palette, lum
        for th in ("klasik", "tas", "ahsap", "parsomen", "koyu", "kristal", "orman"):
            day, night = palette(th, "gunduz"), palette(th, "gece")
            self.assertGreater(lum(day["inner"]), 200)        # gündüz beyaz tonları
            self.assertLess(lum(night["inner"]), 50)           # gece siyah tonları
            self.assertNotEqual(day["fr"], day["inner"])       # katmanlar ayırt edilir
            self.assertNotEqual(night["fr"], night["inner"])

    @unittest.skipUnless(HAS_KIVY, "Kivy yok")
    def test_bar_styles(self):
        from ui.v1037_bars import BAR_STYLES
        self.assertEqual(len(BAR_STYLES), 6)

    def test_ui_icons_kept_for_peritick(self):
        d = os.path.join(ROOT, "assets", "themes", "_icons37")
        new = [f for f in os.listdir(d) if f.startswith("ui_ic_")]
        self.assertGreaterEqual(len(new), 149)
        for f in new[:20]:                                    # özgün ikon da duruyor
            self.assertTrue(os.path.isfile(os.path.join(ROOT, "assets", "sprites", f)), f)

    def test_item_icon_manifest(self):
        p = os.path.join(ROOT, "assets", "source", "item_icons_v1037.json")
        data = json.load(open(p, encoding="utf-8"))
        import game.game_state  # noqa: F401  (bütün sürümlerin eşyaları kaydolsun)
        from game.items import ITEMS
        from game.v1043.ruins43 import RB                      # yapı blokları simgesini oyunda kendi çiziminden üretir
        missing = [i for i in ITEMS if i not in data and i not in RB and not i.startswith("any_") and ":" not in i]
        self.assertEqual(missing, [])
        nofile = [i for i in data if i in ITEMS and not os.path.isfile(os.path.join(ROOT, "assets", "sprites", "icon_%s.png" % i))]
        self.assertEqual(nofile, [])


    def test_staff_icons_pack_style(self):
        """Kesin kural: her yeni eşyaya onaylı 16x16 tarzda ikon; asalar paketten, taşı okul renginde."""
        from PIL import Image
        from game.game_state import Game
        from game.items import ITEMS
        Game(seed=1)
        p = os.path.join(ROOT, "assets", "source", "item_icons_v1037.json")
        data = json.load(open(p, encoding="utf-8"))
        staffs = [i for i, d in ITEMS.items() if d.get("sub") == "spell_staff" and not i.startswith("spell24_")]
        self.assertEqual(len(staffs), 56)                     # 48 büyü asası + 8 Usta Asa
        for i in staffs:
            self.assertEqual(data.get(i), "paket+boya", i)
            im = Image.open(os.path.join(ROOT, "assets", "sprites", "icon_%s.png" % i))
            self.assertEqual(im.size, (16, 16), i)
        self.assertIn("staff_bench", data)


if __name__ == "__main__":
    unittest.main()
