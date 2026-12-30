"""v1.0.0.3.4 Yetenek Ağacı penceresi: solda üç dal, sağda dalın yetenekleri (kademe ve Öğren düğmesi)."""
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label

from game.skills import BRANCHES, SKILLS, max_rank, xp_for
from ui.sidepanel import SidePanel, note
from ui.theme import IconButton, CREAM


class SkillPanel(SidePanel):
    TITLE = "Yetenek Ağacı"
    TABS = BRANCHES
    SEARCH = False

    def __init__(self, screen, **kw):
        self.screen = screen
        self.game = screen.game
        super().__init__(**kw)
        self.show(BRANCHES[0][0])

    def build_tab(self, key, add):
        g = self.game
        lv = g.skill_level()
        xp = g._skills()["xp"]
        add(note("[b]Seviye %d[/b]  ·  Deneyim %d / %d  ·  Yetenek puanı: [b]%d[/b]" % (
            lv, int(xp), xp_for(lv + 1), g.skill_points())))
        for sid, sk in SKILLS.items():
            if sk["b"] != key or (sid == "arcane" and g.mode == "easy"):
                continue
            r = g.skill_rank(sid)
            row = BoxLayout(size_hint_y=None, height=dp(66), spacing=dp(10), padding=(dp(6), dp(4)))
            txt = Label(text="[b]%s[/b]  [color=f0c860]%d/%d[/color]\n[size=%d]%s[/size]" % (
                sk["name"], r, max_rank(sid), int(sp(13)), sk["desc"]), markup=True, color=CREAM, halign="left",
                valign="middle")
            txt.bind(size=lambda l, s_: setattr(l, "text_size", s_))
            row.add_widget(txt)
            can = r < max_rank(sid) and g.skill_points() > 0
            b = IconButton("sparkle", "Öğren" if r < max_rank(sid) else "Tamam", kind="green" if can else "wood",
                           size_hint_x=None, width=dp(130))
            b.bind(on_release=lambda btn, s_=sid: (g.learn_skill(s_), self.refresh()))
            row.add_widget(b)
            add(row)
        add(note("Deneyim üretmekten, toplamaktan, avlanmaktan ve yemek pişirmekten gelir. Her seviye 1 puan verir.",
                 ))
