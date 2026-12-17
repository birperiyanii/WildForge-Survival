"""v1.1.0: duvarın içinden geçiliyormuş gibi görünme hatası.
Duvarın ön yüzü çizginin 34 px altına sarkar; oyuncunun ayağı bu yüzün içine girmemeli."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("KIVY_NO_ARGS", "1")

from game.config import TILE, PLAYER_RADIUS
from game.game_state import Game
from game.world import BLOCKING_TILES


def clear_spot(g):
    w = g.world
    px, py = int(g.player.x // TILE), int(g.player.y // TILE)
    for d in range(3, 40):
        for tx in range(px - d, px + d):
            for ty in (py - d, py + d):
                if all(w.obj_at(x, y) is None and w.tile_at(x, y) not in BLOCKING_TILES and not w.tile_blocked(x, y)
                       for x in range(tx - 2, tx + 3) for y in range(ty - 2, ty + 3)):
                    return tx, ty
    raise AssertionError("boş alan bulunamadı")


class WallFace(unittest.TestCase):
    def setUp(self):
        self.g = Game(seed=4242)
        self.w = self.g.world
        self.r = PLAYER_RADIUS

    def _wall(self, side):
        tx, ty = clear_spot(self.g)
        self.w.place("wood_wall", tx, ty, side=side)
        return tx, ty

    def test_south_edge_face_is_solid(self):
        tx, ty = self._wall("s")
        x, line = (tx + 0.5) * TILE, ty * TILE
        self.assertTrue(self.w.collides(x, line - 20, self.r))        # ayak ön yüzün içinde: girilemez
        self.assertFalse(self.w.collides(x, line - 23, self.r))       # ön yüzün hemen altı: serbest
        self.assertFalse(self.w.collides(x, line + 16.5, self.r))     # arka taraf eskisi gibi
        self.assertTrue(self.w.collides(x, line + 15, self.r))

    def test_north_edge_face_is_solid(self):
        tx, ty = self._wall("n")
        x, line = (tx + 0.5) * TILE, (ty + 1) * TILE
        self.assertTrue(self.w.collides(x, line - 20, self.r))
        self.assertFalse(self.w.collides(x, line - 23, self.r))

    def test_side_wall_bottom_end(self):
        tx, ty = self._wall("w")
        x, y0 = tx * TILE, ty * TILE
        self.assertTrue(self.w.collides(x, y0 - 20, self.r))          # dikey duvarın alt ucundaki ön yüz
        self.assertFalse(self.w.collides(x, y0 - 23, self.r))
        self.assertFalse(self.w.collides(x + 17, y0 + TILE / 2.0, self.r))   # yanından geçiş daralmadı

    def test_player_can_still_stand_in_room_row(self):
        """Kuzey duvarının altındaki karo hâlâ kullanılabilir (oyuncu karonun alt yarısında durabilir)."""
        tx, ty = self._wall("n")
        self.assertFalse(self.w.collides((tx + 0.5) * TILE, ty * TILE + self.r - 0.5, self.r))


if __name__ == "__main__":
    unittest.main()
