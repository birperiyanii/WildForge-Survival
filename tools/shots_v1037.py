"""v1.0.0.3.7 ekran görüntüleri: yerleşim, ticaret, lonca pencereleri, yerleşim yapıları, taş/tuğla parçalar, uyku.
Kullanım: xvfb-run -s "-screen 0 1560x720x24" python tools/shots_v1037.py  → shots_v1037/"""
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
os.environ.setdefault("WF_SHOT_OUT", os.path.join(ROOT, "shots_v1037"))

import autoshot  # noqa: E402
from kivy.core.window import Window  # noqa: E402
from kivy.uix.modalview import ModalView  # noqa: E402

autoshot.OUT = os.environ["WF_SHOT_OUT"]
os.makedirs(autoshot.OUT, exist_ok=True)
main = autoshot.main
log = autoshot.log


def build_town(g):
    """Test için kendi yerleşimini kurar, yapılar ve rota ekler. (yerleşim kimliği)"""
    from game.villages import villages_near_tile
    p = g.player
    x0, y0 = p.x, p.y
    v = villages_near_tile(g.world, int(p.x // 32), int(p.y // 32), 1)[0]
    p.x, p.y = (v["cx"] + 0.5) * 32, (v["cy"] - 3.5) * 32
    g.world.ensure_chunks(p.x, p.y, 2, 3, budget=99)
    for _ in range(30):
        g.update(0.1)
    for it, n in {"settlement_banner": 2, "coin": 400, "wood": 400, "stone": 300, "rope": 30, "cloth": 20,
                  "iron_ingot": 20, "clay": 30, "torch": 10, "flower": 10, "arrow": 30, "spear": 1}.items():
        try:
            g.inventory.add(it, n)
        except Exception:
            pass
    sid = None
    for ox, oy in [(90, 0), (0, 90), (-90, 0), (0, -90), (90, 90), (-90, -90), (130, 0), (0, 130)]:
        p.x, p.y = x0 + ox * 32, y0 + oy * 32
        g.world.ensure_chunks(p.x, p.y, 2, 3, budget=99)
        ok, sid = g.found_settlement("Yeniköy")
        if ok:
            break
    rec = g.settlement(sid)
    for bt in ["small_house", "medium_house", "depot", "carpentry", "bakery", "well", "market", "blacksmith",
               "small_house", "defense_tower" if False else "watch_post", "garden", "family_house"]:
        g.settle_place_start(sid, bt)
        done = False
        for d in (5, 7, 9):
            for ang in range(0, 360, 25):
                p.x = (rec["cx"] + 0.5 + math.cos(math.radians(ang)) * d) * 32
                p.y = (rec["cy"] + 0.5 + math.sin(math.radians(ang)) * d) * 32
                prev = g.settle_place_preview()
                if prev and prev[1]:
                    g.settle_place_confirm()
                    done = True
                    break
            if done:
                break
        g.s_place = None
    rec["store"].update({"wood": 80, "stone": 60, "wheat": 40, "bread": 10})
    for _d in range(6):
        g.day += 1
        g._settle_catch_up(rec)
    vil = [r for r in g.settlements() if r["kind"] == "village"]
    if vil:
        ok, rid = g.route_create(sid, vil[0]["id"], goods={"wood": 20, "wheat": 10})
        g._trade_second()
        r = g.trade["routes"].get(rid) if ok else None
        if r and r.get("prog"):
            r["prog"]["t"] = r["prog"]["total"] * 0.08
    for _ in range(25):
        g.guild_xp_event("crafted", 1)
        g.guild_xp_event("smelt", 1)
    g.guild_join("smiths")
    best = None
    for dy in range(-6, 7):
        for dx in range(-6, 7):
            tx, ty = rec["cx"] + dx, rec["cy"] + dy
            LW = __import__("game.biomes", fromlist=["LAND_WALK"]).LAND_WALK
            if not g.world.tile_blocked(tx, ty) and g.world.obj_at(tx, ty) is None and \
                    all(g.world.tile_at(tx + a, ty + b) in LW for a in (-2, -1, 0, 1, 2) for b in (-1, 0, 1)):
                d = abs(dx) + abs(dy - 2)
                if best is None or d < best[0]:
                    best = (d, tx, ty)
    p.x, p.y = (best[1] + 0.5) * 32, (best[2] + 0.5) * 32
    p.facing = (0, 1)
    return sid


class V1037Shots(autoshot.ShotApp):
    def scenario(self):
        gs = self.game_screen
        st = {}

        def close_all():
            for w in list(Window.children):
                if isinstance(w, ModalView):
                    w.dismiss()
            if gs.panel is not None:
                gs.panel.dismiss()

        def new_world():
            g = main.Game(seed=12345, name="Yerleşim Testi")
            gs.start(g, None)
            self.sm.current = "game"
            st["g"] = g
            st["sid"] = build_town(g)
            log("settlement", st["sid"], g.settlement(st["sid"])["tier"], len(g.settlement(st["sid"])["buildings"]))
            p = g.player
            log("player tile", int(p.x // 32), int(p.y // 32), g.world.tile_at(int(p.x // 32), int(p.y // 32)),
                "center", g.settlement(st["sid"])["cx"], g.settlement(st["sid"])["cy"])

        def comm(tab):
            def f():
                close_all()
                from ui.v1037 import CommunityPanel
                gs.open_panel(CommunityPanel(gs, tab=tab))
            return f

        def sett(tab):
            def f():
                close_all()
                from ui.v1037 import SettlementPanel
                gs.open_panel(SettlementPanel(gs, st["sid"], tab=tab))
            return f

        def place():
            close_all()
            g = st["g"]
            g.settle_place_start(st["sid"], "medium_house")
            rec = g.settlement(st["sid"])
            p = g.player
            st["back"] = (p.x, p.y)
            for d in (6, 8, 10):
                for ang in range(0, 360, 20):
                    p.x = (rec["cx"] + 0.5 + math.cos(math.radians(ang)) * d) * 32
                    p.y = (rec["cy"] + 0.5 + math.sin(math.radians(ang)) * d) * 32
                    prev = g.settle_place_preview()
                    if prev and prev[1]:
                        return

        def found():
            close_all()
            from ui.v1037 import FoundPanel
            gs.open_panel(FoundPanel(gs))

        def walls():
            close_all()
            g = st["g"]
            g.s_place = None
            p = g.player
            LW = __import__("game.biomes", fromlist=["LAND_WALK"]).LAND_WALK
            rec = g.settlement(st["sid"])
            spot = None
            for d in range(14, 40, 2):
                for ang in range(0, 360, 30):
                    bx = int(rec["cx"] + math.cos(math.radians(ang)) * d)
                    by = int(rec["cy"] + math.sin(math.radians(ang)) * d)
                    g.world.ensure_chunks(bx * 32, by * 32, 1, 1, budget=20)
                    if all(g.world.tile_at(bx + a, by + b) in LW for a in range(-7, 5) for b in range(-2, 8)):
                        spot = (bx, by)
                        break
                if spot:
                    break
            if spot:
                p.x, p.y = (spot[0] + 0.5) * 32, (spot[1] + 0.5) * 32
                for a in range(-7, 5):
                    for b in range(-2, 8):
                        o = g.world.obj_at(spot[0] + a, spot[1] + b)
                        if o is not None:
                            g.world.remove_object(o)
            log("walls spot", spot)
            tx, ty = int(p.x // 32) + 1, int(p.y // 32) + 5
            for i, mat in enumerate(("stone", "brick", "pine_wood")):
                for k in range(3):
                    o = g.world.place("wood_wall", tx + k, ty - i * 2, 0, side="s")
                    o["data"]["wood"] = mat
                    f = g.world.place("wood_floor", tx + k, ty - i * 2 - 1)
                    f["data"]["wood"] = mat
            for k in range(6):
                g.world.place("road_stone", tx - 6 + k, ty)

        def sleep():
            close_all()
            g = st["g"]
            g.time = 0.9
            p = g.player
            bed = g.world.place("bed", int(p.x // 32) + 1, int(p.y // 32))
            g.shelter = {"sheltered": True}
            g.sleep(bed)

        yield (None, lambda: None, 1.0)
        yield ("01_yerlesim_dunya", new_world, 3.0)
        yield (None, lambda: log("after", int(st["g"].player.x // 32), int(st["g"].player.y // 32)), 0.1)
        yield ("02_yerlestirme_onizleme", place, 1.5)
        def unplace():
            g = st["g"]
            g.s_place = None
            g.player.x, g.player.y = st["back"]
        yield (None, unplace, 0.3)
        for i, t in enumerate(("info", "map", "build", "blds", "people", "store", "reqs", "log", "perm")):
            yield ("03_yerlesim_%d_%s" % (i, t), sett(t), 1.0)
        for i, t in enumerate(("settle", "net", "market", "contracts", "merchants", "profs", "tree", "guilds",
                               "train")):
            yield ("04_topluluk_%d_%s" % (i, t), comm(t), 1.0)
        yield ("05_yerlesim_kur", found, 1.0)
        yield ("06_pause", lambda: (close_all(), gs.open_panel(main.PauseMenu(gs))), 1.0)
        yield (None, close_all, 0.6)
        yield (None, walls, 0.6)
        yield ("07_tas_tugla_yol", lambda: None, 1.5)
        yield ("08_uyku", sleep, 3.0)

        def eco(biome, animals, flora):
            def f():
                close_all()
                g = st["g"]
                g.sleeping = None
                g.time = 0.4
                from game.entities import Animal
                w = g.world
                spot = None
                for R in range(0, 4000, 40):
                    for ang in range(0, 360, 15):
                        tx = int(math.cos(math.radians(ang)) * R)
                        ty = int(math.sin(math.radians(ang)) * R)
                        if w.biome_at(tx, ty) == biome and w.biome_at(tx + 8, ty) == biome and \
                                w.biome_at(tx - 8, ty) == biome:
                            spot = (tx, ty)
                            break
                    if spot:
                        break
                log("eco", biome, spot)
                if not spot:
                    return
                p = g.player
                p.x, p.y = (spot[0] + 0.5) * 32, (spot[1] + 0.5) * 32
                w.ensure_chunks(p.x, p.y, 2, 2, budget=99)
                LW = __import__("game.biomes", fromlist=["LAND_WALK"]).LAND_WALK
                for i, kind in enumerate(flora):         # yeni bitki/yapılar görünsün diye yakına
                    ox, oy = (-6 + i * 4, 3 + (i % 2))
                    tx, ty = spot[0] + ox, spot[1] + oy
                    o = w.obj_at(tx, ty)
                    if o is not None:
                        w.remove_object(o)
                    if w.tile_at(tx, ty) in LW:
                        w.place(kind, tx, ty)
                g.animals.animals = [a for a in g.animals.animals if math.hypot(a.x - p.x, a.y - p.y) > 900]
                for i, kind in enumerate(animals):
                    a = Animal(kind, p.x + (-260 + i * 110), p.y - 120 + (i % 2) * 70, g.rng)
                    a.vx = a.vy = 0
                    g.animals.animals.append(a)
            return f
        yield (None, close_all, 0.3)
        yield ("09_savan", eco("savanna", ["lion", "zebra", "giraffe", "elephant", "zebra", "lion"],
                               ["acacia", "baobab", "termite_mound", "acacia"]), 2.0)
        yield ("10_tundra", eco("tundra", ["reindeer", "reindeer", "polar_bear", "arctic_fox"],
                                ["inuksuk", "winter_bush"]), 2.0)
        yield ("11_tayga", eco("snowy_forest", ["moose", "lynx", "reindeer"], ["pine_snow"]), 2.0)
        yield ("12_kiyi", eco("coral_shores", ["beach_crab", "sea_turtle", "seagull", "beach_crab"],
                              ["shell_pile", "coral", "palm"]), 2.0)
        yield ("13_col", eco("desert", ["camel", "lizard"], ["saguaro", "adobe_ruin", "sandstone_arch"]), 2.0)
        yield (None, close_all, 0.3)


if __name__ == "__main__":
    V1037Shots().run()
