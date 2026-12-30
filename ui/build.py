"""v0.5.1 inşa modu arayüzü — kullanıcının referans görseli (1280×800 ekran görüntüsü) birebir.

Görselde çubuk x 258…1025, y 597…785 (767×188): solda "YER SEÇ | Üretilebilir: N", sağ üstte simge düğmeleri
(Döndür, İnşa, Kaldır, Çık), altta sayılı (xN) ve adlı parça karoları. Bütün ölçüler bu alana göre görsel
pikselidir ve tek ölçekle (k) çizilir. Boyut ve düğme gösterimi (simge / simge + yazı / yazı) Ayarlar'dan
değiştirilir. İnşa modunda Vur / Topla tuşu seçili parçayı yerleştirir ya da kaldırma modunda yapıyı kaldırır.
Dünyaya dokunmak hedef karoyu seçer (WorldView bu çubuğa iletir)."""

from kivy.graphics import BorderImage, Rectangle
from ui.uicolors import ThemedColor as Color   # v1.0.0.3.8: çerçeve renkleri temaya uyar
from kivy.properties import StringProperty
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label
from kivy.uix.relativelayout import RelativeLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.widget import Widget

from game.game_state import BUILD_PIECES
from game.items import ITEMS
from .sprites import ui_path

DW, DH = 767.0, 188.0
from .theme import CREAM, GOLD, MUTED, adapt_markup, kind_txt      # yazılar temanın rengiyle (açık zeminde koyu)
SIZE_SCALE = {"xsmall": 0.65, "small": 0.8, "normal": 1.0, "large": 1.2, "xlarge": 1.4}
SIZE_ORDER = ("xsmall", "small", "normal", "large", "xlarge")


def _remove_name(t):
    """Kaldırılacak parçanın adı: yapıdan gelen parça kendi adıyla (Eski Köşe Duvar...), köşe parçası Köşe Duvar diye yazılır."""
    from game.v1043 import ruins43, walls43
    if t.get("slab43"):
        return ruins43.WALLS["floor"]
    it = ruins43.piece_item(t)
    if it is None and t["kind"] == "wood_wall" and (t.get("data") or {}).get("v") in walls43.CORNERS:
        it = walls43.CORNER
    return ITEMS[it or t["kind"]]["name"]


class BarButton(ButtonBehavior, Widget):
    """Sağ üstteki kare düğmeler. Gösterim: icon / both / text (Ayarlar > İnşa düğmeleri)."""
    text = StringProperty("")

    def __init__(self, icon, text, kind="wood", **kw):
        super().__init__(**kw)
        self.icon, self.kind, self.k, self.show = icon, kind, 1.0, "icon"
        self.text = text
        with self.canvas:
            Color(1, 1, 1, 1)
            self._bg = BorderImage(source=ui_path("ui_pbtn_" + kind), border=(12, 12, 12, 12))
            self._ic = Rectangle(source=ui_path("ui_ic_" + icon))
        self.lbl = Label(text=text, bold=True, color=kind_txt(kind), halign="center", valign="middle", outline_width=1,
                         outline_color=(0.15, 0.08, 0.03, 1))
        self.add_widget(self.lbl)
        self.bind(pos=self._lay, size=self._lay, state=self._st)

    def restyle(self, kind):
        self.kind = kind
        self.lbl.color = kind_txt(kind)
        self._st()

    def _st(self, *a):
        self._bg.source = ui_path("ui_pbtn_" + self.kind + ("_down" if self.state == "down" else ""))

    def set_icon(self, icon):
        self.icon = icon
        self._ic.source = ui_path("ui_ic_" + icon)

    def _lay(self, *a):
        k = self.k
        self._bg.pos, self._bg.size = self.pos, self.size
        self._bg.display_border = [7 * k] * 4
        self.lbl.text = self.text
        h = self.height
        if self.show == "text":
            self._ic.size = (0, 0)
            self.lbl.size = (self.width - 6 * k, h)
            self.lbl.pos = (self.x + 3 * k, self.y)
            self.lbl.font_size = min(h * 0.36, 15 * k)
        elif self.show == "both":
            s = h * 0.5
            self._ic.size = (s, s)
            self._ic.pos = ((self.x + self.width / 2.0) - s / 2.0, (self.y + self.height) - s - h * 0.08)
            self.lbl.size = (self.width - 4 * k, h * 0.36)
            self.lbl.pos = (self.x + 2 * k, self.y + h * 0.04)
            self.lbl.font_size = h * 0.24
        else:
            s = h * 0.7
            self._ic.size = (s, s)
            self._ic.pos = ((self.x + self.width / 2.0) - s / 2.0, (self.y + self.height / 2.0) - s / 2.0)
            self.lbl.size = (0, 0)
            self.lbl.font_size = 1
        self.lbl.text_size = self.lbl.size
        self.lbl.opacity = 0 if self.show == "icon" else 1


class PieceTile(ButtonBehavior, Widget):
    """Parça karosu: koyu yuva, ortada parça simgesi, sağ üstte xN rozeti; seçiliyse altın çerçeve."""

    def __init__(self, sprites, item, **kw):
        super().__init__(**kw)
        self.item_id = item
        self.k = 1.0
        with self.canvas:
            self._selc = Color(1, 0.85, 0.4, 0)
            self._sel = Rectangle()
            Color(1, 1, 1, 1)
            self._bg = BorderImage(source=ui_path("ui_enter_input"), border=(9, 9, 9, 9))
            self._icc = Color(1, 1, 1, 1)
            self._ic = Rectangle(texture=sprites.icon(item))
            Color(0.16, 0.09, 0.04, 0.95)
            self._bd = Rectangle()
            Color(0.75, 0.55, 0.3, 1)
            self._bd2 = Rectangle()
        self.badge = Label(text="", bold=True, color=CREAM, halign="center", valign="middle")
        self.add_widget(self.badge)
        self.bind(pos=self._lay, size=self._lay)

    def set_state(self, n, sel, ok):
        self.badge.text = "x%d" % n
        self._selc.a = 1 if sel else 0
        self._icc.a = 1 if ok else 0.4

    def _lay(self, *a):
        k = self.k
        x, y, w, h = self.x, self.y, self.width, self.height
        self._sel.pos, self._sel.size = (x - 3 * k, y - 3 * k), (w + 6 * k, h + 6 * k)
        self._bg.pos, self._bg.size = (x, y), (w, h)
        self._bg.display_border = [6 * k] * 4
        s = w * 0.68
        self._ic.size = (s, s)
        self._ic.pos = (x + (w - s) / 2.0, y + (h - s) / 2.0 - 3 * k)
        bw, bh = 34 * k, 22 * k
        self._bd.pos, self._bd.size = (x + w - bw - 2 * k, y + h - bh - 2 * k), (bw, bh)
        self._bd2.pos, self._bd2.size = (x + w - bw - 2 * k, y + h - bh - 2 * k), (bw, 2 * k)
        self.badge.pos, self.badge.size = self._bd.pos, (bw, bh)
        self.badge.font_size = 14 * k
        self.badge.text_size = self.badge.size


def bar_base(W, H):
    """Ölçek 1 ve %100 boyutta inşa çubuğunun piksel boyu."""
    k = min(W * 0.6 / DW, H * 0.30 / DH)
    return DW * k, DH * k


def bar_rect(screen, W, H, lay=None):
    """v1.0.0: (genişlik, yükseklik, merkez x, merkez y) — tuş yerleşimi düzeninden.
    v1.0.0.3.4: düzenleyici açıkken kaydedilmemiş (canlı) yer kullanılır, çubuk anında yer değiştirir."""
    st = screen.app.settings
    sc = SIZE_SCALE.get(st.get("build_size", "normal"), 1.0)
    if lay is None:
        lay = getattr(screen, "_live_buildbar", None)
    if lay is None:
        lay = screen.layout.get("buildbar") if hasattr(screen, "layout") else None
    bw, bh = bar_base(W, H)
    if lay:
        cx, cy, ls = lay
    else:
        cx, cy, ls = 0.5, (H * 0.012 + bh / 2.0) / H, 1.0
    k = sc * ls
    w, h = min(W, bw * k), min(H * 0.6, bh * k)
    return w, h, cx * W, cy * H


class BuildBar(FloatLayout):
    def __init__(self, screen, **kw):
        super().__init__(**kw)
        from .pause import Box
        self.screen = screen
        self.k = 1.0
        self.frame = Box("ui_pause_frame", border=18, disp=10)
        self.add_widget(self.frame)
        self.title = Label(text="YER SEÇ", bold=True, color=GOLD, halign="left", valign="middle",
                           outline_width=1, outline_color=(0.15, 0.08, 0.03, 1))
        self.sep = Widget()
        with self.sep.canvas:
            Color(0.85, 0.7, 0.45, 0.8)
            self._sep = Rectangle()
        self.sep.bind(pos=lambda w, v: setattr(self._sep, "pos", w.pos),
                      size=lambda w, v: setattr(self._sep, "size", w.size))
        self.sel_lbl = Label(text="", markup=True, color=CREAM, halign="left", valign="middle", shorten=True,
                             shorten_from="right")
        self.info = Label(text="", markup=True, color=MUTED, halign="left", valign="middle",
                          shorten=True, shorten_from="right")
        for w in (self.title, self.sep, self.sel_lbl, self.info):
            self.add_widget(w)
        self.b_rot = BarButton("rotate", "Döndür")
        self.b_rot.bind(on_release=lambda *a: self._game().build_rotate())
        self.b_ok = BarButton("house", "Yerleştir", kind="green")
        self.b_ok.bind(on_release=self._confirm)
        self.b_rm = BarButton("pickaxe", "Kaldır")
        self.b_rm.bind(on_release=self._toggle_remove)
        # v1.0.0.3.6 (kullanıcı): İnşa paneli aç/kapa; aynı "İnşa" düğmesine dokununca kapanır
        self.b_exit = BarButton("build", "İnşa", kind="red")
        self.b_exit.bind(on_release=lambda *a: self.screen.toggle_build(False))
        self.b_mat = BarButton("leaf", "Malzeme")                    # v1.0.0: odun türü (Oto, Odun, Çam, ...)
        self._mat_uid = self.b_mat.fbind(
            "on_release", lambda *a: (self._game().build_cycle_wood(), setattr(self, "_sig", None)))
        self.b_small = BarButton("zoomout", "Küçült")                 # v1.0.0: çubuk yerinde boyutlanır
        self.b_small.bind(on_release=lambda *a: self.resize(-1))
        self.b_big = BarButton("zoomin", "Büyüt")
        self.b_big.bind(on_release=lambda *a: self.resize(1))
        self.btns = (self.b_small, self.b_big, self.b_mat, self.b_rot, self.b_ok, self.b_rm, self.b_exit)
        for b in self.btns:
            self.add_widget(b)
        self.sv = ScrollView(do_scroll_y=False, bar_width=3, bar_color=(0.8, 0.6, 0.3, 0.8))
        self.row = RelativeLayout(size_hint=(None, 1))
        self.sv.add_widget(self.row)
        self.add_widget(self.sv)
        self.slots = {}
        self.names = {}
        for it in BUILD_PIECES:
            t = PieceTile(screen.app.sprites, it, size_hint=(None, None))
            t.bind(on_release=self._pick)
            self.row.add_widget(t)
            nm = Label(text=ITEMS[it]["name"], color=CREAM, halign="center", valign="middle", shorten=True,
                       size_hint=(None, None))
            self.row.add_widget(nm)
            self.slots[it] = t
            self.names[it] = nm
        self._sig = None
        self.bind(pos=self._lay, size=self._lay)

    # ------------------------------------------------------------------ 1.0.0.4.3 kalıntı parçaları
    def _own43(self):
        """Çantadaki kalıntı parçaları çubuğun başında durur; bitince kalkar."""
        from game.v1043.ruins43 import RB
        g = self._game()
        cur = g.build["piece"] if g.build else None
        own = list(dict.fromkeys(s[0] for s in g.inventory.slots if s and s[0] in RB))
        if cur in RB and cur not in own:
            own.append(cur)
        if own == self.__dict__.get("_own", []):
            return False
        for it in self.__dict__.get("_own", []):
            if it not in own:
                self.row.remove_widget(self.slots.pop(it))
                self.row.remove_widget(self.names.pop(it))
        for it in own:
            if it not in self.slots:
                t = PieceTile(self.screen.app.sprites, it, size_hint=(None, None))
                t.bind(on_release=self._pick)
                nm = Label(text=ITEMS[it]["name"], color=CREAM, halign="center", valign="middle", shorten=True, size_hint=(None, None))
                self.row.add_widget(t)
                self.row.add_widget(nm)
                self.slots[it], self.names[it] = t, nm
        self._own = own
        return True

    def pick43(self, it):
        self._game().build_select(it)
        self._sig = None
        self.update()
        self.sv.scroll_x = 0.0

    # ------------------------------------------------------------------ yerleşim
    def resize(self, step):
        app = self.screen.app
        cur = app.settings.get("build_size", "normal")
        i = SIZE_ORDER.index(cur) if cur in SIZE_ORDER else 2
        j = max(0, min(len(SIZE_ORDER) - 1, i + step))
        if j != i:
            app.set_setting("build_size", SIZE_ORDER[j])
        if self.parent is not None:
            self.place_on(self.parent.width, self.parent.height)

    def place_on(self, root_w, root_h):
        """Ekranda boyut ve konum: Kontroller düzenindeki "İnşa çubuğu" öğesinin yeri ve ölçeği (varsayılan: altta
        ortada, ekran genişliğinin %60'ı) × Ayarlar'daki boyut çarpanı."""
        w, h, cx, cy = bar_rect(self.screen, root_w, root_h)
        self.size_hint = (None, None)
        self.size = (w, h)
        self.pos = (max(0, min(root_w - w, cx - w / 2.0)), max(0, min(root_h - h, cy - h / 2.0)))

    def _lay(self, *a):
        k = self.width / DW
        if k <= 0:
            return
        self.k = k
        x0, top = self.x, self.top
        show = self.screen.app.settings.get("build_buttons", "icon")

        def place(w, x, y, ww, hh):
            w.size_hint = (None, None)
            w.size = (ww * k, hh * k)
            w.pos = (x0 + x * k, top - (y + hh) * k)
        place(self.frame, 0, 0, DW, DH)
        self.frame.set_k(k)
        place(self.title, 22, 16, 108, 34)
        self.title.font_size = 22 * k
        place(self.sep, 128, 22, 2, 22)
        bw = {"icon": 40, "both": 58, "text": 74}[show]
        nb = len(self.btns)
        bx0 = DW - 18 - nb * bw - (nb - 1) * 6
        place(self.sel_lbl, 140, 14, bx0 - 150, 26)
        place(self.info, 140, 38, bx0 - 150, 18)
        self.sel_lbl.font_size = 17 * k
        self.info.font_size = 12 * k
        for w in (self.title, self.sel_lbl, self.info):
            w.text_size = w.size
        for i, b in enumerate(self.btns):
            place(b, bx0 + i * (bw + 6), 14, bw, 40)
            b.k, b.show = k, show
            b._lay()
        place(self.sv, 20, 64, DW - 40, 118)
        tw, gap = 86, 18
        self.row.width = (len(self.slots) * (tw + gap) + 4) * k
        for i, it in enumerate(self.__dict__.get("_own", []) + list(BUILD_PIECES)):
            t, nm = self.slots[it], self.names[it]
            t.k = k
            t.size = (tw * k, 78 * k)
            t.pos = ((2 + i * (tw + gap)) * k, 34 * k)
            nm.size = ((tw + gap - 4) * k, 26 * k)
            nm.pos = ((i * (tw + gap) - gap / 2.0 + 4) * k, 4 * k)
            nm.font_size = 13 * k
            nm.text_size = nm.size

    def _game(self):
        return self.screen.game

    def _pick(self, slot):
        self._game().build_select(slot.item_id)
        self._sig = None

    def _toggle_remove(self, *a):
        g = self._game()
        g.build_set_remove(not g.build["remove"])
        self._sig = None

    def _confirm(self, *a):
        g = self._game()
        if g.build is None:
            return
        if g.build["remove"]:
            g.build_remove()
        else:
            g.build_confirm()
        self._sig = None

    def placeable(self, it):
        """Elde olan + malzemeden yapılabilecek parça sayısı."""
        g = self._game()
        have = g.inventory.count(it)
        cost = g.build_full_cost(it) if g.build_cost(it) is not None or not have else None
        n = 0
        if cost:
            try:
                n = min(g.inventory.count(m) // v for m, v in cost.items() if v > 0)
            except ValueError:
                n = 0
        if getattr(g, "rules", {}).get("creative"):
            return 99
        return have + n

    def update(self):
        g = self._game()
        b = g.build
        if b is None:
            return
        sig = (b["piece"], b["remove"], g.inventory.version, self.screen.app.settings.get("build_buttons"),
               b.get("wood"))
        if sig != self._sig:
            self._sig = sig
            self._own43()
            total = 0
            for it, s in self.slots.items():
                n = self.placeable(it)
                total += 1 if n > 0 else 0
                s.set_state(n, it == b["piece"] and not b["remove"], n > 0)
            self.title.text = "KALDIR" if b["remove"] else "YER SEÇ"
            self.b_ok.text = "Kaldır" if b["remove"] else "Yerleştir"
            self.b_ok.restyle("red" if b["remove"] else "green")
            self.b_ok.set_icon("pickaxe" if b["remove"] else "house")
            self.b_rm.text = "İnşa" if b["remove"] else "Kaldır"
            self.b_rm.set_icon("hammer" if b["remove"] else "pickaxe")
            self.b_rot.disabled = b["remove"]
            self.b_rot.opacity = 0.45 if b["remove"] else 1
            mat = (not b["remove"]) and g.build_uses_wood(b["piece"])
            self.b_mat.disabled = not mat
            self.b_mat.opacity = 1 if mat else 0.45
            self._total = total
            self._lay()
        if b["remove"]:
            t = g.build_remove_target()
            self.sel_lbl.text = adapt_markup("[color=ff9a88]Kaldırma modu[/color]")
            self.info.text = ("Kaldırılacak: [b]%s[/b] · Vur / Topla ile kaldır (parça iade edilir)" %
                              _remove_name(t)) if t else "Kaldırmak istediğin yapıya dokun."
            return
        prev = g.build_preview()
        it = b["piece"]
        status = "[color=88ee88]Uygun[/color]" if prev and prev[3] else \
            "[color=ff7777]%s[/color]" % (prev[4] if prev else "")
        narrow = self.screen.app.settings.get("build_buttons", "icon") != "icon"      # yazılı düğmeler yeri daraltır
        self.sel_lbl.text = adapt_markup("[color=e8c070]%s[/color]" % ITEMS[it]["name"] if narrow else
                                         "Üretilebilir: [b]%d[/b]   [color=e8c070]%s[/color]" % (
                                             getattr(self, "_total", 0), ITEMS[it]["name"]))
        extra = []
        from game.v1043.ruins43 import wall_like
        if wall_like(it) == "wall":
            extra.append("Dikey" if b["rot"] % 2 else "Yatay")
        elif wall_like(it) == "corner":
            from game.v1043 import walls43 as W43
            extra.append(W43.NAMES[W43.variant("wood_corner", b["rot"])])
        if g.build_uses_wood(it):
            w_ = g.build_wood()
            extra.append("Malzeme: %s" % ("Otomatik" if w_ is None else ITEMS[w_]["name"]))
        self.info.text = adapt_markup("%s · Vur / Topla ile yerleştir" % status if narrow else
                                      "%s · %sVur / Topla ile yerleştir" % (status, "".join(e + " · " for e in extra)))
