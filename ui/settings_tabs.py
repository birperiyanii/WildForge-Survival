"""v1.1.1 Ayarlar penceresinin yeni sekmeleri (kullanıcı kararları 2026-12-17).

Sekmeler: Genel, Video, Ses, Kontroller (Dokunmatik / Klavye-Fare / Oyun kumandası), Erişilebilirlik,
Görünüm (Oyun içi / Arayüz / Tüm oyun), Dil, Beta, Modlar. OptionsPanel (ui/frontend.py) bu işlevleri çağırır;
yardımcıları (_slider, _toggle, _choice, _grid_choice) oradan kullanır. Bütün metinler T() ile çevrilir."""
from kivy.clock import Clock
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.widget import Widget

from ui.i18n import T, LANGS, coverage
from ui.theme import IconButton, setting_row, GOLD, MUTED, CREAM

TABS = (("general", "Genel", "gear"), ("video", "Video", "sun"), ("sound", "Ses", "sound"),
        ("controls", "Kontroller", "keyboard"), ("access", "Erişilebilirlik", "eye"),
        ("look", "Görünüm", "palette"), ("lang", "Dil", "globe"), ("beta", "Beta", "sparkle"),
        ("mods", "Modlar", "cube"))

# Beta menüsü (kullanıcı kararı): şimdilik bir sonraki güncellemede gelecekler hakkında bilgilendirme.
BETA_NEXT = (
    ("Kirlilik sistemi", "Fırın, madencilik ve aşırı ağaç kesimi bölgeyi kirletir; ağaç dikerek temizlenir."),
    ("Evcil hayvanların kalıcı ölümü", "Bütün modlarda; canlandırma yok."),
    ("Ev sahibi değişimi", "Ev sahibi çıkınca bir misafir dünyayı devralır."),
    ("Misafir ile NPC etkileşimi", "Misafirler de konuşabilecek, ticaret yapabilecek, hayvan evcilleştirebilecek."),
    ("Ayrı vinç nesnesi", "Asansöre ek olarak yükleri taşıyan vinç."),
    ("Ağ şifrelemesi", "Çok oyunculu bağlantıların şifrelenmesi."),
)


def note(text, h=22):
    lb = Label(text=T(text), font_size=sp(12), color=MUTED, size_hint_y=None, height=dp(h), halign="center",
               valign="middle")
    lb.bind(width=lambda l, w: setattr(l, "text_size", (w, None)),
            texture_size=lambda l, ts: setattr(l, "height", max(dp(h), ts[1] + dp(4))))
    return lb


def header(text):
    return Label(text=T(text), color=GOLD, bold=True, size_hint_y=None, height=dp(28), font_size=sp(15))


def subtabs(panel, key, opts, cur, on_pick):
    row = BoxLayout(size_hint_y=None, height=dp(46), spacing=dp(6))
    btns = {}
    for v, name, ic in opts:
        b = IconButton(ic, T(name), kind="green" if v == cur else "wood")
        b.bind(on_release=lambda btn, vv=v: on_pick(vv))
        row.add_widget(b)
        btns[v] = b
    return row


# ------------------------------------------------------------------ sekmeler
def tab_general(panel, add):
    s = panel.app.settings
    add(header("Öğretici"))
    add(panel._toggle(T("Öğretici mod (adım adım görevler)"), "tutorial", "quest"))
    rs = IconButton("reload", T("Öğreticiyi baştan başlat"), kind="wood", size_hint_y=None, height=dp(44))

    def restart(*a):
        panel.app.set_setting("tutorial_done", [])
        panel.app.set_setting("tutorial", True)
        panel.show("general")
    rs.bind(on_release=restart)
    add(rs)
    add(header("Oyun"))
    add(panel._choice(T("Otomatik kayıt"), "autosave_min", ((0, T("Kapalı")), (1.5, "1,5 dk"), (5, "5 dk"),
                                                            (10, "10 dk")), "save"))
    add(panel._toggle(T("Koordinatlar"), "show_coords", "coords"))
    add(panel._choice(T("Göstergeler"), "stat_mode", (("icons", T("Simge")), ("bars", T("Çubuk")),
                                                     ("numbers", T("Rakam"))), "info"))
    add(panel._choice(T("Oyun içi düğmeler"), "button_style", (("icon", T("Simge")), ("both", T("Simge + Yazı")),
                                                               ("text", T("Yazı"))), "layout"))
    add(panel._choice(T("İnşa çubuğu boyutu"), "build_size", (("xsmall", "%65"), ("small", "%80"),
                                                             ("normal", "%100"), ("large", "%120"),
                                                             ("xlarge", "%140")), "build"))
    add(panel._choice(T("İnşa düğmeleri"), "build_buttons", (("icon", T("Simge")), ("both", T("Simge + Yazı")),
                                                            ("text", T("Yazı"))), "hammer"))
    add(panel._choice(T("Yaratıcı araç çubuğu"), "creative_bar", (("row", T("Tek sıra")), ("grid", T("2×3 ızgara"))),
                      "grid4"))
    add(note("Öğretici mod yeni oyuncuya odun toplamaktan barınak kurmaya kadar adım adım görev verir."))


def tab_video(panel, add):
    s = panel.app.settings
    add(panel._choice(T("Görüntü kalitesi"), "quality", (("low", T("Düşük")), ("medium", T("Orta")),
                                                        ("high", T("Yüksek"))), "quality"))
    add(panel._slider(T("Parlaklık"), "brightness", 0.6, 1.4, "sun", fmt=lambda v: "%%%d" % (v * 100)))
    add(panel._slider(T("Görüş alanı (FOV)"), "fov", 0.75, 1.5, "fov", fmt=lambda v: "%.2fx" % v))
    add(panel._slider(T("Arayüz boyutu"), "ui_scale", 0.7, 1.4, "layout", fmt=lambda v: "%%%d" % (v * 100),
                      live=False))
    add(panel._slider(T("Yazı boyutu"), "text_scale", 0.7, 1.6, "info", fmt=lambda v: "%%%d" % (v * 100),
                      live=False))
    add(panel._choice(T("FPS sınırı"), "fps_limit", ((30, "30"), (60, "60"), (90, "90"), (120, "120"),
                                                    (0, T("Sınırsız"))), "quality"))
    add(panel._choice(T("Chunk mesafesi"), "chunk_radius", ((1, T("Yakın")), (2, T("Normal")), (3, T("Uzak")),
                                                           (4, T("Çok uzak"))), "map"))
    add(panel._toggle(T("FPS göstergesi"), "show_fps", "quality"))
    add(note("Chunk mesafesi arttıkça daha uzağı yüklenir; telefonda Normal önerilir."))
    add(note("Düşük kalite: daha az ışık ve parçacık, 30 FPS sınırı (pil dostu)."))


def tab_sound(panel, add):
    from ui.audio import CHANNELS
    add(panel._toggle(T("Sesler"), "sound_on", "sound"))
    for key, name in CHANNELS:
        add(panel._slider(T(name), key, 0, 1, "sound" if key == "vol_master" else "wave",
                          fmt=lambda v: "%%%d" % (v * 100)))
    add(panel._toggle(T("Ses efektleri: savaş"), "sfx_combat", "sword"))
    add(note("Her sesin düzeyi = Genel oyun sesi × kendi kanalı."))


def tab_access(panel, add):
    add(panel._toggle(T("Açıklamalı alt yazılar"), "subtitles", "chat"))
    add(note("Oyundaki bütün sesler sağ altta kısa yazı olarak görünür (ör. \"Kükreme\", \"Yağmur\")."))
    add(panel._toggle(T("Oyun içi efektler"), "effects", "sparkle2"))
    add(note("Kapalıyken parçacıklar ve efekt animasyonları çizilmez, hasar parlaması yumuşar."))
    add(panel._toggle(T("Hava durumunu gizle"), "hide_weather", "cloud"))
    add(note("Açıkken yağmur, kar, sis, kum fırtınası ve kül görüntüsü gizlenir; oyun kuralları değişmez."))


def tab_controls(panel, add):
    s = panel.app.settings
    cur = getattr(panel, "ctrl_sub", "touch" if s.get("input_mode") != "kbm" else "kbm")

    def pick(v):
        panel.ctrl_sub = v
        if v in ("touch", "kbm"):
            panel.app.set_setting("input_mode", v)
        panel.show("controls")
    add(subtabs(panel, "ctrl", (("touch", "Dokunmatik", "hand"), ("kbm", "Klavye / Fare", "keyboard"),
                                ("pad", "Oyun kumandası", "gears")), cur, pick))
    if cur == "kbm":
        panel._keybinds(add)
        return
    if cur == "pad":
        tab_gamepad(panel, add)
        return
    add(panel._choice(T("Hareket"), "move_control", (("joystick", T("Joystick")), ("dpad", T("Yön tuşları"))),
                      "dodge"))
    add(panel._slider(T("Tuş boyutu"), "button_scale", 0.7, 1.5, "layout", fmt=lambda v: "%%%d" % (v * 100)))
    add(panel._toggle(T("Sol el düzeni"), "left_handed", "hand"))
    row = BoxLayout(spacing=dp(6))
    ed = IconButton("layout", T("Tuş yerleşimini düzenle"), kind="green")
    ed.bind(on_release=lambda *a: panel._edit())
    rs = IconButton("back", T("Varsayılana dön"), kind="wood")
    rs.bind(on_release=lambda *a: (panel.app.set_setting("layout", None), panel.show("controls")))
    row.add_widget(ed)
    row.add_widget(rs)
    add(setting_row(T("Yerleşim"), row, "layout", height=54))
    from ui.hud2 import HIDEABLE, EDIT_NAMES
    add(header("Ekranda göster"))
    rows_ = (len(HIDEABLE) + 2) // 3
    grid = GridLayout(cols=3, spacing=dp(5), size_hint_y=None, height=dp(rows_ * 47))
    hidden = set(s.get("hud_hidden") or [])
    for k in HIDEABLE:
        on = k not in hidden
        b = IconButton("", "%s: %s" % (T(EDIT_NAMES[k]), T("Açık") if on else T("Kapalı")),
                       kind="green" if on else "wood")
        b.bind(on_release=lambda btn, kk=k: panel._toggle_hud(kk, btn))
        grid.add_widget(b)
    add(grid)
    add(note("Düzenleme ekranında tuşları sürükle; seçtiğin tuşu Büyüt/Küçült ile ayarla." if panel._in_game() else
             "Tuş yerleşimi oyun içinde düzenlenir (Duraklat > Ayarlar > Kontroller)."))


def tab_gamepad(panel, add):
    from ui.gamepad import PAD_ACTIONS, pad_bindings, button_label
    s = panel.app.settings
    add(panel._toggle(T("Oyun kumandası"), "pad_enabled", "gears"))
    gs = panel.app.game_screen
    pad = getattr(gs, "_pad", None)
    add(note(T("Kumanda bağlı") if (pad is not None and pad.connected) else
             T("Kumanda algılanmadı. Bluetooth/USB kumandayı bağlayıp bir düğmeye bas.")))
    add(note("Sol çubuk: hareket. Bir eyleme dokun, sonra kumandada yeni düğmeye bas."))
    pb = pad_bindings(s)
    grid = GridLayout(cols=2, spacing=dp(5), size_hint_y=None, height=dp(((len(PAD_ACTIONS) + 1) // 2) * 46))
    for act, name in PAD_ACTIONS:
        b = IconButton("", "%s:  %s" % (T(name), button_label(pb[act])), kind="wood")
        b.bind(on_release=lambda btn, a=act, n=name: _pad_rebind(panel, a, n, btn))
        grid.add_widget(b)
    add(grid)
    rs = IconButton("back", T("Düğmeleri varsayılana döndür"), kind="wood", size_hint_y=None, height=dp(46))
    rs.bind(on_release=lambda *a: (panel.app.set_setting("pad_binds", {}), panel.show("controls")))
    add(rs)
    add(note("Gerçek bir kumandayla henüz denenmedi; sorun görürsen bildir."))


def _pad_rebind(panel, act, name, btn):
    gs = panel.app.game_screen
    btn.text = "%s:  %s" % (T(name), T("düğmeye bas..."))
    btn.restyle("green")
    from kivy.core.window import Window

    def done(code):
        kb = dict(panel.app.settings.get("pad_binds") or {})
        for a2, c2 in list(kb.items()):
            if c2 == code:
                kb.pop(a2)
        kb[act] = code
        panel.app.set_setting("pad_binds", kb)
        Clock.schedule_once(lambda dt: panel.show("controls"), 0)
    pad = gs.pad
    pad.capture = done
    # Ayarlar ana menüden açıldıysa oyun ekranı kumanda olaylarını dinlemiyor: geçici dinleyici
    if gs.app.sm.current != "game":
        def axis(w, s_, a_, v):
            pad.axis(a_, v)

        def hat(w, s_, h_, v):
            pad.hat(v)

        def down(w, s_, b_):
            pad.button(b_, True)
            Window.unbind(on_joy_axis=axis, on_joy_hat=hat, on_joy_button_down=down)
        Window.bind(on_joy_axis=axis, on_joy_hat=hat, on_joy_button_down=down)


def tab_look(panel, add):
    """Görünüm: Oyun içi / Arayüz / Tüm oyun (kullanıcı kararı: üç ayrı bölüm)."""
    from ui.sprites import COMBOS, UI_THEMES, TEXTURE_STYLES, RESOLUTIONS, split_pack, pack_name
    app = panel.app
    cur = getattr(panel, "look_sub", "game")

    def pick(v):
        panel.look_sub = v
        panel.show("look")
    add(subtabs(panel, "look", (("game", "Oyun içi", "map"), ("ui", "Arayüz", "layout"),
                                ("all", "Tüm oyun", "sparkle2")), cur, pick))
    st, rs = split_pack(app.settings.get("texture_pack", "dogal"))
    ui = app.settings.get("ui_theme", "klasik")
    if cur == "game":
        def set_style(v):
            app.set_setting("texture_pack", pack_name(v, split_pack(app.settings.get("texture_pack"))[1]))

        def set_res(v):
            app.set_setting("texture_pack", pack_name(split_pack(app.settings.get("texture_pack"))[0], v))
        add(panel._grid_choice(T("Oyun içi doku (tarz)"), "texture_pack", [(k, T(n)) for k, n in TEXTURE_STYLES],
                               "map", 4, st, set_style))
        add(panel._grid_choice(T("Doku çözünürlüğü"), "texture_res", RESOLUTIONS, "grid4", 5, rs, set_res))
        add(note("Zemin, ağaçlar, bitkiler, canlılar, eşyalar ve inşa ettiğin yapıların hepsine uygulanır. "
                 "32×32 ve üstünde zemin karoları 16×16 kalır (telefon belleği ve akıcılık).", 40))
    elif cur == "ui":
        add(panel._grid_choice(T("Arayüz teması"), "ui_theme", [(k, T(n)) for k, n in UI_THEMES], "layout", 4, ui,
                               lambda v: app.set_setting("ui_theme", v)))
        add(note("Pencereler, düğmeler, çerçeveler ve simgeler. Oyun ekranı da hemen yeni temaya geçer."))
    else:
        combo = next((c[0] for c in COMBOS if c[2] == ui and pack_name(c[3], c[4]) == pack_name(st, rs)), None)

        def set_combo(cid):
            c = next(c for c in COMBOS if c[0] == cid)
            app.set_setting("texture_pack", pack_name(c[3], c[4]))
            app.set_setting("ui_theme", c[2])
        add(panel._grid_choice(T("Tüm oyun (arayüz + oyun içi)"), "combo", [(c[0], T(c[1])) for c in COMBOS],
                               "sparkle2", 4, combo, set_combo))
        add(note("Arayüzü ve oyun içini aynı tarza birlikte çevirir; sonra ayrı ayrı değiştirebilirsin."))


def tab_lang(panel, add):
    s = panel.app.settings
    cur = s.get("language", "tr")
    rows = (len(LANGS) + 2) // 3
    grid = GridLayout(cols=3, spacing=dp(6), size_hint_y=None, height=dp(rows * 50))
    for code, name in LANGS:
        pct = 100 if code == "tr" else int(round(coverage(code) * 100))
        b = IconButton("", "%s  (%%%d)" % (name, pct), kind="green" if code == cur else "wood")
        b.bind(on_release=lambda btn, c=code: panel.app.set_setting("language", c))
        grid.add_widget(b)
    add(grid)
    add(note("Yüzde: menülerin ve ayarların çevrilen kısmı. Eşya adları, görevler ve diyaloglar şimdilik "
             "Türkçe; sonraki güncellemelerde eklenecek.", 40))
    add(note("Fransızca, İtalyanca, İspanyolca ve Almanca çeviriler gözden geçirilmeyi bekliyor."))
    add(note("Menüler hemen değişir; oyun ekranındaki düğmeler oyunu yeniden açınca yeni dile geçer."))


def tab_beta(panel, add):
    add(header("Erken erişim"))
    add(note("Bu menüde yakında denemeye açılacak özellikler duyurulur. Şimdilik bir sonraki güncellemede "
             "gelecekler:", 40))
    for name, desc in BETA_NEXT:
        r = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(52), padding=(dp(8), dp(2)))
        a = Label(text="• " + T(name), color=CREAM, bold=True, font_size=sp(15), halign="left", valign="middle")
        a.bind(size=lambda l, s_: setattr(l, "text_size", s_))
        b = Label(text=T(desc), color=MUTED, font_size=sp(12), halign="left", valign="top")
        b.bind(size=lambda l, s_: setattr(l, "text_size", s_))
        r.add_widget(a)
        r.add_widget(b)
        add(r)
    panel.app.set_setting("beta_seen", True)


def tab_mods(panel, add):
    from ui.modpanel import build_mod_tab
    build_mod_tab(panel, add)


TAB_FUNCS = {"general": tab_general, "video": tab_video, "sound": tab_sound, "controls": tab_controls,
             "access": tab_access, "look": tab_look, "lang": tab_lang, "beta": tab_beta, "mods": tab_mods}
