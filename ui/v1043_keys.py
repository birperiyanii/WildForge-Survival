"""1.0.0.4.3 "Tuş ekle" (kullanıcı kararı 2026-12-28 00:55): Tek düğme modunda da istenen 12 tuş ekrana eklenir; sürüklenir,
boyutlanır, kaldırılır. Varsayılan ekran değişmez. settings["hud_added"] = eklenen anahtarlar."""

from kivy.metrics import dp, sp
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label

from ui.theme import GOLD, IconButton

SPLIT = ("use", "block", "dodge")
EXTRA = {"x_build": ("build", "İnşa"), "x_craft": ("hammer", "Üretim"), "x_map": ("compass", "Harita"), "x_bag": ("bag", "Çanta"),
         "x_journal": ("book", "Günlük"), "x_eat": ("meat", "Ye"), "x_drink": ("drop", "İç"), "x_band": ("heart", "Bandaj"),
         "x_mod": ("book", "Mod")}                     # 1.0.0.4.4: tuşla açılan mod penceresi olan dünyada kendiliğinden görünür
ORDER = ("use", "block", "dodge", "run") + tuple(EXTRA)
NAMES = {"use": "Kullan", "block": "Savun", "dodge": "Kaçın", "run": "Koş"}
NAMES.update({k: v[1] for k, v in EXTRA.items()})


def has_mod(game):
    if game is None or not getattr(game, "mods", None):
        return False
    from game.v1044.modwin44 import by_key
    return bool(by_key(game))
SIZE = 0.125


def added(settings):
    return [k for k in (settings.get("hud_added") or []) if k in NAMES]


def on_screen(screen, k):
    st = screen.app.settings
    if k in ("run", "x_mod"):
        return k not in (st.get("hud_hidden") or [])
    if k in SPLIT and st.get("button_mode", "single") == "split":
        return k not in (st.get("hud_hidden") or [])
    return k in added(st)


def absent(screen):
    """Ne oyunda ne düzenleyicide görünen tuşlar."""
    st = screen.app.settings
    a = set(added(st))
    out = {k for k in EXTRA if k not in a and k != "x_mod"} | {"journal", "creative"}      # 1.0.0.4.4: ikisi de oyun ekranında yok
    if st.get("button_mode", "single") != "split":
        out |= {k for k in SPLIT if k not in a}
    if not on_screen(screen, "x_mod") or not has_mod(getattr(screen, "game", None)):
        out.add("x_mod")
    return out


def toggle(screen, k):
    st = screen.app.settings
    hid = set(st.get("hud_hidden") or [])
    on = on_screen(screen, k)
    if k in ("run", "x_mod") or (k in SPLIT and st.get("button_mode", "single") == "split"):
        hid ^= {k}
        screen.app.set_setting("hud_hidden", sorted(hid))
    else:
        a = added(st)
        a = [q for q in a if q != k] if on else a + [k]
        screen.app.set_setting("hud_added", a)
        if k in hid:
            screen.app.set_setting("hud_hidden", sorted(hid - {k}))


def _open_mod(screen):
    from ui.v1044_modwin import open_key
    open_key(screen)


def make(screen, root):
    """Kısayol düğmeleri; hepsi kurulur, eklenmeyenler ekran dışında durur."""
    from ui.panels import CraftPanel
    from ui.panels2 import JournalPanel
    from ui.i18n import t
    act = {"x_build": lambda: screen.toggle_build(), "x_craft": lambda: screen.open_panel(CraftPanel(screen)),
           "x_map": lambda: screen.open_map(), "x_bag": lambda: screen._open_bag(),
           "x_journal": lambda: screen.open_panel(JournalPanel(screen)),
           "x_eat": lambda: screen.game.do43("quick43", "food"), "x_drink": lambda: screen.game.do43("quick43", "water"),
           "x_band": lambda: screen.game.do43("quick43", "bandage"), "x_mod": lambda: _open_mod(screen)}
    out = {}
    for k, (ic, nm) in EXTRA.items():
        b = IconButton(ic, t(nm), kind="round", size_hint=(None, None))
        b.bind(on_release=lambda w, f=act[k]: screen.game is not None and f())
        root.add_widget(b)
        out[k] = b
    return out


def spots(W, H):
    """Eklenen tuşların ilk yeri: Vur düğmesinin sol üstünde üçerli sütunlar; oyuncu sonra sürükler."""
    h = float(H)
    out = {}
    for i, k in enumerate(EXTRA):
        x = W - (0.44 + 0.135 * (i // 3)) * h                # Vur düğmesinin solunda, saat plakasının altında üçerli
        y = (0.46 + 0.135 * (i % 3)) * h
        out[k] = [x / W, min(0.93, y / h), 1.0]
    out["x_mod"] = [(W - 0.30 * h) / W, 0.46, 1.0]
    return out


class AddKeys(object):
    """Düzenleyicinin üstünde açılan liste."""

    def __init__(self, editor):
        from kivy.uix.modalview import ModalView
        from kivy.uix.boxlayout import BoxLayout
        from ui.hud import PANEL_BORDER
        from ui.sidepanel import close_button
        from ui.sprites import ui_path
        self.editor, self.screen = editor, editor.screen
        self.m = m = ModalView(size_hint=(None, None), size=(dp(470), dp(300)), background=ui_path("ui_panel_wood"), border=PANEL_BORDER,
                               background_color=(1, 1, 1, 1), overlay_color=(0, 0, 0, 0.3), auto_dismiss=True)
        box = BoxLayout(orientation="vertical", padding=dp(16), spacing=dp(8))
        top = BoxLayout(size_hint_y=None, height=dp(42))
        top.add_widget(Label(text="Tuşları aç / kapat", bold=True, color=GOLD, font_size=sp(20)))
        top.add_widget(close_button(m.dismiss))
        box.add_widget(top)
        gr = GridLayout(cols=3, spacing=dp(7))
        self.btns = {}
        for k in ORDER:
            b = IconButton("", "", kind="wood")
            b.font_scale = 0.9
            b.bind(on_release=lambda w, k=k: self._tap(k))
            gr.add_widget(b)
            self.btns[k] = b
        box.add_widget(gr)
        m.add_widget(box)
        self._show()
        m.open()

    def _show(self):
        for k, b in self.btns.items():
            on = on_screen(self.screen, k)
            b.text = "%s: %s" % (NAMES[k], "Açık" if on else "Kapalı")
            b.restyle("green" if on else "wood")

    def _tap(self, k):
        toggle(self.screen, k)
        self._show()
        ed = self.editor
        ed.sel = k if on_screen(self.screen, k) else None
        self.screen.apply_layout(ed.layout)
        from kivy.clock import Clock
        Clock.schedule_once(lambda dt: ed._sync(), 0)
