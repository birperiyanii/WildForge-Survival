"""v0.5.1: dünya özelleştirme, kayıtlı dünya düzenleme (ad + ayar) ve sikke marketi pencereleri.
Menüde de açıldıkları için oyun ekranına bağlı değildirler (yalnızca app gerekir)."""

from kivy.clock import Clock
from kivy.graphics import Color, Rectangle
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.modalview import ModalView
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget

from game.items import ITEMS
from game.modes import (CUSTOM, CUSTOM_DEFAULTS, ALL_OPTIONS, PRESET_KEYS, WORLD_KEYS, EDIT_KEYS, MODES, MODE_ORDER,
                        MULTI_KEYS, CATEGORIES, options_for_mode)

CAT_HELP = {
    "basic": "Başlangıç biyomları birden çok seçilebilir; dünya bunlardan birinde başlatır. Tehlikeli biyomlar "
             "başlangıç için listelenmez.",
    "gen": "Dünya üretimini değiştirir ve dünya oluştuktan sonra değişmez. Her dünya bütün biyomları içermez.",
    "rules": "Zaman, hava, mevsim, canlı ve boss kuralları. Modun kimliği (ör. kalıcı ölüm) korunur.",
    "hard": "Sıcaklık, çevresel tehlike ve boss zorluğu çarpanları.",
}
from game import market as M
from .hud import PANEL_BORDER, panel_bg
from .sprites import ui_path
from .theme import IconButton, title, CREAM, GOLD, MUTED


class WoodModal(ModalView):
    def __init__(self, **kw):
        kw.setdefault("size_hint", (0.86, 0.92))
        super().__init__(auto_dismiss=False, background=ui_path("ui_panel_wood"), border=PANEL_BORDER,
                         background_color=(1, 1, 1, 1), overlay_color=(0, 0, 0, 0.55), **kw)
        self.root_box = BoxLayout(orientation="vertical", padding=(dp(22), dp(12), dp(22), dp(14)), spacing=dp(6))
        self.add_widget(self.root_box)


def option_rows(values, keys=None, on_change=None):
    """Seçenek satırları (ALL_OPTIONS); values sözlüğü yerinde değişir. Çok seçenekli satırlar (biyomlar)
    birkaç satıra sarılır."""
    grid = GridLayout(cols=1, spacing=dp(6), size_hint_y=None)
    grid.bind(minimum_height=grid.setter("height"))
    btns = {}
    by_key = {o[0]: o for o in ALL_OPTIONS}
    order = [by_key[k] for k in keys if k in by_key] if keys is not None else list(ALL_OPTIONS)
    for key, name, opts, default in order:                 # verilen sırayla (özel dünya ayarları önce)
        many = len(opts) > 4
        cols = 4 if many else len(opts)
        nrows = (len(opts) + cols - 1) // cols
        row = BoxLayout(size_hint_y=None, height=dp(46) * nrows + dp(4) * (nrows - 1), spacing=dp(6))
        lb = Label(text=name, color=CREAM, font_size=sp(15), size_hint_x=0.26, halign="left", valign="middle",
                   bold=True)
        lb.bind(size=lambda l, s_: setattr(l, "text_size", s_))
        row.add_widget(lb)
        box = GridLayout(cols=cols, spacing=dp(4))
        row.add_widget(box)
        btns[key] = {}
        multi = key in MULTI_KEYS

        def is_on(k, vv, default=default, multi=multi):
            cur = values.get(k, default)
            if multi:
                cur = list(cur or [])
                return (vv in cur) if vv != "random" else not cur
            return cur == vv
        for v, nm in opts:
            b = IconButton("", nm, kind="green" if is_on(key, v) else "wood")

            def pick(btn, k=key, vv=v, multi=multi):
                if multi:                                   # v0.6.0 çoklu seçim; "Rastgele" seçimi temizler
                    cur = list(values.get(k) or [])
                    if vv == "random":
                        cur = []
                    elif vv in cur:
                        cur.remove(vv)
                    else:
                        cur.append(vv)
                    values[k] = cur
                else:
                    values[k] = vv
                for v2, b2 in btns[k].items():
                    b2.restyle("green" if is_on(k, v2) else "wood")
                if on_change:
                    on_change()
            b.bind(on_release=pick)
            box.add_widget(b)
            btns[key][v] = b
        grid.add_widget(row)
    grid.btns = btns
    return grid


def summary(values):
    parts = []
    for key, name, opts, default in ALL_OPTIONS:
        v = values.get(key, default)
        if key in MULTI_KEYS:
            v = list(v or [])
            if v:
                parts.append("%s: %s" % (name, ", ".join(dict(opts).get(x, x) for x in v)))
            continue
        if v != default and v in dict(opts):
            parts.append("%s: %s" % (name, dict(opts)[v]))
    return " · ".join(parts) if parts else "Varsayılan ayarlar"


class WorldOptionsPanel(WoodModal):
    """Yeni dünya ayarları. keys=PRESET_KEYS: "Dünyayı Özelleştir" (her mod için ön ayarlar);
    keys=WORLD_KEYS+PRESET_KEYS: "Özelleştirilmiş Dünya" modu (biyomlar, köyler, tehditler...)."""

    def __init__(self, values, on_done, keys=None, heading="Dünyayı Özelleştir", note=None, mode=None, **kw):
        super().__init__(**kw)
        self.values = values
        self.on_done = on_done
        self.mode = mode
        self.keys = keys or (options_for_mode(mode) if mode else PRESET_KEYS)
        self.root_box.add_widget(title(heading, 22))
        self.cat_btns = {}
        self.cats = [c for c in CATEGORIES if not mode or options_for_mode(mode, c[0])] if mode else []
        if self.cats:                                   # v0.6.0: temel / gelişmiş kategori sekmeleri
            tabs = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(6))
            for cid, cname, _ in self.cats:
                b = IconButton("", cname, kind="wood")
                b.bind(on_release=lambda btn, c=cid: self.show_cat(c))
                tabs.add_widget(b)
                self.cat_btns[cid] = b
            self.root_box.add_widget(tabs)
            from game.modes import PRESETS                 # v1.0.0 hızlı ön ayarlar
            pr = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(6))
            pr.add_widget(Label(text="Ön ayar:", color=GOLD, bold=True, font_size=sp(14), size_hint_x=None,
                                width=dp(80)))
            self.preset_btns = {}
            for pid, pname, _vals in PRESETS:
                b = IconButton("", pname, kind="wood")
                b.bind(on_release=lambda btn, p_=pid: self.apply_preset(p_))
                pr.add_widget(b)
                self.preset_btns[pid] = b
            self.root_box.add_widget(pr)
            self.cat_help = Label(text="", font_size=sp(13), color=MUTED, size_hint_y=None, height=dp(34),
                                  halign="left", valign="middle")
            self.cat_help.bind(size=lambda l, s_: setattr(l, "text_size", s_))
            self.root_box.add_widget(self.cat_help)
        self.sv_holder = BoxLayout()
        self.root_box.add_widget(self.sv_holder)
        self.all_btns = {}
        if self.cats:
            self.show_cat(self.cats[0][0])
        else:
            self._fill(self.keys)
        self.root_box.add_widget(Label(
            text=note or "Modun kendi kuralları korunur (ör. Acımasız'da ölüm kalıcıdır). Başlangıç sikkesiyle "
                         "Market'ten alışveriş yapabilirsin.",
            font_size=sp(13), color=MUTED, size_hint_y=None, height=dp(38), halign="center",
            text_size=(dp(640), None)))
        row = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(10))
        rs = IconButton("back", "Varsayılan", kind="wood")
        rs.bind(on_release=lambda *a: self._reset())
        ok = IconButton("play", "Tamam", kind="green")
        ok.bind(on_release=lambda *a: (self.dismiss(), self.on_done()))
        row.add_widget(rs)
        row.add_widget(ok)
        self.root_box.add_widget(row)
        self.btn_ok = ok

    def _fill(self, keys):
        self.sv_holder.clear_widgets()
        sv = ScrollView(do_scroll_x=False, bar_width=dp(4))       # her içerik değişiminde yeni ScrollView
        self.rows = option_rows(self.values, keys)
        self.all_btns.update(self.rows.btns)
        sv.add_widget(self.rows)
        self.sv_holder.add_widget(sv)

    def apply_preset(self, pid):
        from game.modes import PRESETS
        vals = next(v for p_, _n, v in PRESETS if p_ == pid)
        allowed = set(options_for_mode(self.mode)) if self.mode else set(self.keys)
        for k, v in vals.items():
            if k in allowed:
                self.values[k] = v
        for p_, b in self.preset_btns.items():
            b.restyle("green" if p_ == pid else "wood")
        self.preset = pid
        self.show_cat(getattr(self, "cat", self.cats[0][0]))

    def show_cat(self, cid):
        self.cat = cid
        for c, b in self.cat_btns.items():
            b.restyle("green" if c == cid else "wood")
        self.cat_help.text = CAT_HELP.get(cid, "")
        self._fill(options_for_mode(self.mode, cid))

    def _reset(self):
        for k in self.keys:
            d = CUSTOM_DEFAULTS[k]
            self.values[k] = list(d) if k in MULTI_KEYS else d
        if self.cats:
            self.show_cat(self.cat)
        else:
            self._fill(self.keys)


class WorldEditPanel(WoodModal):
    """Kayıtlı dünya: adını ve modunu değiştir, dünyayı bozmayan oynanış ayarlarını düzenle (v1.0.0: moda göre
    süzülen genişletilmiş güvenli ayarlar)."""
    KEYS = EDIT_KEYS

    def __init__(self, app, world, on_done, **kw):
        super().__init__(**kw)
        self.app = app
        self.world = world
        self.on_done = on_done
        self.values = dict(CUSTOM_DEFAULTS)
        self.values.update(world.get("options") or {})
        self.root_box.add_widget(title("Dünyayı Düzenle", 22))
        top = BoxLayout(size_hint_y=None, height=dp(96), spacing=dp(12))
        cover = Widget(size_hint_x=None, width=dp(150))
        if world.get("cover"):
            from kivy.core.image import Image as CoreImage
            try:
                tex = CoreImage(world["cover"], nocache=True).texture
                tex.mag_filter = "nearest"
                with cover.canvas:
                    Color(1, 1, 1, 1)
                    r = Rectangle(texture=tex)
                cover.bind(pos=lambda w, v, r=r: setattr(r, "pos", w.pos),
                           size=lambda w, v, r=r: setattr(r, "size", w.size))
            except Exception:
                pass
        top.add_widget(cover)
        col = BoxLayout(orientation="vertical", spacing=dp(4))
        col.add_widget(Label(text="Dünyanın adı", color=GOLD, bold=True, font_size=sp(15), size_hint_y=None,
                             height=dp(22), halign="left", text_size=(dp(400), None)))
        self.name_in = TextInput(text=world["name"], multiline=False, font_size=sp(17), size_hint_y=None,
                                 height=dp(46), padding=(dp(12), dp(11)), background_normal=ui_path("ui_input"),
                                 background_active=ui_path("ui_input"), border=(12, 12, 12, 12),
                                 foreground_color=(0.96, 0.91, 0.8, 1), cursor_color=(1, 0.85, 0.4, 1))
        col.add_widget(self.name_in)
        top.add_widget(col)
        self.root_box.add_widget(top)
        self.mode = world.get("mode", "infinite")
        mrow = BoxLayout(size_hint_y=None, height=dp(46), spacing=dp(4))
        ml = Label(text="Mod", color=CREAM, bold=True, font_size=sp(15), size_hint_x=0.12)
        mrow.add_widget(ml)
        self.mode_btns = {}
        for m in MODE_ORDER:
            b = IconButton("", MODES[m]["name"].replace(" Hayatta Kalma", ""),
                           kind="green" if m == self.mode else "wood")
            b.bind(on_release=lambda btn, mm=m: self._pick_mode(mm))
            mrow.add_widget(b)
            self.mode_btns[m] = b
        self.root_box.add_widget(mrow)
        from game.modes import edit_keys_for
        self.KEYS = edit_keys_for(self.mode)
        self.sv = ScrollView(do_scroll_x=False, bar_width=dp(4))
        self.sv.add_widget(option_rows(self.values, self.KEYS))
        self.root_box.add_widget(self.sv)
        self.msg = Label(text="", color=CREAM, font_size=sp(13), size_hint_y=None, height=dp(22))
        self.root_box.add_widget(self.msg)
        row = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(10))
        cancel = IconButton("back", "Vazgeç", kind="wood")
        cancel.bind(on_release=lambda *a: self.dismiss())
        save = IconButton("save", "Kaydet", kind="green")
        save.bind(on_release=lambda *a: self._save())
        row.add_widget(cancel)
        row.add_widget(save)
        self.root_box.add_widget(row)

    def _pick_mode(self, m):
        from game.modes import mode_change_allowed
        ok, why = mode_change_allowed(self.world.get("mode", "infinite"), m)
        self.msg.markup = True
        if not ok:                                     # v0.6.0: mod kimliği korunur
            self.msg.text = "[color=ff9a88]%s[/color]" % why
            return
        self.mode = m
        for k, b in self.mode_btns.items():
            b.restyle("green" if k == m else "wood")
        from game.modes import edit_keys_for                 # mod değişince güvenli ayar listesi de değişir
        self.KEYS = edit_keys_for(m)
        self.sv.clear_widgets()
        self.sv.add_widget(option_rows(self.values, self.KEYS))
        self.msg.text = "[color=ffd27a]%s[/color]" % why if why else ""

    def _save(self):
        name = self.name_in.text.strip()
        if not name:
            self.msg.text = "Ad boş olamaz."
            return
        opts = {k: self.values[k] for k in self.KEYS}
        self.app.store.update(self.world["id"], name=name, options=opts, mode=self.mode)
        self.dismiss()
        self.on_done()


class MarketPanel(WoodModal):
    """Sikke marketi. game verilirse oyundaki envanter, wid verilirse kayıt dosyası kullanılır."""

    def __init__(self, app, game=None, wid=None, **kw):
        super().__init__(**kw)
        self.app = app
        self.game = game
        self.wid = wid
        self.data = None
        if game is not None:
            self.wallet = M.Wallet(game.inventory, game.cosmetics)
        else:
            from game.game_state import INV_SIZE
            self.data = app.store.load(wid) or {}
            self.wallet = M.wallet_from_save(self.data, INV_SIZE)
        self.cat = "Tümü"
        head = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(10))
        head.add_widget(title("Market", 22, size_hint_x=0.3, size_hint_y=1))
        self.coin_lbl = Label(markup=True, font_size=sp(18), color=GOLD, bold=True, halign="right",
                              valign="middle")
        self.coin_lbl.bind(size=lambda l, s_: setattr(l, "text_size", s_))
        head.add_widget(self.coin_lbl)
        self.root_box.add_widget(head)
        tabs = GridLayout(rows=1, spacing=dp(4), size_hint_y=None, height=dp(42))
        self.tabs = {}
        for c in M.CATS:
            b = IconButton("", c, kind="green" if c == self.cat else "wood")
            b.bind(on_release=lambda btn, cc=c: self._set(cc))
            tabs.add_widget(b)
            self.tabs[c] = b
        self.root_box.add_widget(tabs)
        sv = ScrollView(do_scroll_x=False, bar_width=dp(4))
        self.grid = GridLayout(cols=3, spacing=dp(6), size_hint_y=None, padding=dp(2))
        self.grid.bind(minimum_height=self.grid.setter("height"))
        sv.add_widget(self.grid)
        self.root_box.add_widget(sv)
        self.msg = Label(text="Sikkeyi köylerde ticaret yaparak ve görev tamamlayarak kazanırsın.",
                         color=CREAM, font_size=sp(13), size_hint_y=None, height=dp(24))
        self.root_box.add_widget(self.msg)
        close = IconButton("exit", "Kapat", kind="red", size_hint_y=None, height=dp(48))
        close.bind(on_release=lambda *a: self.dismiss())
        self.root_box.add_widget(close)
        self.refresh()

    def _set(self, c):
        self.cat = c
        for k, b in self.tabs.items():
            b.restyle("green" if k == c else "wood")
        self.refresh()

    def refresh(self):
        self.coin_lbl.text = "%d Sikke" % self.wallet.coins()
        self.grid.clear_widgets()
        sprites = self.app.sprites
        items = []
        if self.cat in ("Tümü", "Görünüm"):
            for key, name, price in M.COSMETICS:
                items.append(("cos", key, name, 1, price, "person"))
        if self.cat != "Görünüm":
            for it, n, price, cat in M.catalog():
                if self.cat in ("Tümü", cat):
                    items.append(("item", it, ITEMS[it]["name"], n, price, None))
        for kind, key, name, n, price, icon in items:
            card = BoxLayout(size_hint_y=None, height=dp(66), spacing=dp(6), padding=(dp(8), dp(6)))
            panel_bg(card, "ui_panel_dark")
            ic = Widget(size_hint_x=None, width=dp(40))
            tex = sprites.icon(key) if kind == "item" else None
            with ic.canvas:
                Color(1, 1, 1, 1)
                r = Rectangle(texture=tex) if tex is not None else Rectangle(source=ui_path("ui_ic_" + icon))
            ic.bind(pos=lambda w, v, r=r: setattr(r, "pos", (w.x + dp(2), w.center_y - dp(18))),
                    size=lambda w, v, r=r: setattr(r, "size", (dp(36), dp(36))))
            card.add_widget(ic)
            owned = kind == "cos" and key in self.wallet.cosmetics
            lb = Label(text="[b]%s[/b]%s\n[color=f0c860]%d Sikke[/color]" % (
                name, (" x%d" % n) if n > 1 else "", price) if not owned else "[b]%s[/b]\n[color=8fe08f]Açık[/color]" % name,
                markup=True, color=CREAM, font_size=sp(14), halign="left", valign="middle", shorten=True)
            lb.bind(size=lambda l, s_: setattr(l, "text_size", s_))
            card.add_widget(lb)
            b = IconButton("", "Al", kind="green" if not owned and self.wallet.coins() >= price else "wood",
                           size_hint_x=None, width=dp(64))
            b.disabled = owned
            b.bind(on_release=lambda btn, k=kind, kk=key, nm=name, nn=n, pp=price: self._buy(k, kk, nm, nn, pp))
            card.add_widget(b)
            self.grid.add_widget(card)

    def _buy(self, kind, key, name, n, price):
        if kind == "cos":
            m = self.wallet.buy_cosmetic(key, name, price)
        else:
            m = self.wallet.buy(key, n, price)
        self.msg.text = m
        if self.data is not None:
            M.write_wallet(self.data, self.wallet)
            self.app.store.save(self.wid, self.data)
        self.app.play("coin")
        self.refresh()
