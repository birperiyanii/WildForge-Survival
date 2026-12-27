"""1.0.0.4.2.0 iki kişilik sefer ve tapınak eşitlemesi (gerçek yerel ağ bağlantısı)."""
import os
import random
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from test_v1040_mp import Party  # noqa: E402

from game.config import TILE  # noqa: E402
from game.game_state import Game  # noqa: E402
from game.v1042 import sefer as X, sites as S  # noqa: E402


class SeferMP(unittest.TestCase):
    def test_two_players(self):
        g = Game(seed=11, mode="sefer", name="S")
        pt = Party(n=1, mode="sefer", game=g)
        try:
            nm, c = next(iter(pt.cg.items()))
            a_ = g.guests[nm]
            self.assertTrue(pt.host.full())
            g.sefer["open"].append("swamp")
            g.sefer["board"] = [X.make_offer(g, "t", "kurtar", "swamp", "normal", random.Random(3))]
            pt.step(15)
            c.sefer_do("start", "t")
            pt.step(40)
            act = g.sefer["act"]
            self.assertTrue(act and X.in_region(g) and X.in_region(c))
            m = X.region(g)
            k = next(q for q, v in m.sites["c0"]["obj"].items() if v[0] == "sfsurv")
            with g.acting(g.host_actor):
                g.player.x, g.player.y = (k[0] + 0.5) * TILE, (k[1] - 5) * TILE
            with g.acting(a_):
                g._enter_layer(0, (k[0] + 0.5) * TILE, (k[1] - 0.5) * TILE)
            c.player.x, c.player.y = (k[0] + 0.5) * TILE, (k[1] - 0.5) * TILE
            pt.step(30)
            for z in X.tagged(g, "guard"):
                z.alive = False
            for _ in range(3):
                c.player.facing, c.player.action_cd = (0, 1), 0
                c.interact()
                pt.step(12)
            self.assertEqual(act["steps"][0]["p"], 1)
            self.assertEqual(c.sefer_view()["act"]["steps"][0]["p"], 1)
            # misafir ölür, arkadaşı ayakta: kampta doğar ve sefer sürer
            with g.acting(a_):
                g.player.invuln = g.player.health = 0
                g._die()
            pt.step(10)
            c.respawn()
            pt.step(30)
            self.assertFalse(c.dead)
            self.assertIs(g.sefer["act"], act)
            self.assertTrue(X.actor_in(g, a_))
            X.finish(g, True, "")
            pt.step(30)
            self.assertTrue(X.in_hub(c) and X.in_hub(g))
            self.assertEqual(c.ui_request, ("sefer", "sonuc"))
            self.assertGreater(c.inventory.count("silver_ingot"), 0)
        finally:
            pt.close()

    def test_temple_for_guest(self):
        g = Game(seed=4242, mode="infinite", name="S")
        pt = Party(n=1, game=g)
        try:
            nm, c = next(iter(pt.cg.items()))
            p = next(p for p in (S.plan(g.world, "temple", x, y) for x in range(-3, 4) for y in range(-3, 4))
                     if p and p["puz"] == "bells")
            k = next(q for q, v in p["obj"].items() if v[0] == "glyphstone")
            x, y = (k[0] + 0.5) * TILE, (k[1] - 0.5) * TILE
            g.player.x, g.player.y = x + 40, y
            g.world.ensure_chunks(x, y, 2, 3, budget=99)
            with g.acting(g.guests[nm]):
                g._enter_layer(0, x, y)
            c.player.x, c.player.y = x, y
            pt.step(25)
            for z in g.animals.animals:
                z.alive = False
            c.player.facing, c.player.action_cd = (0, 1), 0
            c.interact()
            pt.step(12)
            st = next(v for q, v in c.temples42.items() if q.endswith(p["id"]))
            self.assertIn("play", st)
        finally:
            pt.close()


if __name__ == "__main__":
    unittest.main()
