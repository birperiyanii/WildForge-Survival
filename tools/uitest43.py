"""1.0.0.4.3 dokunuş testi: yeni ve değişen her penceredeki her düğmeye TEK gerçek dokunuş yapılır; düğme tam bir kez çalışmalı, hata çıkmamalı.

Kullanım: WF_PARTS=env,uretim xvfb-run -a -s "-screen 0 1560x720x24" python tools/uitest43.py  (boş: hepsi). Çıktı uitest/report<WF_TAG>.txt"""
import os
import sys
import time

os.environ.setdefault("WF_W", "1560")
os.environ.setdefault("WF_H", "720")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
try:
    import pytest  # noqa: F401
except ImportError:                              # Kivy'nin dokunuş yardımcısı pytest'i yalnız içe aktarır; kurulu değilse boş yedek yeter
    import types
    sys.modules["pytest"] = types.ModuleType("pytest")
import uitest as U  # noqa: E402
from kivy.uix.behaviors import ButtonBehavior  # noqa: E402
from kivy.core.window import Window  # noqa: E402
from kivy.uix.scrollview import ScrollView  # noqa: E402
from kivy.uix.modalview import ModalView  # noqa: E402

PARTS = [p for p in os.environ.get("WF_PARTS", "").split(",") if p]
PASSIVE = ("RowBg", "ValueBox")                 # yalnız görüntü: üstündeki oklar çalışır
LIMIT = 46                                      # bir pencerede aynı türden çok düğme varsa örneklenir


def visible(w):
    if w.get_root_window() is None or w.opacity <= 0 or w.disabled or w.width < 4 or w.height < 4:
        return False
    x, y = w.to_window(*w.center)
    if x < -9000 or y < -9000:                  # pencere dışına alınmış sekme
        return False
    p = w.parent
    for _ in range(40):
        if p is None or p is Window:
            return True
        if p.opacity <= 0:
            return False
        if isinstance(p, ScrollView) and p.children and w is not p and p.width < 4:
            return False
        p = p.parent
    return True


def buttons(root):
    out = []
    seen = set()

    def go(w):
        for c in reversed(w.children):
            if id(c) in seen:
                continue
            seen.add(id(c))
            if isinstance(c, ButtonBehavior) and visible(c) and type(c).__name__ not in PASSIVE and type(c.parent).__name__ != "PetCell":
                out.append(c)
            go(c)
    go(root)
    return out


def label(b):
    t = str(getattr(b, "text", "") or getattr(b, "icon", "") or "")
    if not t:
        for c in b.walk(restrict=True):
            q = getattr(c, "text", "")
            if q:
                t = q
                break
    return (t or type(b).__name__).replace("\n", " ")[:40]


def pick(bs):
    """Aynı sınıftan uzun listeleri örnekler: ilk 6, ortadan 2, son 2."""
    by, keep = {}, []
    for i, b in enumerate(bs):
        by.setdefault((type(b).__name__, b.parent and type(b.parent).__name__, round(b.width)), []).append(i)
    for v in by.values():
        keep += v if len(v) <= 12 else v[:6] + v[len(v) // 2:len(v) // 2 + 2] + v[-2:]
    return sorted(keep)[:LIMIT]


class Tap(U.Tester):
    def close_all(self):
        for w in list(Window.children):
            if isinstance(w, ModalView):
                w.dismiss(animation=False)

    def world(self, mode="infinite", **o):
        import main
        g = main.Game(seed=12345, name="Dene", mode=mode, options=o or None)
        self.game_screen.start(g, None)
        self.sm.current = "game"
        g.messages.clear()
        g.tutorial.step = 99
        g.time = 0.45
        g.animals.animals[:] = []
        return g

    def crawl(self, name, op, skip=(), root=None, setup=None):
        """op pencereyi açar. root: pencere yerine taranacak kök (HUD ya da ekran)."""
        def fresh():
            self.close_all()
            yield 0.3
            if setup:
                setup()
                yield 0.4
            op()
            yield 0.7
        yield from fresh()
        top = root() if root else U.modal()
        if top is None:
            self.ok("%s açılıyor" % name, False, "pencere yok")
            return
        self.ok("%s açılıyor" % name, True)
        n = len(buttons(top))
        todo = pick(buttons(top))
        dirty = False
        for i in todo:
            if dirty or (root() if root else U.modal()) is not top or len(buttons(top)) != n:
                yield from fresh()
                top = root() if root else U.modal()
                dirty = False
                if top is None:
                    self.ok("%s yeniden açılıyor" % name, False, "pencere yok")
                    return
            bs = buttons(top)
            if i >= len(bs):
                continue
            b = bs[i]
            for _ in range(6):                      # yeni kurulan düğme ilk karede yerleşir
                if tuple(b.size) != (100, 100) or tuple(b.pos) != (0, 0):
                    break
                yield 0.2
            t = label(b)
            if any(s in t for s in skip):
                continue
            hits = []
            f = lambda *a, h=hits: h.append(1)
            b.bind(on_release=f)
            before = len(self.results)
            yield from self.T(b)
            yield 0.35
            if len(self.results) == before:
                self.ok("%s: %s" % (name, t), len(hits) == 1, "%d kez çalıştı, %s konum=%s boy=%s" % (
                    len(hits), type(b).__name__, [round(v) for v in b.to_window(*b.center)], [round(v) for v in b.size]))
            b.unbind(on_release=f)
            if (root() if root else U.modal()) is not top or (root and U.modal() is not None) or self.sm.current not in ("game", "enter", "menu"):
                dirty = True
        self.close_all()
        yield 0.4

    # ------------------------------------------------------------------ senaryo
    def script(self):
        import main as M
        self.guard = next(h for h in __import__("kivy.base", fromlist=["ExceptionManager"]).ExceptionManager.handlers if isinstance(h, M.CrashGuard))
        self._n0 = self.guard.n
        yield 0.5
        self.set_setting("ui_theme37", os.environ.get("WF_THEME", "liquid"))
        self.set_setting("tutorial", False)
        for k in sorted(d for d in dir(self) if d.startswith("p_")):
            if not PARTS or k[2:] in PARTS:
                t0 = time.time()
                U.log("== %s" % k[2:])
                try:
                    yield from getattr(self, k)()
                except Exception:
                    import traceback
                    self.ok("bölüm %s" % k[2:], False, traceback.format_exc()[-900:])
                U.log("   %.0f sn" % (time.time() - t0))
        self.finish()

    def fill(self, *rows):
        g = self.game_screen.game
        g.inventory.slots[:] = [None] * g.inventory.size
        from game.items import ITEMS
        for i, r in enumerate(rows):
            it, n = r if isinstance(r, tuple) else (r, 1)
            g.inventory.slots[i] = [it, n] + ([ITEMS[it]["durability"]] if ITEMS[it].get("durability") else [])
        g.inventory._changed()

    def p_canta(self):
        gs = self.game_screen
        self.world()
        yield 2.0

        def st():
            self.fill("iron_sword", ("stone", 40), ("cooked_meat", 5), "copper_pickaxe", ("dye_red", 3), "leather_chest", ("site_map43", 1))
            gs.game.dead = False
        yield from self.crawl("Çanta", lambda: gs._open_bag(), setup=st)
        yield from self.crawl("Ekipman", lambda: (gs._open_bag(), gs.panel._open_equipment()), setup=st)
        yield from self.crawl("Alet ve İhtiyaç", lambda: (gs._open_bag(), gs.panel._open_kit()), setup=st)

    def p_uretim(self):
        from ui.craftpanel import CraftPanel
        from game.v1043 import dye_data as DD
        gs = self.game_screen
        g = self.world()
        g.rules["creative"] = True
        yield 2.0
        for st in (None, "carpenter", "mechanic", "stonecutter", DD.VAT, "arcane_desk", "kitchen_bench"):
            yield from self.crawl("Üretim %s" % (st or "el"), lambda st=st: gs.open_panel(CraftPanel(gs, station=st) if st else CraftPanel(gs)))

    def p_buyu(self):
        from ui.v1043_ench import EnchantPanel
        gs = self.game_screen
        g = self.world()
        yield 2.0

        def st():
            self.fill("iron_sword", "gold_pickaxe", "iron_chest", ("refined_crystal", 14))
            g.mxp = {"lv": 23, "xp": 30.0}
            tx, ty = int(g.player.x // 32) + 1, int(g.player.y // 32)
            if g.world.obj_at(tx, ty) is None:
                g.world.place("arcane_desk", tx, ty)
        yield from self.crawl("Büyü basma", lambda: EnchantPanel(gs).open(), setup=st)

    def p_boya(self):
        from ui.v1037_liquids import open_dye_panel
        gs = self.game_screen
        self.world()
        yield 2.0
        st = lambda: self.fill(("dye_red", 3), "leather_chest", ("blk_plaster", 20), "wool_cape", ("bucket_water", 1), "iron_sword")
        yield from self.crawl("Boyama", lambda: open_dye_panel(gs, 0), setup=st)

    def p_takvim(self):
        from ui.v1043_calendar import CalendarPanel
        from ui.skills import SkillPanel
        gs = self.game_screen
        g = self.world()
        g.xp = 50000 if hasattr(g, "xp") else 0
        yield 2.0
        yield from self.crawl("Takvim", lambda: gs.open_panel(CalendarPanel(gs)))
        yield from self.crawl("Yetenekler", lambda: gs.open_panel(SkillPanel(gs)))

    def p_hayvan(self):
        from ui.v1043_pets import PetsWindow, PetRelease, PetGear, PetBag, PetName
        from game.entities import Animal
        gs = self.game_screen
        self.world()
        yield 2.0

        def st():
            g = gs.game
            g.animals.animals[:] = []
            self.fill(("cooked_meat", 9), ("pet_collar", 1) if "pet_collar" in __import__("game.items", fromlist=["x"]).ITEMS else ("stone", 1))
            for i, k in enumerate(("wolf", "horse", "chicken")):
                q = Animal(k, g.player.x - 60 + i * 30, g.player.y + 40, g.rng)
                g.animals.eco_new(q)
                q.age = "adult"
                g.make_pet(q)
                g.animals.animals.append(q)
        yield from self.crawl("Evcil Hayvanlar", lambda: gs.open_panel(PetsWindow(gs, focus=None)), setup=st)
        for c in (PetRelease, PetGear, PetBag, PetName):
            yield from self.crawl(c.__name__, lambda c=c: (gs.open_panel(PetsWindow(gs, focus=None)), gs.open_over(c(gs, gs.panel.sel))), setup=st)

    def p_insa(self):
        from ui.v1043_mats import PlanPanel
        gs = self.game_screen
        self.world()
        yield 2.0

        def st():
            self.fill(("wood", 60), ("stone", 60), ("birch_wood", 30), ("granite", 30))
            if gs.game.build is None:
                gs.toggle_build(True)
            g = gs.game
            x, y = int(g.player.x // 32), int(g.player.y // 32)
            for i in range(3):
                if g.world.floor_at(x + i, y + 2) is None:
                    g.world.place("wood_floor", x + i, y + 2)
            if not g.plans43:
                g.do43("plan_save", x, y + 2, x + 2, y + 2)
        yield from self.crawl("Malzeme seç", lambda: gs.build_bar._open_mats(), setup=st)
        yield from self.crawl("Yapı planları", lambda: gs.open_panel(PlanPanel(gs)), setup=st)
        yield from self.crawl("İnşa çubuğu", lambda: None, setup=st, root=lambda: gs.build_bar)
        gs.toggle_build(False)

    def p_sandik(self):
        gs = self.game_screen
        g = self.world()
        yield 2.0
        x, y = int(g.player.x // 32), int(g.player.y // 32)
        o = {}
        for i, k in enumerate(("chest", "icebox43", "bond_chest", "lock_chest", "safe43")):
            q = g.world.obj_at(x - 2 + i, y + 1)
            if q:
                g.world.remove_object(q)
            o[k] = g.world.place(k, x - 2 + i, y + 1)

        def op(k):
            self.fill(("stone", 40), ("wood", 20), ("cooked_meat", 5))
            g.open_chest = o[k]
            gs._open_bag() if not hasattr(gs, "_open_chest43") else gs._open_chest43()
        for k in ("chest", "icebox43", "bond_chest"):
            yield from self.crawl("Sandık %s" % k, lambda k=k: op(k))
        g.open_chest = None
        yield from self.crawl("Şifre", lambda: setattr(g, "ui_request", ("lock43", [o["lock_chest"]["id"], "set"])))

    def p_ciftlik(self):
        from ui.v1043_view import ViewPanel
        from game.v1043 import ever43 as E, ever_data as D
        gs = self.game_screen
        g = self.world("farm")
        yield 3.0

        def st():
            g.animals.animals[:] = [a for a in g.animals.animals if a.kind.startswith("ev_")]
            self.fill(("coin", 9000), ("wood", 90), ("stone", 90), ("carrot", 9), ("ev_hay", 20), ("egg", 5), ("wheat", 12))
            for k in ("coop", "barn"):
                g.ever["b"][k] = 1
            if not g.ever["an"]:
                E.add_animal(g, "chicken", age=99)
                E.add_animal(g, "cow", age=99)
        for t in ("ciftlik", "yapilar", "hayvanlar", "kasaba", "topluluk", "muze", "ustalik", "pano", "takvim", "satis", "dukkan:tohum",
                  "dukkan:hayvan", "dukkan:balik", "yapi:coop", "asansor", "senlik"):
            yield from self.crawl("Çiftlik %s" % t, lambda t=t: gs.open_panel(ViewPanel(gs, "ever", t)), setup=st)
        yield from self.crawl("Çiftlik hayvan", lambda: gs.open_panel(ViewPanel(gs, "ever", "hayvan:%d" % g.ever["an"][0]["i"])), setup=st)
        yield from self.crawl("Çiftlik kişi", lambda: gs.open_panel(ViewPanel(gs, "ever", "kisi:nalan")), setup=st)

    def p_acik(self):
        """Çiftlikten normal oyuna açılan makinelerin pencereleri ve Günlük'ün canlı sayfası."""
        from ui.v1043_view import ViewPanel
        gs = self.game_screen
        g = self.world("infinite")
        yield 3.0
        x, y = int(g.player.x // 32), int(g.player.y // 32)
        ob = {k: g.world.place(k, x + i, y - 2) for i, k in enumerate(("ev_barrel", "ev_loomm"))}

        def st():
            self.fill(("apple", 5), ("wool", 5), ("cotton", 5))
            for o in ob.values():
                for q in ("in", "n", "q", "t0", "dur"):
                    o["data"].pop(q, None)

        def done():
            st()
            ob["ev_loomm"]["data"].update({"in": "wool", "n": 1, "q": 0, "t0": g.play_time - 900, "dur": 300})
        for k, o in ob.items():
            yield from self.crawl("Makine %s" % k, lambda o=o: gs.open_panel(ViewPanel(gs, "ever", "makine:" + o["id"])), setup=st)
        yield from self.crawl("Makine hazır", lambda: gs.open_panel(ViewPanel(gs, "ever", "makine:" + ob["ev_loomm"]["id"])), setup=done)

    def p_karakter(self):
        self.sm.current = "enter"
        yield 1.0
        en = self.sm.get_screen("enter")

        def op():
            self.sm.current = "enter"
            en.set_only("new")
            self.set_setting("look", None)
            en._create()
        yield from self.crawl("Karakter", op, skip=("Kaydet ve Oyna",))

    def p_menu(self):
        self.sm.current = "enter"
        yield 1.0
        en = self.sm.get_screen("enter")

        def op():
            self.sm.current = "enter"
            en.set_tab("new")
        yield from self.crawl("Yeni Dünya", op, root=lambda: en, skip=("Dünyayı Oluştur", "Geri"))

    def p_kayitli(self):
        import main
        from ui.panels6 import WorldEditPanel
        wid = self.store.new_id("Yeşil Vadi")
        self.store.save(wid, main.Game(seed=4242, name="Yeşil Vadi").to_save())
        w = next(w for w in self.store.list() if w["id"] == wid)
        yield 0.5
        yield from self.crawl("Dünyayı Düzenle", lambda: WorldEditPanel(self, w, lambda *a: None).open())

    def p_mod(self):
        from game.v1043 import modfile43 as F
        from ui.mod_manager import ModManagerPanel
        st = {}

        def op(tab="ai"):
            st["p"] = ModManagerPanel(self)
            st["p"].open()
            st["p"].show(tab)
        yield from self.crawl("Mod: yapay zekâ", op)
        op()
        yield 0.6
        st["p"]._load_data(F._dump(F.EXAMPLE))
        yield 0.6
        self.ok("Örnek mod yüklendi", len(self.mod_store.installed()) == 1)
        yield from self.crawl("Mod: yüklüler", lambda: op("installed"))

    def p_ayar(self):
        gs = self.game_screen
        self.world()
        yield 2.0

        def op():
            from ui.pause import PauseMenu
            gs.open_panel(PauseMenu(gs))
        yield from self.crawl("Duraklat", op, skip=("Ana Menü", "Çık"))
        yield from self.crawl("Düzenleyici", lambda: gs.edit_layout(), root=lambda: gs.edit)


if __name__ == "__main__":
    Tap().run()
