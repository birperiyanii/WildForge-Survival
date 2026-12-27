"""1.0.0.4.1 çok oyunculu ve sunucu: köy/ticaret/konuşma pencereleri, maden arabası ve vagon, yük, tehlikeler."""

import math
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from game.biomes import CAVE_FLOOR
from game.config import TILE
from game.npcs import COIN
from game.villages import villages_near_tile
from tests.test_v1040_mp import Party, TestServer
from tests.test_v1041 import HZ_OFF

SERVER = TestServer._server
del TestServer                          # yalnız yardımcı: sunucu denemeleri burada yeniden çalışmasın


def village_of(g):
    for r in (1, 2, 3, 4, 6):
        vs = villages_near_tile(g.surface, 0, 0, r)
        if vs:
            return vs[0]
    raise AssertionError("köy yok")


def move(pt, name, x, y):
    """Misafiri hem Host'ta hem kendi ekranında taşır."""
    a = pt.g.guests[name]
    with pt.g.acting(a):
        pt.g.player.x, pt.g.player.y = x, y
        pt.g.world.ensure_chunks(x, y, 2, 3, budget=99)
    c = pt.cg[name]
    c.player.x, c.player.y = x, y
    pt.cs[name].game = c
    return a


def drive(pt, cond, mx=0.0, my=0.0, who=None, n=400):
    """who adlı misafir joystick'i tutarken ilerler."""
    c = pt.cs[who]
    c.poll = lambda dt: type(c).poll(c, dt, mx, my)
    try:
        for _ in range(n):
            pt.step()
            if cond():
                return True
        return False
    finally:
        del c.poll


class Windows:
    """Host'lu oyun ve sunucu programı için aynı denemeler."""

    def at_village(self, name):
        pt = self.pt
        g = pt.g
        v = village_of(g)
        g.time = 0.45
        a = move(pt, name, (v["cx"] + 0.5) * TILE, (v["cy"] + 1.5) * TILE)
        self.assertTrue(pt.until(lambda: v["vid"] in g.vstates and any(
            n.d["vid"] == v["vid"] for n in self.npcs(a)), 12))
        return a, v["vid"]

    def npcs(self, a):
        with self.pt.g.acting(a):
            return list(self.pt.g.active_npcs)

    def test_talk_trade_village(self):
        pt, name = self.pt, "Mert"
        g, c = pt.g, pt.cg[name]
        a, vid = self.at_village(name)
        n = next(q for q in self.npcs(a) if q.d["vid"] == vid and q.prof != "guard")
        n.inside, n.state, n.d["state"] = False, "idle", "idle"
        with g.acting(a):
            fx, fy = g.front_point(18)
            n.x, n.y = fx, fy
            g.player.action_cd = 0
            self.assertIs(g.npc_in_front(), n)
        c.player.action_cd = 0
        g.__dict__.setdefault("_talk41", {})[n.id] = g.play_time + 5
        c.interact()
        self.assertTrue(pt.until(lambda: c.ui_request is not None))
        self.assertEqual(tuple(c.ui_request), ("talk", n.id))
        self.assertIn(n.id, c.npcs)
        self.assertEqual(c.npcs[n.id].d["vid"], vid)
        self.assertIsNotNone(c.lay_of(vid))
        # köylü konuşurken yerinde durur
        x0 = n.x
        pt.step(20)
        self.assertEqual(n.x, x0)
        # konuşma
        got = []
        c.vil_ask("talk", n.id, ("greet",), got.append)
        self.assertTrue(pt.until(lambda: got))
        self.assertTrue(got[0][0])
        self.assertIn("trade", [o[1] for o in got[0][1]])
        # ticaret: alış
        self.assertTrue(pt.until(lambda: c.npcs[n.id].d.get("stock")))
        with g.acting(a):
            g.inventory.add(COIN, 500)
        left = n.d["stock"][0][1]
        item = n.d["stock"][0][0]
        had = a.state["inventory"].count(item)
        res = []
        c.vil_ask("trade_buy", n.id, (0,), res.append)
        self.assertTrue(pt.until(lambda: res))
        self.assertTrue(res[0][0], res)
        self.assertEqual(n.d["stock"][0][1], left - 1)
        self.assertEqual(a.state["inventory"].count(item), had + 1)
        self.assertTrue(pt.until(lambda: c.npcs[n.id].d["stock"][0][1] == left - 1 and
                                 c.inventory.count(item) == had + 1))
        # satış
        from game.npcs import will_buy, sell_price, PRICE
        buy = next(i for i in sorted(PRICE) if will_buy(n.d, i) and 1 < sell_price(n.d, i) < 20 and
                   i in ("wood", "stone", "iron_ore", "hide", "raw_meat", "rope", "cloth", "coal", "copper_ore"))
        with g.acting(a):
            g.inventory.add(buy, 2)
        idx = next(i for i, s in enumerate(a.state["inventory"].slots) if s and s[0] == buy)
        coins, res = a.state["inventory"].count(COIN), []
        n.d["purse"] = 100
        c.vil_ask("trade_sell", n.id, (idx, 1), res.append)
        self.assertTrue(pt.until(lambda: res))
        self.assertTrue(res[0][0], res)
        self.assertGreater(a.state["inventory"].count(COIN), coins)
        # köy: bağış ve onarım
        st = g.vstates[vid]
        self.assertTrue(st["needs"])
        it, need, have = st["needs"][0]
        with g.acting(a):
            g.inventory.add(it, 1)
        res = []
        c.vil_open("village", vid)
        c.vil_ask("donate", vid, ("need", 0), res.append)
        self.assertTrue(pt.until(lambda: res))
        self.assertIn("bağışlandı", res[0])
        self.assertTrue(pt.until(lambda: c.vstates[vid]["points"] == int(st["points"])))
        res = []
        c.vil_ask("repair_village", vid, (), res.append)
        self.assertTrue(pt.until(lambda: res))
        # uzaktan istek yapılmaz
        move(pt, name, g.guests[name].state["player"].x + 80 * TILE, g.guests[name].state["player"].y)
        res = []
        c.vil_ask("trade_buy", n.id, (0,), res.append)
        self.assertTrue(pt.until(lambda: res))
        self.assertFalse(res[0][0])

    def test_switching_windows_keeps_the_new_one(self):
        """Konuşma kapanıp Ticaret açılırken eski kapanış yeni pencereyi kapatmaz; uzaklaşınca kapanır."""
        pt, name = self.pt, "Mert"
        g, c = pt.g, pt.cg[name]
        a, vid = self.at_village(name)
        seen = []
        c.vil_listener = seen.append
        c.vil_open("village", vid)
        self.assertTrue(pt.until(lambda: True in seen))
        for gap in (0, 1, 2, 4, 8):
            c.vil_close()
            pt.step(gap)
            c.vil_open("village", vid)
            pt.step(12)
        self.assertNotIn(False, seen)
        self.assertEqual(a.vil41["vid"], vid)
        move(pt, name, a.state["player"].x + 80 * TILE, a.state["player"].y)
        self.assertTrue(pt.until(lambda: False in seen))
        del seen[:]
        c.vil_open("village", vid)                       # uzaktan açılmak istenirse de kapanır
        self.assertTrue(pt.until(lambda: False in seen))

    def test_bad_requests_do_not_break(self):
        pt = self.pt
        c = pt.cg["Mert"]
        for args in ((1, "talk", "yok", "greet", 0, 0), (2, "trade_buy", "yok", "", -5, 0),
                     (3, "donate", "9:9", "need", -1, 0), (4, "__class__", "x", "", 0, 0),
                     (5, "repair_village", "x:y", "", 0, 0)):
            c._rpc("vil_do", *args)
        c._rpc("cargo_send", "yok", 9, 1)
        c._rpc("vil_open", "talk", "yok")
        pt.step(20)
        self.assertEqual(pt.host.count() >= 2, True)

    def test_ride_wagon_and_cargo_in_mine(self):
        pt, name = self.pt, "Mert"
        g, c = pt.g, pt.cg[name]
        a = g.guests[name]
        with g.acting(a):
            g.change_depth(2, 40, 40)
            w = g.world
            for y in range(28, 53):
                for x in range(28, 60):
                    w.set_tile(x, y, CAVE_FLOOR)
                    for lay in (w.tile_obj, w.floors):
                        o = w.objects.get(lay.get((x, y)))
                        if o is not None:
                            w.remove_object(o)
            w.__dict__["_hz41"] = {}
            HZ_OFF(w)
            g.animals.animals = []
            for x in range(36, 52):
                w.place("rail", x, 40)
            cart, wag = w.place("minecart", 40, 40), w.place("cargo_wagon", 39, 40)
            plat = w.place("cargo_platform", 42, 42)
            g.player.x, g.player.y = 40.5 * TILE, 41.5 * TILE
            g.get_layer(3)
        self.assertTrue(pt.until(lambda: c.depth == 2 and plat["id"] in c.world.objects and wag["id"] in c.world.objects))
        c.player.x, c.player.y = 40.5 * TILE, 41.5 * TILE
        with g.acting(a):
            g.player.x, g.player.y = 40.5 * TILE, 41.5 * TILE
            g.start_ride(cart)
        self.assertTrue(pt.until(lambda: c.ride is not None))
        self.assertTrue(drive(pt, lambda: cart["tx"] == 51, 1.0, 0.0, name))
        self.assertEqual(wag["tx"], 50)
        self.assertTrue(drive(pt, lambda: abs(c.player.x - 51.5 * TILE) < 6, 0, 0, name))
        self.assertTrue(pt.until(lambda: c.world.objects[wag["id"]]["tx"] == 50))
        self.assertTrue(pt.until(lambda: c.ride is not None and c.ride["cars"] == [wag["id"]]))
        with g.acting(a):
            g.player.action_cd = 0
        c.player.action_cd = 0
        c.interact()
        self.assertTrue(pt.until(lambda: c.ride is None and a.state["ride"] is None))
        # yük: çantadan platforma, sonra 3. kata
        with g.acting(a):
            g.inventory.add("iron_ore", 20)
            g.player.x, g.player.y = 42.5 * TILE, 41.4 * TILE
        c.player.x, c.player.y = 42.5 * TILE, 41.4 * TILE
        c.cargo_load(plat)
        self.assertTrue(pt.until(lambda: g.chest_inventory(plat).count("iron_ore") == 20))
        self.assertTrue(pt.until(lambda: c.chest_inventory(c.world.objects[plat["id"]]).count("iron_ore") == 20))
        c.cargo_send(plat, 3)
        self.assertTrue(pt.until(lambda: g.chest_inventory(plat).count("iron_ore") == 0))
        self.assertEqual(g.chest_inventory(g.get_layer(3).obj_at(42, 42)).count("iron_ore"), 20)
        c.cargo_send(plat, 3, True)
        self.assertTrue(pt.until(lambda: c.depth == 3))

    def test_hazards_hit_the_guest_only(self):
        pt, name = self.pt, "Mert"
        g, c = pt.g, pt.cg[name]
        a = g.guests[name]
        with g.acting(a):
            g.change_depth(3, 40, 40)
            w = g.world
            w.__dict__["_hz41"] = {}
            HZ_OFF(w)
            g.animals.animals = []
            tx, ty = int(g.player.x // TILE), int(g.player.y // TILE)
            spot = next((x, y) for x, y in ((tx + 1, ty), (tx - 1, ty), (tx, ty + 1), (tx, ty - 1))
                        if w.can_place("toxic_ore", x, y))
            ore = w.place("toxic_ore", *spot)
        p = a.state["player"]
        hp = p.health = 100.0
        self.assertTrue(pt.until(lambda: p.health < hp - 3))
        self.assertTrue(pt.until(lambda: ore["id"] in c.world.objects))
        self.assertIn(ore["id"], c.world.glows)           # misafirin ekranında da gaz görünür
        other = g.guests["Ayşe"].state["player"]
        self.assertGreaterEqual(other.health, 99)


class HostWindows(Windows, unittest.TestCase):
    def setUp(self):
        self.pt = Party(2)

    def tearDown(self):
        self.pt.close()

    def test_village_lives_while_host_is_in_mine(self):
        pt = self.pt
        pt.g.change_depth(1, 5, 5)
        a, vid = self.at_village("Ayşe")
        self.assertTrue(pt.until(lambda: pt.cg["Ayşe"].active_npcs))


class ServerWindows(Windows, unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp()
        self.srv, self.pt = SERVER(self, self.folder)
        self.pt.join("Ayşe")
        self.pt.join("Mert")
        self.pt.step(5)

    def tearDown(self):
        for c in self.pt.cs.values():
            c.close()
        self.srv.s.close()
        shutil.rmtree(self.folder, ignore_errors=True)

    def test_two_players_in_two_villages(self):
        g = self.pt.g
        a, vid = self.at_village("Mert")
        others = [v for v in villages_near_tile(g.surface, 0, 0, 8) if v["vid"] != vid]
        v2 = max(others, key=lambda v: math.hypot(v["cx"], v["cy"]))
        move(self.pt, "Ayşe", (v2["cx"] + 0.5) * TILE, (v2["cy"] + 1.5) * TILE)
        self.assertTrue(self.pt.until(lambda: {vid, v2["vid"]} <= {n.d["vid"] for n in self.npcs(a)}, 12))


if __name__ == "__main__":
    unittest.main()
