"""v1.0.0.3.7 birim testleri: 3.4 cihaz hataları, yerleşim (v1.2.3), ticaret yolları (v1.2.4), loncalar (v1.2.5)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from game.game_state import Game  # noqa: E402
from game.items import ITEMS  # noqa: E402
from game.nature import NATURE  # noqa: E402
from game.villages import villages_near_tile  # noqa: E402
from game.v1037 import settlement as S  # noqa: E402
from game.v1037 import trade as T  # noqa: E402
from game.v1037 import guilds as G  # noqa: E402


def _found(g, name="Yeniköy"):
    p = g.player
    x0, y0 = p.x, p.y
    g.inventory.add("settlement_banner", 2)
    for ox, oy in [(90, 0), (0, 90), (-90, 0), (0, -90), (90, 90), (-90, -90), (130, 0), (0, 130)]:
        p.x, p.y = x0 + ox * 32, y0 + oy * 32
        g.world.ensure_chunks(p.x, p.y, 2, 3, budget=99)
        ok, sid = g.found_settlement(name)
        if ok:
            return sid
    return None


def _visit_village(g):
    p = g.player
    v = villages_near_tile(g.world, int(p.x // 32), int(p.y // 32), 1)[0]
    p.x, p.y = (v["cx"] + 0.5) * 32, (v["cy"] - 3.5) * 32
    g.world.ensure_chunks(p.x, p.y, 2, 3, budget=99)
    for _ in range(40):
        g.update(0.1)
    return v


class Bugs(unittest.TestCase):
    def test_wood_has_species_name(self):
        self.assertEqual(ITEMS["wood"]["name"], "Meşe Odunu")
        self.assertIn("beech_wood", ITEMS)
        self.assertIn("dry_wood", ITEMS)

    def test_drops_match_source(self):
        self.assertNotIn("fiber", NATURE["oak"]["drops"])
        self.assertIn("ice", NATURE["ice_pillar"]["drops"])
        self.assertNotIn("stone", NATURE["ice_pillar"]["drops"])

    def test_raw_gems_and_cutting(self):
        g = Game(seed=3)
        for gem in ("diamond", "emerald", "ruby"):
            self.assertIn("raw_" + gem, ITEMS)
            self.assertIn("cut_" + gem, g.recipe_by_id)
        self.assertTrue(any(r["out"] == "brick" for r in g.recipe_by_id.values()))   # 3.6 ya da 3.7 tarifi

    def test_fishing_ignores_cast_press(self):
        g = Game(seed=4)
        g.fishing = {"t": 5, "env": "fresh", "tile": (0, 0), "bait": None, "state": "wait", "biome": "meadow"}
        g.interact_held = True
        g._fish_v1037_tick(0.1)
        g.reel()
        self.assertIsNotNone(g.fishing, "oltayı atan aynı basış 'erken çektin' dememeli")

    def test_sleep_runs_day_cycle(self):
        g = Game(seed=5)
        g.time = 0.85
        d0 = g.day
        g.shelter = {"sheltered": True}
        for a in list(g.animals.animals):
            g.animals.animals.remove(a)
        bed = {"id": "x", "tx": int(g.player.x // 32), "ty": int(g.player.y // 32), "kind": "bed"}
        self.assertTrue(g.sleep(bed))
        self.assertTrue(g.sleeping)
        seen = set()
        n = 0
        while g.sleeping and n < 3000:
            g.update(1 / 60)
            seen.add(round(g.time * 40))
            n += 1
        self.assertFalse(g.sleeping)
        self.assertEqual(g.day, d0 + 1)
        self.assertGreater(len(seen), 8, "uyurken saat adım adım ilerlemeli")

    def test_creative_survival_option(self):
        c = Game(seed=5, mode="creative", options={"creative_survival": "on"})
        self.assertTrue(c.rules["needs"])
        self.assertTrue(c.creative_survival())
        self.assertFalse(Game(seed=5, mode="creative").rules["needs"])

    def test_stone_and_brick_variants(self):
        g = Game(seed=6)
        g.build = {"piece": "wood_wall", "rot": 0, "remove": False, "wood": None}
        mats = {g.build_cycle_wood() for _ in range(14)}
        self.assertIn("stone", mats)
        self.assertIn("brick", mats)
        g.build["wood"] = "stone"
        g.inventory.add("stone", 30)
        self.assertIn("stone", g.build_cost("wood_wall"))
        self.assertNotIn("wood", g.build_cost("wood_wall"))


class Ecology(unittest.TestCase):
    def test_real_world_biomes_have_new_life(self):
        from game.biomes import BIOMES, BIOME_REV, GRASS, flora_pick
        from game.entities import SPECS
        from game.v1037 import ecology as EC
        self.assertGreaterEqual(BIOME_REV, 13)
        for k in EC.NEW_SPECS:
            self.assertIn(k, SPECS)
        fa = [k for k, _ in BIOMES["savanna"]["fauna"]]
        for k in ("lion", "zebra", "giraffe", "elephant"):
            self.assertIn(k, fa)
        self.assertIn("reindeer", [k for k, _ in BIOMES["tundra"]["fauna"]])
        import random
        r = random.Random(3)
        picks = {flora_pick("savanna", GRASS, r.random()) for _ in range(5000)}
        self.assertIn("acacia", picks)
        old = {flora_pick("savanna", GRASS, r.random(), rev=12) for _ in range(5000)}
        self.assertNotIn("acacia", old, "eski bölgelerin bitki tablosu değişmemeli")

    def test_new_woods_count_as_wood(self):
        g = Game(seed=11)
        g.inventory.add("acacia_wood", 5)
        self.assertGreaterEqual(g.inventory.count("wood"), 5)
        from game.nature import NATURE
        self.assertIn("acacia_wood", NATURE["acacia"]["drops"])

    def test_sprites_exist(self):
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        from game.v1037 import ecology as EC
        for k in list(EC.NEW_SPECS):
            self.assertTrue(os.path.exists(os.path.join(root, "assets", "sprites", k + "_0.png")), k)
        for k in EC.NEW_NATURE:
            self.assertTrue(os.path.exists(os.path.join(root, "assets", "sprites", k + ".png")), k)


class Settlements(unittest.TestCase):
    def test_catalog(self):
        self.assertEqual(len(S.TIERS), 6)
        self.assertGreaterEqual(len(S.B), 38)

    def test_found_build_grow_and_save(self):
        g = Game(seed=12345)
        sid = _found(g)
        self.assertIsNotNone(sid)
        rec = g.settlement(sid)
        rec["store"].update({"wood": 400, "stone": 300, "rope": 20, "wheat": 60})
        g.inventory.add("wood", 300)
        g.inventory.add("stone", 200)
        g.inventory.add("rope", 20)
        import math
        built = 0
        for bt in ("small_house", "small_house", "depot", "well", "garden"):
            g.settle_place_start(sid, bt)
            done = False
            for d in (5, 7, 9):
                for ang in range(0, 360, 25):
                    g.player.x = (rec["cx"] + 0.5 + math.cos(math.radians(ang)) * d) * 32
                    g.player.y = (rec["cy"] + 0.5 + math.sin(math.radians(ang)) * d) * 32
                    prev = g.settle_place_preview()
                    if prev and prev[1] and g.settle_place_confirm():
                        done = True
                        break
                if done:
                    break
            built += done
            g.s_place = None
        self.assertGreaterEqual(built, 4)
        for _ in range(6):
            g.day += 1
            g._settle_catch_up(rec)
        self.assertGreaterEqual(g.settle_stats(rec)["residents"], 1)
        g2 = Game.from_save(g.to_save())
        self.assertIn(sid, g2.setl["list"])
        self.assertEqual(len(g2.settlement(sid)["buildings"]), len(rec["buildings"]))

    def test_linked_village_is_fed(self):
        g = Game(seed=77)
        _visit_village(g)
        vil = [r for r in g.settlements() if r["kind"] == "village"]
        self.assertTrue(vil)
        rec = vil[0]
        for _ in range(5):
            g.day += 1
            g._settle_catch_up(rec)
        self.assertGreater(g.settle_stats(rec)["food_days"], 0.5)

    def test_price_bounds(self):
        g = Game(seed=8)
        sid = _found(g)
        rec = g.settlement(sid)
        for k in ("wood", "stone", "bread"):
            base = ITEMS[k].get("value", 1) if isinstance(ITEMS[k], dict) else 1
            p = g.settle_price(rec, k)
            self.assertGreater(p, 0)
            del base


class Trade(unittest.TestCase):
    def test_catalogs(self):
        self.assertEqual(len(T.ROADS), 10)
        self.assertEqual(len(T.MERCHANTS), 10)

    def test_route_caravan_market_contract(self):
        g = Game(seed=77)
        _visit_village(g)
        sid = _found(g)
        rec = g.settlement(sid)
        rec["store"].update({"wood": 60, "stone": 40, "wheat": 30})
        vil = [r for r in g.settlements() if r["kind"] == "village"][0]
        ok, rid = g.route_create(sid, vil["id"], goods={"wood": 20, "wheat": 10})
        self.assertTrue(ok)
        r = g.trade["routes"][rid]
        g._trade_second()
        for _ in range(4000):
            g.update_trade(1.0)
            if r["trips"]:
                break
        self.assertGreaterEqual(r["trips"], 1)
        g.inventory.add("coin", 200)
        self.assertTrue(g.market_buy(sid, "wood", 2)[0])
        offs = g.contract_offers(sid)
        self.assertTrue(offs)
        g2 = Game.from_save(g.to_save())
        self.assertIn(rid, g2.trade["routes"])


class Guilds(unittest.TestCase):
    def test_catalogs(self):
        self.assertEqual(len(G.RANKS), 6)
        self.assertEqual(len(G.GUILDS), 13)
        self.assertEqual(len(G.SECRET), 8)
        self.assertGreaterEqual(sum(len(v[1]) for v in G.GROUPS.values()), 50)

    def test_xp_join_tree(self):
        g = Game(seed=77)
        _visit_village(g)
        for _ in range(30):
            g.guild_xp_event("crafted", 1)
            g.guild_xp_event("smelt", 1)
        self.assertGreater(sum(g.prof["xp"].values()), 0)
        ok, _ = g.guild_join("smiths")
        self.assertTrue(ok)
        self.assertIn("smiths", g.prof["guilds"])
        qs = g.guild_quest_offers("smiths")
        self.assertTrue(qs)
        g2 = Game.from_save(g.to_save())
        self.assertIn("smiths", g2.prof["guilds"])


if __name__ == "__main__":
    unittest.main()
