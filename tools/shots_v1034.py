"""v1.0.0.3.4 ekran görüntüleri: yeni ve değişen pencereler (Ayarlar sekmeleri, Market, Modlar, Günlük, Çanta,
Karakter, oyun ekranı). Kullanım: xvfb-run -s "-screen 0 1560x720x24" python tools/shots_v1034.py
Görüntüler shots_v1034/ klasörüne yazılır."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
os.environ.setdefault("WF_SHOT_OUT", os.path.join(ROOT, "shots_v1034"))

import autoshot  # noqa: E402
from kivy.core.window import Window  # noqa: E402
from kivy.uix.modalview import ModalView  # noqa: E402

autoshot.OUT = os.environ["WF_SHOT_OUT"]
os.makedirs(autoshot.OUT, exist_ok=True)
main = autoshot.main


class V1034Shots(autoshot.ShotApp):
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

        def new_world():
            g = main.Game(seed=12345, name="Ekran Testi")
            g.inventory.add("wood", 30)
            g.inventory.add("stone", 12)
            g.inventory.add("fiber", 10)
            g.inventory.add("sleeping_bag", 1)
            g.inventory.add("leather_satchel", 1)
            gs.start(g, None)
            self.sm.current = "game"
            state["g"] = g

        def settings(tab):
            def f():
                close_all()
                self.open_settings(self.sm.current_screen)
                for w in list(Window.children):
                    if isinstance(w, ModalView) and hasattr(w, "show"):
                        w.show(tab)
            return f

        yield ("menu", lambda: None, 1.2)
        yield ("enter_new", lambda: (self.goto("enter"), self.enter.set_tab("new")), 0.8)

        def char():
            from ui.panels5 import CharacterPanel, ProfileScreen
            CharacterPanel(ProfileScreen(self)).open()
        if want("character"):
            yield ("character_profile", char, 1.0)
            yield (None, close_all, 0.3)
        for tab in ("general", "video", "ui", "look", "sound", "access", "controls", "kbm", "pad", "lang", "beta",
                    "mods"):
            if want("settings"):
                yield ("settings_" + tab, settings(tab), 0.8)
        yield (None, close_all, 0.3)

        def search():
            settings("general")()
            for w in list(Window.children):
                if isinstance(w, ModalView) and hasattr(w, "head") and w.head.search is not None:
                    w.head.search.text = "ses"
        if want("settings"):
            yield ("settings_search", search, 1.2)
        yield (None, close_all, 0.3)
        if want("mods"):
            yield ("mods", lambda: self.open_mod_manager(), 1.0)
            yield (None, close_all, 0.3)
        yield (None, lambda: self.goto("menu"), 0.3)
        yield ("game", new_world, 2.5)
        if want("game"):
            yield ("inventory", lambda: gs.open_panel(main.InventoryPanel(gs)), 1.2)
            yield (None, close_all, 0.3)
            yield ("journal", lambda: gs.open_panel(main.JournalPanel(gs)), 1.2)
            yield (None, close_all, 0.3)
            yield ("market", lambda: gs.open_market(), 1.0)
            yield (None, close_all, 0.3)
            yield ("pause", lambda: gs.open_panel(main.PauseMenu(gs)), 1.0)
            yield (None, close_all, 0.3)
            yield ("map", lambda: gs.open_panel(main.MapPanel(gs)), 1.2)
            yield (None, close_all, 0.3)
            yield ("craft", lambda: gs.open_panel(main.CraftPanel(gs)), 1.0)
            yield (None, close_all, 0.3)
        for extra in getattr(self, "extra_steps", lambda s: ())(state):
            yield extra


if __name__ == "__main__":
    V1034Shots().run()
