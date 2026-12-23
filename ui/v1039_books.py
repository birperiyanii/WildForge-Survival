"""1.0.0.3.9 Büyü Masası · Kitaba Büyü Yaz: Boş Büyü Kitabı'na hangi büyünün yazılacağını oyuncu seçer.

Yalnızca bilinen büyüler listelenir (kullanıcı kararı "Bildikleri"). Asa Tezgâhı'ndaki Usta Asa seçim penceresiyle
aynı düzen (ui/staffui.py): başlık, açıklama, okul okul büyü düğmeleri, sağ üstte kapat.
Açılış: Büyü Masası'nın üretim penceresindeki "Kitaba Büyü Yaz" düğmesi."""
from kivy.metrics import dp, sp
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView

from .hud import flat_button, TEXT_LIGHT
from .panels import BasePanel, title_label, GOLD_TXT

TIER = {1: "I", 2: "II", 3: "III"}


class SpellWritePanel(BasePanel):
    def __init__(self, screen, **kw):
        kw.setdefault("size_hint", (0.8, 0.86))
        super().__init__(screen, **kw)
        self.root_box.add_widget(title_label("Büyü Masası · Kitaba Büyü Yaz"))
        self.info = Label(text="", font_size=sp(14), color=TEXT_LIGHT, size_hint_y=None, height=dp(44),
                          halign="center", markup=True)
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
        from game.v1039.books import BLANK
        g = self.game
        self.box.clear_widgets()
        self.btns = {}
        n = g.inventory.count(BLANK)
        free = g.rules.get("creative")
        self.info.text = ("Çantanda [b]%d[/b] Boş Büyü Kitabı var. Bir büyüye dokun: kitaba yazılır, okunduğunda o "
                          "büyüyü öğretir." % n) if not free else \
            "Yaratıcı mod: boş kitap gerekmez. Bir büyüye dokun: kitaba yazılır."
        known = g.writable_spells()
        if not known:
            lb = Label(text="Henüz bildiğin büyü yok. Büyüleri kitaplardan, parşömenlerden, öğretmenlerden ya da "
                            "Büyü Kitabı'ndaki araştırmayla öğrenebilirsin.", font_size=sp(15), color=TEXT_LIGHT,
                       size_hint_y=None, height=dp(60), halign="center")
            lb.bind(size=lambda l, s: setattr(l, "text_size", s))
            self.box.add_widget(lb)
            return
        can = free or n > 0
        for sc, sd in SP.SCHOOLS.items():
            sids = [s for s in known if SP.SPELLS[s]["school"] == sc]
            if not sids:
                continue
            self.box.add_widget(Label(text="[b]%s[/b]" % sd["name"], markup=True, font_size=sp(16), color=GOLD_TXT,
                                      size_hint_y=None, height=dp(28)))
            rows = (len(sids) + 2) // 3
            grid = GridLayout(cols=3, spacing=dp(6), size_hint_y=None, height=dp(rows * 48 + (rows - 1) * 6))
            for sid in sids:
                d = SP.SPELLS[sid]
                b = flat_button("%s %s" % (d["name"], TIER[d["tier"]]), style="green" if can else "wood",
                                font_size=sp(14))
                b.bind(on_release=lambda *a, s_=sid: self._write(s_))
                grid.add_widget(b)
                self.btns[sid] = b
            self.box.add_widget(grid)

    def _write(self, sid):
        g = self.game
        ok = g.write_spell_book(sid)
        last = g.messages[-1][0] if getattr(g, "messages", None) else ""
        self.refresh()
        if last:
            self.info.text = ("[color=a0e080]%s[/color]" if ok else "[color=f0a070]%s[/color]") % last

