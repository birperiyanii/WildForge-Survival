"""1.0.0.4.3.0: doku paketleri tek dosyada (ui/packsheet.py). Çizimler kayıpsız döner, eksik çizim kalmaz."""
import os
import sys
import tempfile
import unittest

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import make_appearance as MA                                     # noqa: E402
from ui import packsheet as P                                    # noqa: E402


class PackTests(unittest.TestCase):
    def test_round_trip(self):
        rng = np.random.default_rng(3)
        few = np.zeros((24, 16, 4), np.uint8)
        few[3:20, 2:13] = (200, 80, 40, 255)
        few[5, 5] = (1, 2, 3, 90)
        many = rng.integers(0, 256, (40, 32, 4), np.uint8)
        with tempfile.TemporaryDirectory() as d:
            P.write(d, [MA.sheet_item("few", few), MA.sheet_item("many", many)])
            s = P.Sheet(d)
            self.assertEqual(set(s.names()), {"few", "many"})
            for n, a in (("few", few), ("many", many), ("few", few)):
                w, h, b = s.rgba(n)
                self.assertEqual((w, h), (a.shape[1], a.shape[0]))
                self.assertEqual(b, a.tobytes())

    def test_few_colors_close(self):
        y, x = np.mgrid[0:64, 0:64]
        a = np.dstack([x * 4, y * 4, (x + y) * 2, np.where(x > 8, 255, 0)]).astype(np.uint8)
        a[a[..., 3] == 0] = 0
        b = MA.few_colors(a, 96)
        self.assertTrue(np.array_equal(a[..., 3], b[..., 3]))
        self.assertLess(np.abs(a.astype(int) - b.astype(int)).mean(), 12)

    def test_pack_complete(self):
        """8 Bit 16×16 paketi üretilir; oyunun bütün çizimleri tek dosyada bulunur."""
        old = MA.PACKS
        with tempfile.TemporaryDirectory() as d:
            MA.PACKS = d
            try:
                MA.build_pack("bit8", 16)
            finally:
                MA.PACKS = old
            out = os.path.join(d, "bit8")
            self.assertLess(len(os.listdir(out)), 8)
            need = {f[:-4] for f in os.listdir(MA.SPR) if f.endswith(".png") and not f.startswith(("ui_", "cube_"))}
            self.assertEqual(need - set(P.Sheet(out).names()), set())


if __name__ == "__main__":
    unittest.main()
