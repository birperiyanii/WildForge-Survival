"""1.0.0.4.4 ekran görüntüleri. Kullanım: xvfb-run -s "-screen 0 1560x720x24" python tools/shots_v1044.py (WF_ONLY=...)"""
import os
import time
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
os.environ.setdefault("WF_SHOT_OUT", os.path.join(ROOT, "shots_v1044"))
import shots_v1043 as S43  # noqa: E402

T, give, clear, fill = S43.T, S43.give, S43.clear, S43.fill
T.SC.clear()
scene = T.scene


def bas_birak(x, y):
    """Ekranın (x, y) noktasına gerçek dokunuş: pencereden geçer, en üstteki düğme alır."""
    from kivy.base import EventLoop
    from kivy.input.motionevent import MotionEvent
    W = EventLoop.window

    class T1(MotionEvent):
        def __init__(self):
            super().__init__("dene", id(self) % 99991, {"x": x / (W.width - 1.0), "y": y / (W.height - 1.0)}, is_touch=True, type_id="touch")
            self.profile = ["pos"]

        def depack(self, a):
            self.sx, self.sy = a["x"], a["y"]
            super().depack(a)
    t = T1()
    EventLoop.post_dispatch_input("begin", t)
    EventLoop.post_dispatch_input("end", t)


@scene("carpi")
def _carpi(s):
    """Çıkış düğmesi: köşeli ve cam temalarda çanta, üretim ve ayarlar (WF_THEMES virgüllü)."""
    from ui.panels import CraftPanel
    gs = s.game_screen
    for th in os.environ.get("WF_THEMES", "klasik,tas,liquid").split(","):
        def a(th=th):
            s.set_setting("ui_mode37", "klasik")
            s.set_setting("ui_glass", "off")
            s.set_setting("ui_theme37", th)
        yield (None, a, 1.0)
        yield (None, lambda: fill(s.world("infinite", seed=12345)), 2.5)
        yield ("carpi_canta_" + th, lambda: gs._open_bag(), 1.0)
        yield (None, s.close_all, 0.4)
        yield ("carpi_uretim_" + th, lambda: gs.open_panel(CraftPanel(gs)), 1.2)
        yield (None, s.close_all, 0.4)
        yield ("carpi_ayar_" + th, lambda: s.open_settings(gs), 1.2)
        yield (None, s.close_all, 0.4)


@scene("palet")
def _palet(s):
    """Karakter ekranı renk paleti: Izgara, Spektrum, Kaydırıcı; tek başına Renkler penceresi."""
    st = {}
    th = os.environ.get("WF_THEMES", "liquid")

    def tema():
        s.settings.update(glass_power=0.7, glass_blur=0.6, glass_on=True, blur_on=True, ui_glass_lq="on")
        s.set_setting("ui_glass", os.environ.get("WF_GLASS", "off"))
        s.set_setting("ui_theme37", th)

    def op():
        s.goto("enter")
        s.set_setting("look", None)
        en = s.sm.get_screen("enter")
        en.set_only("new")
        en._create()
        st["p"] = en.char_panel
        st["p"].game.look.update(trait="miner", start_item="map_scrap", gender="female", hair="wavy", shirt="dress", shirt_c=1)
        st["p"].refresh()
    yield (None, tema, .8)
    yield ("palet_izgara_" + th, op, 1.5)
    def kaydir():
        a = st["p"].picker.areas["grid"]
        a.off = 11.0
        a.redraw()
    yield ("palet_kaydir_" + th, kaydir, .4)
    yield ("palet_kiyafet_" + th, lambda: st["p"].show_tab("cloth"), .5)
    yield (None, lambda: st["p"].show_tab("head"), .2)
    yield ("palet_spektrum_" + th, lambda: st["p"].picker.show_tab("spectrum"), .5)
    yield ("palet_kaydirici_" + th, lambda: st["p"].picker.show_tab("sliders"), .5)

    def tek():
        from ui.colorpicker import RenklerPanel
        st["p"].dismiss()
        RenklerPanel(color=(.2, .4, .8, 1)).open()
    yield ("palet_tek_" + th, tek, .8)


@scene("cam")
def _cam(s):
    """Cam ayarları: her değer, aç/kapat, tema ve kalite değişimi; her adımda kopya sayısı ve çizim hatası yazılır."""
    from ui.v1043_glass import Shot, STATE
    from ui.frontend import OptionsPanel
    gs, n = s.game_screen, {"g": 0, "e": 0}
    og, lc = Shot.grab, s.log_crash
    Shot.grab = lambda q, now: (n.__setitem__("g", n["g"] + 1), og(q, now))[1]
    s.log_crash = lambda t: (n.__setitem__("e", n["e"] + 1), lc(t))

    def bas():
        for k, v in dict(glass_power=0.7, glass_blur=0.6, glass_on=True, blur_on=True, ui_glass_lq="on", ui_glass="off", ui_mode37="klasik").items():
            s.set_setting(k, v)
        s.set_setting("ui_theme37", os.environ.get("WF_THEMES", "liquid"))
        fill(s.world("infinite", seed=12345))
    yield (None, bas, 2.5)

    def ac():
        p = OptionsPanel(s, gs)
        p.show("look")
        p.open()
        p.scroll.scroll_y = 0.77
        n["p"] = p
    tabs = [t[0] for t in OptionsPanel.TABS]
    print("SEKMELER", tabs)
    yield ("cam_oyun", lambda: None, .3)
    adim = [("ayar", {}), ("guc100", {"glass_power": 1.0}), ("guc100_blur0", {"blur_on": False}), ("guc20_blur0", {"glass_power": 0.2}),
            ("ikisi_kapali", {"glass_on": False}), ("yalniz_blur", {"blur_on": True, "glass_blur": 0.6}), ("blur100", {"glass_blur": 1.0}), ("blur20", {"glass_blur": 0.2}),
            ("mat", {"ui_glass_lq": "off"}), ("geri", {"ui_glass_lq": "on", "glass_on": True, "glass_power": 0.7, "glass_blur": 0.6})]
    yield ("cam_canta", lambda: gs._open_bag(), .8)
    yield (None, s.close_all, .3)
    yield (None, ac, .8)
    for nm, kv in adim:
        yield ("cam_" + nm, lambda kv=kv: [s.set_setting(k, v) for k, v in kv.items()], .5)
        yield (None, lambda nm=nm: print("CAM", nm, "kopya", n["g"], "hata", n["e"], {k: STATE[k] for k in ("on", "power", "blur", "hud", "mat", "failed")}), .05)


@scene("tus")
def _tus(s):
    """Tuş düzenleyici: tek düğme ve ayrı düğmeler."""
    gs = s.game_screen

    def bas(bm):
        s.set_setting("ui_theme37", os.environ.get("WF_THEMES", "liquid"))
        s.set_setting("layout", None)
        s.set_setting("hud_hidden", [])
        s.set_setting("hud_added", [])
        s.set_setting("button_mode", bm)
        fill(s.world("infinite", seed=12345))
    for bm in ("single", "split"):
        yield (None, lambda bm=bm: bas(bm), 2.5)
        yield ("tus_oyun_" + bm, lambda: None, .3)
        yield (None, lambda: gs.edit_layout(), .8)
        yield ("tus_" + bm, lambda: None, .4)

        def sec():
            gs.edit.sel = "dodge" if bm == "split" else "act"
            gs.edit._sync()
        yield ("tus_sec_" + bm, sec, .4)

        def liste():
            from ui.v1044_show import ShowList
            ShowList(gs.edit)
        yield ("tus_liste_" + bm, liste, .6)
        yield (None, lambda: gs.edit._done(False), .4)


@scene("canta")
def _canta(s):
    """Çanta: Taşı, Yaratıcı düğmesi; Alet ve İhtiyaç ile Ekipman'da Taşı; sürükleme gerçek dokunuşla."""
    from kivy.base import EventLoop
    from kivy.input.motionevent import MotionEvent

    class UT(MotionEvent):
        """Gerçek dokunuş gibi yol izleyen deneme dokunuşu."""
        num = [0]

        def __init__(self, x, y):
            self.num[0] += 1
            W = EventLoop.window
            super().__init__("dene", self.num[0], {"x": x / (W.width - 1.0), "y": y / (W.height - 1.0)}, is_touch=True, type_id="touch")
            self.profile = ["pos"]

        def depack(self, a):
            self.sx, self.sy = a["x"], a["y"]
            super().depack(a)

        def touch_down(self):
            EventLoop.post_dispatch_input("begin", self)

        def touch_move(self, x, y):
            W = EventLoop.window
            self.move({"x": x / (W.width - 1.0), "y": y / (W.height - 1.0)})
            EventLoop.post_dispatch_input("update", self)

        def touch_up(self):
            EventLoop.post_dispatch_input("end", self)
    from kivy.core.window import Window
    from ui.v1043_inv import KitWindow
    from ui.v1043_slots import LIVE
    gs = s.game_screen
    n = {}

    def bas(mode, names):
        s.set_setting("ui_theme37", os.environ.get("WF_THEMES", "klasik"))
        s.set_setting("inv_names", names)
        g = s.world(mode, seed=12345)
        fill(g)
        gs._open_bag()
        n["p"] = gs.panel

    def sec(it):
        inv = gs.game.inventory
        n["p"].sel = next(i for i, q in enumerate(inv.slots) if q and q[0] == it)
        n["p"].refresh()

    def ghosts():
        return len([w for w in Window.children if w.__class__.__name__ == "Widget"])
    yield (None, lambda: bas("creative", True), 2.5)
    yield ("canta_yaratici", lambda: None, .4)
    yield (None, s.close_all, .4)
    yield (None, lambda: bas("infinite", False), 2.5)
    yield ("canta_kare", lambda: sec("diamond_pickaxe"), .5)
    yield (None, s.close_all, .4)
    yield (None, lambda: bas("infinite", True), 2.5)
    yield ("canta_sec", lambda: sec("diamond_pickaxe"), .5)
    yield ("canta_tasindi", lambda: (n["p"]._move(), print("TASI kit", gs.game.kit_get("pickaxe"))), .5)

    def zirh():
        g = gs.game
        it = next(q[0] for q in g.inventory.slots if q and g.equip_slot_for(q[0]))
        sec(it)
        n["p"]._move()
        print("TASI ekipman", it, [k for k, v in g.equipment.items() if v])
    yield (None, zirh, .4)
    yield (None, lambda: n["p"]._open_kit(), .7)
    yield ("canta_alet", lambda: gs.panel._tap("pickaxe"), .5)
    yield (None, lambda: (gs.panel._take(), print("GERI kit", gs.game.kit_get("pickaxe"), gs.game.inventory.count("diamond_pickaxe"))), .3)

    def dokun(two=False):
        g, p, u = gs.game, gs.panel, n["p"]
        i = next(i for i, q in enumerate(g.inventory.slots) if q and q[0] == "diamond_pickaxe")
        sv = next(q for q in u.slots if q.index == i)
        if not p.collide_point(sv.center_x, sv.center_y):
            a = sv
        else:                                             # pencerenin altında kaldıysa kenardaki boş yuvaya al
            a = next(q for q in u.slots if not p.collide_point(q.center_x, q.center_y) and not g.inventory.slots[q.index])
            g.inventory.swap(i, a.index)
            u.refresh()
        b = p.eq_slots["pickaxe"]
        t = n["t"] = UT(a.center_x, a.center_y)
        t.touch_down()
        for k in range(1, 8):
            t.touch_move(a.center_x + (b.center_x - a.center_x) * k / 7.0, a.center_y + (b.center_y - a.center_y) * k / 7.0)
        print("SURUKLE gölge", len(LIVE), ghosts())
        if two:
            t2 = UT(a.center_x, a.center_y)
            t2.touch_down()
            t2.touch_up()
            print("IKINCI PARMAK gölge", len(LIVE), ghosts())
    yield ("canta_surukle", dokun, .1)
    yield (None, lambda: (n["t"].touch_up(), print("BIRAK kit", gs.game.kit_get("pickaxe"), "gölge", len(LIVE), ghosts())), .4)
    yield (None, lambda: (gs.panel._tap("pickaxe"), gs.panel._take()), .3)
    yield (None, lambda: dokun(True), .2)
    yield (None, lambda: (n["t"].touch_up(), print("BIRAK2 gölge", len(LIVE), ghosts())), .3)
    yield (None, lambda: (gs.panel._tap("pickaxe"), gs.panel._take()), .3)
    yield (None, lambda: dokun(), .1)
    yield (None, s.close_all, .9)
    yield (None, lambda: print("PENCERE KAPANDI gölge", len(LIVE), ghosts()), .1)
    yield (None, lambda: (gs._open_bag(), n.__setitem__("p", gs.panel), n["p"]._open_equipment()), .7)

    def ek():
        k = next(k for k, v in gs.game.equipment.items() if v)
        gs.panel._tap(k)
        n["k"] = k
    yield ("canta_ekipman", ek, .5)
    yield (None, lambda: (gs.panel._unequip(), print("GERI ekipman", gs.game.equipment[n["k"]])), .3)


@scene("yeni")
def _yeni(s):
    """Yeni Dünya penceresi, kişilik penceresi (seçimsiz ve seçimli), Hileler, Oynanış Ayarları."""
    from ui.panels5 import CharacterPanel, ProfileScreen
    from ui.cheats38 import CheatsPanel
    st = {}

    def bas():
        s.set_setting("ui_theme37", os.environ.get("WF_THEMES", "klasik"))
        s.set_setting("look", None)
        s.goto("enter")
        s.sm.get_screen("enter").set_only("new")
    yield ("yeni_dunya", bas, 1.2)

    def kar():
        st["p"] = CharacterPanel(ProfileScreen(s))
        st["p"].open()
    yield ("yeni_karakter", kar, 1.0)
    yield ("yeni_kisilik", lambda: st["p"].open_pick("trait"), .8)

    def pk():
        from kivy.core.window import Window
        return next(w for w in Window.children if type(w).__name__ == "PickPanel")
    yield ("yeni_kisilik_sec", lambda: pk().focus_on("miner"), .5)
    yield (None, lambda: (pk().focus_on(None), pk().choose(), print("KISILIK", repr(st["p"].game.look["trait"]))), .5)
    yield (None, lambda: (st["p"].save_and_play(), print("BASLADI", st["p"].done44, s.sm.get_screen("enter")._need_character(lambda: 0))), .5)
    yield (None, lambda: fill(s.world("infinite", seed=12345)), 2.0)
    yield ("yeni_hile", lambda: s.game_screen.open_panel(CheatsPanel(s.game_screen)), .9)


@scene("uretim")
def _uretim(s):
    """Çantadan açılan Üretim penceresi: bugünkü ve küçülen."""
    from ui.craftpanel import CraftPanel
    gs = s.game_screen

    def bas(sc, zm):
        s.set_setting("ui_theme37", os.environ.get("WF_THEMES", "klasik"))
        s.set_setting("ui_scale", sc)
        CraftPanel.ZOOM = zm
        fill(s.world("infinite", seed=12345))
    yield (None, lambda: bas(1.0, 1.0), 1.5)
    yield (None, lambda: gs._open_bag(), .6)
    yield ("uretim_eski", lambda: gs.panel._open_craft(), 1.2)
    yield (None, lambda: bas(0.9, 0.94), 1.5)
    yield (None, lambda: gs._open_bag(), .6)
    yield ("uretim_yeni", lambda: gs.panel._open_craft(), 1.2)


@scene("sis")
def _sis(s):
    """Görünür sis: sisli hava, Yoğun Sis bölgesi, fenerle, sisli biyom, gece."""
    gs = s.game_screen
    st = {}

    def bas(w):
        s.set_setting("ui_theme37", os.environ.get("WF_THEMES", "liquid"))
        s.set_setting("ui_scale", 0.9)
        fill(s.world("infinite", seed=12345))
        g = gs.game
        g.time = 0.33
        g.weather_override = w
        st["z"] = type(g).zone39
    yield (None, lambda: bas("fog"), 2.0)
    yield ("sis_hava", lambda: gs.view.__dict__.update(_fog44=[0.9, 1.15]), 2.0)

    def bolge():
        g = gs.game
        g.weather_override = ""
        type(g).zone39 = lambda self: "fog"
    yield (None, bolge, 1.0)

    def eski(on):
        import game.v1039.zones as Z
        import ui.v1044_fog as F
        if on:
            st["d"], st["l"] = Z.FOG_DARK, F.level
            gs.tags_lbl.opacity = 0
            Z.FOG_DARK, F.level = 1.9, lambda *a: (0.0, 1.0)
            gs.view.__dict__["_fog44"] = [0.0, 1.0]
        else:
            Z.FOG_DARK, F.level = st["d"], st["l"]
            gs.tags_lbl.opacity = 1
    yield ("sis_eski", lambda: eski(True), 5.0)
    yield (None, lambda: eski(False), 1.0)
    yield ("sis_bolge", lambda: gs.view.__dict__.update(_fog44=[1.0, 0.92]), 2.0)
    yield (None, lambda: setattr(type(gs.game), "_fog_cleared", lambda self: True), 1.0)
    yield ("sis_fener", lambda: gs.view.__dict__.update(_fog44=[0.62, 1.5]), 2.0)

    def bit():
        type(gs.game).zone39 = st["z"]


@scene("yaratici")
def _yaratici(s):
    """Yaratıcı mod: oyun ekranı, çanta, yaratıcı pencerenin bütün sekmeleri."""
    gs = s.game_screen
    from ui.v1044_creative import CreativePanel44 as CreativePanel

    def bas():
        s.set_setting("ui_theme37", os.environ.get("WF_THEMES", "liquid"))
        s.set_setting("ui_scale", float(os.environ.get("WF_UIS", "0.9")))
        s.set_setting("button_mode", "single")
        fill(s.world("creative", seed=12345))
        gs.game.time = 0.45
    yield (None, bas, 2.0)
    yield ("yar_oyun", lambda: None, 1.0)
    yield ("yar_canta", lambda: gs._open_bag(), 1.0)
    yield ("yar_akis", lambda: next(b for b in gs.panel.walk() if getattr(b, "text", "") == "Yaratıcı").dispatch("on_release"), 1.6)
    def cik():
        from ui.v1044_close import CloseButton
        b = next(q for q in gs.panel.walk(restrict=True) if isinstance(q, CloseButton))
        dx, dy = b._off
        bas_birak(*b.to_window(b.x + dx + b.width / 2, b.y + dy + b.height / 2))
    yield ("yar_donus", cik, 1.2)
    yield (None, lambda: print("DONUS", type(gs.panel).__name__), .1)
    yield (None, lambda: gs.panel and gs.panel.dismiss(), .5)
    for t in ("inv", "tools", "time", "life", "gen"):
        yield ("yar_" + t, lambda t=t: (gs.panel and gs.panel.dismiss(animation=False), gs.open_panel(CreativePanel(gs, tab=t))), 4.5)
    yield ("yar_inv2", lambda: gs.panel.show("inv"), 2.5)
    yield ("yar_silah", lambda: gs.panel._pick_cat("weapons"), 3.5)
    yield ("yar_ara", lambda: setattr(gs.panel.search, "text", "kurt"), 1.2)

    def yer():
        gs.game.creative_take("creature:wolf")
        gs.panel.show("tools")
    yield ("yar_yer", yer, 1.0)
    for t in ("paint", "biome", "plant", "raise"):
        yield ("yar_arac_" + t, lambda t=t: (gs.panel.show("tools"), gs.panel._pick_tool(t)), .8)


@scene("dugme")
def _dugme(s):
    """Cam düğmeler ayrıntılı zeminin üstünde (kullanıcının fotoğrafındaki lekeler)."""
    def bas():
        s.set_setting("ui_theme37", "liquid")
        s.set_setting("button_style", "split")
        fill(s.world("infinite", seed=12345))
        g = s.game_screen.game
        for k, v in (("glass_on", True), ("blur_on", True), ("ui_glass_lq", "on"), ("quality", "medium")):
            s.set_setting(k, v)
        g.player.x -= 420
        g.player.y -= 60
    yield (None, bas, 3.0)
    for pw, bl in ((70, 0), (100, 0), (70, 50), (0, 0)):
        def ayar(pw=pw, bl=bl):
            s.set_setting("glass_power", pw / 100.0)
            s.set_setting("glass_blur", bl / 100.0)
            import ui.v1043_glass as G
            print("CAM", {k: v for k, v in G.STATE.items() if not hasattr(v, "canvas")}, s.game_screen.btn_act.__class__.__mro__[:3])
        yield ("dugme_%d_%d" % (pw, bl), ayar, .8)


@scene("devre")
def _devre(s):
    """Devre penceresi örneği: Işın Sensörü, Zamanlayıcı, bağlama anı, Kol'un Ayar düğmesi."""
    gs = s.game_screen
    st = {}

    def a():
        s.set_setting("ui_theme37", os.environ.get("WF_THEMES", "liquid"))
        s.set_setting("ui_scale", 0.9)
        fill(s.world("infinite", seed=12345))
    yield (None, a, 2.0)

    def b():
        from game.biomes import GRASS
        from game.v1043 import mech43 as M
        g = gs.game
        g.time = 0.45
        w = g.world
        px, py = int(g.player.x // 32), int(g.player.y // 32)
        clear(g, 13, GRASS)
        for y in range(py - 13, py + 14):
            for x in range(px - 13, px + 14):
                w.set_tile(x, y, GRASS)

        def P(k, x, y, **d):
            o = w.place(k, px + x, py + y)
            o["data"].update(d)
            return o
        st["bs"] = bs = P("beam_sensor", 1, 0, d="right")
        dr, bell, lm = P("blast_door", 4, -2), P("silver_bell", -3, -2), P("lamp", 2, 3)
        P("arrow_launcher", 7, 2, d="left"), P("electric_fence", 6, -1), P("electric_fence", 7, -1)
        st["tm"] = P("timer43", -5, 1, s=1)
        st["ga"], st["lm"] = P("gate_and", -2, 3), lm
        st["lv"] = P("lever43", 0, -1)
        for q in (dr, bell):
            M.link(g, bs, q)
        M.link(g, st["tm"], lm)
        g.inventory.slots[0] = None
        g.hotbar_index = 0
        g.player.dir, g.player.facing = "right", (1, 0)
        g.msg = lambda *a, **k: None
        g.messages.clear()
    yield ("dev_dunya", b, 2.6)

    def kon(sayi, yon):
        g = gs.game
        g.player.dir, g.player.facing = {(1, 0): "right", (0, -1): "down"}[yon], yon

    def dokun(w):
        """Gerçek dokunuş: düğmenin ortasına bas ve bırak."""
        bas_birak(*w.to_window(w.x + w.width / 2.0, w.y + w.height / 2.0))

    def yaz(ad):
        p = gs.panel
        n = [getattr(q[0], "text", "") for q in p.items if getattr(q[0], "text", "")] if p is not None else None
        bs = st["bs"]
        print("DEV", ad, type(p).__name__, n, "bağ", len(bs["data"].get("ln") or ()), "yön", bs["data"].get("d"), "link", gs.view.__dict__.get("link44"))

    def dug(yazi):
        w = next(q[0] for q in gs.panel.items if getattr(q[0], "text", "") == yazi and hasattr(q[0], "on_release"))
        dokun(w)

    def dunya(k):
        v, o = gs.view, st[k]
        bas_birak((o["tx"] * 32 + 16 - v.cam_x) * v.zoom, (o["ty"] * 32 + 16 - v.cam_y) * v.zoom)
    yield (None, lambda: dokun(gs.btn_act), .8)
    yield ("dev_sensor", lambda: yaz("sensör dokunuşu"), .4)
    yield (None, lambda: dug("Çevir"), .5)
    yield (None, lambda: yaz("çevir"), .1)
    yield (None, lambda: [dug("Çevir") for _ in range(1)], .4)
    yield (None, lambda: dug("Ayır"), .5)
    yield (None, lambda: yaz("ayır"), .1)
    yield (None, lambda: dug("Bağla"), .8)
    yield ("dev_bagla", lambda: yaz("bağla"), .5)
    yield (None, lambda: (dunya("lm"), yaz("fenere dokun")), .4)
    yield ("dev_bagla2", lambda: (dunya("ga"), yaz("kapıya dokun")), .5)
    yield (None, lambda: dokun(gs._linkbar44.b), .4)
    yield (None, lambda: yaz("bitti"), .1)
    yield (None, lambda: kon(0, (0, -1)), .6)
    yield ("dev_kol", lambda: print("DEV ayar düğmesi", gs.btn_dev44.opacity, gs.btn_act.text), .3)
    yield (None, lambda: dokun(gs.btn_act), .5)
    yield (None, lambda: print("DEV kol açık", st["lv"]["data"].get("on"), "pencere", gs.panel), .1)
    yield (None, lambda: dokun(gs.btn_dev44), .8)
    yield ("dev_kolpencere", lambda: yaz("kol ayar"), .4)
    yield (None, s.close_all, .4)

    def zam():
        g = gs.game
        g.player.x, g.player.y = (st["tm"]["tx"] - .5) * 32, (st["tm"]["ty"] + .5) * 32
        kon(0, (1, 0))
    yield (None, zam, .8)
    yield (None, lambda: dokun(gs.btn_act), .8)
    yield ("dev_zaman", lambda: yaz("zamanlayıcı"), .4)
    yield (None, lambda: dug("Süre: 2 sn"), .5)
    yield (None, lambda: yaz("süre"), .1)
    yield (None, lambda: dug("Sök"), .6)
    yield (None, lambda: print("DEV söküldü", st["tm"]["id"] not in gs.game.world.objects, "çantada", gs.game.inventory.count("timer43"), gs.panel), .1)



@scene("ana")
def _ana(s):
    """Ana menü ve oyun ekranı, varsayılan ayarlarla."""
    gs = s.game_screen

    def menu():
        s.set_setting("ui_theme37", os.environ.get("WF_THEMES", "liquid"))
        s.set_setting("ui_scale", 0.9)
        s.goto("menu")
    def oyun():
        s.set_setting("ui_theme37", os.environ.get("WF_THEMES", "liquid"))
        s.set_setting("ui_scale", 0.9)
        s.store.list = lambda: [{"id": "x"}]          # kayıtlı dünyası olan oyuncunun gördüğü menü
        g = s.world("infinite", seed=int(os.environ.get("WF_SEED", "12345")))
        g.time = 0.42
        for i, q in enumerate((("iron_sword", 1), ("axe", 1), ("pickaxe", 1), ("shovel", 1), ("wood", 32), ("stone", 24), ("torch", 1), ("berry", 9), ("bandage", 3))):
            from game.items import ITEMS
            g.inventory.slots[i] = list(q) if q[0] in ITEMS else None
        g.hotbar_index = 0
    yield (None, oyun, 9.0)
    yield (None, lambda: (setattr(gs.game, "msg", lambda *a, **k: None), gs.game.messages.clear()), 3.0)
    yield ("ana_oyun", lambda: gs.game.messages.clear(), 1.0)
    yield ("ana_menu", menu, 5.0)



@scene("menu44")
def _menu44(s):
    """Yeni ana menü düzeni, dört oyun adı örneği ve Ayarlar > Modlar (gerçek dokunuşla)."""
    gs, n = s.game_screen, {}
    real = s.store.list
    from game.mods import example_mods

    def hazir(th="liquid"):
        s.set_setting("ui_theme37", os.environ.get("WF_THEMES", th))
        s.set_setting("ui_scale", 0.9)
        s.store.list = lambda: [{"id": "x"}]
        s.goto("menu")
        n["m"] = s.sm.get_screen("menu")
        n["m"].on_pre_enter()

    def logo(i):
        n["m"] = m = s.sm.get_screen("menu")
        m.logo.source = "/tmp/logo/logo44_%d.png" % i
        m.logo.texture.mag_filter = "nearest"

    def yok():
        s.store.list = lambda: []
        s.sm.get_screen("menu").on_pre_enter()

    def bas(w):
        x, y = w.to_window(w.x + w.width / 2.0, w.y + w.height / 2.0)
        bas_birak(x, y)

    def panel():
        from kivy.core.window import Window
        return next(c for c in Window.children if type(c).__name__ == "OptionsPanel")
    yield (None, hazir, 6.0)
    for i in (1, 2, 3, 4):
        yield ("menu_%d" % i, lambda i=i: logo(i), 1.2)
    yield ("menu_yok", yok, 1.2)
    yield (None, lambda: (setattr(s.store, "list", lambda: [{"id": "x"}]), n["m"].on_pre_enter()), .5)
    for m in example_mods()[:3]:
        s.mod_store.install(m)
    yield (None, lambda: bas(n["m"].main_btns["settings"]), 2.0)
    yield (None, lambda: panel().show("mods"), 1.5)
    yield ("mod_installed", lambda: None, 1.0)
    for k in ("catalog", "sources", "ai", "guide"):
        yield ("mod_" + k, lambda k=k: bas(panel()._mods44.sec_btns[k]), 1.5)

    def kaldir():
        p = panel()
        p._mods44.show("installed")
    yield (None, kaldir, 1.0)

    def kaldir2():
        p = panel()
        b = [w for w in p.body.walk() if getattr(getattr(w, "lbl", None), "text", "") == "Kaldır"]
        p.scroll.scroll_to(b[0], animate=False)
        from kivy.clock import Clock
        print("MOD once", len(b)); Clock.schedule_once(lambda dt: bas(b[0]), .3)
    yield (None, kaldir2, 1.0)

    def say():
        p = panel()
        print("MOD sonra", len([w for w in p.body.walk() if getattr(getattr(w, "lbl", None), "text", "") == "Kaldır"]), p._mods44.status.text)
        bas(p.tab_btns["beta"])
    yield (None, say, 1.0)
    yield ("mod_ses", lambda: print("MOD ses", panel().tab, panel()._mods44.bar.parent), .5)
    yield (None, lambda: panel()._on_search("örnek"), 1.0)
    yield ("mod_ara", lambda: None, .5)
    yield (None, lambda: panel().dismiss(), 1.0)
    yield (None, lambda: s.world("infinite", seed=12345), 8.0)
    yield (None, lambda: s.open_settings(gs), 1.5)
    yield ("mod_oyunda", lambda: panel().show("mods"), 1.5)



@scene("ad44")
def _ad44(s):
    """Oyun adının göründüğü yerler: ana menü, yükleme ekranı, Oyun Hakkında."""
    yield (None, lambda: (s.set_setting("ui_scale", 0.9), s.goto("menu")), 4.0)
    yield ("ad_menu", lambda: None, 1.0)
    yield ("ad_hakkinda", lambda: s.goto("about"), 2.0)
    yield ("ad_yukleme", lambda: s.goto("loading"), 2.0)



@scene("isik44")
def _isik44(s):
    """Sonsuz Fener, başa takılan Madenci Feneri, Aydınlatma yuvası ve siste görüş."""
    gs, n = s.game_screen, {}
    from game.v1038_kit import KIT_INDEX

    def kur():
        s.set_setting("ui_theme37", os.environ.get("WF_THEMES", "liquid"))
        s.set_setting("ui_scale", 0.9)
        s.world("infinite", seed=int(os.environ.get("WF_SEED", "12345")))
        g = gs.game
        g.rules["day_cycle"] = True
        g.msg = lambda *a, **k: None
        for o in [o for o in g.world.objects_near(g.player.x, g.player.y, 60)] if hasattr(g.world, "objects_near") else []:
            g.world.remove_object(o)
        n["z"] = type(g).zone39
        for i, q in enumerate((["torch", 1, 240], ["endless_lantern", 1], ["miner_lantern", 1])):
            g.inventory.slots[i] = q
        g.hotbar_index = 5

    def el(i, bas=False):
        g = gs.game
        g.hotbar_index = i
        g.equipment["head"] = ["miner_lantern", 1] if bas else None
        g.player.dir = "down"
        g.messages.clear()
        gs.view.__dict__.pop("_fog44", None)
        print("ISIK", g.player_light(), "z", gs.view.zoom, "px", (g.player.x - gs.view.cam_x) * gs.view.zoom, (g.player.y - gs.view.cam_y) * gs.view.zoom, flush=True)
    yield (None, kur, 3.0)

    def zaman(t):
        gs.game.time = t
    yield (None, lambda: zaman(0.98), 1.0)
    for nm, i in (("bos", 5), ("mesale", 0), ("sonsuz", 1)):
        yield ("gece_" + nm, lambda i=i: el(i), 1.6)
    yield (None, lambda: zaman(0.5), 1.0)
    yield ("gunduz_sonsuz", lambda: el(1), 1.6)
    yield (None, lambda: setattr(type(gs.game), "zone39", lambda self: "fog"), .5)
    for nm, i in (("bos", 5), ("mesale", 0), ("sonsuz", 1)):
        yield ("sis_" + nm, lambda i=i: el(i), 2.0)
    yield (None, lambda: setattr(type(gs.game), "zone39", n["z"]), .5)

    def pencere(k):
        g = gs.game
        g.kit.slots[KIT_INDEX["light"]] = ["endless_lantern", 1]
        g.equipment["head"] = ["miner_lantern", 1]
        from ui.v1043_inv import KitWindow
        from ui.equip38 import EquipmentWindow
        gs.open_panel((KitWindow if k == "kit" else EquipmentWindow)(gs))
    yield ("p_kit", lambda: pencere("kit"), 1.5)
    yield (None, lambda: s.close_all(), .5)
    yield ("p_ekipman", lambda: pencere("ek"), 1.5)
    yield (None, lambda: s.close_all(), .5)

    def yon(d):
        el(1, True)
        gs.game.player.dir = d
        gs.game.player.facing = {"down": (0, -1), "up": (0, 1), "left": (-1, 0), "right": (1, 0)}[d]
    yield (None, lambda: gs.game.kit.slots.__setitem__(KIT_INDEX["light"], None), .2)
    for d in ("down", "up", "left", "right"):
        yield ("yon_" + d, lambda d=d: yon(d), .5)
        yield ("el_" + d, lambda d=d: (yon(d), gs.game.equipment.__setitem__("head", None), setattr(gs.game, "time", 0.5)), .5)
        yield ("bas_" + d, lambda d=d: (yon(d), setattr(gs.game, "hotbar_index", 5)), .5)

    def maden():
        g = gs.game
        g.change_depth(1, int(g.player.x // 32), int(g.player.y // 32), portal="crane")
    yield (None, maden, 5.0)
    for nm, i, b in (("bos", 5, False), ("mesale", 0, False), ("madenci", 5, True), ("sonsuz", 1, False)):
        yield ("maden_" + nm, lambda i=i, b=b: el(i, b), 1.6)



@scene("kapat44")
def _kapat44(s):
    """Liquid Glass'ta yeri kayan çıkış düğmesi gerçek dokunuşla kapatıyor mu (yeni yerin dört yanı ve ortası)."""
    gs = s.game_screen

    def kur():
        s.set_setting("ui_theme37", "liquid")
        s.set_setting("ui_scale", 0.9)
        fill(s.world("infinite", seed=12345))
    yield (None, kur, 3.0)
    from ui.v1043_inv import KitWindow
    from ui.equip38 import EquipmentWindow
    from ui.frontend import OptionsPanel
    from ui.v1043_calendar import CalendarPanel
    for nm, mk in (("kit", lambda: KitWindow(gs)), ("ekipman", lambda: EquipmentWindow(gs)), ("takvim", lambda: CalendarPanel(gs)), ("ayar", lambda: OptionsPanel(s))):
        for fx, fy in ((.5, .5), (.05, .5), (.95, .5), (.5, .95)):
            st = {}

            def ac(mk=mk, st=st):
                st["w"] = mk()
                st["w"].open()

            def bas(st=st, fx=fx, fy=fy):
                from ui.v1044_close import CloseButton
                b = next(q for q in st["w"].walk(restrict=True) if isinstance(q, CloseButton))
                dx, dy = b._off
                bas_birak(*b.to_window(b.x + dx + b.width * fx, b.y + dy + b.height * fy))

            def bak(st=st, nm=nm, fx=fx, fy=fy):
                print("KAPAT", nm, fx, fy, "kapandi" if st["w"].parent is None else "ACIK KALDI", flush=True)
                s.close_all()
            yield (None, ac, .7)
            yield (None, bas, .7)
            yield (None, bak, .2)



@scene("yardene")
def _yardene(s):
    """Yaratıcı penceresinin her düğmesi gerçek dokunuşla ve tek basışta çalışıyor mu."""
    gs = s.game_screen
    ok = lambda n, v: print("YAR", "TAMAM" if v else "HATA", n, flush=True)

    def bas(b):
        bas_birak(*b.to_window(b.x + b.width / 2.0, b.y + b.height / 2.0))

    def bul(t):
        return next(q for q in gs.panel.walk(restrict=True) if getattr(q, "text", "") == t and hasattr(q, "on_release"))

    def kur():
        s.set_setting("ui_theme37", "liquid")
        s.set_setting("ui_scale", 0.9)
        fill(s.world("creative", seed=12345))
    yield (None, kur, 3)
    yield (None, lambda: gs.open_creative(), 5)
    from game import creative as CR
    for cid, nm in CR.CATEGORIES:
        yield (None, lambda c=cid: bas(gs.panel.cat_btns[c]), .5)
        yield (None, lambda c=cid: ok("kategori " + c, gs.panel.cat == c and gs.panel.tiles), .05)
    yield (None, lambda: bas(gs.panel.cat_btns["weapons"]), 3)
    st = {}
    yield (None, lambda: bas(gs.panel.tiles[8]), .4)
    yield (None, lambda: (ok("yuva seç", gs.panel.sel == gs.panel.tiles[8].entry), st.update(i=gs.panel.sel[3], n=gs.game.inventory.count(gs.panel.sel[3])), bas(bul("1 Adet Al"))), .5)
    yield (None, lambda: ok("1 Adet Al", gs.game.inventory.count(st["i"]) == st["n"] + 1), .05)
    yield (None, lambda: bas(bul("Çantayı Boşalt")), .5)
    yield (None, lambda: ok("Çantayı Boşalt", not any(gs.game.inventory.slots)), .05)
    yield (None, lambda: bas(gs.panel.tab_btns["tools"]), .8)
    for tid, nm, ic, area in CR.TOOLS:
        yield (None, lambda t=tid: bas(gs.panel.tool_btns[t]), .5)
        yield (None, lambda t=tid: ok("araç " + t, gs.panel.pending_tool == t), .05)
    yield (None, lambda: bas(gs.panel.tool_btns["biome"]), .6)
    yield (None, lambda: bas(gs.panel.opt_btns[("biome", "desert")]), .4)
    yield (None, lambda: ok("biyom seç", gs.game._cr()["biome"] == "desert"), .05)
    yield (None, lambda: bas([b for b in gs.panel._ta if getattr(b, "text", "") == "+"][0]), .4)
    yield (None, lambda: ok("alan +", gs.game._cr()["radius"] == 2 and gs.panel.radius_val.text == "5x5"), .05)
    yield (None, lambda: bas([b for b in gs.panel._ta if getattr(b, "text", "") == "−"][1]), .4)
    yield (None, lambda: ok("sertlik -", gs.game._cr()["hardness"] == 90 and abs(gs.panel.slider.value - 90) < 1), .05)
    yield (None, lambda: bas(gs.panel.btn_confirm), .8)
    yield (None, lambda: ok("Seçimi Onayla", gs.panel is None and gs.game._cr()["tool"] == "biome"), .05)
    yield (None, lambda: gs.open_creative("tools"), 1.5)
    yield (None, lambda: bas(gs.panel.btn_defaults), .6)
    yield (None, lambda: ok("Varsayılana Dön", gs.game._cr()["radius"] == 1 and gs.panel.pending_tool == "place"), .05)
    yield (None, lambda: bas(gs.panel.tab_btns["time"]), .6)
    from ui.v1044_creative import TIMES, Tile

    def tile(t):
        return next(q for q in gs.panel.walk(restrict=True) if isinstance(q, Tile) and q.lbl.text == t)
    for kk, nm, ic in TIMES:
        yield (None, lambda nm=nm: bas(tile(nm)), .5)
        yield (None, lambda nm=nm, kk=kk: ok("zaman " + nm, getattr(gs.game, "time_frozen", False) if kk == "freeze" else kk == "normal" and not gs.game.time_frozen
                                              or abs(gs.game.time - CR.TIME_PRESETS.get(kk, 9)) < .03), .05)
    for wid, nm in CR.WEATHER_PRESETS:
        yield (None, lambda nm=nm: bas(tile(nm)), .4)
        yield (None, lambda nm=nm, w=wid: ok("hava " + nm, gs.game.weather_override == w), .05)
    yield (None, lambda: bas(gs.panel.tab_btns["life"]), .8)
    yield (None, lambda: (st.update(n=len(gs.panel._nearby()[0])), bas(bul("Evcilleştir"))), .8)
    yield (None, lambda: ok("Evcilleştir", any(a.pet for a in gs.panel._nearby()[0])), .05)
    yield (None, lambda: (st.update(n=len(gs.panel._nearby()[0])), bas(bul("Kaldır"))), .5)
    yield (None, lambda: ok("Kaldır", len(gs.panel._nearby()[0]) < st["n"]), .05)
    yield (None, lambda: bas(bul("Yeni NPC Ekle")), 1.5)
    yield (None, lambda: ok("Yeni NPC Ekle", gs.panel.tab == "inv" and gs.panel.cat == "npcs"), .05)
    yield (None, lambda: bas(bul("Yerleştir")), .8)
    yield (None, lambda: ok("Yerleştir", gs.panel is None and (gs.game._cr()["pick"] or "").startswith("npc:")), .05)
    yield (None, lambda: gs.open_creative("gen"), 1.5)
    yield (None, lambda: bas(bul("Uçuşu Aç")), .8)
    yield (None, lambda: ok("Uçuşu Aç", gs.game.fly and bul("Uçuşu Kapat")), .05)
    yield ("yardene_son", lambda: None, .5)



def yapi_bul(w, kind, b, n=14):
    """Verilen biyomdaki ilk tapınak / dev yapı planı."""
    from game.v1042 import sites as SS, temples as T
    prov = next(q for q in SS.PROVIDERS if q[0] == kind)
    for r in range(n):
        for cx in range(-r, r + 1):
            for cy in range(-r, r + 1):
                if max(abs(cx), abs(cy)) != r:
                    continue
                p = SS.plan(w, kind, cx, cy)
                if p and b in (p["b"], p.get("giant"), T.THEME_OF.get(p["b"]) if kind == "temple" else 0):
                    return p


@scene("tapinak")
def _tapinak(s):
    """Tapınakların ve dev yapıların dıştan görünüşü (WF_YAPI=temple:green_forest,...)."""
    gs = s.game_screen

    def bas():
        s.set_setting("ui_theme37", "liquid")
        s.world("creative", seed=int(os.environ.get("WF_SEED", "12345")))
        gs.game.time = 0.45
        gs.game.time_frozen = True
    yield (None, bas, 2.0)
    for q in os.environ.get("WF_YAPI", "temple:green_forest").split(","):
        kind, b = q.split(":")

        def git(kind=kind, b=b):
            g = gs.game
            p = yapi_bul(g.world, kind, b)
            print("YAPI", kind, b, p and p["name"], p and p["bbox"], flush=True)
            if p is None:
                return
            g.creative_set_weather("")
            e = -14 if kind == "temple" else p["bbox"][1] - p["c"][1]
            g.player.x, g.player.y = (p["c"][0] + float(os.environ.get("WF_DX", "2")) + .5) * 32, (p["c"][1] + e - float(os.environ.get("WF_DY", "2.5"))) * 32
            g.fly = True
            if os.environ.get("WF_ICERI"):
                g.player.x, g.player.y = (p["c"][0] + .5) * 32, (p["c"][1] - 11 + .5) * 32
            if os.environ.get("WF_GIZLI"):
                from ui.hud2 import HIDEABLE
                s.set_setting("hud_hidden", sorted(k[0] if isinstance(k, (tuple, list)) else k for k in HIDEABLE))
                gs.joy.opacity = 0
            z = os.environ.get("WF_ZOOM")
            if z:
                g.player.x, g.player.y = (p["c"][0] + .5) * 32, (p["c"][1] - 2) * 32
                gs.view.zoom = float(z)
                g.player.x += 32 * 16
        yield (None, koylu_git, 4.0)
        yield ("tap_%s_%s" % (kind, b), lambda: None, 1.0)



@scene("ackapat")
def _ackapat(s):
    """Aç/Kapat: her parça gerçek dokunuşla kapanır, ekrandan gider, yeniden dokununca döner."""
    import ui.v1044_show as V
    from kivy.core.window import Window
    gs = s.game_screen
    st = {"ok": 0, "bad": []}

    def bas():
        s.set_setting("ui_theme37", os.environ.get("WF_THEMES", "liquid"))
        s.set_setting("hud_hidden", [])
        s.set_setting("hud_added", [])
        s.world("normal", seed=12345)
        g = gs.game
        g.time = 0.45
        g.player.x += 64
    yield (None, bas, 3.0)

    def dur(k):
        """Parça ekranda mı (dokunulabilir, görünür)?"""
        w = V._parts(gs).get(k) or gs.controls.get(k)
        if k.startswith("f_"):
            return k[2:] in gs.combat_controls.btns
        if k == "build":
            return gs.btn_build.parent is not None and gs.btn_build.opacity > 0
        if k in ("tut", "caps", "fps") and V.is_on(s, k) is False:
            return bool(w.text)                             # kapalıyken yazısı boş
        if w is None:
            return None
        return w.get_root_window() is not None and w.x > -5000 and not (w.disabled and w.opacity == 0)
    yield (None, lambda: gs.edit_layout(), 1.0)
    yield (None, lambda: V.ShowList(gs.edit), 1.2)
    yield ("ak_liste1", lambda: None, .3)
    yield (None, lambda: setattr(gs.edit.keys43 if hasattr(gs.edit, "keys43") and gs.edit.keys43 else st, "x", 0) if False else None, .1)

    def pencere():
        from kivy.uix.modalview import ModalView
        return next(w for w in Window.children if isinstance(w, ModalView))

    def sv():
        from kivy.uix.scrollview import ScrollView
        return next(w for w in pencere().walk() if isinstance(w, ScrollView))
    yield (None, lambda: setattr(sv(), "scroll_y", 0), .6)
    yield ("ak_liste2", lambda: None, .3)
    keys = list(V.KEYS) + list(V.fight_keys(s)) + list(V.INFO)

    def dugme(k):
        return next(w for w in pencere().walk() if getattr(w, "text", "").startswith(V.label(k) + ": ") and hasattr(w, "restyle") and
                    (w.parent.children.index(w) >= 0))
    for k in keys:
        for son in (0, 1):
            def kay(k=k):
                sv().scroll_to(dugme(k), padding=30, animate=False)

            def dokun(k=k, son=son):
                b = dugme(k)
                st["on0"] = V.is_on(s, k)
                x, y = b.to_window(b.center_x, b.center_y)
                bas_birak(x, y)

            def bak(k=k, son=son):
                on = V.is_on(s, k)
                if on == st["on0"]:
                    st["bad"].append((k, "değişmedi"))
                    return
                yz = dugme(k).text
                if not yz.endswith("Açık" if on else "Kapalı"):
                    st["bad"].append((k, "yazı", yz))
                    return
                st["ok"] += 1
            yield (None, kay, .12)
            yield (None, dokun, .12)
            yield (None, bak, .05)
    yield (None, lambda: print("AK dokunma tamam", st["ok"], "/", 2 * len(keys), st["bad"], flush=True), .1)
    # düzenleyici kapalıyken her biri ekrandan gidiyor mu
    yield (None, lambda: (pencere().dismiss(), gs.edit._done(False)), 1.0)
    st2 = {"bad": [], "n": 0}
    for k in keys:
        def tek(k=k):
            st["d0"], st["o0"] = dur(k), V.is_on(s, k)
            if not st["o0"]:
                V.toggle(s, k)

        def kapa(k=k):
            st["d1"] = dur(k)
            V.toggle(s, k)

        def gor(k=k):
            d = dur(k)
            st2["n"] += 1
            if d:
                st2["bad"].append((k, "kapandı ama duruyor"))
            V.toggle(s, k)

        def geri(k=k):
            d = dur(k)
            if d != st["d1"]:
                st2["bad"].append((k, "geri gelmedi", st["d1"], d))
            if not st["o0"]:
                V.toggle(s, k)
        yield (None, tek, .1)
        yield (None, kapa, .1)
        yield (None, gor, .1)
        yield (None, geri, .05)
    yield (None, lambda: print("AK ekran", st2["n"], st2["bad"], flush=True), .1)
    yield ("ak_oyun_acik", lambda: None, .5)

    def birkac():
        for k in ("minimap", "coords", "clock", "run", "status", "cond", "hint", "msg", "tut"):
            if V.is_on(s, k):
                V.toggle(s, k)
    yield (None, birkac, 1.0)
    yield ("ak_oyun_kapali", lambda: None, .5)
    yield (None, lambda: gs.edit_layout(), 1.2)
    yield ("ak_duzen", lambda: None, .5)

    def dev():
        gs.edit._done(False)
        from ui.frontend import OptionsPanel
        p = OptionsPanel(s, gs)
        p.open()
        p.show("controls") if hasattr(p, "show") else None
        st["p"] = p
    yield (None, dev, 1.5)

    def in_():
        from kivy.uix.scrollview import ScrollView
        b = st["p"].hud_btns["minimap"]
        w = b
        while w is not None and not isinstance(w, ScrollView):
            w = w.parent
        w.scroll_to(b, animate=False)
        print("AK ayar yazısı:", b.text, flush=True)
    yield (None, in_, .6)
    yield ("ak_ayar", lambda: None, .4)



@scene("catialti")
def _catialti(s):
    """Çatının dışarı taşan kısmının altında / yapının arkasında: oyuncu ve çevresi görünür mü (eski, yeni)."""
    gs = s.game_screen

    def bas():
        s.set_setting("ui_theme37", "liquid")
        s.world("creative", seed=int(os.environ.get("WF_SEED", "12345")))
        gs.game.time = 0.45
        gs.game.time_frozen = True
        from ui.hud2 import HIDEABLE
        s.set_setting("hud_hidden", sorted(k[0] if isinstance(k, (tuple, list)) else k for k in HIDEABLE))
        gs.joy.opacity = 0
    yield (None, bas, 2.0)
    for q in os.environ.get("WF_YAPI", "giant:agac,giant:mantar,temple:kok,temple:buz,giant:kristal").split(","):
        kind, b = q.split(":")

        def git(yer, kind=kind, b=b):
            g = gs.game
            p = yapi_bul(g.world, kind, b)
            roof = p["roof"]
            cx = p["c"][0]
            if yer == "arka":
                y = max(c[1] for c in roof if c[0] == cx) + 1
                g.player.x, g.player.y = (cx + .5) * 32, (y + .35) * 32
            else:                                             # yan kenar: yaprak, saçak taşması
                y = p["c"][1]
                x = max(c[0] for c in roof if c[1] == y) + 1
                g.player.x, g.player.y = (x + .4) * 32, (y + .5) * 32
            g.fly = True
            print("YER", kind, b, yer, g.player.x // 32, g.player.y // 32, flush=True)
            for i, k in enumerate(("rabbit", "deer")):
                from game.entities import Animal
                a = Animal(k, g.player.x + 46 - 92 * i, g.player.y + 4, g.rng)
                a.update = lambda *q, **w: None
                g.animals.animals.append(a)
        for yer in os.environ.get("WF_YER", "arka,yan").split(","):
            yield (None, lambda yer=yer, git=git: git(yer), 4.0)
            yield ("ca_%s_%s" % (b, yer), lambda: None, .6)

    if not os.environ.get("WF_EV"):
        return

    def ev():
        g = gs.game
        w = g.world
        g.player.x, g.player.y = 30.5 * 32, 30.5 * 32
        w.ensure_chunks(g.player.x, g.player.y, 3, 4, budget=99)
        for y in range(24, 36):
            for x in range(20, 42):
                o = w.obj_at(x, y)
                if o:
                    w.remove_object(o)
        g.build = None
        for y in range(25, 29):
            for x in range(28, 33):
                w.place("wood_roof", x, y)
                if y in (25, 28) or x in (28, 32):
                    w.place("wood_wall", x, y)
        w.place("tree", 37, 28)
        g.player.x, g.player.y = 30.5 * 32, 29.35 * 32
    yield (None, ev, 3.0)
    yield ("ca_ev", lambda: None, .5)
    yield (None, lambda: setattr(gs.game.player, "x", 37.5 * 32), 2.0)
    yield ("ca_agacarka", lambda: None, .5)

    def koy():
        from game.villages import villages_near_tile
        g = gs.game
        w = g.world
        v = villages_near_tile(w, 0, 0, 2)[0]
        g.player.x, g.player.y = v["cx"] * 32, v["cy"] * 32
        w.ensure_chunks(g.player.x, g.player.y, 3, 4, budget=99)
        o = min((o for o in w.objects.values() if o["kind"] == "v_house" and w.obj_at(o["tx"], o["ty"] + 2) is None),
                key=lambda o: abs(o["tx"] - v["cx"]) + abs(o["ty"] - v["cy"]))
        g.player.x, g.player.y = (o["tx"] + .5) * 32, (o["ty"] + 2.35) * 32
        print("EV", o["tx"], o["ty"], o["data"], flush=True)
    yield (None, koy, 3.0)
    yield ("ca_koy", lambda: None, .5)



@scene("modkart")
def _modkart(s):
    """Başlangıç kartı, hedef göstergesi, bölüm sonu yazısı ve bölümler penceresi."""
    from game.v1044 import chapters44 as C
    gs = s.game_screen
    from kivy.core.window import Window

    def tik(w):
        x, y = w.to_window(w.x + w.width / 2.0, w.y + w.height / 2.0)
        bas_birak(x, y)
    for mode in os.environ.get("WF_MOD", "normal,apocalypse").split(","):
        def bas(mode=mode):
            s.set_setting("ui_theme37", os.environ.get("WF_THEMES", "liquid"))
            s.set_setting("tutorial", False)
            s.set_setting("hud_hidden", [])
            s.set_setting("inner_scale", 1.0)
            s.set_setting("ui_scale", 0.9)
            s.world(mode, seed=int(os.environ.get("WF_SEED", "12345")))
            gs.game.time = 0.45
        yield (None, bas, 5.0)
        yield ("mk_%s_kart" % mode, lambda: gs.game.messages.clear(), .5)
        yield (None, lambda: print("KART", type(gs.panel).__name__, flush=True), .1)
        yield (None, lambda: tik(gs.panel.go), 1.0)
        yield (None, lambda: print("BASLA kapandı", gs.panel is None, flush=True), .1)

        def topla():
            gs.game.messages.clear()
            gs.game.give({"wood": 6})
        yield (None, topla, 1.5)
        yield ("mk_%s_oyun" % mode, lambda: gs.game.messages.clear(), .6)

        def bitir(mode=mode):
            g = gs.game
            g.give({"wood": 6, "axe": 1})
            g.note_build("campfire", 4, 4)
            if mode == "apocalypse":
                g.day = 2
        yield (None, bitir, 1.6)
        yield ("mk_%s_bitti" % mode, lambda: None, .3)

        def ileri(mode=mode):
            g = gs.game
            C._st(g)["ch"] = 3 if mode == "normal" else 2
            C._st(g)["cnt"].update({"loot": 2, "kills": 8, "depth": 1, "have:copper_ingot": 2})
            g._mode44_done, g._mode44_w = "", 0
            g.messages.clear()
        yield (None, ileri, 1.0)
        yield (None, lambda: tik(gs.goal44), 1.4)
        yield ("mk_%s_bolum" % mode, lambda: None, .3)
        yield (None, lambda: print("PENCERE", type(gs.panel).__name__, flush=True), .1)
        yield (None, lambda: tik([w for w, r, f in gs.panel.items if type(w).__name__ == "Row"][-1]), 1.0)
        yield ("mk_%s_son" % mode, lambda: None, .3)
        yield (None, s.close_all, .4)
    yield (None, lambda: gs.edit_layout(), 1.2)
    yield ("mk_duzen", lambda: None, .3)



@scene("hiz")
def _hiz(s):
    """Kare süresi: cam ve bulanıklık açık/kapalı, tapınak ekranda, gece. Her durumda 60 kare, sıra iki kez."""
    import statistics
    import time
    from kivy.base import EventLoop
    from kivy.graphics.opengl import glFinish
    gs = s.game_screen
    out = {}

    def bas():
        s.set_setting("ui_theme37", "liquid")
        s.set_setting("hud_hidden", [])
        s.set_setting("ui_scale", 0.9)
        s.world("normal" if not os.environ.get("WF_TAPINAK") else "creative", seed=12345)
        g = gs.game
        g.time = 0.45
        g.time_frozen = True
        if hasattr(g, "note_build") and os.path.exists(os.path.join(ROOT, "game", "v1044", "chapters44.py")):
            from game.v1044 import chapters44 as C
            if C.has(g.mode):
                C._st(g)["card"] = True
        if os.environ.get("WF_TAPINAK"):
            k, b = os.environ["WF_TAPINAK"].split(":")
            p = yapi_bul(g.world, k, b)
            e = (p["bbox"][1] if k == "giant" else p["c"][1] - 14)
            g.player.x, g.player.y = (p["c"][0] + 3.5) * 32, (e + 0.5) * 32
            g.fly = True

    def olc(ad, ayar, n=45):
        def f():
            for k, v in ayar.items():
                s.set_setting(k, v)
        def m():
            g = gs.game
            t = []
            for i in range(n):
                a = time.perf_counter()
                gs.tick(1 / 30.0)
                b = time.perf_counter()
                EventLoop.window.canvas.ask_update()
                EventLoop.window.dispatch("on_draw")
                glFinish()
                t.append((b - a, time.perf_counter() - b))
            out.setdefault(ad, []).append((statistics.median(x[0] for x in t) * 1000, statistics.median(x[1] for x in t) * 1000))
        return f, m
    yield (None, bas, 5.0)
    cases = [("cam+bulanik", dict(glass_on=True, blur_on=True)), ("yalniz cam", dict(glass_on=True, blur_on=False)),
             ("yalniz bulanik", dict(glass_on=False, blur_on=True)), ("ikisi kapali", dict(glass_on=False, blur_on=False)),
             ("dusuk kalite", dict(glass_on=True, blur_on=True, quality="low"))]
    if os.environ.get("WF_TAPINAK"):
        cases = cases[:1]
    for tur in range(2):
        for ad, a in cases:
            f, m = olc(ad, dict({"quality": "high"}, **a))
            yield (None, f, 1.5)
            yield (None, m, .2)
    def prof():
        import cProfile
        import pstats
        s.set_setting("quality", "high")
        pr = cProfile.Profile()
        pr.enable()
        for i in range(40):
            gs.tick(1 / 30.0)
            EventLoop.window.canvas.ask_update()
            EventLoop.window.dispatch("on_draw")
        pr.disable()
        pstats.Stats(pr, stream=sys.stdout).sort_stats("tottime").print_stats(22)
        sys.stdout.flush()
    if os.environ.get("WF_PROF"):
        yield (None, prof, .2)
    if not os.environ.get("WF_TAPINAK"):
        yield (None, lambda: (setattr(gs.game, "time", 0.95), s.set_setting("quality", "high")), 1.5)
        for ad, a in (("gece", {}),):
            f, m = olc(ad, a)
            yield (None, m, .2)
    yield (None, lambda: [print("HIZ %-16s tik %5.1f ms  cizim %5.1f ms" % (k, sum(x[0] for x in v) / len(v), sum(x[1] for x in v) / len(v)), flush=True) for k, v in out.items()], .1)



@scene("ceset")
def _ceset(s):
    """Üç ceset görünüşü: yüzey, maden, su kenarı, harita işareti ve alma mesajı."""
    gs = s.game_screen

    def bas():
        s.set_setting("ui_theme37", "liquid")
        s.set_setting("hud_hidden", [])
        s.world("normal", seed=12345)
        g = gs.game
        g.time, g.time_frozen = 0.45, True
        g.animals.animals[:] = []
        g.inventory.add("berry", 7)
        g.inventory.add("wood", 40)
        g.inventory.add("iron_sword", 1)
        g._cur_actor.name = "Peridot"
        g._drop_on_death()
        print("CESET", g.corpses44, g.map_markers[-1], flush=True)
        g.player.x -= 44
        g.player.y -= 4
    yield (None, bas, 5.0)
    yield (None, gs.close_all43, 4.0)
    yield (None, lambda: gs.game.messages.clear(), 1.0)
    from game.v1044 import corpse44 as VC

    def yas(st):
        for c in gs.game.corpses44:
            c["t"] = VC.now(gs.game) - (0, 1.5, 4)[st - 1]
    for st in (1, 2, 3):
        yield (None, lambda st=st: yas(st), .5)
        yield ("ce_%d" % st, lambda: None, .4)

    def uzak():
        g = gs.game
        g.rules["creative"] = True
        g.player.x += 32 * 12
        g.player.y += 32 * 3
    yield (None, uzak, 3.0)

    def har(st):
        from ui.panels2 import MapPanel
        yas(st)
        VC.marks(gs.game)
        gs.close_all43()
        m = MapPanel(gs)
        gs.open_panel(m)
        for _ in range(4):
            m.zoom_step(1)
    for st in (1, 2, 3):
        yield (None, lambda st=st: har(st), 1.6)
        yield ("ha_%d" % st, lambda: None, .4)



@scene("cesetp")
def _cesetp(s):
    """Ceset penceresi: açılış, tek eşya alma, Hepsini Al (gerçek dokunuşla)."""
    gs = s.game_screen

    def bas():
        s.set_setting("ui_theme37", os.environ.get("WF_THEMES", "liquid"))
        s.set_setting("hud_hidden", [])
        s.world("normal", seed=12345)
        g = gs.game
        g.time, g.time_frozen = 0.45, True
        g.animals.animals[:] = []
        g.inventory.slots = [None] * g.inventory.size
        for k, n in (("berry", 7), ("wood", 99), ("stone", 64), ("cooked_meat", 12), ("iron_ingot", 18), ("bandage", 4), ("torch", 3), ("coin", 45),
                     ("starstone", 2), ("rope", 9)):
            g.inventory.add(k, n)
        for k in ("iron_sword", "iron_pickaxe", "iron_axe"):
            g.inventory.add(k, 1)
        for sl, k in (("head", "iron_helmet"), ("chest", "iron_chest"), ("legs", "iron_legs")):
            k = next((q for q in (k, k + "plate", k + "gings") if q in __import__("game.items", fromlist=["ITEMS"]).ITEMS), None) or next(
                q for q, v in __import__("game.items", fromlist=["ITEMS"]).ITEMS.items() if v.get("slot") == sl and "iron" in q)
            g.inventory.add(k, 1)
            j = next(i for i, x in enumerate(g.inventory.slots) if x and x[0] == k)
            g.equip(j)
        print("TAKILI", {k: v[0] for k, v in g.equipment.items() if v}, flush=True)
        g._drop_on_death()
        g.inventory.add("berry", 3)
        g.inventory.add("wood", 5)
        g.player.x -= 30
    yield (None, bas, 5.0)
    yield (None, gs.close_all43, 4.0)
    yield (None, lambda: gs.game.messages.clear(), 1.0)
    yield ("cp_oyun", lambda: None, .3)
    b = lambda w: bas_birak(*w.to_window(w.x + w.width / 2, w.y + w.height / 2))
    yield (None, lambda: b(gs.btn_act), 1.8)
    yield ("cp_acik", lambda: print("PANEL", type(gs.panel).__name__, gs.btn_act.text, flush=True), .3)
    yield (None, lambda: b(gs.panel.cslots[4]), .8)
    yield ("cp_tek", lambda: print("KALAN", len(gs.game.corpses44[0]["items"]), flush=True), .3)
    yield (None, lambda: b(gs.panel.b_all), 1.0)
    yield ("cp_hepsi", lambda: print("SON", gs.game.corpses44, {k: v[0] for k, v in gs.game.equipment.items() if v}, type(gs.panel).__name__,
                                     [m for m in gs.game.map_markers if m["kind"] == "corpse"], flush=True), .3)



@scene("kharita")
def _kharita(s):
    """Küçük harita: bir karede en uzun süre (yürürken)."""
    import time
    gs = s.game_screen
    yield (None, lambda: s.world("normal", seed=12345), 4.0)

    def olc():
        g, m, t = gs.game, gs.minimap, []
        print("KHB", type(m).__name__, len(g.world.chunks), getattr(g, "shadow_blind", 0), g.player.x, sorted(g.world.chunks)[:3], m._t, flush=True)
        for i in range(240):
            g.player.x += 5
            a = time.perf_counter()
            m.update(g, 1 / 30.0)
            t.append((time.perf_counter() - a) * 1000)
        print("KHS", [round(q, 1) for q in t[:40]], flush=True)
        t.sort()
        print("KHARITA en uzun %.1f ms, ortalama %.2f ms, %%95 %.1f" % (t[-1], sum(t) / len(t), t[int(len(t) * .95)]), flush=True)
    yield (None, olc, 1.0)
    yield ("kh", lambda: None, .3)



@scene("takilma")
def _takilma(s):
    """Uzun süren karelerin nedeni: 240 kare yürür, tick süresi en uzun kareleri ve içlerindeki işleri yazar."""
    import cProfile
    import io
    import pstats
    import time
    gs = s.game_screen
    yield (None, lambda: s.world(os.environ.get("WF_MOD", "normal"), seed=12345), 4.0)
    yield (None, lambda: gs.close_all43() if hasattr(gs, "close_all43") else None, 1.0)

    def olc(prof):
        g, t = gs.game, []
        g.player.invuln = 999
        for i in range(240):
            g.player.x += (4 if i < 120 else -4) if not os.environ.get("WF_DUZ") else -7
            pr = cProfile.Profile() if prof else None
            a = time.perf_counter()
            if pr:
                pr.enable()
            gs.tick(1 / 30.0)
            if pr:
                pr.disable()
            t.append(((time.perf_counter() - a) * 1000, i, pr))
        q = sorted(t, key=lambda z: -z[0])
        print("TAKILMA prof=%s ortanca %.1f ms, en uzunlar %s" % (prof, q[len(q) // 2][0], [(round(z[0], 1), z[1]) for z in q[:14]]), flush=True)
        if prof:
            for z in (q[0], q[3], q[8]):
                f = io.StringIO()
                pstats.Stats(z[2], stream=f).sort_stats("cumulative").print_stats(26)
                print("KARE", z[1], round(z[0], 1), "\n".join(l[-110:] for l in f.getvalue().splitlines()[7:34]), flush=True)
    for pr in ((True,) if os.environ.get("WF_DUZ") else (False, True)):
        yield (None, lambda pr=pr: olc(pr), .5)
    yield ("ta", lambda: None, .3)



@scene("giris")
def _giris(s):
    """Ana menü, on panoramayla; Ayarlar'daki seçim (gerçek dokunuşla)."""
    from ui import v1044_menu as V
    s.set_setting("ui_theme37", os.environ.get("WF_THEMES", "liquid"))
    s.set_setting("ui_scale", 0.9)
    s.store.list = lambda: [{"id": "x"}]
    b = lambda w: bas_birak(*w.to_window(w.x + w.width / 2, w.y + w.height / 2))
    only = os.environ.get("WF_SC", "").split(",") if os.environ.get("WF_SC") else V.available()

    def koy(i):
        s.set_setting("menu_scene", i)
        s.goto("menu")
        s.sm.get_screen("menu").on_pre_enter()
    for n, i in enumerate(only):
        yield (None, lambda i=i: koy(i), 1.6 if n else 4.0)
        yield ("gi_%s" % i, lambda: None, .3)
    st = {}

    def ac():
        from ui.frontend import OptionsPanel
        st["p"] = OptionsPanel(s)
        st["p"].open()
        st["p"].show("look")
    yield (None, ac, 2.0)

    def kay():
        sv = st["p"].menu_tiles["gol"].parent
        while sv is not None and type(sv).__name__ != "ScrollView":
            sv = sv.parent
        sv.scroll_to(st["p"].menu_tiles["volkan"], animate=False)
    yield (None, kay, 1.0)
    yield ("gi_ayar", lambda: None, .3)
    yield (None, lambda: b(st["p"].menu_tiles["deniz"]), 1.5)
    yield ("gi_ayar2", lambda: print("SECIM", s.settings["menu_scene"], V._NOW[0].id, flush=True), .3)



@scene("secim")
def _secim(s):
    """Ayarlar > Tema ve Doku: uygulama simgesi ve yükleme ekranı seçimi, gerçek dokunuşla."""
    s.set_setting("ui_theme37", os.environ.get("WF_THEMES", "liquid"))
    s.set_setting("ui_scale", 0.9)
    s.store.list = lambda: [{"id": "x"}]
    b = lambda w: bas_birak(*w.to_window(w.x + w.width / 2, w.y + w.height / 2))
    st = {}
    yield (None, lambda: s.goto("menu"), 3.0)

    def ac():
        from ui.frontend import OptionsPanel
        st["p"] = OptionsPanel(s)
        st["p"].open()
        st["p"].show("look")
    yield (None, ac, 2.0)

    def kay(w):
        sv = w.parent
        while sv is not None and type(sv).__name__ != "ScrollView":
            sv = sv.parent
        sv.scroll_to(w, animate=False)
    t = lambda ad, k: getattr(st["p"], ad)[k]
    for ad, son, sec, key in (("icon_tiles", "pusula", "ejderha", "app_icon"), ("load_tiles", "yumurta", "harita", "load_scene")):
        if os.environ.get("WF_SC") and ad not in os.environ["WF_SC"]:
            continue
        yield (None, lambda ad=ad, son=son: kay(t(ad, son)), 1.0)
        yield ("se_%s" % ad, lambda: None, .3)
        yield (None, lambda ad=ad, sec=sec: b(t(ad, sec)), 1.2)
        yield ("se_%s2" % ad, lambda key=key: print("SECIM", key, s.settings[key], flush=True), .3)


@scene("yukle")
def _yukle(s):
    """Yükleme ekranı: gerçek dünya oluşturma ve kayıttan açma süresi, kare kare ilerleme."""
    import tempfile
    from game.worlds import WorldStore
    s.set_setting("ui_theme37", os.environ.get("WF_THEMES", "liquid"))
    s.store = WorldStore(tempfile.mkdtemp())
    st = {"n": 0, "p": []}
    L = s.loading
    if hasattr(L, "_frame"):
        eski = L._frame

        def kare(dt):
            eski(dt)
            st["n"] += 1
            st["p"].append(round(L.shown, 2))
        L._frame = kare

    def basla(fn):
        st.update(t=time.time(), n=0, p=[], ok=None)
        fn()

        def bak(dt):
            if s.sm.current == "game":
                st["ok"] = time.time() - st["t"]
                print("YUKLE %s %.2f sn, %d kare, ilerleme %s" % (st["ad"], st["ok"], st["n"], st["p"][::max(1, len(st["p"]) // 14)]), flush=True)
                return False
        from kivy.clock import Clock
        Clock.schedule_interval(bak, 0)
    yield (None, lambda: s.goto("menu"), 2.0)
    for i in range(2):
        yield (None, lambda i=i: (st.update(ad="yeni%d" % i), basla(lambda: s.create_world("D%d" % i, 11 + i, "normal", {}))), 3.6)
        yield (None, lambda: s.goto("menu"), 1.0)
    for i in range(2):
        yield (None, lambda i=i: (st.update(ad="kayit%d" % i), basla(lambda: s.play_world(s.store.list()[0]["id"]))), 3.2)
        yield (None, lambda: s.goto("menu"), 1.0)


@scene("yukres")
def _yukres(s):
    """Yükleme ekranlarının oyundaki görünüşü, istenen ilerlemede dondurulmuş."""
    from ui import v1044_load as V
    import json; s.set_setting("look", json.loads(os.environ.get("WF_LOOK") or "{}"))
    L = s.loading
    yield (None, lambda: s.goto("menu"), 1.5)

    def koy(k, p, m):
        os.environ["WF_LOAD"] = k
        if L.scene is None or L.scene.id != k:
            L._open()
        s.sm.current = "loading"
        L.tip.text = "İpucu: Ateşin yanında ısınırsın; gece soğuğuna dikkat et."
        L.frac = L.shown = p
        L.txt, L.t = m, 1.1 + 5 * p
        L._frame(0)
    for k in (os.environ.get("WF_SC") or ",".join(V.BY)).split(","):
        for p, m in ((.08, "Dünya oluşturuluyor…"), (.5, "Dünya oluşturuluyor…"), (1.0, "Hazırlanıyor…")):
            yield (None, lambda k=k, p=p, m=m: koy(k, p, m), .25)
            yield ("yr_%s_%d" % (k, p * 100), lambda: None, .15)


@scene("hayalet")
def _hayalet(s):
    """Acımasız: ölüm penceresi, hayalet duvarda, geçitte, kayanın içinde, dünya listesi, yeniden giriş."""
    import tempfile
    from game.worlds import WorldStore
    gs = s.game_screen
    s.store = WorldStore(tempfile.mkdtemp())
    b = lambda w: bas_birak(*w.to_window(w.x + w.width / 2, w.y + w.height / 2))
    st = {}

    def bas():
        s.set_setting("ui_theme37", os.environ.get("WF_THEMES", "liquid"))
        s.set_setting("ui_scale", 0.9)
        s.set_setting("hud_hidden", [])
        from game.game_state import Game
        g0 = Game(seed=777, name="Yeşil Vadi", mode="normal")
        s.store.save(s.store.new_id("Yeşil Vadi"), g0.to_save())
        g = s.world("brutal", seed=12345)
        g.world_name, g.day = "Son Kale", 14
        gs.world_id = st["wid"] = s.store.new_id("Son Kale")
        s.store.save(st["wid"], g.to_save())
        g.mode44 = None
    yield (None, bas, 4.5)
    yield (None, gs.close_all43, 3.0)

    def ol():
        g = gs.game
        g.time = 0.42
        g.player.last_damage = "Kurt saldırısı"
        g.player.health = 0
    yield (None, ol, 5.0)
    yield ("hy_olum", lambda: print("OLUM", type(gs.panel).__name__, gs.world_id, s.store.list(), flush=True), .3)
    yield (None, lambda: b(gs.panel.btn_ghost), 2.0)

    def duvar():
        g = gs.game
        w = g.world
        g.messages.clear()
        best = None
        for r in range(0, 260, 8):
            for dx, dy in ((r, 0), (-r, 0), (0, r), (0, -r), (r, r), (-r, r), (r, -r), (-r, -r)):
                x, y = int(g.player.x // 32) + dx, int(g.player.y // 32) + dy
                w.ensure_chunks(x * 32, y * 32, 1, 3, budget=99)
            best = next((o for o in w.objects.values() if "wall" in o["kind"] and o["kind"] != "ruin_wall"), None)
            if best:
                break
        print("DUVAR", best and best["kind"], flush=True)
        g.player.x, g.player.y = (best["tx"] + .5) * 32, (best["ty"] + .5) * 32
        w.ensure_chunks(g.player.x, g.player.y, 2, 3, budget=99)
    yield (None, duvar, 3.0)
    yield ("hy_duvar", lambda: print("HAYALET", gs.game.ghost, gs.btn_act.opacity, flush=True), .3)

    def gecit():
        g = gs.game
        o = g.world.place("cave_entrance", int(g.player.x // 32) + 1, int(g.player.y // 32) - 1)
        print("GECIT", o and o["kind"], flush=True)
    yield (None, gecit, 1.0)
    yield ("hy_gecit", lambda: None, .3)
    yield (None, lambda: b(gs.btn_act), 2.5)
    yield ("hy_maden", lambda: print("KAT", gs.game.depth, flush=True), .3)

    def kaya():
        g = gs.game
        w, p = g.world, g.player
        tx, ty = int(p.x // 32), int(p.y // 32)
        q = next(((tx + i, ty) for i in range(3, 40) if all(w.tile_blocked(tx + i + k, ty + m) for k in (-1, 0, 1) for m in (-1, 0, 1))), (tx + 5, ty))
        p.x, p.y = (q[0] + .5) * 32, (q[1] + .5) * 32
    yield (None, kaya, 2.5)
    yield ("hy_kaya", lambda: None, .3)
    yield (None, lambda: b(gs.btn_pause), 4.5)
    yield ("hy_durak", lambda: None, .3)
    yield (None, lambda: b(gs.panel.btn_exit), 2.0)
    yield (None, lambda: (s.goto("menu"), s.sm.get_screen("menu").on_pre_enter(), s.sm.get_screen("menu")._continue()), 3.0)
    yield ("hy_liste", lambda: print("LISTE", [(w["name"], w["ghost"], w["day"]) for w in s.store.list()], flush=True), .3)

    def gir():
        from ui.frontend import WorldCard
        c = next(w for w in s.sm.current_screen.walk() if isinstance(w, WorldCard) and w.w["ghost"])
        b(c.b_play)
    yield (None, gir, 9.0)
    yield ("hy_giris", lambda: print("GIRIS", gs.game.ghost, gs.game.day, s.sm.current, flush=True), .3)



@scene("ic")
def _ic(s):
    """Pencere içi boyutu: WF_Z ölçülerinde pencereler. WF_SC: hangileri."""
    from ui.craftpanel import CraftPanel
    from ui.frontend import OptionsPanel
    from ui.v1043_inv import ChestPanel, InventoryPanel
    gs = s.game_screen
    st = {}

    def bas():
        s.set_setting("ui_theme37", os.environ.get("WF_THEMES", "liquid"))
        g = s.world("infinite", seed=12345)
        fill(g)
        g.time, g.time_frozen = 0.45, True
        t = g.player
        o = g.world._new_obj("p:ic", "chest", int(t.x // 32) + 1, int(t.y // 32))
        g.world.objects[o["id"]] = o
        inv = g.chest_inventory(o)
        for i, (k, n) in enumerate((("wood", 40), ("stone", 64), ("iron_ingot", 12), ("berry", 9), ("bandage", 4), ("rope", 20), ("torch", 16), ("coal", 33), ("iron_sword", 1))):
            inv.add(k, n)
        g.store_chest(o, inv)
        st["o"] = o

    def ac(k):
        g = gs.game
        if k == "ayarlar":
            p = OptionsPanel(s, gs)
            p.open()
            p.show("access")
            return
        p = {"canta": lambda: InventoryPanel(gs, True), "canta2": lambda: InventoryPanel(gs, False), "sandik": lambda: ChestPanel(gs, st["o"]),
             "uretim": lambda: CraftPanel(gs), "istasyon": lambda: CraftPanel(gs, station="workbench")}[k]()
        gs.open_panel(p)
        if k.startswith("canta"):
            p.sel = next(i for i, q in enumerate(g.inventory.slots) if q and i > 9)
            p.refresh()

    def kapat():
        from kivy.core.window import Window
        from kivy.uix.modalview import ModalView
        gs.close_all43()
        for w in list(Window.children):
            if isinstance(w, ModalView):
                w.dismiss(animation=False)
    yield (None, bas, 4.5)
    for z in (os.environ.get("WF_Z") or "0.7,1.0,1.4").split(","):
        for k in (os.environ.get("WF_SC") or "canta,canta2,sandik,uretim,istasyon,ayarlar").split(","):
            yield (None, lambda z=z: s.settings.__setitem__("inner_scale", float(z)), .1)
            yield (None, lambda k=k: ac(k), 1.1)
            yield ("ic_%s_%d" % (k, round(float(z) * 100)), lambda: None, .1)
            yield (None, kapat, .5)



@scene("zdokun")
def _zdokun(s):
    """Pencere içi boyutu gerçek dokunuşla: çubuk, kaydırma, sürükleme, düğmeler, kapanınca oyun ölçüsü."""
    from kivy.base import EventLoop
    from kivy.input.motionevent import MotionEvent
    from kivy.metrics import Metrics
    from kivy.uix.slider import Slider
    from ui.v1043_inv import ChestPanel, InventoryPanel
    from ui.frontend import OptionsPanel
    gs = s.game_screen
    st = {}
    W = EventLoop.window

    class T1(MotionEvent):
        def __init__(self, x, y):
            super().__init__("dene", id(self) % 99991, {"x": x / (W.width - 1.0), "y": y / (W.height - 1.0)}, is_touch=True, type_id="touch")
            self.profile = ["pos"]

        def depack(self, a):
            self.sx, self.sy = a["x"], a["y"]
            super().depack(a)

    def bas(x, y):
        st["t"] = T1(x, y)
        EventLoop.add_input_provider  # yalnız varlık denetimi
        EventLoop.post_dispatch_input("begin", st["t"])

    def git(x, y):
        st["t"].move({"x": x / (W.width - 1.0), "y": y / (W.height - 1.0)})
        EventLoop.post_dispatch_input("update", st["t"])

    def birak():
        EventLoop.post_dispatch_input("end", st["t"])
    orta = lambda w: w.to_window(w.x + w.width / 2.0, w.y + w.height / 2.0)

    def yol(a, b, n=8):
        for i in range(1, n + 1):
            yield (None, lambda i=i: git(a()[0] + (b()[0] - a()[0]) * i / n, a()[1] + (b()[1] - a()[1]) * i / n), .02)

    def kur():
        s.set_setting("ui_theme37", os.environ.get("WF_THEMES", "liquid"))
        g = s.world("infinite", seed=12345)
        fill(g)
        t = g.player
        o = g.world._new_obj("p:zd", "chest", int(t.x // 32) + 1, int(t.y // 32))
        g.world.objects[o["id"]] = o
        st["o"], st["g"], st["d0"] = o, g, Metrics.density
    yield (None, kur, 3)

    def ayar():
        p = st["p"] = OptionsPanel(s, gs)
        p.open()
        p.show("access")
    yield (None, ayar, 1)

    def cubuk():
        q = [w for w in st["p"].walk() if isinstance(w, Slider) and abs(w.max - 1.4) < .01 and abs(w.min - .8) < .01]
        st["s"] = q[0]
        sv = st["p"].scroll
        sv.scroll_to(q[0], animate=False)
    yield (None, cubuk, .5)
    pt = lambda f: st["s"].to_window(st["s"].x + st["s"].padding + (st["s"].width - 2 * st["s"].padding) * f, st["s"].y + st["s"].height / 2.0)
    yield (None, lambda: (st.__setitem__("a", pt((s.settings["inner_scale"] - .8) / .6)), st.__setitem__("b", pt(1.0)), bas(*st["a"])), .3)
    yield from yol(lambda: st["a"], lambda: st["b"])
    yield (None, birak, 1.2)
    if os.environ.get("ZD1"):
        yield (None, lambda: s.set_setting("inner_scale", 1.0), 1)
    yield ("zd_ayar", lambda: print("ZD çubuk", s.settings["inner_scale"], "ölçü", Metrics.density, st["d0"], flush=True), .2)

    def kapat():
        from kivy.uix.modalview import ModalView
        gs.close_all43()
        for w in list(W.children):
            if isinstance(w, ModalView):
                w.dismiss(animation=False)
    yield (None, kapat, 1)
    yield (None, lambda: print("ZD kapanınca ölçü", Metrics.density, st["d0"], __import__("ui.v1044_zoom", fromlist=["_S"])._S, flush=True), .1)
    # sandık: kaydırma, sonra sürükleyip bırakma
    yield (None, lambda: (st.__setitem__("p", ChestPanel(gs, st["o"])), gs.open_panel(st["p"])), 1.2)
    pn = lambda: st["p"].panes[0]
    yield (None, lambda: (st.__setitem__("a", orta(pn())), print("ZD kaydırma öncesi", round(pn().scroll_y, 2), len(st["p"].panes), flush=True), bas(*orta(pn())),
                          [git(st["a"][0], st["a"][1] + 34 * i) for i in range(1, 6)]) if st["p"].panes else None, .1)
    yield (None, lambda: git(st["a"][0], st["a"][1] + 180) if st["p"].panes else None, .1)
    yield (None, lambda: birak() if st["p"].panes else None, 1.0)
    yield ("zd_kaydir", lambda: st["p"].panes and print("ZD kaydırma sonrası", round(pn().scroll_y, 2), flush=True), .2)
    yield (None, lambda: st["p"].panes and setattr(pn(), "scroll_y", 1), .3)

    def sec():
        g, p = st["g"], st["p"]
        a = next(v for v in p.pslots if v.index >= 10 and g.inventory.slots[v.index])
        st["a"], st["b"], st["i"] = orta(a), orta(p.cslots[1]), a.index
        st["it"] = list(g.inventory.slots[a.index][:2])
        bas(*st["a"])
        git(st["a"][0] + 40, st["a"][1] + 4)
    yield (None, sec, .1)
    yield (None, lambda: print("ZD taşıma", [(k, getattr(getattr(st["p"], "_d43", None), k, None)) for k in ("on", "dead", "menu", "scroll", "i", "x", "y")], st["a"], st["b"], flush=True), .02)
    yield from yol(lambda: st["a"], lambda: st["b"])
    yield (None, lambda: print("ZD taşıma2", [(k, getattr(getattr(st["p"], "_d43", None), k, None)) for k in ("on", "dead", "menu", "mark")], st["t"].pos, __import__("ui.v1043_slots", fromlist=["hit"]).hit(st["p"], *st["t"].pos), flush=True), .02)
    yield (None, birak, .5)
    yield ("zd_surukle", lambda: print("ZD sürükleme", st["it"], "->", st["p"].chest_inv.slots[1], "kaynak", st["g"].inventory.slots[st["i"]], flush=True), .2)
    yield (None, kapat, .8)
    # karakter: palete dokunma bölmeyi kaydırmaz, satırlardan kaydırma çalışır
    yield (None, lambda: gs.open_character() if hasattr(gs, "open_character") else __import__("ui.panels5", fromlist=["x"]).CharacterPanel(gs).open(), 1.5)

    def kp():
        from ui.panels5 import CharacterPanel
        st["cp"] = next(w for w in W.children if isinstance(w, CharacterPanel))
        pn = st["cp"].rows_pane if hasattr(st["cp"], "rows_pane") else None
        print("ZD karakter", s.settings["inner_scale"], st["cp"].target, dict(st["cp"].game.look).get("hair_c_rgb"), pn and pn.scroll_y, flush=True)
    yield (None, kp, .1)
    pk = lambda: (st["cp"].picker.to_window(st["cp"].picker.x, st["cp"].picker.y)[0] + st["cp"].picker.width * .3,
                  st["cp"].picker.to_window(st["cp"].picker.x, st["cp"].picker.y + st["cp"].picker.height * .72)[1])
    yield (None, lambda: bas(*pk()), .05)
    yield (None, birak, .4)
    yield (None, kp, .1)
    yield (None, lambda: (st.__setitem__("a", orta(st["cp"].swatch[st["cp"].target])), bas(st["a"][0], st["a"][1]),
                          [git(st["a"][0], st["a"][1] + 34 * i) for i in range(1, 6)]), .1)
    yield (None, lambda: git(st["a"][0], st["a"][1] + 180), .1)
    yield (None, birak, 1.0)
    yield ("zd_karakter", kp, .1)
    yield (None, kapat, .8)
    # çanta: dokunup seçme, düğmeler, üste açılan pencereler
    yield (None, lambda: gs._open_bag(), 1)
    yield (None, lambda: bas_birak(*orta(gs.panel.slots[2])), .4)
    yield (None, lambda: print("ZD seçim", gs.panel.sel, gs.panel.slots[2].index, flush=True), .1)
    for ad in ("btn_equip", "btn_kit", "btn_craft"):
        yield (None, lambda ad=ad: bas_birak(*orta(getattr(gs.panel, ad))), 1.0)
        yield (None, lambda ad=ad: print("ZD", ad, [type(w).__name__ for w in W.children[:2]], flush=True), .1)
        yield (None, lambda: bas_birak(*print("ZD X", W.children[0].btn_close.pos if hasattr(W.children[0], "btn_close") else 0, flush=True) or orta(W.children[0].btn_close if hasattr(W.children[0], "btn_close") else W.children[0]._close_btn)), .8)
        yield (None, lambda: print("ZD kapandı", type(W.children[0]).__name__, flush=True), .1)
        yield (None, lambda: gs.panel is None and gs._open_bag(), .8)
    yield (None, kapat, 1)
    yield (None, lambda: s.set_setting("inner_scale", 1.0), .3)
    yield (None, lambda: print("ZD son ölçü", Metrics.density == st["d0"], flush=True), .1)



def mod_dunya(s, st, manifest, items=(), seed=77):
    """Yalnız bu modla yeni dünya açar."""
    from game.v1043 import modfile43 as F
    from game.game_state import Game
    gs = s.game_screen
    s.set_setting("ui_theme37", os.environ.get("WF_THEMES", "liquid"))
    s.set_setting("hud_hidden", [])
    s.set_setting("inner_scale", float(os.environ.get("WF_Z", "1")))
    o = {}
    F.toggle(o, manifest, True)
    o, ids = F.take(o)
    g = Game(seed=seed, options=o, mods={manifest["id"]: manifest})
    st["wid"] = s.store.new_id("Mod Denemesi")
    g.world_name = "Mod Denemesi"
    gs.start(g, st["wid"])
    s.sm.current = "game"
    s.set_setting("tutorial", False)
    g.time, g.time_frozen = 0.45, True
    g.animals.animals[:] = []
    g.inventory.slots = [None] * g.inventory.size
    for k, n in items:
        g.inventory.add(k, n)
    g.messages.clear()
    return g


@scene("modw")
def _modw(s):
    """Mod penceresi: eşyayla, köylüyle ve tuşla açılış, takas, tarif öğrenme (gerçek dokunuşla)."""
    from game.mods import example_mods
    from game.v1044 import modwin44 as W
    gs, st = s.game_screen, {}
    m = example_mods()[-1]
    mid = m["id"]
    b = lambda w: bas_birak(*w.to_window(w.x + w.width / 2, w.y + w.height / 2))

    def bas():
        import copy
        q = copy.deepcopy(m)
        q["windows"].append(dict(copy.deepcopy(q["windows"][1]), id="tus", name="Ay Takvimi", open={"key": True}))
        g = mod_dunya(s, st, q, ((mid + ":ay_defteri", 1), (mid + ":ay_parcasi", 14), ("coal", 6), ("berry", 5), ("iron_ingot", 4)))
        g.hotbar_index = 0
    def koylu_git():
        from game.villages import village_at
        g = gs.game
        v = next(v for r in range(30) for x in range(-r, r + 1) for y in range(-r, r + 1) if max(abs(x), abs(y)) == r
                 for v in [village_at(g.world, x, y)] if v)
        g.player.x, g.player.y = (v["cx"] + .5) * 32, (v["cy"] - 1.5) * 32
        g.rules["creative"] = True

    def koylu_konus():
        from ui.panels4 import DialoguePanel
        g = gs.game
        n = g.active_npcs[0]
        n.d["prof"] = "alchemist"
        gs.open_panel(DialoguePanel(gs, n))
    yield (None, bas, 5.0)
    yield (None, gs.close_all43, 3.0)
    yield (None, lambda: gs.game.messages.clear(), 1.0)
    if os.environ.get("KISA"):
        yield (None, koylu_git, 5.0)
        yield (None, koylu_konus, 4.0)
        yield ("mw_koylu", lambda: print("MW köylü", type(gs.panel).__name__, flush=True), .3)
        yield (None, lambda: b(next(w for w in gs.panel.opts.children if w.text == "Simyacının takası")), 4.0)
        yield ("mw_koylu2", lambda: print("MW köylü penceresi", type(gs.panel).__name__, flush=True), .3)
        return
    yield ("mw_oyun", lambda: print("MW eylem", gs.game.context_action(), gs.btn_act.text, flush=True), .3)
    yield (None, lambda: b(gs.btn_act), 4.5)
    yield ("mw_giris", lambda: print("MW panel", type(gs.panel).__name__, flush=True), .3)
    yield (None, lambda: b(gs.panel.btns[("b", 0)]), 1.0)
    yield ("mw_takas", lambda: print("MW sayfa", gs.panel.tab, flush=True), .3)
    yield (None, lambda: b(gs.panel.btns[("r", 1)]), 1.0)
    yield ("mw_takas2", lambda: print("MW söz", gs.panel.say.text, gs.game.inventory.count("gold_ingot"), flush=True), .3)
    yield (None, lambda: b(gs.panel.btns[("r", 2)]), 1.0)
    yield ("mw_takas3", lambda: print("MW söz", gs.panel.say.text, gs.game.inventory.count("coin"), flush=True), .3)
    yield (None, lambda: b(gs.panel.btns[None]), 1.0)
    yield (None, lambda: b(gs.panel.btns[("b", 1)]), 1.0)
    yield ("mw_tarif", lambda: print("MW sayfa", gs.panel.tab, flush=True), .3)
    yield (None, lambda: b(gs.panel.btns[("r", 0)]), 1.0)
    yield ("mw_tarif2", lambda: print("MW söz", gs.panel.say.text, [r["id"] for r in gs.game.recipes if ":" in r["id"]], flush=True), .3)
    yield (None, gs.close_all43, 1.0)
    yield (None, lambda: b(gs.controls["x_mod"]), 4.0)
    yield ("mw_tus", lambda: print("MW tuş", type(gs.panel).__name__, flush=True), .3)
    yield (None, gs.close_all43, 1.0)

    yield (None, koylu_git, 4.0)

    yield (None, koylu_konus, 4.0)
    yield ("mw_koylu", lambda: print("MW köylü", type(gs.panel).__name__, flush=True), .3)
    yield (None, lambda: b(next(w for w in gs.panel.opts.children if w.text == "Simyacının takası")), 4.0)
    yield ("mw_koylu2", lambda: print("MW köylü penceresi", type(gs.panel).__name__, flush=True), .3)


@scene("modd")
def _modd(s):
    """Mod ayrıntı sayfası ve Yüklü Modlar satırları."""
    from game.mods import example_mods
    s.set_setting("ui_theme37", os.environ.get("WF_THEMES", "liquid"))
    s.set_setting("inner_scale", float(os.environ.get("WF_Z", "1")))
    st = {}

    def kur():
        for m in example_mods():
            s.mod_store.install(m)
        s.sprites.load_mod_icons(s.mod_store)
        from ui.mod_manager import ModManagerPanel
        st["p"] = ModManagerPanel(s)
        st["p"].open()
    yield (None, kur, 4.5)
    yield ("md_liste", lambda: None, .3)

    def ac():
        from ui.v1044_moddetail import ModDetail
        st["d"] = ModDetail(s, next(m for m in s.mod_store.installed() if m["id"] == "wf_ay_gezgini"))
        st["d"].open()
    yield (None, ac, 4.5)
    for k in ("about", "items", "recipes", "creatures", "npcs", "windows"):
        yield (None, lambda k=k: st["d"].show(k), 1.0)
        yield ("md_" + k, lambda: None, .3)



@scene("modai")
def _modai(s):
    """Yapay zekâ yolu baştan sona: Tam/Kısa kopyala, panodan yapıştır, dünyada aç, canlıyı avla, eşyayı üret (gerçek dokunuşla)."""
    import glob, tempfile
    from kivy.clock import Clock
    from kivy.core.window import Window
    from kivy.core.clipboard import Clipboard
    from kivy.uix.label import Label
    from game.worlds import WorldStore
    from game.game_state import ITEMS
    from ui.frontend import OptionsPanel as SettingsPanel
    s.set_setting("ui_theme37", os.environ.get("WF_THEMES", "liquid"))
    from game.mods import ModStore
    s.store, s.mod_store = WorldStore(tempfile.mkdtemp()), ModStore(tempfile.mkdtemp())
    pano = {"t": ""}
    Clipboard.copy = lambda t: pano.update(t=t)
    Clipboard.paste = lambda *a: pano["t"]
    gs, st = s.game_screen, {}
    dosya = sorted(glob.glob(os.path.expanduser("~/w/modlar/*.json")))

    def bul(txt, n=0):
        out = []

        def gez(w):
            if w.disabled or not w.opacity:
                return
            for c in w.children:
                gez(c)
            if getattr(getattr(w, "lbl", None), "text", "") == txt or getattr(w, "text", "") == txt and type(w).__name__ != "Label":
                out.append(w)
        for w in list(Window.children)[:1]:
            gez(w)
        return out[n] if len(out) > n else None

    def bas(txt, n=0):
        def f():
            w = bul(txt, n)
            if w is None:
                print("MA YOK", txt, flush=True)
                return
            bas_birak(*w.to_window(w.x + w.width / 2, w.y + w.height / 2))
        return f

    def yapistir(f):
        pano["t"] = open(f, encoding="utf-8").read()
        st["p"].scroll.scroll_to(bul("Yapıştır"), animate=False)
        Clock.schedule_once(lambda dt: bas("Yapıştır")(), .3)
    if os.environ.get("MA_OYUN"):
        from game.v1043 import modfile43 as F
        from game.game_state import Game

        def dogrudan():
            o, ms = {}, {}
            for f in dosya:
                m = F.install(s.mod_store, open(f, encoding="utf-8").read())
                F.toggle(o, m, True)
                ms[m["id"]] = m
            s.sprites.load_mod_icons(s.mod_store)
            o, ids = F.take(o)
            g = Game(seed=77, options=o, mods=ms)
            g.world_name = "Mod Denemesi"
            gs.start(g, s.store.new_id("Mod Denemesi"))
            s.sm.current = "game"
            s.set_setting("tutorial", False)
            g.animals.animals[:] = []
        yield (None, dogrudan, 4.0)
        yield from _modai_oyun(s, gs, st)
        return
    yield (None, lambda: s.goto("menu"), 1.5)
    yield (None, lambda: (st.update(p=SettingsPanel(s)), st["p"].open(), st["p"].show("mods")), 2.0)
    yield (None, bas("Yapay Zekâ"), 1.2)
    yield ("ma_ai", lambda: None, .3)
    yield (None, bas("Tam"), .6)
    yield ("ma_tam", lambda: print("MA pano", len(pano["t"]), repr(pano["t"][:30]), flush=True), .3)
    yield (None, bas("Kısa"), .6)
    yield (None, lambda: print("MA pano", len(pano["t"]), repr(pano["t"][-12:]), flush=True), .3)
    for f in dosya:
        yield (None, lambda f=f: yapistir(f), 1.5)
        yield (None, lambda: print("MA yüklü", [m["name"] for m in s.mod_store.installed()], st["p"].mods_host().status.text, flush=True), .3)
        yield (None, bas("Yapay Zekâ"), 1.0)
    yield (None, bas("Yüklü Modlar"), 1.2)
    yield ("ma_yuklu", lambda: None, .3)
    yield (None, lambda: st["p"].dismiss(), .8)
    yield (None, lambda: (s.set_setting("tut_asked", True), s.goto("enter")), 1.0)
    yield (None, lambda: s.sm.current_screen.set_tab("new"), 1.0)
    yield (None, bas("Oynanış Ayarları"), 1.5)
    yield (None, bas("Modlar"), 1.0)
    yield (None, lambda: (st.update(mp=next(w for w in Window.children if hasattr(w, "cat_btns"))),
                          [bas_birak(*b[True].to_window(*b[True].center)) for b in st["mp"].rows.btns.values()]), 1.0)
    yield ("ma_ac", lambda: print("MA açık", st["mp"].values.get("mods_on"), flush=True), .3)
    yield (None, bas("Tamam"), 1.0)
    yield ("ma_yeni", lambda: None, .3)
    yield (None, bas("Dünyayı Oluştur"), 2.0)
    yield (None, bas("Kaydet ve Oyna"), 7.0)

    yield ("ma_dunya", lambda: print("MA dünya", [m["name"] for m in gs.game.mods.values()], dict(gs.game.mod_fauna), flush=True), .3)


def _modai_oyun(s, gs, st):
    from game.game_state import ITEMS

    def hazirla():
        g = gs.game
        s.set_setting("tutorial", False)
        st["bio"] = None
        
        from game.world import TILE
        W = g.world
        for r in range(0, 900, 12):
            for k in range(-r, r + 1, 12):
                for x, y in ((k, -r), (k, r), (-r, k), (r, k)):
                    if W.biome_at(x, y) == "desert" and W.biome_at(x + 6, y) == "desert" and W.biome_at(x, y + 6) == "desert":
                        g.player.x, g.player.y = (x + .5) * TILE, (y + .5) * TILE
                        g.time = 0.45
                        g.rules["creative"] = False
                        st["bio"] = (x, y)
                        return
    yield (None, lambda: gs.close_all43() if gs.panel else None, .5)
    yield (None, hazirla, 6.0)

    def dogal():
        g = gs.game
        n = sum(1 for a in g.animals.animals if a.kind.startswith("altin_deve"))
        i = 0
        while not n and i < 1200:
            i += 1
            g.tick(0.1) if hasattr(g, "tick") else g.update(0.1)
            g.player.health, g.player.hunger, g.player.thirst = 100, 100, 100
            n = sum(1 for a in g.animals.animals if a.kind.startswith("altin_deve"))
        print("MA kendiliğinden doğan altın deve", n, "adım", i, "konum", st["bio"], flush=True)
        a = next((a for a in g.animals.animals if a.kind.startswith("altin_deve")), None)
        if a is None:                                  # bu denemede denk gelmedi: canlıyı elle koy
            from game.entities import Animal
            import random
            a = Animal("altin_deve:altin_deve", g.player.x + 60, g.player.y, random.Random(2))
            g.animals.animals.append(a)
        g.inventory.add("iron_sword", 1)
        g.hotbar_index = next(i for i, q in enumerate(g.inventory.slots) if q and q[0] == "iron_sword")
        a.x, a.y = g.player.x + 30, g.player.y
        st["a"] = a
    yield ("ma_col", dogal, 1.5)

    def vur():
        g, a = gs.game, st.get("a")
        if a is None:
            return
        for i in range(300):
            if a not in g.animals.animals or a.hp <= 0:
                break
            a.x, a.y = g.player.x + 24, g.player.y
            g.player.facing = (1, 0)
            if i % 12 == 0:
                g.try_weapon_attack()
            g.update(0.1)
        for i in range(60):
            for d in list(getattr(g, "drops", [])):
                if isinstance(d, dict):
                    d["x"], d["y"] = g.player.x, g.player.y
                else:
                    d.x, d.y = g.player.x, g.player.y
            g.update(0.1)
        print("MA av", i, "can", a.hp, "listede", a in g.animals.animals, "altın yün", g.inventory.count("altin_deve:altin_yun"), "çiğ et", g.inventory.count("raw_meat"), flush=True)
    yield ("ma_av", vur, 1.0)

    def uret():
        g = gs.game
        for k, n in (("altin_deve:altin_yun", 8), ("leather", 4), ("rope", 2)):
            g.inventory.add(k, n)
        r = next(r for r in g.recipes if r["id"] == "altin_deve:kum_kosucusu_botu")
        print("MA üretim", r["station"], g.craft_status(r["id"]), flush=True)
        from game.recipes import STATIONS
        x, y = int(g.player.x // 32), int(g.player.y // 32)
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1)):
            if g.world.obj_at(x + dx, y + dy) is None:
                g.world.place(STATIONS[r["station"]]["object"], x + dx, y + dy)
                break
        print("MA üretim istasyonla", g.craft_status(r["id"]), g.craft(r["id"]), flush=True)
        for _ in range(130):
            g.update(0.1)
        print("MA bot sayısı", g.inventory.count("altin_deve:kum_kosucusu_botu"), flush=True)
        for it in ("altin_deve:kum_kosucusu_botu", "buz_beyi:ayaz_kilici", "tatli_mutfak:elmali_turta", "tatli_mutfak:balli_kule", "tatli_mutfak:buzlu_serbet"):
            g.inventory.add(it, 1)
        d, b = ITEMS["altin_deve:kum_kosucusu_botu"], ITEMS["iron_boots"]
        print("MA bot", {k: (d.get(k), b.get(k)) for k in ("defense", "durability", "slot", "cat")}, flush=True)
        g.inventory.add("altin_deve:kum_kosucusu_botu", 1)
        once = g.move_bonus()
        g.equipment["feet"] = ["altin_deve:kum_kosucusu_botu", 1, 266]
        g.recalc_equipment() if hasattr(g, "recalc_equipment") else None
        print("MA hız", round(once, 3), "->", round(g.move_bonus(), 3), ITEMS["altin_deve:kum_kosucusu_botu"]["props"], flush=True)
        print("MA kılıç", ITEMS["buz_beyi:ayaz_kilici"]["damage"], flush=True)
        g.messages.clear()
    yield (None, uret, .5)
    yield ("ma_canta", lambda: gs.open_panel(__import__("ui.panels", fromlist=["x"]).InventoryPanel(gs)), 4.5)
    yield (None, gs.close_all43, .8)
    yield (None, lambda: bas_birak(*gs.controls["x_mod"].to_window(gs.controls["x_mod"].x + 20, gs.controls["x_mod"].y + 20)), 4.5)
    yield ("ma_defter", lambda: print("MA tuş", type(gs.panel).__name__, flush=True), .3)
    yield (None, gs.close_all43, .8)

    def boss():
        from game.entities import Animal
        import random
        g = gs.game
        a = Animal("buz_beyi:buz_beyi", g.player.x + 120, g.player.y + 20, random.Random(1))
        g.animals.animals.append(a)
        print("MA boss can", a.hp, flush=True)
    yield ("ma_boss", boss, 1.5)



@scene("ors")
def _ors(s):
    """Demirci Ocağı: Örs'ün demir ve bakır tarifi."""
    from ui.panels import CraftPanel
    gs = s.game_screen

    def ac(rid):
        g = gs.game
        x, y = int(g.player.x // 32), int(g.player.y // 32)
        if g.world.obj_at(x + 1, y) is None:
            g.world.place("furnace", x + 1, y)
        for k, n in (("copper_ingot", 6), ("stone", 12), ("coal", 3)):
            g.inventory.add(k, n) if not g.inventory.count(k) else None
        gs.open_panel(CraftPanel(gs, station="furnace")) if gs.panel is None else None
        gs.panel.select(rid)
        g.messages.clear()
    s.set_setting("ui_theme37", "liquid")
    yield (None, lambda: s.world("infinite", seed=12345), 5.0)
    yield (None, gs.close_all43, 1.5)
    yield (None, lambda: ac("st_anvil"), 4.0)
    yield ("ors_demir", lambda: None, .3)
    yield (None, lambda: ac("copper_anvil"), 1.2)
    yield ("ors_bakir", lambda: None, .3)



@scene("cocuk")
def _cocuk(s):
    """Çocuk köylüler: köy meydanında kendi hâllerinde oynarken ve konuşurken. WF_BIOME=a,b"""
    gs = s.game_screen
    want = os.environ.get("WF_BIOME", "green_forest,snowy_forest,swamp,luminous_forest").split(",")

    def a():
        s.set_setting("tutorial", False)
        s.world("infinite", seed=12345)
    yield (None, a, 2.0)

    def go(b):
        from game.villages import village_at
        g = gs.game
        gs.close_all43()
        q = [(max(abs(x), abs(y)), v) for x in range(-22, 23) for y in range(-22, 23) for v in [village_at(g.world, x, y)] if v and v["biome"] == b]
        if not q:
            print("DBG köy yok", b)
            return
        v = min(q, key=lambda q: q[0])[1]
        g.time = 0.42
        g.player.x, g.player.y = (v["cx"] + .5) * 32, (v["cy"] - 2.5) * 32
        g.creative = True

    def dur(b):
        g = gs.game
        print("DBG", b, [(k.name, k.d["female"], k.look, k.inside) for k in g.kids44], {k: v["mode"] for k, v in g._play44.items()})

    def konus():
        g = gs.game
        k = next((k for k in g.kids44 if not k.inside), None)
        if k:
            g.player.x, g.player.y = k.x - 22, k.y
            g.player.facing = (1, 0)
            g.player.action_cd = 0
            g.interact()
            print("DBG konus", k.name, k.bubble)
    for b in want:
        yield (None, lambda b=b: go(b), 7.0)
        yield ("cocuk_" + b, lambda b=b: dur(b), .1)
        yield (None, konus, .6)
        yield ("cocuk_" + b + "_konus", lambda: None, .1)


if __name__ == "__main__":
    T.Shots().run()
