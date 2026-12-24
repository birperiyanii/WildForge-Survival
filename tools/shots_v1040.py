"""1.0.0.4 ekran görüntüleri. Kullanım: xvfb-run -s "-screen 0 1560x720x24" python tools/shots_v1040.py
WF_ONLY=menu,yeni,hud ... ; WF_PACK=klasik|yenitarz. Çıktı shots_v1040/ (WF_SHOT_OUT ile değişir)."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
os.environ.setdefault("WF_SHOT_OUT", os.path.join(ROOT, "shots_v1040"))
import shots_v1038 as S  # noqa: E402
from kivy.core.window import Window  # noqa: E402
from kivy.uix.modalview import ModalView  # noqa: E402

main = S.main
ONLY = set(filter(None, os.environ.get("WF_ONLY", "").split(",")))
SC = {}


def scene(name):
    def d(f):
        SC[name] = f
        return f
    return d


class Shots(S.V1038Shots):
    def close_all(self):
        for w in list(Window.children):
            if isinstance(w, ModalView):
                w.dismiss()

    def world(self, mode="infinite", seed=12345, **opts):
        g = main.Game(seed=seed, name="Ekran", mode=mode, options=opts or None)
        self.game_screen.start(g, None)
        self.sm.current = "game"
        g.messages.clear()
        g.tutorial.step = 99
        g.time = 0.45
        return g

    def scenario(self):
        for n, f in SC.items():
            if not ONLY or n in ONLY:
                yield from f(self)


@scene("menu")
def _menu(s):
    yield ("menu", lambda: s.goto("menu"), 1.0)
    yield ("gecmis", lambda: s.sm.get_screen("menu")._history(), 1.2)
    yield (None, s.close_all, 0.5)


@scene("yeni")
def _new(s):
    yield ("yeni_dunya", lambda: s.sm.get_screen("menu")._new_world(), 1.0)
    yield ("yd_normal", lambda: s.sm.get_screen("enter")._pick("normal"), 0.6)


@scene("hud")
def _hud(s):
    yield ("hud_kos", lambda: s.world("normal"), 3.0)
    yield ("kosu_acik", lambda: s.game_screen.toggle_run(True), 0.6)


def find(g, tiles, near, need=9, r=400):
    """near türüne değen, çevresinde en çok `tiles` olan karo (kıyı aramak için)."""
    w, best = g.world, None
    px, py = int(g.player.x // 32), int(g.player.y // 32)
    for rad in range(0, r, 3):
        for a in range(-rad, rad + 1, 3):
            for tx, ty in ((px + a, py + rad), (px + a, py - rad), (px + rad, py + a), (px - rad, py + a)):
                if w.tile_at(tx, ty) in near:
                    n = sum(w.tile_at(tx + i, ty + j) in tiles for i in range(-6, 7, 2) for j in range(-4, 5, 2))
                    if n >= need:
                        return tx, ty
    return best


def go(s, g, at):
    g.player.x, g.player.y = at[0] * 32 + 16, at[1] * 32 + 16
    s.game_screen.view._cam_f = None


@scene("dalga")
def _waves(s):
    from game.biomes import DEEP, WATER, SAND, GRASS
    st = {}

    def a():
        g = st["g"] = s.world("creative")
        go(s, g, find(g, (WATER, DEEP), (SAND,), 14))

    def freeze(v):
        def f():
            st["g"].play_time = v
        return f
    yield ("dalga_1", a, 5.0)
    yield ("dalga_2", freeze(101.2), 0.1)
    yield ("dalga_3", freeze(102.4), 0.1)
    yield ("gol_kiyisi", lambda: go(s, st["g"], find(st["g"], (WATER, DEEP), (GRASS,), 12)), 4.0)


def pond(g, tile, cx, cy, rx=5, ry=3):
    w = g.world
    for i in range(-rx, rx + 1):
        for j in range(-ry, ry + 1):
            ob = w.obj_at(cx + i, cy + j)
            if ob:
                w.remove_object(ob)
            if (i / (rx + 0.3)) ** 2 + (j / (ry + 0.3)) ** 2 < 1:
                w.set_tile(cx + i, cy + j, tile)


@scene("lav")
def _lava(s):
    from game.biomes import LAVA

    def a():
        g = s.world("creative")
        pond(g, LAVA, int(g.player.x // 32) - 7, int(g.player.y // 32), 5, 4)
    yield ("lav_1", a, 5.0)


@scene("sivi")
def _liq(s):
    from game import biomes as B

    def a():
        g = s.world("creative")
        x, y = int(g.player.x // 32), int(g.player.y // 32)
        for i, t in enumerate((B.MARSH, B.POISON, B.MANA_POOL)):
            pond(g, t, x - 9 + i * 7, y + 4, 2, 2)
        for i, t in enumerate((B.ENERGY_POOL, B.SATIETY_POOL, B.SHADOW_POOL)):
            pond(g, t, x - 9 + i * 7, y - 2, 2, 2)
        s.game_screen.view.quality = "high"

    def b():
        g = s.world("creative")
        x, y = int(g.player.x // 32), int(g.player.y // 32)
        pond(g, B.SHADOW_POOL, x - 5, y + 1, 3, 3)
        pond(g, B.GAS_FLOOR, x + 5, y + 1, 3, 2)
    yield ("sivi_1", a, 5.0)
    yield ("sivi_2", lambda: None, 1.7)
    yield ("golge_gaz", b, 5.0)


@scene("biyom")
def _biome(s):
    st = {}

    def a():
        g = st["g"] = s.world("creative")
        g.creative_set_tool("biome", biome="tundra")
        s.game_screen._creative_bar_sync()
        x, y = int(g.player.x // 32), int(g.player.y // 32)
        v = s.game_screen.view
        v._bio = {"uid": -1, "start": (x - 6, y - 2), "cur": (x + 5, y + 3), "moved": True,
                  "wpos": ((x + 5.5) * 32, (y + 3.5) * 32)}

    def b():
        from game.v1040 import biome_area as A
        v = s.game_screen.view
        q, v._bio = v._bio, None
        A.apply(st["g"], q["start"], q["cur"])
    yield ("biyom_secim", a, 3.0)
    yield ("biyom_sonuc", b, 1.5)


@scene("magara")
def _cave(s):
    st = {}

    def a(d):
        def f():
            g = st["g"] = s.world("creative")
            g.change_depth(d, 0, 0)
            from game.v1039.ground import terrain_of
            from game.world import BLOCKING_TILES
            t, w, best = terrain_of(g.world), g.world, (0, 0, 0)
            for x in range(-60, 61, 4):
                for y in range(-60, 61, 4):
                    if w.tile_at(x, y) in BLOCKING_TILES:
                        continue
                    c = [(i, j) for i in range(-8, 9, 2) for j in range(-5, 6, 2)
                         if w.tile_at(x + i, y + j) not in BLOCKING_TILES]
                    n = len(c) * 0.3 + len({t.h(x + i, y + j) for i, j in c}) * 12
                    if n > best[0]:
                        best = (n, x, y)
            go(s, g, best[1:])
            g.darkness = lambda: 0.0
        return f
    yield ("mag1", a(1), 12.0)
    yield ("mag5", a(5), 12.0)


if __name__ == "__main__":
    Shots().run()
