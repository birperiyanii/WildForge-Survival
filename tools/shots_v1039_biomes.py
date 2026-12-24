"""1.0.0.3.9 saldırgansız biyomların oyun içi görünüşü (Mantar Ormanı, Şelale Vadisi, Mantar Mağaraları).
Kullanım: xvfb-run -s "-screen 0 1280x720x24" python tools/shots_v1039_biomes.py   (WF_PACK=klasik ile Klasik)
Görüntüler shots_v1039/ klasörüne.
WF_HEIGHT=1: 1.0.0.3.9 yükseklik çizimi (doğal tepe, çukur, kuyu, duvar, su dolu çukur; yukseklik-oyun-<paket>.png).
  WF_HX/WF_HY ile yer verilir (yoksa uygun doğal tepe aranır); WF_HCHK=1 değişikliğin hemen göründüğünü de çeker."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
os.environ.setdefault("WF_SHOT_OUT", os.path.join(ROOT, "shots_v1039"))
import shots_v1038 as S  # noqa: E402

main = S.main


class Shots(S.V1038Shots):
    def scenario(self):
        gs = self.game_screen
        st = {}
        pk = os.environ.get("WF_PACK") or "yenitarz"

        def new_world():
            g = main.Game(seed=12345, name="Biyom", mode=("survival" if os.environ.get("WF_BREATH") or os.environ.get("WF_BTN") else "creative"))
            gs.start(g, None)
            self.sm.current = "game"
            st["g"] = g

        def to_biome(bid):
            def f():
                g = st["g"]
                if g.depth:
                    g.change_depth(0, int(g.player.x // 32), int(g.player.y // 32))
                w = g.surface
                hit = w.find_biome_spawn(bid, limit=6000)
                if hit:
                    g.player.x, g.player.y = (hit[0] + 0.5) * 32, (hit[1] + 0.5) * 32
                    w.ensure_chunks(g.player.x, g.player.y, 3, 5, budget=999)
                g.messages.clear()
                g.tutorial.step = 99
                g.time = 0.45
            return f

        def to_mush_caves():
            g = st["g"]
            lay = g.get_layer(3)
            p = g.player
            sx, sy = int(p.x // 32), int(p.y // 32)
            for r in range(0, 1600, 16):
                found = None
                for dx in range(-r, r + 1, 16):
                    for dy in (-r, r):
                        for a, b in ((dx, dy), (dy, dx)):
                            if lay.biome_at(sx + a, sy + b) == "mushroom_caverns":
                                found = (sx + a, sy + b)
                                break
                        if found:
                            break
                    if found:
                        break
                if found:
                    g.change_depth(3, found[0], found[1])
                    break
            g.time = 0.45
            g.messages.clear()
        yield (None, new_world, 3.0)
        if os.environ.get("WF_HEIGHT"):
            # 1.0.0.3.9 yükseklik çizimi: doğal tepe, kürekle kazılmış çukur, kazmayla taşa inen kuyu, toprakla
            # yükseltilmiş duvar ve suyla dolmuş çukur oyuncunun yanında (onaylı örnek: yukseklik-ornek.png)
            def height_scene():
                g = st["g"]
                w = g.world
                t = g.terrain()
                from game.biomes import BLOCKING, GRASS, MEADOW, FOREST, DIRT_FLOOR
                from game.liquids import LIQUID_TILES
                green = (GRASS, MEADOW, FOREST)
                # oyuncuya göre yerler (karo): örnekteki 1-5; doğal tepe kuzeyde (ön yüzü ve gölgesi görünsün)
                PIT = [(i, j) for i in range(-7, -4) for j in range(-4, -1)]
                WELL = [(i, j) for i in range(-3, 1) for j in range(-5, -1)]
                WALL = [(i, -1) for i in range(2, 7)]
                POOL = [(i, j) for i in range(3, 6) for j in range(-4, -2)]
                flat_need = set(PIT + WELL + WALL + POOL + [(0, 0), (0, -1), (1, 0)])

                def score(cx, cy):
                    """Kazı yerleri düz (0) çimenlik, kuzeyde ekranda görünen doğal +1/+2 tepe; su, duvar, köy yok."""
                    if t.h(cx, cy + 5) < 1:
                        return -1
                    for (i, j) in flat_need:
                        if t.h(cx + i, cy + j) != 0:
                            return -1
                    one = two = gr = 0
                    for j in range(-6, 8):
                        for i in range(-13, 12):
                            x, y = cx + i, cy + j
                            tt = w.tile_at(x, y)
                            if tt in BLOCKING or tt in LIQUID_TILES or t._village_factor(x, y) < 1.0:
                                return -1
                            h = t.h(x, y)
                            if h < 0 or h > 3:
                                return -1
                            gr += tt in green
                            if -9 <= i <= 7 and 2 <= j <= 7:
                                one += h == 1
                                two += h >= 2
                    if one < 15 or two < 8 or gr < 200:
                        return -1
                    return gr + 2 * two
                if os.environ.get("WF_HX"):
                    px, py = int(os.environ["WF_HX"]), int(os.environ["WF_HY"])
                else:
                    sx, sy = int(g.player.x // 32), int(g.player.y // 32)
                    best = (-1, sx, sy)
                    for cy in range(sy - 400, sy + 400, 3):
                        for cx in range(sx - 400, sx + 400, 3):
                            sc = score(cx, cy)
                            if sc > best[0]:
                                best = (sc, cx, cy)
                    px, py = best[1], best[2]
                g.player.x, g.player.y = (px + 0.5) * 32, (py + 0.5) * 32
                w.ensure_chunks(g.player.x, g.player.y, 3, 5, budget=999)
                for i in range(-15, 15):
                    for j in range(-9, 10):
                        o = w.obj_at(px + i, py + j)
                        if o:
                            w.remove_object(o)
                gs.view.set_options(fov=1.25, brightness=1.0, quality=gs.view.quality)   # 3 ekran pikseli/sanat pikseli
                g.rules["creative"] = False
                for nm_ in ("_collapse_tick", "_water_tick"):       # çekim için: çökme/su akışı beklenmesin
                    setattr(g, nm_, lambda *a: None)
                from game.items import ITEMS
                g.inventory.add("iron_pickaxe" if "iron_pickaxe" in ITEMS else "stone_pickaxe", 1)

                def dig(x, y, lvl):                         # oyundaki kazı (kürek, taş katmanda kazma)
                    for _ in range(60):
                        if t.h(x, y) <= lvl:
                            return
                        g.player.action_cd = 0
                        g._dig(x, y, "shovel" if t.h(x, y) > -2 else "pickaxe")
                    while t.h(x, y) > lvl:                  # sıkışık damar vb.: kalan seviye doğrudan
                        t.set_h(x, y, t.h(x, y) - 1)
                        g._set_surface_tile(x, y, t.h(x, y))

                def raise_(x, y, lvl):                      # oyundaki yükseltme (elde Toprak)
                    for _ in range(10):
                        if t.h(x, y) >= lvl:
                            return
                        g.inventory.add("dirt", 2)
                        g.hotbar_index = next(i for i, s in enumerate(g.inventory.slots) if s and s[0] == "dirt")
                        g.player.action_cd = 0
                        g._raise(x, y, "dirt")
                    while t.h(x, y) < lvl:                  # zeminde döşeme vb. varsa doğrudan
                        t.set_h(x, y, t.h(x, y) + 1)
                        w.set_tile(x, y, DIRT_FLOOR)
                for (i, j) in PIT:                          # kürekle kazılmış çukur: -1 halka, -2 orta
                    dig(px + i, py + j, -2 if (i, j) == (-6, -3) else -1)
                for (i, j) in WELL:                         # kazmayla taşa inen kuyu: -2 halka, -4 orta
                    dig(px + i, py + j, -4 if i in (-2, -1) and j in (-4, -3) else -2)
                for (i, j) in WALL:                         # toprakla yükseltilmiş duvar (+2)
                    raise_(px + i, py + j, 2)
                for (i, j) in POOL:                         # yağmur suyuyla dolmuş çukur
                    dig(px + i, py + j, -2 if (i, j) == (4, -3) else -1)
                for (i, j) in POOL:
                    g._water_set(px + i, py + j, 0.8)
                for i, s in enumerate(g.inventory.slots):
                    if s and s[0] in ("dirt", "clay", "gravel", "stone", "iron_pickaxe", "stone_pickaxe", "coal"):
                        g.inventory.slots[i] = None
                if os.environ.get("WF_HDEBUG"):
                    for y in range(py + 7, py - 8, -1):
                        print("HG %4d " % y + "".join("%3d" % t.h(x, y) for x in range(px - 13, px + 12)))
                    print("HG at", px, py, w.biome_at(px, py))
                g.rules["creative"] = True
                g.player.dir = "down"
                g.messages.clear()
                g.tutorial.step = 99
                g.time = 0.45
            def quiet():
                g = st["g"]
                g.messages.clear()
                g.tutorial.step = 99
            yield (None, height_scene, 4.0)
            yield (None, quiet, 5.0)                        # yeni bölge bildirimleri geçsin
            yield ("yukseklik-oyun-%s" % pk, quiet, 1.0)
            if os.environ.get("WF_HCHK"):                  # değişiklik hemen görünür mü: oyuncunun yanına 2 kat
                def later():
                    g = st["g"]
                    t = g.terrain()
                    x, y = int(g.player.x // 32), int(g.player.y // 32)
                    for i in (1, 2):
                        t.set_h(x + i, y + 1, 2)
                    g.messages.clear()
                yield ("yukseklik-oyun-%s-sonra" % pk, later, 1.0)
            return
        if os.environ.get("WF_BTN"):
            def btn(mode):
                def f():
                    g = st["g"]
                    self.settings["button_mode"] = mode
                    gs.apply_layout(gs.layout)
                    g.tutorial.step = 99
                    g.messages.clear()
                    g.time = 0.45
                return f
            yield ("tus_tek", btn("single"), 2.0)
            yield ("tus_ayri", btn("split"), 2.0)
            self.settings["button_mode"] = "single"
            return
        if os.environ.get("WF_BREATH"):
            def breath(v):
                def f():
                    g = st["g"]
                    g.rules["creative"] = False
                    g.tutorial.step = 99
                    g.messages.clear()
                    g.time = 0.45
                    g.player.breath = v
                    g._breath_tick = lambda *a: None
                return f
            yield ("nefes_yok_" + os.environ["WF_BREATH"], breath(100.0), 2.0)
            yield ("nefes_var_" + os.environ["WF_BREATH"], breath(55.0), 2.0)
            return
        if os.environ.get("WF_CAVE"):
            from game.v1039 import cavebiomes as CB

            def to_cave(bid, d):
                def f():
                    g = st["g"]
                    lay = g.get_layer(d)
                    p = g.player
                    sx, sy = int(p.x // 32), int(p.y // 32)
                    from game.biomes import BLOCKING
                    found, best = None, -1
                    tries = 0

                    from game.biomes import BIOMES as _BI
                    okt = set(_BI[bid]["ground"])
                    from game import biomes as _B
                    if _BI[bid]["v1039"].get("liquid"):
                        okt |= {_B.WATER, _B.DEEP, _B.LAVA, _B.POISON, _B.SHADOW_POOL}

                    def score(x, y):
                        n = 0
                        for yy in range(y - 6, y + 7, 2):
                            for xx in range(x - 11, x + 12, 2):
                                if lay.biome_at(xx, yy) == bid and lay.gen_tile(xx, yy) in okt:
                                    n += 1
                        return n
                    for r in range(0, 2400, 12):
                        for dx in range(-r, r + 1, 12):
                            for dy in (-r, r):
                                for a, b in ((dx, dy), (dy, dx)):
                                    x, y = sx + a, sy + b
                                    if lay.biome_at(x, y) != bid or lay.gen_tile(x, y) not in okt:
                                        continue
                                    tries += 1
                                    sc = score(x, y)
                                    if sc > best:
                                        best, found = sc, (x, y)
                        if best >= 66 or tries > 260:
                            break
                    if found and g.depth != d:
                        g.change_depth(d, found[0], found[1])
                    elif found:
                        p.x, p.y = (found[0] + 0.5) * 32, (found[1] + 0.5) * 32
                        g.world.ensure_chunks(p.x, p.y, 3, 5, budget=999)
                        g.world.carve_landing(found[0], found[1])
                    from game.v1038_kit import KIT_INDEX
                    g.kit.slots[KIT_INDEX["light"]] = ["miner_lantern", 1, 900]
                    g.time = 0.45
                    g.messages.clear()
                    g.tutorial.step = 99
                return f
            for d in sorted(CB.LAYER_BIOMES):
                for bid in CB.LAYER_BIOMES[d]:
                    yield ("kat%d_%s_%s" % (d, bid, pk), to_cave(bid, d), 7.0)
            return
        if os.environ.get("WF_POND"):
            def pond():
                from game.biomes import WATER, GRASS
                g = st["g"]
                w = g.world
                cx, cy = int(g.player.x // 32) + 7, int(g.player.y // 32)
                for y in range(cy - 4, cy + 5):
                    for x in range(cx - 4, cx + 5):
                        o = w.obj_at(x, y)
                        if o:
                            w.remove_object(o)
                        w.set_tile(x, y, WATER)
                g.messages.clear()
                g.tutorial.step = 99
                g.time = 0.45
            yield ("pond_" + os.environ["WF_POND"], pond, 3.0)
            return
        if os.environ.get("WF_LAKE"):
            def to_lake():
                from game.biomes import WATER
                g = st["g"]
                w = g.surface
                sx, sy = w.spawn_tile
                best = None
                for r in range(4, 260, 2):
                    for dx in range(-r, r + 1, 2):
                        for dy in (-r, r):
                            for a, b in ((dx, dy), (dy, dx)):
                                x, y = sx + a, sy + b
                                if w.gen_tile(x, y) == WATER and w.biome_at(x, y) in ("green_forest", "dense_forest"):
                                    n = sum(1 for i in range(-4, 5) for j in range(-4, 5) if w.gen_tile(x + i, y + j) == WATER)
                                    if 12 <= n <= 45:
                                        best = (x, y)
                                        break
                            if best:
                                break
                        if best:
                            break
                    if best:
                        break
                best = (int(os.environ.get("WF_LX", best[0] if best else 0)), int(os.environ.get("WF_LY", best[1] if best else 0)))
                if best:
                    g.player.x, g.player.y = (best[0] + 3.5) * 32, (best[1] + 0.5) * 32
                    w.ensure_chunks(g.player.x, g.player.y, 3, 5, budget=999)
                g.time = 0.45
                g.messages.clear()
                g.tutorial.step = 99
            yield ("lake_%s%s" % (pk, os.environ.get("WF_LAKE")), to_lake, 3.0)
            return
        for bid in ("mushroom_forest", "waterfall_valley"):
            yield ("%s_%s" % (bid, pk), to_biome(bid), 3.0)
        yield ("mushroom_caverns_%s" % pk, to_mush_caves, 3.0)


if __name__ == "__main__":
    Shots().run()
