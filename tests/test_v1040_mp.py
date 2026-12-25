"""1.0.0.4: 6 kişilik çok oyunculu, şifreli dünya, sunucu. Aynı süreçte gerçek soketlerle çalışır."""

import os
import sys
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from game.biomes import GRASS, SAND
from game.config import TILE
from game.entities import Animal
from game.game_state import Game
from game.net import access as AC
from game.net.session import HostSession, ClientSession, MAX_PLAYERS
from tests.test_multiplayer import clear_around, MP

NAMES = ("Ayşe", "Mert", "Deniz", "Elif", "Can")


class Party:
    """Bir Host ve n misafir."""

    def __init__(self, n=5, mode="infinite", accept="auto", password=None, host=None, game=None):
        self.g = game or Game(seed=4242, mode=mode, name="Altılı")
        if host is None:
            self.g.animals.animals = []
            clear_around(self.g, self.g.player.x, self.g.player.y, 9)
        self.g.time = 0.5
        if password:
            AC.set_password(self.g, password)
        self.host = host or HostSession(self.g, "Kaan", accept=accept, lobby=False)
        self.port = self.host.open_lan(port=MP._free_port())
        self.cs = {}
        self.cg = {}
        for name in NAMES[:n]:
            self.join(name, password or "")

    def join(self, name, password="", token=None):
        c = ClientSession(name, token or "tok-" + name)
        c.password = password
        c.connect_ip("127.0.0.1", self.port)
        self.cs[name] = c
        self.until(lambda: c.pending_start is not None or c.ended or c.need_pw is not None and not c.password)
        if c.pending_start is not None:
            self.cg[name] = c.build_game()
        return c

    def step(self, n=1, dt=0.05):
        for _ in range(n):
            self.g.update(dt)
            self.host.poll(dt)
            for c in list(self.cs.values()):
                c.poll(dt)
            time.sleep(0.003)

    def until(self, cond, timeout=8.0):
        t0 = time.time()
        while time.time() - t0 < timeout:
            self.step()
            if cond():
                return True
        return False

    def close(self):
        for c in self.cs.values():
            c.close()
        self.host.close()


class TestSix(unittest.TestCase):
    def test_six_players_see_each_other(self):
        pt = Party(5)
        try:
            self.assertEqual(pt.host.count(), MAX_PLAYERS)
            pt.until(lambda: all(len(g.remote_players) == 5 for g in pt.cg.values()))
            for name, g in pt.cg.items():
                self.assertEqual(set(g.remote_players), ({"Kaan"} | set(NAMES)) - {name})
            self.assertEqual(set(pt.g.remote_players), set(NAMES))
            # her misafirin konumu öteki misafirlerde doğru
            p = pt.g.guests["Mert"].state["player"]
            pt.until(lambda: abs(pt.cg["Can"].remote_players["Mert"].tx - p.x) < 2)
            self.assertLess(abs(pt.cg["Can"].remote_players["Mert"].tx - p.x), 2)
            # sohbet herkese gider, yazanın adıyla
            pt.cs["Elif"].say("Selam herkese")
            pt.until(lambda: all(any(m[1] == "Selam herkese" for m in c.chat) for c in pt.cs.values()))
            self.assertTrue(any(m[:2] == ("Elif", "Selam herkese") for m in pt.cs["Can"].chat))
            self.assertTrue(any(m[:2] == ("Elif", "Selam herkese") for m in pt.host.chat))
            # biri çıkınca ötekiler oynamayı sürdürür, yerine yenisi girer
            pt.cs.pop("Deniz").close()
            pt.until(lambda: pt.host.count() == 5)
            self.assertEqual(pt.host.count(), 5)
            pt.step(10)
            self.assertNotIn("Deniz", pt.cg["Can"].remote_players)
            pt.join("Ece")
            self.assertEqual(pt.host.count(), 6)
            # ad çakışması
            c = pt.join("Ece", token="başka")
            self.assertTrue(c.ended)
        finally:
            pt.close()

    def test_world_changes_reach_everyone(self):
        pt = Party(5)
        try:
            p = pt.g.player
            tx, ty = int(p.x // TILE) + 2, int(p.y // TILE)
            pt.g.world.set_tile(tx, ty, SAND)
            o = pt.g.world.add_object("workbench", tx, ty + 2) if hasattr(pt.g.world, "add_object") else None
            pt.until(lambda: all(g.world.tile_at(tx, ty) == SAND for g in pt.cg.values()))
            for g in pt.cg.values():
                self.assertEqual(g.world.tile_at(tx, ty), SAND)
                if o:
                    self.assertIsNotNone(g.world.obj_at(tx, ty + 2))
        finally:
            pt.close()

    def test_two_guests_in_one_mine_run_once(self):
        pt = Party(3)
        try:
            for n in ("Ayşe", "Mert"):
                a = pt.g.guests[n]
                with pt.g.acting(a):
                    pt.g.change_layer(1, pt.g.player.x, pt.g.player.y) if hasattr(pt.g, "change_layer") else None
                    if pt.g.depth != 1:
                        pt.g.layer_runtimes.bind(a, 1).bind_to(pt.g)
            pt.step(12)
            rt = pt.g.layer_runtimes.for_actor(pt.g.guests["Ayşe"])
            self.assertIs(rt, pt.g.layer_runtimes.for_actor(pt.g.guests["Mert"]))
            self.assertEqual([pt.g.guests[n].drives_layer for n in ("Ayşe", "Mert", "Deniz")], [True, False, False])
            self.assertEqual(pt.cg["Ayşe"].depth, 1)
            self.assertEqual(pt.cg["Deniz"].depth, 0)
            tx, ty = int(pt.g.guests["Mert"].state["player"].x // TILE) + 1, int(pt.g.guests["Mert"].state["player"].y // TILE)
            rt.world.set_tile(tx, ty, SAND)
            pt.until(lambda: pt.cg["Ayşe"].world.tile_at(tx, ty) == SAND and pt.cg["Mert"].world.tile_at(tx, ty) == SAND)
            self.assertEqual(pt.cg["Ayşe"].world.tile_at(tx, ty), SAND)
            self.assertEqual(pt.cg["Mert"].world.tile_at(tx, ty), SAND)
        finally:
            pt.close()

    def test_kick_one_and_guest_saved(self):
        pt = Party(3)
        try:
            pt.g.guests["Mert"].state["inventory"].add("wood", 7)
            pt.host.kick("Mert")
            pt.step(5)
            self.assertEqual(sorted(pt.g.guests), ["Ayşe", "Deniz"])
            self.assertIn("Mert", pt.g.saved_guests)
            c = pt.cs.pop("Mert")
            self.assertTrue(c.ended)
            pt.join("Mert")
            self.assertEqual(pt.g.guests["Mert"].state["inventory"].count("wood"), 7)
        finally:
            pt.close()

    def test_lobby_waits_for_everyone(self):
        g = Game(seed=12, mode="peaceful")
        host = HostSession(g, "Kaan", accept="auto", lobby=True)
        port = host.open_lan(port=MP._free_port())
        cs = [ClientSession(n, "t" + n) for n in NAMES[:2]]
        try:
            for c in cs:
                c.connect_ip("127.0.0.1", port)
            t0 = time.time()
            while time.time() - t0 < 5 and len(host.links) < 2:
                host.poll(0.05)
                [c.poll(0.05) for c in cs]
                time.sleep(0.01)
            host.set_ready(True)
            cs[0].set_ready(True)
            for _ in range(30):
                host.poll(0.05)
                [c.poll(0.05) for c in cs]
                time.sleep(0.01)
            self.assertFalse(host.can_start())
            cs[1].set_ready(True)
            t0 = time.time()
            while time.time() - t0 < 3 and not host.can_start():
                host.poll(0.05)
                [c.poll(0.05) for c in cs]
                time.sleep(0.01)
            self.assertTrue(host.start_game())
            self.assertEqual(len(g.guests), 2)
        finally:
            [c.close() for c in cs]
            host.close()


class TestPassword(unittest.TestCase):
    def test_password_world(self):
        pt = Party(1, accept="ask", password="Elma 42")
        try:
            self.assertIn("Ayşe", pt.g.guests)                         # doğru şifre: onay beklenmez
            c = ClientSession("Mert", "tok-Mert")
            c.connect_ip("127.0.0.1", pt.port)
            pt.cs["Mert"] = c
            pt.until(lambda: c.need_pw is not None)
            c.send_password("armut")
            pt.until(lambda: c.need_pw["left"] == AC.TRIES - 1)
            self.assertNotIn("Mert", pt.g.guests)
            c.send_password("Elma 42")
            pt.until(lambda: c.pending_start is not None)
            m = c.pending_start
            self.assertIsNotNone(m)
            self.assertNotIn("mp_access", m["world"])                   # şifre anahtarı ve kayıtlar misafire gitmez
            self.assertNotIn("guests", m["world"])
            # kayıt: şifre düz yazı saklanmaz, yüklenince geçerli kalır
            d = pt.g.to_save()
            self.assertNotIn("Elma", repr(d["mp_access"]))
            self.assertEqual(AC.mode(Game.from_save(d)), "password")
        finally:
            pt.close()

    def test_five_wrong_tries(self):
        pt = Party(0, password="dogru")
        try:
            c = ClientSession("Mert", "t")
            c.connect_ip("127.0.0.1", pt.port)
            pt.cs["Mert"] = c
            for k in range(AC.TRIES):
                self.assertTrue(pt.until(lambda: c.need_pw is not None and c.need_pw["left"] == AC.TRIES - k))
                c.send_password("yanlış%d" % k)
            pt.until(lambda: c.ended)
            self.assertIn("yanlış", c.end_reason)
        finally:
            pt.close()


if __name__ == "__main__":
    unittest.main()
