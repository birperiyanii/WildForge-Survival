"""Envanter, üretim, sandık, duraklatma ve ölüm pencereleri."""

from kivy.clock import Clock
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.gridlayout import GridLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.modalview import ModalView
from kivy.uix.scrollview import ScrollView
from kivy.uix.widget import Widget

from game.items import ITEMS, CATEGORY_NAMES
from game.recipes import STATIONS, MAX_QUEUE
from game.equipment import RARITY
from game.game_state import HOTBAR
from .hud import SlotView, flat_button, PANEL_BORDER, TEXT_LIGHT
from .sprites import ui_path

GOLD_TXT = (1.0, 0.86, 0.45, 1)


def panel_bg_(w):
    from .hud import panel_bg
    return panel_bg(w, "ui_panel_dark")


def title_label(text):
    return Label(text=text, font_size=sp(20), bold=True, size_hint_y=None, height=dp(36), color=GOLD_TXT,
                 outline_width=2, outline_color=(0.12, 0.07, 0.03, 1), markup=True)


class BasePanel(ModalView):
    """Bütün pencerelerin ortak pixel art çerçevesi (koyu ahşap)."""

    def __init__(self, screen, **kw):
        kw.setdefault("size_hint", (0.92, 0.9))
        kw.setdefault("auto_dismiss", False)
        super().__init__(background=ui_path("ui_panel_wood"), border=PANEL_BORDER,
                         background_color=(1, 1, 1, 1), overlay_color=(0, 0, 0, 0.55), **kw)
        self.screen = screen
        self.game = screen.game
        # v1.0.0.3.4: içerik bir çerçeveye konur; küçük kırmızı Kapat (X) bu çerçevenin sağ üst köşesine sabitlenir.
        from kivy.uix.floatlayout import FloatLayout as _FL
        self._frame = _FL()
        super().add_widget(self._frame)
        self._close_btn = None
        self.root_box = BoxLayout(orientation="vertical", padding=(dp(22), dp(18)), spacing=dp(8))
        self.add_widget(self.root_box)

    def add_widget(self, widget, *args, **kwargs):
        frame = getattr(self, "_frame", None)
        if frame is not None and widget is not frame:
            return frame.add_widget(widget, *args, **kwargs)
        return super().add_widget(widget, *args, **kwargs)

    def remove_widget(self, widget, *args, **kwargs):
        frame = getattr(self, "_frame", None)
        if frame is not None and widget.parent is frame:
            return frame.remove_widget(widget, *args, **kwargs)
        return super().remove_widget(widget, *args, **kwargs)

    def corner_close(self):
        """Sağ üst köşede küçük Kapat; her pencerede bir tane."""
        if self._close_btn is None:
            from ui.sidepanel import close_button
            self._close_btn = close_button(self.dismiss, size=42)
            self._close_btn.pos_hint = {"right": 0.992, "top": 0.985}
            self._frame.add_widget(self._close_btn)
        return self._close_btn

    def close_row(self, extra=()):
        """Eski alt satır: ek düğmeler burada kalır, Kapat sağ üst köşeye taşındı."""
        self.corner_close()
        row = BoxLayout(size_hint_y=None, height=dp(48) if extra else 0, spacing=dp(8))
        for b in extra:
            row.add_widget(b)
        return row


# ---------------------------------------------------------------- envanter
class InventoryPanel(BasePanel):
    """v0.3.2 çanta: 6×6 ızgara + altta 9 yuvalı hızlı erişim çubuğu; kullan, böl, bırak, sil, sırala, üret.
    Bir eşyaya dokun = seç; başka yuvaya dokun = taşı / birleştir / yer değiştir."""

    # v0.5.1: görsel 1 piksel piksel ölçüldü (1344×756 görselde pencere 1260×716). Bütün öğeler bu tasarım
    # koordinatlarında (pencerenin sol üstüne göre, piksel) tanımlıdır ve pencereye tek bir ölçekle sığdırılır:
    # oranlar her ekranda görseldekiyle aynı kalır.
    DW, DH = 1260.0, 716.0
    SLOT, PITCH, X0 = 72, 81, 27
    EQ_Y, EQ_LY = (59, 159), (143, 243)
    INV_Y = (260, 341, 422, 503)
    BAR_LY, BAR_Y = 599, 627

    def __init__(self, screen, **kw):
        from kivy.core.window import Window as _W
        from .theme import ui_k
        h = min(_W.height * 716 / 756.0, _W.width * (1260 / 1344.0) * 716 / 1260.0) * ui_k()
        kw.setdefault("size_hint", (None, None))    # pencere görseldeki orana sahip (geniş ekranda boş kenar yok)
        kw.setdefault("size", (h * 1260 / 716.0, h))
        super().__init__(screen, **kw)
        from kivy.uix.floatlayout import FloatLayout
        from game.equipment import EQUIP_SLOTS, SLOT_NAMES
        from ui.theme import IconButton
        self.remove_widget(self.root_box)
        self.root_box = BoxLayout()                # eski kodla uyum (kullanılmaz)
        self.sel = None
        self.confirm_del = False
        self.design = FloatLayout()
        self.add_widget(self.design)
        self.items = []                            # (widget, (x, y, w, h), yazı boyu ya da None)

        def put(w, rect, fs=None):
            self.design.add_widget(w)
            self.items.append((w, rect, fs))
            return w
        self.eq_lbl = put(Label(text="", markup=True, color=GOLD_TXT, halign="left", valign="middle", bold=True),
                          (26, 14, 420, 40), 22)
        from ui.sidepanel import close_button
        put(close_button(self.dismiss), (1182, 10, 48, 48))      # v1.0.0.3.4: küçük kırmızı Kapat (X), sağ üst
        # geri bildirim satırı görselde yok: nesne korunur (testler/iç durum) ama ekranda gösterilmez
        self.status = Label(text="", markup=True)
        self.info = self.status
        self.eq_slots = {}
        for i, k in enumerate(EQUIP_SLOTS):                # v1.0.0.3.4: 9×2 (18 yuva), çanta ızgarasıyla hizalı
            r, c = divmod(i, 9)
            sv = SlotView(screen.sprites)
            sv.eq = k
            sv.bind(on_release=self._tap_eq)
            put(sv, (self.X0 + c * self.PITCH, self.EQ_Y[r], self.SLOT, self.SLOT))
            put(Label(text=SLOT_NAMES[k], color=(0.92, 0.84, 0.66, 1), halign="center", valign="middle",
                      shorten=True, shorten_from="right"),
                (self.X0 + c * self.PITCH - 4, self.EQ_LY[r] - 11, self.SLOT + 8, 22), 14)
            self.eq_slots[k] = sv
        self.slots = []
        inv_n = self.game.inventory.size
        for j, i in enumerate(range(HOTBAR, inv_n)):
            r, c = divmod(j, 9)
            sv = SlotView(screen.sprites, index=i)
            sv.bind(on_release=self._tap)
            put(sv, (self.X0 + c * self.PITCH, self.INV_Y[r], self.SLOT, self.SLOT))
            self.slots.append(sv)
        self.bar_lbl = put(Label(text="Hızlı erişim çubuğu", color=(0.95, 0.86, 0.62, 1), bold=True,
                                 halign="center", valign="middle"),
                           (self.X0, self.BAR_LY - 14, 9 * self.PITCH - 9, 28), 19)
        for i in range(HOTBAR):
            sv = SlotView(screen.sprites, index=i)
            sv.bind(on_release=self._tap)
            put(sv, (self.X0 + i * self.PITCH, self.BAR_Y, self.SLOT, self.SLOT))
            self.slots.append(sv)
        self.grid = type("G", (), {"cols": 9})()   # eski testlerle uyum: çanta ızgarası 9 sütun
        put(Label(text="[b]Üretim[/b]", markup=True, color=GOLD_TXT, halign="center", valign="middle"),
            (868, 12, 262, 44), 28)
        from .craftui import CraftBrowser
        self.craft = put(CraftBrowser(self, compact=True), (768, 62, 463, 458))
        # v1.0.0.3.4: üretim kuyruğu çantada da görünür (simge + kalan süre); bitince eşya hemen yuvaya düşer
        self.q_strip = put(BoxLayout(spacing=4), (768, 524, 463, 30))
        self._q_sig = None
        self.btn_use = flat_button("Kullan")
        self.btn_use.bind(on_release=self._use)
        self.btn_split = flat_button("Böl", style="wood")
        self.btn_split.bind(on_release=self._split)
        self.btn_drop = flat_button("1 Bırak", style="wood")
        self.btn_drop.bind(on_release=lambda *a: self._drop(1))
        self.btn_drop_all = flat_button("Hepsini Bırak", style="wood")
        self.btn_drop_all.bind(on_release=lambda *a: self._drop(999))
        self.btn_del = flat_button("Sil", style="red")
        self.btn_del.bind(on_release=self._delete)
        # v1.0.0.3.4: 5 işlem düğmesi 3 + 2 düzende, yazılar sığar (Hepsini Bırak iki satıra bölünmez)
        for i, b in enumerate((self.btn_use, self.btn_split, self.btn_drop)):
            put(b, (768 + i * 157, 560, 149, 50), 19)
        for i, b in enumerate((self.btn_drop_all, self.btn_del)):
            put(b, (768 + i * 236, 620, 228, 50), 19)
        self.design.bind(pos=self._fit, size=self._fit)
        self.refresh()
        self._tick_ev = Clock.schedule_interval(self._tick, 0.2)
        self.bind(on_dismiss=lambda *a: self._tick_ev.cancel())

    def _tick(self, dt):
        """Üretim bitince ya da eşya değişince çanta kendini yeniler (eski: elle kapatıp açmak gerekiyordu,
        bu yüzden Üret'e tekrar basılıp fazladan üretim yapılıyordu)."""
        g = self.game
        sig = (g.inventory.version, tuple(r for r, _ in g.craft_queue),
               tuple(int(t * 2) for _, t in g.craft_queue[:1]))
        if sig != self._q_sig:
            changed = self._q_sig is None or sig[:2] != self._q_sig[:2]
            self._q_sig = sig
            if changed:
                self.refresh()
            self._draw_queue()

    def _draw_queue(self):
        g = self.game
        box = self.q_strip
        box.clear_widgets()
        k = getattr(self, "_k", 1.0)
        if not g.craft_queue:
            box.add_widget(Label(text="Üretim kuyruğu boş", color=(0.85, 0.78, 0.62, 1), font_size=15 * k,
                                 halign="left", valign="middle", text_size=(440 * k, 30 * k)))
            return
        for i, (rid, t) in enumerate(g.craft_queue[:8]):
            r = g.recipe_by_id.get(rid)
            if r:
                box.add_widget(Image(texture=self.screen.sprites.icon(r["out"]), size_hint_x=None,
                                     width=28 * k, fit_mode="contain"))
            if i == 0:
                box.add_widget(Label(text="[color=f0c860]%.1f sn[/color]" % max(0.0, t), markup=True,
                                     size_hint_x=None, width=64 * k, font_size=15 * k))
        box.add_widget(Label(text="%d/%d" % (len(g.craft_queue), MAX_QUEUE), color=(0.85, 0.78, 0.62, 1),
                             font_size=14 * k))

    def _fit(self, *a):
        """Tasarım koordinatlarını pencereye tek ölçekle (orantı bozulmadan) yerleştirir."""
        d = self.design
        if d.width < 10:
            return
        k = min(d.width / self.DW, d.height / self.DH)
        self._k = k
        ox = d.x + (d.width - self.DW * k) / 2
        oy = d.y + (d.height - self.DH * k) / 2
        ts = 1.0
        try:
            ts = self.screen.app.settings.get("text_scale", 1.0)
        except Exception:
            pass
        for w, (x, y, ww, hh), fs in self.items:
            w.size_hint = (None, None)
            w.size = (ww * k, hh * k)
            w.pos = (ox + x * k, oy + (self.DH - y - hh) * k)
            if fs and hasattr(w, "font_size"):
                w.font_size = fs * k * ts
            if isinstance(w, Label):
                w.text_size = w.size
                w.valign = "middle"
                if isinstance(w, Button):
                    w.halign = "center"
            if hasattr(w, "font_scale") and not isinstance(w, Label):
                w.font_scale = ts
        self.craft.apply_scale(k * ts)

    def _build(self, *a):
        scr = self.screen
        self.dismiss()
        Clock.schedule_once(lambda dt: scr.toggle_build(), 0.1)

    def on_crafted(self):
        self.refresh()

    def _note(self, before):
        """Oyunun verdiği geri bildirim (ör. 'Aç değilim') pencerenin içinde de görünsün."""
        g = self.game
        if len(g.messages) and (not before or g.messages[-1] is not before):
            self.status.text = g.messages[-1][0]

    def _last(self):
        return self.game.messages[-1] if self.game.messages else None

    def _tap_eq(self, sv):
        if getattr(self, "_suppress", False):
            return
        g = self.game
        k = sv.eq
        if k == "bag" and self.sel is None and g.equipment.get("bag"):
            SatchelPanel(self.screen, g.equipment["bag"]).open()
            return
        before = self._last()
        if self.sel is not None and g.inventory.slots[self.sel]:
            it = g.inventory.slots[self.sel][0]
            if g.equip_slot_for(it) is None:
                self.status.text = "%s kuşanılamaz." % ITEMS[it]["name"]
            elif g.equip_slot_for(it, k) is None:
                from game.equipment import SLOT_NAMES
                self.status.text = "%s, %s yuvasına takılamaz." % (ITEMS[it]["name"], SLOT_NAMES[k])
                self.refresh()
                return
            else:
                g.equip(self.sel, k)
                self.sel = None
        elif g.equipment.get(k):
            g.unequip(k)
        else:
            from game.equipment import SLOT_NAMES
            self.status.text = "%s yuvası boş: çantadan bir eşya seçip bu yuvaya dokun." % SLOT_NAMES[k]
            self.refresh()
            return
        self._note(before)
        self.refresh()

    # ---------------------------------------------------------------- v0.5.1 sürükle-bırak
    def _slot_at(self, x, y):
        for sv in list(self.slots) + list(self.eq_slots.values()):
            if sv.collide_point(x, y) and sv.get_root_window() is not None:
                return sv
        return None

    def on_touch_down(self, t):
        sv = self._slot_at(*t.pos)
        self._drag = None
        if sv is not None:
            has = (self.game.inventory.slots[sv.index] if getattr(sv, "eq", None) is None
                   else self.game.equipment.get(sv.eq))
            if has:
                self._drag = {"src": sv, "uid": t.uid, "x0": t.x, "y0": t.y, "on": False, "ghost": None}
        return super().on_touch_down(t)

    def on_touch_move(self, t):
        d = getattr(self, "_drag", None)
        if d and t.uid == d["uid"]:
            if not d["on"] and abs(t.x - d["x0"]) + abs(t.y - d["y0"]) > dp(14):
                d["on"] = True
                src = d["src"]
                src.state = "normal"
                from kivy.graphics import Color as _C, Rectangle as _R
                gh = Widget(size_hint=(None, None), size=src.size)
                with gh.canvas:
                    _C(1, 1, 1, 0.85)
                    gh._r = _R(texture=src._icon.texture, size=(src.width * 0.8, src.height * 0.8))
                gh.bind(pos=lambda w, v: setattr(w._r, "pos", (w.x + w.width * 0.1, w.y + w.height * 0.1)))
                self.add_widget(gh)
                d["ghost"] = gh
            if d["on"]:
                d["ghost"].center = t.pos
                return True
        return super().on_touch_move(t)

    def on_touch_up(self, t):
        d = getattr(self, "_drag", None)
        if d and t.uid == d["uid"] and d["on"]:
            self._drag = None
            if d["ghost"] is not None:
                self.remove_widget(d["ghost"])
            self._suppress = True
            Clock.schedule_once(lambda dt: setattr(self, "_suppress", False), 0)
            self.drop_drag(d["src"], self._slot_at(*t.pos))
            if t.grab_current is not None:
                return True
            super().on_touch_up(t)
            return True
        self._drag = None
        return super().on_touch_up(t)

    def drop_drag(self, src, dst):
        """Sürüklenen eşyayı bırakır: çanta↔çanta (taşı/birleştir/yer değiştir), çanta→ekipman (kuşan),
        ekipman→çanta (çıkar)."""
        g = self.game
        inv = g.inventory
        self.sel = None
        if dst is None or dst is src:
            self.refresh()
            return False
        se, de = getattr(src, "eq", None), getattr(dst, "eq", None)
        before = self._last()
        if se is None and de is None:
            inv.swap(src.index, dst.index)
            self.screen.app.play("place")
        elif se is None and de is not None:
            it = inv.slots[src.index][0]
            if g.equip_slot_for(it, de) is None:
                from game.equipment import SLOT_NAMES
                self.status.text = "%s, %s yuvasına takılamaz." % (ITEMS[it]["name"], SLOT_NAMES[de])
                self.refresh()
                return False
            g.equip(src.index, de)
        elif se is not None and de is None:
            g.unequip(se)
        else:
            self.refresh()
            return False
        self._note(before)
        self.refresh()
        return True

    def _tap(self, slot):
        if getattr(self, "_suppress", False):
            return
        i = slot.index
        inv = self.game.inventory
        self.confirm_del = False
        self.status.text = ""
        if self.sel is not None and self.sel != i:
            inv.swap(self.sel, i)      # seçili eşyayı bu yuvaya taşı / birleştir / yer değiştir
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
            self.status.text = "Önce çantadan bir eşyaya dokunarak seç."
            return True
        return False

    def _split(self, *a):
        if self._need_sel():
            return
        if self.game.inventory.slots[self.sel][1] < 2:
            self.status.text = "Bölmek için en az 2 eşya gerekli."
            return
        j = self.game.inventory.split(self.sel)
        self.status.text = "Yığın ikiye bölündü." if j is not None else "Bölmek için boş bir yuva gerekli."
        self.refresh()

    def _sort(self, *a):
        self.game.inventory.sort(start=HOTBAR)   # hızlı erişim çubuğu korunur
        self.sel = None
        self.refresh()

    def _use(self, *a):
        if self._need_sel():
            return
        before = self._last()
        self.game.use_slot(self.sel)
        self._note(before)
        if not self.game.inventory.slots[self.sel]:
            self.sel = None
        self.refresh()

    def _drop(self, n):
        if self._need_sel():
            return
        k = min(n, self.game.inventory.slots[self.sel][1])
        self.game.drop_slot(self.sel, n)
        self.status.text = "%d eşya yere bırakıldı." % k
        if not self.game.inventory.slots[self.sel]:
            self.sel = None
        self.refresh()

    def _delete(self, *a):
        if self._need_sel():
            return
        if not self.confirm_del:
            self.confirm_del = True          # yanlışlıkla silmeye karşı ikinci dokunuş
            self.status.text = "Silmek için Sil'e bir kez daha dokun."
            self.refresh()
            return
        self.game.destroy_slot(self.sel)
        self.status.text = "Eşya silindi."
        self.sel = None
        self.confirm_del = False
        self.refresh()

    def _craft(self, *a):
        scr = self.screen
        self.dismiss()
        Clock.schedule_once(lambda dt: scr.open_panel(CraftPanel(scr)), 0.12)

    def refresh(self):
        inv = self.game.inventory
        for s in self.slots:
            s.set(inv.slots[s.index], selected=(s.index == self.sel),
                  highlight=(s.index == self.game.hotbar_index and self.sel is None))
        self.btn_del.text = "Emin misin? Sil" if self.confirm_del else "Sil"
        if self.sel is not None and inv.slots[self.sel]:
            it, n = inv.slots[self.sel][:2]
            d = ITEMS[it]
            extra = []
            if d.get("food"):
                extra.append("Açlık +%d" % d["food"])
            if d.get("water"):
                extra.append("Susuzluk +%d" % d["water"])
            if d.get("damage"):
                extra.append("Hasar %d" % d["damage"])
            slot = inv.slots[self.sel]
            if len(slot) > 2:
                extra.append("Dayanıklılık %d/%d" % (slot[2], d["durability"]))
            if not self.status.text or self.status.text.startswith("[b]"):
                self.status.text = "[b]%s[/b] x%d  [color=d8ccb0]%s[/color]" % (
                    d["name"], n, " · ".join(extra) or CATEGORY_NAMES.get(d["cat"], ""))
        elif not self.status.text:
            self.status.text = "[color=d8ccb0]Eşyaya dokun: seç. Başka yuvaya dokun: taşı. Ekipman yuvasına: kuşan.[/color]"
        # v0.4.1: düğmeler hiç kapanmaz (soluk görünüp 'çalışmıyor' sanılmasın); seçim yoksa açıklama verir
        g = self.game
        target = g.equip_slot_for(inv.slots[self.sel][0]) if self.sel is not None and inv.slots[self.sel] else None
        for k, sv in self.eq_slots.items():
            sv.set(g.equipment.get(k), selected=(k == target))
        self.eq_lbl.text = "Ekipman  ·  Savunma %.1f" % g.defense()
        if hasattr(self, "craft") and getattr(self.craft, "_inv_v", None) != (inv.version, len(g.craft_queue)):
            self.craft._inv_v = (inv.version, len(g.craft_queue))      # yalnızca eşyalar değişince yeniden kur
            self.craft.refresh()


# ---------------------------------------------------------------- üretim
class CraftPanelOld(BasePanel):
    """Üretim. Bir istasyonla etkileşince o istasyonun tarifleri açılır (v0.3.0)."""
    FORGE = ("anvil", "leather_bench", "crystal_table")

    def __init__(self, screen, station=None, **kw):
        super().__init__(screen, **kw)
        self.station = station if station in STATIONS else None
        self.filter = self.station if self.station else "ok"
        head = BoxLayout(size_hint_y=None, height=dp(34), spacing=dp(6))
        self.title = Label(text="Üretim", font_size=sp(17), bold=True, markup=True, size_hint_x=0.42,
                           halign="left", valign="middle")
        self.title.bind(size=lambda l, s: setattr(l, "text_size", s))
        head.add_widget(self.title)
        self.tabs = {}
        tabs = [("ok", "Üretilebilir"), (None, "El ile"), ("near", "Yakındakiler"), ("all", "Tümü")]
        if self.station:
            tabs.insert(0, (self.station, STATIONS[self.station]["name"]))
        for key, text in tabs:
            b = flat_button(text, style="wood", font_size=sp(12))
            b.bind(on_release=lambda btn, k=key: self._set_filter(k))
            head.add_widget(b)
            self.tabs[key] = b
        self.root_box.add_widget(head)
        body = BoxLayout(spacing=dp(10))
        sv = ScrollView()
        self.list = GridLayout(cols=1, spacing=dp(6), size_hint_y=None)
        self.list.bind(minimum_height=self.list.setter("height"))
        sv.add_widget(self.list)
        body.add_widget(sv)
        qbox = BoxLayout(orientation="vertical", size_hint_x=0.28, spacing=dp(4))
        qbox.add_widget(Label(text="[b]Üretim kuyruğu[/b]", markup=True, size_hint_y=None, height=dp(24)))
        self.queue_box = BoxLayout(orientation="vertical", spacing=dp(4))
        qbox.add_widget(self.queue_box)
        body.add_widget(qbox)
        self.root_box.add_widget(body)
        extra = []
        if self.game.rules["creative"]:
            sup = flat_button("Malzeme Kutusu", style="wood")
            sup.bind(on_release=lambda *a: (self.game.creative_supply(), self.refresh()))
            extra.append(sup)
        if self.station in self.FORGE:
            fb = flat_button("Geliştir / Tamir", style="green")
            fb.bind(on_release=lambda *a: self._forge())
            extra.append(fb)
        self.root_box.add_widget(self.close_row(tuple(extra)))
        self._qsig = None
        self.refresh()
        from kivy.clock import Clock
        self._ev = Clock.schedule_interval(self._tick, 0.2)
        self.bind(on_dismiss=lambda *a: self._ev.cancel())

    def _forge(self):
        screen, st = self.screen, self.station
        self.dismiss()
        from kivy.clock import Clock
        from .panels3 import ForgePanel
        Clock.schedule_once(lambda dt: screen.open_panel(ForgePanel(screen, st)), 0.05)

    def _set_filter(self, key):
        self.filter = key
        self.refresh()

    def _tick(self, dt):
        sig = tuple(r for r, _ in self.game.craft_queue)
        if sig != self._qsig:
            self.refresh()           # bir üretim bittiğinde liste ve sayılar yenilenir
        else:
            self._refresh_queue()

    def refresh(self):
        g = self.game
        here = self.station and g.near_station(self.station)
        name = STATIONS[self.station]["name"] if self.station else "Üretim"
        self.title.text = "%s  [size=12sp][color=%s]%s[/color][/size]" % (
            name, "88ee88" if (here or not self.station) else "aaaaaa",
            "" if not self.station else ("yakında" if here else "uzakta"))
        for k, b in self.tabs.items():
            nm = "ui_btn" if k == self.filter else "ui_btn_wood"
            b.background_normal = ui_path(nm)
            b.background_down = ui_path(nm + "_down")
        self.list.clear_widgets()
        inv = g.inventory
        order = {"ok": 0, "queue": 1, "materials": 2, "station": 3, "locked": 9}
        rows = []
        near_cache = {}
        for r in g.recipes:
            status = g.craft_status(r["id"])
            if status == "locked":
                continue                 # gizli tarif: keşif, parşömen ya da boss ile öğrenilir
            f = self.filter
            if f == "ok" and status != "ok":
                continue
            if f == "near":
                st = r["station"]
                if st not in near_cache:
                    near_cache[st] = g.near_station(st)
                if st is None or not near_cache[st]:
                    continue
            elif f not in ("ok", "all") and r["station"] != f:
                continue
            rows.append((order[status], r, status))
        rows.sort(key=lambda x: (x[0], x[1]["station"] or ""))
        for _, r, status in rows[:70]:          # mobil bellek/performans sınırı
            row = BoxLayout(size_hint_y=None, height=dp(58), spacing=dp(8), padding=(dp(4), dp(2)))
            icon = SlotView(self.screen.sprites, size_hint_x=None, width=dp(52))
            icon.set([r["out"], r["n"]], highlight=(status == "ok"))
            row.add_widget(icon)
            parts = []
            for it, n in r["needs"].items():
                have = inv.count(it)
                col = "88ee88" if have >= n else "ff7777"
                parts.append("[color=%s]%s %d/%d[/color]" % (col, ITEMS[it]["name"], have, n))
            station = STATIONS[r["station"]]["name"]
            st_col = "88ee88" if g.near_station(r["station"]) else "ff9955"
            info = ITEMS[r["out"]]
            rar = RARITY[info.get("rarity", 0)]
            rc = "%02x%02x%02x" % tuple(int(c * 255) for c in rar["color"])
            stat = ""
            if info.get("damage") and info["cat"] == "weapon":
                stat = " · Hasar %g" % info["damage"]
            elif info.get("defense"):
                stat = " · Savunma %g" % info["defense"]
            lbl = Label(text="[b][color=%s]%s[/color][/b]%s  [size=12sp][color=%s]%s[/color] · %.1f sn%s[/size]\n%s" % (
                rc, info["name"], " x%d" % r["n"] if r["n"] > 1 else "", st_col, station,
                r.get("time", 1), stat, "   ".join(parts)),
                markup=True, font_size=sp(13), halign="left", valign="middle")
            lbl.bind(size=lambda l, s: setattr(l, "text_size", s))
            lbl.color = (1, 1, 1, 1) if status == "ok" else (0.75, 0.75, 0.75, 1)
            row.add_widget(lbl)
            b = flat_button("Üret", size_hint_x=None, width=dp(84))
            b.disabled = status != "ok"
            b.bind(on_release=lambda btn, rid=r["id"]: self._craft(rid))
            row.add_widget(b)
            self.list.add_widget(row)
        if not rows:
            self.list.add_widget(Label(text="Bu sekmede tarif yok. Malzemeleri ya da istasyonu kontrol et.",
                                       size_hint_y=None, height=dp(40), color=(0.8, 0.8, 0.8, 1)))
        self._qsig = tuple(r for r, _ in g.craft_queue)
        self._build_queue()

    def _build_queue(self):
        self.queue_box.clear_widgets()
        self._qlabels = []
        for i, (rid, left) in enumerate(self.game.craft_queue):
            row = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(4))
            lbl = Label(font_size=sp(13), markup=True, halign="left", valign="middle")
            lbl.bind(size=lambda l, s: setattr(l, "text_size", s))
            row.add_widget(lbl)
            x = flat_button("X", style="red", size_hint_x=None, width=dp(40))
            x.bind(on_release=lambda btn, idx=i: self._cancel(idx))
            row.add_widget(x)
            self.queue_box.add_widget(row)
            self._qlabels.append(lbl)
        if not self.game.craft_queue:
            self.queue_box.add_widget(Label(text="Boş", color=(0.7, 0.7, 0.7, 1), size_hint_y=None, height=dp(30)))
        self.queue_box.add_widget(Widget())
        self._refresh_queue()

    def _refresh_queue(self):
        for lbl, (rid, left) in zip(getattr(self, "_qlabels", []), self.game.craft_queue):
            total = self.game.recipe_by_id[rid].get("time", 1)
            pct = int(100 * (1 - max(0, left) / total))
            lbl.text = "%s  [color=ffdd66]%%%d[/color]" % (ITEMS[self.game.recipe_by_id[rid]["out"]]["name"], pct)

    def _craft(self, rid):
        self.game.craft(rid)
        self.refresh()

    def _cancel(self, idx):
        self.game.cancel_craft(idx)
        self.refresh()


# ---------------------------------------------------------------- sandık
class SatchelPanel(BasePanel):
    """Deri kesenin kendisiyle taşınan 4×6 kişisel yuvası."""
    def __init__(self, screen, equipped_bag, **kw):
        super().__init__(screen, **kw)
        from game.inventory import Inventory
        self.bag = equipped_bag
        if len(self.bag) > 3 and isinstance(self.bag[3], dict):
            meta = self.bag[3]
        else:
            meta = {"storage": [None] * 24}
            if len(self.bag) > 3:
                self.bag[3] = meta
            else:
                self.bag.append(meta)
        self.storage = meta.get("storage")
        if not isinstance(self.storage, list):
            self.storage = [None] * 24
        self.storage = (self.storage + [None] * 24)[:24]
        meta["storage"] = self.storage
        self.bag_inv = Inventory(24)
        self.bag_inv.slots = self.storage
        self.root_box.add_widget(title_label("Deri Kese — 4×6 özel envanter"))
        body = BoxLayout(spacing=dp(12))
        left = BoxLayout(orientation="vertical")
        left.add_widget(Label(text="Envanter", size_hint_y=None, height=dp(22), bold=True))
        self.player_grid = GridLayout(cols=9, spacing=dp(4))
        left.add_widget(self.player_grid)
        right = BoxLayout(orientation="vertical")
        right.add_widget(Label(text="Kese", size_hint_y=None, height=dp(22), bold=True))
        self.bag_grid = GridLayout(cols=6, rows=4, spacing=dp(4))
        right.add_widget(self.bag_grid)
        body.add_widget(left)
        body.add_widget(right)
        self.root_box.add_widget(body)
        self.root_box.add_widget(self.close_row())
        self.player_slots, self.bag_slots = [], []
        for i in range(self.game.inventory.size):
            slot = SlotView(screen.sprites, index=i)
            slot.bind(on_release=self._to_bag)
            self.player_grid.add_widget(slot)
            self.player_slots.append(slot)
        for i in range(24):
            slot = SlotView(screen.sprites, index=i)
            slot.bind(on_release=self._to_player)
            self.bag_grid.add_widget(slot)
            self.bag_slots.append(slot)
        self.bind(on_dismiss=lambda *a: self._save())
        self.refresh()
        self._refresh_ev = Clock.schedule_interval(self._refresh_live, 0.35) if hasattr(self.game, "session") else None
        self.bind(on_dismiss=lambda *a: self._refresh_ev.cancel() if self._refresh_ev else None)

    def _save(self):
        bag = self.game.equipment.get("bag") or self.bag
        if len(bag) > 3 and isinstance(bag[3], dict):
            bag[3]["storage"] = self.storage

    def _refresh_live(self, dt):
        bag = self.game.equipment.get("bag")
        if bag and len(bag) > 3 and isinstance(bag[3], dict):
            storage = bag[3].get("storage")
            if isinstance(storage, list):
                self.storage = (storage + [None] * 24)[:24]
                self.bag_inv.slots = self.storage
                self.bag = bag
        self.refresh()

    def _to_bag(self, slot):
        if hasattr(self.game, "session"):
            self.game.transfer_satchel("to_bag", slot.index)
            return
        if self.game.inventory.transfer_slot_to(slot.index, self.bag_inv) == 0 and self.game.inventory.slots[slot.index]:
            self.game.msg("Kese dolu.", 1.5)
        self.refresh()

    def _to_player(self, slot):
        if hasattr(self.game, "session"):
            self.game.transfer_satchel("to_inventory", slot.index)
            return
        if self.bag_inv.transfer_slot_to(slot.index, self.game.inventory) == 0 and self.bag_inv.slots[slot.index]:
            self.game.msg("Envanter dolu.", 1.5)
        self.refresh()

    def refresh(self):
        for slot in self.player_slots:
            slot.set(self.game.inventory.slots[slot.index])
        for slot in self.bag_slots:
            slot.set(self.bag_inv.slots[slot.index])


class ChestPanel(BasePanel):
    def __init__(self, screen, chest, **kw):
        super().__init__(screen, **kw)
        self.chest = chest
        self.chest_inv = self.game.chest_inventory(chest)
        self.root_box.add_widget(title_label("Sandık  —  dokunduğun yığın karşı tarafa aktarılır"))
        body = BoxLayout(spacing=dp(16))
        left = BoxLayout(orientation="vertical")
        left.add_widget(Label(text="Envanterin", size_hint_y=None, height=dp(22), bold=True))
        self.player_scroll = ScrollView(do_scroll_x=False, bar_width=dp(4))
        self.pgrid = GridLayout(cols=9, spacing=dp(4), size_hint_y=None)
        self.pgrid.bind(minimum_height=self.pgrid.setter("height"))
        self.player_scroll.add_widget(self.pgrid)
        left.add_widget(self.player_scroll)
        right = BoxLayout(orientation="vertical", size_hint_x=0.55)
        right.add_widget(Label(text="Sandık (12 yuva)", size_hint_y=None, height=dp(22), bold=True))
        self.cgrid = GridLayout(cols=4, rows=3, spacing=dp(5), size_hint_y=None)
        self.cgrid.bind(minimum_height=self.cgrid.setter("height"))
        right.add_widget(self.cgrid)
        right.add_widget(Widget())
        body.add_widget(left)
        body.add_widget(right)
        self.root_box.add_widget(body)
        self.root_box.add_widget(self.close_row())
        self.pslots, self.cslots = [], []
        for i in range(self.game.inventory.size):
            s = SlotView(screen.sprites, index=i, size_hint_y=None, height=dp(58))
            s.bind(on_release=self._to_chest)
            self.pgrid.add_widget(s)
            self.pslots.append(s)
        for i in range(self.chest_inv.size):
            s = SlotView(screen.sprites, index=i, size_hint_y=None, height=dp(68))
            s.bind(on_release=self._to_player)
            self.cgrid.add_widget(s)
            self.cslots.append(s)
        self.bind(on_dismiss=lambda *a: self._save())
        self.refresh()

    def _save(self):
        self.game.store_chest(self.chest, self.chest_inv)
        self.game.open_chest = None

    def _to_chest(self, s):
        if self.game.inventory.transfer_slot_to(s.index, self.chest_inv) == 0 and self.game.inventory.slots[s.index]:
            self.game.msg("Sandık dolu.", 1.5)
        self._save()
        self.game.open_chest = self.chest
        self.refresh()

    def _to_player(self, s):
        if self.chest_inv.transfer_slot_to(s.index, self.game.inventory) == 0 and self.chest_inv.slots[s.index]:
            self.game.msg("Envanter dolu.", 1.5)
        self._save()
        self.game.open_chest = self.chest
        self.refresh()

    def refresh(self):
        for s in self.pslots:
            s.set(self.game.inventory.slots[s.index])
        for s in self.cslots:
            s.set(self.chest_inv.slots[s.index])


# ---------------------------------------------------------------- duraklatma / ölüm
class CampfirePanel(BasePanel):
    def __init__(self, screen, fire, **kw):
        super().__init__(screen, size_hint=(0.5, 0.7), **kw)
        self.fire = fire
        self.root_box.add_widget(title_label("Kamp Ateşi"))
        self.info = Label(text="", font_size=sp(14), halign="center", markup=True)
        self.root_box.add_widget(self.info)
        for text, action in (("Odun Ekle (+90 sn)", "fuel"), ("Et / Balık Pişir", "cook"),
                             ("Su Kaynat (kase su)", "boil"), ("Söndür", "extinguish")):
            b = flat_button(text, size_hint_y=None, height=dp(48))
            b.bind(on_release=lambda btn, a=action: self._do(a))
            self.root_box.add_widget(b)
        self.root_box.add_widget(self.close_row())
        self.bind(on_dismiss=lambda *a: setattr(self.game, "open_campfire", None))
        self.refresh()

    def _do(self, action):
        self.game.campfire_action(self.fire, action)
        self.refresh()

    def refresh(self):
        f = self.fire
        lit = f["state"] == "lit"
        g = self.game
        self.info.text = "%s\nYakıt: %d sn\n\nOdun: %d   Çiğ et: %d   Kase su: %d" % (
            "[color=ffaa44]Yanıyor[/color]" if lit else "[color=aaaaaa]Sönük[/color]",
            f["data"].get("fuel", 0), g.inventory.count("wood"), g.inventory.count("raw_meat"),
            g.inventory.count("bowl_water"))


class StatCard(BoxLayout):
    """Renkli çerçeveli değer kartı (görsel 4): başlık, büyük değer ya da çubuk, alt yazı."""

    def __init__(self, icon, name, value, frac=None, sub="", col=(0.85, 0.75, 0.5), **kw):
        super().__init__(orientation="vertical", padding=(dp(10), dp(6)), spacing=dp(2), **kw)
        from kivy.graphics import Color as _C, Rectangle as _R, Line as _L
        with self.canvas.before:
            _C(0.12, 0.08, 0.05, 0.85)
            self._bg = _R()
            _C(col[0], col[1], col[2], 1)
            self._ln = _L(width=dp(1.6))
        self.bind(pos=self._u, size=self._u)
        top = BoxLayout(size_hint_y=None, height=dp(24), spacing=dp(6))
        ic = Widget(size_hint_x=None, width=dp(22))
        tex = self_icon(icon)
        with ic.canvas:
            _C(1, 1, 1, 1)
            r = _R(texture=tex) if not isinstance(tex, str) else _R(source=tex)
        ic.bind(pos=lambda w, v, r=r: setattr(r, "pos", (w.x, w.center_y - dp(10))),
                size=lambda w, v, r=r: setattr(r, "size", (dp(20), dp(20))))
        top.add_widget(ic)
        lb = Label(text="[b]%s[/b]" % name, markup=True, font_size=sp(15), color=TEXT_LIGHT, halign="left",
                   valign="middle")
        lb.bind(size=lambda l, s_: setattr(l, "text_size", s_))
        top.add_widget(lb)
        self.add_widget(top)
        if frac is not None:
            bar = Widget(size_hint_y=None, height=dp(22))
            with bar.canvas:
                _C(0.08, 0.05, 0.03, 1)
                bg = _R()
                _C(col[0], col[1], col[2], 1)
                fg = _R()
            txt = Label(text="[b]%s[/b]" % value, markup=True, font_size=sp(14), color=(1, 1, 1, 1),
                        outline_width=1, outline_color=(0, 0, 0, 1))

            def lay(w, v, bg=bg, fg=fg, txt=txt):
                bg.pos, bg.size = w.pos, w.size
                fg.pos, fg.size = w.pos, (w.width * max(0.0, min(1.0, frac)), w.height)
                txt.pos, txt.size = w.pos, w.size
            bar.bind(pos=lay, size=lay)
            bar.add_widget(txt)
            self.add_widget(bar)
        else:
            self.add_widget(Label(text="[b]%s[/b]" % value, markup=True, font_size=sp(20), color=TEXT_LIGHT))
            if sub:
                self.add_widget(Label(text=sub, font_size=sp(12), color=(0.85, 0.8, 0.68, 1), size_hint_y=None,
                                      height=dp(16)))

    def _u(self, *a):
        self._bg.pos, self._bg.size = self.pos, self.size
        self._ln.rectangle = (self.x + dp(1), self.y + dp(1), self.width - dp(2), self.height - dp(2))


def self_icon(name):
    """HUD dokusu varsa (kalp, but, damla...) onu, yoksa arayüz simgesini döndürür."""
    try:
        from kivy.app import App
        hud = App.get_running_app().sprites.hud
        if name in hud:
            return hud[name]
    except Exception:
        pass
    return ui_path("ui_ic_" + name)


def section(text):
    return Label(text="[b]%s[/b]" % text, markup=True, font_size=sp(15), color=GOLD_TXT, size_hint_y=None,
                 height=dp(22), halign="left", valign="middle", text_size=(dp(600), None))


class DeathPanel(ModalView):
    """v1.0.0 kullanıcı görseli ve ölçü belgesi (1280×720 referans): parşömen pencere 936×536, başlık 78 yüksek,
    kurdele 648×52, simge + elmaslı ayraç, 3 satır açıklama (satır ~30), bilgi şeridi 784×44, düğmeler 78 yüksek
    (Acımasız: 2 × 374, aralık 36 · diğer modlar: 3 × 248, aralık 20). Bütün ölçüler ekranla orantılı."""
    REF = (172, 92, 936, 536)

    def __init__(self, screen, **kw):
        from kivy.core.window import Window as _W
        from kivy.graphics import Color as _C, Rectangle as _R, BorderImage
        from kivy.uix.floatlayout import FloatLayout
        from kivy.uix.image import Image
        from .theme import IconButton, TITLE_FONT
        from game.modes import MODES
        from .theme import ui_k
        k = min(_W.width / 1280.0, _W.height / 720.0) * ui_k()
        self.k = k
        super().__init__(size_hint=(None, None), size=(936 * k, 536 * k), auto_dismiss=False,
                         background="", background_color=(0, 0, 0, 0), overlay_color=(16 / 255., 10 / 255., 5 / 255., 0.42),
                         **kw)
        self.screen = screen
        g = self.game = screen.game
        over = g.game_over
        ink = (0x3B / 255., 0x23 / 255., 0x11 / 255., 1)
        root = FloatLayout()
        with root.canvas.before:
            _C(1, 1, 1, 1)
            frame = BorderImage(source=ui_path("ui_parchment"), border=(10, 10, 10, 10),
                                display_border=[38 * k] * 4)
        root.bind(pos=lambda w, v: setattr(frame, "pos", w.pos), size=lambda w, v: setattr(frame, "size", w.size))
        self.root_box = root
        self.add_widget(root)

        def place(w, x, y, ww, hh):
            """Referans (1280×720) koordinatları → pencere içi."""
            w.size_hint = (None, None)
            w.size = (ww * k, hh * k)
            w.pos_hint = {"x": (x - self.REF[0]) / float(self.REF[2]),
                          "top": 1 - (y - self.REF[1]) / float(self.REF[3])}
            root.add_widget(w)
            return w
        mname = MODES.get(g.mode, {}).get("name", g.mode)
        if over:
            title, rtxt = "Macera Sona Erdi", "Sebep: %s" % (g.death_cause or "Bilinmeyen")
            lines = ("Acımasız modda ölüm kalıcıdır.", "%d gün hayatta kaldın. Bu dünya silindi." % g.day,
                     "Hiçbir eşya ya da ilerleme yeni koşuya aktarılmaz.")
        elif g.mode == "infinite":
            title, rtxt = "Sonsuz Hayatta Kalma Modu", "Mod: Sonsuz"
            lines = ("Sonsuz hayatta kalma modundasın.", "Ölüm kalıcı değildir, dünyan silinmez.",
                     "Sonsuz günler boyunca keşfet, inşa et ve hayatta kal!")
        else:
            title, rtxt = "Öldün", "Mod: %s" % mname
            lines = ("%s modundasın." % mname, "Ölüm nedeni: %s" % (g.death_cause or "Bilinmeyen"),
                     "Envanterin ve dünyan korunuyor." if g.rules.get("keep_inventory", True)
                     else getattr(g, "corpse_note", "Eşyaların ölüm yerinde."))
        self.title_lbl = place(Label(text=title, font_name=TITLE_FONT, font_size=46 * k, color=(0xB8 / 255., 0x2B / 255., 0x22 / 255., 1),
                                     outline_width=max(2, int(3 * k)), outline_color=(0x24 / 255., 0x0B / 255., 0x08 / 255., 1),
                                     halign="center", valign="middle", shorten=True), 212, 142, 856, 78)
        self.title_lbl.text_size = self.title_lbl.size
        rib = place(Image(source=ui_path("ui_ribbon"), allow_stretch=True, keep_ratio=False), 316, 216, 648, 52)
        rib.texture.mag_filter = "nearest" if rib.texture else None
        self.ribbon_lbl = place(Label(text=rtxt, bold=True, font_size=25 * k, color=(0x4A / 255., 0x2C / 255., 0x14 / 255., 1),
                                      halign="center", valign="middle", shorten=True), 360, 218, 560, 40)
        self.ribbon_lbl.text_size = self.ribbon_lbl.size
        # ayraç: iki çizgi + elmaslar + ortada simge
        div = Widget()
        place(div, 454, 292, 372, 16)
        with div.canvas:
            _C(0x8C / 255., 0x68 / 255., 0x42 / 255., 1)
            l1, l2 = _R(), _R()
            d1, d2 = _R(), _R()
        def upd_div(w, *a):
            cy, gapw = w.center_y, 46 * k
            l1.pos, l1.size = (w.x, cy - k), (w.width / 2 - gapw - 12 * k, 2 * k)
            l2.pos, l2.size = (w.center_x + gapw + 12 * k, cy - k), (w.width / 2 - gapw - 12 * k, 2 * k)
            d1.pos, d1.size = (w.center_x - gapw - 10 * k, cy - 4 * k), (8 * k, 8 * k)
            d2.pos, d2.size = (w.center_x + gapw + 2 * k, cy - 4 * k), (8 * k, 8 * k)
        div.bind(pos=upd_div, size=upd_div)
        upd_div(div)
        if over:
            place(Image(source=ui_path("ui_ic_skull"), allow_stretch=True), 620, 274, 40, 40)
        else:
            place(Image(source=ui_path("ui_ic_heart"), allow_stretch=True), 608, 270, 46, 42)
            place(Image(source=ui_path("ui_ic_infinity"), allow_stretch=True), 636, 292, 40, 26)
        for n, (txt, y) in enumerate(zip(lines, (334, 364, 394))):
            lb = place(Label(text=txt, bold=True, font_size=21 * k,
                             color=(0xA8 / 255., 0x28 / 255., 0x1E / 255., 1) if n == 0 else ink,
                             halign="center", valign="middle", shorten=True), 232, y, 816, 30)
            lb.text_size = lb.size
        self.info_lbls = lines
        # bilgi şeridi
        strip = Widget()
        place(strip, 248, 436, 784, 44)
        with strip.canvas:
            _C(1, 1, 1, 1)
            sb_ = BorderImage(source=ui_path("ui_parch_inset"), border=(4, 4, 4, 4), display_border=[4 * k] * 4)
        def upd_strip(w, *a):
            sb_.pos, sb_.size = w.pos, w.size
        strip.bind(pos=upd_strip, size=upd_strip)
        upd_strip(strip)
        if over:
            place(Image(source=ui_path("ui_ic_medal"), allow_stretch=True), 330, 446, 22, 24)
        self.best_lbl = place(Label(text=self._best_text(over), bold=True, font_size=20 * k, color=ink,
                                    halign="center", valign="middle", shorten=True, markup=True),
                              (358 if over else 256), 436, (660 if over else 768), 44)
        self.best_lbl.text_size = self.best_lbl.size
        # düğmeler
        if over:                                     # v1.0.0.3.4: + hayalet olarak seyirci
            nb = place(IconButton("dash", "Yeni Koşu", kind="green"), 248, 494, 248, 78)
            nb.bind(on_release=lambda *a: self._new_run())
            gb = place(IconButton("eye", "Hayalet Ol", kind="wood"), 516, 494, 248, 78)
            gb.bind(on_release=lambda *a: self._ghost())
            mb = place(IconButton("house", "Ana Menü", kind="red"), 784, 494, 248, 78)
            mb.bind(on_release=lambda *a: self._go())
            self.btn_new_run, self.btn_ghost = nb, gb
        else:
            rb = place(IconButton("sprout", "Yeniden Doğ", kind="green"), 248, 494, 248, 78)
            rb.bind(on_release=lambda *a: self._go())
            sv = place(IconButton("save", "Kaydet", kind="green"), 516, 494, 248, 78)
            sv.bind(on_release=lambda *a: self._save())
            hb = place(IconButton("house", "Ana Menü", kind="green"), 784, 494, 248, 78)
            hb.bind(on_release=lambda *a: self._menu())
            self.btn_respawn, self.btn_save, self.btn_menu = rb, sv, hb
        for b in [w for w in root.children if isinstance(w, IconButton)]:
            b.font_scale = 1.25

    def _best_text(self, over):
        g = self.game
        if over:
            runs = self.screen.app.store.runs() if hasattr(self.screen.app, "store") else []
            if runs:
                b = max(runs, key=lambda r: r.get("days", 0))
                return "En iyi koşu: %d gün (%s) · Arşivde %d koşu" % (b.get("days", 0), b.get("name", "?"), len(runs))
            return "İlk koşun arşive yazıldı."
        cur = g.day - int(g.__dict__.get("stats", {}).get("life_start", 1)) + 1
        best = max(cur, int(g.__dict__.get("stats", {}).get("best_life", 0)))
        return "Mevcut Koşu: %d gün   [color=8c6842]|[/color]   En İyi Koşu: %d gün (%s)" % (
            cur, best, g.world_name or "Dünya")

    def _ghost(self):
        """v1.0.0.3.4 Acımasız: dünyada hayalet olarak, yalnız seyirci dolaş (hiçbir şey değiştirilemez)."""
        self.game.become_ghost()
        self.dismiss()

    def _new_run(self):
        opts = {k: v for k, v in (self.game.options or {}).items() if not k.startswith("_")}
        self.dismiss()
        self.screen.end_adventure()
        self.screen.app.new_brutal_run(opts)

    def _save(self):
        self.screen.save_game()
        self.best_lbl.text = "Dünya kaydedildi."

    def _menu(self):
        self.screen.save_game(quiet=True)
        self.game.respawn()
        self.dismiss()
        self.screen.end_adventure()

    def _go(self):
        if self.game.game_over:
            self.dismiss()
            self.screen.end_adventure()
        else:
            self.game.respawn()
            self.dismiss()


from .pause import PauseMenu  # noqa: E402,F401  (v0.5.1: görsel 2 birebir)
from .healthui import HealthPanel  # noqa: E402,F401  (v0.5.1: görsel 4 birebir)
from .craftpanel import CraftPanel  # noqa: E402,F401  (v0.5.1: referans görsel)
