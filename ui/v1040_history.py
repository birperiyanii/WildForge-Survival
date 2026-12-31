"""1.0.0.4 Sürüm Geçmişi penceresi (ana menü, sağ alt). Ortak SidePanel düzeni: solda sürümler, sağda eklenenler."""

from kivy.clock import Clock
from kivy.metrics import dp, sp
from kivy.uix.label import Label

from game.v1040.history import split
from ui.sidepanel import SidePanel, note
from ui.theme import GOLD


class HistoryPanel(SidePanel):
    TITLE = "Sürüm Geçmişi"
    MENU_W = 0.36

    def __init__(self, app, **kw):
        self.app = app
        done, soon = split()
        self.data = {v[0]: (v, False) for v in done}
        self.data.update({v[0]: (v, True) for v in soon})
        self.TABS = tuple((v[0], "%s  %s" % (v[0], v[1]), "book") for v in done) + \
            tuple((v[0], "%s  %s" % (v[0], v[1]), "clock") for v in soon)
        super().__init__(**kw)
        for b in self.tab_btns.values():
            b.font_scale = 0.9
        from ui.v1044_zoom import level
        Clock.schedule_once(lambda dt: level(list(self.tab_btns.values())), 0.05)      # sürüm adları tek yazı boyunda
        self.show(done[0][0])

    def build_tab(self, key, add):
        (num, name, items), soon = self.data[key]
        hd = Label(text="Yakında" if soon else "Eklenenler", bold=True, color=GOLD, font_size=sp(16),
                   size_hint_y=None, height=dp(28), halign="left", valign="middle")
        hd.bind(size=lambda l, s: setattr(l, "text_size", s))
        hd.search_text = "%s %s" % (num, name)
        add(hd)
        for it in items:
            n = note("•  " + it)
            n.font_size = sp(16)
            n.search_text = "%s %s %s" % (num, name, it)
            add(n)
