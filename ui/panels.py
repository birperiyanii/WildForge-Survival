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
        g = self.game
        k = sv.eq
        before = self._last()
        if self.sel is not None and g.inventory.slots[self.sel]:
            it = g.inventory.slots[self.sel][0]
            if g.equip_slot_for(it) is None:
                self.status.text = "%s kuşanılamaz." % ITEMS[it]["name"]
            else:
                g.equip(self.sel)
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
            extra = ""
            if d.get("food"):
                extra += "\nAçlık +%d" % d["food"]
            if d.get("water"):
                extra += "   Susuzluk +%d" % d["water"]
            if d.get("material"):
                extra += "\n[color=aaaaaa]Üretim malzemesi[/color]"
            if d.get("damage"):
                extra += "\nHasar: %d" % d["damage"]
            slot = inv.slots[self.sel]
            if len(slot) > 2:
                extra += "\nDayanıklılık: %d/%d%s" % (slot[2], d["durability"], "  [color=ff6666](kırık)[/color]" if slot[2] == 0 else "")
            self.info.text = "[b]%s[/b]  x%d\n[color=aaaaaa]%s[/color]\n%s%s\n\n[color=88ccff]Başka bir yuvaya dokun: taşı.[/color]" % (
                d["name"], n, CATEGORY_NAMES.get(d["cat"], ""), d.get("desc", ""), extra)
        else:
            self.info.text = ("Bir eşyaya dokun, sonra başka bir yuvaya dokunarak taşı.\n"
                              "[color=aaaaaa]Kuşanmak: zırh/takıyı seç, ekipman yuvasına dokun. Çıkarmak: dolu "
                              "ekipman yuvasına dokun. Üretim: Üret.[/color]")
        # v0.4.1: düğmeler hiç kapanmaz (soluk görünüp 'çalışmıyor' sanılmasın); seçim yoksa açıklama verir
        g = self.game
        target = g.equip_slot_for(inv.slots[self.sel][0]) if self.sel is not None and inv.slots[self.sel] else None
        for k, sv in self.eq_slots.items():
            sv.set(g.equipment.get(k), selected=(k == target))
        self.eq_lbl.text = "[b]Ekipman[/b]  ·  Savunma %.1f" % g.defense()
        self.refresh_craft()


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
        self.title.text = "%s  [size=12][color=%s]%s[/color][/size]" % (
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
            lbl = Label(text="[b][color=%s]%s[/color][/b]%s  [size=12][color=%s]%s[/color] · %.1f sn%s[/size]\n%s" % (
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
    def __init__(self, screen, **kw):
        super().__init__(screen, size_hint=(0.62, 0.92), **kw)
        g = self.game
        from game.modes import MODES
        self.root_box.add_widget(title_label("Duraklatıldı"))
        self.root_box.add_widget(Label(text="[b]%s[/b]  ·  %s\n%s  ·  %s\nSeed: %d  ·  Keşfedilen bölge: %d chunk" % (
            g.world_name, MODES[g.mode]["name"], g.clock_text(), g.biome_name(), g.seed, len(g.world.explored)),
            font_size=sp(13), size_hint_y=None, height=dp(62), halign="center", markup=True, color=TEXT_LIGHT))
        from kivy.clock import Clock as _Clock
        later = lambda f: (lambda: _Clock.schedule_once(lambda dt: f(), 0.15))
        sess = getattr(screen, "session", None)
        if getattr(g, "is_client", False):          # çok oyunculu misafir: kayıt Host'ta
            items = [("Devam Et", self.dismiss, "green"), ("Sohbet", later(screen.open_chat), "wood"),
                     ("Ayarlar", lambda: screen.app.open_settings_panel(screen), "wood"),
                     ("Dünyadan Ayrıl", screen.to_menu, "red")]
        else:
            items = [("Devam Et", self.dismiss, "green"), ("Kaydet", screen.save_game, "wood"),
                     ("Ayarlar", lambda: screen.app.open_settings_panel(screen), "wood"),
                     ("Evcil Hayvanlar", later(screen.open_pets), "wood"),
                     ("Karakter", later(screen.open_character), "wood")]
            from game.net.session import mp_allowed
            if sess is not None:
                items.append(("Çok Oyunculu (Host)", later(screen.open_host_panel), "wood"))
                items.append(("Sohbet", later(screen.open_chat), "wood"))
            elif mp_allowed(g.mode):
                items.append(("Arkadaşını Davet Et (Wi-Fi)", screen.invite_lan, "wood"))
            if g.mode != "brutal" and sess is None:
                items.append(("Son Kaydı Yükle", screen.load_game, "wood"))
            items.append(("Kaydet ve Ana Menü", screen.to_menu, "red"))
        grid = GridLayout(cols=2, size_hint_y=None, spacing=dp(6))          # v0.5.0: iki sütun (sığması için)
        grid.bind(minimum_height=grid.setter("height"))
        for text, fn, style in items:
            b = flat_button(text, style=style, size_hint_y=None, height=dp(46), font_size=sp(14))
            b.bind(on_release=lambda btn, f=fn: self._run(f))
            grid.add_widget(b)
        self.root_box.add_widget(grid)
        if g.mode == "creative":
            row = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(6))
            for key, label in (("needs", "Açlık"), ("hostile", "Tehditler")):
                on = g.rules[key]
                t = flat_button("%s: %s" % (label, "Açık" if on else "Kapalı"), style="green" if on else "wood",
                                font_size=sp(13))
                t.bind(on_release=lambda btn, k=key, lb=label: self._toggle(btn, k, lb))
                row.add_widget(t)
            self.root_box.add_widget(row)
        self.root_box.add_widget(Widget())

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


class HealthPanel(BasePanel):
    def __init__(self, screen, **kw):
        super().__init__(screen, size_hint=(0.75, 0.88), **kw)
        from game.health import CONDITIONS, DERIVED, CONTAMINATION_LIMIT
        g = self.game
        h = g.health
        p = g.player
        self.root_box.add_widget(title_label("Sağlık Durumu"))
        vit = ("Sağlık [b]%d/%d[/b]   Açlık [b]%d[/b]   Susuzluk [b]%d[/b]   Enerji [b]%d[/b]\n"
               "Vücut [b]%.1f°C[/b]   Ortam [b]%d°C[/b]   Islaklık [b]%%%d[/b]   Beslenme [b]%d[/b]   Mide riski [b]%d/%d[/b]%s") % (
            p.health, p.max_health, p.hunger, p.thirst, h.stamina, h.body_temp, h.ambient, h.wet,
            h.nutrition, h.contamination, CONTAMINATION_LIMIT, "   [color=88ccff]Yağmur[/color]" if h.rain > 0 else "")
        l = Label(text=vit, markup=True, font_size=sp(14), size_hint_y=None, height=dp(52), halign="center")
        self.root_box.add_widget(l)
        sv = ScrollView()
        box = GridLayout(cols=1, spacing=dp(6), size_hint_y=None, padding=dp(4))
        box.bind(minimum_height=box.setter("height"))
        rows = []
        for cid, st in h.conditions.items():
            spec = CONDITIONS[cid]
            cure = ", ".join(ITEMS[c]["name"] for c in spec["cure"]) or "Dinlenmek"
            left = "" if spec["dur"] is None else "  ·  ~%d sn" % max(0, st["t"])
            extra = "  [color=88ee88](sarıldı)[/color]" if st.get("treated") else ""
            rows.append("[b][color=ff8877]%s[/color][/b]%s%s\n%s\n[color=aaaaaa]Tedavi: %s[/color]" % (
                spec["name"], left, extra, spec["desc"], cure))
        tips = {"malnutrition": "Çeşitli ve pişmiş yiyecekler ye (beslenme < 20).",
                "cold_body": "Ateşe, barınağa veya kuru bir yere geç.",
                "hypothermia": "Tehlikeli! Hemen ısın.", "hot": "Ateşten uzaklaş, su iç.",
                "wet": "Çatı altında ya da ateş başında kurursun.", "tired": "Dur, otur ya da uyu."}
        for d in h.derived():
            rows.append("[b][color=ffcc66]%s[/color][/b]\n%s" % (DERIVED[d], tips[d]))
        if not rows:
            rows.append("[color=88ee88]Hiçbir rahatsızlığın yok.[/color]")
        for r in rows:
            lbl = Label(text=r, markup=True, font_size=sp(14), size_hint_y=None, height=dp(66),
                        halign="left", valign="middle")
            lbl.bind(size=lambda l, s: setattr(l, "text_size", s))
            box.add_widget(lbl)
        sv.add_widget(box)
        self.root_box.add_widget(sv)
        self.root_box.add_widget(self.close_row())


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
