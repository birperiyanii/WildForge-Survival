"""1.0.0.4.1 ekran görüntüleri. Kullanım: xvfb-run -s "-screen 0 1560x720x24" python tools/shots_v1041.py
WF_ONLY=canli,sicak,vagon,platform,zehir ; WF_PACK=klasik|yenitarz ; WF_THEME / WF_MODE. Çıktı shots_v1041/."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
os.environ.setdefault("WF_SHOT_OUT", os.path.join(ROOT, "shots_v1041"))
import shots_v1040 as T  # noqa: E402

T.SC.clear()
scene = T.scene


def room(s, depth=3, seed=77, rx=15, ry=8, hot=None):
    """depth. katta elle açılmış oda; oyuncu ortada, elinde meşale."""
    from game import biomes as B
    g = s.world("infinite", seed=seed)
    g.change_depth(depth, 40, 40)
    w = g.world
    for y in range(40 - ry - 1, 42 + ry):
        for x in range(40 - rx - 1, 42 + rx):
            edge = abs(x - 40) + (abs(y - 40) * 1.4) > rx + 5 + (x * 7 + y * 5) % 3
            w.set_tile(x, y, B.CAVE_WALL if edge else (B.CAVE_FLOOR if (x * 3 + y) % 7 else B.DEEP_FLOOR))
            for lay in (w.tile_obj, w.floors):
                o = w.objects.get(lay.get((x, y)))
                if o is not None:
                    w.remove_object(o)
    w.__dict__["_hz41"] = {(cx, cy): None for cx in range(-4, 6) for cy in range(-4, 6)}
    if hot:
        from game.v1041.hotzone import CELL
        w._hz41[(hot[0] // CELL, hot[1] // CELL)] = hot
    g.animals.animals = []
    g.animals.populate = lambda *a, **k: None
    g.rules["spawn"] = 0
    g.player.x, g.player.y = 40.5 * 32, 40.5 * 32
    g.player.invuln = 9999
    g.inventory.add("torch", 5)
    g.hotbar_index = next(i for i, q in enumerate(g.inventory.slots) if q and q[0] == "torch")
    g.messages.clear()
    g.journal.setdefault("caves", {})
    msg = g.msg
    g.msg = lambda text, ttl=2.5: None if any(q in str(text) for q in ("mağara türü", "Dikkat: ", "Dünya etkinliği", "Günlüğe eklendi", "Hava: ")) else msg(text, ttl)
    s.game_screen.view._cam_f = None
    return g


@scene("canli")
def _living(s):
    from game import biomes as B

    def a():
        g = room(s)
        w = g.world
        for i, k in enumerate(("living_heat", "living_water", "living_energy")):
            w.place(k, 33 + i * 6, 43)
            w.place(k, 33 + i * 6, 38)
        w.set_tile(32, 36, B.LAVA)
        w.set_tile(33, 36, B.LAVA)
        for x in (38, 39, 40):
            w.set_tile(x, 36, B.WATER)
        w.place("crystal_cluster", 44, 36)
        w.place("crystal_cluster", 47, 37)
        o = w.place("tp_station", 47, 40)
        o["data"].update(tp="Maden", e=60)
        g.player.x, g.player.y = 38.6 * 32, 41 * 32
        g.player.facing, g.player.dir = (0, -1), "down"
    yield ("canli_madenler", a, 4.0)


@scene("zehir")
def _toxic(s):
    def a():
        g = room(s, 4)
        g.world.place("toxic_ore", 43, 41)
        g.world.place("toxic_ore", 36, 43)
        g.player.facing, g.player.dir = (1, 0), "right"
        g.player.x = 41.4 * 32
    yield ("zehirli_maden", a, 4.0)


@scene("sicak")
def _hot(s):
    def a():
        g = room(s, 4, hot=(43, 40, 7.0))
        g.world.place("living_heat", 45, 42)
        g.world.place("living_heat", 46, 42)
        g.player.x = 38.5 * 32
    yield ("sicak_bolge", a, 4.0)


@scene("vagon")
def _train(s):
    st = {}

    def a():
        g = st["g"] = room(s, 2)
        w = g.world
        for x in range(29, 52):
            w.place("rail", x, 40)
        for y in range(41, 45):
            w.place("rail", 44, y)
        cart = w.place("minecart", 36, 40)
        for i, (x, n) in enumerate(((35, 25), (34, 6), (33, 0))):
            q = w.place("cargo_wagon", x, 40)
            q["data"]["items"][:n] = [["iron_ore", 20]] * n
        w.place("cargo_platform", 41, 42)
        g.player.x = 36.5 * 32
        g.start_ride(cart)
        g.messages.clear()

    def go():
        g = st["g"]
        for _ in range(12):
            g._update_ride(0.05, 1, 0)
        g.ride["dir"] = (1, 0)
        g._update_ride = lambda dt, mx, my: None
    yield ("vagon_dur", a, 3.5)
    yield ("vagon_giderken", go, 0.6)


@scene("platform")
def _platform(s):
    st = {}

    def a():
        g = st["g"] = room(s, 2)
        for d in (1, 3, 4):
            g.get_layer(d)
        w = g.world
        for x in range(36, 48):
            w.place("rail", x, 42)
        p = st["p"] = w.place("cargo_platform", 41, 41)
        q = w.place("cargo_wagon", 41, 42)
        for i, (it, n) in enumerate((("iron_ore", 50), ("coal", 50), ("heat_crystal", 22), ("silver_ore", 31),
                                     ("water_crystal", 12), ("spark_crystal", 8), ("toxic_crystal", 9), ("stone", 50))):
            p["data"]["items"][i] = [it, n]
            q["data"]["items"][i] = [it, 5]
        for it, n in (("iron_ore", 30), ("gold_ore", 12), ("heat_crystal", 6), ("pickaxe", 1), ("cargo_wagon", 1),
                      ("cargo_platform", 1), ("poison_arrow", 16), ("cooling_potion", 2)):
            g.inventory.add(it, n)
        g.open_chest = p

    def lift():
        s.top()._floors()

    def wagon():
        s.close_all()
        g = st["g"]
        g.open_chest = g.world.obj_at(41, 42)
    yield ("yuk_platformu", a, 3.0)
    yield ("yuk_kat_sec", lift, 1.2)
    yield ("yuk_vagonu", wagon, 1.5)


if __name__ == "__main__":
    T.Shots().run()
