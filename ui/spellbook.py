"""v1.1.0 Büyü Kitabı penceresi: solda 8 element okulu + Hızlı Yuvalar + Element Tepkileri; sağda okulun büyüleri
(öğrenilmiş/kilitli, seviye, mana, bekleme, öğrenme kaynakları), yuvaya yerleştirme, araştırma ve okul gelişim ağacı.
Açmak için: screen.open_panel(SpellBookPanel(screen)). Büyü öğrenme ekranı ve büyü yetenek ağacı da buradadır."""
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label

from game.v110 import spells as SP
from game.v110 import combos as CB
from ui.sidepanel import SidePanel, note, spacer
from ui.theme import IconButton, CREAM

TABS = tuple((k, d["name"], d["icon"]) for k, d in SP.SCHOOLS.items()) + (("slots", "Hızlı Yuvalar", "grid4"),
                                                                          ("combo", "Element Tepkileri", "sparkle"))
TIER = {1: "I", 2: "II", 3: "III"}


def _row(text, buttons=(), height=72):
    row = BoxLayout(size_hint_y=None, height=dp(height), spacing=dp(8), padding=(dp(6), dp(4)))
    lb = Label(text=text, markup=True, color=CREAM, halign="left", valign="middle", font_size=sp(14))
    lb.bind(size=lambda l, s_: setattr(l, "text_size", s_))
    row.add_widget(lb)
    for b in buttons:
        row.add_widget(b)
    row.search_text = text
    return row


def _btn(icon, text, cb, ok=True, w=118):
    b = IconButton(icon, text, kind="green" if ok else "wood", size_hint_x=None, width=dp(w))
    if ok:
        b.bind(on_release=lambda *a: cb())
    return b


class SpellBookPanel(SidePanel):
    TITLE = "Büyü Kitabı"
    TABS = TABS
    SEARCH = True

    def __init__(self, screen, **kw):
        self.screen = screen
        self.game = screen.game
        super().__init__(**kw)
        self.show(TABS[0][0])

    def _do(self, fn, *a):
        fn(*a)
        self.refresh()

    def build_tab(self, key, add):
        g = self.game
        if key == "slots":
            return self._slots(add)
        if key == "combo":
            add(note("Bir hedefteki durum etkisi ile gelen element birleşince tepki oluşur. Her tepki aynı hedefte "
                     "2.5 sn'de bir kez çalışır, çarpanlar en fazla 2 katına çıkar."))
            for r in CB.describe():
                add(_row(r, height=40))
            return
        sc = key
        lv = g.school_level(sc)
        p = g.player
        add(note("[b]%s seviyesi %d[/b]  ·  Mana %d/%d  ·  Yetenek puanı: [b]%d[/b]\n%s" % (
            SP.SCHOOLS[sc]["name"], lv, int(getattr(p, "mana", 0)), int(getattr(p, "max_mana", 100)),
            g.skill_points(), SP.SCHOOLS[sc]["desc"])))
        for sid in SP.spells_of(sc):
            d = SP.SPELLS[sid]
            st = g.spell_stats(sid)
            known = g.knows_spell(sid)
            need = SP.TIER_SCHOOL_LEVEL[d["tier"]]
            head = "[b]%s[/b] [color=f0c860]%s[/color]" % (d["name"], TIER[d["tier"]])
            if known:
                head += "  Sv %d/%d" % (g.spell_level(sid), SP.MAX_SPELL_LEVEL)
            elif lv < need:
                head += "  [color=d07070]Okul seviyesi %d gerekli[/color]" % need
            else:
                head += "  [color=a0d080]Öğrenilebilir[/color]"
            info = "%s\n[size=%d]Mana %d · Bekleme %.1f sn%s · Kaynak: %s[/size]" % (
                d["desc"], int(sp(12)), int(st["cost"] + 0.99), st["cd"],
                (" · Hasar %d" % st["dmg"]) if st["dmg"] else "",
                ", ".join(SP.SRC_NAMES[s_] for s_ in d["src"][:4]))
            btns = []
            if known:
                slot = g.spellbook["slots"].index(sid) if sid in g.spellbook["slots"] else -1
                nxt = (slot + 1) % SP.QUICK_SLOTS
                btns.append(_btn("grid4", "Yuva %d" % (slot + 1) if slot >= 0 else "Yuvaya Koy",
                                 lambda s_=sid, n=nxt: self._do(g.set_spell_slot, s_, n)))
                btns.append(_btn("sparkle", "Kullan", lambda s_=sid: (g.cast_spell(sid=s_), self.dismiss()),
                                 ok=g.spell_cd(sid) <= 0, w=100))
            elif lv >= need:
                busy = bool(g.spellbook.get("research"))
                cost = g.research_cost(sid)
                lbl = "Araştır"
                btns.append(_btn("book", lbl, lambda s_=sid: self._do(g.start_research, s_), ok=not busy))
                info += "\n[size=%d]Araştırma: %s (Büyü Masası)[/size]" % (int(sp(12)), ", ".join(
                    "%d %s" % (n, g_item_name(i)) for i, n in cost.items()))
            add(_row(head + "\n" + info, btns, height=96))
        r = g.spellbook.get("research")
        if r:
            add(note("Araştırma sürüyor: [b]%s[/b] (%d sn)" % (SP.SPELLS[r[0]]["name"], int(r[1]) + 1)))
        add(spacer(6))
        add(note("[b]Gelişim Ağacı[/b] — her kademede iki seçenekten birini al (diğeri kilitlenir)."))
        for tier in range(1, 5):
            for opt in (0, 1):
                nd = SP.TREE[sc][tier - 1][opt]
                stt = g.tree_status(sc, tier, opt)
                lab = {"taken": "Alındı", "locked": "Kilitli", "level": "Sv %d" % SP.TREE_TIER_LEVEL[tier - 1],
                       "prev": "Önce %d" % (tier - 1), "points": "Puan yok", "ok": "Al (1 puan)"}[stt]
                add(_row("[b]%d%s · %s[/b]\n%s" % (tier, "AB"[opt], nd["name"], nd["desc"]),
                         [_btn("check" if stt == "taken" else "sparkle", lab,
                               lambda t_=tier, o=opt: self._do(g.learn_tree_node, sc, t_, o), ok=stt == "ok",
                               w=130)], height=58))
        add(_row("Ağacı sıfırla (Büyü Masası, düğüm başına 20 sikke)",
                 [_btn("reload", "Sıfırla", lambda: self._do(g.reset_school_tree, sc), w=120)], height=50))

    def _slots(self, add):
        g = self.game
        b = g.spellbook
        add(note("Savaşta Büyü düğmesi seçili yuvadaki büyüyü kullanır. Yuvalar arasında Büyü düğmesinin yanındaki "
                 "küçük düğmelerle geçilir."))
        for i in range(SP.QUICK_SLOTS):
            sid = b["slots"][i]
            name = SP.SPELLS[sid]["name"] if sid else "Boş"
            btns = [_btn("check", "Seçili" if b["active"] == i else "Seç", lambda i_=i: self._do(g.select_spell, i_),
                         ok=b["active"] != i, w=100)]
            if sid:
                btns.append(_btn("trash", "Boşalt", lambda i_=i: self._do(g.set_spell_slot, None, i_), w=110))
            add(_row("[b]Yuva %d[/b]: %s" % (i + 1, name), btns, height=56))
        known = [s for s in SP.SPELLS if g.knows_spell(s)]
        add(note("Öğrenilmiş büyüler: %d / %d · Koleksiyon: %d kitap ve parşömen" % (
            len(known), len(SP.SPELLS), len(b.get("collection", [])))))


def g_item_name(iid):
    from game.items import ITEMS
    return ITEMS.get(iid, {}).get("name", iid)
