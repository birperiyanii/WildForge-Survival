"""Otomatik ekran görüntüsü senaryosu (CI'da xvfb + gerçek Kivy ile çalışır).

Oyunu gerçekten açar, birkaç sahneyi oynatır, her sahnenin ekran görüntüsünü
shots/ klasörüne yazar. Hatalar ve FPS shots/log.txt dosyasına kaydedilir.
Kullanım:  xvfb-run -s "-screen 0 1280x720x24" python tools/autoshot.py"""

import os
import sys
import time
import traceback

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
OUT = os.path.join(ROOT, "shots")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "log.txt"), "w", encoding="utf-8")


def log(*a):
    LOG.write(" ".join(str(x) for x in a) + "\n")
    LOG.flush()
    print(*a)


def hook(t, v, tb):
    log("EXCEPTION:", "".join(traceback.format_exception(t, v, tb)))


sys.excepthook = hook

from kivy.config import Config  # noqa: E402
Config.set("graphics", "width", os.environ.get("WF_W", "1280"))
Config.set("graphics", "height", os.environ.get("WF_H", "720"))
Config.set("kivy", "log_level", "info")

import main  # noqa: E402
from kivy.clock import Clock  # noqa: E402
from kivy.core.window import Window  # noqa: E402
from kivy.base import ExceptionHandler, ExceptionManager  # noqa: E402


class Catcher(ExceptionHandler):
    def handle_exception(self, inst):
        log("KIVY EXCEPTION:", "".join(traceback.format_exception(type(inst), inst, inst.__traceback__)))
        return ExceptionManager.PASS


ExceptionManager.add_handler(Catcher())


class ShotApp(main.WildForgeApp):
    def on_start(self):
        self.steps = list(self.scenario())
        self.fps = []
        Clock.schedule_interval(lambda dt: self.fps.append(Clock.get_fps()), 0.5)
        Clock.schedule_once(self.next_step, 2.0)

    def shot(self, name):
        path = os.path.join(OUT, name + ".png")
        Window.screenshot(name=path)
        # Kivy dosya adına sayı ekleyebilir; bulup yeniden adlandır
        base = os.path.join(OUT, name)
        for fn in os.listdir(OUT):
            if fn.startswith(name) and fn.endswith(".png") and fn != name + ".png":
                os.replace(os.path.join(OUT, fn), path)
        log("shot", name)

    def next_step(self, dt):
        if not self.steps:
            fps = [f for f in self.fps if f > 0]
            log("FPS ortalama %.1f, en düşük %.1f" % (sum(fps) / max(1, len(fps)), min(fps) if fps else 0))
            log("DONE")
            self.stop()
            return
        name, fn, wait = self.steps.pop(0)
        try:
            fn()
        except Exception:
            log("STEP FAILED", name, traceback.format_exc())
        Clock.schedule_once(lambda d: self._after(name), wait)

    def _after(self, name):
        try:
            if name:
                self.shot(name)
        except Exception:
            log("SHOT FAILED", name, traceback.format_exc())
        Clock.schedule_once(self.next_step, 0.3)

    def scenario(self):
        gs = self.game_screen
        state = {}

        def new_world():
            g = main.Game(seed=12345)
            gs.start(g)
            self.sm.current = "game"
            state["g"] = g

        def g():
            return state["g"]

        def walk():
            gs.joy.vec = (0.8, 0.3)

        def stop():
            gs.joy.vec = (0, 0)

        def close():
            if gs.panel:
                gs.panel.dismiss()

        yield ("01_menu", lambda: None, 1.0)
        yield ("02_world_day", new_world, 3.0)
        yield ("03_walking", walk, 2.5)
        yield (None, stop, 0.5)
        yield ("04_inventory", lambda: (g().inventory.add("wood", 20), g().inventory.add("axe", 1),
                                        g().inventory.add("berry", 5), gs.open_panel(main.InventoryPanel(gs))), 1.2)
        yield (None, close, 0.5)
        yield ("05_crafting", lambda: gs.open_panel(main.CraftPanel(gs)), 1.2)
        yield (None, close, 0.5)
        yield ("06_build_mode", lambda: (g().inventory.add("wood", 60), gs.toggle_build(True)), 1.5)
        yield (None, lambda: gs.toggle_build(False), 0.5)
        yield ("07_health", lambda: gs.open_panel(main.HealthPanel(gs)), 1.2)
        yield (None, close, 0.5)

        def night():
            gg = g()
            gg.time = 0.95
            gg.world.place("campfire", *gg.front_tile())
            fire = gg.world.obj_at(*gg.front_tile())
            if fire:
                gg.inventory.add("wood", 3)
                gg.campfire_action(fire, "fuel")
        yield ("08_night_campfire", night, 2.0)
        yield ("09_pause", lambda: gs.open_panel(main.PauseMenu(gs)), 1.2)
        yield (None, close, 0.5)
        yield ("10_death", lambda: setattr(g().player, "health", 0), 2.0)
        yield (None, close, 0.5)
        for extra in getattr(self, "extra_steps", lambda: [])():
            yield extra


if __name__ == "__main__":
    t0 = time.time()
    try:
        ShotApp().run()
    except Exception:
        log("FATAL", traceback.format_exc())
    log("süre %.1f sn" % (time.time() - t0))
