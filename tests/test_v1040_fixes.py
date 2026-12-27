"""1.0.0.4: kullanıcının 1.0.0.3.9'da bulduğu 5 hata (2026-12-24 22:47)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from game.config import TILE  # noqa: E402
from game.game_state import Game  # noqa: E402
from game.v1040 import feedback as F  # noqa: E402


def flat(g, r=4):
    p = g.player
    x, y = int(p.x // TILE), int(p.y // TILE)
    for i in range(-r, r + 1):
        for j in range(-r, r + 1):
            o = g.world.obj_at(x + i, y + j)
            if o:
                g.world.remove_object(o)
            g.terrain().over[(x + i, y + j)] = 0
    p.x, p.y = (x + 0.5) * TILE, (y + 0.5) * TILE
    p.dir, p.facing = "right", (1, 0)
    return x, y


def hold(g, it, n=1):
    g.inventory.slots[0] = [it, n, 100] if it in ("shovel", "pickaxe") else [it, n]
    g.hotbar_index = 0


class Fixes(unittest.TestCase):
    def test_dig_target_shown(self):
        g = Game(seed=5)
        x, y = flat(g)
        hold(g, "shovel")
        self.assertEqual(F.dig_target(g), (x + 1, y, "dig", 0))
        g.terrain().over[(x + 1, y)] = -2
        self.assertEqual(F.dig_target(g)[2], "no")
        hold(g, "pickaxe")
        self.assertEqual(F.dig_target(g)[2:], ("dig", -2))
        hold(g, "dirt", 3)
        self.assertEqual(F.dig_target(g)[2], "raise")
        g.inventory.slots[0] = None
        self.assertIsNone(F.dig_target(g))

    def test_dig_target_is_where_it_digs(self):
        g = Game(seed=5)
        flat(g)
        hold(g, "shovel")
        q = F.dig_target(g)
        for _ in range(4):
            g.player.action_cd = 0
            g.interact()
            if g.terrain().h(q[0], q[1]) == -1:
                break
        self.assertEqual(g.terrain().h(q[0], q[1]), -1)

    def test_step_feel(self):
        g = Game(seed=5)
        x, y = flat(g)
        g.terrain().over[(x + 1, y)] = -1
        p = g.player
        for _ in range(30):
            g._move_player(1 / 30.0, 1, 0)
            if int(p.x // TILE) == x + 1:
                break
        self.assertEqual(p.step40[0], -1)
        self.assertIn("step_down", g.sounds)
        x0 = p.x
        g._move_player(1 / 30.0, 0.0, -0.0001)
        p.step40 = [1, F.STEP_T]
        g._move_player(1 / 30.0, -1, 0)
        slow = abs(p.x - x0)
        for _ in range(20):
            g._move_player(1 / 30.0, 0, 0)
        self.assertIsNone(p.step40)
        x0 = p.x
        g._move_player(1 / 30.0, 1, 0)
        self.assertLess(slow, abs(p.x - x0) * 0.75)

    def test_fall_and_climb_back_with_anything_in_hand(self):
        for mode in ("infinite", "creative"):
            for it in ("shovel", "pickaxe", "ladder", "support_beam", "torch", "berry", None):
                g = Game(seed=5, mode=mode)
                x, y = flat(g)
                g.terrain().over[(x + 1, y)] = -4
                hold(g, "pickaxe")
                g.interact()
                self.assertEqual(g.depth, 1)
                if it:
                    hold(g, it, 2)
                else:
                    g.inventory.slots[0] = None
                g.play_time += 2
                g.player.action_cd = 0
                self.assertEqual(g.find_target_object()["kind"], "cave_up")
                self.assertEqual(g.context_action(), "interact")
                g.interact()
                self.assertEqual(g.depth, 0, (mode, it))
                p = g.player                                # yüzeyde serbestçe yürüyebilir
                x0 = p.x
                for _ in range(20):
                    g._move_player(1 / 30.0, -1, 0)
                self.assertLess(p.x, x0 - 20)

    def test_rope_glows_after_reload(self):
        g = Game(seed=5)
        x, y = flat(g)
        g.terrain().over[(x + 1, y)] = -4
        hold(g, "pickaxe")
        g.interact()
        o = g.world.obj_at(x + 1, y)
        self.assertIn(o["id"], g.world.glows)
        g2 = Game.from_save(g.to_save())
        self.assertIn(o["id"], g2.world.glows)

    def test_creative_layer_teleport(self):
        g = Game(seed=5, mode="creative")
        for d in (1, 3, 5, 2, 0):
            self.assertTrue(g.reality_teleport(40, -25, layer=d))
            self.assertEqual(g.depth, d)
            self.assertFalse(g.world.collides(g.player.x, g.player.y, g.player.radius))
            g.update(0.05)
        s = Game(seed=5)
        self.assertFalse(s.reality_teleport(4, 4, layer=2))
        self.assertEqual(s.depth, 0)

    def test_every_blocking_thing_has_a_drawing(self):
        root = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")
        from game.nature import NATURE
        special = {"cave_entrance", "s42_block"}      # s42_block: geniş bir parçanın yan karosu, resmi parçanın kendisi
        base = set(os.listdir(os.path.join(root, "sprites")))
        for pk in ("sprites", os.path.join("packs", "yenitarz")):
            names = set(os.listdir(os.path.join(root, pk)))
            for k, v in NATURE.items():
                if v.get("block") and k not in special:
                    self.assertTrue(any(n.startswith(k) for n in names | base), (pk, k))
            for i in range(3):
                self.assertIn("rubble_pile_%d.png" % i, names)

    def _dig_once(self, g, tile, mode_full=False):
        x, y = flat(g)
        for i in range(len(g.inventory.slots)):
            g.inventory.slots[i] = ["berry", 99] if mode_full else None
        hold(g, "shovel")
        g.world.set_tile(x + 1, y, tile)
        n = len(g.world.drops)
        for _ in range(8):
            g.player.action_cd = 0
            g.interact()
            if g.terrain().h(x + 1, y) == -1:
                break
        return [d["item"] for d in g.world.drops[n:]]

    def test_dug_material_goes_to_bag(self):
        from game import biomes as B
        for mode in ("infinite", "normal", "creative"):
            for t, it in ((B.GRASS, "dirt"), (B.SAND, "sand"), (B.MUD, "clay"), (B.ASH, "ash"), (B.MOSS, "moss"),
                          (B.ROCKY, "gravel")):
                g = Game(seed=5, mode=mode)
                self.assertEqual(self._dig_once(g, t), [])
                self.assertEqual(g.inventory.count(it), 1, (mode, it))
                self.assertEqual(g.pickup40[-1][0], it)

    def test_full_bag_drops_with_warning(self):
        from game import biomes as B
        g = Game(seed=5)
        self.assertEqual(self._dig_once(g, B.SAND, True), ["sand"])
        self.assertTrue(any("Çanta dolu" in m[0] for m in g.messages))

    def test_placed_material_comes_back(self):
        g = Game(seed=5)
        x, y = flat(g)
        for i in range(len(g.inventory.slots)):
            g.inventory.slots[i] = None
        hold(g, "sand", 1)
        g.interact()
        self.assertEqual(g.terrain().h(x + 1, y), 1)
        hold(g, "shovel")
        for _ in range(8):
            g.player.action_cd = 0
            g.interact()
            if g.terrain().h(x + 1, y) == 0:
                break
        self.assertEqual(g.inventory.count("sand"), 1)
        self.assertEqual(g.inventory.count("dirt"), 0)

    def test_wall_and_floor_stone_go_to_bag(self):
        g = Game(seed=5)
        x, y = flat(g)
        g.terrain().over[(x + 1, y)] = -4
        for i in range(len(g.inventory.slots)):
            g.inventory.slots[i] = None
        hold(g, "pickaxe")
        g.interact()
        self.assertEqual((g.depth, g.inventory.count("stone")), (1, 2))
        from game.biomes import CAVE_WALL
        tx, ty = g.front_tile()
        o = g.world.obj_at(tx, ty)
        if o:
            g.world.remove_object(o)
        g.world.set_tile(tx, ty, CAVE_WALL)
        for _ in range(12):
            g.dig_wall(tx, ty)
            if g.world.tile_at(tx, ty) != CAVE_WALL:
                break
        self.assertEqual(g.inventory.count("stone"), 3)
        self.assertEqual(g.world.drops, [])

    # ---- ekipmandaki alet = eldeki alet
    def _hits(self, g, x, y, tool, how, put, done, n=30):
        from game.v1038_kit import KIT_INDEX
        for i in (-1, 0, 1, 2):
            for j in (-1, 0, 1):
                o = g.world.obj_at(x + i, y + j)
                if o:
                    g.world.remove_object(o)
        g.world.set_tile(x + 1, y, 23 if g.depth else 3)
        g.terrain().over[(x + 1, y)] = 0
        g._wall_hp.clear()
        g.__dict__.pop("_broke40", None)                     # her deneme yeni bir basış
        for i in range(len(g.inventory.slots)):
            g.inventory.slots[i] = None
        for i in range(len(g.kit.slots)):
            g.kit.slots[i] = None
        it = [{"pickaxe": "steel_pickaxe"}.get(tool, tool), 1, 9999]
        if how == "hand":
            g.inventory.slots[0] = it
        else:
            g.kit.slots[KIT_INDEX[tool]] = it
        g.hotbar_index = 0
        put(x + 1, y)
        for k in range(n):
            g.player.action_cd = 0
            g.health.stamina = 100
            g.player.health = 100
            g.interact()
            if done(x + 1, y):
                return k + 1
        return 0

    def test_equipped_tool_breaks_everything_a_held_one_does(self):
        from game import biomes as B
        from game.nature import NATURE
        from game.underground_play import SURFACE_ROCK
        for depth in (0, 2):
            g = Game(seed=5)
            if depth:
                g._enter_layer(depth, g.player.x, g.player.y)
            g.animals.animals = []
            x, y = flat(g)
            w = g.world
            for t in (B.CAVE_WALLS if depth else SURFACE_ROCK):
                r = [self._hits(g, x, y, "pickaxe", h, lambda a, b: w.set_tile(a, b, t),
                                lambda a, b: w.tile_at(a, b) != t) for h in ("hand", "kit")]
                self.assertTrue(r[0] and r[0] == r[1], (depth, t, r))

            def pit(a, b):
                g.terrain().over[(a, b)] = lv
            lv = min(-2, g.terrain().natural(x + 1, y) - 1)
            r = [self._hits(g, x, y, "pickaxe", h, pit, lambda a, b: g.terrain().h(a, b) == lv - 1) for h in ("hand", "kit")]
            self.assertTrue(r[0] and r[0] == r[1], ("taş katman", depth, r))
            if depth:
                continue
            kinds = [k for k, v in NATURE.items() if v["type"] in ("tree", "log", "cactus", "rock", "ore")] + ["stump"]
            for k in kinds:
                tool = "axe" if k == "stump" or NATURE[k]["type"] in ("tree", "log", "cactus") else "pickaxe"
                r = [self._hits(g, x, y, tool, h, lambda a, b: w.place(k, a, b),
                                lambda a, b: (w.obj_at(a, b) or {}).get("kind") != k) for h in ("hand", "kit")]
                self.assertTrue(r[0] and r[0] == r[1], (k, tool, r))

    def test_equipped_shovel_does_not_dig_plain_ground(self):
        g = Game(seed=5)
        x, y = flat(g)
        g.animals.animals = []
        self.assertEqual(self._hits(g, x, y, "shovel", "kit", lambda a, b: None,
                                    lambda a, b: g.terrain().h(a, b) != 0, 6), 0)

    def test_holding_after_wall_breaks_does_not_dig_through(self):
        """Basılı tutulan düğme duvarı kırınca altındaki doğal çukuru kazıp oyuncuyu alt kata düşürmez."""
        from game.biomes import CAVE_WALL
        g = Game(seed=5)
        g.get_layer(1)
        self.assertTrue(g.change_depth(1, int(g.player.x // TILE), int(g.player.y // TILE)))
        x, y = flat(g)
        g.animals.animals = []
        hold(g, "pickaxe")
        g.world.set_tile(x + 1, y, CAVE_WALL)
        g.terrain().over[(x + 1, y)] = -3
        for _ in range(40):
            g.play_time += 0.25
            g.player.action_cd = 0
            g.interact()
        self.assertNotEqual(g.world.tile_at(x + 1, y), CAVE_WALL)
        self.assertEqual((g.depth, g.terrain().h(x + 1, y)), (1, -3))
        g.play_time += 1.0                                   # bırakıp yeniden basınca kazılır
        for _ in range(12):
            g.play_time += 0.25
            g.player.action_cd = 0
            if g.depth == 1:
                g.interact()
        self.assertTrue(g.depth == 2 or g.terrain().h(x + 1, y) < -3)

    def test_every_buff_has_a_name_on_screen(self):
        from game.combat import BUFF_NAMES, buff_name
        from game.equipment import POTIONS
        from game.items import ITEMS
        for d in list(POTIONS.values()) + list(ITEMS.values()):
            if d.get("buff"):
                k = d["buff"][0]
                self.assertNotIn("_", buff_name(k))
                self.assertNotEqual(buff_name(k), "Etki", k)
        self.assertTrue(BUFF_NAMES)

    def test_powder_and_villages_do_not_loop(self):
        from game.world import World
        w = World(1, only_biome="snowy_forest") if "only_biome" in World.__init__.__code__.co_varnames else World(1)
        for i in range(0, 400, 16):
            w.gen_tile(i, -i)


if __name__ == "__main__":
    unittest.main()


# ---------------------------------------------------------------- arayüz paketinde bulunan 23 hata
def test_ui_texts_have_no_double_percent_or_missing_glyph():
    """Biçimlenmeyen yazıda "%%25" kalmaz; yazı tipinde olmayan ✓ işareti boş kutu olarak görünmez."""
    import pathlib
    import re
    root = pathlib.Path(__file__).resolve().parent.parent
    bad = []
    for p in list((root / "ui").glob("*.py")) + [root / "main.py"]:
        for i, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            if "text=\"✓" in line or ".text = \"✓" in line:
                bad.append((p.name, i))
            if re.search(r'note\("[^"]*%%[^"]*"\)', line):
                bad.append((p.name, i))
    assert not bad, bad


def test_creative_plants_have_turkish_names():
    from game.creative import nature_name
    assert nature_name("tree") == "Ağaç" and nature_name("oak").startswith("Meşe")


def test_about_names_the_icon_authors():
    import pathlib
    t = (pathlib.Path(__file__).resolve().parent.parent / "ui" / "frontend.py").read_text(encoding="utf-8")
    for n in ("Crusenho", "CC BY 4.0", "Omar Ibrahem", "Franuka", "Snoblin", "Spaceyyy"):
        assert n in t


def test_recipe_rows_survive_refresh():
    """Tarif satırları liste değişmedikçe yeniden kurulmaz: basılan satırın dokunuşu boşa gitmez."""
    import pathlib
    t = (pathlib.Path(__file__).resolve().parent.parent / "ui" / "craftui.py").read_text(encoding="utf-8")
    body = t[t.index("    def refresh(self):"):t.index("    def select(self, rid):")]
    assert body.index("== getattr(self, \"_sig\"") < body.index("self.list.clear_widgets()")


def test_every_glowing_kind_gives_a_light():
    """Karanlıkta ışıklı her nesnenin ışığı çizilebilir: Işınlanma İstasyonu oyunu donduruyordu."""
    import game.world as W
    from game.game_state import Game
    g = Game(seed=5)
    w = g.world
    tx, ty = int(g.player.x // 32), int(g.player.y // 32)
    for i, k in enumerate(sorted(W.GLOW_KINDS)):
        if w.obj_at(tx + 3, ty):
            w.remove_object(w.obj_at(tx + 3, ty))
        o = w.place(k, tx + 3, ty)
        w.glows.add(o["id"])
        assert all(r[2] > 0 for r in w.light_sources()), k
        list(w.light_sources())
