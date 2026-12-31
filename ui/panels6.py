"""v0.5.1: dünya özelleştirme, kayıtlı dünya düzenleme (ad + ayar) ve sikke marketi pencereleri.
Menüde de açıldıkları için oyun ekranına bağlı değildirler (yalnızca app gerekir)."""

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
from game.modes import CUSTOM_DEFAULTS, ALL_OPTIONS, PRESET_KEYS, MODES, MULTI_KEYS, CATEGORIES, options_for_mode

CAT_HELP = {
    "basic": "Zorluk, ihtiyaçlar, kaynaklar, başlangıç seti, saat, mevsim ve harita.",
    "start": "Başlangıç biyomları birden çok seçilebilir; dünya bunlardan birinde başlatır. Tehlikeli biyomlar "
             "başlangıç için listelenmez. Tek biyomlu dünya bütün dünyayı o biyom yapar.",
    "gen": "Dünya üretimini değiştirir ve dünya oluştuktan sonra değişmez. Her dünya bütün biyomları içermez.",
    "rules": "Zaman, hava, mevsim, canlı ve boss kuralları. Modun kimliği (ör. kalıcı ölüm) korunur.",
    "hard": "Sıcaklık, çevresel tehlike ve boss zorluğu çarpanları.",
    "survival": "Yaratıcı modda can, açlık, susuzluk, enerji ve mana göstergeleri, etkileri ve ölüm.",
    "game": "Ateş, TNT, ganimet, can yenilenmesi, uyku, yeniden doğma ve çok oyunculuda dost ateşi.",
    "toggles": "Oyunun parçalarını tek tek açıp kapat. Açlık kapalıysa yemek yalnız can verir; Araçlar kapalıysa yalnız sal "
               "ve tekne kalır. Bosslar, Mevsim döngüsü ve Gün uzunluğu Dünya Kuralları'nda, Ateş yayılımı Oyun "
               "Kuralları'ndadır.",
    "mods": "Yüklü modlar her dünyada kapalı gelir. Açtığın modun oyun kuralları buradaki öteki sekmelere de işlenir.",
    "cheats": "Hileler her dünyada kapalı başlar. [b]Hileler aktif[/b] açıksa aşağıdaki ayarlar uygulanır ve oyunda "
              "Duraklat menüsündeki Gerçeklik ile Hileler çalışır; kapalıysa hiçbiri uygulanmaz. Her ölüm sebebi ve "
              "durum için kademe: Kapalı, Hafif (yarı), Normal, Zor (1,5 kat), Ölümcül (2 kat). Acımasız modda hile yoktur.",
}
from game import market as M
from .hud import PANEL_BORDER, panel_bg
from .sprites import ui_path
from .theme import IconButton, title, CREAM, GOLD, MUTED
from .sidepanel import SidePanel, note


class WoodModal(ModalView):
    def __init__(self, **kw):
        kw.setdefault("size_hint", (0.86, 0.92))
        super().__init__(auto_dismiss=False, background=ui_path("ui_panel_wood"), border=PANEL_BORDER,
                         background_color=(1, 1, 1, 1), overlay_color=(0, 0, 0, 0.55), **kw)
        from ui.v1044_zoom import enter
        pad, gap = (dp(22), dp(12), dp(22), dp(14)), dp(6)
        enter(self)                                        # 1.0.0.4.4 Pencere içi boyutu
        self.root_box = BoxLayout(orientation="vertical", padding=pad, spacing=gap)
        self.add_widget(self.root_box)


def option_rows(values, keys=None, on_change=None, names=None):
    """Seçenek satırları (ALL_OPTIONS); values sözlüğü yerinde değişir. Çok seçenekli satırlar (biyomlar)
    birkaç satıra sarılır."""
    grid = GridLayout(cols=1, spacing=dp(6), size_hint_y=None)
    grid.bind(minimum_height=grid.setter("height"))
    btns = {}
    by_key = {o[0]: o for o in ALL_OPTIONS}
    order = [by_key[k] for k in keys if k in by_key] if keys is not None else list(ALL_OPTIONS)
    for key, name, opts, default in order:
        name = (names or {}).get(key, name)                # verilen sırayla (özel dünya ayarları önce)
        many = len(opts) > 5                                 # v1.0.0.3.8: 5 kademeli satırlar tek sırada
        cols = 4 if many else len(opts)
        nrows = (len(opts) + cols - 1) // cols
        lines = 1 + len(name) // 15                          # v1.0.0.3.5: uzun ayar adı kırpılmasın
        row = BoxLayout(size_hint_y=None, height=max(dp(46) * nrows + dp(4) * (nrows - 1), sp(19) * lines + dp(8)),
                        spacing=dp(6))
        lb = Label(text=name, color=CREAM, font_size=sp(15), size_hint_x=0.3, halign="left",
                   valign="top" if nrows > 1 else "middle", bold=True)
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

            def pick(btn, k=key, vv=v, multi=multi, is_on=is_on):     # v1.0.0.1: satırın kendi is_on'u
                                                                    # (geç bağlama: çoklu biyom yeşil olmuyordu)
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


CAT_ICONS = {"basic": "gears", "rules": "sun", "hard": "skull", "game": "flame", "cheats": "key", "toggles": "check", "mods": "book",
             "start": "globe", "gen": "house", "mode": "target", "all": "gears"}


class WorldOptionsPanel(WoodModal):
    """Yeni dünya ayarları. v1.0.0.3.7 (kullanıcı isteği): v1.0.0.3.3'teki görünüm geri geldi — başlık ortada,
    kategori sekmeleri üstte bir satırda, oyun modu tek satırda; ayarlar ve özellikler bugünkü gibi.
    mode=<5 moddan biri>: "Oynanış Ayarları" (v1.0.0.3.7'ye kadar adı "Özelleştir"): Temel, Dünya Kuralları, Zorluk,
    Oyun Kuralları, Hileler (+ Yaratıcı'da Hayatta Kalma).
    mode="custom": "Özelleştirilmiş Dünya": oyun modu satırı (birden çok mod seçilebilir, kuralları birleşir) +
    dünya üretimi (Başlangıç ve Biyomlar, Yapılar ve Kaynaklar)."""

    def __init__(self, values, on_done, keys=None, heading="Oynanış Ayarları", note=None, mode=None, seed_tools=None,
                 **kw):
        from game.modes import WORLDGEN_CATEGORIES, BASE_MODES, PRESETS
        super().__init__(**kw)
        self.values = values
        self.on_done = on_done
        self.mode = mode
        self.keys = keys or (options_for_mode(mode) if mode else PRESET_KEYS)
        self.note_text = note
        self.seed_tools = seed_tools
        from .sidepanel import title_row
        self.title_row = title_row(heading, self._ok)          # v1.0.0.3.7: Kapat sağ üstte
        self.root_box.add_widget(self.title_row)
        self.cat_btns = {}
        self.base_btns = {}
        self.preset_btns = {}
        self.all_btns = {}
        self.preset = None
        self.head = []                                  # kaydırılan üst satırlar (telefon yüksekliği dar)
        self.tail = []
        src = WORLDGEN_CATEGORIES if mode == "custom" else CATEGORIES
        self.cats = [c for c in src if options_for_mode(mode, c[0])] if mode else []
        if self.cats and mode != "custom":               # 1.0.0.4.3: bu dünyada açılacak modlar
            self.cats = self.cats + [("mods", "Modlar", ())]
        self.TABS = tuple((cid, cname, CAT_ICONS.get(cid, "gears")) for cid, cname, _ in self.cats) or \
            (("all", "Ayarlar", "gears"),)
        if mode == "custom":                            # oyun modu satırı (en az biri; çoklu seçimde kurallar birleşir)
            br = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(5))
            br.add_widget(Label(text="Oyun modu:", color=GOLD, bold=True, font_size=sp(14), size_hint_x=None,
                                width=dp(96)))
            sel = self._selected_modes()
            for m in BASE_MODES:
                b = IconButton("", MODES[m]["name"].replace(" Hayatta Kalma", "").replace(" Keşif", ""),
                               kind="green" if m in sel else "wood")
                b.bind(on_release=lambda btn, mm=m: self.pick_base(mm))
                br.add_widget(b)
                self.base_btns[m] = b
            self.head.append(br)
        self.seed_lbl = Label(text="", markup=True, color=CREAM, font_size=sp(14), halign="left", valign="middle")
        self.seed_lbl.bind(size=lambda l, s_: setattr(l, "text_size", s_))
        if mode != "custom":                            # v1.0.0.3.7 (kullanıcı): Seed yalnız Özelleştirilmiş Dünya'da
            seed_tools = None
            self.seed_tools = None
        if seed_tools is not None:
            sr = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(6))
            sr.add_widget(self.seed_lbl)
            for ic, tx, fn in (("reload", "Rastgele Seed", seed_tools.random_seed),
                               ("copy", "Paylaşım Kodu Kopyala", seed_tools.copy_share),
                               ("sync", "Kodu Yapıştır", seed_tools.paste_share)):
                b = IconButton(ic, tx, kind="wood", size_hint_x=0.55)
                b.bind(on_release=lambda btn, f=fn: (f(), self._seed_refresh()))
                sr.add_widget(b)
            self.head.append(sr)
            self._seed_refresh()
        self.side = None
        if self.cats:                                   # v1.0.0.3.7 (kullanıcı): bölümler solda, içerik sağda
            from .sidepanel import side_tabs
            self.side = side_tabs([(cid, cname, CAT_ICONS.get(cid, "gears")) for cid, cname, _ in self.cats],
                                  self.show_cat)
            self.cat_btns.update(self.side.btns)
        self.tab_btns = self.cat_btns
        if self.cats and mode != "custom":              # hızlı ön ayarlar (yalnız Temel sekmesinde görünür)
            pr = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(6))
            pr.add_widget(Label(text="Ön ayar:", color=GOLD, bold=True, font_size=sp(14), size_hint_x=None,
                                width=dp(80)))
            for pid, pname, _vals in PRESETS:
                b = IconButton("", pname, kind="wood")
                b.bind(on_release=lambda btn, p_=pid: self.apply_preset(p_))
                pr.add_widget(b)
                self.preset_btns[pid] = b
            self.preset_row = pr
        else:
            self.preset_row = None
        self.cat_help = Label(text="", markup=True, font_size=sp(13), color=MUTED, size_hint_y=None, height=dp(34),
                              halign="left", valign="middle")
        self.cat_help.bind(size=lambda l, s_: setattr(l, "text_size", (s_[0], None)),
                           texture_size=lambda l, ts: setattr(l, "height", max(dp(30), ts[1] + dp(6))))
        self.head.append(self.cat_help)
        nl = Label(text=note or "Modun kendi kuralları korunur (ör. Acımasız'da ölüm kalıcıdır). Başlangıç sikkesiyle "
                                "Market'ten alışveriş yapabilirsin.",
                   font_size=sp(13), color=MUTED, size_hint_y=None, height=dp(38), halign="center")
        nl.bind(size=lambda l, s_: setattr(l, "text_size", (s_[0], None)),
                texture_size=lambda l, ts: setattr(l, "height", max(dp(30), ts[1] + dp(6))))
        self.tail.append(nl)
        self.sv_holder = BoxLayout()
        body = BoxLayout(spacing=dp(10))
        if self.side is not None:
            body.add_widget(self.side)
        body.add_widget(self.sv_holder)
        self.root_box.add_widget(body)
        row = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(10))
        rs = IconButton("back", "Varsayılan", kind="wood")
        rs.bind(on_release=lambda *a: self._reset())
        ok = IconButton("play", "Tamam", kind="green")
        ok.bind(on_release=lambda *a: self._ok())
        row.add_widget(rs)
        row.add_widget(ok)
        self.root_box.add_widget(row)
        self.btn_ok = ok
        self.msg_lbl = self.cat_help
        if self.cats:
            self.show_cat(self.cats[0][0])
        else:
            self.cat = "all"
            self._fill(self.keys)

    # ------------------------------------------------------------------ içerik
    def _fill(self, keys):
        self.sv_holder.clear_widgets()
        sv = ScrollView(do_scroll_x=False, bar_width=dp(4))       # her içerik değişiminde yeni ScrollView
        if keys == "mods":
            from .v1043_mods import mod_rows, store_of
            self.rows = mod_rows(self.values, store_of(), set(self.keys))
        else:
            self.rows = option_rows(self.values, keys)
        self.all_btns.update(self.rows.btns)
        box = GridLayout(cols=1, spacing=dp(6), size_hint_y=None, padding=(0, 0, dp(10), 0))  # mod, seed, ön ayar ve açıklama da kayar
        box.bind(minimum_height=box.setter("height"))
        head = list(self.head)
        if self.preset_row is not None:
            if self.preset_row.parent is not None:
                self.preset_row.parent.remove_widget(self.preset_row)
            if getattr(self, "cat", None) == "basic":
                head.insert(len(head) - 1, self.preset_row)
        for w in head:
            if w.parent is not None:
                w.parent.remove_widget(w)
            box.add_widget(w)
        box.add_widget(self.rows)
        for w in self.tail:
            if w.parent is not None:
                w.parent.remove_widget(w)
            box.add_widget(w)
        sv.add_widget(box)
        self.sv_holder.add_widget(sv)
        self.scroll = sv

    def show_cat(self, cid):
        self.cat = cid
        for c, b in self.cat_btns.items():
            b.restyle("green" if c == cid else "wood")
        for p_, b in self.preset_btns.items():
            b.restyle("green" if p_ == self.preset else "wood")
        self.cat_help.text = CAT_HELP.get(cid, "")
        self._fill("mods" if cid == "mods" else options_for_mode(self.mode, cid) if cid != "all" else list(self.keys))

    def show(self, key):                                # eski adla çağıranlar için
        self.show_cat(key if key in self.cat_btns or key == "all" else (self.cats[0][0] if self.cats else "all"))

    @property
    def tab(self):
        return getattr(self, "cat", None)

    def _seed_refresh(self):
        st = self.seed_tools
        if st is None:
            return
        t_ = st.seed_in.text.strip()
        self.seed_lbl.text = "Seed: [b]%s[/b]" % (t_[:24] if t_ else "rastgele")

    # ------------------------------------------------------------------ eylemler
    def _ok(self):
        if self.mode == "custom" and self.values.get("base_mode") not in self.base_btns:
            self.cat_help.text = "[color=ff9a88]Özelleştirilmiş dünya için önce 6 moddan birini seç.[/color]"
            return
        self.dismiss()
        self.on_done()

    def _selected_modes(self):
        b = self.values.get("base_mode")
        out = [b] if b in MODES and b != "custom" else []
        out += [m for m in (self.values.get("extra_modes") or []) if m in MODES and m != "custom" and m not in out]
        return out

    def pick_base(self, m):
        """Modlar çoklu seçilir (en az biri). İlk seçilen dünyanın modu, diğerleri kurallara eklenir."""
        sel = self._selected_modes()
        if m in sel:
            if len(sel) == 1:
                self.cat_help.text = "[color=ff9a88]En az bir mod seçili kalmalı.[/color]"
                return
            sel.remove(m)
        else:
            sel.append(m)
        self.values["base_mode"] = sel[0]
        self.values["extra_modes"] = sel[1:]
        for k, b in self.base_btns.items():
            b.restyle("green" if k in sel else "wood")
        names = " + ".join(MODES[x]["name"] for x in sel)
        self.cat_help.text = "Kurallar [b]%s[/b] modundan gelir; aşağıdaki ayarlar dünyanın üretimini belirler." % names

    def apply_preset(self, pid):
        from game.modes import PRESETS
        vals = next(v for p_, _n, v in PRESETS if p_ == pid)
        allowed = set(options_for_mode(self.mode)) if self.mode else set(self.keys)
        for k, v in vals.items():
            if k in allowed:
                self.values[k] = v
        self.preset = pid
        self.show_cat(getattr(self, "cat", self.cats[0][0] if self.cats else "all"))

    def _reset(self):
        for k in self.keys:
            d = CUSTOM_DEFAULTS[k]
            self.values[k] = list(d) if k in MULTI_KEYS else d
        self.values["mods_on"], self.values["mods_prev"] = [], {}
        self.preset = None
        self.show_cat(getattr(self, "cat", self.cats[0][0] if self.cats else "all"))


class WorldEditPanel(WoodModal):
    """Kayıtlı dünya düzenleme (v1.0.0 kullanıcı kuralları):
    - Mod satırı: Sonsuz, Barışçıl, Kıyamet, Yaratıcı (Özelleştirilmiş ve Acımasız yok).
    - Acımasız'a geçiş ayrı düğme + onay: dünyanın Acımasız KOPYASI oluşur.
    - Acımasız dünya: yalnız ad değişir, seed görünür; başka moda geçiş kopya oluşturur.
    - Kıyamet dünyası: yalnız Geceler; başka moda geçiş kopya oluşturur.
    - Özelleştirilmiş dünya (üretim) ayarları burada hiç görünmez."""

    def __init__(self, app, world, on_done, **kw):
        from game.modes import EDIT_MODES, edit_keys_for_world
        super().__init__(**kw)
        self.app = app
        self.world = world
        self.on_done = on_done
        self.orig_mode = world.get("mode", "infinite")
        self.values = dict(CUSTOM_DEFAULTS)
        self.values.update(world.get("options") or {})
        old_dis = (world.get("options") or {}).get("diseases", "mild")
        self.values["diseases"] = "none" if old_dis == "off" else old_dis     # eski "Kapalı" burada Kapalı görünür
        self._dis43 = (self.values["diseases"], old_dis)
        from game.modes import season_now               # hemen uygulananlar: bugünkü değerle başlar
        self.values.update(start_coins=0, start_time=None, start_season=season_now(world))
        self.values["mods_on"] = list(world.get("mods") or [])          # 1.0.0.4.3
        self.first = dict(self.values)
        from .sidepanel import title_row, side_tabs
        self.title_row = title_row("Dünyayı Düzenle", self.dismiss)   # v1.0.0.3.7: Kapat sağ üstte
        self.root_box.add_widget(self.title_row)
        body = BoxLayout(spacing=dp(10))                 # v1.0.0.3.7 (kullanıcı): mod düğmeleri solda, içerik sağda
        right = BoxLayout(orientation="vertical", spacing=dp(6))
        top = BoxLayout(size_hint_y=None, height=dp(64), spacing=dp(10))     # 1.0.0.4.3: ayarlara yer açıldı
        cover = Widget(size_hint_x=None, width=dp(104) if world.get("cover") else 0)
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
        col = BoxLayout(orientation="vertical", spacing=dp(2))
        nrow = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(8))
        nl = Label(text="Dünyanın adı", color=GOLD, bold=True, font_size=sp(15), size_hint_x=0.3, halign="left",
                   valign="middle")
        nl.bind(size=lambda l, s_: setattr(l, "text_size", s_))
        nrow.add_widget(nl)
        self.name_in = TextInput(text=world["name"], multiline=False, font_size=sp(17),
                                 padding=(dp(12), dp(9)), background_normal=ui_path("ui_input"),
                                 background_active=ui_path("ui_input"), border=(12, 12, 12, 12),
                                 foreground_color=(0.96, 0.91, 0.8, 1), cursor_color=(1, 0.85, 0.4, 1))
        nrow.add_widget(self.name_in)
        col.add_widget(nrow)
        self.seed_lbl = Label(text="Seed: [b]%s[/b]  ·  Mod: %s" % (world.get("seed"),
                                                                   MODES.get(self.orig_mode, {}).get(
                                                                       "name", "?").replace(" Hayatta Kalma", "")),
                              markup=True, color=CREAM, font_size=sp(13), size_hint_y=None, height=dp(20),
                              halign="left", shorten=True)
        self.seed_lbl.bind(size=lambda l, s_: setattr(l, "text_size", s_))
        col.add_widget(self.seed_lbl)
        top.add_widget(col)
        right.add_widget(top)
        self.mode = self.orig_mode
        MODE_IC = {"infinite": "globe", "normal": "heart", "easy": "mode2_easy", "colony": "mode2_colony", "kingdom": "mode2_kingdom",
                   "living": "mode2_living", "farm": "mode2_farm", "sefer": "compass", "peaceful": "dove", "apocalypse": "skull", "creative": "sparkle",
                   "brutal": "skull"}
        side = side_tabs([(m, MODES[m]["name"].replace(" Hayatta Kalma", ""), MODE_IC.get(m, "globe"))
                          for m in EDIT_MODES], self._pick_mode)
        side.add_widget(Label(text="Mod", color=GOLD, bold=True, font_size=sp(15), size_hint_y=None, height=dp(24)),
                        index=len(side.children))
        self.mode_btns = side.btns
        for m, b in self.mode_btns.items():
            b.restyle("green" if m == self.mode else "wood")
        self.KEYS = edit_keys_for_world(self.orig_mode)
        self.cheat_row = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(6))
        self.cat_row = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(5))
        right.add_widget(self.cheat_row)
        right.add_widget(self.cat_row)
        self.sv = ScrollView(do_scroll_x=False, bar_width=dp(4))
        self._fill_keys()
        right.add_widget(self.sv)
        body.add_widget(side)
        body.add_widget(right)
        self.root_box.add_widget(body)
        self.msg = Label(text="", color=CREAM, font_size=sp(13), size_hint_y=None, height=dp(22), markup=True)
        self.root_box.add_widget(self.msg)
        row = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(10))
        cancel = IconButton("back", "Vazgeç", kind="wood")
        cancel.bind(on_release=lambda *a: self.dismiss())
        row.add_widget(cancel)
        self.btn_brutal = None
        if self.orig_mode != "brutal":
            self.btn_brutal = IconButton("skull", "Acımasız Kopya Oluştur", kind="red")
            self.btn_brutal.bind(on_release=lambda *a: self._brutal_copy())
            row.add_widget(self.btn_brutal)
        self._brutal_armed = False
        bk = IconButton("reload", "Yedekler", kind="wood")            # v1.0.0.3.5: yedekten geri yükleme
        bk.bind(on_release=lambda *a: self._backups())
        row.add_widget(bk)
        save = IconButton("save", "Kaydet", kind="green")
        save.bind(on_release=lambda *a: self._save())
        row.add_widget(save)
        self.btn_save = save
        self.root_box.add_widget(row)

    def _backups(self):
        from ui.records import BackupPanel

        def done():
            self.dismiss()
            if self.on_done:
                self.on_done()
        BackupPanel(self.app, self.world, done).open()

    def cheats(self):
        return self.values.get("cheats_on") in ("on", True)

    def _set_cheats(self, on):
        self.values["cheats_on"] = "on" if on else "off"
        self.msg.text = "" if on else "Ayarları değiştirmek için önce hileleri aç."
        self._fill_keys()

    def _set_cat(self, cid):
        self.cat = cid
        self._fill_keys()

    def _fill_keys(self):
        """1.0.0.4.3: üstte Hileler düğmesi, altında Oynanış Ayarları'nın sekmeleri; hileler kapalıyken ayarlar
        görünür ama soluktur ve dokunulmaz."""
        from game.modes import edit_cats_for_world, mode_change_policy
        self.sv.clear_widgets()
        self.cheat_row.clear_widgets()
        self.cat_row.clear_widgets()
        self.cat_btns, self.cheat_btns = {}, {}
        for r, h in ((self.cheat_row, 36), (self.cat_row, 36)):
            r.height = dp(h) if self.KEYS else 0
        if self.KEYS:
            on = self.cheats()
            lb = Label(text="Hileler", color=GOLD, bold=True, font_size=sp(15), size_hint_x=0.3, halign="left",
                       valign="middle")
            lb.bind(size=lambda l, s_: setattr(l, "text_size", s_))
            self.cheat_row.add_widget(lb)
            for v, nm in ((True, "Açık"), (False, "Kapalı")):
                b = IconButton("", nm, kind="green" if v == on else "wood")
                b.bind(on_release=lambda btn, vv=v: self._set_cheats(vv))
                self.cheat_row.add_widget(b)
                self.cheat_btns[v] = b
            kind = mode_change_policy(self.orig_mode, self.mode)[0]
            cats = edit_cats_for_world(self.orig_mode if kind == "copy" else self.mode) + [("mods", "Modlar", ())]
            if getattr(self, "cat", None) not in [c[0] for c in cats]:
                self.cat = cats[0][0]
            for cid, nm, keys in cats:
                b = IconButton("", nm, kind="green" if cid == self.cat else "wood")
                b.bind(on_release=lambda btn, c=cid: self._set_cat(c))
                self.cat_row.add_widget(b)
                self.cat_btns[cid] = b
            keys = next(c[2] for c in cats if c[0] == self.cat)
            from game.modes import NOW_NAMES
            if self.cat == "mods":
                from .v1043_mods import mod_rows, store_of
                rows = mod_rows(self.values, store_of(self.app), set(self.KEYS))
            else:
                rows = option_rows(self.values, keys, names=NOW_NAMES)
            rows.disabled = not on
            rows.opacity = 1.0 if on else 0.45
            self.rows = rows
            self.sv.add_widget(rows)
            self.sv.scroll_y = 1
        else:
            note = ("Acımasız dünyada yalnız ad değiştirilebilir." if self.orig_mode == "brutal"
                    else "Bu dünyada değiştirilebilecek ayar yok.")
            lb = Label(text=note, color=CREAM, font_size=sp(15), size_hint_y=None, height=dp(40))
            self.sv.add_widget(lb)

    def _pick_mode(self, m):
        from game.modes import mode_change_policy, edit_keys_for_world
        kind, why = mode_change_policy(self.orig_mode, m)
        if kind == "deny":
            self.msg.text = "[color=ff9a88]%s[/color]" % why
            return
        self.mode = m
        for k, b in self.mode_btns.items():
            b.restyle("green" if k == m else "wood")
        self.KEYS = edit_keys_for_world(self.orig_mode if kind == "copy" else m)
        self._fill_keys()
        self.msg.text = ("[color=ffd27a]%s[/color]" % why) if why else ""

    def _brutal_copy(self):
        if not self._brutal_armed:                       # onay: ikinci dokunuş
            self._brutal_armed = True
            self.btn_brutal.text = "Onayla: Acımasız Kopya"
            self.msg.text = "[color=ffd27a]Dünyanın Acımasız bir kopyası oluşturulacak (kalıcı ölüm). Bu dünya " \
                            "olduğu gibi kalır. Onaylamak için tekrar dokun.[/color]"
            return
        nid = self.app.store.copy_world(self.world["id"], "brutal")
        self.dismiss()
        self.on_done()
        return nid

    def _save(self):
        from game.modes import mode_change_policy
        name = self.name_in.text.strip()
        if not name:
            self.msg.text = "Ad boş olamaz."
            return
        kind, _ = mode_change_policy(self.orig_mode, self.mode)
        from game.modes import NOW_KEYS
        opts = {k: self.values[k] for k in self.KEYS if k not in NOW_KEYS}
        if opts.get("diseases") == self._dis43[0]:               # dokunulmadıysa eski kaydın ayarı aynen kalır
            opts["diseases"] = self._dis43[1]
        now = {k: self.values[k] for k in NOW_KEYS if k in self.KEYS and self.values[k] != self.first[k]}
        if self.KEYS:
            opts["cheats_on"] = self.values.get("cheats_on", "off")
            opts["mods_prev"] = self.values.get("mods_prev") or {}
        same = sorted(self.values["mods_on"]) == sorted(self.first["mods_on"])
        mk = {} if same else {"mods": self.values["mods_on"], "mod_store": getattr(self.app, "mod_store", None)}
        if kind == "copy":                               # eski dünya kayıtlı kalır, yeni modda kopya açılır
            self.app.store.update(self.world["id"], name=name, options=opts, now=now, **mk)
            self.app.store.copy_world(self.world["id"], self.mode)
        else:
            self.app.store.update(self.world["id"], name=name, options=opts, mode=self.mode, now=now, **mk)
        self.dismiss()
        self.on_done()


class MarketPanel(SidePanel):
    """Sikke marketi. game verilirse oyundaki envanter, wid verilirse kayıt dosyası kullanılır.
    v1.0.0.3.4: solda kategoriler, sağda ürünler; sağ üstte arama ve küçük Kapat."""
    TITLE = "Market"
    TABS = tuple((c, c, {"Tümü": "list", "Aletler": "pickaxe", "Yiyecek": "food", "Tohum": "seeds",
                         "Malzeme": "cube", "Keşif": "compass", "Görünüm": "person"}.get(c, "store")) for c in M.CATS)

    def __init__(self, app, game=None, wid=None, **kw):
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
        super().__init__(**kw)
        self.coin_lbl = Label(markup=True, font_size=sp(17), color=GOLD, bold=True, halign="right",
                              valign="middle", size_hint=(None, 1), width=dp(170))
        self.coin_lbl.bind(size=lambda l, s_: setattr(l, "text_size", s_))
        self.head.add_widget(self.coin_lbl, index=2)
        self.msg = Label(text="Sikkeyi köylerde ticaret yaparak ve görev tamamlayarak kazanırsın.",
                         color=CREAM, font_size=sp(13), size_hint_y=None, height=dp(24))
        self.sub.parent.add_widget(self.msg)
        self.cat = "Tümü"
        self.show("Tümü")

    @property
    def tabs(self):                          # eski adla uyumluluk (testler)
        return self.tab_btns

    def _set(self, c):
        self.show(c)

    def show(self, key):
        self.cat = key
        super().show(key)
        self.coin_lbl.text = "%d Sikke" % self.wallet.coins()

    def refresh(self):
        self.coin_lbl.text = "%d Sikke" % self.wallet.coins()
        super().refresh()

    @property
    def grid(self):                          # eski adla uyumluluk
        return self.body

    def build_tab(self, cat, add):
        sprites = self.app.sprites
        items = []
        if cat in ("Tümü", "Görünüm"):
            for key, name, price in M.COSMETICS:
                items.append(("cos", key, name, 1, price, "person"))
        if cat != "Görünüm":
            for it, n, price, c in M.catalog():
                if cat in ("Tümü", c):
                    items.append(("item", it, ITEMS[it]["name"], n, price, None))
        for kind, key, name, n, price, icon in items:
            card = BoxLayout(size_hint_y=None, height=dp(64), spacing=dp(8), padding=(dp(8), dp(6)))
            card.search_text = name
            panel_bg(card, "ui_panel_dark")
            tex = sprites.icon(key) if kind == "item" else None
            from ui.journal import icon_w                     # v1.0.0.3.7: simge satırda ortalı, kaymaz
            ic = icon_w(icon or "", dp(38), tex=tex)
            card.add_widget(ic)
            owned = kind == "cos" and key in self.wallet.cosmetics
            desc = (ITEMS.get(key, {}).get("desc", "") if kind == "item" else "Karakter görünümü")
            lb = Label(text=("[b]%s[/b]%s  [color=f0c860]%d Sikke[/color]\n[size=%d]%s[/size]" % (
                name, (" x%d" % n) if n > 1 else "", price, int(sp(12)), desc)) if not owned else
                "[b]%s[/b]  [color=8fe08f]Açık[/color]" % name,
                markup=True, color=CREAM, font_size=sp(15), halign="left", valign="middle", shorten=True,
                shorten_from="right")
            lb.bind(size=lambda l, s_: setattr(l, "text_size", s_))
            card.add_widget(lb)
            b = IconButton("", "Al", kind="green" if not owned and self.wallet.coins() >= price else "wood",
                           size_hint_x=None, width=dp(78))
            b.disabled = owned
            b.bind(on_release=lambda btn, k=kind, kk=key, nm=name, nn=n, pp=price: self._buy(k, kk, nm, nn, pp))
            card.add_widget(b)
            add(card)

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
