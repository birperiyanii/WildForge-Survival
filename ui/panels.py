"""Envanter, üretim, sandık, duraklatma ve ölüm pencereleri."""

from kivy.clock import Clock
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.modalview import ModalView
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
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
    """v0.5.0 Beta (görsel 01): solda ekipman (envanterin tam üstünde) + 9×4 çanta + hızlı erişim
    çubuğu, sağda gömülü üretim bölümü (arama + kategoriler + tarif detayı + Üret) ve 3×3 işlem
    düğmeleri. Bir eşyaya dokun = seç; başka yuvaya dokun = taşı / birleştir / yer değiştir."""

    CATS = (("all", "Tümü"), ("tool", "Aletler"), ("weapon", "Silah"),
            ("armor", "Zırh"), ("placeable", "Yapı"), ("material", "Malzeme"))

    # v0.5.1: görsel 1 piksel piksel ölçüldü (1344×756 görselde pencere 1260×716). Bütün öğeler bu tasarım
    # koordinatlarında (pencerenin sol üstüne göre, piksel) tanımlıdır ve pencereye tek bir ölçekle sığdırılır:
    # oranlar her ekranda görseldekiyle aynı kalır.
    DW, DH = 1260.0, 716.0
    SLOT, PITCH, X0 = 72, 81, 27
    EQ_Y, EQ_LY = (59, 159), (143, 243)
    INV_Y = (260, 341, 422, 503)
    BAR_LY, BAR_Y = 599, 627

    def __init__(self, screen, **kw):
        kw.setdefault("size_hint", (0.97, 0.96))
        super().__init__(screen, **kw)
        self.root_box.padding = (dp(14), dp(10))
        self.root_box.spacing = dp(6)
        self.sel = None
        self.confirm_del = False
        self.craft_sel = None
        self.cat = "all"
        self.search = ""
        body = BoxLayout(spacing=dp(10))
        # ------------------------------------------------------------- SOL: ekipman + çanta
        left = BoxLayout(orientation="vertical", spacing=dp(4), size_hint_x=0.56)
        self.left_box = left
        self.eq_lbl = Label(text="[b]Ekipman[/b]  ·  Savunma 0.0", markup=True, font_size=sp(14),
                            color=GOLD_TXT, size_hint_y=None, height=dp(20), halign="left")
        self.eq_lbl.bind(size=lambda l, s_: setattr(l, "text_size", s_))
        left.add_widget(self.eq_lbl)
        from game.equipment import EQUIP_SLOTS, SLOT_NAMES
        self.eq_grid = GridLayout(cols=9, spacing=dp(4), size_hint=(None, None))
        self.eq_slots = {}
        for k in EQUIP_SLOTS:
            cell = BoxLayout(orientation="vertical")
            sv = SlotView(screen.sprites)
            sv.eq = k
            sv.bind(on_release=self._tap_eq)
            cell.add_widget(sv)
            cell.add_widget(Label(text=SLOT_NAMES[k], font_size=sp(9), size_hint_y=None, height=dp(14),
                                 color=(0.85, 0.78, 0.6, 1)))
            self.eq_grid.add_widget(cell)
            self.eq_slots[k] = sv
        for _ in range(18 - len(EQUIP_SLOTS)):      # görsel 01'deki yedek yuvalar kadar boş çerçeve
            cell = BoxLayout(orientation="vertical")
            cell.add_widget(SlotView(screen.sprites))
            cell.add_widget(Label(text="", size_hint_y=None, height=dp(14)))
            self.eq_grid.add_widget(cell)
        left.add_widget(self.eq_grid)
        self.grid = GridLayout(cols=9, rows=4, spacing=dp(4), size_hint=(None, None))
        self.slots = []
        inv_n = self.game.inventory.size
        for i in list(range(HOTBAR, inv_n)):
            s = SlotView(screen.sprites, index=i)
            s.bind(on_release=self._tap)
            self.grid.add_widget(s)
            self.slots.append(s)
        left.add_widget(self.grid)
        self.bar_lbl = Label(text="Hızlı erişim çubuğu", font_size=sp(12), color=(0.9, 0.82, 0.6, 1),
                             size_hint_y=None, height=dp(16))
        left.add_widget(self.bar_lbl)
        self.bar = GridLayout(cols=HOTBAR, rows=1, spacing=dp(4), size_hint=(None, None))
        for i in range(HOTBAR):
            s = SlotView(screen.sprites, index=i)
            s.bind(on_release=self._tap)
            self.bar.add_widget(s)
            self.slots.append(s)
        left.add_widget(self.bar)
        self.info = Label(text="", font_size=sp(12), halign="left", valign="top", markup=True,
                          size_hint_y=None, height=dp(36), color=TEXT_LIGHT)
        self.info.bind(size=lambda l, s: setattr(l, "text_size", s))
        left.add_widget(self.info)
        body.add_widget(left)
        # ---------------------------------------------------------- SAĞ: üretim + işlemler
        right = BoxLayout(orientation="vertical", spacing=dp(4), size_hint_x=0.44)
        right.add_widget(Label(text="Üretim", font_size=sp(19), bold=True, color=GOLD_TXT,
                               size_hint_y=None, height=dp(28), outline_width=2,
                               outline_color=(0.12, 0.07, 0.03, 1)))
        self.search_in = TextInput(hint_text="Ara...", multiline=False, size_hint_y=None, height=dp(34),
                                   font_size=sp(14), padding=(dp(10), dp(8)), background_normal="",
                                   background_disabled_normal="", background_color=(0.17, 0.12, 0.08, 1),
                                   foreground_color=(0.95, 0.9, 0.8, 1), hint_text_color=(0.62, 0.56, 0.46, 1),
                                   cursor_color=(0.95, 0.9, 0.8, 1), write_tab=False)
        self.search_in.bind(text=lambda *a: self._on_search())
        right.add_widget(self.search_in)
        cats = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(3))
        self.cat_btns = {}
        for key, name in self.CATS:
            b = flat_button(name, style="wood", font_size=sp(11))
            b.bind(on_release=lambda btn, k=key: self._set_cat(k))
            cats.add_widget(b)
            self.cat_btns[key] = b
        right.add_widget(cats)
        mid = BoxLayout(spacing=dp(6))
        svw = ScrollView(do_scroll_x=False, bar_width=dp(4))
        self.craft_list = GridLayout(cols=1, spacing=dp(4), size_hint_y=None)
        self.craft_list.bind(minimum_height=self.craft_list.setter("height"))
        svw.add_widget(self.craft_list)
        mid.add_widget(svw)
        detail = BoxLayout(orientation="vertical", spacing=dp(4), size_hint_x=0.46)
        self.d_icon = SlotView(screen.sprites, size_hint=(None, None), size=(dp(46), dp(46)),
                               pos_hint={"center_x": 0.5})
        detail.add_widget(self.d_icon)
        self.d_name = Label(text="", font_size=sp(14), bold=True, size_hint_y=None, height=dp(32),
                            color=GOLD_TXT, halign="center")
        self.d_name.bind(size=lambda l, s: setattr(l, "text_size", s))
        detail.add_widget(self.d_name)
        self.d_desc = Label(text="", markup=True, font_size=sp(12), size_hint_y=None, height=dp(64),
                            color=(0.85, 0.8, 0.7, 1), halign="left", valign="top")
        self.d_desc.bind(size=lambda l, s: setattr(l, "text_size", s))
        detail.add_widget(self.d_desc)
        self.d_need = Label(text="", font_size=sp(12), markup=True, size_hint_y=None, height=dp(46),
                            halign="left", valign="top", color=TEXT_LIGHT)
        self.d_need.bind(size=lambda l, s: setattr(l, "text_size", s))
        detail.add_widget(self.d_need)
        detail.add_widget(Widget(size_hint_y=1))
        self.d_craft = flat_button("Üret", size_hint_y=None, height=dp(42), font_size=sp(15))
        self.d_craft.bind(on_release=lambda *a: self._craft_one())
        detail.add_widget(self.d_craft)
        mid.add_widget(detail)
        right.add_widget(mid)
        actions = GridLayout(cols=3, spacing=dp(4), size_hint_y=None)
        actions.bind(minimum_height=actions.setter("height"))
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
        self.btn_build = flat_button("İnşa Et", style="wood")
        self.btn_build.bind(on_release=self._build_mode)
        self.btn_craft = flat_button("Üret")
        self.btn_craft.bind(on_release=self._open_craft)
        close = flat_button("Kapat", style="red")
        close.bind(on_release=lambda *a: self.dismiss())
        for b in (self.btn_use, self.btn_split, self.btn_drop, self.btn_drop_all, self.btn_del,
                  self.btn_sort, self.btn_build, self.btn_craft, close):
            b.font_size = sp(13)
            b.size_hint_y = None
            b.height = dp(40)
            actions.add_widget(b)
        right.add_widget(actions)
        body.add_widget(right)
        self.root_box.add_widget(body)
        self.body = body
        self.status = Label(text="", font_size=sp(12), markup=True, size_hint_y=None, height=dp(20),
                            color=(1, 0.85, 0.55, 1))
        self.root_box.add_widget(self.status)
        body.bind(size=self._fit)
        self.refresh()

    def _fit(self, *a):
        """Yuvaları kare tut: sol sütun ölçüsüne göre ekipman/ızgara/çubuk boyutlanır."""
        L = self.left_box
        if not L.height:
            return
        gap = dp(4)
        # sabit yükseklik: eq başlığı(20) + eq etiket payı(28+4) + grid boşluğu(12) +
        # çubuk etiketi(16) + satır aralıkları(5×4) + en az info(36) = 136
        s = min((L.width - gap * 8) / 9.0, (L.height - dp(136)) / 7.0)
        s = max(dp(22), s)
        w9 = 9 * s + 8 * gap
        self.eq_grid.width = w9
        self.eq_grid.height = 2 * (s + dp(14)) + gap
        self.grid.size = (w9, 4 * s + 3 * gap)
        self.bar.width = w9
        self.bar.height = s
        self.info.height = max(dp(36), L.height - 7 * s - dp(100))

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

    def _open_craft(self, *a):
        """Sağ alttaki Üret: tam üretim penceresini (kuyruk + istasyon sekmeleri) açar."""
        scr = self.screen
        self.dismiss()
        Clock.schedule_once(lambda dt: scr.open_panel(CraftPanel(scr)), 0.12)

    def _craft_one(self, *a):
        """Detaydaki Üret: seçili tarifi doğrudan envanterden üretir."""
        if not self.craft_sel:
            return
        before = self._last()
        self.game.craft(self.craft_sel)
        self._note(before)
        self.refresh()

    def _build_mode(self, *a):
        """İnşa Et (C4): inşa modu yalnızca envanterden açılır."""
        scr = self.screen
        self.dismiss()
        Clock.schedule_once(lambda dt: scr.toggle_build(True), 0.12)

    def _on_search(self, *a):
        self.search = self.search_in.text
        self.refresh_craft()

    def _set_cat(self, key):
        self.cat = key
        for k, b in self.cat_btns.items():
            nm = "ui_btn" if k == key else "ui_btn_wood"
            b.background_normal = ui_path(nm)
            b.background_down = ui_path(nm + "_down")
        self.refresh_craft()

    def _select_recipe(self, rid):
        self.craft_sel = rid
        self.refresh_craft()

    def refresh_craft(self):
        """Sağdaki üretim listesi: arama + kategori süzgeciyle yeniden doldurulur (C6)."""
        g = self.game
        q = self.search.strip().lower()
        rows = []
        for r in RECIPES:
            status = g.craft_status(r["id"])
            if status == "locked":
                continue                       # gizli tarif: keşifle öğrenilir
            info = ITEMS[r["out"]]
            if self.cat == "armor":
                if not info.get("defense"):
                    continue
            elif self.cat != "all" and info["cat"] != self.cat:
                continue
            if q and q not in info["name"].lower():
                continue
            rows.append((0 if status == "ok" else 1, info["name"].lower(), r, status))
        rows.sort(key=lambda x: (x[0], x[1]))
        ids = [r["id"] for _, _, r, _ in rows]
        if self.craft_sel not in ids:
            self.craft_sel = ids[0] if ids else None
        self.craft_list.clear_widgets()
        for _, _, r, status in rows[:60]:       # mobil bellek/performans sınırı
            info = ITEMS[r["out"]]
            parts = []
            for it, n in r["needs"].items():
                have = g.inventory.count(it)
                parts.append("[color=%s]%s %d/%d[/color]" % (
                    "88ee88" if have >= n else "ff7777", ITEMS[it]["name"], have, n))
            on = r["id"] == self.craft_sel
            b = Button(text="[b][color=%s]%s[/color][/b]%s\n%s" % (
                "ffd782" if on else "f2e6cf", info["name"],
                " x%d" % r["n"] if r["n"] > 1 else "", " · ".join(parts)),
                background_normal="", background_down="",
                background_color=(0.26, 0.18, 0.11, 1) if on else (0.15, 0.11, 0.07, 1),
                color=(1, 1, 1, 1), markup=True, font_size=sp(12), halign="left", valign="middle",
                size_hint_y=None, height=dp(46))
            b.bind(size=lambda l, s: setattr(l, "text_size", (s[0] - dp(8), None)))
            b.bind(on_release=lambda btn, rid=r["id"]: self._select_recipe(rid))
            self.craft_list.add_widget(b)
        if not rows:
            self.craft_list.add_widget(Label(text="Eşleşen tarif yok.", size_hint_y=None, height=dp(40),
                                             color=(0.8, 0.8, 0.8, 1)))
        self._fill_detail()

    def _fill_detail(self):
        """Sağdaki tarif detayı: ikon, açıklama, malzemeler ve Üret düğmesi."""
        g = self.game
        rid = self.craft_sel
        if not rid:
            self.d_name.text = "Tarif yok"
            self.d_desc.text = ""
            self.d_need.text = ""
            self.d_craft.disabled = True
            return
        r = RECIPE_BY_ID[rid]
        status = g.craft_status(rid)
        info = ITEMS[r["out"]]
        self.d_icon.set([r["out"], r["n"]], highlight=(status == "ok"))
        self.d_name.text = "%s%s" % (info["name"], "  x%d" % r["n"] if r["n"] > 1 else "")
        self.d_desc.text = "%s\n[color=aaaaaa]%s · %.1f sn[/color]" % (
            info.get("desc", ""), STATIONS[r["station"]]["name"], r.get("time", 1))
        parts = []
        for it, n in r["needs"].items():
            have = g.inventory.count(it)
            parts.append("[color=%s]%s: %d/%d[/color]" % (
                "88ee88" if have >= n else "ff7777", ITEMS[it]["name"], have, n))
        self.d_need.text = "\n".join(parts)
        self.d_craft.disabled = status != "ok"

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
        self.eq_lbl.text = "[b]Ekipman[/b]  ·  Savunma %.1f" % g.defense()
        self.refresh_craft()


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
        k = min(_W.width / 1280.0, _W.height / 720.0)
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
                     "Envanterin ve dünyan korunuyor.")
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
        if over:
            nb = place(IconButton("dash", "Yeni Koşu", kind="green"), 248, 494, 374, 78)
            nb.bind(on_release=lambda *a: self._new_run())
            mb = place(IconButton("house", "Ana Menü", kind="red"), 658, 494, 374, 78)
            mb.bind(on_release=lambda *a: self._go())
            self.btn_new_run = nb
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
