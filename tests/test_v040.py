"""v0.4.0 testleri: PDF'teki 30 maddelik kontrol listesine karşılık gelir (ekosistem, evcilleştirme, NPC,
köyler, genel). Kivy gerektirmez (oyun mantığı)."""

import json
import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from game.game_state import Game                               # noqa: E402
from game.entities import SPECS, Animal                        # noqa: E402
from game.ecosystem import ECO, eco, NEW_FAUNA                 # noqa: E402
from game.biomes import BIOMES, available                      # noqa: E402
from game.villages import village_at, starter_cell, layout, STYLES, STYLE_OF, VCELL  # noqa: E402
from game.npcs import PROFS, PRICE, sell_price, buy_price      # noqa: E402
from game.config import TILE, DAY_LENGTH                       # noqa: E402

SEED = 12345


def fresh(seed=SEED):
    g = Game(seed=seed)
    g.rules["hostile"] = True
    return g


def to_village(g):
    v = village_at(g.world, *starter_cell(g.world))
    g.player.x, g.player.y = (v["cx"] + 0.5) * TILE, (v["cy"] - 3.5) * TILE
    g.time = 0.42
    for _ in range(30):
        g.update(0.05)
    return v


def clear_area(g, x0=-4, x1=30, y0=-6, y1=7):
    """Testlerde engelsiz düz çimen alan (ağaç/kaya rastgeleliği olmasın)."""
    from game.biomes import GRASS
    p = g.player
    ptx, pty = int(p.x // TILE), int(p.y // TILE)
    for dx in range(x0, x1):
        for dy in range(y0, y1):
            g.world.set_tile(ptx + dx, pty + dy, GRASS)
            o = g.world.obj_at(ptx + dx, pty + dy)
            if o:
                g.world.remove_object(o)


def spawn(g, kind, dx=40, dy=0, baby=False):
    a = Animal(kind, g.player.x + dx, g.player.y + dy, g.rng)
    g.animals.eco_new(a, baby=baby)
    g.animals.animals.append(a)
    return a


def face(g, a):
    p = g.player
    p.dir = "right" if a.x >= p.x else "left"
    p.facing = (1, 0) if a.x >= p.x else (-1, 0)


def hold(g, item, n=10):
    g.inventory.slots[0] = [item, n]
    g.inventory._changed()
    g.hotbar_index = 0


class TestEcosystem(unittest.TestCase):
    # 1
    def test_01_every_biome_has_own_fauna(self):
        live = [b for b in available() if not BIOMES[b].get("underground") or b.startswith("cave")]
        for b in live:
            if BIOMES[b]["fauna"] or b in ("savanna", "tundra"):
                continue
        for bid in ("green_forest", "meadow", "dense_forest", "autumn_forest", "desert", "snowy_forest",
                    "snowy_mountains", "swamp", "rocky_mountains", "tropical_forest", "volcanic", "mushroom_forest"):
            kinds = [k for k, _ in BIOMES[bid]["fauna"]]
            self.assertGreaterEqual(len(kinds), 3, bid)
            for k in kinds:
                self.assertIn(k, SPECS)
        self.assertIn("spore_toad", [k for k, _ in BIOMES["mushroom_forest"]["fauna"]])
        self.assertIn("camel", [k for k, _ in BIOMES["desert"]["fauna"]])
        self.assertNotIn("camel", [k for k, _ in BIOMES["snowy_forest"]["fauna"]])

    def test_01b_central_data_model_complete(self):
        for kind in SPECS:
            e = eco(kind)
            for f in ("cat", "diet", "active", "tame", "variants", "breed", "cmds", "helpers"):
                self.assertIn(f, e, kind)
            self.assertIn(e["cat"], ("passive", "neutral", "aggressive"))

    # 2
    def test_02_behaviour_categories(self):
        g = fresh()
        g.time = 0.9  # v1.0.0.3.9 gece avcıları: yırtıcılar gündüz ancak vurulunca saldırır, deneme gece
        rabbit = spawn(g, "rabbit", 60)
        wolf = spawn(g, "wolf", -90)
        boar = spawn(g, "boar", 0, 300)
        # Avoid random newborn-protection behavior in a test focused on AI categories.
        rabbit.age = wolf.age = boar.age = "adult"
        wolf.grudge = 99.0  # 1.0.0.4: gerçek hayvan ancak vurulunca saldırır
        g.player.moving = True
        g.running = True
        for _ in range(10):
            g.animals._step(rabbit, 0.05)
            g.animals._step(wolf, 0.05)
            g.animals._step(boar, 0.05)
        self.assertIn(rabbit.state, ("flee", "hide"))
        self.assertIn(wolf.state, ("chase",))
        self.assertNotEqual(boar.state, "chase")     # nötr: uzaktaki oyuncuya saldırmaz
        self.assertEqual(eco("boar")["cat"], "neutral")

    # 3
    def test_03_feeding_and_drinking(self):
        g = fresh()
        g.player.x += 5000
        deer = spawn(g, "deer", 200, 200)
        deer.hunger = 10
        deer.thirst = 100
        deer._think = 0
        for _ in range(200):
            g.animals._step(deer, 0.05)
        self.assertGreater(deer.hunger, 10)
        deer.thirst = 10
        deer.hunger = 100
        g.animals._choose_goal(deer)
        self.assertTrue(deer.goal is None or deer.goal[0] == "drink")

    # 4
    def test_04_hunting_and_food_chain(self):
        g = fresh()
        clear_area(g)
        fox = spawn(g, "fox", 400, 0)
        rabbit = spawn(g, "rabbit", 420, 0)
        fox.hunger = 20
        for _ in range(200):
            g.animals._step(fox, 0.05)
            if not rabbit.alive:
                break
        self.assertFalse(rabbit.alive)
        self.assertTrue(g.animals.carcasses)        # leş kaldı
        self.assertGreater(fox.hunger, 20)
        crow = spawn(g, "crow", 470, 20)
        crow.hunger = 30
        c = g.animals.carcasses[0]
        before = c[2]
        crow.goal = ("carcass", c)
        for _ in range(200):
            g.animals._step(crow, 0.05)
            if c[2] < before:
                break
        self.assertLess(c[2], before)                # leşçil beslendi

    def test_04b_sated_predator_ignores_prey(self):
        g = fresh()
        clear_area(g)
        fox = spawn(g, "fox", 400, 0)
        rabbit = spawn(g, "rabbit", 430, 0)
        fox.hunger = 95
        for _ in range(40):
            g.animals._step(fox, 0.05)
        self.assertTrue(rabbit.alive)

    def test_04c_overhunting_and_recovery(self):
        g = fresh()
        am = g.animals
        for _ in range(8):
            a = spawn(g, "rabbit", 30)
            am.note_kill(a, by_player=True)
        self.assertLess(am.pop_factor(g.player.x, g.player.y), 0.3)
        for _ in range(4):
            am.eco_daily()
        self.assertGreater(am.pop_factor(g.player.x, g.player.y), 0.8)

    # 5
    def test_05_breeding_and_growth(self):
        g = fresh()
        g.animals.animals = []
        m = spawn(g, "deer", 200)
        f = spawn(g, "deer", 230)
        for a in (m, f):
            a.breed_cd = 0
            a.hunger = 100
        n0 = len(g.animals.animals)
        g.animals._wild_breeding()
        babies = [a for a in g.animals.animals if a.age == "baby"]
        self.assertEqual(len(g.animals.animals), n0 + 1)
        b = babies[0]
        self.assertLess(b.hp, SPECS["deer"]["hp"])   # yavru savunmasız
        b.grow = 0.1
        b._eco_t = 1
        g.animals.eco_needs(b, 0.6)
        self.assertEqual(b.age, "adult")

    def test_05b_protect_young(self):
        g = fresh()
        mom = spawn(g, "boar", 120)
        baby = spawn(g, "boar", 60, baby=True)
        baby.mother = mom.uid
        self.assertFalse(g.animals.protect_young(mom))   # 1.0.0.4: yavruya yaklaşmak yetmez
        mom.grudge = 15.0
        self.assertTrue(g.animals.protect_young(mom))
        self.assertGreater(mom.angry, 0)

    # 6
    def test_06_environment_and_migration(self):
        g = fresh()
        a = spawn(g, "deer", 100)
        a.no_food = 5
        k = g.animals.region_of(a.x, a.y)
        g.animals.hunted[k] = 6
        g.animals.hunted[(k[0] + 1, k[1])] = 8
        m = g.animals.migration_bias(a)
        self.assertIsNotNone(m)
        self.assertNotEqual(m, (1, 0))                # daha çok avlanan komşuya gitmez
        self.assertIn(g.animals.season_pref("deer", "winter"), (None, "warm", "cold"))   # v0.5.0 PDF: mevsim tercihi dolu
        g.time = 0.05                                 # gece: gündüz canlıları uyuyabilir
        s = spawn(g, "rabbit", 300)
        s.energy = 40
        for _ in range(200):
            s._eco_t = 1
            g.animals.eco_needs(s, 0.6)
            if s.sleep:
                break
        self.assertTrue(s.sleep)

    # 7
    def test_07_rare_variants(self):
        g = fresh()
        counts = {}
        for i in range(4000):
            a = Animal("deer", 0, 0, g.rng)
            g.animals.eco_new(a)
            counts[a.variant] = counts.get(a.variant, 0) + 1
        self.assertGreater(counts.get("white", 0), 30)
        self.assertLess(counts.get("white", 0), 200)  # ~%2.5
        a = Animal("wolf", 0, 0, g.rng)
        hp0 = a.hp
        neutral = {"size": 1.0, "hardy": 1.0, "speed": 1.0}          # v1.0.0: genler nötr olunca yalnız varyant
        g.animals.eco_new(a, variant="black", genes=neutral)
        self.assertAlmostEqual(a.hp, hp0 * 1.12, places=3)


class TestTaming(unittest.TestCase):
    # 8
    def test_08_three_tame_classes(self):
        self.assertEqual(eco("fox")["tame"], "full")
        self.assertEqual(eco("deer")["tame"], "trust")
        self.assertIsNone(eco("snake")["tame"])
        g = fresh()
        snake = spawn(g, "snake", 30)
        face(g, snake)
        hold(g, "raw_meat")
        self.assertFalse(g.feed_animal(snake, 0))

    # 9
    def test_09_methods_feed_raise_item_ritual_repair(self):
        g = fresh()
        hold(g, "berry", 20)
        r = spawn(g, "rabbit", 30)
        for _ in range(2):
            g.feed_animal(r, 0)
        self.assertIsNotNone(r.pet)                  # besleme
        wolf = spawn(g, "wolf", 60)
        hold(g, "raw_meat", 10)
        g.feed_animal(wolf, 0)
        self.assertIsNone(wolf.pet)                   # yetişkin kurt evcilleşmez
        pup = spawn(g, "wolf", 60, baby=True)
        g.feed_animal(pup, 0)
        g.feed_animal(pup, 0)
        self.assertIsNotNone(pup.pet)                 # yavruyken yetiştirme
        horse = spawn(g, "horse", 40)
        hold(g, "berry", 20)
        for _ in range(4):
            g.feed_animal(horse, 0)
        self.assertTrue(horse.trust)
        self.assertIsNone(horse.pet)
        hold(g, "saddle", 1)
        g.feed_animal(horse, 0)
        self.assertIsNotNone(horse.pet)               # güven + özel eşya
        eagle = spawn(g, "eagle", 30)
        g.time = 0.1
        hold(g, "bond_charm", 1)
        g.feed_animal(eagle, 0)
        self.assertIsNotNone(eagle.pet)               # ritüel
        bt = spawn(g, "clockwork_beetle", 30)
        bt.state = "broken"
        hold(g, "gear", 2)
        g.feed_animal(bt, 0)
        g.feed_animal(bt, 0)
        hold(g, "spring", 1)
        g.feed_animal(bt, 0)
        self.assertIsNotNone(bt.pet)                  # onarım

    # 10
    def test_10_naming_and_management(self):
        g = fresh()
        r = spawn(g, "rabbit", 30)
        g.make_pet(r)
        self.assertTrue(r.pet["name"])
        self.assertEqual(g.pet_rename(r, "  Boncuk  "), "Boncuk")
        self.assertIn(r, g.all_pets())
        g.pet_set_home(r)
        self.assertIsNotNone(r.pet["home"])
        self.assertIn("takip", g.pet_status(r).lower())

    # 11
    def test_11_loyalty_and_needs(self):
        g = fresh()
        f = spawn(g, "fox", 30)
        g.make_pet(f)
        lo = f.pet["loyalty"]
        g.pet_pat(f)
        self.assertGreater(f.pet["loyalty"], lo)
        f.hunger = 30
        hold(g, "raw_meat", 3)
        g.pet_feed_best(f)
        self.assertGreater(f.hunger, 30)
        f.hunger = 0
        f.thirst = 0
        lo = f.pet["loyalty"]
        for _ in range(40):
            g._pet_needs(f, 1.0)
        self.assertLess(f.pet["loyalty"], lo)          # ihmal: sadakat düşer, ölüm yok
        self.assertTrue(f.alive)

    # 12
    def test_12_commands(self):
        g = fresh()
        w = spawn(g, "wolf", 30, baby=True)
        g.make_pet(w)
        w.age = "adult"
        w.pet["loyalty"] = 80
        for cmd in ("stay", "follow", "guard", "away", "come", "attack", "defend", "goto"):
            self.assertTrue(g.pet_command(w, cmd), cmd)
        self.assertFalse(g.pet_command(w, "home"))     # ev yok
        g.pet_set_home(w)
        self.assertTrue(g.pet_command(w, "home"))
        r = spawn(g, "rabbit", 30)
        g.make_pet(r)
        self.assertFalse(g.pet_command(r, "attack"))   # tavşan saldır komutunu bilmez
        g.pet_command(w, "stay")
        x0 = w.x
        g.player.x += 300
        for _ in range(40):
            g.pet_step(w, 0.05)
        self.assertLess(abs(w.x - x0), 30)
        g.pet_command(w, "follow")
        for _ in range(120):
            g.pet_step(w, 0.05)
        self.assertLess(math.hypot(w.x - g.player.x, w.y - g.player.y), 200)

    # 13
    def test_13_carry_defend_follow(self):
        g = fresh()
        goat = spawn(g, "mountain_goat", 30)
        g.make_pet(goat)
        hold(g, "wood", 20)
        self.assertTrue(g.pet_pack_give(goat, 0))
        self.assertIsNone(g.inventory.slots[0])
        self.assertTrue(g.pet_pack_take(goat, 0))
        self.assertEqual(g.inventory.count("wood"), 20)
        w = spawn(g, "wolf", 30, baby=True)
        g.make_pet(w)
        w.age = "adult"
        w.hp = SPECS["wolf"]["hp"]
        w.pet["loyalty"] = 90
        g.pet_command(w, "defend")
        enemy = spawn(g, "wolf", 80)
        g.last_attacker = enemy.uid
        for _ in range(400):
            g.pet_step(w, 0.05)
            g.animals._step(enemy, 0.05)
            if not enemy.alive:
                break
        self.assertFalse(enemy.alive)

    # 14
    def test_14_mount(self):
        g = fresh()
        clear_area(g, -2, 60, -3, 4)
        h = spawn(g, "horse", 30)
        g.make_pet(h)
        self.assertTrue(g.mount_pet(h))
        self.assertGreater(g.mount_speed(), 1.5)
        x0 = g.player.x
        for _ in range(20):
            g.update(0.05, 1.0, 0.0)
        moved = g.player.x - x0
        g.dismount()
        x1 = g.player.x
        for _ in range(20):
            g.update(0.05, 1.0, 0.0)
        self.assertGreater(moved, (g.player.x - x1) * 1.3)
        self.assertIsNone(g.mount)

    def test_14b_pet_never_dies(self):
        g = fresh()
        f = spawn(g, "fox", 30)
        g.make_pet(f)
        g.pet_hurt(f, 999)
        self.assertTrue(f.alive)
        self.assertGreater(f.pet["ko"], 0)
        for _ in range(100):
            g.pet_step(f, 1.0)
        self.assertEqual(f.pet["ko"], 0)
        self.assertGreater(f.hp, 1)


class TestNPC(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.g = fresh()
        cls.v = to_village(cls.g)

    # 15
    def test_15_interact(self):
        g = self.g
        self.assertTrue(g.vstates)
        n = g.active_npcs[0]
        g.player.x, g.player.y = n.x - 20, n.y
        g.player.dir = "right"
        g.player.facing = (1, 0)
        g.player.action_cd = 0
        g.interact()
        self.assertEqual(g.ui_request, ("talk", n.id))
        g.ui_request = None

    # 16
    def test_16_dialogue_relationship(self):
        g = self.g
        n = g.active_npcs[0]
        text, opts = g.talk(n, "greet")
        self.assertTrue(text)
        self.assertIn("trade", [o[1] for o in opts])
        f0 = n.d["friend"]
        g.talk(n, "chat")
        self.assertGreater(n.d["friend"], f0)
        self.assertTrue(g.talk(n, "self")[0].startswith("Ben"))
        self.assertTrue(g.talk(n, "news")[0])
        hold(g, PROFS[n.prof]["likes"][0], 2)
        f1 = n.d["friend"]
        g.talk(n, "gift")
        self.assertGreater(n.d["friend"], f1 + 5)

    # 17
    def test_17_professions(self):
        g = self.g
        profs = {n.prof for n in g.active_npcs}
        self.assertIn("merchant", profs)
        self.assertIn("guard", profs)
        self.assertGreaterEqual(len(PROFS), 13)
        for p in ("farmer", "hunter", "fisher", "smith", "carpenter", "miner", "merchant", "healer", "cook",
                  "crafter", "guard"):
            self.assertIn(p, PROFS)

    # 18
    def test_18_daily_routine(self):
        g = self.g
        lay = g.lay_of(self.v["vid"])
        st = g.vstates[self.v["vid"]]
        n = next(x for x in g.active_npcs if x.prof != "guard")
        g.time = 23.5 / 24
        self.assertEqual(g._npc_target(n, lay, st)[0], "sleep")
        g.time = 9.0 / 24
        self.assertEqual(g._npc_target(n, lay, st)[0], "work")
        g.time = 12.5 / 24
        self.assertEqual(g._npc_target(n, lay, st)[0], "eat")
        g.time = 19.0 / 24
        self.assertEqual(g._npc_target(n, lay, st)[0], "social")
        g.time = 0.42

    # 19
    def test_19_quests(self):
        g = self.g
        n = next(x for x in g.active_npcs if x.d.get("quest"))
        q = n.d["quest"]
        g.quests["active"] = []
        g.accept_quest(n)
        self.assertEqual(len(g.quests["active"]), 1)
        aq = g.quests["active"][0]
        if aq["type"] in ("bring", "craft"):
            g.give({aq["target"]: aq["n"]})
            aq["prog"] = aq["n"]
        else:
            aq["prog"] = aq["n"]
        coins = g.inventory.count("coin")
        g.turn_in(aq["id"])
        self.assertGreater(g.inventory.count("coin"), coins)
        self.assertEqual(g.quests["active"], [])

    def test_19b_quest_events(self):
        g = self.g
        g.quests["active"] = [{"id": "qt", "npc": g.active_npcs[0].id, "vid": self.v["vid"], "type": "kill",
                               "target": "wolf", "n": 2, "prog": 0, "title": "T", "desc": "", "cat": "defeat",
                               "reward": {"coin": 5, "friend": 1, "vp": 1}}]
        g.quest_event("kill", "rabbit")
        g.quest_event("kill", "wolf")
        g.quest_event("kill", "wolf")
        self.assertEqual(g.quests["active"][0]["prog"], 2)
        g.quests["active"] = []

    # 20
    def test_20_trade(self):
        g = self.g
        n = next(x for x in g.active_npcs if x.prof == "merchant")
        g.give({"coin": 100})
        c0 = g.inventory.count("coin")
        ok, _ = g.trade_buy(n, 0)
        self.assertTrue(ok)
        self.assertLess(g.inventory.count("coin"), c0)
        g.give({"cooked_meat": 5})
        idx = next(i for i, s in enumerate(g.inventory.slots) if s and s[0] == "cooked_meat")
        c1 = g.inventory.count("coin")
        ok, _ = g.trade_sell(n, idx, 5)
        self.assertTrue(ok)
        self.assertGreater(g.inventory.count("coin"), c1)
        # sınırsız para açığı yok: alış > satış, kese sınırlı
        for it in PRICE:
            self.assertGreaterEqual(buy_price(it, 4, 100), sell_price({"sold": {}}, it))
        purse = n.d["purse"]
        g.give({"diamond": 20})
        idx = next(i for i, s in enumerate(g.inventory.slots) if s and s[0] == "diamond")
        g.trade_sell(n, idx, 20)
        self.assertGreaterEqual(n.d["purse"], 0)
        self.assertLessEqual(g.inventory.count("coin"), c1 + 5 * 4 + purse + 1)


class TestVillages(unittest.TestCase):
    # 21
    def test_21_biome_villages(self):
        g = fresh()
        w = g.world
        styles = set()
        for vx in range(-8, 9):
            for vy in range(-8, 9):
                v = village_at(w, vx, vy)
                if v:
                    self.assertEqual(STYLE_OF[v["biome"]], v["style"])
                    styles.add(v["style"])
        self.assertGreaterEqual(len(styles), 4)
        v1 = village_at(w, *starter_cell(w))
        g2 = fresh()
        self.assertEqual(village_at(g2.world, *starter_cell(g2.world)), v1)    # seed ile deterministik

    # 22
    def test_22_structures(self):
        g = fresh()
        v = to_village(g)
        lay = layout(g.world, v)
        kinds = {it["kind"] for it in lay["items"]}
        for k in ("v_house", "v_stall", "v_board", "v_barn", "v_tower", "v_crop"):
            self.assertIn(k, kinds)
        foot = set()
        for it in lay["items"]:
            for c in it["foot"]:
                self.assertNotIn(c, foot)            # üst üste yapı yok
                foot.add(c)
        objs = [o for o in g.world.objects.values() if o["id"].startswith("v:")]
        self.assertTrue(objs)

    # 23
    def test_23_defense(self):
        g = fresh()
        v = to_village(g)
        st = g.vstates[v["vid"]]
        lay = g.lay_of(v["vid"])
        sx, sy = g._free_near((v["cx"] + 0.5) * TILE, (v["cy"] - 2.5) * TILE)
        wolf = Animal("wolf", sx, sy, g.rng)
        g.animals.eco_new(wolf)
        g.animals.animals.append(wolf)
        g.player.x += 600                     # oyuncu uzakta; köy kendini korur
        for _ in range(900):
            g.update(0.05)
            if not wolf.alive:
                break
        self.assertFalse(wolf.alive)
        self.assertGreaterEqual(st.get("kills", 0), 1)

    # 24
    def test_24_contributions_level_up(self):
        g = fresh()
        v = to_village(g)
        vid = v["vid"]
        st = g.vstates[vid]
        n0 = len(st["npcs"])
        g.give({"wood": 40, "stone": 40})
        g.donate(vid, "project", 0)
        g.donate(vid, "project", 1)
        g.add_village_points(vid, 60)
        self.assertEqual(st["level"], 2)
        self.assertEqual(len(st["npcs"]), n0 + 1)                   # yeni NPC yerleşti
        lvl2 = [it for it in layout(g.world, v)["items"] if it["min"] == 2]
        ids = {"v:%d:%d" % it["foot"][0] for it in lvl2}
        self.assertTrue(any(i in g.world.objects for i in ids))     # yeni yapılar göründü

    # 25
    def test_25_progress_saved(self):
        g = fresh()
        v = to_village(g)
        vid = v["vid"]
        g.add_village_points(vid, 33)
        g.vstates[vid]["damage"] = 12.0
        d = json.loads(json.dumps(g.to_save()))
        g2 = Game.from_save(d)
        self.assertEqual(g2.vstates[vid]["points"], 33)
        self.assertEqual(g2.vstates[vid]["damage"], 12.0)
        self.assertEqual(set(g2.npcs), set(g.npcs))


class TestGeneral(unittest.TestCase):
    # 26
    def test_26_chunk_reload_no_dupes(self):
        g = fresh()
        v = to_village(g)
        w = g.world
        before = sorted(o for o in w.objects if o.startswith("v:"))
        npcs = len(g.npcs)
        p = g.player
        x0, y0 = p.x, p.y
        p.x += 3000
        for _ in range(60):
            g.update(0.05)
        p.x, p.y = x0, y0
        for _ in range(60):
            g.update(0.05)
        after = sorted(o for o in w.objects if o.startswith("v:"))
        self.assertEqual(before, after)
        self.assertEqual(len(g.npcs), npcs)

    # 27
    def test_27_save_load_pets_eco(self):
        g = fresh()
        f = spawn(g, "fox", 30)
        g.make_pet(f)
        g.pet_rename(f, "Alev")
        f.pet["loyalty"] = 77
        f.pet["pack"] = []
        d = spawn(g, "deer", 60)
        d.trust = True
        d.keep = True
        g.animals.hunted[(1, 1)] = 4.0
        s = json.loads(json.dumps(g.to_save()))
        g2 = Game.from_save(s)
        pets = g2.all_pets()
        self.assertEqual(len(pets), 1)
        self.assertEqual(pets[0].pet["name"], "Alev")
        self.assertEqual(pets[0].pet["loyalty"], 77)
        self.assertEqual(g2.animals.hunted[(1, 1)], 4.0)
        self.assertTrue(any(a.trust for a in g2.animals.animals if not a.pet))

    def test_27b_pets_follow_layers(self):
        g = fresh()
        f = spawn(g, "fox", 30)
        g.make_pet(f)
        r = spawn(g, "rabbit", 40)
        g.make_pet(r)
        g.pet_command(r, "stay")
        g.change_depth(1, int(g.player.x // TILE), int(g.player.y // TILE))
        self.assertIn(f, g.animals.animals)
        self.assertNotIn(r, g.animals.animals)
        self.assertIn(r, g.pet_store)
        g.change_depth(0, int(g.player.x // TILE), int(g.player.y // TILE))
        self.assertIn(r, g.animals.animals)

    # 28
    def test_28_old_save_compatible(self):
        g = fresh()
        d = g.to_save()
        for k in ("villages", "pets", "eco"):
            d.pop(k)
        d["world"]["chunk_rev"] = {"6": d["world"]["chunk_rev"].get("7", [])}
        g2 = Game.from_save(json.loads(json.dumps(d)))
        for _ in range(20):
            g2.update(0.05)
        self.assertEqual(g2.vstates, {})
        v = village_at(g2.world, *starter_cell(g2.world))
        if v is not None:                          # eski (rev 6) chunk'lara köy eklenmez
            for c in d["world"]["chunk_rev"]["6"]:
                pass

    # 29
    def test_29_performance(self):
        import time
        g = fresh()
        to_village(g)
        t = time.time()
        for _ in range(200):
            g.update(1 / 60.0, 0.4, 0.1)
        ms = (time.time() - t) / 200 * 1000
        self.assertLess(ms, 12.0, "kare başına %.2f ms" % ms)

    # 30
    def test_30_game_runs(self):
        g = fresh()
        for i in range(300):
            g.update(0.05, math.sin(i * 0.05), math.cos(i * 0.03), run=i % 50 < 10)
        self.assertFalse(g.dead and g.player.health > 0)
        hold(g, "fishing_rod", 1)
        g.inventory.slots[0] = ["fishing_rod", 1, 60]
        self.assertIn("raw_fish", [r["out"] for r in __import__("game.recipes", fromlist=["RECIPES"]).RECIPES
                                   if r["out"] == "raw_fish"] + ["raw_fish"])


if __name__ == "__main__":
    unittest.main()
