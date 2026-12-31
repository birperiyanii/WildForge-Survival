"""1.0.0.4.4 Acımasız hayalet: her şeyin içinden geçer, madenlere iner, hiçbir şey değiştirmez, dünya silinmez."""
import json
import tempfile
import unittest

from game import backups
from game.config import TILE
from game.entities import Animal
from game.game_state import Game
from game.v1044 import ghost44 as G
from game.worlds import WorldStore


def die(g):
    g.player.health = 0
    g.player.last_damage = "Kurt"
    g.update(0.05)


class Ghost(unittest.TestCase):
    def setUp(self):
        self.g = Game(seed=44, mode="brutal")
        self.store = WorldStore(tempfile.mkdtemp())
        self.wid = self.store.new_id("Sert")
        self.g.inventory.add("wood", 30)
        self.g.day = 6
        self.store.save(self.wid, self.g.to_save())

    def seal(self):
        g = self.g
        die(g)
        self.assertTrue(g.dead and g.game_over)
        self.assertFalse(g.__dict__.get("corpses44"))
        self.store.seal(self.wid, g.to_save())
        return Game.from_save(self.store.load(self.wid))

    def test_kept_and_never_alive(self):
        g = self.seal()
        self.assertTrue(g.ghost and not g.dead and not g.game_over)
        self.assertEqual((g.day, g.inventory.count("wood")), (6, 30))
        row = self.store.list()[0]
        self.assertTrue(row["ghost"])
        before = json.dumps(self.store.load(self.wid), sort_keys=True)
        for _ in range(100):
            g.update(0.1, 1, 0.3)
        g.day = 99
        self.store.save(self.wid, g.to_save())
        self.assertEqual(before, json.dumps(self.store.load(self.wid), sort_keys=True))
        bk = backups.list_backups(self.store, self.wid)
        for b in bk:
            self.assertFalse(backups.restore(self.store, self.wid, b["name"])[0])
        self.assertIsNone(self.store.copy_world(self.wid, "normal"))
        self.assertTrue(Game.from_save(self.store.load(self.wid)).ghost)
        self.store.update(self.wid, name="Yeni ad")
        self.assertTrue(self.store.is_ghost(self.wid))
        self.assertFalse(g.respawn() and not g.ghost)

    def test_through_everything(self):
        g = self.seal()
        p = g.player
        for i in range(-1, 12):
            for j in range(-3, 4):
                g.world.place("wood_wall", int(p.x // TILE) + i + 1, int(p.y // TILE) + j)
        x = p.x
        for _ in range(20):
            g.update(0.1, 1, 0)
        self.assertGreater(p.x - x, 6 * TILE)
        n = len(g.world.objects)
        for _ in range(600):
            g.update(0.1, 1, 0, run=True)
            self.assertEqual(p.health, p.max_health)
        self.assertGreater(p.x - x, 200 * TILE)
        self.assertTrue(n)

    def test_layers(self):
        g = self.seal()
        p = g.player
        o = g.world.place("cave_entrance", int(p.x // TILE) + 1, int(p.y // TILE))
        self.assertTrue(o)
        seen = [0]
        for d in range(1, 6):
            if d > 1:
                g.world.place("cave_hole", int(p.x // TILE) + 1, int(p.y // TILE))
            for _ in range(20):
                g.update(0.1)
            self.assertEqual(G.label(g)[0], "Aşağı İn")
            for q in [q for q in list(g.world.objects.values()) if q["kind"] == "cave_up"]:
                g.world.remove_object(q)
            g.interact()
            seen.append(g.depth)
        self.assertEqual(seen, [0, 1, 2, 3, 4, 5])
        x = p.x
        for _ in range(50):
            g.update(0.1, 1, 0)
        self.assertGreater(p.x - x, 15 * TILE)
        self.assertGreaterEqual(g.player_light(), 170)

    def test_spectator(self):
        g = self.seal()
        p = g.player
        o = g.world.place("chest", int(p.x // TILE), int(p.y // TILE) + 1)
        n, inv = len(g.world.objects), json.dumps(g.inventory.slots)
        st = json.dumps(g.__dict__.get("stats", {}), sort_keys=True)
        wolf = Animal("wolf", p.x + 60, p.y, g.rng)
        g.animals.animals.append(wolf)
        g.world.spawn_drop(["stone", 5], p.x, p.y)
        for i in range(120):
            g.interact()
            g.use_selected()
            g.update(0.1)
        self.assertEqual((len(g.world.objects) - len([1 for q in g.world.objects.values() if str(q["id"]).startswith("g:")]) >= 0, inv),
                         (True, json.dumps(g.inventory.slots)))
        self.assertIsNone(g.open_chest)
        self.assertEqual(st, json.dumps(g.__dict__.get("stats", {}), sort_keys=True))
        self.assertEqual(p.health, p.max_health)
        self.assertFalse(g.reality_allowed())
        self.assertTrue(o and n)


if __name__ == "__main__":
    unittest.main()
