"""v1.0.0.3.5 (v1.0.1 PDF §5 Oyun içi HUD): durum etkisi simgeleri, görev takibi ve hedef bilgisi.

* Durum simgeleri: sağlık durumları, iksir etkileri ve mağara tehlikeleri küçük simgeler olarak "Sağlıklı"
  plakasının altında; her simgenin altında kalan süre ya da kısa ad. Dokununca Sağlık penceresi açılır.
* Görev takibi: etkin ilk görevin adı ve ilerlemesi (ör. "Kazı Ekibi 1/3"); dokununca Günlük açılır.
* Hedef bilgisi: önündeki canlının adı ve canı ya da nesnenin adı, ekranın üst ortasında kısa bir satır.
Hepsi mevcut HUD ölçeğine (ui_scale, text_scale) uyar ve öğe gizlendiğinde görünmez."""

from kivy.graphics import Color, Rectangle
from kivy.metrics import dp
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.label import Label
from kivy.uix.widget import Widget

from ui.sprites import ui_path
from ui.theme import IconButton

MAX_ICONS = 8
BUFF_ICON = {"dmg": "sword", "def": "shield", "res_cold": "thermo", "res_heat": "sun", "res_poison": "herb",
             "light": "eye", "stamina_regen": "bolt"}
COND_ICON = {"poison": "skull", "bleeding": "drop", "infection": "warn", "cold": "thermo", "stomach": "stomach",
             "fracture": "warn", "infected_wound": "warn", "burn": "flame"}
HAZ_ICON = {"heat": "flame", "cold": "thermo", "spores": "mushrooms", "darkness": "eye", "sharp_crystal": "warn",
            "traps": "warn"}


class StatusRow(ButtonBehavior, Widget):
    def __init__(self, **kw):
        super().__init__(**kw)
        self.items = []
        self.labels = []
        self.bind(pos=self._draw, size=self._draw)

    def set_items(self, items):
        """items: [(simge, kısa yazı, renk)]"""
        items = list(items)[:MAX_ICONS]
        if items == self.items:
            return
        self.items = items
        self._draw()

    def _draw(self, *a):
        self.canvas.clear()
        for lb in self.labels:
            self.remove_widget(lb)
        self.labels = []
        s = self.height * 0.66
        x = self.x
        with self.canvas:
            for icon, txt, col in self.items:
                Color(0, 0, 0, 0.45)
                Rectangle(pos=(x, self.y + self.height - s - dp(2)), size=(s + dp(4), s + dp(4)))
                Color(*col)
                Rectangle(source=ui_path("ui_ic_" + icon), pos=(x + dp(2), self.y + self.height - s), size=(s, s))
                x += s + dp(8)
        x = self.x
        for icon, txt, col in self.items:
            lb = Label(text=txt, font_size=self.height * 0.26, size_hint=(None, None), size=(s + dp(8), self.height * 0.3),
                       pos=(x - dp(2), self.y), outline_width=1, outline_color=(0, 0, 0, 1), halign="center")
            lb.text_size = lb.size
            self.add_widget(lb)
            self.labels.append(lb)
            x += s + dp(8)


class HudExtras:
    def __init__(self, screen):
        self.screen = screen
        root = screen.root
        self.status = StatusRow(size_hint=(None, None))
        self.status.bind(on_release=lambda *a: screen.open_panel(_health_panel(screen)))
        root.add_widget(self.status)
        self.quest = IconButton("quest", "", kind="wood", size_hint=(None, None))
        self.quest.lbl.markup = True
        self.quest.bind(on_release=lambda *a: screen.open_panel(_journal(screen)))
        root.add_widget(self.quest)
        self.target = Label(text="", markup=True, size_hint=(None, None), halign="center", valign="middle",
                            outline_width=2, outline_color=(0, 0, 0, 1), color=(1, 0.95, 0.85, 1))
        root.add_widget(self.target)
        self._t = 0
        # v1.1.0 savaş göstergeleri ve dokunmatik savaş düğmeleri (ui/combat_hud.py, ui/combat_controls.py)
        from ui.combat_hud import StatusStrip, TargetInfo, GuardBar
        from ui.combat_controls import CombatControls
        gref = lambda: screen.game
        self.combat = CombatControls(gref)
        root.add_widget(self.combat)
        self.strip = StatusStrip(gref)
        root.add_widget(self.strip)
        self.tinfo = TargetInfo(gref)
        self.tinfo.screen_ref = lambda: screen
        root.add_widget(self.tinfo)
        self.guard = GuardBar(gref)
        root.add_widget(self.guard)
        screen.combat_controls = self.combat

    def layout(self, W, H, ts=1.0):
        cb = self.screen.cond_btn
        cre = getattr(getattr(self.screen, "game", None), "rules", None) or {}
        visible = cb.opacity > 0 or "cond" in self.screen.user_hidden() and \
            not (cre.get("creative") and not cre.get("creative_survival"))     # 1.0.0.4.4: Sağlık durumu kapatılınca ötekiler kalır
        h = 0.07 * H
        # 1.0.0.4.4: durum simgelerinin yeri ve boyutu tuş yerleşiminde (main.apply_layout)
        own_q = "quest" in getattr(self.screen, "controls", {})        # v1.0.0.3.8: yeri tuş yerleşiminde
        if not own_q:
            self.quest.size = (0.46 * H, 0.068 * H)
            self.quest.pos = (cb.x, self.status.y - self.quest.height - dp(4))
            self.quest.font_scale = ts
        if "target" not in getattr(self.screen, "controls", {}):       # v1.0.0.3.8: yeri tuş yerleşiminde
            self.target.size = (0.9 * H, 0.05 * H)
            self.target.text_size = self.target.size
            self.target.font_size = 0.032 * H * ts
            self.target.center_x = W / 2.0
            self.target.y = H * 0.585                 # oyuncunun başının hemen üstü (mesajlarla çakışmaz)
        self.strip.pos = (cb.x, (self.quest.y if not own_q else self.status.y) - self.strip.height - dp(4))
        self.guard.size = (0.17 * H, dp(7))
        self.guard.center_x = W / 2.0
        self.guard.y = H * 0.40
        self.combat.size = (W, H)
        self.combat.pos = (0, 0)
        sc = self.screen
        avoid = []
        for k in ("act", "use", "block", "dodge"):
            w = getattr(sc, "controls", {}).get(k)
            if w is not None and w.parent is not None and w.opacity > 0 and not w.disabled and w.width > 4:
                avoid.append((w.x, w.y, w.width, w.height))
        hb = getattr(sc, "controls", {}).get("hotbar")
        self._mxp_lay(hb, H, visible)
        floor = (hb.top if hb is not None else H * 0.14)
        self.combat.arrange(avoid, floor, top_y=min(getattr(sc, "coord_plate", sc.minimap).y, sc.minimap.y) - dp(6))
        self.combat.opacity = 1 if visible else 0
        self.combat.disabled = not visible
        hid = sc.hidden_keys() if getattr(sc, "edit", None) is None and hasattr(sc, "hidden_keys") else set()
        for w in (self.quest, self.target):
            on = visible and not (w is self.target and "target" in hid) and not (w is self.quest and "quest" in hid)
            w.opacity = 1 if on else 0
            w.disabled = not on
        self.update(self.screen.game, force=True)

    def _mxp_lay(self, hb, H, visible):
        """1.0.0.4.3 büyü XP çubuğu: hızlı erişimin hemen üstünde, onunla birlikte taşınır."""
        b = self.__dict__.get("mxp")
        if b is None:
            from ui.v1043_ench import MagicXpBar
            b = self.mxp = MagicXpBar(size_hint=(None, None))
            self.screen.root.add_widget(b)
        on = visible and hb is not None and getattr(self.screen.game, "mode", None) != "easy" and hb.width > 10 and hb.opacity > 0
        b.opacity = 1 if on else 0
        if on:
            b.size = (hb.width * 0.94, max(dp(7), 0.017 * H))
            b.pos = (hb.x + hb.width * 0.03, hb.top + dp(3))

    def update(self, g, force=False):
        if g is None:
            return
        if self.__dict__.get("mxp") is not None:
            self.mxp.set(g.magic_xp())
        self._t += 1
        if not force and self._t % 4:
            return
        it_ = status_items(g)
        if not it_ and getattr(self.screen, "edit", None) is not None:       # düzenleyicide yeri görünsün
            it_ = [("sword", "12s", (0.8, 0.7, 1, 1)), ("bolt", "7s", (0.8, 0.7, 1, 1)), ("thermo", "Üşüme", (1, 0.6, 0.55, 1))]
        self.status.set_items(it_)
        q = quest_line(g)
        sc = self.screen
        editing = getattr(sc, "edit", None) is not None
        hid = sc.hidden_keys() if not editing and hasattr(sc, "hidden_keys") else set()
        if editing and not q:
            q = "Köy görevleri"                       # düzenleyicide yeri görünsün
        self.quest.text = q or ""
        if not editing:
            on = bool(q) and "quest" not in hid and sc.cond_btn.opacity > 0 or (bool(q) and "quest" not in hid and
                                                                               "cond" in hid)
            self.quest.opacity = 1 if on else 0
            self.quest.disabled = not on
        locked = hasattr(g, "target_info") and g.target_info()
        self.target.text = "" if locked else (target_line(g) or "")      # kilitli hedefi TargetInfo gösterir
        r = getattr(sc, "view", None)                # 1.0.0.4: öteki oyuncunun adı bu yazıların altında kalmasın
        if r is not None:
            r.label_rects = [(t.center_x - t.texture_size[0] / 2.0, t.center_y - t.texture_size[1] / 2.0) + tuple(t.texture_size)
                             for t in (self.target, getattr(sc, "controls", {}).get("msg"))
                             if t is not None and t.text and t.opacity > 0]


def _health_panel(screen):
    from ui.panels import HealthPanel
    return HealthPanel(screen)


def _journal(screen):
    if getattr(screen.game, "sefer", None) is not None:
        from ui.v1042_sefer import SeferPanel
        return SeferPanel(screen)
    if getattr(screen.game, "mode", None) == "farm":             # 1.0.0.4.3 Tarım ve Doğa: Çiftlik Defteri
        from ui.v1043_view import ViewPanel
        return ViewPanel(screen, "ever", "ciftlik")
    from ui.panels2 import JournalPanel
    return JournalPanel(screen)


def status_items(g):
    out = []
    try:
        from game.health import CONDITIONS
        for c in g.health.conditions:
            out.append((COND_ICON.get(c, "warn"), CONDITIONS[c]["name"][:7], (1, 0.6, 0.55, 1)))
    except Exception:
        pass
    for k, v in getattr(g, "buffs", {}).items():
        out.append((BUFF_ICON.get(k, "sparkle"), "%ds" % int(v[1]), (0.8, 0.7, 1, 1)))
    hz = getattr(getattr(g, "hazards", None), "timers", {}) or {}
    if getattr(g, "depth", 0) > 0:
        from game.special_caves import HAZARDS
        for h_, t in hz.items():
            if h_ in HAZARDS and t >= HAZARDS[h_].get("grace", 0):
                out.append((HAZ_ICON.get(h_, "warn"), HAZARDS[h_]["name"][:7], (1, 0.75, 0.4, 1)))
    fx = g.pollution_fx() if hasattr(g, "pollution_fx") else {}
    if fx.get("cough"):
        out.append(("cloud", "Kirli", (0.75, 0.75, 0.7, 1)))
    return out


def quest_line(g):
    if getattr(g, "sefer", None) is not None:                    # 1.0.0.4.2 Sefer Modu: sıradaki iş ve yönü
        return g.sefer_line()
    if getattr(g, "ever", None) is not None:                     # 1.0.0.4.3 Tarım ve Doğa: aşama hedefi ya da şenlik oyunu
        from game.v1043.ever43 import goal_line
        return goal_line(g)
    qs = (getattr(g, "quests", None) or {}).get("active") or []
    if not qs:
        return None
    q = qs[0]
    try:
        prog = g.quest_progress(q)
    except Exception:
        prog = q.get("prog", 0)
    done = prog >= q.get("n", 1)
    return "%s%s  %d/%d%s" % ("[color=a8f0a0]" if done else "", q.get("title", "Görev")[:22], prog, q.get("n", 1),
                              " · Tamam[/color]" if done else ("  (+%d)" % (len(qs) - 1) if len(qs) > 1 else ""))


def target_line(g):
    try:
        fx, fy = g.front_point(26)
        a = g.animals.nearest_to_point(fx, fy, 40)
    except Exception:
        a = None
    if a is not None and a.alive:
        mx = float(a.spec.get("hp", 1)) * (g.rules.get("enemy_hp", 1.0) if a.spec.get("ai") in
                                             ("predator", "defensive") else 1.0)
        hp = max(0, int(a.hp))
        col = "ff9a88" if a.spec.get("ai") == "predator" else ("ffd27a" if a.spec.get("ai") == "defensive" else "c8f0c0")
        name = a.pet["name"] if getattr(a, "pet", None) else a.spec.get("name", a.kind)
        return "[color=%s]%s[/color]  ·  Can %d/%d" % (col, name, hp, max(hp, int(mx)))
    try:
        ob = g.find_target_object()
    except Exception:
        ob = None
    if ob:
        from game.items import ITEMS, tool_base
        from game.nature import NATURE
        k = ob["kind"]
        if k.startswith("s42_"):                                  # 1.0.0.4.2 yapı parçası: adı ve ne işe yaradığı
            from game.v1042.sites import hint as _h42
            return _h42(g, ob)
        if k.startswith("ev_"):                                   # 1.0.0.4.3 Tarım ve Doğa
            from .v1043_ever import hint as _h43
            return _h43(g, ob)
        from game.v1043.mech_data import DEV as _D43
        if k in _D43:                                             # 1.0.0.4.4: devre parçasının durumu
            from game.v1044.touch44 import hint as _h44
            return _h44(g, ob)
        spec = NATURE.get(k) or {}
        nm = spec.get("name") or (ITEMS.get(k) or {}).get("name") or \
            {"rock": "Kaya", "boulder": "Büyük Kaya", "tree": "Ihlamur Ağacı", "bush": "Çalı", "pebble": "Çakıl"}.get(k, "")
        from game.v1040.feedback import PORTAL_LABEL         # 1.0.0.4: ip / çukur / giriş: can değil ne yaptığı yazar
        if nm and k in PORTAL_LABEL:
            return "%s  ·  [color=ffd27a]%s[/color]" % (nm, PORTAL_LABEL[k])
        if spec.get("type") == "repair" and hasattr(g, "repair_cost"):       # 1.0.0.4 eski maden onarımı
            c_, ok_ = g.repair_cost(k)
            return "%s  ·  [color=%s]%s[/color]" % (nm, "a8f0a0" if ok_ or g.rules.get("creative") else "ff9a88",
                                                    " + ".join("%d %s" % (n_, ITEMS[i_]["name"]) for i_, n_ in c_.items()))
        if nm and k.startswith("ore_") and hasattr(g, "best_pickaxe_tier"):       # 1.0.0.4: yetmeyen kazma açıkça yazar
            from game.ores import ORES, KIND_ORE, TIER_NAMES
            nd = ORES.get(KIND_ORE.get(k), {}).get("tier", 1)
            if g.best_pickaxe_tier() < nd and not g.rules.get("creative"):
                return "%s  ·  [color=ff9a88]En az %s gerekli[/color]" % (nm, TIER_NAMES[nd])
            if k == "ore_uranium":
                return "%s  ·  [color=b8f070]Zehirli gaz yayıyor: Gaz Maskesi tak[/color]" % nm
        if nm:
            hp = ob.get("hp")
            tool = tool_hint(k, spec)
            # v1.0.0.3.9 (kullanıcı: "elle toplanır uyarısı verip yapmıyor"): meyvesi alınmış çalı toplanamaz
            if tool == "Elle toplanır" and ob.get("state") == "bare" and \
                    (k in ("bush", "fruit_bush", "winter_bush") or spec.get("type") == "bush"):
                tool = "Yeniden meyve vermesini bekle"
            return nm + (("  ·  %d" % hp) if isinstance(hp, (int, float)) and hp > 0 and k in NATURE else "") + \
                (("  ·  [color=ffd27a]%s[/color]" % tool) if tool else "")
    try:                                         # 1.0.0.4: kazılacak / yükseltilecek karo ne olacak
        from game.v1040.feedback import dig_target
        q = dig_target(g)
        if q is not None:
            lv = q[3]
            if q[2] == "dig":
                return "Kazılacak yer  ·  [color=ffd27a]%s[/color]" % (
                    "derinlik %d → %d" % (lv, lv - 1) if lv > -4 else "alttaki mağaraya iner")
            if q[2] == "raise":
                return "Yükseltilecek yer  ·  [color=a8f0a0]seviye %d → %d[/color]" % (lv, lv + 1)
            it_ = g.selected_item()
            why = ("Taş katman: Kazma gerekir" if tool_base(it_) == "shovel" and lv <= -2 and g._front_free(q[0], q[1]) else
                   "Ağaç kökü var: önce baltayla kes" if tool_base(it_) == "shovel" and g._front_free(q[0], q[1]) else
                   "Burası kazılamaz" if tool_base(it_) == "shovel" else "Burası yükseltilemez")
            return "[color=ff9a88]%s[/color]" % why
    except Exception:
        pass
    # v1.0.0.3.5: önündeki karo blok gibi duran kaya ise adı ve neyle kırıldığı görünür
    try:
        from game.biomes import TILE_INFO, CAVE_WALLS
        from game.underground_play import SURFACE_ROCK
        tx, ty = g.front_tile()
        t = g.world.tile_at(tx, ty)
        if (g.depth == 0 and t in SURFACE_ROCK) or (g.depth > 0 and t in CAVE_WALLS):
            return "%s  ·  [color=ffd27a]Kazma ile kırılır[/color]" % TILE_INFO[t][0]
    except Exception:
        pass
    return None


def tool_hint(kind, spec):
    """Nesneyi neyin kırdığı (oyuncuya hangi aletin gerektiği belli olsun)."""
    t = spec.get("type")
    if t == "pile43":
        from game.v1043.piles43 import hint as _hp
        return _hp(kind)
    if kind in ("rock", "boulder") or t in ("rock", "ore", "crystal") or kind.startswith("ore_"):
        return "Kazma ile kırılır"
    if kind == "tree" or t in ("tree", "log", "cactus"):
        return "Balta ile kesilir"
    if kind in ("bush", "tall_grass", "pebble", "mushroom") or t in ("bush", "pick"):
        return "Elle toplanır"
    return ""
