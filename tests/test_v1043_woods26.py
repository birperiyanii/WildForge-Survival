"""1.0.0.4.3: 26 ağaç, 26 ayrı odun ve her odundan bütün yapılar (kullanıcı 2026-12-29 23:19)."""
import itertools
import os
import unittest

from game.game_state import Game
from game.items import ITEMS
from game.nature import NATURE
from game.v1039.blocks import WOOD_PAL

SPR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "sprites")
PIECES = ("wood_floor", "block_wall", "wood_wall", "wood_corner", "wood_window", "wood_door", "wood_roof", "wood_fence", "garden_gate",
          "wood_pillar", "wood_step", "chest", "raft", "boat", "table", "chair", "bed", "shelf", "display_shelf", "pet_bed")


def wood_of(kind):
    return [i for i in NATURE[kind]["drops"] if i in WOOD_PAL]


class Woods26(unittest.TestCase):
    def test_each_tree_has_its_own_wood(self):
        from game.v1043.woods_data import SAPLINGS
        trees = [k for k in SAPLINGS if not k.endswith("43") and k not in ("banana_tree", "tree")]
        got = {}
        for k in trees:
            w = wood_of(k)
            self.assertEqual(len(w), 1, k)
            got[k] = w[0]
        got["tree"] = "linden_wood"
        self.assertEqual(len(got), 26)
        self.assertEqual(len(set(got.values())), 26)
        self.assertEqual(set(got.values()), set(WOOD_PAL))

    def test_pieces_and_icons(self):
        for w in WOOD_PAL:
            self.assertTrue(os.path.exists(os.path.join(SPR, "icon_%s.png" % w)), w)
            for p in PIECES:
                n = p if w == "wood" else "%s__%s" % (p, w)
                self.assertTrue(os.path.exists(os.path.join(SPR, "icon_%s.png" % n)), n)
        for w, p in itertools.product([q for q in WOOD_PAL if q != "wood"], ("raft", "boat", "table", "chair", "bed", "shelf",
                                                                               "display_shelf", "pet_bed")):
            self.assertIn("%s__%s" % (p, w), ITEMS)

    def _cut(self, kind):
        """Ağacı ve kütüğünü oyuncu gibi keser; yere düşen ve çantaya giren odunları döndürür."""
        g = Game(seed=5)
        g.mode = g.mode or "infinite"
        w, px, py = g.world, int(g.player.x // 32), int(g.player.y // 32)
        o = w.obj_at(px + 1, py)
        if o:
            w.remove_object(o)
        o = w.place(kind, px + 1, py)
        got = []
        _d = g.drop_items
        g.drop_items = lambda items, *a, **k: (got.append(dict(items)), _d(items, *a, **k))[1]
        for _ in range(3):
            cur = w.obj_at(px + 1, py)
            if cur is None:
                break
            for _i in range(400):
                k = cur["kind"]
                cur["hp"] = min(cur["hp"], 1)
                g.player.attack_cd = 0
                g.play_time += 1.0
                g.player.stamina = 100
                g._interact_object(cur)
                if w.obj_at(px + 1, py) is not cur or cur["kind"] != k:
                    break
        return [i for d in got for i in d if i in WOOD_PAL]

    def test_plain_tree_and_stump(self):
        for kind, wood in (("tree", "linden_wood"), ("giant_oak", "giant_oak_wood"), ("fir_snow", "fir_wood"), ("small_pine", "pine_wood")):
            got = self._cut(kind)
            self.assertTrue(got, kind)
            self.assertEqual(set(got), {wood}, kind)


if __name__ == "__main__":
    unittest.main()
