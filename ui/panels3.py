"""v0.3.0 pencereleri: Ekipman (kuşanma, değerler) ve Geliştir / Tamir (örs, deri, kristal masası)."""

from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView

from game.equipment import (EQUIP_SLOTS, SLOT_NAMES, RARITY, TRAITS, meta_of, upgrade_options, upgrade_cost,
                            max_level, weapon_stats, armor_value, POTIONS)
from game.items import ITEMS
from .hud import flat_button, SlotView, TEXT_LIGHT
from .panels import BasePanel, title_label


def rar_color(slot):
    c = RARITY[meta_of(slot).get("r", ITEMS[slot[0]].get("rarity", 0))]["color"]
    return "%02x%02x%02x" % tuple(int(v * 255) for v in c)


def gear_name(slot):
    m = meta_of(slot)
    lvl = m.get("lvl", 0)
    return "[color=%s]%s%s[/color]" % (rar_color(slot), ITEMS[slot[0]]["name"], " +%d" % lvl if lvl else "")


class EquipPanel(BasePanel):
    """Kuşanılan zırh, kalkan ve takılar; envanterden kuşanma; değer özeti."""

    def __init__(self, screen, **kw):
        super().__init__(screen, **kw)
        self.root_box.add_widget(title_label("Ekipman"))
        body = BoxLayout(spacing=dp(10))
        left = BoxLayout(orientation="vertical", size_hint_x=0.46, spacing=dp(4))
        self.grid = GridLayout(cols=4, spacing=dp(4), size_hint_y=None)
        self.grid.bind(minimum_height=self.grid.setter("height"))
        left.add_widget(self.grid)
        self.stats = Label(markup=True, font_size=sp(13), color=TEXT_LIGHT, halign="left", valign="top")
        self.stats.bind(size=lambda l, s: setattr(l, "text_size", s))
        left.add_widget(self.stats)
        body.add_widget(left)
        right = BoxLayout(orientation="vertical", spacing=dp(4))
        right.add_widget(Label(text="[b]Kuşanılabilir eşyalar[/b] (dokun: kuşan)", markup=True, size_hint_y=None,
                               height=dp(22), font_size=sp(13), color=TEXT_LIGHT))
        sv = ScrollView()
        self.list = GridLayout(cols=1, spacing=dp(4), size_hint_y=None)
        self.list.bind(minimum_height=self.list.setter("height"))
        sv.add_widget(self.list)
        right.add_widget(sv)
        body.add_widget(right)
        self.root_box.add_widget(body)
        self.root_box.add_widget(self.close_row())
        self.refresh()

    def refresh(self):
        g = self.game
        sp_ = self.screen.sprites
        self.grid.clear_widgets()
        for s in EQUIP_SLOTS:
            box = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(74))
            sv = SlotView(sp_, size_hint=(1, None), height=dp(54))
            sv.set(g.equipment[s])
            sv.bind(on_release=lambda w, s=s: self._unequip(s))
            box.add_widget(sv)
            box.add_widget(Label(text=SLOT_NAMES[s], font_size=sp(11), size_hint_y=None, height=dp(18),
                                 color=TEXT_LIGHT))
            self.grid.add_widget(box)
        st = g.attack_stats()
        res = []
        for k, nm in (("res_cold", "Soğuk"), ("res_heat", "Sıcak"), ("res_poison", "Zehir"), ("res_fall", "Çökme")):
            v = g.resist(k)
            if v > 0:
                res.append("%s %%%d" % (nm, v * 100))
        buffs = ["%s (%d sn)" % (k, v[1]) for k, v in g.buffs.items()]
        sh = g.equipment.get("offhand")
        from game.combat_ext import RES_NAMES, DTYPES, set_bonuses, SHIELD_SPECIALS   # v1.1.0
        el = ["%s %+d%%" % (RES_NAMES[k].split()[0], v * 100) for k, v in g.resist_table().items() if abs(v) >= 0.005]
        bon, cnt = set_bonuses(g.equipment)
        sets = [b[1] for b in bon] + ["%s %d/5" % (m, n) for m, n in cnt.items() if 2 <= n < 5]
        wpn, _ws = g.weapon()
        shs = ""
        if sh:
            si = ITEMS[sh[0]]
            shs = "%%%d engelleme, kapasite %%%d%s%s" % (si["block"] * 100, si.get("cap", 0.2) * 100,
                                                         (" · " + SHIELD_SPECIALS.get(si.get("special"), ""))
                                                         if si.get("special") else "",
                                                         "  [color=ff9a88](iki elli silahla kullanılamaz)[/color]"
                                                         if g.two_handed() else "")
        self.stats.text = ("[b]Saldırı:[/b] %.1f %s  ·  [b]Kritik:[/b] %%%d ×%.1f  ·  [b]Hız:[/b] %.2f sn\n"
                           "[b]Savunma:[/b] %.1f  (fiziksel hasar ×%.2f)\n"
                           "[b]Kalkan:[/b] %s\n[b]Direnç:[/b] %s\n[b]Element direnci:[/b] %s\n"
                           "[b]Set bonusu:[/b] %s\n[b]Yük:[/b] %.1f kg  ·  [b]Hareket:[/b] %+d%%\n"
                           "[b]İksirler:[/b] %s") % (
            st["damage"], DTYPES.get(st.get("dtype"), "") if wpn else "", st["crit"] * 100,
            st.get("crit_mult", 1.8), st["cd"], g.defense(), 100.0 / (100 + 4 * g.defense()),
            shs or "yok", ", ".join(res) or "yok", ", ".join(el) or "yok", "; ".join(sets) or "yok",
            g.gear_weight(), g.move_bonus() * 100, ", ".join(buffs) or "yok")
        self.list.clear_widgets()
        for i, s in enumerate(g.inventory.slots):
            if not s or ITEMS[s[0]]["cat"] not in ("armor", "accessory"):
                continue
            row = BoxLayout(size_hint_y=None, height=dp(52), spacing=dp(6))
            sv = SlotView(sp_, size_hint_x=None, width=dp(48))
            sv.set(s)
            row.add_widget(sv)
            info = ITEMS[s[0]]
            val = ("Savunma %.1f" % armor_value(s[0], meta_of(s))) if info["cat"] == "armor" else info["desc"]
            lb = Label(text="%s\n[size=12sp]%s[/size]" % (gear_name(s), val), markup=True, font_size=sp(13),
                       halign="left", valign="middle", color=TEXT_LIGHT)
            lb.bind(size=lambda l, z: setattr(l, "text_size", z))
            row.add_widget(lb)
            b = flat_button("Kuşan", size_hint_x=None, width=dp(84), font_size=sp(13))
            b.bind(on_release=lambda w, i=i: self._equip(i))
            row.add_widget(b)
            self.list.add_widget(row)
        if not self.list.children:
            self.list.add_widget(Label(text="Zırh, kalkan ya da takı yok. Zırh Tezgâhı ve Mücevher Tezgâhı'nda üret.",
                                       size_hint_y=None, height=dp(40), font_size=sp(12), color=(0.8, 0.8, 0.8, 1)))

    def _equip(self, i):
        self.game.equip(i)
        self.refresh()

    def _unequip(self, s):
        self.game.unequip(s)
        self.refresh()


class ForgePanel(BasePanel):
    """Ekipman geliştirme (nitelik seçimi) ve tamir."""

    def __init__(self, screen, station, **kw):
        super().__init__(screen, **kw)
        self.station = station
        self.choose = None
        self.root_box.add_widget(title_label("Geliştir ve Tamir Et"))
        self.info = Label(markup=True, font_size=sp(12), size_hint_y=None, height=dp(22), color=TEXT_LIGHT)
        self.root_box.add_widget(self.info)
        sv = ScrollView()
        self.list = GridLayout(cols=1, spacing=dp(5), size_hint_y=None)
        self.list.bind(minimum_height=self.list.setter("height"))
        sv.add_widget(self.list)
        self.root_box.add_widget(sv)
        self.root_box.add_widget(self.close_row())
        self.refresh()

    def _gear(self):
        g = self.game
        out = []
        for i, s in enumerate(g.inventory.slots):
            if s and ITEMS[s[0]].get("durability") and ITEMS[s[0]].get("repair") is not None and \
                    ITEMS[s[0]]["cat"] in ("weapon", "armor", "tool"):
                out.append((("inv", i), s))
        for k, s in g.equipment.items():
            if s and ITEMS[s[0]].get("durability"):
                out.append((("eq", k), s))
        return out

    def refresh(self):
        g = self.game
        self.list.clear_widgets()
        self.info.text = "Geliştirme: Örs yanında, malzeme + kömür. Her seviyede 3 nitelikten [b]birini[/b] seçersin."
        for where, s in self._gear():
            meta = meta_of(s)
            md = meta.get("md") or ITEMS[s[0]]["durability"]
            row = BoxLayout(size_hint_y=None, height=dp(56), spacing=dp(6))
            sv = SlotView(self.screen.sprites, size_hint_x=None, width=dp(50))
            sv.set(s)
            row.add_widget(sv)
            tr = ", ".join("%s +%g" % (TRAITS[t]["name"], v) for t, v in meta.get("tr", {}).items())
            lb = Label(text="%s  [size=12sp]%d/%d %s[/size]\n[size=11sp]%s[/size]" % (
                gear_name(s), s[2], md, "(kuşanılı)" if where[0] == "eq" else "", tr or "nitelik yok"),
                markup=True, font_size=sp(13), halign="left", valign="middle", color=TEXT_LIGHT)
            lb.bind(size=lambda l, z: setattr(l, "text_size", z))
            row.add_widget(lb)
            st, cost = g.repair_status(where)
            rb = flat_button("Tamir" if st != "full" else "Sağlam", size_hint_x=None, width=dp(92), font_size=sp(12),
                             style="wood")
            if cost:
                rb.text = "Tamir\n[size=10sp]%s[/size]" % ", ".join("%d %s" % (n, ITEMS[i]["name"]) for i, n in cost.items())
                rb.markup = True
            rb.disabled = st != "ok"
            rb.bind(on_release=lambda w, wh=where: self._repair(wh))
            row.add_widget(rb)
            us = g.can_upgrade(where)
            lvl, mx = meta.get("lvl", 0), max_level(s[0], meta or {"r": 0})
            ub = flat_button("Geliştir %d/%d" % (lvl, mx), size_hint_x=None, width=dp(108), font_size=sp(12))
            ub.disabled = us != "ok"
            ub.bind(on_release=lambda w, wh=where: self._pick(wh))
            row.add_widget(ub)
            self.list.add_widget(row)
            if self.choose == where:
                opts = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(6), padding=(dp(56), 0, 0, 0))
                cost = upgrade_cost(s[0], meta)
                opts.add_widget(Label(text="[size=11sp]Bedel: %s[/size]" % ", ".join(
                    "%d %s" % (n, ITEMS[i]["name"]) for i, n in cost.items()), markup=True, color=TEXT_LIGHT,
                    size_hint_x=None, width=dp(150)))
                for t in upgrade_options(s[0], meta):
                    b = flat_button("%s\n[size=10sp]%s[/size]" % (TRAITS[t]["name"], TRAITS[t]["desc"]), markup=True,
                                    font_size=sp(12))
                    b.bind(on_release=lambda w, wh=where, t=t: self._upgrade(wh, t))
                    opts.add_widget(b)
                self.list.add_widget(opts)
        if not self.list.children:
            self.list.add_widget(Label(text="Tamir edilebilir ekipman yok.", size_hint_y=None, height=dp(40)))

    def _pick(self, where):
        self.choose = None if self.choose == where else where
        self.refresh()

    def _upgrade(self, where, t):
        self.game.upgrade(where, t)
        self.choose = None
        self.refresh()

    def _repair(self, where):
        self.game.repair(where)
        self.refresh()
