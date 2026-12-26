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
    def top(self):
        return next(w for w in Window.children if isinstance(w, ModalView))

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


@scene("dusus")
def _fall(s):
    st = {}

    def a(mode):
        def f():
            g = st["g"] = s.world(mode)
            p = g.player
            for i in range(len(g.inventory.slots)):
                g.inventory.slots[i] = None
            g.inventory.slots[0] = ["pickaxe", 1, 100]
            g.hotbar_index = 0
            p.facing, p.dir = (1, 0), "right"
            fx, fy = g.front_tile()
            o = g.world.obj_at(fx, fy)
            if o:
                g.world.remove_object(o)
            g.terrain().over[(fx, fy)] = -4
            g.interact()
        return f

    def up():
        g = st["g"]
        g.player.facing = (0, 1)
        for _ in range(3):
            g.player.action_cd = 0
            g.interact()
    yield ("dusus_alt", a("infinite"), 12.0)
    yield ("dusus_ust", up, 6.0)


@scene("duvar")
def _wall(s):
    """Her engel karosu ve mağara nesnesi, mağara karanlığında."""
    from game import biomes as B
    from game.world import BLOCKING_TILES
    from game.liquids import LIQUID_TILES
    st = {}

    def a(floor, dark):
        def f():
            g = st["g"] = s.world("creative")
            g.change_depth(3, 0, 0)
            w = g.world
            for i in range(-14, 15):
                for j in range(-8, 9):
                    o = w.obj_at(i, j)
                    if o:
                        w.remove_object(o)
                    w.set_tile(i, j, floor)
            ts = sorted(t for t in BLOCKING_TILES if t not in LIQUID_TILES)
            print("TILES", [(t, B.TILE_INFO[t][0]) for t in ts])
            for n, t in enumerate(ts):
                w.set_tile(-7 + (n % 7) * 2, 3 - (n // 7) * 2, t)
            go(s, g, (0, 0))
            if not dark:
                g.darkness = lambda: 0.0
        return f
    yield ("duvar_ac", a(B.DEEP_FLOOR, False), 10.0)
    yield ("duvar_kr", a(B.DEEP_FLOOR, True), 6.0)


@scene("kazi")
def _dig(s):
    st = {}

    def a(kind):
        def f():
            g = st["g"] = s.world("infinite")
            p = g.player
            for i in range(len(g.inventory.slots)):
                g.inventory.slots[i] = None
            g.inventory.slots[0] = [kind, 5, 100] if kind != "dirt" else ["dirt", 5]
            g.hotbar_index = 0
            p.facing, p.dir = (1, 0), "right"
            x, y = int(p.x // 32), int(p.y // 32)
            for i in range(-3, 5):
                for j in range(-2, 3):
                    o = g.world.obj_at(x + i, y + j)
                    if o:
                        g.world.remove_object(o)
                    g.terrain().over[(x + i, y + j)] = 0
            g.terrain().over[(x - 2, y)] = -1
            g.terrain().over[(x - 1, y)] = -1
        return f

    def step(d, k):
        def f():
            from game.v1040.feedback import STEP_T
            g = st["g"]
            g.player.dir, g.player.facing = "left", (-1, 0)
            g.player.step40 = [d, STEP_T * k]
        return f
    yield ("kazi_kurek", a("shovel"), 5.0)
    yield ("kazi_toprak", a("dirt"), 3.0)
    yield ("basamak_in", step(-1, 0.75), 0.02)
    yield ("basamak_cik", step(1, 0.75), 0.02)


@scene("kum")
def _loot(s):
    st = {}

    def a():
        from game import biomes as B
        g = st["g"] = s.world("infinite")
        p = g.player
        for i in range(len(g.inventory.slots)):
            g.inventory.slots[i] = None
        g.inventory.slots[0] = ["shovel", 1, 100]
        g.hotbar_index = 0
        p.facing, p.dir = (1, 0), "right"
        x, y = int(p.x // 32), int(p.y // 32)
        for i in range(-2, 5):
            for j in range(-2, 3):
                o = g.world.obj_at(x + i, y + j)
                if o:
                    g.world.remove_object(o)
                g.terrain().over[(x + i, y + j)] = 0
                g.world.set_tile(x + i, y + j, B.SAND)
        g.world.place("mineral_rock", x - 2, y + 1)
        g.world.place("mineral_rock", x + 3, y + 1)

    def b():
        g = st["g"]
        for _ in range(8):
            g.player.action_cd = 0
            g.interact()
            if g.__dict__.get("pickup40"):
                break
    yield (None, a, 4.0)
    yield ("kum_cantada", b, 0.3)


@scene("harita")
def _map(s):
    from ui.panels2 import MapPanel
    st = {}

    def a():
        s.world("creative")

    def b():
        st["m"] = m = MapPanel(s.game_screen)
        s.game_screen.open_panel(m)
        m._next_layer()
        m._next_layer()
        m.set_mode("tp")

    def c():
        m = st["m"]
        m.tap(m.view.center_x, m.view.center_y)
        g = s.game_screen.game
        print("ISINLANMA kat", g.depth, "engel", g.world.collides(g.player.x, g.player.y, g.player.radius))
    yield ("harita_ac", a, 3.0)
    yield ("harita_kat2", b, 3.0)
    yield ("harita_sonra", c, 8.0)


@scene("maden")
def _mine(s):
    from game.v1040 import oldmines as M
    st = {}

    def a(role, depth=2, dark=False):
        def f():
            g = st["g"] = s.world("creative")
            g.change_depth(depth, 0, 0)
            w = g.world
            best = None
            for cy in range(-3, 4):
                for cx in range(-3, 4):
                    m = M.plan(w, cx, cy)
                    if role == "hall" and m:
                        best = best or M.center(w, cx, cy)
                    for (x, y), r in m.items():
                        if best is None and r == role:
                            best = (x, y)
            x, y = best
            if role != "hall":
                y -= 1
            go(s, g, (x, y))
            g.reality_teleport(x, y)
            if not dark:
                g.darkness = lambda: 0.0
        return f
    yield ("maden_salon", a("hall"), 14.0)
    yield ("maden_cokuk", a("rubble_rail"), 12.0)
    yield ("maden_karanlik", a("weak", 3, True), 12.0)


@scene("gok")
def _sky(s):
    s.goto("menu")
    g = s.world(seed=777)
    g.animals.animals = []

    def start():
        sp = g.meteor_spot(g.player.x, g.player.y, 5, 8) or g.meteor_spot(g.player.x, g.player.y)
        s._sp = sp
        g.player.x, g.player.y = (sp[0] + 0.5) * 32, (sp[1] - 2.7) * 32
        g.meteor_start(sp[0], sp[1], 5.0)

    def far():
        s._f = g.met40()["fall"][0]
        s._back = list(s._f)
        s._f[0] += 26
        s._f[1] += 9
        s._f[2] = 4.4
        g.messages.clear()
    yield (None, start, 0.5)
    yield ("gok_uzak", far, 0.2)
    yield (None, lambda: s._f.__setitem__(slice(0, 2), s._back[:2]), 0.1)

    def near(t):
        for f in g.met40()["fall"]:
            f[2] = t
    yield ("gok_dusus", lambda: near(0.36), 0.08)
    yield (None, lambda: near(0.05), 1.0)

    def back():
        g.messages.clear()
        g.player.x, g.player.y = (s._sp[0] + 0.5) * 32, (s._sp[1] - 2.2) * 32
        g.player.health = 100
    yield ("gok_krater", back, 0.5)

    def night():
        g.time = 0.95
    yield ("gok_gece", night, 1.0)


@scene("isin")
def _tp(s):
    s.goto("menu")
    g = s.world(seed=777)
    g.animals.animals = []
    tx, ty = g.front_tile()
    w = g.world

    def setup():
        from game.v1040.teleport import KIND
        for i in range(-3, 4):
            for j in range(-3, 4):
                o = w.obj_at(tx + i, ty + j)
                if o:
                    w.remove_object(o)
        a = w.place(KIND, tx, ty)
        for i, (x, y) in enumerate(((60, 20), (-90, 14), (10, -140), (200, 200), (-300, 40), (4, 9))):
            w.place(KIND, tx + x, ty + y)
        g.get_layer(2).place(KIND, tx + 5, ty)
        for it, n in (("crystal_shard", 6), ("amethyst", 3), ("coal", 12), ("tp_station", 2)):
            g.give({it: n})
        g.tp_setup(a)["e"] = 40
        s._a = a
        g._scan_markers()
    yield (None, setup, 0.6)
    yield ("isin_dunya", lambda: None, 0.6)

    def pan():
        g.ui_request = ("teleport", s._a["id"])
    yield ("isin_pencere", pan, 1.0)
    yield (None, s.close_all, 0.3)

    def go():
        r = g.tp_rows(s._a)
        print("ISINLAN", g.tp_go(s._a, r[0][0]), s._a["data"])
    yield ("isin_varis", go, 0.25)


@scene("tozlu")
def _powder(s):
    s.goto("menu")
    g = s.world(seed=5)
    from game.entities import Animal
    X, Y = -1126, -1608

    def go():
        g.player.x, g.player.y = (X + 0.5) * 32, (Y + 0.5) * 32
        g.world.ensure_chunks(g.player.x, g.player.y, 2, 3, budget=99)
        g.animals.animals = []
        for i, (k, dx, dy) in enumerate((("reindeer", 3, 1), ("snow_hare", 1.6, -1.4), ("wolf", -3, 1), ("bear", 4, -1.6),
                                         ("arctic_fox", -2, -1.6))):
            for j in (-1, 0, 1):
                for q in (-1, 0, 1):
                    o = g.world.obj_at(X + int(dx) + j, Y + int(dy) + q)
                    if o:
                        g.world.remove_object(o)
            a = Animal(k, g.player.x + dx * 32, g.player.y + dy * 32, g.rng)
            a.keep = a.trust = True
            a.age = "adult"
            a.sleep = False
            g.animals.animals.append(a)
        g.messages.clear()
    yield (None, go, 3.0)
    yield ("tozlu", lambda: g.messages.clear(), 0.3)

    def walk():
        g.player.moving = True
        from kivy.app import App
        App.get_running_app().game_screen.view._trail40 = [(g.player.x - 8 * i - 8, g.player.y - 14 * (i / 12.0) ** 2, g.player.x - 8 * i,
                                       g.player.y - 14 * ((i - 1) / 12.0) ** 2 if i else g.player.y, g.play_time, 0)
                                      for i in range(24, -1, -1)]
    yield ("tozlu_iz", walk, 0.2)


@scene("firtina")
def _storms(s):
    """Tipi, kum fırtınası ve kum birikintisi."""
    s.goto("menu")
    g = s.world(seed=5)
    from game.world import CHUNK
    from game.v1040.storms import DRIFT

    def level(kind, v):
        d = g.st40()
        d["snow"], d["sand"], d["t"] = (v, d["sand"], None) if kind == "snow" else (d["snow"], v, None)
        d["load"] = True
        g.apply_drifts(budget=99)

    def at(x, y):
        g.player.x, g.player.y = (x + 0.5) * 32, (y + 0.5) * 32
        g.world.ensure_chunks(g.player.x, g.player.y, 2, 3, budget=99)
        g.animals.animals = []
        g.messages.clear()

    def wx(w, season):
        g.weather_override = w
        g.rules["season_offset"] = (("spring", "summer", "autumn", "winter").index(season)) * 5

    def snow():
        wx("blizzard", "winter")
        at(-1126, -1608)
        level("snow", 1.0)
        for i in range(-1, 2):
            for j in range(-2, 2):
                o = g.world.obj_at(-1126 + i, -1608 + j)
                if o:
                    g.world.remove_object(o)

    def desert():
        w = g.world
        for r in range(40, 4000, 24):
            for a in range(0, 24):
                import math
                x, y = int(r * math.cos(a * 0.262)), int(r * math.sin(a * 0.262))
                if w.biome_at(x, y) == "desert" and w.biome_at(x + 14, y) == "desert" and w.biome_at(x - 14, y) == "desert":
                    return x, y

    def sand(on=True):
        wx("sandstorm" if on else "", "summer")
        x, y = desert()
        at(x, y)
        level("sand", 1.0)
        best = None
        for dy in range(-14, 15):
            for dx in range(-14, 15):
                n = sum(g.world.tile_at(x + dx + i, y + dy + j) == DRIFT for i in (-1, 0, 1, 2) for j in (-1, 0, 1))
                if best is None or n > best[0]:
                    best = (n, x + dx, y + dy)
        at(best[1], best[2])
        g.apply_drifts(budget=99)
        print("drift", best)
    yield (None, snow, 5.0)
    yield ("tipi", lambda: g.messages.clear(), 1.0)
    yield (None, lambda: sand(True), 5.0)
    yield ("kum_firtinasi", lambda: g.messages.clear(), 1.0)
    yield (None, lambda: sand(False), 6.0)
    yield ("kum_birikintisi", lambda: g.messages.clear(), 0.5)


@scene("ekipman")
def _gear(s):
    """24 set ve silah üstte, saldırı animasyonları, büyü alanları, yardımcılar, eşya kartı."""
    from game.net.session import RemoteAvatar
    from game.v1040 import gear24 as D
    from game.items import ITEMS
    s.goto("menu")
    g = s.world(seed=5)
    p = g.player
    px, py = int(p.x // 32), int(p.y // 32)
    for i in range(-16, 17):
        for j in range(-9, 10):
            o = g.world.obj_at(px + i, py + j)
            if o:
                g.world.remove_object(o)
            g.world.set_tile(px + i, py + j, 3)
            g.terrain().over[(px + i, py + j)] = 0
    g.animals.animals = []
    g.animals._spawn_t = 1e9
    gs = list(D.GEAR.values())
    g.remote_players = {}

    def crowd(dirs, atk, wi):
        g.remote_players = {}
        for i, gg in enumerate(gs):
            a = RemoteAvatar("")
            a.x = p.x + (i % 8 - 3.5) * 74
            a.y = p.y + 118 - (i // 8) * 100
            a.dir = dirs[i % len(dirs)]
            a.facing = {"down": (0.0, -1.0), "up": (0.0, 1.0), "left": (-1.0, 0.0), "right": (1.0, 0.0)}[a.dir]
            sid = gg["armor"]["id"]
            a.equipment = {k: ["%s_%s" % (sid, q), 1, 100] for k, q in (("head", "helmet"), ("chest", "chest"), ("legs", "pants"))}
            a.held = gg["weapons"][wi]["id"]
            a.attack_anim = atk
            g.remote_players[str(i)] = a
        g.messages.clear()

    yield ("ekipman_setler", lambda: crowd(("down", "right", "down", "left"), 0.0, 0), 1.0)
    yield ("ekipman_saldiri1", lambda: crowd(("right", "left"), 0.10, 0), 0.4)
    yield ("ekipman_saldiri2", lambda: crowd(("right", "left"), 0.10, 1), 0.4)
    yield ("ekipman_saldiri3", lambda: crowd(("right", "left"), 0.10, 2), 0.4)

    def magic():
        g.remote_players = {}
        from game.v1040.spells24 import MINIONS
        g.g24 = None
        g.st24()
        for i, (e, sw, h) in enumerate((("fire", 0, 0), ("ice", 0, 0), ("wind", 60, 0), ("nature", 0, 5), ("toxin", 0, 0),
                                        ("dark", 0, 0), ("light", 0, 0), ("arcane", 0, 0))):
            g.zone24(p.x + (i % 4 - 1.5) * 175, p.y + (95 if i < 4 else -95), 66, 60.0, 0, e, None, swirl=sw, heal=h)
        for i, k in enumerate(MINIONS):
            g.g24["minions"].append({"k": k, "x": p.x + (i - 5) * 52, "y": p.y - 4, "t": 60.0, "cd": 99.0, "el": MINIONS[k]["el"],
                                     "a": i * 2.0, "f": False, "hit": 0.0})
    yield ("ekipman_buyu", magic, 0.6)

    def card(iid):
        from ui.itemcard import ItemDetailPanel
        for k, q in (("head", "helmet"), ("chest", "chest"), ("legs", "pants")):
            g.equipment[k] = ["magma_%s" % q, 1, 100]
        from kivy.app import App
        s.pan = ItemDetailPanel(App.get_running_app().game_screen, [iid, 1, ITEMS[iid].get("durability", 1), {}])
        s.pan.open()
    yield ("ekipman_kart1", lambda: card("magma_chest"), 1.0)
    yield (None, lambda: s.pan.dismiss(), 0.6)
    yield ("ekipman_kart2", lambda: card("volcano_heart"), 1.0)


@scene("karisim")
def _mixes(s):
    """Kırmızı Sıvı, 10 karışım ve Yakut Çanı; ayrıca öteki oyuncunun can çubuğu."""
    from game.v1037 import liquids37 as Q
    from game.net.session import RemoteAvatar
    from game import biomes as B
    s.goto("menu")
    g = s.world(seed=5)
    p = g.player
    px, py = int(p.x // 32), int(p.y // 32)

    def page(grps):
        w = g.world
        for i in range(-16, 17):
            for j in range(-9, 10):
                o = w.obj_at(px + i, py + j)
                if o:
                    w.remove_object(o)
                w.set_tile(px + i, py + j, 3)
                g.terrain().over[(px + i, py + j)] = 0
        g.animals.animals = []
        g.animals._spawn_t = 1e9
        for k, grp in enumerate(grps):
            cx, cy = px - 7 + (k % 3) * 7, py + (3 if k < 3 else -4)
            for i in range(-3, 4):
                for j in range(-2, 3):
                    if (i / 3.4) ** 2 + (j / 2.5) ** 2 <= 1.0:
                        w.set_tile(cx + i, cy + j, Q.tile_of(grp))
        w.place("pond_ruby_bell", px - 3, py + 1)
        w.place("pond_ruby_bell", px - 11, py + 1)
        a = RemoteAvatar("Arkadaş")
        a.x, a.y, a.dir = p.x + 60, p.y, "down"
        a.equipment = {"head": ["peak_helmet", 1, 100], "chest": ["peak_chest", 1, 100]}
        b = RemoteAvatar("Misafir")
        b.x, b.y, b.dir = p.x - 60, p.y, "down"
        g.remote_players = {"a": a, "b": b}
        g.messages.clear()
    yield (None, lambda: page(("vital", "mix_me", "mix_es", "mix_eh", "mix_sh", "mix_hr")), 6.0)
    yield ("karisim_1", lambda: g.messages.clear(), 0.5)
    yield (None, lambda: page(("mix_ms", "mix_mh", "mix_mr", "mix_er", "mix_sr", "vital")), 9.0)
    yield ("karisim_2", lambda: g.messages.clear(), 0.5)
    yield ("karisim_3", lambda: g.messages.clear(), 1.3)


@scene("cok")
def _mp(s):
    """6 kişilik çok oyunculu ekranları (gerçek soketler, aynı süreçte)."""
    import time
    from game.net.session import ClientSession
    from game.net.transport import Server
    names = ("Ayşe", "Mert", "Deniz", "Elif", "Can")
    looks = ({"shirt_c": 2, "hair": "long", "hair_c": 4}, {"shirt_c": 1, "hair": "short", "hair_c": 1, "skin": 3},
             {"shirt_c": 4, "hair": "braid", "hair_c": 3, "skin": 0}, {"shirt_c": 5, "hair": "messy", "hair_c": 5},
             {"shirt_c": 3, "hair": "spiky", "skin": 4})
    st = {"cs": [], "gs": {}}
    mp = s.sm.get_screen("mp")
    mp.store.data.update(name="Peri", relay="")
    yield (None, lambda: s.goto("mp"), 0.6)
    yield ("cok_liste", lambda: mp.show("host"), 0.5)
    for t in ("online", "pc", "phone"):
        yield ("cok_sunucu_" + t, lambda t=t: (setattr(mp, "srv_tab", t), mp.show("server")), 0.6)
    yield ("cok_sunucu_online2", lambda: (setattr(mp, "srv_tab", "online"), mp.show("server"),
                                          setattr(mp.content.parent, "scroll_y", 0.0)), 0.6)

    def lobby():
        g = main.Game(seed=4242, name="Bizim Dünya", mode="normal")
        g.time = 0.45
        g.tutorial.step = 99
        g.animals.animals = []
        from tests.test_multiplayer import clear_around
        clear_around(g, g.player.x, g.player.y, 9)
        mp._open_lobby(g, "deneme")
        st["h"] = mp.lobby_session
        st["h"].save_fn = None
        st["h"].accept = "auto"
        port = st["h"].server.port
        for n, lk in zip(names, looks):
            c = ClientSession(n, "t" + n)
            c.look = lk
            c.password = "elma"
            c.connect_ip("127.0.0.1", port)
            st["cs"].append(c)
        main.Clock.schedule_interval(pump, 0.05)

    def pump(dt):
        for c in st["cs"]:
            if c.pending_start is not None:
                st["gs"][c.name] = c.build_game()
            c.poll(0.05)
    yield (None, lobby, 2.0)
    yield ("cok_lobi", lambda: [c.set_ready(True) for c in st["cs"][:4]], 1.0)

    def panel():
        from ui.v1040_mp import AccessPanel
        AccessPanel(st["h"], mp._refresh_lobby).open()
    yield ("cok_giris", panel, 0.8)
    yield ("cok_sifre", lambda: s.top().show("password"), 0.6)
    yield ("cok_davet", lambda: (s.top()._set("invite"), s.top()._code(), s.top()._code()), 0.8)
    yield (None, lambda: s.top()._set("open"), 0.4)
    yield (None, s.close_all, 0.4)
    yield (None, lambda: (st["cs"][4].set_ready(True), st["h"].set_ready(True)), 1.0)
    yield (None, lambda: mp._host_start(), 3.5)

    def place():
        g = s.game_screen.game
        p = g.player
        eq = (("adamant_sword", "iron_helmet", "iron_chest"), ("bow", "leather_helmet", None), (None, None, None),
              ("torch", None, "leather_chest"), ("axe", None, None))
        for i, (n, e) in enumerate(zip(names, eq)):
            q = g.guests[n].state["player"]
            q.x, q.y = p.x + (-150, -70, 78, 150, 10)[i], p.y + (20, -60, -62, 24, 74)[i]
            q.dir = ("right", "down", "left", "left", "down")[i]
            c = st["gs"][n].player
            c.x, c.y, c.dir = q.x, q.y, q.dir
            inv = g.guests[n].state["inventory"]
            from game.items import ITEMS
            if e[0] in ITEMS:
                inv.slots[0] = [e[0], 1, 90]
            for slot, it in (("head", e[1]), ("chest", e[2])):
                if it in ITEMS:
                    g.guests[n].state["equipment"][slot] = [it, 1, 90]
        g.guests["Deniz"].state["player"].health = 40
        q = g.guests["Ayşe"].state["player"]
        o = g.world.place("winter_bush", int(p.x // 32), int(p.y // 32) - 1)
        g.world.mark_changed(o)
        p.dir = "down"
        p.face = (0, -1) if hasattr(p, "face") else None
        for n, (x, y) in {"Mert": (-30, 26), "Elif": (120, 44)}.items():
            q, c = g.guests[n].state["player"], st["gs"][n].player
            q.x, q.y = c.x, c.y = p.x + x, p.y + y
    yield (None, place, 1.0)
    yield ("cok_oyun", lambda: s.game_screen.game.messages.clear(), 0.8)
    yield ("cok_panel", lambda: s.game_screen.open_host_panel(), 1.0)
    yield (None, s.close_all, 0.4)
    yield ("cok_sohbet", lambda: ([c.say(t) for c, t in zip(st["cs"], ("Selam", "Odun lazım mı?", "Ben madene iniyorum"))],
                                  s.game_screen.open_chat()), 1.0)
    yield (None, lambda: (s.close_all(), st["h"].close(), [c.close() for c in st["cs"]]), 0.4)


@scene("hata")
def _ui23(s):
    """Arayüz paketinde bulunan 23 hata: her birinin penceresi. WF_THEME / WF_MODE ile tema ve mod; oyun ekranı açıkken
    değişir (1. madde)."""
    from ui import panels6, reality  # noqa: F401
    from ui.v1037 import CommunityPanel, SettlementPanel
    from ui.journal import JournalPanel
    th, md = os.environ.get("WF_THEME", "klasik"), os.environ.get("WF_MODE", "klasik")
    st = {}
    gs = s.game_screen
    part = set(filter(None, os.environ.get("WF_PART", "").split(",")))

    def on(p):
        return not part or p in part

    def start():
        g = st["g"] = s.world("infinite")
        for i, (it, n) in enumerate((("wood", 40), ("stone", 30), ("iron_helmet", 1), ("leather_helmet", 1))):
            g.inventory.slots[i] = [it, n] if n > 1 else [it, 1, 90]
        g.inventory._changed()
    yield (None, start, 2.5)
    if on("hud"):
        yield ("h01_once", lambda: st["g"].messages.clear(), 0.3)
    yield (None, lambda: (s.set_setting("ui_theme37", th), s.set_setting("ui_mode37", md)), 1.5)
    if on("hud"):
        yield ("h01_hud", lambda: st["g"].messages.clear(), 1.0)
        yield ("h05_insa", lambda: gs.toggle_build(True), 1.0)
        yield ("h05_insa_yazi", lambda: s.set_setting("build_buttons", "both"), 0.8)
        yield ("h05_kaldir", lambda: (s.set_setting("build_buttons", "icon"), gs.build_bar._toggle_remove()), 0.8)
        yield (None, lambda: gs.toggle_build(False), 0.4)
    if on("menu"):
        yield ("h22_menu", lambda: s.goto("menu"), 1.0)
        yield ("h02_acimasiz", lambda: (s.sm.get_screen("menu")._new_world(),
                                        s.sm.get_screen("enter")._pick("brutal")), 1.2)
        yield ("h02_yaratici", lambda: s.sm.get_screen("enter")._pick("creative"), 0.8)
        yield ("h08_hakkinda", lambda: s.goto("about"), 0.8)

        def down():
            from kivy.uix.scrollview import ScrollView
            for w in s.sm.current_screen.walk():
                if isinstance(w, ScrollView):
                    w.scroll_y = 0
        yield ("h08_emek", down, 0.6)
        mp = s.sm.get_screen("mp")
        mp.store.data.update(name="Peri", relay="")
        yield ("h16_wifi", lambda: (s.goto("mp"), mp.show("lan")), 1.4)
        yield ("h16_gecmis", lambda: s.sm.get_screen("mp").show("history"), 0.8)
        yield ("h16_dost", lambda: s.sm.get_screen("mp").show("friends"), 0.8)
        yield (None, lambda: setattr(s.sm, "current", "game"), 0.5)
    if on("pencere"):
        def jr(k):
            p = s.top() if any(isinstance(w, ModalView) for w in Window.children) else None
            if p is None:
                gs.open_panel(JournalPanel(gs))
                p = s.top()
            p._set(k)
        for k in ("achievements", "items", "creatures", "stats"):
            yield ("h09_" + k, lambda k=k: jr(k), 1.6)
        yield (None, s.close_all, 0.5)

        def equip():
            from ui.equip38 import EquipmentWindow
            gs.open_panel(EquipmentWindow(gs))
            s.top()._tap("head")
        yield ("h20_ekipman", equip, 0.8)
        yield ("h04_kusan", lambda: s.top()._equip_menu(), 0.8)
        yield (None, s.close_all, 0.5)

        def stove(kind):
            from ui.craftpanel import CraftPanel
            g = st["g"]
            for x in g.recipes if hasattr(g, "recipes") else ():
                pass
            g.world.place(kind, int(g.player.x // 32) + 1, int(g.player.y // 32))
            gs.open_panel(CraftPanel(gs, station=kind))
            br = s.top().browser
            rid = next((r for r in br.rows if "swamp_stew" in r), None) or max(br.rows, key=len)
            br.sel = rid
            br.refresh()
        yield ("h10_ocak", lambda: stove("cooking_pot"), 1.2)
        yield (None, s.close_all, 0.5)
        yield ("h06_duraklat", lambda: gs.open_panel(main.PauseMenu(gs)), 1.0)
        yield (None, s.close_all, 0.5)

        def settle():
            g = st["g"]
            g.mode = "creative"
            g.rules = dict(g.rules, creative=True)
            g.settle_site = lambda tx, ty: (90, True, [])
            r = g.found_settlement("Yeniköy") if not g.settlements() else None
            r2 = g.found_settlement("Kartalyurt", int(g.player.x // 32) + 90, int(g.player.y // 32) + 20)
            print("YERLESIM", r, r2, len(g.settlements()))
        yield (None, settle, 0.5)
        for t in ("net", "profs", "tree"):
            yield ("h12_" + t, lambda t=t: (s.close_all(), setattr(gs, "panel", None),
                                            gs.open_panel(CommunityPanel(gs, tab=t))), 1.2)
        yield ("h12_net2", lambda: (s.top().show("net"), setattr(s.top().scroll, "scroll_y", 0.45)), 1.0)
        yield (None, s.close_all, 0.5)
        yield ("h12_insa", lambda: (gs.open_panel(SettlementPanel(gs, st["g"].settlements()[0]["id"])),
                                    s.top().show("build")), 1.0)
        yield (None, s.close_all, 0.5)
    if on("diger"):
        def marker():
            from ui.panels2 import MarkerEditPopup
            MarkerEditPopup({"label": "Ev", "color": [1, 1, 1, 1], "icon": "flag"}, lambda *a: None).open()
        yield ("h21_isaret", marker, 1.0)
        yield (None, s.close_all, 0.5)

        def ask():
            from ui.v1040_nameask import NameAsk
            NameAsk("İstasyonun adı", "Ev", lambda t: None).open()
        yield ("h21_istasyon", ask, 1.0)
        yield (None, s.close_all, 0.5)

        def colors():
            from ui.colorpicker import RenklerPanel
            p = RenklerPanel(color=(0.145, 0.325, 0.91, 1))
            p.open()
            st["rp"] = p
        yield (None, colors, 0.8)
        yield ("h11_kaydirici", lambda: next(w for w in st["rp"].walk() if hasattr(w, "show_tab")).show_tab("sliders"), 0.8)
        yield (None, s.close_all, 0.5)

        def char():
            from ui.panels5 import CharacterPanel
            CharacterPanel(gs).open()
        yield ("h19_karakter", char, 1.2)
        yield (None, s.close_all, 0.5)

        def ctl():
            s.open_settings_panel(gs)
            s.top().show("controls")
            s.top().scroll.scroll_y = 0.75
        yield ("h18_kontrol", ctl, 1.0)
        yield (None, s.close_all, 0.5)

        def edit():
            from ui.panels6 import WorldEditPanel
            wid = s.store.new_id("Yeşil Vadi")
            s.store.save(wid, main.Game(seed=4242, name="Yeşil Vadi").to_save())
            w = next(w for w in s.store.list() if w["id"] == wid)
            WorldEditPanel(s, w, lambda *a: None).open()
        yield ("h23_dunya", edit, 1.2)
        yield (None, s.close_all, 0.5)

        def creative():
            g = st["g"] = s.world("creative")
            g.player.x += 32
        yield (None, creative, 2.0)
        yield ("h06_yaratici", lambda: gs.open_panel(main.PauseMenu(gs)), 1.0)
        yield (None, s.close_all, 0.5)

        def tools():
            from ui.creative import CreativePanel
            gs.open_panel(CreativePanel(gs, tab="tools"))
        yield ("h15_araclar", tools, 1.0)
        yield (None, s.close_all, 0.5)


@scene("dayan")
def _soak(s):
    """Dayanıklılık: oyundaki her nesne gece, yağmurda ve ışık altında çizilir; hata olursa adım düşer."""
    from game.world import OBJ_SPECS
    st = {}
    from game.world import NATURE
    kinds = sorted(set(OBJ_SPECS) | set(NATURE))

    def start():
        g = st["g"] = s.world("infinite")
        g.time = 0.95
        g.health.rain = 1.0
        print("NESNE", len(kinds))
    yield (None, start, 2.0)

    def batch(i):
        g = st["g"]
        w, tx, ty = g.world, int(g.player.x // 32), int(g.player.y // 32)
        cells = [(x, y) for y in range(-5, 6) for x in range(-9, 10) if abs(x) > 1 or abs(y) > 1]
        for (dx, dy), k in zip(cells, kinds[i:i + len(cells)]):
            o = w.obj_at(tx + dx, ty + dy)
            if o:
                w.remove_object(o)
            try:
                o = w.place(k, tx + dx, ty + dy)
            except Exception as e:
                print("KOYULAMADI", k, repr(e)[:80])
                continue
            if o and k in __import__("game.world", fromlist=["GLOW_KINDS"]).GLOW_KINDS:
                w.glows.add(o["id"])
        n = s.game_screen.renderer if hasattr(s.game_screen, "renderer") else None
        if n is not None:
            n.render()
    for i in range(0, len(kinds), 200):
        yield ("dayan_%d" % (i // 200), lambda i=i: batch(i), 1.0)


if __name__ == "__main__":
    Shots().run()
