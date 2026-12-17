"""v1.1.1 Ayarlar > Modlar sekmesi: yüklü modlar (aç/kapa, sil), .zip'ten içe aktarma, oyun içi mod oluşturucu.
Kullanıcı kararları: yalnız veri ve görsel modları; telefondaki .zip'ten yükleme + basit mod oluşturucu."""
import os

from kivy.clock import Clock
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput

from game import mods as M
from ui.i18n import T
from ui.theme import IconButton, GOLD, MUTED, CREAM


def _lbl(text, color=CREAM, size=14, h=24, bold=False, align="left"):
    lb = Label(text=text, color=color, font_size=sp(size), size_hint_y=None, height=dp(h), halign=align,
               valign="middle", bold=bold, markup=True)
    lb.bind(width=lambda l, w: setattr(l, "text_size", (w, None)),
            texture_size=lambda l, ts: setattr(l, "height", max(dp(h), ts[1] + dp(4))))
    return lb


def zip_candidates():
    """Telefonda / bilgisayarda .zip aranacak klasörler: İndirilenler ve oyunun kendi mod_import klasörü."""
    dirs = []
    try:
        from android.storage import primary_external_storage_path       # noqa: F401  (yalnız Android)
        base = primary_external_storage_path()
        dirs += [os.path.join(base, "Download"), os.path.join(base, "Downloads")]
    except Exception:
        home = os.path.expanduser("~")
        dirs += [os.path.join(home, "Downloads"), os.path.join(home, "İndirilenler")]
    if M.root():
        dirs.append(os.path.join(os.path.dirname(M.root()), "mod_import"))
    out = []
    for d in dirs:
        try:
            for f in sorted(os.listdir(d)):
                if f.lower().endswith(".zip"):
                    out.append(os.path.join(d, f))
        except OSError:
            pass
    return out[:20]


def build_mod_tab(panel, add):
    app = panel.app
    en = list(app.settings.get("mods_enabled") or [])
    sub = getattr(panel, "mod_sub", "list")

    def go(v):
        panel.mod_sub = v
        panel.show("mods")
    row = BoxLayout(size_hint_y=None, height=dp(46), spacing=dp(6))
    for v, name, ic in (("list", "Yüklü modlar", "list"), ("import", "Zip'ten yükle", "save2"),
                        ("create", "Mod oluştur", "pencil")):
        b = IconButton(ic, T(name), kind="green" if v == sub else "wood")
        b.bind(on_release=lambda btn, vv=v: go(vv))
        row.add_widget(b)
    add(row)
    if sub == "import":
        _import_tab(panel, add)
        return
    if sub == "create":
        _create_tab(panel, add)
        return
    found = M.discover()
    if not found:
        add(_lbl(T("Henüz mod yok. Zip'ten yükle ya da Mod oluştur."), MUTED, 13, align="center"))
    for m, folder, src in found:
        mid = m.get("id")
        on = mid in en
        box = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(96), padding=(dp(8), dp(2)),
                        spacing=dp(2))
        typ = M.TYPES.get(m.get("type"), "?")
        head = "[b]%s[/b]  [color=c8b98f]%s · v%s%s[/color]" % (m.get("name", mid), T(typ), m.get("version", "?"),
                                                                 (" · " + m["author"]) if m.get("author") else "")
        box.add_widget(_lbl(head, CREAM, 15, 26))
        desc = m.get("error") and ("[color=ff9a88]%s[/color]" % m["error"]) or m.get("description", "")
        errs = M.errors(mid)
        if errs and not m.get("error"):
            desc += "  [color=ff9a88]%s[/color]" % "; ".join(errs[:2])
        box.add_widget(_lbl(desc or (T("Örnek mod (oyunla gelir)") if src == "bundled" else ""), MUTED, 12, 20))
        btns = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(6))
        if not m.get("error"):
            b = IconButton("check" if on else "", T("Etkin") if on else T("Kapalı"), kind="green" if on else "wood")
            b.bind(on_release=lambda btn, i=mid, t=m.get("type"): _toggle(panel, i, t))
            btns.add_widget(b)
        if src == "user":
            d = IconButton("trash", T("Sil"), kind="red")
            d.bind(on_release=lambda btn, i=mid: _delete(panel, i, btn))
            btns.add_widget(d)
        box.add_widget(btns)
        add(box)
    add(_lbl(T("Veri modları (canlı, NPC, boss, davranış, kaynak) oyunu yeniden açınca uygulanır; doku ve arayüz "
               "modları hemen. Modlar kod çalıştırmaz. Çok oyunculuda iki cihazda aynı veri modları açık olmalı."),
             MUTED, 12, 40, align="center"))


def _toggle(panel, mid, typ):
    app = panel.app
    en = list(app.settings.get("mods_enabled") or [])
    if mid in en:
        en.remove(mid)
    else:
        en.append(mid)
    app.set_setting("mods_enabled", en)
    if typ in ("texturepack", "ui", "creature"):
        app.apply_mods(data=False)
        app.sprites.load(app.settings.get("texture_pack", "dogal"))
        gs = app.game_screen
        gs.view.chunk_tex = {}
        gs._inv_version = -1
        if typ == "ui":
            tex_map = app.sprites.reload_ui()
            Clock.schedule_once(lambda dt: app._retheme_live(tex_map), 0.05)
    panel.show("mods")


def _delete(panel, mid, btn):
    if getattr(panel, "_del_confirm", None) != mid:
        panel._del_confirm = mid
        btn.text = T("Emin misin? Tekrar dokun")
        return
    panel._del_confirm = None
    app = panel.app
    en = [m for m in (app.settings.get("mods_enabled") or []) if m != mid]
    app.set_setting("mods_enabled", en)
    M.delete(mid)
    panel.show("mods")


def _import_tab(panel, add):
    add(_lbl(T("Telefonun İndirilenler klasöründeki .zip mod dosyaları:"), GOLD, 14, 26))
    zs = zip_candidates()
    pick = IconButton("search", T("Dosya seç..."), kind="green", size_hint_y=None, height=dp(46))
    pick.bind(on_release=lambda *a: _file_chooser(panel))
    add(pick)
    if not zs:
        add(_lbl(T("İndirilenler'de .zip bulunamadı. \"Dosya seç\" ile başka bir yerden seçebilirsin."), MUTED, 12,
                 align="center"))
    for z in zs:
        b = IconButton("save2", os.path.basename(z), kind="wood", size_hint_y=None, height=dp(44))
        b.bind(on_release=lambda btn, p=z: _do_import(panel, p))
        add(b)
    msg = getattr(panel, "mod_msg", "")
    if msg:
        add(_lbl(msg, CREAM, 13, align="center"))
    add(_lbl(T("Bir mod: kökünde mod.json ve isteğe bağlı PNG görseller olan bir .zip. Yalnız .json, .png ve .txt "
               "kabul edilir."), MUTED, 12, 40, align="center"))


def _do_import(panel, path):
    mid, err = M.import_zip(path)
    panel.mod_msg = ("[color=ff9a88]%s: %s[/color]" % (T("Yüklenemedi"), err)) if err else \
        ("[color=a8f0a0]%s: %s[/color]" % (T("Yüklendi"), mid))
    panel.show("mods")


def _file_chooser(panel):
    """Android: sistem dosya seçici (SAF); seçilen .zip oyunun klasörüne kopyalanıp içe aktarılır."""
    from ui import android_picker as AP
    if not AP.available():
        panel.mod_msg = T("Dosya seçici yalnız telefonda var; bilgisayarda .zip'i İndirilenler klasörüne koy.")
        panel.show("mods")
        return

    def done(path, err):
        def ui(dt):
            if err:
                panel.mod_msg = "[color=ff9a88]%s: %s[/color]" % (T("Dosya okunamadı"), err)
                panel.show("mods")
            elif path:
                _do_import(panel, path)
                try:
                    os.remove(path)
                except OSError:
                    pass
        Clock.schedule_once(ui, 0)
    try:
        AP.pick_zip(os.path.join(os.path.dirname(M.root() or "."), "mod_import_tmp"), done)
    except Exception as e:
        panel.mod_msg = "%s: %s" % (T("Dosya seçici açılamadı"), e)
        panel.show("mods")


CREATOR_BASES = ("wolf", "bear", "boar", "fox", "deer", "rabbit", "snake", "scorpion", "crocodile", "owl", "eagle",
                 "mountain_goat")
TINTS = (("Doğal", (1, 1, 1)), ("Buz", (0.65, 0.85, 1.25)), ("Ateş", (1.25, 0.7, 0.5)), ("Gölge", (0.55, 0.5, 0.7)),
         ("Altın", (1.25, 1.05, 0.5)), ("Zehir", (0.7, 1.2, 0.6)))


def _create_tab(panel, add):
    from game.entities import SPECS
    from game.biomes import BIOMES
    st = getattr(panel, "creator", None)
    if st is None:
        st = panel.creator = {"base": "wolf", "name": "", "hp": 1.0, "speed": 1.0, "dmg": 1.0, "tint": 1,
                              "biomes": []}
    add(_lbl(T("Yeni canlı: var olan bir canlıdan türet"), GOLD, 15, 26, True))
    bases = [b for b in CREATOR_BASES if b in SPECS]
    g = GridLayout(cols=4, spacing=dp(5), size_hint_y=None, height=dp(((len(bases) + 3) // 4) * 46))
    for b in bases:
        btn = IconButton("", SPECS[b]["name"], kind="green" if st["base"] == b else "wood")
        btn.bind(on_release=lambda w, bb=b: (st.update(base=bb), panel.show("mods")))
        g.add_widget(btn)
    add(g)
    ti = TextInput(text=st["name"], hint_text=T("Canlının adı"), multiline=False, size_hint_y=None, height=dp(44),
                   font_size=sp(16))
    ti.bind(text=lambda w, v: st.update(name=v))
    add(ti)
    for key, name in (("hp", "Can"), ("speed", "Hız"), ("dmg", "Hasar")):
        row = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(5))
        row.add_widget(_lbl(T(name), CREAM, 14, 40))
        for v in (0.5, 0.75, 1.0, 1.5, 2.0):
            b = IconButton("", "×%s" % ("%g" % v), kind="green" if abs(st[key] - v) < 1e-6 else "wood")
            b.bind(on_release=lambda w, k=key, vv=v: (st.update({k: vv}), panel.show("mods")))
            row.add_widget(b)
        add(row)
    row = GridLayout(cols=6, spacing=dp(5), size_hint_y=None, height=dp(44))
    for i, (nm, _c) in enumerate(TINTS):
        b = IconButton("", T(nm), kind="green" if st["tint"] == i else "wood")
        b.bind(on_release=lambda w, ii=i: (st.update(tint=ii), panel.show("mods")))
        row.add_widget(b)
    add(_lbl(T("Renk tonu"), CREAM, 14, 24))
    add(row)
    add(_lbl(T("Yaşadığı biyomlar (boş: yalnız mod listesinde, doğada çıkmaz)"), CREAM, 14, 24))
    bl = [b for b in BIOMES if BIOMES[b].get("fauna")][:16]
    g2 = GridLayout(cols=4, spacing=dp(5), size_hint_y=None, height=dp(((len(bl) + 3) // 4) * 44))
    for b in bl:
        on = b in st["biomes"]
        btn = IconButton("", BIOMES[b].get("name", b), kind="green" if on else "wood")

        def tog(w, bb=b):
            if bb in st["biomes"]:
                st["biomes"].remove(bb)
            else:
                st["biomes"].append(bb)
            panel.show("mods")
        btn.bind(on_release=tog)
        g2.add_widget(btn)
    add(g2)
    mk = IconButton("check", T("Modu oluştur"), kind="green", size_hint_y=None, height=dp(48))

    def make(*a):
        name = st["name"].strip() or ("%s (mod)" % SPECS[st["base"]]["name"])
        mid, err = M.create_creature_mod(st["base"], name, st["hp"], st["speed"], st["dmg"], TINTS[st["tint"]][1],
                                         st["biomes"])
        if err:
            panel.mod_msg = "[color=ff9a88]%s[/color]" % err
        else:
            en = list(panel.app.settings.get("mods_enabled") or [])
            en.append(mid)
            panel.app.set_setting("mods_enabled", en)
            panel.mod_msg = "[color=a8f0a0]%s[/color]" % (T("Mod oluşturuldu ve etkinleştirildi. Oyunu yeniden "
                                                             "açınca canlı dünyada görünür."))
            panel.creator = None
        panel.mod_sub = "list" if not err else "create"
        panel.show("mods")
    mk.bind(on_release=make)
    add(mk)
    msg = getattr(panel, "mod_msg", "")
    if msg:
        add(_lbl(msg, CREAM, 13, align="center"))
