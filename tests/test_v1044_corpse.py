"""1.0.0.4.4 ceset: ölünce kalır, eşyalar içinde, pencereden alınır, yalnız sahibi, harita işareti, kayıt, her kat ve deniz."""
import json
import unittest

from game.config import TILE
from game.game_state import Game
from game.modes import CATEGORIES, options_for_mode, rules_for
from game.v1044 import corpse44 as C
from tests.test_multiplayer import clear_around
from tests.test_v1040_mp import Party


def ready(g):
    g.inventory.slots[:] = [None] * g.inventory.size
    g.hotbar_index = 9
    g.animals.animals[:] = []
    clear_around(g, g.player.x, g.player.y, 6)
    g.inventory.slots[0] = ["berry", 7]
    g.inventory.slots[1] = ["iron_sword", 1, 77, {"md": 200}]
    g.equipment["head"] = ["iron_helmet", 1, 33]


def die(g):
    g.player.health = 0
    g.player.last_damage = "Deneme"
    g._die()


class Corpse(unittest.TestCase):
    def setUp(self):
        self.g = Game(seed=44, mode="normal")
        ready(self.g)

    def test_rule(self):
        self.assertTrue(rules_for("normal", {"cheats_on": "off"})["corpse_recover"])
        self.assertFalse(rules_for("normal", {"corpse_recover": "off"})["corpse_recover"])
        self.assertFalse(rules_for("easy")["corpse_recover"])
        self.assertIn("corpse_recover", dict((k, v) for k, _n, v in CATEGORIES)["game"])
        self.assertIn("corpse_recover", options_for_mode("normal"))

    def test_die_take(self):
        g = self.g
        n = len(g.world.drops)
        x, y = g.player.x, g.player.y
        die(g)
        c = C.rows(g)[0]
        self.assertEqual(len(g.world.drops), n)
        self.assertEqual((len(c["items"]), c["own"]), (3, "host"))
        self.assertEqual([m["kind"] for m in g.map_markers if m["kind"] == "corpse"], ["corpse"])
        self.assertIn("cesedinde", g.corpse_note)
        g.respawn()
        g.player.x, g.player.y = x + 10, y
        self.assertEqual(g.context_action(), "interact")
        g.player.action_cd = 0
        g.interact()
        self.assertEqual(g.ui_request, ("corpse44", c["id"]))
        i = [e for e, _s in c["items"]].index("head")
        self.assertFalse(g.do43("corpse_take", c["id"], i, "berry"))            # liste değiştiyse yanlış eşya gelmez
        self.assertTrue(g.do43("corpse_take", c["id"], i, "iron_helmet"))
        self.assertEqual(g.equipment["head"], ["iron_helmet", 1, 33])
        self.assertTrue(g.do43("corpse_take", c["id"], -1, ""))
        self.assertIn(["iron_sword", 1, 77, {"md": 200}], g.inventory.slots)
        self.assertEqual((C.rows(g), [m for m in g.map_markers if m["kind"] == "corpse"]), ([], []))

    def test_ash_curse(self):
        """Kül Laneti: lanetli eşya yok olur, cesede girmez; öbürleri cesettedir."""
        from game.v1043.enchant import ench_of
        g = self.g
        g.inventory.slots[2] = ["iron_axe", 1, 60, {"ench": {"ash_curse": 1}}]
        g.equipment["chest"] = ["iron_chest", 1, 40, {"ench": {"ash_curse": 1}}]
        self.assertTrue(ench_of(g.inventory.slots[2]).get("ash_curse"))
        die(g)
        ids = [i[0] if isinstance(i, (list, tuple)) else i["item"][0] for i in C.rows(g)[0]["items"]]
        self.assertEqual(len(ids), 3, ids)
        self.assertFalse([i for i in ids if i in ("iron_axe", "iron_chest")])
        self.assertIsNone(g.equipment.get("chest"))
        self.assertIn("Kül Laneti 2 eşyanı", g.corpse_note)

    def test_full_bag_and_far(self):
        g = self.g
        x, y = g.player.x, g.player.y
        die(g)
        g.respawn()
        c = C.rows(g)[0]
        g.player.x, g.player.y = x + 9 * TILE, y
        self.assertFalse(g.do43("corpse_take", c["id"], -1, ""))
        g.player.x = x
        g.inventory.slots[:] = [["stone", 50]] * g.inventory.size
        g.equipment["head"] = ["leather_cap", 1, 5]
        self.assertFalse(g.do43("corpse_take", c["id"], -1, ""))
        self.assertEqual(len(c["items"]), 3)
        g.inventory.slots[3] = None
        g.do43("corpse_take", c["id"], -1, "")
        self.assertEqual(len(c["items"]), 2)

    def test_save(self):
        g = self.g
        die(g)
        die(g)                                                                   # ikinci ceset boş, işareti yok
        self.assertEqual(len(C.rows(g)), 2)
        h = Game.from_save(json.loads(json.dumps(g._to_save())))
        self.assertEqual(C.rows(h), json.loads(json.dumps(C.rows(g))))
        self.assertEqual(len([m for m in h.map_markers if m["kind"] == "corpse"]), 1)
        h.day += 1
        C.tidy(h)
        self.assertEqual(len(C.rows(h)), 1)

    def test_stages(self):
        g = self.g
        die(g)
        c = C.rows(g)[0]
        seen = []
        for d in (0, .9, 1.1, 2.9, 3.1, 40):
            c["t"] = C.now(g) - d
            seen.append(C.stage(g, c))
        self.assertEqual(seen, [1, 1, 2, 2, 3, 3])
        g.respawn()
        g.update(.05)
        self.assertEqual([m["icon"] for m in g.map_markers if m["kind"] == "corpse"], ["ceset3"])
        self.assertEqual(len(c["items"]), 3)

    def test_layers_water_lava(self):
        from game.world import DEEP, LAVA
        g = self.g
        for d in (0, 3):
            g.depth = d
            die(g)
            self.assertEqual(C.rows(g)[-1]["layer"], d)
        g.depth = 0
        t = g.world.tile_at
        tx, ty = int(g.player.x // TILE), int(g.player.y // TILE)
        g.world.tile_at = lambda x, y: DEEP
        self.assertEqual(C._spot(g, g.player.x, g.player.y), (g.player.x, g.player.y))
        g.world.tile_at = lambda x, y: LAVA if abs(x - tx) < 2 and abs(y - ty) < 2 else t(x, y)
        x, y = C._spot(g, g.player.x, g.player.y)
        self.assertNotEqual(g.world.tile_at(int(x // TILE), int(y // TILE)), LAVA)
        del g.world.tile_at

    def test_other_rules(self):
        g = self.g
        g.inventory.slots[4] = ["wish_stone", 1]
        g._drop_on_death()
        self.assertEqual(C.rows(g), [])                                         # Dilek Taşı eşyaları korur
        self.assertEqual(g.inventory.slots[0], ["berry", 7])
        h = Game(seed=44, mode="brutal")
        ready(h)
        die(h)
        self.assertEqual((C.rows(h), h.game_over), ([], True))


class Mp(unittest.TestCase):
    def test_owner(self):
        pt = Party(2)
        try:
            g, c, o = pt.g, pt.cg["Ayşe"], pt.cg[[n for n in pt.cg if n != "Ayşe"][0]]
            a = next(q for q in g.all_actors() if q.name == "Ayşe")
            pt.until(lambda: c.remote_players)
            with g.acting(a):
                g.inventory.slots[:] = [None] * g.inventory.size
                g.inventory.slots[0] = ["berry", 7]
                g.equipment["head"] = ["iron_helmet", 1, 33]
                x, y = g.player.x, g.player.y
                g._drop_on_death()
                g.inventory._changed()
            q = C.rows(g)[0]
            self.assertEqual(q["own"], "tok-Ayşe")
            self.assertTrue(pt.until(lambda: C.rows(c) and C.rows(o), 8))
            self.assertEqual((C.rows(c)[0]["mine"], C.rows(o)[0]["mine"]), (True, False))
            self.assertEqual([len([m for m in z.map_markers if m["kind"] == "corpse"]) for z in (g, c, o)], [0, 1, 0])
            self.assertTrue(pt.until(lambda: C.items_of(c, q["id"]), 8))
            self.assertEqual(c.context_action(), "interact")
            g.player.x, g.player.y = x, y                                        # kurucu da açamaz
            self.assertFalse(g.do43("corpse_take", q["id"], -1, ""))
            g.player.action_cd = 0
            g.interact()
            self.assertIsNone(g.ui_request)
            self.assertIn("yalnız o alabilir", g.messages[-1][0])
            c.interact()
            self.assertTrue(pt.until(lambda: c.ui_request is not None, 8))
            self.assertEqual(tuple(c.ui_request), ("corpse44", q["id"]))
            c.do43("corpse_take", q["id"], -1, "")
            self.assertTrue(pt.until(lambda: c.inventory.count("berry") == 7 and not C.rows(c) and not C.rows(o), 8))
            self.assertEqual((c.equipment.get("head") or [None])[0], "iron_helmet")
            self.assertEqual([m for m in c.map_markers if m["kind"] == "corpse"], [])
        finally:
            pt.close()


if __name__ == "__main__":
    unittest.main()
