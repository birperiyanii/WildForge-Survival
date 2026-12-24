"""v1.1.0 Ekipman Geliştirme penceresi: silah/zırh/kalkan istatistikleri, karşılaştırma, geliştirme (seviye, malzeme,
element, kristal yerleştirme, özel özellik, kalite, nitelik seçimi), rün yerleştirme/sökme, rün birleştirme ve
savunma özeti (dirençler, set bonusları, ağırlık, blok kapasitesi).
Açmak için: screen.open_panel(GearBenchPanel(screen)). İstasyon gerektiren işlemler düğmede belirtilir."""
from kivy.metrics import dp, sp
from kivy.uix.label import Label

from game.items import ITEMS
from game.equipment import TRAITS, SLOT_NAMES, upgrade_options, meta_of, upgrade_cost
from game.v110 import runes as R
from game.v110 import elements as E
from game.v110 import gear as G
from ui.sidepanel import SidePanel, note
from ui.spellbook import _row, _btn
from ui.theme import CREAM

STATE = {"ok": "", "station": "İstasyon gerekli", "materials": "Malzeme eksik", "max": "En yüksek",
         "invalid": "Uygun değil", "locked": "Sv3 + Nadir gerekli", "done": "Açıldı"}
ELEM_CYCLE = tuple(e for e in E.ELEMS if e in G.INFUSE_COST)


def _cost(c):
    return ", ".join("%d %s" % (n, ITEMS.get(i, {}).get("name", i)) for i, n in (c or {}).items())


class GearBenchPanel(SidePanel):
    TITLE = "Ekipman ve Geliştirme"
    TABS = (("weapon", "Silahlar", "sword"), ("armor", "Zırhlar", "helmet"), ("shield", "Kalkanlar", "shield"),
            ("runes", "Rünler", "sparkle"), ("summary", "Savunma ve Setler", "chart"))
    SEARCH = True

    def __init__(self, screen, **kw):
        self.screen = screen
        self.game = screen.game
        self.sel = None
        self.elem_i = 0
        super().__init__(**kw)
        self.show("weapon")

    def _do(self, fn, *a):
        fn(*a)
        self.refresh()

    def _items(self, kind):
        g = self.game
        out = []
        for s, it in g.equipment.items():
            if it and it[0] in ITEMS and R.gear_kind(ITEMS[it[0]]) == kind:
                out.append((("eq", s), it, "Kuşanılı: %s" % SLOT_NAMES.get(s, s)))
        for i, it in enumerate(g.inventory.slots):
            if it and it[0] in ITEMS and R.gear_kind(ITEMS[it[0]]) == kind:
                out.append((("inv", i), it, "Çanta %d" % (i + 1)))
        return out

    def _equipped_same(self, it):
        g = self.game
        info = ITEMS[it[0]]
        if info.get("cat") == "weapon":
            w, s = g.weapon()
            return s if s is not None and s is not it else None
        e = g.equipment.get(info.get("slot"))
        return e if e is not it else None

    def build_tab(self, key, add):
        g = self.game
        if key == "summary":
            return self._summary(add)
        if key == "runes":
            return self._runes(add)
        items = self._items(key)
        if not items:
            add(note("Bu türden eşyan yok."))
            return
        for where, it, place in items:
            info = ITEMS[it[0]]
            card = g.item_card(it)
            txt = "[b]%s[/b]  [color=b0a080]%s[/color]\n[size=%d]%s[/size]" % (
                info["name"], place, int(sp(12)), " · ".join("%s: %s" % r for r in card[:9]))
            sel = self.sel == where
            add(_row(txt, [_btn("eye", "Kapat" if sel else "Geliştir", lambda w=where: self._pick(w), w=118)],
                     height=92))
            if sel:
                self._detail(where, it, add)

    def _pick(self, where):
        self.sel = None if self.sel == where else where
        self.refresh()

    def _detail(self, where, it, add):
        g = self.game
        info = ITEMS[it[0]]
        meta = meta_of(it)
        other = self._equipped_same(it)
        if other:
            rows = g.compare_items(it, other)
            add(note("[b]Karşılaştırma[/b] (bu / kuşanılı %s)\n%s" % (ITEMS[other[0]]["name"], "\n".join(
                "%s: [color=ffffff]%s[/color]  |  %s" % r for r in rows[:10]))))
        for op, name, state, cost in g.gear_options(where):
            if op == "level":
                if state == "ok":
                    for tr in upgrade_options(it[0], meta or {"lvl": 0}):
                        add(_row("Seviye yükselt: [b]%s[/b] (%s)\n[size=%d]%s[/size]" % (
                            TRAITS[tr]["name"], TRAITS[tr]["desc"], int(sp(12)),
                            _cost(upgrade_cost(it[0], meta or {"lvl": 0}))),
                            [_btn("anvil", "Seç", lambda t_=tr: self._do(g.upgrade, where, t_), w=100)], height=60))
                else:
                    add(_row("Seviye yükselt (Örs): %s" % STATE.get(state, state), height=40))
                continue
            if op == "infuse":
                el = ELEM_CYCLE[self.elem_i % len(ELEM_CYCLE)]
                c = dict(G.INFUSE_COST[el])
                c["refined_crystal"] = c.get("refined_crystal", 0) + 1
                add(_row("Element kazandır: [b]%s[/b]%s\n[size=%d]%s[/size]" % (
                    E.TYPE_NAMES[el], "  (şu an %s)" % E.TYPE_NAMES[meta["el"]] if meta.get("el") else "",
                    int(sp(12)), _cost(c)),
                    [_btn("reload", "Değiştir", lambda: self._cycle(), w=110),
                     _btn("sparkle", "Uygula", lambda e=el: self._do(g.gear_infuse, where, e), ok=state == "ok",
                          w=100)], height=60))
                continue
            if op == "special" and state == "ok":
                for sid, nm, desc in g.special_options(where):
                    add(_row("Özel özellik: [b]%s[/b] — %s\n[size=%d]%s[/size]" % (nm, desc, int(sp(12)),
                                                                                  _cost(cost)),
                             [_btn("sparkle", "Aç", lambda s_=sid: self._do(g.gear_unlock_special, where, s_),
                                   w=90)], height=60))
                continue
            fn = {"material": g.gear_material_upgrade, "socket": g.gear_add_socket,
                  "quality": g.gear_quality_up}.get(op)
            add(_row("%s\n[size=%d]%s %s[/size]" % (name, int(sp(12)), _cost(cost), STATE.get(state, "")),
                     [_btn("anvil", "Uygula", lambda f=fn: self._do(f, where), ok=state == "ok" and fn is not None,
                           w=100)], height=56))
        if meta.get("pick"):
            for tr in upgrade_options(it[0], meta, 4):
                add(_row("Yeni nitelik hakkı: [b]%s[/b] (%s)" % (TRAITS[tr]["name"], TRAITS[tr]["desc"]),
                         [_btn("check", "Seç", lambda t_=tr: self._do(g.gear_pick_trait, where, t_), w=90)],
                         height=50))
        n = R.sockets(info, meta)
        runes = meta.get("runes", [])
        add(note("[b]Rün yuvaları %d/%d[/b]" % (len(runes), n)))
        for k, rid in enumerate(runes):
            add(_row(ITEMS[rid]["name"], [_btn("trash", "Sök", lambda k_=k: self._do(g.rune_remove, where, k_),
                                                w=90)], height=44))
        if len(runes) < n:
            for i, s in enumerate(g.inventory.slots):
                if s and R.parse_rune(s[0]):
                    why = R.can_socket(info, meta or {"r": info.get("rarity", 0)}, s[0])
                    add(_row("%s — %s" % (ITEMS[s[0]]["name"], "takılabilir" if why == "ok" else R.REASONS[why]),
                             [_btn("sparkle", "Tak", lambda i_=i: self._do(g.rune_socket, where, i_), ok=why == "ok",
                                   w=90)], height=44))

    def _cycle(self):
        self.elem_i += 1
        self.refresh()

    def _runes(self, add):
        g = self.game
        add(note("Boş Rün Taşı ve rünler Kristal İşleme Masası'nda üretilir. Aynı türden 3 rün bir üst kademeye "
                 "birleştirilir. Bir eşyaya aynı rün bir kez, silaha tek element rünü takılır."))
        for rtype, rd in R.RUNES.items():
            for tier in (1, 2):
                c = R.combine_cost(rtype, tier)
                have = g.inventory.count(R.rune_item(rtype, tier))
                add(_row("[b]%s %s → %s[/b]  (elinde %d)\n[size=%d]%s[/size]" % (
                    rd["name"], R.TIER_NAMES[tier - 1], R.TIER_NAMES[tier], have, int(sp(12)), _cost(c)),
                    [_btn("sparkle", "Birleştir", lambda r_=rtype, t_=tier: self._do(g.rune_combine, r_, t_),
                          ok=have >= 3, w=120)], height=56))

    def _summary(self, add):
        g = self.game
        s = g.defense_summary()
        w, cap = s["weight"]
        gd, gm = s["guard"]
        add(note("[b]Savunma[/b] %.1f  ·  [b]Ağırlık[/b] %d / %d%s  ·  [b]Blok kapasitesi[/b] %d / %d  ·  "
                 "[b]Hareket[/b] %+d%%" % (s["def"], w, cap, " (fazla yük: yavaşlarsın)" if w > cap else "", gd, gm,
                                           int(s["move"] * 100))))
        rows = [(E.RES_NAMES[k], v) for k, v in s["res"].items()]
        add(note("[b]Dirençler[/b] (en çok %%%d)\n%s" % (int(E.RES_CAP * 100), "  ·  ".join(
            "%s %%%d" % (n, int(v * 100)) for n, v in rows))))
        if not s["sets"]:
            add(note("Kuşanılı set bonusu yok. Aynı malzemeden ya da aynı zırh sınıfından parçalar set bonusu verir."))
        from game.v110.arms import SET_BONUSES
        names = {"head": "Baş", "chest": "Gövde", "hands": "Eller", "legs": "Bacaklar", "feet": "Ayaklar"}
        for sid, nm, n, active, tiers, missing in s["sets"]:
            sb = SET_BONUSES[sid]
            parts = []
            for t in tiers:
                fx = ", ".join("%s %s" % (E.RES_NAMES.get(k, k), ("%%%d" % int(v * 100)) if abs(v) < 1 else int(v))
                               for k, v in sb["tiers"][t].items())
                parts.append("[color=%s]%d parça: %s[/color]" % ("a0e080" if t in active else "908070", t, fx))
            add(note("[b]%s[/b] %d/5 — %s\n%s\nEksik: %s" % (nm, n, sb["desc"], "\n".join(parts),
                                                           ", ".join(names[m] for m in missing) or "yok")))
