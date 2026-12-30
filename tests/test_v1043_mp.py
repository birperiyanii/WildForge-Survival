"""1.0.0.4.3 çok oyunculu: misafir yeni pencereleri, boyayı, büyüyü, devreleri, planları kullanır; Kolay Yolculuk birlikte oynanır."""
import unittest

from game.config import TILE
from game.game_state import Game
from game.v1043 import dye_data as DD, dyes43 as DY, enchant as EN, mech43 as X
from tests.test_multiplayer import clear_around
from tests.test_v1040_mp import Party


class Guest(unittest.TestCase):
    def setUp(self):
        self.pt = pt = Party(1)
        self.g, self.c = pt.g, pt.cg["Ayşe"]
        self.a = next(q for q in self.g.all_actors() if q.name == "Ayşe")
        pt.until(lambda: self.c.remote_players)
        with self.g.acting(self.a):
            p = self.g.player
            self.x, self.y = int(p.x // TILE), int(p.y // TILE)
            clear_around(self.g, p.x, p.y, 9)
            self.g.inventory.slots[:] = [None] * self.g.inventory.size
        self.g.animals.animals = []

    def tearDown(self):
        self.pt.close()

    def bag(self, *slots):
        with self.g.acting(self.a):
            for i, s in enumerate(slots):
                self.g.inventory.slots[i] = s
            self.g.inventory._changed()

    def count(self, it):
        with self.g.acting(self.a):
            return self.g.inventory.count(it)

    def wait(self, f, t=8):
        self.assertTrue(self.pt.until(f, t))

    def look_at(self, x, y):
        """Misafir (x, y) karosunun altında durur, yukarı bakar."""
        for g in (self.g, self.c):
            with (self.g.acting(self.a) if g is self.g else _Null()):
                g.player.x, g.player.y = (x + .5) * TILE, (y + 1.5) * TILE
                g.player.facing = (0.0, -1.0)
                g.player.action_cd = 0.0

    def test_dye_window(self):
        self.bag(["dye_red", 2], [DD.PLASTER, 10])
        self.wait(lambda: self.c.inventory.count("dye_red") == 2)
        self.c.do43("dye43", 0, "inv", 1)
        self.wait(lambda: self.count(DY.mat_id("red")) == 8)
        self.wait(lambda: self.c.inventory.count(DY.mat_id("red")) == 8)
        it = next(i for i in ("leather_chest", "leather_armor", "leather_vest") if DY.ITEMS.get(i))
        self.bag(["dye_blue", 1], [it, 1, 50], ["bucket_water", 1])
        self.wait(lambda: self.c.inventory.count("bucket_water") == 1)
        self.c.do43("dye43", 0, "inv", 1)
        self.wait(lambda: DY.item_dye(self.c.inventory.slots[1]) == "blue")
        self.c.do43("dye43", -1, "inv", 1)
        self.wait(lambda: DY.item_dye(self.c.inventory.slots[1]) is None)

    def test_open_machine(self):
        """Misafir Otomatik Dokuma Tezgâhı'nı pencereden ve dokunarak kullanır; balçığı kendi biyomunun görünüşüyle görür."""
        from game.entities import Animal
        from game.v1043.modeview import build
        o = self.g.world.place("ev_loomm", self.x, self.y - 2)
        self.bag(["wool", 3])
        self.wait(lambda: self.c.world.obj_at(self.x, self.y - 2) and self.c.inventory.count("wool") == 3)
        self.c.do43("mv", "ever", "mput", o["id"], "wool")
        self.wait(lambda: o["data"].get("n") == 1)
        self.wait(lambda: self.c.world.obj_at(self.x, self.y - 2)["data"].get("n") == 1)
        self.assertEqual(build(self.g, "ever", "makine:" + o["id"])["title"], "Otomatik Dokuma Tezgâhı")
        o["data"]["t0"] -= 400
        self.g.world.mark_changed(o)
        self.c.do43("mv", "ever", "mtake", o["id"])
        self.wait(lambda: self.count("cloth") == 2)
        with self.g.acting(self.a):
            a = Animal("ooze_mid", self.g.player.x + 60, self.g.player.y, self.g.rng)
            self.g.animals.eco_new(a, variant="desert")
            a.keep = True
            self.g.animals.animals.append(a)
        self.wait(lambda: any(q.kind == "ooze_mid" and q.spec["name"] == "Çöl Peltesi" for q in self.c.animals.animals))

    def test_dye_placed(self):
        self.g.world.place("bed", self.x, self.y - 2)
        self.bag(["dye_green", 1])
        self.wait(lambda: self.c.world.obj_at(self.x, self.y - 2) and self.c.inventory.count("dye_green"))
        self.look_at(self.x, self.y - 2)
        self.c.hotbar_index = 0
        self.pt.step(8)
        self.look_at(self.x, self.y - 2)
        self.c.use_selected()
        self.wait(lambda: (self.c.world.obj_at(self.x, self.y - 2)["data"]).get("dye") == "green")

    def test_enchant(self):
        self.g.world.place("arcane_desk", self.x, self.y - 2)
        self.look_at(self.x, self.y - 2)
        self.bag(["iron_sword", 1, 100], [EN.STONE, 1])
        with self.g.acting(self.a):
            self.g.mxp = {"lv": 5, "xp": 0.0}
        self.wait(lambda: self.c.magic_xp()["lv"] == 5 and self.c.inventory.count(EN.STONE) == 1)
        self.c.do43("ench", "inv", 0, "keen_edge")
        self.wait(lambda: EN.ench_of(self.c.inventory.slots[0]).get("keen_edge") == 1)
        self.wait(lambda: self.c.magic_xp()["lv"] == 0)
        self.assertNotEqual(self.g.magic_xp(), {"lv": 5, "xp": 0.0})

    def test_circuit(self):
        a, b = self.g.world.place("lever43", self.x - 2, self.y - 2), self.g.world.place("lamp", self.x + 2, self.y - 2)
        self.bag(["link_tool", 1])
        self.wait(lambda: self.c.world.obj_at(self.x - 2, self.y - 2) and self.c.inventory.count("link_tool"))
        self.c.hotbar_index = 0
        for o in (a, b):
            self.look_at(o["tx"], o["ty"])
            self.pt.step(8)
            self.look_at(o["tx"], o["ty"])
            self.c.use_selected()
            self.pt.step(6)
        self.assertEqual(a["data"].get("ln"), [b["id"]])
        self.wait(lambda: self.c.world.obj_at(self.x - 2, self.y - 2)["data"].get("ln") == [b["id"]])
        X.tap(self.g, a)
        self.wait(lambda: self.c.world.obj_at(self.x + 2, self.y - 2)["data"].get("sig"))

    def test_plan(self):
        for i in range(3):
            self.g.world.place("wood_floor", self.x + i, self.y - 3)
        self.wait(lambda: self.c.world.floor_at(self.x + 2, self.y - 3))
        self.c.do43("plan_save", self.x, self.y - 3, self.x + 2, self.y - 3)
        self.wait(lambda: len(self.c.plans43) == 1)
        self.bag(["wood", 50])
        self.wait(lambda: self.c.inventory.count("wood") == 50)
        self.c.do43("plan_put", 0, self.x, self.y + 3)
        self.wait(lambda: self.c.world.floor_at(self.x + 2, self.y + 3))
        self.wait(lambda: self.c.inventory.count("wood") < 50)

    def test_lock_and_quick(self):
        o = self.g.world.place("lock_chest", self.x, self.y - 2)
        self.look_at(self.x, self.y - 2)
        self.pt.step(8)
        self.c.do43("lock_set", o["id"], "4321")
        self.wait(lambda: self.g.codes43.get(o["id"]) == "4321")
        self.bag(["cooked_meat", 1])
        with self.g.acting(self.a):
            self.g.player.hunger = 20
        self.c.do43("quick43", "food")
        self.wait(lambda: self.count("cooked_meat") == 0)

    def test_corrupt_requests(self):
        for n, a in (("dye43", ["x", {}, 1]), ("ench", [None]), ("plan_put", [99, 1, 1]), ("lock_try", ["", ""]), ("yok", []),
                     ("bag43", [0, "move", 1, 99, 1, 99]), ("mv", ["ever", "buy", "x", -5, -5])):
            self.c.do43(n, *a)
        self.pt.step(15)
        self.assertEqual(self.pt.host.count(), 2)

    def test_look_reaches_others(self):
        look = {"gender": "female", "hair": "ponytail", "shirt": "dress", "pants": "skirt"}
        self.pt.cs["Ayşe"].look = look
        from game.net import sync40 as S
        q = S.clean_look(look)
        self.assertEqual({k: q.get(k) for k in look}, look)


class _Null:
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class Easy(unittest.TestCase):
    def test_easy_together(self):
        g = Game(seed=777, mode="easy")
        g.animals.animals = []
        pt = Party(1, game=g)
        try:
            c = pt.cg["Ayşe"]
            self.assertEqual(c.mode, "easy")
            self.assertTrue(c.world.easy)
            self.assertEqual({r["id"] for r in c.recipes}, {r["id"] for r in g.recipes})
            for x in range(-200, 200, 37):
                self.assertEqual(c.world.biome_at(x, x // 2), g.world.biome_at(x, x // 2))
            a = next(q for q in g.all_actors() if q.name == "Ayşe")
            with g.acting(a):
                g.inventory.add("wood", 9)
            self.assertTrue(pt.until(lambda: c.inventory.count("wood") >= 9))
            with g.acting(a):
                g.player.health = 0.0
                g.player.x += 5
            self.assertTrue(pt.until(lambda: c.dead, 6))
            with g.acting(a):
                self.assertGreaterEqual(g.inventory.count("wood"), 9)      # ölünce eşyalar kalır
            c.respawn()
            self.assertTrue(pt.until(lambda: not c.dead, 12))
        finally:
            pt.close()


if __name__ == "__main__":
    unittest.main()
