"""1.0.0.4.2 ekran görüntüleri. Kullanım: xvfb-run -s "-screen 0 1560x720x24" python tools/shots_v1042.py
WF_ONLY=yapi (WF_BIOME=green_forest,desert ; WF_KINDS=0,3) ; WF_PACK=klasik|yenitarz ; WF_THEME / WF_MODE."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
os.environ.setdefault("WF_SHOT_OUT", os.path.join(ROOT, "shots_v1042"))
import shots_v1040 as T  # noqa: E402

T.SC.clear()
scene = T.scene


def quiet(s, g):
    g.animals.animals = []
    g.animals.populate = lambda *a, **k: None
    g.rules["spawn"] = 0
    g.player.invuln = 9999
    g.msg = lambda *a, **k: None
    g._scan_markers = lambda: None
    s.game_screen.view._cam_f = None
    from kivy.clock import Clock
    Clock.unschedule(s.__dict__.get("_hid"))
    s._hid = lambda dt: hide(s)
    Clock.schedule_interval(s._hid, 0)
    g.darkness = lambda *a: 0.12 if getattr(g, "depth", 0) else 0.0
    g.view_darkness = g.darkness


def hide(s):
    v = s.game_screen.view
    while v is not None and v is not s.game_screen:
        for c in v.parent.children:
            if c is not v:
                c.opacity = 0
        v = v.parent


def stand(g, p, dx=0, dy=-1):
    """Oyuncu yapının güneyinde, boş bir karoda."""
    w = g.world
    x, y = p["c"][0] + dx, p["c"][1] + dy
    for r in range(0, 9):
        for a, b in ((0, -r), (r, -r), (-r, -r), (r, 0), (-r, 0)):
            if not w.tile_blocked(x + a, y + b):
                g.player.x, g.player.y = (x + a + 0.5) * 32, (y + b + 0.5) * 32
                g.player.facing, g.player.dir = (0, 1), "up"
                return


@scene("yapi")
def _structs(s):
    from game.v1042 import sites as S
    from game.v1042.struct_data import STRUCTS, SURFACE
    from game.v1039.cavebiomes import LAYER_BIOMES
    from game import biomes as B
    bs = os.environ.get("WF_BIOME", "green_forest").split(",")
    want = [int(q) for q in os.environ.get("WF_KINDS", "0,1,2,3,4,5,6,7").split(",")]
    st = {}

    def go(b, i):
        def a():
            if st.get("b") != b:
                surf = b in SURFACE
                g = s.world("infinite", seed=4242, **({"only_biome": b} if surf else {}))
                g.season_i = getattr(g, "season_i", 0)
                if not surf:
                    d = next((k for k, v in LAYER_BIOMES.items() if b in v), {"frozen_caverns": 5, "crystal_caverns": 5}.get(b, 3))
                    g.change_depth(d, 40, 40)
                    g.world.biome_at = lambda x, y: b
                    g.world.chunks.clear()
                    g.world.__dict__["_s42c"] = {}
                    g.world.__dict__["_s42ch"] = {}
                    g.rules["dark"] = 0
                quiet(s, g)
                st.update(b=b, g=g)
                q = {}
                for r in range(1, 40):
                    for cy in range(-r, r + 1):
                        for cx in range(-r, r + 1):
                            if max(abs(cx), abs(cy)) == r:
                                p = S.plan(g.world, "struct", cx, cy)
                                if p:
                                    q.setdefault(p["idx"], p)
                    if len(q) == 8:
                        break
                st["q"] = q
            g = st["g"]
            p = st["q"].get(i)
            if p is None:
                print("yok", b, i)
                return
            assert p["name"] == STRUCTS[b][i][0]
            stand(g, p, 0, -1)
            g.time = 0.45
            g.player.invuln = 9999
            s.game_screen.view._cam_f = None
        return a
    for b in bs:
        yield (None, go(b, want[0]), 4.5)
        for i in want:
            yield ("yapi_%s_%d" % (b, i), go(b, i), float(os.environ.get("WF_T", "1.3")))


@scene("karakter")
def _char(s):
    """Karakter ekranı, iki seçim penceresi ve Aç / Kapa ayarları."""
    st = {}
    app = s

    def op():
        app.goto("enter")
        app.sm.get_screen("enter").set_only("new")
        app.set_setting("look", None)
        en = app.sm.get_screen("enter")
        en._create()
        st["p"] = en.char_panel

    def pick(kind):
        def a():
            if st.get("w"):
                st["w"].dismiss(animation=False)
            st["p"].open_pick(kind)
            st["w"] = st["p"].pick
        return a

    def sel():
        st["w"].dismiss(animation=False)
        st["p"].game.look["trait"] = "miner"
        st["p"].game.look["start_item"] = "map_scrap"
        st["p"].set_name("Peridot")
        st["p"].refresh()

    def opts():
        st["p"].dismiss(animation=False)
        app.sm.get_screen("enter")._options()
        from kivy.core.window import Window
        from ui.panels6 import WorldOptionsPanel
        for w in Window.children:
            if isinstance(w, WorldOptionsPanel):
                w.show_cat("toggles")
    yield ("kar_bos", op, 1.5)
    yield ("kar_kisilik", pick("trait"), 1.0)
    yield ("kar_esya", pick("start_item"), 1.0)
    yield ("kar_dolu", sel, 1.0)
    yield ("kar_ayar", opts, 1.0)


@scene("su")
def _water(s):
    """Beş su altı alanı."""
    from game.v1042 import sites as S
    st = {}

    def go(k):
        def a():
            if "g" not in st:
                g = st["g"] = s.world("infinite", seed=4242, only_biome="coral_shores")
                quiet(s, g)
                st["q"] = {}
                for r in range(0, 16):
                    for cy in range(-r, r + 1):
                        for cx in range(-r, r + 1):
                            if max(abs(cx), abs(cy)) == r:
                                p = S.plan(g.world, "water", cx, cy)
                                if p:
                                    st["q"].setdefault(p["spot"], p)
                    if len(st["q"]) == 5:
                        break
            g, p = st["g"], st["q"][k]
            g.player.x, g.player.y = (p["c"][0] + 1.5) * 32, (p["c"][1] - 1.4) * 32
            g.time = 0.45
            g.player.breath = 100
            g.rules["needs"] = False
            s.game_screen.view._cam_f = None
        return a
    yield (None, go("gemi"), 4.5)
    for k in ("gemi", "sandik", "inci", "tapinak", "mercan"):
        yield ("su_" + k, go(k), 1.6)


@scene("buyuk")
def _big(s):
    """WF_BIG=temple:kok:0,giant:agac:0 (tür:tema:oda; oda -1 = dışı)."""
    from game.v1042 import sites as S, temples as X
    st = {}

    def go(kind, th, room):
        def a():
            key = (kind, th)
            if st.get("k") != key:
                b = (X.THEMES[th][4] if kind == "temple" else X.GIANTS[th][2])[0]
                g = s.world("infinite", seed=4242, only_biome=b)
                quiet(s, g)
                p = None
                for r in range(0, 6):
                    for cy in range(-r, r + 1):
                        for cx in range(-r, r + 1):
                            p = p or S.plan(g.world, kind, cx, cy)
                st.update(k=key, g=g, p=p)
            g, p = st["g"], st["p"]
            rs = [c for c, v in p["rooms"].items() if v == (room,) and not g.world.tile_blocked(*c)]
            if room == 9:                                # açık yapılar: ortası
                x, y = min(((p["c"][0] + i, p["c"][1] + j) for i in range(-4, 5) for j in range(-6, 3)
                            if not g.world.tile_blocked(p["c"][0] + i, p["c"][1] + j)
                            and g.world.obj_at(p["c"][0] + i, p["c"][1] + j) is None),
                           key=lambda c: abs(c[0] - p["c"][0]) + abs(c[1] - p["c"][1] + 3))
            elif room >= 0 and rs:
                mx, my = sum(c[0] for c in rs) / len(rs), sum(c[1] for c in rs) / len(rs)
                x, y = min(rs, key=lambda c: abs(c[0] - mx) + abs(c[1] - my))
            else:
                x, y = p["c"][0], p["bbox"][1] - 1
            if not os.environ.get("WF_ALL"):
                g.__dict__["_rooms42"] = {}
            else:
                g.__dict__["_rooms42"] = {p["id"]: set(range(8))}
            g.player.x, g.player.y = (x + 0.5) * 32, (y + 0.5) * 32
            g.time = 0.45
            s.game_screen.view._cam_f = None
            if room == 5 and kind == "temple" and not g.__dict__.get("_guard42"):
                from game.v1042 import mechanics as M
                gx, gy = p["guard"]
                m = M.guard_spawn(g, p, (gx + 2.5) * 32, (gy + 0.5) * 32)
                g.rules["hostile"] = False
                m.angry = 0
            if room == 4 and kind == "temple":
                from game.v1042 import mechanics as M
                t = M.tst(g, p)
                t["show"] = 9e9
                pl = M.pieces(g, p, "plate")
                for n, (c, o) in enumerate(pl):
                    if p["puz"] == "order" and o["data"]["g"] in p["seq"][:2] or p["puz"] == "stars" and n in (1, 4):
                        o["data"]["on"] = 1
                for n, (c, o) in enumerate(M.pieces(g, p, "brazier")):
                    o["data"]["on"] = 9e9 if n < 2 else 0
        return a
    for q in os.environ.get("WF_BIG", "temple:kok:0").split(","):
        k, th, room = q.split(":")
        yield (None, go(k, th, int(room)), 3.0)
        yield ("buyuk_%s_%s_%s" % (k, th, room), go(k, th, int(room)), 1.4)


@scene("sefer")
def _sefer(s):
    """Sefer Modu: merkez, pencereler, bölge, kamp, sonuç. WF_SEF=tür:biyom:zorluk"""
    import random
    from game.v1042 import sefer as X
    from game.v1042 import sefer_map as M
    from ui.v1042_sefer import SeferPanel, SeferResult
    t_, b_, d_ = os.environ.get("WF_SEF", "savun:autumn_forest:normal").split(":")
    st = {}

    def new():
        g = st["g"] = s.world("sefer", seed=7)
        g.messages.clear()
        g.time = 0.45
        q = g.sefer
        q["xp"], q["rec"] = 1300, 9
        X.make_board(g)

    def at(x, y):
        def a():
            g = st["g"]
            g.player.x, g.player.y = (x + 0.5) * 32, (y + 0.5) * 32
            s.game_screen.view._cam_f = None
        return a

    def panel(tab):
        def a():
            if s.game_screen.panel:
                s.game_screen.panel.dismiss(animation=False)
            s.game_screen.open_panel(SeferPanel(s.game_screen, tab))
        return a

    def close():
        if s.game_screen.panel:
            s.game_screen.panel.dismiss(animation=False)

    def start():
        close()
        g = st["g"]
        if b_ not in g.sefer["open"]:
            g.sefer["open"].append(b_)
        g.sefer["board"] = [X.make_offer(g, "t", t_, b_, d_, random.Random(5))]
        g.player.x, g.player.y = 16, -80
        r = g.sefer_do("start", "t")
        assert not r, r
        g.player.invuln = 9999
        s.game_screen.view._cam_f = None

    def site(i):
        def a():
            close()
            g = st["g"]
            m = X.region(g)
            p = [q for q in m.plans if q["sf"] != "base"][i]
            g.player.x, g.player.y = (p["c"][0] + 0.5) * 32, (p["bbox"][1] - 1 + 0.5) * 32
            g.player.invuln = 9999
            s.game_screen.view._cam_f = None
        return a

    def fin():
        g = st["g"]
        a = g.sefer["act"]
        for q in a["steps"]:
            q["p"] = q["n"]
        a["sides"][0]["p"] = 1
        X.finish(g, True)
        g.ui_request = None
        s.game_screen.open_panel(SeferResult(s.game_screen, g.sefer["last"]))
    yield (None, new, 3.0)
    yield ("sef_merkez", at(0, -3), 1.5)
    for k in ("gorev", "hazirlik", "harita", "odul", "arsiv"):
        yield ("sef_" + k, panel(k), 1.0)
    yield (None, start, 3.0)
    yield ("sef_kamp", close, 1.0)
    yield ("sef_yer0", site(0), 2.0)
    yield ("sef_yer1", site(1), 2.0)
    yield ("sef_etkin", panel("gorev"), 1.0)
    yield (None, close, 0.5)
    yield ("sef_sonuc", fin, 1.2)


if __name__ == "__main__":
    T.Shots().run()
