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
            c = pt.join("Mert")                                       # çıkarılan, geri alınana kadar giremez
            self.assertTrue(pt.until(lambda: c.ended))
            self.assertIn("çıkarıldın", c.end_reason)
            self.assertEqual(pt.host.out_names(), ["Mert"])
            pt.host.unblock("Mert")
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


class TestSync40(unittest.TestCase):
    def setUp(self):
        self.pt = Party(2)
        self.g = self.pt.g
        self.a = self.g.guests["Ayşe"]
        self.c = self.pt.cg["Ayşe"]

    def tearDown(self):
        self.pt.close()

    def st(self, k):
        return self.g.actor_state(self.a, k)

    def test_kit_vehicle_skills_are_separate(self):
        from game.v1038_kit import KIT_INDEX
        pt, g, a, c = self.pt, self.g, self.a, self.c
        g.kit.slots[KIT_INDEX["axe"]] = ["axe", 1, 50]
        self.assertIsNone(self.st("kit").slots[KIT_INDEX["axe"]])            # Host'un baltası misafirde değil
        self.st("inventory").slots[0] = ["pickaxe", 1, 80]
        pt.until(lambda: c.inventory.slots[0] is not None)
        c.kit_put(0, "pickaxe")
        pt.until(lambda: c.kit_get("pickaxe") is not None)
        self.assertEqual(self.st("kit").slots[KIT_INDEX["pickaxe"]][0], "pickaxe")
        self.assertIsNone(self.st("inventory").slots[0])
        self.assertIsNone(g.kit.slots[KIT_INDEX["pickaxe"]])
        c.kit_take("pickaxe")
        pt.until(lambda: c.kit_get("pickaxe") is None)
        self.assertEqual(self.st("inventory").count("pickaxe"), 1)
        # araç: yalnız binen araçta
        p = self.st("player")
        tx, ty = int(p.x // TILE) + 1, int(p.y // TILE)
        o = g.world.place("veh_sled", tx, ty)
        g._veh_fix(o)
        with g.acting(a):
            g.board_vehicle(o)
        pt.until(lambda: c.veh is not None)
        self.assertIsNone(g.veh)
        self.assertEqual(c.veh["kind"], "veh_sled")
        pt.until(lambda: g.remote_players["Ayşe"].veh is not None and pt.cg["Mert"].remote_players["Ayşe"].veh is not None)
        self.assertEqual(pt.cg["Mert"].remote_players["Ayşe"].veh["kind"], "veh_sled")
        self.st("inventory").add("wood", 5)
        pt.until(lambda: c.inventory.count("wood") == 5)
        inv = c.veh_inv()
        i = next(k for k, s in enumerate(c.inventory.slots) if s and s[0] == "wood")
        c.inventory.transfer_slot_to(i, inv)
        c._depot_send(inv.to_list())
        pt.until(lambda: self.st("inventory").count("wood") == 0)
        with g.acting(a):
            self.assertEqual(g.veh_inv().count("wood"), 5)
        c._depot_send([["diamond", 5]] + [None] * (inv.size - 1))            # hile: eşya çoğaltılamaz
        pt.step(8)
        with g.acting(a):
            self.assertEqual(g.veh_inv().count("diamond"), 0)
        c.leave_vehicle()
        pt.until(lambda: c.veh is None)
        self.assertIsNone(c.veh)
        # yetenek
        self.st("skills_state")["xp"] = 500.0
        pt.until(lambda: c.skill_points() > 0)
        c.learn_skill("hardy")
        pt.until(lambda: c.skill_rank("hardy") == 1)
        self.assertEqual(self.st("skills_state")["ranks"]["hardy"], 1)
        self.assertEqual(g.skill_rank("hardy"), 0)
        d = g.guest_dump(a)
        self.assertEqual(d["own40"]["skills"]["ranks"]["hardy"], 1)

    def test_guest_teleports(self):
        pt, g, a, c = self.pt, self.g, self.a, self.c
        p = self.st("player")
        tx, ty = int(p.x // TILE), int(p.y // TILE)
        s1 = g.world.place("tp_station", tx + 1, ty)
        far = None
        for r in range(40, 90):
            if g.world.can_place("tp_station", tx + r, ty) and not g.world.tile_blocked(tx + r, ty + 1):
                far = (tx + r, ty)
                break
        self.assertIsNotNone(far)
        s2 = g.world.place("tp_station", *far)
        for o in (s1, s2):
            g.world.mark_changed(o)
            g.tp_setup(o)["e"] = 100
        p.facing, p.dir = (1, 0), "right"
        c.player.facing, c.player.dir = (1, 0), "right"
        pt.until(lambda: c.world.objects.get(s1["id"]) is not None)
        c.player.action_cd = 0
        c.interact()
        pt.until(lambda: c.ui_request is not None)
        self.assertEqual(c.ui_request, ("teleport", s1["id"]))
        self.assertIsNone(g.ui_request)
        pt.until(lambda: c.tp_rows(s1))
        rows = c.tp_rows(s1)
        self.assertEqual(rows[0][0], "0:%d:%d" % far)
        c.tp_go(c.world.objects[s1["id"]], rows[0][0])
        pt.until(lambda: abs(c.player.x // TILE - far[0]) < 4)
        self.assertLess(abs(c.player.x // TILE - far[0]), 4)
        self.assertLess(s1["data"]["e"], 100)

    def test_events_projectiles_meteor(self):
        pt, g, a, c = self.pt, self.g, self.a, self.c
        p = self.st("player")
        with g.acting(a):
            g.zone24(p.x + 40, p.y, 60, 6.0, 3, "ice")
            g.ring24(p.x, p.y, 80, "fire")
            g.fx("fire", p.x, p.y, 1.0)
        pt.until(lambda: any(q.get("zone") for q in c.projectiles) and c.__dict__.get("rings24"))
        z = next(q for q in c.projectiles if q.get("zone"))
        self.assertEqual((z["el"], z["r"]), ("ice", 60))
        self.assertEqual(c.rings24[-1][3], "fire")
        g.meteor_start(int(p.x // TILE) + 12, int(p.y // TILE), 3.0)
        pt.until(lambda: c.met40()["fall"])
        self.assertTrue(c.met40()["fall"])
        pt.until(lambda: c.met40()["craters"], timeout=12)
        self.assertTrue(c.met40()["craters"])

    def test_guest_heals_in_red_pool_and_wades(self):
        from game.biomes import VITAL_POOL
        pt, g, a, c = self.pt, self.g, self.a, self.c
        p = self.st("player")
        tx, ty = int(p.x // TILE), int(p.y // TILE)
        for dy in range(-2, 3):
            for dx in range(-2, 3):
                g.world.set_tile(tx + dx, ty + dy, VITAL_POOL)
        pt.until(lambda: c.world.tile_at(tx, ty) == VITAL_POOL)
        h0 = p.health = 50.0
        x0 = p.x
        for _ in range(60):                                      # sıvının içinde yürür, Host geri çekmez
            g.update(0.05)
            pt.host.poll(0.05)
            pt.cs["Ayşe"].poll(0.05, 0.5, 0.0)
            pt.cs["Mert"].poll(0.05)
            time.sleep(0.003)
        self.assertGreater(p.health, h0 + 2)
        self.assertGreater(p.x, x0 + 10)
        self.assertLess(abs(c.player.x - p.x), 40)

    def test_drifts_built_on_guest(self):
        from game.v1040.storms import DRIFT
        g, c = self.g, self.c
        g.st40()["sand"] = 0.9
        self.pt.until(lambda: abs(c.st40()["sand"] - 0.9) < 0.1, timeout=4)
        self.assertGreater(c.st40()["sand"], 0.7)
        self.assertTrue(DRIFT)

    def test_looks_travel(self):
        pt = self.pt
        c = ClientSession("Elif", "tok-Elif")
        c.look = {"shirt_c": 3, "hair": "braid", "bilinmeyen": 1}
        c.connect_ip("127.0.0.1", pt.port)
        pt.cs["Elif"] = c
        pt.until(lambda: c.pending_start is not None)
        pt.cg["Elif"] = c.build_game()
        pt.until(lambda: (pt.cg["Mert"].remote_players.get("Elif") and pt.cg["Mert"].remote_players["Elif"].look))
        lk = pt.cg["Mert"].remote_players["Elif"].look
        self.assertEqual((lk["shirt_c"], lk["hair"]), (3, "braid"))
        self.assertNotIn("bilinmeyen", lk)
        self.assertNotEqual(self.g.look["shirt_c"], 3)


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


class TestInvite(unittest.TestCase):
    """Davetli dünya: tek kullanımlık kod."""

    def test_codes_are_single_use(self):
        pt = Party(0)
        AC.set_invite(pt.g)
        try:
            code = pt.host.new_invite()
            other = pt.host.new_invite()
            pt.join("Ayşe")
            a = pt.cs["Ayşe"]
            self.assertEqual(a.need_pw["kind"], "invite")
            a.send_password("ABCD-EFGH")
            self.assertTrue(pt.until(lambda: a.need_pw["left"] == AC.TRIES - 1))
            a.send_password(" %s " % code.lower().replace("-", " "))      # yazım farkı önemsiz
            self.assertTrue(pt.until(lambda: a.pending_start is not None))
            self.assertNotIn("mp_access", a.pending_start["world"])
            self.assertEqual(AC.codes(pt.g), [other])
            # aynı kod ikinci kişide çalışmaz
            m = pt.join("Mert")
            m.send_password(code)
            self.assertTrue(pt.until(lambda: m.need_pw["left"] == AC.TRIES - 1))
            self.assertEqual(pt.host.count(), 2)
            m.send_password(other)
            self.assertTrue(pt.until(lambda: m.pending_start is not None))
            # davetle giren kodsuz döner; başka cihaz aynı adla dönemez
            a.close()
            del pt.cs["Ayşe"]
            self.assertTrue(pt.until(lambda: pt.host.link_of("Ayşe") is None))
            bad = pt.join("Ayşe", token="başka")
            self.assertTrue(pt.until(lambda: bad.ended))
            del pt.cs["Ayşe"]
            pt.join("Ayşe")
            self.assertIn("Ayşe", pt.cg)
            del pt.cg["Ayşe"]
            # çıkarılan oyuncunun üyeliği biter
            pt.host.kick("Ayşe")
            pt.step(5)
            del pt.cs["Ayşe"]
            a = pt.join("Ayşe")
            self.assertNotIn("Ayşe", pt.cg)
            self.assertIsNotNone(a.need_pw)
            # kayıt: kodlar ve üyeler korunur
            new = pt.host.new_invite()
            g = Game.from_save(pt.g.to_save())
            self.assertEqual((AC.mode(g), AC.codes(g), AC.is_member(g, "Mert")), ("invite", [new], True))
        finally:
            pt.close()

    def test_full_world_keeps_code(self):
        pt = Party(5)
        pt.host.set_invite()                                          # içeridekiler üye sayılır
        try:
            self.assertTrue(all(AC.is_member(pt.g, n) for n in NAMES[:5]))
            code = pt.host.new_invite()
            c = pt.join("Yedinci")
            self.assertTrue(pt.until(lambda: c.ended))
            self.assertIn("dolu", c.end_reason)
            self.assertEqual(AC.codes(pt.g), [code])
            for _ in range(20):
                pt.host.new_invite()
            self.assertEqual(len(AC.codes(pt.g)), AC.MAX_CODES)
            AC.drop_code(pt.g, code)
            self.assertNotIn(code, AC.codes(pt.g))
        finally:
            pt.close()


class TestGroupSleep(unittest.TestCase):
    """Çok oyunculuda uyku: varsayılan herkes yatınca, ayarla yarısı yatınca."""

    def _bed(self, g, p):
        x, y = int(p.x // 32) + 1, int(p.y // 32)
        return g.surface.place("bed", x, y)

    def _party(self, n):
        pt = Party(n)
        g = pt.g
        g.animals.animals = []
        g.time = 0.9
        for a in g.all_actors():
            g.actor_state(a, "health").conditions.clear()
        return pt, g

    def test_everyone_must_sleep(self):
        pt, g = self._party(2)
        try:
            d0 = g.day
            bed = self._bed(g, g.player)
            self.assertEqual(g.rules["mp_sleep"], "all")
            self.assertTrue(g.use_bed(bed))
            self.assertEqual(g.sleep_count(), (1, 3))
            pt.step(5)
            self.assertGreater(g.time, 0.85)                          # tek kişi yatınca gece geçmez
            self.assertTrue(pt.until(lambda: pt.cg["Ayşe"].remote_players["Kaan"].sleeping))
            for n in ("Ayşe", "Mert"):
                a = g.guests[n]
                g.run_as(a, g.use_bed, bed)
            self.assertAlmostEqual(g.time % 1.0, 0.13, delta=0.15)
            self.assertEqual(g.day, d0 + 1)
            self.assertFalse(any(g.actor_state(a, "bedwait") for a in g.all_actors()))
        finally:
            pt.close()

    def test_half_and_waking(self):
        pt, g = self._party(3)                                        # 4 oyuncu: 2 kişi yeter
        try:
            pt.host.set_options({"mp_sleep": "half", "keep_inventory": "on", "x": 1})
            self.assertEqual(g.options.get("mp_sleep"), "half")
            self.assertNotIn("x", g.options)
            self.assertNotEqual(g.options.get("keep_inventory"), "on")          # hileler kayıtlı dünyada değişmez
            self.assertTrue(pt.until(lambda: pt.cg["Mert"].rules["mp_sleep"] == "half"))
            bed = self._bed(g, g.player)
            a, m = g.guests["Ayşe"], g.guests["Mert"]
            g.run_as(a, g.use_bed, bed)
            self.assertEqual(g.sleep_count(), (1, 2))
            self.assertTrue(pt.until(lambda: pt.cg["Ayşe"].bedwait))
            a.state["player"].x += 20                                 # hareket eden kalkar
            pt.cg["Ayşe"].player.x += 20
            pt.until(lambda: not a.state["bedwait"])
            self.assertEqual(g.sleep_count()[0], 0)
            self.assertTrue(pt.until(lambda: not pt.cg["Ayşe"].bedwait))
            t0, h0 = g.time, m.state["player"].hunger
            g.run_as(a, g.use_bed, bed)
            self.assertGreaterEqual(g.time, t0)
            g.use_bed(bed)
            self.assertLess(g.time, 0.3)
            self.assertAlmostEqual(m.state["player"].hunger, h0, delta=0.5)     # uyumayanın açlığı sıçramaz
            # ayrılan sayılmaz: 2 kişi kalınca ve ayar "all" iken yatan tek kişi, öteki çıkınca uyur
            pt.host.set_options({"mp_sleep": "all"})
            g.time = 0.9
            for n in ("Mert", "Deniz"):
                pt.host.kick(n)
            g.use_bed(bed)
            self.assertEqual(g.sleep_count(), (1, 2))
            pt.host.kick("Ayşe")
            g.sleep_tick()
            self.assertLess(g.time, 0.3)
        finally:
            pt.close()


class TestServer(unittest.TestCase):
    """Sunucu programı: sahipsiz dünya."""

    def _server(self, folder, **kw):
        import wildera_server as W
        cfg = dict(W.DEFAULTS, port=MP._free_port(), tohum="4242", mod="infinite")
        cfg.update(kw)
        srv = W.Server(folder, cfg)
        g = srv.g
        if g.day == 1 and not g.saved_guests:
            clear_around(g, *g.server_spawn(), r=9)
        pt = Party.__new__(Party)
        pt.g, pt.host, pt.port, pt.cs, pt.cg = g, srv.s, srv.s.server.port, {}, {}

        def step(n=1, dt=0.05):
            for _ in range(n):
                srv.step(dt)
                for c in list(pt.cs.values()):
                    c.poll(dt)
                time.sleep(0.003)
        pt.step = step
        return srv, pt

    def test_admin_password(self):
        import shutil
        import tempfile
        folder = tempfile.mkdtemp()
        srv, pt = self._server(folder, sifre="gizli", yonetici="patron")
        try:
            for n in ("Ayşe", "Mert", "Deniz"):
                pt.join(n, "gizli")
            a, m = pt.cs["Ayşe"].admin, pt.cs["Mert"].admin
            self.assertTrue(a.srv)
            # yetkisi olmayan hiçbir şey yapamaz
            m.kick("Ayşe")
            m.set_options({"mp_sleep": "half"})
            pt.step(6)
            self.assertEqual(srv.s.count(), 3)
            m.login("gizli")
            self.assertTrue(pt.until(lambda: "yanlış" in m.note))
            self.assertFalse(m.on)
            # doğru şifre
            a.login(" patron ")
            self.assertTrue(pt.until(lambda: a.on))
            self.assertEqual({r.peer_name for r in a.links}, {"Mert", "Deniz"})
            a.kick("Mert")
            self.assertTrue(pt.until(lambda: srv.s.count() == 2 and a.out_names() == ["Mert"]))
            c = pt.join("Mert", "gizli")                              # giriş şifresini bilse de dönemez
            self.assertTrue(pt.until(lambda: c.ended))
            a.unblock("Mert")
            self.assertTrue(pt.until(lambda: a.out_names() == []))
            pt.cg.pop("Mert", None)
            pt.join("Mert", "gizli")
            self.assertIn("Mert", pt.cg)
            a.set_options({"mp_sleep": "half", "time_speed": "slow", "start_kit": "basic"})
            a.set_perm("chest", False)
            self.assertTrue(pt.until(lambda: a.option("mp_sleep") == "half" and a.perms["chest"] is False))
            self.assertEqual(srv.g.rules["time_speed"], 0.6)
            self.assertNotEqual(srv.g.options.get("start_kit"), "basic")
            a.set_password("yeni")
            self.assertTrue(pt.until(lambda: AC._data(srv.g)["key"] == AC.key("yeni", AC.salt(srv.g))))
            for x in list(pt.cs.values()):
                x.close()
            srv.close()
            # yeniden başlayınca yöneticinin seçimleri kalır, ayar dosyası değişirse o geçerli olur
            srv, pt = self._server(folder, sifre="gizli", yonetici="patron")
            self.assertEqual(AC._data(srv.g)["key"], AC.key("yeni", AC.salt(srv.g)))
            self.assertFalse(srv.s.perms["chest"])
            self.assertEqual(srv.g.rules["mp_sleep"], "half")
            pt.join("Ayşe", "yeni")
            a = pt.cs["Ayşe"].admin
            a.login("patron")
            self.assertTrue(pt.until(lambda: a.on))
            a.set_invite()
            self.assertTrue(pt.until(lambda: a.access_mode() == "invite"))
            a.new_invite()
            self.assertTrue(pt.until(lambda: len(a.invite_codes()) == 1))
            pt.join("Deniz", a.invite_codes()[0])
            self.assertIn("Deniz", pt.cg)
            srv.close()
            srv, pt = self._server(folder, sifre="baska", yonetici="")
            self.assertEqual(AC.mode(srv.g), "password")
            self.assertEqual(AC._data(srv.g)["key"], AC.key("baska", AC.salt(srv.g)))
            pt.join("Ayşe", "baska")
            a = pt.cs["Ayşe"].admin
            a.login("")
            a.login("x")
            self.assertTrue(pt.until(lambda: "konmamış" in a.note))
        finally:
            pt.close()
            shutil.rmtree(folder, ignore_errors=True)

    def test_admin_tries_limited(self):
        import shutil
        import tempfile
        folder = tempfile.mkdtemp()
        srv, pt = self._server(folder, yonetici="patron")
        try:
            pt.join("Ayşe")
            a = pt.cs["Ayşe"].admin
            for k in range(5):
                a.login("yok%d" % k)
                self.assertTrue(pt.until(lambda: "(%d hak" % (4 - k) in a.note))
            a.login("patron")
            self.assertTrue(pt.until(lambda: "Bir dakika" in a.note))
            self.assertFalse(a.on)
        finally:
            pt.close()
            shutil.rmtree(folder, ignore_errors=True)

    def test_invite_server(self):
        import shutil
        import tempfile
        folder = tempfile.mkdtemp()
        srv, pt = self._server(folder, davetli=True)
        try:
            srv.command("davet")
            code = AC.codes(srv.g)[0]
            c = pt.join("Ayşe", code)
            self.assertIn("Ayşe", pt.cg)
            c.close()
            srv.close()
            srv, pt = self._server(folder, davetli=True)               # yeniden başlatınca üyelik kalır
            pt.join("Ayşe")
            self.assertIn("Ayşe", pt.cg)
        finally:
            pt.close()
            shutil.rmtree(folder, ignore_errors=True)

    def test_world_without_owner(self):
        import shutil
        import tempfile
        folder = tempfile.mkdtemp()
        srv, pt = self._server(folder, sifre="gizli")
        try:
            pt.join("Ayşe", "gizli")
            pt.join("Mert", "gizli")
            g = srv.g
            self.assertEqual(srv.s.count(), 2)
            pt.until(lambda: pt.cg["Ayşe"].remote_players)
            self.assertEqual(set(pt.cg["Ayşe"].remote_players), {"Mert"})          # Host oyuncusu görünmez
            self.assertNotIn("Sunucu", pt.cg["Ayşe"].remote_players)
            p = g.guests["Ayşe"].state["player"]
            t0 = g.play_time
            # yerdeki eşyayı gözcü değil oyuncu alır
            g.world.spawn_drop(["wood", 3], p.x, p.y)
            pt.until(lambda: g.actor_state(g.guests["Ayşe"], "inventory").count("wood") +
                     g.actor_state(g.guests["Mert"], "inventory").count("wood") == 3)
            self.assertEqual(g.inventory.count("wood"), 0)
            self.assertGreater(g.play_time, t0)
            # ölen başlangıçta doğar
            p.health = 0
            pt.until(lambda: g.actor_state(g.guests["Ayşe"], "dead"))
            pt.cg["Ayşe"].respawn()
            pt.until(lambda: not g.actor_state(g.guests["Ayşe"], "dead"))
            sx, sy = g.server_spawn()
            p = g.guests["Ayşe"].state["player"]
            self.assertLess(abs(p.x - sx) + abs(p.y - sy), 60)
            # herkes madendeyken de dünya işler
            for n in ("Ayşe", "Mert"):
                with g.acting(g.guests[n]):
                    g._enter_layer(1, g.player.x, g.player.y)
            pt.step(20)
            self.assertEqual(pt.cg["Ayşe"].depth, 1)
            # herkes çıkınca zaman durur
            for c in list(pt.cs.values()):
                c.close()
            pt.until(lambda: not g.guests)
            t1 = g.play_time
            pt.step(10)
            self.assertEqual(g.play_time, t1)
        finally:
            for c in pt.cs.values():
                c.close()
            srv.close()
        try:                                                   # yeniden açılınca dünya ve oyuncular yerinde
            srv, pt = self._server(folder, sifre="gizli")
            self.assertEqual(srv.g.play_time, t1)
            self.assertIn("Ayşe", srv.g.saved_guests)
            c = pt.join("Ayşe", "gizli", token="hırsız")        # başkasının karakteri alınamaz
            self.assertTrue(c.ended)
            pt.join("Ayşe", "gizli")
            self.assertIn("Ayşe", srv.g.guests)
        finally:
            pt.close()
            shutil.rmtree(folder, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
