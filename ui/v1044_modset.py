"""1.0.0.4.4 (kullanıcı: "Modlar ayarların içinde bulunsun"): eski Modlar penceresinin beş bölümü Ayarlar > Modlar'da.
İçerik ModManagerPanel'den aynen gelir; burada yalnız bölüm düğmeleri sırası ve durum satırı pencereye yerleşir."""
from kivy.metrics import dp
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label

from .mod_manager import ModManagerPanel
from .sidepanel import note
from .theme import IconButton


class ModSection(ModManagerPanel):
    """Açılmayan ModManagerPanel: show/refresh Ayarlar penceresinin içeriğini yeniler."""

    def __init__(self, panel):
        self.panel = panel
        self.sec = "installed"
        super().__init__(panel.app)
        self.status.parent.remove_widget(self.status)
        self.status.text = ""
        self.status.bind(text=lambda *a: self._status_row())       # söyleyecek bir şey yokken yer kaplamaz
        self.bar = GridLayout(cols=len(self.TABS), spacing=dp(6), size_hint_y=None, height=dp(46))
        self.sec_btns = {}
        for key, name, icon in self.TABS:
            b = IconButton("", {"ai": "Yapay Zekâ", "guide": "Mod Yap"}.get(key, name), kind="wood")
            b.bind(on_release=lambda _b, k=key: self.show(k))
            self.bar.add_widget(b)
            self.sec_btns[key] = b

    # ------------------------------------------------ pencereye takma
    def attach(self):
        right = self.panel.scroll.parent
        if self.bar.parent is None:
            right.add_widget(self.bar, index=right.children.index(self.panel.scroll) + 1)
            self._status_row()
        for k, b in self.sec_btns.items():
            b.restyle("green" if k == self.sec else "wood")

    def _status_row(self):
        st, on = self.status, self.bar.parent is not None and bool(self.status.text)
        if on and st.parent is None:
            self.bar.parent.add_widget(st)
        elif not on and st.parent is not None:
            st.parent.remove_widget(st)

    def detach(self):
        for w in (self.bar, self.status):
            if w.parent is not None:
                w.parent.remove_widget(w)

    def build(self, add, search=False):
        if search:                                    # Ayarlar'da arama: beş bölümün hepsinde arar
            for key, _n, _i in self.TABS:
                self.build_tab(key, add)
            return
        self.attach()
        if self.sec == "installed" and self.in_world():
            add(note("[color=ffd27a]Dünya açıkken yalnız görünüş paketleri hemen değişir. Öbür modları dünyadan çıkınca "
                     "Dünyayı Düzenle içinden açıp kapatırsın.[/color]"))
        self.build_tab(self.sec, add)

    def in_world(self):
        try:
            return self.app.sm.current == "game"
        except AttributeError:
            return False

    # ------------------------------------------------ ModManagerPanel bunları çağırır
    def show(self, key):
        if not hasattr(self, "bar"):                  # kurulurken
            return
        self.sec = key
        self.panel.show("mods")

    def refresh(self):
        if self.panel.tab == "mods" and not self.panel.query:
            y = self.panel.scroll.scroll_y
            self.panel.show("mods")
            self.panel.scroll.scroll_y = y

    def dismiss(self, *a, **k):
        self.panel.dismiss()
