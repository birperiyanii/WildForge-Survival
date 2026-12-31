"""1.0.0.4.4 mod pencereleri: modun yazdığı sayfaları oyunun kendi penceresinde gösterir (her tema, pencere içi boyutu, arama yok).
Çizilen her şey veriden gelir; düğmeler yalnız game/v1044/modwin44.run'ın bildiği işleri yapar."""
from kivy.clock import Clock
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.utils import escape_markup

from game.items import ITEMS
from game.v1044 import modwin44 as W

from .hud import panel_bg
from .sidepanel import SidePanel, note
from .theme import CREAM, IconButton

GOOD, BAD = (0.66, 0.94, 0.62, 1), (1, 0.66, 0.55, 1)


def look_tex(sprites, look):
    """{"item"|"creature"|"pixels"} -> doku ya da None."""
    if not look:
        return None
    if look.get("pixels"):
        from .v1043_mods import ART, _tex, pixel_bytes
        return _tex(ART, ART, pixel_bytes(look["pixels"], look["palette"]))
    if look.get("item"):
        return sprites.icons.get(look["item"])
    return creature_tex(sprites, look.get("creature"))


def creature_tex(sprites, cid, base=None):
    """Canlının kendi çizimi; rengi değiştirilmemiş mod canlısı temel aldığı canlı gibi görünür."""
    from game.entities import SPECS
    if not cid:
        return None
    sp_ = SPECS.get(cid) or SPECS.get(base) or {}
    names = [cid.replace(":", "_").replace(".", "_").replace("-", "_"), sp_.get("sprite"), base or cid]
    for n in names:
        for suf in ("_0", "_down_0", "_right_0", ""):
            t = sprites.tex.get("%s%s" % (n, suf)) if n else None
            if t is not None:
                return t
    return None


def pic(tex, w, h=None, **kw):
    if tex is not None:
        tex.mag_filter = "nearest"
    return Image(texture=tex, size_hint=(None, None), size=(w, h or w), fit_mode="contain", opacity=1 if tex is not None else 0, **kw)


def text_label(text, size=15, color=CREAM, bold=False, halign="left", **kw):
    """Genişliğine sarılan, boyu yazısı kadar olan yazı."""
    lb = Label(text=text, font_size=sp(size), color=color, bold=bold, halign=halign, valign="middle", size_hint_y=None, **kw)
    lb.bind(width=lambda l, w: setattr(l, "text_size", (w, None)), texture_size=lambda l, t: setattr(l, "height", t[1] + dp(2)))
    return lb


def bundle(sprites, items, g=None, names=None):
    """Eşya simgeleri ve sayıları yan yana; g verilirse eksik olanın sayısı kırmızı yazar."""
    row = BoxLayout(size_hint=(None, None), height=dp(30), spacing=dp(8))
    row.bind(minimum_width=row.setter("width"))
    for i, n in items.items():
        one = BoxLayout(size_hint_x=None, width=dp(30), spacing=dp(3))
        one.add_widget(pic(sprites.icons.get(i), dp(28), pos_hint={"center_y": .5}))
        name = (names or {}).get(i) or (W.need_name(i) if i in ITEMS else i)
        ok = g is None or g.inventory.count(i) >= n
        lb = Label(text=(name if not n else "%d %s" % (n, name)) if g is None else "%d/%d %s" % (g.inventory.count(i), n, name), font_size=sp(13),
                   color=CREAM if g is None else GOOD if ok else BAD, size_hint_x=None)
        lb.bind(texture_size=lambda l, t, o=one: (setattr(l, "width", t[0]), setattr(o, "width", t[0] + dp(31))))
        one.add_widget(lb)
        row.add_widget(one)
    return row


def flow(widgets, width_of):
    """Sığmayan parçayı alta indiren satırlar (StackLayout, boyu içeriği kadar)."""
    from kivy.uix.stacklayout import StackLayout
    st = StackLayout(size_hint_y=None, spacing=(dp(12), dp(4)))
    st.bind(minimum_height=st.setter("height"))
    for w in widgets:
        st.add_widget(w)
    return st


def tag(text, color=(1, 0.86, 0.45, 1)):
    lb = Label(text=text, font_size=sp(13), bold=True, color=color, size_hint=(None, None), height=dp(30))
    lb.bind(texture_size=lambda l, t: setattr(l, "width", t[0]))
    return lb


class ModWindow(SidePanel):
    """key: (mod, pencere). Birden çok sayfa varsa solda sayfa düğmeleri ya da modun kendi düğmeleri."""
    SEARCH = False

    def __init__(self, screen, key, pid=None, **kw):
        self.screen, self.key = screen, tuple(key)
        self._mk43 = (ModWindow, (screen, self.key), {})
        self.w = W.windows(screen.game)[self.key]
        self.TITLE = self.w["name"]
        self.TABS = tuple((p["id"], p["name"], "") for p in self.w["pages"]) if self.w["menu"] and len(self.w["pages"]) > 1 else ()
        self.back = []
        kw.setdefault("size_hint", (0.86, 0.9) if self.TABS else (0.66, 0.88))
        super().__init__(**kw)
        self.head.title_lbl.text = escape_markup(self.w["name"]) if self.head.title_lbl.markup else self.w["name"]
        if not self.TABS:                                    # tek sütun: sol menü yok
            body = self.menu.parent.parent
            body.remove_widget(self.menu.parent)
        self.say = Label(text="", font_size=sp(14), bold=True, size_hint_y=None, height=0, halign="left", valign="middle")
        self.say.bind(size=lambda l, s_: setattr(l, "text_size", s_))
        self.foot = BoxLayout(size_hint_y=None, height=0)          # sayfa düğmeleri kaydırılmaz, hep görünür
        for w in (self.say, self.foot):
            self.sub.parent.add_widget(w)
        self.show(pid or self.w["pages"][0]["id"])

    @property
    def game(self):
        return self.screen.game

    def tell(self, text, ok=True):
        self.say.text, self.say.color = text, GOOD if ok else BAD
        self.say.height = dp(24) if text else 0

    def show(self, key):
        same = key == self.tab
        y = self.scroll.scroll_y
        super().show(key)
        p = W.page(self.game, self.key, key)
        self.sub.text = "" if not p or len(self.w["pages"]) < 2 or p["name"] == self.w["name"] else p["name"]
        self.sub.height = dp(30) if self.sub.text else 0
        if same:
            self.scroll.scroll_y = y

    def build_tab(self, key, add):
        g, s = self.game, self.screen.sprites
        p = W.page(g, self.key, key)
        if p is None:
            return
        self.btns = {}
        self.foot.clear_widgets()
        self.foot.height = 0
        tex = look_tex(s, p["image"])
        if tex is not None:
            top = BoxLayout(size_hint_y=None, height=dp(100), spacing=dp(14), padding=(dp(4), dp(2)))
            top.add_widget(pic(tex, dp(96), pos_hint={"top": 1}))
            lb = text_label(p["text"], 16, pos_hint={"top": 1})
            top.add_widget(lb)
            lb.bind(height=lambda l, h, r=top: setattr(r, "height", max(dp(100), h + dp(6))))
            add(top)
        elif p["text"]:
            add(text_label(p["text"], 16))
        rows = [(("r", i), r["text"], r["image"], r["act"]) for i, r in enumerate(p["rows"])]
        nav = []
        for i, a in enumerate(p["buttons"]):
            if a.get("take") or a.get("give") or a.get("learn"):
                rows.append((("b", i), "", {}, a))
            else:
                nav.append((("b", i), a))
        for spot, text, img, a in rows:
            add(self._line(spot, text, look_tex(s, img), a))
        if self.back and not self.TABS and not any(q["text"] == "Geri" for _s, q in nav):
            nav.insert(0, (None, {"text": "Geri"}))
        if nav:
            cols = 1 if len(nav) == 1 else 3 if len(nav) in (3, 5, 6) else 2
            gr = GridLayout(cols=cols, spacing=dp(8), size_hint_y=None, height=dp(-(-len(nav) // cols) * 56 - 8))
            for spot, a in nav:
                b = IconButton("", a["text"], kind="red" if a.get("close") else "wood" if spot is None else "green")
                b.bind(on_release=lambda _b, q=spot: self._tap(q))
                gr.add_widget(b)
                self.btns[spot] = b
            self.foot.height = gr.height
            self.foot.add_widget(gr)
            from .v1044_zoom import watch
            watch(gr, lambda gr=gr: list(gr.children))

    def _line(self, spot, text, tex, a):
        """Liste satırı: resim, yazı, verilen ve alınan eşyalar, sağda düğmesi."""
        g, s = self.game, self.screen.sprites
        row = BoxLayout(size_hint_y=None, height=dp(58), spacing=dp(10), padding=(dp(10), dp(6)))
        panel_bg(row, "ui_panel_dark")
        if tex is not None:
            row.add_widget(pic(tex, dp(46), pos_hint={"center_y": .5}))
        col = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(3), pos_hint={"center_y": .5})
        col.bind(minimum_height=col.setter("height"), height=lambda c, h: setattr(row, "height", max(dp(58), h + dp(14))))
        if text:
            col.add_widget(text_label(text, 15))
        if a:
            bits = []
            if a.get("take"):
                bits += [tag("Verirsin"), bundle(s, a["take"], g)]
            if a.get("give"):
                bits += [tag("Alırsın"), bundle(s, a["give"])]
            if a.get("learn"):
                outs = {}
                for r in g.mods[self.key[0]]["recipes"]:
                    if r["id"] in a["learn"]:
                        outs[r["out"]] = 0                   # sayı yazılmaz: tarif öğreniliyor
                bits += [tag("Öğrenirsin"), bundle(s, outs)]
            if bits:
                col.add_widget(flow(bits, None))
            why = W.why_not(g, self.key, self.tab, spot)
            if why and not why.startswith("Eksik"):
                col.add_widget(text_label(why, 13, (1, 0.82, 0.5, 1)))
        row.add_widget(col)
        if a:
            no = W.why_not(g, self.key, self.tab, spot)
            b = IconButton("", a["text"], kind="wood" if no else "green", size_hint=(None, None), size=(dp(132), dp(46)),
                           pos_hint={"center_y": .5})
            b.bind(on_release=lambda _b, q=spot: self._tap(q))
            row.add_widget(b)
            self.btns[spot] = b
        return row

    def _tap(self, spot):
        app = self.screen.app
        if spot is None:                                     # Geri
            app.play("click")
            self.tell("")
            self.show(self.back.pop())
            return
        ok, text, go = W.run(self.game, self.key, self.tab, spot)
        app.play("click" if ok else "error")
        self.tell(text, ok)
        if go.get("close"):
            self.dismiss()
        elif go.get("window"):
            k = (self.key[0], go["window"])
            if k in W.windows(self.game):
                from .panels4 import swap_panel
                swap_panel(self, lambda: ModWindow(self.screen, k))
        elif go.get("page"):
            if go["page"] != self.tab:
                if go["page"] in self.back:                  # önceki sayfaya dönen düğme geçmişi uzatmaz
                    del self.back[self.back.index(go["page"]):]
                else:
                    self.back.append(self.tab)
            self.show(go["page"])
        else:
            self.show(self.tab)


def open_key(screen):
    """Ekrandaki Mod tuşu: tek pencere varsa onu, çoksa seçim listesini açar."""
    g = screen.game
    ks = W.by_key(g) if g is not None else []
    if len(ks) == 1:
        screen.open_panel(ModWindow(screen, ks[0]))
    elif ks:
        screen.open_panel(ModPicker(screen, ks))


class ModPicker(SidePanel):
    TITLE = "Mod pencereleri"
    SEARCH = False

    def __init__(self, screen, keys, **kw):
        self.screen, self.keys = screen, keys
        kw.setdefault("size_hint", (0.56, 0.8))
        super().__init__(**kw)
        body = self.menu.parent.parent
        body.remove_widget(self.menu.parent)
        self.sub.height = 0
        self.show("all")

    def build_tab(self, key, add):
        ws = W.windows(self.screen.game)
        self.btns = {}
        for k in self.keys:
            if k not in ws:
                continue
            row = BoxLayout(size_hint_y=None, height=dp(58), spacing=dp(10), padding=(dp(10), dp(5)))
            panel_bg(row, "ui_panel_dark")
            tex = look_tex(self.screen.sprites, ws[k]["icon"])
            if tex is not None:
                row.add_widget(pic(tex, dp(44), pos_hint={"center_y": .5}))
            lb = Label(text=ws[k]["name"], bold=True, color=CREAM, font_size=sp(16), halign="left", valign="middle")
            lb.bind(size=lambda l, v: setattr(l, "text_size", v))
            row.add_widget(lb)
            b = IconButton("", "Aç", kind="green", size_hint_x=None, width=dp(120))
            b.bind(on_release=lambda _b, q=k: self._open(q))
            row.add_widget(b)
            self.btns[k] = b
            add(row)

    def _open(self, k):
        from .panels4 import swap_panel
        self.screen.app.play("click")
        swap_panel(self, lambda: ModWindow(self.screen, k))
