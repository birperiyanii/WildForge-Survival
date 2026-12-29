"""1.0.0.4.3 ekran görüntüleri. Kullanım: xvfb-run -s "-screen 0 1560x720x24" python tools/shots_v1043.py (WF_ONLY=buyu,...)"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
os.environ.setdefault("WF_SHOT_OUT", os.path.join(ROOT, "shots_v1043"))
import shots_v1040 as T  # noqa: E402

T.SC.clear()
scene = T.scene


def give(g, *rows):
    for r in rows:
        i, n = r if isinstance(r, tuple) else (r, 1)
        g.inventory.add(i, n)


def clear(g, r=6, tile=None):
    """Oyuncunun çevresini boşaltır."""
    w, px, py = g.world, int(g.player.x // 32), int(g.player.y // 32)
    for y in range(py - r, py + r + 1):
        for x in range(px - r, px + r + 1):
            o = w.objects.get(w.tile_obj.get((x, y)))
            if o:
                w.remove_object(o)
            if tile is not None:
                w.set_tile(x, y, tile)


@scene("dunya")
def _edit(s):
    def edit():
        import main
        from ui.panels6 import WorldEditPanel
        wid = s.store.new_id("Yeşil Vadi")
        s.store.save(wid, main.Game(seed=4242, name="Yeşil Vadi").to_save())
        w = next(w for w in s.store.list() if w["id"] == wid)
        s.ep = WorldEditPanel(s, w, lambda *a: None)
        s.ep.open()
    yield (None, lambda: s.world("infinite", seed=12345), 1.0)
    yield ("dunya_kapali", edit, 1.2)
    yield (None, lambda: s.ep.cheat_btns[True].dispatch("on_release"), 0.5)
    yield ("dunya_acik", lambda: s.ep.cat_btns["rules"].dispatch("on_release"), 0.8)
    yield ("dunya_hile", lambda: s.ep.cat_btns["cheats"].dispatch("on_release"), 0.8)
    yield (None, s.close_all, 0.5)


@scene("duzen")
def _lay(s):                                    # fovscene
    yield (None, lambda: s.world("infinite", seed=12345), 1.5)
    yield (None, lambda: s.set_setting("fov", 3.0), 5.0)
    yield ("fov3", lambda: None, 0.5)
    yield (None, lambda: s.set_setting("fov", 1.0), 1.0)
    yield ("duzen_boss", lambda: s.game_screen.edit_layout(), 1.0)


@scene("vagon")
def _vagon(s):
    def a():
        from game import biomes as B
        g = s.world("infinite", seed=12345)
        w, p = g.world, g.player
        tx, ty = int(p.x // 32) - 3, int(p.y // 32)
        for y in range(ty - 3, ty + 4):
            for x in range(tx - 3, tx + 12):
                o = w.obj_at(x, y)
                if o:
                    w.remove_object(o)
        for i in range(9):
            w.set_tile(tx + i, ty, B.GRASS)
            w.place("rail", tx + i, ty)
        for i in range(2):
            v = w.place("cargo_wagon", tx + i, ty)
            v["data"]["items"][:3] = [["iron_ore", 20], ["stone", 64], ["coal", 30]]
        c = w.place("minecart", tx + 2, ty)
        c["data"]["items"][:2] = [["iron_ore", 40], ["amethyst", 5]]
        g.start_ride(c)
        for i in range(14):
            g._update_ride(0.05, 1, 0)
    yield (None, a, 2.0)
    yield ("vagon_binis", lambda: None, 0.3)
    yield ("vagon_pencere", lambda: s.game_screen._open_bag(), 1.2)


@scene("cikis")
def _cikis(s):
    def a():
        from game.v1043 import travel43 as T
        g = s.world("infinite", seed=12345)
        pts = T.portals_in(g.surface, 0, -200, -200, 200, 200)
        g.change_depth(1, *pts[0])
        q = pts[4]
        g.player.x, g.player.y = (q[0] + 1.5) * 32, (q[1] + .5) * 32
        g.world.ensure_chunks(g.player.x, g.player.y, 2, 3, 99)
        T.link_exits(g, 9)
        g._scan_markers()
    yield (None, a, 2.0)
    yield ("cikis", lambda: None, 0.3)


@scene("can")
def _hp(s):
    st = {}

    def a():
        from game.entities import Animal
        g = st["g"] = s.world("infinite", seed=12345)
        clear(g)
        p = g.player
        for i, (k, dx, dy, h) in enumerate((("wolf", -150, 30, .8), ("bear", 140, 60, .55), ("cave_spider", -70, -90, 1.0),
                                            ("jaguar", 60, -80, .3), ("rabbit", 10, 90, 1.0), ("crocodile", -210, -70, .65))):
            an = Animal(k, p.x + dx, p.y + dy, __import__("random").Random(1))
            an.hp = an.spec["hp"] * h
            an.angry = 5.0 if k == "bear" else 0.0
            g.animals.animals.append(an)
        g.update = lambda *a, **k: None
        g.__dict__["msgs"] = []

    def boss(bid, dx):
        def f():
            from game.bosses import Boss
            g = st["g"]
            g.animals.animals[:] = []
            b = Boss(bid, g.player.x + dx, g.player.y + 30)
            b.hp = b.max_hp * 0.68
            g.bosses[:] = [b]
        return f
    yield ("can-canlilar", a, 1.5)
    for b in ("stone_golem", "spider_queen", "ember_wyrm", "element_warden"):
        yield ("can-" + b, boss(b, 130), 0.8)


@scene("buyu")
def _ench(s):
    st = {}

    def a():
        g = st["g"] = s.world("infinite", seed=12345)
        g.inventory.slots = [None] * g.inventory.size
        give(g, "iron_sword", "diamond_halberd", "gold_pickaxe", "emerald_bow", "amethyst_boots", "star_heavy_sword", "copper_shovel",
             ("refined_crystal", 14), "fishing_rod", "iron_chest", "gold_helmet")
        p = g.player
        tx, ty = int(p.x // 32) + 1, int(p.y // 32)
        clear(g)
        g.world.place("arcane_desk", tx, ty)
        g.mxp = {"lv": 23, "xp": 30.0}
        g.enchant(("inv", 0), "keen_edge")
        g.enchant(("inv", 0), "keen_edge")
        g.enchant(("inv", 0), "half_moon")
        g.mxp = {"lv": 23, "xp": 40.0}

    def b():
        from ui.v1043_ench import EnchantPanel
        EnchantPanel(s.game_screen).open()

    def c():
        from ui.craftpanel import CraftPanel
        CraftPanel(s.game_screen, "arcane_desk").open()
    yield ("buyu_hud", a, 3.0)
    yield ("buyu_masa", c, 1.2)
    yield (None, s.close_all, 0.5)
    yield ("buyu_pencere", b, 1.2)
    yield (None, s.close_all, 0.5)


if __name__ == "__main__":
    T.Shots().run()
