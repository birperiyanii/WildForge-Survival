"""v0.5.1 Keşif Günlüğü (görsel 6-12): simgeli iki sıra sekme; Olaylar (kategori etiketi, arama, sıralama),
Görevler (iki bölme, boş durum), Bölgeler (resimli kartlar), Canlılar (resimli kartlar + süzgeç),
Koleksiyon (kategori süzgeci + ilerleme), Bitkiler/Balıklar/Eserler, Başarımlar (ilerleme çubuğu + durum),
İstatistik."""

from kivy.graphics import Color, Rectangle, Line
from kivy.metrics import dp, sp
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.widget import Widget

from game.biomes import BIOMES
from game.entities import SPECS
from game.items import ITEMS, CATEGORY_ORDER
from .craftui import IconTab, search_input
from .hud import flat_button, panel_bg, TEXT_LIGHT
from .panels import BasePanel
from .sprites import MAP_COLORS, ui_path

GOLD = (1.0, 0.86, 0.45, 1)
SUB = (0.86, 0.8, 0.66, 1)
TABS = (("events", "Olaylar", "scroll"), ("quests", "Görevler", "sword"), ("biomes", "Bölgeler", "globe"),
        ("creatures", "Canlılar", "paw"), ("items", "Koleksiyon", "trophy"), ("plants", "Bitkiler", "leaf"),
        ("fish", "Balıklar", "fish"), ("artifacts", "Eserler", "relic"), ("achievements", "Başarımlar", "trophy"),
        ("stats", "İstatistik", "chart"))
# olay kategorisi: (eşleşme, ad, renk, simge)
EV_CATS = (("Macera başladı", "Başlangıç", (0.85, 0.7, 0.3), "sparkle"),
           ("Nadir", "Nadir Keşif", (0.65, 0.4, 0.9), "sparkle"),
           ("canlı", "Canlı", (0.35, 0.6, 0.95), "paw"),
           ("bölge", "Bölge", (0.4, 0.75, 0.4), "globe"),
           ("Başarım", "Başarım", (0.95, 0.75, 0.25), "trophy"),
           ("güne", "Sistem", (0.4, 0.75, 0.4), "sun"),
           ("Köy", "Köy", (0.85, 0.55, 0.3), "house"),
           ("Görev", "Görev", (0.85, 0.55, 0.3), "sword"),
           ("boss", "Savaş", (0.9, 0.35, 0.3), "skull"))


def ev_cat(text):
    t = text.lower()
    for key, name, col, icon in EV_CATS:
        if key.lower() in t:
            return name, col, icon
    return "Olay", (0.7, 0.62, 0.5), "book"


def chip(text, col, **kw):
    """Renkli çerçeveli küçük etiket."""
    lb = Label(text=text, font_size=sp(13), bold=True, color=(1, 1, 1, 1), size_hint=(None, None),
               height=dp(26), **kw)
    lb.bind(texture_size=lambda l, ts: setattr(l, "width", ts[0] + dp(18)))
    with lb.canvas.before:
        Color(col[0] * 0.45, col[1] * 0.45, col[2] * 0.45, 0.95)
        bg = Rectangle()
        Color(col[0], col[1], col[2], 1)
        ln = Line(width=dp(1.2))
    lb.bind(pos=lambda l, v: (setattr(bg, "pos", l.pos), setattr(ln, "rectangle", (l.x, l.y, l.width, l.height))),
            size=lambda l, v: (setattr(bg, "size", l.size), setattr(ln, "rectangle", (l.x, l.y, l.width, l.height))))
    return lb


def icon_w(src, size=dp(30), tex=None, rgba=(1, 1, 1, 1)):
    w = Widget(size_hint_x=None, width=size + dp(6))
    with w.canvas:
        Color(*rgba)
        r = Rectangle(texture=tex) if tex is not None else Rectangle(source=ui_path("ui_ic_" + src))

    def lay(wd, v, r=r):
        if tex is not None:
            k = min(size / tex.width, size / tex.height)
            r.size = (tex.width * k, tex.height * k)
        else:
            r.size = (size, size)
        r.pos = (wd.center_x - r.size[0] / 2, wd.center_y - r.size[1] / 2)
    w.bind(pos=lay, size=lay)
    return w


class Card(BoxLayout):
    """Resimli kart: çerçeveli resim alanı, ad, alt yazı; keşfedilmediyse siluet + kilit."""

    def __init__(self, tex, name, sub, found, thumb_col=None, gold=False, height=dp(150), **kw):
        super().__init__(orientation="vertical", size_hint_y=None, height=height, padding=dp(6), spacing=dp(2), **kw)
        with self.canvas.before:
            Color(0.16, 0.1, 0.06, 1)
            self._bg = Rectangle()
            Color(*(GOLD[:3] if gold and found else (0.55, 0.42, 0.28)), 1)
            self._ln = Line(width=dp(1.6 if gold and found else 1.1))
        self.bind(pos=self._u, size=self._u)
        pic = Widget()
        with pic.canvas:
            if thumb_col is not None:
                c = thumb_col if found else (40, 30, 24)
                Color(c[0] / 255.0, c[1] / 255.0, c[2] / 255.0, 1)
                bg = Rectangle()
            else:
                Color(0.24, 0.17, 0.1, 1)
                bg = Rectangle()
            if tex is not None:
                Color(1, 1, 1, 1) if found else Color(0.05, 0.03, 0.02, 0.9)
                r = Rectangle(texture=tex)
            else:
                r = None
            if not found:
                Color(0.8, 0.65, 0.45, 0.95)
                lock = Rectangle(source=ui_path("ui_ic_skull" if False else "ui_ic_info"))
            else:
                lock = None

        def lay(w, v):
            bg.pos, bg.size = (w.x + dp(2), w.y + dp(2)), (w.width - dp(4), w.height - dp(4))
            if r is not None:
                k = max(1, int(min((w.width - dp(10)) / tex.width, (w.height - dp(10)) / tex.height)))
                r.size = (tex.width * k, tex.height * k)
                r.pos = (w.center_x - r.size[0] / 2, w.center_y - r.size[1] / 2)
            if lock is not None:
                s = min(dp(26), w.height * 0.4)
                lock.size = (s, s)
                lock.pos = (w.center_x - s / 2, w.center_y - s / 2)
        pic.bind(pos=lay, size=lay)
        self.add_widget(pic)
        self.add_widget(Label(text=name if found else "???", font_size=sp(15), bold=True, size_hint_y=None,
                              height=dp(20), color=TEXT_LIGHT if found else (0.7, 0.66, 0.6, 1), shorten=True,
                              text_size=(None, None)))
        self.add_widget(Label(text=sub if found else "Keşfedilmedi", font_size=sp(12), size_hint_y=None,
                              height=dp(16), color=SUB if found else (0.6, 0.56, 0.5, 1), markup=True))

    def _u(self, *a):
        self._bg.pos, self._bg.size = self.pos, self.size
        self._ln.rectangle = (self.x + dp(1), self.y + dp(1), self.width - dp(2), self.height - dp(2))


class Bar(Widget):
    def __init__(self, frac, col=(0.3, 0.75, 0.95), **kw):
        super().__init__(**kw)
        with self.canvas:
            Color(0.08, 0.05, 0.03, 1)
            self._b = Rectangle()
            Color(*col, 1)
            self._f = Rectangle()
        self.frac = max(0.0, min(1.0, frac))
        self.bind(pos=self._u, size=self._u)

    def _u(self, *a):
        h = min(self.height, dp(10))
        y = self.center_y - h / 2
        self._b.pos, self._b.size = (self.x, y), (self.width, h)
        self._f.pos, self._f.size = (self.x, y), (self.width * self.frac, h)


class Row(BoxLayout):
    def __init__(self, height=dp(52), **kw):
        super().__init__(size_hint_y=None, height=height, spacing=dp(10), padding=(dp(10), dp(4)), **kw)
        with self.canvas.before:
            Color(0.2, 0.13, 0.08, 1)
            self._bg = Rectangle()
            Color(0.5, 0.36, 0.22, 1)
            self._ln = Line(width=dp(1))
        self.bind(pos=self._u, size=self._u)

    def _u(self, *a):
        self._bg.pos, self._bg.size = self.pos, self.size
        self._ln.rectangle = (self.x, self.y, self.width, self.height)


def lbl(text, fs=15, col=TEXT_LIGHT, **kw):
    kw.setdefault("halign", "left")
    kw.setdefault("valign", "middle")
    l_ = Label(text=text, markup=True, font_size=sp(fs), color=col, **kw)
    l_.bind(size=lambda w, s_: setattr(w, "text_size", s_))
    return l_


class Filter(GridLayout):
    """Yatay süzgeç düğmeleri."""

    def __init__(self, opts, cur, on_pick, **kw):
        super().__init__(rows=1, spacing=dp(4), size_hint=(None, None), height=dp(36), **kw)
        self.btns = {}
        w = 0
        for key, name in opts:
            b = flat_button(name, style="green" if key == cur else "wood", font_size=sp(13), size_hint_x=None,
                            width=dp(14 + 8.6 * len(name)))
            w += b.width + dp(4)
            b.bind(on_release=lambda btn, k=key: on_pick(k))
            self.add_widget(b)
            self.btns[key] = b
        self.width = w


class JournalPanel(BasePanel):
    TABS = tuple((k, n) for k, n, _ in TABS)

    def __init__(self, screen, **kw):
        kw.setdefault("size_hint", (0.95, 0.96))
        super().__init__(screen, **kw)
        self.root_box.padding = (dp(16), dp(10))
        self.root_box.spacing = dp(6)
        self.tab = "events"
        self.q = ""
        self.newest = True
        self.filt = "all"
        head = BoxLayout(size_hint_y=None, height=dp(110), spacing=dp(8))
        tb = BoxLayout(orientation="vertical", size_hint_x=None, width=dp(130))
        tb.add_widget(icon_w("book", dp(40)))
        tb.add_widget(Label(text="[b]Keşif\nGünlüğü[/b]", markup=True, font_size=sp(17), color=GOLD,
                            halign="center"))
        head.add_widget(tb)
        grid = GridLayout(cols=5, spacing=dp(4))
        self.btns = {}
        for key, name, icon in TABS:
            t = IconTab(icon, name)
            t.bind(on_release=lambda b, k=key: self._set(k))
            grid.add_widget(t)
            self.btns[key] = t
        head.add_widget(grid)
        self.root_box.add_widget(head)
        self.bar = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(8), padding=(dp(10), dp(4)))
        panel_bg(self.bar, "ui_panel_dark")
        self.root_box.add_widget(self.bar)
        self.summary = Label()                    # eski adla uyumluluk (metin özet çubuğunda)
        self.sv = ScrollView(do_scroll_x=False, bar_width=dp(4))
        self.root_box.add_widget(self.sv)
        row = BoxLayout(size_hint_y=None, height=dp(48))
        row.add_widget(Widget())
        close = flat_button("Kapat", style="red", size_hint_x=None, width=dp(220))
        close.bind(on_release=lambda *a: self.dismiss())
        row.add_widget(close)
        row.add_widget(Widget())
        self.root_box.add_widget(row)
        self._set("events")

    # ------------------------------------------------------------------ çubuk
    def _bar(self, icon, text, frac=None, extra=None):
        self.bar.clear_widgets()
        self.bar.add_widget(icon_w(icon, dp(26)))
        col = BoxLayout(orientation="vertical")
        col.add_widget(lbl(text, 15))
        if frac is not None:
            col.add_widget(Bar(frac, size_hint_y=None, height=dp(10)))
        self.bar.add_widget(col)
        self.summary.text = text
        for w in (extra or ()):
            self.bar.add_widget(w)

    def _search(self):
        s_ = search_input("Ara / süz")
        s_.size_hint_x = None
        s_.width = dp(220)
        s_.text = self.q
        s_.bind(on_text_validate=lambda w: self._q(w.text))
        s_.bind(text=lambda w, t: self._q(t) if len(t) != 1 else None)
        return s_

    def _q(self, t):
        if t != self.q:
            self.q = t
            self._fill(keep_bar=True)

    def _set(self, key):
        self.tab = key
        self.q = ""
        self.filt = "all"
        for k, b in self.btns.items():
            b.set_on(k == key)
        self._fill()

    def _pickf(self, k):
        self.filt = k
        self._fill()

    # ------------------------------------------------------------------ içerik
    def _fill(self, keep_bar=False):
        self.sv.clear_widgets()
        getattr(self, "_t_" + self.tab)(keep_bar)

    def _grid(self, cols):
        g_ = GridLayout(cols=cols, spacing=dp(8), size_hint_y=None, padding=dp(4))
        g_.bind(minimum_height=g_.setter("height"))
        return g_

    def _list(self):
        g_ = GridLayout(cols=1, spacing=dp(5), size_hint_y=None, padding=dp(2))
        g_.bind(minimum_height=g_.setter("height"))
        return g_

    def _t_events(self, keep):
        j = self.game.journal
        evs = list(j["events"])
        if not self.newest:
            pass
        else:
            evs.reverse()
        q = self.q.lower()
        evs = [e for e in evs if not q or q in e[2].lower()]
        if not keep:
            srt = flat_button("Sıralama: %s" % ("En Yeni" if self.newest else "En Eski"), style="wood",
                              font_size=sp(13), size_hint_x=None, width=dp(170))
            srt.bind(on_release=lambda *a: (setattr(self, "newest", not self.newest), self._fill()))
            self._bar("scroll", "%d kayıt listeleniyor" % len(evs), extra=(self._search(), srt))
        else:
            self.summary.text = "%d kayıt listeleniyor" % len(evs)
        box = self._list()
        for day, clock, text in evs[:150]:
            name, col, icon = ev_cat(text)
            r = Row(height=dp(50))
            r.add_widget(icon_w(icon, dp(28)))
            r.add_widget(lbl("[color=f0c860][b]Gün %d · %s[/b][/color]" % (day, clock), 14, size_hint_x=None,
                             width=dp(130)))
            r.add_widget(lbl("[b]%s[/b]" % text, 16))
            r.add_widget(chip(name, col))
            box.add_widget(r)
        if not evs:
            box.add_widget(lbl("Henüz kayda değer bir olay yok." if not q else "Aramaya uyan kayıt yok.", 15,
                               size_hint_y=None, height=dp(40)))
        self.sv.add_widget(box)

    def _t_quests(self, keep):
        g = self.game
        act = g.quests["active"]
        done = g.quests["done"]
        self._bar("scroll", "[b]%d[/b] etkin görev (en fazla 3)   ·   [b]%d[/b] tamamlandı   ·   [b]%d[/b] köy" % (
            len(act), done, len(g.vstates)))
        body = BoxLayout(size_hint_y=None, spacing=dp(10))
        left = BoxLayout(orientation="vertical", size_hint_x=0.42, spacing=dp(6), padding=dp(8))
        panel_bg(left, "ui_panel_dark")
        left.add_widget(lbl("[b]Görev Listesi[/b]   [color=d8ccb0]%d/3[/color]" % len(act), 16, size_hint_y=None,
                            height=dp(26)))
        for q in act:
            prog = g.quest_progress(q)
            r = Row(height=dp(62))
            col = BoxLayout(orientation="vertical")
            col.add_widget(lbl("[b]%s[/b]" % q["title"], 15))
            col.add_widget(Bar(prog / float(max(1, q["n"])), col=(0.4, 0.8, 0.4) if prog >= q["n"] else
                               (0.95, 0.7, 0.25), size_hint_y=None, height=dp(10)))
            col.add_widget(lbl("[color=d8ccb0]%d/%d · Ödül %d Sikke[/color]" % (prog, q["n"], q["reward"]["coin"]),
                               12))
            r.add_widget(col)
            left.add_widget(r)
        for _ in range(3 - len(act)):
            r = Row(height=dp(44))
            r.add_widget(lbl("[color=a89a80]Boş görev yuvası[/color]", 14, halign="center"))
            left.add_widget(r)
        left.add_widget(Widget())
        right = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(6))
        panel_bg(right, "ui_panel_dark")
        if act:
            q = act[0]
            npc = g.npcs.get(q["npc"])
            prog = g.quest_progress(q)
            right.add_widget(lbl("[b][color=f0c860]%s[/color][/b]" % q["title"], 18, size_hint_y=None,
                                 height=dp(30)))
            right.add_widget(lbl("[color=d8ccb0]Veren: %s[/color]" % (npc.name if npc else "?"), 14,
                                 size_hint_y=None, height=dp(22)))
            right.add_widget(lbl(q["desc"], 15))
            right.add_widget(lbl("[color=%s]İlerleme %d/%d%s[/color]   Ödül: %d Sikke" % (
                "a8f0a0" if prog >= q["n"] else "e0c070", prog, q["n"], " — teslim et!" if prog >= q["n"] else "",
                q["reward"]["coin"]), 15, size_hint_y=None, height=dp(26)))
        else:
            tex = self.screen.sprites.tex.get("npc_elder_down_0") or self.screen.sprites.tex.get("vh_wood")
            right.add_widget(icon_w("talk", dp(64), tex=tex))
            right.add_widget(Label(text="[b]Henüz Etkin Görevin Yok[/b]", markup=True, font_size=sp(20), color=GOLD,
                                   size_hint_y=None, height=dp(30)))
            right.add_widget(Label(text="Köylerdeki NPC'lerle konuşup \"İş var mı?\" diye sor.", font_size=sp(15),
                                   color=TEXT_LIGHT, size_hint_y=None, height=dp(24)))
            tip = Row(height=dp(52))
            tip.add_widget(icon_w("scroll", dp(26)))
            tip.add_widget(lbl("İpucu: köy meydanındaki ilan panosunu ya da köylüleri kontrol et!", 14))
            right.add_widget(tip)
        body.add_widget(left)
        body.add_widget(right)
        self.sv.bind(height=lambda w, h: setattr(body, "height", max(h - dp(4), dp(260))))
        body.height = max(self.sv.height - dp(4), dp(260))
        self.sv.add_widget(body)

    def _t_biomes(self, keep):
        from game.biomes import BIOME_REV
        j = self.game.journal
        sp_ = self.screen.sprites
        live = [b for b in BIOMES if BIOMES[b].get("since") is not None and BIOMES[b]["since"] <= BIOME_REV]
        planned = [b for b in BIOMES if b not in live]
        n = len([b for b in j["biomes"] if b in live])
        self._bar("compass", "Keşfedilen: [b]%d / %d[/b] bölge  (%%%d)   ·   [color=d8ccb0]%d bölge sonraki "
                  "güncellemelerde[/color]" % (n, len(live), 100 * n // max(1, len(live)), len(planned)),
                  frac=n / float(max(1, len(live))))
        grid = self._grid(3)
        for bid in live + planned:
            b = BIOMES[bid]
            found = bid in j["biomes"]
            col = MAP_COLORS.get((b.get("ground") or [None])[0], (80, 120, 60))
            tex = sp_.tex.get(b["trees"][0]) if b.get("trees") else None
            if bid in planned:
                grid.add_widget(Card(None, "???", "", False, thumb_col=(40, 30, 24), height=dp(150)))
                continue
            grid.add_widget(Card(tex, b["name"], "Gün %d  ·  [color=8fe08f]Keşfedildi[/color]" % j["biomes"][bid]
                                 if found else "", found, thumb_col=col, gold=True, height=dp(150)))
        self.sv.add_widget(grid)

    def _t_creatures(self, keep):
        from game.ecosystem import eco, CAT_NAMES, TAME_NAMES
        j = self.game.journal
        sp_ = self.screen.sprites
        n = len(j["creatures"])
        filt = Filter((("all", "Tümü"), ("passive", "Pasif"), ("neutral", "Nötr"), ("hostile", "Agresif")),
                      self.filt, self._pickf)
        self._bar("paw", "Görülen canlılar: [b]%d / %d[/b] tür  (%%%d)" % (n, len(SPECS), 100 * n // len(SPECS)),
                  frac=n / float(len(SPECS)), extra=(filt,))
        grid = self._grid(6)
        for kind, spec in SPECS.items():
            e_ = eco(kind)
            if self.filt != "all" and e_["cat"] != self.filt:
                continue
            found = kind in j["creatures"]
            sub = "%s · %s" % (CAT_NAMES[e_["cat"]], {"full": "Evcil", "trust": "Güven", None: "Yabani"}[e_["tame"]])
            grid.add_widget(Card(sp_.tex.get("%s_0" % kind), spec["name"], sub, found, thumb_col=(70, 110, 60),
                                 gold=True, height=dp(140)))
        self.sv.add_widget(grid)

    def _t_items(self, keep):
        j = self.game.journal
        sp_ = self.screen.sprites
        cats = (("all", "Tümü"), ("tools", "Aletler"), ("weapons", "Silahlar"), ("materials", "Malzemeler"),
                ("special", "Özel"))
        filt = Filter(cats, self.filt, self._pickf)
        items = sorted((i for i in ITEMS if not ITEMS[i].get("hidden")),
                       key=lambda i: (CATEGORY_ORDER.index(ITEMS[i]["cat"]) if ITEMS[i]["cat"] in CATEGORY_ORDER
                                      else 99, ITEMS[i]["name"]))
        n = len([i for i in items if i in j["items"]])

        def ok(i):
            c = ITEMS[i]["cat"]
            f = self.filt
            return f == "all" or f == "tools" and c == "tool" or f == "weapons" and c in ("weapon", "armor") or \
                f == "materials" and c in ("resource", "material") or \
                f == "special" and (ITEMS[i].get("artifact_v5") or c in ("accessory", "potion"))
        self._bar("trophy", "Koleksiyon: [b]%d / %d[/b] eşya" % (n, len(items)), frac=n / float(len(items)),
                  extra=(filt,))
        grid = self._grid(6)
        from game.equipment import RARITY
        for it in [i for i in items if ok(i)][:240]:
            found = it in j["items"]
            r = RARITY[ITEMS[it].get("rarity", 0)]
            grid.add_widget(Card(sp_.icon(it), ITEMS[it]["name"], "[color=%02x%02x%02x]%s[/color]" % (
                tuple(int(c * 255) for c in r["color"]) + (r["name"],)), found, gold=True, height=dp(130)))
        self.sv.add_widget(grid)

    def _t_plants(self, keep):
        from game.farming import CROPS
        book = self.game.journal.get("plants", {})
        self._bar("leaf", "Bitkiler: [b]%d / %d[/b]  ·  ekim mevsimi ve hasat bilgisi" % (len(book), len(CROPS)),
                  frac=len(book) / float(len(CROPS)))
        grid = self._grid(6)
        sp_ = self.screen.sprites
        for cid, c in CROPS.items():
            found = cid in book
            sub = "+".join({"spring": "İlk", "summer": "Yaz", "autumn": "Son", "winter": "Kış"}[x]
                           for x in c["seasons"])
            grid.add_widget(Card(sp_.icon(c["yield"][0]), c["name"], sub, found, gold=True, height=dp(130)))
        self.sv.add_widget(grid)

    def _t_fish(self, keep):
        from game.fishing import FISH
        book = self.game.journal.get("fish", {})
        self._bar("fish", "Balıklar: [b]%d / %d[/b] tür yakalandı" % (len(book), len(FISH)),
                  frac=len(book) / float(len(FISH)))
        grid = self._grid(6)
        sp_ = self.screen.sprites
        for fid, f in FISH.items():
            e = book.get(fid)
            sub = ("x%d · %.1f cm" % (e["n"], e["max"])) if e else ""
            grid.add_widget(Card(sp_.icon("fish_" + fid), f["name"], sub, bool(e), thumb_col=(40, 80, 130),
                                 gold=True, height=dp(130)))
        self.sv.add_widget(grid)

    def _t_artifacts(self, keep):
        from game.archaeology import ARTIFACTS
        g = self.game
        book = g.journal.get("artifacts", {})
        self._bar("relic", "Eserler: [b]%d / %d[/b] bulundu  ·  müzede %d eşya" % (
            len(book), len(ARTIFACTS), g.museum_count()), frac=len(book) / float(len(ARTIFACTS)))
        grid = self._grid(6)
        sp_ = self.screen.sprites
        for aid, a in ARTIFACTS.items():
            grid.add_widget(Card(sp_.icon(aid), a[0], a[2], aid in book, gold=True, height=dp(130)))
        self.sv.add_widget(grid)

    def _t_achievements(self, keep):
        from game.progress import ACH
        g = self.game
        cats = ["all"] + sorted({a[1] for a in ACH})
        opts = (("all", "Tümü"),) + tuple((c, c) for c in cats[1:5])
        filt = Filter(opts, self.filt, self._pickf)
        n = len(g.achievements)
        self._bar("trophy", "Açılan başarımlar: [b]%d / %d[/b]  (%%%d)" % (n, len(ACH), 100 * n // len(ACH)),
                  frac=n / float(len(ACH)), extra=(filt,))
        box = self._list()
        icon_of = {"Keşif": "compass", "Tarım": "leaf", "Balıkçılık": "fish", "Avcılık": "sword",
                   "Koleksiyon": "trophy", "Arkeoloji": "relic", "Üretim": "hammer", "İnşa": "house",
                   "Canlılar": "paw", "Köy": "house", "Savaş": "skull", "Hayatta kalma": "sun"}
        colors = {"Savaş": (0.9, 0.35, 0.3), "Keşif": (0.4, 0.75, 0.4), "Üretim": (0.85, 0.6, 0.3)}
        for aid, cat, name, desc, stat, need, rew in ACH:
            if self.filt != "all" and cat != self.filt:
                continue
            done = aid in g.achievements
            have = min(need, g.stat_value(stat))
            r = Row(height=dp(64))
            r.add_widget(icon_w(icon_of.get(cat, "trophy"), dp(34), rgba=(1, 1, 1, 1) if done or have else
                                (0.6, 0.55, 0.5, 1)))
            col = BoxLayout(orientation="vertical")
            top = BoxLayout(spacing=dp(8))
            top.add_widget(lbl("[b][color=%s]%s[/color][/b]" % ("f0c860" if done else "f4e8ce", name), 17,
                               size_hint_x=None, width=dp(16 + 9.5 * len(name))))
            top.add_widget(chip(cat, colors.get(cat, (0.55, 0.65, 0.85))))
            top.add_widget(Widget())
            col.add_widget(top)
            col.add_widget(lbl("[color=d8ccb0]%s[/color]" % desc, 14))
            r.add_widget(col)
            pr = BoxLayout(orientation="vertical", size_hint_x=0.3)
            pr.add_widget(lbl("[b]%d / %d[/b]" % (have, need), 15, halign="right"))
            pr.add_widget(Bar(have / float(need), col=(0.4, 0.8, 0.4) if done else (0.3, 0.7, 0.95),
                              size_hint_y=None, height=dp(12)))
            r.add_widget(pr)
            r.add_widget(chip("Açıldı" if done else ("Devam Ediyor" if have else "Kilitli"),
                              (0.4, 0.8, 0.4) if done else ((0.95, 0.7, 0.25) if have else (0.55, 0.52, 0.5))))
            box.add_widget(r)
        self.sv.add_widget(box)

    def _t_stats(self, keep):
        from game.progress import STAT_NAMES
        g = self.game
        self._bar("chart", "Hayatta kalma istatistikleri  ·  Mevsim: [b]%s[/b]  ·  Ev konforu: [b]%d/10[/b]" % (
            g.season_name, g._comfort))
        grid = self._grid(2)
        for k, (nm, unit) in STAT_NAMES.items():
            v = g.stat_value(k)
            if k in ("distance", "boat_distance"):
                txt = "%.1f km" % (v / 1000.0) if v >= 1000 else "%d m" % v
            elif k == "play_time":
                txt = "%d sa %d dk" % (v // 60, v % 60)
            else:
                txt = "%d%s" % (v, (" " + unit) if unit else "")
            r = Row(height=dp(44))
            r.add_widget(lbl(nm, 15))
            r.add_widget(lbl("[b][color=f0c860]%s[/color][/b]" % txt, 16, halign="right", size_hint_x=0.4))
            grid.add_widget(r)
        self.sv.add_widget(grid)
