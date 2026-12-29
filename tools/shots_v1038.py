"""v1.0.0.3.8 ekran görüntüleri: Renkler, Karakter, Çanta (Bilgi), Harita, Yaratıcı, Ayarlar, tema denemeleri.
Kullanım: xvfb-run -s "-screen 0 1560x720x24" python tools/shots_v1038.py
WF_ONLY=ad1,ad2 yalnız o adlarla başlayan adımlar; WF_THEME=gece birleşik mod (arayüz + doku) dener.
Görüntüler shots_v1038/ klasörüne yazılır (WF_SHOT_OUT ile değişir)."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
os.environ.setdefault("WF_SHOT_OUT", os.path.join(ROOT, "shots_v1038"))

import autoshot  # noqa: E402
from kivy.core.window import Window  # noqa: E402
from kivy.uix.modalview import ModalView  # noqa: E402

autoshot.OUT = os.environ["WF_SHOT_OUT"]
os.makedirs(autoshot.OUT, exist_ok=True)
main = autoshot.main


class V1038Shots(autoshot.ShotApp):
    def build(self):
        r = super().build()
        # v1.0.0.3.8: 1.0.0.3.7 tema sistemi (tema + mod) ve doku paketi ortamdan seçilir
        self.set_setting("ui_theme37", os.environ.get("WF_THEME") or "klasik")
        self.set_setting("ui_mode37", os.environ.get("WF_MODE") or "klasik")
        self.set_setting("texture_pack", os.environ.get("WF_PACK") or "yenitarz")
        return r

    def scenario(self):
        gs = self.game_screen
        state = {}
        only = set(filter(None, os.environ.get("WF_ONLY", "").split(",")))
        sfx = os.environ.get("WF_THEME", "")
        sfx = ("_" + sfx) if sfx else ""

        def want(name):
            return not only or any(name.startswith(o) for o in only)

        def close_all():
            for w in list(Window.children):
                if isinstance(w, ModalView):
                    w.dismiss()
            if gs.panel is not None:
                gs.panel.dismiss()

        def new_world(creative=False):
            def f():
                g = main.Game(seed=12345, name="Ekran Testi", mode="creative") if creative else \
                    main.Game(seed=12345, name="Ekran Testi")
                for iid, n in (("wood", 30), ("stone", 12), ("fiber", 10), ("bread", 3), ("stone_pickaxe", 1),
                               ("sleeping_bag", 1)):
                    try:
                        g.inventory.add(iid, n)
                    except Exception:
                        pass
                gs.start(g, None)
                self.sm.current = "game"
                state["g"] = g
            return f

        def char():
            from ui.panels5 import CharacterPanel, ProfileScreen
            CharacterPanel(ProfileScreen(self)).open()

        def char_tab(tab, target=None):
            def f():
                for w in list(Window.children):
                    if hasattr(w, "show_tab") and hasattr(w, "picker"):
                        w.show_tab(tab)
                        if target:
                            w.set_target(target)
                        if tab == "head" and target == "hair_c":
                            w.picker.show_tab("spectrum")
                        if tab == "cloth":
                            w.picker.show_tab("sliders")
            return f

        def renkler(tab):
            def f():
                close_all()
                from ui.colorpicker import RenklerPanel
                p = RenklerPanel(color=(37, 83, 232, 255))
                p.open()
                p.picker.show_tab(tab)
            return f

        def settings(tab):
            def f():
                close_all()
                self.open_settings(self.sm.current_screen)
                for w in list(Window.children):
                    if isinstance(w, ModalView) and hasattr(w, "show"):
                        w.show(tab)
            return f

        yield ("menu" + sfx, lambda: None, 1.2)
        if want("character"):
            yield ("character_head" + sfx, char, 1.0)
            yield ("character_hair_spectrum" + sfx, char_tab("head", "hair_c"), 0.6)
            yield ("character_cloth" + sfx, char_tab("cloth", "shirt_c"), 0.6)
            yield ("character_acc" + sfx, char_tab("acc"), 0.6)
            yield (None, close_all, 0.3)
        if want("settings"):
            for tab in getattr(self, "settings_tabs", ("general", "video", "ui", "look", "sound", "access",
                                                         "controls")):
                yield ("settings_" + tab + sfx, settings(tab), 0.8)
            yield (None, close_all, 0.3)
        yield (None, lambda: self.goto("menu"), 0.3)
        yield ("game" + sfx, new_world(), 2.5)
        if want("renkler"):
            for tab in ("grid", "spectrum", "sliders"):
                yield ("renkler_" + tab + sfx, renkler(tab), 0.8)
            yield (None, close_all, 0.3)
        if want("inventory"):
            def inv_info():
                close_all()
                p = main.InventoryPanel(gs)
                gs.open_panel(p)
                if hasattr(p, "show_info"):
                    p.sel = ("inv", 0) if hasattr(p, "sel") else None
                    try:
                        p.select_slot(0)
                    except Exception:
                        pass
            yield ("inventory" + sfx, lambda: gs.open_panel(main.InventoryPanel(gs)), 1.2)
            yield (None, close_all, 0.3)
        if want("map"):
            def map_marks():
                g = state["g"]
                sx, sy = g.surface.spawn_tile
                for i, (nm, kd) in enumerate((("Mağara", "cave_entrance"), ("Demir", "ore"), ("Sandık", "chest"),
                                              ("Çukur", "cave_hole"), ("Ceset", "skull"))):
                    g.add_marker(nm, kd, sx + 8 + i * 6, sy - 6 + (i % 2) * 10)
                p = main.MapPanel(gs)
                gs.open_panel(p)
                p.zoom_step(1)
            yield ("map" + sfx, map_marks, 1.2)
            yield (None, close_all, 0.3)
        def clear_area(w, x0, y0, x1, y1):
            for xx in range(x0, x1 + 1):
                for yy in range(y0, y1 + 1):
                    ex = w.obj_at(xx, yy)
                    if ex is not None:
                        w.remove_object(ex)

        def goto_kind(kinds, dy=-1.6, big=False):
            def f():
                g = state["g"]
                w = g.surface
                sx, sy = w.spawn_tile
                hit = None
                for r in range(4, 700, 2):
                    for x in range(sx - r, sx + r + 1):
                        for y in (sy - r, sy + r):
                            if w.gen_object_kind(x, y, w.gen_tile(x, y)) in kinds:
                                if big:
                                    w.ensure_chunks((x + 0.5) * 32, (y + 0.5) * 32, 1, 3, budget=99)
                                    o = w.obj_at(x, y)
                                    if not (o and o["data"].get("big")):
                                        continue
                                hit = (x, y)
                                break
                        if hit:
                            break
                    if hit:
                        break
                ex, ey = hit
                g.player.x, g.player.y = ex * 32, (ey + dy) * 32
                w.ensure_chunks(g.player.x, g.player.y, 2, 3, budget=99)
                g.time = 0.45
                g.player.dir = "up"
                g.messages.clear()
                g.tutorial.step = 99
            return f
        if want("cave"):
            yield ("cave_entrance" + sfx, goto_kind(("cave_entrance",)), 2.0)
        if want("mine"):
            yield ("mine_entrance" + sfx, goto_kind(("mine_entrance",)), 2.0)
        if want("ore"):
            def ore_show():
                """Vitrin: küçük ve büyük cevherler, farklı biyom tabanlarıyla (oyuncunun önüne yerleştirilir)."""
                g = state["g"]
                w = g.surface
                p = g.player
                tx0, ty0 = int(p.x // 32) - 8, int(p.y // 32) + 3
                ores = ("coal", "iron_ore", "gold_ore", "ruby", "sapphire", "emerald", "amethyst", "crystal_ore")
                bases = ("stone", "forest", "sand", "snow", "swamp", "mushroom", "volcanic", "stone")
                for i, (o, b) in enumerate(zip(ores, bases)):
                    for big in (False, True):
                        x, y = tx0 + i * 2 + 1, ty0 - (6 if big else 0)
                        for xx in range(x - 1, x + 1):
                            for yy in range(y, y + 2):
                                ex = w.obj_at(xx, yy)
                                if ex is not None:
                                    w.remove_object(ex)
                        ob = w.place("ore_" + o, x, y)
                        ob["data"]["ob"] = b
                        if big:
                            ob["data"]["big"] = True
                g.messages.clear()
                g.tutorial.step = 99
                p.dir = "up"
            yield ("ore_small_big" + sfx, ore_show, 2.0)

            def size_show():
                """Boy karşılaştırması: Büyük kaya, büyük cevher, kaya, küçük cevher (yan yana)."""
                g = state["g"]
                w = g.surface
                p = g.player
                tx0, ty0 = int(p.x // 32) - 7, int(p.y // 32) + 2
                clear_area(w, tx0 - 1, ty0 - 1, tx0 + 15, ty0 + 2)
                row = (("boulder", None), ("ore_ruby", True), ("rock", None), ("ore_ruby", False),
                       ("boulder", None), ("ore_iron_ore", True), ("rock", None), ("ore_iron_ore", False))
                for i, (k, big) in enumerate(row):
                    ob = w.place(k, tx0 + i * 2, ty0)
                    if big is not None:
                        ob["data"]["ob"] = "stone"
                        ob["data"]["big"] = big
                g.messages.clear()
                g.tutorial.step = 99
                p.dir = "up"
            yield ("ore_size" + sfx, size_show, 2.0)
        if want("biomecave"):
            def cave_show(biomes):
                def f():
                    g = state["g"]
                    w = g.surface
                    p = g.player
                    tx0, ty0 = int(p.x // 32) - 7, int(p.y // 32) + 1
                    clear_area(w, tx0 - 3, ty0 - 2, tx0 + 22, ty0 + 3)
                    for i, b in enumerate(biomes):
                        ob = w.place("cave_entrance", tx0 + i * 4 + 1, ty0)
                        ob["data"]["b"] = b
                        ob["data"]["v"] = "forest"
                    g.messages.clear()
                    g.tutorial.step = 99
                    p.dir = "down"
                return f
            yield ("caves_1" + sfx, cave_show(("desert", "snowy_forest", "volcanic", "mushroom_forest")), 2.0)
            yield ("caves_2" + sfx, cave_show(("tropical_forest", "swamp", "forgotten_ruins", "coral_shores")), 2.0)

            def mine_show():
                g = state["g"]
                w = g.surface
                p = g.player
                tx0, ty0 = int(p.x // 32), int(p.y // 32) + 1
                clear_area(w, tx0 - 4, ty0 - 2, tx0 + 4, ty0 + 3)
                w.place("mine_entrance", tx0 + 1, ty0 + 1)
                g.messages.clear()
                p.dir = "down"
            yield ("mine_2x2" + sfx, mine_show, 2.0)
        if want("trees"):
            def tree_show(kinds):
                def f():
                    g = state["g"]
                    w = g.surface
                    p = g.player
                    tx0, ty0 = int(p.x // 32) - 9, int(p.y // 32) - 2
                    clear_area(w, tx0 - 2, ty0 - 3, tx0 + 20, ty0 + 6)
                    for i, k in enumerate(kinds):
                        w.place(k, tx0 + (i % 4) * 5 + 1, ty0 + (i // 4) * 4)
                    g.messages.clear()
                    p.dir = "down"
                return f
            yield ("agaclar_1" + sfx, tree_show(("tree", "oak", "giant_oak", "beech", "dead_tree", "palm",
                                                 "swamp_tree", "jungle_tree")), 2.0)
            yield ("agaclar_2" + sfx, tree_show(("banana_tree", "birch_yellow", "maple_orange", "maple_red",
                                                 "pine_snow", "fir_snow", "small_pine", "giant_mushroom")), 2.0)
        if want("plants"):
            def plant_show(kinds):
                def f():
                    g = state["g"]
                    w = g.surface
                    p = g.player
                    tx0, ty0 = int(p.x // 32) - 8, int(p.y // 32) - 4
                    clear_area(w, tx0 - 2, ty0 - 2, tx0 + 20, ty0 + 9)
                    for i, k in enumerate(kinds):
                        o_ = w.place(k, tx0 + (i % 9) * 2, ty0 + (i // 9) * 2)
                        if o_ is not None and k in ("bush", "fruit_bush", "winter_bush"):
                            o_["state"] = ("berries", "bare", "picked")[i % 3]
                    g.messages.clear()
                    p.dir = "down"
                return f
            PL_ = ("flower_red", "flower_yellow", "flower_blue", "fern", "reeds", "tall_grass", "mushroom",
                   "big_leaf", "vine", "lily", "lotus", "moss_patch", "leaf_pile", "golden_leaf_pile", "autumn_flower",
                   "mountain_flower", "edelweiss", "mountain_grass", "mountain_shrub", "jungle_orchid", "tropical_flower",
                   "tropical_mushroom", "glow_mushroom", "mushroom_purple", "toxic_shroom", "poison_plant", "swamp_shrub",
                   "swamp_roots", "cave_roots", "lichen", "dead_bush", "desert_flower", "cactus", "heat_plant",
                   "ash_plant", "ember_bloom", "volcanic_flower", "sky_bloom", "coconut", "stump", "bush", "fruit_bush",
                   "winter_bush")
            yield ("bitkiler_1" + sfx, plant_show(PL_[:27]), 2.0)
            yield ("bitkiler_2" + sfx, plant_show(PL_[27:]), 2.0)
        if want("yapilar"):
            def build_show(kinds, house=False):
                def f():
                    g = state["g"]
                    w = g.surface
                    p = g.player
                    tx0, ty0 = int(p.x // 32) - 9, int(p.y // 32) - 4
                    clear_area(w, tx0 - 2, ty0 - 2, tx0 + 22, ty0 + 9)
                    for i, k in enumerate(kinds):
                        o_ = w.place(k, tx0 + (i % 9) * 2 + (1 if i // 9 % 2 else 0), ty0 + (i // 9) * 2)
                        if o_ is not None and k == "campfire":
                            o_["state"] = "lit"
                    if house:
                        hx, hy = tx0 + 13, ty0 + 3
                        for dx in range(6):
                            w.place("wood_wall", hx + dx, hy)
                            w.place("wood_wall" if dx != 2 else "wood_door", hx + dx, hy + 4)
                        for dy in range(1, 4):
                            w.place("wood_wall", hx, hy + dy)
                            w.place("wood_wall", hx + 5, hy + dy)
                        for dx in range(1, 5):
                            for dy in range(1, 4):
                                w.place("wood_floor", hx + dx, hy + dy)
                        w.place("bed", hx + 1, hy + 1)
                        w.place("table", hx + 3, hy + 2)
                        w.place("chest", hx + 4, hy + 1)
                    g.messages.clear()
                    p.dir = "down"
                return f
            yield ("yapilar_1" + sfx, build_show(("workbench", "stonecutter", "furnace", "anvil", "weapon_bench",
                                                  "armor_bench", "loom", "leather_bench", "alchemy", "jewelry",
                                                  "mechanic", "crystal_table", "oven", "cooking_pot", "staff_bench",
                                                  "campfire", "stove", "ember_grill")), 2.0)
            yield ("yapilar_2" + sfx, build_show(("tent", "camp_flag", "bedroll", "lamp", "aquarium", "display_case",
                                                  "pedestal", "flower_pot", "painting", "feeder", "water_trough",
                                                  "pet_bed", "tnt", "minecart", "ancient_pillar", "ruin_statue",
                                                  "old_chest", "supply_crate"), house=True), 2.0)
            yield ("yapilar_3" + sfx, build_show(("v_well", "v_tower", "v_barn", "v_stall", "v_board",
                                                  "v_brazier", "v_totem", "v_banner", "v_fence", "fire_shrine",
                                                  "golem_altar", "spider_nest", "fallen_log", "mine_support", "boat",
                                                  "raft", "bear_trap", "spike_trap")), 2.0)
        if want("canlilar"):
            def anim_show(kinds):
                def f():
                    from game.entities import Animal as _An
                    g = state["g"]
                    p = g.player
                    clear_area(g.surface, int(p.x // 32) - 10, int(p.y // 32) - 5, int(p.x // 32) + 10, int(p.y // 32) + 6)
                    g.animals.animals = [a for a in g.animals.animals if a.pet]
                    for i, k in enumerate(kinds):
                        a = _An(k, p.x - 330 + (i % 8) * 90, p.y - 120 + (i // 8) * 80, g.rng)
                        a.speed_k = 0.0
                        a.vx = a.vy = 0.0
                        g.animals.animals.append(a)
                    g.messages.clear()
                    p.dir = "down"
                return f
            AN_ = ("deer", "horse", "cow", "sheep", "wolf", "bear", "boar", "fox", "rabbit", "chicken", "camel",
                   "crocodile", "jaguar", "monkey", "parrot", "eagle", "owl", "frog", "snake", "scorpion", "lizard",
                   "mountain_goat", "squirrel", "hedgehog")
            yield ("canlilar_1" + sfx, anim_show(AN_), 1.0)
        if want("layout"):
            def edit_target():
                gs.edit_layout()
                gs.edit.sel = "target"
                gs.edit._sync()
            yield ("layout_target" + sfx, edit_target, 1.0)
            yield (None, lambda: gs.edit._done(False) if gs.edit else None, 0.4)
        if want("pause"):
            yield ("pause" + sfx, lambda: gs.open_panel(main.PauseMenu(gs)), 1.0)
            yield (None, close_all, 0.3)
        if want("craft"):
            yield ("craft" + sfx, lambda: gs.open_panel(main.CraftPanel(gs)), 1.0)
            yield (None, close_all, 0.3)
        for extra in getattr(self, "extra_steps", lambda s: ())(state):
            yield extra
        if want("inv38"):
            def inv_open():
                g = state["g"]
                for iid, n in (("axe", 1), ("pickaxe", 1), ("coin", 120), ("bread", 4), ("bandage", 3),
                               ("arrow", 20), ("leather_helmet", 1)):
                    try:
                        g.inventory.add(iid, n)
                    except Exception:
                        pass
                for iid, key in (("axe", "axe"), ("pickaxe", "pickaxe"), ("coin", "coin"), ("bread", "food"),
                                 ("bandage", "bandage1"), ("arrow", "ammo1")):
                    i = next((j for j, s_ in enumerate(g.inventory.slots) if s_ and s_[0] == iid), None)
                    if i is not None:
                        g.kit_put(i, key)
                gs.open_panel(main.InventoryPanel(gs))
            yield ("inventory38" + sfx, inv_open, 1.2)
            yield ("equipment38" + sfx, lambda: gs.panel._open_equipment(), 1.2)

            def eq_sel():
                gs.panel._tap("head")
            yield ("equipment38_sel" + sfx, eq_sel, 0.8)
            yield (None, close_all, 0.3)
        if want("layout38"):
            def edit_sel(k):
                def f():
                    if gs.edit is None:
                        gs.edit_layout()
                    gs.edit.sel = k
                    gs.edit._sync()
                return f
            yield ("editor_quest" + sfx, edit_sel("quest"), 1.0)
            yield ("editor_stats" + sfx, edit_sel("stats"), 1.0)
            yield ("editor_cond" + sfx, edit_sel("cond"), 1.0)
            yield (None, lambda: gs.edit._done(False) if gs.edit else None, 0.4)
        if want("pets38"):
            def pet_open():
                g = state["g"]
                a = next((x for x in g.animals.animals if x.spec.get("ai") not in ("predator",)), None)
                if a is None:
                    return
                g.make_pet(a)
                from ui.v1043_pets import PetsWindow
                gs.open_panel(PetsWindow(gs))
            yield ("pets_panel" + sfx, pet_open, 1.2)
            yield ("pets_release_confirm" + sfx, lambda: gs.panel.btn_release.dispatch("on_release"), 0.8)
            yield ("pets_released" + sfx, lambda: gs.panel.btn_release.dispatch("on_release")
                   if gs.panel is not None and hasattr(gs.panel, "btn_release") else None, 0.8)
            yield (None, close_all, 0.3)
        if want("win38"):
            from ui.journal import JournalPanel
            from ui.healthui import HealthPanel
            from ui.craftpanel import CraftPanel
            for nm_, cls_ in (("win_journal", JournalPanel), ("win_health", HealthPanel), ("win_craft", CraftPanel)):
                yield (nm_ + sfx, lambda c_=cls_: gs.open_panel(c_(gs)), 1.2)
                yield (None, close_all, 0.4)
            yield ("win_pause" + sfx, lambda: gs.open_panel(main.PauseMenu(gs)), 1.0)
            yield (None, close_all, 0.4)
        if os.environ.get("WF_HEADERTABS"):
            from ui.craftpanel import CraftPanel as _CPh
            _CPh.HEADER_TABS = True
        if want("craftside"):
            from ui.craftpanel import CraftPanel as _CP
            yield ("craft_ust" + sfx, lambda: gs.open_panel(_CP(gs)), 1.2)
            yield (None, close_all, 0.4)

            def side():
                _CP.SIDE_TABS = True
                gs.open_panel(_CP(gs))
            yield ("craft_sol" + sfx, side, 1.2)
            yield (None, lambda: (setattr(_CP, "SIDE_TABS", False), close_all()), 0.4)

            def st_side():
                _CP.SIDE_TABS = True
                g_ = state["g"]
                o_ = g_.world.place("workbench", int(g_.player.x // 32) + 1, int(g_.player.y // 32))
                gs.open_panel(_CP(gs, station="workbench"))
            yield ("craft_istasyon_sol" + sfx, st_side, 1.2)
            yield (None, lambda: (setattr(_CP, "SIDE_TABS", False), close_all()), 0.4)
            yield ("craft_istasyon_ust" + sfx, lambda: gs.open_panel(_CP(gs, station="workbench")), 1.2)
            yield (None, close_all, 0.4)
        if want("sidewins"):
            from ui.journal import JournalPanel as _JP
            from ui.frontend import OptionsPanel as _OP
            from ui.spellbook import SpellBookPanel as _SB
            from ui.records import RecordsPanel as _RP
            from ui.cheats38 import CheatsPanel as _CH
            from ui.creative import CreativePanel as _CR
            yield ("yan_ayarlar" + sfx, lambda: self.open_settings(gs), 1.2)
            yield (None, close_all, 0.4)
            yield ("yan_gunluk" + sfx, lambda: gs.open_panel(_JP(gs)), 1.2)
            yield (None, close_all, 0.4)
            yield ("yan_buyu" + sfx, lambda: gs.open_panel(_SB(gs)), 1.2)
            yield (None, close_all, 0.4)
            yield ("yan_basarim" + sfx, lambda: _RP(self).open(), 1.2)
            yield (None, close_all, 0.4)
        if want("stations"):
            ST_ = ("workbench", "stonecutter", "furnace", "anvil", "weapon_bench", "armor_bench", "loom",
                   "leather_bench", "alchemy", "jewelry", "mechanic", "crystal_table", "oven", "cooking_pot",
                   "staff_bench", "golem_altar", "element_altar", "campfire")
            for kind_ in ST_:
                def put_st(k_=kind_):
                    from game.config import TILE as _T
                    g_ = state["g"]
                    p_ = g_.player
                    tx_, ty_ = int(p_.x // _T), int(p_.y // _T)
                    for dx_ in range(-2, 3):
                        for dy_ in range(-2, 3):
                            o_ = g_.world.obj_at(tx_ + dx_, ty_ + dy_)
                            if o_:
                                g_.world.remove_object(o_)
                    o_ = g_.world.place(k_, tx_ + 1, ty_)
                    if k_ == "campfire" and o_:
                        o_["state"] = "lit"
                    p_.dir, p_.facing, p_.action_cd = "right", (1.0, 0.0), 0
                    g_.hotbar_index = next((j for j in range(9) if not g_.inventory.slots[j]), 0)
                    g_.interact()
                    print("DBG station", k_, o_ is not None, g_.open_craft, g_.ui_request, g_.open_campfire is not None)
                yield ("istasyon_" + kind_ + sfx, put_st, 1.5)
                yield (None, lambda: print("DBG panel", [w.__class__.__name__ for w in Window.children]), 0.1)
                yield (None, close_all, 0.5)
        if want("tutback"):
            def tb1():
                self.settings["tut_asked"] = False
                self.sm.current = "menu"
                self.sm.get_screen("menu")._new_world()
            yield ("tutback_a" + sfx, tb1, 1.0)

            def tb2():
                en = self.sm.get_screen("enter")
                en._create() if hasattr(en, "_create") else None
                print("DBG modal", [w.__class__.__name__ for w in Window.children])
            yield ("tutback_b" + sfx, tb2, 1.0)
            yield ("tutback_c" + sfx, lambda: self._back(Window, 27), 3.0)
            yield (None, lambda: print("DBG cur", self.sm.current, [w.__class__.__name__ for w in Window.children]), 6.0)
            yield (None, lambda: print("DBG cur2", self.sm.current), 0.5)
        if want("menus38"):
            def to_menu():
                self.sm.current = "menu"
            yield ("menu_main" + sfx, to_menu, 1.2)
            yield ("menu_continue_saved" + sfx, lambda: self.sm.get_screen("menu")._continue(), 1.2)
            yield ("menu_new_world" + sfx, lambda: self.sm.get_screen("menu")._new_world(), 1.2)

            def ask_tut():
                en = self.sm.get_screen("enter")
                en._ask_tutorial(lambda: None)
            yield ("menu_tutorial_question" + sfx, ask_tut, 1.0)
            yield (None, lambda: self.sm.get_screen("enter").tut_modal.dismiss(), 0.3)

            def settings_tab(tab):
                def f():
                    from ui.frontend import OptionsPanel
                    if state.get("op") is None:
                        state["op"] = OptionsPanel(self.sm.get_screen("menu").app)
                        state["op"].open()
                    state["op"].show(tab)
                return f
            for tb in ("general", "controls", "ui", "access"):
                yield ("settings_" + tb + sfx, settings_tab(tb), 1.0)
            yield (None, lambda: state["op"].dismiss(), 0.3)
            yield (None, to_menu, 0.5)
        if want("cheats38"):
            def new_world_opts(opts):
                def f():
                    g = main.Game(seed=12345, name="Ekran Testi", options=opts)
                    gs.start(g, None)
                    self.sm.current = "game"
                    state["g"] = g
                return f
            yield (None, new_world_opts({"cheats_on": "off"}), 2.0)
            yield ("pause_no_cheats" + sfx, lambda: gs.open_panel(main.PauseMenu(gs)), 1.0)
            yield (None, close_all, 0.3)
            yield (None, new_world_opts({"cheats_on": "on", "cause_attack": "light"}), 2.0)
            yield ("pause_cheats" + sfx, lambda: gs.open_panel(main.PauseMenu(gs)), 1.0)
            yield (None, close_all, 0.3)

            def open_cheats():
                from ui.cheats38 import CheatsPanel
                gs.open_panel(CheatsPanel(gs))
            yield ("cheats_general" + sfx, open_cheats, 1.0)
            yield ("cheats_combat" + sfx, lambda: gs.panel.show("combat"), 0.8)
            yield ("cheats_nonlethal" + sfx, lambda: gs.panel.show("nonlethal"), 0.8)
            yield (None, close_all, 0.3)

            def world_opts():
                from ui.panels6 import WorldOptionsPanel
                from game.modes import CUSTOM_DEFAULTS
                p_ = WorldOptionsPanel(dict(CUSTOM_DEFAULTS), lambda v: None, mode="infinite")
                p_.open()
                state["wo"] = p_
                p_.show_cat("cheats")
            yield ("world_cheats_tab" + sfx, world_opts, 1.2)
            yield (None, lambda: state["wo"].dismiss(), 0.3)
        if want("dbgcr"):
            def dbg():
                from game.modes import rules_for
                g = state["g"]
                g.rules = rules_for("creative", g.options)
                g.mode = "creative"
                gs.relayout()
            yield ("dbgcr_a" + sfx, dbg, 0.8)

            def hit():
                b = gs.btn_creative
                cx, cy = b.to_window(*b.center)
                print("DBG btn", b.pos, b.size, b.opacity, b.disabled, "win", cx, cy)
                def walk(w, d=0):
                    for c in w.children:
                        try:
                            x, y = c.to_widget(cx, cy)
                            if c.collide_point(x, y) and c is not b:
                                print("DBG over", d, c.__class__.__name__, getattr(c, "text", "")[:20], c.opacity)
                        except Exception:
                            pass
                        walk(c, d + 1)
                walk(Window)
                b.dispatch("on_release")
            yield ("dbgcr_b" + sfx, hit, 0.8)
            yield (None, lambda: print("DBG modal", [w.__class__.__name__ for w in Window.children]), 0.3)
        if want("creative"):
            yield ("creative_game" + sfx, new_world(True), 2.5)
            yield ("creative_panel" + sfx, lambda: gs.open_creative(), 1.2)
            yield ("creative_tools" + sfx, lambda: [w.show("tools") for w in Window.children if hasattr(w, "tab_btns")
                                                    and hasattr(w, "cplace")], 1.0)
            yield ("creative_time" + sfx, lambda: [w.show("time") for w in Window.children if hasattr(w, "cplace")],
                   1.0)
            yield ("creative_search" + sfx, lambda: [setattr(w.search, "text", "taş") for w in Window.children
                                                     if hasattr(w, "cplace")], 1.0)
            yield (None, close_all, 0.3)


if __name__ == "__main__":
    V1038Shots().run()
