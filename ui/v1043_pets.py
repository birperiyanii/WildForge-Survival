"""1.0.0.4.3 Evcil Hayvanlar penceresi (kullanıcı 2026-12-29 22:47 düzeni yenilensin, 23:16 "Kareler ve liste olmalı"): solda
hayvan kareleri, ortada seçili hayvanın büyük paneli, sağda bakım, komut, yetenek ve eşya düğmeleri. İşlevler eskisiyle aynı."""

from kivy.clock import Clock
from kivy.graphics import Color, Rectangle
from kivy.metrics import dp
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.gridlayout import GridLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget

from game.ecosystem import CMD_NAMES, HELPER_NAMES, eco
from game.farming import FARM_ANIMALS

from .hud import Bar, SlotView, flat_button
from .theme import GOLD as GOLD_TXT, ui_path
from .v1043_inv import CREAM, SOFT, DesignPanel

ABIL = {"mount": "Bin", "find": "Kaynak Bul", "find_ore": "Cevher Bul", "track": "İz Sür", "scout": "Gözcülük", "fly": "Eve Uç"}
BARS = (("Sağlık", (0.85, 0.25, 0.25)), ("Sadakat", (0.95, 0.5, 0.7)), ("Tokluk", (0.9, 0.65, 0.3)), ("Su", (0.35, 0.6, 0.95)),
        ("Enerji", (0.5, 0.85, 0.4)))


def pet_tex(sprites, a):
    t = sprites.tex.get("%s@%s_0" % (a.kind, a.variant)) if a.variant else None
    t = t or sprites.tex.get("%s_0" % a.kind)
    if t is not None:
        t.mag_filter = "nearest"
    return t


def fr(g, a, i):
    v = (a.hp / max(1.0, g.pet_max_hp(a)), a.pet["loyalty"] / 100.0, a.hunger / 100.0, a.thirst / 100.0, a.energy / 100.0)[i]
    return max(0.0, min(1.0, v))


class PetCell(ButtonBehavior, Widget):
    """Bir hayvanın karesi: simge, altında ad ve sağlık çizgisi."""

    def __init__(self, panel, a, **kw):
        super().__init__(size_hint=(None, None), **kw)
        self.panel, self.a = panel, a
        self.bg = flat_button("", style="wood", size_hint=(None, None))
        self.bg.disabled = False
        self.bg.on_touch_down = lambda t: False
        self.add_widget(self.bg)
        self.ic = Image(texture=pet_tex(panel.screen.sprites, a), fit_mode="contain", size_hint=(None, None))
        self.add_widget(self.ic)
        self.nm = Label(bold=True, color=CREAM, halign="center", valign="middle", shorten=True,
                        shorten_from="right", size_hint=(None, None), outline_width=1, outline_color=(0, 0, 0, 1))
        self.add_widget(self.nm)
        with self.canvas.after:
            Color(0, 0, 0, 0.45)
            self._hb = Rectangle()
            self._hc = Color(0.85, 0.25, 0.25, 1)
            self._hp = Rectangle()
        self.bind(pos=self._lay, size=self._lay)

    def update(self, on):
        g = self.panel.game
        self.nm.text = self.a.pet["name"]
        n = "ui_btn" if on else "ui_btn_wood"
        self.bg.background_normal = self.bg.background_down = ui_path(n)
        self._f = fr(g, self.a, 0)
        self._lay()

    def _lay(self, *a):
        k = self.panel._k * self.panel._z44
        x, y, w, h = self.x, self.y, self.width, self.height
        self.bg.pos, self.bg.size = self.pos, self.size
        self.ic.pos, self.ic.size = (x + 10 * k, y + 32 * k), (w - 20 * k, h - 40 * k)
        self.nm.pos, self.nm.size = (x + 4 * k, y + 13 * k), (w - 8 * k, 20 * k)
        self.nm.font_size = 14.5 * k
        bx, by, bw, bh = x + 10 * k, y + 8 * k, w - 20 * k, 4 * k
        self.nm.text_size = self.nm.size
        self._hb.pos, self._hb.size = (bx, by), (bw, bh)
        self._hp.pos, self._hp.size = (bx, by), (bw * getattr(self, "_f", 1.0), bh)

    def on_release(self):
        self.panel._select(self.a)


class PetsWindow(DesignPanel):
    DW, DH = 1340.0, 690.0
    COLS = 4

    def __init__(self, screen, focus=None, **kw):
        super().__init__(screen, **kw)
        g = self.game
        pets = g.all_pets()
        self.sel = next((a for a in pets if a.uid == focus), pets[0] if pets else None)
        self.put(Label(text="Evcil Hayvanlar", bold=True, color=GOLD_TXT, halign="center", valign="middle"), (350, 10, 640, 44), 27)
        self.close_at(1282, 10)
        self.n_lbl = self.put(Label(text="", color=SOFT, halign="left", valign="middle"), (44, 14, 300, 36), 17)
        from .pause import Box
        # sol: kareler
        lw = 448
        self.put(Box("ui_panel_dark", border=16, disp=12), (20, 60, lw, 610))
        self.sv = self.put(ScrollView(do_scroll_x=False, bar_width=dp(4)), (30, 70, lw - 12, 590))
        self.grid = GridLayout(cols=self.COLS, size_hint_y=None)
        self.grid.bind(minimum_height=self.grid.setter("height"))
        self.sv.add_widget(self.grid)
        self.cw, self.ch = (lw - 20 - (self.COLS - 1) * 7) / float(self.COLS), 112
        self.cells = []
        self.empty = self.put(Label(text="", markup=True, color=CREAM, halign="center", valign="middle"), (500, 120, 800, 420), 19)
        # orta: hayvanın paneli
        T = lambda r, fs, col=CREAM, al="left", va="middle", **k: self.put(Label(text="", color=col, halign=al, valign=va, markup=True, **k), r, fs)
        n0 = len(self.items)
        x, w = 478, 372
        self.put(Box("ui_panel_dark", border=16, disp=12), (x, 60, w, 610))
        self.ic = self.put(Image(fit_mode="contain"), (x + 91, 72, 190, 150))
        self.nm = T((x + 14, 224, w - 28, 38), 27, GOLD_TXT, "center", bold=True)
        self.kd = T((x + 14, 262, w - 28, 26), 17, SOFT, "center")
        self.st = T((x + 14, 288, w - 28, 26), 17, CREAM, "center")
        self.bars = [self._bar(i, x + 18, 326 + i * 32, 92, 236) for i in range(5)]
        self.tr = T((x + 16, 492, w - 32, 106), 15.5, CREAM, "center", "top")
        self.b_name = self.btn("Yeniden Adlandır", (x + 14, 612, 168, 46), self._rename, fs=16)
        self.b_rel = self.btn("Sahiplikten Çık", (x + 190, 612, 168, 46), self._ask_release, "red", 16)
        # sağ: düğmeler
        self.ax, self.aw = 862, 458
        self.fixed = [q[0] for q in self.items[n0:]]
        self.dyn = []
        self._build_list()
        self.start()
        self._ev = Clock.schedule_interval(lambda dt: self._live(), 1.0)
        self.bind(on_dismiss=lambda *a: self._ev.cancel())

    # ------------------------------------------------------------------ parçalar
    def _bar(self, i, x, y, tw, bw):
        self.put(Label(text=BARS[i][0], color=CREAM, halign="right", valign="middle"), (x, y, tw, 24), 16)
        b = self.put(Bar(BARS[i][1]), (x + tw + 10, y + 3, bw, 18))
        return b

    def _build_list(self):
        self.grid.clear_widgets()
        self.cells = [PetCell(self, a) for a in self.game.all_pets()]
        for c in self.cells:
            self.grid.add_widget(c)
        self._fit()

    def _fit(self, *a):
        super()._fit()
        k, z = self._k, self._z44
        self.grid.spacing = 7 * k
        n, cw = self.COLS, self.cw
        if z != 1.0:                                       # Pencere içi boyutu
            n = max(2, min(self.COLS, int(round(self.COLS / z - 0.2))))
            cw = (428 - (n - 1) * 7) / float(n)
            self.grid.cols = n
        for c in self.cells:
            c.size = (cw * k, self.ch * k * z)

    def zoom44(self, z):
        from . import v1044_zoom as Z
        y = Z.feet(self, (self.b_name, self.b_rel), 658, z)
        Z.wide(self, z, (486, 66, 356, y - 8 - 66), tail=self.tr, skip=(self.empty,))
        self._dyn44()

    def _dyn44(self):
        """Sağdaki düğmeler hayvana göre yeniden kurulur; bölmesi de onunla."""
        z = self._z44
        old = getattr(self, "_dp44", None)
        if old is not None:
            self.panes.remove(old)
            self.items = [q for q in self.items if q[0] is not old]
            self.design.remove_widget(old)
            self._dp44 = None
        if z != 1.0 and self.dyn:
            from . import v1044_zoom as Z
            sc = old.scroll_y if old is not None else 1
            self._dp44 = Z.wide(self, z, (858, 56, 470, 616), skip=(self.empty,))
            self._dp44.scroll_y = sc

    def _head(self, text, y):
        self.dyn.append(self.put(Label(text=text, bold=True, color=GOLD_TXT, halign="left", valign="middle"), (self.ax + 4, y, 300, 26), 18))

    def _row(self, bs, y, cols, h=50, gap=8):
        """[(yazı, işlev, renk)] → düğmeler; dönüş: sıradaki y."""
        n = len(bs)
        rows = (n + cols - 1) // cols                      # 1.0.0.4.4 (kullanıcı 05:31): tek düğme alt sırada kalmasın, her sıra iki kenara dayansın
        i = 0
        for r in range(rows):
            m = n // rows + (1 if r < n % rows else 0)
            w = (self.aw - (m - 1) * gap) / float(m)
            for c in range(m):
                t, fn, style = bs[i]
                i += 1
                self.dyn.append(self.btn(t, (self.ax + c * (w + gap), y + r * (h + gap), w, h), fn, style, 17))
        return y + rows * (h + gap)

    def _buttons(self):
        for w in self.dyn:
            if w.parent is not None:
                w.parent.remove_widget(w)
        self.items = [q for q in self.items if q[0] not in self.dyn]
        self.dyn = []
        a, g = self.sel, self.game
        if a is None:
            return
        e = eco(a.kind)
        act = lambda fn, *p: (lambda: self._act(fn, *p))
        care = [("Sev", act(g.pet_pat, a), "green"), ("Besle", act(g.pet_feed_best, a), "green"), ("Tedavi Et", act(g.pet_heal, a), "wood")]
        if a.kind in FARM_ANIMALS:
            care.append(("Ürün Topla", act(g.collect_product, a), "green"))
        cmds = [(CMD_NAMES[c], act(g.pet_command, a, c), "green" if a.pet.get("cmd") == c else "wood") for c in e["cmds"]]
        abil = []
        for h in e["helpers"]:
            if h == "mount" and g.mount == a.uid:
                abil.append(("İn", act(g.dismount), "red"))
            elif h in ABIL:
                abil.append((ABIL[h], act(g.pet_ability, a, h), "green"))
        gear = [("Aksesuar (%d)" % len(a.pet.get("gear", {})), self._gear, "wood"), ("Ev burası", act(g.pet_set_home, a), "wood")]
        if e["pack"]:
            gear.insert(0, ("Çanta (%d)" % e["pack"], self._bag, "wood"))
        y = 60
        for nm, bs in (("Bakım", care), ("Komutlar", cmds), ("Yetenekler", abil), ("Eşya ve yuva", gear)):
            if bs:
                self._head(nm, y)
                y = self._row(bs, y + 28, 3) + 6
        if self._z44 != 1.0:
            self._dyn44()
        self._fit()

    # ------------------------------------------------------------------ içerik
    def refresh(self):
        g = self.game
        pets = g.all_pets()
        if [c.a for c in self.cells] != pets:
            self._build_list()
        if self.sel not in pets:
            self.sel = pets[0] if pets else None
        self.n_lbl.text = "%d hayvanın var" % len(pets) if pets else ""
        for w in self.fixed:
            w.opacity = 1 if self.sel is not None else 0
            if hasattr(w, "disabled"):
                w.disabled = self.sel is None
        self.empty.text = "" if pets else (
            "Henüz evcil hayvanın yok.\n\nYabani bir canlıyı, sevdiği yiyecek elindeyken önüne gelip [b]Kullan[/b] ile besle. Bazı türler "
            "güven kazanır; at ve deve güvendikten sonra [b]Eyer[/b] ister; kurt ancak yavruyken evcilleşir; kartal ritüelle, kurmalı "
            "böcek dişli ve yay ile onarılarak bağlanır.")
        self._buttons()
        self._live()

    def _live(self):
        a, g = self.sel, self.game
        for c in self.cells:
            if c.a.pet:
                c.update(c.a is a)
        if a is None or not a.pet:
            return
        v = ""
        if a.variant:
            from game.ecosystem import variant_info
            vi = variant_info(a.kind, a.variant)
            v = " · [color=e0c0ff]%s[/color]" % vi[1] if vi else ""
        from game.genetics import notable
        self.ic.texture = pet_tex(self.screen.sprites, a)
        self.nm.text = a.pet["name"]
        self.kd.text = "%s%s · %s" % (a.spec["name"], v, "Yavru" if a.age == "baby" else "Yetişkin")
        self.st.text = g.pet_status(a)
        h = ", ".join(HELPER_NAMES[q] for q in eco(a.kind)["helpers"]) or "Arkadaşlık"
        self.tr.text = "[color=f5dc9e]Yetenekler:[/color] %s\n[color=f5dc9e]Özellikler:[/color] %s" % (
            h, notable(getattr(a, "genes", None)) or "dengeli")
        for i, b in enumerate(self.bars):
            b.value = fr(g, a, i)

    def _select(self, a):
        self.sel = a
        self.refresh()

    def _act(self, fn, *args):
        g = self.game
        was = g.mount
        fn(*args)
        if g.mount is not None and g.mount != was:                # bindi: oyuncu hemen sürebilsin
            self.screen.close_all43()
            return
        self.refresh()

    # ------------------------------------------------------------------ üstte açılan pencereler
    def _bag(self):
        self.screen.open_over(PetBag(self.screen, self.sel))

    def _gear(self):
        self.screen.open_over(PetGear(self.screen, self.sel))

    def _rename(self):
        self.screen.open_over(PetName(self.screen, self.sel))

    def _ask_release(self):
        self.screen.open_over(PetRelease(self.screen, self.sel))


class _Over(DesignPanel):
    OVER43 = True

    def zoom44(self, z):
        from . import v1044_zoom as Z
        Z.wide(self, z, (20, 58, self.DW - 40, self.DH - 58 - 14))

    def head(self, text, w=None):
        W = w or self.DW
        self.put(Label(text=text, bold=True, color=GOLD_TXT, halign="center", valign="middle", shorten=True), (70, 12, W - 140, 42), 24)
        self.close_at(W - 58, 10)
        self.bind(on_dismiss=lambda *a: self._back())

    def _back(self):
        u = getattr(self, "under43", None)
        if u is not None:
            Clock.schedule_once(lambda dt: u.refresh(), 0)

    def refresh(self):
        pass


class PetName(_Over):
    DW, DH = 520.0, 210.0
    FRAC = (0.5, 0.36)

    def __init__(self, screen, a, **kw):
        super().__init__(screen, **kw)
        self.a = a
        self.head("Yeniden Adlandır")
        self.ti = self.put(TextInput(text=a.pet["name"], multiline=False, background_normal=ui_path("ui_input"),
                                          background_active=ui_path("ui_input"), border=(12, 12, 12, 12), foreground_color=CREAM,
                                          cursor_color=(1, 0.85, 0.4, 1), padding=(dp(12), dp(6))), (40, 70, 440, 50), 22)
        self.b_ok = self.btn("Kaydet", (270, 140, 210, 48), self._ok, "green", 20)
        self.btn("Vazgeç", (40, 140, 210, 48), self.dismiss, "wood", 20)
        self.start()

    def zoom44(self, z):
        from . import v1044_zoom as Z
        Z.move(self, self.ti, (40, 56, 440, 50 * z), 22 * z)
        Z.feet(self, [q[0] for q in self.items if q[1][1] == 140], 200, z)

    def _ok(self):
        self.game.pet_rename(self.a, self.ti.text)
        self.dismiss()


class PetRelease(_Over):
    """Sahiplikten çıkarma ayrı pencerede onaylanır: yanlışlıkla basılmaz."""
    DW, DH = 560.0, 260.0
    FRAC = (0.5, 0.44)

    def __init__(self, screen, a, **kw):
        super().__init__(screen, **kw)
        self.a = a
        self.head("Sahiplikten çıkılsın mı?")
        self.put(Label(text="%s doğaya döner ve artık senin olmaz. Çantasındaki eşyalar ve aksesuarları sana geri verilir." % a.pet["name"],
                       color=CREAM, halign="center", valign="middle"), (40, 64, 480, 104), 19)
        self.btn("Vazgeç", (40, 188, 230, 50), self.dismiss, "wood", 20)
        self.b_ok = self.btn("Bırak", (290, 188, 230, 50), self._ok, "red", 20)
        self.start()

    def zoom44(self, z):
        from . import v1044_zoom as Z
        t = next(q[0] for q in self.items if q[1][1] == 64)
        y = Z.feet(self, [q[0] for q in self.items if q[1][1] == 188], 246, z)
        Z.wide(self, z, (36, 58, 488, y - 6 - 58), tail=t)

    def _ok(self):
        self.game.release_pet(self.a)
        self.dismiss()


class PetGear(_Over):
    """Aksesuar: üstte dört yuva, altta çantandakiler; dokununca takılır ya da çıkar."""
    DW, DH = 720.0, 520.0
    FRAC = (0.66, 0.84)

    def __init__(self, screen, a, **kw):
        super().__init__(screen, **kw)
        from game.petgear import SLOT_NAMES
        self.a = a
        self.head("%s: aksesuarlar" % a.pet["name"])
        self.sl = {}
        for i, (k, nm) in enumerate(SLOT_NAMES.items()):
            x = 40 + i * 164
            sv = SlotView(screen.sprites)
            sv.bind(on_release=lambda w, q=k: self._off(q))
            self.sl[k] = (self.put(sv, (x + 32, 66, 84, 84)),
                          self.put(Label(text=nm, color=SOFT, halign="center", valign="top"), (x, 152, 148, 44), 15), nm)
        self.put(Label(text="Çantandaki aksesuarlar", bold=True, color=GOLD_TXT, halign="left", valign="middle"), (30, 204, 500, 28), 18)
        self.sv = self.put(ScrollView(do_scroll_x=False), (30, 238, 660, 262))
        self.grid = GridLayout(cols=1, size_hint_y=None)
        self.grid.bind(minimum_height=self.grid.setter("height"))
        self.sv.add_widget(self.grid)
        self.rows = []
        self.cap = self.items[-2][0]
        self.start()

    def zoom44(self, z):
        from . import v1044_zoom as Z
        pn = Z.pane(self, (30, 60, 660, min(230, 140 * z)))
        gs = [[(sv, (16.5, 6, 84, 84), None), (lb, (0, 92, 117, 44), 15)] for sv, lb, _ in self.sl.values()]
        Z.drop(self, [w for q in self.sl.values() for w in q[:2]])
        Z.cells(self, pn, gs, (117, 140), 656, 0, z, 4)
        y = 64 + min(230, 140 * z)
        Z.move(self, self.cap, (30, y, 660, 28 * z), 18 * z)
        y += 28 * z + 6
        Z.move(self, self.sv, (30, y, 660, 500 - y))

    def _off(self, k):
        self.game.pet_unequip_gear(self.a, k)
        self.refresh()

    def _on(self, i):
        self.game.pet_equip_gear(self.a, i)
        self.refresh()

    def _fit(self, *a):
        super()._fit()
        k0, k = self._k, self._k * self._z44
        self.grid.spacing = 6 * k
        for b in self.rows:
            b.height, b.font_size, b.text_size = 50 * k, 16 * k, (640 * k0, None)

    def refresh(self):
        from game.petgear import GEAR
        gear = self.a.pet.setdefault("gear", {})
        for k, (sv, lb, nm) in self.sl.items():
            iid = gear.get(k)
            sv.set([iid, 1] if iid else None)
            lb.text = GEAR[iid]["name"] if iid else nm + "\n(boş)"
        self.grid.clear_widgets()
        self.rows = []
        items = self.game.pet_gear_items()
        for i, iid in items:
            b = flat_button("%s: %s" % (GEAR[iid]["name"], GEAR[iid]["desc"]), style="wood", size_hint_y=None)
            b.bind(on_release=lambda w, q=i: self._on(q))
            self.grid.add_widget(b)
            self.rows.append(b)
        if not items:
            lb = Label(text="Çantanda aksesuar yok. Deri Tezgâhı'nda tasma, kayış, koşum ve heybe; dokuma tezgâhında fular üretilir.",
                       color=CREAM, halign="center", valign="middle", size_hint_y=None)
            self.grid.add_widget(lb)
            self.rows.append(lb)
        self._fit()


class PetBag(_Over):
    """Hayvanın çantası: solda envanter, sağda çantası; yalnız sürükle bırak, dokununca ad (sandık gibi)."""
    DW, DH = 1001.0, 640.0
    FRAC = (0.96, 0.955)

    def __init__(self, screen, a, **kw):
        from game.game_state import HOTBAR
        super().__init__(screen, **kw)
        self.a = a
        g = self.game
        self.head("%s: çanta" % a.pet["name"])
        cap = lambda t, r: self.put(Label(text=t, bold=True, halign="center", valign="middle"), r, 17)
        n, c, p = len(a.pet["pack"]), 66, 71
        self.caps = (cap("Envanterin", (24, 54, 634, 26)), cap("%s (%d yuva)" % (a.pet["name"], n), (698, 54, 279, 26)))
        self.pslots, self.cslots = [], []
        for i in range(g.inventory.size):
            r, q = divmod(i - HOTBAR, 9)
            x, y = (24 + i * p, 84 + 6 * p + 8) if i < HOTBAR else (24 + q * p, 84 + r * p)
            self.pslots.append(self.put(SlotView(screen.sprites, index=i), (x, y, c, c)))
        for i in range(n):
            r, q = divmod(i, 4)
            self.cslots.append(self.put(SlotView(screen.sprites, index=i), (698 + q * p, 84 + r * p, c, c)))
        self.name43 = self.put(Label(text="Taşımak için sürükle. Adını görmek için dokun.", markup=True, bold=True, halign="center",
                                     valign="middle", color=(1, 0.95, 0.82, 1), shorten=True), (24, 592, 953, 34), 18)
        self.start()

    def zoom44(self, z):
        from .v1043_inv import two_panes
        two_panes(self, z, self.pslots, self.cslots, self.caps, self.name43)

    def drag_groups(self):
        from .v1043_slots import TapGroup
        g, a = self.game, self.a
        return (TapGroup(self, self.cslots, lambda: a.pet["pack"], lambda i: g.pet_pack_take(a, i)),
                TapGroup(self, self.pslots, lambda: g.inventory.slots, lambda i: g.pet_pack_give(a, i)))

    def refresh(self):
        for s in self.pslots:
            s.set(self.game.inventory.slots[s.index])
        for s in self.cslots:
            s.set(self.a.pet["pack"][s.index])


def install():
    from .v1043_slots import attach
    attach(PetBag)
