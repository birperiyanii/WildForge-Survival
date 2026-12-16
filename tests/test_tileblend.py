"""v1.0.0 organik biyom geçişi: sınır karo çizgisinde düz değil kıvrımlıdır, iki taraf da karışır, sınırdan
uzak pikseller değişmez, aynı tür komşuda hiçbir şey değişmez, karışmayan türler (dağ yüzü, lav) korunur."""
import unittest
from ui.tileblend import chunk_rows, blend_sides


def solid(rgb):
    return [bytes(list(rgb) + [255]) * 16 for _ in range(16)]


G, S = (0, 200, 0), (230, 200, 120)
TILES = {"grass": [solid(G)], "sand": [solid(S)], "water": [solid((0, 0, 200))], "lava": [solid((250, 80, 0))]}


def px(buf, n, x, y):
    o = (y * n * 16 + x) * 4
    return tuple(buf[o:o + 3])


class TileBlend(unittest.TestCase):
    def test_same_kind_untouched(self):
        buf = chunk_rows(0, 0, 4, 16, TILES, lambda tx, ty: "grass")
        self.assertTrue(all(px(buf, 4, x, y) == G for x in range(64) for y in range(64)))

    def test_boundary_is_organic_and_both_sides_mix(self):
        n = 8
        buf = chunk_rows(0, 0, n, 16, TILES, lambda tx, ty: "sand" if tx >= 4 else "grass")
        W = n * 16
        bx = []                                       # her satırda çimden kuma ilk geçiş sütunu
        for y in range(W):
            row = [px(buf, n, x, y) for x in range(W)]
            bx.append(next(i for i, c in enumerate(row) if c == S))
        self.assertGreater(max(bx) - min(bx), 6)      # sınır düz bir çizgi değil
        self.assertTrue(any(b < 64 for b in bx) and any(b > 64 for b in bx))   # iki tarafa da taşar
        self.assertTrue(all(px(buf, n, 2, y) == G for y in range(W)))         # uzak çim değişmez
        self.assertTrue(all(px(buf, n, W - 3, y) == S for y in range(W)))     # uzak kum değişmez

    def test_single_tile_rounded(self):
        buf = chunk_rows(0, 0, 4, 16, TILES, lambda tx, ty: "sand" if (tx, ty) == (1, 1) else "grass")
        sand = sum(1 for x in range(64) for y in range(64) if px(buf, 4, x, y) == S)
        self.assertTrue(40 < sand < 256 + 120)       # tek karo yuvarlanır (ne kaybolur ne şişer)

    def test_non_blending_kinds_kept(self):
        buf = chunk_rows(0, 0, 4, 16, TILES, lambda tx, ty: "lava" if tx >= 2 else "grass")
        self.assertTrue(all(px(buf, 4, x, y) == (250, 80, 0) for x in range(32, 64) for y in range(64)))
        self.assertTrue(all(px(buf, 4, x, y) == G for x in range(0, 32) for y in range(64)))

    def test_old_api_kept(self):
        self.assertEqual(blend_sides("water", {"l": "sand"}), [("l", "sand")])


if __name__ == "__main__":
    unittest.main()
