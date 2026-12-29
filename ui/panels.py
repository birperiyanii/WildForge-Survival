"""Envanter, üretim, sandık, duraklatma ve ölüm pencereleri."""

from kivy.clock import Clock
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.gridlayout import GridLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.modalview import ModalView
from kivy.uix.scrollview import ScrollView
from kivy.uix.widget import Widget

from game.items import ITEMS, CATEGORY_NAMES
from game.recipes import MAX_QUEUE
from game.game_state import HOTBAR
from .hud import SlotView, flat_button, PANEL_BORDER, TEXT_LIGHT
from .sprites import ui_path

GOLD_TXT = (1.0, 0.86, 0.45, 1)


def panel_bg_(w):
    from .hud import panel_bg
    return panel_bg(w, "ui_panel_dark")


def title_label(text):
    return Label(text=text, font_size=sp(20), bold=True, size_hint_y=None, height=dp(36), color=GOLD_TXT,
                 outline_width=2, outline_color=(0.12, 0.07, 0.03, 1), markup=True)


class BasePanel(ModalView):
    """Bütün pencerelerin ortak pixel art çerçevesi (koyu ahşap)."""

    def __new__(cls, *a, **kw):
        o = super().__new__(cls, *a, **kw)
        o._mk43 = (cls, a, dict(kw))                   # 1.0.0.4.3: çıkışta aynı pencere yeniden kurulabilir
        return o

    def __init__(self, screen, **kw):
        kw.setdefault("size_hint", (0.92, 0.9))
        kw.setdefault("auto_dismiss", False)
        super().__init__(background=ui_path("ui_panel_wood"), border=PANEL_BORDER,
                         background_color=(1, 1, 1, 1), overlay_color=(0, 0, 0, 0.55), **kw)
        self.screen = screen
        self.game = screen.game
        # v1.0.0.3.4: içerik bir çerçeveye konur; küçük kırmızı Kapat (X) bu çerçevenin sağ üst köşesine sabitlenir.
        from kivy.uix.floatlayout import FloatLayout as _FL
        self._frame = _FL()
        super().add_widget(self._frame)
        self._close_btn = None
        self.root_box = BoxLayout(orientation="vertical", padding=(dp(22), dp(18)), spacing=dp(8))
        self.add_widget(self.root_box)

    def add_widget(self, widget, *args, **kwargs):
        frame = getattr(self, "_frame", None)
        if frame is not None and widget is not frame:
            # ModalView içeriği ortalardı; çerçeve FloatLayout olduğundan konum ipucu olmayan öğe (0, 0)'da
            # kalıyordu (çanta penceresi çerçevenin solundan taşıyordu). Eski davranış: ortala.
            if not widget.pos_hint:
                widget.pos_hint = {"center_x": 0.5, "center_y": 0.5}
            return frame.add_widget(widget, *args, **kwargs)
        return super().add_widget(widget, *args, **kwargs)

    def remove_widget(self, widget, *args, **kwargs):
        frame = getattr(self, "_frame", None)
        if frame is not None and widget.parent is frame:
            return frame.remove_widget(widget, *args, **kwargs)
        return super().remove_widget(widget, *args, **kwargs)

    def corner_close(self):
        """Sağ üst köşede küçük Kapat; her pencerede bir tane."""
        if self._close_btn is None:
            from ui.sidepanel import close_button
            self._close_btn = close_button(self.dismiss, size=42)
            self._close_btn.pos_hint = {"right": 0.992, "top": 0.985}
            self._frame.add_widget(self._close_btn)
        return self._close_btn

    def fit_to_content(self, max_frac=0.95):
        """v1.0.0.3.7: pencere boyu içeriğe göre (sabit yükseklikli satırlar); ekranın max_frac'ını geçmez.
        Küçük ekranda başlık pencerenin üstünden taşmaz, büyük ekranda boşluk kalmaz."""
        from kivy.core.window import Window as _W
        self.size_hint_y = None

        def upd(*a):
            self.height = min(_W.height * max_frac, self.root_box.minimum_height + dp(6))
        self.root_box.bind(minimum_height=upd)
        _W.bind(height=upd)
        self.bind(on_dismiss=lambda *a: _W.unbind(height=upd))
        upd()

    def close_row(self, extra=()):
        """Eski alt satır: ek düğmeler burada kalır, Kapat sağ üst köşeye taşındı."""
        self.corner_close()
        row = BoxLayout(size_hint_y=None, height=dp(48) if extra else 0, spacing=dp(8))
        for b in extra:
            row.add_widget(b)
        return row


# ---------------------------------------------------------------- üretim
def _lock43():
    from ui.v1043_lock import CodePanel
    return CodePanel


class ChestPanel(BasePanel):
    def __init__(self, screen, chest, **kw):
        super().__init__(screen, **kw)
        self.chest = chest
        self.chest_inv = self.game.chest_inventory(chest)
        self.root_box.add_widget(title_label(ITEMS[chest["kind"]]["name"] + "  —  dokunduğun yığın karşı tarafa aktarılır"))
        body = BoxLayout(spacing=dp(16))
        left = BoxLayout(orientation="vertical")
        left.add_widget(Label(text="Envanterin", size_hint_y=None, height=dp(22), bold=True))
        self.player_scroll = ScrollView(do_scroll_x=False, bar_width=dp(4))
        self.pgrid = GridLayout(cols=9, spacing=dp(4), size_hint_y=None)
        self.pgrid.bind(minimum_height=self.pgrid.setter("height"))
        self.player_scroll.add_widget(self.pgrid)
        left.add_widget(self.player_scroll)
        right = BoxLayout(orientation="vertical", size_hint_x=0.55)
        right.add_widget(Label(text="Sandık (%d yuva)" % self.chest_inv.size, size_hint_y=None, height=dp(22), bold=True))
        big = self.chest_inv.size > 12                   # 1.0.0.4.3: 27 yuvalık özel sandıklar
        if big:
            right.size_hint_x = 0.78
        self.cgrid = GridLayout(cols=7 if big else 4, spacing=dp(5), size_hint_y=None)
        self.cgrid.bind(minimum_height=self.cgrid.setter("height"))
        right.add_widget(self.cgrid)
        right.add_widget(Widget())
        body.add_widget(left)
        body.add_widget(right)
        self.root_box.add_widget(body)
        extra = ()
        if chest["kind"] == "lock_chest":
            from game.v1043.chests43 import is_owner
            if is_owner(self.game, chest):
                b = flat_button("Şifreyi değiştir", style="wood")
                b.bind(on_release=lambda *a: screen.open_over(_lock43()(screen, chest["id"], "set")))
                extra = (Widget(), b, Widget())
        from .v1043_slots import add_name_line
        add_name_line(self, self.root_box)
        self.root_box.add_widget(self.close_row(extra))
        self.pslots, self.cslots = [], []
        for i in range(self.game.inventory.size):
            s = SlotView(screen.sprites, index=i, size_hint_y=None, height=dp(58))
            s.bind(on_release=self._to_chest)
            self.pgrid.add_widget(s)
            self.pslots.append(s)
        for i in range(self.chest_inv.size):
            s = SlotView(screen.sprites, index=i, size_hint_y=None, height=dp(54 if big else 68))
            s.bind(on_release=self._to_player)
            self.cgrid.add_widget(s)
            self.cslots.append(s)
        self.bind(on_dismiss=lambda *a: self._save())
        self.refresh()

    def _save(self):
        self.game.store_chest(self.chest, self.chest_inv)
        self.game.open_chest = None

    def _to_chest(self, s):
        from game.v1043.chests43 import accepts
        if not accepts(self.chest["kind"], self.game.inventory.slots[s.index]):
            self.game.msg("Heybe Sandığı'nın içine Heybe Sandığı konmaz.", 1.8)
            return
        if self.game.inventory.transfer_slot_to(s.index, self.chest_inv) == 0 and self.game.inventory.slots[s.index]:
            self.game.msg("Sandık dolu.", 1.5)
        self._save()
        self.game.open_chest = self.chest
        self.refresh()

    def _to_player(self, s):
        if self.chest_inv.transfer_slot_to(s.index, self.game.inventory) == 0 and self.chest_inv.slots[s.index]:
            self.game.msg("Envanter dolu.", 1.5)
        self._save()
        self.game.open_chest = self.chest
        self.refresh()

    def refresh(self):
        for s in self.pslots:
            s.set(self.game.inventory.slots[s.index])
        for s in self.cslots:
            s.set(self.chest_inv.slots[s.index])


# ---------------------------------------------------------------- duraklatma / ölüm
class CampfirePanel(BasePanel):
    def __init__(self, screen, fire, **kw):
        super().__init__(screen, size_hint=(0.5, 0.7), **kw)
        self.fire = fire
        self.root_box.add_widget(title_label("Kamp Ateşi"))
        self.info = Label(text="", font_size=sp(14), halign="center", markup=True, size_hint_y=None)
        self.info.bind(texture_size=lambda l, t: setattr(l, "height", t[1] + dp(6)))   # v1.0.0.3.7: satırlar sığar
        self.root_box.add_widget(self.info)
        for text, action in (("Odun Ekle (+90 sn)", "fuel"), ("Et / Balık Pişir", "cook"),
                             ("Su Kaynat (kase su)", "boil"), ("Söndür", "extinguish")):
            b = flat_button(text, size_hint_y=None, height=dp(42))
            b.bind(on_release=lambda btn, a=action: self._do(a))
            self.root_box.add_widget(b)
        self.root_box.add_widget(self.close_row())
        self.bind(on_dismiss=lambda *a: setattr(self.game, "open_campfire", None))
        self.refresh()
        self.fit_to_content()

    def _do(self, action):
        self.game.campfire_action(self.fire, action)
        self.refresh()

    def refresh(self):
        f = self.fire
        lit = f["state"] == "lit"
        g = self.game
        self.info.text = "%s  ·  Yakıt: %d sn\nOdun: %d   Çiğ et: %d   Kase su: %d" % (
            "[color=ffaa44]Yanıyor[/color]" if lit else "[color=aaaaaa]Sönük[/color]",
            f["data"].get("fuel", 0), g.inventory.count("wood"), g.inventory.count("raw_meat"),
            g.inventory.count("bowl_water"))


class StatCard(BoxLayout):
    """Renkli çerçeveli değer kartı (görsel 4): başlık, büyük değer ya da çubuk, alt yazı."""

    def __init__(self, icon, name, value, frac=None, sub="", col=(0.85, 0.75, 0.5), **kw):
        super().__init__(orientation="vertical", padding=(dp(10), dp(6)), spacing=dp(2), **kw)
        from kivy.graphics import Color as _C, Rectangle as _R, Line as _L
        with self.canvas.before:
            _C(0.12, 0.08, 0.05, 0.85)
            self._bg = _R()
            _C(col[0], col[1], col[2], 1)
            self._ln = _L(width=dp(1.6))
        self.bind(pos=self._u, size=self._u)
        top = BoxLayout(size_hint_y=None, height=dp(24), spacing=dp(6))
        ic = Widget(size_hint_x=None, width=dp(22))
        tex = self_icon(icon)
        with ic.canvas:
            _C(1, 1, 1, 1)
            r = _R(texture=tex) if not isinstance(tex, str) else _R(source=tex)
        ic.bind(pos=lambda w, v, r=r: setattr(r, "pos", (w.x, w.center_y - dp(10))),
                size=lambda w, v, r=r: setattr(r, "size", (dp(20), dp(20))))
        top.add_widget(ic)
        lb = Label(text="[b]%s[/b]" % name, markup=True, font_size=sp(15), color=TEXT_LIGHT, halign="left",
                   valign="middle")
        lb.bind(size=lambda l, s_: setattr(l, "text_size", s_))
        top.add_widget(lb)
        self.add_widget(top)
        if frac is not None:
            bar = Widget(size_hint_y=None, height=dp(22))
            with bar.canvas:
                _C(0.08, 0.05, 0.03, 1)
                bg = _R()
                _C(col[0], col[1], col[2], 1)
                fg = _R()
            txt = Label(text="[b]%s[/b]" % value, markup=True, font_size=sp(14), color=(1, 1, 1, 1),
                        outline_width=1, outline_color=(0, 0, 0, 1))

            def lay(w, v, bg=bg, fg=fg, txt=txt):
                bg.pos, bg.size = w.pos, w.size
                fg.pos, fg.size = w.pos, (w.width * max(0.0, min(1.0, frac)), w.height)
                txt.pos, txt.size = w.pos, w.size
            bar.bind(pos=lay, size=lay)
            bar.add_widget(txt)
            self.add_widget(bar)
        else:
            self.add_widget(Label(text="[b]%s[/b]" % value, markup=True, font_size=sp(20), color=TEXT_LIGHT))
            if sub:
                self.add_widget(Label(text=sub, font_size=sp(12), color=(0.85, 0.8, 0.68, 1), size_hint_y=None,
                                      height=dp(16)))

    def _u(self, *a):
        self._bg.pos, self._bg.size = self.pos, self.size
        self._ln.rectangle = (self.x + dp(1), self.y + dp(1), self.width - dp(2), self.height - dp(2))


def self_icon(name):
    """HUD dokusu varsa (kalp, but, damla...) onu, yoksa arayüz simgesini döndürür."""
    try:
        from kivy.app import App
        hud = App.get_running_app().sprites.hud
        if name in hud:
            return hud[name]
    except Exception:
        pass
    return ui_path("ui_ic_" + name)


def section(text):
    return Label(text="[b]%s[/b]" % text, markup=True, font_size=sp(15), color=GOLD_TXT, size_hint_y=None,
                 height=dp(22), halign="left", valign="middle", text_size=(dp(600), None))


class DeathPanel(ModalView):
    """v1.0.0 kullanıcı görseli ve ölçü belgesi (1280×720 referans): parşömen pencere 936×536, başlık 78 yüksek,
    kurdele 648×52, simge + elmaslı ayraç, 3 satır açıklama (satır ~30), bilgi şeridi 784×44, düğmeler 78 yüksek
    (Acımasız: 2 × 374, aralık 36 · diğer modlar: 3 × 248, aralık 20). Bütün ölçüler ekranla orantılı."""
    REF = (172, 92, 936, 536)

    def __init__(self, screen, **kw):
        from kivy.core.window import Window as _W
        from kivy.graphics import Color as _C, Rectangle as _R, BorderImage
        from kivy.uix.floatlayout import FloatLayout
        from kivy.uix.image import Image
        from .theme import IconButton, TITLE_FONT
        from game.modes import MODES
        from .theme import ui_k
        k = min(_W.width / 1280.0, _W.height / 720.0) * ui_k()
        self.k = k
        super().__init__(size_hint=(None, None), size=(936 * k, 536 * k), auto_dismiss=False,
                         background="", background_color=(0, 0, 0, 0), overlay_color=(16 / 255., 10 / 255., 5 / 255., 0.42),
                         **kw)
        self.screen = screen
        g = self.game = screen.game
        over = g.game_over
        ink = (0x3B / 255., 0x23 / 255., 0x11 / 255., 1)
        root = FloatLayout()
        with root.canvas.before:
            _C(1, 1, 1, 1)
            frame = BorderImage(source=ui_path("ui_parchment"), border=(10, 10, 10, 10),
                                display_border=[38 * k] * 4)
        root.bind(pos=lambda w, v: setattr(frame, "pos", w.pos), size=lambda w, v: setattr(frame, "size", w.size))
        self.root_box = root
        self.add_widget(root)

        def place(w, x, y, ww, hh):
            """Referans (1280×720) koordinatları → pencere içi."""
            w.size_hint = (None, None)
            w.size = (ww * k, hh * k)
            w.pos_hint = {"x": (x - self.REF[0]) / float(self.REF[2]),
                          "top": 1 - (y - self.REF[1]) / float(self.REF[3])}
            root.add_widget(w)
            return w
        mname = MODES.get(g.mode, {}).get("name", g.mode)
        if over:
            title, rtxt = "Macera Sona Erdi", "Sebep: %s" % (g.death_cause or "Bilinmeyen")
            lines = ("Acımasız modda ölüm kalıcıdır.", "%d gün hayatta kaldın. Bu dünya silindi." % g.day,
                     "Hiçbir eşya ya da ilerleme yeni koşuya aktarılmaz.")
        elif g.mode == "infinite":
            title, rtxt = "Sonsuz Hayatta Kalma Modu", "Mod: Sonsuz"
            lines = ("Sonsuz hayatta kalma modundasın.", "Ölüm kalıcı değildir, dünyan silinmez." if g.rules.get("keep_inventory", False) else
                     getattr(g, "corpse_note", "Eşyaların ölüm yerine düştü."),
                     "Sonsuz günler boyunca keşfet, inşa et ve hayatta kal!")
        else:
            title, rtxt = "Öldün", "Mod: %s" % mname
            lines = ("%s modundasın." % mname, "Ölüm nedeni: %s" % (g.death_cause or "Bilinmeyen"),
                     "Envanterin ve dünyan korunuyor." if g.rules.get("keep_inventory", False)
                     else getattr(g, "corpse_note", "Eşyaların ölüm yerinde."))
        self.title_lbl = place(Label(text=title, font_name=TITLE_FONT, font_size=46 * k, color=(0xB8 / 255., 0x2B / 255., 0x22 / 255., 1),
                                     outline_width=max(2, int(3 * k)), outline_color=(0x24 / 255., 0x0B / 255., 0x08 / 255., 1),
                                     halign="center", valign="middle", shorten=True), 212, 142, 856, 78)
        self.title_lbl.text_size = self.title_lbl.size
        rib = place(Image(source=ui_path("ui_ribbon"), allow_stretch=True, keep_ratio=False), 316, 216, 648, 52)
        rib.texture.mag_filter = "nearest" if rib.texture else None
        self.ribbon_lbl = place(Label(text=rtxt, bold=True, font_size=25 * k, color=(0x4A / 255., 0x2C / 255., 0x14 / 255., 1),
                                      halign="center", valign="middle", shorten=True), 360, 218, 560, 40)
        self.ribbon_lbl.text_size = self.ribbon_lbl.size
        # ayraç: iki çizgi + elmaslar + ortada simge
        div = Widget()
        place(div, 454, 292, 372, 16)
        with div.canvas:
            _C(0x8C / 255., 0x68 / 255., 0x42 / 255., 1)
            l1, l2 = _R(), _R()
            d1, d2 = _R(), _R()
        def upd_div(w, *a):
            cy, gapw = w.center_y, 46 * k
            l1.pos, l1.size = (w.x, cy - k), (w.width / 2 - gapw - 12 * k, 2 * k)
            l2.pos, l2.size = (w.center_x + gapw + 12 * k, cy - k), (w.width / 2 - gapw - 12 * k, 2 * k)
            d1.pos, d1.size = (w.center_x - gapw - 10 * k, cy - 4 * k), (8 * k, 8 * k)
            d2.pos, d2.size = (w.center_x + gapw + 2 * k, cy - 4 * k), (8 * k, 8 * k)
        div.bind(pos=upd_div, size=upd_div)
        upd_div(div)
        if over:
            place(Image(source=ui_path("ui_ic_skull"), allow_stretch=True), 620, 274, 40, 40)
        else:
            place(Image(source=ui_path("ui_ic_heart"), allow_stretch=True), 608, 270, 46, 42)
            place(Image(source=ui_path("ui_ic_infinity"), allow_stretch=True), 636, 292, 40, 26)
        for n, (txt, y) in enumerate(zip(lines, (334, 364, 394))):
            lb = place(Label(text=txt, bold=True, font_size=21 * k,
                             color=(0xA8 / 255., 0x28 / 255., 0x1E / 255., 1) if n == 0 else ink,
                             halign="center", valign="middle", shorten=True), 232, y, 816, 30)
            lb.text_size = lb.size
        self.info_lbls = lines
        # bilgi şeridi
        strip = Widget()
        place(strip, 248, 436, 784, 44)
        with strip.canvas:
            _C(1, 1, 1, 1)
            sb_ = BorderImage(source=ui_path("ui_parch_inset"), border=(4, 4, 4, 4), display_border=[4 * k] * 4)
        def upd_strip(w, *a):
            sb_.pos, sb_.size = w.pos, w.size
        strip.bind(pos=upd_strip, size=upd_strip)
        upd_strip(strip)
        if over:
            place(Image(source=ui_path("ui_ic_medal"), allow_stretch=True), 330, 446, 22, 24)
        self.best_lbl = place(Label(text=self._best_text(over), bold=True, font_size=20 * k, color=ink,
                                    halign="center", valign="middle", shorten=True, markup=True),
                              (358 if over else 256), 436, (660 if over else 768), 44)
        self.best_lbl.text_size = self.best_lbl.size
        # düğmeler
        if over:                                     # v1.0.0.3.4: + hayalet olarak seyirci
            nb = place(IconButton("dash", "Yeni Koşu", kind="green"), 248, 494, 248, 78)
            nb.bind(on_release=lambda *a: self._new_run())
            gb = place(IconButton("eye", "Hayalet Ol", kind="wood"), 516, 494, 248, 78)
            gb.bind(on_release=lambda *a: self._ghost())
            mb = place(IconButton("house", "Ana Menü", kind="red"), 784, 494, 248, 78)
            mb.bind(on_release=lambda *a: self._go())
            self.btn_new_run, self.btn_ghost = nb, gb
        else:
            rb = place(IconButton("sprout", "Yeniden Doğ", kind="green"), 248, 494, 248, 78)
            rb.bind(on_release=lambda *a: self._go())
            sv = place(IconButton("save", "Kaydet", kind="green"), 516, 494, 248, 78)
            sv.bind(on_release=lambda *a: self._save())
            hb = place(IconButton("house", "Ana Menü", kind="green"), 784, 494, 248, 78)
            hb.bind(on_release=lambda *a: self._menu())
            self.btn_respawn, self.btn_save, self.btn_menu = rb, sv, hb
        for b in [w for w in root.children if isinstance(w, IconButton)]:
            b.font_scale = 1.25

    def _best_text(self, over):
        g = self.game
        if over:
            runs = self.screen.app.store.runs() if hasattr(self.screen.app, "store") else []
            if runs:
                b = max(runs, key=lambda r: r.get("days", 0))
                return "En iyi koşu: %d gün (%s) · Arşivde %d koşu" % (b.get("days", 0), b.get("name", "?"), len(runs))
            return "İlk koşun arşive yazıldı."
        cur = g.day - int(g.__dict__.get("stats", {}).get("life_start", 1)) + 1
        best = max(cur, int(g.__dict__.get("stats", {}).get("best_life", 0)))
        return "Mevcut Koşu: %d gün   [color=8c6842]|[/color]   En İyi Koşu: %d gün (%s)" % (
            cur, best, g.world_name or "Dünya")

    def _ghost(self):
        """v1.0.0.3.4 Acımasız: dünyada hayalet olarak, yalnız seyirci dolaş (hiçbir şey değiştirilemez)."""
        self.game.become_ghost()
        self.dismiss()

    def _new_run(self):
        opts = {k: v for k, v in (self.game.options or {}).items() if not k.startswith("_")}
        self.dismiss()
        self.screen.end_adventure()
        self.screen.app.new_brutal_run(opts)

    def _save(self):
        self.screen.save_game()
        self.best_lbl.text = "Dünya kaydedildi."

    def _menu(self):
        self.screen.save_game(quiet=True)
        self.game.respawn()
        self.dismiss()
        self.screen.end_adventure()

    def _go(self):
        if self.game.game_over:
            self.dismiss()
            self.screen.end_adventure()
        else:
            self.game.respawn()
            self.dismiss()


from .pause import PauseMenu  # noqa: E402,F401  (v0.5.1: görsel 2 birebir)
from .healthui import HealthPanel  # noqa: E402,F401  (v0.5.1: görsel 4 birebir)
from .craftpanel import CraftPanel  # noqa: E402,F401  (v0.5.1: referans görsel)
from .v1043_inv import InventoryPanel, KesePanel  # noqa: E402,F401  (1.0.0.4.3: 6x9 envanter ve kese)
