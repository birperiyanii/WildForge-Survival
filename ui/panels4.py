"""v0.4.0 pencereleri: NPC diyaloğu, ticaret, köy (katkı/gelişim/onarım), evcil hayvanlar (liste, komutlar,
yardımcı yetenekler, binek, çanta, isim). Bütün düğmeler tek dokunuşla çalışır (uitest ile denetlenir)."""

from kivy.clock import Clock
from kivy.metrics import dp, sp
from kivy.uix.anchorlayout import AnchorLayout
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget

from game.items import ITEMS
from game.npcs import PROFS, tier, TIER_NAMES, buy_price, sell_price, will_buy, COIN
from game.ecosystem import eco, CMD_NAMES, HELPER_NAMES
from game.villages import STYLES, COMMUNITIES
from .hud import SlotView, flat_button, Bar, TEXT_LIGHT
from .panels import BasePanel, title_label, GOLD_TXT


def wrap_label(text, fs=14, h=None, **kw):
    lbl = Label(text=text, markup=True, font_size=sp(fs), halign="left", valign="top", color=TEXT_LIGHT, **kw)
    if h is not None:
        lbl.size_hint_y = None
        lbl.height = h
    lbl.bind(size=lambda l, s: setattr(l, "text_size", (s[0], None if h is None else s[1])))
    return lbl


def tex_image(tex, size):
    im = Image(texture=tex, size_hint=(None, None), size=size, allow_stretch=True, keep_ratio=True)
    if tex is not None:
        tex.mag_filter = "nearest"
    return im


def stat_bar(name, value, color):
    row = BoxLayout(size_hint_y=None, height=dp(22), spacing=dp(6))
    row.add_widget(Label(text=name, font_size=sp(12), size_hint_x=None, width=dp(70), color=TEXT_LIGHT,
                         halign="right", text_size=(dp(70), None)))
    b = Bar(color)
    b.value = max(0.0, min(1.0, value))
    row.add_widget(b)
    return row


def coin_text(game):
    return "[color=ffd27a]%d Sikke[/color]" % game.inventory.count(COIN)


def swap_panel(panel, factory):
    """Bu pencerenin üzerine başka bir pencere açar; o zaten alttaysa ona döner (1.0.0.4.3)."""
    screen = panel.screen
    Clock.schedule_once(lambda dt: screen.open_panel(factory()), 0)


def ask(panel, what, target, *args, done):
    """Köy penceresinin isteği: tek oyuncuda hemen yapılır, misafirde Host yapar ve sonuç gelince done çağrılır."""
    g = panel.game
    if g.is_client:
        g.vil_ask(what, target if isinstance(target, str) else target.id, args, done)
    else:
        done(getattr(g, what)(target, *args))


def link_host(panel, kind, arg, refresh, key, soft=None):
    """1.0.0.4.1: misafirde açık pencerenin verisi Host'tan gelir. Düğmeler yalnız key() değişince yeniden kurulur
    (basılan düğme parmağın altından kaybolmasın); soft yalnız yazıları tazeler."""
    g = panel.game
    if not g.is_client:
        return
    seen, touched = [key()], [-1.0]

    def check(*a):
        k = key()
        if k == seen[0]:
            return
        if any(getattr(w, "state", "") == "down" for w in panel.walk()) or Clock.get_time() - touched[0] < 0.45:
            return                                          # parmak düğmede: bırakınca yenilenir
        seen[0] = k
        refresh()

    def upd(ok):
        if not ok:
            panel.dismiss()
            return
        if soft is not None:
            soft()
        check()

    def touch(w, t):
        touched[0] = Clock.get_time()
    g.vil_listener = upd
    g.vil_open(kind, arg)
    ev = Clock.schedule_interval(check, 0.25)               # çanta da değişir (sende N, düğmenin rengi)

    def closed(*a):
        ev.cancel()
        if g.__dict__.get("vil_listener") is upd:
            g.vil_listener = None
            g.vil_close()
    panel.bind(on_dismiss=closed, on_touch_down=touch, on_touch_up=touch)


# ======================================================================================= diyalog
class DialoguePanel(BasePanel):
    def __init__(self, screen, npc, **kw):
        kw.setdefault("size_hint", (0.86, 0.86))
        super().__init__(screen, **kw)
        self.npc = npc
        self.corner_close()                              # v1.0.0.3.7: Kapat sağ üstte
        g = self.game
        st = g.vstates[npc.d["vid"]]
        lay = g.lay_of(npc.d["vid"])
        head = BoxLayout(size_hint_y=None, height=dp(100), spacing=dp(12))
        tex = screen.sprites.tex.get("npc_%s_down_0" % npc.prof)
        n_por = sum(1 for k in screen.sprites.tex if k.startswith("portrait_"))     # v1.0.0.3.6 fantezi portre
        if n_por:
            tex = screen.sprites.tex.get("portrait_%d" % (sum(map(ord, str(npc.d.get("id", npc.name)))) % n_por), tex)
            head.add_widget(tex_image(tex, (dp(96), dp(96))))
        else:
            head.add_widget(tex_image(tex, (dp(64), dp(96))))
        info = BoxLayout(orientation="vertical", spacing=dp(2))
        comm = STYLES[lay["v"]["style"]].get("community")
        self.name_lbl = Label(text="[b]%s[/b]  ·  %s  ·  [color=c8e0a0]%s[/color]%s" % (
            npc.name, PROFS[npc.prof]["name"], lay["v"]["name"],
            ("  ·  [color=9ad0ff]%s[/color]" % COMMUNITIES[comm]["name"]) if comm else ""),
            markup=True, font_size=sp(17), color=GOLD_TXT, size_hint_y=None, height=dp(28), halign="left")
        self.name_lbl.bind(size=lambda l, s: setattr(l, "text_size", s))
        info.add_widget(self.name_lbl)
        self.rel_lbl = Label(markup=True, font_size=sp(13), size_hint_y=None, height=dp(20), halign="left",
                             color=TEXT_LIGHT)
        self.rel_lbl.bind(size=lambda l, s: setattr(l, "text_size", s))
        info.add_widget(self.rel_lbl)
        self.bars = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(48))
        info.add_widget(self.bars)
        head.add_widget(info)
        self.root_box.add_widget(head)
        # v1.0.0.3.7: konuşma metni kendi boyunda; seçenekler kalan yerde (sığmazsa kaydırılır), birbirine binmez
        self.text = Label(text="", markup=True, font_size=sp(16), halign="left", valign="top", color=TEXT_LIGHT,
                          size_hint_y=None)
        self.text.bind(width=lambda l, w: setattr(l, "text_size", (w, None)),
                       texture_size=lambda l, t: setattr(l, "height", t[1] + dp(4)))
        self.root_box.add_widget(self.text)
        self.opts = GridLayout(cols=2, spacing=dp(6), size_hint_y=None)
        self.opts.bind(minimum_height=self.opts.setter("height"))
        sv = ScrollView(do_scroll_x=False, bar_width=dp(4))
        sv.add_widget(self.opts)
        self.root_box.add_widget(sv)
        self._refresh_head()
        link_host(self, "talk", npc.id, self._refresh_head,
                  lambda: repr([npc.d.get(k) for k in ("friend", "trust", "hist")]))
        self._show("greet")

    def _refresh_head(self):
        d = self.npc.d
        self.rel_lbl.text = "%s · %s · %s  ·  [color=a0a0a0]Görev: %d  Ticaret: %d  Hediye: %d[/color]" % (
            TIER_NAMES[tier(d["friend"])], d["pers"].capitalize(), d["age"], d["hist"].get("q", 0),
            d["hist"].get("t", 0), d["hist"].get("g", 0))
        self.bars.clear_widgets()
        self.bars.add_widget(stat_bar("Dostluk", d["friend"] / 100.0, (0.9, 0.55, 0.3)))
        self.bars.add_widget(stat_bar("Güven", d["trust"] / 100.0, (0.4, 0.7, 0.95)))

    def _show(self, topic):
        g = self.game
        if topic == "trade":
            swap_panel(self, lambda: TradePanel(self.screen, self.npc))
            return
        if topic == "village":
            vid = self.npc.d["vid"]
            swap_panel(self, lambda: VillagePanel(self.screen, vid))
            return
        if topic == "bye":
            self.dismiss()
            return
        ask(self, "talk", self.npc, topic, done=lambda r: self._answer(*r))

    def _answer(self, text, opts):
        if not opts and not text:
            self.dismiss()
            return
        self.text.text = text
        self.opts.clear_widgets()
        for label, t in opts:
            style = "red" if t == "bye" else ("green" if t.startswith(("accept", "turnin", "trade")) else "wood")
            b = flat_button(label, style=style, size_hint_y=None, height=dp(40), font_size=sp(14))
            b.bind(on_release=lambda btn, tt=t: self._say(tt))
            self.opts.add_widget(b)
        self._refresh_head()

    def _say(self, topic):
        """v1.0.0.1 Ses / Ton: oyuncu konuşunca seçtiği tonda kısa hece sesi."""
        from game.character import voice_clip
        g = self.game
        if topic != "bye":
            self._vn = getattr(self, "_vn", 0) + 1
            self.screen.app.play(voice_clip(getattr(g, "look", None), self._vn))
        self._show(topic)


# ======================================================================================= ticaret
class _BuySlot(SlotView):
    """v1.0.0.3.7: tüccarın satılık eşyası; çanta yuvasıyla aynı boy, sol üstte fiyatı."""

    def __init__(self, sprites, index=0, **kw):
        super().__init__(sprites, index=index, **kw)
        self.price_lbl = Label(font_size=sp(10), bold=True, halign="left", valign="top", color=(1, 0.86, 0.35, 1),
                               outline_width=2, outline_color=(0, 0, 0, 1))
        self.add_widget(self.price_lbl)

    def _layout(self, *a):
        super()._layout(*a)
        if hasattr(self, "price_lbl"):
            self.price_lbl.pos = (self.x + dp(4), self.y)
            self.price_lbl.size = (self.width - dp(4), self.height - dp(2))
            self.price_lbl.text_size = self.price_lbl.size


class TradePanel(BasePanel):
    """v1.0.0.3.7 düzeni: iki eşit sütun. Solda tüccarın satılık eşyaları, sağda çanta; ikisi aynı yuva boyu ve
    aralığında, kendi sütununda ortalı. Altlarında hizalı Satın Al / Sat düğmeleri, en altta takas satırı."""

    COLS = 9
    ROWS = 5

    def __init__(self, screen, npc, **kw):
        kw.setdefault("size_hint", (0.94, None))
        super().__init__(screen, **kw)
        self.npc = npc
        self.root_box.padding = (dp(18), dp(10), dp(18), dp(12))
        self.root_box.spacing = dp(6)
        head = BoxLayout(size_hint_y=None, height=dp(36), padding=(0, 0, dp(46), 0))
        head.add_widget(title_label("Ticaret · %s (%s)" % (npc.name, PROFS[npc.prof]["name"])))
        self.money = Label(markup=True, font_size=sp(15), size_hint_x=None, width=dp(250), color=TEXT_LIGHT)
        head.add_widget(self.money)
        self.root_box.add_widget(head)
        self.info = Label(markup=True, font_size=sp(13), size_hint_y=None, height=dp(22), color=(0.9, 0.85, 0.7, 1))
        self.root_box.add_widget(self.info)
        self.gap = dp(18)
        self.body = BoxLayout(spacing=self.gap, size_hint_y=None)
        self.cols_ = []
        self.buy_grid = GridLayout(cols=self.COLS, size_hint=(None, None))
        self.grid = GridLayout(cols=self.COLS, size_hint=(None, None))
        self.buy_btn = flat_button("Satın Al", style="green", font_size=sp(14), size_hint_y=None, height=dp(44),
                                   disabled=True)
        self.buy_btn.bind(on_release=lambda *a: self._buy(self.bsel) if self.bsel is not None else None)
        self.sell1 = flat_button("1 Sat", style="green", font_size=sp(14))
        self.sell1.bind(on_release=lambda *a: self._sell(1))
        self.sell_all = flat_button("Hepsini Sat", style="green", font_size=sp(14))
        self.sell_all.bind(on_release=lambda *a: self._sell(999))
        sell_row = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(8))
        sell_row.add_widget(self.sell1)
        sell_row.add_widget(self.sell_all)
        for title, grid, bottom in (("Satın Al (tüccarın eşyaları)", self.buy_grid, self.buy_btn),
                                    ("Sat (çantandan seç)", self.grid, sell_row)):
            col = BoxLayout(orientation="vertical", spacing=dp(6))
            col.add_widget(Label(text="[b]%s[/b]" % title, markup=True, size_hint_y=None, height=dp(22),
                                 color=GOLD_TXT))
            # dar ya da alçak ekranda ızgara kendi içinde kaydırılır (sütun sayısı ekrana göre azalır)
            holder = ScrollView(size_hint=(None, None), do_scroll_x=False, bar_width=dp(4))
            holder.add_widget(grid)
            col.add_widget(holder)
            brow = AnchorLayout(anchor_x="center", anchor_y="top", size_hint_y=None, height=dp(44))
            bottom.size_hint_x = None
            brow.add_widget(bottom)
            col.add_widget(brow)
            self.cols_.append((col, holder, grid, bottom))
            self.body.add_widget(col)
        self.root_box.add_widget(self.body)
        self.slots = []
        for i in range(self.game.inventory.size):
            sv = SlotView(screen.sprites, index=i)
            sv.bind(on_release=self._pick)
            self.grid.add_widget(sv)
            self.slots.append(sv)
        self.buy_slots = []
        # takas: tek, tam genişlikte satır
        self.barter_row = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(8))
        self.barter_row.add_widget(Label(text="[b]Takas[/b]", markup=True, size_hint_x=None, width=dp(70),
                                         color=GOLD_TXT))
        self.barter_box = BoxLayout(spacing=dp(8))
        self.barter_row.add_widget(self.barter_box)
        self.root_box.add_widget(self.barter_row)
        talk = flat_button("Konuşmaya dön", style="wood", size_hint_x=None, width=dp(200), font_size=sp(14))
        talk.bind(on_release=lambda *a: swap_panel(self, lambda: DialoguePanel(self.screen, self.npc)))
        self.barter_row.add_widget(talk)
        self.corner_close()
        self.sel = None
        self.bsel = None
        from kivy.core.window import Window
        Window.bind(size=self._fit)
        self.bind(on_dismiss=lambda *a: Window.unbind(size=self._fit))
        self.refresh()
        self._fit()
        link_host(self, "trade", npc.id, self.refresh, lambda: repr(
            [npc.d.get(k) for k in ("stock", "purse", "friend", "barter", "sold")] + self.game.inventory.to_list()))

    def _done(self, r):
        self.info.text = r[1]
        self.refresh()

    def _fit(self, *a):
        """Yuva boyu ve sütun sayısı ekrana göre: iki sütun yan yana sığar, yuvalar 30–60 dp arasında kalır.
        Izgara sığmayan satırları kendi içinde kaydırır; pencere ekranın %95'ini geçmez."""
        from kivy.core.window import Window
        W, H = Window.size
        pw = W * self.size_hint_x
        sp_ = dp(6)
        rb = self.root_box
        limit = H * 0.95
        small = H < dp(470)
        hh, ih, bh, th = (dp(30), dp(18), dp(36), dp(34)) if small else (dp(36), dp(22), dp(44), dp(40))
        self.root_box.children[-1].height = hh          # başlık
        self.info.height = ih
        self.barter_row.height = th
        self.buy_btn.height = bh
        self.sell1.parent.height = bh
        col_w = (pw - rb.padding[0] - rb.padding[2] - self.gap) / 2.0
        fixed = (rb.padding[1] + rb.padding[3] + hh + ih + th + 3 * rb.spacing + dp(20) + bh + 2 * dp(6))
        avail = max(dp(80), limit - fixed)
        by_w = (col_w - (self.COLS - 1) * sp_) / self.COLS
        by_h = (avail - (self.ROWS - 1) * sp_) / self.ROWS
        s = max(dp(30), min(dp(60), by_w, by_h))
        cols = max(3, min(self.COLS, int((col_w + sp_) // (s + sp_))))
        vis = max(2, min(self.ROWS, int((avail + sp_) // (s + sp_))))
        gw = cols * s + (cols - 1) * sp_
        hold_h = vis * s + (vis - 1) * sp_
        for col, holder, grid, bottom in self.cols_:
            n = len(grid.children)
            r = max(1, -(-n // cols))
            grid.cols = cols
            grid.spacing = sp_
            grid.size = (gw, r * s + (r - 1) * sp_)
            for c in grid.children:
                c.size_hint = (None, None)
                c.size = (s, s)
            holder.size = (gw, hold_h)
            holder.do_scroll_y = r > vis
            bottom.width = gw
            bottom.parent.height = bh
            col.children[-1].height = dp(20)
        # iki ızgara: kenarlardan ve birbirinden eşit boşluk
        free = max(0.0, pw - rb.padding[0] - rb.padding[2] - 2 * gw)
        g3 = free / 3.0
        self.body.padding = (g3, 0, g3, 0)
        self.body.spacing = g3
        for col, _h, _g, _b in self.cols_:
            col.size_hint_x = None
            col.width = gw
        self.body.height = dp(20) + dp(6) + hold_h + dp(6) + bh
        self.height = min(limit, fixed - dp(20) - bh - 2 * dp(6) + self.body.height)

    def _pick(self, slot):
        self.sel = slot.index
        self.bsel = None
        self.refresh()

    def _sell(self, n):
        if self.sel is None:
            self.info.text = "Önce satmak istediğin eşyayı seç."
            return
        ask(self, "trade_sell", self.npc, self.sel, n, done=self._sold)

    def _sold(self, r):
        self.info.text = r[1]
        if self.sel is not None and not self.game.inventory.slots[self.sel]:
            self.sel = None
        self.refresh()

    def _pick_buy(self, slot):
        stock = self.npc.d.get("stock") or []
        if slot.index < len(stock) and stock[slot.index][1] > 0:
            self.bsel = slot.index
            self.sel = None
            it = stock[slot.index][0]
            self.info.text = "%s: tanesi %d Sikke (stok %d)" % (
                ITEMS[it]["name"], buy_price(it, self.game.vstates[self.npc.d["vid"]]["level"], self.npc.d["friend"],
                                            self.game.trait("price")),
                stock[slot.index][1])
        self.refresh()

    def _buy(self, idx):
        ask(self, "trade_buy", self.npc, idx, done=self._done)

    def _barter(self, k):
        ask(self, "trade_barter", self.npc, k, done=self._done)

    def refresh(self):
        g = self.game
        d = self.npc.d
        st = g.vstates[d["vid"]]
        self.money.text = "%s   ·   Kese: %d" % (coin_text(g), d.get("purse", 0))
        inv = g.inventory
        for s in self.slots:
            s.set(inv.slots[s.index], selected=(s.index == self.sel))
        if self.sel is not None and inv.slots[self.sel]:
            it = inv.slots[self.sel][0]
            if will_buy(d, it):
                self.info.text = "%s: tanesi %d Sikke" % (ITEMS[it]["name"], sell_price(d, it))
            else:
                self.info.text = "%s bunu satın almıyor." % self.npc.name
        stock = d.get("stock") or []
        need = max(self.COLS * self.ROWS, len(stock))
        while len(self.buy_slots) < need:
            bs = _BuySlot(self.screen.sprites, index=len(self.buy_slots))
            bs.bind(on_release=self._pick_buy)
            self.buy_grid.add_widget(bs)
            self.buy_slots.append(bs)
        if self.bsel is not None and (self.bsel >= len(stock) or stock[self.bsel][1] <= 0):
            self.bsel = None
        for bs in self.buy_slots:
            k = bs.index
            if k < len(stock):
                it, left = stock[k]
                bs.set([it, max(1, left)] if left > 0 else [it, 1], selected=(k == self.bsel))
                bs.count_lbl.text = str(left)
                bs.price_lbl.text = "%d" % buy_price(it, st["level"], d["friend"], self.game.trait("price"))
                bs.opacity = 1 if left > 0 else 0.45
            else:
                bs.set(None)
                bs.price_lbl.text = ""
                bs.opacity = 1
        if self.bsel is not None:
            it = stock[self.bsel][0]
            price = buy_price(it, st["level"], d["friend"], self.game.trait("price"))
            self.buy_btn.text = "Satın Al · %d Sikke" % price
            self.buy_btn.disabled = False
        else:
            self.buy_btn.text = "Satın Al"
            self.buy_btn.disabled = True
        if getattr(self, "cols_", None) and len(self.buy_grid.children) != getattr(self, "_nb", -1):
            self._nb = len(self.buy_grid.children)
            self._fit()
        self.barter_box.clear_widgets()
        for k, (give, get, lim) in enumerate(PROFS[self.npc.prof]["barter"]):
            used = d.get("barter", {}).get(str(k), 0)
            txt = "%s  →  %s  (%d/%d)" % (", ".join("%d %s" % (n, ITEMS[i]["name"]) for i, n in give.items()),
                                          ", ".join("%d %s" % (n, ITEMS[i]["name"]) for i, n in get.items()), used, lim)
            b = flat_button(txt, style="wood", font_size=sp(12), disabled=used >= lim)
            b.halign = "center"
            b.bind(on_release=lambda btn, kk=k: self._barter(kk))
            self.barter_box.add_widget(b)


# ======================================================================================= köy
class VillagePanel(BasePanel):
    def __init__(self, screen, vid, **kw):
        kw.setdefault("size_hint", (0.9, 0.92))
        super().__init__(screen, **kw)
        self.vid = vid
        lay = self.game.lay_of(vid)
        v = lay["v"]
        st = STYLES[v["style"]]
        self.root_box.add_widget(title_label("%s  ·  %s" % (v["name"], st["name"])))
        self.head = Label(markup=True, font_size=sp(14), size_hint_y=None, height=dp(46), color=TEXT_LIGHT,
                          halign="center")
        self.root_box.add_widget(self.head)
        self.sv = ScrollView()
        self.root_box.add_widget(self.sv)
        self.msg = Label(markup=True, font_size=sp(13), size_hint_y=None, height=dp(22), color=(0.9, 0.85, 0.7, 1))
        self.root_box.add_widget(self.msg)
        rep = flat_button("Hasarı Onar (odun + taş)", style="wood")
        rep.bind(on_release=lambda *a: self._do("repair_village"))
        self.root_box.add_widget(self.close_row([rep]))
        self.refresh()
        link_host(self, "village", vid, self.refresh, self._key, self._residents)

    def _key(self):
        g = self.game
        st = g.vstates[self.vid]
        its = [q[0] for q in st["needs"]] + sorted(st.get("project") or ())
        return repr([st["level"], st["points"], st["needs"], st.get("project"), int(st.get("damage", 0)),
                     st.get("alert", 0) > 0, st["npcs"], [g.inventory.count(i) for i in its]])

    def _residents(self):
        for nid, lbl in self.res_lbls.items():
            lbl.text = self._res_text(nid)

    def _res_text(self, nid):
        g = self.game
        n = g.npcs[nid]
        fam = [g.npcs[f].name for f in n.d["family"] if f in g.npcs]
        return "%s · %s · %s%s  ·  [color=a0a0a0]%s[/color]" % (
            n.name, PROFS[n.prof]["name"], TIER_NAMES[tier(n.d["friend"])],
            ("  ·  eşi: %s" % ", ".join(fam)) if fam else "",
            {"sleep": "uyuyor", "home": "evde", "ko": "yaralı", "work": "çalışıyor", "social": "sohbet ediyor",
             "eat": "yemekte", "patrol": "devriyede", "fight": "savaşıyor"}.get(n.state, "dolaşıyor"))

    def _do(self, what, *args):
        ask(self, what, self.vid, *args, done=self._done)

    def _done(self, text):
        self.msg.text = text or ""
        self.refresh()

    def refresh(self):
        from game.village_life import LEVEL_POINTS, LEVEL_PERKS, PROJECT_NAMES
        g = self.game
        st = g.vstates[self.vid]
        lay = g.lay_of(self.vid)
        lvl = st["level"]
        nxt = "Sonraki seviye: %d puan + proje" % LEVEL_POINTS[lvl + 1] if lvl < 4 else "En yüksek seviye"
        comm = STYLES[lay["v"]["style"]].get("community")
        self.head.text = ("Seviye [b]%d[/b]  ·  Puan [b]%d[/b]  ·  %s  ·  Hasar %%%d%s\n[color=c8e0a0]%s[/color]%s" % (
            lvl, st["points"], nxt, st.get("damage", 0),
            "  ·  [color=ff9a88]SALDIRI ALTINDA[/color]" if st.get("alert", 0) > 0 else "",
            LEVEL_PERKS[lvl], ("  ·  [color=9ad0ff]%s: %s[/color]" % (COMMUNITIES[comm]["name"],
                                                                         COMMUNITIES[comm]["desc"])) if comm else ""))
        box = GridLayout(cols=1, size_hint_y=None, spacing=dp(5), padding=dp(2))
        box.bind(minimum_height=box.setter("height"))

        def section(t):
            box.add_widget(Label(text="[b]%s[/b]" % t, markup=True, color=GOLD_TXT, size_hint_y=None, height=dp(26)))

        def row(text, btn_text, args, enabled=True):
            r = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(6))
            r.add_widget(wrap_label(text, 14))
            b = flat_button(btn_text, style="green" if enabled else "wood", size_hint_x=None, width=dp(150),
                            font_size=sp(13), disabled=not enabled)
            b.bind(on_release=lambda *a: self._do("donate", *args))
            r.add_widget(b)
            box.add_widget(r)

        section("Köyün ihtiyaçları (bağış: +puan, köylülerle dostluk)")
        if not st["needs"]:
            box.add_widget(wrap_label("[color=a8f0a0]Bugünkü ihtiyaçlar karşılandı. Yarın yenileri çıkar.[/color]", 14,
                                      h=dp(26)))
        for i, (it, n, have) in enumerate(st["needs"]):
            row("%s  %d / %d   [color=a0a0a0](sende %d)[/color]" % (ITEMS[it]["name"], have, n, g.inventory.count(it)),
                "Bağışla", ("need", i), g.inventory.count(it) > 0)
        if lvl < 4 and st.get("project"):
            section("Gelişim projesi: %s" % PROJECT_NAMES[lvl + 1])
            for i, it in enumerate(sorted(st["project"])):
                need, have = st["project"][it]
                row("%s  %d / %d   [color=a0a0a0](sende %d)[/color]" % (ITEMS[it]["name"], have, need,
                                                                       g.inventory.count(it)),
                    "Katkı ver", ("project", i), have < need and g.inventory.count(it) > 0)
        section("Köy sakinleri")
        self.res_lbls = {}
        for nid in st["npcs"]:
            if nid in g.npcs:
                self.res_lbls[nid] = wrap_label(self._res_text(nid), 13, h=dp(24))
                box.add_widget(self.res_lbls[nid])
        section("Katkı yolları")
        box.add_widget(wrap_label("Görevleri tamamla · ihtiyaçları bağışla · projeye malzeme ver · köyün içine yapı kur "
                                  "(günde 8'e kadar) · hasarı onar · saldırıda köyü savun · tarlayı sula.", 13, h=dp(44)))
        self.sv.clear_widgets()
        self.sv.add_widget(box)


# ======================================================================================= evcil hayvanlar
class PetsPanel(BasePanel):
    def __init__(self, screen, focus=None, **kw):
        kw.setdefault("size_hint", (0.94, 0.94))
        super().__init__(screen, **kw)
        self.root_box.padding = (dp(16), dp(10))
        self.root_box.add_widget(title_label("Evcil Hayvanlar"))
        body = BoxLayout(spacing=dp(10))
        self.list_sv = ScrollView(size_hint_x=0.34)
        body.add_widget(self.list_sv)
        self.detail = BoxLayout(orientation="vertical", spacing=dp(5))
        body.add_widget(self.detail)
        self.root_box.add_widget(body)
        self.msg = Label(markup=True, font_size=sp(13), size_hint_y=None, height=dp(22), color=(0.9, 0.85, 0.7, 1))
        self.root_box.add_widget(self.msg)
        self.root_box.add_widget(self.close_row())
        pets = self.game.all_pets()
        self.sel = None
        if focus is not None:
            self.sel = next((a for a in pets if a.uid == focus), None)
        if self.sel is None and pets:
            self.sel = pets[0]
        self.mode = "main"
        self.refresh()
        self._ev = Clock.schedule_interval(lambda dt: self._tick(), 1.0)
        self.bind(on_dismiss=lambda *a: self._ev.cancel())

    def _tick(self):
        if self.sel is not None and self.mode == "main":
            self._bars()

    def _select(self, a):
        self.sel = a
        self.mode = "main"
        self.refresh()

    def _act(self, fn, *args):
        g = self.game
        was = g.mount
        r = fn(*args)
        if g.messages:
            self.msg.text = g.messages[-1][0]
        if g.mount is not None and g.mount != was:      # bindi: pencere kapanır, oyuncu hemen sürebilir
            self.screen.close_all43()
            return
        self.refresh()

    def refresh(self):
        g = self.game
        pets = g.all_pets()
        lst = GridLayout(cols=1, size_hint_y=None, spacing=dp(4))
        lst.bind(minimum_height=lst.setter("height"))
        for a in pets:
            b = flat_button("%s\n[size=11sp]%s[/size]" % (a.pet["name"], a.spec["name"]),
                            style="green" if a is self.sel else "wood", size_hint_y=None, height=dp(52),
                            font_size=sp(14), markup=True)
            b.bind(on_release=lambda btn, x=a: self._select(x))
            lst.add_widget(b)
        if not pets:
            lst.add_widget(wrap_label("Henüz evcil hayvanın yok.\n\nYabani bir canlıyı, sevdiği yiyecek elindeyken "
                                      "önüne gelip [b]Kullan[/b] ile besle. Bazı türler güven kazanır, at ve deve "
                                      "güvendikten sonra [b]Eyer[/b] ister; kurt ancak yavruyken evcilleşir; "
                                      "kartal ritüelle, kurmalı böcek dişli ve yay ile onarılarak bağlanır.", 13,
                                      h=dp(300)))
        self.list_sv.clear_widgets()
        self.list_sv.add_widget(lst)
        self.detail.clear_widgets()
        a = self.sel
        if a is None or a not in pets:
            return
        e = eco(a.kind)
        sp_ = self.screen.sprites
        tex = sp_.tex.get("%s@%s_0" % (a.kind, a.variant)) if a.variant else None
        if self.mode in ("pack", "rename", "gear"):
            head = BoxLayout(size_hint_y=None, height=dp(88), spacing=dp(8))
            head.add_widget(tex_image(tex or sp_.tex.get("%s_0" % a.kind), (dp(80), dp(64))))
            self.head_lbl = wrap_label("", 13, h=dp(86))
            head.add_widget(self.head_lbl)
            self.detail.add_widget(head)
            self.bar_box = BoxLayout(orientation="vertical", size_hint_y=None, height=0)
            self._bars(bars=False)
            if self.mode == "pack":
                self._pack_view(a)
            elif self.mode == "gear":
                self._gear_view(a)
            else:
                self._rename_view(a)
            return
        # yatay ekran: solda bilgi + göstergeler, sağda (kaydırılabilir) eylem ve komut düğmeleri
        row = BoxLayout(spacing=dp(10))
        info = BoxLayout(orientation="vertical", size_hint_x=0.46, spacing=dp(4))
        info.add_widget(tex_image(tex or sp_.tex.get("%s_0" % a.kind), (dp(80), dp(60))))
        self.head_lbl = wrap_label("", 13, h=dp(84))
        info.add_widget(self.head_lbl)
        self.bar_box = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(110))
        info.add_widget(self.bar_box)
        info.add_widget(Widget())
        row.add_widget(info)
        self._bars()
        grid = GridLayout(cols=2, spacing=dp(5), size_hint_y=None)
        grid.bind(minimum_height=grid.setter("height"))

        def btn(text, fn, style="wood", *args):
            b = flat_button(text, style=style, size_hint_y=None, height=dp(42), font_size=sp(13))
            b.bind(on_release=lambda *x: self._act(fn, *args))
            grid.add_widget(b)
        btn("Sev", g.pet_pat, "green", a)
        btn("Besle", g.pet_feed_best, "green", a)
        btn("Tedavi Et", g.pet_heal, "wood", a)
        btn("Ev burası", g.pet_set_home, "wood", a)
        from game.farming import FARM_ANIMALS
        if a.kind in FARM_ANIMALS:                     # v0.5.0 çiftlik ürünü
            btn("Ürün Topla", g.collect_product, "green", a)
        for cmd in e["cmds"]:
            btn(CMD_NAMES[cmd], g.pet_command, "green" if a.pet.get("cmd") == cmd else "wood", a, cmd)
        for h in e["helpers"]:
            if h in ("mount", "find", "find_ore", "track", "scout", "fly"):
                label = {"mount": "Bin" if g.mount != a.uid else "İn", "find": "Kaynak Bul", "find_ore": "Cevher Bul",
                         "track": "İz Sür", "scout": "Gözcülük", "fly": "Eve Uç"}[h]
                if h == "mount" and g.mount == a.uid:
                    btn(label, g.dismount, "red")
                else:
                    btn(label, g.pet_ability, "green", a, h)
        if e["pack"]:
            b = flat_button("Çanta (%d)" % e["pack"], style="wood", size_hint_y=None, height=dp(42), font_size=sp(13))
            b.bind(on_release=lambda *x: self._mode("pack"))
            grid.add_widget(b)
        b = flat_button("Aksesuar (%d)" % len(a.pet.get("gear", {})), style="wood", size_hint_y=None, height=dp(42),
                        font_size=sp(13))
        b.bind(on_release=lambda *x: self._mode("gear"))          # v1.0.0 tasma, kayış, koşum, heybe, fular
        grid.add_widget(b)
        self.btn_gear = b
        b = flat_button("Yeniden Adlandır", style="wood", size_hint_y=None, height=dp(42), font_size=sp(13))
        b.bind(on_release=lambda *x: self._mode("rename"))
        grid.add_widget(b)
        # v1.0.0.3.8 (kullanıcı): sahiplikten çıkarma; yanlışlıkla basılmasın diye ikinci dokunuşta onaylanır
        conf = getattr(self, "_rel_confirm", None) is a
        b = flat_button("Emin misin? Dokun: Bırak" if conf else "Sahiplikten Çık", style="red",
                        size_hint_y=None, height=dp(42), font_size=sp(13))
        b.bind(on_release=lambda *x, aa=a: self._release(aa))
        grid.add_widget(b)
        self.btn_release = b
        sv = ScrollView()
        sv.add_widget(grid)
        row.add_widget(sv)
        self.detail.add_widget(row)

    def _mode(self, m):
        self.mode = m
        self.refresh()

    def _release(self, a):
        if getattr(self, "_rel_confirm", None) is not a:
            self._rel_confirm = a
            self.refresh()
            return
        self._rel_confirm = None
        if self.game.release_pet(a):
            self.sel = None
            pets = self.game.all_pets()
            if not pets:
                self.dismiss()
                return
            self.sel = pets[0]
        self.refresh()

    def _bars(self, bars=True):
        a = self.sel
        g = self.game
        if a is None or not hasattr(self, "bar_box"):
            return
        e = eco(a.kind)
        helpers = ", ".join(HELPER_NAMES[h] for h in e["helpers"]) or "Arkadaşlık"
        v = ""
        if a.variant:
            from game.ecosystem import variant_info
            vi = variant_info(a.kind, a.variant)
            v = "  ·  [color=e0c0ff]%s[/color]" % vi[1] if vi else ""
        from game.genetics import notable
        gtxt = notable(getattr(a, "genes", None)) or "dengeli"
        self.head_lbl.text = "[b]%s[/b] · %s%s · %s\n%s\n[color=a0a0a0]Yetenekler: %s\nÖzellikler: %s[/color]" % (
            a.pet["name"], a.spec["name"], v, "Yavru" if a.age == "baby" else "Yetişkin", g.pet_status(a), helpers,
            gtxt)
        self.bar_box.clear_widgets()
        if not bars:
            return
        self.bar_box.add_widget(stat_bar("Sağlık", a.hp / max(1.0, g.pet_max_hp(a)), (0.85, 0.25, 0.25)))
        self.bar_box.add_widget(stat_bar("Sadakat", a.pet["loyalty"] / 100.0, (0.95, 0.5, 0.7)))
        self.bar_box.add_widget(stat_bar("Tokluk", a.hunger / 100.0, (0.9, 0.65, 0.3)))
        self.bar_box.add_widget(stat_bar("Su", a.thirst / 100.0, (0.35, 0.6, 0.95)))
        self.bar_box.add_widget(stat_bar("Enerji", a.energy / 100.0, (0.5, 0.85, 0.4)))

    def _pack_view(self, a):
        g = self.game
        self.detail.add_widget(Label(text="Hayvanın çantası (dokun = al)", size_hint_y=None, height=dp(22),
                                     color=GOLD_TXT))
        pg = GridLayout(cols=6, spacing=dp(3), size_hint_y=None, height=dp(120))
        for i, s in enumerate(a.pet["pack"]):
            sv = SlotView(self.screen.sprites, index=i)
            sv.set(s)
            sv.bind(on_release=lambda w, k=i: (g.pet_pack_take(a, k), self.refresh()))
            pg.add_widget(sv)
        self.detail.add_widget(pg)
        pv, iv = list(pg.children)[::-1], []
        self._packs43 = (a, pv, iv)
        self.detail.add_widget(Label(text="Senin çantan (dokun = hayvana ver)", size_hint_y=None, height=dp(22),
                                     color=GOLD_TXT))
        ig = GridLayout(cols=9, spacing=dp(3))
        for i, s in enumerate(g.inventory.slots):
            sv = SlotView(self.screen.sprites, index=i)
            sv.set(s)
            sv.bind(on_release=lambda w, k=i: (g.pet_pack_give(a, k), self.refresh()))
            ig.add_widget(sv)
            iv.append(sv)
        self.detail.add_widget(ig)
        b = flat_button("Geri", style="wood", size_hint_y=None, height=dp(40))
        b.bind(on_release=lambda *x: self._mode("main"))
        self.detail.add_widget(b)

    def _gear_view(self, a):
        """v1.0.0: takılı aksesuarlar (dokun = çıkar) ve çantadaki aksesuarlar (dokun = tak)."""
        from game.petgear import GEAR, SLOT_NAMES
        g = self.game
        gear = a.pet.setdefault("gear", {})
        self.detail.add_widget(Label(text="Takılı aksesuarlar (dokun = çıkar)", size_hint_y=None, height=dp(22),
                                     color=GOLD_TXT))
        row = GridLayout(cols=4, spacing=dp(6), size_hint_y=None, height=dp(48))
        self.gear_btns = {}
        for slot, nm in SLOT_NAMES.items():
            iid = gear.get(slot)
            b = flat_button("%s: %s" % (nm, GEAR[iid]["name"] if iid else "boş"),
                            style="green" if iid else "wood", font_size=sp(12))
            b.bind(on_release=lambda w, s_=slot: (g.pet_unequip_gear(a, s_), self._gear_msg(), self.refresh()))
            row.add_widget(b)
            self.gear_btns[slot] = b
        self.detail.add_widget(row)
        self.detail.add_widget(Label(text="Çantandaki aksesuarlar (dokun = tak)", size_hint_y=None, height=dp(22),
                                     color=GOLD_TXT))
        items = g.pet_gear_items()
        lst = GridLayout(cols=2, spacing=dp(5), size_hint_y=None)
        lst.bind(minimum_height=lst.setter("height"))
        self.gear_inv_btns = []
        for i, iid in items:
            b = flat_button("%s  [size=11sp](%s)[/size]" % (GEAR[iid]["name"], GEAR[iid]["desc"]), style="wood",
                            size_hint_y=None, height=dp(46), font_size=sp(13), markup=True)
            b.bind(on_release=lambda w, k=i: (g.pet_equip_gear(a, k), self._gear_msg(), self.refresh()))
            lst.add_widget(b)
            self.gear_inv_btns.append(b)
        if not items:
            lst.add_widget(wrap_label("Çantanda aksesuar yok. Deri tezgâhında tasma, kayış, koşum ve heybe; dokuma "
                                      "tezgâhında fular üretebilirsin.", 13, h=dp(60)))
        sv = ScrollView()
        sv.add_widget(lst)
        self.detail.add_widget(sv)
        b = flat_button("Geri", style="wood", size_hint_y=None, height=dp(40))
        b.bind(on_release=lambda *x: self._mode("main"))
        self.detail.add_widget(b)

    def _gear_msg(self):
        if self.game.messages:
            self.msg.text = self.game.messages[-1][0]

    def _rename_view(self, a):
        ti = TextInput(text=a.pet["name"], multiline=False, size_hint_y=None, height=dp(44), font_size=sp(16))
        self.detail.add_widget(ti)
        row = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(6))
        ok = flat_button("Kaydet", style="green")
        ok.bind(on_release=lambda *x: (self.game.pet_rename(a, ti.text), self._mode("main")))
        back = flat_button("Vazgeç", style="wood")
        back.bind(on_release=lambda *x: self._mode("main"))
        row.add_widget(ok)
        row.add_widget(back)
        self.detail.add_widget(row)
        self.detail.add_widget(Widget())
