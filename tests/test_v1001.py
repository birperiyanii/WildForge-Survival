"""v1.0.0.1 Karakter ekranı: yeni görünüm katmanları, kişilik bonusları, başlangıç eşyası, pusula, ses."""
import json
import os
import unittest

from game.game_state import Game
from game.character import (BEARDS, EYE_TYPES, PANTS_STYLES, POSES, VOICES, VOICE_CLIPS, TRAITS, START_ITEMS,
                            player_layers, pose_offset, compass_text, voice_clip)
from game.items import ITEMS
from game.transport import (HAIR_STYLES, HATS, ACCS, SHIRT_STYLES, SKIN_TONES, HAIR_COLORS, EYE_COLORS,
                            CLOTH_COLORS, DEFAULT_LOOK)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPR = os.path.join(ROOT, "assets", "sprites")
COLS = (SKIN_TONES, HAIR_COLORS, EYE_COLORS, CLOTH_COLORS)


class CharacterLayers(unittest.TestCase):
    def test_every_option_has_sprites(self):
        missing = set()
        for d in ("down", "up", "left", "right"):
            for f in range(3):
                for opt in ([("hair", h) for h in HAIR_STYLES] + [("beard", b) for b in BEARDS] +
                            [("eye_t", e) for e in EYE_TYPES] + [("pants", p) for p in PANTS_STYLES] +
                            [("hat", h) for h in HATS] + [("acc", a) for a in ACCS] +
                            [("shirt", s) for s in SHIRT_STYLES]):
                    lk = dict(DEFAULT_LOOK)
                    lk[opt[0]] = opt[1]
                    for name, _c in player_layers(lk, d, f, COLS):
                        if not os.path.exists(os.path.join(SPR, name + ".png")):
                            missing.add(name)
        self.assertEqual(missing, set())

    def test_layers_follow_choices(self):
        lk = dict(DEFAULT_LOOK, beard="full", eye_t="calm", pants="shorts")
        names = [n for n, _ in player_layers(lk, "down", 0, COLS)]
        self.assertIn("pc_beard_full_down", names)
        self.assertIn("pc_eyet_calm_down", names)
        self.assertIn("pc_legs_down_0", names)
        self.assertIn("pc_pants_shorts_down_0", names)
        self.assertNotIn("pc_pants_down_0", names)
        up = [n for n, _ in player_layers(lk, "up", 0, COLS)]
        self.assertFalse(any(n.startswith(("pc_beard", "pc_eyet")) for n in up))     # arkadan yüz görünmez
        # sakal saç rengiyle boyanır
        col = dict(player_layers(dict(lk, hair_c=4), "down", 0, COLS))["pc_beard_full_down"]
        self.assertEqual(col, HAIR_COLORS[4])

    def test_pose(self):
        lk = dict(DEFAULT_LOOK)
        self.assertEqual(pose_offset(lk, 1.3, False), (0.0, 0.0))
        ys = {pose_offset(dict(lk, pose="relaxed"), t / 10.0, False)[1] for t in range(40)}
        self.assertTrue(len(ys) > 1)
        xs = {pose_offset(dict(lk, pose="lively"), t / 10.0, False)[0] for t in range(40)}
        self.assertTrue(len(xs) > 1)
        self.assertEqual(pose_offset(dict(lk, pose="lively"), 0.7, True), (0.0, 0.0))     # yürürken yok

    def test_voice_files(self):
        for v in VOICES:
            for n in range(VOICE_CLIPS):
                self.assertTrue(os.path.exists(os.path.join(ROOT, "assets", "sounds",
                                                            voice_clip({"voice": v}, n) + ".wav")))

    def test_style_packs_have_new_layers(self):
        for pk in ("gercekci", "retro", "cizgi"):
            for n in ("pc_beard_full_down", "pc_eyet_happy_left", "pc_legs_up_2", "pc_hair_braid_right",
                      "icon_explorer_compass"):
                self.assertTrue(os.path.exists(os.path.join(ROOT, "assets", "packs", pk, n + ".png")), (pk, n))


class Traits(unittest.TestCase):
    def setUp(self):
        self.g = Game(seed=77, mode="infinite")

    def test_damage(self):
        g = self.g
        g.look["trait"] = "apple"
        base = g._weapon_damage()[0]
        g.look["trait"] = "sword"
        self.assertAlmostEqual(g._weapon_damage()[0], base * 1.08)

    def test_hunger_slower(self):
        g = self.g
        res = {}
        for tr in ("sword", "apple"):
            g.look["trait"] = tr
            g.player.hunger = 80.0
            g.update(1.0)
            res[tr] = 80.0 - g.player.hunger
        self.assertGreater(res["sword"], 0)
        self.assertAlmostEqual(res["apple"], res["sword"] * 0.9, places=3)

    def test_food(self):
        g = self.g
        out = {}
        for tr in ("sword", "bread"):
            g.look["trait"] = tr
            g.player.hunger = 20.0
            g.inventory.add("bread", 1)
            g.hotbar_index = next(i for i, s in enumerate(g.inventory.slots) if s and s[0] == "bread")
            g.eat(g.hotbar_index)
            out[tr] = g.player.hunger - 20.0
        self.assertAlmostEqual(out["bread"], out["sword"] * 1.15, places=3)

    def test_explorer_reveals_more(self):
        g = self.g
        g.look["trait"] = "sword"
        g.world.explored.clear()
        g._explore_last = None
        g.explore_bonus()
        self.assertEqual(len(g.world.explored), 0)
        g.look["trait"] = "compass"
        g.explore_bonus()
        self.assertEqual(len(g.world.explored), 7 * 7)

    def test_trait_table(self):
        self.assertEqual(len(TRAITS), 25)                         # 5 eski + 20 yeni (1.0.0.4.2)


class StartItem(unittest.TestCase):
    def test_once_per_world(self):
        g = Game(seed=78, mode="infinite")
        g.look["start_item"] = "dry_bread"
        n0 = g.inventory.count("dry_bread")
        self.assertTrue(g.give_start_item())
        self.assertEqual(g.inventory.count("dry_bread"), n0 + 3)
        g.look["start_item"] = "start_torches"
        self.assertFalse(g.give_start_item())                     # ikinci kez verilmez
        g2 = Game.from_save(json.loads(json.dumps(g.to_save())))
        self.assertTrue(g2.start_item_given)                       # kayıtta saklanır
        self.assertFalse(g2.give_start_item())
        self.assertEqual(g2.look["start_item"], "start_torches")

    def test_all_start_items_exist(self):
        from game.v1042.persona import START
        self.assertEqual([s[0] for s in START], [i for i, _n in START_ITEMS])
        for s in START:
            self.assertTrue(s[4] or s[0] == "start_seeds", s[0])
            for iid, _n in s[4]:
                self.assertIn(iid, ITEMS)

    def test_compass(self):
        g = Game(seed=79, mode="infinite")
        g.inventory.add("explorer_compass", 1)
        g.hotbar_index = next(i for i, s in enumerate(g.inventory.slots) if s and s[0] == "explorer_compass")
        g.player.x += 32 * 20                                     # 20 karo doğuya git
        g.use_selected()
        self.assertIn("batı", g.messages[-1][0])
        self.assertIn("20 karo", g.messages[-1][0])
        self.assertIn("kuzey", compass_text(0, 5))

    def test_random_look_respects_locks(self):
        g = Game(seed=80, mode="infinite")
        for _ in range(30):
            lk = g.random_look()
            for k in ("hair", "shirt", "hat", "acc"):
                self.assertTrue(g.cosmetic_unlocked(lk[k]), (k, lk[k]))
            self.assertIn(lk["beard"], BEARDS)


if __name__ == "__main__":
    unittest.main()
