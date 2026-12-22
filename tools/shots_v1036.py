"""v1.0.0.3.6 ekran görüntüleri: sıvılar (sığ/orta/derin su, nehir akıntısı, lav, zehirli su, bataklık), yeni
biyom bitkileri ve nadir bitkiler, krater ve güvenli yol, vadi/dağ göleti, Magma Tazısı, Teraryum.
Kullanım: xvfb-run -s "-screen 0 1560x720x24" python tools/shots_v1036.py   ->  shots_v1036/"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
os.environ.setdefault("WF_SHOT_OUT", os.path.join(ROOT, "shots_v1036"))

import autoshot  # noqa: E402
from kivy.core.window import Window  # noqa: E402
from kivy.uix.modalview import ModalView  # noqa: E402

autoshot.OUT = os.environ["WF_SHOT_OUT"]
os.makedirs(autoshot.OUT, exist_ok=True)
main = autoshot.main
log = autoshot.log


class V1036Shots(autoshot.ShotApp):
    def scenario(self):
        """WF_ONLY=ad1,ad2 verilirse yalnız o görüntüler (menü ve oyun açılışı her zaman)."""
        only = set(filter(None, os.environ.get("WF_ONLY", "").split(",")))
        for step in self._scenario():
            if not only or step[0] in ("menu", "game", None) or step[0] in only:
                yield step
                if only and step[0] == "game":
                    yield (None, lambda: None, 3.0)          # oyun ekranı otursun

    def _scenario(self):
        from game.config import TILE
        from game.biomes import WATER, DEEP, LAVA, POISON, MARSH, BASALT_PATH, CRATER_RIM
        from game import liquids as L
        gs = self.game_screen
        st = {}

        def close_all():
            for w in list(Window.children):
                if isinstance(w, ModalView):
                    w.dismiss()
            if gs.panel is not None:
                gs.panel.dismiss()

        def new_world():
            g = main.Game(seed=12345, name="v1.0.0.3.6 Testi")
            g.time = 0.45
            gs.start(g, None)
            self.sm.current = "game"
            st["g"] = g

        def heal():
            g = st["g"]
            g.player.health = g.player.max_health
            g.health.stamina = 100.0
            g.health.conditions.clear()
            g.player.invuln = 99.0

        def goto(tx, ty):
            g = st["g"]
            g.player.x, g.player.y = (tx + 0.5) * TILE, (ty + 0.5) * TILE
            g.world.ensure_chunks(g.player.x, g.player.y, 2, 3, budget=99)
            heal()

        def find_tile(pred, cx, cy, r=220):
            w = st["g"].world
            for rr in range(0, r):
                for dx in range(-rr, rr + 1):
                    for dy in ((-rr, rr) if rr else (0,)):
                        for tx, ty in ((cx + dx, cy + dy), (cx + dy, cy + dx)):
                            w.ensure_chunks((tx + .5) * TILE, (ty + .5) * TILE, 1, 3, budget=9)
                            if pred(tx, ty):
                                return tx, ty
            return None

        def at_liquid(lq, depth, biome=None, extra=None):
            def f():
                g = st["g"]
                w = g.world
                c = (0, 0)
                if biome:
                    c = w.find_biome_spawn(biome, limit=6000, step=48) or (0, 0)

                def ok(x, y):
                    if w.tile_at(x, y) not in lq or L.depth_at(w, x, y) != depth:
                        return False
                    return extra is None or extra(w, x, y)
                t = find_tile(ok, c[0], c[1])
                log("liquid", lq, depth, biome, t)
                if t:
                    goto(*t)
                    g.player.moving = True
                    gs.joy.vec = (0.0, 0.0)
                    g.update(0.05, 0.0, 0.0)
            return f

        def in_biome_near(biome, kinds):
            def f():
                g = st["g"]
                w = g.world
                c = w.find_biome_spawn(biome, limit=6000, step=48) or (0, 0)
                t = find_tile(lambda x, y: (w.obj_at(x, y) or {}).get("kind") in kinds, c[0], c[1], 260)
                log("near", biome, kinds, t)
                if t:
                    goto(t[0], t[1] - 2)
            return f

        def crater():
            g = st["g"]
            w = g.world
            c = w.find_biome_spawn("volcanic", limit=8000, step=48) or (0, 0)
            t = find_tile(lambda x, y: w.tile_at(x, y) == CRATER_RIM, c[0], c[1], 400)
            log("crater", t)
            if t:
                goto(t[0] + 3, t[1] - 3)
                from game.entities import Animal
                a = Animal("magma_hound", g.player.x + 90, g.player.y + 20, g.rng)
                g.animals.animals.append(a)

        def terrarium():
            g = st["g"]
            goto(int(g.world.spawn_px[0] // TILE), int(g.world.spawn_px[1] // TILE))
            p = g.player
            tx, ty = int(p.x // TILE), int(p.y // TILE)
            w = g.world
            for i, jar in enumerate(("jar_butterfly", "jar_glowbug", "jar_frog")):
                x, y = tx - 1 + i * 2, ty + 2
                o = w.obj_at(x, y)
                if o:
                    w.remove_object(o)
                o = w.place("terrarium", x, y)
                o["data"]["item"] = jar
            g.inventory.add("bug_net", 1)
            g.inventory.add("ice", 4)
            g.inventory.add("heatstone", 3)
            g.inventory.add("jar_bee", 1)
            g.inventory.add("heatstone_charm", 1)
            for i, s in enumerate(g.inventory.slots):
                if s and s[0] == "bug_net":
                    g.hotbar_index = i

        def clear_area(cx, cy, rx, ry, tile=None):
            from game.biomes import GRASS
            w = st["g"].world
            w.ensure_chunks((cx + .5) * TILE, (cy + .5) * TILE, 2, 3, budget=99)
            for y in range(cy - ry, cy + ry + 1):
                for x in range(cx - rx, cx + rx + 1):
                    o = w.obj_at(x, y)
                    if o:
                        w.remove_object(o)
                    w.set_tile(x, y, tile if tile is not None else GRASS)

        def liquid_lab():
            """Başlangıcın yanında sıvı laboratuvarı: derinleşen göl, lav gölü, zehirli gölcük, bataklık."""
            g = st["g"]
            sx, sy = int(g.player.x // TILE) + 30, int(g.player.y // TILE)
            st["lab"] = (sx, sy)
            clear_area(sx, sy, 16, 6)
            w = g.world
            for y in range(sy - 4, sy + 5):                # göl: kenar sığ, orta orta, çekirdek derin
                for x in range(sx - 13, sx - 4):
                    w.set_tile(x, y, WATER)
            for y in range(sy - 1, sy + 2):
                for x in range(sx - 10, sx - 7):
                    w.set_tile(x, y, DEEP)
            for y in range(sy - 3, sy + 4):                # lav gölü
                for x in range(sx - 2, sx + 5):
                    w.set_tile(x, y, LAVA)
            for y in range(sy - 3, sy + 4):                # zehirli gölcük
                for x in range(sx + 7, sx + 14):
                    w.set_tile(x, y, POISON)

        def lab_at(dx, dy):
            def f():
                sx, sy = st["lab"]
                goto(sx + dx, sy + dy)
                gs.joy.vec = (0.0, 0.0)
                st["g"].player.moving = True
            return f

        def flora_show():
            g = st["g"]
            sx, sy = int(g.player.x // TILE) - 40, int(g.player.y // TILE)
            clear_area(sx, sy, 13, 6)
            kinds = ["vine", "swamp_roots", "lichen", "mountain_shrub", "mountain_grass", "mountain_flower",
                     "small_pine", "desert_flower", "heat_plant", "ash_plant", "volcanic_flower", "autumn_flower",
                     "tropical_flower", "tropical_mushroom", "big_leaf", "swamp_shrub", "giant_oak", "sky_bloom",
                     "golden_leaf_pile", "lotus", "edelweiss", "jungle_orchid", "ember_bloom", "ice_block",
                     "coal_rock", "silver_rock", "desert_mineral", "heatstone_rock"]
            for i, k in enumerate(kinds):
                x = sx - 11 + (i % 10) * 2 + (1 if (i // 10) % 2 else 0)
                y = sy + 3 - (i // 10) * 3
                g.world.place(k, x, y)
            goto(sx - 1, sy - 3)
            from game.entities import Animal
            g.animals.animals.append(Animal("magma_hound", g.player.x + 150, g.player.y - 40, g.rng))

        def crater():
            g = st["g"]
            w = g.world
            c = w.find_biome_spawn("volcanic", limit=8000, step=48) or (0, 0)
            hit = None
            for r in range(0, 260, 2):
                for dx in range(-r, r + 1, 2):
                    for dy in ((-r, r) if r else (0,)):
                        for tx, ty in ((c[0] + dx, c[1] + dy), (c[0] + dy, c[1] + dx)):
                            if w.biome_at(tx, ty) == "volcanic" and w.gen_tile(tx, ty) == CRATER_RIM:
                                hit = (tx, ty)
                                break
                        if hit:
                            break
                    if hit:
                        break
                if hit:
                    break
            log("crater", hit)
            if hit:
                goto(hit[0], hit[1] - 6)

        def stations():
            g = st["g"]
            sx, sy = int(g.player.x // TILE), int(g.player.y // TILE) - 30
            clear_area(sx, sy, 5, 4)
            w = g.world
            w.place("workbench", sx, sy + 1)
            w.place("furnace", sx + 2, sy + 1)
            goto(sx + 1, sy)
            for k, n in (("wood", 60), ("fiber", 40), ("rope", 8), ("sand", 20), ("moss", 6), ("stone", 30),
                         ("copper_ore", 8), ("tin_ore", 8), ("coal", 10), ("iron_ore", 8)):
                g.inventory.add(k, n)
            wb = g.nearest_station_obj("workbench")
            g.station_craft(wb, "v1036_bug_net", 2)
            g.station_craft(wb, "v1036_terrarium", 1)
            fu = g.nearest_station_obj("furnace")
            for r in g.recipes:
                if r["station"] == "furnace" and g.station_status(fu, r["id"]) == "ok":
                    g.station_craft(fu, r["id"], 2)
                    break
            st["wb"] = wb

        def station_panel(sid):
            def f():
                close_all()
                gs.open_panel(main.CraftPanel(gs, station=sid))
            return f

        def terrarium():
            g = st["g"]
            p = g.player
            tx, ty = int(p.x // TILE), int(p.y // TILE)
            w = g.world
            for i, jar in enumerate(("jar_butterfly", "jar_glowbug", "jar_frog")):
                x, y = tx - 2 + i * 2, ty - 3
                o = w.obj_at(x, y)
                if o:
                    w.remove_object(o)
                o = w.place("terrarium", x, y)
                o["data"]["item"] = jar
            g.inventory.add("bug_net", 1)
            g.inventory.add("ice", 4)
            g.inventory.add("heatstone", 3)
            g.inventory.add("jar_bee", 1)
            g.inventory.add("heatstone_charm", 1)

        def gas_cave():
            from game.biomes import GAS_FLOOR, CAVE_FLOOR
            g = st["g"]
            p = g.player
            g.change_depth(1, int(p.x // TILE), int(p.y // TILE))
            w = g.world
            tx, ty = int(g.player.x // TILE), int(g.player.y // TILE)
            t = find_tile(lambda x, y: w.tile_at(x, y) == GAS_FLOOR, tx, ty, 18)
            log("gas", t)
            if t is None:                                   # yakında gaz yoksa küçük bir gaz cebi
                for y in range(ty - 3, ty + 4):
                    for x in range(tx + 2, tx + 9):
                        w.set_tile(x, y, GAS_FLOOR if abs(y - ty) + abs(x - tx - 5) < 5 else CAVE_FLOOR)
                t = (tx + 5, ty)
            goto(t[0] - 3, t[1])

        def surface():
            g = st["g"]
            if getattr(g, "depth", 0):
                p = g.player
                g.change_depth(0, int(p.x // TILE), int(p.y // TILE))
            heal()

        def desert_marsh():
            g = st["g"]
            w = g.world
            c = w.find_biome_spawn("desert", limit=8000, step=48) or (0, 0)
            t = find_tile(lambda x, y: w.biome_at(x, y) == "desert" and w.tile_at(x, y) == MARSH, c[0], c[1], 400)
            log("desert_marsh", t)
            if t:
                goto(t[0] + 2, t[1] + 2)

        def fog_forest():
            g = st["g"]
            w = g.world
            c = w.find_biome_spawn("swamp", limit=8000, step=48)
            log("fog", c)
            if c:
                goto(c[0], c[1])
                gs.view._fx.update({"fog": 1.0})

        def disease_option():
            from ui.panels6 import WorldOptionsPanel
            from game.modes import CUSTOM_DEFAULTS
            close_all()
            pn = WorldOptionsPanel(dict(CUSTOM_DEFAULTS), lambda *a: None, mode="infinite")
            pn.open()
            pn.show_cat("hard")

        def plant_items():
            close_all()
            g = st["g"]
            from game.v1036 import PLANT_PRODUCTS
            for i in range(len(g.inventory.slots)):
                g.inventory.slots[i] = None
            for spec in list(PLANT_PRODUCTS.values())[:22]:
                g.inventory.add(spec[0], spec[3])
            g.inventory._changed()
            gs.open_panel(main.InventoryPanel(gs))


        def pack_items():
            close_all()
            g = st["g"]
            from game import v1036_packs as P
            for i in range(len(g.inventory.slots)):
                g.inventory.slots[i] = None
            for iid in (list(P.PACK_ITEMS) + list(P.VALUABLES))[:len(g.inventory.slots)]:
                g.inventory.add(iid, 1)
            g.inventory._changed()
            gs.open_panel(main.InventoryPanel(gs))

        def pack_items2():
            close_all()
            g = st["g"]
            from game import v1036_packs as P
            ids = list(P.PACK_ITEMS) + list(P.VALUABLES)
            for i in range(len(g.inventory.slots)):
                g.inventory.slots[i] = None
            for iid in ids[len(g.inventory.slots):]:
                g.inventory.add(iid, 1)
            g.inventory._changed()
            gs.open_panel(main.InventoryPanel(gs))

        def armor_swim():
            close_all()
            g = st["g"]
            for i in range(len(g.inventory.slots)):
                g.inventory.slots[i] = None
            for it in ("iron_helmet", "iron_chest", "iron_pants", "iron_boots", "life_heart_brooch", "mana_ring"):
                g.inventory.add(it, 1)
                idx = next(i for i, s in enumerate(g.inventory.slots) if s and s[0] == it)
                g.equip(idx)
            lab_at(-9, 0)()
            g.player.breath = 46.0

        def health_panel():
            close_all()
            gs.open_panel(main.HealthPanel(gs))

        def cheats_option(mode):
            def f():
                from ui.panels6 import WorldOptionsPanel
                from game.modes import CUSTOM_DEFAULTS
                close_all()
                pn = WorldOptionsPanel(dict(CUSTOM_DEFAULTS), lambda *a: None, mode=mode)
                pn.open()
                pn.show_cat("cheats")
            return f

        def fx_show():
            close_all()
            g = st["g"]
            p = g.player
            for i, k in enumerate(("magic", "heal", "splash", "explosion", "fire", "slash", "dust")):
                g.fx(k, p.x - 150 + i * 50, p.y + 40, 1.4)
            g.fx("wings", p.x, p.y + 6, 1.8)

        def portrait():
            close_all()
            g = st["g"]
            from ui.panels4 import DialoguePanel
            npc = next(iter(g.npcs.values()), None)
            if npc is None:
                p = g.player
                try:
                    vid = g._nearest_vid(p.x, p.y)
                    lay = g.lay_of(vid)
                    log("köy", vid, lay["v"].get("name"))
                    if vid not in g.vstates:
                        g._scan_villages()
                    npc = g.creative_spawn_npc("farmer", p.x, p.y)
                except Exception as e:      # köy yoksa portre görüntüsü atlanır
                    log("portre atlandı", repr(e))
            if npc is None:
                return
            gs.open_panel(DialoguePanel(gs, npc))


        def map_view():
            close_all()
            g = st["g"]
            p = g.player
            cx, cy = int(p.x // TILE) >> 4, int(p.y // TILE) >> 4
            for x in range(cx - 30, cx + 31):                 # geniş keşfedilmiş alan (500 parça sınırını aşar)
                for y in range(cy - 22, cy + 23):
                    g.world.explored.add((x, y))
            tx, ty = int(p.x // TILE), int(p.y // TILE)
            for i, (k, lb) in enumerate((("cave_entrance", "Mağara"), ("ore", "Demir"), ("chest", "Sandık"),
                                          ("cave_hole", "Çukur"), ("custom", "Evim"))):
                g.add_marker(lb, k, tx + 30 * (i - 2), ty + 18 * ((i % 3) - 1), layer=0)
            gs.open_panel(main.MapPanel(gs))

        yield ("menu", lambda: None, 1.0)
        yield ("game", new_world, 2.5)
        yield (None, liquid_lab, 0.5)
        def colored_pools():
            """Renkli göletler yan yana: mor, sarı, pembe, siyah."""
            from game.biomes import MANA_POOL, ENERGY_POOL, SATIETY_POOL, SHADOW_POOL
            g = st["g"]
            sx, sy = st["lab"][0], st["lab"][1] + 40
            clear_area(sx, sy, 18, 7)
            for i, t in enumerate((MANA_POOL, ENERGY_POOL, SATIETY_POOL, SHADOW_POOL)):
                cx = sx - 9 + i * 6
                for y in range(sy - 4, sy + 4):
                    for x in range(cx - 4, cx + 4):
                        if (x + 0.5 - cx) ** 2 + ((y + 0.5 - sy) * 1.1) ** 2 < 6.5:
                            g.world.set_tile(x, y, t)
            goto(sx, sy - 3)
            st["pools_at"] = (sx, sy)

        def colored_gases(blind=False):
            def f():
                from game import v1036_fluids as F
                g = st["g"]
                sx, sy = st["lab"][0], st["lab"][1] + 60
                clear_area(sx, sy, 18, 8)
                kinds = ("mana_gas", "thirst_gas", "bleed_gas", "fatigue_gas", "appetite_gas", "shadow_gas")
                zones = []
                for i, k in enumerate(kinds):
                    zx = (sx - 7 + (i % 3) * 7 + 0.5) * TILE
                    zy = (sy + (3 if i < 3 else -3) + 0.5) * TILE
                    zones.append((zx, zy, 2.2 * TILE, k))
                if blind:
                    zones = [(zones[5][0], zones[5][1], 3.2 * TILE, "shadow_gas")]
                F.gas_zones = lambda w, x0, y0, x1, y1, _z=zones: _z
                F.gas_at = lambda w, x, y, _z=zones: next((z[3] for z in _z if ((x - z[0]) ** 2 + (y - z[1]) ** 2) ** 0.5 < z[2] * 0.8), None)
                if blind:
                    goto(int(zones[0][0] // TILE), int(zones[0][1] // TILE))
                else:
                    goto(sx, sy)
            return f
        yield ("colored_pools", colored_pools, 2.0)
        yield ("colored_gases", colored_gases(), 3.0)
        yield ("shadow_gas_inside", colored_gases(True), 2.5)
        yield ("water_shallow", lab_at(-13, 0), 1.2)
        yield ("water_mid", lab_at(-11, 2), 1.2)
        yield ("water_deep", lab_at(-9, 0), 1.2)
        yield ("lava", lab_at(1, 0), 1.2)
        yield ("poison", lab_at(10, 0), 1.2)
        yield ("river_flow", at_liquid((WATER,), 2, None, lambda w, x, y: w.river_flow(x, y) is not None), 1.5)
        yield ("marsh", at_liquid((MARSH,), 1, "swamp"), 1.2)
        yield ("flora_showcase", flora_show, 1.6)
        yield ("crater", crater, 1.6)
        yield ("stations_world", stations, 2.5)
        yield ("station_workbench", station_panel("workbench"), 1.4)
        yield ("station_furnace", station_panel("furnace"), 1.4)
        yield (None, close_all, 0.3)
        yield ("terrarium", terrarium, 1.2)
        yield ("inventory", lambda: gs.open_panel(main.InventoryPanel(gs)), 1.2)
        yield (None, close_all, 0.3)
        yield ("plant_products", plant_items, 1.2)
        yield (None, close_all, 0.3)
        yield ("disease_option", disease_option, 1.2)
        yield (None, close_all, 0.3)
        yield ("desert_marsh", desert_marsh, 1.8)
        yield ("fog_swamp", fog_forest, 3.0)

        def cloudy():
            st["g"].weather_override = "cloudy"
            lab_at(-11, 2)()
        yield ("clouds", cloudy, 4.0)
        yield ("gas_cloud", gas_cave, 7.0)
        yield (None, surface, 0.5)
        yield ("pack_items", pack_items, 1.2)
        yield ("pack_items2", pack_items2, 1.2)
        yield (None, close_all, 0.3)
        yield ("armor_breath", armor_swim, 1.6)
        yield ("health_panel", health_panel, 1.2)
        yield (None, close_all, 0.3)
        yield ("cheats_infinite", cheats_option("infinite"), 1.2)
        yield (None, close_all, 0.3)
        yield ("cheats_creative", cheats_option("creative"), 1.2)
        yield (None, close_all, 0.3)
        yield (None, surface, 0.5)
        yield ("fx_fantasy", fx_show, 0.35)
        yield ("portrait", portrait, 1.2)
        yield ("map", map_view, 4.0)

if __name__ == "__main__":
    V1036Shots().run()
