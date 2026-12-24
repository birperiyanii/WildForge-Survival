"""1.0.0.3.9 cihaz notu düzeltmeleri."""
import unittest
import importlib.util as _ilu
HAS_KIVY = _ilu.find_spec("kivy") is not None     # CI'nin test işinde Kivy yok

from game.game_state import Game
from game import biomes as B
from game.config import TILE


class Fixes(unittest.TestCase):
    def test_mixed_liquid_swimmable_and_escape(self):
        g = Game(seed=3)
        w = g.world
        p = g.player
        tx, ty = int(p.x // TILE), int(p.y // TILE)
        for dx in range(-3, 4):
            for dy in range(-3, 4):
                o = w.obj_at(tx + dx, ty + dy)
                if o:
                    w.remove_object(o) if hasattr(w, "remove_object") else None
                w.set_tile(tx + dx, ty + dy, B.ICE)
        w.set_tile(tx, ty, 42)                 # Mor-Pembe karışım
        w.set_tile(tx + 1, ty, B.MANA_POOL)
        self.assertFalse(g.player_collides(p.x, p.y, p.radius))
        x0 = p.x
        for _ in range(30):
            g._move_player(0.1, 1.0, 0.0)
        self.assertGreater(p.x, x0 + 20)

    def test_escape_when_stuck_in_block(self):
        g = Game(seed=3)
        w = g.world
        p = g.player
        tx, ty = int(p.x // TILE), int(p.y // TILE)
        w.set_tile(tx, ty, B.MOUNTAIN if hasattr(B, "MOUNTAIN") else 9)
        for dx in (1, 2, 3):
            w.set_tile(tx + dx, ty, B.GRASS)
            o = w.obj_at(tx + dx, ty)
            if o and hasattr(w, "remove_object"):
                w.remove_object(o)
        x0 = p.x
        for _ in range(30):
            g._move_player(0.1, 1.0, 0.0)
        self.assertGreater(p.x, x0 + 10)

    def test_light_slot(self):
        from game import v1038_kit as K
        self.assertIn("light", K.KIT_KEYS)
        self.assertNotIn("ammo3", K.KIT_KEYS)
        self.assertTrue(K.accepts("light", "torch"))
        self.assertTrue(K.accepts("light", "miner_lantern"))
        self.assertFalse(K.accepts("light", "arrow"))
        g = Game(seed=3)
        g.inventory.slots[g.hotbar_index] = None
        base = g.player_light()
        g.kit.slots[K.KIT_INDEX["light"]] = ["torch", 1, 5]
        self.assertGreaterEqual(g.player_light(), 175)
        self.assertGreater(g.player_light(), base)
        g.darkness = lambda: 1.0
        for _ in range(12):
            g._burn_light(0.6)
        self.assertIsNone(g.kit.slots[K.KIT_INDEX["light"]])

    def test_old_save_ammo_moves(self):
        from game import v1038_kit as K
        g = Game(seed=3)
        data = [None] * 18
        data[17] = ["arrow", 12]
        g._kit_init(data)
        self.assertIsNone(g.kit.slots[K.KIT_INDEX["light"]])
        self.assertEqual(g.kit.slots[K.KIT_INDEX["ammo1"]], ["arrow", 12])

    @unittest.skipUnless(HAS_KIVY, "Kivy yok")
    def test_bare_bush_hint(self):
        import ui.hud_v1035 as H
        self.assertEqual(H.tool_hint("bush", {}), "Elle toplanır")

    def test_creative_fill_water_removes_tree(self):
        g = Game(seed=3, mode="creative")
        w = g.world
        p = g.player
        tx, ty = int(p.x // TILE) + 4, int(p.y // TILE)
        o = w.obj_at(tx, ty)
        if o:
            w.remove_object(o)
        w.set_tile(tx, ty, B.GRASS)
        w.place("tree", tx, ty)
        self.assertIsNotNone(w.obj_at(tx, ty))
        st = g._cr()
        st.update({"tool": "fill", "paint": B.WATER, "radius": 0})
        g.creative_apply(tx, ty)
        self.assertEqual(w.tile_at(tx, ty), B.WATER)
        self.assertIsNone(w.obj_at(tx, ty))
        g.creative_undo()
        self.assertNotEqual(w.tile_at(tx, ty), B.WATER)
        self.assertIsNotNone(w.obj_at(tx, ty))


if __name__ == "__main__":
    unittest.main()


def test_creative_clear_all_refreshes_inventory():
    from game.game_state import Game
    g = Game(seed=3)
    g.rules["creative"] = True
    g.inventory.add("stone", 5)
    g.inventory.add("wood", 3)
    v = g.inventory.version
    assert g.creative_clear_inventory() == 2
    assert not any(g.inventory.slots)
    assert g.inventory.version > v
