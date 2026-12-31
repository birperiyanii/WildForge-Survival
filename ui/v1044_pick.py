"""1.0.0.4.4 Ayarlar > Tema ve Doku içindeki küçük resimli seçimler (giriş arka planı, yükleme ekranı, uygulama simgesi)."""
from kivy.graphics import BorderImage, Color, Rectangle
from kivy.metrics import dp, sp
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.widget import Widget


class Tile(ButtonBehavior, Widget):
    def __init__(self, sid, name, pics, h, square=False):
        from kivy.core.image import Image as Im
        from ui.pause import Icon
        from ui.sprites import ui_path
        super().__init__(size_hint_y=None, height=h)
        self.sid, self.square = sid, square
        with self.canvas.before:
            Color(1, 1, 1, 1)
            self._f = BorderImage(source=ui_path("ui_slot"), border=(8, 8, 8, 8))
        self.pics = []
        with self.canvas:
            Color(1, 1, 1, 1)
            for p in pics:
                t = Im(p).texture
                t.mag_filter, t.min_filter = "nearest", "linear"
                self.pics.append(Rectangle(texture=t))
        self.lbl = Label(text=name, bold=True, halign="center", valign="middle", shorten=True, shorten_from="right")
        self.ok = Icon("check")
        self.add_widget(self.lbl)
        self.add_widget(self.ok)
        self.bind(pos=self._lay, size=self._lay)

    def _lay(self, *a):
        p, th = dp(5), dp(24)
        x, y, w, h = self.x + p, self.y + th, self.width - 2 * p, self.height - th - p
        self._f.pos, self._f.size, self._f.display_border = self.pos, self.size, [dp(6)] * 4
        if self.square:
            q = min(w, h)
            x, w, y, h = x + (w - q) / 2, q, y + (h - q) / 2, q
        if len(self.pics) == 1:
            self.pics[0].pos, self.pics[0].size = (x, y), (w, h)
        for i, r in enumerate(self.pics if len(self.pics) > 1 else ()):
            r.pos, r.size = (x + (i % 2) * w / 2, y + (1 - i // 2) * h / 2), (w / 2, h / 2)
        self.lbl.pos, self.lbl.size = (self.x + p, self.y), (self.width - 2 * p, th)
        self.lbl.text_size = self.lbl.size
        self.lbl.font_size = sp(12.5)
        self.ok.size = (dp(24), dp(24))
        self.ok.pos = (self.x + self.width - dp(30), self.y + self.height - dp(30))

    def mark(self, on):
        from ui.sprites import ui_path
        self._f.source = ui_path("ui_slot_sel" if on else "ui_slot")
        self.ok.opacity = 1 if on else 0


def grid(panel, add, title, icon, words, opts, cur, key, cols=3, h=96, square=False, info=None):
    """opts: (kimlik, ad, [resim yolları]). Seçilen kimlik key ayarına yazılır; döndürdüğü: {kimlik: kutu}."""
    from ui.theme import setting_row
    app, tiles = panel.app, {}

    def pick(sid):
        app.set_setting(key, sid)
        for k, w in tiles.items():
            w.mark(k == sid)
    n = (len(opts) + cols - 1) // cols
    gl = GridLayout(cols=cols, spacing=dp(6), size_hint_y=None, height=dp(h) * n + dp(6) * (n - 1))
    for sid, name, pics in opts:
        t = tiles[sid] = Tile(sid, name, pics, dp(h), square)
        t.bind(on_release=lambda b: pick(b.sid))
        t.mark(sid == cur)
        gl.add_widget(t)
    head = setting_row(title, Widget(size_hint_x=0.02), icon, height=34)
    gl.search_text = head.search_text = words + " " + " ".join(o[1] for o in opts).lower()
    add(head)
    if info:
        from ui.frontend import note
        w = note(info)
        w.search_text = gl.search_text
        add(w)
    add(gl)
    return tiles
