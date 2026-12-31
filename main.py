"""Wildera Survival — giriş noktası.  Masaüstü: python main.py
Kontroller (masaüstü test için): WASD/oklar hareket, Shift koş, E/Space etkileşim (basılı tut),
F kullan, 1-6 hızlı erişim, I envanter, C üretim, B inşa, M harita, J günlük, H sağlık, Esc duraklat."""

import json
import math
import os
import time

from kivy.config import Config
Config.set("graphics", "resizable", "1")
Config.set("input", "mouse", "mouse,multitouch_on_demand,disable_on_activity")

from ui.v1043_glass import install_early as _glass_early    # 1.0.0.4.3: ui modüllerinden önce
_glass_early()

from kivy.app import App
from kivy.base import ExceptionManager, ExceptionHandler
from kivy.clock import Clock
from kivy.core.audio import SoundLoader
from kivy.core.window import Window, Keyboard
from kivy.graphics import Color, Rectangle
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label
from kivy.uix.screenmanager import ScreenManager, Screen, NoTransition
from kivy.uix.widget import Widget

from game import config as C
from game.game_state import Game, HOTBAR
from game.guard import oops, safe
from game.items import ITEMS
from game.modes import MODES
from game.worlds import WorldStore
from ui.hud import SlotView, panel_bg
from ui.panels import InventoryPanel, CraftPanel, PauseMenu, DeathPanel, CampfirePanel, HealthPanel
from ui.panels2 import MapPanel, JournalPanel
from ui.build import BuildBar
from ui.renderer import WorldView
from ui.sprites import Sprites
from ui.theme import register_fonts, IconButton, Plate
from ui.hud2 import StatIcons, MiniMap, DpadJoystick, LayoutEditor, default_layout, BASE_SIZE, BOX_SIZE
from ui.frontend import MenuScreen, EnterScreen, AboutScreen, LoadingScreen, OptionsPanel

KEYNAMES = {v: k for k, v in Keyboard.keycodes.items()}
KEYS_MOVE = {"w": (0, 1), "up": (0, 1), "s": (0, -1), "down": (0, -1),
             "a": (-1, 0), "left": (-1, 0), "d": (1, 0), "right": (1, 0)}


# ====================================================================== OYUN EKRANI

# v0.5.1: sol üst göstergeler (can, açlık, susuzluk, enerji) varsayılan olarak %35 daha küçük: oyun alanını
# daha az kaplar. Arayüz Düzeni'nden (Göstergeler) yine büyütülüp küçültülebilir.
STAT_K = 0.65

def ready(g):
    """1.0.0.4.4: oyuncunun çevresi yükleme ekranı açıkken hazırlanır (GameScreen.start aynı bölgeleri hazır bulur)."""
    from game.config import CHUNK_LOAD_R, CHUNK_KEEP_R
    w = getattr(g, "world", None)
    if w is not None and hasattr(w, "ensure_chunks"):
        w.ensure_chunks(g.player.x, g.player.y, CHUNK_LOAD_R, CHUNK_KEEP_R, budget=99)
    return g


from ui.v1044_zoom import based as _based44                       # noqa: E402  Pencere içi boyutu oyun ekranını etkilemez


class GameScreen(Screen):
    def __init__(self, app, **kw):
        super().__init__(name="game", **kw)
        self.app = app
        self.sprites = app.sprites
        self.game = None
        self.world_id = None
        self.panel = None
        self.keys = set()
        self._kd_t = {}
        from ui.gamepad import Gamepad
        self.pad = Gamepad(self)                     # v1.0.0.3.4 oyun kumandası
        self.autosave_t = 0.0
        self._inv_version = -1
        self._hot_index = -1
        self._ev = None
        self.root = FloatLayout()
        self.add_widget(self.root)
        self.view = WorldView(app.sprites, size_hint=(1, 1))
        self.view.screen_ref = self
        self.root.add_widget(self.view)
        from ui.v1043_glass import tap_widget
        self.root.add_widget(tap_widget("hud"))      # 1.0.0.4.3: oyun içi cam düğmelerin arkası (dünya) buradan alınır
        from ui.v1043_glass import hud_parts
        with hud_parts():
            self._build_hud()

    # ------------------------------------------------------------ arayüz yerleşimi (v0.3.1)
    def _build_hud(self):
        app, root = self.app, self.root
        self.edit = None
        sp_ = app.sprites
        # yön çubuğu EN ALTTA: üstündeki tuşlar dokunuşu önce alır (sol üstteki tuşları kapatmasın)
        self.joy = DpadJoystick(size_hint=(None, None))
        root.add_widget(self.joy)
        self.stats = StatIcons(sp_, size_hint=(None, None))
        root.add_widget(self.stats)
        self.cond_btn = IconButton("", "", kind="wood", size_hint=(None, None))
        self.cond_btn.lbl.markup = True
        self.cond_btn.bind(on_release=lambda *a: self._cond_tap())
        root.add_widget(self.cond_btn)
        # v1.0.0.3.7 (kullanıcı): sağlık durumu düğmesi taşınır, boyutlanır ve simge durumuna küçültülür
        self.cond_min_btn = IconButton("", "–", kind="wood", size_hint=(None, None))
        self.cond_min_btn.bind(on_release=lambda *a: self._cond_minimize(True))
        root.add_widget(self.cond_min_btn)
        self.msg_lbl = Label(text="", font_size=sp(15), size_hint=(None, None), halign="center",
                             valign="top", outline_width=2, outline_color=(0, 0, 0, 1), markup=True)
        root.add_widget(self.msg_lbl)
        # v1.0.0.3.4 Erişilebilirlik: altyazılar (çalan seslerin açıklaması, sağ altta)
        self.captions = []
        self.cap_lbl = Label(text="", font_size=sp(14), size_hint=(None, None), halign="center", valign="bottom",
                             outline_width=2, outline_color=(0, 0, 0, 1), markup=True, color=(1, 0.95, 0.8, 1))
        root.add_widget(self.cap_lbl)
        # v1.0.0.3.4 öğretici mod: üst ortada kısa görev
        self.tut_lbl = Label(text="", font_size=sp(15), size_hint=(None, None), halign="center", valign="middle",
                             outline_width=2, outline_color=(0, 0, 0, 1), markup=True, color=(1, 0.88, 0.45, 1))
        root.add_widget(self.tut_lbl)
        self.fps_lbl = Label(text="", font_size=sp(11), size_hint=(None, None), size=(dp(80), dp(18)),
                             outline_width=1, outline_color=(0, 0, 0, 1))
        root.add_widget(self.fps_lbl)
        # sağ üst: düğmeler, gün/saat plakası, mini harita, koordinat
        # v0.4.1: ekipman artık çantanın içinde (özel yuvalar); ekranda ayrı tuş yok
        self.btn_journal = IconButton("book", "Günlük", kind="wood", size_hint=(None, None))
        self.btn_journal.bind(on_release=lambda *a: self.open_panel(JournalPanel(self)))
        self.btn_pause = IconButton("pause", "", kind="wood", size_hint=(None, None))
        self.btn_pause.bind(on_release=lambda *a: self.open_panel(PauseMenu(self)))
        self.top_btns = [self.btn_journal, self.btn_pause]
        self.clock_plate = Plate(size_hint=(None, None))
        self.clock_plate.bind(on_touch_down=self._clock_tap)       # 1.0.0.4.3: tarih kutusu takvimi açar
        # çok oyunculu: bağlantı göstergesi ve sohbet
        self.mp_plate = IconButton("globe", "", kind="wood", size_hint=(None, None))
        self.mp_plate.lbl.markup = True
        self.mp_plate.bind(on_release=lambda *a: self.open_host_panel() if not getattr(self.game, "is_client", False)
                           or self.session.admin.srv else self.open_chat())
        self.btn_chat = IconButton("chat", "", kind="square", size_hint=(None, None))
        self.btn_chat.bind(on_release=lambda *a: self.open_chat())
        self.btn_pets = IconButton("paw", "", kind="square", size_hint=(None, None))     # v0.4.0
        self.btn_pets.bind(on_release=lambda *a: self.open_pets())
        self.btn_creative = IconButton("mode_creative", "", kind="square", size_hint=(None, None))   # v0.6.0
        self.btn_creative.bind(on_release=lambda *a: self.open_creative())
        self.minimap = MiniMap(size_hint=(None, None))
        self.minimap.bind(on_release=lambda *a: self.open_map())
        self.coord_plate = Plate(size_hint=(None, None))
        from ui.hud_v1036 import ArmorBar
        self.armor_bar = ArmorBar(sp_, size_hint=(None, None))         # v1.0.0.3.6 zırh barı (sağ üst)
        for w in (self.btn_journal, self.btn_pause, self.clock_plate, self.mp_plate, self.btn_chat,
                  self.minimap, self.coord_plate, self.btn_pets, self.btn_creative, self.armor_bar):
            root.add_widget(w)
        self.tags_lbl = Label(text="", markup=True, size_hint=(None, None), halign="right", valign="top",
                              outline_width=2, outline_color=(0, 0, 0, 1))
        root.add_widget(self.tags_lbl)
        # boss çubuğu
        self.boss_bar = BoxLayout(orientation="vertical", size_hint=(None, None), opacity=0)
        self.boss_lbl = Label(text="", font_size=sp(14), bold=True, markup=True, outline_width=2,
                              outline_color=(0, 0, 0, 1), size_hint_y=None, height=dp(18))
        self.boss_bar.add_widget(self.boss_lbl)
        from ui.v1043_hp import BossBar
        self.boss_hp = BossBar()                       # 1.0.0.4.3: her boss'un kendi çubuğu
        self.boss_bar.add_widget(self.boss_hp)
        root.add_widget(self.boss_bar)
        # düzenlenebilir denetimler (Üret düğmesi yok: üretim çantanın içinden)
        from ui.i18n import t as _t
        self.btn_act = IconButton("sword", _t("Vur / Topla"), kind="act", size_hint=(None, None))
        self._act_tap = False      # çok kısa (aynı karede kalkan) dokunuş da bir eylem sayılır
        self.btn_act.bind(on_press=lambda *a: setattr(self, "_act_tap", True))
        self.btn_use = IconButton("hand", _t("Kullan"), kind="round", size_hint=(None, None))
        self.btn_use.bind(on_release=lambda *a: self.game and self.game.use_selected())
        self.btn_block = IconButton("shield", _t("Savun"), kind="round", size_hint=(None, None))
        self.btn_dodge = IconButton("dash", _t("Kaçın"), kind="round", size_hint=(None, None))
        self.btn_dodge.bind(on_release=lambda *a: self.game and self.game.dodge(*self.joy.vec))
        # 1.0.0.4 (kullanıcı): Koş düğmesi. Bir basınca kilitlenir, yön verince karakter koşar; tekrar basınca kapanır.
        self.btn_run = IconButton("run", _t("Koş"), kind="round", size_hint=(None, None))
        self.btn_run.bind(on_release=lambda *a: self.toggle_run())
        self.run_on = False
        self._block_taps = []
        self.btn_block.bind(on_press=lambda *a: self._block_press())
        self._ctx = "attack"
        self._ctx_timer = 0.0
        self._ctx_used = False
        from ui.hud import BagSlot
        # v1.0.0.3.4: İnşa Et alt barın en solunda, çanta gibi bara bağlı ve diğer yuvalarla aynı boyda
        self.btn_build = BagSlot(app.sprites, icon="build", text=_t("İnşa"), size_hint=(None, None))
        self.btn_build.bind(on_release=lambda *a: self.toggle_build())
        self.btn_bag = BagSlot(app.sprites, text=_t("Çanta"))   # v1.0.0.3.4: diğer yuvalarla aynı boyda (eskiden 100 px sabit)
        self.btn_bag.bind(on_release=lambda *a: self._open_bag())
        bar = BoxLayout(size_hint=(None, None), padding=dp(6), spacing=dp(2))
        panel_bg(bar, "ui_panel_dark", border=(24, 24, 24, 24)).display_border = [dp(7)] * 4
        self.btn_build.size_hint = (1, 1)
        bar.add_widget(self.btn_build)
        self.hotbar = []
        for i in range(HOTBAR):
            sv = SlotView(app.sprites, index=i)
            sv.bind(on_release=self._select_hotbar)
            bar.add_widget(sv)
            self.hotbar.append(sv)
        bar.add_widget(self.btn_bag)             # v0.5.1: 10. yuva çanta düğmesi
        self.hotbar_box = bar
        from ui.hud2 import BuildBarGhost
        self.build_ghost = BuildBarGhost(size_hint=(None, None))
        root.add_widget(self.build_ghost)
        self.btn_dev44 = IconButton("gear", _t("Ayar"), kind="round", size_hint=(None, None))      # 1.0.0.4.4: Kol, Düğme, Makas ve Bant penceresi
        self.btn_dev44.bind(on_release=lambda *a: self._open_dev44())
        self.btn_dev44.opacity, self.btn_dev44.disabled, self.btn_dev44.x = 0, True, -9999
        root.add_widget(self.btn_dev44)
        self.controls = {"joy": self.joy, "act": self.btn_act, "use": self.btn_use, "block": self.btn_block,
                         "dodge": self.btn_dodge, "run": self.btn_run, "hotbar": bar, "stats": self.stats,
                         "msg": self.msg_lbl, "journal": self.btn_journal,
                         "pause": self.btn_pause, "minimap": self.minimap, "coords": self.coord_plate,
                         "mp": self.mp_plate, "clock": self.clock_plate, "chat": self.btn_chat,
                         "pets": self.btn_pets, "creative": self.btn_creative, "buildbar": self.build_ghost,
                         "cond": self.cond_btn, "bossbar": self.boss_bar}
        for k in ("act", "use", "block", "dodge", "run", "hotbar"):
            root.add_widget(self.controls[k])
        from ui.v1043_keys import make as _keys43
        self.controls.update(_keys43(self, root))      # 1.0.0.4.3 Tuş ekle: istenen kısayol tuşları
        self.hint = Label(text="", font_size=sp(12), size_hint=(None, None), size=(dp(460), dp(20)),
                          outline_width=2, outline_color=(0, 0, 0, 1))
        root.add_widget(self.hint)
        self.build_bar = BuildBar(self)
        from ui.hud_v1035 import HudExtras            # v1.0.0.3.5: durum simgeleri, görev takibi, hedef bilgisi
        self.hud1035 = HudExtras(self)
        self.controls["target"] = self.hud1035.target  # v1.0.0.3.8: hedef yazısı tuş yerleşiminde düzenlenir
        self.controls.update(tags=self.tags_lbl, status=self.hud1035.status, tinfo=self.hud1035.tinfo, caps=self.cap_lbl,
                             fps=self.fps_lbl)         # 1.0.0.4.4 (kullanıcı): sabit bilgiler de taşınır, boyutlanır
        from ui.v1044_modes import GoalBox
        self.goal44 = GoalBox(self)                    # 1.0.0.4.4: modun sıradaki hedefi
        root.add_widget(self.goal44)
        self.controls["goal"] = self.goal44
        self.controls["quest"] = self.hud1035.quest    # v1.0.0.3.8: köy görevleri sağlık durumundan ayrı
        root.bind(size=lambda *a: self.relayout())
        Clock.schedule_once(lambda dt: self.relayout(), 0)

    def default_layout(self):
        W, H = self.root.size if self.root.width > 10 else Window.size
        return default_layout(W, H, self.app.settings.get("left_handed"))

    @property
    def layout(self):
        lay = self.default_layout()
        saved = self.app.settings.get("layout")
        if saved:
            for k, v in saved.items():
                if k in lay and isinstance(v, (list, tuple)) and len(v) == 3:
                    lay[k] = list(v)
        if not saved or "status" not in saved:         # yeri değiştirilmediyse sağlık durumu düğmesinin altında durur
            W, H = self.root.size if self.root.width > 10 else Window.size
            ui = self.app.settings.get("ui_scale", 1.0)
            cx, cy, sc = lay["cond"]
            x0 = max(0.0, cx * W - BOX_SIZE["cond"][0] * H * sc * ui / 2.0)
            y0 = max(0.0, cy * H - BOX_SIZE["cond"][1] * H * sc * ui / 2.0)
            lay["status"] = [(x0 + BOX_SIZE["status"][0] * H * ui / 2.0) / W, (y0 - dp(4) - BOX_SIZE["status"][1] * H * ui / 2.0) / H, 1.0]
        return lay

    def hidden_keys(self):
        h = set(self.app.settings.get("hud_hidden") or [])
        if self.app.settings.get("input_mode") == "kbm":
            h |= {"joy", "act", "use", "block", "dodge", "run"}     # v0.5.1 klavye/fare: dokunmatik tuşlar gizli
        # v1.0.0.3.6 (kullanıcı): ekranda tek eylem düğmesi. Kullan, Savun ve Kaçın düğmeleri hiç görünmez (kaçış
        # çubuğu iki kez itmekle, savunma kalkanla kendiliğinden); Günlük duraklatma menüsünde.
        h.add("journal")
        # 1.0.0.3.9 (kullanıcı: "isterse her tuşu ayrı kullanabilmeli"): Ayarlar > Kontroller > Eylem düğmeleri.
        # Tek düğme (varsayılan): Kullan, Savun ve Kaçın görünmez. Ayrı düğmeler: üçü de ekranda, her biri ayrıca
        # gizlenebilir.
        if self.app.settings.get("button_mode", "single") != "split":
            h |= {"use", "dodge", "block"}
        from ui.v1043_keys import absent, added
        h = (h - set(added(self.app.settings))) | absent(self) | (self.user_hidden() & set(added(self.app.settings)))
        if self.app.settings.get("input_mode") == "kbm":
            h |= {"use", "block", "dodge"}
        if getattr(self, "session", None) is None:
            h |= {"mp", "chat"}                      # tek oyunculu: çok oyunculu öğeleri yok
        if not self.app.settings.get("show_coords", True):
            h.add("coords")
        g = self.game
        if g is None or getattr(g, "is_client", False) or not g.all_pets():
            h.add("pets")                            # evcil hayvan yokken düğme görünmez
        if g is None or not g.rules.get("creative") or getattr(g, "is_client", False):
            h.add("creative")                        # v0.6.0: yalnızca Yaratıcı Mod
        if getattr(g, "ghost", False):               # 1.0.0.4.4 Acımasız hayalet: yalnız izlemeye yarayanlar kalır
            from ui.v1044_ghost import hide
            h |= hide(self)
        if getattr(self, "edit", None) is None:
            h.add("buildbar")                        # v1.0.0: yalnız tuş yerleşimi düzenleyicisinde görünen yer tutucu
        return h

    def user_hidden(self):
        return set(self.app.settings.get("hud_hidden") or [])

    def toggle_hidden(self, key):
        h = set(self.app.settings.get("hud_hidden") or [])
        h ^= {key}
        self.app.set_setting("hud_hidden", sorted(h))
        self.apply_layout(self.edit.layout if self.edit else self.layout)

    def relayout(self):
        """Ekran boyutu ya da ayar değişince bütün HUD'u yerleştirir."""
        W, H = self.root.size
        if getattr(self, "build_bar", None) is not None and self.build_bar.parent is not None and W >= 10:
            self.build_bar.place_on(W, H)
            self.build_bar._sig = None
        if W < 10:
            return
        m = 0.014 * H
        st_h = 0.306 * H * STAT_K
        self.stats.size = (0.52 * H * STAT_K, st_h)
        self.stats.pos = (m, H - m - st_h)
        self.apply_layout(self.layout)

    def _cond_air_shift(self):
        """v1.0.0.3.9: hava satırı göstergelerin altına eklenince hemen altındaki sağlık durumu düğmesi bir satır
        aşağı kayar, hava bitince yerine döner (göstergeler küçülmez)."""
        st, cb = self.stats, self.cond_btn
        want = 0.0
        ex = getattr(st, "extra_h", 0.0)
        cur = getattr(self, "_cond_air_dy", 0.0)
        if ex > 0 and cb.opacity > 0 and cb.x < st.right and cb.right > st.x:
            top = cb.top + cur
            if st.y - ex - dp(2) < top <= st.y + dp(40):
                want = ex
        if abs(want - cur) > 0.5:
            d = want - cur
            cb.y -= d
            if self.cond_min_btn.opacity > 0:
                self.cond_min_btn.y -= d
            self._cond_air_dy = want

    def apply_layout(self, lay):
        self._cond_air_dy = 0.0
        W, H = self.root.size
        if W < 10:
            return
        bs = self.app.settings.get("button_scale", 1.0) * self.app.settings.get("ui_scale", 1.0)
        ts = self.app.settings.get("text_scale", 1.0)
        from ui.v1043_keys import absent
        hidden = self.hidden_keys() if self.edit is None else absent(self)
        g_ = getattr(self, "game", None)
        if self.edit is None and g_ is not None and (getattr(g_, "rules", None) or {}).get("creative") and \
                not g_.rules.get("creative_survival"):
            hidden = set(hidden) | {"stats", "cond", "status"}      # v1.0.0.3.8: Yaratıcı modda can/açlık/su/enerji/mana yok
        ui = self.app.settings.get("ui_scale", 1.0)
        # 1.0.0.4: Koş düğmesi ekrandayken hareket kolu yalnız yürütür; gizliyken koşu eskisi gibi (tam itiş, basılı tutma)
        run_btn = "run" not in hidden and self.edit is None
        if run_btn != self.joy.walk_only and self.edit is None:
            self.joy.walk_only = run_btn
            if run_btn:
                self.joy.run_lock = False
                self.joy.reset()
            else:
                self.toggle_run(False)

        def show(k, w):
            vis = k not in hidden
            w.opacity = 1 if vis else 0
            w.disabled = not vis
            if not vis:
                w.x = -10 * W          # gizli öğe dokunuşları yutmasın (Kivy devre dışı öğe de dokunuş alır)
            if hasattr(w, "font_scale"):
                w.font_scale = ts
            if hasattr(w, "set_show"):             # v1.0.0: düğme gösterimi (simge / simge + yazı / yazı)
                w.set_show(self.app.settings.get("button_style", "both"))
        for k, w in self.controls.items():
            cx, cy, sc = lay[k]
            if k == "joy":
                w.home_frac = (cx, cy)
                w.base_r = BASE_SIZE["joy"] * H / 2 * sc * bs
                rx = min(W * 0.45, cx * W + w.base_r * 2.6)
                w.pos, w.size = (0, 0), (rx, min(H * 0.6, cy * H + w.base_r * 2.4))
                w._idle()
                kb_ = "joy" in hidden                 # klavye/fare modunda sanal çubuk yok
                w.opacity = 0 if kb_ else 1
                w.disabled = kb_
                if kb_:
                    w.size = (0, 0)
                continue
            if k == "hotbar":
                slot = lay["_slot"] * H * sc * bs
                pad = dp(6)
                n = HOTBAR + 2                      # İnşa + 9 yuva + Çanta, hepsi aynı boyda
                w.size = (slot * n + dp(2) * (n - 1) + 2 * pad, slot + 2 * pad)
                w.center = (cx * W, cy * H)
                self._clamp(w, W, H)
                self.hint.center_x = w.center_x
                self.hint.y = w.top + dp(6) + max(dp(7), 0.017 * self.height)      # 1.0.0.4.3: büyü XP çubuğunun üstünde
                show(k, w)
                continue
            if k == "bossbar":                              # 1.0.0.4.3 (kullanıcı): boss can barının yeri ve boyutu
                bw, bh = BOX_SIZE[k]
                w.size = (bw * H * sc * ui, bh * H * sc * ui)
                self.boss_lbl.height = w.height * 0.2
                self.boss_lbl.font_size = w.height * 0.19
                w.center = (cx * W, cy * H)
                self._clamp(w, W, H)
                if self.edit is not None:                   # düzenleyicide örnek bar görünür
                    w.opacity = 1
                    self.boss_lbl.text = "Boss can barı"
                    self.boss_hp.show(self.app.sprites, "stone_golem", 0.7)
                else:
                    w.opacity = 0
                continue
            if k == "buildbar":                             # v1.0.0: inşa çubuğunun yeri ve boyutu
                from ui.build import bar_rect
                self._live_buildbar = tuple(lay[k]) if self.edit is not None else None
                bw_, bh_, bcx, bcy = bar_rect(self, W, H, lay[k])
                w.size = (bw_, bh_)
                w.center = (bcx, bcy)
                self._clamp(w, W, H)
                show(k, w)
                if self.build_bar.parent is not None:
                    self.build_bar.place_on(W, H)
                continue
            if k == "stats":                                # v0.5.1: sol üst göstergeler taşınıp boyutlanır
                f_ = sc * ui * STAT_K
                st_h = 0.306 * H * f_
                w.size = (0.52 * H * f_, st_h)
                w.center = (cx * W, cy * H)
                self._clamp(w, W, H)
                vis = k not in hidden
                w.opacity = 1 if vis else 0
                w.disabled = not vis
                if not vis:
                    w.x = -10 * W
                w.mode = self.app.settings.get("stat_mode", "icons")
                w._draw()
                continue
            if k == "cond":                                 # v1.0.0.3.7: ayrı, taşınır, simge durumuna küçülür
                bw, bh = BOX_SIZE[k]
                mini = bool(self.app.settings.get("cond_min", False))     # v1.0.0.3.8: düzenleyicide de simge
                hh = bh * H * sc * ui
                w.size = (hh * 1.25, hh * 1.25) if mini else (bw * H * sc * ui, hh)
                w.center = (cx * W, cy * H)
                self._clamp(w, W, H)
                show(k, w)
                mb = self.cond_min_btn
                mb.size = (hh * 0.9, hh * 0.9)
                mb.pos = (w.right + dp(3), w.center_y - mb.height / 2)
                mvis = w.opacity > 0 and not mini and self.edit is None
                mb.opacity = 1 if mvis else 0
                mb.disabled = not mvis
                if not mvis:
                    mb.x = -10 * W
                self._cond_style()
                continue
            if k in BOX_SIZE:
                bw, bh = BOX_SIZE[k]
                if k == "msg":
                    bw = 0.5 * W / H
                    w.size = (bw * H * sc, bh * H * sc * ui)
                else:
                    w.size = (bw * H * sc * ui, bh * H * sc * ui)
                w.center = (cx * W, cy * H)
                if k in ("quest", "goal"):
                    w.font_scale = ts
                if k == "tags":
                    w.text_size = w.size
                    w.font_size = max(sp(7), 0.03 * H * sc * ts)
                elif k == "caps":
                    w.text_size = w.size
                    w.font_size = max(sp(7), 0.034 * H * sc * ts)
                elif k == "fps":
                    w.text_size = w.size
                    w.valign, w.halign = "middle", "center"
                    w.font_size = w.height * 0.6
                elif k == "tinfo":
                    w.lbl.font_size = max(sp(7), 0.031 * H * sc * ts)
                if k in ("msg", "target"):
                    w.text_size = w.size
                    w.font_size = max(sp(11), (0.036 if k == "msg" else 0.032) * H * sc * ts)
                elif k in ("clock", "coords"):
                    w.font_size = (0.034 if k == "clock" else 0.03) * H * sc * ts * ui
                    if k == "clock":
                        w.base_fs = w.font_size
                        w.fit()
                self._clamp(w, W, H)
                show(k, w)
                continue
            s = BASE_SIZE[k] * H * sc * bs
            w.size = (s, s)
            w.center = (cx * W, cy * H)
            self._clamp(w, W, H)
            show(k, w)
        if getattr(self, "hud1035", None) is not None and self.game is not None:
            self.hud1035.layout(W, H, ts)

    def caption(self, text):
        """Altyazı: aynı ses arka arkaya gelirse sayaç artar; her biri 3 sn görünür."""
        now = time.time()
        if self.captions and self.captions[-1][0] == text:
            self.captions[-1] = (text, now + 3.0, self.captions[-1][2] + 1)
        else:
            self.captions.append((text, now + 3.0, 1))
        self.captions = self.captions[-4:]

    def _update_tutorial(self, g):
        on = self.app.settings.get("tutorial", True) and not getattr(g, "is_client", False)
        if on and g.tutorial.update(g):
            self.app.play("discover")
        txt = g.tutorial.text() if on else ""
        self.tut_lbl.text = txt
        W, H = self.root.size
        # v1.0.0.3.7: yazı sol üst göstergelerle sağ üstteki saat/harita arasındaki boşluğa sığar;
        # boşluk dar kalırsa (küçük ekran) üst sıranın altına iner. Birbirine binmez.
        left, right = W * 0.25, W * 0.75
        st, ck = getattr(self, "stats", None), getattr(self, "clock_plate", None)
        if st is not None and st.opacity > 0 and st.x < W * 0.5:
            left = max(left, st.right + dp(10))
        if ck is not None and ck.opacity > 0 and ck.x > W * 0.4:
            right = min(right, ck.x - dp(10))
        top = H - dp(4) - H * 0.17
        if right - left < W * 0.34:
            left, right = W * 0.2, W * 0.8
            mm = getattr(self, "minimap", None)
            low = min([w.y for w in (ck, mm) if w is not None and w.opacity > 0 and w.x > W * 0.4] or [top])
            top = min(top, low - dp(6))
        # sağlık durumu düğmesi (taşınabilir) yazının altında kalmasın: yatayda kesişiyorsa yazı onun altına iner
        cb = getattr(self, "cond_btn", None)
        if cb is not None and cb.opacity > 0 and cb.right > left and cb.x < right and cb.top > top - dp(60) \
                and cb.y < top:
            top = min(top, cb.y - dp(4))
        tw = max(dp(120), right - left)
        key = (txt, int(tw), int(top), W, H)
        if getattr(self, "_tut_key", None) != key:
            self._tut_key = key
            self.tut_lbl.text_size = (tw, None)
            self.tut_lbl.font_size = sp(15) if tw > dp(300) else sp(13)
            self.tut_lbl.texture_update()
            th = max(dp(30), self.tut_lbl.texture_size[1])
            self.tut_lbl.size = (tw, th)
            self.tut_lbl.pos = (left, top - th)
        # mesaj kutusu (biyom adı vb.) öğretici yazısının altına iner; ikisi üst üste binmez
        ml = getattr(self, "msg_lbl", None)
        if txt and ml is not None and ml.text and ml.opacity > 0 and ml.right > self.tut_lbl.x and \
                ml.x < self.tut_lbl.right and ml.top > self.tut_lbl.y - dp(2):
            ml.top = self.tut_lbl.y - dp(2)

    def _update_captions(self):
        now = time.time()
        self.captions = [c for c in self.captions if c[1] > now]
        self.cap_lbl.text = "\n".join("[Ses] %s%s" % (t, " ×%d" % n if n > 1 else "") for t, _, n in self.captions)
        if self.edit is not None and not self.captions:
            self.cap_lbl.text = "[Ses] Altyazı örneği"

    @staticmethod
    def _clamp(w, W, H):
        """v0.5.1 güvenli alan: hiçbir tuş ekranın dışına taşmaz."""
        w.x = max(0, min(W - w.width, w.x))
        w.y = max(0, min(H - w.height, w.y))

    def edit_layout(self):
        if self.edit is not None or self.game is None:
            return
        self.edit = LayoutEditor(self, self.controls, self._edit_done, size=self.root.size, pos=self.root.pos)
        self.relayout()                              # inşa çubuğu yer tutucusu düzenleyicide görünür olsun
        self.root.add_widget(self.edit)

    def _edit_done(self, lay):
        if lay is not None:
            self.app.set_setting("layout", {k: v for k, v in lay.items() if k != "_slot"})
        self.root.remove_widget(self.edit)
        self.edit = None
        self._live_buildbar = None
        self.relayout()

    def tick_interval(self):
        """v0.5.1 FPS sınırı: 30/60/90/120 ya da 0 (sınırsız, ekranın yenilemesi kadar)."""
        f = int(self.app.settings.get("fps_limit", 60) or 0)
        if self.app.settings["quality"] == "low" and f > 30 or f == 0 and self.app.settings["quality"] == "low":
            f = 30
        return 0 if f <= 0 else 1.0 / f

    def apply_build_button(self):
        """v1.0.0.3.6 (kullanıcı): İnşa düğmesi ayarlardan tamamen görünür ya da hiç yokmuş gibi gizli."""
        show = self.app.settings.get("show_build", True)
        bar = self.hotbar_box
        if show and self.btn_build.parent is None:
            bar.add_widget(self.btn_build, index=len(bar.children))     # en sol
        elif not show and self.btn_build.parent is not None:
            bar.remove_widget(self.btn_build)

    @_based44
    def apply_settings(self):
        s = self.app.settings
        self.apply_build_button()
        self.joy.fixed = s.get("touch_style", "normal") == "classic"
        self.joy.dpad = s.get("touch_style", "normal") == "dpad"          # v1.0.0.3.5 yön tuşları
        self.joy.reset()
        pack = s.get("texture_pack", "dogal")
        if pack != getattr(self.app.sprites, "requested", pack):
            self.app.sprites.load(pack)                 # doku paketi canlı değişir
            self.view.chunk_tex = {}
            self._inv_version = -1
        self.view.set_options(fov=s["fov"], brightness=s["brightness"], quality=s["quality"])
        self.view.show_weather = bool(s.get("show_weather", True))
        if self.game is not None:
            self.game.show_event_msgs = bool(s.get("event_msgs", True))   # v1.0.0.3.8: olay yazıları aç/kapat
        self.view.show_effects = bool(s.get("effects", True))
        beta = set(s.get("beta") or [])
        self.view.smooth_cam = "smooth_cam" in beta
        if self.game is not None:
            self.game.beta_magnet = "magnet" in beta
        r = max(1, min(5, int(s.get("chunk_radius", 2))))          # v0.5.1 chunk mesafesi
        C.BASE_LOAD_R = r
        self.view.sync_load_radius()
        if getattr(self, "_ev", None) is not None and self.app.sm.current == "game":
            self._ev.cancel()
            self._ev = Clock.schedule_interval(self.tick, self.tick_interval())
        self.relayout()

    # ------------------------------------------------------------ yaşam döngüsü
    def start(self, game, world_id, session=None):
        if getattr(game, "mods", None):                  # 1.0.0.4.3: kayıttaki modların kendi çizimleri
            self.app.sprites.add_mod_art(game.mods.values())
        if self.game is not None and self.game.build is not None:
            self.toggle_build(False)
        old = getattr(self, "session", None)
        if old is not None and old is not session:
            old.close()
        self.session = session
        from ui.v1040_mp import keep_awake
        keep_awake(bool(getattr(session, "serve", False)))     # 1.0.0.4 telefon sunucusu: ekran kapanmasın
        self.game = game
        self.world_id = world_id
        self.view.set_game(game)
        # İlk kare çizilmeden spawn çevresinin gerçek arazi chunk'ları hazır olsun.
        # Bazı eski kayıtlar yalnızca başlangıç chunk'ını taşır; renderer boş bölge görmesin.
        if getattr(game, "world", None) is not None and hasattr(game.world, "ensure_chunks"):
            from game.config import CHUNK_LOAD_R, CHUNK_KEEP_R
            game.world.ensure_chunks(game.player.x, game.player.y, CHUNK_LOAD_R, CHUNK_KEEP_R, budget=99)
        self._inv_version = -1
        self.autosave_t = 0.0
        self.toggle_run(False)                         # 1.0.0.4: her dünya yürüyerek başlar
        self.apply_profile_look()
        if getattr(self, "layout", None) is not None and self.root.width > 1:
            self.apply_layout(self.layout)             # v1.0.0.3.8: moda göre (Yaratıcı) göstergeler hemen güncellenir

    def on_enter(self, *a):
        from ui.v1044_menu import release                 # 1.0.0.4.4: giriş panoraması oyunda bellekte durmaz
        release()
        Window.bind(on_key_down=self._kdown, on_key_up=self._kup, mouse_pos=self._mouse_motion)
        self.apply_settings()
        self._ev = Clock.schedule_interval(self.tick, self.tick_interval())

    def on_leave(self, *a):
        Window.unbind(on_key_down=self._kdown, on_key_up=self._kup, mouse_pos=self._mouse_motion)
        if self._ev is not None:
            self._ev.cancel()
            self._ev = None

    def stack43(self):
        """Açık pencereler, üsttekinden alttakine."""
        out, p = [], self.panel
        while p is not None and p not in out:
            out.append(p)
            p = getattr(p, "under43", None)
        return out

    def close_all43(self):
        """Oyuna dönülen işlerde (bineğe binme, araç kurma...) bütün pencereleri kapatır."""
        for p in self.stack43():
            p.dismiss()

    def open_panel(self, panel):
        """1.0.0.4.3 (kullanıcı 2026-12-29 22:40): bir pencerenin içinden açılan her pencere onun üzerine açılır, alttaki açık
        kalır. Aynı pencere zaten alttaysa ona dönülür."""
        if self.game is None or self._ghost_no(panel):
            return
        if self.panel is not None:
            key = lambda q: (type(q),) + tuple(getattr(q, "_mk43", (0, ()))[1])
            st = self.stack43()
            for i, q in enumerate(st):
                if key(q) == key(panel):
                    for up in st[:i]:
                        up.dismiss()
                    return
            return self.open_over(panel)
        self.panel = panel
        if isinstance(panel, InventoryPanel) and getattr(self.game, "tutorial", None) is not None:
            self.game.tutorial.flag("bag")
        self.game.interact_held = False
        self.joy.reset()                          # yürürken açılan pencere çubuğu takılı bırakmasın
        self.btn_act.held = False
        self.btn_block.held = False
        self.keys.clear()
        self._chain43(panel)
        panel.bind(on_dismiss=self._panel_closed)
        try:
            panel.open()
        except Exception:                          # açılırken hata veren pencere oyunu durdurmasın
            self.panel = None
            if panel.parent is not None:
                panel.parent.remove_widget(panel)
            raise
        self.app.play("open")
        self.app.play_ui("open")

    def _ghost_no(self, panel):
        """1.0.0.4.4 Acımasız hayalet yalnız izler: çanta, üretim, harita dışı oyun pencereleri açılmaz."""
        from ui.v1044_ghost import allowed
        if not getattr(self.game, "ghost", False) or allowed(panel):
            return False
        self.game.msg("Hayaletsin, yalnız izleyebilirsin.", 2)
        return True

    def open_over(self, panel):
        """1.0.0.4.3 (kullanıcı): pencereyi açık olanın üstüne açar; kapanınca alttaki pencere kalır."""
        old = self.panel
        if old is None:
            return self.open_panel(panel)
        if self._ghost_no(panel):
            return
        panel.under43 = old
        self.panel = panel

        def closed(*a):
            self.app.play_ui("close")
            if self.panel is panel:
                self.panel = old
            if hasattr(old, "refresh"):
                old.refresh()
        panel.bind(on_dismiss=closed)
        old.bind(on_dismiss=lambda *a: panel.dismiss())
        panel.open()
        if hasattr(panel, "refresh"):
            panel.refresh()
        self.app.play("open")
        self.app.play_ui("open")

    def _chain43(self, panel):
        """Çıkışta dönülecek pencereler: bir pencere kapanıp yerine hemen başkası açıldıysa önceki hatırlanır."""
        prev, self._last43 = getattr(self, "_last43", None), None
        ch = []
        if prev is not None and Clock.get_boottime() - prev[1] < 0.4:
            old = prev[0]
            ch = list(getattr(old, "chain43", ())) + ([old._mk43] if getattr(old, "_mk43", None) else [])
        for i, m in enumerate(ch):                     # zaten zincirde olan pencereye dönüldüyse oradan sonrası silinir
            if m[0] is type(panel):
                ch = ch[:i]
                break
        panel.chain43 = ch

    def _panel_closed(self, *a):
        from ui import sidepanel as SPN
        p = a[0] if a else None
        self._last43 = (p, Clock.get_boottime()) if p is not None and not SPN.EXITING else None
        ch = getattr(p, "chain43", None)
        if SPN.EXITING and ch and self.game is not None:       # çıkış düğmesi: bir önceki pencere yeniden açılır
            cls, ar, kw = ch[-1]

            def back(dt):
                if self.panel is None and self.game is not None:
                    try:
                        q = cls(*ar, **kw)
                    except Exception:                  # önceki pencerenin nesnesi artık yok: oyuna dönülür
                        return
                    self.open_panel(q)
                    q.chain43 = ch[:-1]
            Clock.schedule_once(back, 0.02)
        self.app.play_ui("close")
        g = self.game
        if g is not None and getattr(g, "is_client", False) and (g.open_chest is not None or g.open_campfire is not None):
            g.close_ui()
        self.panel = None
        self._inv_version = -1
        if getattr(self.app, "_hud_dirty", False):
            self.app._hud_dirty = False
            self.apply_settings()

    def toggle_build(self, on=None):
        g = self.game
        if g is None or g.dead or getattr(g, "ghost", False) and on is not False:
            return
        on = (g.build is None) if on is None else on
        g.build_toggle(on)
        if on and self.build_bar.parent is None:
            for w in (self.hotbar_box, self.hint):
                w.opacity, w.disabled = 0, True
                w.x -= 10 * self.root.width
            self.build_bar.place_on(self.root.width, self.root.height)
            self.root.add_widget(self.build_bar)
        elif not on and self.build_bar.parent is not None:
            self.root.remove_widget(self.build_bar)
            for w in (self.hotbar_box, self.hint):
                w.opacity, w.disabled = 1, False
            self.relayout()

    def toggle_run(self, on=None):
        """1.0.0.4 Koş düğmesi: kilitli koşu aç/kapa; açıkken düğme yeşil görünür."""
        self.run_on = (not self.run_on) if on is None else bool(on)
        self.btn_run.kind = "act" if self.run_on else "round"
        self.btn_run._state(self.btn_run, self.btn_run.state)

    def _select_hotbar(self, slot):
        self.game.hotbar_index = slot.index
        self._hot_index = -1

    # ------------------------------------------------------------ ana döngü
    def _block_press(self):
        """v1.0.0.3.4: Savun + Kaçın tek düğme. Tek dokunuş / basılı tutma = savun, çift dokunuş = kaçın."""
        if self.app.settings.get("split_dodge", False) or self.game is None:
            return
        now = Clock.get_time()
        self._block_taps = [t for t in self._block_taps if now - t < 0.32] + [now]
        if len(self._block_taps) >= 2:
            self._block_taps = []
            self.game.dodge(*self._move_vec())

    def _flick_dodge(self, dt):
        """v1.0.0.3.6 (kullanıcı): çubuğu bir yöne hızlıca iki kez itmek o yöne yuvarlanır (Kaçın düğmesi yok).
        İtiş: çubuk ortadan (<0,3) 0,22 sn içinde uca (>0,85) gider. İki itiş 0,4 sn içinde ve aynı yöndeyse."""
        jx, jy = self.joy.vec
        m = (jx * jx + jy * jy) ** 0.5
        f = self.__dict__.setdefault("_flk", {"t": 0.0, "low": 0.0, "out": False, "last": None})
        f["t"] += dt
        if m < 0.3:
            f["low"] = f["t"]
            f["out"] = False
            return
        if m > 0.85 and not f["out"] and f["t"] - f["low"] <= 0.22:
            f["out"] = True
            d = (jx / m, jy / m)
            last = f["last"]
            if last is not None and f["t"] - last[0] <= 0.4 and d[0] * last[1][0] + d[1] * last[1][1] > 0.7:
                f["last"] = None
                if self.game is not None and not self.game.dead:
                    self.game.dodge(*d)
            else:
                f["last"] = (f["t"], d)

    def _update_context(self, dt):
        """Tek eylem düğmesinin görevi (Vur / Topla / Kullan) öndeki hedefe göre hızla değişir. Yazıyı _update_hud
        koyar (Konuş, Hasat, Bin gibi özel görevler önce gelir)."""
        g = self.game
        self._ctx_timer = getattr(self, "_ctx_timer", 0.0) - dt
        if g is None or self._ctx_timer > 0 or (self.app.settings.get("button_mode") == "split"):
            return
        self._ctx_timer = 0.12
        self._ctx = "build" if g.build is not None else g.context_action()

    def _controls(self):
        from ui.inputmap import bindings, pressed
        kb = bindings(self.app.settings)
        mx, my = self.joy.vec
        ks = self.keys
        for act, v in (("up", (0, 1)), ("down", (0, -1)), ("left", (-1, 0)), ("right", (1, 0))):
            if pressed(ks, kb[act]):
                mx += v[0]
                my += v[1]
        for k in ("up", "down", "left", "right"):     # ok tuşları her zaman çalışır
            if k in ks and k not in kb.values():
                mx += KEYS_MOVE[k][0]
                my += KEYS_MOVE[k][1]
        pmx, pmy = self.pad.move()
        mx += pmx
        my += pmy
        if self.joy.walk_only:                       # 1.0.0.4: Koş düğmesi ekranda: çubuk yürütür, düğme koşturur
            run = self.run_on and bool(mx or my)
        else:
            run = (mx * mx + my * my) > 0.95 ** 2 and self.joy._touch is not None and not self.joy.dpad or \
                (self.joy.run_lock and bool(mx or my))
        run = run or pressed(ks, kb["run"]) or self.pad.held("run")
        btn = self.btn_act.held or self._act_tap
        if btn and not getattr(self, "_act_prev", False) and self.game is not None and self.game.build is None \
                and not (self.app.settings.get("button_mode") == "split"):
            self._ctx = self.game.context_action()   # v1.0.0.3.6: dokunuş anındaki eşya ve hedefe göre (eski kayıt değil)
        self._act_prev = bool(btn)
        g_ = self.game
        tool_on = g_ is not None and g_.rules.get("creative") and g_.__dict__.get("_creative", {}).get("tool")
        if btn and self._ctx == "use" and not (self.app.settings.get("button_mode") == "split") and not tool_on:
            if not self._ctx_used and self.game is not None and self.game.build is None:
                self._ctx_used = True                # tek eylem düğmesi Kullan görevinde: bir dokunuş = bir kullanım
                self.game.use_selected()
            btn = False
        elif not btn:
            self._ctx_used = False
        held = btn or pressed(ks, kb["attack"]) or getattr(self, "_mouse_l", False) \
            or self.pad.held("attack")
        self._act_tap = False
        blk = self.btn_block.held or pressed(ks, kb["block"]) or getattr(self, "_mouse_r_block", False) or \
            self.pad.held("block")
        g = self.game
        if getattr(self, "_mouse_pos", None) and self.app.settings.get("input_mode") == "kbm" and g is not None \
                and g.player is not None and not (mx or my) and self.panel is None:
            self._face_mouse()                       # fareyle nişan: karakter imlece döner
        return mx, my, run, held, blk

    # ------------------------------------------------------------ v0.5.1 klavye / fare
    def kbm(self):
        return self.app.settings.get("input_mode") == "kbm"

    def _face_mouse(self):
        g = self.game
        v = self.view
        mx, my = self._mouse_pos
        z = v.zoom
        wx, wy = mx / z + v.cam_x, my / z + v.cam_y
        p = g.player
        dx, dy = wx - p.x, wy - p.y
        if dx * dx + dy * dy < 16:
            return
        if abs(dx) > abs(dy):
            p.dir = "right" if dx > 0 else "left"
            p.facing = (1.0 if dx > 0 else -1.0, 0.0)
        else:
            p.dir = "up" if dy > 0 else "down"
            p.facing = (0.0, 1.0 if dy > 0 else -1.0)

    def _open_bag(self):
        """Çanta düğmesi; araçtayken (v1.0.0.3.7) aracın penceresi: depo, yedek yakıt, İn, Aracı Topla."""
        from ui.v1037_vehicles import open_vehicle_panel
        if self.game is not None and open_vehicle_panel(self):
            return
        if self.game is not None and getattr(self.game, "ride", None):      # 1.0.0.4.3: Maden Arabası ve Yük Vagonu
            self.game.do43("ride_box", -1)
            return
        self.open_panel(InventoryPanel(self))

    def _cond_tap(self):
        if self.app.settings.get("cond_min", False):
            self._cond_minimize(False)                  # simgeye dokununca yeniden açılır
        else:
            self.open_panel(HealthPanel(self))

    def _cond_minimize(self, on):
        self.app.set_setting("cond_min", bool(on))
        self.apply_layout(self.layout)

    def _cond_style(self):
        """Simge durumunda yalnız kalp simgesi (durum rengiyle), açıkken durum yazısı."""
        b = self.cond_btn
        if self.app.settings.get("cond_min", False) and self.edit is None:
            if b.icon != "heart":
                b.icon = "heart"
                from ui.v1037_bars import stat_texture
                tex = stat_texture("health")
                if tex is not None:
                    b._ic.texture = tex                 # sol üst göstergelerle aynı kalp
            if b.text:
                b.text = ""
        else:
            if b.icon:
                b.icon = ""
            if getattr(self, "_cond_txt", None) and b.text != self._cond_txt:
                b.text = self._cond_txt

    def _over_hud(self, pos):
        for w in list(self.controls.values()) + [self.cond_btn, self.cond_min_btn]:
            if w.opacity > 0 and not w.disabled and w.collide_point(*pos) and w is not self.joy:
                return True
        return False

    def on_touch_down(self, t):
        if self.kbm() and getattr(t, "device", "") == "mouse" and self.panel is None and self.game is not None \
                and self.edit is None and self.game.build is None:
            btn = getattr(t, "button", "left")
            if btn in ("scrollup", "scrolldown"):
                d = 1 if btn == "scrolldown" else -1
                self.game.hotbar_index = (self.game.hotbar_index + d) % HOTBAR
                return True
            if not self._over_hud(t.pos):
                self._mouse_pos = t.pos
                if btn == "left":
                    self._mouse_l = True
                    t.grab(self)
                    return True
                if btn == "right":
                    self._face_mouse()
                    self.game.use_selected()
                    return True
        return super().on_touch_down(t)

    def on_touch_move(self, t):
        if t.grab_current is self:
            self._mouse_pos = t.pos
            return True
        return super().on_touch_move(t)

    def on_touch_up(self, t):
        if t.grab_current is self:
            t.ungrab(self)
            self._mouse_l = False
            return True
        return super().on_touch_up(t)

    def _mouse_motion(self, win, pos):
        if self.kbm():
            self._mouse_pos = pos

    @_based44
    def tick(self, dt):
        g = self.game
        if g is None:
            return
        ds_ = g.__dict__.pop("_dye_panel", None)
        if ds_ is not None and self.panel is None:      # v1.0.0.3.7: boya eldeyken önde yapı yok: boyama penceresi
            from ui.v1037_liquids import open_dye_panel
            open_dye_panel(self, ds_)
        sess = getattr(self, "session", None)
        client = getattr(g, "is_client", False)
        if client:
            # misafir: dünya Host'ta işler; burada yalnızca yerel hareket ve gelen durum
            if self.panel is None:
                mx, my, run, held, blk = self._controls()
            else:
                mx = my = 0.0
                run = held = blk = False
            g.blocking = bool(blk and g.equipment.get("offhand"))
            sess.poll(dt, mx, my, run=run, held=held, blocking=blk)
            if held and g.player.action_cd <= 0:
                g.interact()
            if sess.ended:
                self._mp_ended(sess.end_reason or sess.status)
                return
        elif self.panel is not None:
            if sess is not None:
                safe("dünya", g.update, dt, 0.0, 0.0)      # çok oyunculu: dünya Host'ta panel açıkken de işler
            else:
                safe("üretim", g.update_crafting, dt)       # panel açıkken dünya durur ama üretim sürer
        else:
            self._update_context(dt)
            mx, my, run, held, blk = self._controls()
            self._flick_dodge(dt)
            if g.build is not None:          # v0.5.1: inşa modunda Vur / Topla yerleştirir ya da kaldırır
                if held and not getattr(self, "_build_held", False):
                    self.build_bar._confirm()
                self._build_held = held
                held = False
            elif g.rules.get("creative") and g.__dict__.get("_creative", {}).get("tool"):
                if held and not getattr(self, "_build_held", False):     # v0.6.0: Vur = aracı öndeki karoya uygula
                    self.creative_tap(*g.front_tile())
                self._build_held = held
                held = False
            g.interact_held = held
            g.set_blocking(blk)
            safe("dünya", g.update, dt, mx, my, run=run)
            if g.rules.get("creative"):
                self._creative_bar_sync()
            from ui.v1037 import sync as _sync1037           # v1.0.0.3.7 yapı yerleştirme çubuğu
            _sync1037(self)
        if sess is not None and not client:
            sess.poll(dt)
            for e in sess.events:
                g.msg(e, 3)
            sess.events.clear()
            if sess.requests and self.panel is None:
                from ui.multiplayer import HostPanel
                self.open_panel(HostPanel(self))
        if self.panel is None:
            if g.dead:
                if g.build is not None:
                    self.toggle_build(False)
                if g.game_over and self.world_id:
                    self.app.store.archive_run({              # v0.6.0: koşu istatistikleri arşivlenir
                        "name": g.world_name, "days": g.day, "cause": g.death_cause, "seed": g.seed,
                        "kills": int(g.stats.get("kills", 0)) if hasattr(g, "stats") else 0,
                        "when": int(time.time())})
                    self.write_cover()                       # 1.0.0.4.4 (kullanıcı): dünya silinmez, hep olduğu gibi kalır
                    self.app.store.seal(self.world_id, g.to_save())
                    self.world_id = None                     # bundan sonra hiçbir şey yazılmaz
                if not g.game_over and g.rules.get("instant_respawn"):
                    g.respawn()                              # v1.0.0.3.4 dünya kuralı: hemen yeniden doğ
                    if getattr(g, "corpse_note", None):
                        g.msg(g.corpse_note, 4)
                else:
                    self.open_panel(DeathPanel(self))
            else:
                try:
                    self._open_requested(g)
                except Exception:                                # 1.0.0.4.4: pencere kurulamazsa istek düşer, oyun donmaz
                    oops("pencere")
                    g.open_chest = g.open_campfire = g.ui_request = None
                    g.open_craft = False
                    g.msg("Bu pencere açılamadı, hata kaydedildi.", 3)
            self.autosave_t += dt
            if g.want_save and not g.dead:                       # 1.0.0.4.2: seferde her adım güvenceye alınır
                g.want_save = False
                self.save_game(quiet=True)
            if self.autosave_t >= C.AUTOSAVE_INTERVAL and not g.dead:
                self.save_game(quiet=True)
        if g.sounds:
            for name in set(g.sounds):
                self.app.play(name)
            g.sounds.clear()
        rain = g.health.rain if (self.panel is None and getattr(g, "depth", 0) == 0 and
                                 not (hasattr(g, "snowing") and g.snowing())) else 0.0
        if rain and g.shelter.get("sheltered"):
            rain *= 0.35                               # çatı altında yağmur boğuk duyulur
        self.app.rain_loop(rain)
        self._amb_t = getattr(self, "_amb_t", 0.0) - dt
        if self._amb_t <= 0:
            self._amb_t = 1.0
            self.app.ambience(g)                       # v1.0.0.3.4 ambiyans + müzik
            from game.audio_map import volume_for
            g.ambient_muted = volume_for(self.app.settings, "ambient_day") <= 0   # PDF ortam/canlı sesleri
        self._panel_watch(dt)
        try:
            self.view.render()
        except Exception:                              # yarım kalan kare: kullanılmayan çizimler temizlenir, takılı görüntü kalmaz
            oops("görüntü")
            for q in (self.view.floor_pool, self.view.obj_pool, self.view.fx_pool):
                q.end()
        safe("göstergeler", self._update_hud)
        from ui.v1044_show import enforce as _enf44
        safe("aç kapat", _enf44, self)                      # 1.0.0.4.4: kapatılan parçalar ekranda hiç durmaz

    def _open_requested(self, g):
        """Oyun mantığının açılmasını istediği pencere."""
        if g.open_campfire is not None:
            self.open_panel(CampfirePanel(self, g.open_campfire))
        elif g.open_chest is not None and g.open_chest["kind"] in ("cargo_platform", "cargo_wagon", "minecart"):
            from ui.v1041_cargo import CargoPanel            # 1.0.0.4.1 yük platformu ve vagonu
            self.open_panel(CargoPanel(self, g.open_chest))
        elif g.open_chest is not None:
            from ui.v1043_inv import ChestPanel
            self.open_panel(ChestPanel(self, g.open_chest))
        elif g.open_craft:
            st = g.open_craft if isinstance(g.open_craft, str) else None
            g.open_craft = False
            self.open_panel(CraftPanel(self, station=st))
        elif getattr(g, "ui_request", None):
            self._ui_request(g)

    def _panel_watch(self, dt):
        """1.0.0.4.4: pencere açık sayılıyor ama ekranda yoksa dünya durmuş kalıyordu (donma). Yarım saniyede bırakılır."""
        p = self.panel
        if p is None or p.get_root_window() is not None:
            self._pw_t = 0.0
            return
        self._pw_t = getattr(self, "_pw_t", 0.0) + dt
        if self._pw_t < 0.5:
            return
        self._pw_t = 0.0
        self.app.log_crash("[pencere] ekranda olmayan pencere bırakıldı: %s" % type(p).__name__)
        q = getattr(p, "under43", None)
        while q is not None and q.get_root_window() is None:
            q = getattr(q, "under43", None)
        self.panel = q
        g = self.game
        if q is None and g is not None:
            g.open_chest = g.open_campfire = None
            g.open_craft = False

    def _clock_tap(self, w, touch):
        if self.edit is not None or self.game is None or self.panel is not None or not w.opacity or \
                not w.collide_point(*touch.pos):
            return False
        from ui.v1043_calendar import CalendarPanel
        self.app.play("click")
        self.open_panel(CalendarPanel(self))
        return True

    def _ui_request(self, g):
        """v0.4.0: oyun mantığının istediği pencereler (NPC konuşması, evcil hayvan, köy, ticaret)."""
        kind, arg = g.ui_request
        g.ui_request = None
        if kind == "build43":                                 # 1.0.0.4.3: eldeki kalıntı parçası inşa çubuğunda konur
            self.toggle_build(True)
            self.build_bar.pick43(arg)
            return
        if kind == "mat44":                                   # 1.0.0.4.4: eldeki blok (Cam Blok, Mermer...) inşa çubuğunda konur
            from game.v1039.blocks import BLOCK
            self.toggle_build(True)
            self.build_bar.pick43(BLOCK)
            g.build_set_mat(arg)
            return
        from ui.v1037 import ui_request as _ui1037          # v1.0.0.3.7 yerleşim / topluluk pencereleri
        if _ui1037(self, kind, arg):
            return
        if kind == "dev44":                                 # 1.0.0.4.4 devre penceresi
            from ui.v1044_dev import DevPanel
            if arg in g.world.objects:
                self.open_panel(DevPanel(self, arg))
            return
        if kind == "modwin44":                              # 1.0.0.4.4 mod penceresi
            from ui.v1044_modwin import ModWindow
            from game.v1044.modwin44 import windows as _mw44
            if arg in _mw44(g):
                self.open_panel(ModWindow(self, arg))
            return
        if kind == "corpse44":                              # 1.0.0.4.4 cesedin içi
            from ui.v1044_corpse import CorpsePanel
            from game.v1044.corpse44 import by_id
            if by_id(g, arg) is not None:
                self.open_panel(CorpsePanel(self, arg))
            return
        if kind == "lock43":                                # 1.0.0.4.3 Kilit Sandığı şifresi
            from ui.v1043_lock import CodePanel
            self.open_panel(CodePanel(self, arg[0], arg[1]))
            return
        if kind == "ever":                                  # 1.0.0.4.3 Tarım ve Doğa pencereleri
            from ui.v1043_view import open_view
            open_view(self, "ever", arg)
            return
        if kind == "sefer":                                 # 1.0.0.4.2 Sefer Modu pencereleri
            from ui.v1042_sefer import request as _sf42
            _sf42(self, arg)
            return
        from ui.panels4 import DialoguePanel, VillagePanel, TradePanel
        from ui.v1043_pets import PetsWindow
        if kind == "talk" and arg in g.npcs:
            self.open_panel(DialoguePanel(self, g.npcs[arg]))
        elif kind == "trade" and arg in g.npcs:
            self.open_panel(TradePanel(self, g.npcs[arg]))
        elif kind == "pet":
            self.open_panel(PetsWindow(self, focus=arg))
        elif kind == "village" and arg in g.vstates:
            self.open_panel(VillagePanel(self, arg))
        elif kind == "crane" and arg in g.world.objects:          # v1.0.0.3.5 vinç
            from ui.pause import CranePanel
            self.open_panel(CranePanel(self, g.world.objects[arg]))
        elif kind == "teleport" and arg in g.world.objects:       # 1.0.0.4 ışınlanma ağı
            from ui.v1040_teleport import TeleportPanel
            self.open_panel(TeleportPanel(self, g.world.objects[arg]))
        elif kind == "elevator" and arg in g.world.objects:       # v0.5.1 asansör
            from ui.pause import ElevatorPanel
            self.open_panel(ElevatorPanel(self, g.world.objects[arg]))

    def open_market(self):
        if self.game is not None and not getattr(self.game, "is_client", False):
            from ui.panels6 import MarketPanel
            p = MarketPanel(self.app, game=self.game)
            self.open_panel(p)

    def apply_profile_look(self):
        """v1.0.0.3.4: giriş ekranında seçilen karakter görünümü (oyuncu profili) dünyaya uygulanır; dünyada açılan
        görünümler profile, profildeki açık görünümler dünyaya eklenir. Başlangıç eşyası dünya başına bir kez."""
        g = self.game
        if g is None or getattr(g, "is_client", False):
            return
        s = self.app.settings
        prof = set(s.get("cosmetics_unlocked") or [])
        if not set(g.cosmetics) <= prof:
            self.app.set_setting("cosmetics_unlocked", sorted(prof | set(g.cosmetics)))
        g.cosmetics |= prof
        look = s.get("look") or {}
        for k, v in look.items():
            if k in g.look:
                g.look[k] = v
        if look and not getattr(g, "start_item_given", False):
            g.give_start_item()

    def open_creative(self, tab="inv"):
        g = self.game
        if g is not None and g.rules.get("creative") and not getattr(g, "is_client", False):
            from ui.v1044_creative import CreativePanel44 as CreativePanel
            if self.panel is not None:                 # 1.0.0.4.4: çantanın kenarı arkadan taşmasın; X yine çantaya döndürür
                self.panel.dismiss(animation=False)
            self.open_panel(CreativePanel(self, tab=tab))

    def creative_tap(self, tx, ty):
        """Yaratıcı araç: dokunulan karoda uygula (büyük temizleme onay ister)."""
        g = self.game
        st = g._cr()
        st["cursor"] = (tx, ty)
        st["cursor_t"] = g.play_time
        r = g.creative_apply(tx, ty)
        if r == "confirm":
            from ui.creative import ConfirmBox
            self.open_panel(ConfirmBox(self, "Bu alandaki bütün nesneler silinecek (yarıçap %d). Emin misin?\n"
                                             "İstersen sonra Geri Al ile geri getirebilirsin." % st["radius"],
                                       lambda: g.creative_apply(tx, ty, confirm=True)))
        self._creative_bar_sync()

    def _creative_bar_sync(self):
        g = self.game
        on = g is not None and g.rules.get("creative") and bool(g.__dict__.get("_creative", {}).get("tool"))
        bar = getattr(self, "creative_bar", None)
        if on:
            if bar is None:
                from ui.creative import CreativeToolBar
                bar = self.creative_bar = CreativeToolBar(self)
            want = self.app.settings.get("creative_bar", "row")
            wh = (self.root.width, self.root.height, self.hotbar_box.x, self.hotbar_box.top)
            if bar.parent is None or bar.layout != want or getattr(bar, "_wh", None) != wh:
                bar._wh = wh   # v1.0.0: hızlı erişimin üstünde (hızlı erişim görünür)
                bar.place_on(self.root.width, self.root.height, self.hotbar_box)
                if bar.parent is None:
                    self.root.add_widget(bar)
                self.hint.opacity = 0
            bar.refresh()
        elif bar is not None and bar.parent is not None:
            self.root.remove_widget(bar)
            self.hint.opacity = 1

    def open_map(self):
        g = self.game
        if g is not None and getattr(g, "shadow_blind", 0.0) > 0:      # v1.0.0.3.6 siyah gaz
            g.msg("Siyah gazın içinde harita görünmüyor.", 2.0)
            return
        self.open_panel(MapPanel(self))

    def open_pets(self):
        if self.game is not None and not getattr(self.game, "is_client", False):
            from ui.v1043_pets import PetsWindow
            self.open_panel(PetsWindow(self))

    def _mp_ended(self, why):
        """Misafir: Host kapandı ya da bağlantı geri gelmedi. v0.5.1 Host devri: misafir isterse dünyanın
        elindeki güncel kopyasını kendi cihazına kaydedip tek başına (ya da yeni Host olarak) sürdürebilir."""
        g = self.game
        snap = None
        try:
            if g is not None and getattr(g, "is_client", False):
                snap = g.takeover_save()
        except Exception as e:
            self.app.log_crash("devralma kopyası: %r" % e)
            snap = None
        self.session = None
        self.game = None
        self.app.sm.current = "mp"
        mp = self.app.mp
        if mp is not None:
            mp.show("join", note="[color=ff9a88]Oturum sona erdi: %s[/color]\nHost dünyası Host'un cihazında "
                                 "kayıtlı; Host tekrar açınca yeniden katılabilirsin." % why)
        if snap is not None:
            from ui.multiplayer import TakeoverPanel
            TakeoverPanel(self.app, snap, why).open()

    def takeover_world(self, snap):
        """Host devri: dünyanın kopyasını yeni bir kayıt olarak açar; misafir artık bu dünyanın sahibidir."""
        app = self.app
        g = Game.from_save(snap)
        wid = app.store.new_id(g.world_name)
        self.start(g, wid)
        self.save_game(quiet=True)
        g.msg("Dünyayı devraldın: artık bu kopyanın sahibisin. İstersen Duraklat'tan arkadaşını davet et.", 6)
        g.journal_event("Dünya devralındı (Host ayrıldı)")
        app.sm.current = "game"

    def open_chat(self):
        if getattr(self, "session", None) is not None:
            from ui.multiplayer import ChatPanel
            self.open_panel(ChatPanel(self))

    def open_host_panel(self):
        from game.net.session import HostSession
        adm = getattr(getattr(self, "session", None), "admin", None)
        if adm is not None and getattr(adm, "srv", False):     # 1.0.0.4 sahipsiz sunucu: yönetici girişi ya da yönetim
            from ui.multiplayer import HostPanel
            from ui.v1040_mp import AdminLogin
            self.open_panel(HostPanel(self) if adm.on else AdminLogin(self))
            return
        if isinstance(getattr(self, "session", None), HostSession):
            from ui.multiplayer import HostPanel
            self.open_panel(HostPanel(self))

    def invite_lan(self):
        """Oyun içinden: bu dünyayı aynı ağdaki bir arkadaşa aç (lobisiz)."""
        from game.net.session import HostSession, mp_allowed, MP_BLOCKED
        g = self.game
        if g is None or getattr(self, "session", None) is not None:
            return
        if not mp_allowed(g.mode):
            g.msg(MP_BLOCKED.get(g.mode, "Bu modda çok oyunculu yok."), 4)
            return
        if getattr(g, "mods", {}):
            g.msg("Modlu dünyalar çok oyunculuda desteklenmiyor. Bu dünya tek oyunculuda açık.", 5)
            return
        store = getattr(self.app, "mp_store", None)
        name = (store.data["name"] if store else "") or "Host"
        wid = self.world_id
        s = HostSession(g, name, accept="ask", lobby=False,
                        save_fn=lambda: wid and self.app.store.save(wid, g.to_save()))
        try:
            s.open_lan()
        except OSError as e:
            g.msg("Dünya açılamadı: %s" % e, 4)
            return
        self.session = s
        g.msg("Dünyan aynı ağa açıldı. Adres: %s  ·  Oda kodu: %s" % ("  ".join(s.addresses()) or "?", s.code), 8)

    def invite_bt(self):
        """v0.5.1: bu dünyayı eşleşmiş bir telefona Bluetooth ile aç (Android)."""
        from game.net.session import HostSession, mp_allowed, MP_BLOCKED
        from game.net import bt
        g = self.game
        if g is None or getattr(self, "session", None) is not None:
            return
        if not mp_allowed(g.mode):
            g.msg(MP_BLOCKED.get(g.mode, "Bu modda çok oyunculu yok."), 4)
            return
        if getattr(g, "mods", {}):
            g.msg("Modlu dünyalar çok oyunculuda desteklenmiyor. Bu dünya tek oyunculuda açık.", 5)
            return
        ok, why = bt.adapter_state()
        if not ok:
            g.msg(why, 5)
            return

        def go(granted):
            if not granted:
                g.msg("Bluetooth izni verilmedi.", 4)
                return
            store = getattr(self.app, "mp_store", None)
            name = (store.data["name"] if store else "") or "Host"
            wid = self.world_id
            s = HostSession(g, name, accept="ask", lobby=False,
                            save_fn=lambda: wid and self.app.store.save(wid, g.to_save()))
            s.open_bt()
            self.session = s
            bt.make_discoverable(300)                    # v1.0.0.3.4: eşleşmemiş misafir taramada bulsun
            g.msg("Bluetooth açıldı. Arkadaşın: Çok Oyunculu > Bluetooth > Tara ya da eşleşmiş cihazlardan seni seçsin.", 8)
        bt.request_permissions(lambda gr: Clock.schedule_once(lambda dt: go(gr), 0))

    def _open_dev44(self):
        from game.v1044.dev44 import has_gear
        o = has_gear(self.game)
        if o is not None and self.panel is None:
            from ui.v1044_dev import DevPanel
            self.open_panel(DevPanel(self, o["id"]))

    def _dev44_hud(self, g):
        """Tek dokunuşta çalışan devre parçasının önündeyken büyük düğmenin üstünde küçük Ayar düğmesi."""
        from game.v1044.dev44 import has_gear
        if self.view.__dict__.get("link44"):
            from ui.v1044_dev import tick_link
            tick_link(self)
        b, a = self.btn_dev44, self.btn_act
        on = has_gear(g) is not None and "dev" not in self.user_hidden() and self.edit is None and not self.view.__dict__.get("link44")
        if on:
            z = a.height * 0.68
            b.size = (z, z)
            b.pos = (a.x + a.width / 2.0 - z / 2.0, a.y + a.height + self.height * 0.012)
            if a.disabled:                                      # Vur / Topla kapalıysa onun yerinde durur
                b.pos = (self.width - z * 1.6, self.height * 0.2)
        if on == b.disabled:
            b.disabled, b.opacity = not on, 1 if on else 0
            if on:
                b.set_show(self.app.settings.get("button_style", "both"))
        if not on and b.x > -9000:
            b.x = -9999

    def _update_hud(self):
        g = self.game
        from game.guard import safe as _sf44
        _sf44("devre düğmesi", self._dev44_hud, g)
        from ui.v1044_modes import tick as _mt44
        _sf44("mod hedefi", _mt44, self, g)
        from ui.v1044_ghost import tick as _gt44
        _sf44("hayalet", _gt44, self, g)
        self.stats.set(g.player, g.health)
        self._cond_air_shift()
        self.hud1035.update(g)
        has_pets = bool(g.all_pets()) if hasattr(g, "all_pets") else False
        if has_pets != getattr(self, "_pets_vis", None):
            self._pets_vis = has_pets
            self.apply_layout(self.layout)
        self._ctx_t = getattr(self, "_ctx_t", 0) + 1
        if self._ctx_t % 3 == 0 and getattr(g, "is_client", False):        # 1.0.0.4.1: misafirde köylü önünde Konuş
            from ui.i18n import t as _t
            talk_ = (g.npc_in_front() or g.kid_near44()) is not None and not g.ride
            if self.app.settings.get("button_mode") != "split" or talk_:
                ctx = getattr(self, "_ctx", "attack")
                label, ic = ("Konuş", "hand") if talk_ else ("İn", "hand") if g.ride else \
                    (g.CTX_LABELS.get(ctx, "Vur"), g.CTX_ICONS.get(ctx, "sword"))
            else:
                label, ic = "Vur / Topla", "sword"
            if self.btn_act.icon != ic:
                self.btn_act.icon = ic
            if self.btn_act.text != _t(label):
                self.btn_act.text = _t(label)
        if self._ctx_t % 3 == 0 and not getattr(g, "is_client", False) and not getattr(g, "ghost", False):   # bağlama göre eylem tuşu
            label = "Vur / Topla"
            if g.build is not None:
                label = "Kaldır" if g.build["remove"] else "İnşa Et"
            elif (g.npc_in_front() or g.kid_near44()) is not None:
                label = "Konuş"
            elif getattr(g, "mount", None) is not None:
                label = "İn / Vur"
            elif getattr(g, "fishing", None):            # v0.5.0
                label = "Çek!" if g.fishing.get("state") == "bite" else "Oltayı Çek"
            elif getattr(g, "boat", None) is not None:
                label = "Karaya İn"
            elif getattr(g, "ride", None):               # 1.0.0.4.3: Maden Arabası ve Yük Vagonu
                label = "İn"
                if self.btn_act.icon != "hand":
                    self.btn_act.icon = "hand"
            elif g.front_farmland() is not None and g.front_farmland()["data"].get("crop"):
                label = "Hasat"
            else:
                ob = g.find_target_object()
                k_ = ob["kind"] if ob else None
                lb = {"dig_site": "Kaz", "raft": "Bin", "boat": "Bin", "minecart": "Bin", "cargo_wagon": "Bin", "camp_flag": "Kampı Topla",
                      "tent": "Uyu", "bedroll": "Uyu", "display_case": "Al", "display_shelf": "Al",
                      "aquarium": "Al", "pedestal": "Al"}.get(k_)
                if lb and not (lb == "Al" and not ob["data"].get("item")):
                    label = lb
                    ic_ = "bed" if lb == "Uyu" else "hand"         # 1.0.0.4.4: önceki hedefin simgesi kalmasın
                    if self.btn_act.icon != ic_:
                        self.btn_act.icon = ic_
                from game.v1040.feedback import PORTAL_LABEL, dig_target
                if k_ in PORTAL_LABEL:                     # 1.0.0.4: Yukarı Çık / Aşağı İn / İçeri Gir
                    label = PORTAL_LABEL[k_]
                    if self.btn_act.icon != "hand":
                        self.btn_act.icon = "hand"
                elif k_ in ("broken_rail", "weak_support", "broken_cart", "old_lantern"):
                    label = "Onar"
                elif ob is None:
                    dt_ = dig_target(g)
                    if dt_ is not None and dt_[2] != "no":
                        label = "Kaz" if dt_[2] == "dig" else "Doldur" if dt_[3] < 0 else "Yükselt"
                        ic_ = "pickaxe" if dt_[2] == "dig" else "hand"
                        if self.btn_act.icon != ic_:
                            self.btn_act.icon = ic_
            if label == "Vur / Topla":
                from game.guard import safe as _safe           # 1.0.0.4.4: düğme ne olacağını yazar (Aç, Bas, Çevir, Dinlen, Sök...)
                from game.v1044.touch44 import label as _lb44
                q44 = _safe("eylem yazısı", _lb44, g)
                if q44 and not (q44[0] == "Yerleştir" and self.app.settings.get("button_mode") == "split"):
                    label = q44[0]
                    if self.btn_act.icon != q44[1]:
                        self.btn_act.icon = q44[1]
            if label == "Vur / Topla" and not (self.app.settings.get("button_mode") == "split"):
                ctx = getattr(self, "_ctx", "attack")         # v1.0.0.3.4 tek eylem düğmesi
                label = g.CTX_LABELS.get(ctx, "Vur")
                ic = g.CTX_ICONS.get(ctx, "sword")
                if self.btn_act.icon != ic:
                    self.btn_act.icon = ic
            if (label in ("Vur / Topla", "Vur", "Topla") or (label == "Kullan" and getattr(self, "_ctx", "") == "interact")) \
                    and getattr(g, "mount", None) is None:
                fx_, fy_ = g.front_point(20)
                pa = g.animals.nearest_to_point(fx_, fy_, 30, pets=True)
                if pa is not None and pa.pet and hasattr(g, "animal_product_ready") and g.animal_product_ready(pa):
                    label = "Ürün Topla"               # 1.0.0.4.3: ürünü olmayan evcil hayvan tuşu kapmaz
            from ui.i18n import t as _t
            label = _t(label)
            if self.btn_act.text != label:
                self.btn_act.text = label
        self.minimap.update(g, 1 / 30.0)
        sess = getattr(self, "session", None)
        on = sess is not None
        if on != getattr(self, "_mp_vis", None):
            self._mp_vis = on
            self.apply_layout(self.layout)
        if on:
            from ui.v1040_mp import plate_text
            ptxt = plate_text(g, sess)
            if ptxt:
                txt = ptxt
                n = len(getattr(sess, "requests", []))
                if n:                                      # 1.0.0.4: içeride oyuncu varken gelen istek de görünür
                    txt = "[color=ffd27a]%d katılma isteği[/color]" % n
            else:
                n = len(getattr(sess, "requests", []))
                txt = ("[color=ffd27a]%d katılma isteği[/color]" % n) if n else "[color=c8c0b0]Arkadaşın bekleniyor…[/color]"
            if getattr(sess, "reconnecting", 0) and getattr(g, "is_client", False) and sess.conn is None:
                txt = "[color=ffd27a]Yeniden bağlanıyor…[/color]"
            if self.mp_plate.text != txt:
                self.mp_plate.text = txt
        from game.health import CONDITIONS, DERIVED
        names = ["[color=ff9a88]%s[/color]" % CONDITIONS[c]["name"] for c in g.health.conditions] + \
                ["[color=ffd27a]%s[/color]" % DERIVED[d] for d in g.health.derived()]
        txt = ("  ".join(names[:2]) + ("  +%d" % (len(names) - 2) if len(names) > 2 else "")) if names else \
            "[color=a8f0a0]Sağlıklı[/color]"
        if g.dead:
            pass
        self._cond_txt = txt
        if not self.app.settings.get("cond_min", False) and self.cond_btn.text != txt:
            self.cond_btn.text = txt
        tags = []
        if g.shelter["sheltered"]:
            tags.append("Barınakta")
        if g.warm:
            tags.append("Isınıyor")
        if g.health.rain > 0:
            tags.append("Yağmur")
        if g.sitting:
            tags.append("Oturuyor")
        if g.bedwait:                                  # 1.0.0.4: çok oyunculuda yatakta bekliyor
            n_ = g.bedwait.get("n") or g.sleep_count()
            tags.append("Yatıyor %d/%d" % tuple(n_))
        if g.running:
            tags.append("Koşuyor")
        if g.ride:
            tags.append("Arabada")
        if g.depth > 1 and g.hot_at41(g.player.x, g.player.y) > 0.05:          # 1.0.0.4.1
            tags.append("[color=ffb070]Sıcak bölge![/color]")
        zn_ = g.zone39() if hasattr(g, "zone39") else None        # 1.0.0.4.4: içinde bulunulan bölge hep yazar (Yoğun Sis...)
        if zn_:
            from game.v1039.zones import ZONES as _ZN
            tags.append("[color=dfe8f0]%s[/color]" % _ZN[zn_]["name"])
        mp_ = g.mounted_pet() if hasattr(g, "mounted_pet") else None
        if mp_ is not None:
            tags.append("[color=a8f0a0]%s · enerji %d[/color]" % (mp_.pet["name"], mp_.energy))
        if getattr(g, "fishing", None):
            tags.append("Balık tutuyor")
        vl_, vs_ = g.village_here() if hasattr(g, "village_here") else (None, None)
        if vl_ is not None:
            tags.append("[color=ffd27a]%s · Sv %d[/color]" % (vl_["v"]["name"], vs_["level"]))
        if g.blocking:
            tags.append("Savunuyor")
        from game.combat import buff_name
        for k, v in g.buffs.items():
            tags.append("[color=c0a0ff]%s %ds[/color]" % (buff_name(k), v[1]))
        boss = next((b for b in g.bosses if b.alive), None)
        if boss:
            from game.bosses import BOSSES
            self.boss_bar.opacity = 1
            self.boss_lbl.text = "%s  [size=%d]%d. aşama[/size]" % (
                BOSSES[boss.bid]["name"], self.boss_lbl.font_size * 0.8, boss.phase + 1)
            self.boss_hp.show(self.app.sprites, boss.bid, max(0, boss.hp) / float(boss.max_hp or 1))
        else:
            self.boss_bar.opacity = 1 if self.edit is not None else 0
        if g.depth > 0:
            from game.biomes import GAS_FLOOR
            if g.world.tile_at(int(g.player.x // 32), int(g.player.y // 32)) == GAS_FLOOR:
                tags.append("[color=b8f070]Zehirli gaz![/color]")
            head = "%s · %s\n[color=e0c070]%d. Katman[/color] · [color=c8e0a0]%s[/color]" % (g.date_text(), g.hour_text(), g.depth,
                                                                                          g.biome_name())
        else:
            w_ = g.weather()                     # v0.5.0 mevsim ve hava olayı
            head = "%s · %s · [color=f0d890]%s[/color]\n[color=c8e0a0]%s[/color]%s%s" % (
                g.date_text(), g.hour_text(), g.season_name, g.biome_name(), " · Gece" if g.is_night() else "",
                (" · [color=a8d0f0]%s[/color]" % w_["name"]) if w_ else "")
            ev = g.event_id()
            if ev:
                from game.seasons import EVENTS as _EV
                tags.append("[color=f0c0f0]%s[/color]" % _EV[ev]["name"])
        if self.clock_plate.text != head:
            self.clock_plate.text = head
            self.clock_plate.fit()
        tg = "\n".join(tags[:5])
        if self.edit is not None and len(tags) < 3:         # düzenleyicide yeri ve boyutu görünsün
            tg = "[color=c0a0ff]Güç 12s\nEnerji 7s\nHız 9s[/color]\n[color=f0c0f0]Göç Dönemi[/color]"
        if self.tags_lbl.text != tg:
            self.tags_lbl.text = tg
        if self.app.settings.get("show_coords", True):
            sx, sy = getattr(g, "surface", g.world).spawn_tile
            ct = "X %d   Y %d%s" % (int(g.player.x // 32) - sx, int(g.player.y // 32) - sy,
                                     ("   Derinlik %d" % g.depth) if g.depth else "")
        else:
            ct = ""
        if self.coord_plate.text != ct:
            self.coord_plate.text = ct
        if g.build is not None:
            self.build_bar.update()
        msgs = [m[0] for m in g.messages[-3:]]
        if g.craft_queue:
            rid, left = g.craft_queue[0]
            msgs.append("Üretiliyor: %s (%d sn)%s" % (ITEMS[g.recipe_by_id[rid]["out"]]["name"], max(0, left) + 0.99,
                                                      "  +%d" % (len(g.craft_queue) - 1) if len(g.craft_queue) > 1 else ""))
        self.msg_lbl.text = "\n".join(msgs)
        from ui.hud_v1036 import place_armor_bar
        anc = self.coord_plate if self.coord_plate.opacity > 0 and self.coord_plate.width > 0 else self.minimap
        place_armor_bar(self.armor_bar, anc)
        self.armor_bar.set(g)
        self._update_captions()
        self._update_tutorial(g)
        self.fps_lbl.text = ("FPS %d" % Clock.get_fps()) if self.app.settings["show_fps"] or self.edit is not None else ""
        if g.inventory.version != self._inv_version or g.hotbar_index != self._hot_index:
            self._inv_version = g.inventory.version
            self._hot_index = g.hotbar_index
            for s in self.hotbar:
                s.set(g.inventory.slots[s.index], selected=(s.index == g.hotbar_index))
            it = g.selected_item()
            if it:
                cat = ITEMS[it]["cat"]
                tip = {"food": "Kullan = ye", "drink": "Kullan = iç", "medical": "Kullan = tedavi", "other": "Kullan",
                       "placeable": "Kullan = önüne yerleştir",
                       "tool": "Vur/Topla ile kullan", "weapon": "Vur/Topla ile saldır"}.get(cat, "")
                if ITEMS[it].get("tool") == "light":        # 1.0.0.4.4: ışıklar kendiliğinden yanar
                    tip = "Karanlıkta kendiliğinden yanar" if it == "endless_lantern" else "Elindeyken yanar, zamanla biter"
                self.hint.text = "%s  ·  %s" % (ITEMS[it]["name"], tip) if tip else ITEMS[it]["name"]
            else:
                self.hint.text = ""

    # ------------------------------------------------------------ klavye
    def _kdown(self, win, key, scancode, codepoint, mods):
        name = KEYNAMES.get(key, codepoint or "")
        if codepoint == "ı":                         # Türkçe Q klavyede I harfi (oyuncu "ı"yı kendisi atamadıysa)
            from ui.inputmap import bindings as _kb
            name = "ı" if "ı" in _kb(self.app.settings).values() else "i"
        if text_input_focused():
            if key == 27:
                return False                # önce klavye kapanır; pencere açık kalır
            return False                    # yazı yazarken oyun kısayolları çalışmaz
        if key == 27:  # Esc / Android geri tuşu
            from kivy.uix.modalview import ModalView
            from ui.sidepanel import leave
            top = [w for w in Window.children if isinstance(w, ModalView)]
            if top:                         # en üstteki pencere; 1.0.0.4.3: çarpı gibi bir öncekine döner
                leave(top[0].dismiss)
            elif self.panel:
                leave(self.panel.dismiss)
            elif self.edit is not None:
                self._edit_done(None)
            elif self.game is not None and self.game.build is not None:
                self.toggle_build(False)
            else:
                self.open_panel(PauseMenu(self))
            return True
        if getattr(self, "_capture", None) is not None:     # tuş atama bekleniyor (Ayarlar > Kontroller)
            cb = self._capture
            self._capture = None
            cb(name)
            return True
        self.keys.add(name)
        rep = name in self._kd_t                           # 1.0.0.4: basılı tutulan tuşun tekrarı yeni basış sayılmaz
        self._kd_t[name] = key                             # (süreye bakılmaz: takılan karede tekrar geç gelebilir)
        if isinstance(self.panel, InventoryPanel):
            return self._bag_key(name, rep, mods)
        if self.panel is None and self.game:
            from ui.inputmap import bindings
            kb = bindings(self.app.settings)
            acts = {"use": lambda: self.game.use_selected(), "inventory": lambda: self._open_bag(),
                    "craft": lambda: self.open_panel(CraftPanel(self)),
                    "health": lambda: self.open_panel(HealthPanel(self)),
                    "map": lambda: self.open_map(), "journal": lambda: self.open_panel(JournalPanel(self)),
                    "build": lambda: self.toggle_build(), "dodge": lambda: self.game.dodge(*self._move_vec()),
                    "pets": lambda: self.open_pets()}
            by_key = {v: a for a, v in kb.items() if a in acts or a == "rotate"}
            if len(name) == 1 and name in "123456789":
                self.game.hotbar_index = int(name) - 1
            elif name == "0":
                self._open_bag()         # 10. yuva = çanta
            elif name == "k":
                self.open_panel(InventoryPanel(self))
            elif by_key.get(name) == "rotate" and self.game.build is not None:
                self.game.build_rotate()
            elif by_key.get(name) == "inventory" and rep:
                pass                                       # çantayı kapatan tuş hâlâ basılı: yeniden açılmasın
            elif by_key.get(name) in acts:
                acts[by_key[name]]()
            elif name == "enter" and self.game.build is not None:
                self.build_bar._confirm()
        return False

    def _bag_key(self, name, rep, mods):
        """1.0.0.4 (kullanıcı): çanta açıkken düğmelerin klavye tuşları (Ayarlar > Klavye / Fare'den değişir)."""
        from kivy.uix.modalview import ModalView
        from ui.inputmap import bindings, bag_action, SHIFTS
        pn = self.panel
        if rep or name in SHIFTS or any(isinstance(w, ModalView) and w is not pn for w in Window.children):
            return False                                   # üstte başka pencere (ör. eşya kartı) var
        act = bag_action(bindings(self.app.settings), name, "shift" in (mods or ()))
        btn = {"bag_use": pn.btn_use, "bag_drop": pn.btn_drop, "bag_drop_all": pn.btn_drop_all, "bag_del": pn.btn_del,
               "bag_split": pn.btn_split, "bag_sort": pn.btn_sort, "bag_equip": pn.btn_equip}.get(act)
        if act == "inventory":
            pn.dismiss()
        elif btn is not None:
            btn.dispatch("on_release")                     # düğmeye basmakla aynı yol
        return btn is not None or act == "inventory"

    def pad_action(self, action):
        """Kumanda tuşuna basıldı (basılı tutulan eylemler _controls'ta okunur)."""
        g = self.game
        if action is None or g is None or self.app.sm.current != "game":
            return
        if action == "pause":
            if self.panel is not None:
                self.panel.dismiss()
            else:
                self.open_panel(PauseMenu(self))
            return
        if self.panel is not None:
            if action in ("inventory", "dodge"):
                self.panel.dismiss()                 # B / Y: açık pencereyi kapatır
            return
        if action == "use":
            g.use_selected()
        elif action == "dodge":
            g.dodge(*self._move_vec())
        elif action == "inventory":
            self.open_panel(InventoryPanel(self))
        elif action == "build":
            self.toggle_build()
        elif action == "map":
            self.open_panel(MapPanel(self))
        elif action in ("prev", "next"):
            from game.game_state import HOTBAR as _HB
            g.hotbar_index = (g.hotbar_index + (1 if action == "next" else -1)) % _HB

    def _move_vec(self):
        mx, my, *_ = self._controls()
        return (mx, my) if (mx or my) else self.joy.vec

    def _kup(self, win, key, *a):
        self.keys.discard(KEYNAMES.get(key, ""))
        for n in [n for n, k in self._kd_t.items() if k == key]:     # "ı" gibi adı değişen tuşlar da bırakılır
            self._kd_t.pop(n)
            self.keys.discard(n)
        return False

    # ------------------------------------------------------------ kayıt
    def save_game(self, quiet=False):
        if not self.world_id or self.game is None or self.game.game_over or getattr(self.game, "is_client", False) or \
                getattr(self.game, "ghost", False):           # 1.0.0.4.4: hayalet dünyası bir daha yazılmaz
            return
        try:
            self.app.store.save(self.world_id, self.game.to_save())
            self.autosave_t = 0.0
            self.write_cover()
            if not quiet:
                self.game.msg("Oyun kaydedildi.")
        except Exception as e:                       # 1.0.0.4.4: kayıt hatası her karede yinelenip oyunu dondurmasın
            self.autosave_t = 0.0
            if not isinstance(e, OSError):
                oops("kayıt")
            self.game.msg("Kayıt başarısız: %s" % e, 4)

    def write_cover(self):
        """v0.5.1 kayıtlı dünya kapak resmi: oyuncunun çevresinin küçük haritası (96×60)."""
        g = self.game
        try:
            from ui.sprites import MAP_COLORS
            w = getattr(g, "surface", g.world)
            p = g.player
            if getattr(g, "depth", 0):
                cx, cy = getattr(g, "_surface_pos", (p.x, p.y))
            else:
                cx, cy = p.x, p.y
            tx0, ty0 = int(cx // 32) - 72, int(cy // 32) + 45
            W_, H_ = 96, 60
            rows = []
            for y in range(H_):
                r = bytearray()
                for x in range(W_):
                    t = w.tile_at(tx0 + int(x * 1.5), ty0 - int(y * 1.5))
                    c = MAP_COLORS.get(t, (60, 60, 60))
                    r += bytes(c)
                rows.append(r)
            for dy in range(-1, 2):                      # oyuncunun yeri
                for dx in range(-1, 2):
                    rows[H_ // 2 + dy][(W_ // 2 + dx) * 3:(W_ // 2 + dx) * 3 + 3] = bytes((240, 200, 60))
            self.app.store.write_cover(self.world_id, W_, H_, rows)
        except Exception:
            pass                                          # kapak resmi isteğe bağlı: oyunu asla durdurmaz

    def load_game(self):
        data = self.app.store.load(self.world_id) if self.world_id else None
        if data is None:
            self.game.msg("Kayıt bulunamadı.")
            return
        self.start(Game.from_save(data), self.world_id)
        self.game.msg("Kayıt yüklendi.")

    def to_menu(self):
        self.app.rain_loop(0)
        self.app.ambience(None)
        self.app._loop_to("mus", None, 0)
        if self.game and not self.game.dead:
            self.save_game(quiet=True)
        sess = getattr(self, "session", None)
        if sess is not None:
            sess.close()
            self.session = None
            from ui.v1040_mp import keep_awake
            keep_awake(False)
            if self.game is not None:
                self.game.remote_players = {}
                self.save_game(quiet=True)
        self.app.sm.current = "menu"

    def end_adventure(self):
        self.game = None
        self.app.sm.current = "enter"


# ====================================================================== UYGULAMA
DEFAULT_SETTINGS = {"texture_pack": "yenitarz", "button_mode": "single", "ui_theme37": "liquid", "ui_mode37": "klasik", "ui_glass": "off", "glass_power": 0.7, "glass_on": True, "glass_blur": 0.6, "blur_on": True, "ui_glass_lq": "on", "bar_style": 3, "cond_min": False, "ui_sounds": True, "look_v1036": False, "volume": 0.6, "sound_on": True, "sfx_combat": True, "quality": "medium", "brightness": 1.0,
                    "fov": 1.0, "show_fps": False, "show_coords": True, "event_msgs": True, "left_handed": False, "button_scale": 1.0,
                    "layout": None, "player_name": "", "big_buttons": False, "hud_hidden": [],
                    "menu_scene": "random", "app_icon": "harf", "load_scene": "yol", "inner_scale": 1.0, "ui_scale": 0.9, "text_scale": 1.0,       # 1.0.0.4.4 (kullanıcı): arayüz boyutu varsayılanı %90
                    # v0.5.1
                    "stat_mode": "icons", "fps_limit": 60, "chunk_radius": 2, "input_mode": "touch",
                    "touch_style": "normal", "split_use": False, "split_dodge": False, "show_build": True,
                    "build_size": "normal", "build_buttons": "icon", "button_style": "both",
                    "creative_bar": "row",
                    "keybinds": {},
                    # v1.0.0.3.4
                    "safe_area": 0.0, "look": None, "cosmetics_unlocked": [],
                    "vol_music": 0.7, "vol_sfx": 1.0, "vol_ambient": 1.0, "vol_blocks": 1.0, "vol_hostile": 1.0,
                    "vol_friendly": 1.0, "vol_players": 1.0, "vol_weather": 1.0,
                    "subtitles": False, "effects": True, "show_weather": True, "tutorial": True,
                    "language": "tr", "beta": [], "gamepad": True, "padbinds": {}}


class WildForgeApp(App):
    title = "Wildera Survival"
    icon = "assets/branding/icon.png"

    def build(self):
        register_fonts()
        normalize_density()
        self.touch_filter = TouchFilter()
        self.touch_filter.install()
        from ui.theme import install_tap_focus
        if not os.environ.get("WF_NO_TAPFOCUS"):     # yalnızca karşılaştırma testi için kapatılabilir
            install_tap_focus()                       # v1.0.0.3.4: yazı kutusuna tek dokunuş klavyeyi açar
        try:
            Window.softinput_mode = "below_target"  # klavye açılınca yazı kutusu klavyenin üstünde kalır
        except Exception:
            pass
        self.settings = dict(DEFAULT_SETTINGS)
        self._settings_path = os.path.join(self.user_data_dir, "settings.json")
        try:
            with open(self._settings_path, encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                for k, v in data.items():
                    if k in DEFAULT_SETTINGS or k.startswith("look_v"):     # 1.0.0.4.4: bir kezlik geçiş işaretleri okunmuyordu
                        self.settings[k] = v                              # (tema ve mod seçimi her açılışta başa dönüyordu)
            if self.settings.get("big_buttons") and self.settings.get("button_scale", 1.0) == 1.0:
                self.settings["button_scale"] = 1.2          # eski ayardan geçiş
        except (OSError, ValueError):
            pass
        if self.settings.get("texture_pack") == "yeni":     # v1.0.0: Yeni paketi kaldırıldı
            self.settings["texture_pack"] = "dogal"
        if not self.settings.get("look_v1044"):     # 1.0.0.4.4 (kullanıcı): arayüz boyutu %90; elle değiştirilmiş boyut kalır
            self.settings["look_v1044"] = True
            if self.settings.get("glass_power", 0.7) <= 0.01:   # eski "Cam etkisi %0" bir kez: artık kendi kapatma düğmesi var
                self.settings.update(glass_power=0.7, glass_on=False)
            if abs(float(self.settings.get("ui_scale") or 1.0) - 1.0) < 0.001:
                self.settings["ui_scale"] = 0.9
        apply_ui_scale(self.settings.get("ui_scale", 0.9), self.settings.get("text_scale", 1.0))
        from ui.i18n import set_lang
        set_lang(self.settings.get("language", "tr"))
        ExceptionManager.add_handler(CrashGuard(self))
        from game import guard
        guard.SINK[0] = self.log_crash
        self.store = WorldStore(self.user_data_dir)
        from game.mods import ModStore
        self.mod_store = ModStore(self.user_data_dir)
        self.map_cache = {}
        if not self.settings.get("look_v1036"):     # v1.0.0.3.6: yeni Fantezi görünüm bir kez varsayılan olur
            self.settings["look_v1036"] = True
            self.settings["split_use"] = False      # v1.0.0.3.6 (kullanıcı): tek eylem düğmesi
            self.settings["split_dodge"] = False
            if self.settings.get("ui_theme", "klasik") == "klasik":
                self.settings["ui_theme"] = "fantezi"
            if self.settings.get("texture_pack", "dogal") == "dogal":
                self.settings["texture_pack"] = "fantezi"
            try:
                with open(self._settings_path, "w", encoding="utf-8") as f:
                    json.dump(self.settings, f)
            except OSError:
                pass
        if not self.settings.get("look_v1038"):     # v1.0.0.3.8 (kullanıcı): Yeni Tarz dünya görünümü varsayılan
            self.settings["look_v1038"] = True
            if self.settings.get("texture_pack", "fantezi").split("_")[0] in ("fantezi", "dogal"):
                self.settings["texture_pack"] = "yenitarz"
        if not self.settings.get("look_v1037"):     # v1.0.0.3.7 (kullanıcı): Klasik tema, Klasik mod varsayılan
            self.settings["look_v1037"] = True
            self.settings["ui_theme37"] = "klasik"
            self.settings["ui_mode37"] = "klasik"
            self.settings["bar_style"] = 3
        from ui.theme import start_theme_pass
        start_theme_pass()                          # v1.0.0.3.7: açık temada pencere yazıları okunur
        from ui.theme import start_theme_pass
        start_theme_pass()                          # v1.0.0.3.7: açık temada pencere yazıları okunur
        from ui.sprites import set_ui_theme37
        if not self.settings.get("look_v1043"):     # 1.0.0.4.3 (kullanıcı): Liquid Glass varsayılan tema
            self.settings["look_v1043"] = True
            self.settings["ui_theme37"] = "liquid"
        self.glass_state()
        self._theme_built = set_ui_theme37(self.settings.get("ui_theme37", "liquid"),
                                           self.settings.get("ui_mode37", "klasik"),   # v1.0.0.3.7 tema + mod
                                           self.settings.get("ui_glass") == "on")
        from ui.v1037_liquids import install as _lq_ui
        _lq_ui()                                    # v1.0.0.3.7: karışım sıvıları, buhar, boyalar
        from ui.v1037_vehicles import install as _veh_ui
        _veh_ui()                                   # v1.0.0.3.7: binilen araçların çizimi
        from ui.v1039_blocks import install as _blk_ui
        _blk_ui()                                   # 1.0.0.3.9: yapı bloğu çeşitlerinin çizimi
        from ui.v1043_walls import install as _wal43_ui
        from ui.v1043_blocks import install as _blk43_ui
        _blk43_ui()
        _wal43_ui()                                 # 1.0.0.4.3: 22 blok, desenler, 20 odun, yeni parçalar
        from ui.v1043_ruins import install as _rui43_ui     # 1.0.0.4.3 kalıntı blokları
        _rui43_ui()
        from ui.v1043_inv import install as _inv43_ui
        _inv43_ui()                                 # 1.0.0.4.3: 6x9 envanter, kese, bütün pencerelerde sürükleme
        from ui.v1043_glass import install_late as _glass_late
        _glass_late()
        from ui.v1043_mats import install as _mat43_ui
        _mat43_ui()                                 # 1.0.0.4.3: Malzeme Penceresi ve Yapı Planı
        from ui.v1039_cave import install as _cave_ui
        _cave_ui()                                  # 1.0.0.3.9: maden katı biyomlarının zeminleri
        from ui.v1039_ground import install as _gd_ui
        _gd_ui()                                    # 1.0.0.3.9: zeminde doğal detay (onaylı 3. örnek)
        from ui.v1039_height import install as _hg_ui
        _hg_ui()                                    # 1.0.0.3.9: karo yüksekliği (yamaç, duvar, gölge), detaydan sonra
        # v1.0.0.3.9 4x4 inşa: parmakla alan seçerek yerleştirme (ui/v1039_build_area.py)
        from ui.v1039_build_area import install as _ba_ui
        _ba_ui()
        from ui.v1040_biome_area import install as _bio_ui
        _bio_ui()                                   # 1.0.0.4: Yaratıcı'da biyomu parmakla alan seçerek yerleştirme
        from ui.v1040_walls import install as _wl_ui
        _wl_ui()                                    # 1.0.0.4: mağara duvarı ve moloz her zeminde belli olur
        from ui.v1040_powder import install as _pw_ui
        _pw_ui()
        from ui.v1040_waves import install as _wv_ui
        _wv_ui()                                    # 1.0.0.4: suyun kıyıda turkuaz, açıkta koyu mavi tonları
        self.sprites = Sprites(self.settings.get("texture_pack", "dogal"))
        self.sprites.load_mod_icons(self.mod_store)
        self.sounds = {}
        folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "sounds")
        if os.path.isdir(folder):
            for fn in os.listdir(folder):
                if fn.endswith(".wav"):
                    snd = SoundLoader.load(os.path.join(folder, fn))
                    if snd:
                        self.sounds[fn[:-4]] = snd
        self.sm = ScreenManager(transition=NoTransition())
        self.menu = MenuScreen(self)
        self.enter = EnterScreen(self)
        self.about = AboutScreen(self)
        self.loading = LoadingScreen(self)
        self.game_screen = GameScreen(self)
        screens = [self.menu, self.enter, self.about, self.loading, self.game_screen]
        try:
            from ui.multiplayer import MultiplayerScreen
            self.mp = MultiplayerScreen(self)
            screens.append(self.mp)
        except ImportError:
            self.mp = None
        for sc in screens:
            self.sm.add_widget(sc)
        Window.bind(on_keyboard=self._back)
        # v1.0.0.3.4 güvenli alan: bütün ekranlar (menüler, dünya oluşturma, oyun) kenardan bu kadar içeride
        # çizilir; çentikli/kavisli ekranlarda düğmeler kenara taşmaz.
        self.safe_root = FloatLayout()
        self.safe_root.add_widget(self.sm)
        self.apply_safe_area()
        return self.safe_root

    def apply_safe_area(self):
        m = max(0.0, min(0.08, float(self.settings.get("safe_area", 0.0) or 0.0)))
        self.sm.size_hint = (1 - 2 * m, 1 - 2 * m)
        self.sm.pos_hint = {"center_x": 0.5, "center_y": 0.5}

    def goto(self, name):
        if name == "mp" and self.mp is None:
            return
        self.sm.current = name

    def _back(self, win, key, *a):
        """Android geri tuşu (27). İşlenmezse Kivy uygulamayı arka plana atar: oyun içinde ve alt
        ekranlarda her zaman burada işlenir (v0.3.2: 'oyundan atıyor' hatası)."""
        if key != 27:
            return False
        # Android soft-keyboard dismissal must not be mistaken for a request to close the
        # containing game/settings dialog. Keep focus until the keyboard is explicitly dismissed.
        if text_input_focused():
            return False
        cur = self.sm.current
        if cur in ("game", "loading"):
            return True                          # oyun ekranı kendi _kdown'unda pencere kapatır / duraklatır
        from kivy.uix.modalview import ModalView
        for w in list(Window.children):          # menüde açık bir pencere (Ayarlar) varsa onu kapat
            if isinstance(w, ModalView):
                w.dismiss()
                return True
        if self.sm.current in ("enter", "about", "mp"):
            if self.sm.current == "mp" and self.mp is not None and self.mp.back():
                return True
            self.sm.current = "menu"
            return True
        return False

    def ambience(self, game):
        """v1.0.0.3.4 ambiyans ve arka plan müziği döngüleri (kanal düzeyleri Ayarlar > Ses'ten ayrı ayrı)."""
        want = None
        if game is not None and not game.dead:
            if getattr(game, "depth", 0) > 0:
                want = "ambient_cave"
            else:
                want = "ambient_night" if game.is_night() else "ambient_day"
        self._loop_to("amb", want, 0.45)
        from game.biome_music import resolve                    # v1.0.0.3.5 biyom müzikleri
        if game is None:
            mus = resolve(self.sounds, "menu")
        elif hasattr(game, "music_track") and not game.dead:
            mus = resolve(self.sounds, game.music_track(1.0))
        else:
            mus = "music_calm"
        self._loop_to("mus", mus, 0.35)

    def _loop_to(self, slot, name, gain):
        from game.audio_map import volume_for
        cur = self.__dict__.setdefault("_loops", {}).get(slot)
        vol = round(volume_for(self.settings, name) * gain, 2) if name else 0.0
        if cur and (cur[0] != name or vol <= 0):
            snd = self.sounds.get(cur[0])
            if snd is not None and snd.state == "play":
                snd.stop()
            self._loops[slot] = None
            cur = None
        if not name or vol <= 0:
            return
        snd = self.sounds.get(name)
        if snd is None:
            return
        if cur is None or snd.state != "play":
            snd.loop = True
            snd.volume = vol
            snd.play()
            self._loops[slot] = (name, vol)
        elif abs(cur[1] - vol) > 0.03:
            snd.volume = vol
            self._loops[slot] = (name, vol)

    def rain_loop(self, level):
        """v0.5.0 yağmur sesi: yağmur şiddetine göre döngüde çalar (BUGS listesindeki eksik)."""
        snd = self.sounds.get("rain")
        if snd is None:
            return
        from game.audio_map import volume_for
        base = volume_for(self.settings, "rain")
        on = level > 0.05 and base > 0
        if on:
            vol = round(base * min(1.0, level) * 0.55, 2)
            if snd.state != "play":
                snd.loop = True
                snd.volume = vol
                snd.play()
            elif abs(snd.volume - vol) > 0.04:
                snd.volume = vol
        elif snd.state == "play":
            snd.stop()

    def play(self, name):
        """Sesi kanal düzeyiyle çalar (Ayarlar > Ses); altyazılar açıksa açıklamasını gösterir."""
        from game.audio_map import volume_for, caption_of
        if not self.settings.get("sfx_combat", True) and name in ("swing", "crit", "block", "dodge", "shoot",
                                                                   "zap", "roar", "slam"):
            return
        vol = volume_for(self.settings, name)
        if self.settings.get("subtitles") and vol > 0:
            cap = caption_of(name)
            gs = getattr(self, "game_screen", None)
            if cap and gs is not None and gs.game is not None:
                gs.caption(cap)
        snd = self.sounds.get(name)
        if snd and vol > 0:
            snd.volume = vol
            if snd.state == "play":
                snd.stop()
            snd.play()

    def play_ui(self, kind="click"):
        """v1.0.0.3.6 Fantezi arayüz sesleri (Cozy UI Sounds): düğme, sekme, pencere aç/kapa. Ayarlar > Görünüm >
        Arayüz sesleri ile kapatılabilir. Aynı ses çok sık çalmaz (çift dokunuş)."""
        if not self.settings.get("ui_sounds", True):
            return
        import time as _t
        now = _t.monotonic()
        last = self.__dict__.setdefault("_ui_snd_t", {})
        if now - last.get(kind, 0.0) < 0.06:
            return
        last[kind] = now
        self.play("ui_cozy_" + kind)

    def rebuild_screens(self):
        """v0.5.1: arayüz/yazı boyutu değişince menü ekranları yeni ölçüyle baştan kurulur (her ekran aynı anda
        aynı ölçüyü kullansın). Oyun ekranı yeniden yerleşir; açık pencereler yeni ölçüyle yeniden açılır."""
        cur = self.sm.current
        makers = {"menu": lambda: MenuScreen(self), "enter": lambda: EnterScreen(self),
                  "about": lambda: AboutScreen(self)}
        try:
            from ui.multiplayer import MultiplayerScreen
            makers["mp"] = lambda: MultiplayerScreen(self)
        except ImportError:
            pass
        for name, mk in makers.items():
            if not self.sm.has_screen(name) or name == cur and name == "mp":
                continue                          # açık çok oyunculu ekranı (bağlantı durumu) bozulmasın
            old = self.sm.get_screen(name)
            new = mk()
            self.sm.remove_widget(old)
            self.sm.add_widget(new)
            setattr(self, {"menu": "menu", "enter": "enter", "about": "about", "mp": "mp"}[name], new)
        if cur in makers:
            self.sm.current = cur
        gs = self.game_screen
        if gs.game is not None:
            gs.relayout()

    def glass_state(self):
        """Cam ayarları (1.0.0.4.4): cam etkisi ve bulanıklık ayrı; Liquid Glass'ın cam sürümü kapalıyken mat görünür."""
        from ui import v1043_glass as G
        from ui.v1037_palette import palette
        st = self.settings
        th = st.get("ui_theme37", "liquid")
        lq = th == "liquid"
        on = lq or st.get("ui_glass") == "on"
        pal = palette(th, st.get("ui_mode37", "klasik"), on).get("glass") or {}
        G.set_state(on, float(st.get("glass_power", 0.7)) if st.get("glass_on", True) else 0,
                    float(st.get("glass_blur", 0.6)) if st.get("blur_on", True) else 0,
                    st.get("quality", "medium"), lq and st.get("ui_glass_lq", "on") == "off", pal.get("panel"))

    def set_setting(self, key, value):
        self.settings[key] = value
        if key in ("ui_theme37", "ui_mode37", "ui_glass", "ui_glass_lq", "glass_power", "glass_on", "glass_blur", "blur_on", "quality"):
            self.glass_state()
        if key == "texture_pack" and value != getattr(self.sprites, "requested", None):
            self.sprites.load(value)                     # doku paketi hemen değişir (menüde de)
            gs_ = self.game_screen
            gs_.view.chunk_tex = {}
            gs_._inv_version = -1
        if key in ("ui_theme37", "ui_mode37", "ui_glass"):          # v1.0.0.3.7: ekranlar yeni tema/modla yeniden kurulur
            from ui.sprites import set_ui_theme37, ui_theme
            from ui.theme import theme_state, retheme
            old_ = theme_state(self.sprites)
            if set_ui_theme37(self.settings.get("ui_theme37", "liquid"),
                              self.settings.get("ui_mode37", "klasik"), self.settings.get("ui_glass") == "on") != getattr(self, "_theme_built", "klasik"):
                self._theme_built = ui_theme()
                self.sprites.reload_ui()
                retheme(self.game_screen, old_, self.sprites)    # 1.0.0.4: oyun ekranı da hemen yeni temaya geçer
                for w_ in list(vars(self.game_screen).values()):     # o an kapalı duran parçalar (inşa çubuğu)
                    if isinstance(w_, Widget) and w_.parent is None and w_ is not self.game_screen:
                        retheme(w_, old_, self.sprites)
                Clock.schedule_once(lambda dt: self._rescale_now(), 0)
        if key == "safe_area":
            self.apply_safe_area()
        if key == "language":
            from ui.i18n import set_lang
            set_lang(value)
            Clock.schedule_once(lambda dt: self._rescale_now(), 0)
        if key in ("ui_scale", "text_scale"):
            apply_ui_scale(self.settings.get("ui_scale", 0.9), self.settings.get("text_scale", 1.0))
            Clock.schedule_once(lambda dt: self._rescale_now(), 0)
        if key == "inner_scale":
            if getattr(self, "_rs44", None) is not None:
                self._rs44.cancel()
            self._rs44 = Clock.schedule_once(lambda dt: self._rescale_now(False), 0)
        if key in ("left_handed", "button_scale", "layout", "fov", "brightness", "quality", "hud_hidden",
                   "show_coords", "ui_scale", "text_scale", "stat_mode", "bar_style", "fps_limit", "chunk_radius", "input_mode",
                   "build_size", "build_buttons", "texture_pack", "button_style", "creative_bar",
                   "show_weather", "effects", "beta", "show_build", "event_msgs"):
            gs = self.game_screen
            if gs.panel is None and gs.game is not None:
                gs.apply_settings()
            else:
                self._hud_dirty = True
        try:
            with open(self._settings_path, "w", encoding="utf-8") as f:
                json.dump(self.settings, f)
        except OSError:
            pass

    def _rescale_now(self, screens=True):
        from kivy.uix.modalview import ModalView
        reopen = None
        for w in list(Window.children):
            if isinstance(w, OptionsPanel):
                reopen = (w.screen, getattr(w, "tab", "video"))
                w.dismiss()
            elif isinstance(w, ModalView):
                w.dismiss()                      # diğer pencereler yeni ölçüyle yeniden açılır
        if screens:
            self.rebuild_screens()
        else:
            from ui import v1044_zoom
            v1044_zoom.reset()
        if reopen is not None:
            p = OptionsPanel(self, reopen[0])
            p.show(reopen[1])
            if reopen[0] is self.game_screen:
                p.bind(on_dismiss=lambda *a: self.game_screen.apply_settings())
            p.open()

    def open_settings(self, screen):
        gs = self.game_screen
        if getattr(gs, "joy", None) is not None:
            gs.joy.reset()
        p = OptionsPanel(self, screen)
        if screen is self.game_screen:
            p.bind(on_dismiss=lambda *a: self.game_screen.apply_settings())
        p.open()

    open_settings_panel = open_settings      # eski çağrılar için

    def log_crash(self, text):
        try:
            print("WFCRASH " + str(text).replace("\n", "\nWFCRASH "))       # Android logcat'te görünsün
        except Exception:
            pass
        try:
            with open(os.path.join(self.user_data_dir, "crash.log"), "a", encoding="utf-8") as f:
                f.write("\n--- %s (sürüm %s)\n%s" % (time.strftime("%Y-%m-%d %H:%M:%S"), C.VERSION_LABEL, text))
        except OSError:
            pass

    # -------------------------------------------------------- dünya açma (yükleme ekranıyla)
    def open_market_menu(self):
        """Ana menü > Market: kayıtlı dünyalar sekmesine gider (her dünyanın kendi sikkesi vardır)."""
        self.enter.tab = "saved"
        self.goto("enter")
        Clock.schedule_once(lambda dt: setattr(self.enter.heading, "text", "Market: bir dünya seç"), 0.15)

    def open_mod_manager(self):
        """1.0.0.4.4 (kullanıcı): Modlar ayarların içinde."""
        p = OptionsPanel(self, self.sm.current_screen)
        p.show("mods")
        p.open()

    def create_world(self, name, seed, mode, options=None):
        from game.v1043.modfile43 import take
        options, mod_ids = take(options)                 # 1.0.0.4.3: mod yalnız seçilen dünyada açık

        def gen():
            g = yield 0.03, "Dünya oluşturuluyor…", lambda: ready(Game(seed=seed, mode=mode, name=name, options=options,
                                                                      mods=self.mod_store.manifests_for(mod_ids))), 0.86
            yield 0.88, "Çevre hazırlanıyor…"
            wid = self.store.new_id(g.world_name)
            yield 0.94, "Kaydediliyor…"
            self.game_screen.start(g, wid)
            self.game_screen.save_game(quiet=True)
            g.msg("%s — %s. Seed: %d" % (g.world_name, MODES[mode]["name"], g.seed), 6)
            g.journal_event("Macera başladı (%s)" % MODES[mode]["name"])
            return g
        self.loading.run(gen(), lambda g: setattr(self.sm, "current", "game"), lambda e: self.goto("enter"))

    def new_brutal_run(self, options=None):
        """v0.6.0: Acımasız koşu bitti -> yeni dünya + yeni karakter (hiçbir şey aktarılmaz)."""
        n = len(self.store.runs()) + 1
        self.create_world("Acımasız Koşu %d" % n, None, "brutal", dict(options or {}))

    def play_world(self, wid):
        def gen():
            data = yield 0.03, "Kayıt okunuyor…", lambda: self.store.load(wid), 0.2
            if data is None:
                raise ValueError("kayıt bulunamadı ya da bozuk")
            from game.modes import validate_save
            ok, why = validate_save(data)               # v0.6.0: yanlış/bozuk mod güvenli biçimde reddedilir
            if not ok:
                raise ValueError(why)
            g = yield 0.2, "Dünya yükleniyor…", lambda: ready(Game.from_save(data)), 0.88
            yield 0.9, "Hazırlanıyor…"
            self.game_screen.start(g, wid)
            return g
        self.loading.run(gen(), lambda g: setattr(self.sm, "current", "game"), lambda e: self.goto("enter"))

    def on_pause(self):
        self.rain_loop(0)                          # arka planda yağmur sesi çalmasın
        self.ambience(None)
        self._loop_to("mus", None, 0)
        gs = self.game_screen
        if self.sm.current == "game" and gs.game and not gs.game.dead:
            gs.save_game(quiet=True)
        if self.sm.current != "game":
            self.app_icon()                        # 1.0.0.4.4 seçilen simge menüden çıkarken değişir
        return True

    def app_icon(self):
        from ui.v1044_icon import apply
        apply(self.settings, self.log_crash)

    def on_stop(self):
        self.on_pause()
        self.app_icon()


_BASE = {"density": None, "fontscale": None}


def normalize_density():
    """Arayüz her cihazda ekranın benzer bir oranını kaplasın: ekran yüksekliği ~400–440 dp olacak biçimde
    yoğunluk ayarlanır. Büyük ama düşük yoğunluklu ekranlarda (tablet, emülatör) düğmeler küçük kalmaz."""
    from kivy.metrics import Metrics
    h = min(Window.height, Window.width)
    w = max(Window.height, Window.width)
    if h <= 0:
        return
    # v1.0.0.3.7: dar ekranlarda (tablet 4:3) pencereler en az ~760 dp genişlikte tasarlandığı için
    # genişlik de hesaba katılır; ekran hem ≥430 dp yükseklik hem ≥760 dp genişlik gösterir.
    want = min(h / 430.0, w / 760.0)
    cur = Metrics.density
    # v1.0.0.3.7: küçük telefonlarda (yatayda ~360 dp yükseklik) pencereler taşıyordu; ekran yüksekliği
    # en az 410 dp olacak biçimde yoğunluk düşürülür, böylece her pencere tasarlandığı oranda sığar.
    if cur < want * 0.85 or cur > want * 1.6 or h / cur < 410.0 or w / cur < 740.0:
        Metrics.density = round(max(0.6, want), 3)
    _BASE["density"] = Metrics.density
    _BASE["fontscale"] = Metrics.fontscale


def apply_ui_scale(ui, text):
    """v0.4.1 Ayarlar > Görüntü: Arayüz boyutu (bütün pencere ve düğme ölçüleri) ve Yazı boyutu.
    Yeni açılan pencereler hemen yeni ölçüyle açılır; ekrandaki düğmeler de yeniden yerleştirilir."""
    from kivy.metrics import Metrics
    from ui import v1044_zoom
    v1044_zoom.reset()
    if _BASE["density"] is None:
        _BASE["density"] = Metrics.density
        _BASE["fontscale"] = Metrics.fontscale
    ui = max(0.7, min(1.4, float(ui or 1.0)))
    text = max(0.7, min(1.6, float(text or 1.0)))
    Metrics.density = round(_BASE["density"] * ui, 3)
    Metrics.fontscale = round((_BASE["fontscale"] or 1.0) * text, 3)


def text_input_focused():
    """Açık klavyesi olan bir yazı kutusu var mı (ekranlar ve açık pencereler dahil)."""
    from kivy.uix.textinput import TextInput as _TextInput
    for root in Window.children:
        for w in root.walk():
            if isinstance(w, _TextInput) and w.focus:
                return True
    return False


class TouchFilter:
    """v0.4.1: Android'de tek parmak dokunuşu bazen iki ayrı aygıttan (dokunmatik + SDL'in fare benzetimi)
    iki kez gelebilir. Böyle olunca aç/kapa tuşları açılıp hemen kapanır, çantada seçim kalkar.
    Aynı noktaya 0,25 sn içinde farklı bir aygıttan gelen ikinci dokunuş yok sayılır (hiçbir tuşa ulaşmaz).
    İlk 40 dokunuş ve yok sayılanlar günlüğe yazılır (emülatör testinde sayılır)."""

    def __init__(self):
        self.recent = []
        self.ignored = set()
        self.n = 0
        self.dropped = 0

    def install(self):
        Window.bind(on_touch_down=self._down, on_touch_move=self._move, on_touch_up=self._up)

    def _down(self, win, t):
        now = time.time()
        self.recent = [r for r in self.recent if now - r[0] < 0.25]
        dev = getattr(t, "device", "?")
        self.n += 1
        for ts, x, y, d in self.recent:
            if d != dev and abs(x - t.x) < 30 and abs(y - t.y) < 30:
                self.ignored.add(t.uid)
                # v1.0.0.3.4: yok sayılan ikinci dokunuş kalkarken Kivy yine de açık klavyeyi kapatıyordu
                # (yazı kutusuna dokununca klavye açılıp hemen kapanıyordu). Bu dokunuş odak sisteminden de çıkarılır.
                from kivy.uix.behaviors.focus import FocusBehavior
                FocusBehavior.ignored_touch.append(t)
                self.dropped += 1
                print("WFTOUCH ikinci dokunus yok sayildi dev=%s (ilk: %s) toplam=%d" % (dev, d, self.dropped))
                return True
        self.recent.append((now, t.x, t.y, dev))
        if self.n <= 40:
            print("WFTOUCH #%d dev=%s pos=%d,%d" % (self.n, dev, t.x, t.y))
        return False

    def _move(self, win, t):
        return t.uid in self.ignored

    def _up(self, win, t):
        if t.uid in self.ignored:
            self.ignored.discard(t.uid)
            return True
        return False


class CrashGuard(ExceptionHandler):
    """Beklenmeyen bir hata oyunu kapatmasın: kaydet, ekranda göster, devam et."""

    def __init__(self, app):
        super().__init__()
        self.app = app
        self.n = 0

    def handle_exception(self, inst):
        import traceback
        if isinstance(inst, (KeyboardInterrupt, SystemExit)):
            return ExceptionManager.RAISE
        self.n += 1                      # 1.0.0.4.4: 200 hatadan sonra oyunu kapatma kuralı kalktı (yineleyen hata _rescue'da çözülür)
        tb = traceback.format_exc()
        self._rescue(tb)
        if self.n <= 20:
            self.app.log_crash(tb)
        try:
            g = self.app.game_screen.game
            if g is not None:
                g.msg("Bir hata yakalandı ve kaydedildi (Oyun Hakkında'da görünür): %s" % inst, 5)
        except Exception:
            pass
        return ExceptionManager.PASS

    def _rescue(self, tb):
        """1.0.0.4.4: aynı hata art arda gelirse (donma ya da siyah ekran) yineleyen istek bırakılır, cam sade görünüme düşer."""
        now = time.time()
        key = tb[-300:]
        self.same = getattr(self, "same", 0) + 1 if key == getattr(self, "key", None) and now - getattr(self, "at", 0) < 1.0 else 1
        self.key, self.at = key, now
        try:
            if "on_draw" in tb or "kivy.graphics" in tb:
                from ui import v1043_glass as G
                if G.lens_on():
                    G.fail()
            if self.same >= 3:
                self.same = 0
                g = self.app.game_screen.game
                if g is not None:
                    for k, v in (("open_chest", None), ("open_campfire", None), ("open_craft", False), ("ui_request", None), ("interact_held", False)):
                        if getattr(g, k, None):
                            setattr(g, k, v)
        except Exception:
            pass


def _paket_dene(*_a):
    import time as _t
    from ui import packsheet as _p
    try:
        import lzma as _l
        print("PAKETSURE lzma var", _l.__name__, flush=True)
    except ImportError as e:
        print("PAKETSURE lzma YOK", e, flush=True)
    d = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "packs")
    n = 0
    for f in sorted(os.listdir(d)):
        if not os.path.exists(os.path.join(d, f, _p.FILE)):
            continue
        try:
            t = _t.time(); s = _p.Sheet(os.path.join(d, f)); t1 = _t.time(); s._data(); t2 = _t.time()
            k = list(s.names())[:400]
            for q in k:
                s.rgba(q)
            t3 = _t.time(); s.blob = None; n += 1
            print("PAKETSURE %s dizin %.2f açma %.2f 400 çizim %.2f sn, %.1f MB" % (f, t1 - t, t2 - t1, t3 - t2, os.path.getsize(s.path) / 1e6), flush=True)
        except Exception as e:
            print("PAKETSURE HATA", f, repr(e), flush=True)
    print("PAKETBITTI", n, flush=True)


from kivy.clock import Clock as _ck
_ck.schedule_once(_paket_dene, 12)
if __name__ == "__main__":
    WildForgeApp().run()
