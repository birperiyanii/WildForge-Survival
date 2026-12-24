"""1.0.0.4: kullanıcının 1.0.0.3.9'da bulduğu 5 hata (2026-12-24 22:47)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from game.config import TILE  # noqa: E402
from game.game_state import Game  # noqa: E402
from game.v1040 import feedback as F  # noqa: E402


def flat(g, r=4):
    p = g.player
    x, y = int(p.x // TILE), int(p.y // TILE)
    for i in range(-r, r + 1):
        for j in range(-r, r + 1):
            o = g.world.obj_at(x + i, y + j)
            if o:
                g.world.remove_object(o)
            g.terrain().over[(x + i, y + j)] = 0
    p.x, p.y = (x + 0.5) * TILE, (y + 0.5) * TILE
    p.dir, p.facing = "right", (1, 0)
    return x, y


def hold(g, it, n=1):
    g.inventory.slots[0] = [it, n, 100] if it in ("shovel", "pickaxe") else [it, n]
    g.hotbar_index = 0


class Fixes(unittest.TestCase):
    def test_dig_target_shown(self):
        g = Game(seed=5)
        x, y = flat(g)
        hold(g, "shovel")
        self.assertEqual(F.dig_target(g), (x + 1, y, "dig", 0))
        g.terrain().over[(x + 1, y)] = -2
        self.assertEqual(F.dig_target(g)[2], "no")
        hold(g, "pickaxe")
        self.assertEqual(F.dig_target(g)[2:], ("dig", -2))
        hold(g, "dirt", 3)
        self.assertEqual(F.dig_target(g)[2], "raise")
        g.inventory.slots[0] = None
        self.assertIsNone(F.dig_target(g))

    def test_dig_target_is_where_it_digs(self):
        g = Game(seed=5)
        flat(g)
        hold(g, "shovel")
        q = F.dig_target(g)
        for _ in range(4):
            g.player.action_cd = 0
            g.interact()
            if g.terrain().h(q[0], q[1]) == -1:
                break
        self.assertEqual(g.terrain().h(q[0], q[1]), -1)

    def test_step_feel(self):
        g = Game(seed=5)
        x, y = flat(g)
        g.terrain().over[(x + 1, y)] = -1
        p = g.player
        for _ in range(30):
            g._move_player(1 / 30.0, 1, 0)
            if int(p.x // TILE) == x + 1:
                break
        self.assertEqual(p.step40[0], -1)
        self.assertIn("step_down", g.sounds)
        x0 = p.x
        g._move_player(1 / 30.0, 0.0, -0.0001)
        p.step40 = [1, F.STEP_T]
        g._move_player(1 / 30.0, -1, 0)
        slow = abs(p.x - x0)
        for _ in range(20):
            g._move_player(1 / 30.0, 0, 0)
        self.assertIsNone(p.step40)
        x0 = p.x
        g._move_player(1 / 30.0, 1, 0)
        self.assertLess(slow, abs(p.x - x0) * 0.75)

    def test_fall_and_climb_back_with_anything_in_hand(self):
        for mode in ("infinite", "creative"):
            for it in ("shovel", "pickaxe", "ladder", "support_beam", "torch", "berry", None):
                g = Game(seed=5, mode=mode)
                x, y = flat(g)
                g.terrain().over[(x + 1, y)] = -4
                hold(g, "pickaxe")
                g.interact()
                self.assertEqual(g.depth, 1)
                if it:
                    hold(g, it, 2)
                else:
                    g.inventory.slots[0] = None
                g.play_time += 2
                g.player.action_cd = 0
                self.assertEqual(g.find_target_object()["kind"], "cave_up")
                self.assertEqual(g.context_action(), "interact")
                g.interact()
                self.assertEqual(g.depth, 0, (mode, it))
                p = g.player                                # yüzeyde serbestçe yürüyebilir
                x0 = p.x
                for _ in range(20):
                    g._move_player(1 / 30.0, -1, 0)
                self.assertLess(p.x, x0 - 20)

    def test_rope_glows_after_reload(self):
        g = Game(seed=5)
        x, y = flat(g)
        g.terrain().over[(x + 1, y)] = -4
        hold(g, "pickaxe")
        g.interact()
        o = g.world.obj_at(x + 1, y)
        self.assertIn(o["id"], g.world.glows)
        g2 = Game.from_save(g.to_save())
        self.assertIn(o["id"], g2.world.glows)

    def test_creative_layer_teleport(self):
        g = Game(seed=5, mode="creative")
        for d in (1, 3, 5, 2, 0):
            self.assertTrue(g.reality_teleport(40, -25, layer=d))
            self.assertEqual(g.depth, d)
            self.assertFalse(g.world.collides(g.player.x, g.player.y, g.player.radius))
            g.update(0.05)
        s = Game(seed=5)
        self.assertFalse(s.reality_teleport(4, 4, layer=2))
        self.assertEqual(s.depth, 0)

    def test_every_blocking_thing_has_a_drawing(self):
        root = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")
        from game.nature import NATURE
        special = {"cave_entrance"}
        base = set(os.listdir(os.path.join(root, "sprites")))
        for pk in ("sprites", os.path.join("packs", "yenitarz")):
            names = set(os.listdir(os.path.join(root, pk)))
            for k, v in NATURE.items():
                if v.get("block") and k not in special:
                    self.assertTrue(any(n.startswith(k) for n in names | base), (pk, k))
            for i in range(3):
                self.assertIn("rubble_pile_%d.png" % i, names)


if __name__ == "__main__":
    unittest.main()
