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


@scene("cam")
def _cam(s):
    md = os.environ.get("WF_MODE", "klasik")

    def a():
        s.set_setting("ui_mode37", md)
        s.set_setting("ui_theme37", os.environ.get("WF_THEME", "liquid"))
        g = s.world("infinite", seed=12345)
        give(g, ("wood", 64), ("stone", 40), ("iron_ingot", 12), ("copper_sword", 1), ("bread", 5), ("torch", 9))
    yield (None, a, 3.0)
    yield ("cam_hud_" + md, lambda: s.game_screen.game.messages.clear(), 0.6)
    yield ("cam_canta_" + md, lambda: s.game_screen._open_bag(), 1.2)

    def cr():
        from ui.panels import CraftPanel
        s.game_screen.panel.dismiss()
        s.game_screen.open_panel(CraftPanel(s.game_screen))
    if md == "klasik" or os.environ.get("WF_ALL"):
        yield ("cam_uretim_" + md, cr, 1.5)
        yield (None, lambda: s.game_screen.panel.dismiss(), 0.5)
        yield ("cam_menu_" + md, lambda: s.goto("menu"), 1.5)


class _T(object):
    """Elle dokunma: pencere üstünde parmak hareketi."""

    def __init__(self, x, y):
        from kivy.input.providers.mouse import MouseMotionEvent
        from kivy.core.window import Window
        W, H = Window.size
        self.W, self.H = float(W), float(H)
        self.t = MouseMotionEvent("m", "s%d" % id(self), [x / W, y / H, "left"], is_touch=True, type_id="touch")

    def go(self, kind, x, y):
        from kivy.base import EventLoop
        self.t.move([x / self.W, y / self.H, "left"])
        EventLoop.post_dispatch_input(kind, self.t)


BAG = [("wood", 64), ("pine_wood", 32), ("stone", 64), ("iron_ingot", 24), ("copper_ingot", 18), ("coal", 41),
       ("emerald_sword", 1), ("diamond_pickaxe", 1), ("star_helmet", 1), ("gold_chest", 1), ("bread", 7), ("cooked_meat", 12),
       ("berry", 23), ("apple", 9), ("bandage", 5), ("health_potion", 3), ("torch", 1), ("torch", 1), ("rope", 14),
       ("leather", 22), ("cloth", 16), ("amethyst", 11), ("ruby", 6), ("sapphire", 8), ("birch_wood", 20),
       ("workbench", 1), ("anvil", 1), ("leather_satchel", 1), ("arrow", 40), ("fishing_rod", 1), ("seed_wheat", 15),
       ("clay", 30), ("scroll_charged_strikes", 1), ("grimoire_lightning", 1), ("bucket_mix_hr", 1), ("glass", 10), ("feather", 19), ("bone", 13), ("honey", 4)]


def fill(g):
    from game.items import ITEMS
    for i in range(g.inventory.size):
        g.inventory.slots[i] = None
    miss = []
    for k, n in BAG:
        if k not in ITEMS:
            miss.append(k)
            continue
        g.inventory.add(k, n)
    print("eksik:", miss)
    g.inventory._changed()


@scene("env")
def _env(s):
    md = os.environ.get("WF_MODE", "klasik")
    gs = s.game_screen

    def a():
        s.set_setting("ui_mode37", md)
        s.set_setting("ui_theme37", os.environ.get("WF_THEME", "liquid"))
        g = s.world("infinite", seed=12345)
        fill(g)
        g.kit_put(6, "sword")
    yield (None, a, 3.0)

    def bag(nm):
        s.set_setting("inv_names", nm)
        if gs.panel is not None:
            gs.panel.dismiss()
        gs.game.messages.clear()
        gs.open_panel(__import__("ui.panels", fromlist=["x"]).InventoryPanel(gs, names=nm))
    yield ("env_ad_" + md, lambda: bag(True), 1.3)

    def sel():
        gs.panel.sel = 2
        gs.panel.refresh()
    yield ("env_ad_sec_" + md, sel, 0.4)
    yield (None, lambda: gs.panel.dismiss(), 0.4)

    def b2():
        bag(False)
        sel()
    yield ("env_kart_" + md, b2, 1.3)
    yield ("env_kit_" + md, lambda: gs.panel._open_kit(), 1.0)
    yield (None, lambda: gs.panel.dismiss(), 0.6)
    yield ("env_ekip_" + md, lambda: gs.panel._open_equipment(), 1.0)
    yield (None, lambda: gs.panel.dismiss(), 0.6)
    q = {}

    def press(i):
        p = gs.panel
        v = next(z for z in p.slots if z.index == i)
        x, y = v.to_window(*v.center)
        q["t"] = _T(x, y)
        q["t"].go("begin", x, y)
        q["xy"] = (x, y)
    yield (None, lambda: gs.game.inventory.swap(9, 12), 0.1)
    yield ("env_liste_" + md, lambda: press(9), 1.0)

    def up():
        q["t"].go("end", *q["xy"])
    yield (None, up, 0.2)

    def close():
        from kivy.core.window import Window
        from ui.v1043_slots import StackMenu
        for w in list(Window.children):
            if isinstance(w, StackMenu):
                w._ask()
    yield ("env_miktar_" + md, close, 0.5)

    def half():
        from kivy.core.window import Window
        from ui.v1043_slots import StackMenu
        for w in list(Window.children):
            if isinstance(w, StackMenu):
                w._part(w.q)
    yield (None, half, 0.6)
    yield (None, lambda: press(9), 0.1)

    def drag():
        v = next(z for z in gs.panel.slots if z.index == 58)
        x, y = v.to_window(*v.center)
        q["t"].go("update", (x + q["xy"][0]) / 2, (y + q["xy"][1]) / 2)
        q["t"].go("update", x, y)
        q["xy"] = (x, y)
    yield ("env_surukle_" + md, drag, 0.3)
    yield (None, up, 0.4)
    yield (None, lambda: print("58:", gs.game.inventory.slots[58], "9:", gs.game.inventory.slots[9]), 0.1)

    def kese():
        i = next(i for i, z in enumerate(gs.game.inventory.slots) if z and z[0] == "leather_satchel")
        gs.panel.sel = i
        gs.panel._use()
        for k in (10, 11, 12):
            gs.panel._from_bag(gs.panel.pslots[k])
    yield ("env_kese_" + md, kese, 1.0)
    yield (None, lambda: gs.panel.dismiss(), 0.5)
    yield ("env_uretim_" + md, lambda: gs.panel._open_craft(), 1.2)
    yield (None, lambda: gs.panel.dismiss(), 0.5)
    yield (None, lambda: print("üstteki:", type(gs.panel).__name__), 0.1)


@scene("malzeme")
def _mz(s):
    gs = s.game_screen

    def a():
        from game.items import ITEMS
        s.set_setting("ui_theme37", os.environ.get("WF_THEME", "liquid"))
        g = s.world("infinite", seed=12345)
        clear(g, 9, tile=None)
        for k, n in (("pine_wood", 40), ("birch_wood", 22), ("wood", 64), ("stone", 64), ("blk_snow", 30), ("blk_glass", 12),
                     ("granite", 20), ("sandstone", 18), ("plate_iron", 9), ("blk_honey", 6), ("stone_carved", 14), ("cherry_wood", 11)):
            if k in ITEMS:
                g.inventory.add(k, n)
            else:
                print("yok", k)
        g.recent43 = ["pine_wood", "stone", "blk_glass"]
        w, px, py = g.world, int(g.player.x // 32), int(g.player.y // 32)
        for x in range(4):
            for y in range(3):
                w.place("wood_floor", px + 2 + x, py + 1 + y)["data"]["wood"] = "pine_wood"
                if (x in (0, 3) or y == 2) and not (x == 1 and y == 0):
                    w.place("block_wall", px + 2 + x, py + 1 + y)["data"]["wood"] = "stone"
    yield (None, a, 2.0)
    yield (None, lambda: gs.toggle_build(True), 0.5)
    yield ("mz_cubuk", lambda: None, 0.5)
    yield ("mz_odun", lambda: gs.build_bar._open_mats(), 1.0)
    yield ("mz_tas", lambda: gs.panel._tab("tas"), 0.7)
    yield ("mz_blok", lambda: gs.panel._tab("blok"), 0.7)
    yield (None, lambda: gs.panel.dismiss(), 0.5)

    def plan():
        from ui.v1043_mats import start_mode
        gs.toggle_build(False)
        start_mode(gs, "save", None)
        g = gs.game
        px, py = int(g.player.x // 32), int(g.player.y // 32)
        gs.plan43["a"], gs.plan43["b"] = (px + 1, py), (px + 6, py + 4)
    yield ("mz_sec", plan, 0.7)

    def save():
        from ui.v1043_mats import PlanPanel, stop_mode
        g = gs.game
        px, py = int(g.player.x // 32), int(g.player.y // 32)
        stop_mode(gs)
        g.do43("plan_save", px + 1, py, px + 6, py + 4)
        gs.open_panel(PlanPanel(gs))
    yield ("mz_plan", save, 1.0)

    def put():
        g = gs.game
        gs.panel._put()
        px, py = int(g.player.x // 32), int(g.player.y // 32)
        gs.plan43["at"] = (px - 6, py - 1)
    yield ("mz_kur", put, 0.7)
    yield ("mz_bitti", lambda: gs.planbar43._go(), 0.7)


@scene("yigin")
def _yigin(s):
    """Pencereler üst üste: alttaki kapanmaz, çarpı ve geri tuşu yalnız üsttekini kapatır."""
    gs = s.game_screen
    from kivy.uix.modalview import ModalView
    from kivy.core.window import Window

    def names():
        return [type(p).__name__ for p in gs.stack43()]

    def esc():
        gs._kdown(None, 27, 0, "", [])

    def chk(what, want):
        n = names()
        print("OK " if n == want else "HATA", what, n, "" if n == want else want)

    def a():
        s.set_setting("ui_theme37", os.environ.get("WF_THEME", "liquid"))
        s.world("infinite", seed=12345)
        clear(gs.game)
        gs.game.options["cheats"] = True
    yield (None, a, 2.0)

    from ui.pause import PauseMenu
    steps = []

    def do(what, fn, want, shot=None):
        steps.append((what, fn, want, shot))
    do("menü", lambda: gs.open_panel(PauseMenu(gs)), ["PauseMenu"])
    do("günlük", lambda: gs.panel.btn_journal.dispatch("on_release"), ["JournalPanel", "PauseMenu"], "yigin_gunluk")
    do("geri", esc, ["PauseMenu"], "yigin_menu")
    do("yetenek", lambda: gs.panel.btn_skills.dispatch("on_release"), ["SkillPanel", "PauseMenu"], "yigin_yetenek")
    do("geri", esc, ["PauseMenu"])
    do("topluluk", lambda: gs.panel.btn_community.dispatch("on_release"), ["CommunityPanel", "PauseMenu"])
    do("geri", esc, ["PauseMenu"])
    do("hayvan", lambda: gs.panel.btn_pets.dispatch("on_release"), ["PetsWindow", "PauseMenu"])
    do("geri", esc, ["PauseMenu"])
    do("hile", lambda: gs.panel._cheats(), ["CheatsPanel", "PauseMenu"])
    do("geri", esc, ["PauseMenu"])
    do("ayarlar", lambda: gs.panel.btn_settings.dispatch("on_release"), ["PauseMenu"], "yigin_ayar")
    do("ayarlar kapandı", esc, ["PauseMenu"])
    do("oyun", esc, [])
    do("çanta", gs._open_bag, ["InventoryPanel"])
    do("üretim", lambda: gs.panel._open_craft(), ["CraftPanel", "InventoryPanel"])
    do("geri", esc, ["InventoryPanel"])
    do("ekipman", lambda: gs.panel._open_equipment(), ["EquipmentWindow", "InventoryPanel"])
    do("envantere dön", lambda: gs.panel._back(), ["InventoryPanel"])
    do("kutular", lambda: gs.panel._open_kit(), ["KitWindow", "InventoryPanel"])
    do("hepsi", gs.close_all43, [])
    for i, (w, fn, want, shot) in enumerate(steps):
        yield (None, fn, 0.7)
        yield (shot, lambda w=w, want=want: chk(w, want), 0.3)


@scene("kutu")
def _kutu(s):
    """Alet ve İhtiyaç 6x4, Ekipman ve Ayrıntı: ekranın ortasında."""
    gs = s.game_screen

    def a():
        s.set_setting("ui_theme37", os.environ.get("WF_THEME", "liquid"))
        s.world("infinite", seed=12345)
        clear(gs.game)
    yield (None, a, 2.0)

    def b():
        from game.v1038_kit import KIT_INDEX
        g = gs.game
        for k, it, n in (("sword", "iron_sword", 1), ("pickaxe", "gold_pickaxe", 1), ("axe", "iron_axe", 1), ("shovel", "copper_shovel", 1),
                         ("sickle", "copper_sickle", 1), ("halberd", "amethyst_halberd", 1), ("rod", "fishing_rod", 1),
                         ("spear", "copper_spear", 1), ("hammer", "iron_hammer", 1), ("food", "cooked_meat", 8), ("food2", "bread", 5),
                         ("water", "boiled_water", 4), ("light", "torch", 6), ("bandage", "bandage", 5), ("ammo", "arrow", 24),
                         ("link", "link_tool", 1), ("harvester", "veh_harvester", 1), ("drill", "veh_drill", 1), ("raft", "raft", 1),
                         ("balloon", "veh_balloon", 1)):
            from game.items import ITEMS
            if it in ITEMS:
                g.kit.slots[KIT_INDEX[k]] = [it, n]
            else:
                print("YOK", it)
        for k, n in (("bread", 9), ("iron_ingot", 20), ("rope", 12), ("cooked_meat", 3)):
            g.inventory.add(k, n)
        g.messages.clear()
        gs._open_bag()
    yield (None, b, 0.8)

    def c():
        from ui.v1043_inv import KitWindow
        gs.open_over(KitWindow(gs))
    yield ("kutu_alet", c, 0.9)

    def d():
        gs.panel._tap("balloon")
    yield ("kutu_arac", d, 0.6)

    def e():
        from ui.equip38 import EquipmentWindow
        gs.panel.dismiss()
        gs.open_over(EquipmentWindow(gs))
    yield ("kutu_ekipman", e, 1.0)

    def f():
        gs.panel.dismiss()
    yield (None, f, 0.6)

    def h():
        gs.panel.sel = 1
        gs.panel.refresh()
        gs.panel._detail()
    yield ("kutu_ayrinti", h, 0.9)


@scene("sandik")
def _sandik(s):
    gs = s.game_screen

    def a():
        s.set_setting("ui_theme37", os.environ.get("WF_THEME", "liquid"))
        s.world("infinite", seed=12345)
    yield (None, a, 2.0)

    def b():
        g = gs.game
        w, (x, y) = g.world, g.front_tile()
        clear(g)
        for i, k in enumerate(("bond_chest", "saddle_chest", "lock_chest", "carpenter", "chest")):
            w.place(k, x - 2 + i, y - 1)
        s.o = {w.obj_at(x - 2 + i, y - 1)["kind"]: w.obj_at(x - 2 + i, y - 1) for i in range(5)}
        for k, n in (("bread", 9), ("iron_ingot", 20), ("rope", 12), ("saddle_chest", 1)):
            g.inventory.add(k, n)
        o = s.o["saddle_chest"]
        o["data"]["items"][:3] = [["bread", 5], ["iron_ingot", 12], ["amethyst", 4]]
        g.messages.clear()
    yield ("san_dunya", b, 0.8)

    def c(k):
        gs.game.open_chest = s.o[k]
    yield ("san_heybe", lambda: c("saddle_chest"), 0.9)
    yield (None, lambda: (gs.panel.dismiss() if gs.panel else None, gs.game._demolish(s.o["saddle_chest"])), 0.6)
    yield (None, lambda: gs._open_bag(), 0.9)
    yield ("san_env", lambda: None, 0.2)
    yield (None, lambda: gs.panel.dismiss(), 0.5)
    yield ("san_sifre", lambda: setattr(gs.game, "ui_request", ("lock43", [s.o["lock_chest"]["id"], "set"])), 0.9)

    def d():
        for q in "4712":
            gs.panel._digit(q)
        gs.panel._ok()
    yield (None, d, 0.6)
    yield ("san_kilit", lambda: c("lock_chest"), 0.9)
    yield (None, lambda: gs.panel.dismiss(), 0.5)

    def e():
        gs.game.open_craft = "carpenter"
    yield ("san_marangoz", e, 1.2)


@scene("takvim")
def _takvim(s):
    gs = s.game_screen

    def a():
        s.set_setting("ui_theme37", os.environ.get("WF_THEME", "liquid"))
        s.world("infinite", seed=12345)
    yield (None, a, 2.0)

    def b():
        from ui.v1043_calendar import CalendarPanel
        gs.game.day = 13
        gs.open_panel(CalendarPanel(gs))
    yield ("tak_15", b, 0.9)
    yield ("tak_oyun", lambda: gs.panel.dismiss(), 0.7)

    def c():
        from ui.v1043_calendar import CalendarPanel
        gs.game.rules["season_days"] = 90
        gs.game.day = 165
        gs.open_panel(CalendarPanel(gs))
    yield ("tak_90", c, 0.9)


@scene("tarla")
def _ciftlik(s):
    gs = s.game_screen

    def a():
        s.set_setting("ui_theme37", os.environ.get("WF_THEME", "liquid"))
        s.world("infinite", seed=12345)
    yield (None, a, 2.0)

    def b():
        from game.biomes import GRASS
        from game.v1043 import farm_data as FD
        g = gs.game
        g.time = 0.45
        g.day = 20
        w = g.world
        px, py = int(g.player.x // 32), int(g.player.y // 32)
        clear(g, 13, GRASS)
        ks = list(FD.CROPS43)
        for i, k in enumerate(ks):
            x, y = px - 5 + i % 10, py - 2 - (i // 10) * 2 + 0
            f = w.place("farmland", x, y)
            f["data"].update({"soil": GRASS, "crop": k, "g": 1.0, "w": 9e9, "f": 0, "sick": False, "t": g.play_time})
        for i, k in enumerate(FD.FRUIT_TREES):
            w.place(k, px - 5 + i * 3, py + 3)
        for i, k in enumerate(("kitchen_bench", "drying_rack", "smoker", "beehive", "compost_bin", "scarecrow")):
            o = w.place(k, px + 6 + (i % 3) * 2, py - 1 + (i // 3) * 2)
            if k == "beehive":
                o["data"].update({"n": 2, "fl": 5, "ft": g.play_time})
        for i, k in enumerate(("bloom_deer", "ember_bird", "mist_fox", "night_owl")):
            an = g.animals.spawn_at(k, px - 4 + i * 2, py + 1, 0)
            if an:
                an.age = "adult"
                an.sleep = False
        g.world.set_tile(px + 5, py + 3, GRASS)
        for i, k in enumerate(FD.SPICE):
            w.place("flower_pot" if i % 2 else "flower_red", px + 5 + i, py + 2) if False else None
    yield ("cif_dunya", b, 0.35)

    def c():
        g = gs.game
        g.dev_station = None
        px, py = int(g.player.x // 32), int(g.player.y // 32)
        for k in ("kitchen_bench",):
            o = g.world.obj_at(px, py + 1)
            if o:
                g.world.remove_object(o)
            o = g.world.place(k, px, py + 1)
            for iid in ("tomato", "cucumber", "onion", "pepper", "lettuce", "bread", "honey"):
                g.inventory.add(iid, 4)
            g.player.dir = "up"
            g._interact_object(o)
    yield ("cif_mutfak", c, 1.0)

    def d():
        if gs.panel:
            gs.panel.dismiss()
        gs._open_bag()
    yield ("cif_canta", d, 1.0)


@scene("mekanizma")
def _mekanizma(s):
    gs = s.game_screen

    def a():
        s.set_setting("ui_theme37", os.environ.get("WF_THEME", "liquid"))
        s.world("infinite", seed=12345)
    yield (None, a, 2.0)

    def b():
        from game.biomes import GRASS, WATER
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
        lv, sn, ga = P("lever43", -5, 3), P("day_sensor", -5, 1), P("gate_or", -3, 2)
        dr, lm, tm, bl = P("blast_door", -1, 3), P("lamp", -1, 1), P("timer43", -5, -1, s=0), P("silver_bell", -3, -1)
        for q, r in ((lv, ga), (sn, ga), (ga, dr), (ga, lm), (tm, bl)):
            M.link(g, q, r)
        M.tap(g, lv)
        bs, mi = P("beam_sensor", -5, -3, d="right"), P("wall_mirror", -1, -3, d="up")
        for i in range(4):
            P("conveyor43", 1 + i, 3, d="right")
        ch = P("chest", 5, 3)
        P("mover_arm", 6, 3, d="right")
        P("icebox43", 7, 3)
        for i, k in enumerate(("wood", "tomato", "iron_ingot")):
            w.spawn_drop([k, 5], (px + 1.4 + i) * 32, (py + 3.5) * 32, delay=9)
        w.set_tile(px + 9, py - 3, WATER)
        w.set_tile(px + 9, py - 2, WATER)
        P("water_pump", 8, -3)
        for i in range(3):
            P("water_pipe", 5 + i, -3)
        P("water_pipe", 5, -2)
        sp = P("sprinkler43", 4, -3)
        P("water_tap", 5, -1)
        for i in range(5):
            f = P("farmland", 2 + i, -4)
            f["data"].update({"soil": GRASS, "crop": ("cabbage", "pepper", "sunflower", "beet", "lettuce")[i], "g": 1.0, "w": -1, "f": 0,
                              "sick": False, "t": g.play_time})
        P("harvester43", 1, -3, cd=9e9)
        for i in range(5):
            w.place("rail", px + 1 + i, py + 1)
        w.place("minecart", px + 1, py + 1)
        P("rail_boost", 3, 1)
        P("rail_switch", 5, 1, d="up")
        P("launch_pad", 1, -1, d="right")
        for i, k in enumerate(("arrow_launcher", "electric_fence", "poison_trap", "ember_mine")):
            P(k, -9 + i % 2, 2 - (i // 2) * 2, d="left")
        for i, k in enumerate(("ruby_stove", "cooler43", "safe43", "star_lantern", "water_filter43", "battery43")):
            P(k, 7 + i % 2 * 1, 1 - i // 2, on=False) if i < 2 else P(k, -9 + i % 2, -2 - (i // 2) + 1)
        g.inventory.slots[0] = ["link_tool", 1]
        g.hotbar_index = 0
        g.player.dir = "down"
    yield ("mek_dunya", b, 2.6)


@scene("kamp")
def _kamp(s):
    gs = s.game_screen

    def a():
        s.set_setting("ui_theme37", os.environ.get("WF_THEME", "liquid"))
        s.world("infinite", seed=int(os.environ.get("WF_SEED", "5")))
    yield (None, a, 2.0)
    from game.v1042 import sites as S

    def go(b, d):
        def f():
            g = gs.game
            g.time = 0.5
            if d:
                g.depth = d
                g.world = g.get_layer(d)
            w = g.world
            q = next(q for r in range(40) for cy in range(-r, r + 1) for cx in range(-r, r + 1) if max(abs(cx), abs(cy)) == r
                     for q in (S.plan(w, "camp43", cx, cy),) if q and q["b"] == b)
            g.player.x, g.player.y = (q["c"][0] + 0.5) * 32, (q["c"][1] + 0.4) * 32
            w.ensure_chunks(g.player.x, g.player.y, budget=99)
            g.animals.animals[:] = []
            g.player.dir = "up"
        return f
    for b, d in (("snowy_forest", 0), ("desert", 0), ("mushroom_caverns", 1), ("spider_webs", 3)):
        try:
            yield ("kamp_" + b, go(b, d), 2.4)
        except StopIteration:
            print("yok", b)

    def har():
        g = gs.game
        g.depth = 0
        g.world = g.get_layer(0)
        for i, k in enumerate(("treasure_map", "temple_map", "ore_map", "site_map43", "site_map43", "site_map43")):
            g.inventory.slots[i] = [k, 1]
        from game.v1043 import maps43 as M
        for _ in range(3):
            M.assign_maps(g)
        gs._open_bag()
    yield ("harita_env", har, 1.2)


@scene("arazi")
def _arazi(s):
    """Göl kıyısı ve tepeler: WF_AT='dx,dy;dx,dy'."""
    gs = s.game_screen

    def a():
        s.set_setting("ui_theme37", "liquid")
        if os.environ.get("WF_PACK"):
            s.set_setting("texture_pack", os.environ["WF_PACK"])
        s.world("infinite", seed=12345)
    yield (None, a, 2.0)
    home = []
    for i, q in enumerate(os.environ.get("WF_AT", "100,60;-180,-120;-200,60").split(";")):
        dx, dy = map(int, q.split(","))

        def b(dx=dx, dy=dy):
            g = gs.game
            if not home:
                home[:] = [int(g.player.x // 32), int(g.player.y // 32)]
            g.time = 0.5
            g.player.x, g.player.y = (home[0] + dx) * 32 + 16, (home[1] + dy) * 32 + 16
            g.animals.animals[:] = []
            g.messages[:] = []
        yield (None, b, 2.5)
        yield ("arazi_%s%d" % (os.environ.get("WF_TAG", ""), i), b, 0.5)


@scene("kalinti")
def _kalinti(s):
    """Doğal yapılar: WF_BIOME=biyom,biyom · WF_YAPI=house,tower,maze."""
    gs = s.game_screen
    from game.v1042 import sites as S

    def a():
        s.set_setting("ui_theme37", "liquid")
        if os.environ.get("WF_PACK"):
            s.set_setting("texture_pack", os.environ["WF_PACK"])
        s.world("infinite", seed=12345)
    yield (None, a, 2.0)
    done = set()

    def go(want, seen):
        g = gs.game
        w = g.world
        for r in range(0, 26):
            for cy in range(-r, r + 1):
                for cx in range(-r, r + 1):
                    if max(abs(cx), abs(cy)) != r:
                        continue
                    p = S.plan(w, "struct", cx, cy)
                    if p and p["id"] not in seen and not p.get("water") and (want is None or p["b"] in want) and \
                            sum(v[0] in ("wall", "wall_low") for v in p["obj"].values()) > 12:
                        seen.add(p["id"])
                        g.time = 0.5
                        g.player.x, g.player.y = p["c"][0] * 32 + 16, (p["c"][1] - 1) * 32
                        g.animals.animals[:] = []
                        g.messages[:] = []
                        if os.environ.get("WF_NOHUD"):
                            hide_hud(gs)
                        print("yapı", p["b"], p["name"], p["c"])
                        return
    for i in range(int(os.environ.get("WF_N", "3"))):
        yield (None, lambda: go(os.environ["WF_BIOME"].split(",") if os.environ.get("WF_BIOME") else None, done), 3.0)
        yield ("kalinti_%s%d" % (os.environ.get("WF_TAG", ""), i), lambda: None, 0.3)


@scene("hayvan")
def _hayvan(s):
    """Evcil Hayvanlar penceresinin kareleri: tek hayvan ve çok hayvan."""
    gs = s.game_screen
    from ui.v1043_pets import PetsWindow, PetRelease, PetGear, PetBag, PetName
    from game.entities import Animal, SPECS
    from game.ecosystem import eco

    def a():
        s.set_setting("ui_theme37", os.environ.get("WF_THEME", "liquid"))
        s.world("infinite", seed=12345)
        clear(gs.game)
        gs.game.time = 0.5
    yield (None, a, 2.0)

    def add(kinds):
        g = gs.game
        for i, k in enumerate(kinds):
            q = Animal(k, g.player.x - 200 + i * 9, g.player.y + 90, g.rng)
            g.animals.eco_new(q)
            q.age = "adult"
            g.make_pet(q)
            q.pet["loyalty"] = 30 + (i * 17) % 70
            q.hunger, q.thirst, q.energy = 80 - (i * 13) % 60, 90 - (i * 7) % 50, 95 - (i * 11) % 70
            g.animals.animals.append(q)

    def op(k=None):
        gs.close_all43()
        g = gs.game
        f = next((q.uid for q in g.all_pets() if q.kind == k), None)
        gs.open_panel(PetsWindow(gs, focus=f))
    yield (None, lambda: add(["wolf"]), 0.3)
    yield (None, op, 1.0)
    yield ("hayvan_tek", lambda: None, 0.2)
    many = [k for k in SPECS if eco(k).get("cmds")]
    yield (None, lambda: add((many * 4)[:29]), 0.5)
    yield (None, lambda: op("horse"), 1.0)
    yield ("hayvan_cok", lambda: None, 0.2)

    def over(c):
        op("horse")
        gs.open_over(c(gs, gs.panel.sel))
    for c in (PetRelease, PetGear, PetBag, PetName):
        yield (None, lambda c=c: over(c), 1.0)
        yield ("hayvan_" + c.__name__, lambda: None, 0.2)


def hide_hud(gs):
    from ui.renderer import WorldView

    def hide(q):
        for c in q.children:
            if isinstance(c, WorldView):
                continue
            if any(isinstance(z, WorldView) for z in c.walk(restrict=True)):
                hide(c)
            else:
                c.opacity = 0
    hide(gs)


@scene("korn")
def _korn(s):
    """Doğal yapı blokları örneği: her parça büyük, ayrıca 16x16 simgeleri dosyaya."""
    gs = s.game_screen
    from game.v1043 import ruins43 as R, walls43 as W43

    def a():
        s.set_setting("ui_theme37", "liquid")
        s.world("infinite", seed=12345)
    yield (None, a, 2.0)

    def put(it, x, y, rot=0):
        g = gs.game
        return g.world.place(it, int(g.player.x // 32) + x, int(g.player.y // 32) + y, rot)

    def b():
        from game.biomes import GRASS
        g = gs.game
        g.time = 0.5
        w = g.world
        px, py = int(g.player.x // 32), int(g.player.y // 32)
        for y in range(py - 16, py + 17):
            for x in range(px - 22, px + 23):
                o = w.obj_at(x, y)
                if o:
                    w.remove_object(o)
                w.set_tile(x, y, GRASS)
        g.animals.animals[:] = []
        g.messages[:] = []

    yield (None, b, 1.0)

    def clean():
        g = gs.game
        w = g.world
        px, py = int(g.player.x // 32), int(g.player.y // 32)
        for y in range(py - 12, py + 13):
            for x in range(px - 16, px + 17):
                o = w.obj_at(x, y)
                if o:
                    w.remove_object(o)
        g.messages[:] = []

    def c1():
        from ui.renderer import WorldView
        WorldView._draw_player = lambda *a, **k: None
        B0 = "green_forest"
        for i in range(17):
            put("rk_corner__" + B0, -8 + (i % 9) * 2, 3 - (i // 9) * 3, i)
        for i, (it, rot) in enumerate((("rk_wall__", 0), ("rk_wall__", 1), ("rk_low__", 0), ("rk_low__", 1), ("rk_floor__", 0),
                                       ("rb_pillar__", 0), ("rb_rubble__", 0))):
            put(it + B0, -8 + i * 2, -3, rot)

    def room(b_, x0, y0, W, H, extra):
        for y in range(H):
            for x in range(W):
                put("rk_floor__" + b_, x0 + x, y0 + y)
        for x in range(W):
            for y in range(H):
                if not (x in (0, W - 1) or y in (0, H - 1)) or (y == 0 and x == W // 2):
                    continue
                k = ("b" if y == 0 else "t" if y == H - 1 else "") + ("l" if x == 0 else "r" if x == W - 1 else "")
                low = (x, y) in ((1, H - 1), (W - 1, 1))
                if len(k) == 2:
                    put("rk_corner__" + b_, x0 + x, y0 + y, W43.CORNERS.index(k))
                else:
                    put(("rk_low__" if low else "rk_wall__") + b_, x0 + x, y0 + y, 1 if k in "lr" else 0)
        for (p, x, y) in extra:
            it = R.item_for(p, b_)
            if it:
                put(it, x0 + x, y0 + y)

    def c2(rs):
        clean()
        for r_ in rs:
            room(*r_)
    hide = {}

    def nohud():
        if os.environ.get("WF_NOHUD"):
            hide_hud(gs)

    yield (None, nohud, 0.1)
    yield ("korn_a", c1, 1.0)
    yield ("korn_b", lambda: c2((("desert", -8, -2, 5, 5, (("obelisk", 1, 2), ("pots", 3, 2))),
                                 ("snowy_forest", -2, -2, 5, 5, (("pillar", 1, 2), ("ice", 3, 2))),
                                 ("fossil_gallery", 4, -2, 5, 5, (("fossil", 1, 2), ("bone", 3, 2))))), 1.0)
    yield ("korn_c", lambda: c2((("coral_shores", -8, -2, 5, 5, (("coral", 1, 2), ("shell", 3, 2))),
                                 ("magma_chambers", -2, -2, 5, 5, (("ember", 1, 2), ("pillar", 3, 2))),
                                 ("crystal_caverns", 4, -2, 5, 5, (("crystal", 1, 2), ("rune", 3, 2))))), 1.0)

    def icons():
        from ui import v1043_ruins as U
        from PIL import Image
        os.makedirs("/tmp/s43/rk", exist_ok=True)
        n = 0
        for it in R.RB:
            t = gs.app.sprites.tex.get("icon_" + it) or U.icon(gs.app.sprites, it)
            if t is None:
                print("SİMGE YOK", it)
                continue
            im = Image.frombytes("RGBA", t.size, t.pixels)
            if t.tex_coords[1] < t.tex_coords[5]:
                im = im.transpose(Image.FLIP_TOP_BOTTOM)
            im.save("/tmp/s43/rk/%s.png" % it)
            n += 1
        print("simge", n)
    yield (None, icons, 0.6)

    def inv():
        g = gs.game
        for i, k in enumerate(("rk_low__desert", "rk_corner__desert", "rk_wall__desert", "rk_floor__desert", "rb_obelisk__desert",
                               "wood_corner", "wood_wall")):
            g.inventory.slots[9 + i] = [k, 5]
        gs._open_bag()
        sp = gs.app.sprites
        for t, n in ((sp.icon("wood_low"), "ham"), (sp.icon("rk_low__desert"), "rk"), (sp.tex.get("wood_door"), "kapi"), (sp.icon("wood_corner"), "kose")):
            px, (w_, h_) = t.pixels, t.size
            print("DBG", n, type(t).__name__, t.tex_coords[:8], [sum(px[(y * w_ + x) * 4 + 3] > 0 for x in range(w_)) for y in (0, 1, 2, 3, h_ - 4, h_ - 3, h_ - 2, h_ - 1)])
    yield ("korn_inv", inv, 1.0)


@scene("duvar")
def _duvar(s):
    gs = s.game_screen

    def a():
        s.set_setting("ui_theme37", "liquid")
        if os.environ.get("WF_PACK"):
            s.set_setting("texture_pack", os.environ["WF_PACK"])
        s.world("infinite", seed=12345)
    yield (None, a, 2.0)

    def b():
        from game.biomes import GRASS
        g = gs.game
        g.time = 0.5
        w = g.world
        px, py = int(g.player.x // 32), int(g.player.y // 32)
        clear(g, 16, GRASS)
        for y in range(py - 16, py + 17):
            for x in range(px - 22, px + 23):
                o = w.obj_at(x, y)
                if o:
                    w.remove_object(o)
                w.set_tile(x, y, GRASS)
        g.animals.animals[:] = []

        def P(k, x, y, m=None, **d):
            o = w.place(k, px + x, py + y)
            if o is None:
                print("KONMADI", k, x, y)
                return None
            o["data"].update(d)
            if m:
                o["data"]["wood"] = m
            return o

        from game.v1043 import walls43 as W43

        def wall(x, y, v, m):
            c = v in W43.CORNERS
            o = w.place(W43.CORNER if c else "wood_wall", px + x, py + y, W43.CORNERS.index(v) if c else int(v == "v"))
            if m:
                o["data"]["wood"] = m

        def room(x0, y0, W, H, m, floor, door=True, win=False):
            for y in range(H if floor else 0):
                for x in range(W):
                    P("wood_floor", x0 + x, y0 + y)
            for x in range(W):
                for y in range(H):
                    if not (x in (0, W - 1) or y in (0, H - 1)):
                        continue
                    if door and y == 0 and x == W // 2:
                        P("wood_door", x0 + x, y0 + y)
                    elif win and y == 0 and x == 1 or win and x == W - 1 and y == 2:
                        P("wood_window", x0 + x, y0 + y, m)
                    else:
                        k = ("b" if y == 0 else "t" if y == H - 1 else "") + ("l" if x == 0 else "r" if x == W - 1 else "")
                        wall(x0 + x, y0 + y, k if len(k) == 2 else "v" if k in "lr" else "h", m)
        room(-9, 0, 5, 5, None, True, win=True)
        room(-3, 0, 5, 5, "stone_brick", False, win=True)
        room(3, 0, 5, 5, os.environ.get("WF_MAT", "brick"), True)
        room(-9, -6, 4, 4, "cherry_wood", False, door=False)
        for x, y, v in ((-4, -2, "tl"), (-3, -2, "h"), (-2, -2, "t_down"), (-1, -2, "h"), (0, -2, "tr"), (-4, -3, "v"), (-2, -3, "v"),
                        (0, -3, "v"), (-4, -4, "t_right"), (-3, -4, "h"), (-2, -4, "cross"), (-1, -4, "h"), (0, -4, "t_left"),
                        (-4, -5, "v"), (-2, -5, "v"), (0, -5, "v"), (-4, -6, "bl"), (-3, -6, "h"), (-2, -6, "t_up"), (-1, -6, "h"), (0, -6, "br"),
                        (2, -2, "end_l"), (3, -2, "end_r"), (5, -2, "end_t"), (5, -3, "end_b")):
            wall(x, y, v, "stone")
        # L biçimli oda: iç köşe
        for x in range(4):
            for y in range(3):
                if not (x > 1 and y > 1):
                    P("wood_floor", 2 + x, -7 + y)
        for x, y, v in ((2, -7, "bl"), (3, -7, "h"), (4, -7, "h"), (5, -7, "br"), (5, -6, "tr"), (4, -6, "h"), (3, -5, "tr"), (2, -5, "tl"), (2, -6, "v"), (4, -5, "bl_in")):
            wall(x, y, v, "plate_iron")
        if os.environ.get("WF_NOHUD"):
            from ui.renderer import WorldView


            def hide(q):
                for c in q.children:
                    if isinstance(c, WorldView):
                        continue
                    if any(isinstance(z, WorldView) for z in c.walk(restrict=True)):
                        hide(c)
                    else:
                        c.opacity = 0
            hide(gs)
            g.messages[:] = []
        g.player.x, g.player.y = (px - .3) * 32, (py - .6) * 32
        g.settings_zoom = 1
    yield ("duvar_" + os.environ.get("WF_TAG", "once"), b, 2.0)


@scene("tas31")
def _tas31(s):
    """31 taşın küçük evleri (WF_PART: altışar): duvar, köşe, pencere, zemin, çit, sütun, basamak."""
    gs = s.game_screen
    yield (None, lambda: (s.set_setting("ui_theme37", "liquid"), s.world("infinite", seed=12345)), 2.0)

    def b():
        from game.v1043 import walls43 as W43
        from game.biomes import GRASS
        g = gs.game
        w = g.world
        g.time = float(os.environ.get("WF_TIME", "0.5"))
        px, py = int(g.player.x // 32), int(g.player.y // 32)
        for y in range(py - 16, py + 17):
            for x in range(px - 22, px + 23):
                o = w.obj_at(x, y)
                if o:
                    w.remove_object(o)
                w.set_tile(x, y, GRASS)
        g.animals.animals[:] = []

        def P(k, x, y, m, rot=0):
            o = w.place(k, px + x, py + y, rot)
            o["data"]["wood"] = m
        from game.v1043.blocks_data import STONES31
        ms = (os.environ["WF_MATS"].split(",") if os.environ.get("WF_MATS") else list(STONES31))[int(os.environ.get("WF_PART", "0")) * 6:][:6]
        for n, m in enumerate(ms):
            x0, y0 = -9 + (n % 3) * 6, 1 - (n // 3) * 6
            for x in range(4):
                for y in range(4):
                    P("wood_floor", x0 + x, y0 + y, m)
                    if 0 < x < 3 and 0 < y < 3:
                        continue
                    k = ("b" if y == 0 else "t" if y == 3 else "") + ("l" if x == 0 else "r" if x == 3 else "")
                    if (x, y) == (1, 0):
                        P("wood_door", x0 + x, y0 + y, "wood")
                    elif (x, y) == (2, 0):
                        P("wood_window", x0 + x, y0 + y, m)
                    elif len(k) == 2:
                        P(W43.CORNER, x0 + x, y0 + y, m, W43.CORNERS.index(k))
                    else:
                        P("wood_wall", x0 + x, y0 + y, m, int(k in "lr"))
            for k, x, y in (("wood_step", 1, 1), ("wood_fence", 4, 0), ("wood_pillar", 4, 2)):
                P(k, x0 + x, y0 + y, m)
        if os.environ.get("WF_NOHUD"):
            from ui.renderer import WorldView

            def hide(q):
                for c in q.children:
                    if isinstance(c, WorldView):
                        continue
                    if any(isinstance(z, WorldView) for z in c.walk(restrict=True)):
                        hide(c)
                    else:
                        c.opacity = 0
            hide(gs)
            g.messages[:] = []
            for q in gs.walk():
                if isinstance(q, WorldView) and hasattr(q, "_draw_player"):
                    q._draw_player = lambda *_a, **_k: None
        g.player.x, g.player.y = (px + .4) * 32, (py - .41) * 32
    n = int(os.environ.get("WF_PART", "0"))
    yield ("%s_%d" % (os.environ.get("WF_TAG", "tas31"), n), b, 2.0)


@scene("yatak")
def _yatak(s):
    """Yatak ve hayvan yatağı: 32 odun yan yana, örtü ve minder odunun kumaş renginde."""
    gs = s.game_screen
    yield (None, lambda: (s.set_setting("ui_theme37", "liquid"), s.world("infinite", seed=12345)), 2.0)

    def b():
        from game.v1043 import walls43 as W43
        from game.biomes import GRASS
        g = gs.game
        w = g.world
        g.time = 0.5
        px, py = int(g.player.x // 32), int(g.player.y // 32)
        for y in range(py - 16, py + 17):
            for x in range(px - 22, px + 23):
                o = w.obj_at(x, y)
                if o:
                    w.remove_object(o)
                w.set_tile(x, y, GRASS)
        g.animals.animals[:] = []

        def P(k, x, y, m, rot=0):
            o = w.place(k, px + x, py + y, rot)
            o["data"]["wood"] = m
        from game.v1039.blocks import WOOD_PAL
        for i, m in enumerate(WOOD_PAL):
            x, y = -13 + (i % 8) * 3, 5 - (i // 8) * 3
            P("bed", x, y, m, i % 2)
            P("pet_bed", x + 1, y, m)
        if os.environ.get("WF_NOHUD"):
            from ui.renderer import WorldView

            def hide(q):
                for c in q.children:
                    if isinstance(c, WorldView):
                        continue
                    if any(isinstance(z, WorldView) for z in c.walk(restrict=True)):
                        hide(c)
                    else:
                        c.opacity = 0
            hide(gs)
            g.messages[:] = []
            for q in gs.walk():
                if isinstance(q, WorldView) and hasattr(q, "_draw_player"):
                    q._draw_player = lambda *_a, **_k: None
        g.player.x, g.player.y = (px + .4) * 32, (py - .41) * 32
    yield ("yatak", b, 2.0)


@scene("mevsim")
def _mevsim(s):
    """Dört mevsimde orman: bütün ağaçlar, üst sırada orta boy fidanlar ve kütükler."""
    gs = s.game_screen
    yield (None, lambda: (s.set_setting("ui_theme37", "liquid"), s.world("infinite", seed=12345)), 2.0)

    def b():
        from game.v1043 import walls43 as W43
        from game.biomes import GRASS
        g = gs.game
        w = g.world
        g.time = 0.5
        px, py = int(g.player.x // 32), int(g.player.y // 32)
        for y in range(py - 16, py + 17):
            for x in range(px - 22, px + 23):
                o = w.obj_at(x, y)
                if o:
                    w.remove_object(o)
                w.set_tile(x, y, GRASS)
        g.animals.animals[:] = []

        def P(k, x, y, m, rot=0):
            o = w.place(k, px + x, py + y, rot)
            o["data"]["wood"] = m
        from game.v1043.woods_data import SAPLINGS
        ks = list(SAPLINGS)
        for i, m in enumerate(ks[:36]):
            x, y = -11 + (i % 12) * 2, -4 + (i // 12) * 3
            w.place("stump" if False else SAPLINGS[m][0], px + x, py + y)
            o = w.obj_at(px + x, py + y)
            if i % 5 == 1:
                o["data"]["mid"] = 1
                continue
            o["data"] = {}
            w.change_kind(o, m)
            if i % 7 == 3:
                o["data"]["was"] = m
                w.change_kind(o, "stump")
        if os.environ.get("WF_NOHUD"):
            from ui.renderer import WorldView

            def hide(q):
                for c in q.children:
                    if isinstance(c, WorldView):
                        continue
                    if any(isinstance(z, WorldView) for z in c.walk(restrict=True)):
                        hide(c)
                    else:
                        c.opacity = 0
            hide(gs)
            g.messages[:] = []
            for q in gs.walk():
                if isinstance(q, WorldView) and hasattr(q, "_draw_player"):
                    q._draw_player = lambda *_a, **_k: None
        g.player.x, g.player.y = (px + .4) * 32, (py - .41) * 32
    yield (None, b, 1.0)
    from game import seasons as SE
    for i, q in enumerate(("spring", "summer", "autumn", "winter")):
        yield ("mevsim_" + q, lambda i=i: gs.game.rules.__setitem__("season_offset", i * SE.SEASON_DAYS), 1.0)


@scene("odun26")
def _odun26(s):
    """26 odunun küçük evleri (WF_PART: altışar): duvar, köşe, kapı, pencere, zemin, mobilya."""
    gs = s.game_screen
    yield (None, lambda: (s.set_setting("ui_theme37", "liquid"), s.world("infinite", seed=12345)), 2.0)

    def b():
        from game.v1043 import walls43 as W43
        from game.biomes import GRASS
        g = gs.game
        w = g.world
        g.time = 0.5
        px, py = int(g.player.x // 32), int(g.player.y // 32)
        for y in range(py - 16, py + 17):
            for x in range(px - 22, px + 23):
                o = w.obj_at(x, y)
                if o:
                    w.remove_object(o)
                w.set_tile(x, y, GRASS)
        g.animals.animals[:] = []

        def P(k, x, y, m, rot=0):
            o = w.place(k, px + x, py + y, rot)
            o["data"]["wood"] = m
        from game.v1039.blocks import WOOD_PAL
        from ui.v1043_blocks import piece_icon
        for m in WOOD_PAL:                                      # Köşe Duvar simgeleri oyunda boyanır: onay resmi için kaydet
            t = piece_icon(s.sprites if hasattr(s, "sprites") else gs.sprites, "wood_corner", m)
            t.save(os.path.join(os.environ.get("WF_SHOT_OUT", "/tmp"), "kose_%s.png" % m), flipped=True)
        ms = list(WOOD_PAL)[int(os.environ.get("WF_FROM", 0)) + int(os.environ.get("WF_PART", "0")) * 6:][:6]
        for n, m in enumerate(ms):
            x0, y0 = -9 + (n % 3) * 6, 1 - (n // 3) * 6
            for x in range(4):
                for y in range(4):
                    P("wood_floor", x0 + x, y0 + y, m)
                    if 0 < x < 3 and 0 < y < 3:
                        continue
                    k = ("b" if y == 0 else "t" if y == 3 else "") + ("l" if x == 0 else "r" if x == 3 else "")
                    if (x, y) == (1, 0):
                        P("wood_door", x0 + x, y0 + y, m)
                    elif (x, y) == (2, 0):
                        P("wood_window", x0 + x, y0 + y, m)
                    elif len(k) == 2:
                        P(W43.CORNER, x0 + x, y0 + y, m, W43.CORNERS.index(k))
                    else:
                        P("wood_wall", x0 + x, y0 + y, m, int(k in "lr"))
            for k, x, y in (("table", 1, 2), ("chest", 2, 2), ("chair", 2, 1), ("wood_fence", 4, 0), ("wood_pillar", 4, 2)):
                P(k, x0 + x, y0 + y, m)
        if os.environ.get("WF_NOHUD"):
            from ui.renderer import WorldView

            def hide(q):
                for c in q.children:
                    if isinstance(c, WorldView):
                        continue
                    if any(isinstance(z, WorldView) for z in c.walk(restrict=True)):
                        hide(c)
                    else:
                        c.opacity = 0
            hide(gs)
            g.messages[:] = []
            for q in gs.walk():
                if isinstance(q, WorldView) and hasattr(q, "_draw_player"):
                    q._draw_player = lambda *_a, **_k: None
        g.player.x, g.player.y = (px + .4) * 32, (py - .41) * 32
    n = int(os.environ.get("WF_PART", "0"))
    yield ("odun26_%d" % n, b, 2.0)


@scene("mantarorman")
def _mantarorman(s):
    """Mantar Ormanı'nın kendisi: yeni mantar ağaçları kendiliğinden çıkmış."""
    gs = s.game_screen
    yield (None, lambda: (s.set_setting("ui_theme37", "liquid"), s.world("infinite", seed=12345)), 2.0)

    def b():
        g = gs.game
        w = g.world
        g.time = 0.5
        best = None
        from game.v1043.woods_data import NEW_TREES
        px, py = int(g.player.x // 32), int(g.player.y // 32)
        spots = [(px + dx, py + dy) for r in range(0, 1400, 40) for dx in range(-r, r + 1, 40) for dy in ((-r, r) if abs(dx) < r else range(-r, r + 1, 40))
                 if w.biome_at(px + dx, py + dy) == "mushroom_forest"][:60]
        for x, y in spots:
            ks = set()
            for cx in range((x - 10) >> 4, ((x + 10) >> 4) + 1):
                for cy in range((y - 5) >> 4, ((y + 5) >> 4) + 1):
                    w.load_chunk(cx, cy)
            for ty in range(y - 5, y + 6):
                for tx in range(x - 10, x + 11):
                    o = w.obj_at(tx, ty)
                    if o and o["kind"].endswith("_shroom"):
                        ks.add(o["kind"])
            if best is None or len(ks) > best[0]:
                best = (len(ks), x, y)
        print("MANTAR", len(spots), best)
        g.player.x, g.player.y = (best[1] + .5) * 32, (best[2] + .5) * 32
        g.animals.animals[:] = []
        w.ensure_chunks(g.player.x, g.player.y, 2, 3, 99)
    yield (None, b, 3.0)
    yield (None, lambda: None, 3.0)
    yield ("mantarorman", lambda: gs.game.messages.__setitem__(slice(None), []), 1.0)


@scene("uzunad")
def _uzunad(s):
    gs = s.game_screen
    yield (None, lambda: (s.set_setting("ui_theme37", "liquid"), s.world("infinite", seed=12345)), 2.0)

    def b():
        from game.items import ITEMS
        g = gs.game
        for k in sorted(ITEMS, key=lambda q: -len(ITEMS[q]["name"]))[:50]:
            g.inventory.add(k, 1)
        gs._open_bag()
    yield ("uzunad", b, 1.0)

    def c():
        gs.game.inventory.slots[20] = ["bread", 7]
        gs.panel.sel = 20
        gs.panel._detail()
    yield ("ayrinti_ekmek", c, 0.9)

    def d():
        gs.panel.dismiss()
        gs.game.inventory.slots[21] = None
        gs.game.inventory.add("m_iron_sword" if "m_iron_sword" in __import__("game.items", fromlist=["x"]).ITEMS else "iron_sword", 1)
        gs.panel.sel = next(i for i, q in enumerate(gs.game.inventory.slots) if q and "sword" in q[0])
        gs.panel._detail()
    yield ("ayrinti_kilic", d, 0.9)


@scene("altad")
def _altad(s):
    gs = s.game_screen
    yield (None, lambda: (s.set_setting("ui_theme37", "liquid"), s.world("infinite", seed=12345)), 2.0)

    def b():
        from ui.v1043_slots import name_line
        g = gs.game
        (x, y) = g.front_tile()
        clear(g)
        for k, n in (("bread", 9), ("iron_ingot", 20), ("scroll_lightning" if 0 else "rope", 12)):
            g.inventory.add(k, n)
        g.inventory.add("backpack" if 0 else "leather_bag", 1) if "leather_bag" in __import__("game.items", fromlist=["x"]).ITEMS else None
        g.world.place("chest", x, y)
        o = g.world.obj_at(x, y)
        o["data"]["items"][:2] = [["bread", 5], ["amethyst", 4]]
        g.open_chest = o
    yield (None, b, 0.8)

    def n():
        from ui.v1043_slots import name_line
        name_line(gs.panel, ["amethyst", 4])
    yield ("alt_sandik", n, 0.3)

    def k():
        gs.panel.dismiss()
        from game.items import ITEMS
        g = gs.game
        bag = next(q for q in ITEMS if ITEMS[q].get("bag_slots") == 36)
        g.inventory.slots[12] = [bag, 1, 100]
        from ui.v1043_inv import KesePanel
        gs.open_panel(KesePanel(gs, 12))
    yield (None, k, 0.9)
    yield ("alt_kese", n, 0.3)


@scene("tus")
def _tus(s):
    gs = s.game_screen

    def a():
        s.set_setting("ui_theme37", os.environ.get("WF_THEME", "liquid"))
        s.set_setting("hud_added", [])
        s.world("infinite", seed=12345)
    yield (None, a, 2.0)
    yield (None, lambda: gs.edit_layout(), 0.8)

    def add():
        from ui.v1043_keys import AddKeys
        s.k = AddKeys(gs.edit)
        for k in ("use", "x_map", "x_eat", "x_drink", "x_craft"):
            s.k._tap(k)
    yield ("tus_liste", add, 1.0)
    yield ("tus_duzen", lambda: s.k.m.dismiss(), 0.8)
    yield (None, lambda: gs.edit._done(True), 0.6)
    yield ("tus_oyun", lambda: gs.game.messages.clear(), 0.6)
    yield (None, lambda: s.set_setting("hud_added", []), 0.3)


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


@scene("kolay")
def _kolay(s, only=os.environ.get("WF_PART")):
    """Kolay Yolculuk: mod kartı, oyun ekranı, üretim, yer altı, ölüm ekranı."""
    gs = s.game_screen
    yield (None, lambda: s.set_setting("ui_theme37", "liquid"), .5)
    yield (None, lambda: (s.goto("enter"), s.enter.set_tab("new")), 1.0)
    yield ("kolay_menu", lambda: s.enter._pick("easy"), 1.2)

    def w():
        g = s.world("easy", seed=12345)
        give(g, ("wood", 64), ("stone", 40), ("iron_ingot", 12), ("bread", 5), ("torch", 9))
        g.messages.clear()
    yield (None, w, 3.0)
    yield ("kolay_oyun", lambda: gs.game.messages.clear(), 1.0)

    def cr():
        from ui.panels import CraftPanel
        gs.open_panel(CraftPanel(gs))
    yield ("kolay_uretim", cr, 1.5)
    yield (None, s.close_all, 0.5)

    def sk():
        from ui.skills import SkillPanel
        gs.open_panel(SkillPanel(gs))
    yield ("kolay_yetenek", sk, 1.2)
    yield (None, s.close_all, 0.5)

    def d():
        g = gs.game
        g.player.last_damage = "Kurt"
        g.player.health = 0
        g._die()
    yield (None, d, 2.0)
    yield ("kolay_olum", lambda: None, 1.0)

    def dbg():
        from kivy.core.window import Window
        for w in Window.children:
            for c in w.walk():
                if type(c).__name__ == "Widget":
                    print("DIV", c.pos, c.size, w.pos, w.size, [(type(i).__name__, i.pos, i.size) for i in c.canvas.children if hasattr(i, "pos")])
    yield (None, dbg, .1)


@scene("temacam")
def _temacam(s):
    """Her temanın cam sürümü (WF_THEMES virgüllü, WF_MODE)."""
    from ui.panels import CraftPanel
    md = os.environ.get("WF_MODE", "klasik")
    gs = s.game_screen
    first = [1]
    for th in os.environ.get("WF_THEMES", "klasik").split(","):
        def a(th=th):
            s.set_setting("ui_mode37", md)
            s.set_setting("ui_glass", "on")
            s.set_setting("ui_theme37", th)
        yield (None, a, 1.0)
        yield ("tc_menu_%s_%s" % (th, md), lambda: s.goto("menu"), 1.2)

        def w():
            g = s.world("infinite", seed=12345)
            give(g, ("wood", 64), ("stone", 40), ("iron_ingot", 12), ("copper_sword", 1), ("bread", 5), ("torch", 9))
        yield (None, w, 2.5)
        yield ("tc_hud_%s_%s" % (th, md), lambda: gs.game.messages.clear(), 0.7)
        yield ("tc_canta_%s_%s" % (th, md), lambda: gs._open_bag(), 1.0)
        yield (None, s.close_all, 0.4)
        yield ("tc_uretim_%s_%s" % (th, md), lambda: gs.open_panel(CraftPanel(gs)), 1.2)
        yield (None, s.close_all, 0.4)


@scene("kalan")
def _kalan(s):
    """Küçük kalanlar: Gizli Cep, biyom seçme, günlük araması, ticarette sürükleme, 4x6 sandık."""
    from ui.equip38 import EquipmentWindow
    from ui.v1043_inv import KesePanel, ChestPanel
    from ui.panels4 import TradePanel
    from ui.panels2 import JournalPanel
    from ui.panels import CraftPanel
    gs = s.game_screen
    yield (None, lambda: s.set_setting("ui_theme37", os.environ.get("WF_THEME", "liquid")), .5)
    yield (None, lambda: s.world("infinite", seed=12345), 2.5)

    def eq():
        g = gs.game
        give(g, ("wood", 64), ("stone", 40), ("bread", 12), ("coin", 300), ("moss", 9))
        g.equipment["legs"] = ["iron_pants", 1, 100, {"r": 0, "lvl": 0, "tr": {}, "ench": {"secret_pocket": 3}, "storage": [["bread", 5], ["coal", 20]]}]
        w = EquipmentWindow(gs)
        gs.open_panel(w)
        w._tap("legs")
    yield ("kalan_ekipman", eq, 1.0)
    yield ("kalan_cep", lambda: gs.panel._equip_menu(), 1.2)
    yield (None, s.close_all, 0.5)

    def tr():
        import random
        from game.v1037 import settlement as S
        g = gs.game
        p = g.player
        for r in range(0, 60, 4):
            for a in range(-r, r + 1, 4):
                for q in ((a, -r), (a, r), (-r, a), (r, a)):
                    x, y = int(p.x // 32) + q[0], int(p.y // 32) + q[1]
                    if g.settle_site(x, y)[1] and not g.setl["list"]:
                        p.x, p.y = x * 32 + 16, y * 32 + 16
                        give(g, ("settlement_banner", 1))
                        ok, sid = g.found_settlement("Deneme")
        rec = g.settlement(sid)
        n = g._settle_arrive(rec, random.Random(3), "merchant")
        n.d["stock"] = [["bread", 6], ["rope", 4], ["torch", 9]]
        n.d["purse"] = 200
        gs.open_panel(TradePanel(gs, n))
    yield ("kalan_ticaret", tr, 1.2)

    def drag():
        w = gs.panel
        gr = w.drag_groups()
        c0, b0 = gs.game.inventory.count("coin"), gs.game.inventory.count("rope")
        from ui.v1043_slots import transfer
        transfer(gr[1], 1, gr[0], 20)
        i = next(k for k, q in enumerate(gs.game.inventory.slots) if q and q[0] == "bread")
        transfer(gr[0], i, gr[1], 0)
        print("TICARET", c0, gs.game.inventory.count("coin"), b0, gs.game.inventory.count("rope"), w.info.text)
    yield ("kalan_ticaret2", drag, .6)
    yield (None, s.close_all, 0.5)

    def cr():
        c = CraftPanel(gs, "stonecutter") if True else None
        gs.open_panel(c)
    yield ("kalan_taskesme", cr, 1.5)

    def bp():
        w = gs.panel.browser
        g = next(r["grp"] for r in gs.game.recipes if r.get("grp_b"))
        w._pick_biome([r["id"] for r in gs.game.recipes if r.get("grp") == g])
    yield ("kalan_biyomsec", bp, 1.2)
    yield (None, s.close_all, 0.5)
    yield ("kalan_gunluk", lambda: gs.open_panel(JournalPanel(gs)), 1.2)


@scene("yaratici")
def _yaratici(s):
    gs = s.game_screen
    yield (None, lambda: s.set_setting("ui_theme37", os.environ.get("WF_THEME", "liquid")), .5)
    yield (None, lambda: s.world("creative", seed=12345), 2.5)

    def o():
        from ui import creative as C
        gs.open_panel(C.CreativePanel(gs))
    yield ("yaratici", o, 1.5)




@scene("modlar")
def _modlar(s):
    """Dosyadan / panodan mod yükleme, yapay zekâ sekmesi, dünya ayarlarında Modlar, modun oyundaki hâli."""
    from game.v1043 import modfile43 as F
    from ui.mod_manager import ModManagerPanel
    gs = s.game_screen
    st = {}
    yield (None, lambda: s.set_setting("ui_theme37", os.environ.get("WF_THEME", "liquid")), .5)

    def ai():
        for m in list(s.mod_store.installed()):
            s.mod_store.remove(m["id"])
        st["p"] = ModManagerPanel(s)
        st["p"].open()
        st["p"].show("ai")
    yield ("mod_ai", ai, 1.0)
    yield ("mod_kopya", lambda: st["p"]._copy_prompt(), .4)
    yield ("mod_hata", lambda: st["p"]._load_data(F._dump(F.EXAMPLE).replace("Demir Külçe", "Demir Küçe")), .4)
    yield ("mod_yuklu", lambda: st["p"]._load_data("Buyur:\n```json\n" + F._dump(F.EXAMPLE) + "\n```"), .6)

    def files():
        import tempfile
        d = tempfile.mkdtemp()
        os.makedirs(os.path.join(d, "Eski modlar"))
        open(os.path.join(d, "ates_meyvesi.json"), "w").write(F._dump(F.EXAMPLE))
        open(os.path.join(d, "col_devesi.wfmod"), "w").write("x")
        from ui.v1043_mods import FileModal
        st["f"] = FileModal(st["p"]._load_data, st["p"]._say)
        st["f"].open()
        st["f"].go(d)
    yield ("mod_dosya", files, .8)
    yield (None, lambda: st["f"].pick(os.path.join(st["f"].path, "ates_meyvesi.json")), .5)
    yield (None, lambda: st["p"].dismiss(), .5)
    yield (None, lambda: (s.goto("enter"), s.enter.set_tab("new"), s.enter._pick("infinite")), 1.0)

    def opt():
        from ui.panels6 import WorldOptionsPanel
        s.enter._options()
        from kivy.core.window import Window
        st["o"] = next(w for w in Window.children if isinstance(w, WorldOptionsPanel))
        st["o"].show_cat("mods")
    def dbg():
        r = st["o"].rows
        print("DBG", r.height, r.minimum_height, [(c.height, c.size, c.pos, [w.size for w in c.children]) for c in r.children], st["o"].scroll.scroll_y, r.parent.height, r.parent.minimum_height)
    yield ("mod_sekme", opt, .8)
    yield (None, dbg, .1)
    mid = "ates_meyvesi_modu"
    yield ("mod_ayar_acik", lambda: st["o"].rows.btns[mid][True].dispatch("on_release"), .4)
    yield ("mod_ayar_kural", lambda: st["o"].show_cat("rules"), .5)
    yield ("mod_menu", lambda: st["o"]._ok(), .6)

    def world():
        opts = dict(s.enter.options)
        o, ids = F.take(opts)
        from game.game_state import Game
        g = Game(seed=77, options=o, mods=s.mod_store.manifests_for(ids))
        st["wid"] = s.store.new_id("Mod Denemesi")
        g.world_name = "Mod Denemesi"
        gs.start(g, st["wid"])
        s.sm.current = "game"
        s.set_setting("tutorial", False)
        p = g.player
        give(g, (mid + ":ates_meyvesi", 6), (mid + ":alev_kilici", 1), ("iron_sword", 1), ("iron_ingot", 6), ("fang", 4))
        from game.entities import Animal
        for i, k in enumerate((mid + ":ates_kurdu", "wolf")):
            a = Animal(k, p.x + 60 + 60 * i, p.y + 36, g.rng)
            a.layer = 0
            a.state, a.timer = "idle", 99
            g.animals.animals.append(a)
        g.messages.clear()
    yield (None, world, 2.0)
    yield ("mod_oyun", lambda: None, .2)
    yield ("mod_canta", gs._open_bag, 1.0)

    def craft():
        s.close_all()
        from ui.craftpanel import CraftPanel
        p = CraftPanel(gs, station="weapon_bench")
        gs.open_panel(p)
        p.browser.select(next(r["id"] for r in gs.game.recipes if r.get("mod")))
    yield ("mod_uretim", craft, 1.0)

    def edit():
        gs.save_game(quiet=True)
        s.close_all()
        s.goto("enter")
        s.enter.set_tab("saved")
        w = next(x for x in s.store.list() if x["id"] == st["wid"])
        s.enter._edit(w)
        from ui.panels6 import WorldEditPanel
        from kivy.core.window import Window
        st["e"] = next(x for x in Window.children if isinstance(x, WorldEditPanel))
        st["e"]._set_cheats(True)
        st["e"]._set_cat("mods")
    yield (None, edit, 1.0)
    yield ("mod_duzenle", lambda: print("DBG2", st["e"].rows.size, st["e"].rows.pos, [c.size for c in st["e"].rows.children], list(s.mod_store.world_mods())[0]["id"], st["e"].values["mods_on"], st["e"].sv.size), 1.0)

    def off():
        e = st["e"]
        e.rows.btns[mid][False].dispatch("on_release")
        print("KURAL", e.values["nights"])
        e._save()
        d = s.store.load(st["wid"])
        print("KAPALI", d["mods_off"], d["options"].get("nights"), [x["mods"] for x in s.store.list() if x["id"] == st["wid"]])
        from game.game_state import Game
        g = Game.from_save(d)
        print("TARIF", any(r.get("mod") for r in g.recipes), g.inventory.count(mid + ":ates_meyvesi"), g.mod_fauna)
    yield (None, off, .5)


@scene("yiginlar")
def _yiginlar(s):
    """13 kaynak küçük/büyük yan yana; elle ve kürekle toplama denemesi."""
    gs = s.game_screen
    yield (None, lambda: (s.set_setting("ui_theme37", "liquid"), s.world("infinite", seed=12345)), 2.0)

    def a():
        from game.v1043 import piles43 as P
        g = gs.game
        w = g.world
        clear(g, 12)
        g.time = 0.5
        g.animals.animals[:] = []
        px, py = int(g.player.x // 32), int(g.player.y // 32)
        for i, k in enumerate(P.PILES):
            w.place("pile_" + k, px - 9 + (i % 7) * 3, py + 3 - (i // 7) * 6)
            w.place("pile_%s_big" % k, px - 8 + (i % 7) * 3, py + 3 - (i // 7) * 6)

        def hit(kind, item, n):
            o = w.place(kind, px + 1, py)
            g.player.x, g.player.y, g.player.facing = (px + .5) * 32, (py + .5) * 32, (1, 0)
            g.inventory.slots[0] = [item, 1, 100] if item else None
            g.hotbar_index = 0
            w.drops[:] = []
            c = 0
            while w.obj_at(px + 1, py) is not None and c < 20:
                g.player.action_cd = 0
                g._interact_object(o)
                c += 1
            print("DBG", kind, item, "vuruş", c, [(d["item"], d["n"] if "n" in d else d.get("count")) for d in w.drops])
            w.drops[:] = []
        from game.items import ITEMS
        for kind, item in (("pile_dirt", None), ("pile_dirt", "shovel"), ("pile_dirt_big", None), ("pile_dirt_big", "shovel"),
                           ("pile_ice", None), ("pile_ice_big", "stone_pickaxe" if "stone_pickaxe" in ITEMS else "iron_pickaxe"),
                           ("pile_resin_big", "stone_axe" if "stone_axe" in ITEMS else "iron_axe"), ("pile_wild_hive_big", None)):
            hit(kind, item, 1)
        if w.obj_at(px + 1, py):
            w.remove_object(w.obj_at(px + 1, py))
    yield ("yiginlar", a, 1.0)


@scene("boya")
def _boya(s):
    """16 renk Sıva, yatak örtüsü, araçlar, tasma, kıyafet; küçük Sıva evi; boyama ve Boya Kazanı pencereleri."""
    gs = s.game_screen
    yield (None, lambda: (s.set_setting("ui_theme37", "liquid"), s.world("infinite", seed=12345)), 2.0)
    from game.v1043.dye_data import DYES
    from game.items import ITEMS

    def field():
        from game.biomes import GRASS
        g = gs.game
        w = g.world
        g.time = 0.5
        g.animals.animals[:] = []
        px, py = int(g.player.x // 32), int(g.player.y // 32)
        for y in range(py - 14, py + 15):
            for x in range(px - 20, px + 21):
                for f in (w.obj_at, w.floor_at, w.roof_at):
                    if f(x, y):
                        w.remove_object(f(x, y))
                w.set_tile(x, y, GRASS)
        g.player.x, g.player.y = (px + .5) * 32, (py + .5) * 32
        g.messages[:] = []
        return g, w, px, py

    def a():
        g, w, px, py = field()
        for i, k in enumerate(DYES):
            x, y = px - 8 + (i % 8) * 2, py + 5 - (i // 8) * 5
            for kind, dy in (("block_wall", 0), ("wood_wall", -1), ("wood_floor", -2)):
                w.place(kind, x, y + dy)["data"]["wood"] = "blk_plaster_" + k
        _hide(gs)
        g.player.y -= 9 * 32
        gs.cam_lock = None
        g.player.y += 9 * 32
    yield ("boya_siva", a, 1.2)

    def bed():
        g, w, px, py = field()
        for i, k in enumerate(DYES):
            w.place("bed", px - 8 + (i % 8) * 2, py + 3 - (i // 8) * 4)["data"]["dye"] = k
    yield ("boya_yatak", bed, .8)

    def house():
        from game.v1043 import walls43 as W43
        g, w, px, py = field()

        def P(k, x, y, m, rot=0):
            w.place(k, px + x, py + y, rot)["data"]["wood"] = m
        for n, (wl, fl, cr) in enumerate((("", "", ""), ("_sky", "_white", "_navy"), ("_orange", "_yellow", "_maroon"))):
            x0, y0 = -9 + n * 6, -1
            for x in range(4):
                for y in range(4):
                    P("wood_floor", x0 + x, y0 + y, "blk_plaster" + fl)
                    if 0 < x < 3 and 0 < y < 3:
                        continue
                    k = ("b" if y == 0 else "t" if y == 3 else "") + ("l" if x == 0 else "r" if x == 3 else "")
                    if (x, y) == (1, 0):
                        P("wood_door", x0 + x, y0 + y, "wood")
                    elif (x, y) == (2, 0):
                        P("wood_window", x0 + x, y0 + y, "blk_plaster" + wl)
                    elif len(k) == 2:
                        P(W43.CORNER, x0 + x, y0 + y, "blk_plaster" + cr, W43.CORNERS.index(k))
                    else:
                        P("wood_wall", x0 + x, y0 + y, "blk_plaster" + wl, int(k in "lr"))
            for k, x, y in (("wood_step", 1, 1), ("wood_fence", 4, 0), ("wood_pillar", 4, 2)):
                P(k, x0 + x, y0 + y, "blk_plaster" + cr)
    yield ("boya_ev", house, 1.0)

    def veh():
        g, w, px, py = field()
        rows = (("minecart", "yellow"), ("cargo_wagon", "blue"), ("cargo_platform", "lime"), ("veh_sled", "purple"), ("veh_drill", "teal"),
                ("veh_harvester", "orange"), ("veh_balloon", "pink"))
        for i, (k, c) in enumerate(rows):
            for d in (0, 1):
                o = w.place(k, px - 9 + (i % 4) * 5 + d * 2, py + 2 - (i // 4) * 5)
                if d:
                    o["data"]["dye"] = c
    yield ("boya_arac", veh, .8)

    def collar():
        g, w, px, py = field()
        for i, k in enumerate(DYES):
            from game.entities import Animal
            a_ = Animal("wolf" if i % 2 else "deer", (px - 8 + (i % 8) * 2.2) * 32, (py + 2 - (i // 8) * 3) * 32, g.rng)
            g.animals.animals.append(a_)
            a_.pet = {"name": " ", "gear": {"collar": "pet_collar"}, "collar_dye": k, "cmd": "stay", "loyalty": 80}
    yield ("boya_tasma", collar, .3)
    SETS = {"deri": ("leather_helmet", "leather_chest", "leather_gloves", "leather_pants", "leather_boots"),
            "bez": (None, "cloth_tunic", None, "cloth_trousers", "leather_boots", "wool_cape"),
            "orman": tuple("jungle_" + x for x in ("helmet", "chest", "gloves", "pants", "boots")),
            "col": tuple("nomad_" + x for x in ("helmet", "chest", "gloves", "pants", "boots")),
            "kutup": tuple("polar_" + x for x in ("helmet", "chest", "gloves", "pants", "boots"))}
    for k, st in [(k, "deri") for k in DYES] + [(k, st) for st in ("bez", "orman", "col", "kutup") for k in (None, "red", "sky")]:
        def b(k=k, st=st):
            g = gs.game
            if k == "red" and st == "deri":
                field()
            for sl, it in zip(("head", "chest", "hands", "legs", "feet", "cape"), SETS[st] + (None,)):
                g.equipment[sl] = ([it, 1, 100, {"dye": k}] if k else [it, 1, 100]) if it else None
            g.player.facing = (0, -1)
            g.player.dir = "down"
            g.messages[:] = []
        yield ("boyagiy_%s_%s" % (st, k), b, .35)

    def cesit():
        g = gs.game
        L = ("cloth_tunic", "cloth_trousers", "wool_cape", "desert_cloak", "wind_cape", "petal_cape", "nomad_chest", "polar_chest", "jungle_chest")
        for sl in list(g.equipment):
            g.equipment[sl] = None
        g.inventory.slots[0] = ["dye_gray", 3]
        for i, (it, c) in enumerate(zip(L, ("red", "navy", "purple", "teal", "maroon", "sky", "green", "orange", "blue"))):
            g.inventory.slots[1 + i] = [it, 1, 100]
            g.inventory.slots[10 + i] = [it, 1, 100, {"dye": c}]
        for i, it in enumerate(("iron_sword", "iron_chest", "veh_canoe")):
            g.inventory.slots[19 + i] = [it, 1, 100]
        from ui.v1037_liquids import open_dye_panel
        open_dye_panel(gs, 0)
        print("DBG boyanmaz", [w_ for w_ in ("iron_sword", "iron_chest", "veh_canoe") if __import__("game.v1043.dyes43", fromlist=["x"]).dyeable_item(w_)])
    yield ("boya_cesit", cesit, 1.0)
    yield (None, lambda: gs.panel.dismiss(), .5)

    def give():
        g = gs.game
        for i, (it, n) in enumerate((("poppy", 5), ("buttercup", 3), ("cornflower", 2), ("moss", 4), ("purple_mushroom", 6), ("coal", 8), ("bone", 3),
                                     ("dirt", 9), ("dye_red", 14), ("dye_white", 4), ("blk_plaster", 20), ("blk_plaster_blue", 12),
                                     ("bucket_water", 1), ("iron_sword", 1), ("pet_collar", 1), ("veh_sled", 1))):
            g.inventory.slots[i] = [it, n] if ITEMS[it].get("durability") is None else [it, 1, 100]
        g.inventory._changed()

    def c():
        g = gs.game
        give()
        px, py = int(g.player.x // 32), int(g.player.y // 32)
        o = g.world.place("dye_vat", px + 1, py)
        g._interact_object(o)
    yield ("boya_pencere", c, 1.5)

    def d():
        g = gs.game
        gs.panel.dismiss()
        w = g.world
        px, py = int(g.player.x // 32), int(g.player.y // 32)
        g.player.facing = (1, 0)
        out = []
        for kind, data in (("wood_wall", {"wood": "blk_plaster"}), ("wood_wall", {"wood": "wood"}), ("bed", {}), ("veh_sled", {}), ("wood_floor", {"wood": "blk_plaster"})):
            for f in (w.obj_at, w.floor_at):
                if f(px + 1, py):
                    w.remove_object(f(px + 1, py))
            o = w.place(kind, px + 1, py)
            o["data"].update(data)
            g.use_dye(next(i for i, q_ in enumerate(g.inventory.slots) if q_ and q_[0] == "dye_red"))
            q = dict(o["data"])
            g.__dict__.pop("_dye_panel", None)
            r = g.wash_front(12)
            out.append((kind, {k: q.get(k) for k in ("wood", "dye")}, "yıka", r, {k: o["data"].get(k) for k in ("wood", "dye")}))
            g.inventory.slots[12] = ["bucket_water", 1]
        print("DBG", out, g.inventory.slots[8])
        for f in (w.obj_at, w.floor_at):
            if f(px + 1, py):
                w.remove_object(f(px + 1, py))
    yield (None, d, .8)
    yield ("boya_boyama", lambda: gs.game.use_dye(8), 1.2)

    def e():
        g = gs.game
        p = gs.panel
        n = g.inventory.slots[8][1]
        for i, s_ in enumerate(g.inventory.slots):
            if s_ and s_[0] in ("blk_plaster", "iron_sword", "veh_sled"):
                g.do43("dye43", 8, "inv", i)
        print("DBG", n, g.inventory.slots[8:22])
        p._mode()
        i = next(i for i, q in enumerate(g.inventory.slots) if q and q[0] == "blk_plaster_blue")
        g.do43("dye43", -1, "inv", i)
        print("DBG yıka", g.inventory.slots[8:22])
        g.inventory.slots[12] = ["bucket_water", 1]
        p.refresh()
    yield ("boya_yika", e, 1.0)


def _hide(gs):
    from ui.renderer import WorldView

    def hide(q):
        for ch in q.children:
            if isinstance(ch, WorldView):
                continue
            if any(isinstance(z, WorldView) for z in ch.walk(restrict=True)):
                hide(ch)
            else:
                ch.opacity = 0
    hide(gs)
    gs.game.messages[:] = []


@scene("koylu")
def _koylu(s):
    """1.0.0.4.3 köylüler: her biyomdan bir köyde herkes meydanda; bir konuşma penceresi. WF_BIOME=a,b"""
    gs = s.game_screen
    want = os.environ.get("WF_BIOME", "snowy_forest,desert,savanna,blossom_valley").split(",")

    def a():
        s.set_setting("ui_theme37", "liquid")
        if os.environ.get("WF_PACK"):
            s.set_setting("texture_pack", os.environ["WF_PACK"])
        s.set_setting("tutorial", False)
        s.world("infinite", seed=12345)
    yield (None, a, 2.0)

    def go(b):
        from game.villages import village_at
        g = gs.game
        best = None
        for r in range(0, 30):
            for vx in range(-r, r + 1):
                for vy in range(-r, r + 1):
                    if best is None and max(abs(vx), abs(vy)) == r:
                        v = village_at(g.world, vx, vy)
                        if v and v["biome"] == b:
                            best = v
            if best:
                break
        if not best:
            print("DBG köy yok", b)
            return
        g.day_time = 0.4
        g.player.x, g.player.y = (best["cx"] + .5) * 32, (best["cy"] - 1.5) * 32
        g.creative = True

    def line():
        g = gs.game
        hide_hud(gs)
        ns = [n for n in g.active_npcs]
        print("DBG", len(ns), [(n.prof, n.d.get("female"), n.d.get("age")) for n in ns])
        for i, n in enumerate(ns):
            n.inside = False
            n.x, n.y = g.player.x - 150 + (i % 6) * 60, g.player.y - 70 - (i // 6) * 60
            n.dir, n.moving = ("down", "down", "right", "left", "down", "up")[(i + i // 6) % 6], False
            n.state = "idle"
    for b in want:
        yield (None, lambda b=b: go(b), 3.0)
        yield ("koy_" + b, line, .1)

    def talk():
        from ui.panels4 import DialoguePanel
        g = gs.game
        if g.active_npcs:
            gs.open_panel(DialoguePanel(gs, g.active_npcs[0])) if hasattr(gs, "open_panel") else gs.open_dialogue(g.active_npcs[0])
    yield ("koy_konus", talk, .8)


@scene("buyukkaya")
def _buyukkaya(s):
    """Büyük kayalar: 36'sı küçükleriyle yan yana; kendi biyomunda doğal hâli; kırma denemesi."""
    gs = s.game_screen
    yield (None, lambda: (s.set_setting("ui_theme37", "liquid"), s.world("infinite", seed=12345)), 2.0)
    from game.v1043.bigrocks43 import BIG, OF
    from game.nature import NATURE

    def dene():
        g = gs.game
        w = g.world
        clear(g, 12)
        g.time = 0.5
        g.animals.animals[:] = []
        px, py = int(g.player.x // 32), int(g.player.y // 32)
        for kind, item in (("boulder", "iron_pickaxe"), ("granite_boulder", "iron_pickaxe"), ("marble_boulder", "copper_pickaxe"),
                           ("desert_boulder", "iron_pickaxe"), ("obsidian_boulder", "diamond_pickaxe"), ("basalt_boulder", None)):
            o = w.place(kind, px + 1, py)
            g.player.x, g.player.y, g.player.facing = (px + .5) * 32, (py + .5) * 32, (1, 0)
            g.inventory.slots[0] = [item, 1, 100] if item else None
            g.hotbar_index = 0
            w.drops[:] = []
            c = 0
            while w.obj_at(px + 1, py) is not None and c < 40:
                g.player.action_cd = 0
                g.health.stamina = 100
                g._interact_object(o)
                c += 1
            print("DBG", NATURE.get(kind, {}).get("name", kind), item, "vuruş", c, [(d["item"], d.get("n", d.get("count"))) for d in w.drops])
            w.drops[:] = []
            if w.obj_at(px + 1, py):
                w.remove_object(w.obj_at(px + 1, py))
    yield (None, dene, .5)

    def go(want, n):
        def f():
            g = gs.game
            w = g.world
            import random as _r
            r = _r.Random(n)
            best = None
            for _ in range(60000):
                x, y = r.randrange(-3000, 3000), r.randrange(-3000, 3000)
                if w.biome_at(x, y) != want[0]:
                    continue
                k = sum(1 for dx in range(-9, 10, 1) for dy in range(-4, 5) if w.gen_object_kind(x + dx, y + dy, w.gen_tile(x + dx, y + dy)) in BIG)
                if best is None or k > best[0]:
                    best = (k, x, y)
                if k >= want[1]:
                    break
            print("DBG", want, best)
            g.player.x, g.player.y = (best[1] + .5) * 32, (best[2] + .5) * 32
            g.time = 0.5
            g.animals.animals[:] = []
            _hide(gs)
        return f
    for n, want in enumerate((("rocky_mountains", 5), ("savanna", 5), ("snowy_mountains", 5), ("desert", 5))):
        yield (None, go(want, n), 5.0)
        yield ("buyukkaya_%s" % want[0], lambda: None, .5)


@scene("gorunus")
def _gorunus(s):
    """1.0.0.4.3 karakter: Kadın / Erkek, yeni saç ve kıyafetler, giyilen takımlar ve pelerinler, köylü ad yazıları."""
    from game.v1043.look43 import HAIR43, SHIRT43, PANTS43, SETS43B, CAPES
    gs, st = s.game_screen, {}

    def op():
        s.goto("enter")
        s.sm.get_screen("enter").set_only("new")
        s.set_setting("look", None)
        en = s.sm.get_screen("enter")
        en._create()
        st["p"] = en.char_panel
        p = st["p"]
        p.game.look.update(trait="miner", start_item="map_scrap")
        p.refresh()

    def tap(w):
        w.dispatch("on_release")

    def fem():
        p = st["p"]
        tap(p.gender_btns["female"])
        o = [p.step("hair", 1) or p.game.look["hair"] for _ in range(21)]
        print("DBG kadın saç", o)
        p.game.look.update(hair="wavy", shirt="dress", shirt_c=1)
        p.refresh()

    def cloth():
        p = st["p"]
        p.show_tab("cloth")
        p.step("shirt", 1)
        p.step("pants", 1)
        print("DBG", p.game.look["shirt"], p.game.look["pants"])

    def male():
        p = st["p"]
        tap(p.gender_btns["male"])
        p.show_tab("head")
        o = [p.step("hair", 1) or p.game.look["hair"] for _ in range(21)]
        print("DBG erkek saç", o)
        p.game.look.update(hair="fringe", shirt="overalls", hair_c=2)
        p.refresh()
        for i in range(60):
            p.game.random_look()
            if p.game.look["gender"] == "female" and p.game.look["beard"] != "none":
                print("DBG HATA sakal")
        p.game.look.update(gender="male", hair="fringe", shirt="overalls", hair_c=2, skin=1, beard="none", hat="none", acc="none", pants="trousers")
        p.refresh()

    yield ("gor_panel", op, 1.5)
    yield ("gor_kadin", fem, 1.0)
    yield ("gor_kiyafet", cloth, 1.0)
    yield ("gor_erkek", male, 1.0)

    def world():
        st["p"].dismiss(animation=False)
        s.set_setting("ui_theme37", "liquid")
        s.set_setting("tutorial", False)
        s.world("infinite", seed=12345)
        g = gs.game
        g.day_time = 0.4
        g.creative = True
    yield (None, world, 3.0)

    def crowd(looks, eqs, cols=8, dye=None):
        """Oyuncu kopyaları yan yana (uzak oyuncu çizimiyle)."""
        def a():
            from types import SimpleNamespace as NS
            from game.transport import DEFAULT_LOOK
            from ui.renderer import WorldView as R
            g = gs.game
            hide_hud(gs)
            g.active_npcs[:] = []
            clear(g, 16)
            out = []
            for i, (lk, eq) in enumerate(zip(looks, eqs)):
                d = ("down", "left", "up", "right")[i % 4]
                e = {k: None for k in g.equipment}
                e.update({k: [v, 1, None, {"dye": dye[i // 8 % 4]} if dye else {}] for k, v in eq.items()})
                out.append(NS(look=dict(DEFAULT_LOOK, **lk), equipment=e, dir=d, i=i))
            st["crowd"] = (out, cols)
            if not hasattr(R, "_o_dp"):
                R._o_dp = R._draw_player0

                def dp(self, pool, p, remote=False):
                    if remote or "crowd" not in st or getattr(self, "_in", 0):
                        return R._o_dp(self, pool, p, remote)
                    self._in = 1
                    g = self.game
                    keep = (p.x, p.y, p.dir, g.look, g.equipment, p.facing)
                    try:
                        for q in st["crowd"][0]:
                            p.x = keep[0] + (q.i % st["crowd"][1] - (st["crowd"][1] - 1) / 2.0) * 40
                            p.y = keep[1] + 70 - q.i // st["crowd"][1] * 58
                            p.dir, g.look, g.equipment = q.dir, q.look, q.equipment
                            R._o_dp(self, pool, p, remote)
                    finally:
                        p.x, p.y, p.dir, g.look, g.equipment, p.facing = keep
                        self._in = 0
                R._draw_player0 = dp
        return a
    G = ("female", "male")
    hs = [(k, G[HAIR43[k][1] == "m"]) for k in HAIR43]
    yield ("gor_sac", crowd([dict(hair=k, gender=g_, hair_c=i % 7, shirt_c=i % 8) for i, (k, g_) in enumerate(hs) for _ in range(4)][:56],
                            [{}] * 56, 14), 1.0)
    cs = [(k, g_) for k in SHIRT43 for g_ in G]
    yield ("gor_ust", crowd([dict(shirt=k, gender=g_, hair="bob" if g_ == "female" else "side", shirt_c=(i * 3 + 1) % 8) for i, (k, g_) in enumerate(cs) for _ in range(4)],
                            [{}] * 64, 16), 1.0)
    def eq_of(k):
        from game.items import ITEMS
        return {ITEMS[i]["slot"]: i for i in ITEMS if ITEMS[i].get("set_key") == k and ITEMS[i].get("slot") in ("head", "chest", "legs")}
    ss = [(k, g_) for k in SETS43B for g_ in G]
    yield ("gor_takim", lambda: (print("DBG", {k: eq_of(k) for k in SETS43B}), crowd(
        [dict(gender=g_, hair="wavy" if g_ == "female" else "side", shirt="dress" if g_ == "female" else "coat", hat="straw") for k, g_ in ss for _ in range(4)],
        [eq_of(k) for k, _g in ss for _ in range(4)], 16)()), 1.0)
    dy = lambda c: {k: v for k, v in {"head": "leather_helmet", "chest": "leather_chest", "legs": "leather_pants", "cape": "wool_cape"}.items()}
    yield ("gor_boya", crowd([dict(gender=G[i // 4 % 2], hair="long") for i in range(32)], [dy(i) for i in range(32)], 8, dye=("red", "blue", "green", "yellow")), 1.0)
    ps = [(k, g_) for k in CAPES for g_ in G]
    yield ("gor_pelerin", crowd([dict(gender=g_, hair="twin" if g_ == "female" else "curls", pants="skirt" if g_ == "female" else "baggy") for k, g_ in ps for _ in range(4)],
                                [{"cape": k} for k, _g in ps for _ in range(4)], 8), 1.0)

    def tags():
        st.pop("crowd", None)
        from game.villages import village_at
        g = gs.game
        for r in range(12):
            for vx in range(-r, r + 1):
                for vy in range(-r, r + 1):
                    v = village_at(g.world, vx, vy)
                    if v and "v" not in st:
                        st["v"] = v
        g.player.x, g.player.y = (st["v"]["cx"] + .5) * 32, (st["v"]["cy"] - 1.5) * 32
    yield (None, tags, 5.0)

    def line():
        g = gs.game
        for i, n in enumerate(g.active_npcs):
            n.inside = False
            n.x, n.y, n.moving, n.state = g.player.x - 60 + (i % 5) * 28, g.player.y + 50 - (i // 5) * 70, False, "idle"
    yield ("gor_ad", line, .3)


@scene("ciftlik")
def _ciftlik(s, only=os.environ.get("WF_PART", "")):
    """Tarım ve Doğa: başlangıç, gelişmiş çiftlik, kasaba, pencereler, maden, şenlik."""
    gs = s.game_screen
    from game.v1043 import ever43 as E, ever_data as D, ever_map as M
    from ui.v1043_view import ViewPanel
    yield (None, lambda: s.set_setting("ui_theme37", "liquid"), .5)
    if not only or "menu" in only:
        yield (None, lambda: (s.goto("enter"), s.enter.set_tab("new")), 1.0)
        yield ("cift_menu", lambda: s.enter._pick("farm"), 1.2)
    s.set_setting("tutorial", False)

    def w():
        g = s.world("farm", seed=5)
        g.messages.clear()
    yield (None, w, 4.0)
    yield ("cift_ilk", lambda: gs.game.messages.clear(), 1.0)

    def tp(x, y, t=None):
        def f():
            g = gs.game
            g.player.x, g.player.y = (x + .5) * 32, (y + .5) * 32
            if t is not None:
                g.time = t
            g.messages.clear()
        return f

    def rich():
        g = gs.game
        g.creative = True
        for k in D.BUILD:
            for _ in range(len(D.BUILD[k][3])):
                g.ever["b"][k] = len(D.BUILD[k][3]) if k not in ("house",) else 3
        E.refresh_buildings(g)
        g.ever["coin"] = 0
        g.inventory.add("coin", 9000)
        for k, vs in (("chicken", 3), ("duck", 2), ("cow", 2), ("sheep", 2), ("pig", 1), ("goat", 1), ("star_hen", 1), ("cloud_sheep", 1), ("rabbit", 1)):
            for _ in range(vs):
                E.add_animal(g, k, age=99)
        for a in g.ever["an"]:
            pass
            a["r"] = 1 if a["i"] % 3 == 0 else None
        from game.farming import CROPS
        ks = ["star_melon", "moonvine", "carrot", "strawberry", "pumpkin", "corn"]
        for i, k in enumerate(q for q in ks if q in CROPS):
            for j in range(8):
                x, y = 6 + j, -6 + i
                o = g.world.obj_at(x, y)
                if o:
                    g.world.remove_object(o)
                f = g.world.place("farmland", x, y)
                f["data"].update({"soil": 21, "crop": k, "g": (.1, .4, .75, 1.0)[min(3, j // 2)], "w": g.play_time + 900, "f": 0, "sick": False, "t": g.play_time})
        for i, k in enumerate(list(D.MACH) + list(D.SPRINK) + list(E.DECOR)):
            x, y = -8 + (i % 9) * 2, 3 - (i // 9) * 3
            o = g.world.obj_at(x, y)
            if o:
                g.world.remove_object(o)
            o = g.world.place(k, x, y)
            if k in D.MACH and i % 3:
                r = next(iter(D.MACH[k][3]))
                it = {"@fruit": "berry", "@veg": "carrot"}.get(r, r)
                if not it.startswith("@"):
                    o["data"].update({"in": it, "n": 1, "t0": g.play_time - (0 if i % 3 == 1 else 9999), "dur": 300, "lv": i % 3})
        g.messages.clear()
    yield (None, rich, 2.0)
    yield ("cift_ev", lambda: (hide_hud(gs), tp(0, 10, .42)()), 4.0)
    yield ("cift_tarla", tp(6, -1), 3.0)
    yield ("cift_otlak", tp(-14, 6), 6.0)
    yield ("cift_sera", tp(12, 8), 3.0)
    yield ("cift_gece", tp(4, 2, .9), 3.0)
    yield ("cift_kasaba", tp(62, -3, .45), 6.0)
    yield ("cift_kasaba2", tp(50, 4), 4.0)
    yield ("cift_kasaba3", tp(74, 4), 4.0)
    yield ("cift_kapi", tp(-28, 0), 3.0)
    yield ("cift_sahil", tp(4, -44), 4.0)
    yield (None, lambda: s.set_setting("fov", 2.4), 1.0)
    yield ("cw_ciftlik", lambda: (hide_hud(gs), tp(-2, 5, .42)()), 7.0)
    yield ("cw_kasaba", tp(62, 0, .45), 7.0)
    yield (None, lambda: s.set_setting("fov", 1.0), 1.0)
    if only and "pen" not in only:
        return

    def pen(tab):
        def f():
            s.close_all()
            gs.open_panel(ViewPanel(gs, "ever", tab))
        return f
    for t in ("ciftlik", "yapilar", "hayvanlar", "kasaba", "topluluk", "muze", "ustalik", "pano", "takvim", "satis", "dukkan:tohum", "dukkan:hayvan", "yapi:coop", "asansor", "senlik"):
        yield ("cpen_" + t.replace(":", "_"), pen(t), 1.2)

    def one(pre, ids):
        return pen(pre + str(ids(gs.game)))
    yield ("cpen_tek", lambda: one("hayvan:", lambda g: g.ever["an"][0]["i"])(), 1.2)
    yield ("cpen_kisi", lambda: one("kisi:", lambda g: "nalan")(), 1.2)
    yield (None, s.close_all, .5)


@scene("ciftlik2")
def _ciftlik2(s):
    """Tarım ve Doğa: maden katları, şenlik günü, sohbet."""
    gs = s.game_screen
    from game.v1043 import ever43 as E, ever_data as D, ever_map as M
    from game.entities import Animal
    s.set_setting("ui_theme37", "liquid")
    s.set_setting("tutorial", False)
    yield (None, lambda: s.world("farm", seed=5), 4.0)

    def mine(d, kinds):
        def f():
            g = gs.game
            g.creative = True
            g.ever["open"], g.ever["deep"] = ["maden"], 5
            g.change_depth(d, *M.HOLES[max(0, d - 1)])
            g.messages.clear()
            g.animals.animals = [a for a in g.animals.animals if a.kind not in D.MOBS]
            for i, k in enumerate(kinds):
                a = Animal(k, g.player.x + (-110, 70, 120, -60, 160)[i], g.player.y + (40, 80, -30, -80, 60)[i], g.rng)
                a.layer = d
                a.state, a.timer = "idle", 99
                g.animals.animals.append(a)
            px, py = int(g.player.x // 32), int(g.player.y // 32)
            for dx, dy in ((-6, 2), (6, 2), (-3, -3), (4, -3), (0, 4), (-9, -1), (9, -1)):
                o = g.world.obj_at(px + dx, py + dy)
                if o is None:
                    g.world.place("lamp", px + dx, py + dy)
            hide_hud(gs)
        return f
    for d, ks in ((1, ("ev_jelly", "ev_flit", "ev_jelly")), (3, ("ev_jelly_ice", "ev_shell", "ev_jelly_gold")), (4, ("ev_jelly_fire", "ev_flit", "ev_jelly_fire")), (5, ("ev_queen", "ev_shade"))):
        yield (None, mine(d, ks), 1.5)
        yield ("cm_%d" % d, lambda: (gs.game.messages.clear(), setattr(gs.game, "time", .5)), .4)

    def fest():
        g = gs.game
        g.change_depth(0, *M.TOWN)
        g.player.x, g.player.y = M.TOWN[0] * 32, (M.TOWN[1] - 1) * 32
        g.time = .5
        for _ in range(60):
            if E.fest_today(g) and E.fest_today(g)[0] == "isik":
                break
            g.day += 1
        for _ in range(400):
            if (E.fest_today(g) or [0])[0] == "cicek":
                break
            g.day += 1
        g.time = .5
        E.game_start(g)
        g.messages.clear()
    yield (None, fest, 3.0)
    yield ("cm_senlik", lambda: gs.game.messages.clear(), 1.0)
    yield ("cm_meydan", lambda: hide_hud(gs), .8)

    def talk():
        g = gs.game
        n = E.npc_of(g, "nalan")
        n.x, n.y = g.player.x + 30, g.player.y
        n.inside = False
        n.state = "work"
        gs.open_panel(__import__("ui.panels4", fromlist=["x"]).DialoguePanel(gs, n))
    yield ("cm_sohbet", talk, 1.5)
    yield (None, s.close_all, .5)

@scene("acik")
def _acik(s):
    """Tarım ve Doğa'dan normal oyuna açılanlar."""
    gs = s.game_screen

    def a():
        s.set_setting("ui_theme37", os.environ.get("WF_THEME", "liquid"))
        s.world("infinite", seed=12345)
    yield (None, a, 2.0)

    def b():
        from game.biomes import GRASS, WATER
        g = gs.game
        g.time, w = 0.45, g.world
        px, py = int(g.player.x // 32), int(g.player.y // 32)
        clear(g, 14, GRASS)
        for i in range(6):
            for j in range(3):
                w.set_tile(px + 6 + i, py - 5 + j, WATER)
        for x0, k, r in ((-9, "ev_sprinkler1", 1), (-4, "ev_sprinkler2", 1), (2, "ev_sprinkler3", 2)):
            for x in range(-r, r + 1):
                for y in range(-r, r + 1):
                    if x or y:
                        f = w.place("farmland", px + x0 + x, py - 3 + y)
                        f["data"].update({"soil": GRASS, "crop": ("carrot", "tomato", "wheat")[(x + y) % 3], "g": .7, "w": -1, "f": 0, "sick": False, "t": g.play_time})
            w.place(k, px + x0, py - 3)
        o = w.place("ev_barrel", px - 3, py + 1)
        o["data"].update({"in": "apple", "n": 1, "q": 0, "t0": g.play_time - 300, "dur": 1200})
        s.o1 = o
        w.place("ev_loomm", px - 1, py + 1)
        o = w.place("ev_loomm", px + 1, py + 1)
        o["data"].update({"in": "wool", "n": 1, "q": 0, "t0": g.play_time - 400, "dur": 300})
        w.place("loom", px + 3, py + 1)
        g.animals.animals[:] = []
        for i, (k, v, x, y) in enumerate((("duck", None, 5, 0), ("duck", "white", 7, 0), ("duck", None, 8, 2), ("goat", None, -7, 1), ("goat", "brown", -5, 2),
                                          ("chicken", None, 5, 3), ("cow", None, -9, 3), ("sheep", None, -4, 4))):
            an = g.animals.spawn_at(k, px + x, py + y, 0)
            if an:
                an.age, an.variant = "adult", v
        give(g, ("wool", 4), ("cotton", 6), ("apple", 3), ("slime_gel", 12), ("iron_ingot", 3))
        g.messages.clear()
    yield ("acik_dunya", b, 11.0)

    def c():
        gs.game.world.objects[s.o1["id"]]["data"].clear()
        from ui.v1043_view import open_view
        open_view(gs, "ever", "makine:" + s.o1["id"])
    yield ("acik_makine", c, 1.0)

    def d():
        gs.panel.dismiss()
        o = gs.game.world.place("ev_loomm", int(gs.game.player.x // 32), int(gs.game.player.y // 32) + 1)
        from ui.v1043_view import open_view
        open_view(gs, "ever", "makine:" + o["id"])
    yield ("acik_tezgah", d, 1.0)

    def e():
        gs.panel.dismiss()
        g = gs.game
        w, px, py = g.world, int(g.player.x // 32), int(g.player.y // 32)
        for i, k in enumerate(("carpenter", "cooking_pot", "oven", "kitchen_bench", "ember_grill", "campfire")):
            w.place(k, px - 2 + i % 5, py - 1 - i // 5)
        from ui.panels import CraftPanel
        gs.open_panel(CraftPanel(gs, "cooking_pot"))
    yield ("acik_ocak", e, 1.5)

    def f():
        gs.panel.dismiss()
        from ui.panels import CraftPanel
        gs.open_panel(CraftPanel(gs, "carpenter"))
    yield ("acik_marangoz", f, 1.5)

@scene("balcik")
def _balcik(s):
    """Balçık yaratıkları: üç tür, biyomlarıyla."""
    gs = s.game_screen

    def a():
        s.set_setting("ui_theme37", os.environ.get("WF_THEME", "liquid"))
        s.world("infinite", seed=12345)
    yield (None, a, 2.0)

    def b():
        from game.biomes import GRASS
        from game.entities import Animal
        g = gs.game
        g.time = .45
        px, py = int(g.player.x // 32), int(g.player.y // 32)
        clear(g, 14, GRASS)
        g.animals.animals[:] = []
        g.rules["hostile"] = True
        for j, bio in enumerate(("green_forest", "desert", "snowy_forest", "swamp", "volcanic", "silent_lake")):
            for i, k in enumerate(("ooze_lopur", "ooze_tekgoz", "ooze_obur")):
                an = Animal(k, g.player.x - 250 + i * 60 + (j % 3) * 190, g.player.y + (70 if j < 3 else -60), g.rng)
                g.animals.eco_new(an, variant=bio)
                an.age, an.vx, an.vy = "adult", 40 if (i + j) % 2 else 0, 0
                g.animals.animals.append(an)
        g.messages.clear()
        g.update = lambda *a, **k: None                              # dursun: sıçrama anı görünsün
        g.play_time += .1
    yield ("balcik_dunya", b, 0.5)

@scene("balcik2")
def _balcik2(s):
    """Pelte'nin bölünmesi, madendeki balçıklar ve Günlük."""
    gs = s.game_screen

    def a():
        s.set_setting("ui_theme37", os.environ.get("WF_THEME", "liquid"))
        s.world("infinite", seed=12345)
    yield (None, a, 2.0)

    def b():
        from game.biomes import GRASS, SAND
        from game.entities import Animal
        from game.v1043 import ooze43 as Z
        g = gs.game
        g.time = .45
        px, py = int(g.player.x // 32), int(g.player.y // 32)
        clear(g, 16, SAND)
        g.world.set_tile(px, py + 5, GRASS)
        g.animals.animals[:] = []
        g.world.drops[:] = [] if isinstance(g.world.drops, list) else g.world.drops
        x, y = g.player.x, g.player.y

        def add(k, dx, dy, v="desert"):
            an = Animal(k, x + dx, y + dy, g.rng)
            g.animals.eco_new(an, variant=v)
            an.age, an.vx = "adult", 0
            g.animals.animals.append(an)
            return an
        add("ooze_big", -150, 62)
        m = add("ooze_big", -58, 62)
        g.animals.hit(m, 99)
        m = add("ooze_big", 95, 62)
        g.animals.hit(m, 99)
        for q in [q for q in g.animals.animals if q.alive and q.kind == "ooze_mid" and q.x > x]:
            q.x += 22 if q.x > x + 95 else -22
            g.animals.hit(q, 99)
        for i, k in enumerate(Z.KINDS):
            add(k, -110 + i * 110, -78)
        g.animals.animals[:] = [q for q in g.animals.animals if q.alive]
        for q in g.animals.animals:
            q.hurt = 0
        g.messages.clear()
        g.update = lambda *a, **k: None
    yield ("balcik_bolunme", b, 3.0)

    def j():
        from ui.journal import JournalPanel
        g = gs.game
        for k in ("ooze_lopur", "ooze_tekgoz", "ooze_obur", "ooze_big", "ooze_mid", "ooze_small", "duck", "goat"):
            g.journal["creatures"][k] = 1
        p = JournalPanel(gs)
        gs.open_panel(p)
        s.jp = p
    yield (None, j, 1.0)

    def t():
        s.jp.tab = "creatures"
        s.jp._fill()
    yield (None, t, 1.0)
    yield ("balcik_gunluk", lambda: setattr(s.jp.sv, "scroll_y", 0), 1.0)

@scene("paketler")
def _paketler(s):
    """1.0.0.4.3.0: tek dosyalı doku paketleri oyunda, açıkken değiştirilir."""
    import time
    gs = s.game_screen
    yield (None, lambda: s.world("infinite", seed=12345), 2.0)
    for pk in ("retro", "gercekci_64", "dogal_32", "bit8_8", "yenitarz"):
        def f(pk=pk):
            t = time.time()
            s.set_setting("texture_pack", pk)
            print("DBG", pk, "%.2f sn" % (time.time() - t), flush=True)
        yield ("paket_" + pk, f, 4.0)


if __name__ == "__main__":
    T.Shots().run()
