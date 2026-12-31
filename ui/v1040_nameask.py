"""1.0.0.4 tek satırlık yazı sorma penceresi (istasyon adı, dünya parolası)."""
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.modalview import ModalView
from kivy.uix.textinput import TextInput

from .sprites import ui_path


class NameAsk(ModalView):
    def __init__(self, head, value, on_ok, password=False, limit=16, ok="Kaydet", **kw):
        from ui.theme import IconButton, title
        from ui.sidepanel import close_button
        from ui.v1044_zoom import enter, pre
        pre()
        super().__init__(size_hint=(None, None), size=(dp(460), dp(190)), auto_dismiss=False,
                         overlay_color=(0, 0, 0, 0.55),
                         pos_hint={"center_x": 0.5, "top": 0.94},
                         background=ui_path("ui_panel_wood"), border=(24, 24, 24, 24), **kw)
        enter(self)                                        # 1.0.0.4.4 Pencere içi boyutu
        self.on_ok, self.limit = on_ok, limit
        box = BoxLayout(orientation="vertical", padding=dp(16), spacing=dp(8))
        top = BoxLayout(size_hint_y=None, height=dp(46))
        top.add_widget(title(head, 20))
        self.btn_close = close_button(self.dismiss)
        top.add_widget(self.btn_close)
        box.add_widget(top)
        self.inp = TextInput(text=value or "", multiline=False, size_hint_y=None, height=dp(42), font_size=sp(16),
                             background_normal=ui_path("ui_input"), background_active=ui_path("ui_input"),
                             foreground_color=(1, 0.95, 0.85, 1), cursor_color=(1, 0.9, 0.6, 1), password=password)
        self.inp.bind(text=self._cut, on_text_validate=lambda *a: self._save())
        box.add_widget(self.inp)
        self.btn_ok = IconButton("check", ok, kind="green", size_hint_y=None, height=dp(46))
        self.btn_ok.bind(on_release=lambda *a: self._save())
        box.add_widget(self.btn_ok)
        self.add_widget(box)

    def _cut(self, inp, text):
        if len(text) > self.limit:
            inp.text = text[:self.limit]

    def _save(self):
        self.dismiss()
        self.on_ok(self.inp.text.strip())
