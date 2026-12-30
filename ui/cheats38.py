"""v1.0.0.3.8 Hileler penceresi (Duraklat > Hileler). Solda bölümler, sağda içerik (SidePanel).

Genel: dünyada açık hileler ve (Yaratıcı modda) Yaratıcı Araçlar. Öteki bölümler: her ölüm sebebi ve ölümcül
olmayan her durum için ayrı satır; satırda 5 kademe: Kapalı, Hafif, Normal, Zor, Ölümcül. Yalnız dünya oluşturulurken
"Hileler aktif" seçildiyse açılır (değilse düğme pasiftir)."""

from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label

from game import v1038_causes as CL
from .sidepanel import SidePanel, note
from .theme import IconButton, CREAM


class CheatsPanel(SidePanel):
    TITLE = "Hileler"
    TABS = (("general", "Genel", "sparkle"),) + tuple((gid, name, icon) for gid, name, icon in CL.GROUPS)
    SEARCH = True
    MENU_W = 0.3

    def __init__(self, screen, **kw):
        self.screen = screen
        self.game = screen.game
        self.lv_btns = {}
        super().__init__(**kw)
        self.show("general")

    def build_tab(self, key, add):
        g = self.game
        if key == "general":
            from game.modes import CHEAT_KEYS
            names = {"keep_inventory": "Envanteri koru", "corpse_recover": "Cesetten eşyaları geri alma"}
            names["ground_edit"] = "Zemini kazma ve yükseltme"
            on = [names.get(k, k) for k in CHEAT_KEYS + ("ground_edit",) if (g.options or {}).get(k) in ("on", True)]
            add(note("Bu dünyada hileler açık. Açık hileler: [b]%s[/b]." % (", ".join(on) or "yok")))
            add(note("Soldaki bölümlerden her ölüm sebebi ve durum için bir kademe seç: [b]Kapalı[/b] hiç etki "
                     "etmez, [b]Hafif[/b] yarı, [b]Normal[/b] şimdiki gibi, [b]Zor[/b] 1,5 kat, [b]Ölümcül[/b] 2 kat."))
            add(self._ground_row())
            if g.mode == "creative" or g.rules.get("creative"):
                b = IconButton("hammer", "Yaratıcı Araçlar", kind="green", size_hint_y=None, height=dp(48))
                b.bind(on_release=lambda *a: self._creative_tools())
                self.btn_creative = b
                add(b)
            b2 = IconButton("reload", "Hepsini Normal Yap", kind="wood", size_hint_y=None, height=dp(48))
            b2.bind(on_release=lambda *a: self._reset_all())
            self.btn_reset = b2
            add(b2)
            return
        for rid, name, grp in CL.ROWS:
            if grp == key and rid not in (g.rules.get("off_causes") or ()):
                add(self._row(rid, name))

    def _ground_row(self):
        """1.0.0.4.4 (kullanıcı): zemini kazmak ve yüzeye zemin bloğu eklemek kapalı gelir, buradan açılır."""
        from game.v1044 import ground44 as GE
        g = self.game
        name = "Zemini kazma ve yükseltme"
        row = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(5))
        row.search_text = name + " kürek toprak blok"
        lb = Label(text=name, color=CREAM, bold=True, font_size=sp(14), halign="left", valign="middle")
        lb.bind(size=lambda l, s_: setattr(l, "text_size", s_))
        row.add_widget(lb)
        self.ground_btns = {}

        def pick(v):
            if getattr(g, "is_client", False):
                g.msg("Bunu yalnız dünyanın sahibi değiştirebilir.", 2)
                return
            GE.set_on(g, v)
            for q, b in self.ground_btns.items():
                b.restyle("green" if q == GE.on(g) else "wood")
            g.msg("Zemini kazma ve yükseltme %s." % ("açık" if GE.on(g) else "kapalı"), 1.8)
        for v, t in ((False, "Kapalı"), (True, "Açık")):
            b = IconButton("", t, kind="green" if v == GE.on(g) else "wood", size_hint_x=None, width=dp(104))
            b.bind(on_release=lambda btn, v=v: pick(v))
            row.add_widget(b)
            self.ground_btns[v] = b
        return row

    def _row(self, rid, name):
        row = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(5))
        row.search_text = name
        lb = Label(text=name, color=CREAM, bold=True, font_size=sp(14), size_hint_x=None, width=dp(150),
                   halign="left", valign="middle")
        lb.bind(size=lambda l, s_: setattr(l, "text_size", s_))
        row.add_widget(lb)
        cur = CL.level(self.game, rid)
        btns = {}
        for lv, lname, _f in CL.LEVELS:
            b = IconButton("", lname, kind="green" if lv == cur else ("red" if lv == "off" and lv == cur else "wood"))
            b.font_scale = 0.8
            b.bind(on_release=lambda btn, r=rid, v=lv: self._pick(r, v))
            row.add_widget(b)
            btns[lv] = b
        self.lv_btns[rid] = btns
        return row

    def _pick(self, rid, lv):
        g = self.game
        CL.set_level(g, rid, lv)
        for v, b in self.lv_btns.get(rid, {}).items():
            b.restyle("green" if v == lv else "wood")
        g.msg("%s: %s" % (CL.ROW_NAMES[rid], dict((k, n) for k, n, _f in CL.LEVELS)[lv]), 1.6)

    def _reset_all(self):
        g = self.game
        for rid in CL.ROW_NAMES:
            CL.set_level(g, rid, "normal")
        g.msg("Bütün ölüm sebepleri ve durumlar Normal kademeye döndü.", 2.2)

    def _creative_tools(self):
        scr = self.screen
        if hasattr(scr, "open_creative"):
            from kivy.clock import Clock
            Clock.schedule_once(lambda dt: scr.open_creative("tools"), 0.05)
