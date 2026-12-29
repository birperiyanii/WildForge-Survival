"""v1.1.0 mobil savaş kontrolleri (oyun ekranına eklenecek bağımsız katman; ortak HUD dosyalarına dokunulmadı).

Düğmeler: Saldırı (dokun = normal/seri, basılı tut = güçlü, uzun tut = şarjlı; yayda çekme), Blok (basılı tut;
basar basmaz kısa kusursuz savunma penceresi), Savuştur, Kaçın (kısa sıyrılma), Yuvarlan, Özel saldırı, Büyü
(seçili yuvadaki büyü) + 4 küçük büyü yuvası, Hızlı iksir, Hedef seçimi, Kalkan darbesi.
Özelleştirme: CombatControlsSetup penceresi her düğmeyi gösterir/gizler, boyutu ve sol el düzenini seçer; ayar
kullanıcı klasöründe combat_controls.json dosyasında saklanır (oyun ayar dosyasına karışmaz).
Kullanım: layer = CombatControls(lambda: screen.game); screen.add_widget(layer)."""
import json
import os

from kivy.clock import Clock
from kivy.metrics import dp, sp
from kivy.uix.floatlayout import FloatLayout

from game.items import ITEMS
from game.v110 import spells as SP
from ui.theme import IconButton
from ui.sidepanel import SidePanel, note
from ui.spellbook import _row, _btn

# v1.0.0.3.5: Saldırı/Blok/Savuştur/Kaçın varsayılan kapalı; aynı işleri v1.0.0.3.4'ün Kullan ve Savun (çift
# dokunuş = kaçın) düğmeleri yapar. Ayarlar > Dokunmatik > Savaş Düğmeleri'nden açılabilir.
BUTTONS = {   # id: (ikon, ad, varsayılan konum (sağdan, alttan; ekran oranı), boyut dp, varsayılan görünür)
    "attack": ("sword", "Saldırı", (0.10, 0.16), 92, False),
    "block": ("shield", "Blok", (0.22, 0.10), 66, False),
    "parry": ("swords", "Savuştur", (0.22, 0.24), 56, False),
    "dodge": ("dodge", "Kaçın", (0.04, 0.33), 56, False),
    "roll": ("dash", "Yuvarlan", (0.200, 0.17), 56, True),
    "special": ("sparkle2", "Özel", (0.270, 0.17), 56, True),
    "spell": ("sparkle", "Büyü", (0.370, 0.40), 66, True),
    "potion": ("heart", "İksir", (0.340, 0.17), 50, True),
    "target": ("target", "Hedef", (0.200, 0.28), 50, True),
    "bash": ("shield", "Darbe", (0.410, 0.17), 50, False),
}
SCALES = {"small": 0.82, "normal": 1.0, "large": 1.2}


def _cfg_path():
    try:
        from kivy.app import App
        app = App.get_running_app()
        base = app.user_data_dir if app else "."
    except Exception:
        base = "."
    return os.path.join(base, "combat_controls.json")


def load_cfg():
    cfg = {"show": {k: v[4] for k, v in BUTTONS.items()}, "scale": "normal", "left": False}
    try:
        with open(_cfg_path(), "r", encoding="utf-8") as f:
            d = json.load(f)
        if isinstance(d, dict):
            cfg["show"].update({k: bool(v) for k, v in (d.get("show") or {}).items() if k in BUTTONS})
            if d.get("scale") in SCALES:
                cfg["scale"] = d["scale"]
            cfg["left"] = bool(d.get("left", False))
    except (OSError, ValueError):
        pass
    return cfg


def save_cfg(cfg):
    try:
        with open(_cfg_path(), "w", encoding="utf-8") as f:
            json.dump(cfg, f)
    except OSError:
        pass


class CombatControls(FloatLayout):
    def __init__(self, game_ref, **kw):
        super().__init__(**kw)
        self.game_ref = game_ref
        self.cfg = load_cfg()
        self.btns = {}
        self.slot_btns = []
        self._build()
        Clock.schedule_interval(self._tick, 0.2)

    def g(self):
        return self.game_ref()

    # v1.0.0.3.8: tüm ekranı kaplayan katman gizliyken (disabled) dokunuşları yutmasın. Yaratıcı modda sağlık
    # simgesi gizlenince bu katman da kapanıyor ve altındaki Yaratıcı düğmesine dokunulamıyordu.
    def on_touch_down(self, t):
        if self.disabled or not self.children:
            return False
        return super().on_touch_down(t)

    def on_touch_move(self, t):
        if self.disabled or not self.children:
            return False
        return super().on_touch_move(t)

    def on_touch_up(self, t):
        if self.disabled or not self.children:
            return False
        return super().on_touch_up(t)

    ENABLED = False      # v1.0.0.3.6 (kullanıcı): ekranda tek eylem düğmesi; savaş düğmeleri ve büyü yuvaları yok

    def _build(self):
        self.clear_widgets()
        self.btns = {}
        self.slot_btns = []
        if not self.ENABLED:
            return
        k = SCALES[self.cfg["scale"]]
        for bid, (icon, name, (rx, by), size, _d) in BUTTONS.items():
            if not self.cfg["show"].get(bid):
                continue
            b = IconButton(icon, name, kind="act" if bid == "attack" else "round", size_hint=(None, None),
                           size=(dp(size * k), dp(size * k)))
            b.set_show("icon")
            x = rx if self.cfg["left"] else 1.0 - rx
            b.pos_hint = {"center_x": x, "y": by}
            if bid in ("attack", "block"):
                b.bind(on_press=lambda w, i=bid: self._press(i), on_release=lambda w, i=bid: self._release(i))
            else:
                b.bind(on_release=lambda w, i=bid: self._tap(i))
            self.add_widget(b)
            self.btns[bid] = b
        if self.cfg["show"].get("spell"):
            sx = 0.665 if not self.cfg["left"] else 0.335   # v1.0.0.3.5: Büyü düğmesinin altında
            for i in range(SP.QUICK_SLOTS):
                b = IconButton("", str(i + 1), kind="square", size_hint=(None, None), size=(dp(34 * k), dp(34 * k)))
                b.pos_hint = {"center_x": (sx + 0.045 * (i - 1.5) * (1 if not self.cfg["left"] else -1)),
                              "y": 0.30}
                b.bind(on_release=lambda w, n=i: self._slot(n))
                self.add_widget(b)
                self.slot_btns.append(b)

    # ------------------------------------------------------------------ girdiler
    def _press(self, bid):
        g = self.g()
        if g is None or g.dead:
            return
        if bid == "attack":
            g.attack_hold_start()
        elif bid == "block":
            g.set_blocking(True)

    def _release(self, bid):
        g = self.g()
        if g is None:
            return
        if bid == "attack":
            g.attack_release()
        elif bid == "block":
            g.set_blocking(False)

    def _tap(self, bid):
        g = self.g()
        if g is None or g.dead:
            return
        if bid == "parry":
            g.parry()
        elif bid == "dodge":
            g.sidestep()
        elif bid == "roll":
            g.roll()
        elif bid == "special":
            g.special_attack()
        elif bid == "spell":
            g.cast_spell()
        elif bid == "target":
            g.target_cycle(1)
        elif bid == "bash":
            g.shield_bash()
        elif bid == "potion":
            self._quick_potion(g)

    def _slot(self, n):
        g = self.g()
        if g is None:
            return
        if g.spellbook["active"] == n:
            g.cast_spell(slot=n)
        else:
            g.select_spell(n)

    @staticmethod
    def _quick_potion(g):
        """Hızlı eşya: can azsa en iyi sağlık iksiri, mana azsa mana iksiri, yoksa çantadaki ilk iksir."""
        p = g.player
        low_hp = p.health < p.max_health * 0.6
        low_mp = getattr(p, "mana", 100) < getattr(p, "max_mana", 100) * 0.4
        order = []
        if low_hp:
            order += ["greater_health_potion", "health_potion"]
        if low_mp:
            order += ["mana_barrel", "greater_mana_potion", "mana_potion", "small_mana_potion"]
        slots = g.inventory.slots
        for pid in order:
            for i, s in enumerate(slots):
                if s and s[0] == pid:
                    return g.use_slot(i)
        for i, s in enumerate(slots):
            if s and ITEMS.get(s[0], {}).get("potion"):
                return g.use_slot(i)
        g.msg("Çantanda iksir yok.", 1.2)
        return False

    # ------------------------------------------------------------------ gösterge
    def _tick(self, dt):
        g = self.g()
        if g is None or not hasattr(g, "spellbook"):
            return
        b = g.spellbook
        for i, btn in enumerate(self.slot_btns):
            sid = b["slots"][i]
            if sid:
                cd = g.spell_cd(sid)
                btn.icon = SP.SCHOOLS[SP.SPELLS[sid]["school"]]["icon"]
                btn.text = ("%d" % (cd + 0.99)) if cd > 0 else ("•%d" % (i + 1) if b["active"] == i else str(i + 1))
            else:
                btn.icon = ""
                btn.text = str(i + 1)
        sp_btn = self.btns.get("spell")
        if sp_btn is not None:
            sid = b["slots"][b["active"]]
            sp_btn.icon = SP.SCHOOLS[SP.SPELLS[sid]["school"]]["icon"] if sid else "sparkle"
        spc = self.btns.get("special")
        if spc is not None:
            it, _s = g.weapon()
            sid = ITEMS.get(it, {}).get("special") if it else None
            left = g.atk110["special_cd"].get(sid, 0) if sid else 0
            spc.text = ("%d" % (left + 0.99)) if left > 0 else "Özel"
        blk = self.btns.get("block")
        if blk is not None:
            blk.opacity = 1.0 if g.equipment.get("offhand") else 0.45

    def apply_cfg(self, cfg):
        self.cfg = cfg
        save_cfg(cfg)
        self._build()
        if getattr(self, "_avoid", None) is not None:
            self.arrange(*self._avoid)

    ORDER = ("roll", "special", "target", "potion", "bash", "attack", "block", "parry", "dodge")

    def arrange(self, avoid, floor_y, top_y=None):
        """v1.0.0.3.5: düğmeleri oyunun mevcut sağ alt düğmelerinin (Kullan, Savun, Kaçın...) yanına, onlarla
        çakışmadan iki sütun hâlinde dizer. avoid: [(x, y, w, h)] görünen düğmeler; floor_y: hızlı erişim
        çubuğunun üstü. Sol el düzeninde aynı şey ayna görüntüsüyle yapılır."""
        self._avoid = (avoid, floor_y, top_y)
        if not avoid:
            return
        W = self.width or 1.0
        left = self.cfg["left"]
        gap = dp(8)
        edge = (max(x + w for x, y, w, h in avoid) + gap) if left else (min(x for x, y, w, h in avoid) - gap)
        side = 1 if left else -1                   # sütunlar kenardan içeri doğru
        items = [self.btns[k] for k in self.ORDER if k in self.btns]
        sp_ = self.btns.get("spell")
        if sp_ is not None:
            items.append(sp_)
        cell = max([b.width for b in items] + [dp(50)]) + gap
        n = len(self.slot_btns)
        sw = (self.slot_btns[0].width + dp(4)) if n else 0
        y0 = floor_y + gap
        for cols in (2, 3, 4, 5):
            rows = (len(items) + cols - 1) // cols
            top = y0 + rows * cell
            if top_y is None or top + (self.slot_btns[0].height + gap if n else 0) <= top_y or cols == 5:
                break
        for i, b in enumerate(items):
            col, row = i % cols, i // cols
            b.pos_hint = {}
            b.center = (edge + side * (cell * (col + 0.5)), y0 + row * cell + cell / 2.0)
        # büyü yuvaları: düğme sütunlarının üstünde, kenara yaslı tek sıra
        for i, b in enumerate(self.slot_btns):
            b.pos_hint = {}
            k_ = i if side > 0 else (n - 1 - i)          # 1 hep solda
            b.center = (edge + side * (sw * (k_ + 0.5)), top + b.height / 2.0)



class CombatControlsSetup(SidePanel):
    """Savaş kontrollerini özelleştirme: hangi düğmeler görünsün, boyut, sol el düzeni."""
    TITLE = "Savaş Kontrolleri"
    TABS = (("buttons", "Düğmeler", "grid4"), ("layout", "Boyut ve Düzen", "layout"))
    SEARCH = False

    def __init__(self, controls, **kw):
        self.controls = controls
        self.cfg = load_cfg()
        super().__init__(**kw)
        self.show("buttons")

    def _set(self, key, val):
        if key == "show":
            self.cfg["show"][val] = not self.cfg["show"].get(val)
        else:
            self.cfg[key] = val
        if self.controls is not None:
            self.controls.apply_cfg(self.cfg)
        else:
            save_cfg(self.cfg)
        self.refresh()

    def build_tab(self, key, add):
        if key == "buttons":
            add(note("Ekranı doldurmamak için kullanmadığın düğmeleri gizle."))
            for bid, (icon, name, _p, _s, _d) in BUTTONS.items():
                on = self.cfg["show"].get(bid)
                add(_row("[b]%s[/b]" % name, [_btn("check" if on else "close", "Açık" if on else "Kapalı",
                                                   lambda b_=bid: self._set("show", b_), w=110)], height=50))
            return
        for sc, lbl in (("small", "Küçük"), ("normal", "Normal"), ("large", "Büyük")):
            add(_row("Düğme boyutu: %s" % lbl, [_btn("check", "Seçili" if self.cfg["scale"] == sc else "Seç",
                                                     lambda s_=sc: self._set("scale", s_),
                                                     ok=self.cfg["scale"] != sc, w=110)], height=50))
        add(_row("Sol el düzeni (düğmeler solda)", [_btn("check" if self.cfg["left"] else "close",
                                                         "Açık" if self.cfg["left"] else "Kapalı",
                                                         lambda: self._set("left", not self.cfg["left"]), w=110)],
                 height=50))
