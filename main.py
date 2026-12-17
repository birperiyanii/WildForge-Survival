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
        self.subtitle_lbl = Label(text="", font_size=sp(14), size_hint=(None, None), halign="center",
                                  valign="middle", color=(1, 1, 0.9, 0.95),
                                  outline_width=1, outline_color=(0, 0, 0, 1))
        self.subtitle_lbl.bind(size=lambda w, v: setattr(w, "text_size", w.size))
        root.add_widget(self.subtitle_lbl)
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
        self.minimap = MiniMap(size_hint=(None, None))
        self.minimap.bind(on_release=lambda *a: self.open_panel(MapPanel(self)))
        self.coord_plate = Plate(size_hint=(None, None))
        for w in (self.btn_journal, self.btn_pause, self.clock_plate, self.mp_plate, self.btn_chat,
                  self.minimap, self.coord_plate, self.btn_pets):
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
        self.btn_build = IconButton("build", "İnşa Et", kind="square", size_hint=(None, None))
        self.btn_build.bind(on_release=lambda *a: self.toggle_build())
        self.btn_bag = IconButton("bag", "Çanta", kind="square", size_hint=(None, None))
        self.btn_bag.bind(on_release=lambda *a: self.open_panel(InventoryPanel(self)))
        bar = BoxLayout(size_hint=(None, None), padding=dp(4), spacing=dp(2))
        panel_bg(bar, "ui_panel_dark", border=(24, 24, 24, 24))
        self.hotbar = []
        for i in range(HOTBAR):
            sv = SlotView(app.sprites, index=i)
            sv.bind(on_release=self._select_hotbar)
            bar.add_widget(sv)
            self.hotbar.append(sv)
        self.hotbar_box = bar
        self.controls = {"joy": self.joy, "act": self.btn_act, "use": self.btn_use, "block": self.btn_block,
                         "dodge": self.btn_dodge, "build": self.btn_build, "bag": self.btn_bag, "hotbar": bar,
                         "msg": self.msg_lbl, "journal": self.btn_journal,
                         "pause": self.btn_pause, "minimap": self.minimap, "coords": self.coord_plate,
                         "mp": self.mp_plate, "clock": self.clock_plate, "chat": self.btn_chat,
                         "pets": self.btn_pets}
        for k in ("act", "use", "block", "dodge", "build", "bag", "hotbar"):
            root.add_widget(self.controls[k])
        self.hint = Label(text="", font_size=sp(12), size_hint=(None, None), size=(dp(460), dp(20)),
                          outline_width=2, outline_color=(0, 0, 0, 1))
        root.add_widget(self.hint)
        self.build_bar = BuildBar(self, size_hint=(0.6, None), height=dp(160), pos_hint={"center_x": 0.5, "y": 0.01})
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
        if getattr(self, "session", None) is None:
            h |= {"mp", "chat"}                      # tek oyunculu: çok oyunculu öğeleri yok
        if not self.app.settings.get("show_coords", True):
            h.add("coords")
        g = self.game
        if g is None or getattr(g, "is_client", False) or not g.all_pets():
            h.add("pets")                            # evcil hayvan yokken düğme görünmez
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
        if W < 10:
            return
        m = 0.014 * H
        st_h = 0.255 * H
        self.stats.size = (0.52 * H, st_h)
        self.stats.pos = (m, H - m - st_h)
        self.cond_btn.size = (0.4 * H, 0.075 * H)
        self.cond_btn.pos = (m, self.stats.y - 0.08 * H)
        self.boss_bar.size = (W * 0.4, dp(40))
        self.boss_bar.pos = (W * 0.3, H * 0.74)
        self.fps_lbl.pos = (W / 2 - dp(40), H - dp(20))
        self.subtitle_lbl.size = (min(W * 0.7, dp(700)), dp(44))
        self.subtitle_lbl.pos = (W / 2 - self.subtitle_lbl.width / 2, H * 0.18)
        self.apply_layout(self.layout)

    def apply_layout(self, lay):
        W, H = self.root.size
        if W < 10:
            return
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
        for k, w in self.controls.items():
            cx, cy, sc = lay[k]
            if k == "joy":
                w.home_frac = (cx, cy)
                w.base_r = BASE_SIZE["joy"] * H / 2 * sc * bs
                rx = min(W * 0.45, cx * W + w.base_r * 2.6)
                w.pos, w.size = (0, 0), (rx, min(H * 0.6, cy * H + w.base_r * 2.4))
                w._idle()
                continue
            if k == "hotbar":
                slot = lay["_slot"] * H * sc * bs
                pad = dp(4)
                w.size = (slot * HOTBAR + dp(2) * (HOTBAR - 1) + 2 * pad, slot + 2 * pad)
                w.center = (cx * W, cy * H)
                w.y = max(0, w.y)
                self.hint.center_x = w.center_x
                self.hint.y = w.top + dp(2)
                show(k, w)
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
                show(k, w)
                continue
            s = BASE_SIZE[k] * H * sc * bs
            w.size = (s, s)
            w.center = (cx * W, cy * H)
            show(k, w)
        # Kontrol modu / D-pad görünürlüğü (ayarlar)
        if self.edit is None:
            cmode = self.app.settings.get("control_mode", "touch")
            show_dpad = bool(self.app.settings.get("show_dpad", True))
            touch_controls = ("joy", "act", "use", "block", "inv", "build")
            if cmode == "keyboard_mouse":
                for k in touch_controls:
                    w = self.controls.get(k)
                    if w is not None:
                        w.opacity = 0
                        w.disabled = True
                        w.x = -10 * W
            elif not show_dpad:
                w = self.controls.get("joy")
                if w is not None:
                    w.opacity = 0
                    w.disabled = True
                    w.x = -10 * W
        self.tags_lbl.size = (0.42 * H, 0.2 * H)
        self.tags_lbl.text_size = self.tags_lbl.size
        self.tags_lbl.font_size = 0.03 * H * ts
        self.tags_lbl.pos = (W - 0.014 * H - self.tags_lbl.width, H * 0.36)

    def edit_layout(self):
        if self.edit is not None or self.game is None:
            return
        self.edit = LayoutEditor(self, self.controls, self._edit_done, size=self.root.size, pos=self.root.pos)
        self.root.add_widget(self.edit)

    def _edit_done(self, lay):
        if lay is not None:
            self.app.set_setting("layout", {k: v for k, v in lay.items() if k != "_slot"})
        self.root.remove_widget(self.edit)
        self.edit = None
        self.relayout()

    def apply_settings(self):
        s = self.app.settings
        self.view.set_options(fov=s["fov"], brightness=s["brightness"], quality=s["quality"])
        if getattr(self, "_ev", None) is not None and self.app.sm.current == "game":
            self._ev.cancel()
            self._ev = Clock.schedule_interval(self.tick, 1 / (30.0 if s["quality"] == "low" else 60.0))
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
        Window.bind(on_key_down=self._kdown, on_key_up=self._kup)
        self.apply_settings()
        self._ev = Clock.schedule_interval(self.tick, 1 / (30.0 if self.app.settings["quality"] == "low" else 60.0))

    def on_leave(self, *a):
        Window.unbind(on_key_down=self._kdown, on_key_up=self._kup)
        if self._ev is not None:
            self._ev.cancel()
            self._ev = None

    def open_panel(self, panel):
        if self.panel is not None or self.game is None:
            return
        self.panel = panel
        self.game.interact_held = False
        self.joy.reset()                          # yürürken açılan pencere çubuğu takılı bırakmasın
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
            for w in (self.hotbar_box, self.hint, self.btn_build, self.btn_bag):
                w.opacity, w.disabled = 0, True
                w.x -= 10 * self.root.width
            self.root.add_widget(self.build_bar)
        elif not on and self.build_bar.parent is not None:
            self.root.remove_widget(self.build_bar)
            for w in (self.hotbar_box, self.hint, self.btn_build, self.btn_bag):
                w.opacity, w.disabled = 1, False
            self.relayout()

    def _select_hotbar(self, slot):
        self.game.hotbar_index = slot.index
        self._hot_index = -1

    # ------------------------------------------------------------ ana döngü
    def _controls(self):
        mx, my = self.joy.vec
        for k in self.keys:
            if k in KEYS_MOVE:
                mx += KEYS_MOVE[k][0]
                my += KEYS_MOVE[k][1]
        run = (mx * mx + my * my) > 0.95 ** 2 and self.joy._touch is not None or "shift" in self.keys \
            or "lshift" in self.keys or "rshift" in self.keys
        held = self.btn_act.held or self._act_tap or "e" in self.keys or "spacebar" in self.keys
        self._act_tap = False
        blk = self.btn_block.held or "q" in self.keys
        return mx, my, run, held, blk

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
            g.interact_held = held
            g.set_blocking(blk)
            g.update(dt, mx, my, run=run)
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
            self.autosave_t += dt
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

    def open_character(self):
        if self.game is not None and not getattr(self.game, "is_client", False):
            from ui.panels5 import CharacterPanel
            self.open_panel(CharacterPanel(self))

    def open_pets(self):
        if self.game is not None and not getattr(self.game, "is_client", False):
            from ui.panels4 import PetsPanel
            self.open_panel(PetsPanel(self))

    def _mp_ended(self, why):
        """Misafir: Host kapandı ya da bağlantı geri gelmedi."""
        self.session = None
        self.game = None
        self.app.sm.current = "mp"
        mp = self.app.mp
        if mp is not None:
            mp.show("join", note="[color=ff9a88]Oturum sona erdi: %s[/color]\nHost dünyası Host'un cihazında "
                                 "kayıtlı; Host tekrar açınca yeniden katılabilirsin." % why)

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
            if g.npc_in_front() is not None:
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
        names = ["[color=ff9a88]%s[/color]" % CONDITIONS[c]["name"] for c in g.health.conditions] + \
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
            self.boss_lbl.text = "%s  [size=12]%d. aşama[/size]" % (BOSSES[boss.bid]["name"], boss.phase + 1)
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
        # Erişilebilirlik altyazıları
        sq = getattr(self.app, "subtitle_queue", [])
        if self.app.settings.get("subtitles", False) and sq:
            now_t = 1/60.0
            for it in sq:
                it["t"] = it.get("t", 0) - now_t
            sq[:] = [it for it in sq if it.get("t", 0) > 0]
            self.subtitle_lbl.text = " | ".join(it["text"] for it in sq[-2:])
        else:
            self.subtitle_lbl.text = ""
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
        self.keys.add(name)
        if self.panel is None and self.game:
            act = {"f": lambda: self.game.use_selected(), "i": lambda: self.open_panel(InventoryPanel(self)),
                   "c": lambda: self.open_panel(CraftPanel(self)), "h": lambda: self.open_panel(HealthPanel(self)),
                   "m": lambda: self.open_panel(MapPanel(self)), "j": lambda: self.open_panel(JournalPanel(self)),
                   "b": lambda: self.toggle_build(), "k": lambda: self.open_panel(InventoryPanel(self)),
                   "x": lambda: self.game.dodge(*self.joy.vec)}
            if name in "123456" and len(name) == 1:
                self.game.hotbar_index = int(name) - 1
            elif name in act:
                act[name]()
            elif name == "r" and self.game.build is not None:
                self.game.build_rotate()
            elif name == "enter" and self.game.build is not None:
                self.build_bar._confirm()
        return False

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
            if not quiet:
                self.game.msg("Oyun kaydedildi.")
        except OSError as e:
            self.game.msg("Kayıt başarısız: %s" % e, 4)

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
DEFAULT_SETTINGS = {
    "volume": 0.6, "sound_on": True, "sfx_combat": True, "quality": "medium", "brightness": 1.0,
    "fov": 1.0, "show_fps": False, "show_coords": True, "left_handed": False, "button_scale": 1.0,
    "layout": None, "player_name": "", "big_buttons": False, "hud_hidden": [],
    "ui_scale": 1.0, "text_scale": 1.0,
    # Genel
    "tutorial_mode": True,
    # Ses kanalları
    "music_volume": 0.6, "ambient_volume": 0.6, "sfx_volume": 0.8, "block_volume": 0.8,
    "hostile_mob_volume": 0.8, "friendly_mob_volume": 0.8, "player_volume": 0.8, "weather_volume": 0.7,
    # Erişilebilirlik
    "subtitles": False, "subtitles_all_sounds": True, "visual_effects": True, "hide_weather": False,
    # Kontroller
    "control_mode": "touch", "gamepad_enabled": False, "show_dpad": True,
    # Dil / Beta / Mod
    "language": "tr",
    "beta_features": {},
    "mods_enabled": [],
}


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
        except (OSError, ValueError):
            pass
        apply_ui_scale(self.settings.get("ui_scale", 1.0), self.settings.get("text_scale", 1.0))
        ExceptionManager.add_handler(CrashGuard(self))
        self.store = WorldStore(self.user_data_dir)
        self.map_cache = {}
        self.sprites = Sprites()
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

    # -------------------------------------------------------- ses kanalları / altyazı
    _SOUND_CATEGORY = {
        "rain": "weather", "wind": "weather", "storm": "weather",
        "hit": "player", "pickup": "player", "craft": "player", "eat": "player", "walk": "player",
        "swing": "combat", "crit": "combat", "block": "combat", "dodge": "combat", "shoot": "combat",
        "zap": "combat", "roar": "hostile", "slam": "hostile",
        "cow": "friendly", "sheep": "friendly", "pig": "friendly", "chicken": "friendly",
        "wolf": "hostile", "bear": "hostile", "boar": "hostile",
        "place": "block", "break": "block", "chest": "block", "door": "block",
        "music": "music", "ambient": "ambient", "discover": "ambient",
    }
    _SOUND_SUBTITLE = {
        "rain": "Yağmur sesi", "wind": "Rüzgar uğultusu", "storm": "Fırtına", "hit": "Darbe sesi",
        "pickup": "Eşya alındı", "craft": "Üretim sesi", "eat": "Yeme sesi", "walk": "Adım sesi",
        "swing": "Saldırı", "crit": "Kritik vuruş", "block": "Bloklama", "dodge": "Kaçınma",
        "shoot": "Atış", "zap": "Elektrik çarpması", "roar": "Kükreme", "slam": "Çarpma",
        "cow": "İnek böğürüyor", "sheep": "Koyun sesi", "pig": "Domuz sesi", "chicken": "Tavuk sesi",
        "wolf": "Kurt sesi", "bear": "Ayı sesi", "boar": "Yaban domuzu sesi",
        "place": "Blok yerleştirildi", "break": "Blok kırıldı", "chest": "Sandık açıldı", "door": "Kapı sesi",
        "discover": "Keşif sesi", "ambient": "Ortam sesi", "music": "Müzik",
    }

    def _sound_volume(self, name, level=1.0):
        s = self.settings
        if not s.get("sound_on", True):
            return 0.0
        master = float(s.get("volume", 0.6))
        cat = self._SOUND_CATEGORY.get(name, "sfx")
        cat_key = {
            "music": "music_volume", "ambient": "ambient_volume", "weather": "weather_volume",
            "block": "block_volume", "hostile": "hostile_mob_volume", "friendly": "friendly_mob_volume",
            "player": "player_volume", "combat": "sfx_volume", "sfx": "sfx_volume",
        }.get(cat, "sfx_volume")
        return round(master * float(s.get(cat_key, 0.8)) * max(0.0, min(1.0, level)), 3)

    def push_subtitle(self, text, duration=1.8):
        """Erişilebilirlik altyazısı için olay kuyruğu (UI varsa gösterir)."""
        if not self.settings.get("subtitles", False) or not text:
            return
        q = getattr(self, "subtitle_queue", None)
        if q is None:
            q = self.subtitle_queue = []
        q.append({"text": str(text), "t": float(duration)})
        del q[:-6]

    def rain_loop(self, level):
        """Yağmur sesi: yağmur şiddetine göre döngüde çalar."""
        snd = self.sounds.get("rain")
        if snd is None:
            return
        if self.settings.get("hide_weather", False):
            level = 0
        vol = self._sound_volume("rain", level) * 0.55
        on = level > 0.05 and vol > 0
        if on:
            if snd.state != "play":
                snd.loop = True
                snd.volume = vol
                snd.play()
            elif abs(snd.volume - vol) > 0.04:
                snd.volume = vol
            self.push_subtitle(self._SOUND_SUBTITLE.get("rain", "Yağmur sesi"), 1.0)
        elif snd.state == "play":
            snd.stop()

    def play(self, name):
        snd = self.sounds.get(name)
        if not snd:
            return
        vol = self._sound_volume(name, 1.0)
        if vol <= 0:
            return
        cat = self._SOUND_CATEGORY.get(name, "sfx")
        if not self.settings.get("sfx_combat", True) and name in ("swing", "crit", "block", "dodge", "shoot",
                                                                   "zap", "roar", "slam"):
            return
        if cat == "weather" and self.settings.get("hide_weather", False):
            return
        snd.volume = vol
        if snd.state == "play":
            snd.stop()
        snd.play()
        if self.settings.get("subtitles", False) and (self.settings.get("subtitles_all_sounds", True) or cat in ("ambient", "weather", "hostile", "friendly")):
            self.push_subtitle(self._SOUND_SUBTITLE.get(name, name), 1.6)

    def set_setting(self, key, value):
        self.settings[key] = value
        if key in ("ui_scale", "text_scale"):
            apply_ui_scale(self.settings.get("ui_scale", 1.0), self.settings.get("text_scale", 1.0))
            self.refresh_scale()                    # v0.5.0 Beta (A3): açık ekran/pencere aynı anda tazelenir
        if key in ("left_handed", "button_scale", "layout", "fov", "brightness", "quality", "hud_hidden",
                   "show_coords", "ui_scale", "text_scale", "control_mode", "show_dpad", "hide_weather",
                   "visual_effects", "subtitles", "language"):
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

    def refresh_scale(self):
        """v0.5.0 Beta (A3): Arayüz/yazı boyutu değişince içinde bulunulan ekran (menü, dünya listesi,
        hakkında) yeni ölçülerle yeniden kurulur ve açık Ayarlar penceresi tazelenir; oyun içi HUD
        set_setting'deki mevcut dal ile uygulanır. Bir sonraki karede çalışır (dokunuş bittikten sonra)."""
        def _go(dt):
            try:
                sc = self.sm.get_screen(self.sm.current)
            except Exception:
                sc = None
            if hasattr(sc, "rebuild"):
                sc.rebuild()
            p = getattr(self, "_options", None)
            if p is not None and getattr(p, "current_tab", None):
                p.rebuild()
        Clock.schedule_once(_go, 0)

    def open_settings(self, screen):
        gs = self.game_screen
        if getattr(gs, "joy", None) is not None:
            gs.joy.reset()
        p = OptionsPanel(self, screen)
        self._options = p
        p.bind(on_dismiss=lambda *a: self._options_closed(p))
        if screen is self.game_screen:
            p.bind(on_dismiss=lambda *a: self.game_screen.apply_settings())
        p.open()

    def _options_closed(self, p):
        if getattr(self, "_options", None) is p:
            self._options = None

    open_settings_panel = open_settings      # eski çağrılar için

    def log_crash(self, text):
        try:
            with open(os.path.join(self.user_data_dir, "crash.log"), "a", encoding="utf-8") as f:
                f.write("\n--- %s (sürüm %s)\n%s" % (time.strftime("%Y-%m-%d %H:%M:%S"), C.VERSION_LABEL, text))
        except OSError:
            pass

    # -------------------------------------------------------- dünya açma (yükleme ekranıyla)
    def create_world(self, name, seed, mode, options=None):
        def gen():
            yield 0.1, "Dünya oluşturuluyor…"
            g = Game(seed=seed, mode=mode, name=name, options=options or {})
            yield 0.7, "Çevre hazırlanıyor…"
            wid = self.store.new_id(g.world_name)
            yield 0.85, "Kaydediliyor…"
            self.game_screen.start(g, wid)
            self.game_screen.save_game(quiet=True)
            g.msg("%s — %s. Seed: %d" % (g.world_name, MODES[mode]["name"], g.seed), 6)
            g.journal_event("Macera başladı (%s)" % MODES[mode]["name"])
            return g
        self.loading.run(gen(), lambda g: setattr(self.sm, "current", "game"), lambda e: self.goto("enter"))

    def play_world(self, wid):
        def gen():
            yield 0.15, "Kayıt okunuyor…"
            data = self.store.load(wid)
            if data is None:
                raise ValueError("kayıt bulunamadı ya da bozuk")
            yield 0.5, "Dünya yükleniyor…"
            g = Game.from_save(data)
            yield 0.9, "Hazırlanıyor…"
            self.game_screen.start(g, wid)
            return g
        self.loading.run(gen(), lambda g: setattr(self.sm, "current", "game"), lambda e: self.goto("enter"))

    def on_pause(self):
        self.rain_loop(0)                          # arka planda yağmur sesi çalmasın
        gs = self.game_screen
        if self.sm.current == "game" and gs.game and not gs.game.dead:
            gs.save_game(quiet=True)
        return True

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
