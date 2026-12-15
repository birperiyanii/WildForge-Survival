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

        def modal_close():
            from kivy.uix.modalview import ModalView
            for w in list(Window.children):
                if isinstance(w, ModalView):
                    w.dismiss()

        def settings(tab):
            def f():
                self.open_settings(self.sm.current_screen)
                from kivy.uix.modalview import ModalView
                for w in list(Window.children):
                    if isinstance(w, ModalView) and hasattr(w, "show"):
                        w.show(tab)
            return f
        yield ("01_menu", lambda: None, 1.5)
        yield ("01b_new_world", lambda: (self.goto("enter"), self.enter.set_tab("new")), 1.0)
        yield ("01c_saved_worlds", lambda: self.enter.set_tab("saved"), 1.0)
        yield ("01d_about", lambda: self.goto("about"), 1.0)
        yield (None, lambda: self.goto("menu"), 0.4)
        yield ("01e_settings_video", settings("video"), 1.0)
        yield (None, modal_close, 0.4)
        yield ("01f_loading", lambda: self.loading.run(iter([(0.45, "Dünya oluşturuluyor…")] * 400),
                                                        lambda g: None), 0.8)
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
        yield ("13_settings", settings("controls"), 1.2)
        yield (None, modal_close, 0.5)
        yield ("13b_layout_editor", lambda: (gs.edit_layout(), setattr(gs.edit, "sel", "act"), gs.edit._sync()), 1.0)
        yield (None, lambda: gs.edit._done(False), 0.5)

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
        # ---------------- v0.3.0 üretim, ekipman, savaş, boss
        def forge_setup():
            gg = g()
            if gg.depth:
                gg.ride = None
                gg.world, gg.depth = gg.surface, 0
            w = gg.world
            sx, sy = w.spawn_tile
            gg.player.x, gg.player.y = (sx + 0.5) * 32, (sy + 0.5) * 32
            w.ensure_chunks(gg.player.x, gg.player.y, 2, 3, budget=99)
            gg.time = 0.45
            gg.animals.animals = []
            from game.biomes import GRASS
            for y in range(sy - 4, sy + 5):
                for x in range(sx - 6, sx + 7):
                    o = w.obj_at(x, y)
                    if o:
                        w.remove_object(o)
                    w.set_tile(x, y, GRASS)
            for k, (dx, dy) in zip(("anvil", "furnace", "weapon_bench", "armor_bench", "alchemy", "jewelry"),
                                   ((-2, 2), (0, 2), (2, 2), (-4, 2), (4, 2), (-2, -2))):
                w.place(k, sx + dx, sy + dy)
            from game.equipment import new_meta
            for it, r in (("steel_chest", 2), ("steel_helmet", 1), ("steel_shield", 0), ("crystal_sword", 3)):
                gg.inventory.add(it, 1, meta=new_meta(it, rarity=r))
            for it in ("steel_chest", "steel_helmet", "steel_shield"):
                gg.equip([i for i, s_ in enumerate(gg.inventory.slots) if s_ and s_[0] == it][0])
            idx = [i for i, s_ in enumerate(gg.inventory.slots) if s_ and s_[0] == "crystal_sword"][0]
            gg.inventory.swap(idx, 0)
            gg.hotbar_index = 0
            for k, n in (("iron_ore", 6), ("coal", 8), ("copper_ore", 4), ("tin_ore", 2), ("steel_ingot", 6),
                         ("ruby", 1), ("gold_alloy", 1), ("berry", 4), ("flower", 3), ("wooden_bowl", 2)):
                gg.inventory.add(k, n)
            gg.player.dir = "up"
        yield ("40_stations", forge_setup, 1.5)
        yield ("41_anvil_panel", lambda: gs.open_panel(main.CraftPanel(gs, station="furnace")), 1.2)
        yield (None, close, 0.5)
        yield ("42_forge_panel", lambda: gs.open_panel(main.ForgePanel(gs, "anvil")), 1.2)
        yield (None, close, 0.5)
        yield ("43_equipment", lambda: gs.open_panel(main.InventoryPanel(gs)), 1.2)
        yield (None, close, 0.5)

        def fight():
            gg = g()
            from game.entities import Animal
            p = gg.player
            gg.animals.animals = [Animal("wolf", p.x + 60, p.y + 10, gg.rng), Animal("bear", p.x - 70, p.y, gg.rng)]
            gg.player.health = 1e6
            gg.player.max_health = 1e6
            p.dir, p.facing = "right", (1, 0)
            p.action_cd = 0
            gg.interact()
        yield ("44_combat", fight, 0.6)

        def boss(bid, layer=0):
            gg = g()
            from game.bosses import BOSSES
            p = gg.player
            gg.animals.animals = []
            sh = gg.world.place(BOSSES[bid]["shrine"], int(p.x // 32), int(p.y // 32) + 4)
            for k, n in BOSSES[bid]["summon"].items():
                gg.inventory.add(k, n)
            gg.play_time += 5
            gg.try_summon(sh)
            b = gg.bosses[-1]
            b.x, b.y = p.x + 90, p.y + 60
            gg.player.health = 1e6
            gg.player.max_health = 1e6
        yield ("45_boss_golem", lambda: boss("stone_golem"), 2.6)
        def kill_bosses():
            gg = g()
            for b in gg.bosses:
                b.alive = False
            gg.bosses = []
        yield (None, kill_bosses, 0.3)
        yield ("46_boss_wyrm", lambda: boss("ember_wyrm"), 2.2)
        yield (None, kill_bosses, 0.3)
        yield ("47_boss_spider", lambda: boss("spider_queen"), 2.4)
        def restore():
            kill_bosses()
            g().player.max_health = 100
            g().player.health = 100
        yield (None, restore, 0.3)

        # ---------------------------------------------------------------- çok oyunculu (Beta)
        mpst = {}

        def mp_menu(sec):
            def f():
                self.mp_store.data["name"] = "Kaan"
                self.goto("mp")
                self.mp.show(sec)
            return f

        def mp_lobby():
            from game.net.session import HostSession, ClientSession
            gg = main.Game(seed=777, mode="infinite", name="Ortak Dünya")
            hs = HostSession(gg, "Kaan", accept="ask", lobby=True)
            hs.open_lan(port=0)
            cl = ClientSession("Ayşe", "tok")
            cl.connect_ip("127.0.0.1", hs.server.port)
            mpst.update(g=gg, hs=hs, cl=cl)
            self.mp.lobby_session = hs
            self.lobby_game = (gg, None)
            self.mp.show("lobby")

            def pump(dt):
                cl.poll(dt)
            mpst["ev"] = Clock.schedule_interval(pump, 0.05)
        def mp_start():
            hs, cl = mpst["hs"], mpst["cl"]
            if hs.requests:
                hs.answer_request(0, True)
            cl.set_ready(True)
            hs.set_ready(True)
        def mp_go():
            hs = mpst["hs"]
            hs.poll(0.05)
            self.mp._host_start()
            gg = mpst["g"]
            gg.player.health = 100
        def mp_client_view():
            cl = mpst["cl"]
            mpst["ev"].cancel()
            cg = cl.game or (cl.build_game() if cl.pending_start else None)
            if cg is None:
                log("MP: istemci oyunu kurulamadı", cl.status)
                return
            gs.session.say("Hoş geldin Ayşe!")
            gs2 = gs
            mpst["hostgame"] = gs2.game
            mpst["hostsess"] = gs2.session

            def host_tick(dt):
                mpst["hostgame"].update(dt)
                mpst["hostsess"].poll(dt)
            mpst["ev2"] = Clock.schedule_interval(host_tick, 1 / 30.0)
            gs2.session = cl
            gs2.game = cg
            gs2.view.set_game(cg)
            gs2._inv_version = -1
        def mp_pump_client():
            cl = mpst["cl"]
            if cl.pending_start is not None and cl.game is None:
                cl.build_game()
        yield ("50_mp_host", mp_menu("host"), 1.0)
        yield ("51_mp_lan_scan", mp_menu("lan"), 1.2)
        yield ("52_mp_internet", mp_menu("net"), 0.8)
        yield ("53_mp_bluetooth", mp_menu("bt"), 0.8)
        yield ("54_mp_lobby_request", mp_lobby, 1.5)
        yield ("55_mp_lobby_ready", mp_start, 1.5)
        yield ("56_mp_ingame_host", mp_go, 2.5)
        yield (None, mp_pump_client, 1.0)
        yield ("57_mp_chat", lambda: gs.open_chat(), 1.0)
        yield (None, close, 0.5)
        yield ("58_mp_guest_view", mp_client_view, 2.5)
        yield ("59_mp_guest_walk", lambda: setattr(gs.joy, "vec", (0.7, 0.4)), 1.5)
        def mp_end():
            gs.joy.vec = (0, 0)
            if mpst.get("ev2"):
                mpst["ev2"].cancel()
            try:
                mpst["cl"].close()
                mpst["hostsess"].close()
            except Exception:
                pass
            gs.session = None
            gs.game = state["g"]
            gs.view.set_game(state["g"])
            self.sm.current = "game"
        yield (None, mp_end, 0.5)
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
