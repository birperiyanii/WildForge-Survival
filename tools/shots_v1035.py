"""v1.0.0.3.5 ekran görüntüleri: ana menü (Devam Et, Başarımlar, İstatistikler, Çıkış), Başarımlar/İstatistikler,
Yedekler, vinç penceresi, özel mağaralar ve yeni canlılar. Kullanım:
  xvfb-run -s "-screen 0 1560x720x24" python tools/shots_v1035.py   ->  shots_v1035/"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
os.environ.setdefault("WF_SHOT_OUT", os.path.join(ROOT, "shots_v1035"))

import autoshot  # noqa: E402
from kivy.core.window import Window  # noqa: E402
from kivy.uix.modalview import ModalView  # noqa: E402

autoshot.OUT = os.environ["WF_SHOT_OUT"]
os.makedirs(autoshot.OUT, exist_ok=True)
main = autoshot.main


class V1035Shots(autoshot.ShotApp):
    def scenario(self):
        gs = self.game_screen
        state = {}
        only = set(filter(None, os.environ.get("WF_ONLY", "").split(",")))

        def want(name):
            return not only or any(name.startswith(o) for o in only)

        def close_all():
            for w in list(Window.children):
                if isinstance(w, ModalView):
                    w.dismiss()
            if gs.panel is not None:
                gs.panel.dismiss()

        def new_world(depth=0):
            def f():
                from game.config import TILE
                g = main.Game(seed=12345, name="v1.0.0.3.5 Testi")
                g.inventory.add("crane", 1)
                g.inventory.add("moss_filter", 2)
                g.inventory.add("rope", 6)
                gs.start(g, None)
                self.sm.current = "game"
                state["g"] = g
                if depth:
                    p = g.player
                    tx, ty = int(p.x // TILE), int(p.y // TILE)
                    g.unlocked.update(range(1, depth + 1)) if hasattr(g, "unlocked") else None
                    g.change_depth(depth, tx, ty, portal="crane")
            return f

        if want("menu"):
            def menu():
                self.goto("menu")
                self.menu.on_pre_enter()
            yield ("menu", menu, 1.2)

            def rec(tab):
                def f():
                    close_all()
                    from ui.records import RecordsPanel
                    RecordsPanel(self, tab).open()
                return f
            yield ("records_ach", rec("ach"), 1.0)
            yield ("records_stats", rec("stats"), 1.0)
            yield (None, close_all, 0.3)
        if want("game"):
            yield ("game", new_world(), 2.5)

            def crane():
                g = state["g"]
                from game.config import TILE
                p = g.player
                o = g.world.place("crane", int(p.x // TILE) + 1, int(p.y // TILE))
                g.world.place("moss_filter", int(p.x // TILE) - 1, int(p.y // TILE))
                from ui.pause import CranePanel
                gs.open_panel(CranePanel(gs, o))
            yield ("crane_panel", crane, 1.0)
            yield (None, close_all, 0.3)

            def hud():
                g = state["g"]
                g.buffs["dmg"] = [0.25, 80.0]
                g.buffs["res_cold"] = [0.7, 150.0]
                g.quests["active"].append({"id": "qdemo", "npc": "x", "vid": None, "cat": "v100_dig", "type": "dig",
                                           "title": "Kazı Ekibi", "n": 3, "prog": 1, "target": None, "desc": "",
                                           "reward": {"coin": 50}})
                fx, fy = g.front_point(26)
                a = g.animals.spawn_at("wolf", int(fx // 32), int(fy // 32), 0) if hasattr(g.animals, "spawn_at") else None
                gs.hud1035.update(g, force=True)
            yield ("hud", hud, 1.5)

            def inv_detail():
                g = state["g"]
                from game.equipment import new_meta
                import random
                for it in ("steel_sword", "bronze_sword"):
                    g.inventory.add(it, 1, meta=new_meta(it, rng=random.Random(4)))
                inv = main.InventoryPanel(gs)
                gs.open_panel(inv)
                idx = next(i for i, sl in enumerate(g.inventory.slots) if sl and sl[0] == "steel_sword")
                j = next(i for i, sl in enumerate(g.inventory.slots) if sl and sl[0] == "bronze_sword")
                g.equipment["offhand"] = None
                inv.sel = idx
                inv.refresh()
                from ui.itemcard import ItemDetailPanel
                ItemDetailPanel(gs, g.inventory.slots[idx], g.inventory.slots[j]).open()
            yield ("item_compare", inv_detail, 1.2)
            yield (None, close_all, 0.3)

            def inv_filter():
                inv = main.InventoryPanel(gs)
                gs.open_panel(inv)
                inv._cycle_filter()
                inv._cycle_filter()
            yield ("inventory_filter", inv_filter, 1.2)
            yield (None, close_all, 0.3)
        if want("cave"):
            for d in (2, 3, 4):
                yield ("cave_%d" % d, new_world(d), 3.0)

        def backups():
            close_all()
            g = state.get("g") or main.Game(seed=7, name="Yedek Testi")
            wid = self.store.new_id("Yedek Testi")
            from game import backups as BK
            for i in range(3):
                g.day = 2 + i
                self.store.save(wid, g.to_save())
                BK.make_backup(self.store, wid, force=True, now=1.7e9 + i * 700)
            worlds = [w for w in self.store.list() if w.get("id") == wid] or self.store.list()
            if worlds:
                from ui.records import BackupPanel
                BackupPanel(self, worlds[0]).open()
        if want("combat"):
            yield ("combat_game", new_world(), 2.5)

            def split():
                self.set_setting("split_use", True)
                self.set_setting("split_dodge", True)
                gs.relayout()
            yield ("combat_split", split, 1.2)

            def dpad():
                self.set_setting("touch_style", "dpad")
                gs.apply_settings()
                gs.relayout()
                from kivy.tests.common import UnitTestTouch
                j = gs.joy
                hx, hy = j._home()
                t = UnitTestTouch(hx + j.radius * 0.7, hy + j.radius * 0.7)
                t.touch_down()
                state["dpad_vec"] = j.vec
                state["dpad_t"] = t
            yield ("combat_dpad", dpad, 1.0)

            def dpad_up():
                print("DPAD VEC", state.get("dpad_vec"))
                state["dpad_t"].touch_up()
                self.set_setting("touch_style", "normal")
                gs.apply_settings()
            yield (None, dpad_up, 0.3)

            def unsplit():
                self.set_setting("split_use", False)
                self.set_setting("split_dodge", False)
                gs.relayout()
            yield (None, unsplit, 0.5)

            def pause():
                close_all()
                from ui.pause import PauseMenu
                gs.open_panel(PauseMenu(gs))
            yield ("combat_pause", pause, 1.0)
            for nm, mod, cls in (("spellbook", "ui.spellbook", "SpellBookPanel"),
                                 ("mastery", "ui.mastery_panel", "MasteryPanel"),
                                 ("gearbench", "ui.gear_bench", "GearBenchPanel")):
                def op(m=mod, c=cls):
                    close_all()
                    g = state["g"]
                    if c == "GearBenchPanel":
                        from game.equipment import new_meta
                        import random
                        g.inventory.add("steel_sword", 1, meta=new_meta("steel_sword", rng=random.Random(2)))
                    gs.open_panel(getattr(__import__(m, fromlist=[c]), c)(gs))
                yield ("combat_" + nm, op, 1.2)

            def setup():
                close_all()
                from ui.combat_controls import CombatControlsSetup
                CombatControlsSetup(gs.combat_controls).open()
            yield ("combat_setup", setup, 1.0)
            yield (None, close_all, 0.3)
        if want("worldui"):
            def nw():
                close_all()
                self.goto("enter")
                self.enter.set_tab("new")
            yield ("worldui_new", nw, 1.0)

            def opt(cat=None):
                def f():
                    close_all()
                    self.enter._pick("infinite")
                    self.enter._options()
                    if cat:
                        m = [w for w in Window.children if isinstance(w, ModalView)][0]
                        m.show_cat(cat)
                return f
            for c in (None, "rules", "hard", "game", "cheats"):
                yield ("worldui_opt_%s" % (c or "basic"), opt(c), 1.0)

            def cust(cat=None):
                def f():
                    close_all()
                    self.enter._pick("custom")
                    self.enter._custom()
                    if cat:
                        m = [w for w in Window.children if isinstance(w, ModalView)][0]
                        m.show_cat(cat)
                return f
            yield ("worldui_custom", cust(), 1.0)
            yield ("worldui_custom_gen", cust("gen"), 1.0)
            yield (None, close_all, 0.3)
        if want("modguide"):
            def mg():
                close_all()
                from ui.mod_manager import ModManagerPanel
                m = ModManagerPanel(self)
                m.open()
                m.show("guide")
            yield ("mod_guide", mg, 1.2)
            yield (None, close_all, 0.3)
        if want("water"):
            def water(pack="dogal"):
                def f():
                    close_all()
                    self.set_setting("texture_pack", pack)
                    g = main.Game(seed=12345, name="Su Testi")
                    gs.start(g, None)
                    self.sm.current = "game"
                    gs.apply_settings()
                    from game.config import TILE
                    from game.world import WATER_TILES
                    p = g.player
                    tx, ty = int(p.x // TILE), int(p.y // TILE)
                    spot = next(((x, y) for r in range(1, 160) for x, y in ((tx + r, ty), (tx - r, ty), (tx, ty + r),
                                 (tx, ty - r)) if g.world.tile_at(x, y) in WATER_TILES), None)
                    if spot:
                        p.x, p.y = (spot[0] + 3.5) * TILE, (spot[1] + 0.5) * TILE
                        g.world.ensure_chunks(p.x, p.y, 3, 5, budget=999)
                    state["g"] = g
                return f
            yield ("water_dogal", water("dogal"), 3.0)
            yield ("water_klasik", water("klasik"), 3.0)
            yield (None, lambda: self.set_setting("texture_pack", "dogal"), 0.3)
        if want("theme"):
            def th(theme, pack):
                def f():
                    close_all()
                    self.set_setting("texture_pack", pack)
                    self.set_setting("ui_theme", theme)
                return f
            yield (None, th("gece", "retro"), 1.5)

            def tg():
                gs2 = self.game_screen
                g = main.Game(seed=12345, name="Tema Testi")
                g.inventory.add("crane", 1)
                g.inventory.add("moss_filter", 2)
                gs2.start(g, None)
                self.sm.current = "game"
                from game.config import TILE
                p = g.player
                g.world.place("crane", int(p.x // TILE) + 1, int(p.y // TILE))
                g.quests["active"].append({"id": "qd", "npc": "x", "vid": None, "cat": "v100_dig", "type": "dig",
                                           "title": "Kazı Ekibi", "n": 3, "prog": 1, "target": None, "desc": "",
                                           "reward": {"coin": 50}})
                state["g"] = g
            yield ("theme_game", tg, 2.5)

            def tp():
                from ui.pause import PauseMenu
                self.game_screen.open_panel(PauseMenu(self.game_screen))
            yield ("theme_pause", tp, 1.0)
            yield (None, close_all, 0.3)

            def tsb():
                from ui.spellbook import SpellBookPanel
                self.game_screen.open_panel(SpellBookPanel(self.game_screen))
            yield ("theme_spellbook", tsb, 1.0)
            yield (None, close_all, 0.3)

            def tinv():
                inv = main.InventoryPanel(self.game_screen)
                self.game_screen.open_panel(inv)
            yield ("theme_inventory", tinv, 1.0)
            yield (None, close_all, 0.3)

            def tmenu():
                self.goto("menu")
                self.menu.on_pre_enter()
            yield ("theme_menu", tmenu, 1.0)

            def topt():
                self.goto("enter")
                self.enter._pick("infinite")
                self.enter._options()
            yield ("theme_options", topt, 1.0)
            yield (None, close_all, 0.3)
            yield (None, th("klasik", "dogal"), 1.5)
        if want("cliff"):
            def cliff():
                close_all()
                from game.biomes import CLIFF
                g = main.Game(seed=12345, name="Uçurum Testi")
                gs.start(g, None)
                self.sm.current = "game"
                p = g.player
                p.dir, p.facing = "right", (1, 0)
                tx, ty = g.front_tile()
                for dx in range(0, 3):
                    for dy in range(-1, 2):
                        o = g.world.obj_at(tx + dx, ty + dy)
                        if o:
                            g.world.remove_object(o)
                        g.world.set_tile(tx + dx, ty + dy, CLIFF)
                gs.hud1035.update(g, force=True)
                state["g"] = g
            yield ("cliff_target", cliff, 2.0)

            def mine():
                g = state["g"]
                g.inventory.add("pickaxe", 1)
                g.hotbar_index = next(i for i, sl in enumerate(g.inventory.slots) if sl and sl[0] == "pickaxe")
                for _ in range(12):
                    g.player.action_cd = 0
                    g.health.stamina = 100
                    g.interact()
            yield ("cliff_mined", mine, 1.5)
        if want("perf"):
            def perf():
                close_all()
                op = main.OptionsPanel(self)
                op.open()
                op.show("perf")
            yield ("settings_perf", perf, 1.2)
            yield (None, close_all, 0.3)
        if want("backup"):
            yield ("backups", backups, 1.0)
            yield (None, close_all, 0.3)


if __name__ == "__main__":
    V1035Shots().run()
