"""WildForge Survival — giriş noktası.  Masaüstü: python main.py
Kontroller (masaüstü test için): WASD/oklar hareket, Shift koş, E/Space etkileşim (basılı tut),
F kullan, 1-6 hızlı erişim, I envanter, C üretim, B inşa, M harita, J günlük, H sağlık, Esc duraklat."""

import json
import math
import os
import time

from kivy.config import Config
Config.set("graphics", "resizable", "1")
Config.set("input", "mouse", "mouse,multitouch_on_demand,disable_on_activity")

from kivy.app import App
from kivy.base import ExceptionManager, ExceptionHandler
from kivy.clock import Clock
from kivy.core.audio import SoundLoader
from kivy.core.window import Window, Keyboard
from kivy.graphics import Color, Rectangle
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.screenmanager import ScreenManager, Screen, NoTransition
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget

from game import config as C
from game.game_state import Game, HOTBAR
from game.items import ITEMS
from game.modes import MODES, MODE_ORDER
from game.worlds import WorldStore
from ui.hud import (Joystick, StatBars, SlotView, round_button, flat_button, panel_bg, TEXT_LIGHT)
from kivy.graphics import Color, Rectangle
from ui.panels import (InventoryPanel, CraftPanel, ChestPanel, PauseMenu, DeathPanel, CampfirePanel,
                       HealthPanel, title_label, GOLD_TXT)
from ui.panels2 import MapPanel, JournalPanel
from ui.panels3 import EquipPanel, ForgePanel
from ui.hud import HoldButton
from ui.build import BuildBar
from ui.renderer import WorldView
from ui.sprites import Sprites, PS, ui_path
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

class GameScreen(Screen):
    def __init__(self, app, **kw):
        super().__init__(name="game", **kw)
        self.app = app
        self.sprites = app.sprites
        self.game = None
        self.world_id = None
        self.panel = None
        self.keys = set()
        self.autosave_t = 0.0
        self._inv_version = -1
        self._hot_index = -1
        self._ev = None
        self.root = FloatLayout()
        self.add_widget(self.root)
        self.view = WorldView(app.sprites, size_hint=(1, 1))
        self.view.screen_ref = self
        self.root.add_widget(self.view)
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
        self.cond_btn.bind(on_release=lambda *a: self.open_panel(HealthPanel(self)))
        root.add_widget(self.cond_btn)
        self.msg_lbl = Label(text="", font_size=sp(15), size_hint=(None, None), halign="center",
                             valign="top", outline_width=2, outline_color=(0, 0, 0, 1), markup=True)
        root.add_widget(self.msg_lbl)
        self.fps_lbl = Label(text="", font_size=sp(11), size_hint=(None, None), size=(dp(80), dp(18)),
                             outline_width=1, outline_color=(0, 0, 0, 1))
        root.add_widget(self.fps_lbl)
        self.cap_lbl = Label(text="", font_size=sp(13), size_hint=(None, None), size=(dp(300), dp(110)),
                             halign="right", valign="bottom", markup=True, color=(1, 1, 1, 1),
                             outline_width=2, outline_color=(0, 0, 0, 1))      # v1.1.1 açıklamalı alt yazı
        self.cap_lbl.bind(size=lambda l, s_: setattr(l, "text_size", s_))
        root.add_widget(self.cap_lbl)
        self.tut_lbl = Label(text="", font_size=sp(14), size_hint=(None, None), size=(dp(520), dp(48)),
                             halign="center", valign="middle", markup=True, color=(1, 0.95, 0.8, 1),
                             outline_width=2, outline_color=(0, 0, 0, 1))         # v1.1.1 öğretici görev
        self.tut_lbl.bind(size=lambda l, s_: setattr(l, "text_size", s_))
        root.add_widget(self.tut_lbl)
        # sağ üst: düğmeler, gün/saat plakası, mini harita, koordinat
        # v0.4.1: ekipman artık çantanın içinde (özel yuvalar); ekranda ayrı tuş yok
        self.btn_journal = IconButton("book", "Günlük", kind="wood", size_hint=(None, None))
        self.btn_journal.bind(on_release=lambda *a: self.open_panel(JournalPanel(self)))
        self.btn_pause = IconButton("pause", "", kind="wood", size_hint=(None, None))
        self.btn_pause.bind(on_release=lambda *a: self.open_panel(PauseMenu(self)))
        self.top_btns = [self.btn_journal, self.btn_pause]
        self.clock_plate = Plate(size_hint=(None, None))
        # çok oyunculu: bağlantı göstergesi ve sohbet
        self.mp_plate = IconButton("globe", "", kind="wood", size_hint=(None, None))
        self.mp_plate.lbl.markup = True
        self.mp_plate.bind(on_release=lambda *a: self.open_host_panel() if not getattr(self.game, "is_client", False)
                           else self.open_chat())
        self.btn_chat = IconButton("chat", "", kind="square", size_hint=(None, None))
        self.btn_chat.bind(on_release=lambda *a: self.open_chat())
        self.btn_pets = IconButton("paw", "", kind="square", size_hint=(None, None))     # v0.4.0
        self.btn_pets.bind(on_release=lambda *a: self.open_pets())
        self.btn_creative = IconButton("mode_creative", "", kind="square", size_hint=(None, None))   # v0.6.0
        self.btn_creative.bind(on_release=lambda *a: self.open_creative())
        self.minimap = MiniMap(size_hint=(None, None))
        self.minimap.bind(on_release=lambda *a: self.open_panel(MapPanel(self)))
        self.coord_plate = Plate(size_hint=(None, None))
        for w in (self.btn_journal, self.btn_pause, self.clock_plate, self.mp_plate, self.btn_chat,
                  self.minimap, self.coord_plate, self.btn_pets, self.btn_creative):
            root.add_widget(w)
        self.tags_lbl = Label(text="", markup=True, size_hint=(None, None), halign="right", valign="top",
                              outline_width=2, outline_color=(0, 0, 0, 1))
        root.add_widget(self.tags_lbl)
        # boss çubuğu
        self.boss_bar = BoxLayout(orientation="vertical", size_hint=(None, None), opacity=0)
        self.boss_lbl = Label(text="", font_size=sp(14), bold=True, markup=True, outline_width=2,
                              outline_color=(0, 0, 0, 1), size_hint_y=None, height=dp(20))
        self.boss_bar.add_widget(self.boss_lbl)
        self.boss_hp = Widget(size_hint_y=None, height=dp(12))
        self.boss_bar.add_widget(self.boss_hp)
        with self.boss_hp.canvas:
            Color(0.1, 0.05, 0.05, 0.9)
            self._bhp_bg = Rectangle()
            Color(0.85, 0.15, 0.2, 1)
            self._bhp = Rectangle()
        root.add_widget(self.boss_bar)
        # düzenlenebilir denetimler (Üret düğmesi yok: üretim çantanın içinden)
        self.btn_act = IconButton("sword", "Vur / Topla", kind="act", size_hint=(None, None))
        self._act_tap = False      # çok kısa (aynı karede kalkan) dokunuş da bir eylem sayılır
        self.btn_act.bind(on_press=lambda *a: setattr(self, "_act_tap", True))
        self.btn_use = IconButton("hand", "Kullan", kind="round", size_hint=(None, None))
        self.btn_use.bind(on_release=lambda *a: self.game and self.game.use_selected())
        self.btn_block = IconButton("shield", "Savun", kind="round", size_hint=(None, None))
        self.btn_dodge = IconButton("dash", "Kaçın", kind="round", size_hint=(None, None))
        self.btn_dodge.bind(on_release=lambda *a: self.game and self.game.dodge(*self.joy.vec))
        self.btn_power = IconButton("swords", "Güçlü", kind="round", size_hint=(None, None))     # v1.1.0
        self.btn_power.bind(on_release=lambda *a: self.game and self.game.power_attack())
        self.btn_target = IconButton("target", "Hedef", kind="round", size_hint=(None, None))
        self.btn_target.bind(on_release=lambda *a: self.game and self.game.cycle_target())
        self.btn_build = IconButton("build", "İnşa Et", kind="square", size_hint=(None, None))
        self.btn_build.bind(on_release=lambda *a: self.toggle_build())
        from ui.hud import BagSlot
        self.btn_bag = BagSlot(app.sprites, size_hint=(None, None))
        self.btn_bag.bind(on_release=lambda *a: self.open_panel(InventoryPanel(self)))
        bar = BoxLayout(size_hint=(None, None), padding=dp(6), spacing=dp(2))
        panel_bg(bar, "ui_panel_dark", border=(24, 24, 24, 24)).display_border = [dp(7)] * 4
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
        from ui.spellui import SpellBar                  # v1.1.0 büyü çubuğu
        self.spell_bar = SpellBar(self, size_hint=(None, None))
        root.add_widget(self.spell_bar)
        self.controls = {"joy": self.joy, "act": self.btn_act, "use": self.btn_use, "block": self.btn_block,
                         "dodge": self.btn_dodge, "hotbar": bar, "stats": self.stats,
                         "msg": self.msg_lbl, "journal": self.btn_journal,
                         "pause": self.btn_pause, "minimap": self.minimap, "coords": self.coord_plate,
                         "mp": self.mp_plate, "clock": self.clock_plate, "chat": self.btn_chat,
                         "pets": self.btn_pets, "creative": self.btn_creative, "buildbar": self.build_ghost,
                         "spells": self.spell_bar, "power": self.btn_power, "target": self.btn_target}
        for k in ("act", "use", "block", "dodge", "hotbar", "power", "target"):
            root.add_widget(self.controls[k])
        self.hint = Label(text="", font_size=sp(12), size_hint=(None, None), size=(dp(460), dp(20)),
                          outline_width=2, outline_color=(0, 0, 0, 1))
        root.add_widget(self.hint)
        self.build_bar = BuildBar(self)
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
        return lay

    def hidden_keys(self):
        h = set(self.app.settings.get("hud_hidden") or [])
        if self.app.settings.get("input_mode") == "kbm":
            h |= {"joy", "act", "use", "block", "dodge", "power", "target"}     # v0.5.1 klavye/fare: dokunmatik tuşlar gizli
        if getattr(self, "session", None) is None:
            h |= {"mp", "chat"}                      # tek oyunculu: çok oyunculu öğeleri yok
        if not self.app.settings.get("show_coords", True):
            h.add("coords")
        g = self.game
        if g is None or getattr(g, "is_client", False) or not g.all_pets():
            h.add("pets")                            # evcil hayvan yokken düğme görünmez
        if g is None or not g.rules.get("creative") or getattr(g, "is_client", False):
            h.add("creative")                        # v0.6.0: yalnızca Yaratıcı Mod
        if getattr(self, "edit", None) is None:
            h.add("buildbar")
            if g is None or not getattr(g, "spells", None):
                h.add("spells")                      # v1.1.0: büyü bilinmiyorsa çubuk görünmez
            if g is None or not g.weapon()[0]:
                h.add("power")                       # v1.1.0: silah yokken Güçlü saldırı düğmesi görünmez                        # v1.0.0: yalnız tuş yerleşimi düzenleyicisinde görünen yer tutucu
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
        st_h = 0.255 * H * STAT_K
        self.stats.size = (0.52 * H * STAT_K, st_h)
        self.stats.pos = (m, H - m - st_h)
        self.cond_btn.size = (0.4 * H * STAT_K, 0.075 * H * STAT_K)
        self.cond_btn.pos = (m, self.stats.y - 0.08 * H * STAT_K)
        self.boss_bar.size = (W * 0.4, dp(40))
        self.boss_bar.pos = (W * 0.3, H * 0.74)
        self.fps_lbl.pos = (W / 2 - dp(40), H - dp(20))
        self.cap_lbl.pos = (W - dp(312), H * 0.30)
        self.tut_lbl.pos = (W / 2 - dp(260), H - dp(96))
        self.apply_layout(self.layout)

    def apply_layout(self, lay):
        W, H = self.root.size
        if W < 10:
            return
        self._live_layout = lay                      # v1.1.0: inşa çubuğu düzenleyicide sürüklenen yere gider
        bs = self.app.settings.get("button_scale", 1.0) * self.app.settings.get("ui_scale", 1.0)
        ts = self.app.settings.get("text_scale", 1.0)
        hidden = self.hidden_keys() if self.edit is None else set()
        ui = self.app.settings.get("ui_scale", 1.0)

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
                use_dpad = self.app.settings.get("move_control") == "dpad" and not kb_ and self.edit is None
                dp_ = self.dpad                       # v1.1.1 yön tuşları joystick'in yerini alır
                dp_.home_frac, dp_.base_r = (cx, cy), w.base_r
                if use_dpad:
                    if dp_.parent is None:
                        w.parent.add_widget(dp_)
                    dp_.place(W, H)
                    dp_.reset()
                elif dp_.parent is not None:
                    dp_.parent.remove_widget(dp_)
                kb_ = kb_ or use_dpad
                w.opacity = 0 if kb_ else 1
                w.disabled = kb_
                if kb_:
                    w.size = (0, 0)
                continue
            if k == "hotbar":
                slot = lay["_slot"] * H * sc * bs
                pad = dp(6)
                n = HOTBAR + 1
                w.size = (slot * n + dp(2) * (n - 1) + 2 * pad, slot + 2 * pad)
                w.center = (cx * W, cy * H)
                self._clamp(w, W, H)
                self.hint.center_x = w.center_x
                self.hint.y = w.top + dp(2)
                show(k, w)
                continue
            if k == "buildbar":                             # v1.0.0: inşa çubuğunun yeri ve boyutu
                from ui.build import bar_rect
                bw_, bh_, bcx, bcy = bar_rect(self, W, H, lay[k])   # v1.1.0: düzenlenen düzen (sürükleme çalışır)
                w.size = (bw_, bh_)
                w.center = (bcx, bcy)
                self._clamp(w, W, H)
                show(k, w)
                if self.build_bar.parent is not None:
                    self.build_bar.place_on(W, H)
                continue
            if k == "stats":                                # v0.5.1: sol üst göstergeler taşınıp boyutlanır
                f_ = sc * ui * STAT_K
                st_h = 0.255 * H * f_
                w.size = (0.52 * H * f_, st_h)
                w.center = (cx * W, cy * H)
                self._clamp(w, W, H)
                self.cond_btn.size = (0.4 * H * f_, 0.075 * H * f_)
                self.cond_btn.pos = (w.x, w.y - 0.08 * H * f_)
                vis = k not in hidden
                for ww in (w, self.cond_btn):
                    ww.opacity = 1 if vis else 0
                    ww.disabled = not vis
                    if not vis:
                        ww.x = -10 * W
                w.mode = self.app.settings.get("stat_mode", "icons")
                w._draw()
                continue
            if k in BOX_SIZE:
                bw, bh = BOX_SIZE[k]
                if k == "msg":
                    bw = 0.5 * W / H
                    w.size = (bw * H * sc, bh * H * sc * ui)
                else:
                    w.size = (bw * H * sc * ui, bh * H * sc * ui)
                w.center = (cx * W, cy * H)
                if k == "msg":
                    w.text_size = w.size
                    w.font_size = max(sp(11), 0.036 * H * sc * ts)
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
        self.tags_lbl.size = (0.42 * H, 0.2 * H)
        self.tags_lbl.text_size = self.tags_lbl.size
        self.tags_lbl.font_size = 0.03 * H * ts
        self.tags_lbl.pos = (W - 0.014 * H - self.tags_lbl.width, H * 0.36)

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
        self.relayout()

    def tick_interval(self):
        """v0.5.1 FPS sınırı: 30/60/90/120 ya da 0 (sınırsız, ekranın yenilemesi kadar)."""
        f = int(self.app.settings.get("fps_limit", 60) or 0)
        if self.app.settings["quality"] == "low" and f > 30 or f == 0 and self.app.settings["quality"] == "low":
            f = 30
        return 0 if f <= 0 else 1.0 / f

    def apply_settings(self):
        s = self.app.settings
        pack = s.get("texture_pack", "dogal")
        if pack != getattr(self.app.sprites, "requested", pack):
            self.app.sprites.load(pack)                 # doku paketi canlı değişir
            self.view.chunk_tex = {}
            self._inv_version = -1
        self.view.set_options(fov=s["fov"], brightness=s["brightness"], quality=s["quality"],
                              effects=s.get("effects", True), hide_weather=s.get("hide_weather", False))
        r = max(1, min(5, int(s.get("chunk_radius", 2))))          # v0.5.1 chunk mesafesi
        C.CHUNK_LOAD_R, C.CHUNK_KEEP_R = r, r + 1
        if getattr(self, "_ev", None) is not None and self.app.sm.current == "game":
            self._ev.cancel()
            self._ev = Clock.schedule_interval(self.tick, self.tick_interval())
        self.relayout()

    # ------------------------------------------------------------ yaşam döngüsü
    def start(self, game, world_id, session=None):
        if self.game is not None and self.game.build is not None:
            self.toggle_build(False)
        old = getattr(self, "session", None)
        if old is not None and old is not session:
            old.close()
        self.session = session
        self.game = game
        self.world_id = world_id
        self.view.set_game(game)
        self._inv_version = -1
        self.autosave_t = 0.0

    def on_enter(self, *a):
        Window.bind(on_key_down=self._kdown, on_key_up=self._kup, mouse_pos=self._mouse_motion)
        Window.bind(on_joy_axis=self._joy_axis, on_joy_hat=self._joy_hat,           # v1.1.1 oyun kumandası
                    on_joy_button_down=self._joy_down, on_joy_button_up=self._joy_up)
        self.apply_settings()
        self._ev = Clock.schedule_interval(self.tick, self.tick_interval())

    def on_leave(self, *a):
        Window.unbind(on_key_down=self._kdown, on_key_up=self._kup, mouse_pos=self._mouse_motion)
        Window.unbind(on_joy_axis=self._joy_axis, on_joy_hat=self._joy_hat,
                      on_joy_button_down=self._joy_down, on_joy_button_up=self._joy_up)
        if self._ev is not None:
            self._ev.cancel()
            self._ev = None

    def open_panel(self, panel):
        if self.panel is not None or self.game is None:
            return
        self.panel = panel
        self.game.interact_held = False
        self.joy.reset()                          # yürürken açılan pencere çubuğu takılı bırakmasın
        if getattr(self, "_dpad", None) is not None:
            self._dpad.reset()
        self.btn_act.held = False
        self.btn_block.held = False
        self.keys.clear()
        panel.bind(on_dismiss=self._panel_closed)
        panel.open()
        self.app.play("open")

    def _panel_closed(self, *a):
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
        if g is None or g.dead:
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

    def _select_hotbar(self, slot):
        self.game.hotbar_index = slot.index
        self._hot_index = -1

    # ------------------------------------------------------------ ana döngü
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
        run = (mx * mx + my * my) > 0.95 ** 2 and self.joy._touch is not None or pressed(ks, kb["run"])
        held = self.btn_act.held or self._act_tap or pressed(ks, kb["attack"]) or getattr(self, "_mouse_l", False)
        self._act_tap = False
        blk = self.btn_block.held or pressed(ks, kb["block"]) or getattr(self, "_mouse_r_block", False)
        dp_ = getattr(self, "dpad", None)                  # v1.1.1 dokunmatik yön tuşları (joystick yerine)
        if dp_ is not None and dp_.parent is not None:
            mx += dp_.vec[0]
            my += dp_.vec[1]
        pad = getattr(self, "_pad", None)                  # v1.1.1 oyun kumandası
        if pad is not None and pad.connected and self._pad_ok():
            from ui.gamepad import pad_bindings
            pb = pad_bindings(self.app.settings)
            px_, py_ = pad.move()
            mx += px_
            my += py_
            held = held or pad.held(pb["attack"])
            blk = blk or pad.held(pb["block"])
            run = run or pad.held(pb["run"])
        mag = (mx * mx + my * my) ** 0.5
        if mag > 1.0:
            mx, my = mx / mag, my / mag
        g = self.game
        if getattr(self, "_mouse_pos", None) and self.app.settings.get("input_mode") == "kbm" and g is not None \
                and self.app.settings.get("mouse_aim", True) \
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

    def _over_hud(self, pos):
        for w in list(self.controls.values()) + [self.cond_btn]:
            if w.opacity > 0 and not w.disabled and w.collide_point(*pos) and w is not self.joy:
                return True
        return False

    def on_touch_down(self, t):
        if self.kbm() and getattr(t, "device", "") == "mouse" and self.panel is None and self.game is not None \
                and self.edit is None and self.game.build is None:
            btn = getattr(t, "button", "left")
            st_ = self.app.settings
            if btn in ("scrollup", "scrolldown"):
                if not st_.get("mouse_wheel", True):              # v1.1.1 fare ayarı
                    return True
                d = 1 if btn == "scrolldown" else -1
                if st_.get("mouse_wheel_invert"):
                    d = -d
                self.game.hotbar_index = (self.game.hotbar_index + d) % HOTBAR
                return True
            if btn == "middle" and st_.get("mouse_middle", "dodge") == "dodge":
                self.game.dodge(*self._move_vec())
                return True
            if not self._over_hud(t.pos):
                self._mouse_pos = t.pos
                if btn == "left":
                    self._mouse_l = True
                    t.grab(self)
                    return True
                if btn == "right":
                    if st_.get("mouse_right", "use") == "block":          # v1.1.1: sağ tık = Savun (basılı)
                        self._mouse_r_block = True
                        t.grab(self)
                        return True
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
            if getattr(t, "button", "left") == "right":
                self._mouse_r_block = False
            else:
                self._mouse_l = False
            return True
        return super().on_touch_up(t)

    def _mouse_motion(self, win, pos):
        if self.kbm():
            self._mouse_pos = pos

    def tick(self, dt):
        g = self.game
        if g is None:
            return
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
                g.update(dt, 0.0, 0.0)      # çok oyunculu: dünya Host'ta panel açıkken de işler
            else:
                g.update_crafting(dt)       # panel açıkken dünya durur ama üretim sürer
        else:
            mx, my, run, held, blk = self._controls()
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
            g.update(dt, mx, my, run=run)
            if g.rules.get("creative"):
                self._creative_bar_sync()
        if sess is not None and not client:
            sess.poll(dt)
            for e in sess.events:
                g.msg(e, 3)
            sess.events.clear()
            if sess.requests and self.panel is None:
                from ui.multiplayer import HostPanel
                self.open_panel(HostPanel(self))
        if self.panel is None:
            if g.dead and getattr(g.player, "ghost", False):
                pass                                          # v1.1.1 hayalet: ölüm penceresi yeniden açılmaz
            elif g.dead and g.rules.get("instant_respawn") and not g.game_over:
                g.respawn()                                   # v1.1.1 Hemen yeniden doğma
            elif g.dead:
                if g.build is not None:
                    self.toggle_build(False)
                if g.game_over and self.world_id:
                    self.app.store.archive_run({              # v0.6.0: koşu istatistikleri arşivlenir
                        "name": g.world_name, "days": g.day, "cause": g.death_cause, "seed": g.seed,
                        "kills": int(g.stats.get("kills", 0)) if hasattr(g, "stats") else 0,
                        "when": int(time.time())})
                    self.app.store.delete(self.world_id)     # Acımasız: dünya silinir
                    self.world_id = None
                self.open_panel(DeathPanel(self))
            elif g.open_campfire is not None:
                self.open_panel(CampfirePanel(self, g.open_campfire))
            elif g.open_chest is not None:
                self.open_panel(ChestPanel(self, g.open_chest))
            elif g.open_craft:
                st = g.open_craft if isinstance(g.open_craft, str) else None
                g.open_craft = False
                self.open_panel(CraftPanel(self, station=st))
            elif getattr(g, "ui_request", None):
                self._ui_request(g)
            elif getattr(g, "guest_npc", None):              # v1.1.1 misafir köylü penceresi
                snap, g.guest_npc = g.guest_npc, None
                if snap.get("mode") != "close":
                    from ui.guestnpc import GuestNpcPanel
                    self.open_panel(GuestNpcPanel(self, snap))
            self.autosave_t += dt
            iv_ = self.app.settings.get("autosave_min", 1.5)                # v1.1.1 Genel ayar (dk; 0 = kapalı)
            if iv_ and self.autosave_t >= float(iv_) * 60.0 and not g.dead:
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
        self.view.render()
        self._update_hud()

    def _ui_request(self, g):
        """v0.4.0: oyun mantığının istediği pencereler (NPC konuşması, evcil hayvan, köy, ticaret)."""
        kind, arg = g.ui_request
        g.ui_request = None
        from ui.panels4 import DialoguePanel, PetsPanel, VillagePanel, TradePanel
        if kind == "talk" and arg in g.npcs:
            self.open_panel(DialoguePanel(self, g.npcs[arg]))
        elif kind == "trade" and arg in g.npcs:
            self.open_panel(TradePanel(self, g.npcs[arg]))
        elif kind == "pet":
            self.open_panel(PetsPanel(self, focus=arg))
        elif kind == "village" and arg in g.vstates:
            self.open_panel(VillagePanel(self, arg))
        elif kind == "elevator" and arg in g.world.objects:       # v0.5.1 asansör
            from ui.pause import ElevatorPanel
            self.open_panel(ElevatorPanel(self, g.world.objects[arg]))

    def open_market(self):
        if self.game is not None and not getattr(self.game, "is_client", False):
            from ui.panels6 import MarketPanel
            p = MarketPanel(self.app, game=self.game)
            self.open_panel(p)

    def open_character(self):
        if self.game is not None and not getattr(self.game, "is_client", False):
            from ui.panels5 import CharacterPanel
            self.open_panel(CharacterPanel(self))

    def open_spellbook(self, el=None):
        """v1.1.0 Büyü Kitabı penceresi."""
        if self.game is None:
            return
        from ui.spellui import SpellbookPanel
        self.open_panel(SpellbookPanel(self, el))

    def open_creative(self, tab="inv"):
        g = self.game
        if g is not None and g.rules.get("creative") and not getattr(g, "is_client", False):
            from ui.creative import CreativePanel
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

    def open_pets(self):
        if self.game is not None and not getattr(self.game, "is_client", False):
            from ui.panels4 import PetsPanel
            self.open_panel(PetsPanel(self))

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
            g.msg("Bluetooth açıldı. Arkadaşın: Çok Oyunculu > Bluetooth > eşleşmiş cihazlardan seni seçsin.", 8)
        bt.request_permissions(lambda gr: Clock.schedule_once(lambda dt: go(gr), 0))

    def _update_hud(self):
        g = self.game
        self.stats.set(g.player, g.health)
        has_pets = bool(g.all_pets()) if hasattr(g, "all_pets") else False
        if has_pets != getattr(self, "_pets_vis", None):
            self._pets_vis = has_pets
            self.apply_layout(self.layout)
        self._ctx_t = getattr(self, "_ctx_t", 0) + 1
        if self._ctx_t % 3 == 0 and not getattr(g, "is_client", False):   # bağlama göre eylem tuşu
            label = "Vur / Topla"
            if g.build is not None:
                label = "Kaldır" if g.build["remove"] else "İnşa Et"
            elif g.npc_in_front() is not None:
                label = "Konuş"
            elif getattr(g, "mount", None) is not None:
                label = "İn / Vur"
            elif getattr(g, "fishing", None):            # v0.5.0
                label = "Çek!" if g.fishing.get("state") == "bite" else "Oltayı Çek"
            elif getattr(g, "boat", None) is not None:
                label = "Karaya İn"
            elif g.front_farmland() is not None and g.front_farmland()["data"].get("crop"):
                label = "Hasat"
            else:
                ob = g.find_target_object()
                k_ = ob["kind"] if ob else None
                lb = {"dig_site": "Kaz", "raft": "Bin", "boat": "Bin", "camp_flag": "Kampı Topla",
                      "tent": "Uyu", "bedroll": "Uyu", "display_case": "Al", "display_shelf": "Al",
                      "aquarium": "Al", "pedestal": "Al"}.get(k_)
                if lb and not (lb == "Al" and not ob["data"].get("item")):
                    label = lb
            if label == "Vur / Topla" and getattr(g, "mount", None) is None:
                fx_, fy_ = g.front_point(20)
                pa = g.animals.nearest_to_point(fx_, fy_, 30, pets=True)
                if pa is not None and pa.pet:
                    label = pa.pet["name"]
                    if hasattr(g, "animal_product_ready") and g.animal_product_ready(pa):
                        label = "Ürün Topla"
            if self.btn_act.text != label:
                self.btn_act.text = label
        self.minimap.update(g, 1 / 30.0)
        vis_ = bool(getattr(g, "spells", None))                   # v1.1.0 büyü çubuğu, Güçlü düğmesi
        wv_ = bool(g.weapon()[0])
        if (vis_, wv_) != getattr(self, "_spells_vis", None):
            self._spells_vis = (vis_, wv_)
            self.apply_layout(self.layout)
        if wv_:
            pc_ = g.power_cd
            self.btn_power.opacity = 0.55 if pc_ > 0 else 1.0
        lk_ = g.lock_target() if g.lock_uid is not None else None
        tt_ = "Hedef" if lk_ is None else lk_.spec.get("name", "Hedef")[:8]
        if self.btn_target.text != tt_:
            self.btn_target.text = tt_
        if vis_:
            self.spell_bar.update(g)
        sess = getattr(self, "session", None)
        on = sess is not None
        if on != getattr(self, "_mp_vis", None):
            self._mp_vis = on
            self.apply_layout(self.layout)
        if on:
            peers = list(g.remote_players.values())
            rtt = sess.rtt
            if peers:
                rp = peers[0]
                dist = math.hypot(rp.x - g.player.x, rp.y - g.player.y) / 32.0
                col = "a8f0a0" if (rtt or 0) < 0.15 else ("ffd27a" if rtt < 0.4 else "ff9a88")
                state = ("[color=ff9a88]bağlantı koptu[/color]" if not rp.connected else
                         "[color=%s]%s[/color]" % (col, ("%d ms" % (rtt * 1000)) if rtt else "…"))
                txt = "[b]%s[/b]  %d m  %s" % (rp.name, dist, state)
            else:
                n = len(getattr(sess, "requests", []))
                txt = ("[color=ffd27a]%d katılma isteği[/color]" % n) if n else "[color=c8c0b0]Arkadaşın bekleniyor…[/color]"
            if getattr(sess, "reconnecting", 0) and getattr(g, "is_client", False) and sess.conn is None:
                txt = "[color=ffd27a]Yeniden bağlanıyor…[/color]"
            if self.mp_plate.text != txt:
                self.mp_plate.text = txt
        from game.health import CONDITIONS, DERIVED
        from game.combat_ext import STATUS as _ST                 # v1.1.0 savaş durum etkileri (renkli, süreli)
        sts_ = ["[color=%02x%02x%02x]%s %d[/color]" % (int(_ST[s]["color"][0] * 255), int(_ST[s]["color"][1] * 255),
                                                       int(_ST[s]["color"][2] * 255), _ST[s]["name"], v[0] + 0.99)
                for s, v in sorted(getattr(g, "pstatus", {}).items(), key=lambda kv: -kv[1][0])]
        if getattr(g, "ds_on", False):                            # v1.1.0 derin uyku
            sts_.insert(0, "[color=9ad0ff]Derin uyku[/color]")
        names = sts_ + ["[color=ff9a88]%s[/color]" % CONDITIONS[c]["name"] for c in g.health.conditions] + \
                ["[color=ffd27a]%s[/color]" % DERIVED[d] for d in g.health.derived()]
        txt = ("  ".join(names[:2]) + ("  +%d" % (len(names) - 2) if len(names) > 2 else "")) if names else \
            "[color=a8f0a0]Sağlıklı[/color]"
        if g.dead:
            pass
        if self.cond_btn.text != txt:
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
        if g.running:
            tags.append("Koşuyor")
        if g.ride:
            tags.append("Arabada")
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
        for k, v in g.buffs.items():
            tags.append("[color=c0a0ff]%s %ds[/color]" % ({"dmg": "Güç", "def": "Demir Deri", "res_cold": "Sıcaklık",
                                                           "res_heat": "Serinlik", "res_poison": "Panzehir",
                                                           "light": "Görüş", "stamina_regen": "Enerji"}.get(k, k), v[1]))
        boss = next((b for b in g.bosses if b.alive), None)
        if boss:
            from game.bosses import BOSSES
            self.boss_bar.opacity = 1
            self.boss_lbl.text = "%s  [size=12sp]%d. aşama[/size]" % (BOSSES[boss.bid]["name"], boss.phase + 1)
            w = self.boss_hp
            self._bhp_bg.pos, self._bhp_bg.size = w.pos, w.size
            self._bhp.pos = w.pos
            self._bhp.size = (w.width * max(0, boss.hp) / boss.max_hp, w.height)
        else:
            self.boss_bar.opacity = 0
        if g.depth > 0:
            from game.biomes import GAS_FLOOR
            if g.world.tile_at(int(g.player.x // 32), int(g.player.y // 32)) == GAS_FLOOR:
                tags.append("[color=b8f070]Zehirli gaz![/color]")
            head = "%s\n[color=e0c070]%d. Katman[/color] · [color=c8e0a0]%s[/color]" % (g.clock_text(), g.depth,
                                                                                          g.biome_name())
        else:
            w_ = g.weather()                     # v0.5.0 mevsim ve hava olayı
            head = "%s · [color=f0d890]%s[/color]\n[color=c8e0a0]%s[/color]%s%s" % (
                g.clock_text(), g.season_name, g.biome_name(), " · Gece" if g.is_night() else "",
                (" · [color=a8d0f0]%s[/color]" % w_["name"]) if w_ else "")
            ev = g.event_id()
            if ev:
                from game.seasons import EVENTS as _EV
                tags.append("[color=f0c0f0]%s[/color]" % _EV[ev]["name"])
        if self.clock_plate.text != head:
            self.clock_plate.text = head
            self.clock_plate.fit()
        tg = "\n".join(tags[:5])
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
            from game.recipes import RECIPE_BY_ID
            rid, left = g.craft_queue[0]
            msgs.append("Üretiliyor: %s (%d sn)%s" % (ITEMS[RECIPE_BY_ID[rid]["out"]]["name"], max(0, left) + 0.99,
                                                      "  +%d" % (len(g.craft_queue) - 1) if len(g.craft_queue) > 1 else ""))
        self.msg_lbl.text = "\n".join(msgs)
        self.fps_lbl.text = ("FPS %d" % Clock.get_fps()) if self.app.settings["show_fps"] else ""
        if self.app.settings.get("subtitles"):          # v1.1.1 alt yazılar: son 3 sn'deki sesler
            import time as _t
            now = _t.time()
            caps = [c for c in getattr(self.app, "captions", []) if now - c[1] < 3.0]
            txt = "\n".join("[color=%s]%s[/color]" % ("ffffff" if now - c[1] < 2.0 else "bbbbbb", c[0])
                            for c in caps)
        else:
            txt = ""
        if self.cap_lbl.text != txt:
            self.cap_lbl.text = txt
        self._tutorial_tick()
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
                if ITEMS[it].get("ammo"):                                   # v1.1.0 mühimmat seçimi
                    am_ = g.pick_ammo(ITEMS[it]["ammo"])
                    tip = "Vur/Topla: at · Kullan: mühimmat (%s %d)" % (
                        ITEMS[am_]["name"] if am_ else "yok", g.inventory.count(am_) if am_ else 0)
                if ITEMS[it].get("two") and g.equipment.get("offhand"):
                    tip += " · iki elli"
                self.hint.text = "%s  ·  %s" % (ITEMS[it]["name"], tip) if tip else ITEMS[it]["name"]
            else:
                self.hint.text = ""

    # ------------------------------------------------------------ klavye
    def _kdown(self, win, key, scancode, codepoint, mods):
        name = KEYNAMES.get(key, codepoint or "")
        if key == 27:  # Esc / Android geri tuşu
            from kivy.uix.modalview import ModalView
            other = [w for w in Window.children if isinstance(w, ModalView) and w is not self.panel]
            if other:                       # ayarlar gibi ayrı açılan pencere
                other[0].dismiss()
            elif self.panel:
                self.panel.dismiss()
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
        if self.panel is None and self.game:
            from ui.inputmap import bindings
            kb = bindings(self.app.settings)
            acts = {"use": lambda: self.game.use_selected(), "inventory": lambda: self.open_panel(InventoryPanel(self)),
                    "craft": lambda: self.open_panel(CraftPanel(self)),
                    "health": lambda: self.open_panel(HealthPanel(self)),
                    "map": lambda: self.open_panel(MapPanel(self)), "journal": lambda: self.open_panel(JournalPanel(self)),
                    "build": lambda: self.toggle_build(), "dodge": lambda: self.game.dodge(*self._move_vec()),
                    "pets": lambda: self.open_pets(), "spellbook": lambda: self.open_spellbook(),
                    "spell1": lambda: self.spell_bar.cast(0), "spell2": lambda: self.spell_bar.cast(1),
                    "spell3": lambda: self.spell_bar.cast(2), "spell4": lambda: self.spell_bar.cast(3),
                    "power": lambda: self.game.power_attack(), "target": lambda: self.game.cycle_target()}
            by_key = {v: a for a, v in kb.items() if a in acts or a == "rotate"}
            if len(name) == 1 and name in "123456789":
                self.game.hotbar_index = int(name) - 1
            elif name == "0":
                self.open_panel(InventoryPanel(self))         # 10. yuva = çanta
            elif name == "k":
                self.open_panel(InventoryPanel(self))
            elif by_key.get(name) == "rotate" and self.game.build is not None:
                self.game.build_rotate()
            elif by_key.get(name) in acts:
                acts[by_key[name]]()
            elif name == "enter" and self.game.build is not None:
                self.build_bar._confirm()
        return False

    def _tutorial_tick(self):
        """v1.1.1 Öğretici mod: sıradaki görev üstte; tamamlanınca bir sonrakine geçer; ok hedefin üstünde."""
        g = self.game
        st = self.app.settings
        view = self.view
        if g is None or not st.get("tutorial", True) or g.rules.get("creative") or getattr(g, "is_client", False) \
                or getattr(g.player, "ghost", False) or self.panel is not None:
            if self.tut_lbl.text:
                self.tut_lbl.text = ""
            view.tut_target = None
            return
        import time as _t
        now = _t.time()
        if now - getattr(self, "_tut_t", 0) < 0.5:
            return
        self._tut_t = now
        from game import tutorial as TU
        from ui.i18n import T
        done = list(st.get("tutorial_done") or [])
        step = TU.current(done)
        if step is None:
            if self.tut_lbl.text:
                self.tut_lbl.text = ""
            view.tut_target = None
            return
        prog = min(step["goal"], int(step["prog"](g)))
        if prog >= step["goal"]:
            done.append(step["id"])
            self.app.set_setting("tutorial_done", done)
            g.msg(T("Öğretici: görev tamam!") + " ✓ " + T(step["text"]), 3)
            g.sound("achievement")
            nxt = TU.current(done)
            if nxt is None:
                g.msg(T("Öğretici bitti. Artık kendi başınasın!"), 4)
            return
        i = [s_["id"] for s_ in TU.STEPS].index(step["id"]) + 1
        txt = "[b]%s %d/%d:[/b] %s  [color=ffd27a](%d/%d)[/color]\n[size=%d][color=e6dcc4]%s[/color][/size]" % (
            T("Öğretici"), i, len(TU.STEPS), T(step["text"]), prog, step["goal"], int(sp(12)), T(step["hint"]))
        if self.tut_lbl.text != txt:
            self.tut_lbl.text = txt
        view.tut_target = TU.target_point(g, step)

    @property
    def dpad(self):
        d = getattr(self, "_dpad", None)
        if d is None:
            from ui.hud2 import DirButtons
            d = self._dpad = DirButtons()
        return d

    # ------------------------------------------------------------ v1.1.1 oyun kumandası
    @property
    def pad(self):
        p = getattr(self, "_pad", None)
        if p is None:
            from ui.gamepad import Pad
            p = self._pad = Pad()
            p.on_press = self._pad_press
        return p

    def _pad_ok(self):
        return self.app.settings.get("pad_enabled", True)

    def _joy_axis(self, win, stickid, axisid, value):
        if self._pad_ok():
            self.pad.axis(axisid, value)
        return False

    def _joy_hat(self, win, stickid, hatid, value):
        if self._pad_ok():
            self.pad.hat(value)
        return False

    def _joy_down(self, win, stickid, buttonid):
        if self._pad_ok():
            self.pad.button(buttonid, True)
        return False

    def _joy_up(self, win, stickid, buttonid):
        if self._pad_ok():
            self.pad.button(buttonid, False)
        return False

    def _pad_press(self, code):
        """Bir kez basılan kumanda düğmesi -> eylem (basılı tutulan eylemler _controls'ta okunur)."""
        from ui.gamepad import pad_bindings, HELD
        g = self.game
        if g is None:
            return
        act = next((a for a, c in pad_bindings(self.app.settings).items() if c == code), None)
        if act is None or act in HELD:
            return
        if act == "pause":
            if self.panel is not None:
                try:
                    self.panel.dismiss()
                except Exception:
                    pass
            else:
                self.open_panel(PauseMenu(self))
            return
        if self.panel is not None:
            return
        from game.game_state import HOTBAR
        acts = {"use": lambda: g.use_selected(), "dodge": lambda: g.dodge(*self._move_vec()),
                "inventory": lambda: self.open_panel(InventoryPanel(self)),
                "craft": lambda: self.open_panel(CraftPanel(self)), "map": lambda: self.open_panel(MapPanel(self)),
                "journal": lambda: self.open_panel(JournalPanel(self)), "build": lambda: self.toggle_build(),
                "spellbook": lambda: self.open_spellbook(), "power": lambda: g.power_attack(),
                "target": lambda: g.cycle_target(),
                "hot_prev": lambda: setattr(g, "hotbar_index", (g.hotbar_index - 1) % HOTBAR),
                "hot_next": lambda: setattr(g, "hotbar_index", (g.hotbar_index + 1) % HOTBAR)}
        if act in acts:
            acts[act]()

    def _move_vec(self):
        mx, my, *_ = self._controls()
        return (mx, my) if (mx or my) else self.joy.vec

    def _kup(self, win, key, *a):
        self.keys.discard(KEYNAMES.get(key, ""))
        return False

    # ------------------------------------------------------------ kayıt
    def save_game(self, quiet=False):
        if not self.world_id or self.game is None or self.game.game_over or getattr(self.game, "is_client", False):
            return
        try:
            self.app.store.save(self.world_id, self.game.to_save())
            self.autosave_t = 0.0
            self.write_cover()
            if not quiet:
                self.game.msg("Oyun kaydedildi.")
        except OSError as e:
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
        if self.game and not self.game.dead:
            self.save_game(quiet=True)
        sess = getattr(self, "session", None)
        if sess is not None:
            sess.close()
            self.session = None
            if self.game is not None:
                self.game.remote_players = {}
                self.save_game(quiet=True)
        self.app.sm.current = "menu"

    def end_adventure(self):
        self.game = None
        self.app.sm.current = "enter"


# ====================================================================== UYGULAMA
DEFAULT_SETTINGS = {"texture_pack": "dogal", "ui_theme": "klasik", "volume": 0.6, "sound_on": True, "sfx_combat": True, "quality": "medium", "brightness": 1.0,
                    "fov": 1.0, "show_fps": False, "show_coords": True, "left_handed": False, "button_scale": 1.0,
                    "layout": None, "player_name": "", "big_buttons": False, "hud_hidden": [],
                    "ui_scale": 1.0, "text_scale": 1.0,
                    # v0.5.1
                    "stat_mode": "icons", "fps_limit": 60, "chunk_radius": 2, "input_mode": "touch",
                    "build_size": "normal", "build_buttons": "icon", "button_style": "both",
                    "creative_bar": "row",
                    "keybinds": {},
                    # v1.1.1 ayarlar (kullanıcı kararları 2026-12-17)
                    "vol_master": 0.6, "vol_music": 0.5, "vol_sfx": 1.0, "vol_ambient": 1.0, "vol_blocks": 1.0,
                    "vol_hostile": 1.0, "vol_friendly": 1.0, "vol_players": 1.0, "vol_weather": 1.0,
                    "subtitles": False, "effects": True, "hide_weather": False, "screen_shake": True,
                    "move_control": "joystick", "pad_binds": {}, "pad_enabled": True,
                    "tutorial": True, "tutorial_done": [], "language": "tr", "autosave_min": 1.5,
                    "mods_enabled": [], "beta_seen": False,
                    "mouse_aim": True, "mouse_wheel": True, "mouse_wheel_invert": False, "mouse_right": "use",
                    "mouse_middle": "dodge", "my_look": None}


class WildForgeApp(App):
    title = "WildForge Survival"
    icon = "assets/branding/icon.png"

    def build(self):
        register_fonts()
        normalize_density()
        self.touch_filter = TouchFilter()
        self.touch_filter.install()
        self.settings = dict(DEFAULT_SETTINGS)
        self._settings_path = os.path.join(self.user_data_dir, "settings.json")
        try:
            with open(self._settings_path, encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                for k, v in data.items():
                    if k in DEFAULT_SETTINGS:
                        self.settings[k] = v
            if self.settings.get("big_buttons") and self.settings.get("button_scale", 1.0) == 1.0:
                self.settings["button_scale"] = 1.2          # eski ayardan geçiş
            if "vol_master" not in data and "volume" in data:   # v1.1.1: eski tek ses düzeyi -> genel ses
                self.settings["vol_master"] = data["volume"]
        except (OSError, ValueError):
            pass
        if self.settings.get("texture_pack") == "yeni":     # v1.0.0: Yeni paketi kaldırıldı
            self.settings["texture_pack"] = "dogal"
        apply_ui_scale(self.settings.get("ui_scale", 1.0), self.settings.get("text_scale", 1.0))
        ExceptionManager.add_handler(CrashGuard(self))
        self.store = WorldStore(self.user_data_dir)
        self.map_cache = {}
        from ui.sprites import set_ui_theme
        self._theme_built = set_ui_theme(self.settings.get("ui_theme", "klasik"))   # v1.0.0.2 arayüz teması
        from ui.i18n import set_language
        set_language(self.settings.get("language", "tr"))                         # v1.1.1 dil
        from ui.theme import install_modal_shadows
        install_modal_shadows()                                                    # v1.1.1 pencere gölgeleri
        self.apply_mods()                                                          # v1.1.1 modlar
        self.sprites = Sprites(self.settings.get("texture_pack", "dogal"))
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
        Clock.schedule_interval(lambda dt: self.music_update(True), 1.0)      # v1.1.1 arka plan müziği
        return self.sm

    def goto(self, name):
        if name == "mp" and self.mp is None:
            return
        self.sm.current = name

    def _back(self, win, key, *a):
        """Android geri tuşu (27). İşlenmezse Kivy uygulamayı arka plana atar: oyun içinde ve alt
        ekranlarda her zaman burada işlenir (v0.3.2: 'oyundan atıyor' hatası)."""
        if key != 27:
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

    def rain_loop(self, level):
        """v0.5.0 yağmur sesi: yağmur şiddetine göre döngüde çalar (BUGS listesindeki eksik)."""
        snd = self.sounds.get("rain")
        if snd is None:
            return
        from ui.audio import volume
        base = volume(self.settings, "rain")                  # v1.1.1: Hava durumu kanalı
        on = level > 0.05 and base > 0 and not self.settings.get("hide_weather", False)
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
        """v1.1.1: ses kanalları (genel × kanal) ve açıklamalı alt yazı."""
        from ui.audio import volume, caption
        if self.settings.get("subtitles", False):
            cap = caption(name)
            if cap:
                self.add_caption(cap)
        snd = self.sounds.get(name)
        vol = volume(self.settings, name)
        if snd and vol > 0:
            if not self.settings.get("sfx_combat", True) and name in ("swing", "crit", "block", "dodge", "shoot",
                                                                       "zap", "roar", "slam"):
                return
            snd.volume = vol
            if snd.state == "play":
                snd.stop()
            snd.play()

    def add_caption(self, text):
        """v1.1.1 Erişilebilirlik: son sesler ekranın sağ altında kısa süre yazılır (aynı yazı yenilenir)."""
        import time as _t
        caps = getattr(self, "captions", [])
        now = _t.time()
        caps = [c for c in caps if now - c[1] < 3.0 and c[0] != text]
        caps.append((text, now))
        self.captions = caps[-5:]

    def apply_mods(self, data=True):
        """v1.1.1: etkin modlar. Veri modları açılışta bir kez; doku ve arayüz modları her çağrıda."""
        from game import mods
        from ui.sprites import set_mod_dirs
        try:
            mods.set_root(os.path.join(self.user_data_dir, "mods"))
            en = [m for m in (self.settings.get("mods_enabled") or []) if isinstance(m, str)]
            if data:
                mods.apply_data(en)
            set_mod_dirs(mods.image_dirs(en, {"texturepack", "creature"}), mods.image_dirs(en, {"ui"}))
        except Exception as e:                      # mod sorunu oyunu açılmaz hale getirmesin
            print("mod hatası:", e)

    def music_update(self, playing):
        """v1.1.1 arka plan müziği: oyun ekranında ya da menüde döngüde, kanal düzeyiyle."""
        snd = self.sounds.get("music")
        if snd is None:
            return
        from ui.audio import volume
        vol = round(volume(self.settings, "music") * 0.6, 2)
        if playing and vol > 0 and not getattr(self, "_in_bg", False):
            if snd.state != "play":
                snd.loop = True
                snd.volume = vol
                snd.play()
            elif abs(snd.volume - vol) > 0.02:
                snd.volume = vol
        elif snd.state == "play":
            snd.stop()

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

    def set_setting(self, key, value):
        self.settings[key] = value
        if key == "texture_pack" and value != getattr(self.sprites, "requested", None):
            self.sprites.load(value)                     # doku paketi hemen değişir (menüde de)
            gs_ = self.game_screen
            gs_.view.chunk_tex = {}
            gs_._inv_version = -1
        if key == "ui_theme":                            # v1.0.0.2: ekranlar yeni temayla yeniden kurulur
            from ui.sprites import set_ui_theme, ui_theme
            if set_ui_theme(value) != getattr(self, "_theme_built", "klasik"):
                self._theme_built = ui_theme()
                tex_map = self.sprites.reload_ui()
                Clock.schedule_once(lambda dt: self._rescale_now(), 0)
                Clock.schedule_once(lambda dt: self._retheme_live(tex_map), 0.05)   # v1.0.1
        if key == "language":                            # v1.1.1: ekranlar yeni dille baştan kurulur
            from ui.i18n import set_language, language
            if language() != value:
                set_language(value)
                Clock.schedule_once(lambda dt: self._rescale_now(), 0)
        if key.startswith("vol_") or key in ("sound_on", "hide_weather"):    # v1.1.1 ses düzeyi hemen
            self.music_update(True)
            if key in ("vol_weather", "vol_master", "sound_on", "hide_weather"):
                self.rain_loop(0)
        if key in ("ui_scale", "text_scale"):
            apply_ui_scale(self.settings.get("ui_scale", 1.0), self.settings.get("text_scale", 1.0))
            Clock.schedule_once(lambda dt: self._rescale_now(), 0)
        if key in ("left_handed", "button_scale", "layout", "fov", "brightness", "quality", "hud_hidden",
                   "show_coords", "ui_scale", "text_scale", "stat_mode", "fps_limit", "chunk_radius", "input_mode",
                   "build_size", "build_buttons", "texture_pack", "button_style", "creative_bar", "effects",
                   "hide_weather", "move_control", "language"):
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

    def _retheme_live(self, tex_map=None):
        """v1.0.1: baştan kurulmayan oyun ekranı (HUD) ve açık pencereler yeni temaya geçer."""
        from ui.retheme import retheme_tree
        n = 0
        try:
            for scr in self.sm.screens:
                n += retheme_tree(scr, tex_map)
            for w in list(Window.children):
                n += retheme_tree(w, tex_map)
            from kivy.uix.widget import Widget as _W
            gs = self.game_screen                    # o an ekranda olmayan HUD parçaları (ör. inşa çubuğu)
            for v in list(vars(gs).values()):
                if isinstance(v, _W) and v.parent is None:
                    n += retheme_tree(v, tex_map)
        except Exception as e:                       # tema değişimi oyunu asla düşürmesin
            print("retheme hatası:", e)
        self._retheme_count = n
        return n

    def _rescale_now(self):
        from kivy.uix.modalview import ModalView
        reopen = None
        for w in list(Window.children):
            if isinstance(w, OptionsPanel):
                reopen = (w.screen, getattr(w, "tab", "video"))
                w.dismiss()
            elif isinstance(w, ModalView):
                w.dismiss()                      # diğer pencereler yeni ölçüyle yeniden açılır
        self.rebuild_screens()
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

    def create_world(self, name, seed, mode, options=None):
        def gen():
            yield 0.1, "Dünya oluşturuluyor…"
            g = Game(seed=seed, mode=mode, name=name, options=options)
            yield 0.7, "Çevre hazırlanıyor…"
            wid = self.store.new_id(g.world_name)
            yield 0.85, "Kaydediliyor…"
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
            yield 0.15, "Kayıt okunuyor…"
            data = self.store.load(wid)
            if data is None:
                raise ValueError("kayıt bulunamadı ya da bozuk")
            from game.modes import validate_save
            ok, why = validate_save(data)               # v0.6.0: yanlış/bozuk mod güvenli biçimde reddedilir
            if not ok:
                raise ValueError(why)
            yield 0.5, "Dünya yükleniyor…"
            g = Game.from_save(data)
            yield 0.9, "Hazırlanıyor…"
            self.game_screen.start(g, wid)
            return g
        self.loading.run(gen(), lambda g: setattr(self.sm, "current", "game"), lambda e: self.goto("enter"))

    def on_pause(self):
        self.rain_loop(0)                          # arka planda yağmur sesi çalmasın
        self._in_bg = True                         # v1.1.1: arka planda müzik de çalmasın
        self.music_update(False)
        gs = self.game_screen
        if self.sm.current == "game" and gs.game and not gs.game.dead:
            gs.save_game(quiet=True)
        return True

    def on_resume(self):
        self._in_bg = False

    def on_stop(self):
        self.on_pause()


_BASE = {"density": None, "fontscale": None}


def normalize_density():
    """Arayüz her cihazda ekranın benzer bir oranını kaplasın: ekran yüksekliği ~400–440 dp olacak biçimde
    yoğunluk ayarlanır. Büyük ama düşük yoğunluklu ekranlarda (tablet, emülatör) düğmeler küçük kalmaz."""
    from kivy.metrics import Metrics
    h = min(Window.height, Window.width)
    if h <= 0:
        return
    want = h / 430.0
    cur = Metrics.density
    if cur < want * 0.85 or cur > want * 1.6:
        Metrics.density = round(max(0.8, want), 3)
    _BASE["density"] = Metrics.density
    _BASE["fontscale"] = Metrics.fontscale


def apply_ui_scale(ui, text):
    """v0.4.1 Ayarlar > Görüntü: Arayüz boyutu (bütün pencere ve düğme ölçüleri) ve Yazı boyutu.
    Yeni açılan pencereler hemen yeni ölçüyle açılır; ekrandaki düğmeler de yeniden yerleştirilir."""
    from kivy.metrics import Metrics
    if _BASE["density"] is None:
        _BASE["density"] = Metrics.density
        _BASE["fontscale"] = Metrics.fontscale
    ui = max(0.7, min(1.4, float(ui or 1.0)))
    text = max(0.7, min(1.6, float(text or 1.0)))
    Metrics.density = round(_BASE["density"] * ui, 3)
    Metrics.fontscale = round((_BASE["fontscale"] or 1.0) * text, 3)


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
        self.n += 1
        if self.n > 200:                 # sonsuz hata döngüsü: bırak
            return ExceptionManager.RAISE
        tb = traceback.format_exc()
        if self.n <= 20:
            self.app.log_crash(tb)
        try:
            g = self.app.game_screen.game
            if g is not None:
                g.msg("Bir hata yakalandı ve kaydedildi (Oyun Hakkında'da görünür): %s" % inst, 5)
        except Exception:
            pass
        return ExceptionManager.PASS


if __name__ == "__main__":
    WildForgeApp().run()
