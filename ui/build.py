"""İnşa modu arayüzü: parça seçimi, döndürme, onay/iptal, kaldırma.
Dünyaya dokunmak hedef karoyu seçer (WorldView bu çubuğa iletir)."""

from kivy.graphics import Color, RoundedRectangle
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView

from game.game_state import BUILD_PIECES
from game.items import ITEMS
from .hud import SlotView, flat_button, panel_bg


class BuildBar(BoxLayout):
    def __init__(self, screen, **kw):
        # v0.5.1 (görsel 3): "YER SEÇ" başlığı + seçilen parça, adlı büyük karolar, simgeli düğmeler
        super().__init__(orientation="vertical", spacing=dp(4), padding=(dp(14), dp(8)), **kw)
        from .theme import IconButton
        self.screen = screen
        panel_bg(self, "ui_panel_wood")
        head = BoxLayout(size_hint_y=None, height=dp(28), spacing=dp(8))
        head.add_widget(Label(text="[b]YER SEÇ[/b]", markup=True, font_size=sp(18), color=(1, 0.86, 0.45, 1),
                              size_hint_x=0.3, halign="left", valign="middle", text_size=(dp(150), None)))
        self.sel_lbl = Label(text="", markup=True, font_size=sp(14), halign="right", valign="middle",
                             color=(0.96, 0.91, 0.8, 1))
        self.sel_lbl.bind(size=lambda l, s_: setattr(l, "text_size", s_))
        head.add_widget(self.sel_lbl)
        self.add_widget(head)
        self.info = Label(text="", markup=True, font_size=sp(12), size_hint_y=None, height=dp(18),
                          halign="left", valign="middle", color=(0.85, 0.8, 0.68, 1))
        self.info.bind(size=lambda l, s: setattr(l, "text_size", s))
        self.add_widget(self.info)
        sv = ScrollView(do_scroll_y=False, size_hint_y=None, height=dp(78), bar_width=dp(3))
        self.row = BoxLayout(size_hint_x=None, spacing=dp(6))
        self.row.bind(minimum_width=self.row.setter("width"))
        sv.add_widget(self.row)
        self.add_widget(sv)
        self.slots = {}
        for it in BUILD_PIECES:
            box = BoxLayout(orientation="vertical", size_hint_x=None, width=dp(64))
            s_ = SlotView(screen.app.sprites)
            s_.item_id = it
            s_.bind(on_release=self._pick)
            box.add_widget(s_)
            nm = Label(text=ITEMS[it]["name"], font_size=sp(10), size_hint_y=None, height=dp(14), shorten=True,
                       color=(0.92, 0.86, 0.7, 1))
            nm.bind(width=lambda l, w: setattr(l, "text_size", (w, None)))
            box.add_widget(nm)
            self.row.add_widget(box)
            self.slots[it] = s_
        btns = BoxLayout(size_hint_y=None, height=dp(46), spacing=dp(6))
        self.b_rot = IconButton("rotate", "Döndür", kind="wood")
        self.b_rot.bind(on_release=lambda *a: self._game().build_rotate())
        self.b_ok = IconButton("build", "Yerleştir", kind="green")
        self.b_ok.bind(on_release=self._confirm)
        self.b_rm = IconButton("pick", "Kaldırma Modu", kind="sel")
        self.b_rm.bind(on_release=self._toggle_remove)
        b_exit = IconButton("exit", "Çık", kind="red")
        b_exit.bind(on_release=lambda *a: self.screen.toggle_build(False))
        for b_ in (self.b_rot, self.b_ok, self.b_rm, b_exit):
            btns.add_widget(b_)
        self.add_widget(btns)
        self._sig = None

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
        if g.build["remove"]:
            g.build_remove()
        else:
            g.build_confirm()
        self._sig = None

    def update(self):
        g = self._game()
        b = g.build
        if b is None:
            return
        sig = (b["piece"], b["remove"], g.inventory.version)
        if sig != self._sig:
            self._sig = sig
            for it, s in self.slots.items():
                n = g.inventory.count(it)
                s.set([it, max(1, n)], selected=(it == b["piece"] and not b["remove"]),
                      highlight=g.build_cost(it) is not None)
                s.count_lbl.text = str(n) if n else ""
                s._iconc.a = 1 if g.build_cost(it) is not None else 0.35
            self.b_rm.text = "İnşa Modu" if b["remove"] else "Kaldırma Modu"
            self.b_ok.text = "Kaldır" if b["remove"] else "Yerleştir"
            self.b_ok.restyle("red" if b["remove"] else "green")
            self.b_rot.disabled = b["remove"]
            self.b_rot.opacity = 0.5 if b["remove"] else 1
        if b["remove"]:
            t = g.build_remove_target()
            self.sel_lbl.text = "[color=ff9a88]Kaldırma modu[/color]"
            self.info.text = ("Kaldırılacak: [b]%s[/b]  (parça iade edilir)" % ITEMS[t["kind"]]["name"]) if t else \
                "Kaldırmak istediğin yapıya dokun."
            return
        prev = g.build_preview()
        it = b["piece"]
        have = g.inventory.count(it)
        if have:
            cost = "Hazır parça: %d" % have
        else:
            parts = ["%s %d/%d" % (ITEMS[k]["name"], g.inventory.count(k), v) for k, v in g.build_full_cost(it).items()]
            cost = "Malzeme: " + ", ".join(parts)
        status = "[color=88ee88]Uygun[/color]" if prev and prev[3] else "[color=ff7777]%s[/color]" % (prev[4] if prev else "")
        self.sel_lbl.text = "Seçilen: [b]%s[/b]%s" % (ITEMS[it]["name"], (" (x%d)" % have) if have else "")
        self.info.text = "%s  ·  %s  ·  Dünyaya dokunarak yer seç" % (cost, status)

