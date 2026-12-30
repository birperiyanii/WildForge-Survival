"""1.0.0.4.4 eski/yeni karşılaştırma sahneleri: aynı dosya v1.0.0.4.3.0 kodunda da çalışır (eski kökün tools/ klasörüne kopyalanır).
Kullanım: BA=canta|yeni|dugme|cikis WF_SHOT_OUT=... python tools/ba44.py"""
import os
import sys
os.environ["WF_ONLY"] = "ba_" + os.environ.get("BA", "canta")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shots_v1044 as S4
from shots_v1044 import fill, clear
scene = S4.scene
try:
    import game.v1044  # noqa: F401
    YENI = True
except Exception:
    YENI = False
OLCEK = 0.9 if YENI else 1.0                       # her sürümün kendi varsayılan arayüz boyutu


def tema(s, th=None, md="klasik"):
    s.set_setting("ui_mode37", md)
    s.set_setting("ui_theme37", th or os.environ.get("WF_THEMES", "liquid"))
    s.set_setting("ui_scale", OLCEK)
    s.set_setting("inv_names", True)


@scene("ba_canta")
def _canta(s):
    gs = s.game_screen

    def dunya(mode):
        s.close_all()
        tema(s)
        g = s.world(mode, seed=12345)
        fill(g)
        g.msg = lambda *a, **k: None
        g.messages.clear()

    def sec(p, it):
        p.sel = next(i for i, q in enumerate(gs.game.inventory.slots) if q and q[0] == it)
        p.refresh()
    yield (None, lambda: dunya("infinite"), 2.5)
    yield ("canta", lambda: (gs._open_bag(), sec(gs.panel, "diamond_pickaxe")), 3.0)

    def kit():
        p = gs.panel
        if YENI:
            p._move()
        else:
            g = gs.game
            i = next(i for i, q in enumerate(g.inventory.slots) if q and q[0] == "diamond_pickaxe")
            try:
                g.kit_put(i, "pickaxe")
            except Exception as e:
                print("KIT", e)
        p._open_kit()
        gs.panel._tap("pickaxe")
    yield ("alet", kit, 3.0)
    yield (None, s.close_all, .4)
    yield (None, lambda: dunya("creative"), 2.5)
    yield ("yaratici_oyun", lambda: None, 2.5)
    yield ("yaratici_canta", lambda: gs._open_bag(), 3.0)
    yield (None, s.close_all, .4)

    def bos():
        dunya("infinite")
        inv = gs.game.inventory
        for i in range(len(inv.slots)):
            inv.slots[i] = None
        for i, q in enumerate((("wood", 40), ("stone", 40), ("fiber", 40), ("cloth", 20), ("coal", 20))):
            inv.slots[i] = list(q)
    yield (None, bos, 2.0)
    yield (None, lambda: gs._open_bag(), .6)
    yield ("elle", lambda: gs.panel._open_craft(), 3.2)

    def dok():
        from game.items import RECIPES
        r = [q for q in (RECIPES.values() if isinstance(RECIPES, dict) else RECIPES) if not (q.get("station") if isinstance(q, dict) else 0)]
        print("ELLE", len(r), sorted({str(q.get("out")) for q in r}))
    yield (None, dok, .1)


@scene("ba_yeni")
def _yeni(s):
    from ui.panels5 import CharacterPanel, ProfileScreen
    from ui.cheats38 import CheatsPanel
    st = {}

    def bas():
        tema(s)
        s.set_setting("look", None)
        s.goto("enter")
        s.sm.get_screen("enter").set_only("new")
    yield ("yeni_dunya", bas, 3.5)

    def kar():
        st["p"] = CharacterPanel(ProfileScreen(s))
        st["p"].open()
    yield ("karakter", kar, 3.0)
    yield ("kisilik", lambda: st["p"].open_pick("trait"), 2.9)

    def hile():
        s.close_all()
        tema(s)
        fill(s.world("infinite", seed=12345))
    yield (None, hile, 2.0)
    yield ("hile", lambda: s.game_screen.open_panel(CheatsPanel(s.game_screen)), 3.0)
    yield ("hile_son", lambda: _asagi(), 2.8)


def _asagi():
    from kivy.core.window import Window
    from kivy.uix.scrollview import ScrollView

    def ara(w):
        if isinstance(w, ScrollView) and w.width > 300:
            w.scroll_y = 0
        for c in w.children:
            ara(c)
    ara(Window.children[0])


@scene("ba_dugme")
def _dugme(s):
    """Eylem düğmesinin yazısı ve hedef satırı."""
    gs = s.game_screen

    def bas():
        from game.biomes import GRASS
        tema(s)
        g = s.world("infinite", seed=12345)
        fill(g)
        g.time = 0.45
        clear(g, 10, GRASS)
        g.msg = lambda *a, **k: None
        g.messages.clear()
        g.hotbar_index = 0
        g.inventory.slots[0] = None
    yield (None, bas, 2.5)
    for k, el in (("chest", None), ("lever43", None), ("beam_sensor", None), ("bedroll", None), ("camp_bed", None), ("wall", "iron_hammer"),
                  ("berry_tree", "stone_axe"), ("campfire", None), ("workbench", "stone_pickaxe"), ("sit_log", None)):
        def koy(k=k, el=el):
            g = gs.game
            px, py = int(g.player.x // 32), int(g.player.y // 32)
            old = g.world.obj_at(px + 1, py)
            if old is not None:
                g.world.remove_object(old)
            g.inventory.slots[0] = [el, 1] if el else None
            try:
                g.world.place(k, px + 1, py)
            except Exception as e:
                print("KOY", k, e)
            g.player.dir, g.player.facing = "right", (1, 0)
        yield ("dugme_" + k, koy, 2.9)


@scene("ba_cikis")
def _cikis(s):
    gs = s.game_screen
    for th, md in (("klasik", "klasik"), ("tas", "klasik"), ("parsomen", "klasik"), ("ahsap", "klasik"), ("koyu", "klasik"), ("klasik", "gunduz"),
                   ("klasik", "gece")):
        def a(th=th, md=md):
            s.close_all()
            tema(s, th, md)
            fill(s.world("infinite", seed=12345))
        yield (None, a, 2.0)
        yield ("cikis_%s_%s" % (th, md), lambda: gs._open_bag(), 3.0)
        yield (None, s.close_all, .3)
        yield ("ayar_%s_%s" % (th, md), lambda: s.open_settings(gs), 3.2)


if __name__ == "__main__":
    S4.T.Shots().run()
