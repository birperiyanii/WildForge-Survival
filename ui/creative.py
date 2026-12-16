"""v0.6.0 Yaratıcı Mod arayüzü: yaratıcı envanter (kategoriler, arama, önizleme), düzenleme araçları,
zaman ve hava kontrolü, canlı/NPC yönetimi, uçuş ve geri al / yinele. Bütün düğmeler tek dokunuşla çalışır."""

from kivy.graphics import Color, Rectangle
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget
from kivy.uix.behaviors import ButtonBehavior

from game import creative as CR
from game.config import TILE
from game.items import ITEMS
from game.npcs import PROFS
from .hud import flat_button, TEXT_LIGHT
from .panels import BasePanel, title_label
from .sprites import MAP_COLORS

TABS = (("inv", "Envanter"), ("tools", "Araçlar"), ("time", "Zaman ve Hava"), ("life", "Canlılar ve NPC"),
        ("gen", "Uçuş ve Geçmiş"))


def _lbl(text, fs=14, h=None, **kw):
    l = Label(text=text, markup=True, font_size=sp(fs), color=TEXT_LIGHT, halign="left", valign="middle", **kw)
    if h is not None:
        l.size_hint_y = None
        l.height = h
    l.bind(size=lambda w, s: setattr(w, "text_size", s))
    return l


def entry_texture(sprites, kind, icon):
    """Yaratıcı envanter girdisinin görseli (eşya ikonu, canlı karesi, NPC, nesne)."""
    t = sprites.tex
    if kind == "item":
        return sprites.icon(icon)
    if kind == "creature":
        return t.get("%s_0" % icon) or t.get(icon)
    if kind == "npc":
        return t.get("npc_%s_down_0" % icon) or t.get("player_down_0")
    if kind == "obj":
        return t.get(icon) or t.get(icon + "_berries") or t.get("rock")
    return None


class EntryTile(ButtonBehavior, BoxLayout):
    """Simge + ad; seçilince altın çerçeve."""

    def __init__(self, sprites, entry, **kw):
        super().__init__(orientation="vertical", size_hint=(None, None), size=(dp(84), dp(92)), padding=dp(4), **kw)
        self.entry = entry
        key, name, kind, icon = entry
        with self.canvas.before:
            self._c = Color(0.22, 0.14, 0.08, 0.85)
            self._bg = Rectangle()
        self.bind(pos=self._upd, size=self._upd)
        if kind == "tile":
            sw = Widget(size_hint=(1, None), height=dp(52))
            col = MAP_COLORS.get(icon, (128, 128, 128))
            with sw.canvas:
                Color(col[0] / 255.0, col[1] / 255.0, col[2] / 255.0, 1)
                r = Rectangle()
            sw.bind(pos=lambda w, v: setattr(r, "pos", (w.center_x - dp(22), w.y + dp(4))),
                    size=lambda w, v: setattr(r, "size", (dp(44), dp(44))))
            self.add_widget(sw)
        else:
            tex = entry_texture(sprites, kind, icon)
            im = Image(texture=tex, size_hint=(1, None), height=dp(52), allow_stretch=True, keep_ratio=True)
            if tex is not None:
                tex.mag_filter = "nearest"
            self.add_widget(im)
        self.add_widget(Label(text=name, font_size=sp(11), color=TEXT_LIGHT, halign="center", valign="top",
                              shorten=True, text_size=(dp(78), dp(30)), size_hint_y=None, height=dp(30)))

    def set_selected(self, on):
        self._c.rgba = (0.75, 0.55, 0.15, 0.95) if on else (0.22, 0.14, 0.08, 0.85)

    def _upd(self, *a):
        self._bg.pos, self._bg.size = self.pos, self.size


class CreativePanel(BasePanel):
    def __init__(self, screen, tab="inv", **kw):
        kw.setdefault("size_hint", (0.95, 0.95))
        super().__init__(screen, **kw)
        self.root_box.padding = (dp(16), dp(10))
        self.root_box.spacing = dp(6)
        self.root_box.add_widget(title_label("Yaratıcı Mod"))
        self.tab_row = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(4))
        self.tab_btns = {}
        for tid, nm in TABS:
            b = flat_button(nm, style="wood", font_size=sp(13))
            b.bind(on_release=lambda btn, t=tid: self.show(t))
            self.tab_row.add_widget(b)
            self.tab_btns[tid] = b
        self.root_box.add_widget(self.tab_row)
        self.body = BoxLayout(spacing=dp(8))
        self.root_box.add_widget(self.body)
        self.msg = _lbl("", 13, dp(22))
        self.root_box.add_widget(self.msg)
        self.root_box.add_widget(self.close_row())
        self.cat = "blocks"
        self.query = ""
        self.sel = None
        self.show(tab)

    # ------------------------------------------------------------ ortak
    def _say(self):
        g = self.game
        if g.messages:
            self.msg.text = g.messages[-1][0]

    def show(self, tab):
        self.tab = tab
        for t, b in self.tab_btns.items():
            name = "ui_btn" if t == tab else "ui_btn_wood"
            from .sprites import ui_path
            b.background_normal = ui_path(name)
        self.body.clear_widgets()
        getattr(self, "_tab_" + tab)()

    def _grid_sv(self, cols, widgets, row_h=dp(46)):
        sv = ScrollView(bar_width=dp(4))
        gl = GridLayout(cols=cols, size_hint_y=None, spacing=dp(5), padding=dp(2))
        gl.bind(minimum_height=gl.setter("height"))
        for w in widgets:
            if w.size_hint_y is not None:
                w.size_hint_y = None
                w.height = row_h
            gl.add_widget(w)
        sv.add_widget(gl)
        return sv

    def _btn(self, text, fn, style="wood", fs=13, **kw):
        b = flat_button(text, style=style, font_size=sp(fs), **kw)
        b.bind(on_release=lambda *a: (fn(), self._say()))
        return b

    # ------------------------------------------------------------ envanter
    def _tab_inv(self):
        left = BoxLayout(orientation="vertical", size_hint_x=0.24, spacing=dp(4))
        self.search = TextInput(text=self.query, hint_text="Ara...", multiline=False, size_hint_y=None,
                                height=dp(40), font_size=sp(15))
        self.search.bind(text=self._on_search)
        left.add_widget(self.search)
        cats = []
        self.cat_btns = {}
        for cid, nm in CR.CATEGORIES:
            b = flat_button(nm, style="green" if cid == self.cat and not self.query else "wood", font_size=sp(12))
            b.bind(on_release=lambda btn, c=cid: self._pick_cat(c))
            cats.append(b)
            self.cat_btns[cid] = b
        left.add_widget(self._grid_sv(1, cats, dp(38)))
        self.body.add_widget(left)
        self.grid_holder = BoxLayout(size_hint_x=0.52)
        self.body.add_widget(self.grid_holder)
        self.preview = BoxLayout(orientation="vertical", size_hint_x=0.24, spacing=dp(4))
        self.body.add_widget(self.preview)
        self._fill_grid()

    def _on_search(self, ti, text):
        self.query = text
        self._fill_grid()

    def _pick_cat(self, c):
        self.cat = c
        self.query = ""
        if hasattr(self, "search"):
            self.search.text = ""
        for cid, b in self.cat_btns.items():
            from .sprites import ui_path
            b.background_normal = ui_path("ui_btn" if cid == c else "ui_btn_wood")
        self._fill_grid()

    def _fill_grid(self):
        self.grid_holder.clear_widgets()
        ents = CR.entries(self.cat, self.query)
        sp_ = self.screen.app.sprites
        self.tiles = []
        sv = ScrollView(bar_width=dp(4))
        gl = GridLayout(cols=max(2, int((self.grid_holder.width - dp(12)) // dp(89)) or 4), size_hint_y=None,
                        spacing=dp(5), padding=dp(2))
        gl.bind(minimum_height=gl.setter("height"))
        sv.bind(width=lambda w, v: setattr(gl, "cols", max(2, int((v - dp(12)) // dp(89)))))   # sığan sütun sayısı
        for e in ents[:240]:
            t = EntryTile(sp_, e)
            t.bind(on_release=self._select)
            gl.add_widget(t)
            self.tiles.append(t)
        if not ents:
            gl.add_widget(_lbl("Sonuç yok.", 14, dp(40)))
        sv.add_widget(gl)
        self.grid_holder.add_widget(sv)
        self.sel = None
        self._fill_preview()

    def _select(self, tile):
        for t in self.tiles:
            t.set_selected(t is tile)
        self.sel = tile.entry
        self._fill_preview()

    def _fill_preview(self):
        p = self.preview
        p.clear_widgets()
        if self.sel is None:
            p.add_widget(_lbl("Bir girdi seç: önizleme burada görünür.\n\nEşyalar envantere (önce hızlı erişime) "
                              "eklenir; canlı, NPC, doğa nesnesi ve hazır yapılar dokunduğun yere yerleştirilir.", 13))
            return
        key, name, kind, icon = self.sel
        p.add_widget(EntryTile(self.screen.app.sprites, self.sel))
        desc = ""
        if kind == "item":
            desc = ITEMS[icon].get("desc", "")
        elif kind == "npc":
            desc = "Köy yapay zekâsını kullanır: en yakın köye kayıtlı olur, evi yerleştirdiğin yerdir."
        elif kind == "creature":
            desc = "Yerleştirdiğin canlı doğal davranışıyla yaşar."
        elif kind == "tile":
            desc = "Zemin bloğu: Alan Doldur aracıyla seçili yarıçapta uygulanır."
        p.add_widget(_lbl("[b]%s[/b]\n%s" % (name, desc), 12))
        g = self.game
        if kind == "item":
            p.add_widget(self._btn("1 Adet Al", lambda: g.creative_take(key, 1), style="green"))
            p.add_widget(self._btn("Yığın Al", lambda: g.creative_take(key), style="green"))
        else:
            p.add_widget(self._btn("Yerleştir", lambda: (g.creative_take(key), self.dismiss()), style="green"))

    # ------------------------------------------------------------ araçlar
    def _tab_tools(self):
        g = self.game
        st = g._cr()
        col = BoxLayout(orientation="vertical", spacing=dp(6))
        tools = []
        for tid, nm, ic, area in CR.TOOLS:
            b = flat_button(nm, style="green" if st["tool"] == tid else "wood", font_size=sp(13))
            b.bind(on_release=lambda btn, t=tid: self._use_tool(t))
            tools.append(b)
        tsv = self._grid_sv(5, tools, dp(40))
        tsv.size_hint_y = 1.25
        col.add_widget(tsv)
        r = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(6))
        r.add_widget(_lbl("Alan yarıçapı: [b]%d[/b] (%d×%d)" % (st["radius"], st["radius"] * 2 + 1,
                                                                st["radius"] * 2 + 1), 14))
        r.add_widget(self._btn("−", lambda: (g.creative_set_tool(st["tool"], radius=st["radius"] - 1),
                                             self.show("tools")), size_hint_x=0.2))
        r.add_widget(self._btn("+", lambda: (g.creative_set_tool(st["tool"], radius=st["radius"] + 1),
                                             self.show("tools")), size_hint_x=0.2))
        col.add_widget(r)
        opts = BoxLayout(spacing=dp(6), size_hint_y=0.75)
        for title, items, keyname in (("Boya / doldur zemini", CR.PAINT_TILES, "paint"),
                                      ("Biyom", CR.PAINT_BIOMES, "biome"),
                                      ("Bitki", tuple((k, k.replace("_", " ").title()) for k in CR.NATURE_KINDS[:14]),
                                       "plant")):
            box = BoxLayout(orientation="vertical", spacing=dp(3))
            box.add_widget(_lbl("[b]%s[/b]" % title, 13, dp(22)))
            bs = []
            for v, nm in items:
                b = flat_button(nm, style="green" if st[keyname] == v else "wood", font_size=sp(12))
                b.bind(on_release=lambda btn, k=keyname, val=v: (g.creative_set_tool(st["tool"], **{k: val}),
                                                                 self.show("tools")))
                bs.append(b)
            box.add_widget(self._grid_sv(2, bs, dp(36)))
            opts.add_widget(box)
        col.add_widget(opts)
        self.body.add_widget(col)

    def _use_tool(self, t):
        g = self.game
        g.creative_set_tool(t)
        g._cr()["clip"] = None
        if t != "place":
            g._cr()["pick"] = None
        self.dismiss()

    # ------------------------------------------------------------ zaman ve hava
    def _tab_time(self):
        g = self.game
        col = BoxLayout(orientation="vertical", spacing=dp(6))
        col.add_widget(_lbl("[b]Zaman[/b]  (şimdi: %02d:%02d%s)" % (int(g.time * 24), int(g.time * 1440) % 60,
                                                                  ", durdurulmuş" if getattr(g, "time_frozen", False)
                                                                  else ""), 14, dp(26)))
        tb = [self._btn(nm, lambda k=k: (g.creative_set_time(k), self.show("time")))
              for k, nm in (("morning", "Sabah"), ("noon", "Öğlen"), ("evening", "Akşam"), ("night", "Gece"),
                            ("freeze", "Zamanı Durdur"), ("normal", "Normal Akış"))]
        col.add_widget(self._grid_sv(3, tb, dp(46)))
        cur = getattr(g, "weather_override", None)
        col.add_widget(_lbl("[b]Hava[/b]  (seçili: %s)" % dict(CR.WEATHER_PRESETS).get(cur, "?"), 14, dp(26)))
        wb = []
        for wid, nm in CR.WEATHER_PRESETS:
            b = flat_button(nm, style="green" if cur == wid else "wood", font_size=sp(13))
            b.bind(on_release=lambda btn, w=wid: (g.creative_set_weather(w), self.show("time")))
            wb.append(b)
        col.add_widget(self._grid_sv(4, wb, dp(46)))
        self.body.add_widget(col)

    # ------------------------------------------------------------ canlılar ve NPC'ler
    def _nearby(self):
        g = self.game
        p = g.player
        r2 = (14 * TILE) ** 2
        an = [a for a in g.animals.animals if (a.x - p.x) ** 2 + (a.y - p.y) ** 2 < r2]
        npcs = [n for n in g.npcs.values() if (n.x - p.x) ** 2 + (n.y - p.y) ** 2 < r2]
        an.sort(key=lambda a: (a.x - p.x) ** 2 + (a.y - p.y) ** 2)
        npcs.sort(key=lambda a: (a.x - p.x) ** 2 + (a.y - p.y) ** 2)
        return an[:20], npcs[:12]

    def _tab_life(self):
        g = self.game
        p = g.player
        an, npcs = self._nearby()
        rows = []
        for a in an:
            row = BoxLayout(spacing=dp(4))
            row.add_widget(_lbl("%s%s" % (a.spec.get("name", a.kind), " (evcil)" if a.pet else ""), 13))
            row.add_widget(self._btn("Evcilleştir", lambda a=a: (g.creative_tame(a), self.show("life")),
                                     size_hint_x=0.5))
            row.add_widget(self._btn("Yanıma Getir", lambda a=a: g.creative_move_entity(a, p.x + TILE, p.y),
                                     size_hint_x=0.5))
            row.add_widget(self._btn("Kaldır", lambda a=a: (g.creative_remove_creature(a), self.show("life")),
                                     style="red", size_hint_x=0.4))
            rows.append(row)
        for n in npcs:
            row = BoxLayout(spacing=dp(4))
            pr = PROFS.get(n.d.get("prof"), {})
            row.add_widget(_lbl("%s — %s" % (n.d.get("name", "NPC"), pr.get("name", n.d.get("prof"))), 13))
            row.add_widget(self._btn("Meslek", lambda n=n: self._prof_menu(n), size_hint_x=0.5))
            row.add_widget(self._btn("Yanıma Getir", lambda n=n: g.creative_move_entity(n, p.x + TILE, p.y),
                                     size_hint_x=0.5))
            row.add_widget(self._btn("Kaldır", lambda n=n: (g.creative_remove_npc(n), self.show("life")),
                                     style="red", size_hint_x=0.4))
            rows.append(row)
        col = BoxLayout(orientation="vertical", spacing=dp(4))
        col.add_widget(_lbl("Yakındaki canlılar ve NPC'ler. Yeni canlı ya da NPC eklemek için Envanter > Canlılar / "
                            "Binekler / NPC'ler.", 12, dp(36)))
        if not rows:
            rows.append(_lbl("Yakında canlı ya da NPC yok.", 14))
        col.add_widget(self._grid_sv(1, rows, dp(44)))
        self.body.add_widget(col)

    def _prof_menu(self, npc):
        g = self.game
        self.body.clear_widgets()
        col = BoxLayout(orientation="vertical", spacing=dp(4))
        col.add_widget(_lbl("[b]%s[/b] için yeni meslek seç:" % npc.d.get("name", "NPC"), 14, dp(26)))
        bs = [self._btn(p.get("name", k), lambda k=k: (g.creative_set_profession(npc, k), self.show("life")))
              for k, p in PROFS.items()]
        bs.append(self._btn("Geri", lambda: self.show("life"), style="red"))
        col.add_widget(self._grid_sv(3, bs, dp(46)))
        self.body.add_widget(col)

    # ------------------------------------------------------------ uçuş ve geçmiş
    def _tab_gen(self):
        g = self.game
        st = g._cr()
        col = BoxLayout(orientation="vertical", spacing=dp(8), padding=(dp(40), dp(10)))
        col.add_widget(self._btn("Uçuşu Kapat" if getattr(g, "fly", False) else "Uçuşu Aç (hızlı hareket)",
                                 lambda: (g.creative_toggle_fly(), self.show("gen")),
                                 style="green" if getattr(g, "fly", False) else "wood", size_hint_y=None,
                                 height=dp(50)))
        col.add_widget(_lbl("Uçarken engellerin ve suyun üstünden 2,2 kat hızla geçersin.", 12, dp(24)))
        col.add_widget(_lbl("[b]Geçmiş[/b]: geri alınabilir %d işlem, yinelenebilir %d işlem (en fazla %d)."
                            % (len(st["undo"]), len(st["redo"]), CR.HISTORY_LIMIT), 14, dp(30)))
        r = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(8))
        r.add_widget(self._btn("Geri Al", lambda: (g.creative_undo(), self.show("gen"))))
        r.add_widget(self._btn("Yinele", lambda: (g.creative_redo(), self.show("gen"))))
        col.add_widget(r)
        col.add_widget(Widget())
        self.body.add_widget(col)


class ConfirmBox(BasePanel):
    def __init__(self, screen, text, on_yes, **kw):
        kw.setdefault("size_hint", (0.5, 0.42))
        super().__init__(screen, **kw)
        self.root_box.add_widget(_lbl(text, 15))
        row = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(8))
        y = flat_button("Evet", style="green")
        y.bind(on_release=lambda *a: (self.dismiss(), on_yes()))
        n = flat_button("Vazgeç", style="red")
        n.bind(on_release=lambda *a: self.dismiss())
        row.add_widget(y)
        row.add_widget(n)
        self.root_box.add_widget(row)


class CreativeToolBar(BoxLayout):
    """Araç seçiliyken üstte: araç adı, yarıçap −/+, Geri Al, Yinele, Bitir. Dünyaya dokunmak aracı uygular."""

    def __init__(self, screen, **kw):
        super().__init__(size_hint=(None, None), spacing=dp(4), padding=dp(4), **kw)
        self.screen = screen
        with self.canvas.before:
            Color(0.12, 0.08, 0.05, 0.85)
            self._bg = Rectangle()
        self.bind(pos=lambda *a: setattr(self._bg, "pos", self.pos), size=lambda *a: setattr(self._bg, "size",
                                                                                             self.size))
        self.lbl = _lbl("", 13)
        self.add_widget(self.lbl)
        self.btns = {}
        for k, t, st in (("minus", "−", "wood"), ("plus", "+", "wood"), ("undo", "Geri Al", "wood"),
                         ("redo", "Yinele", "wood"), ("done", "Bitir", "red")):
            b = flat_button(t, style=st, font_size=sp(13), size_hint_x=None, width=dp(44 if len(t) == 1 else 76))
            b.bind(on_release=lambda btn, k=k: self._do(k))
            self.add_widget(b)
            self.btns[k] = b

    def _do(self, k):
        g = self.screen.game
        if g is None:
            return
        st = g._cr()
        if k == "minus":
            g.creative_set_tool(st["tool"], radius=st["radius"] - 1)
        elif k == "plus":
            g.creative_set_tool(st["tool"], radius=st["radius"] + 1)
        elif k == "undo":
            g.creative_undo()
        elif k == "redo":
            g.creative_redo()
        elif k == "done":
            st["tool"] = None
            st["pick"] = None
            st["clip"] = None
        self.refresh()

    def refresh(self):
        g = self.screen.game
        if g is None:
            return
        st = g._cr()
        tool = st["tool"]
        nm = dict((t[0], t[1]) for t in CR.TOOLS).get(tool, "")
        if tool == "place" and st.get("pick"):
            if st.get("_pick_name", (None,))[0] != st["pick"]:
                st["_pick_name"] = (st["pick"], CR.entry_name(st["pick"]))
            nm += ": " + st["_pick_name"][1]
        if tool in ("move", "copy"):
            nm += " (hedef seç)" if st.get("clip") else " (nesne seç)"
        area = CR.TOOL_AREA.get(tool)
        self.lbl.text = "[b]%s[/b]%s  ·  dünyaya dokun ya da Vur" % (nm, ("  r=%d" % st["radius"]) if area else "")
        for k in ("minus", "plus"):
            self.btns[k].disabled = not area

    def place_on(self, W, H, hotbar=None):
        """İnşa çubuğu gibi hızlı erişim çubuğunun yerinde (altta) durur; diğer HUD öğelerini örtmez."""
        if hotbar is not None and hotbar.width > 10:
            w = max(hotbar.width, min(W * 0.6, dp(640)))
            self.size = (min(w, W - dp(8)), max(dp(46), hotbar.height))
            self.pos = (hotbar.center_x - self.width / 2.0, hotbar.y)
            self.x = max(dp(4), min(W - self.width - dp(4), self.x))
        else:
            self.size = (min(W * 0.7, dp(720)), dp(48))
            self.pos = ((W - self.width) / 2.0, dp(6))
