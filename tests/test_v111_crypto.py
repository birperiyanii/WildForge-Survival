"""v1.1.1 ağ şifrelemesi (Beta) testleri."""
import os
import socket
import sys
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from game.net import crypto  # noqa: E402
from game.net.transport import Conn  # noqa: E402


def pair():
    xa, pa = crypto.keypair()
    xb, pb = crypto.keypair()
    a_tx, a_rx = crypto.derive(xa, pa, pb)
    b_tx, b_rx = crypto.derive(xb, pb, pa)
    return a_tx, b_rx, b_tx, a_rx


class Crypto(unittest.TestCase):
    def test_roundtrip_both_directions(self):
        a_tx, b_rx, b_tx, a_rx = pair()
        rb, ra = crypto.SecureReader(b_rx), crypto.SecureReader(a_rx)
        msg = b"gizli dunya verisi " * 300
        wire = a_tx.seal(msg) + a_tx.seal(b"iki")
        self.assertNotIn(b"gizli", wire)                 # dinleyen düz metni göremez
        self.assertEqual(rb.feed(wire[:50]) + rb.feed(wire[50:]), msg + b"iki")
        self.assertEqual(ra.feed(b_tx.seal(b"geri")), b"geri")

    def test_tamper_and_replay_rejected(self):
        a_tx, b_rx, _b, _a = pair()
        f = bytearray(a_tx.seal(b"merhaba"))
        f[6] ^= 1
        with self.assertRaises(crypto.CryptoError):
            crypto.SecureReader(b_rx).feed(bytes(f))
        a_tx, b_rx, _b, _a = pair()
        f1 = a_tx.seal(b"bir")
        r = crypto.SecureReader(b_rx)
        r.feed(f1)
        with self.assertRaises(crypto.CryptoError):     # aynı çerçeve tekrar
            r.feed(f1)

    def test_conn_pair_over_socket(self):
        s1, s2 = socket.socketpair()
        c1, c2 = Conn(s1, "a"), Conn(s2, "b")
        try:
            c1.send({"t": "chat", "text": "selam"})
            c2.send({"t": "ping", "n": 3})
            got1, got2 = [], []
            t0 = time.time()
            while time.time() - t0 < 3 and not (got1 and got2):
                got2 += c2.recv_all()
                got1 += c1.recv_all()
                time.sleep(0.01)
            self.assertEqual(got2[0]["text"], "selam")
            self.assertEqual(got1[0]["n"], 3)
            self.assertTrue(c1.encrypted and c2.encrypted)
        finally:
            c1.close()
            c2.close()

    def test_old_unencrypted_peer_rejected(self):
        from game.net.protocol import encode
        s1, s2 = socket.socketpair()
        c = Conn(s1, "a")
        s2.sendall(encode({"t": "chat", "text": "x"}) + b"\0" * 300)
        t0 = time.time()
        while not c.closed and time.time() - t0 < 3:
            time.sleep(0.01)
        self.assertTrue(c.closed)
        self.assertIn("el sıkışma", c.error)
        s2.close()


class HostMigration(unittest.TestCase):
    def test_guest_takes_over_full_world(self):
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from test_multiplayer import MP
        from game.game_state import Game
        mp = MP()
        try:
            mp.step(5)
            mp.g.inventory.add("iron_ore", 7)
            mp.gstate("inventory").add("crystal_shard", 3)
            mp.host._t_mig = 0.0
            self.assertTrue(mp.until(lambda: mp.client.mig_save is not None))
            self.assertTrue(mp.until(lambda: mp.cg.inventory.count("crystal_shard") == 3))
            self.assertTrue(mp.host.conn.encrypted)
            d = mp.cg.takeover_save()
            self.assertIn("Kaan", d["guests"])                       # eski Host misafir olarak saklanır
            self.assertNotIn("Ayşe", d["guests"])
            g2 = Game.from_save(d)
            self.assertEqual(g2.inventory.count("crystal_shard"), 3)
            self.assertEqual(g2.inventory.count("iron_ore"), 0)
            self.assertEqual(len(g2.vstates), len(mp.g.vstates))    # tam dünya (köyler dahil)
            from game.items import ITEMS
            old = g2.saved_guests["Kaan"]
            got = sum(s[1] for s in old["inventory"] if s and s[0] == "iron_ore")
            self.assertGreaterEqual(got, 7)
            self.assertLess(abs(g2.player.x - mp.cg.player.x), 1.0)
            self.assertTrue(ITEMS)
        finally:
            mp.close()


if __name__ == "__main__":
    unittest.main()
