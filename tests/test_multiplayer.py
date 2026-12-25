"""Çok oyunculu (Beta) testleri: iki ayrı oyun örneği gerçek TCP soketleri üzerinden (127.0.0.1).

NOT: Bunlar aynı makinedeki iki oyun örneğidir; iki gerçek Android cihaz arasında yapılmış test DEĞİLDİR.
Çalıştır: python -m unittest tests.test_multiplayer"""

import asyncio
import json
import math
import os
import socket
import struct
import sys
import threading
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from game import config as C
from game.biomes import GRASS
from game.config import TILE
from game.entities import Animal
from game.game_state import Game
from game.net.protocol import encode, Decoder, ProtocolError, valid
from game.net.session import HostSession, ClientSession
from game.net.transport import connect


def clear_around(g, px, py, r=7):
    tx, ty = int(px // TILE), int(py // TILE)
    for y in range(ty - r, ty + r + 1):
        for x in range(tx - r, tx + r + 1):
            for lay in (g.world.tile_obj, g.world.floors):
                oid = lay.get((x, y))
                if oid and oid in g.world.objects:
                    g.world.remove_object(g.world.objects[oid])
            g.world.set_tile(x, y, GRASS)


class MP:
    """Bir Host ve bir misafiri aynı süreçte, gerçek soketlerle çalıştıran yardımcı."""

    def __init__(self, mode="infinite", accept="auto", name="Ayşe", token="tok-123", start=True, port=0):
        self.g = Game(seed=4242, mode=mode, name="Ortak Dünya")
        self.g.animals.animals = []
        clear_around(self.g, self.g.player.x, self.g.player.y, 9)
        self.g.time = 0.5
        self.host = HostSession(self.g, "Kaan", accept=accept, lobby=False)
        self.port = self.host.open_lan(port=port if port else self._free_port())
        self.client = ClientSession(name, token)
        if start:
            self.client.connect_ip("127.0.0.1", self.port)
            self.until(lambda: self.client.pending_start is not None or self.client.ended)
            if self.client.pending_start is not None:
                self.cg = self.client.build_game()

    @staticmethod
    def _free_port():
        s = socket.socket()
        s.bind(("127.0.0.1", 0))
        p = s.getsockname()[1]
        s.close()
        return p

    def step(self, n=1, dt=0.05, mx=0.0, my=0.0, held=False, run=False):
        for _ in range(n):
            self.g.update(dt)
            self.host.poll(dt)
            self.client.poll(dt, mx, my, run=run, held=held)
            time.sleep(0.004)

    def until(self, cond, timeout=6.0, dt=0.05, **kw):
        t0 = time.time()
        while time.time() - t0 < timeout:
            self.step(1, dt, **kw)
            if cond():
                return True
        return False

    @property
    def guest(self):
        return self.host.guest

    def gstate(self, k):
        return self.guest.state[k]

    def close(self):
        try:
            self.client.close()
        except Exception:
            pass
        self.host.close()


class TestProtocol(unittest.TestCase):
    def test_frame_roundtrip_and_compression(self):
        msg = {"t": "chat", "text": "merhaba " * 600}
        data = encode(msg)
        self.assertLess(len(data), 1000)                    # büyük mesaj sıkıştırıldı
        d = Decoder()
        out = d.feed(data[:7]) + d.feed(data[7:])
        self.assertEqual(out, [msg])

    def test_bad_frames_rejected(self):
        with self.assertRaises(ProtocolError):
            Decoder().feed(b"XX\x00\x00\x00\x05abcde")
        with self.assertRaises(ProtocolError):
            Decoder().feed(b"WF" + struct.pack(">I", 999999999))
        with self.assertRaises(ProtocolError):
            Decoder().feed(b"WF" + struct.pack(">I", 4) + b"\x00{x}")

    def test_schema(self):
        self.assertTrue(valid({"t": "ready", "on": True}, "h"))
        self.assertFalse(valid({"t": "ready", "on": 1}, "h"))               # tip yanlış
        self.assertFalse(valid({"t": "start", "world": {}, "me": {}}, "h"))  # yön yanlış (istemci start yollayamaz)
        self.assertFalse(valid({"t": "hack"}, "h"))
        self.assertFalse(valid({"t": "input", "x": float("nan"), "y": 0, "fx": 0, "fy": 0, "dir": "up", "mv": True,
                                "run": False, "held": False, "hb": 0, "blk": False, "seq": 1}, "h"))


class TestConnection(unittest.TestCase):
    def test_join_same_world(self):
        mp = MP()
        try:
            self.assertIsNotNone(mp.guest)
            cg = mp.cg
            self.assertEqual(cg.seed, mp.g.seed)
            self.assertEqual(cg.mode, mp.g.mode)
            hp = mp.g.player
            # aynı karolar ve aynı doğal nesneler
            tx, ty = int(hp.x // TILE) + 20, int(hp.y // TILE) + 5
            self.assertEqual(cg.world.tile_at(tx, ty), mp.g.world.tile_at(tx, ty))
            self.assertIn("Kaan", cg.remote_players)
            mp.step(10, mx=1.0)
            self.assertIn("Ayşe", mp.g.remote_players)
            rp = mp.g.remote_players["Ayşe"]
            self.assertLess(abs(rp.tx - mp.gstate("player").x), 40)      # Host misafiri doğru yerde çiziyor
            self.assertGreater(abs(rp.tx), 1)
            self.assertLess(abs(cg.remote_players["Kaan"].tx - hp.x), 1)
        finally:
            mp.close()

    def test_version_and_mode_checks(self):
        mp = MP(start=False)
        try:
            c = connect("127.0.0.1", mp.port)
            c.send({"t": "hello", "name": "X", "token": "t", "ver": "9.9.9", "proto": 1, "save": C.SAVE_VERSION,
                    "gen": C.WORLDGEN_VERSION})
            got = []
            t0 = time.time()
            while time.time() - t0 < 3 and not got:
                mp.host.poll(0.05)
                got = c.recv_all()
                time.sleep(0.02)
            self.assertEqual(got[0]["t"], "reject")
            self.assertIn("sürüm", got[0]["why"])
        finally:
            mp.close()
        mp = MP(mode="brutal", start=False)
        try:
            mp.client.connect_ip("127.0.0.1", mp.port)
            mp.until(lambda: mp.client.ended)
            self.assertIn("Acımasız", mp.client.end_reason)
        finally:
            mp.close()

    def test_host_approval_and_full(self):
        mp = MP(accept="ask", start=False)
        try:
            mp.client.connect_ip("127.0.0.1", mp.port)
            mp.until(lambda: mp.host.requests)
            self.assertEqual(len(mp.host.requests), 1)
            self.assertIsNone(mp.host.guest)                         # onaysız giremez
            mp.host.answer_request(0, True)
            mp.until(lambda: mp.client.pending_start is not None)
            mp.cg = mp.client.build_game()
            mp.host.accept = "auto"
            more = [ClientSession("Oyuncu%d" % i, "x%d" % i) for i in range(3, 7)]       # 1.0.0.4: 6 oyuncu
            for c in more:
                c.connect_ip("127.0.0.1", mp.port)
            t0 = time.time()
            while time.time() - t0 < 6 and len(mp.host.links) < 5:
                mp.step(1)
                for c in more:
                    c.poll(0.05)
            self.assertEqual(mp.host.count(), 6)
            third = ClientSession("Yedinci", "x")
            third.connect_ip("127.0.0.1", mp.port)
            t0 = time.time()
            while time.time() - t0 < 4 and not third.ended:
                mp.step(1)
                third.poll(0.05)
            self.assertTrue(third.ended)
            self.assertIn("dolu", third.end_reason)                  # en fazla 6 oyuncu
            for c in more:
                c.close()
        finally:
            mp.close()

    def test_lobby_ready_start(self):
        g = Game(seed=11, mode="peaceful")
        host = HostSession(g, "Kaan", accept="auto", lobby=True)
        port = host.open_lan(port=MP._free_port())
        cl = ClientSession("Ayşe", "t1")
        cl.connect_ip("127.0.0.1", port)
        try:
            t0 = time.time()
            while time.time() - t0 < 4 and cl.lobby is None:
                host.poll(0.05)
                cl.poll(0.05)
                time.sleep(0.01)
            self.assertEqual(cl.lobby["players"], ["Kaan", "Ayşe"])
            self.assertFalse(host.can_start())
            cl.set_ready(True)
            host.set_ready(True)
            t0 = time.time()
            while time.time() - t0 < 3 and not host.can_start():
                host.poll(0.05)
                cl.poll(0.05)
                time.sleep(0.01)
            self.assertTrue(host.start_game())
            t0 = time.time()
            while time.time() - t0 < 4 and cl.pending_start is None:
                host.poll(0.05)
                cl.poll(0.05)
                time.sleep(0.01)
            self.assertIsNotNone(cl.pending_start)
        finally:
            cl.close()
            host.close()


class TestSync(unittest.TestCase):
    def setUp(self):
        self.mp = MP()

    def tearDown(self):
        self.mp.close()

    def test_movement_and_validation(self):
        mp = self.mp
        p0 = (mp.cg.player.x, mp.cg.player.y)
        mp.step(20, mx=1.0)
        self.assertGreater(mp.cg.player.x, p0[0] + 50)
        mp.step(8)
        self.assertAlmostEqual(mp.gstate("player").x, mp.cg.player.x, delta=12)      # Host misafiri gördü
        # imkânsız hız: ışınlanma reddedilir ve Host konumu düzeltir
        gx = mp.gstate("player").x
        mp.cg.player.x += 3000
        mp.until(lambda: abs(mp.cg.player.x - gx) < 40, timeout=3)
        self.assertLess(abs(mp.gstate("player").x - gx), 40)
        self.assertLess(abs(mp.cg.player.x - gx), 40)

    def _face_up_with_object(self, kind):
        mp = self.mp
        gp = mp.gstate("player")
        mp.cg.player.dir, mp.cg.player.facing = "up", (0.0, 1.0)
        mp.step(4)
        tx, ty = int(gp.x // TILE), int(gp.y // TILE) + 1
        o = mp.g.world.obj_at(tx, ty)
        if o:
            mp.g.world.remove_object(o)
        if kind:
            mp.g.world.set_tile(tx, ty, GRASS)
            o = mp.g.world.place(kind, tx, ty)
        mp.step(12)
        return tx, ty, o

    def test_gather_shared_and_inventory(self):
        mp = self.mp
        tx, ty, _ = self._face_up_with_object(None)
        mp.g.world.set_tile(tx, ty, GRASS)
        oid = "g:%d:%d" % (tx, ty)
        mp.g.world.removed.discard(oid)
        obj = mp.g.world._new_obj(oid, "pebble", tx, ty)
        mp.g.world.objects[oid] = obj
        mp.g.world.tile_obj[(tx, ty)] = oid
        mp.step(14)
        self.assertIn(oid, mp.cg.world.objects)                    # misafir de görüyor
        mp.cg.interact()
        mp.until(lambda: oid not in mp.g.world.objects)
        self.assertNotIn(oid, mp.g.world.objects)                  # Host'ta toplandı
        mp.until(lambda: mp.cg.inventory.count("stone") > 0 and oid not in mp.cg.world.objects)
        self.assertGreater(mp.cg.inventory.count("stone"), 0)      # envantere geldi
        self.assertEqual(mp.g.inventory.count("stone"), 0)         # Host'un envanterine değil
        self.assertNotIn(oid, mp.cg.world.objects)                 # kaynak iki tarafta da yok

    def test_host_takeover_copy(self):
        """v0.5.1 Host devri: misafir dünyanın kopyasını kendi kaydı olarak sürdürebilir."""
        mp = self.mp
        mp.gstate("inventory").add("stone", 7)
        mp.until(lambda: mp.cg.inventory.count("stone") == 7)
        snap = mp.cg.takeover_save()
        g2 = Game.from_save(snap)
        self.assertEqual(g2.seed, mp.g.seed)
        self.assertEqual(g2.inventory.count("stone"), 7)
        self.assertFalse(getattr(g2, "is_client", False))
        self.assertIn("devralındı", g2.world_name)
        g2.update(0.05)

    def test_guest_equip_to_slot(self):
        """v0.5.1: misafir eşyayı belirli bir ekipman yuvasına (yedek yuva dahil) takabilir."""
        mp = self.mp
        mp.gstate("inventory").add("leather_belt", 1)
        mp.until(lambda: mp.cg.inventory.count("leather_belt") == 1)
        i = [k for k, s_ in enumerate(mp.cg.inventory.slots) if s_ and s_[0] == "leather_belt"][0]
        mp.cg.equip(i, "spare1")
        self.assertTrue(mp.until(lambda: (mp.cg.equipment.get("spare1") or [None])[0] == "leather_belt"))
        self.assertEqual(mp.gstate("inventory").count("leather_belt"), 0)

    def test_inventory_conservation(self):
        mp = self.mp
        mp.gstate("inventory").add("wood", 10)
        mp.until(lambda: mp.cg.inventory.count("wood") == 10)
        # geçerli taşıma kabul edilir
        inv = mp.cg.inventory
        i = [k for k, s in enumerate(inv.slots) if s][0]
        inv.swap(i, 10)
        mp.step(8)
        self.assertEqual(mp.gstate("inventory").slots[10][0], "wood")
        # sahte eşya (çoğaltma) reddedilir ve doğru envanter geri gelir
        mp.client.conn.send({"t": "inv_set", "slots": [["diamond", 99]] + [None] * 44})
        mp.step(10)
        self.assertEqual(mp.gstate("inventory").count("diamond"), 0)
        self.assertEqual(mp.gstate("inventory").count("wood"), 10)
        mp.until(lambda: mp.cg.inventory.count("wood") == 10 and mp.cg.inventory.count("diamond") == 0)
        self.assertEqual(mp.cg.inventory.count("diamond"), 0)

    def test_chest_no_duplication(self):
        mp = self.mp
        tx, ty, chest = self._face_up_with_object("chest")
        chest["data"]["items"] = [["iron_ingot", 5]] + [None] * (len(chest["data"]["items"]) - 1)
        mp.step(14)
        mp.cg.interact()
        mp.until(lambda: mp.cg.open_chest is not None)
        self.assertIsNotNone(mp.cg.open_chest)
        cinv = mp.cg.chest_inventory(mp.cg.open_chest)
        cinv.transfer_slot_to(0, mp.cg.inventory)
        mp.cg.store_chest(mp.cg.open_chest, cinv)
        mp.until(lambda: mp.gstate("inventory").count("iron_ingot") == 5)
        self.assertEqual(mp.gstate("inventory").count("iron_ingot"), 5)
        self.assertEqual(sum(s[1] for s in chest["data"]["items"] if s), 0)
        # tekrar alma girişimi (sahte sandık içeriği): reddedilir
        mp.client.conn.send({"t": "chest_set", "id": chest["id"], "items": [None] * len(chest["data"]["items"]),
                             "slots": [["iron_ingot", 5], ["iron_ingot", 5]] + [None] * 43})
        mp.step(10)
        self.assertEqual(mp.gstate("inventory").count("iron_ingot"), 5)
        mp.cg.close_ui()
        mp.step(6)
        self.assertIsNone(mp.gstate("open_chest"))

    def test_craft_and_build(self):
        mp = self.mp
        mp.gstate("inventory").add("wood", 20)
        mp.gstate("inventory").add("fiber", 5)
        mp.until(lambda: mp.cg.inventory.count("wood") == 20)
        mp.cg.craft("torch")
        mp.until(lambda: mp.cg.inventory.count("torch") > 0, timeout=10)
        self.assertGreater(mp.gstate("inventory").count("torch"), 0)
        gp = mp.gstate("player")
        tx, ty = int(gp.x // TILE) + 2, int(gp.y // TILE)
        mp.cg.build_toggle(True)
        mp.cg.build_select("wood_wall")
        mp.cg.build_set_cursor(tx, ty)
        mp.cg.build_confirm()
        mp.until(lambda: (mp.g.world.obj_at(tx, ty) or {}).get("kind") == "wood_wall")
        self.assertEqual(mp.g.world.obj_at(tx, ty)["kind"], "wood_wall")
        mp.until(lambda: (mp.cg.world.obj_at(tx, ty) or {}).get("kind") == "wood_wall")
        self.assertEqual(mp.cg.world.obj_at(tx, ty)["kind"], "wood_wall")    # misafir kendi yapısını görüyor
        # Host'un yapısı misafire gider
        mp.g.world.place("chest", tx, ty + 2)
        mp.until(lambda: (mp.cg.world.obj_at(tx, ty + 2) or {}).get("kind") == "chest")
        self.assertEqual(mp.cg.world.obj_at(tx, ty + 2)["kind"], "chest")

    def test_permissions(self):
        mp = self.mp
        mp.host.set_perm("build", False)
        mp.host.set_perm("creative", True)
        self.assertFalse(mp.host.perms["creative"])                  # Sonsuz modda Yaratıcı yetkisi yok
        mp.gstate("inventory").add("wood", 20)
        mp.step(10)
        gp = mp.gstate("player")
        tx, ty = int(gp.x // TILE) + 2, int(gp.y // TILE) + 1
        mp.cg.build_toggle(True)
        mp.cg.build_select("wood_wall")
        mp.cg.build_set_cursor(tx, ty)
        mp.cg.build_confirm()
        mp.step(15)
        self.assertIsNone(mp.g.world.obj_at(tx, ty))
        self.assertEqual(mp.client.perms["build"], False)

    def test_combat_host_validated(self):
        mp = self.mp
        st = mp.gstate("inventory")
        st.slots[0] = ["steel_sword", 1, 300]
        mp.step(6)
        gp = mp.gstate("player")
        wolf = Animal("wolf", gp.x + 28, gp.y, mp.g.rng)
        wolf.hp = 999
        mp.g.animals.animals = [wolf]
        mp.cg.hotbar_index = 0
        mp.cg.player.dir, mp.cg.player.facing = "right", (1.0, 0.0)
        mp.step(6)
        mp.cg.interact()
        mp.until(lambda: wolf.hp < 999)
        self.assertLess(wolf.hp, 999)                                  # hasar Host'ta hesaplandı
        mp.until(lambda: any(a.uid == wolf.uid and a.hp < 999 for a in mp.cg.animals.animals))
        self.assertTrue(any(a.uid == wolf.uid and a.hp < 999 for a in mp.cg.animals.animals))
        # sahte hasar yolu yok: istemci 'hasar' mesajı gönderemez
        self.assertFalse(valid({"t": "damage", "id": wolf.uid, "n": 999}, "h"))

    def test_enemy_targets_nearest_player(self):
        mp = self.mp
        gp = mp.gstate("player")
        hp = mp.g.player
        mp.g.player.x, mp.g.player.y = gp.x - 900, gp.y
        wolf = Animal("wolf", gp.x + 30, gp.y, mp.g.rng)
        wolf.angry = wolf.grudge = 20                                  # 1.0.0.4: gerçek hayvan ancak vurulunca saldırır
        mp.g.animals.animals = [wolf]
        h0 = gp.health
        mp.until(lambda: gp.health < h0, timeout=8)
        self.assertLess(gp.health, h0)                                 # misafire saldırdı
        mp.until(lambda: mp.cg.player.health < h0)
        self.assertLess(mp.cg.player.health, h0)

    def test_boss_shared(self):
        mp = self.mp
        from game.bosses import BOSSES
        b = BOSSES["stone_golem"]
        hp = mp.g.player
        sh = mp.g.world.place(b["shrine"], int(hp.x // TILE), int(hp.y // TILE) + 4)
        for k, n in b["summon"].items():
            mp.g.inventory.add(k, n)
        mp.g.try_summon(sh)
        self.assertEqual(len(mp.g.bosses), 1)
        self.assertGreater(mp.g.bosses[0].max_hp, b["hp"])            # 2 oyuncu: merkezi ölçek
        mp.g.player.max_health = mp.g.player.health = 1e6
        mp.gstate("player").max_health = mp.gstate("player").health = 1e6
        mp.until(lambda: mp.cg.bosses)
        self.assertEqual(mp.cg.bosses[0].bid, "stone_golem")
        mp.g.bosses[0].take_hit(1e7, "blunt", mp.g)
        mp.step(10)
        self.assertEqual(mp.cg.bosses, [])
        self.assertEqual(mp.g.boss_state["stone_golem"]["defeated"], 1)

    def test_chat(self):
        mp = self.mp
        mp.client.say("selam!")
        mp.host.say("hoş geldin")
        mp.until(lambda: mp.host.chat and any(c[1] == "hoş geldin" for c in mp.client.chat))
        self.assertEqual(mp.host.chat[-1][1] if mp.host.chat[-1][0] == "Ayşe" else mp.host.chat[0][1], "selam!")
        self.assertTrue(any(c[1] == "hoş geldin" for c in mp.client.chat))

    def test_host_and_guest_change_layers_independently(self):
        mp = self.mp
        hp = mp.g.player
        htx, hty = int(hp.x // TILE), int(hp.y // TILE)
        self.assertTrue(mp.g.change_depth(1, htx, hty))
        self.assertEqual(mp.g.depth, 1)
        self.assertEqual(mp.guest.layer_runtime.depth, 0)
        mp.step(20)
        self.assertEqual(mp.cg.depth, 0)

        gp = mp.gstate("player")
        gtx, gty = int(gp.x // TILE), int(gp.y // TILE)
        with mp.g.acting(mp.guest):
            self.assertTrue(mp.g.change_depth(2, gtx, gty))
        self.assertEqual(mp.g.depth, 1)
        self.assertEqual(mp.guest.layer_runtime.depth, 2)
        mp.until(lambda: mp.cg.depth == 2)
        self.assertEqual(mp.cg.depth, 2)
        self.assertEqual(mp.guest.layer_runtime.depth, 2)

    def test_garbage_does_not_crash_host(self):
        mp = self.mp
        s = socket.create_connection(("127.0.0.1", mp.port))
        s.sendall(os.urandom(300))
        s.close()
        mp.client.conn.send({"t": "rpc", "m": "os.system", "a": ["rm -rf /"]})
        mp.client.conn.send({"t": "rpc", "m": "craft", "a": [12345]})
        mp.client.conn.send({"t": "rpc", "m": "equip", "a": [-5]})
        mp.client.conn.send({"t": "inv_set", "slots": "hack"})
        mp.step(15)
        self.assertIsNotNone(mp.host.guest)                            # oturum sürüyor
        self.assertFalse(mp.host.closed)


class TestRecovery(unittest.TestCase):
    def test_disconnect_reconnect_and_save(self):
        mp = MP(accept="ask", start=False)
        try:
            mp.client.connect_ip("127.0.0.1", mp.port)
            mp.until(lambda: mp.host.requests)
            mp.host.answer_request(0, True)
            mp.until(lambda: mp.client.pending_start is not None)
            mp.cg = mp.client.build_game()
            mp.guest.state["inventory"].add("iron_ingot", 7)
            gp = mp.guest.state["player"]
            with mp.g.acting(mp.guest):
                self.assertTrue(mp.g.change_depth(2, int(gp.x // TILE), int(gp.y // TILE)))
            mp.step(10)
            self.assertEqual(mp.guest.layer_runtime.depth, 2)
            # bağlantı kopar (uygulama kapandı)
            mp.client.conn.close()
            mp.client.ended = True
            mp.until(lambda: mp.host.guest is None, timeout=5)
            self.assertIn("Ayşe", mp.g.saved_guests)                   # misafir durumu korundu
            self.assertNotIn("Ayşe", mp.g.guests)
            # aynı kimlikle yeniden bağlanma: onay istemeden, aynı envanterle
            c2 = ClientSession("Ayşe", "tok-123")
            mp.client = c2
            c2.connect_ip("127.0.0.1", mp.port)
            mp.until(lambda: c2.pending_start is not None)
            self.assertEqual(mp.host.requests, [])
            cg2 = c2.build_game()
            mp.cg = cg2
            self.assertEqual(cg2.inventory.count("iron_ingot"), 7)
            mp.until(lambda: cg2.depth == 2)
            self.assertEqual(cg2.depth, 2)
            self.assertEqual(mp.guest.layer_runtime.depth, 2)
            # başka biri aynı adla farklı kimlikle gelirse onay gerekir
            data = mp.g.to_save()
            self.assertIn("Ayşe", data["guests"])
            g2 = Game.from_save(json.loads(json.dumps(data)))
            self.assertIn("Ayşe", g2.saved_guests)
            self.assertEqual(g2.inventory.count("iron_ingot"), 0)      # Host'un envanteri karışmadı
        finally:
            mp.close()

    def test_host_closes(self):
        mp = MP()
        mp.host.close()
        t0 = time.time()
        while time.time() - t0 < 4 and not mp.client.ended:
            mp.client.poll(0.05)
            time.sleep(0.02)
        self.assertTrue(mp.client.ended)
        self.assertIn("Host", mp.client.end_reason)

    def test_relay_internet_path(self):
        from tools.relay_server import Relay
        loop = asyncio.new_event_loop()
        relay = Relay()
        port = MP._free_port()

        def serve():
            asyncio.set_event_loop(loop)
            srv = loop.run_until_complete(asyncio.start_server(relay.handle, "127.0.0.1", port))
            loop.run_forever()
        threading.Thread(target=serve, daemon=True).start()
        time.sleep(0.3)
        g = Game(seed=7, mode="creative")
        host = HostSession(g, "Kaan", accept="auto", lobby=False)
        host.open_relay("127.0.0.1", port)
        cl = ClientSession("Ayşe", "t")
        try:
            t0 = time.time()
            while "bekleniyor" not in host.relay_status and time.time() - t0 < 4:
                time.sleep(0.05)
            cl.connect_relay("127.0.0.1", host.code, port)
            t0 = time.time()
            while time.time() - t0 < 6 and cl.pending_start is None:
                host.poll(0.05)
                cl.poll(0.05)
                time.sleep(0.01)
            self.assertIsNotNone(cl.pending_start)                    # aracı sunucu üzerinden katıldı
            self.assertEqual(relay.stats["paired"], 1)
            bad = ClientSession("X", "y")
            bad.connect_relay("127.0.0.1", "ZZZZZZ", port)
            t0 = time.time()
            while time.time() - t0 < 3 and not bad.error:
                time.sleep(0.05)
            self.assertIn("oda", bad.error)                            # yanlış oda kodu
        finally:
            cl.close()
            host.close()
            loop.call_soon_threadsafe(loop.stop)


if __name__ == "__main__":
    unittest.main(verbosity=2)
