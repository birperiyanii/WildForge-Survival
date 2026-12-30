"""1.0.0.4.4 ışıklar: Sonsuz Fener, başa takılan Madenci Feneri, Aydınlatma yuvası, siste görüş, eski kayıt, çok oyunculu."""
import unittest

from game.config import TILE
from game.game_state import Game
from game.items import ITEMS
from game.v1038_kit import KIT_INDEX, KIT_NAMES, accepts
from game.v1044 import lights44 as L
from tests.test_multiplayer import clear_around
from tests.test_v1040_mp import Party

I = KIT_INDEX["light"]


class Lights(unittest.TestCase):
    def setUp(self):
        self.g = g = Game(seed=44)
        g.inventory.slots[:] = [None] * g.inventory.size
        g.hotbar_index = 9
        clear_around(g, g.player.x, g.player.y, 6)
        g.time = 0.5
        g.darkness = lambda: 0.0

    def dark(self):
        self.g.darkness = lambda: 0.9

    def test_slot(self):
        self.assertEqual(KIT_NAMES["light"], "Aydınlatma")
        self.assertTrue(accepts("light", "torch") and accepts("light", "endless_lantern"))
        self.assertFalse(accepts("light", "miner_lantern"))
        self.assertEqual(self.g.equip_slot_for("miner_lantern"), "head")
        self.assertIsNone(self.g.kit_slot_for("miner_lantern"))

    def test_endless(self):
        g = self.g
        g.inventory.slots[0] = ["endless_lantern", 1]
        g.hotbar_index = 0
        self.assertLess(g.player_light(), 100)              # gündüz açıkta yanmaz
        self.dark()
        self.assertEqual(g.player_light(), L.HAND_R)
        for _ in range(3000):
            g.update(1 / 20.0)
        self.assertEqual(g.inventory.slots[0][:2], ["endless_lantern", 1])
        self.assertTrue(len(g.inventory.slots[0]) < 3 or not g.inventory.slots[0][2] or g.inventory.slots[0][2] > 0)
        g.hotbar_index = 9
        self.assertLess(g.player_light(), 100)
        self.assertNotEqual(g.kit_put(0, "light"), False)   # elde tutmadan, Aydınlatma yuvasından
        self.assertEqual(g.player_light(), L.HAND_R)
        g.depth = 1                                         # madende dar, kaskla birlikte büyük olan geçerli
        self.assertEqual(g.player_light(), L.HAND_IN)
        g.equipment["head"] = ["miner_lantern", 1]
        self.assertEqual(g.player_light(), L.HEAD_R)
        g.depth = 0
        self.assertEqual(g.player_light(), L.HAND_R)

    def test_head(self):
        g = self.g
        helm = next(k for k, v in ITEMS.items() if v.get("slot") == "head" and v.get("defense", 0) > 0)
        g.inventory.slots[0] = [helm, 1, 50]
        g.inventory.slots[1] = ["miner_lantern", 1]
        g.equip(0)
        g.equip(1)
        self.assertEqual(g.equipment["head"][0], "miner_lantern")
        self.assertEqual(g.inventory.count(helm), 1)        # miğfer çantaya döndü
        self.dark()
        self.assertLess(g.player_light(), 100)              # gece açıkta yanmaz
        tx, ty = int(g.player.x // TILE), int(g.player.y // TILE)
        roof = next(k for k in ("wood_roof", "roof_wood", "roof") if k in __import__("game.world", fromlist=["x"]).OBJ_SPECS)
        g.world.place(roof, tx, ty)
        self.assertEqual(g.player_light(), L.HEAD_R)        # çatı altında yanar
        g.world.remove_object(g.world.roof_at(tx, ty))
        self.assertLess(g.player_light(), 100)
        g.depth = 1
        self.assertEqual(g.player_light(), L.HEAD_R)
        g.depth = 0
        h = Game.from_save(g.to_save())
        self.assertEqual(h.equipment["head"][0], "miner_lantern")
        g.unequip("head")
        self.assertEqual(g.inventory.count("miner_lantern"), 1)

    def test_old_save(self):
        """Eski dünyada Işık yuvasında duran Madenci Feneri kaybolmaz: çantaya, yer yoksa yere."""
        for full in (False, True):
            g = Game(seed=45)
            g.kit.slots[I] = ["miner_lantern", 1, 120]
            g.inventory.slots[:] = [["stone", 1] if full else None for _ in range(g.inventory.size)]
            if full:
                g.inventory.slots[:] = [["iron_sword", 1, 50] for _ in range(g.inventory.size)]
            d = g.to_save()
            h = Game.from_save(d)
            self.assertIsNone(h.kit.slots[I])
            for _ in range(3):
                h.update(0.05)
            n = h.inventory.count("miner_lantern") + sum(q["n"] for q in drops(h, "miner_lantern"))
            self.assertEqual(n, 1, "dolu" if full else "boş")

    def test_fog(self):
        g = self.g
        g.zone39 = lambda *a: "fog"
        self.assertEqual(L.fog_tiles(g), 4.5)
        g.inventory.slots[0] = ["torch", 1, ITEMS["torch"].get("durability", 1)]
        g.inventory.slots[1] = ["endless_lantern", 1]
        g.hotbar_index = 0
        self.assertEqual(L.fog_tiles(g), 6.5)
        g.hotbar_index = 1
        self.assertEqual(L.fog_tiles(g), 9.0)
        self.assertTrue(L.lit(g, "endless_lantern"))        # siste gündüz de yanar
        self.assertFalse(g._fog_cleared())
        g.buffs["light"] = 60
        self.assertTrue(g._fog_cleared())


def drops(g, it):
    ds = g.world.drops
    ds = ds.values() if isinstance(ds, dict) else ds
    return [d for d in ds if it in str(d)]


class Guest(unittest.TestCase):
    def test_guest(self):
        pt = Party(1)
        try:
            g, c = pt.g, pt.cg["Ayşe"]
            a = next(q for q in g.all_actors() if q.name == "Ayşe")
            pt.until(lambda: c.remote_players)
            with g.acting(a):
                g.inventory.slots[:] = [None] * g.inventory.size
                g.inventory.slots[0] = ["miner_lantern", 1]
                g.inventory.slots[1] = ["endless_lantern", 1]
                g.inventory._changed()
            self.assertTrue(pt.until(lambda: c.inventory.count("endless_lantern") == 1, 8))
            c.equip(0)
            self.assertTrue(pt.until(lambda: (c.equipment.get("head") or [None])[0] == "miner_lantern", 8))
            c.kit_put(1, "light")
            self.assertTrue(pt.until(lambda: (c.kit.slots[I] or [None])[0] == "endless_lantern", 8))
            g.darkness = c.darkness = lambda: 0.9
            self.assertEqual(c.player_light(), L.HAND_R)
            rp = lambda: next((q for q in g.remote_players.values()), None)
            self.assertTrue(pt.until(lambda: rp() and rp().light44 == L.HAND_R, 8))     # kurucu, misafirin ışığını görür
        finally:
            pt.close()


if __name__ == "__main__":
    unittest.main()
