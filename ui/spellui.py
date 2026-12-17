"""v1.1.0 Aşama B arayüzü: HUD büyü çubuğu (mana göstergesi + 4 hızlı yuva + Büyü Kitabı) ve Büyü Kitabı penceresi
(element sekmeleri, büyü kartları, öğrenme yolu, seviye ve deneyim, seçmeli geliştirme, hızlı yuvaya atama)."""

import math

from kivy.graphics import Color, Ellipse, Line, Rectangle, RoundedRectangle
from kivy.metrics import dp, sp
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.widget import Widget

from game.magic import (SPELLS, ELEMENTS, EL_ORDER, UPGRADES, QUICK_SLOTS, MAX_LEVEL, XP_PER_LEVEL, upgrade_choices,
                        BOOK_NAMES)
from game.combat_ext import DTYPES, STATUS
from .hud import flat_button, TEXT_LIGHT
from .panels import BasePanel, title_label

TYPE_NAMES = {"bolt": "Mermi", "cone": "Koni", "ring": "Çevre çemberi", "area": "Hedef alanı", "zone": "Kalıcı alan",
              "heal": "İyileştirme", "ward": "Kalkan", "buff": "Güçlendirme", "cleanse": "Arındırma",
              "chain": "Zincir", "drain": "Can emme"}
LEARN_HINT = "Öğrenme: %s (Simya masası / Şifacı / görev ödülü), Eski Büyü Parşömeni (kazı, harabe, tüccar, " \
             "Kristal Masa araştırması), boss ganimeti (Kadim Büyü Cildi)."


def spell_tex(sprites, sid):
    return sprites.icon("spell_" + sid)


class SpellSlot(ButtonBehavior, Widget):
    """HUD hızlı büyü yuvası: element renkli halka, simge, bekleme karartması, mana yetmezse soluk."""

    def __init__(self, bar, idx, **kw):
        super().__init__(**kw)
        self.bar, self.idx = bar, idx
        with self.canvas:
            self._rc = Color(0.2, 0.15, 0.2, 0.85)
            self._ring = Ellipse()
            self._bc = Color(0.12, 0.08, 0.1, 0.95)
            self._bg = Ellipse()
            self._ic = Color(1, 1, 1, 1)
            self._icon = Rectangle()
            self._cdc = Color(0, 0, 0, 0)
            self._cd = Ellipse(angle_start=0, angle_end=0)
        self.lbl = Label(text=str(idx + 1), bold=True, color=(1, 1, 1, 0.8), outline_width=1,
                         outline_color=(0, 0, 0, 1))
        self.add_widget(self.lbl)
        self.bind(pos=self._lay, size=self._lay)

    def _lay(self, *a):
        self._ring.pos, self._ring.size = self.pos, self.size
        m = self.width * 0.09
        self._bg.pos, self._bg.size = (self.x + m, self.y + m), (self.width - 2 * m, self.height - 2 * m)
        self._cd.pos, self._cd.size = self._bg.pos, self._bg.size
        s = self.width * 0.62
        self._icon.pos, self._icon.size = (self.center_x - s / 2, self.center_y - s / 2), (s, s)
        self.lbl.font_size = self.height * 0.24
        self.lbl.size = (self.width * 0.4, self.height * 0.3)
        self.lbl.pos = (self.right - self.lbl.width, self.y)

    def update(self, g, sprites):
        sid = g.quick[self.idx] if self.idx < len(g.quick) else None
        if sid is None:
            self._icon.texture = None
            self._ic.a = 0
            self._rc.rgba = (0.3, 0.25, 0.25, 0.6)
            self._cdc.a = 0
            return
        el = SPELLS[sid][0]
        c = ELEMENTS[el][1]
        self._rc.rgba = (c[0], c[1], c[2], 0.95)
        self._icon.texture = spell_tex(sprites, sid)
        ok = g.mana >= g.sv(sid, "cost") or g.rules.get("creative")
        self._ic.rgba = (1, 1, 1, 1) if ok else (0.5, 0.5, 0.6, 0.7)
        cd = g.spell_cd.get(sid, 0)
        tot = max(0.3, g.sv(sid, "cd"))
        if cd > 0:
            self._cdc.rgba = (0, 0, 0, 0.6)
            self._cd.angle_end = 360.0 * min(1.0, cd / tot)
        else:
            self._cdc.a = 0


class SpellBar(Widget):
    """Mana göstergesi + 4 hızlı büyü yuvası + Büyü Kitabı düğmesi (Tuş yerleşiminde taşınabilir)."""

    def __init__(self, screen, **kw):
        super().__init__(**kw)
        self.screen = screen
        with self.canvas.before:
            Color(0.08, 0.05, 0.06, 0.55)
            self._bg = RoundedRectangle(radius=[dp(10)])
            Color(0.1, 0.1, 0.25, 0.95)
            self._mb = Rectangle()
            self._mc = Color(0.3, 0.55, 1.0, 1)
            self._mf = Rectangle()
        self.mana_lbl = Label(text="", bold=True, color=(0.9, 0.95, 1, 1), outline_width=1,
                              outline_color=(0, 0, 0, 1), halign="center", valign="middle")
        self.add_widget(self.mana_lbl)
        self.slots = []
        for i in range(QUICK_SLOTS):
            s = SpellSlot(self, i, size_hint=(None, None))
            s.bind(on_release=lambda w, i=i: self.cast(i))
            self.add_widget(s)
            self.slots.append(s)
        from .theme import IconButton
        self.btn_book = IconButton("book", "", kind="round", size_hint=(None, None))
        self.btn_book.bind(on_release=lambda *a: self.screen.open_spellbook())
        self.add_widget(self.btn_book)
        self.bind(pos=self._lay, size=self._lay)

    def _lay(self, *a):
        self._bg.pos, self._bg.size = self.pos, self.size
        pad = self.height * 0.06
        mh = self.height * 0.18
        self._mb.pos = (self.x + pad, self.top - pad - mh)
        self._mb.size = (self.width - 2 * pad, mh)
        self.mana_lbl.pos, self.mana_lbl.size = self._mb.pos, self._mb.size
        self.mana_lbl.text_size = self.mana_lbl.size
        self.mana_lbl.font_size = mh * 0.8
        s = self.height - 3 * pad - mh
        n = QUICK_SLOTS + 1
        gap = (self.width - 2 * pad - n * s) / max(1, n - 1)
        for i, sl in enumerate(self.slots + [self.btn_book]):
            sl.size = (s, s)
            sl.pos = (self.x + pad + i * (s + gap), self.y + pad)

    def cast(self, i):
        g = self.screen.game
        if g is None:
            return
        sid = g.quick[i] if i < len(g.quick) else None
        if sid is None:
            self.screen.open_spellbook()
            return
        g.cast_spell(sid)

    def update(self, g):
        mm = max(1.0, g.max_mana())
        f = max(0.0, min(1.0, g.mana / mm))
        self._mf.pos = self._mb.pos
        self._mf.size = (self._mb.size[0] * f, self._mb.size[1])
        t = "Mana %d/%d" % (g.mana, mm)
        if g.ward[1] > 0:
            t += "  ·  Kalkan %d" % g.ward[0]
        if self.mana_lbl.text != t:
            self.mana_lbl.text = t
        sp_ = self.screen.app.sprites
        for s in self.slots:
            s.update(g, sp_)


class SpellCard(ButtonBehavior, BoxLayout):
    def __init__(self, panel, sid, **kw):
        super().__init__(orientation="horizontal", size_hint_y=None, height=dp(64), spacing=dp(8),
                         padding=(dp(6), dp(4)), **kw)
        self.panel, self.sid = panel, sid
        g = panel.game
        el, nm, typ, d = SPELLS[sid]
        known = sid in g.spells
        with self.canvas.before:
            self._c = Color(0.23, 0.14, 0.08, 0.9)
            self._r = Rectangle()
            self._lc = Color(0.6, 0.45, 0.25, 1)
            self._ln = Line(width=1.2)
        self.bind(pos=self._u, size=self._u)
        img = Image(texture=spell_tex(panel.screen.sprites, sid), size_hint=(None, 1), width=dp(54),
                    allow_stretch=True, color=(1, 1, 1, 1) if known else (0.45, 0.45, 0.5, 1))
        self.add_widget(img)
        if known:
            s = g.spells[sid]
            sub = "Seviye %d/%d · %s · Mana %d · Bekleme %.1f sn" % (s["lvl"], MAX_LEVEL, TYPE_NAMES[typ],
                                                                   g.sv(sid, "cost"), g.sv(sid, "cd"))
            if s["pending"]:
                sub += "  [color=ffd27a]· Geliştirme seç![/color]"
        else:
            sub = "[color=c8b8a0]Öğrenilmedi · %s · %d. kademe[/color]" % (TYPE_NAMES[typ], d["tier"])
        lb = Label(text="[b]%s[/b]\n[size=%d]%s[/size]" % (nm, sp(11), sub), markup=True, color=TEXT_LIGHT,
                   font_size=sp(14), halign="left", valign="middle")
        lb.bind(size=lambda w, z: setattr(w, "text_size", z))
        self.add_widget(lb)
        self.bind(on_release=lambda *a: panel.select(sid))

    def _u(self, *a):
        self._r.pos, self._r.size = self.pos, self.size
        self._ln.rectangle = (self.x + 1, self.y + 1, self.width - 2, self.height - 2)

    def set_sel(self, on):
        self._lc.rgba = (0.96, 0.82, 0.34, 1) if on else (0.6, 0.45, 0.25, 1)
        self._ln.width = 2.2 if on else 1.2


class SpellbookPanel(BasePanel):
    """Büyü Kitabı: element sekmeleri · büyü kartları · seçili büyünün ayrıntısı, geliştirmesi ve hızlı yuvası."""

    def __init__(self, screen, el=None, **kw):
        kw.setdefault("size_hint", (0.94, 0.94))
        super().__init__(screen, **kw)
        g = self.game
        self.el = el or next((SPELLS[s][0] for s in g.spells), "fire")
        self.sel = None
        self.root_box.add_widget(title_label("Büyü Kitabı"))
        self.head = Label(text="", markup=True, font_size=sp(13), color=TEXT_LIGHT, size_hint_y=None, height=dp(24))
        self.root_box.add_widget(self.head)
        tabs = GridLayout(cols=8, size_hint_y=None, height=dp(46), spacing=dp(4))
        self.tab_btns = {}
        for e in EL_ORDER:
            b = flat_button(ELEMENTS[e][0], style="wood", font_size=sp(13))
            b.bind(on_release=lambda w, e=e: self.show(e))
            tabs.add_widget(b)
            self.tab_btns[e] = b
        self.root_box.add_widget(tabs)
        body = BoxLayout(spacing=dp(10))
        sv = ScrollView(size_hint_x=0.52, bar_width=dp(4))
        self.list = GridLayout(cols=1, size_hint_y=None, spacing=dp(5))
        self.list.bind(minimum_height=self.list.setter("height"))
        sv.add_widget(self.list)
        body.add_widget(sv)
        self.detail = BoxLayout(orientation="vertical", size_hint_x=0.48, spacing=dp(6))
        body.add_widget(self.detail)
        self.root_box.add_widget(body)
        self.root_box.add_widget(self.close_row())
        self.show(self.el)

    def show(self, el):
        self.el = el
        for e, b in self.tab_btns.items():
            b.background_normal = b.background_normal.replace("ui_btn.png", "ui_btn_wood.png")
            b.color = (1, 0.85, 0.4, 1) if e == el else TEXT_LIGHT
        if self.sel is None or SPELLS[self.sel][0] != el:
            known = [s for s in SPELLS if SPELLS[s][0] == el and s in self.game.spells]
            self.sel = known[0] if known else next(s for s in SPELLS if SPELLS[s][0] == el)
        self.refresh()

    def select(self, sid):
        self.sel = sid
        self.refresh()

    def refresh(self):
        g = self.game
        el = self.el
        self.head.text = "Mana [b]%d/%d[/b] (+%.1f/sn)  ·  %s ustalığı: [b]%d[/b]  ·  Büyü gücü ×%.2f  ·  " \
                         "Bilinen büyü: %d/%d" % (g.mana, g.max_mana(), g.mana_regen(), ELEMENTS[el][0],
                                                  g.mastery(el), g.spell_power(el), len(g.spells), len(SPELLS))
        self.list.clear_widgets()
        self.cards = {}
        for sid in sorted((s for s in SPELLS if SPELLS[s][0] == el), key=lambda s: (SPELLS[s][3]["tier"], s)):
            c = SpellCard(self, sid)
            c.set_sel(sid == self.sel)
            self.list.add_widget(c)
            self.cards[sid] = c
        self._detail()

    def _detail(self):
        g = self.game
        sid = self.sel
        D = self.detail
        D.clear_widgets()
        el, nm, typ, d = SPELLS[sid]
        known = sid in g.spells
        lines = ["[b][size=%d]%s[/size][/b]  (%s · %s)" % (sp(18), nm, ELEMENTS[el][0], TYPE_NAMES[typ])]
        if d.get("dmg"):
            lines.append("Hasar: [b]%.0f[/b] %s" % (g.sv(sid, "dmg") * g.spell_power(el), DTYPES[el]))
        if d.get("heal"):
            lines.append("İyileştirme: [b]%.0f[/b]" % (g.sv(sid, "heal") * g.spell_power(el)))
        if d.get("ward"):
            lines.append("Kalkan: [b]%.0f[/b] hasar emer (%d sn)" % (g.sv(sid, "ward") * g.spell_power(el),
                                                                     g.sv(sid, "dur")))
        if d.get("buff") and typ != "ward":
            lines.append("Süre: [b]%d sn[/b]" % g.sv(sid, "dur"))
        if d.get("rng"):
            lines.append("Menzil: %d" % g.sv(sid, "rng"))
        if d.get("r"):
            lines.append("Etki alanı: %d" % g.sv(sid, "r"))
        lines.append("Mana: %d  ·  Bekleme: %.1f sn" % (g.sv(sid, "cost"), g.sv(sid, "cd")))
        if d.get("st"):
            lines.append("Etki: %s (%%%d)" % (STATUS[d["st"][0]]["name"], d["st"][1] * 100))
        if typ == "chain":
            lines.append("Sıçrama: %d hedef" % g.sv(sid, "jumps"))
        if known:
            s = g.spells[sid]
            nxt = XP_PER_LEVEL[s["lvl"]] if s["lvl"] < MAX_LEVEL else None
            lines.append("Seviye [b]%d/%d[/b]  ·  Kullanım %d%s" % (s["lvl"], MAX_LEVEL, s["xp"],
                                                                     " / %d" % nxt if nxt else " (en yüksek)"))
            if s["ups"]:
                lines.append("Geliştirmeler: " + ", ".join(UPGRADES[u][0] for u in s["ups"]))
        else:
            lines.append("[color=ffd27a]Henüz bilmiyorsun.[/color] " + LEARN_HINT % BOOK_NAMES[el])
        lb = Label(text="\n".join(lines), markup=True, color=TEXT_LIGHT, font_size=sp(13), halign="left",
                   valign="top")
        lb.bind(size=lambda w, z: setattr(w, "text_size", z))
        D.add_widget(lb)
        if known and g.spells[sid]["pending"] > 0:
            s = g.spells[sid]
            lvl = s["lvl"] - s["pending"] + 1
            D.add_widget(Label(text="[b]Geliştirme seç (%d. seviye):[/b] birini alırsın, diğeri gider." % lvl,
                               markup=True, color=(1, 0.85, 0.4, 1), font_size=sp(13), size_hint_y=None,
                               height=dp(26)))
            row = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(6))
            self.up_btns = {}
            for u in upgrade_choices(sid, lvl):
                b = flat_button(UPGRADES[u][0], style="green", font_size=sp(13))
                b.bind(on_release=lambda w, u=u: self._up(u))
                row.add_widget(b)
                self.up_btns[u] = b
            D.add_widget(row)
        if known:
            D.add_widget(Label(text="Hızlı yuvaya ata (dokununca HUD'dan tek dokunuşla kullanılır):",
                               color=TEXT_LIGHT, font_size=sp(12), size_hint_y=None, height=dp(22)))
            row = BoxLayout(size_hint_y=None, height=dp(46), spacing=dp(6))
            self.slot_btns = []
            for i in range(QUICK_SLOTS):
                cur = g.quick[i]
                txt = "%d: %s" % (i + 1, SPELLS[cur][1] if cur else "boş")
                b = flat_button(txt, style="green" if cur == sid else "wood", font_size=sp(12))
                b.bind(on_release=lambda w, i=i: self._assign(i))
                row.add_widget(b)
                self.slot_btns.append(b)
            D.add_widget(row)

    def _up(self, u):
        self.game.choose_upgrade(self.sel, u)
        self.refresh()

    def _assign(self, i):
        g = self.game
        g.set_quick(i, None if g.quick[i] == self.sel else self.sel)
        self.refresh()
