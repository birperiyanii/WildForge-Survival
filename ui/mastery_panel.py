"""v1.1.0 Savaş Uzmanlığı penceresi: 9 dal (kullanım deneyimi, dal seviyesi, kalıcı katkı) ve her dalda 3 kademe ×
2 seçenekli yetenekler. Puanlar Yetenek Ağacı ile ortaktır. Açmak için: screen.open_panel(MasteryPanel(screen))."""

from game.v110 import mastery as M
from ui.sidepanel import SidePanel, note
from ui.spellbook import _row, _btn


class MasteryPanel(SidePanel):
    TITLE = "Savaş Uzmanlığı"
    TABS = tuple((k, d["name"], d["icon"]) for k, d in M.BRANCHES.items())
    SEARCH = False

    def __init__(self, screen, **kw):
        self.screen = screen
        self.game = screen.game
        super().__init__(**kw)
        self.show(M.BRANCH_ORDER[0])

    def _do(self, fn, *a):
        fn(*a)
        self.refresh()

    def build_tab(self, key, add):
        g = self.game
        bd = M.BRANCHES[key]
        lv = g.mastery_level(key)
        xp = g.mastery.get(key, 0.0)
        nxt = ((lv + 1) ** 2) * 10
        pk, per = bd["passive"]
        add(note("[b]%s seviyesi %d[/b]  ·  Deneyim %d / %d  ·  Yetenek puanı: [b]%d[/b]\n%s\nKalıcı katkı: "
                 "seviye başına %s (en çok %d seviye)." % (bd["name"], lv, int(xp), nxt, g.skill_points(), bd["desc"],
                                                           ("%%%.1f" % (per * 100)) if per < 1 else per,
                                                           M.MAX_PASSIVE)))
        for tier in (1, 2, 3):
            for opt in (0, 1):
                p_ = M.PERKS[key][tier - 1][opt]
                stt = g.perk_status(key, tier, opt)
                lab = {"taken": "Alındı", "locked": "Kilitli", "level": "Sv %d" % M.TIER_LEVEL[tier - 1],
                       "points": "Puan yok", "ok": "Al (1 puan)"}[stt]
                add(_row("[b]%d%s · %s[/b]\n%s" % (tier, "AB"[opt], p_["name"], p_["desc"]),
                         [_btn("check" if stt == "taken" else "sparkle", lab,
                               lambda t_=tier, o=opt: self._do(g.learn_perk, key, t_, o), ok=stt == "ok", w=130)],
                         height=60))
        add(note("Bir kademede yalnızca bir seçenek alınır. Puanlar her seviyede 1 gelir; bütün dalları birden "
                 "dolduramazsın, seçimlerin karakterini biçimlendirir."))
