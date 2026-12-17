"""v1.1.0 Savaş penceresi: Durum (saldırı, silah karşılaştırma, kalkan, dirençler, set bonusu, yük, durum etkileri),
Uzmanlık (9 dal, seviye ve bonus), Rünler ve Kalite (rün takma/çıkarma, kalite yükseltme; Kristal Masa yakınında)."""

from kivy.graphics import Color, Line, Rectangle
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.widget import Widget

from game.items import ITEMS
from game import equipment as EQ
from game.equipment import meta_of, weapon_stats, armor_value
from game.combat_ext import DTYPES, RES_NAMES, set_bonuses, SHIELD_SPECIALS, status_line, ARMOR_CLASS, \
    armor_class_of
from game.combat_adv import BRANCHES, BR_MAX, BR_XP, SPECIALS, RUNES, parse_rune, sockets_of, can_socket, \
    rune_effects, ROMAN
from .hud import SlotView, flat_button, TEXT_LIGHT
from .panels import BasePanel, title_label

TABS = (("stats", "Durum"), ("spec", "Uzmanlık"), ("runes", "Rünler ve Kalite"))


def _lbl(text, fs=13, h=None, **kw):
    l = Label(text=text, markup=True, font_size=sp(fs), color=TEXT_LIGHT, halign="left", valign="middle", **kw)
    if h is not None:
        l.size_hint_y = None
        l.height = h
    l.bind(size=lambda w, s: setattr(w, "text_size", s))
    return l


class XPBar(Widget):
    def __init__(self, frac, col=(0.95, 0.75, 0.3), **kw):
        super().__init__(**kw)
        with self.canvas:
            Color(0.15, 0.09, 0.05, 1)
            self._b = Rectangle()
            Color(*col, 1)
            self._f = Rectangle()
        self.frac = frac
        self.bind(pos=self._u, size=self._u)

    def _u(self, *a):
        self._b.pos, self._b.size = self.pos, self.size
        self._f.pos, self._f.size = self.pos, (self.width * max(0.0, min(1.0, self.frac)), self.height)


class CombatPanel(BasePanel):
    def __init__(self, screen, tab="stats", **kw):
        kw.setdefault("size_hint", (0.92, 0.92))
        super().__init__(screen, **kw)
        self.root_box.add_widget(title_label("Savaş"))
        row = BoxLayout(size_hint_y=None, height=dp(46), spacing=dp(6))
        self.tab_btns = {}
        for tid, nm in TABS:
            b = flat_button(nm, style="wood", font_size=sp(14))
            b.bind(on_release=lambda w, t=tid: self.show(t))
            row.add_widget(b)
            self.tab_btns[tid] = b
        self.root_box.add_widget(row)
        self.body = BoxLayout()
        self.root_box.add_widget(self.body)
        self.root_box.add_widget(self.close_row())
        self.sel = None
        self.show(tab)

    def show(self, tab):
        self.tab = tab
        for t, b in self.tab_btns.items():
            b.color = (1, 0.85, 0.4, 1) if t == tab else TEXT_LIGHT
        self.body.clear_widgets()
        getattr(self, "_tab_" + tab)()

    # ------------------------------------------------------------ durum
    def _tab_stats(self):
        g = self.game
        st = g.attack_stats()
        it, s = g.weapon()
        lines = []
        if it:
            info = ITEMS[it]
            sp_ = SPECIALS.get(info.get("special"), ("—", ""))
            lines.append("[b]%s[/b]  ·  %s%s" % (info["name"], "İki elli" if info.get("two") else "Tek elli",
                                                 "  ·  %.1f kg" % info.get("weight", 0)))
            lines.append("Hasar [b]%.1f[/b] %s  ·  Kritik %%%d ×%.1f  ·  Bekleme %.2f sn  ·  %s" % (
                st["damage"], DTYPES.get(st.get("dtype"), ""), st["crit"] * 100, st.get("crit_mult", 1.8), st["cd"],
                ("Menzil %d" % st["range"]) if st.get("range") else "Erişim +%d" % st.get("reach", 0)))
            lines.append("Güçlü saldırı: [b]%s[/b] — %s" % sp_)
            note = g.req_note(it)
            if note:
                lines.append("[color=ff9a88]%s[/color]" % note)
            rn = rune_effects(it, s[3]) if s and len(s) > 3 and isinstance(s[3], dict) else {}
            if rn:
                lines.append("Rünler: %s" % ", ".join(ITEMS[r]["name"] for r in s[3].get("sk", [])))
        else:
            lines.append("Elinde silah yok (yumruk).")
        sh = g.equipment.get("offhand")
        if sh:
            si = ITEMS[sh[0]]
            lines.append("Kalkan: [b]%s[/b] blok %%%d, kapasite %%%d %s%s" % (
                si["name"], si["block"] * 100, si.get("cap", 0.2) * 100,
                SHIELD_SPECIALS.get(si.get("special"), ""),
                "  [color=ff9a88](iki elli silahla kullanılamaz)[/color]" if g.two_handed() else ""))
        lines.append("Savunma [b]%.1f[/b] (fiziksel ×%.2f)" % (g.defense(), 100.0 / (100 + 4 * g.defense())))
        el = ["%s %+d%%" % (RES_NAMES[k], v * 100) for k, v in g.resist_table().items() if abs(v) >= 0.005]
        lines.append("Dirençler: %s" % (", ".join(el) or "yok"))
        bon, cnt = set_bonuses(g.equipment)
        lines.append("Set bonusu: %s" % ("; ".join(b[1] for b in bon) or "yok"))
        part = ["%s %d/5" % (m, n) for m, n in cnt.items() if 2 <= n < 5]
        if part:
            lines.append("Tamamlanmamış setler: %s" % ", ".join(part))
        cls = {}
        for s_ in ("head", "chest", "hands", "legs", "feet"):
            e = g.equipment.get(s_)
            if e:
                c = ARMOR_CLASS[armor_class_of(e[0])]["name"]
                cls[c] = cls.get(c, 0) + 1
        lines.append("Zırh sınıfları: %s  ·  Yük %.1f kg  ·  Hareket %+d%%" % (
            ", ".join("%s %d" % kv for kv in cls.items()) or "yok", g.gear_weight(), g.move_bonus() * 100))
        lines.append("Mana %d/%d  ·  Büyü gücü ×%.2f" % (g.mana, g.max_mana(), g.spell_power("fire")))
        lines.append("Durum etkileri: %s" % (status_line(g.pstatus) or "yok"))
        left = _lbl("\n".join(lines), 13)
        left.valign = "top"
        self.body.add_widget(left)
        # silah karşılaştırma: çantadaki silahlar elindekiyle
        right = BoxLayout(orientation="vertical", size_hint_x=0.48, spacing=dp(4))
        right.add_widget(_lbl("[b]Silah karşılaştırma[/b] (elindekine göre)", 13, dp(24)))
        sv = ScrollView(bar_width=dp(4))
        gl = GridLayout(cols=1, size_hint_y=None, spacing=dp(3))
        gl.bind(minimum_height=gl.setter("height"))
        cur = weapon_stats(it, meta_of(s)) if it else {"damage": 1.0, "cd": 0.4}
        dps0 = cur["damage"] / max(0.15, cur["cd"])
        seen = 0
        for i, sl in enumerate(g.inventory.slots):
            if not sl or ITEMS[sl[0]]["cat"] != "weapon" or (it and i == g.hotbar_index):
                continue
            w = weapon_stats(sl[0], meta_of(sl))
            dps = w["damage"] / max(0.15, w["cd"])
            d = (dps - dps0) / max(0.1, dps0) * 100
            col = "a8f0a0" if d > 0 else "ff9a88"
            rowb = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(6))
            sv_ = SlotView(self.screen.sprites, size_hint_x=None, width=dp(44))
            sv_.set(sl)
            rowb.add_widget(sv_)
            rowb.add_widget(_lbl("%s\n[size=%d]Hasar %.1f %s · %.2f sn · [color=%s]saniyede %+d%%[/color][/size]" % (
                ITEMS[sl[0]]["name"], sp(11), w["damage"], DTYPES.get(w["dtype"], ""), w["cd"], col, d), 12))
            gl.add_widget(rowb)
            seen += 1
        if not seen:
            gl.add_widget(_lbl("Çantada başka silah yok.", 12, dp(30)))
        sv.add_widget(gl)
        right.add_widget(sv)
        self.body.add_widget(right)

    # ------------------------------------------------------------ uzmanlık
    def _tab_spec(self):
        g = self.game
        sv = ScrollView(bar_width=dp(4))
        gl = GridLayout(cols=1, size_hint_y=None, spacing=dp(6))
        gl.bind(minimum_height=gl.setter("height"))
        gl.add_widget(_lbl("Savaşta yaptıkların uzmanlık kazandırır: yakın vuruşlar, ağır/hafif silah kullanımı, "
                           "atışlar, bloklar ve kusursuz savunmalar, büyüler. Her dal ayrı gelişir; birine "
                           "zorlanmazsın.", 12, dp(40)))
        for br, (nm, desc) in BRANCHES.items():
            lvl = g.spec_level(br)
            xp = g.spec_xp.get(br, 0)
            lo, hi = BR_XP[lvl], BR_XP[min(BR_MAX, lvl + 1)]
            frac = 1.0 if lvl >= BR_MAX else (xp - lo) / max(1, hi - lo)
            box = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(52), spacing=dp(2))
            box.add_widget(_lbl("[b]%s[/b]  ·  Seviye %d/%d  ·  [size=%d]%s[/size]" % (nm, lvl, BR_MAX, sp(11), desc),
                                13, dp(26)))
            box.add_widget(XPBar(frac, size_hint_y=None, height=dp(10)))
            gl.add_widget(box)
        sv.add_widget(gl)
        self.body.add_widget(sv)

    # ------------------------------------------------------------ rünler ve kalite
    def _gear(self):
        g = self.game
        out = []
        for s_, e in g.equipment.items():
            if e and ITEMS[e[0]]["cat"] in ("armor",) and s_ not in EQ.SPARE_SLOTS:
                out.append((("eq", s_), e))
        for i, e in enumerate(g.inventory.slots):
            if e and ITEMS[e[0]]["cat"] in ("weapon", "armor") and ITEMS[e[0]].get("durability"):
                out.append((("inv", i), e))
        return out

    def _tab_runes(self):
        g = self.game
        near = g.near_kind("crystal_table", 2.6) if hasattr(g, "near_kind") else False
        left = BoxLayout(orientation="vertical", size_hint_x=0.5, spacing=dp(4))
        left.add_widget(_lbl("[b]Eşya seç[/b]%s" % ("" if near else
                                                    "  [color=ffd27a](rün takmak ve kalite için Kristal Masaya "
                                                    "yaklaş)[/color]"), 12, dp(24)))
        sv = ScrollView(bar_width=dp(4))
        gl = GridLayout(cols=1, size_hint_y=None, spacing=dp(3))
        gl.bind(minimum_height=gl.setter("height"))
        self.gear_btns = {}
        for where, e in self._gear():
            meta = meta_of(e)
            rowb = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(6))
            sv_ = SlotView(self.screen.sprites, size_hint_x=None, width=dp(44))
            sv_.set(e)
            rowb.add_widget(sv_)
            nsk = sockets_of(e[0], meta)
            b = flat_button("%s  [%d/%d rün]" % (ITEMS[e[0]]["name"], len(meta.get("sk", [])), nsk),
                            style="green" if where == self.sel else "wood", font_size=sp(12))
            b.bind(on_release=lambda w, wh=where: self._pick(wh))
            rowb.add_widget(b)
            gl.add_widget(rowb)
            self.gear_btns[where] = b
        sv.add_widget(gl)
        left.add_widget(sv)
        self.body.add_widget(left)
        right = BoxLayout(orientation="vertical", spacing=dp(4))
        self.body.add_widget(right)
        if self.sel is None or not g._gear_ref(self.sel):
            right.add_widget(_lbl("Soldan bir silah ya da zırh seç.", 13))
            return
        e = g._gear_ref(self.sel)
        meta = meta_of(e)
        info = ITEMS[e[0]]
        rar = EQ.RARITY[meta.get("r", 0)]["name"]
        right.add_widget(_lbl("[b]%s[/b]  ·  Kalite: %s  ·  Rün yuvası %d" % (info["name"], rar,
                                                                           sockets_of(e[0], meta)), 13, dp(26)))
        for i, r in enumerate(meta.get("sk", [])):
            rowb = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(6))
            rowb.add_widget(_lbl(ITEMS[r]["name"], 12))
            b = flat_button("Çıkar", style="red", size_hint_x=None, width=dp(90), font_size=sp(12))
            b.bind(on_release=lambda w, i=i: self._unsock(i))
            b.disabled = not near
            rowb.add_widget(b)
            right.add_widget(rowb)
        right.add_widget(_lbl("[b]Çantadaki rünler[/b] (dokun: tak)", 12, dp(22)))
        sv2 = ScrollView(bar_width=dp(4))
        gl2 = GridLayout(cols=2, size_hint_y=None, spacing=dp(3))
        gl2.bind(minimum_height=gl2.setter("height"))
        self.rune_btns = {}
        for i, sl in enumerate(g.inventory.slots):
            if not sl or not ITEMS[sl[0]].get("rune"):
                continue
            err = can_socket(e[0], meta, sl[0])
            b = flat_button("%s ×%d" % (ITEMS[sl[0]]["name"], sl[1]), style="wood" if err else "green",
                            size_hint_y=None, height=dp(42), font_size=sp(12))
            b.bind(on_release=lambda w, i=i: self._sock(i))
            gl2.add_widget(b)
            self.rune_btns[sl[0]] = b
        if not self.rune_btns:
            gl2.add_widget(_lbl("Rün yok. Kristal Masada üretilir.", 12, dp(30)))
        sv2.add_widget(gl2)
        right.add_widget(sv2)
        cost = g.quality_cost(e[0], meta)
        txt = ("Kalite yükselt → %s (%s)" % (EQ.RARITY[meta.get("r", 0) + 1]["name"],
                                            ", ".join("%s ×%d" % (ITEMS[k]["name"], n) for k, n in cost.items()))
               if cost else "En yüksek kalite")
        self.btn_quality = flat_button(txt, style="green" if cost else "wood", size_hint_y=None, height=dp(46),
                                       font_size=sp(12))
        self.btn_quality.bind(on_release=lambda *a: self._quality())
        right.add_widget(self.btn_quality)

    def _near(self):
        g = self.game
        if g.rules.get("creative") or g.near_kind("crystal_table", 2.6):
            return True
        g.msg("Kristal Masaya yaklaş.", 2)
        return False

    def _pick(self, where):
        self.sel = where
        self.show("runes")

    def _sock(self, i):
        if self._near():
            self.game.socket_rune(self.sel, i)
        self.show("runes")

    def _unsock(self, i):
        if self._near():
            self.game.unsocket_rune(self.sel, i)
        self.show("runes")

    def _quality(self):
        if self._near():
            self.game.upgrade_quality(self.sel)
        self.show("runes")
