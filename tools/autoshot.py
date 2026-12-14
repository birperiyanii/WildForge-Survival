import math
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
            g = main.Game(seed=12345, name="Ekran Testi")
            gs.start(g, None)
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
        yield ("01b_worlds", lambda: setattr(self.sm, "current", "worlds"), 1.0)
        yield ("01c_new_world", lambda: setattr(self.sm, "current", "new_world"), 1.0)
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
        yield ("10_map", lambda: gs.open_panel(main.MapPanel(gs)), 1.5)
        yield (None, close, 0.5)
        yield ("11_journal", lambda: gs.open_panel(main.JournalPanel(gs)), 1.2)
        yield (None, lambda: (gs.panel._set("items") if gs.panel else None), 0.6)
        yield ("12_collection", lambda: None, 0.5)
        yield (None, close, 0.5)
        yield ("13_settings", lambda: self.open_settings_panel(gs), 1.2)
        yield (None, close, 0.5)

        def day_build():
            gg = g()
            gg.time = 0.45
            p = gg.player
            cx, cy = int(p.x // 32), int(p.y // 32) + 3
            for dx in range(-2, 3):
                for dy in range(-2, 3):
                    t = (cx + dx, cy + dy)
                    o = gg.world.obj_at(*t)
                    if o:
                        gg.world.remove_object(o)
                    gg.world.set_tile(t[0], t[1], 3)
                    if max(abs(dx), abs(dy)) == 2:
                        gg.world.place("wood_door" if (dx, dy) == (0, -2) else "wood_wall", *t)
                    else:
                        gg.world.place("wood_floor", *t)
            gg.world.place("bed", cx - 1, cy + 1)
            gg.world.place("chest", cx + 1, cy + 1)
            gg.world.place("lamp", cx + 1, cy - 1)
            gs.view.chunk_tex.clear()
        yield ("14_house", day_build, 1.5)
        def goto_biome(bid):
            import math as _m
            from game.biomes import LAND_WALK
            gg = g()
            w = gg.world
            for r in range(0, 8000, 24):
                n = max(8, r // 6)
                for k in range(n):
                    x = int(_m.cos(k / n * 6.283) * r)
                    y = int(_m.sin(k / n * 6.283) * r)
                    if w.biome_at(x, y) == bid and all(w.biome_at(x + dx, y + dy) == bid for dx, dy in
                                                       ((14, 0), (-14, 0), (0, 14), (0, -14))) \
                            and w.gen_tile(x, y) in LAND_WALK:
                        gg.player.x, gg.player.y = (x + 0.5) * 32, (y + 0.5) * 32
                        w.ensure_chunks(gg.player.x, gg.player.y, 2, 3, budget=99)
                        o = w.obj_at(x, y)
                        if o:
                            w.remove_object(o)
                        gg.time = 0.45
                        gg.animals.animals = []
                        for _ in range(40):
                            gg.animals.spawn_random(False, min_dist=120)
                            gg.animals.spawn_random(True, min_dist=40)
                        gg.update_status()
                        log("biome", bid, x, y)
                        return
            log("biome not found", bid)

        from game.biomes import available
        from game.biomes import BIOMES as _B
        for i, bid in enumerate(b for b in available() if b != "green_forest" and not _B[b].get("underground")):
            yield ("2%d_%s" % (i, bid), lambda bid=bid: goto_biome(bid), 3.0)
        # ---------------- v0.2.0 yeraltı
        def to_entrance():
            gg = g()
            from game.biomes import LAND_WALK
            w = gg.surface
            if gg.depth:
                gg.world, gg.depth = w, 0
            sx, sy = w.spawn_tile
            for r in range(4, 400, 3):
                hit = None
                for x in range(sx - r, sx + r + 1):
                    for y in (sy - r, sy + r):
                        if w.gen_object_kind(x, y, w.gen_tile(x, y)) == "cave_entrance":
                            hit = (x, y)
                if hit:
                    break
            ex, ey = hit
            state["ent"] = hit
            gg.player.x, gg.player.y = (ex + 0.5) * 32, (ey - 1.5) * 32
            w.ensure_chunks(gg.player.x, gg.player.y, 2, 3, budget=99)
            gg.time = 0.45
            gg.player.dir = "up"
            log("entrance", hit, w.biome_at(*hit))
        yield ("30_cave_entrance", to_entrance, 2.0)

        def go_down(d):
            gg = g()
            gg.play_time += 5
            tx, ty = int(gg.player.x // 32), int(gg.player.y // 32)
            if d == 1:
                tx, ty = state["ent"]
            gg.change_depth(d, tx, ty)
            if gg.inventory.count("torch") == 0:
                gg.inventory.add("torch", 1)
            gg.hotbar_index = [i for i, s_ in enumerate(gg.inventory.slots) if s_ and s_[0] == "torch"][0] \
                if any(s_ and s_[0] == "torch" for s_ in gg.inventory.slots[:6]) else gg.hotbar_index
            gg.animals.animals = []
            for _ in range(30):
                gg.animals.spawn_random(False, min_dist=100)
                gg.animals.spawn_random(True, min_dist=40)
            log("depth", d, gg.biome)
        yield ("31_layer1", lambda: go_down(1), 2.5)
        yield ("32_layer2", lambda: go_down(2), 2.5)
        yield ("33_layer3", lambda: go_down(3), 2.5)

        def special_region(bid):
            gg = g()
            L = gg.get_layer(5)
            for r in range(0, 3000, 30):
                for k in range(16):
                    x = int(math.cos(k / 16 * 6.283) * r)
                    y = int(math.sin(k / 16 * 6.283) * r)
                    if L.biome_at(x, y) == bid and L.biome_at(x + 12, y) == bid and L.biome_at(x - 12, y) == bid:
                        gg.play_time += 5
                        if gg.depth != 5:
                            gg.change_depth(5, x, y)
                        else:
                            gg.player.x, gg.player.y = (x + 0.5) * 32, (y + 0.5) * 32
                            L.ensure_chunks(gg.player.x, gg.player.y, 2, 3, budget=99)
                            L.carve_landing(x, y, 2)
                        gg.animals.animals = []
                        for _ in range(30):
                            gg.animals.spawn_random(False, min_dist=100)
                            gg.animals.spawn_random(True, min_dist=40)
                        log("special", bid, x, y)
                        return
        yield ("34_crystal_caverns", lambda: special_region("crystal_caverns"), 2.5)
        yield ("35_frozen_caverns", lambda: special_region("frozen_caverns"), 2.5)

        def rails():
            gg = g()
            gg.play_time += 5
            gg.change_depth(2, int(gg.player.x // 32), int(gg.player.y // 32))
            w = gg.world
            tx, ty = int(gg.player.x // 32), int(gg.player.y // 32)
            from game.biomes import CAVE_FLOOR
            for y in range(ty - 3, ty + 4):
                for x in range(tx - 6, tx + 7):
                    o = w.obj_at(x, y)
                    if o and o["kind"] not in ("cave_up",):
                        w.remove_object(o)
                    w.set_tile(x, y, CAVE_FLOOR)
            for x in range(tx - 5, tx + 5):
                w.place("rail", x, ty - 2)
            for y in range(ty - 2, ty + 3):
                w.place("rail", tx + 5, y)
            w.place("rail_stop", tx + 5, ty + 2)
            cart = w.place("minecart", tx - 5, ty - 2)
            for k, dx in enumerate((-3, -1, 1, 3)):
                ore = ("gold_ore", "ruby", "silver_ore", "emerald")[k]
                o = w._new_obj("g:%d:%d" % (tx + dx, ty + 1), "ore_" + ore, tx + dx, ty + 1)
                w.objects[o["id"]] = o
                w.tile_obj[(tx + dx, ty + 1)] = o["id"]
            gg.start_ride(cart)
            gg._update_ride(0.05, 1.0, 0.0)
        yield ("36_minecart", rails, 1.2)
        yield ("37_map_underground", lambda: gs.open_panel(main.MapPanel(gs)), 1.5)
        yield (None, close, 0.5)
        yield ("15_death", lambda: setattr(g().player, "health", -5), 2.0)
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
