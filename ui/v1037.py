"""v1.0.0.3.7 arayüzü: Topluluk (yerleşimler, ticaret, meslekler, loncalar), yerleşim yönetimi, yerleşim kurma,
yapı yerleştirme çubuğu. Bütün pencereler v1.0.0.3.4 ortak düzenini (sol menü + sağ içerik) kullanır."""

import math

from kivy.clock import Clock
from kivy.graphics import Color, Line, Rectangle, Ellipse
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget

from game.items import ITEMS
from game.v1037 import settlement as S
from game.v1037 import trade as T
from game.v1037 import guilds as G
from ui.sidepanel import SidePanel, note, spacer
from ui.theme import IconButton, CREAM, MUTED, GOLD

RARITY = {0: "Yaygın", 1: "Nadir", 2: "Destansı", 3: "Efsanevi"}


def _lbl(text, h=None, fs=14, color=CREAM, **kw):
    lb = Label(text=text, markup=True, color=color, font_size=sp(fs), halign="left", valign="middle", **kw)
    lb.bind(size=lambda l, s_: setattr(l, "text_size", s_))
    if h:
        lb.size_hint_y = None
        lb.height = dp(h)
    return lb


def _btn(icon, text, cb, kind="wood", w=130, h=None):
    b = IconButton(icon, text, kind=kind, size_hint_x=None, width=dp(w))
    if h:
        b.size_hint_y = None
        b.height = dp(h)
    b.bind(on_release=lambda *a: cb())
    return b


def _row(h=56, **kw):
    row = BoxLayout(size_hint_y=None, height=dp(h), spacing=dp(8), padding=(dp(4), dp(3)), **kw)

    def fit(*a):
        """Yalnız sabit genişlikli düğmelerden oluşan satır pencereye sığmazsa düğmeler aynı oranda daralır."""
        ch = row.children
        if row.width < 60 or not ch or any(c.size_hint_x is not None for c in ch):
            return
        for c in ch:
            if not hasattr(c, "_w0"):
                c._w0 = c.width
        room = row.width - dp(8) - row.spacing * (len(ch) - 1)
        f = min(1.0, room / float(sum(c._w0 for c in ch)))
        for c in ch:
            c.width = c._w0 * f
    row.bind(width=fit, children=fit)
    return row


def _icon(sprites, item, size=34):
    return Image(texture=sprites.icon(item), size_hint=(None, None), size=(dp(size), dp(size)), fit_mode="contain")


def _cost_txt(cost):
    return ", ".join("%s x%d" % (ITEMS[k]["name"], v) for k, v in cost.items() if k in ITEMS) or "Ücretsiz"


class MapView(Widget):
    """Basit vektör harita: yerleşimler, rotalar, kervanlar ya da bir yerleşimin yapıları."""

    def __init__(self, draw, **kw):
        kw.setdefault("size_hint_y", None)
        kw.setdefault("height", dp(260))
        super().__init__(**kw)
        self._draw = draw
        self._ev = None
        self.bind(pos=self.redraw, size=self.redraw)

    def redraw(self, *a):
        if self._ev is not None:
            self._ev.cancel()
        self._ev = Clock.schedule_once(self._redraw, 0)

    def _redraw(self, *a):
        self._ev = None
        self.clear_widgets()
        self.canvas.clear()
        with self.canvas:
            Color(0.1, 0.14, 0.1, 0.85)
            Rectangle(pos=self.pos, size=self.size)
        self._draw(self)


# ==================================================================================== Topluluk penceresi
class CommunityPanel(SidePanel):
    TITLE = "Topluluk"
    SEARCH = True
    TABS = (("settle", "Yerleşimler", "house"), ("net", "Ticaret Ağı", "map"), ("market", "Pazar", "store"),
            ("contracts", "Anlaşmalar", "scroll"), ("merchants", "Tüccarlar", "handshake"),
            ("profs", "Meslekler", "medal"), ("tree", "Uzmanlık Ağacı", "sparkle"), ("guilds", "Loncalar", "flag"),
            ("train", "Eğitim", "book"))

    def __init__(self, screen, tab="settle", **kw):
        self.screen = screen
        self.game = screen.game
        self.sprites = screen.sprites
        self.sel_sid = None
        self.sel_grp = "craft"
        super().__init__(**kw)
        here = self.game.settle_here()
        self.sel_sid = here["id"] if here else (self.game.settlements()[0]["id"] if self.game.settlements() else None)
        self.show(tab)

    def toast(self, ok_msg):
        ok, msg = ok_msg if isinstance(ok_msg, tuple) else (bool(ok_msg), "")
        if msg:
            self.game.msg(msg, 2.5)
        self.refresh()

    def build_tab(self, key, add):
        getattr(self, "_t_" + key)(add)

    # ------------------------------------------------------------------ yerleşimler
    def _t_settle(self, add):
        g = self.game
        recs = g.settlements()
        add(note("Yerleşim Sancağı (Çalışma Tezgâhı) ile kendi yerleşimini kur; keşfettiğin köyleri de buradan "
                 "geliştir. Yapılar, nüfus, depo, itibar, talepler ve tehditler yerleşim penceresindedir."))
        if not recs:
            add(_lbl("Henüz yerleşim yok. Bir köy keşfet ya da Yerleşim Sancağı ile kendi yerleşimini kur.", 50,
                     color=MUTED))
        for rec in recs:
            s = g.settle_stats(rec)
            r = _row(74)
            r.search_text = rec["name"]
            kind = "Senin yerleşimin" if rec["kind"] == "player" else ("Terk edilmiş" if rec.get("abandoned")
                                                                    else "Köy")
            th = rec.get("threat")
            r.add_widget(_lbl("[b]%s[/b]  [color=f0c860]%s[/color] · %s\n[size=%d]Nüfus %d/%d · Güvenlik %d · Yiyecek "
                              "%.1f gün · İtibar: %s%s[/size]" % (
                                  rec["name"], S.TIERS[rec["tier"]], kind, int(sp(12)), s["residents"],
                                  s["housing"], s["security"], s["food_days"],
                                  S.REP_LEVELS[S.rep_level(g.settle_rep(rec))][1],
                                  ("  [color=ff8a70]· Uyarı: %s[/color]" % S.THREATS[th["kind"]][0]) if th else "")))
            r.add_widget(_btn("house", "Yönet", lambda sid=rec["id"]: self._open_settlement(sid), "green", 120))
            add(r)

    def _open_settlement(self, sid):
        scr = self.screen
        scr.open_panel(SettlementPanel(scr, sid))

    # ------------------------------------------------------------------ ticaret ağı
    def _t_net(self, add):
        g = self.game
        lv = T.trade_rep_level(g.trade["rep"])
        add(note("Ticari itibar: [b]%s[/b] (%d) · Alışta ek indirim %%%d" % (T.TRADE_REP[lv][1], g.trade["rep"],
                                                                         int(g.trade_discount() * 100))))
        add(MapView(self._draw_world))
        recs = g.settlements()
        if len(recs) >= 2:
            add(_lbl("[b]Yeni rota kur[/b]", 28, color=GOLD))
            box = _row(52)
            self._ra = getattr(self, "_ra", recs[0]["id"])
            self._rb = getattr(self, "_rb", recs[1]["id"])
            names = {r["id"]: r["name"] for r in recs}
            box.add_widget(_btn("flag", "Başlangıç: %s" % names.get(self._ra, "?"), lambda: self._cycle("_ra"),
                                "wood", 230))
            box.add_widget(_btn("pin", "Hedef: %s" % names.get(self._rb, "?"), lambda: self._cycle("_rb"), "wood", 230))
            self._rm = getattr(self, "_rm", "pack_animal")
            box.add_widget(_btn("ride", T.VEHICLES[self._rm]["name"], self._cycle_method, "wood", 170))
            box.add_widget(_btn("check", "Rotayı Kur", self._make_route, "green", 140))
            add(box)
            a, b = g.settlement(self._ra), g.settlement(self._rb)
            if a and b and a is not b:
                pts, rep = g.plan_path(a, b)
                add(note("Güzergâh: %d karo · su geçişi %%%d · yol %%%d · tehlike %.1f/5%s" % (
                    rep["len"], int(rep["water"] * 100), int(rep["road"] * 100), rep["danger"],
                    " · [color=ffb080]Uygun yol yok: köprü yap ya da tekne/sal seç[/color]" if rep["water"] > 0.25
                    else "")))
        else:
            add(_lbl("Rota kurmak için en az iki yerleşim gerekli.", 40, color=MUTED))
        add(_lbl("[b]Aktif rotalar[/b]", 28, color=GOLD))
        for r in list(g.trade["routes"].values()):
            q, safe, why = g.route_quality(r)
            row = _row(84)
            row.search_text = g._route_name(r)
            pr = r.get("prog")
            st = {"open": "Açık", "paused": "Durduruldu"}[r["status"]]
            car = ("Yolda %%%d" % int(100 * pr["t"] / max(1, pr["total"]))) if pr else "Kervan hazırlanıyor"
            goods = ", ".join("%s %d" % (ITEMS[k]["name"], v) for k, v in r["goods"].items()) or "Fazla mallar"
            row.add_widget(_lbl("[b]%s[/b] · %s · %s\n[size=%d]%s · %s · %.1f gün · güvenlik %%%d · sefer %d%s[/size]" % (
                g._route_name(r), st, car, int(sp(12)), goods, T.VEHICLES[r["method"]]["name"],
                g.route_days(r), int(safe * 100), r["trips"], (" · " + "; ".join(why)) if why else "")))
            col = BoxLayout(orientation="vertical", size_hint_x=None, width=dp(130), spacing=dp(2))
            col.add_widget(_btn("pause" if r["status"] == "open" else "play", "Durdur" if r["status"] == "open"
                                else "Aç", lambda rr=r: self.toast(g.route_set(rr["id"], status="paused" if
                                                                               rr["status"] == "open" else "open")),
                                "wood", 130))
            col.add_widget(_btn("edit", "Mallar", lambda rr=r: self._edit_goods(rr), "wood", 130))
            row.add_widget(col)
            col2 = BoxLayout(orientation="vertical", size_hint_x=None, width=dp(130), spacing=dp(2))
            col2.add_widget(_btn("build", "Geliştir", lambda rr=r: self._upgrade_route(rr), "green", 130))
            col2.add_widget(_btn("trash", "Sil", lambda rr=r: self.toast(g.route_delete(rr["id"])), "red", 130))
            row.add_widget(col2)
            add(row)
        hist = g.trade["history"][-6:]
        if hist:
            add(_lbl("[b]Son olaylar[/b]", 26, color=GOLD))
            for d, txt in reversed(hist):
                add(_lbl("Gün %d · %s" % (d, txt), 24, fs=12, color=MUTED))

    def _cycle(self, attr):
        ids = [r["id"] for r in self.game.settlements()]
        cur = getattr(self, attr)
        setattr(self, attr, ids[(ids.index(cur) + 1) % len(ids)] if cur in ids else ids[0])
        self.refresh()

    def _cycle_method(self):
        opts = ["pack_animal", "pack", "hand_cart", "cargo_cart", "horse_cart", "caravan_wagon", "raft", "boat"]
        self._rm = opts[(opts.index(self._rm) + 1) % len(opts)]
        self.refresh()

    def _make_route(self):
        car = {"caravan_wagon": "large", "horse_cart": "regional"}.get(self._rm, "small")
        self.toast(self.game.route_create(self._ra, self._rb, method=self._rm, caravan=car))

    def _edit_goods(self, r):
        a = self.game.settlement(r["a"])
        items = [k for k, v in sorted(a["store"].items(), key=lambda kv: -kv[1]) if T.tradeable(k)][:6] if a else []
        if not items:
            self.game.msg("Kaynak yerleşimin deposunda taşınacak mal yok.", 2.5)
            return
        cur = r["goods"]
        # sıradaki malı ekle / miktarını artır (basit döngü: 0 → 10 → 20 → 40 → 0)
        nxt = None
        for k in items:
            if k not in cur:
                nxt = k
                break
        if nxt is None:
            nxt = items[0]
        steps = [0, 10, 20, 40]
        v = cur.get(nxt, 0)
        cur[nxt] = steps[(steps.index(v) + 1) % len(steps)] if v in steps else 10
        self.game.route_set(r["id"], goods=cur)
        self.refresh()

    def _upgrade_route(self, r):
        for key in T.UPGRADES:
            if key not in r["up"]:
                self.toast(self.game.route_upgrade(r["id"], key))
                return
        self.game.msg("Bu güzergâhta bütün geliştirmeler yapıldı.", 2)

    def _draw_world(self, w):
        g = self.game
        recs = g.settlements()
        if not recs:
            return
        xs = [r["cx"] for r in recs] + [g.player.x / 32]
        ys = [r["cy"] for r in recs] + [g.player.y / 32]
        x0, x1, y0, y1 = min(xs) - 20, max(xs) + 20, min(ys) - 20, max(ys) + 20
        k = min((w.width - 20) / max(1, x1 - x0), (w.height - 20) / max(1, y1 - y0))

        def P(x, y):
            return w.x + 10 + (x - x0) * k, w.y + 10 + (y - y0) * k
        with w.canvas:
            for r in g.trade["routes"].values():
                pts = []
                for px, py in r["path"]:
                    pts += list(P(px, py))
                Color(*((0.95, 0.8, 0.35, 1) if r["status"] == "open" else (0.5, 0.5, 0.5, 1)))
                Line(points=pts, width=dp(1.6))
                pos = g.caravan_pos(r)
                if pos:
                    Color(1, 0.5, 0.2, 1)
                    cx, cy = P(*pos)
                    Ellipse(pos=(cx - dp(4), cy - dp(4)), size=(dp(8), dp(8)))
            for r in recs:
                cx, cy = P(r["cx"], r["cy"])
                Color(*((0.4, 0.9, 0.4, 1) if r["kind"] == "player" else (0.9, 0.9, 0.85, 1)))
                s = dp(6 + r["tier"] * 1.5)
                Rectangle(pos=(cx - s / 2, cy - s / 2), size=(s, s))
                if r.get("threat"):
                    Color(1, 0.3, 0.2, 1)
                    Line(circle=(cx, cy, s), width=dp(1.4))
            Color(0.4, 0.8, 1, 1)
            px, py = P(g.player.x / 32, g.player.y / 32)
            Ellipse(pos=(px - dp(3), py - dp(3)), size=(dp(6), dp(6)))
        for r in recs:
            cx, cy = P(r["cx"], r["cy"])
            lb = Label(text=r["name"], font_size=sp(11), color=(1, 1, 1, 0.9), size=(dp(120), dp(16)),
                       pos=(cx - dp(60), cy + dp(8)))
            w.add_widget(lb)

    # ------------------------------------------------------------------ pazar (ticaret penceresi)
    def _t_market(self, add):
        g = self.game
        recs = g.settlements()
        if not recs:
            add(_lbl("Pazar için bir yerleşim gerekli.", 40, color=MUTED))
            return
        if self.sel_sid not in {r["id"] for r in recs}:
            self.sel_sid = recs[0]["id"]
        rec = g.settlement(self.sel_sid)
        here = g.settle_here()
        top = _row(52)
        top.add_widget(_btn("store", "Pazar: %s" % rec["name"], lambda: self._cycle_sel(), "wood", 260))
        top.add_widget(_lbl("Sikke: [b]%d[/b] · Kasa: %d · İndirim %%%d" % (
            g.inventory.count("coin"), rec.get("coins", 0), int((g.settle_discount(rec) + g.trade_discount()) * 100))))
        add(top)
        if here is None or here["id"] != rec["id"]:
            add(note("[color=ffb080]Alışveriş için bu yerleşimde olmalısın.[/color] Fiyatlar uzaktan görüntülenir."))
        add(_lbl("[b]Satılanlar[/b]", 26, color=GOLD))
        offer = g.market_offer(rec["id"])
        if not offer:
            add(_lbl("Depoda satılık mal yok.", 30, color=MUTED))
        for item, n, price in offer[:40]:
            add(self._trade_row(item, n, price, "Al", lambda it=item: self.toast(
                g.market_buy(rec["id"], it, 1) if self._can_trade(rec) else (False, "Bu yerleşimde değilsin.")),
                buy=True))
        add(_lbl("[b]Senin envanterin (sat)[/b]", 26, color=GOLD))
        seen = set()
        for sl in g.inventory.slots:
            if not sl or sl[0] in seen or not T.tradeable(sl[0]) or sl[0] not in ITEMS:
                continue
            seen.add(sl[0])
            add(self._trade_row(sl[0], g.inventory.count(sl[0]), g.sell_price_to(rec["id"], sl[0]), "Sat",
                                lambda it=sl[0]: self.toast(g.market_sell(rec["id"], it, 1) if self._can_trade(rec)
                                                            else (False, "Bu yerleşimde değilsin."))))

    def _can_trade(self, rec):
        h = self.game.settle_here()
        return h is not None and h["id"] == rec["id"]

    def _cycle_sel(self):
        ids = [r["id"] for r in self.game.settlements()]
        self.sel_sid = ids[(ids.index(self.sel_sid) + 1) % len(ids)] if self.sel_sid in ids else ids[0]
        self.refresh()

    def _trade_row(self, item, n, price, verb, cb, buy=False):
        it = ITEMS[item]
        r = _row(52)
        r.search_text = it["name"]
        r.add_widget(_icon(self.sprites, item))
        rar = RARITY.get(it.get("rarity", 0), "Yaygın") if isinstance(it.get("rarity", 0), int) else str(it["rarity"])
        r.add_widget(_lbl("[b]%s[/b]  x%d\n[size=%d]%s · %s · ağırlık %.0f[/size]" % (
            it["name"], n, int(sp(11)), T.category(item), rar, T.weight(item))))
        r.add_widget(_lbl("[b]%d[/b] Sikke" % price, size_hint_x=None, width=dp(90)))
        r.add_widget(_btn("coin", verb, cb, "green" if buy else "gold", 100))
        return r

    # ------------------------------------------------------------------ anlaşmalar
    def _t_contracts(self, add):
        g = self.game
        act = [c for c in g.trade["contracts"] if c.get("state") == "active"]
        add(_lbl("[b]Yürüyen anlaşmalar (%d)[/b]" % len(act), 26, color=GOLD))
        for c in act:
            rec = g.settlement(c["to"])
            r = _row(66)
            r.search_text = T.CONTRACTS[c["type"]]
            what = "%s x%d" % (ITEMS[c["item"]]["name"], c["n"]) if c.get("item") else "Kervan teslimatları"
            r.add_widget(_lbl("[b]%s[/b] · %s\n[size=%d]%s · Teslimat: %s · Gün %s'e kadar · Ödeme %d · %s[/size]" % (
                T.CONTRACTS[c["type"]], rec["name"] if rec else "?", int(sp(12)), what, rec["name"] if rec else "?",
                c.get("due", "-"), c.get("pay", 0), c.get("cancel", ""))))
            r.add_widget(_btn("check", "Teslim Et", lambda cc=c: self.toast(g.contract_deliver(cc["id"])), "green",
                              130))
            r.add_widget(_btn("close", "İptal", lambda cc=c: self.toast(g.contract_cancel(cc["id"])), "red", 100))
            add(r)
        for rec in g.settlements():
            offs = g.contract_offers(rec["id"])
            if not offs:
                continue
            add(_lbl("[b]%s önerileri[/b]" % rec["name"], 26, color=GOLD))
            for o in offs:
                if any(c["key"] == o["key"] for c in g.trade["contracts"]):
                    continue
                r = _row(62)
                r.search_text = T.CONTRACTS[o["type"]]
                what = "%s x%d" % (ITEMS[o["item"]]["name"], o["n"]) if o.get("item") else "Kervan işleri"
                if o["type"] == "swap":
                    what += " – %s x%d" % (ITEMS[o["give"]]["name"], o["give_n"])
                r.add_widget(_lbl("[b]%s[/b]\n[size=%d]%s · Gün %d'e kadar · Ödeme %d · Ödül: ticari itibar +%d[/size]" % (
                    T.CONTRACTS[o["type"]], int(sp(12)), what, o["due"], o["pay"], o["reward"])))
                r.add_widget(_btn("handshake", "Kabul Et", lambda oo=o: self.toast(g.contract_accept(oo)), "green",
                                  140))
                add(r)

    # ------------------------------------------------------------------ tüccarlar
    def _t_merchants(self, add):
        g = self.game
        ms = list(g.trade["merchants"].values())
        if not ms:
            add(_lbl("Tüccarlar yerleşimler keşfedildikçe ortaya çıkar.", 40, color=MUTED))
        for m in ms:
            at = g.settlement(m["at"])
            r = _row(64)
            r.search_text = m["name"] + " " + m["spec"]
            stock = ", ".join("%s %d" % (ITEMS[k]["name"], n) for k, n, _p in m["stock"][:4] if k in ITEMS)
            r.add_widget(_lbl("[b]%s[/b] · %s%s\n[size=%d]Şu an: %s · Mallar: %s · %s[/size]" % (
                m["name"], m["spec"], " (gezgin)" if m["wander"] else "", int(sp(12)), at["name"] if at else "?",
                stock or "-", m["terms"])))
            add(r)

    # ------------------------------------------------------------------ meslekler
    def _t_profs(self, add):
        g = self.game
        add(note("Meslekler yaptığın işlerle gelişir: üretmek, toplamak, keşfetmek, ticaret, büyü, avcılık. Aynı işi "
                 "tekrar tekrar yapmak giderek daha az deneyim verir. En çok 3 odak meslek seçebilirsin (%25 fazla "
                 "deneyim); hiçbir mesleğe kilitlenmezsin."))
        for grp, (gname, ps) in G.GROUPS.items():
            add(_lbl("[b]%s[/b] · en yüksek rütbe: %s" % (gname, G.RANKS[g.group_rank(grp)]), 28, color=GOLD))
            for pid, pname in ps.items():
                xp = g.prof_xp(pid)
                rk = G.rank_of(xp)
                nxt = G.RANK_XP[rk + 1] if rk + 1 < len(G.RANK_XP) else None
                r = _row(44)
                r.search_text = pname
                bar = "%d/%d" % (xp, nxt) if nxt else "en üst"
                r.add_widget(_lbl("%s  [color=f0c860]%s[/color]  [size=%d]%s[/size]" % (pname, G.RANKS[rk],
                                                                                      int(sp(11)), bar)))
                on = pid in g.prof["active"]
                r.add_widget(_btn("target", "Odakta" if on else "Odakla",
                                  lambda p=pid: self.toast(g.prof_set_active(p)), "green" if on else "wood", 120))
                add(r)
        syn = g.active_synergies()
        add(_lbl("[b]Meslekler arası sinerjiler[/b]", 28, color=GOLD))
        for (a, b), name, desc, _e in G.SYNERGIES:
            on = any(s[1] == name for s in syn)
            add(_lbl("%s %s + %s → [b]%s[/b]: %s" % ("[color=88ee88]•[/color]" if on else "[color=777777]•[/color]",
                                                     G.PROF_NAME[a], G.PROF_NAME[b], name, desc), 30, fs=12))
        if g.prof["titles"]:
            add(_lbl("Unvanlar: " + ", ".join(g.prof["titles"]), 30, fs=12, color=GOLD))

    # ------------------------------------------------------------------ uzmanlık ağacı
    def _t_tree(self, add):
        g = self.game
        top = _row(50)
        for grp, (gname, _ps) in G.GROUPS.items():
            top.add_widget(_btn("", gname.split()[0], lambda gg=grp: self._set_grp(gg),
                                "green" if grp == self.sel_grp else "wood", 120))
        add(top)
        grp = self.sel_grp
        add(note("Dal rütbesi: [b]%s[/b]. Düğümler sırayla açılır; her biri oyunda gerçek bir etki verir.%s" % (
            G.RANKS[g.group_rank(grp)], " Yaratıcı modda düğümler açılıp kapatılabilir." if g.rules.get("creative")
            else "")))
        for n in g.tree_nodes(grp):
            r = _row(58)
            r.search_text = n["name"]
            col = "88ee88" if n["open"] else ("f0c860" if n["can"] else "999999")
            r.add_widget(_lbl("[color=%s]%s[/color] [b]%s[/b]  · gereken: %s\n[size=%d]%s[/size]" % (
                col, "•" if n["open"] else "•", n["name"], G.RANKS[n["rank"]], int(sp(12)), n["desc"])))
            if g.rules.get("creative"):
                r.add_widget(_btn("sync", "Kapat" if n["open"] else "Aç", lambda k=n["key"]: self.toast(g.tree_toggle(k)),
                                  "wood", 110))
            elif not n["open"]:
                r.add_widget(_btn("sparkle", "Aç", lambda k=n["key"]: self.toast(g.tree_unlock(k)),
                                  "green" if n["can"] else "wood", 110))
            add(r)

    def _set_grp(self, grp):
        self.sel_grp = grp
        self.refresh()

    # ------------------------------------------------------------------ loncalar
    def _t_guilds(self, add):
        g = self.game
        known = g.guilds_known()
        mine = g.prof["guilds"]
        if mine:
            add(_lbl("[b]Üye olduğun loncalar[/b]", 28, color=GOLD))
        for gid, gd in mine.items():
            spec = G.GUILDS.get(gid) or G.SECRET.get(gid)
            r = _row(60)
            r.search_text = spec[0]
            nxt = G.GUILD_RANK_PTS[gd["rank"] + 1] if gd["rank"] + 1 < len(G.GUILD_RANK_PTS) else None
            rel = [("%s: %s" % ((G.GUILDS.get(b if a == gid else a) or ("?",))[0], v)) for (a, b), v in
                   G.RELATIONS.items() if gid in (a, b)]
            r.add_widget(_lbl("[b]%s[/b] · %s (%d%s puan)\n[size=%d]Ödüller: %s · İlişkiler: %s[/size]" % (
                spec[0], G.GUILD_RANKS[gd["rank"]], gd.get("pts", 0), ("/%d" % nxt) if nxt else "", int(sp(11)),
                ", ".join(gd.get("rewards", [])) or "-", "; ".join(rel) or "-")))
            add(r)
            for i, q in enumerate(g.guild_quest_offers(gid)):
                taken = any(x["key"] == q["key"] for x in g.prof["quests"])
                qr = _row(44)
                qr.add_widget(_lbl("   Görev: %s · hedef %s x%d · ödül %d puan, %d Sikke%s" % (
                    q["title"], ITEMS[q["target"]]["name"] if q["target"] in ITEMS else G._KEY_NAMES.get(
                        q["target"], q["target"]), q["n"], q["pts"], q["coins"],
                    " · %d aşama" % q["stages"] if q["stages"] > 1 else ""), fs=12))
                if not taken:
                    qr.add_widget(_btn("quest", "Al", lambda qq=q: self.toast(g.guild_quest_accept(qq)), "green", 90))
                add(qr)
            npcs = g.guild_npcs(gid)
            if npcs:
                add(_lbl("   Üye NPC'ler: " + ", ".join("%s (%s)" % (n.name, __import__(
                    "game.npcs", fromlist=["PROFS"]).PROFS[n.prof]["name"]) for n in npcs[:5]), 26, fs=12,
                    color=MUTED))
        act = [(i, q) for i, q in enumerate(g.prof["quests"]) if not q.get("done")]
        if act:
            add(_lbl("[b]Lonca görevlerin[/b]", 28, color=GOLD))
        for i, q in act:
            txt, ok = g.guild_quest_state(q)
            r = _row(46)
            r.add_widget(_lbl("%s · %s · aşama %d/%d" % (q["title"], txt, q["stage"], q["stages"])))
            r.add_widget(_btn("check", "Teslim", lambda ii=i: self.toast(g.guild_quest_turn_in(ii)),
                              "green" if ok else "wood", 110))
            add(r)
        add(_lbl("[b]Dünyadaki loncalar[/b]", 28, color=GOLD))
        for gid, hq in known:
            if gid in mine:
                continue
            spec = G.GUILDS.get(gid) or G.SECRET.get(gid)
            chk = g.guild_join_check(gid)
            r = _row(70)
            r.search_text = spec[0]
            desc = spec[3] if gid in G.GUILDS else spec[2]
            cond = "; ".join(("[color=88ee88]•[/color] " if ok else "[color=ff9a88]•[/color] ") + t_ for t_, ok in chk)
            r.add_widget(_lbl("[b]%s[/b]%s · merkez: %s\n[size=%d]%s · %s[/size]" % (
                spec[0], " [color=c89cff](gizli)[/color]" if gid in G.SECRET else "", hq["name"] if hq else "gizli yer",
                int(sp(11)), desc, cond)))
            r.add_widget(_btn("flag", "Katıl", lambda gg=gid: self.toast(g.guild_join(gg)),
                              "green" if all(ok for _t, ok in chk) else "wood", 110))
            add(r)

    # ------------------------------------------------------------------ eğitim
    def _t_train(self, add):
        g = self.game
        add(note("Uzmanlıklar yalnız deneyimle değil, eğitimle de gelişir. Aynı eğitimi tekrar almak daha az fayda "
                 "verir. Kütüphanesi olan bir yerleşim eğitimleri %20 ucuzlatır."))
        for tid, (name, grp, prof, cost, xp) in g.TRAIN.items():
            r = _row(56)
            r.search_text = name
            n = g.prof["trained"].count(tid)
            r.add_widget(_lbl("[b]%s[/b] → %s\n[size=%d]%s · +%d deneyim%s[/size]" % (
                name, G.PROF_NAME[prof], int(sp(12)), _cost_txt(cost), int(xp * 0.6 ** n),
                (" · %d kez alındı" % n) if n else "")))
            r.add_widget(_btn("book", "Eğitim Al", lambda tt=tid: self.toast(g.train(tt)), "green", 130))
            add(r)


# ==================================================================================== yerleşim yönetimi
class SettlementPanel(SidePanel):
    TITLE = "Yerleşim"
    SEARCH = True
    TABS = (("info", "Genel", "info"), ("map", "Yerleşim Haritası", "map"), ("build", "İnşa", "build"),
            ("blds", "Yapılar", "house"), ("people", "Halk", "person"), ("store", "Depo", "chest"),
            ("reqs", "Talepler", "quest"), ("log", "Olaylar", "journal"), ("perm", "Yetkiler", "lock"))

    def __init__(self, screen, sid, tab="info", bid=None, **kw):
        self.screen = screen
        self.game = screen.game
        self.sprites = screen.sprites
        self.sid = sid
        self.cat = "home"
        self.focus_bid = bid
        rec = self.game.settlement(sid)
        self.TITLE = "%s · %s" % (rec["name"], S.TIERS[rec["tier"]])
        super().__init__(**kw)
        self.show("blds" if bid else tab)

    @property
    def rec(self):
        return self.game.settlement(self.sid)

    def toast(self, r):
        ok, msg = r if isinstance(r, tuple) else (bool(r), "")
        if msg:
            self.game.msg(msg, 2.5)
        self.refresh()

    def build_tab(self, key, add):
        getattr(self, "_t_" + key)(add)

    def _t_info(self, add):
        g, rec = self.game, self.rec
        s = g.settle_stats(rec)
        rep = g.settle_rep(rec)
        lv = S.rep_level(rep)
        add(note("[b]%s[/b] · %s · Mimari: %s · Kuruluş günü %d" % (
            rec["name"], S.TIERS[rec["tier"]], S.STYLE_ARCH.get(rec["style"], rec["style"]), rec.get("founded", 0))))
        grid = GridLayout(cols=2, size_hint_y=None, height=dp(34 * 6), spacing=dp(4))
        profs = ", ".join("%s %d" % (__import__("game.npcs", fromlist=["PROFS"]).PROFS[p]["name"], n)
                          for p, n in s["profs"].items()) or "-"
        for a, b in (("Nüfus", "%d / %d konut" % (s["residents"], s["housing"])),
                     ("Mutluluk", "%d" % rec.get("happy", 60)),
                     ("Yiyecek", "%.1f gün (%d besin)" % (s["food_days"], s["food"])),
                     ("Depo", "%d / %d" % (s["stored"], s["store_cap"])),
                     ("Güvenlik", "%d (%d muhafız)" % (s["security"], s["guards"])),
                     ("Üretim yapısı", "%d · Kasa %d Sikke" % (s["prod"], rec.get("coins", 0)))):
            grid.add_widget(_lbl("[b]%s[/b]" % a, 30))
            grid.add_widget(_lbl(b, 30))
        add(grid)
        add(_lbl("Meslekler: " + profs, 30, fs=12))
        ev = rec.get("event")
        if ev:
            add(_lbl("[color=f0c860]Bugünün olayı:[/color] %s — %s" % S.EVENTS[ev["id"]][:2], 36, fs=12))
        th = rec.get("threat")
        if th:
            add(_lbl("[color=ff8a70]Uyarı: %s, gün %d gecesi. %s[/color]" % (S.THREATS[th["kind"]][0], th["day"],
                                                                             S.THREATS[th["kind"]][1]), 40, fs=12))
        add(_lbl("[b]İtibar: %s[/b] (%d) · indirim %%%d" % (S.REP_LEVELS[lv][1], rep, int(S.REP_DISCOUNT[lv] * 100)),
                 28, color=GOLD))
        pts = rec["rep"]["pts"]
        add(_lbl("  " + " · ".join("%s %+d" % (S.REP_CATS.get(k, k), v) for k, v in pts.items()) or "  -", 26,
                 fs=12))
        for d, why, n in reversed(rec["rep"]["log"][-4:]):
            add(_lbl("  Gün %d · %s (%+d)" % (d, why, n), 22, fs=11, color=MUTED))
        if rec["tier"] < 6:
            add(_lbl("[b]Sonraki kademe: %s[/b]" % S.TIERS[rec["tier"] + 1], 28, color=GOLD))
            chk = g.settle_tier_check(rec)
            for txt, ok in chk:
                add(_lbl("  %s %s" % ("[color=88ee88]•[/color]" if ok else "[color=ff9a88]•[/color]", txt), 24, fs=12))
            if chk and all(ok for _t, ok in chk):
                row = _row(50)
                row.add_widget(_btn("trophy", "Kademe Atla", lambda: self.toast(g.settle_try_tier(rec)), "green", 200))
                add(row)

    def _t_map(self, add):
        add(note("Yerleşim sınırı (sarı), yapılar ve sen (mavi). Yapıya dokunmak için Yapılar sekmesini kullan."))
        add(MapView(self._draw_local, height=dp(250)))

    def _draw_local(self, w):
        g, rec = self.game, self.rec
        r = S.RADIUS[rec["tier"]] + 2
        k = min(w.width, w.height) / (2.0 * r + 2)
        cx0, cy0 = w.center

        def P(x, y):
            return cx0 + (x - rec["cx"]) * k, cy0 + (y - rec["cy"]) * k
        cols = {"home": (0.85, 0.7, 0.45, 1), "prod": (0.6, 0.75, 0.95, 1), "common": (0.6, 0.9, 0.6, 1),
                "defense": (0.85, 0.5, 0.45, 1)}
        with w.canvas:
            Color(0.95, 0.85, 0.3, 0.8)
            Line(circle=(cx0, cy0, (S.RADIUS[rec["tier"]]) * k), width=dp(1.2))
            for b in rec["buildings"].values():
                spec = S.B[b["type"]]
                Color(*cols[spec["cat"]])
                for (x, y) in S.footprint(b["type"], b["tx"], b["ty"], b.get("rot", 0)):
                    px, py = P(x, y)
                    Rectangle(pos=(px, py), size=(k - 1, k - 1))
            if rec["kind"] == "village":
                lay = g.lay_of(rec["id"])
                Color(0.75, 0.75, 0.7, 1)
                for it in (lay or {}).get("items", []):
                    if it["min"] <= int(g.vstates[rec["id"]].get("level", 1)):
                        for (x, y) in it["foot"]:
                            px, py = P(x, y)
                            Rectangle(pos=(px, py), size=(k - 1, k - 1))
            Color(1, 0.9, 0.3, 1)
            px, py = P(rec["cx"], rec["cy"])
            Ellipse(pos=(px - dp(4), py - dp(4)), size=(dp(8), dp(8)))
            Color(0.4, 0.8, 1, 1)
            px, py = P(g.player.x / 32, g.player.y / 32)
            Ellipse(pos=(px - dp(4), py - dp(4)), size=(dp(8), dp(8)))

    def _t_build(self, add):
        g, rec = self.game, self.rec
        top = _row(50)
        for cid, cname in S.CATS:
            top.add_widget(_btn("", cname, lambda c=cid: self._set_cat(c), "green" if cid == self.cat else "wood", 150))
        add(top)
        add(note("Yapı seç, sonra yerleşimde konumunu göster: yeşil önizleme uygun, kırmızı uygun değil. Onayla ile "
                 "kurulur; yanlışlıkla yerleştirme olmaz."))
        for bid, spec in S.B.items():
            if spec["cat"] != self.cat:
                continue
            ok, why = g.settle_can_build(rec, bid)
            r = _row(78)
            r.search_text = spec["name"]
            tex = self.sprites.tex.get(S.bld_sprite(bid, rec["style"], 1))
            r.add_widget(Image(texture=tex, size_hint=(None, None), size=(dp(64), dp(64)), fit_mode="contain")
                         if tex else Widget(size_hint_x=None, width=dp(64)))
            extra = []
            if spec["cap"]:
                extra.append("kapasite %d" % spec["cap"])
            if spec["job"]:
                extra.append("çalışan: %s" % __import__("game.npcs", fromlist=["PROFS"]).PROFS[spec["job"]]["name"])
            if spec["store"]:
                extra.append("depo +%d" % spec["store"])
            if spec["defense"]:
                extra.append("savunma +%d" % spec["defense"])
            r.add_widget(_lbl("[b]%s[/b]  [size=%d]%dx%d · %s[/size]\n[size=%d]%s\n%s%s[/size]" % (
                spec["name"], int(sp(11)), spec["foot"][0], spec["foot"][1], " · ".join(extra) or "hizmet",
                int(sp(11)), spec["desc"], _cost_txt(S.bld_cost(bid, g.rules.get("creative"))),
                ("  [color=ff9a88]%s[/color]" % why) if not ok else "  · Geliştirme: Ahşap → Taş → Gelişmiş")))
            r.add_widget(_btn("build", "Yerleştir", lambda b=bid: self._place(b), "green" if ok else "wood", 140))
            add(r)

    def _set_cat(self, c):
        self.cat = c
        self.refresh()

    def _place(self, btype):
        if self.game.settle_place_start(self.sid, btype):
            self.dismiss()

    def _t_blds(self, add):
        g, rec = self.game, self.rec
        if not rec["buildings"]:
            add(_lbl("Henüz bu yerleşimde senin yaptığın yapı yok. İnşa sekmesinden başla.", 40, color=MUTED))
        items = list(rec["buildings"].items())
        if self.focus_bid in rec["buildings"]:
            items.sort(key=lambda kv: kv[0] != self.focus_bid)
        for bid, b in items:
            spec = S.B[b["type"]]
            lv = b.get("lvl", 1)
            r = _row(84)
            r.search_text = spec["name"]
            tex = self.sprites.tex.get(S.bld_sprite(b["type"], rec["style"], lv))
            r.add_widget(Image(texture=tex, size_hint=(None, None), size=(dp(60), dp(60)), fit_mode="contain")
                         if tex else Widget(size_hint_x=None, width=dp(60)))
            nxt = S.UPGRADE_COST.get(lv + 1)
            r.add_widget(_lbl("[b]%s[/b]%s · %s · renk: %s\n[size=%d]Hasar %%%d · %s[/size]" % (
                spec["name"], " [color=f0c860](seçili)[/color]" if bid == self.focus_bid else "",
                S.LEVELS[lv][0], S.COLORS[b.get("color", "natural")][0], int(sp(11)), b.get("dmg", 0),
                ("Geliştirme: " + _cost_txt(nxt)) if nxt else "En üst seviye")))
            c1 = BoxLayout(orientation="vertical", size_hint_x=None, width=dp(120), spacing=dp(2))
            c1.add_widget(_btn("build", "Geliştir", lambda b_=bid: self.toast(g.settle_upgrade(self.sid, b_)),
                               "green" if nxt else "wood", 120))
            c1.add_widget(_btn("palette", "Renk", lambda b_=bid: self._color(b_), "wood", 120))
            r.add_widget(c1)
            c2 = BoxLayout(orientation="vertical", size_hint_x=None, width=dp(110), spacing=dp(2))
            c2.add_widget(_btn("hammer", "Onar", lambda b_=bid: self.toast(g.settle_repair(self.sid, b_)), "wood", 110))
            c2.add_widget(_btn("trash", "Yık", lambda b_=bid: self.toast(g.settle_demolish(self.sid, b_)), "red", 110))
            r.add_widget(c2)
            add(r)

    def _color(self, bid):
        b = self.rec["buildings"][bid]
        keys = list(S.COLORS)
        cur = b.get("color", "natural")
        self.game.settle_set_color(self.sid, bid, keys[(keys.index(cur) + 1) % len(keys)])
        self.refresh()

    def _t_people(self, add):
        g, rec = self.game, self.rec
        from game.npcs import PROFS, TIER_NAMES, tier
        st = g.vstates.get(rec["id"], {})
        ids = st.get("npcs", [])
        if not ids:
            add(_lbl("Henüz yerleşik yok. Boş konut, yiyecek ve güvenlik olunca NPC'ler gelir.", 40, color=MUTED))
        for nid in ids:
            n = g.npcs.get(nid)
            if not n:
                continue
            nd = n.d.get("needs") or {}
            r = _row(54)
            r.search_text = n.name
            from .v1043_npcs import portrait
            tex = portrait(self.sprites, g, n) or self.sprites.tex.get("npc_%s_down_0" % n.prof) or self.sprites.tex.get("player_down_0")
            r.add_widget(Image(texture=tex, size_hint=(None, None), size=(dp(36), dp(48)), fit_mode="contain"))
            fam = len(n.d.get("family", []))
            fr = len(n.d.get("friends", []))
            r.add_widget(_lbl("[b]%s[/b] · %s · %s\n[size=%d]%s · ev %s · aile %d, arkadaş %d · tokluk %d, dinlenme %d, "
                              "sosyal %d[/size]" % (
                                  n.name, PROFS[n.prof]["name"], TIER_NAMES[tier(n.d.get("friend", 0))], int(sp(11)),
                                  n.d.get("pers", ""), tuple(n.d.get("home", ())), fam, fr, nd.get("food", 0),
                                  nd.get("rest", 0), nd.get("social", 0))))
            add(r)

    def _t_store(self, add):
        g, rec = self.game, self.rec
        s = g.settle_stats(rec)
        add(note("Ortak depo yerleşimin malıdır, senin envanterinden ayrıdır: %d / %d dolu. Bağış itibarını artırır; "
                 "yerleşimden almak yalnız yöneticiye ve kendi yerleşimine açıktır." % (s["stored"], s["store_cap"])))
        for k, v in sorted(rec["store"].items(), key=lambda kv: -kv[1]):
            if k not in ITEMS or v <= 0:
                continue
            r = _row(46)
            r.search_text = ITEMS[k]["name"]
            r.add_widget(_icon(self.sprites, k, 30))
            r.add_widget(_lbl("%s x%d" % (ITEMS[k]["name"], v)))
            if rec["kind"] == "player":
                r.add_widget(_btn("hand", "Al (5)", lambda it=k: self.toast(g.settle_withdraw(self.sid, it, min(
                    5, self.rec["store"].get(it, 0)))), "wood", 110))
            add(r)
        add(_lbl("[b]Envanterinden bağışla[/b]", 26, color=GOLD))
        seen = set()
        for sl in g.inventory.slots:
            if not sl or sl[0] in seen or sl[0] not in ITEMS or not T.tradeable(sl[0]):
                continue
            seen.add(sl[0])
            r = _row(44)
            r.search_text = ITEMS[sl[0]]["name"]
            r.add_widget(_icon(self.sprites, sl[0], 28))
            r.add_widget(_lbl("%s x%d" % (ITEMS[sl[0]]["name"], g.inventory.count(sl[0]))))
            r.add_widget(_btn("chest", "Bağışla (5)", lambda it=sl[0]: self.toast(
                g.settle_deposit(self.sid, it, min(5, g.inventory.count(it)))), "green", 150))
            add(r)

    def _t_reqs(self, add):
        g, rec = self.game, self.rec
        reqs = rec["requests"]
        if not reqs:
            add(_lbl("Şu an bir talep yok. Talepler her gün yerleşimin ihtiyacına göre gelir.", 40, color=MUTED))
        for i, q in enumerate(reqs):
            txt, ok = g.settle_request_progress(rec, q)
            r = _row(56)
            r.search_text = q["title"]
            r.add_widget(_lbl("%s [b]%s[/b]\n[size=%d]%s · ödül %d Sikke + itibar%s[/size]" % (
                "[color=88ee88]•[/color]" if q.get("done") else "•", q["title"], int(sp(11)), txt, q["reward"],
                (" · konum %d, %d" % (q["x"], -q["y"])) if q.get("x") is not None else "")))
            if not q.get("done"):
                r.add_widget(_btn("check", "Tamamla", lambda ii=i: self.toast(g.settle_request_complete(self.sid, ii)),
                                  "green" if ok else "wood", 130))
            add(r)

    def _t_log(self, add):
        for d, txt in reversed(self.rec["log"][-30:]):
            add(_lbl("Gün %d · %s" % (d, txt), 26, fs=12))

    def _t_perm(self, add):
        g, rec = self.game, self.rec
        add(note("Çok oyunculu: yerleşim verileri dünya sahibinde tutulur. Misafir oyuncunun neleri yapabileceğini "
                 "buradan seç."))
        names = {"build": "Yapı inşa etme", "demolish": "Yapı kaldırma", "store": "Depo erişimi",
                 "manage": "Yerleşim yönetimi", "npc": "NPC etkileşimleri"}
        for k, nm in names.items():
            on = rec["perm"].get(k)
            r = _row(46)
            r.add_widget(_lbl(nm))
            r.add_widget(_btn("check" if on else "close", "Açık" if on else "Kapalı",
                              lambda kk=k: self._perm(kk), "green" if on else "wood", 120))
            add(r)

    def _perm(self, k):
        if getattr(self.game, "is_guest_turn", False) or getattr(self.game, "is_client", False):
            return
        self.rec["perm"][k] = not self.rec["perm"].get(k)
        self.refresh()


# ==================================================================================== yerleşim kurma
class FoundPanel(SidePanel):
    TITLE = "Yeni Yerleşim Kur"
    SEARCH = False
    TABS = (("site", "Arazi Değerlendirmesi", "map"),)

    def __init__(self, screen, **kw):
        self.screen = screen
        self.game = screen.game
        super().__init__(**kw)
        self.show("site")

    def build_tab(self, key, add):
        g = self.game
        p = g.player
        tx, ty = int(p.x // 32), int(p.y // 32)
        score, ok, notes = g.settle_site(tx, ty)
        add(_lbl("[b]Uygunluk puanı: %d / 100[/b]  %s" % (score, "[color=88ee88]Kurulabilir[/color]" if ok else
                                                          "[color=ff9a88]Uygun değil[/color]"), 34, fs=16))
        for name, good, txt in notes:
            add(_lbl("%s [b]%s:[/b] %s" % ("[color=88ee88]•[/color]" if good else "[color=ff9a88]•[/color]", name, txt),
                     30, fs=13))
        add(spacer(6))
        row = _row(50)
        row.add_widget(_lbl("Yerleşim adı:", size_hint_x=None, width=dp(120)))
        self.name_in = TextInput(text=g._settle_name("S%d" % g.setl["next"]), multiline=False, font_size=sp(15))
        row.add_widget(self.name_in)
        add(row)
        row2 = _row(56)
        row2.add_widget(_btn("flag", "Yerleşimi Kur", self._found, "green" if ok else "wood", 220))
        add(row2)
        add(note("Sancak dikilir, yerleşim merkezi belirlenir. İlk yerleşimci gelir; konut, depo ve üretim yapılarıyla "
                 "yerleşim büyür. İki yerleşim arasında en az %d karo olmalı." % S.MIN_SPACING))

    def _found(self):
        ok, res = self.game.found_settlement(self.name_in.text)
        if not ok:
            self.game.msg(res, 3)
            self.refresh()
            return
        scr = self.screen
        self.dismiss()
        Clock.schedule_once(lambda dt: scr.open_panel(SettlementPanel(scr, res, tab="build")), 0.25)


# ==================================================================================== yerleştirme çubuğu
class PlaceBar(BoxLayout):
    def __init__(self, screen, **kw):
        super().__init__(size_hint=(None, None), size=(dp(560), dp(58)), spacing=dp(6), padding=(dp(8), dp(6)),
                         **kw)
        from ui.hud import panel_bg
        panel_bg(self, "ui_panel_dark")
        self.screen = screen
        self.info = _lbl("", fs=13)
        self.add_widget(self.info)
        self.b_rot = _btn("rotate", "Döndür", self._rot, "wood", 110)
        self.b_ok = _btn("check", "Onayla", self._ok, "green", 120)
        self.b_no = _btn("close", "İptal", self._cancel, "red", 100)
        for b in (self.b_rot, self.b_ok, self.b_no):
            self.add_widget(b)

    def _rot(self):
        g = self.screen.game
        if g.s_place:
            g.s_place["rot"] = (g.s_place.get("rot", 0) + 1) % 2

    def _ok(self):
        g = self.screen.game
        if g.settle_place_confirm():
            sync(self.screen)

    def _cancel(self):
        self.screen.game.s_place = None
        sync(self.screen)

    def refresh(self):
        g = self.screen.game
        sp_ = g.s_place
        if not sp_:
            return
        prev = g.settle_place_preview()
        spec = S.B[sp_["type"]]
        ok = prev and prev[1]
        self.info.text = "[b]%s[/b] · %s" % (spec["name"], "[color=88ee88]Uygun[/color]" if ok else
                                             "[color=ff7777]%s[/color]" % (prev[2] if prev else ""))


def sync(screen):
    """Oyun ekranı her karede çağırır: yerleştirme çubuğu görünürlüğü."""
    g = screen.game
    bar = getattr(screen, "_v1037_bar", None)
    on = g is not None and getattr(g, "s_place", None) and screen.panel is None
    if on:
        if bar is None:
            bar = screen._v1037_bar = PlaceBar(screen)
        if bar.parent is None:
            screen.root.add_widget(bar)
        bar.pos = (screen.root.width / 2.0 - bar.width / 2.0, screen.root.height * 0.2)
        bar.refresh()
    elif bar is not None and bar.parent is not None:
        bar.parent.remove_widget(bar)


def ui_request(screen, kind, arg):
    """Oyun mantığının istediği v1.0.0.3.7 pencereleri. Ele alındıysa True."""
    if kind == "settlement" and arg and screen.game.settlement(arg.get("sid")):
        screen.open_panel(SettlementPanel(screen, arg["sid"], bid=arg.get("bid")))
        return True
    if kind == "found_settlement":
        screen.open_panel(FoundPanel(screen))
        return True
    if kind == "community":
        screen.open_panel(CommunityPanel(screen, tab=arg or "settle"))
        return True
    return False


def open_community(screen, tab="settle"):
    if screen.game is not None and not getattr(screen.game, "is_client", False):
        screen.open_panel(CommunityPanel(screen, tab=tab))
