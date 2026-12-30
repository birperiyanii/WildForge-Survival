"""1.0.0.4.3'ün öteki yenilikleri: maden takımları, büyü basma, boyalar, kaynak yığınları, büyük kayalar, haritalar, kamplar, takvim,
ay canlıları, bozulma, özel sandıklar, görünüşler."""
import json
import os
import unittest

from game import biomes as B
from game.biomes import BIOMES
from game.config import TILE
from game.entities import Animal
from game.game_state import Game
from game.items import ITEMS
from game.nature import NATURE
from game.recipes import RECIPES, STATIONS
from game.v1043 import bigrocks43 as BR, camp_data as CD, chests43 as CH, dye_data as DD, dyes43 as DY, enchant as EN, farm43 as FM, \
    look43 as LK, maps43 as MP, metals as MT, moon43 as MO, piles43 as PL, quick43 as Q, woods43 as WD
from tests.test_v1042_use import flat, go, hold, mk

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPR = os.path.join(ROOT, "assets", "sprites")


def clear(g):
    g.inventory.slots[:] = [None] * len(g.inventory.slots)
    g.world.drops[:] = []


def got(g):
    out = {}
    for s in g.inventory.slots:
        if s:
            out[s[0]] = out.get(s[0], 0) + s[1]
    for d in g.world.drops:
        out[d["item"]] = out.get(d["item"], 0) + d.get("n", 1)
    return out


def beat(g, o, n=200):
    """Nesne kalkana kadar toplar → vuruş sayısı."""
    for i in range(n):
        if g.world.objects.get(o["id"]) is not o:
            return i
        g.player.action_cd = 0
        g.player.health = g.player.stamina = 100.0
        g.interact()
    return n


class Metals(unittest.TestCase):
    def test_98_pieces(self):
        by = {}
        for r in RECIPES:
            by.setdefault(r["out"], []).append(r)
        n = 0
        for m, d in MT.METALS.items():
            for p in MT.PIECES:
                it = "%s_%s" % (m, p)
                self.assertIn(it, ITEMS, it)
                self.assertTrue(by.get(it), it)
                self.assertTrue(any(d["mat"] in r["needs"] for r in by[it]), it)
                self.assertTrue(os.path.exists(os.path.join(SPR, "icon_%s.png" % it)), it)
                n += 1
        self.assertEqual(n, 98)

    def test_equip_each(self):
        g = mk(4)
        for m in MT.METALS:
            for p, s in (("helmet", "head"), ("chest", "chest"), ("gloves", "hands"), ("pants", "legs"), ("boots", "feet"), ("shield", "offhand")):
                it = next((i for i in ("%s_%s" % (m, p)) if i in ITEMS), None)
                if it is None:
                    continue
                clear(g)
                g.rules["creative"] = True
                g.inventory.slots[0] = [it, 1, ITEMS[it]["durability"]]
                g.equip(0)
                self.assertEqual(g.equipment[s][0], it)


class Enchant(unittest.TestCase):
    def test_every_spell(self):
        g = mk(4)
        g.rules["creative"] = True
        gear = {}
        for i, d in ITEMS.items():
            k = EN.kind_of(i)
            if k and not d.get("retired"):
                gear.setdefault(k, i)
        for eid in EN.E:
            it = next((i for i in ITEMS if EN.fits(eid, i)), None)
            self.assertIsNotNone(it, eid)
            clear(g)
            g.inventory.slots[0] = [it, 1, ITEMS[it]["durability"]]
            top = EN.max_level(eid, it)
            for lv in range(top):
                self.assertTrue(g.enchant(("inv", 0), eid), eid)
            self.assertEqual(EN.ench_of(g.inventory.slots[0])[eid], top)
            self.assertFalse(g.enchant(("inv", 0), eid))
            sl = ITEMS[it].get("slot")
            if sl and ITEMS[it].get("cat") == "armor":
                g.equip(0)
                g._ench43 = None
                self.assertGreater(g.ench_sum(eid), 0, eid)
        self.assertEqual(len(EN.E), 66)
        for _ in range(20):
            g.update(0.05)

    def test_cost_and_clash(self):
        g = mk(4)
        x, y = flat(g)
        g.world.place("arcane_desk", x, y - 2)
        go(g, x, y - 1)
        clear(g)
        g.inventory.slots[0] = ["iron_sword", 1, 100]
        g.inventory.add(EN.STONE, 3)
        self.assertFalse(g.enchant(("inv", 0), "keen_edge"))    # büyü seviyesi yok
        g.magic_xp()["lv"] = 20
        self.assertTrue(g.enchant(("inv", 0), "keen_edge"))
        self.assertEqual((g.magic_xp()["lv"], g.inventory.count(EN.STONE)), (15, 2))
        self.assertFalse(g.enchant(("inv", 0), "grave_ward"))   # çakışan
        self.assertTrue(g.enchant(("inv", 0), "keen_edge"))
        self.assertEqual((g.magic_xp()["lv"], g.inventory.count(EN.STONE)), (5, 0))
        h = Game.from_save(json.loads(json.dumps(g.to_save())))
        self.assertEqual(EN.ench_of(h.inventory.slots[0]), {"keen_edge": 2})


class Dyes(unittest.TestCase):
    def test_recipes(self):
        by = {r["out"]: r for r in RECIPES}
        self.assertEqual(len(DD.DYES), 16)
        for k, (_n, _c, needs) in DD.DYES.items():
            r = by["dye_" + k]
            self.assertEqual((r["needs"], r["n"], r["station"]), (needs, 2, DD.VAT), k)
        self.assertIn(DD.VAT, STATIONS)
        self.assertFalse([r for r in RECIPES if r["out"].startswith("dye_") and any(q.startswith(("lq_", "bucket_")) for q in r["needs"])])

    def test_what_is_dyeable(self):
        for i in ("leather_chest", "wool_cape", "pet_collar"):
            if i in ITEMS:
                self.assertTrue(DY.dyeable_item(i), i)
        self.assertGreater(sum(DY.dyeable_item(i) for i in ITEMS), 20)
        for i in ("iron_chest", "iron_sword", "iron_pickaxe", "raft", "boat"):
            if i in ITEMS:
                self.assertFalse(DY.dyeable_item(i), i)
        for m in MT.METALS:
            for p in MT.PIECES:
                self.assertFalse(DY.dyeable_item("%s_%s" % (m, p)))

    def test_plaster_batch_and_bucket(self):
        g = mk(4)
        clear(g)
        g.inventory.slots[0] = ["dye_red", 2]
        g.inventory.slots[1] = [DD.PLASTER, 20]
        self.assertTrue(g.do43("dye43", 0, "inv", 1))
        self.assertEqual((g.inventory.count(DY.mat_id("red")), g.inventory.count(DD.PLASTER), g.inventory.count("dye_red")), (8, 12, 1))
        i = next(i for i, s in enumerate(g.inventory.slots) if s and s[0] == DY.mat_id("red"))
        self.assertFalse(g.do43("dye43", -1, "inv", i))         # kova yok
        g.inventory.add("bucket_water", 1)
        self.assertTrue(g.do43("dye43", -1, "inv", i))
        self.assertEqual((g.inventory.count(DD.PLASTER), g.inventory.count("bucket")), (20, 1))

    def test_placed(self):
        g = mk(4)
        x, y = flat(g)
        g.world.place("bed", x, y - 2)
        o = g.world.obj_at(x, y - 2)
        go(g, x, y - 1)
        clear(g)
        g.inventory.slots[0] = ["dye_blue", 1]
        g.use_dye(0)
        self.assertEqual((o["data"].get("dye"), g.inventory.count("dye_blue")), ("blue", 0))
        g.inventory.slots[0] = ["bucket_water", 1]
        g.bucket_pour(0)
        self.assertIsNone(o["data"].get("dye"))
        g.world.remove_object(o)
        for k in ("wood_wall", "chest", "wood_door"):           # odun yapı, sandık, kapı boyanmaz
            g.world.place(k, x, y - 2)
            o = g.world.obj_at(x, y - 2)
            g.inventory.slots[0] = ["dye_blue", 1]
            g.use_dye(0)
            self.assertIsNone(o["data"].get("dye"), k)
            g.world.remove_object(o)
        h = Game.from_save(json.loads(json.dumps(g.to_save())))
        self.assertEqual(h.inventory.count("dye_blue"), 1)


class Gather(unittest.TestCase):
    def setUp(self):
        self.g = mk(4)
        self.x, self.y = flat(self.g)

    def take(self, k, tool=None):
        g = self.g
        clear(g)
        if tool:
            hold(g, tool)
        g.world.place(k, self.x, self.y - 2)
        o = g.world.obj_at(self.x, self.y - 2)
        go(g, self.x, self.y - 1)
        n = beat(g, o)
        r = got(g)
        if tool:
            r.pop(tool, None)
        if g.world.objects.get(o["id"]) is o:
            g.world.remove_object(o)
        g.world.regrow[:] = []
        return n, r

    def test_piles(self):
        tool = {"shovel": "iron_shovel", "axe": "iron_axe", "pickaxe": "iron_pickaxe", None: None}
        for k, (src, big) in PL.KINDS.items():
            _n, items, t, hand, much, by = PL.PILES[src]
            if by:
                n, r = self.take(k)
                self.assertEqual({i: r.get(i) for i in items}, {i: hand[big] for i in items}, k)
            else:
                self.assertEqual(self.take(k), (200, {}), k)
            if t:
                m, r = self.take(k, tool[t])
                self.assertGreaterEqual(r.get(items[0], 0), much[big], k)
                if by:
                    self.assertLess(m, n, k)

    def test_rocks(self):
        for small, (it, *_r) in WD.STONES.items():
            _n, r = self.take(small, "iron_pickaxe")
            self.assertEqual(r.get(it), 3, small)
        for big, (small, drops) in BR.BIG.items():
            _n, r = self.take(big, "star_pickaxe")
            for i, n in drops.items():
                self.assertGreaterEqual(r.get(i, 0), n, big)
            self.assertTrue(os.path.exists(os.path.join(SPR, big + ".png")) or
                            os.path.exists(os.path.join(ROOT, "assets", "packs", "yenitarz", big + ".png")), big)


class Maps(unittest.TestCase):
    def test_each_map(self):
        g = mk(4)
        g.world.ensure_chunks(g.player.x, g.player.y, 2, 3, budget=99)
        for it in ("site_map43", "temple_map", "ore_map", "treasure_map"):
            clear(g)
            n = len(g.map_markers)
            g.inventory.slots[0] = [it, 1]
            self.assertTrue(MP.use_map(g, 0), it)
            self.assertEqual(len(g.map_markers), n + 1, it)
        self.assertEqual(len(g.treasure43), 1)
        x, y = g.treasure43[0]
        go(g, x, y + 1)
        for _ in range(4):
            g.update(0.4)
        o = g.world.obj_at(x, y)
        self.assertEqual(o["kind"], "treasure_x43")
        clear(g)
        g.animals.animals = []
        go(g, x, y + 1)
        hold(g, "iron_shovel")
        self.assertLess(beat(g, o, 30), 30)
        self.assertGreaterEqual(got(g).get("coin", 0), 25)
        self.assertEqual(g.treasure43, [])

    def test_camps(self):
        real = [b for b in BIOMES if b in CD.CAMPS]
        self.assertGreaterEqual(len(real), 49)
        found = set()
        for seed in (4, 5, 6):
            g = mk(seed)
            for cy in range(-3, 4):
                for cx in range(-3, 4):
                    p = MP.camp_plan(g.world, cx, cy)
                    if p:
                        found.add(p["name"])
        self.assertGreater(len(found), 5)


class Calendar(unittest.TestCase):
    def test_moon_creatures(self):
        g = mk(4)
        flat(g)
        for k, (_m, _n, foods, res, _t) in MO.MOON.items():
            clear(g)
            a = Animal(k, g.player.x + 20, g.player.y, g.rng)
            g.animals.animals = [a]
            g.inventory.slots[0] = [foods[0], 1]
            self.assertIs(MO.near_moon(g), a)
            self.assertTrue(MO.feed(g, a, 0), k)
            self.assertEqual(got(g).get(res), 1)
        for it in ("ember_feather", "mist_pearl"):
            self.assertTrue(MO.use(g, it), it)
        g.update(0.05)

    def test_dates(self):
        g = mk(4)
        seen = set()
        for d in range(1, 61):
            g.day = d
            seen.add((g.date()[1], g.season))
            self.assertTrue(g.date_text())
        self.assertEqual(len({m for m, _s in seen}), 12)
        self.assertEqual(len({s for _m, s in seen}), 4)


class Home(unittest.TestCase):
    def test_spoil_and_icebox(self):
        import random
        g = mk(4)
        s = [["cooked_meat", 10], ["canned43", 5], ["stone", 5]]
        FM.spoil_slots(s, 60, random.Random(1))
        self.assertTrue(s[0] is None or s[0][0] == FM.ROTTEN if hasattr(FM, "ROTTEN") else True)
        self.assertEqual(s[1:], [["canned43", 5], ["stone", 5]])
        x, y = flat(g)
        o = g.world.place("icebox43", x, y - 2)
        inv = g.chest_inventory(o)
        self.assertEqual(len(inv.slots), 16)
        self.assertEqual(len(g.chest_inventory(g.world.place("chest", x + 2, y - 2)).slots), 24)

    def test_lock_chest(self):
        g = mk(4)
        x, y = flat(g)
        o = g.world.place("lock_chest", x, y - 2)
        go(g, x, y - 1)
        self.assertFalse(g.do43("lock_set", o["id"], "12a4"))
        self.assertTrue(g.do43("lock_set", o["id"], "1234"))
        self.assertFalse(g.do43("lock_try", o["id"], "9999"))
        self.assertTrue(g.do43("lock_try", o["id"], "1234"))
        self.assertIs(g.open_chest, o)

    def test_quick_keys(self):
        g = mk(4)
        clear(g)
        g.player.hunger = g.player.thirst = 20.0
        g.inventory.add("cooked_meat", 1)
        g.inventory.add("boiled_water", 1)
        self.assertTrue(g.do43("quick43", "food"))
        self.assertTrue(g.do43("quick43", "water"))
        self.assertGreater(g.player.hunger, 20)
        self.assertGreater(g.player.thirst, 20)
        self.assertFalse(g.do43("quick43", "food"))


class Looks(unittest.TestCase):
    def test_villagers(self):
        from PIL import Image
        d = os.path.join(ROOT, "assets", "npc43")
        with open(os.path.join(d, "index.json"), encoding="utf-8") as f:
            ix = json.load(f)
        self.assertEqual(len(ix["profs"]), 20)
        n = 0
        for b in os.listdir(d):
            if b.endswith(".png"):
                self.assertIn(b[:-4], BIOMES)
                with Image.open(os.path.join(d, b)) as im:
                    self.assertEqual(im.size[0], ix["w"] * 40)
                n += 1
        self.assertEqual(n, 24)

    def test_character(self):
        from game import transport as T, character as C
        files = set(os.listdir(SPR))
        for h in LK.HAIR43:
            self.assertIn(h, T.HAIR_STYLES)
            self.assertTrue(any(f.startswith("pc_hair_%s" % h) for f in files), h)
        for h in LK.SHIRT43:
            self.assertTrue(any(f.startswith(("pc_shirt_%s" % h, "pc_x_shirt_%s" % h)) for f in files), h)
        for h in LK.PANTS43:
            self.assertTrue(any(f.startswith(("pc_pants_%s" % h, "pc_x_pants_%s" % h)) for f in files), h)
        for gd in LK.GENDERS:                                  # hiçbiri kapalı değil
            self.assertEqual(set(LK.ordered("hair", T.HAIR_STYLES, {"gender": gd})), set(T.HAIR_STYLES))


class SlotInfoTests(unittest.TestCase):
    """Bilgi taşıyan ama alet olmayan eşyalar (kaliteli ürün, harita, kitap) elde tutulunca oyun takılmamalı."""

    def test_hold_info_items(self):
        g = mk()
        for s in (["site_map43", 1, 0, {"t": "x", "c": [1, 2]}], ["site_map43", 1, None, {"t": "x", "c": [1, 2]}],
                  ["wheat", 3, 0, {"q": 2}], ["grimoire_fire", 1]):
            g.inventory.slots[0], g.hotbar_index = s, 0
            self.assertIsNone(g.current_tool())
            g.update(0.05)
            g.interact()

    def test_farm_world_does_not_search_sites(self):
        from game.v1042 import sites as S
        g = Game(seed=5, mode="farm")
        self.assertFalse(S.prep(g.world, 0, 0))
        g = Game(seed=5, mode="infinite")
        n = 0
        while S.prep(g.world, 0, 0) and n < 5000:
            n += 1
        self.assertLess(n, 5000)


if __name__ == "__main__":
    unittest.main()
