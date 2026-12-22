"""v1.0.0.3.6 Asa Tezgâhı: Usta Asa'nın hangi büyüyü yapacağı burada seçilir (oyun içinde ayrı panel yok)."""
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView

from game.items import ITEMS
from .hud import flat_button, TEXT_LIGHT
from .panels import BasePanel, title_label, GOLD_TXT


class MasterStaffPanel(BasePanel):
    def __init__(self, screen, **kw):
        kw.setdefault("size_hint", (0.8, 0.86))
        super().__init__(screen, **kw)
        self.root_box.add_widget(title_label("Usta Asa · Büyü Seçimi"))
        self.info = Label(text="Çantandaki Usta Asanın yapacağı büyüyü seç. Asa, sen değiştirene kadar bu büyüyü "
                               "yapar.", font_size=sp(14), color=TEXT_LIGHT, size_hint_y=None, height=dp(40),
                          halign="center")
        self.info.bind(size=lambda l, s: setattr(l, "text_size", s))
        self.root_box.add_widget(self.info)
        sv = ScrollView()
        self.box = GridLayout(cols=1, spacing=dp(10), size_hint_y=None)
        self.box.bind(minimum_height=self.box.setter("height"))
        sv.add_widget(self.box)
        self.root_box.add_widget(sv)
        self.btns = {}
        self.root_box.add_widget(self.close_row([]))
        self.refresh()

    def refresh(self):
        from game.v110 import spells as SP
        from game.v1036_staffs import staff_spell
        g = self.game
        self.box.clear_widgets()
        self.btns = {}
        staffs = g.master_staff_slots()
        if not staffs:
            lb = Label(text="Çantanda Usta Asa yok. Usta Asa'yı bu tezgâhta, okulun 6 büyüsünü de öğrenince "
                            "üretebilirsin.", font_size=sp(15), color=TEXT_LIGHT, size_hint_y=None, height=dp(60),
                       halign="center")
            lb.bind(size=lambda l, s: setattr(l, "text_size", s))
            self.box.add_widget(lb)
            return
        for idx, sc in staffs:
            s = g.inventory.slots[idx]
            cur = staff_spell(s)
            self.box.add_widget(Label(text="[b]%s[/b]  ·  şu an: %s" % (ITEMS[s[0]]["name"], SP.SPELLS[cur]["name"]),
                                      markup=True, font_size=sp(16), color=GOLD_TXT, size_hint_y=None,
                                      height=dp(28)))
            grid = GridLayout(cols=3, spacing=dp(6), size_hint_y=None, height=dp(2 * 48 + 6))
            for sid in SP.spells_of(sc):
                b = flat_button(SP.SPELLS[sid]["name"], style="green" if sid == cur else "wood", font_size=sp(14))
                b.bind(on_release=lambda *a, i=idx, s_=sid: self._pick(i, s_))
                grid.add_widget(b)
                self.btns[(idx, sid)] = b
            self.box.add_widget(grid)

    def _pick(self, idx, sid):
        if self.game.set_master_spell(idx, sid):
            self.refresh()
