"""1.0.0.4.3 Modlar: dosyadan ve panodan yükleme, yapay zekâ ile mod yapma, dünya başına aç/kapa, mod çizimleri."""

import colorsys
import os

from kivy.clock import Clock
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label

from game.mods import ModError, ART
from game.v1043 import modfile43 as F
from .hud import panel_bg
from .theme import IconButton, CREAM


# ------------------------------------------------------------------ çizimler
def _rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def recolor(px, color, keep_wood=False):
    """Oyundaki bir çizimi istenen renge çevirir: açıklık koyuluk ve dış çizgi aynı kalır."""
    r, g, b = _rgb(color)
    th, ts, tv = colorsys.rgb_to_hsv(r / 255., g / 255., b / 255.)
    vals = sorted(max(px[i:i + 3]) for i in range(0, len(px), 4) if px[i + 3] > 60 and max(px[i:i + 3]) > 60)
    mid = vals[len(vals) // 2] / 255. if vals else 0.6
    out, memo = bytearray(px), {}
    for i in range(0, len(px), 4):
        if px[i + 3] < 30:
            continue
        k = (px[i], px[i + 1], px[i + 2])
        c = memo.get(k)
        if c is None:
            h, s, v = colorsys.rgb_to_hsv(k[0] / 255., k[1] / 255., k[2] / 255.)
            if v < 0.24 or keep_wood and 0.04 < h < 0.12 and 0.3 < s < 0.75 and v < 0.72:
                c = k                                       # dış çizgi ve tahta sap olduğu gibi
            else:
                nv = max(0.12, min(1.0, tv * (v / max(0.2, mid)) ** 0.9))
                ns = ts * (1.0 if v <= mid else max(0.35, 1 - (v - mid) * 1.1))
                c = tuple(int(255 * q) for q in colorsys.hsv_to_rgb(th, ns, nv))
            memo[k] = c
        out[i], out[i + 1], out[i + 2] = c
    return bytes(out)


def _tex(w, h, px):
    from kivy.graphics.texture import Texture
    t = Texture.create(size=(w, h), colorfmt="rgba")
    t.mag_filter = t.min_filter = "nearest"
    t.blit_buffer(px, colorfmt="rgba", bufferfmt="ubyte")
    t.flip_vertical()
    return t


def pixel_bytes(rows, palette):
    pal = {k: bytes((*_rgb(v), 255)) for k, v in palette.items()}
    clear = b"\0\0\0\0"
    return b"".join(pal.get(ch, clear) for r in rows for ch in r)


def _copy(tex, color, wood=False):
    """Yüklü bir dokunun yeni renkli kopyası (doku satırları alttan üste gelebilir; aynı düzen korunur)."""
    from kivy.graphics.texture import Texture
    t = Texture.create(size=tex.size, colorfmt="rgba")
    t.mag_filter = t.min_filter = "nearest"
    t.blit_buffer(recolor(tex.pixels, color, wood), colorfmt="rgba", bufferfmt="ubyte")
    t.uvsize, t.uvpos = (1, -1), (0, 1)                     # .pixels üstten başlar
    return t


AUTO = ("#e07a4a", "#5aa0d8", "#8cc850", "#c078d8", "#e8c04a", "#5ac8b0", "#d85a78", "#a08a6a")
LIKE = {"food": "berry", "material": "iron_ingot", "resource": "stone", "other": "gear"}


def apply_manifests(sprites, manifests):
    """Modların kendi çizimlerini dokulara ekler. Görseli yazılmamış eşya, türünün başka renkte çizimini alır."""
    from game.items import ITEMS
    for m in manifests:
        mid = m["id"]
        for it in m.get("items", ()):
            key = "%s:%s" % (mid, it["id"])
            if it.get("icon") and key in sprites.icons:
                continue
            try:
                if it.get("pixels"):
                    sprites.icons[key] = _tex(ART, ART, pixel_bytes(it["pixels"], it["palette"]))
                    continue
                look = it.get("look") or it.get("base") or LIKE.get(it["cat"], "gear")
                col = it.get("color")
                if not col and not it.get("look"):
                    col = AUTO[sum(map(ord, key)) % len(AUTO)]
                src = sprites.icons.get(look)
                if src is None:
                    continue
                wood = ITEMS.get(look, {}).get("cat") in ("weapon", "tool")
                sprites.icons[key] = _copy(src, col, wood) if col else src
            except Exception as exc:                        # bozuk çizim oyunu durdurmaz
                print("mod çizimi:", key, exc)
        for c in m.get("creatures", ()):
            if c.get("sprite") or not c.get("color"):
                continue
            name = ("%s:%s" % (mid, c["id"])).replace(":", "_").replace(".", "_").replace("-", "_")
            for f in (0, 1):
                src = sprites.tex.get("%s_%d" % (c["base"], f))
                if src is not None:
                    try:
                        sprites.tex["%s_%d" % (name, f)] = _copy(src, c["color"])
                    except Exception as exc:
                        print("mod çizimi:", name, exc)


# ------------------------------------------------------------------ dosya seçme
REQ = 4343
_wait = {}


def on_android():
    from kivy.utils import platform
    return platform == "android"


def pick_file(done, fail):
    """Dosya seçtirir. done(bytes) ya da fail(yazı) ana iş parçacığında çağrılır; vazgeçilirse hiçbiri çağrılmaz."""
    if on_android():
        try:
            _pick_android(done, fail)
        except Exception as exc:
            print("mod dosyası:", exc)
            fail("Dosya seçici açılamadı. Mod yazısını kopyalayıp Panodan Yapıştır'ı kullanabilirsin.")
    else:
        FileModal(done, fail).open()


def _pick_android(done, fail):
    from android import activity
    from jnius import autoclass
    Intent = autoclass("android.content.Intent")
    act = autoclass("org.kivy.android.PythonActivity").mActivity
    it = Intent(Intent.ACTION_OPEN_DOCUMENT)
    it.addCategory(Intent.CATEGORY_OPENABLE)
    it.setType("*/*")
    _wait.update(done=done, fail=fail)
    if not _wait.get("bound"):
        activity.bind(on_activity_result=_android_result)
        _wait["bound"] = True
    act.startActivityForResult(it, REQ)


def _android_result(req, res, intent):
    if req != REQ or intent is None or res != -1:           # -1: RESULT_OK
        return
    try:
        from jnius import autoclass
        act = autoclass("org.kivy.android.PythonActivity").mActivity
        fd = act.getContentResolver().openFileDescriptor(intent.getData(), "r").detachFd()
        with os.fdopen(fd, "rb") as f:
            data = f.read(F.MAX_FILE + 1)
    except Exception as exc:
        print("mod dosyası:", exc)
        Clock.schedule_once(lambda dt: _wait["fail"]("Dosya okunamadı. Başka bir dosya dene."), 0)
        return
    Clock.schedule_once(lambda dt: _wait["done"](data), 0)


def _start_dir():
    home = os.path.expanduser("~")
    for d in ("Downloads", "İndirilenler", "Download"):
        p = os.path.join(home, d)
        if os.path.isdir(p):
            return p
    return home


def FileModal(done, fail):
    """Bilgisayarda dosya listesi (klasörler, .json, .wfmod)."""
    from kivy.uix.scrollview import ScrollView
    from .panels6 import WoodModal
    from .sidepanel import title_row, note
    m = WoodModal(size_hint=(0.72, 0.86))
    m.root_box.add_widget(title_row("Mod dosyası seç", m.dismiss))
    where = note("")
    m.root_box.add_widget(where)
    sv = ScrollView(do_scroll_x=False, bar_width=dp(5))
    m.root_box.add_widget(sv)

    def go(path):
        m.path = path
        where.text = path
        sv.clear_widgets()
        g = GridLayout(cols=1, spacing=dp(4), size_hint_y=None)
        g.bind(minimum_height=g.setter("height"))
        try:
            names = sorted(os.listdir(path), key=str.lower)
        except OSError:
            names = []
        rows = [("back", "Üst klasör", os.path.dirname(path), True)] if os.path.dirname(path) != path else []
        rows += [("chest", n, os.path.join(path, n), True) for n in names
                 if not n.startswith(".") and os.path.isdir(os.path.join(path, n))]
        rows += [("book", n, os.path.join(path, n), False) for n in names
                 if n.lower().endswith((".json", ".wfmod", ".txt", ".zip"))]
        m.btns = {}
        for ic, n, p, is_dir in rows:
            b = IconButton(ic, n, kind="wood" if is_dir else "green", size_hint_y=None, height=dp(44))
            b.row = True
            b.bind(on_release=lambda btn, q=p, d=is_dir: go(q) if d else pick(q))
            m.btns[n] = b
            g.add_widget(b)
        if not any(not r[3] for r in rows):
            g.add_widget(note("Bu klasörde mod dosyası yok (.json ya da .wfmod)."))
        sv.add_widget(g)
        sv.scroll_y = 1

    def pick(p):
        m.dismiss()
        try:
            with open(p, "rb") as f:
                data = f.read(F.MAX_FILE + 1)
        except OSError:
            fail("Dosya okunamadı.")
            return
        done(data)
    m.go, m.pick = go, pick
    go(_start_dir())
    return m


# ------------------------------------------------------------------ Modlar penceresinin eylemleri
class ModLoadMixin:
    """ModManagerPanel'e eklenir: dosyadan, panodan yükleme ve prompt kopyalama."""

    def _load_file(self):
        pick_file(self._load_data, self._say)

    def _say(self, text, good=False):
        self.status.color = (0.62, 0.92, 0.6, 1) if good else (1, 0.66, 0.55, 1)
        self.status.text = text

    def _load_data(self, data):
        try:
            m = F.install(self.app.mod_store, data)
        except ModError as exc:
            self._say(str(exc) + ("" if str(exc).endswith((".", "?")) else "."))
            return None
        if getattr(self.app, "sprites", None):
            self.app.sprites.load_mod_icons(self.app.mod_store)
        self.show("installed")
        self._say("%s yüklendi." % m["name"], True)
        return m

    def _paste(self):
        from kivy.core.clipboard import Clipboard
        try:
            text = Clipboard.paste() or ""
        except Exception:
            text = ""
        return self._load_data(text)

    def _copy_prompt(self, full=True):
        from kivy.core.clipboard import Clipboard
        try:
            Clipboard.copy(F.prompt(full))
            self._say("%s prompt kopyalandı. Yapay zekâya yapıştır, en sona ne istediğini yaz." % ("Tam" if full else "Kısa"), True)
        except Exception:
            self._say("Kopyalanamadı.")

    def load_row(self):
        row = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(8))
        for ic, tx, fn, kind in (("chest", "Dosyadan Yükle", self._load_file, "green"),
                                 ("copy", "Panodan Yapıştır", self._paste, "green")):
            b = IconButton(ic, tx, kind=kind)
            b.bind(on_release=lambda btn, f=fn: f())
            row.add_widget(b)
        row.search_text = "Dosyadan Yükle Panodan Yapıştır"
        return row

    def build_ai(self, add):
        from .sidepanel import note
        for n, head, text, btns in (
                (1, "Promptu kopyala", "Tam prompt her şeyi örneklerle anlatır, en iyi sonucu verir. Yapay zekâ \"çok uzun\" derse "
                                       "kısasını kullan.",
                 (("copy", "Tam", lambda: self._copy_prompt(True)), ("copy", "Kısa", lambda: self._copy_prompt(False)))),
                (2, "Yapay zekâya yapıştır, İSTEĞİM yazan yere ne istediğini yaz",
                 "Örnek: Çölde yaşayan altın bir deve olsun, ondan altın yün düşsün, yünle hızlı koşturan bot yapılsın.",
                 ()),
                (3, "Cevabı oyuna yükle", "Cevabın tamamını kopyalayıp yapıştır ya da dosyasını seç.",
                 (("copy", "Yapıştır", self._paste), ("chest", "Dosya Seç", self._load_file))),
                (4, "Dünyanda aç", "Yüklenen mod her dünyada kapalı gelir. Yeni dünyada Oynanış Ayarları, kayıtlı dünyada "
                    "Dünyayı Düzenle içindeki Modlar sekmesinden açarsın.", ())):
            row = BoxLayout(size_hint_y=None, height=dp(78), spacing=dp(8), padding=(dp(10), dp(6)))
            row.search_text = head + " " + text
            panel_bg(row, "ui_panel_dark")
            num = Label(text=str(n), bold=True, font_size=sp(26), color=(1, 0.86, 0.45, 1), size_hint_x=None, width=dp(34))
            row.add_widget(num)
            lb = Label(text="[b]%s[/b]\n[size=%d][color=dbccad]%s[/color][/size]" % (head, int(sp(13)), text), markup=True,
                       color=CREAM, font_size=sp(16), halign="left", valign="middle")

            def fit(*a, l=lb, r=row):
                l.text_size = (l.width, None)
                r.height = max(dp(66), l.texture_size[1] + dp(18))
            lb.bind(width=fit, texture_size=fit)
            row.add_widget(lb)
            for ic, tx, fn in btns:
                b = IconButton(ic, tx, kind="green", size_hint=(None, None), width=dp(136), height=dp(46),
                               pos_hint={"center_y": 0.5})
                b.bind(on_release=lambda btn, f=fn: f())
                row.add_widget(b)
            add(row)
        add(note("Mod dosyası yalnız bilgi taşır, kod çalıştıramaz. Yanlış yazılan yeri oyun Türkçe söyler; o yazıyı "
                 "yapay zekâya gönderirsen düzeltir."))


# ------------------------------------------------------------------ dünya ayarlarındaki Modlar sekmesi
def mod_rows(values, store, keys=None, on_change=None):
    """Yüklü modlar, bu dünya için Açık / Kapalı. .btns: {mod: {True/False: düğme}}"""
    from .sidepanel import note
    grid = GridLayout(cols=1, spacing=dp(6), size_hint_y=None)
    grid.bind(minimum_height=grid.setter("height"))
    grid.btns = {}
    ms = store.world_mods() if store is not None else []
    if not ms:
        grid.add_widget(note("Yüklü mod yok. Ayarlar'daki Modlar'dan dosya olarak yükleyebilir ya da yapay zekâya "
                             "yazdırabilirsin."))
    for m in ms:
        row = BoxLayout(size_hint_y=None, height=dp(58), spacing=dp(6))
        lb = Label(text="[b]%s[/b]\n[size=%d][color=dbccad]%s[/color][/size]" % (m["name"], int(sp(12)), F.describe(m)),
                   markup=True, color=CREAM, font_size=sp(15), size_hint_x=0.5, halign="left", valign="middle")
        lb.bind(width=lambda l, w: setattr(l, "text_size", (w, None)),
                texture_size=lambda l, ts, r=row: setattr(r, "height", max(dp(52), ts[1] + dp(8))))
        row.add_widget(lb)
        btns = grid.btns[m["id"]] = {}

        def paint(mid=m["id"], btns=btns):
            on = mid in (values.get("mods_on") or ())
            for v, b in btns.items():
                if v in (True, False):
                    b.restyle("green" if v == on else "wood")

        def pick(v, man=m, paint=paint):
            if (man["id"] in (values.get("mods_on") or ())) != v:
                F.toggle(values, man, v, keys)
            paint()
            if on_change:
                on_change()
        for v, nm in ((True, "Açık"), (False, "Kapalı")):
            b = IconButton("", nm, kind="wood", size_hint=(0.25, None), height=dp(46), pos_hint={"center_y": 0.5})
            b.bind(on_release=lambda btn, vv=v, p=pick: p(vv))
            btns[v] = b
            row.add_widget(b)
        paint()
        d = IconButton("", "Ayrıntı", kind="wood", size_hint=(None, None), size=(dp(104), dp(46)), pos_hint={"center_y": 0.5})
        d.bind(on_release=lambda btn, man=m: _detail(man))      # 1.0.0.4.4
        row.add_widget(d, index=2)
        grid.btns[m["id"]]["info"] = d
        grid.add_widget(row)
    return grid


def _detail(manifest):
    from kivy.app import App
    from .v1044_moddetail import ModDetail
    ModDetail(App.get_running_app(), manifest).open()


def store_of(app=None):
    from kivy.app import App
    return getattr(app or App.get_running_app(), "mod_store", None)
