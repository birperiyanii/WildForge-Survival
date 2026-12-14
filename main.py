"""WildForge Survival — giriş noktası.  Masaüstü: python main.py
Kontroller (masaüstü test için): WASD/oklar hareket, Shift koş, E/Space etkileşim (basılı tut),
F kullan, 1-6 hızlı erişim, I envanter, C üretim, B inşa, M harita, J günlük, H sağlık, Esc duraklat."""

import json
import os

from kivy.config import Config
Config.set("graphics", "resizable", "1")
Config.set("input", "mouse", "mouse,multitouch_on_demand")

from kivy.app import App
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
from ui.panels import (InventoryPanel, CraftPanel, ChestPanel, PauseMenu, DeathPanel, CampfirePanel,
                       HealthPanel, title_label, GOLD_TXT)
from ui.panels2 import MapPanel, JournalPanel, GameSettingsPanel
from ui.panels3 import EquipPanel, ForgePanel
from ui.hud import HoldButton
from ui.build import BuildBar
from ui.renderer import WorldView
from ui.sprites import Sprites, PS, ui_path

KEYNAMES = {v: k for k, v in Keyboard.keycodes.items()}
KEYS_MOVE = {"w": (0, 1), "up": (0, 1), "s": (0, -1), "down": (0, -1),
             "a": (-1, 0), "left": (-1, 0), "d": (1, 0), "right": (1, 0)}
DEFAULT_SETTINGS = {"volume": 0.6, "show_fps": False, "big_buttons": False, "left_handed": False}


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
        self.root = FloatLayout()
        self.add_widget(self.root)
        self.view = WorldView(app.sprites, size_hint=(1, 1))
        self.root.add_widget(self.view)
        self._build_hud()

    # ------------------------------------------------------------ arayüz yerleşimi
    def _build_hud(self):
        app, root = self.app, self.root
        big = 1.2 if app.settings["big_buttons"] else 1.0
        left = app.settings["left_handed"]
        side = (lambda r: {"x": 1 - r}) if left else (lambda r: {"right": r})

        self.bars = StatBars(app.sprites, size_hint=(None, None), size=(dp(214), dp(128)),
                             pos_hint={"x": 0.008, "top": 0.985})
        root.add_widget(self.bars)
        self.cond_btn = flat_button("", style="wood", font_size=sp(12), size_hint=(None, None), size=(dp(214), dp(34)),
                                    markup=True)
        self.cond_btn.bind(on_release=lambda *a: self.open_panel(HealthPanel(self)))
        self.bars.bind(y=lambda b, y: setattr(self.cond_btn, "top", y - dp(2)))
        self.cond_btn.pos_hint = {"x": 0.008}
        root.add_widget(self.cond_btn)

        self.clock = Label(text="", font_size=sp(15), bold=True, size_hint=(None, None), size=(dp(360), dp(46)),
                           halign="center", valign="top", markup=True,
                           pos_hint={"center_x": 0.5, "top": 0.985}, outline_width=2, outline_color=(0, 0, 0, 1))
        self.clock.bind(size=lambda l, s: setattr(l, "text_size", s))
        root.add_widget(self.clock)
        self.msg_lbl = Label(text="", font_size=sp(15), size_hint=(0.56, None), height=dp(86), halign="center",
                             valign="top", pos_hint={"center_x": 0.5, "top": 0.9}, outline_width=2,
                             outline_color=(0, 0, 0, 1))
        self.msg_lbl.bind(size=lambda l, s: setattr(l, "text_size", s))
        root.add_widget(self.msg_lbl)
        self.fps_lbl = Label(text="", font_size=sp(11), size_hint=(None, None), size=(dp(80), dp(18)),
                             pos_hint={"right": 0.99, "y": 0.0}, outline_width=1, outline_color=(0, 0, 0, 1))
        root.add_widget(self.fps_lbl)

        top = BoxLayout(size_hint=(None, None), size=(dp(256), dp(44)), spacing=dp(4),
                        pos_hint={"right": 0.992, "top": 0.985})
        for text, fn in (("Ekipman", lambda *a: self.open_panel(EquipPanel(self))),
                         ("Harita", lambda *a: self.open_panel(MapPanel(self))),
                         ("Günlük", lambda *a: self.open_panel(JournalPanel(self))),
                         ("II", lambda *a: self.open_panel(PauseMenu(self)))):
            b = flat_button(text, style="wood", font_size=sp(13))
            b.bind(on_release=fn)
            top.add_widget(b)
        root.add_widget(top)

        jpos = {"right": 1} if left else {"x": 0}
        self.joy = Joystick(size_hint=(0.38, 0.62), pos_hint=dict(jpos, y=0))
        root.add_widget(self.joy)

        s = dp(94) * big
        self.btn_act = round_button("Vur /\nTopla", size_hint=(None, None), size=(s, s),
                                    pos_hint=dict(side(0.975), y=0.05), font_size=sp(14))
        root.add_widget(self.btn_act)
        s2 = dp(70) * big
        self.btn_use = round_button("Kullan", size_hint=(None, None), size=(s2, s2), pos_hint=dict(side(0.86), y=0.035))
        self.btn_use.bind(on_release=lambda *a: self.game and self.game.use_selected())
        root.add_widget(self.btn_use)
        # v0.3.0 savaş: Kaçın (atılma) ve Savun (kalkanla, basılı tut)
        self.btn_dodge = round_button("Kaçın", size_hint=(None, None), size=(s2 * 0.9, s2 * 0.9),
                                      pos_hint=dict(side(0.755), y=0.035), font_size=sp(12))
        self.btn_dodge.bind(on_release=lambda *a: self.game and self.game.dodge(*self.joy.vec))
        root.add_widget(self.btn_dodge)
        self.btn_block = round_button("Savun", size_hint=(None, None), size=(s2 * 0.9, s2 * 0.9),
                                      pos_hint=dict(side(0.86), y=0.2), font_size=sp(12))
        root.add_widget(self.btn_block)
        from kivy.uix.widget import Widget as _W
        self.boss_bar = BoxLayout(orientation="vertical", size_hint=(0.42, None), height=dp(40),
                                  pos_hint={"center_x": 0.5, "top": 0.885}, opacity=0)
        self.boss_lbl = Label(text="", font_size=sp(14), bold=True, markup=True, outline_width=2,
                              outline_color=(0, 0, 0, 1), size_hint_y=None, height=dp(20))
        self.boss_bar.add_widget(self.boss_lbl)
        self.boss_hp = _W(size_hint_y=None, height=dp(12))
        self.boss_bar.add_widget(self.boss_hp)
        with self.boss_hp.canvas:
            Color(0.1, 0.05, 0.05, 0.9)
            self._bhp_bg = Rectangle()
            Color(0.85, 0.15, 0.2, 1)
            self._bhp = Rectangle()
        root.add_widget(self.boss_bar)
        s3 = dp(60) * big
        for text, y, fn in (("İnşa", 0.48, lambda *a: self.toggle_build()),
                            ("Üret", 0.375, lambda *a: self.open_panel(CraftPanel(self))),
                            ("Çanta", 0.27, lambda *a: self.open_panel(InventoryPanel(self)))):
            b = round_button(text, size_hint=(None, None), size=(s3, s3), pos_hint=dict(side(0.975), y=y))
            b.bind(on_release=fn)
            root.add_widget(b)

        self.build_bar = BuildBar(self, size_hint=(0.6, None), height=dp(160), pos_hint={"center_x": 0.5, "y": 0.01})
        n = HOTBAR
        bar = BoxLayout(size_hint=(None, None), size=(dp(54) * n + dp(4) * (n - 1), dp(54)),
                        spacing=dp(4), pos_hint={"center_x": 0.5, "y": 0.015})
        self.hotbar = []
        for i in range(n):
            sv = SlotView(app.sprites, index=i)
            sv.bind(on_release=self._select_hotbar)
            bar.add_widget(sv)
            self.hotbar.append(sv)
        root.add_widget(bar)
        self.hotbar_box = bar
        self.hint = Label(text="", font_size=sp(12), size_hint=(None, None), size=(dp(420), dp(20)),
                          pos_hint={"center_x": 0.5}, outline_width=2, outline_color=(0, 0, 0, 1))
        bar.bind(top=lambda b, t: setattr(self.hint, "y", t + dp(2)))
        root.add_widget(self.hint)

    def rebuild_hud(self):
        """Ayarlar değişince (büyük düğme, sol el) arayüzü yeniden kurar."""
        for w in list(self.root.children):
            if w is not self.view:
                self.root.remove_widget(w)
        self._build_hud()
        self._inv_version = -1

    # ------------------------------------------------------------ yaşam döngüsü
    def start(self, game, world_id):
        if self.game is not None and self.game.build is not None:
            self.toggle_build(False)
        self.game = game
        self.world_id = world_id
        self.view.set_game(game)
        self._inv_version = -1
        self.autosave_t = 0.0

    def on_enter(self, *a):
        Window.bind(on_key_down=self._kdown, on_key_up=self._kup)
        self._ev = Clock.schedule_interval(self.tick, 1 / 60.0)

    def on_leave(self, *a):
        Window.unbind(on_key_down=self._kdown, on_key_up=self._kup)
        self._ev.cancel()

    def open_panel(self, panel):
        if self.panel is not None or self.game is None:
            return
        self.panel = panel
        self.game.interact_held = False
        panel.bind(on_dismiss=self._panel_closed)
        panel.open()
        self.app.play("open")

    def _panel_closed(self, *a):
        self.panel = None
        self._inv_version = -1
        if getattr(self.app, "_hud_dirty", False):
            self.app._hud_dirty = False
            self.rebuild_hud()

    def toggle_build(self, on=None):
        g = self.game
        if g is None or g.dead:
            return
        on = (g.build is None) if on is None else on
        g.build_toggle(on)
        if on and self.build_bar.parent is None:
            self.root.remove_widget(self.hotbar_box)
            self.root.remove_widget(self.hint)
            self.root.add_widget(self.build_bar)
        elif not on and self.build_bar.parent is not None:
            self.root.remove_widget(self.build_bar)
            self.root.add_widget(self.hotbar_box)
            self.root.add_widget(self.hint)

    def _select_hotbar(self, slot):
        self.game.hotbar_index = slot.index
        self._hot_index = -1

    # ------------------------------------------------------------ ana döngü
    def tick(self, dt):
        g = self.game
        if g is None:
            return
        if self.panel is not None:
            g.update_crafting(dt)   # panel açıkken dünya durur ama üretim sürer
        else:
            mx, my = self.joy.vec
            for k in self.keys:
                if k in KEYS_MOVE:
                    mx += KEYS_MOVE[k][0]
                    my += KEYS_MOVE[k][1]
            run = (mx * mx + my * my) > 0.95 ** 2 and self.joy._touch is not None or "shift" in self.keys \
                or "lshift" in self.keys or "rshift" in self.keys
            g.interact_held = self.btn_act.held or "e" in self.keys or "spacebar" in self.keys
            g.set_blocking(self.btn_block.held or "q" in self.keys)
            g.update(dt, mx, my, run=run)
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
            self.autosave_t += dt
            if self.autosave_t >= C.AUTOSAVE_INTERVAL and not g.dead:
                self.save_game(quiet=True)
        if g.sounds:
            for name in set(g.sounds):
                self.app.play(name)
            g.sounds.clear()
        self.view.render()
        self._update_hud()

    def _update_hud(self):
        g = self.game
        self.bars.update(g.player, g.health)
        from game.health import CONDITIONS, DERIVED
        names = ["[color=ff9a88]%s[/color]" % CONDITIONS[c]["name"] for c in g.health.conditions] + \
                ["[color=ffd27a]%s[/color]" % DERIVED[d] for d in g.health.derived()]
        txt = ("  ".join(names[:2]) + ("  +%d" % (len(names) - 2) if len(names) > 2 else "")) if names else \
            "[color=a8f0a0]Sağlıklı[/color]"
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
            head = "%s  [color=e0c070]%d. Katman[/color] · [color=c8e0a0]%s[/color]" % (g.clock_text(), g.depth,
                                                                                          g.biome_name())
        else:
            head = "%s  [color=c8e0a0]%s[/color]" % (g.clock_text() + (" · Gece" if g.is_night() else ""), g.biome_name())
        self.clock.text = head + ("\n[size=13]" + " · ".join(tags) + "[/size]" if tags else "")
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
            if self.panel:
                self.panel.dismiss()
            else:
                self.open_panel(PauseMenu(self))
            return True
        self.keys.add(name)
        if self.panel is None and self.game:
            act = {"f": lambda: self.game.use_selected(), "i": lambda: self.open_panel(InventoryPanel(self)),
                   "c": lambda: self.open_panel(CraftPanel(self)), "h": lambda: self.open_panel(HealthPanel(self)),
                   "m": lambda: self.open_panel(MapPanel(self)), "j": lambda: self.open_panel(JournalPanel(self)),
                   "b": lambda: self.toggle_build(), "k": lambda: self.open_panel(EquipPanel(self)),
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
        if not self.world_id or self.game is None or self.game.game_over:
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
        if self.game and not self.game.dead:
            self.save_game(quiet=True)
        self.app.sm.current = "menu"

    def end_adventure(self):
        self.game = None
        self.app.sm.current = "worlds"


# ====================================================================== MENÜLER
class MenuBackground(Widget):
    """Menü arka planı: pixel art çayır, ağaçlar ve yanan bir kamp ateşi."""

    def __init__(self, sprites, **kw):
        super().__init__(**kw)
        self.sp = sprites
        self.t = 0
        self.bind(pos=self._draw, size=self._draw)
        Clock.schedule_interval(self._anim, 0.25)

    def _anim(self, dt):
        self.t += 1
        if self.parent and self.get_root_window():
            self._draw()

    def _draw(self, *a):
        from ui.sprites import _load_tiles
        from kivy.graphics.texture import Texture
        if not hasattr(self, "_grass"):
            rows = _load_tiles()["grass"]
            buf = bytearray()
            for r in range(16):
                buf += b"".join(rows[(i * 3 + r) % 4][r] for i in range(4))
            tex = Texture.create(size=(64, 16), colorfmt="rgba")
            tex.blit_buffer(bytes(buf), colorfmt="rgba", bufferfmt="ubyte")
            tex.mag_filter = "nearest"
            tex.wrap = "repeat"
            self._grass = tex
        s = max(2, int(self.height / 180)) * 1.0
        self.canvas.clear()
        tex = self.sp.tex
        with self.canvas:
            Color(1, 1, 1, 1)
            Rectangle(texture=self._grass, pos=self.pos, size=self.size,
                      tex_coords=(0, 0, self.width / (64 * s), 0, self.width / (64 * s), self.height / (16 * s),
                                  0, self.height / (16 * s)))
            items = [("tree", 0.08, 0.62), ("tree", 0.2, 0.74), ("tree", 0.86, 0.7), ("tree", 0.95, 0.58),
                     ("bush_berries", 0.3, 0.2), ("rock", 0.72, 0.16), ("tree", 0.04, 0.1), ("tree", 0.92, 0.08),
                     ("boulder", 0.14, 0.38), ("tall_grass", 0.62, 0.32), ("mushroom", 0.4, 0.12),
                     ("campfire_lit" if self.t % 2 else "campfire_lit2", 0.78, 0.36), ("deer_0", 0.66, 0.56)]
            items.sort(key=lambda it: -it[2])
            for name, fx, fy in items:
                t = tex[name]
                w, h = t.width * s * 1.5, t.height * s * 1.5
                Rectangle(texture=t, pos=(self.x + fx * self.width - w / 2, self.y + fy * self.height), size=(w, h))
            Color(0.02, 0.04, 0.03, 0.35)
            Rectangle(pos=self.pos, size=self.size)


def menu_layer(screen, sprites):
    root = FloatLayout()
    root.add_widget(MenuBackground(sprites))
    screen.add_widget(root)
    return root


class MenuScreen(Screen):
    def __init__(self, app, **kw):
        super().__init__(name="menu", **kw)
        self.app = app
        self.game = None
        root = menu_layer(self, app.sprites)
        box = BoxLayout(orientation="vertical", size_hint=(0.42, 0.78), pos_hint={"center_x": 0.5, "center_y": 0.5},
                        padding=(dp(26), dp(22)), spacing=dp(10))
        panel_bg(box, "ui_panel_wood")
        box.add_widget(Label(text="[b]WildForge[/b]", markup=True, font_size=sp(42), color=GOLD_TXT,
                             outline_width=3, outline_color=(0.15, 0.08, 0.03, 1), size_hint_y=None, height=dp(56)))
        box.add_widget(Label(text="SURVIVAL", font_size=sp(18), bold=True, color=TEXT_LIGHT, size_hint_y=None,
                             height=dp(22)))
        box.add_widget(Label(text="Sürüm %s" % C.VERSION_LABEL, font_size=sp(12), color=(0.8, 0.72, 0.55, 1),
                             size_hint_y=None, height=dp(18)))
        box.add_widget(Widget(size_hint_y=0.2))
        for text, fn, style in (("Oyna", lambda *a: setattr(app.sm, "current", "worlds"), "green"),
                                ("Ayarlar", lambda *a: app.open_settings_panel(self), "wood")):
            b = flat_button(text, style=style, size_hint_y=None, height=dp(54), font_size=sp(18))
            b.bind(on_release=fn)
            box.add_widget(b)
        box.add_widget(Widget(size_hint_y=0.3))
        root.add_widget(box)

    def on_pre_enter(self, *a):
        pass


class WorldsScreen(Screen):
    def __init__(self, app, **kw):
        super().__init__(name="worlds", **kw)
        self.app = app
        self.game = None
        root = menu_layer(self, app.sprites)
        box = BoxLayout(orientation="vertical", size_hint=(0.72, 0.88), pos_hint={"center_x": 0.5, "center_y": 0.5},
                        padding=(dp(24), dp(20)), spacing=dp(8))
        panel_bg(box, "ui_panel_wood")
        box.add_widget(title_label("Dünyaların"))
        sv = ScrollView()
        self.list = GridLayout(cols=1, size_hint_y=None, spacing=dp(6))
        self.list.bind(minimum_height=self.list.setter("height"))
        sv.add_widget(self.list)
        box.add_widget(sv)
        row = BoxLayout(size_hint_y=None, height=dp(52), spacing=dp(8))
        back = flat_button("Geri", style="wood")
        back.bind(on_release=lambda *a: setattr(app.sm, "current", "menu"))
        new = flat_button("Yeni Dünya Oluştur")
        new.bind(on_release=lambda *a: setattr(app.sm, "current", "new_world"))
        row.add_widget(back)
        row.add_widget(new)
        box.add_widget(row)
        root.add_widget(box)
        self._confirm = None

    def on_pre_enter(self, *a):
        self.refresh()

    def refresh(self):
        import time as _t
        self.list.clear_widgets()
        worlds = self.app.store.list()
        if not worlds:
            self.list.add_widget(Label(text="Henüz bir dünyan yok. Yeni bir dünya oluştur!", size_hint_y=None,
                                       height=dp(60), color=TEXT_LIGHT, font_size=sp(15)))
        for w in worlds:
            card = BoxLayout(size_hint_y=None, height=dp(66), padding=(dp(12), dp(6)), spacing=dp(8))
            panel_bg(card, "ui_panel_dark")
            info = Label(text="[b]%s[/b]   [color=e0c070]%s[/color]\n[size=12][color=c8c0b0]Gün %d  ·  Seed %s  ·  "
                              "sürüm %s  ·  %s[/color][/size]" % (
                                  w["name"], MODES.get(w["mode"], MODES["infinite"])["name"], w["day"], w["seed"],
                                  w["version"], _t.strftime("%d.%m.%Y %H:%M", _t.localtime(w["saved"]))),
                         markup=True, halign="left", valign="middle", color=TEXT_LIGHT, font_size=sp(15))
            info.bind(size=lambda l, s: setattr(l, "text_size", s))
            card.add_widget(info)
            play = flat_button("Oyna", size_hint_x=None, width=dp(96))
            play.bind(on_release=lambda b, wid=w["id"]: self.app.play_world(wid))
            card.add_widget(play)
            dele = flat_button("Sil" if self._confirm != w["id"] else "Emin misin?", style="red", size_hint_x=None,
                               width=dp(110), font_size=sp(13))
            dele.bind(on_release=lambda b, wid=w["id"]: self._delete(wid))
            card.add_widget(dele)
            self.list.add_widget(card)

    def _delete(self, wid):
        if self._confirm == wid:
            self.app.store.delete(wid)
            self._confirm = None
        else:
            self._confirm = wid
        self.refresh()


class NewWorldScreen(Screen):
    def __init__(self, app, **kw):
        super().__init__(name="new_world", **kw)
        self.app = app
        self.game = None
        self.mode = "infinite"
        root = menu_layer(self, app.sprites)
        box = BoxLayout(orientation="vertical", size_hint=(0.82, 0.94), pos_hint={"center_x": 0.5, "center_y": 0.5},
                        padding=(dp(24), dp(18)), spacing=dp(8))
        panel_bg(box, "ui_panel_wood")
        box.add_widget(title_label("Yeni Dünya"))
        row = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(10))
        self.name_in = TextInput(hint_text="Dünyanın adı", multiline=False, font_size=sp(16),
                                 padding=(dp(10), dp(12)))
        self.seed_in = TextInput(hint_text="Seed: sayı ya da kelime (boş = rastgele)", multiline=False,
                                 font_size=sp(16), padding=(dp(10), dp(12)))
        row.add_widget(self.name_in)
        row.add_widget(self.seed_in)
        box.add_widget(row)
        box.add_widget(Label(text="Oyun modu", size_hint_y=None, height=dp(22), color=GOLD_TXT, bold=True))
        grid = GridLayout(cols=1, spacing=dp(5))
        self.cards = {}
        for m in MODE_ORDER:
            b = flat_button("", style="wood", markup=True, halign="left", valign="middle", font_size=sp(14))
            b.bind(size=lambda w, s: setattr(w, "text_size", (s[0] - dp(24), s[1])))
            b.text = "[b]%s[/b]\n[size=12]%s[/size]" % (MODES[m]["name"], MODES[m]["desc"])
            b.bind(on_release=lambda btn, mm=m: self._pick(mm))
            grid.add_widget(b)
            self.cards[m] = b
        box.add_widget(grid)
        self.status = Label(text="", size_hint_y=None, height=dp(22), color=TEXT_LIGHT, font_size=sp(13))
        box.add_widget(self.status)
        row2 = BoxLayout(size_hint_y=None, height=dp(52), spacing=dp(8))
        back = flat_button("Geri", style="wood")
        back.bind(on_release=lambda *a: setattr(app.sm, "current", "worlds"))
        go = flat_button("Dünyayı Oluştur")
        go.bind(on_release=lambda *a: self._create())
        row2.add_widget(back)
        row2.add_widget(go)
        box.add_widget(row2)
        root.add_widget(box)
        self._pick("infinite")

    def _pick(self, m):
        self.mode = m
        for k, b in self.cards.items():
            nm = "ui_btn" if k == m else "ui_btn_wood"
            b.background_normal = ui_path(nm)

    def on_pre_enter(self, *a):
        self.status.text = ""

    def _create(self):
        self.status.text = "Dünya oluşturuluyor..."
        name = self.name_in.text.strip() or None
        seed = self.seed_in.text.strip() or None
        mode = self.mode

        def go(dt):
            g = Game(seed=seed, mode=mode, name=name)
            wid = self.app.store.new_id(g.world_name)
            self.app.game_screen.start(g, wid)
            self.app.game_screen.save_game(quiet=True)
            g.msg("%s — %s. Seed: %d" % (g.world_name, MODES[mode]["name"], g.seed), 6)
            g.journal_event("Macera başladı (%s)" % MODES[mode]["name"])
            self.name_in.text = self.seed_in.text = ""
            self.app.sm.current = "game"
        Clock.schedule_once(go, 0.05)


# ====================================================================== UYGULAMA
class WildForgeApp(App):
    title = "WildForge Survival"

    def build(self):
        self.settings = dict(DEFAULT_SETTINGS)
        self._settings_path = os.path.join(self.user_data_dir, "settings.json")
        try:
            with open(self._settings_path) as f:
                self.settings.update(json.load(f))
        except (OSError, ValueError):
            pass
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
        self.worlds = WorldsScreen(self)
        self.new_world = NewWorldScreen(self)
        self.game_screen = GameScreen(self)
        for s in (self.menu, self.worlds, self.new_world, self.game_screen):
            self.sm.add_widget(s)
        Window.bind(on_keyboard=self._back)
        return self.sm

    def _back(self, win, key, *a):
        if key == 27 and self.sm.current in ("worlds", "new_world"):
            self.sm.current = "menu" if self.sm.current == "worlds" else "worlds"
            return True
        return False

    def play(self, name):
        snd = self.sounds.get(name)
        if snd and self.settings["volume"] > 0:
            snd.volume = self.settings["volume"]
            if snd.state == "play":
                snd.stop()
            snd.play()

    def set_setting(self, key, value):
        self.settings[key] = value
        if key in ("big_buttons", "left_handed"):
            self._hud_dirty = True
        try:
            with open(self._settings_path, "w") as f:
                json.dump(self.settings, f)
        except OSError:
            pass

    def open_settings_panel(self, screen):
        if screen is self.game_screen:
            Clock.schedule_once(lambda dt: screen.open_panel(GameSettingsPanel(screen, self)), 0.1)
        else:
            GameSettingsPanel(screen, self).open()

    def play_world(self, wid):
        data = self.store.load(wid)
        if data is None:
            return
        self.game_screen.start(Game.from_save(data), wid)
        self.sm.current = "game"

    def on_pause(self):
        gs = self.game_screen
        if self.sm.current == "game" and gs.game and not gs.game.dead:
            gs.save_game(quiet=True)
        return True

    def on_stop(self):
        self.on_pause()


if __name__ == "__main__":
    WildForgeApp().run()
