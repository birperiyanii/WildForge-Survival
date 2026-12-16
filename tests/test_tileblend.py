"""Biyom geçişi: baskın komşu kenara taşar, aynı tür komşuda değişiklik yok, karışmayan türler korunur."""
import unittest
from ui.tileblend import chunk_rows, blend_sides


def solid(rgb):
    return [bytes(list(rgb) + [255]) * 16 for _ in range(16)]


TILES = {"grass": [solid((0, 200, 0))], "sand": [solid((230, 200, 120))], "water": [solid((0, 0, 200))]}


def px(buf, n, x, y):
    o = (y * n * 16 + x) * 4
    return tuple(buf[o:o + 3])


class TileBlend(unittest.TestCase):
    def test_same_kind_untouched(self):
        buf = chunk_rows(0, 0, 4, 16, TILES, lambda tx, ty: "grass")
        self.assertTrue(all(px(buf, 4, x, y) == (0, 200, 0) for x in range(64) for y in range(64)))

    def test_dominant_neighbor_spills(self):
        # x>=2 kum (baskın), x<2 çim: çimin sağ kenarına kum taşar, kum karosu değişmez
        buf = chunk_rows(0, 0, 4, 16, TILES, lambda tx, ty: "sand" if tx >= 2 else "grass")
        edge = [px(buf, 4, 31 - d, y) for d in range(3) for y in range(64)]
        self.assertTrue(any(c == (230, 200, 120) for c in edge))
        self.assertTrue(all(px(buf, 4, 16, y) == (0, 200, 0) for y in range(64)))     # şerit dışında çim
        self.assertTrue(all(px(buf, 4, x, y) == (230, 200, 120) for x in range(32, 64) for y in range(64)))

    def test_corner_blend(self):
        # yalnız (2,2) karosu kum: (1,1) çim karosunun sağ-üst köşesine kum taşar
        buf = chunk_rows(0, 0, 4, 16, TILES, lambda tx, ty: "sand" if (tx, ty) == (2, 2) else "grass")
        corner = [px(buf, 4, 31 - dx, 31 - dy) for dx in range(2) for dy in range(2)]
        self.assertTrue(any(c == (230, 200, 120) for c in corner))
        self.assertEqual(px(buf, 4, 16, 16), (0, 200, 0))

    def test_water_not_blended(self):
        self.assertEqual(blend_sides("grass", {"l": "water"}), [])        # su karaya taşmaz
        self.assertEqual(blend_sides("water", {"l": "sand"}), [("l", "sand")])   # kıyı: kara suya taşar
        self.assertEqual(blend_sides("deep", {"l": "water"}), [("l", "water")])  # sığ su derine yumuşak geçer


if __name__ == "__main__":
    unittest.main()
