"""1.0.0.4.4 "Aç/Kapat" (kullanıcı 2026-12-31: "Tuşları aç/kapat oyun içi ekranda görünen her şeyi açıp kapatabiliyor
değil mi"). Oyun ekranında görünen her parça tek yerden açılıp kapanır; tuş düzenleyicideki liste, Gizle/Göster ve
Ayarlar > Kontroller aynı ayarı kullanır. Yalnız hareket çubuğu hep açıktır."""
from kivy.uix.widget import Widget

from ui.v1043_keys import EXTRA, NAMES, SPLIT, on_screen as _key_on, toggle as _key_toggle

KEYS = ("act", "use", "block", "dodge", "run", "hotbar", "build", "pause", "chat", "mp", "pets") + tuple(EXTRA)
FIGHT = ("roll", "special", "spell", "potion", "target", "bash", "attack", "block", "parry", "dodge")      # savaş düğmeleri
FIGHT_NAMES = {"roll": "Yuvarlan", "special": "Özel saldırı", "spell": "Büyü", "potion": "İksir", "target": "Hedef seç",
               "bash": "Kalkan darbesi", "attack": "Saldırı", "block": "Blok", "parry": "Savuştur", "dodge": "Kaçınma"}
INFO = ("stats", "cond", "status", "strip", "armor", "guard", "minimap", "coords", "clock", "tags", "msg", "tut", "hint",
        "target", "tinfo", "bossbar", "quest", "goal", "mxp", "caps", "fps", "dev")
LABEL = {"act": "Vur / Topla", "hotbar": "Hızlı erişim", "build": "İnşa düğmesi", "pause": "Duraklat", "chat": "Sohbet",
         "mp": "Çok oyunculu", "pets": "Evcil hayvanlar", "stats": "Göstergeler", "cond": "Sağlık durumu",
         "status": "Durum simgeleri", "strip": "Savaş etkileri", "armor": "Zırh barı", "guard": "Kalkan gücü",
         "minimap": "Mini harita", "coords": "Koordinatlar", "clock": "Gün ve saat", "tags": "Etkiler, olaylar",
         "msg": "Mesajlar", "tut": "Öğretici yazısı", "hint": "Eldeki eşya adı", "target": "Hedef bilgisi",
         "tinfo": "Kilitli hedef", "bossbar": "Boss can barı", "quest": "Köy görevleri", "goal": "Mod hedefi", "mxp": "Büyü XP çubuğu",
         "caps": "Altyazılar", "fps": "FPS yazısı", "dev": "Devre ayar düğmesi"}
LABEL.update(NAMES)
LABEL.update(x_build="İnşa kısayolu", x_bag="Çanta kısayolu", x_mod="Mod penceresi")
SETTING = {"fps": ("show_fps", False), "caps": ("subtitles", False), "tut": ("tutorial", True), "build": ("show_build", True)}
NOTE = "Hareket çubuğu hep açık kalır. Duraklat kapalıysa menü telefonun geri tuşuyla açılır."


def fight_cfg(app):
    c = getattr(app, "game_screen", None)
    c = getattr(c, "combat_controls", None)
    return c


def fight_keys(app):
    c = fight_cfg(app)
    if c is None or not c.ENABLED:
        return ()
    from ui.combat_controls import BUTTONS
    return tuple("f_" + k for k in FIGHT if BUTTONS[k][4] or c.cfg["show"].get(k) or k in c.__dict__.get("_ever44", ()))


def label(k):
    return FIGHT_NAMES[k[2:]] if k.startswith("f_") else LABEL[k]


def is_on(app, k):
    st = app.settings
    hid = st.get("hud_hidden") or []
    if k.startswith("f_"):
        return bool(fight_cfg(app).cfg["show"].get(k[2:]))
    if k in EXTRA or k in SPLIT:
        return _key_on(_S(app), k)
    if k in SETTING:
        n, d = SETTING[k]
        return bool(st.get(n, d)) and k not in hid
    if k == "coords" and not st.get("show_coords", True):
        return False
    return k not in hid


class _S(object):
    """v1043_keys ekran ister; ayarlar menüsünden de çağrılabilsin."""

    def __init__(self, app):
        self.app = app


def toggle(app, k):
    st, on = app.settings, is_on(app, k)
    if k.startswith("f_"):
        c = fight_cfg(app)
        c.__dict__.setdefault("_ever44", set()).add(k[2:])
        cfg = dict(c.cfg, show=dict(c.cfg["show"]))
        cfg["show"][k[2:]] = not on
        c.apply_cfg(cfg)
        return
    if k in EXTRA or k in SPLIT:
        _key_toggle(_S(app), k)
        return
    hid = set(st.get("hud_hidden") or [])
    if k in SETTING:
        app.set_setting(SETTING[k][0], not on)
        hid.discard(k)
    elif k == "coords":
        if not on and not st.get("show_coords", True):
            app.set_setting("show_coords", True)
        hid = hid | {k} if on else hid - {k}
    else:
        hid = hid | {k} if on else hid - {k}
    if sorted(hid) != sorted(st.get("hud_hidden") or []):
        app.set_setting("hud_hidden", sorted(hid))


def hideable(app, k):
    return k != "joy" and (k in KEYS or k in INFO)


# ====================================================================== ekrandan kaldırma
def _parts(scr):
    h = getattr(scr, "hud1035", None)
    return {"strip": getattr(h, "strip", None), "armor": getattr(scr, "armor_bar", None), "guard": getattr(h, "guard", None),
            "tut": getattr(scr, "tut_lbl", None), "hint": getattr(scr, "hint", None), "mxp": h.__dict__.get("mxp") if h else None,
            "dev": getattr(scr, "btn_dev44", None), "bossbar": getattr(scr, "boss_bar", None), "tinfo": getattr(h, "tinfo", None)}


def enforce(scr):
    """Kendi kendini her karede gösteren parçalar kapalıyken ekrandan bütünüyle çıkar (ne çizilir ne dokunulur)."""
    root, hid = scr.root, set(scr.app.settings.get("hud_hidden") or [])
    edit = scr.edit is not None
    if getattr(scr.game, "ghost", False) and not edit:
        from ui.v1044_ghost import hide
        hid |= hide(scr)
    for k, w in _parts(scr).items():
        if w is None:
            continue
        off = k in hid and not (edit and k in getattr(scr, "controls", {}))
        slot = w.__dict__.get("_slot44")
        if off and slot is None and w.parent is not None:
            slot = Widget(size_hint=(None, None), size=(0, 0), pos=(-9999, -9999))       # yeri kalsın: çizim sırası değişmesin
            p = w.parent
            i = p.children.index(w)
            p.remove_widget(w)
            p.add_widget(slot, index=i)
            w._slot44 = slot
        elif not off and slot is not None:
            p = slot.parent or root
            i = p.children.index(slot) if slot.parent is not None else 0
            p.remove_widget(slot)
            if w.parent is None:
                p.add_widget(w, index=i)
            w._slot44 = None


# ====================================================================== pencere
class ShowList(object):
    """Düzenleyicinin üstünde açılan liste: Tuşlar ve Ekran bilgileri."""

    def __init__(self, editor):
        from kivy.core.window import Window
        from kivy.metrics import dp, sp
        from kivy.uix.boxlayout import BoxLayout
        from kivy.uix.label import Label
        from kivy.uix.modalview import ModalView
        from kivy.uix.scrollview import ScrollView
        from ui.hud import PANEL_BORDER
        from ui.sidepanel import close_button
        from ui.sprites import ui_path
        from ui.theme import GOLD
        self.editor, self.screen = editor, editor.screen
        self.app = editor.screen.app
        W, H = min(Window.width * 0.86, dp(640)), min(Window.height * 0.92, dp(430))
        self.m = m = ModalView(size_hint=(None, None), size=(W, H), background=ui_path("ui_panel_wood"), border=PANEL_BORDER,
                               background_color=(1, 1, 1, 1), overlay_color=(0, 0, 0, 0.3), auto_dismiss=True)
        box = BoxLayout(orientation="vertical", padding=dp(16), spacing=dp(6))
        top = BoxLayout(size_hint_y=None, height=dp(42))
        top.add_widget(Label(text="Ekranda aç / kapat", bold=True, color=GOLD, font_size=sp(20)))
        top.add_widget(close_button(m.dismiss))
        box.add_widget(top)
        self.sv = sv = ScrollView(do_scroll_x=False, bar_width=dp(5), scroll_type=["bars", "content"])
        col = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(6), padding=(0, 0, dp(10), 0))
        col.bind(minimum_height=lambda w, v: setattr(w, "height", v))
        self.btns = {}
        fill(col, self.app, self.btns, self._tap)
        sv.add_widget(col)
        box.add_widget(sv)
        m.add_widget(box)
        m.open()

    def _tap(self, k):
        toggle(self.app, k)
        show(self.app, self.btns)
        ed = self.editor
        ed.sel = k if k in ed.marks and is_on(self.app, k) else None
        self.screen.apply_layout(ed.layout)
        enforce(self.screen)
        from kivy.clock import Clock
        Clock.schedule_once(lambda dt: ed._sync(), 0)


def fill(col, app, btns, tap):
    """İki başlık ve altlarında düğmeler; Ayarlar > Kontroller de bunu kullanır."""
    from kivy.metrics import dp, sp
    from kivy.uix.gridlayout import GridLayout
    from kivy.uix.label import Label
    from ui.theme import GOLD, IconButton
    from ui.sidepanel import note
    from ui.v1043_keys import has_mod
    mod = has_mod(getattr(getattr(app, "game_screen", None), "game", None))
    keys_ = tuple(k for k in KEYS if k != "x_mod" or mod)          # yalnız modun ekranda tuşu varsa
    for name, keys in (("Tuşlar", keys_ + fight_keys(app)), ("Ekran bilgileri", INFO)):
        hd = Label(text=name, bold=True, color=GOLD, font_size=sp(16), size_hint_y=None, height=dp(26), halign="left", valign="middle")
        hd.bind(size=lambda w, v: setattr(w, "text_size", v))
        col.add_widget(hd)
        if name == "Tuşlar":
            col.add_widget(note(NOTE))
        gr = GridLayout(cols=3, spacing=dp(6), size_hint_y=None, height=dp(((len(keys) + 2) // 3) * 46 - 6))
        gr.search_text = "ekranda göster gizle aç kapat " + " ".join(label(k) for k in keys)
        for k in keys:
            b = IconButton("", "", kind="wood")
            b.font_scale = 0.9
            b.bind(on_release=lambda w, k=k: tap(k))
            gr.add_widget(b)
            btns[k] = b
        col.add_widget(gr)
    show(app, btns)


def show(app, btns):
    for k, b in btns.items():
        on = is_on(app, k)
        b.text = "%s: %s" % (label(k), "Açık" if on else "Kapalı")
        b.restyle("green" if on else "wood")
