"""v1.0.0.3.7: kova, dökme, karışım, iksir, gölet bitkileri, boya, gaz maskesi, gaz bombası, rüzgâr, sızıntı,
lav + su."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from game.game_state import Game  # noqa: E402
from game.items import ITEMS  # noqa: E402
from game.config import TILE  # noqa: E402
from game import biomes as B, liquids as L  # noqa: E402
from game.v1037 import liquids37 as Q  # noqa: E402


def flat(seed=5):
    g = Game(seed=seed)
    p = g.player
    w = g.world
    tx, ty = int(p.x // TILE), int(p.y // TILE)
    for dx in range(-3, 8):
        for dy in range(-2, 3):
            o = w.obj_at(tx + dx, ty + dy)
            if o:
                w.remove_object(o)
            w.set_tile(tx + dx, ty + dy, B.GRASS)
    p.x, p.y = (tx + 0.5) * TILE, (ty + 0.5) * TILE
    p.dir, p.facing = "right", (1.0, 0.0)
    g.animals.animals = []
    w.__dict__["_dyn_gas"] = []
    return g, tx, ty


def hold(g, slot):
    g.inventory.slots[0] = slot
    g.hotbar_index = 0


class Buckets(unittest.TestCase):
    def test_fill_and_pour(self):
        g, tx, ty = flat()
        w = g.world
        w.set_tile(tx + 1, ty, B.MANA_POOL)
        hold(g, ["bucket", 1])
        self.assertEqual(g.context_action(), "use")
        g.use_selected()
        self.assertEqual(g.inventory.slots[0][0], "bucket_mana")
        self.assertEqual(w.tile_at(tx + 1, ty), B.MUD)                   # renkli gölet tükenir
        g.use_selected()                                                  # önündeki boş yere dök
        self.assertEqual(w.tile_at(tx + 1, ty), B.MANA_POOL)
        self.assertEqual(g.inventory.slots[0][0], "bucket")

    def test_water_does_not_run_out(self):
        g, tx, ty = flat()
        g.world.set_tile(tx + 1, ty, B.WATER)
        hold(g, ["bucket", 1])
        g.use_selected()
        self.assertEqual(g.inventory.slots[0][0], "bucket_water")
        self.assertEqual(g.world.tile_at(tx + 1, ty), B.WATER)

    def test_mixing(self):
        g, tx, ty = flat()
        w = g.world
        w.set_tile(tx + 2, ty, B.ENERGY_POOL)
        hold(g, ["bucket_mana", 1])
        g.use_selected()
        self.assertEqual(L.GROUP.get(w.tile_at(tx + 1, ty)), "mix_me")
        self.assertEqual(L.GROUP.get(w.tile_at(tx + 2, ty)), "mix_me")
        self.assertEqual(Q.mix_of("mana", "energy"), "mix_me")
        self.assertIsNone(Q.mix_of("mana", "mana"))
        self.assertEqual(len(Q.MIXES), 10)                     # 1.0.0.4: kırmızılı 4 karışım eklendi
        for t in Q.MIX_TILE.values():
            self.assertIn(t, L.LIQUID_TILES)

    def test_mix_pool_gives_both_effects(self):
        g, tx, ty = flat()
        p = g.player
        g.world.set_tile(tx, ty, Q.MIX_TILE["mix_me"])
        g.health.stamina = 20.0
        m0 = p.max_mana
        for _ in range(10):
            g.update(0.1)
        self.assertGreater(p.max_mana, m0)
        self.assertGreater(g.health.stamina, 20.0)


class Potions(unittest.TestCase):
    def test_recipe_and_effect(self):
        g, tx, ty = flat()
        r = g.recipe_by_id["lq_potion_mana"]
        self.assertEqual(r["station"], "alchemy")
        self.assertEqual(r["n"], 3)
        self.assertIn("violet_lily", r["needs"])
        self.assertEqual(r.get("back"), {"bucket": 1})
        hold(g, ["potion_energy", 1])
        g.health.stamina = 10.0
        g.use_selected()
        self.assertIn("lq_energy", g.buffs)
        self.assertAlmostEqual(g.buffs["lq_energy"][1], Q.POTION_TIME, delta=1)
        for _ in range(10):
            g.update(0.1)
        self.assertGreater(g.health.stamina, 10.0)

    def test_station_craft_returns_bucket(self):
        g, tx, ty = flat()
        st = g.world.place("alchemy", tx + 1, ty)
        g.inventory.add("bucket_mana", 1)
        g.inventory.add("violet_lily", 1)
        g.inventory.add("wooden_bowl", 3)
        self.assertTrue(g.station_craft(st, "lq_potion_mana", 1))
        self.assertEqual(g.inventory.count("bucket"), 1)


class Plants(unittest.TestCase):
    def test_pond_plants_grow_at_edges(self):
        g, tx, ty = flat()
        w = g.world
        for dx in range(2, 7):
            for dy in (-1, 0, 1):
                w.set_tile(tx + dx, ty + dy, B.SATIETY_POOL)
        for _ in range(40):
            g._pond_plants(rad=20)
            w.__dict__["_pondplant"] = set()
        kinds = {o["kind"] for o in w.objects.values()}
        self.assertIn("pond_rose_lotus", kinds)
        for grp, (iid, nm, kind, src, col) in Q.PLANT_INFO.items():
            self.assertIn(iid, ITEMS)
            self.assertTrue(os.path.exists(os.path.join(ROOT, "assets", "sprites", kind + ".png")))


class Dye(unittest.TestCase):
    def test_structure_and_item(self):
        g, tx, ty = flat()
        o = g.world.place("chest", tx + 1, ty)
        hold(g, ["dye_satiety", 3])
        g.use_selected()
        self.assertEqual(o["data"].get("dye"), "satiety")
        self.assertEqual(g.inventory.slots[0][1], 2)
        g.world.remove_object(o)
        g.use_selected()                                   # önde yapı yok: boyama penceresi istenir
        self.assertEqual(g.__dict__.get("_dye_panel"), 0)
        g.inventory.slots[3] = ["steel_sword", 1, 100]
        self.assertTrue(g.dye_item(0, ("inv", 3)))
        self.assertEqual(g.inventory.slots[3][3]["dye"], "satiety")
        g.inventory.slots[4] = ["wood", 10]
        self.assertFalse(g.dye_item(0, ("inv", 4)))       # yığın eşya boyanmaz
        g2 = Game.from_save(g.to_save())
        self.assertEqual(g2.inventory.slots[3][3]["dye"], "satiety")

    def test_only_dye_use(self):
        """Kullanıcı yalnız boyamayı istedi: sıvılardan yakıt, şarj vb. yok."""
        for grp in Q.GROUPS:
            self.assertNotIn("fuel", ITEMS["bucket_" + grp])
            self.assertIn("lq_dye_" + grp, Game(seed=1).recipe_by_id)


class Gas(unittest.TestCase):
    def test_mask_protects_and_filter_fills(self):
        g, tx, ty = flat()
        p = g.player
        g.rules["needs"] = True
        Q.add_gas(g.world, p.x, p.y, 3 * TILE, "fatigue_gas", 60)
        g.health.stamina = 80.0
        for _ in range(10):
            g.update(0.1)
        self.assertLess(g.health.stamina, 80.0)            # maskesiz: enerji tükenir
        g.equipment["accessory"] = ["gas_mask", 1, 240]
        g.health.stamina = 80.0
        for _ in range(10):
            g.update(0.1)
        self.assertGreaterEqual(g.health.stamina, 79.0)
        self.assertLess(g.equipment["accessory"][2], 240)  # filtre doluyor
        g.equipment["accessory"][2] = 0
        hold(g, ["gas_filter", 1])
        g.use_selected()
        self.assertEqual(g.equipment["accessory"][2], int(Q.MASK_FILTER))

    def test_flask_and_bomb(self):
        g, tx, ty = flat()
        p = g.player
        Q.add_gas(g.world, p.x, p.y, 3 * TILE, "mana_gas", 60)
        hold(g, ["gas_flask", 1])
        g.use_selected()
        self.assertEqual(g.inventory.slots[0][0], "gas_bomb_mana_gas")
        g.world.__dict__["_dyn_gas"] = []
        g.use_selected()
        self.assertEqual(len(g.__dict__["_gas_bombs"]), 1)
        for _ in range(10):
            g.update(0.1)
        self.assertEqual(len(g.world.__dict__["_dyn_gas"]), 1)

    def test_wind_drift_and_fixed(self):
        g, tx, ty = flat()
        w = g.world
        a = Q.wind_vec(0.0)
        b = Q.wind_vec(900.0)
        self.assertNotAlmostEqual(a[0], b[0], places=2)
        self.assertIn("swamp", Q.FIXED_GAS_BIOMES)

    def test_gas_leak(self):
        g, tx, ty = flat()
        g._gas_leak(g.player.x, g.player.y)
        self.assertEqual(len(g.world.__dict__["_dyn_gas"]), 1)


class LavaWater(unittest.TestCase):
    def test_lava_turns_to_stone_with_steam(self):
        g, tx, ty = flat()
        w = g.world
        w.set_tile(tx + 3, ty, B.LAVA)
        w.set_tile(tx + 4, ty, B.WATER)
        for _ in range(8):
            g.update(0.1)
        self.assertEqual(w.tile_at(tx + 3, ty), B.BASALT)
        self.assertTrue(any(d[3] == "steam" for d in w.__dict__["_dyn_gas"]))

    def test_steam_blocks_view(self):
        g, tx, ty = flat()
        Q.add_gas(g.world, g.player.x, g.player.y, 2 * TILE, "steam", 6)
        d0 = g.darkness()
        g.update(0.1)
        self.assertGreater(g.steam_blind, 0)
        self.assertGreaterEqual(g.darkness(), max(d0, 0.5) - 0.01)


class Icons(unittest.TestCase):
    def test_new_items_have_approved_icons(self):
        import json
        data = json.load(open(os.path.join(ROOT, "assets", "source", "item_icons_v1037.json"), encoding="utf-8"))
        new = ["bucket", "gas_mask", "gas_filter", "gas_flask"] + [k for k in ITEMS if k.startswith(
            ("bucket_", "potion_mix", "dye_", "gas_bomb_"))] + list(Q.PLANT.values())
        for k in new:
            self.assertIn(k, data, k)
            self.assertTrue(os.path.exists(os.path.join(ROOT, "assets", "sprites", "icon_%s.png" % k)), k)


if __name__ == "__main__":
    unittest.main()
