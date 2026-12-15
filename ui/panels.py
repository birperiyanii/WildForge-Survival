"""Envanter, üretim, sandık, duraklatma ve ölüm pencereleri."""

from kivy.clock import Clock
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.modalview import ModalView
from kivy.uix.scrollview import ScrollView
from kivy.uix.widget import Widget

from game.items import ITEMS, CATEGORY_NAMES
from game.recipes import RECIPES, RECIPE_BY_ID, STATIONS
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
        self.root_box = BoxLayout(orientation="vertical", padding=(dp(22), dp(18)), spacing=dp(8))
        self.add_widget(self.root_box)

    def close_row(self, extra=()):
        row = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(8))
        for b in extra:
            row.add_widget(b)
        close = flat_button("Kapat", style="red")
        close.bind(on_release=lambda *a: self.dismiss())
        row.add_widget(close)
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
        h = min(_W.height * 716 / 756.0, _W.width * (1260 / 1344.0) * 716 / 1260.0)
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
        # geri bildirim satırı görselde yok: nesne korunur (testler/iç durum) ama ekranda gösterilmez
        self.status = Label(text="", markup=True)
        self.info = self.status
        self.eq_slots = {}
        for i, k in enumerate(EQUIP_SLOTS):
            r, c = divmod(i, 9)
            sv = SlotView(screen.sprites)
            sv.eq = k
            sv.bind(on_release=self._tap_eq)
            put(sv, (self.X0 + c * self.PITCH, self.EQ_Y[r], self.SLOT, self.SLOT))
            put(Label(text=SLOT_NAMES[k], color=(0.92, 0.84, 0.66, 1), halign="center", valign="middle"),
                (self.X0 + c * self.PITCH - 4, self.EQ_LY[r] - 11, self.SLOT + 8, 22), 15)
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
        self.craft = put(CraftBrowser(self, compact=True), (768, 62, 463, 468))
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
        self.btn_sort = flat_button("Sırala", style="wood")
        self.btn_sort.bind(on_release=self._sort)
        self.btn_build = IconButton("hammer", "İnşa Et", kind="gold")
        self.btn_build.bind(on_release=self._build)
        self.btn_craft_more = IconButton("anvil", "Üret", kind="green")    # ayrıntılı üretim penceresi
        self.btn_craft_more.bind(on_release=self._craft)
        close = flat_button("Kapat", style="red")
        close.bind(on_release=lambda *a: self.dismiss())
        btns = (self.btn_use, self.btn_split, self.btn_drop, self.btn_drop_all, self.btn_del, self.btn_sort,
                self.btn_build, self.btn_craft_more, close)
        for i, b in enumerate(btns):
            r, c = divmod(i, 3)
            put(b, ((768, 926, 1083)[c], (544, 598, 651)[r], 148, 46), 20 if hasattr(b, "font_size") else None)
        self.design.bind(pos=self._fit, size=self._fit)
        self.refresh()

    def _fit(self, *a):
        """Tasarım koordinatlarını pencereye tek ölçekle (orantı bozulmadan) yerleştirir."""
        d = self.design
        if d.width < 10:
            return
        k = min(d.width / self.DW, d.height / self.DH)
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
        g = self.game
        k = sv.eq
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

    def _tap(self, slot):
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
class CraftPanel(BasePanel):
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
        for r in RECIPES:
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
            total = RECIPE_BY_ID[rid].get("time", 1)
            pct = int(100 * (1 - max(0, left) / total))
            lbl.text = "%s  [color=ffdd66]%%%d[/color]" % (ITEMS[RECIPE_BY_ID[rid]["out"]]["name"], pct)

    def _craft(self, rid):
        self.game.craft(rid)
        self.refresh()

    def _cancel(self, idx):
        self.game.cancel_craft(idx)
        self.refresh()


# ---------------------------------------------------------------- sandık
class ChestPanel(BasePanel):
    def __init__(self, screen, chest, **kw):
        super().__init__(screen, **kw)
        self.chest = chest
        self.chest_inv = self.game.chest_inventory(chest)
        self.root_box.add_widget(title_label("Sandık  —  dokunduğun yığın karşı tarafa aktarılır"))
        body = BoxLayout(spacing=dp(16))
        left = BoxLayout(orientation="vertical")
        left.add_widget(Label(text="Envanterin", size_hint_y=None, height=dp(22), bold=True))
        self.pgrid = GridLayout(cols=6, spacing=dp(5))
        left.add_widget(self.pgrid)
        right = BoxLayout(orientation="vertical", size_hint_x=0.55)
        right.add_widget(Label(text="Sandık (12 yuva)", size_hint_y=None, height=dp(22), bold=True))
        self.cgrid = GridLayout(cols=4, spacing=dp(5))
        right.add_widget(self.cgrid)
        right.add_widget(Widget(size_hint_y=0.33))
        body.add_widget(left)
        body.add_widget(right)
        self.root_box.add_widget(body)
        self.root_box.add_widget(self.close_row())
        self.pslots, self.cslots = [], []
        for i in range(self.game.inventory.size):
            s = SlotView(screen.sprites, index=i)
            s.bind(on_release=self._to_chest)
            self.pgrid.add_widget(s)
            self.pslots.append(s)
        for i in range(self.chest_inv.size):
            s = SlotView(screen.sprites, index=i)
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
class PauseMenu(BasePanel):
    """v0.5.1 (görsel 2): başlık, bilgi şeridi; solda dünya ve karakter kutusu, evcil/karakter/market,
    davet, ses ve parlaklık; sağda büyük Devam Et, Ayarlar, Kaydet / Son Kaydı Yükle, Kaydet ve Ana Menü."""

    def __init__(self, screen, **kw):
        super().__init__(screen, size_hint=(0.8, 0.94), **kw)
        from kivy.clock import Clock as _Clock
        from ui.theme import IconButton, WoodSlider
        g = self.game
        from game.modes import MODES
        self.root_box.padding = (dp(20), dp(10))
        self.root_box.spacing = dp(6)
        self.root_box.add_widget(title_label("Oyun Duraklatıldı"))
        info = Label(markup=True, font_size=sp(14), size_hint_y=None, height=dp(30), color=TEXT_LIGHT)
        info.text = "[b]%s[/b] · %s   ·   Seed: [b]%d[/b]   ·   Keşfedilen bölge: [b]%d[/b] chunk   ·   Bölge: [b]%s[/b]" % (
            g.world_name, MODES[g.mode]["name"], g.seed, len(g.world.explored), g.biome_name())
        info.bind(size=lambda l, s_: setattr(l, "text_size", s_))
        info.halign = "center"
        info.shorten = True
        bar = BoxLayout(size_hint_y=None, height=dp(36), padding=(dp(10), dp(2)))
        panel_bg_(bar)
        bar.add_widget(info)
        self.root_box.add_widget(bar)
        later = lambda f: (lambda: _Clock.schedule_once(lambda dt: f(), 0.15))
        sess = getattr(screen, "session", None)
        client = getattr(g, "is_client", False)
        body = BoxLayout(spacing=dp(12))
        left = BoxLayout(orientation="vertical", spacing=dp(6))
        box = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(78), padding=(dp(12), dp(4)))
        panel_bg_(box)
        p = g.player
        st = screen.cond_btn.text if hasattr(screen, "cond_btn") else ""
        box.add_widget(Label(text="[b]Dünya & Karakter[/b]", markup=True, color=GOLD_TXT, font_size=sp(15),
                             size_hint_y=None, height=dp(24)))
        lb = Label(text="%s   ·   X: %d, Y: %d\n%s" % (g.clock_text(), int(p.x // 32), -int(p.y // 32), st),
                   markup=True, font_size=sp(14), color=TEXT_LIGHT, halign="center")
        box.add_widget(lb)
        left.add_widget(box)

        def ib(icon, text, fn, kind="wood", h=44):
            b = IconButton(icon, text, kind=kind, size_hint_y=None, height=dp(h))
            b.bind(on_release=lambda btn, f=fn: self._run(f))
            return b
        if not client:
            row = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(6))
            row.add_widget(ib("paw", "Evcil", later(screen.open_pets)))
            row.add_widget(ib("person", "Karakter", later(screen.open_character)))
            row.add_widget(ib("store", "Market", later(screen.open_market)))
            left.add_widget(row)
            from game.net.session import mp_allowed
            if sess is not None:
                row2 = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(6))
                row2.add_widget(ib("globe", "Çok Oyunculu (Host)", later(screen.open_host_panel)))
                row2.add_widget(ib("chat", "Sohbet", later(screen.open_chat)))
                left.add_widget(row2)
            elif mp_allowed(g.mode):
                row2 = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(6))
                inv = ib("globe", "Arkadaşını Davet Et (Wi-Fi)", screen.invite_lan)
                inv.restyle("green")
                row2.add_widget(inv)
                if hasattr(screen, "invite_bt"):
                    row2.add_widget(ib("bluetooth", "Bluetooth", screen.invite_bt))
                left.add_widget(row2)
        else:
            left.add_widget(ib("chat", "Sohbet", later(screen.open_chat)))
        app = screen.app
        snd = BoxLayout(orientation="vertical", padding=(dp(12), dp(4)), spacing=dp(2))
        panel_bg_(snd)
        for name, key, lo, hi in (("Müzik & Ses", "volume", 0, 1), ("Parlaklık", "brightness", 0.6, 1.4)):
            snd.add_widget(Label(text=name, color=GOLD_TXT, bold=True, font_size=sp(14), size_hint_y=None,
                                 height=dp(18), halign="left", text_size=(dp(300), None)))
            sl = WoodSlider(min=lo, max=hi, value=app.settings[key], size_hint_y=None, height=dp(30))
            sl.bind(value=lambda w, v, k=key: app.set_setting(k, round(v, 2)))
            snd.add_widget(sl)
        left.add_widget(snd)
        body.add_widget(left)
        right = BoxLayout(orientation="vertical", spacing=dp(8))
        cont = IconButton("play", "Devam Et", kind="green", size_hint_y=None, height=dp(78))
        cont.font_scale = 1.3
        cont.bind(on_release=lambda *a: self.dismiss())
        right.add_widget(cont)
        right.add_widget(ib("gear", "Ayarlar", lambda: screen.app.open_settings_panel(screen), h=50))
        if not client:
            row3 = BoxLayout(size_hint_y=None, height=dp(56), spacing=dp(8))
            row3.add_widget(ib("save", "Kaydet", screen.save_game, h=56))
            if g.mode != "brutal" and sess is None:
                row3.add_widget(ib("reload", "Son Kaydı Yükle", screen.load_game, h=56))
            right.add_widget(row3)
        right.add_widget(Widget())
        right.add_widget(ib("exit", "Kaydet ve Ana Menü" if not client else "Dünyadan Ayrıl", screen.to_menu,
                            kind="red", h=56))
        body.add_widget(right)
        self.root_box.add_widget(body)
        if g.mode == "creative":
            row = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(6))
            for key, label in (("needs", "Açlık"), ("hostile", "Tehditler")):
                on = g.rules[key]
                t = flat_button("%s: %s" % (label, "Açık" if on else "Kapalı"), style="green" if on else "wood",
                                font_size=sp(13))
                t.bind(on_release=lambda btn, k=key, lb=label: self._toggle(btn, k, lb))
                row.add_widget(t)
            self.root_box.add_widget(row)

    def _toggle(self, btn, key, label):
        g = self.game
        g.set_option(key, not g.rules[key])
        on = g.rules[key]
        btn.text = "%s: %s" % (label, "Açık" if on else "Kapalı")

    def _run(self, fn):
        if fn is not self.dismiss:
            self.dismiss()
        fn()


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


class HealthPanel(BasePanel):
    """v0.5.1 (görsel 4): Temel değerler (renkli çubuklar), Vücut ve ortam kartları, Durum ve rahatsızlıklar."""

    def __init__(self, screen, **kw):
        super().__init__(screen, size_hint=(0.86, 0.94), **kw)
        from game.health import CONDITIONS, DERIVED, CONTAMINATION_LIMIT
        g = self.game
        h = g.health
        p = g.player
        self.root_box.spacing = dp(6)
        self.root_box.add_widget(title_label("Sağlık Durumu"))
        self.root_box.add_widget(section("TEMEL DEĞERLER"))
        row = BoxLayout(size_hint_y=None, height=dp(62), spacing=dp(8))
        for icon, name, v, mx, col in (("health", "Sağlık", p.health, p.max_health, (0.86, 0.22, 0.22)),
                                       ("hunger", "Açlık", p.hunger, 100, (0.92, 0.55, 0.18)),
                                       ("thirst", "Susuzluk", p.thirst, 100, (0.25, 0.55, 0.95)),
                                       ("stamina", "Enerji", h.stamina, 100, (0.95, 0.8, 0.2))):
            row.add_widget(StatCard(icon, name, "%d / %d" % (v, mx), frac=v / float(mx or 1), col=col))
        self.root_box.add_widget(row)
        self.root_box.add_widget(section("VÜCUT VE ORTAM"))
        row2 = BoxLayout(size_hint_y=None, height=dp(86), spacing=dp(8))
        bt = h.body_temp
        bt_s = "Üşüyor" if bt < 35.6 else ("Fazla sıcak" if bt > 38.3 else "Normal")
        am = h.ambient
        am_s = "Soğuk" if am < 8 else ("Serin" if am < 16 else ("Ilık" if am < 27 else "Sıcak"))
        green, warn = (0.4, 0.8, 0.4), (0.95, 0.6, 0.25)
        row2.add_widget(StatCard("temp", "Vücut Isısı", "%.1f°C" % bt, sub=bt_s, col=green if bt_s == "Normal" else warn))
        row2.add_widget(StatCard("sun", "Ortam Isısı", "%d°C" % am, sub=am_s + (" · Yağmur" if h.rain > 0 else ""),
                                 col=(0.8, 0.7, 0.45)))
        row2.add_widget(StatCard("thirst", "Islaklık", "%%%d" % h.wet, sub="Kuru" if h.wet < 10 else "Islak",
                                 col=(0.45, 0.65, 0.9)))
        row2.add_widget(StatCard("food", "Beslenme", "%d / 100" % h.nutrition,
                                 sub="İyi" if h.nutrition >= 40 else "Zayıf", col=(0.85, 0.35, 0.3)))
        risk = h.contamination
        row2.add_widget(StatCard("info", "Mide Riski", "%d / %d" % (risk, CONTAMINATION_LIMIT),
                                 sub="Düşük risk" if risk < CONTAMINATION_LIMIT * 0.5 else "Yüksek risk",
                                 col=green if risk < CONTAMINATION_LIMIT * 0.5 else warn))
        self.root_box.add_widget(row2)
        self.root_box.add_widget(section("DURUM VE RAHATSIZLIKLAR"))
        sv = ScrollView()
        box = GridLayout(cols=1, spacing=dp(6), size_hint_y=None, padding=dp(4))
        box.bind(minimum_height=box.setter("height"))
        rows = []
        for cid, st in h.conditions.items():
            spec = CONDITIONS[cid]
            cure = ", ".join(ITEMS[c]["name"] for c in spec["cure"]) or "Dinlenmek"
            left = "" if spec["dur"] is None else "  ·  ~%d sn" % max(0, st["t"])
            extra = "  [color=88ee88](sarıldı)[/color]" if st.get("treated") else ""
            rows.append("[b][color=ff8877]%s[/color][/b]%s%s\n%s\n[color=d8ccb0]Tedavi: %s[/color]" % (
                spec["name"], left, extra, spec["desc"], cure))
        tips = {"malnutrition": "Çeşitli ve pişmiş yiyecekler ye (beslenme < 20).",
                "cold_body": "Ateşe, barınağa veya kuru bir yere geç.",
                "hypothermia": "Tehlikeli! Hemen ısın.", "hot": "Ateşten uzaklaş, su iç.",
                "wet": "Çatı altında ya da ateş başında kurursun.", "tired": "Dur, otur ya da uyu."}
        for d in h.derived():
            rows.append("[b][color=ffcc66]%s[/color][/b]\n%s" % (DERIVED[d], tips[d]))
        if not rows:
            chips = []
            if p.health >= p.max_health * 0.95:
                chips.append("Tam Sağlıklı")
            if h.stamina > 70:
                chips.append("Dinç")
            if p.hunger > 70:
                chips.append("Tok")
            rows.append("[b][color=8fe08f]Hiçbir rahatsızlığın yok.[/color][/b]\n[color=a8e0a0]%s[/color]" %
                        "   ".join("• " + c for c in chips))
        for r in rows:
            lbl = Label(text=r, markup=True, font_size=sp(14), size_hint_y=None, height=dp(66),
                        halign="left", valign="middle", padding=(dp(12), 0))
            lbl.bind(size=lambda l, s: setattr(l, "text_size", s))
            panel_bg_(lbl)
            box.add_widget(lbl)
        sv.add_widget(box)
        self.root_box.add_widget(sv)
        row = BoxLayout(size_hint_y=None, height=dp(48))
        row.add_widget(Widget())
        close = flat_button("Kapat", style="red", size_hint_x=None, width=dp(220))
        close.bind(on_release=lambda *a: self.dismiss())
        row.add_widget(close)
        row.add_widget(Widget())
        self.root_box.add_widget(row)


class DeathPanel(BasePanel):
    def __init__(self, screen, **kw):
        super().__init__(screen, size_hint=(0.55, 0.66), **kw)
        self.overlay_color = (0.3, 0, 0, 0.55)
        g = self.game
        over = g.game_over
        self.root_box.add_widget(Label(text="[b]%s[/b]" % ("Macera Sona Erdi" if over else "Öldün"), markup=True,
                                       font_size=sp(30), color=(1, 0.45, 0.4, 1)))
        if over:
            info = "Sebep: %s\n\nAcımasız modda ölüm kalıcıdır.\n%d gün hayatta kaldın. Bu dünya silindi." % (
                g.death_cause, g.day)
        else:
            info = "Sebep: %s\n\nEnvanterin ve dünyan korunuyor." % g.death_cause
        self.root_box.add_widget(Label(text=info, font_size=sp(15), halign="center", color=TEXT_LIGHT))
        b = flat_button("Ana Menü" if over else "Yeniden Doğ", style="red" if over else "green",
                        size_hint_y=None, height=dp(54))
        b.bind(on_release=lambda *a: self._go())
        self.root_box.add_widget(b)

    def _go(self):
        if self.game.game_over:
            self.dismiss()
            self.screen.end_adventure()
        else:
            self.game.respawn()
            self.dismiss()
