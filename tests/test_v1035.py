"""v1.0.0.3.5 testleri: PDF v1.0.0 Final ve v1.0.1 sistemleri (Kivy gerektirmez)."""

import os
import random
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from game import config as C
from game.config import TILE
from game.game_state import Game
from game import pollution as PL
from game import crane as CR
from game import special_caves as SC
from game import cave_fauna as CF
from game import biome_music as BM
from game import map_markers as MM
from game import quests_v100 as QV
from game import backups as BK
from game import records as RC
from game import progress as PG
from game.items import ITEMS
from game.recipes import RECIPE_BY_ID
from game.world import OBJ_SPECS
from game.worlds import WorldStore


def new_game(seed=1234):
    return Game(seed=seed)


class VersionTests(unittest.TestCase):
    def test_version(self):
        self.assertEqual(C.VERSION, "1.0.0.4.3.0")   # her sürüm bir öncekinin üstünde

    def test_apple_version(self):
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "packaging"))
        import wf_version
        self.assertEqual(wf_version.apple_short_version("1.0.0.3.5"), "1.0.35")
        self.assertEqual(wf_version.read_version(), C.VERSION)


class PollutionTests(unittest.TestCase):
    def test_emit_and_effects(self):
        p = PL.Pollution()
        for _ in range(60):
            p.emit("smelt", 10, 10)
        v = p.at(10, 10)
        self.assertGreater(v["air"], 0)
        fx = PL.effects(v)
        self.assertLessEqual(fx["plant_growth"], 1.0)
        self.assertGreaterEqual(fx["plant_growth"], 0.35)

    def test_decay_and_filter(self):
        p = PL.Pollution()
        for _ in range(40):
            p.emit("mine", 5, 5)
        before = p.at(5, 5)["soil"] + p.at(5, 5)["air"]
        self.assertTrue(p.add_filter(next(iter(PL.FILTERS)), 5, 5))
        for _ in range(120):
            p.tick(1.0, raining=1.0)
        after = p.at(5, 5)["soil"] + p.at(5, 5)["air"]
        self.assertLess(after, before)

    def test_dump_roundtrip(self):
        p = PL.Pollution()
        p.emit("tnt", 100, 100)
        q = PL.Pollution(p.dump())
        self.assertEqual(p.at(100, 100), q.at(100, 100))

    def test_registered(self):
        for fid in PL.FILTERS:
            self.assertIn(fid, ITEMS)
            self.assertIn(fid, OBJ_SPECS)


class CraneTests(unittest.TestCase):
    def test_registered(self):
        self.assertIn("crane", ITEMS)
        self.assertTrue(any(r for r in RECIPE_BY_ID if "crane" in r))

    def test_repair(self):
        obj = {"kind": "crane"}
        CR.ensure_data(obj)["wear"] = CR.MAX_WEAR
        self.assertFalse(CR.usable(obj))
        used, msg = CR.repair(obj, 0)
        self.assertEqual(used, 0)
        used, msg = CR.repair(obj, 99)
        self.assertGreater(used, 0)
        self.assertLess(CR.wear_frac(obj), 1.0)

    def test_network(self):
        n = CR.CraneNetwork()
        n.link((0, 1, 2), (1, 1, 2))
        self.assertEqual(n.partner((0, 1, 2)), (1, 1, 2))
        m = CR.CraneNetwork.load(n.dump())
        self.assertEqual(m.partner((1, 1, 2)), (0, 1, 2))

    def test_game_options(self):
        g = new_game()
        obj = g.world.place("crane", int(g.player.x // TILE) + 1, int(g.player.y // TILE))
        if obj is None:
            self.skipTest("yer dolu")
        self.assertTrue(g.crane_options(obj))


class SpecialCaveTests(unittest.TestCase):
    def test_deterministic(self):
        a = [SC.cave_type_at(7, d, x, 3) for d in (1, 2, 3, 4) for x in range(8)]
        b = [SC.cave_type_at(7, d, x, 3) for d in (1, 2, 3, 4) for x in range(8)]
        self.assertEqual(a, b)
        self.assertTrue(set(a) <= set(SC.CAVE_TYPES))

    def test_variety(self):
        seen = {SC.cave_type_at(s, d, x, y) for s in range(6) for d in (1, 2, 3, 4) for x in range(6) for y in range(6)}
        self.assertGreaterEqual(len(seen), 6)

    def test_info_and_danger(self):
        for ct in SC.CAVE_TYPES:
            self.assertTrue(SC.info(ct))
            SC.danger(ct, 3)
            SC.loot_for(ct, 3, random.Random(1))

    def test_hazard_tracker(self):
        h = SC.HazardTracker()
        for _ in range(30):
            h.tick(1.0, "lava")
        SC.HazardTracker(h.dump())


class CaveFaunaTests(unittest.TestCase):
    def test_all_species_decide(self):
        for kind in CF.CAVE_SPECS:
            for light in (0.0, 0.5, 1.0):
                r = CF.decide(kind, light, 80, player_light=120)
                self.assertIn("action", r)

    def test_light_matters(self):
        acts = set()
        for kind in CF.CAVE_SPECS:
            acts.add(CF.decide(kind, 0.0, 60, player_light=0)["action"])
            acts.add(CF.decide(kind, 1.0, 60, player_light=200)["action"])
        self.assertGreaterEqual(len(acts), 3)


class MusicTests(unittest.TestCase):
    def test_pick(self):
        self.assertTrue(BM.pick(menu=True))
        self.assertTrue(BM.pick(biome="forest"))
        self.assertNotEqual(BM.pick(depth=3), BM.pick(biome="forest"))

    def test_resolve_fallback(self):
        self.assertEqual(BM.resolve({"music_calm": 1}, "nonexistent_track_xyz"), "music_calm")

    def test_files_exist(self):
        root = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "sounds")
        missing = [t for t in BM.TRACKS if not os.path.exists(os.path.join(root, BM.sound_name(t) + ".wav"))]
        self.assertEqual(missing, [])

    def test_game_track(self):
        g = new_game()
        self.assertTrue(g.music_track(1.0))


class MapMarkerTests(unittest.TestCase):
    def test_wild_camps_deterministic(self):
        a = MM.wild_camps_near(42, 0, 0, 600)
        b = MM.wild_camps_near(42, 0, 0, 600)
        self.assertEqual(a, b)
        self.assertTrue(MM.camp_loot(42, 3, 4))

    def test_scan(self):
        g = new_game()
        g.scan_map_points()


class QuestTests(unittest.TestCase):
    def test_kinds(self):
        g = new_game()
        if not g.vstates:
            g.player.x += 1
        class N:
            id = "n1"
            prof = "farmer"
            d = {"vid": None}
        rng = random.Random(3)
        for kind in ("dig", "collect", "village", "event"):
            q = QV.make_v100_quest(g, N(), None, rng, kind=kind)
            if q is None:
                continue
            self.assertTrue(q["title"])
            self.assertGreaterEqual(q["n"], 1)
            QV.quest_progress(g, q)

    def test_event_sell(self):
        for e in list(QV.VILLAGE_EVENT_ACTS) + ["unknown", None, {"kind": "x"}]:
            mult, items = QV.event_sell(e)
            self.assertGreater(mult, 0)


class AchievementTests(unittest.TestCase):
    def test_added(self):
        ids = [a[0] if isinstance(a, (list, tuple)) else a for a in PG.ACH] if isinstance(PG.ACH, list) else list(PG.ACH)
        self.assertGreaterEqual(len(ids), 9)


class BackupTests(unittest.TestCase):
    def test_backup_restore(self):
        d = tempfile.mkdtemp()
        store = WorldStore(d)
        g = new_game()
        wid = "w1"
        g.day = 3
        store.save(wid, g.to_save())
        name = BK.make_backup(store, wid, force=True)
        self.assertTrue(name)
        self.assertEqual(len(BK.list_backups(store, wid)), 1)
        ok, msg = BK.restore(store, wid, name)
        self.assertTrue(ok, msg)
        for i in range(8):
            BK.make_backup(store, wid, force=True, now=1e9 + i)
        self.assertLessEqual(len(BK.list_backups(store, wid)), BK.KEEP)
        BK.delete_all(store, wid)
        self.assertEqual(BK.list_backups(store, wid), [])

    def test_records(self):
        d = tempfile.mkdtemp()
        s = RC.collect(WorldStore(d))
        RC.achievement_rows(s)
        RC.stat_rows(s)


class CustomWorldTests(unittest.TestCase):
    def test_multi_mode_rules(self):
        from game.modes import rules_for
        r = rules_for("infinite", {"extra_modes": ["brutal", "apocalypse"]})
        self.assertTrue(r["permadeath"])
        self.assertTrue(r["apocalypse"])
        self.assertGreaterEqual(r["enemy_dmg"], 1.5)
        r2 = rules_for("apocalypse", {"extra_modes": ["peaceful"]})
        self.assertFalse(r2["hostile"])

    def test_cheats_off_by_default(self):
        from game.modes import rules_for
        for m in ("infinite", "apocalypse", "creative", "peaceful"):
            r = rules_for(m, {})
            self.assertFalse(r["keep_inventory"])
            self.assertFalse(r["corpse_recover"])

    def test_death_drops_items(self):
        g = new_game()
        g.inventory.add("wood", 5)
        n0 = len(g.world.drops)
        g._die()
        self.assertGreater(len(g.world.drops), n0)


class WallAndRockTests(unittest.TestCase):
    def test_wall_edges_join(self):
        g = Game(seed=5, mode="creative")
        p = g.player
        tx, ty = int(p.x // TILE) + 2, int(p.y // TILE)
        for x in range(tx - 2, tx + 3):
            for y in range(ty - 2, ty + 3):
                o = g.world.obj_at(x, y)
                if o:
                    g.world.remove_object(o)
        g.build = {"piece": "wood_wall", "rot": 0, "cursor": (tx, ty), "remove": False}
        # 1.0.0.4.3: duvar bir karoda tek parçadır, köşesi komşusuna bakarak kendiliğinden birleşir (game/v1043/walls43.py)
        p.x, p.y = (tx - 0.7) * TILE, (ty + 0.5) * TILE
        for c in ((tx, ty), (tx + 1, ty), (tx, ty + 1)):
            g.build["cursor"] = c
            self.assertTrue(g.build_confirm())
        self.assertEqual({g.world.obj_at(*c)["kind"] for c in ((tx, ty), (tx + 1, ty), (tx, ty + 1))}, {"wood_wall"})

    def test_surface_cliff_mines(self):
        from game.biomes import CLIFF, ROCKY
        g = new_game()
        p = g.player
        g.inventory.slots = [None] * g.inventory.size
        g.inventory.add("pickaxe", 1)
        g.hotbar_index = 0
        p.dir, p.facing = "right", (1, 0)
        tx, ty = g.front_tile()
        o = g.world.obj_at(tx, ty)
        if o:
            g.world.remove_object(o)
        g.world.set_tile(tx, ty, CLIFF)
        for _ in range(20):
            p.action_cd = 0
            g.health.stamina = 100
            g.interact()
        self.assertEqual(g.world.tile_at(tx, ty), ROCKY)


class SaveTests(unittest.TestCase):
    def test_v1035_roundtrip(self):
        g = new_game()
        g.pollute("smelt", 3, 3)
        data = g.v050_dump()
        self.assertIn("v1035", data)
        g.v1035_second()


if __name__ == "__main__":
    unittest.main()


class SpacingAndAimTests(unittest.TestCase):
    def test_structures_spaced(self):
        import math
        from game.world import World
        w = World(1)
        for cy in range(10, 22):
            for cx in range(10, 22):
                w.load_chunk(cx, cy)
        pts = [(o["tx"], o["ty"]) for o in w.objects.values()
               if o["kind"] in ("cave_entrance", "fire_shrine", "dig_site")]
        self.assertTrue(pts)
        for i, a in enumerate(pts):
            for b in pts[i + 1:]:
                self.assertGreaterEqual(math.hypot(a[0] - b[0], a[1] - b[1]), w.SITE_GAP)

    def test_thrown_auto_aims_and_staff_uses_mana(self):
        from game.entities import Animal
        g = new_game()
        g.update(0.05)
        g.animals.animals.clear()
        p = g.player
        a = Animal("wolf", p.x, p.y + 120, g.rng)
        g.animals.animals.append(a)
        g.inventory.slots[g.hotbar_index] = ["throwing_knife", 5]
        p.facing = (1.0, 0.0)
        p.action_cd = 0
        g.projectiles.clear()
        g.try_weapon_attack()
        pr = g.projectiles[-1]
        self.assertGreater(pr["vy"], abs(pr["vx"]))
        g.inventory.slots[g.hotbar_index] = ["crystal_staff", 1]
        p.action_cd = 0
        m0 = p.mana
        g.try_weapon_attack()
        self.assertLess(p.mana, m0)
        p.mana = 2
        p.action_cd = 0
        g.projectiles.clear()
        g.try_weapon_attack()
        self.assertEqual(g.projectiles, [])
