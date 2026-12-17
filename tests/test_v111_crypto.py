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


if __name__ == "__main__":
    unittest.main()
