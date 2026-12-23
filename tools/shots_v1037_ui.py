"""v1.0.0.3.7 arayüz ekran görüntüleri: bütün pencereler seçilen temada (varsayılan Klasik tema, Klasik mod).
Her pencere ayrı dosya (numaralı) + tek birleşik görsel (pencereler.jpg).
Kullanım: xvfb-run -s "-screen 0 1560x720x24" env WF_W=1560 WF_H=720 python tools/shots_v1037_ui.py
Ortam: TH (tema), MD (mod), WF_SHOT_OUT (çıktı klasörü)."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
os.chdir(ROOT)
os.environ.setdefault("WF_SHOT_OUT", os.path.join(ROOT, "shots_v1037", "pencereler"))

import autoshot  # noqa: E402
from kivy.core.window import Window  # noqa: E402
from kivy.uix.modalview import ModalView  # noqa: E402

autoshot.OUT = os.environ["WF_SHOT_OUT"]
os.makedirs(autoshot.OUT, exist_ok=True)
main = autoshot.main
log = autoshot.log
TH = os.environ.get("TH", "klasik")
MD = os.environ.get("MD", "klasik")
NAMES = []


class S(autoshot.ShotApp):
    def scenario(self):
        gs = self.game_screen
        st = {}
        n = [0]

        def shot(title):
            n[0] += 1
            name = "%02d_%s" % (n[0], title)
            NAMES.append((name, title))
            return name

        def close_all():
            for w in list(Window.children):
                if isinstance(w, ModalView):
                    w.dismiss()
            if gs.panel is not None:
                gs.panel.dismiss()

        def setth():
            self.set_setting("ui_theme37", TH)
            self.set_setting("ui_mode37", MD)

        def modal():
            for w in list(Window.children):
                if isinstance(w, ModalView):
                    return w

        yield (None, setth, 1.0)
        # ---------------------------------------------------------------- giriş ekranları
        yield (shot("Ana menü"), lambda: self.goto("menu"), 1.2)
        yield (shot("Yeni Dünya"), lambda: (self.goto("enter"), self.enter.set_tab("new")), 1.2)
        yield (shot("Oynanış Ayarları"), lambda: (self.enter._pick("infinite"), self.enter._options()), 1.0)
        yield (None, close_all, 0.4)
        yield (shot("Özelleştirilmiş Dünya"), lambda: self.enter._custom(), 1.0)
        yield (None, close_all, 0.4)

        def saved():
            g = main.Game(seed=777, name="Örnek Dünya")
            try:
                d = g.to_save()
                d["name"] = "Örnek Dünya"
                self.store.save(self.store.new_id("Örnek Dünya"), d)
            except Exception as e:
                log("save failed", repr(e))
            self.goto("enter")
            self.enter.set_tab("saved")
        yield (shot("Kayıtlı Dünyalar"), saved, 1.2)

        def edit_world():
            from ui.panels6 import WorldEditPanel
            w = self.store.list()[0]
            WorldEditPanel(self, w, lambda *a: None).open()
        yield (shot("Dünyayı Düzenle"), edit_world, 1.0)
        yield (None, close_all, 0.4)

        def backup():
            from ui.records import BackupPanel
            BackupPanel(self, self.store.list()[0]).open()
        yield (shot("Yedekler"), backup, 1.0)
        yield (None, close_all, 0.4)
        yield (None, lambda: self.goto("menu"), 0.6)
        yield (shot("Ayarlar"), lambda: self.open_settings(self.menu if hasattr(self, "menu") else None), 1.2)

        def tab(name):
            def f():
                m = modal()
                if m is not None and hasattr(m, "show_tab"):
                    m.show_tab(name)
                elif m is not None and hasattr(m, "set_tab"):
                    m.set_tab(name)
            return f
        yield (shot("Ayarlar - Görünüm"), tab("look"), 1.0)
        yield (None, close_all, 0.4)
        yield (shot("Modlar"), lambda: self.open_mod_manager(), 1.0)
        yield (None, close_all, 0.4)
        yield (shot("Market"), lambda: self.open_market_menu(), 1.0)
        yield (None, close_all, 0.4)

        def rec(t):
            def f():
                from ui.records import RecordsPanel
                RecordsPanel(self, t).open()
            return f
        yield (shot("İstatistikler"), rec("stats"), 1.0)
        yield (None, close_all, 0.3)
        yield (shot("Başarımlar"), rec("ach"), 1.0)
        yield (None, close_all, 0.3)
        yield (shot("Oyun Hakkında"), lambda: self.goto("about"), 1.0)
        yield (shot("Çok Oyunculu"), lambda: self.goto("mp"), 1.0)

        def profile():
            from ui.panels5 import CharacterPanel, ProfileScreen
            CharacterPanel(ProfileScreen(self)).open()
        yield (shot("Karakter"), profile, 1.2)
        yield (None, close_all, 0.4)

        # ---------------------------------------------------------------- oyun
        def nw():
            g = main.Game(seed=12345, name="Tema")
            gs.start(g, None)
            self.sm.current = "game"
            st["g"] = g
            for it, k in {"wood": 40, "stone": 30, "rope": 6, "iron_ingot": 6, "apple": 5, "health_potion": 2,
                          "steel_sword": 1, "steel_helmet": 1, "bread": 3, "torch": 6, "coin": 200}.items():
                try:
                    g.inventory.add(it, k)
                except Exception:
                    pass
            for _ in range(20):
                g.update(0.1)
        yield (None, nw, 2.0)
        yield (shot("Oyun ekranı"), lambda: None, 1.0)
        if os.environ.get("WF_VEH"):                       # araçlar: park hâli, Biçer, balon, pencere
            from game.config import TILE
            from game import biomes as B_

            def vscene():
                g = gs.game
                p = g.player
                w = g.world
                tx, ty = int(p.x // TILE), int(p.y // TILE)
                for dx in range(-14, 15):
                    for dy in range(-8, 9):
                        o = w.obj_at(tx + dx, ty + dy)
                        if o:
                            w.remove_object(o)
                        w.set_tile(tx + dx, ty + dy, B_.GRASS)
                for dx in range(5, 15):
                    for dy in range(-8, 9):
                        w.set_tile(tx + dx, ty + dy, B_.WATER if dx < 12 else B_.SAND)
                for dx in range(-14, -8):
                    for dy in range(-8, 9):
                        w.set_tile(tx + dx, ty + dy, B_.SNOW)
                for i, k in enumerate(("veh_balloon", "veh_sled", "veh_canoe", "veh_drill", "veh_harvester")):
                    o = w.place(k, tx - 4 + i * 2, ty - 2)
                    g._veh_fix(o)
                for d in ((-4, -3), (-2, -4), (-5, -5), (0, -4)):
                    w.place("tree", tx + d[0], ty + d[1])
                for d in ((2, -3), (3, -5), (1, -6)):
                    w.place("rock", tx + d[0], ty + d[1])
                g.animals.animals = []
                for n_ in list(getattr(g, "npcs", {}).values()):
                    n_.x += 30 * TILE
                g.__dict__["_vtx"] = (tx, ty)
                for _ in range(3):
                    g.update(0.05)
            yield (None, vscene, 1.0)
            yield (shot("Araçlar - park hâli"), lambda: None, 1.0)

            def ride(kind, fuel, dx=0, dy=0):
                def f():
                    g = gs.game
                    if g.veh is not None:
                        g.veh = None
                    tx, ty = g.__dict__["_vtx"]
                    p = g.player
                    o = w_obj(g, kind)
                    if o is None:
                        o = g.world.place(kind, tx + dx, ty + dy)
                        g._veh_fix(o)
                    g.board_vehicle(o)
                    if fuel:
                        g.veh["data"]["fuel"][0] = list(fuel)
                    for _ in range(6):
                        g.update(0.05)
                return f

            def w_obj(g, kind):
                for o in g.world.objects.values():
                    if o["kind"] == kind:
                        return o
                return None

            def drive(mx, my, n):
                def f():
                    g = gs.game
                    for _ in range(n):
                        g.update(0.05, mx, my)
                return f
            yield (None, ride("veh_harvester", ["coal", 5]), 0.6)
            yield (None, drive(-0.3, 1.0, 22), 0.8)
            yield (shot("Ağaç Biçer - ağaç keserken"), lambda: None, 1.0)
            yield (shot("Araç penceresi - Ağaç Biçer"), lambda: gs._open_bag(), 1.2)
            yield (None, close_all, 0.4)

            def off():
                g = gs.game
                g.leave_vehicle(quiet=True)
            yield (None, off, 0.4)
            yield (None, ride("veh_balloon", ["coal", 3]), 0.6)
            yield (None, drive(1.0, -0.2, 30), 0.8)
            yield (shot("Uçan Balon - suyun üstünde"), lambda: None, 1.0)
            yield (shot("Araç penceresi - Uçan Balon"), lambda: gs._open_bag(), 1.2)
            yield (None, close_all, 0.4)
            yield (None, off, 0.4)

            def sled():
                g = gs.game
                tx, ty = g.__dict__["_vtx"]
                p = g.player
                p.x, p.y = (tx - 11.5) * TILE, (ty + 0.5) * TILE
                o = g.world.place("veh_sled", tx - 10, ty)
                g._veh_fix(o)
                g.board_vehicle(o)
                for _ in range(6):
                    g.update(0.05, 0.0, 1.0)
            yield (None, sled, 0.6)
            yield (shot("Buz Kızağı - karda"), lambda: None, 1.0)
            yield (shot("Araç penceresi - Buz Kızağı"), lambda: gs._open_bag(), 1.2)
            yield (None, close_all, 0.4)
            yield (None, off, 0.4)

            def canoe():
                g = gs.game
                tx, ty = g.__dict__["_vtx"]
                w = g.world
                for dx in range(-3, 4):
                    for dy in range(-9, -5):
                        o_ = w.obj_at(tx + dx, ty + dy)
                        if o_:
                            w.remove_object(o_)
                        w.set_tile(tx + dx, ty + dy, B_.MARSH)
                p = g.player
                p.x, p.y = (tx + 0.5) * TILE, (ty - 4.5) * TILE
                o = g.world.place("veh_canoe", tx, ty - 6)
                g._veh_fix(o)
                g.board_vehicle(o)
                for _ in range(8):
                    g.update(0.05, 1.0, 0.0)
            yield (None, canoe, 0.6)
            yield (shot("Bataklık Kanosu - bataklıkta"), lambda: None, 1.0)
            yield (shot("Araç penceresi - Bataklık Kanosu"), lambda: gs._open_bag(), 1.2)
            yield (None, close_all, 0.4)
            yield (None, off, 0.4)

            def drill():
                g = gs.game
                tx, ty = g.__dict__["_vtx"]
                p = g.player
                p.x, p.y = (tx + 1.5) * TILE, (ty - 1.5) * TILE
                for d in ((3, -1), (1, -3), (-1, 1)):
                    if g.world.obj_at(tx + d[0], ty + d[1]) is None:
                        g.world.place("rock", tx + d[0], ty + d[1])
                o = g.world.place("veh_drill", tx + 1, ty)
                g._veh_fix(o)
                o["data"]["fuel"][0] = ["coal", 4]
                g.board_vehicle(o)
                for _ in range(3):
                    g.update(0.05, 0.0, 0.0)
            yield (None, drill, 0.6)
            yield (shot("Matkaplı Kazıcı - kaya delerken"), lambda: None, 1.0)
            yield (shot("Araç penceresi - Matkaplı Kazıcı"), lambda: gs._open_bag(), 1.2)
            yield (None, close_all, 0.4)
            return
        if os.environ.get("WF_LIQ"):                       # sıvılar, karışım, gölet bitkileri, boya, gaz, buhar
            from game.config import TILE
            from game import biomes as B_
            from game.v1037 import liquids37 as Q_

            def scene():
                g = gs.game
                p = g.player
                w = g.world
                tx, ty = int(p.x // TILE), int(p.y // TILE)
                for dx in range(-14, 15):
                    for dy in range(-7, 8):
                        o = w.obj_at(tx + dx, ty + dy)
                        if o:
                            w.remove_object(o)
                        w.set_tile(tx + dx, ty + dy, B_.GRASS)
                g.animals.animals = []
                w.__dict__["_dyn_gas"] = []

                def pool(x0, y0, rw, rh, t):
                    for dx in range(rw):
                        for dy in range(rh):
                            if (dx in (0, rw - 1)) and (dy in (0, rh - 1)):
                                continue
                            w.set_tile(tx + x0 + dx, ty + y0 + dy, t)
                pool(-12, -5, 5, 4, B_.MANA_POOL)
                pool(-7, -5, 5, 4, B_.ENERGY_POOL)
                g.__dict__["_lq_scan"] = 99
                for dy in range(-4, 0):                       # iki renk yan yana: karışım
                    w.set_tile(tx - 7, ty + dy, Q_.MIX_TILE["mix_me"])
                    w.set_tile(tx - 8, ty + dy, Q_.MIX_TILE["mix_me"])
                pool(3, -5, 5, 4, B_.SATIETY_POOL)
                pool(9, -5, 5, 4, B_.SHADOW_POOL)
                pool(-12, 2, 4, 4, Q_.MIX_TILE["mix_sh"])
                pool(-7, 2, 4, 4, Q_.MIX_TILE["mix_es"])
                for _ in range(4):
                    w.__dict__["_pondplant"] = set()
                    g._pond_plants(rad=16)
                for k, dx in (("chest", 3), ("chest", 5), ("chest", 7)):
                    o = w.place(k, tx + dx, ty + 3)
                    o.setdefault("data", {})["dye"] = {3: "mana", 5: "satiety", 7: "mix_me"}[dx]
                for dy in range(0, 3):
                    for dx in (5, 6):
                        w.set_tile(tx + dx, ty - 1 - dy, B_.LAVA)
                    w.set_tile(tx + 7, ty - 1 - dy, B_.BASALT)
                    w.set_tile(tx + 8, ty - 1 - dy, B_.WATER)
                Q_.add_gas(w, (tx + 7.5) * TILE, (ty - 1.5) * TILE, 2.0 * TILE, "steam", 9999)
                Q_.add_gas(w, (tx - 3.5) * TILE, (ty + 4.5) * TILE, 2.4 * TILE, "mana_gas", 9999)
                g.equipment["accessory"] = ["gas_mask", 1, 240]
                g.equipment["chest"] = ["leather_chest", 1, 100, {"dye": "satiety"}]
                g.inventory.slots[0] = ["bucket_mana", 1]
                g.inventory.slots[1] = ["dye_satiety", 5]
                g.inventory.slots[2] = ["gas_bomb_bleed_gas", 3]
                g.inventory.slots[3] = ["potion_mix_me", 3]
                g.inventory.slots[4] = ["steel_sword", 1, 100, {"dye": "mana"}]
                g.inventory.slots[5] = ["gas_mask", 1, 240]
                g.inventory._changed()
                g.hotbar_index = 0
                w.__dict__.setdefault("dirty_chunks", set()).update(
                    {w.chunk_of(tx + dx, ty + dy) for dx in range(-16, 17, 4) for dy in range(-8, 9, 4)})

            def dye():
                g = gs.game
                g.hotbar_index = 1
                from ui.v1037_liquids import open_dye_panel
                open_dye_panel(gs, 1)
            yield (shot("Renkli sıvılar, karışım, gölet bitkileri, boyalı sandık, gaz ve buhar"), scene, 2.5)
            yield (shot("Boyama penceresi"), dye, 1.2)
            return
        if os.environ.get("WF_STAFF"):                     # asa sistemi: tezgâh, Usta Asa seçimi, Büyü Kitabı
            from game.config import TILE
            from game.v110 import spells as SP

            def prep():
                g = gs.game
                p = g.player
                tx, ty = int(p.x // TILE) + 2, int(p.y // TILE)
                o = g.world.obj_at(tx, ty)
                if o:
                    g.world.remove_object(o)
                g.world.place("staff_bench", tx, ty)
                for sid in list(SP.spells_of("fire")) + ["ice_bolt", "light_bolt", "crystal_shard"]:
                    g.spellbook["known"][sid] = max(1.0, g.spellbook["known"].get(sid, 0))
                inv = g.inventory
                inv.slots[0] = ["staff_fireball", 1, 100]
                inv.slots[1] = ["master_staff_fire", 1, 400]
                inv.slots[2] = ["crystal_staff", 1, 400]
                for it, k in {"maple_wood": 10, "ruby": 12, "crystal_shard": 10, "refined_crystal": 6,
                              "star_alloy": 2, "relic": 4}.items():
                    try:
                        inv.add(it, k)
                    except Exception:
                        pass
                inv._changed()

            def cp():
                prep()
                from ui.craftpanel import CraftPanel
                for w in list(Window.children):
                    if hasattr(w, "dismiss") and w.__class__.__name__ != "WindowSDL":
                        try:
                            w.dismiss()
                        except Exception:
                            pass
                c = CraftPanel(gs, station="staff_bench")
                c.open()
                return c

            def mp():
                from ui.staffui import MasterStaffPanel
                for w in list(Window.children):
                    if w.__class__.__name__ in ("CraftPanel", "MasterStaffPanel"):
                        w.dismiss()
                MasterStaffPanel(gs).open()

            def sb():
                for w in list(Window.children):
                    if w.__class__.__name__ in ("CraftPanel", "MasterStaffPanel"):
                        w.dismiss()
                __import__("ui.spellbook", fromlist=["SpellBookPanel"]).SpellBookPanel(gs).open()

            def held():
                for w in list(Window.children):
                    if w.__class__.__name__ in ("CraftPanel", "MasterStaffPanel", "SpellBookPanel"):
                        w.dismiss()
                gs.game.hotbar_index = 0
            yield (shot("Asa Tezgâhı"), cp, 1.4)
            yield (shot("Usta Asa büyü seçimi"), mp, 1.2)
            yield (shot("Büyü Kitabı (asa sistemi)"), sb, 1.2)
            yield (shot("Ateş Topu Asası elde"), held, 1.2)
            return
        if os.environ.get("WF_TRADE"):                     # ticaret penceresi: boş ve eşya seçili
            from game.npcs import restock
            import random as _r

            def tnpc():
                g = gs.game
                npc = next(iter(g.npcs.values()), None)
                if npc is None:
                    npc = g.creative_spawn_npc("merchant", g.player.x, g.player.y)
                vid = npc.d.get("vid")
                lvl = g.vstates[vid]["level"] if vid in g.vstates else 1
                npc.d["stock"] = None
                restock(npc.d, g.day, lvl, _r.Random(3))
                return npc

            def tr(pick):
                def f():
                    from ui.panels4 import TradePanel
                    for w in list(Window.children):
                        if w.__class__.__name__ == "TradePanel":
                            w.dismiss()
                    t = TradePanel(gs, tnpc())
                    t.open()
                    if pick:
                        t._pick_buy(t.buy_slots[0])
                    if os.environ.get("WF_DBG"):
                        from kivy.clock import Clock as _C

                        def _d(*a):
                            for col, h, gr, b in t.cols_:
                                c = gr.children[0]
                                print("DBG", t.width, t.height, col.width, gr.spacing, gr.size, c.size, gr.cols,
                                      len(gr.children), h.size, t.body.padding)
                        _C.schedule_once(_d, 0.8)
                return f
            yield (shot("Ticaret"), tr(False), 1.2)
            yield (shot("Ticaret - tüccar eşyası seçili"), tr(True), 1.2)
            return
        if os.environ.get("WF_CARD"):                      # eşya kartı: en küçük ve en büyük hâli
            from game.items import ITEMS as _IT

            def card(slot, eq):
                def f():
                    from ui.itemcard import ItemDetailPanel
                    for w in list(Window.children):
                        if w.__class__.__name__ == "ItemDetailPanel":
                            w.dismiss()
                    ItemDetailPanel(gs, slot, eq).open()
                return f
            yield (shot("Eşya kartı en küçük - Meşe Odunu"), card(["wood", 40], None), 1.2)
            big = ["crystal_staff", 1, _IT["crystal_staff"].get("durability", 100),
                   {"r": 4, "lvl": 3, "tr": {"dmg": 0.24, "crit": 0.1, "dur": 0.2}}]
            eq = ["star_staff", 1, _IT["star_staff"].get("durability", 100), {"r": 2, "lvl": 1, "tr": {"dmg": 0.12}}]
            yield (shot("Eşya kartı en büyük - Kristal Asa"), card(big, eq), 1.2)
            return
        if os.environ.get("WF_COND"):                      # sağlık durumu düğmesi: taşı, büyüt, simge yap
            def mv():
                lay = gs.layout
                lay["cond"] = [0.5, 0.82, 1.4]
                self.settings["layout"] = {k: v for k, v in lay.items() if k != "_slot"}
                gs.apply_layout(gs.layout)
            yield (shot("Sağlık durumu taşındı ve büyüdü"), mv, 0.8)
            yield (shot("Sağlık durumu simge"), lambda: gs._cond_minimize(True), 0.8)
            yield (shot("Sağlık durumu simgeden açıldı"), lambda: gs._cond_tap(), 0.8)
            def ed():
                gs._cond_minimize(False)
                gs.open_layout_editor() if hasattr(gs, "open_layout_editor") else None
            return
        if os.environ.get("WF_AIR"):                       # hava baloncukları: 6 bar stilinde
            def air(stl):
                def f():
                    self.settings["bar_style"] = stl
                    st["g"]._breath_tick = lambda *a, **k: None
                    st["g"].player.breath = 45.0
                    gs.stats._q = None
                    gs.stats.set(st["g"].player, st["g"].health) if hasattr(st["g"], "health") else None
                    gs.stats._draw()
                return f
            for stl in range(1, 7):
                yield (shot("Hava baloncukları stil %d" % stl), air(stl), 0.6)
            return
        yield (shot("Duraklatma"), lambda: gs.open_panel(main.PauseMenu(gs)), 1.2)
        yield (None, close_all, 0.4)

        def op(factory):
            def f():
                close_all()
                gs.open_panel(factory())
            return f
        yield (shot("Envanter"), op(lambda: main.InventoryPanel(gs)), 1.2)
        yield (shot("Üretim"), op(lambda: main.CraftPanel(gs)), 1.2)
        yield (shot("Tezgâh"), op(lambda: main.CraftPanel(gs, station="workbench")), 1.2)
        yield (shot("Fırın"), op(lambda: main.CraftPanel(gs, station="furnace")), 1.2)

        def place(kind, dx=2):
            g = st["g"]
            from game.config import TILE
            p = g.player
            tx, ty = int(p.x // TILE) + dx, int(p.y // TILE)
            o = g.world.obj_at(tx, ty)
            if o:
                g.world.remove_object(o)
            return g.world.place(kind, tx, ty)

        def chest():
            o = place("chest")
            return main.ChestPanel(gs, o)
        yield (shot("Sandık"), op(chest), 1.2)

        def fire():
            o = place("campfire", 3)
            return main.CampfirePanel(gs, o)
        yield (shot("Kamp Ateşi"), op(fire), 1.2)
        yield (shot("Sağlık"), op(lambda: main.HealthPanel(gs)), 1.2)
        yield (shot("Günlük"), op(lambda: __import__("ui.journal", fromlist=["JournalPanel"]).JournalPanel(gs)), 1.2)
        yield (shot("Harita"), op(lambda: __import__("ui.panels2", fromlist=["MapPanel"]).MapPanel(gs)), 1.2)
        yield (shot("Evcil Hayvanlar"), lambda: (close_all(), gs.open_pets()), 1.2)
        yield (shot("Oyun içi Market"), lambda: (close_all(), gs.open_market()), 1.2)
        yield (shot("Yetenekler"), op(lambda: __import__("ui.skills", fromlist=["SkillPanel"]).SkillPanel(gs)), 1.2)
        yield (shot("Büyü Kitabı"),
               op(lambda: __import__("ui.spellbook", fromlist=["SpellBookPanel"]).SpellBookPanel(gs)), 1.2)
        yield (shot("Savaş Uzmanlığı"),
               op(lambda: __import__("ui.mastery_panel", fromlist=["MasteryPanel"]).MasteryPanel(gs)), 1.2)
        yield (shot("Ekipman Tezgâhı"),
               op(lambda: __import__("ui.gear_bench", fromlist=["GearBenchPanel"]).GearBenchPanel(gs)), 1.2)
        yield (shot("Ekipman"), op(lambda: __import__("ui.panels3", fromlist=["EquipPanel"]).EquipPanel(gs)), 1.2)

        def item_card():
            from ui.itemcard import ItemDetailPanel
            g = st["g"]
            slots = g.inventory.slots
            idx = next(i for i, s in enumerate(slots) if s)
            j = next((i for i, s in enumerate(slots) if s and i != idx), idx)
            return ItemDetailPanel(gs, slots[idx], slots[j])
        yield (shot("Eşya Kartı"), op(item_card), 1.2)
        yield (shot("Topluluk - Yerleşimler"),
               op(lambda: __import__("ui.v1037", fromlist=["CommunityPanel"]).CommunityPanel(gs, tab="settle")), 1.2)
        yield (shot("Topluluk - Ticaret"),
               op(lambda: __import__("ui.v1037", fromlist=["CommunityPanel"]).CommunityPanel(gs, tab="net")), 1.2)
        yield (shot("Topluluk - Loncalar"),
               op(lambda: __import__("ui.v1037", fromlist=["CommunityPanel"]).CommunityPanel(gs, tab="guilds")), 1.2)
        yield (shot("Yerleşim Kur"), op(lambda: __import__("ui.v1037", fromlist=["FoundPanel"]).FoundPanel(gs)), 1.2)

        def village():
            g = st["g"]
            from ui.panels4 import VillagePanel
            vid = g._nearest_vid(g.player.x, g.player.y)
            if vid not in g.vstates:
                g._scan_villages()
            return VillagePanel(gs, vid)
        yield (shot("Köy"), op(village), 1.2)

        def npc_():
            g = st["g"]
            npc = next(iter(g.npcs.values()), None)
            if npc is None:
                npc = g.creative_spawn_npc("farmer", g.player.x, g.player.y)
            from game.npcs import restock
            import random as _r
            vid = npc.d.get("vid")
            lvl = g.vstates[vid]["level"] if vid in getattr(g, "vstates", {}) else 1
            npc.d["stock"] = None
            restock(npc.d, g.day, lvl, _r.Random(3))
            st["npc"] = npc
            return npc
        yield (shot("Konuşma"), op(lambda: __import__("ui.panels4", fromlist=["DialoguePanel"]).DialoguePanel(
            gs, npc_())), 1.2)
        yield (shot("Ticaret"), op(lambda: __import__("ui.panels4", fromlist=["TradePanel"]).TradePanel(
            gs, st.get("npc") or npc_())), 1.2)

        def elev():
            o = place("elevator", 2)
            from ui.pause import ElevatorPanel
            return ElevatorPanel(gs, o)
        yield (shot("Asansör"), op(elev), 1.2)

        def crane():
            o = place("crane", 4)
            from ui.pause import CranePanel
            return CranePanel(gs, o)
        yield (shot("Vinç"), op(crane), 1.2)
        yield (shot("Ayarlar (oyun içi)"), lambda: (close_all(), self.open_settings_panel(gs)), 1.2)
        yield (None, close_all, 0.4)
        yield (shot("Ölüm"), op(lambda: main.DeathPanel(gs)), 1.2)
        yield (None, close_all, 0.4)

        # Yaratıcı dünya: Gerçeklik, Hileler ve Yaratıcı panel
        def cw():
            close_all()
            g = main.Game(seed=99, name="Yaratıcı", mode="creative")
            gs.start(g, None)
            self.sm.current = "game"
            st["g"] = g
            for _ in range(10):
                g.update(0.1)
        yield (None, cw, 2.0)
        yield (shot("Duraklatma (Yaratıcı)"), lambda: gs.open_panel(main.PauseMenu(gs)), 1.2)
        yield (shot("Gerçekliği Değiştir"),
               op(lambda: __import__("ui.reality", fromlist=["RealityPanel"]).RealityPanel(gs)), 1.2)
        yield (shot("Yaratıcı Envanter"), lambda: (close_all(), gs.open_creative("inv")), 1.2)
        yield (shot("Yaratıcı Araçlar"), lambda: (close_all(), gs.open_creative("tools")), 1.2)
        yield (None, close_all, 0.4)


if __name__ == "__main__":
    S().run()
    try:
        from PIL import Image, ImageDraw, ImageFont
        out = autoshot.OUT
        fs = [(n, t) for n, t in NAMES if os.path.exists(os.path.join(out, n + ".png"))]
        cols, tw, th = 4, 520, 240
        F = ImageFont.truetype(os.path.join(ROOT, "assets", "fonts", "FiraSans-Bold.ttf"), 18)
        rows = (len(fs) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * (tw + 10) + 10, rows * (th + 34) + 10), (40, 40, 48))
        d = ImageDraw.Draw(sheet)
        for i, (n, t) in enumerate(fs):
            im = Image.open(os.path.join(out, n + ".png")).convert("RGB").resize((tw, th))
            x, y = 10 + (i % cols) * (tw + 10), 10 + (i // cols) * (th + 34)
            sheet.paste(im, (x, y + 28))
            d.text((x, y + 2), "%d. %s" % (i + 1, t), font=F, fill=(240, 240, 245))
        sheet.save(os.path.join(out, "pencereler.jpg"), quality=86)
        log("sheet", len(fs))
    except Exception as e:
        log("sheet failed", repr(e))
