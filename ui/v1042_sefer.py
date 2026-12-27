"""1.0.0.4.2 Sefer Modu pencereleri (game/v1042/sefer.py): Görevler, Hazırlık, Harita, Ödüller, Arşiv ve sefer sonucu.
Ortak SidePanel düzeni (solda bölümler, sağda içerik). Hepsi Game.sefer_view'i okur, düğmeler Game.sefer_do'ya gider;
böylece Host'ta ve misafirde aynı pencere çalışır."""
from kivy.clock import Clock
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.widget import Widget

from game.items import ITEMS
from game.v1042 import sefer as X
from game.v1042 import sefer_data as D
from ui.hud import SlotView, panel_bg
from ui.sidepanel import SidePanel, note
from ui.theme import CREAM, GOLD, IconButton, adapt_markup

DCOL = {"kolay": "a8f0a0", "normal": "ffd27a", "zor": "ffa060", "uzman": "ff8a80"}


def mmss(t):
    t = int(t)
    return "%d:%02d" % (t // 60, t % 60)


def label(text, size=15, color=CREAM, h=None, bold=False, halign="left", **kw):
    lb = Label(text=text, markup=True, font_size=sp(size), color=color, bold=bold, halign=halign, valign="middle", **kw)
    if h:
        lb.size_hint_y = None
        lb.height = dp(h)
    lb.bind(size=lambda l, s: setattr(l, "text_size", s))
    return lb


def head(text):
    return label(text, 16, GOLD, 28, True)


class SeferPanel(SidePanel):
    TITLE = "Sefer Merkezi"
    SEARCH = False
    MENU_W = 0.24
    TABS = (("gorev", "Görevler", "quest"), ("hazirlik", "Hazırlık", "bag"), ("harita", "Harita", "map"),
            ("odul", "Ödüller", "trophy"), ("arsiv", "Arşiv", "book"))

    def __init__(self, screen, tab="gorev", **kw):
        self.screen = screen
        self.game = screen.game
        self.app = screen.app
        super().__init__(**kw)
        self.info = label("", 15, GOLD, None, True, "right", size_hint_x=None, width=dp(330))
        self.head.add_widget(self.info, index=1)
        self.pick = None
        self.show(tab if tab in dict((k, n) for k, n, _i in self.TABS) else "gorev")
        self._sig = self._state_sig()
        self._ev = Clock.schedule_interval(self._tick, 0.25)
        self.bind(on_dismiss=lambda *a: self._ev.cancel())

    # ------------------------------------------------------------ ortak
    def _state_sig(self):
        v = self.game.sefer_view()
        return repr((v.get("act"), v["board"], v["depo"], v["rec"], v["open"], v["xp"], v["hub"],
                     self.game.inventory.to_list()))

    def _tick(self, dt):
        g = self.screen.game
        if g is None or getattr(g, "sefer", None) is None:
            self.dismiss()
            return
        if g.ui_request == ("sefer", "sonuc"):                    # sefer bitti: yerini sonuç penceresine bırakır
            self.dismiss(animation=False)
            return
        s = self._state_sig()
        if s != self._sig:                                       # misafirde sonuç birkaç kare sonra gelir
            self._sig = s
            y = self.scroll.scroll_y
            self.show(self.tab)
            Clock.schedule_once(lambda d: setattr(self.scroll, "scroll_y", y), 0)
        if self.tab == "gorev" and getattr(self, "clock", None) is not None:
            self.clock.text = self._clock_text()

    def show(self, key):
        self.clock = None
        super().show(key)
        v = self.game.sefer_view()
        r = X.rank(v)
        self.info.text = "%d. %s   ·   %d Keşif Kaydı" % (r, D.RANKS[r - 1], v["rec"])

    def do(self, what, arg="", n=0):
        r = self.game.sefer_do(what, arg, n)
        self._sig = self._state_sig()
        if self.game.sefer is None:
            return r
        self.show(self.tab)
        return r

    def build_tab(self, key, add):
        self.body.cols = 1
        self.body.spacing = dp(6)
        getattr(self, "_" + key)(self.game.sefer_view(), add)

    def items_row(self, items, h=34, extra=()):
        from ui.journal import icon_w
        row = BoxLayout(size_hint_y=None, height=dp(h), spacing=dp(4))
        for it, n in items.items():
            if it in ITEMS:
                row.add_widget(icon_w("", dp(h - 8), tex=self.app.sprites.icon(it)))
                row.add_widget(label("%d" % n, 14, CREAM, None, True, size_hint_x=None, width=dp(34)))
        for ic, txt in extra:
            row.add_widget(icon_w(ic, dp(h - 10)))
            row.add_widget(label(txt, 14, GOLD, None, True, size_hint_x=None, width=dp(14 + 10 * len(txt))))
        row.add_widget(Widget())
        return row

    # ------------------------------------------------------------ görevler
    def _gorev(self, v, add):
        if v.get("act"):
            self._active(v, v["act"], add)
            return
        self.sub.text = "Görev Panosu"
        for o in v["board"]:
            add(self._offer(v, o))
        b = IconButton("reload", "Panoyu yenile  (10 sikke)", kind="wood", size_hint_y=None, height=dp(44))
        b.bind(on_release=lambda *a: self.do("refresh"))
        add(b)

    def _offer(self, v, o):
        from ui.journal import icon_w
        card = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(150), spacing=dp(2), padding=(dp(12), dp(8)))
        panel_bg(card, "ui_panel_dark")
        top = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(8))
        top.add_widget(icon_w(D.TYPES[o["type"]][1], dp(40)))
        top.add_widget(label("%s  ·  %s\n[size=%d][color=%s]%s[/color]%s%s[/size]" % (
            D.TYPES[o["type"]][0], X.biome_name(o["b"]), int(sp(13)), DCOL[o["diff"]], D.DIFFS[o["diff"]][0],
            "  ·  [color=9ad0ff]Bilinmeyen bölge[/color]" if o["new"] else "",
            "  ·  [color=ffb080]Süre %s[/color]" % mmss(o["limit"]) if o["limit"] else ""), 17, CREAM, None, True))
        b = IconButton("compass", "Yola Çık", kind="green", size_hint_x=None, width=dp(140))
        b.bind(on_release=lambda btn, i=o["id"]: self._start(i))
        top.add_widget(b)
        card.add_widget(top)
        st = [q for q in o["steps"] if q["k"] != "back"]
        t = ", ".join("%s%s" % (q["t"][0].lower().replace("i̇", "i") + q["t"][1:] if n else q["t"],
                                " (%d)" % q["n"] if q["n"] > 1 else "") for n, q in enumerate(st))
        card.add_widget(label(t + self._need(o), 14, CREAM, 23, shorten=True, shorten_from="right"))
        card.add_widget(label("Yan görev: " + ", ".join(X.side_text(q) for q in o["sides"]), 13, (0.82, 0.78, 0.68, 1), 20,
                              shorten=True, shorten_from="right"))
        card.add_widget(self.items_row(X.reward_of(o), 32, (("sparkle", "+%d" % X.xp_of(o)), ("scroll", "+%d" % X.records_of(o)))))
        card.btn = b
        return card

    @staticmethod
    def _need(o):
        from game.ores import ORE_TIER, TIER_NAMES
        t = max([ORE_TIER.get(str(q.get("i", "")).replace("raw_", ""), 1) for q in o["steps"]] + [1])
        return "   [color=ffd27a]Gereken: %s[/color]" % TIER_NAMES[t] if t > 1 else ""

    def _start(self, oid):
        r = self.do("start", oid)
        if r and "yuva" in r:
            self.show("hazirlik")
        elif not r:
            self.dismiss()

    def _clock_text(self):
        a = self.game.sefer_view().get("act")
        if not a:
            return ""
        t = (self.game.sefer_live() or {}).get("t", 0)
        return "Kalan süre: %s" % mmss(max(0, a["limit"] - t)) if a["limit"] else "Geçen süre: %s" % mmss(t)

    def _active(self, v, a, add):
        self.sub.text = "%s Seferi  ·  %s  ·  [color=%s]%s[/color]" % (
            D.TYPES[a["type"]][0], X.biome_name(a["b"]), DCOL[a["diff"]], D.DIFFS[a["diff"]][0])
        self.clock = label(self._clock_text(), 15, CREAM, 26)
        add(self.clock)
        add(head("Ana görev"))
        cur = next((q for q in a["steps"] if q["p"] < q["n"]), None)
        for q in a["steps"]:
            add(self._step(q["t"], q["p"], q["n"], q is cur))
        add(head("Yan görevler"))
        for q in a["sides"]:
            add(self._step(X.side_text(q), q["p"], 1, False))
        add(head("Ödül"))
        n = sum(1 for q in a["sides"] if q["p"])
        add(self.items_row(X.reward_of(a, n), 38, (("sparkle", "+%d" % X.xp_of(a, [q["k"] for q in a["sides"] if q["p"]])),
                                                   ("scroll", "+%d" % X.records_of(a, bool(n) and n == len(a["sides"]))))))
        row = BoxLayout(size_hint_y=None, height=dp(52), spacing=dp(10))
        if not a.get("here"):
            b = IconButton("compass", "Sefere Katıl", kind="green")
            b.bind(on_release=lambda *x: (not self.do("join")) and self.dismiss())
        else:
            ready = cur is not None and cur["k"] == "back"
            b = IconButton("house", "Merkeze Dön", kind="green" if ready else "wood")
            b.bind(on_release=lambda *x: self.do("home"))
        row.add_widget(b)
        self.b_main = b
        self.b_quit = IconButton("exit", "Seferi Bırak", kind="red")
        self.b_quit.bind(on_release=lambda *x: self._quit(a))
        row.add_widget(self.b_quit)
        add(row)

    def _quit(self, a):
        if self.pick != "quit":
            self.pick = "quit"
            self.b_quit.text = "Emin misin? Topladıklarının %%%d'i kaybolur" % (D.DIFFS[a["diff"]][4] * 100)
            self.b_quit.font_scale = 0.8
            return
        self.pick = None
        self.do("giveup")
        self.dismiss()

    def _step(self, t, p, n, cur):
        from ui.journal import icon_w
        row = BoxLayout(size_hint_y=None, height=dp(34), spacing=dp(8), padding=(dp(8), 0))
        ok = p >= n
        row.add_widget(icon_w("check" if ok else "compass" if cur else "list", dp(22)))
        row.add_widget(label("[color=%s]%s[/color]%s" % ("a8f0a0" if ok else "ffd27a" if cur else "e8dcc8", t,
                                                         "   %d / %d" % (p, n) if n > 1 else ""), 16, CREAM, None, cur))
        return row

    # ------------------------------------------------------------ hazırlık
    def _hazirlik(self, v, add):
        g = self.game
        n, cap = X.carried(g), D.cap_slots(X.rank(v))
        self.sub.text = "Yanına al: [color=%s]%d / %d yuva[/color]" % ("ff8a80" if n > cap else "a8f0a0", n, cap)
        if not v["hub"]:
            add(note("Depo yalnız Sefer Merkezi'nde açılır."))
            return
        top = BoxLayout(size_hint_y=None, height=dp(46), spacing=dp(8))
        for ic, t, w, k in (("check", "Önerilen Hazırlık", "auto", "green"), ("chest", "Hepsini Depo'ya Bırak", "putall", "wood")):
            b = IconButton(ic, t, kind=k)
            b.bind(on_release=lambda btn, q=w: self.do(q))
            top.add_widget(b)
        add(top)
        add(label("Dokunduğun yığın karşı tarafa geçer. Kuşandığın eşyalar yuva saymaz.", 13, CREAM, 20))
        two = BoxLayout(spacing=dp(14), size_hint_y=None)
        cols = []
        self.slots = {}
        for name, items, what in (("Çanta", g.inventory.slots, "put"), ("Depo", v["depo"], "take")):
            col = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(4), pos_hint={"top": 1})
            col.add_widget(head(name))
            gr = GridLayout(cols=6, spacing=dp(4), size_hint_y=None)
            gr.bind(minimum_height=gr.setter("height"))
            lst = []
            for i, s in enumerate(items):
                w = SlotView(self.screen.sprites, index=i, size_hint_y=None, height=dp(50))
                w.set(s)
                w.bind(on_release=lambda b, q=what: self.do(q, "", b.index))
                gr.add_widget(w)
                lst.append(w)
            self.slots[what] = lst
            col.add_widget(gr)
            col.bind(minimum_height=col.setter("height"))
            two.add_widget(col)
            cols.append(col)

        def fit(*a):
            two.height = max(c.height for c in cols)
        for c in cols:
            c.bind(height=fit)
        add(two)

    # ------------------------------------------------------------ harita
    def _harita(self, v, add):
        r = X.rank(v)
        self.sub.text = "Harita Masası  ·  %d / %d bölge açık" % (len(v["open"]), len(D.REGIONS))
        add(label("Kapalı bölgeyi Keşif Kaydı ile ya da orada bir Keşif Seferi bitirerek açarsın.", 13, CREAM, 20))
        gr = GridLayout(cols=2, spacing=dp(6), size_hint_y=None)
        gr.bind(minimum_height=gr.setter("height"))
        self.regs = {}
        for b in sorted(D.REGIONS, key=lambda q: (q not in v["open"], D.REGIONS[q][1], D.REGIONS[q][0])):
            lay, dang = D.REGIONS[b][:2]
            card = BoxLayout(size_hint_y=None, height=dp(56), spacing=dp(6), padding=(dp(10), dp(5)))
            panel_bg(card, "ui_panel_dark")
            t = "[b]%s[/b]\n[size=%d][color=%s]Tehlike %d[/color]%s[/size]" % (
                X.biome_name(b), int(sp(12)), ("a8f0a0", "d8f090", "ffd27a", "ffa060", "ff8a80")[dang - 1], dang,
                "  ·  Kat %d" % lay if lay else "")
            card.add_widget(label(t, 14))
            if b in v["open"]:
                card.add_widget(label("Açık", 14, (0.66, 0.94, 0.63, 1), None, True, "right", size_hint_x=None, width=dp(64)))
            else:
                c = D.OPEN_COST[dang]
                can = v["rec"] >= c and dang <= D.max_danger(r)
                bt = IconButton("scroll", "%d kayıt" % c if dang <= D.max_danger(r) else "Rütbe",
                                kind="green" if can else "wood", size_hint_x=None, width=dp(98))
                bt.font_scale = 0.8
                bt.bind(on_release=lambda btn, q=b: self.do("open", q))
                card.add_widget(bt)
                self.regs[b] = bt
            gr.add_widget(card)
        add(gr)

    # ------------------------------------------------------------ ödüller
    def _odul(self, v, add):
        from ui.journal import icon_w
        from game.market import COSMETICS
        r = X.rank(v)
        nx = D.rank_xp(r + 1) if r < D.RANK_MAX else None
        self.sub.text = "%d. rütbe: %s  ·  %s" % (r, D.RANKS[r - 1], "%d / %d deneyim" % (v["xp"], nx) if nx else "en yüksek rütbe")
        add(head("Rütbe ödülleri"))
        cos = {k: n for k, n, _p in COSMETICS}
        for q in range(1, D.RANK_MAX + 1):
            gf = D.RANK_GIFTS.get(q)
            open_ = [D.TYPES[t][0] + " seferi" for t in D.TYPE_ORDER if D.TYPES[t][3] == q and q > 1] + \
                    [D.DIFFS[d][0] + " zorluk" for d in D.DIFF_ORDER if D.DIFFS[d][1] == q and q > 1]
            t = ", ".join((["yeni bir tarif"] if gf == "tarif" else [cos[gf]] if gf in cos else []) + open_ + ["%d yuva" % D.cap_slots(q)])
            row = BoxLayout(size_hint_y=None, height=dp(30), spacing=dp(8), padding=(dp(8), 0))
            row.add_widget(icon_w("check" if q <= r else "lock", dp(20)))
            row.add_widget(label("[b]%d. %s[/b]   %s" % (q, D.RANKS[q - 1], t), 14, CREAM if q <= r else (0.78, 0.74, 0.66, 1)))
            add(row)
        add(head("Başarılar  %d / %d" % (len(v["ach"]), len(D.ACHV))))
        for k, (nm, ds, rw) in D.ACHV.items():
            row = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(8), padding=(dp(8), 0))
            row.add_widget(icon_w("medal" if k in v["ach"] else "lock", dp(22)))
            row.add_widget(label("[b]%s[/b]   %s" % (nm, ds), 14, CREAM if k in v["ach"] else (0.78, 0.74, 0.66, 1)))
            w = self.items_row(rw, 34)
            w.size_hint_x, w.width = None, dp(80)
            row.add_widget(w)
            add(row)

    # ------------------------------------------------------------ arşiv
    def _arsiv(self, v, add):
        from ui.journal import icon_w
        from game.bosses import BOSSES
        from game.entities import SPECS
        self.sub.text = "Arşiv  ·  %d tamamlandı, %d başarısız" % (v["done"], v["fail"])
        add(head("Antik eserler  %d / %d" % (len(v["arts"]), len(D.ARTIFACTS))))
        gr = GridLayout(cols=3, spacing=dp(4), size_hint_y=None)
        gr.bind(minimum_height=gr.setter("height"))
        for b, (nm, _f) in D.ARTIFACTS.items():
            has = v["arts"].get(b, 0)
            row = BoxLayout(size_hint_y=None, height=dp(34), spacing=dp(6))
            ic = icon_w("", dp(28), tex=self.app.sprites.icon("sf_art_" + b))
            ic.opacity = 1 if has else 0.25
            row.add_widget(ic)
            row.add_widget(label(nm + (" ×%d" % has if has > 1 else "") if has else "?", 13, CREAM if has else (0.7, 0.66, 0.6, 1)))
            gr.add_widget(row)
        add(gr)
        add(head("Rekorlar"))
        bs = ", ".join("%s ×%d" % (BOSSES[k]["name"], n) for k, n in v["boss"].items()) or "yok"
        al = ", ".join("%s ×%d" % (SPECS[k]["name"], n) for k, n in v["alfa"].items() if k in SPECS) or "yok"
        for t in ("Yenilen bosslar: %s" % bs, "Avlanan Alfa yaratıklar: %s" % al, "Kurtarılan kâşifler: %d" % v["saved"],
                  "Gidilen biyomlar: %s" % (", ".join(X.biome_name(b) for b in v["bio"]) or "yok")):
            add(note(t))
        add(head("Geçmiş seferler"))
        if not v["log"]:
            add(note("Henüz sefer yok."))
        for q in reversed(v["log"]):
            best = v["best"].get("%s-%s" % (q["type"], q["diff"])) == q["t"] and q["ok"]
            row = BoxLayout(size_hint_y=None, height=dp(30), spacing=dp(8), padding=(dp(8), 0))
            row.add_widget(icon_w("check" if q["ok"] else "close", dp(18)))
            row.add_widget(label("[b]%s[/b]  %s  [color=%s]%s[/color]  %s%s%s" % (
                D.TYPES[q["type"]][0], X.biome_name(q["b"]), DCOL[q["diff"]], D.DIFFS[q["diff"]][0], mmss(q["t"]),
                "  · %d yan görev" % q["sides"] if q["sides"] else "",
                "  [color=ffd27a]En iyi süre[/color]" if best else "" if q["ok"] else "  [color=ff9a88]%s[/color]" % q["why"]), 14))
            row.add_widget(label("Gün %d" % q["day"], 13, (0.8, 0.76, 0.68, 1), None, False, "right", size_hint_x=None, width=dp(70)))
            add(row)


class SeferResult(SidePanel):
    """Sefer bitince: ne kazandın, ne kaybettin."""
    TITLE = "Sefer Tamamlandı"
    SEARCH = False
    TABS = ()
    MENU_W = 0.001

    def __init__(self, screen, res, **kw):
        self.screen, self.app, self.game, self.res = screen, screen.app, screen.game, res
        self.TITLE = "Sefer Tamamlandı" if res["ok"] else "Sefer Başarısız"
        super().__init__(**kw)
        self.menu.parent.opacity = 0
        self.size_hint = (self.size_hint[0] * 0.68, self.size_hint[1] * 0.92)
        self.sub.color = GOLD
        self.sub.text = adapt_markup("%s Seferi  ·  %s  ·  [color=%s]%s[/color]" % (
            D.TYPES[res["type"]][0], X.biome_name(res["b"]), DCOL[res["diff"]], D.DIFFS[res["diff"]][0]))
        add = self.body.add_widget
        self.body.spacing = dp(8)
        if not res["ok"]:
            add(label("[color=ff9a88]%s[/color]" % res["why"], 18, CREAM, 30, True))
        add(label("Süre: %s" % mmss(res["t"]) + ("   ·   %d yan görev%s" % (len(res["sides"]), ", hepsi tamam" if res["all"] else "")
                                               if res["sides"] else ""), 16, CREAM, 26))
        row = SeferPanel.items_row
        if res["items"] or res["xp"]:
            add(head("Kazandıkların"))
            if res["items"]:
                add(row(self, res["items"], 44))
            add(row(self, {}, 34, (("sparkle", "+%d deneyim" % res["xp"]),) + (
                (("scroll", "+%d Keşif Kaydı" % res["rec"]),) if res["rec"] else ())))
        if res.get("gear"):
            add(label("Özel ekipman: [b]%s[/b]" % ITEMS[res["gear"][0]]["name"], 16, GOLD, 28))
        lost = (res.get("lost") or {}).get(self.me(), {})
        if lost:
            add(head("Kaybettiklerin"))
            add(row(self, lost, 40))
        for t in ([("Yeni rütbe: %s" % D.RANKS[res["up"] - 1])] if res["up"] else []) + res["gift"] + \
                ["Başarı: %s" % D.ACHV[k][0] for k in res["ach"]] + \
                (["%s bölgesi artık açık." % X.biome_name(res["b"])] if res["opened"] else []):
            add(label(t, 16, GOLD, 28, True))
        b = IconButton("check", "Tamam", kind="green", size_hint_y=None, height=dp(54))
        b.bind(on_release=lambda *a: self.dismiss())
        self.btn = b
        self.sub.parent.add_widget(b)

    def me(self):
        g = self.game
        return getattr(getattr(g, "session", None), "name", "") if getattr(g, "is_client", False) else ""

    def build_tab(self, key, add):
        pass


def request(screen, tab):
    """main._ui_request: ("sefer", bölüm)."""
    g = screen.game
    if getattr(g, "sefer", None) is None:
        return
    if tab == "ekipman":
        from ui.equip38 import EquipmentWindow
        screen.open_panel(EquipmentWindow(screen))
    elif tab == "sonuc":
        r = g.sefer_view().get("last")
        if r:
            screen.open_panel(SeferResult(screen, r))
    else:
        screen.open_panel(SeferPanel(screen, "gorev" if tab == "donus" else tab))
