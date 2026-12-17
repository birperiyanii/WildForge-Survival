"""v1.1.1 Misafir köylü penceresi: Host'tan gelen anlık görüntüyle konuşma ve ticaret.
Bütün işlemler Host'ta doğrulanır (game/net/session.py HostSession._npc_rpc); bu pencere yalnız gösterir."""
from kivy.clock import Clock
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView

from game.items import ITEMS
from game.npcs import COIN
from .hud import flat_button, TEXT_LIGHT
from .panels import BasePanel, GOLD_TXT
from .panels4 import wrap_label, tex_image
from .i18n import T


class GuestNpcPanel(BasePanel):
    def __init__(self, screen, snap, **kw):
        kw.setdefault("size_hint", (0.86, 0.86))
        super().__init__(screen, **kw)
        self.snap = snap
        self.nid = snap["id"]
        head = BoxLayout(size_hint_y=None, height=dp(100), spacing=dp(12))
        head.add_widget(tex_image(screen.sprites.tex.get("npc_%s_down_0" % snap.get("prof", "")), (dp(56), dp(84))))
        self.head_lbl = Label(markup=True, font_size=sp(16), color=GOLD_TXT, halign="left", valign="middle")
        self.head_lbl.bind(size=lambda l, s: setattr(l, "text_size", s))
        head.add_widget(self.head_lbl)
        self.root_box.add_widget(head)
        self.body = BoxLayout(orientation="vertical", spacing=dp(6))
        self.root_box.add_widget(self.body)
        self.root_box.add_widget(self.close_row())
        self._show(snap)
        self._ev = Clock.schedule_interval(self._poll, 0.1)

    def on_dismiss(self):
        self._ev.cancel()

    def _poll(self, dt):
        g = self.screen.game
        snap = getattr(g, "guest_npc", None) if g is not None else None
        if snap and snap.get("id") == self.nid:
            g.guest_npc = None
            if snap.get("mode") == "close":
                self.dismiss()
            else:
                self._show(snap)

    def _send(self, topic, arg=0):
        g = self.screen.game
        if g is not None and hasattr(g, "npc_action"):
            g.npc_action(topic, self.nid, arg)

    def _show(self, snap):
        self.snap = snap
        self.head_lbl.text = "[b]%s[/b]  ·  %s\n[size=%d][color=e8dcc0]%s  ·  %s %d[/color][/size]" % (
            snap.get("name", ""), snap.get("pname", ""), int(sp(13)), snap.get("rel", ""), T("Dostluk"),
            int(snap.get("friend", 0)))
        self.body.clear_widgets()
        if snap.get("mode") == "trade":
            self._trade(snap)
            return
        self.body.add_widget(wrap_label(snap.get("text", ""), 16))
        grid = GridLayout(cols=2, spacing=dp(6), size_hint_y=None)
        grid.bind(minimum_height=grid.setter("height"))
        for label, t in snap.get("opts", []):
            style = "red" if t == "bye" else ("green" if t == "trade" else "wood")
            b = flat_button(label, style=style, size_hint_y=None, height=dp(44), font_size=sp(14))
            b.bind(on_release=lambda *_a, t=t: self._send(t))
            grid.add_widget(b)
        self.body.add_widget(grid)

    def _trade(self, snap):
        g = self.screen.game
        coins = g.inventory.count(COIN) if g is not None else 0
        self.body.add_widget(wrap_label("[color=ffd27a]%d Sikke[/color]  ·  %s: %d" % (
            coins, T("Köylünün kesesi"), snap.get("purse", 0)), 14, h=dp(24)))
        sv = ScrollView()
        grid = GridLayout(cols=1, spacing=dp(4), size_hint_y=None)
        grid.bind(minimum_height=grid.setter("height"))
        for i, (it, left, price) in enumerate(snap.get("stock", [])):
            if it not in ITEMS:
                continue
            row = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(6))
            row.add_widget(Label(text="%s  ×%d" % (ITEMS[it]["name"], left), color=TEXT_LIGHT, font_size=sp(14),
                                 halign="left", text_size=(dp(260), None)))
            b = flat_button("%s (%d)" % (T("Satın al"), price), style="green" if left > 0 else "wood",
                            size_hint_x=None, width=dp(150), font_size=sp(13))
            b.bind(on_release=lambda *_a, i=i: self._send("buy", i))
            row.add_widget(b)
            grid.add_widget(row)
        for si in snap.get("sell", []):
            s = g.inventory.slots[si] if g is not None and si < len(g.inventory.slots) else None
            if not s or s[0] not in ITEMS:
                continue
            row = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(6))
            row.add_widget(Label(text="%s  ×%d" % (ITEMS[s[0]]["name"], s[1]), color=TEXT_LIGHT, font_size=sp(14),
                                 halign="left", text_size=(dp(260), None)))
            b = flat_button(T("Sat"), style="wood", size_hint_x=None, width=dp(150), font_size=sp(13))
            b.bind(on_release=lambda *_a, si=si: self._send("sell", si))
            row.add_widget(b)
            grid.add_widget(row)
        sv.add_widget(grid)
        self.body.add_widget(sv)
        back = flat_button(T("Geri"), style="wood", size_hint_y=None, height=dp(44))
        back.bind(on_release=lambda *_a: self._send("greet"))
        self.body.add_widget(back)
