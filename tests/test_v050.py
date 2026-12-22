"""v0.5.0 testleri: PDF'teki 36 maddelik kontrol listesine karşılık gelir (tarım, hayvancılık, balıkçılık, yemek,
mevsimler, keşif/arkeoloji, kamp, konfor, ulaşım, karakter, başarımlar, kayıt). Kivy gerektirmez (oyun mantığı)."""

import json
import os
import sys
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from game.game_state import Game                               # noqa: E402
from game.entities import Animal                               # noqa: E402
from game.config import TILE, DAY_LENGTH                       # noqa: E402
from game.biomes import GRASS, WATER, DEEP, MEADOW             # noqa: E402
from game.items import ITEMS                                   # noqa: E402
from game.recipes import RECIPE_BY_ID                          # noqa: E402
from game import seasons as S                                  # noqa: E402
from game.farming import CROPS                                 # noqa: E402
from game.fishing import FISH, fish_table, water_env           # noqa: E402
from game.archaeology import ARTIFACTS, SITES                  # noqa: E402
from game.progress import ACH                                  # noqa: E402

SEED = 777


def fresh(seed=SEED):
    g = Game(seed=seed)
    g.time = 0.42
    return g


def flat(g, x0=-6, x1=8, y0=-6, y1=7, tile=GRASS):
    p = g.player
    ptx, pty = int(p.x // TILE), int(p.y // TILE)
    for dx in range(x0, x1):
        for dy in range(y0, y1):
            g.world.set_tile(ptx + dx, pty + dy, tile)
            for lay in (g.world.tile_obj, g.world.floors):
                oid = lay.get((ptx + dx, pty + dy))
                if oid and oid in g.world.objects:
                    g.world.remove_object(g.world.objects[oid])
    g._biome = None
    return ptx, pty


def face_right(g):
    g.player.dir = "right"
    g.player.facing = (1, 0)


def hold(g, item, n=1, dur=None):
    g.inventory.slots[0] = [item, n] + ([dur if dur is not None else ITEMS[item]["durability"]]
                                        if ITEMS[item].get("durability") else [])
    g.hotbar_index = 0


def set_season(g, s):
    g.day = S.SEASONS.index(s) * S.SEASON_DAYS + 1


def temperate(g):
    g.__class__.climate = lambda self: "temperate"


class Base(unittest.TestCase):
    def setUp(self):
        self._climate = Game.climate
        self.g = fresh()
        flat(self.g)
        face_right(self.g)
        Game.climate = lambda self: "temperate"
        Game.weather_id = lambda self: None

    def tearDown(self):
        Game.climate = self._climate
        from game.seasons import SeasonMixin
        Game.weather_id = SeasonMixin.weather_id

    def till_front(self):
        g = self.g
        hold(g, "hoe")
        g.use_selected()
        return g.front_farmland()


# ------------------------------------------------------------------------------------------ tarım (1-6)
class TestFarming(Base):
    def test_01_till(self):
        f = self.till_front()
        self.assertIsNotNone(f)
        self.assertEqual(f["kind"], "farmland")
        self.assertLess(self.g.inventory.slots[0][2], ITEMS["hoe"]["durability"])

    def test_02_plant(self):
        g = self.g
        set_season(g, "spring")
        f = self.till_front()
        hold(g, "seed_wheat", 3)
        g.use_selected()
        self.assertEqual(f["data"]["crop"], "wheat")
        self.assertEqual(g.inventory.count("seed_wheat"), 2)
        self.assertIn("wheat", g.journal["plants"])

    def test_03_growth_stages(self):
        g = self.g
        set_season(g, "spring")
        f = self.till_front()
        hold(g, "seed_wheat", 1)
        g.use_selected()
        f["data"]["w"] = g.play_time + DAY_LENGTH * 10
        from game.farming import stage_of
        seen = set()
        for _ in range(40):
            g.play_time += DAY_LENGTH * 0.05
            f["data"]["w"] = g.play_time + DAY_LENGTH
            g._farm_t = 5
            g.update_farming(0)
            seen.add(stage_of(f["data"]["g"]))
        self.assertEqual(seen, {0, 1, 2, 3} - ({0} if 0 not in seen else set()) | seen)
        self.assertGreaterEqual(f["data"]["g"], 1.0)
        self.assertIn(3, seen)

    def test_04_water_and_fertilize(self):
        g = self.g
        set_season(g, "spring")
        f = self.till_front()
        hold(g, "seed_carrot", 1)
        g.use_selected()
        hold(g, "watering_can", 1, 5)
        g.use_selected()
        self.assertGreater(f["data"]["w"], g.play_time)
        self.assertEqual(g.inventory.slots[0][2], 4)
        hold(g, "compost", 2)
        g.use_selected()
        self.assertEqual(f["data"]["f"], 2)
        # sulu ve gübreli bitki, susuzdan hızlı büyür
        g2 = fresh()
        flat(g2)
        face_right(g2)
        set_season(g2, "spring")
        hold(g2, "hoe")
        g2.use_selected()
        f2 = g2.front_farmland()
        hold(g2, "seed_carrot", 1)
        g2.use_selected()
        for gg, ff in ((g, f), (g2, f2)):
            gg.play_time += 60
            gg._farm_t = 5
            gg.update_farming(0)
        self.assertGreater(f["data"]["g"], f2["data"]["g"] * 3)

    def test_05_harvest_and_regrow(self):
        g = self.g
        set_season(g, "summer")
        f = self.till_front()
        hold(g, "seed_strawberry", 1)
        g.use_selected()
        f["data"]["g"] = 1.0
        g.inventory.slots[0] = None
        g.interact()
        self.assertGreater(g.inventory.count("strawberry"), 0)
        self.assertEqual(f["data"]["crop"], "strawberry")          # yeniden ürün verir
        self.assertLess(f["data"]["g"], 1.0)
        # yeniden ürün vermeyen bitki: tarla boşalır, tekrar ekilebilir
        f["data"].update({"crop": "wheat", "g": 1.0})
        g.player.action_cd = 0
        hold(g, "sickle")
        g.use_selected()
        self.assertGreaterEqual(g.inventory.count("wheat"), 3)
        self.assertIsNone(f["data"]["crop"])
        hold(g, "seed_wheat", 1)
        set_season(g, "spring")
        g.use_selected()
        self.assertEqual(f["data"]["crop"], "wheat")

    def test_06_season_and_biome_rules(self):
        g = self.g
        set_season(g, "winter")
        f = self.till_front()
        hold(g, "seed_tomato", 1)
        g.use_selected()
        self.assertIsNone(f["data"]["crop"])               # kışın domates ekilmez
        set_season(g, "summer")
        g.use_selected()
        self.assertEqual(f["data"]["crop"], "tomato")
        set_season(g, "winter")                            # mevsim dışı: büyümez
        before = f["data"]["g"]
        f["data"]["w"] = g.play_time + DAY_LENGTH * 3
        g.play_time += 100
        g._farm_t = 5
        g.update_farming(0)
        self.assertEqual(f["data"]["g"], before)
        # özel bitki: Işıl Mantar yalnızca miselyum toprağında
        fit, why = g.crop_fit("glowcap", f)
        self.assertEqual(fit, 0.0)


# ------------------------------------------------------------------------------------------ hayvancılık (7-9)
class TestRanch(Base):
    def pet(self, kind):
        g = self.g
        a = Animal(kind, g.player.x + 30, g.player.y, g.rng)
        g.animals.eco_new(a)
        g.animals.animals.append(a)
        g.adopt(a) if hasattr(g, "adopt") else None
        if not a.pet:
            g.make_pet(a, "Test")
        a.age = "adult"
        a.hunger = 90
        return a

    def test_07_products(self):
        g = self.g
        for kind, item in (("chicken", "egg"), ("sheep", "wool"), ("cow", "bowl_milk")):
            a = self.pet(kind)
            if kind == "cow":
                g.give({"wooden_bowl": 1})
            self.assertTrue(g.animal_product_ready(a))
            self.assertTrue(g.collect_product(a), kind)
            self.assertGreater(g.inventory.count(item), 0, kind)
            self.assertFalse(g.animal_product_ready(a))    # bekleme süresi

    def test_08_needs_respected(self):
        g = self.g
        a = self.pet("sheep")
        a.hunger = 10
        self.assertFalse(g.collect_product(a))              # aç hayvandan ürün alınmaz
        self.assertTrue(a.alive)
        hp = a.hp
        a.hunger = 90
        g.collect_product(a)
        self.assertEqual(a.hp, hp)                          # ürün almak zarar vermez

    def test_09_pen(self):
        g = self.g
        p = g.player
        tx, ty = int(p.x // TILE) + 1, int(p.y // TILE)
        o = g.world.place("feeder", tx, ty)
        hold(g, "berry", 5)
        self.assertTrue(g.fill_pen(o))
        self.assertGreater(o["data"].get("food", 0), 0)


# ------------------------------------------------------------------------------------------ balıkçılık (10-13)
class TestFishing(Base):
    def water_front(self, tile=WATER):
        g = self.g
        p = g.player
        for dy in (-1, 0, 1):
            for dx in (1, 2, 3):
                g.world.set_tile(int(p.x // TILE) + dx, int(p.y // TILE) + dy, tile)

    def test_10_rod_and_bait(self):
        g = self.g
        self.water_front()
        hold(g, "fishing_rod")
        g.give({"worm_bait": 3})
        self.assertTrue(g.start_fishing())
        self.assertEqual(g.fishing["bait"], "worm_bait")
        self.assertEqual(g.fishing["state"], "wait")

    def test_11_fish_by_environment(self):
        g = self.g
        set_season(g, "summer")
        fresh_t = {f for f, _ in fish_table(g, "fresh", "green_forest")}
        sea_t = {f for f, _ in fish_table(g, "sea", "green_forest")}
        trop_t = {f for f, _ in fish_table(g, "tropical", "tropical_forest")}
        self.assertIn("carp", fresh_t)
        self.assertNotIn("sardine", fresh_t)
        self.assertIn("sardine", sea_t)
        self.assertIn("piranha", trop_t)
        self.assertNotIn("icefish", {f for f, _ in fish_table(g, "cold", "snowy_forest")})  # yalnızca kışın
        set_season(g, "winter")
        self.assertIn("icefish", {f for f, _ in fish_table(g, "cold", "snowy_forest")})

    def test_12_catch(self):
        g = self.g
        self.water_front()
        hold(g, "fine_rod")
        caught = 0
        for i in range(30):
            g.fishing = None
            g.start_fishing()
            g.update(0.01)
            g.fishing["t"] = 0.0
            g._update_fishing(0.01)
            self.assertEqual(g.fishing["state"], "bite")
            g.use_selected()                                   # balık vurunca Kullan = çek
            self.assertIsNone(g.fishing)
        caught = sum(s[1] for s in g.inventory.slots if s and s[0].startswith("fish_"))
        self.assertGreater(caught, 10)
        # erken çekilirse kaçar (v1.0.0.3.7: oltayı atan basış sayılmaz; tuş bırakılıp yeniden basılınca)
        g.start_fishing()
        g.interact_held = False
        g._fish_v1037_tick(0.05)
        g.reel()
        self.assertIsNone(g.fishing)

    def test_13_collection(self):
        g = self.g
        g.record_fish("carp", 30.0, "green_forest")
        g.record_fish("carp", 41.5, "green_forest")
        e = g.journal["fish"]["carp"]
        self.assertEqual(e["n"], 2)
        self.assertEqual(e["max"], 41.5)


# ------------------------------------------------------------------------------------------ yemek (14-16)
class TestCooking(Base):
    def near(self, station):
        g = self.g
        p = g.player
        g.world.place(station, int(p.x // TILE) + 1, int(p.y // TILE) + 1)

    def test_14_recipes(self):
        g = self.g
        self.near("cooking_pot")
        g.give({"carrot": 1, "potato": 1, "onion": 1, "bowl_water": 1})
        self.assertTrue(g.can_craft("dish_vegetable_soup"))
        g.craft("dish_vegetable_soup")
        for _ in range(100):
            g.update_crafting(0.1)
        self.assertEqual(g.inventory.count("vegetable_soup"), 1)
        # grup malzemesi: herhangi bir balık
        self.near("campfire")
        g.give({"fish_perch": 1})
        self.assertTrue(g.can_craft("dish_grilled_fish"))
        g.craft("dish_grilled_fish")
        for _ in range(100):
            g.update_crafting(0.1)
        self.assertEqual(g.inventory.count("fish_perch"), 0)
        self.assertEqual(g.inventory.count("grilled_fish"), 1)
        self.assertGreaterEqual(g.stats.get("dishes", 0), 2)

    def test_15_effects(self):
        g = self.g
        p = g.player
        p.hunger = 30
        g.inventory.slots[0] = ["snow_broth", 1]
        g.eat(0)
        self.assertGreater(p.hunger, 60)
        self.assertIn("res_cold", g.buffs)
        self.assertGreater(g.resist("res_cold"), 0.3)

    def test_16_regional(self):
        regional = [k for k, v in ITEMS.items() if v.get("dish") and v.get("region")]
        self.assertGreaterEqual(len(regional), 6)
        for k in regional:
            self.assertTrue(any(r["out"] == k for r in RECIPE_BY_ID.values()), k)
        g = self.g
        g.player.hunger = 20
        g.inventory.slots[0] = ["desert_wrap", 1]
        g.eat(0)
        self.assertEqual(len(g.journal["dishes"]), 1)


# ------------------------------------------------------------------------------------------ mevsimler (17-20)
class TestSeasons(unittest.TestCase):
    def test_17_cycle(self):
        seq = [S.season_of_day(d) for d in range(1, 4 * S.SEASON_DAYS + 2)]
        self.assertEqual(seq[0], "spring")
        self.assertEqual(seq[S.SEASON_DAYS], "summer")
        self.assertEqual(seq[2 * S.SEASON_DAYS], "autumn")
        self.assertEqual(seq[3 * S.SEASON_DAYS], "winter")
        self.assertEqual(seq[4 * S.SEASON_DAYS], "spring")
        g = fresh()
        g.day = S.SEASON_DAYS + 1
        g.update_seasons()
        g.day = 2 * S.SEASON_DAYS + 1
        g.update_seasons()
        self.assertEqual(g.stats.get("seasons"), 1)

    def test_18_biome_variation(self):
        for c in ("temperate", "cold", "hot"):
            self.assertLess(S.TEMP_OFFSET[c]["winter"], S.TEMP_OFFSET[c]["summer"])
        self.assertNotEqual(S.TINT["temperate"]["autumn"], S.TINT["temperate"]["spring"])
        # tropik bölgede mevsim farkı küçük
        trop = S.TEMP_OFFSET["tropical"]
        self.assertLessEqual(max(trop.values()) - min(trop.values()), 6)

    def test_19_weather(self):
        seen = {}
        for d in range(1, 400):
            for b in ("green_forest", "desert", "snowy_forest", "volcanic", "mushroom_forest"):
                w = S.weather_of(SEED, d, b)
                if w:
                    seen.setdefault(w, set()).add(b)
        self.assertIn("sandstorm", seen)
        self.assertEqual(seen["sandstorm"], {"desert"})
        self.assertIn("ashfall", seen)
        self.assertEqual(seen["ashfall"], {"volcanic"})
        self.assertIn("storm", seen)
        g = fresh()
        g.weather_id = lambda: "drought"
        self.assertEqual(g.rain_override(0.8), 0.0)
        g.weather_id = lambda: "heatwave"
        self.assertGreater(g.thirst_factor(), 1.0)

    def test_20_events(self):
        evs = {}
        for d in range(1, 400):
            e = S.event_of(SEED, d)
            if e:
                evs.setdefault(e, []).append(S.season_of_day(d))
        self.assertGreaterEqual(len(evs), 5)
        for e, ss in evs.items():
            for s in ss:
                self.assertIn(s, S.EVENTS[e]["seasons"])
        g = fresh()
        d = next(d for d in range(1, 400) if S.event_of(g.seed, d))
        g.day = d
        g.update_seasons()
        self.assertIn(d, g.event_log)
        g.event_participate("x")
        self.assertEqual(g.stats.get("events_joined"), 1)


# ------------------------------------------------------------------------------------------ keşif (21-25)
class TestExplore(Base):
    def test_21_journal_auto(self):
        g = self.g
        g.record_artifact("pottery_shard", "test")
        g.record_fish("perch", 20, "green_forest")
        self.assertIn("pottery_shard", g.journal["artifacts"])
        self.assertIn("perch", g.journal["fish"])

    def test_22_rewards(self):
        g = self.g
        for f in list(FISH)[:5]:
            g.record_fish(f, 10, "green_forest")
        g._ach_t = 5
        g.update_progress(0)
        self.assertIn("fish:5", g.milestones)
        self.assertGreater(g.inventory.count("worm_bait"), 0)

    def test_23_dig_sites_generated(self):
        g = Game(seed=4242)
        found = 0
        for cy in range(-12, 12):
            for cx in range(-12, 12):
                for ly in range(16):
                    for lx in range(16):
                        tx, ty = cx * 16 + lx, cy * 16 + ly
                        if g.world.gen_object_kind(tx, ty, g.world.gen_tile(tx, ty)) == "dig_site":
                            found += 1
        self.assertGreater(found, 0)

    def test_24_dig_and_artifacts(self):
        g = self.g
        p = g.player
        o = g.world.place("dig_site", int(p.x // TILE) + 1, int(p.y // TILE))
        o["data"]["site"] = "settlement"
        hold(g, "brush")
        for _ in range(3):
            g.use_selected()
        self.assertNotIn(o["id"], g.world.objects)                    # 3 katmandan sonra biter
        self.assertGreaterEqual(len(g.journal.get("artifacts", {})), 1)  # son katman eser garantili
        self.assertTrue(any(s and s[0] in ARTIFACTS for s in g.inventory.slots))
        self.assertEqual(g.stats["digs"], 1)

    def test_25_museum(self):
        g = self.g
        p = g.player
        case = g.world.place("display_case", int(p.x // TILE) + 1, int(p.y // TILE))
        g.inventory.slots[0] = ["bronze_brooch", 1]
        g.hotbar_index = 0
        g.use_selected()
        self.assertEqual(case["data"]["item"], "bronze_brooch")
        self.assertEqual(g.museum_count(), 1)
        aq = g.world.place("aquarium", int(p.x // TILE), int(p.y // TILE) - 1)
        g.inventory.slots[0] = ["bronze_brooch", 1]
        g.display_put(aq, 0)
        self.assertIsNone(aq["data"].get("item"))                     # akvaryuma eser konmaz
        g.inventory.slots[0] = None
        g.interact()
        self.assertIsNone(case["data"]["item"])
        self.assertEqual(g.inventory.count("bronze_brooch"), 1)


# ------------------------------------------------------------------------------------------ yaşam / ulaşım (26-30)
class TestLife(Base):
    def test_26_camp(self):
        g = self.g
        hold(g, "camp_kit", 1)
        g.use_selected()
        kinds = {o["kind"] for o in g.world.objects.values() if o["data"].get("camp")}
        self.assertEqual(kinds, {"tent", "campfire", "camp_flag"})
        self.assertTrue(any(m.get("camp") for m in g.map_markers))
        flag = next(o for o in g.world.objects.values() if o["kind"] == "camp_flag")
        g.pack_camp(flag)
        self.assertFalse(any(o["data"].get("camp") for o in g.world.objects.values()))
        self.assertEqual(g.inventory.count("camp_kit"), 1)

    def test_27_comfort(self):
        g = self.g
        p = g.player
        cx, cy = int(p.x // TILE), int(p.y // TILE)
        for dx in range(-3, 4):
            for dy in range(-3, 4):
                if max(abs(dx), abs(dy)) == 3:
                    g.world.place("wood_wall", cx + dx, cy + dy)
                g.world.place("wood_roof", cx + dx, cy + dy)
        g.update_status()
        self.assertTrue(g.shelter["sheltered"])
        base = g.comfort()[0]
        for k, d in (("bed", (-2, -2)), ("lamp", (2, -2)), ("rug", (0, 2)), ("flower_pot", (2, 2)),
                     ("stove", (-2, 2)), ("chest", (-2, 0))):
            g.world.place(k, cx + d[0], cy + d[1])
        score, have = g.comfort()
        self.assertGreater(score, base)
        self.assertTrue(have["bed"] and have["kitchen"] and have["decor"])
        g._comfort = score
        self.assertGreater(g.comfort_effects()["warmth"], 0)

    def test_28_land_mount(self):
        g = self.g
        a = Animal("horse", g.player.x + 30, g.player.y, g.rng)
        g.animals.eco_new(a)
        g.animals.animals.append(a)
        g.make_pet(a, "Rüzgâr")
        a.pet["loyalty"] = 90
        a.pet["saddle"] = True
        a.age = "adult"
        if hasattr(g, "mount_pet"):
            g.mount_pet(a)
        else:
            g.mount = a.uid
        self.assertIsNotNone(g.mount)
        self.assertGreater(g.mount_speed(), 1.0)

    def test_29_raft_boat(self):
        g = self.g
        p = g.player
        ptx, pty = int(p.x // TILE), int(p.y // TILE)
        for dx in range(1, 12):
            for dy in range(-2, 3):
                g.world.set_tile(ptx + dx, pty + dy, WATER)
        hold(g, "raft", 1)
        g.use_selected()
        raft = next(o for o in g.world.objects.values() if o["kind"] == "raft")
        g.inventory.slots[0] = None
        g.player.action_cd = 0
        g.interact()
        self.assertEqual(g.boat, raft["id"])
        x0 = p.x
        for _ in range(40):
            g.update(0.05, 1.0, 0)
        self.assertGreater(p.x, x0 + 50)                                # suda ilerler
        self.assertEqual(g.world.tile_at(int(p.x // TILE), int(p.y // TILE)), WATER)
        self.assertEqual((raft["tx"], raft["ty"]), (int(p.x // TILE), int(p.y // TILE)))
        for _ in range(60):                                             # karaya giremez
            g.update(0.05, -1.0, 0)
        self.assertGreaterEqual(p.x // TILE, ptx + 1)
        face_right(g)
        g.player.dir = "left"
        g.player.facing = (-1, 0)
        g.player.action_cd = 0
        g.interact()
        self.assertIsNone(g.boat)
        self.assertNotEqual(g.world.tile_at(int(p.x // TILE), int(p.y // TILE)), WATER)
        # sal derine gidemez, tekne gider
        g.world.set_tile(ptx + 5, pty, DEEP)
        g.boat = raft["id"]
        self.assertTrue(g.boat_collides((ptx + 5.5) * TILE, (pty + 0.5) * TILE, 6))
        g.boat = None

    def test_30_character(self):
        g = self.g
        self.assertTrue(g.set_look("hair", "long"))
        self.assertTrue(g.set_look("hair_c", 3))
        self.assertFalse(g.set_look("hat", "hat_chef"))               # kilitli
        g.cosmetics.add("hat_chef")
        self.assertTrue(g.set_look("hat", "hat_chef"))
        g2 = Game.from_save(json.loads(json.dumps(g.to_save())))
        self.assertEqual(g2.look["hair"], "long")
        self.assertEqual(g2.look["hat"], "hat_chef")


# ------------------------------------------------------------------------------------------ genel (31-36)
class TestGeneral(Base):
    def test_31_achievements_stats(self):
        g = self.g
        self.assertGreaterEqual(len(ACH), 30)
        g.stat_add("harvested", 49)
        g._ach_t = 5
        g.update_progress(0)
        self.assertNotIn("farm_2", g.achievements)
        g.stat_add("harvested", 1)
        g._ach_t = 5
        g.update_progress(0)
        self.assertIn("farm_2", g.achievements)
        self.assertIn("hat_straw", g.cosmetics)
        x0 = g.player.x
        g.player.x += 64
        g.update_progress(0.1)
        g.update_progress(0.1)
        self.assertGreater(g.stats.get("distance", 0), 0)
        _ = x0

    def test_32_save_everything(self):
        g = self.g
        set_season(g, "spring")
        f = self.till_front()
        hold(g, "seed_wheat", 1)
        g.use_selected()
        g.record_fish("carp", 33, "green_forest")
        g.record_artifact("old_map", "x")
        g.stat_add("fish", 3)
        g.achievements["fish_1"] = 1
        g.event_log[3] = "bloom"
        d = json.loads(json.dumps(g.to_save()))
        g2 = Game.from_save(d)
        f2 = g2.world.floor_at(f["tx"], f["ty"])
        self.assertIsNotNone(f2)
        self.assertEqual(f2["data"]["crop"], "wheat")
        self.assertIn("carp", g2.journal["fish"])
        self.assertIn("old_map", g2.journal["artifacts"])
        self.assertEqual(g2.stats["fish"], 3)
        self.assertIn("fish_1", g2.achievements)
        self.assertEqual(g2.event_log.get(3), "bloom")

    def test_33_chunk_unload(self):
        g = self.g
        set_season(g, "spring")
        f = self.till_front()
        hold(g, "seed_corn", 1)
        g.use_selected()
        key = (f["tx"], f["ty"])
        p = g.player
        p.x += 3000
        for _ in range(60):
            g.update(0.05)
        p.x -= 3000
        for _ in range(60):
            g.update(0.05)
        f2 = g.world.floor_at(*key)
        self.assertIsNotNone(f2)
        self.assertEqual(f2["data"]["crop"], "corn")

    def test_35_performance(self):
        g = self.g
        set_season(g, "spring")
        p = g.player
        ptx, pty = int(p.x // TILE), int(p.y // TILE)
        for i in range(60):
            o = g.world.place("farmland", ptx - 5 + i % 10, pty - 5 + i // 10)
            o["data"].update({"soil": GRASS, "crop": "wheat", "g": 0.2, "w": -1, "f": 0, "sick": False,
                              "t": g.play_time})
        t0 = time.perf_counter()
        n = 200
        for _ in range(n):
            g.update(1 / 60)
        ms = (time.perf_counter() - t0) / n * 1000
        self.assertLess(ms, 8.0, "kare başı %.2f ms" % ms)

    def test_36_new_game_runs(self):
        g = fresh(99)
        for _ in range(300):
            g.update(0.05, 0.5, 0.3)
        self.assertFalse(g.dead)
        self.assertTrue(g.season in S.SEASONS)


if __name__ == "__main__":
    unittest.main()
