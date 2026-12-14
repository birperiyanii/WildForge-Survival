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
from .hud import SlotView, flat_button


class BuildBar(BoxLayout):
    def __init__(self, screen, **kw):
        super().__init__(orientation="vertical", spacing=dp(4), padding=dp(6), **kw)
        self.screen = screen
        with self.canvas.before:
            Color(0, 0, 0, 0.55)
            self._bg = RoundedRectangle(radius=[dp(10)])
        self.bind(pos=self._bgl, size=self._bgl)
        self.info = Label(text="", markup=True, font_size=sp(13), size_hint_y=None, height=dp(22),
                          halign="left", valign="middle")
        self.info.bind(size=lambda l, s: setattr(l, "text_size", s))
        self.add_widget(self.info)
        sv = ScrollView(do_scroll_y=False, size_hint_y=None, height=dp(58))
        self.row = BoxLayout(size_hint_x=None, spacing=dp(5))
        self.row.bind(minimum_width=self.row.setter("width"))
        sv.add_widget(self.row)
        self.add_widget(sv)
        self.slots = {}
        for it in BUILD_PIECES:
            s = SlotView(screen.app.sprites, size_hint_x=None, width=dp(54))
            s.item_id = it
            s.bind(on_release=self._pick)
            self.row.add_widget(s)
            self.slots[it] = s
        btns = BoxLayout(size_hint_y=None, height=dp(46), spacing=dp(6))
        self.b_rot = flat_button("Döndür")
        self.b_rot.bind(on_release=lambda *a: self._game().build_rotate())
        self.b_ok = flat_button("Yerleştir")
        self.b_ok.background_color = (0.2, 0.5, 0.25, 0.95)
        self.b_ok.bind(on_release=self._confirm)
        self.b_rm = flat_button("Kaldırma Modu")
        self.b_rm.bind(on_release=self._toggle_remove)
        b_exit = flat_button("Çık")
        b_exit.background_color = (0.45, 0.2, 0.2, 0.95)
        b_exit.bind(on_release=lambda *a: self.screen.toggle_build(False))
        for b in (self.b_rot, self.b_ok, self.b_rm, b_exit):
            btns.add_widget(b)
        self.add_widget(btns)
        self._sig = None

    def _bgl(self, *a):
        self._bg.pos, self._bg.size = self.pos, self.size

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
            self.b_ok.background_color = (0.6, 0.2, 0.2, 0.95) if b["remove"] else (0.2, 0.5, 0.25, 0.95)
            self.b_rot.disabled = b["remove"]
        if b["remove"]:
            t = g.build_remove_target()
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
        self.info.text = "[b]%s[/b]  ·  %s  ·  %s  ·  Dünyaya dokunarak yer seç" % (ITEMS[it]["name"], cost, status)

