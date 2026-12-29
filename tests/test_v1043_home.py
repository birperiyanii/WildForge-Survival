"""1.0.0.4.3: Kâşif Pusulası tarifi, Yakut Soba ve Serinletici'nin 7x7 kapalı oda sınırı."""
import unittest

import game.game_state as GS
from game.config import TILE
from game.items import ITEMS
from game.world import GRASS
from game.recipes import RECIPES
from game.v1043.mech43 import room_air


class Home43(unittest.TestCase):
    def room(self, w=6, h=6, door="closed"):
        """w×h iç alanlı kapalı oda; sol üst iç kare (x0, y0)."""
        from game.v1039.blocks import BLOCK
        g = GS.Game(seed=5)
        px, py = int(g.player.x // TILE), int(g.player.y // TILE)
        wd = g.world
        for y in range(py - 2, py + h + 3):
            for x in range(px - 2, px + w + 3):
                o = wd.obj_at(x, y)
                if o:
                    wd.remove_object(o)
                wd.set_tile(x, y, GRASS)
        for y in range(py - 1, py + h + 1):
            for x in range(px - 1, px + w + 1):
                if x in (px - 1, px + w) or y in (py - 1, py + h):
                    k = "wood_door" if (x, y) == (px, py + h) else BLOCK
                    o = wd.place(k, x, y)
                    if k == "wood_door":
                        o["state"] = door
        g.mode = "survival"
        return g, px, py

    def at(self, g, x, y):
        g.player.x, g.player.y = (x + .5) * TILE, (y + .5) * TILE
        return room_air(g)

    def test_compass(self):
        r = [r for r in RECIPES if r["out"] == "explorer_compass"]
        self.assertEqual(len(r), 1)
        self.assertEqual(r[0]["needs"], {"iron_ingot": 2, "gold_ingot": 1, "glass": 1})
        self.assertEqual(r[0]["station"], "workbench")
        self.assertTrue(all(k in ITEMS for k in r[0]["needs"]))

    def test_room_only(self):
        g, x, y = self.room()
        g.world.place("ruby_stove", x + 1, y + 1)
        self.assertEqual(self.at(g, x + 2, y + 2), (True, False))
        self.assertEqual(self.at(g, x + 4, y + 4), (True, False))      # 3 kare ötesi: 7x7 içinde
        self.assertEqual(self.at(g, x + 5, y + 5), (False, False))     # 4 kare ötesi: aynı oda ama dışında
        self.assertEqual(self.at(g, x - 2, y + 1), (False, False))     # duvarın öte yanı

    def test_open_door_stops(self):
        g, x, y = self.room()
        g.world.place("ruby_stove", x + 1, y + 1)
        d = g.world.obj_at(x, y + 6)
        self.assertEqual(d["kind"], "wood_door")
        d["state"] = "open"
        self.assertEqual(self.at(g, x + 2, y + 2), (False, False))
        d["state"] = "closed"
        self.assertEqual(self.at(g, x + 2, y + 2), (True, False))

    def test_cooler_and_open_air(self):
        g, x, y = self.room()
        g.world.place("cooler43", x + 2, y + 2)
        self.assertEqual(self.at(g, x + 1, y + 1), (False, True))
        g.update_status()
        self.assertTrue(g.player.cool43)
        self.at(g, x - 2, y + 2)
        g.update_status()
        self.assertFalse(g.player.cool43)
        self.assertIn("7x7", ITEMS["ruby_stove"]["desc"])
        self.assertIn("7x7", ITEMS["cooler43"]["desc"])


if __name__ == "__main__":
    unittest.main()
