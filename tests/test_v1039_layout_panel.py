"""1.0.0.3.9 Tuş Düzenleyici paneli: düğmeler tek panelde, panel boyutu çubuğu, yer/boyut saklanır.
(Dokunuşlar, sürükleme ve tek dokunuş tools/uitest.py'de, gerçek oyunla denenir.)"""

import os
import sys
import unittest
import importlib.util as _ilu

HAS_KIVY = _ilu.find_spec("kivy") is not None
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class _App:
    def __init__(self, prefs=None):
        self.settings = {}
        if prefs is not None:
            self.settings["layout_panel"] = prefs

    def set_setting(self, k, v):
        self.settings[k] = v


def _editor(app, W=1280, H=720):
    from kivy.uix.floatlayout import FloatLayout

    class Ed(FloatLayout):
        def __init__(self):
            super().__init__(size_hint=(None, None), size=(W, H), pos=(0, 0))
            self.screen = type("S", (), {"app": app})()
            self.calls = []

        def _toggle_hidden(self):
            self.calls.append("hide")

        def _scale(self, f):
            self.calls.append(("scale", f))

        def _reset(self):
            self.calls.append("reset")

        def _done(self, keep):
            self.calls.append(("done", keep))
    return Ed()


@unittest.skipUnless(HAS_KIVY, "Kivy yok")
class LayoutPanel39(unittest.TestCase):
    def test_all_controls_in_one_panel(self):
        from ui.v1039_layout_panel import attach, TITLE, SIZE_LABEL
        ed = _editor(_App())
        p = attach(ed)
        self.assertIs(ed.bar, p)
        self.assertIs(ed.info, p.info)
        self.assertEqual(p.title.text, TITLE)
        self.assertEqual(p.size_lbl.text, SIZE_LABEL)
        self.assertEqual(set(p.buttons), {"Gizle/Göster", "Küçült", "Büyüt", "Sıfırla", "Vazgeç", "Kaydet"})
        for b in p.buttons.values():
            self.assertIs(b.parent, p)
            self.assertTrue(p.x - 1 <= b.x and b.right <= p.right + 1 and p.y - 1 <= b.y and b.top <= p.top + 1)
        # düğmeler düzenleyicinin işlevlerini çağırır (Küçült/Büyüt seçili tuşu boyutlar)
        for t in ("Gizle/Göster", "Küçült", "Büyüt", "Sıfırla", "Vazgeç", "Kaydet"):
            p.buttons[t].dispatch("on_release")
        self.assertEqual(ed.calls, ["hide", ("scale", 0.9), ("scale", 1.1), "reset", ("done", False),
                                    ("done", True)])

    def test_slider_scales_panel_and_is_saved(self):
        from ui.v1039_layout_panel import attach, SCALE_MIN, SCALE_MAX
        app = _App()
        ed = _editor(app)
        p = attach(ed)
        w0, h0 = p.size
        self.assertEqual(p.pct.text, "%100")
        p.set_scale(1.4)
        self.assertAlmostEqual(p.scale, 1.4)
        self.assertAlmostEqual(p.width, w0 * 1.4, delta=1)
        self.assertAlmostEqual(p.height, h0 * 1.4, delta=1)
        self.assertEqual(p.pct.text, "%140")
        self.assertAlmostEqual(app.settings["layout_panel"]["scale"], 1.4)
        p.set_scale(0.1)                              # sınırların dışı kırpılır
        self.assertAlmostEqual(p.scale, SCALE_MIN)
        p.set_scale(9)
        self.assertAlmostEqual(p.scale, SCALE_MAX)
        self.assertEqual((p.slider.min, p.slider.max), (SCALE_MIN * 100, SCALE_MAX * 100))

    def test_position_clamped_saved_and_restored(self):
        from ui.v1039_layout_panel import attach
        app = _App()
        ed = _editor(app)
        p = attach(ed)
        self.assertAlmostEqual(p.center_x, 640, delta=1)          # varsayılan: ortada
        p.move_to(-500, 5000)                                     # pencerenin dışına çıkamaz
        self.assertEqual(p.x, 0)
        self.assertAlmostEqual(p.top, 720, delta=0.01)
        p.move_to(100, 200)
        p.set_scale(1.2)
        pr = dict(app.settings["layout_panel"])
        self.assertAlmostEqual(pr["x"] * 1280, p.x, delta=1)
        self.assertAlmostEqual(pr["y"] * 720, p.y, delta=1)
        # yeniden açılış: aynı yer, aynı boyut
        ed2 = _editor(app)
        p2 = attach(ed2)
        self.assertAlmostEqual(p2.scale, 1.2)
        self.assertAlmostEqual(p2.x, p.x, delta=1)
        self.assertAlmostEqual(p2.y, p.y, delta=1)
        self.assertAlmostEqual(p2.width, p.width, delta=1)
        self.assertEqual(int(p2.slider.value), 120)

    def test_bad_prefs_and_small_window(self):
        from ui.v1039_layout_panel import attach
        ed = _editor(_App({"x": "?", "y": None, "scale": "big"}), W=520, H=300)
        p = attach(ed)
        self.assertAlmostEqual(p.scale, 1.0)
        self.assertLessEqual(p.width, 520)                         # küçük ekranda pencereye sığar
        self.assertLessEqual(p.height, 300)
        self.assertTrue(p.x >= 0 and p.right <= 520 and p.y >= 0 and p.top <= 300)


if __name__ == "__main__":
    unittest.main()
