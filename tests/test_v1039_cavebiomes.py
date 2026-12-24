"""1.0.0.3.9 maden katı biyomları (kullanıcı onayı: her katta 5 yeni biyom)."""
import collections
import unittest

from game.game_state import Game
from game.underground import CaveLayer
from game import biomes as B
from game import world as W
from game.v1039 import cavebiomes as CB
from game.v1039 import creatures as CR


class CaveBiomes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.g = Game(seed=12345)

    def test_five_per_layer(self):
        self.assertEqual(sorted(len(v) for v in CB.LAYER_BIOMES.values()), [5] * 5)
        names = {B.BIOMES[b]["name"] for v in CB.LAYER_BIOMES.values() for b in v}
        for n in ("Kök Mağarası", "Kil Tünelleri", "Tuz Mağarası", "Sessiz Göl", "Taşlaşmış Orman",
                  "Yıldız Kuyusu", "Kadim Volkan Ağzı"):
            self.assertIn(n, names)

    def test_biomes_appear_and_floors(self):
        for d in range(1, 6):
            lay = CaveLayer(self.g.seed, d, self.g.world)
            seen = collections.Counter()
            for x in range(-700, 700, 9):
                for y in range(-700, 700, 9):
                    seen[lay.biome_at(x, y)] += 1
            for bid in CB.LAYER_BIOMES[d]:
                self.assertGreater(seen[bid], 20, bid)
            bid = CB.LAYER_BIOMES[d][0]
            ok = 0
            for x in range(-700, 700, 5):
                for y in range(-700, 700, 5):
                    if lay.biome_at(x, y) == bid and lay.gen_tile(x, y) in B.BIOMES[bid]["ground"]:
                        ok += 1
            self.assertGreater(ok, 30, bid)

    def test_new_objects_registered(self):
        for k in CB.NEW_NATURE:
            self.assertIn(k, W.OBJ_SPECS)
        self.assertIn("star_shard_rock", W.GLOW_KINDS)
        for t in CB.FLOOR_INFO:
            self.assertIn(t, B.TILE_INFO)
            self.assertFalse(B.TILE_INFO[t][1])

    def test_no_aggro_biomes(self):
        self.assertIn("underground_garden", CR.NO_AGGRO)
        self.assertIn("silent_lake", CR.NO_AGGRO)

    def test_lava_biome_has_lava(self):
        lay = CaveLayer(self.g.seed, 5, self.g.world)
        n = 0
        for x in range(-700, 700, 4):
            for y in range(-700, 700, 4):
                if lay.biome_at(x, y) == "molten_core" and lay.gen_tile(x, y) == B.LAVA:
                    n += 1
        self.assertGreater(n, 50)


if __name__ == "__main__":
    unittest.main()
