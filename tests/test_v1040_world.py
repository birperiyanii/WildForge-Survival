"""1.0.0.4: göktaşı, ışınlanma ağı ve beş yeni zemin eşyası."""
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from game.game_state import Game  # noqa: E402
from game.items import ITEMS  # noqa: E402
from game import biomes as B  # noqa: E402
from test_v1040_temper import world  # noqa: E402


class Meteor(unittest.TestCase):
    def test_fall_crater_heat_and_save(self):
        g = world()
        sp = g.meteor_spot(g.player.x, g.player.y)
        self.assertIsNotNone(sp)
        g.meteor_start(*sp)
        for _ in range(80):
            g.update(0.1)
        tx, ty = sp
        self.assertEqual(g.met40()["fall"], [])
        self.assertEqual(g.surface.obj_at(tx, ty)["kind"], "meteor_core")
        self.assertLess(g.terrain().h(tx + 2, ty), g.terrain().h(tx + 4, ty) + 1)
        for i in range(-5, 6):                                # içinden çıkılabilir: komşu fark en çok 1
            for j in range(-5, 6):
                h = g.terrain().h(tx + i, ty + j)
                if (i, j) != (0, 0):
                    self.assertTrue(any(abs(h - g.terrain().h(*n)) <= 1 for n in g.terrain().neighbors(tx + i, ty + j)))
        kinds = {o["kind"] for o in g.surface.objects.values() if abs(o["tx"] - tx) < 5 and abs(o["ty"] - ty) < 5}
        self.assertTrue(any(k.startswith("ore_") for k in kinds), kinds)
        self.assertTrue(any(m["kind"] == "meteor" for m in g.map_markers))
        g.player.x, g.player.y = (tx + 2.5) * 32, (ty + 0.5) * 32
        hp = g.player.health = 100.0
        g.player.invuln = 0
        g.meteor_second()
        self.assertLess(g.player.health, hp)
        g2 = Game.from_save(json.loads(json.dumps(g.to_save())))
        self.assertEqual([c[:2] for c in g2.met40()["craters"]], [list(sp)])
        for _ in range(700):
            g2.meteor_second()
        self.assertEqual(g2.met40()["craters"][0][2], 0.0)
        self.assertNotIn(B.CRACKED, {g2.surface.tile_at(tx + i, ty + j) for i in range(-3, 4) for j in range(-3, 4)})

    def test_never_on_player_buildings(self):
        g = world()
        px, py = int(g.player.x // 32), int(g.player.y // 32)
        for i in range(-40, 41, 5):
            for j in range(-40, 41, 5):
                if g.world.can_place("chest", px + i, py + j):
                    g.world.place("chest", px + i, py + j)
        sp = g.meteor_spot(g.player.x, g.player.y)
        if sp:
            for o in g.world.objects.values():
                if o["kind"] == "chest":
                    self.assertTrue(max(abs(o["tx"] - sp[0]), abs(o["ty"] - sp[1])) > 5)

    def test_schedule_falls_by_itself(self):
        g = world()
        g.met40()["next"] = 0
        for _ in range(12):
            g.meteor_second()
            if g.met40()["fall"]:
                break
            g.met40()["next"] = 0
        self.assertTrue(g.met40()["fall"])


class Teleport(unittest.TestCase):
    def test_network(self):
        g = world()
        px, py = int(g.player.x // 32), int(g.player.y // 32)
        g.inventory.add("tp_station", 2)
        a = g.world.place("tp_station", px + 1, py)
        b = g.world.place("tp_station", px + 7, py + 3)
        g.get_layer(2).carve_landing(px + 20, py, 2)
        c = g.get_layer(2).place("tp_station", px + 20, py)
        g.player.dir, g.player.facing = "right", (1, 0)
        g.player.action_cd = 0
        g.interact()
        self.assertEqual(g.ui_request, ("teleport", a["id"]))
        rows = g.tp_rows(a)
        self.assertEqual(len(rows), 2)
        self.assertEqual(len({r[1] for r in rows} | {a["data"]["tp"]}), 3)
        self.assertFalse(g.tp_go(a, rows[0][0]))                 # enerji yok
        g.inventory.add("crystal_shard", 9)
        self.assertEqual(g.tp_fill(a, "crystal_shard", 9), 5)
        self.assertEqual((a["data"]["e"], g.inventory.count("crystal_shard")), (100, 4))
        self.assertTrue(g.tp_go(a, rows[0][0]))
        self.assertLess(abs(g.player.x - (b["tx"] + 0.5) * 32) + abs(g.player.y - (b["ty"] + 0.5) * 32), 80)
        self.assertEqual(a["data"]["e"], 100 - rows[0][5])
        g.tp_fill(b, "crystal_shard", 4)
        self.assertTrue(g.tp_go(b, "2:%d:%d" % (c["tx"], c["ty"])))
        self.assertEqual(g.depth, 2)
        self.assertFalse(g.world.collides(g.player.x, g.player.y, g.player.radius))
        self.assertTrue(g.tp_rename(c, "Derin"))
        g2 = Game.from_save(json.loads(json.dumps(g.to_save())))
        o = next(o for d, o in g2.tp_index() if d == 2)
        self.assertEqual(o["data"]["tp"], "Derin")
        g.world.remove_object(c)
        self.assertEqual(len(g.tp_index()), 2)

    def test_recipe_and_icon(self):
        from game.recipes import RECIPE_BY_ID
        for i in RECIPE_BY_ID["tp_station"]["needs"]:
            self.assertIn(i, ITEMS)


class GroundItems(unittest.TestCase):
    def test_dig_and_put_back(self):
        from game.v1040.digloot import raise_tiles, NEW
        for item, tile in raise_tiles().items():
            g = world()
            px, py = int(g.player.x // 32), int(g.player.y // 32)
            x, y = px + 1, py
            g.world.set_tile(x, y, tile)
            g.player.dir, g.player.facing = "right", (1, 0)
            g.inventory.slots[0] = ["shovel", 1, 999]
            g.hotbar_index = 0
            for _ in range(12):
                g.player.action_cd = 0
                g.health.stamina = 100
                g.interact()
                if g.terrain().h(x, y) < 0:
                    break
            self.assertEqual(g.inventory.count(item), 1, item)
            i = next(k for k, s in enumerate(g.inventory.slots) if s and s[0] == item)
            g.inventory.slots[0], g.inventory.slots[i] = g.inventory.slots[i], None
            g.inventory.add(item, 1)
            for want in (0, 1):
                g.player.action_cd = 0
                g.interact()
                self.assertEqual((g.terrain().h(x, y), g.world.tile_at(x, y)), (want, tile), item)
            self.assertEqual(ITEMS[item]["name"], NEW.get(item, ("Tozlu Kar",))[0])
            g.inventory.slots[0] = ["shovel", 1, 999]
            for _ in range(12):
                g.player.action_cd = 0
                g.interact()
                if g.terrain().h(x, y) == 0:
                    break
            self.assertEqual(g.inventory.count(item), 1, item)


if __name__ == "__main__":
    unittest.main()
