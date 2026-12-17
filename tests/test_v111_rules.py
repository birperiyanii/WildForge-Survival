"""v1.1.1 yeni dünya kuralları, Hileler, ceset, hayalet/seyirci ve TNT."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.dirname(__file__))
os.environ.setdefault("KIVY_NO_ARGS", "1")

from game.config import TILE  # noqa: E402
from game.game_state import Game  # noqa: E402
from game.modes import options_for_mode, rules_for  # noqa: E402
from game.entities import Animal  # noqa: E402
from test_multiplayer import clear_around, MP  # noqa: E402


def fresh(**opts):
    g = Game(seed=4242, options=opts)
    clear_around(g, g.player.x, g.player.y, 7)
    g.animals.animals = []
    return g


class Options(unittest.TestCase):
    def test_new_keys_visible(self):
        keys = options_for_mode("infinite")
        for k in ("fire_spread", "tnt", "mob_loot", "natural_regen", "sleep_skip", "instant_respawn",
                  "friendly_fire", "keep_inventory", "corpse_loot", "spectator"):
            self.assertIn(k, keys)

    def test_brutal_has_no_cheats(self):
        keys = options_for_mode("brutal")
        for k in ("keep_inventory", "corpse_loot", "spectator", "instant_respawn"):
            self.assertNotIn(k, keys)
        r = rules_for("brutal", {"keep_inventory": "on", "spectator": "on"})
        self.assertFalse(r["keep_inventory"] or r["spectator"])

    def test_defaults(self):
        r = rules_for("infinite", {})
        self.assertTrue(r["fire_spread"] and r["tnt"] and r["mob_loot"] and r["natural_regen"] and r["sleep_skip"])
        self.assertTrue(r["corpse_loot"])
        self.assertFalse(r["instant_respawn"] or r["friendly_fire"] or r["keep_inventory"] or r["spectator"])


class Rules(unittest.TestCase):
    def test_mob_loot_off(self):
        g = fresh(mob_loot="off")
        a = Animal("rabbit", g.player.x + 20, g.player.y, g.rng)
        g.animals.animals.append(a)
        n0 = len(getattr(g.world, "drops", []))
        g._loot_animal(a)
        self.assertEqual(len(getattr(g.world, "drops", [])), n0)

    def test_natural_regen_off(self):
        g = fresh(natural_regen="off")
        g.player.health = 50
        for _ in range(100):
            g.update(0.1)
        self.assertLessEqual(g.player.health, 50)
        g2 = fresh()
        g2.player.health = 50
        for _ in range(100):
            g2.update(0.1)
        self.assertGreater(g2.player.health, 50)

    def test_sleep_skip_off(self):
        from test_core import place_next_to
        g = Game(seed=4242, options={"sleep_skip": "off"})
        bed = place_next_to(g, "bed")
        g.animals.animals = []
        g.time = 0.9
        self.assertFalse(g.sleep(bed))
        self.assertAlmostEqual(g.time, 0.9)

    def test_fire_spread_off(self):
        g = fresh(fire_spread="off")
        tx, ty = int(g.player.x // TILE) + 3, int(g.player.y // TILE)
        o = g.world.place("tree", tx, ty)
        n = g.world.place("tree", tx + 1, ty)
        g._fire_spread(o)
        self.assertFalse(n["data"].get("burning"))


class Corpse(unittest.TestCase):
    def test_default_corpse_and_loot(self):
        g = fresh()
        g.inventory.add("wood", 7)
        g.player.health = 0
        g._die()
        self.assertEqual(g.inventory.count("wood"), 0)
        cs = [o for o in g.world.objects.values() if o["kind"] == "corpse"]
        self.assertEqual(len(cs), 1)
        g.respawn()
        g._interact_object(cs[0])
        self.assertEqual(g.inventory.count("wood"), 7)
        self.assertFalse(any(o["kind"] == "corpse" for o in g.world.objects.values()))

    def test_corpse_survives_save(self):
        g = fresh()
        g.inventory.add("stone", 3)
        g.player.health = 0
        g._die()
        g2 = Game.from_save(g.to_save())
        cs = [o for o in g2.world.objects.values() if o["kind"] == "corpse"]
        self.assertEqual(cs[0]["data"]["items"], [["stone", 3]])

    def test_keep_inventory(self):
        g = fresh(keep_inventory="on")
        g.inventory.add("wood", 3)
        g.player.health = 0
        g._die()
        self.assertEqual(g.inventory.count("wood"), 3)

    def test_corpse_loot_off_loses_items(self):
        g = fresh(corpse_loot="off")
        g.inventory.add("wood", 3)
        g.player.health = 0
        g._die()
        self.assertEqual(g.inventory.count("wood"), 0)
        self.assertFalse(any(o["kind"] == "corpse" for o in g.world.objects.values()))


class GhostSpectator(unittest.TestCase):
    def test_spectator_noclip_no_interaction_returns(self):
        g = fresh(spectator="on")
        x0, y0 = g.player.x, g.player.y
        tx, ty = int(x0 // TILE) + 2, int(y0 // TILE)
        for dy in range(-3, 4):
            g.world.place("rock", tx, ty + dy)                # duvar gibi kaya sırası
        self.assertTrue(g.toggle_spectator())
        for _ in range(30):
            g.update(0.1, 1.0, 0.0)
        self.assertGreater(g.player.x, (tx + 1) * TILE)       # engelden geçti
        h = g.player.hunger
        g.inventory.add("berry", 1)
        self.assertFalse(g.use_selected())
        self.assertEqual(g.player.hunger, h)
        self.assertFalse(g.player.damage(50, "test"))
        d = g.to_save()                                       # kayıt seyirciye geçilen yeri yazar
        self.assertAlmostEqual(d["player"]["x"], x0, delta=1)
        self.assertFalse(g.toggle_spectator())
        self.assertAlmostEqual(g.player.x, x0, delta=1)

    def test_spectator_off_by_default(self):
        g = fresh()
        self.assertFalse(g.toggle_spectator())

    def test_brutal_ghost(self):
        g = Game(seed=6, mode="brutal")
        g.player.health = 0
        g._die()
        self.assertTrue(g.game_over)
        self.assertTrue(g.enter_ghost())
        wolf = Animal("wolf", g.player.x + 40, g.player.y, g.rng)
        g.animals.animals.append(wolf)
        for _ in range(30):
            g.update(0.1, 0.0, 1.0)
        self.assertTrue(g.player.ghost)
        self.assertIsNone(g.interact())


class Tnt(unittest.TestCase):
    def test_explodes_and_breaks(self):
        g = fresh()
        tx, ty = int(g.player.x // TILE), int(g.player.y // TILE) + 4
        o = g.world.place("tnt", tx, ty)
        g.world.place("rock", tx + 1, ty)
        self.assertTrue(g.light_tnt(o))
        for _ in range(40):
            g.update(0.1)
        self.assertIsNone(g.world.obj_at(tx + 1, ty))
        self.assertFalse(any(x["kind"] == "tnt" for x in g.world.objects.values()))

    def test_off(self):
        g = fresh(tnt="off")
        o = g.world.place("tnt", int(g.player.x // TILE), int(g.player.y // TILE) + 3)
        self.assertFalse(g.light_tnt(o))

    def test_recipes(self):
        from game.recipes import RECIPE_BY_ID
        self.assertIn("tnt", RECIPE_BY_ID)
        self.assertIn("gunpowder", RECIPE_BY_ID)


class FriendlyFire(unittest.TestCase):
    def test_off_and_on(self):
        mp = MP()
        try:
            g = mp.g
            gp = mp.gstate("player")
            hp = g.player
            g.inventory.slots[0] = ["bronze_sword", 1, 100]
            g.hotbar_index = 0
            gp.x, gp.y = hp.x + 30, hp.y
            hp.facing, hp.dir = (1.0, 0.0), "right"
            h0 = gp.health
            hp.action_cd = 0
            g.try_weapon_attack()
            self.assertEqual(gp.health, h0)                      # kapalı: hasar yok
            g.rules["friendly_fire"] = True
            hp.action_cd = 0
            gp.invuln = 0
            g.try_weapon_attack()
            self.assertLess(gp.health, h0)
        finally:
            mp.close()


class BossSaveMidFight(unittest.TestCase):
    def test_reload_returns_to_altar_and_refunds(self):
        from game.bosses import BOSSES
        g = fresh()
        tx, ty = int(g.player.x // TILE) + 4, int(g.player.y // TILE) + 4
        sh = g.world.place("fire_shrine", tx, ty)
        need = BOSSES["ember_wyrm"]["summon"] or {}
        for i, n in need.items():
            g.inventory.add(i, n)
        self.assertTrue(g.try_summon(sh))
        for i, n in need.items():
            self.assertEqual(g.inventory.count(i), 0)
        g.player.x += 300
        g2 = Game.from_save(g.to_save())
        self.assertEqual(g2.bosses, [])
        self.assertLess(abs(g2.player.x - (tx + 0.5) * TILE), 6 * TILE)
        self.assertLess(abs(g2.player.y - (ty + 0.5) * TILE), 6 * TILE)
        for i, n in need.items():
            self.assertEqual(g2.inventory.count(i), n)
        g3 = Game.from_save(g2.to_save())                     # ikinci yükleme: tekrar iade yok
        for i, n in need.items():
            self.assertEqual(g3.inventory.count(i), n)


class GuestMinecart(unittest.TestCase):
    def test_guest_rides_and_cart_is_exclusive(self):
        mp = MP()
        try:
            g = mp.g
            gp = mp.gstate("player")
            tx, ty = int(gp.x // TILE), int(gp.y // TILE)
            clear_around(g, gp.x, gp.y, 8)
            for x in range(tx, tx + 8):
                g.world.place("rail", x, ty + 1)
            cart = g.world.place("minecart", tx, ty + 1)
            with g.acting(mp.guest):
                self.assertTrue(g.start_ride(cart))
            x0 = gp.x
            for _ in range(40):
                mp.step(1, mx=1.0)
            self.assertGreater(gp.x - x0, 3 * TILE)                 # Host'ta arabayla ilerledi
            self.assertLess(abs(mp.cg.player.x - gp.x), TILE)       # istemci Host konumunu izledi
            self.assertFalse(g.start_ride(cart))                     # Host aynı arabaya binemez
        finally:
            mp.close()


class VillageBlocked(unittest.TestCase):
    def test_blocked_building_rises_after_demolish(self):
        from game.world import CHUNK
        g = Game(seed=4242)
        w = g.world
        px, py = int(g.player.x // TILE) // CHUNK, int(g.player.y // TILE) // CHUNK
        found = None
        for r in range(0, 12):
            for cx in range(px - r, px + r + 1):
                for cy in range(py - r, py + r + 1):
                    lays = w._chunk_villages(cx, cy)
                    if lays:
                        found = lays[0]
                        break
                if found:
                    break
            if found:
                break
        self.assertIsNotNone(found)
        it = [i for i in found["items"] if i["min"] <= 1][0]
        fx, fy = it["foot"][0]
        w.ensure_chunks((fx + 0.5) * TILE, (fy + 0.5) * TILE, 1, 2, budget=99)
        for c in it["foot"]:
            o = w.obj_at(*c)
            if o:
                w.remove_object(o)
        wall = w.place("wood_wall", fx, fy)
        notes = []
        w.on_village_blocked = lambda lay, i: notes.append(i["foot"][0])
        self.assertEqual(w._place_village_item(found, it), [])
        self.assertEqual(len(notes), 1)
        self.assertEqual(w._place_village_item(found, it), [])
        self.assertEqual(len(notes), 1)                          # bir kez haber verilir
        g._demolish(wall)
        self.assertTrue(w.obj_at(fx, fy)["id"].startswith("v:"))


class CreaturePathfinding(unittest.TestCase):
    def test_predator_goes_around_wall(self):
        import math
        g = fresh()
        clear_around(g, g.player.x, g.player.y, 12)
        p = g.player
        tx, ty = int(p.x // TILE), int(p.y // TILE)
        for x in range(tx - 4, tx + 5):
            g.world.place("boulder", x, ty + 3)
        wolf = Animal("wolf", (tx + 0.5) * TILE, (ty + 6.5) * TILE, g.rng)
        wolf.angry = 20
        g.animals.animals.append(wolf)
        p.max_health = p.health = 10 ** 6
        best = 1e9
        for _ in range(150):
            p.invuln = 0
            g.update(0.1)
            best = min(best, math.hypot(wolf.x - p.x, wolf.y - p.y))
            p.x, p.y = (tx + 0.5) * TILE, (ty + 0.5) * TILE
        self.assertLess(best, 60)


class GuestProgress(unittest.TestCase):
    def test_guest_achievements_personal_and_synced(self):
        import time as _t
        mp = MP()
        try:
            a = mp.guest
            a.stats = {"planted": 1, "kills": 30}
            t0 = _t.time()
            while _t.time() - t0 < 6 and "hunt_1" not in getattr(mp.cg, "achievements", {}):
                mp.step(5)
            self.assertIn("farm_1", a.achievements)
            self.assertIn("hunt_1", a.achievements)
            self.assertNotIn("hunt_1", mp.g.achievements)           # Host'unkine sayılmaz
            self.assertIn("hunt_1", mp.cg.achievements)              # misafirin ekranına gelir
            self.assertEqual(mp.cg.stats.get("kills"), 30)
            self.assertIn("hunt_1", mp.g.guest_dump(a)["ach"])       # kaydedilir
        finally:
            mp.close()


class PetDeath(unittest.TestCase):
    def _pet(self, g):
        a = Animal("wolf", g.player.x + 40, g.player.y, g.rng)
        g.animals.animals.append(a)
        g.make_pet(a, "Karabaş")
        return a

    def test_dies_without_potion(self):
        g = fresh()
        a = self._pet(g)
        g.pet_hurt(a, 9999)
        self.assertTrue(a.pet["ko"])
        g.inventory.add("bandage", 2)
        self.assertFalse(g.pet_heal(a))                     # sargı artık kurtarmaz
        for _ in range(int(61 / 0.5)):
            g.pet_step(a, 0.5)
        self.assertNotIn(a, g.animals.animals)

    def test_revive_potion_saves(self):
        g = fresh()
        a = self._pet(g)
        g.pet_hurt(a, 9999)
        g.inventory.add("revive_potion", 1)
        self.assertTrue(g.pet_heal(a))
        self.assertFalse(a.pet["ko"])
        self.assertIn(a, g.animals.animals)
        from game.recipes import RECIPE_BY_ID
        self.assertEqual(RECIPE_BY_ID["revive_potion"]["station"], "alchemy")


class Pollution(unittest.TestCase):
    def test_sources_cleanup_effects_save(self):
        g = fresh()
        p = g.player
        tx, ty = int(p.x // TILE), int(p.y // TILE)
        for _ in range(20):
            g.on_tree_felled(tx, ty)
        g.pollute(tx, ty, 40)
        self.assertGreater(g.pollution_at(p.x, p.y), 60)
        self.assertGreater(g.pollution_factor(p.x, p.y), 0.4)
        before = g.pollution_at(p.x, p.y)
        g.update_pollution(60.0)
        self.assertAlmostEqual(g.pollution_at(p.x, p.y), before - 1.5, delta=0.01)
        g2 = Game.from_save(g.to_save())
        self.assertAlmostEqual(g2.pollution_at(p.x, p.y), g.pollution_at(p.x, p.y), delta=0.11)
        # fidan dik: bölge temizlenir, bir günde ağaç olur
        g.inventory.add("acorn", 1)
        g.hotbar_index = [i for i, s_ in enumerate(g.inventory.slots) if s_ and s_[0] == "acorn"][0]
        p.dir, p.facing = "up", (0.0, 1.0)
        v0 = g.pollution_at(p.x, p.y)
        self.assertTrue(g.plant_sapling())
        self.assertLess(g.pollution_at(p.x, p.y), v0)
        ftx, fty = g.front_tile()
        self.assertEqual(g.world.obj_at(ftx, fty)["kind"], "stump")

    def test_furnace_pollutes(self):
        g = fresh()
        p = g.player
        g.craft_queue = [["smelt_iron_ingot", 0.0]]
        g.update_crafting(0.1)
        self.assertGreaterEqual(g.pollution_at(p.x, p.y), 4.0)


class Crane(unittest.TestCase):
    def test_crane_moves_items_between_layers(self):
        g = fresh()
        g.unlocked = set(getattr(g, "unlocked", set())) | {1}
        tx, ty = g.front_tile()
        o = g.world.place("crane", tx, ty)
        inv = g.chest_inventory(o)
        self.assertEqual(inv.size, 8)
        inv.add("wood", 30)
        g.store_chest(o, inv)
        self.assertEqual(g.crane_send(o, -1), 0)          # yüzeyin üstü yok
        self.assertEqual(g.crane_send(o, 1), 1)
        self.assertFalse(any(g.chest_inventory(o).slots))
        dst = g.get_layer(1)
        o2 = dst.obj_at(tx, ty)
        self.assertEqual(o2["kind"], "crane")
        self.assertEqual(g.chest_inventory(o2).count("wood"), 30)
        g2 = Game.from_save(g.to_save())                    # kayıtta kalır
        o3 = g2.get_layer(1).obj_at(tx, ty)
        self.assertEqual(g2.chest_inventory(o3).count("wood"), 30)

    def test_recipe_exists(self):
        from game.recipes import RECIPE_BY_ID
        self.assertEqual(RECIPE_BY_ID["crane"]["station"], "workbench")


class GuestNpc(unittest.TestCase):
    def test_guest_talks_and_trades(self):
        from test_v040 import to_village
        mp = MP()
        try:
            g = mp.g
            to_village(g)
            n = next(x for x in g.active_npcs if x.d.get("stock"))
            gp = mp.gstate("player")
            gp.x, gp.y = n.x - 20, n.y
            gp.dir, gp.facing, gp.action_cd = "right", (1, 0), 0
            n.state, n.inside = "idle", False
            mp.host._rpc("interact", [])
            self.assertTrue(mp.until(lambda: getattr(mp.cg, "guest_npc", None)))
            snap = mp.cg.guest_npc
            self.assertEqual(snap["id"], n.id)
            self.assertTrue(snap["text"])
            topics = [t for _l, t in snap["opts"]]
            self.assertIn("trade", topics)
            self.assertNotIn("work", topics)             # görevler Host'a özel
            mp.cg.guest_npc = None
            mp.gstate("inventory").add("coin", 500)
            gp.x, gp.y = n.x - 20, n.y
            mp.cg.npc_action("trade", n.id)
            self.assertTrue(mp.until(lambda: getattr(mp.cg, "guest_npc", None)))
            self.assertEqual(mp.cg.guest_npc["mode"], "trade")
            mp.cg.guest_npc = None
            item = n.d["stock"][0][0]
            before = mp.gstate("inventory").count(item)
            gp.x, gp.y = n.x - 20, n.y
            mp.cg.npc_action("buy", n.id, 0)
            self.assertTrue(mp.until(lambda: getattr(mp.cg, "guest_npc", None)))
            self.assertEqual(mp.gstate("inventory").count(item), before + 1)
            self.assertLess(mp.gstate("inventory").count("coin"), 500)
        finally:
            mp.close()


class GuestLook(unittest.TestCase):
    def test_guest_look_reaches_host_and_back(self):
        mp = MP()
        try:
            cg = mp.cg
            cg.look["hair"] = (cg.look.get("hair", 0) + 2) % 5 if isinstance(cg.look.get("hair"), int) else "messy"
            want = cg.look["hair"]
            cg.send_look()
            mp.step(10)
            self.assertEqual(mp.gstate("look").get("hair"), want)
            from game.net.session import avatar_state
            st = avatar_state(mp.g, mp.guest)
            self.assertEqual(st["look"]["hair"], want)
            d = mp.g.guest_dump(mp.guest)                     # kayıtta da saklanır
            self.assertEqual(d["look"]["hair"], want)
        finally:
            mp.close()


if __name__ == "__main__":
    unittest.main()
