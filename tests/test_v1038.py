"""v1.0.0.3.8: Renkler seçicinin renk yardımcıları, karakterin özel renkleri, tema renk dönüşümü."""
import os
import sys
import unittest
import importlib.util as _ilu
HAS_KIVY = _ilu.find_spec("kivy") is not None     # CI'nin test işinde Kivy yok: arayüz yardımcı testleri orada atlanır

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("KIVY_NO_ARGS", "1")
os.environ.setdefault("KIVY_LOG_MODE", "PYTHON")

from game.character import look_color, parse_rgb, player_layers, RGB_KEYS, NEW_LOOK_DEFAULTS  # noqa: E402
from game.transport import DEFAULT_LOOK, SKIN_TONES, HAIR_COLORS, EYE_COLORS, CLOTH_COLORS  # noqa: E402


class CustomColors(unittest.TestCase):
    def test_defaults_have_empty_custom(self):
        for k in RGB_KEYS:
            self.assertEqual(DEFAULT_LOOK[k + "_rgb"], "")
            self.assertIn(k + "_rgb", NEW_LOOK_DEFAULTS)

    def test_parse(self):
        self.assertEqual(parse_rgb("#4080FF"), (64, 128, 255, 255))
        self.assertEqual(parse_rgb("#4080FF80"), (64, 128, 255, 128))
        self.assertIsNone(parse_rgb(""))
        self.assertIsNone(parse_rgb("#XYZ123"))
        self.assertIsNone(parse_rgb(None))

    def test_look_color_palette_and_custom(self):
        lk = dict(DEFAULT_LOOK)
        self.assertEqual(look_color(lk, "hair_c", HAIR_COLORS), HAIR_COLORS[lk["hair_c"]])
        lk["hair_c_rgb"] = "#102030FF"
        self.assertEqual(look_color(lk, "hair_c", HAIR_COLORS), (16, 32, 48, 255))

    def test_player_layers_use_custom(self):
        lk = dict(DEFAULT_LOOK, shirt_c_rgb="#FF0000FF", skin_rgb="#00FF0080")
        layers = dict(player_layers(lk, "down", 0, (SKIN_TONES, HAIR_COLORS, EYE_COLORS, CLOTH_COLORS)))
        self.assertEqual(layers["pc_body_down_0"], (0, 255, 0, 128))
        self.assertEqual(layers["pc_shirt_tunic_down_0"], (255, 0, 0, 255))

    def test_default_dict_not_shared_mutation(self):
        lk = dict(DEFAULT_LOOK)
        lk["eyes_rgb"] = "#000000FF"
        self.assertEqual(DEFAULT_LOOK["eyes_rgb"], "")

    def test_random_look_clears_custom(self):
        from game.character import CharacterMixin

        class P:
            look = dict(DEFAULT_LOOK, hair_c_rgb="#123456FF")

            def cosmetic_unlocked(self, k):
                return True
        p = P()
        CharacterMixin.random_look(p)
        self.assertEqual(p.look["hair_c_rgb"], "")


@unittest.skipUnless(HAS_KIVY, "Kivy yok")
class PickerHelpers(unittest.TestCase):
    def test_hex_roundtrip(self):
        from ui.colorpicker import to_hex, from_hex
        self.assertEqual(to_hex((64 / 255., 128 / 255., 1.0)), "#4080FF")
        self.assertEqual(from_hex("#4080FF")[:3], (64 / 255., 128 / 255., 1.0))
        self.assertEqual(from_hex("fff"), (1.0, 1.0, 1.0, 1.0))
        self.assertIsNone(from_hex("#12"))

    def test_grid(self):
        from ui.colorpicker import grid_color, GRID_COLS, GRID_ROWS
        self.assertEqual((GRID_COLS, GRID_ROWS), (18, 16))
        self.assertEqual(grid_color(0, 0), (1.0, 1.0, 1.0))
        self.assertEqual(grid_color(GRID_COLS - 1, 0), (0.0, 0.0, 0.0))
        dark, light = grid_color(5, 1), grid_color(5, GRID_ROWS - 1)
        self.assertLess(sum(dark), sum(light))                   # koyudan açığa
        cells = {tuple(round(v, 3) for v in grid_color(c, r)) for c in range(GRID_COLS) for r in range(GRID_ROWS)}
        self.assertGreater(len(cells), 250)


@unittest.skipUnless(HAS_KIVY, "Kivy yok")
class ThemeColors(unittest.TestCase):
    def test_solve(self):
        from ui.uicolors import _solve
        x = _solve([[2, 0, 0, 0], [0, 1, 0, 0], [0, 0, 4, 0], [0, 0, 0, 1]], [2, 3, 8, 5])
        self.assertEqual([round(v, 6) for v in x], [1, 3, 2, 5])

    def test_classic_identity(self):
        from ui.uicolors import tc
        self.assertEqual(tc((0.2, 0.3, 0.4, 0.5), theme="klasik"), (0.2, 0.3, 0.4, 0.5))
        self.assertEqual(tc((0.2, 0.3, 0.4), theme="klasik"), (0.2, 0.3, 0.4, 1.0))


if __name__ == "__main__":
    unittest.main()
