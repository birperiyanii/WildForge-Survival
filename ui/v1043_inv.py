"""1.0.0.4.3 yeni envanter (kullanıcı onayı): 6x9 yuva + ayrı hızlı erişim çubuğu. Ekipman, Alet ve İhtiyaç ve Üretim kendi
pencerelerinde envanterin üstüne açılır; çarpı yalnız o pencereyi kapatır. Kese 6x6 (Çanta solda, Kese sağda).

İki görünüş: names=True eşya adı yuvanın içinde altta; names=False kare yuvalar ve seçilen eşyanın büyük adı sağdaki kartta."""

from kivy.clock import Clock
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.image import Image
from kivy.uix.label import Label

from game.v1043.maps43 import map_title
from game.game_state import HOTBAR
from game.items import CATEGORY_NAMES, ITEMS
from game.v1043 import slots43 as S
from .hud import SlotView, flat_button
from .panels import BasePanel
from .theme import GOLD as GOLD_TXT
from .v1037_vehicles import VehiclePanel
from .v1043_slots import EquipGroup, Group, KitGroup, SatchelGroup, TapGroup, attach, bag_group
from .v1044_zoom import based

BRD = 12
SOFT = (0.95, 0.86, 0.62, 1)
CREAM = (1.0, 0.96, 0.86, 1)
ROWS = 6


class NameSlot(SlotView):
    """Adı içinde yazan geniş yuva: üstte simge, altta ad (sığmazsa iki satır), sağ üstte adet."""

    def __init__(self, sprites, index=0, **kw):
        self.k, self._long = 1.0, False
        super().__init__(sprites, index=index, **kw)
        self.name_lbl = Label(text="", bold=True, halign="center", valign="middle", color=CREAM, outline_width=1,
                              outline_color=(0, 0, 0, 1), line_height=0.86, size_hint=(None, None))
        self.add_widget(self.name_lbl)
        self.count_lbl.valign = "top"
        from kivy.graphics import Color, Rectangle
        from .v1043_glass import _BI                       # geniş yuvada köşeler basık görünmesin: 9 dilim
        self.canvas.before.clear()
        with self.canvas.before:
            Color(1, 1, 1, 1)
            self._bg = _BI(texture=sprites.ui["ui_slot"], border=(BRD,) * 4, display_border=(20,) * 4)
            self._iconc = Color(1, 1, 1, 0)
            self._icon = Rectangle()
            self._durbgc = Color(0, 0, 0, 0)
            self._durbg = Rectangle()
            self._durc = Color(0.3, 0.9, 0.3, 0)
            self._dur = Rectangle()
            self._rarc = Color(1, 1, 1, 0)
            self._rar = Rectangle()
        self._nm = None

    def _layout(self, *a):
        if not hasattr(self, "name_lbl"):
            return
        k = self.k
        self._bg.pos, self._bg.size = self.pos, self.size
        t = self._bg.texture
        b = min(t.size) * 0.3 if t is not None else BRD
        self._bg.border, self._bg.display_border = (b,) * 4, (20 * k,) * 4
        self._dur_layout()
        self.count_lbl.pos = (self.x, self.y)
        self.count_lbl.size = self.size
        self.count_lbl.text_size = (self.width - 10 * k, self.height - 4 * k)
        self.count_lbl.font_size = 17 * k
        self._place()
        self._fit_name()

    def _place(self):
        k = self.k
        s = (26 if self._long else 38) * k
        self._icon.pos = ((self.x + self.width / 2.0) - s / 2, (self.y + self.height) - s - (3 if self._long else 4) * k)
        self._icon.size = (s, s)
        self.name_lbl.pos = (self.x + 5 * k, self.y + 2 * k)
        self.name_lbl.size = (self.width - 10 * k, (42 if self._long else 30) * k)
        self._dur_layout()

    def _dur_layout(self):
        k = self.k
        w = 44 * k
        self._rar.pos, self._rar.size = (self.x + 14 * k, (self.y + self.height) - 4 * k), (self.width - 28 * k, 2.5 * k)
        self._durbg.pos, self._durbg.size = ((self.x + self.width / 2.0) - w / 2, self.y + (43 if self._long else 32) * k), (w, 3 * k)
        self._dur.pos, self._dur.size = self._durbg.pos, (w * self._dur_ratio, 3 * k)

    def _fit_name(self):
        """Ad tek satıra sığıyorsa büyük, sığmıyorsa iki satır; çok uzun adda simge küçülür, ad üç satır olur."""
        self._long = False
        same = getattr(self, "_same44", None)                  # 1.0.0.4.4: sıradaki bütün adlar tek boyda (v1044_zoom.level_slots)
        if same:
            self._long = same[1]
            self._place()
            l = self.name_lbl
            l.shorten, l.font_size, l.text_size = False, same[0], l.size
            return
        self._place()
        l, k = self.name_lbl, self.k
        if not l.text:
            return
        w = l.width
        l.text_size, l.shorten = (None, None), False
        l.font_size = 17 * k
        l.texture_update()
        if l.texture_size[0] <= w:
            l.text_size = l.size
            return
        for fs, hh in ((15, 41), (14, 41), (14, 46), (13, 46), (12, 46)):
            if hh > 31 and not self._long:
                self._long = True
                self._place()
            l.font_size = fs * k
            l.text_size = (w, None)
            l.texture_update()
            long = max(l._label.get_extents(q)[0] for q in l.text.split()) if l.text.split() else 0
            if l.texture_size[1] <= hh * k and long <= w:
                break
        l.text_size = l.size

    def set(self, slot, selected=False, highlight=False):
        super().set(slot, selected, highlight)
        t = map_title(slot) if slot else ""
        if t != self.name_lbl.text:
            self.name_lbl.text = t
            self._fit_name()


class DesignPanel(BasePanel):
    """Tasarım koordinatlı pencere: öğeler DW x DH alanında tanımlanır, pencereye tek ölçekle sığar."""
    DW, DH = 1070.0, 690.0
    FRAC = (0.96, 0.955)

    def __init__(self, screen, **kw):
        from kivy.core.window import Window as _W
        from .theme import ui_k
        h = min(_W.height * self.FRAC[1], _W.width * self.FRAC[0] * self.DH / self.DW) * min(1.0, ui_k())
        kw.setdefault("size_hint", (None, None))
        kw.setdefault("size", (h * self.DW / self.DH, h))
        kw.setdefault("pos_hint", {"center_x": 0.5, "center_y": 0.5})     # her pencere tam ortada (22:35)
        super().__init__(screen, **kw)
        self.remove_widget(self.root_box)
        self.root_box = BoxLayout()
        self.design = FloatLayout()
        self.add_widget(self.design)
        self.items = []
        self.panes, self._z44 = [], 1.0                    # 1.0.0.4.4 Pencere içi boyutu
        self._k = 1.0

    def zoom44(self, z):
        """Pencere içi boyutu %100 değilken öğelerin yeni yerleri (ui/v1044_zoom.py)."""

    def put(self, w, rect, fs=None):
        self.design.add_widget(w)
        self.items.append((w, rect, fs))
        return w

    def btn(self, text, rect, fn, style="wood", fs=18):
        b = flat_button(text, style=style)
        b.bind(on_release=lambda *a: fn())
        return self.put(b, rect, fs)

    def close_at(self, x, y, s=46):
        from ui.sidepanel import close_button
        self.btn_close = self.put(close_button(self.dismiss), (x, y, s, s))

    def start(self):
        from . import v1044_zoom as Z
        self._z44 = Z.zk()
        if self._z44 != 1.0:
            self.zoom44(self._z44)
        self.design.bind(pos=self._fit, size=self._fit)
        Clock.schedule_once(self._fit, 0)
        self.refresh()

    def _fit(self, *a):
        d = self.design
        if d.width < 10:
            return
        k = self._k = min(d.width / self.DW, d.height / self.DH)
        ox = d.x + (d.width - self.DW * k) / 2
        oy = d.y + (d.height - self.DH * k) / 2
        ts = 1.0
        try:
            ts = self.screen.app.settings.get("text_scale", 1.0)
        except Exception:
            pass
        for w, (x, y, ww, hh), fs in self.items:
            if isinstance(w, NameSlot):
                w.k = k
            w.size_hint = (None, None)
            w.size = (ww * k, hh * k)
            w.pos = (ox + x * k, oy + (self.DH - y - hh) * k)
            if fs and hasattr(w, "font_size"):
                w.font_size = fs * k * ts
            if isinstance(w, Label):
                w.text_size = w.size
                if isinstance(w, Button):
                    w.halign, w.valign = "center", "middle"
            if hasattr(w, "font_scale") and not isinstance(w, Label):
                w.font_scale = ts
        if self._z44 != 1.0:
            from . import v1044_zoom as Z
            Z.lay(self, k, ts)


WB = 1152 / 7.0                                            # çantanın üst ve alt düğmeleri: 7 eşit sütun, 10 ara


class InventoryPanel(DesignPanel):
    cells43 = True

    def __init__(self, screen, names=None, **kw):
        st = getattr(screen.app, "settings", {})
        self.names = bool(st.get("inv_names", True)) if names is None else names
        self.DW, self.DH = (1260.0, 690.0) if self.names else (1070.0, 690.0)
        super().__init__(screen, **kw)
        self.sel = None
        self.confirm_del = False
        self.flt = "all"
        g = self.game
        DW = self.DW
        nm = self.names
        self.status = self.info = Label(text="", markup=True)
        # üst sıra: açılan pencereler, sonra filtre ve sıralama
        # 1.0.0.4.4 (kullanıcı 05:31): adlı düzende üst ve alt sıra aynı 7 sütuna dizilir, aralar eşit
        w3 = (WB,) * 5 if nm else (130, 170, 110, 170, 100)
        x = 24
        self.btn_equip = self.btn("Ekipman", (x, 15, w3[0], 40), self._open_equipment)
        x += w3[0] + 10
        self.btn_kit = self.btn("Alet ve İhtiyaç", (x, 15, w3[1], 40), self._open_kit)
        x += w3[1] + 10
        self.btn_craft = self.btn("Üretim", (x, 15, w3[2], 40), self._open_craft, "green")
        x += w3[2] + 10
        self.btn_creative = None
        if g.rules.get("creative") and not getattr(g, "is_client", False):      # 1.0.0.4.4 (kullanıcı): Yaratıcı düğmesi çantada
            self.btn_creative = self.btn("Yaratıcı", (x, 15, w3[2], 40), lambda: screen.open_creative())
            x += w3[2] + 10
        self.btn_filter = self.btn("Filtre: Tümü", (x, 15, w3[3], 40), self._cycle_filter, fs=17)
        x += w3[3] + 10
        self.btn_sort = self.btn("Sırala", (x, 15, w3[4], 40), self._sort)
        self.close_at(DW - 58, 10)
        self.slots = []
        n = g.inventory.size
        cls = NameSlot if nm else SlotView
        if nm:
            self.cell, px, py, y0, by = (131, 71), 135.125, 75.1, 65, 552
        else:
            self.cell, px, py, y0, by = (72, 72), 81, 81, 65, 598
        for j, i in enumerate(range(HOTBAR, n)):
            r, c = divmod(j, 9)
            self._slot(cls, i, (24 + c * px, y0 + r * py) + self.cell)
        self.bar_lbl = self.put(Label(text="Hızlı erişim çubuğu", markup=True, color=SOFT, halign="center",
                                      valign="middle", shorten=True, shorten_from="right"),
                                (24, 517, 1212, 34) if nm else (150, 554, 468, 38), 17 if nm else 19)
        for i in range(HOTBAR):
            self._slot(cls, i, (24 + i * px, by) + self.cell)
        self.eq_slots = {}
        B = self.btn
        if nm:
            y, h = 632, 42
            q = lambda i: (24 + i * (WB + 10), y, WB, h)
            self.btn_split = B("Böl", q(0), self._split)
            self.btn_drop = B("1 Bırak", q(1), lambda: self._drop(1))
            self.btn_drop_all = B("Hepsini Bırak", q(2), lambda: self._drop(999))
            self.btn_detail = B("Ayrıntı", q(3), self._detail)
            self.btn_move = B("Taşı", q(4), self._move)
            self.btn_del = B("Sil", q(5), self._delete, "red")
            self.btn_use = B("Kullan", q(6), self._use, "green", 20)
            self.card = None
        else:
            self.btn_split = B("Böl", (24, 554, 117, 38), self._split)
            self.btn_drop = B("1 Bırak", (628, 554, 117, 38), lambda: self._drop(1))
            self._card()
        self.start()
        self._sig = None
        self._tick_ev = Clock.schedule_interval(self._tick, 0.2)
        self.bind(on_dismiss=lambda *a: self._tick_ev.cancel())

    def zoom44(self, z):
        from . import v1044_zoom as Z
        nm = self.names
        top = [b for b in (self.btn_equip, self.btn_kit, self.btn_craft, self.btn_creative, self.btn_filter, self.btn_sort) if b]
        Z.row(self, top, self.DW - 72, 15, z)
        y0 = max(63, 15 + 40 * z + 10)
        bag, hot = self.slots[:-HOTBAR], self.slots[-HOTBAR:]
        self.hot44 = hot
        W, gap = (1212, 4.125) if nm else (720, 9)
        if nm:
            yb = 674 - 42 * z
            Z.row(self, [self.btn_split, self.btn_drop, self.btn_drop_all, self.btn_detail, self.btn_move, self.btn_del, self.btn_use],
                  1236, yb, z)
        else:
            yb = 674
        h = Z.strip(self, hot, self.cell, gap, 24, W, 0, z)
        yh = yb - 9 - h if nm else yb - h
        Z.strip(self, hot, self.cell, gap, 24, W, yh, z)
        hl = 34 * z if nm else 40 * z
        yl = yh - 2 - hl
        if nm:
            Z.move(self, self.bar_lbl, (24, yl, 1212, hl), 17 * z)
        else:
            q = 117 * min(z, 1.25)
            Z.move(self, self.btn_split, (24, yl, q, hl - 4), 18 * z)
            Z.move(self, self.btn_drop, (745 - q, yl, q, hl - 4), 18 * z)
            Z.fit(self.btn_split)
            Z.fit(self.btn_drop)
            Z.move(self, self.bar_lbl, (24 + q + 6, yl, 721 - 2 * q - 12, hl - 4), 19 * z)
            self._card44(z)
        pn = Z.pane(self, (24, y0, W + 14, yl - 6 - y0))
        Z.drop(self, bag)
        Z.grid(self, pn, bag, self.cell, (gap, 4.1 if nm else 9), W, 0, z, 9)

    def _card44(self, z):
        """Sağdaki kart: en aynı, içindekiler büyür; sığmazsa kart kayar, Kullan hep görünür."""
        from . import v1044_zoom as Z
        x, w = 766, 280
        hu = 54 * z
        Z.move(self, self.btn_use, (x + 14, 654 - hu, w - 28, hu), 23 * z)
        Z.fit(self.btn_use)
        pn = Z.pane(self, (x + 8, 77, w - 12, 654 - hu - 8 - 77))
        y, q = 5.0, w - 28.0
        for ws, hh, gp, fs in (((self.c_ic,), 96, 4, None), ((self.c_nm,), 64, 4, 26), ((self.c_sub,), 26, 6, 16), ((self.c_desc,), 96, 8, 16),
                               ((self.btn_detail, self.btn_del), 44, 9, 18), ((self.btn_drop_all,), 44, 9, 18), ((self.btn_move,), 44, 6, 18)):
            n = len(ws)
            for i, b in enumerate(ws):
                Z.drop(self, [b])
                ww = (q - 10 * (n - 1)) / n
                pn.add(b, (6 + i * (ww + 10), y, ww, hh * z), fs and fs * z)
                if isinstance(b, Button):
                    Z.fit(b)
            y += (hh + gp) * z
        pn.H = y

    def _slot(self, cls, i, rect):
        sv = cls(self.screen.sprites, index=i)
        sv.bind(on_release=self._tap)
        self.put(sv, rect)
        self.slots.append(sv)

    def _card(self):
        """Seçilen eşyanın büyük adı, açıklaması ve düğmeleri."""
        from .pause import Box
        x, w = 766, 280
        self.put(Box("ui_panel_dark", border=16, disp=12), (x, 65, w, 603))
        self.c_ic = self.put(Image(fit_mode="contain"), (x + 92, 82, 96, 96))
        self.c_nm = self.put(Label(text="", bold=True, color=GOLD_TXT, halign="center", valign="middle"), (x + 12, 184, w - 24, 72), 26)
        self.c_sub = self.put(Label(text="", color=SOFT, halign="center", valign="middle"), (x + 12, 256, w - 24, 26), 16)
        self.c_desc = self.put(Label(text="", color=CREAM, halign="center", valign="top"), (x + 16, 288, w - 32, 106), 16)
        self.btn_detail = self.btn("Ayrıntı", (x + 14, 402, 121, 44), self._detail)
        self.btn_del = self.btn("Sil", (x + 145, 402, 121, 44), self._delete, "red")
        self.btn_drop_all = self.btn("Hepsini Bırak", (x + 14, 455, w - 28, 44), lambda: self._drop(999))
        self.btn_move = self.btn("Taşı", (x + 14, 508, w - 28, 44), self._move)
        self.btn_use = self.btn("Kullan", (x + 14, 560, w - 28, 54), self._use, "green", 23)
        self.card = True

    # ------------------------------------------------------------------ üstte açılan pencereler
    def _over(self, make):
        self.sel = None
        self.refresh()
        self.screen.open_over(make())

    def _open_equipment(self):
        from ui.equip38 import EquipmentWindow
        self._over(lambda: EquipmentWindow(self.screen))

    def _open_kit(self):
        self._over(lambda: KitWindow(self.screen))

    def _open_craft(self):
        from .craftpanel import CraftPanel
        self._over(lambda: CraftPanel(self.screen))

    def drag_groups(self):
        return (bag_group(self, self.slots),)

    def _tick(self, dt):
        g = self.game
        sig = (g.inventory.version, len(g.craft_queue))
        if sig != self._sig:
            self._sig = sig
            self.refresh()

    # ------------------------------------------------------------------ işlemler
    def on_crafted(self):
        self.refresh()

    def _last(self):
        return self.game.messages[-1] if self.game.messages else None

    def _note(self, before):
        g = self.game
        if len(g.messages) and (not before or g.messages[-1] is not before):
            self._say(g.messages[-1][0])

    def _say(self, t):
        self.status.text = t

    def _tap(self, slot):
        if getattr(self, "_suppress", False):
            return
        i, inv = slot.index, self.game.inventory
        self.confirm_del = False
        self.status.text = ""
        if self.sel is not None and self.sel != i:
            inv.swap(self.sel, i)
            self.sel = None
            self.screen.app.play("place")
        elif self.sel == i:
            self.sel = None
        elif inv.slots[i]:
            self.sel = i
            if i < HOTBAR:
                self.game.hotbar_index = i
        self.refresh()

    def _need_sel(self):
        if self.sel is None or not self.game.inventory.slots[self.sel]:
            self._say("Önce bir eşyaya dokunarak seç.")
            self.refresh()
            return True
        return False

    def _split(self, *a):
        if self._need_sel():
            return
        s = self.game.inventory.slots[self.sel]
        if s[1] < 2:
            self._say("Bölmek için en az 2 eşya gerekli.")
        else:
            j = S.part(self.game.inventory, self.sel, s[1] // 2, HOTBAR)
            self._say("Yığın ikiye bölündü." if j is not None else "Bölmek için boş bir yuva gerekli.")
        self.refresh()

    def _cycle_filter(self):
        from ui.itemcard import FILTERS
        keys = [k for k, _ in FILTERS]
        self.flt = keys[(keys.index(self.flt) + 1) % len(keys)]
        self.btn_filter.text = "Filtre: " + dict(FILTERS)[self.flt]
        self.refresh()

    def _detail(self):
        if self._need_sel():
            return
        self.screen.open_over(DetailCard(self.screen, self))

    def _sort(self, *a):
        self.game.inventory.sort(start=HOTBAR)
        self.sel = None
        self._say("Envanter sıralandı.")
        self.refresh()

    def _use(self, *a):
        if self._need_sel():
            return
        if S.is_bag(self.game.inventory.slots[self.sel][0]):
            i = self.sel
            return self._over(lambda: KesePanel(self.screen, i))
        before = self._last()
        self.game.use_slot(self.sel)
        self._note(before)
        if not self.game.inventory.slots[self.sel]:
            self.sel = None
        self.refresh()

    def _move(self, *a):
        """1.0.0.4.4 (kullanıcı): seçili eşya Alet ve İhtiyaç'taki ya da Ekipman'daki kendi yuvasına gider; yuva doluysa yer değişir."""
        if self._need_sel():
            return
        g, i = self.game, self.sel
        it = g.inventory.slots[i][0]
        k, e = g.kit_slot_for(it), g.equip_slot_for(it)
        nm, before = ITEMS[it]["name"], self._last()
        if k is not None:
            from game.v1038_kit import KIT_NAMES
            ok, where = g.kit_put(i, k), "Alet ve İhtiyaç, %s yuvasına" % KIT_NAMES[k]
        elif e is not None:
            from game.equipment import SLOT_NAMES
            ok, where = g.equip(i), "Ekipman, %s yuvasına" % SLOT_NAMES.get(e, "kendi")
        else:
            self._say("%s için Alet ve İhtiyaç'ta ya da Ekipman'da yuva yok." % nm)
            return self.refresh()
        if ok is False:
            self._note(before)
        else:
            self._say("%s taşındı: %s." % (nm, where))
            self.screen.app.play("place")
        self.sel = None
        self.refresh()

    def _drop(self, n):
        if self._need_sel():
            return
        k = min(n, self.game.inventory.slots[self.sel][1])
        self.game.drop_slot(self.sel, n)
        self._say("%d eşya yere bırakıldı." % k)
        if not self.game.inventory.slots[self.sel]:
            self.sel = None
        self.refresh()

    def _delete(self, *a):
        if self._need_sel():
            return
        if not self.confirm_del:
            self.confirm_del = True                 # yanlışlıkla silmeye karşı ikinci dokunuş
            self._say("Silmek için Sil'e bir kez daha dokun.")
            self.refresh()
            return
        self.game.destroy_slot(self.sel)
        self._say("Eşya silindi.")
        self.sel = None
        self.confirm_del = False
        self.refresh()

    def refresh(self):
        from ui.itemcard import matches
        inv = self.game.inventory
        for s in self.slots:
            it = inv.slots[s.index]
            s.set(it, selected=(s.index == self.sel), highlight=(s.index == self.game.hotbar_index and self.sel is None))
            s.opacity = 1.0 if matches(it[0] if it else None, self.flt) else 0.3
        if self._z44 != 1.0:
            from . import v1044_zoom as Z
            Z.level_slots(getattr(self, "hot44", ()))
        self.btn_del.text = "Emin misin?" if self.confirm_del else "Sil"
        s = inv.slots[self.sel] if self.sel is not None else None
        self.btn_use.text = "Aç" if s and S.is_bag(s[0]) else "Kullan"
        d = ITEMS[s[0]] if s else None
        t = self.status.text
        if not self.card:
            self.bar_lbl.text = t or ("[b][color=ffe08a]%s[/color][/b]%s  %s" % (map_title(s), " ×%d" % s[1] if s[1] > 1 else "", d.get("desc", ""))
                                      if d else "Hızlı erişim çubuğu")
            return
        self.c_ic.opacity = 1 if d else 0
        if d:
            self.c_ic.texture = self.screen.sprites.icon(s[0])
            self.c_nm.text = map_title(s)
            q = ["×%d" % s[1]] if s[1] > 1 else []
            if len(s) > 2 and d.get("durability"):
                q.append("%d/%d" % (s[2], d["durability"]))
            self.c_sub.text = " · ".join([CATEGORY_NAMES.get(d["cat"], "")] + q)
            self.c_desc.text = t or d.get("desc", "")
        else:
            self.c_nm.text = self.c_sub.text = ""
            self.c_desc.text = t or "Bir eşyaya dokun: adı ve ne işe yaradığı burada görünür."


class DetailCard(DesignPanel):
    """Ayrıntı (kullanıcı 2026-12-29 21:52): envanterin sağında büyük simge, ad, tür ve adet, açıklama, değerler."""
    DW, DH = 330.0, 650.0
    FRAC = (0.4, 0.93)
    OVER43 = True

    def zoom44(self, z):
        from . import v1044_zoom as Z
        y = Z.feet(self, (self.b_use,), 634, z)
        y = Z.feet(self, (self.b_drop, self.b_del), y - 8, z)
        Z.wide(self, z, (16, 134, 298, y - 8 - 134), tail=self.desc)

    def __init__(self, screen, inv, **kw):
        super().__init__(screen, auto_dismiss=True, **kw)
        self.bag = inv
        T = lambda rect, fs, col, va="middle", **k: self.put(Label(text="", color=col, halign="center", valign=va, markup=True, **k),
                                                             rect, fs)
        self.ic = self.put(Image(fit_mode="contain"), (113, 26, 104, 104))
        self.nm = T((18, 136, 294, 68), 27, GOLD_TXT, bold=True)
        self.sub = T((18, 204, 294, 28), 17, SOFT)
        self.desc = T((22, 242, 286, 276), 17, CREAM, "top")
        self.close_at(272, 12)
        self.b_drop = self.btn("Hepsini Bırak", (20, 528, 182, 46), lambda: self._do(lambda: inv._drop(999)))
        self.b_del = self.btn("Sil", (212, 528, 98, 46), self._del, "red")
        self.b_use = self.btn("Kullan", (20, 582, 290, 52), lambda: self._do(inv._use), "green", 23)
        self.start()

    def _slot(self):
        i = self.bag.sel
        return self.game.inventory.slots[i] if i is not None else None

    def _do(self, fn):
        """İşlem envanterindekiyle aynı; eşya bittiyse ya da başka pencere açıldıysa kart kapanır."""
        s = self._slot()
        if s and S.is_bag(s[0]) and fn == self.bag._use:
            self.dismiss()
            Clock.schedule_once(lambda dt: fn(), 0)
            return
        fn()
        if self._slot() is None:
            self.dismiss()
        else:
            self.refresh()

    def _del(self):
        self._do(self.bag._delete)

    def refresh(self):
        from ui.itemcard import stats_of
        s = self._slot()
        if not s:
            return
        d = ITEMS[s[0]]
        self.ic.texture = self.screen.sprites.icon(s[0])
        self.nm.text = map_title(s)
        q = ["×%d" % s[1]] if s[1] > 1 else []
        self.sub.text = " · ".join([CATEGORY_NAMES.get(d["cat"], "")] + q)
        rows = ["[color=f5dc9e]%s:[/color] [b]%s[/b]" % (nm, txt) for _k, nm, _v, txt, _u in stats_of(s)]
        from game.v1043.farm43 import shelf, on
        if shelf(s[0]) and on(self.screen.game, "t_spoil"):
            rows.append("[color=f5dc9e]Bozulma:[/color] [b]yaklaşık %d günde, sandıkta 2 kat geç[/b]" % shelf(s[0]))
        self.desc.text = d.get("desc", "") + ("\n\n" + "\n".join(rows[:7]) if rows else "")
        self.b_del.text = "Emin misin?" if self.bag.confirm_del else "Sil"
        self.b_use.text = "Aç" if S.is_bag(s[0]) else "Kullan"


class KitWindow(DesignPanel):
    """Alet ve İhtiyaç: 6 sütun x 4 satır, adları altta (kullanıcı 2026-12-29 22:36-22:40). Envanterdeki eşyayı seçip yuvaya
    dokun ya da sürükle. 1.0.0.4.4 (kullanıcı): dolu yuvaya dokununca seçilir, Taşı eşyayı çantaya döndürür."""
    DW, DH = 600.0, 596.0
    FRAC = (0.62, 0.9)
    OVER43 = True

    def __init__(self, screen, **kw):
        super().__init__(screen, **kw)
        from game.v1038_kit import KIT
        self.sel = None
        self.put(Label(text="Alet ve İhtiyaç", bold=True, color=GOLD_TXT, halign="center", valign="middle"), (90, 12, 420, 42), 25)
        self.close_at(542, 10)
        self.eq_slots = {}
        for i, (k, nm) in enumerate(KIT):
            r, c = divmod(i, 6)
            x, y = 30 + c * 93, 64 + r * 117
            sv = SlotView(screen.sprites)
            sv.eq = "kit:" + k
            sv.bind(on_release=lambda w: self._tap(w.eq[4:]))
            self.put(sv, (x, y, 76, 76))
            self.put(Label(text=nm, color=SOFT, halign="center", valign="top"), (x - 7, y + 79, 90, 38), 14)
            self.eq_slots[k] = sv
        self.lbs = [q[0] for q in self.items if isinstance(q[0], Label) and q[2] == 14]
        self.info = self.put(Label(text="", color=SOFT, halign="left", valign="middle", shorten=True), (30, 540, 230, 40), 17)
        self.b_use = self.btn("Kullan", (270, 540, 140, 40), self._use, "green", 17)
        self.b_take = self.btn("Taşı", (420, 540, 150, 40), self._take, "wood", 17)
        self.start()

    def zoom44(self, z):
        from . import v1044_zoom as Z
        y = Z.feet(self, (self.info, self.b_use, self.b_take), 582, z)
        pn = self.pane44 = Z.pane(self, (18, 62, 572, y - 8 - 62))
        self.foot44 = y
        gs = [[(sv, (8.5, 2, 76, 76), None), (lb, (1.5, 81, 90, 36), 14)] for sv, lb in zip(self.eq_slots.values(), self.lbs)]
        Z.drop(self, list(self.eq_slots.values()) + self.lbs)
        Z.cells(self, pn, gs, (93, 117), 564, 0, z, 6)

    def drag_groups(self):
        return (KitGroup(self, list(self.eq_slots.values())),)

    def _use(self):
        k = self.sel
        if k is None or not self.game.kit_get(k):
            return
        if self.game.do43("kituse43", k) or getattr(self.game, "is_client", False):
            self.sel = None
            self.screen.close_all43()                      # araç kurulurken pencereler kapanır
            return
        self.refresh()

    def _take(self):
        if self.sel is not None:
            self.game.kit_take(self.sel)
            self.sel = None
        u = getattr(self, "under43", None)
        if u is not None:
            u.refresh()
        self.refresh()

    def _tap(self, k):
        from game.v1038_kit import KIT_NAMES
        g = self.game
        u = getattr(self, "under43", None)
        i = getattr(u, "sel", None)
        if i is not None and g.inventory.slots[i]:
            g.kit_put(i, k)
            u.sel = None
        elif g.kit_get(k):
            self.sel = None if self.sel == k else k
        else:
            g.msg("%s kutusu boş: çantada uygun eşyayı seçip Taşı'ya dokun ya da buraya sürükle." % KIT_NAMES[k], 2.4)
        if u is not None:
            u.refresh()
        self.refresh()

    def refresh(self):
        g = self.game
        u = getattr(self, "under43", None)
        i = getattr(u, "sel", None)
        s = g.inventory.slots[i] if i is not None else None
        tgt = g.kit_slot_for(s[0]) if s else self.sel
        if self.sel is not None and not g.kit_get(self.sel):
            self.sel = None
        for k, sv in self.eq_slots.items():
            sv.set(g.kit_get(k), selected=(k == tgt))
        on = self.sel is not None
        self.info.text = ITEMS[g.kit_get(self.sel)[0]]["name"] if on else ""
        from game.v1038_kit import USE_KEYS
        for b, v in ((self.b_use, on and self.sel in USE_KEYS), (self.b_take, on)):
            b.opacity, b.disabled = float(v), not v
        if self._z44 != 1.0:                                # alttaki düğmeler yokken bölme pencerenin altına kadar iner
            from . import v1044_zoom as Z
            h = (self.foot44 - 8 if on else 584) - 62
            if Z.rect(self, self.pane44)[3] != h:
                Z.move(self, self.pane44, (18, 62, 572, h))
                self._fit()


def box_name(kind):
    """Depo penceresinin başlığı. Dünyada bulunan sandıklar (eski sandık, tuzaklı sandık, Sefer Kasası) eşya değildir, adları
    ITEMS'ta yoktur: 1.0.0.4.3.0'da pencere bu yüzden kurulamıyor, hata her karede yinelenip oyunu donduruyordu."""
    if kind in ITEMS:
        return ITEMS[kind]["name"]
    if kind == "old_chest":
        return "Eski Sandık"
    if kind.startswith("s42_"):
        from game.v1042.sites import NAMES
        return NAMES.get(kind[4:]) or "Sandık"
    return "Sandık"


def two_panes(p, z, left, right, caps, line, btn=None):
    """Solda çanta (hızlı erişim altta sabit), sağda kutu: ikisi de kendi içinde kayar."""
    from . import v1044_zoom as Z
    hc, hl = 26 * z, 34 * z
    Z.move(p, caps[0], (24, 54, 634, hc), 17 * z)
    Z.move(p, caps[1], (690, 54, 295, hc), 17 * z)
    Z.move(p, line, (24, 626 - hl, 953, hl), 18 * z)
    y0, yb = 54 + hc + 4, 626 - hl - 8
    bag = [s for s in left if s.index >= HOTBAR]
    hot = [s for s in left if s.index < HOTBAR]
    h = Z.strip(p, hot, (66, 66), 5, 24, 634, 0, z)
    Z.strip(p, hot, (66, 66), 5, 24, 634, yb - h, z)
    a = Z.pane(p, (24, y0, 646, yb - h - 14 - y0))
    Z.drop(p, bag)
    sr = Z.columns(279, 66 * z, 5 * z, 4)                  # iki bölmenin kareleri aynı boyda, satırları aynı hizada
    sl = Z.columns(634, 66 * z, 5 * z, 9, like=sr[1])
    c = min(sl[1], sr[1])
    Z.grid(p, a, bag, (66, 66), (5, 5), 634, 0, z, 9, size=(sl[0], c))
    hb = 0
    if btn is not None:
        hb = 50 * z
        Z.move(p, btn, (698, yb - hb, 279, hb), 19 * z)
        Z.fit(btn)
        hb += 8
    b = Z.pane(p, (698, y0, 291, yb - hb - y0))
    if right:
        Z.drop(p, right)
        Z.grid(p, b, right, (66, 66), (5, 5), 279, 0, z, 4, size=(sr[0], c))
    return b


class ChestPanel(DesignPanel):
    """Sandık (kullanıcı 2026-12-29 22:30: 4 sütun x 6 satır): solda envanter ve hızlı erişim, sağda sandık; kaydırma yok."""
    DW, DH = 1001.0, 640.0

    def __init__(self, screen, chest, **kw):
        super().__init__(screen, **kw)
        g = self.game
        self.chest = chest
        self.chest_inv = g.chest_inventory(chest)
        name = box_name(chest["kind"])
        n, c, p = self.chest_inv.size, 66, 71
        self.put(Label(text=name, bold=True, color=GOLD_TXT, halign="center", valign="middle"), (150, 8, 701, 44), 25)
        self.close_at(945, 10)
        cap = lambda t, r: self.put(Label(text=t, bold=True, halign="center", valign="middle"), r, 17)
        self.caps = (cap("Envanterin", (24, 54, 634, 26)), cap("%s (%d yuva)" % (name, n), (698, 54, 279, 26)))
        self.pslots, self.cslots = [], []
        for i in range(g.inventory.size):
            if i < HOTBAR:
                x, y = 24 + i * p, 84 + 6 * p + 8
            else:
                r, q = divmod(i - HOTBAR, 9)
                x, y = 24 + q * p, 84 + r * p
            self.pslots.append(self.put(SlotView(screen.sprites, index=i), (x, y, c, c)))
        k = min(1.0, 6.0 / max(1, (n + 3) // 4))
        for i in range(n):
            r, q = divmod(i, 4)
            self.cslots.append(self.put(SlotView(screen.sprites, index=i), (698 + q * p, 84 + r * p * k, c, c * k)))
        self.b_code = None
        if chest["kind"] == "lock_chest":
            from game.v1043.chests43 import is_owner
            if is_owner(g, chest):
                from ui.panels import _lock43
                self.b_code = self.btn("Şifreyi değiştir", (698, 528, 279, 46), lambda: screen.open_over(_lock43()(screen, chest["id"], "set")),
                         "wood", 17)
        self.name43 = self.put(Label(text="Taşımak için sürükle. Adını görmek için dokun.", markup=True, bold=True, halign="center",
                                     valign="middle", color=(1, 0.95, 0.82, 1), shorten=True), (24, 592, 953, 34), 18)
        self.bind(on_dismiss=lambda *a: self._save())
        self.start()

    def zoom44(self, z):
        two_panes(self, z, self.pslots, self.cslots, self.caps, self.name43, self.b_code)

    def _save(self):
        self.game.store_chest(self.chest, self.chest_inv)
        self.game.open_chest = None

    def refresh(self):
        for s in self.pslots:
            s.set(self.game.inventory.slots[s.index])
        for s in self.cslots:
            s.set(self.chest_inv.slots[s.index])


class KesePanel(VehiclePanel):
    """Kesenin içi: solda Çanta, sağda Kese; araç deposuyla aynı düzen. ref: envanter yuvası ya da -1 (kuşanılmış)."""

    STORE_CAP = "Kese (%dx%d)"

    @based
    def __init__(self, screen, ref=-1, **kw):
        g = screen.game
        self.ref = ref
        self._bag_item = S.bag_slot(g, ref)[0]
        self.bag_inv = S.bag_inv(g, ref)
        if ref == -2:
            self.STORE_CAP, self.STORE_COLS = "Gizli Cep (%dx%d)", 6
        self.spec = {"name": ITEMS[self._bag_item]["name"], "fuel": False, "store": self.bag_inv.size}
        super().__init__(screen, **kw)
        ev = Clock.schedule_interval(lambda dt: self.refresh(), 0.35)
        self.bind(on_dismiss=lambda *a: ev.cancel())

    def _store_obj(self):
        return {"kind": "bag"}

    def _buttons(self, btns):
        return []

    @based
    def _fit(self, *a):
        super()._fit(*a)
        self.bot.height = 0
        self.height -= dp(34)

    def drag_groups(self):
        return (SatchelGroup(self, self.pslots, 0), SatchelGroup(self, self.sslots, 1))

    def _from_bag(self, s):
        if s.index != self.ref:
            self.game.do43("bag43", self.ref, "give", 0, s.index)
        self.refresh()

    def _from_store(self, s):
        self.game.do43("bag43", self.ref, "give", 1, s.index)
        self.refresh()

    def refresh(self):
        g = self.game
        q = S.bag_slot(g, self.ref)
        if q is None or q[0] != self._bag_item:
            self.dismiss()
            return
        self.bag_inv = S.bag_inv(g, self.ref)
        for s in self.pslots:
            s.set(g.inventory.slots[s.index])
            s.opacity = 0.4 if s.index == self.ref else 1
        for s in self.sslots:
            s.set(self.bag_inv.slots[s.index])


# ====================================================================== öteki pencerelerin bölümleri
def _vehicle_groups(self):
    out = [bag_group(self, self.pslots), Group(self, self.sslots, self._inv, self._store)]
    if self.v["fuel"]:
        out.append(FuelGroup(self, self.fslots))
    return out


class FuelGroup(Group):
    def slot(self, i):
        fl = self.panel.game.veh_fuel_inv().slots
        return fl[i] if i < len(fl) else None

    def put(self, src, i, j, n):
        from .v1043_slots import is_player
        if not is_player(src):
            return False
        self.panel.game.veh_put_fuel(i)
        return True

    def take(self, i, dst, j, n):
        from .v1043_slots import is_player
        if not is_player(dst):
            return False
        self.panel.game.veh_take_fuel(i)
        return True

    part = gather = lambda self, *a: False


def _chest_groups(self):
    def save(inv):
        self._save()
        self.game.open_chest = self.chest
    return (bag_group(self, self.pslots), ChestGroup(self, self.cslots, lambda: self.chest_inv, save))


class ChestGroup(Group):
    """Heybe Sandığı kendi türünü içine almaz."""

    def _bad(self, s):
        from game.v1043.chests43 import accepts
        if accepts(self.panel.chest["kind"], s):
            return False
        self.panel.game.msg("Heybe Sandığı'nın içine Heybe Sandığı konmaz.", 1.8)
        return True

    def put(self, src, i, j, n):
        return False if src is not self and self._bad(src.slot(i)) else None

    def take(self, i, dst, j, n):
        return False if dst is not self and self._bad(dst.slot(j)) else None


def _sefer_groups(self):
    v = getattr(self, "slots", None)
    if not isinstance(v, dict) or "put" not in v:
        return ()
    g = self.game
    return (TapGroup(self, v["put"], lambda: g.inventory.slots, lambda i: self.do("put", "", i)),
            TapGroup(self, v["take"], lambda: [s.item and [s.item, 1] for s in v["take"]], lambda i: self.do("take", "", i)))


def _trade_groups(self):
    """Ticaret: çantadan tüccara sürüklemek yığını satar, tüccardan çantaya sürüklemek bir tane satın alır."""
    g = self.game

    def stock():
        return [list(q[:2]) if q[1] > 0 else None for q in (self.npc.d.get("stock") or [])]

    def sell(i):
        self.sel, self.bsel = i, None
        self._sell(999)
    return (TapGroup(self, self.slots, lambda: g.inventory.slots, sell), TapGroup(self, self.buy_slots, stock, self._buy))


def install():
    """Sürüklemeyi bütün eşya kutulu pencerelere bağlar."""
    from . import equip38, panels, v1042_sefer, v1043_pets
    VehiclePanel.drag_groups = _vehicle_groups
    panels.ChestPanel = ChestPanel
    ChestPanel.drag_groups = _chest_groups
    E = equip38.EquipmentWindow
    E.drag_groups = lambda self: (EquipGroup(self, list(self.slots.values())),)
    v1043_pets.install()
    for n in dir(v1042_sefer):
        c = getattr(v1042_sefer, n)
        if isinstance(c, type) and "do" in c.__dict__ and "build_tab" in c.__dict__:
            c.drag_groups = _sefer_groups
            attach(c)
    from .panels4 import TradePanel
    TradePanel.drag_groups = _trade_groups
    for c in (InventoryPanel, KitWindow, VehiclePanel, ChestPanel, E, TradePanel):
        attach(c)
