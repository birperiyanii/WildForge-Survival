"""1.0.0.3.9 Tuş Düzenleyici paneli (kullanıcı isteği, onaylı örnek tus-paneli-ornek.png, 3. sütun).

"Tuş yerleşimini düzenle" ekranındaki bütün düzenleme düğmeleri (Gizle/Göster, Küçült, Büyüt, Sıfırla, Vazgeç,
Kaydet) ve "Seçili: ... ölçek %" yazısı ekranda tek bir panelin içindedir:
- Başlık çubuğundan ("Tuş Düzenleyici (sürükleyerek taşı)") sürüklenince panel ekranın her yerine taşınır
  (pencerenin içinde kalır). Panelin üstüne yapılan dokunuşlar alttaki HUD tuşlarına geçmez.
- "Panelin boyutu" kayar çubuğu (%60–%140) paneli ve içindekileri büyütür/küçültür (kullanıcı kararı:
  "2. Çubuk paneli boyutlar"). Küçült/Büyüt seçili tuşu boyutlamaya devam eder.
- Panelin yeri ve boyutu ayarlarda saklanır: settings["layout_panel"] = {"x", "y", "scale"} (x, y: sol alt köşe,
  pencerenin kesri olarak) ve düzenleyici bir dahaki açılışta aynı yerde, aynı boyutta açılır.
Renkler onaylı örnekteki gibi koyu ahşap zemin + altın çerçeve (oyun dünyasının üstündeki HUD parçaları gibi
temadan bağımsız); düğmeler düzenleyicinin eski düğmeleriyle aynı (temalı IconButton)."""

from kivy.graphics import Color, Rectangle, Line
from kivy.metrics import dp, sp
from kivy.uix.label import Label
from kivy.uix.widget import Widget

from ui.theme import HUD_CREAM, IconButton, WoodSlider

TITLE = "Tuş Düzenleyici  (sürükleyerek taşı)"
SIZE_LABEL = "Panelin boyutu"
SCALE_MIN, SCALE_MAX = 0.3, 1.4
SETTING = "layout_panel"
# taban ölçüler (dp, ölçek 1.0). Onaylı örnekteki gibi: başlık, "Seçili" satırı (yanında Küçült/Büyüt: seçili tuşu
# boyutlar), "Panelin boyutu" çubuğu, alt sıra Gizle/Göster · Sıfırla · Vazgeç · Kaydet
BASE_W = 420.0
PAD = 6.0
TITLE_H = 24.0
INFO_H = 30.0
SLIDER_H = 26.0
BTN_H = 32.0
GAP = 5.0
SIDE_W = 74.0          # "Seçili" satırındaki Küçült / Büyüt düğmelerinin genişliği
BASE_H = PAD + TITLE_H + GAP + INFO_H + GAP + SLIDER_H + GAP + BTN_H + PAD


class _PanelSlider(WoodSlider):
    """Kayar çubuk: sürüklerken yüzde yazısı canlı değişir, panel parmak kalkınca boyutlanır (sürükleme
    sırasında çubuk parmağın altından kaymasın)."""
    dragging = False
    on_done = None

    def on_touch_down(self, t):
        if not self.disabled and self.collide_point(*t.pos) and not getattr(t, "is_mouse_scrolling", False):
            self.dragging = True               # değer dokunuşta değişir: boyutlama parmak kalkınca
        return super().on_touch_down(t)

    def on_touch_up(self, t):
        mine = t.grab_current is self
        r = super().on_touch_up(t)
        if mine:
            self.dragging = False
            if self.on_done is not None:
                self.on_done()
        return r


def _clamp_scale(s):
    try:
        s = float(s)
    except (TypeError, ValueError):
        s = 1.0
    return min(SCALE_MAX, max(SCALE_MIN, round(s, 2)))


class LayoutPanel(Widget):
    """Tuş düzenleyicinin taşınabilir, boyutlanabilir paneli. editor: ui.hud2.LayoutEditor."""

    def __init__(self, editor, actions, prefs=None, **kw):
        kw.setdefault("size_hint", (None, None))
        super().__init__(**kw)
        self.editor = editor
        prefs = prefs if isinstance(prefs, dict) else {}
        self.scale = _clamp_scale(prefs.get("scale", 1.0))
        self._fx = prefs.get("x")                     # kesirli sol alt köşe (None: varsayılan yer)
        self._fy = prefs.get("y")
        self._drag = None
        with self.canvas.before:
            Color(0, 0, 0, 0.28)                       # hafif gölge
            self._shadow = Rectangle()
            Color(58 / 255.0, 44 / 255.0, 30 / 255.0, 0.93)
            self._bg = Rectangle()
            Color(96 / 255.0, 72 / 255.0, 44 / 255.0, 1)
            self._tbar = Rectangle()
            Color(240 / 255.0, 200 / 255.0, 90 / 255.0, 1)
            self._frame = Line(rectangle=(0, 0, 0, 0), width=1.6)
            self._grip_c = Color(250 / 255.0, 236 / 255.0, 200 / 255.0, 0.85)
            self._grip = [Rectangle() for _ in range(6)]    # ⠿ tutamak (6 nokta)
        self.title = Label(text=TITLE, bold=True, color=(250 / 255.0, 236 / 255.0, 200 / 255.0, 1),
                           halign="left", valign="middle", outline_width=1, outline_color=(0, 0, 0, 1))
        self.info = Label(text="", bold=True, color=(250 / 255.0, 220 / 255.0, 120 / 255.0, 1),
                          halign="left", valign="middle", outline_width=1, outline_color=(0, 0, 0, 1),
                          max_lines=2, shorten=True, shorten_from="right")
        self.size_lbl = Label(text=SIZE_LABEL, bold=True, color=HUD_CREAM, halign="left", valign="middle",
                              outline_width=1, outline_color=(0, 0, 0, 1))
        self.pct = Label(text="", bold=True, color=HUD_CREAM, halign="right", valign="middle",
                         outline_width=1, outline_color=(0, 0, 0, 1))
        self.slider = _PanelSlider(min=int(SCALE_MIN * 100), max=int(SCALE_MAX * 100), step=5,
                                 value=int(round(self.scale * 100)))
        for w in (self.title, self.info, self.size_lbl, self.pct, self.slider):
            self.add_widget(w)
        self.buttons = {}
        self.rows = []
        self.side_buttons = []
        for ri, row in enumerate(actions):            # [[(yazı, işlev, tür), ...], ...]; ilk sıra: Seçili satırı
            r = []
            for txt, fn, kind in row:
                b = IconButton("", txt, kind=kind)
                b.bind(on_release=fn)
                self.add_widget(b)
                self.buttons[txt] = b
                r.append(b)
            if ri == 0:
                self.side_buttons = r
            else:
                self.rows.append(r)
        self._pct_text()
        self.info.bind(text=self._fit_info)
        self.slider.bind(value=self._on_slider)
        self.slider.on_done = self._slider_done
        self.bind(pos=self._lay, size=self._lay)
        self._resize()

    # ------------------------------------------------------------------ ölçü / yer
    def eff_scale(self):
        """Kayar çubuğun ölçeği; panel pencereye sığmıyorsa sığacak kadar küçültülür."""
        s = self.scale
        par = self.editor
        W, H = (par.width or 0), (par.height or 0)
        if W > 50 and H > 50:
            s = min(s, (W * 0.98) / dp(BASE_W), (H * 0.96) / dp(BASE_H))
        return max(0.3, s)

    def _resize(self):
        k = self.eff_scale()
        cx, cy = self.center if self.width > 1 else (None, None)
        self.size = (dp(BASE_W) * k, dp(BASE_H) * k)
        if cx is not None:
            self.center = (cx, cy)
        self.clamp()

    def default_pos(self):
        """Varsayılan yer: ekranın ortası, alt sıranın (hızlı erişim) üstü (onaylı örnekteki gibi)."""
        W, H = self.editor.width or 1, self.editor.height or 1
        return (W - self.width) / 2.0, H * 0.17

    def place_saved(self):
        """Saklanan yer (kesirli) ya da varsayılan yer; pencerenin içinde kalır."""
        W, H = self.editor.width or 1, self.editor.height or 1
        if isinstance(self._fx, (int, float)) and isinstance(self._fy, (int, float)):
            self.pos = (self._fx * W, self._fy * H)
        else:
            self.pos = self.default_pos()
        self.clamp()

    def clamp(self):
        ed = self.editor
        W, H = ed.width or 1, ed.height or 1
        x0, y0 = ed.x, ed.y
        x = min(max(x0, self.x), x0 + max(0, W - self.width))
        y = min(max(y0, self.y), y0 + max(0, H - self.height))
        if (x, y) != tuple(self.pos):
            self.pos = (x, y)

    def title_rect(self):
        k = self.height / dp(BASE_H) if self.height else 1
        th = dp(TITLE_H) * k
        return self.x, (self.y + self.height) - dp(PAD) * k * 0.5 - th, self.width, th + dp(PAD) * k * 0.5

    def _lay(self, *a):
        k = self.height / dp(BASE_H) if self.height else 1

        def u(v):
            return dp(v) * k
        x, y, w, h = self.x, self.y, self.width, self.height
        self._shadow.pos, self._shadow.size = (x + u(3), y - u(3)), (w, h)
        self._bg.pos, self._bg.size = (x, y), (w, h)
        tx, ty, tw, th = self.title_rect()
        self._tbar.pos, self._tbar.size = (tx, ty), (tw, th + ((self.y + self.height) - ty - th))
        self._frame.rectangle = (x, y, w, h)
        self._frame.width = max(1.0, 1.6 * k)
        # ⠿ tutamak
        gs = max(2.0, u(3))
        gx, gy = x + u(PAD + 2), ty + th / 2.0
        for i, r in enumerate(self._grip):
            r.size = (gs, gs)
            r.pos = (gx + (i % 2) * gs * 2, gy - gs * 2.5 + (i // 2) * gs * 2)
        self.title.pos = (x + u(PAD + 18), ty)
        self.title.size = (w - u(PAD * 2 + 18), th)
        self.title.text_size = self.title.size
        self.title.font_size = max(sp(9), sp(13) * k)
        cy = ty - u(GAP)
        side = self.side_buttons
        sw = u(SIDE_W)
        for i, b in enumerate(reversed(side)):        # Seçili satırının sağında: [Küçült][Büyüt]
            b.size = (sw, u(INFO_H))
            b.pos = (x + w - u(PAD) - (i + 1) * sw - i * u(GAP), cy - u(INFO_H))
            b.font_scale = self._btn_fs(k)
        iw = w - u(PAD * 2) - len(side) * (sw + u(GAP))
        self.info.size = (iw, u(INFO_H))
        self.info.pos = (x + u(PAD), cy - u(INFO_H))
        self._info_fs = max(sp(9), sp(14) * k)
        self._fit_info()
        cy -= u(INFO_H + GAP)
        lw, pw = u(112), u(52)
        self.size_lbl.size = (lw, u(SLIDER_H))
        self.size_lbl.pos = (x + u(PAD), cy - u(SLIDER_H))
        self.size_lbl.text_size = self.size_lbl.size
        self.size_lbl.font_size = max(sp(9), sp(13) * k)
        self.pct.size = (pw, u(SLIDER_H))
        self.pct.pos = (x + w - u(PAD) - pw, cy - u(SLIDER_H))
        self.pct.text_size = self.pct.size
        self.pct.font_size = max(sp(9), sp(14) * k)
        self.slider.cursor_size = (u(24), u(24))
        self.slider.background_width = u(16)
        self.slider.padding = u(12)
        self.slider.size = (w - u(PAD * 2) - lw - pw - u(6), u(SLIDER_H))
        self.slider.pos = (x + u(PAD) + lw, cy - u(SLIDER_H))
        cy -= u(SLIDER_H + GAP)
        for r in self.rows:
            n = max(1, len(r))
            bw = (w - u(PAD * 2) - u(GAP) * (n - 1)) / n
            for i, b in enumerate(r):
                b.size = (bw, u(BTN_H))
                b.pos = (x + u(PAD) + i * (bw + u(GAP)), cy - u(BTN_H))
                b.font_scale = self._btn_fs(k)
            cy -= u(BTN_H + GAP)

    @staticmethod
    def _btn_fs(k):
        return 0.8 * k if k < 1 else 0.8 + (k - 1) * 0.4

    def _fit_info(self, *a):
        """Uzun 'Seçili' yazısı önce küçülür (en çok %25); yine sığmazsa iki satıra kayar, gerekirse kısalır."""
        base = getattr(self, "_info_fs", None)
        lb = self.info
        if not base or lb.width < 10:
            return
        lb.font_size = base
        lb.shorten = False
        lb.text_size = (None, None)
        lb.texture_update()
        tw = lb.texture_size[0]
        lb.shorten = True                             # tek satır: sığmazsa sonu '...'
        if tw > lb.width > 0:
            f = base * lb.width / float(tw)
            if f >= base * 0.75:
                lb.font_size = f
            else:                                     # iki satıra kayar (en çok 2 satır)
                lb.shorten = False
                lb.font_size = max(sp(8), min(base * 0.8, lb.height * 0.4))
        lb.text_size = lb.size

    # ------------------------------------------------------------------ kayar çubuk
    def _pct_text(self):
        self.pct.text = "%%%d" % int(round(self.scale * 100))

    def _on_slider(self, sl, v):
        s = _clamp_scale(v / 100.0)
        if abs(s - self.scale) < 0.001:
            return
        self.scale = s
        self._pct_text()
        if not sl.dragging:
            self._resize()

    def _slider_done(self):
        self._resize()
        self.save()

    def set_scale(self, s):
        """Kayar çubuğu verilen ölçeğe getirir (panel boyutlanır)."""
        self.slider.value = int(round(_clamp_scale(s) * 100))
        self.save()

    # ------------------------------------------------------------------ dokunuş
    def on_touch_down(self, t):
        if not self.collide_point(*t.pos):
            return False
        tx, ty, tw, th = self.title_rect()
        if tx <= t.x <= tx + tw and ty <= t.y <= ty + th:
            t.grab(self)
            self._drag = (t.uid, t.x - self.x, t.y - self.y)
            return True
        super().on_touch_down(t)               # düğmeler / kayar çubuk
        return True                            # panelin üstündeki dokunuş alttaki tuşlara geçmez

    def on_touch_move(self, t):
        if t.grab_current is self and self._drag and self._drag[0] == t.uid:
            _, ox, oy = self._drag
            self.pos = (t.x - ox, t.y - oy)
            self.clamp()
            return True
        if self.collide_point(*t.pos):
            super().on_touch_move(t)
            return True
        return super().on_touch_move(t)

    def on_touch_up(self, t):
        if t.grab_current is self:
            t.ungrab(self)
            if self._drag and self._drag[0] == t.uid:
                self._drag = None
                self.save()
            return True
        return super().on_touch_up(t)

    def move_to(self, x, y):
        self.pos = (x, y)
        self.clamp()
        self.save()

    # ------------------------------------------------------------------ saklama
    def prefs(self):
        W, H = self.editor.width or 1, self.editor.height or 1
        return {"x": round((self.x - self.editor.x) / W, 4), "y": round((self.y - self.editor.y) / H, 4),
                "scale": self.scale}

    def save(self):
        p = self.prefs()
        self._fx, self._fy = p["x"], p["y"]
        app = getattr(getattr(self.editor, "screen", None), "app", None)
        if app is not None and hasattr(app, "set_setting"):
            try:
                app.set_setting(SETTING, p)
            except Exception:
                pass


def attach(editor):
    """LayoutEditor'a paneli ekler; editor.info panelin 'Seçili' yazısı, editor.bar panelin kendisi olur."""
    actions = [[("Küçült", lambda *a: editor._scale(0.9), "wood"),          # Seçili satırının sağında
                ("Büyüt", lambda *a: editor._scale(1.1), "wood")],
               [("Aç/Kapat", lambda *a: _keys(editor), "green"),
                ("Gizle/Göster", lambda *a: editor._toggle_hidden(), "wood"),
                ("Sıfırla", lambda *a: editor._reset(), "wood"),
                ("Vazgeç", lambda *a: editor._done(False), "wood"),
                ("Kaydet", lambda *a: editor._done(True), "green")]]
    def _keys(ed):
        from ui.v1044_show import ShowList
        ed.keys43 = ShowList(ed)
    app = getattr(getattr(editor, "screen", None), "app", None)
    prefs = (getattr(app, "settings", None) or {}).get(SETTING)
    panel = LayoutPanel(editor, actions, prefs)
    editor.add_widget(panel)
    editor.panel = panel
    editor.bar = panel
    editor.info = panel.info
    editor.info.text = "Bir tuşu sürükle"

    def _fit(*a):
        panel._resize()
        panel.place_saved()
    editor.bind(size=_fit, pos=_fit)
    _fit()
    return panel
