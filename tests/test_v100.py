"""v1.0.0: genetik ve kalıtım, tohum soyları, evcil hayvan aksesuarları, mantar mağaraları, terk edilmiş
madenler, su baskını, iki oyunculu yardımlaşma (eşya verme, iyileştirme, ayağa kaldırma), ortak işaretler."""
import os
import random
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from game.config import TILE
from game.entities import Animal, AnimalManager
from game.game_state import Game
from game import genetics as GN


class Genetics(unittest.TestCase):
    def test_inherit_average_and_bounds(self):
        rng = random.Random(1)
        a = {k: 1.3 for k, _ in GN.ANIMAL_TRAITS}
        b = {k: 0.9 for k, _ in GN.ANIMAL_TRAITS}
        rares = 0
        for _ in range(400):
            c, rare = GN.inherit(a, b, rng)
            rares += rare
            for k, _ in GN.ANIMAL_TRAITS:
                self.assertTrue(GN.LO <= c[k] <= GN.HI)
            if not rare:
                self.assertAlmostEqual(c["speed"], 1.1, delta=0.12)
        self.assertTrue(0 < rares < 60)                   # nadir değişim ara sıra olur

    def test_birth_inherits_and_saves(self):
        g = Game(seed=3, mode="peaceful")
        am = g.animals
        p = g.player
        m = Animal("sheep", p.x + 40, p.y, g.rng)
        f = Animal("sheep", p.x + 60, p.y, g.rng)
        am.eco_new(m, genes={k: 1.3 for k, _ in GN.ANIMAL_TRAITS})
        am.eco_new(f, genes={k: 1.3 for k, _ in GN.ANIMAL_TRAITS})
        b = am.birth(m, f)
        self.assertGreater(b.genes["size"], 1.15)
        self.assertGreater(b.size_k, 1.0)
        d = b.to_dict()
        b2 = AnimalManager.animal_from(d, g.rng)
        self.assertEqual(b2.genes, b.genes)
        self.assertAlmostEqual(b2.speed_k, b.speed_k, places=3)

    def test_wild_animals_have_genes(self):
        g = Game(seed=4, mode="infinite")
        for _ in range(30):
            g.update(0.1, 0, 0)
        self.assertTrue(all(getattr(a, "genes", None) for a in g.animals.animals))

    def test_plant_lineage(self):
        g = Game(seed=5, mode="peaceful")
        p = g.player
        tx, ty = int(p.x // TILE) + 2, int(p.y // TILE)
        obj = g.world.place("farmland", tx, ty)
        g.inventory.add("seed_wheat", 3)
        g.hotbar_index = next(i for i, s in enumerate(g.inventory.slots) if s and s[0] == "seed_wheat")
        self.assertTrue(g.plant(obj, "seed_wheat"))
        self.assertIn("gn", obj["data"])
        obj["data"]["gn"] = {k: 1.3 for k, _ in GN.PLANT_TRAITS}
        obj["data"]["g"] = 1.0
        g.harvest(obj)
        self.assertGreater(g.seed_genes["wheat"]["amount"], 1.1)     # ebeveyn bitkiden soya geçti
        g2 = Game.from_save(g.to_save())
        self.assertEqual(g2.seed_genes["wheat"], g.seed_genes["wheat"])


class PetGear(unittest.TestCase):
    def setUp(self):
        self.g = Game(seed=6, mode="peaceful")
        p = self.g.player
        self.a = Animal("horse", p.x + 30, p.y, self.g.rng)
        self.g.animals.eco_new(self.a)
        self.g.animals.animals.append(self.a)
        self.g.make_pet(self.a)

    def _give(self, iid):
        self.g.inventory.add(iid, 1)
        return next(i for i, s in enumerate(self.g.inventory.slots) if s and s[0] == iid)

    def test_recipes_and_items(self):
        from game.recipes import RECIPE_BY_ID
        from game.items import ITEMS
        for iid in ("pet_collar", "pet_leash", "pet_harness", "pet_saddlebag", "pet_bandana_red"):
            self.assertIn(iid, ITEMS)
            r = RECIPE_BY_ID[iid]
            self.assertTrue(all(k in ITEMS for k in r["needs"]))

    def test_equip_unequip_pack(self):
        g, a = self.g, self.a
        n0 = len(a.pet["pack"])
        self.assertTrue(g.pet_equip_gear(a, self._give("pet_saddlebag")))
        self.assertEqual(len(a.pet["pack"]), n0 + 4)
        a.pet["pack"][-1] = ["stone", 3]
        self.assertFalse(g.pet_unequip_gear(a, "body"))            # dolu yuva: çıkarılamaz, eşya kaybolmaz
        a.pet["pack"][-1] = None
        self.assertTrue(g.pet_unequip_gear(a, "body"))
        self.assertEqual(len(a.pet["pack"]), n0)
        self.assertEqual(g.inventory.count("pet_saddlebag"), 1)

    def test_saddlebag_only_mounts(self):
        g = self.g
        d = Animal("rabbit", g.player.x, g.player.y, g.rng)
        g.animals.eco_new(d)
        g.animals.animals.append(d)
        g.make_pet(d)
        self.assertFalse(g.pet_equip_gear(d, self._give("pet_saddlebag")))

    def test_collar_leash_harness(self):
        g, a = self.g, self.a
        g.pet_equip_gear(a, self._give("pet_collar"))
        self.assertEqual(g.gear_loyalty_floor(a), 30.0)
        g.pet_equip_gear(a, self._give("pet_harness"))
        self.assertAlmostEqual(g.gear_mount_k(a), 1.08)
        g.pet_equip_gear(a, self._give("pet_leash"))
        a.pet["cmd"] = "follow"
        a.x = g.player.x + 40 * TILE
        g.pet_gear_tick(a, 0.1)
        self.assertLess(abs(a.x - g.player.x), 3 * TILE)
        d = g.pets_dump()
        self.assertIn("gear", [x for x in d if x.get("kind") == "horse"][0].get("pet", {}))


class Underground(unittest.TestCase):
    def test_mushroom_caverns_and_mines(self):
        g = Game(seed=7, mode="infinite")
        L = g.get_layer(2)
        biomes = {L.biome_at(x, y) for x in range(-300, 300, 6) for y in range(-300, 300, 6)}
        self.assertIn("mushroom_caverns", biomes)
        kinds = set()
        for y in range(-260, 260):
            for x in range(-260, 260, 1):
                m = L.mine_at(x, y)
                if m:
                    kinds.add(m)
        self.assertTrue({"rail", "support", "chest"} <= kinds)

    def test_old_explored_chunks_keep_old_generation(self):
        g = Game(seed=7, mode="infinite")
        L = g.get_layer(2)
        d = L.to_save()
        d.pop("cave_rev")
        d.pop("m40_old", None)                         # 1.0.0.4 maden ocağı alanı da eski kayıtta yoktu
        d["explored"] = [[x, y] for x in range(-20, 20) for y in range(-20, 20)]
        from game.underground import CaveLayer
        old = CaveLayer(7, 2, surface=g.world, saved=d)
        self.assertFalse(any(old.mine_at(x, y) for x in range(-300, 300) for y in range(-300, 300, 3)))
        self.assertIn("cave_old", old.to_save())

    def test_flood_warning_then_water(self):
        from game.biomes import WATER, CAVE_WALL, CAVE_FLOOR
        g = Game(seed=8, mode="infinite")
        g.change_depth(2, int(g.player.x // TILE), int(g.player.y // TILE))
        w = g.world
        tx, ty = int(g.player.x // TILE) + 4, int(g.player.y // TILE)
        for x in range(tx - 3, tx + 6):
            for y in range(ty - 3, ty + 4):
                w.set_tile(x, y, CAVE_FLOOR)
                o = w.obj_at(x, y)
                if o:
                    w.remove_object(o)
        w.set_tile(tx + 2, ty, WATER)
        w.set_tile(tx, ty, CAVE_WALL)
        g._flood_check(tx, ty)
        self.assertIn((tx, ty), g._flood)
        for _ in range(45):
            g.update(0.1, 0, 0)
        n = sum(1 for x in range(tx - 3, tx + 6) for y in range(ty - 3, ty + 4) if w.tile_at(x, y) == WATER)
        self.assertGreater(n, 2)


class Woods(unittest.TestCase):
    def test_tree_drops_biome_wood(self):
        from game.nature import NATURE
        self.assertIn("pine_wood", NATURE["pine_snow"]["drops"])
        self.assertIn("palm_wood", NATURE["palm"]["drops"])
        self.assertIn("jungle_wood", NATURE["jungle_tree"]["drops"])
        self.assertIn("wood", NATURE["oak"]["drops"])

    def test_any_wood_counts_for_recipes(self):
        g = Game(seed=14, mode="infinite")
        g.inventory.slots[:] = [None] * len(g.inventory.slots)
        g.inventory.add("pine_wood", 2)
        g.inventory.add("palm_wood", 1)
        self.assertEqual(g.inventory.count("wood"), 3)
        self.assertTrue(g.inventory.has_all({"wood": 3}))
        g.inventory.add("fiber", 3)
        self.assertTrue(g.craft("torch"))                       # Odun isteyen tarif çam odunuyla yapılır
        self.assertEqual(g.inventory.count("wood"), 2)
        self.assertTrue(g.craft("pine_torch"))                  # türe özel tarif
        self.assertEqual(g.inventory.count("pine_wood"), 1)

    def test_old_saves_keep_wood(self):
        g = Game(seed=15, mode="infinite")
        g.inventory.add("wood", 5)
        g2 = Game.from_save(g.to_save())
        self.assertGreaterEqual(g2.inventory.count("wood"), 5)


class WorldOptionsV100(unittest.TestCase):
    def test_options_change_world(self):
        from game.nature import TREE_KINDS
        def trees(o):
            g = Game(seed=40, mode="custom", options=o)
            return sum(1 for ob in g.world.objects.values() if ob["kind"] in TREE_KINDS)
        n = trees({})
        self.assertLess(trees({"tree_density": "sparse"}), n * 0.7)
        self.assertGreater(trees({"tree_density": "dense"}), n * 1.2)
        g = Game(seed=40, mode="infinite", options={"start_season": "winter", "map_reveal": "near"})
        self.assertEqual(g.season, "winter")
        self.assertGreater(len(g.world.explored), 25)
        hi = Game(seed=40, mode="custom", options={"ore_amount": "high"}).get_layer(2)
        lo = Game(seed=40, mode="custom", options={"ore_amount": "low"}).get_layer(2)
        c = lambda L: sum(1 for x in range(0, 120, 3) for y in range(0, 120, 3) if L._vein(x, y))
        self.assertGreater(c(hi), c(lo))

    def test_tame_speed_and_custom_only(self):
        from game.modes import options_for_mode, edit_keys_for, rules_for
        self.assertIn("ore_amount", options_for_mode("custom"))
        self.assertNotIn("ore_amount", options_for_mode("infinite"))
        self.assertIn("start_season", options_for_mode("infinite"))
        self.assertNotIn("difficulty", edit_keys_for("creative"))
        self.assertIn("weather_freq", edit_keys_for("infinite"))
        self.assertEqual(rules_for("custom", {"tame_speed": "fast"})["tame_mult"], 1.7)

    def test_brush_hardness(self):
        g = Game(seed=5, mode="creative")
        p = g.player
        tx, ty = int(p.x // TILE) + 4, int(p.y // TILE)
        g.creative_set_tool("fill", radius=4, paint=8, hardness=30)
        g.creative_apply(tx, ty)
        n = sum(1 for x in range(tx - 4, tx + 5) for y in range(ty - 4, ty + 5) if g.world.tile_at(x, y) == 8)
        self.assertTrue(5 < n < 45)
        g.creative_defaults()
        self.assertEqual(g._cr()["hardness"], 100)


class WorldRulesV100(unittest.TestCase):
    """Kullanıcı kuralları: Özelleştir / Özelleştirilmiş Dünya ayrımı, kayıtlı dünyada kopya ile mod geçişi."""

    def test_option_split(self):
        from game.modes import options_for_mode, WORLDGEN_KEYS
        for m in ("infinite", "brutal", "peaceful", "apocalypse", "creative"):
            self.assertFalse(set(options_for_mode(m)) & set(WORLDGEN_KEYS))
        cu = set(options_for_mode("custom"))
        self.assertEqual(cu, set(WORLDGEN_KEYS))
        for k in ("difficulty", "needs_rate", "resources", "start_kit", "start_coins", "start_time", "creatures",
                  "weather_freq", "seasons", "day_cycle", "time_speed", "nights", "bosses", "hostile_opt",
                  "needs_opt", "temp_effects", "hazards", "boss_diff"):
            self.assertNotIn(k, cu)

    def test_mode_change_policy(self):
        from game.modes import mode_change_policy, edit_keys_for_world, EDIT_MODES
        self.assertNotIn("brutal", EDIT_MODES)
        self.assertNotIn("custom", EDIT_MODES)
        self.assertEqual(mode_change_policy("infinite", "brutal")[0], "copy")
        self.assertEqual(mode_change_policy("brutal", "infinite")[0], "copy")
        self.assertEqual(mode_change_policy("apocalypse", "peaceful")[0], "copy")
        self.assertEqual(mode_change_policy("infinite", "peaceful")[0], "inplace")
        self.assertEqual(edit_keys_for_world("brutal"), ())
        self.assertEqual(edit_keys_for_world("apocalypse"), ("nights",))

    def test_copy_world_keeps_original(self):
        from game.worlds import WorldStore
        d = tempfile.mkdtemp()
        st = WorldStore(d)
        g = Game(seed=77, mode="apocalypse", name="Kül")
        st.save("kul", g.to_save())
        nid = st.copy_world("kul", "infinite")
        ws = {w["id"]: w for w in st.list()}
        self.assertEqual(ws["kul"]["mode"], "apocalypse")
        self.assertEqual(ws[nid]["mode"], "infinite")
        self.assertTrue(ws[nid]["options"].get("gen_apocalypse"))
        g2 = Game.from_save(st.load(nid))
        self.assertTrue(g2.world.apocalypse)                     # kıyamet üretimi kopyada korunur
        st.update("kul", mode="infinite")
        self.assertEqual(st.load("kul")["mode"], "apocalypse")  # yerinde değişmez


class BuildVariants(unittest.TestCase):
    def setUp(self):
        self.g = Game(seed=22, mode="infinite")
        g = self.g
        p = g.player
        self.tx, self.ty = int(p.x // TILE) + 2, int(p.y // TILE) + 2
        for x in range(self.tx - 1, self.tx + 3):
            for y in range(self.ty - 1, self.ty + 3):
                for getter in (g.world.obj_at, g.world.floor_at):
                    o = getter(x, y)
                    if o:
                        g.world.remove_object(o)
        g.inventory.slots[:] = [None] * len(g.inventory.slots)

    def test_l_wall_manual(self):
        g = self.g
        g.inventory.add("wood_wall", 2)
        g.build_toggle(True)
        g.build_select("wood_wall")
        g.build["rot"] = g.WALL_SIDES.index("ne")
        g.build_set_cursor(self.tx, self.ty)
        self.assertTrue(g.build_confirm())
        o = g.world.obj_at(self.tx, self.ty)
        self.assertEqual(g.world.wall_side(o), "ne")
        self.assertEqual(len(g.world.wall_rects(o)), 2)

    def test_wood_material(self):
        g = self.g
        g.inventory.add("pine_wood", 10)
        g.inventory.add("wood", 10)
        g.inventory.add("wood_wall", 1)
        g.build_toggle(True)
        g.build_select("wood_wall")
        self.assertTrue(g.build_uses_wood("wood_wall"))
        while g.build_wood() != "pine_wood":
            g.build_cycle_wood()
        g.build_set_cursor(self.tx, self.ty)
        self.assertTrue(g.build_confirm())
        o = g.world.obj_at(self.tx, self.ty)
        self.assertEqual(o["data"].get("wood"), "pine_wood")
        self.assertEqual(g.inventory.count("wood_wall"), 1)       # hazır parça değil çam odunu harcandı
        self.assertLess(g.inventory.count("pine_wood"), 10)
        self.assertEqual(sum(s[1] for s in g.inventory.slots if s and s[0] == "wood"), 10)


class Wildfire(unittest.TestCase):
    def test_burn_spread_recover_and_save(self):
        from game.nature import TREE_KINDS
        g = Game(seed=12, mode="infinite")
        w = g.world
        p = g.player
        tx, ty = int(p.x // TILE) + 6, int(p.y // TILE)
        for x in range(tx, tx + 3):
            o = w.obj_at(x, ty)
            if o:
                w.remove_object(o)
            w.place("tree", x, ty)
        o = w.obj_at(tx, ty)
        g.health.rain = 0.0
        self.assertTrue(g.ignite(o))
        g.rng.seed(1)
        for _ in range(40):
            g.update_wildfire(1.0)
        self.assertEqual(o["kind"], "dead_tree")
        st = g._fire_state()
        self.assertIn(o["id"], st["recover"])
        g2 = Game.from_save(g.to_save())
        self.assertIn(o["id"], g2.world.fires["recover"])
        g.day += 6
        g.update_wildfire(1.0)
        self.assertIn(o["kind"], TREE_KINDS)                      # yangın sonrası yeniden yeşerdi

    def test_rain_and_water_extinguish(self):
        g = Game(seed=13, mode="infinite")
        w = g.world
        ftx, fty = g.front_tile()
        o = w.obj_at(ftx, fty)
        if o:
            w.remove_object(o)
        o = w.place("tree", ftx, fty)
        g.ignite(o)
        g.inventory.add("bowl_water", 1)
        g.hotbar_index = next(i for i, s in enumerate(g.inventory.slots) if s and s[0] == "bowl_water")
        g.use_selected()
        self.assertFalse(g.burning_ids())
        self.assertEqual(o["kind"], "tree")


class Coop(unittest.TestCase):
    def setUp(self):
        self.g = Game(seed=9, mode="infinite")
        self.guest = self.g.new_guest("Ayşe", "tok")

    def test_give_item_no_dupe(self):
        g = self.g
        g.inventory.add("stone", 7)
        i = next(k for k, s in enumerate(g.inventory.slots) if s and s[0] == "stone")
        before = g.inventory.count("stone")
        self.assertTrue(g.coop_action("give", i))
        gi = self.guest.state["inventory"]
        self.assertEqual(gi.count("stone"), 7)
        self.assertEqual(g.inventory.count("stone"), before - 7)

    def test_give_too_far(self):
        g = self.g
        self.guest.state["player"].x += 20 * TILE
        g.inventory.add("stone", 2)
        i = next(k for k, s in enumerate(g.inventory.slots) if s and s[0] == "stone")
        self.assertFalse(g.coop_action("give", i))

    def test_heal_and_revive_guest(self):
        g = self.g
        gp = self.guest.state["player"]
        gp.health = 40
        g.inventory.add("bandage", 2)
        self.assertTrue(g.coop_action("heal"))
        self.assertGreater(gp.health, 40)
        self.guest.state["dead"] = True
        self.assertTrue(g.coop_action("heal"))
        self.assertFalse(self.guest.state["dead"])

    def test_guest_heals_host_via_acting(self):
        g = self.g
        g.player.health = 30
        g.run_as(self.guest, lambda: g.inventory.add("health_potion", 1))
        self.assertTrue(g.run_as(self.guest, g.coop_action, "heal"))
        self.assertGreater(g.player.health, 30)

    def test_shared_markers(self):
        g = self.g
        self.assertTrue(g.share_marker(5, 6, 0, "Maden", "Ayşe"))
        self.assertFalse(g.share_marker(5, 6, 0, "Maden", "Ayşe"))
        self.assertFalse(g.share_marker(5, 6, 9, "x", "Ayşe"))           # geçersiz katman
        self.assertEqual(g.shared_markers_rows()[-1][:3], [0, 5, 6])
        g.add_custom_marker()
        self.assertEqual(len(g.shared_markers_rows()), 2)                 # misafir varken Host işareti de ortak

    def test_guest_changes_layer_without_moving_host(self):
        g = self.g
        tx, ty = int(g.player.x // TILE), int(g.player.y // TILE)
        host_world, host_depth = g.world, g.depth
        host_pos = (g.player.x, g.player.y)
        self.assertTrue(g.run_as(self.guest, g.change_depth, 1, tx, ty))
        self.assertEqual(g.depth, host_depth)
        self.assertIs(g.world, host_world)
        self.assertEqual((g.player.x, g.player.y), host_pos)
        guest_player = g.actor_state(self.guest, "player")
        self.assertLess((guest_player.x - (tx + 0.5) * TILE) ** 2 +
                        (guest_player.y - (ty + 0.5) * TILE) ** 2, (5 * TILE) ** 2)

    def test_same_layer_actors_share_runtime_and_different_layers_do_not(self):
        g = self.g
        host_runtime = g.layer_runtimes.for_actor(g.host_actor)
        guest_runtime = g.layer_runtimes.for_actor(self.guest)
        self.assertIs(host_runtime, guest_runtime)
        tx, ty = int(g.player.x // TILE), int(g.player.y // TILE)
        self.assertTrue(g.run_as(self.guest, g.change_depth, 2, tx, ty))
        self.assertIsNot(g.layer_runtimes.for_actor(g.host_actor),
                         g.layer_runtimes.for_actor(self.guest))
        self.assertEqual(g.layer_runtimes.for_actor(g.host_actor).depth, 0)
        self.assertEqual(g.layer_runtimes.for_actor(self.guest).depth, 2)

    def test_guest_layer_is_restored_when_actor_turn_ends(self):
        g = self.g
        tx, ty = int(g.player.x // TILE), int(g.player.y // TILE)
        self.assertTrue(g.run_as(self.guest, g.change_depth, 1, tx, ty))
        with g.acting(self.guest):
            self.assertEqual(g.depth, 1)
            self.assertIs(g.world, g.layer_runtimes.for_actor(self.guest).world)
        self.assertEqual(g.depth, 0)
        self.assertIs(g.world, g.layer_runtimes.for_actor(g.host_actor).world)

    def test_guest_depth_is_preserved_for_reconnect(self):
        g = self.g
        tx, ty = int(g.player.x // TILE), int(g.player.y // TILE)
        self.assertTrue(g.run_as(self.guest, g.change_depth, 2, tx, ty))
        saved = g.guest_dump(self.guest)
        self.assertEqual(saved["depth"], 2)
        rejoined = g.new_guest("Rejoined", "new-token", saved=saved)
        self.assertEqual(g.layer_runtimes.for_actor(rejoined).depth, 2)

    def test_guest_respawns_inside_its_own_layer(self):
        g = self.g
        tx, ty = int(g.player.x // TILE), int(g.player.y // TILE)
        self.assertTrue(g.run_as(self.guest, g.change_depth, 2, tx, ty))
        with g.acting(self.guest):
            before = (g.player.x, g.player.y)
        g.guest_respawn(self.guest)
        with g.acting(self.guest):
            self.assertEqual(g.depth, 2)
            self.assertLess(abs(g.player.x - before[0]), 6 * TILE)
            self.assertLess(abs(g.player.y - before[1]), 6 * TILE)

    def test_actor_targeting_never_crosses_world_layers(self):
        g = self.g
        tx, ty = int(g.player.x // TILE), int(g.player.y // TILE)
        self.assertTrue(g.run_as(self.guest, g.change_depth, 1, tx, ty))
        with g.acting(g.host_actor):
            self.assertIs(g.nearest_actor(self.guest.state["player"].x,
                                          self.guest.state["player"].y), g.host_actor)
        with g.acting(self.guest):
            self.assertIs(g.nearest_actor(g.player.x, g.player.y), self.guest)

    def test_guest_layer_simulation_ticks_only_when_layers_differ(self):
        g = self.g
        calls = []
        world_ticks = []
        regrowth_ticks = []
        g.combat_world_tick = lambda dt: world_ticks.append(dt)
        shared = g.layer_runtimes.for_actor(self.guest)
        shared.animals.update = lambda dt: calls.append(("shared", dt))
        g.run_as(self.guest, g._guest_tick, self.guest, 0.1)
        self.assertEqual(calls, [])
        self.assertEqual(world_ticks, [])
        tx, ty = int(g.player.x // TILE), int(g.player.y // TILE)
        self.assertTrue(g.run_as(self.guest, g.change_depth, 1, tx, ty))
        isolated = g.layer_runtimes.for_actor(self.guest)
        isolated.animals.update = lambda dt: calls.append(("isolated", dt))
        isolated.world.update_regrowth = lambda now, occupied: regrowth_ticks.append(now)
        g.run_as(self.guest, g._guest_tick, self.guest, 0.1)
        self.assertEqual(calls, [("isolated", 0.1)])
        self.assertEqual(world_ticks, [0.1])
        self.assertEqual(len(regrowth_ticks), 1)

    def test_layer_runtime_state_survives_world_save(self):
        g = self.g
        tx, ty = int(g.player.x // TILE), int(g.player.y // TILE)
        self.assertTrue(g.run_as(self.guest, g.change_depth, 2, tx, ty))
        with g.acting(self.guest):
            animal = Animal("sheep", g.player.x + 120, g.player.y, g.rng)
            animal.hp = 17.0
            g.animals.animals = [animal]
            g._wall_hp[(4, 5)] = 3.5
            g._collapse[(6, 7)] = 1.25
            g._flood[(8, 9)] = 2.75
            g._gas_t = 8.5
            g._drip_t = 2.5
            g._regrow_t = 7.5
            from game.bosses import Boss, BOSSES
            boss = Boss(next(iter(BOSSES)), g.player.x + 100, g.player.y)
            boss.hp = 43.0
            boss.phase = 2
            boss.cds = {"test_attack": 1.5}
            g.bosses = [boss]
            g.projectiles = [{"kind": "test", "x": 10.0, "y": 20.0, "vx": 1.0,
                              "vy": 2.0, "owner": "guest", "left": 3.0}]
        saved = g.to_save()
        restored = Game.from_save(saved)
        runtime = restored.layer_runtimes.get(2)
        self.assertEqual(len(runtime.animals.animals), 1)
        self.assertEqual(runtime.animals.animals[0].kind, "sheep")
        self.assertEqual(runtime.animals.animals[0].hp, 17.0)
        self.assertEqual(runtime.wall_hp[(4, 5)], 3.5)
        self.assertEqual(runtime.collapse[(6, 7)], 1.25)
        self.assertEqual(runtime.flood[(8, 9)], 2.75)
        self.assertEqual(runtime.gas_t, 8.5)
        self.assertEqual(runtime.drip_t, 2.5)
        self.assertEqual(runtime.regrow_t, 7.5)
        self.assertEqual(len(runtime.bosses), 1)
        self.assertEqual(runtime.bosses[0].hp, 43.0)
        self.assertEqual(runtime.bosses[0].phase, 2)
        self.assertEqual(runtime.bosses[0].cds, {"test_attack": 1.5})
        self.assertEqual(runtime.projectiles[0]["owner"], "guest")

    def test_guest_personal_stats(self):
        g = self.g
        g.run_as(self.guest, g.stat_add, "harvested", 3)
        self.assertEqual(self.guest.stats["harvested"], 3)
        self.assertNotEqual(g.stats.get("harvested"), 3)
        self.assertEqual(g.guest_dump(self.guest)["stats"]["harvested"], 3)

    def test_partner_on_map(self):
        pts = self.g.map_points()
        self.assertTrue(any(p[4] == "player" and p[2] == "Ayşe" for p in pts))


if __name__ == "__main__":
    unittest.main()
